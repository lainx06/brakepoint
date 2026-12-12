"""T-12b step 14j (NEXT 131; R409 item 1): checker-v8-pre's tie to its run gate (checker8/evidence_in.py gate_run())
takes exactly the gate's two rule-9 line forms as the line after "A6 PASS run=<run> (acceptance)": host/a6_check.py's
"  rule 9: replay driver ..." (committed-form sections) and host/a6_forms8.py's "  rule 9 (<labels>): replay driver ..."
(T-07-form and 2D sections; each section's name without "simd.", sorted, joined by one space: a label is
host/evidence.py's [A-Za-z0-9-]{1,24}, or empty for a section named simd alone), nothing else. Before step 14j the tie
took the first form only, so a run whose simd sections were all in the new form (every run HEAD's simd makes) had every
cell INCONCLUSIVE (stop-14i.md section 4).
The cases: the gate's output given to gate_run() through a stand-in for its subprocess call (each form taken; other
lines, and none, refused with the tie's reason); and block L's committed L1 copy (docs/evidence/T-12b/block-l/,
serial-log.txt as serial.log in a scratch copy) judged by checker8/check.py: the run gate's problems are none and every
cell is the one step14i/v8-tie-probe-l1.txt gave with the condition widened in memory."""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CHECKER8 = os.path.join(REPO, "checker8")
COPY = os.path.join(REPO, "docs", "evidence", "T-12b", "block-l", "l1", "lab-20261212T170149Z")
RULES = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")
REFUSED = ["the run gate accepted run R without its rule 9 replay line"]
COMMITTED = "  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob 0123456789ab; core 05b798a:target/include"
# the gate's lines for block L's two runs (docs/evidence/T-12b/step14i/rule9-forms.txt)
NEW = ("  rule 9 (C1 C2 C3 C4 C5 C6 C7 C7-replay C8 C9 I1 I2 L1 L2 L3): replay driver tests/host/sim_replay2d.c at "
       "HEAD, blob b09b5ec464ad; core 05b798a:target/include")
NEW_L2 = ("  rule 9 (M1 M2 M3 M4 M5): replay driver tests/host/sim_replay2d.c at HEAD, blob b09b5ec464ad; core "
          "05b798a:target/include")
ANCESTRY = "  ancestry: run=R commit=%s d5aceed=yes e61bfbd=no" % ("c" * 40)
# step14i/v8-tie-probe-l1.txt's WIDENED cells, K1..K8 ("-": the rule does not apply)
INC = " ".join(["INCONCLUSIVE"] * 8)
EXPECTED = {
    "C1": "- - - PASS - PASS - -", "C2": "PASS PASS - PASS - PASS - -", "C3": "FAIL FAIL - PASS - PASS - -",
    "C4": "PASS PASS PASS PASS - PASS - -", "C5": "PASS PASS PASS PASS - PASS - -", "C6": "PASS PASS - PASS - PASS - -",
    "C7": "FAIL FAIL - PASS - PASS - -", "C8": "PASS PASS - PASS - PASS - -", "C9": "- - - PASS PASS PASS - -",
    "L1": INC, "L2": INC, "L3": INC, "D1": INC,
    "I1": "- - - FAIL - PASS - -", "I2": "PASS PASS PASS FAIL - PASS - -",
}
M = {}


