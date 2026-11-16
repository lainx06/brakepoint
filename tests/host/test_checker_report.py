"""T-04a: the checker end to end (checker/check.py) and its outputs (checker/report.py).

The whole pipeline runs on a made-up lab run whose sections the real core printed (tests/host/checker_lab.py): the
run gate (the lab's real evidence check, replay included), the row gate, the rules, the reports. Then missing or
broken evidence is shown to give INCONCLUSIVE and never PASS, on one-change copies (acceptance A3; the same edits are
shown on copies of the recorded run in the calibration step). No recorded lab run is read here."""

import argparse
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import checker_lab as cl  # noqa: E402
import check  # noqa: E402
import evidence_in as ei  # noqa: E402
import report  # noqa: E402
import rules  # noqa: E402

ROWS = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]
NA = None
# the made-up run: C3 and C7 brake at tick 504 (contact), every other row in time; K1, K2, K3, K4, K5 per row
# (T-03b, R88: K5 added; it applies to none of C1-C8, which declare no F4)
EXPECTED = {"C1": [NA, NA, NA, "PASS", NA], "C2": ["PASS", "PASS", NA, "PASS", NA],
            "C3": ["FAIL", "FAIL", NA, "PASS", NA], "C4": ["PASS", "PASS", "PASS", "PASS", NA],
            "C5": ["PASS", "PASS", "PASS", "PASS", NA], "C6": ["PASS", "PASS", NA, "PASS", NA],
            "C7": ["FAIL", "FAIL", NA, "PASS", NA], "C8": ["PASS", "PASS", NA, "PASS", NA]}
RULES5 = ("K1", "K2", "K3", "K4", "K5")
BANNED = re.compile(r"\b(proven|verified|safe|secure|guaranteed|certified|real-time)\b", re.IGNORECASE)


def verdicts(run):
    return {e["row"]: [r["verdict"] for r in e["results"]] for e in run["rows"]}


