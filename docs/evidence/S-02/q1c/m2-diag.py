"""S-02 NEXT 43 (suite run 2 before stop-q1c.md's commit failed in tests/host/test_t01d_makefile.py M2, whose message
does not show the two outputs it compares): repeat M2's steps N times, with M2's own helpers, and keep both
host/a6_check.py outputs of each try (OUTDIR/<try>-changed.txt, -control.txt, and the inserted lines in -prog.txt), so a
difference between the changed and the control copy can be read. It prints one line per try and a total; exit 1 if any
try differs. It writes only under OUTDIR (which must not exist) and the tests' own temporary folders.
Usage (repository root): python3 -I -B docs/evidence/S-02/q1c/m2-diag.py N OUTDIR"""
import os
import shutil
import sys
import tempfile

REPO = os.getcwd()
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
sys.path.insert(0, os.path.join(REPO, "host"))
import test_t01c_frozen_readers as t17  # noqa: E402
from scratch_repo import ScratchRepo  # noqa: E402


def one(i, outdir):
    with tempfile.TemporaryDirectory() as t:
        r = ScratchRepo(os.path.join(t, "scratch"))
        for target in (["target"], ["image", "PROFILE=hello"]):
            rc, out = r.make(*target)
            if rc != 0:
                print("try %d: scratch make %s rc=%d" % (i, " ".join(target), rc))
                return False
        prog = [l for l in r.manifest().split("\n") if l.startswith("program_sha256")]
        run_id = os.path.basename(t17.MATRIX_RUN)
        control, changed = os.path.join(t, "control"), os.path.join(t, "changed")
        for d in (control, changed):
            shutil.copytree(t17.MATRIX_RUN, os.path.join(d, run_id))
        t17.insert_lines(os.path.join(changed, run_id), prog, [])
        a = t17.a6(changed, run_id)
        b = t17.a6(control, run_id)
        same = a == b
        for name, (rc, text) in (("changed", a), ("control", b)):
            with open(os.path.join(outdir, "%02d-%s.txt" % (i, name)), "w") as f:
                f.write("rc=%d\n%s" % (rc, text))
        with open(os.path.join(outdir, "%02d-prog.txt" % i), "w") as f:
            f.write("\n".join(prog) + "\n")
        print("try %d: a6 changed rc=%d control rc=%d %s" % (i, a[0], b[0], "same" if same else "DIFFER"))
        return same


def main():
    n, outdir = int(sys.argv[1]), sys.argv[2]
    os.makedirs(outdir, exist_ok=False)
    bad = sum(0 if one(i, outdir) else 1 for i in range(1, n + 1))
    print("tries=%d differ=%d" % (n, bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
