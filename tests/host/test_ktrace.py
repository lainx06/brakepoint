"""T-05: host/ktrace.py (the kernel trace of a traced lab row: filter, completeness, alignment to simd's ticks,
cross-check against simd's LOG lines; rulings R66, R67, R70, R72) on the recorded traces of capture trial 2 and on
edited copies of them. Each failure asserts its own message (T-02 R41 lesson), and every condition of a PASS
expression is shown failing once (T-01 M5 lesson).

The recorded inputs are the committed evidence of docs/evidence/T-05: the run folder
runs/lab-20261114T043339Z, the filtered decoded texts timeline/<run>/C6.filtered.txt and C7.filtered.txt (QNX's
traceprinter output; the full texts are not committed, ruling R70 Q4) and the frozen checker's reports
verdicts/<run>/C6.json and C7.json. No QNX tool and no license is needed here.

Ruling R74 (docs/evidence/T-05/stop-crosscheck.md; the rule was refined after trial 2's data, and only for the
write after the run): in both recorded rows the kernel shows nine sends on the controller's log connection and simd
recorded eight LOG lines. The ninth was sent in tick 700, after the run's last tick, and the kernel refused it
(errno 9) without simd receiving it. Under the plan's first rule ("both lists have the same length") that was
DISAGREE: commit 8d32963 holds that state, and timeline/<run>/before-r74/ keeps its two reports. R74: the
cross-check compares simd's LOG lines with the writes simd RECEIVED; a send with no receive event is tolerated only
if the kernel shows it failed with an error, there is no receive event for it, and it was sent at or after tick
ticks_total, where simd records nothing. Every tolerated send is counted and listed. TestUnreceivedSends shows each
of the three conditions failing once: such a send is then still DISAGREE.
"""

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import ktrace  # noqa: E402

RUN = "lab-20261114T043339Z"
EV = os.path.join(REPO, "docs", "evidence", "T-05")
RUN_DIR = os.path.join(EV, "runs", RUN)
TL = os.path.join(EV, "timeline", RUN)
VER = os.path.join(EV, "verdicts", RUN)
SCRIPT = os.path.join(REPO, "host", "ktrace.py")
BASE = {}


def setUpModule():
    for row in ("C6", "C7"):
        text = ktrace.read_text(os.path.join(TL, "%s.filtered.txt" % row))
        header, events = ktrace.parse_text(text)
        ktrace.attribute(events)
        with open(os.path.join(VER, "%s.json" % row), encoding="utf-8") as f:
            verdict = json.load(f)
        info = ktrace.read_row(RUN_DIR, row)
        BASE[row] = {"text": text, "lines": text.split("\n"), "events": events, "verdict": verdict, "row": info,
                     "simd": (info["simd_pid"], 1), "ctl": (info["controller_pid"], 1)}


def without(row, events, text=None):
    """The row's text without the lines of the given events (an edited copy)."""
    lines = list((text or BASE[row]["text"]).split("\n"))
    for e in sorted(events, key=lambda e: -e["line"]):
        del lines[e["line"] - 1:e["last"]]
    return "\n".join(lines)


def find(row, pred, nth=0):
    return [e for e in BASE[row]["events"] if pred(e)][nth]


def refused_send(row):
    """The entry and the exit of the one send the kernel refused after the run's end (see the module docstring)."""
    b = BASE[row]
    i = next(i for i, e in enumerate(b["events"]) if e.get("who") == b["ctl"] and e["cls"] == "KER_CALL" and
             e["ev"] == "MSG_SENDV" and ktrace.words(e, "msg[0]")[:2] == (ktrace.IO_WRITE, 49))
    exit_ = next(e for e in b["events"][i + 1:] if e.get("who") == b["ctl"] and e["cls"] == "KER_EXIT")
    assert exit_["f"].get("ret_val") == "-1," and exit_["f"].get("errno") == "9", exit_
    return [b["events"][i], exit_]


def agreeing_text(row):
    return without(row, refused_send(row))


def check(row, text=None, run_dir=RUN_DIR, verdict=None):
    return ktrace.run_check(run_dir, row, BASE[row]["text"] if text is None else text,
                            BASE[row]["verdict"] if verdict is None else verdict)


def edited_run(row, old, new, name="serial.log"):
    """A copy of the run folder's two files with one text replaced; the caller removes the folder. In serial.log the
    text is replaced inside the row's own simd section only (simd.C7-replay holds the same LOG lines as simd.C7)."""
    root = tempfile.mkdtemp()
    folder = os.path.join(root, RUN)
    os.makedirs(folder)
    for f in ("serial.log", "ktrace.txt"):
        shutil.copy2(os.path.join(RUN_DIR, f), os.path.join(folder, f))
    with open(os.path.join(folder, name), "rb") as f:
        data = f.read()
    a, b = 0, len(data)
    if name == "serial.log":
        a = data.index(b"=== CRASHLAB BEGIN simd.%s\r\n" % row.encode())
        b = data.index(b"=== CRASHLAB END simd.%s rc=" % row.encode(), a)
    assert data[a:b].count(old) == 1, (old, data[a:b].count(old))
    with open(os.path.join(folder, name), "wb") as f:
        f.write(data[:a] + data[a:b].replace(old, new) + data[b:])
    return root, folder


