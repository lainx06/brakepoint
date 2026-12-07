#!/usr/bin/env python3
"""T-11b step 4 (R379 item 5): the red run of step 4's two new test modules on the code before step 4. A shared clone
under build/t11b/s4/red4 (a fixed path, emptied first; `git clone -q --shared`, since test_t11b_simd_source.py reads
git: simd.c at BEFORE), its target/ checked out at REV (default bf83b45, the commit step 4 starts from), then the
working tree's tests/host/ copied over the clone's (step 4's tests and drivers). In the clone:
`python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p <module>` for
test_t11b_reject.py (A5) and test_t11b_simd_source.py, environment PATH and HOME only. The tests build their drivers
with gcc into fresh temporary folders: a clean build. The clone is removed after the run (about 650 MB).
Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step4/red_copy.py [REV]

Prints REV's commit, the sha256 of the clone's target/include/sim_core.h and target/sim/simd.c beside REV's blobs,
of each step-4 test file, then each run's output and exit. Last line: RED exit=<largest> modules=<n>. Exit: that
code (1 when a test fails, as a red run must), 2 on a usage fault."""

import hashlib
import os
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
ROOT = os.path.join(REPO, "build", "t11b", "s4", "red4")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
MODULES = ("test_t11b_reject.py", "test_t11b_simd_source.py")
CODE = ("target/include/sim_core.h", "target/sim/simd.c")
SHOW = ("tests/host/t11b_host.c", "tests/host/test_t11b_reject.py", "tests/host/test_t11b_simd_source.py")


def git(args, text=True):
    p = subprocess.run(["git"] + args, capture_output=True, env=ENV, timeout=600, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise SystemExit("red_copy: git %s: exit %d: %s" % (args[0], p.returncode, p.stderr.decode()[:300]))
    return p.stdout.decode() if text else p.stdout


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main(argv):
    if len(argv) > 1 or any(k.startswith("GIT_") for k in os.environ):
        print(__doc__, file=sys.stderr)
        return 2
    rev = argv[0] if argv else "bf83b45"
    commit = git(["-C", REPO, "rev-parse", "--verify", rev + "^{commit}"]).strip()
    print("red_copy: REV %s = %s" % (rev, commit))
    if os.path.lexists(ROOT):
        shutil.rmtree(ROOT)
    os.makedirs(os.path.dirname(ROOT), exist_ok=True)
    git(["clone", "-q", "--shared", REPO, ROOT])
    git(["-C", ROOT, "checkout", "-q", commit, "--", "target"])
    shutil.rmtree(os.path.join(ROOT, "tests", "host"))
    shutil.copytree(os.path.join(REPO, "tests", "host"), os.path.join(ROOT, "tests", "host"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    for p in CODE:
        with open(os.path.join(ROOT, p), "rb") as f:
            mine = sha(f.read())
        theirs = sha(git(["-C", REPO, "show", "%s:%s" % (commit, p)], text=False))
        print("red_copy: clone %s sha256 %s (REV's blob %s: %s)" % (p, mine, theirs[:12], "same" if mine == theirs
                                                                     else "DIFFERENT"))
        if mine != theirs:
            return 2
    for p in SHOW:
        with open(os.path.join(ROOT, p), "rb") as f:
            print("red_copy: %s sha256 %s" % (p, sha(f.read())))
    worst = 0
    for m in MODULES:
        cmd = [sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-v", "-s",
               "tests/host", "-t", "tests/host", "-p", m]
        print("$ (in the clone) python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t "
              "tests/host -p %s" % m)
        sys.stdout.flush()
        p = subprocess.run(cmd, cwd=ROOT, env=ENV, capture_output=True, timeout=1800, stdin=subprocess.DEVNULL)
        out = (p.stdout + p.stderr).decode("utf-8", "replace").replace(ROOT + os.sep, "<clone>/")
        sys.stdout.write(out)
        print("=== %s exit=%d" % (m, p.returncode))
        worst = max(worst, p.returncode)
    shutil.rmtree(ROOT)
    print("RED exit=%d modules=%d" % (worst, len(MODULES)))
    return worst


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
