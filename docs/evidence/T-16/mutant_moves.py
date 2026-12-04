#!/usr/bin/env python3
"""T-16, R357 item 1: which committed mutants of sim_core.h does the 2D core move, and what catches h1 and h2 now.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/mutant_moves.py

The 16 committed patches that change sim_core.h (found as test_sim_core2d's P2 finds them: T-02's and T-03a's mutants
folders and T-02's host mutants) each run through docs/evidence/T-16/core_same.py --mutant PATCH: the patch applied at
fuzz 0 to 2ac2596's core and to the working tree's, and every 1D output (the 1293 sections' sim_replay runs, the 33
T-07-form sim_host replay-new runs and the 6000 seeded sim_host replay runs) compared byte for byte. After each, T-02's
footprint edge check (tests/host/test_sim_core.py's edge_problems, imported read-only, the check that
test_host_mutants_are_caught needs to find problems) runs on both cores' patched sim_host, its two parts counted apart:
"footprint" (sim_host's footprint command, sim_in_footprint and sim_true_range_mm) and "replay" (the end-to-end edge
cases through sim_host replay).
Pass condition (plan section 2, R357 item 1): the mutants whose catch moves, those the edge check's replay part
catches on the old core (replay problems > 0) and not on the new (0), are exactly h1 and h2, and on the new core each
of them still has footprint problems (so test_host_mutants_are_caught still catches it, through the footprint
command); every other mutant has SAME 1D outputs on the two cores and the same problem counts on both. For h1 and h2
the 1D comparison is printed as information: it shows a mutant only where the sections' and seeded cases' inputs reach
its changed line.
Run 1 (docs/evidence/T-16/step1/mutant-moves-run1.txt) used another condition, stated before it ran: "the mutants
whose 1D outputs differ between the two cores are exactly h1 and h2". It printed MUTANT_MOVES=FAIL moved=h2, because
h1 (the rear edge) changes no output of any section or seeded case on either core: only T-02's own edge case reaches
it (old replay=1, new replay=0 in that run). That condition measured whether the inputs reach a line, not whether a
catch moved; this one measures the catch, as plan section 2 states it ("its replay part no longer reaches them").
Each core_same record goes to build/t16/moves/<name>.txt.
Last line: MUTANT_MOVES=PASS|FAIL mutants=<n> moved=<names> same=<n>; exit 0 PASS, 1 FAIL, 2 could not run."""

import os
import re
import shutil
import subprocess
import sys
import types

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import test_sim_core as tsc  # noqa: E402

OUT = os.path.join(REPO, "build", "t16", "moves")
SAME_DIR = os.path.join(REPO, "build", "t16", "same")
FOLDERS = (("T-02", "mutants"), ("T-03a", "mutants"), ("T-02", "mutants", "host"))
EXPECT_MOVED = ["h1", "h2"]


def patches():
    found = []
    for folder in FOLDERS:
        d = os.path.join(REPO, "docs", "evidence", *folder)
        for name in sorted(os.listdir(d)):
            if name.endswith(".patch"):
                with open(os.path.join(d, name), encoding="utf-8") as f:
                    if re.search(r"(?m)^\+\+\+ b/target/include/sim_core\.h$", f.read()):
                        found.append(os.path.join(d, name))
    return found


def edge_counts(exe):
    probs = tsc.edge_problems(exe)
    fp = sum(1 for p in probs if p.startswith("footprint "))
    return fp, len(probs) - fp


def main():
    found = patches()
    if len(found) != 16:
        print("mutant_moves: %d committed patches change sim_core.h, not 16" % len(found))
        return 2
    if os.path.lexists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "scratch"))
    tsc.TMP = types.SimpleNamespace(name=os.path.join(OUT, "scratch"))
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
    moved, fails, rows = [], [], []
    for path in found:
        name = os.path.basename(path)[:-len(".patch")]
        cmd = ["/usr/bin/python3", "-I", "-B", os.path.join(REPO, "docs", "evidence", "T-16", "core_same.py"),
               "--mutant", path]
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=3000, env=env, stdin=subprocess.DEVNULL)
        with open(os.path.join(OUT, name + ".txt"), "w", encoding="utf-8") as f:
            f.write(p.stdout + p.stderr)
        last = (p.stdout.strip().split("\n") or [""])[-1]
        m = re.match(r"^MUTANT=(\S+) (SAME|DIFFERENT) (.*)$", last)
        if p.returncode != 0 or not m or m.group(1) != name:
            print("mutant_moves: %s: core_same rc=%d, last line %r" % (name, p.returncode, last[:200]))
            return 2
        old = edge_counts(os.path.join(SAME_DIR, "sim_host_old"))
        new = edge_counts(os.path.join(SAME_DIR, "sim_host_new"))
        verdict = m.group(2)
        firsts = [l[len("DIFFERENT "):] for l in p.stdout.split("\n") if l.startswith("DIFFERENT ")][:1]
        rows.append("%-4s %-9s %s; edge problems old footprint=%d replay=%d, new footprint=%d replay=%d%s" % (
            name, verdict, m.group(3), old[0], old[1], new[0], new[1],
            ("; first: " + firsts[0][:160]) if firsts else ""))
        if old[1] > 0 and new[1] == 0:
            moved.append(name)
        if name in EXPECT_MOVED:
            if new[0] == 0:
                fails.append("%s: new core footprint=%d (want > 0): no test catches it" % (name, new[0]))
        elif old != new or verdict != "SAME":
            fails.append("%s: %s, edge problem counts old %r new %r (want SAME and equal)" % (name, verdict, old, new))
    for r in rows:
        print("MUTANT %s" % r)
    if moved != EXPECT_MOVED:
        fails.append("moved %r, expected %r" % (moved, EXPECT_MOVED))
    for f in fails:
        print("FAIL %s" % f)
    print("MUTANT_MOVES=%s mutants=%d moved=%s same=%d" % ("FAIL" if fails else "PASS", len(found),
                                                           ",".join(moved) or "none", len(found) - len(moved)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
