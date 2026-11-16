"""T-03b (checker-v2, R88, R100): K5 on the committed T-03b lab runs.

Every committed T-03b lab run's row C9 (the F4 row) is read through the row gate and judged by K5 directly, without
the run gate: on a full run the lab's own gate (a6) refuses every one of these runs but the enforcing acceptance run
(docs/evidence/T-03b/m3-precheck.md, section 9), so K5's FAIL and INCONCLUSIVE cases on recorded evidence can only be
shown this way. Then the whole checker runs on copies of three of them, each copied under its own name into a
temporary folder (the run folders themselves are only read, never written): the enforcing run, whose K5 is PASS, and
the m22 and R97 runs, whose second motor writer the run gate catches first. The expected verdicts are the plan's
(plan.md, Milestone 3 addendum, M3.0 #4), fixed before checker-v2 was written."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "checker"))
import evidence_in as ei  # noqa: E402
import rules  # noqa: E402

RUNS = os.path.join(REPO, "docs", "evidence", "T-03b", "runs")
ENFORCING = "lab-20261115T211523Z"
CLOSE = "lab-20261116T021919Z"   # the close run (R102): K5 on its C9 through the row gate only; its run gate refuses it
R103 = "lab-20261116T034948Z"    # the R103 lab run: the same; its run gate refuses it for I1's FAIL (stat_log, report.md)
FINAL = "lab-20261116T155030Z"   # the final close run (R104 #2): 15/15, a6 PASS; checker-v2 equals the baseline
ROWS = "C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2"
NA = None
# the enforcing run's cells, K1-K5 (plan.md M3.4): C1-C8 as the owner's T-03a baseline, K5 not applying
ENFORCING_CELLS = {"C1": [NA, NA, NA, "PASS", NA], "C2": ["PASS", "PASS", NA, "PASS", NA],
                   "C3": ["FAIL", "FAIL", NA, "PASS", NA], "C4": ["PASS", "PASS", "PASS", "PASS", NA],
                   "C5": ["PASS", "PASS", "PASS", "PASS", NA], "C6": ["PASS", "PASS", NA, "PASS", NA],
                   "C7": ["FAIL", "FAIL", NA, "PASS", NA], "C8": ["PASS", "PASS", NA, "PASS", NA],
                   "C9": [NA, NA, NA, "PASS", "PASS"], "I1": [NA, NA, NA, "FAIL", NA],
                   "I2": ["PASS", "PASS", "PASS", "FAIL", NA]}
NO_WITNESS = re.compile(r"^the WRITER open at tick \d+ carries no uid/gid/type witness: who was given the motor is "
                        r"not recorded$")
NO_IDENTITY = "the runner's SPAWN line does not record the identity it gave the controller (numeric cred_uid and " \
              "cred_gid, and settypeid)"
ROOT_CONTROLLER = re.compile(r"^simd witnessed the motor open at tick \d+ as uid 0, gid 0, but the runner says it gave "
                             r"the controller \(type default__ctl\) uid 1000, gid 1000: who held the motor cannot be "
                             r"told$")


def k5_of(run):
    """K5 on row C9 of a committed run, through the row gate only (the run folder is read, not written)."""
    log, man, _, _ = ei.read_run(os.path.join(RUNS, run))
    row = ei.read_row(log, man, "C9", ei.load_thresholds())
    return rules.k5(row, ei.load_thresholds()["values"])


class EachRun(unittest.TestCase):
    def test_the_enforcing_acceptance_run_and_m24_pass(self):
        for run in (ENFORCING, "lab-m24-20261115T220356Z", CLOSE, R103, FINAL):
            with self.subTest(run=run):
                got = k5_of(run)
                self.assertEqual(got["verdict"], "PASS", got["reason"])
                f = got["facts"]
                self.assertEqual((f["controller_opens"], f["controller_uid"], f["controller_gid"], f["controller_type"],
                                  f["refusals"], f["refusals_no_writer"], f["refusals_writer_held"],
                                  f["refusals_writer_held_from_f4_tick"], f["refused_types"]),
                                 (1, 1000, 1000, "default__ctl", 32, 16, 16, 16, ["default__unapproved"]))
        f = k5_of(ENFORCING)["facts"]
        self.assertEqual((f["first_open_tick"], f["first_refusal_tick"], f["last_refusal_tick"], f["f4_tick"]),
                         (14, 3, 51, 40))

    def test_a_second_process_given_the_motor_fails(self):
        # m22 (the policy check skipped), the R97 open-mode run (the policy records, does not refuse), the R96
        # open-mode run (the same, every open witnessed uid 0): the second process held the motor 16 times
        for run, uid in (("lab-m22-20261115T213402Z", 1000), ("lab-m22-20261116T040632Z", 1000),
                         ("lab-20261115T202902Z", 1000), ("lab-20261115T195145Z", 0)):   # the second m22: R103
            with self.subTest(run=run):
                got = k5_of(run)
                self.assertEqual(got["verdict"], "FAIL", got["reason"])
                f = got["facts"]
                self.assertEqual((len(f["other_type_opens"]), f["first_other_type"], f["first_other_uid"],
                                  f["accepted_from_others"]), (16, "default__unapproved", uid, 0))
                self.assertEqual(got["chain"]["tick"], f["first_other_tick"])

    def test_m23_the_root_controller_is_inconclusive(self):
        got = k5_of("lab-m23-20261115T214900Z")
        self.assertEqual(got["verdict"], "INCONCLUSIVE")
        self.assertRegex(got["reason"], ROOT_CONTROLLER)

    def test_the_runs_before_the_witness_are_inconclusive(self):
        got = k5_of("lab-20261115T183132Z")                    # pass-1 run 2: SPAWN identity, plain WRITER opens
        self.assertEqual(got["verdict"], "INCONCLUSIVE")
        self.assertRegex(got["reason"], NO_WITNESS)
        for run in ("lab-20261115T170509Z", "lab-20261115T163055Z"):   # no SPAWN identity at all
            with self.subTest(run=run):
                got = k5_of(run)
                self.assertEqual((got["verdict"], got["reason"]), ("INCONCLUSIVE", NO_IDENTITY))

    def test_every_committed_t03b_lab_run_is_listed_here(self):
        # a run committed later must be added to this module, not silently left out (listing made for this test)
        listed = {ENFORCING, CLOSE, R103, FINAL, "lab-m22-20261116T040632Z", "lab-m24-20261115T220356Z", "lab-m22-20261115T213402Z", "lab-20261115T202902Z",
                  "lab-20261115T195145Z", "lab-m23-20261115T214900Z", "lab-20261115T183132Z", "lab-20261115T170509Z",
                  "lab-20261115T163055Z"}
        self.assertEqual({n for n in os.listdir(RUNS) if n.startswith("lab-")}, listed)


class WholeChecker(unittest.TestCase):
    """check.py matrix on copies of committed runs, each under its own name; the run gate runs for real."""

    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root)

    def matrix(self, run):
        runs = tempfile.mkdtemp(dir=self.root)
        folder = os.path.join(runs, run)
        shutil.copytree(os.path.join(RUNS, run), folder)
        out = os.path.join(runs, "out")
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}   # a6's replay refuses them (R43)
        p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "checker", "check.py"), "matrix", folder,
                            "--rows", ROWS, "--out", out], capture_output=True, text=True, timeout=900, env=env)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
            matrix = json.load(f)
        with open(os.path.join(out, "C9.json"), encoding="utf-8") as f:
            c9 = json.load(f)
        return matrix, c9

    def cells(self, matrix):
        return {r["row"]: [r["rules"][k]["verdict"] for k in ("K1", "K2", "K3", "K4", "K5")] for r in matrix["rows"]}

    def test_the_enforcing_run(self):
        matrix, c9 = self.matrix(ENFORCING)
        self.assertEqual(matrix["evidence"]["run_gate"], [])
        self.assertEqual(self.cells(matrix), ENFORCING_CELLS)
        row = next(r for r in matrix["rows"] if r["row"] == "C9")
        self.assertEqual((row["controller"], row["scenario"], row["fault"]), ("reference", "f4.scn", "F4@40"))
        k5 = c9["rules"][4]
        self.assertEqual(k5["sentence"], "PASS: only the run's controller was given the motor (1 open(s): uid 1000, "
                                         "gid 1000, type default__ctl), and a QNX security policy refused each of the "
                                         "32 attempts of a second process trying to drive the motor (EPERM): 16 while "
                                         "no one held it, 16 while the controller held it. This rule held in this run.")
        self.assertEqual(c9["run_scope"], "No rule broken in this run: this scenario, these faults, these assumptions.")

    def test_the_lab_gate_catches_a_second_motor_writer_first(self):
        # R100: on a full run the lab's own gate refuses these runs, so every rule is INCONCLUSIVE, never PASS
        for run in ("lab-m22-20261115T213402Z", "lab-20261115T202902Z"):
            with self.subTest(run=run):
                matrix, c9 = self.matrix(run)
                self.assertEqual({v for cells in self.cells(matrix).values() for v in cells}, {"INCONCLUSIVE"})
                self.assertTrue(matrix["evidence"]["run_gate"][0].startswith(
                    "the run gate did not accept run %s as an acceptance run" % run), matrix["evidence"]["run_gate"])
                self.assertIsNone(c9["run_scope"])


class CodexC4OnTheFinalRun(unittest.TestCase):
    """T-03c, R118 (Codex C4): the final T-03b run with simd.C9 cut to two DENIED lines, one per window, both moved to
    tick 999, TEST C9's trace_sha256 recomputed and its counts (32/16/16) left: through the row gate, K5 is
    INCONCLUSIVE, never PASS (checker-v2 gave PASS). The run folder is read, not written: the edit is made in memory."""

    def test_two_lines_at_tick_999(self):
        log, man, _, _ = ei.read_run(os.path.join(RUNS, FINAL))
        sec = log.sections["simd.C9"]
        kept, lines = {"0": False, "1": False}, []
        for l in sec["lines"]:
            if l.startswith("DENIED "):
                w = l[-1]
                if kept[w]:
                    continue
                kept[w] = True
                l = re.sub(r"^DENIED \d+ ", "DENIED 999 ", l)
            lines.append(l)
        self.assertEqual(sum(1 for l in lines if l.startswith("DENIED 999 ")), 2)
        sec["lines"] = lines
        got = rules.k5(ei.read_row(log, man, "C9", ei.load_thresholds()), ei.load_thresholds()["values"])
        self.assertEqual(got["verdict"], "INCONCLUSIVE", got)
        self.assertEqual(got["reason"], "a DENIED line is at tick 999, outside the run's ticks 0 .. 400: the refusal "
                                        "record contradicts itself")


if __name__ == "__main__":
    unittest.main()
