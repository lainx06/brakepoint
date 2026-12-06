#!/usr/bin/env python3
"""throwaway, not product code (T-11, NEXT 101 item 2; plan.md Q-P7 "The readout"; R366 items 7 and 12; R371 on A6).

The readout of T-11's two blocks, from the committed copies only (docs/evidence/T-11/runs/, made by copy_runs.py and
tied to the originals by copy_runs.py --check and readcheck.py), the committed T-04b matrix runs
(docs/evidence/T-04b/runs/<run>/serial.log), docs/evidence/T-11/probe-expect.txt and the committed scenario files under
target/tests/. It gives no verdict on any run (T-12 judges every new-form and 2D run with checker-v8); it prints facts,
compares contract_probe's lines with the contract's expected results, and checks each section's lines against
docs/trace-format.md. stdlib only; no network; no AI; reads only; serial lines are the excerpts' (\\r already removed).
Usage (repository root):
  python3 -I -B docs/evidence/T-11/readout.py > docs/evidence/T-11/readout/readout.txt
  (--root DIR reads the same relative paths under DIR: the tries' planted copies.)

Per row of the 2D block (a-ref, a-stp, c-ref, c-stp, t-ref, t-stp, p-2d, p-1d5, p-4, long), the plan's Q-P7 lines:
simd's, the runner's and the row's rc; the runner's RUN `scenario_sha256` against simd's SCENARIO `sha256` (the
snapshot) and the committed file's, RUN's `prefix` (contract-5 runs, R368) against LAUNCH's; LAUNCH; the ticks
recorded; the contact tick and each CONTACT line; the goal's first tick or none; the heading change (largest minus
smallest unwrapped `heading`, in binary-angle units, degrees and radians) and the largest |w|; the ACCEPT lines with a
nonzero yaw rate. For steer_probe's rows the turn (R371): a row whose run ends before tick 100 prints the heading
change with that reason (c-stp: d-contact's 50 ticks). For `long`: the record memory from pidin's own output (R366
item 12: the figure as pidin printed it, or "not measured"), and the serial dump time between the two mono_ns lines,
each with its assumptions.
PROBE (R366 item 7): each contract_probe row's output (its od dump in the serial log) against probe-expect.txt for its
kind, as tests/host/test_t11_probes.py C1 reads the table: PROBE lines only, the table's cases in its order, each with
the table's pairs; and the runner's EXIT line `controller=exited:0`. `PROBE=PASS|FAIL|INCONCLUSIVE` (scope: the three
probe rows of this boot).
FORMAT (NEXT 101 item 3): every line of each row's simd section against docs/trace-format.md: the 2D form ("The 2D
form") for the 2D rows and the T-07 form's 1D lines for p-1d5 and p-4: SCENARIO then LAUNCH; per tick k = 0 ..
ticks_total: STALL (if any), TRACE k, CYCLE k, the tick's CONTACT lines, then its events (FAULT, DENIED, WRITER,
CLIENT, ACCEPT, LOG) each with tick k; SUMMARY last, its counts the section's; the TRACE fields' kinds and ranges, the
`contact` and `goal` flags never going back to 0, each CONTACT's position and heading its tick's TRACE values, the first
CONTACT at the contact tick, the person's first and the obstacles in id order, each at most once; no ACCEPT or WRITER
line at or after ticks_total. `FORMAT=PASS|FAIL|INCONCLUSIVE` (scope: the 2D block's ten sections). The 6.A sections
are checked with the 1D grammar as information (`FORMAT6A=`).
6.A (information, no verdict): per matrix and row M1-M5, the plant lines (SCENARIO, TRACE without `wall_ns`, CONTACT,
ACCEPT, WRITER, LOG, FAULT, SUMMARY without `stall` and `max_lateness_ns`) beside the same lines of each committed
T-04b run of that controller, as equal or the first difference; once as the plan words it, and once with FAULT's
`pgid=<n>` set aside (a process group id, new on every boot).
Last line: `A6=PASS` when every input is present and whole, every row's facts were found, PROBE=PASS and FORMAT=PASS;
`A6=FAIL` when PROBE or FORMAT is FAIL; `A6=INCONCLUSIVE "<reason>"` otherwise. A6 here is the card's acceptance item
for the readout (the blocks finished and the readout printed what A6 asks); it is not a verdict on any run.
"""

import hashlib
import math
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
RUN2D = "t11-2d-20261205T193121Z"
RUNS6A = {"reference": "m-reference-20261205T212324Z", "logblock": "m-logblock-20261205T212713Z",
          "contract-only-1": "m-contract-only-1-20261205T213101Z", "ai-patch-1": "m-ai-patch-1-20261205T213444Z",
          "ai-patch-2": "m-ai-patch-2-20261205T213817Z"}
COMMITTED = {"reference": ("matrix-reference-20261117T045233Z", "matrix-reference-20261117T223046Z"),
             "logblock": ("matrix-logblock-20261117T045803Z", "matrix-logblock-20261117T223608Z"),
             "contract-only-1": ("matrix-contract-only-1-20261118T044640Z",),
             "ai-patch-1": ("matrix-ai-patch-1-20261117T165358Z", "matrix-ai-patch-1-20261117T224649Z"),
             "ai-patch-2": ("matrix-ai-patch-2-20261117T225154Z",)}
