"""T-02 scope 8: the mutant list and its patch files agree (m1-m15 in docs/evidence/T-02/mutants/; m14 from R36, m15
from R39);
every patch applies to a copy of target/ and changes only simd's sources (target/sim/simd.c or
target/include/sim_core.h);
`make target MUTANT=...` reads each patch from that folder and refuses names outside the list; qemu-run.sh accepts the
sim-mN suites with a matching manifest.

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
SIMD_SOURCES = {"b/target/sim/simd.c", "b/target/include/sim_core.h"}


def makefile_mutants():
    with open(os.path.join(REPO, "Makefile"), encoding="utf-8") as f:
        text = f.read()
    return re.search(r"(?m)^MUTANTS\s*:=\s*(.*)$", text).group(1).split()


class TestMutantFiles(unittest.TestCase):
    def test_list_and_patch_files_agree(self):
        lists = makefile_mutants()
        self.assertEqual(lists, ["m%d" % i for i in range(1, 16)])
        found = sorted((os.path.basename(p)[:-len(".patch")] for p in glob.glob(os.path.join(REPO, FOLDER, "*.patch"))),
                       key=lambda m: int(m[1:]))
        self.assertEqual(found, lists)

    def test_each_patch_applies_and_touches_only_simds_sources(self):
        for m in makefile_mutants():
            with self.subTest(mutant=m):
                path = os.path.join(REPO, FOLDER, m + ".patch")
                with open(path, encoding="utf-8") as f:
                    text = f.read()
                self.assertTrue(text.startswith(m + ": "), "first line names the mutant")
                touched = re.findall(r"(?m)^\+\+\+ (\S+)", text)
                self.assertEqual(len(touched), 1, touched)
                self.assertTrue(set(touched) <= SIMD_SOURCES, touched)
                with tempfile.TemporaryDirectory() as d:
                    subprocess.run(["cp", "-a", os.path.join(REPO, "target"), d], check=True)
                    with open(path, "rb") as f:
                        p = subprocess.run(["patch", "-p1", "--batch", "--forward", "--dry-run", "-d", d],
                                           stdin=f, capture_output=True, text=True, timeout=30)
                    self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_every_patch_changes_something_different(self):
        bodies = {}
        for m in makefile_mutants():
            with open(os.path.join(REPO, FOLDER, m + ".patch"), encoding="utf-8") as f:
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
        for m in ("m16", "m0", "m01"):
            with self.subTest(mutant=m):
                rc, out = self.r.make("target", "MUTANT=" + m)
                self.assertNotEqual(rc, 0, out)
                self.assertIn("MUTANT must be one of: m1 m2 m3 m4 m5 m6 m7 m8 m9 m10 m11 m12 m13 m14 m15", out)


class TestQemuRunMutantSuites(tq.QemuRunTestCase):
    def test_new_mutant_suites_run_with_a_matching_manifest(self):
        for m in ("m11", "m12"):
            with self.subTest(mutant=m):
                self.s.write_manifest(profile="sim", mutant=m)
                rc, out, ev = self.s.run(suite="sim-" + m)
                self.assertEqual(rc, 0, out)
                self.assertEqual(self.s.read_kv(os.path.join(ev, "env.txt"))["mutant"], m)

    def test_old_target_test_mutant_suites_are_refused(self):
        self.s.write_manifest(profile="tests", mutant="m6")
        rc, out, _ = self.s.run(suite="target-test-m6")
        self.assertEqual(rc, 1, out)
        self.assertIn("unknown suite target-test-m6", out)


if __name__ == "__main__":
    unittest.main()
