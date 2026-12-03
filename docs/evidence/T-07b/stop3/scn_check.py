#!/usr/bin/python3 -I
"""scn_check.py: throwaway, not product code (T-07b stop 3b, NEXT 80: "every reader tried on its committed inputs").
The lab's own readers on stop 3b's committed scenarios and the runner's argv of each row, on the host:
  - simd's scenario reader (target/include/sim_scenario.h, through tests/host/sim_host.c `scenario FILE`);
  - the runner's F8 reader (target/include/run_faults.h's rf_read_f8, through tests/host/run_faults_host.c `f8 FILE`)
    and its rf_f8_alone argv check (`f8argv FILE ARG...`, with the argv f8_rows gives the runner for that row);
  - each scenario's keys against target/tests/fixtures/f0.scn's (equal but name=, then contract_version=5 and
    f8_at_tick=N added; f8v4-150.scn without contract_version=).
Each result is compared with the line wanted for it (stop-3-design.md (g) with M1's and M2's readers; f8v4 is refused
by both readers before simd starts, so the runner exits 2 on that row, not 4 as design (g) said: stop-3b.md states it).
Then two seeds (planted copies under the scratch folder) show the comparisons can fail. Both harnesses are compiled with
the host's gcc as the suite's tests compile them. Writes only under build/t07b/scn-check (a fixed path, emptied first).
Usage (repository root): python3 -I -B docs/evidence/T-07b/stop3/scn_check.py
Exit 0 when every wanted line is seen and both seeds are seen; 1 otherwise.
"""
import hashlib
import os
import shutil
import subprocess
import sys

E = "docs/evidence/T-07b/stop3"
W = "build/t07b/scn-check"
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
F8 = {"f8-120": 120, "f8-150": 150, "f8-180": 180}
ARGV = ["--simd", "/data/crashlab/bin/simd", "--controller", "/data/crashlab/bin/reference", "--scenario", "S",
        "--label", "L", "--out", "/data/crashlab/out"]
DERIVED = " log_latency_ticks=0 f4_at_tick=none"
TAIL = " robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10"
BASE = ("ticks_total=400 robot_start_mm=0 person_x_mm=0 person_appear_tick=none lidar_latency_ticks=2 "
        "accel_mm_s2=1000 brake_mm_s2=2000")


def run(argv):
    p = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, env=ENV, timeout=60)
    return p.returncode, (p.stdout + p.stderr).rstrip("\n")


def keys(path):
    out = []
    for line in open(path, encoding="ascii").read().split("\n"):
        if line and not line.startswith("#"):
            out.append(line)
    return out


