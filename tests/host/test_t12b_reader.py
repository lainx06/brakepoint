"""T-12b plan step 4 (NEXT 117 item 2; plan sections 2.5, 2.6 and 8 step 4): checker8's row gate keeps what the timing
gate and the doubts read: CYCLE's values (k, deadline_ns, wall_ns, done_ns, msgs), the deploy manifest's git_commit
and staged lab policy blob, the runner's EXIT line whole, and lab_test's I1 descriptor report. Each case is a section
the T-12 harness (tests/host/test_t12_rules.py, loaded as a module) prints from a committed fixture, in a made-up
one-row run built here. Kept values are not judged here (the gates are plan steps 5 and 6). A test named test_red_*
fails on checker8 as it was before this step (docs/evidence/T-12b/step4/red.txt); the others pass on both."""
import importlib.util
import os
import re
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TESTS = os.path.join(REPO, "tests", "host")
T = None
COMMIT = "9a5e762c654d0160526bc71a251407c918f85ba7"
POLICY = "13c410b438e2ffb72876b7555d67b6f5b454cec1"
EXIT = ("EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=none killed_by_runner=1 group_gone=1 "
        "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=11 "
        "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0")


def setUpModule():
    global T
    spec = importlib.util.spec_from_file_location("t12b_reader_t12", os.path.join(TESTS, "test_t12_rules.py"))
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    T.setUpModule()


def tearDownModule():
    T.tearDownModule()


def manifest_lines(commit=COMMIT, policy=POLICY):
    out = []
    out += ["git_commit=%s" % commit] if commit is not None else []
    out += ["stage_blob %s target/secpol/lab-policy.txt stage/policy.txt ok" % policy] if policy is not None else []
    return out


def run_row(lines=None, exits=(EXIT,), man_extra=None, probe=None, label="R"):
    """checker8's row gate on a made-up one-row run of fixture f8-after: the row, or Refused raised. exits: the
    runner's EXIT lines; man_extra: the manifest's lines beside the fixture's and binaries' hashes (None: a commit
    and a policy line); probe: the lines of a boundary_probe.I1 section (None: no such section)."""
    scn, fault, own = T.fixture("f8-after")
    lines = own if lines is None else lines
    s = T.sha(scn)
    run = ("RUN scenario=%s scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s fault=%s "
           "args=0" % (os.path.basename(scn), s, T.CONTROLLER_SHA, T.SIMD_SHA, fault))
    text = ["=== CRASHLAB BEGIN runner." + label, run,
            "SPAWN simd_pid=10 controller_pid=11 controller_pgid=11 controller_tick=1 cred_uid=1000 cred_gid=1000 "
            "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0"] + list(exits) + [
            "=== CRASHLAB END runner.%s rc=0" % label, "=== CRASHLAB BEGIN simd." + label] + list(lines) + [
            "=== CRASHLAB END simd.%s rc=0" % label]
    if probe is not None:
        text += ["=== CRASHLAB BEGIN boundary_probe.I1"] + list(probe) + ["=== CRASHLAB END boundary_probe.I1 rc=0"]
    text += ["=== CRASHLAB DONE rc=0"]
    man = "%s  stage/fixtures/%s\n%s  stage/bin/reference\n%s  stage/bin/simd\n" % (
        s, os.path.basename(scn), T.CONTROLLER_SHA, T.SIMD_SHA)
    man += "".join(l + "\n" for l in (manifest_lines() if man_extra is None else man_extra))
    return T.M["v8"].read_row(T.M["e8"].parse("\n".join(text) + "\n", test_owner="lab_test"), man, label,
                              T.M["th"], os.path.dirname(scn))


def cycle_lines(lines):
    return [l for l in lines if l.startswith("CYCLE ")]


