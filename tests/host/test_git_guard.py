"""T-01b scope 1 (finding E-02): host/src_stamp.py's git-environment guard, and the git blob stamp that `make target`
and `make image` write, which doesn't trust `git status`. Runs in a scratch git repository (scratch_repo.py)."""

import os
import subprocess
import sys
import tempfile
import unittest

from scratch_repo import REPO, ScratchRepo, kv

SCRIPT = os.path.join(REPO, "host", "src_stamp.py")
sys.path.insert(0, os.path.join(REPO, "host"))
import src_stamp  # noqa: E402

SECRET = "VALUE_MUST_NOT_BE_PRINTED"


class RepoCase(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._t.name)

    def tearDown(self):
        self._t.cleanup()

    def stamp_py(self, *args, extra_env=None, cwd=None):
        return self.r.run([sys.executable, "-I", SCRIPT] + list(args), extra_env, cwd)

    def assume_unchanged_edit(self, rel, text="/* hidden edit */\n"):
        self.r.git("update-index", "--assume-unchanged", rel)
        self.r.append(rel, text)
        self.assertEqual(self.r.git("status", "--porcelain"), "", "git status should not show the edit")


class TestCheckEnv(RepoCase):
    def test_clean_environment_passes(self):
        rc, out = self.stamp_py("check-env", self.r.repo)
        self.assertEqual((rc, out), (0, ""))

    def test_each_redirecting_variable_is_refused_by_name_only(self):
        for var in src_stamp.REDIRECT_VARS:
            for value in (SECRET, ""):
                with self.subTest(var=var, value=value):
                    rc, out = self.stamp_py("check-env", self.r.repo, extra_env={var: value})
                    self.assertEqual(rc, 1, out)
                    self.assertIn("%s is set" % var, out)
                    self.assertNotIn(SECRET, out)

    def test_injected_config_outside_the_allowed_sections_is_refused(self):
        for key in ("core.worktree", "core.excludesFile", "status.showUntrackedFiles", "core.fsmonitor",
                    "include.path", "safe.directoryx"):
            with self.subTest(key=key):
                env = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": key, "GIT_CONFIG_VALUE_0": SECRET}
                rc, out = self.stamp_py("check-env", self.r.repo, extra_env=env)
                self.assertEqual(rc, 1, out)
                self.assertIn("injected git config key %s is not allowed" % key, out)
                self.assertNotIn(SECRET, out)
                env = {"GIT_CONFIG_COUNT": "0", "GIT_CONFIG_PARAMETERS": "'%s'='%s'" % (key, SECRET)}
                rc, out = self.stamp_py("check-env", self.r.repo, extra_env=env)
                self.assertEqual(rc, 1, out)
                self.assertNotIn(SECRET, out)

    def test_allowed_injected_keys_pass(self):
        env = {"GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": "*",
               "GIT_CONFIG_KEY_1": "http.proxyAuthMethod", "GIT_CONFIG_VALUE_1": "basic",
               "GIT_CONFIG_PARAMETERS": "'credential.http://127.0.0.1:9.helper'='x' 'http.proxy'='y'"}
        rc, out = self.stamp_py("check-env", self.r.repo, extra_env=env)
        self.assertEqual((rc, out), (0, ""))

    def test_malformed_injection_is_refused(self):
        for env in ({"GIT_CONFIG_COUNT": "x"}, {"GIT_CONFIG_COUNT": "-1"},
                    {"GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": "*"},
                    {"GIT_CONFIG_COUNT": "0", "GIT_CONFIG_PARAMETERS": "'unterminated"}):
            with self.subTest(env=env):
                env = dict({"GIT_CONFIG_PARAMETERS": "", "GIT_CONFIG_KEY_1": None}, **env)
                rc, out = self.stamp_py("check-env", self.r.repo, extra_env=env)
                self.assertEqual(rc, 1, out)

    def test_probe_injected_config_quiets_git_status(self):
        # Why injected config is refused at all: these two keys hide an untracked file from `git status` and from
        # `git ls-files --others --exclude-standard` (the stamp's git_untracked_target_files), without GIT_DIR or
        # GIT_WORK_TREE. (An injected core.worktree did not redirect git status in git 2.43; it is refused anyway.)
        self.r.write("target/hello/new.c", "int n;\n")
        self.assertIn("?? target/hello/new.c", self.r.git("status", "--porcelain"))
        excl = os.path.join(self.r.root, "excl")
        with open(excl, "w") as f:
            f.write("*.c\n")
        for key, value in (("status.showUntrackedFiles", "no"), ("core.excludesFile", excl)):
            env = dict(os.environ, GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0=key, GIT_CONFIG_VALUE_0=value,
                       GIT_CONFIG_PARAMETERS="")
            st = subprocess.run(["git", "-C", self.r.repo, "status", "--porcelain"], env=env, capture_output=True,
                                text=True, timeout=60).stdout
            with self.subTest(key=key):
                self.assertEqual(st, "")

    def test_subdirectory_as_root_is_refused(self):
        rc, out = self.stamp_py("check-env", self.r.path("host"))
        self.assertEqual(rc, 1, out)
        self.assertIn("is not the top folder", out)

    def test_other_subcommands_also_refuse(self):
        rc, out = self.stamp_py("tree", self.r.repo, "target/", extra_env={"GIT_DIR": SECRET})
        self.assertEqual(rc, 1, out)
        self.assertIn("GIT_DIR is set", out)


