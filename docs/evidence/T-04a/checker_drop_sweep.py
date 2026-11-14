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

Ruling R63 (Codex finding B-T04a-02) adds the ways a gate can be bypassed without dropping one of those statements.
The gate code is every function of checker/evidence_in.py and host/baseline_gate.py, and judge_run in check.py:
  [branch]  every `if`/`elif` of the gate code has its test replaced by `False` when its body holds a gate statement,
            and by `True` when its `else` holds one (so the gate statement is skipped). A gate statement is a raise,
            return, continue or break, a finding or reason (as above), or a call of a gate function (below). An `if`
            that holds none is listed as such;
  [call]    every statement of the gate code that calls a gate function, replaced by `pass` (unless a form above or
            [return] already changes it). The gate functions: load_thresholds, read_fixture, parse_section, run_gate,
            clean_section, read_row, read_run, fields and number (checker), and grid, trusted, files, state,
            take_snapshot, compare, run_checker, check and well_formed (baseline gate);
  [return]  every return of a finding list in the baseline gate (in grid, trusted, files, state, compare and
            check) that is not already `return []`, replaced by `return []` (run_gate's are in the first form);
  [insert]  `return []` inserted before each statement of the bodies of run_gate and of the baseline gate's check,
            except before a `return []`; and Codex's own line, `if run == "lab-20261113T155416Z": return []`, inserted
            before each statement of run_gate after the one that sets `run`.

Each form's count by parsing is checked against a separate listing made with regular expressions over the source
lines (CLAUDE.md lesson T-02 R41), except [insert], whose positions are every statement of two function bodies by
construction. The tests run are printed for comparison with the test runner's total.

The script refuses to run if checker/, host/ or tests/host/ differ from HEAD.

Usage: checker_drop_sweep.py [--only [FORM:]FILE:LINE ...] [--jobs N] [--list]
Prints one line per mutant (KILLED by <n tests> / SURVIVED) and a summary; exit 0 only if every mutant was killed.
--list prints the counts and every mutant and runs nothing.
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

# --- R63 (B-T04a-02): the gate code -----------------------------------------------------------------------------------
GATE_SCOPE = {"checker/evidence_in.py": None, "checker/check.py": ("judge_run",), "host/baseline_gate.py": None}
CHECKER_GATES = ("load_thresholds", "read_fixture", "parse_section", "run_gate", "clean_section", "read_row",
                 "read_run", "fields", "number")
GATE_CALLS = {"checker/evidence_in.py": CHECKER_GATES, "checker/check.py": CHECKER_GATES,
              "host/baseline_gate.py": ("grid", "trusted", "files", "state", "take_snapshot", "compare", "run_checker",
                                        "check", "well_formed")}
FINDING_FUNCTIONS = {"host/baseline_gate.py": ("grid", "trusted", "files", "state", "compare", "check")}
INSERT_INTO = {"checker/evidence_in.py": ("run_gate",), "host/baseline_gate.py": ("check",)}
CODEX_LINE = 'if run == "lab-20261113T155416Z": return []'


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


# --- the R63 forms ----------------------------------------------------------------------------------------------------

def replaced(src, start, end, new):
    """src with the span start..end ((line, column) pairs as ast gives them, columns in UTF-8 bytes) replaced."""
    lines = src.split("\n")
    (sl, sc), (el, ec) = start, end
    head = lines[sl - 1].encode("utf-8")[:sc].decode("utf-8")
    tail = lines[el - 1].encode("utf-8")[ec:].decode("utf-8")
    lines[sl - 1:el] = (head + new + tail).split("\n")
    return "\n".join(lines)


def scope_functions(path, tree):
    names = GATE_SCOPE[path]
    return [n for n in tree.body if isinstance(n, ast.FunctionDef) and (names is None or n.name in names)]


def own_calls(node, names):
    """Does the statement itself (not a block nested in it) call one of `names`?"""
    if isinstance(node, (ast.If, ast.While)):
        parts = [node.test]
    elif isinstance(node, ast.For):
        parts = [node.iter]
    elif isinstance(node, ast.With):
        parts = [i.context_expr for i in node.items]
    elif isinstance(node, (ast.Try, ast.FunctionDef)):
        parts = []
    else:
        parts = [node]
    for part in parts:
        for n in ast.walk(part):
            if isinstance(n, ast.Call):
                f = n.func
                if (isinstance(f, ast.Name) and f.id in names) or (isinstance(f, ast.Attribute) and f.attr in names):
                    return True
    return False


def gate_statement(node, function, path):
    return isinstance(node, (ast.Raise, ast.Return, ast.Continue, ast.Break)) or \
        replacement(node, function, path) is not None or \
        (isinstance(node, ast.stmt) and own_calls(node, GATE_CALLS[path]))


def holds_gate_statement(stmts, function, path):
    return any(gate_statement(n, function, path) for s in stmts for n in ast.walk(s) if isinstance(n, ast.stmt))


def r63_mutants(path, src):
    """([(form, line, text, mutated source)], {form: count by parsing}, [lines of ifs that hold no gate statement])"""
    tree = ast.parse(src)
    first = {s[0] for s in statements(path)[1]}               # the lines the first form already changes
    out, counts, idle = [], {"branch": 0, "call": 0, "return": 0, "insert": 0}, []
    lines = src.split("\n")

    def text(node):
        return " ".join(l.strip() for l in lines[node.lineno - 1:node.end_lineno])[:100]

    for fn in scope_functions(path, tree):
        findings = fn.name in FINDING_FUNCTIONS.get(path, ())
        for node in ast.walk(fn):
            if not isinstance(node, ast.stmt) or node is fn:
                continue
            if isinstance(node, ast.If):
                counts["branch"] += 1
                start, end = (node.test.lineno, node.test.col_offset), (node.test.end_lineno, node.test.end_col_offset)
                chosen = False
                if holds_gate_statement(node.body, fn.name, path):
                    out.append(("branch", node.lineno, "%s  -> test False" % text(node.test),
                                replaced(src, start, end, "False")))
                    chosen = True
                if node.orelse and holds_gate_statement(node.orelse, fn.name, path):
                    out.append(("branch", node.lineno, "%s  -> test True" % text(node.test),
                                replaced(src, start, end, "True")))
                    chosen = True
                if not chosen:
                    idle.append(node.lineno)
            is_return = isinstance(node, ast.Return) and node.value is not None and \
                not (isinstance(node.value, ast.List) and not node.value.elts)
            if findings and is_return:
                counts["return"] += 1
                out.append(("return", node.lineno, "%s  -> return []" % text(node),
                            replaced(src, (node.lineno, node.col_offset), (node.end_lineno, node.end_col_offset),
                                     "return []  # drop sweep")))
            if own_calls(node, GATE_CALLS[path]):
                counts["call"] += 1
                simple = not isinstance(node, (ast.If, ast.While, ast.For, ast.With, ast.Try))
                if simple and node.lineno not in first and not (findings and is_return):
                    out.append(("call", node.lineno, "%s  -> pass" % text(node),
                                replaced(src, (node.lineno, node.col_offset), (node.end_lineno, node.end_col_offset),
                                         "pass  # drop sweep")))
        if fn.name in INSERT_INTO.get(path, ()):
            body = [s for i, s in enumerate(fn.body) if not (i == 0 and isinstance(s, ast.Expr) and
                                                              isinstance(s.value, ast.Constant))]
            bound = None
            for s in body:
                at = (s.lineno, s.col_offset)
                if not (isinstance(s, ast.Return) and isinstance(s.value, ast.List) and not s.value.elts):
                    counts["insert"] += 1
                    out.append(("insert", s.lineno, "return [] before: %s" % text(s)[:70],
                                replaced(src, at, at, "return []  # drop sweep\n" + " " * s.col_offset)))
                    if bound is not None:
                        counts["insert"] += 1
                        out.append(("insert", s.lineno, "%s before: %s" % (CODEX_LINE, text(s)[:60]),
                                    replaced(src, at, at, CODEX_LINE + "  # drop sweep\n" + " " * s.col_offset)))
                if fn.name == "run_gate" and isinstance(s, ast.Assign) and ast.unparse(s.targets[0]) == "run":
                    bound = s.lineno
    return out, counts, idle


def function_ranges(src, names):
    """The source lines of each top-level function named (all, if names is None), by a regular expression."""
    lines = src.split("\n")
    ranges, start, name = [], None, None
    for i, line in enumerate(lines + ["END"]):
        m = re.match(r"^def (\w+)\(", line)
        if start is not None and (m or re.match(r"^\S", line)):
            if names is None or name in names:
                ranges.append(lines[start:i])
            start = None
        if m:
            start, name = i, m.group(1)
    return ranges


def code_lines(block):
    """The lines of a function that are code: not a comment, not inside a docstring."""
    out, inside = [], False
    for line in block[1:]:
        s = line.strip()
        if inside or s.startswith('"""'):
            if s.count('"""') == 1:
                inside = not inside
            continue
        if not s.startswith("#"):
            out.append(line)
    return out


def r63_listed(path, src):
    """The separate listing of the R63 forms: {form: count by regular expressions}."""
    names = GATE_SCOPE[path]
    calls = re.compile(r"(?<![\w.])(?:[\w.]+\.)?(?:%s)\(" % "|".join(GATE_CALLS[path]))
    got = {"branch": 0, "call": 0, "return": 0}
    for block in function_ranges(src, names):
        code = code_lines(block)
        got["branch"] += sum(1 for l in code if re.match(r"^\s+(?:if|elif) ", l))
        got["call"] += sum(1 for l in code if calls.search(l))
    for block in function_ranges(src, FINDING_FUNCTIONS.get(path, ())):
        got["return"] += sum(1 for l in code_lines(block) if re.match(r"^\s+return (?!\[\]\s*$)\S", l))
    return got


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
    ap.add_argument("--list", action="store_true", help="print the counts and every mutant, and run nothing")
    a = ap.parse_args(argv)
    dirty = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--", "checker", "host", "tests/host"],
                           capture_output=True, text=True).stdout.strip()
    if dirty and not a.list:
        print("checker_drop_sweep: refused, these differ from HEAD:\n%s" % dirty)
        return 2
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    print("HEAD %s" % head)
    jobs, total, mismatch = [], 0, False
    per_form = {"drop": 0, "branch": 0, "call": 0, "return": 0, "insert": 0}

    def wanted(form, path, line):
        return not a.only or "%s:%d" % (path, line) in a.only or "%s:%s:%d" % (form, path, line) in a.only

    for path in FILES:
        src, stmts = statements(path)
        n = listed(path, src)
        print("%s: %d statements found by parsing, %d by the separate listing" % (path, len(stmts), n))
        mismatch |= n != len(stmts)
        total += len(stmts)
        per_form["drop"] += len(stmts)
        for start, end, col, new in stmts:
            text = " ".join(l.strip() for l in src.split("\n")[start - 1:end])[:100]
            if wanted("drop", path, start):
                jobs.append(("drop", path, start, "%s  -> %s" % (text, new), src, dropped(src, start, end, col, new)))
    for path in FILES:
        if path not in GATE_SCOPE:
            continue
        src = open(os.path.join(REPO, path), encoding="utf-8").read()
        mutants, counts, idle = r63_mutants(path, src)
        lst = r63_listed(path, src)
        for form in ("branch", "call", "return"):
            print("%s: [%s] %d found by parsing, %d by the separate listing" % (path, form, counts[form], lst[form]))
            mismatch |= counts[form] != lst[form]
        print("%s: [insert] %d positions; [branch] ifs that hold no gate statement: %s" % (
            path, counts["insert"], ", ".join(str(l) for l in idle) or "none"))
        for form, line, text, mutated in mutants:
            per_form[form] += 1
            total += 1
            if wanted(form, path, line):
                jobs.append((form, path, line, text, src, mutated))
    if mismatch:
        print("checker_drop_sweep: the two counts differ; the sweep would miss a statement form")
        return 2
    print("mutants by form: %s" % ", ".join("%s %d" % kv for kv in per_form.items()))
    if a.list:
        for form, path, line, text, _, _ in jobs:
            print("MUTANT   %s%s:%d  %s" % ("" if form == "drop" else "[%s] " % form, path, line, text))
        print("checker drop sweep: %d mutants listed%s" % (len(jobs), " (the working tree differs from HEAD)"
                                                          if dirty else ""))
        return 0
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
            form, path, line, text, src, mutated = job
            tree = clones.get()
            try:
                with open(os.path.join(tree, path), "w", encoding="utf-8") as f:
                    f.write(mutated)
                rc, ran, failed = run_tests(tree)
            finally:
                with open(os.path.join(tree, path), "w", encoding="utf-8") as f:
                    f.write(src)
                clones.put(tree)
            tag = "" if form == "drop" else "[%s] " % form
            if rc != 0 and failed:
                return form, True, "KILLED   %s%s:%d  %s  (%d tests fail, first: %s)" % (tag, path, line, text,
                                                                                       len(failed), failed[0])
            return form, False, "SURVIVED %s%s:%d  %s" % (tag, path, line, text)

        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
            results = list(pool.map(one, jobs))
    for _, _, line in results:
        print(line)
    drops = [r for r in results if r[0] == "drop"]
    killed = sum(1 for r in results if r[1])
    print("checker drop sweep: %d statements, %d dropped, %d killed, %d survived" % (
        per_form["drop"], len(drops), sum(1 for r in drops if r[1]), sum(1 for r in drops if not r[1])))
    print("checker drop sweep (R63 forms included): %d mutants, %d run, %d killed, %d survived" % (
        total, len(results), killed, len(results) - killed))
    complete = len(results) == total
    return 0 if results and killed == len(results) and (complete or a.only) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
