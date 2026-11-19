#!/usr/bin/env python3
"""T-04d R206 (and R204): host/ktrace.py reads exactly the two forms traceprinter 1.02 printed in the R199 trial, with
the STR text checked against d0's own bytes, and refuses every other form; a marker's thread is inferred from the
last running thread on its CPU (none: INCONCLUSIVE); a trace the decoder refuses gets "marker check not run".

The tests are built from the trial's real lines (REAL below, copied verbatim from traceprinter 1.02's decode of
docs/evidence/T-04d/runs/lab-20261119T153608Z/ktrace/C7.kev) and from the trial's committed filtered texts
(docs/evidence/T-04d/trial/lab-20261119T153608Z/timeline/), re-decoded by the fixed decoder with no new QEMU run.
docs/evidence/T-04d/redgreen_r206.py runs this file on the decoder before R206 and after. Naming:
  test_red_*      fails before R206 for R206's own reason (the old decoder refuses the trial's real lines);
  test_refused_*  a line R206 refuses: refused before too (the old decoder read no real line at all), with R206's
                  reason only after;
  test_new_*      R204/R206 behaviour reached only once the real lines are read;
  the rest        pass before and after (guards).
Each failure message starts with "R206" or "R204"."""

import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
sys.path.insert(0, HERE)
import ktrace  # noqa: E402

RUN = "lab-20261119T153608Z"
RUN_DIR = os.path.join(REPO, "docs", "evidence", "T-04d", "runs", RUN)
TRIAL = os.path.join(REPO, "docs", "evidence", "T-04d", "trial", RUN)
TL = os.path.join(TRIAL, "timeline")
HEAD = ("TRACEPRINTER version 1.02\nTRACEPARSER LIBRARY version 1.02\n -- HEADER FILE INFORMATION -- \n"
        "        TRACE_CPU_NUM:: 2\n -- KERNEL EVENTS -- \n")
# the trial's real lines (C7): both forms, d0 = 0, 1, 9, 31 (form A below the printable range), 32 (a space), 34 (a
# double quote), 92 (a backslash), 126, 127 (DEL: form A), 255, 256 and 512 (STR "": a NUL first byte), 300 and 511
# (a printable first byte, then 0x01: form A), 700; and both fault marks (F5 at 0, F1 at 300)
REAL = [
    r't:0x69a7ed585e CPU:01 USREVENT        :EVENT:1000         STR:"", d0:0x00000000 d1:0x000002bc',
    r't:0x69aa75fdeb CPU:00 USREVENT        :EVENT:1000        , d0:0x00000001 d1:0x000002bc',
    r't:0x69bd8743c0 CPU:00 USREVENT        :EVENT:1000        , d0:0x00000009 d1:0x000002bc',
    r't:0x69f22916b9 CPU:00 USREVENT        :EVENT:1000        , d0:0x0000001f d1:0x000002bc',
    r't:0x69f49602d9 CPU:00 USREVENT        :EVENT:1000         STR:" ", d0:0x00000020 d1:0x000002bc',
    r't:0x69f95c2bf1 CPU:01 USREVENT        :EVENT:1000         STR:""", d0:0x00000022 d1:0x000002bc',
    r't:0x6a842131f7 CPU:01 USREVENT        :EVENT:1000         STR:"\", d0:0x0000005c d1:0x000002bc',
    r't:0x6ad57cc5ea CPU:01 USREVENT        :EVENT:1000         STR:"~", d0:0x0000007e d1:0x000002bc',
    r't:0x6ad7e00c17 CPU:01 USREVENT        :EVENT:1000        , d0:0x0000007f d1:0x000002bc',
    r't:0x6c0a1b4af2 CPU:00 USREVENT        :EVENT:1000        , d0:0x000000ff d1:0x000002bc',
    r't:0x6c0c84da67 CPU:00 USREVENT        :EVENT:1000         STR:"", d0:0x00000100 d1:0x000002bc',
    r't:0x6c75d04e61 CPU:00 USREVENT        :EVENT:1000        , d0:0x0000012c d1:0x000002bc',
    r't:0x6e6ea50bf2 CPU:01 USREVENT        :EVENT:1000        , d0:0x000001ff d1:0x000002bc',
    r't:0x6e7104bff9 CPU:01 USREVENT        :EVENT:1000         STR:"", d0:0x00000200 d1:0x000002bc',
    r't:0x7032de61e3 CPU:01 USREVENT        :EVENT:1000        , d0:0x000002bc d1:0x000002bc',
    r't:0x69a7ee6d78 CPU:01 USREVENT        :EVENT:1001         STR:"", d0:0x00000000 d1:0x00000005',
    r't:0x6c75d0de6d CPU:00 USREVENT        :EVENT:1001        , d0:0x0000012c d1:0x00000001',
]
FIELDS = re.compile(r"^t:0x([0-9a-f]+) CPU:(\d\d) .*:EVENT:(\d+) .*d0:0x([0-9a-f]{8}) d1:0x([0-9a-f]{8})$")


