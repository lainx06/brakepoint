#!/usr/bin/env python3
"""T-16 plan step 1 (plan.md section 6.1; docs/evidence/T-15/model_tests.py with T-16's files and test module, and no
information child): run tests/host/test_sim_core2d.py in a clean child and judge the phase.

    python3 -I -B docs/evidence/T-16/core_tests.py red|green

Prints the commit (HEAD), the `git status --porcelain` lines of the core headers, the driver, the test file and the
integers check, their sha256, the child's Python version and command, the child's whole output (unittest -v; the
checkout's path in it written <repo>, by plain string replacement, so the record holds no absolute path) and its exit
status, then the counts. The child runs in tests/host with an environment of PATH and HOME, and TMPDIR when the
caller has one (the tests' gcc, patch and temporary folders write there; without it they use /tmp):
    python3 -B -X pycache_prefix=build/t16/pycache-<phase> -W ignore::ResourceWarning -m unittest -v test_sim_core2d
The pycache prefix is a new, empty folder made by this script (refused if it exists), and the test module builds its
driver with gcc into a new temporary folder on every run, so nothing is reused (a clean build, CLAUDE.md).
  red    PASS when every test FAILs (none ok, none ERROR) and each failure's message starts with the test's own tag
         (P1, X2, N1, T3, A2, C4, B1, E2, I1, ...: the test name's second word), so each fails for its reason.
  green  PASS when every test is ok.
Last line: RED=PASS|FAIL or GREEN=PASS|FAIL with the counts. Exit 0 PASS, 1 FAIL, 2 bad input."""

import hashlib
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "T-15"))
import a2_ruled  # noqa: E402  (T-15's: git through host/src_stamp.py's pinned git, GIT_* refused)

REPO = a2_ruled.REPO
HOST = os.path.join(REPO, "tests", "host")
FILES = ("target/include/sim_core.h", "target/include/sim_scenario.h", "tests/host/sim_core2d_host.c",
         "tests/host/test_sim_core2d.py", "docs/evidence/T-16/int_check.py")
RESULT = re.compile(r"^(test_\S+) \(test_sim_core2d\.(\w+)\.(test_\S+)\) \.\.\. (ok|FAIL|ERROR)$")
HEAD = re.compile(r"^(FAIL|ERROR): (test_\S+) \(test_sim_core2d\.\w+\.test_\S+\)$")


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
        print("core_tests: refusing: %s" % e)
        return 2
    print("core_tests %s: HEAD %s" % (phase, head))
    print("git status --porcelain of the files: %s" % (status.strip().replace("\n", "; ") or "(none: as HEAD)"))
    for f in FILES:
        p = os.path.join(REPO, f)
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            print("core_tests: refusing: %s is missing or empty" % f)
            return 2
        with open(p, "rb") as fh:
            data = fh.read()
        print("sha256 %s  %s (%d bytes)" % (hashlib.sha256(data).hexdigest(), f, len(data)))
    prefix = os.path.join(REPO, "build", "t16", "pycache-%s" % phase)
    if os.path.lexists(prefix):
        print("core_tests: refusing: build/t16/pycache-%s exists (a clean run needs a new one)" % phase)
        return 2
    os.makedirs(prefix)
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
    if os.environ.get("TMPDIR"):
        env["TMPDIR"] = os.environ["TMPDIR"]
    print("child environment: %s" % " ".join(sorted(env)))
    py = "/usr/bin/python3"
    ver = subprocess.run([py, "--version"], capture_output=True, env=env, timeout=60, stdin=subprocess.DEVNULL)
    print("child python: %s %s" % (py, (ver.stdout + ver.stderr).decode().strip()))
    base = [py, "-B", "-X", "pycache_prefix=" + prefix]
    args = base + ["-W", "ignore::ResourceWarning", "-m", "unittest", "-v", "test_sim_core2d"]
    print("child command (in tests/host): %s" % " ".join(
        a.replace(prefix, "build/t16/pycache-%s" % phase) for a in args))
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
    print("GREEN=%s tests=%d ok=%d" % ("PASS" if ok else "FAIL", total, counts["ok"]))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
