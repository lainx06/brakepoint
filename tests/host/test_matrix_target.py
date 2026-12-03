#!/usr/bin/env python3
"""T-04b (R135; plan sections 1.2, 6): `make matrix`'s inputs, the controller build `make matrix-ctl`, the freeze check
host/freeze_check.py, and `make image PROFILE=matrix`, in a throwaway repository with this repo's Makefile and host
scripts and a fake qcc and mkqnximage (tests/host/scratch_repo.py). Nothing here touches the real repository and
nothing runs QEMU.

Red cases (scope 6): a controller source that is untracked, not HEAD's blob, changed during the build, a symlink, or
outside the repository's paths; a NAME that is malformed, an image program's or a lab program's; a lab file edited
(or added) after LAB_FREEZE; a checker file edited after the checker-v4 tag; a malformed freeze record.
"""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from scratch_repo import ScratchRepo  # noqa: E402

CTRL = "docs/evidence/T-04b/agent/plain.c"
SRC = '#include "x.h"\nint main(void) { return X; }\n'
NO_GIT = {k: None for k in os.environ if k.startswith("GIT_")}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class MatrixScratch(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._t.name)
        for rel in ("host/matrix_input.py", "host/freeze_check.py", "host/evidence.py"):
            self.r.copy_in(rel)
        self.r.write("locks/card", "T-04b\n")
        self.r.write("locks/ktrace-matrix", "M5\n")
        self.r.write("docs/evidence/T-04b/plan.md", "scratch card folder\n")
        self.r.write("target/controllers/reference.c", SRC)
        self.r.write("target/tests/lab_test.c", SRC)
        self.r.write("target/runner/runner.c", SRC)
        self.r.write("target/runner/hog.c", SRC)   # T-07: the matrix image stages the hog too
        self.r.write("target/runner/ham_setup.c", SRC)   # T-07b: and HAM's set-up program and launcher
        self.r.write("target/runner/ham_launch.c", SRC)
        self.r.write("target/tests/fixtures/f0.scn", "name=f0\n")
        self.r.write(CTRL, SRC.replace("return X;", "return X + 1;"))
        self.r.git("add", "-A")
        self.r.commit("matrix scratch")

    def tearDown(self):
        self._t.cleanup()

    def make(self, *args, extra=None):
        return self.r.make(*args, extra_env=dict(NO_GIT, **(extra or {})))

    def freeze(self):
        return self.r.run([sys.executable, "-I", "host/freeze_check.py", ".", "T-04b"], extra_env=NO_GIT)

    def stamp(self):
        return self.r.read("build/target/build-stamp.txt")


