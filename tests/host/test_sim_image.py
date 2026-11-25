"""T-02: the sim profile's image and the card check, in a scratch repository (tests/host/scratch_repo.py: the real
Makefile and host scripts, a fake qcc and mkqnximage; no QNX).

- `make image PROFILE=sim` stages every fixture of target/tests/fixtures/ as stage/fixtures/<f>, hashes each in the
  manifest, blob-checks each against HEAD (a fixture changed but hidden from git status shows as a mismatch), and
  writes the guest folders /data/crashlab/fixtures and /data/crashlab/out into data_files.custom. A fixture that is a
  symlink is refused. Other profiles stage no fixtures.
- `make card-check` (a prerequisite of every run target) refuses a missing or malformed locks/card, and a card with
  no evidence folder.
"""

import hashlib
import os
import re
import tempfile
import unittest

from scratch_repo import REPO, ScratchRepo, kv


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
        # T-01c (scope 2, the stated reason for the changed setup and expectation): the fixtures are under target/,
        # so `make target` now refuses a hidden fixture change itself (test_t01c_build_chain T6). The change is made
        # after `make target`, so this still shows `make image`'s staged-file check: the stamp, taken before the change,
        # has src_blob_mismatches=0, and the staged copy is a mismatch.
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, out)
        self.r.git("update-index", "--assume-unchanged", "target/tests/fixtures/a.scn")
        self.r.append("target/tests/fixtures/a.scn", "ticks_total=1\n")
        self.assertEqual(self.r.git("status", "--porcelain", "--untracked-files=no"), "")   # git sees nothing
        rc, out = self.r.make("image", "PROFILE=sim")
        # T-01e (scope 2, B2, the stated reason): make image now refuses the hidden change before anything is staged
        # (src_stamp.py tracked ignores the assume-unchanged flag); no manifest is written
        self.assertNotEqual(rc, 0, out)
        self.assertIn("target/tests/fixtures/a.scn DIFF", out)
        self.assertFalse(os.path.exists(self.r.path("build/deploy-manifest.txt")), out)

    def test_a_symlinked_fixture_is_refused(self):
        # T-01c (scope 2): a link under target/ now stops `make target` (SYMLINK); it is made after it, so this still
        # shows `make image`'s own refusal
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, out)
        os.symlink("a.scn", self.r.path("target/tests/fixtures/c.scn"))
        rc, out = self.r.make("image", "PROFILE=sim")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("target/tests/fixtures/c.scn is not a plain file", out)

    def test_other_profiles_stage_no_fixtures(self):
        rc, out = self.build("hello")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("stage/fixtures/", self.r.manifest())
        self.assertNotIn("crashlab/fixtures", self.r.read("build/image/local/snippets/data_files.custom"))


