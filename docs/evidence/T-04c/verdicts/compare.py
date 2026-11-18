#!/usr/bin/env python3
"""T-04c milestone 2 (plan.md 2.1): checker-v6's cells on the eight report runs against each run's earlier committed
record: the checker-v6 baseline (tests/baseline/verdicts.json, the T-03c run), T-05's checker-v1 matrix.json, and
T-04b's checker-v4/v5 matrix.json files. A cell is (row, rule) -> (applies, verdict). A rule an earlier record does
not hold (K5 before checker-v2) is listed, not compared. Exit 0 only if every compared cell is equal.
    python3 -I -B docs/evidence/T-04c/verdicts/compare.py"""
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
V = "docs/evidence/T-04c/verdicts"
PAIRS = [("lab-20261116T222413Z", "tests/baseline/verdicts.json")] + \
    [("lab-20261114T043339Z", "docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json")] + \
    [(r, "docs/evidence/T-04b/verdicts/%s/matrix.json" % r) for r in (
        "matrix-reference-20261117T223046Z", "matrix-logblock-20261117T223608Z", "matrix-ai-patch-1-20261117T224649Z",
        "matrix-ai-patch-2-20261117T225154Z", "matrix-contract-only-1-20261118T044640Z",
        "matrix-ai-patch-3-20261118T032550Z")]


def cells(path):
    d = json.load(open(os.path.join(REPO, path), encoding="utf-8"))
    out = {}
    for r in d["rows"]:
        if "rules" in r:
            for k, v in r["rules"].items():
                out[(r["row"], k)] = (v["applies"], v["verdict"])
        else:
            out[(r["row"], r["rule"])] = (r["applies"], r["verdict"])
    return out


bad = 0
for run, old in PAIRS:
    new = cells("%s/%s/matrix.json" % (V, run))
    was = cells(old)
    common = sorted(set(new) & set(was))
    diff = [c for c in common if new[c] != was[c]]
    only_new = sorted(set(new) - set(was))
    only_old = sorted(set(was) - set(new))
    print("%s: %d of %d cells equal to %s%s%s" % (
        run, len(common) - len(diff), len(common), old,
        "; not in the earlier record (not compared): %s" % " ".join("%s/%s" % c for c in only_new) if only_new else "",
        "; DIFFERENT: %s" % " ".join("%s/%s %s->%s" % (c[0], c[1], was[c], new[c]) for c in diff) if diff else ""))
    bad += len(diff) + len(only_old)
print("checker-v6 cells against the earlier records: %s" % ("every compared cell equal" if not bad else "%d difference(s)" % bad))
sys.exit(1 if bad else 0)
