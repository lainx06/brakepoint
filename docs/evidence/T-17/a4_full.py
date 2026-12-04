#!/usr/bin/env python3
"""T-17 plan step 2 (plan.md section 6.2, "Cases": "the full 2000 in an evidence script at the green step and the
close"): A4 with seeds 0 .. 1999 and all four 2D fixtures, d-max included (the suite's test_t17_sections.py runs
seeds 0 .. 499 and leaves d-max out: the model takes about 100 s on its 60000 ticks).

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/a4_full.py

Builds tests/host/sim_section2d_host.c with gcc -std=c11 -O2 -Wall -Wextra -Werror against the working tree's
target/include into build/t17/a4full (a fixed path, emptied first), then compares, through
tests/host/test_t17_sections.py's own compare() (imported read-only: its masking, its labels on odd seeds, its
model), each seeded case (tests/host/t17_cases.py's case(seed)) and each fixture (its fixture_case()). Prints the
driver's command and sha256, the inputs' sha256, each difference, the counts of the kinds the suite's test asserts
(contact, obstacle_contact, goal, accept_w, yaw_refused) and the time taken. Plan section 6.6: for each fixture, the
driver's live section of the committed .scn file itself (its entries from fixture_case: d-turn.accept's, else none)
is printed by its exit code, line count and sha256 (the fake clock makes it the same on every run). Last line: A4_FULL=PASS|FAIL cases=<n>
fixtures=<n> different=<n>; PASS when 2000 cases and 4 fixtures ran, none differs and each kind occurs at least 40
times (the suite's at least 10 in 500, scaled); exit 0 PASS, 1 FAIL, 2 bad input."""

import hashlib
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import sim_model as M  # noqa: E402
import t17_cases as C  # noqa: E402
import test_t17_sections as A4  # noqa: E402

OUT = os.path.join(REPO, "build", "t17", "a4full")
INPUTS = ("target/include/sim_core.h", "target/include/sim_scenario.h", "tests/host/sim_section2d_host.c",
          "tests/host/sim_model.py", "tests/host/t17_cases.py", "tests/host/test_t17_sections.py",
          "target/tests/fixtures2d/d-aisle.scn", "target/tests/fixtures2d/d-turn.scn",
          "target/tests/fixtures2d/d-turn.accept", "target/tests/fixtures2d/d-contact.scn",
          "target/tests/fixtures2d/d-max.scn")
FIXTURES = ("d-aisle", "d-turn", "d-contact", "d-max")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main(argv):
    if argv:
        print(__doc__, file=sys.stderr)
        return 2
    if any(k.startswith("GIT_") for k in os.environ):
        print("a4_full: refusing: a GIT_* variable is set (R43)")
        return 2
    if os.path.lexists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    exe = os.path.join(OUT, "sim_section2d_host")
    cmd = ["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", A4.INCLUDE, "-o", exe, A4.DRIVER]
    subprocess.run(cmd, check=True, capture_output=True, timeout=300)
    print("a4_full: built: %s" % " ".join(c.replace(REPO + os.sep, "") for c in cmd))
    print("a4_full: driver sha256 %s" % sha(exe))
    for p in INPUTS:
        print("a4_full: input %s sha256 %s" % (p, sha(os.path.join(REPO, p))))
    t0 = time.monotonic()
    kinds = {"contact": 0, "obstacle_contact": 0, "goal": 0, "accept_w": 0, "yaw_refused": 0}
    diff, ncases, nfix = [], 0, 0
    for seed in range(2000):
        sc, ents = C.case(seed)
        d = A4.compare(exe, OUT, "a4-%d" % seed, sc, ents, "s%d" % seed if seed % 2 else None)
        ncases += 1
        if d is not None:
            diff.append("seed %d: %s" % (seed, d))
        lines, r = M.section_lines(sc, ents, "-", "-")
        kinds["contact"] += r.contact is not None
        kinds["obstacle_contact"] += any(o != "person" for _, o in r.contacts)
        kinds["goal"] += r.goal_tick is not None
        kinds["accept_w"] += any(l.startswith("ACCEPT ") and not l.endswith(" 0") for l in lines)
        kinds["yaw_refused"] += any(e[1] == "accept" and abs(e[4]) > M.SIM_MOTOR_WMAX for e in ents)
    t1 = time.monotonic()
    for name in FIXTURES:
        f0 = time.monotonic()
        sc, ents = A4.fixture_case(name)
        d = A4.compare(exe, OUT, name, sc, ents)
        nfix += 1
        print("a4_full: fixture %s %s (%.1f s)" % (name, "SAME" if d is None else "DIFFERENT", time.monotonic() - f0))
        if d is not None:
            diff.append("fixture %s: %s" % (name, d))
        ent = C.write_case(OUT, name + "-hash", sc, ents)[1]
        p = subprocess.run([exe, "section", os.path.join(A4.FIX2D, name + ".scn"), ent], capture_output=True,
                           timeout=300, stdin=subprocess.DEVNULL)
        print("a4_full: fixture %s section: target/tests/fixtures2d/%s.scn, rc %d, %d lines, sha256 %s" % (
            name, name, p.returncode, p.stdout.count(b"\n"), hashlib.sha256(p.stdout).hexdigest()))
    for x in diff[:20]:
        print("DIFFERENT %s" % x)
    print("a4_full: kinds %s" % " ".join("%s=%d" % kv for kv in kinds.items()))
    print("a4_full: cases %d in %.1f s, fixtures %d in %.1f s" % (ncases, t1 - t0, nfix, time.monotonic() - t1))
    ok = ncases == 2000 and nfix == 4 and not diff and all(v >= 40 for v in kinds.values())
    print("A4_FULL=%s cases=%d fixtures=%d different=%d" % ("PASS" if ok else "FAIL", ncases, nfix, len(diff)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
