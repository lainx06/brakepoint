#!/usr/bin/env python3
"""words_search.py: throwaway evidence script, not product code (T-12b; CLAUDE.md Git: no absolute paths or user
names in committed files; T-04f: a check is committed and its record made from it). Searches each file a paths file
names for a home path, the system's temporary folder and the login word (the login as a whole word, so `porcelain` is
no hit: T-01c stop 3). The patterns are built at run time, so this file spells none of them (R220).

  python3 -I -B docs/evidence/T-12b/words_search.py PATHS_FILE      (one repository path per line)

Prints `SEARCH <path> hits=<n>` per file, each hit's line number (never the line's text), and `SEARCH_TOTAL hits=<n>`.
Exit 0 when no file holds a hit, 1 when one does, 2 on misuse. stdlib only; reads only.
"""
import os
import pwd
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def patterns():
    login = pwd.getpwuid(os.getuid()).pw_name
    slash = os.sep
    return [("home", re.compile(re.escape(slash + "ho" + "me" + slash))),
            ("tmp", re.compile(re.escape(slash + "t" + "mp" + slash))),
            ("login", re.compile(r"(?<![A-Za-z0-9_])" + re.escape(login) + r"(?![A-Za-z0-9_])"))]


def main(argv):
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    with open(argv[0], encoding="utf-8") as f:
        paths = [l for l in f.read().split("\n") if l]
    pats, total = patterns(), 0
    for p in paths:
        with open(os.path.join(REPO, p), "rb") as f:
            text = f.read().decode("latin-1")
        hits = [(n, kind) for n, line in enumerate(text.split("\n"), 1) for kind, rx in pats if rx.search(line)]
        total += len(hits)
        print("SEARCH %s hits=%d%s" % (p, len(hits), "".join(" %s:%d" % (k, n) for n, k in hits)))
    print("SEARCH_TOTAL hits=%d" % total)
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
