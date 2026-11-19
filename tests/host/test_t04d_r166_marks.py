#!/usr/bin/env python3
"""T-04d R166 (plan.md section 1.2): the kernel-trace markers simd makes (target/include/sim_marks.h), tested on the
host through tests/host/sim_marks_host.c, which runs the plant core as a replay with and without the mark calls.

On committed sections of T-04c's lab run (rows C4: F2, C5: F3, C7: F5 and F1, C9: F4, and C1: no fault):
- the trace printed with the marks equals the trace printed without them, byte for byte, and its plant lines equal the
  committed section's (so the replay is the recorded run);
- the marks are one cycle mark per tick 0 .. N in order (data1 = N), and one fault mark per FAULT line, after its
  tick's cycle mark and before the next one, carrying the line's tick and fault number.
And the comparisons see a change: a sim_marks.h that writes into the plant state makes the traces differ, and one that
drops a fault mark fails the mark check. Each failure message starts with "R166"."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
import evidence  # noqa: E402

INCLUDE = os.path.join(REPO, "target", "include")
SOURCE = os.path.join(HERE, "sim_marks_host.c")
RUN = os.path.join(REPO, "docs", "evidence", "T-04c", "runs", "lab-20261118T222336Z")
ROWS = ("C1", "C4", "C5", "C7", "C9")
FAULT_NO = {"F1": 1, "F2": 2, "F3": 3, "F4": 4, "F5": 5}


def build(tmp, include=INCLUDE):
    exe = os.path.join(tmp, "sim_marks_host")
    p = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", include, "-o", exe, SOURCE],
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, "R166: sim_marks_host did not build:\n" + p.stderr
    return exe


def sections():
    with open(os.path.join(RUN, "serial.log"), "rb") as f:
        log = evidence.parse(f.read().decode("latin-1"), test_owner=evidence.LAB_TEST)
    return {row: log.sections["simd." + row]["lines"] for row in ROWS}


def inputs(tmp, row, lines):
    """The row's scenario fixture (checked against the SCENARIO line's hash) and its accept log, written to tmp."""
    scen = dict(t.split("=", 1) for t in lines[0].split(" ")[1:] if "=" in t)
    fixture = os.path.join(REPO, "target", "tests", "fixtures", scen["file"])
    with open(fixture, "rb") as f:
        data = f.read()
    assert hashlib.sha256(data).hexdigest() == scen["sha256"], "R166: %s is not the fixture %s ran" % (fixture, row)
    acc = os.path.join(tmp, row + ".accept")
    with open(acc, "w", encoding="latin-1", newline="") as f:
        f.write(evidence.accept_log(lines))
    return fixture, acc


def run(exe, fixture, acc, mode, tmp):
    marks = os.path.join(tmp, "marks.%s.txt" % mode)
    p = subprocess.run([exe, fixture, acc, mode, marks], capture_output=True, timeout=120)
    with open(marks, encoding="ascii") as f:
        return p.returncode, p.stdout.decode("latin-1"), f.read()


def body(trace):
    """The trace's section lines (between its markers)."""
    return [l for l in trace.split("\n") if l and not l.startswith("=== CRASHLAB ")]


def mark_problems(trace, marks):
    """What is wrong with the marks against the trace's own TRACE and FAULT lines (empty: they agree)."""
    lines = body(trace)
    n = max(int(l.split(" ")[1]) for l in lines if l.startswith("TRACE "))
    faults = [(int(l.split(" ")[1]), FAULT_NO[l.split(" ")[2]]) for l in lines if l.startswith("FAULT ")]
    got = [tuple(int(x) for x in m.split(" ")[1:]) for m in marks.split("\n") if m]
    p = []
    cycles = [(i, m) for i, m in enumerate(got) if m[0] == 1000]
    if [m[1] for _, m in cycles] != list(range(n + 1)) or any(m[2] != n for _, m in cycles):
        p.append("the cycle marks are not 0 .. %d with data1 %d" % (n, n))
    fm = [(i, m) for i, m in enumerate(got) if m[0] == 1001]
    if [(m[1], m[2]) for _, m in fm] != faults:
        p.append("the fault marks %s are not the FAULT lines %s" % ([(m[1], m[2]) for _, m in fm], faults))
    pos = {m[1]: i for i, m in cycles}
    for i, m in fm:
        if not (pos.get(m[1], len(got)) < i < pos.get(m[1] + 1, len(got) + 1)):
            p.append("fault mark %r is not between cycle mark %d and the next" % (m, m[1]))
    if any(m[0] not in (1000, 1001) for m in got):
        p.append("a mark with another event number")
    return p


