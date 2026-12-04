#!/usr/bin/env python3
"""T-16 stop 1 (NEXT 87 item 4): the test texts that are lines of the core headers, and the one the 2D position rule
removes. Reads only; writes nothing but its standard output.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/anchors.py

1. Every string literal of 12 or more characters holding "(", ";", "=" or "->" in tests/host/*.py and
   docs/evidence/*/tools/*.py that occurs verbatim in target/include/sim_core.h or sim_scenario.h: the header line it
   starts on, its count there, and the test lines that hold it (a test that edits or matches the core by text).
2. On an in-memory copy of today's sim_core.h with sim_rule_tick's 1D position line replaced by a stand-in for the 2D
   step (STAND_IN; not the core to be written, only a line of the same place and role), test_simd_source.py's
   TestWallFreeGuardFails.test_codex_edit_and_its_variants is run unchanged: its case on the 1D line stops at
   mutated()'s count assertion. Then that case alone, re-anchored on the stand-in line with the same planted wall
   field and the same needle, is checked with the guard's own wall_free_problems (test_simd_source.py, unchanged).
Exit 0 when it ran."""

import ast
import glob
import os
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import test_simd_source as tss  # noqa: E402

OLD = "        s->x_um += s->v_um_s / 100;\n"
STAND_IN = "        s->x_um += sim_tdiv(d * c, SIM_Q30);\n"
PLANT = " + ((s->last_wall_ns % 2u) ? 1 : 0)"
NEEDLE = "sim_rule_tick (a rule, or a function a rule calls) has wall time in its body: 'last_wall_ns'"


def listing():
    texts = {}
    for n in ("sim_core.h", "sim_scenario.h"):
        with open(os.path.join(REPO, "target", "include", n), encoding="utf-8") as f:
            texts[n] = f.read()
    files = sorted(glob.glob(os.path.join(REPO, "tests", "host", "*.py")) +
                   glob.glob(os.path.join(REPO, "docs", "evidence", "*", "tools", "*.py")))
    hits = {}
    for path in files:
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                s = node.value
                if len(s) >= 12 and any(c in s for c in ("(", ";", "=", "->")):
                    for n, t in texts.items():
                        if s in t:
                            hits.setdefault((n, s), set()).add("%s:%d" % (os.path.relpath(path, REPO), node.lineno))
    print("1. test literals found in the core headers: %d (from %d test files)" % (len(hits), len(files)))
    for (n, s), where in sorted(hits.items(), key=lambda x: (x[0][0], texts[x[0][0]].find(x[0][1]))):
        t = texts[n]
        line = t[:t.find(s)].count("\n") + 1
        print("  %s:%d count=%d %r <- %s" % (n, line, t.count(s), s, ", ".join(sorted(where))))


def run_case_on(core_text):
    class Probe(tss.TestWallFreeGuardFails):
        def setUp(self):
            self.core = core_text
    r = unittest.TestResult()
    Probe("test_codex_edit_and_its_variants").run(r)
    return r


def main():
    listing()
    with open(tss.CORE[0], encoding="utf-8") as f:
        core = f.read()
    print("2. the 1D position line %r occurs %d time(s) in today's sim_core.h, at line %d (sim_rule_tick)" % (
        OLD, core.count(OLD), core[:core.find(OLD)].count("\n") + 1))
    r = run_case_on(core)
    print("  today's core, the test unchanged: tests run %d, failures %d, errors %d" % (
        r.testsRun, len(r.failures), len(r.errors)))
    copy = core.replace(OLD, STAND_IN, 1)
    print("  copy with the stand-in %r: the 1D line occurs %d time(s), the stand-in %d" % (
        STAND_IN, copy.count(OLD), copy.count(STAND_IN)))
    r = run_case_on(copy)
    print("  the copy, the test unchanged: tests run %d, failures %d, errors %d" % (
        r.testsRun, len(r.failures), len(r.errors)))
    for _, tb in r.failures + r.errors:
        print("    " + [l for l in tb.strip().split("\n") if l.strip()][-1])
    planted = copy.replace(STAND_IN, STAND_IN[:-2] + PLANT + ";\n", 1)
    probs = tss.wall_free_problems(planted)
    print("  re-anchored case on the copy (the stand-in line, the same plant %r): needle found: %s" % (
        PLANT.strip(), any(NEEDLE in p for p in probs)))
    print("  the copy unplanted: wall_free_problems lists %d problem(s)" % len(tss.wall_free_problems(copy)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
