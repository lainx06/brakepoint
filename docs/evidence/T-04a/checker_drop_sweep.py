#!/usr/bin/env python3
"""T-04a scope 7: does every verdict-producing statement of the checker have a test that fails without it?
(The T-02 R41 method, docs/evidence/T-02/a6_drop_sweep.py, applied to the checker. Sandbox, host only.)

A verdict-producing statement is one that produces a verdict, a reason or an INCONCLUSIVE:
  checker/evidence_in.py   every `raise Refused(...)` (a refusal becomes INCONCLUSIVE), and every reason list the run
                           gate returns (`return [...]`, emptied to `return []`: an empty list means "passed");
  checker/rules.py         every `return does_not_apply(...)`, `return inconclusive(...)`, `return passed(...)` and
                           `return failed(...)`;
  checker/check.py         every statement that blocks a row or a rule (`reason = ...`, `entry["results"] =
                           blocked(...)`, `entry["results"].append(rules.inconclusive(...))`) or counts a checker
                           error (`run["errors"] += 1`);
  host/baseline_gate.py    every finding (`found.append((...))`) and the two failing exits of main (`return 1`,
                           `return 3`).
Each is replaced by `pass` (or emptied), one at a time, in a clone of HEAD, and the checker's tests
(tests/host/test_checker_*.py) run against it. A drop that leaves every test passing is a SURVIVOR: no test asserts
that statement's own verdict or reason.

Two counts are checked (CLAUDE.md lesson T-02 R41): the statements found by parsing must equal a separate listing
made with regular expressions over the source lines, and the tests run are printed for comparison with the test
runner's total.

The script refuses to run if checker/, host/ or tests/host/ differ from HEAD.

Usage: checker_drop_sweep.py [--only FILE:LINE ...] [--jobs N]
Prints one line per statement (KILLED by <n tests> / SURVIVED) and a summary; exit 0 only if every drop was killed.
"""

import argparse
import ast
import concurrent.futures
import os
import queue
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FILES = ("checker/check.py", "checker/evidence_in.py", "checker/rules.py", "host/baseline_gate.py")
RESULTS = ("does_not_apply", "inconclusive", "passed", "failed")
# the separate listing: one regular expression per kind of statement, counted over source lines
LISTING = {
    "checker/evidence_in.py": [r"^\s+raise Refused\(", r"^\s+return \[\"the run gate "],
    "checker/rules.py": [r"^\s+return (?:%s)\(" % "|".join(RESULTS)],
    "checker/check.py": [r"^\s+reason = (?:str\(e\)|run\[)", r"^\s+entry\[\"results\"\] = blocked\(",
                         r"^\s+entry\[\"results\"\]\.append\(rules\.inconclusive\($", r"^\s+run\[\"errors\"\] \+= 1"],
    "host/baseline_gate.py": [r"^\s+found\.append\(\(", r"^        return [13]$"],
}
FAILED_RE = re.compile(r"^(?:FAIL|ERROR): (\w+) \((\w+)\.(\w+)\.\w+\)", re.M)


def call_name(node):
    return node.func.id if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) else None


def replacement(node, function, path):
    """What the statement is replaced by ("pass" or an emptied return), or None if it is not verdict-producing."""
    if isinstance(node, ast.Raise) and call_name(node.exc) == "Refused":
        return "pass"
    if isinstance(node, ast.Return) and call_name(node.value) in RESULTS:
        return "pass"
    if isinstance(node, ast.Return) and function == "run_gate" and node.value is not None and \
            not (isinstance(node.value, ast.List) and not node.value.elts):
        return "return []"
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target, value = ast.unparse(node.targets[0]), ast.unparse(node.value)
        if target == "reason" or (target == "entry['results']" and value.startswith("blocked(")):
            return "pass"
    if isinstance(node, ast.Expr) and ast.unparse(node).startswith("entry['results'].append(rules.inconclusive("):
        return "pass"
    if isinstance(node, ast.AugAssign) and ast.unparse(node.target) == "run['errors']":
        return "pass"
    if isinstance(node, ast.Expr) and ast.unparse(node).startswith("found.append(("):
        return "pass"
    if isinstance(node, ast.Return) and function == "main" and path == "host/baseline_gate.py" and \
            isinstance(node.value, ast.Constant) and node.value.value in (1, 3):
        return "pass"
    return None


