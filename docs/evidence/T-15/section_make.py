#!/usr/bin/env python3
"""T-15 step (1) (R354 item 8): make the new docs/scenario-format.md from the ruled text, by script.

    python3 -I -B docs/evidence/T-15/section_make.py OUT

OUT (a new file; refused if it exists) gets: docs/scenario-format.md at 2ac2596, byte for byte; one empty line; the
ruled text (a2_ruled.ruled(): the draft at cd4a60b with edit (a)) with edit (b): each line over 120 characters is
broken at the last space at or before column 120 that is outside a code span (an even number of backticks before
it), the rest going on a new line with the item's continuation indent (two spaces under "- ", three under "1. ", else
the line's own indent), again while it is over 120. No other line changes; no word changes. Prints each rewrapped
line's plan line number and lengths, and OUT's sha256. Exit 0 written; 1 refused."""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import a2_ruled  # noqa: E402

LIST = re.compile(r"^( *)(- |[0-9]+\. )")


def rewrap(line):
    m = LIST.match(line)
    cont = m.group(1) + " " * len(m.group(2)) if m else re.match(r" *", line).group(0)
    out = []
    while len(line) > a2_ruled.WIDTH:
        first = len(line) - len(line.lstrip(" "))
        cut, ticks = None, 0
        for i, ch in enumerate(line[:a2_ruled.WIDTH + 1]):
            if ch == "`":
                ticks += 1
            elif ch == " " and i > first and ticks % 2 == 0 and i > len(cont):
                cut = i
        if cut is None:
            raise a2_ruled.Bad("no place to break a line: %r" % line[:60])
        out.append(line[:cut])
        line = cont + line[cut + 1:]
    out.append(line)
    return out


def main(argv):
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 1
    if os.path.lexists(argv[0]):
        print("section_make: refusing: %s exists" % argv[0], file=sys.stderr)
        return 1
    try:
        body, first = a2_ruled.ruled()
        old = a2_ruled.old()
    except a2_ruled.Bad as e:
        print("section_make: refusing: %s" % e, file=sys.stderr)
        return 1
    new_lines = []
    for n, line in enumerate(body):
        parts = rewrap(line)
        if len(parts) > 1:
            print("rewrapped plan line %d (%d characters) into %s" % (first + n, len(line),
                                                                     " + ".join(str(len(p)) for p in parts)))
        new_lines += parts
    if " ".join(" ".join(new_lines).split()) != " ".join(" ".join(body).split()):
        print("section_make: refusing: the rewrap changed the words", file=sys.stderr)
        return 1
    data = old + b"\n" + ("\n".join(new_lines) + "\n").encode("utf-8")
    with open(argv[0], "xb") as f:
        f.write(data)
    print("ruled lines %d (plan lines %d..%d), section lines written %d, old file %d bytes, new file %d bytes" % (
        len(body), first, first + len(body) - 1, len(new_lines), len(old), len(data)))
    print("sha256 %s  %s" % (a2_ruled.sha(data), os.path.basename(argv[0])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
