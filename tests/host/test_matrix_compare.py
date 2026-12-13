#!/usr/bin/env python3
"""T-04b (card A1): host/matrix_compare.py, the calibration comparison of a matrix run's verdicts with the owner's
baseline (reference M1->C1, M2->C2, M3->C4, M4->C5, M5->C8; logblock M2->C6, M5->C7) and of two matrix runs (plain
against reference). Red cases: one cell changed; inputs missing, empty, of another controller, or not the matrix's rows
and rules. The baseline read is the real one checker-v7 was frozen with: tests/baseline/verdicts.json as the owner's
checker-v7 baseline commit holds it (tests/host/v7_side.py, read from git's objects into a temporary file), so the
expected cells stay the ones these tests were written on when the tree's baseline becomes checker-v8's (T-12b)."""

import atexit
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
TOOL = os.path.join(REPO, "host", "matrix_compare.py")
sys.path.insert(0, HERE)
import v7_side  # noqa: E402


def v7_baseline_file():
    fd, path = tempfile.mkstemp(prefix="v7-baseline-", suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(v7_side.baseline_text())
    atexit.register(lambda: os.path.exists(path) and os.remove(path))
    return path


BASELINE = v7_baseline_file()
SCEN = {"M1": ("f0.scn", "none"), "M2": ("f1.scn", "none"), "M3": ("f2.scn", "F2@250"), "M4": ("f3.scn", "F3@250"),
        "M5": ("f5.scn", "none")}


def from_baseline(controller, mapping, fill=None):
    """A matrix.json whose mapped rows carry the baseline's cells; other rows `fill` (applies, verdict) everywhere."""
    with open(BASELINE, encoding="utf-8") as f:
        base = {(r["row"], r["rule"]): r for r in json.load(f)["rows"]}
    rows = []
    for m in ("M1", "M2", "M3", "M4", "M5"):
        rules = {}
        for k in ("K1", "K2", "K3", "K4", "K5"):
            if m in mapping:
                b = base[(mapping[m], k)]
                rules[k] = {"applies": b["applies"], "verdict": b["verdict"]}
            else:
                rules[k] = {"applies": fill[0], "verdict": fill[1]}
        rows.append({"row": m, "controller": controller, "controller_sha256": "0" * 64, "scenario": SCEN[m][0],
                     "fault": SCEN[m][1], "rules": rules})
    return {"format": 1, "run": "matrix-%s-20261120T000000Z" % controller, "rows": rows}


REF = {"M1": "C1", "M2": "C2", "M3": "C4", "M4": "C5", "M5": "C8"}
LOG = {"M2": "C6", "M5": "C7"}


class MatrixCompare(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._t.cleanup()

    def file(self, obj, name="m.json"):
        p = os.path.join(self._t.name, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(obj if isinstance(obj, str) else json.dumps(obj))
        return p

    def run_tool(self, *args):
        p = subprocess.run([sys.executable, "-I", TOOL] + list(args), capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout

    def test_reference_equal(self):
        rc, out = self.run_tool("baseline", BASELINE, self.file(from_baseline("reference", REF)))
        self.assertEqual(rc, 0, out)
        self.assertIn("matrix compare (baseline): 25 cell(s) compared, all equal", out)
        self.assertIn("CHECK PASS M5 K1 applies=True PASS; baseline C8 K1 applies=True PASS", out)
        self.assertNotIn("CHECK FAIL", out)

    def test_logblock_equal_and_its_unmapped_rows_recorded(self):
        rc, out = self.run_tool("baseline", BASELINE, self.file(from_baseline("logblock", LOG, (True, "PASS"))))
        self.assertEqual(rc, 0, out)
        self.assertIn("10 cell(s) compared, all equal", out)
        self.assertIn("CHECK PASS M5 K1 applies=True FAIL; baseline C7 K1 applies=True FAIL", out)
        self.assertIn("RECORDED M1 K1 applies=True PASS (logblock has no T-03 row for it)", out)
        self.assertEqual(out.count("RECORDED "), 15)

    def test_red_one_cell_changed(self):
        for cell in (("M5", "K1", {"applies": True, "verdict": "FAIL"}), ("M3", "K3", {"applies": False, "verdict": None}),
                     ("M1", "K4", {"applies": True, "verdict": "INCONCLUSIVE"})):
            with self.subTest(cell=cell[:2]):
                obj = from_baseline("reference", REF)
                row = next(r for r in obj["rows"] if r["row"] == cell[0])
                row["rules"][cell[1]] = cell[2]
                rc, out = self.run_tool("baseline", BASELINE, self.file(obj))
                self.assertEqual(rc, 1, out)
                self.assertIn("CHECK FAIL %s %s" % cell[:2], out)
                self.assertIn("1 differ (a finding)", out)

    def test_refusals(self):
        good = from_baseline("reference", REF)
        cases = []
        cases.append(("plain controller", from_baseline("plain", REF), "is a run of plain"))
        two = copy.deepcopy(good)
        two["rows"][1]["controller"] = "logblock"
        cases.append(("two controllers", two, "names 2 controllers"))
        six = copy.deepcopy(good)
        six["rows"].append(dict(good["rows"][0], row="M6"))
        cases.append(("a sixth row", six, "does not hold exactly the rows M1, M2, M3, M4, M5"))
        four = copy.deepcopy(good)
        del four["rows"][0]["rules"]["K5"]
        cases.append(("four rules", four, "row M1 does not hold exactly the rules"))
        scen = copy.deepcopy(good)
        scen["rows"][1]["scenario"] = "f5.scn"
        cases.append(("another scenario", scen, "M2 runs f5.scn fault none, but"))
        for what, obj, needle in cases:
            with self.subTest(what=what):
                rc, out = self.run_tool("baseline", BASELINE, self.file(obj))
                self.assertEqual(rc, 1, out)
                self.assertIn("matrix compare: refusing: ", out)
                self.assertIn(needle, out)
        for path, needle in ((self.file("", "empty.json"), "is missing or empty"),
                             (os.path.join(self._t.name, "none.json"), "is missing or empty"),
                             (self.file("{not json", "broken.json"), "does not parse")):
            rc, out = self.run_tool("baseline", BASELINE, path)
            self.assertEqual(rc, 1, out)
            self.assertIn(needle, out)
        rc, out = self.run_tool("baseline", self.file("", "empty-baseline.json"), self.file(good))
        self.assertEqual(rc, 1, out)
        self.assertIn("is missing or empty", out)

    def test_against(self):
        ref = self.file(from_baseline("reference", REF), "ref.json")
        plain = from_baseline("plain", REF)
        rc, out = self.run_tool("against", self.file(plain, "plain.json"), ref)
        self.assertEqual(rc, 0, out)
        self.assertIn("matrix compare (against): 25 cell(s) compared, all equal", out)
        plain["rows"][4]["rules"]["K2"] = {"applies": True, "verdict": "FAIL"}
        rc, out = self.run_tool("against", self.file(plain, "plain.json"), ref)
        self.assertEqual(rc, 1, out)
        self.assertIn("CHECK FAIL M5 K2 plain applies=True FAIL; reference applies=True PASS", out)

    def test_bad_arguments(self):
        # the tool's own usage text (exit 2 alone would also be Python's for a missing script)
        for args in (("baseline", BASELINE), ("compare", BASELINE, BASELINE)):
            rc, out = self.run_tool(*args)
            self.assertEqual(rc, 2, out)
            self.assertIn("matrix_compare.py baseline BASELINE_JSON MATRIX_JSON", out)


if __name__ == "__main__":
    unittest.main()
