#!/usr/bin/env python3
"""T-04b R138 item 3b (read-only): what M5's kernel trace shows about the ai-patch-1 controller's pipe() and its log
thread. It reads traceprinter's text of the run's M5 trace (decoded twice, identical, by the SDP's traceprinter with
the command `make ktrace-decode` uses), parsed and attributed by host/ktrace.py's own functions (T-05's decoder:
`parse_text`, `attribute`: a kernel call belongs to the thread last seen running on its CPU).

    python3 -I docs/evidence/T-04b/ai-patch-1/ktrace_m5.py RUN_DIR TEXT

Prints: the controller's pid (runner.M5's SPAWN line) and its process-name events; every thread it created; the pipe
manager's pid (the process named system/bin/pipe); every ConnectAttach the controller made, with the process it
names and its exit; every kernel call of the controller's threads up to its first TimerTimeout (the kernel call of its first
clock_nanosleep; each with its exit's return value and errno); and the count of each kernel call over its whole life. It decides nothing.
"""

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import ktrace  # noqa: E402


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    run_dir, text_path = argv[1], argv[2]
    with open(os.path.join(run_dir, "serial.log"), encoding="latin-1") as f:
        log = f.read().replace("\r", "")
    sec = log[log.index("=== CRASHLAB BEGIN runner.M5\n"):]
    pid = int(re.search(r"^SPAWN .*\bcontroller_pid=(\d+)", sec, re.M).group(1))
    with open(text_path, encoding="latin-1") as f:
        _header, events = ktrace.parse_text(f.read())
    ktrace.attribute(events)
    print("controller pid %d (runner.M5's SPAWN)" % pid)
    pipe_pids = sorted({int(e["f"]["pid"]) for e in events if e["cls"] == "PROCESS" and
                        e["f"].get("name", "").endswith("bin/pipe") and "pid" in e["f"]})
    print("the pipe manager (a process named .../bin/pipe in the trace): pid %s" % (pipe_pids or "none"))
    for e in events:
        if e["cls"] == "PROCESS" and e["f"].get("pid") == str(pid):
            print("  line %d PROCESS %s %s" % (e["line"], e["ev"], {k: v for k, v in e["f"].items() if k != "pid"}))
    threads = [e for e in events if e["cls"] == "THREAD" and e["ev"] in ("THCREATE", "THDESTROY", "THDEAD")
               and e["who"][0] == pid]
    for e in threads:
        print("  line %d THREAD %s tid %d" % (e["line"], e["ev"], e["who"][1]))
    print("threads created by the controller process: %s" % sorted({e["who"][1] for e in threads
                                                                    if e["ev"] == "THCREATE"}))
    mine = [e for e in events if e.get("who") and e["who"][0] == pid and e["cls"] in ("KER_CALL", "KER_EXIT")]
    exits = {}
    pending = {}
    for e in mine:
        if e["cls"] == "KER_CALL":
            pending.setdefault((e["who"], e["ev"]), []).append(e)
        else:
            q = pending.get((e["who"], e["ev"]))
            if q:
                exits[q.pop(0)["line"]] = e
    print("ConnectAttach calls of the controller (the process each names; its exit):")
    for e in mine:
        if e["cls"] == "KER_CALL" and e["ev"] == "CONNECT_ATTACH":
            x = exits.get(e["line"])
            target = e["f"].get("pid")
            print("  line %d tid %d pid:%s chid:%s -> %s%s" % (
                e["line"], e["who"][1], target, e["f"].get("chid"),
                ("ret_val:%s errno:%s" % (x["f"].get("ret_val", "").rstrip(","), x["f"].get("errno", "-")))
                if x else "no exit seen",
                "   <- the pipe manager" if target and pipe_pids and int(target, 0) in pipe_pids else ""))
    print("kernel calls of the controller up to its first TIMER_TIMEOUT (clock_nanosleep's kernel call):")
    for e in mine:
        if e["cls"] != "KER_CALL":
            continue
        x = exits.get(e["line"])
        args = {k: v for k, v in e["f"].items() if k in ("coid", "pid", "chid", "id", "msg[0]", "path")}
        print("  line %d tid %d %s %s -> %s" % (e["line"], e["who"][1], e["ev"], args,
                                               ({k: v.rstrip(",") for k, v in x["f"].items() if k in ("ret_val", "errno")}
                                                if x else "no exit seen")))
        if e["ev"] == "TIMER_TIMEOUT":
            break
    counts = {}
    for e in mine:
        if e["cls"] == "KER_CALL":
            counts[e["ev"]] = counts.get(e["ev"], 0) + 1
    print("kernel calls of the controller over its life: %s" % ", ".join("%s %d" % kv for kv in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
