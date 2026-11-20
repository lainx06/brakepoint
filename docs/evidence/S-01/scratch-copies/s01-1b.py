#!/usr/bin/env python3
"""THROWAWAY, NOT PRODUCT CODE. S-01 part 1b (R213, R214): the lab-health criteria H0-H3, the one-CPU baseline limits,
the candidate rule and the reverse-step result, read from scratch run folders (or committed matrix run folders).

  s01-1b.py health [--limits SPEC] RUN_DIR       H0-H3 against the frozen limits, and against SPEC if given
  s01-1b.py baseline RUN_DIR RUN_DIR ...         the selection limits from the one-CPU normal runs (R214 Q1 (b))
  s01-1b.py select SPEC SHIFT:REC:CMP ...        the candidate: the largest SHIFT whose REC passes H0-H3 under SPEC
                                                 and whose compare summary CMP says compare=IDENTICAL
  s01-1b.py gdb GDB_LOG ON_TICK_VADDR            reverse_step=PASS|FAIL|INCONCLUSIVE from a G step's gdb log

It reads files only and writes nothing; the caller saves what it prints. Health decides which shift is used, never a
verdict: TEST lines, accepts and log writes are printed as results only (R213 item 1). The thresholds are constants
below, each with the committed evidence it comes from.
"""

import os
import re
import sys

TICK_NS = 10000000
# H1, S5 (frozen, R33a): docs/trace-format.md:87-93, target/tests/sim_test.c:44-45, target/include/lab_judge.h:21
FROZEN_LATENESS_NS = 5000000
FROZEN_WINDOW_NS = 105000000
# H2: a STALL line is a tick gap over 30 ms (docs/trace-format.md:62); the 65 committed matrix sections have none
FROZEN_STALL_COUNT = 0
# H3: the runner's reaction to F2 (writer closed, controller exited) and F3 (controller stopped), in ticks after the
# fault tick; the 13 committed matrix runs have at most 1 (close +0 x13; exit +0 x11, +1 x2; stopped +0 x10, +1 x3)
REACTION_TICKS = 1
ROWS = ("M1", "M2", "M3", "M4", "M5")
SPEC_KEYS = ("lateness_ns", "window_ns", "stall_count", "stall_gap_us", "reaction_ticks")
FROZEN = {"lateness_ns": FROZEN_LATENESS_NS, "window_ns": FROZEN_WINDOW_NS, "stall_count": FROZEN_STALL_COUNT,
          "stall_gap_us": 0, "reaction_ticks": REACTION_TICKS}


class Bad(Exception):
    pass


def parse_spec(text):
    """'lateness_ns=..,window_ns=..,stall_count=..,stall_gap_us=..,reaction_ticks=..' -> dict; every key, once."""
    out = {}
    for part in text.split(","):
        k, sep, v = part.partition("=")
        if not sep or k not in SPEC_KEYS or k in out or not re.fullmatch(r"\d{1,12}", v):
            raise Bad("bad limits %r (need %s, each once, integers)" % (text, ",".join(SPEC_KEYS)))
        out[k] = int(v)
    if set(out) != set(SPEC_KEYS):
        raise Bad("bad limits %r (need %s)" % (text, ",".join(SPEC_KEYS)))
    for k in ("lateness_ns", "window_ns", "stall_count", "stall_gap_us"):
        if out[k] < FROZEN[k]:
            raise Bad("limit %s=%d is below the frozen value %d (R214: each limit at least the frozen value)"
                      % (k, out[k], FROZEN[k]))
    if out["reaction_ticks"] != REACTION_TICKS:
        raise Bad("reaction_ticks must stay %d (R214: H3 stays as written)" % REACTION_TICKS)
    return out


def spec_text(spec):
    return ",".join("%s=%d" % (k, spec[k]) for k in SPEC_KEYS)


