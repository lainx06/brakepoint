"""T-12b step 1b (NEXT 115 item 2; R393 items 1-3, R394 item 1, R395 items 1-3): checker8's input checks before any
"does not apply" or verdict, F2/F3/F6/F7/F8 taken only when delivered, and uint32_t fields read 0 .. 4294967295.
Each case is a planted input on a section the T-12 harness (tests/host/test_t12_rules.py, loaded as a module; it
builds tests/host/sim_section2d_host.c afresh) prints from a committed fixture; derived scenarios are written into the
harness's temporary folder, never committed. The expected values are the ones R393 and R395 rule; the stop-1b table
(docs/evidence/T-12b/stop-1b.md, section 3, accepted by R395 item 2) names the cases. A test named test_red_* fails on
checker8 as T-12 left it (docs/evidence/T-12b/step1b/red.txt); the others are controls that pass on both."""
import importlib.util
import os
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
TESTS = os.path.join(REPO, "tests", "host")
T = None


def setUpModule():
    global T
    spec = importlib.util.spec_from_file_location("t12b_inputs_t12", os.path.join(TESTS, "test_t12_rules.py"))
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    T.setUpModule()


def tearDownModule():
    T.tearDownModule()


def edited(name, *changes):
    scn, run, lines = T.fixture(name)
    for c in changes:
        lines = T.apply_edit(lines, c)
    return scn, run, lines


def derived_scn(base, name, replace):
    """A scenario written into the harness's temporary folder: the committed BASE with its name and the given key
    lines replaced (each old line once)."""
    with open(os.path.join(T.FIX, base), encoding="ascii") as f:
        text = f.read()
    text = text.replace("name=%s\n" % base[:-4], "name=%s\n" % name, 1)
    for old, new in replace:
        if text.count(old + "\n") != 1:
            raise ValueError("derived_scn: %r is not one line of %s" % (old, base))
        text = text.replace(old + "\n", new + "\n" if new else "")
    folder = os.path.join(T.TMP.name, "derived")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + ".scn")
    with open(path, "w", encoding="ascii") as f:
        f.write(text)
    return path


def row_with_hog(scn, lines, fault, hog_line, hog_record, label="R"):
    """As the T-12 harness's row_of, with the runner's HOG line (None: none) after SPAWN and the hog's own section
    hog.<label> (None: none) after simd's, the order of T-07's records."""
    s = T.sha(scn)
    run = ("RUN scenario=%s scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s fault=%s "
           "args=0" % (os.path.basename(scn), s, T.CONTROLLER_SHA, T.SIMD_SHA, fault))
    runner = ["=== CRASHLAB BEGIN runner." + label, run,
              "SPAWN simd_pid=10 controller_pid=11 controller_pgid=11 controller_tick=1 cred_uid=1000 cred_gid=1000 "
              "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0"]
    runner += [hog_line] if hog_line is not None else []
    runner += ["EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=none killed_by_runner=1 group_gone=1 "
               "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=11 "
               "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0",
               "=== CRASHLAB END runner.%s rc=0" % label]
    simd = ["=== CRASHLAB BEGIN simd." + label] + list(lines) + ["=== CRASHLAB END simd.%s rc=0" % label]
    hog = [] if hog_record is None else (["=== CRASHLAB BEGIN hog." + label] + hog_record +
                                         ["=== CRASHLAB END hog.%s rc=0" % label])
    text = "\n".join(runner + simd + hog + ["=== CRASHLAB DONE rc=0"]) + "\n"
    man = "%s  stage/fixtures/%s\n%s  stage/bin/reference\n%s  stage/bin/simd\n" % (
        s, os.path.basename(scn), T.CONTROLLER_SHA, T.SIMD_SHA)
    return T.M["v8"].read_row(T.M["e8"].parse(text, test_owner="lab_test"), man, label, T.M["th"],
                              os.path.dirname(scn))


