"""T-05, ruling R78 (acceptance: items 2, 4, 5, 7 and every-tick equality of drawn values with the data), run by
`make hero-test` (Q78-4: not part of `make host-test`, which stays Python-only; this needs nodejs and FAILS without
it, it never skips).

The page host/hero_page.py writes from the committed evidence of capture trial 2 is driven without a browser by
tests/hero/hero_frames.js: every tick of the modes C7, C6 and both, forward and backward, the keys, the scrubber,
the speeds and the demo sequence. What the page's script computed and wrote is compared here with values worked out
again from the evidence files themselves (the run's serial.log, the checker's JSON reports, host/ktrace.py's
alignment files), not from the page's own data block.

- Item 2: no finding and no verdict word before its tick; the whole-run strips only at the last tick.
- Item 4: the four event flags and the wait bracket from their ticks on; the red wait bar ends where the displayed
  tick ends.
- Item 5: the demo schedule as a function of elapsed milliseconds; a hold never advances the tick; nothing but an
  elapsed animation-frame time moves the clock.
- Item 7: the "brake by here" marker is shown as passed exactly at the ticks at which the frozen checker's own K2
  function, run on the recorded row cut after that tick, says FAIL; and exactly at the ticks whose K2 margin, worked
  out here from docs/checker-rules.md, is negative.
- Every tick: the drawn front, speed, gap, person, contact, lane cut and clock equal the recorded values; a
  backward pass and a list of jumps leave the document exactly as the forward pass did.
How the page looks is not tested here: UNVERIFIED until it is seen in a browser.
"""

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
sys.path.insert(0, os.path.join(REPO, "checker"))
import evidence  # noqa: E402
import evidence_in  # noqa: E402
import hero_page  # noqa: E402
import rules  # noqa: E402

RUN = "lab-20261114T043339Z"
EV = os.path.join(REPO, "docs", "evidence", "T-05")
RUN_DIR = os.path.join(EV, "runs", RUN)
TL = os.path.join(EV, "timeline", RUN)
VER = os.path.join(EV, "verdicts", RUN)
HARNESS = os.path.join(HERE, "hero_frames.js")
ROWS = ("C7", "C6")
MODES = {"C7": ("C7",), "C6": ("C6",), "both": ("C7", "C6")}
LABEL = {"C7": "SLOW LOG · C7", "C6": "NORMAL LOG · C6"}
ROBOT_UM = 600000
TICK_NS = 10000000
OUT = {}        # what the harness printed
REC = {}        # per row: what the evidence files say


