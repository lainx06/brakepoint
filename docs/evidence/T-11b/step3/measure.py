#!/usr/bin/env python3
"""T-11b step 3 (plan.md section 5, T-12's list item 5: "the step's test measures it"; CLAUDE.md lesson T-15: a test
prints nothing, a measured value goes to a function the record's script calls): the widest allowance file's size and
its SCENARIO line's length, from tests/host/test_t11b_allow.py's longest_line() (T-17's d-max with every allowance key
at its widest), C's line (tests/host/t11b_host.c head) and the model's. Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step3/measure.py

Prints the file's bytes, both lines' lengths, whether they are equal, the keys part's length (the line without its
"SCENARIO sha256=<64> file=a4-long.scn " head and " mode=live" tail), and SIM_SCENARIO_ALLOW_LINE_MAX as the header
defines it. Exit 0 when C's line equals the model's, else 1."""

import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import test_t11b_allow as A  # noqa: E402


def main():
    A.setUpModule()
    try:
        text, got, want = A.longest_line()
    finally:
        A.tearDownModule()
    head = "SCENARIO sha256=%s file=a4-long.scn " % ("0" * 64)
    with open(os.path.join(REPO, "target", "include", "sim_scenario.h"), encoding="utf-8") as f:
        limit = re.search(r"^#define SIM_SCENARIO_ALLOW_LINE_MAX (\d+)u", f.read(), re.M)
    print("widest allowance file: %d bytes (a contract-5 file's limit 16384)" % len(text))
    print("SCENARIO line: C %d characters, model %d, equal %s" % (len(got), len(want), "yes" if got == want else "NO"))
    print("its keys part: %d characters (the line without its %d-character head and its 10-character tail)" % (
        len(want) - len(head) - len(" mode=live"), len(head)))
    print("SIM_SCENARIO_ALLOW_LINE_MAX: %s" % (limit.group(1) if limit else "not found"))
    return 0 if got == want else 1


if __name__ == "__main__":
    sys.exit(main())
