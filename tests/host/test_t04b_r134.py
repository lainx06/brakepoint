#!/usr/bin/env python3
"""T-04b, ruling R134: the three records the Codex re-check of T-03c showed a6 accepting
(docs/evidence/T-04b/r134/codex-t03c-findings.md), each against docs/trace-format.md:

  #1 a motor WRITER open and its CLIENT line not paired (Codex finding 1, two reproducers);
  #2 a ctl refusal with writer_held=1 (finding 2);
  #3 a CLIENT line in a replay section (finding 3).

Codex's reproducers run as Codex ran them: a scratch copy of the final T-03c run under its own name (so a6 checks it as
that run), the edit, the TEST line's trace_sha256 recomputed with host/evidence.py (so a6 reaches the rule under test,
not its Q12 hash check), and a6 as a separate program with the GIT_* variables removed (R43). The unedited copy passes
(the control). Each rule's own cases then run on lines, through the functions a6 runs.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import a6_check  # noqa: E402
import evidence  # noqa: E402

FINAL_T03C = os.path.join(REPO, "docs", "evidence", "T-03c", "runs", "lab-20261116T222413Z")
RUN = os.path.basename(FINAL_T03C)
A6 = os.path.join(REPO, "host", "a6_check.py")
CHECK = os.path.join(REPO, "checker", "check.py")
TMP = None


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()


def tearDownModule():
    TMP.cleanup()


def no_git_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def section_span(text, name):
    i = text.index("=== CRASHLAB BEGIN %s\r\n" % name)
    return i, text.index("=== CRASHLAB END %s " % name, i)


def edit_section(text, name, old, new):
    """The serial log with `old` replaced by `new` once, inside section `name` only (`old` must be there once)."""
    i, j = section_span(text, name)
    sec = text[i:j]
    assert sec.count(old) == 1, (name, old)
    return text[:i] + sec.replace(old, new) + text[j:]


def rehash(text, test_label, simd_label):
    """TEST <test_label>'s trace_sha256 set to the SHA-256 of the (edited) printed simd.<simd_label>, with
    host/evidence.py's section_text and sha_text, as Codex's reproducers did."""
    log = evidence.parse(text.replace("\r", ""), test_owner=evidence.LAB_TEST)
    sha = evidence.sha_text(evidence.section_text("simd." + simd_label, log.sections["simd." + simd_label]))
    out, n = re.subn(r"(?m)^(TEST %s .* trace_sha256=)[0-9a-f]{64}" % re.escape(test_label),
                     lambda m: m.group(1) + sha, text, count=1)
    assert n == 1, test_label
    return out


def scratch_run(text):
    """A scratch runs folder holding a copy of the final T-03c run, under its own name, with `text` as serial.log."""
    d = tempfile.mkdtemp(dir=TMP.name)
    dst = os.path.join(d, "runs", RUN)
    shutil.copytree(FINAL_T03C, dst)
    with open(os.path.join(dst, "serial.log"), "wb") as f:
        f.write(text.encode("latin-1"))
    return d, dst


def a6(text):
    d, _dst = scratch_run(text)
    try:
        r = subprocess.run([sys.executable, "-I", A6, os.path.join(d, "runs"), "--only", RUN], capture_output=True,
                           text=True, env=no_git_env(), timeout=600)
    finally:
        shutil.rmtree(d)
    return r.returncode, r.stdout


class CodexReproducersOnTheFinalT03cRun(unittest.TestCase):
    """R134: Codex's reproducers on a scratch copy of the final T-03c run (the owner's checker-v3 baseline run)."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(FINAL_T03C, "serial.log"), "rb") as f:
            cls.text = f.read().decode("latin-1")

    def refused(self, text, *needles):
        self.assertNotEqual(text, self.text)
        rc, out = a6(text)
        self.assertEqual(rc, 1, out)
        for n in needles:
            self.assertIn(n, out)
        self.assertNotIn("Q12", out)   # the edit reached the rule under test, not the trace-hash check
        return out

    def test_the_unedited_copy_passes(self):
        rc, out = a6(self.text)
        self.assertEqual(rc, 0, out)
        self.assertIn("A6 PASS run=%s (acceptance)" % RUN, out)

    def test_r134_1_a_motor_writer_without_its_client_line(self):
        """Finding 1, first reproducer: C9's only motor write CLIENT line removed; its WRITER open and its lidar and
        log CLIENT lines kept."""
        text = edit_section(self.text, "simd.C9",
                            "CLIENT 15 device=motor access=w pid=1024022 uid=1000 gid=1000 type=default__ctl\r\n", "")
        self.refused(rehash(text, "C9", "C9"),
                     "simd.C9: the WRITER open at tick 15 is not followed by its CLIENT line (device=motor with write "
                     "access, the same tick; R134 #1)")

    def test_r134_1_a_motor_write_client_without_a_writer(self):
        """Finding 1, second reproducer: lab_test's own read-only motor open in C9 (uid 0, type default) made a write
        open, with no WRITER line. Codex also showed K5 PASS on it; the run gate now refuses the run (next test)."""
        text = edit_section(self.text, "simd.C9", "CLIENT 1 device=motor access=r pid=1015828 uid=0 gid=0 type=default",
                            "CLIENT 1 device=motor access=w pid=1015828 uid=0 gid=0 type=default")
        self.refused(rehash(text, "C9", "C9"),
                     "simd.C9: CLIENT at tick 1 device=motor access=w pid=1015828 is a write open with no WRITER open "
                     "right before it (R134 #1)")

    def test_r134_1_the_checker_withholds_k5s_pass_on_the_second_reproducer(self):
        """Codex: `check.py matrix SCRATCH_RUN --rows C9` printed `K5 PASS` on the second reproducer. Its run gate is
        a6, which now refuses the run, so every rule of C9 is INCONCLUSIVE."""
        text = edit_section(self.text, "simd.C9", "CLIENT 1 device=motor access=r pid=1015828 uid=0 gid=0 type=default",
                            "CLIENT 1 device=motor access=w pid=1015828 uid=0 gid=0 type=default")
        d, dst = scratch_run(rehash(text, "C9", "C9"))
        try:
            r = subprocess.run([sys.executable, "-I", CHECK, "matrix", dst, "--rows", "C9"], capture_output=True,
                               text=True, env=no_git_env(), timeout=900)
        finally:
            shutil.rmtree(d)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        row = [l for l in r.stdout.splitlines() if l.startswith("| C9 |")]
        self.assertEqual(len(row), 1, r.stdout)
        cells = [c.strip() for c in row[0].strip("|").split("|")]
        # K1-K5; K5 is no longer PASS. From T-12b's swap on checker/ is checker-v8, whose rows have K6, K7 and K8
        # too (docs/checker-rules.md): a run the run gate refuses has every one of the eight INCONCLUSIVE
        self.assertEqual(cells[4:], ["INCONCLUSIVE"] * 8, row[0])
        self.assertIn("a6: - simd.C9: CLIENT at tick 1 device=motor access=w pid=1015828 is a write open with no WRITER "
                      "open right before it (R134 #1)", r.stdout)

    def test_r134_2_a_ctl_refusal_with_writer_held_1(self):
        """Finding 2: I1's ctl refusal says writer_held=1; ctl has no writer."""
        text = edit_section(self.text, "simd.I1",
                            "DENIED 3 device=ctl pid=1126422 type=default__ctl result=EPERM writer_held=0",
                            "DENIED 3 device=ctl pid=1126422 type=default__ctl result=EPERM writer_held=1")
        self.refused(rehash(text, "I1", "I1"),
                     "simd.I1: DENIED at tick 3 device=ctl has writer_held=1; a ctl refusal has writer_held=0 (R134 #2)")

    def test_r134_3_a_client_line_in_the_replay_section(self):
        """Finding 3: a CLIENT line inserted in simd.C7-replay after its FAULT F5 line (TEST D1 names that section)."""
        text = edit_section(self.text, "simd.C7-replay", "FAULT 0 F5 log_latency_ticks=8\r\n",
                            "FAULT 0 F5 log_latency_ticks=8\r\nCLIENT 0 device=log access=r pid=1 uid=0 gid=0 "
                            "type=default\r\n")
        self.refused(rehash(text, "D1", "C7-replay"),
                     "simd.C7-replay: CLIENT at tick 0 in a section that is not a live run (mode=replay): a replay has "
                     "no clients (R134 #3)")


