#!/usr/bin/env python3
"""T-02 R39, B-T02-03: show that two builds of simd's core behave the same (sandbox, host only).

Builds tests/host/sim_replay.c and tests/host/sim_host.c (the working tree's drivers, the same for both sides) against
two include folders, OLD and NEW, each optionally with a mutant patch applied to a copy, and compares their output
byte for byte over three corpora:
  A. every simd section of every committed T-02 sim run (docs/evidence/T-02/runs/sim-*): its scenario fixture (git
     show <run commit>), its own WRITER/ACCEPT lines and its recorded wall_ns; and again with a perfect 10 ms clock;
  B. every fixture schedule (sN.scn with sN.accept, and the other scenarios with an empty log), perfect clock;
  C. seeded random motor scripts (sim_host script: open, close, commands, raw writes, ticks, late ticks, status,
     events, lidar, trace), live and replay mode, on scenarios with random latency and limits.
Used for the wall-free refactor (old core against new, no patches) and for each regenerated mutant (old core with the
old patch against new core with the new patch): "the same meaning" on every host-reachable path in these corpora.
Not compared here: the events' t_ns (sim_host does not print it; T14 checks event times on the target).

Usage: core_equivalence.py OLD NEW [--old-patch P] [--new-patch Q] [--scripts N] [--seed S]
OLD and NEW are include folders, or git:<commit> for that commit's target/include (git show); a patch is a file,
or git:<commit>:<path> for that commit's copy.
Exit 0 only if every case gave identical output and exit code on both sides.
"""

import argparse
import os
import random
import re
import subprocess
import sys
import tempfile

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
RUNS = os.path.join(REPO, "docs", "evidence", "T-02", "runs")
FIXTURES = os.path.join(REPO, "target", "tests", "fixtures")
DRIVERS = {"sim_replay": os.path.join(REPO, "tests", "host", "sim_replay.c"),
           "sim_host": os.path.join(REPO, "tests", "host", "sim_host.c")}


def build(include, patch, work):
    """Copy include (a folder, or git:<commit>) to work/target/include, apply patch (if any), build both drivers;
    return their paths."""
    inc = os.path.join(work, "target", "include")
    os.makedirs(os.path.dirname(inc))
    if include.startswith("git:"):
        os.makedirs(inc)
        names = subprocess.run(["git", "-C", REPO, "ls-tree", "--name-only", include[4:], "target/include/"],
                               check=True, capture_output=True, text=True).stdout.split()
        for n in names:
            with open(os.path.join(inc, os.path.basename(n)), "wb") as f:
                f.write(git_show(include[4:], n))
    else:
        subprocess.run(["cp", "-a", include, inc], check=True)
    if patch:
        if patch.startswith("git:"):
            commit, path = patch[4:].split(":", 1)
            data = git_show(commit, path)
        else:
            with open(patch, "rb") as f:
                data = f.read()
        p = subprocess.run(["patch", "-p1", "--batch", "--forward", "--fuzz=0", "-d", work], input=data,
                           capture_output=True)
        if p.returncode != 0:
            sys.exit("patch %s does not apply to %s: %s" % (patch, include, (p.stdout + p.stderr).decode()))
    out = {}
    for name, src in DRIVERS.items():
        exe = os.path.join(work, name)
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", inc, "-o", exe, src],
                       check=True, capture_output=True)
        out[name] = exe
    return out


def sections(serial):
    with open(serial, encoding="latin-1") as f:
        text = f.read().replace("\r", "")
    for m in re.finditer(r"(?ms)^=== CRASHLAB BEGIN (simd\.\S+)\n(.*?)^=== CRASHLAB END \1 rc=-?\d+$", text):
        yield m.group(1), m.group(2).splitlines()


def git_show(commit, path):
    return subprocess.run(["git", "-C", REPO, "show", "%s:%s" % (commit, path)], check=True,
                          capture_output=True).stdout


def corpus_a(tmp):
    cases = []
    for run in sorted(d for d in os.listdir(RUNS) if d.startswith("sim-")):
        man = open(os.path.join(RUNS, run, "deploy-manifest.txt"), encoding="utf-8").read()
        commit = re.search(r"(?m)^git_commit=(\w+)$", man).group(1)
        for name, lines in sections(os.path.join(RUNS, run, "serial.log")):
            scen = re.search(r"(?m)^SCENARIO .* file=(\S+) ", "\n".join(lines)).group(1)
            base = os.path.join(tmp, "%s.%s" % (run, name))
            with open(base + ".scn", "wb") as f:
                f.write(git_show(commit, "target/tests/fixtures/" + scen))
            with open(base + ".log", "w", encoding="utf-8") as f:
                f.write("".join(l + "\n" for l in lines if l.startswith(("WRITER ", "ACCEPT "))))
            with open(base + ".walls", "w", encoding="utf-8") as f:
                f.write("".join(l.split()[-1] + "\n" for l in lines if l.startswith("TRACE ")))
            for walls in (base + ".walls", "-"):
                cases.append(("A %s %s %s" % (run, name, "walls" if walls != "-" else "perfect"),
                              "sim_replay", [base + ".scn", base + ".log", walls, "X"]))
    return cases