class TestRecordedRows(unittest.TestCase):
    def test_the_recorded_rows(self):
        """Ruling R74 (this expectation was DISAGREE at 8d32963, by the count rule; the ruling is the reason for
        the change): complete, every tick aligned, all eight LOG lines matched with the eight writes simd received,
        every difference 0, and the one send after the run's end listed as tolerated."""
        want = {"C6": (499, 499), "C7": (506, 514)}
        for row in ("C6", "C7"):
            with self.subTest(row=row):
                res = check(row)
                self.assertEqual((res["trace"], res["reason"]), ("COMPLETE", None))
                self.assertEqual(res["align"]["ticks_total"], 700)
                self.assertEqual(len(res["align"]["tick_cycles"]), 701)
                self.assertEqual(res["align"]["other_pulses"], 1)          # the disconnect pulse at the end
                self.assertEqual(res["lines"][0], "the kernel trace has 8 write(s) to the log that simd received and "
                                 "1 send(s) that never reached simd; simd recorded 8 LOG lines")
                agree = [l for l in res["lines"] if l.startswith("write ")]
                self.assertEqual(len(agree), 8)
                self.assertTrue(all("(difference 0), reply tick" in l and l.endswith("(difference 0): agree")
                                    for l in agree), agree)
                self.assertIn("write 6: thread 1, bytes kernel=53 simd=53, accept tick kernel=%d simd=%d" % (
                    want[row][0], want[row][0]), agree[5])
                self.assertIn("reply tick kernel=%d simd=%d" % (want[row][1], want[row][1]), agree[5])
                self.assertIn("send not delivered, tolerated (R74): thread 1, 49 bytes, sent in tick 700 (at or after "
                              "the run's last tick 700, where simd records nothing); the kernel ended the call with "
                              "errno 9; simd has no receive event for it", res["lines"])
                self.assertEqual(res["lines"][-1], "tolerated sends that never reached simd: 1")
                self.assertEqual((res["crosscheck"], res["tolerated"]), ("AGREE", 1))
                self.assertTrue(ktrace.passed(res))
                rep = ktrace.report_text(res)
                self.assertIn("A2 PASS: ", rep)
                self.assertIn("tolerated sends that never reached simd: 1\n", rep)
                last = res["align"]["writes"][-1]
                self.assertEqual((last["bytes"], last["send_tick"], last["recv_tick"], last["reply_tick"],
                                  last["errno"], last["tolerated"]), (49, 700, None, None, 9, True))
                self.assertEqual([w["tolerated"] for w in res["align"]["writes"][:-1]], [False] * 8)
        self.assertEqual([c[:2] for c in check("C7")["conditions"]], [("block_covers_break", "PASS")])
        self.assertEqual([c[:2] for c in check("C6")["conditions"]], [("no_block", "PASS")])

    def test_the_committed_reports_are_what_the_program_prints(self):
        for row in ("C6", "C7"):
            with self.subTest(row=row):
                res = check(row)
                with open(os.path.join(TL, "%s.crosscheck.txt" % row), encoding="utf-8") as f:
                    self.assertEqual(f.read(), ktrace.report_text(res))
                with open(os.path.join(TL, "%s.align.json" % row), encoding="utf-8") as f:
                    text = f.read()
                self.assertEqual(text, ktrace.align_json(res["align"]))
                self.assertEqual(json.loads(text)["lanes"]["control"], res["align"]["lanes"]["control"])
                self.assertEqual(ktrace.align_json(check(row)["align"]), text)      # the same bytes again

    def test_the_hash_chain_of_the_committed_texts(self):
        """ktrace.txt (the .kev) -> decode.txt (the full text) -> <row>.filter.txt -> the filtered text."""
        decode = ktrace.read_text(os.path.join(TL, "decode.txt"))
        for row in ("C6", "C7"):
            with self.subTest(row=row):
                with open(os.path.join(RUN_DIR, "ktrace", "%s.kev" % row), "rb") as f:
                    kev = f.read()
                self.assertTrue(kev)
                self.assertEqual(BASE[row]["row"]["ktrace"]["dump_sha256"], ktrace.sha256(kev))
                self.assertEqual(BASE[row]["row"]["ktrace"]["usable"], "yes")
                self.assertIn(" kev_bytes=%d kev_sha256=%s\n" % (len(kev), ktrace.sha256(kev)), decode)
                rec = dict(t.split("=", 1) for t in ktrace.read_text(os.path.join(TL, "%s.filter.txt" % row)).split()
                           if "=" in t)
                self.assertIn(" text_sha256=%s second_pass=identical\n" % rec["full_text_sha256"], decode)
                data = BASE[row]["text"].encode("latin-1")
                self.assertTrue(data)
                self.assertEqual((rec["filtered_text_sha256"], rec["filtered_text_bytes"]),
                                 (ktrace.sha256(data), str(len(data))))

    def test_filtering_a_filtered_text_changes_nothing(self):
        b = BASE["C7"]
        out, kept, total = ktrace.filter_lines(b["text"], {b["simd"][0], b["ctl"][0]})
        self.assertEqual((out, kept), (b["text"], total))