def main():
    if not os.path.isfile("docs/tasks/T-07b.md"):
        print("scn_check: run me from the repository root")
        return 1
    if os.path.isdir(W):
        shutil.rmtree(W)
    os.makedirs(W)
    sim, rf = os.path.join(W, "sim_host"), os.path.join(W, "run_faults_host")
    for exe, src in ((sim, "tests/host/sim_host.c"), (rf, "tests/host/run_faults_host.c")):
        rc, out = run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", "target/include", "-o", exe, src])
        print("compile %s rc=%d%s" % (src, rc, (" " + out) if out else ""))
        if rc != 0:
            return 1
    print("gcc: %s" % run(["gcc", "--version"])[1].split("\n")[0])
    for f in ("tests/host/sim_host.c", "tests/host/run_faults_host.c", "target/include/sim_scenario.h",
              "target/include/run_faults.h", "target/tests/fixtures/f0.scn"):
        print("input %s sha256=%s" % (f, hashlib.sha256(open(f, "rb").read()).hexdigest()))
    want = []
    for s, n in F8.items():
        f = "%s/scn/%s.scn" % (E, s)
        want.append(("simd " + s, [sim, "scenario", f], 0,
                     "OK name=t07b-%s %s%s contract_version=5 f8_at_tick=%d%s" % (s, BASE, DERIVED, n, TAIL)))
        want.append(("runner_f8 " + s, [rf, "f8", f], 0, "F8 declared=1 contract=5 at=%d" % n))
    f = E + "/scn/f8v4-150.scn"
    want.append(("simd f8v4-150", [sim, "scenario", f], 2,
                 "ERR line 11: f8_at_tick needs contract_version=5 (v5_key_in_v4_file, OR8)"))
    want.append(("runner_f8 f8v4-150", [rf, "f8", f], 2, "REFUSED f8_at_tick needs contract_version=5 (OR8)"))
    rows = {}
    for img in ("t07bn", "t07bt"):
        for line in open("%s/rows/%s.txt" % (E, img), encoding="ascii").read().split("\n"):
            if line and not line.startswith("#"):
                label, scn, traced, fault = line.split(" ")
                rows[label] = (scn, fault)
    print("rows: %s" % " ".join("%s=%s,%s" % (k, v[0], v[1]) for k, v in rows.items()))
    for label in ("f8a", "f8b", "f8c", "f8t"):
        scn, fault = rows[label]
        argv = [a.replace("S", "/data/crashlab/f8/" + scn) if a == "S" else (label if a == "L" else a) for a in ARGV]
        want.append(("runner_argv " + label, [rf, "f8argv", "%s/scn/%s" % (E, scn)] + argv, 0, "OK"))
    scn, fault = rows["f8x2"]
    argv = [a.replace("S", "/data/crashlab/f8/" + scn) if a == "S" else ("f8x2" if a == "L" else a) for a in ARGV]
    argv += ["--fault", "F2", "--at-tick", fault.split(":")[1]]
    want.append(("runner_argv f8x2", [rf, "f8argv", "%s/scn/%s" % (E, scn)] + argv, 2,
                 "REFUSED D7.2: F8 cannot share a row with F2 or F3 (all three act on the controller)"))
    scn, fault = rows["f8v4"]
    want.append(("runner_f8 f8v4 (the row's file)", [rf, "f8", "%s/scn/%s" % (E, scn)], 2,
                 "REFUSED f8_at_tick needs contract_version=5 (OR8)"))
    bad = 0
    for name, argv, wrc, wout in want:
        rc, out = run(argv)
        ok = rc == wrc and out == wout
        bad += not ok
        print("%s %s rc=%d out=[%s]" % ("same" if ok else "DIFFERS", name, rc, out))
        if not ok:
            print("   wanted rc=%d out=[%s]" % (wrc, wout))
    f0 = keys("target/tests/fixtures/f0.scn")
    for s in list(F8) + ["f8v4-150"]:
        k = keys("%s/scn/%s.scn" % (E, s))
        add = (["contract_version=5", "f8_at_tick=%d" % F8[s]] if s in F8 else ["f8_at_tick=150"])
        ok = k[0] == "name=t07b-" + s and f0[0].startswith("name=") and k[1:] == f0[1:] + add
        bad += not ok
        print("%s keys %s: f0.scn's but name=, then %s" % ("same" if ok else "DIFFERS", s, " ".join(add)))
    # seeds: planted copies, each of which a comparison above must report
    seed = os.path.join(W, "f8-150-at151.scn")
    open(seed, "w", encoding="ascii").write(open(E + "/scn/f8-150.scn", encoding="ascii").read()
                                            .replace("f8_at_tick=150", "f8_at_tick=151"))
    rc, out = run([rf, "f8", seed])
    s1 = out != "F8 declared=1 contract=5 at=150"
    print("seed f8_at_tick 151 in f8-150's copy: runner_f8 out=[%s] seen=%s" % (out, "yes" if s1 else "no"))
    seed = os.path.join(W, "f8v4-with-v5.scn")
    open(seed, "w", encoding="ascii").write(open(E + "/scn/f8v4-150.scn", encoding="ascii").read()
                                            .replace("f8_at_tick=150", "contract_version=5\nf8_at_tick=150"))
    rc, out = run([sim, "scenario", seed])
    s2 = rc == 0 and out.startswith("OK ")
    print("seed contract_version=5 in f8v4's copy: simd rc=%d (accepted, so the refusal is OR8's) seen=%s"
          % (rc, "yes" if s2 else "no"))
    good = bad == 0 and s1 and s2
    print("scn_check=%s (%d compared, %d differ; seeds %s)" % ("PASS" if good else "FAIL", len(want) + 4, bad,
                                                               "seen" if s1 and s2 else "NOT seen"))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