def corpus_b(tmp):
    cases = []
    empty = os.path.join(tmp, "empty.log")
    open(empty, "w").close()
    for f in sorted(os.listdir(FIXTURES)):
        if f.endswith(".scn"):
            log = os.path.join(FIXTURES, f[:-4] + ".accept")
            cases.append(("B %s" % f, "sim_replay",
                          [os.path.join(FIXTURES, f), log if os.path.exists(log) else empty, "-", "X"]))
    return cases


def random_script(rng):
    ops, seq = [], 0
    for _ in range(rng.randrange(20, 80)):
        r = rng.random()
        if r < 0.10:
            ops.append("open")
        elif r < 0.15:
            ops.append("close")
        elif r < 0.45:
            seq = seq + 1 if rng.random() < 0.8 else max(0, seq - rng.randrange(0, 3))
            ops.append("cmd %d %d" % (seq, rng.choice((0, 100, 500, 800, 1000, 2000, 2001, -300, -2000, -2001))))
        elif r < 0.50:
            ops.append("raw %d" % rng.choice((0, 11, 12, 13, 32)))
        elif r < 0.53:
            ops.append("magic %d 100" % (seq + 1))
        elif r < 0.56:
            ops.append("version %d 100" % (seq + 1))
        elif r < 0.75:
            ops.append("tick %d" % rng.choice((1, 1, 2, 5, 9, 10, 11, 20)))
        elif r < 0.82:
            ops.append("gap %d" % rng.choice((5, 10, 15, 25, 31, 40, 250)))
        elif r < 0.90:
            ops.append("status")
        elif r < 0.95:
            ops.append("events")
        else:
            ops.append("lidar")
    ops.append("trace")
    return ops


def corpus_c(tmp, n, seed):
    rng = random.Random(seed)
    cases = []
    for i in range(n):
        sc = ("name=eq%d\nticks_total=%d\nrobot_start_mm=%d\nperson_x_mm=%d\nperson_appear_tick=%s\n"
              "lidar_latency_ticks=%d\naccel_mm_s2=%d\nbrake_mm_s2=%d\n") % (
            i, rng.randrange(200, 3000), rng.randrange(0, 2000), rng.randrange(0, 3000),
            rng.choice(("none", "0", "5", "50")), rng.randrange(0, 51), rng.randrange(1, 300) * 10,
            rng.randrange(1, 400) * 10)
        sp, op = os.path.join(tmp, "c%d.scn" % i), os.path.join(tmp, "c%d.ops" % i)
        with open(sp, "w", encoding="utf-8") as f:
            f.write(sc)
        with open(op, "w", encoding="utf-8") as f:
            f.write("".join(o + "\n" for o in random_script(rng)))
        cases.append(("C script %d" % i, "sim_host", ["script", sp, op] + (["replay"] if i % 5 == 4 else [])))
    return cases


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--old-patch")
    ap.add_argument("--new-patch")
    ap.add_argument("--scripts", type=int, default=400)
    ap.add_argument("--seed", type=int, default=39)
    a = ap.parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        old = build(a.old, a.old_patch, os.path.join(tmp, "old"))
        new = build(a.new, a.new_patch, os.path.join(tmp, "new"))
        cases = corpus_a(tmp) + corpus_b(tmp) + corpus_c(tmp, a.scripts, a.seed)
        counts = {"A": 0, "B": 0, "C": 0}
        bad = []
        for label, driver, args in cases:
            ro = subprocess.run([old[driver]] + args, capture_output=True, timeout=120)
            rn = subprocess.run([new[driver]] + args, capture_output=True, timeout=120)
            counts[label[0]] += 1
            if (ro.returncode, ro.stdout) != (rn.returncode, rn.stdout):
                bad.append(label)
        def name(inc, patch):
            s = inc if inc.startswith("git:") else os.path.relpath(inc, REPO)
            return s + (" + " + (patch if patch.startswith("git:") else os.path.relpath(patch, REPO)) if patch else "")
        print("old=%s new=%s" % (name(a.old, a.old_patch), name(a.new, a.new_patch)))
        print("cases: A=%d (sections of the committed sim runs, recorded walls and perfect clock) B=%d (fixtures) "
              "C=%d (random scripts, seed %d)" % (counts["A"], counts["B"], counts["C"], a.seed))
        for b in bad[:20]:
            print("DIFFER  %s" % b)
        print("core equivalence: %s (%d of %d cases differ)" % ("IDENTICAL" if not bad else "DIFFER", len(bad),
                                                                len(cases)))
        return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