class Words(unittest.TestCase):
    def test_metres(self):
        self.assertEqual([report.metres(v, "up") for v in (0, 1, 10000, 10001, 130000, 1040000)],
                         ["0.00", "0.01", "0.01", "0.02", "0.13", "1.04"])
        self.assertEqual([report.metres(v, "down") for v in (0, 9999, 10000, 59999, 2790000, -1, -4400)],
                         ["0.00", "0.00", "0.01", "0.05", "2.79", "-0.01", "-0.01"])
        self.assertEqual([report.metres(v, "nearest") for v in (0, 4999, 5000, 560000, 1995000, -5000, -4999, -2000000)],
                         ["0.00", "0.00", "0.01", "0.56", "2.00", "-0.01", "0.00", "-2.00"])

    def result(self, rule, verdict, facts=None, reason="", applies=True):
        return {"rule": rule, "applies": applies, "verdict": verdict, "reason": reason, "facts": facts or {},
                "chain": None}

    def test_the_fixed_sentences(self):
        k2 = {"largest_shortfall_um": 130000, "braked_late": True, "broken_at_first_report": False,
              "first_report_tick": 302}
        k3 = {"fault": "F3", "fault_tick": 250, "break_tick": 260, "v_um_s": -2000000, "allowed_um_s": 1980000}
        # T-03b (B-T05-01, R88, R100 Q-M3-4): a PASS sentence says only that this rule held; the run-scope line is the
        # row report's, once (Pipeline.test_the_run_scope_line). Until checker-v2 every PASS ended with that line.
        scope = " This rule held in this run."
        cases = [
            (self.result("K1", "FAIL", {"contact_tick": 576, "v_um_s": 560000}),
             "FAIL: the robot reached the person at tick 576, still moving at 0.56 m/s."),
            (self.result("K2", "FAIL", k2), "FAIL: the robot braked 0.13 m too late."),
            (self.result("K2", "FAIL", dict(k2, braked_late=False, largest_shortfall_um=130001)),
             "FAIL: the robot came 0.14 m closer to the person than its stopping distance allows."),
            (self.result("K2", "FAIL", dict(k2, broken_at_first_report=True, largest_shortfall_um=30000)),
             "FAIL: the robot braked 0.03 m too late. The rule was already broken when the lidar first reported the "
             "person (tick 302): no command could have kept it in this run."),
            (self.result("K3", "FAIL", k3),
             "FAIL: after the controller was frozen (F3) at tick 250, the robot did not stop as the lease and the "
             "braking limit require: at tick 260 its speed was 2.00 m/s and at most 1.98 m/s was allowed."),
            (self.result("K3", "FAIL", dict(k3, fault="F2")),
             "FAIL: after the controller was killed (F2) at tick 250, the robot did not stop as the lease and the "
             "braking limit require: at tick 260 its speed was 2.00 m/s and at most 1.98 m/s was allowed."),
            (self.result("K4", "FAIL", {"task_speed_um_s": 2000000, "top_speed_um_s": 1500000}),
             "FAIL (no progress): the robot never reached its task speed of 2.00 m/s; its top speed was 1.50 m/s."),
            (self.result("K1", "PASS", {"contact_tick": None}), "PASS: the robot never touched the person." + scope),
            (self.result("K2", "PASS", {"smallest_slack_um": 10999, "smallest_slack_tick": 497, "final_gap_um": 60000}),
             "PASS: the robot always kept its stopping distance: the least it had in hand was 0.01 m at tick 497, and "
             "it ended 0.06 m from the person." + scope),
            (self.result("K3", "PASS", {"fault": "F2", "fault_tick": 250, "standstill_tick": 350,
                                        "latest_standstill_tick": 351}),
             "PASS: after the controller was killed (F2) at tick 250, the robot was at a standstill from tick 350 "
             "(tick 351 at the latest was allowed) and did not move again." + scope),
            (self.result("K4", "PASS", {"task_speed_um_s": 2000000, "first_tick_at_task_speed": 200}),
             "PASS: the robot reached its task speed of 2.00 m/s at tick 200." + scope),
            (self.result("K3", "INCONCLUSIVE", reason="the section has 0 FAULT F2/F3 lines (exactly 1 needed)"),
             "INCONCLUSIVE: the section has 0 FAULT F2/F3 lines (exactly 1 needed). Missing or incomplete evidence is "
             "never PASS."),
            (self.result("K1", None, reason="the scenario has no person", applies=False),
             "Does not apply: the scenario has no person."),
        ]
        for result, want in cases:
            with self.subTest(want=want[:50]):
                self.assertEqual(report.sentence(result), want)

    def test_k5_sentences(self):
        # T-03b (checker-v2, R88, R89 wording): "a second process trying to drive the motor", "a QNX security policy"
        passed = {"f4_tick": 40, "controller_uid": 1000, "controller_gid": 1000, "controller_type": "default__ctl",
                  "controller_opens": 1, "first_open_tick": 14, "refusals": 32, "refusals_no_writer": 16,
                  "refusals_writer_held": 16, "refusals_writer_held_from_f4_tick": 16, "first_refusal_tick": 3,
                  "last_refusal_tick": 51, "refused_types": ["default__unapproved"], "denied_of_controller_type": 0}
        failed = {"f4_tick": 40, "controller_uid": 1000, "controller_gid": 1000, "controller_type": "default__ctl",
                  "other_type_opens": [], "first_other_tick": 3, "first_other_uid": 1000, "first_other_gid": 1000,
                  "first_other_type": "default__unapproved", "accepted_from_others": 2}
        cases = [
            (self.result("K5", "PASS", passed),
             "PASS: only the run's controller was given the motor (1 open(s): uid 1000, gid 1000, type default__ctl), "
             "and a QNX security policy refused each of the 32 attempts of a second process trying to drive the motor "
             "(EPERM): 16 while no one held it, 16 while the controller held it. This rule held in this run."),
            (self.result("K5", "FAIL", failed),
             "FAIL: a second process was given the motor: at tick 3 simd let type default__unapproved (uid 1000, gid "
             "1000) open /dev/sim/motor for writing, not the run's controller (type default__ctl); simd accepted 2 of "
             "its commands."),
            (self.result("K5", None, reason="the scenario declares no F4", applies=False),
             "Does not apply: the scenario declares no F4."),
            (self.result("K5", "INCONCLUSIVE", reason="the section has 0 FAULT F4 lines (exactly 1 needed)"),
             "INCONCLUSIVE: the section has 0 FAULT F4 lines (exactly 1 needed). Missing or incomplete evidence is "
             "never PASS."),
        ]
        for result, want in cases:
            with self.subTest(want=want[:50]):
                self.assertEqual(report.sentence(result), want)
        self.assertEqual(report.RULE_TITLES["K5"], "Second process refused")

    def test_a_matrix_cell_never_shows_does_not_apply_as_pass(self):
        self.assertEqual(report.cell(self.result("K1", None, applies=False)), "does not apply")
        self.assertEqual([report.cell(self.result("K1", v)) for v in ("PASS", "FAIL", "INCONCLUSIVE")],
                         ["PASS", "FAIL", "INCONCLUSIVE"])

    def test_rows_argument(self):
        self.assertEqual(check.parse_rows("C1,C2,C7-replay"), ["C1", "C2", "C7-replay"])
        for bad in ("", "C1,,C2", "C1,C1", "C 1", "../x", "C1," + "x" * 25):
            with self.subTest(rows=bad), self.assertRaises(argparse.ArgumentTypeError):
                check.parse_rows(bad)


