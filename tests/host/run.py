#!/usr/bin/env python3
"""Host test runner (ruling R19): run every tests/host/test_*.py; fail on any failure, error, or an empty test set.

Usage: python3 -I tests/host/run.py [START_DIR]   (default: tests/host)
Exit: 0 = at least one test ran and all passed; 1 = no tests, or any failure or error.
"""

import sys
import unittest


def main(argv):
    start = argv[1] if len(argv) > 1 else "tests/host"
    try:
        suite = unittest.defaultTestLoader.discover(start, pattern="test_*.py", top_level_dir=start)
    except ImportError as e:
        print("host-test: FAIL, cannot load tests from %s: %s" % (start, e))
        return 1
    if suite.countTestCases() == 0:
        print("host-test: FAIL, no tests found in %s (an empty test set never passes)" % start)
        return 1
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if result.testsRun == 0:
        print("host-test: FAIL, no tests ran")
        return 1
    if not result.wasSuccessful():
        print("host-test: FAIL (%d failures, %d errors)" % (len(result.failures), len(result.errors)))
        return 1
    print("host-test: PASS (%d tests, %d skipped)" % (result.testsRun, len(result.skipped)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
