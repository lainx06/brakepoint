#!/usr/bin/env python3
"""T-17 plan (NEXT 91 item 3; CLAUDE.md lesson T-16: list a header's anchored test literals by script before planning a
change to that header): every string literal in the repository's Python tests and evidence scripts that occurs verbatim
in a file this card plans to change. Reads only; writes nothing but its standard output.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/anchors.py

The files: target/include/sim_core.h, target/include/sim_scenario.h, target/sim/simd.c and tests/host/sim_model.py.
The literals: every str constant of 12 or more characters holding one of ( ; = -> % [ { (code, not prose), in
tests/host/*.py and in every *.py under docs/evidence/ (other cards' mutant and identity scripts included). For each,
the target line it starts on, its count in that file, and the script lines that hold it. A file's own literals are not
counted against itself (sim_model.py's format strings are its own). Exit 0 when it ran."""

import ast
import glob
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
TARGETS = ("target/include/sim_core.h", "target/include/sim_scenario.h", "target/sim/simd.c",
           "tests/host/sim_model.py")
MARKS = ("(", ";", "=", "->", "%", "[", "{")


def main():
    texts = {}
    for n in TARGETS:
        with open(os.path.join(REPO, n), encoding="utf-8") as f:
            texts[n] = f.read()
    files = sorted(set(glob.glob(os.path.join(REPO, "tests", "host", "*.py")) +
                       glob.glob(os.path.join(REPO, "docs", "evidence", "**", "*.py"), recursive=True)))
    files = [p for p in files if os.path.realpath(p) != os.path.realpath(__file__)]
    hits = {}
    unread = []
    for path in files:
        try:
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
        except (SyntaxError, UnicodeDecodeError) as e:
            unread.append("%s (%s)" % (os.path.relpath(path, REPO), type(e).__name__))
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                s = node.value
                if len(s) >= 12 and any(c in s for c in MARKS):
                    for n, t in texts.items():
                        if s in t and os.path.realpath(path) != os.path.realpath(os.path.join(REPO, n)):
                            hits.setdefault((n, s), set()).add("%s:%d" % (os.path.relpath(path, REPO), node.lineno))
    print("scripts read: %d; unreadable: %d" % (len(files) - len(unread), len(unread)))
    for u in unread:
        print("  UNREADABLE %s" % u)
    for n in TARGETS:
        mine = sorted(((s, w) for (m, s), w in hits.items() if m == n), key=lambda x: texts[n].find(x[0]))
        print("%s: %d literal(s)" % (n, len(mine)))
        for s, where in mine:
            t = texts[n]
            line = t[:t.find(s)].count("\n") + 1
            print("  %s:%d count=%d %r <- %s" % (n, line, t.count(s), s, ", ".join(sorted(where))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
