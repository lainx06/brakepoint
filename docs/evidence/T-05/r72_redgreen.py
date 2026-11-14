#!/usr/bin/env python3
"""T-05, ruling R72: red, then green, for "a capture that needed SIGTERM".

Capture trial 1 (docs/evidence/T-05/stop-u1.md) showed that tracelogger in daemon mode does not end after
TraceEvent(_NTO_TRACE_STOP): lab_test had to send it SIGTERM, after which it exited with status 0. R72: lab_test
sends that one SIGTERM itself, and the capture is ok only if tracelogger then exits with status 0.

Old side (red), built from git objects of OLD_COMMIT in a temporary folder, never from the working tree:
  1. the old state rule on trial 1's facts (it did not end within the wait; exit status 0 after lab_test's SIGTERM)
     says stop_timeout: such a capture can never be ok;
  2. the source conditions of tests/host/test_lab_ktrace.py as they are now (the R72 ones), applied to the old
     lab_test.c, name what is missing.
New side (green), built from the working tree in a temporary folder:
  3. the new state rule on the same capture, recorded the R72 way, says ok; without the signal, still running after
     the wait, or ended by the signal itself, it does not;
  4. the same source conditions find nothing wrong in the new lab_test.c.

Usage (from the repository root): python3 -I docs/evidence/T-05/r72_redgreen.py OLD_COMMIT [--old-only]
Prints one CHECK line per item. Exit 0 if every check passed.
"""

import os
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
HEADER, HARNESS, LAB_TEST = "target/include/lab_ktrace.h", "tests/host/lab_ktrace_host.c", "target/tests/lab_test.c"
C6 = 5483367   # capture trial 1, row C6: the trace file's size in bytes (its KTRACE line)
FAILED = []


def check(ok, text):
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", text))
    if not ok:
        FAILED.append(text)


def git_show(commit, path):
    r = subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (commit, path)], capture_output=True, timeout=60)
    if r.returncode != 0 or not r.stdout:
        raise SystemExit("cannot read %s at %s" % (path, commit))
    return r.stdout.decode("utf-8")


def build(folder, header, harness):
    """Compile the harness against the given header text, both written fresh into folder; returns the program."""
    os.makedirs(os.path.join(folder, "include"))
    for name, text in ((os.path.join("include", "lab_ktrace.h"), header), ("lab_ktrace_host.c", harness)):
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(text)
    exe = os.path.join(folder, "lab_ktrace_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", os.path.join(folder, "include"),
                    "-o", exe, os.path.join(folder, "lab_ktrace_host.c")], check=True, capture_output=True, timeout=120)
    return exe


def state(exe, facts):
    r = subprocess.run([exe, "state"] + [str(x) for x in facts], capture_output=True, text=True, timeout=60)
    return r.stdout.strip() if r.returncode == 0 else "harness error: %s" % r.stdout.strip()


def read(path):
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        return f.read()


def main(argv):
    if len(argv) not in (1, 2) or (len(argv) == 2 and argv[1] != "--old-only"):
        print(__doc__)
        return 2
    old = argv[0]
    import test_lab_ktrace   # the working tree's test module: its source conditions are the R72 ones
    with tempfile.TemporaryDirectory() as tmp:
        print("old side: %s at %s, built from git objects" % (HEADER, old))
        exe = build(os.path.join(tmp, "old"), git_show(old, HEADER), git_show(old, HARNESS))
        # old form: spawned died_early ready started stopped exited exit_code bytes hashed
        got = state(exe, [1, 0, 1, 1, 1, 0, 0, C6, 1])
        check(got == "stop_timeout", "RED 1: the old rule on trial 1's capture (needed SIGTERM, then exit status 0) "
                                     "says %s" % got)
        problems = test_lab_ktrace.capture_problems(git_show(old, LAB_TEST))
        for p in problems:
            print("   old lab_test.c: %s" % p)
        check(any("exactly one SIGTERM after the stop" in p for p in problems) and len(problems) >= 2,
              "RED 2: the R72 source conditions name %d thing(s) missing in the old lab_test.c" % len(problems))
        if len(argv) == 2:
            print("old side only (--old-only): the new side is not built yet")
            return 1 if FAILED else 0
        print("new side: the working tree's %s, built fresh" % HEADER)
        exe = build(os.path.join(tmp, "new"), read(HEADER), read(HARNESS))
        # new form: spawned died_early ready started stopped signalled exited exit_code bytes hashed
        good = [1, 0, 1, 1, 1, 1, 1, 0, C6, 1]
        got = state(exe, good)
        check(got == "ok", "GREEN 3a: the R72 rule on the same capture (one SIGTERM sent, exit status 0 within the "
                           "wait) says %s" % got)
        for index, value, want, what in ((5, 0, "stop_signal_failed", "the signal could not be sent"),
                                         (6, 0, "stop_timeout", "still running after the wait"),
                                         (7, 143, "exit_nonzero", "ended by the signal itself")):
            facts = list(good)
            facts[index] = value
            got = state(exe, facts)
            check(got == want, "GREEN 3b: %s -> %s" % (what, got))
        problems = test_lab_ktrace.capture_problems(read(LAB_TEST))
        for p in problems:
            print("   new lab_test.c: %s" % p)
        check(problems == [], "GREEN 4: the R72 source conditions find %d problem(s) in the new lab_test.c"
              % len(problems))
    print("r72 red/green: %s" % ("ALL PASS" if not FAILED else "%d FAILED" % len(FAILED)))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
