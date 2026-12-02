"""P-01 A2: tools/loop/lead-sync.sh and tools/loop/post-commit, on a scratch mirror (never the real one). P-03 A2
(R336, F-SYNC1): LeadSyncLock, one lead-sync at a time."""

import contextlib
import fcntl
import os
import shlex
import shutil
import signal
import subprocess
import time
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


# P-03 A2 (R336; R337 Q3, Q4). The lock as lead-sync.sh prints it: HOME is the scratch home, shown as ~ (loop_show).
LOCK_NAME = ".crashlab-loop-sync.lock"
LOCK_SHOWN = "~/" + LOCK_NAME
SYMLINK_LINE = "lead-sync: %s is a symlink: refused, the mirror is unchanged" % LOCK_SHOWN
OPEN_LINE = "lead-sync: cannot open the lock %s: refused, the mirror is unchanged" % LOCK_SHOWN
BAD_WAIT_LINE = ("lead-sync: CRASHLAB_LOOP_SYNC_WAIT must be 1 to 300 (whole seconds, no sign or leading zero) in "
                 "test mode: refused, the mirror is unchanged")


def wait_line(s):
    return "lead-sync: another lead-sync.sh holds %s: waiting up to %d s" % (LOCK_SHOWN, s)


def refuse_line(s):
    return "lead-sync: another lead-sync.sh holds %s (waited %d s): refused, the mirror is unchanged" % (LOCK_SHOWN, s)


# A git first on PATH (T-04g: a program the test puts first on PATH) that runs the real git and, only when P03_PAUSE
# names a folder, pauses after `git -C <repo> archive ...` (lead-sync.sh's archive step) until <folder>/release exists
# (at most 60 s), having made <folder>/archived. lead-sync.sh unsets GIT_* only, so P03_PAUSE reaches it.
GIT_WRAPPER = """#!/bin/bash
%s "$@"
rc=$?
if [ -n "${P03_PAUSE:-}" ] && [ "${3:-}" = archive ]; then
  : > "$P03_PAUSE/archived"
  for _ in $(seq 600); do [ -e "$P03_PAUSE/release" ] && break; sleep 0.1; done
fi
exit $rc
"""