def sections(path):
    """{name: [lines]} of a condensed serial log, CR stripped; Bad on a section that repeats or never ends."""
    with open(path, "rb") as f:
        text = f.read().decode("latin-1")
    out, cur = {}, None
    for raw in text.split("\n"):
        line = raw.rstrip("\r")
        if line.startswith("=== CRASHLAB BEGIN "):
            if cur is not None:
                raise Bad("section %s has no END line" % cur)
            cur = line.split(" ")[3]
            if cur in out:
                raise Bad("section %s appears twice" % cur)
            out[cur] = []
        elif line.startswith("=== CRASHLAB END ") and cur is not None:
            if line.split(" ")[3] != cur:
                raise Bad("section %s ends as %s" % (cur, line.split(" ")[3]))
            cur = None
        elif cur is not None:
            out[cur].append(line)
    if cur is not None:
        raise Bad("section %s has no END line" % cur)
    return out


def kv(tokens):
    return dict(t.split("=", 1) for t in tokens if "=" in t)


def simd_facts(lines):
    walls, stalls, accepts, logs, faults, closes, summary = [], [], [], [], {}, [], None
    for l in lines:
        f = l.split(" ")
        if f[0] == "TRACE" and len(f) == 13:
            if int(f[1]) != len(walls):
                raise Bad("TRACE ticks are not 0, 1, 2, ... (tick %s)" % f[1])
            walls.append(int(f[12]))
        elif f[0] == "STALL" and len(f) == 3:
            stalls.append((int(f[1]), f[2]))
        elif f[0] == "ACCEPT" and len(f) == 4:
            accepts.append(int(f[1]))
        elif f[0] == "LOG" and len(f) >= 3:
            logs.append((int(f[1]), int(f[2])))
        elif f[0] == "FAULT" and len(f) >= 3:
            faults[f[2]] = int(f[1])
        elif f[0] == "WRITER" and len(f) == 3 and f[2] == "close":
            closes.append(int(f[1]))
        elif f[0] == "SUMMARY":
            summary = kv(f[1:])
    if summary is None:
        raise Bad("no SUMMARY line")
    late = [walls[k] - walls[k - 1] - TICK_NS for k in range(1, len(walls))]
    win = [walls[k + 10] - walls[k] for k in range(0, len(walls) - 10)]
    return {"walls": walls, "late": late, "win": win, "stalls": stalls, "accepts": accepts, "logs": logs,
            "faults": faults, "closes": closes, "summary": summary}


def tick_or_none(v):
    return None if v in (None, "none") else int(v)


def measure(run_dir):
    """Everything health needs from one run folder: (facts, problems that make H0 fail)."""
    p = []
    log = os.path.join(run_dir, "serial.log")
    if not os.path.isfile(log) or os.path.getsize(log) == 0:
        return None, ["no serial.log, or it is empty"]
    try:
        secs = sections(log)
    except Bad as e:
        return None, ["serial.log: %s" % e]
    facts = {"rows": {}, "tests": [], "tests_line": None, "summary_txt": None}
    lab = secs.get("lab_test", [])
    facts["tests"] = [l for l in lab if l.startswith("TEST ")]
    facts["tests_line"] = next((l for l in lab if l.startswith("TESTS ")), None)
    for row in ROWS:
        s, r = secs.get("simd." + row), secs.get("runner." + row)
        if s is None or r is None:
            p.append("%s: no simd.%s or runner.%s section" % (row, row, row))
            continue
        try:
            sf = simd_facts(s)
        except Bad as e:
            p.append("simd.%s: %s" % (row, e))
            continue
        run_l = next((kv(l.split(" ")[1:]) for l in r if l.startswith("RUN ")), None)
        exit_l = next((kv(l.split(" ")[1:]) for l in r if l.startswith("EXIT ")), None)
        if run_l is None or exit_l is None:
            p.append("runner.%s: no RUN or EXIT line" % row)
            continue
        sm = sf["summary"]
        if sm.get("complete") != "1" or sm.get("lost") != "0":
            p.append("simd.%s: SUMMARY complete=%s lost=%s" % (row, sm.get("complete"), sm.get("lost")))
        if not sf["late"] or str(max(sf["late"])) != sm.get("max_lateness_ns"):
            p.append("simd.%s: SUMMARY max_lateness_ns=%s, recomputed %s" % (
                row, sm.get("max_lateness_ns"), max(sf["late"]) if sf["late"] else None))
        if str(len(sf["stalls"])) != sm.get("stall"):
            p.append("simd.%s: SUMMARY stall=%s, STALL lines %d" % (row, sm.get("stall"), len(sf["stalls"])))
        sf["fault"], sf["at"] = run_l.get("fault"), tick_or_none(run_l.get("at_tick"))
        sf["exit_tick"], sf["stopped_tick"] = tick_or_none(exit_l.get("exit_tick")), tick_or_none(
            exit_l.get("stopped_tick"))
        facts["rows"][row] = sf
    if facts["tests_line"] is None or not facts["tests_line"].startswith("TESTS total=5 "):
        p.append("lab_test: no 'TESTS total=5 ...' line")
    if len(facts["tests"]) != 5:
        p.append("lab_test: %d TEST lines, not 5" % len(facts["tests"]))
    summ = os.path.join(run_dir, "summary.txt")
    if os.path.isfile(summ):
        with open(summ, encoding="latin-1") as f:
            text = f.read()
        facts["summary_txt"] = True
        first = kv(text.split("\n", 1)[0].split(" "))
        second = kv(text.split("\n")[1].split(" ")) if text.count("\n") >= 1 else {}
        for k, want in (("exit", "0"), ("stopped_by", "guest")):
            if first.get(k) != want:
                p.append("summary.txt: %s=%s, not %s" % (k, first.get(k), want))
        for k, want in (("end_marker_lines", "1"), ("serial_dump_rc", "0"), ("image_after", "OK")):
            if second.get(k) != want:
                p.append("summary.txt: %s=%s, not %s" % (k, second.get(k), want))
    return facts, p


