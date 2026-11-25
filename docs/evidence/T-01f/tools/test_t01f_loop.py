"""T-01f (plan docs/evidence/T-01f/plan.md 1.3 and section 2, rulings R286-R288, Q7): tools/loop/review.sh and
tools/loop/common.sh write the home folder as ~ without making HOME sed program text. The scripts under test are
copies of this checkout's tools/loop/ in a scratch git repository (review.sh archives the repository it lives in);
every program runs with an environment built here (PATH, HOME, LC_ALL and the git settings named below), never the
caller's, so this file does not use P-01's loopkit.clean_env (which copies the caller's environment). P-01's fake
`codex` and its help text come from docs/evidence/P-01/tools/test_loop_review.py, imported as a module.

  FB1r   review.sh with P-01's fake codex and HOME a real folder whose name holds a sed `e` command
  FB1s   common.sh's loop_show with that HOME             FB1sb  loop_show only cuts the home folder itself
Red on the start commit 214db3d for the named reason, green after. Every failure message starts with its tag."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.realpath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "docs", "evidence", "P-01", "tools"))
import test_loop_review as p01_review  # noqa: E402  (HELP and FAKE only; imported as a module, its tests not run)

GIT_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}


def sed_home(prefix, marker):
    """a HOME whose text makes sed's `s#HOME#~#g` (and `s#^HOME#~#`) run `touch MARKER` (T-01e D1h's form)"""
    return "%s/h#b#;e touch %s;s#c" % (prefix, marker)


class Loop(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.top = os.path.realpath(self._t.name)
        self.markers = os.path.join(self.top, "markers")
        os.makedirs(self.markers)

    def tearDown(self):
        self._t.cleanup()

    def write(self, path, text, mode=None):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        if mode is not None:
            os.chmod(path, mode)

    def env(self, home, path="/usr/bin:/bin"):
        return dict(GIT_ENV, PATH=path, HOME=home, LC_ALL="C")


class FB1r(Loop):
    def test_fb1r_review_with_a_home_holding_a_sed_command(self):
        m = os.path.join(self.markers, "fb1r")
        home = sed_home(self.top, m)
        os.makedirs(home)
        repo = os.path.join(self.top, "repo")
        os.makedirs(repo)
        env = self.env(home)
        git = lambda *a: subprocess.run(["/usr/bin/git", "-C", repo, "-c", "user.name=t01f-test", "-c",   # noqa: E731
                                         "user.email=t01f-test@example.invalid", "-c", "commit.gpgsign=false"] + list(a),
                                        env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                        check=True, timeout=120)
        git("init", "-q", "-b", "master")
        shutil.copytree(os.path.join(ROOT, "tools", "loop"), os.path.join(repo, "tools", "loop"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        self.write(os.path.join(repo, "README.md"), "r\n")
        self.write(os.path.join(repo, "docs", "x.md"), "x\n")
        git("add", "-A")
        git("commit", "-q", "-m", "scratch one")
        head = git("rev-parse", "HEAD").stdout.strip()
        bin_ = os.path.join(self.top, "bin")
        self.write(os.path.join(bin_, "help.txt"), p01_review.HELP)
        self.write(os.path.join(bin_, "codex"), p01_review.FAKE, 0o755)
        self.write(os.path.join(home, ".codex", "config.toml"), 'model = "fake-model"\nmodel_reasoning_effort = "low"\n')
        prompt = os.path.join(self.top, "prompt.txt")
        self.write(prompt, "Say hello in one line.\n")
        p = subprocess.run(["/bin/bash", os.path.join(repo, "tools", "loop", "review.sh"), "R-1", head, prompt, "codex"],
                           cwd=repo, env=self.env(home, bin_ + ":/usr/bin:/bin"), stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=300)
        self.assertFalse(os.path.exists(m), "FB1r: HOME's text ran as code in review.sh (marker made; exit %d)"
                         % p.returncode)
        self.assertEqual(p.returncode, 0, "FB1r: review.sh failed\n" + p.stdout + p.stderr)
        raw = os.path.join(repo, "docs", "evidence", "reviews", "raw", "R-1")
        names = sorted(os.listdir(raw))
        self.assertIn("codex-events.jsonl", names, "FB1r: no codex-events.jsonl in %r" % names)
        for n in names:
            with open(os.path.join(raw, n), encoding="utf-8", errors="replace") as f:
                self.assertNotIn(home, f.read(), "FB1r: the home folder is in %s" % n)
        with open(os.path.join(raw, "codex-events.jsonl"), encoding="utf-8") as f:
            self.assertIn('"cwd":"~/breaker/R-1"', f.read(), "FB1r: the clone's path is not written with ~")


class FB1s(Loop):
    def show(self, home, *paths):
        copy = os.path.join(self.top, "loop", "tools", "loop", "common.sh")
        os.makedirs(os.path.dirname(copy), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, "tools", "loop", "common.sh"), copy)
        code = '. "$1"; shift; for p in "$@"; do loop_show "$p"; printf "\\n"; done'
        p = subprocess.run(["/bin/bash", "--norc", "-c", code, "fb1s", copy] + list(paths), cwd=self.top,
                           env=self.env(home), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout.split("\n")[:-1], p.stderr

    def test_fb1s_loop_show_with_a_home_holding_a_sed_command(self):
        m = os.path.join(self.markers, "fb1s")
        home = sed_home("", m)
        rc, out, err = self.show(home, home + "/x")
        self.assertFalse(os.path.exists(m), "FB1s: HOME's text ran as code in loop_show (marker made)")
        self.assertEqual(out, ["~/x"], "FB1s: loop_show printed %r (%s)" % (out, err))

    def test_fb1sb_loop_show_cuts_only_the_home_folder(self):
        rc, out, err = self.show("/a/b", "/a/bc", "/a/b", "/a/b/c", "/elsewhere")
        self.assertEqual(out, ["/a/bc", "~", "~/c", "/elsewhere"], "FB1sb: loop_show with HOME=/a/b printed %r (%s)"
                         % (out, err))


if __name__ == "__main__":
    unittest.main()
