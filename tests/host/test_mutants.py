"""T-02 scope 8: the mutant list and its patch files agree (m1-m15 in docs/evidence/T-02/mutants/; m14 from R36, m15
from R39; T-03a card scope 7: m16-m21 in docs/evidence/T-03a/mutants/);
every patch applies to a copy of target/ and changes only simd's sources (target/sim/simd.c or
target/include/sim_core.h; a T-03a patch may instead change target/runner/runner.c);
`make target MUTANT=...` reads each patch from its folder and refuses names outside the list; `make sim` takes only
m1-m15 and `make lab` only m1 and m16-m21; qemu-run.sh accepts the sim-mN and lab-mN suites with a matching manifest.

Ported from T-01b's version (stated reason: the T-01/T-01b patches target target/motor/sim_motor.c, which T-02 no
longer builds, R31b; they stand at their commits). Its check that T-01b's reviewed T06/T08 patch applies to
target/tests/motor_test.c is dropped with that file (its T00-T14 now live in target/tests/sim_test.c, R32 Q7).
"""

import glob
import os
import re
import subprocess
import tempfile
import unittest

import test_qemu_run as tq
from scratch_repo import REPO, ScratchRepo, kv

FOLDER = "docs/evidence/T-02/mutants"
FOLDER_T03A = "docs/evidence/T-03a/mutants"
FOLDER_T03B = "docs/evidence/T-03b/mutants"
T03A = ["m%d" % i for i in range(16, 22)]
T03B = ["m%d" % i for i in range(22, 25)]   # T-03b: m22 (simd.c), m23/m24 (runner.c)
SIMD_SOURCES = {"b/target/sim/simd.c", "b/target/include/sim_core.h"}
RUNNER_SOURCE = {"b/target/runner/runner.c"}


def folder(m):
    if m in T03B:
        return FOLDER_T03B
    return FOLDER_T03A if m in T03A else FOLDER


def makefile_mutants():
    with open(os.path.join(REPO, "Makefile"), encoding="utf-8") as f:
        text = f.read()
    # (T-01d scope 1, the stated reason for "(override )?": every Makefile assignment but the inputs is an override)
    return re.search(r"(?m)^(?:override )?MUTANTS\s*:=\s*(.*)$", text).group(1).split()


class TestMutantFiles(unittest.TestCase):
    def test_list_and_patch_files_agree(self):
        lists = makefile_mutants()
        self.assertEqual(lists, ["m%d" % i for i in range(1, 25)])
        found = sorted((os.path.basename(p)[:-len(".patch")] for f in (FOLDER, FOLDER_T03A, FOLDER_T03B)
                        for p in glob.glob(os.path.join(REPO, f, "*.patch"))), key=lambda m: int(m[1:]))
        self.assertEqual(found, lists)
        self.assertEqual(sorted(os.path.basename(p)[:-len(".patch")]
                                for p in glob.glob(os.path.join(REPO, FOLDER_T03A, "*.patch"))), sorted(T03A))
        self.assertEqual(sorted(os.path.basename(p)[:-len(".patch")]
                                for p in glob.glob(os.path.join(REPO, FOLDER_T03B, "*.patch"))), sorted(T03B))

    def test_each_patch_applies_and_touches_only_simds_sources(self):
        for m in makefile_mutants():
            with self.subTest(mutant=m):
                path = os.path.join(REPO, folder(m), m + ".patch")
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                self.assertTrue(text.startswith(m + ": "), "first line names the mutant")
                touched = re.findall(r"(?m)^\+\+\+ (\S+)", text)
                self.assertEqual(len(touched), 1, touched)
                allowed = SIMD_SOURCES | RUNNER_SOURCE if m in T03A or m in T03B else SIMD_SOURCES
                self.assertTrue(set(touched) <= allowed, touched)
                with tempfile.TemporaryDirectory() as d:
                    subprocess.run(["cp", "-a", os.path.join(REPO, "target"), d], check=True)
                    with open(path, "rb") as f:
                        p = subprocess.run(["patch", "-p1", "--batch", "--forward", "--dry-run", "-d", d],
                                           stdin=f, capture_output=True, text=True, timeout=30)
                    self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_every_patch_changes_something_different(self):
        bodies = {}
        for m in makefile_mutants():
            with open(os.path.join(REPO, folder(m), m + ".patch"), encoding="utf-8") as f:
                body = "".join(l for l in f.read().splitlines(keepends=True)[3:] if l.startswith(("+", "-")))
            self.assertNotIn(body, bodies.values(), m)
            bodies[m] = body


