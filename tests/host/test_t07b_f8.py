"""T-07b M1 (card scope 3, acceptance A4; R328 item 3; R346 Q-D2; docs/evidence/T-07b/stop-3-design.md section (a)):
F8 in the core and in simd. No QNX code runs here.

What is checked:
- the core (target/include/sim_core.h through tests/host/sim_host.c's replay-new): a FAULT F8 line,
  `FAULT <tick> F8 signal=SIGKILL pgid=<n> sent=<0|1>`, is accept-log input as F2's and F3's and replays to itself at
  the scenario's f8_at_tick; the reader refuses another signal, a bad pgid or sent; the replay refuses (at the entry's
  tick) an F8 entry where the scenario declares no F8 or at another tick, and an F2 or F3 entry in a run that declares
  F8 (D7.2, as simd's arm);
- simd's source (target/sim/simd.c): the arm takes fault 8 only for the declared F8 at f8_at_tick and refuses F2/F3
  beside it; fire_fault leaves an F8 arm alone; fire_f8 sends SIGKILL to the armed group at its tick, records FAULT F8
  once and marks it; the tick handler calls fire_f8 right after fire_fault (tests/host/test_simd_source.py's guards,
  which now cover fire_f8, are each shown failing on a mutant here); fire_fault's lines that mutant m17's patch holds
  as context (docs/evidence/T-03a/mutants/m17.patch) are unchanged.
Each failure message starts with the test's tag.
"""

import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import test_simd_source as guard  # noqa: E402  (its checks, applied to mutated copies)

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HOST_C = os.path.join(REPO, "tests", "host", "sim_host.c")
SIMD = os.path.join(REPO, "target", "sim", "simd.c")
MARKS = os.path.join(REPO, "target", "include", "sim_marks.h")
M17 = os.path.join(REPO, "docs", "evidence", "T-03a", "mutants", "m17.patch")
TMP = None
EXE = None

BASE = ("name=p\nticks_total=20\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\nlidar_latency_ticks=2\n"
        "accel_mm_s2=1000\nbrake_mm_s2=2000\ncontract_version=5\n")
F8_7 = BASE + "f8_at_tick=7\n"
LINE = "FAULT 7 F8 signal=SIGKILL pgid=4321 sent=1"


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "sim_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, HOST_C],
                   check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


_n = [0]


def write(text):
    _n[0] += 1
    path = os.path.join(TMP.name, "f%d" % _n[0])
    with open(path, "w", encoding="ascii") as f:
        f.write(text)
    return path


def replay(scn, log):
    return subprocess.run([EXE, "replay-new", write(scn), write(log), "F"], capture_output=True, text=True, timeout=60)


def faults(out):
    return [l for l in out.splitlines() if l.startswith("FAULT ")]


