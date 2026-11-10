"""T-01b scope 7 (lead note L4): `make a5-check` and `make a6-check` write their reports under build/, so running a
check never changes a tracked file; and A5's content item (R28) catches a change that `git status` doesn't show.
Runs in a scratch git repository (scratch_repo.py)."""

import os
import tempfile
import unittest

from scratch_repo import ScratchRepo


class TestReportsStayUnderBuild(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def test_a5_twice_leaves_the_tree_clean(self):
        for i in (1, 2):
            rc, out = self.r.make("a5-check")
            with self.subTest(run=i):
                self.assertEqual(rc, 0, out)
                self.assertIn("PASS  git status --porcelain is empty", out)
                self.assertIn("A5 PASS", out)
                self.assertEqual(self.r.git("status", "--porcelain"), "")
        report = self.r.read("build/a5/a5.txt")
        self.assertIn("A5 PASS", report)
        self.assertEqual(self.r.git("ls-files", "build/"), "")

    def test_a6_report_goes_under_build(self):
        self.r.copy_in("host/a6_check.py")
        self.r.git("add", "host/a6_check.py")
        self.r.commit("a6")
        rc, out = self.r.make("a6-check")          # no runs in the scratch repo: a6 itself fails, which is fine here
        self.assertTrue(os.path.exists(self.r.path("build/a6/a6.txt")), out)
        self.assertEqual(self.r.git("status", "--porcelain"), "")

    def test_content_item_catches_a_change_git_status_hides(self):
        self.r.git("update-index", "--assume-unchanged", "README")
        self.r.append("README", "hidden edit\n")
        self.assertEqual(self.r.git("status", "--porcelain"), "")
        rc, out = self.r.make("a5-check")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("PASS  git status --porcelain is empty", out)
        self.assertIn("FAIL  every tracked file's content equals HEAD's blob", out)
        self.assertIn("tracked_blob README DIFF", out)
        self.assertIn("A5 FAIL", out)


if __name__ == "__main__":
    unittest.main()
