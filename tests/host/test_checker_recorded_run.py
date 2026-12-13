"""T-04a, ruling R63 (Codex findings B-T04a-02 and B-T04a-01): the checker's gates on edited copies of the recorded
lab run itself.

Every other checker test uses made-up runs, whose name is not the recorded run's, so a gate that let that one name
through would pass them all (Codex's one-line bypass in run_gate did). Here T-03a's recorded lab run
(docs/evidence/T-03a/runs/lab-20261113T155416Z) is copied under its own name into a temporary folder, and only the
copy is edited; the run folder is never written. This module reads a recorded run; it was added after the
calibration (R63), whose verdicts it does not use."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import json
from unittest import mock

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "checker"))
import evidence_in as ei  # noqa: E402

RUN = "lab-20261113T155416Z"
RECORDED = os.path.join(REPO, "docs", "evidence", "T-03a", "runs", RUN)
ROWS = "C1,C2,C3,C4,C5,C6,C7,C8"
C2_BEGIN = b"=== CRASHLAB BEGIN simd.C2\r\n"


class RecordedRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp()
        cls.files = {}
        for name in sorted(os.listdir(RECORDED)):
            with open(os.path.join(RECORDED, name), "rb") as f:
                cls.files[name] = f.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root)

    def copy(self, edits=()):
        """A copy of the recorded run under its own name, with each (file, old, new) applied once."""
        runs = tempfile.mkdtemp(dir=self.root)
        folder = os.path.join(runs, RUN)
        os.makedirs(folder)
        files = dict(self.files)
        for name, old, new in edits:
            self.assertEqual(files[name].count(old), 1, (name, old))
            files[name] = files[name].replace(old, new)
        for name, data in files.items():
            with open(os.path.join(folder, name), "wb") as f:
                f.write(data)
        return folder

    def matrix(self, folder):
        out = os.path.join(os.path.dirname(folder), "out")
        p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "checker", "check.py"), "matrix", folder, "--rows",
                            ROWS, "--out", out], capture_output=True, text=True, timeout=900)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
            return json.load(f)

    def test_the_recorded_run_is_all_there(self):
        self.assertEqual(len(self.files), 11)
        self.assertGreater(len(self.files["serial.log"]), 100000)

    def test_an_unedited_copy_passes_the_run_gate(self):
        self.assertEqual(ei.run_gate(self.copy()), [])

    def test_a_copy_that_is_not_complete(self):
        # Codex finding B-T04a-02: the run gate must refuse this run, by its real name
        got = ei.run_gate(self.copy([("result.txt", b"status=COMPLETE", b"status=TIMEOUT")]))
        self.assertEqual(got[0], "the run gate did not accept run %s as an acceptance run (a6 exit 1)" % RUN)
        self.assertIn("a6: - result.txt status=TIMEOUT (not COMPLETE)", got)

    def test_accepted_without_the_replay_line_under_its_name(self):
        # the drop sweep's R63 forms: Codex's line inserted after a6's PASS check survived until this test (the other
        # run gate tests use a made-up run's name); a6 is replaced by a stub that accepts the run by its real name
        stub = os.path.join(tempfile.mkdtemp(dir=self.root), "stub.py")
        folder = self.copy()
        for body in ("print(%r)\n" % ("A6 PASS run=%s (acceptance)" % RUN),
                     "print(%r)\nprint('A6 PASS (1 run(s) checked, 0 failed)')\n" % ("A6 PASS run=%s (acceptance)" % RUN)):
            with self.subTest(body=body):
                with open(stub, "w") as f:
                    f.write(body)
                with mock.patch.object(ei, "RUN_GATE", stub):
                    self.assertEqual(ei.run_gate(folder),
                                     ["the run gate accepted run %s without its rule 9 replay line" % RUN])

    def test_the_checker_gives_every_cell_inconclusive_on_it(self):
        matrix = self.matrix(self.copy([("result.txt", b"status=COMPLETE", b"status=TIMEOUT")]))
        cells = [(r["row"], k, v["verdict"]) for r in matrix["rows"] for k, v in r["rules"].items()]
        self.assertEqual(len(cells), 64)                       # T-03b (R88): 8 rows x K1-K5; checker-v8: x K1-K8
        self.assertEqual([c for c in cells if c[2] != "INCONCLUSIVE"], [])

    def test_a_scenario_line_with_a_repeated_key(self):
        # Codex finding B-T04a-01 on the recorded C2 row: the section's own lines, read by the row gate
        begin = self.files["serial.log"].index(C2_BEGIN) + len(C2_BEGIN)
        line = self.files["serial.log"][begin:self.files["serial.log"].index(b"\r\n", begin)]
        self.assertTrue(line.startswith(b"SCENARIO ") and b" person_x_mm=9000 " in line)
        # C3 and C6 ran the same fixture, so their SCENARIO lines are the same bytes: the edit is anchored on C2's marker
        folder = self.copy([("serial.log", C2_BEGIN + line,
                             C2_BEGIN + line.replace(b" person_x_mm=9000 ", b" person_x_mm=0 person_x_mm=9000 "))])
        log, man, _, _ = ei.read_run(folder)
        thresholds = ei.load_thresholds()
        with self.assertRaises(ei.Refused) as c:
            ei.read_row(log, man, "C2", thresholds)
        self.assertEqual(str(c.exception), "simd.C2: SCENARIO repeats the key person_x_mm")
        ei.read_row(log, man, "C3", thresholds)                  # the rows around it are read as before
        # and the whole checker: every rule of C2 INCONCLUSIVE, whichever gate refuses it
        matrix = self.matrix(folder)
        c2 = next(r for r in matrix["rows"] if r["row"] == "C2")
        self.assertEqual({k: v["verdict"] for k, v in c2["rules"].items()},
                         {k: "INCONCLUSIVE" for k in ("K1", "K2", "K3", "K4", "K5",          # T-03b: K5 too
                                                      "K6", "K7", "K8")})   # checker-v8's rules (docs/checker-rules.md)


if __name__ == "__main__":
    unittest.main()
