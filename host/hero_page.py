#!/usr/bin/env python3
"""The hero page (T-05 scope 3; rulings R67, R68, R70 Q9/Q10, and R78 with the answers Q78-1 .. Q78-6): one
self-contained HTML file that replays, for the rows of one recorded lab run and on one clock,

  - the aisle, drawn from the plant trace simd recorded: the robot, the person, the gap between them, and a "brake
    by here" marker placed and switched only from the frozen checker's K2 report;
  - the findings in time order: recorded events and the checker's findings, each from its own tick on;
  - the QNX kernel trace: what the controller's control thread and simd's dispatch thread were doing, from the
    kernel trace as host/ktrace.py aligned it to simd's ticks;
  - one bottom bar (play, three speeds, a scrubber, the recorded tick and its simulated seconds), a demo sequence
    and an evidence panel with the whole-run record.

  hero_page.py --run RUN_DIR --rows C7,C6 --verdicts DIR --timeline DIR --out FILE [--checker-label TEXT]

Inputs, all committed evidence: RUN_DIR (serial.log, ktrace.txt, env.txt), DIR/<row>.json (checker/check.py's
reports), DIR/<row>.align.json and <row>.crosscheck.txt (host/ktrace.py's outputs), DIR/decode.txt.

The time rule (R78): at displayed tick k the main view draws what was recorded up to the end of tick k and nothing
recorded later. Everything that decides when a thing appears is worked out here, from the records, and written into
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

# What a lane interval is drawn as (R78 item 3, Q78-5). "No trace coverage" is the part of the run outside a lane's
# first and last interval.
CLASSES = ["run", "logwait", "sleep", "brief"]
RULE_TITLES = {"K1": "No contact", "K2": "Stops within the envelope", "K3": "Fault stop", "K4": "Progress"}
MUTATIONS = {"logblock": "a controller broken on purpose", "buggy-fast": "a controller broken on purpose"}
FAULT_WORDS = {"F1": "person steps in", "F2": "controller killed", "F3": "controller frozen", "F5": "slow log on"}
# The page's colours: R78's palette. Its FAIL red, #ff665e, has 5.87:1 against the surface; Q78-3 keeps the 7:1
# guard and asks for the closest red that reaches it: #ff836e (7.00:1 on the surface; the smallest CIE76 Lab
# distance from #ff665e, 13.8, among the sRGB colours that reach 7:1). tests/host/test_hero_page.py recomputes both.
R78_FAIL_RED = "#ff665e"
PALETTE = {"bg": "#090e13", "surface": "#141e28", "line": "#334453", "ink": "#f3f6f8", "dim": "#acbac7",
           "run": "#62c8ff", "person": "#ffd078", "fail": "#ff836e", "pass": "#79dfa8"}
# every text-on-background pair the page uses; each must reach 7:1
TEXT_PAIRS = [("ink", "bg"), ("ink", "surface"), ("dim", "bg"), ("dim", "surface"), ("fail", "bg"),
              ("fail", "surface"), ("pass", "bg"), ("pass", "surface"), ("person", "bg"), ("person", "surface"),
              ("bg", "fail"), ("bg", "ink")]
MIN_FONT_PX = 20
KEY_FONT_PX = 56
MAX_TRANSITION_MS = 300
STAGE = (1920, 1080)
WINDOW_TICKS = 40
CLOSING = "Results apply to these recorded runs and checked rules."
SPEEDS = (("1x (recorded speed)", 1), ("0.25x", 4), ("0.05x", 20))
EVENT_ORDER = ["person", "log_request", "log_reply", "k2_break", "slowing", "contact"]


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


def m1(um):
    c = (um + 50000) // 100000
    return "%d.%d" % (c // 10, c % 10)


def ticks_word(n):
    return "1 tick" if n == 1 else "%d ticks" % n


def wait_words(n, tick_ns):
    """'8 ticks · 80 ms of simulated time'; the milliseconds only when they are a whole number."""
    ns = n * tick_ns
    return ticks_word(n) + (" · %d ms of simulated time" % (ns // 1000000) if ns % 1000000 == 0 else "")


def worst(rules):
    """The worst of a row's rule verdicts, for the whole-run strip: FAIL, else INCONCLUSIVE, else PASS."""
    words = [r["verdict"] for r in rules if r["verdict"] is not None]
    for w in ("FAIL", "INCONCLUSIVE", "PASS"):
        if w in words:
            return w
    return "INCONCLUSIVE"


def chain_lines(rule):
    """The checker's evidence chain of a FAIL, as short lines; every number is the report's own."""
    c = rule["chain"]
    a, s = c["last_accept"], c["state"]
    out = ["Rule %s (%s) broke at tick %d." % (rule["rule"], RULE_TITLES[rule["rule"]], c["tick"]),
           "Last command accepted before that: %s." % (
               "none" if a is None else "tick %d, %d mm/s" % (a["tick"], a["velocity_mm_s"])),
           "The robot then: front at %d mm, %d mm/s, lidar reporting %d mm." % (
               s["x_um"] // 1000, s["v_um_s"] // 1000, s["range_reported_mm"]),
           "Braking started: %s." % ("never" if c["braking_start_tick"] is None else "tick %d" % c["braking_start_tick"])]
    if c["pending_log_writes"]:
        out.append("Log write waiting for its reply at that tick: %s (listed by the checker as a fact, not as the "
                   "cause)." % "; ".join(
                       "%d bytes, accepted at tick %d, %s" % (g["bytes"], g["tick"],
                                                              "never replied" if g["done_tick"] is None else
                                                              "%s at tick %d" % (g["outcome"], g["done_tick"]))
                       for g in c["pending_log_writes"]))
    else:
        out.append("No log write was waiting for its reply at that tick.")
    return out


def slowing_tick(v, contact, after):
    """The first tick after `after` at which the recorded speed is lower than the tick before; the stop the plant
    itself makes in the tick after a contact is not counted. From the plant trace only (R78: a PASS report holds no
    braking tick). None: never."""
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
               "scenario": scen["file"], "x": [int(f[2]) for f in trace], "v": [int(f[3]) for f in trace],
               "logs": [], "contact": None, "faults": [], "first_accept": None}
        seen = [int(f[1]) for f in trace if f[10] == "1"]
        for l in simd["lines"]:
            f = l.split(" ")
            if f[0] == "LOG":
                out["logs"].append([int(f[1]), int(f[2]), f[3], None if f[4] == "none" else int(f[4])])
            elif f[0] == "CONTACT":
                out["contact"] = int(f[1])
            elif f[0] == "FAULT":
                out["faults"].append({"tick": int(f[1]), "text": FAULT_WORDS.get(f[2], f[2])})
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
    out["label"] = "%s · %s" % ("SLOW LOG" if out["log_latency"] > 0 else "NORMAL LOG", row)
    out["intro"] = ("Slow log: every log write is answered %s later." % ticks_word(out["log_latency"])
                    if out["log_latency"] > 0 else "Normal log: every log write is answered in the same tick.")
    out["rules"] = [{"rule": r["rule"], "title": RULE_TITLES[r["rule"]], "verdict": r["verdict"],
                     "sentence": r["sentence"]} for r in verdict["rules"]]
    out["worst"] = worst(out["rules"])
    out["timing"] = verdict["timing"]
    out["assumptions"] = [[a["name"], a["value"]] for a in verdict["assumptions"]]
    by_rule = {r["rule"]: r for r in verdict["rules"]}
    k1, k2 = by_rule.get("K1"), by_rule.get("K2")
    failed = [r for r in verdict["rules"] if r["verdict"] == "FAIL" and r["chain"] is not None]
    head = min(failed, key=lambda r: r["chain"]["tick"]) if failed else None
    out["headline"] = (head or k2 or verdict["rules"][0])["rule"]
    out["chain"] = chain_lines(head) if head else []
    out["jump"], out["jump_what"], out["line_um"], out["line_tick"] = None, None, None, None
    if head is not None:
        out["jump"], out["jump_what"] = head["chain"]["tick"], "the tick rule %s broke" % head["rule"]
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
            out["jump"], out["jump_what"] = out["line_tick"], "the tick the robot had the least distance in hand"
    out["line_v"] = None if out["line_tick"] is None else out["v"][out["line_tick"]]
    out["marker"] = None
    if out["line_um"] is not None:
        # Q78-2: drawn from the tick K2 starts judging, while the recorded speed is the marker's speed, and from
        # the tick it is passed (the checker's first break); the page's script applies exactly this.
        out["marker"] = {"x_um": out["line_um"], "v_um_s": out["line_v"], "from": k2["facts"]["first_report_tick"],
                         "passed": k2["facts"].get("first_break_tick"),
                         "label": "Brake by here at %s m/s" % m1(out["line_v"])}
    out["slow"] = None
    if k2 is not None and k2["verdict"] in ("PASS", "FAIL"):
        own = slowing_tick(out["v"], out["contact"], k2["facts"]["first_report_tick"])
        said = k2["facts"].get("braking_start_tick") if k2["verdict"] == "FAIL" else None
        if k2["verdict"] == "FAIL" and said != own:
            raise Refused("row %s: the checker's braking tick (%s) is not the first slower tick of the plant trace "
                          "(%s)" % (row, said, own))
        if own is not None:
            out["slow"] = {"tick": own, "source": "checker" if said is not None else "recorded speed"}
    out["kernel"] = load_kernel(row, out, timeline_dir, serial_sha, ktrace_txt)
    out["events"] = build_events(out, k1, k2)
    out["result"] = result_strip(out, k1, k2, by_rule[out["headline"]])
    return out, scen, run_line


