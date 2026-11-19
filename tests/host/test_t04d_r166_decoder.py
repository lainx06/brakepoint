#!/usr/bin/env python3
"""T-04d R166 (plan.md section 1.3): host/ktrace.py's marker check (check 5, M1-M4), its stricter parsing and its
filter, on made-up post-R166 traces: T-05's recorded C7 trace (docs/evidence/T-05/timeline/lab-20261114T043339Z) with
simd's markers written into it where simd makes them (sim_marks.h's order: cycle mark k after tick k's timer pulse
and before simd's TimerSettime entry of tick k, mark 0 before the first one; each fault mark right after its tick's
cycle mark), in a copy of the run folder named as a run made after R166. Also: the pre-R166 list is the committed
traced runs whose simd made no markers. Each failure message starts with "R166" (or "R206"/"R204").
T-04d R206 (the stated reason this file changed after milestone 1): the R199 trial showed the form traceprinter 1.02
really prints a user event, and milestone 1's two made-up forms (a padding I had guessed, and the SAT guide's unpadded
line) are not it. mark_line now writes the real form (form A, or form B with d0's bytes as STR), checked against the
trial's real lines in tests/host/test_t04d_r206.py; the guide's form and a string event are now refused."""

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
sys.path.insert(0, os.path.join(REPO, "host"))
import ktrace  # noqa: E402

OLD_RUN = "lab-20261114T043339Z"
NEW_RUN = "lab-20261120T000000Z"          # a made-up run id, not in PRE_R166_TRACED_RUNS
EV = os.path.join(REPO, "docs", "evidence", "T-05")
TL = os.path.join(EV, "timeline", OLD_RUN)
ROW = "C7"
BASE = {}


def no_git_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def setUpModule():
    BASE["tmp"] = tempfile.mkdtemp()
    folder = os.path.join(BASE["tmp"], NEW_RUN)
    os.makedirs(folder)
    for f in ("serial.log", "ktrace.txt"):
        shutil.copy2(os.path.join(EV, "runs", OLD_RUN, f), os.path.join(folder, f))
    BASE["run_dir"] = folder
    BASE["text"] = ktrace.read_text(os.path.join(TL, "%s.filtered.txt" % ROW))
    header, events = ktrace.parse_text(BASE["text"])
    ktrace.attribute(events)
    BASE["events"] = events
    row = ktrace.read_row(folder, ROW)
    BASE["row"] = row
    BASE["al"] = ktrace.align(header, events, row)
    with open(os.path.join(EV, "verdicts", OLD_RUN, "%s.json" % ROW), encoding="utf-8") as f:
        BASE["verdict"] = dict(json.load(f), run=NEW_RUN)
    simd = (row["simd_pid"], 1)
    sets = [e for e in events if e["who"] == simd and e["cls"] == "KER_CALL" and e["ev"] == "TIMER_SETTIME"]
    times = BASE["al"]["t"]
    receipts = {e["t"]: e for e in events if e["who"] == simd and e["cls"] == "KER_EXIT" and e["ev"] == "MSG_RECEIVEV"}
    BASE["anchors"] = [("before", sets[0])] + [("after", receipts[times[k]]) for k in range(1, len(times))]
    BASE["ctl_event"] = next(e for e in events if e.get("who") == (row["controller_pid"], 1) and
                             e["cls"] in ("KER_CALL", "KER_EXIT") and times[300] < e["t"] < times[301])


def tearDownModule():
    shutil.rmtree(BASE["tmp"])


def printed_str(d0):
    """What traceprinter 1.02 prints as STR for d0 (computed here, not by host/ktrace.py): d0's bytes, little endian,
    up to the first NUL, when every one is printable; None when one is not."""
    b = d0.to_bytes(4, "little")
    t = b[:b.index(0)] if 0 in b else b
    return t.decode("ascii") if all(0x20 <= c <= 0x7e for c in t) else None


def mark_line(t, cpu, code, d0, d1):
    """A user simple event as traceprinter 1.02 prints it (the R199 trial): the event field padded so that ", d0:"
    follows in column 18 (form A), or STR from column 19 when d0's bytes are printable (form B)."""
    field, text = "EVENT:%d" % code, printed_str(d0)
    tail = "d0:0x%08x d1:0x%08x" % (d0, d1)
    if text is None:
        return "t:0x%x CPU:%02d USREVENT        :%s, %s" % (t, cpu, field.ljust(18), tail)
    return 't:0x%x CPU:%02d USREVENT        :%sSTR:"%s", %s' % (t, cpu, field.ljust(19), text, tail)


