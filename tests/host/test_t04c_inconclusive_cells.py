#!/usr/bin/env python3
"""T-04c, found while making the red-case record of milestone 3 (plan.md 12.4): a cell the checker could not judge is
(applies None, verdict INCONCLUSIVE). host/run_report.py and host/verify_compare.py turned a falsy `applies` into
"does not apply", so such a cell was shown as "does not apply", counted as one, and a row whose only judged rule was
INCONCLUSIVE was counted among the PASS rows of the report's opening lines. The checker's own rule
(checker/report.py cell()) is: "does not apply" exactly when the verdict is None.

Each failure text names "INCONCLUSIVE cell". Scratch files live under build/inconclusive-test/, removed after."""

import json
import os
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(REPO, "build", "inconclusive-test")
V = "docs/evidence/T-04c/verdicts"
T03C = ("docs/evidence/T-03c/runs/lab-20261116T222413Z", V + "/lab-20261116T222413Z",
        "docs/evidence/T-04c/timeline/lab-20261116T222413Z")
T05 = ("docs/evidence/T-05/runs/lab-20261114T043339Z", V + "/lab-20261114T043339Z",
       "docs/evidence/T-04c/reports/lab-20261114T043339Z")


def env():
    e = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    return e


class InconclusiveCells(unittest.TestCase):
    def setUp(self):
        if os.path.isdir(OUT):
            shutil.rmtree(OUT)
        os.makedirs(OUT)
        self.addCleanup(lambda: shutil.rmtree(OUT) if os.path.isdir(OUT) else None)

    def test_red_the_report_shows_an_inconclusive_cell_and_does_not_count_it_as_pass(self):
        vd = os.path.join(OUT, "verdicts")
        shutil.copytree(os.path.join(REPO, T03C[1]), vd)
        p = os.path.join(vd, "C1.json")
        with open(p, encoding="utf-8") as f:
            rj = json.load(f)
        k4 = [r for r in rj["rules"] if r["rule"] == "K4"][0]
        self.assertEqual((k4["applies"], k4["verdict"]), (True, "PASS"))
        k4["applies"], k4["verdict"] = None, "INCONCLUSIVE"
        with open(p, "w", encoding="utf-8") as f:
            json.dump(rj, f)
        out = os.path.join(OUT, "report")
        r = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "host", "run_report.py"), "--run", T03C[0],
                            "--verdicts", os.path.relpath(vd, REPO), "--subjects", "docs/evidence/T-04c/subjects.json",
                            "--checker-tag", "checker-v6", "--out", os.path.relpath(out, REPO), "--timeline",
                            T03C[2]], capture_output=True, text=True, env=env(), timeout=900, cwd="/")
        self.assertEqual(r.returncode, 0, "INCONCLUSIVE cell: the report was not made: " + r.stdout + r.stderr)
        with open(os.path.join(out, "report.md"), encoding="utf-8") as f:
            md = f.read()
        self.assertTrue("\n- K4 Progress: **INCONCLUSIVE**. The checker: " in md,
                        "INCONCLUSIVE cell: C1's K4 is not shown as INCONCLUSIVE")
        self.assertTrue("\nINCONCLUSIVE in 1 of 11: C1 (`reference`, " in md,
                        "INCONCLUSIVE cell: the opening does not list C1 as INCONCLUSIVE")
        self.assertTrue("\nPASS in the other 6 of 11: " in md, "INCONCLUSIVE cell: C1 was counted as a PASS row")
        self.assertTrue("- Matches the owner-approved baseline: no (K4: the baseline has PASS, this row "
                        "INCONCLUSIVE).\n" in md, "INCONCLUSIVE cell: the comparison's words")

    def test_red_verify_compare_counts_and_names_an_inconclusive_cell(self):
        new = os.path.join(OUT, "matrix.json")
        with open(os.path.join(REPO, T05[1], "matrix.json"), encoding="utf-8") as f:
            m = json.load(f)
        m["rows"][0]["rules"]["K4"] = {"applies": None, "verdict": "INCONCLUSIVE"}
        with open(new, "w", encoding="utf-8") as f:
            json.dump(m, f)
        r = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "host", "verify_compare.py"), T05[0],
                            "C6,C7", new, T05[1], T05[2] + "/report.json", "checker-v6"], cwd=REPO,
                           capture_output=True, text=True, env=env(), timeout=300)
        self.assertEqual(r.returncode, 1, "INCONCLUSIVE cell: " + r.stdout)
        self.assertTrue("  INCONCLUSIVE 1  (does not apply 4)  " in r.stdout,
                        "INCONCLUSIVE cell: not counted as INCONCLUSIVE: " + r.stdout)
        self.assertTrue("[C6 K4: committed PASS, here INCONCLUSIVE]" in r.stdout,
                        "INCONCLUSIVE cell: the difference's words: " + r.stdout)


if __name__ == "__main__":
    unittest.main()