class TestMakefileReadsTheMutantFolder(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_mutant_comes_from_the_t02_folder(self):
        rc, out = self.r.make("target", "MUTANT=m1")
        self.assertEqual(rc, 0, out)
        self.assertEqual(kv(self.r.stamp())["mutant"], "m1")
        rc, out = self.r.make("target", "MUTANT=m2")   # listed, but no patch in the folder
        self.assertNotEqual(rc, 0, out)
        self.assertIn("missing or empty docs/evidence/T-02/mutants/m2.patch", out)

    def test_unknown_mutant_is_refused(self):
        for m in ("m25", "m0", "m01"):   # m22-m24 became lab mutants in T-03b: the unknown example moves to m25
            with self.subTest(mutant=m):
                rc, out = self.r.make("target", "MUTANT=" + m)
                self.assertNotEqual(rc, 0, out)
                self.assertIn("MUTANT must be one of: m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14 m15 m16 m17 m18 "
                              "m19 m20 m21", out)

    def test_lab_mutant_comes_from_the_t03a_folder(self):
        rc, out = self.r.make("target", "MUTANT=m16")   # listed; this scratch repo has no T-03a patches
        self.assertNotEqual(rc, 0, out)
        self.assertIn("missing or empty docs/evidence/T-03a/mutants/m16.patch", out)

    def test_sim_and_lab_take_only_their_own_mutants(self):
        for target, m, needle in (("sim", "m16", "sim takes MUTANT=<m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14 m15>"),
                                  ("lab", "m2", "lab takes MUTANT=<m1 m16 m17 m18 m19 m20 m21 m22 m23 m24>")):
            with self.subTest(target=target, mutant=m):
                rc, out = self.r.make(target, "MUTANT=" + m)
                self.assertNotEqual(rc, 0, out)
                self.assertIn(needle, out)


class TestQemuRunMutantSuites(tq.QemuRunTestCase):
    def test_new_mutant_suites_run_with_a_matching_manifest(self):
        for m in ("m11", "m12"):
            with self.subTest(mutant=m):
                self.s.write_manifest(profile="sim", mutant=m)
                rc, out, ev = self.s.run(suite="sim-" + m)
                self.assertEqual(rc, 0, out)
                self.assertEqual(self.s.read_kv(os.path.join(ev, "env.txt"))["mutant"], m)

    def test_lab_mutant_suites_run_with_a_matching_manifest(self):
        for m in ("m1", "m16", "m21"):
            with self.subTest(mutant=m):
                self.s.write_manifest(profile="lab", mutant=m)
                rc, out, ev = self.s.run(suite="lab-" + m)
                self.assertEqual(rc, 0, out)
                self.assertEqual(self.s.read_kv(os.path.join(ev, "env.txt"))["mutant"], m)

    def test_unknown_lab_and_sim_mutant_suites_are_refused(self):
        for suite, m, needle in (("lab-m2", "m2", "unknown mutant suite lab-m2 (m1, m16..m24)"),
                                 ("lab-m25", "m25", "unknown mutant suite lab-m25"),
                                 ("sim-m16", "m16", "unknown mutant suite sim-m16 (m1..m15)")):
            with self.subTest(suite=suite):
                self.s.write_manifest(profile=suite.split("-")[0], mutant=m)
                rc, out, _ = self.s.run(suite=suite)
                self.assertEqual(rc, 1, out)
                self.assertIn(needle, out)

    def test_old_target_test_mutant_suites_are_refused(self):
        self.s.write_manifest(profile="tests", mutant="m6")
        rc, out, _ = self.s.run(suite="target-test-m6")
        self.assertEqual(rc, 1, out)
        self.assertIn("unknown suite target-test-m6", out)


if __name__ == "__main__":
    unittest.main()
