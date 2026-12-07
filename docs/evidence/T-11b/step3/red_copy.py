#!/usr/bin/env python3
"""T-11b step 3: the red run of the committed tests on the code before step 3 (CLAUDE.md lesson P-01c: a red run holds
the test files that are committed). A copy under build/t11b/s3/red3 (a fixed path, emptied first): target/ and
docs/scenario-format.md from git's tree at REV (default HEAD; read by `git archive`, never the working tree), and the
working tree's tests/host/ (the step's tests, drivers and model). Then, in the copy, the step's two red-first modules:
`python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p
'test_t11b_[ag][el]*.py'` (test_t11b_allow.py and test_t11b_gen.py), environment PATH and HOME only. A7
(test_t11b_unchanged.py) is not red-first and reads git, which a copy is not: red-1.txt holds it passing on the old
code. Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/step3/red_copy.py [REV]

Prints REV's commit, the sha256 of the copy's code headers and of each step-3 test file, then the run's output. Exit:
the run's exit code (1 when a test fails, as a red run must), 2 on a usage fault."""

import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
ROOT = os.path.join(REPO, "build", "t11b", "s3", "red3")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
SHOW = ("target/include/sim_core.h", "target/include/sim_scenario.h", "target/include/sim_allow.h",
        "tests/host/sim_model.py", "tests/host/t11b_host.c", "tests/host/test_t11b_gen.py",
        "tests/host/test_t11b_allow.py", "tests/host/test_t11b_unchanged.py")


def git(args, text=True):
    p = subprocess.run(["git", "-C", REPO] + args, capture_output=True, env=ENV, timeout=300, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        raise SystemExit("red_copy: git %s: exit %d: %s" % (args[0], p.returncode, p.stderr.decode()[:300]))
    return p.stdout.decode() if text else p.stdout


def main(argv):
    if len(argv) > 1 or any(k.startswith("GIT_") for k in os.environ):
        print(__doc__, file=sys.stderr)
        return 2
    rev = git(["rev-parse", "--verify", (argv or ["HEAD"])[0] + "^{commit}"]).strip()
    if os.path.lexists(ROOT):
        shutil.rmtree(ROOT)
    os.makedirs(ROOT)
    blob = git(["archive", "--format=tar", rev, "target", "docs/scenario-format.md"], text=False)
    with tarfile.open(fileobj=io.BytesIO(blob)) as t:
        t.extractall(ROOT, filter="data")
    shutil.copytree(os.path.join(REPO, "tests", "host"), os.path.join(ROOT, "tests", "host"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    print("red_copy: target/ and docs/scenario-format.md at %s; tests/host/ from the working tree" % rev)
    for p in SHOW:
        f = os.path.join(ROOT, p)
        if os.path.exists(f):
            with open(f, "rb") as fh:
                print("red_copy: %s  %s" % (hashlib.sha256(fh.read()).hexdigest(), p))
        else:
            print("red_copy: (not in the copy)  %s" % p)
    cmd = [sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-v", "-s",
           "tests/host", "-t", "tests/host", "-p", "test_t11b_[ag][el]*.py"]
    print("$ (in the copy) python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host "
          "-t tests/host -p 'test_t11b_[ag][el]*.py'")
    sys.stdout.flush()
    p = subprocess.run(cmd, env=ENV, cwd=ROOT, timeout=3000, stdin=subprocess.DEVNULL)
    print("red_copy: exit %d" % p.returncode)
    return p.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