def fields(line):
    m = FIELDS.match(line)
    return int(m.group(1), 16), int(m.group(2)), int(m.group(3)), int(m.group(4), 16), int(m.group(5), 16)


def parse_one(line):
    """The one event of a text holding just this line; Refused if the decoder refuses it."""
    return [e for e in ktrace.parse_text(HEAD + line + "\n")[1] if e["cls"] == "USREVENT"]


def read(path):
    with open(path, encoding="latin-1") as f:
        return f.read()


def verdict(row):
    with open(os.path.join(TRIAL, "verdicts", "%s.json" % row), encoding="utf-8") as f:
        return json.load(f)


class RealLines(unittest.TestCase):
    def test_red_r206_each_real_line_is_read(self):
        for line in REAL:
            with self.subTest(line=line[-40:]):
                try:
                    got = parse_one(line)
                except ktrace.Refused as e:
                    self.fail("R206: the decoder refuses a line traceprinter 1.02 printed in the trial: %s" % e)
                t, cpu, code, d0, d1 = fields(line)
                self.assertEqual([(e["t"], e["cpu"], e["code"], e["f"]["d0"], e["f"]["d1"]) for e in got],
                                 [(t, cpu, code, d0, d1)], "R206: %s" % line)

    def test_the_test_generator_writes_the_real_lines(self):
        import test_t04d_r166_decoder as dec
        for line in REAL:
            self.assertEqual(dec.mark_line(*fields(line)), line, "R206: the made-up traces' generator is not the "
                             "real printed form")

    def edited(self, i, old, new, needle):
        line = REAL[i]
        self.assertEqual(line.count(old), 1)
        bad = line.replace(old, new)
        with self.assertRaisesRegex(ktrace.Refused, re.escape(needle), msg="R206: %s" % bad):
            parse_one(bad)

    def test_refused_a_str_text_that_is_not_d0s_bytes(self):
        self.edited(7, 'STR:"~"', 'STR:"}"', "is not d0's own bytes")

    def test_refused_a_str_text_for_a_d0_whose_bytes_are_not_printable(self):
        self.edited(0, "d0:0x00000000", "d0:0x00000001", "is not d0's own bytes")

    def test_refused_no_str_text_for_a_d0_whose_bytes_are_printable(self):
        self.edited(8, "d0:0x0000007f", "d0:0x0000007e", "printed without STR whose d0 bytes are printable")

    def test_refused_one_space_more_or_less_before_the_comma(self):
        self.edited(1, "1000        ,", "1000         ,", "padding is not traceprinter's")
        self.edited(1, "1000        ,", "1000       ,", "padding is not traceprinter's")

    def test_refused_one_space_more_or_less_before_str(self):
        self.edited(4, '1000         STR', '1000          STR', "padding is not traceprinter's")
        self.edited(4, '1000         STR', '1000        STR', "padding is not traceprinter's")

    def test_refused_a_d0_with_no_nul_byte(self):
        self.edited(1, "d0:0x00000001", "d0:0x41424344", "holds no NUL byte")

    def test_refused_the_class_padded_otherwise(self):
        self.edited(1, "USREVENT        :", "USREVENT       :", "in neither form traceprinter 1.02 prints")

    def test_refused_a_trailing_space_and_short_hex(self):
        self.edited(1, "d1:0x000002bc", "d1:0x000002bc ", "in neither form traceprinter 1.02 prints")
        self.edited(1, "d0:0x00000001", "d0:0x1", "in neither form traceprinter 1.02 prints")

    def test_red_r206_the_guides_form_and_a_string_event_are_refused(self):
        """Milestone 1's decoder read both; neither was printed in the trial."""
        for bad in ("t:0x1 CPU:00 USREVENT:EVENT:1000, d0:0x00000001 d1:0x000002bc",
                    't:0x1 CPU:00 USREVENT        :EVENT:1000         STR:"cycle 1"'):
            with self.assertRaisesRegex(ktrace.Refused, "in neither form traceprinter 1.02 prints", msg="R206: " + bad):
                parse_one(bad)


