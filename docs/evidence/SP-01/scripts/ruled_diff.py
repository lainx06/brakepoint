#!/usr/bin/env python3
"""SP-01 stop 2, read only: sections 1, 6, 7 and 8 of docs/spec-v1.md at a commit against the file on disk.

Usage (repository root): python3 -I -B docs/evidence/SP-01/scripts/ruled_diff.py [REV]   (default HEAD)

R253 (docs/tasks/SP-01.md, "Stop-1 ruling"): each "Ruling: pending" line of those sections becomes "Ruling: R253: "
plus the ruling text, word for word; D1.7's wording fix; nothing else changes there. This prints, per section, the line
count, the changed lines, how many are pending-to-R253 ruling lines, and every other changed line in full, and checks
each R253 line's text against the ruling table read from docs/tasks/SP-01.md at REV. Writes nothing. Stdlib only.
"""
import os
import re
import subprocess
import sys


def show(rev, path):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0")
    p = subprocess.run(["/usr/bin/git", "--no-replace-objects", "show", "%s:%s" % (rev, path)], stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=120)
    if p.returncode != 0:
        sys.exit("ruled_diff: git show %s:%s failed" % (rev, path))
    return p.stdout.decode("utf-8")


def sections(text):
    out, cur, dec = {}, None, None
    for line in text.split("\n"):
        m = re.match(r"^## (\d+)\. ", line)
        if m:
            cur = int(m.group(1))
        elif line.startswith("## "):
            cur = None
        d = re.match(r"^### (D\d+\.\d+) ", line)
        if d:
            dec = d.group(1)
        if cur in (1, 6, 7, 8):
            out.setdefault(cur, []).append((line, dec))
    return out


def main(argv):
    rev = argv[0] if argv else "HEAD"
    card = show(rev, "docs/tasks/SP-01.md")
    table = card[card.index("**R253 The 37 decisions.**"):card.index("**Also ruled:**")]
    rulings = dict(re.findall(r"^\| (D\d+\.\d+) \| (.+) \|$", table, re.M))
    old = sections(show(rev, "docs/spec-v1.md"))
    new = sections(open("docs/spec-v1.md", encoding="utf-8").read())
    print("ruled_diff: rev=%s R253 rows=%d" % (rev, len(rulings)))
    total = rul = bad = 0
    for n in (1, 6, 7, 8):
        if len(old[n]) != len(new[n]):
            print("section %d: line counts differ (%d at REV, %d on disk)" % (n, len(old[n]), len(new[n])))
            bad += 1
            continue
        changed = [(a, b) for a, b in zip(old[n], new[n]) if a[0] != b[0]]
        r = [(a, b) for a, b in changed if a[0] == "Ruling: pending" and b[0].startswith("Ruling: R253: ")]
        for a, b in r:
            if b[0][len("Ruling: R253: "):] != rulings.get(b[1]):
                print("section %d: %s's ruling text differs from R253's table" % (n, b[1]))
                bad += 1
        print("section %d: lines=%d changed=%d rulings=%d other=%d" % (n, len(new[n]), len(changed), len(r),
                                                                       len(changed) - len(r)))
        for a, b in changed:
            if (a, b) not in r:
                print("  other, in %s:\n    was: %s\n    now: %s" % (b[1], a[0], b[0]))
        total += len(changed)
        rul += len(r)
    print("ruled_diff: changed=%d rulings=%d (each equal to R253's text: %s) problems=%d" % (
        total, rul, "yes" if bad == 0 else "no", bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