def reactions(facts):
    """[(row, what, ticks or None)] for every F2 and F3 row: F2 writer close and exit, F3 stopped."""
    out = []
    for row, sf in sorted(facts["rows"].items()):
        at = sf["at"]
        if sf["fault"] == "F2":
            close = next((t for t in sf["closes"] if at is not None and t >= at), None)
            out.append((row, "F2 writer close", None if close is None or at is None else close - at))
            out.append((row, "F2 exit", None if sf["exit_tick"] is None or at is None else sf["exit_tick"] - at))
        elif sf["fault"] == "F3":
            out.append((row, "F3 stopped",
                        None if sf["stopped_tick"] is None or at is None else sf["stopped_tick"] - at))
    return out


def worst(facts):
    late = max((max(sf["late"]), row) for row, sf in facts["rows"].items())
    win = max((max(sf["win"]), row) for row, sf in facts["rows"].items())
    stalls = [(row, t, ms) for row, sf in sorted(facts["rows"].items()) for t, ms in sf["stalls"]]
    gap_us = max([int(ms.replace(".", "")) for _r, _t, ms in stalls] or [0])
    return late, win, stalls, gap_us


def judge(facts, h0_problems, spec):
    """[(criterion, verdict, text)] for H0-H3 under spec."""
    out = [("H0", "FAIL" if h0_problems else "PASS",
            "; ".join(h0_problems) if h0_problems else "complete: 5 rows, 5 TEST lines, every SUMMARY complete=1 lost=0"
            + (", summary.txt exit=0 guest end_marker=1 dump=0 image OK" if facts["summary_txt"] else
               " (no summary.txt: serial log only)"))]
    if len(facts["rows"]) != len(ROWS):
        return out + [(h, "INCONCLUSIVE", "not every row could be read") for h in ("H1", "H2", "H3")]
    late, win, stalls, gap_us = worst(facts)
    ok1 = late[0] <= spec["lateness_ns"] and win[0] <= spec["window_ns"]
    out.append(("H1", "PASS" if ok1 else "FAIL", "max lateness %d ns (%s) <= %d; max 10-tick window %d ns (%s) <= %d"
                % (late[0], late[1], spec["lateness_ns"], win[0], win[1], spec["window_ns"])))
    ok2 = len(stalls) <= spec["stall_count"] and gap_us <= spec["stall_gap_us"]
    out.append(("H2", "PASS" if ok2 else "FAIL", "STALL lines %d <= %d; largest gap %d us <= %d%s" % (
        len(stalls), spec["stall_count"], gap_us, spec["stall_gap_us"],
        "; " + ", ".join("%s tick %d %s ms" % s for s in stalls) if stalls else "")))
    rs = reactions(facts)
    if len(rs) != 3:
        out.append(("H3", "INCONCLUSIVE", "expected one F2 row and one F3 row, found %d reaction values" % len(rs)))
    elif any(v is None for _r, _w, v in rs):
        out.append(("H3", "FAIL", "a reaction never happened: " + ", ".join(
            "%s %s %s" % (r, w, "none" if v is None else "+%d" % v) for r, w, v in rs)))
    else:
        ok3 = all(0 <= v <= spec["reaction_ticks"] for _r, _w, v in rs)
        out.append(("H3", "PASS" if ok3 else "FAIL", ", ".join("%s %s +%d" % (r, w, v) for r, w, v in rs)
                    + " (each <= %d)" % spec["reaction_ticks"]))
    return out


