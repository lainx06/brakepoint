"""T-13a scope 2: `brakepoint grade` (card A1, A2, A4). Stand-in checkers drive every exit branch; the real checker
judges block L's L1 copy and the planted edit and cut copies of the reference matrix run."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import t13a_common as C  # noqa: E402


def quiet(fn, *a, **k):
    """fn's result with its printed output kept (never printed into the test runner's lines)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        r = fn(*a, **k)
    return r, out.getvalue(), err.getvalue()


def junit_cells(path):
    """{(row, rule): cell} read back from a junit.xml as CI tools read it: failure FAIL, error INCONCLUSIVE, skipped
    does not apply, none of them PASS; and the cases' system-out texts."""
    root = ET.parse(path).getroot()
    cells, outs = {}, {}
    for case in root.iter("testcase"):
        if case.get("name") == "brakepoint.gate":
            continue
        row, rule = case.get("name").split(" ")[:2]
        kinds = [c.tag for c in case if c.tag in ("failure", "error", "skipped")]
        cells[(row, rule)] = {"failure": "FAIL", "error": "INCONCLUSIVE", "skipped": "does not apply"}.get(
            kinds[0] if kinds else None, "PASS")
        outs[(row, rule)] = case.findtext("system-out")
    return root, cells, outs


def matrix_cells(m):
    return {(r["row"], k): ("does not apply" if v["verdict"] is None else v["verdict"])
            for r in m["rows"] for k, v in r["rules"].items()}


