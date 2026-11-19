#!/usr/bin/env python3
"""The kernel trace of one traced lab row (T-05; rulings R66, R67, R70, R72; docs/trace-format.md, "Kernel trace").

It reads the text QNX's traceprinter decoded from a row's .kev file (never the binary: CONTEXT section 3), and

  ktrace.py filter RUN_DIR --row ROW --text FULL_TEXT --decode DECODE_TXT --out FILTERED --record RECORD
      writes the lines the checks below need: the header; every CONTROL and PROCESS event; every THREAD THRUNNING
      event (who runs on which CPU); every USREVENT event (T-04d, R166: whoever inserted it, so check 5 sees a
      marker from another process); and every other event of the row's simd and controller processes. Every kept
      line is a line of the full text, in the same order. RECORD gets the full text's SHA-256 (it must be the one
      DECODE_TXT records), the filtered text's SHA-256 and the counts (ruling R70 Q4).
  ktrace.py check RUN_DIR --row ROW --text TEXT --verdict ROW.json [--out DIR]
      1. completeness (R72): the run's ktrace.txt calls the row's trace usable; the CONTROL buffer numbers of each
         CPU are consecutive; every kernel-call entry of the three threads looked at has its exit; their states and
         their kernel calls fit together; every tick of simd is found (next point). Anything missing: INCONCLUSIVE.
      2. alignment (R66, simd unchanged): simd arms a one-shot timer once per tick with the next tick's absolute
         deadline. The plant trace's wall_ns give every deadline (docs/scenario-format.md, "The tick timer"):
         D_0 = wall_0; D_(k+1) = D_k + 10 ms if that is after wall_k, else wall_k + 10 ms. simd's thread 1 must
         have exactly N = ticks_total TimerSettime entries, the j-th carrying D_j to the nanosecond, with exactly
         one timer pulse received between two of them and one after the last. T_k is the kernel timestamp at which
         the k-th pulse was received (T_0: the first TimerSettime entry); an event at time t is in tick k when
         T_k <= t < T_(k+1). No clock is converted.
      3. cross-check (R67, R74): the writes to /dev/sim/log that simd RECEIVED according to the kernel trace (the
         byte count, the tick in which simd received it, the tick in which simd replied) against simd's own LOG
         lines, in order. AGREE needs the same number of them, equal byte counts, and accept and reply ticks at
         most one tick apart (ruling R70 Q8); every difference is printed. Otherwise DISAGREE, or INCOMPLETE.
         A send of the controller that simd never received (R74; the rule was refined after capture trial 2's
         data, where the controller's loop sends once more after the run's end) is tolerated only if (1) the kernel
         shows it failed with an error, (2) there is no receive event for it, and (3) it was sent at or after tick
         ticks_total, where simd's recording is frozen. Any other unreceived send is DISAGREE. Every tolerated
         send is listed and counted.
      4. the card's A4, where it applies: with no log latency, no write keeps the control thread waiting over more
         than one tick; where the checker's K2 is FAIL, one write of the control thread covers its first break tick.
      5. T-04d (R166, R204, R206): simd's kernel-trace markers (target/include/sim_marks.h; docs/trace-format.md,
         "Markers"), for every run not in PRE_R166_TRACED_RUNS. QNX user simple events, traceprinter's class
         USREVENT: event 1000 (data0 the cycle, data1 ticks_total) once per tick, event 1001 (data0 the tick, data1
         the fault number) once per FAULT line. traceprinter prints no pid or tid on a user event, so a marker's
         thread is inferred: the thread last seen running on its CPU before it (R206; the report says so). AGREE
         needs: M1 every event 1000 or 1001 on simd's thread 1 by that inference (any process may insert user events,
         so one on another thread is DISAGREE; one with no running thread before it on its CPU is INCONCLUSIVE);
         M2 exactly ticks_total + 1 cycle marks whose data0, in time order, is 0 .. N and whose data1 is N; M3 cycle
         mark 0 before T_0 (simd's first TimerSettime), mark k at or after T_k for k >= 1 and, for k < N, before
         simd's TimerSettime entry made in tick k; M4 the fault marks, in time order, are simd's FAULT lines (tick,
         number) one to one, each after its tick's cycle mark and before the next one. A problem with M1-M4 is
         DISAGREE (a run after R166 with no marks too); otherwise a marker with no inferred thread is INCONCLUSIVE.
         A trace the decoder refuses gets NOT RUN (R204). Only AGREE lets the run report show a kernel fact.
      It prints the report and, with --out, writes ROW.align.json and ROW.crosscheck.txt there.
      Exit 0: complete, AGREE, and every condition that applies holds; 1: anything else; 2: bad arguments.

Parsing (T-04d, stricter): a line that starts "t:0x" is an event line or the text refuses (before T-04d one that
EVENT_RE missed was read as a field of the event before it); a USREVENT line must be a user simple event in one of
the two forms traceprinter 1.02 printed in the R199 trial (R206; user_event below), or the text refuses. `filter` keeps
every USREVENT event, whichever thread it is given to.

Standard library only; it imports host/evidence.py's marker parser and no simulator or checker code. It never
decides a verdict: PASS and FAIL below are about this program's own conditions.
"""

import argparse
import bisect
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402

TICK_NS = 10000000
TIMER_ABSTIME = 0x80000000
IO_WRITE = 0x0102
LOG_PATH = "/dev/sim/log"
HEADER_END = " -- KERNEL EVENTS -- "
EVENT_RE = re.compile(r"^t:0x([0-9a-f]+) CPU:(\d\d) (\S+) +:(\S+) *(.*)$")
INLINE_RE = re.compile(r'(\S+?):("[^"]*" \([^)]*\)|\S+)')
CONT_RE = re.compile(r"^\s*([^\s:][^:]*):(.*)$")   # a field line; the longest field names start in column 0
BUFFER_RE = re.compile(r"^sequence = (\d+), num_events = (\d+)$")
HEADER_RE = re.compile(r"^\s*(TRACE_\S+?):: (.*)$")
WORDS_RE = re.compile(r'^"[^"]*" \((0x[0-9a-f]{8}) (0x[0-9a-f]{8}) (0x[0-9a-f]{8})\)$')
STATES = {"THRUNNING": "running", "THREADY": "ready", "THREPLY": "reply", "THSEND": "send", "THRECEIVE": "receive",
          "THNANOSLEEP": "sleep"}
SCOPE = ("in emulation (QEMU TCG), for this one recorded row; ticks are simd's, timestamps are the kernel trace's "
         "cycle counts")
