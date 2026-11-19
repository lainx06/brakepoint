#!/usr/bin/env python3
"""T-04d R165 (docs/tasks/T-04d.md; plan.md section 1.1): the run gate and the freeze check accept a matrix run's
checker lines for whichever checker-vN tag is newest and reaches the run's commit, instead of a fixed list, keeping
R147's checks against git objects.

Two parts, each on throwaway repositories (nothing of this repository is written, and no tag is made here):
- FreezeNewestTag: host/freeze_check.py run as a program in test_matrix_target.py's scratch repository;
- A6NewestTag: host/a6_check.py's matrix_manifest_problems in-process, its REPO pointed at a small scratch repository
  with checker tags checker-v4 .. checker-v7 and a LAB_FREEZE record.
A test named test_red_* fails on the code before R165 (88b5dc9) for R165's own reason; docs/evidence/T-04d/
redgreen_r165.py runs this file on both. The other A6NewestTag tests check R165's own refusal reasons: on the old code
the record is refused too, for the old fixed checker_v5 key, so they fail there with a6's other problems listed. The
remaining tests pass on both (guards). Each failure message starts with "R165" (T-04c lesson: the tag first)."""

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
sys.path.insert(0, HERE)
import a6_check  # noqa: E402
import test_matrix_target as tmt  # noqa: E402

NAME = "ctl-r165"
SRC = "target/controllers/r165.c"
CTL_BIN_SHA = "ab" * 32


def no_git_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


# --- the freeze check ----------------------------------------------------------------------------------------------

class FreezeNewestTag(tmt.MatrixScratch):
    """freeze_check.py names its checker lines after the newest checker tag that reaches HEAD."""

    def tagged(self, n, text=None):
        """A commit that changes checker/check.py, tagged checker-v<n>; its id."""
        self.r.write("checker/check.py", text or "# the checker, as tagged checker-v%d\n" % n)
        self.r.git("add", "-A")
        self.r.commit("checker for v%d" % n)
        self.r.git("tag", "-a", "checker-v%d" % n, "-m", "scratch tag v%d" % n)
        return self.r.git("rev-parse", "HEAD").strip()

    def lines(self, out):
        return [l for l in out.splitlines() if l.startswith("checker_v")]

    def test_red_r165_the_newest_of_four_tags(self):
        cs = {n: self.tagged(n) for n in (4, 5, 6, 7)}
        rc, out = self.freeze()
        self.assertEqual(self.lines(out), ["checker_v7=%s" % cs[7], "checker_v7_changed_files=0"],
                         "R165: with checker-v4..v7 reaching HEAD the lines must be checker-v7's; got:\n" + out)
        self.assertEqual(rc, 0, "R165: nothing changed since checker-v7; rc=%d\n%s" % (rc, out))

    def test_red_r165_a_file_changed_after_the_newest_tag(self):
        cs = {n: self.tagged(n) for n in (4, 5, 6, 7)}
        self.r.append("checker/check.py", "# edited after checker-v7\n")
        rc, out = self.freeze()
        self.assertIn("checker_v7=%s\nchecker_v7_changed_files=1\nchanged checker_v7 checker/check.py" % cs[7], out,
                      "R165: the edit after checker-v7 must be counted against checker-v7; got:\n" + out)
        self.assertEqual(rc, 1, "R165: " + out)

    def test_red_r165_a_newer_tag_off_the_line_is_passed_over(self):
        base = self.r.git("rev-parse", "HEAD").strip()
        c4 = self.tagged(4)
        self.r.git("checkout", "-q", "-b", "side", base)
        self.tagged(5, "# a checker on a side line\n")
        self.r.git("checkout", "-q", "-")
        rc, out = self.freeze()
        self.assertEqual((rc, self.lines(out)), (0, ["checker_v4=%s" % c4, "checker_v4_changed_files=0"]),
                         "R165: checker-v5 on a commit HEAD does not descend from is passed over, checker-v4 used; "
                         "got rc=%d:\n%s" % (rc, out))

    def test_red_r165_a_malformed_checker_tag_name_refuses(self):
        self.tagged(4)
        self.r.git("tag", "checker-v07")
        rc, out = self.freeze()
        self.assertEqual(rc, 1, "R165: a tag named checker-v07 must refuse, never be skipped; got rc=%d:\n%s"
                         % (rc, out))
        self.assertIn("freeze check: refusing: tag checker-v07 starts with checker-v but is not a checker tag name",
                      out, "R165: " + out)

    def test_tags_before_the_freeze_lines_give_none(self):
        for n in (1, 2, 3):
            self.tagged(n)
        rc, out = self.freeze()
        self.assertEqual((rc, self.lines(out)), (0, ["checker_v4=none", "checker_v4_changed_files=none"]),
                         "R165: checker-v1..v3 predate the freeze lines (R135 N8); got rc=%d:\n%s" % (rc, out))


