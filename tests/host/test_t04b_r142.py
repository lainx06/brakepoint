"""T-04b ruling R142: F-3's fix (R141 #1: open close-on-exec, and the fork child closes the original after dup2)
applied to lab_test's other children: simd in L1 and D1, log_client in L1, and tracelogger (r141/fd-review.md, O-1 to
O-3).

- The chain on the host (tests/host/fd_chain_host.c, built with -DFD_CHAIN_RUN_CHILDREN): lab_test.c's own launch code
  for each child, cut from the file's text, runs with the child being the harness again, which gives the probe's
  descriptor report (boundary_probe.c's probe_fds()); lj_i1_fds judges it as it judges I1's controller.
  - L1's simd launch, D1's simd launch, kt_begin's tracelogger launch: each alone.
  - L1's real l1_wait(), its three log writers and its log_client fork; then, with ctl and motor still open as l1()
    leaves them, D1's simd launch and the I1 runner (lab_test's run_runner(), a stand-in runner, the probe): the rows
    that follow L1 in a lab run.
- Red: lab_test.c as committed before R142 (OLD, which already has R141's run_runner fix). Each child inherits the
  descriptors lab_test held at its fork; after L1, the runner of a later row inherits L1's ctl and motor, and with the
  runner's sweep off they reach the controller (I1 FAIL); with the sweep on (R141's defence in depth) they do not.
- Green: R142's lab_test.c: every report is clean. Mutants: each layer dropped alone (still clean), both dropped
  (the leak is back), and each of L1's opens without O_CLOEXEC (that descriptor leaks).
- lab_test.c's source: every descriptor it keeps from open() is close-on-exec; every fork child checks its dup2s
  and closes the originals before its exec.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import test_t04b_r141 as r141  # noqa: E402

REPO = r141.REPO
INCLUDE = r141.INCLUDE
CTRL = r141.CTRL
LAB_TEST = r141.LAB_TEST
OLD = "60132b2"   # the owner's checker-v5 baseline commit: lab_test.c as R141 left it, before R142
TMP = None

CLEAN = "PASS fds_open=0"


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()


def tearDownModule():
    TMP.cleanup()


def once(text, needle):
    assert text.count(needle) == 1, needle
    return text.index(needle)


def between(text, start_after, end_with):
    """The text after start_after up to and including end_with; each must be in the file once."""
    i = once(text, start_after) + len(start_after)
    once(text, end_with)
    j = text.index(end_with, i) + len(end_with)
    return text[i:j]


# Each fragment of lab_test.c the harness runs: (file, the line before it, its last line). These lines are the same
# before and after R142, so the old and the new code are cut at the same places.
FRAGMENTS = {
    "frag_l1_simd.inc": ('    snprintf(lc, sizeof lc, "%s/log_client", bin_dir);\n',
                         '    NEED(simd > 0, "simd_spawn_failed");\n'),
    "frag_d1_simd.inc": ('    snprintf(out, sizeof out, "%s/simd.%s.trace", out_dir, rw->arg);\n',
                         '"replay_simd_did_not_end");\n'),
    "frag_kt.inc": ('    k->t0 = k->t_started = k->t_stop = k->t_end = fc_now_ns();\n',
                    '    if (nul >= 0) {\n        close(nul);\n    }\n'),
    "frag_l1_writers.inc": ('    CHECK(open(SIM_LOG_PATH, O_RDWR) == -1 && errno == EPERM, "log_rdwr_open_not_eperm");\n',
                            '        CHECK(l1_fds[i] >= 0, "log_writer_%d_open_errno=%d", i, errno);\n    }\n'),
    "frag_l1_helper.inc": ('    CHECK(open(SIM_CTL_PATH, O_RDONLY) == -1 && errno == EPERM, "ctl_rdonly_open_not_eperm");\n',
                           '        setpgid(helper, helper);\n    }\n'),
}


def l1_wait_of(text):
    i = once(text, "static int l1_wait(pid_t simd, int *motor)\n")
    return text[i:text.index("\n}\n", i) + 3]


def fragments(text):
    out = {name: between(text, a, b) for name, (a, b) in FRAGMENTS.items()}
    out["frag_l1_wait.inc"] = l1_wait_of(text)
    out["run_runner.inc"] = r141.run_runner_of(text)
    return out


def mutate_in(text, frag, old, new):
    """Change old to new inside one fragment of lab_test.c's text (frag: a FRAGMENTS name or frag_l1_wait.inc)."""
    if frag == "frag_l1_wait.inc":
        i = once(text, "static int l1_wait(pid_t simd, int *motor)\n")
        j = text.index("\n}\n", i) + 3
    else:
        a, b = FRAGMENTS[frag]
        i = once(text, a) + len(a)
        j = text.index(b, i) + len(b)
    return text[:i] + r141.mutate(text[i:j], old, new) + text[j:]


