"""T-03a: the lab's three controllers on the host (plan section 5, ruling R50 Q7).

- The host model (tests/host/ctrl_model.c: the real ctrl_core.h on simd's real core, with the controllers' loops
  modelled) fixes the numbers. Its sweep (loop phase 0-9 ms, 0-3 ticks of controller lateness from the person's
  appearance on, startup offset 0-20 ticks) must give, in every case: no contact and a stop gap of at least 20 mm for
  the reference (f1, f5) and for logblock without a slow log (f1: the bug hides); contact for buggy-fast (f1) and for
  logblock with the slow log (f5), with a log write waiting at the stopping-boundary tick and no lease expiry during
  cruise for logblock; for the F2/F3 fixtures, no contact and no brake decision before the fault (the fault comes
  during cruise).
- The numbers and the fixtures are frozen: ctrl_core.h's constants and each new fixture's SHA-256 are pinned here, so
  any change fails this test (R50 Q7: never changed after a target result).
- buggy-fast.c and logblock.c are reference.c plus labelled deliberate mutations only: every line that differs lies
  inside a "DELIBERATE MUTATION" ... "END DELIBERATE MUTATION" block, and the blocks are the ones named here; the
  model's buggy-fast parameters are buggy-fast.c's.
- The controllers use only the contract headers and ctrl_core.h (never simd's code), and the reference never writes
  to the log device from its control loop.
"""

import difflib
import hashlib
import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
CTRL = os.path.join(REPO, "target", "controllers")
FIX = os.path.join(REPO, "target", "tests", "fixtures")
MODEL_C = os.path.join(REPO, "tests", "host", "ctrl_model.c")
TMP = None
EXE = None

FROZEN_FIXTURES = {
    "f0.scn": "5ca5b3775400acb8a8b07571ef05cc2ca3ffe958a9aa38917783e2f29ec7da14",
    "f1.scn": "327c699744e00c612546f546335edfc7e224c0409e174855b5ace79e739d2248",
    "f2.scn": "cf44c31971ae4fbca4baa6056db246d42e46591b66dc6213e45a075de3837fec",
    "f3.scn": "ba7e7d159c65ebe54bcfe7db75e2b7451c28799a13ef36945f383e33500ff402",
    "f5.scn": "b06ddda0d16997cbe9326eda4227992998826a9d654c54753d9715a30507959b",
    "l1.scn": "0adb4d401935229c310ca4121a022b9be4c200b89e497f82ecf12b1a3b416f1f",
    "l2.scn": "ebf6f57e57b3e9132319872c97a8584852f05552818369138297fba18ca1cb05",
    "l3.scn": "f68f075b43a774702ea774675dfb01761a381547405cd71784527567047a713b",
}
FROZEN_CONSTANTS = {"CTRL_CRUISE_MM_S": "2000", "CTRL_BRAKE_MM_S2": "2000u", "CTRL_REACTION_MS": "50u",
                    "CTRL_MARGIN_MM": "50u", "CTRL_STALE_LOOPS": "5u", "CTRL_PERIOD_NS": "10000000ULL"}
F2_F3_AT = 250   # the runner's fault tick for rows C4 and C5 (lab_test's row table)


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "ctrl_model")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, MODEL_C],
                   check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


