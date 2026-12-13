"""T-13a R418 item 1: `brakepoint explain` (the checker's cell, sentence, report section and cited record lines)."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import t13a_common as C  # noqa: E402

MD = ("# Row R1\n\n## K1 No contact\n\nPASS: held. This rule held in this run.\n\n## K2 Stops within the envelope\n\n"
      "FAIL: the robot braked 0.09 m too late.\n\nEvidence chain:\n1. Rule K2, at tick 3.\n\n## K3 Fault stop\n\n"
      "Does not apply: no fault.\n")


def report(verdict="FAIL", chain=None):
    rules = [{"rule": k, "verdict": "PASS", "sentence": "PASS: held.", "reason": "", "chain": None} for k in C.RULES]
    rules[1].update(verdict=verdict, sentence="FAIL: the robot braked 0.09 m too late.",
                    chain=chain if chain is not None else {"tick": 3, "last_accept": {"tick": 1, "seq": 1},
                                                           "braking_start_tick": 4})
    rules[2].update(verdict=None, sentence="Does not apply: no fault.")
    return json.dumps({"row": "R1", "rules": rules})


def quiet(fn, *a, **k):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        r = fn(*a, **k)
    return r, out.getvalue(), err.getvalue()


class StandIn(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.run = C.run_folder(self.d, rows=("R2",))
        with open(os.path.join(self.run, "serial.log"), "ab") as f:
            f.write(b"=== CRASHLAB BEGIN simd.R1\r\nACCEPT 1 1 2000\r\nTRACE 3 x\r\nTRACE 4 y\r\n"
                    b"=== CRASHLAB END simd.R1\r\n")

    def tearDown(self):
        self.tmp.cleanup()

    def explain(self, rule="K2", row="R1", exit_code=0, rep=None, md=MD, write=True):
        m = C.matrix({"R1": {k: "PASS" for k in C.RULES}})
        extra = {} if rep is False else {"R1.json": rep or report(), "R1.md": md}
        chk = C.stand_in(self.d, m, exit_code, write=write, extra=extra)
        return quiet(C.module().explain, self.run, row, rule, chk, 60)

    def test_cell_sentence_section_lines(self):
        code, out, _ = self.explain()
        self.assertEqual(code, 0, "E1: exit %r, not 0" % code)
        self.assertIn("The checker's cell: FAIL\nThe checker's sentence: FAIL: the robot braked 0.09 m too late.\n",
                      out, "E1: the cell and sentence")
        self.assertIn("## K2 Stops within the envelope\n\nFAIL: the robot braked 0.09 m too late.\n\nEvidence chain:\n"
                      "1. Rule K2, at tick 3.\n\nRecord lines", out, "E1: the report's K2 section, as written")
        self.assertNotIn("## K3", out, "E1: the next section is printed too")
        self.assertIn("- tick 3: TRACE 3 x\n- tick 1: ACCEPT 1 1 2000\n- tick 4: TRACE 4 y", out, "E1: cited lines")

    def test_does_not_apply_and_no_chain(self):
        code, out, _ = self.explain(rule="K3")
        self.assertEqual(code, 0, "E2: exit %r" % code)
        self.assertIn("The checker's cell: does not apply", out, "E2: a null verdict is not \"does not apply\"")
        self.assertIn("- none: the report gives no evidence chain for this rule", out, "E2: no chain")

    def test_exit3_unknown_row_or_rule(self):
        bp = C.module()
        for why, argv, said in (("row not in the run", ["explain", self.run, "R9", "K2"], "has no row R9"),
                                ("rule not in the report", ["explain", self.run, "R1", "K9"], "has no rule K9"),
                                ("not a rule name", ["explain", self.run, "R1", "speed"], "not a rule name"),
                                ("no such run", ["explain", os.path.join(self.d, "x"), "R1", "K2"],
                                 "no such run folder")):
            with self.subTest(why=why):
                chk = C.stand_in(self.d, C.matrix({"R1": {k: "PASS" for k in C.RULES}}),
                                 extra={"R1.json": report(), "R1.md": MD})
                saved, bp.CHECKER = bp.CHECKER, chk
                try:
                    code, _, err = quiet(bp.main, argv)
                finally:
                    bp.CHECKER = saved
                self.assertEqual(code, 3, "E3: %s gives exit %r, not 3" % (why, code))
                self.assertIn(said, err, "E3: %s: the message %r" % (why, err))

    def test_exit3_checker(self):
        code, out, _ = self.explain(exit_code=3)
        self.assertEqual(code, 3, "E4: the checker's exit 3 gives %r, not 3" % code)
        self.assertIn("The checker's cell: FAIL", out, "E4: the cell is not shown")
        with self.assertRaises(C.module().CannotRun, msg="E4: no row report is not refused"):
            self.explain(rep=False)
        with self.assertRaises(C.module().CannotRun, msg="E4: no matrix.json is not refused"):
            self.explain(write=False)


class RealChecker(unittest.TestCase):
    longMessage = False

    def test_l1_c7_k2(self):
        code, out, _ = quiet(C.module().explain, C.L1, "C7", "K2")
        self.assertEqual(code, 0, "EA: explain on L1's copy, C7 K2 exits %r" % code)
        with tempfile.TemporaryDirectory() as tmp:
            run = C.copy_run(C.L1, tmp, serial_as="serial.log")
            rc, _ = C.checker_direct(run, ["C7"], os.path.join(tmp, "out"))
            with open(os.path.join(tmp, "out", "C7.json"), encoding="utf-8") as f:
                k2 = [r for r in json.load(f)["rules"] if r["rule"] == "K2"][0]
            with open(os.path.join(tmp, "out", "C7.md"), encoding="utf-8") as f:
                md = f.read()
        section = C.module().report_section(md, "K2")
        self.assertEqual(k2["verdict"], "FAIL", "EA: the checker's own K2 of C7 is %r" % k2["verdict"])
        self.assertIn("The checker's cell: FAIL\nThe checker's sentence: %s\n" % k2["sentence"], out, "EA: cell")
        self.assertIn("\n".join(section), out, "EA: C7's K2 section is not printed as the report gives it")
        self.assertTrue(section[0].startswith("## K2 ") and len(section) > 3, "EA: section %r" % section[:2])


if __name__ == "__main__":
    unittest.main()
