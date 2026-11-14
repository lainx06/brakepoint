#!/usr/bin/env python3
"""The hero page (T-05 scope 3; rulings R67, R68, R70, R78's time rule, marker logic and comparison wording, and
R81: the look of docs/design/hero-design.md with the lead's amendments): one self-contained HTML file that replays,
for one or two rows of one recorded lab run and on one clock,

  - the scene, drawn from the plant trace simd recorded: the robot, the person, the gap between them, the lidar's
    reported range, and a "brake by here" marker placed and switched only from the frozen checker's K2 report;
  - the story in time order: a caption, the checker's latest finding and an event list, each from its own cycle on;
  - the QNX kernel trace: what the controller's control thread was doing, from the kernel trace as host/ktrace.py
    aligned it to simd's ticks;
  - controls (play, three speeds, a scrubber, the recorded cycle and its simulated seconds), a demo sequence, a
    Results view of the whole runs and an evidence panel.

A viewer reads "cycle" (CONTEXT version 3, section 4): one cycle is one 10 ms simd tick. The checker's own
sentences keep its word and are shown only in the evidence panel.

  hero_page.py --run RUN_DIR --rows C7,C6 --verdicts DIR --timeline DIR --out FILE [--checker-label TEXT]

Inputs, all committed evidence: RUN_DIR (serial.log, ktrace.txt, env.txt), DIR/<row>.json (checker/check.py's
reports), DIR/<row>.align.json and <row>.crosscheck.txt (host/ktrace.py's outputs), DIR/decode.txt.

The time rule (R78): at displayed cycle k the replay draws what was recorded up to the end of cycle k and nothing
recorded later; Results and the evidence panel are the whole-run views. Everything that decides when a thing appears is worked out here, from the records, and written into
the page's data block as a tick; the page's script only looks it up. The page computes no verdict and holds no
checker rule. The kernel lane of a row is drawn only if that row's trace is complete and its cross-check says AGREE
(R67, R72); otherwise its place holds an INCONCLUSIVE notice with the reason.

The file needs no network, no font and no library; it holds no clock value and no absolute path, so the same
inputs give the same bytes. Standard library only; it imports host/evidence.py's marker parser and nothing of the
simulator or the checker.
Exit 0: written; 2: bad arguments or inputs that do not belong together (nothing is written).
"""

import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402

# What a lane interval is drawn as (spec section 4, amendment A5). "No trace coverage" is the part of the run outside
# the lane's first and last interval.
CLASSES = ["run", "logwait", "sleep", "brief"]
RULE_TITLES = {"K1": "No contact", "K2": "Stops within the envelope", "K3": "Fault stop", "K4": "Progress"}
RULE_BROKEN = {"K1": "No-contact rule broken", "K2": "Stopping-distance rule broken", "K3": "Fault-stop rule broken",
               "K4": "Progress rule broken"}
MUTATIONS = {"logblock": "a controller broken on purpose", "buggy-fast": "a controller broken on purpose"}
# The page's colours: the token table of docs/design/hero-design.md section 2, and amendment A8's lane-line colour.
# Nothing else. tests/host/test_hero_page.py recomputes every ratio the table states.
PALETTE = {"canvas": "#090e13", "surface": "#111b24", "primary": "#f4f7fa", "secondary": "#b9c9d6", "cyan": "#67d5ff",
           "coral": "#ff9b8a", "green": "#9ce6b3", "amber": "#ffd680", "line": "#8ea5b7", "scenery": "#24333f",
           "lane": "#6b5e2e"}
TEXT_TOKENS = ("primary", "secondary", "cyan", "coral", "green", "amber")
# every text-on-background pair the page may use; each must reach 7:1
TEXT_PAIRS = [(fg, bg) for fg in TEXT_TOKENS for bg in ("canvas", "surface")] + \
    [("canvas", fill) for fill in ("primary", "cyan", "coral", "green", "amber")]
VERDICT_TOKEN = {"FAIL": "coral", "PASS": "green", "INCONCLUSIVE": "amber"}
FONT_SIZES = (20, 22, 24, 28, 32, 40, 56, 72)     # R83: 22 (trace flags), 40 (stacked headline)
MIN_FONT_PX = 20
KEY_FONT_PX = 56
STAGE = (1920, 1080)
WINDOW_CYCLES = 30
# The spec's rectangles (section 3), x, y, width, height. The Results row has three columns of 592 px (Q81-1);
# rw_card_* are the spec's two wide cards, used when a verdict word would not fit a narrow card.
REGIONS = {
    "header": [48, 24, 1824, 56], "caption": [48, 104, 1208, 128], "checker": [1280, 104, 592, 128],
    "scene": [48, 248, 1208, 408], "scene_annot": [72, 256, 1160, 104], "scene_phys": [72, 368, 1160, 160],
    "scene_dist": [72, 544, 1160, 96], "readouts": [1280, 248, 592, 160], "events": [1280, 424, 592, 232],
    "trace": [48, 680, 1824, 272], "controls": [48, 968, 1824, 64], "footer": [48, 1040, 1824, 28],
    "b_caption": [48, 104, 1824, 96], "b_scene_0": [48, 216, 1000, 208], "b_read_0": [1072, 216, 280, 208],
    "b_scene_1": [48, 440, 1000, 208], "b_read_1": [1072, 440, 280, 208], "b_events": [1376, 216, 496, 432],
    "r_caption": [48, 104, 1824, 128], "r_card_0": [48, 248, 592, 408], "r_card_1": [664, 248, 592, 408],
    "r_chart": [1280, 248, 592, 408], "rw_card_0": [48, 248, 896, 408], "rw_card_1": [976, 248, 896, 408],
    "upper": [48, 104, 1824, 552]}
CLOSING = "Results apply to these recorded runs and checked rules."
SPEEDS = (("1× recorded", 1), ("0.25×", 4), ("0.05×", 20))
TITLE_CARD = "Same controller. One difference: the log device is slow."
# R82 P4: the Results endpoint scenes show the end of the aisle, from this far before the person to this far past
CLOSEUP_BEFORE_UM = 1500000
CLOSEUP_PAST_UM = 300000
CLOSEUP_CAPTION = "Close-up · last 1.5 m"
REPLY_BLOCKED = ("Waiting for a reply is what QNX calls REPLY-blocked: the controller sent a message and can't continue "
                 "until the log device answers.")
EVENT_ORDER = ["person", "sensor", "log_request", "log_reply", "k2_break", "slowing", "contact", "k1_break", "stopped"]
# per kind: the event list's fixed phrase (spec section 4), and the trace flag's compact label (None: no flag)
EVENT_WORDS = {"person": ("Person enters aisle", "Person enters"), "sensor": ("Sensor reports person", None),
               "log_request": ("Log requested; controller waits", "Log request"),
               "log_both": ("Log requested and answered", "Log request and reply"),
               "log_reply": ("Log reply received", "Log reply"), "k2_break": ("Checker: rule broken", "Rule broken"),
               "slowing": ("Braking begins", "Braking begins"), "contact": ("Contact recorded", "Contact"),
               "k1_break": ("Checker: rule broken", None), "stopped": ("Robot stopped", "Stopped")}


class Refused(Exception):
    """The inputs do not belong together or are not what their programs write."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except OSError:
        raise Refused("cannot read %s" % path)


def kv_fields(line):
    return dict(t.split("=", 1) for t in line.split(" ")[1:] if "=" in t)


def m2(um):
    """A length in um (or a speed in um/s) in metres with two decimals, rounded half up in whole numbers. The page's
    script holds the same rule, so both always print the same digits."""
    c = (um + 5000) // 10000
    return "%d.%02d" % (c // 100, c % 100)


def cycles_word(n):
    return "1 cycle" if n == 1 else "%d cycles" % n


def wait_words(n, tick_ns):
    """'8 cycles · 80 ms of simulated time'; the milliseconds only when they are a whole number."""
    ns = n * tick_ns
    return cycles_word(n) + (" · %d ms of simulated time" % (ns // 1000000) if ns % 1000000 == 0 else "")


def worst(rules):
    """The worst of a row's rule verdicts, for the Results card: FAIL, else INCONCLUSIVE, else PASS."""
    words = [r["verdict"] for r in rules if r["verdict"] is not None]
    for w in ("FAIL", "INCONCLUSIVE", "PASS"):
        if w in words:
            return w
    return "INCONCLUSIVE"