class TestUnreceivedSends(unittest.TestCase):
    """Ruling R74: a send that simd never received is tolerated only if (1) the kernel shows it failed with an error,
    (2) there is no receive event for it, and (3) it was sent at or after tick ticks_total. Each condition failing
    once, on edited copies of the recorded trace and on made-up records: the result is then still DISAGREE."""

    def test_1_a_send_without_an_error_is_not_tolerated(self):
        entry, exit_ = refused_send("C7")
        lines = list(BASE["C7"]["lines"])
        self.assertIn("ret_val:-1, errno:9", lines[exit_["line"] - 1])
        lines[exit_["line"] - 1] = lines[exit_["line"] - 1].replace("ret_val:-1, errno:9", "status:0")
        res = check("C7", "\n".join(lines))
        self.assertEqual((res["trace"], res["crosscheck"], res["tolerated"]), ("COMPLETE", "DISAGREE", 0))
        self.assertIn("send not delivered: thread 1, 49 bytes, sent in tick 700; the kernel shows no error for it and "
                      "simd has no receive event for it: DISAGREE", res["lines"])
        self.assertEqual(res["conditions"], [])
        self.assertFalse(ktrace.passed(res))

    def test_2_a_received_write_without_a_log_line_is_not_tolerated(self):
        """With a receive event, a write is one simd received: it needs its LOG line."""
        root, folder = edited_run("C7", b"\r\nLOG 619 31 replied 627\r\n", b"\r\n")
        self.addCleanup(shutil.rmtree, root)
        res = check("C7", run_dir=folder)
        self.assertEqual((res["crosscheck"], res["tolerated"]), ("DISAGREE", 1))
        self.assertEqual(res["lines"][0], "the kernel trace has 8 write(s) to the log that simd received and 1 send(s) "
                         "that never reached simd; simd recorded 7 LOG lines")
        self.assertIn("simd received 8 write(s) in the kernel trace and recorded 7 LOG lines: DISAGREE", res["lines"])
        self.assertFalse(ktrace.passed(res))

    def test_3_a_failed_send_inside_the_run_is_not_tolerated(self):
        """The refused send's two events, moved to tick 300 of the same trace (an edited copy): the kernel then shows
        a failed, unreceived send inside the run, which simd's record cannot explain."""
        b = BASE["C7"]
        ticks = check("C7")["align"]["tick_cycles"]
        entry, exit_ = refused_send("C7")
        target = find("C7", lambda e: e.get("who") == b["ctl"] and e["cls"] == "KER_CALL" and e["ev"] == "MSG_SENDV"
                      and ktrace.tick_of(ticks, e["t"]) == 300)
        moved = []
        for e, dt in ((entry, 2), (exit_, 1)):
            block = b["lines"][e["line"] - 1:e["last"]]
            head = "t:0x%x CPU:%02d " % (target["t"] - dt, target["cpu"])
            moved += [head + block[0].split(" ", 2)[2]] + block[1:]
        lines = list(b["lines"])
        for e in (exit_, entry):                       # later lines first, so the earlier indexes stay valid
            del lines[e["line"] - 1:e["last"]]
        lines[target["line"] - 1:target["line"] - 1] = moved
        res = check("C7", "\n".join(lines))
        self.assertEqual((res["trace"], res["crosscheck"], res["tolerated"]), ("COMPLETE", "DISAGREE", 0))
        self.assertIn("send not delivered: thread 1, 49 bytes, sent in tick 300, inside the run (before tick 700); "
                      "the kernel ended the call with errno 9 and simd has no receive event for it: DISAGREE",
                      res["lines"])
        self.assertFalse(ktrace.passed(res))

    def test_the_rule_on_made_up_records(self):
        log = {"tick": 506, "bytes": 53, "outcome": "replied", "done_tick": 514}
        ok = {"tid": 1, "bytes": 53, "send_tick": 506, "recv_tick": 506, "reply_tick": 514, "reply": "reply",
              "errno": None}
        late = {"tid": 1, "bytes": 49, "send_tick": 700, "recv_tick": None, "reply_tick": None, "reply": None,
                "errno": 9}
        self.assertEqual(ktrace.crosscheck([ok, late], [log], 700)[::2], ("AGREE", 1))
        self.assertEqual(ktrace.crosscheck([ok, dict(late, send_tick=701)], [log], 700)[::2], ("AGREE", 1))
        self.assertEqual(ktrace.crosscheck([ok], [log], 700)[::2], ("AGREE", 0))
        for change, needle in (({"errno": None}, "the kernel shows no error for it"),             # (1)
                               ({"recv_tick": 700}, "simd received 2 write(s) in the kernel trace and recorded 1 LOG "
                                                    "lines: DISAGREE"),                            # (2)
                               ({"send_tick": 699}, "sent in tick 699, inside the run (before tick 700)"),   # (3)
                               ({"send_tick": 0}, "sent in tick 0, inside the run"),
                               ({"send_tick": -1}, "sent in tick -1, inside the run")):
            with self.subTest(change=change):
                result, lines, tolerated = ktrace.crosscheck([ok, dict(late, **change)], [log], 700)
                self.assertEqual((result, tolerated), ("DISAGREE", 0))
                self.assertTrue(any(needle in l for l in lines), lines)
        # every tolerated send is counted and listed
        result, lines, tolerated = ktrace.crosscheck([ok, late, dict(late, tid=2, bytes=31)], [log], 700)
        self.assertEqual((result, tolerated), ("AGREE", 2))
        self.assertEqual(len([l for l in lines if l.startswith("send not delivered, tolerated (R74): ")]), 2)
        self.assertEqual(lines[-1], "tolerated sends that never reached simd: 2")

    def test_a_trace_without_the_send_after_the_run_agrees_with_none_tolerated(self):
        res = check("C7", agreeing_text("C7"))
        self.assertEqual((res["crosscheck"], res["tolerated"]), ("AGREE", 0))
        self.assertEqual(res["lines"][-1], "tolerated sends that never reached simd: 0")


