"""T-04b ruling R141 (finding F-3: the controller under test inherited a write descriptor to the runner's evidence
file, runner.<label>.trace; docs/evidence/T-04b/f3-inherited-fd.md).

- The chain on the host (tests/host/fd_chain_host.c): lab_test.c's real run_runner(), extracted from the file's text,
  execs a stand-in runner that runs the real lab_fd.h sweep (or not: the runner before R141) and spawns the real
  boundary_probe.c's descriptor report with runner.c's three file actions; the report is judged by lab_judge.h's
  lj_i1_fds. Red: lab_test.c as committed at the F-3 record (OLD), with the runner's sweep off, makes I1 FAIL on
  descriptor 3, F-3 reproduced. Green: R141's lab_test.c alone, the sweep alone, and both. Mutants of each layer
  (lab_test.c's O_CLOEXEC and its close, the sweep's F_SETFD and its read-back, the scans) show which change brings
  the leak back (I1 FAIL), which the sweep's own checks refuse (rc 7: INCONCLUSIVE inherited_descriptor), and which
  the probe's self-check exposes (INCONCLUSIVE). Every case is a fresh build in its own folder.
- lab_fd.h's sweep on its own; lj_i1_fds's every case; lj_runner_rc_reason.
- a6 (host/a6_check.py): the probe's descriptor report judged as lab_test judges it, required for every run except the
  committed pre-R141 ones (PRE_R141_I1_RUNS); the committed checker-v4 matrix runs (MATRIX_V4_RUNS). Both lists are
  checked against the committed run folders.
- lab_test.c's source: the open is close-on-exec and the child closes the original after dup2.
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
import test_a6_check as base  # noqa: E402
import test_a6_lab as la  # noqa: E402

REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import a6_check  # noqa: E402
import evidence  # noqa: E402

INCLUDE = os.path.join(REPO, "target", "include")
CTRL = os.path.join(REPO, "target", "controllers")
LAB_TEST = os.path.join(REPO, "target", "tests", "lab_test.c")
OLD = "0d9df1c"   # the F-3 record: lab_test.c, runner.c and boundary_probe.c as they were when F-3 was found
TMP = None


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    la.setUpModule()


def tearDownModule():
    la.tearDownModule()
    TMP.cleanup()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def git_show(commit, rel):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (commit, rel)], capture_output=True, text=True,
                          check=True, env=env, timeout=60).stdout


def run_runner_of(lab_test_text):
    """lab_test's run_runner(), cut from the file's text, with the three folder globals it uses."""
    i = lab_test_text.index("static int run_runner(")
    j = lab_test_text.index("\n}\n", i) + 3
    return "static char bin_dir[200];\nstatic const char *fix_dir;\nstatic const char *out_dir;\n" + lab_test_text[i:j]


def mutate(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def mutate_rr(text, old, new):
    """mutate() inside run_runner() only. T-04b R142 (the stated reason): the same open and child lines are now also in
    L1's and D1's simd launches (tests/host/test_t04b_r142.py), so a mutant of run_runner names its function."""
    i = text.index("static int run_runner(")
    j = text.index("\n}\n", i) + 3
    return text[:i] + mutate(text[i:j], old, new) + text[j:]


_n = [0]


def build(lab_test_text, lab_fd=None, probe=None):
    """A fresh build of the chain in its own folder: (folder, the binary). lab_fd / probe: a mutated lab_fd.h /
    boundary_probe.c, found before the real ones."""
    _n[0] += 1
    d = os.path.join(TMP.name, "b%d" % _n[0])
    inc = os.path.join(d, "inc")
    os.makedirs(os.path.join(d, "bin"))
    os.makedirs(os.path.join(d, "out"))
    os.makedirs(inc)
    with open(os.path.join(inc, "run_runner.inc"), "w", encoding="utf-8") as f:
        f.write(run_runner_of(lab_test_text))
    for name, text in (("lab_fd.h", lab_fd), ("boundary_probe.c", probe)):
        if text is not None:
            with open(os.path.join(inc, name), "w", encoding="utf-8") as f:
                f.write(text)
    exe = os.path.join(d, "fd_chain_host")
    p = subprocess.run(["gcc", "-std=c11", "-O2", "-U_FORTIFY_SOURCE", "-Wall", "-Wextra", "-Werror", "-DFD_CHAIN_RUN_RUNNER", "-I", inc,
                        "-I", INCLUDE, "-I", CTRL, "-o", exe, os.path.join(HERE, "fd_chain_host.c")],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stdout + p.stderr
    for role in ("runner", "boundary_probe"):
        shutil.copy2(exe, os.path.join(d, "bin", role))
    return d, exe


def chain(built, sweep):
    """Run the chain once: (the runner's section, the controller's output, the verdict lj_i1_fds gives it)."""
    d, exe = built
    out = os.path.join(d, "out")
    for name in os.listdir(out):
        os.remove(os.path.join(out, name))
    env = dict(os.environ, FD_CHAIN_SWEEP="1" if sweep else "0")
    p = subprocess.run([exe, "labtest", os.path.join(d, "bin"), out, "I1"], capture_output=True, text=True, env=env,
                       timeout=60)
    assert p.returncode == 0, p.stdout + p.stderr
    runner = read(os.path.join(out, "runner.I1.trace"))
    ctl_path = os.path.join(out, "controller.I1.txt")
    ctl = read(ctl_path) if os.path.exists(ctl_path) else ""
    v = subprocess.run([exe, "judge", ctl_path], capture_output=True, text=True, timeout=60).stdout.strip() \
        if os.path.exists(ctl_path) else None
    return runner, ctl, v


class Chain(unittest.TestCase):
    """lab_test -> runner -> controller on the host, the lab's own code at each step it builds on the host."""

    @classmethod
    def setUpClass(cls):
        cls.old = git_show(OLD, "target/tests/lab_test.c")
        cls.new = read(LAB_TEST)
        cls.lab_fd = read(os.path.join(INCLUDE, "lab_fd.h"))
        cls.probe = read(os.path.join(CTRL, "boundary_probe.c"))

    def test_red_f3_reproduced_with_the_old_lab_test_and_no_sweep(self):
        runner, ctl, v = chain(build(self.old), sweep=False)
        self.assertIn("RUNNER sweep off", runner)
        self.assertIn("boundary_probe: fd_open rc=3 errno=0\nboundary_probe: fd_scan rc=1 errno=0\n", ctl)
        self.assertEqual(v, "FAIL inherited_descriptor fd=3 fds_open=1")

    def test_green_r141s_lab_test_alone(self):
        runner, ctl, v = chain(build(self.new), sweep=False)
        self.assertEqual(ctl, "boundary_probe: fd_scan rc=0 errno=0\nboundary_probe: fd_scan_check rc=3 errno=0\n")
        self.assertEqual(v, "PASS fds_open=0")

    def test_green_the_runners_sweep_alone(self):
        runner, ctl, v = chain(build(self.old), sweep=True)
        self.assertIn("RUNNER sweep found=2 marked=1 fds=3\n", runner)   # descriptor 3 (the leak) and cout_fd
        self.assertEqual(v, "PASS fds_open=0")

    def test_green_both(self):
        runner, ctl, v = chain(build(self.new), sweep=True)
        self.assertIn("RUNNER sweep found=1 marked=0\n", runner)   # only cout_fd, already close-on-exec
        self.assertEqual(v, "PASS fds_open=0")

    def test_mutants_of_lab_tests_two_layers(self):
        """R141 #2's mutant: dropping the O_CLOEXEC alone leaves the close after dup2, and dropping the close alone
        leaves the O_CLOEXEC; only dropping both brings F-3 back, and then only while the runner's sweep is off."""
        no_cloexec = mutate_rr(self.new, "O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644", "O_WRONLY | O_CREAT | O_TRUNC, 0644")
        no_close = mutate_rr(self.new, "        if (fd != STDOUT_FILENO) {\n            close(fd);\n        }\n", "")
        neither = mutate_rr(no_cloexec, "        if (fd != STDOUT_FILENO) {\n            close(fd);\n        }\n", "")
        for text, sweep, want in ((no_cloexec, False, "PASS fds_open=0"), (no_close, False, "PASS fds_open=0"),
                                  (neither, False, "FAIL inherited_descriptor fd=3 fds_open=1"),
                                  (neither, True, "PASS fds_open=0")):
            with self.subTest(sweep=sweep, want=want):
                self.assertEqual(chain(build(text), sweep)[2], want)

    def test_mutants_of_the_sweep(self):
        """With the old lab_test (descriptor 3 leaks) and the sweep on: a sweep that cannot set the flag is refused by
        its own read-back (rc 7, no controller spawned: INCONCLUSIVE inherited_descriptor); with the read-back gone
        too, the leak reaches the controller (I1 FAIL); a scan that finds nothing misses the runner's own descriptor
        and refuses (rc 7)."""
        no_set = mutate(self.lab_fd, "            if (fcntl(fd, F_SETFD, flags | FD_CLOEXEC) == -1) {",
                        "            if (0) {")
        no_readback = mutate(no_set, "        flags = fcntl(fd, F_GETFD);\n        if (flags == -1 || (flags & FD_CLOEXEC) == 0) {",
                             "        if (0) {")
        # T-04c R147 F-4 (the stated reason for this mutant's new text): the host fallback lists /proc/self/fd now,
        # so the blind scan is made in that code; the expectation is unchanged
        blind = mutate(self.lab_fd, "        if ((int)v != dirfd(d) && (int)v >= fd && (best < 0 || (int)v < best)) {",
                       "        if (0) {")
        runner, ctl, v = chain(build(self.old, lab_fd=no_set), sweep=True)
        self.assertIn("RUNNER inherited_descriptor fd=3 errno=%d rc=7" % 5, runner)   # EIO, Linux's 5
        # the controller was not spawned: its output file (opened before the sweep, as runner.c's) stays empty
        self.assertEqual(ctl, "")
        self.assertNotIn("RUNNER rc=0", runner)
        runner, ctl, v = chain(build(self.old, lab_fd=no_readback), sweep=True)
        self.assertEqual(v, "FAIL inherited_descriptor fd=3 fds_open=1")
        runner, ctl, v = chain(build(self.old, lab_fd=blind), sweep=True)
        self.assertRegex(runner, r"RUNNER inherited_descriptor fd=\d+ errno=2 rc=7")   # ENOENT: cout_fd not found
        self.assertEqual(ctl, "")
        self.assertNotIn("RUNNER rc=0", runner)

    def test_mutants_of_the_probes_scan(self):
        """A probe whose scan is blind reports no descriptor even while one leaks; its self-check then finds no
        descriptor either, so I1 is INCONCLUSIVE, never PASS. Without the self-check line I1 is INCONCLUSIVE too."""
        # T-04c R156 (b) (the stated reason for this mutant's new text): the probe's host scan lists /proc/self/fd
        # now, so the blind scan is made in that code; the expectation is unchanged
        blind = mutate(self.probe, "        if (v >= fd && v != dirfd(d) && (lowest < 0 || v < lowest)) {",
                       "        if (v >= fd && 0) {")
        runner, ctl, v = chain(build(self.old, probe=blind), sweep=False)
        self.assertIn("boundary_probe: fd_scan rc=0 errno=0\nboundary_probe: fd_scan_check rc=-1 errno=0\n", ctl)
        self.assertTrue(v.startswith("INCONCLUSIVE fd_scan_not_credible rc=-1"), v)
        no_check = mutate(self.probe, '    report("fd_scan_check", found, err);\n', "    (void)found;\n    (void)err;\n")
        self.assertTrue(chain(build(self.new, probe=no_check), sweep=False)[2].startswith(
            "INCONCLUSIVE fd_scan_check_not_reported"))