def head(mode="live"):
    return "SCENARIO sha256=%s file=f1.scn name=f1-person ticks_total=700 mode=%s" % ("0" * 64, mode)


WRITER = "WRITER 3 open uid=1000 gid=1000 type=default__ctl"
CLIENT_W = "CLIENT 3 device=motor access=w pid=1001 uid=1000 gid=1000 type=default__ctl"


class R134OnePairingRule(unittest.TestCase):
    """R134 #1 on lines (host/a6_check.py writer_client_problems): a WRITER open is followed right away by its CLIENT
    line (the same tick, device=motor with write access, the WRITER's uid, gid and type, the SPAWN's controller pid),
    and a motor CLIENT line with write access is right after a WRITER open."""

    def problems(self, lines, pid="1001"):
        return a6_check.writer_client_problems("simd.X", [head(), "TRACE 3"] + lines, pid)

    def has(self, got, needle):
        self.assertTrue(any(needle in p for p in got), got)

    def test_a_pair_as_simd_writes_it(self):
        self.assertEqual(self.problems([WRITER, CLIENT_W, "CLIENT 3 device=lidar access=r pid=1001 uid=1000 gid=1000 "
                                                          "type=default__ctl"]), [])
        self.assertEqual(self.problems([WRITER, CLIENT_W.replace("access=w", "access=rw")]), [])

    def test_two_writers_each_with_its_line(self):
        self.assertEqual(self.problems([WRITER, CLIENT_W, "TRACE 4", "WRITER 4 close", "TRACE 5",
                                        WRITER.replace(" 3 ", " 5 "), CLIENT_W.replace(" 3 ", " 5 ")]), [])

    def test_the_client_line_missing_or_not_right_after(self):
        self.has(self.problems([WRITER]), "the WRITER open at tick 3 is not followed by its CLIENT line")
        self.has(self.problems([WRITER, "CLIENT 3 device=lidar access=r pid=1001 uid=1000 gid=1000 type=default__ctl",
                                CLIENT_W]), "the WRITER open at tick 3 is not followed by its CLIENT line")
        self.has(self.problems([WRITER, CLIENT_W.replace("access=w", "access=r")]),
                 "the WRITER open at tick 3 is not followed by its CLIENT line")

    def test_another_tick(self):
        got = self.problems([WRITER, CLIENT_W.replace("CLIENT 3 ", "CLIENT 4 ")])
        self.has(got, "the WRITER open at tick 3 is not followed by its CLIENT line")
        self.has(got, "CLIENT at tick 4 device=motor access=w pid=1001 is a write open with no WRITER open right before")

    def test_each_witness_field(self):
        for old, new in (("uid=1000 gid", "uid=0 gid"), ("gid=1000", "gid=1001"), ("type=default__ctl", "type=default")):
            with self.subTest(field=new):
                self.has(self.problems([WRITER, CLIENT_W.replace(old, new)]),
                         "the CLIENT line of the WRITER open at tick 3 has")
        self.has(self.problems(["WRITER 3 open", CLIENT_W]), "the WRITER's witness uid=None gid=None type=None")

    def test_the_pid_is_the_controllers(self):
        self.has(self.problems([WRITER, CLIENT_W], pid="1002"),
                 "the motor writer opened at tick 3 is pid 1001, the runner's SPAWN names controller_pid 1002 (R134 #1)")
        self.has(self.problems([WRITER, CLIENT_W], pid=None),
                 "the WRITER open at tick 3, with no runner record of the writer's pid (R134 #1)")

    def test_a_write_client_with_no_writer(self):
        self.has(self.problems([CLIENT_W]), "CLIENT at tick 3 device=motor access=w pid=1001 is a write open with no "
                                            "WRITER open right before it (R134 #1)")
        self.has(self.problems(["WRITER 3 close", CLIENT_W]), "is a write open with no WRITER open right before it")
        # a read-only motor open needs no writer (lab_test's and the runner's status opens)
        self.assertEqual(self.problems([CLIENT_W.replace("access=w", "access=r")]), [])