def build_events(out, k1, k2):
    """The row's findings in time order (R78 items 2 and 4): tick, kind, the finding line's text, and for the four
    kinds R78 names the flag on the trace's tick axis. Log events only when the kernel lane may be shown (R67)."""
    ev = []

    def add(tick, kind, text, flag=None, checker=False):
        ev.append({"tick": tick, "kind": kind, "text": text, "flag": flag, "level": None, "checker": checker})

    if out["appear"] is not None:
        add(out["appear"], "person", "A person steps into the aisle")
    if out["kernel"]["ok"]:
        for accept, reply, _ in out["kernel"]["sends"]:
            if reply == accept:
                add(accept, "log_request", "The controller sends a log line; the reply comes in the same tick",
                    "log request and reply")
            else:
                add(accept, "log_request", "The controller sends a log line and waits for the reply", "log request")
                add(reply, "log_reply", "The log reply arrives: waited %s" % wait_words(reply - accept, out["tick_ns"]),
                    "log reply")
    if k2 is not None and k2["verdict"] == "FAIL":
        f = k2["facts"]
        add(f["first_break_tick"], "k2_break",
            "Checker rule K2 broken at tick %d: %s m short of the stopping distance for %s m/s" % (
                f["first_break_tick"], m2(f["first_break_shortfall_um"]), m2(k2["chain"]["state"]["v_um_s"])),
            "checker: K2 break", True)
    if out["slow"] is not None:
        note = "" if out["slow"]["source"] == "checker" else " (from the recorded speed)"
        add(out["slow"]["tick"], "slowing", "Braking starts" + note, "braking starts" + note)
    if out["contact"] is not None:
        if k1 is not None and k1["verdict"] == "FAIL" and k1["facts"]["contact_tick"] == out["contact"]:
            add(out["contact"], "contact", "Checker rule K1 broken: the robot reaches the person at %s m/s" % m2(
                k1["facts"]["v_um_s"]), None, True)
        else:
            add(out["contact"], "contact", "Contact recorded")
    ev.sort(key=lambda e: (e["tick"], EVENT_ORDER.index(e["kind"])))
    for i, e in enumerate([e for e in ev if e["flag"]]):
        e["level"] = i % 3
    return ev


def result_strip(out, k1, k2, head):
    """The whole-run strip of the last tick (R78 item 2): the row's worst verdict and one short sentence whose
    numbers are the checker's. A result that fits neither sentence gets the checker's own headline sentence."""
    word = out["worst"]
    if word == "FAIL" and k1 is not None and k1["verdict"] == "FAIL":
        parts = [["t", "reached the person at "], ["n", m2(k1["facts"]["v_um_s"]) + " m/s"]]
    elif word == "PASS" and k1 is not None and k1["verdict"] == "PASS" and k2 is not None and k2["verdict"] == "PASS":
        parts = [["t", "stopped " if out["v"][-1] == 0 else "ended "], ["n", m2(k2["facts"]["final_gap_um"]) + " m"],
                 ["t", " before the person"]]
    else:
        parts = [["t", re.sub(r"^(PASS|FAIL|INCONCLUSIVE): ", "", head["sentence"])]]
    return {"word": word, "parts": parts, "text": "%s · %s" % (word, "".join(p[1] for p in parts))}