class StandIn(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.run_dir = C.run_folder(self.d)
        self.out = os.path.join(self.d, "out")

    def tearDown(self):
        self.tmp.cleanup()

    def grade(self, cells=None, exit_code=0, said="", write=True, rows=None, record=None, timeout=60, sleep=0,
              matrix_obj=None):
        m = matrix_obj if matrix_obj is not None else (C.matrix(cells) if cells is not None else None)
        chk = C.stand_in(self.d, m, exit_code, said, write, record, sleep)
        return quiet(C.module().grade, self.run_dir, rows, self.out, chk, timeout)

    def all_rules(self, v1, v2=None):
        return {"R1": {k: v1 for k in C.RULES}, "R2": {k: (v1 if v2 is None else v2) for k in C.RULES}}

    def test_exit0_every_applying_cell_pass(self):
        cells = self.all_rules("PASS")
        cells["R2"]["K5"] = None
        code, out, _ = self.grade(cells)
        self.assertEqual(code, 0, "G1: every applying cell PASS gives exit %r, not 0" % code)
        self.assertIn("Exit 0: every one of the 15 applying cells is PASS (1 cells do not apply).", out,
                      "G1: the summary's exit sentence is missing")

    def test_exit1_a_fail_beats_inconclusive(self):
        cells = self.all_rules("INCONCLUSIVE", "PASS")
        cells["R2"]["K4"] = "FAIL"
        code, out, _ = self.grade(cells)
        self.assertEqual(code, 1, "G2: a FAIL cell beside INCONCLUSIVE ones gives exit %r, not 1" % code)
        self.assertIn("Exit 1: 1 of 16 applying cells are FAIL (R2 K4).", out, "G2: the exit sentence is missing")

    def test_exit2_inconclusive_without_fail(self):
        cells = self.all_rules("PASS")
        cells["R1"]["K2"] = "INCONCLUSIVE"
        code, out, _ = self.grade(cells)
        self.assertEqual(code, 2, "G3: an INCONCLUSIVE cell and no FAIL gives exit %r, not 2" % code)
        self.assertIn("Exit 2: no cell is FAIL and 1 of 16 applying cells are INCONCLUSIVE (R1 K2).", out,
                      "G3: the exit sentence is missing")

    def test_exit2_when_no_cell_applies(self):
        code, out, _ = self.grade(self.all_rules(None))
        self.assertEqual(code, 2, "G4: no applying cell gives exit %r, not 2 (nothing judged is never a pass)" % code)
        self.assertIn("so nothing was judged", out, "G4: the exit sentence is missing")

    def test_exit3_checker_exit3_beats_fail(self):
        cells = self.all_rules("INCONCLUSIVE")
        cells["R1"]["K1"] = "FAIL"
        said = "stand-in: check: the run gate refused run x because a record's sha256 does not match its claim"
        code, out, _ = self.grade(cells, exit_code=3, said=said)
        self.assertEqual(code, 3, "G5: the checker's exit 3 gives exit %r, not 3" % code)
        self.assertIn("- " + said, out, "G5: the checker's check: line is not quoted in the summary")
        self.assertIn("Exit 3: the checker exited 3", out, "G5: the exit sentence is missing")

    def test_exit3_cannot_run(self):
        cases = {
            "no matrix.json": dict(cells=self.all_rules("PASS"), write=False),
            "exit 2": dict(cells=self.all_rules("PASS"), exit_code=2),
            "exit 1": dict(cells=self.all_rules("PASS"), exit_code=1),
            "other rows": dict(cells={"R1": {k: "PASS" for k in C.RULES}}),
            "a fifth form": dict(cells={"R1": {k: "PASS" for k in C.RULES},
                                        "R2": dict({k: "PASS" for k in C.RULES}, K3="MAYBE")}),
            "not an object": dict(matrix_obj=["rows"]),
            "rules differ": dict(cells={"R1": {k: "PASS" for k in C.RULES}, "R2": {"K1": "PASS"}}),
            "past the time limit": dict(cells=self.all_rules("PASS"), sleep=5, timeout=1),
        }
        for why, kw in cases.items():
            with self.subTest(why=why):
                for n in os.listdir(self.d):
                    if n == "out":
                        import shutil
                        shutil.rmtree(os.path.join(self.d, n))
                code, out, _ = self.grade(**kw)
                self.assertEqual(code, 3, "G6: %s gives exit %r, not 3" % (why, code))
                self.assertIn("Exit 3: the checker could not give a result", out, "G6: %s: no exit sentence" % why)
                root = ET.parse(os.path.join(self.out, "junit.xml")).getroot()
                gate = [c for c in root.iter("testcase") if c.get("name") == "brakepoint.gate"]
                self.assertEqual(len(gate), 1, "G6: %s: junit.xml has no brakepoint.gate error case" % why)

    def test_exit3_no_checker(self):
        code, out, _ = quiet(C.module().grade, self.run_dir, None, self.out, os.path.join(self.d, "none.py"), 60)
        self.assertEqual(code, 3, "G6n: a missing checker gives exit %r, not 3" % code)
        self.assertIn("is not there", out, "G6n: the summary does not say the checker is missing")

    def test_exit3_bad_arguments(self):
        bp = C.module()
        cases = {"no run": ["grade"], "bad rows": ["grade", self.run_dir, "--rows", "C1,,C2"],
                 "repeated rows": ["grade", self.run_dir, "--rows", "C1,C1"],
                 "no such run": ["grade", os.path.join(self.d, "nothing")], "no command": [],
                 "unknown command": ["hunt"], "out inside the run": ["grade", self.run_dir, "--out",
                                                                     os.path.join(self.run_dir, "o")]}
        for why, argv in cases.items():
            with self.subTest(why=why):
                code, _, err = quiet(bp.main, argv)
                self.assertEqual(code, 3, "G7: %s gives exit %r, not 3" % (why, code))
                self.assertIn("brakepoint: ", err, "G7: %s: no message" % why)
        self.assertFalse(os.path.exists(os.path.join(self.run_dir, "o")), "G7: a folder was made in the run")

    def test_out_must_be_new_or_empty(self):
        os.makedirs(self.out)
        with open(os.path.join(self.out, "x"), "w") as f:
            f.write("x")
        with self.assertRaises(C.module().Usage, msg="G7o: a non-empty output folder is not refused"):
            quiet(C.module().grade, self.run_dir, None, self.out, C.stand_in(self.d, C.matrix(self.all_rules("PASS"))))

    def test_junit_form(self):
        cells = self.all_rules("PASS")
        cells["R1"].update(K1="FAIL", K2="INCONCLUSIVE", K3=None)
        cells["R2"].update(K4="FAIL")
        code, _, _ = self.grade(cells)
        self.assertEqual(code, 1, "G8: exit %r, not 1" % code)
        root, got, outs = junit_cells(os.path.join(self.out, "junit.xml"))
        want = {(r, k): ("does not apply" if v is None else v) for r, ks in cells.items() for k, v in ks.items()}
        self.assertEqual(got, want, "G8: junit.xml's cells are not the checker's")
        self.assertEqual(outs, {k: "the checker's cell: %s" % v for k, v in want.items()},
                         "G8: a case's system-out is not the checker's cell")
        self.assertEqual((root.get("tests"), root.get("failures"), root.get("errors"), root.get("skipped")),
                         ("16", "2", "1", "1"), "G8: junit.xml's counts")
        names = sorted(c.get("name") for c in root.iter("testcase"))
        self.assertIn("R1 K1 No contact", names, "G8: a case is not named row, rule and the rule's title")

    def test_summary_every_cell_and_gate_line(self):
        cells = self.all_rules("PASS", "INCONCLUSIVE")
        code, out, _ = self.grade(cells)
        with open(os.path.join(self.out, "summary.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(out.split("brakepoint: wrote")[0], text, "G9: the printed summary is not summary.md")
        self.assertIn("| R1 | c | f1.scn | none | %s |" % " | ".join(["PASS"] * 8), text, "G9: R1's cells")
        self.assertIn("| R2 | c | f1.scn | none | %s |" % " | ".join(["INCONCLUSIVE"] * 8), text, "G9: R2's cells")
        self.assertIn(C.module().GATE_LINE, text, "G9: the gate line is missing")
        self.assertTrue(text.rstrip("\n").endswith(C.module().GATE_LINE), "G9: the gate line is not last")
        self.assertTrue(os.path.isfile(os.path.join(self.out, "checker", "matrix.json")),
                        "G9: the checker's own files are not in checker/")

    def test_checker_name_line(self):
        cells = self.all_rules("PASS")
        named = C.matrix(cells)
        unnamed = C.matrix(cells)
        del unnamed["checker"]
        for why, m, want in (("named", named, "(its matrix.json names it stand-in), exit 0."),
                             ("unnamed", unnamed, "(its matrix.json gives no name), exit 0.")):
            with self.subTest(why=why):
                if os.path.isdir(self.out):
                    shutil.rmtree(self.out)
                code, out, _ = self.grade(matrix_obj=m)
                self.assertEqual(code, 0, "G15: %s: exit %r" % (why, code))
                self.assertIn(want, out, "G15: %s: the checker line is not %r" % (why, want))

    def test_default_rows_are_the_simd_sections(self):
        rec = os.path.join(self.d, "rec.json")
        code, _, _ = self.grade(self.all_rules("PASS"), record=rec)
        with open(rec) as f:
            r = json.load(f)
        self.assertEqual(code, 0, "G10: exit %r" % code)
        self.assertEqual(r["argv"][r["argv"].index("--rows") + 1], "R1,R2", "G10: the rows named are not the log's")

    def test_committed_copy_is_remade(self):
        import shutil
        shutil.rmtree(self.run_dir)
        self.run_dir = C.run_folder(self.d, log_name="serial-log.txt")
        with open(os.path.join(self.run_dir, "serial-log.txt"), "rb") as f:
            before = f.read()
        rec = os.path.join(self.d, "rec.json")
        code, out, _ = self.grade(self.all_rules("PASS"), record=rec)
        with open(rec) as f:
            r = json.load(f)
        self.assertEqual(code, 0, "G11: exit %r" % code)
        self.assertEqual(os.path.basename(r["run"]), os.path.basename(self.run_dir), "G11: the folder name changed")
        self.assertNotEqual(os.path.realpath(r["run"]), os.path.realpath(self.run_dir), "G11: the copy itself judged")
        self.assertEqual(r["files"], ["serial.log"], "G11: the remade folder holds %r" % r["files"])
        self.assertEqual(sorted(os.listdir(self.run_dir)), ["serial-log.txt"], "G11: the committed copy changed")
        with open(os.path.join(self.run_dir, "serial-log.txt"), "rb") as f:
            self.assertEqual(f.read(), before, "G11: the committed copy's bytes changed")
        self.assertIn("is a committed copy (serial-log.txt, no serial.log)", out, "G11: the summary does not say so")

    def test_checker_environment_and_bytecode(self):
        rec = os.path.join(self.d, "rec.json")
        self.grade(self.all_rules("PASS"), record=rec)
        with open(rec) as f:
            r = json.load(f)
        self.assertEqual(r["B"], 1, "G13: the checker runs without -B")
        self.assertEqual(r["I"], 1, "G13: the checker runs without -I")
        self.assertEqual([e for e in r["env"] if e not in ("PATH", "HOME", "LANG", "TMPDIR", "PWD", "SHLVL", "_",
                                                           "LC_CTYPE")], [],
                         "G13: the checker's environment holds %r" % r["env"])
        self.assertEqual(r["argv"][:2], ["matrix", os.path.abspath(self.run_dir)], "G13: the checker's argv")

    def test_wrapper_gives_children_B(self):
        bp = C.module()
        with tempfile.TemporaryDirectory() as tmp:
            w = bp.wrapper(tmp)
            code = ("import subprocess, sys; print(sys.flags.dont_write_bytecode, subprocess.run([sys.executable, '-I',"
                    " '-c', 'import sys; print(sys.flags.dont_write_bytecode)'], capture_output=True, text=True)"
                    ".stdout.strip())")
            p = subprocess.run([w, "-I", "-c", code], capture_output=True, text=True, timeout=60,
                               stdin=subprocess.DEVNULL)
        self.assertEqual(p.stdout.split(), ["1", "1"], "G13w: the wrapper or its child lacks -B: %r" % p.stdout)

    def test_cells_shown_as_written(self):
        cells = self.all_rules("PASS")
        cells["R1"]["K7"] = None
        self.grade(cells)
        with open(os.path.join(self.out, "summary.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertIn("| PASS | PASS | PASS | PASS | PASS | PASS | does not apply | PASS |", text,
                      "G9n: a null verdict is not shown as \"does not apply\"")


class RealChecker(unittest.TestCase):
    """A1 and A2 with this tree's checker (bp.CHECKER)."""
    longMessage = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_a1_l1_copy(self):
        out = os.path.join(self.d, "out")
        code, text, _ = quiet(C.module().grade, C.L1, C.L1_ROWS, out)
        self.assertEqual(code, 1, "A1: grade on L1's copy gives exit %r, not 1" % code)
        _, got, _ = junit_cells(os.path.join(out, "junit.xml"))
        ref = C.copy_run(C.L1, self.d, serial_as="serial.log")
        rc, m = C.checker_direct(ref, C.L1_ROWS, os.path.join(self.d, "direct"))
        self.assertEqual(rc, 0, "A1: the checker run directly exits %r" % rc)
        self.assertEqual(got, matrix_cells(m), "A1: junit.xml's cells are not the checker's matrix.json cells")
        fails = sorted(k for k, v in got.items() if v == "FAIL")
        self.assertEqual(sorted({r for r, _ in fails}), ["C3", "C7", "I1", "I2"], "A1: FAIL rows %r" % fails)
        with open(os.path.join(out, "checker", "matrix.json"), encoding="utf-8") as f:
            self.assertEqual(matrix_cells(json.load(f)), matrix_cells(m), "A1: checker/matrix.json differs")

    def test_a2_planted_edit_and_cut(self):
        for kind, plant, want in (("edit", C.plant_edit, 3), ("cut", C.plant_cut, 2)):
            with self.subTest(kind=kind):
                base = os.path.join(self.d, kind)
                run = C.copy_run(C.REFERENCE, base)
                plant(run)
                out = os.path.join(base, "out")
                code, text, _ = quiet(C.module().grade, run, C.REFERENCE_ROWS, out)
                self.assertEqual(code, want, "A2: the planted %s copy gives exit %r, not %d" % (kind, code, want))
                _, got, _ = junit_cells(os.path.join(out, "junit.xml"))
                self.assertEqual(set(got.values()), {"INCONCLUSIVE"}, "A2: %s: cells %r" % (kind, set(got.values())))
                self.assertEqual(len(got), 40, "A2: %s: %d cells, not 40" % (kind, len(got)))

    def test_shell_entry(self):
        out = os.path.join(self.d, "out")
        env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}
        p = subprocess.run([os.path.join(C.REPO, "brakepoint"), "grade", C.L1, "--rows", ",".join(C.L1_ROWS),
                            "--out", out], capture_output=True, text=True, env=env, timeout=1800,
                           stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 1, "G14: ./brakepoint grade exits %r, not 1" % p.returncode)
        p = subprocess.run([os.path.join(C.REPO, "brakepoint"), "grade"], capture_output=True, text=True, env=env,
                           timeout=60, stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 3, "G14: ./brakepoint grade without a run exits %r, not 3" % p.returncode)


if __name__ == "__main__":
    unittest.main()
