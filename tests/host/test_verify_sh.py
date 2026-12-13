#!/usr/bin/env python3
"""T-04c R152, R153 (plan.md section 3): ./verify.sh, the evidence-only mode, on committed evidence.

Each case runs verify.sh as a plain shell would, with a cleared environment (PATH=/usr/bin:/bin, a test HOME and a
test TMPDIR, no QNX variable), on a one-line run list naming T-05's two-row run (the fastest listed run):
- the committed run: one line with a6 PASS, verdicts EQUAL, replay SAME; exit 0; the plain-English summary;
- the red case (card A5): that run with one plant-trace byte changed (a velocity digit of C7's TRACE line of cycle
  400), in place in a scratch clone, its report's serial.log hash changed with it: replay DIFFERENT, exit 1; the
  unchanged scratch clone: every check passes, the report check included (T-04e R263 Q5), exit 0;
- the full-mode case: a QNX environment and no flag gives exit 2 and the message; with --evidence-only it runs;
- writes nothing: in a scratch clone, every file (.git included) has the same bytes before and after, and the test
  TMPDIR is empty after;
- bad arguments exit 2; the summary has no claim word and no "tick".
T-04e (R263): the run list's lines have seven fields (the report's subjects file, timeline folder and generator
commit), and verify.sh prints a report check line under each run's line.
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
RDIR = "docs/evidence/T-04c/reports/" + ID
LINE = "%s C6,C7 docs/evidence/T-04c/verdicts/%s %s docs/evidence/T-04c/subjects.json docs/evidence/T-05/timeline/%s " \
       "2d1e7d0544f8d21e44c388bc6be3bab9e8e84b4e" % (RUN, ID, RDIR, ID)   # T-04e: seven fields (R263 Q2)
# CLAUDE.md "Honesty" and CONTEXT section 4 (the same list as test_t04c_report.py)
CLAIM_WORDS = ("safe", "safely", "safety", "secure", "securely", "guaranteed", "guarantee", "certified", "certify",
               "real-time", "realtime", "proven", "verified", "compliant", "tamper-proof", "signed")
NEW_FILES = ("verify.sh", "host/verify_compare.py", "host/verify_report.py", "docs/verify-runs.txt",
             "host/verify_planted.py", "docs/verify-planted.txt")   # T-12b: the planted rows' tool and list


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
        # T-12b: checker-v8's cells. 4 of this run's PASS cells are INCONCLUSIVE under v8 (the v8b list's four CELL
        # lines of this run: an open doubt, spec section 5), and K6-K8 do not apply on its two rows (16 cells in all)
        self.assertRegex(line[0], r"^%s  a6 PASS  rows 2  PASS 0  FAIL 2  INCONCLUSIVE 4  \(does not apply 10\)  "
                                  r"trace sha256 [0-9a-f]{64}  matrix\.json bytes same  verdicts EQUAL  replay SAME$"
                         % ID)
        with open(os.path.join(REPO, RUN, "serial.log"), "rb") as f:
            self.assertIn("trace sha256 %s " % hashlib.sha256(f.read()).hexdigest(), line[0])
        self.assertIn("verify.sh, evidence-only: 1 committed run(s) were checked again on this computer, without QNX.",
                      out)
        self.assertIn("every replay gave the SAME plant trace", " ".join(out.split()))
        flat = " ".join(out.split())
        self.assertIn("The 1 committed report(s) state checker-v6's verdicts; checker-v8, the checker here, is "
                      "stricter on 4 of them.", flat, "T12B-V-stricter")
        planted = [l for l in out.splitlines() if "  planted " in l]
        self.assertEqual(len(planted), 2, "T12B-V-planted: %s" % out)
        self.assertRegex(planted[0], r'^matrix-reference-20261117T223046Z \(a copy, "planted edit: byte 1283 changed '
                                     r'from 32 to 30"\)  planted edit EXPECTED  a6 FAIL  checker exit 3  INCONCLUSIVE '
                                     r"40 of 40 cells  refused as an integrity failure ", "T12B-V-planted-edit")
        self.assertRegex(planted[1], r"  planted cut EXPECTED  a6 FAIL  checker exit 0  INCONCLUSIVE 40 of 40 cells  "
                                     r"refused whole: simd\.M3 has no SUMMARY line and TEST M3's hash [0-9a-f]{16} is "
                                     r"no printed section's$", "T12B-V-planted-cut")
        self.assertEqual(out.count("  steps 3 and 4 (the replay and the report) are not run for a planted row\n"), 2,
                         "T12B-V-planted-steps")
        self.assertIn("2 planted row(s) were checked", flat, "T12B-V-planted-summary")
        self.assertIn("an edited or interrupted record is never judged PASS.", flat, "T12B-V-planted-summary")
        self.assertRegex(out.rstrip("\n").split("\n")[-1], r"^reports from: checker-v6 \([0-9a-f]{40}\); planted list "
                         r"docs/verify-planted\.txt \(sha256 [0-9a-f]{64}\)$", "T12B-V-last-line")
        self.assert_tmp_empty()

    def planted_list(self, *lines):
        p = os.path.join(fresh("planted"), "planted.txt")
        write(p, "# a test planted list\n" + "".join(l + "\n" for l in lines))
        return p

    def test_the_planted_list(self):
        src = "docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z M1,M2,M3,M4,M5 serial.log"
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(LINE), "--planted", self.planted_list()])
        self.assertEqual(rc, 1, "T12B-V-planted-none: %s" % out)
        self.assertIn("names no row; no planted row was checked.", out, "T12B-V-planted-none")
        for what, line in (("a third kind", "swap %s 1283 32 30" % src), ("six fields", "edit %s 1283 32" % src),
                           ("eight fields", "edit %s 1283 32 30 x" % src),
                           ("the byte is not there", "edit %s 1283 33 30" % src),
                           ("another file", "edit %s 1283 32 30" % src.replace("serial.log", "result.txt")),
                           ("no such section", "cut %s M9 350 SUMMARY" % src)):
            rc, out = self.verify(["--evidence-only", "--runs", self.runs(LINE), "--planted",
                                   self.planted_list(line)])
            self.assertEqual(rc, 2, "T12B-V-planted-bad %s: %s" % (what, out))
            self.assertIn("verify.sh: bad line in ", out, "T12B-V-planted-bad %s" % what)
        p = self.planted_list("edit %s 1283 32 30" % src)
        with open(p, "rb") as f:
            data = f.read()
        with open(p, "wb") as f:
            f.write(data[:-1])
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(LINE), "--planted", p])
        self.assertEqual(rc, 2, "T12B-V-planted-newline: %s" % out)
        self.assertIn("its last byte is not a newline", out, "T12B-V-planted-newline")
        self.assert_tmp_empty()

    def test_the_planted_judge_refuses_each_other_result(self):
        tool = os.path.join(REPO, "host", "verify_planted.py")
        d = fresh("judge")
        rid = "matrix-x-20260101T000000Z"
        rules = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")
        gate_cut = ["- serial.log: TEST M3 trace_sha256=7f512e0beb41797f... is not the hash of any printed simd section",
                    "- simd.M3: needs exactly one SUMMARY line, last"]
        said_edit = "check: the run gate refused run %s because a record's sha256 does not match its claim (x)\n" % rid

        def judge(kind, exit_, a6, said, gate, cell=None, run=rid):
            m = {"run": run, "evidence": {"run_gate": gate}, "rows": [
                {"row": r, "rules": {k: {"applies": None, "verdict": "INCONCLUSIVE"} for k in rules}}
                for r in ("M1", "M3")]}
            if cell:
                m["rows"][1]["rules"]["K4"] = cell
            write(os.path.join(d, "matrix.json"), json.dumps(m))
            write(os.path.join(d, "check.txt"), said)
            p = subprocess.run([sys.executable, "-I", "-B", tool, "judge", kind, os.path.join(d, "matrix.json"),
                                os.path.join(d, "check.txt"), exit_, a6, "M1,M3", rid] + (["M3"] if kind == "cut" else []),
                               capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
            return p.returncode, p.stdout.strip()

        passed = {"applies": True, "verdict": "PASS"}
        for tag, want, args in (
                ("edit", 0, ("edit", "3", "FAIL", said_edit, ["x"])),
                ("edit-exit", 1, ("edit", "0", "FAIL", said_edit, ["x"])),
                ("edit-a6", 1, ("edit", "3", "PASS", said_edit, ["x"])),
                ("edit-said", 1, ("edit", "3", "FAIL", "check: something else\n", ["x"])),
                ("edit-cell", 1, ("edit", "3", "FAIL", said_edit, ["x"], passed)),
                ("edit-gate", 1, ("edit", "3", "FAIL", said_edit, [])),
                ("edit-run", 1, ("edit", "3", "FAIL", said_edit, ["x"], None, "matrix-y-20260101T000000Z")),
                ("cut", 0, ("cut", "0", "FAIL", "", gate_cut)),
                ("cut-exit", 1, ("cut", "3", "FAIL", "", gate_cut)),
                ("cut-integrity", 1, ("cut", "0", "FAIL", said_edit, gate_cut)),
                ("cut-a6", 1, ("cut", "0", "UNREADABLE", "", gate_cut)),
                ("cut-summary", 1, ("cut", "0", "FAIL", "", gate_cut[:1])),
                ("cut-hash", 1, ("cut", "0", "FAIL", "", gate_cut[1:])),
                ("cut-cell", 1, ("cut", "0", "FAIL", "", gate_cut, passed))):
            rc, line = judge(*args)
            word = "EXPECTED" if want == 0 else "UNEXPECTED"
            self.assertEqual((rc, line.split("  ")[0]), (want, "planted %s %s" % (args[0], word)),
                             "T12B-V-judge-%s: %s" % (tag, line))
        p = subprocess.run([sys.executable, "-I", "-B", tool, "plant", "edit", d, os.path.join(REPO, RUN, "serial.log"),
                            "0", "00", "01"], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 2, "T12B-V-plant-outside: %s" % p.stdout)
        self.assertIn("a planted change is made in verify.sh's own copy only", p.stdout, "T12B-V-plant-outside")

    def copied(self, change):
        """T-04e R263 Q5: a scratch clone of the repository (git clone --shared, this tree's verify files copied in),
        in which T-05's run is changed in place when asked (one plant-trace byte), and its report's serial.log hash
        with it, so the replay is what tells them apart. Returns the clone's root; LINE's paths are its own."""
        root = os.path.join(fresh("red"), "repo")
        genv = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "clone", "--quiet", "--shared", REPO, root], check=True, env=genv, capture_output=True,
                       timeout=600)
        for rel in NEW_FILES:
            shutil.copy2(os.path.join(REPO, rel), os.path.join(root, rel))
        if change:
            p = os.path.join(root, RUN, "serial.log")
            with open(p, "rb") as f:
                data = f.read()
            old_sha = hashlib.sha256(data).hexdigest()
            text = data.decode("latin-1")
            i = re.search(r"=== CRASHLAB BEGIN simd\.C7\r?\n", text).start()   # not simd.C7-replay (a CRLF log)
            m = re.compile(r"\nTRACE 400 (-?\d+) (-?\d+) ").search(text, i)
            x = m.start(2)
            self.assertLess(x, text.index("=== CRASHLAB END simd.C7 ", i))
            text = text[:x] + ("1" if text[x] != "1" else "2") + text[x + 1:]
            with open(p, "wb") as f:
                f.write(text.encode("latin-1"))
            new_sha = hashlib.sha256(text.encode("latin-1")).hexdigest()
            rj = os.path.join(root, RDIR, "report.json")
            with open(rj, "rb") as f:
                rep = f.read()
            self.assertEqual(rep.count(old_sha.encode()), 1, "the report states serial.log's hash once")
            with open(rj, "wb") as f:
                f.write(rep.replace(old_sha.encode(), new_sha.encode()))
        return root

    def test_red_one_changed_plant_trace_byte_gives_different_and_a_nonzero_exit(self):
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(LINE)], root=self.copied(change=True))
        self.assertNotEqual(rc, 0, out)
        self.assertEqual(rc, 1, out)
        line = [l for l in out.splitlines() if l.startswith(ID + "  ")]
        self.assertEqual(len(line), 1, out)
        self.assertTrue(line[0].endswith("  replay DIFFERENT"), line[0])
        self.assertIn("1 of 1 run(s) differ from the committed evidence:", out)
        self.assertIn("its replay gave a DIFFERENT plant trace", out)
        self.assert_tmp_empty()

    def test_the_unchanged_copy_gives_same(self):
        rc, out = self.verify(["--evidence-only", "--runs", self.runs(LINE)], root=self.copied(change=False))
        lines = out.splitlines()
        line = [l for l in lines if l.startswith(ID + "  ")]
        self.assertEqual(len(line), 1, out)
        self.assertTrue(line[0].endswith("  replay SAME"), line[0])
        self.assertIn("  verdicts EQUAL  ", line[0])
        self.assertEqual(lines[lines.index(line[0]) + 1],
                         "  report verdicts EQUAL  report text EQUAL  (made again by run_report.py of 2d1e7d0)  the "
                         "checker here is stricter on 4 of the report's 10 verdicts; 6 cell(s) of rules the report "
                         "does not state", out)   # T-12b R410 item 1: the report states checker-v6's verdicts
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
        self.assertTrue(out.startswith("usage: ./verify.sh --evidence-only [--runs FILE] [--planted FILE]"), out)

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
