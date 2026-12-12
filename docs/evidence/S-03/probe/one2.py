#!/usr/bin/env python3
"""one.py: throwaway (S-03 probe, R412 item 2): run one test module's tests after loading the whole
folder as tests/host/run.py does (run 1's form loaded only the module: two P-01b modules need a sibling's import).

Usage (repository root): python3 -I build/s03/probe/one.py START MODULE_FILE_NAME
Discovers with START as the start and top-level folder and run.py's pattern, keeps the tests of MODULE_FILE_NAME in
the loader's order, runs them with verbosity 2, and prints one last line: `one: ran=<n> failures=<n> errors=<n> skipped=<n> ok=<0|1>`.
Exit: 0 = at least one test ran and all passed; 1 otherwise.
"""
import sys
import unittest


def flat(suite):
    for t in suite:
        if isinstance(t, unittest.TestSuite):
            yield from flat(t)
        else:
            yield t


def owner(t):
    """The test module a discovered test belongs to; for a module that failed to load, the name the loader gave."""
    if type(t).__name__ == "_FailedTest" and type(t).__module__ == "unittest.loader":
        return t.id().rsplit(".", 1)[1]
    return type(t).__module__


def main(argv):
    start, name = argv[1], argv[2]
    try:
        whole = unittest.defaultTestLoader.discover(start, pattern="test_*.py", top_level_dir=start)
    except ImportError as e:
        print("one: FAIL, cannot load %s from %s: %s" % (name, start, e))
        return 1
    mod = name[:-3]
    suite = unittest.TestSuite(t for t in flat(whole) if owner(t) == mod)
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
