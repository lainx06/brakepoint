#!/usr/bin/env python3
"""throwaway, not product code (T-23: docs/evidence/T-22/index_check.py with T-23's path build/t23. T-22:
docs/evidence/T-21/index_check.py with T-22's path. T-21:
docs/evidence/S-03/index_check.py with T-21's path; S-03's words
follow. S-03: docs/evidence/T-12b/index_check.py with S-03's paths, build/s03 and this
file's own; nothing else changed. T-12b: docs/evidence/T-12/index_check.py with T-12b's paths; before that
(T-12) docs/evidence/T-11b/r381/index_check.py with T-12's paths; first written for
T-11b, R381 item 4; NEXT 106 items 2 and 3): that git's index matches the working tree
for the files a suite run hashes, so the suite runs on what the commit will hold (the stop-6 lesson: tests that list
files with `git ls-files` read the index). Reads build/t23/NAME-files.sha256 (suite.sh's hash list) and asks git, for
those paths only: each is in the index (`git ls-files --error-unmatch`), none differs from its index copy (`git diff
--name-only`), none is untracked (`git ls-files -o`), and each file's sha256 is the list's; it prints each path's
index status against HEAD (`git diff --cached --name-status`: A added, M changed). stdlib only; reads only; git runs
with PATH, HOME and LC_ALL only. Usage (repository root), right before `suite.sh NAME`:
  python3 -I -B docs/evidence/T-23/index_check.py NAME
Last line: index_matches_tree=YES (<n> files: <a> added, <m> changed, <u> unchanged against HEAD) or
index_matches_tree=NO (<reasons>).
"""

import hashlib
import os
import re
import subprocess
import sys

# T-12: the copy sits one folder higher than T-11b's r381/ original, so one ".." less
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, timeout=120, env=env,
                          stdin=subprocess.DEVNULL)


def main(argv):
    if len(argv) != 1 or not re.match(r"^[a-z0-9][a-z0-9-]{0,20}$", argv[0]):
        print("usage: index_check.py NAME")
        return 2
    lst = os.path.join(REPO, "build", "t23", argv[0] + "-files.sha256")
    if not os.path.isfile(lst):
        print("index_matches_tree=NO (no hash list build/t23/%s-files.sha256)" % argv[0])
        return 1
    rows = [l.split("  ", 1) for l in open(lst, encoding="utf-8").read().splitlines() if l]
    paths = [p for _, p in rows]
    bad = []
    for h, p in rows:
        with open(os.path.join(REPO, p), "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != h:
                bad.append("%s is not the list's sha256" % p)
        if git("ls-files", "--error-unmatch", "--", p).returncode != 0:
            bad.append("%s is not in the index" % p)
    diff = [l for l in git("diff", "--name-only", "--", *paths).stdout.decode().splitlines() if l]
    other = [l for l in git("ls-files", "-o", "--exclude-standard", "--", *paths).stdout.decode().splitlines() if l]
    bad += ["%s differs from its index copy" % p for p in diff] + ["%s is untracked" % p for p in other]
    st = dict((l.split("\t", 1)[1], l.split("\t", 1)[0]) for l in
              git("diff", "--cached", "--name-status", "--no-renames", "--", *paths).stdout.decode().splitlines() if l)
    for p in paths:
        print("%s %s" % (st.get(p, "="), p))
    a = sum(1 for p in paths if st.get(p) == "A")
    m = sum(1 for p in paths if st.get(p) == "M")
    if bad:
        print("index_matches_tree=NO (%s)" % "; ".join(bad[:6]))
        return 1
    print("index_matches_tree=YES (%d files: %d added, %d changed, %d unchanged against HEAD)" % (
        len(paths), a, m, len(paths) - a - m))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
