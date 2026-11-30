#!/usr/bin/env python3
"""T-01g stamp comparison (plan.md section 2, "Stamp comparison": evidence, not a test; R316). The ctl-x build and
the calibration build (make target, then make matrix-ctl), each in a scratch repository (tests/host/scratch_repo.py,
ScratchRepo(minimal_env=True), the fake SDP) made from a clean clone of START and of FIX: the scratch repository takes
the clone's Makefile and host scripts. All four builds use one scratch path (a mkdtemp() folder outside the repository,
the scratch removed between builds), so the stamps' paths are the same. Expected:
  - ctl-x: the two stamps differ only in their git_commit= line (the scratch commits differ: their Makefile and
    host/build_tools.py differ, and so do their commit times);
  - the calibration build: FIX's stamp is START's without START's second `program_sha256 ... reference` line (the one
    matrix-ctl appended) and with another git_commit= line.
Before each comparison both stamps are checked to exist, be non-empty and have the expected size (CLAUDE.md, Evidence).
The stamps are written to build/t01g/stamps/<commit>-<case>.txt with the scratch folder as <scratch>; one line per
check, then `stamps=PASS` or `stamps=FAIL`.

  env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-01g/stamps.py START FIX
"""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
TOP = os.path.join(ROOT, "build", "t01g", "stamps")
GIT = ["/usr/bin/git"]
GIT_ENV = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}
SRC = '#include "x.h"\nint main(void) { return X; }\n'
PLAIN = "docs/evidence/T-04b/agent/plain.c"
CASES = (("ctl-x", PLAIN, "ctl-x"), ("calibration", "target/controllers/reference.c", "reference"))


def git(*args):
    return subprocess.run(GIT + list(args), env=GIT_ENV, capture_output=True, text=True, timeout=300,
                          check=True).stdout


