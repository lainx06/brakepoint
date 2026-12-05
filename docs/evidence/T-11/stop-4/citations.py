#!/usr/bin/env python3
"""T-11 stop 4: which line citations of docs/scenario-format.md, docs/trace-format.md and docs/isolation.md a doc change
moves. Throwaway evidence code, stdlib only.

    python3 -I -B docs/evidence/T-11/stop-4/citations.py <repo> <clone>...

Reads, in <repo> (its working tree, which must equal HEAD for the files read), every citation `docs/<doc>:<a>` or
`docs/<doc>:<a>-<b>` (a backtick allowed before the colon) in docs/spec-v1.md, docs/tasks/*.md and target/include/*.h.
For each <clone> (a copy with the doc changes made), a citation is `same` when lines a..b of the clone's doc equal lines
a..b of <repo>'s; `moved` when they differ but <repo>'s lines a..b occur, whole and in order, at another place in the
clone's doc; else `changed` (the cited text itself was edited). Prints one line per citation: the citing file and line,
the cited range, the cited first line's first 24 characters in <repo>, and the verdict per clone (c1, c2, ...); then
counts per citing file, cited doc and clone."""

import glob
import os
import re
import sys

DOCS = ("scenario-format.md", "trace-format.md", "isolation.md")
CITE = re.compile(r"docs/(%s)`?:(\d+)(?:-(\d+))?" % "|".join(re.escape(d) for d in DOCS))


def lines(root, doc):
    with open(os.path.join(root, "docs", doc), encoding="utf-8") as f:
        return f.read().split("\n")


def verdict(old, new, a):
    n = len(old)
    if new[a - 1:a - 1 + n] == old:
        return "same"
    if n and any(new[i:i + n] == old for i in range(len(new) - n + 1)):
        return "moved"
    return "changed"


def main(argv):
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    repo, clones = argv[0], argv[1:]
    base = {d: lines(repo, d) for d in DOCS}
    other = [{d: lines(c, d) for d in DOCS} for c in clones]
    citing = [os.path.join(repo, "docs", "spec-v1.md")]
    citing += sorted(glob.glob(os.path.join(repo, "docs", "tasks", "*.md")))
    citing += sorted(glob.glob(os.path.join(repo, "target", "include", "*.h")))
    counts = {}
    for c in clones:
        print("c%d: %s" % (clones.index(c) + 1, os.path.relpath(c, repo)))
    for path in citing:
        rel = os.path.relpath(path, repo)
        with open(path, encoding="utf-8") as f:
            text = f.read().split("\n")
        for n, l in enumerate(text, 1):
            for m in CITE.finditer(l):
                doc, a = m.group(1), int(m.group(2))
                b = int(m.group(3) or a)
                old = base[doc][a - 1:b]
                v = [verdict(old, o[doc], a) for o in other]
                first = (base[doc][a - 1] if a - 1 < len(base[doc]) else "<past the end>")[:24]
                rng = m.group(2) + ("-" + m.group(3) if m.group(3) else "")
                says = " ".join("c%d=%s" % (i + 1, x) for i, x in enumerate(v))
                print("%s:%d docs/%s:%s | %s | %s" % (rel, n, doc, rng, first, says))
                for i, x in enumerate(v):
                    key = (rel, doc, i + 1)
                    counts.setdefault(key, {"same": 0, "moved": 0, "changed": 0})[x] += 1
    print("counts (citing file, cited doc, clone: same, moved, changed):")
    for (rel, doc, i), c in sorted(counts.items()):
        print("  %s docs/%s c%d: same %d, moved %d, changed %d" % (rel, doc, i, c["same"], c["moved"], c["changed"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