def load_kernel(row, out, timeline_dir, serial_sha, ktrace_txt):
    """The row's kernel lanes, or {"ok": False, "reason": ...}: drawn only for a complete trace whose cross-check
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
            return 3                                      # Q78-5: brief waits, never drawn as running

        def simd_class(a, b, state):
            return 0 if state == "running" else (2 if state == "receive" else 3)

        lanes, cover = {}, {}
        for name, classify in (("control", control_class), ("simd", simd_class)):
            iv = [[i[0] * 1000 + i[1], i[2] * 1000 + i[3], i[4]] for i in al["lanes"][name]]
            lanes[name] = [[a, b, classify(a, b, state)] for a, b, state in iv]
            cover[name] = [iv[0][0], iv[-1][1]]
        blocks = [{"from": s, "to": e, "bytes": w["bytes"], "accept": w["recv_tick"], "reply": w["reply_tick"],
                   "label": wait_words(w["reply_tick"] - w["recv_tick"], out["tick_ns"])}
                  for w, (s, e) in zip(own, spans) if w["reply_tick"] - w["recv_tick"] >= 1]
        kline = dict(t.split("=", 1) for t in next(l for l in ktrace_txt.split("\n") if l.startswith("row=%s " % row))
                     .split(" "))
        return {"ok": True, "reason": "", "lanes": lanes, "cover": cover, "blocks": blocks, "path": al["log_path"],
                "sends": [[w["recv_tick"], w["reply_tick"], w["bytes"]] for w in own],
                "writes": [[w["tid"], w["bytes"], w["recv_tick"], w["reply_tick"]] for w in got],
                "tolerated": al["tolerated_sends"],
                "notes": [l for l in lines if l.startswith(("A2 ", "A4 ", "tolerated sends", "send not delivered"))],
                "sha": {"kev": kline["dump_sha256"], "decoded_text": text_sha, "tracelogger": kline["tracelogger_sha256"]}}
    except (KeyError, ValueError, IndexError, StopIteration, TypeError):
        raise Refused("the alignment file or the trace report of row %s is not what host/ktrace.py writes" % row)


def comparison(rows, scens, runs):
    """R78 item 8: the comparison wording, only where the records confirm it (plan section 14.1). None unless there
    are two rows whose scenarios differ in the log device's delay alone, run with the same controller and
    simulator files, each with a control-thread log write before a recorded braking tick."""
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
                        "text": "%s: log line sent %s m from the person; braking starts %s after the log write "
                                "(tick %d%s)" % (r["label"], m2(r["person_um"] - r["x"][before[-1][0]]), ticks_word(n),
                                                 r["slow"]["tick"], "" if r["slow"]["source"] == "checker" else
                                                 ", from the recorded speed")})
    return {"same": "Same controller, same scenario; only the log device's delay differs: %s." % ", ".join(
        "%s %s" % (r["label"], ticks_word(r["log_latency"])) for r in rows), "clauses": clauses}


def demo_steps(row, speeds):
    """R78 item 5: recorded speed up to 10 ticks before the tick the checker names, 0.05x through the 20 ticks
    around it with a 2 s hold on it, then recorded speed to the end (C7: 0-500, 500-520, hold on 510)."""
    fast, slow, k, end = speeds[0], speeds[-1], row["jump"], row["ticks"]
    if k is None:
        return [{"from": 0, "to": end, "ms": fast["ms"], "label": fast["label"]}]
    a, b = max(k - 10, 0), min(k + 10, end)
    return [{"from": 0, "to": a, "ms": fast["ms"], "label": fast["label"]},
            {"from": a, "to": k, "ms": slow["ms"], "label": slow["label"]},
            {"hold": k, "ms": 2000, "label": "hold"},
            {"from": k, "to": b, "ms": slow["ms"], "label": slow["label"]},
            {"from": b, "to": end, "ms": fast["ms"], "label": fast["label"]}]


def load(run_dir, rows, verdict_dir, timeline_dir, checker_label):
    serial = read(os.path.join(run_dir, "serial.log"))
    serial_sha = sha256(serial)
    log = evidence.parse(serial.decode("latin-1"), test_owner=evidence.LAB_TEST)
    env = evidence.kv(read(os.path.join(run_dir, "env.txt")).decode("latin-1"))
    ktrace_txt = read(os.path.join(run_dir, "ktrace.txt")).decode("latin-1")
    decode = read(os.path.join(timeline_dir, "decode.txt")).decode("latin-1")
    tp = re.search(r"(?m)^traceprinter_sha256=([0-9a-f]{64})$", decode)
    loaded = [load_row(run_dir, r, verdict_dir, timeline_dir, log, serial_sha, ktrace_txt) for r in rows]
    out = [l[0] for l in loaded]
    if len({(r["ticks"], r["tick_ns"]) for r in out}) != 1:
        raise Refused("the rows do not share one clock (ticks_total and tick_ns must be equal)")
    tick_ns = out[0]["tick_ns"]
    if tick_ns % 1000000:
        raise Refused("the tick length (%d ns) is not a whole number of milliseconds: the page's speeds cannot be "
                      "stated" % tick_ns)
    speeds = [{"label": label, "ms": tick_ns // 1000000 * mult} for label, mult in SPEEDS]
    data = {"format": 2, "run": os.path.basename(os.path.normpath(run_dir)), "classes": CLASSES,
            "checker": checker_label, "rows": out, "window": WINDOW_TICKS, "closing": CLOSING, "speeds": speeds,
            "demo": {"row": out[0]["row"], "steps": demo_steps(out[0], speeds)},
            "compare": comparison(out, [l[1] for l in loaded], [l[2] for l in loaded]),
            "geom": {"left_um": -(max(r["robot_um"] for r in out) + 100000),
                     "right_um": max(max(r["person_um"] + 600000, r["x"][-1] + 300000) for r in out)},
            "sources": {"serial_log": serial_sha, "manifest": sha256(read(os.path.join(run_dir, "deploy-manifest.txt"))),
                        "traceprinter": tp.group(1) if tp else "not recorded",
                        "qemu": env.get("qemu_version", "not recorded"), "accelerator": env.get("accelerator", "?")}}
    return data


# --- the page -------------------------------------------------------------------------------------------------------

CSS = """
:root{VARS}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:var(--bg);color:var(--ink);overflow:hidden;
  font-family:system-ui,-apple-system,"Segoe UI",Helvetica,Arial,sans-serif}
#stage{position:absolute;left:0;top:0;width:1920px;height:1080px;transform-origin:0 0;background:var(--bg);
  font-size:20px;line-height:1.2;font-variant-numeric:tabular-nums}
#head{position:absolute;left:32px;top:14px;width:1856px;height:84px}
#title{font-size:40px;font-weight:800;line-height:1.1}
#premise{font-size:22px;color:var(--dim);margin-top:4px}
#modes{position:absolute;right:0;top:2px}
button{font:inherit;font-size:20px;color:var(--ink);background:var(--surface);border:2px solid var(--line);
  border-radius:8px;padding:7px 14px;margin-left:10px;cursor:pointer;font-variant-numeric:tabular-nums}
button.on{background:var(--ink);color:var(--bg);border-color:var(--ink);font-weight:700}
#replay{position:absolute;left:32px;top:100px;width:1856px;height:314px;display:flex;flex-direction:column;gap:8px}
.lane{flex:1 1 0;min-height:0;background:var(--surface);border-radius:10px;position:relative;overflow:hidden}
.lhead{position:absolute;left:12px;top:4px;width:1360px;height:28px;white-space:nowrap;overflow:hidden}
.chip{display:inline-block;font-size:20px;font-weight:700;color:var(--bg);background:var(--ink);border-radius:6px;
  padding:1px 10px;margin-right:12px}
.ltext{font-size:20px;color:var(--ink)}
.scene{position:absolute;left:12px;top:30px}
.reads{position:absolute;right:12px;top:8px;width:464px;display:flex;gap:16px;justify-content:flex-end}
.read{text-align:right}
.key{font-size:56px;font-weight:700;line-height:1;white-space:nowrap}
.cap{font-size:20px;color:var(--dim)}
.red{color:var(--fail)}
.FAIL{color:var(--fail)}.PASS{color:var(--pass)}.INCONCLUSIVE{color:var(--person)}
#band{position:absolute;left:32px;top:422px;width:1856px;height:106px}
#finding{position:absolute;left:0;top:0;width:1856px;height:106px;background:var(--surface);border-radius:10px;
  padding:10px 16px;overflow:hidden}
.ftext{font-size:30px;font-weight:700}
.cmp{font-size:22px;color:var(--dim);white-space:nowrap}
.cmp2{font-size:22px;color:var(--ink);white-space:nowrap}
.fade{opacity:0;pointer-events:none;transition:opacity 200ms linear}
.fade.on{opacity:1;pointer-events:auto}
#final{position:absolute;left:0;top:0;width:1856px;height:106px}
.frow{height:26px;display:flex;gap:24px;align-items:baseline}
.closing{font-size:22px;color:var(--ink)}
.strips{display:flex;gap:16px;height:76px;margin-top:4px}
.strip{flex:1 1 0;min-width:0;background:var(--surface);border-radius:10px;border-left:12px solid;padding:0 14px;
  display:flex;align-items:center;gap:12px;white-space:nowrap;overflow:hidden}
.sword{font-size:40px;font-weight:800}
.stext{font-size:26px;color:var(--ink)}
.snum{font-size:56px;font-weight:700;color:var(--ink);line-height:1}
#trace{position:absolute;left:32px;top:536px;width:1856px;height:396px;background:var(--surface);border-radius:10px;
  overflow:hidden}
