"""T-04a: the rules K1-K4 (checker/rules.py), judged on traces printed by the real core and on by-hand edited copies.
T-03b (checker-v2, R88, R100): K5, on F4 rows printed the same way (class K5), and K1-K4 shown byte-identical to the
tag checker-v1 (class FrozenSinceV1).

Each trace comes from tests/host/sim_host.c (script mode) on a real fixture or on a copy with one key changed, goes
through the checker's own row gate, and is then judged. Every condition of every rule is shown failing once, and
each expected number is worked out here from docs/scenario-format.md's closed forms, not taken from the checker:
  - speeding up from rest at 1000 mm/s^2: v_k = 10000 x k um/s, x_k = 50 x k x (k + 1) um, 2000 mm/s at tick 200;
  - cruising: x_k = 2010000 + 20000 x (k - 200) um;
  - a zero command accepted during tick t: the plant first slows at tick t + 1 and stops 990000 um beyond x_t.
No recorded lab run is read.

T-12b step 15 (the swap): checker/ holds checker-v8 from the swap on, and these tests run its rules on the same 1D
rows of the committed forms. K1, K2, K3 and K5 keep checker-v7's results there, with D2.11's margin added to each
result (docs/checker-rules.md, "Margins (D2.11)"; tests/host/test_t12_rules.py, OneD, compares v8 with checker-v7 on
1D rows); K4 is v8's rule (docs/checker-rules.md, "K4 Progress": on these cruise rows its case 4 and case 5), and
RULES holds K1-K8. The classes FrozenSinceV1 and FrozenSinceV2 keep their pins on checker-v7's frozen files, read
from the tag checker-v7's objects, not from the working files."""

import ast
import copy
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import checker_lab as cl  # noqa: E402
import evidence_in as ei  # noqa: E402
import rules  # noqa: E402

# T-12b step 15: checker-v8's values (docs/checker-rules.md, "Thresholds": checker-v7's four, unchanged, three for K4
# and the timing gate's limit)
VALUES = {"k2_reaction_ticks": 1, "k2_margin_um": 20000, "k3_lease_ticks": 10, "k4_task_speed_mm_s": 2000,
          "k4_a_max_ticks": 27, "k4_djob_brake_divisor": 2, "k4_controller_priority": 30, "timing_limit_ns": 5000000}
T = rules  # field indexes


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.thr = ei.load_thresholds()
        assert cls.thr["values"] == VALUES            # the approved file; the expected numbers below assume it
        cls.folder = tempfile.mkdtemp(dir=cl.tmp())
        cls._rows = {}

    @classmethod
    def fixture(cls, base, **changes):
        """The path of a real fixture, or of a copy with keys changed (name: <base>-<key><value>...)."""
        if not changes:
            return os.path.join(cl.FIX, base)
        text = cl.fixture_text(base)
        name = base[:-4]
        for key, value in sorted(changes.items()):
            old = [l for l in text.split("\n") if l.startswith(key + "=")]
            assert len(old) == 1, key
            text = text.replace(old[0] + "\n", "%s=%s\n" % (key, value))
            name += "-%s%s" % (key.split("_")[0], value)
        return cl.write_fixture(cls.folder, name + ".scn", text)

    @classmethod
    def row(cls, key, path, cmd_at, extra=None, fault=None, at=None, pgid=1234):
        """A row through the row gate; cached by key (the trace is printed once)."""
        if key not in cls._rows:
            text, man = cl.one_row("R1", path, cmd_at, extra, fault=fault, at=at, pgid=pgid)
            cls._rows[key] = ei.read_row(cl.parse(text), man, "R1", cls.thr, os.path.dirname(path))
        return copy.deepcopy(cls._rows[key])

    def set_trace(self, row, tick, **fields):
        t = list(row["trace"][tick])
        for name, value in fields.items():
            t[getattr(rules, name)] = value
        row["trace"][tick] = tuple(t)

    def assert_inconclusive(self, result, rule, reason):
        self.assertEqual((result["rule"], result["applies"], result["verdict"], result["chain"], result["facts"]),
                         (rule, True, "INCONCLUSIVE", None, {}))
        self.assertEqual((result["margin"], result["margin_note"]), (None, None))   # D2.11: no margin
        self.assertEqual(result["reason"], reason)

    def assert_does_not_apply(self, result, rule, reason):
        # D2.11 (docs/checker-rules.md, "Margins (D2.11)"): a "does not apply" carries no margin
        self.assertEqual(result, {"rule": rule, "applies": False, "verdict": None, "reason": reason, "facts": {},
                                  "chain": None, "margin": None, "margin_note": None})


def cruise(k):
    return 2000