def statements(path):
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        src = f.read()
    found = {}
    tree = ast.parse(src)
    for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
        for node in ast.walk(fn):
            new = replacement(node, fn.name, path) if isinstance(node, ast.stmt) else None
            if new:
                found[node.lineno] = (node.lineno, node.end_lineno, node.col_offset, new)
    return src, sorted(found.values())


def listed(path, src):
    return sum(1 for line in src.split("\n") if any(re.match(rx, line) for rx in LISTING[path]))


def dropped(src, start, end, col, new):
    lines = src.split("\n")
    lines[start - 1:end] = [lines[start - 1][:col] + new + "  # drop sweep"]
    return "\n".join(lines)


def run_tests(tree):
    r = subprocess.run([sys.executable, "-I", "-W", "ignore", "-m", "unittest", "discover", "-s", "tests/host", "-t",
                        "tests/host", "-p", "test_checker_*.py"], cwd=tree, capture_output=True, text=True, timeout=1800)
    out = r.stdout + r.stderr
    ran = re.search(r"^Ran (\d+) tests? in", out, re.M)
    failed = sorted({"%s.%s.%s" % (mod, cls, name) for name, mod, cls in FAILED_RE.findall(out)})
    return r.returncode, int(ran.group(1)) if ran else 0, failed


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args(argv)
    dirty = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--", "checker", "host", "tests/host"],
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        print("checker_drop_sweep: refused, these differ from HEAD:\n%s" % dirty)
        return 2
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    print("HEAD %s" % head)
    jobs, total, mismatch = [], 0, False
    for path in FILES:
        src, stmts = statements(path)
        n = listed(path, src)
        print("%s: %d statements found by parsing, %d by the separate listing" % (path, len(stmts), n))
        mismatch |= n != len(stmts)
        total += len(stmts)
        jobs += [(path, src, s) for s in stmts if not a.only or "%s:%d" % (path, s[0]) in a.only]
    if mismatch:
        print("checker_drop_sweep: the two counts differ; the sweep would miss a statement form")
        return 2
    with tempfile.TemporaryDirectory() as tmp:
        clones = queue.Queue()
        for i in range(max(1, a.jobs)):
            dst = os.path.join(tmp, "repo%d" % i)
            subprocess.run(["git", "clone", "-q", REPO, dst], check=True, capture_output=True)
            clones.put(dst)
        first = clones.get()
        rc, ran, failed = run_tests(first)
        clones.put(first)
        print("unchanged clone: exit %d, %d tests run, failing: %s" % (rc, ran, ", ".join(failed) or "none"))
        if rc != 0 or ran == 0:
            print("checker_drop_sweep: the checker's tests do not pass on the unchanged clone; nothing to judge")
            return 2

        def one(job):
            path, src, (start, end, col, new) = job
            tree = clones.get()
            try:
                with open(os.path.join(tree, path), "w", encoding="utf-8") as f:
                    f.write(dropped(src, start, end, col, new))
                rc, ran, failed = run_tests(tree)
            finally:
                with open(os.path.join(tree, path), "w", encoding="utf-8") as f:
                    f.write(src)
                clones.put(tree)
            text = " ".join(l.strip() for l in src.split("\n")[start - 1:end])[:100]
            if rc != 0 and failed:
                return True, "KILLED   %s:%d  %s  -> %s  (%d tests fail, first: %s)" % (path, start, text, new,
                                                                                        len(failed), failed[0])
            return False, "SURVIVED %s:%d  %s  -> %s" % (path, start, text, new)

        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
            results = list(pool.map(one, jobs))
    killed = sum(1 for ok, _ in results if ok)
    for _, line in results:
        print(line)
    print("checker drop sweep: %d statements, %d dropped, %d killed, %d survived" % (total, len(results), killed,
                                                                                    len(results) - killed))
    return 0 if results and killed == len(results) and len(results) == total else (0 if a.only and killed == len(
        results) else 1)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
