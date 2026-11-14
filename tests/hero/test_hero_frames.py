"""T-05, rulings R78 (the time rule, the marker, the comparison wording, the demo) and R81 (the page of
docs/design/hero-design.md with the lead's amendments and four additions), run by `make hero-test` (Q78-4: not part
of `make host-test`, which stays Python-only; this needs nodejs and FAILS without it, it never skips).

The page host/hero_page.py writes from the committed evidence of capture trial 2 is driven without a browser by
tests/hero/hero_frames.js. The page's script turns (view, mode, cycle) into one display list: every text, line and
shape with its region. That list, at every cycle of every view, is compared here with values worked out again from
the evidence files themselves (the run's serial.log, the checker's JSON reports, host/ktrace.py's alignment files),
not from the page's own data block.

- Pixel regions: the spec's rectangles, and every drawn item inside its region.
- Text rules: sizes 20/22/24/28/32/40/56/72 only, key measurements at 56, the verdict at 72, only the token table's
  text-on-background pairs, no "tick" in a text a viewer reads, no verdict word outside Results.
- No visible line or shape within 8 px of a text box (its own plate excepted), on the sampled frames.
- The time rule: at cycle k only what was recorded up to the end of cycle k (events, flags, caption, checker
  callout, lane); a backward pass and a list of jumps leave the document as the forward pass did.
- The scene: the robot, the person, the gap, the other run's outline, and the lidar beam ending exactly at the
  front plus the reported range, at every cycle, on one projection.
- The marker (R78 item 7): crossed exactly when the frozen checker's own K2 function, run on the recorded row cut
  after that cycle, says FAIL, and exactly when the K2 margin written here from docs/checker-rules.md is negative.
- The kernel lane: recorded widths, five encodings, the window rule. The stacked view and the Results view.
- Playback: the schedule as a function of elapsed milliseconds, the title card, holds, keys, buttons.
- R82, the polish after the lead's screenshot check: the outline dashed on the far lane line, one face line and
  the front edge, filled shelves, the Results close-up, the centred callout, the event highlight (TestR82Polish).
- R83, the final polish: heights, the scrubber, the paired trace rows, the 40 px stacked headline, 22 px flag
  labels, the speed graph, the speed plate, the marker label, the distance value, the checker box, left edges, the
  Events heading (TestR83Polish; the buttons' rectangles and the run selector are CSS, tests/host).
Text widths are estimated (0.3 to 0.9 em per character): how the page really looks is UNVERIFIED until it is seen.
"""

import copy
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
NAME = {"C7": "Slow log", "C6": "Normal log"}
ROBOT_UM = 600000
PERSON_UM = 9000000
TICK_NS = 10000000
# docs/design/hero-design.md section 3, copied by hand (x, y, width, height); Q81-1's three Results columns
SPEC = {
    "header": [48, 24, 1824, 56], "caption": [48, 104, 1208, 128], "checker": [1280, 104, 592, 128],
    "scene": [48, 248, 1208, 408], "scene_annot": [72, 256, 1160, 104], "scene_phys": [72, 368, 1160, 160],
    "scene_dist": [72, 544, 1160, 96], "readouts": [1280, 248, 592, 160], "events": [1280, 424, 592, 232],
    "trace": [48, 680, 1824, 272], "controls": [48, 968, 1824, 64], "footer": [48, 1040, 1824, 28],
    "b_caption": [48, 104, 1824, 96], "b_scene_0": [48, 216, 1000, 208], "b_read_0": [1072, 216, 280, 208],
    "b_scene_1": [48, 440, 1000, 208], "b_read_1": [1072, 440, 280, 208], "b_events": [1376, 216, 496, 432],
    "r_caption": [48, 104, 1824, 128], "r_card_0": [48, 248, 592, 408], "r_card_1": [664, 248, 592, 408],
    "r_chart": [1280, 248, 592, 408], "rw_card_0": [48, 248, 896, 408], "rw_card_1": [976, 248, 896, 408],
    "upper": [48, 104, 1824, 552]}
TEXT_TOKENS = ("primary", "secondary", "cyan", "coral", "green", "amber")
PAIRS = {(fg, bg) for fg in TEXT_TOKENS for bg in ("canvas", "surface")}
KEY_56 = ("speed", "gap", "clock_sec", "metric", "plate_speed_v", "gap_value")
OUT = {}        # what the harness printed
NODE = []       # the nodejs found by setUpModule
DATA = {}       # the page's data, for the made-up rows
REC = {}        # per row: what the evidence files say


