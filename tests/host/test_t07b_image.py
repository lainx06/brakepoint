"""T-07b M3 (R346, design section (c)): HAM in the lab image, in a scratch repository (tests/host/scratch_repo.py: the
real Makefile and host scripts, a fake qcc and mkqnximage, a fake SDP tree; no QNX).

  HI1  `make image PROFILE=lab` stages HAM's three SDP files in stage/ham/ (each equal to the fake SDP's file), writes
       sdp-target's lines and a sha256 line for each into the manifest, and puts them on the disk as /data/crashlab/ham/;
       it stages target/image/ham.conf as stage/ham.conf, blob-checked against HEAD and hashed (the manifest's line
       equals the committed file's SHA-256), on the disk as /data/crashlab/ham.conf.
  HI2  a HAM file that the SDP's package descriptor does not list is refused before anything is staged, one per file.
  HI3  a HAM file of the wrong ELF form is refused: a program header on the library, a library header on a program.
  HI4  a lab image without target/image/ham.conf is refused.
  HI5  the profiles other than lab and matrix stage no HAM file and need none: the fake SDP's HAM files removed, the sim
       and hello images build, with no stage/ham, no stage/ham.conf and no HAM line in the manifest.
"""

import hashlib
import os
import re
import tempfile
import unittest

from scratch_repo import ScratchRepo, kv, qnx_elf_header, qnx_lib_header

