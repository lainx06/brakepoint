#!/usr/bin/env python3
"""T-04d scope 2 (R166): the numbers for the owner's System Profiler look at one new .kev, lab C7 of
lab-20261119T173829Z. Host only; it reads committed files and writes nothing.

    profiler_numbers.py

It reads the committed filtered text (docs/evidence/T-04d/scope2/timeline/lab-20261119T173829Z/C7.filtered.txt, the
decoder's own filter of the owner's decode) with host/ktrace.py's own functions: parse_text, attribute (the thread
inferred for each event, R206), align (the tick of each timestamp) and kernel_writes (the controller's log writes).
It prints, as milliseconds after the trace's first event (the CONTROL TIME event that starts it, kept by the filter):
the two fault marks (user event 1001), the cycle marks (user event 1000) of cycles 0, 300, 507 and 515, the control
thread's 53-byte log write (send, receive, reply, exit), and the threads the markers are inferred to be on. Timestamps
are the kernel trace's cycle counts; one cycle per second rate from the trace header."""

import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import ktrace  # noqa: E402

RUN = "docs/evidence/T-04d/runs/lab-20261119T173829Z"
TEXT = "docs/evidence/T-04d/scope2/timeline/lab-20261119T173829Z/C7.filtered.txt"
CYCLES = (0, 300, 507, 515)


def main():
    os.chdir(REPO)
    text = ktrace.read_text(TEXT)
    header, events = ktrace.parse_text(text)
    ktrace.attribute(events)
    row = ktrace.read_row(RUN, "C7")
    al = ktrace.align(header, events, row)
    cps = int(header["TRACE_CYCLES_PER_SEC"])
    t0 = min(e["t"] for e in events)
    t1 = max(e["t"] for e in events)
    ms = lambda t: "%.3f ms" % ((t - t0) * 1000.0 / cps)
    print("text %s, sha256 %s" % (TEXT, ktrace.sha256(text.encode("latin-1"))))
    print("trace header: TRACE_DATE %s; TRACE_CYCLES_PER_SEC %d; TRACE_CPU_NUM %s; TRACE_SYS_RELEASE %s" % (
        header.get("TRACE_DATE"), cps, header.get("TRACE_CPU_NUM"), header.get("TRACE_SYS_RELEASE")))
    print("tracelogger: %s" % header.get("TRACE_TRACELOGGER_ARGS"))
    first = min((e for e in events), key=lambda e: (e["t"], e["line"]))
    print("first event: line %d, %s %s on CPU %d, timestamp 0x%x; last kept event %s after it" % (
        first["line"], first["cls"], first["ev"], first["cpu"], t0, ms(t1)))
    print("simd: pid %d, thread 1; the controller (%s): pid %d, its control thread is thread 1" % (
        row["simd_pid"], row["controller"] if "controller" in row else "logblock", row["controller_pid"]))
    marks = [e for e in events if e["cls"] == "USREVENT" and e.get("code") in (ktrace.MARK_CYCLE, ktrace.MARK_FAULT)]
    who = {}
    for e in marks:
        who[e.get("who")] = who.get(e.get("who"), 0) + 1
    print("user events 1000 (cycle) and 1001 (fault): %d and %d; inferred threads (pid, tid): %s" % (
        sum(1 for e in marks if e["code"] == ktrace.MARK_CYCLE), sum(1 for e in marks if e["code"] == ktrace.MARK_FAULT),
        who))
    for e in marks:
        if e["code"] == ktrace.MARK_FAULT:
            print("fault mark: user event 1001, data0 %d (the tick), data1 %d (the fault number), CPU %d, at %s "
                  "(timestamp 0x%x, text line %d)" % (e["f"]["d0"], e["f"]["d1"], e["cpu"], ms(e["t"]), e["t"],
                                                      e["line"]))
    for c in CYCLES:
        e = next((e for e in marks if e["code"] == ktrace.MARK_CYCLE and e["f"]["d0"] == c), None)
        print("cycle mark: user event 1000, data0 %d, data1 %d, CPU %d, at %s (timestamp 0x%x, text line %d)" % (
            c, e["f"]["d1"], e["cpu"], ms(e["t"]), e["t"], e["line"]) if e else "cycle mark %d: none" % c)
    coid = ktrace.log_connection(events, row)
    for w in ktrace.kernel_writes(events, al["t"], row, coid):
        if w["tid"] == 1 and w["bytes"] == 53:
            print("the control thread's write of 53 bytes: sent at %s (tick %s), received by simd at %s, replied at "
                  "%s, its call exits at %s (tick %s): %s in the kernel between send and exit" % (
                      ms(w["send_t"]), ktrace.tick_of(al["t"], w["send_t"]), ms(w["recv_t"]), ms(w["reply_t"]),
                      ms(w["exit_t"]), ktrace.tick_of(al["t"], w["exit_t"]),
                      "%.3f ms" % ((w["exit_t"] - w["send_t"]) * 1000.0 / cps)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
