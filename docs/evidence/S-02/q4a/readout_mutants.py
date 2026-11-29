#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, R186). Stop Q4a: seeded mutants of scratch/e5_gate.py, each made by one
exact replacement (found once) under build/s02/q4a/mutants/<m>/, then tried with q4a/readout_trials.py --gate; each
must end trials=FAIL with only its named case FAIL (CLAUDE.md: a mutant counts only if its named test runs and fails).
A mutant copy sits inside the repository (under build/), so its git calls reach the same repository. Prints one line
per mutant and mutants=PASS or mutants=FAIL last. Stdlib only.
Usage (repository root): python3 -I -B docs/evidence/S-02/q4a/readout_mutants.py
"""

import hashlib
import os
import re
import subprocess
import sys

R = "docs/evidence/S-02/scratch/e5_gate.py"
T = "docs/evidence/S-02/q4a/readout_trials.py"
OUT = "build/s02/q4a/mutants"
MUTANTS = [
    ("m1", "the limit counts exactly 5 ms as late",
     "        lk = [k for k in range(a, b + 1) if late[k] > LIMIT]",
     "        lk = [k for k in range(a, b + 1) if late[k] >= LIMIT]", "T5"),
    ("m2", "the condition counts late cycles, not rows",
     '    withheld = [(n, r, f) for n, r, f in allrows if f["withheld"]]',
     '    withheld = [(n, r, f) for n, r, f in allrows for _ in f["over"]]', "T4"),
    ("m3", "K4's span ignores the declared fault (the excuse)",
     '            if fault in ("F2", "F3"):',
     '            if fault in ():', "S2"),
    ("m4", "complete ignores the KTRACE-ROWS line",
     '    if kr != ["KTRACE-ROWS %s" % IMAGES[img]]:',
     '    if False and kr != ["KTRACE-ROWS %s" % IMAGES[img]]:', "T7"),
    ("m5", "2 withheld rows FAIL only when all 6 runs are complete",
     "    if len(u_withheld) >= 2:",
     "    if len(u_withheld) >= 2 and len(u_ok) == C3_RUNS:", "T9"),
    ("m6", "inputs ignores the dumps' contents",
     "        if data is None or len(data) != size or sha(data) != staged[n][1] or len(data) != staged[n][2]:",
     "        if data is None or len(data) != size or len(data) != staged[n][2]:", "T10"),
]


def main():
    src = open(R, encoding="utf-8").read()
    print("mutants: script sha256=%s readout sha256=%s" % (
        hashlib.sha256(open(os.path.realpath(__file__), "rb").read()).hexdigest(),
        hashlib.sha256(src.encode()).hexdigest()))
    if os.path.exists(OUT):
        print("mutants: STOPPED: %s exists" % OUT)
        return 1
    os.makedirs(OUT)
    oks = []
    for tag, what, old, new, case in MUTANTS:
        if src.count(old) != 1:
            print("mutant.%s=FAIL its text is found %d times, not once" % (tag, src.count(old)))
            oks.append(False)
            continue
        d = os.path.join(OUT, tag)
        os.makedirs(os.path.join(d, "docs/evidence/S-02/scratch"))
        mp = os.path.join(d, "docs/evidence/S-02/scratch/e5_gate.py")
        open(mp, "w", encoding="utf-8").write(src.replace(old, new))
        p = subprocess.run([sys.executable, "-I", "-B", T, os.path.join(d, "trials"), "--gate", mp],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=1200)
        out = p.stdout.decode("utf-8", "replace")
        fails = re.findall(r"^trial\.([ST]\d+)=FAIL ", out, re.M)
        last = [l for l in out.split("\n") if l.startswith("trials=")]
        ok = fails == [case] and bool(last) and last[0].startswith("trials=FAIL ") and p.returncode == 1
        oks.append(ok)
        print("mutant.%s=%s %s: wants trials=FAIL with only %s failing; got %s, failing %s%s" % (
            tag, "PASS" if ok else "FAIL", what, case, last[0] if last else "no trials line", fails,
            "" if p.returncode in (0, 1) else "; exit %d, stderr: %s" % (
                p.returncode, p.stderr.decode("utf-8", "replace").strip().splitlines()[-1:])))
    v = "PASS" if all(oks) else "FAIL"
    print("mutants=%s (%d mutants)" % (v, len(oks)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
