#!/usr/bin/env python3
"""T-03b, ruling R101: F-M3-2 (a run's files hashed recursively) and F-M3-3 (the disk-data test made deterministic),
each red first, then green; and no verdict changed.

    python3 -I docs/evidence/T-03b/r101_redgreen.py FIX_COMMIT

Fresh clones of FIX_COMMIT, run with the GIT_* variables removed (the run gate's replay refuses them, R43); the code
before R101 is taken from 4e4336c (the Milestone 3 stop). A CHECK line is printed for every claim:
  F-M3-2 green: the checker's tests all pass on FIX_COMMIT;
  F-M3-2 red:   with checker/check.py and host/baseline_gate.py from 4e4336c, exactly the three R101 tests fail, the
                end-to-end one because the changed ktrace/C6.kev of the committed enforcing run is not caught (exit 0,
                not 1);
  no verdict changed: FIX_COMMIT's checker/check.py baseline on that run equals 4e4336c's proposed-baseline.json in
                every cell and every row judged; only the run's file list (the folder "ktrace" -> ktrace/C6.kev and
                ktrace/C7.kev) and the hashes of the two changed files (check.py, the gate) differ; and the code that
                decides a verdict (rules, report, evidence_in) has no diff;
  F-M3-3:       test_changed_disk_data_is_refused with the scratch disk's first random byte forced to 0xff: 4e4336c's
                version fails (the bug reproduced), FIX_COMMIT's passes; FIX_COMMIT's also passes with 0x00 and as it is.
Exit 0 only if every CHECK passes. Nothing in the repository is written.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OLD = "4e4336c"
SWAP = ("checker/check.py", "host/baseline_gate.py")
NEW_TESTS = ["test_checker_baseline_gate.Gate.test_a_file_in_a_run_subfolder",
             "test_checker_baseline_gate.Previous.test_a_records_run_files_below_a_subfolder",
             "test_checker_baseline_gate.RealTree.test_a_file_in_a_run_subfolder_is_hashed_and_guarded"]
RUN = "docs/evidence/T-03b/runs/lab-20261115T211523Z"
ROWS = "C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2"
GUARD = ["--guard", "host/src_stamp.py", "--guard", "tests/host/sim_replay.c", "--guard", "host/baseline_gate.py"]
VERDICT_CODE = ("checker/rules.py", "checker/report.py", "checker/evidence_in.py", "checker/thresholds.json")
FAILED_RE = re.compile(r"^(?:FAIL|ERROR): (\w+) \((\w+)\.(\w+)\.\w+\)", re.M)
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
PROBE = r'''
import os, sys, unittest
sys.path.insert(0, sys.argv[1])
mod = __import__(sys.argv[2])
real = os.urandom
if sys.argv[3] != "as-is":
    byte = bytes([int(sys.argv[3], 16)])
    mod.os.urandom = lambda n: (byte + real(n)[1:]) if n == 16 * 512 else real(n)   # the scratch disk's first byte
suite = unittest.defaultTestLoader.loadTestsFromName("TestDiskExtents.test_changed_disk_data_is_refused", mod)
r = unittest.TextTestRunner(stream=open(os.devnull, "w")).run(suite)
print("failures=%d errors=%d" % (len(r.failures), len(r.errors)))
for _, tb in r.failures + r.errors:
    print(tb.strip().splitlines()[-1][:150])
'''
CHECKS = []


def check(ok, text):
    CHECKS.append(ok)
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", text))


def git(*args, cwd=REPO):
    return subprocess.run(["git", "--no-replace-objects"] + list(args), cwd=cwd, capture_output=True, env=ENV,
                          check=True).stdout


def clone(tmp, commit, swap=()):
    tree = os.path.join(tmp, "tree")
    git("clone", "-q", "--no-local", REPO, tree)
    git("checkout", "-q", "--detach", commit, cwd=tree)
    for path in swap:
        with open(os.path.join(tree, path), "wb") as f:
            f.write(git("show", "%s:%s" % (OLD, path)))
    return tree


def run_tests(tree, pattern):
    p = subprocess.run([sys.executable, "-I", "-W", "ignore", "-m", "unittest", "discover", "-s", "tests/host", "-t",
                        "tests/host", "-p", pattern], cwd=tree, capture_output=True, text=True, timeout=3600, env=ENV)
    out = p.stdout + p.stderr
    ran = re.search(r"^Ran (\d+) tests? in", out, re.M)
    blocks = {}
    for part in re.split(r"^={20,}\n", out, flags=re.M):
        m = FAILED_RE.match(part)
        if m:
            name, mod, cls = m.groups()
            blocks["%s.%s.%s" % (mod, cls, name)] = blocks.get("%s.%s.%s" % (mod, cls, name), "") + part
    return p.returncode, int(ran.group(1)) if ran else 0, blocks


def message(block):
    lines = [l for l in block.split("\n") if l.strip() and not re.fullmatch(r"-{20,}", l.strip())]
    named = [l for l in lines if re.match(r"^[\w.]+(?:Error|Exception|Refused)\b", l)]
    return (named[0] if named else (lines[-1] if lines else "(no message)")).strip()[:160]


def probe(tree, module, byte):
    with tempfile.TemporaryDirectory() as d:
        script = os.path.join(d, "probe.py")
        with open(script, "w") as f:
            f.write(PROBE)
        p = subprocess.run([sys.executable, "-I", script, os.path.join(tree, "tests", "host"), module, byte],
                           capture_output=True, text=True, timeout=600, env=ENV)
    return (p.stdout + p.stderr).strip().splitlines()


def main(argv):
    if len(argv) != 1 or not re.fullmatch(r"[0-9a-f]{7,40}", argv[0]):
        print("usage: r101_redgreen.py FIX_COMMIT")
        return 2
    fix = git("rev-parse", "--verify", argv[0] + "^{commit}").decode().strip()
    print("fix commit %s; before R101: %s (%s)" % (fix, OLD, git("rev-parse", OLD + "^{commit}").decode().strip()))

    with tempfile.TemporaryDirectory() as tmp:
        tree = clone(tmp, fix)
        rc, ran, failed = run_tests(tree, "test_checker_*.py")
        check(rc == 0 and ran > 0 and not failed, "F-M3-2 green: all %d checker tests pass on %s" % (ran, fix[:12]))
        # no verdict changed: the new baseline against the committed Milestone 3 proposal
        p = subprocess.run([sys.executable, "-I", os.path.join(tree, "checker", "check.py"), "baseline", RUN, "--rows",
                            ROWS] + GUARD, cwd=tree, capture_output=True, text=True, timeout=900, env=ENV)
        new = json.loads(p.stdout)
        old = json.loads(git("show", "%s:docs/evidence/T-03b/proposed-baseline.json" % OLD))
        check(p.returncode == 0 and new["rows"] == old["rows"] and new["rows_judged"] == old["rows_judged"],
              "no verdict changed: all %d cells and the %d rows judged are the Milestone 3 proposal's" % (
                  len(new["rows"]), len(new["rows_judged"])))
        gone = sorted(set(old["run"]["files"]) - set(new["run"]["files"]))
        added = sorted(set(new["run"]["files"]) - set(old["run"]["files"]))
        same = all(new["run"]["files"][n] == old["run"]["files"][n] for n in set(new["run"]["files"]) & set(old["run"]
                                                                                                       ["files"]))
        check((gone, added, same) == (["ktrace"], ["ktrace/C6.kev", "ktrace/C7.kev"], True),
              "the run's file list: %s (was null) became %s; every other file's hash is the same" % (gone, added))
        for name in added:
            with open(os.path.join(tree, RUN, name), "rb") as f:
                check(new["run"]["files"][name] == hashlib.sha256(f.read()).hexdigest(), "%s is hashed: %s" % (
                    name, new["run"]["files"][name][:12]))
        moved = sorted(k for k in set(old["guarded"]) | set(new["guarded"]) if old["guarded"].get(k) !=
                       new["guarded"].get(k))
        check(moved == ["checker/check.py", "host/baseline_gate.py"],
              "guarded files whose hash differs: %s (the two R101 changed)" % ", ".join(moved))
        diff = git("diff", "--stat", OLD, fix, "--", *VERDICT_CODE).decode().strip()
        check(diff == "", "no diff in the code that decides a verdict (%s)" % ", ".join(VERDICT_CODE))
        # F-M3-3 on this clone: its own test, then 4e4336c's version beside it
        with open(os.path.join(tree, "tests", "host", "test_qemu_run_before_r101.py"), "wb") as f:
            f.write(git("show", "%s:tests/host/test_qemu_run.py" % OLD))
        got = probe(tree, "test_qemu_run_before_r101", "ff")
        check(got[:1] == ["failures=1 errors=0"] and "0 != 1" in " ".join(got[1:]),
              "F-M3-3 red: %s's test with the first random byte 0xff fails (%s)" % (OLD, " | ".join(got)[:140]))
        for byte in ("ff", "00", "as-is"):
            got = probe(tree, "test_qemu_run", byte)
            check(got == ["failures=0 errors=0"], "F-M3-3 green: the fixed test, first byte %s: %s" % (byte, got))

    with tempfile.TemporaryDirectory() as tmp:
        tree = clone(tmp, fix, swap=SWAP)
        rc, ran, failed = run_tests(tree, "test_checker_*.py")
        print("F-M3-2 red run (%s from %s): exit %d, %d tests run, %d failing" % (" and ".join(SWAP), OLD, rc, ran,
                                                                                 len(failed)))
        check(sorted(failed) == sorted(NEW_TESTS), "F-M3-2 red: exactly the three R101 tests fail (%s)" % (
            ", ".join(sorted(failed)) or "none"))
        for t in NEW_TESTS:
            check(t in failed, "F-M3-2 red: %s: %s" % (t, message(failed[t]) if t in failed else "passes"))
        e2e = failed.get(NEW_TESTS[2], "")
        check("AssertionError: 0 != 1" in e2e,
              "F-M3-2 red, the bug itself: before R101 the gate passes (exit 0) with the committed run's ktrace/C6.kev "
              "changed")
    print("r101 red/green: %d CHECK PASS, %d CHECK FAIL" % (CHECKS.count(True), CHECKS.count(False)))
    return 0 if CHECKS and all(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