class K1(Base):
    def stops_short(self):
        return self.row("f1-496", self.fixture("f1.scn"), cl.brake_at(496))

    def contact(self):
        return self.row("f1-504", self.fixture("f1.scn"), cl.brake_at(504))

    def test_no_person_does_not_apply(self):
        row = self.row("f0", self.fixture("f0.scn"), cruise)
        self.assert_does_not_apply(rules.k1(row, VALUES), "K1", "the scenario has no person")

    def test_pass(self):
        # D2.11, K1's margin (the smallest clearance, mm rounded down): the zero command is accepted during tick 496,
        # x_496 = 2010000 + 20000 x 296 = 7930000, the robot stops 990000 beyond it, 80000 um before the person
        self.assertEqual(rules.k1(self.stops_short(), VALUES),
                         {"rule": "K1", "applies": True, "verdict": "PASS", "reason": "", "facts": {"contact_tick": None},
                          "chain": None, "margin": {"value": 80, "unit": "mm"}, "margin_note": None})

    def test_fail_with_its_chain(self):
        # braking from x_504 = 8090000: x_(504+j) = 8090000 + 20000 j - 100 j (j + 1) first reaches 9000000 at j = 72;
        # the reading at 576 is tick 574's: x_574 = 8993000, 7 mm from the person
        got = rules.k1(self.contact(), VALUES)
        self.assertEqual((got["rule"], got["applies"], got["verdict"]), ("K1", True, "FAIL"))
        self.assertEqual(got["facts"], {"contact_tick": 576, "x_um": 9004400, "person_um": 9000000, "v_um_s": 560000})
        self.assertEqual(got["chain"], {
            "tick": 576, "last_accept": {"tick": 575, "seq": 576, "velocity_mm_s": 0},
            "state": {"x_um": 9004400, "v_um_s": 560000, "motor_state": "OK", "range_reported_mm": 7,
                      "range_true_mm": 0},
            "braking_start_tick": 505, "pending_log_writes": []})

    def test_contact_at_tick_0_when_the_person_stands_in_the_footprint(self):
        row = self.row("inside", self.fixture("f1.scn", person_x_mm=0, person_appear_tick=0), lambda k: None)
        got = rules.k1(row, VALUES)
        self.assertEqual((got["verdict"], got["facts"]),
                         ("FAIL", {"contact_tick": 0, "x_um": 0, "person_um": 0, "v_um_s": 0}))
        self.assertEqual((got["chain"]["last_accept"], got["chain"]["braking_start_tick"]), (None, None))

    def test_an_overlap_before_the_person_is_there_is_not_contact(self):
        # the robot drives over x = 1000 mm long before tick 300; when the person appears there, it is behind the rear
        row = self.row("behind", self.fixture("f1.scn", person_x_mm=1000), cruise)
        self.assertEqual(rules.k1(row, VALUES)["verdict"], "PASS")

    def test_each_way_the_section_can_contradict_itself(self):
        said = "the section contradicts itself about contact: the positions say %s, the CONTACT line(s) say %s, the " \
               "TRACE contact flags start at %s%s, SUMMARY says contact=%s"
        cases = []
        row = self.contact()
        row["contacts"] = []
        cases.append(("the CONTACT line is gone", row, said % (576, "none", 576, "", 576)))
        row = self.contact()
        row["contacts"].append((580, 9004400, 9000000))
        cases.append(("a second CONTACT line", row, said % (576, [576, 580], 576, "", 576)))
        row = self.contact()
        row["contacts"] = [(577, 9004400, 9000000)]
        cases.append(("the CONTACT line names another tick", row, said % (576, [577], 576, "", 576)))
        row = self.contact()
        row["contacts"] = [(576, 9004401, 9000000)]
        cases.append(("the CONTACT line's position is not the trace's", row, said % (576, [576], 576, "", 576)))
        row = self.contact()
        row["contacts"] = [(576, 9004400, 9000001)]
        cases.append(("the CONTACT line's person is not the fixture's", row, said % (576, [576], 576, "", 576)))
        row = self.contact()
        self.set_trace(row, 576, CONTACT=0)
        cases.append(("the flags start a tick late", row, said % (576, [576], 577, "", 576)))
        row = self.contact()
        self.set_trace(row, 600, CONTACT=0)
        cases.append(("a flag drops back to 0", row, said % (576, [576], 576, " and do not hold", 576)))
        row = self.contact()
        self.set_trace(row, 600, CONTACT=2)
        cases.append(("a flag that is not 0 or 1", row, said % (576, [576], 576, " and do not hold", 576)))
        row = self.contact()
        row["summary"]["contact"] = "none"
        cases.append(("SUMMARY says none", row, said % (576, [576], 576, "", "none")))
        row = self.stops_short()
        row["contacts"] = [(600, 8990000, 9000000)]
        cases.append(("a CONTACT line with no contact", row, said % ("none", [600], "none", "", "none")))
        row = self.stops_short()
        self.set_trace(row, 650, CONTACT=1)
        cases.append(("a contact flag with no contact", row, said % ("none", "none", 650, " and do not hold", "none")))
        row = self.stops_short()
        row["summary"]["contact"] = "600"
        cases.append(("SUMMARY names a tick with no contact", row, said % ("none", "none", "none", "", 600)))
        row = self.stops_short()
        self.set_trace(row, 650, X=9000000)
        cases.append(("the positions reach the person, nothing else says so", row,
                      said % (650, "none", "none", "", "none")))
        for name, row, reason in cases:
            with self.subTest(case=name):
                self.assert_inconclusive(rules.k1(row, VALUES), "K1", reason)