class SweepAndJudge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = build(read(LAB_TEST))

    def run_exe(self, *args):
        return subprocess.run([self.built[1]] + list(args), capture_output=True, text=True, timeout=60).stdout.strip()

    def test_the_sweep_marks_every_descriptor_from_3(self):
        got = self.run_exe("sweep", "3")
        self.assertRegex(got, r"^SWEEP r=0 errno=0 found=3 marked=2 bad=-1 fd\d+=cloexec fd\d+=cloexec fd\d+=cloexec$")

    def test_the_runner_rc_reasons(self):
        for rc, want in ((7, "inherited_descriptor"), (6, "controller_cred_set_failed"), (4, "device_wait_failed"),
                         (1, "no_spawn_line"), (0, "no_spawn_line")):
            with self.subTest(rc=rc):
                self.assertEqual(self.run_exe("rcreason", str(rc)), want)

    def judge(self, lines):
        p = os.path.join(TMP.name, "report%d.txt" % len(lines))
        with open(p, "w", encoding="ascii") as f:
            f.write("".join("boundary_probe: %s\n" % l for l in lines))
        return self.run_exe("judge", p)

    def test_every_case_of_lj_i1_fds(self):
        clean = ["fd_scan rc=0 errno=0", "fd_scan_check rc=3 errno=0"]
        cases = [
            (clean, "PASS fds_open=0"),
            (["fd_open rc=3 errno=0", "fd_scan rc=1 errno=0", "fd_scan_check rc=4 errno=0"],
             "FAIL inherited_descriptor fd=3 fds_open=1"),
            (["fd_open rc=3 errno=0", "fd_open rc=7 errno=0", "fd_scan rc=2 errno=0", "fd_scan_check rc=4 errno=0"],
             "FAIL inherited_descriptor fd=3 inherited_descriptor fd=7 fds_open=2"),
            (["fd_scan_check rc=3 errno=0"], "INCONCLUSIVE fd_scan_not_reported fds_open=0"),
            (["fd_scan rc=0 errno=0"], "INCONCLUSIVE fd_scan_check_not_reported fds_open=0"),
            (["fd_scan rc=-1 errno=9", "fd_scan_check rc=3 errno=0"], "INCONCLUSIVE fd_scan_failed rc=-1 errno=9 "
                                                                      "fds_open=0"),
            (["fd_scan rc=2 errno=0", "fd_scan_check rc=3 errno=0"],
             "INCONCLUSIVE fd_report_inconsistent fd_scan=2 fd_open_lines=0 fds_open=0"),
            (["fd_scan rc=0 errno=0", "fd_scan_check rc=-1 errno=0"],
             "INCONCLUSIVE fd_scan_not_credible rc=-1 errno=0 fds_open=0"),
            (["fd_scan rc=0 errno=0", "fd_scan_check rc=2 errno=0"],
             "INCONCLUSIVE fd_scan_not_credible rc=2 errno=0 fds_open=0"),
            (clean + ["fd_scan rc=0 errno=0"], "FAIL fd_scan_reported_2_times fds_open=0"),
            (["fd_open rc=2 errno=0", "fd_scan rc=1 errno=0", "fd_scan_check rc=3 errno=0"],
             "INCONCLUSIVE fd_open_malformed rc=2 fds_open=1"),
            # a definite FAIL outranks an untrusted scan (R119): the descriptor was seen
            (["fd_open rc=5 errno=0", "fd_scan rc=1 errno=0", "fd_scan_check rc=-1 errno=0"],
             "FAIL inherited_descriptor fd=5 fd_scan_not_credible rc=-1 errno=0 fds_open=1"),
        ]
        for lines, want in cases:
            with self.subTest(lines=lines):
                self.assertEqual(self.judge(lines), want)


