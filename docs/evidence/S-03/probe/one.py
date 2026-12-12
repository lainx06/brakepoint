#!/usr/bin/env python3
"""one.py: throwaway (S-03 probe, R412 item 2): run one test module as tests/host/run.py discovers it.

Usage (repository root): python3 -I build/s03/probe/one.py START MODULE_FILE_NAME
Discovers with START as the start and top-level folder and the module's file name as the pattern, runs it with
verbosity 2, and prints one last line: `one: ran=<n> failures=<n> errors=<n> skipped=<n> ok=<0|1>`.
Exit: 0 = at least one test ran and all passed; 1 otherwise.
"""
import sys
import unittest


def main(argv):
    start, name = argv[1], argv[2]
    try:
        suite = unittest.defaultTestLoader.discover(start, pattern=name, top_level_dir=start)
    except ImportError as e:
        print("one: FAIL, cannot load %s from %s: %s" % (name, start, e))
        return 1
    if suite.countTestCases() == 0:
        print("one: FAIL, no tests found in %s %s" % (start, name))
        return 1
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    ok = result.testsRun > 0 and result.wasSuccessful()
    print("one: ran=%d failures=%d errors=%d skipped=%d ok=%d" % (
        result.testsRun, len(result.failures), len(result.errors), len(result.skipped), 1 if ok else 0))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