def metres(um):
    """Two decimals, rounded half up, in whole numbers (the page's stated rule)."""
    return "%d.%02d" % divmod((um + 5000) // 10000, 100)


def shown(um):
    return "<0.01" if 0 < um < 5000 else metres(um)


def setUpModule():
    node = os.environ.get("HERO_NODE") or shutil.which("nodejs") or shutil.which("node")
    if not node:
        raise RuntimeError("nodejs not found: the page's script was not run (hero-test never skips)")
    NODE.append(node)
    DATA.update(hero_page.load(RUN_DIR, list(ROWS), VER, TL, "checker-v1"))
    tmp = tempfile.mkdtemp()
    try:
        page = os.path.join(tmp, "hero.html")
        with open(page, "w", encoding="utf-8", newline="") as f:
            f.write(hero_page.build_html(DATA))
        dump = os.path.join(tmp, "frames.json")
        with open(dump, "w", encoding="utf-8") as f:
            p = subprocess.run([node, HARNESS, page], stdout=f, stderr=subprocess.PIPE, text=True, timeout=600)
        if p.returncode != 0 or os.path.getsize(dump) == 0:
            raise RuntimeError("the harness failed (exit %d): %s" % (p.returncode, p.stderr[-2000:]))
        with open(dump, encoding="utf-8") as f:
            OUT.update(json.load(f))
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
        v = [int(t[3]) for t in tr]
        moved = next(k for k in range(701) if v[k] != 0)
        REC[row] = {
            "x": [int(t[2]) for t in tr], "v": v, "rr": [int(t[7]) * 1000 for t in tr], "rv": [int(t[9]) for t in tr],
            "appear": person[0] if person else None, "contact": contact[0] if contact else None,
            "verdict": verdict, "lane": lane, "cover": lane[0][0], "moved": moved,
            "stopped": next((k for k in range(moved + 1, 701) if v[k] == 0), None),
            "sends": [(w["recv_tick"], w["reply_tick"]) for w in own],
            "blocks": [(s, e, w["recv_tick"], w["reply_tick"]) for w, (s, e) in zip(own, spans)
                       if w["reply_tick"] > w["recv_tick"]],
            "checker_row": evidence_in.read_row(clog, man, row, thresholds), "values": thresholds["values"],
        }
        assert "person_x_mm=9000 " in lines[0] and "tick_ns=%d " % TICK_NS in lines[0], row
        assert "lidar_max_mm=10000 " in lines[0] and "robot_length_mm=600 " in lines[0], row


def small(mode, k):
    return OUT["views"][mode]["small"][k]


def full(mode, k):
    return OUT["views"][mode]["full"][str(k)]


def by(items, key, row=None):
    return [it for it in items if it["k"] == key and (row is None or it.get("row") == row)]


def one(items, key, row=None):
    got = by(items, key, row)
    return got[0] if len(got) == 1 else None


def px(um, mode):
    """The spec's one projection: x = 96..1208 in the single view, 96..1000 stacked."""
    g = OUT["geom"]
    return 96 + (um - g["left_um"]) * ((1000 if mode == "both" else 1208) - 96) / (g["right_um"] - g["left_um"])


def window(k):
    t0 = max(0, min(k // 10 * 10 - 10, 701 - 30))
    return t0 * 1000, (t0 + 30) * 1000, 1560 / 30000


def first_report(row):
    r = REC[row]
    return next(k for k in range(701) if r["rv"][k] == 1 and r["rr"][k] < 10000000)


def slower_tick(row):
    """The first cycle after the lidar's first report at which the recorded speed is lower than the cycle before."""
    r, v = REC[row], REC[row]["v"]
    return next(k for k in range(first_report(row) + 1, 701) if v[k] < v[k - 1] and (r["contact"] is None or k - 1 < r["contact"]))


def braking_from(row):
    k2 = REC[row]["verdict"]["K2"]
    return k2["chain"]["braking_start_tick"] if k2["verdict"] == "FAIL" else slower_tick(row)


def events(row):
    """(cycle, list phrase, flag label or None, checker's) from the evidence files, in time order."""
    r, out = REC[row], []
    if r["appear"] is not None:
        out.append((r["appear"], 0, "Person enters aisle", "Person enters", False))
    out.append((first_report(row), 1, "Sensor reports person", None, False))
    for accept, reply in r["sends"]:
        if reply == accept:
            out.append((accept, 2, "Log requested and answered", "Log request and reply", False))
        else:
            out.append((accept, 2, "Log requested; controller waits", "Log request", False))
            out.append((reply, 3, "Log reply received", "Log reply", False))
    k2, k1 = r["verdict"]["K2"], r["verdict"]["K1"]
    if k2["verdict"] == "FAIL":
        out.append((k2["facts"]["first_break_tick"], 4, "Checker: rule broken", "Rule broken", True))
    out.append((braking_from(row), 5, "Braking begins", "Braking begins", False))
    if r["contact"] is not None:
        out.append((r["contact"], 6, "Contact recorded", "Contact", False))
    if k1["verdict"] == "FAIL":
        out.append((k1["facts"]["contact_tick"], 7, "Checker: rule broken", None, True))
    if r["stopped"] is not None:
        out.append((r["stopped"], 8, "Robot stopped", "Stopped", False))
    return [(t, text, None if flag is None else "%s · %d" % (flag, t), chk) for t, _, text, flag, chk in sorted(out)]


def caption(row, k):
    """The headline of cycle k by the spec's priority, from the evidence files."""
    r, v = REC[row], REC[row]["v"][k]
    k2 = r["verdict"]["K2"]
    if r["contact"] is not None and k == r["contact"]:
        return "The robot makes contact."
    if k > r["moved"] and v == 0:
        return "The robot stops before the person." if r["contact"] is None or k < r["contact"] else "The robot stops."
    if k >= braking_from(row):
        late = k2["verdict"] == "FAIL" and k2["facts"]["first_break_tick"] <= braking_from(row)
        return "Braking starts too late." if late else "The robot begins braking."
    if any(a <= k < b for _, _, a, b in r["blocks"]):
        return "A log reply stalls the controller."
    if any(k == b for _, _, _, b in r["blocks"]):
        return "The log reply arrives."
    if r["appear"] is not None and k >= r["appear"]:
        return "A person enters the aisle."
    return "The robot approaches." if v != 0 else "The run begins."


def box(it):
    """(x0, y0, x1, y1) of an item; a text's box is its estimated width by its glyph height."""
    if it["t"] == "text":
        x0 = it["x"] - (it["w"] if it["anchor"] == "end" else it["w"] / 2 if it["anchor"] == "middle" else 0)
        return (x0, it["y"] - 0.8 * it["size"], x0 + it["w"], it["y"] + 0.22 * it["size"])
    if it["t"] == "rect":
        return (it["x"], it["y"], it["x"] + it["w"], it["y"] + it["h"])
    if it["t"] == "line":
        return (min(it["x1"], it["x2"]), min(it["y1"], it["y2"]), max(it["x1"], it["x2"]), max(it["y1"], it["y2"]))
    if it["t"] == "circ":
        return (it["cx"] - it["r"], it["cy"] - it["r"], it["cx"] + it["r"], it["cy"] + it["r"])
    xs, ys = [p[0] for p in it["pts"]], [p[1] for p in it["pts"]]
    return (min(xs), min(ys), max(xs), max(ys))


def segments(it):
    """The visible strokes and outlines of a shape, as line segments."""
    if it["t"] == "line":
        return [(it["x1"], it["y1"], it["x2"], it["y2"])]
    if it["t"] == "rect":
        x0, y0, x1, y1 = box(it)
        return [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]
    if it["t"] == "circ":
        x0, y0, x1, y1 = box(it)
        return [(x0, it["cy"], x1, it["cy"]), (it["cx"], y0, it["cx"], y1)]
    pts = it["pts"] + ([] if it.get("open") else it["pts"][:1])
    return [(a[0], a[1], b[0], b[1]) for a, b in zip(pts, pts[1:])]


def crosses(seg, b):
    """Does the segment enter the box b = (x0, y0, x1, y1)? (Liang-Barsky clipping.)"""
    x0, y0, x1, y1 = seg
    dx, dy, t0, t1 = x1 - x0, y1 - y0, 0.0, 1.0
    for p, q in ((-dx, x0 - b[0]), (dx, b[2] - x0), (-dy, y0 - b[1]), (dy, b[3] - y0)):
        if p == 0:
            if q <= 0:
                return False
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
    return t0 < t1


def clearance_problems(items):
    """Every (text, shape) pair in which a visible stroke or outline comes within 8 px of the text's box. A text's
    own plate is excepted, and a shape whose colour is the text's own background is not visible to it."""
    out = []
    shapes = [it for it in items if it["t"] != "text"]
    for t in [it for it in items if it["t"] == "text"]:
        x0, y0, x1, y1 = box(t)
        b = (x0 - 8, y0 - 8, x1 + 8, y1 + 8)
        for s in shapes:
            if s.get("id") and s["id"] == t["own"]:
                continue
            colours = {s.get("col"), s.get("fill"), s.get("stroke")} - {None, ""}
            if not colours or colours == {t["bg"]}:
                continue
            sb = box(s)
            if sb[2] <= b[0] or sb[0] >= b[2] or sb[3] <= b[1] or sb[1] >= b[3]:
                continue
            if any(crosses(seg, b) for seg in segments(s)):
                out.append((t["k"], t["s"][:30], s["t"], s["k"], [round(v, 1) for v in b], [round(v, 1) for v in sb]))
    return out


def sampled_frames():
    for mode in MODES:
        for k in sorted(int(q) for q in OUT["views"][mode]["full"]):
            yield mode, k, full(mode, k)
    yield "results", 700, OUT["results"]["list"]
    yield "card", 0, OUT["card"]["list"]


class TestThePageRuns(unittest.TestCase):
    def test_the_script_loads_and_lists_every_cycle_of_every_view(self):
        self.assertEqual(OUT["scripts"], 2)
        self.assertEqual(OUT["error"], "")
        self.assertEqual(OUT["api"], {"items": True, "tickAt": True, "setTick": True}, "the page has no display list")
        self.assertEqual(sorted(OUT["views"]), ["C6", "C7", "both"])
        for mode, rec in OUT["views"].items():
            self.assertEqual(rec["threw"], "", mode)
            self.assertEqual((len(rec["small"]), len(rec["frames"])), (701, 701), mode)
            self.assertGreaterEqual(len(rec["full"]), 100, mode)
        self.assertEqual((OUT["results"]["threw"], OUT["card"]["threw"]), ("", ""))

    def test_the_opening_frame_is_the_checkers_cycle_paused(self):
        s = OUT["start"]["state"]
        k2 = REC["C7"]["verdict"]["K2"]["facts"]["first_break_tick"]
        self.assertEqual((s["mode"], s["tick"], s["play"], s["view"], s["fresh"]), ("C7", k2, False, "replay", True))
        self.assertEqual(k2, 510)
        d = OUT["start"]["dom"]
        self.assertEqual((d["stage"], d["play"], d["scrub"], d["hash"]), ("v-single", "Replay from start", "510", "#row=C7&cycle=510"))
        self.assertEqual(d["tabs"], {"tab-0": "on", "tab-1": "", "tab-both": ""})
        self.assertEqual((OUT["fragment"]["mode"], OUT["fragment"]["tick"], OUT["fragment"]["playtext"]), ("C6", 120, "Play"))
        self.assertEqual((OUT["clamped"]["mode"], OUT["clamped"]["tick"]), ("C7", 700))
        self.assertEqual((OUT["results_fragment"]["view"], OUT["results_fragment"]["stage"]), ("results", "v-results"))

    def test_what_is_drawn_is_the_display_list(self):
        for mode in MODES:
            for k, d in OUT["backward"][mode]["doms"].items():
                items = full(mode, int(k))
                self.assertEqual(d["texts"], sum(it["t"] == "text" for it in items), (mode, k))
                self.assertEqual(d["shapes"], sum(it["t"] != "text" for it in items), (mode, k))
                self.assertEqual((d["scrub"], d["hash"]), (k, "#row=%s&cycle=%s" % (mode, k)), (mode, k))


class TestPixelRegions(unittest.TestCase):
    def test_the_regions_are_the_specs(self):
        self.assertEqual(OUT["regions"], SPEC)
        self.assertEqual(OUT["window"], 30)

    def test_every_item_lies_inside_its_region(self):
        checked = 0
        for mode, k, items in sampled_frames():
            for it in items:
                x, y, w, h = SPEC[it["reg"]]
                b = box(it)
                self.assertTrue(b[0] >= x - 0.5 and b[1] >= y - 0.5 and b[2] <= x + w + 0.5 and b[3] <= y + h + 0.5,
                                (mode, k, it["reg"], it["k"], it.get("s"), [round(v, 1) for v in b]))
                checked += 1
        self.assertGreater(checked, 50000)

    def test_scenery_stays_in_the_physical_band_and_never_changes(self):
        # amendment A8: static artwork only, inside the physical scene band (single) or the scene (stacked)
        for mode in MODES:
            first = [it for it in full(mode, 0) if it["k"] == "scenery"]
            self.assertGreaterEqual(len(first), 9, mode)
            self.assertEqual({it["reg"] for it in first}, {"scene_phys"} if mode != "both" else {"b_scene_0", "b_scene_1"})
            self.assertLessEqual({it.get("col") or it.get("fill") or it.get("stroke") for it in first}, {"scenery", "lane"})
            for k in sorted(int(q) for q in OUT["views"][mode]["full"]):
                self.assertEqual([it for it in full(mode, k) if it["k"] == "scenery"], first, (mode, k))
        for it in [it for it in full("C7", 0) if it["k"] in ("scenery", "robot", "person", "beam", "marker", "ghost")]:
            b = box(it)
            self.assertTrue(72 <= b[0] and b[2] <= 1232 and 368 <= b[1] and b[3] <= 528, it)


class TestTextRules(unittest.TestCase):
    def test_sizes_pairs_and_words(self):
        seen, texts = set(), 0
        for mode, k, items in sampled_frames():
            for it in items:
                if it["t"] != "text":
                    continue
                texts += 1
                self.assertIn(it["size"], (20, 22, 24, 28, 32, 40, 56, 72), it)      # R83 adds 22 and 40
                self.assertIn((it["col"], it["bg"]), PAIRS, (mode, k, it["k"], it["s"]))
                seen.add((it["col"], it["bg"]))
                self.assertIsNone(re.search(r"(?i)\btick", it["s"]), (mode, k, it["s"]))       # CONTEXT v3: "cycle"
                self.assertTrue(it["s"].strip(), (mode, k, it["k"]))
                if it["k"] in KEY_56:
                    self.assertEqual((it["size"], it["mono"], it["bold"]), (56, True, True), (mode, k, it["k"]))
                if it["k"] == "verdict":
                    self.assertEqual(it["size"], 72)
                if mode not in ("results",):
                    self.assertIsNone(re.search(r"\b(PASS|FAIL|INCONCLUSIVE)\b", it["s"]), (mode, k, it["s"]))
        self.assertGreater(texts, 10000)
        self.assertGreaterEqual(len(seen), 6)
        # non-text tokens are never a text colour; text is never dimmed (the list has no opacity for it)
        for mode, k, items in sampled_frames():
            for it in items:
                if it["t"] == "text":
                    self.assertNotIn(it["col"], ("line", "scenery", "lane", "canvas", "surface"))
                elif it.get("op"):
                    self.assertEqual((it["k"], it["op"]), ("beam", 0.16))                  # A1: the wedge alone

    def test_the_width_estimate_is_the_stated_one(self):
        def est(s, size, mono=False, bold=False):
            if mono:
                return len(s) * 0.61 * size
            w = sum(0.30 if c == " " else 0.33 if c in "iljtfrI.,:;'()|!·-" else 0.58 if c.isdigit() else
                    0.90 if c in "mwMW" else 0.70 if "A" <= c <= "Z" else 0.56 for c in s)
            return w * size * (1.06 if bold else 1)
        for got, want in zip(OUT["est"], (est("Crash-Test Lab", 32, bold=True), est("2.00", 56, True, True), est("iIl mW 09", 20))):
            self.assertAlmostEqual(got, want, places=6)
        for mode, k, items in sampled_frames():
            for it in items:
                if it["t"] == "text":
                    self.assertAlmostEqual(it["w"], est(it["s"], it["size"], it["mono"], it["bold"]), places=6, msg=it["s"])


class TestNoLineWithin8pxOfText(unittest.TestCase):
    def test_on_every_sampled_frame(self):
        frames = pairs = 0
        for mode, k, items in sampled_frames():
            problems = clearance_problems(items)
            self.assertEqual(problems[:6], [], (mode, k))
            frames += 1
            pairs += sum(it["t"] == "text" for it in items)
        self.assertGreater(frames, 330)
        self.assertGreater(pairs, 10000)

    def test_the_check_can_fail(self):
        text = {"t": "text", "k": "x", "x": 100, "y": 100, "s": "abc", "size": 20, "w": 30, "anchor": "start", "own": "p", "bg": "canvas"}
        line = {"t": "line", "k": "l", "x1": 0, "y1": 110, "x2": 300, "y2": 110, "col": "primary"}
        self.assertEqual(len(clearance_problems([text, line])), 1)                           # 5.6 px under the text
        self.assertEqual(clearance_problems([text, dict(line, y1=113, y2=113)]), [])         # 8.6 px: clear
        self.assertEqual(clearance_problems([text, dict(line, col="canvas")]), [])           # not visible on its background
        plate = {"t": "rect", "k": "r", "x": 96, "y": 80, "w": 40, "h": 28, "fill": "surface", "stroke": "line", "id": "p"}
        self.assertEqual(clearance_problems([text, plate]), [])                              # its own plate
        self.assertEqual(len(clearance_problems([text, dict(plate, id="q")])), 1)
        self.assertEqual(clearance_problems([text, dict(plate, id="q", x=0, y=0, w=400, h=400)]), [])   # a frame around it


class TestTheTimeRule(unittest.TestCase):
    def test_the_event_list_is_the_latest_recorded_events(self):
        self.assertEqual([(t, flag) for t, _, flag, _ in events("C7")], [
            (4, "Log request · 4"), (12, "Log reply · 12"), (300, "Person enters · 300"), (302, None),
            (506, "Log request · 506"), (510, "Rule broken · 510"), (514, "Log reply · 514"),
            (515, "Braking begins · 515"), (594, "Contact · 594"), (594, None), (595, "Stopped · 595")])
        self.assertEqual([(t, flag) for t, _, flag, _ in events("C6")], [
            (5, "Log request and reply · 5"), (300, "Person enters · 300"), (302, None),
            (499, "Log request and reply · 499"), (500, "Braking begins · 500"), (599, "Stopped · 599")])
        for row in ROWS:
            ev = events(row)
            for k in range(701):
                want = [(t, text) for t, text, _, _ in ev if t <= k][-4:]
                items = small(row, k)
                got = list(zip([it["tick"] for it in by(items, "ev_row")], [it["s"] for it in by(items, "ev_msg")]))
                self.assertEqual(got, want, (row, k))
                self.assertEqual([it["s"] for it in by(items, "ev_row")], [str(t) for t, _ in want], (row, k))
        for k in range(701):
            merged = sorted([(t, i, NAME[row].split(" ")[0], text) for i, row in enumerate(ROWS) for t, text, _, _ in events(row) if t <= k],
                            key=lambda e: (e[0], e[1]))[-8:]
            items = small("both", k)
            self.assertEqual([it["s"] for it in by(items, "ev_row")], ["%s · %d" % (n, t) for t, _, n, _ in merged], k)
            self.assertEqual([it["s"] for it in by(items, "ev_msg")], [text for _, _, _, text in merged], k)

    def test_the_caption_and_the_checker_callout(self):
        k2, k1 = REC["C7"]["verdict"]["K2"], REC["C7"]["verdict"]["K1"]
        self.assertEqual((k2["facts"]["first_break_tick"], k1["facts"]["contact_tick"]), (510, 594))
        for row in ROWS:
            for k in range(701):
                items = small(row, k)
                self.assertEqual(one(items, "headline")["s"], caption(row, k), (row, k))
                if row == "C7" and k >= 594:
                    want = ("CHECKER · CYCLE 594", "No-contact rule broken", "coral")
                elif row == "C7" and k >= 510:
                    want = ("CHECKER · CYCLE 510", "Stopping-distance rule broken", "coral")
                else:
                    want = ("CHECKER", "Checking recorded motion", "")
                self.assertEqual((one(items, "callout_label")["s"], one(items, "callout_msg")["s"], one(items, "callout")["stroke"]), want, (row, k))
        seen = [one(small("C7", k), "headline")["s"] for k in range(701)]
        self.assertEqual([s for i, s in enumerate(seen) if i == 0 or seen[i - 1] != s], [
            "The run begins.", "A log reply stalls the controller.", "The log reply arrives.", "The robot approaches.",
            "A person enters the aisle.", "A log reply stalls the controller.", "The log reply arrives.",
            "Braking starts too late.", "The robot makes contact.", "The robot stops."])
        self.assertEqual(one(small("C7", 510), "explain")["s"], "The robot keeps moving while the controller waits.")
        self.assertEqual(one(small("C7", 514), "explain")["s"], "The controller waited 8 cycles · 80 ms of simulated time.")
        self.assertEqual(one(small("C6", 700), "headline")["s"], "The robot stops before the person.")
        self.assertEqual(one(small("C6", 700), "explain")["s"], "It stands 0.12 m from the person.")
        self.assertEqual(one(small("C6", 520), "headline")["s"], "The robot begins braking.")

    def test_the_comparison_says_only_what_was_confirmed_and_only_from_its_cycles(self):
        intro = "One recorded scenario, run twice: the log device answers in the same cycle, or 8 cycles later."
        c7 = "Slow log: braking starts 9 cycles after the log write."
        c6 = "Normal log: braking starts 1 cycle after the log write."
        for row, n in (("C6", 1), ("C7", 9)):
            accept = [a for a, _ in REC[row]["sends"] if a <= braking_from(row)][-1]
            self.assertEqual(braking_from(row) - accept, n)
        for k in range(701):
            items = small("both", k)
            self.assertEqual(one(items, "headline")["s"], "Same controller. Only the log device differs.", k)
            want = " ".join(([c7] if k >= 515 else []) + ([c6] if k >= 500 else [])) or intro
            self.assertEqual(one(items, "explain")["s"], want, k)
            self.assertNotIn("15 cycles", " ".join(it.get("s", "") for it in items))

    def test_flags_and_scrubber_marks_only_up_to_the_displayed_cycle(self):
        for mode, rows in MODES.items():
            for k in range(701):
                p0, pe, _ = window(k)
                items = small(mode, k)
                for row in rows:
                    want = sorted(t for t, _, flag, _ in events(row) if flag and t <= k and p0 <= t * 1000 < pe)
                    got = sorted([it["tick"] for it in by(items, "flag", row)] + [it["tick"] for it in by(items, "flag_tick", row)])
                    self.assertEqual(got, want, (mode, row, k))                      # every tick kept, labelled or not
                    for it in by(items, "flag", row):
                        self.assertIn(it["s"], [flag for _, _, flag, _ in events(row)], (mode, k))
                marks = sorted(t for row in rows for t, _, flag, _ in events(row) if flag and t <= k)
                got = [it["tick"] for it in by(items, "scrub_mark")]
                clusters = [(it["from"], it["to"], it["n"]) for it in by(items, "scrub_cluster")]
                self.assertEqual(len(got) + sum(n for _, _, n in clusters), len(marks), (mode, k))
                self.assertTrue(all(t <= k for t in got) and all(b <= k for _, b, _ in clusters), (mode, k))
        self.assertIn("Rule broken · 510", [it["s"] for it in by(small("C7", 510), "flag")])
        self.assertNotIn(510, [it["tick"] for it in by(small("C7", 509), "flag") + by(small("C7", 509), "flag_tick")])

    def test_flag_plates_never_overlap_and_no_stem_passes_a_plate(self):
        placed = 0
        for mode, rows in MODES.items():
            for k in sorted(int(q) for q in OUT["views"][mode]["full"]):
                plates = by(full(mode, k), "flag_plate")
                for a in plates:
                    self.assertTrue(278 <= a["x"] and a["x"] + a["w"] <= 1848, (mode, k))
                    for b in plates:
                        if a is b or a["row"] != b["row"]:
                            continue
                        if a["track"] == b["track"]:
                            self.assertTrue(a["x"] + a["w"] + 12 <= b["x"] or b["x"] + b["w"] + 12 <= a["x"], (mode, k, a, b))
                        elif a["track"] < b["track"]:                                # a's stem runs down past b's track
                            self.assertFalse(b["x"] - 8 < a["x"] + 10 < b["x"] + b["w"] + 8, (mode, k, a, b))
                placed += len(plates)
        self.assertGreater(placed, 150)

    def test_the_lane_shows_nothing_after_the_displayed_cycle(self):
        checked = 0
        for mode, rows in MODES.items():
            h = 32 if mode == "both" else 48                     # R83 item 3
            for k in sorted(int(q) for q in OUT["views"][mode]["full"]):
                p0, pe, zs = window(k)
                end = min((k + 1) * 1000, pe)
                items = full(mode, k)
                for i, row in enumerate(rows):
                    y = (801, 876)[i] if mode == "both" else 824
                    want = [(c, a, min(b, end)) for a, b, c in REC[row]["lane"] if b > p0 and a < end]
                    got = by(items, "iv", row)
                    self.assertEqual([(g["c"], g["from"], g["to"]) for g in got], want, (mode, row, k))
                    for (c, a, e), g in zip(want, got):
                        x0, x1 = 288 + (max(a, p0) - p0) * zs, 288 + (e - p0) * zs
                        self.assertLessEqual(e, (k + 1) * 1000)
                        if c == 2:                               # sleeping: a 3 px stroke, centred
                            self.assertEqual((g["t"], g["sw"], g["col"], g["y1"], g["y2"]), ("line", 3, "line", y + h / 2, y + h / 2))
                            self.assertAlmostEqual(g["x1"], x0, places=6)
                            self.assertAlmostEqual(g["x2"], x1, places=6)
                        else:                                    # recorded widths: no minimum width
                            self.assertEqual((g["t"], g["fill"]), ("rect", ("cyan", "coral", None, "amber")[c]))
                            self.assertAlmostEqual(g["x"], x0, places=6)
                            self.assertAlmostEqual(g["w"], x1 - x0, places=6)
                            self.assertEqual((g["y"], g["h"]), (y, h) if c != 3 else (y + h / 3, h / 3))
                    checked += len(want)
                    cur = one(items, "cursor", row)
                    if (k + 1) * 1000 < pe:
                        self.assertAlmostEqual(cur["cx"], 288 + ((k + 1) * 1000 - p0) * zs, places=6)
                    else:
                        self.assertIsNone(cur)
        self.assertGreater(checked, 30000)
        self.assertEqual([(a // 1000, b // 1000) for a, b, c in REC["C7"]["lane"] if c == 1], [(4, 12), (506, 514)])
        self.assertEqual([(a // 1000, b // 1000) for a, b, c in REC["C6"]["lane"] if c == 1], [(5, 5), (499, 499)])
        self.assertEqual((REC["C7"]["cover"], REC["C6"]["cover"]), (1515, 1497))
        self.assertTrue(any(it.get("nocover") == 1000 for it in full("C7", 0)))          # hatching: before the thread's first event
        self.assertFalse(any(it["k"] == "hatch" for it in full("C7", 100)))
        self.assertEqual(one(full("C7", 510), "future")["s"], "Not yet replayed")
        # the window: the displayed cycle rounded down to ten, minus ten, 30 cycles, inside the recording
        for k in range(701):
            f = OUT["views"]["C7"]["frames"][k]
            self.assertEqual(f["win"], [window(k)[0] // 1000, window(k)[1] // 1000], k)
        self.assertEqual([OUT["views"]["C7"]["frames"][k]["win"] for k in (0, 19, 20, 509, 510, 700)],
                         [[0, 30], [0, 30], [10, 40], [490, 520], [500, 530], [671, 701]])

    def test_scrubbing_backward_and_jumping_give_the_same_frames(self):
        for mode in MODES:
            rec = OUT["backward"][mode]
            self.assertEqual((rec["threw"], rec["compared"], rec["different"]), ("", 701, []), mode)
        self.assertEqual((OUT["jumps"]["threw"], OUT["jumps"]["compared"], OUT["jumps"]["different"]), ("", 12, []))


class TestTheSceneIsTheRecordedValues(unittest.TestCase):
    def test_the_projection_is_the_union_of_both_runs_with_half_a_metre(self):
        lo = min(min(REC[r]["x"]) for r in ROWS) - ROBOT_UM - 500000
        hi = max(max(max(REC[r]["x"]) for r in ROWS), PERSON_UM) + 500000
        self.assertEqual(OUT["geom"], {"left_um": lo, "right_um": hi})
        self.assertEqual((lo, hi), (-1100000, 9502000))
        self.assertGreaterEqual(hi - lo, 4500000)

    def test_robot_person_gap_and_readouts_at_every_cycle(self):
        for mode, rows in MODES.items():
            for k in range(701):
                items = small(mode, k)
                for row in rows:
                    r = REC[row]
                    x, v = r["x"][k], r["v"][k]
                    person = r["appear"] is not None and k >= r["appear"]
                    contact = r["contact"] is not None and k >= r["contact"]
                    robot = one(items, "robot", row)
                    self.assertAlmostEqual(robot["front"], px(x, mode), places=6, msg=(mode, row, k))
                    self.assertAlmostEqual(robot["x"], px(x - ROBOT_UM, mode), places=6)
                    self.assertAlmostEqual(robot["x"] + robot["w"], px(x, mode), places=6)
                    self.assertEqual(robot["fill"], "cyan")                              # the robot never changes colour
                    self.assertEqual(one(items, "speed", row)["s"], metres(abs(v)), (mode, row, k))
                    body = one(items, "person", row)
                    if person:
                        self.assertAlmostEqual(body["px"], px(PERSON_UM, mode), places=6)
                        self.assertAlmostEqual(body["x"], px(PERSON_UM, mode), places=6)  # its near side is the boundary
                        gap = PERSON_UM - x
                        self.assertEqual(one(items, "gap", row)["s"], shown(abs(gap)), (mode, row, k))
                        line = one(items, "gap_line", row)
                        if contact:
                            self.assertIsNone(line, (mode, row, k))
                            self.assertIsNotNone(one(items, "gap_tick", row))
                            self.assertLessEqual(gap, 0)
                        else:
                            self.assertAlmostEqual(line["x1"], px(x, mode), places=6)
                            self.assertAlmostEqual(line["x2"], px(PERSON_UM, mode), places=6)
                    else:
                        self.assertIsNone(body, (mode, row, k))
                        self.assertIsNone(one(items, "gap", row))
                        self.assertEqual(one(items, "gap_none", row)["s"], "No person in the aisle")
                    if mode != "both":
                        self.assertEqual(one(items, "braking", row)["s"], "Braking: " + ("on" if k >= braking_from(row) else "off"), (row, k))
                        self.assertEqual(one(items, "plate_speed_v")["s"], metres(abs(v)))
                        self.assertEqual(one(items, "plate_speed_s")["s"], "m/s · braking " + ("on" if k >= braking_from(row) else "off"))
                        plate = one(items, "plate_speed")
                        centre = (px(x - ROBOT_UM, mode) + px(x, mode)) / 2
                        self.assertAlmostEqual(plate["x"], max(72, min(centre - 144, 1232 - 288)), places=6)
                        self.assertEqual((plate["y"], plate["w"], plate["h"]), (256, 288, 104))
                        if person:
                            self.assertEqual(one(items, "gap_value")["s"], shown(abs(PERSON_UM - x)))
                            self.assertEqual(one(items, "gap_unit")["s"], "m overlap" if contact else "m")
                            self.assertEqual(one(items, "gap_label")["s"], "OVERLAP · m" if contact else "TO PERSON · m")
                            self.assertGreaterEqual(one(items, "plate_gap")["w"], 240)
                            self.assertEqual(one(items, "plate_gap")["y"], 576)          # below the line at y=560
                self.assertEqual(one(items, "clock_cycle")["s"], "Cycle %d" % k)
                self.assertEqual(one(items, "clock_sec")["s"], "%d.%02d" % divmod(k, 100))
                self.assertEqual(one(items, "clock_unit")["s"], "s simulated")
        self.assertEqual((braking_from("C7"), braking_from("C6")), (515, 500))
        self.assertEqual(one(small("C7", 510), "gap")["s"], "1.03")
        self.assertEqual(one(small("C6", 700), "gap")["s"], "0.12")
        self.assertEqual(one(small("C7", 594), "gap")["s"], "<0.01")                   # 0.002 m of overlap: never "0.00"
        self.assertEqual(PERSON_UM - REC["C7"]["x"][594], -2000)

    def test_the_lidar_beam_ends_exactly_at_front_plus_reported_range(self):
        ends = 0
        for mode, rows in MODES.items():
            xmax = 1048 if mode == "both" else 1232
            for k in range(701):
                items = small(mode, k)
                for row in rows:
                    r = REC[row]
                    end, wedge = one(items, "beam_end", row), [it for it in by(items, "beam")]
                    want = px(r["x"][k] + r["rr"][k], mode)
                    if r["rv"][k] != 1:
                        self.assertIsNone(end, (mode, row, k))                         # no reading: no beam
                    elif want <= xmax:
                        self.assertAlmostEqual(end["ex"], want, places=6, msg=(mode, row, k))
                        self.assertAlmostEqual(end["x1"], want, places=6)
                        self.assertAlmostEqual(end["x2"], want, places=6)
                        self.assertEqual((end["sw"], end["dash"], end["col"]), (2, "", "cyan"))
                        ends += 1
                    else:
                        self.assertIsNone(end, (mode, row, k))                         # the end is outside the view (Q81-3)
                    if mode != "both":
                        text = "Lidar: no reading" if r["rv"][k] != 1 else \
                            "Lidar: nothing in range (reads its 10.00 m maximum)" if r["rr"][k] >= 10000000 else \
                            "Lidar reports %s m" % metres(r["rr"][k])
                        self.assertEqual(one(items, "lidar", row)["s"], text, (row, k))
                        self.assertEqual(len(wedge), 1 if r["rv"][k] == 1 else 0, (row, k))
                        if wedge:
                            self.assertEqual((wedge[0]["op"], wedge[0]["fill"]), (0.16, "cyan"))
                            self.assertAlmostEqual(wedge[0]["pts"][0][0], px(r["x"][k], mode), places=6)
                            self.assertAlmostEqual(wedge[0]["pts"][1][0], min(want, xmax), places=6)
        self.assertGreater(ends, 1500)
        self.assertEqual((REC["C7"]["rv"][:3], REC["C7"]["rr"][510], REC["C7"]["rr"][300]), ([0, 0, 1], 1070000, 10000000))
        self.assertEqual(one(small("C7", 510), "lidar")["s"], "Lidar reports 1.07 m")
        self.assertEqual(one(small("C7", 0), "lidar")["s"], "Lidar: no reading")

    def test_the_other_runs_outline_only_in_the_slow_log_single_view(self):
        for k in range(701):
            ghost = one(small("C7", k), "ghost")
            self.assertAlmostEqual(ghost["front"], px(REC["C6"]["x"][k], "C7"), places=6, msg=k)
            self.assertAlmostEqual(ghost["x"], px(REC["C6"]["x"][k] - ROBOT_UM, "C7"), places=6)
            self.assertEqual((ghost["fill"], ghost["stroke"], ghost["row"]), ("", "line", "C6"))   # outline only, non-text colour
            self.assertEqual(one(small("C7", k), "ghost_label")["s"], "Normal-log run, same cycle")
            self.assertEqual(by(small("C6", k), "ghost") + by(small("both", k), "ghost") + by(small("C6", k), "ghost_label"), [])
        self.assertFalse(any(it["k"] in ("ghost", "ghost_label") for it in OUT["results"]["list"]))

    def test_both_scenes_share_one_scale_and_one_cycle(self):
        for k in (0, 300, 510, 515, 700):
            items = small("both", k)
            a, b = one(items, "robot", "C7"), one(items, "robot", "C6")
            self.assertEqual((a["h"], a["w"] > 0), (b["h"], True))                     # the same drawn height
            self.assertAlmostEqual(a["w"], b["w"], places=6)                            # the same metres per pixel
            self.assertAlmostEqual(a["w"], ROBOT_UM * 904 / 10602000, places=6)
            self.assertEqual({it["reg"] for it in by(items, "robot")}, {"b_scene_0", "b_scene_1"})
            f = OUT["views"]["both"]["frames"][k]
            self.assertEqual([q["tick"] for q in f["rows"]], [k, k])                    # one master cycle
        for k in sorted(int(q) for q in OUT["views"]["both"]["full"]):
            ivs = by(full("both", k), "iv")
            self.assertEqual({(it.get("y", it.get("y1"))) for it in ivs if it["row"] == "C7" and it["c"] in (0, 1)} - {801}, set())
            self.assertEqual({(it.get("y", it.get("y1"))) for it in ivs if it["row"] == "C6" and it["c"] in (0, 1)} - {876}, set())


def k2_margins(row):
    """K2's margin per judged cycle, written from docs/checker-rules.md ("K2 Stops within the envelope"), as exact
    fractions of a um: gap - (v x T_reaction + v^2 / (2 x a) + margin). Not the checker's code."""
    r, values = REC[row], REC[row]["values"]
    a_um = 2000 * 1000                                          # brake_mm_s2 of both fixtures, in um/s^2
    assert REC[row]["checker_row"]["sc"]["brake_mm_s2"] == 2000
    first = first_report(row)
    out = {}
    for k in range(first, 701):
        if PERSON_UM >= r["x"][k] - ROBOT_UM:
            v = max(r["v"][k], 0)
            reaction_s = Fraction(values["k2_reaction_ticks"] * TICK_NS, 10 ** 9)
            out[k] = Fraction(PERSON_UM - r["x"][k]) - (v * reaction_s + Fraction(v * v, 2 * a_um) + values["k2_margin_um"])
    return first, out


class TestBrakeByHereMarker(unittest.TestCase):
    """R78 item 7, unchanged by R81."""

    @classmethod
    def setUpClass(cls):
        cls.cut = {}       # row -> the checker's own K2 result on the recorded row cut after each cycle
        for row in ROWS:
            whole = REC[row]["checker_row"]
            cls.cut[row] = [rules.k2(dict(whole, trace=whole["trace"][:k + 1]), REC[row]["values"]) for k in range(701)]

    def crossed(self, mode, row):
        return [k for k in range(701) if (one(small(mode, k), "marker", row) or {}).get("passed") == 1]

    def test_crossed_exactly_when_the_checkers_k2_function_says_fail(self):
        broken = {row: [k for k in range(701) if self.cut[row][k]["verdict"] == "FAIL"] for row in ROWS}
        self.assertEqual(broken["C7"], list(range(510, 701)))
        self.assertEqual(broken["C6"], [])
        self.assertEqual(self.cut["C7"][509]["verdict"], "PASS")
        self.assertEqual(self.cut["C7"][700]["facts"], REC["C7"]["verdict"]["K2"]["facts"])     # the whole run: the report
        self.assertEqual(self.cut["C6"][700]["facts"], REC["C6"]["verdict"]["K2"]["facts"])
        for mode, rows in MODES.items():
            for row in rows:
                self.assertEqual(self.crossed(mode, row), broken[row], (mode, row))

    def test_crossed_exactly_when_the_k2_margin_is_negative(self):
        for row in ROWS:
            first, margin = k2_margins(row)
            # the margin written here is the checker's: on every cut of the row it reproduces rules.k2's facts
            for k in range(701):
                res = self.cut[row][k]
                upto = {t: m for t, m in margin.items() if t <= k}
                if k < first:
                    self.assertIsNone(res["verdict"], (row, k))
                    continue
                low = min(upto, key=lambda t: (upto[t], t))
                if res["verdict"] == "PASS":
                    self.assertGreaterEqual(min(upto.values()), 0, (row, k))
                    self.assertEqual((res["facts"]["smallest_slack_tick"], res["facts"]["smallest_slack_um"]),
                                     (low, math.floor(upto[low])), (row, k))
                else:
                    self.assertEqual(res["verdict"], "FAIL", (row, k))
                    self.assertEqual(res["facts"]["first_break_tick"], min(t for t, m in upto.items() if m < 0), (row, k))
                    self.assertEqual((res["facts"]["largest_shortfall_tick"], res["facts"]["largest_shortfall_um"]),
                                     (low, -math.floor(upto[low])), (row, k))
            negative = [k for k in range(701) if k in margin and margin[k] < 0]
            self.assertEqual(negative, list(range(510, 701)) if row == "C7" else [], row)
            for mode in (row, "both"):
                self.assertEqual(self.crossed(mode, row), negative, (mode, row))

    def test_where_and_when_the_marker_is_drawn_and_what_its_label_says(self):
        k2 = REC["C7"]["verdict"]["K2"]["facts"]
        at = PERSON_UM - (k2["first_break_gap_um"] + k2["first_break_shortfall_um"])
        c6 = REC["C6"]["verdict"]["K2"]["facts"]
        self.assertEqual((at, REC["C6"]["x"][c6["smallest_slack_tick"]] + c6["smallest_slack_um"]), (7960000, 7960000))
        self.assertEqual((k2["first_report_tick"], c6["first_report_tick"]), (302, 302))
        speed = REC["C7"]["v"][k2["first_break_tick"]]
        self.assertEqual((speed, REC["C6"]["v"][c6["smallest_slack_tick"]]), (2000000, 2000000))
        for mode, rows in MODES.items():
            for row in rows:
                crossed_from = 510 if row == "C7" else 701
                for k in range(701):
                    items = small(mode, k)
                    m = one(items, "marker", row)
                    drawn = k >= 302 and (REC[row]["v"][k] == speed or k >= crossed_from)
                    self.assertEqual(m is not None, drawn, (mode, row, k))
                    if m is None:
                        self.assertEqual(by(items, "marker_crossed"), [] if mode != "both" else by(items, "marker_crossed"))
                        continue
                    self.assertAlmostEqual(m["mx"], px(at, mode), places=6)
                    self.assertEqual((m["col"], m["sw"], m["dash"]), ("coral", 3, "10 8"))
                    if mode != "both":
                        label = one(items, "marker_label")
                        self.assertIn(label["s"], ("Brake by here · 2.00 m/s", "Brake by here"), (row, k))
                        self.assertEqual(len(by(items, "marker_crossed")), 1 if k >= crossed_from else 0, (row, k))
                        plate, sp = one(items, "plate_marker"), one(items, "plate_speed")
                        self.assertTrue(plate["x"] + plate["w"] + 16 <= sp["x"] or sp["x"] + sp["w"] + 16 <= plate["x"], (row, k))
                        self.assertTrue(72 <= plate["x"] and plate["x"] + plate["w"] <= 1232, (row, k))
        self.assertEqual([k for k in range(701) if one(small("C6", k), "marker") is not None], list(range(302, 500)))
        self.assertEqual(one(small("C7", 510), "marker_label")["s"], "Brake by here · 2.00 m/s")
        self.assertEqual(by(small("C7", 510), "marker_crossed")[0]["s"], "Boundary crossed")
        self.assertEqual(by(small("C7", 509), "marker_crossed"), [])
        self.assertGreater(REC["C6"]["x"][503], at)              # C6's front goes beyond that point only after 500,
        self.assertLess(REC["C6"]["x"][499], at)                 # when the marker for 2.00 m/s no longer applies

    def test_c6_is_never_told_it_crossed_anything(self):
        for k in range(701):
            text = " ".join(it.get("s", "") for it in small("C6", k))
            self.assertIsNone(re.search(r"crossed|passed|past the", text), k)


class TestResultsView(unittest.TestCase):
    def setUp(self):
        self.items = OUT["results"]["list"]

    def test_verdicts_are_the_checkers_and_metrics_are_recorded(self):
        for i, row in enumerate(ROWS):
            words = [r["verdict"] for r in REC[row]["verdict"].values()]
            worst = "FAIL" if "FAIL" in words else "INCONCLUSIVE" if "INCONCLUSIVE" in words else "PASS"
            v = one(self.items, "verdict", row)
            self.assertEqual((v["s"], v["size"], v["col"], v["reg"]), (worst, 72, {"FAIL": "coral", "PASS": "green"}[worst], "r_card_%d" % i))
        self.assertEqual([one(self.items, "verdict", r)["s"] for r in ROWS], ["FAIL", "PASS"])
        c7 = {it["which"]: it["s"] for it in by(self.items, "metric", "C7") + by(self.items, "metric_text", "C7")}
        c6 = {it["which"]: it["s"] for it in by(self.items, "metric", "C6") + by(self.items, "metric_text", "C6")}
        k1 = REC["C7"]["verdict"]["K1"]["facts"]
        self.assertEqual(c7, {0: "Contact · cycle %d" % k1["contact_tick"], 1: metres(k1["v_um_s"])})
        self.assertEqual(c7[1], "0.40")
        least = min(PERSON_UM - REC["C6"]["x"][k] for k in range(300, 701))
        self.assertEqual(least, REC["C6"]["verdict"]["K2"]["facts"]["final_gap_um"])        # the checker's final gap
        self.assertEqual(c6, {0: metres(least), 1: "No contact"})                          # never a contact speed of zero
        self.assertEqual(c6[0], "0.12")
        self.assertEqual([it["s"] for it in by(self.items, "metric_label")], ["MINIMUM GAP · m", "CONTACT SPEED · m/s"] * 2)
        self.assertEqual([it["s"] for it in by(self.items, "card_row")], [
            "Cycle 510 · rule broken", "Cycle 594 · contact", "Cycle 700 · recording ends",
            "Cycle 500 · braking begins", "Cycle 599 · stopped", "Cycle 700 · recording ends"])
        self.assertEqual(one(self.items, "headline")["s"], "Two log devices. Two outcomes.")
        self.assertEqual(one(self.items, "explain")["s"], "Judged from recorded motion. Results apply to these recorded runs and checked rules.")
        self.assertEqual(one(self.items, "clock_cycle")["s"], "Run endpoints")
        # each card at its own endpoint, on one projection: TestR82Polish, P4 (R82 replaced the whole-aisle scale)

    def test_the_speed_chart_is_the_recorded_speeds(self):
        c0, c1 = 499 - 20, max(REC["C7"]["stopped"], REC["C6"]["stopped"]) + 20
        self.assertEqual((c0, c1), (479, 619))
        vmax = max(REC[r]["v"][k] for r in ROWS for k in range(c0, c1 + 1))
        for row in ROWS:
            line = one(self.items, "speed_line", row)
            self.assertEqual((line["t"], line["open"], line["fill"]), ("poly", True, ""))
            self.assertEqual(len(line["pts"]), 2 * (c1 - c0))
            for j, k in enumerate(range(c0, c1)):               # a step per cycle: the recorded value, held, no smoothing
                y = 552 - REC[row]["v"][k] * 240 / vmax
                for pt, kk in ((line["pts"][2 * j], k), (line["pts"][2 * j + 1], k + 1)):
                    self.assertAlmostEqual(pt[0], 1368 + (kk - c0) * 480 / (c1 - c0), places=6)
                    self.assertAlmostEqual(pt[1], y, places=6)
        self.assertNotEqual(one(self.items, "speed_line", "C7")["dash"], one(self.items, "speed_line", "C6")["dash"])
        marks = sorted((it["row"], it["tick"], it["kind"]) for it in by(self.items, "chart_mark"))
        self.assertEqual(marks, [("C6", 499, "log_request"), ("C6", 500, "slowing"), ("C7", 506, "log_request"),
                                 ("C7", 510, "k2_break"), ("C7", 515, "slowing")])
        self.assertEqual([it["s"] for it in by(self.items, "axis_x")], ["cycle 479", "cycle 619"])

    def test_the_common_trace_window(self):
        self.assertEqual(OUT["results"]["frame"]["win"], [497, 527])       # 499 .. 515, two cycles of context, 30-cycle scale
        self.assertIn("cycles 497 to 527", one(self.items, "t_expl")["s"])
        for row, y in (("C7", 801), ("C6", 876)):
            ivs = by(self.items, "iv", row)
            want = [(c, a, min(b, 527000)) for a, b, c in REC[row]["lane"] if b > 497000 and a < 527000]
            self.assertEqual([(g["c"], g["from"], g["to"]) for g in ivs], want, row)       # the whole window, one scale
            self.assertEqual(by(self.items, "cursor", row), [])
        self.assertIn("Rule broken · 510", [it["s"] for it in by(self.items, "flag")])


class TestR82Polish(unittest.TestCase):
    """R82: the six polish items after the lead's screenshot check of R81 (plan.md section 16)."""

    def test_p1_the_other_runs_outline_is_dashed_and_stands_on_the_far_lane_line(self):
        for k in range(701):
            items = small("C7", k)
            ghost, robot = one(items, "ghost"), one(items, "robot", "C7")
            self.assertEqual((ghost["stroke"], ghost["sw"], ghost["fill"]), ("line", 2, ""), k)   # instrument-line colour
            self.assertTrue(ghost.get("dash"), (k, "the outline is not dashed"))
            self.assertEqual(ghost["y"] + ghost["h"], robot["y"] + robot["h"] - 28, k)           # 28 px above the robot's base
            self.assertEqual(ghost["h"], robot["h"], k)
            self.assertAlmostEqual(ghost["x"] + ghost["w"], px(REC["C6"]["x"][k], "C7"), places=6, msg=k)   # C6's record
            self.assertAlmostEqual(ghost["x"], px(REC["C6"]["x"][k] - ROBOT_UM, "C7"), places=6, msg=k)
        frames = sorted(int(q) for q in OUT["views"]["C7"]["full"])
        for k in frames:
            items = full("C7", k)
            ghost = one(items, "ghost")
            lanes = sorted(it["y1"] for it in by(items, "scenery") if it["t"] == "line" and it["col"] == "lane")
            self.assertEqual(len(lanes), 2, k)
            self.assertEqual(lanes[0], ghost["y"] + ghost["h"], k)                               # it stands on the far lane line
            key = one(items, "ghost_key")
            self.assertEqual((key["stroke"], key["sw"], key["fill"], key.get("dash")), ("line", 2, "", ghost["dash"]), k)
        self.assertIn(510, frames)

    def test_p2_one_face_line_a_quarter_down_and_a_front_edge_at_the_recorded_front(self):
        checked = 0
        for mode, rows in MODES.items():
            for k in sorted(int(q) for q in OUT["views"][mode]["full"]):
                items = full(mode, k)
                for row in rows:
                    robot = one(items, "robot", row)
                    faces = [it for it in by(items, "face") if it["reg"] == robot["reg"]]
                    self.assertEqual(len(faces), 1, (mode, row, k, "one face line, not a crosshair"))
                    f = faces[0]
                    self.assertEqual((f["t"], f["col"], f["sw"], f["y1"]), ("line", "canvas", 2, f["y2"]), (mode, row, k))
                    self.assertEqual(f["y1"], robot["y"] + round(robot["h"] / 4), (mode, row, k))       # a quarter down from the top
                    self.assertTrue(robot["x"] <= f["x1"] < f["x2"] <= robot["x"] + robot["w"], (mode, row, k))
                    edge = one(items, "front_edge", row)
                    self.assertIsNotNone(edge, (mode, row, k, "no front-edge line"))
                    self.assertEqual((edge["col"], edge["x1"], edge["y1"], edge["y2"]),
                                     ("primary", edge["x2"], robot["y"], robot["y"] + robot["h"]), (mode, row, k))
                    # the line lies on the body and its right side is the recorded front: the contact boundary
                    self.assertAlmostEqual(edge["x1"] + edge["sw"] / 2, px(REC[row]["x"][k], mode), places=6, msg=(mode, row, k))
                    self.assertEqual(edge["reg"], robot["reg"])
                    checked += 1
        self.assertGreater(checked, 400)

    def test_p3_shelves_are_filled_units_with_item_blocks_in_the_scenery_colour(self):
        for mode, regs in (("C7", ["scene_phys"]), ("C6", ["scene_phys"]), ("both", ["b_scene_0", "b_scene_1"])):
            art = by(full(mode, 0), "scenery")
            for it in art:
                if it["t"] == "line":
                    self.assertEqual(it["col"], "lane", (mode, it))                  # the only scenery lines: the two lane lines
                else:                                                               # filled, never an outline box
                    self.assertEqual((it["t"], it["fill"], it["stroke"]), ("rect", "scenery", ""), (mode, it))
            for reg in regs:
                mine = [it for it in art if it["reg"] == reg]
                self.assertEqual(sorted({it["unit"] for it in mine if "unit" in it}), [0, 1, 2], (mode, reg))
                for u in range(3):
                    frame = [box(it) for it in mine if it.get("part") == "shelf" and it["unit"] == u]
                    blocks = [box(it) for it in mine if it.get("part") == "shelf_item" and it["unit"] == u]
                    self.assertGreaterEqual(len(frame), 4, (mode, reg, u))          # two uprights and at least two boards
                    self.assertGreaterEqual(len(blocks), 2, (mode, reg, u))         # "a few item blocks"
                    x0, y0 = min(b[0] for b in frame), min(b[1] for b in frame)
                    x1, y1 = max(b[2] for b in frame), max(b[3] for b in frame)
                    for b in blocks:
                        self.assertTrue(x0 < b[0] < b[2] < x1 and y0 < b[1] < b[3] < y1, (mode, reg, u, b))
                        # it stands on a board
                        self.assertTrue(any(abs(f[1] - b[3]) < 1e-6 and f[0] <= b[0] and b[2] <= f[2] for f in frame), (mode, reg, u, b))
                        for c in blocks:
                            if c is not b:
                                self.assertTrue(b[2] <= c[0] or c[2] <= b[0] or b[3] <= c[1] or c[3] <= b[1], (mode, reg, u, b, c))

    def test_p4_results_scenes_are_one_close_up_of_the_last_metre_and_a_half(self):
        items = OUT["results"]["list"]
        left, span = PERSON_UM - 1500000, 1800000                # 1.5 m before the person to 0.3 m past them
        for i, row in enumerate(ROWS):
            reg = "r_card_%d" % i
            a = SPEC[reg][0] + 24
            x = REC[row]["x"][700]
            end, person, floor = one(items, "end_robot", row), one(items, "end_person", row), one(items, "end_floor", row)
            self.assertAlmostEqual(end["front"], a + (x - left) * 240 / span, places=6, msg=row)   # one projection, both cards
            self.assertAlmostEqual(end["x"] + end["w"], a + (x - left) * 240 / span, places=6, msg=row)
            self.assertAlmostEqual(end["w"], ROBOT_UM * 240 / span, places=6, msg=row)             # 0.6 m is 80 px in both
            self.assertAlmostEqual(person["x"], a + 200, places=6, msg=row)                        # 1.5 m of 1.8 m
            self.assertEqual((floor["x1"], floor["x2"]), (a, a + 240), row)
            cap = one(items, "end_caption", row)
            self.assertEqual((cap["s"], cap["size"], cap["reg"]), ("Close-up · last 1.5 m", 20, reg), row)
            self.assertGreaterEqual(box(cap)[1], floor["y1"] + 8, row)                             # under its scene
            self.assertTrue(a <= box(cap)[0] and box(cap)[2] <= a + 240, row)
            gap, word, tick = one(items, "end_gap", row), one(items, "end_contact", row), one(items, "end_tick", row)
            if REC[row]["contact"] is None:                      # a gap bracket from the recorded front to the person
                self.assertGreater(PERSON_UM - x, 0)
                self.assertAlmostEqual(gap["x1"], end["front"], places=6)
                self.assertAlmostEqual(gap["x2"], person["x"], places=6)
                self.assertEqual((word, tick), (None, None), row)
            else:                                                # the run recorded a contact: a mark and the word
                self.assertIsNone(gap, row)
                self.assertEqual((word["s"], word["size"]), ("Contact", 20), row)
                self.assertAlmostEqual(tick["x1"], person["x"], places=6)
        self.assertEqual([REC[r]["contact"] for r in ROWS], [594, None])
        self.assertEqual(len(by(items, "end_caption")), 2)

    def test_p5_the_callouts_two_lines_are_centred_in_their_box(self):
        for row in ROWS:
            for k in range(701):
                items = small(row, k)
                plate, label, msg = one(items, "callout"), one(items, "callout_label"), one(items, "callout_msg")
                self.assertEqual((plate["y"], plate["h"]), (104, 128), (row, k))
                top, bottom = box(label)[1], box(msg)[3]
                self.assertLessEqual(abs((top + bottom) / 2 - (104 + 64)), 1.0, (row, k, top, bottom))
                self.assertGreaterEqual(top - 104, 8, (row, k))
                self.assertGreaterEqual(232 - bottom, 8, (row, k))
                self.assertLess(box(label)[3], box(msg)[1], (row, k))                 # the two lines do not touch

    def test_p6_an_event_is_highlighted_only_while_its_cycle_is_in_the_trace_window(self):
        for mode, rows in MODES.items():
            merged = sorted((t, i, j, chk) for i, row in enumerate(rows) for j, (t, _, _, chk) in enumerate(events(row)))
            lit = plain = 0
            for k in range(701):
                items = small(mode, k)
                texts, bars = list(zip(by(items, "ev_row"), by(items, "ev_msg"))), by(items, "ev_bar")
                past = [e for e in merged if e[0] <= k]
                lo, hi, _ = window(k)
                on = bool(past) and lo <= past[-1][0] * 1000 < hi
                self.assertEqual(len(bars), 1 if on else 0, (mode, k))
                for n, pair in enumerate(texts):
                    for it in pair:
                        if on and n == len(texts) - 1:
                            self.assertEqual((it["col"], it["bold"]), ("coral" if past[-1][3] else "cyan", True), (mode, k))
                        else:                                    # otherwise every row is secondary text
                            self.assertEqual((it["col"], it["bold"]), ("secondary", False), (mode, k, it["s"]))
                lit, plain = lit + on, plain + (not on)
            self.assertGreater(lit, 50, mode)
            self.assertGreater(plain, 400, mode)
        self.assertEqual(by(small("C7", 100), "ev_bar"), [])                          # the lead's frame: cycle 12 is not current
        self.assertEqual(one(small("C7", 510), "ev_bar")["fill"], "coral")


def est_px(s, size, mono=False, bold=False):
    """The page's stated width estimate (see TestTextRules), for texts whose plate width a test works out."""
    if mono:
        return len(s) * 0.61 * size
    w = sum(0.30 if c == " " else 0.33 if c in "iljtfrI.,:;'()|!·-" else 0.58 if c.isdigit() else
            0.90 if c in "mwMW" else 0.70 if "A" <= c <= "Z" else 0.56 for c in s)
    return w * size * (1.06 if bold else 1)


def text_row(y, h, size):
    """The baseline of a text of `size` px centred in the row (y, h), as plan.md section 17 reads R83's rows."""
    return round(y + (h - size) / 2 + 0.8 * size)


class TestR83Polish(unittest.TestCase):
    """R83: the final polish from the design review of the R82 screenshots (plan.md section 17). Items 2 (the
    buttons' rectangles) and 13 (the run selector) are CSS: tests/host/test_hero_page.py."""

    def frames(self, mode):
        return sorted(int(q) for q in OUT["views"][mode]["full"])

    def test_01_robot_and_person_heights(self):
        checked = 0
        for mode, rows in MODES.items():
            rh, ph = (88, 112) if mode == "both" else (104, 144)
            for k in self.frames(mode):
                items = full(mode, k)
                for i, row in enumerate(rows):
                    robot = one(items, "robot", row)
                    top = 368 if mode != "both" else SPEC["b_scene_%d" % i][1]
                    floor = 520 if mode != "both" else top + 152
                    self.assertEqual((robot["y"], robot["h"]), (floor - rh, rh), (mode, row, k))
                    self.assertAlmostEqual(robot["w"], px(ROBOT_UM, mode) - px(0, mode), places=6)     # the length is data
                    body = one(items, "person", row)
                    if body is not None:
                        head = [it for it in by(items, "person_head") if it["reg"] == body["reg"]]
                        self.assertEqual(len(head), 1, (mode, row, k))
                        self.assertEqual(body["y"] + body["h"], floor, (mode, row, k))
                        self.assertEqual(head[0]["cy"] - head[0]["r"], floor - ph, (mode, row, k))     # body and head: ph px
                        self.assertGreaterEqual(floor - ph, top, (mode, row, k))
                        if mode == "both":                       # clear of the scene's title line
                            label = [it for it in by(items, "run_label") if it["reg"] == body["reg"]][0]
                            self.assertGreaterEqual(floor - ph - box(label)[3], 8, (mode, row, k))
                    checked += 1
                if mode == "C7":                                 # the outline keeps its 28 px at the new height
                    ghost, robot = one(items, "ghost"), one(items, "robot", "C7")
                    self.assertEqual((ghost["y"], ghost["h"]), (robot["y"] - 28, rh), k)
        self.assertGreater(checked, 400)

    def test_02_the_drawn_scrubber_runs_from_616_to_1252(self):
        for mode, rows in MODES.items():
            for k in self.frames(mode):
                items = full(mode, k)
                line = one(items, "scrub_line")
                self.assertEqual((line["x1"], line["x2"], line["y1"], line["sw"]), (616, 1252, 1000, 6), (mode, k))
                self.assertAlmostEqual(one(items, "scrub_thumb")["cx"], 616 + 636 * k / 700, places=6, msg=(mode, k))
                self.assertAlmostEqual(one(items, "scrub_played")["x2"], 616 + 636 * k / 700, places=6)
                for m in by(items, "scrub_mark"):
                    self.assertAlmostEqual(m["x1"], 616 + 636 * m["tick"] / 700, places=6, msg=(mode, k))

    def test_03_the_paired_trace_rows(self):
        lists = [("both", k, full("both", k)) for k in self.frames("both")] + [("results", 700, OUT["results"]["list"])]
        plates = 0
        for mode, k, items in lists:
            for it in by(items, "legend"):
                self.assertEqual(it["y"], text_row(732, 28, 20), (mode, k))
            # ruled: flags 768 and 840, lanes 800 and 872. Used: flags 764 and 839, lanes 801 and 876, each within the
            # 4 px R83 allows "if the 8 px clearance test needs it" (it does: as ruled, a 22 px label is 7 px above
            # the tick of an unlabelled event and the lane)
            for it in by(items, "flag_plate"):
                self.assertEqual((it["y"], it["h"]), ((764, 839)[ROWS.index(it["row"])], 28), (mode, k))
                plates += 1
            for i, row in enumerate(ROWS):
                y = (801, 876)[i]
                bed = [it for it in items if it.get("id") == "bed-" + row][0]
                self.assertEqual((bed["y"], bed["h"]), (y, 32), (mode, k))
                for it in by(items, "iv", row):
                    if it["c"] in (0, 1):
                        self.assertEqual((it["y"], it["h"]), (y, 32), (mode, k))
                    elif it["c"] == 2:
                        self.assertEqual((it["y1"], it["y2"]), (y + 16, y + 16), (mode, k))
            labels = by(items, "lane_label")
            self.assertEqual([it["s"] for it in labels], [NAME[r] for r in ROWS], (mode, k))
            for it, y in zip(labels, (801, 876)):                # run labels centred on their lanes
                b = box(it)
                self.assertLessEqual(abs((b[1] + b[3]) / 2 - (y + 16)), 0.5, (mode, k))
            axis = [it for it in by(items, "axis") + by(items, "axis_name") if it["reg"] == "trace"]
            self.assertGreaterEqual(len(axis), 8, (mode, k))
            for it in axis:
                self.assertEqual((it["y"], it["size"], it["own"]), (text_row(916, 28, 20), 20, ""), (mode, k, it["s"]))
                self.assertGreaterEqual(952 - box(it)[3], 8 + 1, (mode, k))          # 8 px above the panel's 2 px border
        self.assertGreater(plates, 50)                           # 85 by a listing of this run's frames
        for used, ruled in ((764, 768), (839, 840), (801, 800), (876, 872)):
            self.assertLessEqual(abs(used - ruled), 4)

    def test_04_the_stacked_headline_is_40_px_and_nothing_else_is(self):
        for k in range(701):
            items = small("both", k)
            head, sentence = one(items, "headline"), one(items, "explain")
            self.assertEqual((head["x"], head["y"], head["size"], head["bold"]), (48, text_row(104, 48, 40), 40, True), k)
            self.assertEqual((sentence["x"], sentence["y"], sentence["size"]), (48, text_row(160, 32, 24), 24), k)
            self.assertLessEqual(48 + head["w"], 1872, k)
        self.assertEqual((text_row(104, 48, 40), text_row(160, 32, 24)), (140, 183))
        for mode, k, items in sampled_frames():
            for it in items:
                if it["t"] == "text" and it["size"] == 40:
                    self.assertEqual((mode, it["k"]), ("both", "headline"), (k, it["s"]))
                if it["t"] == "text" and it["size"] == 22:
                    self.assertEqual(it["k"], "flag", (mode, k, it["s"]))

    def test_05_flag_labels_sleeping_stroke_and_axis_text(self):
        flags = sleeping = 0
        for mode, k, items in sampled_frames():
            for it in by(items, "flag"):
                self.assertEqual((it["size"], it.get("weight")), (22, 600), (mode, k, it["s"]))
                self.assertIn(it["col"], ("primary", "coral"), (mode, k))
                self.assertEqual(it["col"] == "coral", it["s"].startswith(("Rule broken", "Contact")), (mode, k, it["s"]))
                self.assertAlmostEqual(it["w"], est_px(it["s"], 22, bold=True), places=6)
                flags += 1
            for it in by(items, "flag_plate"):
                self.assertEqual(it["h"], 28, (mode, k))
            for it in by(items, "iv"):
                if it["c"] == 2:
                    self.assertEqual((it["t"], it["sw"], it["col"]), ("line", 3, "line"), (mode, k))
                    sleeping += 1
            for it in by(items, "axis") + by(items, "axis_name"):
                if it["reg"] == "trace":                         # the speed graph's axes are lines of the same key
                    self.assertEqual(it["size"], 20, (mode, k))
        self.assertGreater(flags, 150)                           # 167 by a listing of the sampled frames
        self.assertGreater(sleeping, 1000)

    def test_06_the_speed_graph(self):
        items = OUT["results"]["list"]
        c0, c1 = 479, 619
        vmax = max(REC[r]["v"][k] for r in ROWS for k in range(c0, c1 + 1))
        slow, normal = one(items, "speed_line", "C7"), one(items, "speed_line", "C6")
        self.assertEqual((slow["sw"], slow["dash"], normal["sw"], normal["dash"]), (3, "", 3, "10 8"))
        keys = [it for it in by(items, "key") if it["reg"] == "r_chart" and it["t"] == "line"]
        self.assertEqual([(it["sw"], it["dash"]) for it in keys], [(3, ""), (3, "10 8")])
        marks = by(items, "chart_mark")
        self.assertEqual(len(marks), 5)
        for m in marks:                                          # a 2 px outline in the surface colour; positions unchanged
            self.assertEqual((m["stroke"], m["sw"]), ("surface", 2), m)
            b = box(m)
            self.assertAlmostEqual((b[0] + b[2]) / 2, 1368 + (m["tick"] - c0) * 480 / (c1 - c0), places=6, msg=m)
            self.assertAlmostEqual((b[1] + b[3]) / 2, 552 - REC[m["row"]]["v"][m["tick"]] * 240 / vmax, places=6, msg=m)

    def test_07_the_speed_plates_outline(self):
        for row in ROWS:
            for k in range(701):
                plate = one(small(row, k), "plate_speed")
                self.assertEqual((plate["stroke"], plate["sw"], plate["fill"], plate["rx"], plate["h"]), ("line", 1, "surface", 8, 104), (row, k))
                self.assertEqual(one(small(row, k), "plate_speed_v")["size"], 56)

    def test_08_the_marker_label_is_as_close_to_its_marker_as_the_speed_plate_allows(self):
        crossed_w = est_px("Boundary crossed", 20, bold=True)
        near = moved = 0
        for row in ROWS:
            for k in range(701):
                items = small(row, k)
                m = one(items, "marker", row)
                if m is None:
                    self.assertIsNone(one(items, "plate_marker"), (row, k))
                    continue
                sp, want = one(items, "plate_speed"), None
                for text in ("Brake by here · 2.00 m/s", "Brake by here"):
                    w = max(est_px(text, 20), crossed_w) + 16
                    ideal = max(72, min(m["mx"] - 8, 1232 - w))          # its text starts at the marker's x
                    if ideal + w + 16 <= sp["x"] or sp["x"] + sp["w"] + 16 <= ideal:
                        want = (text, ideal, w, True)
                        break
                    sides = [x for x in (sp["x"] - 16 - w, sp["x"] + sp["w"] + 16) if 72 <= x and x + w <= 1232]
                    if sides:
                        want = (text, min(sides, key=lambda x: abs(x - ideal)), w, False)
                        break
                plate, label = one(items, "plate_marker"), one(items, "marker_label")
                if want is None:
                    self.assertEqual((plate, label), (None, None), (row, k))
                    continue
                self.assertEqual(label["s"], want[0], (row, k))
                self.assertAlmostEqual(plate["x"], want[1], places=6, msg=(row, k))
                self.assertAlmostEqual(plate["w"], want[2], places=6, msg=(row, k))
                self.assertEqual((plate["y"], plate["h"], plate["reg"], label["reg"]), (276, 64, "scene_annot", "scene_annot"), (row, k))
                self.assertAlmostEqual(label["x"], plate["x"] + 8, places=6)
                near, moved = near + want[3], moved + (not want[3])
        self.assertGreater(near, 100)                            # both cases happen in the recorded runs
        self.assertGreater(moved, 100)

    def test_09_the_distance_value_is_centred_under_the_bracket(self):
        centred = 0
        for row in ROWS:
            r = REC[row]
            for k in range(r["appear"], 701):
                items = small(row, k)
                value, unit, plate = one(items, "gap_value"), one(items, "gap_unit"), one(items, "plate_gap")
                contact = r["contact"] is not None and k >= r["contact"]
                mid = px(PERSON_UM, row) if contact else (px(r["x"][k], row) + px(PERSON_UM, row)) / 2
                self.assertAlmostEqual(unit["x"], value["x"] + value["w"] + 12, places=6, msg=(row, k))
                group = unit["x"] + unit["w"] - value["x"]
                self.assertAlmostEqual(value["x"], max(72, min(mid - group / 2, 1232 - group)), places=6, msg=(row, k))
                self.assertEqual((value["y"], unit["y"]), (text_row(576, 64, 56), text_row(576, 64, 56)), (row, k))
                self.assertEqual((plate["y"], plate["h"]), (576, 64), (row, k))
                self.assertTrue(plate["x"] <= value["x"] and unit["x"] + unit["w"] <= plate["x"] + plate["w"], (row, k))
                centred += 72 < mid - group / 2 and mid + group / 2 < 1232
        # in the recorded runs the group is exactly centred while the robot is some way off, and reaches the scene's
        # right edge when the gap is small or the unit reads "m overlap" (the person stands 77 px from that edge)
        self.assertGreater(centred, 400)
        self.assertGreater(802 - centred, 100)
        self.assertEqual(sum(701 - REC[r]["appear"] for r in ROWS), 802)

    def test_10_the_checker_box(self):
        for row in ROWS:
            for k in range(701):
                items = small(row, k)
                plate, label, msg = one(items, "callout"), one(items, "callout_label"), one(items, "callout_msg")
                self.assertEqual((plate["x"], plate["y"], plate["w"], plate["h"], plate["rx"]), (1280, 104, 592, 128, 8), (row, k))
                self.assertEqual(plate["sw"], 2 if plate["stroke"] else 0, (row, k))
                self.assertEqual((label["x"], label["y"], label["size"]), (1304, text_row(132, 28, 20), 20), (row, k))
                self.assertEqual((msg["x"], msg["y"], msg["size"]), (1304, text_row(168, 32, 28), 28), (row, k))
        self.assertEqual((text_row(132, 28, 20), text_row(168, 32, 28)), (152, 192))
        self.assertEqual({one(small("C7", k), "callout")["stroke"] for k in (0, 509)}, {""})
        self.assertEqual(one(small("C7", 510), "callout")["stroke"], "coral")

    def test_11_left_edges(self):
        for k in self.frames("C7"):
            items = full("C7", k)
            self.assertEqual((one(items, "scene_label")["x"], one(items, "ghost_key")["x"], one(items, "ghost_label")["x"]), (72, 72, 108), k)
        self.assertEqual(one(full("C6", 0), "scene_label")["x"], 72)
        for k in self.frames("both"):
            self.assertEqual([it["x"] for it in by(full("both", k), "run_label")], [48, 48], k)

    def test_12_the_events_heading(self):
        for mode, x in (("C7", 1292), ("C6", 1292), ("both", 1388)):
            for k in self.frames(mode):
                items = full(mode, k)
                title = one(items, "ev_title")
                self.assertEqual((title["x"], title["size"], title.get("weight"), title["s"]), (x, 24, 650, "Events"), (mode, k))
                for row_text in by(items, "ev_row"):             # the first text column of the list
                    self.assertEqual(row_text["x"], x, (mode, k))


def lists_of(data, frames):
    """The display lists of `frames` ([view, mode, cycle, card]) from a page built on `data`."""
    tmp = tempfile.mkdtemp()
    try:
        page = os.path.join(tmp, "hero.html")
        with open(page, "w", encoding="utf-8", newline="") as f:
            f.write(hero_page.build_html(data))
        dump = os.path.join(tmp, "lists.json")
        p = subprocess.run([NODE[0], HARNESS, page, json.dumps(frames), dump], capture_output=True, text=True, timeout=300)
        assert p.returncode == 0 and os.path.getsize(dump) > 0, p.stderr[-2000:]
        with open(dump, encoding="utf-8") as f:
            got = json.load(f)
        assert got["error"] == "", got["error"]
        return got["lists"]
    finally:
        shutil.rmtree(tmp)


class TestMadeUpRows(unittest.TestCase):
    """The spec's acceptance list: INCONCLUSIVE, missing values, a very small gap, dense events. Made-up data, never
    committed as evidence; only the page's rules are tested on it."""

    def rules_hold(self, items, what):
        for it in items:
            x, y, w, h = SPEC[it["reg"]]
            b = box(it)
            self.assertTrue(b[0] >= x - 0.5 and b[1] >= y - 0.5 and b[2] <= x + w + 0.5 and b[3] <= y + h + 0.5,
                            (what, it["reg"], it["k"], it.get("s"), [round(v, 1) for v in b]))
            if it["t"] == "text":
                self.assertIn(it["size"], (20, 22, 24, 28, 32, 40, 56, 72), (what, it["s"]))
                self.assertIn((it["col"], it["bg"]), PAIRS, (what, it["s"]))
        self.assertEqual(clearance_problems(items)[:4], [], what)

    def test_an_inconclusive_row_and_a_row_without_a_shown_trace(self):
        d = copy.deepcopy(DATA)
        d["rows"][0]["result"].update(word="INCONCLUSIVE", token="amber")
        d["rows"][1]["kernel"] = {"ok": False, "reason": "the row has no alignment file", "sha": {}}
        d["results"].update(wide=True, head="Results of the recorded runs")
        res, both, single = lists_of(d, [["results", "both", 700, ""], ["both", "both", 510, ""], ["single", "C6", 510, ""]])
        for items, what in ((res, "results"), (both, "both"), (single, "single")):
            self.rules_hold(items, what)
        v = one(res, "verdict", "C7")
        self.assertEqual((v["s"], v["col"], v["size"], v["reg"]), ("INCONCLUSIVE", "amber", 72, "rw_card_0"))   # the spec's wide card
        self.assertFalse(any(it["reg"] == "r_chart" for it in res))        # no room for the chart beside two wide cards
        self.assertEqual(one(res, "headline")["s"], "Results of the recorded runs")
        for items in (both, single, res):
            self.assertEqual(by(items, "iv", "C6"), [])                     # no lane for the row whose trace may not be shown
            note = [it for it in items if it["k"] == "nolane"]
            self.assertEqual([(it["row"], it["col"]) for it in note], [("C6", "amber")])
            self.assertIn("INCONCLUSIVE: the kernel trace of this row is not shown.", note[0]["s"])
        self.assertGreater(len(by(both, "iv", "C7")), 50)                   # the other row's lane is untouched

    def test_missing_values_and_a_very_small_gap(self):
        d = copy.deepcopy(DATA)
        row = d["rows"][0]
        row["x"][600], row["contact"], row["rv"][600] = 9000000 - 3000, None, 0
        row["result"].update(gap={"text": "Not recorded"}, speed={"text": "Not recorded"})
        single, res = lists_of(d, [["single", "C7", 600, ""], ["results", "both", 700, ""]])
        self.rules_hold(single, "single")
        self.rules_hold(res, "results")
        self.assertEqual((one(single, "gap")["s"], one(single, "gap_value")["s"]), ("<0.01", "<0.01"))     # never a misleading zero
        self.assertEqual(one(single, "gap_unit")["s"], "m")
        self.assertEqual(one(single, "lidar")["s"], "Lidar: no reading")
        self.assertEqual(by(single, "beam") + by(single, "beam_end"), [])
        self.assertEqual(sorted(it["s"] for it in by(res, "metric_text", "C7")), ["Not recorded", "Not recorded"])
        self.assertEqual(by(res, "metric", "C7"), [])                        # "Not recorded", never a number

    def test_dense_events(self):
        d = copy.deepcopy(DATA)
        row = d["rows"][0]
        kinds = ["log_request", "log_reply", "k2_break", "slowing", "contact", "stopped", "person"]
        for i, tick in enumerate(range(506, 513)):
            row["events"].append({"tick": tick, "kind": kinds[i], "text": "Made-up event %d" % i, "flag": "Made-up dense event · %d" % tick,
                                  "detail": "", "source": "", "checker": kinds[i] == "k2_break", "id": "C7-x%d" % i})
        row["events"].sort(key=lambda e: e["tick"])
        single, both, res = lists_of(d, [["single", "C7", 512, ""], ["both", "both", 512, ""], ["results", "both", 700, ""]])
        for items, what, tracks in ((single, "single", 2), (both, "both", 1), (res, "results", 1)):
            self.rules_hold(items, what)
            plates = by(items, "flag_plate", "C7")
            self.assertGreaterEqual(len(plates), tracks, what)
            for a in plates:
                for b in plates:
                    if a is not b and a["track"] == b["track"]:
                        self.assertTrue(a["x"] + a["w"] + 12 <= b["x"] or b["x"] + b["w"] + 12 <= a["x"], (what, a, b))
                    elif a["track"] < b["track"]:
                        self.assertFalse(b["x"] - 8 < a["x"] + 10 < b["x"] + b["w"] + 8, (what, a, b))
        lo, hi = 500, 530                                                    # the window of cycle 512
        want = sorted(e["tick"] for e in row["events"] if e["flag"] and e["tick"] <= 512 and lo <= e["tick"] < hi)
        got = sorted([it["tick"] for it in by(single, "flag", "C7")] + [it["tick"] for it in by(single, "flag_tick", "C7")])
        self.assertEqual(got, want)                                          # every tick is kept; labels that collide are dropped
        self.assertEqual(len(want), 9)                                       # 2 recorded (506, 510) and 7 made up
        self.assertLess(len(by(single, "flag", "C7")), len(want))
        self.assertEqual(len(by(single, "ev_row")), 4)                       # the list still shows the latest four
        self.assertEqual(len(by(both, "ev_row")), 8)


class TestPlayback(unittest.TestCase):
    def test_the_schedule(self):
        one_x, slow = {"ms": 10, "label": "1× recorded"}, {"ms": 200, "label": "0.05×"}
        self.assertEqual(OUT["demo"]["steps"], [
            {"hold": 0, "ms": 2000, "label": "Title card", "card": "Same controller. One difference: the log device is slow."},
            dict(one_x, **{"from": 0, "to": 500}), dict(slow, **{"from": 500, "to": 510}), {"hold": 510, "ms": 2000, "label": "Hold"},
            dict(slow, **{"from": 510, "to": 520}), dict(one_x, **{"from": 520, "to": 700})])
        self.assertEqual(OUT["demo"]["total"], 14800)

    def test_the_cycle_at_every_millisecond(self):
        ticks, paces, cards = OUT["demo"]["ticks"], OUT["demo"]["paces"], OUT["demo"]["cards"]
        self.assertEqual((len(ticks), len(paces), len(cards)), (15301, 15301, 15301))
        self.assertEqual([(ms, got, expected_tick(ms)) for ms, got in enumerate(ticks) if got != expected_tick(ms)][:5], [])
        self.assertEqual([(ms, got, expected_pace(ms)) for ms, got in enumerate(paces) if got != expected_pace(ms)][:5], [])
        self.assertEqual([ms for ms, c in enumerate(cards) if c != (1 if ms < 2000 else 0)][:5], [])   # the card: the first 2 s only
        self.assertTrue(all(b - a in (0, 1) for a, b in zip(ticks, ticks[1:])))      # never back, never a skipped cycle
        self.assertEqual(set(ticks[:2000]), {0})                                     # the title card never advances the cycle
        self.assertEqual(set(ticks[9000:11000]), {510})                              # nor does the hold
        self.assertEqual((ticks.count(0), ticks.count(510)), (2010, 2200))
        self.assertEqual({ticks.count(k) for k in list(range(500, 510)) + list(range(511, 520))}, {200})
        self.assertEqual({ticks.count(k) for k in list(range(1, 500)) + list(range(520, 700))}, {10})
        self.assertEqual(OUT["demo"]["half"], [499, 500, 0])

    def test_the_d_key_through_an_uneven_animation_frame_clock(self):
        rec = OUT["demo_key"]
        self.assertEqual(rec["threw"], "")
        frames = rec["frames"]
        self.assertGreater(len(frames), 200)
        for ms, tick, mode, view, playing, demo, card, label, clock, card_label, drawn in frames[:-1]:
            self.assertEqual(tick, expected_tick(ms), ms)
            self.assertEqual((mode, view, playing, demo, label), ("C7", "replay", 1, 1, 1), ms)       # "Demo sequence" stays visible
            self.assertEqual((card, drawn, card_label), (1, 1, "TITLE CARD") if ms < 2000 else (0, 0, None), ms)
            self.assertEqual(clock, "Cycle %d" % tick, ms)
        self.assertGreater(len([f for f in frames if f[0] < 2000]), 20)
        self.assertEqual({f[1] for f in frames if f[0] < 2000}, {0})
        self.assertEqual({f[1] for f in frames if 9000 <= f[0] < 11000}, {510})
        self.assertEqual(frames[-1][1:6], [700, "C7", "results", 0, 0])              # the end of playback: Results
        self.assertEqual((rec["end"]["view"], rec["end"]["stage"], rec["pending"]), ("results", "v-results", 0))

    def test_the_title_card_exists_only_in_the_demo(self):
        card = OUT["card"]["list"]
        self.assertEqual(one(card, "card_label")["s"], "TITLE CARD")
        self.assertEqual((one(card, "card_text")["size"], one(card, "card")["reg"]), (56, "upper"))
        self.assertFalse(any(it["reg"] in ("caption", "scene_phys", "events", "readouts") for it in card))
        for mode, k, items in sampled_frames():
            if mode != "card":
                self.assertEqual(by(items, "card_text") + by(items, "card_label") + by(items, "demo_label"), [], (mode, k))
        self.assertEqual((OUT["controls"]["opening"]["card"], OUT["controls"]["opening"]["demo_label"]), (None, None))

    def test_the_evidence_key_never_moves_the_clock(self):
        rec = OUT["evidence_key"]
        self.assertEqual(rec["threw"], "")
        self.assertEqual(rec["before"], [expected_tick(499 * 16), 1])
        self.assertEqual(rec["after"], rec["before"])
        self.assertEqual(rec["stage"], ["v-single ev", "v-single"])
        self.assertEqual(rec["frames"], [[8000, expected_tick(8000)]])

    def test_the_opening_play_pause_speeds_scrubber_keys_and_results(self):
        rec = OUT["controls"]
        self.assertEqual(rec["threw"], "")
        self.assertEqual((rec["opening"]["tick"], rec["opening"]["playtext"]), (510, "Replay from start"))
        self.assertEqual(rec["play"], [[ms, ms // 10, "on||"] for ms in (0, 25, 50, 75, 100, 125)])   # from the first cycle
        self.assertEqual((rec["paused"]["tick"], rec["paused"]["play"], rec["paused"]["playtext"]), (12, 0, "Play"))
        self.assertEqual(rec["after_pause"], 12)                     # a frame that arrives after the pause moves nothing
        self.assertEqual(rec["slow"], [[ms, 12 + ms // 200, "||on"] for ms in (0, 150, 300, 450, 600, 750)])
        self.assertEqual(rec["switched"], 15)
        self.assertEqual(rec["quarter"], [[ms, 15 + ms // 40] for ms in (0, 100, 200, 300, 400)])
        self.assertEqual(rec["scrub"], [333, 0, "#row=C7&cycle=333"])
        self.assertEqual((rec["arrows"], rec["shift"], rec["end_key"], rec["home_key"]), (334, 344, [700, "replay"], 0))
        self.assertEqual((rec["key6"], rec["keyb"], rec["key7"], rec["keyf"]), ("C6", "both", "C7", 510))
        self.assertEqual(rec["tab_both"], ["both", {"tab-0": "", "tab-1": "", "tab-both": "on"}])
        self.assertEqual(rec["tab_1"], ["C6", {"tab-0": "", "tab-1": "on", "tab-both": ""}])
        self.assertEqual((rec["allev"], rec["closed"], rec["evbtn"]), ("v-single ev", "v-single", "v-single ev"))
        self.assertEqual((rec["results_btn"]["view"], rec["results_btn"]["stage"], rec["results_btn"]["clock"]),
                         ("results", "v-results", "Run endpoints"))
        self.assertEqual((rec["leave_results"]["view"], rec["leave_results"]["mode"], rec["leave_results"]["tick"]),
                         ("replay", "both", 509))                   # scrubbing leaves Results for Both at the chosen cycle
        self.assertEqual(rec["to_end"], [[0, 697, "replay", 1], [20, 699, "replay", 1], [40, 700, "results", 0]])
        self.assertEqual((rec["at_end"]["view"], rec["at_end_hash"]), ("results", "#row=C7&cycle=700&view=results"))
        self.assertEqual((rec["replay"]["tick"], rec["replay"]["view"], rec["replay"]["play"]), (0, "replay", 1))


def expected_tick(ms):
    """Addition 4 and R78 item 5, written out: a 2 s title card on the first cycle, 1x to 500, 0.05x to 520 with 2 s
    on 510, 1x to the end."""
    ms -= 2000
    if ms < 0:
        return 0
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
    ms -= 2000
    return "Title card" if ms < 0 else "1× recorded" if ms < 5000 else "0.05×" if ms < 7000 else "Hold" if ms < 9000 else \
        "0.05×" if ms < 11000 else "1× recorded" if ms < 12800 else ""


if __name__ == "__main__":
    unittest.main()