class A6TheDescriptorReport(unittest.TestCase):
    """a6 judges the probe section's descriptor report as lab_test does, in every run made after R141."""

    @classmethod
    def setUpClass(cls):
        cls.secs = la.made_up_sections()
        cls.man = la.manifest()
        cls.table = a6_check.i1_table()

    def setUp(self):
        p = base.without_git_env()
        p.start()
        self.addCleanup(p.stop)

    def problems(self, text, run_id="lab-test"):
        return a6_check.lab_problems(evidence.parse(text, test_owner=evidence.LAB_TEST), self.man, run_id)

    def reading(self, extra_lines, drop=()):
        lines = [l for l in la.PROBE_SECTION.splitlines()[1:-1] if l.split(" ")[0] not in drop] + extra_lines
        return a6_check.i1_reading(lines, self.table, fds=True)

    def test_the_made_up_new_run_passes_with_the_report(self):
        self.assertEqual(self.problems(la.serial(self.secs)), [])
        self.assertEqual(self.reading([])[0], "PASS")

    def test_each_case_as_lab_test_judges_it(self):
        for extra, drop, verdict, needle in (
                (["fd_open rc=3 errno=0"], ("fd_scan",), "FAIL", "I1: inherited descriptor 3 open at the probe's start"),
                ([], ("fd_scan",), "INCONCLUSIVE", "I1: action fd_scan missing"),
                ([], ("fd_scan_check",), "INCONCLUSIVE", "I1: action fd_scan_check missing"),
                (["fd_scan rc=-1 errno=9"], ("fd_scan",), "INCONCLUSIVE", "I1: fd_scan failed"),
                (["fd_scan rc=2 errno=0"], ("fd_scan",), "INCONCLUSIVE", "I1: fd_scan rc=2, but 0 fd_open line(s)"),
                (["fd_scan_check rc=-1 errno=0"], ("fd_scan_check",), "INCONCLUSIVE",
                 "I1: fd_scan_check did not find its own descriptor"),
                (["fd_scan rc=0 errno=0"], (), "FAIL", "I1: action fd_scan reported 2 times"),
                (["fd_open rc=1 errno=0"], (), "INCONCLUSIVE", "I1: fd_open line 'fd_open rc=1 errno=0' is not a "
                                                             "descriptor >= 3")):
            with self.subTest(extra=extra, drop=drop):
                if extra and extra[0].startswith("fd_open rc=3"):
                    extra = extra + ["fd_scan rc=1 errno=0"]
                v, reasons, problems = self.reading(extra, drop)
                self.assertEqual((v, problems), (verdict, []), reasons)
                self.assertTrue(any(needle in r for r in reasons), reasons)

    def test_a_run_whose_probe_found_a_descriptor(self):
        probe = la.PROBE_SECTION.replace("fd_scan rc=0 errno=0\n", "fd_open rc=3 errno=0\nfd_scan rc=1 errno=0\n")
        p = self.problems(la.serial(self.secs, probe=probe))
        self.assertIn("I1: inherited descriptor 3 open at the probe's start (R141 #2)", p)
        self.assertIn("I1: a6 reads FAIL from the boundary_probe.I1 section, TEST I1 says PASS (R113)", p)

    def test_a_new_run_without_the_report_and_the_pre_r141_runs(self):
        old_form = la.PROBE_SECTION.replace("fd_scan rc=0 errno=0\nfd_scan_check rc=3 errno=0\n", "")
        self.assertIn("I1: action fd_scan missing in the probe section", self.problems(la.serial(self.secs,
                                                                                                 probe=old_form)))
        # a committed run from before R141 is judged without it, and the report's actions are not in its table
        pre = "lab-20261117T151749Z"
        self.assertIn(pre, a6_check.PRE_R141_I1_RUNS)
        self.assertEqual(a6_check.i1_reading(old_form.splitlines()[1:-1], self.table, fds=False)[0], "PASS")
        self.assertIn("boundary_probe.I1: an action the I1 table does not have: 'fd_scan rc=0 errno=0'",
                      a6_check.i1_reading(la.PROBE_SECTION.splitlines()[1:-1], self.table, fds=False)[2])

    def test_the_two_lists_are_the_committed_runs(self):
        found_i1, found_matrix = set(), set()
        for card in sorted(os.listdir(os.path.join(REPO, "docs", "evidence"))):
            runs = os.path.join(REPO, "docs", "evidence", card, "runs")
            if not os.path.isdir(runs):
                continue
            for name in sorted(os.listdir(runs)):
                serial = os.path.join(runs, name, "serial.log")
                if name.startswith("lab-") and os.path.isfile(serial):
                    with open(serial, encoding="latin-1") as f:
                        text = f.read().replace("\r", "")
                    if re.search(r"(?m)^TEST I1 ", text):
                        found_i1.add(name)
                        if name not in a6_check.PRE_R141_I1_RUNS:   # a run made after R141 carries the report
                            self.assertRegex(text, r"(?m)^fd_scan rc=", name)
                if name.startswith("matrix-"):
                    found_matrix.add(name)
                    with open(os.path.join(runs, name, "deploy-manifest.txt"), encoding="latin-1") as f:
                        man = f.read()
                    # T-04d R165 (the stated reason for this change): a run not in MATRIX_V4_RUNS carries the lines of the
                    # newest checker tag that reaches its commit, checker-v5 or later (checker_v5 for every run made
                    # before R165); which tag exactly is checked by test_t04d_r165.CommittedMatrixRuns
                    key = "checker_v4" if name in a6_check.MATRIX_V4_RUNS else "checker_v([5-9]|[1-9][0-9]+)"
                    self.assertRegex(man, r"(?m)^%s=" % key, name)
        self.assertLessEqual(set(a6_check.PRE_R141_I1_RUNS), found_i1)
        self.assertLessEqual(set(a6_check.MATRIX_V4_RUNS), found_matrix)
        self.assertEqual(len(a6_check.PRE_R141_I1_RUNS), 15)
        self.assertEqual(len(a6_check.MATRIX_V4_RUNS), 4)