# T-04d (R166, R206): the user events (traceprinter's USREVENT) of target/include/sim_marks.h. traceprinter 1.02
# prints a user simple event in exactly two forms (the R199 trial, docs/evidence/T-04d/trial/trial.md, all 1 405 of
# its user events): the class padded to 16 columns, then the event field "EVENT:<n>", then either
#   A  ", d0:0x<8 hex> d1:0x<8 hex>", with the comma in column 18 of the event field, or
#   B  "STR:\"<text>\", d0:0x<8 hex> d1:0x<8 hex>", from column 19, where <text> is d0's own bytes (little endian) up to
#      its first NUL byte.
# traceprinter prints B exactly when those bytes are all printable (0x20 .. 0x7e; none at all counts): user_event
# requires the text to equal them in B, and requires them not to be printable in A. A d0 with no NUL byte in its own
# four bytes was never seen, so its form is not known: refused. No pid or tid is printed on a user event.
MARK_CYCLE, MARK_FAULT = 1000, 1001
USREVENT_A = re.compile(r"^t:0x([0-9a-f]+) CPU:(\d\d) USREVENT {8}:EVENT:([0-9]+)( +), d0:0x([0-9a-f]{8}) "
                        r"d1:0x([0-9a-f]{8})$")
USREVENT_B = re.compile(r'^t:0x([0-9a-f]+) CPU:(\d\d) USREVENT {8}:EVENT:([0-9]+)( +)STR:"(.*)", d0:0x([0-9a-f]{8}) '
                        r'd1:0x([0-9a-f]{8})$')
# The committed runs with a kernel trace made before R166, whose simd made no markers: their traces are read as before,
# and their reports and alignment files stay byte for byte as committed. tests/host/test_t04d_r166_decoder.py checks
# the list against every committed traced run's manifest (simd.c's blob without the marker call).
PRE_R166_TRACED_RUNS = frozenset((
    "lab-20261114T043339Z",
    "lab-20261115T163055Z", "lab-20261115T170509Z", "lab-20261115T183132Z", "lab-20261115T195145Z",
    "lab-20261115T202902Z", "lab-20261115T211523Z", "lab-20261116T021919Z", "lab-20261116T034948Z",
    "lab-20261116T155030Z", "lab-m22-20261115T213402Z", "lab-m22-20261116T040632Z", "lab-m23-20261115T214900Z",
    "lab-m24-20261115T220356Z",
    "lab-20261116T212748Z", "lab-20261116T222413Z", "lab-m22-20261116T230230Z", "lab-m23-20261116T232547Z",
    "lab-m24-20261116T234710Z",
    "lab-20261117T151749Z", "lab-20261117T221738Z", "matrix-ai-patch-1-20261117T165358Z",
    "matrix-ai-patch-1-20261117T224649Z", "matrix-ai-patch-2-20261117T225154Z", "matrix-ai-patch-3-20261118T032550Z",
    "matrix-contract-only-1-20261118T044640Z", "matrix-logblock-20261117T045803Z", "matrix-logblock-20261117T223608Z",
    "matrix-plain-20261117T050323Z", "matrix-plain-20261117T224144Z", "matrix-reference-20261117T045233Z",
    "matrix-reference-20261117T223046Z",
    "lab-20261118T222336Z",
))


class Refused(Exception):
    """The trace or the run cannot be used: the message is the reason given with INCONCLUSIVE."""


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# --- the decoded text -----------------------------------------------------------------------------------------------

def parse_text(text):
    """(header {key: value}, events) of traceprinter's text. An event is a dict: t (cycles), cpu, cls, ev (the name
    without its call number), num (the kernel-call number or None), f {field: text}, line and last (its first and
    last text line, 1-based). Anything that is not a header line, an event line or a field line refuses the text."""
    lines = text.split("\n")
    if len(lines) < 4 or not lines[0].startswith("TRACEPRINTER version ") or \
            not lines[1].startswith("TRACEPARSER LIBRARY version "):
        raise Refused("the text does not start with traceprinter's two version lines")
    header, i = {"versions": [lines[0], lines[1]]}, 2
    while i < len(lines) and lines[i] != HEADER_END:
        m = HEADER_RE.match(lines[i])
        if m:
            if m.group(1) in header:
                raise Refused("the header repeats %s" % m.group(1))
            header[m.group(1)] = m.group(2)
        elif lines[i].strip() and lines[i] != " -- HEADER FILE INFORMATION -- ":
            raise Refused("line %d is not a header line: %r" % (i + 1, lines[i][:60]))
        i += 1
    if i == len(lines):
        raise Refused("the text has no kernel-events part")
    events, cur = [], None
    for n in range(i + 1, len(lines)):
        line = lines[n]
        if line == "":
            continue
        if " USREVENT" in line[:40] and line.startswith("t:0x"):      # T-04d (R166, R206): two forms only
            cur = user_event(line, n + 1)
            events.append(cur)
            continue
        m = EVENT_RE.match(line)
        if m:
            name, num = m.group(4), None
            if "/" in name:
                name, num = name.split("/", 1)
            cur = {"t": int(m.group(1), 16), "cpu": int(m.group(2)), "cls": m.group(3), "ev": name, "num": num,
                   "f": {}, "line": n + 1, "last": n + 1}
            rest = m.group(5).strip()
            if cur["cls"] == "CONTROL" and name == "BUFFER":
                b = BUFFER_RE.match(rest)
                if not b:
                    raise Refused("line %d: a CONTROL BUFFER line without its numbers" % (n + 1))
                cur["f"] = {"sequence": b.group(1), "num_events": b.group(2)}
            elif rest:
                cur["f"] = dict(INLINE_RE.findall(rest))
            events.append(cur)
            continue
        c = CONT_RE.match(line)
        if c is None or cur is None or line.startswith("t:0x"):   # T-04d: a t:0x line is an event or nothing
            raise Refused("line %d is not an event line: %r" % (n + 1, line[:60]))
        cur["f"][c.group(1).strip()] = c.group(2).strip()
        cur["last"] = n + 1
    if not events:
        raise Refused("the text holds no event")
    return header, events


def d0_text(d0):
    """What traceprinter 1.02 prints as STR for a user event's d0 (R206): its own bytes, little endian, up to the first
    NUL byte, when every one of them is printable (0x20 .. 0x7e); False when one is not; None when d0's four bytes hold
    no NUL (a form the trial never showed)."""
    b = d0.to_bytes(4, "little")
    if 0 not in b:
        return None
    t = b[:b.index(0)]
    return t.decode("ascii") if all(0x20 <= c <= 0x7e for c in t) else False


