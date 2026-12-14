#!/usr/bin/env python3
"""T-23 A2 (NEXT 145, R431 item 4): T-22's words check, unchanged (it runs T-20's first), then the same rules over
T-23's changed files and the root page.

T-22's `docs/evidence/T-22/words_check.py` runs first, as it is (imported; its lines printed with "T22 " in front;
T-20's lines inside it keep their own "T20 "). Then, with T-20's own word list (BARRED) and timing pattern (TIME, EMU):
- WORDS: no barred word, whole words in any case, in each file of FILES: docs/index.html and the text files this card
  wrote (the command records it keeps are left out: they print the checks' own lists and texts).
- TIMING: in docs/index.html, every unit (T-20's units) holding a timing number says "in emulation"; the count of
  such units is printed (none is wanted or needed).
Prints one line per check, then `HITS=<n>` (barred words, T-20's, T-22's and T-23's) and `A2=PASS` or `A2=FAIL`.
`--changed BASE` also lists the files changed since BASE (`git diff --name-only BASE` and untracked files), each with
its kind (scanned, binary, empty, record), for the report.
Usage (repository root): python3 -I -B docs/evidence/T-23/words_check.py [--root DIR] [--changed BASE]
Exit 0: A2=PASS; 1: FAIL; 2: an input missing or bad arguments. Reads only; stdlib only.
"""
import argparse
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))


def load(name, path):
    """A module by its file, under a name of its own: T-20's, T-22's and T-23's checks share their file names."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T22 = load("t22_words_check", os.path.join(HERE, "..", "T-22", "words_check.py"))
W = T22.W

E = "docs/evidence/T-23/"
ROOT = "docs/index.html"
FILES = [ROOT, E + "next-144.txt", E + "next-145.txt", E + "stop-144.md", E + "a3-freeze.txt", E + "suite.sh",
         E + "index_check.py", E + "try/readme-proposed.diff", E + "claims_check.py", E + "words_check.py",
         E + "tools/test_t23_claims.py", E + "tools/test_t23_words.py", E + "report.md"]
OPTIONAL = {E + "report.md"}       # written at the close


def check(root, with_t22=True):
    out, bad, hits = [], 0, 0

    def say(ok, line):
        nonlocal bad
        out.append(("PASS " if ok else "FAIL ") + line)
        bad += 0 if ok else 1

    if with_t22:
        o, b, h = T22.check(root)
        out += ["T22 " + l for l in o]
        bad, hits = bad + b, hits + h
    texts = {}
    for f in FILES:
        if f in OPTIONAL and not os.path.exists(os.path.join(root, f)):
            out.append("NOTE %s not written yet" % f)
            continue
        texts[f] = W.read(root, f)
    for f, t in texts.items():
        found = [(t.count("\n", 0, m.start()) + 1, m.group(0)) for m in W.BARRED.finditer(t)]
        hits += len(found)
        say(not found, "WORDS %s hits=%d%s" % (f, len(found), (": " + ", ".join("line %d %r" % x for x in found))
                                                 if found else ""))
    n_t, n_emu = 0, 0
    for line, u in W.units(texts[ROOT]):
        nums = [m.group(0) for m in W.TIME.finditer(u)]
        if not nums:
            continue
        n_t += 1
        if W.EMU in u.lower():
            n_emu += 1
        else:
            say(False, "TIMING %s:%d: %s with no \"in emulation\" in its unit: %s" % (
                ROOT, line, ", ".join(nums), u.strip()[:100]))
    say(n_t == n_emu, "TIMING %s units_with_timing=%d in_emulation=%d" % (ROOT, n_t, n_emu))
    return out, bad, hits


def changed(root, base):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
    run = lambda *a: subprocess.run(["git", "-C", root] + list(a), capture_output=True, text=True, env=env,
                                    timeout=120).stdout.split("\n")
    paths = sorted(set(p for p in run("diff", "--name-only", base) + run("ls-files", "-o", "--exclude-standard")
                       if p))
    out = []
    for p in paths:
        full = os.path.join(root, p)
        if p in FILES or p in T22.FILES or p in W.FILES:
            kind = "scanned"
        elif not os.path.isfile(full):
            kind = "deleted"
        elif os.path.getsize(full) == 0:
            kind = "empty"
        elif b"\0" in open(full, "rb").read(8192):
            kind = "binary"
        else:
            kind = "NOT SCANNED (a record of a command, or not listed)"
        out.append("CHANGED %s: %s" % (p, kind))
    return out


def main(argv):
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--root", default=".")
    ap.add_argument("--changed", metavar="BASE")
    a = ap.parse_args(argv)
    try:
        out, bad, hits = check(a.root)
    except W.Missing as e:
        print("words_check: %s" % e)
        print("A2=INCONCLUSIVE (an input is missing)")
        return 2
    for l in out:
        print(l)
    if a.changed:
        for l in changed(a.root, a.changed):
            print(l)
    print("HITS=%d" % hits)
    print("A2=%s" % ("PASS" if bad == 0 else "FAIL"))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
