#!/usr/bin/env python3
"""T-04f stop a7b: each "Build and run" row of the old README, matched by its command cell to the new README's row,
must be the same row but for its number. Usage: python3 -I -B a7b_rows.py OLD_README NEW_README (exit 1 if not)."""
import re
import sys


def rows(p):
    r = {}
    for line in open(p, encoding="utf-8"):
        m = re.match(r"^\| ([1-8]) \| (`[^|]*`) \|(.*)$", line.rstrip("\n"))
        if m:
            assert m.group(1) not in r, m.group(1)
            r[m.group(1)] = (m.group(2), m.group(3))
    return r


old, new = rows(sys.argv[1]), rows(sys.argv[2])
assert len(old) == 8 and len(new) == 8, (len(old), len(new))
by_cmd_old = {v[0]: (k, v[1]) for k, v in old.items()}
assert len(by_cmd_old) == 8
same = 0
for n in "12345678":
    cmd, rest = new[n]
    o, orest = by_cmd_old[cmd]
    ok = orest == rest
    same += ok
    print(f"new {n} = old {o} {cmd}: rest of row {'identical' if ok else 'DIFFERS'}")
print(f"rows={len(new)} identical_after_number={same}")
sys.exit(0 if same == 8 else 1)