class TestAgreePath(unittest.TestCase):
    """The rest of the pipeline on the recorded rows, and on edited copies of the run's records."""

    def test_agree_and_the_cards_conditions(self):
        res = check("C7")
        self.assertEqual((res["trace"], res["crosscheck"]), ("COMPLETE", "AGREE"))
        self.assertEqual(len([l for l in res["lines"] if l.startswith("write ")]), 8)
        self.assertEqual([c[:2] for c in res["conditions"]], [("block_covers_break", "PASS")])
        self.assertIn("the checker's K2 first break is tick 510: the control thread's write of 53 bytes waits from "
                      "tick 506 to tick 514 in the kernel trace (simd: 506 to 514), which covers it",
                      res["conditions"][0][2])
        self.assertTrue(ktrace.passed(res))
        self.assertIn("A2 PASS: every tick found, and the kernel's and simd's records of each log write simd received "
                      "agree within one tick", ktrace.report_text(res))
        res = check("C6")
        self.assertEqual((res["trace"], res["crosscheck"]), ("COMPLETE", "AGREE"))
        self.assertEqual([c[:2] for c in res["conditions"]], [("no_block", "PASS")])
        self.assertIn("2 write(s) of the control thread, the longest wait spans 0 tick(s)", res["conditions"][0][2])
        self.assertTrue(ktrace.passed(res))

    def test_the_block_must_cover_the_checkers_break_tick(self):
        text = None
        for tick, verdict in ((505, "FAIL"), (506, "PASS"), (513, "PASS"), (514, "FAIL"), (520, "FAIL")):
            with self.subTest(tick=tick):
                v = copy.deepcopy(BASE["C7"]["verdict"])
                k2 = next(r for r in v["rules"] if r["rule"] == "K2")
                k2["facts"]["first_break_tick"] = tick
                res = check("C7", text, verdict=v)
                self.assertEqual(res["conditions"][0][:2], ("block_covers_break", verdict))
                self.assertEqual(ktrace.passed(res), verdict == "PASS")
                if verdict == "FAIL":
                    self.assertIn("no write of the control thread is waiting for its reply at that tick in both "
                                  "records", res["conditions"][0][2])

    def test_a_shifted_block_disagrees_and_one_tick_is_within_the_rule(self):
        text = None
        for old, new, result, needle in (
                (b"LOG 506 53 replied 514", b"LOG 508 53 replied 516", "DISAGREE",
                 "accept tick kernel=506 simd=508 (difference -2), reply tick kernel=514 simd=516 (difference -2): "
                 "DISAGREE"),
                (b"LOG 506 53 replied 514", b"LOG 506 53 replied 517", "DISAGREE", "(difference -3): DISAGREE"),
                (b"LOG 506 53 replied 514", b"LOG 506 52 replied 514", "DISAGREE", "bytes kernel=53 simd=52"),
                (b"LOG 506 53 replied 514", b"LOG 507 53 replied 515", "AGREE",
                 "accept tick kernel=506 simd=507 (difference -1), reply tick kernel=514 simd=515 (difference -1): "
                 "agree")):
            with self.subTest(new=new):
                root, folder = edited_run("C7", b"\r\n" + old + b"\r\n", b"\r\n" + new + b"\r\n")
                self.addCleanup(shutil.rmtree, root)
                res = check("C7", text, run_dir=folder)
                self.assertEqual((res["trace"], res["crosscheck"]), ("COMPLETE", result))
                self.assertTrue(any(needle in l for l in res["lines"]), res["lines"])
                self.assertEqual(ktrace.passed(res), False if result == "DISAGREE" else ktrace.passed(res))
                if result == "DISAGREE":
                    self.assertEqual(res["conditions"], [])

    def test_a_missing_log_line_or_an_unchecked_outcome(self):
        text = None
        root, folder = edited_run("C7", b"\r\nLOG 506 53 replied 514\r\n", b"\r\n")
        self.addCleanup(shutil.rmtree, root)
        res = check("C7", text, run_dir=folder)
        self.assertEqual(res["crosscheck"], "DISAGREE")
        self.assertIn("simd received 8 write(s) in the kernel trace and recorded 7 LOG lines: DISAGREE", res["lines"])
        root, folder = edited_run("C7", b"\r\nLOG 619 31 replied 627\r\n", b"\r\nLOG 619 31 lost 627\r\n")
        self.addCleanup(shutil.rmtree, root)
        res = check("C7", text, run_dir=folder)
        self.assertEqual(res["crosscheck"], "INCOMPLETE")
        self.assertIn("write 8: simd's outcome lost is not cross-checked by this program", res["lines"])
        self.assertFalse(ktrace.passed(res))

    def test_a_reply_missing_in_the_kernel_trace_disagrees(self):
        b = BASE["C7"]
        ticks = check("C7")["align"]["tick_cycles"]
        reply = find("C7", lambda e: e.get("who") == b["simd"] and e["cls"] == "COMM" and e["ev"] == "REPLY_MESSAGE"
                     and e["f"].get("tid") == "1" and ktrace.tick_of(ticks, e["t"]) == 514)
        res = check("C7", without("C7", [reply]))
        self.assertEqual(res["crosscheck"], "DISAGREE")
        self.assertIn("write 6: the kernel trace does not show simd receiving and replying to it (simd: accepted at "
                      "tick 506, replied at tick 514)", res["lines"])


