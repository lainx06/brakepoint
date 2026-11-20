#!/usr/bin/env python3
"""THROWAWAY, NOT PRODUCT CODE. S-01's verdict driver (R212): checker-v7's own judge_run and report.matrix on a run
folder, with the run gate (a6) not run.

  s01-verdicts.py reproduce ARCHIVE RUN_DIR VERDICT_DIR   judge a committed run and compare with its committed
                                                          matrix.json (bytes) and each row's rules (Mx.json)
  s01-verdicts.py judge ARCHIVE RUN_DIR ...                judge scratch runs; prints every cell, labelled

ARCHIVE is an unchanged `git archive checker-v7` copy. The driver imports that copy's checker/check.py and replaces one
function, evidence_in.run_gate, with one that returns no problems; everything else is judge_run as shipped
(checker/check.py:61-110). The run gate's verdict is therefore unknown, so every cell printed by `judge` is labelled
"checker-v7 rules, run gate not run". R212: these verdicts are never cited as evidence of any verdict; they serve only
to compare runs with each other. Writes nothing.
"""

import hashlib
import json
import os
import sys

LABEL = "checker-v7 rules, run gate not run"
ROWS = ["M1", "M2", "M3", "M4", "M5"]
RULES = ["K1", "K2", "K3", "K4", "K5"]


def load(archive):
    root = os.path.realpath(archive)
    if not os.path.isfile(os.path.join(root, "checker", "check.py")):
        sys.exit("s01-verdicts: %s is not a checker archive" % archive)
    sys.path.insert(0, os.path.join(root, "checker"))
    import check  # noqa: E402  (the archive's own)
    if os.path.dirname(os.path.realpath(check.__file__)) != os.path.join(root, "checker"):
        sys.exit("s01-verdicts: imported a checker from outside the archive")
    check.evidence_in.run_gate = lambda run_dir: []   # the one change: the run gate is not run (R212)
    return check


def judged(check, run_dir):
    run = check.judge_run(run_dir, ROWS)
    run["gate_ran"] = False   # row reports would otherwise say "run gate: passed"
    return run


def cells(obj):
    out = {}
    for r in obj["rows"]:
        for k in RULES:
            v = r["rules"][k]
            out[(r["row"], k)] = "does not apply" if v["verdict"] is None else v["verdict"]
    return out


def cmd_reproduce(check, run_dir, verdict_dir):
    run = check.judge_run(run_dir, ROWS)   # gate_ran stays as judge_run sets it, so the row reports compare as made
    obj, _md = check.report.matrix(run)
    mine = check.report.dump(obj).encode("utf-8")
    with open(os.path.join(verdict_dir, "matrix.json"), "rb") as f:
        theirs = f.read()
    ok = mine == theirs
    print("reproduce run=%s matrix.json: %s (mine %d bytes sha256 %s; committed %d bytes sha256 %s)" % (
        run["run"], "BYTE-IDENTICAL" if ok else "DIFFERENT", len(mine), hashlib.sha256(mine).hexdigest(),
        len(theirs), hashlib.sha256(theirs).hexdigest()))
    c_mine, c_theirs = cells(obj), cells(json.loads(theirs))
    same = sum(1 for k in c_theirs if c_mine.get(k) == c_theirs[k])
    print("reproduce cells: %d of %d equal" % (same, len(c_theirs)))
    rows_ok = True
    for entry in run["rows"]:
        robj, _ = check.report.row_report(run, entry)
        with open(os.path.join(verdict_dir, "%s.json" % entry["row"]), encoding="utf-8") as f:
            committed = json.load(f)
        eq = robj["rules"] == committed["rules"]
        rows_ok &= eq
        print("reproduce %s.json rules: %s" % (entry["row"], "equal" if eq else "DIFFERENT"))
    good = ok and same == len(c_theirs) == len(ROWS) * len(RULES) and rows_ok and run["errors"] == 0
    print("reproduce: %s" % ("PASS" if good else "FAIL"))
    return 0 if good else 1


def cmd_judge(check, run_dirs):
    print("# %s" % LABEL)
    print("| run | row | %s |" % " | ".join(RULES))
    rc = 0
    for d in run_dirs:
        run = judged(check, d)
        obj, _md = check.report.matrix(run)
        c = cells(obj)
        for row in ROWS:
            print("| %s | %s | %s |" % (run["run"], row, " | ".join(c[(row, k)] for k in RULES)))
        for entry in run["rows"]:
            for r in entry["results"]:
                if r["verdict"] == "INCONCLUSIVE":
                    print("  %s %s %s INCONCLUSIVE: %s" % (run["run"], entry["row"], r["rule"], r["reason"]))
        if run["errors"]:
            print("  %s: the checker failed on %d rule(s) or row(s)" % (run["run"], run["errors"]))
            rc = 3
    print("(%s)" % LABEL)
    return rc


def main(argv):
    if len(argv) >= 4 and argv[0] == "reproduce" and len(argv) == 4:
        return cmd_reproduce(load(argv[1]), argv[2], argv[3])
    if len(argv) >= 3 and argv[0] == "judge":
        return cmd_judge(load(argv[1]), argv[2:])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