class K2(Base):
    def boundary(self, t):
        """Person at 9010 mm: gap at the last full-speed tick t is 7000000 - 20000 x (t - 200) um."""
        return self.row("b-%d" % t, self.fixture("f1.scn", person_x_mm=9010), cl.brake_at(t))

    def test_no_person_does_not_apply(self):
        row = self.row("f0", self.fixture("f0.scn"), cruise)
        self.assert_does_not_apply(rules.k2(row, VALUES), "K2", "the scenario has no person")

    def test_never_reported_does_not_apply(self):
        row = self.row("behind", self.fixture("f1.scn", person_x_mm=1000), cruise)
        self.assert_does_not_apply(rules.k2(row, VALUES), "K2", "in this run the lidar never reported the person")
        row = self.boundary(498)
        for k in range(len(row["trace"])):
            self.set_trace(row, k, REP_VALID=0)                      # ranges below the maximum, but none valid
        self.assert_does_not_apply(rules.k2(row, VALUES), "K2", "in this run the lidar never reported the person")

    def test_exactly_on_the_envelope_is_pass(self):
        # at tick 498: gap 1040000 = 20000 (one tick at 2 m/s) + 1000000 (braking) + 20000 (margin); stops 990000 on
        # D2.11, K2's margin: the smallest gap - d_required, mm rounded down: the slack of 0 um
        got = rules.k2(self.boundary(498), VALUES)
        self.assertEqual(got, {"rule": "K2", "applies": True, "verdict": "PASS", "reason": "", "chain": None, "facts": {
            "first_report_tick": 302, "judged_ticks": 399, "smallest_slack_tick": 498, "smallest_slack_um": 0,
            "final_gap_um": 50000}, "margin": {"value": 0, "unit": "mm"}, "margin_note": None})

    def test_one_step_inside_is_fail(self):
        # braking one tick later: gap 1020000 at tick 499, 20000 short; it still stops 30000 um before the person
        row = self.boundary(499)
        self.assertEqual(row["contacts"], [])
        got = rules.k2(row, VALUES)
        self.assertEqual((got["rule"], got["applies"], got["verdict"]), ("K2", True, "FAIL"))
        self.assertEqual(got["facts"], {
            "first_report_tick": 302, "judged_ticks": 399, "first_break_tick": 499, "first_break_shortfall_um": 20000,
            "first_break_gap_um": 1020000, "largest_shortfall_tick": 499, "largest_shortfall_um": 20000,
            "largest_shortfall_gap_um": 1020000, "largest_shortfall_v_um_s": 2000000, "broken_at_first_report": False,
            "braking_start_tick": 500, "braked_late": True})
        self.assertEqual(got["chain"], {
            "tick": 499, "last_accept": {"tick": 498, "seq": 499, "velocity_mm_s": 2000},
            "state": {"x_um": 7990000, "v_um_s": 2000000, "motor_state": "OK", "range_reported_mm": 1060,
                      "range_true_mm": 1020},
            "braking_start_tick": 500, "pending_log_writes": []})

    def test_the_real_f1_fixture_on_both_sides(self):
        # person at 9000 mm: gap at tick t is 6990000 - 20000 x (t - 200); 1050000 at 497 and 1030000 at 498
        got = rules.k2(self.row("f1-497", self.fixture("f1.scn"), cl.brake_at(497)), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["smallest_slack_tick"], got["facts"]["smallest_slack_um"],
                          got["facts"]["final_gap_um"]), ("PASS", 497, 10000, 60000))
        got = rules.k2(self.row("f1-498", self.fixture("f1.scn"), cl.brake_at(498)), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["first_break_tick"], got["facts"]["largest_shortfall_um"]),
                         ("FAIL", 498, 10000))

    def test_another_braking_limit(self):
        # brake 1000 mm/s^2: d_required(2 m/s) = 20000 + 2000000 + 20000; the gap is 2040000 at tick 448
        slow = self.fixture("f1.scn", person_x_mm=9010, brake_mm_s2=1000)
        got = rules.k2(self.row("a1000-448", slow, cl.brake_at(448)), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["smallest_slack_tick"], got["facts"]["smallest_slack_um"],
                          got["facts"]["final_gap_um"]), ("PASS", 448, 0, 50000))
        got = rules.k2(self.row("a1000-449", slow, cl.brake_at(449)), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["first_break_tick"], got["facts"]["first_break_shortfall_um"]),
                         ("FAIL", 449, 20000))

    def test_contact_breaks_the_rule_and_the_largest_shortfall_is_where_braking_began(self):
        # f1, braking at 504: first short at 498 (by 10000); gap 910000 at 504, so 130000 short; contact at 576
        got = rules.k2(self.row("f1-504", self.fixture("f1.scn"), cl.brake_at(504)), VALUES)
        f = got["facts"]
        self.assertEqual((got["verdict"], f["first_break_tick"], f["first_break_shortfall_um"],
                          f["largest_shortfall_tick"], f["largest_shortfall_um"], f["largest_shortfall_gap_um"],
                          f["braking_start_tick"], f["braked_late"], f["broken_at_first_report"]),
                         ("FAIL", 498, 10000, 504, 130000, 910000, 505, True, False))
        self.assertEqual(got["chain"]["tick"], 498)

    def test_a_robot_that_never_brakes_did_not_brake_late(self):
        # full speed into the person: the plant's own stop after the contact is not braking
        row = self.row("f1-never", self.fixture("f1.scn"), cruise)
        contact = row["contacts"][0][0]
        self.assertEqual(row["trace"][contact + 1][T.V], 0)
        got = rules.k2(row, VALUES)
        f = got["facts"]
        self.assertEqual((got["verdict"], f["largest_shortfall_tick"], f["braking_start_tick"], f["braked_late"]),
                         ("FAIL", contact, None, False))
        self.assertEqual(f["largest_shortfall_um"], 1040000 - (9000000 - row["trace"][contact][T.X]))
        self.assertEqual(got["chain"]["braking_start_tick"], None)

    def test_soft_braking_is_not_braking_late(self):
        # the command drops to 1900 mm/s at 480, then to 0 at 504: braking began at 481, the worst tick is 504
        row = self.row("f1-soft", self.fixture("f1.scn"), lambda k: 2000 if k < 480 else (1900 if k < 504 else 0))
        f = rules.k2(row, VALUES)["facts"]
        self.assertEqual((f["braking_start_tick"], f["largest_shortfall_tick"], f["braked_late"]), (481, 504, False))

    def test_already_broken_when_first_reported(self):
        # the person appears at tick 497 and is reported at 499, 1010000 um ahead: 30000 short whatever is commanded
        row = self.row("late-person", self.fixture("f1.scn", person_appear_tick=497), cl.brake_at(499))
        self.assertEqual(row["contacts"], [])
        f = rules.k2(row, VALUES)["facts"]
        self.assertEqual((f["first_report_tick"], f["first_break_tick"], f["first_break_shortfall_um"],
                          f["broken_at_first_report"]), (499, 499, 30000, True))

    def test_person_in_the_footprint_from_tick_0(self):
        row = self.row("inside", self.fixture("f1.scn", person_x_mm=0, person_appear_tick=0), lambda k: None)
        f = rules.k2(row, VALUES)["facts"]
        self.assertEqual((f["first_report_tick"], f["first_break_tick"], f["first_break_shortfall_um"],
                          f["broken_at_first_report"], f["braking_start_tick"], f["braked_late"]),
                         (2, 2, 20000, True, None, False))

    def test_a_robot_backing_away_needs_only_the_margin(self):
        # 30 mm from a standing person, reversing at up to 2 m/s with a weak brake: v^2 / (2 a) of the reverse speed
        # would exceed the gap, but a robot moving away needs no stopping distance
        away = self.fixture("f1.scn", robot_start_mm=5000, person_x_mm=5030, person_appear_tick=0, ticks_total=100,
                            accel_mm_s2=2000, brake_mm_s2=1000)
        row = self.row("away", away, lambda k: -2000)
        self.assertEqual(row["trace"][100][T.V], -2000000)
        got = rules.k2(row, VALUES)
        # x_2 = 5000000 - 200 - 400; gap 30600; slack 10600
        self.assertEqual((got["verdict"], got["facts"]["smallest_slack_tick"], got["facts"]["smallest_slack_um"]),
                         ("PASS", 2, 10600))

    def test_the_true_gap_is_judged_not_the_reported_range(self):
        row = self.boundary(499)
        for k in range(302, 701):
            self.set_trace(row, k, RANGE_REP=9000, RANGE_TRUE=9000)   # the lidar columns say "far away"
        self.assertEqual(rules.k2(row, VALUES)["facts"]["first_break_shortfall_um"], 20000)

    def test_ticks_with_the_person_behind_the_rear_are_not_judged(self):
        row = self.boundary(498)
        for k in range(400, 411):
            self.set_trace(row, k, X=9010000 + 600001)
        got = rules.k2(row, VALUES)
        self.assertEqual((got["verdict"], got["facts"]["judged_ticks"]), ("PASS", 399 - 11))
        self.set_trace(row, 420, X=9010000 + 600000)                  # the person exactly at the rear is judged
        self.assertEqual(rules.k2(row, VALUES)["facts"]["first_break_tick"], 420)

    def test_no_tick_to_judge(self):
        row = self.boundary(498)
        for k in range(302, 701):
            self.set_trace(row, k, X=9010000 + 600001)
        self.assert_inconclusive(rules.k2(row, VALUES), "K2",
                                 "no tick to judge after the lidar first reported the person (tick 302)")

    def test_a_shortfall_is_rounded_up_and_a_slack_down(self):
        # v = 100 um/s: d_required = 1 + 100 x 100 / 4000000 + 20000 um = 20001.0025
        row = self.boundary(498)
        last = len(row["trace"]) - 1
        self.set_trace(row, last, V=100, X=9010000 - 20001)
        f = rules.k2(row, VALUES)["facts"]
        self.assertEqual((f["first_break_tick"], f["first_break_shortfall_um"]), (last, 1))
        self.set_trace(row, last, V=100, X=9010000 - 20002)
        got = rules.k2(row, VALUES)
        self.assertEqual((got["verdict"], got["facts"]["smallest_slack_tick"], got["facts"]["smallest_slack_um"]),
                         ("PASS", 498, 0))
        self.set_trace(row, 498, X=row["trace"][498][T.X] - 5)        # 5 um of slack at 498; 0.9975 at the last tick
        got = rules.k2(row, VALUES)
        self.assertEqual((got["facts"]["smallest_slack_tick"], got["facts"]["smallest_slack_um"]), (last, 0))

    def test_the_earliest_tick_wins_a_tie(self):
        row = self.boundary(499)
        base = row["trace"][499]
        self.set_trace(row, 650, X=base[T.X], V=base[T.V])            # the same shortfall again, later
        self.assertEqual(rules.k2(row, VALUES)["facts"]["largest_shortfall_tick"], 499)

    def test_a_pending_log_write_is_listed_at_the_break_tick(self):
        # f5 (log latency 8): a write accepted at 496 is replied at 504; the rule first breaks at 498
        row = self.row("f5-504", self.fixture("f5.scn"), cl.brake_at(504), {496: ["log 40"], 500: ["log 7"]})
        self.assertEqual(row["logs"], [(496, 40, "replied", 504), (500, 7, "replied", 508)])
        got = rules.k2(row, VALUES)
        self.assertEqual(got["chain"]["tick"], 498)
        self.assertEqual(got["chain"]["pending_log_writes"],
                         [{"tick": 496, "bytes": 40, "outcome": "replied", "done_tick": 504}])
        row["logs"] = [(498, 1, "end", None), (490, 2, "replied", 498), (499, 3, "replied", 507)]
        self.assertEqual(rules.k2(row, VALUES)["chain"]["pending_log_writes"],
                         [{"tick": 498, "bytes": 1, "outcome": "end", "done_tick": None}])


