#!/usr/bin/env python3
"""throwaway, not product code (S-02 E5, NEXT 53, R312: "Never write a password hash or salt anywhere").

Runs docs/evidence/S-02/q3b/nofield2.py (R313's, unchanged) once for each pair of the 8 shadow files the owner's E5
build made (4 pairs, each read in place; nothing of them is printed), over the PATHs given. It is
docs/evidence/S-02/e8/nofield2_all.py with q4a's folders: the first E5 build (~/s02-scratch-q4a-try1) stopped at
make image and holds no shadow file (each of its 8 paths is listed as absent, as data). Each run's output is printed
as it came, the home folder written as ~ (as data, by str.replace). Prints nofield2_q4a=PASS only if every one of the
4 runs printed nofield2=PASS and exited 0, else nofield2_q4a=FAIL. Read only; no QEMU, no network, no AI.
Usage (repository root): python3 -I -B docs/evidence/S-02/e5/nofield2_q4a.py PATH...
"""

import hashlib
import os
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
NOFIELD2 = "docs/evidence/S-02/q3b/nofield2.py"
S = os.path.join(HOME, "s02-scratch", "q4a")
TRY1 = os.path.join(HOME, "s02-scratch-q4a-try1")
SUBS = ("output/build/shadow", "local/misc_files/shadow")
PAIRS = []
for sub in SUBS:
    PAIRS.append((os.path.join(S, "clone", "build", "image", sub), os.path.join(S, "image-trial", sub)))
    PAIRS.append((os.path.join(S, "image-e5u", sub), os.path.join(S, "image-e5t", sub)))


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def main(paths):
    me = open(os.path.realpath(__file__), "rb").read()
    nf = open(NOFIELD2, "rb").read()
    print("nofield2_q4a: script sha256=%s; %s sha256=%s; %d pairs; HOME written as ~" % (
        hashlib.sha256(me).hexdigest(), NOFIELD2, hashlib.sha256(nf).hexdigest(), len(PAIRS)))
    for base in ("clone/build/image", "image-trial", "image-e5u", "image-e5t"):
        for sub in SUBS:
            p = os.path.join(TRY1, base, sub)
            print("nofield2_q4a: data: %s %s" % (t(p), "exists" if os.path.lexists(p) else "absent"))
    if not paths:
        print("nofield2_q4a: give at least one PATH")
        print("nofield2_q4a=FAIL")
        return 2
    oks = []
    for a, b in PAIRS:
        argv = [sys.executable, "-I", "-B", NOFIELD2, "--shadow", a, "--shadow", b] + list(paths)
        p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                           env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": HOME}, timeout=1800)
        out = (p.stdout + p.stderr).decode("utf-8", "replace").splitlines()
        for line in out:
            if not line.startswith("nofield2: paths given: "):
                print("  " + t(line))
        ok = p.returncode == 0 and out.count("nofield2=PASS") == 1
        oks.append(ok)
        print("  (exit %d; %s)" % (p.returncode, "PASS" if ok else "FAIL"))
    print("nofield2_q4a: paths given: %s" % " ".join(t(x) for x in paths))
    v = "PASS" if all(oks) and len(oks) == 4 else "FAIL"
    print("nofield2_q4a=%s (%d of %d pairs PASS)" % (v, sum(oks), len(oks)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
