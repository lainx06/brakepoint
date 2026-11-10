#!/usr/bin/env python3
"""A6 check (T-01, hardened in T-01b): every step-4 result is recorded with the SHA-256 of the target binaries, the
SDP, QEMU and qcc versions and the exact commands, and the run's evidence files agree with each other.

Checks, per run folder (RUNS_DIR/target-test-<UTC time>/ = acceptance runs; target-test-mN-<UTC time>/ = mutant runs,
which are A2 evidence and checked the same way except for rule 7):
  1. host/evidence.py run_problems (T-01b scope 2, finding E-03): the manifest hashes, the suite/profile/mutant labels
     across env.txt, the manifest, commands.txt and the folder name, the accelerator lock, result.txt and dumps.txt,
     each binary's dump line against the manifest, and the clean-tree stamp (R21, T-01b scope 1).
  2. deploy-manifest.txt has a sha256 line for stage/bin/sim_motor, motor_test and motor_client.
  3. dumps.txt says "dump <name>: yes" for those three.
  4. env.txt has non-empty qemu_version, sdp_version_owner, sdp_version_packages, sdp_version_tree (none NOT FOUND),
     host_os, and a non-empty qcc_V block.
  5. commands.txt has the full qemu-system-x86_64 command line with -nic none.
  6. serial.log parses cleanly (T-01b scope 3, finding E-05; host/evidence.py), has a complete motor_test section
     with exactly one TEST line for each of T00..T14 and one "TESTS total=.. pass=.. fail=.. inconclusive=.." line that
     agrees with them, and "END motor_test rc=N" equal to "DONE rc=N".
  7. An acceptance run also needs TESTS total=15 pass=15 fail=0 inconclusive=0 and DONE rc=0 (T-01b scope 2).
Any missing item fails A6 for that run; never PASS on missing evidence.

Usage: a6_check.py RUNS_DIR [--only RUN_ID ...] [--locks DIR]   (DIR holds the accel lock; default docs/evidence/T-01)
Exit 0 = A6 PASS (at least one acceptance run checked, every checked run passes); 1 = FAIL; 2 = bad arguments.
"""

import argparse
import os
import re
import sys

# python3 -I leaves this script's folder off sys.path; add it (never the cwd) for the shared checks.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402

RUN_RE = re.compile(r"^target-test(?:-(m[0-9]+))?-\d{8}T\d{6}Z$")
BINARIES = ("sim_motor", "motor_test", "motor_client")
TEST_IDS = ["T%02d" % i for i in range(15)]
TEST_RE = re.compile(r"^TEST (T\d\d) (PASS|FAIL|INCONCLUSIVE) ")
TESTS_RE = re.compile(r"^TESTS total=(\d+) pass=(\d+) fail=(\d+) inconclusive=(\d+)\s*$")
read = evidence.read_text