def scratch_class(clone, label):
    """the clone's own tests/host/scratch_repo.py (its REPO is the clone: the scratch gets the clone's files)"""
    spec = importlib.util.spec_from_file_location("scratch_repo_" + label,
                                                  os.path.join(clone, "tests", "host", "scratch_repo.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.ScratchRepo


def build(ScratchRepo, where, ctrl, name):
    """MatrixScratch's files (tests/host/test_matrix_target.py), make target, make matrix-ctl: (rcs, the stamp)"""
    if os.path.lexists(where):
        shutil.rmtree(where)
    r = ScratchRepo(where, minimal_env=True)
    for rel in ("host/matrix_input.py", "host/freeze_check.py", "host/evidence.py"):
        r.copy_in(rel)
    r.write("locks/card", "T-04b\n")
    r.write("locks/ktrace-matrix", "M5\n")
    r.write("docs/evidence/T-04b/plan.md", "scratch card folder\n")
    r.write("target/controllers/reference.c", SRC)
    r.write("target/tests/lab_test.c", SRC)
    r.write("target/runner/runner.c", SRC)
    r.write("target/tests/fixtures/f0.scn", "name=f0\n")
    r.write(PLAIN, SRC.replace("return X;", "return X + 1;"))
    r.git("add", "-A")
    r.commit("matrix scratch")
    rc1, _ = r.make("target")
    rc2, _ = r.make("matrix-ctl", "CTRL=%s" % ctrl, "NAME=%s" % name)
    return (rc1, rc2), r.stamp()


def sized(tag, path, size):
    """the comparison's input exists, is non-empty and has the expected size"""
    n = os.path.getsize(path) if os.path.isfile(path) else -1
    ok = n > 0 and n == size
    print("%s input %s: %d bytes, expected %d: %s" % (tag, os.path.relpath(path, ROOT), n, size, "OK" if ok else "FAIL"))
    return ok


def main(argv):
    if len(argv) != 2:
        print("usage: stamps.py START FIX")
        return 2
    commits = [git("-C", ROOT, "rev-parse", "--verify", "-q", c + "^{commit}").strip() for c in argv]
    if os.path.lexists(TOP):
        shutil.rmtree(TOP)
    os.makedirs(TOP)
    t = tempfile.mkdtemp()
    where = os.path.join(t, "s")
    ok = True
    files = {}
    try:
        for c in commits:
            clone = os.path.join(TOP, c[:7], "repo")
            git("clone", "--quiet", "--no-local", "--", ROOT, clone)
            git("-C", clone, "-c", "advice.detachedHead=false", "checkout", "--quiet", c)
            ScratchRepo = scratch_class(clone, c[:7])
            for case, ctrl, name in CASES:
                rcs, st = build(ScratchRepo, where, ctrl, name)
                st = st.replace(where, "<scratch>")
                p = os.path.join(TOP, "%s-%s.txt" % (c[:7], case))
                with open(p, "w", encoding="utf-8") as f:
                    f.write(st)
                files[(c, case)] = p
                good = rcs == (0, 0)
                ok &= good
                print("build %s %s: make target rc=%d, make matrix-ctl rc=%d: %s; stamp %s, %d lines" % (
                    c[:7], case, rcs[0], rcs[1], "OK" if good else "FAIL", os.path.relpath(p, ROOT),
                    len(st.splitlines())))
            shutil.rmtree(os.path.dirname(clone))
    finally:
        shutil.rmtree(t)
    start, fix = commits
    read = lambda c, case: open(files[(c, case)], encoding="utf-8").read()   # noqa: E731
    # ctl-x: only git_commit= differs
    a, b = read(start, "ctl-x"), read(fix, "ctl-x")
    ok &= sized("ctl-x", files[(start, "ctl-x")], len(a.encode())) & sized("ctl-x", files[(fix, "ctl-x")],
                                                                            len(a.encode()))
    la, lb = a.splitlines(), b.splitlines()
    diff = [(x, y) for x, y in zip(la, lb) if x != y]
    good = len(la) == len(lb) and len(diff) == 1 and all(x.startswith("git_commit=") and y.startswith("git_commit=")
                                                         for x, y in diff)
    ok &= good
    print("ctl-x: %d and %d lines; lines that differ: %d (%s): %s" % (
        len(la), len(lb), len(diff), ", ".join(x.split("=")[0] for x, _ in diff) or "none", "OK" if good else "FAIL"))
    # the calibration build: FIX's is START's without its second reference line, git_commit= aside
    a, b = read(start, "calibration"), read(fix, "calibration")
    la = a.splitlines()
    refs = [i for i, l in enumerate(la) if re.match(r"^program_sha256 [0-9a-f]{64} reference$", l)]
    good = len(refs) == 2 and la[refs[0]] == la[refs[1]]
    ok &= good
    print("calibration %s: program lines for reference at lines %s, equal: %s: %s" % (
        start[:7], [i + 1 for i in refs], len(refs) == 2 and la[refs[0]] == la[refs[1]], "OK" if good else "FAIL"))
    if len(refs) == 2:
        want = la[:refs[1]] + la[refs[1] + 1:]
        size = len(a.encode()) - len(la[refs[1]]) - 1
        ok &= sized("calibration", files[(start, "calibration")], len(a.encode()))
        ok &= sized("calibration", files[(fix, "calibration")], size)
        lb = b.splitlines()
        diff = [(x, y) for x, y in zip(want, lb) if x != y]
        good = len(want) == len(lb) and len(diff) == 1 and all(
            x.startswith("git_commit=") and y.startswith("git_commit=") for x, y in diff)
        ok &= good
        print("calibration: %s's stamp without its line %d: %d lines; %s's: %d lines; lines that differ: %d (%s): %s"
              % (start[:7], refs[1] + 1, len(want), fix[:7], len(lb), len(diff),
                 ", ".join(x.split("=")[0] for x, _ in diff) or "none", "OK" if good else "FAIL"))
    print("stamps=%s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