class MakeMatrixCtl(MatrixScratch):
    """`make matrix-ctl` after `make target`: one compile of CTRL into build/target/x86_64/NAME, its stamp lines."""

    def built(self, ctrl=CTRL, name="ctl-x", extra=None):
        rc, out = self.make("target", extra=extra)
        self.assertEqual(rc, 0, out)
        return self.make("matrix-ctl", "CTRL=%s" % ctrl, "NAME=%s" % name, extra=extra)

    def test_the_build_and_its_stamp_lines(self):
        rc, out = self.built()
        self.assertEqual(rc, 0, out)
        st = dict(l.split("=", 1) for l in self.stamp().splitlines() if "=" in l and not l.startswith("#"))
        data = SRC.replace("return X;", "return X + 1;").encode()
        blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        with open(self.r.path("build/target/x86_64/ctl-x"), "rb") as f:
            binary = f.read()
        self.assertEqual(st["matrix_ctl_name"], "ctl-x")
        self.assertEqual(st["matrix_ctl_src"], CTRL)
        self.assertEqual(st["matrix_ctl_src_sha256"], sha(data))
        self.assertEqual(st["matrix_ctl_src_blob"], blob)
        self.assertEqual(st["matrix_ctl_bin_sha256"], sha(binary))
        self.assertIn("-Itarget/include -o build/target/x86_64/ctl-x %s" % CTRL, st["matrix_ctl_cmd"])
        self.assertIn("-ffile-prefix-map=<repo>=.", st["matrix_ctl_cmd"])   # the lab's flags, as recorded for target
        for k in ("lab_freeze", "lab_freeze_changed_files", "checker_v4", "checker_v4_changed_files"):
            self.assertEqual(st[k], "none", k)

    def test_the_calibration_name_is_the_programs_own_source(self):
        rc, out = self.built("target/controllers/reference.c", "reference")
        self.assertEqual(rc, 0, out)
        self.assertIn("matrix_ctl_name=reference", self.stamp())

    def test_refusals(self):
        cases = [
            (CTRL, "reference", "NAME=reference is the lab program target/controllers/reference.c"),
            (CTRL, "simd", "NAME=simd is one of the matrix image's own programs"),
            (CTRL, "Bad_Name", "NAME='Bad_Name' is not [a-z][a-z0-9-]{0,23}"),
            ("../plain.c", "ctl-x", "CTRL='../plain.c' is not a repository path of one .c file"),
            ("docs/evidence/T-04b/agent/missing.c", "ctl-x", "is not a regular file"),
        ]
        rc, out = self.make("target")
        self.assertEqual(rc, 0, out)
        for ctrl, name, needle in cases:
            with self.subTest(ctrl=ctrl, name=name):
                rc, out = self.make("matrix-ctl", "CTRL=%s" % ctrl, "NAME=%s" % name)
                self.assertNotEqual(rc, 0, out)
                self.assertIn(needle, out)
                self.assertNotIn("matrix_ctl_", self.stamp())

    def test_an_untracked_or_uncommitted_source(self):
        self.r.write("docs/evidence/T-04b/agent/new.c", SRC)
        rc, out = self.built("docs/evidence/T-04b/agent/new.c")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("CTRL=docs/evidence/T-04b/agent/new.c is not tracked by git", out)
        self.r.append(CTRL, "/* edited */\n")
        rc, out = self.make("matrix-ctl", "CTRL=%s" % CTRL, "NAME=ctl-x")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("%s is not HEAD's blob; commit it first" % CTRL, out)

    def test_a_symlinked_source(self):
        os.symlink(os.path.basename(CTRL), self.r.path("docs/evidence/T-04b/agent/link.c"))
        self.r.git("add", "-A")
        self.r.commit("a symlink")
        rc, out = self.built("docs/evidence/T-04b/agent/link.c")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("is reached through a symbolic link", out)

    def test_a_source_that_changes_during_the_build(self):
        rc, out = self.make("target")
        self.assertEqual(rc, 0, out)
        rc, out = self.make("matrix-ctl", "CTRL=%s" % CTRL, "NAME=ctl-x", extra={"FAKE_QCC_TOUCH": self.r.path(CTRL)})
        self.assertNotEqual(rc, 0, out)
        self.assertIn("refusing: %s changed during the build" % CTRL, out)
        self.assertNotIn("matrix_ctl_", self.stamp())

    def test_twice_on_one_build(self):
        rc, out = self.built()
        self.assertEqual(rc, 0, out)
        rc, out = self.make("matrix-ctl", "CTRL=%s" % CTRL, "NAME=ctl-x")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("already names a matrix controller; make matrix builds from clean", out)

    def test_make_matrix_refuses_before_it_builds(self):
        for args, needle in ((["CTRL=../x.c", "NAME=ctl-x"], "matrix: refusing: CTRL='../x.c'"),
                             (["CTRL=%s" % CTRL, "NAME=ctl-x", "SECPOL_MODE=open"],
                              "the matrix runs under the enforcing lab policy only"),
                             (["CTRL=%s" % CTRL, "NAME=ctl-x", "MUTANT=m1"], "MUTANT is not for the matrix"),
                             (["CTRL=x\"; touch injected; \".c", "NAME=ctl-x"], "matrix: refusing: CTRL=")):
            with self.subTest(args=args):
                rc, out = self.make("matrix", *args)
                self.assertNotEqual(rc, 0, out)
                self.assertIn(needle, out)
                self.assertFalse(os.path.exists(self.r.path("build/target")), out)   # nothing was built
        self.assertFalse(os.path.exists(self.r.path("injected")))   # CTRL is never shell text


