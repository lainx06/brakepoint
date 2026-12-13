"""T-04a: the checker's reading side (checker/evidence_in.py): the thresholds file, the fixture reader, the section
reader, the row gate and the run gate. Every refusal is shown once on a one-change copy and asserted by its own
message (T-01 M5, T-02 R41); the unedited input passes first, so each failure is the edit's.

Inputs are made-up lab logs printed by the real core (tests/host/checker_lab.py). No recorded lab run is read.

T-12b step 15 (the swap): checker/ holds checker-v8 from the swap on, and these tests run its reading side on the
same made-up logs of the committed forms. Each expected text that differs from checker-v7's has its reason beside it
(docs/checker-rules.md, "Thresholds" and "What a rule reads"; docs/scenario-format.md, "Keys new in v5";
docs/trace-format.md, "Parser rules"). The v5 forms' own refusals are in tests/host/test_t12_readers.py."""

import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import checker_lab as cl  # noqa: E402
import evidence_in as ei  # noqa: E402

F1 = os.path.join(cl.FIX, "f1.scn")
F3 = os.path.join(cl.FIX, "f3.scn")
F5 = os.path.join(cl.FIX, "f5.scn")
F4 = os.path.join(cl.FIX, "f4.scn")


class Thresholds(unittest.TestCase):
    def edited(self, edit):
        with open(ei.THRESHOLDS, encoding="utf-8") as f:
            t = json.load(f)
        edit(t)
        path = os.path.join(tempfile.mkdtemp(dir=cl.tmp()), "thresholds.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(t, f)
        return path

    def refused(self, path, message):
        with self.assertRaises(ei.Refused) as c:
            ei.load_thresholds(path)
        self.assertEqual(str(c.exception), message)

    def test_the_committed_file_loads_with_the_ruled_values(self):
        t = ei.load_thresholds()
        # T-12b step 15 (docs/checker-rules.md, "Thresholds"): checker-v7's four values, unchanged, three for K4 and
        # the timing gate's limit
        self.assertEqual(t["values"], {"k2_reaction_ticks": 1, "k2_margin_um": 20000, "k3_lease_ticks": 10,
                                       "k4_task_speed_mm_s": 2000, "k4_a_max_ticks": 27, "k4_djob_brake_divisor": 2,
                                       "k4_controller_priority": 30, "timing_limit_ns": 5000000})
        self.assertEqual(t["constants"], {"tick_ns": 10000000, "vmax_mm_s": 2000, "lease_ticks": 10,
                                          "robot_length_mm": 600, "lidar_max_mm": 10000})
        with open(ei.THRESHOLDS, "rb") as f:
            self.assertEqual(t["sha256"], cl.sha_bytes(f.read()))
        self.assertEqual(ei.load_thresholds(self.edited(lambda t: None))["values"], t["values"])

    def test_missing_file(self):
        self.refused(os.path.join(cl.tmp(), "no-such-thresholds.json"), "the thresholds file cannot be read")

    def test_not_json(self):
        path = os.path.join(tempfile.mkdtemp(dir=cl.tmp()), "t.json")
        with open(path, "w") as f:
            f.write("{not json")
        self.refused(path, "the thresholds file is malformed")

    def test_value_is_not_what_its_formula_gives(self):
        for name in ei.THRESHOLD_NAMES:
            def edit(t, name=name):
                t["thresholds"][name]["value"] += 1
            self.refused(self.edited(edit), "threshold %s is not what its formula gives" % name)

    def test_formula_with_a_remainder(self):
        def edit(t):
            t["thresholds"]["k2_margin_um"]["formula"]["divide_by"] = 3000000000
            t["thresholds"]["k2_margin_um"]["value"] = 6666
        self.refused(self.edited(edit), "threshold k2_margin_um is not what its formula gives")

    def test_malformed_shapes(self):
        def no_threshold(t):
            del t["thresholds"]["k3_lease_ticks"]

        def no_constant(t):
            del t["inputs"]["robot_length_mm"]

        def text_input(t):
            t["inputs"]["tick_ns"]["value"] = "10000000"

        def zero_divisor(t):
            t["thresholds"]["k2_margin_um"]["formula"]["divide_by"] = 0

        def negative_constant(t):
            t["inputs"]["lidar_max_mm"]["value"] = -1

        def not_an_object(t):
            t["inputs"] = [1, 2]
        for edit in (no_threshold, no_constant, text_input, zero_divisor, negative_constant, not_an_object):
            with self.subTest(edit=edit.__name__):
                self.refused(self.edited(edit), "the thresholds file is malformed")


class FixtureReader(unittest.TestCase):
    GOOD = cl.fixture_text("f5.scn")

    def refused(self, data, message):
        with self.assertRaises(ei.Refused) as c:
            ei.read_fixture(data)
        self.assertEqual(str(c.exception), message)

    def test_reads_the_real_fixtures(self):
        got = ei.read_fixture(self.GOOD.encode())
        self.assertEqual(got, {"name": "f5-slowlog", "ticks_total": "700", "robot_start_mm": "0", "person_x_mm": "9000",
                               "person_appear_tick": "300", "lidar_latency_ticks": "2", "accel_mm_s2": "1000",
                               "brake_mm_s2": "2000", "log_latency_ticks": "8", "f4_at_tick": "none"})
        f0 = ei.read_fixture(cl.fixture_text("f0.scn").encode())
        self.assertEqual((f0["person_appear_tick"], f0["log_latency_ticks"]), ("none", "0"))   # absent key: 0

    def test_file_format(self):
        self.refused(self.GOOD.encode() + b"# caf\xc3\xa9\n", "the fixture file is not ASCII")
        broken = "the fixture file breaks the file format (over 4096 bytes, a CR, or no final newline)"
        self.refused((self.GOOD + "#" + "x" * 100 + "\n" * 4000).encode(), broken)
        self.refused(self.GOOD.replace("\n", "\r\n", 1).encode(), broken)
        self.refused(self.GOOD.rstrip("\n").encode(), broken)

    def test_lines(self):
        self.refused(self.GOOD.replace("ticks_total=700", "ticks_total = 700").encode(), "fixture line 3 is not key=value")
        self.refused(self.GOOD.replace("ticks_total=700", "ticks_total").encode(), "fixture line 3 is not key=value")
        long_line = "name=" + "a" * 120
        self.refused(self.GOOD.replace("name=f5-slowlog", long_line).encode(), "fixture line 2 is not key=value")
        self.refused((self.GOOD + "speed=5\n").encode(), "fixture line 11: key speed is unknown or repeated")
        self.refused((self.GOOD + "ticks_total=700\n").encode(), "fixture line 11: key ticks_total is unknown or repeated")

    def test_values(self):
        for old, new, key in (("ticks_total=700", "ticks_total=0700", "ticks_total"),
                              ("ticks_total=700", "ticks_total=-700", "ticks_total"),
                              ("ticks_total=700", "ticks_total=none", "ticks_total"),
                              ("brake_mm_s2=2000", "brake_mm_s2=2e3", "brake_mm_s2"),
                              ("person_appear_tick=300", "person_appear_tick=never", "person_appear_tick"),
                              ("name=f5-slowlog", "name=F5", "name"),
                              ("name=f5-slowlog", "name=" + "a" * 33, "name")):
            with self.subTest(new=new):
                self.assertIn(old, self.GOOD)
                n = self.GOOD.split("\n").index(old) + 1
                self.refused(self.GOOD.replace(old, new).encode(), "fixture line %d: %s has a malformed value" % (n, key))

    def test_missing_key(self):
        self.refused(self.GOOD.replace("brake_mm_s2=2000\n", "").encode(), "the fixture file has no brake_mm_s2")


class SectionReader(unittest.TestCase):
    # R63 (Codex finding B-T04a-01): the SCENARIO line must have the documented keys in order, so this head is the
    # whole documented line (T-03a form). Until R63 it was "SCENARIO sha256=x file=f.scn mode=live", which the
    # reader took because it did not check the line's form.
    PAIRS = (("sha256", "x"), ("file", "f.scn"), ("name", "f"), ("ticks_total", "0"), ("robot_start_mm", "0"),
             ("person_x_mm", "0"), ("person_appear_tick", "none"), ("lidar_latency_ticks", "2"),
             ("accel_mm_s2", "1000"), ("brake_mm_s2", "2000"), ("log_latency_ticks", "0"), ("f4_at_tick", "none"),
             ("robot_length_mm", "600"),
             ("vmax_mm_s", "2000"), ("lidar_max_mm", "10000"), ("tick_ns", "10000000"), ("lease_ticks", "10"),
             ("mode", "live"))
    HEAD = "SCENARIO " + " ".join("%s=%s" % p for p in PAIRS)
    TRACE = "TRACE 0 0 0 0 IDLE 10000 10000 0 0 0 0 1000"
    ORDER = "simd.X: the SCENARIO line does not have the documented keys in the documented order " \
            "(docs/trace-format.md)"

    def refused(self, lines, message):
        with self.assertRaises(ei.Refused) as c:
            ei.parse_section("simd.X", lines)
        self.assertEqual(str(c.exception), message)

    def head(self, old, new):
        self.assertEqual(self.HEAD.count(old), 1, old)
        return self.HEAD.replace(old, new)

    def test_reads_every_documented_line(self):
        got = ei.parse_section("simd.X", [
            self.HEAD, "STALL 0 31.000", self.TRACE, "CONTACT 0 5 4", "FAULT 0 F5 log_latency_ticks=8",
            "FAULT 0 F4 at_tick=0", "FAULT 0 F3 signal=SIGSTOP pgid=7 sent=1",
            "DENIED 0 pid=99 type=unapproved_t result=EPERM writer_held=1",
            "WRITER 0 open", "ACCEPT 0 1 -2000", "LOG 0 40 replied 8",
            "LOG 0 1 end none", "SUMMARY ticks=0 trace=1 complete=1"])
        self.assertEqual(got["head"], dict(self.PAIRS))
        self.assertEqual(list(ei.SCENARIO_LINE), [k for k, _ in self.PAIRS])      # the line of docs/trace-format.md
        self.assertEqual(got["trace"], [(0, 0, 0, 0, "IDLE", 10000, 10000, 0, 0, 0, 0, 1000)])
        self.assertEqual(got["contacts"], [(0, 5, 4)])
        self.assertEqual(got["faults"], [(0, "F5", {"log_latency_ticks": "8"}), (0, "F4", {"at_tick": "0"}),
                                         (0, "F3", {"signal": "SIGSTOP", "pgid": "7", "sent": "1"})])
        self.assertEqual(got["denied"], [(0, {"pid": "99", "type": "unapproved_t", "result": "EPERM",
                                              "writer_held": "1"})])
        self.assertEqual(got["accepts"], [(0, 1, -2000)])
        self.assertEqual(got["logs"], [(0, 40, "replied", 8), (0, 1, "end", None)])
        self.assertEqual((got["writers"], got["stalls"]), (1, 1))
        self.assertEqual(got["summary"], {"ticks": "0", "trace": "1", "complete": "1"})

    def test_first_line(self):
        self.refused([], "simd.X: the first line is not SCENARIO")
        self.refused([self.TRACE], "simd.X: the first line is not SCENARIO")

    def test_each_undocumented_line_refuses_the_section(self):
        for bad in ("NOISE from a controller",
                    "TRACE 0 0 0 0 IDLE 10000 10000 0 0 0 0",            # 11 fields
                    "TRACE 0 0 0 0 MOVING 10000 10000 0 0 0 0 1000",     # no such state
                    "TRACE 0 0 +5 0 IDLE 10000 10000 0 0 0 0 1000",      # int() would take +5
                    "TRACE 0 0 0 0 IDLE 10000 10000 0 0 0 0 1e3",
                    "CONTACT 5 4", "CONTACT 0 x 4", "ACCEPT 0 1", "ACCEPT 0 1 fast",
                    "LOG 0 40 dropped 8", "LOG 0 40 replied soon", "LOG 0 40 replied",
                    "FAULT 0 F6 x=1", "FAULT zero F2 signal=SIGKILL pgid=7 sent=1", "FAULT 0 F2",
                    "WRITER 0 reopen", "WRITER x open", "STALL x 31.000", "STALL 0", "TRACE",
                    # R63 (B-T04a-01): a repeated key, which the reader would otherwise take as its last copy
                    "FAULT 0 F3 signal=SIGSTOP pgid=7 pgid=8 sent=1", "SUMMARY ticks=0 complete=0 complete=1"):
            with self.subTest(line=bad):
                self.refused([self.HEAD, bad], "simd.X: line 2 is not a plant-trace line as documented: %r" % bad[:60])

    def test_the_motor_lines_are_kept_in_their_order(self):
        # T-03b (checker-v2, K5): WRITER, ACCEPT and DENIED lines in the order simd wrote them, as K5 replays them
        got = ei.parse_section("simd.X", [
            self.HEAD, self.TRACE, "DENIED 0 pid=99 type=default__unapproved result=EPERM writer_held=0",
            "WRITER 0 open uid=1000 gid=1001 type=default__ctl", "ACCEPT 0 1 2000",
            "DENIED 0 pid=99 type=default__unapproved result=EPERM writer_held=1", "WRITER 0 close", "WRITER 0 open",
            "SUMMARY ticks=0 trace=1 complete=1"])
        # checker-v3 (R117, R118; stated reason for the two new keys): a DENIED entry also carries its device (None in
        # this, the T-03b form) and its tick block (the tick of the TRACE line before it)
        self.assertEqual(got["motor"], [
            ("denied", 0, {"pid": 99, "type": "default__unapproved", "result": "EPERM", "writer_held": 0,
                           "device": None, "block": 0}),
            ("open", 0, {"uid": 1000, "gid": 1001, "type": "default__ctl"}), ("accept", 0, (1, 2000)),
            ("denied", 0, {"pid": 99, "type": "default__unapproved", "result": "EPERM", "writer_held": 1,
                           "device": None, "block": 0}),
            ("close", 0, None), ("open", 0, None)])
        self.assertEqual((got["writers"], len(got["denied"]), got["accepts"]), (3, 2, [(0, 1, 2000)]))

    def test_denied_and_witness_lines_are_read_strictly(self):
        # T-03b (checker-v2): the documented fields, in order, each once, with numbers where numbers are documented.
        # "WRITER 0" alone made the T-03b M2 reader raise IndexError instead of refusing the section.
        for bad in ("WRITER 0", "WRITER", "WRITER 0 open uid=1000 gid=1000", "WRITER 0 close uid=1 gid=1 type=t",
                    "WRITER 0 open uid=x gid=1000 type=default__ctl", "WRITER 0 open gid=1000 uid=1000 type=t",
                    "WRITER 0 open uid=1000 gid=1000 typ=t", "WRITER 0 open uid=1000 gid=1000 type=",
                    "WRITER 0 open uid=1000 gid=1000 type=%s" % ("t" * 24),
                    "DENIED 0 pid=x type=t result=EPERM writer_held=1", "DENIED 0 pid=1 type=t result=EPERM writer_held=2",
                    "DENIED 0 type=t pid=1 result=EPERM writer_held=1", "DENIED 0 pid=1 type=t result= writer_held=1",
                    "DENIED 0 pid=1 type=t result=EPERM writer=1", "DENIED x pid=1 type=t result=EPERM writer_held=1",
                    "DENIED 0 pid=1 type=t result=EPERM writer_held=1 extra=1", "DENIED 0 pid=1 type=t result=EPERM"):
            with self.subTest(line=bad):
                self.refused([self.HEAD, bad], "simd.X: line 2 is not a plant-trace line as documented: %r" % bad[:60])

    def test_client_lines_are_read_for_their_form_only(self):
        # checker-v3 (T-03c, R115): the documented CLIENT form passes and changes nothing a rule reads
        good = "CLIENT 0 device=lidar access=r pid=1001 uid=1000 gid=1000 type=default__ctl"
        got = ei.parse_section("simd.X", [self.HEAD, self.TRACE, good, "CLIENT 0 device=motor access=rw pid=9 uid=-1 "
                                          "gid=-1 type=default", "SUMMARY ticks=0 trace=1 complete=1"])
        self.assertEqual((got["motor"], got["denied"], len(got["trace"])), ([], [], 1))
        for bad in ("CLIENT 0 device=ctl access=r pid=1 uid=0 gid=0 type=t", "CLIENT 0 device=log access=x pid=1 uid=0 "
                    "gid=0 type=t", "CLIENT 0 device=log access=w pid=x uid=0 gid=0 type=t",
                    "CLIENT 0 device=log access=w pid=1 gid=0 uid=0 type=t", "CLIENT 0 device=log access=w pid=1 uid=0 "
                    "gid=0", "CLIENT 0 device=log access=w pid=1 uid=0 gid=0 type=%s" % ("t" * 24),
                    "CLIENT x device=log access=w pid=1 uid=0 gid=0 type=t"):
            with self.subTest(bad=bad):
                self.refused([self.HEAD, bad], "simd.X: line 2 is not a plant-trace line as documented: %r" % bad[:60])

    def test_r131_access_none_and_no_other_value(self):
        # checker-v3, R131 #1: a connect with neither read nor write is access=none; any other value refuses the section
        got = ei.parse_section("simd.X", [self.HEAD, self.TRACE, "CLIENT 0 device=log access=none pid=1001 uid=1000 "
                                          "gid=1000 type=default__ctl", "SUMMARY ticks=0 trace=1 complete=1"])
        self.assertEqual(len(got["trace"]), 1)
        for bad in ("access=?", "access=rwx", "access=nonex", "access=NONE"):
            line = "CLIENT 0 device=log %s pid=1001 uid=1000 gid=1000 type=default__ctl" % bad
            with self.subTest(bad=bad):
                self.refused([self.HEAD, line], "simd.X: line 2 is not a plant-trace line as documented: %r" % line[:60])

    def test_a_line_after_summary(self):
        self.refused([self.HEAD, self.TRACE, "SUMMARY ticks=0", self.TRACE],
                     "simd.X: line 4 is not a plant-trace line as documented: %r" % self.TRACE)

    def test_scenario_repeats_a_key(self):
        # Codex finding B-T04a-01 (ruling R63): two values for one key are contradictory evidence, even when the last
        # one is the fixture's
        self.refused([self.head(" person_x_mm=0 ", " person_x_mm=9000 person_x_mm=0 "), self.TRACE],
                     "simd.X: SCENARIO repeats the key person_x_mm")
        self.refused([self.head(" person_x_mm=0 ", " person_x_mm=0 person_x_mm=0 "), self.TRACE],
                     "simd.X: SCENARIO repeats the key person_x_mm")
        self.refused([self.head(" mode=live", " mode=live mode=live").replace(" name=f ", " name=f name=f "),
                      self.TRACE], "simd.X: SCENARIO repeats the key mode name")

    def test_scenario_keys_in_the_documented_order(self):
        cases = {"two keys swapped": self.head(" accel_mm_s2=1000 brake_mm_s2=2000 ", " brake_mm_s2=2000 accel_mm_s2=1000 "),
                 "a key missing (the T-02 form)": self.head(" log_latency_ticks=0 f4_at_tick=none ", " "),
                 "a key added": self.HEAD + " speed=5",
                 "a word without =": self.head(" file=f.scn ", " file=f.scn hello "),
                 "two spaces": self.head(" file=f.scn ", " file=f.scn  "),
                 "the mode first": "SCENARIO mode=live " + self.HEAD[len("SCENARIO "):-len(" mode=live")]}
        for name, head in cases.items():
            with self.subTest(case=name):
                self.refused([head, self.TRACE], self.ORDER)


class RowGate(unittest.TestCase):
    """One good row (F3 at tick 250 on f3.scn), then one change per refusal."""

    @classmethod
    def setUpClass(cls):
        cls.thr = ei.load_thresholds()
        cls.text, cls.man = cl.one_row("C5", F3, lambda k: 2000 if k < 250 else None, {250: ["fault F3 1234 1"]},
                                       fault="F3", at=250)

    # T-12b step 15: the row gate's default is the committed fixture folders (docs/checker-rules.md, "What a rule
    # reads"), where checker-v7 had the one folder FIXTURES
    def row(self, text=None, man=None, label="C5", thr=None, fixtures_dir=ei.FIXTURE_DIRS):
        return ei.read_row(cl.parse(self.text if text is None else text), self.man if man is None else man, label,
                           thr or self.thr, fixtures_dir)

    def refused(self, message, old=None, new=None, **kw):
        text = kw.pop("text", self.text)
        if old is not None:
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        with self.assertRaises(ei.Refused) as c:
            self.row(text=text, **kw)
        self.assertTrue(str(c.exception).startswith(message), "%r does not start with %r" % (str(c.exception), message))

    def test_the_good_row(self):
        row = self.row()
        self.assertEqual((row["label"], row["controller"], row["controller_sha256"], row["scenario"], row["fault"],
                          row["at_tick"], row["pgid"]),
                         ("C5", "reference", cl.bin_sha("reference"), "f3.scn", "F3", 250, 1234))
        with open(F3, "rb") as f:
            self.assertEqual(row["scenario_sha256"], cl.sha_bytes(f.read()))
        # T-12b step 15: checker-v7's keys, then the keys new in v5 as a version-4 1D file has them
        # (docs/scenario-format.md, "Keys new in v5": no contract_version key is version 4, and such a file declares
        # no F6, F7, F8, allowance or 2D key)
        self.assertEqual(row["sc"], {"name": "f3-freeze", "ticks_total": 700, "robot_start_mm": 0, "person_x_mm": 7000,
                                     "person_appear_tick": 0, "lidar_latency_ticks": 2, "accel_mm_s2": 1000,
                                     "brake_mm_s2": 2000, "log_latency_ticks": 0, "f4_at_tick": None,
                                     "contract_version": 4, "plant": "1d", "f6": None, "f7": None, "f8_at_tick": None,
                                     "allowance": None, "robot_start_y_mm": 0, "robot_heading_mdeg": 0,
                                     "person_y_mm": 0, "person_radius_mm": 0, "yaw_accel_mrad_s2": None,
                                     "obstacles": [], "goal": None})
        self.assertEqual(len(row["trace"]), 701)
        self.assertEqual(row["faults"], [(250, "F3", {"signal": "SIGSTOP", "pgid": "1234", "sent": "1"})])
        self.assertEqual((row["accepts"][0], len(row["accepts"]), row["stalls"]), ((0, 1, 2000), 250, 0))
        self.assertEqual(row["constants"], self.thr["constants"])

    def test_a_row_with_no_fault(self):
        text, man = cl.one_row("C2", F1, cl.brake_at(496))
        row = ei.read_row(cl.parse(text), man, "C2", self.thr)
        self.assertEqual((row["fault"], row["at_tick"], row["sc"]["person_appear_tick"]), (None, None, 300))

    # --- the simd section -------------------------------------------------------------------------------------
    def test_no_section(self):
        self.refused("the run has no section simd.C9", label="C9")

    def test_section_not_clean(self):
        self.refused("section simd.C5 is not clean: line ", "\nTRACE 5 ", "\n=== CRASHLAB BEGIN other\nTRACE 5 ")

    def test_a_run_problem_makes_every_section_unclean(self):
        self.refused("section simd.C5 is not clean: 2 '=== CRASHLAB DONE' lines (exactly 1 expected)",
                     text=self.text + "=== CRASHLAB DONE rc=0\n")

    def test_section_not_ended_with_rc_0(self):
        self.refused("section simd.C5 did not end with rc=0 (rc=3)", "END simd.C5 rc=0", "END simd.C5 rc=3")

    def test_a_line_that_is_not_a_plant_trace_line(self):
        w = "\nWRITER 0 open uid=1000 gid=1000 type=default__ctl\n"   # R96 #1: the witness is on the WRITER line
        # T-12b step 15: the merged parser (host/evidence.py; docs/trace-format.md, "Parser rules") refuses a line of
        # no plant-trace kind inside a simd section first, so the section is not clean and the row gate says so, with
        # the line's number in the log; the section reader's own refusal of such a line stays shown by
        # SectionReader.test_each_undocumented_line_refuses_the_section, and through this gate by
        # test_fault_or_summary_line_repeats_a_key
        n = self.text.replace(w, "\nhello from a controller" + w).split("\n").index("hello from a controller") + 1
        self.refused("section simd.C5 is not clean: line %d: 'hello from a controller' is not a plant-trace line kind "
                     "(docs/trace-format.md, \"Parser rules\")" % n, w, "\nhello from a controller" + w)

    def test_not_a_live_run(self):
        self.refused("simd.C5 is not a live run (mode=replay)", " mode=live\n", " mode=replay\n")

    # --- the fixture ---------------------------------------------------------------------------------------------
    def test_fixture_name(self):
        self.refused("simd.C5: SCENARIO file='../f3.scn' is not a fixture name", " file=f3.scn ", " file=../f3.scn ")

    def test_fixture_file_missing(self):
        self.refused("the fixture file f3.scn cannot be read", fixtures_dir=tempfile.mkdtemp(dir=cl.tmp()))

    def test_fixture_changed_since_the_run(self):
        folder = tempfile.mkdtemp(dir=cl.tmp())
        cl.write_fixture(folder, "f3.scn", cl.fixture_text("f3.scn").replace("person_x_mm=7000", "person_x_mm=7001"))
        self.refused("fixture f3.scn: the file's sha256 ", fixtures_dir=folder)

    def test_fixture_hash_not_the_sections(self):
        with open(F3, "rb") as f:
            sha = cl.sha_bytes(f.read())
        self.refused("fixture f3.scn: the file's sha256 ", "SCENARIO sha256=%s " % sha, "SCENARIO sha256=%s " % ("0" * 64))

    def test_fixture_hash_not_the_manifests(self):
        with open(F3, "rb") as f:
            sha = cl.sha_bytes(f.read())
        self.refused("fixture f3.scn: the file's sha256 ", man=self.man.replace(sha, "0" * 64))
        self.refused("fixture f3.scn: the file's sha256 ", man=self.man.replace("stage/fixtures/f3.scn", "stage/x"))

    def test_fixture_file_refused_by_the_reader(self):
        folder = tempfile.mkdtemp(dir=cl.tmp())
        path = cl.write_fixture(folder, "f3.scn", cl.fixture_text("f3.scn") + "speed=5\n")
        with open(path, "rb") as f:
            new = cl.sha_bytes(f.read())
        with open(F3, "rb") as f:
            old = cl.sha_bytes(f.read())
        self.refused("fixture line 10: key speed is unknown or repeated", text=self.text.replace(old, new),
                     man=self.man.replace(old, new), fixtures_dir=folder)

    def test_each_scenario_key_must_be_the_fixtures(self):
        for key, value in (("name", "f3-freeze"), ("ticks_total", "700"), ("robot_start_mm", "0"),
                           ("person_x_mm", "7000"), ("person_appear_tick", "0"), ("lidar_latency_ticks", "2"),
                           ("accel_mm_s2", "1000"), ("brake_mm_s2", "2000"), ("log_latency_ticks", "0")):
            with self.subTest(key=key):
                self.refused("simd.C5: SCENARIO %s=9, but the fixture file says %s" % (key, value),
                             " %s=%s " % (key, value), " %s=9 " % key)

    def test_each_constant_must_be_the_thresholds_files(self):
        for key, value in sorted(self.thr["constants"].items()):
            with self.subTest(key=key):
                self.refused("simd.C5: SCENARIO %s=7, but the thresholds file was derived with %d" % (key, value),
                             " %s=%d " % (key, value), " %s=7 " % key)

    # --- complete evidence -----------------------------------------------------------------------------------------
    def test_a_missing_tick(self):
        line = next(l for l in self.text.split("\n") if l.startswith("TRACE 300 "))
        self.refused("simd.C5: the TRACE lines are not ticks 0 .. 700, once each", line + "\n", "")

    def test_a_tick_twice(self):
        line = next(l for l in self.text.split("\n") if l.startswith("TRACE 300 "))
        self.refused("simd.C5: the TRACE lines are not ticks 0 .. 700, once each", line + "\n", line + "\n" + line + "\n")

    def test_no_summary(self):
        line = next(l for l in self.text.split("\n") if l.startswith("SUMMARY "))
        self.refused("simd.C5 has no SUMMARY line", line + "\n", "")

    def test_lost_records(self):
        self.refused("simd.C5 is incomplete: SUMMARY complete=0 lost=1", " lost=0 complete=1", " lost=1 complete=0")

    def test_lost_alone_and_complete_alone(self):
        self.refused("simd.C5 is incomplete: SUMMARY complete=1 lost=1", " lost=0 complete=1", " lost=1 complete=1")
        self.refused("simd.C5 is incomplete: SUMMARY complete=0 lost=0", " lost=0 complete=1", " lost=0 complete=0")

    def test_each_summary_count(self):
        for key, value in (("ticks", 700), ("trace", 701), ("accept", 250), ("writer", 1), ("stall", 0), ("log", 0),
                           ("fault", 1)):
            with self.subTest(key=key):
                self.refused("simd.C5: SUMMARY's %s does not match the section's lines" % key,
                             " %s=%d " % (key, value), " %s=%d " % (key, value + 1))

    # --- the runner's RUN and SPAWN lines --------------------------------------------------------------------------
    def test_no_runner_section(self):
        self.refused("the run has no section runner.C5", text=self.text.replace("runner.C5", "runner.C6"))

    def test_runner_section_not_clean(self):
        self.refused("section runner.C5 is not clean: line 3: malformed marker", "\nSPAWN ",
                     "\n=== CRASHLAB what is this\nSPAWN ")

    def test_runner_section_rc(self):
        self.refused("section runner.C5 did not end with rc=0 (rc=4)", "END runner.C5 rc=0", "END runner.C5 rc=4")

    def test_scenario_line_of_the_row(self):
        # Codex finding B-T04a-01 (ruling R63), through the row gate: Codex's own edit, and a swapped pair
        self.refused("simd.C5: SCENARIO repeats the key person_x_mm", " person_x_mm=7000 ", " person_x_mm=0 person_x_mm=7000 ")
        self.refused("simd.C5: the SCENARIO line does not have the documented keys in the documented order",
                     " accel_mm_s2=1000 brake_mm_s2=2000 ", " brake_mm_s2=2000 accel_mm_s2=1000 ")

    def test_run_or_spawn_line_repeats_a_key(self):
        # R63, stricter than B-T04a-01 asks: the runner's lines are read the same way
        # T-12b step 15: checker-v8's row gate reads the EXIT line too (docs/checker-rules.md, "What a rule reads":
        # "the EXIT line's `restarted_pid`"), and its refusal names it
        self.refused("runner.C5: a RUN, SPAWN or EXIT line repeats the key controller", " controller=reference ",
                     " controller=buggy-fast controller=reference ")
        self.refused("runner.C5: a RUN, SPAWN or EXIT line repeats the key controller_pgid", "controller_pgid=1234 ",
                     "controller_pgid=1234 controller_pgid=1234 ")

    def test_fault_or_summary_line_repeats_a_key(self):
        for old, new, kind in ((" pgid=1234 sent=1", " pgid=99 pgid=1234 sent=1", "FAULT"),
                               (" lost=0 complete=1", " lost=1 lost=0 complete=1", "SUMMARY")):
            with self.subTest(line=kind):
                self.assertEqual(self.text.count(old), 1, old)
                with self.assertRaises(ei.Refused) as c:
                    self.row(text=self.text.replace(old, new))
                self.assertRegex(str(c.exception), r"^simd\.C5: line \d+ is not a plant-trace line as documented: '%s "
                                 % kind)

    def test_one_run_and_one_spawn_line(self):
        run = next(l for l in self.text.split("\n") if l.startswith("RUN "))
        spawn = next(l for l in self.text.split("\n") if l.startswith("SPAWN "))
        self.refused("runner.C5 has 2 RUN and 1 SPAWN lines (one of each needed)", run + "\n", run + "\n" + run + "\n")
        self.refused("runner.C5 has 1 RUN and 0 SPAWN lines (one of each needed)", spawn + "\n", "")

    def test_run_scenario(self):
        self.refused("runner.C5: RUN names scenario f1.scn (", "RUN scenario=f3.scn ", "RUN scenario=f1.scn ")
        with open(F3, "rb") as f:
            sha = cl.sha_bytes(f.read())
        self.refused("runner.C5: RUN names scenario f3.scn (000000000000)", "scenario_sha256=%s" % sha,
                     "scenario_sha256=%s" % ("0" * 64))

    def test_controller_name_and_hash(self):
        self.refused("runner.C5: RUN controller='../x' is not a binary name", " controller=reference ", " controller=../x ")
        self.refused("runner.C5: RUN controller_sha256 is not the manifest's hash for reference",
                     "controller_sha256=%s" % cl.bin_sha("reference"), "controller_sha256=%s" % cl.bin_sha("logblock"))
        self.refused("runner.C5: RUN controller_sha256 is not the manifest's hash for supervisor",
                     " controller=reference ", " controller=supervisor ")

    def test_simd_hash(self):
        self.refused("runner.C5: RUN simd_sha256 is not the manifest's hash for simd",
                     "simd_sha256=%s" % cl.bin_sha("simd"), "simd_sha256=%s" % ("0" * 64))
        self.refused("runner.C5: RUN simd_sha256 is not the manifest's hash for simd",
                     man=self.man.replace("stage/bin/simd", "stage/bin/simd2"))

    def test_spawn_pid_must_be_the_group(self):
        # Codex finding B-T03a-02 (ruling R58 Q9)
        self.refused("runner.C5: SPAWN controller_pid=99999 is not controller_pgid=1234", "controller_pid=1234",
                     "controller_pid=99999")
        self.refused("runner.C5: SPAWN has no numeric controller_pid and controller_pgid", "controller_pgid=1234 ",
                     "controller_pgid=x ")
        self.refused("runner.C5: SPAWN has no numeric controller_pid and controller_pgid", "controller_pid=1234 ", "")

    def test_run_args_must_be_0(self):
        # Codex finding B-T03a-02 (ruling R58 Q9)
        self.refused("runner.C5: RUN args=99 (a controller under test gets no argument)", " args=0\n", " args=99\n")

    def test_declared_fault(self):
        self.refused("runner.C5: RUN fault=F3 at_tick=none is not a declared fault", " fault=F3 at_tick=250 args",
                     " fault=F3 at_tick=none args")
        self.refused("runner.C5: RUN fault=none at_tick=250 is not a declared fault", " fault=F3 at_tick=250 args",
                     " fault=none at_tick=250 args")
        self.refused("runner.C5: RUN fault=F4 at_tick=250 is not a declared fault", " fault=F3 at_tick=250 args",
                     " fault=F4 at_tick=250 args")
        self.refused("runner.C5: RUN fault=F3 at_tick=-1 is not a declared fault", " fault=F3 at_tick=250 args",
                     " fault=F3 at_tick=-1 args")


class RowGateF4(unittest.TestCase):
    """T-03b (checker-v2, R88): a row that declares F4. The fixture and the RUN line must agree on it; the row's K3
    fault stays F2/F3 only; SPAWN's identity fields and the motor lines are passed on for K5."""

    @classmethod
    def setUpClass(cls):
        cls.thr = ei.load_thresholds()
        cls.text, cls.man = cl.f4_row("C9", F4, cl.f4_ops(), lambda k: 2000 if k >= 16 else None)

    def row(self, text=None):
        return ei.read_row(cl.parse(self.text if text is None else text), self.man, "C9", self.thr)

    def refused(self, message, old, new):
        self.assertEqual(self.text.count(old), 1, old)
        with self.assertRaises(ei.Refused) as c:
            self.row(self.text.replace(old, new))
        self.assertEqual(str(c.exception), message)

    def test_the_good_row(self):
        row = self.row()
        self.assertEqual((row["fault"], row["at_tick"], row["declared_fault"], row["declared_at_tick"],
                          row["sc"]["f4_at_tick"]), (None, None, "F4", 40, 40))
        self.assertEqual(row["controller_identity"], {"uid": 1000, "gid": 1000, "tag": "ctl"})
        self.assertEqual([e[0] for e in row["motor"]].count("denied"), 21)
        self.assertEqual(row["motor"][10], ("open", 14, {"uid": 1000, "gid": 1000, "type": "default__ctl"}))
        self.assertEqual(row["motor"][11], ("accept", 16, (1, 2000)))
        self.assertEqual(row["faults"], [(40, "F4", {"at_tick": "40"})])

    def test_the_run_line_must_declare_the_fixtures_f4(self):
        for old, new, said in ((" fault=F4 at_tick=40 ", " fault=none at_tick=none ", "fault=none at_tick=none"),
                               (" fault=F4 at_tick=40 ", " fault=F2 at_tick=250 ", "fault=F2 at_tick=250"),
                               (" fault=F4 at_tick=40 ", " fault=F4 at_tick=41 ", "fault=F4 at_tick=41")):
            with self.subTest(run=new):
                self.refused("runner.C9: the fixture f4.scn declares F4 at tick 40, but RUN declares %s" % said, old,
                             new)
        self.refused("runner.C9: RUN fault=F4 at_tick=x is not a declared fault", " at_tick=40 ", " at_tick=x ")

    def test_the_controllers_identity_is_read_only_when_whole(self):
        for old, new in ((" cred_uid=1000 cred_gid=1000 settypeid=ctl", ""), (" cred_gid=1000", " cred_gid=-x"),
                         (" settypeid=ctl", " settypeid=c=tl"), (" settypeid=ctl", " settypeid=")):
            with self.subTest(spawn=new):
                self.assertEqual(self.text.count(old), 1, old)
                self.assertIsNone(self.row(self.text.replace(old, new))["controller_identity"])


class RunGate(unittest.TestCase):
    """The run gate on whole run folders: the lab's own evidence check runs for real (rule 9's replay included)."""

    @classmethod
    def setUpClass(cls):
        cls.files = cl.lab_run_files()

    def gate(self, files=None, run=cl.RUN):
        runs = cl.new_runs_dir()
        try:
            return ei.run_gate(cl.write_run(runs, files or self.files, run))
        finally:
            shutil.rmtree(runs)

    def edited(self, name, old, new):
        f = dict(self.files)
        self.assertEqual(f[name].count(old), 1, old)
        f[name] = f[name].replace(old, new)
        return f

    def test_the_made_up_run_passes_even_with_git_variables_set(self):
        # a6's replay refuses to run with a GIT_* variable set (R43); the gate removes them for its own call
        with mock.patch.dict(os.environ, {"GIT_CHECKER_TEST": "1"}):
            self.assertEqual(self.gate(), [])

    def test_a_relative_run_path(self):
        runs = cl.new_runs_dir()
        cl.write_run(runs, self.files)
        old = os.getcwd()
        os.chdir(runs)
        try:
            self.assertEqual(ei.run_gate(cl.RUN + "/"), [])
        finally:
            os.chdir(old)

    def test_not_complete(self):
        got = self.gate(self.edited("result.txt", "status=COMPLETE", "status=TIMEOUT"))
        self.assertEqual(got[0], "the run gate did not accept run %s as an acceptance run (a6 exit 1)" % cl.RUN)
        self.assertIn("a6: - result.txt status=TIMEOUT (not COMPLETE)", got)

    def test_corrupt_section(self):
        got = self.gate(self.edited("serial.log", "=== CRASHLAB BEGIN simd.C2\n",
                                    "=== CRASHLAB BEGIN simd.C2\n=== CRASHLAB BEGIN other\n"))
        self.assertEqual(got[0], "the run gate did not accept run %s as an acceptance run (a6 exit 1)" % cl.RUN)
        self.assertTrue(any("plant-trace line 'SCENARIO' outside a simd section" in l for l in got), got)
        self.assertRegex(got[-1], r"^a6: \(\d+ more lines\)$")

    def test_replay_mismatch(self):
        lines = self.files["serial.log"].split("\n")
        start = lines.index("=== CRASHLAB BEGIN simd.C6")
        i = next(i for i in range(start, len(lines)) if lines[i].startswith("TRACE 450 "))
        f = lines[i].split(" ")
        f[2] = str(int(f[2]) + 1000)
        files = dict(self.files)
        files["serial.log"] = "\n".join(lines[:i] + [" ".join(f)] + lines[i + 1:])
        got = self.gate(files)
        self.assertEqual(got[0], "the run gate did not accept run %s as an acceptance run (a6 exit 1)" % cl.RUN)
        self.assertTrue(any(l.startswith("a6: - rule 9: simd.C6 is not what the core computes") for l in got), got)

    def test_lost_records(self):
        lines = self.files["serial.log"].split("\n")
        start = lines.index("=== CRASHLAB BEGIN simd.C2")
        i = next(i for i in range(start, len(lines)) if lines[i].startswith("SUMMARY "))
        files = dict(self.files)
        files["serial.log"] = "\n".join(lines[:i] + [lines[i].replace("lost=0 complete=1", "lost=1 complete=0")] +
                                        lines[i + 1:])
        got = self.gate(files)
        self.assertEqual(got[0], "the run gate did not accept run %s as an acceptance run (a6 exit 1)" % cl.RUN)
        self.assertTrue(any("simd.C2: SUMMARY disagrees with the section or is incomplete" in l for l in got), got)

    def test_a_mutant_run_is_not_an_acceptance_run(self):
        run = "lab-m1-20261114T000000Z"
        got = self.gate(run=run)
        self.assertEqual(got[0], "the run gate did not accept run %s as an acceptance run (a6 exit 1)" % run)
        self.assertTrue(any("mutant runs alone are not acceptance evidence" in l for l in got), got)

    def test_long_output_is_cut_with_a_count(self):
        files = dict(self.files)
        files["result.txt"] = "status=TIMEOUT\n"
        got = self.gate(files)
        self.assertEqual(len([l for l in got if l.startswith("a6: ")]), ei.SHOWN_GATE_LINES + 1)
        self.assertRegex(got[-1], r"^a6: \(\d+ more lines\)$")

    def test_gate_program_missing(self):
        with mock.patch.object(ei, "RUN_GATE", os.path.join(cl.tmp(), "no-such-check.py")):
            got = self.gate()
        self.assertEqual(got, ["the run gate did not accept run %s as an acceptance run (a6 exit 2)" % cl.RUN])

    def test_gate_cannot_start(self):
        with mock.patch.object(ei.subprocess, "run", side_effect=OSError("no interpreter")):
            self.assertEqual(self.gate(), ["the run gate could not be run (OSError)"])
        with mock.patch.object(ei.subprocess, "run", side_effect=ei.subprocess.TimeoutExpired("a6", 900)):
            self.assertEqual(self.gate(), ["the run gate could not be run (TimeoutExpired)"])

    def stub_gate(self, body):
        path = os.path.join(tempfile.mkdtemp(dir=cl.tmp()), "stub.py")
        with open(path, "w") as f:
            f.write(body)
        return mock.patch.object(ei, "RUN_GATE", path)

    def test_accepted_without_the_replay_line(self):
        ok = "A6 PASS run=%s (acceptance)" % cl.RUN
        with self.stub_gate("print(%r)\nprint('A6 PASS (1 run(s) checked, 0 failed)')\n" % ok):
            self.assertEqual(self.gate(), ["the run gate accepted run %s without its rule 9 replay line" % cl.RUN])
        with self.stub_gate("print(%r)\n" % ok):
            self.assertEqual(self.gate(), ["the run gate accepted run %s without its rule 9 replay line" % cl.RUN])

    def test_pass_line_with_a_failing_exit(self):
        ok = "A6 PASS run=%s (acceptance)" % cl.RUN
        with self.stub_gate("import sys\nprint(%r)\nprint('  rule 9: replay driver x')\nsys.exit(1)\n" % ok):
            self.assertEqual(self.gate()[0], "the run gate did not accept run %s as an acceptance run (a6 exit 1)" % cl.RUN)

    def test_pass_line_of_another_run(self):
        with self.stub_gate("print('A6 PASS run=lab-20000101T000000Z (acceptance)')\n"
                            "print('  rule 9: replay driver x')\n"):
            self.assertEqual(self.gate()[0], "the run gate did not accept run %s as an acceptance run (a6 exit 0)" % cl.RUN)


class ReadRun(unittest.TestCase):
    def test_reads_the_three_files(self):
        runs = cl.new_runs_dir()
        files = cl.lab_run_files()
        folder = cl.write_run(runs, files)
        log, man, env, hashes = ei.read_run(folder)
        self.assertIn("simd.C1", log.sections)
        self.assertEqual(man, files["deploy-manifest.txt"])
        self.assertEqual(env["suite"], "lab")
        self.assertEqual(hashes["serial.log"], cl.sha_bytes(files["serial.log"].encode("latin-1")))
        self.assertEqual(sorted(hashes), ["deploy-manifest.txt", "env.txt", "serial.log"])

    def test_each_file_is_needed(self):
        for name in ("serial.log", "deploy-manifest.txt", "env.txt"):
            runs = cl.new_runs_dir()
            folder = cl.write_run(runs, cl.lab_run_files())
            os.remove(os.path.join(folder, name))
            with self.assertRaises(ei.Refused) as c:
                ei.read_run(folder)
            self.assertEqual(str(c.exception), "the run folder has no readable %s" % name)


if __name__ == "__main__":
    unittest.main()
