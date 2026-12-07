#!/usr/bin/env python3
"""throwaway, not product code (T-11b, R381 item 1; NEXT 106 item 2: "each new expectation shown failing once on a
planted copy"). Runs tests/host/test_t11b_grammar.py's G3 (TestCommitted.test_g3_committed_files_as_before) and
test_t11b_unchanged.py's A7 (TestUnchanged.test_committed_files), as this working tree holds them, in a scratch clone
of HEAD at build/t11b/r381-plants/clone (made new; the folder is removed first), once with no plant (the control: both
pass) and once per plant, the clone reset to HEAD and the two test files copied in again before each:
  fifth   target/tests/fixtures-t11b/b-5th.scn, a copy of b-1d.scn, added to the index: G3's allowance list and A7's
          LEFT_OUT each fail naming it (2 failures)
  taken   b-2d.scn's lidar_age_max=4 made 51 (out of 0 .. 50): today's simd, runner and model refuse it, each its own
          G3 subTest; the builds before T-11b still stop at line 11's seed (3 failures: simd, runner, model)
  before  a comment line put before b-1d.scn's seed line: the builds before T-11b now name line 12, today's simd prints
          the same line (a comment is no key) (2 failures: old-simd, old-runner)
  v5      b-flood.scn taken out of the index (`git rm --cached`): G3's V5_FILES fails without it (1 failure)
A plant is as wanted when the run fails with exactly the wanted AssertionError lines, each found by its tag, file and
reader, and no other; the control when both tests pass. stdlib only; no network; writes only under build/t11b/ and in
the --tmp folder (the tests' drivers are built there: TMPDIR for each run). Usage (repository root):
  python3 -I -B docs/evidence/T-11b/r381/plants.py --tmp DIR     (DIR: an absolute folder outside the repository)
Last line: PLANTS=PASS (<n> of <n>) or PLANTS=FAIL (<k> of <n> not as wanted).
"""

import hashlib
import os
import shutil
import subprocess
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
WORK = os.path.join(REPO, "build", "t11b", "r381-plants")
CLONE = os.path.join(WORK, "clone")
TESTS = ("tests/host/test_t11b_grammar.py", "tests/host/test_t11b_unchanged.py")
G3 = "test_t11b_grammar.TestCommitted.test_g3_committed_files_as_before"
A7 = "test_t11b_unchanged.TestUnchanged.test_committed_files"
FX = "target/tests/fixtures-t11b/"


def git(*args):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C"}
    r = subprocess.run(["git"] + list(args), capture_output=True, timeout=600, env=env, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        raise SystemExit("plants: git %s failed: %s" % (" ".join(args[:3]), r.stderr.decode()[:300]))
    return r.stdout.decode()


def edit(rel, old, new):
    p = os.path.join(CLONE, rel)
    with open(p, encoding="utf-8") as f:
        text = f.read()
    if text.count(old) != 1:
        raise SystemExit("plants: %r occurs %d times in %s" % (old, text.count(old), rel))
    with open(p, "w", encoding="utf-8") as f:
        f.write(text.replace(old, new))


def plant_fifth():
    shutil.copyfile(os.path.join(CLONE, FX + "b-1d.scn"), os.path.join(CLONE, FX + "b-5th.scn"))
    git("-C", CLONE, "add", "--", FX + "b-5th.scn")


def plant_taken():
    edit(FX + "b-2d.scn", "\nlidar_age_max=4\n", "\nlidar_age_max=51\n")


def plant_before():
    edit(FX + "b-1d.scn", "\nseed=20261207\n", "\n# planted (R381)\nseed=20261207\n")


def plant_v5():
    git("-C", CLONE, "rm", "-q", "--cached", "--", FX + "b-flood.scn")


B5 = "'target/tests/fixtures-t11b/b-5th.scn'"
L12 = "\"ERR line 12: unknown key 'seed'\""
# (name, plant, tests run, the wanted AssertionError lines: each a tuple of texts that one line must hold, in any order)
PLANTS = [
    ("control", None, (G3, A7), []),
    ("fifth", plant_fifth, (G3, A7), [("G3-allowance: committed files with an allowance key: [", B5),
                                      ("A7-left-out: the committed .scn files left out for an allowance key: [", B5)]),
    ("taken", plant_taken, (G3,), [("G3-allowance: " + FX + "b-2d.scn: simd ",),
                                   ("G3-allowance: " + FX + "b-2d.scn: runner ",),
                                   ("G3-allowance: " + FX + "b-2d.scn: model ",)]),
    ("before", plant_before, (G3,), [("G3-allowance: " + FX + "b-1d.scn: old-simd " + L12,),
                                     ("G3-allowance: " + FX + "b-1d.scn: old-runner " + L12,)]),
    ("v5", plant_v5, (G3,), [("G3-v5: the committed contract-5 files without an allowance key taken: 17 [",
                              "R381 names 18 [")]),
]


def run_mode(tests_dir, names):
    """The child: load the named tests from the clone's tests/host and run them, verbosity 2."""
    sys.path.insert(0, tests_dir)
    suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(n) for n in names)
    r = unittest.TextTestRunner(verbosity=2, stream=sys.stdout).run(suite)
    return 0 if r.wasSuccessful() else 1