def results_only(facts):
    """Printed as results, never used to choose the shift (R213)."""
    out = []
    for row, sf in sorted(facts["rows"].items()):
        acc = sf["accepts"]
        gaps = [b - a for a, b in zip(acc, acc[1:])]
        expired = next((t for t, n in sf["logs"] if n == 14), None)
        out.append("result %s: accepts=%d first=%s last=%s max_accept_gap_ticks=%s log_writes=%s "
                   "first_14_byte_log_write_tick=%s" % (
                       row, len(acc), acc[0] if acc else "none", acc[-1] if acc else "none",
                       max(gaps) if gaps else "none", " ".join("%d:%d" % x for x in sf["logs"]) or "none",
                       "none" if expired is None else expired))
    out += ["result %s" % t for t in facts["tests"]]
    out.append("result %s" % (facts["tests_line"] or "TESTS none"))
    return out


def cmd_health(argv):
    spec = None
    if argv[:1] == ["--limits"]:
        spec, argv = parse_spec(argv[1]), argv[2:]
    if len(argv) != 1:
        raise Bad("usage: health [--limits SPEC] RUN_DIR")
    facts, p = measure(argv[0])
    print("health run=%s" % os.path.basename(os.path.normpath(argv[0])))
    if facts is None:
        for name, sp in (("frozen", FROZEN), ("select", spec)):
            if sp is None:
                continue
            print("H0[%s] FAIL %s" % (name, "; ".join(p)))
            for h in ("H1", "H2", "H3"):
                print("%s[%s] INCONCLUSIVE the serial log could not be read" % (h, name))
            print("health_%s=FAIL limits=%s" % (name, spec_text(sp)))
        return 0
    for name, sp in (("frozen", FROZEN), ("select", spec)):
        if sp is None:
            continue
        res = judge(facts, p, sp)
        for h, v, t in res:
            print("%s[%s] %s %s" % (h, name, v, t))
        print("health_%s=%s limits=%s" % (name, "PASS" if all(v == "PASS" for _h, v, _t in res) else "FAIL",
                                           spec_text(sp)))
    for l in results_only(facts):
        print(l)
    return 0


def cmd_baseline(argv):
    """R214 Q1 (b): each limit = max(frozen value, the worst one-CPU normal run). H0 must pass on every input."""
    if len(argv) < 1:
        raise Bad("usage: baseline RUN_DIR ...")
    spec = dict(FROZEN)
    for d in argv:
        facts, p = measure(d)
        if facts is None or p or len(facts["rows"]) != len(ROWS):
            raise Bad("baseline run %s does not pass H0 (%s): no limits computed" % (d, "; ".join(p) or "rows"))
        late, win, stalls, gap_us = worst(facts)
        print("baseline run=%s max_lateness_ns=%d (%s) max_window_ns=%d (%s) stall_lines=%d largest_stall_gap_us=%d"
              % (os.path.basename(os.path.normpath(d)), late[0], late[1], win[0], win[1], len(stalls), gap_us))
        spec["lateness_ns"] = max(spec["lateness_ns"], late[0])
        spec["window_ns"] = max(spec["window_ns"], win[0])
        spec["stall_count"] = max(spec["stall_count"], len(stalls))
        spec["stall_gap_us"] = max(spec["stall_gap_us"], gap_us)
    print("HEALTH-LIMITS %s" % spec_text(spec))
    return 0


