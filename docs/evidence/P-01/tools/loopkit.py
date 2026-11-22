"""P-01: shared helpers for the tools/loop tests (process tooling, not lab code).

Every test works in a scratch folder at a fixed path under build/p01-tests/ (removed and remade per test), with HOME
pointed at a scratch home inside it, so nothing outside build/ is read or written: not the real mirror, not
~/.crashlab-loop.conf, ~/.crashlab-loop-state or ~/.crashlab-loop.log. The scripts under test are copied from this
checkout's tools/loop/ into a small scratch git repository, because lead-sync.sh archives the HEAD of the repository
it lives in (the real one is about 515 MB).
"""

import hashlib
import os
import shutil
import subprocess
import time

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
LOOP = os.path.join(ROOT, "tools", "loop")
SCRATCH_TOP = os.path.join(ROOT, "build", "p01-tests")


def clean_env(home, **extra):
    """The environment for a script under test: no GIT_* variable (the harness injects some), HOME = home."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["HOME"] = home
    env.update(extra)
    return env


def sha_tree(top):
    """{relative path: sha256} of every regular file under top (and 'L <target>' for a symlink)."""
    out = {}
    for d, dirs, files in os.walk(top):
        dirs.sort()
        for name in sorted(files):
            p = os.path.join(d, name)
            rel = os.path.relpath(p, top)
            if os.path.islink(p):
                out[rel] = "L " + os.readlink(p)
            else:
                with open(p, "rb") as f:
                    out[rel] = hashlib.sha256(f.read()).hexdigest()
    return out


class Scratch:
    """A scratch folder build/p01-tests/<name>/ with home/, a git repo repo/ holding tools/loop/, and mirror/."""

    def __init__(self, name):
        assert name and "/" not in name and name not in (".", "..")
        os.makedirs(SCRATCH_TOP, exist_ok=True)
        self.top = os.path.join(SCRATCH_TOP, name)
        assert self.top.startswith(SCRATCH_TOP + os.sep)
        if os.path.lexists(self.top):
            shutil.rmtree(self.top)
        os.makedirs(self.top)
        self.home = os.path.join(self.top, "home")
        self.repo = os.path.join(self.top, "repo")
        self.mirror = os.path.join(self.top, "mirror")
        os.makedirs(self.home)
        os.makedirs(self.repo)
        self.env = clean_env(self.home)

    def git(self, *args, check=True):
        return subprocess.run(["git", "-C", self.repo, "-c", "user.name=p01-test", "-c",
                               "user.email=p01-test@example.invalid", "-c", "commit.gpgsign=false", *args],
                              env=self.env, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=check,
                              timeout=120)

    def make_repo(self, files=None):
        """A repo with tools/loop/ (copied from this checkout) plus files {path: text}, one commit. Returns HEAD."""
        self.git("init", "-q", "-b", "master")
        shutil.copytree(LOOP, os.path.join(self.repo, "tools", "loop"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        for path, text in (files or {"README.md": "scratch repo\n", "docs/a.txt": "a\n"}).items():
            self.write(os.path.join(self.repo, path), text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "scratch one")
        return self.head()

    def head(self):
        return self.git("rev-parse", "HEAD").stdout.strip()

    @staticmethod
    def write(path, text, mode=None):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        if mode is not None:
            os.chmod(path, mode)

    def run(self, script, *args, cwd=None, env=None, timeout=120, input=None):
        """Run tools/loop/<script> of the scratch repo with bash; returns CompletedProcess (text). stdin is
        /dev/null unless input (text) is given."""
        extra = {"input": input} if input is not None else {"stdin": subprocess.DEVNULL}
        return subprocess.run(["bash", os.path.join(self.repo, "tools", "loop", script), *args],
                              cwd=cwd or self.repo, env=env or self.env, capture_output=True, text=True,
                              timeout=timeout, **extra)

    def conf(self, mirror):
        self.write(os.path.join(self.home, ".crashlab-loop.conf"), "mirror=%s\n" % mirror)


def wait_for(pred, seconds=60.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if pred():
            return True
        time.sleep(0.2)
    return pred()