def main(argv):
    if argv[:1] == ["--run"]:
        return run_mode(argv[1], argv[2:])
    if len(argv) != 2 or argv[0] != "--tmp" or not os.path.isabs(argv[1]) or \
            os.path.realpath(argv[1]).startswith(REPO + os.sep):
        print("usage: plants.py --tmp DIR (an absolute folder outside the repository)")
        return 2
    tmp = argv[1]
    if os.path.lexists(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    git("clone", "-q", REPO, CLONE)
    print("clone of HEAD %s" % git("-C", CLONE, "rev-parse", "HEAD").strip())
    for t in TESTS:
        with open(os.path.join(REPO, t), "rb") as f:
            print("test file %s sha256 %s (this working tree's, copied into the clone)" % (
                t, hashlib.sha256(f.read()).hexdigest()))
    bad = 0
    for name, plant, names, wanted in PLANTS:
        git("-C", CLONE, "reset", "-q", "--hard", "HEAD")
        git("-C", CLONE, "clean", "-q", "-f", "-d", "--", "target/tests")
        for t in TESTS:
            shutil.copyfile(os.path.join(REPO, t), os.path.join(CLONE, t))
        if plant:
            plant()
        d = os.path.join(tmp, "r381-" + name)
        os.makedirs(d, exist_ok=True)
        env = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~"), "LC_ALL": "C", "TMPDIR": d}
        r = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", os.path.realpath(__file__),
                            "--run", os.path.join(CLONE, "tests", "host")] + list(names), capture_output=True,
                           timeout=3000, env=env, stdin=subprocess.DEVNULL)
        out = (r.stdout + r.stderr).decode("utf-8", "replace")
        errs = [l for l in out.splitlines() if l.startswith("AssertionError: ")]
        found = [any(all(t in l for t in w) for l in errs) for w in wanted]
        if not wanted:
            ok = r.returncode == 0 and not errs and "\nOK" in out
        else:
            ok = r.returncode == 1 and all(found) and len(errs) == len(wanted)
        bad += not ok
        print("plant %s: %s (exit %d; %d AssertionError lines, %d wanted, %d found)" % (
            name, "as wanted" if ok else "NOT AS WANTED", r.returncode, len(errs), len(wanted), sum(found)))
        for l in out.splitlines():
            if l.startswith(("test_", "Ran ", "OK", "FAILED")) or l.startswith("AssertionError: "):
                print("  " + l.replace(CLONE, "<clone>")[:400])
    git("-C", CLONE, "reset", "-q", "--hard", "HEAD")
    print("PLANTS=%s (%s of %d%s)" % ("PASS" if bad == 0 else "FAIL", len(PLANTS) - bad if bad == 0 else bad,
                                     len(PLANTS), "" if bad == 0 else " not as wanted"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
