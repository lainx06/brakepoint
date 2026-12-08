"""step2_cover.py: throwaway (T-12 step 2, NEXT 108 item 2): which Refused(...) calls of checker8/evidence_in.py, and
which problem lines of host/a6_forms8.py and host/evidence8.py, the A3 tests (tests/host/test_t12_readers.py) reach.
Run by docs/evidence/T-12/step2_record.sh from the repository root (python3 -I -B -W ignore::ResourceWarning
docs/evidence/T-12/step2_cover.py). It runs the test file's tests once, with the reader's Refused class recording the
line of each call that raises it and sys.monitoring's LINE events on the two host files, then prints: the Refused
calls reached and not reached, each one not reached marked by whether its text is checker/evidence_in.py's own (a
check checker-v7 has) or NEW (a check no test shows failing); and, in the two host files, each line that appends or
returns a problem text (`.append(`, `p += [`, `return ["`) that no test reached. Writes nothing in the tree."""

import ast
import inspect
import os
import sys
import unittest

REPO = os.getcwd()
TARGET = os.path.join("checker8", "evidence_in.py")
HOST_FILES = (os.path.join("host", "a6_forms8.py"), os.path.join("host", "evidence8.py"))
PROBLEM = ("append(", "p += [", "return [\"")


def refusals(path):
    """{line: text} of every Refused(...) call in path; text is the first argument's leading string."""
    out = {}
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "Refused":
            a = node.args[0] if node.args else None
            while isinstance(a, ast.BinOp):
                a = a.left
            out[node.lineno] = a.value if isinstance(a, ast.Constant) else "<not a plain string>"
    return out


def main():
    sys.path.insert(0, os.path.join(REPO, "tests", "host"))
    import test_t12_readers as tests
    hit = set()
    setup = tests.setUpModule

    def recording_setup():
        setup()
        cls = tests.M["v8"].Refused
        init = cls.__init__

        def record(self, *args, **kwargs):
            caller = inspect.stack()[1]
            if caller.filename.endswith(TARGET):
                hit.add(caller.lineno)
            init(self, *args, **kwargs)
        cls.__init__ = record

    tests.setUpModule = recording_setup
    traced = {os.path.realpath(os.path.join(REPO, f)): f for f in HOST_FILES}
    lines = {f: set() for f in HOST_FILES}

    mon = sys.monitoring
    tool = mon.COVERAGE_ID

    def on_line(code, line):   # sys.monitoring (Python 3.12): a line outside the two files is switched off for good
        f = traced.get(os.path.realpath(code.co_filename))
        if f is None:
            return mon.DISABLE
        lines[f].add(line)
        return None

    mon.use_tool_id(tool, "t12-step2-cover")
    mon.register_callback(tool, mon.events.LINE, on_line)
    with open(os.devnull, "w", encoding="utf-8") as sink:
        mon.set_events(tool, mon.events.LINE)
        try:
            result = unittest.TextTestRunner(stream=sink, verbosity=0).run(
                unittest.defaultTestLoader.loadTestsFromModule(tests))
        finally:
            mon.set_events(tool, 0)
            mon.free_tool_id(tool)
    print("tests run: %d; failures: %d; errors: %d" % (result.testsRun, len(result.failures), len(result.errors)))
    calls, old = refusals(TARGET), set(refusals(os.path.join("checker", "evidence_in.py")).values())
    reached = sorted(n for n in calls if n in hit)
    missed = sorted(n for n in calls if n not in hit)
    print("Refused calls in %s: %d; reached by the tests: %d; not reached: %d" % (
        TARGET, len(calls), len(reached), len(missed)))
    new_missed = [n for n in missed if calls[n] not in old]
    print("not reached and new in checker8 (no test shows them failing): %d" % len(new_missed))
    for n in missed:
        print("  not reached %s:%d (%s) %s" % (TARGET, n, "checker-v7's text" if calls[n] in old else "NEW",
                                              calls[n][:90]))
    for f in HOST_FILES:
        with open(os.path.join(REPO, f), encoding="utf-8") as h:
            src = h.read().split("\n")
        marked = [i for i, l in enumerate(src, 1) if any(x in l for x in PROBLEM)]
        missed = [i for i in marked if i not in lines[f]]
        print("%s: problem lines %d; reached by the tests: %d; not reached: %d" % (
            f, len(marked), len(marked) - len(missed), len(missed)))
        for i in missed:
            print("  not reached %s:%d %s" % (f, i, src[i - 1].strip()[:100]))


if __name__ == "__main__":
    main()