def user_event(line, n):
    """A USREVENT line as an event, or Refused: form A or B exactly (the comment at USREVENT_A), its padding as printed
    for its event number's width, and its STR text (B) or the absence of one (A) exactly what d0's bytes make."""
    a, b = USREVENT_A.match(line), USREVENT_B.match(line)
    if a is None and b is None:
        raise Refused("line %d: a USREVENT line in neither form traceprinter 1.02 prints (R206): %r" % (n, line[:100]))
    g = a or b
    width = 18 if a else 19
    if len("EVENT:" + g.group(3)) + len(g.group(4)) != width:
        raise Refused("line %d: a USREVENT line whose padding is not traceprinter's (R206): %r" % (n, line[:100]))
    d0, d1 = int(g.group(5 if a else 6), 16), int(g.group(6 if a else 7), 16)
    want = d0_text(d0)
    if want is None:
        raise Refused("line %d: a user event whose d0 0x%08x holds no NUL byte: traceprinter's form for it is not known "
                      "(R206)" % (n, d0))
    if b is not None and want != b.group(5):
        raise Refused("line %d: the user event's STR text %r is not d0's own bytes %r (R206)" % (
            n, b.group(5), "not printable" if want is False else want))
    if a is not None and want is not False:
        raise Refused("line %d: a user event printed without STR whose d0 bytes are printable %r: traceprinter prints "
                      "them (R206)" % (n, want))
    return {"t": int(g.group(1), 16), "cpu": int(g.group(2)), "cls": "USREVENT", "ev": "EVENT", "num": None,
            "code": int(g.group(3)), "form": "A" if a else "B", "f": {"d0": d0, "d1": d1}, "line": n, "last": n}


def number(event, key):
    """An event's field as an integer (decimal, or hex with 0x); Refused if it is not there."""
    v = event["f"].get(key)
    try:
        return int(v, 16) if v.startswith("0x") else int(v)
    except (AttributeError, ValueError):
        raise Refused("line %d: %s %s has no numeric %s" % (event["line"], event["cls"], event["ev"], key))


def words(event, key):
    """The three message words traceprinter prints for a wide message event, as integers."""
    m = WORDS_RE.match(event["f"].get(key, ""))
    if m is None:
        raise Refused("line %d: %s %s has no three message words in %s" % (event["line"], event["cls"], event["ev"],
                                                                         key))
    return tuple(int(x, 16) for x in m.groups())


def attribute(events):
    """Give every event its thread, "who" = (pid, tid) or None. A THREAD event names its thread. A kernel-call,
    COMM or SYSTEM event carries no thread: it belongs to the thread last seen RUNNING on its CPU."""
    running = {}
    for e in events:
        if e["cls"] == "THREAD":
            e["who"] = (number(e, "pid"), number(e, "tid"))
            if e["ev"] == "THRUNNING":
                running[e["cpu"]] = e["who"]
        elif e["cls"] in ("CONTROL", "PROCESS"):
            e["who"] = None
        else:
            e["who"] = running.get(e["cpu"])
    return events


def named_pid(event, pids):
    """Does the event name one of the pids in a field (the receiver of a message, a pulse's or timer's process)?"""
    for key in ("pid", "info->pid"):
        v = event["f"].get(key)
        if v is not None and v.isdigit() and int(v) in pids:
            return True
    return False


def filter_lines(text, pids):
    """The filtered text (see the module docstring) and the number of events kept."""
    header, events = parse_text(text)
    attribute(events)
    lines = text.split("\n")
    end = lines.index(HEADER_END)
    out, kept = lines[:end + 1], 0
    for e in events:
        if e["cls"] in ("CONTROL", "PROCESS", "USREVENT") or (e["cls"] == "THREAD" and (e["ev"] == "THRUNNING" or
                                                                           e["who"][0] in pids)) or \
                (e["cls"] != "THREAD" and ((e["who"] is not None and e["who"][0] in pids) or named_pid(e, pids))):
            out += lines[e["line"] - 1:e["last"]]
            kept += 1
    return "\n".join(out) + "\n", kept, len(events)


# --- the run folder -------------------------------------------------------------------------------------------------

def kv_fields(line):
    return dict(t.split("=", 1) for t in line.split(" ")[1:] if "=" in t)


def read_row(run_dir, row):
    """What the checks need of the row from the run folder: simd's own records, the runner's pids, the trace report."""
    def read(name):
        try:
            with open(os.path.join(run_dir, name), "rb") as f:
                return f.read()
        except OSError:
            raise Refused("the run folder has no readable %s" % name)
    log = evidence.parse(read("serial.log").decode("latin-1"), test_owner=evidence.LAB_TEST)
    out = {"run": os.path.basename(os.path.normpath(run_dir)), "row": row}
    for name in ("simd." + row, "runner." + row):
        sec = log.sections.get(name)
        if sec is None or log.section_problems(name) or not sec["ended"] or sec["rc"] != 0:
            raise Refused("section %s is missing, not clean or did not end with rc=0" % name)
    simd = log.sections["simd." + row]["lines"]
    if not simd or not simd[0].startswith("SCENARIO "):
        raise Refused("simd.%s does not start with SCENARIO" % row)
    scen = kv_fields(simd[0])
    try:
        out["ticks_total"] = int(scen["ticks_total"])
        out["log_latency_ticks"] = int(scen["log_latency_ticks"])
        out["wall"] = [int(l.split(" ")[-1]) for l in simd if l.startswith("TRACE ")]
        ticks = [int(l.split(" ")[1]) for l in simd if l.startswith("TRACE ")]
        out["faults"] = [(int(l.split(" ")[1]), int(l.split(" ")[2][1:])) for l in simd if l.startswith("FAULT ")]
        out["logs"] = []
        for l in simd:
            if l.startswith("LOG "):
                f = l.split(" ")
                out["logs"].append({"tick": int(f[1]), "bytes": int(f[2]), "outcome": f[3],
                                    "done_tick": None if f[4] == "none" else int(f[4])})
        runner = log.sections["runner." + row]["lines"]
        spawn = [kv_fields(l) for l in runner if l.startswith("SPAWN ")]
        run = [kv_fields(l) for l in runner if l.startswith("RUN ")]
        out["simd_pid"], out["controller_pid"] = int(spawn[0]["simd_pid"]), int(spawn[0]["controller_pid"])
        out["controller"] = run[0]["controller"]
    except (KeyError, ValueError, IndexError):
        raise Refused("simd.%s or runner.%s does not have the documented lines" % (row, row))
    if len(spawn) != 1 or len(run) != 1 or ticks != list(range(out["ticks_total"] + 1)):
        raise Refused("simd.%s or runner.%s does not have the documented lines" % (row, row))
    report = [l for l in read("ktrace.txt").decode("latin-1").split("\n") if l.startswith("row=%s " % row)]
    if len(report) != 1:
        raise Refused("ktrace.txt has no single line for row %s" % row)
    out["ktrace"] = dict(t.split("=", 1) for t in report[0].split(" "))
    out["serial_log_sha256"] = sha256(read("serial.log"))
    return out