class TestIncompleteTraces(unittest.TestCase):
    """A trace that is not complete is INCONCLUSIVE with its reason, and nothing of it is used (ruling R72)."""

    def refused(self, res, needle):
        self.assertEqual(res["trace"], "INCONCLUSIVE")
        self.assertIn(needle, res["reason"])
        self.assertEqual((res["crosscheck"], res["align"], res["conditions"]), (None, None, []))
        self.assertFalse(ktrace.passed(res))
        rep = ktrace.report_text(res)
        self.assertIn("trace: INCONCLUSIVE: ", rep)
        self.assertIn("A2 INCONCLUSIVE: no tick alignment and no cross-check on an incomplete trace; it is never used "
                      "in part", rep)
        self.assertNotIn("PASS", rep)

    def settime(self, nth):
        b = BASE["C7"]
        return find("C7", lambda e: e.get("who") == b["simd"] and e["cls"] == "KER_CALL" and e["ev"] == "TIMER_SETTIME",
                    nth)

    def test_a_missing_tick(self):
        e = self.settime(300)
        exit_ = next(x for x in BASE["C7"]["events"] if x["line"] > e["line"] and x.get("who") == BASE["C7"]["simd"]
                     and x["cls"] == "KER_EXIT")
        self.refused(check("C7", without("C7", [e, exit_])), "simd has 699 TimerSettime entries in the trace, the "
                     "run has 700 ticks")

    def test_a_deadline_off_by_one_nanosecond(self):
        e = self.settime(300)
        lines = list(BASE["C7"]["lines"])
        i = next(i for i in range(e["line"] - 1, e["last"]) if "itime->nsec(nsec):" in lines[i])
        nsec = int(lines[i].split(":")[1])
        lines[i] = lines[i].replace(":%d" % nsec, ":%d" % (nsec + 1))
        self.refused(check("C7", "\n".join(lines)), "tick 300: simd's TimerSettime entry 301 (line %d) arms" % e["line"])

    def test_a_relative_timer_is_not_a_tick(self):
        e = self.settime(10)
        lines = list(BASE["C7"]["lines"])
        i = next(i for i in range(e["line"] - 1, e["last"]) if "flags:0x80000000" in lines[i])
        lines[i] = lines[i].replace("0x80000000", "0x00000000")
        self.refused(check("C7", "\n".join(lines)), "tick 10: simd's TimerSettime entry 11")

    def test_a_missing_timer_pulse(self):
        b = BASE["C7"]
        pulse = find("C7", lambda e: e["cls"] == "COMM" and e["ev"] == "SND_PULSE_EXE" and
                     e["f"].get("pid") == str(b["simd"][0]), 200)
        self.refused(check("C7", without("C7", [pulse])), "699 timer pulses to simd on 1 connection(s) in the trace, "
                     "the run has 700 ticks")
        rec = find("C7", lambda e: e.get("who") == b["simd"] and e["cls"] == "COMM" and e["ev"] == "REC_PULSE", 200)
        self.refused(check("C7", without("C7", [rec])), "simd received 699 timer pulses in the trace, the run has 700 "
                     "ticks")

    def test_a_wall_time_that_is_not_the_runs(self):
        """The alignment compares two recordings; an edit of simd's own trace breaks it just the same."""
        wall = str(BASE["C7"]["row"]["wall"][0]).encode()
        root, folder = edited_run("C7", b"0 " + wall + b"\r\n", b"0 " + str(int(wall) + 1).encode() + b"\r\n")
        self.addCleanup(shutil.rmtree, root)
        self.refused(check("C7", run_dir=folder), "tick 0: simd's TimerSettime entry 1")

    def test_a_skipped_buffer_number(self):
        e = find("C7", lambda e: e["cls"] == "CONTROL" and e["ev"] == "BUFFER" and e["f"]["sequence"] == "57" and
                 e["cpu"] == 1)
        self.refused(check("C7", without("C7", [e])), "the CONTROL buffer numbers are not consecutive from 1 on every "
                     "CPU (missing_buffers=1, CPUs with buffers 2 of 2); events were lost")
        first = find("C7", lambda e: e["cls"] == "CONTROL" and e["ev"] == "BUFFER" and e["cpu"] == 0)
        self.refused(check("C7", without("C7", [first])), "missing_buffers=1")
        cpu0 = [e for e in BASE["C7"]["events"] if e["cls"] == "CONTROL" and e["ev"] == "BUFFER" and e["cpu"] == 0]
        self.refused(check("C7", without("C7", cpu0)), "CPUs with buffers 1 of 2")

    def test_an_entry_without_its_exit(self):
        b = BASE["C7"]
        exit_ = find("C7", lambda e: e.get("who") == b["ctl"] and e["cls"] == "KER_EXIT" and e["ev"] == "MSG_SENDV", 400)
        res = check("C7", without("C7", [exit_]))
        self.refused(res, "thread %d/1 enters " % b["ctl"][0])
        self.assertIn("has no exit", res["reason"])
        entry = find("C7", lambda e: e.get("who") == b["simd"] and e["cls"] == "KER_CALL" and e["ev"] == "MSG_REPLYV", 50)
        self.refused(check("C7", without("C7", [entry])), "thread %d/1 leaves MSG_REPLYV without having entered it"
                     % b["simd"][0])

    def test_a_hole_in_a_threads_states(self):
        b = BASE["C7"]
        i = next(i for i, e in enumerate(b["events"]) if e.get("who") == b["ctl"] and e["cls"] == "KER_CALL" and
                 e["ev"] == "MSG_SENDV" and ktrace.words(e, "msg[0]")[:2] == (ktrace.IO_WRITE, 53))
        running = next(e for e in reversed(b["events"][:i]) if e["cls"] == "THREAD" and e.get("who") == b["ctl"])
        self.assertEqual(running["ev"], "THRUNNING")
        # without it, the call is seen on that CPU with no thread running there that could have made it
        res = check("C7", without("C7", [running]))
        self.refused(res, "whose last state is ")
        self.assertIn("KER_", res["reason"])

    def test_names_and_identity(self):
        b = BASE["C7"]
        self.refused(check("C7", b["text"].replace("name:data/crashlab/bin/logblock", "name:data/crashlab/bin/reference")),
                     "the trace names pid %d 'data/crashlab/bin/reference', the runner says it is logblock" % b["ctl"][0])
        self.refused(check("C7", b["text"].replace("TRACE_crashlab_row:: C7", "TRACE_crashlab_row:: C6")),
                     "the trace's header says row C6")
        self.refused(check("C7", BASE["C6"]["text"]), "the trace's header says row C6")
        v = dict(b["verdict"], run="lab-20261114T041215Z")
        self.refused(check("C7", verdict=v), "the verdict file is for run lab-20261114T041215Z row C7")
        opened = find("C7", lambda e: e["cls"] == "SYSTEM" and e["ev"] == "PATHMGR_OPEN" and
                      e["f"].get("path") == "/dev/sim/log" and e["f"].get("pid") == str(b["ctl"][0]))
        self.refused(check("C7", without("C7", [opened])), "the trace does not show the controller opening /dev/sim/log")

    def test_a_trace_the_run_does_not_call_usable(self):
        for old, new in ((b"logger_lines=0 usable=yes\noverall=OK", b"logger_lines=0 usable=no\noverall=OK"),
                         (b"row=C7 state=ok", b"row=C9 state=ok")):
            with self.subTest(new=new):
                root, folder = edited_run("C7", old, new, "ktrace.txt")
                self.addCleanup(shutil.rmtree, root)
                res = check("C7", run_dir=folder)
                self.refused(res, "ktrace.txt")

    def test_text_that_is_not_traceprinters(self):
        b = BASE["C7"]
        for text, needle in (
                ("not a trace\n", "does not start with traceprinter's two version lines"),
                ("\n".join(b["lines"][:10]), "the text has no kernel-events part"),
                (b["text"].replace(ktrace.HEADER_END, ktrace.HEADER_END + "\nfree text", 1), "is not an event line"),
                (b["text"].replace("sequence = 1, num_events", "sequence 1 num_events", 1),
                 "a CONTROL BUFFER line without its numbers"),
                ("\n".join(b["lines"][:b["lines"].index(ktrace.HEADER_END) + 1]) + "\n", "the text holds no event")):
            with self.subTest(needle=needle):
                self.refused(check("C7", text), needle)


