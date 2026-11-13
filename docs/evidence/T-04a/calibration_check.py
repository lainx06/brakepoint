#!/usr/bin/env python3
"""T-04a acceptance A1: the calibration result against the card's scope 4 table, written out here from the card's
text (docs/tasks/T-04a.md), not from the result:
  C1, C2, C4, C5, C8 (reference): PASS on every rule that applies;
  C3 (buggy-fast): FAIL on K1 and K2;
  C6 (logblock, no slow log): PASS on every rule that applies;
  C7 (logblock, slow log): FAIL on K1 and K2.
Also: the row is the controller and scenario the card names, every verdict comes with its sentence, and at least
one rule applies in every row. Reads docs/evidence/T-04a/calibration/*.json only.

Usage: calibration_check.py     Prints one CHECK line per condition; exit 0 only if all are PASS.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CAL = os.path.join(HERE, "calibration")
ALL_PASS, K1_K2_FAIL = "PASS on every rule that applies", "FAIL on K1 and K2"
CARD = {"C1": ("reference", "f0.scn", "none", ALL_PASS), "C2": ("reference", "f1.scn", "none", ALL_PASS),
        "C3": ("buggy-fast", "f1.scn", "none", K1_K2_FAIL), "C4": ("reference", "f2.scn", "F2@250", ALL_PASS),
        "C5": ("reference", "f3.scn", "F3@250", ALL_PASS), "C6": ("logblock", "f1.scn", "none", ALL_PASS),
        "C7": ("logblock", "f5.scn", "none", K1_K2_FAIL), "C8": ("reference", "f5.scn", "none", ALL_PASS)}


def main():
    bad = 0

    def check(ok, text):
        nonlocal bad
        bad += not ok
        print("CHECK %s %s" % ("PASS" if ok else "FAIL", text))

    with open(os.path.join(CAL, "matrix.json"), encoding="utf-8") as f:
        matrix = json.load(f)
    rows = {r["row"]: r for r in matrix["rows"]}
    check(sorted(rows) == sorted(CARD), "the matrix has exactly the rows %s (has %s)" % (" ".join(sorted(CARD)),
                                                                                       " ".join(sorted(rows))))
    check(matrix["evidence"]["run_gate"] == [], "the run gate passed (no reason listed)")
    for label, (controller, scenario, fault, want) in sorted(CARD.items()):
        row = rows.get(label)
        if row is None:
            check(False, "%s: no such row" % label)
            continue
        got = {k: v["verdict"] for k, v in sorted(row["rules"].items())}
        applied = {k: v for k, v in got.items() if v is not None}
        check((row["controller"], row["scenario"], row["fault"]) == (controller, scenario, fault),
              "%s is %s on %s, fault %s (found %s on %s, fault %s)" % (label, controller, scenario, fault,
                                                                      row["controller"], row["scenario"], row["fault"]))
        if want == ALL_PASS:
            ok = bool(applied) and all(v == "PASS" for v in applied.values())
        else:
            ok = got.get("K1") == "FAIL" and got.get("K2") == "FAIL"
        check(ok, "%s: %s (found %s)" % (label, want, " ".join(
            "%s=%s" % (k, v if v is not None else "does-not-apply") for k, v in got.items())))
        with open(os.path.join(CAL, label + ".json"), encoding="utf-8") as f:
            report = json.load(f)
        said = [r for r in report["rules"] if r["sentence"].strip() and
                r["sentence"].startswith(("PASS: ", "FAIL: ", "FAIL (no progress): ", "INCONCLUSIVE: ", "Does not apply: "))]
        check(len(said) == 4 and [r["rule"] for r in report["rules"]] == ["K1", "K2", "K3", "K4"],
              "%s: each of K1-K4 has its sentence (its reason)" % label)
        fails = [r for r in report["rules"] if r["verdict"] == "FAIL"]
        check(all(r["chain"] is not None and r["facts"] for r in fails),
              "%s: every FAIL (%d) carries its evidence chain and numbers" % (label, len(fails)))
    print("calibration check: %s" % ("PASS (the card's scope 4 table holds)" if not bad else
                                     "FAIL (%d condition(s) differ from the card's table)" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
