"""checker-v7 beside the checker (T-12b step 15; plan section 6: the v7-beside-v8 comparisons read v7 from the tag's
objects). From the swap on, checker/, host/evidence.py and host/a6_check.py are checker-v8's, so a test that compares
the two needs checker-v7 from the tag `checker-v7`.

    V7 = v7_side.folder()      # made at the first call, removed when the process ends

V7 is a scratch `git clone --shared --no-checkout` of this checkout, sparse (checker, host, locks, target, tests and
the top folder's files), checked out at this checkout's HEAD commit, in which checker/ (the whole folder),
host/evidence.py and host/a6_check.py are then the tag's own (`git checkout checker-v7 -- ...` after `git rm` of the
folder). So checker-v7's programs run there as they ran in this checkout before the swap: the same other host files,
the same replay driver, the same fixtures. Every git call runs without GIT_* variables and without system or global
config (R43). Nothing is written into this checkout.

    v7_side.baseline_text()    # checker-v7's baseline, tests/baseline/verdicts.json as BASELINE_COMMIT holds it

BASELINE_COMMIT is the owner's checker-v7 baseline commit (the one the baseline gate ran from until the swap). A test
that used the baseline as a record of checker-v7's verdicts reads it from there: the file in the tree becomes
checker-v8's at the owner's baseline step."""

import atexit
import os
import shutil
import subprocess
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", ".."))
TAG = "checker-v7"
BASELINE_COMMIT = "fbc7860d4ed33a72640e1a640c97d865e23f1854"
BASELINE_PATH = "tests/baseline/verdicts.json"
SPARSE = ("checker", "host", "locks", "target", "tests")
TAGS_OWN = ("checker", "host/evidence.py", "host/a6_check.py")
_made = []


def git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return env


def git(where, *args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", where] + list(args), capture_output=True, text=True,
                       env=git_env(), stdin=subprocess.DEVNULL, timeout=300)
    if p.returncode != 0:
        raise RuntimeError("v7_side: git %s: exit %d: %s" % (" ".join(args[:3]), p.returncode, p.stderr.strip()[:300]))
    return p.stdout


def baseline_text():
    """checker-v7's baseline, read from git's objects (never the working tree)."""
    return git(REPO, "show", "%s:%s" % (BASELINE_COMMIT, BASELINE_PATH))


def folder():
    """The scratch clone's path (see the module's text); the same one for every call in a process."""
    if _made:
        return _made[0]
    top = tempfile.mkdtemp(prefix="v7-side-")
    atexit.register(shutil.rmtree, top, True)
    clone = os.path.join(top, "v7")
    head = git(REPO, "rev-parse", "HEAD^{commit}").strip()
    git(REPO, "rev-parse", "--verify", "-q", "refs/tags/%s^{commit}" % TAG)
    git(top, "clone", "-q", "--shared", "--no-checkout", REPO, clone)
    git(clone, "sparse-checkout", "set", "--cone", *SPARSE)
    git(clone, "checkout", "-q", "--detach", head)
    git(clone, "rm", "-r", "-q", "--", "checker")
    git(clone, "checkout", "-q", "refs/tags/%s" % TAG, "--", *TAGS_OWN)
    for path in TAGS_OWN:     # what is on disk is the tag's, file by file
        if git(clone, "diff", "--name-only", "refs/tags/%s" % TAG, "--", path).strip():
            raise RuntimeError("v7_side: %s is not %s's in the scratch clone" % (path, TAG))
    _made.append(clone)
    return clone
