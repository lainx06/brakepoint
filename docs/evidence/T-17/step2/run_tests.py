#!/usr/bin/env python3
"""T-17 plan step 2: the red and the green runs of the step's tests (plan section 8 step 2; CLAUDE.md: every fix red
first, then green, each from a clean build). Throwaway evidence code, stdlib only.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/step2/run_tests.py NAME

It prints the inputs (HEAD, whether target/ differs from HEAD, the sha256 of the core's headers, simd.c and each test
and driver file, gcc's version), then runs each module below by itself, `python3 -I -B -W ignore::ResourceWarning -m
unittest discover -v -s tests/host -t tests/host -p <file>`, in a child whose environment is PATH and HOME only. Every
test builds its own drivers with gcc into a fresh temporary folder, so each run is a clean build. The full output of
each module goes to build/t17/<NAME>-<module>.txt; this prints each result line and, for each failure or error, its
first message line (the test's tag comes first, CLAUDE.md lesson T-04c), then one line per module: ran, failures,
errors, exit. Exit 0 when every module ran (the verdicts are the lines), 2 on a usage fault."""

import hashlib
import os
import re
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "..", ".."))
MODULES = ("test_t17_grammar.py", "test_t17_sections.py", "test_t17_replay.py", "test_t17_simd_source.py",
           "test_t07_grammar.py")
INPUTS = ("target/include/sim_core.h", "target/include/sim_scenario.h", "target/sim/simd.c", "tests/host/sim_model.py",
          "tests/host/t17_cases.py", "tests/host/sim_section2d_host.c", "tests/host/sim_replay2d.c",
          "tests/host/sim_host.c", "tests/host/sim_replay.c") + tuple("tests/host/" + m for m in MODULES)
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}


def sh(args):
    p = subprocess.run(args, capture_output=True, env=ENV, cwd=REPO, timeout=120, stdin=subprocess.DEVNULL)
    return p.returncode, p.stdout.decode("utf-8", "replace")


def main(argv):
    if len(argv) != 1 or not re.fullmatch(r"[a-z0-9-]{1,20}", argv[0]):
        print(__doc__, file=sys.stderr)
        return 2
    name = argv[0]
    out_dir = os.path.join(REPO, "build", "t17")
    os.makedirs(out_dir, exist_ok=True)
    print("run %s" % name)
    with open(os.path.realpath(__file__), "rb") as f:
        print("script docs/evidence/T-17/step2/run_tests.py sha256 %s" % hashlib.sha256(f.read()).hexdigest())
    print("HEAD %s" % sh(["git", "rev-parse", "HEAD"])[1].strip())
    rc, diff = sh(["git", "status", "--porcelain", "--", "target"])
    print("target/ against HEAD: %s" % ("unchanged" if diff.strip() == "" else "changed: " + " ".join(
        l[3:] for l in diff.rstrip("\n").split("\n"))))   # porcelain's "XY path": strip() would cut " M"'s space
    print("gcc: %s" % sh(["gcc", "--version"])[1].split("\n")[0])
    print("python: %s" % sys.version.split()[0])
    for p in INPUTS:
        with open(os.path.join(REPO, p), "rb") as f:
            body = f.read()
        rc, head = sh(["git", "show", "HEAD:" + p])
        at_head = "new, not at HEAD" if rc != 0 else "same as HEAD" if head.encode("utf-8") == body else "changed"
        print("  %s  %s  (%s)" % (hashlib.sha256(body).hexdigest(), p, at_head))
    for m in MODULES:
        cmd = [sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover", "-v", "-s",
               "tests/host", "-t", "tests/host", "-p", m]
        p = subprocess.run(cmd, capture_output=True, env=ENV, cwd=REPO, timeout=3000, stdin=subprocess.DEVNULL)
        text = p.stdout.decode("utf-8", "replace") + p.stderr.decode("utf-8", "replace")
        with open(os.path.join(out_dir, "%s-%s.txt" % (name, m[:-3])), "w", encoding="utf-8") as f:
            f.write(text)
        print("$ python3 -I -B -W ignore::ResourceWarning -m unittest discover -v -s tests/host -t tests/host -p %s" % m)
        for l in text.split("\n"):
            if re.search(r" \.\.\. (ok|FAIL|ERROR|skipped.*)$", l) or re.match(r"^(FAIL|ERROR): ", l):
                print("  " + l)
            elif re.match(r"^(AssertionError|[A-Za-z]+Error): ", l):
                print("    " + l[:300])
        ran = re.search(r"^Ran (\d+) tests? in [0-9.]+s$", text, re.M)
        res = re.search(r"^(OK|FAILED \((?:failures=(\d+))?(?:, )?(?:errors=(\d+))?\))", text, re.M)
        print("%s: ran %s, failures %s, errors %s, exit %d" % (
            m[:-3], ran.group(1) if ran else "?", (res.group(2) or "0") if res else "?",
            (res.group(3) or "0") if res else "?", p.returncode))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
