#!/usr/bin/env python3
"""T-01e (NEXT 27): compare two redgreen.sh summaries test by test: for every test in both, its result line and its
failure lines (`    | ...`, the first line of each failure block). Usage, from the repository root:
  python3 -I -B docs/evidence/T-01e/red_compare.py OLD NEW
Prints the counts, the tests in only one, and each test that differs. Exit 0 when every test in both has the same
result and failure lines and NEW has at least one test in common with OLD; 1 otherwise; 2 for bad arguments."""

import re
import sys


def parse(path):
    res, msg, cur = {}, {}, None
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            m = re.match(r"^(test_\w+) +(ok|FAIL|ERROR|skipped.*)$", line)
            if m:
                cur = m.group(1)
                res[cur], msg[cur] = m.group(2), []
            elif line.startswith("    | ") and cur:
                msg[cur].append(line)
    return res, msg


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    (a, am), (b, bm) = parse(argv[0]), parse(argv[1])
    common = sorted(set(a) & set(b))
    print("tests in %s: %d; in %s: %d; in both: %d" % (argv[0], len(a), argv[1], len(b), len(common)))
    print("only in %s: %s" % (argv[0], sorted(set(a) - set(b))))
    print("only in %s: %s" % (argv[1], sorted(set(b) - set(a))))
    differ = [t for t in common if a[t] != b[t] or am[t] != bm[t]]
    print("same result and failure lines: %d of %d" % (len(common) - len(differ), len(common)))
    for t in differ:
        print("DIFFERS: %s %s / %s" % (t, a[t], b[t]))
    return 0 if common and not differ else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
