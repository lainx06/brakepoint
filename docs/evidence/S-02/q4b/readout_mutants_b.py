#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, stop Q4b; R317 item 4: mutants only for the readings that decide a verdict).

Each mutant is one replacement in a copy of docs/evidence/S-02/scratch/e5b_gate.py (the search text must occur exactly
once), put with an unchanged copy of e5_gate.py in build/s02/q4b/mutants/<m>/; q4b/readout_trials_b.py then runs only
the case named for it against the copy. A mutant is caught when that case fails. Every line is a try, never a record.
Usage (repository root): python3 -I -B docs/evidence/S-02/q4b/readout_mutants_b.py <new folder under build/>
"""

import hashlib
import os
import shutil
import subprocess
import sys

GATE = "docs/evidence/S-02/scratch/e5b_gate.py"
BASE_GATE = "docs/evidence/S-02/scratch/e5_gate.py"
TRIALS = "docs/evidence/S-02/q4b/readout_trials_b.py"
MUTANTS = [
    ("m1", "c1: a hog-above run with no late row is not reported", "B2",
     '        if not any(f["over"] for f in runs[n][1].values()):\n            noload.append(n)',
     '        if False:\n            noload.append(n)'),
    ("m2", "c1: a late row that is not withheld is not counted", "B3",
     'if f["over"] and not f["withheld"]:', 'if f["over"] and f["withheld"] and False:'),
    ("m3", "c2: only withheld rows under a burst count", "B4",
     '            if f["withheld"]:\n                held.append(',
     '            if f["withheld"] and any(f["under"].values()):\n                held.append('),
    ("m4", "d43 after: placement ignores K1's contact tick", "B6",
     'min(late) > max(t1, t2)', 'min(late) > t2'),
    ("m5", "d43 after: a FAIL that changed is never FAIL", "B7",
     '        elif late and min(late) > max(committed["K1"], committed["K2"]):\n            after = "failed"',
     '        elif False:\n            after = "failed"'),
    ("m6", "complete: READY's status and arguments are not read", "B8",
     'if len(rd) != 1 or any(rd[0].get(k) != v for k, v in exp.items()):', 'if len(rd) != 1:'),
    ("m7", "d43 before: placement ignores K2's breaking tick", "B15",
     'min(late) <= t2', 'min(late) <= 700'),
]


def main(argv):
    root = argv[0]
    src = open(GATE).read()
    print("mutants: %s sha256=%s; %s sha256=%s (TRIAL: not a record)" % (
        GATE, hashlib.sha256(src.encode()).hexdigest(), TRIALS, hashlib.sha256(open(TRIALS, "rb").read()).hexdigest()))
    os.makedirs(root)
    ok = []
    for m, what, case, old, new in MUTANTS:
        n = src.count(old)
        if n != 1:
            print("mutant %s: search text found %d times (1 needed): not run" % (m, n))
            ok.append(False)
            continue
        d = os.path.join(root, m)
        os.makedirs(d)
        with open(os.path.join(d, "e5b_gate.py"), "x") as f:
            f.write(src.replace(old, new))
        shutil.copyfile(BASE_GATE, os.path.join(d, "e5_gate.py"))
        p = subprocess.run([sys.executable, "-I", "-B", TRIALS, os.path.join(d, "trials"), "--gate",
                            os.path.join(d, "e5b_gate.py"), "--only", case], stdin=subprocess.DEVNULL,
                           capture_output=True, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=900)
        lines = p.stdout.decode("utf-8", "replace").split("\n")
        caught = p.returncode != 0 and any(l.startswith("trial %s=FAIL" % case) for l in lines)
        ok.append(caught)
        print("mutant %s (%s): case %s %s" % (m, what, case, "FAILED: caught" if caught else "passed: NOT caught"))
        for l in lines:
            if l.startswith("trial %s=" % case):
                print("  %s" % l[:200])
    v = "PASS" if ok and all(ok) else "FAIL"
    print("mutants=%s (%d mutants) (TRIAL: not a record)" % (v, len(ok)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
