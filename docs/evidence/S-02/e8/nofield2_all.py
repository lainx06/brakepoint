#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, NEXT 49, R312: "Never write a password hash or salt anywhere").

Runs docs/evidence/S-02/q3b/nofield2.py (R313's, unchanged) once for each pair of the 16 shadow files the owner's two
E8 builds made (8 pairs, each read in place; nothing of them is printed), over the PATHs given. Each run's output is
printed as it came, the home folder written as ~ (as data, by str.replace). Prints nofield2_all=PASS only if every one
of the 8 runs printed nofield2=PASS and exited 0, else nofield2_all=FAIL. Read only; no QEMU, no network, no AI.
Usage (repository root): python3 -I -B docs/evidence/S-02/e8/nofield2_all.py PATH...
"""

import hashlib
import os
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
NOFIELD2 = "docs/evidence/S-02/q3b/nofield2.py"
SETS = [os.path.join(HOME, "s02-scratch", "q3"), os.path.join(HOME, "s02-scratch-q3-try1")]
PAIRS = []
for s in SETS:
    for sub in ("output/build/shadow", "local/misc_files/shadow"):
        PAIRS.append((os.path.join(s, "clone", "build", "image", sub), os.path.join(s, "image-trial", sub)))
        PAIRS.append((os.path.join(s, "image-e8a", sub), os.path.join(s, "image-e8b", sub)))


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def main(paths):
    me = open(os.path.realpath(__file__), "rb").read()
    nf = open(NOFIELD2, "rb").read()
    print("nofield2_all: script sha256=%s; %s sha256=%s; %d pairs; HOME written as ~" % (
        hashlib.sha256(me).hexdigest(), NOFIELD2, hashlib.sha256(nf).hexdigest(), len(PAIRS)))
    if not paths:
        print("nofield2_all: give at least one PATH")
        print("nofield2_all=FAIL")
        return 2
    oks = []
    for a, b in PAIRS:
        argv = [sys.executable, "-I", "-B", NOFIELD2, "--shadow", a, "--shadow", b] + list(paths)
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                           env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": HOME}, timeout=600)
        out = (p.stdout + p.stderr).decode("utf-8", "replace").splitlines()
        for line in out:
            if not line.startswith("nofield2: paths given: "):
                print("  " + t(line))
        ok = p.returncode == 0 and out.count("nofield2=PASS") == 1
        oks.append(ok)
        print("  (exit %d; %s)" % (p.returncode, "PASS" if ok else "FAIL"))
    print("nofield2_all: paths given: %s" % " ".join(t(x) for x in paths))
    v = "PASS" if all(oks) and len(oks) == 8 else "FAIL"
    print("nofield2_all=%s (%d of %d pairs PASS)" % (v, sum(oks), len(oks)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
