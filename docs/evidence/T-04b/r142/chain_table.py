#!/usr/bin/env python3
"""T-04b R142: the host chain's reports, each child of lab_test before and after R142 (a record, not a test).

    python3 -I docs/evidence/T-04b/r142/chain_table.py OLD NEW

Builds tests/host/fd_chain_host.c twice, fresh, with the fragments of lab_test.c at OLD and at NEW (git show), the
way tests/host/test_t04b_r142.py builds it, and prints for each run the verdict lj_i1_fds gives each child's
descriptor report, and the stand-in runner's RUNNER lines for the "l1" sequence (L1's opens and log_client, then
D1's simd, then the I1 runner chain). Writes nothing in the repository; its build folder is a temporary one, removed.
"""

import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import test_t04b_r142 as t  # noqa: E402


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    t.setUpModule()
    try:
        for commit in argv[1:]:
            text = t.r141.git_show(commit, "target/tests/lab_test.c")
            built = t.build(text)
            for what in ("l1simd", "d1simd", "kt"):
                print("%s %-8s %s" % (commit, what, t.run(built, what)[what]))
            for sweep in (False, True):
                got = t.run(built, "l1", sweep=sweep)
                for child in ("log_client", "d1_simd", "i1_controller"):
                    print("%s l1 sweep=%d %-14s %s" % (commit, sweep, child, got[child]))
                for line in got["runner"].splitlines():
                    if line.startswith("RUNNER"):
                        print("%s l1 sweep=%d runner         %s" % (commit, sweep, line))
    finally:
        t.tearDownModule()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
