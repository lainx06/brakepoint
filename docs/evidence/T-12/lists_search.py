#!/usr/bin/env python3
"""throwaway, not product code (T-12, R388 item 2; NEXT 110 item 4): before a step commits new files, the tests and
tools that list committed files, and which of the step's files their lists take.

Scope: every tracked file the suite or a guard runs from: tests/host (*.py, *.sh), host (*.py, *.sh), tools/,
checker/, checker8/, the Makefile and docs/evidence/*/tools/. Two kinds of listing are searched:
- `ls-files` calls: the line and the two after it (calls wrap) are read for quoted string literals; each literal that
  is not a git word or an option is a pathspec, and `git ls-files -- <pathspec>` (the index: run after staging) says
  which of the step's files it takes. A literal holding a variable ($, %, {) or starting with / is listed as not
  evaluated, one git refuses as refused; a call with no literal pathspec on those lines is listed as such. Each of
  those is read by hand.
- directory walkers (os.walk, glob.glob, os.listdir, os.scandir, .rglob, .iterdir): each line is listed with
  NAMES=yes when it holds a literal that names a folder of the step's files (or a part of one), to be read.
stdlib only; reads only; git runs with PATH, HOME and LC_ALL only.
Usage (repository root): python3 -I -B docs/evidence/T-12/lists_search.py PATHS_FILE   (one step file per line)
"""
import hashlib
import os
import re
import subprocess
import sys

SCOPE = ("tests/host/*.py", "tests/host/*.sh", "host/*.py", "host/*.sh", "tools", "checker", "checker8", "Makefile",
         "docs/evidence/*/tools")
WALKER = re.compile(r"os\.walk\(|glob\.glob\(|\.rglob\(|os\.listdir\(|os\.scandir\(|\.iterdir\(")
LITERAL = re.compile(r"\"([^\"\\]*)\"|'([^'\\]*)'")
GIT_WORDS = {"git", "ls-files", "-C", "--", "-z", "--error-unmatch", "-o", "--others", "--cached", "--stage", "-s",
             "--full-name", "--exclude-standard", "HEAD", "ls-tree", "-r", "--name-only", "utf-8", "replace", ""}
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LC_ALL": "C"}


def git(*args, check=True):
    p = subprocess.run(("git",) + args, capture_output=True, text=True, env=ENV, timeout=120)
    if p.returncode != 0 and not check:
        return None
    if p.returncode != 0:
        raise SystemExit("lists_search: git %s: exit %d: %s" % (" ".join(args), p.returncode, p.stderr.strip()))
    return p.stdout


def main():
    with open(__file__, "rb") as f:
        me = hashlib.sha256(f.read()).hexdigest()
    with open(sys.argv[1], encoding="utf-8") as f:
        step = sorted({line.strip() for line in f if line.strip()})
    staged = set(git("ls-files", "--", *step).split("\n")) - {""}
    if staged != set(step):
        raise SystemExit("lists_search: not staged: %s" % sorted(set(step) - staged))
    parts = set()
    for path in step:
        bits = path.split("/")[:-1]
        parts.update("/".join(bits[:i]) for i in range(1, len(bits) + 1))
        parts.update(bits)
    files = git("ls-files", "--", *SCOPE).split("\n")
    print("# T-12 R388 item 2: the listings of committed files, against the step's %d files (%s)" % (len(step),
                                                                                                  sys.argv[1]))
    print("# by docs/evidence/T-12/lists_search.py, sha256 %s; %d files in scope" % (me, len([f for f in files if f])))
    ls_lines = ls_taking = walk_lines = walk_naming = 0
    for name in files:
        if not name:
            continue
        with open(name, encoding="utf-8", errors="replace") as f:
            lines = f.read().split("\n")
        for i, line in enumerate(lines):
            if "ls-files" in line and not line.lstrip().startswith("#"):
                ls_lines += 1
                text = " ".join(lines[i:i + 3])
                specs = [a or b for a, b in LITERAL.findall(text)]
                specs = [s for s in specs if s not in GIT_WORDS and not s.startswith("-") and " " not in s]
                taken, unread = set(), []
                for spec in specs:
                    if re.search(r"[$%{]", spec) or spec.startswith("/"):
                        unread.append("not evaluated: " + spec)
                        continue
                    out = git("ls-files", "--", spec, check=False)
                    if out is None:
                        unread.append("refused by git: " + spec)
                        continue
                    taken |= set(out.split("\n")) & set(step)
                if not specs:
                    print("LS %s:%d no literal pathspec (read the call): %s" % (name, i + 1, line.strip()[:110]))
                    continue
                ls_taking += bool(taken)
                kinds = sorted({os.path.splitext(t)[1] or os.path.basename(t) for t in taken})
                print("LS %s:%d pathspecs=%s takes=%d%s%s" % (
                    name, i + 1, [x for x in specs if not any(u.endswith(": " + x) for u in unread)], len(taken),
                    (" kinds=%s" % ",".join(kinds)) if taken else "", (" (%s)" % "; ".join(unread)) if unread else ""))
            if WALKER.search(line) and not line.lstrip().startswith("#"):
                walk_lines += 1
                lits = [a or b for a, b in LITERAL.findall(line)]
                names = any(lit.strip("/") in parts for lit in lits if lit)
                walk_naming += names
                print("WALK %s:%d NAMES=%s %s" % (name, i + 1, "yes" if names else "no", line.strip()[:110]))
    print("LS_LINES %d LS_TAKING %d WALK_LINES %d WALK_NAMING %d" % (ls_lines, ls_taking, walk_lines, walk_naming))


if __name__ == "__main__":
    main()
