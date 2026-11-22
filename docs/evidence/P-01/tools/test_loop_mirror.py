"""P-01 A2: tools/loop/lead-sync.sh and tools/loop/post-commit, on a scratch mirror (never the real one)."""

import os
import shutil
import unittest

from loopkit import Scratch, sha_tree, wait_for


class LeadSync(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("lead-sync")
        self.head = self.s.make_repo()
        m = self.s.mirror
        os.makedirs(m)
        # an earlier mirror: old files, the lead's folder and the handoff folder
        self.s.write(os.path.join(m, "MIRROR_COMMIT.txt"), "0000 old\n")
        self.s.write(os.path.join(m, "stale.txt"), "gone after sync\n")
        self.s.write(os.path.join(m, "docs", "old.md"), "gone too\n")
        self.s.write(os.path.join(m, "_lead", "NEXT.md"), "number: 3\ndate: 2026-11-21\ndo X\n")
        self.s.write(os.path.join(m, "_lead", "sub", "APPROVED.txt"), "ab  x\n")
        self.s.write(os.path.join(m, "_handoff", "P-01-plan.md"), "# handoff: ...\n\nplan\n")

    def test_a2_keeps_lead_and_handoff_and_writes_head(self):
        m = self.s.mirror
        before = (sha_tree(os.path.join(m, "_lead")), sha_tree(os.path.join(m, "_handoff")))
        self.assertTrue(before[0] and before[1], "A2: the scratch _lead/ and _handoff/ must not be empty")
        r = self.s.run("lead-sync.sh", "--mirror", m)
        self.assertEqual(r.returncode, 0, "A2: lead-sync exit: " + r.stderr)
        after = (sha_tree(os.path.join(m, "_lead")), sha_tree(os.path.join(m, "_handoff")))
        self.assertEqual(before, after, "A2: _lead/ and _handoff/ changed")
        with open(os.path.join(m, "MIRROR_COMMIT.txt")) as f:
            line = f.read()
        self.assertEqual(line.split(" ", 1)[0], self.head, "A2: MIRROR_COMMIT.txt is not HEAD")
        self.assertEqual(line, self.head + " scratch one\n")
        self.assertFalse(os.path.exists(os.path.join(m, "stale.txt")), "A2: an old file survived")
        self.assertFalse(os.path.exists(os.path.join(m, "docs", "old.md")), "A2: an old file survived")
        # the mirror holds exactly HEAD's files plus the three kept names
        repo_files = set(self.s.git("ls-files").stdout.split())
        mirror_files = {p for p in sha_tree(m) if not p.startswith(("_lead/", "_handoff/"))}
        self.assertEqual(mirror_files, repo_files | {"MIRROR_COMMIT.txt"})
        self.assertEqual(sha_tree(m)["docs/a.txt"], sha_tree(self.s.repo)["docs/a.txt"])

    def test_a2_conf_file_names_the_mirror(self):
        self.s.conf(self.s.mirror)
        r = self.s.run("lead-sync.sh")
        self.assertEqual(r.returncode, 0, "A2: " + r.stderr)
        with open(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt")) as f:
            self.assertTrue(f.read().startswith(self.head + " "))

    def test_a2_refuses_missing_mirror(self):
        r = self.s.run("lead-sync.sh", "--mirror", os.path.join(self.s.top, "no-such"))
        self.assertEqual(r.returncode, 2, "A2: " + r.stdout + r.stderr)
        self.assertIn("mirror folder missing", r.stderr)

    def test_a2_refuses_no_conf(self):
        r = self.s.run("lead-sync.sh")
        self.assertEqual(r.returncode, 2)
        self.assertIn("crashlab-loop.conf", r.stderr)

    def test_a2_refuses_a_folder_that_is_not_a_mirror(self):
        other = os.path.join(self.s.top, "someones-folder")
        self.s.write(os.path.join(other, "precious.txt"), "keep\n")
        before = sha_tree(other)
        r = self.s.run("lead-sync.sh", "--mirror", other)
        self.assertEqual(r.returncode, 2, "A2: " + r.stderr)
        self.assertIn("not a mirror", r.stderr)
        self.assertEqual(sha_tree(other), before, "A2: a non-mirror folder was changed")

    def test_a2_refuses_relative_and_root(self):
        for bad in ("relative/path", "/"):
            r = self.s.run("lead-sync.sh", "--mirror", bad)
            self.assertEqual(r.returncode, 2, "A2: %s: %s" % (bad, r.stderr))

    def test_a2_empty_folder_is_a_first_mirror(self):
        empty = os.path.join(self.s.top, "fresh")
        os.makedirs(empty)
        r = self.s.run("lead-sync.sh", "--mirror", empty)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(empty, "README.md")))

    def test_a2_refuses_head_with_a_lead_folder(self):
        self.s.write(os.path.join(self.s.repo, "_lead", "x.txt"), "would overwrite\n")
        self.s.git("add", "-A")
        self.s.git("commit", "-q", "-m", "adds _lead")
        before = sha_tree(self.s.mirror)
        r = self.s.run("lead-sync.sh", "--mirror", self.s.mirror)
        self.assertEqual(r.returncode, 2, "A2: " + r.stderr)
        self.assertEqual(sha_tree(self.s.mirror), before, "A2: the mirror changed on a refusal")

    def test_a2_git_variables_do_not_redirect_it(self):
        # git sets GIT_DIR / GIT_INDEX_FILE for hooks; pointing them elsewhere must not change what is archived
        env = dict(self.s.env, GIT_DIR=os.path.join(self.s.top, "nowhere"), GIT_WORK_TREE="/")
        r = self.s.run("lead-sync.sh", "--mirror", self.s.mirror, env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt")) as f:
            self.assertTrue(f.read().startswith(self.head + " "))


class PostCommitHook(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("post-commit")
        self.s.make_repo()
        hook = os.path.join(self.s.repo, ".git", "hooks", "post-commit")
        shutil.copyfile(os.path.join(self.s.repo, "tools", "loop", "post-commit"), hook)
        os.chmod(hook, 0o755)
        self.log = os.path.join(self.s.home, ".crashlab-loop.log")

    def commit(self, text):
        self.s.write(os.path.join(self.s.repo, "docs", "b.txt"), text)
        self.s.git("add", "docs/b.txt")
        return self.s.git("commit", "-q", "-m", "scratch " + text.strip(), check=False)

    def log_text(self):
        try:
            with open(self.log) as f:
                return f.read()
        except FileNotFoundError:
            return ""

    def test_a2_hook_exits_0_when_the_mirror_is_missing(self):
        self.s.conf(os.path.join(self.s.top, "no-such-mirror"))
        r = self.commit("two\n")
        self.assertEqual(r.returncode, 0, "A2: the commit failed: " + r.stderr)
        self.assertTrue(wait_for(lambda: "exit=" in self.log_text()), "A2: no exit line in the log")
        self.assertIn("lead-sync.sh exit=2", self.log_text())
        self.assertIn("mirror folder missing", self.log_text())
        # the hook itself, run directly, exits 0 too
        hook = os.path.join(self.s.repo, ".git", "hooks", "post-commit")
        import subprocess
        h = subprocess.run(["bash", hook], cwd=self.s.repo, env=self.s.env, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=30)
        self.assertEqual(h.returncode, 0, "A2: the hook's own exit status")

    def test_a2_hook_exits_0_when_the_log_cannot_be_written(self):
        self.s.conf(os.path.join(self.s.top, "no-such-mirror"))
        os.makedirs(self.log)   # a folder where the log file should be: appending fails
        r = self.commit("three\n")
        self.assertEqual(r.returncode, 0, "A2: " + r.stderr)

    def test_a2_hook_syncs_after_a_commit(self):
        os.makedirs(self.s.mirror)
        self.s.conf(self.s.mirror)
        r = self.commit("four\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        head = self.s.head()
        mc = os.path.join(self.s.mirror, "MIRROR_COMMIT.txt")

        def synced():
            try:
                with open(mc) as f:
                    return f.read().startswith(head + " ")
            except FileNotFoundError:
                return False
        self.assertTrue(wait_for(synced), "A2: the hook did not sync HEAD: " + self.log_text())
        self.assertTrue(wait_for(lambda: "lead-sync.sh exit=0" in self.log_text()), self.log_text())
        with open(os.path.join(self.s.mirror, "docs", "b.txt")) as f:
            self.assertEqual(f.read(), "four\n")


if __name__ == "__main__":
    unittest.main()
