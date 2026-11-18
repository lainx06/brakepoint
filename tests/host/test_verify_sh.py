#!/usr/bin/env python3
"""T-04c R152, R153 (plan.md section 3): ./verify.sh, the evidence-only mode, on committed evidence.

Each case runs verify.sh as a plain shell would, with a cleared environment (PATH=/usr/bin:/bin, a test HOME and a
test TMPDIR, no QNX variable), on a one-line run list naming T-05's two-row run (the fastest listed run):
- the committed run: one line with a6 PASS, verdicts EQUAL, replay SAME; exit 0; the plain-English summary;
- the red case (card A5): a copy of that run with one plant-trace byte changed (a velocity digit of C7's TRACE line
  of cycle 400), and a copy of its report naming the copy: replay DIFFERENT, exit 1; the unchanged copy: replay SAME;
- the full-mode case: a QNX environment and no flag gives exit 2 and the message; with --evidence-only it runs;
- writes nothing: in a scratch clone, every file (.git included) has the same bytes before and after, and the test
  TMPDIR is empty after;
- bad arguments exit 2; the summary has no claim word and no "tick".
Scratch folders live under build/verify-test/ and are removed after each test."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(REPO, "build", "verify-test")
RUN = "docs/evidence/T-05/runs/lab-20261114T043339Z"
ID = "lab-20261114T043339Z"
LINE = "%s C6,C7 docs/evidence/T-04c/verdicts/%s docs/evidence/T-04c/reports/%s" % (RUN, ID, ID)
# CLAUDE.md "Honesty" and CONTEXT section 4 (the same list as test_t04c_report.py)
CLAIM_WORDS = ("safe", "safely", "safety", "secure", "securely", "guaranteed", "guarantee", "certified", "certify",
               "real-time", "realtime", "proven", "verified", "compliant", "tamper-proof", "signed")
NEW_FILES = ("verify.sh", "host/verify_compare.py", "docs/verify-runs.txt")


def fresh(name):
    p = os.path.join(OUT, name)
    assert p.startswith(OUT + os.sep)
    if os.path.isdir(p):
        shutil.rmtree(p)
    os.makedirs(p)
    return p


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


class VerifySh(unittest.TestCase):
    def setUp(self):
        self.addCleanup(lambda: shutil.rmtree(OUT) if os.path.isdir(OUT) else None)
        self.home, self.tmp = fresh("home"), fresh("tmp")

    def env(self, **extra):
        e = {"PATH": "/usr/bin:/bin", "HOME": self.home, "TMPDIR": self.tmp}
        e.update(extra)
        return e

    def verify(self, args, root=REPO, **extra):
        p = subprocess.run(["bash", os.path.join(root, "verify.sh")] + args, cwd=root, env=self.env(**extra),
                           capture_output=True, text=True, timeout=1800, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout + p.stderr

    def runs(self, *lines):
        p = os.path.join(fresh("list"), "runs.txt")
        write(p, "# a test run list\n" + "".join(l + "\n" for l in lines))
        return p

    def assert_tmp_empty(self):
        self.assertEqual(os.listdir(self.tmp), [], "R152: verify.sh left files in its TMPDIR")

    def test_a_committed_run_gives_same_and_exit_0(self):
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(LINE)])
        self.assertEqual(rc, 0, out)
        line = [l for l in out.splitlines() if l.startswith(ID + "  ")]
        self.assertEqual(len(line), 1, out)
        self.assertRegex(line[0], r"^%s  a6 PASS  rows 2  PASS \d+  FAIL 2  INCONCLUSIVE 0  \(does not apply \d+\)  "
                                  r"trace sha256 [0-9a-f]{64}  matrix\.json bytes same  verdicts EQUAL  replay SAME$"
                         % ID)
        with open(os.path.join(REPO, RUN, "serial.log"), "rb") as f:
            self.assertIn("trace sha256 %s " % hashlib.sha256(f.read()).hexdigest(), line[0])
        self.assertIn("verify.sh, evidence-only: 1 committed run(s) were checked again on this computer, without QNX.",
                      out)
        self.assertIn("every replay gave the SAME plant trace", " ".join(out.split()))
        self.assert_tmp_empty()

    def copied(self, change):
        """A copy of the T-05 run under build/verify-test/red/runs/, and a copy of its report naming the copy."""
        base = fresh("red")
        run = os.path.join(base, "runs", ID)
        shutil.copytree(os.path.join(REPO, RUN), run)
        if change:
            p = os.path.join(run, "serial.log")
            with open(p, "rb") as f:
                text = f.read().decode("latin-1")
            i = re.search(r"=== CRASHLAB BEGIN simd\.C7\r?\n", text).start()   # not simd.C7-replay (a CRLF log)
            m = re.compile(r"\nTRACE 400 (-?\d+) (-?\d+) ").search(text, i)
            x = m.start(2)
            self.assertLess(x, text.index("=== CRASHLAB END simd.C7 ", i))
            text = text[:x] + ("1" if text[x] != "1" else "2") + text[x + 1:]
            with open(p, "wb") as f:
                f.write(text.encode("latin-1"))
        rdir = os.path.join(base, "report")
        os.makedirs(rdir)
        with open(os.path.join(REPO, "docs/evidence/T-04c/reports", ID, "report.json"), encoding="utf-8") as f:
            rep = json.load(f)
        rep["run"]["folder"] = os.path.relpath(run, REPO)
        if change:
            with open(os.path.join(run, "serial.log"), "rb") as f:
                rep["evidence"]["serial_log_sha256"] = hashlib.sha256(f.read()).hexdigest()
        write(os.path.join(rdir, "report.json"), json.dumps(rep))
        return "%s C6,C7 docs/evidence/T-04c/verdicts/%s %s" % (os.path.relpath(run, REPO), ID,
                                                              os.path.relpath(rdir, REPO))

    def test_red_one_changed_plant_trace_byte_gives_different_and_a_nonzero_exit(self):
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(self.copied(change=True))])
        self.assertNotEqual(rc, 0, out)
        self.assertEqual(rc, 1, out)
        line = [l for l in out.splitlines() if l.startswith(ID + "  ")]
        self.assertEqual(len(line), 1, out)
        self.assertTrue(line[0].endswith("  replay DIFFERENT"), line[0])
        self.assertIn("1 of 1 run(s) differ from the committed evidence:", out)
        self.assertIn("its replay gave a DIFFERENT plant trace", out)
        self.assert_tmp_empty()

    def test_the_unchanged_copy_gives_same(self):
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(self.copied(change=False))])
        line = [l for l in out.splitlines() if l.startswith(ID + "  ")]
        self.assertEqual(len(line), 1, out)
        self.assertTrue(line[0].endswith("  replay SAME"), line[0])
        self.assertIn("  verdicts EQUAL  ", line[0])
        self.assertEqual(rc, 0, out)

    def test_the_full_mode_is_not_built(self):
        rc, out = self.verify([], QNX_HOST="/nonexistent/host", QNX_TARGET="/nonexistent/target")
        self.assertEqual(rc, 2, out)
        self.assertEqual(out.strip(), "verify.sh: the full mode (booting QEMU) is not built yet; run ./verify.sh "
                                      "--evidence-only")
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(LINE)], QNX_HOST="/nonexistent/host",
                              QNX_TARGET="/nonexistent/target")
        self.assertEqual(rc, 0, out)

    def test_without_a_qnx_environment_no_flag_is_the_evidence_only_mode(self):
        rc, out = self.verify(["--runs", self.runs(LINE)])
        self.assertEqual(rc, 0, out)
        self.assertIn("verify.sh, evidence-only: 1 committed run(s)", out)

    def test_bad_arguments(self):
        for args in (["--evidence"], ["--runs"], ["--runs", os.path.join(OUT, "none.txt")]):
            rc, out = self.verify(args)
            self.assertEqual(rc, 2, "%s: %s" % (args, out))
        rc, out = self.verify(["--runs", self.runs("docs/evidence/T-05/runs/none C6 x y")])
        self.assertEqual(rc, 2, out)
        self.assertIn("bad line", out)
        rc, out = self.verify(["--help"])
        self.assertEqual(rc, 0, out)
        self.assertTrue(out.startswith("usage: ./verify.sh --evidence-only [--runs FILE]"), out)

    def test_writes_nothing(self):
        """A scratch clone (git clone --shared, tags included), with this tree's verify.sh files copied in when they
        differ from HEAD: every file's bytes, .git included, are the same after a run, and TMPDIR is empty."""
        scratch = os.path.join(fresh("clone"), "repo")
        genv = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "clone", "--quiet", "--shared", REPO, scratch], check=True, env=genv,
                       capture_output=True, timeout=600)
        for rel in NEW_FILES:
            shutil.copy2(os.path.join(REPO, rel), os.path.join(scratch, rel))

        def snapshot():
            out = {}
            for d, dirs, files in os.walk(scratch):
                for n in dirs + files:
                    p = os.path.join(d, n)
                    if os.path.islink(p) or not os.path.isfile(p):
                        out[os.path.relpath(p, scratch)] = "dir" if os.path.isdir(p) else os.readlink(p)
                    else:
                        with open(p, "rb") as f:
                            out[os.path.relpath(p, scratch)] = hashlib.sha256(f.read()).hexdigest()
            return out
        before = snapshot()
        self.assertGreater(len(before), 1000)
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(LINE)], root=scratch)
        self.assertEqual(rc, 0, out)
        after = snapshot()
        self.assertEqual(sorted(set(after) - set(before)), [], "R152: files written into the checkout")
        self.assertEqual([p for p in before if before[p] != after.get(p)], [], "R152: files changed in the checkout")
        self.assert_tmp_empty()

    def test_the_summary_words(self):
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(LINE)])
        self.assertEqual(rc, 0, out)
        summary = out.split("\n\n", 1)[1]
        low = summary.lower()
        for w in CLAIM_WORDS:
            self.assertIsNone(re.search(r"(?<![a-z-])%s(?![a-z-])" % re.escape(w), low), "claim word %r" % w)
        self.assertIsNone(re.search(r"(?i)\bticks?\b", out), "R153: 'tick' in verify.sh's output")
        self.assertTrue(summary.startswith("verify.sh, evidence-only: "), summary)
        self.assertIn("in emulation, under the assumptions in each run's report; nothing was run on QNX here.",
                      " ".join(summary.split()))


if __name__ == "__main__":
    unittest.main()
