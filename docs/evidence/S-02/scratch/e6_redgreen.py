#!/usr/bin/env python3
# throwaway, not product code: S-02 E6 (R186, R299 Q4), shows the E6 parser tests red on a planted fault, then green.
"""S-02 E6 red/green (plan section 3, E6; R299 Q4): the host tests of the scratch parser fail on one planted fault and
pass on the parser as committed.

Usage (repository root):  python3 -I -B docs/evidence/S-02/scratch/e6_redgreen.py --rev <commit> [--trial]

Reads docs/evidence/S-02/scratch/e6_scn.py and docs/evidence/S-02/tools/test_e6_scn.py from git's blobs at --rev
(with --trial from the working tree, and every result line says so). Removes and remakes only the two fixed folders
build/s02/e6-redgreen/red and build/s02/e6-redgreen/green (refusing any other path or a symbolic link), writes the
two files into each as scratch/ and tools/, plants ONE fault in red's e6_scn.py by an exact text replacement that must
match exactly once (the parser stops refusing F2 together with F3), and runs the suite's own runner,
tests/host/run.py, on each copy with `python3 -I -B` and an environment made for it (PATH=/usr/bin:/bin,
LC_ALL=C.UTF-8 only). Prints each run's result lines (the repository's folder shown as <repo>), then E6-redgreen=PASS
only when red fails naming the F2/F3 test's tag and green passes, else E6-redgreen=FAIL. git as in e6_readout.py.
"""

import hashlib
import os
import shutil
import subprocess
import sys

GIT = "/usr/bin/git"
HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
PARSER = "docs/evidence/S-02/scratch/e6_scn.py"
TEST = "docs/evidence/S-02/tools/test_e6_scn.py"
RUNNER = "tests/host/run.py"
OUT = "build/s02/e6-redgreen"
PLANT_OLD = '    if "F2" in armed and "F3" in armed:\n        raise Refused("f2_with_f3"'
PLANT_NEW = '    if False:\n        raise Refused("f2_with_f3"'
TAG = "E6T-F2F3"
TRIAL = " (TRIAL: inputs from the working tree, not a record)"


def git(*args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_OPTIONAL_LOCKS="0")
    p = subprocess.run([GIT, "--no-replace-objects", "-C", ROOT] + list(args), stdin=subprocess.DEVNULL,
                       capture_output=True, env=env, timeout=120)
    return p.returncode, p.stdout


def fresh(sub):
    """Remove and remake ROOT/OUT/<sub>, only that fixed path, never through a symbolic link."""
    assert sub in ("red", "green")
    base = os.path.join(ROOT, OUT)
    path = os.path.join(base, sub)
    for p in (os.path.join(ROOT, "build"), os.path.join(ROOT, "build", "s02"), base, path):
        if os.path.islink(p):
            raise SystemExit("e6_redgreen: refused: %s is a symbolic link" % os.path.relpath(p, ROOT))
    if os.path.realpath(path) != os.path.join(os.path.realpath(ROOT), OUT, sub):
        raise SystemExit("e6_redgreen: refused: %s is not the fixed folder" % path)
    if os.path.exists(path):
        shutil.rmtree(path)
    os.makedirs(os.path.join(path, "scratch"))
    os.makedirs(os.path.join(path, "tools"))
    return path


def run(path, label):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8"}
    p = subprocess.run(["/usr/bin/python3", "-I", "-B", os.path.join(ROOT, RUNNER), os.path.join(path, "tools"), label],
                       stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=300, cwd=ROOT)
    text = (p.stdout + p.stderr).decode("utf-8", "replace").replace(os.path.realpath(ROOT), "<repo>")
    return p.returncode, text


def main(argv):
    args = argv[1:]
    trial = "--trial" in args
    rest = [a for a in args if a != "--trial"]
    if len(rest) != 2 or rest[0] != "--rev":
        print("usage: e6_redgreen.py --rev <commit> [--trial]")
        return 2
    mark = TRIAL if trial else ""
    print("# S-02 E6 red/green (throwaway, not product code): python3 -I -B docs/evidence/S-02/scratch/e6_redgreen.py "
          "--rev %s%s" % (rest[1], " --trial" if trial else ""))
    rc, out = git("rev-parse", "--verify", rest[1] + "^{commit}")
    if rc != 0:
        print("E6-redgreen=FAIL rev %s is not a commit%s" % (rest[1], mark))
        return 1
    rev = out.decode().strip()
    print("rev=%s mode=%s python=%d.%d.%d" % ((rev, "trial" if trial else "record") + sys.version_info[:3]))
    src = {}
    for path in (PARSER, TEST):
        if trial:
            with open(os.path.join(ROOT, path), "rb") as f:
                src[path] = f.read()
        else:
            rc, data = git("cat-file", "blob", "%s:%s" % (rev, path))
            src[path] = data if rc == 0 else None
        if src[path] is None:
            print("E6-redgreen=FAIL %s absent at rev%s" % (path, mark))
            return 1
        print("%s sha256=%s source=%s" % (path, hashlib.sha256(src[path]).hexdigest(),
                                          "working_tree" if trial else "rev"))
    with open(os.path.join(ROOT, RUNNER), "rb") as f:
        print("%s sha256=%s source=working_tree (the suite's runner)" % (RUNNER, hashlib.sha256(f.read()).hexdigest()))
    text = src[PARSER].decode("ascii")
    if text.count(PLANT_OLD) != 1:
        print("E6-redgreen=FAIL the planted fault's text matches %d times, not once%s" % (text.count(PLANT_OLD), mark))
        return 1
    planted = text.replace(PLANT_OLD, PLANT_NEW).encode("ascii")
    print("planted fault: %r -> %r (one match)" % (PLANT_OLD, PLANT_NEW))
    results = {}
    for sub, parser in (("red", planted), ("green", src[PARSER])):
        path = fresh(sub)
        with open(os.path.join(path, "scratch", "e6_scn.py"), "wb") as f:
            f.write(parser)
        with open(os.path.join(path, "tools", "test_e6_scn.py"), "wb") as f:
            f.write(src[TEST])
        print("%s/%s/scratch/e6_scn.py sha256=%s" % (OUT, sub, hashlib.sha256(parser).hexdigest()))
        rc, out = run(path, "e6-redgreen %s" % sub)
        results[sub] = (rc, out)
        shown = [l for l in out.splitlines()
                 if l.startswith(("FAIL:", "ERROR:", "AssertionError:", "Ran ", "FAILED", "OK", "e6-redgreen "))]
        print("== %s: run.py exit %d%s" % (sub, rc, mark))
        for l in shown:
            print("   " + l)
    red_rc, red_out = results["red"]
    green_rc, green_out = results["green"]
    red_ok = red_rc != 0 and ("AssertionError: %s:" % TAG) in red_out
    green_ok = green_rc == 0 and "e6-redgreen green: PASS" in green_out
    print("red_fails_on_%s=%d green_passes=%d%s" % (TAG, red_ok, green_ok, mark))
    print("E6-redgreen=%s%s" % ("PASS" if red_ok and green_ok else "FAIL", mark))
    return 0 if red_ok and green_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
