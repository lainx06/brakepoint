#!/usr/bin/env python3
"""T-04e scope 1 (plan.md section 1): compare a committed report file with a regenerated one, byte for byte.

    first_diff.py COMMITTED REGENERATED

Both must exist and be non-empty (CLAUDE.md, Evidence); it prints their sizes and SHA-256, then SAME, or the first
difference: the byte offset, the line number and both lines (cut at 160 characters). For a .json pair it also lists
the key paths whose values differ (at most 12), to show where the difference comes from. Exit 0 SAME, 1 DIFFERENT,
2 when an input is missing or empty. It writes nothing."""

import hashlib
import json
import sys


def paths(a, b, at=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            p = "%s.%s" % (at, k) if at else k
            if k not in a:
                yield p + " (only regenerated)"
            elif k not in b:
                yield p + " (only committed)"
            else:
                yield from paths(a[k], b[k], p)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from paths(x, y, "%s[%d]" % (at, i))
    elif a != b:
        yield at + (" (list length %d, regenerated %d)" % (len(a), len(b))
                    if isinstance(a, list) and isinstance(b, list) else "")


def cut(line):
    s = line.decode("utf-8", "replace")
    return repr(s if len(s) <= 160 else s[:160] + "...")


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    data = []
    for name, p in (("committed", argv[1]), ("regenerated", argv[2])):
        try:
            with open(p, "rb") as f:
                b = f.read()
        except OSError as e:
            print("  %s: cannot be read (%s)" % (name, e.strerror))
            return 2
        if not b:
            print("  %s: empty" % name)
            return 2
        print("  %s: %d bytes, sha256 %s" % (name, len(b), hashlib.sha256(b).hexdigest()))
        data.append(b)
    a, b = data
    if a == b:
        print("  SAME")
        return 0
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    line = a.count(b"\n", 0, i) + 1
    s = a.rfind(b"\n", 0, i) + 1
    ea, eb = a.find(b"\n", s), b.find(b"\n", s)
    print("  DIFFERENT: first difference at byte %d, line %d" % (i, line))
    print("    committed:   %s" % cut(a[s:ea if ea >= 0 else len(a)]))
    print("    regenerated: %s" % cut(b[s:eb if eb >= 0 else len(b)]))
    if argv[1].endswith(".json"):
        try:
            d = list(paths(json.loads(a), json.loads(b)))
        except ValueError as e:
            print("    (not JSON: %s)" % e)
        else:
            print("    key paths that differ: %d%s" % (len(d), "" if len(d) <= 12 else " (first 12 shown)"))
            for p in d[:12]:
                print("      %s" % p)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