# --- the run gate --------------------------------------------------------------------------------------------------

def sgit(root, *args):
    p = subprocess.run(["git", "-C", root] + list(args), capture_output=True, env=no_git_env(), timeout=60)
    assert p.returncode == 0, "git %s: %s" % (" ".join(args), p.stderr.decode())
    return p.stdout.decode().strip()


class A6NewestTag(unittest.TestCase):
    """matrix_manifest_problems against a scratch repository: commits c[4]..c[7] tagged checker-v4..v7 (each changes
    checker/check.py), then a commit F, then the run commit C that records F in docs/evidence/T-04d/lab-freeze.txt."""

    def setUp(self):
        saved = {k: v for k, v in os.environ.items() if k.startswith("GIT_")}
        for k in saved:
            del os.environ[k]
        self.addCleanup(os.environ.update, saved)
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.root = os.path.join(self._t.name, "repo")
        os.makedirs(self.root)
        sgit(self.root, "init", "-q")
        sgit(self.root, "config", "user.email", "test@example.invalid")
        sgit(self.root, "config", "user.name", "test")
        self.write("locks/card", "T-04d\n")
        self.write(SRC, "int main(void) { return 0; }\n")
        self.write("docs/evidence/T-04d/plan.md", "scratch\n")
        self.c = {}
        for n in (4, 5, 6, 7):
            self.write("checker/check.py", "# checker-v%d\n" % n)
            self.c[n] = self.commit("v%d" % n)
            sgit(self.root, "tag", "-a", "checker-v%d" % n, "-m", "scratch v%d" % n)
        self.write("target/sim/simd.c", "/* the lab's last change before the freeze */\n")
        self.freeze = self.commit("the lab, final")
        self.write("docs/evidence/T-04d/lab-freeze.txt", self.freeze + "\n")
        self.run_commit = self.commit("LAB_FREEZE recorded")
        saved_repo = a6_check.REPO
        a6_check.REPO = self.root
        self.addCleanup(setattr, a6_check, "REPO", saved_repo)

    def write(self, rel, text):
        p = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)

    def commit(self, msg):
        sgit(self.root, "add", "-A")
        sgit(self.root, "commit", "-q", "-m", msg)
        return sgit(self.root, "rev-parse", "HEAD")

    def manifest(self, commit=None, **over):
        """The lines `make matrix` stamps at the run commit (true ones), with `over` replacing any (None: left out)."""
        c = commit or self.run_commit
        blob = sgit(self.root, "rev-parse", "%s:%s" % (c, SRC))
        data = subprocess.run(["git", "-C", self.root, "cat-file", "blob", blob], capture_output=True,
                              env=no_git_env()).stdout
        st = {"matrix_ctl_name": NAME, "matrix_ctl_src": SRC, "matrix_ctl_src_blob": blob,
              "matrix_ctl_src_sha256": hashlib.sha256(data).hexdigest(), "matrix_ctl_bin_sha256": CTL_BIN_SHA,
              "matrix_ctl_cmd": "qcc -Vgcc_ntox86_64 -O2 -Itarget/include -o build/target/x86_64/%s %s" % (NAME, SRC),
              "lab_freeze": self.freeze, "lab_freeze_changed_files": "0",
              "checker_v7": self.c[7], "checker_v7_changed_files": "0", "ktrace_rows": "M5"}
        st.update(over)
        return "git_commit=%s\n%s%s  stage/bin/%s\n" % (
            c, "".join("%s=%s\n" % (k, v) for k, v in st.items() if v is not None), CTL_BIN_SHA, NAME)

    def problems(self, text, run_id="matrix-%s-20261120T000000Z" % NAME):
        return a6_check.matrix_manifest_problems(text, NAME, run_id)

    def refused(self, got, needle, why):
        self.assertTrue(any(needle in p for p in got), "R165: %s: not refused with %r; a6 gave %r" % (why, needle, got))

    def test_red_r165_a_run_under_checker_v7_is_accepted(self):
        got = self.problems(self.manifest())
        self.assertEqual(got, [], "R165: the true record of a run under checker-v7 must be accepted; a6 gave %r" % got)

    def test_red_r165_a_malformed_checker_tag_name_refuses(self):
        sgit(self.root, "tag", "checker-v7x", self.c[4])
        self.refused(self.problems(self.manifest()), "matrix (R165): tag checker-v7x",
                     "a malformed checker tag name is never skipped")

    def test_an_older_tag_named_where_checker_v7_reaches(self):
        got = self.problems(self.manifest(checker_v7=None, checker_v7_changed_files=None, checker_v6=self.c[6],
                                          checker_v6_changed_files="0"))
        self.refused(got, "the manifest needs exactly one checker_v7= line", "checker-v6's lines where v7 reaches")
        self.refused(got, "the manifest has checker_v6 lines", "checker-v6's lines where v7 reaches")

    def test_a_missing_tag_is_refused(self):
        got = self.problems(self.manifest(checker_v7=None, checker_v7_changed_files=None, checker_v8=self.c[7],
                                          checker_v8_changed_files="0"))
        self.refused(got, "the manifest has checker_v8 lines", "a tag checker-v8 that does not exist")
        sgit(self.root, "tag", "-d", "checker-v7")
        got = self.problems(self.manifest())
        self.refused(got, "the manifest has checker_v7 lines; this run's checker tag lines are checker_v6's",
                     "checker-v7's lines after the tag is gone")

    def test_a_tag_that_does_not_reach_the_run_is_refused(self):
        side = sgit(self.root, "rev-parse", "HEAD")
        sgit(self.root, "tag", "-d", "checker-v7")
        sgit(self.root, "checkout", "-q", "-b", "side", self.c[6])
        self.write("checker/check.py", "# checker-v7 on a side line\n")
        v7side = self.commit("v7 on a side line")
        sgit(self.root, "tag", "-a", "checker-v7", "-m", "side v7")
        sgit(self.root, "checkout", "-q", "-")
        self.assertEqual(sgit(self.root, "rev-parse", "HEAD"), side)
        got = self.problems(self.manifest(checker_v7=v7side))
        self.refused(got, "this run's checker tag lines are checker_v6's", "checker-v7 off the run's line")

    def test_the_tag_must_name_the_commit_it_resolves_to(self):
        got = self.problems(self.manifest(checker_v7=self.c[6]))
        self.refused(got, "matrix (R147 F-8): checker_v7=%s, but tag checker-v7 resolves to %s" % (self.c[6], self.c[7]),
                     "checker_v7 naming checker-v6's commit")

    def test_a_checker_file_changed_since_the_tag(self):
        self.write("checker/check.py", "# changed after checker-v7\n")
        self.write("docs/evidence/T-04d/lab-freeze.txt", self.freeze + "\n")
        c = self.commit("a checker change after the tag")
        got = self.problems(self.manifest(commit=c))
        self.refused(got, "matrix (S2): checker_v7_changed_files=0, but 1 file(s)", "a checker file changed after v7")

    def test_a_committed_checker_v4_run_must_derive_checker_v4(self):
        run_id = sorted(a6_check.MATRIX_V4_RUNS)[0]
        self.refused(self.problems(self.manifest(), run_id=run_id), "matrix (R165): run %s" % run_id,
                     "a MATRIX_V4_RUNS run whose commit checker-v7 reaches")

    def test_red_r165_only_tags_from_checker_v4_count(self):
        for n in (4, 5, 6, 7):
            sgit(self.root, "tag", "-d", "checker-v%d" % n)
        for n in (1, 2, 3):
            sgit(self.root, "tag", "-a", "checker-v%d" % n, "-m", "old", self.c[4])
        got = self.problems(self.manifest(checker_v7=None, checker_v7_changed_files=None, checker_v4="none",
                                          checker_v4_changed_files="none"))
        self.assertEqual(got, [], "R165: checker-v1..v3 predate the freeze lines; the none record stands: %r" % got)


