#!/usr/bin/env python3
"""T-02 R41: list every a6 test in tests/host that expects a FAIL, with the problem message(s) it asserts.

Reads the tests of a6, of rule 9's replay driver, and of the evidence.py checks a6 runs (rule 1: run_problems; rule 6:
the marker parser): test_a6_check.py, test_a6_sim.py, test_sim_replay.py, test_markers.py, test_check_run.py,
test_features_table.py (their syntax trees; nothing is run).

A test expects a FAIL if it has a FAIL assertion: an assert_fails* helper; an exit code of 1, 2 or 3; a problem list or
corrupt reasons asserted (equal to given reasons, containing a reason, non-empty, a count, or the corrupt section
names); an INCONCLUSIVE row; or an expected exception. Its message assertions are an assert_fails* helper's needle (the
argument its definition names `needle`), assertIn(<text>, <output, problems, corrupt reasons or row detail>),
assertRegex(<output>, ...), assertEqual(<problems or corrupt reasons>, <their exact reasons>), a problem's prefix
(assertTrue(<problem>.startswith(...))) and an exception's text (assertRaisesRegex, or assertEqual(str(cm.exception),
...)). Problems are <log>.problems, <log>.corrupt (in assertEqual) or [...], and what a *_problems() call
returned. Corrupt-section names
alone, a problem count, a non-empty problem list, an exception type alone and an exit code are FAIL assertions without
a message. A test is flagged EXIT/COUNT ONLY when it has fewer message assertions than FAIL assertions. Every other test
of those files is listed at the end as not FAIL-expecting, so the boundary can be checked. The drop sweep
(a6_drop_sweep.py) checks that each message belongs to its own check.
Usage: a6_fail_tests.py    (from the repository root)
"""

import ast
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
FILES = ("tests/host/test_a6_check.py", "tests/host/test_a6_sim.py", "tests/host/test_sim_replay.py",
         "tests/host/test_markers.py", "tests/host/test_check_run.py", "tests/host/test_features_table.py")
CLEAN = ("({}, [])", "[]", "{}")
OUT = ("out", "p.stdout", "p.stderr", "r.stdout", "r.stderr", "p.stdout + p.stderr")
RC = ("rc", "p.returncode", "r.returncode")


def name_of(call):
    f = call.func
    return f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")


def seg(src, node):
    return " ".join(ast.get_source_segment(src, node).split())


def needle_index(tree):
    """{helper name: the position of its `needle` argument at a call (self not counted)}."""
    out = {}
    for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name.startswith("assert_fails")):
        names = [a.arg for a in fn.args.args if a.arg != "self"]
        if "needle" in names:
            out[fn.name] = names.index("needle")
    return out


def problem_vars(fn):
    names = set()
    for n in ast.walk(fn):
        if isinstance(n, ast.Assign) and ((isinstance(n.value, ast.Call) and name_of(n.value).endswith("_problems"))
                                          or (isinstance(n.value, ast.Attribute)
                                              and n.value.attr in ("problems", "corrupt"))):
            names |= {t.id for t in n.targets if isinstance(t, ast.Name)}
    return names


def is_problems(src, node, pvars):
    s = seg(src, node)
    if isinstance(node, ast.Call) and name_of(node).endswith("_problems"):
        return True
    return s in pvars or s.endswith(".problems") or ".corrupt[" in s