HAM_REL = {"ham": "x86_64/usr/sbin/ham", "hamctrl": "x86_64/usr/sbin/hamctrl", "libham.so.2": "x86_64/usr/lib/libham.so.2"}
KEYS = {"ham": "ham", "hamctrl": "hamctrl", "libham.so.2": "libham"}


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class HamImageTest(unittest.TestCase):
    maxDiff = None
    longMessage = False

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._tmp.name)
        self.r.write("target/tests/fixtures/a.scn", "name=a\n")   # an image needs a fixture
        self.r.git("add", "target/tests/fixtures")
        self.r.commit("fixture")

    def tearDown(self):
        self._tmp.cleanup()

    def sdp_file(self, name):
        return os.path.join(self.r.qnx_target, *HAM_REL[name].split("/"))

    def build(self, profile="lab"):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, "make target failed\n" + out)
        return self.r.make("image", "PROFILE=%s" % profile)

    def test_hi1_the_files_are_staged_checked_and_hashed(self):
        rc, out = self.build()
        self.assertEqual(rc, 0, "HI1: make image PROFILE=lab exited %d\n%s" % (rc, out))
        man = self.r.manifest()
        k = kv(man)
        self.assertTrue(os.path.isdir(self.r.path("build/image/stage/ham")), "HI1: no stage/ham folder")
        self.assertEqual(sorted(os.listdir(self.r.path("build/image/stage/ham"))), ["ham", "hamctrl", "libham.so.2"],
                         "HI1: stage/ham holds %r" % sorted(os.listdir(self.r.path("build/image/stage/ham"))))
        data = self.r.read("build/image/local/snippets/data_files.custom")
        self.assertIn("[uid=0 gid=0 type=dir dperms=755] crashlab/ham\n", data, "HI1: no crashlab/ham folder line")
        for name in HAM_REL:
            with self.subTest(name=name):
                want = sha_file(self.sdp_file(name))
                self.assertEqual(sha_file(self.r.path("build/image/stage/ham/" + name)), want,
                                 "HI1: stage/ham/%s is not the SDP's file" % name)
                key = KEYS[name]
                self.assertEqual(k.get(key + "_sha256"), want, "HI1: the manifest's %s_sha256 is %r"
                                 % (key, k.get(key + "_sha256")))
                self.assertEqual(k.get(key + "_path"), "<QNX_TARGET>/" + HAM_REL[name],
                                 "HI1: the manifest's %s_path is %r" % (key, k.get(key + "_path")))
                self.assertEqual(k.get(key + "_package"), "com.example.scratch.sdp 1.0.0",
                                 "HI1: the manifest's %s_package is %r" % (key, k.get(key + "_package")))
                self.assertEqual(re.findall(r"(?m)^([0-9a-f]{64})  stage/ham/%s$" % re.escape(name), man), [want],
                                 "HI1: the manifest's stage/ham/%s lines are not one line with its sha256" % name)
                self.assertIn("[uid=0 gid=0 perms=755] crashlab/ham/%s = stage/ham/%s\n" % (name, name), data,
                              "HI1: no data_files line for %s" % name)
        conf = hashlib.sha256(self.r.read("target/image/ham.conf").encode("utf-8")).hexdigest()
        self.assertEqual(self.r.read("build/image/stage/ham.conf"), self.r.read("target/image/ham.conf"),
                         "HI1: stage/ham.conf is not target/image/ham.conf")
        self.assertEqual(re.findall(r"(?m)^([0-9a-f]{64})  stage/ham\.conf$", man), [conf],
                         "HI1: the manifest's stage/ham.conf lines are not one line with the committed file's sha256")
        self.assertRegex(man, r"(?m)^stage_blob [0-9a-f]{40} target/image/ham\.conf stage/ham\.conf ok$",
                         "HI1: no stage_blob ok line for stage/ham.conf")
        self.assertEqual(k.get("stage_blob_mismatches"), "0", "HI1: stage_blob_mismatches=%r"
                         % k.get("stage_blob_mismatches"))
        self.assertIn("[uid=0 gid=0 perms=444] crashlab/ham.conf = stage/ham.conf\n", data,
                      "HI1: no data_files line for ham.conf")

    def test_hi2_a_file_the_descriptor_does_not_list_is_refused(self):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, "HI2: make target failed\n" + out)
        for name in HAM_REL:
            with self.subTest(name=name):
                self.r.write_descriptor(skip=(name,))
                rc, out = self.r.make("image", "PROFILE=lab")
                want = ("build_tools: refusing: %s (<QNX_TARGET>/%s): its SHA-512 is not listed in any SDP package "
                        "descriptor for target/qnx/%s" % (name, HAM_REL[name], HAM_REL[name]))
                self.assertEqual(rc, 2, "HI2: %s unlisted: make image exited %d\n%s" % (name, rc, out))
                self.assertIn(want, out.split("\n"), "HI2: %s unlisted: no line %r\n%s" % (name, want, out))
                self.assertFalse(os.path.exists(self.r.path("build/image/stage/ham")),
                                 "HI2: %s unlisted: stage/ham was made" % name)
                self.r.write_descriptor()

    def test_hi3_a_file_of_the_wrong_form_is_refused(self):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, "HI3: make target failed\n" + out)
        cases = (("libham.so.2", qnx_elf_header(), "shared library", "1 PT_INTERP headers (a shared library has none)"),
                 ("ham", qnx_lib_header(), "executable", "0 PT_INTERP headers (1 needed)"))
        for name, header, kind, why in cases:
            with self.subTest(name=name):
                p = self.sdp_file(name)
                with open(p, "rb") as f:
                    old = f.read()
                with open(p, "wb") as f:
                    f.write(header + b"wrong form\n")
                self.r.write_descriptor()
                rc, out = self.r.make("image", "PROFILE=lab")
                want = "build_tools: refusing: %s (<QNX_TARGET>/%s) is not a QNX x86_64 %s: %s" % (
                    name, HAM_REL[name], kind, why)
                self.assertEqual(rc, 2, "HI3: %s: make image exited %d\n%s" % (name, rc, out))
                self.assertIn(want, out.split("\n"), "HI3: %s: no line %r\n%s" % (name, want, out))
                with open(p, "wb") as f:
                    f.write(old)
                self.r.write_descriptor()

    def test_hi4_a_lab_image_without_the_configuration_is_refused(self):
        self.r.git("rm", "-q", "target/image/ham.conf")
        self.r.commit("no ham.conf")
        rc, out = self.build()
        self.assertEqual(rc, 2, "HI4: make image exited %d\n%s" % (rc, out))
        self.assertIn("missing target/image/ham.conf", out.split("\n"), "HI4: no refusal line\n" + out)
        self.assertFalse(os.path.exists(self.r.path("build/image/stage/ham")), "HI4: stage/ham was made")

    def test_hi5_other_profiles_stage_no_ham_and_need_none(self):
        for name in HAM_REL:
            os.unlink(self.sdp_file(name))
        self.r.write_descriptor()
        for profile in ("sim", "hello"):
            with self.subTest(profile=profile):
                rc, out = self.build(profile)
                self.assertEqual(rc, 0, "HI5: make image PROFILE=%s exited %d\n%s" % (profile, rc, out))
                man = self.r.manifest()
                self.assertFalse(os.path.exists(self.r.path("build/image/stage/ham")), "HI5: %s: stage/ham" % profile)
                self.assertFalse(os.path.exists(self.r.path("build/image/stage/ham.conf")),
                                 "HI5: %s: stage/ham.conf" % profile)
                self.assertNotRegex(man, r"(?m)^(ham|hamctrl|libham)_|stage/ham", "HI5: %s: a HAM line in the manifest"
                                    % profile)


if __name__ == "__main__":
    unittest.main()
