#!/usr/bin/env python3
"""T-17 plan (NEXT 91 item 3; Q-P1 and Q-P4): the arithmetic the plan quotes, made by script, not by hand.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/plan_arith.py

Throwaway evidence code, stdlib only. It reads the repository, compiles one C probe of today's core with the host's gcc
(the suite's flags) into build/t17/arith/ (the only place it writes), and prints:
  1. the longest key text of today's SCENARIO line (1D and the v5 groups) and of the plan's 2D form (section 1 of
     plan.md), each built from every field's widest value (an upper bound: not every combination is a valid file),
     and the whole line for a file name of a given length;
  2. the longest input lines and the largest 2D scenario file (bytes), against the 120-character line limit and the
     4096-byte file limit (sim_scenario.h);
  3. the longest 2D TRACE, CONTACT and ACCEPT lines of the plan's forms, and a typical 2D TRACE line from one model run;
  4. the record sizes (sizeof, from the probe) and the memory per tick and per 60000-tick run, 1D and 2D;
  5. serial bytes per tick of a 2D run (TRACE + CYCLE), at the longest and at the typical TRACE line.
Exit 0 when it ran."""

import os
import random
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import sim_model as M  # noqa: E402

OUT = os.path.join(REPO, "build", "t17", "arith")
TICKS = 60000
NAME_MAX = 255           # a reference file-name length (POSIX systems commonly allow 255 bytes); simd prints the
                         # basename it was given, and nothing bounds it in simd (sim_core.h sim_print_head)

PROBE = r"""
#include <stdio.h>
#include "sim_core.h"
int main(void)
{
    printf("sim_tick_rec %zu\nsim_tick2d_rec %zu\nsim_cycle_rec %zu\nsim_trev %zu\nsim_stall %zu\n"
           "sim_scenario %zu\nsim %zu\n", sizeof(struct sim_tick_rec), sizeof(struct sim_tick2d_rec),
           sizeof(struct sim_cycle_rec), sizeof(struct sim_trev), sizeof(struct sim_stall),
           sizeof(struct sim_scenario), sizeof(struct sim));
    printf("SIM_TREV_CAP %u\nSIM_STALL_CAP %u\nSIM_REPLAY_MAX_ENTRIES %u\nSIM_SCENARIO_LINE_MAX %u\n"
           "SIM_REPLAY_LINE_MAX %u\nSIM_SCENARIO_MAX_BYTES %u\nSIM_LINE_MAX %u\n", SIM_TREV_CAP, SIM_STALL_CAP,
           SIM_REPLAY_MAX_ENTRIES, SIM_SCENARIO_LINE_MAX, SIM_REPLAY_LINE_MAX, SIM_SCENARIO_MAX_BYTES, SIM_LINE_MAX);
    return 0;
}
"""

CONSTANTS_1D = "robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10"
CONSTANTS_2D = " robot_width_mm=500 wmax_mrad_s=2000"     # the plan's proposal (section 1)


def keys_1d_v5():
    """Today's key text (sim_scenario_format), each field at its widest value, all three v5 groups declared."""
    base = ("name=%s ticks_total=60000 robot_start_mm=100000 person_x_mm=100000 person_appear_tick=60000 "
            "lidar_latency_ticks=50 accel_mm_s2=20000 brake_mm_s2=20000 log_latency_ticks=100 f4_at_tick=59999"
            % ("n" * 32))
    v5 = (" contract_version=5 f6_at_tick=59999 f6_variant=b f6_ticks=60000 f7_at_tick=59999 f7_ticks=60000"
          " f7_priority=63 f7_threads=2 f8_at_tick=59999")
    return base, v5


def obstacle_token(digits):
    """One obstacle's text: 6 vertices, every number of the given widths (a list of 12)."""
    return "obstacle=" + ",".join(str(10 ** (d - 1) if d < 6 else 100000) for d in digits)


def part_2d(n_obst, digits):
    s = (" plant=2d robot_start_y_mm=100000 robot_heading_mdeg=359999 person_y_mm=100000 person_radius_mm=1000"
         " yaw_accel_mrad_s2=20000")
    s += "".join(" " + obstacle_token(digits) for _ in range(n_obst))
    s += " goal=99999,99999,100000,100000"      # x1 < x2 <= 100000: x1 has at most 5 digits, x2 at most 6
    return s


def section(title):
    print()
    print("== %s" % title)