def marked(edit=None):
    """The C7 text with simd's markers. edit(k, marks) may change the list of (t, cpu, code, d0, d1) of tick k
    before it is written (return the new list); the marks are written next to tick k's anchor event."""
    row, lines = BASE["row"], BASE["text"].split("\n")
    faults = {}
    for tick, num in row["faults"]:
        faults.setdefault(tick, []).append(num)
    inserts = []
    for k, (where, e) in enumerate(BASE["anchors"]):
        t0 = e["t"] - 10 if where == "before" else e["t"] + 1
        ms = [(t0, e["cpu"], 1000, k, row["ticks_total"])]
        ms += [(t0 + 1 + i, e["cpu"], 1001, k, num) for i, num in enumerate(faults.get(k, []))]
        if edit is not None:
            ms = edit(k, ms)
        at = e["line"] - 1 if where == "before" else e["last"]
        inserts.append((at, [mark_line(*m) for m in ms]))
    for at, ls in sorted(inserts, key=lambda x: -x[0]):
        lines[at:at] = ls
    return "\n".join(lines)


def check(text):
    return ktrace.run_check(BASE["run_dir"], ROW, text, BASE["verdict"])


class MarkersAgree(unittest.TestCase):
    def test_the_marked_trace_agrees_in_both_forms(self):
        text = marked()
        self.assertTrue(" STR:\"" in text and "        , d0:" in text, "R206: both printed forms are in the marked trace")
        for form in ("real",):
            with self.subTest(form=form):
                res = check(text)
                self.assertEqual(res["trace"], "COMPLETE", "R166: %s" % res["reason"])
                self.assertEqual(res["markers"]["result"], "AGREE", "R166: %r" % res["markers"]["lines"])
                self.assertTrue(ktrace.passed(res), "R166: a marked, agreeing trace must pass")
                s = res["markers"]["summary"]
                self.assertEqual((s["cycle_marks"], s["fault_marks"]), (701, 2), "R166: %r" % s)
                self.assertEqual(res["align"]["markers"], s, "R166: the alignment file carries the summary")
                rep = ktrace.report_text(res)
                self.assertIn("\nmarkers: AGREE (every cycle mark in its own cycle", rep, "R166: " + rep[:400])
                self.assertIn("F5 at cycle 0, F1 at cycle", rep, "R166: " + rep[:600])

    def test_a_pre_r166_run_is_read_as_before(self):
        res = ktrace.run_check(os.path.join(EV, "runs", OLD_RUN), ROW, BASE["text"],
                               dict(BASE["verdict"], run=OLD_RUN))
        self.assertIsNone(res["markers"], "R166: a run made before the markers gets no marker check")
        self.assertNotIn("markers", res["align"], "R166: and nothing new in its alignment file")
        self.assertNotIn("markers", ktrace.report_text(res), "R166: nor in its report")