class Marks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._t = tempfile.TemporaryDirectory()
        cls.exe = build(cls._t.name)
        cls.secs = sections()

    @classmethod
    def tearDownClass(cls):
        cls._t.cleanup()

    def test_the_trace_is_the_same_with_and_without_marks(self):
        for row, lines in self.secs.items():
            with self.subTest(row=row):
                fixture, acc = inputs(self._t.name, row, lines)
                rc_p, plain, none = run(self.exe, fixture, acc, "plain", self._t.name)
                rc_m, marked, _ = run(self.exe, fixture, acc, "marks", self._t.name)
                self.assertEqual((rc_p, rc_m), (0, 0), "R166: %s: the replay did not complete" % row)
                self.assertEqual(none, "", "R166: %s: plain mode made a mark" % row)
                self.assertTrue(plain and plain == marked,
                                "R166: %s: the trace with marks differs from the trace without them" % row)
                self.assertEqual(evidence.plant_text(body(plain)), evidence.plant_text(lines),
                                 "R166: %s: the replay is not the committed section's plant trace" % row)

    def test_the_marks_agree_with_the_trace(self):
        seen = set()
        for row, lines in self.secs.items():
            with self.subTest(row=row):
                fixture, acc = inputs(self._t.name, row, lines)
                rc, trace, marks = run(self.exe, fixture, acc, "marks", self._t.name)
                self.assertEqual(rc, 0, "R166: %s" % row)
                self.assertEqual(mark_problems(trace, marks), [], "R166: %s: the marks disagree" % row)
                seen |= {l.split(" ")[2] for l in body(trace) if l.startswith("FAULT ")}
        self.assertEqual(seen, {"F1", "F2", "F3", "F4", "F5"}, "R166: the rows did not cover every fault kind")


class SeededChanges(unittest.TestCase):
    """The two comparisons above see a change (T-04b's "same code" lesson: seed one change)."""

    def mutant(self, tmp, old, new):
        inc = os.path.join(tmp, "include")
        shutil.copytree(INCLUDE, inc)
        p = os.path.join(inc, "sim_marks.h")
        with open(p, encoding="utf-8") as f:
            text = f.read()
        assert text.count(old) == 1
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.replace(old, new))
        return build(tmp, inc)

    def test_a_mark_that_writes_the_plant_state_changes_the_trace(self):
        with tempfile.TemporaryDirectory() as t:
            exe = self.mutant(t, "    emit(SIM_MARK_CYCLE, (uint32_t)s->tick, s->sc.ticks_total);",
                              "    emit(SIM_MARK_CYCLE, (uint32_t)s->tick, s->sc.ticks_total);\n"
                              "    ((struct sim *)(uintptr_t)s)->x_um += 1;")
            lines = sections()["C7"]
            fixture, acc = inputs(t, "C7", lines)
            _, plain, _ = run(exe, fixture, acc, "plain", t)
            _, marked, _ = run(exe, fixture, acc, "marks", t)
            self.assertNotEqual(plain, marked, "R166: a mark that moves the robot was not seen")

    def test_a_dropped_fault_mark_fails_the_mark_check(self):
        with tempfile.TemporaryDirectory() as t:
            exe = self.mutant(t, "        if (e->kind == SIM_TR_FAULT) {",
                              "        if (e->kind == SIM_TR_FAULT && e->fault != SIM_FAULT_F1) {")
            lines = sections()["C7"]
            fixture, acc = inputs(t, "C7", lines)
            _, trace, marks = run(exe, fixture, acc, "marks", t)
            self.assertTrue(any("fault marks" in p for p in mark_problems(trace, marks)),
                            "R166: a missing F1 mark was not seen")


if __name__ == "__main__":
    unittest.main()