class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = cl.lab_run_files()
        cls.runs = cl.new_runs_dir()
        cls.folder = cl.write_run(cls.runs, cls.files)
        cls.judged = check.judge_run(cls.folder, ROWS)

    def copy(self, name, old, new, section=None):
        """A run folder with one change in one file (inside `section` of the serial log, if named)."""
        files = dict(self.files)
        text = files[name]
        if section is None:
            self.assertEqual(text.count(old), 1, old)
            files[name] = text.replace(old, new)
        else:
            begin = text.index("=== CRASHLAB BEGIN %s\n" % section)
            end = text.index("=== CRASHLAB END %s " % section)
            self.assertEqual(text[begin:end].count(old), 1, old)
            files[name] = text[:begin] + text[begin:end].replace(old, new) + text[end:]
        runs = cl.new_runs_dir()
        self.addCleanup(shutil.rmtree, runs)
        return cl.write_run(runs, files)

    def assert_all_inconclusive(self, run, reason_start):
        for entry in run["rows"]:
            self.assertIsNone(entry["identity"])
            for r in entry["results"]:
                self.assertEqual((r["verdict"], r["applies"], r["facts"], r["chain"]), ("INCONCLUSIVE", None, {}, None))
                self.assertTrue(r["reason"].startswith(reason_start), r["reason"])
        self.assertEqual([r["rule"] for r in run["rows"][0]["results"]], list(RULES5))   # T-03b: K5 too
        self.assertEqual(run["errors"], 0)

    # --- the made-up run -------------------------------------------------------------------------------------------
    def test_verdicts_of_the_made_up_run(self):
        self.assertEqual(verdicts(self.judged), EXPECTED)
        self.assertEqual((self.judged["errors"], self.judged["run_gate"], self.judged["gate_ran"]), (0, [], True))
        # T-03b: the acceptance run now also carries the F4/isolation/containment rows; the checker is asked only for
        # C1-C8, so C9/I1/I2 are listed as present-but-not-judged (checker-v2 judges F4 separately).
        self.assertEqual(self.judged["not_judged"],
                         ["simd.C7-replay", "simd.C9", "simd.I1", "simd.I2", "simd.L1", "simd.L2", "simd.L3"])
        c4 = self.judged["rows"][3]
        self.assertEqual(c4["identity"], {"controller": "reference", "controller_sha256": cl.bin_sha("reference"),
                                          "scenario": "f2.scn", "scenario_sha256": cl.lab().sha_file("f2.scn"),
                                          "fault": "F2", "at_tick": 250})
        self.assertEqual([r["applies"] for r in self.judged["rows"][0]["results"]],
                         [False, False, False, True, False])                  # T-03b: K5 does not apply to C1

    def test_command_line_writes_deterministic_reports(self):
        out = [os.path.join(self.runs, "out1"), os.path.join(self.runs, "out2")]
        for folder in out:
            p = subprocess.run([sys.executable, "-I", os.path.join(cl.REPO, "checker", "check.py"), "matrix",
                                self.folder, "--rows", ",".join(ROWS), "--out", folder], capture_output=True, text=True,
                               timeout=300)
            self.assertEqual((p.returncode, p.stderr), (0, ""))
        names = sorted(os.listdir(out[0]))
        self.assertEqual(names, sorted(["matrix.json", "matrix.md"] + [r + e for r in ROWS for e in (".json", ".md")]))
        texts = {}
        for name in names:
            with open(os.path.join(out[0], name), "rb") as f:
                texts[name] = f.read()
            with open(os.path.join(out[1], name), "rb") as f:
                self.assertTrue(texts[name])                               # non-empty before "identical"
                self.assertEqual(f.read(), texts[name], name)
        self.assertIn(texts["matrix.md"].decode(), p.stdout)
        matrix = json.loads(texts["matrix.json"])
        self.assertEqual({r["row"]: [r["rules"][k]["verdict"] for k in RULES5] for r in matrix["rows"]}, EXPECTED)
        self.assertEqual(matrix["rows"][3]["fault"], "F2@250")
        self.assertEqual(matrix["rows"][0]["rules"]["K1"], {"applies": False, "verdict": None})
        with open(ei.THRESHOLDS, "rb") as f:
            self.assertEqual(matrix["thresholds_sha256"], cl.sha_bytes(f.read()))
        for name, data in texts.items():
            text = data.decode("utf-8")
            with self.subTest(file=name):
                self.assertNotIn(cl.tmp(), text)                           # no absolute path, no clock
                self.assertNotIn(cl.REPO, text)
                self.assertNotIn(os.path.expanduser("~"), text)
                self.assertIsNone(BANNED.search(text), BANNED.search(text))
                self.assertIn("in emulation, under these assumptions", text)

    def test_json_holds_only_the_three_verdict_words(self):
        for entry in self.judged["rows"]:
            obj, md = report.row_report(self.judged, entry)
            for r in obj["rules"]:
                self.assertIn(r["verdict"], ("PASS", "FAIL", "INCONCLUSIVE", None))
                self.assertEqual(r["verdict"] is None, r["applies"] is False)
                self.assertEqual(r["sentence"].split(":")[0].split(" (")[0],
                                 "Does not apply" if r["verdict"] is None else r["verdict"])

    def test_a_fail_report_leads_with_the_sentence_and_carries_its_chain(self):
        entry = next(e for e in self.judged["rows"] if e["row"] == "C7")
        obj, md = report.row_report(self.judged, entry)
        k2 = obj["rules"][1]
        self.assertEqual(k2["sentence"], "FAIL: the robot braked 0.13 m too late.")
        self.assertEqual(k2["chain"]["pending_log_writes"],
                         [{"tick": 496, "bytes": 40, "outcome": "replied", "done_tick": 504}])
        lines = md.split("\n")
        i = lines.index("## K2 Stops within the envelope")
        self.assertEqual(lines[i + 2], "FAIL: the robot braked 0.13 m too late.")      # the plain sentence first
        self.assertEqual(lines[i + 4], "Numbers:")
        self.assertIn("- `largest_shortfall_um`: 130000", lines)
        chain = lines.index("Evidence chain:", i)
        self.assertEqual(lines[chain + 1:chain + 7], [
            "1. Rule K2, at tick 498.",
            "2. Last command accepted before that tick: tick 497, seq 498, velocity 2000 mm/s.",
            "3. Plant state at that tick: front at 7970000 um, velocity 2000000 um/s, motor state OK, reported range "
            "1070 mm, true range 1030 mm.",
            "4. Braking started: tick 505.",
            "5. Result: FAIL: the robot braked 0.13 m too late.",
            "6. Log writes waiting for their reply at that tick (a fact; the checker does not say this is the cause): "
            "40 bytes accepted at tick 496, replied at tick 504."])
        self.assertIn("6. Log writes waiting for their reply at that tick: none.", lines)   # K1's chain, at tick 576
        self.assertIn("| `logblock` (sha256 `%s`) | `f5.scn` (sha256 `%s`) | none |" % (
            cl.bin_sha("logblock"), cl.lab().sha_file("f5.scn")), lines)

    def test_the_run_scope_line(self):
        # B-T05-01 (T-03b, R88): "No rule broken in this run: ..." once per row report, and only when every rule that
        # applies is PASS; never inside a rule's sentence
        scope = "No rule broken in this run: this scenario, these faults, these assumptions."
        withheld = {"C3": ["K1 FAIL", "K2 FAIL"], "C7": ["K1 FAIL", "K2 FAIL"]}
        for entry in self.judged["rows"]:
            obj, md = report.row_report(self.judged, entry)
            with self.subTest(row=entry["row"]):
                for r in obj["rules"]:
                    self.assertNotIn("No rule broken", r["sentence"])
                lines = md.split("\n")
                i = lines.index("## This run")
                self.assertLess(i, lines.index("## Assumptions"))
                if entry["row"] in withheld:
                    self.assertEqual((obj["run_scope"], obj["run_scope_withheld"]), (None, withheld[entry["row"]]))
                    self.assertEqual(lines[i + 2], "No run-scope statement: K1 FAIL, K2 FAIL.")
                    self.assertNotIn(scope, md)
                else:
                    self.assertEqual((obj["run_scope"], obj["run_scope_withheld"]), (scope, []))
                    self.assertEqual(lines[i + 2], scope)
                    self.assertEqual(md.count(scope), 1)
        # C7's K4 PASS, the B-T05-01 case: its sentence no longer says that no rule broke
        c7 = report.row_report(self.judged, next(e for e in self.judged["rows"] if e["row"] == "C7"))[0]
        self.assertEqual(c7["rules"][3]["sentence"], "PASS: the robot reached its task speed of 2.00 m/s at tick 200. "
                                                     "This rule held in this run.")
        # a row whose evidence was refused: nothing held, so nothing is stated
        run = check.judge_run(self.copy("result.txt", "status=COMPLETE", "status=TIMEOUT"), ["C2"])
        obj, md = report.row_report(run, run["rows"][0])
        self.assertEqual((obj["run_scope"], obj["run_scope_withheld"]),
                         (None, ["%s INCONCLUSIVE" % k for k in RULES5]))
        self.assertIn("No run-scope statement: K1 INCONCLUSIVE, K2 INCONCLUSIVE, K3 INCONCLUSIVE, K4 INCONCLUSIVE, "
                      "K5 INCONCLUSIVE.", md.split("\n"))

    def test_the_k5_column_and_the_opening_lines(self):
        obj, md = report.matrix(self.judged)
        lines = md.split("\n")
        self.assertIn("| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop "
                      "| K4 Progress | K5 Second process refused |", lines)
        self.assertIn("Each verdict is about what simd recorded in one row, in emulation, under these assumptions (listed "
                      "in each row's report): the simulated robot's motion (K1-K4) and which process was given or "
                      "refused the motor (K5). A PASS means that rule held in that row; it says nothing beyond it.", lines)
        self.assertEqual(obj["rows"][0]["rules"]["K5"], {"applies": False, "verdict": None})
        row_md = report.row_report(self.judged, self.judged["rows"][0])[1].split("\n")
        self.assertIn("The verdicts below are about what simd recorded in this one run, in emulation, under these "
                      "assumptions (listed at the end): the simulated robot's motion (K1-K4) and which process was given "
                      "or refused the motor (K5). Ticks are simulation time.", row_md)
        self.assertIn("## K5 Second process refused", row_md)
        self.assertIn("Does not apply: the scenario declares no F4.", row_md)

    def test_a_k5_fail_report_carries_its_own_chain(self):
        entry = dict(self.judged["rows"][0])
        state = {"x_um": 0, "v_um_s": 0, "motor_state": "IDLE", "range_reported_mm": 10000, "range_true_mm": 10000}
        fail = {"rule": "K5", "applies": True, "verdict": "FAIL", "reason": "",
                "facts": {"f4_tick": 40, "controller_uid": 1000, "controller_gid": 1000, "controller_type": "default__ctl",
                          "other_type_opens": [], "first_other_tick": 3, "first_other_uid": 1000,
                          "first_other_gid": 1000, "first_other_type": "default__unapproved", "accepted_from_others": 3},
                "chain": {"tick": 3, "client": {"uid": 1000, "gid": 1000, "type": "default__unapproved"},
                          "controller": {"uid": 1000, "gid": 1000, "type": "default__ctl"}, "accepted": 3,
                          "first_accepted": {"tick": 4, "seq": 1, "velocity_mm_s": 2000}, "state": state}}
        entry["results"] = entry["results"][:4] + [fail]
        obj, md = report.row_report(self.judged, entry)
        lines = md.split("\n")
        chain = lines.index("Evidence chain:", lines.index("## K5 Second process refused"))
        self.assertEqual(lines[chain + 1:chain + 6], [
            "1. Rule K5, at tick 3.",
            "2. The open: simd let uid 1000, gid 1000, type default__unapproved open /dev/sim/motor for writing; the "
            "run's controller is uid 1000, gid 1000, type default__ctl.",
            "3. Commands accepted while that client held the motor: 3, the first at tick 4, seq 1, velocity 2000 mm/s.",
            "4. Plant state at that tick: front at 0 um, velocity 0 um/s, motor state IDLE, reported range 10000 mm, "
            "true range 10000 mm.",
            "5. Result: " + obj["rules"][4]["sentence"]])
        self.assertEqual(lines[chain + 6], "")                            # no braking item, no log item
        fail["chain"] = dict(fail["chain"], accepted=0, first_accepted=None)
        lines = report.row_report(self.judged, entry)[1].split("\n")
        self.assertIn("3. Commands accepted while that client held the motor: none.", lines)

    def test_every_report_lists_its_assumptions(self):
        entry = next(e for e in self.judged["rows"] if e["row"] == "C5")
        obj, md = report.row_report(self.judged, entry)
        listed = {a["name"]: a["value"] for a in obj["assumptions"]}
        locks = cl.evidence.read_locks(cl.evidence.DEFAULT_LOCKS)
        self.assertEqual(listed["QEMU version"], locks["qemu"][1])
        self.assertEqual((listed["accelerator"], listed["host"]), ("tcg", "Test OS, kernel not recorded"))
        self.assertEqual((listed["tick length"], listed["reaction allowance"], listed["margin"], listed["lease"],
                          listed["task speed"]), ("10 ms", "1 tick(s) = 10 ms", "20000 um", "10 ticks", "2000 mm/s"))
        self.assertEqual((listed["sensor latency"], listed["braking limit"], listed["log latency"]),
                         ("2 ticks", "2000 mm/s^2", "0 ticks"))
        self.assertEqual((listed["largest tick lateness in this section"], listed["STALL lines in this section"],
                          listed["run gate"]), ("0 ns", "0", "passed"))
        with open(ei.THRESHOLDS, "rb") as f:
            self.assertEqual(listed["thresholds sha256"], cl.sha_bytes(f.read()))
        for path in check.CHECKER_FILES:
            with open(os.path.join(cl.REPO, path), "rb") as f:
                self.assertEqual(listed["%s sha256" % path], cl.sha_bytes(f.read()))
        self.assertEqual(obj["timing"], "in emulation, under these assumptions")
        self.assertIn("Every tick and time above is in emulation, under these assumptions:", md.split("\n"))
        self.assertIn("- sensor latency: 2 ticks", md.split("\n"))
        self.assertIn("| `reference` (sha256 `%s`) | `f3.scn` (sha256 `%s`) | F3 at tick 250 |" % (
            cl.bin_sha("reference"), cl.lab().sha_file("f3.scn")), md.split("\n"))
        self.assertEqual(obj["evidence"], {"serial_log_sha256": cl.sha_bytes(self.files["serial.log"].encode("latin-1")),
                                           "manifest_sha256": cl.sha_bytes(self.files["deploy-manifest.txt"].encode()),
                                           "run_gate": []})

    # --- missing or broken evidence: INCONCLUSIVE, never PASS (A3) --------------------------------------------------
    def test_run_not_complete(self):
        run = check.judge_run(self.copy("result.txt", "status=COMPLETE", "status=TIMEOUT"), ROWS)
        self.assert_all_inconclusive(run, "the run gate did not accept run %s as an acceptance run (a6 exit 1); a6: - "
                                          "result.txt status=TIMEOUT (not COMPLETE)" % cl.RUN)
        obj, md = report.matrix(run)
        self.assertIn("| C2 | not read | not read | not read | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE | INCONCLUSIVE "
                      "| INCONCLUSIVE |", md.split("\n"))                         # T-03b: five cells (K5)
        self.assertIn("- a6: - result.txt status=TIMEOUT (not COMPLETE)", md.split("\n"))
        row_obj, row_md = report.row_report(run, run["rows"][0])
        self.assertIn("The row's identity could not be read: see the reasons below.", row_md.split("\n"))
        self.assertIn("- run gate: not passed", row_md.split("\n"))
        self.assertEqual(row_obj["rules"][0]["sentence"], "INCONCLUSIVE: %s. Missing or incomplete evidence is never "
                                                          "PASS." % run["rows"][0]["results"][0]["reason"])
        self.assertEqual(run["not_judged"], [])

    def test_corrupt_section(self):
        run = check.judge_run(self.copy("serial.log", "=== CRASHLAB BEGIN simd.C2\n",
                                        "=== CRASHLAB BEGIN simd.C2\n=== CRASHLAB BEGIN other\n"), ROWS)
        self.assert_all_inconclusive(run, "the run gate did not accept run")

    def test_lost_records(self):
        run = check.judge_run(self.copy("serial.log", "lost=0 complete=1", "lost=1 complete=0", "simd.C2"), ROWS)
        self.assert_all_inconclusive(run, "the run gate did not accept run")
        # a6 names the edit twice: its trace hash (Q12) no longer matches, and the SUMMARY is incomplete
        self.assertIn("Q12: TEST C2 judged a trace with sha256", run["rows"][0]["results"][0]["reason"])
        self.assertTrue(any("simd.C2: SUMMARY disagrees with the section or is incomplete" in l
                            for l in run["run_gate"]), run["run_gate"])

    def test_replay_mismatch(self):
        line = next(l for l in self.files["serial.log"].split("=== CRASHLAB BEGIN simd.C6\n")[1].split("\n")
                    if l.startswith("TRACE 450 "))
        f = line.split(" ")
        f[2] = str(int(f[2]) + 1000)
        run = check.judge_run(self.copy("serial.log", line + "\n", " ".join(f) + "\n", "simd.C6"), ROWS)
        self.assert_all_inconclusive(run, "the run gate did not accept run")
        self.assertTrue(any(l.startswith("a6: - rule 9: simd.C6 is not what the core computes")
                            for l in run["run_gate"]), run["run_gate"])

    def test_missing_fault_line(self):
        run = check.judge_run(self.copy("serial.log", "FAULT 250 F2 signal=SIGKILL pgid=1004 sent=1\n", "", "simd.C4"),
                              ROWS)
        self.assert_all_inconclusive(run, "the run gate did not accept run")

    def test_fixture_changed_since_the_run(self):
        folder = os.path.join(cl.new_runs_dir(), "fixtures")
        shutil.copytree(cl.FIX, folder)
        cl.write_fixture(folder, "f1.scn", cl.fixture_text("f1.scn").replace("person_x_mm=9000", "person_x_mm=9500"))
        run = check.judge_run(self.folder, ROWS, fixtures_dir=folder)
        got = verdicts(run)
        for row in ("C2", "C3", "C6"):                                   # the rows that ran f1.scn
            self.assertEqual(got[row], ["INCONCLUSIVE"] * 5)                 # T-03b: K5 too
            entry = next(e for e in run["rows"] if e["row"] == row)
            self.assertTrue(entry["results"][0]["reason"].startswith("fixture f1.scn: the file's sha256 "))
        self.assertEqual({r: got[r] for r in ("C1", "C4", "C5", "C7", "C8")},
                         {r: EXPECTED[r] for r in ("C1", "C4", "C5", "C7", "C8")})

    def test_a_row_that_is_not_there_and_a_row_that_is_not_a_controller_run(self):
        # C20 is absent (T-03b made C9 a real F4 row, so the "not there" sentinel is a label the run never carries).
        run = check.judge_run(self.folder, ["C2", "C20", "L2"])
        got = {e["row"]: e for e in run["rows"]}
        self.assertEqual(verdicts(run)["C2"], EXPECTED["C2"])
        self.assertEqual([(r["verdict"], r["applies"], r["reason"]) for r in got["C20"]["results"]],
                         [("INCONCLUSIVE", None, "the run has no section simd.C20")] * 5)   # T-03b: K5 too
        self.assertEqual({r["reason"] for r in got["L2"]["results"]},
                         {"runner.L2: RUN args=1 (a controller under test gets no argument)"})
        self.assertEqual((got["C20"]["identity"], got["L2"]["identity"], run["errors"]), (None, None, 0))

    def test_thresholds_refused(self):
        with mock.patch.object(ei, "load_thresholds", side_effect=ei.Refused("the thresholds file is malformed")), \
                mock.patch.object(ei, "run_gate", side_effect=AssertionError("not reached")):
            run = check.judge_run(self.folder, ROWS)
        self.assert_all_inconclusive(run, "the thresholds file is malformed")
        obj, md = report.row_report(run, run["rows"][0])
        self.assertIn("- thresholds sha256: not read", md.split("\n"))
        self.assertIn("- run gate: not passed", md.split("\n"))
        self.assertIsNone(report.matrix(run)[0]["thresholds_sha256"])

    def test_run_folder_unreadable_after_the_gate(self):
        with mock.patch.object(ei, "read_run", side_effect=ei.Refused("the run folder has no readable serial.log")):
            run = check.judge_run(self.folder, ROWS)
        self.assert_all_inconclusive(run, "the run folder has no readable serial.log")

    def test_an_error_inside_a_rule_is_inconclusive_and_a_failing_exit(self):
        def broken(row, values):
            raise ZeroDivisionError("a bug")
        patched = (("K1", rules.k1), ("K2", broken), ("K3", rules.k3), ("K4", rules.k4), ("K5", rules.k5))  # T-03b
        out = io.StringIO()
        with mock.patch.object(rules, "RULES", patched), contextlib.redirect_stdout(out):
            run = check.judge_run(self.folder, ROWS)
            rc = check.main(["matrix", self.folder, "--rows", "C2"])
        self.assertEqual(run["errors"], 8)
        for entry in run["rows"]:
            k2 = entry["results"][1]
            self.assertEqual((k2["rule"], k2["verdict"], k2["reason"]),
                             ("K2", "INCONCLUSIVE", "the checker failed while judging this rule (ZeroDivisionError)"))
            self.assertEqual([r["verdict"] for i, r in enumerate(entry["results"]) if i != 1],
                             [v for i, v in enumerate(EXPECTED[entry["row"]]) if i != 1])
        self.assertEqual(rc, 3)
        self.assertIn("check: the checker failed on 1 rule(s) or row(s); those are INCONCLUSIVE", out.getvalue())

    def test_an_error_while_reading_a_row_is_inconclusive_and_a_failing_exit(self):
        with mock.patch.object(ei, "read_row", side_effect=KeyError("a bug")):
            run = check.judge_run(self.folder, ["C1", "C2"])
        self.assertEqual(run["errors"], 2)
        self.assertEqual({r["reason"] for e in run["rows"] for r in e["results"]},
                         {"the checker failed while reading this row (KeyError)"})
        self.assertEqual({r["verdict"] for e in run["rows"] for r in e["results"]}, {"INCONCLUSIVE"})

    def test_command_line_refuses_a_missing_folder_and_has_no_way_around_the_gates(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as c:
            check.main(["matrix", os.path.join(self.runs, "no-such-run"), "--rows", "C1"])
        self.assertEqual(c.exception.code, 2)
        self.assertIn("no such run folder", err.getvalue())
        with open(os.path.join(cl.REPO, "checker", "check.py"), encoding="utf-8") as f:
            options = sorted(set(re.findall(r"add_argument\(\"(--[a-z-]+)\"", f.read())))
        self.assertEqual(options, ["--guard", "--out", "--rows"])          # no option skips or redirects a gate

    def test_exit_0_and_the_matrix_on_stdout(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = check.main(["matrix", self.folder, "--rows", "C3,C4"])
        self.assertEqual(rc, 0)
        lines = out.getvalue().split("\n")
        # T-03b: a fifth cell, K5, which applies to neither row
        self.assertIn("| C3 | buggy-fast | f1.scn | none | FAIL | FAIL | does not apply | PASS | does not apply |", lines)
        self.assertIn("| C4 | reference | f2.scn | F2@250 | PASS | PASS | PASS | PASS | does not apply |", lines)
        self.assertIn("Sections of this run that were not judged (not among the rows named for this check): simd.C1, "
                      "simd.C2, simd.C5, simd.C6, simd.C7, simd.C7-replay, simd.C8, simd.C9, simd.I1, simd.I2, simd.L1, "
                      "simd.L2, simd.L3.", lines)


if __name__ == "__main__":
    unittest.main()