class TestConditionsAlone(unittest.TestCase):
    """a4() on made-up records: each condition of each PASS expression failing once."""

    ROW0 = {"log_latency_ticks": 0}
    ROW8 = {"log_latency_ticks": 8}

    def write(self, **over):
        w = {"tid": 1, "bytes": 53, "send_tick": 498, "recv_tick": 498, "reply_tick": 498, "exit_tick": 498}
        w.update(over)
        return w

    def test_no_block(self):
        log = {"tick": 498, "bytes": 53, "outcome": "replied", "done_tick": 498}
        good = ktrace.a4([self.write()], [log], self.ROW0, {"verdict": "PASS"})
        self.assertEqual([c[:2] for c in good], [("no_block", "PASS")])
        self.assertEqual(ktrace.a4([self.write(exit_tick=499)], [log], self.ROW0, {})[0][1], "PASS")   # one tick is allowed
        for w, g in ((self.write(exit_tick=500), log), (self.write(reply_tick=500), log),
                     (self.write(), dict(log, done_tick=500)), (self.write(exit_tick=None), log),
                     (self.write(reply_tick=None), log), (self.write(), dict(log, done_tick=None))):
            with self.subTest(w=w, g=g):
                self.assertEqual(ktrace.a4([w], [g], self.ROW0, {})[0][:2], ("no_block", "FAIL"))
        self.assertEqual(ktrace.a4([], [], self.ROW0, {})[0][1], "FAIL")                 # no write of the control thread
        self.assertEqual(ktrace.a4([self.write(tid=2)], [log], self.ROW0, {})[0][1], "FAIL")   # only the log thread's
        self.assertEqual(ktrace.a4([self.write()], [log], self.ROW8, {"verdict": "PASS"}), [])   # does not apply

    def test_block_covers_break(self):
        k2 = {"verdict": "FAIL", "facts": {"first_break_tick": 510}}
        log = {"tick": 506, "bytes": 53, "outcome": "replied", "done_tick": 514}
        w = self.write(send_tick=506, recv_tick=506, reply_tick=514, exit_tick=514)
        self.assertEqual([c[:2] for c in ktrace.a4([w], [log], self.ROW8, k2)], [("block_covers_break", "PASS")])
        for w2, g2 in ((dict(w, recv_tick=511), log), (dict(w, reply_tick=510), log), (w, dict(log, tick=511)),
                       (w, dict(log, done_tick=510)), (dict(w, tid=2), log), (dict(w, reply_tick=None), log)):
            with self.subTest(w=w2, g=g2):
                self.assertEqual(ktrace.a4([w2], [g2], self.ROW8, k2)[0][:2], ("block_covers_break", "FAIL"))
        self.assertEqual(ktrace.a4([w], [log], self.ROW8, {"verdict": "PASS"}), [])     # does not apply


