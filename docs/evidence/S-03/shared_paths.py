#!/usr/bin/env python3
"""throwaway, not product code (S-03 scope 2): a text search for paths two test modules could share, behind
tools/loop/serial-modules.txt being empty.

Usage (repository root): python3 -I -B docs/evidence/S-03/shared_paths.py      (reads only; exit 0, or 1 on a hit)
Files read: tests/host/*.py and docs/evidence/*/tools/*.py (test modules and their helpers; S-03's own left out,
its trees are temporary folders). Three listings:
1. ROOT lines: every line that joins the real repository root (a name REPO, ROOT, REPO_ROOT, TOP or HERE) with
   "build", or defines SCRATCH_TOP: the fixed places under build/ that tests write.
2. NAME lines: for the last quoted word of each such place, the files that hold that word. A place named in one
   file only belongs to one module, or to one kit whose users pick their own folder below it (listing 3).
3. SCRATCH names: every literal first argument of Scratch(...), Lab(...) and mirror_scratch(...), the folders below
   the kits' places; a literal used twice is a HIT. A call with a name that is not a literal is listed to be read.
Limits: a search of the text. A path built another way (a variable, a helper outside these folders, a program a test
runs) is not seen; the four parallel runs of S-03 (the probe's run 2, A1's two, the first try) are the other half of
the evidence, and neither half shows there is no shared path.
"""
import glob
import os
import re
import sys

ROOT_LINE = re.compile(r"\b(REPO|ROOT|REPO_ROOT|TOP|HERE)\b[^#\n]*[\"']build[\"'/]|SCRATCH_TOP\s*=")
SCRATCH = re.compile(r"\b(mirror_scratch|Scratch|Lab)\(([^)]*)\)")
WORD = re.compile(r"[\"']([A-Za-z0-9_.-]+)[\"']")


def main():
    files = sorted(glob.glob("tests/host/*.py") + [p for p in glob.glob("docs/evidence/*/tools/*.py")
                                                    if not p.startswith("docs/evidence/S-03/")])
    text = {}
    for p in files:
        with open(p, encoding="utf-8", errors="replace") as f:
            text[p] = f.read()
    print("# files read: %d" % len(files))
    names = {}
    for p in files:
        for n, line in enumerate(text[p].split("\n"), 1):
            if ROOT_LINE.search(line) and "docs" not in WORD.findall(line):
                words = [w for w in WORD.findall(line) if w not in ("build", "w", "r", "rb", "wb")]
                print("ROOT %s:%d: %s" % (p, n, line.strip()[:150]))
                if words:
                    names.setdefault(words[-1], set())
    hits = 0
    for name in sorted(names):
        holders = [p for p in files if re.search(r"[\"'/]" + re.escape(name) + r"[\"'/]", text[p])]
        mods = [p for p in holders if os.path.basename(p).startswith("test_")]
        print("NAME %-24s files=%d test modules=%d: %s" % (name, len(holders), len(mods), " ".join(holders)))
    seen = {}
    for p in files:
        for m in SCRATCH.finditer(text[p]):
            arg = m.group(2).split(",")[0].strip()
            lit = re.fullmatch(r"[\"']([^\"']+)[\"']", arg)
            if lit:
                seen.setdefault(lit.group(1), []).append(p)
            elif arg and not arg[0].isupper() and "." not in arg.split("(")[0] and arg not in ("self", "name"):
                print("SCRATCH not a literal (read the call) %s: %s" % (p, m.group(0)[:100]))
            elif arg == "name":
                print("SCRATCH passes its caller's name %s: %s" % (p, m.group(0)[:100]))
    for name in sorted(seen):
        if len(seen[name]) > 1:
            hits += 1
            print("HIT scratch name %s used %d times: %s" % (name, len(seen[name]), " ".join(seen[name])))
    print("SCRATCH literal names: %d, used twice: %d" % (len(seen), hits))
    print("SHARED_PATHS hits=%d (a text search: see the limits in this script's head)" % hits)
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