class TestBlobs(RepoCase):
    def tree(self):
        rc, out = self.stamp_py("tree", self.r.repo, "target/")
        self.assertEqual(rc, 0, out)
        return out

    def test_blob_hash_is_gits(self):
        sha = subprocess.run(["git", "-C", self.r.repo, "rev-parse", "HEAD:target/hello/hello.c"],
                             capture_output=True, text=True, check=True).stdout.strip()
        with open(self.r.path("target/hello/hello.c"), "rb") as f:
            self.assertEqual(src_stamp.blob_sha1(f.read()), sha)

    def test_clean_tree(self):
        k = kv(self.tree())
        self.assertEqual((k["src_blob_files"], k["src_blob_mismatches"]), ("6", "0"))

    def test_kinds_of_mismatch(self):
        self.r.append("target/hello/hello.c", "/* edit */\n")
        self.r.write("target/hello/extra.ignored.c", "int e;\n")       # ignored by .gitignore: git won't list it
        os.remove(self.r.path("target/secpol/policy.txt"))
        os.symlink("../include/x.h", self.r.path("target/motor/link.h"))
        out = self.tree()
        self.assertIn("target/hello/hello.c DIFF", out)
        self.assertIn("target/hello/extra.ignored.c EXTRA", out)
        self.assertIn("target/secpol/policy.txt MISSING", out)
        self.assertIn("target/motor/link.h SYMLINK", out)
        self.assertEqual(kv(out)["src_blob_mismatches"], "4")
        self.assertEqual(self.r.git("ls-files", "--others", "--exclude-standard", "--", "target/").strip(),
                         "target/motor/link.h")

    def test_dir_stands_in_for_the_prefix(self):
        copy = os.path.join(self.r.root, "copy")
        subprocess.run(["cp", "-a", self.r.path("target"), copy], check=True)
        rc, out = self.stamp_py("tree", self.r.repo, "target/", "--dir", copy)
        self.assertEqual(kv(out)["src_blob_mismatches"], "0", out)
        with open(os.path.join(copy, "hello", "hello.c"), "a") as f:
            f.write("x\n")
        rc, out = self.stamp_py("tree", self.r.repo, "target/", "--dir", copy)
        self.assertIn("target/hello/hello.c DIFF", out)

    def test_prefix_missing_in_head_is_an_error(self):
        rc, out = self.stamp_py("tree", self.r.repo, "nothing/")
        self.assertEqual(rc, 1, out)
        self.assertIn("HEAD has no file under nothing/", out)

    def test_staged_and_tracked(self):
        self.r.append("README", "edit\n")
        rc, out = self.stamp_py("staged", self.r.repo, "README=README", "target/include/x.h=target/include/x.h",
                                "nope=target/include/x.h", "README=not/in/head")
        self.assertEqual(rc, 0, out)
        self.assertIn("README README DIFF", out)
        self.assertIn("target/include/x.h target/include/x.h ok", out)
        self.assertIn("target/include/x.h nope MISSING", out)
        self.assertIn("not/in/head README NOT_IN_HEAD", out)
        self.assertEqual(kv(out)["stage_blob_mismatches"], "3")
        rc, out = self.stamp_py("tracked", self.r.repo)
        self.assertIn("tracked_blob README DIFF", out)
        self.assertEqual(kv(out)["tracked_blob_mismatches"], "1")