ROWS = [("a-ref", "reference", "fixtures2d/d-aisle.scn"), ("a-stp", "steer_probe", "fixtures2d/d-aisle.scn"),
        ("c-ref", "reference", "fixtures2d/d-contact.scn"), ("c-stp", "steer_probe", "fixtures2d/d-contact.scn"),
        ("t-ref", "reference", "fixtures2d/d-turn.scn"), ("t-stp", "steer_probe", "fixtures2d/d-turn.scn"),
        ("p-2d", "contract_probe", "fixtures2d/d-aisle.scn"), ("p-1d5", "contract_probe", "fixtures-t11/v5-1d.scn"),
        ("p-4", "contract_probe", "fixtures/s1.scn"), ("long", "reference", "fixtures-t11/d-long.scn")]
FORM = {"a-ref": (5, "2d"), "a-stp": (5, "2d"), "c-ref": (5, "2d"), "c-stp": (5, "2d"), "t-ref": (5, "2d"),
        "t-stp": (5, "2d"), "p-2d": (5, "2d"), "p-1d5": (5, "1d"), "p-4": (4, "1d"), "long": (5, "2d")}
KIND = {"p-2d": "2d", "p-1d5": "1d5", "p-4": "4"}
TURN_FIRST = 100   # steer_probe's first yaw-rate tick (target/tests/steer_probe.c; R371)
N = r"(0|[1-9][0-9]*)"
S = r"(0|-?[1-9][0-9]*)"
SC1 = (r"SCENARIO sha256=[0-9a-f]{64} file=\S+ name=\S+ ticks_total=%s robot_start_mm=%s person_x_mm=%s "
       r"person_appear_tick=(%s|none) lidar_latency_ticks=%s accel_mm_s2=%s brake_mm_s2=%s log_latency_ticks=%s "
       r"f4_at_tick=(%s|none)" % (N, S, S, N, N, N, N, N, N))
CONSTS = r" robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10"
FKEYS = r"( (f6_at_tick|f6_ticks|f6_variant|f7_at_tick|f7_ticks|f7_priority|f7_threads|f8_at_tick)=\S+)*"
SC_1D4 = re.compile("^" + SC1 + CONSTS + " mode=live$")
SC_1D5 = re.compile("^" + SC1 + " contract_version=5" + FKEYS + CONSTS + " mode=live$")
SC_2D = re.compile("^" + SC1 + " contract_version=5" + FKEYS + r" plant=2d robot_start_y_mm=%s robot_heading_mdeg=%s "
                   r"person_y_mm=%s person_radius_mm=%s yaw_accel_mrad_s2=%s( obstacle=%s(,%s)+)* goal=%s,%s,%s,%s" %
                   (S, S, S, N, N, S, S, S, S, S, S) + CONSTS + " robot_width_mm=500 wmax_mrad_s=2000 mode=live$")
STATES = ("IDLE", "OK", "EXPIRED", "DISCONNECTED")
EVENT_RE = [
    re.compile(r"^FAULT (\d+) (F1 person_x_mm=%s|F2 signal=SIGKILL pgid=%s sent=[01]|F3 signal=SIGSTOP pgid=%s "
               r"sent=[01]|F4 at_tick=%s|F5 log_latency_ticks=%s|F6 event=onset variant=[ab] ticks=(%s|none)|F6 "
               r"event=end variant=[ab]|F7 priority=%s threads=%s ticks=(%s|none)|F8 signal=SIGKILL pgid=%s "
               r"sent=[01])$" % (S, N, N, N, N, N, N, N, N, N)),
    re.compile(r"^DENIED (\d+) device=(motor|ctl) pid=%s type=\S+ result=[A-Z]+ writer_held=[01]$" % N),
    re.compile(r"^WRITER (\d+) (open|close)( uid=-?[0-9]+ gid=-?[0-9]+ type=\S+)?$"),
    re.compile(r"^CLIENT (\d+) device=(motor|lidar|log|scan) access=(r|w|rw|none) pid=%s uid=-?[0-9]+ gid=-?[0-9]+ "
               r"type=\S+$" % N),
    re.compile(r"^LOG (\d+) %s (replied|lost|unblocked|closed|end) (%s|none)$" % (N, N)),
]
ACC2 = re.compile(r"^ACCEPT (\d+) %s %s %s$" % (N, S, S))
ACC1 = re.compile(r"^ACCEPT (\d+) %s %s$" % (N, S))
CYC = re.compile(r"^CYCLE (\d+) deadline_ns=%s wall_ns=%s done_ns=%s msgs=%s$" % (N, N, N, N))
STALL = re.compile(r"^STALL (\d+) [0-9]+\.[0-9]{3}$")
CON2 = re.compile(r"^CONTACT (\d+) with=(person|[1-9]|1[0-6]) x_um=%s y_um=%s heading=%s$" % (S, S, N))
CON1 = re.compile(r"^CONTACT (\d+) %s %s$" % (S, S))
SUMM = re.compile(r"^SUMMARY ticks=%s trace=%s accept=%s writer=%s stall=%s log=%s fault=%s contact=(%s|none) "
                  r"max_lateness_ns=%s lost=%s complete=[01]$" % (N, N, N, N, N, N, N, N, S, N))
