#!/usr/bin/env python3
"""T-16 A2 (R357 item 5; plan.md section 6.1): the 2000 seeded 2D cases (seeds 0-1999) through C and the model, run
as evidence at the green step and at the close (the suite runs the first 500, test_sim_core2d.SeededCases).

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/a2_full.py

Uses tests/host/test_sim_core2d.py's own pieces, imported read-only: the driver build (gcc -std=c11 -O2 -Wall -Wextra
-Werror against target/include), the case generator (a2_case: random_2d_case with kind = seed % 10), the comparison
(every tick's 1D and 2D record, the 33 true and reported ranges, the contacts with their ids, the goal tick, the latch
and every entry's result) and the coverage counts from the model's runs. PASS when no case differs and every
situation is reached in at least 20 cases (the plan's floor for 2000). Prints the sha256 of the files it reads.
Writes only under build/t16/a2full (a fixed path, emptied first). Last line: A2=PASS|FAIL cases=<n> differing=<0|1>
min_coverage=<n>; exit 0 PASS, 1 FAIL."""

import hashlib
import os
import shutil
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import test_sim_core2d as t  # noqa: E402

OUT = os.path.join(REPO, "build", "t16", "a2full")
FILES = ("target/include/sim_core.h", "target/include/sim_scenario.h", "tests/host/sim_core2d_host.c",
         "tests/host/test_sim_core2d.py", "tests/host/sim_model.py", "tests/host/test_sim_model_2d.py")
FLOOR = 20


def main():
    for f in FILES:
        with open(os.path.join(REPO, f), "rb") as fh:
            print("sha256 %s  %s" % (hashlib.sha256(fh.read()).hexdigest(), f))
    if os.path.lexists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    t.TMP = type("Scratch", (), {"name": OUT})()
    exe, err = t.build(t.INCLUDE, "sim_core2d_host")
    if exe is None:
        print("a2_full: the driver did not build: %s" % err)
        print("A2=FAIL cases=0 differing=1 min_coverage=0")
        return 1
    print("a2_full: driver built: gcc %s -I target/include -o build/t16/a2full/sim_core2d_host "
          "tests/host/sim_core2d_host.c" % " ".join(t.FLAGS))
    bad, cov, n = t.a2_check(exe, range(2000))
    if bad:
        print("a2_full: %s" % bad)
        print("A2=FAIL cases=%d differing=1 min_coverage=0" % n)
        return 1
    for k, v in cov.items():
        print("coverage %-20s %4d%s" % (k, v, "" if v >= FLOOR else "  (under %d)" % FLOOR))
    low = min(cov.values())
    ok = low >= FLOOR
    print("A2=%s cases=%d differing=0 min_coverage=%d" % ("PASS" if ok else "FAIL", n, low))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
