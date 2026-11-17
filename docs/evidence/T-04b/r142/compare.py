#!/usr/bin/env python3
"""T-04b R142 (R141 #4: "Every verdict compared with its earlier run; any difference is a finding"): a run's verdicts
compared with its earlier run's, one CHECK line per compared item.

    compare.py cells NEW_JSON OLD_JSON
        two `checker/check.py baseline` outputs (format 1, a "rows" list): every (row, rule) cell's `applies` and
        `verdict` equal in both, with the same set of cells.
    compare.py tests NEW_RUN_DIR OLD_RUN_DIR
        the TEST lines of two runs' serial.log (CR stripped): the same row ids in the same order, each with the same
        verdict word; and the TESTS summary line's counts.

Before comparing: both inputs exist, are non-empty, and parse; a cells file has at least one cell and no cell twice;
a serial log has at least one TEST line and one TESTS line. Exit 0 when everything compared is equal; 1 when anything
differs or an input is not what is described; 2 for bad arguments. It changes nothing.
"""

import json
import os
import re
import sys

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad += 1


def nonempty(path):
    ok = os.path.isfile(path) and os.path.getsize(path) > 0
    check(ok, "%s exists and is not empty (%d bytes)" % (path, os.path.getsize(path) if os.path.isfile(path) else -1))
    return ok


def cells_of(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    out = {}
    for r in d["rows"]:
        key = (r["row"], r["rule"])
        if key in out:
            raise ValueError("%s: cell %s %s twice" % (path, key[0], key[1]))
        out[key] = (r["applies"], r["verdict"])
    if not out:
        raise ValueError("%s: no cell" % path)
    return out


def cells(new, old):
    if not (nonempty(new) and nonempty(old)):
        return
    try:
        a, b = cells_of(new), cells_of(old)
    except (ValueError, KeyError, TypeError) as e:
        check(False, "both parse: %s" % e)
        return
    check(set(a) == set(b), "the same %d cells in both (new %d, earlier %d)" % (len(b), len(a), len(b)))
    equal = 0
    for key in sorted(set(a) | set(b)):
        x, y = a.get(key), b.get(key)
        if x == y:
            equal += 1
        check(x == y, "%s %s new applies=%s %s; earlier applies=%s %s" % (
            key[0], key[1], x[0] if x else "-", x[1] if x else "-", y[0] if y else "-", y[1] if y else "-"))
    print("compare cells: %d of %d cells equal" % (equal, len(set(a) | set(b))))


def tests_of(run):
    with open(os.path.join(run, "serial.log"), encoding="latin-1") as f:
        text = f.read().replace("\r", "")
    rows = re.findall(r"(?m)^TEST (\S+) (PASS|FAIL|INCONCLUSIVE)\b", text)
    summary = re.findall(r"(?m)^(TESTS total=\d+ pass=\d+ fail=\d+ inconclusive=\d+)", text)
    if not rows or len(summary) != 1:
        raise ValueError("%s: %d TEST line(s), %d TESTS line(s)" % (run, len(rows), len(summary)))
    return rows, summary[0]


def tests(new, old):
    if not (nonempty(os.path.join(new, "serial.log")) and nonempty(os.path.join(old, "serial.log"))):
        return
    try:
        (a, sa), (b, sb) = tests_of(new), tests_of(old)
    except ValueError as e:
        check(False, "both have their TEST lines: %s" % e)
        return
    check([r for r, _ in a] == [r for r, _ in b], "the same %d rows in the same order (new %d, earlier %d)" % (
        len(b), len(a), len(b)))
    da, db = dict(a), dict(b)
    for row in [r for r, _ in b] + [r for r, _ in a if r not in db]:
        check(da.get(row) == db.get(row), "TEST %s new %s; earlier %s" % (row, da.get(row, "-"), db.get(row, "-")))
    check(sa == sb, "summary new '%s'; earlier '%s'" % (sa, sb))


def main(argv):
    if len(argv) != 4 or argv[1] not in ("cells", "tests"):
        print(__doc__)
        return 2
    (cells if argv[1] == "cells" else tests)(argv[2], argv[3])
    print("compare %s: %s" % (argv[1], "all equal" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