def chain_lines(rule):
    """The checker's evidence chain of a FAIL, as short lines; every number is the report's own."""
    c = rule["chain"]
    a, s = c["last_accept"], c["state"]
    out = ["Rule %s (%s) broke at cycle %d." % (rule["rule"], RULE_TITLES[rule["rule"]], c["tick"]),
           "Last command accepted before that: %s." % (
               "none" if a is None else "cycle %d, %d mm/s" % (a["tick"], a["velocity_mm_s"])),
           "The robot then: front at %d mm, %d mm/s, lidar reporting %d mm." % (
               s["x_um"] // 1000, s["v_um_s"] // 1000, s["range_reported_mm"]),
           "Braking started: %s." % ("never" if c["braking_start_tick"] is None else "cycle %d" % c["braking_start_tick"])]
    if c["pending_log_writes"]:
        out.append("Log write waiting for its reply at that cycle: %s (listed by the checker as a fact, not as the "
                   "cause)." % "; ".join(
                       "%d bytes, accepted at cycle %d, %s" % (g["bytes"], g["tick"],
                                                               "never replied" if g["done_tick"] is None else
                                                               "%s at cycle %d" % (g["outcome"], g["done_tick"]))
                       for g in c["pending_log_writes"]))
    else:
        out.append("No log write was waiting for its reply at that cycle.")
    return out


def slowing_tick(v, contact, after):
    """The first cycle after `after` at which the recorded speed is lower than the cycle before; the stop the plant
    itself makes in the cycle after a contact is not counted. From the plant trace only (R78: a PASS report holds
    no braking tick). None: never."""
    return next((k for k in range(after + 1, len(v))
                 if abs(v[k]) < abs(v[k - 1]) and (contact is None or k - 1 < contact)), None)


def load_row(run_dir, row, verdict_dir, timeline_dir, log, serial_sha, ktrace_txt):
    """Everything the page shows of one row, as plain numbers and strings."""
    simd, runner = log.sections.get("simd." + row), log.sections.get("runner." + row)
    for name, sec in (("simd." + row, simd), ("runner." + row, runner)):
        if sec is None or log.section_problems(name) or not sec["ended"] or sec["rc"] != 0:
            raise Refused("section %s is missing, not clean or did not end with rc=0" % name)
    try:
        verdict = json.loads(read(os.path.join(verdict_dir, row + ".json")).decode("utf-8"))
        scen = kv_fields(simd["lines"][0])
        trace = [l.split(" ") for l in simd["lines"] if l.startswith("TRACE ")]
        total = int(scen["ticks_total"])
        out = {"row": row, "ticks": total, "tick_ns": int(scen["tick_ns"]), "person_um": int(scen["person_x_mm"]) * 1000,
               "appear": None if scen["person_appear_tick"] == "none" else int(scen["person_appear_tick"]),
               "robot_um": int(scen["robot_length_mm"]) * 1000, "log_latency": int(scen["log_latency_ticks"]),
               "lidar_latency": int(scen["lidar_latency_ticks"]), "lidar_max_um": int(scen["lidar_max_mm"]) * 1000,
               "scenario": scen["file"], "x": [int(f[2]) for f in trace], "v": [int(f[3]) for f in trace],
               # A1: the lidar's reported range and whether a reading exists, per cycle, as simd recorded them
               "rr": [int(f[7]) * 1000 for f in trace], "rv": [int(f[9]) for f in trace],
               "logs": [], "contact": None, "first_accept": None}
        seen = [int(f[1]) for f in trace if f[10] == "1"]
        for l in simd["lines"]:
            f = l.split(" ")
            if f[0] == "LOG":
                out["logs"].append([int(f[1]), int(f[2]), f[3], None if f[4] == "none" else int(f[4])])
            elif f[0] == "CONTACT":
                out["contact"] = int(f[1])
            elif f[0] == "ACCEPT" and out["first_accept"] is None:
                out["first_accept"] = int(f[1])
        run_line = kv_fields([l for l in runner["lines"] if l.startswith("RUN ")][0])
        out["controller"] = run_line["controller"]
    except (KeyError, ValueError, IndexError):
        raise Refused("the run's sections or the verdict file of row %s are not as documented" % row)
    if [int(f[1]) for f in trace] != list(range(total + 1)):
        raise Refused("simd.%s does not hold ticks 0 .. %d once each" % (row, total))
    if (seen[0] if seen else None) != out["appear"]:
        raise Refused("simd.%s: the person flag of the TRACE lines does not start at the scenario's tick" % row)
    if verdict.get("run") != os.path.basename(os.path.normpath(run_dir)) or verdict.get("row") != row or \
            verdict.get("evidence", {}).get("serial_log_sha256") != serial_sha or \
            verdict.get("identity", {}).get("controller") != out["controller"]:
        raise Refused("the verdict file of row %s is not about this run's serial.log" % row)
    out["mutation"] = MUTATIONS.get(out["controller"])
    out["name"] = "Slow log" if out["log_latency"] > 0 else "Normal log"
    out["label"] = "%s · %s" % (out["name"], row)
    out["intro"] = ("Every log write is answered %s later." % cycles_word(out["log_latency"])
                    if out["log_latency"] > 0 else "Every log write is answered in the same cycle.")
    out["rules"] = [{"rule": r["rule"], "title": RULE_TITLES[r["rule"]], "verdict": r["verdict"],
                     "sentence": r["sentence"]} for r in verdict["rules"]]
    out["worst"] = worst(out["rules"])
    out["timing"] = verdict["timing"]
    out["assumptions"] = [[a["name"], a["value"]] for a in verdict["assumptions"]]
    by_rule = {r["rule"]: r for r in verdict["rules"]}
    k1, k2 = by_rule.get("K1"), by_rule.get("K2")
    failed = sorted((r for r in verdict["rules"] if r["verdict"] == "FAIL" and r["chain"] is not None),
                    key=lambda r: r["chain"]["tick"])
    head = failed[0] if failed else None
    out["headline"] = (head or k2 or verdict["rules"][0])["rule"]
    out["chain"] = chain_lines(head) if head else []
    out["jump"], out["jump_what"], out["line_um"], out["line_tick"] = None, None, None, None
    if head is not None:
        out["jump"], out["jump_what"] = head["chain"]["tick"], "the cycle rule %s broke" % head["rule"]
    # R70 Q9, R78 item 7: the brake-by point, fixed, from the checker's K2 numbers (never recomputed from the rule)
    if k2 is not None and k2["verdict"] == "FAIL":
        f = k2["facts"]
        out["line_um"] = out["person_um"] - (f["first_break_gap_um"] + f["first_break_shortfall_um"])
        out["line_tick"] = f["first_break_tick"]
    elif k2 is not None and k2["verdict"] == "PASS":
        f = k2["facts"]
        out["line_tick"] = f["smallest_slack_tick"]
        out["line_um"] = out["x"][out["line_tick"]] + f["smallest_slack_um"]
        if out["jump"] is None:
            out["jump"], out["jump_what"] = out["line_tick"], "the cycle the robot had the least distance in hand"
    out["line_v"] = None if out["line_tick"] is None else out["v"][out["line_tick"]]
    out["marker"] = None
    if out["line_um"] is not None:
        # Q78-2: drawn from the cycle K2 starts judging, while the recorded speed is the marker's speed, and from
        # the cycle it is passed (the checker's first break); the page's script applies exactly this.
        out["marker"] = {"x_um": out["line_um"], "v_um_s": out["line_v"], "from": k2["facts"]["first_report_tick"],
                         "passed": k2["facts"].get("first_break_tick"),
                         "label": "Brake by here · %s m/s" % m2(out["line_v"])}
    out["slow"] = None
    if k2 is not None and k2["verdict"] in ("PASS", "FAIL"):
        own = slowing_tick(out["v"], out["contact"], k2["facts"]["first_report_tick"])
        said = k2["facts"].get("braking_start_tick") if k2["verdict"] == "FAIL" else None
        if k2["verdict"] == "FAIL" and said != own:
            raise Refused("row %s: the checker's braking tick (%s) is not the first slower tick of the plant trace "
                          "(%s)" % (row, said, own))
        if own is not None:
            out["slow"] = {"tick": own, "source": "checker" if said is not None else "recorded speed"}
    moved = next((k for k in range(total + 1) if out["v"][k] != 0), None)
    out["moved"] = moved
    out["stopped"] = None if moved is None else next((k for k in range(moved + 1, total + 1) if out["v"][k] == 0), None)
    out["kernel"] = load_kernel(row, out, timeline_dir, serial_sha, ktrace_txt)
    out["events"] = build_events(out, verdict["rules"], k2)
    out["captions"] = build_captions(out, k2)
    out["callouts"] = build_callouts(failed)
    out["result"] = result_card(out, k1, k2)
    return out, scen, run_line


def build_events(out, rules, k2):
    """The row's events in time order (spec section 4, "Event list" and "Trace event flags"): a stable id, the cycle,
    the kind, the list's fixed phrase, the flag's compact label (None: listed only), the full wording for the
    evidence panel and its source. Log events only when the kernel lane may be shown (R67)."""
    ev = []

    def add(tick, kind, detail, source, words=None, checker=False):
        text, flag = EVENT_WORDS[words or kind]
        ev.append({"tick": tick, "kind": kind, "text": text, "flag": None if flag is None else "%s · %d" % (flag, tick),
                   "detail": detail, "source": source, "checker": checker})

    if out["appear"] is not None:
        add(out["appear"], "person", "A person is in the aisle from this cycle, %s m from the robot's front." % m2(
            out["person_um"] - out["x"][out["appear"]]), "plant trace recorded by simd (person flag)")
    if k2 is not None and k2["verdict"] in ("PASS", "FAIL"):
        r = k2["facts"]["first_report_tick"]
        add(r, "sensor", "The lidar's reading first tells of the person: %s m." % m2(out["rr"][r]),
            "plant trace recorded by simd (reported range); the checker's first-report cycle")
    if out["kernel"]["ok"]:
        for accept, reply, size in out["kernel"]["sends"]:
            src = "kernel trace and simd's LOG line (they agree)"
            if reply == accept:
                add(accept, "log_request", "The control thread writes %d bytes to the log device; the reply comes in "
                    "the same cycle." % size, src, "log_both")
            else:
                add(accept, "log_request", "The control thread writes %d bytes to the log device and waits for the "
                    "reply." % size, src)
                add(reply, "log_reply", "The log device replies: the control thread waited %s." % wait_words(
                    reply - accept, out["tick_ns"]), src)
    for r in rules:
        if r["verdict"] != "FAIL" or r["chain"] is None or r["rule"] not in ("K1", "K2"):
            continue
        if r["rule"] == "K2":
            f = r["facts"]
            add(f["first_break_tick"], "k2_break", "K2: %s m short at %s m/s" % (
                m2(f["first_break_shortfall_um"]), m2(r["chain"]["state"]["v_um_s"])), "the checker's report", None, True)
        elif r["facts"]["contact_tick"] == out["contact"]:
            add(out["contact"], "k1_break", "K1: reached the person at %s m/s" % m2(r["facts"]["v_um_s"]),
                "the checker's report", None, True)
    if out["slow"] is not None:
        add(out["slow"]["tick"], "slowing", "The recorded speed is lower than the cycle before, for the first time "
            "after the lidar's first report.", "the checker's braking cycle" if out["slow"]["source"] == "checker" else
            "from the recorded speed (a report without a broken rule holds no braking cycle)")
    if out["contact"] is not None:
        add(out["contact"], "contact", "simd records contact: the robot's front at %s m, the person at %s m." % (
            m2(out["x"][out["contact"]]), m2(out["person_um"])), "plant trace recorded by simd (CONTACT line)")
    if out["stopped"] is not None:
        add(out["stopped"], "stopped", "The recorded speed is 0 for the first time after the robot moved.",
            "plant trace recorded by simd (speed)")
    ev.sort(key=lambda e: (e["tick"], EVENT_ORDER.index(e["kind"])))
    for i, e in enumerate(ev):
        e["id"] = "%s-e%d" % (out["row"], i + 1)
    return ev


def caption_at(out, k2, k):
    """The caption of cycle k (spec section 4 and 5): the spec's priority, each statement only on its records."""
    v, contact, slow = out["v"][k], out["contact"], out["slow"]
    held = [b for b in out["kernel"].get("blocks", []) if b["accept"] <= k < b["reply"]]
    replied = [b for b in out["kernel"].get("blocks", []) if b["reply"] == k]
    if contact is not None and k == contact:
        return ["The robot makes contact.", "It reaches the person at %s m/s." % m2(abs(v))]
    if out["moved"] is not None and k > out["moved"] and v == 0:
        if contact is None or k < contact:
            gap = out["person_um"] - out["x"][k]
            if out["appear"] is not None and k >= out["appear"] and gap > 0:
                return ["The robot stops before the person.", "It stands %s m from the person." % m2(gap)]
            return ["The robot stops.", "Its recorded speed is 0."]
        return ["The robot stops.", "It stands at the person, after the contact at cycle %d." % contact]
    if slow is not None and k >= slow["tick"]:
        late = k2 is not None and k2["verdict"] == "FAIL" and k2["facts"]["first_break_tick"] <= slow["tick"]
        if late:
            return ["Braking starts too late.", "The stopping-distance rule was already broken at cycle %d." %
                    k2["facts"]["first_break_tick"]]
        return ["The robot begins braking.", "Its recorded speed drops from cycle %d." % slow["tick"]]
    if held:
        return ["A log reply stalls the controller.", "The robot keeps moving while the controller waits." if v != 0
                else "The controller waits for the log device before its first command."]
    if replied:
        return ["The log reply arrives.", "The controller waited %s." % replied[0]["label"]]
    if out["appear"] is not None and k >= out["appear"]:
        return ["A person enters the aisle.", "The person stands in the robot's path."]
    if v != 0:
        return ["The robot approaches.", "It drives down the aisle."]
    return ["The run begins.", out["intro"]]


def build_captions(out, k2):
    """[from cycle, headline, explanation] at every cycle the caption changes."""
    seg = []
    for k in range(out["ticks"] + 1):
        c = caption_at(out, k2, k)
        if not seg or seg[-1][1:] != c:
            seg.append([k] + c)
    return seg


def build_callouts(failed):
    """The checker callout: [from cycle, label, message, alert]. Neutral until the checker's first finding; it never
    states a whole-run verdict."""
    seg = [[0, "CHECKER", "Checking recorded motion", False]]
    for r in failed:
        seg.append([r["chain"]["tick"], "CHECKER · CYCLE %d" % r["chain"]["tick"], RULE_BROKEN[r["rule"]], True])
    return seg


def result_card(out, k1, k2):
    """The Results card of a row (spec section 3, Q81-8): the checker's worst verdict, two metrics with the same
    definitions for every row, and up to three rows that end with the row's own endpoint."""
    after = [k for k in range(out["ticks"] + 1) if out["appear"] is not None and k >= out["appear"]]
    if out["contact"] is not None:
        gap = {"text": "Contact · cycle %d" % out["contact"]}
    elif after:
        gap = {"value": m2(min(out["person_um"] - out["x"][k] for k in after))}
    else:
        gap = {"text": "Not recorded"}
    if k1 is not None and k1["verdict"] == "FAIL":
        speed = {"value": m2(k1["facts"]["v_um_s"])}
    elif k1 is not None and k1["verdict"] == "PASS" and out["contact"] is None:
        speed = {"text": "No contact"}
    else:
        speed = {"text": "Not recorded"}
    rows = []
    first = next((e for e in out["events"] if e["kind"] in ("k2_break", "slowing")), None)
    last = next((e for e in out["events"] if e["kind"] == "contact"), None) or \
        next((e for e in out["events"] if e["kind"] == "stopped"), None)
    for e in (first, last):
        if e is not None:
            rows.append("Cycle %d · %s" % (e["tick"], {"k2_break": "rule broken", "slowing": "braking begins",
                                                         "contact": "contact", "stopped": "stopped"}[e["kind"]]))
    rows.append("Cycle %d · recording ends" % out["ticks"])
    return {"word": out["worst"], "token": VERDICT_TOKEN[out["worst"]], "gap": gap, "speed": speed, "rows": rows}


def load_kernel(row, out, timeline_dir, serial_sha, ktrace_txt):
    """The row's kernel lane, or {"ok": False, "reason": ...}: drawn only for a complete trace whose cross-check
    says AGREE and whose every condition passed (R67, R72)."""
    report = read(os.path.join(timeline_dir, row + ".crosscheck.txt")).decode("utf-8")
    lines = report.split("\n")
    path = os.path.join(timeline_dir, row + ".align.json")
    problems = []
    if not any(l.startswith("trace: COMPLETE") for l in lines):
        problems.append(next((l for l in lines if l.startswith("trace: ")), "the report names no complete trace"))
    elif "crosscheck: AGREE" not in lines:
        problems.append("the kernel trace and simd's LOG lines do not agree (%s)" % next(
            (l for l in lines if l.startswith("crosscheck: ")), "no cross-check result"))
    elif not any(l.startswith("A2 PASS") for l in lines) or any(re.match(r"A[24] (FAIL|INCONCLUSIVE)", l) for l in lines):
        problems.append("a condition of the trace check did not pass (%s)" % next(
            l for l in lines if re.match(r"A[24] ", l) and " PASS" not in l[:8]))
    if problems or not os.path.exists(path):
        return {"ok": False, "reason": problems[0] if problems else "the row has no alignment file", "sha": {}}
    try:
        al = json.loads(read(path).decode("utf-8"))
        text_sha = next(l for l in lines if l.startswith("decoded text sha256: ")).split(": ")[1]
        if al["row"] != row or al["crosscheck"] != "AGREE" or al["serial_log_sha256"] != serial_sha or \
                al["text_sha256"] != text_sha or al["ticks_total"] != out["ticks"] or \
                al["controller"] != out["controller"] or al["logs"] != [
                    {"tick": g[0], "bytes": g[1], "outcome": g[2], "done_tick": g[3]} for g in out["logs"]]:
            raise Refused("the alignment file of row %s is not about this run, this trace or these LOG lines" % row)
        got = [w for w in al["writes"] if w["recv_tick"] is not None]
        own = [w for w in got if w["tid"] == 1]          # the control thread's log writes that simd received
        spans = [(w["send"][0] * 1000 + w["send"][1], w["exit"][0] * 1000 + w["exit"][1]) for w in own]

        def control_class(a, b, state):
            if state == "running":
                return 0
            if state == "sleep":
                return 2
            if state in ("reply", "send") and any(s <= a and b <= e for s, e in spans):
                return 1                                  # inside one of its own log writes: waiting for log reply
            return 3                                      # A5: brief waits, never drawn as running

        iv = [[i[0] * 1000 + i[1], i[2] * 1000 + i[3], i[4]] for i in al["lanes"]["control"]]
        lanes = {"control": [[a, b, control_class(a, b, state)] for a, b, state in iv]}
        cover = {"control": [iv[0][0], iv[-1][1]]}
        blocks = [{"from": s, "to": e, "bytes": w["bytes"], "accept": w["recv_tick"], "reply": w["reply_tick"],
                   "label": wait_words(w["reply_tick"] - w["recv_tick"], out["tick_ns"])}
                  for w, (s, e) in zip(own, spans) if w["reply_tick"] - w["recv_tick"] >= 1]
        kline = dict(t.split("=", 1) for t in next(l for l in ktrace_txt.split("\n") if l.startswith("row=%s " % row))
                     .split(" "))
        return {"ok": True, "reason": "", "lanes": lanes, "cover": cover, "blocks": blocks, "path": al["log_path"],
                "sends": [[w["recv_tick"], w["reply_tick"], w["bytes"]] for w in own],
                "writes": [[w["tid"], w["bytes"], w["recv_tick"], w["reply_tick"]] for w in got],
                "tolerated": al["tolerated_sends"],
                "brief_states": sorted({state for a, b, state in iv if control_class(a, b, state) == 3}),
                "notes": [l for l in lines if l.startswith(("A2 ", "A4 ", "tolerated sends", "send not delivered"))],
                "sha": {"kev": kline["dump_sha256"], "decoded_text": text_sha, "tracelogger": kline["tracelogger_sha256"]}}
    except (KeyError, ValueError, IndexError, StopIteration, TypeError):
        raise Refused("the alignment file or the trace report of row %s is not what host/ktrace.py writes" % row)


def comparison(rows, scens, runs):
    """R78 item 8: the comparison wording, only where the records confirm it (plan section 14.1). None unless there
    are two rows whose scenarios differ in the log device's delay alone, run with the same controller and
    simulator files, each with a control-thread log write before a recorded braking cycle."""
    if len(rows) != 2 or not all(r["kernel"]["ok"] and r["slow"] is not None for r in rows):
        return None
    skip = ("sha256", "file", "name", "mode")
    a, b = ({k: v for k, v in s.items() if k not in skip} for s in scens)
    if set(a) != set(b) or {k for k in a if a[k] != b[k]} != {"log_latency_ticks"}:
        return None
    if any(runs[0].get(k) != runs[1].get(k) for k in ("controller", "controller_sha256", "simd_sha256", "fault",
                                                      "at_tick", "args")):
        return None
    clauses = []
    for r in rows:
        before = [s for s in r["kernel"]["sends"] if s[0] <= r["slow"]["tick"]]
        if not before:
            return None
        n = r["slow"]["tick"] - before[-1][0]
        clauses.append({"row": r["row"], "tick": r["slow"]["tick"],
                        "short": "%s: braking starts %s after the log write." % (r["name"], cycles_word(n)),
                        "text": "%s: log line sent %s m from the person; braking starts %s after the log write "
                                "(cycle %d%s)" % (r["label"], m2(r["person_um"] - r["x"][before[-1][0]]), cycles_word(n),
                                                  r["slow"]["tick"], "" if r["slow"]["source"] == "checker" else
                                                  ", from the recorded speed")})
    return {"head": "Same controller. Only the log device differs.",
            "intro": "One recorded scenario, run twice: the log device answers in the same cycle, or %s later." %
                     cycles_word(max(r["log_latency"] for r in rows)),
            "same": "Same controller, same scenario; only the log device's delay differs: %s." % ", ".join(
                "%s %s" % (r["label"], cycles_word(r["log_latency"])) for r in rows), "clauses": clauses}


def demo_steps(row, speeds, compare):
    """R78 item 5 and R81 addition 4: a 2 s title card that holds the first cycle (only when the comparison holds),
    then recorded speed up to 10 cycles before the cycle the checker names, 0.05x through the 20 cycles around it
    with a 2 s hold on it, then recorded speed to the end (C7: 0-500, 500-520, hold on 510)."""
    fast, slow, k, end = speeds[0], speeds[-1], row["jump"], row["ticks"]
    card = [{"hold": 0, "ms": 2000, "label": "Title card", "card": TITLE_CARD}] if compare is not None else []
    if k is None:
        return card + [{"from": 0, "to": end, "ms": fast["ms"], "label": fast["label"]}]
    a, b = max(k - 10, 0), min(k + 10, end)
    return card + [{"from": 0, "to": a, "ms": fast["ms"], "label": fast["label"]},
                   {"from": a, "to": k, "ms": slow["ms"], "label": slow["label"]},
                   {"hold": k, "ms": 2000, "label": "Hold"},
                   {"from": k, "to": b, "ms": slow["ms"], "label": slow["label"]},
                   {"from": b, "to": end, "ms": fast["ms"], "label": fast["label"]}]


def results_view(rows, compare):
    """What the Results view needs beyond the cards: its headline (the comparison statement only when the checker's
    results establish it), the common trace window (the decisive log, rule and braking events of every row, two
    cycles of context, one scale of at least WINDOW_CYCLES), the speed chart's cycle range, and the one close-up
    projection of the endpoint scenes (R82 P4; None unless every row has the person at one common position)."""
    decisive = [e["tick"] for r in rows for e in r["events"] if e["kind"] in ("k2_break", "slowing") or
                (e["kind"] in ("log_request", "log_reply") and r["slow"] is not None and
                 r["slow"]["tick"] - 20 <= e["tick"] <= r["slow"]["tick"])]
    end = rows[0]["ticks"]
    a = max(min(decisive) - 2, 0) if decisive else 0
    span = max(WINDOW_CYCLES, (max(decisive) + 2 - a) if decisive else WINDOW_CYCLES)
    stops = [r["stopped"] if r["stopped"] is not None else end for r in rows]
    words = sorted(r["worst"] for r in rows)
    two = compare is not None and words == ["FAIL", "PASS"]
    persons = {r["person_um"] for r in rows}
    closeup = None
    if len(persons) == 1 and all(r["appear"] is not None for r in rows):
        closeup = {"left_um": min(persons) - CLOSEUP_BEFORE_UM, "right_um": min(persons) + CLOSEUP_PAST_UM,
                   "caption": CLOSEUP_CAPTION}
    return {"head": "Two log devices. Two outcomes." if two else "Results of the recorded runs",
            "expl": "Judged from recorded motion. " + CLOSING, "window": [a, a + span],
            "chart": [max((min(decisive) if decisive else 0) - 20, 0), min(max(stops) + 20, end)],
            "wide": any(r["worst"] == "INCONCLUSIVE" for r in rows), "closeup": closeup}


def load(run_dir, rows, verdict_dir, timeline_dir, checker_label):
    serial = read(os.path.join(run_dir, "serial.log"))
    serial_sha = sha256(serial)
    log = evidence.parse(serial.decode("latin-1"), test_owner=evidence.LAB_TEST)
    env = evidence.kv(read(os.path.join(run_dir, "env.txt")).decode("latin-1"))
    ktrace_txt = read(os.path.join(run_dir, "ktrace.txt")).decode("latin-1")
    decode = read(os.path.join(timeline_dir, "decode.txt")).decode("latin-1")
    tp = re.search(r"(?m)^traceprinter_sha256=([0-9a-f]{64})$", decode)
    if not 1 <= len(rows) <= 2:
        raise Refused("the page shows one row, or two rows stacked (%d asked for)" % len(rows))
    loaded = [load_row(run_dir, r, verdict_dir, timeline_dir, log, serial_sha, ktrace_txt) for r in rows]
    out = [l[0] for l in loaded]
    if len({(r["ticks"], r["tick_ns"]) for r in out}) != 1:
        raise Refused("the rows do not share one clock (ticks_total and tick_ns must be equal)")
    tick_ns = out[0]["tick_ns"]
    if tick_ns % 1000000:
        raise Refused("the tick length (%d ns) is not a whole number of milliseconds: the page's speeds cannot be "
                      "stated" % tick_ns)
    speeds = [{"label": label, "ms": tick_ns // 1000000 * mult} for label, mult in SPEEDS]
    compare = comparison(out, [l[1] for l in loaded], [l[2] for l in loaded])
    # spec section 3: one projection for every row, from the union of the recorded positions, 0.5 m at each end,
    # at least 4.5 m
    lo = min(min(r["x"]) - r["robot_um"] for r in out) - 500000
    hi = max(max(max(r["x"]), r["person_um"] if r["appear"] is not None else max(r["x"])) for r in out) + 500000
    hi = max(hi, lo + 4500000)
    sdp = re.match(r"(\d+\.\d+)", env.get("sdp_version_owner", ""))
    data = {"format": 3, "run": os.path.basename(os.path.normpath(run_dir)), "classes": CLASSES,
            "checker": checker_label, "rows": out, "window": WINDOW_CYCLES, "closing": CLOSING, "speeds": speeds,
            "demo": {"row": out[0]["row"], "steps": demo_steps(out[0], speeds, compare)},
            "compare": compare, "results": results_view(out, compare), "regions": REGIONS,
            "reply_blocked": REPLY_BLOCKED, "geom": {"left_um": lo, "right_um": hi},
            "footer": "Recorded in emulation (QEMU, %s) · %s · %s" % (
                env["accelerator"].upper() if env.get("accelerator") else "Version not recorded",
                "QNX %s" % sdp.group(1) if sdp else "Version not recorded", checker_label or "Version not recorded"),
            "sources": {"serial_log": serial_sha, "manifest": sha256(read(os.path.join(run_dir, "deploy-manifest.txt"))),
                        "traceprinter": tp.group(1) if tp else "not recorded",
                        "qemu": env.get("qemu_version", "not recorded"), "accelerator": env.get("accelerator", "?"),
                        "sdp": env.get("sdp_version_owner", "not recorded")}}
    return data


# --- the page -------------------------------------------------------------------------------------------------------

CSS = """
:root{VARS}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:var(--canvas);color:var(--primary);overflow:hidden;
  font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif}
#stage{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0;background:var(--canvas);
  font-size:20px;line-height:28px;font-variant-numeric:tabular-nums}
#draw{position:absolute;left:0;top:0;width:1920px;height:1080px}
svg{display:block}
svg text{font-variant-numeric:tabular-nums}
.s20{font-size:20px}.s22{font-size:22px}.s24{font-size:24px}.s28{font-size:28px}.s32{font-size:32px}.s40{font-size:40px}
.s56{font-size:56px}.s72{font-size:72px}
.b{font-weight:700}.w600{font-weight:600}.w650{font-weight:650}
.m{font-family:ui-monospace,"SFMono-Regular",Consolas,"Liberation Mono",monospace}
button{position:absolute;margin:0;padding:0 8px;font-family:inherit;font-size:24px;font-weight:650;line-height:32px;
  color:var(--primary);background:var(--canvas);border:2px solid var(--line);border-radius:8px;cursor:pointer}
button.on{background:var(--primary);color:var(--canvas);border-color:var(--primary)}
button:focus-visible,#scrubwrap:focus-within{outline:4px solid var(--cyan);outline-offset:4px}
button:focus-visible{z-index:1}
#tab-0{left:1336px;top:24px;width:184px;height:56px;border-radius:8px 0 0 8px;border-right:0}
#tab-1{left:1520px;top:24px;width:216px;height:56px;border-radius:0;border-left:1px solid var(--line);border-right:0}
#tab-both{left:1736px;top:24px;width:136px;height:56px;border-radius:0 8px 8px 0;border-left:1px solid var(--line)}
#tab-0.on,#tab-1.on,#tab-both.on{border-color:var(--line)}
#play{left:48px;top:972px;width:112px;height:56px;padding:0 4px;background:var(--cyan);color:var(--canvas);
  border-color:var(--cyan)}
#play.two{font-size:20px;line-height:24px}
#sp-0{left:192px;top:972px;width:192px;height:56px}
#sp-1{left:396px;top:972px;width:88px;height:56px}
#sp-2{left:496px;top:972px;width:88px;height:56px}
#scrubwrap{position:absolute;left:604px;top:972px;width:660px;height:56px;border-radius:8px}
#scrub{position:absolute;left:0;top:0;width:660px;height:56px;margin:0;opacity:0;cursor:pointer}
#allev{height:40px;font-size:20px;line-height:28px}
.v-single #allev{left:1280px;top:616px;width:592px}
.v-both #allev{left:1376px;top:608px;width:496px}
.v-results #allev,.card #allev{display:none}
#evbtn{left:1712px;top:1040px;width:160px;height:28px;padding:0 4px;font-size:20px;line-height:24px}
#ev{display:none;position:absolute;left:48px;top:104px;width:1824px;height:552px;background:var(--surface);
  border:2px solid var(--line);border-radius:16px;padding:16px 24px;overflow:auto;font-size:24px;line-height:32px;
  color:var(--primary)}
#stage.ev #ev{display:block}
#close,#results{position:sticky;top:0;float:right;width:176px;height:56px;margin-left:16px}
#ev h2{font-size:28px;line-height:32px;margin:16px 0 8px}
#ev p,#ev ul,#ev ol{margin:8px 0}
#ev code{font-family:ui-monospace,"SFMono-Regular",Consolas,"Liberation Mono",monospace;font-size:20px;
  color:var(--secondary);word-break:break-all}
#ev td,#ev th{font-size:20px;line-height:28px;text-align:left;vertical-align:top;padding:2px 16px 2px 0;
  color:var(--secondary)}
#ev th{color:var(--primary)}
.FAIL{color:var(--coral)}.PASS{color:var(--green)}.INCONCLUSIVE{color:var(--amber)}
"""

JS = r"""
(function(){
"use strict";
var D=DATA,R=D.regions,G=D.geom,WIN=D.window,END=D.rows[0].ticks;
var S={view:"replay",mode:D.rows[0].row,tick:D.rows[0].jump===null?0:D.rows[0].jump,play:false,demo:false,fresh:true,
  speed:0,steps:null,t0:null,pace:"",card:"",ev:false,gen:0};
var KCOL={person:"amber",sensor:"amber",log_request:"cyan",log_reply:"cyan",k2_break:"coral",slowing:"primary",
  contact:"coral",k1_break:"coral",stopped:"green"};
function esc(s){return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");}
/* metres with two decimals from um, rounded half up in whole numbers: the generator's rule, digit for digit */
function m2(um){var c=Math.floor((um+5000)/10000),d=c%100;return Math.floor(c/100)+"."+(d<10?"0":"")+d;}
/* a value above 0 that would print as 0.00 is shown as below 0.01, never as zero */
function fmt(um){return um>0&&um<5000?"<0.01":m2(um);}
function rowOf(name){for(var i=0;i<D.rows.length;i++){if(D.rows[i].row===name){return D.rows[i];}}return D.rows[0];}
function rowsOf(mode){return mode==="both"?D.rows:[rowOf(mode)];}
function sxa(um,a,b){return a+(um-G.left_um)*(b-a)/(G.right_um-G.left_um);}
/* The width of a text is estimated: this page cannot measure a font. Per character, in em. */
function est(s,size,mono,bold){var w=0,i,c;s=String(s);
  if(mono){return s.length*0.61*size;}
  for(i=0;i<s.length;i++){c=s.charAt(i);
    if(c===" "){w+=0.30;}
    else if("iljtfrI.,:;'()|!·-".indexOf(c)>=0){w+=0.33;}
    else if(c>="0"&&c<="9"){w+=0.58;}
    else if("mwMW".indexOf(c)>=0){w+=0.90;}
    else if(c>="A"&&c<="Z"){w+=0.70;}
    else{w+=0.56;}}
  return w*size*(bold?1.06:1);}

/* playback: the displayed cycle is a function of the schedule and the elapsed milliseconds, nothing else */
function span(st){return st.hold!==undefined?st.ms:(st.to-st.from)*st.ms;}
function total(steps){var t=0;for(var i=0;i<steps.length;i++){t+=span(steps[i]);}return t;}
function stepAt(steps,ms){var t=Math.max(0,ms);for(var i=0;i<steps.length;i++){var d=span(steps[i]);if(t<d){return {i:i,t:t};}t-=d;}return null;}
function tickAt(steps,ms){var a=stepAt(steps,ms),st;
  if(a===null){st=steps[steps.length-1];return st.hold!==undefined?st.hold:st.to;}
  st=steps[a.i];return st.hold!==undefined?st.hold:st.from+Math.floor(a.t/st.ms);}
function paceAt(steps,ms){var a=stepAt(steps,ms);return a===null?"":steps[a.i].label;}
function cardAt(steps,ms){var a=stepAt(steps,ms);return a===null?"":(steps[a.i].card||"");}

/* what is known at cycle k: only what was recorded up to the end of cycle k */
function seg(list,k){var s=list[0],i;for(i=0;i<list.length;i++){if(list[i][0]<=k){s=list[i];}}return s;}
function rowFrame(r,k){
  var f={row:r.row,tick:k,x_um:r.x[k],v_um_s:r.v[k],speed:m2(Math.abs(r.v[k]))},i,mk=r.marker,c;
  f.person=r.appear!==null&&k>=r.appear;
  f.contact=r.contact!==null&&k>=r.contact;
  f.gap_um=f.person?r.person_um-r.x[k]:null;
  f.overlap=f.person&&f.gap_um<=0&&f.contact;
  f.gap=f.person?fmt(Math.abs(f.gap_um)):"";
  f.marker=null;
  if(mk&&k>=mk.from){var passed=mk.passed!==null&&k>=mk.passed;
    if(passed||r.v[k]===mk.v_um_s){f.marker={x_um:mk.x_um,passed:passed,label:mk.label};}}
  f.braking=r.slow!==null&&k>=r.slow.tick;
  f.lidar={valid:r.rv[k]===1,um:r.rr[k],text:"Lidar: no reading"};
  if(f.lidar.valid){f.lidar.text=r.rr[k]>=r.lidar_max_um?"Lidar: nothing in range (reads its "+m2(r.lidar_max_um)+" m maximum)":"Lidar reports "+m2(r.rr[k])+" m";}
  f.events=[];
  for(i=0;i<r.events.length;i++){if(r.events[i].tick<=k){f.events.push(i);}}
  c=seg(r.captions,k);f.caption=[c[1],c[2]];
  c=seg(r.callouts,k);f.callout=[c[1],c[2],c[3]];
  f.cut=(k+1)*1000;
  return f;
}
function frame(view,mode,k){
  var rs=rowsOf(view==="results"?"both":mode),kk=view==="results"?END:Math.max(0,Math.min(k,END)),f={view:view,mode:mode,tick:kk,rows:[]},i,t0;
  for(i=0;i<rs.length;i++){f.rows.push(rowFrame(rs[i],kk));}
  f.clock_cycle="Cycle "+kk;f.clock_sec=m2(kk*rs[0].tick_ns/1000);
  t0=Math.max(0,Math.min(Math.floor(kk/10)*10-10,END+1-WIN));
  f.win=view==="results"?[D.results.window[0],D.results.window[1]]:[t0,t0+WIN];
  f.compare=["",""];
  if(D.compare){f.compare=[D.compare.head,D.compare.intro];var q=[];
    for(i=0;i<D.compare.clauses.length;i++){if(D.compare.clauses[i].tick<=kk){q.push(D.compare.clauses[i].short);}}
    if(q.length){f.compare[1]=q.join(" ");}}
  return f;
}

/* the display list: every text, line and shape of a frame, with its region */
function list(){var L=[];
  function more(it,d){for(var q in d||{}){it[q]=d[q];}L.push(it);return it;}
  L.text=function(reg,k,x,y,s,size,col,bg,o){o=o||{};var it={t:"text",reg:reg,k:k,x:x,y:y,s:String(s),size:size,col:col,bg:bg,
    anchor:o.anchor||"start",bold:!!o.bold||!!o.weight,weight:o.weight||0,mono:!!o.mono,own:o.own||""};it.w=est(it.s,size,it.mono,it.bold);return more(it,o.d);};
  L.rect=function(reg,k,x,y,w,h,fill,stroke,sw,o){o=o||{};return more({t:"rect",reg:reg,k:k,x:x,y:y,w:w,h:h,fill:fill||"",stroke:stroke||"",
    sw:sw||0,rx:o.rx||0,id:o.id||"",dash:o.dash||""},o.d);};
  L.line=function(reg,k,x1,y1,x2,y2,col,sw,dash,d){return more({t:"line",reg:reg,k:k,x1:x1,y1:y1,x2:x2,y2:y2,col:col,sw:sw,dash:dash||""},d);};
  L.poly=function(reg,k,pts,fill,stroke,sw,o){o=o||{};return more({t:"poly",reg:reg,k:k,pts:pts,fill:fill||"",stroke:stroke||"",sw:sw||0,
    op:o.op||0,open:!!o.open,dash:o.dash||""},o.d);};
  L.circ=function(reg,k,cx,cy,r,fill,stroke,sw){return more({t:"circ",reg:reg,k:k,cx:cx,cy:cy,r:r,fill:fill||"",stroke:stroke||"",sw:sw||0});};
  return L;}
function sym(L,reg,kind,cx,cy){
  if(kind==="log_request"){L.rect(reg,"sym",cx-6,cy-6,12,12,"cyan","",0);}
  else if(kind==="log_reply"){L.rect(reg,"sym",cx-5,cy-5,10,10,"","cyan",2);}
  else if(kind==="k2_break"){L.poly(reg,"sym",[[cx-6,cy+6],[cx+6,cy+6],[cx,cy-6]],"coral","",0);}
  else if(kind==="slowing"){L.circ(reg,"sym",cx,cy,6,"primary","",0);}
  else if(kind==="contact"){L.poly(reg,"sym",[[cx-6,cy],[cx,cy-6],[cx+6,cy],[cx,cy+6]],"coral","",0);}
  else if(kind==="stopped"){L.rect(reg,"sym",cx-6,cy-6,12,12,"green","",0);}
  else{L.circ(reg,"sym",cx,cy,6,"amber","",0);}
}

/* static artwork (amendment A8; R82 P1 and P3): a floor band with two dashed lane lines, and three shelf units drawn
   as filled shapes in the scenery colour (two uprights, three boards, a few item blocks). In the single view the far
   lane line is FAR px above the robot's base: the other run's outline stands on it. */
var FAR=28,GDASH="6 4";
/* per unit: [compartment, left, width (of the inner width), height (of the compartment)] of each item block */
var SHELF=[[[0,0.08,0.26,0.62],[0,0.42,0.34,0.78],[1,0.10,0.40,0.70],[1,0.62,0.24,0.52]],
  [[0,0.50,0.30,0.70],[1,0.06,0.22,0.56],[1,0.36,0.36,0.80]],
  [[0,0.10,0.44,0.60],[0,0.66,0.22,0.82],[1,0.30,0.30,0.66]]];
function shelf(L,reg,u,ux,uy,w,h,t){
  var i,b,bh,ch=(h-3*t)/2,iw=w-2*t;
  function part(name,x,y,ww,hh){L.rect(reg,"scenery",x,y,ww,hh,"scenery","",0,{d:{part:name,unit:u}});}
  part("shelf",ux,uy,t,h);part("shelf",ux+w-t,uy,t,h);
  for(i=0;i<3;i++){part("shelf",ux+t,uy+i*(ch+t),iw,t);}
  for(i=0;i<SHELF[u].length;i++){b=SHELF[u][i];bh=Math.round(b[3]*ch);
    part("shelf_item",ux+t+Math.round(b[1]*iw),uy+(b[0]+1)*(ch+t)-bh,Math.round(b[2]*iw),bh);}
}
function scenery(L,reg,x,w,fl,big){
  var i,sh=big?96:56,sw=big?120:80,far=big?FAR:5,top=big?FAR+6:8,base=big?FAR+6:14;
  L.rect(reg,"scenery",x,fl-top,w,top+(big?8:4),"scenery","",0,{d:{part:"floor"}});
  L.line(reg,"scenery",x,fl-far,x+w,fl-far,"lane",2,"16 12",{part:"lane_line"});
  L.line(reg,"scenery",x,fl+(big?4:1),x+w,fl+(big?4:1),"lane",2,"16 12",{part:"lane_line"});
  for(i=0;i<3;i++){shelf(L,reg,i,Math.round(x+w*(0.14+0.31*i)),fl-base-sh,sw,sh,big?6:4);}
}
function beam(L,reg,fr,fx,scale,yb,half,xmax,row){
  if(!fr.lidar.valid||fx>=xmax){return;}
  var ex=fx+fr.lidar.um*scale,hh;
  if(ex<=xmax){
    L.poly(reg,"beam",[[fx,yb],[ex,yb-half],[ex,yb+half]],"cyan","",0,{op:0.16});
    L.line(reg,"beam_mid",fx,yb,ex,yb,"cyan",2,"6 6");
    L.line(reg,"beam_end",ex,yb-half,ex,yb+half,"cyan",2,"",{row:row,ex:ex});}
  else{hh=half*(xmax-fx)/(ex-fx);
    L.poly(reg,"beam",[[fx,yb],[xmax,yb-hh],[xmax,yb+hh]],"cyan","",0,{op:0.16});
    L.line(reg,"beam_mid",fx,yb,xmax,yb,"cyan",2,"6 6");}
}
function actors(L,reg,r,fr,a,b,fl,rh,ph,xmax,ghost){
  var scale=(b-a)/(G.right_um-G.left_um),fx=sxa(fr.x_um,a,b),rx=sxa(fr.x_um-r.robot_um,a,b),px,big=ph>130,bw=big?28:22,hr=big?11:9,bh=ph-2*hr-2;   /* body and head together: ph */
  if(fr.marker){px=sxa(fr.marker.x_um,a,b);
    L.line(reg,"marker",px,fl-(big?152:112),px,fl+(big?8:0),"coral",3,"10 8",{row:r.row,passed:fr.marker.passed?1:0,mx:px});}
  beam(L,reg,fr,fx,scale,fl-Math.round(rh*0.55),big?20:14,xmax,r.row);
  if(ghost){var gx=sxa(ghost.x[fr.tick],a,b),gr=sxa(ghost.x[fr.tick]-ghost.robot_um,a,b);
    L.rect(reg,"ghost",gr,fl-FAR-rh,gx-gr,rh,"","line",2,{dash:GDASH,d:{row:ghost.row,front:gx}});}
  L.rect(reg,"robot",rx,fl-rh,fx-rx,rh,"cyan","",0,{d:{row:r.row,front:fx}});
  L.line(reg,"face",rx+4,fl-rh+Math.round(rh/4),fx-4,fl-rh+Math.round(rh/4),"canvas",2,"");
  /* the contact boundary: a line on the body whose right side is the recorded front */
  L.line(reg,"front_edge",fx-1.5,fl-rh,fx-1.5,fl,"primary",3,"",{row:r.row});
  if(fr.person){px=sxa(r.person_um,a,b);
    L.rect(reg,"person",px,fl-bh,bw,bh,"amber","",0,{d:{row:r.row,px:px}});
    L.circ(reg,"person_head",px+bw/2,fl-bh-hr-2,hr,"amber","",0);}
  return {fx:fx,rx:rx,px:sxa(r.person_um,a,b)};
}

function header(L){
  L.text("header","name",48,62,"Crash-Test Lab",32,"primary","canvas",{bold:true});
  L.text("header","desc",376,62,"Recorded robot-software test on QNX",24,"secondary","canvas");
}
function eventRows(L,reg,rs,frames,x,y0,rowH,n,both,win){
  var all=[],i,j,e,y,col,shown;
  for(i=0;i<rs.length;i++){for(j=0;j<frames[i].events.length;j++){e=rs[i].events[frames[i].events[j]];all.push({e:e,r:rs[i],o:i,j:j});}}
  all.sort(function(p,q){return p.e.tick-q.e.tick||p.o-q.o||p.j-q.j;});
  shown=all.slice(Math.max(0,all.length-n));
  for(i=0;i<shown.length;i++){e=shown[i].e;y=y0+rowH*i;var last=i===shown.length-1&&e.tick>=win[0]&&e.tick<win[1];col=last?(e.checker?"coral":"cyan"):"secondary";
    if(last){L.rect(reg,"ev_bar",x,y+6,4,rowH-12,col,"",0);}
    if(both){L.text(reg,"ev_row",x+12,y+rowH/2+7,shown[i].r.name.split(" ")[0]+" · "+e.tick,20,col,"canvas",{bold:last,d:{id:e.id,tick:e.tick,row:shown[i].r.row}});
      L.text(reg,"ev_msg",x+172,y+rowH/2+7,e.text,20,col,"canvas",{bold:last});}
    else{L.text(reg,"ev_row",x+12,y+rowH/2+7,e.tick,20,col,"canvas",{bold:last,mono:true,d:{id:e.id,tick:e.tick,row:shown[i].r.row}});
      L.text(reg,"ev_msg",x+100,y+rowH/2+7,e.text,20,col,"canvas",{bold:last});}}
}
function single(L,f){
  var r=rowOf(f.mode),fr=f.rows[0],other=null,i,j,g,P,body,px0,lx,lw,short,mid,w,vw,x0,mx,gw,gx,side,best,al=fr.callout[2];
  /* addition 1: the other run's robot at the same cycle, only in the slow-log view and only when the two runs compare */
  if(D.compare&&r.log_latency>0){for(i=0;i<D.rows.length;i++){if(D.rows[i].row!==r.row){other=D.rows[i];}}}
  L.text("caption","headline",48,154,fr.caption[0],56,"primary","canvas",{bold:true});
  L.text("caption","explain",48,192,fr.caption[1],24,"secondary","canvas");
  L.rect("checker","callout",1280,104,592,128,"canvas",al?"coral":"",al?2:0,{rx:8,id:"callout"});
  L.text("checker","callout_label",1304,152,fr.callout[0],20,"secondary","canvas",{own:"callout"});
  L.text("checker","callout_msg",1304,192,fr.callout[1],28,al?"coral":"primary","canvas",{bold:true,own:"callout"});
  scenery(L,"scene_phys",72,1160,520,true);
  P=actors(L,"scene_phys",r,fr,96,1208,520,104,144,1232,other);
  body=(P.rx+P.fx)/2;px0=Math.max(72,Math.min(body-144,1232-288));
  L.rect("scene_annot","plate_speed",px0,256,288,104,"surface","line",1,{rx:8,id:"plate-speed"});
  L.text("scene_annot","plate_speed_v",px0+14,312,fr.speed,56,"primary","surface",{bold:true,mono:true,own:"plate-speed"});
  L.text("scene_annot","plate_speed_s",px0+14,346,"m/s · braking "+(fr.braking?"on":"off"),20,"secondary","surface",{own:"plate-speed"});
  /* R83 item 8: the label as close to its marker as the speed plate allows. Wanted: its text starts at the marker's x.
     Within 16 px of the plate it goes to the nearer side of the plate that has room; then the short label; then none. */
  if(fr.marker){mx=sxa(fr.marker.x_um,96,1208);lx=null;
    for(i=0;i<2&&lx===null;i++){short=i===1;
      lw=Math.max(est(short?"Brake by here":fr.marker.label,20,false,false),est("Boundary crossed",20,false,true))+16;
      lx=Math.max(72,Math.min(mx-8,1232-lw));
      if(!(lx+lw+16<=px0||px0+288+16<=lx)){side=[px0-16-lw,px0+288+16];best=null;
        for(j=0;j<2;j++){if(side[j]>=72&&side[j]+lw<=1232&&(best===null||Math.abs(side[j]-lx)<Math.abs(best-lx))){best=side[j];}}
        lx=best;}}
    if(lx!==null){L.rect("scene_annot","plate_marker",lx,276,lw,64,"canvas","",0,{id:"plate-marker"});
      L.text("scene_annot","marker_label",lx+8,300,short?"Brake by here":fr.marker.label,20,"coral","canvas",{own:"plate-marker",d:{passed:fr.marker.passed?1:0}});
      if(fr.marker.passed){L.text("scene_annot","marker_crossed",lx+8,328,"Boundary crossed",20,"coral","canvas",{bold:true,own:"plate-marker"});}}}
  if(fr.person){g=fr.gap_um;
    if(fr.overlap){L.line("scene_dist","gap_tick",P.px,552,P.px,568,"primary",3,"",{row:r.row});}
    else{L.line("scene_dist","gap_line",P.fx,560,P.px,560,"primary",3,"",{row:r.row,x1:P.fx,x2:P.px});
      L.line("scene_dist","gap_cap",P.fx,552,P.fx,568,"primary",3,"");L.line("scene_dist","gap_cap",P.px,552,P.px,568,"primary",3,"");}
    /* R83 item 9: value, 12 px, unit; this group's middle is the bracket's midpoint, moved only to stay in 72..1232 */
    vw=est(fr.gap,56,true,true);gw=vw+12+est(fr.overlap?"m overlap":"m",24,false,false);
    mid=fr.overlap?P.px:(P.fx+P.px)/2;gx=Math.max(72,Math.min(mid-gw/2,1232-gw));
    w=Math.max(240,gw+24);x0=Math.max(72,Math.min(mid-w/2,1232-w));
    L.rect("scene_dist","plate_gap",x0,576,w,64,"canvas","",0,{id:"plate-gap"});
    L.text("scene_dist","gap_value",gx,625,fr.gap,56,"primary","canvas",{bold:true,mono:true,own:"plate-gap"});
    L.text("scene_dist","gap_unit",gx+vw+12,625,fr.overlap?"m overlap":"m",24,"secondary","canvas",{own:"plate-gap"});}
  L.text("scene_dist","scene_label",72,608,"Recorded positions · schematic",20,"secondary","canvas");
  if(other){L.rect("scene_dist","ghost_key",72,622,24,14,"","line",2,{dash:GDASH});
    L.text("scene_dist","ghost_label",108,634,"Normal-log run, same cycle",20,"secondary","canvas");}
  L.text("readouts","speed_label",1280,272,"SPEED · m/s",20,"secondary","canvas");
  L.text("readouts","speed",1280,334,fr.speed,56,"primary","canvas",{bold:true,mono:true,d:{row:r.row}});
  L.text("readouts","braking",1280,372,"Braking: "+(fr.braking?"on":"off"),20,"secondary","canvas",{d:{row:r.row}});
  L.text("readouts","gap_label",1588,272,fr.overlap?"OVERLAP · m":"TO PERSON · m",20,"secondary","canvas");
  if(fr.person){L.text("readouts","gap",1588,334,fr.gap,56,"primary","canvas",{bold:true,mono:true,d:{row:r.row}});}
  else{L.text("readouts","gap_none",1588,326,"No person in the aisle",24,"secondary","canvas",{d:{row:r.row}});}
  L.text("readouts","lidar",1280,400,fr.lidar.text,20,"secondary","canvas",{d:{row:r.row}});
  L.text("events","ev_title",1292,448,"Events",24,"primary","canvas",{weight:650});
  eventRows(L,"events",[r],[fr],1280,456,40,4,false,f.win);
}
function both(L,f){
  var rs=rowsOf("both"),i,r,fr,reg,top,fl,P,mx,w;
  L.text("b_caption","headline",48,140,f.compare[0]||"Two recorded runs",40,"primary","canvas",{bold:true});
  L.text("b_caption","explain",48,183,f.compare[1],24,"secondary","canvas");
  for(i=0;i<rs.length;i++){r=rs[i];fr=f.rows[i];reg="b_scene_"+i;top=R[reg][1];fl=top+152;
    L.text(reg,"run_label",48,top+22,r.name,20,"primary","canvas",{bold:true});
    scenery(L,reg,48,1000,fl,false);
    P=actors(L,reg,r,fr,96,1000,fl,88,112,1048,null);
    if(fr.marker){mx=sxa(fr.marker.x_um,96,1000);w=est("Brake by here",20,false,false);
      L.text(reg,"marker_label",Math.min(mx+8,1040-w),top+22,"Brake by here",20,"coral","canvas",{d:{passed:fr.marker.passed?1:0}});}
    if(fr.person&&!fr.overlap){
      L.line(reg,"gap_line",P.fx,top+168,P.px,top+168,"primary",3,"",{row:r.row,x1:P.fx,x2:P.px});
      L.line(reg,"gap_cap",P.fx,top+162,P.fx,top+174,"primary",3,"");L.line(reg,"gap_cap",P.px,top+162,P.px,top+174,"primary",3,"");
      w=est("Gap to person",20,false,false);
      L.text(reg,"gap_caption",Math.max(60,Math.min((P.fx+P.px)/2-w/2,1040-w)),top+198,"Gap to person",20,"secondary","canvas");}
    else if(fr.overlap){L.line(reg,"gap_tick",P.px,top+162,P.px,top+174,"primary",3,"",{row:r.row});
      w=est("Contact",20,false,false);L.text(reg,"gap_caption",1040-w,top+198,"Contact",20,"secondary","canvas");}
    reg="b_read_"+i;
    L.text(reg,"speed_label",1072,top+28,"SPEED · m/s",20,"secondary","canvas");
    L.text(reg,"speed",1072,top+86,fr.speed,56,"primary","canvas",{bold:true,mono:true,d:{row:r.row}});
    L.text(reg,"gap_label",1072,top+128,fr.overlap?"OVERLAP · m":"TO PERSON · m",20,"secondary","canvas");
    if(fr.person){L.text(reg,"gap",1072,top+186,fr.gap,56,"primary","canvas",{bold:true,mono:true,d:{row:r.row}});}
    else{L.text(reg,"gap_none",1072,top+178,"No person in the aisle",24,"secondary","canvas",{d:{row:r.row}});}}
  L.text("b_events","ev_title",1388,244,"Events",24,"primary","canvas",{weight:650});
  eventRows(L,"b_events",rs,f.rows,1376,256,44,8,true,f.win);
}
function results(L,f){
  var rs=rowsOf("both"),V=D.results,wide=V.wide||rs.length<2,i,j,r,reg,x,y,cw,c,a,b,e,x0,x1,pts,vmax=0,c0=V.chart[0],c1=V.chart[1],X,Y,cu=V.closeup,PX,pe,fy;
  L.text("r_caption","headline",48,154,V.head,56,"primary","canvas",{bold:true});
  L.text("r_caption","explain",48,192,V.expl,24,"secondary","canvas");
  for(i=0;i<rs.length;i++){r=rs[i];c=r.result;reg=(wide?"rw_card_":"r_card_")+i;x=R[reg][0];y=R[reg][1];cw=R[reg][2];
    L.rect(reg,"card",x,y,cw,408,"surface","line",2,{rx:16,id:"card-"+i});
    L.rect(reg,"card_rule",x+16,y,cw-32,6,c.token,"",0);
    L.text(reg,"card_name",x+24,y+38,r.label,20,"secondary","surface");
    L.text(reg,"verdict",x+24,y+114,c.word,72,c.token,"surface",{bold:true,d:{row:r.row}});
    for(j=0;j<2;j++){var m=j===0?c.gap:c.speed,fx=x+24+j*284;
      L.text(reg,"metric_label",fx,y+164,j===0?"MINIMUM GAP · m":"CONTACT SPEED · m/s",20,"secondary","surface");
      if(m.value!==undefined){L.text(reg,"metric",fx,y+226,m.value,56,"primary","surface",{bold:true,mono:true,d:{row:r.row,which:j}});}
      else{L.text(reg,"metric_text",fx,y+214,m.text,24,"primary","surface",{d:{row:r.row,which:j}});}}
    /* the endpoint scene (R82 P4): both cards share one projection, the close-up of the aisle's end when the rows
       have one; under it the gap bracket, or a mark and the word when the run recorded a contact */
    a=x+24;b=x+264;fy=y+316;
    PX=cu?function(um){return a+(um-cu.left_um)*(b-a)/(cu.right_um-cu.left_um);}:function(um){return sxa(um,a,b);};
    L.line(reg,"end_floor",a,fy,b,fy,"line",2,"",{row:r.row});
    x1=PX(r.x[r.ticks]);x0=PX(r.x[r.ticks]-r.robot_um);
    if(Math.min(x1,b)>Math.max(x0,a)){L.rect(reg,"end_robot",Math.max(x0,a),fy-40,Math.min(x1,b)-Math.max(x0,a),40,"cyan","",0,{d:{row:r.row,front:x1}});}
    if(r.appear!==null){pe=PX(r.person_um);
      L.rect(reg,"end_person",pe,fy-60,8,60,"amber","",0,{d:{row:r.row}});
      if(r.contact!==null){L.line(reg,"end_tick",pe,fy+12,pe,fy+28,"primary",3,"",{row:r.row});
        L.text(reg,"end_contact",pe-12,fy+27,"Contact",20,"secondary","surface",{anchor:"end",d:{row:r.row}});}
      else if(r.person_um>r.x[r.ticks]&&x1>=a){L.line(reg,"end_gap",x1,fy+20,pe,fy+20,"primary",3,"",{row:r.row});
        L.line(reg,"end_cap",x1,fy+12,x1,fy+28,"primary",3,"");L.line(reg,"end_cap",pe,fy+12,pe,fy+28,"primary",3,"");}}
    if(cu){L.text(reg,"end_caption",a,fy+62,cu.caption,20,"secondary","surface",{d:{row:r.row}});}
    for(j=0;j<c.rows.length;j++){L.text(reg,"card_row",x+288,y+292+36*j,c.rows[j],20,"secondary","surface");}}
  if(!wide){reg="r_chart";x=R[reg][0];y=R[reg][1];
    for(i=0;i<rs.length;i++){for(j=c0;j<=c1;j++){vmax=Math.max(vmax,Math.abs(rs[i].v[j]));}}
    X=function(k){return 1368+(k-c0)*480/(c1-c0);};Y=function(v){return 552-(vmax?Math.abs(v)*240/vmax:0);};
    L.rect(reg,"chart",x,y,592,408,"surface","line",2,{rx:16,id:"chart"});
    L.text(reg,"chart_title",x+24,y+36,"Recorded speed · m/s",20,"primary","surface",{bold:true});
    L.line(reg,"axis",1368,312,1368,552,"line",2,"");L.line(reg,"axis",1368,552,1848,552,"line",2,"");
    L.text(reg,"axis_y",1356,319,m2(vmax),20,"secondary","surface",{anchor:"end",mono:true});
    L.text(reg,"axis_y",1356,559,m2(0),20,"secondary","surface",{anchor:"end",mono:true});
    L.text(reg,"axis_x",1368,584,"cycle "+c0,20,"secondary","surface");
    L.text(reg,"axis_x",1848,584,"cycle "+c1,20,"secondary","surface",{anchor:"end"});
    for(i=0;i<rs.length;i++){r=rs[i];pts=[];
      for(j=c0;j<c1;j++){pts.push([X(j),Y(r.v[j])]);pts.push([X(j+1),Y(r.v[j])]);}
      L.poly(reg,"speed_line",pts,"","primary",3,{open:true,dash:i===0?"":"10 8",d:{row:r.row}});
      for(j=0;j<r.events.length;j++){e=r.events[j];
        if((e.kind==="log_request"||e.kind==="k2_break"||e.kind==="slowing")&&e.tick>=c0&&e.tick<=c1){
          sym(L,reg,e.kind,X(e.tick),Y(r.v[e.tick]));L[L.length-1].k="chart_mark";L[L.length-1].stroke="surface";L[L.length-1].sw=2;L[L.length-1].row=r.row;L[L.length-1].tick=e.tick;L[L.length-1].kind=e.kind;}}
      L.line(reg,"key",x+24+i*200,y+358,x+72+i*200,y+358,"primary",3,i===0?"":"10 8");
      L.text(reg,"key_text",x+84+i*200,y+365,r.name,20,"secondary","surface");}
    sym(L,reg,"log_request",x+30,y+386);L.text(reg,"key_text",x+48,y+393,"Log request",20,"secondary","surface");
    sym(L,reg,"k2_break",x+206,y+386);L.text(reg,"key_text",x+224,y+393,"Rule broken",20,"secondary","surface");
    sym(L,reg,"slowing",x+386,y+386);L.text(reg,"key_text",x+404,y+393,"Braking begins",20,"secondary","surface");}
}

/* the kernel lane (spec section 4): true widths, five encodings, nothing right of the cut */
function firstFrom(iv,p){var a=0,b=iv.length;while(a<b){var m=(a+b)>>1;if(iv[m][1]<=p){a=m+1;}else{b=m;}}return a;}
function hatch(L,xa,xb,y,h){var x,s,e;for(x=xa-h;x<xb;x+=12){s=Math.max(x,xa);e=Math.min(x+h,xb);
  if(e>s){L.line("trace","hatch",s,y+h-(s-x),e,y+h-(e-x),"line",2,"");}}}
function lane(L,r,y,h,p0,pe,zs,cut,whole,inlane){
  /* a text inside a lane has its baseline at least 24 px under the lane's top: 8 px under an event tick above it */
  var K=r.kernel,end=whole?pe:Math.min(cut,pe),iv,cov,j,a,e,c,b,cx,w,X=function(p){return 288+(p-p0)*zs;};
  L.rect("trace","bed",288,y,1560,h,"canvas","",0,{id:"bed-"+r.row});
  if(!K.ok){L.text("trace","nolane",300,y+Math.max(h/2+7,24),"INCONCLUSIVE: the kernel trace of this row is not shown. See the evidence panel.",20,"amber","canvas",{d:{row:r.row}});return;}
  iv=K.lanes.control;cov=K.cover.control;
  if(Math.min(end,cov[0])>p0){hatch(L,X(p0),X(Math.min(end,cov[0])),y,h);L[L.length-1].nocover=Math.min(end,cov[0]);L[L.length-1].row=r.row;}
  if((end-Math.max(p0,cov[1]))*zs>=1){hatch(L,X(Math.max(p0,cov[1])),X(end),y,h);}
  for(j=firstFrom(iv,p0);j<iv.length&&iv[j][0]<end;j++){a=Math.max(iv[j][0],p0);e=Math.min(iv[j][1],end);c=iv[j][2];
    if(c===2){L.line("trace","iv",X(a),y+h/2,X(e),y+h/2,"line",3,"",{c:2,row:r.row,from:iv[j][0],to:e});}
    else if(c===3){L.rect("trace","iv",X(a),y+h/3,(e-a)*zs,h/3,"amber","",0,{d:{c:3,row:r.row,from:iv[j][0],to:e}});}
    else{L.rect("trace","iv",X(a),y,(e-a)*zs,h,c===1?"coral":"cyan","",0,{d:{c:c,row:r.row,from:iv[j][0],to:e}});
      if(c===1){for(b=Math.ceil(a/1000)*1000;b<e;b+=1000){if(b>a){L.line("trace","wait_tick",X(b),y,X(b),y+h,"canvas",2,"");}}}}}
  if(!whole){cx=X(end);
    if(cut<pe){L.line("trace","cursor",cx,y,cx,y+h,"primary",2,"",{row:r.row,cx:cx});
      L.poly("trace","cursor_top",inlane?[[cx-5,y],[cx+5,y],[cx,y+6]]:[[cx-5,y-4],[cx+5,y-4],[cx,y+2]],"primary","",0);
      w=est("Not yet replayed",20,false,false);
      if(1848-cx>w+40){L.text("trace","future",cx+20,y+Math.max(h/2+7,24),"Not yet replayed",20,"secondary","canvas",{d:{row:r.row}});}}}
}
function flags(L,r,fr,tracks,laneTop,p0,pe,zs,whole){
  var fl=[],placed=[],order=[],i,j,e,x,w,t,ok,p,cur=null,has={},X=function(p){return 288+(p-p0)*zs;};
  for(i=0;i<r.events.length;i++){e=r.events[i];
    if(e.flag&&(whole||e.tick<=fr.tick)&&e.tick*1000>=p0&&e.tick*1000<pe){fl.push(e);if(!whole){cur=e.id;}}}
  /* which labels win when they collide: the current event, then the checker's, then braking and contact, then time order */
  function rank(e){return e.id===cur?0:(e.checker?1:(e.kind==="slowing"||e.kind==="contact"?2:3));}
  for(j=0;j<4;j++){for(i=0;i<fl.length;i++){if(rank(fl[i])===j){order.push(fl[i]);}}}
  /* a plate starts 10 px left of its event; plates on a track keep 12 px apart; no stem may pass a plate */
  for(i=0;i<order.length;i++){e=order[i];x=X(e.tick*1000)-10;w=36+est(e.flag,22,false,true);
    if(x+w>1848){continue;}
    for(t=0;t<tracks.length;t++){ok=true;
      for(j=0;j<placed.length;j++){p=placed[j];
        if(p.t===t&&x<p.x+p.w+12&&p.x<x+w+12){ok=false;}
        if(p.t>t&&x+10>p.x-8&&x+10<p.x+p.w+8){ok=false;}
        if(p.t<t&&p.x+10>x-8&&p.x+10<x+w+8){ok=false;}}
      if(ok){placed.push({e:e,t:t,x:x,w:w});has[e.id]=1;break;}}}
  for(i=0;i<fl.length;i++){e=fl[i];x=X(e.tick*1000);
    if(!has[e.id]){L.line("trace","flag_tick",x,laneTop-4,x,laneTop,KCOL[e.kind],2,"",{row:r.row,tick:e.tick,id:e.id});}}
  for(i=0;i<placed.length;i++){p=placed[i];e=p.e;t=tracks[p.t];
    L.rect("trace","flag_plate",p.x,t,p.w,28,"surface","",0,{id:"fp-"+e.id,d:{row:r.row,tick:e.tick,track:p.t}});
    sym(L,"trace",e.kind,p.x+10,t+14);
    /* R83: 22 px in a 28 px row, weight 600 */
    L.text("trace","flag",p.x+28,t+20,e.flag,22,e.checker||e.kind==="contact"?"coral":"primary","surface",{weight:600,own:"fp-"+e.id,d:{row:r.row,tick:e.tick,id:e.id}});
    L.line("trace","flag_stem",p.x+10,t+28,p.x+10,laneTop,KCOL[e.kind],2,"",{row:r.row,tick:e.tick});}
}
function tracePanel(L,f){
  var whole=f.view==="results",rs=rowsOf(whole||f.mode==="both"?"both":f.mode),two=rs.length>1,p0=f.win[0]*1000,pe=f.win[1]*1000,zs=1560/(pe-p0),i,g,x,ly,
    slots=[72,320,744,1040,1312],names=["Running","Waiting for log reply","Sleeping","Brief waits","No trace coverage"],y=732;
  L.rect("trace","panel",48,680,1824,272,"surface","line",2,{rx:16,id:"panel-trace"});
  L.text("trace","t_title",72,722,"QNX kernel trace",28,"primary","surface",{bold:true});
  L.text("trace","t_expl",432,720,"What the controller was doing · "+(rs[0].tick_ns/1000000)+" ms per cycle"+(whole?" · cycles "+f.win[0]+" to "+f.win[1]:""),24,"secondary","surface");
  for(i=0;i<5;i++){x=slots[i];
    if(i===0){L.rect("trace","key",x,y+6,24,16,"cyan","",0);}
    else if(i===1){L.rect("trace","key",x,y+6,24,16,"coral","",0);L.line("trace","key",x+12,y+6,x+12,y+22,"canvas",2,"");}
    else if(i===2){L.line("trace","key",x,y+14,x+24,y+14,"line",3,"");}
    else if(i===3){L.rect("trace","key",x,y+11,24,7,"amber","",0);}
    else{L.rect("trace","key",x,y+6,24,16,"canvas","line",2);L.line("trace","key",x+4,y+20,x+18,y+8,"line",2,"");}
    L.text("trace","legend",x+36,y+20,names[i],20,"secondary","surface");}
  if(!two){
    L.text("trace","lane_label",72,855,"Controller",20,"primary","surface");
    lane(L,rs[0],824,48,p0,pe,zs,f.rows[0].cut,whole,false);
    flags(L,rs[0],f.rows[0],[760,788],824,p0,pe,zs,whole);
    for(g=f.win[0];g<=f.win[1];g+=5){x=288+(g-f.win[0])*1000*zs;
      L.line("trace","axis_tick",x,872,x,876,"line",2,"");
      L.text("trace","axis",x,900,g,20,"secondary","surface",{anchor:g===f.win[0]?"start":(g===f.win[1]?"end":"middle")});}
    L.text("trace","axis_name",72,900,"Cycle",20,"secondary","surface");
    L.text("trace","reply_blocked",72,928,D.reply_blocked,20,"secondary","surface");}
  else{
    /* R83 item 3 rules: legend 732/28; upper flags 768/28, upper lane 800/32; lower flags 840/28, lower lane 872/32;
       axis 916/28, 8 px above the panel's border. As ruled, a 22 px flag label would be 7 px above the 4 px tick of
       an unlabelled event and the lane. Within the 4 px R83 allows: upper flags 764, upper lane 801, lower flags
       839, lower lane 876. Every text then keeps 8 px from every stroke, the lanes stay 32 px. */
    for(i=0;i<2;i++){ly=i===0?801:876;
      L.text("trace","lane_label",72,ly+22,rs[i].name,20,"primary","surface");
      lane(L,rs[i],ly,32,p0,pe,zs,f.rows[i].cut,whole,true);
      flags(L,rs[i],f.rows[i],[i===0?764:839],ly,p0,pe,zs,whole);}
    for(g=f.win[0];g<=f.win[1];g+=5){x=288+(g-f.win[0])*1000*zs;
      L.text("trace","axis",x,936,g,20,"secondary","surface",{anchor:g===f.win[0]?"start":(g===f.win[1]?"end":"middle")});}
    L.text("trace","axis_name",72,936,"Cycle",20,"secondary","surface");}
}
function controls(L,f){
  var rs=rowsOf(f.view==="results"?"both":f.mode),xs=function(t){return 616+636*t/END;},m=[],i,j,e,x,a,vw;
  L.line("controls","scrub_line",616,1000,1252,1000,"line",6,"");
  if(f.view!=="results"){
    L.line("controls","scrub_played",616,1000,xs(f.tick),1000,"cyan",6,"");
    for(i=0;i<rs.length;i++){for(j=0;j<f.rows[i].events.length;j++){e=rs[i].events[f.rows[i].events[j]];if(e.flag){m.push({x:xs(e.tick),e:e});}}}
    m.sort(function(p,q){return p.x-q.x;});
    for(i=0;i<m.length;i=j){j=i+1;while(j<m.length&&m[j].x-m[j-1].x<4){j++;}
      if(j-i>1){L.rect("controls","scrub_cluster",m[i].x-3,988,m[j-1].x-m[i].x+6,24,"","line",2,{d:{n:j-i,from:m[i].e.tick,to:m[j-1].e.tick}});}
      else{L.line("controls","scrub_mark",m[i].x,990,m[i].x,1010,KCOL[m[i].e.kind],3,"",{tick:m[i].e.tick});}}
    L.circ("controls","scrub_thumb",xs(f.tick),1000,12,"primary","",0);
    L.text("controls","clock_cycle",1288,990,f.clock_cycle,20,"secondary","canvas");
    if(S.demo){L.text("controls","demo_label",1288,1018,"Demo sequence",20,"cyan","canvas");}
    vw=est(f.clock_sec,56,true,true);
    L.text("controls","clock_sec",1496,1018,f.clock_sec,56,"primary","canvas",{bold:true,mono:true});
    L.text("controls","clock_unit",1496+vw+12,1018,"s simulated",20,"secondary","canvas");}
  else{L.text("controls","clock_cycle",1288,1006,"Run endpoints",20,"secondary","canvas");}
}
function titleCard(L,text){
  L.rect("upper","card",48,104,1824,552,"surface","line",2,{rx:16,id:"title-card"});
  L.text("upper","card_label",96,300,"TITLE CARD",20,"secondary","surface");
  L.text("upper","card_text",96,390,text,56,"primary","surface",{bold:true});
}
function items(view,mode,k,card){
  var L=list(),f=frame(view,mode,k);
  header(L);
  if(card){titleCard(L,card);}
  else if(view==="results"){results(L,f);}
  else if(mode==="both"&&D.rows.length>1){both(L,f);}
  else{single(L,f);}
  tracePanel(L,f);
  controls(L,f);
  L.text("footer","footer",48,1060,D.footer,20,"secondary","canvas");
  return L;
}
function C(c){return c?"var(--"+c+")":"none";}
function n(v){return Math.round(v*100)/100;}
function svg(L){
  var o='<svg width="1920" height="1080" viewBox="0 0 1920 1080">',i,j,it,p;
  for(i=0;i<L.length;i++){it=L[i];
    if(it.t==="rect"){o+='<rect x="'+n(it.x)+'" y="'+n(it.y)+'" width="'+n(Math.max(it.w,0))+'" height="'+n(it.h)+'" fill="'+C(it.fill)+'"'+(it.stroke?' stroke="'+C(it.stroke)+'" stroke-width="'+it.sw+'"':'')+(it.rx?' rx="'+it.rx+'"':'')+(it.dash?' stroke-dasharray="'+it.dash+'"':'')+'/>';}
    else if(it.t==="line"){o+='<line x1="'+n(it.x1)+'" y1="'+n(it.y1)+'" x2="'+n(it.x2)+'" y2="'+n(it.y2)+'" stroke="'+C(it.col)+'" stroke-width="'+it.sw+'"'+(it.dash?' stroke-dasharray="'+it.dash+'"':'')+'/>';}
    else if(it.t==="poly"){p="";for(j=0;j<it.pts.length;j++){p+=(j?" ":"")+n(it.pts[j][0])+","+n(it.pts[j][1]);}
      o+='<'+(it.open?"polyline":"polygon")+' points="'+p+'" fill="'+C(it.fill)+'"'+(it.op?' fill-opacity="'+it.op+'"':'')+(it.stroke?' stroke="'+C(it.stroke)+'" stroke-width="'+it.sw+'"':'')+(it.dash?' stroke-dasharray="'+it.dash+'"':'')+'/>';}
    else if(it.t==="circ"){o+='<circle cx="'+n(it.cx)+'" cy="'+n(it.cy)+'" r="'+it.r+'" fill="'+C(it.fill)+'"'+(it.stroke?' stroke="'+C(it.stroke)+'" stroke-width="'+it.sw+'"':'')+'/>';}
    else{o+='<text x="'+n(it.x)+'" y="'+n(it.y)+'" class="s'+it.size+(it.weight?" w"+it.weight:(it.bold?" b":""))+(it.mono?" m":"")+'" fill="'+C(it.col)+'"'+(it.anchor!=="start"?' text-anchor="'+it.anchor+'"':'')+'>'+esc(it.s)+'</text>';}}
  return o+'</svg>';
}
function el(id){return document.getElementById(id);}
function viewName(){return S.view==="results"?"results":(S.mode==="both"&&D.rows.length>1?"both":"single");}
function draw(){
  var v=viewName(),i;
  el("draw").innerHTML=svg(items(v,S.mode,S.tick,S.card));
  el("stage").className="v-"+v+(S.ev?" ev":"")+(S.card?" card":"");
  for(i=0;i<D.rows.length;i++){el("tab-"+i).className=v!=="results"&&S.mode===D.rows[i].row?"on":"";}
  if(D.rows.length>1){el("tab-both").className=v==="both"?"on":"";}
  for(i=0;i<D.speeds.length;i++){el("sp-"+i).className=(S.play?S.pace===D.speeds[i].label:S.speed===i)?"on":"";}
  el("play").innerHTML=S.play?"Pause":(S.fresh?"Replay<br>from start":"Play");
  el("play").className=!S.play&&S.fresh?"two":"";
  el("scrub").value=S.tick;
  try{history.replaceState(null,"","#row="+S.mode+"&cycle="+S.tick+(v==="results"?"&view=results":""));}catch(e){}
}
function halt(){S.play=false;S.demo=false;S.steps=null;S.t0=null;S.pace="";S.card="";}
function setTick(k){halt();S.fresh=false;if(S.view==="results"){S.view="replay";if(D.rows.length>1){S.mode="both";}}
  S.tick=Math.max(0,Math.min(k,END));draw();}
function setMode(m){halt();S.fresh=false;S.view="replay";S.mode=m;draw();}
function jump(){var r=rowsOf(S.mode)[0];if(r.jump!==null){setTick(r.jump);}}
function run(steps,demo){
  var id=++S.gen;
  /* one animation-frame chain per run: a callback left over from an earlier run finds another id and ends */
  function loop(ts){
    if(!S.play||S.gen!==id){return;}
    if(S.t0===null){S.t0=ts;}
    var ms=ts-S.t0,done=ms>=total(S.steps);
    S.tick=tickAt(S.steps,ms);S.pace=paceAt(S.steps,ms);S.card=cardAt(S.steps,ms);
    if(done){halt();S.view="results";}
    draw();
    if(!done){window.requestAnimationFrame(loop);}
  }
  S.steps=steps;S.t0=null;S.play=true;S.demo=demo;S.pace=steps[0].label;S.card=steps[0].card||"";S.view="replay";draw();window.requestAnimationFrame(loop);
}
function play(){
  var sp=D.speeds[S.speed];
  if(S.fresh||S.view==="results"||S.tick>=END){S.tick=0;}
  S.fresh=false;
  run([{from:S.tick,to:END,ms:sp.ms,label:sp.label}],false);
}
function toggle(){if(S.play){halt();draw();}else{play();}}
function setSpeed(i){S.speed=i;if(S.play&&!S.demo){halt();play();}else{draw();}}
function demo(){halt();S.fresh=false;S.mode=D.demo.row;S.tick=0;run(D.demo.steps,true);}
function evidence(on){S.ev=on;draw();}
function showResults(){halt();S.fresh=false;S.ev=false;S.view="results";draw();}
function fit(){var s=Math.min(window.innerWidth/1920,window.innerHeight/1080),st=el("stage");
  st.style.transform="scale("+s+")";
  st.style.left=Math.max(0,(window.innerWidth-1920*s)/2)+"px";st.style.top=Math.max(0,(window.innerHeight-1080*s)/2)+"px";}
function start(){
  var i,kv,hsh;
  function tab(i){el("tab-"+i).addEventListener("click",function(){setMode(D.rows[i].row);});}
  function sp(i){el("sp-"+i).addEventListener("click",function(){setSpeed(i);});}
  for(i=0;i<D.rows.length;i++){tab(i);}
  if(D.rows.length>1){el("tab-both").addEventListener("click",function(){setMode("both");});}
  for(i=0;i<D.speeds.length;i++){sp(i);}
  el("scrub").addEventListener("input",function(e){setTick(parseInt(e.target.value,10));});
  el("play").addEventListener("click",toggle);
  el("allev").addEventListener("click",function(){evidence(true);});
  el("evbtn").addEventListener("click",function(){evidence(!S.ev);});
  el("close").addEventListener("click",function(){evidence(false);});
  el("results").addEventListener("click",showResults);
  document.addEventListener("keydown",function(e){
    var step=e.shiftKey?10:1;
    if(e.key===" "){e.preventDefault();toggle();}
    else if(e.key==="ArrowRight"){setTick(S.tick+step);}
    else if(e.key==="ArrowLeft"){setTick(S.tick-step);}
    else if(e.key==="Home"){setTick(0);}
    else if(e.key==="End"){setTick(END);}
    else if(e.key==="f"||e.key==="F"){jump();}
    else if(e.key==="d"||e.key==="D"){demo();}
    else if(e.key==="e"||e.key==="E"){evidence(!S.ev);}
    else if(e.key==="b"||e.key==="B"){if(D.rows.length>1){setMode("both");}}
    else{for(i=0;i<D.rows.length;i++){if(e.key===D.rows[i].row.slice(-1)){setMode(D.rows[i].row);}}}});
  hsh=(window.location.hash||"").replace(/^#/,"").split("&");
  for(i=0;i<hsh.length;i++){kv=hsh[i].split("=");
    if(kv[0]==="row"&&(kv[1]==="both"?D.rows.length>1:rowOf(kv[1]).row===kv[1])){S.mode=kv[1];S.fresh=false;}
    if(kv[0]==="cycle"&&/^[0-9]+$/.test(kv[1])){S.tick=Math.min(parseInt(kv[1],10),END);S.fresh=false;}
    if(kv[0]==="view"&&kv[1]==="results"){S.view="results";S.fresh=false;}}
  window.addEventListener("resize",fit);fit();draw();
}
window.HERO={state:S,items:items,frame:frame,est:est,tickAt:tickAt,paceAt:paceAt,cardAt:cardAt,total:total,setTick:setTick,
  setMode:setMode,setSpeed:setSpeed,jump:jump,demo:demo,toggle:toggle,evidence:evidence,showResults:showResults,rowOf:rowOf};
start();
})();
"""


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def evidence_html(data):
    """The evidence panel (R68, R70 Q10, R78 item 6, spec section 4): the whole-run record. The checker's verdicts
    and chain in its own words, every event with its id, cycle and source, the sources with their hashes, the
    assumption list, and the rules by which the page draws."""
    s = data["sources"]
    ms = data["speeds"][0]["ms"]
    out = ['<button id="close">Close · E</button><button id="results">Results</button>'
           "<h2>Evidence: the whole-run record</h2>",
           "<p>This panel holds the whole runs at any cycle. The replay draws only what was recorded up to the end "
           "of the displayed cycle; a finding appears from its own cycle on.</p>",
           "<p>Words: one cycle = one %d ms simd tick. Cycle 0 is the run's first tick; the large number in the "
           "controls is the cycle number times %d ms, in simulated seconds. The checker's own sentences below say "
           "tick for a cycle.</p>" % (ms, ms),
           "<h2>Sources</h2>",
           "<p>Plant trace recorded by simd: run <b>%s</b>, serial.log sha256 <code>%s</code>, deploy manifest sha256 "
           "<code>%s</code>.</p>" % (esc(data["run"]), s["serial_log"], s["manifest"]),
           "<p>Verdict by the checker%s, from its JSON reports of this run. The page computes no verdict; the word "
           "on a Results card is the worst of the checker's rule verdicts for that run.</p>" % (
               ", " + esc(data["checker"]) if data["checker"] else ""),
           "<p>Kernel events recorded by QNX tracelogger, decoded by QNX traceprinter (sha256 <code>%s</code>), aligned "
           "to simd's ticks by host/ktrace.py. A wait on the log is shown only where the kernel trace and simd's "
           "own LOG lines agree.</p>" % s["traceprinter"],
           "<p>%s QEMU: <code>%s</code>; QNX SDP as the owner read it: <code>%s</code>.</p>" % (
               esc(data["footer"]) + ".", esc(s["qemu"]), esc(s["sdp"]))]
    for r in data["rows"]:
        k = r["kernel"]
        out.append("<h2>%s: %s%s, %s</h2>" % (esc(r["label"]), esc(r["controller"]),
                                              ", %s" % esc(r["mutation"]) if r["mutation"] else "",
                                              esc(r["scenario"])))
        out.append("<p>The checker's sentences, word for word:</p><ul>%s</ul>" % "".join(
            "<li>%s %s: <b class=\"%s\">%s</b>. %s</li>" % (
                q["rule"], esc(q["title"]), q["verdict"] or "", q["verdict"] or "does not apply", esc(q["sentence"]))
            for q in r["rules"]))
        if r["chain"]:
            out.append("<p>The checker's evidence chain:</p><ol>%s</ol>" % "".join("<li>%s</li>" % esc(c)
                                                                                 for c in r["chain"]))
        out.append("<p>Events:</p><table><tr><th>Id</th><th>Cycle</th><th>Event</th><th>Detail</th><th>Source</th></tr>"
                   "%s</table>" % "".join(
                       "<tr><td>%s</td><td>%d</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                           esc(e["id"]), e["tick"], esc(e["text"]), esc(e["detail"]), esc(e["source"]))
                       for e in r["events"]))
        if r["marker"] is not None:
            m = r["marker"]
            out.append("<p>\"%s\": the point past which a robot at that speed can no longer stop in the distance "
                       "the checker's rule K2 asks for, placed from the checker's K2 numbers at cycle %d. It is for "
                       "that one speed: it is drawn from cycle %d (the lidar's first report of the person) while the "
                       "recorded speed is that speed, and %s.</p>" % (
                           esc(m["label"]), r["line_tick"], m["from"],
                           "shown as crossed from cycle %d, the checker's first break of K2" % m["passed"]
                           if m["passed"] is not None else "is never shown as crossed: K2 held at every cycle"))
        else:
            out.append("<p>Threshold not recorded: the checker's report holds no K2 numbers for this run.</p>")
        out.append("<p>Braking: %s.</p>" % (
            "no cycle slower than the one before was recorded after the lidar's first report" if r["slow"] is None else
            "on from cycle %d, %s" % (r["slow"]["tick"],
                                      "the checker's braking cycle, equal to the first slower cycle of the plant trace"
                                      if r["slow"]["source"] == "checker" else
                                      "from the recorded speed (the first cycle after the lidar's first report that is "
                                      "slower than the cycle before); a report without a broken rule holds no braking "
                                      "cycle")))
        out.append("<p>Lidar: the beam ends at the robot's front plus the range the lidar reported in that cycle. "
                   "The reading lags the actual gap by the scenario's sensor latency, %s; with nothing in range it "
                   "reads its maximum, %s m.</p>" % (cycles_word(r["lidar_latency"]), m2(r["lidar_max_um"])))
        if r["first_accept"] is not None:
            out.append("<p>First command accepted by the motor: cycle %d.%s</p>" % (
                r["first_accept"], " First log write of the control thread: accepted at cycle %d, replied at cycle "
                "%d." % (k["sends"][0][0], k["sends"][0][1]) if k["ok"] and k["sends"] else ""))
        if k["ok"]:
            out.append("<p>Kernel trace file sha256 <code>%s</code>; decoded text (filtered) sha256 <code>%s</code>; "
                       "tracelogger sha256 <code>%s</code>.</p>" % (k["sha"]["kev"], k["sha"]["decoded_text"],
                                                                    k["sha"]["tracelogger"]))
            out.append("<p>Brief waits (ready, sending, short device replies) are every traced state of the control "
                       "thread that is not running, not sleeping and not inside one of its own log writes; in this "
                       "trace: <code>%s</code>.</p>" % esc(", ".join(k["brief_states"])))
            out.append("<p>%s</p>" % "<br>".join(esc(n) for n in k["notes"]))
        else:
            out.append("<p>INCONCLUSIVE: the kernel trace of this row is not shown. %s</p>" % esc(k["reason"]))
        out.append("<p>Every cycle and duration on this page is %s:</p><ul>%s</ul>" % (
            esc(r["timing"]), "".join("<li>%s: <code>%s</code></li>" % (esc(n), esc(v)) for n, v in r["assumptions"])))
    if data["compare"] is not None:
        out.append("<h2>The two runs side by side</h2><p>%s</p><ul>%s</ul><p>The two robots are not in the same "
                   "place at the same cycle: their first commands were accepted at different cycles (above), so one "
                   "run is some cycles behind the other from the start. Compare each run with its own log write, "
                   "not cycle with cycle.</p>" % (
                       esc(data["compare"]["same"]),
                       "".join("<li>%s</li>" % esc(c["text"]) for c in data["compare"]["clauses"])))
    out.append("<h2>How the page draws</h2><p>The robot, the gap, the beam and the lane are placed from the recorded "
               "values of the displayed cycle; nothing is drawn between cycles and nothing moves by itself. %s plays "
               "one recorded cycle per %d ms; a screen that refreshes more slowly skips cycles and adds none. Lane "
               "intervals keep their recorded widths. No trace coverage: the part of the run for which the trace "
               "holds no state of that thread. Text widths on this page were estimated, not measured.</p>" % (
                   esc(data["speeds"][0]["label"]), ms))
    out.append("<p>%s</p>" % esc(data["reply_blocked"]))
    out.append("<h2>What this is</h2><p>A test of software against a simplified one-dimensional software-in-the-loop "
               "test plant, in emulation. A verdict says what happened in this one recorded run. It says nothing about "
               "a real robot, and a PASS never reaches beyond the run it was given.</p>")
    return "".join(out)


def build_html(data):
    blob = json.dumps(data, sort_keys=True, separators=(",", ":")).replace("</", "<\\/")
    css = CSS.replace("VARS", "".join("--%s:%s;" % kv for kv in sorted(PALETTE.items())))
    if len(data["rows"]) == 1:              # R83 item 13: a selector of one button keeps its whole outline
        css += "#tab-0{border-radius:8px;border-right:2px solid var(--line)}\n"
    tabs = "".join('<button id="tab-%d">%s</button>' % (i, esc(r["name"])) for i, r in enumerate(data["rows"]))
    if len(data["rows"]) > 1:
        tabs += '<button id="tab-both">Both</button>'
    speeds = "".join('<button id="sp-%d">%s</button>' % (i, esc(s["label"])) for i, s in enumerate(data["speeds"]))
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>Crash-Test Lab</title><style>%s</style></head>\n<body><div id=\"stage\">"
            "<div id=\"draw\"></div>%s"
            "<button id=\"allev\">All events</button>"
            "<button id=\"play\">Play</button>%s"
            "<div id=\"scrubwrap\"><input id=\"scrub\" type=\"range\" min=\"0\" max=\"%d\" value=\"0\" step=\"1\" "
            "aria-label=\"Cycle\"></div>"
            "<button id=\"evbtn\">Evidence · E</button>"
            "<div id=\"ev\">%s</div></div>\n"
            "<script>var DATA=%s;</script>\n<script>%s</script></body></html>\n"
            % (css, tabs, speeds, data["rows"][0]["ticks"], evidence_html(data), blob, JS))


def main(argv):
    ap = argparse.ArgumentParser(description="The hero page of one traced lab run.", allow_abbrev=False)
    ap.add_argument("--run", required=True)
    ap.add_argument("--rows", required=True)
    ap.add_argument("--verdicts", required=True)
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--checker-label", default="")
    a = ap.parse_args(argv)
    rows = a.rows.split(",")
    if not all(re.fullmatch(r"[A-Za-z0-9-]{1,24}", r) for r in rows) or len(set(rows)) != len(rows) or \
            not re.fullmatch(r"[A-Za-z0-9 ._-]{0,40}", a.checker_label):
        ap.error("--rows needs distinct row labels separated by commas; --checker-label plain text")
    try:
        html = build_html(load(a.run, rows, a.verdicts, a.timeline, a.checker_label))
    except Refused as e:
        print("hero_page: %s" % e)
        return 2
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        f.write(html)
    print("wrote %s (%d bytes, sha256 %s)" % (os.path.basename(a.out), len(html.encode("utf-8")),
                                             sha256(html.encode("utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