def classify(src, fn, needles):
    fails, messages = [], []
    pvars = problem_vars(fn)
    excs = {it.optional_vars.id for w in ast.walk(fn) if isinstance(w, ast.With) for it in w.items
            if isinstance(it.optional_vars, ast.Name) and isinstance(it.context_expr, ast.Call)
            and name_of(it.context_expr).startswith("assertRaises")}
    for node in ast.walk(fn):
        if not isinstance(node, ast.Call):
            continue
        n, args = name_of(node), node.args
        a0 = seg(src, args[0]) if args else ""
        a1 = seg(src, args[1]) if len(args) > 1 else ""
        if n.startswith("assert_fails"):
            fails.append(n)
            kw = next((k.value for k in node.keywords if k.arg == "needle"), None)
            i = needles.get(n)
            needle = kw if kw is not None else (args[i] if i is not None and i < len(args) else None)
            messages.append(seg(src, needle) if needle is not None else "(no needle)")
        elif n == "assertEqual" and len(args) >= 2 and a0 in RC and isinstance(args[1], ast.Constant) \
                and args[1].value in (1, 2, 3):
            fails.append("exit %d" % args[1].value)
        elif n == "assertEqual" and len(args) >= 2 and (a0 in ("log.corrupt", "(log.corrupt, log.problems)")
                                                       or a0.endswith(".corrupt") or is_problems(src, args[0], pvars)):
            if a1 not in CLEAN:
                fails.append("%s equal" % a0)
                messages.append("%s == %s" % (a0, a1))
        elif n == "assertEqual" and len(args) >= 2 and (a0 in ("sorted(log.corrupt)", "list(log.corrupt)") or (
                a0.startswith("len(") and a0[4:-1] in pvars | {"log.problems"})):
            fails.append("%s only" % a0)
        elif n == "assertEqual" and len(args) >= 2 and a0.startswith(("row[2]", "detail[", "rows[0][2]")):
            messages.append("%s == %s" % (a0, a1))
        elif n == "assertEqual" and len(args) >= 2 and "INCONCLUSIVE" in a1 and a0.startswith(("v", "[r[1]", "row[1]")):
            fails.append("INCONCLUSIVE row")
        elif n == "assertEqual" and len(args) >= 2 and a0 in {"str(%s.exception)" % e for e in excs}:
            messages.append("exception text == %s" % a1)
        elif n == "assertTrue" and args and a0 == "log.problems":
            fails.append("problems non-empty")
        elif n == "assertTrue" and args and "in p for p in log.problems" in a0:
            fails.append("problems contain")
            messages.append(a0)
        elif n == "assertTrue" and args and ".startswith(" in a0 and a0.split("[")[0] in pvars:
            messages.append("prefix: " + a0)
        elif n == "assertIn" and len(args) >= 2 and a1.endswith(".corrupt"):
            fails.append("corrupt section %s" % a0)
        elif n == "assertIn" and len(args) >= 2 and is_problems(src, args[1], pvars):
            fails.append("problem asserted")
            messages.append(a0)
        elif n == "assertIn" and len(args) >= 2 and (a1 in OUT or a1.startswith(("detail[", "rows[0][2]", "row[2]"))):
            messages.append(a0)
        elif n == "assertRegex" and len(args) >= 2:
            messages.append("regex " + a1)
        elif n == "assertRaises":
            fails.append("raises %s" % a0)
        elif n == "assertRaisesRegex":
            fails.append("raises %s" % a0)
            messages.append("exception text matches %s" % a1)
    return fails, messages


def main():
    rows, flagged, others = [], [], []
    for path in FILES:
        src = open(os.path.join(REPO, path), encoding="utf-8").read()
        tree = ast.parse(src)
        needles = needle_index(tree)
        for cls in (n for n in tree.body if isinstance(n, ast.ClassDef)):
            for fn in (n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test")):
                tid = "%s.%s.%s" % (os.path.basename(path)[:-3], cls.name, fn.name)
                fails, messages = classify(src, fn, needles)
                if not fails:
                    others.append(tid)
                    continue
                weak = len(messages) < len(fails)
                rows.append((tid, fails, messages, weak))
                if weak:
                    flagged.append(tid)
    for tid, fails, messages, weak in rows:
        print("%s%s" % (tid, "   <- EXIT/COUNT ONLY" if weak else ""))
        print("    expects: %s" % ", ".join(fails))
        for m in messages:
            print("    asserts: %s" % m[:200])
    print("Not FAIL-expecting (no FAIL assertion found): %d" % len(others))
    for tid in others:
        print("  %s" % tid)
    print("FAIL-expecting a6 tests: %d; flagged EXIT/COUNT ONLY: %d%s" % (len(rows), len(flagged),
                                                                        "".join("\n  " + f for f in flagged)))
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
