#!/usr/bin/env python3
"""T-22 A2 (NEXT 143, R428): T-20's words check, unchanged, then the same rules over T-22's other changed files.

T-20's `docs/evidence/T-20/words_check.py` runs first, as it is (imported; its lines printed with "T20 " in front): the
barred words and the timing rule over README.md, docs/evidence-index.md, the voice lines, the report card, the README
top's draft and the replay page. Then, with T-20's own word list (BARRED) and timing pattern (TIME, units, EMU):
- WORDS: no barred word, whole words in any case, in each file of FILES (the text files this card wrote; the command
  records it keeps are left out: they print the checks' own lists and texts).
- TIMING: in each judge-facing file of TIMED, every unit (T-20's units: a paragraph, a list item, a table row with its
  caption, a code-block line) holding a timing number says "in emulation". No exemption.
Prints one line per check, then `HITS=<n>` (barred words, T-20's and T-22's) and `A2=PASS` or `A2=FAIL`.
`--changed BASE` also lists the files changed since BASE (`git diff --name-only BASE` and untracked files) that are not
in T-20's files or FILES, each with its kind (binary, empty, record), for the report.
Usage (repository root): python3 -I -B docs/evidence/T-22/words_check.py [--root DIR] [--changed BASE]
Exit 0: A2=PASS; 1: FAIL; 2: an input missing or bad arguments. Reads only; stdlib only.
"""
import argparse
import importlib.util
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.realpath(__file__))


def load(name, path):
    """A module by its file, under a name of its own: T-20's and T-22's checks share their file names."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


W = load("t20_words_check", os.path.join(HERE, "..", "T-20", "words_check.py"))

E = "docs/evidence/T-22/"
TIMED = ["docs/evidence/T-20/system-profiler-f1.md"]
FILES = TIMED + [E + "next-143.txt", E + "plan-143.md", E + "report.md", E + "profiler_numbers.py",
                 E + "profiler-numbers.txt", E + "claims_check.py", E + "words_check.py",
                 E + "tools/test_t22_claims.py", E + "tools/test_t22_words.py", E + "tools/test_t22_profiler.py",
                 E + "suite.sh", E + "index_check.py"]
OPTIONAL = {E + "report.md"}       # written at the close


def check(root, with_t20=True):
    out, bad, hits = [], 0, 0

    def say(ok, line):
        nonlocal bad
        out.append(("PASS " if ok else "FAIL ") + line)
        bad += 0 if ok else 1

    if with_t20:
        o, b, h = W.check(root)
        out += ["T20 " + l for l in o]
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
    for f in TIMED:
        n_t, n_emu = 0, 0
        for line, u in W.units(texts[f]):
            nums = [m.group(0) for m in W.TIME.finditer(u)]
            if not nums:
                continue
            n_t += 1
            if W.EMU in u.lower():
                n_emu += 1
            else:
                say(False, "TIMING %s:%d: %s with no \"in emulation\" in its unit: %s" % (
                    f, line, ", ".join(nums), u.strip()[:100]))
        say(n_t > 0 and n_t == n_emu, "TIMING %s units_with_timing=%d in_emulation=%d" % (f, n_t, n_emu))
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
        if p in FILES or p in W.FILES:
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