class LeadSyncLock(unittest.TestCase):
    """P-03 A2: lead-sync.sh holds ~/.crashlab-loop-sync.lock for its whole run (R336): a second run waits (300 s, or
    CRASHLAB_LOOP_SYNC_WAIT 1..300 in test mode only), then refuses with exit 2 and the mirror unchanged. Scratch
    home, repository and mirror only (the card's Don't)."""
    longMessage = False

    def setUp(self):
        self.s = Scratch("p03-lead-sync-lock")
        for k in [k for k in self.s.env if k.startswith("CRASHLAB_")]:
            del self.s.env[k]
        self.head = self.s.make_repo()
        self.head_line = self.s.git("log", "-1", "--format=%H %s").stdout
        self.lock = os.path.join(self.s.home, LOCK_NAME)
        self.script = os.path.join(self.s.repo, "tools", "loop", "lead-sync.sh")
        self.procs = []
        self.before = self.old_mirror()

    def tearDown(self):
        for p in self.procs:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)   # by its own PID: it leads its own process group
            p.wait(timeout=30)

    def old_mirror(self):
        """(Re)make the scratch mirror as an earlier sync left it; returns its sha_tree."""
        m = self.s.mirror
        if os.path.lexists(m):
            shutil.rmtree(m)
        os.makedirs(m)
        self.s.write(os.path.join(m, "MIRROR_COMMIT.txt"), "0000 old\n")
        self.s.write(os.path.join(m, "stale.txt"), "gone after sync\n")
        self.s.write(os.path.join(m, "docs", "old.md"), "gone too\n")
        self.s.write(os.path.join(m, "_lead", "NEXT.md"), "number: 3\ndate: 2026-11-21\ndo X\n")
        self.s.write(os.path.join(m, "_handoff", "P-01-plan.md"), "# handoff: ...\n\nplan\n")
        return sha_tree(m)

    def mirror_commit(self):
        """MIRROR_COMMIT.txt as a word: HEAD (HEAD's line), INCOMPLETE (lead-sync's marker), or its text."""
        try:
            with open(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt")) as f:
                mc = f.read()
        except FileNotFoundError:
            return "missing"
        if mc == self.head_line:
            return "HEAD"
        return "INCOMPLETE" if mc.startswith("INCOMPLETE sync of %s " % self.head) else repr(mc)

    @contextlib.contextmanager
    def held(self):
        """The test holds the lock itself: flock(2) LOCK_EX, the lock flock(1) takes, on its own open of the file."""
        fd = os.open(self.lock, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_CLOEXEC, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
        finally:
            os.close(fd)

    def start(self, name, env):
        """lead-sync.sh --mirror <scratch mirror> in the background, in its own process group; output in files."""
        with open(os.path.join(self.s.top, name + ".out"), "w") as out, \
                open(os.path.join(self.s.top, name + ".err"), "w") as err:
            p = subprocess.Popen(["bash", self.script, "--mirror", self.s.mirror], cwd=self.s.repo, env=env,
                                 stdin=subprocess.DEVNULL, stdout=out, stderr=err, start_new_session=True)
        self.procs.append(p)
        return p

    def text(self, name):
        with open(os.path.join(self.s.top, name)) as f:
            return f.read()

    def sync(self, env=None):
        r = self.s.run("lead-sync.sh", "--mirror", self.s.mirror, env=env or self.s.env, timeout=60)
        return r.returncode, r.stderr.splitlines()

    def test_p3_l1_two_runs_at_once(self):
        # F-SYNC1's race made certain: run 2 pauses after its archive (its .lead-sync-<pid>.tar is in the mirror), run 1
        # starts, then run 2 goes on. Before R336 run 1's find removed run 2's archive.
        fake = os.path.join(self.s.top, "fakebin")
        real_git = shutil.which("git", path=self.s.env.get("PATH"))
        self.assertTrue(real_git, "P3-L1: setup: no git on PATH")
        self.s.write(os.path.join(fake, "git"), GIT_WRAPPER % shlex.quote(real_git), 0o755)
        pause = os.path.join(self.s.top, "pause")
        os.makedirs(pause)
        m = self.s.mirror
        kept = (sha_tree(os.path.join(m, "_lead")), sha_tree(os.path.join(m, "_handoff")))
        env = dict(self.s.env, PATH=fake + os.pathsep + self.s.env.get("PATH", ""))
        p2 = self.start("run2", dict(env, P03_PAUSE=pause))
        wait_for(lambda: os.path.exists(os.path.join(pause, "archived")) or p2.poll() is not None, 60)
        if not os.path.exists(os.path.join(pause, "archived")):
            self.fail("P3-L1: setup: run 2 did not reach its pause (exit %s, stderr %r)" % (p2.poll(),
                                                                                           self.text("run2.err")))
        p1 = self.start("run1", env)
        wait_for(lambda: p1.poll() is not None, 5)
        waited = p1.poll() is None
        with open(os.path.join(pause, "release"), "w"):
            pass
        rc2 = p2.wait(timeout=60)
        rc1 = p1.wait(timeout=60)
        err2 = self.text("run2.err").splitlines()
        tars = [n for n in os.listdir(m) if n.startswith(".lead-sync-")]
        files = {p for p in sha_tree(m) if not p.startswith(("_lead/", "_handoff/"))}
        want_files = set(self.s.git("ls-files").stdout.split()) | {"MIRROR_COMMIT.txt"}
        now_kept = (sha_tree(os.path.join(m, "_lead")), sha_tree(os.path.join(m, "_handoff")))
        form = ("run 1 exit %d, still waiting at the release %s, its stderr %r; run 2 exit %d, its stderr's last line %r; "
                "MIRROR_COMMIT.txt %s; .lead-sync tars left %d; the mirror holds HEAD's files %s; _lead/ and _handoff/ "
                "kept %s")
        got = form % (rc1, waited, self.text("run1.err"), rc2, err2[-1] if err2 else "", self.mirror_commit(),
                      len(tars), files == want_files, now_kept == kept)
        want = form % (0, True, wait_line(300) + "\n", 0, "", "HEAD", 0, True, True)
        if got != want:
            self.fail("P3-L1: %s; expected %s" % (got, want))

    def test_p3_l2_refused_after_the_wait(self):
        form = "exit %d, stderr lines %r, mirror unchanged %s"
        with self.held():
            rc, err = self.sync(dict(self.s.env, CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_SYNC_WAIT="1"))
        got = form % (rc, err, sha_tree(self.s.mirror) == self.before)
        want = form % (2, [wait_line(1), refuse_line(1)], True)
        if got != want:
            self.fail("P3-L2: %s; expected %s" % (got, want))

    def test_p3_l2b_the_longest_test_wait_is_accepted(self):
        # 300, the top of the test range: the run waits while the test holds the lock and syncs once it is let go
        form = "still running while the test held the lock %s, exit %d, stderr lines %r, MIRROR_COMMIT.txt %s"
        with self.held():
            p = self.start("l2b", dict(self.s.env, CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_SYNC_WAIT="300"))
            wait_for(lambda: p.poll() is not None or wait_line(300) in self.text("l2b.err"), 10)
            running = p.poll() is None
        rc = p.wait(timeout=60)
        got = form % (running, rc, self.text("l2b.err").splitlines(), self.mirror_commit())
        want = form % (True, 0, [wait_line(300)], "HEAD")
        if got != want:
            self.fail("P3-L2b: %s; expected %s" % (got, want))

    def test_p3_l3_lock_path_a_symlink(self):
        form = "exit %d, stderr lines %r, mirror unchanged %s, the link's target unchanged %s"
        for kind in ("a link to a file", "a dangling link"):
            with self.subTest(lock=kind):
                before = self.old_mirror()
                target = os.path.join(self.s.top, "lock-target" if kind == "a link to a file" else "no-such-target")
                if kind == "a link to a file":
                    self.s.write(target, "target\n")
                target_before = sha_tree(self.s.top).get(os.path.basename(target))
                if os.path.lexists(self.lock):
                    os.remove(self.lock)
                os.symlink(target, self.lock)
                rc, err = self.sync()
                got = form % (rc, err, sha_tree(self.s.mirror) == before,
                              sha_tree(self.s.top).get(os.path.basename(target)) == target_before)
                want = form % (2, [SYMLINK_LINE], True, True)
                if got != want:
                    self.fail("P3-L3: %s: %s; expected %s" % (kind, got, want))

    def test_p3_l4_lock_path_a_folder(self):
        form = "exit %d, stderr lines %r, mirror unchanged %s"
        os.makedirs(self.lock)
        rc, err = self.sync()
        got = form % (rc, err, sha_tree(self.s.mirror) == self.before)
        want = form % (2, [OPEN_LINE], True)
        if got != want:
            self.fail("P3-L4: %s; expected %s" % (got, want))

    def test_p3_l5_wait_override_ignored_without_the_test_switch(self):
        # R337 Q3: CRASHLAB_LOOP_SYNC_WAIT is read only with CRASHLAB_LOOP_TEST=1. With the lock held and the override
        # at 1 s, the run says it waits 300 s and is still waiting 2.5 s after saying so; then it is killed by its PID.
        form = "%s, stderr lines %r, mirror unchanged %s"
        for i, (case, extra) in enumerate((("CRASHLAB_LOOP_TEST unset", {}),
                                           ("CRASHLAB_LOOP_TEST=0", {"CRASHLAB_LOOP_TEST": "0"}))):
            with self.subTest(case=case):
                before = self.old_mirror()
                name = "l5-%d" % i
                with self.held():
                    p = self.start(name, dict(self.s.env, CRASHLAB_LOOP_SYNC_WAIT="1", **extra))
                    wait_for(lambda: p.poll() is not None or wait_line(300) in self.text(name + ".err"), 10)
                    if p.poll() is None:
                        time.sleep(2.5)
                    running = p.poll() is None
                    if running:
                        os.killpg(p.pid, signal.SIGKILL)
                    rc = p.wait(timeout=30)
                state = "still waiting 2.5 s after its waiting line" if running else "exit %d" % rc
                got = form % (state, self.text(name + ".err").splitlines(), sha_tree(self.s.mirror) == before)
                want = form % ("still waiting 2.5 s after its waiting line", [wait_line(300)], True)
                if got != want:
                    self.fail("P3-L5: %s: %s; expected %s" % (case, got, want))

    def test_p3_l6_bad_wait_override_refused_in_test_mode(self):
        form = "exit %d, stderr lines %r, mirror unchanged %s"
        for value in ("0", "301", "1x", "", "-1", "05", " 1"):
            with self.subTest(value=value):
                before = self.old_mirror()
                rc, err = self.sync(dict(self.s.env, CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_SYNC_WAIT=value))
                got = form % (rc, err, sha_tree(self.s.mirror) == before)
                want = form % (2, [BAD_WAIT_LINE], True)
                if got != want:
                    self.fail("P3-L6: CRASHLAB_LOOP_SYNC_WAIT=%r: %s; expected %s" % (value, got, want))


if __name__ == "__main__":
    unittest.main()