ASSUME = ("in emulation, under these assumptions: QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18, the pinned binary) with "
          "TCG (-accel tcg -cpu max), two virtual CPUs, 1 GiB, no -icount, the serial port to a file on the host "
          "(-serial file:), the host a WSL2 Linux 6.18.58.1 on the owner's PC with nothing else run beside the block "
          "as far as the record shows, one run on one boot (no repeat), the guest's CLOCK_MONOTONIC (mono_ns)")
problems_inputs = []


def sha(b):
    return hashlib.sha256(b).hexdigest()


def rd(root, rel):
    try:
        with open(os.path.join(root, rel), "rb") as f:
            return f.read()
    except OSError:
        problems_inputs.append("missing " + rel)
        return None


def excerpt_lines(b):
    """[(line number or None, text)] from an excerpt."""
    out = []
    for l in b.decode("latin-1").split("\n"):
        m = re.match(r"([0-9]+): (.*)$", l)
        if m:
            out.append((int(m.group(1)), m.group(2)))
        elif l.startswith("[") or l.startswith("#") or l == "":
            out.append((None, l))
        else:
            out.append((None, "?" + l))
    return out


def plain_lines(b):
    ls = b.decode("latin-1").split("\n")
    if ls and ls[-1] == "":
        ls.pop()
    return [(i + 1, l[:-1] if l.endswith("\r") else l) for i, l in enumerate(ls)]


def section(ls, name):
    """(body lines, rc) of the one section `name`, or (None, why)."""
    b = [i for i, (_, t) in enumerate(ls) if t == "=== CRASHLAB BEGIN " + name]
    e = [i for i, (_, t) in enumerate(ls) if re.fullmatch(r"=== CRASHLAB END %s rc=-?[0-9]+" % re.escape(name), t)]
    if len(b) != 1 or len(e) != 1 or e[0] < b[0]:
        return None, "%d BEGIN and %d END lines" % (len(b), len(e))
    return [t for _, t in ls[b[0] + 1:e[0]]], int(ls[e[0]][1].rsplit("rc=", 1)[1])


def dump(ls, name):
    b = [i for i, (_, t) in enumerate(ls) if re.fullmatch(r"=== CRASHLAB DUMP BEGIN %s [0-9]+" % re.escape(name), t)]
    e = [i for i, (_, t) in enumerate(ls) if t == "=== CRASHLAB DUMP END " + name]
    if len(b) != 1 or len(e) != 1 or e[0] < b[0]:
        return None
    want = int(ls[b[0]][1].rsplit(" ", 1)[1])
    try:
        data = bytes(int(x, 16) for _, t in ls[b[0] + 1:e[0]] for x in t.split())
    except ValueError:
        return None
    return data if len(data) == want else None


def kv(line):
    return dict(w.split("=", 1) for w in line.split()[1:] if "=" in w)