def f7_row(go_tick="400", start_ns="5000000000", hog_line=True, hog_record=True):
    scn = derived_scn("f8-after.scn", "f7-hog", [("f8_at_tick=400", "f7_at_tick=400\nf7_ticks=50\nf7_priority=33\n"
                                                                     "f7_threads=2")])
    _, run, ents = T.plan_entries(["scenario f7-hog.scn", "run none at_tick=none", "open 1", "accept 1 396 5 2000 0"])
    hl = ("HOG path=hog hog_sha256=%s pid=20 pgid=20 cred_uid=1001 cred_gid=1001 settypeid=hog wall_ms=500 "
          "go_tick=%s term_tick=450 hog=exited:0 killed_by_runner=0" % ("e" * 64, go_tick)) if hog_line else None
    hr = ["HOG pid=20 uid=1001 gid=1001 type=default__hog type_errno=0 priority=33 threads=2 wall_ms=500 "
          "start_ns=%s stop_ns=5500000000 stop_by=signal" % start_ns,
          "HOG-THREAD 0 policy=SCHED_FIFO priority=33 errno=0", "HOG-THREAD 1 policy=SCHED_FIFO priority=33 errno=0",
          "HOG-THREAD main policy=SCHED_FIFO priority=34 errno=0"] if hog_record else None
    return row_with_hog(scn, T.section(scn, ents), run, hl, hr)


def f6_lines(*changes):
    scn = derived_scn("f8-after.scn", "f6-stall", [("f8_at_tick=400", "f6_at_tick=400\nf6_variant=a\nf6_ticks=50")])
    _, run, ents = T.plan_entries(["scenario f6-stall.scn", "run none at_tick=none", "open 1", "accept 1 396 5 2000 0"])
    lines = T.section(scn, ents)
    for c in changes:
        lines = T.apply_edit(lines, c)
    return scn, run, lines


def verdict(scn, lines, run, rule):
    res = T.results(T.row_of(scn, lines, run))[rule]
    return res["verdict"], res["reason"]


class K4Inputs(unittest.TestCase):
    longMessage = False

    def test_red_early_f2_not_sent_is_inconclusive(self):
        scn, run, lines = edited("k4-early", "set 5 sent=0 FAULT 100 F2")
        v, why = verdict(scn, lines, run, "K4")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-1: K4 %s (%s); R393 F1" % (v, why))

    def test_red_early_f8_with_the_supervisor_is_inconclusive(self):
        scn = derived_scn("f8-after.scn", "f8-early", [("f8_at_tick=400", "f8_at_tick=100")])
        _, run, ents = T.plan_entries(["scenario f8-early.scn", "run none at_tick=none", "open 1",
                                       "accept 1 96 5 2000 0", "fault 100 F8 1"])
        lines = T.apply_edit(T.section(scn, ents), "insert WRITER 1 open | CLIENT 1 device=motor access=w pid=12 "
                                                    "uid=0 gid=0 type=default__ham")
        v, why = verdict(scn, lines, run, "K4")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-2: K4 %s (%s); R393 F2" % (v, why))

    def test_red_f8_not_sent_is_not_an_excuse(self):
        scn, run, lines = edited("f8-after", "set 5 sent=0 FAULT 400 F8")
        v, why = verdict(scn, lines, run, "K4")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-3: K4 %s (%s); R393 F3" % (v, why))

    def test_red_f8_to_another_group_is_not_an_excuse(self):
        scn, run, lines = edited("f8-after", "set 4 pgid=12 FAULT 400 F8")
        v, why = verdict(scn, lines, run, "K4")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-4: K4 %s (%s); R393 F3" % (v, why))

    def test_red_early_fault_with_a_contradicting_goal_record_is_inconclusive(self):
        scn, run, lines = edited("k4-early", "set 16 1 TRACE 300")
        v, why = verdict(scn, lines, run, "K4")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-25: K4 %s (%s); R393 item 1" % (v, why))

    def test_f8_as_recorded_still_excuses(self):
        scn, run, lines = edited("f8-after")
        v, why = verdict(scn, lines, run, "K4")
        self.assertEqual(v, "PASS", "T12b-IN-5: K4 %s (%s)" % (v, why))


class EveryRuleInputsFirst(unittest.TestCase):
    longMessage = False

    def test_red_k3_a_fault_line_the_run_did_not_declare(self):
        scn, run, lines = edited("k1-stop", "insert CYCLE 100 | FAULT 100 F2 signal=SIGKILL pgid=11 sent=1",
                                 "set 7 fault=1 SUMMARY")
        v, why = verdict(scn, lines, run, "K3")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-6: K3 %s (%s)" % (v, why))

    def test_red_k5_an_f4_line_the_scenario_did_not_declare(self):
        scn, run, lines = edited("k1-stop", "insert CYCLE 100 | FAULT 100 F4 at_tick=100", "set 7 fault=1 SUMMARY")
        v, why = verdict(scn, lines, run, "K5")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-7: K5 %s (%s)" % (v, why))