class TrialRows(unittest.TestCase):
    """The trial's committed filtered texts, re-decoded by the fixed decoder (no new QEMU run)."""

    def test_red_r206_the_trials_traces_are_complete_and_their_markers_agree(self):
        for row, faults in (("C6", 1), ("C7", 2)):
            with self.subTest(row=row):
                res = ktrace.run_check(RUN_DIR, row, read(os.path.join(TL, "%s.filtered.txt" % row)), verdict(row))
                self.assertEqual(res["trace"], "COMPLETE", "R206: %s: %s" % (row, res["reason"]))
                self.assertEqual(res["markers"]["result"], "AGREE", "R206: %s: %r" % (row, res["markers"]["lines"]))
                s = res["markers"]["summary"]
                self.assertEqual((s["cycle_marks"], s["fault_marks"], s["no_inferred_thread"]), (701, faults, 0),
                                 "R206: %s" % row)
                self.assertEqual(res["crosscheck"], "AGREE", "R206: %s" % row)
                self.assertTrue(ktrace.passed(res), "R206: %s" % row)
                rep = ktrace.report_text(res)
                self.assertIn("\n" + ktrace.ATTRIBUTION, rep, "R206: the report states the inference")
                self.assertEqual(rep, read(os.path.join(TL, "%s.crosscheck.txt" % row)), "R206: %s: the committed "
                                 "report is what the decoder prints" % row)
                self.assertEqual(ktrace.align_json(res["align"]), read(os.path.join(TL, "%s.align.json" % row)),
                                 "R206: %s: the committed alignment is what the decoder writes" % row)

    def test_the_filtered_texts_are_the_ones_their_records_name(self):
        import hashlib
        dec = read(os.path.join(TRIAL, "decode.txt"))
        for row in ("C6", "C7"):
            with open(os.path.join(TL, "%s.filtered.txt" % row), "rb") as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            rec = read(os.path.join(TL, "%s.filter.txt" % row))
            full = re.search(r"full_text_sha256=([0-9a-f]{64})", rec).group(1)
            self.assertIn("filtered_text_sha256=%s " % sha, rec, "R206: %s" % row)
            self.assertIn("text_sha256=%s second_pass=identical" % full, dec, "R206: %s: the decode record names the "
                          "full text the filter read" % row)

    def test_new_r206_a_marker_before_any_running_event_on_its_cpu_is_inconclusive(self):
        text = read(os.path.join(TL, "C7.filtered.txt"))
        lines = text.split("\n")
        mk = next(i for i, l in enumerate(lines) if " USREVENT " in l and "d0:0x00000000 d1:0x000002bc" in l)
        start = lines.index(ktrace.HEADER_END) + 1
        moved = lines[:start] + [lines[mk]] + [l for i, l in enumerate(lines[start:], start) if i != mk]
        res = ktrace.run_check(RUN_DIR, "C7", "\n".join(moved), verdict("C7"))
        m = res["markers"]
        self.assertEqual(m["result"], "INCONCLUSIVE", "R206: %r" % m["lines"][-3:])
        self.assertEqual(m["summary"]["no_inferred_thread"], 1, "R206")
        self.assertTrue(m["lines"][-1].startswith("markers: INCONCLUSIVE: line %d: event 1000 (data0 0) on CPU" % (
            start + 1)), "R206: %s" % m["lines"][-1])
        self.assertFalse(ktrace.passed(res), "R206")

    def test_new_r204_a_refused_trace_gets_marker_check_not_run(self):
        import run_report
        text = read(os.path.join(TL, "C7.filtered.txt")).replace(" USREVENT        :EVENT:1000         STR:\"~\"",
                                                                   " USREVENT        :EVENT:1000         STR:\"}\"", 1)
        res = ktrace.run_check(RUN_DIR, "C7", text, verdict("C7"))
        self.assertEqual((res["trace"], res["markers"]["result"]), ("INCONCLUSIVE", "NOT RUN"), "R204: %r" % (
            res["reason"],))
        saved = run_report.timeline_res
        run_report.timeline_res = lambda *a: (res, None)
        try:
            k = run_report.kernel_entry("docs/evidence/T-04d/runs/%s" % RUN, "C7", verdict("C7"),
                                        {"C7": "row=C7 dump_sha256=%s" % ("0" * 64)}, "t")
        finally:
            run_report.timeline_res = saved
        self.assertTrue(k["text"].startswith("Kernel facts: INCONCLUSIVE; marker check not run ("), "R204: %s" % k["text"])
        self.assertEqual(k["markers_result"], "NOT RUN", "R204")
        self.assertEqual(run_report.marker_counts([k, dict(k, markers_result="AGREE")]),
                         {"AGREE": 1, "DISAGREE": 0, "INCONCLUSIVE": 0, "NOT RUN": 1}, "R204: counted")


if __name__ == "__main__":
    unittest.main()