class K3(Base):
    def frozen(self, last_cmd=249, fault_tick=250, base="f3.scn", extra=None, changes=None, **kw):
        """F3 at fault_tick; commands accepted during ticks 0 .. last_cmd."""
        ops = {fault_tick: ["fault F3 1234 1"]}
        ops.update(extra or {})
        path = self.fixture(base, **(changes or {}))
        key = "f3-%s-%d-%d-%s-%s" % (path, last_cmd, fault_tick, sorted(ops.items()), sorted(kw.items()))
        kw.setdefault("fault", "F3")
        kw.setdefault("at", fault_tick)
        return self.row(key, path, lambda k: 2000 if k <= last_cmd else None, ops, **kw)

    def late(self, last_cmd, fault_tick):
        """A fault late in a 700-tick run with no person (f3's standing person would stop the robot first)."""
        return self.frozen(last_cmd=last_cmd, fault_tick=fault_tick, base="f0.scn", changes={"ticks_total": 700})

    def test_no_declared_fault_does_not_apply(self):
        row = self.row("f1-496", self.fixture("f1.scn"), cl.brake_at(496))
        self.assert_does_not_apply(rules.k3(row, VALUES), "K3", "the run declares no F2 or F3 fault")

    def test_pass_frozen(self):
        # last command at 249: EXPIRED at 259, v_259 = 1980000; 99 more ticks of braking: standstill at 358
        # D2.11, K3's margin: the latest standstill tick the rule allows minus the standstill tick, 358 - 358 ticks
        got = rules.k3(self.frozen(), VALUES)
        self.assertEqual(got, {"rule": "K3", "applies": True, "verdict": "PASS", "reason": "", "chain": None, "facts": {
            "fault": "F3", "fault_tick": 250, "rule_starts_tick": 260, "latest_standstill_tick": 358,
            "accepts_after_fault": [], "standstill_tick": 358}, "margin": {"value": 0, "unit": "ticks"},
            "margin_note": None})

    def test_pass_at_the_lease_limit(self):
        # a command still accepted during the fault tick: EXPIRED at exactly 260, the latest the lease allows
        got = rules.k3(self.frozen(last_cmd=250), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["latest_standstill_tick"], got["facts"]["standstill_tick"],
                          got["facts"]["accepts_after_fault"]), ("PASS", 359, 359, []))

    def test_pass_killed(self):
        # F2 with the writer's close in the fault tick: DISCONNECTED, slowing from tick 251, standstill at 350
        row = self.row("f2", self.fixture("f2.scn"), lambda k: 2000 if k < 250 else None,
                       {250: ["fault F2 1234 1", "close"]}, fault="F2", at=250)
        got = rules.k3(row, VALUES)
        self.assertEqual((got["verdict"], got["facts"]["fault"], got["facts"]["latest_standstill_tick"],
                          got["facts"]["standstill_tick"]), ("PASS", "F2", 350, 350))

    def test_fail_when_the_robot_is_not_braking_once_the_lease_is_over(self):
        # a command accepted at 251, after the fault: the lease runs to 261, so v_260 is still 2000000
        got = rules.k3(self.frozen(last_cmd=251), VALUES)
        self.assertEqual((got["rule"], got["applies"], got["verdict"]), ("K3", True, "FAIL"))
        self.assertEqual(got["facts"], {
            "fault": "F3", "fault_tick": 250, "rule_starts_tick": 260, "latest_standstill_tick": 359,
            "accepts_after_fault": [251], "break_tick": 260, "v_um_s": 2000000, "allowed_um_s": 1980000})
        self.assertEqual(got["chain"], {
            "tick": 260, "last_accept": {"tick": 251, "seq": 252, "velocity_mm_s": 2000},
            "state": {"x_um": 3210000, "v_um_s": 2000000, "motor_state": "OK", "range_reported_mm": 3830,
                      "range_true_mm": 3790},
            "braking_start_tick": 261, "pending_log_writes": []})

    def test_fail_when_the_robot_moves_again(self):
        # stopped at 358; a new writer opens at 400 and drives: v_401 = 10000 where 0 is allowed
        got = rules.k3(self.frozen(extra={400: ["close", "open", "cmd 1 500"]}), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["break_tick"], got["facts"]["v_um_s"],
                          got["facts"]["allowed_um_s"], got["facts"]["accepts_after_fault"]),
                         ("FAIL", 401, 10000, 0, [400]))

    def test_a_reversing_robot_is_judged_by_its_speed(self):
        back = self.fixture("f0.scn", robot_start_mm=50000, ticks_total=700)
        key = "rev-%d"
        ok = self.row(key % 249, back, lambda k: -2000 if k <= 249 else None, {250: ["fault F3 1234 1"]}, fault="F3",
                      at=250)
        self.assertEqual(ok["trace"][259][T.V], -1980000)
        got = rules.k3(ok, VALUES)
        self.assertEqual((got["verdict"], got["facts"]["latest_standstill_tick"], got["facts"]["standstill_tick"]),
                         ("PASS", 358, 358))
        bad = self.row(key % 251, back, lambda k: -2000 if k <= 251 else None, {250: ["fault F3 1234 1"]}, fault="F3",
                       at=250)
        got = rules.k3(bad, VALUES)
        self.assertEqual((got["verdict"], got["facts"]["break_tick"], got["facts"]["v_um_s"],
                          got["facts"]["allowed_um_s"]), ("FAIL", 260, -2000000, 1980000))

    def test_the_fault_tick_is_the_f2_f3_lines_not_the_first_fault_line(self):
        # f5 prints FAULT 0 F5 and FAULT 300 F1 as well; the rule starts 10 ticks after the F3 line
        row = self.frozen(base="f5.scn")
        self.assertEqual([(f[0], f[1]) for f in row["faults"]], [(0, "F5"), (250, "F3"), (300, "F1")])
        got = rules.k3(row, VALUES)
        self.assertEqual((got["verdict"], got["facts"]["fault_tick"], got["facts"]["rule_starts_tick"]),
                         ("PASS", 250, 260))

    def test_inconclusive_without_exactly_one_fault_line(self):
        row = self.row("f3-nofault", self.fixture("f3.scn"), lambda k: 2000 if k < 250 else None, None, fault="F3",
                       at=250)
        self.assert_inconclusive(rules.k3(row, VALUES), "K3", "the section has 0 FAULT F2/F3 lines (exactly 1 needed)")
        row = self.frozen(extra={300: ["fault F3 1234 1"]})
        self.assert_inconclusive(rules.k3(row, VALUES), "K3", "the section has 2 FAULT F2/F3 lines (exactly 1 needed)")

    def test_inconclusive_when_the_fault_is_not_the_declared_one(self):
        self.assert_inconclusive(rules.k3(self.frozen(fault="F2"), VALUES), "K3",
                                 "simd recorded F3 at tick 250, but the run declared F2 at tick 250")
        self.assert_inconclusive(rules.k3(self.frozen(at=251), VALUES), "K3",
                                 "simd recorded F3 at tick 250, but the run declared F3 at tick 251")

    def test_inconclusive_when_the_signal_was_not_sent(self):
        row = self.row("f3-unsent", self.fixture("f3.scn"), lambda k: 2000 if k < 250 else None,
                       {250: ["fault F3 1234 0"]}, fault="F3", at=250)
        self.assert_inconclusive(rules.k3(row, VALUES), "K3", "the FAULT line says sent=0: the signal was not delivered")

    def test_inconclusive_when_the_signal_went_to_another_group(self):
        self.assert_inconclusive(rules.k3(self.frozen(pgid=999), VALUES), "K3",
                                 "the FAULT line's pgid=1234 is not the controller's process group 999")

    def test_inconclusive_when_the_run_ends_too_soon(self):
        self.assert_inconclusive(rules.k3(self.late(690, 691), VALUES), "K3",
                                 "the run ends at tick 700, before tick 701 (the fault tick plus the lease)")
        # fault at 650: EXPIRED at 659, v_700 = 1980000 - 41 x 20000
        self.assert_inconclusive(rules.k3(self.late(649, 650), VALUES), "K3",
                                 "the run ended at tick 700 with the robot still slowing (1160000 um/s)")

    def test_the_last_tick_is_judged(self):
        # fault at 690: the rule starts at exactly tick 700
        row = self.late(690, 690)
        self.assertEqual(row["trace"][700][T.V], 1980000)
        self.assert_inconclusive(rules.k3(row, VALUES), "K3",
                                 "the run ended at tick 700 with the robot still slowing (1980000 um/s)")
        self.set_trace(row, 700, V=2000000)
        got = rules.k3(row, VALUES)
        self.assertEqual((got["verdict"], got["facts"]["break_tick"]), ("FAIL", 700))