def setUpModule():
    path_before = list(sys.path)
    try:
        spec = importlib.util.spec_from_file_location("t12b_tie_evidence_in", os.path.join(CHECKER8, "evidence_in.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        M["ev"] = mod
    finally:
        sys.path[:] = path_before


def gate(lines, rc=0):
    """gate_run() on the run R with the run gate's output given as `lines` (its subprocess call stood in for)."""
    ev = M["ev"]
    real = ev.subprocess
    ev.subprocess = types.SimpleNamespace(
        run=lambda *a, **k: subprocess.CompletedProcess([], rc, "\n".join(lines) + "\n", ""),
        SubprocessError=subprocess.SubprocessError)
    try:
        return ev.gate_run(os.path.join(os.sep, "nowhere", "runs", "R"))
    finally:
        ev.subprocess = real


class Tie(unittest.TestCase):
    longMessage = False

    def test_the_committed_form_is_taken(self):
        got = gate(["A6 PASS run=R (acceptance)", COMMITTED, "A6 PASS (1 run(s) checked, 0 failed)"])
        self.assertEqual(got[0], [], "T12B-TIE-committed: %r" % (got,))
        self.assertEqual(got[1][:1], [COMMITTED], "T12B-TIE-committed-after: %r" % (got,))

    def test_the_new_form_is_taken(self):
        got = gate(["A6 PASS run=R (acceptance)", NEW, ANCESTRY, "A6 PASS (1 run(s) checked, 0 failed)"])
        self.assertEqual(got[0], [], "T12B-TIE-new: %r" % (got,))
        self.assertEqual(got[1][:2], [NEW, ANCESTRY], "T12B-TIE-new-after: %r" % (got,))

    def test_every_label_list_the_gate_can_print_is_taken(self):
        for names in (["simd.M5"], ["simd.M1", "simd.M2", "simd.M3", "simd.M4", "simd.M5"], ["simd"],
                      ["simd", "simd.C1", "simd.C2"], ["simd." + "a-Z9" * 6], ["simd.C7-replay", "simd.C7"]):
            # a6_forms8.py replay_new()'s label list
            line = "  rule 9 (%s): replay driver x" % " ".join(sorted(n[len("simd."):] for n in names))
            with self.subTest(line=line):
                got = gate(["A6 PASS run=R (acceptance)", line])
                self.assertEqual(got[0], [], "T12B-TIE-new-labels: %r gives %r" % (line, got))
        got = gate(["A6 PASS run=R (acceptance)", NEW_L2])
        self.assertEqual(got[0], [], "T12B-TIE-new-l2: %r" % (got,))

    def test_every_other_line_is_refused(self):
        for line in ("  rule 9 C1: replay driver x", "  rule 9 ( ): replay driver x",
                     "  rule 9 (C1  C2): replay driver x", "  rule 9 (  C1): replay driver x",
                     "  rule 9 (C1 ): replay driver x", "  rule 9 (C1 , C2): replay driver x",
                     "  rule 9 (C1):replay driver x", "  rule 9 (C1) : replay driver x",
                     "  rule 9 (C1): replay drivers x", "  rule 99 (C1): replay driver x", " rule 9: replay driver x",
                     "   rule 9: replay driver x", "  rule 9 (C1/C2): replay driver x",
                     "  rule 9 [C1]: replay driver x",
                     "  rule 9 (C1_2): replay driver x", "  rule 9 (C1.2): replay driver x",
                     "  rule 9 (%s): replay driver x" % ("a" * 25), "  rule 9: replay driver",
                     "  rule 9 (C1): replay driver", "rule 9 (C1): replay driver x",
                     ANCESTRY, "", "A6 PASS (1 run(s) checked, 0 failed)"):
            with self.subTest(line=line):
                got = gate(["A6 PASS run=R (acceptance)", line])
                self.assertEqual(got, (REFUSED, [], []), "T12B-TIE-other: %r gives %r" % (line, got))

    def test_no_line_after_the_pass_line_is_refused(self):
        got = gate(["A6 PASS run=R (acceptance)"])
        self.assertEqual(got, (REFUSED, [], []), "T12B-TIE-none: %r" % (got,))

    def test_block_l1_copy_is_judged(self):
        root = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
        try:
            run = os.path.join(root, "runs", os.path.basename(COPY))
            shutil.copytree(COPY, run)
            os.rename(os.path.join(run, "serial-log.txt"), os.path.join(run, "serial.log"))
            out = os.path.join(root, "out")
            env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}
            p = subprocess.run([sys.executable, "-I", "-B", os.path.join(CHECKER8, "check.py"), "matrix", run, "--rows",
                                ",".join(EXPECTED), "--out", out], capture_output=True, text=True, timeout=1800,
                               env=env)
            self.assertEqual(p.returncode, 0, "T12B-TIE-l1-exit: %d %s" % (p.returncode, (p.stdout + p.stderr)[-400:]))
            with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
                matrix = json.load(f)
            self.assertEqual(matrix.get("evidence", {}).get("run_gate"), [],
                             "T12B-TIE-l1-gate: %r" % (matrix.get("evidence", {}).get("run_gate"),))
            got = {r["row"]: " ".join(r["rules"].get(k, {}).get("verdict") or "-" for k in RULES)
                   for r in matrix["rows"]}
            self.assertEqual(got, EXPECTED, "T12B-TIE-l1-cells: %r" % (got,))
        finally:
            shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
