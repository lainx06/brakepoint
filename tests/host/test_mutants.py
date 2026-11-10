"""T-01b scope 6: the mutant list and its patch files agree (m1-m5 from T-01, m6-m7 from T-01b); every patch applies
to a copy of target/ and changes only target/motor/sim_motor.c; `make target MUTANT=...` reads each patch from its
own card's folder; qemu-run.sh accepts the target-test-m1..m7 suites and refuses others. The reviewed T06/T08 patch
applies to target/ (it is applied in its own commit after the red runs)."""

import glob
import os
import re
import subprocess
import tempfile
import unittest

import test_qemu_run as tq
from scratch_repo import REPO, ScratchRepo, kv

FOLDERS = {"MUTANTS_T01": "docs/evidence/T-01/mutants", "MUTANTS_T01B": "docs/evidence/T-01b/mutants"}


def makefile_lists():
    with open(os.path.join(REPO, "Makefile"), encoding="utf-8") as f:
        text = f.read()
    return {name: re.search(r"(?m)^%s\s*:=\s*(.*)$" % name, text).group(1).split() for name in FOLDERS}


class TestMutantFiles(unittest.TestCase):
    def test_lists_and_patch_files_agree(self):
        lists = makefile_lists()
        self.assertEqual(lists["MUTANTS_T01"], ["m1", "m2", "m3", "m4", "m5"])
        self.assertEqual(lists["MUTANTS_T01B"], ["m6", "m7"])
        for name, folder in FOLDERS.items():
            found = sorted(os.path.basename(p)[:-len(".patch")]
                           for p in glob.glob(os.path.join(REPO, folder, "m*.patch")))
            self.assertEqual(found, lists[name], folder)

    def test_each_patch_applies_and_touches_only_sim_motor(self):
        for name, folder in FOLDERS.items():
            for m in makefile_lists()[name]:
                with self.subTest(mutant=m):
                    path = os.path.join(REPO, folder, m + ".patch")
                    with open(path, encoding="utf-8") as f:
                        text = f.read()
                    self.assertTrue(text.startswith(m + ": "), "first line names the mutant")
                    self.assertEqual(re.findall(r"(?m)^\+\+\+ (\S+)", text), ["b/target/motor/sim_motor.c"])
                    with tempfile.TemporaryDirectory() as d:
                        subprocess.run(["cp", "-a", os.path.join(REPO, "target"), d], check=True)
                        with open(path, "rb") as f:
                            p = subprocess.run(["patch", "-p1", "--batch", "--forward", "--dry-run", "-d", d],
                                               stdin=f, capture_output=True, text=True, timeout=30)
                        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_reviewed_t06_t08_patch_applies_to_target(self):
        path = os.path.join(REPO, "docs", "evidence", "T-01b", "motor_test-T06-T08.patch")
        with open(path, encoding="utf-8") as f:
            self.assertEqual(re.findall(r"(?m)^\+\+\+ (\S+)", f.read()), ["b/target/tests/motor_test.c"])
        # Before plan §4 step 9 the patch applies; after it, it is applied (reverses cleanly). Exactly one holds.
        forward = subprocess.run(["git", "-C", REPO, "apply", "--check", path], capture_output=True, text=True)
        reverse = subprocess.run(["git", "-C", REPO, "apply", "--check", "-R", path], capture_output=True, text=True)
        self.assertEqual(sorted([forward.returncode == 0, reverse.returncode == 0]), [False, True],
                         forward.stderr + reverse.stderr)


class TestMakefileReadsTheRightFolder(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_t01b_mutant_comes_from_the_t01b_folder(self):
        m1 = self.r.read("docs/evidence/T-01/mutants/m1.patch")
        self.r.write("docs/evidence/T-01/mutants/m6.patch", m1.replace("m1: ", "m6: ", 1))   # wrong folder
        self.r.git("add", "-A")
        self.r.commit("m6 in the wrong folder")
        rc, out = self.r.make("target", "MUTANT=m6")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("missing or empty docs/evidence/T-01b/mutants/m6.patch", out)
        self.r.write("docs/evidence/T-01b/mutants/m6.patch", m1.replace("m1: ", "m6: ", 1))
        self.r.git("add", "-A")
        self.r.commit("m6 in its folder")
        rc, out = self.r.make("target", "MUTANT=m6")
        self.assertEqual(rc, 0, out)
        self.assertEqual(kv(self.r.stamp())["mutant"], "m6")

    def test_unknown_mutant_is_refused(self):
        rc, out = self.r.make("target", "MUTANT=m8")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("MUTANT must be one of: m1 m2 m3 m4 m5 m6 m7", out)


class TestQemuRunMutantSuites(tq.QemuRunTestCase):
    def test_m6_and_m7_suites_run_with_a_matching_manifest(self):
        for m in ("m6", "m7"):
            with self.subTest(mutant=m):
                self.s.write_manifest(profile="tests", mutant=m)
                rc, out, ev = self.s.run(suite="target-test-" + m)
                self.assertEqual(rc, 0, out)
                self.assertEqual(self.s.read_kv(os.path.join(ev, "env.txt"))["mutant"], m)

    def test_other_mutant_suites_are_refused(self):
        for m in ("m0", "m8"):
            with self.subTest(mutant=m):
                self.s.write_manifest(profile="tests", mutant=m)
                rc, out, _ = self.s.run(suite="target-test-" + m)
                self.assertEqual(rc, 1, out)
                self.assertIn("unknown mutant suite target-test-%s (m1..m7)" % m, out)


if __name__ == "__main__":
    unittest.main()