# --- completeness and alignment ---------------------------------------------------------------------------------

def buffer_gaps(events):
    """{cpu: (first, last, count)} of the CONTROL BUFFER sequence numbers, and how many numbers are missing."""
    seen, missing = {}, 0
    for e in events:
        if e["cls"] == "CONTROL" and e["ev"] == "BUFFER":
            s = number(e, "sequence")
            if e["cpu"] in seen:
                first, last, count = seen[e["cpu"]]
                if s != last + 1:
                    missing += max(s - last - 1, 1)
                seen[e["cpu"]] = (first, s, count + 1)
            else:
                if s != 1:
                    missing += s - 1 if s > 1 else 1
                seen[e["cpu"]] = (s, s, 1)
    return seen, missing


def thread_problems(events, threads):
    """Entry/exit pairs and state continuity for the given threads, up to each one's end (THDEAD or THDESTROY):
    a kernel-call entry must be followed by that call's exit before the thread's next entry; the only entry that
    may stay open is the thread's last; and a kernel call belongs to a thread whose last state is RUNNING."""
    open_call, state, ended, p = {}, {}, set(), []
    for e in events:
        who = e.get("who")
        if who not in threads or who in ended:
            continue
        if e["cls"] == "THREAD":
            if e["ev"] in ("THDEAD", "THDESTROY"):
                ended.add(who)
            else:
                state[who] = e["ev"]
        elif e["cls"] in ("KER_CALL", "KER_EXIT"):
            if state.get(who) != "THRUNNING":
                p.append("line %d: %s %s by thread %d/%d, whose last state is %s" % (
                    e["line"], e["cls"], e["ev"], who[0], who[1], state.get(who, "unknown")))
            if e["cls"] == "KER_CALL":
                if who in open_call:
                    p.append("line %d: thread %d/%d enters %s while its %s (line %d) has no exit" % (
                        e["line"], who[0], who[1], e["ev"], open_call[who]["ev"], open_call[who]["line"]))
                open_call[who] = e
            elif who not in open_call or open_call[who]["num"] != e["num"]:
                p.append("line %d: thread %d/%d leaves %s without having entered it" % (e["line"], who[0], who[1],
                                                                                    e["ev"]))
            else:
                del open_call[who]
    for who, e in sorted(open_call.items()):
        if who not in ended:
            p.append("line %d: thread %d/%d entered %s and the trace ends without its exit or the thread's end" % (
                e["line"], who[0], who[1], e["ev"]))
    return p


def deadlines(wall):
    """D_0 .. D_N from simd's recorded wall times (docs/scenario-format.md, "The tick timer")."""
    d = [wall[0]]
    for k in range(len(wall) - 1):
        nxt = d[k] + TICK_NS
        d.append(nxt if nxt > wall[k] else wall[k] + TICK_NS)
    return d


def align(header, events, row):
    """The tick boundaries T_0 .. T_N in trace cycles, or Refused with the first reason. See the module docstring."""
    n, simd = row["ticks_total"], (row["simd_pid"], 1)
    names = {}
    for e in events:
        if e["cls"] == "PROCESS" and e["ev"] == "PROCCREATE_NAME":
            names[number(e, "pid")] = e["f"].get("name", "")
    for pid, want in ((row["simd_pid"], "simd"), (row["controller_pid"], row["controller"])):
        if os.path.basename(names.get(pid, "")) != want:
            raise Refused("the trace names pid %d %r, the runner says it is %s" % (pid, names.get(pid, "nothing"), want))
    sets = [e for e in events if e["who"] == simd and e["cls"] == "KER_CALL" and e["ev"] == "TIMER_SETTIME"]
    if len(sets) != n:
        raise Refused("simd has %d TimerSettime entries in the trace, the run has %d ticks" % (len(sets), n))
    want = deadlines(row["wall"])
    for j, e in enumerate(sets, 1):
        if "itime->nsec(sec)" not in e["f"] or "itime->nsec(nsec)" not in e["f"]:
            raise Refused("line %d: the TimerSettime entry does not carry its time (the fallback of plan section 4 "
                          "is not built)" % e["line"])
        got = number(e, "itime->nsec(sec)") * 1000000000 + number(e, "itime->nsec(nsec)")
        if number(e, "flags") & TIMER_ABSTIME == 0 or got != want[j]:
            raise Refused("tick %d: simd's TimerSettime entry %d (line %d) arms %d ns, the plant trace gives the "
                          "deadline %d ns" % (j - 1, j, e["line"], got, want[j]))
    # the timer's pulses: SND_PULSE_EXE events naming simd, all on one connection; each received by simd's thread 1
    sent = [e for e in events if e["cls"] == "COMM" and e["ev"] == "SND_PULSE_EXE" and
            e["f"].get("pid") == str(row["simd_pid"])]
    scoids = sorted({e["f"].get("scoid") for e in sent})
    if len(sent) != n or len(scoids) != 1:
        raise Refused("%d timer pulses to simd on %d connection(s) in the trace, the run has %d ticks" % (
            len(sent), len(scoids), n))
    receipts, pending, others = [], None, 0
    for e in events:
        if e["who"] != simd:
            continue
        if e["cls"] == "COMM" and e["ev"] == "REC_PULSE":
            pending = e["f"].get("scoid")
        elif e["cls"] == "KER_EXIT" and e["ev"] == "MSG_RECEIVEV":
            if number(e, "rcvid") == 0:
                if pending == scoids[0]:
                    receipts.append(e)
                else:
                    others += 1
            pending = None
    if len(receipts) != n:
        raise Refused("simd received %d timer pulses in the trace, the run has %d ticks" % (len(receipts), n))
    t = [sets[0]["t"]] + [e["t"] for e in receipts]
    for j in range(1, n + 1):          # entry j is made during tick j-1: after pulse j-1, before pulse j
        if not (t[j - 1] <= sets[j - 1]["t"] < t[j]):
            raise Refused("tick %d: simd's TimerSettime entry %d (line %d) is not between the tick's pulse and the "
                          "next" % (j - 1, j, sets[j - 1]["line"]))
    if any(b <= a for a, b in zip(t, t[1:])):
        raise Refused("the tick boundaries are not increasing")
    return {"t": t, "set_t": [e["t"] for e in sets], "other_pulses": others, "names": names,
            "timer_scoid": scoids[0]}


def tick_of(t, cycles):
    """The tick an event at time `cycles` belongs to: -1 before tick 0, N from the last pulse on."""
    return bisect.bisect_right(t, cycles) - 1