class MarkersDisagree(unittest.TestCase):
    def refused(self, text, needle):
        res = check(text)
        self.assertEqual(res["trace"], "COMPLETE", "R166: the edit must not break the trace itself: %s" % res["reason"])
        m = res["markers"]
        self.assertIsNotNone(m, "R166: %s: a run after R166 got no marker check" % needle)
        self.assertEqual(m["result"], "DISAGREE", "R166: %s: not refused; %r" % (needle, m["lines"]))
        self.assertTrue(any(needle in l for l in m["lines"]), "R166: %s not among %r" % (needle, m["lines"]))
        self.assertFalse(ktrace.passed(res), "R166: check must not pass with markers DISAGREE")
        self.assertIn("\nmarkers: DISAGREE: ", ktrace.report_text(res), "R166")

    def test_no_marks_in_a_run_after_r166(self):
        self.refused(BASE["text"], "0 mark(s)")

    def test_m1_a_mark_on_another_thread(self):
        e = BASE["ctl_event"]
        lines = marked(edit=lambda k, ms: [m for m in ms if not (k == 300 and m[2] == 1000)]).split("\n")
        i = next(i for i, l in enumerate(lines) if l.startswith("t:0x%x " % e["t"]))
        lines.insert(i + 1, mark_line(e["t"] + 1, e["cpu"], 1000, 300, BASE["row"]["ticks_total"]))
        self.refused("\n".join(lines), "is on thread %d/1, not simd's thread" % BASE["row"]["controller_pid"])

    def test_m2_a_missing_cycle_mark(self):
        self.refused(marked(edit=lambda k, ms: ms[1:] if k == 300 else ms), "first difference at position 300")

    def test_m2_a_doubled_cycle_mark(self):
        self.refused(marked(edit=lambda k, ms: [ms[0], (ms[0][0] + 1,) + ms[0][1:]] + ms[1:] if k == 300 else ms),
                     "first difference at position 301")

    def test_m2_a_wrong_cycle_number(self):
        self.refused(marked(edit=lambda k, ms: [ms[0][:3] + (301, ms[0][4])] + ms[1:] if k == 300 else ms),
                     "first difference at position 300")

    def test_m2_a_wrong_data1(self):
        self.refused(marked(edit=lambda k, ms: [ms[0][:4] + (699,)] + ms[1:] if k == 300 else ms),
                     "cycle mark 300 has data1 699")

    def test_m3_a_cycle_mark_after_its_ticks_timer_settime(self):
        late = BASE["al"]["set_t"][300] + 1
        self.refused(marked(edit=lambda k, ms: [(late,) + ms[0][1:]] + ms[1:] if k == 300 else ms),
                     "cycle mark 300 is outside its place")

    def test_m3_mark_0_after_the_first_timer_settime(self):
        late = BASE["al"]["t"][0] + 1
        self.refused(marked(edit=lambda k, ms: [(late + i,) + m[1:] for i, m in enumerate(ms)] if k == 0 else ms),
                     "cycle mark 0 is outside its place")

    def test_m4_a_missing_fault_mark(self):
        self.refused(marked(edit=lambda k, ms: [m for m in ms if m[2] != 1001 or m[4] != 1]), "are not simd's FAULT")

    def test_m4_an_extra_fault_mark(self):
        self.refused(marked(edit=lambda k, ms: ms + [(ms[-1][0] + 1, ms[0][1], 1001, k, 3)] if k == 400 else ms),
                     "are not simd's FAULT")

    def test_m4_a_wrong_fault_number(self):
        self.refused(marked(edit=lambda k, ms: [m if m[2] != 1001 else m[:4] + (4,) for m in ms] if k == 0 else ms),
                     "are not simd's FAULT")

    def test_m4_a_fault_mark_before_its_cycle_mark(self):
        def edit(k, ms):
            if k == 0:
                return [(ms[0][0] + 5,) + ms[0][1:]] + [(ms[0][0] - 1,) + m[1:] for m in ms[1:]]
            return ms
        self.refused(marked(edit=edit), "is not between cycle mark 0 and the next")

    def test_a_string_event_with_a_markers_number_refuses_the_trace(self):
        """R206: a user string event is in neither printed form: the trace is refused, the marker check not run."""
        lines = marked().split("\n")
        i = next(i for i, l in enumerate(lines) if "EVENT:1000" in l and "d0:0x0000012c" in l)
        t = int(lines[i].split(" ")[0][4:], 16)
        lines.insert(i + 1, 't:0x%x CPU:%s USREVENT        :%sSTR:"cycle 300"' % (
            t + 1, lines[i].split(" ")[1][4:], "EVENT:1000".ljust(19)))
        res = check("\n".join(lines))
        self.assertEqual(res["trace"], "INCONCLUSIVE", "R206: a string event must refuse the trace")
        self.assertIn("in neither form traceprinter 1.02 prints", res["reason"], "R206: %s" % res["reason"])
        self.assertEqual(res["markers"]["result"], "NOT RUN", "R204: the marker check is not run on a refused trace")

    def test_a_marker_with_no_running_thread_before_it_is_inconclusive(self):
        """R206: a marker's thread is the last thread running on its CPU; with none before it, INCONCLUSIVE."""
        lines = marked().split("\n")
        mk = next(l for l in lines if "EVENT:1000" in l and "d0:0x0000012c" in l)
        t = int(mk.split(" ")[0][4:], 16)
        moved = [l if l != mk else mark_line(t, 3, 1000, 300, BASE["row"]["ticks_total"]) for l in lines]
        res = check("\n".join(moved))        # cycle mark 300 now on CPU 3, where no THRUNNING was ever seen
        self.assertEqual(res["trace"], "COMPLETE", "R206: %s" % res["reason"])
        m = res["markers"]
        self.assertEqual(m["result"], "INCONCLUSIVE", "R206: %r" % m["lines"][-3:])
        self.assertIn("no thread was seen running on that CPU before it", m["lines"][-1], "R206")
        self.assertTrue(any(l.startswith(ktrace.ATTRIBUTION) for l in m["lines"]), "R206: the report states the "
                        "inference")
        self.assertFalse(ktrace.passed(res), "R206: INCONCLUSIVE markers never pass")