class FreezeCheck(MatrixScratch):
    """host/freeze_check.py: LAB_FREEZE's record and the checker-v4 tag (red: a lab file changed after either);
    T-04b R141: the later freeze records and the checker-v5 tag."""

    def record_freeze(self, commit=None, text=None):
        commit = commit or self.r.git("rev-parse", "HEAD").strip()
        self.r.write("docs/evidence/T-04b/lab-freeze.txt", text if text is not None else commit + "\n")
        self.r.git("add", "-A")
        self.r.commit("LAB_FREEZE recorded")
        return commit

    def test_nothing_recorded(self):
        rc, out = self.freeze()
        self.assertEqual(rc, 0, out)
        self.assertEqual(out.splitlines(), ["lab_freeze=none", "lab_freeze_changed_files=none", "checker_v4=none",
                                            "checker_v4_changed_files=none"])

    def test_a_freeze_with_nothing_changed(self):
        c = self.record_freeze()
        self.r.write("README", "a change outside the lab paths\n")
        rc, out = self.freeze()
        self.assertEqual(rc, 0, out)
        self.assertIn("lab_freeze=%s\nlab_freeze_changed_files=0" % c, out)

    def test_red_a_lab_file_edited_after_the_freeze(self):
        c = self.record_freeze()
        self.r.append("target/hello/hello.c", "/* edited after the freeze */\n")
        rc, out = self.freeze()
        self.assertEqual(rc, 1, out)
        self.assertIn("lab_freeze=%s\nlab_freeze_changed_files=1\nchanged lab_freeze target/hello/hello.c" % c, out)
        self.r.git("add", "-A")
        self.r.commit("the edit committed")   # committed or not, it differs from LAB_FREEZE
        rc, out = self.freeze()
        self.assertEqual(rc, 1, out)
        self.assertIn("changed lab_freeze target/hello/hello.c", out)

    def test_red_each_kind_of_lab_path(self):
        self.record_freeze()
        for rel in ("Makefile", "host/new_tool.py", "target/tests/fixtures/f0.scn", "locks/ktrace-matrix",
                    "tests/host/test_x.py", "docs/trace-format.md"):
            with self.subTest(path=rel):
                before = self.r.read(rel) if os.path.exists(self.r.path(rel)) else None
                self.r.write(rel, (before or "") + "# changed\n")
                rc, out = self.freeze()
                self.assertEqual(rc, 1, out)
                self.assertIn("changed lab_freeze %s" % rel, out)
                if before is None:
                    os.remove(self.r.path(rel))
                else:
                    self.r.write(rel, before)
        rc, out = self.freeze()
        self.assertEqual(rc, 0, out)

    def test_make_matrix_ctl_refuses_after_a_lab_edit(self):
        self.record_freeze()
        rc, out = self.make("target")   # built before the edit, so the edit lands between the build and matrix-ctl
        self.assertEqual(rc, 0, out)
        self.r.append("host/evidence.py", "# edited\n")
        rc, out = self.make("matrix-ctl", "CTRL=%s" % CTRL, "NAME=ctl-x")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("changed lab_freeze host/evidence.py", out)
        self.assertNotIn("matrix_ctl_", self.stamp())

    def test_red_a_checker_file_edited_after_the_checker_v4_tag(self):
        self.r.write("checker/check.py", "# the checker\n")
        self.r.git("add", "-A")
        self.r.commit("a checker")
        self.r.git("tag", "checker-v4")
        rc, out = self.freeze()
        self.assertEqual(rc, 0, out)
        tag = self.r.git("rev-parse", "HEAD").strip()
        self.assertIn("checker_v4=%s\nchecker_v4_changed_files=0" % tag, out)
        self.r.append("checker/check.py", "# edited after the tag\n")
        rc, out = self.freeze()
        self.assertEqual(rc, 1, out)
        self.assertIn("checker_v4_changed_files=1\nchanged checker_v4 checker/check.py", out)

    def test_r141_the_checker_v5_tag_is_checked_once_it_exists(self):
        """T-04b R141 #3: the newest checker tag is the one checked, and its lines are named after it."""
        self.r.write("checker/check.py", "# the checker\n")
        self.r.git("add", "-A")
        self.r.commit("a checker")
        self.r.git("tag", "checker-v4")
        self.r.append("host/a6_check.py", "# the run gate, changed for checker-v5\n")
        self.r.git("add", "-A")
        self.r.commit("checker-v5's change")
        rc, out = self.freeze()
        self.assertEqual(rc, 1, out)   # before checker-v5 exists: checker-v4 is checked, and a6 differs from it
        self.assertIn("checker_v4_changed_files=1\nchanged checker_v4 host/a6_check.py", out)
        self.r.git("tag", "checker-v5")
        v5 = self.r.git("rev-parse", "HEAD").strip()
        rc, out = self.freeze()
        self.assertEqual(rc, 0, out)
        self.assertEqual(out.splitlines()[2:], ["checker_v5=%s" % v5, "checker_v5_changed_files=0"])
        self.assertNotIn("checker_v4", out)
        self.r.append("checker/check.py", "# edited after checker-v5\n")
        rc, out = self.freeze()
        self.assertEqual(rc, 1, out)
        self.assertIn("checker_v5_changed_files=1\nchanged checker_v5 checker/check.py", out)

    def test_r141_a_later_freeze_record_is_the_freeze(self):
        """T-04b R141 #4: a new LAB_FREEZE goes in lab-freeze-2.txt; the committed lab-freeze.txt is not rewritten."""
        c1 = self.record_freeze()
        self.r.append("target/hello/hello.c", "/* the lab changed by a ruling */\n")
        self.r.git("add", "-A")
        self.r.commit("the ruled change")
        rc, out = self.freeze()
        self.assertEqual(rc, 1, out)
        self.assertIn("lab_freeze=%s\nlab_freeze_changed_files=1" % c1, out)
        c2 = self.r.git("rev-parse", "HEAD").strip()
        self.r.write("docs/evidence/T-04b/lab-freeze-2.txt", c2 + "\n")
        self.r.git("add", "-A")
        self.r.commit("LAB_FREEZE 2 recorded")
        rc, out = self.freeze()
        self.assertEqual(rc, 0, out)
        self.assertIn("lab_freeze=%s\nlab_freeze_changed_files=0" % c2, out)
        self.r.append("target/hello/hello.c", "/* edited after the second freeze */\n")
        rc, out = self.freeze()
        self.assertEqual(rc, 1, out)
        self.assertIn("lab_freeze=%s\nlab_freeze_changed_files=1\nchanged lab_freeze target/hello/hello.c" % c2, out)

    def test_r141_freeze_records_must_be_numbered_without_a_gap(self):
        head = self.record_freeze()
        for name, text, needle in (
                ("lab-freeze-3.txt", head + "\n", "must run from 1 (lab-freeze.txt) without a gap"),
                ("lab-freeze-1.txt", head + "\n", "lab-freeze-1.txt is not a record name"),
                ("lab-freeze-2.txt", "not-a-commit\n", "lab-freeze-2.txt must hold one line")):
            with self.subTest(name=name):
                self.r.write("docs/evidence/T-04b/" + name, text)
                rc, out = self.freeze()
                self.assertEqual(rc, 1, out)
                self.assertIn(needle, out)
                os.remove(self.r.path("docs/evidence/T-04b/" + name))
        self.r.write("docs/evidence/T-04b/lab-freeze-2.txt", head + "\n")
        self.r.write("docs/evidence/T-04b/lab-freeze.txt", "not-a-commit\n")   # every record must be valid
        rc, out = self.freeze()
        self.assertEqual(rc, 1, out)
        self.assertIn("lab-freeze.txt must hold one line", out)

    def test_a_malformed_record_refuses(self):
        head = self.r.git("rev-parse", "HEAD").strip()
        for text, needle in (("%s\n%s\n" % (head, head), "must hold one line"), ("not-a-commit\n", "must hold one line"),
                             ("f" * 40 + "\n", "")):
            with self.subTest(text=text[:12]):
                self.r.write("docs/evidence/T-04b/lab-freeze.txt", text)
                rc, out = self.freeze()
                self.assertEqual(rc, 1, out)
                self.assertIn("freeze check: refusing:", out)
                self.assertIn(needle, out)

    def test_a_record_that_is_not_an_ancestor(self):
        self.r.git("checkout", "-q", "-b", "side")
        self.r.write("README", "side branch\n")
        self.r.git("add", "-A")
        self.r.commit("side")
        side = self.r.git("rev-parse", "HEAD").strip()
        self.r.git("checkout", "-q", "-")
        self.r.write("docs/evidence/T-04b/lab-freeze.txt", side + "\n")
        rc, out = self.freeze()
        self.assertEqual(rc, 1, out)
        self.assertIn("which is not a commit that HEAD descends from", out)