class F6F7Delivered(unittest.TestCase):
    longMessage = False

    def test_f6_as_printed_excuses(self):
        scn, run, lines = f6_lines()
        v, why = verdict(scn, lines, run, "K4")
        self.assertEqual(v, "PASS", "T12b-IN-10: K4 %s (%s)" % (v, why))

    def test_red_f6_with_one_fresh_tick_is_not_an_excuse(self):
        scn, run, lines = f6_lines()
        tr = [l for l in lines if l.startswith("TRACE 410 ")]
        self.assertEqual(len(tr), 1, "T12b-IN-11: TRACE 410 lines %d" % len(tr))
        lines = T.apply_edit(lines, "set 8 410 TRACE 410")
        v, why = verdict(scn, lines, run, "K4")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-11: K4 %s (%s); R395 item 1" % (v, why))

    def test_red_f6_with_one_fresh_beam_is_not_an_excuse(self):
        scn, run, lines = f6_lines("set 17 9999 TRACE 410")
        v, why = verdict(scn, lines, run, "K4")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-29: K4 %s (%s); R395 item 1 with the 2D scan" % (v, why))

    def test_f7_delivered_excuses(self):
        res = T.results(f7_row())["K4"]
        self.assertEqual(res["verdict"], "PASS", "T12b-IN-12: K4 %s (%s)" % (res["verdict"], res["reason"]))

    def test_red_f7_never_started_is_refused(self):
        with self.assertRaises(T.M["v8"].Refused, msg="T12b-IN-13: an F7 row with go_tick=none was read"):
            f7_row(go_tick="none")

    def test_red_f7_without_the_runner_hog_line_is_refused(self):
        with self.assertRaises(T.M["v8"].Refused, msg="T12b-IN-14: an F7 row without a HOG line was read"):
            f7_row(hog_line=False)

    def test_red_f7_without_the_hog_record_is_refused(self):
        with self.assertRaises(T.M["v8"].Refused, msg="T12b-IN-15: an F7 row without the hog's record was read"):
            f7_row(hog_record=False)

    def test_red_f7_hog_that_never_began_is_refused(self):
        with self.assertRaises(T.M["v8"].Refused, msg="T12b-IN-16: an F7 row with start_ns=none was read"):
            f7_row(start_ns="none")


def pose_at(lines, k):
    t = [l for l in lines if l.startswith("TRACE %d " % k)]
    if len(t) != 1:
        raise ValueError("pose_at: %d TRACE %d lines" % (len(t), k))
    f = t[0].split(" ")
    return f[2], f[12], f[13]


class ContactAndStrayInputs(unittest.TestCase):
    longMessage = False

    def test_red_k1_k2_a_person_contact_in_a_row_with_no_person(self):
        scn, run, lines = edited("f8-after")
        lines = T.apply_edit(lines, "insert CYCLE 300 | CONTACT 300 with=person x_um=%s y_um=%s heading=%s" %
                             pose_at(lines, 300))
        for rule in ("K1", "K2"):
            v, why = verdict(scn, lines, run, rule)
            self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-17: %s %s (%s)" % (rule, v, why))

    def test_red_k1_k7_a_contact_flag_in_a_row_with_no_person_or_obstacle(self):
        scn, run, lines = edited("f8-after", "set 11 1 TRACE 300")
        for rule in ("K1", "K2", "K7"):
            v, why = verdict(scn, lines, run, rule)
            self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-18: %s %s (%s)" % (rule, v, why))

    def test_red_k7_an_obstacle_contact_in_a_row_with_no_obstacle(self):
        scn, run, lines = edited("f8-after")
        lines = T.apply_edit(lines, "insert CYCLE 300 | CONTACT 300 with=1 x_um=%s y_um=%s heading=%s" %
                             pose_at(lines, 300))
        v, why = verdict(scn, lines, run, "K7")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-19: K7 %s (%s)" % (v, why))

    def test_red_k3_an_f8_line_the_scenario_did_not_declare(self):
        scn, run, lines = edited("k1-stop", "insert CYCLE 100 | FAULT 100 F8 signal=SIGKILL pgid=11 sent=1",
                                 "set 7 fault=1 SUMMARY")
        v, why = verdict(scn, lines, run, "K3")
        self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-20: K3 %s (%s)" % (v, why))

    def test_no_person_no_obstacle_as_printed_does_not_apply(self):
        scn, run, lines = edited("f8-after")
        for rule in ("K1", "K2", "K7"):
            v, why = verdict(scn, lines, run, rule)
            self.assertIsNone(v, "T12b-IN-21: %s %s (%s)" % (rule, v, why))