def read_kv_lines(path, key):
    try:
        with open(path, encoding="latin-1") as f:
            return [l.rstrip("\n") for l in f if l.startswith(key)]
    except OSError:
        return []


def cmd_select(argv):
    """The candidate (R213 item 1): the largest shift whose recording passes H0-H3 under the committed selection
    limits and whose replay compares IDENTICAL. Prints one line per shift, then candidate=<shift>|none."""
    if len(argv) < 2:
        raise Bad("usage: select SPEC SHIFT:REC_DIR:COMPARE_SUMMARY ...")
    spec = parse_spec(argv[0])
    passing = []
    for item in argv[1:]:
        shift, rec, cmp_file = item.split(":", 2)
        if shift not in ("0", "1", "2", "3"):
            raise Bad("shift %r: the sweep has fixed shifts only" % shift)
        facts, p = measure(rec)
        if facts is None:
            health = "FAIL"
        else:
            health = "PASS" if all(v == "PASS" for _h, v, _t in judge(facts, p, spec)) else "FAIL"
        cmp_lines = read_kv_lines(cmp_file, "compare=")
        cmp = cmp_lines[-1].split("=", 1)[1].split(" ")[0] if len(cmp_lines) == 1 else "MISSING"
        ok = health == "PASS" and cmp == "IDENTICAL"
        print("select shift=%s health_select=%s compare=%s -> %s" % (shift, health, cmp, "eligible" if ok else "no"))
        if ok:
            passing.append(int(shift))
    print("candidate=%s limits=%s" % (max(passing) if passing else "none", spec_text(spec)))
    return 0


GDB_ICOUNT = re.compile(r"instruction count = (\d+)\s*$")
GDB_RIP = re.compile(r"^rip\s+(0x[0-9a-f]+)\s")


def cmd_gdb(argv):
    """reverse_step from the gdb log of a G step: PASS when, after reverse-continue from hit 2, rip is on_tick and the
    instruction count is hit 1's (R213 item 2); FAIL when the values are there and differ; INCONCLUSIVE otherwise."""
    if len(argv) != 2:
        raise Bad("usage: gdb GDB_LOG ON_TICK_VADDR")
    want = int(argv[1], 16)
    marks = {}
    cur = None
    try:
        with open(argv[0], encoding="latin-1") as f:
            lines = f.read().split("\n")
    except OSError:
        lines = []
    for l in lines:
        if l.startswith("== "):
            cur = l[3:].strip()
            marks[cur] = {}
            continue
        if cur is None:
            continue
        m = GDB_RIP.match(l)
        if m and "rip" not in marks[cur]:
            marks[cur]["rip"] = int(m.group(1), 16)
        m = GDB_ICOUNT.search(l)
        if m and "icount" not in marks[cur]:
            marks[cur]["icount"] = int(m.group(1))
    h1, h2, rc = marks.get("hit 1", {}), marks.get("hit 2", {}), marks.get("after reverse-continue", {})
    need = [("hit 1", h1, "rip"), ("hit 1", h1, "icount"), ("hit 2", h2, "icount"), ("after", rc, "rip"),
            ("after", rc, "icount")]
    missing = ["%s %s" % (n, k) for n, d, k in need if k not in d]
    if missing:
        verdict = "INCONCLUSIVE"
        why = "missing from the gdb log: " + ", ".join(missing)
    else:
        ok = rc["rip"] == want and h1["rip"] == want and rc["icount"] == h1["icount"] and h2["icount"] > h1["icount"]
        verdict = "PASS" if ok else "FAIL"
        why = "hit1 rip=0x%x icount=%d; hit2 icount=%d; after reverse-continue rip=0x%x icount=%d; on_tick=0x%x" % (
            h1["rip"], h1["icount"], h2["icount"], rc["rip"], rc["icount"], want)
    print("reverse_step=%s %s" % (verdict, why))
    return 0


def main(argv):
    cmds = {"health": cmd_health, "baseline": cmd_baseline, "select": cmd_select, "gdb": cmd_gdb}
    if not argv or argv[0] not in cmds:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        return cmds[argv[0]](argv[1:])
    except Bad as e:
        print("s01-1b: refused: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