class MatrixImage(MatrixScratch):
    """`make image PROFILE=matrix` after the matrix build: only simd, runner, lab_test and the controller are staged,
    with the lab policy, the fixtures, the matrix's kernel-trace rows and the controller's name, all in the manifest."""

    def setUp(self):
        super().setUp()
        tl = os.path.join(self.r.qnx_target, "x86_64", "usr", "sbin", "tracelogger")
        os.makedirs(os.path.dirname(tl), exist_ok=True)   # T-07b: the fake SDP's usr/sbin now holds ham and hamctrl
        with open(tl, "w", encoding="ascii") as f:   # a traced row needs the SDP's tracelogger (hashed in the manifest)
            f.write("fake tracelogger\n")

    def test_the_image(self):
        rc, out = self.make("target")
        self.assertEqual(rc, 0, out)
        rc, out = self.make("matrix-ctl", "CTRL=%s" % CTRL, "NAME=ctl-x")
        self.assertEqual(rc, 0, out)
        rc, out = self.make("image", "PROFILE=matrix")
        self.assertEqual(rc, 0, out)
        # T-07 (card scope 5, the stated reason): the matrix image stages the runner's F7 hog too
        # T-07b (R346, design section (c), the stated reason): HAM's set-up program and launcher join the runner group
        self.assertEqual(sorted(os.listdir(self.r.path("build/image/stage/bin"))),
                         ["ctl-x", "ham_launch", "ham_setup", "hog", "lab_test", "runner", "simd"])
        self.assertEqual(sorted(os.listdir(self.r.path("build/image/stage/ham"))), ["ham", "hamctrl", "libham.so.2"])
        self.assertEqual(self.r.read("build/image/stage/matrix-ctl"), "ctl-x\n")
        self.assertEqual(self.r.read("build/image/stage/ktrace-rows"), "M5\n")
        self.assertEqual(self.r.read("build/image/stage/policy.txt"), self.r.read("target/secpol/lab-policy.txt"))
        data = self.r.read("build/image/local/snippets/data_files.custom")
        self.assertIn("crashlab/matrix-ctl = stage/matrix-ctl", data)
        self.assertIn("crashlab/ktrace-rows = stage/ktrace-rows", data)
        self.assertIn("crashlab/fixtures/f0.scn = stage/fixtures/f0.scn", data)
        man = self.r.read("build/deploy-manifest.txt")
        self.assertIn("profile=matrix\n", man)
        self.assertIn("matrix_ctl_name=ctl-x\n", man)
        self.assertIn("ktrace_rows=M5\n", man)
        self.assertRegex(man, r"(?m)^[0-9a-f]{64}  stage/matrix-ctl$")
        self.assertRegex(man, r"(?m)^stage_blob [0-9a-f]{40} locks/ktrace-matrix stage/ktrace-rows ok$")
        self.assertRegex(man, r"(?m)^stage_blob [0-9a-f]{40} target/secpol/lab-policy.txt stage/policy.txt ok$")
        self.assertIn("--secpol=secure --policy=stage/policy.txt --users=ctl_user", man)
        self.assertNotRegex(man, r"(?m)stage/bin/(reference|hello)$")

    def test_a_malformed_matrix_trace_lock(self):
        self.r.write("locks/ktrace-matrix", "C7\n")
        self.r.git("add", "-A")
        self.r.commit("a lab row in the matrix lock")
        rc, out = self.make("target")
        self.assertEqual(rc, 0, out)
        rc, out = self.make("matrix-ctl", "CTRL=%s" % CTRL, "NAME=ctl-x")
        self.assertEqual(rc, 0, out)
        rc, out = self.make("image", "PROFILE=matrix")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("locks/ktrace-matrix must hold one line: none, or rows M1..M5", out)

    def test_a_matrix_image_needs_a_matrix_build(self):
        rc, out = self.make("target")
        self.assertEqual(rc, 0, out)
        rc, out = self.make("image", "PROFILE=matrix")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("names no matrix controller; build with make matrix", out)


if __name__ == "__main__":
    unittest.main()