class KtraceRowsImageTest(unittest.TestCase):
    """T-05 (ruling R70 Q3): the lab profile stages locks/ktrace (the rows whose kernel trace lab_test records) as
    /data/crashlab/ktrace-rows, blob-checked and hashed like autorun.sh; the manifest names the rows and, when there
    are rows, the SDP tracelogger's hash. A missing or malformed file is refused; other profiles stage nothing."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._tmp.name)
        self.r.write("target/tests/fixtures/a.scn", "name=a\n")
        self.r.git("add", "target/tests/fixtures")
        self.r.commit("fixture")
        self.logger = os.path.join(self.r.qnx_target, "x86_64", "usr", "sbin", "tracelogger")

    def tearDown(self):
        self._tmp.cleanup()

    def rows(self, text, logger=b"fake tracelogger\n"):
        with open(self.r.path("locks/ktrace"), "w", encoding="utf-8", newline="") as f:
            f.write(text)
        self.r.git("add", "locks/ktrace")
        self.r.commit("rows")
        if logger is not None:
            os.makedirs(os.path.dirname(self.logger), exist_ok=True)
            with open(self.logger, "wb") as f:
                f.write(logger)

    def build(self, profile="lab"):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, out)
        return self.r.make("image", "PROFILE=%s" % profile)

    def test_rows_are_staged_named_and_the_sdp_tracelogger_hashed(self):
        self.rows("C6 C7\n")
        rc, out = self.build()
        self.assertEqual(rc, 0, out)
        man = self.r.manifest()
        self.assertEqual(kv(man)["ktrace_rows"], "C6 C7")
        self.assertEqual(kv(man)["sdp_tracelogger_sha256"], hashlib.sha256(b"fake tracelogger\n").hexdigest())
        self.assertRegex(man, r"(?m)^%s  stage/ktrace-rows$" % hashlib.sha256(b"C6 C7\n").hexdigest())
        self.assertRegex(man, r"(?m)^stage_blob [0-9a-f]{40} locks/ktrace stage/ktrace-rows ok$")
        self.assertEqual(kv(man)["stage_blob_mismatches"], "0")
        self.assertEqual(self.r.read("build/image/stage/ktrace-rows"), "C6 C7\n")
        self.assertIn("[uid=0 gid=0 perms=444] crashlab/ktrace-rows = stage/ktrace-rows\n",
                      self.r.read("build/image/local/snippets/data_files.custom"))

    def test_none_stages_the_file_and_needs_no_tracelogger(self):
        rc, out = self.build()          # the scratch repository's locks/ktrace says none; its SDP has no tracelogger
        self.assertEqual(rc, 0, out)
        man = self.r.manifest()
        self.assertEqual(kv(man)["ktrace_rows"], "none")
        self.assertNotIn("sdp_tracelogger_sha256", man)
        self.assertRegex(man, r"(?m)^%s  stage/ktrace-rows$" % hashlib.sha256(b"none\n").hexdigest())

    def test_rows_without_the_sdp_tracelogger_are_refused(self):
        self.rows("C7\n", logger=None)
        rc, out = self.build()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("missing tracelogger in the SDP target tree", out)
        self.assertFalse(os.path.exists(self.r.path("build/deploy-manifest.txt")))

    def test_malformed_files_are_refused(self):
        for text in ("", "\n", "C6 C7", "C6\nC7\n", "C6  C7\n", " C6\n", "C6 \n", "C9\n", "c6\n", "L2\n", "none C6\n",
                     "C6 none\n", "C6 C7\r\n", "C6 C7\n\n"):
            with self.subTest(text=text):
                self.rows(text)
                rc, out = self.build()
                self.assertNotEqual(rc, 0, out)
                self.assertIn("locks/ktrace must hold one line: none, or rows C1..C8 separated by single spaces", out)
        self.rows("C6 C6\n")
        rc, out = self.build()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("locks/ktrace names a row twice", out)

    def test_a_missing_or_symlinked_file_is_refused(self):
        # T-01e (scope 2, B2, the stated reason): locks/ktrace is a tracked file, so make image now refuses it missing
        # or a link before anything is staged, naming it as src_stamp.py tracked does (MISSING, SYMLINK)
        os.remove(self.r.path("locks/ktrace"))
        rc, out = self.build()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("locks/ktrace MISSING", out)
        self.r.write("locks/real", "C7\n")
        os.symlink("real", self.r.path("locks/ktrace"))
        rc, out = self.build()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("locks/ktrace SYMLINK", out)

    def test_a_hidden_change_of_the_rows_is_a_mismatch(self):
        self.rows("C7\n")
        self.r.git("update-index", "--assume-unchanged", "locks/ktrace")
        with open(self.r.path("locks/ktrace"), "w", encoding="utf-8") as f:
            f.write("C6 C7\n")
        self.assertEqual(self.r.git("status", "--porcelain", "--untracked-files=no"), "")   # git sees nothing
        rc, out = self.build()
        # T-01e (scope 2, B2, the stated reason): make image now refuses the hidden change before anything is staged
        # (src_stamp.py tracked ignores the assume-unchanged flag); no manifest is written
        self.assertNotEqual(rc, 0, out)
        self.assertIn("locks/ktrace DIFF", out)
        self.assertFalse(os.path.exists(self.r.path("build/deploy-manifest.txt")), out)

    def test_other_profiles_stage_no_rows(self):
        self.rows("C6 C7\n")
        for profile in ("hello", "sim"):
            with self.subTest(profile=profile):
                rc, out = self.build(profile)
                self.assertEqual(rc, 0, out)
                man = self.r.manifest()
                self.assertNotIn("ktrace", man)
                self.assertNotIn("tracelogger", man)
                self.assertNotIn("ktrace-rows", self.r.read("build/image/local/snippets/data_files.custom"))

    def test_the_real_lock_names_the_cards_rows(self):
        with open(os.path.join(REPO, "locks", "ktrace"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "C6 C7\n")   # T-05 scope 1 (R70 Q3); changed only in a reviewed commit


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