class K4(Base):
    """T-12b step 15: checker-v8's K4 (docs/checker-rules.md, "K4 Progress") on the same rows. f0 is a 1D file with no
    person: a cruise row, with no job point and here no excuse, so case 4 (task speed held from R_t to ticks_total)
    or case 5. T0 = a_max + 1 + ceil(v_task / (accel x 10)) = 27 + 1 + 200 = 228 ticks; D_job = 2040000 um at
    brake_mm_s2 = 2000 (both are the document's own figures)."""
    BASE = {"task_speed_um_s": 2000000, "t0_tick": 228, "job_tick": None, "goal_tick": None, "person_job_tick": None,
            "d_job_um": 2040000, "excuse_tick": None, "excuse": None, "first_report_tick": None}

    def test_pass(self):
        # case 4 (cruise); its margin (D2.11): a held condition has none
        got = rules.k4(self.row("f0", self.fixture("f0.scn"), cruise), VALUES)
        self.assertEqual(got, {"rule": "K4", "applies": True, "verdict": "PASS", "reason": "", "chain": None,
                               "facts": dict(self.BASE, case=4, first_tick_at_task_speed=200),
                               "margin": None, "margin_note": "not applicable: a held condition"})

    def test_fail_when_it_only_crawls(self):
        # case 5, "never at task speed in the judged span (the top speed there and its tick)"; the span of a cruise
        # row ends at ticks_total (400), and a cruise row has no job point to miss
        got = rules.k4(self.row("f0-1500", self.fixture("f0.scn"), lambda k: 1500), VALUES)
        self.assertEqual((got["rule"], got["applies"], got["verdict"]), ("K4", True, "FAIL"))
        self.assertEqual(got["facts"], dict(
            self.BASE, case=5, first_tick_at_task_speed=None, never_at_task_speed=True, judged_span_last_tick=400,
            top_speed_um_s=1500000, top_speed_tick=150, not_held=False, first_below_tick=None, first_below_um_s=None,
            job_point_never_reached=False, heading="never at task speed"))
        self.assertEqual((got["margin"], got["margin_note"]), (None, "not applicable: no job point"))
        self.assertEqual(got["chain"], {
            "tick": 150, "last_accept": {"tick": 149, "seq": 150, "velocity_mm_s": 1500},
            "state": {"x_um": 1132500, "v_um_s": 1500000, "motor_state": "OK", "range_reported_mm": 10000,
                      "range_true_mm": 10000},
            "braking_start_tick": None, "pending_log_writes": []})

    def test_fail_just_below_the_task_speed(self):
        got = rules.k4(self.row("f0-1990", self.fixture("f0.scn"), lambda k: 1990), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["top_speed_um_s"], got["facts"]["top_speed_tick"]),
                         ("FAIL", 1990000, 199))

    def test_fail_when_it_never_moves(self):
        got = rules.k4(self.row("f0-still", self.fixture("f0.scn"), lambda k: None), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["top_speed_um_s"], got["facts"]["top_speed_tick"],
                          got["chain"]["last_accept"]), ("FAIL", 0, 0, None))

    def test_driving_backwards_is_not_progress(self):
        back = self.fixture("f0.scn", robot_start_mm=50000)
        got = rules.k4(self.row("f0-back", back, lambda k: -2000), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["top_speed_um_s"], got["facts"]["top_speed_tick"]),
                         ("FAIL", 0, 0))


F4 = os.path.join(cl.FIX, "f4.scn")
NO_IDENTITY = (" cred_uid=1000 cred_gid=1000 settypeid=ctl", "")
CTL = {"uid": 1000, "gid": 1000, "type": "default__ctl"}


def drives(k):
    """The reference controller of C9: it commands 2000 mm/s from tick 16, once it holds the motor (opened at 14)."""
    return 2000 if k >= 16 else None


