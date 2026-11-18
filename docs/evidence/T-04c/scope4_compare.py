#!/usr/bin/env python3
"""T-04c scope 4 (A6; lab-sim-prerun.md): the card's lab run judged by checker-v6, compared cell by cell with the
owner's checker-v6 baseline (tests/baseline/verdicts.json at dac28f4), and both runs' binaries compared with T-04b's
lab and sim runs (the last runs before this card's target/ changes).

    python3 -I -B docs/evidence/T-04c/scope4_compare.py

Prints one line per check; exit 0 only if every check holds. Expected: 55 of 55 cells equal; the same rows, scenarios
and faults; the checker files and thresholds the baseline's guarded hashes; and, against T-04b's runs, exactly the two
binaries built from this card's changed files (runner, boundary_probe) differ, every other staged file is the same."""

import json
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
LAB = "docs/evidence/T-04c/runs/lab-20261118T222336Z"
SIM = "docs/evidence/T-04c/runs/sim-20261118T223525Z"
VERDICTS = "docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json"
PAIRS = ((LAB, "docs/evidence/T-04b/runs/lab-20261117T221738Z"), (SIM, "docs/evidence/T-04b/runs/sim-20261117T222852Z"))
CHANGED = {"bin/runner", "bin/boundary_probe"}   # built from target/runner/runner.c and boundary_probe.c (lab_fd.h)
bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    bad += 0 if ok else 1


def staged(run):
    with open(os.path.join(REPO, run, "deploy-manifest.txt"), encoding="latin-1") as f:
        return {n: h for h, n in re.findall(r"(?m)^([0-9a-f]{64})  stage/(\S+)$", f.read())}


def main():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    base = json.loads(subprocess.run(["git", "-C", REPO, "--no-replace-objects", "show",
                                      "dac28f4:tests/baseline/verdicts.json"], capture_output=True, text=True, env=env,
                                     check=True).stdout)
    with open(os.path.join(REPO, VERDICTS), encoding="utf-8") as f:
        new = json.load(f)
    b = {(r["row"], r["rule"]): (r["applies"], r["verdict"]) for r in base["rows"]}
    n = {(r["row"], k): (v["applies"], v["verdict"]) for r in new["rows"] for k, v in r["rules"].items()}
    diff = [c for c in sorted(set(b) | set(n)) if b.get(c) != n.get(c)]
    check(len(b) == 55 and not diff, "%s: %d of %d cells equal to the checker-v6 baseline (dac28f4)%s" % (
        VERDICTS, len(b) - len([c for c in diff if c in b]), len(b), "; differ: %s" % diff if diff else ""))
    bid = {r["row"]: (r["controller"], r["scenario"], r["fault"]) for r in base["rows"]}
    nid = {r["row"]: (r["controller"], r["scenario"], r["fault"]) for r in new["rows"]}
    check(bid == nid, "the same rows, controllers, scenarios and faults as the baseline (%s)" % " ".join(sorted(nid)))
    g = base["guarded"]
    check(all(g.get(p) == h for p, h in new["checker_sha256"].items()) and
          new["thresholds_sha256"] == g.get("checker/thresholds.json"),
          "the checker files and thresholds of these verdicts are the baseline's guarded hashes (checker-v6)")
    for run, old in PAIRS:
        a, c = staged(old), staged(run)
        differ = sorted(k for k in set(a) | set(c) if a.get(k) != c.get(k))
        check(len(c) > 20 and set(differ) == CHANGED, "%s against %s: %d staged files, differ only %s" % (
            os.path.basename(run), os.path.basename(old), len(c), ", ".join(differ) or "none"))
    print("scope 4 compare: %s" % ("every CHECK passed" if not bad else "%d CHECK(s) failed" % bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
