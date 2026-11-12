#!/usr/bin/env python3
"""T-02 R41: does every a6 check have a test that fails without it? (sandbox, host only)

For each problem-producing statement in host/a6_check.py and host/evidence.py (a statement that appends a problem,
marks a section corrupt, or adds a list of problems: `p.append(...)`, `problems.append(...)`,
`log.problems.append(...)`, `log.mark(...)`, `p += ...`, `probs += ...`, `problems += ...`, `q += ...`), a copy of
the repository (git clone of HEAD, plus this checkout's versions of the two files and of tests/host) gets that one
statement replaced by `pass`, and the tests of those two files run against it: the a6 tests (test_a6_check.py,
test_a6_sim.py) and the other tests of evidence.py's parser and run checks (test_markers.py, test_check_run.py,
test_features_table.py). A drop that leaves every test passing is a SURVIVOR: no test asserts that check's own
problem (either the check is untested, or the test that targets it also passes on another check's message).

A check can also hand back its problem without such a statement; those are dropped too, each emptied in place:
`return [<message> ...]` becomes `return []`, a problem list built with its messages (`p = [<message> for ...]`)
becomes `p = []`, and in a function that returns either a message or "", the message's `return` becomes `return ""`.
A <message> is a string constant, a `"..." % ...` format or an f-string.

Usage: a6_drop_sweep.py [--only FILE:LINE ...]
Prints one line per statement (KILLED by <tests> / SURVIVED) and a summary; exit 0 only if every drop was killed.
"""

import argparse
import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
FILES = ("host/a6_check.py", "host/evidence.py")
TESTS = ("test_a6_check", "test_a6_sim", "test_markers", "test_check_run", "test_features_table")
TARGETS = {"p", "problems", "probs", "q"}


def is_problem_stmt(node):
    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute):
        f = node.value.func
        if f.attr == "append" and isinstance(f.value, ast.Name) and f.value.id in TARGETS:
            return True
        if f.attr == "append" and isinstance(f.value, ast.Attribute) and f.value.attr == "problems":
            return True
        if f.attr == "mark" and isinstance(f.value, ast.Name) and f.value.id == "log":
            return True
    if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name) and node.target.id in TARGETS:
        return True
    return False


def is_message(node):
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str) and node.value != ""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
        return isinstance(node.left, ast.Constant) and isinstance(node.left.value, str)
    return isinstance(node, ast.JoinedStr)


def is_message_list(node):
    if isinstance(node, ast.List):
        return bool(node.elts) and all(is_message(e) for e in node.elts)
    return isinstance(node, ast.ListComp) and is_message(node.elt)


def emptied(node, fn_returns_empty):
    """The replacement for a statement that hands back its problem by value, or None."""
    if isinstance(node, ast.Return) and node.value is not None:
        if is_message_list(node.value):
            return "return []"
        if is_message(node.value) and fn_returns_empty:
            return 'return ""'
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
            and node.targets[0].id in TARGETS and is_message_list(node.value):
        return "%s = []" % node.targets[0].id
    return None


def statements(path):
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt) and is_problem_stmt(node):
            found[node.lineno] = (node.lineno, node.end_lineno, node.col_offset, "pass")
    for fn in (n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))):
        rets = [n for n in ast.walk(fn) if isinstance(n, ast.Return)]
        returns_empty = any(isinstance(r.value, ast.Constant) and r.value.value == "" for r in rets)
        for node in ast.walk(fn):
            new = emptied(node, returns_empty) if isinstance(node, ast.stmt) else None
            if new and node.lineno not in found:
                found[node.lineno] = (node.lineno, node.end_lineno, node.col_offset, new)
    return src, sorted(found.values())


def dropped(src, start, end, col, new):
    lines = src.split("\n")
    first = lines[start - 1]
    lines[start - 1:end] = [first[:col] + new + "  # R41 sweep: dropped"]
    return "\n".join(lines)


def run_tests(clone):
    r = subprocess.run([sys.executable, "-m", "unittest"] + list(TESTS), cwd=os.path.join(clone, "tests", "host"),
                       capture_output=True, text=True, timeout=900)
    failed = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\w+) \((\w+)\.(\w+)\.\w+\)", r.stdout + r.stderr, re.M)))
    return r.returncode, ["%s.%s.%s" % (mod, cls, name) for name, mod, cls in failed]


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", action="append", default=[])
    a = ap.parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        clone = os.path.join(tmp, "repo")
        subprocess.run(["git", "clone", "-q", REPO, clone], check=True, capture_output=True)
        for f in FILES:
            shutil.copy(os.path.join(REPO, f), os.path.join(clone, f))
        shutil.rmtree(os.path.join(clone, "tests", "host"))
        shutil.copytree(os.path.join(REPO, "tests", "host"), os.path.join(clone, "tests", "host"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        rc, failed = run_tests(clone)
        print("baseline: rc=%d failing=%s" % (rc, failed or "none"))
        if rc != 0:
            print("a6 drop sweep: the a6 tests do not pass on the unmutated files; nothing to judge")
            return 2
        killed = survived = 0
        for f in FILES:
            src, stmts = statements(os.path.join(REPO, f))
            for start, end, col, new in stmts:
                where = "%s:%d" % (f, start)
                if a.only and where not in a.only:
                    continue
                text = " ".join(l.strip() for l in src.split("\n")[start - 1:end])[:110]
                text += "" if new == "pass" else "   -> %s" % new
                with open(os.path.join(clone, f), "w", encoding="utf-8") as fh:
                    fh.write(dropped(src, start, end, col, new))
                rc, failed = run_tests(clone)
                with open(os.path.join(clone, f), "w", encoding="utf-8") as fh:
                    fh.write(src)
                if rc != 0:
                    killed += 1
                    print("KILLED    %s  %s\n          by %s" % (where, text, ", ".join(failed) or "(rc=%d)" % rc))
                else:
                    survived += 1
                    print("SURVIVED  %s  %s" % (where, text))
        print("a6 drop sweep: %d statements, %d killed, %d survived" % (killed + survived, killed, survived))
        return 0 if survived == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