class Cycles(unittest.TestCase):
    longMessage = False

    def test_red_cycle_values_are_kept_as_printed(self):
        _, _, lines = T.fixture("f8-after")
        want = [tuple(int(x.split("=")[-1]) for x in l.split()[1:]) for l in cycle_lines(lines)]
        row = run_row()
        self.assertEqual(row.get("cycles"), want, "T12B-R1: the row keeps %r" % (row.get("cycles"),)[:80])

    def test_red_a_changed_wall_ns_is_the_value_kept(self):
        _, _, lines = T.fixture("f8-after")
        i = next(k for k, l in enumerate(lines) if l.startswith("CYCLE 7 "))
        old = re.search(r"wall_ns=([0-9]+)", lines[i]).group(1)
        lines = list(lines)
        lines[i] = lines[i].replace("wall_ns=%s" % old, "wall_ns=%d" % (int(old) + 6000000), 1)
        # T-12c (R415 item 3): the CYCLE line alone changed contradicts tick 7's TRACE line, and the row gate
        # refuses the row, naming the value the reader kept from the CYCLE line and the TRACE line's
        with self.assertRaises(T.M["v8"].Refused, msg="T12C-R2-alone: the row was read, no refusal") as cm:
            run_row(lines)
        self.assertIn("CYCLE 7 says wall_ns=%d, TRACE 7 says wall_ns=%s" % (int(old) + 6000000, old),
                      str(cm.exception), "T12C-R2-alone: %s" % cm.exception)
        # with tick 7's TRACE line given the same time (its last field), as simd writes them, the row is read
        j = next(k for k, l in enumerate(lines) if l.startswith("TRACE 7 "))
        self.assertTrue(lines[j].endswith(" " + old), "T12C-R2-harness: TRACE 7 is %r" % lines[j][-40:])
        lines[j] = lines[j][:-len(old)] + "%d" % (int(old) + 6000000)
        row = run_row(lines)
        got = [c for c in (row.get("cycles") or []) if c[0] == 7]
        self.assertEqual(got and got[0][2], int(old) + 6000000, "T12B-R2: cycle 7 kept as %r" % (got,))

    def test_a_section_short_of_one_cycle_line_is_still_refused(self):
        _, _, lines = T.fixture("f8-after")
        drop = next(l for l in lines if l.startswith("CYCLE 7 "))
        with self.assertRaises(T.M["v8"].Refused) as cm:
            run_row([l for l in lines if l != drop])
        self.assertIn("CYCLE lines, not one for each of ticks 0 ..", str(cm.exception), "T12B-R3: %s" % cm.exception)


class Manifest(unittest.TestCase):
    longMessage = False

    def test_red_commit_and_policy_are_kept(self):
        self.assertEqual(run_row().get("manifest"), {"git_commit": COMMIT, "policy_blob": POLICY}, "T12B-M1")

    def test_red_missing_repeated_or_malformed_lines_keep_none(self):
        cases = {
            "none": ([], {"git_commit": None, "policy_blob": None}),
            "two commits": (manifest_lines() + ["git_commit=" + "a" * 40], {"git_commit": None,
                                                                             "policy_blob": POLICY}),
            "short commit": (manifest_lines(commit=COMMIT[:39]), {"git_commit": None, "policy_blob": POLICY}),
            "policy not ok": (["git_commit=" + COMMIT, "stage_blob %s target/secpol/lab-policy.txt stage/policy.txt "
                               "MISMATCH" % POLICY], {"git_commit": COMMIT, "policy_blob": None}),
            "two policies": (manifest_lines() + ["stage_blob %s target/secpol/lab-policy.txt stage/policy.txt ok" %
                                                 ("b" * 40)], {"git_commit": COMMIT, "policy_blob": None}),
        }
        for name, (extra, want) in cases.items():
            with self.subTest(case=name):
                self.assertEqual(run_row(man_extra=extra).get("manifest"), want, "T12B-M2 %s" % name)


class ExitLine(unittest.TestCase):
    longMessage = False

    def test_red_the_exit_line_is_kept_whole(self):
        want = dict(t.split("=", 1) for t in EXIT.split()[1:])
        self.assertEqual(run_row().get("exit"), want, "T12B-E1")

    def test_red_two_exit_lines_keep_none(self):
        row = run_row(exits=(EXIT, EXIT.replace("timeout=0", "timeout=1")))
        self.assertIn("exit", row, "T12B-E2: the row has no exit key")
        self.assertIsNone(row["exit"], "T12B-E2: %r" % (row["exit"],))


class I1Report(unittest.TestCase):
    longMessage = False

    def test_red_the_descriptor_report_is_kept(self):
        probe = ["fd_open rc=5 errno=0", "fd_scan rc=1 errno=0", "fd_scan_check rc=3 errno=0", "euid rc=1000 errno=0",
                 "open_ctl rc=-1 errno=1", "a line of no report form"]
        got = run_row(probe=probe).get("i1_report")
        self.assertEqual(got, {"clean": True, "other": 1, "fd_open": [5], "fd_scan": [1], "fd_scan_check": [3]},
                         "T12B-I1: %r" % (got,))

    def test_red_not_attempted_is_kept_as_none_and_no_section_as_none(self):
        row = run_row(probe=["fd_scan not_attempted", "fd_scan_check rc=3 errno=0"])
        self.assertEqual(row.get("i1_report", {}).get("fd_scan"), [None], "T12B-I2: %r" % (row.get("i1_report"),))
        row = run_row()
        self.assertIn("i1_report", row, "T12B-I2: the row has no i1_report key")
        self.assertIsNone(row["i1_report"], "T12B-I2: %r" % (row["i1_report"],))


if __name__ == "__main__":
    unittest.main()