def metres(um):
    """Two decimals, rounded half up, in whole numbers (the page's stated rule)."""
    return "%d.%02d" % divmod((um + 5000) // 10000, 100)


def setUpModule():
    node = os.environ.get("HERO_NODE") or shutil.which("nodejs") or shutil.which("node")
    if not node:
        raise RuntimeError("nodejs not found: the page's script was not run (hero-test never skips)")
    tmp = tempfile.mkdtemp()
    try:
        page = os.path.join(tmp, "hero.html")
        with open(page, "w", encoding="utf-8", newline="") as f:
            f.write(hero_page.build_html(hero_page.load(RUN_DIR, list(ROWS), VER, TL, "checker-v1")))
        p = subprocess.run([node, HARNESS, page], capture_output=True, text=True, timeout=600)
        if p.returncode != 0 or not p.stdout:
            raise RuntimeError("the harness failed (exit %d): %s" % (p.returncode, p.stderr[-2000:]))
        OUT.update(json.loads(p.stdout))
    finally:
        shutil.rmtree(tmp)
    with open(os.path.join(RUN_DIR, "serial.log"), "rb") as f:
        log = evidence.parse(f.read().decode("latin-1"), test_owner=evidence.LAB_TEST)
    thresholds = evidence_in.load_thresholds()
    clog, man, _, _ = evidence_in.read_run(RUN_DIR)
    for row in ROWS:
        lines = log.sections["simd." + row]["lines"]
        assert lines and "mode=live" in lines[0], row
        tr = [l.split(" ") for l in lines if l.startswith("TRACE ")]
        assert len(tr) == 701 and [int(t[1]) for t in tr] == list(range(701)), row
        with open(os.path.join(VER, row + ".json"), encoding="utf-8") as f:
            verdict = {r["rule"]: r for r in json.load(f)["rules"]}
        with open(os.path.join(TL, row + ".align.json"), encoding="utf-8") as f:
            al = json.load(f)
        person = [int(t[1]) for t in tr if t[10] == "1"]
        contact = [int(l.split(" ")[1]) for l in lines if l.startswith("CONTACT ")]
        own = [w for w in al["writes"] if w["tid"] == 1 and w["recv_tick"] is not None]
        spans = [(w["send"][0] * 1000 + w["send"][1], w["exit"][0] * 1000 + w["exit"][1]) for w in own]
        lane = []
        for a0, a1, b0, b1, state in al["lanes"]["control"]:
            a, b = a0 * 1000 + a1, b0 * 1000 + b1
            c = 0 if state == "running" else 2 if state == "sleep" else \
                1 if state in ("reply", "send") and any(s <= a and b <= e for s, e in spans) else 3
            lane.append((a, b, c))
        REC[row] = {
            "x": [int(t[2]) for t in tr], "v": [int(t[3]) for t in tr],
            "rep": [(int(t[7]), int(t[9])) for t in tr],
            "appear": person[0] if person else None, "contact": contact[0] if contact else None,
            "person_um": 9000000, "verdict": verdict, "lane": lane, "cover": lane[0][0],
            "logs": [l for l in lines if l.startswith("LOG ")],
            "faults": [l for l in lines if l.startswith("FAULT ")],
            "sends": [(w["recv_tick"], w["reply_tick"]) for w in own],
            "blocks": [(s, e, w["recv_tick"], w["reply_tick"]) for w, (s, e) in zip(own, spans)
                       if w["reply_tick"] > w["recv_tick"]],
            "checker_row": evidence_in.read_row(clog, man, row, thresholds), "values": thresholds["values"],
        }
        assert "person_x_mm=9000 " in lines[0] and "tick_ns=%d " % TICK_NS in lines[0], row


def seen(mode, k):
    return OUT["modes"][mode]["seen"][k]


def frame(mode, k):
    return OUT["modes"][mode]["frames"][k]


def px(um):
    g = OUT["data_geom"]
    return (um - g["left_um"]) * OUT["geom"]["AW"] / (g["right_um"] - g["left_um"])


def window(k):
    g = OUT["geom"]
    t0 = g["WIN"] * (k // g["WIN"])
    return t0 * 1000, (t0 + g["WIN"]) * 1000, (g["TW"] - g["LW"]) / (g["WIN"] * 1000)


def xw(p, k):
    p0, _, zs = window(k)
    return OUT["geom"]["LW"] + (p - p0) * zs


def slower_tick(row):
    """The first tick after the lidar's first report at which the recorded speed is lower than the tick before."""
    r, v = REC[row], REC[row]["v"]
    first_report = next(k for k, (rng, valid) in enumerate(r["rep"]) if valid == 1 and rng < 10000)
    return next(k for k in range(first_report + 1, 701) if v[k] < v[k - 1] and (r["contact"] is None or k - 1 < r["contact"]))


def events(row):
    """(tick, finding text, flag or None) from the evidence files, in time order."""
    r, out = REC[row], []
    if r["appear"] is not None:
        out.append((r["appear"], 0, "A person steps into the aisle", None))
    for accept, reply in r["sends"]:
        if reply == accept:
            out.append((accept, 1, "The controller sends a log line; the reply comes in the same tick", "log request and reply"))
        else:
            n = reply - accept
            out.append((accept, 1, "The controller sends a log line and waits for the reply", "log request"))
            out.append((reply, 2, "The log reply arrives: waited %d ticks · %d ms of simulated time" % (
                n, n * TICK_NS // 1000000), "log reply"))
    k2, k1 = r["verdict"]["K2"], r["verdict"]["K1"]
    if k2["verdict"] == "FAIL":
        out.append((k2["facts"]["first_break_tick"], 3, "Checker rule K2 broken at tick %d: %s m short of the stopping "
                    "distance for %s m/s" % (k2["facts"]["first_break_tick"], metres(k2["facts"]["first_break_shortfall_um"]),
                                             metres(r["v"][k2["facts"]["first_break_tick"]])), "checker: K2 break"))
        out.append((k2["chain"]["braking_start_tick"], 4, "Braking starts", "braking starts"))
    else:
        out.append((slower_tick(row), 4, "Braking starts (from the recorded speed)", "braking starts (from the recorded speed)"))
    if k1["verdict"] == "FAIL":
        out.append((k1["facts"]["contact_tick"], 5, "Checker rule K1 broken: the robot reaches the person at %s m/s" %
                    metres(k1["facts"]["v_um_s"]), None))
    return [(t, text, flag) for t, _, text, flag in sorted(out)]


INTRO = {"C7": "Slow log: every log write is answered 8 ticks later.",
         "C6": "Normal log: every log write is answered in the same tick."}


class TestThePageRuns(unittest.TestCase):
    def test_the_script_loads_and_draws_every_tick_of_every_mode(self):
        self.assertEqual(OUT["scripts"], 2)
        self.assertEqual(OUT["error"], "")
        self.assertEqual(OUT["api"], {"frame": True, "tickAt": True, "setTick": True}, "the page has no frame() or tickAt()")
        self.assertEqual(OUT["start"], {"mode": "C7", "tick": 0})
        self.assertEqual(sorted(OUT["modes"]), ["C6", "C7", "both"])
        for mode, rec in OUT["modes"].items():
            self.assertEqual(rec["threw"], "", mode)
            self.assertEqual((len(rec["frames"]), len(rec["seen"])), (701, 701), mode)
            self.assertTrue(all(f is not None for f in rec["frames"]), mode)

    def test_the_geometry_is_the_stated_one(self):
        self.assertEqual(OUT["data_geom"], {"left_um": -(ROBOT_UM + 100000), "right_um": 9000000 + 600000})
        self.assertEqual(OUT["geom"]["WIN"], 40)
        self.assertEqual(OUT["fragment"], {"mode": "C6", "tick": 120})       # a start from #row=C6&tick=120
        self.assertEqual(OUT["clamped"], {"mode": "C7", "tick": 700})        # an unknown row, a tick past the end


class TestItem2FindingsInTimeOrder(unittest.TestCase):
    def first(self, mode, pattern):
        return next((k for k in range(701) if re.search(pattern, seen(mode, k)["text"])), None)

    def test_no_verdict_word_and_no_checker_finding_before_its_tick(self):
        k2 = REC["C7"]["verdict"]["K2"]["facts"]["first_break_tick"]
        k1 = REC["C7"]["verdict"]["K1"]["facts"]["contact_tick"]
        self.assertEqual((k2, k1), (510, 594))
        for mode in ("C7", "both"):
            with self.subTest(mode=mode):
                self.assertEqual(self.first(mode, r"\bFAIL\b"), 700)
                self.assertEqual(self.first(mode, r"\bK2\b"), k2)
                self.assertEqual(self.first(mode, r"\bK1\b"), k1)
                self.assertEqual(self.first(mode, r"\bcontact\b"), k1)
                self.assertEqual(self.first(mode, r"passed|broken|too late"), k2)
        self.assertEqual(self.first("both", r"\bPASS\b"), 700)
        self.assertIsNone(self.first("C7", r"\b(PASS|INCONCLUSIVE)\b"))
        self.assertEqual(self.first("C6", r"\bPASS\b"), 700)
        self.assertIsNone(self.first("C6", r"\b(FAIL|INCONCLUSIVE)\b|\bK[1-4]\b|broken|passed|too late|\bcontact\b"))

    def test_the_whole_run_strips_only_at_the_last_tick_with_the_checkers_numbers(self):
        c7 = "FAIL · reached the person at %s m/s" % metres(REC["C7"]["verdict"]["K1"]["facts"]["v_um_s"])
        c6 = "PASS · stopped %s m before the person" % metres(REC["C6"]["verdict"]["K2"]["facts"]["final_gap_um"])
        self.assertEqual((c7, c6), ("FAIL · reached the person at 0.40 m/s", "PASS · stopped 0.12 m before the person"))
        self.assertEqual(REC["C6"]["v"][700], 0)                 # "stopped": the recorded speed at the last tick
        self.assertEqual([r["verdict"] for r in REC["C7"]["verdict"].values()].count("FAIL"), 2)
        want = {"C7": [c7], "C6": [c6], "both": [c7, c6]}
        for mode in MODES:
            for k in range(700):
                s = seen(mode, k)
                self.assertEqual((s["strips"], s["final_on"], s["closing"], s["whole_run_label"]), ([], "fade", "", False), (mode, k))
                self.assertTrue(all(f["result"] is None for f in frame(mode, k)["rows"]), (mode, k))
            s = seen(mode, 700)
            self.assertEqual(s["strips"], want[mode], mode)
            self.assertEqual(s["final_on"], "fade on", mode)
            self.assertEqual(s["closing"], "Results apply to these recorded runs and checked rules.", mode)
            self.assertTrue(s["whole_run_label"], mode)
            self.assertEqual([f["result"] for f in frame(mode, 700)["rows"]], want[mode], mode)

    def test_the_finding_line_is_the_latest_recorded_event(self):
        self.assertEqual([(t, flag) for t, _, flag in events("C7")],
                         [(4, "log request"), (12, "log reply"), (300, None), (506, "log request"),
                          (510, "checker: K2 break"), (514, "log reply"), (515, "braking starts"), (594, None)])
        self.assertEqual([(t, flag) for t, _, flag in events("C6")],
                         [(5, "log request and reply"), (300, None), (499, "log request and reply"),
                          (500, "braking starts (from the recorded speed)")])
        for row in ROWS:
            ev = events(row)
            for k in range(701):
                done = [text for t, text, _ in ev if t <= k]
                want = done[-1] if done else INTRO[row]
                self.assertEqual(seen(row, k)["finding"], "" if k == 700 else "%s %s" % (LABEL[row], want), (row, k))
                self.assertEqual(seen("both", k)["rows"][row]["lev"], want, (row, k))
        self.assertEqual(seen("C7", 510)["finding"], "SLOW LOG · C7 Checker rule K2 broken at tick 510: 0.01 m short of "
                                                    "the stopping distance for 2.00 m/s")
        self.assertEqual(seen("C7", 594)["finding"], "SLOW LOG · C7 Checker rule K1 broken: the robot reaches the person "
                                                    "at 0.40 m/s")

    def test_the_comparison_clauses_appear_at_their_ticks_and_say_only_what_was_confirmed(self):
        same = "Same controller, same scenario; only the log device's delay differs: SLOW LOG · C7 8 ticks, NORMAL LOG · C6 0 ticks."
        c6 = "NORMAL LOG · C6: log line sent 1.11 m from the person; braking starts 1 tick after the log write (tick 500, " \
             "from the recorded speed)"
        c7 = "SLOW LOG · C7: log line sent 1.11 m from the person; braking starts 9 ticks after the log write (tick 515)"
        # the numbers, from the evidence: the last log write of the control thread before the braking tick
        for row, slow, n in (("C6", slower_tick("C6"), 1), ("C7", REC["C7"]["verdict"]["K2"]["chain"]["braking_start_tick"], 9)):
            accept = [a for a, _ in REC[row]["sends"] if a <= slow][-1]
            self.assertEqual(slow - accept, n)
            self.assertEqual(metres(9000000 - REC[row]["x"][accept]), "1.11")
        for k in range(701):
            want = [same] + ([c7] if k >= 515 else []) + ([c6] if k >= 500 else [])
            self.assertEqual(frame("both", k)["compare"], want, k)
            self.assertEqual(seen("both", k)["finding"], "" if k == 700 else " ".join(want), k)   # 700: the strips
            self.assertNotIn("15 ticks", seen("both", k)["text"])
            self.assertEqual(frame("C7", k)["compare"], [])


class TestItem4EventMarkers(unittest.TestCase):
    def test_each_flag_from_its_tick_on_and_not_one_tick_earlier(self):
        for mode, rows in MODES.items():
            for k in range(701):
                p0, pe, _ = window(k)
                want = [[row, t, flag] for row in rows for t, _, flag in events(row)
                        if flag and t <= k and p0 <= t * 1000 < pe]
                self.assertEqual(seen(mode, k)["flags"], want, (mode, k))
        for tick, flag in ((506, "log request"), (510, "checker: K2 break"), (514, "log reply"), (515, "braking starts")):
            self.assertIn(["C7", tick, flag], seen("C7", tick)["flags"])
            self.assertNotIn(["C7", tick, flag], seen("C7", tick - 1)["flags"])

    def test_the_red_wait_bar_ends_where_the_displayed_tick_ends(self):
        self.assertEqual([(a, b) for _, _, a, b in REC["C7"]["blocks"]], [(4, 12), (506, 514)])
        self.assertEqual(REC["C7"]["logs"][5], "LOG 506 53 replied 514")
        self.assertEqual(REC["C6"]["blocks"], [])
        for mode, rows in MODES.items():
            for k in range(701):
                p0, pe, zs = window(k)
                cut = (k + 1) * 1000
                want = [(row, s, min(e, cut)) for row in rows for s, e, _, _ in REC[row]["blocks"]
                        if s < cut and min(min(e, cut), pe) > max(s, p0)]
                got = seen(mode, k)["waits"]
                self.assertEqual([(w[0], w[1], w[2]) for w in got], want, (mode, k))
                for (row, s, e), w in zip(want, got):
                    self.assertAlmostEqual(w[3], xw(max(s, p0), k), delta=0.06, msg=(mode, k))
                    self.assertAlmostEqual(w[4], max((min(e, pe) - max(s, p0)) * zs, 2), delta=0.06, msg=(mode, k))
                self.assertEqual([f["waits"] for f in frame(mode, k)["rows"]],
                                 [[{"from": s, "to": min(e, cut), "done": k >= reply,
                                    "label": "%d ticks · %d ms of simulated time" % (reply - accept, (reply - accept) * 10)}
                                   for s, e, accept, reply in REC[row]["blocks"] if s < cut] for row in rows], (mode, k))
        widths = [seen("C7", k)["waits"][0][4] for k in range(506, 520)]
        self.assertTrue(all(a < b for a, b in zip(widths[:8], widths[1:9])), widths)      # grows from 506 to 514
        self.assertEqual(len(set(widths[8:])), 1, widths)                                 # then stays
        self.assertEqual(seen("C7", 506)["waits"][0][:3], ["C7", 506218, 507000])
        self.assertEqual(seen("C7", 514)["waits"][0][2], 514008)

    def test_nothing_of_the_wait_is_drawn_before_its_tick(self):
        for mode in ("C7", "both"):
            for k in range(480, 506):
                self.assertFalse(seen(mode, k)["trace_has_wait_words"], (mode, k))
                self.assertEqual(seen(mode, k)["waits"], [], (mode, k))
            self.assertTrue(seen(mode, 506)["trace_has_wait_words"], mode)

    def test_the_wait_bracket_from_the_reply_tick(self):
        label = "8 ticks · 80 ms of simulated time"
        for mode in ("C7", "both"):
            for k in range(701):
                p0, pe, _ = window(k)
                want = [["C7", label] for s, e, _, reply in REC["C7"]["blocks"]
                        if s < (k + 1) * 1000 and min(e, pe) > max(s, p0) and k >= reply]
                self.assertEqual(seen(mode, k)["brackets"], want, (mode, k))
        self.assertEqual(seen("C7", 513)["brackets"], [])
        self.assertEqual(seen("C7", 514)["brackets"], [["C7", label]])

    def test_the_scrubber_marks(self):
        self.assertEqual(REC["C7"]["faults"], ["FAULT 0 F5 log_latency_ticks=8", "FAULT 300 F1 person_x_mm=9000"])
        self.assertEqual(REC["C6"]["faults"], ["FAULT 300 F1 person_x_mm=9000"])
        want = {"C7": [[0, "slow log on"], [300, "person steps in"]], "C6": [[300, "person steps in"]],
                "both": [[0, "slow log on (C7)"], [300, "person steps in"]]}
        for mode, rows in MODES.items():
            for k in range(701):
                self.assertEqual(seen(mode, k)["faults"], want[mode], (mode, k))     # the scenario's inputs: always
                marks = sorted({t for row in rows for t, _, _ in events(row) if t <= k})
                self.assertEqual(seen(mode, k)["marks"], marks, (mode, k))           # findings: as they are reached


def expected_tick(ms):
    """R78 item 5 for C7, written out: 1x to 500, 0.05x to 520 with 2 s on 510, 1x to the end."""
    if ms < 5000:
        return int(ms // 10)
    if ms < 7000:
        return 500 + int((ms - 5000) // 200)
    if ms < 9000:
        return 510
    if ms < 11000:
        return 510 + int((ms - 9000) // 200)
    if ms < 12800:
        return 520 + int((ms - 11000) // 10)
    return 700


def expected_pace(ms):
    return "1x (recorded speed)" if ms < 5000 else "0.05x" if ms < 7000 else "hold" if ms < 9000 else \
        "0.05x" if ms < 11000 else "1x (recorded speed)" if ms < 12800 else ""


class TestItem5DemoSequence(unittest.TestCase):
    def test_the_schedule(self):
        one, slow = {"ms": 10, "label": "1x (recorded speed)"}, {"ms": 200, "label": "0.05x"}
        self.assertEqual(OUT["demo"]["steps"], [dict(one, **{"from": 0, "to": 500}), dict(slow, **{"from": 500, "to": 510}),
                                                {"hold": 510, "ms": 2000, "label": "hold"},
                                                dict(slow, **{"from": 510, "to": 520}), dict(one, **{"from": 520, "to": 700})])
        self.assertEqual(OUT["demo"]["total"], 12800)

    def test_the_tick_at_every_millisecond(self):
        ticks, paces = OUT["demo"]["ticks"], OUT["demo"]["paces"]
        self.assertEqual((len(ticks), len(paces)), (13301, 13301))
        # the first differences, not two lists of 13 301 entries (their diff is unreadable)
        self.assertEqual([(ms, got, expected_tick(ms)) for ms, got in enumerate(ticks) if got != expected_tick(ms)][:5], [])
        self.assertEqual([(ms, got, expected_pace(ms)) for ms, got in enumerate(paces) if got != expected_pace(ms)][:5], [])
        self.assertTrue(all(a <= b for a, b in zip(ticks, ticks[1:])))               # the clock never goes back
        self.assertTrue(all(b - a in (0, 1) for a, b in zip(ticks, ticks[1:])))      # and never skips in the table
        self.assertEqual(set(ticks[7000:9000]), {510})                               # the hold never advances the tick
        self.assertEqual(ticks.count(510), 2200)
        self.assertEqual({ticks.count(k) for k in list(range(500, 510)) + list(range(511, 520))}, {200})
        self.assertEqual({ticks.count(k) for k in list(range(0, 500)) + list(range(520, 700))}, {10})
        self.assertEqual(OUT["demo"]["half"], [499, 500, 0])                         # between milliseconds; before the start

    def test_the_d_key_through_an_uneven_animation_frame_clock(self):
        rec = OUT["demo_key"]
        self.assertEqual(rec["threw"], "")
        frames = rec["frames"]
        self.assertGreater(len(frames), 200)
        self.assertEqual(frames[0][1:3], [0, "C7"])                                  # from tick 0 of C7, whatever was shown
        for ms, tick, mode, pace, playing, ctick in frames:
            self.assertEqual(tick, expected_tick(ms), ms)
            self.assertEqual((mode, ctick), ("C7", "tick %d" % tick), ms)
            self.assertEqual(pace, "demo · " + expected_pace(ms) if playing else "paused", ms)
        held = [f for f in frames if 7000 <= f[0] < 9000]
        self.assertGreater(len(held), 20)
        self.assertEqual({f[1] for f in held}, {510})
        self.assertTrue(all(a[1] <= b[1] for a, b in zip(frames, frames[1:])))
        self.assertEqual(rec["end"], {"tick": 700, "play": 0, "mode": "C7", "pending": 0})

    def test_the_evidence_key_never_moves_the_clock(self):
        rec = OUT["evidence_key"]
        self.assertEqual(rec["before"], [expected_tick(399 * 16), 1])
        self.assertEqual(rec["after"], rec["before"])
        self.assertEqual(rec["ev"], ["fade on", "fade"])
        self.assertEqual(rec["frames"], [[6400, expected_tick(6400)]])
        for mode in MODES:
            self.assertEqual({seen(mode, k)["ev"] for k in range(701)}, {"fade"})   # hidden unless asked for

    def test_play_pause_speeds_scrubber_and_keys(self):
        rec = OUT["controls"]
        self.assertEqual(rec["threw"], "")
        self.assertEqual(rec["speed_labels"], ["1x (recorded speed)", "0.25x", "0.05x"])
        self.assertEqual(rec["mode_labels"], ["SLOW LOG · C7", "NORMAL LOG · C6", "BOTH"])
        one = "1x (recorded speed)"
        self.assertEqual(rec["play"], [[ms, 100 + ms // 10, one] for ms in (0, 25, 50, 75, 100, 125)])
        self.assertEqual(rec["paused"], [112, 0, "paused", 1])
        self.assertEqual(rec["after_pause"], 112)                    # a frame that arrives after the pause moves nothing
        self.assertEqual(rec["slow"], [[ms, 112 + ms // 200, "0.05x"] for ms in (0, 150, 300, 450, 600, 750)])
        self.assertEqual(rec["switched"], 115)
        self.assertEqual(rec["quarter"], [[ms, 115 + ms // 40, "0.25x"] for ms in (0, 100, 200, 300, 400)])
        self.assertEqual(rec["scrub"], [333, 0, "#row=C7&tick=333"])
        self.assertEqual(rec["arrows"], 334)
        self.assertEqual((rec["key6"], rec["keyb"], rec["key7"], rec["keyf"], rec["click_both"]), ("C6", "both", "C7", 510, "both"))
        self.assertEqual(rec["replay"], [0, 1])


def k2_margins(row):
    """K2's margin per judged tick, written from docs/checker-rules.md ("K2 Stops within the envelope"), as exact
    fractions of a um: gap - (v x T_reaction + v^2 / (2 x a) + margin). Not the checker's code."""
    r, values = REC[row], REC[row]["values"]
    a_um = 2000 * 1000                                          # brake_mm_s2 of both fixtures, in um/s^2
    assert REC[row]["checker_row"]["sc"]["brake_mm_s2"] == 2000
    first = next(k for k, (rng, valid) in enumerate(r["rep"]) if valid == 1 and rng < 10000)
    out = {}
    for k in range(first, 701):
        if r["person_um"] >= r["x"][k] - ROBOT_UM:
            v = max(r["v"][k], 0)
            reaction_s = Fraction(values["k2_reaction_ticks"] * TICK_NS, 10 ** 9)
            out[k] = Fraction(r["person_um"] - r["x"][k]) - (v * reaction_s + Fraction(v * v, 2 * a_um) + values["k2_margin_um"])
    return first, out


class TestItem7BrakeByHereMarker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cut = {}       # row -> the checker's own K2 result on the recorded row cut after each tick
        for row in ROWS:
            full = REC[row]["checker_row"]
            cls.cut[row] = [rules.k2(dict(full, trace=full["trace"][:k + 1]), REC[row]["values"]) for k in range(701)]

    def test_passed_exactly_when_the_checkers_k2_function_says_fail(self):
        broken = {row: [k for k in range(701) if self.cut[row][k]["verdict"] == "FAIL"] for row in ROWS}
        self.assertEqual(broken["C7"], list(range(510, 701)))
        self.assertEqual(broken["C6"], [])
        self.assertEqual(self.cut["C7"][509]["verdict"], "PASS")
        self.assertEqual(self.cut["C7"][700]["facts"], REC["C7"]["verdict"]["K2"]["facts"])     # the whole run: the report
        self.assertEqual(self.cut["C6"][700]["facts"], REC["C6"]["verdict"]["K2"]["facts"])
        for mode, rows in MODES.items():
            for row in rows:
                shown = [k for k in range(701) if (seen(mode, k)["rows"][row]["marker"] or [0, 0])[1] == 1]
                self.assertEqual(shown, broken[row], (mode, row))
                self.assertEqual([k for k in range(701) if (frame(mode, k)["rows"][rows.index(row)]["marker"] or {}).get("passed")],
                                 broken[row], (mode, row))

    def test_passed_exactly_when_the_k2_margin_is_negative(self):
        for row in ROWS:
            first, margin = k2_margins(row)
            # the margin written here is the checker's: on every cut of the row it reproduces rules.k2's facts
            for k in range(701):
                res = self.cut[row][k]
                upto = {t: m for t, m in margin.items() if t <= k}
                if k < first:
                    self.assertIsNone(res["verdict"], (row, k))
                    continue
                low_tick = min(upto, key=lambda t: (upto[t], t))
                if res["verdict"] == "PASS":
                    self.assertGreaterEqual(min(upto.values()), 0, (row, k))
                    self.assertEqual((res["facts"]["smallest_slack_tick"], res["facts"]["smallest_slack_um"]),
                                     (low_tick, math.floor(upto[low_tick])), (row, k))
                else:
                    self.assertEqual(res["verdict"], "FAIL", (row, k))
                    self.assertEqual(res["facts"]["first_break_tick"], min(t for t, m in upto.items() if m < 0), (row, k))
                    self.assertEqual((res["facts"]["largest_shortfall_tick"], res["facts"]["largest_shortfall_um"]),
                                     (low_tick, -math.floor(upto[low_tick])), (row, k))
            negative = [k for k in range(701) if k in margin and margin[k] < 0]
            self.assertEqual(negative, list(range(510, 701)) if row == "C7" else [], row)
            for mode in (row, "both"):
                shown = [k for k in range(701) if (seen(mode, k)["rows"][row]["marker"] or [0, 0])[1] == 1]
                self.assertEqual(shown, negative, (mode, row))

    def test_where_and_when_the_marker_is_drawn(self):
        k2 = REC["C7"]["verdict"]["K2"]["facts"]
        at = 9000000 - (k2["first_break_gap_um"] + k2["first_break_shortfall_um"])
        c6 = REC["C6"]["verdict"]["K2"]["facts"]
        self.assertEqual((at, REC["C6"]["x"][c6["smallest_slack_tick"]] + c6["smallest_slack_um"]), (7960000, 7960000))
        self.assertEqual((k2["first_report_tick"], c6["first_report_tick"]), (302, 302))
        speed = REC["C7"]["v"][k2["first_break_tick"]]
        self.assertEqual((speed, REC["C6"]["v"][c6["smallest_slack_tick"]]), (2000000, 2000000))
        for mode, rows in MODES.items():
            for row in rows:
                passed_from = 510 if row == "C7" else 701
                for k in range(701):
                    m = seen(mode, k)["rows"][row]["marker"]
                    drawn = k >= 302 and (REC[row]["v"][k] == speed or k >= passed_from)
                    self.assertEqual(m is not None, drawn, (mode, row, k))
                    if m is not None:
                        self.assertAlmostEqual(m[0], px(at), delta=0.06)
                        self.assertEqual(m[2], "Brake by here at 2.0 m/s" + (" · passed" if k >= passed_from else ""), (mode, row, k))
        drawn_c6 = [k for k in range(701) if seen("C6", k)["rows"]["C6"]["marker"] is not None]
        self.assertEqual(drawn_c6, list(range(302, 500)))        # it leaves when the recorded speed drops (Q78-2)
        self.assertGreater(REC["C6"]["x"][503], at)              # ... before C6's front goes beyond that point
        self.assertLess(REC["C6"]["x"][499], at)

    def test_c6_is_never_told_it_passed_anything(self):
        for mode in ("C6", "both"):
            for k in range(701):
                text = seen(mode, k)["text"]
                self.assertNotIn("past the", text, (mode, k))
                if mode == "C6":
                    self.assertNotIn("passed", text, k)


class TestEveryTickEqualsTheData(unittest.TestCase):
    def test_the_frame_holds_the_recorded_values(self):
        for mode, rows in MODES.items():
            for k in range(701):
                f = frame(mode, k)
                self.assertEqual((f["tick"], f["mode"], f["final"]), (k, mode, k == 700))
                self.assertEqual((f["clock_tick"], f["clock_sec"]), ("tick %d" % k, "%s s" % metres(k * TICK_NS // 1000)))
                self.assertEqual(f["win"], [40 * (k // 40), 40 * (k // 40) + 40])
                for row, q in zip(rows, f["rows"]):
                    r = REC[row]
                    person = r["appear"] is not None and k >= r["appear"]
                    contact = r["contact"] is not None and k >= r["contact"]
                    self.assertEqual((q["row"], q["tick"], q["x_um"], q["v_um_s"], q["person"], q["contact"], q["cut"]),
                                     (row, k, r["x"][k], r["v"][k], person, contact, (k + 1) * 1000), (mode, k))
                    self.assertEqual(q["gap_um"], r["person_um"] - r["x"][k] if person and not contact else None, (mode, k))

    def test_what_is_drawn_is_the_recorded_values(self):
        scale = OUT["geom"]["AW"] / (OUT["data_geom"]["right_um"] - OUT["data_geom"]["left_um"])
        for mode, rows in MODES.items():
            for k in range(701):
                s = seen(mode, k)
                self.assertEqual((s["ctick"], s["csec"], s["scrub"], s["hash"], s["pace"], s["play"]),
                                 ("tick %d" % k, "%d.%02d s" % divmod(k, 100), str(k), "#row=%s&tick=%d" % (mode, k), "paused", "Play"))
                _, pe, _ = window(k)
                self.assertAlmostEqual(s["playhead"], min(xw(min((k + 1) * 1000, pe), k), OUT["geom"]["TW"] - 1), delta=0.06)
                self.assertEqual(sorted(s["rows"]), sorted(rows))
                for row in rows:
                    r, d = REC[row], s["rows"][row]
                    x, v = r["x"][k], r["v"][k]
                    person = r["appear"] is not None and k >= r["appear"]
                    contact = r["contact"] is not None and k >= r["contact"]
                    self.assertAlmostEqual(d["front"], px(x), delta=0.06, msg=(mode, row, k))
                    self.assertAlmostEqual(d["x"], px(x - ROBOT_UM), delta=0.06, msg=(mode, row, k))
                    self.assertAlmostEqual(d["width"], ROBOT_UM * scale, delta=0.11, msg=(mode, row, k))
                    self.assertEqual(d["speed"], metres(abs(v)) + " m/s", (mode, row, k))
                    if person:
                        self.assertAlmostEqual(d["person"], px(r["person_um"]), delta=0.06)
                    else:
                        self.assertIsNone(d["person"], (mode, row, k))
                    if contact:
                        self.assertAlmostEqual(d["contact"], px(r["person_um"]), delta=0.06)
                        self.assertEqual((d["gap_text"], d["gap_class"], d["gap"]), ("contact", "key red", None), (mode, row, k))
                    else:
                        self.assertIsNone(d["contact"], (mode, row, k))
                        gap = r["person_um"] - x
                        self.assertEqual((d["gap_text"], d["gap_class"]), (metres(gap) + " m" if person else "", "key"), (mode, row, k))
                        if person:
                            self.assertAlmostEqual(d["gap"][0], px(x), delta=0.06)
                            self.assertAlmostEqual(d["gap"][1], px(r["person_um"]), delta=0.06)
                            self.assertEqual(d["gap"][2], metres(gap) + " m", (mode, row, k))
                        else:
                            self.assertIsNone(d["gap"], (mode, row, k))
        self.assertEqual((REC["C7"]["appear"], REC["C7"]["contact"], REC["C6"]["appear"], REC["C6"]["contact"]), (300, 594, 300, None))
        self.assertEqual(seen("C7", 510)["rows"]["C7"]["gap_text"], "1.03 m")
        self.assertEqual(seen("C6", 700)["rows"]["C6"]["gap_text"], "0.12 m")

    def test_the_lane_is_cut_at_the_end_of_the_displayed_tick(self):
        checked = 0
        for mode, rows in MODES.items():
            for k in range(701):
                if not (k % 20 == 0 or 495 <= k <= 520 or k < 14):
                    continue
                p0, pe, zs = window(k)
                end = min((k + 1) * 1000, pe)
                for row in rows:
                    want = [(c, a, min(b, end)) for a, b, c in REC[row]["lane"] if b > p0 and a < end and c in (0, 1)]
                    got = seen(mode, k)["rows"][row]["lane"]
                    self.assertEqual([(g[0], g[1], g[2]) for g in got], want, (mode, row, k))
                    for (c, a, e), g in zip(want, got):
                        self.assertAlmostEqual(g[3], xw(max(a, p0), k), delta=0.06)
                        self.assertAlmostEqual(g[4], max((e - max(a, p0)) * zs, 2), delta=0.06)
                        self.assertLessEqual(e, (k + 1) * 1000)
                    checked += len(want)
        self.assertGreater(checked, 5000)
        # the class "waiting for log reply" is what the kernel trace says of the thread's own log writes, nothing else
        self.assertEqual([(a // 1000, b // 1000) for a, b, c in REC["C7"]["lane"] if c == 1], [(4, 12), (506, 514)])
        self.assertEqual([(a // 1000, b // 1000) for a, b, c in REC["C6"]["lane"] if c == 1], [(5, 5), (499, 499)])

    def test_no_trace_coverage_before_the_threads_first_event(self):
        self.assertEqual((REC["C7"]["cover"], REC["C6"]["cover"]), (1515, 1497))
        for row in ROWS:
            for k in range(701):
                want = [[row, "c", min((k + 1) * 1000, REC[row]["cover"])]] if k < 40 else []
                self.assertEqual(seen(row, k)["nocover"], want, (row, k))

    def test_scrubbing_backward_and_jumping_give_the_same_frames(self):
        for mode in MODES:
            rec = OUT["backward"][mode]
            self.assertEqual((rec["threw"], rec["compared"], rec["different"]), ("", 701, []), mode)
        self.assertEqual((OUT["jumps"]["threw"], OUT["jumps"]["compared"], OUT["jumps"]["different"]), ("", 12, []))


if __name__ == "__main__":
    unittest.main()