#ttitle{position:absolute;left:14px;top:6px;font-size:24px;font-weight:700}
#legend{position:absolute;left:14px;top:36px;width:1830px;font-size:20px;color:var(--dim);white-space:nowrap}
#legend span.sw{display:inline-block;width:34px;height:18px;margin:0 8px 0 18px;vertical-align:-3px}
#tsvg{position:absolute;left:0;top:62px}
svg{display:block}
svg text{font-size:20px;fill:var(--ink)}
svg text.dim{fill:var(--dim)}
svg text.mid{font-size:22px;font-weight:700}
svg text.red{fill:var(--fail);font-weight:700}
svg text.amber{fill:var(--person);font-weight:700}
svg text.onred{fill:var(--bg);font-weight:700}
#bar{position:absolute;left:32px;top:938px;width:1856px;height:96px;display:flex;align-items:center;gap:12px}
#bar button{margin-left:0}
#play{width:104px}
#speeds{display:flex;gap:8px}
#pace{width:150px;font-size:20px;color:var(--dim)}
#scrubwrap{position:relative;width:640px;height:84px}
#scrub{position:absolute;left:0;top:34px;width:640px;height:48px;margin:0;opacity:0;cursor:pointer}
#clock{flex:1 1 0;min-width:0;text-align:right}
#foot{position:absolute;left:32px;top:1042px;width:1856px;font-size:20px;color:var(--dim)}
#ev{position:absolute;left:40px;top:40px;width:1840px;height:1000px;background:var(--surface);
  border:3px solid var(--dim);border-radius:12px;padding:16px 28px;overflow:auto;font-size:20px}