class R134TwoAndThreeOnLines(unittest.TestCase):
    """R134 #2 and #3 on lines (host/a6_check.py denied_problems), for a run made after T-03b."""

    def problems(self, lines, mode="live"):
        return a6_check.denied_problems("simd.X", [head(mode), "TRACE 3"] + lines, "lab-test", 700)

    def test_2_a_ctl_refusal_has_writer_held_0(self):
        ok = "DENIED 3 device=ctl pid=1001 type=default__ctl result=EPERM writer_held=0"
        self.assertEqual(self.problems([ok]), [])
        self.assertEqual(self.problems([ok.replace("writer_held=0", "writer_held=1")]),
                         ["simd.X: DENIED at tick 3 device=ctl has writer_held=1; a ctl refusal has writer_held=0 "
                          "(R134 #2)"])

    def test_2_a_motor_refusal_may_say_either(self):
        for held in ("0", "1"):
            self.assertEqual(self.problems(["DENIED 3 device=motor pid=1777 type=default__unapproved result=EPERM "
                                            "writer_held=" + held]), [])

    def test_3_a_client_line_only_in_a_live_section(self):
        line = "CLIENT 3 device=log access=w pid=1001 uid=1000 gid=1000 type=default__ctl"
        self.assertEqual(self.problems([line]), [])
        self.assertEqual(self.problems([line], mode="replay"),
                         ["simd.X: CLIENT at tick 3 in a section that is not a live run (mode=replay): a replay has no "
                          "clients (R134 #3)"])
        got = a6_check.denied_problems("simd.X", ["TRACE 3", line], "lab-test", 700)   # no SCENARIO line: no mode
        self.assertEqual(got, ["simd.X: CLIENT at tick 3 in a section that is not a live run (mode=None): a replay has "
                               "no clients (R134 #3)"])


class R134IsDocumented(unittest.TestCase):
    """docs/trace-format.md states each rule the evidence check now applies."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(REPO, "docs", "trace-format.md"), encoding="utf-8") as f:
            cls.doc = f.read()

    def test_the_three_rules(self):
        for needle in ("The evidence check also pairs every live motor WRITER open with the CLIENT line right after it",
                       "and as its `pid` the controller's pid on the runner's SPAWN line (the WRITER line carries no "
                       "pid; a WRITER open in a section with no runner record of the writer is refused)",
                       "It refuses a motor CLIENT line with write access that is not right after a WRITER open, and any "
                       "CLIENT line in a section that is not a live run (T-04b, R134 #1 and #3)",
                       "the evidence check refuses a ctl refusal with any other value, T-04b, R134 #2"):
            with self.subTest(needle=needle[:40]):
                self.assertIn(needle, self.doc)


if __name__ == "__main__":
    unittest.main()