_n = [0]


def build(text):
    """A fresh build of the harness with this lab_test.c text's fragments, in its own folder: (folder, binary)."""
    _n[0] += 1
    d = os.path.join(TMP.name, "c%d" % _n[0])
    inc = os.path.join(d, "inc")
    for sub in ("bin", "out", "inc"):
        os.makedirs(os.path.join(d, sub))
    for name, body in fragments(text).items():
        with open(os.path.join(inc, name), "w", encoding="utf-8") as f:
            f.write(body)
    exe = os.path.join(d, "fd_chain_host")
    p = subprocess.run(["gcc", "-std=c11", "-O2", "-U_FORTIFY_SOURCE", "-Wall", "-Wextra", "-Werror",
                        "-DFD_CHAIN_RUN_RUNNER", "-DFD_CHAIN_RUN_CHILDREN", "-I", inc, "-I", INCLUDE, "-I", CTRL,
                        "-o", exe, os.path.join(HERE, "fd_chain_host.c")], capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stdout + p.stderr
    for role in ("runner", "boundary_probe", "simd", "tracelogger", "log_client"):
        shutil.copy2(exe, os.path.join(d, "bin", role))
    return d, exe


def judge(exe, path):
    return subprocess.run([exe, "judge", path], capture_output=True, text=True, timeout=60).stdout.strip()


def run(built, what, sweep=False):
    """One harness run in a cleared OUT_DIR: {report: verdict}, plus the runner's section for "l1"."""
    d, exe = built
    out = os.path.join(d, "out")
    for name in os.listdir(out):
        os.remove(os.path.join(out, name))
    for dev in ("dev.ctl", "dev.log", "dev.motor", "dev.lidar"):
        with open(os.path.join(out, dev), "w", encoding="ascii"):
            pass
    env = dict(os.environ, FD_CHAIN_SWEEP="1" if sweep else "0")
    p = subprocess.run([exe, what, os.path.join(d, "bin"), out], capture_output=True, text=True, env=env, timeout=60)
    assert p.returncode == 0, (what, p.stdout, p.stderr)
    got = {}
    if what == "l1":
        lc = os.path.join(out, "log_client.report")
        with open(lc, "w", encoding="ascii") as f:
            f.write(p.stdout)
        got["log_client"] = judge(exe, lc)
        got["d1_simd"] = judge(exe, os.path.join(out, "simd.C7-replay.trace"))
        got["i1_controller"] = judge(exe, os.path.join(out, "controller.I1.txt"))
        got["runner"] = r141.read(os.path.join(out, "runner.I1.trace"))
    else:
        report = {"l1simd": "simd.L1.trace", "d1simd": "simd.C7-replay.trace", "kt": "kt.log"}[what]
        got[what] = judge(exe, os.path.join(out, report))
    return got


def fail(*fds):
    return "FAIL " + " ".join("inherited_descriptor fd=%d" % n for n in fds) + " fds_open=%d" % len(fds)


DROP_CLOSE_SIMD = "        if (fd != STDOUT_FILENO) {\n            close(fd);\n        }\n"
SIMD_OPEN = "O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644"
SIMD_OPEN_OLD = "O_WRONLY | O_CREAT | O_TRUNC, 0644"


class Children(unittest.TestCase):
    """lab_test's own launch code for each of its other children, on the host."""

    @classmethod
    def setUpClass(cls):
        cls.old = r141.git_show(OLD, "target/tests/lab_test.c")
        cls.new = r141.read(LAB_TEST)
        cls.built_old = build(cls.old)
        cls.built_new = build(cls.new)

    def test_red_each_child_inherits_what_lab_test_held(self):
        # simd (L1, D1) keeps the original of its trace file; tracelogger keeps its log (3) and /dev/null (4)
        self.assertEqual(run(self.built_old, "l1simd"), {"l1simd": fail(3)})
        self.assertEqual(run(self.built_old, "d1simd"), {"d1simd": fail(3)})
        self.assertEqual(run(self.built_old, "kt"), {"kt": fail(3, 4)})

    def test_red_l1s_descriptors_reach_log_client_and_every_later_child(self):
        """L1: ctl 3 and motor 4 (l1_wait) and the three log writers 5-7 reach log_client. l1() never closes ctl
        and motor, so D1's simd gets them with its own trace file's original (5), and so does the runner of a row
        after L1; with the runner's sweep off (the runner before R141), the controller under test gets them."""
        got = run(self.built_old, "l1", sweep=False)
        self.assertEqual(got["log_client"], fail(3, 4, 5, 6, 7))
        self.assertEqual(got["d1_simd"], fail(3, 4, 5))
        self.assertEqual(got["i1_controller"], fail(3, 4))
        self.assertIn("RUNNER sweep off\n", got["runner"])

    def test_red_r141s_sweep_keeps_l1s_descriptors_from_the_controller(self):
        got = run(self.built_old, "l1", sweep=True)
        self.assertIn("RUNNER sweep found=3 marked=2 fds=3,4\n", got["runner"])   # ctl, motor; and cout_fd
        self.assertEqual(got["i1_controller"], CLEAN)

    def test_green_r142s_lab_test(self):
        for what in ("l1simd", "d1simd", "kt"):
            with self.subTest(what=what):
                self.assertEqual(run(self.built_new, what), {what: CLEAN})
        for sweep in (False, True):
            with self.subTest(sweep=sweep):
                got = run(self.built_new, "l1", sweep=sweep)
                self.assertEqual((got["log_client"], got["d1_simd"], got["i1_controller"]), (CLEAN, CLEAN, CLEAN))
                self.assertIn("RUNNER sweep found=1 marked=0\n" if sweep else "RUNNER sweep off\n", got["runner"])

    def test_mutants_of_the_simd_launches(self):
        """As R141's run_runner: the O_CLOEXEC alone or the close alone keeps the trace file from simd; dropping both
        brings the leak back."""
        for frag, what in (("frag_l1_simd.inc", "l1simd"), ("frag_d1_simd.inc", "d1simd")):
            no_cloexec = mutate_in(self.new, frag, SIMD_OPEN, SIMD_OPEN_OLD)
            no_close = mutate_in(self.new, frag, DROP_CLOSE_SIMD, "")
            neither = mutate_in(no_cloexec, frag, DROP_CLOSE_SIMD, "")
            for text, want in ((no_cloexec, CLEAN), (no_close, CLEAN), (neither, fail(3))):
                with self.subTest(frag=frag, want=want):
                    self.assertEqual(run(build(text), what), {what: want})

    def test_mutants_of_the_tracelogger_launch(self):
        f = "frag_kt.inc"
        cl_log = ("O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600", "O_WRONLY | O_CREAT | O_TRUNC, 0600")
        cl_nul = ('open("/dev/null", O_RDONLY | O_CLOEXEC)', 'open("/dev/null", O_RDONLY)')
        close_nul = ("            if (nul > STDERR_FILENO) {\n                close(nul);\n            }\n", "")
        close_log = ("            if (fd > STDERR_FILENO) {\n                close(fd);\n            }\n", "")

        def m(*changes):
            t = self.new
            for old, new in changes:
                t = mutate_in(t, f, old, new)
            return t
        for text, want in ((m(cl_log, cl_nul), CLEAN), (m(close_nul, close_log), CLEAN),
                           (m(cl_log, close_log), fail(3)), (m(cl_nul, close_nul), fail(4)),
                           (m(cl_log, cl_nul, close_nul, close_log), fail(3, 4))):
            with self.subTest(want=want):
                self.assertEqual(run(build(text), "kt"), {"kt": want})

    def test_mutants_of_l1s_opens(self):
        """Each of L1's kept descriptors without O_CLOEXEC leaks on its own: ctl (3) and motor (4) to log_client and
        to every later child (the controller only with the runner's sweep off); a log writer to log_client only (l1()
        closes the writers after it)."""
        w = "frag_l1_wait.inc"
        no_ctl = mutate_in(self.new, w, "fd = open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC);",
                           "fd = open(SIM_CTL_PATH, O_WRONLY);")
        no_motor = mutate_in(self.new, w, "*motor = open(SIM_MOTOR_PATH, O_RDONLY | O_CLOEXEC);",
                             "*motor = open(SIM_MOTOR_PATH, O_RDONLY);")
        no_writers = mutate_in(self.new, "frag_l1_writers.inc", "l1_fds[i] = open(SIM_LOG_PATH, O_WRONLY | O_CLOEXEC);",
                               "l1_fds[i] = open(SIM_LOG_PATH, O_WRONLY);")
        for text, lc, later in ((no_ctl, fail(3), fail(3)), (no_motor, fail(4), fail(4)),
                                (no_writers, fail(5, 6, 7), CLEAN)):
            built = build(text)
            with self.subTest(lc=lc, later=later):
                got = run(built, "l1", sweep=False)
                self.assertEqual((got["log_client"], got["d1_simd"], got["i1_controller"]), (lc, later, later))
                self.assertEqual(run(built, "l1", sweep=True)["i1_controller"], CLEAN)


def strip_comments(raw):
    return re.sub(r"/\*.*?\*/", " ", raw, flags=re.S)


def r142_problems(raw):
    """R142 in lab_test.c: every descriptor it keeps from open() is close-on-exec (an open it expects to be refused,
    CHECK(open(...) == -1 ...), keeps none); every fork child that dup2s checks each dup2 and closes each original
    above 2 before its exec."""
    code, p = strip_comments(raw), []
    for m in re.finditer(r"(?<![\w.])open\s*\(", code):
        line_start = code.rfind("\n", 0, m.start()) + 1
        line = code[line_start:code.find("\n", m.start())]
        call = code[m.start():code.find(";", m.start())]
        if re.match(r"\s*CHECK\(open\(", line) and re.search(r"\) == -1 && errno == E[A-Z]+", line):
            continue
        if not re.match(r"\s*(?:\*?\w+(?:\[\w+\])?)\s*=\s*open\(", line):
            p.append("an open whose descriptor is neither kept nor expected refused: %s" % line.strip())
        elif "O_CLOEXEC" not in call:
            p.append("a kept descriptor is not close-on-exec: %s" % line.strip())
    for m in re.finditer(r"(\S+) = fork\(\);\n\s*if \(\1 == 0\) \{(.*?)\n\s*exec[lv]\(", code, re.S):
        child, body = m.group(1), m.group(2)
        dups = re.findall(r"dup2\((\w+), (\w+)\)", body)
        for src, dst in dups:
            if not re.search(r"dup2\(%s, %s\) != %s" % (src, dst, dst), body):
                p.append("%s's child does not check its dup2(%s, %s)" % (child, src, dst))
        for src in sorted({s for s, _ in dups}):
            after = body[body.rfind("dup2("):]
            if not re.search(r"if \(%s (?:!= STDOUT_FILENO|> STDERR_FILENO)\) \{\s*close\(%s\);\s*\}" % (src, src),
                             after):
                p.append("%s's child does not close the original %s after its dup2" % (child, src))
    if len(re.findall(r"= fork\(\);", code)) != 5:
        p.append("lab_test does not fork exactly its five children (runner, tracelogger, L1's simd and "
                 "log_client, D1's simd)")
    return p


class LabTestSource(unittest.TestCase):
    def setUp(self):
        self.raw = r141.read(LAB_TEST)

    def test_real_source(self):
        self.assertEqual(r142_problems(self.raw), [])

    def test_the_old_source(self):
        got = r142_problems(r141.git_show(OLD, "target/tests/lab_test.c"))
        opens = [x for x in got if x.startswith("a kept descriptor is not close-on-exec")]
        self.assertEqual(len(opens), 10, got)   # tracelogger's 2, kt's probe, l1_wait's 4, L1's writers, the 2 simd
        self.assertIn("k->pid's child does not check its dup2(fd, STDOUT_FILENO)", got)
        self.assertIn("k->pid's child does not close the original nul after its dup2", got)
        self.assertIn("simd's child does not close the original fd after its dup2", got)
        self.assertIn("pid's child does not close the original fd after its dup2", got)
        self.assertEqual(len(got), 10 + 5 + 4, got)   # + the unchecked dup2s (kt's 3, L1's, D1's) and 4 closes

    def test_each_condition_fails_once(self):
        cases = [
            ("frag_l1_wait.inc", "*motor = open(SIM_MOTOR_PATH, O_RDONLY | O_CLOEXEC);",
             "*motor = open(SIM_MOTOR_PATH, O_RDONLY);", "not close-on-exec: *motor = open"),
            ("frag_l1_writers.inc", "l1_fds[i] = open(SIM_LOG_PATH, O_WRONLY | O_CLOEXEC);",
             "l1_fds[i] = open(SIM_LOG_PATH, O_WRONLY);", "not close-on-exec: l1_fds[i] = open"),
            ("frag_kt.inc", 'open("/dev/null", O_RDONLY | O_CLOEXEC)', 'open("/dev/null", O_RDONLY)',
             'not close-on-exec: nul = open'),
            ("frag_kt.inc", "            if (nul > STDERR_FILENO) {\n                close(nul);\n            }\n", "",
             "does not close the original nul"),
            ("frag_d1_simd.inc", DROP_CLOSE_SIMD, "", "pid's child does not close the original fd"),
            ("frag_l1_simd.inc", "        if (dup2(fd, STDOUT_FILENO) != STDOUT_FILENO) {\n            _exit(127);\n"
                                 "        }\n", "        dup2(fd, STDOUT_FILENO);\n",
             "simd's child does not check its dup2(fd, STDOUT_FILENO)"),
            ("frag_l1_helper.inc", "    helper = fork();\n", "    helper = fork();\n    (void)open(SIM_LOG_PATH, O_WRONLY);\n",
             "neither kept nor expected refused"),
        ]
        for frag, old, new, needle in cases:
            with self.subTest(change=new[:50]):
                got = r142_problems(mutate_in(self.raw, frag, old, new))
                self.assertTrue(any(needle in x for x in got), got)
        got = r142_problems(self.raw.replace("    helper = fork();\n", "    helper = vfork();\n", 1))
        self.assertTrue(any("exactly its five children" in x for x in got), got)


if __name__ == "__main__":
    unittest.main()
