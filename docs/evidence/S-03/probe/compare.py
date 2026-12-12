#!/usr/bin/env python3
"""compare.py: throwaway (S-03 probe, R412 item 2): the (folder, test id, outcome) lines of two host-suite outputs.

Usage: python3 -I build/s03/probe/compare.py SERIAL_RECORD PARALLEL_ALL
Reads `unittest -v` result lines (a result on the test's own line, or on a later line when output came between),
groups them by the `host-test...: PASS|FAIL` line that ends each folder's part, and checks its own count of result
lines against the sum of the runner's `Ran <n> tests` lines on each side (a parser that misses a line says so).
Prints SAME=YES only if both counts agree with the runners' and the two multisets are equal. Exit 0 then, else 1.
"""
import collections
import re
import sys

OUTCOME = r"(ok|FAIL|ERROR|expected failure|unexpected success|skipped .*)"
FULL = re.compile(r"^(\w+) \(([\w.]+)\) \.\.\. " + OUTCOME + r"$")
START = re.compile(r"^(\w+) \(([\w.]+)\)( \.\.\. .*)?$")
TAIL = re.compile(r"(?:^|\.\.\. |\s)" + OUTCOME + r"$")
RAN = re.compile(r"^Ran (\d+) tests? in ")
LABEL = re.compile(r"^host-test(?: \((.+?)\))?: (PASS|FAIL)")


def read(path):
    for f in (path,):
        with open(f, "rb") as fh:
            data = fh.read()
    if not data:
        raise SystemExit("compare: empty input: %s" % path)
    tests = collections.Counter()
    ran = collections.Counter()
    labels = {}
    cur, cur_ran, pending, unresolved = [], 0, None, []
    for raw in data.decode("utf-8", "replace").split("\n"):
        line = raw.rstrip("\r")
        m = FULL.match(line)
        if m:
            if pending:
                unresolved.append(pending)
                pending = None
            cur.append((m.group(2), m.group(3).split(" ")[0] if m.group(3).startswith("skipped") else m.group(3)))
            continue
        m = START.match(line)
        if m:
            if pending:
                unresolved.append(pending)
            pending = m.group(2)
            continue
        m = RAN.match(line)
        if m:
            cur_ran += int(m.group(1))
            if pending:
                unresolved.append(pending)
                pending = None
            continue
        m = LABEL.match(line)
        if m:
            sec = m.group(1) or "tests/host"
            for t in cur:
                tests[(sec,) + t] += 1
            ran[sec] += cur_ran
            labels[sec] = m.group(2)
            cur, cur_ran = [], 0
            continue
        if pending:
            m = TAIL.search(line)
            if m:
                o = m.group(1)
                cur.append((pending, "skipped" if o.startswith("skipped") else o))
                pending = None
    if cur or cur_ran:
        raise SystemExit("compare: %s: result lines after the last host-test line" % path)
    return tests, ran, labels, unresolved


def main(argv):
    a, a_ran, a_lab, a_un = read(argv[1])
    b, b_ran, b_lab, b_un = read(argv[2])
    ok = True
    for name, t, ran, lab, un in (("serial", a, a_ran, a_lab, a_un), ("parallel", b, b_ran, b_lab, b_un)):
        n = sum(t.values())
        r = sum(ran.values())
        print("%s: result lines=%d runner's Ran total=%d folders=%d FAIL folders=%d unresolved=%d outcomes=%s" % (
            name, n, r, len(lab), sum(1 for v in lab.values() if v != "PASS"), len(un),
            dict(collections.Counter(k[2] for k in t.elements()))))
        if n != r or un:
            ok = False
            print("%s: COUNT MISMATCH or unresolved lines: %s" % (name, un[:20]))
        for sec in sorted(lab):
            print("  %-34s %s ran=%d lines=%d" % (sec, lab[sec], ran[sec], sum(v for k, v in t.items() if k[0] == sec)))
    only_a = a - b
    only_b = b - a
    print("only in serial: %d; only in parallel: %d" % (sum(only_a.values()), sum(only_b.values())))
    for k in sorted(only_a.elements()):
        print("  serial only:   %s %s %s" % k)
    for k in sorted(only_b.elements()):
        print("  parallel only: %s %s %s" % k)
    same = ok and not only_a and not only_b and a_lab == b_lab
    print("SAME=%s" % ("YES" if same else "NO"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