class TestFilterAndCli(unittest.TestCase):
    def test_the_filter_keeps_what_its_docstring_says(self):
        b = BASE["C7"]
        head = "\n".join(b["lines"][:b["lines"].index(ktrace.HEADER_END) + 1])
        body = ["t:0x10 CPU:00 CONTROL         :BUFFER             sequence = 1, num_events = 9", "",
                "t:0x11 CPU:00 THREAD          :THRUNNING          pid:7 tid:1 priority:10 policy:2",
                "t:0x12 CPU:00 KER_CALL        :MSG_SENDV/11      ", "                      coid:0x00000004",
                "t:0x13 CPU:00 THREAD          :THREADY            pid:7 tid:1 priority:10 policy:2",
                "t:0x14 CPU:01 THREAD          :THRUNNING          pid:100 tid:1 priority:40 policy:1",
                "t:0x15 CPU:01 KER_CALL        :TIMER_SETTIME/72  ", "itime->interval_nsec(nsec):0",
                "t:0x16 CPU:00 COMM            :SND_PULSE_EXE      scoid:0x00010001 pid:100",
                "t:0x17 CPU:00 COMM            :SND_PULSE_EXE      scoid:0x00010001 pid:8",
                "t:0x18 CPU:00 PROCESS         :PROCCREATE_NAME   ", "                      ppid:1",
                "                       pid:9", "                      name:bin/other",
                "t:0x19 CPU:01 THREAD          :THRECEIVE          pid:100 tid:1 priority:40 policy:1"]
        out, kept, total = ktrace.filter_lines(head + "\n" + "\n".join(body) + "\n", {100})
        self.assertEqual((kept, total), (7, 10))
        self.assertEqual(out, head + "\n" + "\n".join(body[i] for i in (0, 2, 6, 7, 8, 9, 11, 12, 13, 14, 15)) + "\n")

    def run_cli(self, *args):
        p = subprocess.run([sys.executable, "-I", SCRIPT] + list(args), capture_output=True, text=True, timeout=300)
        return p.returncode, p.stdout + p.stderr

    def test_check_cli_writes_the_two_files_and_exits_0_on_the_recorded_row(self):
        with tempfile.TemporaryDirectory() as d:
            rc, out = self.run_cli("check", RUN_DIR, "--row", "C7", "--text", os.path.join(TL, "C7.filtered.txt"),
                                   "--verdict", os.path.join(VER, "C7.json"), "--out", d)
            self.assertEqual(rc, 0, out)
            self.assertIn("crosscheck: AGREE\n", out)
            self.assertEqual(sorted(os.listdir(d)), ["C7.align.json", "C7.crosscheck.txt"])
            with open(os.path.join(d, "C7.crosscheck.txt"), encoding="utf-8") as f:
                self.assertEqual(f.read(), out)
            self.assertNotIn(REPO, out)

    def test_check_cli_exits_0_only_when_everything_holds(self):
        with tempfile.TemporaryDirectory() as d:
            text = os.path.join(TL, "C7.filtered.txt")
            rc, out = self.run_cli("check", RUN_DIR, "--row", "C7", "--text", text, "--verdict",
                                   os.path.join(VER, "C7.json"))
            self.assertEqual(rc, 0, out)
            self.assertIn("A4 PASS block_covers_break: ", out)
            entry, exit_ = refused_send("C7")
            lines = list(BASE["C7"]["lines"])
            lines[exit_["line"] - 1] = lines[exit_["line"] - 1].replace("ret_val:-1, errno:9", "status:0")
            bad = os.path.join(d, "C7.txt")
            with open(bad, "w", encoding="latin-1", newline="") as f:
                f.write("\n".join(lines))
            rc, out = self.run_cli("check", RUN_DIR, "--row", "C7", "--text", bad, "--verdict",
                                   os.path.join(VER, "C7.json"))
            self.assertEqual(rc, 1, out)
            self.assertIn("crosscheck: DISAGREE\n", out)
            self.assertIn("A2 FAIL: ", out)
            rc, out = self.run_cli("check", RUN_DIR, "--row", "C7", "--text", text, "--verdict",
                                   os.path.join(VER, "C6.json"))
            self.assertEqual(rc, 1, out)
            self.assertIn("trace: INCONCLUSIVE: the verdict file is for run %s row C6" % RUN, out)

    def test_filter_cli_refuses_a_text_the_decode_record_does_not_name(self):
        with tempfile.TemporaryDirectory() as d:
            rc, out = self.run_cli("filter", RUN_DIR, "--row", "C7", "--text", os.path.join(TL, "C7.filtered.txt"),
                                   "--decode", os.path.join(TL, "decode.txt"), "--out", os.path.join(d, "o"),
                                   "--record", os.path.join(d, "r"))
            self.assertEqual(rc, 2, out)
            self.assertIn("does not record this text", out)
            self.assertEqual(os.listdir(d), [])
            rc, out = self.run_cli("check", RUN_DIR, "--row", "../C7", "--text", "x", "--verdict", "y")
            self.assertEqual(rc, 2, out)

    def test_the_program_uses_no_simulator_and_no_checker_code(self):
        with open(SCRIPT, encoding="utf-8") as f:
            text = f.read()
        import re
        imports = sorted(set(re.findall(r"(?m)^(?:import|from) (\w+)", text)))
        self.assertEqual(imports, ["argparse", "bisect", "evidence", "hashlib", "json", "os", "re", "sys"])
        code = text.split('"""', 2)[2]
        for name in ("sim_core", "sim_model", "lab_judge", "a6_check", "check.py", "thresholds", "subprocess",
                     "socket", "urllib"):
            self.assertNotIn(name, code)


if __name__ == "__main__":
    unittest.main()