def check_section(body, contract, plant, label):
    """the format problems of one simd section (docs/trace-format.md), each tagged F-<kind>."""
    p = []
    if len(body) < 3:
        return ["F-short: %d lines" % len(body)]
    sc = {"2d": SC_2D, "1d": SC_1D5 if contract == 5 else SC_1D4}[plant]
    if not sc.match(body[0]):
        p.append("F-scenario: %r" % body[0][:120])
    ticks_total = int(kv(body[0]).get("ticks_total", "-1")) if body[0].startswith("SCENARIO ") else -1
    if body[1] != "LAUNCH prefix=/dev/sim contract=%d plant=%s" % (contract, plant):
        p.append("F-launch: %r" % body[1])
    if not SUMM.match(body[-1]):
        p.append("F-summary: %r" % body[-1][:120])
    nf = 50 if plant == "2d" else 12
    con_re, acc_re = (CON2, ACC2) if plant == "2d" else (CON1, ACC1)
    k, i, count = -1, 2, {"trace": 0, "accept": 0, "writer": 0, "stall": 0, "log": 0, "fault": 0}
    trace = {}
    contact_tick, first_con, seen_with, last_order, cflag, gflag = None, None, set(), {}, 0, 0
    n_end = len(body) - 1
    while i < n_end:
        t = body[i]
        m = STALL.match(t)
        if m:
            count["stall"] += 1
            if int(m.group(1)) != k + 1:
                p.append("F-stall-tick: %r after tick %d" % (t, k))
            i += 1
            t = body[i] if i < n_end else ""
        w = t.split()
        if not w or w[0] != "TRACE":
            p.append("F-order: %r where TRACE %d belongs" % (t[:80], k + 1))
            break
        k += 1
        count["trace"] += 1
        if len(w) != nf + 1 or w[1] != str(k):
            p.append("F-trace-fields: tick %d has %d fields, tick word %s" % (k, len(w) - 1, w[1] if len(w) > 1 else
                                                                              None))
            break
        f = w[1:]
        num = all(re.fullmatch(S, x) for j, x in enumerate(f) if j != 4)
        if not num or f[4] not in STATES:
            p.append("F-trace-kinds: tick %d" % k)
            break
        fi = [0 if j == 4 else int(x) for j, x in enumerate(f)]
        if fi[8] not in (0, 1) or fi[9] not in (0, 1) or fi[10] not in (0, 1) or fi[0] < 0 or fi[-1] < 0:
            p.append("F-trace-flags: tick %d" % k)
        if fi[10] < cflag:
            p.append("F-contact-flag: back to 0 at tick %d" % k)
        cflag = fi[10]
        if fi[10] == 1 and contact_tick is None:
            contact_tick = k
        if plant == "2d":
            y, hd, wv, goal, beams = fi[11], fi[12], fi[13], fi[15], fi[16:49]
            if not 0 <= hd <= 4294967295 or wv % 200 != 0 or goal not in (0, 1) or \
                    any(not 0 <= b <= 10000 for b in beams) or not 0 <= fi[5] <= 10000:
                p.append("F-trace-2d: tick %d (heading %d, w %d, goal %d, beams %d..%d)" % (k, hd, wv, goal,
                                                                                           min(beams), max(beams)))
            if goal < gflag:
                p.append("F-goal-flag: back to 0 at tick %d" % k)
            gflag = goal
            trace[k] = (fi[1], y, hd)
        i += 1
        m = CYC.match(body[i]) if i < n_end else None
        if not m or int(m.group(1)) != k:
            p.append("F-cycle: %r after TRACE %d" % (body[i][:80] if i < n_end else None, k))
            break
        i += 1
        while i < n_end and body[i].startswith("CONTACT "):
            m = con_re.match(body[i])
            if not m or int(m.group(1)) != k:
                p.append("F-contact-line: %r at tick %d" % (body[i][:80], k))
            elif plant == "2d":
                wth = m.group(2)
                if first_con is None:
                    first_con = k
                if (int(m.group(3)), int(m.group(4)), int(m.group(5))) != trace[k]:
                    p.append("F-contact-pos: %r is not tick %d's TRACE" % (body[i][:80], k))
                order = 0 if wth == "person" else int(wth)
                if wth in seen_with or (k in last_order and order <= last_order[k]):
                    p.append("F-contact-order: %r" % body[i][:80])
                seen_with.add(wth)
                last_order[k] = order
            i += 1
        while i < n_end and body[i].split()[:1] in (["FAULT"], ["DENIED"], ["WRITER"], ["CLIENT"], ["ACCEPT"],
                                                   ["LOG"]):
            t = body[i]
            kind = t.split()[0]
            m = acc_re.match(t) if kind == "ACCEPT" else next((r.match(t) for r in EVENT_RE if r.match(t)), None)
            if not m or int(m.group(1)) != k:
                p.append("F-event: %r at tick %d" % (t[:100], k))
            elif kind == "ACCEPT" and (k >= ticks_total or (plant == "2d" and abs(int(m.group(4))) > 2000)):
                p.append("F-accept: %r (ticks_total %d)" % (t[:80], ticks_total))
            elif kind == "WRITER" and k >= ticks_total:
                p.append("F-writer-end: %r" % t[:80])
            elif kind == "CLIENT" and "device=scan" in t and plant != "2d":
                p.append("F-scan-1d: %r" % t[:80])
            key = {"ACCEPT": "accept", "WRITER": "writer", "LOG": "log", "FAULT": "fault"}.get(kind)
            if key:
                count[key] += 1
            i += 1
    if i != n_end and not p:
        p.append("F-trailing: %r" % body[i][:80])
    if k != ticks_total:
        p.append("F-ticks: the last TRACE is tick %d, ticks_total %d" % (k, ticks_total))
    sm = kv(body[-1]) if body[-1].startswith("SUMMARY ") else {}
    for key in count:
        if sm.get(key) != str(count[key]):
            p.append("F-summary-%s: SUMMARY %s=%s, the section holds %d" % (key, key, sm.get(key), count[key]))
    if sm.get("contact") != (str(contact_tick) if contact_tick is not None else "none"):
        p.append("F-summary-contact: SUMMARY contact=%s, the first TRACE contact tick %s" % (sm.get("contact"),
                                                                                          contact_tick))
    if plant == "2d" and first_con != contact_tick:
        p.append("F-contact-first: the first CONTACT line's tick %s, the contact tick %s" % (first_con, contact_tick))
    return p


def facts_2d(body):
    """heading change and other plant facts of a 2D section."""
    heads, ws, goal, cons, acc_yaw, acc, clients = [], [], None, [], [], 0, {}
    for t in body:
        w = t.split()
        if w and w[0] == "TRACE" and len(w) == 51:
            heads.append(int(w[13]))
            ws.append(int(w[14]))
            if w[16] == "1" and goal is None:
                goal = int(w[1])
        elif w and w[0] == "CONTACT":
            cons.append(t)
        elif w and w[0] == "CLIENT" and len(w) > 2:
            clients[w[2]] = clients.get(w[2], 0) + 1
        elif w and w[0] == "ACCEPT" and len(w) == 5:
            acc += 1
            if int(w[4]) != 0:
                acc_yaw.append(t)
    acc_u, prev, seen = 0, None, []
    for h in heads:
        acc_u = h if prev is None else acc_u + ((h - prev + 2 ** 31) % 2 ** 32 - 2 ** 31)
        prev = h
        seen.append(acc_u)
    change = (max(seen) - min(seen)) if seen else None
    return {"change": change, "wmax": max((abs(x) for x in ws), default=None), "goal": goal, "contacts": cons,
            "acc": acc, "acc_yaw": acc_yaw, "clients": clients}


