#!/usr/bin/env python3
"""throwaway, not product code (S-02 E3 at the close, NEXT 57 step 3; plan.md section 3 "E3": "the evidence is F2's
command, re-run at the close"; R256).

Re-runs plan.md's F2 commands (section 1, F2), which need no QEMU and no licence: `find ~/qnx800/target -maxdepth 6
-iname '*ham*'`, and `ls` of `~/qnx800/target/qnx/x86_64/usr/sbin/ham` and `~/qnx800/target/qnx/x86_64/usr/lib/libham*`
(the glob expanded here, as a shell would; a pattern matching nothing is passed as it is, as bash does). Prints each
command and its output with the home folder written as ~ (as data, str.replace), its exit status, and a last line
e3_ham=NOT_INSTALLED when no HAM program or library is found, else e3_ham=FOUND (then E3 needs its own stop, plan.md).
Read only; no QEMU, no network, no AI; stdlib only; stdin from /dev/null; an environment built for each command.
--try-root DIR (a try of the FOUND branch on a planted folder, never a record) reads DIR in place of ~/qnx800/target.
Usage (repository root): python3 -I -B docs/evidence/S-02/e3/e3_ham_close.py [--try-root DIR]
"""

import glob
import hashlib
import os
import subprocess
import sys

HOME = os.path.expanduser("~").rstrip("/")
T = os.path.join(HOME, "qnx800", "target")
X = os.path.join(T, "qnx", "x86_64")


def t(s):
    return s.replace(HOME, "~") if HOME.startswith("/") else s


def run(argv):
    print("$ " + " ".join(t(a) for a in argv))
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True,
                       env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}, timeout=600)
    out = p.stdout.decode("utf-8", "replace").splitlines()
    for line in out + p.stderr.decode("utf-8", "replace").splitlines():
        print("  " + t(line))
    print("  (exit %d)" % p.returncode)
    return p.returncode, out


def main(argv):
    global T, X
    me = open(os.path.realpath(__file__), "rb").read()
    if argv:
        if len(argv) != 2 or argv[0] != "--try-root":
            print("e3_ham_close: usage: e3_ham_close.py [--try-root DIR]")
            return 2
        T = argv[1]  # as given (a path relative to the repository root prints as it is)
        X = os.path.join(T, "qnx", "x86_64")
        print("e3_ham_close: TRY on %s (a try of the script, never a record)" % t(T))
    print("e3_ham_close: script sha256=%s; HOME written as ~" % hashlib.sha256(me).hexdigest())
    if not os.path.isdir(T):
        print("e3_ham_close: %s is not a folder" % t(T))
        print("e3_ham=UNREADABLE")
        return 1
    rc, found = run(["/usr/bin/find", T, "-maxdepth", "6", "-iname", "*ham*"])
    libs = sorted(glob.glob(os.path.join(X, "usr", "lib", "libham*"))) or [os.path.join(X, "usr", "lib", "libham*")]
    rc2, listed = run(["/usr/bin/ls", os.path.join(X, "usr", "sbin", "ham")] + libs)
    # a HAM program or library: a file named ham, or libham*, anywhere find listed, or anything ls listed
    hits = [f for f in found if os.path.basename(f) == "ham" or os.path.basename(f).startswith("libham")] + listed
    print("e3_ham_close: find listed %d path(s); of them, a file named ham or libham*: %d; ls listed %d" % (
        len(found), len(hits) - len(listed), len(listed)))
    print("e3_ham=%s" % ("FOUND" if hits else "NOT_INSTALLED"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