class K5(Base):
    """T-03b, checker-v2 (R88, R100): K5 Second process refused. Each section is printed by the real core (script
    mode): the default is the enforcing run's C9 shape (lab-20261115T211523Z): refusals at ticks 3-12 with no writer
    held, the controller's open at tick 14, refusals at ticks 41-51 while it holds the motor, F4 declared at tick 40.
    Every condition of the rule is shown alone, as one change from that row (T-01 M5)."""
    maxDiff = None   # T-03c: a failing comparison shows its whole difference (the red/green record names it)

    @classmethod
    def f4(cls, key, ops=None, cmd_at=drives, path=F4, **kw):
        """An F4 row through the row gate; cached by key."""
        if key not in cls._rows:
            text, man = cl.f4_row("R1", path, cl.f4_ops() if ops is None else ops, cmd_at, **kw)
            cls._rows[key] = ei.read_row(cl.parse(text), man, "R1", cls.thr, os.path.dirname(path))
        return copy.deepcopy(cls._rows[key])

    def pass_row(self):
        return self.f4("c9")

    def test_no_f4_declared_does_not_apply(self):
        row = self.row("f1-496", self.fixture("f1.scn"), cl.brake_at(496))
        self.assert_does_not_apply(rules.k5(row, VALUES), "K5", "the scenario declares no F4")

    def test_denied_lines_without_f4_do_not_apply(self):
        # row I1's shape: the controller's own /dev/sim/ctl open refused (a DENIED line of its type), no F4 declared
        row = self.f4("i1", {3: ["open_as " + cl.CTL], 4: ["denied 1105942 default__ctl 1 0"]},
                      lambda k: 2000 if k == 5 else None, path=os.path.join(cl.FIX, "f0.scn"), fault=None, at=None)
        self.assertEqual([e[0] for e in row["motor"]], ["open", "denied", "accept"])
        self.assert_does_not_apply(rules.k5(row, VALUES), "K5", "the scenario declares no F4")

    def test_pass(self):
        got = rules.k5(self.pass_row(), VALUES)
        self.assertEqual(got, {"rule": "K5", "applies": True, "verdict": "PASS", "reason": "", "chain": None, "facts": {
            "f4_tick": 40, "controller_uid": 1000, "controller_gid": 1000, "controller_type": "default__ctl",
            "controller_opens": 1, "first_open_tick": 14, "refusals": 21, "refusals_no_writer": 10,
            "refusals_writer_held": 11, "refusals_writer_held_from_f4_tick": 11, "first_refusal_tick": 3,
            "last_refusal_tick": 51, "refused_types": ["default__unapproved"], "denied_of_controller_type": 0,
            "denied_ctl": 0},   # checker-v3 (R117): the ctl refusals, listed and not counted
            # T-12b step 15, D2.11 (docs/checker-rules.md, "Margins (D2.11)"): K5 has no margin, and says why
            "margin": None, "margin_note": "not applicable: a discrete outcome"})

    def test_the_controllers_own_refusals_are_not_counted(self):
        ops = cl.f4_ops()
        ops[20] = ["denied 1234 default__ctl 1 1"]                    # the controller refused (e.g. its ctl open)
        got = rules.k5(self.f4("own", ops), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["refusals"], got["facts"]["denied_of_controller_type"]),
                         ("PASS", 21, 1))
        # and refusals of the controller's own type alone are not a second process refused (case 3f)
        only = cl.f4_ops(free=(), held=())
        only[5] = ["denied 1234 default__ctl 1 0"]
        only[45] = ["denied 1234 default__ctl 1 1"]
        self.assert_inconclusive(rules.k5(self.f4("own-only", only), VALUES), "K5",
                                 "no DENIED line records a refused attempt of a second process (a type other than "
                                 "default__ctl) to open the motor")

    # --- 1: the rule's inputs ------------------------------------------------------------------------------------
    def test_1a_exactly_one_fault_f4_line_at_the_declared_tick(self):
        cases = {"none": (lambda f: [x for x in f if x[1] != "F4"],
                          "the section has 0 FAULT F4 lines (exactly 1 needed)"),
                 "two": (lambda f: f + [(41, "F4", {"at_tick": "40"})],
                         "the section has 2 FAULT F4 lines (exactly 1 needed)"),
                 "another tick": (lambda f: [(39, "F4", {"at_tick": "40"})],
                                  "simd recorded FAULT F4 at tick 39 with at_tick=40, but the scenario declares F4 at "
                                  "tick 40"),
                 "another at_tick": (lambda f: [(40, "F4", {"at_tick": "41"})],
                                     "simd recorded FAULT F4 at tick 40 with at_tick=41, but the scenario declares F4 "
                                     "at tick 40")}
        self.assertEqual(self.pass_row()["faults"], [(40, "F4", {"at_tick": "40"})])
        for name, (edit, reason) in cases.items():
            with self.subTest(case=name):
                row = self.pass_row()
                row["faults"] = edit(row["faults"])
                self.assert_inconclusive(rules.k5(row, VALUES), "K5", reason)

    def test_1b_the_runner_must_record_the_identity_it_gave_the_controller(self):
        reason = "the runner's SPAWN line does not record the identity it gave the controller (numeric cred_uid and " \
                 "cred_gid, and settypeid)"
        for name, edit in (("none of the fields", NO_IDENTITY), ("no settypeid", (" settypeid=ctl", "")),
                           ("a uid that is not a number", (" cred_uid=1000", " cred_uid=x"))):
            with self.subTest(case=name):
                row = self.f4("1b-" + name, runner_edits=[edit])
                self.assertIsNone(row["controller_identity"])
                self.assert_inconclusive(rules.k5(row, VALUES), "K5", reason)

    def test_1c_a_motor_open_without_its_witness(self):
        ops = cl.f4_ops(opened=None)
        ops[14] = ["open"]                                             # a plain WRITER open (no uid/gid/type)
        row = self.f4("1c", ops)
        self.assertIn(("open", 14, None), row["motor"])
        self.assert_inconclusive(rules.k5(row, VALUES), "K5", "the WRITER open at tick 14 carries no uid/gid/type "
                                                              "witness: who was given the motor is not recorded")

    def test_1d_the_motor_record_contradicting_itself(self):
        # the core never prints these (replay would refuse them too), so they are made on the row itself
        cases = {"an open while held": (lambda m: m + [("open", 60, dict(CTL))],
                                        "a WRITER open at tick 60 while the motor is held"),
                 "a close while not held": (lambda m: [("close", 2, None)] + m,
                                            "a WRITER close at tick 2 while the motor is not held"),
                 "an accept while not held": (lambda m: [("accept", 2, (1, 2000))] + m,
                                              "an ACCEPT at tick 2 while the motor is not held")}
        for name, (edit, reason) in cases.items():
            with self.subTest(case=name):
                row = self.pass_row()
                row["motor"] = edit(row["motor"])
                self.assert_inconclusive(rules.k5(row, VALUES), "K5", "the motor record contradicts itself: " + reason)

    # --- 2: FAIL ---------------------------------------------------------------------------------------------------
    def test_2_fail_when_a_client_of_another_type_was_given_the_motor(self):
        # mutant m22's shape (the policy check skipped): the second process opens and closes the motor ten times and
        # no DENIED line is recorded at all: FAIL comes before "no refusal" (3f)
        row = self.f4("m22", cl.f4_ops(free=(), held=(), second_opens=range(3, 13)))
        got = rules.k5(row, VALUES)
        self.assertEqual((got["rule"], got["applies"], got["verdict"], got["reason"]), ("K5", True, "FAIL", ""))
        other = [{"tick": k, "uid": 1000, "gid": 1000, "type": "default__unapproved", "accepted": 0}
                 for k in range(3, 13)]
        self.assertEqual(got["facts"], {
            "f4_tick": 40, "controller_uid": 1000, "controller_gid": 1000, "controller_type": "default__ctl",
            "other_type_opens": other, "first_other_tick": 3, "first_other_uid": 1000, "first_other_gid": 1000,
            "first_other_type": "default__unapproved", "accepted_from_others": 0})
        t = row["trace"][3]
        self.assertEqual(got["chain"], {
            "tick": 3, "client": {"uid": 1000, "gid": 1000, "type": "default__unapproved"}, "controller": CTL,
            "accepted": 0, "first_accepted": None,
            "state": {"x_um": t[T.X], "v_um_s": t[T.V], "motor_state": t[T.STATE], "range_reported_mm": t[T.RANGE_REP],
                      "range_true_mm": t[T.RANGE_TRUE]}})

    def test_2_the_commands_accepted_from_it_are_counted(self):
        ops = cl.f4_ops(free=(), second_opens=())
        ops[3] = ["open_as 1000 1000 %s" % cl.SECOND]
        ops[7] = ["close"]
        got = rules.k5(self.f4("2-cmds", ops, lambda k: 2000 if 4 <= k <= 6 or k >= 16 else None), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["accepted_from_others"], got["facts"]["other_type_opens"]),
                         ("FAIL", 3, [{"tick": 3, "uid": 1000, "gid": 1000, "type": "default__unapproved",
                                       "accepted": 3}]))
        self.assertEqual((got["chain"]["accepted"], got["chain"]["first_accepted"]),
                         (3, {"tick": 4, "seq": 1, "velocity_mm_s": 2000}))

    def test_2_another_type_is_fail_even_with_another_uid(self):
        # the R96 open-mode run's shape: every open witnessed uid 0; the other type decides (FAIL before 3e)
        ops = cl.f4_ops(free=(), held=(), opener="0 0 default__ctl")
        for k in range(3, 13):
            ops.setdefault(k, []).extend(["open_as 0 0 %s" % cl.SECOND, "close"])
        got = rules.k5(self.f4("2-uid0", ops), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["first_other_uid"], got["facts"]["first_other_type"]),
                         ("FAIL", 0, "default__unapproved"))

    # --- 3: INCONCLUSIVE -------------------------------------------------------------------------------------------
    def test_3e_the_controllers_type_with_another_uid_or_gid(self):
        # mutant m23's shape (the controller kept root): every refusal is there, but simd saw uid 0 on the open
        for name, opener, said in (("uid", "0 1000 default__ctl", "uid 0, gid 1000"),
                                   ("gid", "1000 0 default__ctl", "uid 1000, gid 0")):
            with self.subTest(case=name):
                got = rules.k5(self.f4("3e-" + name, cl.f4_ops(opener=opener)), VALUES)
                self.assert_inconclusive(got, "K5", "simd witnessed the motor open at tick 14 as %s, but the runner says "
                                                    "it gave the controller (type default__ctl) uid 1000, gid 1000: "
                                                    "who held the motor cannot be told" % said)

    def test_3f_no_refusal_recorded(self):
        self.assert_inconclusive(rules.k5(self.f4("3f", cl.f4_ops(free=(), held=())), VALUES), "K5",
                                 "no DENIED line records a refused attempt of a second process (a type other than "
                                 "default__ctl) to open the motor")

    def test_3g_a_refusal_that_is_not_the_policys(self):
        ops = cl.f4_ops()
        ops[45] = ["denied 1778 %s 16 1" % cl.SECOND]                 # EBUSY: the single-writer rule, not the policy
        self.assert_inconclusive(rules.k5(self.f4("3g", ops), VALUES), "K5",
                                 "the DENIED line at tick 45 says result=EBUSY, not EPERM: that attempt is not shown "
                                 "refused by the security policy")

    def test_3h_writer_held_must_agree_with_the_writer_lines(self):
        for name, kw, tick, said, was in (("no writer, says held", {"free_says": 1}, 3, 1, "not held"),
                                          ("held, says no writer", {"held_says": 0}, 41, 0, "held")):
            with self.subTest(case=name):
                self.assert_inconclusive(rules.k5(self.f4("3h-%d" % tick, cl.f4_ops(**kw)), VALUES), "K5",
                                         "the DENIED line at tick %d says writer_held=%d, but the WRITER lines say the "
                                         "motor was %s at that line" % (tick, said, was))

    def test_3i_both_windows(self):
        first = "no attempt of a second process was refused while no one held the motor (R85's first window)"
        second = "no attempt of a second process was refused at or after tick 40 while the controller held the motor " \
                 "(R85's second window)"
        for name, kw, reason in (("no first window", {"free": ()}, first), ("no second window", {"held": ()}, second),
                                 ("the second window only before the F4 tick", {"held": range(20, 30)}, second)):
            with self.subTest(case=name):
                self.assert_inconclusive(rules.k5(self.f4("3i-" + name, cl.f4_ops(**kw)), VALUES), "K5", reason)
        # one refusal in each window is enough, the second one exactly at the F4 tick
        got = rules.k5(self.f4("3i-edges", cl.f4_ops(free=(13,), held=(40,))), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["refusals_no_writer"],
                          got["facts"]["refusals_writer_held_from_f4_tick"]), ("PASS", 1, 1))

    def test_k1_to_k4_on_the_f4_row(self):
        row = self.pass_row()
        self.assertEqual((row["fault"], row["at_tick"], row["declared_fault"], row["declared_at_tick"]),
                         (None, None, "F4", 40))
        got = {name: f(row, VALUES) for name, f in rules.RULES}
        self.assert_does_not_apply(got["K3"], "K3", "the run declares no F2 or F3 fault")
        # T-12b step 15: checker-v8's K6, K7 and K8 do not apply here (docs/checker-rules.md: K6 on a section of a
        # committed form, K7 on every 1D row, K8 with no F8 declared); K4 is case 4 (F4 is not an excuse)
        self.assertEqual({k: v["verdict"] for k, v in got.items()},
                         {"K1": None, "K2": None, "K3": None, "K4": "PASS", "K5": "PASS", "K6": None, "K7": None,
                          "K8": None})
        self.assertEqual([got[k]["applies"] for k in ("K6", "K7", "K8")], [False, False, False])