def probe_table(text):
    table = {k: [] for k in ("2d", "1d5", "4")}
    bad = []
    for n, line in enumerate(text.splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        w = line.split()
        kinds = w[0].split(",") if w else []
        if len(w) < 3 or not set(kinds) <= set(table) or not re.fullmatch(r"c\d\d(e\d+)?", w[1]) or \
                any(not re.fullmatch(r"[a-z_0-9]+=\S+", x) for x in w[2:]):
            bad.append("P-table: line %d does not parse" % n)
            continue
        for k in kinds:
            rows = table[k]
            if w[1] not in [c for c, _ in rows]:
                rows.append((w[1], {}))
            dict(rows)[w[1]].update(x.split("=", 1) for x in w[2:])
    return table, bad


def probe_problems(out, rows, exit_word):
    p = []
    lines = out.splitlines()
    other = [l for l in lines if not l.startswith("PROBE ")]
    if other:
        p.append("P-other: lines that are not PROBE lines: %r" % other[:3])
    if exit_word != "exited:0":
        p.append("P-exit: the runner's EXIT says controller=%s" % exit_word)
    got = [(l.split()[1], dict(x.split("=", 1) for x in l.split()[2:] if "=" in x)) for l in lines
           if l.startswith("PROBE ") and len(l.split()) > 1]
    if [c for c, _ in got] != [c for c, _ in rows]:
        p.append("P-cases: the cases printed are not the table's (%d printed, %d in the table)" % (len(got),
                                                                                                    len(rows)))
    have = dict(got)
    for case, want in rows:
        for k, v in want.items():
            if have.get(case, {}).get(k) != v:
                p.append("P-pair: %s %s=%r, the table %s" % (case, k, have.get(case, {}).get(k), v))
    return p


def plant_lines(body, mask):
    out = []
    for t in body:
        w = t.split()
        if not w or w[0] not in ("SCENARIO", "TRACE", "CONTACT", "ACCEPT", "WRITER", "LOG", "FAULT", "SUMMARY"):
            continue
        if w[0] == "TRACE":
            t = " ".join(w[:-1])
        elif w[0] == "SUMMARY":
            t = " ".join(x for x in w if not x.startswith(("stall=", "max_lateness_ns=")))
        elif w[0] == "FAULT" and mask:
            t = re.sub(r"pgid=[0-9]+", "pgid=<pgid>", t)
        out.append(t)
    return out


def first_diff(a, b):
    for i in range(max(len(a), len(b))):
        x = a[i] if i < len(a) else None
        y = b[i] if i < len(b) else None
        if x != y:
            return "first difference at plant line %d: new %r, committed %r" % (
                i + 1, x[:110] if x else x, y[:110] if y else y)
    return "equal"


def memory(mem_body, simd_pid):
    samples = [t for t in mem_body if re.match(r"--- sample [0-9]+ pidin -P ", t)]
    views = [i for i, t in enumerate(mem_body) if re.match(r"--- sample [0-9]+ pidin -p [0-9]+ mem$", t)]
    datas, heaps, pids = [], [], set()
    for i in views:
        pids.add(mem_body[i].split()[5])
        j = i + 1
        while j < len(mem_body) and not mem_body[j].startswith("--- sample "):
            t = mem_body[j]
            m = re.match(r"^\s*([0-9]+)\s+[0-9]+\s+\S*/simd\s+\S+\s+\S+\s+(\S+)\s+(\S+)\s+\S+$", t)
            if m:
                datas.append(m.group(3))
            m = re.match(r"^\s*\*\*heap\*\*\s+@[0-9a-f]+\s+\(\s*[0-9]+\)\s+(\S+)$", t)
            if m:
                heaps.append(m.group(1))
            j += 1
    return samples, views, datas, heaps, pids


def size_key(s):
    m = re.fullmatch(r"([0-9]+)([KMG]?)", s)
    return int(m.group(1)) * {"": 1, "K": 1 << 10, "M": 1 << 20, "G": 1 << 30}[m.group(2)] if m else -1


def main(argv):
    root = REPO
    if argv[:1] == ["--root"] and len(argv) == 2:
        root = os.path.abspath(argv[1])
    elif argv:
        print("usage: readout.py [--root DIR]")
        return 2
    me = rd(REPO, "docs/evidence/T-11/readout.py")
    print("# readout.py (T-11, NEXT 101 item 2) sha256=%s; inputs under %s" % (sha(me) if me else None,
                                                                              "the repository" if root == REPO else
                                                                              "a planted copy (--root)"))
    E = "docs/evidence/T-11/runs/"
    inputs = {}
    for rel in [E + RUN2D + "/serial-excerpt.txt", E + RUN2D + "/run.txt", "docs/evidence/T-11/probe-expect.txt"] + \
            [E + r + "/serial-excerpt.txt" for r in RUNS6A.values()] + [E + r + "/run.txt" for r in RUNS6A.values()] + \
            ["docs/evidence/T-04b/runs/%s/serial.log" % c for cs in COMMITTED.values() for c in cs] + \
            sorted({"target/tests/" + s for _, _, s in ROWS}):
        b = rd(root, rel)
        inputs[rel] = b
        if b is not None:
            print("input %s sha256=%s bytes=%d" % (rel, sha(b), len(b)))
    for run in [RUN2D] + list(RUNS6A.values()):
        ex, rt = inputs.get(E + run + "/serial-excerpt.txt"), inputs.get(E + run + "/run.txt")
        if ex is None or rt is None:
            continue
        want = [l for l in rt.decode("latin-1").split("\n") if l.startswith("serial_sha256=")]
        head = ex.decode("latin-1").split("\n", 1)[0]
        bad_head = len(want) != 1 or ("sha256=%s " % want[0].split("=", 1)[1]) not in head or \
            "done_lines=1" not in rt.decode("latin-1").split("\n")
        if bad_head:
            problems_inputs.append("%s: the excerpt's header does not name run.txt's serial_sha256, or no "
                                   "done_lines=1" % run)
    if problems_inputs:
        print("INPUTS: " + "; ".join(problems_inputs))
        print('A6=INCONCLUSIVE "inputs"')
        return 0
    ls = excerpt_lines(inputs[E + RUN2D + "/serial-excerpt.txt"])
    odd = [t for _, t in ls if t.startswith("?")]
    missing, fmt_bad, probe_bad = [], [], []
    table, tbad = probe_table(inputs["docs/evidence/T-11/probe-expect.txt"].decode())
    probe_bad += tbad
    rt2d = inputs[E + RUN2D + "/run.txt"].decode().split("\n")
    print("== the 2D block: run %s (%s, %s)" % (RUN2D, [l for l in rt2d if l.startswith("start_utc=")],
                                                 [l for l in rt2d if l.startswith("end_utc=")]))
    if odd:
        missing.append("excerpt lines without a number: %d" % len(odd))
    for L, ctl, scn in ROWS:
        contract, plant = FORM[L]
        print("ROW %s controller=%s scenario=%s (contract %d, %s)" % (L, ctl, scn, contract, plant))
        simd, s_rc = section(ls, "simd." + L)
        runner, r_rc = section(ls, "runner." + L)
        row, w_rc = section(ls, "t11_row " + L)
        if simd is None or runner is None or row is None:
            missing.append("%s: sections simd %s, runner %s, row %s" % (L, s_rc if simd is None else "ok",
                                                                         r_rc if runner is None else "ok",
                                                                         w_rc if row is None else "ok"))
            print("  MISSING sections")
            continue
        run_l = [t for t in runner if t.startswith("RUN ")]
        exit_l = [t for t in runner if t.startswith("EXIT ")]
        sc_l = [t for t in simd if t.startswith("SCENARIO ")]
        la_l = [t for t in simd if t.startswith("LAUNCH ")]
        if len(run_l) != 1 or len(exit_l) != 1 or len(sc_l) != 1 or len(la_l) != 1:
            missing.append("%s: RUN %d, EXIT %d, SCENARIO %d, LAUNCH %d lines" % (L, len(run_l), len(exit_l),
                                                                                 len(sc_l), len(la_l)))
            continue
        rk, ek, sk = kv(run_l[0]), kv(exit_l[0]), kv(sc_l[0])
        fb = inputs["target/tests/" + scn]
        print("  rc simd=%d runner=%d row=%d; EXIT controller=%s simd_rc=%s" % (s_rc, r_rc, w_rc,
                                                                                ek.get("controller"),
                                                                                ek.get("simd_rc")))
        same = rk.get("scenario_sha256") == sk.get("sha256") == sha(fb)
        print("  scenario: RUN scenario_sha256=%s, SCENARIO sha256=%s, the committed file %s: %s" % (
            rk.get("scenario_sha256"), sk.get("sha256"), sha(fb), "all equal" if same else "NOT all equal"))
        if not same:
            missing.append("%s: the scenario hashes differ" % L)
        lk = kv(la_l[0])
        if contract == 5:
            pre = rk.get("prefix")
            print("  prefix: RUN prefix=%s, LAUNCH prefix=%s: %s" % (pre, lk.get("prefix"),
                                                                     "equal" if pre == lk.get("prefix") else
                                                                     "NOT equal"))
            if pre != lk.get("prefix"):
                missing.append("%s: RUN's prefix is not LAUNCH's" % L)
        else:
            print("  prefix: a contract-4 run's RUN line has no prefix field (R368): %s; LAUNCH prefix=%s" % (
                "none" if "prefix" not in rk else "PRESENT", lk.get("prefix")))
        print("  " + la_l[0])
        sm = kv(simd[-1]) if simd[-1].startswith("SUMMARY ") else {}
        ntr = sum(1 for t in simd if t.startswith("TRACE "))
        print("  ticks_total=%s TRACE lines=%d; SUMMARY ticks=%s trace=%s accept=%s writer=%s stall=%s log=%s fault=%s "
              "contact=%s lost=%s complete=%s" % (sk.get("ticks_total"), ntr, sm.get("ticks"), sm.get("trace"),
                                                  sm.get("accept"), sm.get("writer"), sm.get("stall"),
                                                  sm.get("log"), sm.get("fault"), sm.get("contact"), sm.get("lost"),
                                                  sm.get("complete")))
        fp = check_section(simd, contract, plant, L)
        print("  format (%s form, docs/trace-format.md): %s" % (plant, "ok" if not fp else "; ".join(fp[:5])))
        fmt_bad += ["%s: %s" % (L, x) for x in fp]
        if plant == "2d":
            fa = facts_2d(simd)
            print("  contact: tick %s; CONTACT lines %d%s" % (sm.get("contact"), len(fa["contacts"]),
                                                             "".join("\n    " + c for c in fa["contacts"])))
            print("  goal: first tick %s" % (fa["goal"] if fa["goal"] is not None else "none"))
            ch = fa["change"]
            if ch is None:
                missing.append("%s: no heading" % L)
                print("  heading change: none read")
            else:
                print("  heading change: %d binary-angle units = %.3f degrees = %.4f rad; largest |w| %s units/s "
                      "(%.4f rad/s)" % (ch, ch * 360.0 / 2 ** 32, ch * 2 * math.pi / 2 ** 32, fa["wmax"],
                                        (fa["wmax"] or 0) * 2 * math.pi / 2 ** 32))
            print("  CLIENT lines (granted opens): %s" % ", ".join("%s %d" % kv_ for kv_ in sorted(
                fa["clients"].items())))
            ay = fa["acc_yaw"]
            print("  ACCEPT lines %d, with a nonzero yaw rate %d%s" % (fa["acc"], len(ay), (
                ": first [%s], last [%s]" % (ay[0], ay[-1])) if ay else ""))
            if ctl == "steer_probe":
                tt = int(sk.get("ticks_total", "0"))
                if tt < TURN_FIRST:
                    print("  turn: the run ends at tick %d, before steer_probe's turn's first tick %d, so its "
                          "heading change is %s (expected 0; R371, Q-S5-1)" % (tt, TURN_FIRST, ch))
                else:
                    print("  turn: the run reaches tick %d; heading change %s rad (R371: a turn on the rows whose "
                          "run reaches tick %d)" % (TURN_FIRST, "%.4f" % (ch * 2 * math.pi / 2 ** 32) if ch is not
                                                     None else None, TURN_FIRST))
        if ctl == "contract_probe":
            out = dump(ls, "out/controller.%s.txt" % L)
            if out is None:
                missing.append("%s: contract_probe's output dump is missing or not whole" % L)
                print("  probe output: MISSING")
                continue
            text = out.decode("latin-1")
            pp = probe_problems(text, table[KIND[L]], ek.get("controller"))
            probe_bad += ["%s: %s" % (L, x) for x in pp]
            print("  probe kind %s: %d PROBE lines against %d table cases: %s" % (
                KIND[L], sum(1 for x in text.splitlines() if x.startswith("PROBE ")), len(table[KIND[L]]),
                "every case as the table" if not pp else "; ".join(pp[:5])))
            for x in text.splitlines():
                print("    " + x)
        if L == "long":
            mem, _ = section(ls, "t11_mem long")
            spawn = [t for t in runner if t.startswith("SPAWN ")]
            spid = kv(spawn[0]).get("simd_pid") if len(spawn) == 1 else None
            if mem is None:
                missing.append("long: no t11_mem section")
                continue
            samples, views, datas, heaps, pids = memory(mem, spid)
            if heaps and pids == {spid}:
                big = max(heaps, key=size_key)
                print("  memory (R366 item 12): %d samples, %d with simd's pidin mem view (pid %s, the runner's "
                      "SPAWN simd_pid); simd's **heap** line as pidin printed it: %s (largest %s); the process "
                      "line's data column: %s" % (len(samples), len(views), spid, sorted(set(heaps), key=size_key),
                                                  big, sorted(set(datas), key=size_key)))
                print("    the figure is pidin's own rounded size of simd's heap mapping, which holds every record "
                      "simd keeps for the run (the 1D and 2D records, CYCLE, ACCEPT and the other buffers), not the "
                      "2D part alone; beside it, docs/trace-format.md's arithmetic for the 2D full-scan records "
                      "alone: 296 bytes a tick, 17760296 bytes for 60000 ticks. Sampled every 5 s while the runner "
                      "ran; " + ASSUME)
            else:
                print("  memory: not measured (no **heap** line of simd's pid in pidin's output; pids seen %r)" %
                      sorted(pids))
            idx = [i for i, (_, t) in enumerate(ls) if t.startswith("t11_dump trace=simd.long.trace bytes=")]
            b0 = [i for i, (_, t) in enumerate(ls) if t == "=== CRASHLAB BEGIN simd.long"]
            e0 = [i for i, (_, t) in enumerate(ls) if t.startswith("=== CRASHLAB END simd.long rc=")]
            if len(idx) == 1 and len(b0) == 1 and len(e0) == 1 and ls[idx[0] + 1][1].startswith("mono_ns=") and \
                    b0[0] == idx[0] + 2 and ls[e0[0] + 1][1].startswith("mono_ns="):
                a = int(ls[idx[0] + 1][1].split("=")[1])
                z = int(ls[e0[0] + 1][1].split("=")[1])
                nb = int(ls[idx[0]][1].rsplit("=", 1)[1])
                got = sum(len(t) + 1 for _, t in ls[b0[0]:e0[0] + 1])
                print("  dump time: %d ns = %.3f s between the two mono_ns lines around `cat` of simd.long.trace, "
                      "%d bytes as the guest's wc -c counted them (%d bytes of LF-ended lines received from the "
                      "BEGIN to the END marker); %.0f bytes/s; %s; the host's boot ran from %s to %s" % (
                          z - a, (z - a) / 1e9, nb, got, nb / ((z - a) / 1e9), ASSUME,
                          [l for l in rt2d if l.startswith("start_utc=")][0][10:],
                          [l for l in rt2d if l.startswith("end_utc=")][0][8:]))
            else:
                missing.append("long: the dump-time lines are not as t11_autorun.sh prints them")
                print("  dump time: not measured (the mono_ns lines are not where t11_autorun.sh prints them)")
    done = [t for _, t in ls if t.startswith("=== CRASHLAB DONE rc=")]
    print("  the boot's DONE line: %r" % done)
    print("== Requirement 6.A (information, no verdict: T-12)")
    fmt6 = []
    for ctrl, run in RUNS6A.items():
        nl = excerpt_lines(inputs[E + run + "/serial-excerpt.txt"])
        lab, lrc = section(nl, "lab_test")
        print("MATRIX %s run %s: lab_test rc=%s; %s" % (ctrl, run, lrc, "; ".join(
            t for t in (lab or []) if t.startswith(("TESTS ", "TEST M")))))
        olds = {c: plain_lines(inputs["docs/evidence/T-04b/runs/%s/serial.log" % c]) for c in COMMITTED[ctrl]}
        for r in ("M1", "M2", "M3", "M4", "M5"):
            nb, nrc = section(nl, "simd." + r)
            rn, _ = section(nl, "runner." + r)
            if nb is None:
                missing.append("6.A %s %s: no simd section" % (ctrl, r))
                continue
            fp = check_section(nb, 4, "1d", r)
            fmt6 += ["%s %s: %s" % (ctrl, r, x) for x in fp]
            ex = [t for t in (rn or []) if t.startswith("EXIT ")]
            print("  %s %s: simd rc=%d; %s; EXIT controller=%s; format (1D T-07 form): %s" % (
                ctrl, r, nrc, nb[-1], kv(ex[0]).get("controller") if ex else None,
                "ok" if not fp else "; ".join(fp[:3])))
            for c, ol in olds.items():
                ob, orc = section(ol, "simd." + r)
                orn, _ = section(ol, "runner." + r)
                oex = [t for t in (orn or []) if t.startswith("EXIT ")]
                if ob is None:
                    print("    vs %s: no simd.%s section" % (c, r))
                    continue
                a, b = plant_lines(nb, False), plant_lines(ob, False)
                am, bm = plant_lines(nb, True), plant_lines(ob, True)
                print("    vs %s (committed rc=%d, %s; EXIT controller=%s): plant lines new %d, committed %d; as "
                      "planned: %s; FAULT pgid set aside: %s" % (c, orc, ob[-1], kv(oex[0]).get("controller") if oex
                                                                  else None, len(a), len(b), first_diff(a, b),
                                                                  first_diff(am, bm)))
    fmt_r = "FAIL" if fmt_bad else "PASS"
    pr_r = "FAIL" if probe_bad else "PASS"
    if missing:
        fmt_r = fmt_r if fmt_bad else "INCONCLUSIVE"
        pr_r = pr_r if probe_bad else "INCONCLUSIVE"
    print("PROBE=%s (contract_probe's three rows against docs/evidence/T-11/probe-expect.txt)%s" % (
        pr_r, (": " + "; ".join(probe_bad[:6])) if probe_bad else ""))
    print("FORMAT=%s (the 2D block's ten simd sections against docs/trace-format.md)%s" % (
        fmt_r, (": " + "; ".join(fmt_bad[:6])) if fmt_bad else ""))
    print("FORMAT6A=%s (information: the 25 matrix sections with the 1D grammar)%s" % (
        "FAIL" if fmt6 else "PASS", (": " + "; ".join(fmt6[:4])) if fmt6 else ""))
    if missing:
        print("MISSING: " + "; ".join(missing[:8]))
    if probe_bad or fmt_bad:
        print("A6=FAIL (%s)" % ", ".join(x for x, b in (("PROBE", probe_bad), ("FORMAT", fmt_bad)) if b))
    elif missing:
        print('A6=INCONCLUSIVE "%s"' % missing[0])
    else:
        print("A6=PASS (the blocks' records hold every fact A6 names; PROBE=PASS, FORMAT=PASS; no verdict on any run)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