class Parsing(unittest.TestCase):
    def head(self):
        lines = BASE["text"].split("\n")
        return lines, lines.index(ktrace.HEADER_END) + 3

    def test_a_usrevent_line_in_no_known_form_refuses(self):
        lines, i = self.head()
        lines.insert(i, "t:0x1 CPU:00 USREVENT        :EVENT:1000          d0=0x1 d1=0x2")
        with self.assertRaisesRegex(ktrace.Refused, "in neither form traceprinter 1.02 prints", msg="R206"):
            ktrace.parse_text("\n".join(lines))

    def test_the_guides_unpadded_form_refuses(self):
        """R206: the SAT guide's form, which milestone 1 read, was never printed by traceprinter 1.02: refused."""
        lines, i = self.head()
        lines.insert(i, "t:0x1 CPU:00 USREVENT:EVENT:1000, d0:0x00000001 d1:0x000002bc")
        with self.assertRaisesRegex(ktrace.Refused, "in neither form traceprinter 1.02 prints", msg="R206"):
            ktrace.parse_text("\n".join(lines))

    def test_a_t0x_line_in_no_known_form_refuses(self):
        lines, i = self.head()
        lines.insert(i, "t:0x1 CPU:00 NOCLASS:NOEVENT")
        with self.assertRaisesRegex(ktrace.Refused, "is not an event line", msg="R166: before T-04d it was a field"):
            ktrace.parse_text("\n".join(lines))

    def test_the_filter_keeps_a_user_event_of_any_process(self):
        lines, i = self.head()
        line = mark_line(2, 0, 1000, 1, 2)
        lines.insert(i, line)
        text = "\n".join(lines)
        out, kept, total = ktrace.filter_lines(text, {123456789})      # neither simd's nor the controller's pid
        self.assertIn(line, out, "R166: the filter dropped another process's mark")


class PreR166List(unittest.TestCase):
    def test_the_list_is_the_committed_traced_runs_without_markers(self):
        env = no_git_env()
        found = {}
        for card in sorted(os.listdir(os.path.join(REPO, "docs", "evidence"))):
            runs = os.path.join(REPO, "docs", "evidence", card, "runs")
            for name in sorted(os.listdir(runs)) if os.path.isdir(runs) else ():
                if not os.path.isdir(os.path.join(runs, name, "ktrace")):
                    continue
                with open(os.path.join(runs, name, "deploy-manifest.txt"), encoding="latin-1") as f:
                    m = re.search(r"(?m)^src_blob ([0-9a-f]{40}) target/sim/simd\.c ok$", f.read())
                self.assertIsNotNone(m, "R166: %s names no simd.c blob" % name)
                src = subprocess.run(["git", "-C", REPO, "cat-file", "blob", m.group(1)], capture_output=True,
                                     env=env).stdout.decode("utf-8", "replace")
                self.assertTrue(src, "R166: %s's simd.c blob is not readable" % name)
                found[name] = "sim_marks.h" in src
        pre = {n for n, has in found.items() if not has}
        self.assertEqual(pre, set(ktrace.PRE_R166_TRACED_RUNS), "R166: the pre-R166 list is not the committed "
                         "traced runs whose simd made no markers")
        self.assertEqual(len(ktrace.PRE_R166_TRACED_RUNS), 33, "R166")


if __name__ == "__main__":
    unittest.main()