def check_run(run_dir, locks_dir, acceptance):
    problems = evidence.run_problems(run_dir, locks_dir)
    man_text = read(os.path.join(run_dir, "deploy-manifest.txt")) or ""
    for b in BINARIES:
        if not re.search(r"(?m)^[0-9a-f]{64}  stage/bin/%s$" % re.escape(b), man_text):
            problems.append("manifest has no sha256 for %s" % b)

    dumps = read(os.path.join(run_dir, "dumps.txt")) or ""
    for b in BINARIES:
        if not re.search(r"(?m)^dump %s: yes$" % re.escape(b), dumps):
            problems.append("dumps.txt does not confirm %s" % b)

    env_text = read(os.path.join(run_dir, "env.txt")) or ""
    env = evidence.kv(env_text)
    for k in ("qemu_version", "sdp_version_owner", "sdp_version_packages", "sdp_version_tree", "host_os"):
        if not env.get(k) or env.get(k, "").startswith("NOT FOUND"):
            problems.append("env.txt %s missing" % k)
    m = re.search(r"(?ms)^qcc_V:\n((?:  .*\n)+)", env_text)
    if not m or not m.group(1).strip():
        problems.append("env.txt qcc_V block missing")

    cmds = read(os.path.join(run_dir, "commands.txt")) or ""
    if not re.search(r"(?m)^make: make target-test", cmds):
        problems.append("commands.txt has no 'make: make target-test' line")
    if not re.search(r"(?m)^qemu: timeout .*qemu-system-x86_64 .*-nic none", cmds):
        problems.append("commands.txt has no full qemu command line")

    log = evidence.parse(read(os.path.join(run_dir, "serial.log")) or "")
    problems += ["serial.log: %s" % p for p in log.section_problems(evidence.MOTOR_TEST)]
    sec = log.sections.get(evidence.MOTOR_TEST)
    if sec is None or not sec["ended"]:
        problems.append("serial.log has no complete motor_test section")
    body = sec["lines"] if sec else []
    verdicts = {}
    for line in body:
        t = TEST_RE.match(line)
        if t:
            verdicts.setdefault(t.group(1), []).append(t.group(2))
    for t in TEST_IDS:
        n = len(verdicts.get(t, []))
        if n != 1:
            problems.append("serial.log has %d TEST lines for %s in the motor_test section" % (n, t))
    summaries = [TESTS_RE.match(line) for line in body if line.startswith("TESTS ")]
    if len(summaries) != 1 or summaries[0] is None:
        problems.append("serial.log has %d TESTS summary lines in the motor_test section (exactly 1 needed)"
                        % len(summaries))
    else:
        total, npass, nfail, ninc = (int(x) for x in summaries[0].groups())
        counted = [v for vs in verdicts.values() for v in vs]
        seen = (len(counted), counted.count("PASS"), counted.count("FAIL"), counted.count("INCONCLUSIVE"))
        if (total, npass, nfail, ninc) != seen:
            problems.append("TESTS total=%d pass=%d fail=%d inconclusive=%d disagrees with the TEST lines "
                            "(%d/%d/%d/%d)" % ((total, npass, nfail, ninc) + seen))
        if acceptance and (total, npass, nfail, ninc) != (len(TEST_IDS), len(TEST_IDS), 0, 0):
            problems.append("acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=%d "
                            "pass=%d fail=%d inconclusive=%d" % (total, npass, nfail, ninc))
    end_rc = sec["rc"] if sec else None
    if len(log.done) == 1:
        if log.done[0] != end_rc:
            problems.append("DONE rc=%d but END motor_test rc=%s" % (log.done[0], end_rc))
        if acceptance and log.done[0] != 0:
            problems.append("acceptance run needs DONE rc=0, has DONE rc=%d" % log.done[0])
    return problems


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs_dir")
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--locks", default=evidence.DEFAULT_LOCKS)
    a = ap.parse_args(argv)
    if not os.path.isdir(a.runs_dir):
        print("a6_check: no such folder %s" % a.runs_dir)
        return 2
    runs = sorted(d for d in os.listdir(a.runs_dir) if RUN_RE.match(d) and (not a.only or d in a.only))
    if a.only and set(a.only) - set(runs):
        print("a6_check: not found or not a target-test run: %s" % ", ".join(sorted(set(a.only) - set(runs))))
        return 1
    acceptance = [r for r in runs if RUN_RE.match(r).group(1) is None]
    if not acceptance:
        print("A6 FAIL: no target-test run found in %s (mutant runs alone are not acceptance evidence)" % a.runs_dir)
        return 1
    failed = 0
    for r in runs:
        mutant = RUN_RE.match(r).group(1)
        label = "mutant %s, record only" % mutant if mutant else "acceptance"
        probs = check_run(os.path.join(a.runs_dir, r), a.locks, mutant is None)
        if probs:
            failed += 1
            print("A6 FAIL run=%s (%s)" % (r, label))
            for p in probs:
                print("  - %s" % p)
        else:
            print("A6 PASS run=%s (%s)" % (r, label))
    print("A6 %s (%d run(s) checked, %d failed)" % ("FAIL" if failed else "PASS", len(runs), failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