class CommittedMatrixRuns(unittest.TestCase):
    """Every committed matrix run carries the lines of the newest checker tag (N >= 4) that reaches its commit,
    computed here from git directly (not through a6): the record R165's rule must accept."""

    def test_each_committed_run_carries_its_derived_tag(self):
        env = no_git_env()

        def g(*args):
            return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, env=env, text=True)
        tags = [t for t in g("tag", "--list", "checker-v*").stdout.split() if t]
        seen = 0
        for card in sorted(os.listdir(os.path.join(REPO, "docs", "evidence"))):
            runs = os.path.join(REPO, "docs", "evidence", card, "runs")
            for name in sorted(os.listdir(runs)) if os.path.isdir(runs) else ():
                if not name.startswith("matrix-"):
                    continue
                with open(os.path.join(runs, name, "deploy-manifest.txt"), encoding="latin-1") as f:
                    man = f.read()
                c = next(l.split("=", 1)[1] for l in man.splitlines() if l.startswith("git_commit="))
                best = 0
                for t in tags:
                    n = int(t[len("checker-v"):])
                    tc = g("rev-parse", "%s^{commit}" % t).stdout.strip()
                    if n >= 4 and g("merge-base", "--is-ancestor", tc, c).returncode == 0:
                        best = max(best, n)
                key = "checker_v%d" % (best or 4)
                self.assertRegex(man, r"(?m)^%s=" % key, "R165: %s should carry %s lines" % (name, key))
                self.assertEqual(name in a6_check.MATRIX_V4_RUNS, best in (0, 4), "R165: " + name)
                seen += 1
        self.assertGreaterEqual(seen, 11, "R165: the committed matrix runs were not found")


if __name__ == "__main__":
    unittest.main()