class TestF8Replay(unittest.TestCase):
    def test_an_f8_line_replays_to_itself_at_its_tick(self):
        for sent in ("1", "0"):
            line = LINE[:-1] + sent
            with self.subTest(sent=sent):
                r = replay(F8_7, line + "\n")
                self.assertEqual(r.returncode, 0, "A4-f8-replay %s: %s" % (line, r.stdout[-400:] + r.stderr))
                self.assertEqual(faults(r.stdout), [line], "A4-f8-replay-line %s" % faults(r.stdout))
                summary = next(l for l in r.stdout.splitlines() if l.startswith("SUMMARY "))
                self.assertIn(" fault=1 ", summary + " ", "A4-f8-replay-count %s" % summary)

    def test_the_line_follows_its_tick_and_the_scenario_faults(self):
        # F7 at the same tick: its FAULT line (made from the scenario) comes before F8's (the runner's arm), as in a
        # live run, where F7's record is the step's and F8's is step 10's (R328 item 3: after the scenario's faults)
        scn = BASE + "f7_at_tick=7\nf7_ticks=3\nf7_priority=33\nf7_threads=1\nf8_at_tick=7\n"
        r = replay(scn, LINE + "\n")
        self.assertEqual(r.returncode, 0, "A4-f8-order %s" % (r.stdout[-400:] + r.stderr))
        self.assertEqual([l.split()[2] for l in faults(r.stdout) if l.split()[1] == "7"], ["F7", "F8"],
                         "A4-f8-order %s" % faults(r.stdout))
        lines = r.stdout.splitlines()
        i = lines.index(LINE)
        before = [l for l in lines[:i] if l.startswith("TRACE ")]
        self.assertTrue(before and before[-1].startswith("TRACE 7 "), "A4-f8-at-tick %s" % before[-1:])

    def test_the_reader_refuses_a_bad_f8_line(self):
        want = "not 'FAULT <tick> F2 signal=SIGKILL|F3 signal=SIGSTOP|F8 signal=SIGKILL pgid=<n> sent=<0|1>'"
        for line in ("FAULT 7 F8 signal=SIGSTOP pgid=4321 sent=1", "FAULT 7 F8 signal=SIGKILL pgid=1 sent=1",
                     "FAULT 7 F8 signal=SIGKILL pgid=4321 sent=2", "FAULT 7 F8 signal=SIGKILL pgid=4321",
                     "FAULT x F8 signal=SIGKILL pgid=4321 sent=1"):
            with self.subTest(line=line):
                r = replay(F8_7, line + "\n")
                self.assertEqual(r.returncode, 2, "A4-f8-read %s: %s" % (line, r.stdout[-300:]))
                self.assertIn(want, r.stdout + r.stderr, "A4-f8-read-why %s" % line)

    def test_the_replay_refuses_an_entry_the_scenario_does_not_allow(self):
        cases = [  # (scenario, entry, the reason the refusal names)
            (BASE, LINE, "FAULT F8 not at the scenario's f8_at_tick, R328 item 3"),
            (BASE + "f8_at_tick=8\n", LINE, "FAULT F8 not at the scenario's f8_at_tick, R328 item 3"),
            (F8_7, "FAULT 7 F2 signal=SIGKILL pgid=4321 sent=1", "FAULT F2 or F3 in a run that declares F8, D7.2"),
            (F8_7, "FAULT 5 F3 signal=SIGSTOP pgid=4321 sent=1", "FAULT F2 or F3 in a run that declares F8, D7.2"),
        ]
        for scn, entry, why in cases:
            with self.subTest(scn=scn[-16:], entry=entry):
                r = replay(scn, entry + "\n")
                self.assertEqual(r.returncode, 4, "A4-f8-rule %s: %s" % (entry, r.stdout[-300:] + r.stderr))
                tick = entry.split()[1]
                self.assertIn("replay entry on line 1 at tick %s refused (%s)" % (tick, why), r.stdout + r.stderr,
                              "A4-f8-rule-why %s" % entry)

    def test_f2_and_f3_entries_still_replay_without_f8(self):
        for entry in ("FAULT 7 F2 signal=SIGKILL pgid=4321 sent=1", "FAULT 7 F3 signal=SIGSTOP pgid=4321 sent=0"):
            with self.subTest(entry=entry):
                r = replay(BASE, entry + "\n")
                self.assertEqual(r.returncode, 0, "A4-f2f3 %s: %s" % (entry, r.stdout[-300:] + r.stderr))
                self.assertEqual(faults(r.stdout), [entry], "A4-f2f3-line")


def f8_problems(raw):
    """simd's F8 arm and delivery (R328 item 3; stop-3-design.md section (a))."""
    fns, p = guard.functions(guard.strip(raw)), []
    cw = fns.get("ctl_write", "")
    if not re.search(r"a\.fault\s*!=\s*SIM_FAULT_F2\s*&&\s*a\.fault\s*!=\s*SIM_FAULT_F3\s*&&\s*a\.fault\s*!=\s*"
                     r"SIM_FAULT_F8\s*\)", cw):
        p.append("ctl_write does not take fault 8 beside 2 and 3")
    if not re.search(r"if\s*\(\s*sim_f8_declared\s*\(\s*&S\.sc\s*\)\s*\?\s*a\.fault\s*!=\s*SIM_FAULT_F8\s*\|\|\s*"
                     r"a\.at_tick\s*!=\s*S\.sc\.f8_at_tick\s*:\s*a\.fault\s*==\s*SIM_FAULT_F8\s*\)\s*\{\s*"
                     r"return\s+EINVAL\s*;", cw):
        p.append("ctl_write does not refuse fault 8 off the scenario's f8_at_tick, or F2/F3 beside a declared F8")
    if not re.search(r"if\s*\(\s*!fault_armed\s*\|\|\s*S\.tick\s*!=\s*fault_arm\.at_tick\s*\|\|\s*fault_arm\.fault\s*"
                     r"==\s*SIM_FAULT_F8\s*\)\s*\{\s*return\s*;", fns.get("fire_fault", "")):
        p.append("fire_fault does not leave an F8 arm to fire_f8")
    f8 = fns.get("fire_f8", "")
    if not re.search(r"if\s*\(\s*!fault_armed\s*\|\|\s*fault_arm\.fault\s*!=\s*SIM_FAULT_F8\s*\|\|\s*S\.tick\s*!=\s*"
                     r"fault_arm\.at_tick\s*\)\s*\{\s*return\s*;", f8):
        p.append("fire_f8 does not fire only an F8 arm at its tick")
    if not re.search(r"\bkill\s*\(\s*-\s*\(pid_t\)\s*fault_arm\.pgid\s*,\s*SIGKILL\s*\)", f8):
        p.append("fire_f8 does not send SIGKILL to the armed group")
    if not re.search(r"\bsim_rule_fault\s*\(\s*&S\s*,\s*SIM_FAULT_F8\s*,\s*fault_arm\.pgid\s*,", f8):
        p.append("fire_f8 does not record FAULT F8 for the armed group")
    if not re.search(r"\bfault_armed\s*=\s*0\s*;", f8):
        p.append("fire_f8 does not disarm (delivered once)")
    return p