def main():
    os.makedirs(OUT, exist_ok=True)
    probe_c = os.path.join(OUT, "probe.c")
    with open(probe_c, "w", encoding="ascii") as f:
        f.write(PROBE)
    exe = os.path.join(OUT, "probe")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I",
                    os.path.join(REPO, "target", "include"), "-o", exe, probe_c], check=True, timeout=120)
    size = {}
    for line in subprocess.run([exe], check=True, capture_output=True, text=True, timeout=30).stdout.splitlines():
        k, v = line.split(" ")
        size[k] = int(v)

    section("1. SCENARIO key text (upper bounds: every field at its widest value)")
    base, v5 = keys_1d_v5()
    today = base + v5 + " " + CONSTANTS_1D
    print("today's key text, 1D keys + all v5 groups + constants: %d characters (buffer SIM_SCENARIO_LINE_MAX=%d, "
          "v5 part %d of its 200-byte buffer)" % (len(today), size["SIM_SCENARIO_LINE_MAX"], len(v5)))
    upper = part_2d(16, [6] * 12)
    reach = part_2d(16, [6, 6, 6, 6] + [5] * 8)
    print("2D part, 16 obstacles of 12 six-digit numbers (the doc's upper bound): %d characters" % len(upper))
    print("2D part, 16 obstacles of 4 six-digit + 8 five-digit numbers (strict convexity allows at most two vertices "
          "on x=100000 and two on y=100000, so at most four numbers equal 100000): %d characters" % len(reach))
    keys2d = base + v5 + upper + " " + CONSTANTS_1D + CONSTANTS_2D
    print("2D key text, upper bound (1D keys + v5 groups + 2D part + constants + 2D constants): %d characters"
          % len(keys2d))
    head = len("SCENARIO sha256=") + 64 + len(" file=")
    tail = len(" mode=replay")
    print("whole SCENARIO line = %d + len(file name) + 1 + key text + %d" % (head, tail))
    for b in (12, NAME_MAX):
        print("  file name of %d characters: 2D line %d characters; today's longest %d" %
              (b, head + b + 1 + len(keys2d) + tail, head + b + 1 + len(today) + tail))
    one_obst = base + " contract_version=5" + part_2d(1, [5] * 12) + " " + CONSTANTS_1D + CONSTANTS_2D
    print("a 2D key text with one obstacle of 5-digit numbers and no fault group: %d characters" % len(one_obst))

    section("2. Input lines and the largest 2D file")
    longest_obst = obstacle_token([6] * 12)
    print("longest obstacle= line, upper bound: %d characters; reachable: %d (limit SIM_LINE_MAX=%d)" %
          (len(longest_obst), len(obstacle_token([6, 6, 6, 6] + [5] * 8)), size["SIM_LINE_MAX"]))
    print("longest goal= line: %d characters" % len("goal=99999,99999,100000,100000"))
    lines = [t for t in (base + v5 + upper).split(" ") if t and t != "plant=2d"]   # plant=2d is printed, not a key
    file_bytes = sum(len(l) + 1 for l in lines)
    print("largest 2D file, every key at its widest value, 16 obstacle lines, no comment: %d bytes (limit "
          "SIM_SCENARIO_MAX_BYTES=%d)" % (file_bytes, size["SIM_SCENARIO_MAX_BYTES"]))

    section("3. 2D TRACE, CONTACT and ACCEPT lines")
    widest = ["60000", "-1300000000", "-2000000", "-2000", "DISCONNECTED", "10000", "10000", "60000", "1", "1", "1",
              "-1300000000", "4294967295", "-1367130000", "-2000", "1"] + ["10000"] * 33 + ["18446744073709551615"]
    trace_max = "TRACE " + " ".join(widest)
    print("2D TRACE fields after TRACE: %d (1D: 12); longest line %d characters (x, y within +-1.3e9 um, v within "
          "+-2e6 um/s, |w| <= 1367130000, wall_ns at 20 digits)" % (len(widest), len(trace_max)))
    print("  the same with wall_ns at 13 digits: %d" % (len(trace_max) - 7))
    contact = "CONTACT 60000 with=person x_um=-1300000000 y_um=-1300000000 heading=4294967295"
    print("longest 2D CONTACT line: %d characters" % len(contact))
    accept = "ACCEPT 59999 4294967295 -9999 -9999"
    print("longest 2D ACCEPT line the parse takes: %d characters (limit SIM_REPLAY_LINE_MAX=%d)" %
          (len(accept), size["SIM_REPLAY_LINE_MAX"]))
    # a typical run: the model, one seeded 2D case driven forward with turns
    rng = random.Random(17)
    sc = {"name": "arith", "ticks_total": 3000, "robot_start_mm": 20000, "person_x_mm": 60000,
          "person_appear_tick": 0, "lidar_latency_ticks": 2, "accel_mm_s2": 1000, "brake_mm_s2": 2000,
          "contract_version": 5, "robot_start_y_mm": 50000, "robot_heading_mdeg": 0, "person_y_mm": 52000,
          "person_radius_mm": 250, "yaw_accel_mrad_s2": 4000,
          "obstacle": [[(30000, 46000), (34000, 46000), (34000, 47000), (30000, 47000)],
                       [(40000, 55000), (42000, 54000), (44000, 56000), (42000, 57000)]],
          "goal": (70000, 45000, 75000, 55000)}
    log, seq = [(0, "open")], 0
    for k in range(0, sc["ticks_total"] - 1, 5):
        seq += 1
        log.append((k, "accept", seq, 1000, rng.choice([-300, 0, 0, 300])))
    r = M.run(sc, log)
    wall0 = 1764800000000      # 13 digits, as a QNX CLOCK_MONOTONIC value of about 29 minutes after boot
    lens = []
    for row, row2d in zip(r.rows, r.rows2d):
        f = [str(v) for v in row]
        f += [str(row2d[0]), str(row2d[1]), str(row2d[2]), str(row2d[3]), str(row2d[4])]
        f += [str(b) for b in row2d[5]]
        f.append(str(wall0 + row[0] * M.TICK_NS))
        lens.append(len("TRACE " + " ".join(f)))
    print("typical 2D TRACE (one model run, %d ticks, two obstacles, a person of radius 250, turning): mean %.1f, "
          "max %d characters" % (len(lens), sum(lens) / len(lens), max(lens)))
    cycle = "CYCLE 60000 deadline_ns=%d wall_ns=%d done_ns=%d msgs=12" % ((wall0,) * 3)
    print("a CYCLE line at 13-digit times: %d characters" % len(cycle))

    section("4. Record memory (sizeof from the probe, host gcc 13; x86_64)")
    for k in ("sim_tick_rec", "sim_tick2d_rec", "sim_cycle_rec", "sim_trev", "sim_stall", "sim_scenario", "sim"):
        print("sizeof(struct %s) = %d" % (k, size[k]))
    n = TICKS + 1
    one = size["sim_tick_rec"] + size["sim_cycle_rec"]
    two = one + size["sim_tick2d_rec"]
    fixed = size["SIM_TREV_CAP"] * size["sim_trev"] + size["SIM_STALL_CAP"] * size["sim_stall"]
    print("per tick: 1D %d bytes (rec + cyc); 2D %d bytes (rec + cyc + rec2d)" % (one, two))
    print("at ticks_total=%d (%d records): 1D %d bytes; 2D %d bytes; rec2d alone %d bytes (%.1f MiB)" %
          (TICKS, n, n * one, n * two, n * size["sim_tick2d_rec"], n * size["sim_tick2d_rec"] / 2 ** 20))
    print("fixed buffers either way: trev %d x %d + stalls %d x %d = %d bytes; a replay adds rp %d x %d = %d bytes" %
          (size["SIM_TREV_CAP"], size["sim_trev"], size["SIM_STALL_CAP"], size["sim_stall"], fixed,
           size["SIM_REPLAY_MAX_ENTRIES"], size["sim_trev"], size["SIM_REPLAY_MAX_ENTRIES"] * size["sim_trev"]))
    print("a 60000-tick live run in total: 1D %d bytes (%.1f MiB); 2D %d bytes (%.1f MiB)" %
          (n * one + fixed, (n * one + fixed) / 2 ** 20, n * two + fixed, (n * two + fixed) / 2 ** 20))

    section("5. Serial bytes per tick of a 2D run (TRACE + CYCLE, each with its newline)")
    for what, t in (("longest TRACE (wall_ns 13 digits)", len(trace_max) - 7), ("typical TRACE", max(lens))):
        per = t + 1 + len(cycle) + 1
        print("%s: %d bytes per tick, %.1f MB for %d ticks" % (what, per, per * n / 1e6, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
