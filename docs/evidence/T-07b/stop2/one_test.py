#!/usr/bin/env python3
"""throwaway, not product code (T-07b stop 2, finding F-S2-1 in stop-2.md): runs one host test by its unittest name N
times, loaded as tests/host/run.py loads the suite (tests/host as the top-level folder), and prints one line per run
and the count of failed runs last. It changes nothing in the repository: the test it names builds its own scratch
repository in a temporary folder. Stdlib only; no QEMU, no network, no AI.
Usage (repository root): python3 -I -B docs/evidence/T-07b/stop2/one_test.py <module.Class.test> <N>
"""

import sys
import unittest

sys.path.insert(0, "tests/host")


def main(argv):
    name, n = argv[0], int(argv[1])
    bad = 0
    for i in range(n):
        suite = unittest.defaultTestLoader.loadTestsFromName(name)
        r = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
        print("one_test run %d: tests=%d failures=%d errors=%d" % (i + 1, r.testsRun, len(r.failures), len(r.errors)))
        for _, text in r.failures + r.errors:
            print(text)
        bad += 0 if r.wasSuccessful() else 1
    print("one_test: %d of %d runs failed (%s)" % (bad, n, name))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