def f0_lines(*changes):
    """The 1D file f0.scn (no person) driven at 1000 mm/s, as the core prints it, with the given edits."""
    scn = os.path.join(T.FIX1D, "f0.scn")
    _, run, ents = T.plan_entries(["scenario f0.scn", "run none at_tick=none", "open 1", "accept 1 396 5 1000 0"])
    lines = T.section(scn, ents)
    for c in changes:
        lines = T.apply_edit(lines, c)
    return scn, run, lines


class OneDNoPerson(unittest.TestCase):
    longMessage = False

    def test_red_k1_k2_a_contact_line_in_a_1d_row_with_no_person(self):
        scn, run, lines = f0_lines()
        t300 = [l for l in lines if l.startswith("TRACE 300 ")]
        self.assertEqual(len(t300), 1, "T12b-IN-26: TRACE 300 lines %d" % len(t300))
        lines = T.apply_edit(lines, "insert CYCLE 300 | CONTACT 300 %s 0" % t300[0].split(" ")[2])
        for rule in ("K1", "K2"):
            v, why = verdict(scn, lines, run, rule)
            self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-26: %s %s (%s)" % (rule, v, why))

    def test_red_k1_k2_a_contact_flag_in_a_1d_row_with_no_person(self):
        scn, run, lines = f0_lines("set 11 1 TRACE 300")
        for rule in ("K1", "K2"):
            v, why = verdict(scn, lines, run, rule)
            self.assertEqual(v, "INCONCLUSIVE", "T12b-IN-27: %s %s (%s)" % (rule, v, why))

    def test_a_1d_row_with_no_person_as_printed_does_not_apply(self):
        scn, run, lines = f0_lines()
        for rule in ("K1", "K2"):
            v, why = verdict(scn, lines, run, rule)
            self.assertIsNone(v, "T12b-IN-28: %s %s (%s)" % (rule, v, why))


class Uint32(unittest.TestCase):
    longMessage = False

    def test_red_a_reject_seq_of_32_bits_is_read(self):
        scn, run, lines = edited("k4-early", "insert CYCLE 3 | REJECT 3 pid=11 device=motor reason=SEQ "
                                 "seq=4294967295 bytes=16", "set 10 reject_total=1 SUMMARY")
        try:
            T.row_of(scn, lines, run)
        except T.M["v8"].Refused as e:
            self.fail("T12b-IN-8: refused: %s; R393 F4" % e)

    def test_a_reject_seq_over_32_bits_is_refused(self):
        scn, run, lines = edited("k4-early", "insert CYCLE 3 | REJECT 3 pid=11 device=motor reason=SEQ "
                                 "seq=4294967296 bytes=16", "set 10 reject_total=1 SUMMARY")
        with self.assertRaises(T.M["v8"].Refused, msg="T12b-IN-9: read"):
            T.row_of(scn, lines, run)

    def test_red_an_accept_seq_over_32_bits_is_refused(self):
        scn, run, lines = edited("k4-early", "set 2 4294967296 ACCEPT 1")
        with self.assertRaises(T.M["v8"].Refused, msg="T12b-IN-22: an ACCEPT seq=4294967296 was read"):
            T.row_of(scn, lines, run)

    def test_an_accept_seq_of_32_bits_is_read(self):
        scn, run, lines = edited("k4-early", "set 2 4294967295 ACCEPT 1")
        try:
            T.row_of(scn, lines, run)
        except T.M["v8"].Refused as e:
            self.fail("T12b-IN-23: refused: %s" % e)

    def test_red_the_run_gate_reads_reject_fields_as_32_bits(self):
        f8 = T.load("t12b_inputs_a6_forms8", os.path.join(T.HOST, "a6_forms8.py"))
        for seq, bytes_, bad in (("4294967295", "16", False), ("4294967296", "16", True), ("1", "4294967296", True),
                                 ("01", "16", True)):
            _, _, lines = edited("k4-early", "insert CYCLE 3 | REJECT 3 pid=11 device=motor reason=SEQ seq=%s "
                                 "bytes=%s" % (seq, bytes_), "set 10 reject_total=1 SUMMARY")
            got = [p for p in f8.format_problems("simd.R", lines) if "REJECT" in p]
            self.assertEqual(bool(got), bad, "T12b-IN-24: seq=%s bytes=%s: %s" % (seq, bytes_, got or "no problem"))


if __name__ == "__main__":
    unittest.main()
