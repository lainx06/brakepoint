#!/usr/bin/python3 -I
"""sdp_stand_in_c.py: throwaway, not product code (T-12b step 14). The `make` stand-in of
docs/evidence/T-12b/try-t12b-c.sh: docs/evidence/T-12b/build-t12b-c.sh calls the SDP's make by full path, and in the
builder's sandbox the SDP's licence check fails. For `make target` it does what the lab's Makefile's target recipe
does that build-t12b-c.sh's step 3b reads (Makefile:298-372, read, not copied): it refuses, as the recipe does
(Makefile:319-323), when a file under target/ is not HEAD's blob (host/src_stamp.py tree, run here as the recipe runs
it: EXTRA, DIFF, MISSING), writes one stand-in file build/target/x86_64/<name> for every target/<group>/*.c of the
lab's groups (Makefile:113 and :154: hello features sim tests runner controllers; the loop is not recursive), and
writes build/target/build-stamp.txt with the recipe's lines mutant=, git_commit=, git_modified_tracked_files=,
git_untracked_target_files=, mutant_patch_blob= and the src_blob lines, then a note line. Every other call (`--version`,
`image PROFILE=lab`) is handed to T-11's docs/evidence/T-11/step4/sdp_stand_in.py, unchanged, which the try installs as
<this file's folder>/t11/make. Nothing here is a QNX program or a copy of one: the programs are text files of made-up
data. Exit 0 on the calls build-t12b-c.sh makes, 1 on the recipe's refusal, 2 on anything else.
"""

import glob
import os
import subprocess
import sys

ME = "stand-in (T-12b step 14 try, not the SDP's)"
GROUPS = ["hello", "features", "sim", "tests", "runner", "controllers"]   # the Makefile's GROUPS for lab
GIT = "/usr/bin/git"


def git(*args):
    return subprocess.run([GIT] + list(args), capture_output=True, text=True, stdin=subprocess.DEVNULL,
                          check=True).stdout


def target():
    tree = subprocess.run([sys.executable, "-I", "host/src_stamp.py", "tree", os.getcwd(), "target/"],
                          capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if tree.returncode != 0:
        sys.stderr.write(tree.stdout + tree.stderr)
        return 2
    lines = tree.stdout.splitlines()
    bad = [l for l in lines if l.startswith("src_blob ") and not l.endswith(" ok")]
    if bad:
        print("refusing: %d file(s) under target/ differ from HEAD's blobs (T-01c scope 2; %s):" % (len(bad), ME))
        for l in bad[:20]:
            print("  " + " ".join(l.split()[2:]))
        return 1
    n = 0
    for g in GROUPS:
        for c in sorted(glob.glob("target/%s/*.c" % g)):
            p = os.path.basename(c)[:-2]
            os.makedirs("build/target/x86_64", exist_ok=True)
            with open("build/target/x86_64/" + p, "w", encoding="ascii") as f:
                f.write("program %s from %s, %s\n" % (p, c, ME))
            os.chmod("build/target/x86_64/" + p, 0o755)
            n += 1
    if n == 0:
        print("no target sources found")
        return 1
    stamp = ["mutant=none", "git_commit=" + git("rev-parse", "HEAD").strip(),
             "git_modified_tracked_files=%d" % len(git("status", "--porcelain", "--untracked-files=no").splitlines()),
             "git_untracked_target_files=%d" % len(git("ls-files", "--others", "--exclude-standard", "--",
                                                       "target/").splitlines()),
             "mutant_patch_blob=none"] + lines + ["note=" + ME]
    with open("build/target/build-stamp.txt", "w", encoding="ascii") as f:
        f.write("\n".join(stamp) + "\n")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["target"]:
        sys.exit(target())
    t11 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "t11", "make")
    os.execv(t11, [t11] + sys.argv[1:])