def m17_lines():
    """The lines mutant m17's hunk holds as context or changes ('-'), in order, without the patch's leading column."""
    with open(M17, encoding="utf-8") as f:
        body = f.read().split("@@", 2)[2].split("\n", 1)[1]
    return [l[1:] for l in body.splitlines() if l[:1] in (" ", "-") and l[1:].strip()][:4]


class TestF8Simd(unittest.TestCase):
    def setUp(self):
        with open(SIMD, encoding="utf-8") as f:
            self.simd = f.read()
        with open(MARKS, encoding="utf-8") as f:
            self.marks = f.read()

    def all_problems(self, text):
        return (f8_problems(text) + guard.handler_problems(text) + guard.deferral_problems(text) +
                guard.marks_problems(text, self.marks))

    def test_the_real_source(self):
        self.assertEqual(self.all_problems(self.simd), [], "A4-f8-simd")

    def test_m17_context_is_unchanged(self):
        want = m17_lines()
        self.assertEqual(len(want), 4, "A4-m17-lines %s" % want)
        self.assertIn("\n".join(want) + "\n", self.simd, "A4-m17-context %s" % want)

    def mutated(self, old, new):
        self.assertEqual(self.simd.count(old), 1, "A4-anchor-once %r" % old)
        return self.simd.replace(old, new)

    def test_each_condition_fails_once(self):
        cases = [  # (old, new, the problem it must give)
            (" && a.fault != SIM_FAULT_F8) || a.reserved", ") || a.reserved", "does not take fault 8"),
            ("a.fault != SIM_FAULT_F8 || a.at_tick != S.sc.f8_at_tick :", "a.fault != SIM_FAULT_F8 :",
             "does not refuse fault 8 off"),
            ("S.sc.f8_at_tick :\n                                 a.fault == SIM_FAULT_F8) {",
             "S.sc.f8_at_tick :\n                                 0) {", "does not refuse fault 8 off"),
            (" || fault_arm.fault == SIM_FAULT_F8) {   /* T-07b: fire_f8's */", ") {",
             "fire_fault does not leave an F8 arm"),
            ("fault_arm.fault != SIM_FAULT_F8 || S.tick != fault_arm.at_tick) {", "fault_arm.fault != SIM_FAULT_F8) {",
             "fire_f8 does not fire only an F8 arm"),
            ("kill(-(pid_t)fault_arm.pgid, SIGKILL) == 0;", "kill(-(pid_t)fault_arm.pgid, SIGSTOP) == 0;",
             "fire_f8 does not send SIGKILL"),
            ("kill(-(pid_t)fault_arm.pgid, SIGKILL) == 0;", "kill((pid_t)fault_arm.pgid, SIGKILL) == 0;",
             "fire_f8 does not signal the process group"),
            ("sim_rule_fault(&S, SIM_FAULT_F8, fault_arm.pgid", "sim_rule_fault(&S, SIM_FAULT_F2, fault_arm.pgid",
             "fire_f8 does not record FAULT F8"),
            ("    fault_armed = 0;   /* F8 is delivered once */\n", "", "fire_f8 does not disarm"),
            ("    sim_rule_fault(&S, SIM_FAULT_F8, fault_arm.pgid, ok ? 1u : 0u, 0);\n"
             "    fault_armed = 0;   /* F8 is delivered once */\n"
             "    (void)sim_marks_faults(&S, &marked_rec, mark);   /* its fault mark (8), if it was recorded */\n",
             "    (void)sim_marks_faults(&S, &marked_rec, mark);   /* its fault mark (8), if it was recorded */\n"
             "    sim_rule_fault(&S, SIM_FAULT_F8, fault_arm.pgid, ok ? 1u : 0u, 0);\n"
             "    fault_armed = 0;   /* F8 is delivered once */\n", "fire_f8 does not mark its fault after"),
            ("    fire_f8();          /* T-07b", "    /* removed */          /* T-07b", "on_tick calls"),
            ("    int ok;\n\n    if (!fault_armed || fault_arm.fault != SIM_FAULT_F8",
             "    int ok;\n\n    printf(\"f8\");\n    if (!fault_armed || fault_arm.fault != SIM_FAULT_F8",
             "I/O in fire_f8"),
        ]
        for old, new, needle in cases:
            with self.subTest(needle=needle, old=old[:40]):
                problems = self.all_problems(self.mutated(old, new))
                self.assertTrue(any(needle in q for q in problems), "A4-mutant %s: %s" % (needle, problems))

    def test_the_m17_check_sees_a_change(self):
        old = "    sig = fault_arm.fault == SIM_FAULT_F2 ? SIGKILL : SIGSTOP;\n"
        changed = self.mutated(old, "    sig = fault_arm.fault == SIM_FAULT_F3 ? SIGSTOP : SIGKILL;\n")
        self.assertNotIn("\n".join(m17_lines()) + "\n", changed, "A4-m17-seed")


if __name__ == "__main__":
    unittest.main()
