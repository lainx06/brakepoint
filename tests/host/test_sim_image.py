"""T-02: the sim profile's image and the card check, in a scratch repository (tests/host/scratch_repo.py: the real
Makefile and host scripts, a fake qcc and mkqnximage; no QNX).

- `make image PROFILE=sim` stages every fixture of target/tests/fixtures/ as stage/fixtures/<f>, hashes each in the
  manifest, blob-checks each against HEAD (a fixture changed but hidden from git status shows as a mismatch), and
  writes the guest folders /data/crashlab/fixtures and /data/crashlab/out into data_files.custom. A fixture that is a
  symlink is refused. Other profiles stage no fixtures.
- `make card-check` (a prerequisite of every run target) refuses a missing or malformed locks/card, and a card with
  no evidence folder.
"""

import os
import re
import tempfile
import unittest

from scratch_repo import ScratchRepo, kv


class SimImageTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._tmp.name)
        self.r.write("target/tests/fixtures/a.scn", "name=a\n")
        self.r.write("target/tests/fixtures/b.accept", "WRITER 0 open\n")
        self.r.git("add", "target/tests/fixtures")
        self.r.commit("fixtures")

    def tearDown(self):
        self._tmp.cleanup()

    def build(self, profile):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, out)
        return self.r.make("image", "PROFILE=%s" % profile)

    def test_fixtures_are_staged_hashed_and_blob_checked(self):
        rc, out = self.build("sim")
        self.assertEqual(rc, 0, out)
        man = self.r.manifest()
        for f in ("a.scn", "b.accept"):
            self.assertRegex(man, r"(?m)^[0-9a-f]{64}  stage/fixtures/%s$" % re.escape(f))
            self.assertRegex(man, r"(?m)^stage_blob [0-9a-f]{40} target/tests/fixtures/%s stage/fixtures/%s ok$"
                             % (re.escape(f), re.escape(f)))
        self.assertEqual(kv(man)["stage_blob_mismatches"], "0")
        data = self.r.read("build/image/local/snippets/data_files.custom")
        self.assertIn("[uid=0 gid=0 type=dir dperms=755] crashlab/fixtures\n", data)
        self.assertIn("[uid=0 gid=0 type=dir dperms=755] crashlab/out\n", data)
        self.assertIn("[uid=0 gid=0 perms=444] crashlab/fixtures/a.scn = stage/fixtures/a.scn\n", data)

    def test_lab_profile_stages_the_same_fixtures_and_folders(self):
        """T-03a: the lab profile stages the fixtures and makes /data/crashlab/out exactly as the sim profile does."""
        rc, out = self.build("lab")
        self.assertEqual(rc, 0, out)
        man = self.r.manifest()
        self.assertEqual(kv(man)["profile"], "lab")
        for f in ("a.scn", "b.accept"):
            self.assertRegex(man, r"(?m)^[0-9a-f]{64}  stage/fixtures/%s$" % re.escape(f))
            self.assertRegex(man, r"(?m)^stage_blob [0-9a-f]{40} target/tests/fixtures/%s stage/fixtures/%s ok$"
                             % (re.escape(f), re.escape(f)))
        data = self.r.read("build/image/local/snippets/data_files.custom")
        self.assertIn("[uid=0 gid=0 type=dir dperms=755] crashlab/out\n", data)
        self.assertIn("[uid=0 gid=0 perms=444] crashlab/fixtures/b.accept = stage/fixtures/b.accept\n", data)

    def test_a_hidden_fixture_change_is_a_mismatch(self):
        self.r.git("update-index", "--assume-unchanged", "target/tests/fixtures/a.scn")
        self.r.append("target/tests/fixtures/a.scn", "ticks_total=1\n")
        self.assertEqual(self.r.git("status", "--porcelain", "--untracked-files=no"), "")   # git sees nothing
        rc, out = self.build("sim")
        self.assertEqual(rc, 0, out)   # recorded, not refused; the evidence checkers refuse such a build
        man = self.r.manifest()
        self.assertEqual((kv(man)["src_blob_mismatches"], kv(man)["stage_blob_mismatches"]), ("1", "1"))
        self.assertRegex(man, r"(?m)^stage_blob [0-9a-f]{40} target/tests/fixtures/a\.scn stage/fixtures/a\.scn DIFF$")

    def test_a_symlinked_fixture_is_refused(self):
        os.symlink("a.scn", self.r.path("target/tests/fixtures/c.scn"))
        rc, out = self.build("sim")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("target/tests/fixtures/c.scn is not a plain file", out)

    def test_other_profiles_stage_no_fixtures(self):
        rc, out = self.build("hello")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("stage/fixtures/", self.r.manifest())
        self.assertNotIn("crashlab/fixtures", self.r.read("build/image/local/snippets/data_files.custom"))


class CardCheckTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_good_card(self):
        rc, out = self.r.make("card-check")
        self.assertEqual(rc, 0, out)

    def test_bad_cards(self):
        for text, needle in (("", "must hold one card id"), ("T-2\n", "must hold one card id"),
                             ("../x\n", "must hold one card id"), ("T-09\n", "no folder docs/evidence/T-09")):
            with self.subTest(card=text):
                self.r.write("locks/card", text)
                rc, out = self.r.make("card-check")
                self.assertNotEqual(rc, 0, out)
                self.assertIn(needle, out)

    def test_run_targets_need_the_card_check(self):
        self.r.write("locks/card", "nonsense\n")
        for target in ("boot-test", "features", "sim", "trace", "secpol", "qemu"):
            with self.subTest(target=target):
                rc, out = self.r.make(target)
                self.assertNotEqual(rc, 0, out)
                self.assertIn("must hold one card id", out)


if __name__ == "__main__":
    unittest.main()
