"""T-12b step 14j (NEXT 131; R409 item 1): checker-v8-pre's tie to its run gate (checker/evidence_in.py gate_run())
takes exactly the gate's two rule-9 line forms as the line after "A6 PASS run=<run> (acceptance)": host/a6_check.py's
"  rule 9: replay driver ..." (committed-form sections) and host/a6_check.py's "  rule 9 (<labels>): replay driver ..."
(T-07-form and 2D sections; each section's name without "simd.", sorted, joined by one space: a label is
host/evidence.py's [A-Za-z0-9-]{1,24}, or empty for a section named simd alone), nothing else. Before step 14j the tie
took the first form only, so a run whose simd sections were all in the new form (every run HEAD's simd makes) had every
cell INCONCLUSIVE (stop-14i.md section 4).
The cases: the gate's output given to gate_run() through a stand-in for its subprocess call (each form taken; other
lines, and none, refused with the tie's reason); and block L's committed L1 copy (docs/evidence/T-12b/block-l/,
serial-log.txt as serial.log in a scratch copy) judged by checker/check.py: the run gate's problems are none and every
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
CHECKER8 = os.path.join(REPO, "checker")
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
# T-12c (R415 item 1; Codex round T-12b-r3, F1): the tie takes the whole line of either form, every field the gate
# prints, each non-empty and in the gate's form. The rest of each form's line after "replay driver ": the driver
# (host/a6_check.py's DRIVER or DRIVER2D; the checker takes any word: it names no file of the lab's tests, R53),
# the first 12 characters of the driver's blob at HEAD, the first 7 of the manifest's git_commit, the core's folder
TAIL = "tests/host/sim_replay.c at HEAD, blob 0123456789ab; core 05b798a:target/include"
TAIL2D = "tests/host/sim_replay2d.c at HEAD, blob b09b5ec464ad; core 05b798a:target/include"
P1, P2 = "  rule 9: replay driver ", "  rule 9 (C1): replay driver "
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
            # a6_check.py replay_new()'s label list
            # T-12c (R415 item 1): the whole line; before R415 these lines ended "replay driver x", which the tie
            # took as a prefix and now refuses (test_r415_an_incomplete_line_is_refused)
            line = "  rule 9 (%s): replay driver %s" % (" ".join(sorted(n[len("simd."):] for n in names)), TAIL2D)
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

    def test_r415_an_incomplete_line_is_refused(self):
        # Codex's own two lines first (T-12b-r3 F1: "a rule-9 line with no replay driver"), then each field the
        # gate prints, left out or not in the gate's form, in both forms
        cases = [("codex", P2), ("codex", P1)]
        for form, head, tail in (("committed", P1, TAIL), ("new", P2, TAIL2D)):
            driver, rest = tail.split(" at HEAD, blob ")
            blob, core = rest.split("; core ")
            self.assertEqual((len(blob), core), (12, "05b798a:target/include"), "T12C-F1-harness: %r" % tail)
            for what, line in (
                    ("the driver alone", head + driver), ("no driver", head + " at HEAD, blob " + rest),
                    ("a driver with a space", head + "tests/host/sim replay.c at HEAD, blob " + rest),
                    ("no at HEAD", head + driver + ", blob " + rest),
                    ("at another commit", head + driver + " at HEAD~1, blob " + rest),
                    ("no blob", head + driver + " at HEAD, blob ; core " + core),
                    ("a blob of 11", head + driver + " at HEAD, blob " + blob[:11] + "; core " + core),
                    ("a blob of 13", head + driver + " at HEAD, blob " + blob + "0; core " + core),
                    ("a blob in capitals", head + driver + " at HEAD, blob " + blob.upper()[:11] + "A; core " + core),
                    ("a blob that is no number", head + driver + " at HEAD, blob " + blob[:11] + "g; core " + core),
                    ("no core", head + driver + " at HEAD, blob " + blob + "; core :target/include"),
                    ("a core of 6", head + driver + " at HEAD, blob " + blob + "; core 05b798:target/include"),
                    ("a core of 8", head + driver + " at HEAD, blob " + blob + "; core 05b798a0:target/include"),
                    ("no core folder", head + driver + " at HEAD, blob " + blob + "; core 05b798a"),
                    ("an empty core folder", head + driver + " at HEAD, blob " + blob + "; core 05b798a:"),
                    ("a core folder with a space", head + driver + " at HEAD, blob " + blob + "; core 05b798a:a b"),
                    ("no core at all", head + driver + " at HEAD, blob " + blob),
                    ("more after the line", head + tail + " x"), ("a space after the line", head + tail + " "),
                    ("the line twice", head + tail + head + tail)):
                cases.append(("%s, %s" % (form, what), line))
        for what, line in cases:
            with self.subTest(case=what, line=line):
                got = gate(["A6 PASS run=R (acceptance)", line, ANCESTRY])
                self.assertEqual(got, (REFUSED, [], []), "T12C-F1-%s: %r gives %r" % (
                    "codex" if what == "codex" else "field", line, got))

    def test_r415_a_label_fault_with_a_whole_tail_is_refused(self):
        # test_every_other_line_is_refused's label and spacing faults, each with its form's whole tail, so that the
        # label's form is still what refuses them (their old lines end "replay driver x": refused twice over now)
        for head in ("  rule 9 C1: replay driver ", "  rule 9 ( ): replay driver ", "  rule 9 (C1  C2): replay driver ",
                     "  rule 9 (  C1): replay driver ", "  rule 9 (C1 ): replay driver ",
                     "  rule 9 (C1 , C2): replay driver ", "  rule 9 (C1):replay driver ",
                     "  rule 9 (C1) : replay driver ", "  rule 9 (C1): replay drivers ", "  rule 99 (C1): replay driver ",
                     " rule 9: replay driver ", "   rule 9: replay driver ", "  rule 9 (C1/C2): replay driver ",
                     "  rule 9 [C1]: replay driver ", "  rule 9 (C1_2): replay driver ", "  rule 9 (C1.2): replay driver ",
                     "  rule 9 (%s): replay driver " % ("a" * 25), "rule 9 (C1): replay driver "):
            line = head + (TAIL2D if "(" in head or "[" in head or " C1:" in head else TAIL)
            with self.subTest(line=line):
                got = gate(["A6 PASS run=R (acceptance)", line])
                self.assertEqual(got, (REFUSED, [], []), "T12C-F1-label: %r gives %r" % (line, got))

    def test_r415_the_whole_lines_are_taken(self):
        for what, line in (("committed", P1 + TAIL), ("new", P2 + TAIL2D), ("block L1", NEW), ("block L2", NEW_L2),
                           ("committed, the constant", COMMITTED)):
            with self.subTest(case=what):
                got = gate(["A6 PASS run=R (acceptance)", line, ANCESTRY])
                self.assertEqual((got[0], got[1][:1]), ([], [line]), "T12C-F1-whole: %r gives %r" % (line, got))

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
