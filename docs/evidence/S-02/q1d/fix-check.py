#!/usr/bin/env python3
"""throwaway, not product code (S-02 E1, R186). Stop Q1d (NEXT 46 step 4; R308 Q-Q2-1 condition 1): the fix's check.

Read only: no QEMU, no network, no AI; stdlib only; git runs by its absolute path with an environment built for it,
read commands only. Checks, each printed as one line:
1. move: docs/evidence/S-02/scratch/e1_srv.c in the working tree is the file committed at 88fa041 with exactly one
   change: its lines 457-460 (`ctp = dispatch_context_alloc(dpp);` and its NULL check) moved to just after its line
   464 (the end of resmgr_attach()'s check). That is, new = old[1..456] + old[461..464] + old[457..460] + old[465..]:
   the same 503 lines, in that order, byte for byte, and lines 457 and 461 of the old file are the calls named.
2. unchanged: e1_cli.c, e1_autorun.sh and e1_readout.py (scratch/), e1-run.sh and block-q1.sh (q1/) are their 88fa041
   blobs; q1/build-q1.sh (295c507's, approved by R307) and plan.md (E1's pass condition) are their HEAD blobs.
3. plants: check 1 run on three texts made here in memory (never written): the 88fa041 file itself (no move), the move
   with one more changed character, and the four lines moved one line too far. Each must FAIL check 1.
Prints the old and new SHA-256, the moved lines with their new line numbers, and fix_check=PASS (checks 1 and 2 hold
and every plant FAILs) or fix_check=FAIL last.
Usage (repository root): python3 -I -B docs/evidence/S-02/q1d/fix-check.py
"""

import hashlib
import os
import subprocess
import sys

GIT = "/usr/bin/git"
OLD_REV = "88fa041"
SRV = "docs/evidence/S-02/scratch/e1_srv.c"
SAME_AT_OLD = ["docs/evidence/S-02/scratch/e1_cli.c", "docs/evidence/S-02/scratch/e1_autorun.sh",
               "docs/evidence/S-02/scratch/e1_readout.py", "docs/evidence/S-02/q1/e1-run.sh",
               "docs/evidence/S-02/q1/block-q1.sh"]
SAME_AT_HEAD = ["docs/evidence/S-02/q1/build-q1.sh", "docs/evidence/S-02/plan.md"]
A, B, C = 457, 461, 465   # old line numbers: the alloc's first line, resmgr_attach's first line, the line after its check


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_OPTIONAL_LOCKS": "0"}
    p = subprocess.run([GIT, "--no-replace-objects"] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       env=env, timeout=60)
    return p.returncode, p.stdout


def blob(rev, path):
    rc, out = git("cat-file", "blob", "%s:%s" % (rev, path))
    return out if rc == 0 else None


def sha(b):
    return hashlib.sha256(b).hexdigest()


def moved(old_lines):
    """The expected new file: old lines A..B-1 moved to just before old line C."""
    a, b, c = A - 1, B - 1, C - 1
    return old_lines[:a] + old_lines[b:c] + old_lines[a:b] + old_lines[c:]


def check_move(old, new):
    """(ok, detail): new is old with exactly the move."""
    ol, nl = old.split(b"\n"), new.split(b"\n")
    if not (ol[A - 1].strip() == b"ctp = dispatch_context_alloc(dpp);" and
            ol[B - 1].strip().startswith(b"id = resmgr_attach(dpp, &rattr, E1_PATH,") and
            ol[C - 2].strip() == b"}" and B - A == 4 and C - B == 4):
        return False, "the 88fa041 file's lines %d and %d are not the calls named" % (A, B)
    want = moved(ol)
    if nl == want:
        return True, "new = old[1..%d] + old[%d..%d] + old[%d..%d] + old[%d..]; %d lines in each" % (
            A - 1, B, C - 1, A, B - 1, C, new.count(b"\n"))
    diff = [i + 1 for i in range(max(len(nl), len(want))) if (nl[i:i + 1] != want[i:i + 1])]
    return False, "%d line(s) differ from the move alone (first at new line %s)" % (len(diff), diff[0] if diff else "?")


def main():
    results = []

    def say(name, ok, detail):
        results.append(ok)
        print("fix_check.%s=%s %s" % (name, "PASS" if ok else "FAIL", detail))

    me = open(os.path.realpath(__file__), "rb").read()
    rc, head = git("rev-parse", "HEAD")
    rc2, oldrev = git("rev-parse", "--verify", OLD_REV + "^{commit}")
    print("fix-check: script sha256=%s HEAD=%s old=%s" % (sha(me), head.decode().strip(), oldrev.decode().strip()))
    old = blob(OLD_REV, SRV)
    try:
        new = open(SRV, "rb").read()
    except OSError:
        new = None
    if not old or not new:
        say("inputs", False, "%s at %s or in the working tree is missing or empty" % (SRV, OLD_REV))
        print("fix_check=FAIL")
        return 1
    print("fix-check: %s at %s sha256=%s bytes=%d; working tree sha256=%s bytes=%d" % (
        SRV, OLD_REV, sha(old), len(old), sha(new), len(new)))
    ok, detail = check_move(old, new)
    say("move", ok, detail)
    nl = new.split(b"\n")
    for n in range(A, C + 4):   # new lines 457..468: resmgr_attach and its check, then the moved lines
        print("  new %d: %s" % (n, nl[n - 1].decode("utf-8", "replace")))
    for path in SAME_AT_OLD + SAME_AT_HEAD:
        rev = OLD_REV if path in SAME_AT_OLD else "HEAD"
        b = blob(rev, path)
        try:
            w = open(path, "rb").read()
        except OSError:
            w = None
        say("unchanged", b is not None and w == b, "%s is its blob at %s (sha256 %s)" % (
            path, rev, sha(w) if w is not None else "missing") if b is not None and w == b else
            "%s is not its blob at %s" % (path, rev))
    ol = old.split(b"\n")
    plants = [("no move (the 88fa041 file)", old),
              ("the move and one more changed character", b"\n".join(
                  [l.replace(b"msg_max_size = 2048", b"msg_max_size = 2049") for l in moved(ol)])),
              ("the four lines moved one line too far", b"\n".join(ol[:A - 1] + ol[B - 1:C] + ol[A - 1:B - 1] +
                                                                    ol[C:]))]
    for name, text in plants:
        pok, pdetail = check_move(old, text)
        say("plant", not pok, "%s: check 1 gives %s (%s)" % (name, "PASS" if pok else "FAIL", pdetail))
    v = "PASS" if all(results) else "FAIL"
    print("fix_check=%s (%d checks)" % (v, len(results)))
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