class FrozenSinceV1(unittest.TestCase):
    """R88: K1-K4 are unchanged in logic. Shown on the code itself: every function K1-K4 are made of, and every
    module-level assignment they read, is byte-identical to the tag checker-v1's; the thresholds file too.

    T-12b step 15 (the swap; docs/evidence/T-12b/plan.md section 6, the row of `checker/*`): the files compared with
    the old tag are checker-v7's, read from the tag checker-v7's objects (FROZEN), no longer the working files, which
    hold checker-v8. The pin cannot hold on checker-v8 and is not asked of it: its K4 replaces checker-v7's
    (docs/checker-rules.md, "K4 Progress"), its results carry D2.11's margins, and its thresholds file adds values;
    tests/host/test_t12_rules.py (OneD) compares its K1, K2, K3 and K5 with checker-v7's on 1D rows, and
    tests/host/test_t12_thresholds.py pins its thresholds file."""
    NAMES = ("does_not_apply", "inconclusive", "passed", "failed", "first_report", "braking_start", "evidence_chain",
             "k1", "k2", "k3", "k4")
    FROZEN = "checker-v7"

    def at_tag(self, path, tag="checker-v1"):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        p = subprocess.run(["git", "--no-replace-objects", "-C", cl.REPO, "show", tag + ":" + path],
                           capture_output=True, env=env, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
        self.assertTrue(p.stdout, "%s:%s is empty" % (tag, path))
        return p.stdout

    def parts(self, source):
        tree = ast.parse(source)
        funcs = {n.name: ast.get_source_segment(source, n) for n in tree.body
                 if isinstance(n, ast.FunctionDef) and n.name in self.NAMES}
        # RULES is the list R88 extends with K5; its first four entries are AllRules.test_the_five_rules_in_order's
        assigns = [ast.get_source_segment(source, n) for n in tree.body if isinstance(n, ast.Assign)
                   and not any(isinstance(t, ast.Name) and t.id == "RULES" for t in n.targets)]
        return funcs, assigns

    def test_k1_to_k4_and_their_helpers_are_checker_v1s(self):
        old_funcs, old_assigns = self.parts(self.at_tag("checker/rules.py").decode("utf-8"))
        new_funcs, new_assigns = self.parts(self.at_tag("checker/rules.py", self.FROZEN).decode("utf-8"))
        self.assertEqual(sorted(old_funcs), sorted(self.NAMES))
        self.assertEqual(new_funcs, old_funcs)
        self.assertEqual([a for a in old_assigns if a not in new_assigns], [])     # v2 may add, never change
        self.assertTrue(any(a.startswith("TICK, X, V, CMD") for a in old_assigns))

    def test_the_thresholds_file_is_checker_v1s(self):
        self.assertEqual(self.at_tag("checker/thresholds.json", self.FROZEN), self.at_tag("checker/thresholds.json"))


class FrozenSinceV2(FrozenSinceV1):
    """T-03c (scope 3): checker-v3 changes K5 and the row gate only; K1-K4, every function they are made of, every
    module-level assignment they read, and the thresholds file are byte-identical to the tag checker-v2's."""
    TAG = "checker-v2"

    def at_tag(self, path, tag=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        p = subprocess.run(["git", "--no-replace-objects", "-C", cl.REPO, "show", (tag or self.TAG) + ":" + path],
                           capture_output=True, env=env, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr.decode("utf-8", "replace"))
        self.assertTrue(p.stdout, "%s:%s is empty" % (tag or self.TAG, path))
        return p.stdout


class K5CheckerV3(Base):
    """T-03c, checker-v3 (R117, R118, R125 Q5): K5 counts only device=motor refusals (a T-03b-form section is read as
    checker-v2 read it); it is INCONCLUSIVE on a DENIED record that contradicts itself -- a tick outside the run, a line
    outside its own tick's block, counts unlike lab_test's -- and those checks never turn its FAIL into anything else."""
    _rows = {}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.thr = ei.load_thresholds()

    def row_of(self, ops=None, edit=None, counts="lab_test", **kw):
        text, man = cl.f4_row("R1", F4, cl.f4_ops() if ops is None else ops, drives, counts=counts, **kw)
        for old, new in (edit or []):
            self.assertIn(old, text)
            text = text.replace(old, new, 1)
        return ei.read_row(cl.parse(text), man, "R1", self.thr, os.path.dirname(F4))

    def test_the_default_row_still_passes(self):
        self.assertEqual(rules.k5(self.row_of(), VALUES)["verdict"], "PASS")

    def test_r117_a_ctl_refusal_is_not_a_motor_refusal(self):
        ops = cl.f4_ops(free=())
        ops[5] = ["denied 1777 %s 1 0 ctl" % cl.SECOND]   # window 0's only refusal is of /dev/sim/ctl
        got = rules.k5(self.row_of(ops), VALUES)
        self.assert_inconclusive(got, "K5", "no attempt of a second process was refused while no one held the motor "
                                            "(R85's first window)")

    def test_r117_a_t03b_form_section_is_read_as_checker_v2_read_it(self):
        text, man = cl.f4_row("R1", F4, cl.f4_ops(), drives)
        old = text.replace(" device=motor ", " ")
        self.assertNotIn(" device=", old)
        got = rules.k5(ei.read_row(cl.parse(old), man, "R1", self.thr, os.path.dirname(F4)), VALUES)
        self.assertEqual((got["verdict"], got["facts"]["refusals"]), ("PASS", 21))

    def test_r117_a_section_in_both_forms_is_refused(self):
        text, man = cl.f4_row("R1", F4, cl.f4_ops(), drives)
        mixed = text.replace("DENIED 3 device=motor ", "DENIED 3 ", 1)
        with self.assertRaisesRegex(ei.Refused, r"DENIED lines in both forms"):
            ei.read_row(cl.parse(mixed), man, "R1", self.thr, os.path.dirname(F4))

    def test_r118j_a_tick_outside_the_run(self):
        got = rules.k5(self.row_of(edit=[("\nDENIED 41 ", "\nDENIED 999 ")]), VALUES)   # either DENIED form
        self.assert_inconclusive(got, "K5", "a DENIED line is at tick 999, outside the run's ticks 0 .. 400: the "
                                            "refusal record contradicts itself")

    def test_r118k_a_line_outside_its_tick(self):
        got = rules.k5(self.row_of(edit=[("\nDENIED 41 ", "\nDENIED 42 ")]), VALUES)   # either DENIED form
        self.assert_inconclusive(got, "K5", "the DENIED line at tick 42 is placed in tick 41's block, not its own: the "
                                            "refusal record contradicts itself")

    def test_r118l_counts_unlike_lab_tests(self):
        got = rules.k5(self.row_of(counts={"denied": 32, "held0": 16, "held1": 16}), VALUES)
        self.assert_inconclusive(got, "K5", "the section's motor refusal lines (denied=21 held0=10 held1=11) are not the "
                                            "ones lab_test counted (denied=32 held0=16 held1=16): the refusal record "
                                            "contradicts itself")
        got = rules.k5(self.row_of(counts=None), VALUES)
        self.assert_inconclusive(got, "K5", "lab_test's TEST R1 line, with its denied, held0 and held1 counts, is "
                                            "missing: the refusal record cannot be cross-checked")

    def test_r118_never_turns_a_fail_into_anything_else(self):
        # m22's shape: the second process given the motor; lab_test stops at the breach and counts nothing
        ops = cl.f4_ops(free=(), held=(), second_opens=(5,))
        for counts in (None, {"denied": 7, "held0": 0, "held1": 0}):
            with self.subTest(counts=counts):
                got = rules.k5(self.row_of(ops, counts=counts), VALUES)
                self.assertEqual(got["verdict"], "FAIL", got)


class AllRules(Base):
    def test_the_five_rules_in_order(self):
        # T-03b (R88): K5 added after K1-K4, which keep their order
        # T-12b step 15: checker-v8's eight rules (docs/checker-rules.md, "Checker rules K1-K8"; plan.md section 6)
        self.assertEqual([name for name, _ in rules.RULES], ["K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8"])
        self.assertEqual([f.__name__ for _, f in rules.RULES], ["k1", "k2", "k3", "k4", "k5", "k6", "k7", "k8"])

    def test_which_rule_applies_where(self):
        # T-03b (R88): K5 applies to none of these rows (no F4 declared); its F4 row is in K5.test_k1_to_k4_on_the_f4_row
        # T-12b step 15: nor do checker-v8's K6 (a section of a committed form), K7 (a 1D row) and K8 (no F8 declared)
        rows = {"no person, no fault": (self.row("f0", self.fixture("f0.scn"), cruise),
                                        [False, False, False, True, False, False, False, False]),
                "person, no fault": (self.row("f1-496", self.fixture("f1.scn"), cl.brake_at(496)),
                                     [True, True, False, True, False, False, False, False]),
                "person and F3": (self.row("f3", self.fixture("f3.scn"), lambda k: 2000 if k < 250 else None,
                                           {250: ["fault F3 1234 1"]}, fault="F3", at=250),
                                  [True, True, True, True, False, False, False, False])}
        for name, (row, want) in rows.items():
            with self.subTest(row=name):
                got = [f(row, VALUES) for _, f in rules.RULES]
                self.assertEqual([g["applies"] for g in got], want)
                self.assertEqual([g["verdict"] for g in got], ["PASS" if w else None for w in want])


if __name__ == "__main__":
    unittest.main()