def position(t, cycles):
    """(tick, thousandths of that tick) of a time, clamped to the run; the last tick is given the length of the one
    before it."""
    n = len(t) - 1
    k = min(max(tick_of(t, cycles), 0), n)
    width = t[k + 1] - t[k] if k < n else t[n] - t[n - 1]
    return k, min(max((cycles - t[k]) * 1000 // width, 0), 999)


def lanes(events, t, threads):
    """Per thread, its state intervals inside the run: [tick, thousandths, tick, thousandths, state]."""
    out, last = {who: [] for who in threads}, {}
    end = t[-1] + (t[-1] - t[-2])
    for e in events:
        if e["cls"] != "THREAD" or e.get("who") not in threads:
            continue
        who = e["who"]
        if who in last and last[who][0] < end and e["t"] > t[0] and e["t"] > last[who][0]:
            a, b = max(last[who][0], t[0]), min(e["t"], end)
            out[who].append(list(position(t, a)) + list(position(t, b)) + [last[who][1]])
        last[who] = (e["t"], STATES.get(e["ev"], e["ev"][2:].lower()))
    return out


# --- T-04d (R166): simd's kernel-trace markers ------------------------------------------------------------------

ATTRIBUTION = ("markers: each marker's thread is inferred, not printed: traceprinter prints no pid or tid on a user "
               "event, so a marker belongs to the thread last seen running on its CPU before it (R206)")


def markers_check(events, al, row):
    """(result, lines, summary): AGREE, DISAGREE or INCONCLUSIVE for check 5 (the module docstring, M1-M4), one line
    per problem found (at most 10 shown, all counted), and what was found. M1's thread is inferred (R206): the thread
    last seen running on the marker's CPU before it (attribute()). A marker with no running event earlier on its CPU
    has no inferred thread: the result is INCONCLUSIVE, unless a problem makes it DISAGREE."""
    n, simd = row["ticks_total"], (row["simd_pid"], 1)
    marks = sorted((e for e in events if e["cls"] == "USREVENT" and e.get("code") in (MARK_CYCLE, MARK_FAULT)),
                   key=lambda e: (e["t"], e["line"]))
    p, unseen = [], []
    for e in marks:
        if e.get("who") is None:                                                               # M1, R206
            unseen.append("line %d: event %d (data0 %d) on CPU %d: no thread was seen running on that CPU before it, "
                          "so its thread cannot be inferred" % (e["line"], e["code"], e["f"]["d0"], e["cpu"]))
        elif e["who"] != simd:                                                                 # M1
            p.append("line %d: event %d (data0 %d) is on thread %d/%d, not simd's thread %d/1" % (
                e["line"], e["code"], e["f"]["d0"], e["who"][0], e["who"][1], row["simd_pid"]))
    cycles = [e for e in marks if e["code"] == MARK_CYCLE]
    faults = [e for e in marks if e["code"] == MARK_FAULT]
    got = [e["f"]["d0"] for e in cycles]
    if got != list(range(n + 1)):                                                              # M2
        i = next((i for i, g in enumerate(got) if i > n or g != i), len(got))
        p.append("the cycle marks' data0, in time order, are not 0 .. %d: %d mark(s), the first difference at "
                 "position %d (%s)" % (n, len(cycles), i, "mark %d" % got[i] if i < len(got) else "no mark"))
    p += ["line %d: cycle mark %d has data1 %d, not ticks_total %d" % (e["line"], e["f"]["d0"], e["f"]["d1"], n)
          for e in cycles if e["f"]["d1"] != n]
    t, sets = al["t"], al["set_t"]
    if got == list(range(n + 1)):                                                               # M3
        for k, e in enumerate(cycles):
            lo = t[k] if k >= 1 else None
            hi = sets[k] if k < n else None
            if (lo is not None and e["t"] < lo) or (hi is not None and e["t"] >= hi):
                p.append("line %d: cycle mark %d is outside its place (%s)" % (e["line"], k, (
                    "before tick 0's TimerSettime entry" if k == 0 else
                    "at or after tick %d's timer pulse and before its TimerSettime entry" % k if k < n else
                    "at or after the last tick's timer pulse")))
        want = row["faults"]
        have = [(e["f"]["d0"], e["f"]["d1"]) for e in faults]
        if have != want:                                                                         # M4
            p.append("the fault marks %s are not simd's FAULT lines %s" % (have[:6], want[:6]))
        else:
            for e in faults:
                k = e["f"]["d0"]
                after = cycles[k]["t"] if k <= n else None
                before = cycles[k + 1]["t"] if k < n else None
                if after is None or e["t"] <= after or (before is not None and e["t"] >= before):
                    p.append("line %d: the fault mark of F%d at tick %d is not between cycle mark %d and the next" % (
                        e["line"], e["f"]["d1"], k, k))
    elif row["faults"] != [(e["f"]["d0"], e["f"]["d1"]) for e in faults]:
        p.append("the fault marks %s are not simd's FAULT lines %s" % (
            [(e["f"]["d0"], e["f"]["d1"]) for e in faults][:6], row["faults"][:6]))
    result = "DISAGREE" if p else "INCONCLUSIVE" if unseen else "AGREE"
    summary = {"result": result, "cycle_marks": len(cycles), "fault_marks": len(faults),
               "faults": [list(f) for f in row["faults"]], "problems": len(p), "no_inferred_thread": len(unseen),
               "first_problem": p[0] if p else unseen[0] if unseen else None,
               "events": {"cycle": MARK_CYCLE, "fault": MARK_FAULT}, "thread": "inferred (R206)"}
    lines = ["markers (R166): %d cycle mark(s) and %d fault mark(s) on the kernel trace; simd ran ticks 0 .. %d and "
             "recorded %d FAULT line(s)%s" % (len(cycles), len(faults), n, len(row["faults"]), (
                 " (%s)" % ", ".join("F%d at cycle %d" % (b, a) for a, b in row["faults"])) if row["faults"] else "")]
    lines.append(ATTRIBUTION + "; %d marker(s) had no running thread before them on their CPU" % len(unseen))
    lines += ["markers problem: %s" % x for x in p[:10]]
    if len(p) > 10:
        lines.append("markers problems not shown: %d" % (len(p) - 10))
    lines += ["markers with no inferred thread: %s" % x for x in unseen[:10]]
    if len(unseen) > 10:
        lines.append("markers with no inferred thread not shown: %d" % (len(unseen) - 10))
    lines.append("markers: %s" % ("DISAGREE: " + p[0] if p else "INCONCLUSIVE: " + unseen[0] if unseen else
                                  "AGREE (every cycle mark in its own cycle by the alignment, every fault mark in "
                                  "its FAULT line's cycle; each marker on simd's thread 1 by inference)"))
    return result, lines, summary


# --- the cross-check ------------------------------------------------------------------------------------------------

def log_connection(events, row):
    """The controller's connection id for /dev/sim/log, from the trace: the path-manager event for that path, then
    the same thread's ConnectAttach to simd and its exit. None if the trace does not show it."""
    want, coid = None, None
    for e in events:
        who = e.get("who")
        if e["cls"] == "SYSTEM" and e["ev"] == "PATHMGR_OPEN" and e["f"].get("pid") == str(row["controller_pid"]):
            path = e["f"].get("path")
            want = (int(e["f"].get("tid", "0")), path)
        elif want and who == (row["controller_pid"], want[0]) and e["ev"] == "CONNECT_ATTACH":
            if e["cls"] == "KER_CALL":
                want = want + (e["f"].get("pid") == str(row["simd_pid"]),)
            elif len(want) == 3:
                if want[2] and want[1] == LOG_PATH and coid is None:
                    coid = number(e, "coid")      # the first one: the connection the controller's writes use
                want = None
    return coid


def kernel_writes(events, t, row, coid):
    """Every write the controller sent on its log connection, as the kernel recorded it."""
    simd, ctl = (row["simd_pid"], 1), row["controller_pid"]
    out, waiting = [], {}
    for e in events:
        who = e.get("who")
        if who is not None and who[0] == ctl and e["ev"] in ("MSG_SENDV", "MSG_SENDVNC") and e["cls"] == "KER_CALL":
            if number(e, "coid") == coid and words(e, "msg[0]")[0] & 0xffff == IO_WRITE:
                w = {"tid": who[1], "bytes": words(e, "msg[0]")[1], "send_t": e["t"], "line": e["line"],
                     "recv_t": None, "reply_t": None, "reply": None, "exit_t": None, "errno": None}
                out.append(w)
                waiting[who[1]] = w
        elif who is not None and who[0] == ctl and e["ev"] in ("MSG_SENDV", "MSG_SENDVNC") and e["cls"] == "KER_EXIT":
            w = waiting.pop(who[1], None)
            if w is not None:
                w["exit_t"] = e["t"]
                if e["f"].get("ret_val", "").rstrip(",") == "-1":      # "ret_val:-1, errno:<n>": the call failed
                    w["errno"] = number(e, "errno")
        elif who == simd and e["cls"] == "KER_EXIT" and e["ev"] == "MSG_RECEIVEV" and \
                e["f"].get("info->pid") == str(ctl) and number(e, "rcvid") != 0:
            w = waiting.get(number(e, "info->tid"))
            got = words(e, "rmsg[0]")
            if w is not None and w["recv_t"] is None and number(e, "info->coid") == coid and \
                    got[0] & 0xffff == IO_WRITE and got[1] == w["bytes"]:
                w["recv_t"] = e["t"]
        elif who == simd and e["cls"] == "COMM" and e["ev"] in ("REPLY_MESSAGE", "MSG_ERROR") and \
                e["f"].get("pid") == str(ctl):
            w = waiting.get(number(e, "tid"))
            if w is not None and w["recv_t"] is not None and w["reply_t"] is None:
                w["reply_t"], w["reply"] = e["t"], "reply" if e["ev"] == "REPLY_MESSAGE" else "error"
    for w in out:
        for key in ("send", "recv", "reply", "exit"):
            w[key + "_tick"] = None if w[key + "_t"] is None else tick_of(t, w[key + "_t"])
    return out


def received(writes):
    """The writes simd received according to the kernel trace: the ones its LOG lines are compared with (R74)."""
    return [w for w in writes if w["recv_tick"] is not None]


def crosscheck(writes, logs, ticks_total):
    """(result, lines, tolerated): AGREE, DISAGREE or INCOMPLETE; one line per write with every difference (R67,
    R70 Q8); and how many sends that never reached simd were tolerated (R74). Each write also gets "tolerated"."""
    got = received(writes)
    lines = ["the kernel trace has %d write(s) to the log that simd received and %d send(s) that never reached simd; "
             "simd recorded %d LOG lines" % (len(got), len(writes) - len(got), len(logs))]
    result, tolerated = "AGREE", 0
    for w in writes:
        w["tolerated"] = False
        if w["recv_tick"] is not None:
            continue                                   # (2) it has a receive event: it needs its LOG line, below
        what = "thread %d, %d bytes, sent in tick %d" % (w["tid"], w["bytes"], w["send_tick"])
        if w["errno"] is None:                         # (1) the kernel must show that the send failed
            lines.append("send not delivered: %s; the kernel shows no error for it and simd has no receive event for "
                         "it: DISAGREE" % what)
            result = "DISAGREE"
        elif w["send_tick"] < ticks_total:             # (3) only at or after the run's last tick
            lines.append("send not delivered: %s, inside the run (before tick %d); the kernel ended the call with "
                         "errno %d and simd has no receive event for it: DISAGREE" % (what, ticks_total, w["errno"]))
            result = "DISAGREE"
        else:
            w["tolerated"] = True
            tolerated += 1
            lines.append("send not delivered, tolerated (R74): %s (at or after the run's last tick %d, where simd "
                         "records nothing); the kernel ended the call with errno %d; simd has no receive event for it"
                         % (what, ticks_total, w["errno"]))
    if len(got) != len(logs):
        lines.append("simd received %d write(s) in the kernel trace and recorded %d LOG lines: DISAGREE" % (
            len(got), len(logs)))
        result = "DISAGREE"
    for i, (w, g) in enumerate(zip(got, logs), 1):
        if g["outcome"] != "replied":
            lines.append("write %d: simd's outcome %s is not cross-checked by this program" % (i, g["outcome"]))
            result = "INCOMPLETE" if result == "AGREE" else result
            continue
        if w["recv_tick"] is None or w["reply_tick"] is None or w["reply"] != "reply":
            lines.append("write %d: the kernel trace does not show simd receiving and replying to it (simd: accepted "
                         "at tick %d, replied at tick %d)" % (i, g["tick"], g["done_tick"]))
            result = "DISAGREE"
            continue
        da, dd = w["recv_tick"] - g["tick"], w["reply_tick"] - g["done_tick"]
        ok = w["bytes"] == g["bytes"] and abs(da) <= 1 and abs(dd) <= 1
        lines.append("write %d: thread %d, bytes kernel=%d simd=%d, accept tick kernel=%d simd=%d (difference %d), "
                     "reply tick kernel=%d simd=%d (difference %d): %s" % (
                         i, w["tid"], w["bytes"], g["bytes"], w["recv_tick"], g["tick"], da, w["reply_tick"],
                         g["done_tick"], dd, "agree" if ok else "DISAGREE"))
        if not ok:
            result = "DISAGREE"
    lines.append("tolerated sends that never reached simd: %d" % tolerated)
    return result, lines, tolerated


def a4(writes, logs, row, k2):
    """The card's A4 conditions that apply to this row: [(name, PASS|FAIL, text)]. The control thread is thread 1."""
    out = []
    control = [(w, g) for w, g in zip(writes, logs) if w["tid"] == 1]
    if row["log_latency_ticks"] == 0:
        spans = []
        for w, g in control:      # the thread's own call, simd's receive-to-reply, and simd's LOG line
            ends = ((w["send_tick"], w["exit_tick"]), (w["recv_tick"], w["reply_tick"]), (g["tick"], g["done_tick"]))
            spans.append(None if any(a is None or b is None for a, b in ends) else max(b - a for a, b in ends))
        known = None not in spans
        worst = max(spans, default=0) if known else None
        out.append(("no_block", "PASS" if control and known and worst <= 1 else "FAIL",
                    "no log latency in this row: %d write(s) of the control thread, the longest wait spans %s tick(s) "
                    "(at most 1 allowed)" % (len(control), worst if known else "an unknown number of")))
    if k2.get("verdict") == "FAIL":
        b = k2["facts"]["first_break_tick"]
        cover = [(w, g) for w, g in control if w["recv_tick"] is not None and w["reply_tick"] is not None and
                 w["recv_tick"] <= b < w["reply_tick"] and g["done_tick"] is not None and g["tick"] <= b < g["done_tick"]]
        text = "the checker's K2 first break is tick %d: " % b
        if cover:
            w, g = cover[0]
            text += "the control thread's write of %d bytes waits from tick %d to tick %d in the kernel trace (simd: " \
                    "%d to %d), which covers it" % (w["bytes"], w["recv_tick"], w["reply_tick"], g["tick"], g["done_tick"])
        else:
            text += "no write of the control thread is waiting for its reply at that tick in both records"
        out.append(("block_covers_break", "PASS" if cover else "FAIL", text))
    return out


# --- reports --------------------------------------------------------------------------------------------------------

def measurements(header, al, row):
    """Reported, not required (R70 Q7): the one-offset check and the tick handler's start latency."""
    cps = int(header["TRACE_CYCLES_PER_SEC"])
    ns = lambda c: c * 1000000000 // cps   # noqa: E731
    wall, t, sets = row["wall"], al["t"], al["set_t"]
    lo = max(wall[k] - ns(sets[k]) for k in range(len(sets)))                 # wall_k is read before entry k+1
    hi = min(wall[k] - ns(t[k]) for k in range(1, len(t)))                    # ... and after pulse k
    lat = sorted(ns(sets[k]) - ns(t[k]) for k in range(1, len(sets)))
    return ["one clock offset fits every tick (wall_k between its pulse and its TimerSettime entry): %s; offset "
            "between %d and %d ns" % ("yes" if lo <= hi else "no", lo, hi),
            "from a tick's pulse to its TimerSettime entry: median %d ns, largest %d ns" % (lat[len(lat) // 2], lat[-1]),
            "cycles per second (trace header): %d" % cps]


def run_check(run_dir, row_label, text, verdict):
    """Everything `check` does, as one object for the report writers. Never raises for a bad trace."""
    res = {"run": os.path.basename(os.path.normpath(run_dir)), "row": row_label, "trace": "INCONCLUSIVE",
           "reason": None, "crosscheck": None, "tolerated": 0, "lines": [], "conditions": [], "measurements": [],
           "align": None,
           "text_sha256": sha256(text.encode("latin-1"))}
    # T-04d (R166): None for a run made before the markers (PRE_R166_TRACED_RUNS): read as before, nothing added
    res["markers"] = None if res["run"] in PRE_R166_TRACED_RUNS else {   # R204, until the check runs
        "result": "NOT RUN", "lines": ["markers: NOT RUN: the decoder refused this trace (R204: kernel facts "
                                       "INCONCLUSIVE; marker check not run)"], "summary": None}
    try:
        row = read_row(run_dir, row_label)
        res["serial_log_sha256"] = row["serial_log_sha256"]
        if verdict.get("run") != res["run"] or verdict.get("row") != row_label:
            raise Refused("the verdict file is for run %s row %s" % (verdict.get("run"), verdict.get("row")))
        if row["ktrace"].get("usable") != "yes":
            raise Refused("the run's ktrace.txt does not call this row's trace usable (state=%s match=%s "
                          "tracelogger_match=%s logger_lines=%s)" % tuple(
                              row["ktrace"].get(k) for k in ("state", "match", "tracelogger_match", "logger_lines")))
        header, events = parse_text(text)
        attribute(events)
        if header.get("TRACE_crashlab_row") != row_label:
            raise Refused("the trace's header says row %s" % header.get("TRACE_crashlab_row"))
        seen, missing = buffer_gaps(events)
        res["buffers"] = {"cpu%d" % c: list(v) for c, v in sorted(seen.items())}
        if missing or len(seen) != int(header.get("TRACE_CPU_NUM", "0")):
            raise Refused("the CONTROL buffer numbers are not consecutive from 1 on every CPU (missing_buffers=%d, "
                          "CPUs with buffers %d of %s); events were lost" % (missing, len(seen),
                                                                            header.get("TRACE_CPU_NUM")))
        threads = [(row["simd_pid"], 1), (row["controller_pid"], 1), (row["controller_pid"], 2)]
        probs = thread_problems(events, set(threads))
        if probs:
            raise Refused("%s (%d such problem(s))" % (probs[0], len(probs)))
        al = align(header, events, row)
        if res["markers"] is not None:
            result, mlines, summary = markers_check(events, al, row)
            res["markers"] = {"result": result, "lines": mlines, "summary": summary}
        coid = log_connection(events, row)
        if coid is None:
            raise Refused("the trace does not show the controller opening %s" % LOG_PATH)
        writes = kernel_writes(events, al["t"], row, coid)
        res["trace"] = "COMPLETE"
        res["crosscheck"], res["lines"], res["tolerated"] = crosscheck(writes, row["logs"], row["ticks_total"])
        k2 = next((r for r in verdict.get("rules", []) if r.get("rule") == "K2"), {})
        res["conditions"] = a4(received(writes), row["logs"], row, k2) if res["crosscheck"] == "AGREE" else []
        res["measurements"] = measurements(header, al, row)
        ln = lanes(events, al["t"], set(threads[:2]))
        res["align"] = {"format": 1, "run": res["run"], "row": row_label, "ticks_total": row["ticks_total"],
                        "method": "timer deadlines", "cycles_per_sec": int(header["TRACE_CYCLES_PER_SEC"]),
                        "simd_pid": row["simd_pid"], "controller_pid": row["controller_pid"],
                        "controller": row["controller"], "log_coid": coid, "log_path": LOG_PATH,
                        "tick_cycles": al["t"], "other_pulses": al["other_pulses"],
                        "lanes": {"control": ln[threads[1]], "simd": ln[threads[0]]},
                        "writes": [{k: w[k] for k in ("tid", "bytes", "send_tick", "recv_tick", "reply_tick",
                                                      "exit_tick", "reply", "errno", "tolerated")} | {
                                       "send": list(position(al["t"], w["send_t"])),
                                       "exit": None if w["exit_t"] is None else list(position(al["t"], w["exit_t"]))}
                                   for w in writes],
                        "logs": row["logs"], "crosscheck": res["crosscheck"], "tolerated_sends": res["tolerated"],
                        "text_sha256": res["text_sha256"], "serial_log_sha256": row["serial_log_sha256"]}
        if res["markers"] is not None:
            res["align"]["markers"] = res["markers"]["summary"]
    except Refused as e:
        res["reason"] = str(e)
    return res


def passed(res):
    return res["trace"] == "COMPLETE" and res["crosscheck"] == "AGREE" and all(c[1] == "PASS" for c in res["conditions"]) \
        and (res["markers"] is None or res["markers"]["result"] == "AGREE")


def report_text(res):
    out = ["kernel trace of row %s, run %s (%s)" % (res["row"], res["run"], SCOPE),
           "decoded text sha256: %s" % res["text_sha256"]]
    if res["trace"] != "COMPLETE":
        out += ["trace: INCONCLUSIVE: %s" % res["reason"],
                "A2 INCONCLUSIVE: no tick alignment and no cross-check on an incomplete trace; it is never used in part"]
        if res["markers"] is not None:
            out += res["markers"]["lines"]
        return "\n".join(out) + "\n"
    out += ["trace: COMPLETE (buffer numbers consecutive on every CPU: %s; every kernel-call entry of the three "
            "threads has its exit; every tick found)" % ", ".join(
                "%s %d..%d" % (c, v[0], v[1]) for c, v in sorted(res["buffers"].items())),
            "alignment: every one of the %d ticks is named by simd's TimerSettime deadline, equal to the nanosecond "
            "to the one the plant trace gives; %d other pulse(s) to simd" % (res["align"]["ticks_total"],
                                                                           res["align"]["other_pulses"])]
    if res["markers"] is not None:
        out += res["markers"]["lines"]
    out += res["lines"]
    out.append("crosscheck: %s" % res["crosscheck"])
    if res["reason"]:
        out.append("INCONCLUSIVE: %s" % res["reason"])
    out.append("A2 %s: every tick found, and the kernel's and simd's records of each log write simd received %s" % (
        "PASS" if res["crosscheck"] == "AGREE" else "FAIL",
        "agree within one tick" if res["crosscheck"] == "AGREE" else "do not agree (the run is not used as the demo)"))
    out += ["A4 %s %s: %s" % (v, name, text) for name, v, text in res["conditions"]]
    out += ["measured, not required: %s" % m for m in res["measurements"]]
    return "\n".join(out) + "\n"


def align_json(obj):
    """Deterministic JSON: sorted keys, one lane interval per line."""
    parts = []
    for key in sorted(obj):
        if key == "lanes":
            lanes_out = []
            for name in sorted(obj[key]):
                rows = ",\n".join("   " + json.dumps(iv, separators=(",", ":")) for iv in obj[key][name])
                lanes_out.append('  %s: [\n%s\n  ]' % (json.dumps(name), rows))
            parts.append(' "lanes": {\n%s\n }' % ",\n".join(lanes_out))
        else:
            parts.append(" %s: %s" % (json.dumps(key), json.dumps(obj[key], sort_keys=True, separators=(",", ":"))))
    return "{\n%s\n}\n" % ",\n".join(parts)


def read_text(path):
    with open(path, "rb") as f:
        return f.read().decode("latin-1")


def main(argv):
    ap = argparse.ArgumentParser(description="The kernel trace of one traced lab row: filter, align, cross-check.",
                                 allow_abbrev=False)
    sub = ap.add_subparsers(dest="command", required=True)
    f = sub.add_parser("filter", allow_abbrev=False)
    c = sub.add_parser("check", allow_abbrev=False)
    for p in (f, c):
        p.add_argument("run_dir")
        p.add_argument("--row", required=True)
        p.add_argument("--text", required=True)
    f.add_argument("--decode", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--record", required=True)
    c.add_argument("--verdict", required=True)
    c.add_argument("--out")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9-]{1,24}", a.row) or not os.path.isdir(a.run_dir):
        ap.error("RUN_DIR must be a run folder and --row a row label")
    try:
        text = read_text(a.text)
        if a.command == "filter":
            row = read_row(a.run_dir, a.row)
            full_sha = sha256(text.encode("latin-1"))
            decode = read_text(a.decode)
            if not re.search(r"(?m) text_sha256=%s second_pass=identical$" % full_sha, decode):
                raise Refused("%s does not record this text (sha256 %s) as decoded twice with identical passes"
                              % (a.decode, full_sha))
            out, kept, total = filter_lines(text, {row["simd_pid"], row["controller_pid"]})
            with open(a.out, "w", encoding="latin-1", newline="") as fh:
                fh.write(out)
            with open(a.record, "w", encoding="utf-8", newline="") as fh:
                fh.write("run=%s row=%s\nfull_text_sha256=%s full_text_bytes=%d full_text_events=%d\n"
                         "filtered_text_sha256=%s filtered_text_bytes=%d filtered_text_events=%d\n"
                         "kept: the header; CONTROL and PROCESS events; THREAD THRUNNING events; %severy other event "
                         "of pid %d (simd) and pid %d (the controller), by thread or by a pid field\n" % (
                             row["run"], a.row, full_sha, len(text.encode("latin-1")), total,
                             sha256(out.encode("latin-1")), len(out.encode("latin-1")), kept,
                             "" if row["run"] in PRE_R166_TRACED_RUNS else "every USREVENT event (R166); ",
                             row["simd_pid"], row["controller_pid"]))
            print("filtered %s: kept %d of %d events" % (a.row, kept, total))
            return 0
        with open(a.verdict, encoding="utf-8") as fh:
            verdict = json.load(fh)
    except (OSError, ValueError, Refused) as e:
        print("ktrace: %s" % e)
        return 2
    res = run_check(a.run_dir, a.row, text, verdict)
    rep = report_text(res)
    sys.stdout.write(rep)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "%s.crosscheck.txt" % a.row), "w", encoding="utf-8", newline="") as fh:
            fh.write(rep)
        if res["align"] is not None:
            with open(os.path.join(a.out, "%s.align.json" % a.row), "w", encoding="utf-8", newline="") as fh:
                fh.write(align_json(res["align"]))
    return 0 if passed(res) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
