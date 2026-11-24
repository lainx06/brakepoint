#!/usr/bin/env python3
"""T-01c R265 (P01c-W1 diagnosis, plan 5): run the baseline gate unchanged, with its own cleanup kept.

Usage: python3 -I gate_keep.py GATE [the gate's arguments...]

The gate (`host/baseline_gate.py`, the test's copy in its `outside` folder) removes its `baseline-gate-*` folder with
`shutil.rmtree(tmp, ignore_errors=True)` when it ends. Here `shutil.rmtree` appends `gate rmtree <path>` to the file
named by T01C_W1_RECORD instead, so a snapshot that failed to clone stays for the record. The gate's file is then run
with `runpy.run_path(GATE, run_name="__main__")`: its own code, `__file__` and `sys.argv[0]` are GATE, its exit status is
this process's. Nothing else is changed. one.py's loop removes the kept folders after a passing iteration.
"""

import os
import runpy
import shutil
import sys


def main():
    if len(sys.argv) < 2:
        print("gate_keep: usage: gate_keep.py GATE [arguments...]", file=sys.stderr)
        sys.exit(2)
    record = os.environ.get("T01C_W1_RECORD", "")
    if not record:
        print("gate_keep: T01C_W1_RECORD is not set", file=sys.stderr)
        sys.exit(2)
    gate = sys.argv[1]

    def keep(path, *args, **kwargs):
        with open(record, "a", encoding="utf-8") as f:
            f.write("gate rmtree %s\n" % path)

    shutil.rmtree = keep
    sys.argv = [gate] + sys.argv[2:]
    runpy.run_path(gate, run_name="__main__")


if __name__ == "__main__":
    main()
