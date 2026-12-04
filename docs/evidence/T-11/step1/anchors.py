#!/usr/bin/env python3
"""T-11 step 1 (plan section Q-P1, "Tests that pin today's text"; CLAUDE.md T-16 lesson): before step 1 edits them,
list every test and evidence-script string literal that anchors on a line step 1 changes or removes.

    python3 -I -B docs/evidence/T-11/step1/anchors.py

The lines (read from HEAD's blobs, `git show HEAD:<path>`): target/include/sim_core.h 79 and 81 (the two defines that
move to sim_motor.h), target/include/sim_motor.h 51 (the enum's last line, which gains a comma), and
docs/device-contract.md 1, 41 and 396 (the two changed clauses and the rewrapped F7 line). The literals: every string
constant of every tracked .py file under tests/ and docs/evidence/T-15, T-16, T-17 (Python's ast), and every C string
literal of every tracked .c and .h file under tests/ (a plain regex), of 6 characters or more. A literal is printed
when it is a substring of one of the lines. Writes nothing. Last line: anchors=<n>."""

import ast
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
LINES = {"target/include/sim_core.h": (79, 81), "target/include/sim_motor.h": (51,),
         "docs/device-contract.md": (1, 41, 396)}
ROOTS = ("tests/", "docs/evidence/T-15/", "docs/evidence/T-16/", "docs/evidence/T-17/")
C_STR = re.compile(r'"((?:[^"\\\n]|\\.)*)"')


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), check=True, capture_output=True).stdout


def literals(path, text):
    if path.endswith(".py"):
        try:
            tree = ast.parse(text)
        except SyntaxError:
            print("UNREADABLE %s" % path)
            return []
        return [(n.lineno, n.value) for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        out += [(i, m.group(1)) for m in C_STR.finditer(line)]
    return out


def main():
    targets = []
    for path, nums in LINES.items():
        lines = git("show", "HEAD:" + path).decode("utf-8").splitlines()
        for n in nums:
            targets.append(("%s:%d" % (path, n), lines[n - 1]))
            print("line %s: %s" % (targets[-1][0], lines[n - 1][:100]))
    files = [f for f in git("ls-files", "-z").decode("utf-8").split("\0")
             if f.startswith(ROOTS) and (f.endswith(".py") or (f.startswith("tests/") and f.endswith((".c", ".h"))))]
    hits = 0
    for f in sorted(files):
        text = git("show", "HEAD:" + f).decode("utf-8", "replace")
        for lineno, lit in literals(f, text):
            for where, line in targets:
                if len(lit) >= 6 and lit in line:
                    hits += 1
                    print("ANCHOR %s:%d %r in %s" % (f, lineno, lit[:80], where))
    print("files=%d" % len(files))
    print("anchors=%d" % hits)
    return 0


if __name__ == "__main__":
    sys.exit(main())
