#!/usr/bin/env python3
"""T-03b close (R102 #3): judge one lab run with the frozen checker (the checker-v2 tree) and compare its 55 cells
with the owner-approved baseline, cell by cell. Prints every difference; nothing is tuned away. Host only.

Usage, from the repository root, with the GIT_* variables removed:
    python3 -I docs/evidence/T-03b/close_compare.py <run folder>
Exit 0 only if every cell equals the baseline's; exit 1 if any differs; exit 2 if an input is missing or empty."""
import hashlib
import json
import os
import subprocess
import sys

ROWS = "C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2"
GUARDS = ["host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py"]


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    run = sys.argv[1].rstrip("/")
    for p in ("tests/baseline/verdicts.json", "checker/check.py", os.path.join(run, "serial.log")):
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            print("input missing or empty:", p)
            return 2
    print("run:", run)
    print("serial.log sha256:", sha(os.path.join(run, "serial.log")))
    print("baseline tests/baseline/verdicts.json sha256:", sha("tests/baseline/verdicts.json"))
    print("checker/check.py sha256:", sha("checker/check.py"))
    cmd = [sys.executable, "-I", "checker/check.py", "baseline", run, "--rows", ROWS]
    for g in GUARDS:
        cmd += ["--guard", g]
    print("command:", " ".join(cmd))
    done = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if done.returncode != 0 or not done.stdout.strip():
        print("the checker failed (rc=%d): %s" % (done.returncode, done.stderr.strip()[:300]))
        return 2
    new = json.loads(done.stdout)
    old = json.load(open("tests/baseline/verdicts.json", encoding="utf-8"))
    if len(old["rows"]) != 55 or len(new["rows"]) != 55:
        print("expected 55 cells in each, got %d and %d" % (len(old["rows"]), len(new["rows"])))
        return 2
    cb = {(c["row"], c["rule"]): c for c in old["rows"]}
    cn = {(c["row"], c["rule"]): c for c in new["rows"]}
    if set(cb) != set(cn):
        print("the two cell grids differ")
        return 2
    show = lambda v: "n/a" if v is None else v   # noqa: E731  (the baseline writes null where a rule does not apply)
    diffs = 0
    for row in ROWS.split(","):
        line = []
        for rule in ("K1", "K2", "K3", "K4", "K5"):
            a, b = cb[(row, rule)]["verdict"], cn[(row, rule)]["verdict"]
            diffs += a != b
            line.append("%s:%s%s" % (rule, show(a), "" if a == b else "->" + show(b)))
        print("  %-3s %s" % (row, "  ".join(line)))
    print("cells compared: 55, equal: %d, differing: %d" % (55 - diffs, diffs))
    print("run gate / run files in the new proposal: %s" % ("run" in new and sorted(new["run"].get("files", {}))[:3]))
    return 0 if diffs == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