def lab_test_problems(raw):
    """R141 #1 in lab_test.c's run_runner: the runner's output file is opened close-on-exec, and the fork child dup2s
    it onto stdout, checks the dup2, and closes the original before the exec."""
    p = []
    try:
        fn = run_runner_of(raw)
    except ValueError:
        return ["no run_runner"]
    if not re.search(r"fd = open\(out, O_WRONLY \| O_CREAT \| O_TRUNC \| O_CLOEXEC, 0644\);", fn):
        p.append("the runner's output file is not opened close-on-exec")
    m = re.search(r"if \(pid == 0\) \{(.*?)execv\(rpath, argv\);", fn, re.S)
    if not m or not re.search(r"if \(dup2\(fd, STDOUT_FILENO\) != STDOUT_FILENO\) \{\s*_exit\(127\);\s*\}\s*"
                              r"if \(fd != STDOUT_FILENO\) \{\s*close\(fd\);\s*\}\s*$", m.group(1)):
        p.append("the child does not close the original descriptor after a checked dup2, before the exec")
    return p


class LabTestSource(unittest.TestCase):
    def setUp(self):
        self.raw = read(LAB_TEST)

    def test_real_source(self):
        self.assertEqual(lab_test_problems(self.raw), [])

    def test_the_old_source_fails_both(self):
        self.assertEqual(len(lab_test_problems(git_show(OLD, "target/tests/lab_test.c"))), 2)

    def test_each_condition_fails_once(self):
        for old, new, needle in (
                ("O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644", "O_WRONLY | O_CREAT | O_TRUNC, 0644", "close-on-exec"),
                ("        if (fd != STDOUT_FILENO) {\n            close(fd);\n        }\n", "", "does not close"),
                ("        if (dup2(fd, STDOUT_FILENO) != STDOUT_FILENO) {\n            _exit(127);\n        }\n",
                 "        dup2(fd, STDOUT_FILENO);\n", "does not close")):
            with self.subTest(change=new[:40]):
                got = lab_test_problems(mutate_rr(self.raw, old, new))
                self.assertTrue(any(needle in x for x in got), got)


if __name__ == "__main__":
    unittest.main()
