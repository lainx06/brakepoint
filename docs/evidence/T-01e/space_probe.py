#!/usr/bin/env python3
"""T-01e R282 condition 1: the measured fact for T-04f's README: did a checkout whose path holds a space build before
this card? A scratch repository (tests/host/scratch_repo.py, minimal_env=True: the environment is built here, R282
condition 3), with the Makefile and host/ scripts of the commit given (checked equal to this checkout's), is moved to
<tmp>/s/with space (a link `repo` points there, so the helper's paths still work; the fake SDP stays at <tmp>/s/sdp, a
path without a space), and `make target` then `make image PROFILE=none` run from that folder, so make's CURDIR holds the
space. Prints each exit status and the output's last lines, the temporary folder written <tmp>.

  python3 -I -B docs/evidence/T-01e/space_probe.py COMMIT     (run under env -i with PATH, LC_ALL, TMPDIR)
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tests", "host"))
from scratch_repo import ScratchRepo, COPIED, COPIED_IF_PRESENT  # noqa: E402


def main(argv):
    commit = argv[0]
    files = list(COPIED) + list(COPIED_IF_PRESENT)
    p = subprocess.run(["/usr/bin/git", "-C", ROOT, "diff", "--quiet", commit, "--"] + files,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
    print("copied files %s equal at %s and in this checkout: %s" % (" ".join(files), commit, p.returncode == 0))
    if p.returncode != 0:
        return 1
    with tempfile.TemporaryDirectory() as t:
        r = ScratchRepo(os.path.join(t, "s"), minimal_env=True)
        spaced = os.path.join(t, "s", "with space")
        os.rename(r.repo, spaced)
        os.symlink("with space", r.repo)
        print("checkout path: <tmp>/s/with space (make runs there); QNX_HOST: <tmp>/s/sdp/host/linux/x86_64")
        for args in (("target",), ("image", "PROFILE=none")):
            rc, out = r.make(*args, cwd=spaced)
            print("== make %s: exit %d; last lines:" % (" ".join(args), rc))
            for line in out.replace(t, "<tmp>").splitlines()[-8:]:
                print("   | " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
