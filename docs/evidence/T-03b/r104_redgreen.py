#!/usr/bin/env python3
"""T-03b, ruling R104 #1: row I1's stat expectation by design (stat_log must work, stat_ctl EPERM), with the policy
lines cited beside the judge's table and in isolation.md; red on the code before R104, then green.

    python3 -I docs/evidence/T-03b/r104_redgreen.py OLD_COMMIT FIX_COMMIT

A fresh clone of FIX_COMMIT, run with the GIT_* variables removed (R43). Green: the test modules that read or run the
changed files pass on FIX_COMMIT as committed. Red: the same clone with the judge header and isolation.md taken from
OLD_COMMIT (the commit that recorded R104, before any code), the tests kept as in FIX_COMMIT: exactly the tests listed
below fail, each for its own stated reason (a needle its failure text must contain), and every other test of those
modules passes (the policy-line tests among them: the policy does not change). A CHECK line is printed for every claim.
Exit 0 only if every CHECK passes. Nothing in the repository is written; the clone is deleted at the end.
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SWAP = ("target/include/lab_judge.h", "docs/evidence/T-03b/isolation.md")
MODULES = ("test_t03b_r104", "test_t03b_r103", "test_lab_judge", "test_ctrl")
# test id -> a text its red failure must show (why it is red on the old code)
RED = {
    "test_t03b_r104.TheCitationIsBesideTheExpectation.test_the_judge_cites_the_policy_beside_its_table":
        "lab-policy.txt lines 18-19",
    "test_t03b_r104.TheCitationIsBesideTheExpectation.test_isolation_md_cites_the_policy_in_both_stat_rows":
        "lab-policy.txt lines 18-19",
    "test_t03b_r103.FC4TheStatProbe.test_the_judges_expected_errnos_are_isolation_mds":
        "('EPERM', 'EPERM', 'EPERM') != ('0', 'EPERM', 'EPERM')",
    "test_lab_judge.TestRowsI.test_i1": "stat_log_not_refused",
    "test_lab_judge.TestRowI1R103.test_the_documented_report_passes": "stat_log_not_refused",
    "test_lab_judge.TestRowI1R103.test_each_action_needs_its_documented_errno": "PASS",
    "test_lab_judge.TestRowI1R103.test_stat_log_must_work_and_stat_ctl_must_be_refused": "stat_log_not_refused",
}

bad = 0


def check(ok, what):
    global bad
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", what))
    if not ok:
        bad = 1


def run(cmd, cwd, env=None, timeout=3000):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)


def unittests(clone, env):
    """{test id: 'ok'|'FAIL'|'ERROR'} and {test id: failure text} for MODULES, run in the clone (one unittest
    discover per module: python3 -I keeps the current folder off sys.path, discover -s puts tests/host on it)."""
    status, texts, outs = {}, {}, []
    for mod in MODULES:
        p = run([sys.executable, "-I", "-W", "ignore", "-m", "unittest", "discover", "-v", "-s", "tests/host", "-t",
                 "tests/host", "-p", mod + ".py"], clone, env)
        out = p.stdout + p.stderr
        outs.append(out)
        for m in re.finditer(r"(?m)^(\w+) \(([\w.]+)\)", out):   # the verbose line of every test that ran
            status.setdefault(m.group(2), "ok")
        for m in re.finditer(r"(?ms)^(FAIL|ERROR): \w+ \(([\w.]+)\)[^\n]*\n-+\n(.*?)(?=^={20,}|^-{20,}\nRan )", out):
            if status.get(m.group(2)) != "ERROR":
                status[m.group(2)] = m.group(1)
            texts[m.group(2)] = texts.get(m.group(2), "") + m.group(3)
        if "Ran " not in out:
            status["%s (did not run)" % mod] = "ERROR"
    return status, texts, "\n".join(outs)


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    old, fix = argv[1], argv[2]
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    tmp = tempfile.mkdtemp()
    clone = os.path.join(tmp, "repo")
    try:
        for c in (old, fix):
            print("%s = %s" % (c, run(["git", "-C", REPO, "rev-parse", c], REPO, env).stdout.strip()))
        r = run(["git", "clone", "--quiet", "--no-hardlinks", REPO, clone], tmp, env)
        check(r.returncode == 0, "fresh clone made")
        r = run(["git", "-C", clone, "checkout", "--quiet", fix], clone, env)
        check(r.returncode == 0, "the clone is at %s" % fix)
        for f in SWAP:
            d = run(["git", "-C", clone, "diff", "--quiet", old, fix, "--", f], clone, env)
            check(d.returncode == 1, "%s differs between %s and %s (a file R104 changes)" % (f, old, fix))
        status, texts, out = unittests(clone, env)
        print("green: %d tests run, %d ok" % (len(status), sum(v == "ok" for v in status.values())))
        check(len(status) > 0 and all(v == "ok" for v in status.values()),
              "green: every test of %s passes on %s" % (", ".join(MODULES), fix))
        check(set(RED) <= set(status), "green: every R104 red test named here exists and ran (%d)" % len(RED))
        r = run(["git", "-C", clone, "checkout", "--quiet", old, "--"] + list(SWAP), clone, env)
        check(r.returncode == 0, "red: %s taken from %s" % (" and ".join(SWAP), old))
        status, texts, out = unittests(clone, env)
        failed = {t for t, v in status.items() if v in ("FAIL", "ERROR")}
        print("red: %d tests run, %d failed or errored" % (len(status), len(failed)))
        check(failed == set(RED), "red: exactly the %d named tests fail, no other (extra: %s; missing: %s)" % (
            len(RED), sorted(failed - set(RED)), sorted(set(RED) - failed)))
        for t, needle in sorted(RED.items()):
            txt = texts.get(t, "")
            check(t in failed and needle in txt, "red, %s: %s for its reason (%r)" % (
                t.split(".", 1)[1], status.get(t, "not run"), needle))
        if bad:
            print(out[-6000:])
    finally:
        shutil.rmtree(tmp)
    print("r104 red/green: %s" % ("every CHECK passed" if not bad else "a CHECK failed"))
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))