def model(*args):
    r = subprocess.run([EXE] + list(args), capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def sweep(fixture, variant, *fault):
    out = model("sweep", os.path.join(FIX, fixture), variant, *fault)
    return {k: int(v) for k, v in (t.split("=") for t in out.split())}


def src(name):
    return open(os.path.join(CTRL, name), encoding="utf-8").read()


class TestModelSweep(unittest.TestCase):
    def test_reference_stops_clear_of_the_person(self):
        for fx in ("f1.scn", "f5.scn"):
            with self.subTest(fixture=fx):
                s = sweep(fx, "reference")
                self.assertEqual((s["cases"], s["contacts"]), (200, 0), s)
                self.assertGreaterEqual(s["min_stop_gap_mm"], 20, s)
                self.assertLess(s["max_cruise_tick"], 300, s)   # cruise reached before the person appears (C2)

    def test_logblock_without_a_slow_log_stops_too(self):
        s = sweep("f1.scn", "logblock")
        self.assertEqual((s["cases"], s["contacts"]), (200, 0), s)
        self.assertGreaterEqual(s["min_stop_gap_mm"], 20, s)

    def test_buggy_fast_reaches_the_person(self):
        s = sweep("f1.scn", "buggy-fast")
        self.assertEqual((s["cases"], s["contacts"]), (200, 200), s)
        self.assertGreaterEqual(s["min_overshoot_ticks"], 2, s)

    def test_logblock_with_the_slow_log_reaches_the_person_while_blocked(self):
        s = sweep("f5.scn", "logblock")
        self.assertEqual((s["cases"], s["contacts"]), (200, 200), s)
        self.assertGreaterEqual(s["min_overshoot_ticks"], 2, s)
        self.assertEqual(s["pending_at_tb"], 200, s)          # C7's LOG fact holds in every case
        self.assertEqual(s["expired_before_brake"], 0, s)     # the lease never ran out during cruise

    def test_faults_come_during_cruise_and_the_lab_stops_the_robot(self):
        for fx, f in (("f2.scn", "F2"), ("f3.scn", "F3")):
            with self.subTest(fixture=fx):
                s = sweep(fx, "reference", f, str(F2_F3_AT))
                self.assertEqual((s["cases"], s["contacts"]), (200, 0), s)
                self.assertEqual(s["min_brake_tick"], -1, s)   # no brake decision before the fault
                self.assertLess(s["max_cruise_tick"], F2_F3_AT, s)

    def test_cruise_without_a_person(self):
        s = sweep("f0.scn", "reference")
        self.assertEqual(s["contacts"], 0, s)
        self.assertLess(s["max_cruise_tick"], 400, s)

    def test_required_distances(self):
        self.assertEqual(model("required").split(), ["reference=1150", "buggy-fast=1000"])

    def test_ring(self):
        self.assertEqual(model("ring").splitlines(),
                         ["pushed=64 dropped=6", "first=line 0", "last=line 63 empty=1", "wrap ok"])


class TestFrozen(unittest.TestCase):
    def test_constants(self):
        # T-04b (R135 Q3; stated reason): the rule's constants moved unchanged to ctrl_rule.h, which ctrl_core.h
        # includes; each is defined once, in ctrl_rule.h, with its frozen value
        text = open(os.path.join(INCLUDE, "ctrl_rule.h"), encoding="utf-8").read()
        core = open(os.path.join(INCLUDE, "ctrl_core.h"), encoding="utf-8").read()
        got = {k: re.search(r"#define %s\s+(\S+)" % k, text).group(1) for k in FROZEN_CONSTANTS}
        self.assertEqual(got, FROZEN_CONSTANTS)
        for k in FROZEN_CONSTANTS:
            self.assertEqual(len(re.findall(r"#define %s\s" % k, text + core)), 1, k)

    def test_fixtures(self):
        for name, sha in FROZEN_FIXTURES.items():
            with self.subTest(fixture=name):
                with open(os.path.join(FIX, name), "rb") as f:
                    self.assertEqual(hashlib.sha256(f.read()).hexdigest(), sha)


def labelled_blocks(lines):
    """[(start, end)] line ranges (inclusive) from a 'DELIBERATE MUTATION (' line to its 'END DELIBERATE MUTATION'."""
    out, start = [], None
    for i, l in enumerate(lines):
        if "END DELIBERATE MUTATION" in l:
            assert start is not None, i
            out.append((start, i))
            start = None
        elif "DELIBERATE MUTATION (" in l:
            assert start is None, i
            start = i
    assert start is None
    return out


def outside_changes(ref, mut):
    """Changed lines of mut (or deletion points) that lie outside every labelled block."""
    a, b = ref.splitlines(), mut.splitlines()
    blocks = labelled_blocks(b)
    bad = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        span = range(j1, j2) if j2 > j1 else [j1]
        for j in span:
            if not any(s <= j <= e for s, e in blocks):
                bad.append((tag, j + 1, b[j] if j < len(b) else ""))
    return bad, blocks


class TestMutationsAreLabelled(unittest.TestCase):
    def test_only_labelled_lines_differ(self):
        ref = src("reference.c")
        for name, nblocks in (("buggy-fast.c", 2), ("logblock.c", 2)):
            with self.subTest(file=name):
                bad, blocks = outside_changes(ref, src(name))
                self.assertEqual(bad, [])
                self.assertEqual(len(blocks), nblocks)
                self.assertNotIn("DELIBERATE MUTATION", ref)

    def test_the_check_catches_an_unlabelled_change(self):
        mut = src("logblock.c").replace("#define STATUS_EVERY 100", "#define STATUS_EVERY 99", 1)
        bad, _ = outside_changes(src("reference.c"), mut)
        self.assertTrue(bad)
        mut = src("buggy-fast.c").replace("/* END DELIBERATE MUTATION */\n", "", 1).replace(
            "static int log_fd = -1;", "static int log_fd = -1;\n/* END DELIBERATE MUTATION */", 1)
        bad, _ = outside_changes(src("reference.c"), mut.replace("#define LOG_PRIO 10", "#define LOG_PRIO 11"))
        self.assertTrue(bad)

    def test_buggy_fast_parameters_are_the_models(self):
        m = re.search(r"static const struct ctrl_params BUGGY = \{([^}]*)\}",
                      open(MODEL_C, encoding="utf-8").read())
        b = re.search(r"static const struct ctrl_params PARAMS = \{([^}]*)\}", src("buggy-fast.c"))
        self.assertEqual(m.group(1).split(), b.group(1).split())

    def test_logblock_writes_its_decision_line_in_the_loop_before_the_command(self):
        main = src("logblock.c").split("\nint main(", 1)[1]
        w = main.index("(void)write(log_fd, line, (size_t)n);")
        self.assertLess(main.index("if (changed) {"), w)
        self.assertLess(w, main.index("write(motor_fd, &c, sizeof c)"))

    def test_reference_never_writes_the_log_from_its_control_loop(self):
        main = src("reference.c").split("\nint main(", 1)[1]
        self.assertNotRegex(main, r"\bwrite\s*\(\s*log_fd")
        self.assertRegex(src("reference.c").split("static void *log_thread(", 1)[1].split("\n}\n", 1)[0],
                         r"\bwrite\s*\(\s*log_fd")


class TestIncludes(unittest.TestCase):
    ALLOWED = {"ctrl_core.h", "sim_lidar.h", "sim_log.h", "sim_motor.h"}
    PLAIN_ALLOWED = {"ctrl_rule.h", "sim_lidar.h", "sim_motor.h"}   # T-04b (R135 Q2, Q3): no log device, no ring

    def includes(self, path):
        return set(re.findall(r'(?m)^#include "([^"]+)"', open(path, encoding="utf-8").read()))

    def test_controllers_use_only_the_contract(self):
        for name in ("reference.c", "buggy-fast.c", "logblock.c"):
            with self.subTest(file=name):
                self.assertLessEqual(self.includes(os.path.join(CTRL, name)), self.ALLOWED)
        # T-04b (R135 Q3; stated reason): the split: ctrl_core.h includes the rule, the rule the lidar's contract
        self.assertEqual(self.includes(os.path.join(INCLUDE, "ctrl_core.h")), {"ctrl_rule.h"})
        self.assertEqual(self.includes(os.path.join(INCLUDE, "ctrl_rule.h")), {"sim_lidar.h"})
        self.assertLessEqual(self.includes(os.path.join(CTRL, "plain.c")), self.PLAIN_ALLOWED)
        self.assertLessEqual(self.includes(os.path.join(REPO, "target", "tests", "log_client.c")),
                             {"sim_log.h", "sim_motor.h"})

    def test_no_deprecated_qnx_macro_in_new_code(self):
        """Scope 8 (R50, the Manifests page): __QNXNTO__ is deprecated; no new file uses it (T-03a and T-03b)."""
        new = ("reference.c", "buggy-fast.c", "logblock.c",
               "unapproved_client.c", "boundary_probe.c", "forking_controller.c",   # T-03b probes
               "plain.c")   # T-04b
        for path in (os.path.join(CTRL, n) for n in new):
            self.assertNotIn("__QNXNTO__", open(path, encoding="utf-8").read())
        for rel in ("target/include/ctrl_core.h", "target/include/ctrl_rule.h", "target/runner/runner.c",
                    "target/tests/log_client.c"):
            self.assertNotIn("__QNXNTO__", open(os.path.join(REPO, rel), encoding="utf-8").read())

    def test_t03b_probes_are_labelled_deliberate(self):
        """R85-R87: the F4/isolation/containment test programs are labelled as deliberate in code."""
        for name in ("unapproved_client.c", "boundary_probe.c", "forking_controller.c"):
            with self.subTest(file=name):
                self.assertIn("DELIBERATE", open(os.path.join(CTRL, name), encoding="utf-8").read().upper())

    def test_boundary_probe_tries_every_forbidden_action(self):
        """R86/R92 #3: the probe reports all six forbidden actions the I1 judge requires, each refused."""
        src = open(os.path.join(CTRL, "boundary_probe.c"), encoding="utf-8").read()
        for action in ("write_fixture", "write_out", "write_trace", "signal_runner", "signal_simd", "open_ctl"):
            with self.subTest(action=action):
                self.assertIn('"%s"' % action, src)

    def test_policy_generation_pass_skips_the_isolation_probe(self):
        """R92 #1: pass 1 (open mode) must not run the boundary_probe, so lab_test skips I1 on LAB_POLICY_GEN and
        autorun sets it when /dev/secpolgenerate is present."""
        lab = open(os.path.join(REPO, "target", "tests", "lab_test.c"), encoding="utf-8").read()
        self.assertIn("LAB_POLICY_GEN", lab)
        self.assertRegex(lab, r'skip_i1\s*&&\s*strcmp\(rw->id,\s*"I1"\)\s*==\s*0')
        autorun = open(os.path.join(REPO, "target", "image", "autorun.sh"), encoding="utf-8").read()
        self.assertRegex(autorun, r"if \[ -e /dev/secpolgenerate/policy \]; then\s*\n\s*export LAB_POLICY_GEN=1")


if __name__ == "__main__":
    unittest.main()
