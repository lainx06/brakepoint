#!/usr/bin/env python3
"""SP-01 stop 3 and close, read only: sections 1-LAST of docs/spec-v1.md at a commit against the file on disk, for one
ruling (LAST default 8, as at stop 3; the close uses 14).

Usage (repository root): python3 -I -B docs/evidence/SP-01/scripts/ruling_diff.py RULING [REV [SPEC [LAST]]]
(REV default HEAD; SPEC, the file on disk to compare, default docs/spec-v1.md; LAST, the last section compared,
default 8)
Examples: ruling_diff.py R255 HEAD (stop 3); ruling_diff.py R256 HEAD docs/spec-v1.md 14 (the close)

The ruling's table ("**<RULING> The <n> decisions.**" in docs/tasks/SP-01.md at REV) gives each decision's text. A
change in sections 1-LAST is allowed only when it is one of:
- a line "Ruling: pending" of decision D<s>.<m> replaced by "Ruling: <RULING>: <that decision's text>", word for word;
- an inserted line equal to a backticked line the ruling's "Also ruled" list says to add (R255: D8.5's amendment),
  placed right after a "Ruling:" line of the decision the list names (found as "Under D<s>.<m>").
Anything else in sections 1-LAST is printed in full and counted as a problem. Later sections are not compared. Writes
nothing; stdlib only; git by its absolute path with GIT_* removed. Exit 0 when there is no problem, else 1.
"""
import difflib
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
        sys.exit("ruling_diff: git show %s:%s failed" % (rev, path))
    return p.stdout.decode("utf-8")


def sections_upto(text, last):
    """[(line, decision id or None)] of sections 1-last, in file order."""
    out, cur, dec = [], None, None
    for line in text.split("\n"):
        m = re.match(r"^## (\d+)\. ", line)
        if m:
            cur, dec = int(m.group(1)), None
        elif line.startswith("## "):
            cur, dec = None, None
        d = re.match(r"^### (D\d+\.\d+) ", line)
        if d:
            dec = d.group(1)
        if cur is not None and 1 <= cur <= last:
            out.append((line, dec))
    return out


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    ruling, rev = argv[0], (argv[1] if len(argv) > 1 else "HEAD")
    spec = argv[2] if len(argv) > 2 else "docs/spec-v1.md"
    last = int(argv[3]) if len(argv) > 3 else 8
    card = show(rev, "docs/tasks/SP-01.md")
    start = card.index("**%s The " % ruling)
    part = card[start:]
    also = part[part.index("**Also ruled:**"):]
    nxt = re.search(r"^## ", also, re.M)
    also = also[:nxt.start()] if nxt else also
    table = part[:part.index("**Also ruled:**")]
    texts = dict(re.findall(r"^\| (D\d+\.\d+) \| (.+) \|$", table, re.M))
    inserts = {}
    for bullet in re.split(r"\n(?=- )", also):        # one "Also ruled" bullet at a time
        text = re.sub(r"\s+", " ", bullet)
        m = re.search(r"Under (D\d+\.\d+)\b", text)
        spans = re.findall(r"`([^`]+)`", text)
        if m and spans:
            inserts[spans[-1]] = m.group(1)          # the line to add is the bullet's last backticked span
    old = sections_upto(show(rev, "docs/spec-v1.md"), last)
    new = sections_upto(open(spec, encoding="utf-8").read(), last)
    print("ruling_diff: ruling=%s rev=%s spec=%s table rows=%d inserts=%d; sections 1-%d: %d lines at REV, %d on disk" % (
        ruling, rev, spec, len(texts), len(inserts), last, len(old), len(new)))
    a, b = [l for l, _ in old], [l for l, _ in new]
    rulings, added, problems = [], [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        if op == "replace" and i2 - i1 == j2 - j1:
            for k in range(i2 - i1):
                (ol, od), (nl, nd) = old[i1 + k], new[j1 + k]
                want = "Ruling: %s: %s" % (ruling, texts.get(nd, "\0"))
                if ol == "Ruling: pending" and od == nd and nl == want:
                    rulings.append(nd)
                else:
                    problems.append("changed line in %s:\n    was: %s\n    now: %s" % (nd, ol, nl))
        elif op == "insert":
            for k in range(j1, j2):
                nl, nd = new[k]
                ok = (inserts.get(nl) == nd and k > 0 and new[k - 1][0].startswith("Ruling: ")
                      and new[k - 1][1] == nd)
                if ok:
                    added.append((nd, nl))
                else:
                    problems.append("inserted line in %s: %s" % (nd, nl))
        else:
            for k in range(i1, i2):
                problems.append("%s at REV line in %s: %s" % (op, old[k][1], old[k][0]))
            for k in range(j1, j2):
                problems.append("%s on disk line in %s: %s" % (op, new[k][1], new[k][0]))
    missing = sorted(set(texts) - set(rulings))
    print("ruling_diff: %s lines equal to the table: %d (%s)" % (ruling, len(rulings), " ".join(rulings)))
    for d, l in added:
        print("ruling_diff: inserted after %s's Ruling line, as the ruling says: %s" % (d, l))
    if missing:
        problems.append("table decisions with no ruling line: %s" % " ".join(missing))
    for p in problems:
        print("PROBLEM " + p)
    print("ruling_diff: problems=%d" % len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
