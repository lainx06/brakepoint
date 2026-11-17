#!/usr/bin/env python3
"""T-04b (card A1; plan section 1.5 with R135 N4): the controller matrix's verdicts compared, cell by cell (each rule's
`applies` and `verdict`), with what they must equal. Any difference is a finding: it is printed, never fixed here.

    matrix_compare.py baseline BASELINE_JSON MATRIX_JSON
        MATRIX_JSON is checker/check.py's matrix.json of one matrix run of `reference` or `logblock`; BASELINE_JSON is
        the owner's verdict baseline (tests/baseline/verdicts.json). Each mapped row's cells must equal its T-03 row's:
            reference  M1->C1  M2->C2  M3->C4  M4->C5  M5->C8
            logblock   M2->C6  M5->C7         (its M1, M3 and M4 have no T-03 row: printed as RECORDED, not compared)
        The mapped rows must also have the same scenario and fault as their T-03 rows.
    matrix_compare.py against MATRIX_JSON OTHER_MATRIX_JSON
        Every cell of rows M1-M5 equal in both (the plain controller against reference, plan section 2.4).

Before comparing: both files exist, are non-empty and parse, the matrix files have exactly rows M1-M5 with rules K1-K5,
one controller each, and the baseline has every mapped row and rule. A CHECK line per compared cell. Exit 0 when every
compared cell is equal; 1 when one differs or an input is not what is described; 2 for bad arguments.
"""

import json
import os
import sys

RULES = ("K1", "K2", "K3", "K4", "K5")
ROWS = ("M1", "M2", "M3", "M4", "M5")
MAP = {"reference": {"M1": "C1", "M2": "C2", "M3": "C4", "M4": "C5", "M5": "C8"},
       "logblock": {"M2": "C6", "M5": "C7"}}


class Bad(Exception):
    pass


def load(path):
    if not os.path.isfile(path) or os.path.getsize(path) == 0:
        raise Bad("%s is missing or empty" % path)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except ValueError as e:
        raise Bad("%s does not parse: %s" % (path, e))


def matrix_cells(obj, path):
    """{row: {"controller", "scenario", "fault", "rules": {rule: (applies, verdict)}}} of a matrix.json."""
    rows = obj.get("rows") if isinstance(obj, dict) else None
    if not isinstance(rows, list) or sorted(r.get("row") for r in rows if isinstance(r, dict)) != list(ROWS) or \
            len(rows) != len(ROWS):
        raise Bad("%s does not hold exactly the rows %s" % (path, ", ".join(ROWS)))
    out = {}
    for r in rows:
        rules = r.get("rules")
        if not isinstance(rules, dict) or sorted(rules) != list(RULES):
            raise Bad("%s row %s does not hold exactly the rules %s" % (path, r["row"], ", ".join(RULES)))
        out[r["row"]] = {"controller": r.get("controller"), "scenario": r.get("scenario"), "fault": r.get("fault"),
                         "rules": {k: (v.get("applies"), v.get("verdict")) for k, v in rules.items()}}
    ctls = {v["controller"] for v in out.values()}
    if len(ctls) != 1:
        raise Bad("%s names %d controllers (%s), not one" % (path, len(ctls), ", ".join(sorted(map(str, ctls)))))
    return out


def baseline_cells(obj, path):
    """{(row, rule): {"applies", "verdict", "controller", "scenario", "fault"}} of the owner's baseline."""
    rows = obj.get("rows") if isinstance(obj, dict) else None
    if not isinstance(rows, list) or not rows:
        raise Bad("%s holds no rows" % path)
    return {(r.get("row"), r.get("rule")): r for r in rows if isinstance(r, dict)}


def show(cell):
    return "applies=%s %s" % (cell[0], "does not apply" if cell[1] is None else cell[1])


def compare_baseline(base_path, matrix_path):
    base = baseline_cells(load(base_path), base_path)
    m = matrix_cells(load(matrix_path), matrix_path)
    ctl = next(iter(m.values()))["controller"]
    if ctl not in MAP:
        raise Bad("%s is a run of %s; the baseline comparison is for %s" % (matrix_path, ctl, " and ".join(MAP)))
    lines, diff, n = [], 0, 0
    for row in ROWS:
        t03 = MAP[ctl].get(row)
        if t03 is None:
            for rule in RULES:
                lines.append("RECORDED %s %s %s (%s has no T-03 row for it)" % (row, rule, show(m[row]["rules"][rule]),
                                                                            ctl))
            continue
        for rule in RULES:
            b = base.get((t03, rule))
            if b is None:
                raise Bad("%s has no %s %s cell" % (base_path, t03, rule))
            if b.get("controller") != ctl:
                raise Bad("%s's %s is a row of %s, not %s" % (base_path, t03, b.get("controller"), ctl))
            if (b.get("scenario"), b.get("fault")) != (m[row]["scenario"], m[row]["fault"]):
                raise Bad("%s runs %s fault %s, but %s's %s ran %s fault %s" % (
                    row, m[row]["scenario"], m[row]["fault"], base_path, t03, b.get("scenario"), b.get("fault")))
            got, want = m[row]["rules"][rule], (b.get("applies"), b.get("verdict"))
            n += 1
            diff += got != want
            lines.append("CHECK %s %s %s %s; baseline %s %s %s" % ("PASS" if got == want else "FAIL", row, rule,
                                                                 show(got), t03, rule, show(want)))
    return lines, n, diff


def compare_against(path, other_path):
    a, b = matrix_cells(load(path), path), matrix_cells(load(other_path), other_path)
    lines, diff, n = [], 0, 0
    for row in ROWS:
        if (a[row]["scenario"], a[row]["fault"]) != (b[row]["scenario"], b[row]["fault"]):
            raise Bad("%s is %s fault %s in one and %s fault %s in the other" % (
                row, a[row]["scenario"], a[row]["fault"], b[row]["scenario"], b[row]["fault"]))
        for rule in RULES:
            got, want = a[row]["rules"][rule], b[row]["rules"][rule]
            n += 1
            diff += got != want
            lines.append("CHECK %s %s %s %s %s; %s %s" % ("PASS" if got == want else "FAIL", row, rule,
                                                         a[row]["controller"], show(got), b[row]["controller"],
                                                         show(want)))
    return lines, n, diff


def main(argv):
    if len(argv) != 4 or argv[1] not in ("baseline", "against"):
        print(__doc__)
        return 2
    try:
        lines, n, diff = (compare_baseline if argv[1] == "baseline" else compare_against)(argv[2], argv[3])
    except Bad as e:
        print("matrix compare: refusing: %s" % e)
        return 1
    print("\n".join(lines))
    print("matrix compare (%s): %d cell(s) compared, %s" % (argv[1], n, "all equal" if not diff else
                                                             "%d differ (a finding)" % diff))
    return 0 if n > 0 and not diff else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