class TestMakeTarget(RepoCase):
    def test_clean_build_stamp(self):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, out)
        k = kv(self.r.stamp())
        self.assertEqual((k["mutant"], k["git_modified_tracked_files"], k["src_blob_files"], k["src_blob_mismatches"],
                          k["mutant_patch_blob"]), ("none", "0", "6", "0", "none"))
        self.assertIn("src_blob ", self.r.stamp())

    def test_codex_e02_git_work_tree_is_refused(self):
        clean = os.path.join(self.r.root, "clean-worktree")
        self.r.git("checkout-index", "--all", "--force", "--prefix=" + clean + "/")
        self.r.append("target/hello/hello.c", "/* BREAKER_DIRTY_TREE_SENTINEL */\n")
        rc, out = self.r.make("target", extra_env={"GIT_WORK_TREE": clean})
        self.assertNotEqual(rc, 0, out)
        self.assertIn("GIT_WORK_TREE is set", out)
        self.assertFalse(os.path.exists(self.r.path("build/target/build-stamp.txt")))
        self.assertFalse(os.path.exists(self.r.path("build/target/x86_64/hello")))

    def test_assume_unchanged_edit_is_counted(self):
        self.assume_unchanged_edit("target/hello/hello.c")
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, out)
        k = kv(self.r.stamp())
        self.assertEqual(k["git_modified_tracked_files"], "0")      # git status is fooled ...
        self.assertEqual(k["src_blob_mismatches"], "1")             # ... the blob stamp is not
        self.assertRegex(self.r.stamp(), r"(?m)^src_blob [0-9a-f]{40} target/hello/hello.c DIFF$")

    def test_ignored_extra_source_is_counted(self):
        self.r.write("target/hello/extra.ignored.c", "int e;\n")
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, out)
        k = kv(self.r.stamp())
        self.assertEqual((k["git_untracked_target_files"], k["src_blob_mismatches"]), ("0", "1"))

    def test_source_changed_during_the_build_is_refused(self):
        rc, out = self.r.make("target", extra_env={"FAKE_QCC_TOUCH": self.r.path("target/include/x.h")})
        self.assertNotEqual(rc, 0, out)
        self.assertIn("changed during the build", out)
        self.assertFalse(os.path.exists(self.r.path("build/target/build-stamp.txt")))

    def test_mutant_build_records_the_patch(self):
        rc, out = self.r.make("target", "MUTANT=m1")
        self.assertEqual(rc, 0, out)
        stamp = self.r.stamp()
        k = kv(stamp)
        self.assertEqual((k["mutant"], k["src_blob_mismatches"]), ("m1", "0"))
        self.assertRegex(k["mutant_patch_blob"], r"^[0-9a-f]{40}$")
        self.assertRegex(stamp, r"(?m)^mutant_src_blob [0-9a-f]{40} target/hello/hello.c DIFF$")
        with open(self.r.path("build/target/x86_64/hello")) as f:
            self.assertIn("return X + 9;", f.read())

    def test_mutant_on_a_hidden_dirty_tree_is_refused(self):
        self.assume_unchanged_edit("target/motor/motor.c")      # git diff/ls-files see nothing (R16 checks pass)
        rc, out = self.r.make("target", "MUTANT=m1")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("differs from HEAD before the patch", out)

    def test_mutant_with_an_uncommitted_patch_is_refused(self):
        self.assume_unchanged_edit("docs/evidence/T-01/mutants/m1.patch", "\n")
        rc, out = self.r.make("target", "MUTANT=m1")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("differs from HEAD's blob", out)


class TestMakeImage(RepoCase):
    def build(self, profile="hello"):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, out)
        rc, out = self.r.make("image", "PROFILE=%s" % profile)
        self.assertEqual(rc, 0, out)
        return self.r.manifest()

    def test_staged_files_match_head(self):
        man = self.build("secpol")
        self.assertEqual(kv(man)["stage_blob_mismatches"], "0")
        for repo_path, staged in (("target/image/autorun.sh", "stage/autorun.sh"),
                                  ("target/image/post_start.custom", "local/snippets/post_start.custom"),
                                  ("target/secpol/policy.txt", "stage/policy.txt")):
            self.assertRegex(man, r"(?m)^stage_blob [0-9a-f]{40} %s %s ok$" % (repo_path, staged))
        self.assertEqual(kv(man)["src_blob_mismatches"], "0")    # the stamp is copied in (R20)

    def test_hidden_edit_of_a_staged_file_is_counted(self):
        self.assume_unchanged_edit("target/image/autorun.sh", "echo hidden\n")
        man = self.build()
        self.assertEqual(kv(man)["stage_blob_mismatches"], "1")
        self.assertRegex(man, r"(?m)^stage_blob [0-9a-f]{40} target/image/autorun.sh stage/autorun.sh DIFF$")

    def test_image_refuses_a_redirected_git(self):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, out)
        rc, out = self.r.make("image", "PROFILE=hello", extra_env={"GIT_INDEX_FILE": SECRET})
        self.assertNotEqual(rc, 0, out)
        self.assertIn("GIT_INDEX_FILE is set", out)
        self.assertNotIn(SECRET, out)


class TestA5Refuses(RepoCase):
    def test_codex_e02_a5_with_git_work_tree_is_refused(self):
        clean = os.path.join(self.r.root, "clean-worktree")
        self.r.git("checkout-index", "--all", "--force", "--prefix=" + clean + "/")
        self.r.write("README", "")
        rc, out = self.r.run([self.r.path("host/a5-check.sh")], extra_env={"GIT_WORK_TREE": clean})
        self.assertEqual(rc, 1, out)
        self.assertIn("GIT_WORK_TREE is set", out)
        self.assertNotIn("A5 PASS", out)


if __name__ == "__main__":
    unittest.main()
