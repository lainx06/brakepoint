#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). Stop Q3: two seeded mutants of scratch/e8_readout.py, each made by one
exact replacement (found once) under build/s02/q3/mutants/, then tried with readout_trials.py; each must end
trials=FAIL with its named case FAIL and every other case PASS (CLAUDE.md: a mutant counts only if its named test
runs and fails). Prints one line per mutant and mutants=PASS or mutants=FAIL last. Stdlib only.
Usage (repository root): python3 -I -B docs/evidence/S-02/q3/readout_mutants.py
"""

import hashlib
import os
import re
import subprocess
import sys

R = "docs/evidence/S-02/scratch/e8_readout.py"
T = "docs/evidence/S-02/q3/readout_trials.py"
OUT = "build/s02/q3/mutants"
MUTANTS = [
    ("m1", "the dropped reading ignores every count", 'r("dropped", "PASS" if end is not None and not any(drops) else',
     'r("dropped", "PASS" if end is not None else', "T6"),
    ("m2", "the counts reading accepts more events than lines", 'r("counts", "PASS" if tot == evn else "FAIL",',
     'r("counts", "PASS" if all(evn[k] >= tot[k] for k in tot) else "FAIL",', "T5"),
]


def main():
    src = open(R, encoding="utf-8").read()
    print("mutants: script sha256=%s readout sha256=%s" % (
        hashlib.sha256(open(os.path.realpath(__file__), "rb").read()).hexdigest(), hashlib.sha256(src.encode()).hexdigest()))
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
        mp = os.path.join(d, "docs/evidence/S-02/scratch/e8_readout.py")
        open(mp, "w", encoding="utf-8").write(src.replace(old, new))
        p = subprocess.run([sys.executable, "-I", "-B", T, "--readout", mp, "--out", os.path.join(d, "trials")],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=600)
        out = p.stdout.decode("utf-8", "replace")
        fails = re.findall(r"^trial\.(T\d+)=FAIL ", out, re.M)
        last = [l for l in out.split("\n") if l.startswith("trials=")]
        ok = fails == [case] and last and last[0].startswith("trials=FAIL ") and p.returncode == 1
        oks.append(ok)
        print("mutant.%s=%s %s: wants trials=FAIL with only %s failing; got %s, failing %s" % (
            tag, "PASS" if ok else "FAIL", what, case, last[0] if last else "no trials line", fails))
    v = "PASS" if all(oks) else "FAIL"
    print("mutants=%s (%d mutants)" % (v, len(oks)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
