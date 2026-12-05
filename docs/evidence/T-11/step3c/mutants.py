#!/usr/bin/env python3
"""T-11 step 3c (R367, R368): four mutants of step 3c's new header code, each run against its named test on a copy
under build/t11/mutants3c/ (CLAUDE.md lessons T-04c: a mutant counts only if its named test runs; T-07 M2, M3: each
change is anchored on text that occurs once; T-01 M5: every condition a check claims to test is shown failing once).
runner.c's new lines have their planted copies inside the tests (M3 in test_t11_launch, M6 in test_t11_run_prefix).
The form is docs/evidence/T-11/step3b/mutants.py's, with step 3c's mutants, paths and tags. Throwaway evidence code,
stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-11/step3c/mutants.py

For the control and for each mutant: a fresh copy (target/, tests/host/) under build/t11/mutants3c/<name> (a fixed
path, emptied first); the mutant's edits, each refused unless its old text occurs exactly once in its file; then each
named test by itself in the copy, `python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t
tests/host -p <module> -k <Class.method>`, environment PATH, HOME and TMPDIR only. Each test builds its driver with
gcc into a fresh temporary folder, so every run is a clean build.
  control  every named test, on the unmutated copy: each must run and pass (`... ok`, OK);
  mutant   each of its named tests must run and fail: at least one FAIL block for that method whose AssertionError
           line starts with the named tag and does not say "did not build"; an ERROR (a crash) or a driver that does
           not build is not a catch (the T-04c lesson: code that refuses earlier hides the test).
Prints the copy's mutated file's sha256 and, per run, the command, the result lines, the first FAIL message (cut at
200 characters) and its verdict. Last line: MUTANTS=PASS|FAIL caught=<n>/4 control=ok|FAIL; exit 0 PASS, 1 FAIL."""

import hashlib
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
OUT = os.path.join(REPO, "build", "t11", "mutants3c")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/"), "TMPDIR": os.environ.get("TMPDIR", "")}
RF = "target/include/run_faults.h"
LAUNCH = "target/include/run_launch.h"
P1 = ("test_t11_run_prefix.py", "TestRunPrefix.test_p1_folder", "P1")
E1 = ("test_t11_launch.py", "TestBehaviour.test_e1_65_earlier_reordered_none_new", "E1")

MUTANTS = (
    ("m-s1", "an overflow signals the restarted set", LAUNCH,
     [("    return overflow ? 0 : nrestarted;", "    return overflow * 0 + nrestarted;")], [E1]),
    ("m-f1", "the folder keeps its last '/'", RF,
     [("    n = (size_t)(slash - path);", "    n = (size_t)(slash - path) + 1u;")], [P1]),
    ("m-f2", "the folder may fill the buffer without its NUL", RF,
     [("    if (n + 1u > outlen) {", "    if (n > outlen) {")], [P1]),
    ("m-f3", "an empty folder is taken", RF,
     [("    if (slash == NULL || slash == path) {", "    if (slash == NULL) {")], [P1]),
)


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def copy(name):
    root = os.path.join(OUT, name)
    if os.path.lexists(root):
        shutil.rmtree(root)
    os.makedirs(os.path.join(root, "tests"))
    shutil.copytree(os.path.join(REPO, "target"), os.path.join(root, "target"))
    shutil.copytree(os.path.join(REPO, "tests", "host"), os.path.join(root, "tests", "host"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    return root


def run_test(root, test):
    module, method, tag = test
    cmd = [sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-v", "-s",
           "tests/host", "-t", "tests/host", "-p", module, "-k", method]
    p = subprocess.run(cmd, capture_output=True, env=ENV, cwd=root, timeout=3000, stdin=subprocess.DEVNULL)
    text = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
    print("  $ python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p %s -k %s"
          % (module, method))
    short = method.split(".")[1]
    ran = re.search(r"^Ran (\d+) tests? in", text, re.M)
    passed = re.search(r"^%s \(\S+\) \.\.\. ok$" % re.escape(short), text, re.M) is not None
    fails = re.findall(r"^FAIL: %s \(\S+\)[^\n]*\n-+\n(?:.*\n)*?AssertionError: ([^\n]*)" % re.escape(short), text,
                       re.M)
    errors = re.findall(r"^ERROR: (\S+)", text, re.M)
    print("    exit %d, ran %s, %s, FAIL blocks %d, ERROR blocks %d" % (
        p.returncode, ran.group(1) if ran else "?", "ok" if passed else "not ok", len(fails), len(errors)))
    # a FAIL that says the driver did not build is not a catch: the build failure hides the test (T-04c lesson)
    tagged = [f for f in fails if f.startswith(tag + ":") and "did not build" not in f]
    if fails:
        print("    first FAIL message: %s" % fails[0][:200])
        print("    FAIL blocks with the named tag %r, not a build failure: %d" % (tag, len(tagged)))
    return {"ran": ran is not None and int(ran.group(1)) >= 1, "ok": passed and p.returncode == 0,
            "caught": p.returncode != 0 and not errors and len(tagged) >= 1}


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("mutants: refusing: a GIT_* variable is set (R43)")
        return 2
    if not ENV["TMPDIR"] or not os.path.isdir(ENV["TMPDIR"]):
        print("mutants: refusing: TMPDIR is not a folder")
        return 2
    for p in (RF, LAUNCH):
        print("mutants: working tree %s sha256 %s" % (p, sha(os.path.join(REPO, p))))
    named = sorted({t for m in MUTANTS for t in m[4]})
    root = copy("control")
    print("control: the unmutated copy, every named test")
    control = all(run_test(root, t)["ok"] for t in named)
    print("control: %s" % ("ok" if control else "FAIL"))
    caught = 0
    for name, what, path, edits, tests in MUTANTS:
        root = copy(name)
        f = os.path.join(root, path)
        text = open(f, encoding="utf-8").read()
        for old, new in edits:
            if text.count(old) != 1:
                print("%s: refusing: its old text occurs %d times in %s: %r" % (name, text.count(old), path, old))
                return 2
            text = text.replace(old, new)
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("%s (%s): %s sha256 %s" % (name, what, path, sha(f)))
        res = [run_test(root, t) for t in tests]
        ok = all(r["ran"] and r["caught"] for r in res)
        caught += ok
        print("%s: %s by %s" % (name, "CAUGHT" if ok else "NOT CAUGHT", ", ".join("%s %s" % (t[0][:-3], t[1])
                                                                                  for t in tests)))
    good = control and caught == len(MUTANTS)
    print("MUTANTS=%s caught=%d/%d control=%s" % ("PASS" if good else "FAIL", caught, len(MUTANTS),
                                                  "ok" if control else "FAIL"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
