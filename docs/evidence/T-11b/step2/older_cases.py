#!/usr/bin/env python3
"""T-11b stop 2: the four older test cases that pin the allowance keys as unknown keys (stop-2.md item 1), each file
given to the three readers of tests/host/test_t11b_grammar.py (simd's parser, the runner's reader, the model), with
the line its base file holds lidar_latency_ticks on. Throwaway evidence code, stdlib only; it builds the two C readers
through test_t11b_grammar's own setUpModule (a temporary folder, removed after) and prints, per case and reader, the
answer as the test reduces it, then the old test's expectation.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step2/older_cases.py

Run with step2/wip.patch applied (it imports tests/host/test_t11b_grammar.py, which the patch adds); the readers then
answer by the work's rules. Exit 0 when it ran."""

import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))

import sim_model as M                 # noqa: E402
import test_t07_grammar as T07        # noqa: E402
import test_t11b_grammar as G         # noqa: E402
import test_t17_grammar as T17        # noqa: E402

CASES = (
    ("test_t07_grammar.py", "unknown-seed", T07.V5 + "seed=1\n", "unknown key 'seed'"),
    ("test_t07_grammar.py", "unknown-log-delay-min", T07.V5 + "log_delay_min=0\n", "unknown key 'log_delay_min'"),
    ("test_t07_grammar.py", "unknown-lidar-age-max", T07.V5 + "lidar_age_max=5\n", "unknown key 'lidar_age_max'"),
    ("test_t17_grammar.py", "2d-seed-unknown", T17.D2 + "seed=1\n", "(11, 'unknown_key')"),
)


def main():
    G.setUpModule()
    try:
        for module, name, text, old in CASES:
            lat = [i + 1 for i, line in enumerate(text.split("\n")) if line.startswith("lidar_latency_ticks=")]
            print("%s %s: lidar_latency_ticks at line %s; the old test expects %s" % (module, name, lat, old))
            for who in ("simd", "runner"):
                print("  %-6s %s" % (who, G.run(who, text.encode()).strip()))
            print("  %-6s %s" % ("model", M.scenario_check(text)))
    finally:
        G.tearDownModule()
    return 0


if __name__ == "__main__":
    sys.exit(main())
