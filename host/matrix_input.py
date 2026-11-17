#!/usr/bin/env python3
"""T-04b (R135): the inputs of `make matrix CTRL=<file.c> NAME=<id>`, checked before anything is built.

    matrix_input.py REPO CTRL NAME

Refuses (exit 1, one line `matrix: refusing: <reason>`) unless:
  - NAME is [a-z][a-z0-9-]{0,23}: the run folder is matrix-<NAME>-<UTC> and lab_test runs `--matrix NAME`;
  - NAME is none of the matrix image's own programs (simd, runner, lab_test), and is not the name of a lab program
    (target/<group>/<NAME>.c) unless CTRL is that program's own source: `NAME=reference CTRL=target/controllers/
    reference.c` is the calibration run, `NAME=reference CTRL=<anything else>` is refused;
  - CTRL is a repository path of one .c file (host/evidence.py MATRIX_SRC_RE: relative, no `.`, `..` or empty part);
  - REPO/CTRL is a regular file inside REPO reached through no symbolic link, and git tracks it.
Whether the file on disk is HEAD's blob is checked by `host/src_stamp.py staged` in the same recipe (R16's rule for
mutant patches: what is built is what is committed).

On success, prints the build stamp's lines `matrix_ctl_name=`, `matrix_ctl_src=` and `matrix_ctl_src_sha256=`, exit 0.
The caller removes every GIT_* variable (R43); git runs through host/src_stamp.py's git(), which refuses otherwise.
"""

import glob
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402
import src_stamp  # noqa: E402

NAME_RE = re.compile(r"^[a-z][a-z0-9-]{0,23}$")
IMAGE_PROGRAMS = ("simd", "runner", "lab_test")


def problems(repo, ctrl, name):
    """The reason to refuse, or None; and the source's SHA-256."""
    if not NAME_RE.match(name):
        return "NAME=%r is not [a-z][a-z0-9-]{0,23}" % name[:40], None
    if name in IMAGE_PROGRAMS:
        return "NAME=%s is one of the matrix image's own programs" % name, None
    if not evidence.MATRIX_SRC_RE.match(ctrl):
        return "CTRL=%r is not a repository path of one .c file (relative; no ., .. or empty part)" % ctrl[:80], None
    own = sorted(os.path.relpath(p, repo) for p in glob.glob(os.path.join(repo, "target", "*", name + ".c")))
    if own and ctrl not in own:
        return "NAME=%s is the lab program %s; give a NAME of its own (or CTRL=%s)" % (name, own[0], own[0]), None
    path = os.path.join(repo, ctrl)
    real = os.path.realpath(path)
    if real != os.path.abspath(path) or not real.startswith(os.path.realpath(repo) + os.sep):
        return "CTRL=%s is reached through a symbolic link, or lies outside the repository" % ctrl, None
    if not os.path.isfile(path) or os.path.islink(path):
        return "CTRL=%s is not a regular file" % ctrl, None
    tracked = src_stamp.git(repo, "ls-files", "--error-unmatch", "--", ctrl)
    if tracked.decode("utf-8", "surrogateescape").strip() != ctrl:
        return "CTRL=%s is not tracked by git" % ctrl, None
    with open(path, "rb") as f:
        return None, hashlib.sha256(f.read()).hexdigest()


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 2
    repo, ctrl, name = argv[1], argv[2], argv[3]
    try:
        why, sha = problems(os.path.abspath(repo), ctrl, name)
    except src_stamp.Refused as e:
        why, sha = str(e), None
        if "did not match any file" in why or "error-unmatch" in why:
            why = "CTRL=%s is not tracked by git" % ctrl
    if why is not None:
        print("matrix: refusing: %s" % why)
        return 1
    print("matrix_ctl_name=%s" % name)
    print("matrix_ctl_src=%s" % ctrl)
    print("matrix_ctl_src_sha256=%s" % sha)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
