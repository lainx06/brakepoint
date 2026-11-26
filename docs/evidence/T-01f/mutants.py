#!/usr/bin/env python3
"""T-01f scope 6 (plan.md 1.6, R285, R288): R285's five tests (B1p, E1, E1t, KT, E1u), now held to their exact refusal
lines, each run on a mutant of host/build_tools.py that still refuses, with a non-zero exit and nothing made, but with
another message that still holds the old needles. In a clean clone of COMMIT (the fix commit) under
build/t01f/mutants/, each mutant is one str.replace that must change exactly one place; for each, the start commit's
version of the test (214db3d's file, copied in as tests/host/<name>_old.py) and the new one run, under env -i with
named variables (HOME and TMPDIR a folder outside the repository). Expected: old PASS (its needles still match), new
FAIL (its exact line is gone), and each named test ran. One line per run, then `mutants: N wrong`.

  python3 -I -B docs/evidence/T-01f/mutants.py COMMIT > build/t01f/mutants.txt 2>&1
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
START = "214db3ded221499f4e90706f5594dbb87210487d"
TOP = os.path.join(ROOT, "build", "t01f", "mutants")
GIT = ["/usr/bin/git"]
GIT_ENV = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}
BT = "host/build_tools.py"
MUTANTS = [
    ("M1", '"%s (CRASHLAB_MK_PARENT_MAKE): run the build with one make, from the top"',
     '"%s (CRASHLAB_MK_PARENT_MAKE): refused (mutant M1)"',
     [("test_t01e_build_chain", "test_b1p_a_parent_identity_that_is_not_this_make")]),
    # M2: plan 1.6's text without its two quote marks; the literal is "QNX_TARGET (%s) is not the target tree of the
    # SDP of QNX_HOST (%s/target/qnx, both compared ", so the quoted fragment occurs nowhere (the first try, stop-a5.md)
    ("M2", 'is not the target tree of the SDP of QNX_HOST (%s/target/qnx, ',
     'is refused (mutant M2) for QNX_HOST (%s/target/qnx, ',
     [("test_t01e_paste_sdp", "test_e1_a_qnx_target_of_another_tree"),
      ("test_t01e_paste_sdp", "test_e1t_a_qnx_target_of_another_tree_for_make_target")]),
    ("M3", '"%s (%s): its SHA-512 is not listed in any SDP package descriptor for %s%s"',
     '"%s (%s): listed by no descriptor (mutant M3) for %s%s"',
     [("test_t01e_paste_sdp", "test_kt_an_unlisted_host_traceprinter")]),
    ("M4", '"traceprinter (%s): its SHA-512 is not listed in any SDP package descriptor for %s%s"',
     '"traceprinter (%s): listed by no descriptor (mutant M4) for %s%s"',
     [("test_t01e_paste_sdp", "test_e1u_an_unlisted_traceprinter")]),
]


def git(*args, cwd=None):
    return subprocess.run(GIT + list(args), cwd=cwd, env=GIT_ENV, capture_output=True, text=True, timeout=300,
                          check=True).stdout


def run_test(repo, module, test, home, tmp):
    """(result, the first failure line) of one test of tests/host/<module>.py"""
    p = subprocess.run([sys.executable, "-I", "-B", "-W", "ignore::ResourceWarning", "-m", "unittest", "discover",
                        "-v", "-s", "tests/host", "-t", "tests/host", "-p", module + ".py", "-k", test], cwd=repo,
                       env={"PATH": "/usr/bin:/bin", "HOME": home, "LC_ALL": "C", "TMPDIR": tmp},
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1200)
    out = p.stdout + p.stderr
    ran = re.findall(r"(?m)^Ran (\d+) tests? in ", out)
    m = re.search(r"(?m)^(%s) \(.*\) \.\.\. (ok|FAIL|ERROR)$" % re.escape(test), out)
    first = next((l for l in out.split("\n") if l.startswith("AssertionError: ")), "")
    return (m.group(2) if m else "DID-NOT-RUN"), (ran[0] if ran else "0"), first[:220]


def main(argv):
    if len(argv) != 1:
        print("usage: mutants.py COMMIT")
        return 2
    commit = git("-C", ROOT, "rev-parse", "--verify", "-q", argv[0] + "^{commit}").strip()
    if os.path.lexists(TOP):
        shutil.rmtree(TOP)
    os.makedirs(TOP)
    repo = os.path.join(TOP, "repo")
    git("clone", "--quiet", "--no-local", "--", ROOT, repo)
    git("-C", repo, "-c", "advice.detachedHead=false", "checkout", "--quiet", commit)
    print("mutants: commit=%s start=%s" % (commit, START))
    for module in ("test_t01e_build_chain", "test_t01e_paste_sdp"):
        old = git("-C", ROOT, "show", "%s:tests/host/%s.py" % (START, module))
        with open(os.path.join(repo, "tests", "host", module + "_old.py"), "w", encoding="utf-8") as f:
            f.write(old)
    with open(os.path.join(repo, BT), encoding="utf-8") as f:
        clean = f.read()
    wrong = 0
    t = tempfile.mkdtemp()
    try:
        for name, old_text, new_text, tests in MUTANTS:
            n = clean.count(old_text)
            print("%s: replace %s with %s: %d place(s)" % (name, old_text, new_text, n))
            if n != 1:
                print("%s: WRONG (the text must occur exactly once)" % name)
                wrong += 1
                continue
            with open(os.path.join(repo, BT), "w", encoding="utf-8") as f:
                f.write(clean.replace(old_text, new_text))
            for module, test in tests:
                for kind, mod in (("old", module + "_old"), ("new", module)):
                    home, tmp = tempfile.mkdtemp(dir=t), tempfile.mkdtemp(dir=t)
                    res, ran, first = run_test(repo, mod, test, home, tmp)
                    want = "ok" if kind == "old" else "FAIL"
                    ok = res == want and ran == "1"
                    wrong += not ok
                    print("%s %-4s %-55s %-5s ran=%s %s | %s" % (name, kind, test, res, ran, "OK" if ok else "WRONG",
                                                                  first))
        with open(os.path.join(repo, BT), "w", encoding="utf-8") as f:
            f.write(clean)
        for module, test in [x for m in MUTANTS for x in m[3]]:   # control: the new tests on the clean fix
            home, tmp = tempfile.mkdtemp(dir=t), tempfile.mkdtemp(dir=t)
            res, ran, first = run_test(repo, module, test, home, tmp)
            ok = res == "ok" and ran == "1"
            wrong += not ok
            print("clean new  %-55s %-5s ran=%s %s" % (test, res, ran, "OK" if ok else "WRONG"))
    finally:
        shutil.rmtree(t)
        shutil.rmtree(repo)
    print("mutants: %d wrong" % wrong)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
