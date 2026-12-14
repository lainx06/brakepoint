#!/usr/bin/env python3
"""T-22 scope 3 (R428): the record's numbers beside the owner's System Profiler screenshots of f1's C7 trace.
docs/evidence/T-04d/scope2/profiler_numbers.py with f1's paths (the run lab-20261213T210439Z and its committed
filtered text), and three additions: the decoder's event counts (the filter record), the CONTROL BUFFER sequence numbers
per CPU (host/ktrace.py's buffer_gaps), and every log write of the controller, not only the 53-byte one. Host only; it
reads committed files and writes nothing.

    python3 -I -B docs/evidence/T-22/profiler_numbers.py

It reads the committed filtered text (the decoder's own filter of the owner's decode) with host/ktrace.py's own
functions: parse_text, attribute (the thread inferred for each event, R206), align (the tick of each timestamp),
buffer_gaps and kernel_writes (the controller's log writes). Times are milliseconds after the trace's first event (the
CONTROL TIME event that starts it, kept by the filter), from the kernel trace's cycle counts at the trace header's
cycles per second; in emulation (QEMU TCG), for this one recorded row. The filter keeps every CONTROL event, so the
span and the buffers are the whole trace's; the last event the IDE shows can be a little later than the last one kept."""

import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import ktrace  # noqa: E402

RUN = "docs/evidence/T-12c/runs/lab-20261213T210439Z"
TEXT = "docs/evidence/T-12c/f1/timeline/C7.filtered.txt"
FILTER = "docs/evidence/T-12c/f1/timeline/C7.filter.txt"
CYCLES = (0, 300, 506, 507, 514, 515)


def lines():
    os.chdir(REPO)
    out = []
    say = out.append
    text = ktrace.read_text(TEXT)
    header, events = ktrace.parse_text(text)
    ktrace.attribute(events)
    row = ktrace.read_row(RUN, "C7")
    al = ktrace.align(header, events, row)
    cps = int(header["TRACE_CYCLES_PER_SEC"])
    t0 = min(e["t"] for e in events)
    t1 = max(e["t"] for e in events)
    ms = lambda t: "%.3f ms" % ((t - t0) * 1000.0 / cps)
    say("text %s, sha256 %s" % (TEXT, ktrace.sha256(text.encode("latin-1"))))
    say("trace header: TRACE_DATE %s; TRACE_CYCLES_PER_SEC %d; TRACE_CPU_NUM %s; TRACE_SYS_RELEASE %s" % (
        header.get("TRACE_DATE"), cps, header.get("TRACE_CPU_NUM"), header.get("TRACE_SYS_RELEASE")))
    say("tracelogger: %s" % header.get("TRACE_TRACELOGGER_ARGS"))
    first = min((e for e in events), key=lambda e: (e["t"], e["line"]))
    say("first event: line %d, %s %s on CPU %d, timestamp 0x%x; last kept event %s after it" % (
        first["line"], first["cls"], first["ev"], first["cpu"], t0, ms(t1)))
    with open(os.path.join(REPO, FILTER), encoding="utf-8") as f:
        fl = dict(kv.split("=", 1) for l in f.read().split("\n") for kv in l.split(" ") if "=" in kv)
    seen, missing = ktrace.buffer_gaps(events)
    nbuf = sum(c for _, _, c in seen.values())
    say("buffers (CONTROL BUFFER sequence numbers): %s; %d in all, %d missing" % (
        ", ".join("CPU %d %d..%d (%d)" % (cpu, a, b, c) for cpu, (a, b, c) in sorted(seen.items())), nbuf, missing))
    full = int(fl["full_text_events"])
    say("decoded events (%s): full text %d, filtered text %d; the full text's count less one BUFFER event per "
        "buffer: %d" % (FILTER, full, int(fl["filtered_text_events"]), full - nbuf))
    say("simd: pid %d, thread 1; the controller (%s): pid %d, its control thread is thread 1" % (
        row["simd_pid"], row["controller"] if "controller" in row else "logblock", row["controller_pid"]))
    marks = [e for e in events if e["cls"] == "USREVENT" and e.get("code") in (ktrace.MARK_CYCLE, ktrace.MARK_FAULT)]
    who = {}
    for e in marks:
        who[e.get("who")] = who.get(e.get("who"), 0) + 1
    say("user events 1000 (cycle) and 1001 (fault): %d and %d; inferred threads (pid, tid): %s" % (
        sum(1 for e in marks if e["code"] == ktrace.MARK_CYCLE), sum(1 for e in marks if e["code"] == ktrace.MARK_FAULT),
        who))
    for e in marks:
        if e["code"] == ktrace.MARK_FAULT:
            say("fault mark: user event 1001, data0 %d (the tick), data1 %d (the fault number), CPU %d, at %s "
                "(timestamp 0x%x, text line %d)" % (e["f"]["d0"], e["f"]["d1"], e["cpu"], ms(e["t"]), e["t"],
                                                    e["line"]))
    for c in CYCLES:
        e = next((e for e in marks if e["code"] == ktrace.MARK_CYCLE and e["f"]["d0"] == c), None)
        say("cycle mark: user event 1000, data0 %d, data1 %d, CPU %d, at %s (timestamp 0x%x, text line %d)" % (
            c, e["f"]["d1"], e["cpu"], ms(e["t"]), e["t"], e["line"]) if e else "cycle mark %d: none" % c)
    coid = ktrace.log_connection(events, row)
    writes = ktrace.kernel_writes(events, al["t"], row, coid)
    blocked = next(w for w in writes if w["tid"] == 1 and w["bytes"] == 53)
    c506 = next(e for e in marks if e["code"] == ktrace.MARK_CYCLE and e["f"]["d0"] == 506)
    for e in events:
        if e["cls"] == "THREAD" and c506["t"] <= e["t"] <= blocked["exit_t"] and \
                e["f"].get("pid") == str(row["controller_pid"]) and e["f"].get("tid") == "1":
            say("the controller's thread 1 from cycle 506's mark to the 53-byte write's exit: %s at %s, priority %s "
                "policy %s (text line %d)" % (e["ev"], ms(e["t"]), e["f"].get("priority"), e["f"].get("policy"),
                                              e["line"]))
    for i, w in enumerate(writes, 1):
        if w["exit_t"] is None or w["recv_t"] is None:
            say("log write %d: thread %d, %d bytes, sent at %s (tick %s); %s" % (
                i, w["tid"], w["bytes"], ms(w["send_t"]), w["send_tick"],
                "never received by simd" if w["recv_t"] is None else "no exit in the trace"))
            continue
        say("log write %d: thread %d, %d bytes, sent at %s (tick %s), received by simd at %s, replied at %s, its call "
            "exits at %s (tick %s): %s in the kernel between send and exit" % (
                i, w["tid"], w["bytes"], ms(w["send_t"]), w["send_tick"], ms(w["recv_t"]), ms(w["reply_t"]),
                ms(w["exit_t"]), w["exit_tick"], "%.3f ms" % ((w["exit_t"] - w["send_t"]) * 1000.0 / cps)))
    return out


def main():
    for l in lines():
        print(l)
    return 0


if __name__ == "__main__":
    sys.exit(main())