#ev h2{font-size:26px;margin:14px 0 6px}
#ev p,#ev ul,#ev ol{margin:6px 0}
#ev code{font-size:20px;color:var(--dim);word-break:break-all}
"""

JS = r"""
(function(){
"use strict";
var D=DATA,S={mode:D.rows[0].row,tick:0,play:false,demo:false,speed:0,steps:null,t0:null,pace:"",ev:false,gen:0};
var AW=1360,TW=1856,LW=230,SW=640,WIN=D.window;
function esc(s){return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");}
/* metres with two decimals from um, rounded half up in whole numbers: the generator's rule, digit for digit */
function m2(um){var c=Math.floor((um+5000)/10000),d=c%100;return Math.floor(c/100)+"."+(d<10?"0":"")+d;}
function p1(v){return v.toFixed(1);}
function rowOf(name){for(var i=0;i<D.rows.length;i++){if(D.rows[i].row===name){return D.rows[i];}}return D.rows[0];}
function rowsOf(mode){return mode==="both"?D.rows:[rowOf(mode)];}
function sx(um){return (um-D.geom.left_um)*AW/(D.geom.right_um-D.geom.left_um);}

/* playback: the displayed tick is a function of the schedule and the elapsed milliseconds, nothing else */
function span(st){return st.hold!==undefined?st.ms:(st.to-st.from)*st.ms;}
function total(steps){var t=0;for(var i=0;i<steps.length;i++){t+=span(steps[i]);}return t;}
function stepAt(steps,ms){var t=Math.max(0,ms);for(var i=0;i<steps.length;i++){var d=span(steps[i]);if(t<d){return {i:i,t:t};}t-=d;}return null;}
function tickAt(steps,ms){var a=stepAt(steps,ms),st;
  if(a===null){st=steps[steps.length-1];return st.hold!==undefined?st.hold:st.to;}
  st=steps[a.i];return st.hold!==undefined?st.hold:st.from+Math.floor(a.t/st.ms);}
function paceAt(steps,ms){var a=stepAt(steps,ms);return a===null?"":steps[a.i].label;}

/* what is drawn at tick k: only what was recorded up to the end of tick k */
function rowFrame(r,k){
  var f={row:r.row,tick:k,x_um:r.x[k],v_um_s:r.v[k],speed:m2(Math.abs(r.v[k]))+" m/s"},i,e,b,mk=r.marker;
  f.person=r.appear!==null&&k>=r.appear;
  f.contact=r.contact!==null&&k>=r.contact;
  f.gap_um=(f.person&&!f.contact)?r.person_um-r.x[k]:null;
  f.gap=f.contact?"contact":(f.gap_um===null?"":m2(Math.max(f.gap_um,0))+" m");
  f.marker=null;
  if(mk&&k>=mk.from){var passed=mk.passed!==null&&k>=mk.passed;
    if(passed||r.v[k]===mk.v_um_s){f.marker={x_um:mk.x_um,passed:passed,label:mk.label+(passed?" · passed":"")};}}
  f.event=r.intro;f.event_checker=false;f.flags=[];f.marks=[];
  for(i=0;i<r.events.length;i++){e=r.events[i];if(e.tick>k){continue;}
    f.event=e.text;f.event_checker=e.checker;f.marks.push(e.tick);
    if(e.flag){f.flags.push({tick:e.tick,label:e.flag,level:e.level,checker:e.checker});}}
  f.cut=(k+1)*1000;f.waits=[];
  if(r.kernel.ok){for(i=0;i<r.kernel.blocks.length;i++){b=r.kernel.blocks[i];
    if(b.from<f.cut){f.waits.push({from:b.from,to:Math.min(b.to,f.cut),done:k>=b.reply,label:b.label});}}}
  f.result=k>=r.ticks?r.result.text:null;
  return f;
}
function frame(mode,k){
  var rs=rowsOf(mode),kk=Math.max(0,Math.min(k,rs[0].ticks)),f={mode:mode,tick:kk,rows:[],faults:[],marks:[],compare:[]},i,j,q,seen={},m={};
  for(i=0;i<rs.length;i++){f.rows.push(rowFrame(rs[i],kk));}
  f.clock_tick="tick "+kk;f.clock_sec=m2(kk*rs[0].tick_ns/1000)+" s";
  f.win=[WIN*Math.floor(kk/WIN),WIN*Math.floor(kk/WIN)+WIN];
  f.final=kk>=rs[0].ticks;f.closing=f.final?D.closing:"";
  if(mode==="both"&&D.compare){f.compare.push(D.compare.same);
    for(i=0;i<D.compare.clauses.length;i++){if(D.compare.clauses[i].tick<=kk){f.compare.push(D.compare.clauses[i].text);}}}
  for(i=0;i<rs.length;i++){for(j=0;j<rs[i].faults.length;j++){q=rs[i].faults[j];var key=q.tick+"|"+q.text;
    if(seen[key]===undefined){seen[key]=f.faults.length;f.faults.push({tick:q.tick,text:q.text,rows:[rs[i].row]});}
    else{f.faults[seen[key]].rows.push(rs[i].row);}}
    for(j=0;j<f.rows[i].marks.length;j++){m[f.rows[i].marks[j]]=1;}}
  for(i=0;i<f.faults.length;i++){q=f.faults[i];q.label=q.text+(q.rows.length<rs.length?" ("+q.rows.join(", ")+")":"");delete q.rows;}
  for(q in m){f.marks.push(parseInt(q,10));}
  f.marks.sort(function(a,b){return a-b;});
  return f;
}

/* the replay lane: the aisle on one metre scale */
function scene(r,f,h){
  var fl=h-26,rh=h>150?72:36,o='<svg width="'+AW+'" height="'+h+'" viewBox="0 0 '+AW+' '+h+'">',x,m;
  o+='<line x1="0" y1="'+fl+'" x2="'+AW+'" y2="'+fl+'" stroke="var(--line)" stroke-width="3"/>';
  for(m=0;m*1000000<=D.geom.right_um;m++){x=sx(m*1000000);
    o+='<line x1="'+p1(x)+'" y1="'+fl+'" x2="'+p1(x)+'" y2="'+(fl+7)+'" stroke="var(--line)" stroke-width="3"/>';
    o+='<text class="dim" x="'+p1(x+6)+'" y="'+(fl+23)+'">'+m+' m</text>';}
  if(f.marker){x=sx(f.marker.x_um);
    o+='<line data-k="marker" data-x="'+p1(x)+'" data-passed="'+(f.marker.passed?1:0)+'" x1="'+p1(x)+'" y1="22" x2="'+p1(x)+'" y2="'+fl+'" stroke="'+(f.marker.passed?"var(--fail)":"var(--dim)")+'" stroke-width="3"'+(f.marker.passed?'':' stroke-dasharray="8 6"')+'/>';
    o+='<text class="'+(f.marker.passed?"red":"dim")+'" text-anchor="end" x="'+p1(x-8)+'" y="17">'+esc(f.marker.label)+'</text>';}
  var rx=sx(f.x_um-r.robot_um),fx=sx(f.x_um);
  o+='<rect data-k="robot" data-front="'+p1(fx)+'" x="'+p1(rx)+'" y="'+(fl-rh)+'" width="'+p1(fx-rx)+'" height="'+rh+'" rx="8" fill="var(--run)"/>';
  o+='<rect x="'+p1(fx-6)+'" y="'+(fl-rh)+'" width="6" height="'+rh+'" fill="var(--ink)"/>';
  if(f.person){x=sx(r.person_um);var ph=Math.round(rh*1.25),hr=Math.round(rh*0.2);
    o+='<line data-k="person" data-x="'+p1(x)+'" x1="'+p1(x)+'" y1="'+(fl-ph)+'" x2="'+p1(x)+'" y2="'+fl+'" stroke="var(--person)" stroke-width="3"/>';
    o+='<circle cx="'+p1(x+hr+2)+'" cy="'+(fl-ph+hr)+'" r="'+hr+'" fill="var(--person)"/>';
    o+='<rect x="'+p1(x+2)+'" y="'+(fl-ph+2*hr+2)+'" width="'+(2*hr)+'" height="'+(ph-2*hr-2)+'" rx="5" fill="var(--person)"/>';}
  if(f.gap_um!==null&&f.gap_um>0){var gy=fl-rh-10,x2=sx(r.person_um);
    o+='<rect x="'+p1((fx+x2)/2-48)+'" y="'+(gy-31)+'" width="96" height="24" fill="var(--surface)"/>';
    o+='<path data-k="gap" data-x1="'+p1(fx)+'" data-x2="'+p1(x2)+'" d="M'+p1(fx)+' '+(gy-6)+'V'+(gy+6)+'M'+p1(fx)+' '+gy+'H'+p1(x2)+'M'+p1(x2)+' '+(gy-6)+'V'+(gy+6)+'" stroke="var(--ink)" stroke-width="3" fill="none"/>';
    o+='<text class="mid" text-anchor="middle" x="'+p1((fx+x2)/2)+'" y="'+(gy-10)+'">'+f.gap+'</text>';}
  if(f.contact){x=sx(r.person_um);
    o+='<circle data-k="contact" data-x="'+p1(x)+'" cx="'+p1(x)+'" cy="'+(fl-rh/2)+'" r="'+(rh/2+6)+'" fill="none" stroke="var(--fail)" stroke-width="5"/>';
    o+='<text class="red" text-anchor="end" x="'+p1(x-rh/2-14)+'" y="'+(fl-rh-14)+'">contact</text>';}
  return o+'</svg>';
}

/* the kernel trace: a whole-run strip and one window of WIN ticks, both filled only up to the end of tick k */
function firstFrom(iv,p){var a=0,b=iv.length;while(a<b){var m=(a+b)>>1;if(iv[m][1]<=p){a=m+1;}else{b=m;}}return a;}
function hatch(xa,xb,y,h){var o="",x,d;for(x=xa;x<xb;x+=10){d=Math.min(h,xb-x);
  o+='<line x1="'+p1(x)+'" y1="'+(y+h)+'" x2="'+p1(x+d)+'" y2="'+p1(y+h-d)+'" stroke="var(--dim)" stroke-width="2"/>';}return o;}
function lane(iv,cov,y,h,end,p0,zs,sim,row){
  var o='<rect x="'+LW+'" y="'+y+'" width="'+(TW-LW)+'" height="'+h+'" fill="var(--bg)"/>',j,a,e,c,w,x;
  var tag=' data-l="'+(sim?"s":"c")+'" data-row="'+row+'"';
  function xw(p){return LW+(p-p0)*zs;}
  if(Math.min(end,cov[0])>p0){o+='<g data-k="nocover"'+tag+' data-to="'+Math.min(end,cov[0])+'">'+hatch(xw(p0),xw(Math.min(end,cov[0])),y,h)+'</g>';}
  if(end-Math.max(p0,cov[1])>=1/zs){o+='<g data-k="nocover"'+tag+' data-to="'+end+'">'+hatch(xw(Math.max(p0,cov[1])),xw(end),y,h)+'</g>';}
  for(j=firstFrom(iv,p0);j<iv.length&&iv[j][0]<end;j++){a=Math.max(iv[j][0],p0);e=Math.min(iv[j][1],end);c=iv[j][2];w=(e-a)*zs;x=xw(a);
    if(c===2){if(!sim){o+='<rect data-c="2" x="'+p1(x)+'" y="'+(y+h/2-3)+'" width="'+p1(w)+'" height="6" fill="none" stroke="var(--line)" stroke-width="2"/>';}}
    else if(c===3){if(!sim){o+='<rect data-c="3" x="'+p1(x)+'" y="'+(y+h/4)+'" width="'+p1(Math.max(w,1))+'" height="'+(h/2)+'" fill="var(--dim)"/>';}}
    else{o+='<rect data-k="iv"'+tag+' data-c="'+c+'" data-from="'+iv[j][0]+'" data-to="'+e+'" x="'+p1(x)+'" y="'+y+'" width="'+p1(Math.max(w,2))+'" height="'+h+'" fill="'+(sim?"var(--dim)":(c===1?"var(--fail)":"var(--run)"))+'"/>';}}
  return o;
}
function trace(f){
  var rs=rowsOf(f.mode),n=rs.length,L=n>1?{ov:10,lv:21,lane:28,sim:8,br:28}:{ov:16,lv:30,lane:100,sim:18,br:34};
  var t0=f.win[0],t1=f.win[1],p0=t0*1000,pe=t1*1000,zs=(TW-LW)/(pe-p0),H=n*24+n*(3*L.lv+L.lane+2+L.sim+L.br)+26;
  var o='<svg width="'+TW+'" height="'+H+'" viewBox="0 0 '+TW+' '+H+'">',y=0,i,j,r,fr,os,end,x,xa,xb,w,q,ly,g;
  function xw(p){return LW+(p-p0)*zs;}
  for(i=0;i<n;i++){r=rs[i];fr=f.rows[i];os=(TW-LW)/((r.ticks+1)*1000);
    o+='<text class="dim" x="14" y="'+(y+19)+'">'+(n>1?esc(r.row)+" whole run":"Whole run")+'</text>';
    o+='<rect x="'+LW+'" y="'+(y+12-L.ov/2)+'" width="'+(TW-LW)+'" height="'+L.ov+'" fill="var(--bg)"/>';
    o+='<rect data-k="ovfill" x="'+LW+'" y="'+(y+12-L.ov/2)+'" width="'+p1(fr.cut*os)+'" height="'+L.ov+'" fill="var(--line)"/>';
    for(j=0;j<fr.waits.length;j++){q=fr.waits[j];
      o+='<rect data-k="ovwait" x="'+p1(LW+q.from*os)+'" y="'+(y+12-L.ov/2)+'" width="'+p1(Math.max((q.to-q.from)*os,2))+'" height="'+L.ov+'" fill="var(--fail)"/>';}
    o+='<rect x="'+p1(LW+p0*os)+'" y="'+(y+12-L.ov/2-2)+'" width="'+p1(Math.min(pe,(r.ticks+1)*1000)*os-p0*os)+'" height="'+(L.ov+4)+'" fill="none" stroke="var(--ink)" stroke-width="2"/>';
    y+=24;}
  for(i=0;i<n;i++){r=rs[i];fr=f.rows[i];ly=y+3*L.lv;end=Math.min(fr.cut,pe);
    o+='<text x="14" y="'+(ly+L.lane/2+7)+'">'+(n>1?esc(r.label):"Controller")+'</text>';
    if(!r.kernel.ok){o+='<text class="amber" x="'+(LW+8)+'" y="'+(ly+L.lane/2+7)+'">INCONCLUSIVE: the kernel trace of this row is not shown. '+esc(r.kernel.reason)+'</text>';}
    else{
      if(n===1){o+='<text class="dim" x="14" y="'+(ly+L.lane+2+L.sim/2+7)+'">simd (simulator)</text>';}
      o+=lane(r.kernel.lanes.control,r.kernel.cover.control,ly,L.lane,end,p0,zs,false,r.row);
      o+=lane(r.kernel.lanes.simd,r.kernel.cover.simd,ly+L.lane+2,L.sim,end,p0,zs,true,r.row);
      for(j=0;j<fr.waits.length;j++){q=fr.waits[j];xa=Math.max(q.from,p0);xb=Math.min(q.to,pe);if(xb<=xa){continue;}
        w=Math.max((xb-xa)*zs,2);
        o+='<rect data-k="wait" data-row="'+r.row+'" data-from="'+q.from+'" data-to="'+q.to+'" x="'+p1(xw(xa))+'" y="'+ly+'" width="'+p1(w)+'" height="'+L.lane+'" fill="var(--fail)"/>';
        if(w>250){o+='<text class="onred" x="'+p1(xw(xa)+8)+'" y="'+(ly+L.lane/2+7)+'">waiting for log reply</text>';}
        if(q.done){g=ly+L.lane+2+L.sim+3;
          o+='<path d="M'+p1(xw(xa))+' '+g+'v5H'+p1(xw(xb))+'v-5" stroke="var(--ink)" stroke-width="2" fill="none"/>';
          o+='<text data-k="bracket" data-row="'+r.row+'" text-anchor="middle" x="'+p1(Math.max(LW+170,Math.min(TW-170,(xw(xa)+xw(xb))/2)))+'" y="'+(g+25)+'">'+esc(q.label)+'</text>';}}}
    for(j=0;j<fr.flags.length;j++){q=fr.flags[j];if(q.tick<t0||q.tick>=t1){continue;}x=xw(q.tick*1000);g=y+q.level*L.lv+L.lv-4;
      o+='<line x1="'+p1(x)+'" y1="'+(g-14)+'" x2="'+p1(x)+'" y2="'+ly+'" stroke="'+(q.checker?"var(--fail)":"var(--ink)")+'" stroke-width="2"/>';
      o+='<text data-k="flag" data-row="'+r.row+'" data-tick="'+q.tick+'"'+(q.checker?' class="red"':'')+(x+q.label.length*11+12>TW?' text-anchor="end" x="'+p1(x-6)+'"':' x="'+p1(x+6)+'"')+' y="'+g+'">'+esc(q.label)+'</text>';}
    y=ly+L.lane+2+L.sim+L.br;}
  x=Math.min(xw(Math.min(f.rows[0].cut,pe)),TW-1);
  o+='<line data-k="playhead" data-x="'+p1(x)+'" x1="'+p1(x)+'" y1="'+(n*24)+'" x2="'+p1(x)+'" y2="'+y+'" stroke="var(--ink)" stroke-width="2"/>';
  o+='<text class="dim" x="14" y="'+(y+21)+'">tick</text>';
  for(g=t0;g<=t1;g+=5){x=xw(g*1000);
    o+='<line x1="'+p1(x)+'" y1="'+y+'" x2="'+p1(x)+'" y2="'+(y+7)+'" stroke="var(--dim)" stroke-width="2"/>';
    if(g<t1&&g<=rs[0].ticks){o+='<text class="dim" x="'+p1(x+5)+'" y="'+(y+21)+'">'+g+'</text>';}}
  return o+'</svg>';
}
function scrub(f){
  var r=rowsOf(f.mode)[0],o='<svg width="'+SW+'" height="84" viewBox="0 0 '+SW+' 84">',i,x,q;
  function xs(t){return 12+(SW-24)*t/r.ticks;}
  o+='<line x1="12" y1="58" x2="'+(SW-12)+'" y2="58" stroke="var(--line)" stroke-width="6"/>';
  o+='<line x1="12" y1="58" x2="'+p1(xs(f.tick))+'" y2="58" stroke="var(--dim)" stroke-width="6"/>';
  for(i=0;i<f.marks.length;i++){x=xs(f.marks[i]);
    o+='<line data-k="mark" data-tick="'+f.marks[i]+'" x1="'+p1(x)+'" y1="46" x2="'+p1(x)+'" y2="70" stroke="var(--ink)" stroke-width="2"/>';}
  for(i=0;i<f.faults.length;i++){q=f.faults[i];x=xs(q.tick);
    o+='<line x1="'+p1(x)+'" y1="28" x2="'+p1(x)+'" y2="70" stroke="var(--person)" stroke-width="3"/>';
    o+='<text data-k="fault" data-tick="'+q.tick+'" class="dim"'+(x>SW/2?' text-anchor="end" x="'+p1(x-6)+'"':' x="'+p1(x+6)+'"')+' y="22">'+esc(q.label)+'</text>';}
  o+='<circle cx="'+p1(xs(f.tick))+'" cy="58" r="11" fill="var(--ink)"/>';
  return o+'</svg>';
}
function band(f){
  var h="",i;
  if(f.final){return "";}
  if(f.mode==="both"){
    if(f.compare.length){h+='<div class="cmp">'+esc(f.compare[0])+'</div>';}
    for(i=1;i<f.compare.length;i++){h+='<div class="cmp2">'+esc(f.compare[i])+'</div>';}
    return h;}
  return '<span class="chip">'+esc(rowOf(f.rows[0].row).label)+'</span><span class="ftext'+(f.rows[0].event_checker?" red":"")+'">'+esc(f.rows[0].event)+'</span>';
}
function strips(f){
  var h="",i,j,r,p;
  if(!f.final){return "";}
  h+='<div class="frow"><span class="cap">Whole-run result</span><span class="closing">'+esc(f.closing)+'</span></div><div class="strips">';
  for(i=0;i<f.rows.length;i++){r=rowOf(f.rows[i].row);
    h+='<div class="strip '+r.result.word+'" data-text="'+esc(r.result.text)+'"><span class="chip">'+esc(r.label)+'</span><span class="sword">'+r.result.word+'</span><span class="stext">·</span>';
    for(j=0;j<r.result.parts.length;j++){p=r.result.parts[j];h+='<span class="'+(p[0]==="n"?"snum":"stext")+'">'+esc(p[1])+'</span>';}
    h+='</div>';}
  return h+'</div>';
}
function el(id){return document.getElementById(id);}
function build(){
  var rs=rowsOf(S.mode),h="",i,r;
  for(i=0;i<rs.length;i++){r=rs[i];
    h+='<div class="lane" data-row="'+r.row+'"><div class="lhead"><span class="chip">'+esc(r.label)+'</span><span class="ltext" id="lev-'+r.row+'"></span></div>';
    h+='<div class="scene" id="scene-'+r.row+'"></div><div class="reads"><div class="read"><div class="key" id="spd-'+r.row+'"></div><div class="cap">speed</div></div>';
    h+='<div class="read"><div class="key" id="gap-'+r.row+'"></div><div class="cap">to the person</div></div></div></div>';}
  el("replay").innerHTML=h;
  el("scrub").max=rs[0].ticks;
  draw();
}
function render(f){
  var rs=rowsOf(f.mode),both=rs.length>1,i,r,fr,h="";
  for(i=0;i<rs.length;i++){r=rs[i];fr=f.rows[i];
    el("scene-"+r.row).innerHTML=scene(r,fr,both?123:284);
    el("lev-"+r.row).textContent=both?fr.event:"";
    el("lev-"+r.row).className="ltext"+(both&&fr.event_checker?" red":"");
    el("spd-"+r.row).textContent=fr.speed;
    el("gap-"+r.row).textContent=fr.gap;
    el("gap-"+r.row).className="key"+(fr.contact?" red":"");}
  el("finding").innerHTML=band(f);
  el("final").innerHTML=strips(f);
  el("final").className="fade"+(f.final?" on":"");
  el("tsvg").innerHTML=trace(f);
  el("scrubsvg").innerHTML=scrub(f);
  el("scrub").value=f.tick;
  el("ctick").textContent=f.clock_tick;
  el("csec").textContent=f.clock_sec;
  for(i=0;i<D.rows.length;i++){h+='<button data-mode="'+D.rows[i].row+'"'+(S.mode===D.rows[i].row?' class="on"':'')+'>'+esc(D.rows[i].label)+'</button>';}
  if(D.rows.length>1){h+='<button data-mode="both"'+(S.mode==="both"?' class="on"':'')+'>BOTH</button>';}
  el("modes").innerHTML=h;h="";
  for(i=0;i<D.speeds.length;i++){h+='<button data-speed="'+i+'"'+((S.play?S.pace===D.speeds[i].label:S.speed===i)?' class="on"':'')+'>'+esc(D.speeds[i].label)+'</button>';}
  el("speeds").innerHTML=h;
  el("pace").textContent=S.play?(S.demo?"demo · ":"")+S.pace:"paused";
  el("play").textContent=S.play?"Pause":"Play";
  el("ev").className="fade"+(S.ev?" on":"");
}
function draw(){
  render(frame(S.mode,S.tick));
  try{history.replaceState(null,"","#row="+S.mode+"&tick="+S.tick);}catch(e){}
}
function halt(){S.play=false;S.demo=false;S.steps=null;S.t0=null;S.pace="";}
function setTick(k){halt();S.tick=Math.max(0,Math.min(k,rowsOf(S.mode)[0].ticks));draw();}
function setMode(m){halt();S.mode=m;S.tick=Math.max(0,Math.min(S.tick,rowsOf(m)[0].ticks));build();}
function jump(){var r=rowsOf(S.mode)[0];if(r.jump!==null){setTick(r.jump);}}
function run(steps,demo){
  var id=++S.gen;
  /* one animation-frame chain per run: a callback left over from an earlier run finds another id and ends */
  function loop(ts){
    if(!S.play||S.gen!==id){return;}
    if(S.t0===null){S.t0=ts;}
    var ms=ts-S.t0,done=ms>=total(S.steps);
    S.tick=tickAt(S.steps,ms);S.pace=paceAt(S.steps,ms);
    if(done){halt();}
    draw();
    if(!done){window.requestAnimationFrame(loop);}
  }
  S.steps=steps;S.t0=null;S.play=true;S.demo=demo;S.pace=steps[0].label;draw();window.requestAnimationFrame(loop);
}
function play(){
  var end=rowsOf(S.mode)[0].ticks,sp=D.speeds[S.speed];
  if(S.tick>=end){S.tick=0;}
  run([{from:S.tick,to:end,ms:sp.ms,label:sp.label}],false);
}
function toggle(){if(S.play){halt();draw();}else{play();}}
function setSpeed(i){S.speed=i;if(S.play){halt();play();}else{draw();}}
function demo(){halt();S.mode=D.demo.row;S.tick=0;build();run(D.demo.steps,true);}
function evidence(on){S.ev=on;el("ev").className="fade"+(S.ev?" on":"");}
function fit(){var s=Math.min(window.innerWidth/1920,window.innerHeight/1080),st=el("stage");
  st.style.transform="scale("+s+")";
  st.style.left=Math.max(0,(window.innerWidth-1920*s)/2)+"px";st.style.top=Math.max(0,(window.innerHeight-1080*s)/2)+"px";}
function start(){
  var i,kv,hsh;
  el("modes").addEventListener("click",function(e){var m=e.target.getAttribute&&e.target.getAttribute("data-mode");if(m){setMode(m);}});
  el("speeds").addEventListener("click",function(e){var m=e.target.getAttribute&&e.target.getAttribute("data-speed");if(m!==null&&m!==undefined){setSpeed(parseInt(m,10));}});
  el("scrub").addEventListener("input",function(e){setTick(parseInt(e.target.value,10));});
  el("play").addEventListener("click",toggle);
  el("close").addEventListener("click",function(){evidence(false);});
  document.addEventListener("keydown",function(e){
    if(e.key===" "){e.preventDefault();toggle();}
    else if(e.key==="ArrowRight"){setTick(S.tick+1);}
    else if(e.key==="ArrowLeft"){setTick(S.tick-1);}
    else if(e.key==="f"||e.key==="F"){jump();}
    else if(e.key==="d"||e.key==="D"){demo();}
    else if(e.key==="e"||e.key==="E"){evidence(!S.ev);}
    else if(e.key==="b"||e.key==="B"){if(D.rows.length>1){setMode("both");}}
    else{for(i=0;i<D.rows.length;i++){if(e.key===D.rows[i].row.slice(-1)){setMode(D.rows[i].row);}}}});
  hsh=(window.location.hash||"").replace(/^#/,"").split("&");
  for(i=0;i<hsh.length;i++){kv=hsh[i].split("=");
    if(kv[0]==="row"&&(kv[1]==="both"?D.rows.length>1:rowOf(kv[1]).row===kv[1])){S.mode=kv[1];}
    if(kv[0]==="tick"&&/^[0-9]+$/.test(kv[1])){S.tick=parseInt(kv[1],10);}}
  S.tick=Math.max(0,Math.min(S.tick,rowsOf(S.mode)[0].ticks));
  window.addEventListener("resize",fit);fit();build();
}
window.HERO={state:S,frame:frame,render:render,tickAt:tickAt,paceAt:paceAt,total:total,setTick:setTick,setMode:setMode,
  setSpeed:setSpeed,jump:jump,demo:demo,toggle:toggle,evidence:evidence,rowOf:rowOf,geom:{AW:AW,TW:TW,LW:LW,SW:SW,WIN:WIN}};
start();
})();
"""


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def evidence_html(data):
    """The evidence panel (R68, R70 Q10, R78 item 6), hidden until E: the whole-run record. The checker's verdicts
    and chain, the sources with their hashes, the assumption list, and the rules by which the page draws."""
    s = data["sources"]
    out = ['<button id="close">Close (E)</button><h2>Evidence: the whole-run record</h2>',
           "<p>This panel holds the whole run at any tick. The main view draws only what was recorded up to the end "
           "of the displayed tick; a finding appears from its own tick on.</p>",
           "<h2>Sources</h2>",
           "<p>Plant trace recorded by simd: run <b>%s</b>, serial.log sha256 <code>%s</code>, deploy manifest sha256 "
           "<code>%s</code>.</p>" % (esc(data["run"]), s["serial_log"], s["manifest"]),
           "<p>Verdict by the checker%s, from its JSON reports of this run. The page computes no verdict; the word "
           "on a row's whole-run strip is the worst of the checker's rule verdicts for it.</p>" % (
               ", " + esc(data["checker"]) if data["checker"] else ""),
           "<p>Kernel events recorded by QNX tracelogger, decoded by QNX traceprinter (sha256 <code>%s</code>), aligned "
           "to simd's ticks by host/ktrace.py. A wait on the log is shown only where the kernel trace and simd's "
           "own LOG lines agree.</p>" % s["traceprinter"]]
    for r in data["rows"]:
        k = r["kernel"]
        out.append("<h2>%s: %s%s, %s</h2>" % (esc(r["label"]), esc(r["controller"]),
                                              ", %s" % esc(r["mutation"]) if r["mutation"] else "",
                                              esc(r["scenario"])))
        out.append("<ul>%s</ul>" % "".join(
            "<li>%s %s: <b class=\"%s\">%s</b>. %s</li>" % (
                q["rule"], esc(q["title"]), q["verdict"] or "", q["verdict"] or "does not apply", esc(q["sentence"]))
            for q in r["rules"]))
        if r["chain"]:
            out.append("<p>The checker's evidence chain:</p><ol>%s</ol>" % "".join("<li>%s</li>" % esc(c)
                                                                                 for c in r["chain"]))
        if r["marker"] is not None:
            m = r["marker"]
            out.append("<p>\"%s\": the point past which a robot at that speed can no longer stop in the distance "
                       "the checker's rule K2 asks for, placed from the checker's K2 numbers at tick %d. It is for "
                       "that one speed: it is drawn from tick %d (the lidar's first report of the person) while the "
                       "recorded speed is that speed, and %s.</p>" % (
                           esc(m["label"]), r["line_tick"], m["from"],
                           "shown as passed from tick %d, the checker's first break of K2" % m["passed"]
                           if m["passed"] is not None else "is never shown as passed: K2 held at every tick"))
        if r["slow"] is not None:
            out.append("<p>Braking starts at tick %d: %s.</p>" % (
                r["slow"]["tick"],
                "the checker's braking tick, equal to the first slower tick of the plant trace"
                if r["slow"]["source"] == "checker" else
                "from the recorded speed (the first tick after the lidar's first report that is slower than the "
                "tick before); a report without a broken rule holds no braking tick"))
        if r["first_accept"] is not None:
            out.append("<p>First command accepted by the motor: tick %d.%s</p>" % (
                r["first_accept"], " First log write of the control thread: accepted at tick %d, replied at tick %d."
                % (k["sends"][0][0], k["sends"][0][1]) if k["ok"] and k["sends"] else ""))
        if k["ok"]:
            out.append("<p>Kernel trace file sha256 <code>%s</code>; decoded text (filtered) sha256 <code>%s</code>; "
                       "tracelogger sha256 <code>%s</code>.</p>" % (k["sha"]["kev"], k["sha"]["decoded_text"],
                                                                    k["sha"]["tracelogger"]))
            out.append("<p>%s</p>" % "<br>".join(esc(n) for n in k["notes"]))
        else:
            out.append("<p>INCONCLUSIVE: the kernel trace of this row is not shown. %s</p>" % esc(k["reason"]))
        out.append("<p>Every tick and duration on this page is %s:</p><ul>%s</ul>" % (
            esc(r["timing"]), "".join("<li>%s: <code>%s</code></li>" % (esc(n), esc(v)) for n, v in r["assumptions"])))
    if data["compare"] is not None:
        out.append("<h2>The two runs side by side</h2><p>%s</p><ul>%s</ul><p>The two robots are not in the same "
                   "place at the same tick: their first commands were accepted at different ticks (above), so one "
                   "run is some ticks behind the other from the start. Compare each run with its own log write, "
                   "not tick with tick.</p>" % (
                       esc(data["compare"]["same"]),
                       "".join("<li>%s</li>" % esc(c["text"]) for c in data["compare"]["clauses"])))
    out.append("<h2>How the page draws</h2><p>The robot, the gap and every lane are placed from the recorded value "
               "of the displayed tick; nothing is drawn between ticks. %s plays one recorded tick per %d ms, the "
               "scenario's tick length in simulated seconds; a screen that refreshes more slowly skips ticks and "
               "adds none. In the kernel lane a running or waiting interval narrower than 2 px is drawn 2 px wide. "
               "No trace coverage: the part of the run for which the trace holds no state of that thread.</p>" % (
                   esc(data["speeds"][0]["label"]), data["speeds"][0]["ms"]))
    out.append("<h2>What this is</h2><p>A test of software against a simplified one-dimensional software-in-the-loop "
               "test plant, in emulation. A verdict says what happened in this one recorded run. It says nothing about "
               "a real robot, and a PASS never reaches beyond the run it was given.</p>")
    return "".join(out)


def legend_html():
    def sw(style):
        return '<span class="sw" style="%s"></span>' % style
    return ("".join([
        sw("background:var(--run)"), "Running",
        sw("background:var(--fail)"), "Waiting for log reply",
        sw("border:2px solid var(--line);height:8px;vertical-align:2px"), "Sleeping between cycles",
        sw("background:var(--dim);height:9px;vertical-align:2px"), "Brief waits (ready, sending, short device replies)",
        sw("background:repeating-linear-gradient(135deg,var(--dim) 0 2px,var(--bg) 2px 8px)"), "No trace coverage"]))


def build_html(data):
    first = data["rows"][0]
    blob = json.dumps(data, sort_keys=True, separators=(",", ":")).replace("</", "<\\/")
    css = CSS.replace("VARS", "".join("--%s:%s;" % kv for kv in sorted(PALETTE.items())))
    who = "%s%s" % (first["controller"], ", %s" % first["mutation"] if first["mutation"] else "")
    premise = ("A recorded QNX test run, in emulation: a person steps out in front of a warehouse robot driven by "
               "%s." % who if first["appear"] is not None else
               "A recorded QNX test run, in emulation: a warehouse robot driven by %s." % who)
    foot = "Recorded in emulation (QEMU, %s) · %s · press E for evidence" % (
        esc(data["sources"]["accelerator"].upper()), esc(data["checker"]) if data["checker"] else "the checker")
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>Crash-Test Lab</title><style>%s</style></head>\n<body><div id=\"stage\">"
            "<div id=\"head\"><div id=\"title\">Crash-Test Lab</div><div id=\"premise\">%s</div>"
            "<div id=\"modes\"></div></div>"
            "<div id=\"replay\"></div>"
            "<div id=\"band\"><div id=\"finding\"></div><div id=\"final\" class=\"fade\"></div></div>"
            "<div id=\"trace\"><div id=\"ttitle\">QNX kernel trace: what the controller was doing</div>"
            "<div id=\"legend\">%s</div><div id=\"tsvg\"></div></div>"
            "<div id=\"bar\"><button id=\"play\">Play</button><div id=\"speeds\"></div><div id=\"pace\"></div>"
            "<div id=\"scrubwrap\"><div id=\"scrubsvg\"></div><input id=\"scrub\" type=\"range\" min=\"0\" "
            "max=\"%d\" value=\"0\" step=\"1\"></div>"
            "<div id=\"clock\"><div class=\"key\"><span id=\"ctick\"></span> · <span id=\"csec\"></span></div>"
            "<div class=\"cap\">recorded tick · simulated seconds</div></div></div>"
            "<div id=\"foot\">%s</div><div id=\"ev\" class=\"fade\">%s</div></div>\n"
            "<script>var DATA=%s;</script>\n<script>%s</script></body></html>\n"
            % (css, esc(premise), legend_html(), first["ticks"], foot, evidence_html(data), blob, JS))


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
