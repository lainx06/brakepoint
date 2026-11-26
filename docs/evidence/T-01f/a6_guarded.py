#!/usr/bin/env python3
"""T-01f A6, the part docs/evidence/T-01d/a6_listing.sh does not check: no file of each builder commit is one the
owner's baseline guards. The guarded list is the `guarded` keys of tests/baseline/verdicts.json as committed at the
baseline commit fbc7860 (read from git, never the working tree). Every git call runs with named variables only.

  python3 -I -B docs/evidence/T-01f/a6_guarded.py COMMIT...

One line per commit, `A6g PASS|FAIL <commit>: ...`, then the list's size. Exit 0 when every commit passes."""

import json
import os
import subprocess
import sys

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
BASELINE = "fbc7860"
ENV = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}


def git(*args):
    return subprocess.run(["/usr/bin/git", "-C", ROOT] + list(args), env=ENV, capture_output=True, text=True,
                          timeout=120, check=True).stdout


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    guarded = set(json.loads(git("show", "%s:tests/baseline/verdicts.json" % BASELINE))["guarded"])
    print("guarded files at %s: %d" % (BASELINE, len(guarded)))
    bad = 0
    for c in argv:
        h = git("rev-parse", "--verify", "-q", c + "^{commit}").strip()
        files = [f for f in git("show", "--name-only", "--format=", h).split("\n") if f]
        hit = sorted(set(files) & guarded)
        bad += bool(hit)
        print("A6g %s %s: %d files; %s" % ("FAIL" if hit else "PASS", h[:7], len(files),
                                         "baseline-guarded: " + " ".join(hit) if hit else "none baseline-guarded"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
