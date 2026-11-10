#!/usr/bin/env python3
"""A6 check (T-01): every step-4 result is recorded with the SHA-256 of the target binaries, the SDP, QEMU and qcc
versions, and the exact commands. Also ruling R21: no acceptance run may come from a tree with modified files.

Checks, per run folder (docs/evidence/T-01/runs/target-test-<UTC time>/; mutant runs target-test-mN-* are not
acceptance evidence and are skipped):
  1. deploy-manifest.txt has a sha256 line for stage/bin/sim_motor, motor_test and motor_client; mutant=none;
     git_modified_tracked_files=0 (R21) and git_untracked_target_files=0.
  2. dumps.txt says "dump <name>: yes" for those three and overall=OK (the guest's bytes are the manifest's).
  3. env.txt has non-empty qemu_version, sdp_version_owner, sdp_version_packages, sdp_version_tree (none NOT FOUND),
     host_os, accelerator equal to docs/evidence/T-01/accel, and a non-empty qcc_V block.
  4. commands.txt has the make command and the full qemu-system-x86_64 command line.
  5. serial.log has exactly one TEST line for each of T00..T14 inside a complete motor_test section, and its
     markers parse cleanly (T-01b scope 3, finding E-05: host/evidence.py's rules, including exactly one
     "=== CRASHLAB DONE" line).
  6. result.txt says status=COMPLETE.
Any missing item fails A6 for that run; never PASS on missing evidence.

Usage: a6_check.py RUNS_DIR [--only RUN_ID ...]
Exit 0 = A6 PASS (at least one run checked, every checked run passes); 1 = FAIL; 2 = bad arguments.
"""

import argparse
import os
import re
import sys

# python3 -I leaves this script's folder off sys.path; add it (never the cwd) for the shared parser.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import evidence  # noqa: E402

RUN_RE = re.compile(r"^target-test-\d{8}T\d{6}Z$")
BINARIES = ("sim_motor", "motor_test", "motor_client")
TEST_IDS = ["T%02d" % i for i in range(15)]


def read(path):
    try:
        with open(path, encoding="latin-1") as f:
            return f.read()
    except OSError:
        return None


def kv(text):
    out = {}
    for line in (text or "").splitlines():
        if "=" in line and not line.startswith(("#", " ")):
            k, v = line.split("=", 1)
            out.setdefault(k, v)
    return out


def check_run(run_dir, accel_lock):
    problems = []
    man_text = read(os.path.join(run_dir, "deploy-manifest.txt"))
    if not man_text:
        return ["deploy-manifest.txt missing or empty"]
    man = kv(man_text)
    for b in BINARIES:
        if not re.search(r"(?m)^[0-9a-f]{64}  stage/bin/%s$" % re.escape(b), man_text):
            problems.append("manifest has no sha256 for %s" % b)
    if man.get("mutant") != "none":
        problems.append("manifest mutant=%s (not acceptance evidence)" % man.get("mutant"))
    if man.get("git_modified_tracked_files") != "0":
        problems.append("built from a tree with modified tracked files (%s) (R21)" % man.get("git_modified_tracked_files"))
    if man.get("git_untracked_target_files") != "0":
        problems.append("built with untracked files in target/ (%s)" % man.get("git_untracked_target_files"))

    dumps = read(os.path.join(run_dir, "dumps.txt")) or ""
    for b in BINARIES:
        if not re.search(r"(?m)^dump %s: yes$" % re.escape(b), dumps):
            problems.append("dumps.txt does not confirm %s" % b)
    if not re.search(r"(?m)^overall=OK$", dumps):
        problems.append("dumps.txt overall is not OK")

    env_text = read(os.path.join(run_dir, "env.txt")) or ""
    env = kv(env_text)
    for k in ("qemu_version", "sdp_version_owner", "sdp_version_packages", "sdp_version_tree", "host_os"):
        if not env.get(k) or env.get(k, "").startswith("NOT FOUND"):
            problems.append("env.txt %s missing" % k)
    if env.get("accelerator") != accel_lock:
        problems.append("env.txt accelerator=%s, card lock says %s" % (env.get("accelerator"), accel_lock))
    m = re.search(r"(?ms)^qcc_V:\n((?:  .*\n)+)", env_text)
    if not m or not m.group(1).strip():
        problems.append("env.txt qcc_V block missing")

    cmds = read(os.path.join(run_dir, "commands.txt")) or ""
    if not re.search(r"(?m)^make: make target-test$", cmds):
        problems.append("commands.txt has no 'make: make target-test' line")
    if not re.search(r"(?m)^qemu: timeout .*qemu-system-x86_64 .*-nic none", cmds):
        problems.append("commands.txt has no full qemu command line")

    log = evidence.parse(read(os.path.join(run_dir, "serial.log")) or "")
    problems += ["serial.log: %s" % p for p in log.section_problems(evidence.MOTOR_TEST)]
    sec = log.sections.get(evidence.MOTOR_TEST)
    if sec is None or not sec["ended"]:
        problems.append("serial.log has no complete motor_test section")
    body = sec["lines"] if sec else []
    for t in TEST_IDS:
        n = sum(1 for line in body if re.match(r"^TEST %s (PASS|FAIL|INCONCLUSIVE) " % t, line))
        if n != 1:
            problems.append("serial.log has %d TEST lines for %s in the motor_test section" % (n, t))

    if kv(read(os.path.join(run_dir, "result.txt"))).get("status") != "COMPLETE":
        problems.append("result.txt status is not COMPLETE")
    return problems


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("runs_dir")
    ap.add_argument("--only", action="append", default=[])
    a = ap.parse_args(argv)
    if not os.path.isdir(a.runs_dir):
        print("a6_check: no such folder %s" % a.runs_dir)
        return 2
    lock_path = os.path.join(os.path.dirname(os.path.normpath(a.runs_dir)), "accel")
    accel_lock = (read(lock_path) or "").strip()
    runs = sorted(d for d in os.listdir(a.runs_dir) if RUN_RE.match(d) and (not a.only or d in a.only))
    if a.only and set(a.only) - set(runs):
        print("a6_check: not found or not an acceptance run: %s" % ", ".join(sorted(set(a.only) - set(runs))))
        return 1
    if not runs:
        print("A6 FAIL: no target-test run found in %s" % a.runs_dir)
        return 1
    failed = 0
    for r in runs:
        probs = check_run(os.path.join(a.runs_dir, r), accel_lock)
        if probs:
            failed += 1
            print("A6 FAIL run=%s" % r)
            for p in probs:
                print("  - %s" % p)
        else:
            print("A6 PASS run=%s" % r)
    print("A6 %s (%d run(s) checked, %d failed)" % ("FAIL" if failed else "PASS", len(runs), failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
