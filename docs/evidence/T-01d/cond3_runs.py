#!/usr/bin/env python3
"""T-01d, R276 condition 3: the recipes no test runs, run once with this checkout's Makefile (-p in .SHELLFLAGS) in a
scratch repository with the fake SDP and a fake host/qemu-run.sh that only logs (no QEMU). Usage, from the repository
root:  python3 -I -B docs/evidence/T-01d/cond3_runs.py
Prints one line per target: make's exit status and what the fake runner was given. Exit 0 when each exited 0 and each
run target reached the runner exactly once."""

import os
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "tests", "host"))
from scratch_repo import ScratchRepo  # noqa: E402


def main():
    print("# T-01d R276 condition 3: recipes the suite does not run, run once with -p in .SHELLFLAGS (scratch")
    print("# repository, fake SDP, a fake host/qemu-run.sh that logs; this checkout's Makefile; make on PATH)")
    ok = True
    with tempfile.TemporaryDirectory() as t:
        r = ScratchRepo(os.path.join(t, "s"))
        log = os.path.join(t, "runner.log")
        r.write("host/qemu-run.sh", '#!/bin/sh\necho "runner $* make_cmd=$CRASHLAB_MAKE_CMD" >> "%s"\n' % log)
        os.chmod(r.path("host/qemu-run.sh"), 0o755)
        tp = os.path.join(r.sdp, "target", "qnx8", "x86_64", "usr", "bin", "traceprinter")
        os.makedirs(os.path.dirname(tp))
        with open(tp, "w") as f:
            f.write("fake traceprinter\n")   # the trace profile stages the SDP's traceprinter
        r.git("add", "-A")
        r.commit("fake runner")
        for target, runs in (("require-qnx", 0), ("features", 1), ("trace", 1), ("secpol", 1)):
            open(log, "w").close()
            rc, out = r.make(target)
            with open(log) as f:
                ran = [l.replace(t, "<tmp>") for l in f.read().splitlines()]
            print("make %-12s exit %d; runner: %s" % (target, rc, " | ".join(ran) or "-"))
            if rc != 0 or len(ran) != runs:
                ok = False
                print(out.replace(t, "<tmp>")[-1500:])
    print("cond3: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
