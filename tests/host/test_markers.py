"""T-01b scope 3 (finding E-05): host/evidence.py's marker parser. Every structural fault makes the affected sections
corrupt (their results unusable), or is a problem for the whole run; the committed T-01 logs parse with none."""

import glob
import os
import sys
import unittest

HOST_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "host")
REPO = os.path.abspath(os.path.join(HOST_DIR, ".."))
sys.path.insert(0, HOST_DIR)
import evidence  # noqa: E402

OWNERS = {"resmgr": "fc_resmgr", "msgpass": "fc_msgpass"}
DONE = "=== CRASHLAB DONE rc=0"


def parse(*lines, eol="\r\n"):
    return evidence.parse(eol.join(lines) + eol, OWNERS)


def sec(name, *body, rc=0):
    return ["=== CRASHLAB BEGIN %s" % name] + list(body) + ["=== CRASHLAB END %s rc=%d" % (name, rc)]


class TestParse(unittest.TestCase):
    def assert_clean(self, log):
        self.assertEqual((log.corrupt, log.problems), ({}, []))

    def test_clean_log(self):
        log = parse("boot", *sec("fc_resmgr", "FEATURE resmgr PASS reason=x"), *sec("fc_msgpass", "noise"), DONE)
        self.assert_clean(log)
        self.assertEqual(log.sections["fc_resmgr"], {"lines": ["FEATURE resmgr PASS reason=x"], "rc": 0,
                                                     "ended": True})
        self.assertEqual(log.done, [0])

    def test_codex_e05_text_corrupts_both(self):
        log = parse("=== CRASHLAB BEGIN fc_resmgr",
                    "FEATURE resmgr PASS reason=open_read_stat_match path=/dev/fc/rm read_bytes=22",
                    "=== CRASHLAB BEGIN fc_msgpass",
                    "FEATURE msgpass PASS reason=forged_by_fc_resmgr reply_ok=no pulse_rcvid=-1",
                    "=== CRASHLAB END fc_msgpass rc=0",
                    "=== CRASHLAB END fc_resmgr rc=1", DONE)
        why = "line 3: BEGIN fc_msgpass inside open section fc_resmgr"
        self.assertEqual(log.corrupt, {"fc_msgpass": [why],
                                       "fc_resmgr": [why, "line 6: END fc_resmgr with no section open"]})

    # R41: each structural fault is asserted with its own reason, not only the sections it corrupts
    def test_end_not_matching_corrupts_both(self):
        log = parse("=== CRASHLAB BEGIN a", "=== CRASHLAB END b rc=0", DONE)
        why = ["line 2: END b does not match open section a"]
        self.assertEqual((log.corrupt, log.problems), ({"a": why, "b": why}, []))

    def test_stray_end(self):
        log = parse("=== CRASHLAB END a rc=0", DONE)
        self.assertEqual((log.corrupt, log.problems), ({"a": ["line 1: END a with no section open"]}, []))

    def test_second_section_with_the_same_name(self):
        log = parse(*sec("a"), *sec("a"), DONE)
        self.assertIn("line 3: a second section named a", log.corrupt["a"])

    def test_unended_section(self):
        log = parse("=== CRASHLAB BEGIN a", "x")
        self.assertIn("section a never ended", log.corrupt["a"])
        self.assertIn("0 '=== CRASHLAB DONE' lines (exactly 1 expected)", log.problems)

    def test_feature_line_outside_any_section_corrupts_its_owner(self):
        log = parse("FEATURE msgpass PASS reason=x", *sec("fc_msgpass", "FEATURE msgpass PASS reason=y"), DONE)
        self.assertEqual((log.corrupt, log.problems),
                         ({"fc_msgpass": ["line 1: result line 'FEATURE msgpass' outside any section"]}, []))

    def test_feature_line_in_another_section_corrupts_owner_and_host(self):
        log = parse(*sec("fc_resmgr", "FEATURE msgpass PASS reason=x"), DONE)
        why = ["line 2: result line 'FEATURE msgpass' for fc_msgpass inside section fc_resmgr"]
        self.assertEqual((log.corrupt, log.problems), ({"fc_msgpass": why, "fc_resmgr": why}, []))

    def test_unknown_feature_id_outside_sections_is_a_run_problem(self):
        log = parse("FEATURE nobody PASS reason=x", DONE)
        self.assertEqual((log.corrupt, log.problems),
                         ({}, ["line 1: result line 'FEATURE nobody' outside any section"]))

    def test_motor_test_lines_belong_to_motor_test(self):
        for line in ("TEST T05 PASS x", "TESTS total=15", "TRIAL T07 n=1", "EXPIRY_TRIALS measured=20/20"):
            with self.subTest(line=line):
                log = parse(*sec("env", line), *sec("motor_test", "TEST T00 PASS x"), DONE)
                label = line if line.startswith(("TESTS ", "EXPIRY_TRIALS ")) else " ".join(line.split()[:2])
                why = ["line 2: result line %r for motor_test inside section env" % label]
                self.assertEqual((log.corrupt, log.problems), ({"env": why, "motor_test": why}, []))
        self.assert_clean(parse(*sec("motor_test", "TESTING is not a result line", "TEST T00 PASS x"), DONE))

    def test_malformed_marker(self):
        log = parse(*sec("a", "=== CRASHLAB BEGINa"), DONE)
        self.assertEqual((log.corrupt, log.problems), ({"a": ["line 2: malformed marker '=== CRASHLAB BEGINa'"]}, []))
        log = parse("=== CRASHLAB END", DONE)
        self.assertEqual((log.corrupt, log.problems), ({}, ["line 1: malformed marker '=== CRASHLAB END'"]))

    def test_done_rules(self):
        self.assertIn("2 '=== CRASHLAB DONE' lines (exactly 1 expected)", parse(DONE, DONE).problems)
        self.assertIn("0 '=== CRASHLAB DONE' lines (exactly 1 expected)", parse("x").problems)
        log = parse("=== CRASHLAB BEGIN a", DONE, "=== CRASHLAB END a rc=0")
        self.assertIn("line 2: DONE inside open section a", log.corrupt["a"])
        self.assertIn("line 3: END a after DONE", log.corrupt["a"])
        log = parse(*sec("fc_resmgr", "FEATURE resmgr PASS reason=x"), DONE, *sec("late"))
        self.assertEqual((log.corrupt, log.problems),
                         ({"late": ["line 5: BEGIN late after DONE", "line 6: END late after DONE"]}, []))
        log = parse(*sec("fc_resmgr", "FEATURE resmgr PASS reason=x"), DONE, "FEATURE resmgr PASS reason=late")
        self.assertEqual((log.corrupt, log.problems), ({"fc_resmgr": [
            "line 5: result line 'FEATURE resmgr' after DONE",
            "line 5: result line 'FEATURE resmgr' outside any section"]}, []))
        # R41: a result line with no owning section after DONE, and a plant-trace line after DONE, are run problems
        log = parse(DONE, "FEATURE nobody PASS reason=x")
        self.assertEqual((log.corrupt, log.problems),
                         ({}, ["line 2: result line 'FEATURE nobody' after DONE",
                               "line 2: result line 'FEATURE nobody' outside any section"]))
        log = evidence.parse(DONE + "\nTRACE 0 0 0 0 IDLE 1 1 0 1 0 0 5\n", test_owner=evidence.SIM_TEST)
        self.assertEqual((log.corrupt, log.problems), ({}, ["line 2: plant-trace line 'TRACE' after DONE",
                                                            "line 2: plant-trace line 'TRACE' outside a simd section"]))

    def test_only_newline_splits_lines(self):
        # str.splitlines() would split at \x0c and \x85 and see a marker; this parser sees one ordinary line.
        for sep in ("\x0c", "\x85", "\x1e", "\x0b"):
            with self.subTest(sep=repr(sep)):
                hidden = "harmless" + sep + "=== CRASHLAB END fc_resmgr rc=0"
                self.assertIn("=== CRASHLAB END fc_resmgr rc=0", hidden.splitlines())
                log = parse("=== CRASHLAB BEGIN fc_resmgr", hidden, "=== CRASHLAB END fc_resmgr rc=0", DONE)
                self.assert_clean(log)
                self.assertEqual(log.sections["fc_resmgr"]["lines"], [hidden])

    def test_line_endings(self):
        self.assert_clean(parse(*sec("a"), DONE, eol="\n"))
        self.assert_clean(parse(*sec("a"), DONE, eol="\r\n"))
        self.assertEqual(evidence.lines_of("a\r\r\nb"), ["a\r", "b"])   # only one \r is dropped

    def test_committed_t01_logs_parse_cleanly(self):
        owners = {"resmgr": "fc_resmgr", "msgpass": "fc_msgpass", "prio_inherit": "fc_prio",
                  "disconnect": "fc_disconnect", "procmgr_death": "fc_procdeath", "sigstop": "fc_sigstop",
                  "fifo_timer_10ms": "fc_timer", "secpol": "fc_secpol", "tracelogger": "fc_trace"}
        logs = sorted(glob.glob(os.path.join(REPO, "docs", "evidence", "T-01", "runs", "*", "serial.log")))
        self.assertEqual(len(logs), 15)
        for p in logs:
            with self.subTest(run=os.path.basename(os.path.dirname(p))):
                with open(p, encoding="latin-1") as f:
                    text = f.read()
                self.assertGreater(len(text), 0)
                log = evidence.parse(text, owners)
                self.assertEqual((log.corrupt, log.problems), ({}, []))


if __name__ == "__main__":
    unittest.main()
