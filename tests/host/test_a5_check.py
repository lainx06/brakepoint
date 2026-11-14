"""T-01b scope 7 (lead note L4): `make a5-check` and `make a6-check` write their reports under build/, so running a
check never changes a tracked file; and A5's content item (R28) catches a change that `git status` doesn't show.
Runs in a scratch git repository (scratch_repo.py)."""

import os
import pwd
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


class TestTraceFiles(unittest.TestCase):
    """T-05 (ruling R70 Q4): a kernel trace (.kev) may be tracked only at
    docs/evidence/T-<card>/runs/<run>/ktrace/<row>.kev, and is read as bytes for the home folder and the login name
    (A5's text search skips binary files)."""

    OK_PATH = "docs/evidence/T-02/runs/lab-20261114T000000Z/ktrace/C7.kev"
    ITEM3 = "build/ is ignored, no image file is tracked, and a trace file only in a run's ktrace folder"
    ITEM4B = "no home folder or login name in tracked trace files (read as bytes)"

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def track(self, rel, data):
        os.makedirs(os.path.dirname(self.r.path(rel)), exist_ok=True)
        with open(self.r.path(rel), "wb") as f:
            f.write(data)
        self.r.git("add", "-f", rel)
        self.r.commit("add " + rel)

    def test_a_trace_in_a_runs_ktrace_folder_passes(self):
        self.track(self.OK_PATH, b"\x00\x01kernel trace\xff" * 40)
        rc, out = self.r.make("a5-check")
        self.assertEqual(rc, 0, out)
        self.assertIn("PASS  " + self.ITEM3, out)
        self.assertIn("PASS  " + self.ITEM4B, out)
        self.assertIn("A5 PASS", out)

    def test_a_trace_anywhere_else_fails(self):
        for rel in ("trace.kev", "docs/evidence/T-02/C7.kev", "docs/evidence/T-02/runs/lab-20261114T000000Z/C7.kev",
                    "docs/evidence/T-02/runs/lab-20261114T000000Z/ktrace/sub/C7.kev",
                    "docs/evidence/T-02/runs/notarun/ktrace/C7.kev", "docs/evidence/T-2/runs/lab-20261114T000000Z/"
                    "ktrace/C7.kev", "docs/evidence/T-02/runs/lab-20261114T000000Z/ktrace/C 7.kev"):
            with self.subTest(path=rel):
                r = ScratchRepo(tempfile.mkdtemp(dir=self._t.name))
                self.r, keep = r, self.r
                self.track(rel, b"\x00kernel trace\xff")
                rc, out = r.make("a5-check")
                self.r = keep
                self.assertNotEqual(rc, 0, out)
                self.assertIn("FAIL  " + self.ITEM3, out)
                self.assertIn(rel, out)
                self.assertIn("A5 FAIL", out)

    def test_the_home_folder_in_a_trace_fails_although_the_file_is_binary(self):
        home = os.path.join(self._t.name, "fakehome")
        os.makedirs(home)
        self.track(self.OK_PATH, b"\x00\xff\x00 binary " + home.encode() + b"/x \x00\xff")
        rc, out = self.r.make("a5-check", extra_env={"HOME": home})
        self.assertNotEqual(rc, 0, out)
        self.assertIn("PASS  " + self.ITEM3, out)
        self.assertIn("PASS  no absolute paths, login name or git e-mail in tracked files", out)   # the text search
        self.assertIn("FAIL  " + self.ITEM4B, out)
        self.assertIn("%s: home folder on 1 line(s), login name on" % self.OK_PATH, out)

    def test_the_login_name_in_a_trace_fails(self):
        login = pwd.getpwuid(os.getuid()).pw_name
        self.track(self.OK_PATH, b"\x00\xff\x00 user " + login.encode() + b" \x00\xff")
        rc, out = self.r.make("a5-check")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("FAIL  " + self.ITEM4B, out)
        self.assertIn("login name on 1 line(s)", out)


if __name__ == "__main__":
    unittest.main()
