#!/usr/bin/env python3
"""T-15 step (2) (plan.md section 6.1): run tests/host/test_sim_model_2d.py in a clean child and judge the phase.

    python3 -I -B docs/evidence/T-15/model_tests.py red|green

Prints the commit (HEAD), the `git status --porcelain` lines of the model and the test file, the sha256 of both
files, the child's Python version and command, the child's whole output (unittest -v; the checkout's path in it
written <repo>, by plain string replacement, so the record holds no absolute path) and its exit status, then the
counts. The child runs in tests/host with an environment of PATH and HOME only:
    python3 -B -X pycache_prefix=build/t15/pycache-<phase> -W ignore::ResourceWarning -m unittest -v test_sim_model_2d
The pycache prefix is a new, empty folder made by this script (refused if it exists): `-B` stops Python writing
bytecode but not reading it, and the prefix makes the child read none (a clean build, CLAUDE.md).
  red    PASS when every test FAILs (none ok, none ERROR) and each failure's message starts with the test's own tag
         (E1, E3b, T2, C4, R1, ...: the test name's second word), so each fails for its reason, not by a crash.
  green  PASS when every test is ok; then a second child prints test_sim_model_2d.info() (T2, T3 and C9's measured
         values, information: no test prints, a print would split unittest's result lines).
Last line: RED=PASS|FAIL or GREEN=PASS|FAIL with the counts. Exit 0 PASS, 1 FAIL, 2 bad input."""

import hashlib
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import a2_ruled  # noqa: E402  (git through host/src_stamp.py's pinned git, GIT_* refused)

REPO = a2_ruled.REPO
HOST = os.path.join(REPO, "tests", "host")
FILES = ("tests/host/sim_model.py", "tests/host/test_sim_model_2d.py")
RESULT = re.compile(r"^(test_\S+) \(test_sim_model_2d\.(\w+)\.(test_\S+)\) \.\.\. (ok|FAIL|ERROR)$")
HEAD = re.compile(r"^(FAIL|ERROR): (test_\S+) \(test_sim_model_2d\.\w+\.test_\S+\)$")


def child(args, env, label):
    p = subprocess.run(args, cwd=HOST, env=env, capture_output=True, timeout=1800, stdin=subprocess.DEVNULL)
    out = (p.stdout + p.stderr).decode("utf-8", "replace").replace(REPO + os.sep, "<repo>" + os.sep)
    print("--- %s: exit %d, output follows (stdout, then stderr; the checkout's path written <repo>) ---" % (
        label, p.returncode))
    print(out.rstrip("\n"))
    print("--- %s: end ---" % label)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")


def main(argv):
    if len(argv) != 1 or argv[0] not in ("red", "green"):
        print(__doc__, file=sys.stderr)
        return 2
    phase = argv[0]
    try:
        head = a2_ruled.git("rev-parse", "HEAD").decode().strip()
        status = a2_ruled.git("status", "--porcelain", "--", *FILES).decode()
    except a2_ruled.Bad as e:
        print("model_tests: refusing: %s" % e)
        return 2
    print("model_tests %s: HEAD %s" % (phase, head))
    print("git status --porcelain of the two files: %s" % (status.strip().replace("\n", "; ") or "(none: as HEAD)"))
    for f in FILES:
        p = os.path.join(REPO, f)
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            print("model_tests: refusing: %s is missing or empty" % f)
            return 2
        with open(p, "rb") as fh:
            data = fh.read()
        print("sha256 %s  %s (%d bytes)" % (hashlib.sha256(data).hexdigest(), f, len(data)))
    prefix = os.path.join(REPO, "build", "t15", "pycache-%s" % phase)
    if os.path.lexists(prefix):
        print("model_tests: refusing: build/t15/pycache-%s exists (a clean run needs a new one)" % phase)
        return 2
    os.makedirs(prefix)
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
    py = "/usr/bin/python3"
    ver = subprocess.run([py, "--version"], capture_output=True, env=env, timeout=60, stdin=subprocess.DEVNULL)
    print("child python: %s %s" % (py, (ver.stdout + ver.stderr).decode().strip()))
    base = [py, "-B", "-X", "pycache_prefix=" + prefix]
    args = base + ["-W", "ignore::ResourceWarning", "-m", "unittest", "-v", "test_sim_model_2d"]
    print("child command (in tests/host): %s" % " ".join(
        a.replace(prefix, "build/t15/pycache-%s" % phase) for a in args))
    rc, _, err = child(args, env, "unittest")
    lines = err.split("\n")
    results = [RESULT.match(ln) for ln in lines]
    results = [m for m in results if m and m.group(1) == m.group(3)]
    counts = {k: sum(1 for m in results if m.group(4) == k) for k in ("ok", "FAIL", "ERROR")}
    ran = re.findall(r"^Ran ([0-9]+) tests? in ", err, re.M)
    total = len(results)
    print("result lines: %d (ok %d, FAIL %d, ERROR %d); unittest's Ran line: %s" % (
        total, counts["ok"], counts["FAIL"], counts["ERROR"], ran))
    ok = total > 0 and ran == [str(total)]
    if phase == "red":
        tags = {}
        for i, ln in enumerate(lines):
            m = HEAD.match(ln)
            if not m:
                continue
            msg = next((x for x in lines[i + 1:] if x.startswith("AssertionError: ")), "")
            tags[m.group(2)] = msg
        bad = []
        for m in results:
            name = m.group(1)
            want = name.split("_")[1].upper()
            msg = tags.get(name, "")
            got = msg[len("AssertionError: "):].split(":")[0].upper()
            good = m.group(4) == "FAIL" and got == want
            print("  %s %s: %s; message %r" % ("AS-EXPECTED" if good else "UNEXPECTED", name, m.group(4), msg[:110]))
            if not good:
                bad.append(name)
        ok = ok and rc != 0 and counts["FAIL"] == total and not bad
        print("RED=%s tests=%d fail_with_own_tag=%d unexpected=%d" % ("PASS" if ok else "FAIL", total,
                                                                      total - len(bad), len(bad)))
        return 0 if ok else 1
    ok = ok and rc == 0 and counts["ok"] == total
    if ok:
        irc, _, _ = child(base + ["-c", "import test_sim_model_2d as t; t.info()"], env, "information")
        ok = irc == 0
    print("GREEN=%s tests=%d ok=%d" % ("PASS" if ok else "FAIL", total, counts["ok"]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
