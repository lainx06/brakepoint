#!/usr/bin/env python3
"""throwaway, not product code (S-02 E8, R186). Stop Q3: makes docs/evidence/S-02/scratch/e8_lab_test.c, the scratch
copy of the lab's target/tests/lab_test.c in which row C9 is traced as row_plain traces its rows (stop-q3.md Q-Q3-1).

It reads lab_test.c as the blob at --rev (git cat-file, never the working tree) and makes exactly two changes, each
an exact text found once: (1) a header comment of four lines before the first line, naming this script, the rev and
the blob; (2) in row_c9(), the runner call is put between kt_begin() and kt_end() with its result kept in `ran`, the
lines row_plain() has (lab_test.c's row_plain: kt_begin, ran = run_runner(...), kt_end, NEED(ran == 0, ...)):
five lines more (struct kt k; int ran; kt_begin; kt_end; the NEED of run_runner becomes two lines).
Nothing else changes. Refuses to overwrite. Prints the blob, both files' SHA-256 and sizes, and make_lab_test=OK.
Stdlib only; git runs by its absolute path with an environment built for it; no network, no AI.
Usage (repository root): python3 -I -B docs/evidence/S-02/q3/make-lab-test.py --rev <commit>
"""

import argparse
import hashlib
import os
import subprocess
import sys

SRC = "target/tests/lab_test.c"
OUT = "docs/evidence/S-02/scratch/e8_lab_test.c"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}

OLD_C9 = """    struct trace t;
    char hex[65] = "none";

    memset(&t, 0, sizeof t);
    NEED(fix_read(rw->scn, &f) == 0, "fixture_unreadable");
    NEED(run_runner(rw->id, rw->ctl, rw->scn, rw->fault, rw->at, rw->arg, 0) == 0, "runner_did_not_run");
    if (common(rw->id, rw->ctl, &f, &r, &t, hex) != 0) {
        trace_free(&t);
        return;
    }
    lj_judge_c9(&cx, &t, &f.j);
"""
NEW_C9 = """    struct trace t;
    struct kt k;
    char hex[65] = "none";
    int ran;

    memset(&t, 0, sizeof t);
    NEED(fix_read(rw->scn, &f) == 0, "fixture_unreadable");
    kt_begin(rw->id, &k);   /* S-02 E8 scratch copy: C9 traced as row_plain traces its rows */
    ran = run_runner(rw->id, rw->ctl, rw->scn, rw->fault, rw->at, rw->arg, 0);
    kt_end(&k);
    NEED(ran == 0, "runner_did_not_run");
    if (common(rw->id, rw->ctl, &f, &r, &t, hex) != 0) {
        trace_free(&t);
        return;
    }
    lj_judge_c9(&cx, &t, &f.j);
"""


def git(*args):
    p = subprocess.run(["/usr/bin/git"] + list(args), stdin=subprocess.DEVNULL, capture_output=True, env=ENV,
                       timeout=60)
    if p.returncode != 0:
        raise SystemExit("make-lab-test: STOPPED: git %s failed: %s" % (" ".join(args), p.stderr.decode().strip()))
    return p.stdout


def main():
    ap = argparse.ArgumentParser(allow_abbrev=False)
    ap.add_argument("--rev", required=True)
    a = ap.parse_args()
    if not os.path.isfile("docs/evidence/S-02/q3/make-lab-test.py"):
        print("make-lab-test: STOPPED: run me from the repository root")
        return 1
    if os.path.exists(OUT):
        print("make-lab-test: STOPPED: %s exists (refusing to overwrite)" % OUT)
        return 1
    rev = git("rev-parse", "--verify", a.rev + "^{commit}").decode().strip()
    blob = git("rev-parse", "%s:%s" % (rev, SRC)).decode().strip()
    old = git("cat-file", "blob", "%s:%s" % (rev, SRC)).decode("utf-8")
    me = hashlib.sha256(open(os.path.realpath(__file__), "rb").read()).hexdigest()
    print("make-lab-test: script sha256=%s" % me)
    print("make-lab-test: %s at %s: blob %s sha256=%s bytes=%d" % (SRC, rev, blob,
                                                                   hashlib.sha256(old.encode()).hexdigest(),
                                                                   len(old.encode())))
    if old.count(OLD_C9) != 1:
        print("make-lab-test: STOPPED: row_c9's text is found %d times, not once" % old.count(OLD_C9))
        return 1
    if old.count("static void row_c9(const struct row *rw)\n") != 1:
        print("make-lab-test: STOPPED: row_c9 is not defined once")
        return 1
    at = old.index("static void row_c9(const struct row *rw)\n")
    if old.index(OLD_C9) < at or old.index(OLD_C9) > at + 400:
        print("make-lab-test: STOPPED: the replaced text is not row_c9's")
        return 1
    head = ("/* e8_lab_test.c: throwaway, not product code (S-02 E8, R186; stop-q3.md Q-Q3-1). A scratch copy of\n"
            " * %s at %s (blob %s), made by docs/evidence/S-02/q3/make-lab-test.py:\n"
            " * row_c9() alone is changed, so that C9 is traced as row_plain() traces its rows. Built only for\n"
            " * stop Q3's scratch images, never for the lab. */\n") % (SRC, rev[:12], blob[:12])
    new = head + old.replace(OLD_C9, NEW_C9)
    with open(OUT, "x", encoding="utf-8") as f:
        f.write(new)
    b = new.encode()
    print("make-lab-test: wrote %s sha256=%s bytes=%d lines=%d (the blob's %d lines, 4 header lines, 5 more in row_c9)" % (
        OUT, hashlib.sha256(b).hexdigest(), len(b), new.count("\n"), old.count("\n")))
    ok = new.count("\n") == old.count("\n") + 4 + 5
    print("make_lab_test=%s" % ("OK" if ok else "STOPPED line count"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
