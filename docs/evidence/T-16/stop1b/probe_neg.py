#!/usr/bin/env python3
"""T-16 stop 2 probe (scratch, build/ only; reads the tree, writes only under build/t16/stop2/probe/).

T-15's cases C4, C5 and C7 (tests/host/test_sim_model_2d.py) put obstacle vertices and a goal corner at y < 0, outside
docs/scenario-format.md:267-269's input range (positions 0 .. 100000 mm) that the plan's driver enforces with
uint32_t fields (plan.md section 6.1). For each of the 13 runs those three tests make, this prints:
  in_range   every input inside 0 .. 100000 mm
  option A   a scratch copy of the headers with signed fields (int32_t) for the y inputs, the goal and the vertices,
             and a scratch copy of the driver that takes -100000 .. 200000 mm: C on T-15's own inputs vs the model
  option B   the same run moved by +50000 mm in y (start y, person y, every vertex, the goal but T-15's never-reached
             FAR_GOAL, which moved would leave the quadrant): C vs the model, and
             the model's moved run vs its own run of T-15's inputs, equal but for y (+50000000 um on every tick)
Last line: PROBE a_equal=<n>/13 b_equal=<n>/13 b_model_same_but_y=<n>/13.
Run as build/t16/stop2/probe_neg.py, with tests/host/test_sim_core2d.py and the new core in the tree (stop-1b.md):
    env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" python3 -I -B build/t16/stop2/probe_neg.py
Its committed copy (docs/evidence/T-16/stop1b/) is the record of what ran; REPO is three folders up from build/t16/stop2."""
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tests", "host"))
import sim_model as M  # noqa: E402
import test_sim_core2d as t  # noqa: E402
import test_sim_model_2d as T15  # noqa: E402

OUT = os.path.join(REPO, "build", "t16", "stop2", "probe")
DY = 50000


def cases():
    sc2d, drive_log = T15.sc2d, T15.drive_log
    box, away, far = T15.Cases2D.BOX, T15.Cases2D.AWAY, T15.Cases2D.FAR
    wall = [(5000, -5000), (5100, -5000), (5100, 5000), (5000, 5000)]
    return [
        ("C4.1", sc2d(ticks_total=420, accel_mm_s2=190, obstacle=[away, far]), drive_log(420)),
        ("C4.2", sc2d(ticks_total=393, accel_mm_s2=190, obstacle=[away, far]), drive_log(393)),
        ("C4.3", sc2d(ticks_total=100, obstacle=[[(1020, 251), (1520, 251), (1520, 800), (1020, 800)]]),
         drive_log(100)),
        ("C4.4", sc2d(ticks_total=100, obstacle=[[(1020, 250), (1520, 250), (1520, 800), (1020, 800)]]),
         drive_log(100)),
        ("C4.5", sc2d(ticks_total=40, obstacle=[box], person_x_mm=1010, person_appear_tick=30), drive_log(40)),
        ("C5.1", sc2d(ticks_total=1, person_x_mm=4000, person_radius_mm=250, person_appear_tick=0), []),
        ("C5.2", sc2d(ticks_total=1, obstacle=[wall]), []),
        ("C5.3", sc2d(ticks_total=1, obstacle=[[(700, -100), (900, -100), (900, 100), (700, 100)]]), []),
        ("C5.4", sc2d(ticks_total=40, obstacle=[wall], lidar_latency_ticks=3), drive_log(40)),
        ("C5.5", sc2d(ticks_total=40, obstacle=[wall], lidar_latency_ticks=1, contract_version=5, f6_at_tick=10,
                      f6_variant="a", f6_ticks=5), drive_log(40)),
        ("C7.1", sc2d(ticks_total=40, goal=(1019, 0, 2000, 100)), drive_log(40)),
        ("C7.2", sc2d(ticks_total=10, goal=(900, 0, 1100, 100)), drive_log(10, v=0)),
        ("C7.3", sc2d(ticks_total=40, goal=(3000, -100, 4000, 100)), drive_log(40)),
    ]


def in_range(sc):
    vals = [sc["robot_start_y_mm"], sc["person_y_mm"]] + [c for p in sc["obstacle"] for v in p for c in v]
    vals += list(sc["goal"] or ())
    return all(0 <= v <= 100000 for v in vals)


def moved(sc):
    m = dict(sc, robot_start_y_mm=sc["robot_start_y_mm"] + DY, person_y_mm=sc["person_y_mm"] + DY,
             obstacle=[[(x, y + DY) for x, y in p] for p in sc["obstacle"]])
    if sc["goal"] is not None and tuple(sc["goal"]) != tuple(T15.FAR_GOAL):   # FAR_GOAL moved would leave the quadrant
        x1, y1, x2, y2 = sc["goal"]
        m["goal"] = (x1, y1 + DY, x2, y2 + DY)
    return m


def signed_build():
    """Option A's scratch headers and driver, made by text replacement each checked to occur as counted."""
    hdr = os.path.join(OUT, "include-signed")
    shutil.rmtree(hdr, ignore_errors=True)
    shutil.copytree(os.path.join(REPO, "target", "include"), hdr)
    p = os.path.join(hdr, "sim_scenario.h")
    s = open(p, encoding="utf-8").read()
    for old, new, n in (("    uint32_t x_mm[SIM_POLY_VERTICES_MAX];", "    int32_t x_mm[SIM_POLY_VERTICES_MAX];", 1),
                        ("    uint32_t y_mm[SIM_POLY_VERTICES_MAX];", "    int32_t y_mm[SIM_POLY_VERTICES_MAX];", 1),
                        ("    uint32_t robot_start_y_mm; ", "    int32_t robot_start_y_mm; ", 1),
                        ("    uint32_t person_y_mm; ", "    int32_t person_y_mm; ", 1),
                        ("    uint32_t goal_x1_mm;", "    int32_t goal_x1_mm;", 1),
                        ("    uint32_t goal_y1_mm;", "    int32_t goal_y1_mm;", 1),
                        ("    uint32_t goal_x2_mm;", "    int32_t goal_x2_mm;", 1),
                        ("    uint32_t goal_y2_mm;", "    int32_t goal_y2_mm;", 1)):
        assert s.count(old) == n, old
        s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    d = open(t.DRIVER_C, encoding="utf-8").read()
    reps = ((r"\(uint32_t\)num\(eq \+ 1, 0, SIM_POS_MAX_MM\)", "(int32_t)num(eq + 1, -100000, 200000)", 2),
            (r"\(uint32_t\)num\(f\[(\d)\], 0, SIM_POS_MAX_MM\)", r"(int32_t)num(f[\1], -100000, 200000)", 4),
            (r"\(uint32_t\)num\(f\[2 \* j( \+ 1)?\], 0, SIM_POS_MAX_MM\)", r"(int32_t)num(f[2 * j\1], -100000, 200000)",
             2),
            (r'goal=%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32', 'goal=%" PRId32 ",%" PRId32 ",%" PRId32 ",%" PRId32',
             1),
            (r'" robot_start_y_mm=%" PRIu32 " robot_heading_mdeg=%" PRIu32 " person_y_mm=%" PRIu32',
             '" robot_start_y_mm=%" PRId32 " robot_heading_mdeg=%" PRIu32 " person_y_mm=%" PRId32', 1))
    for rx, new, n in reps:
        d, k = re.subn(rx, new, d)
        assert k == n, (rx, k)
    src = os.path.join(OUT, "sim_core2d_host_signed.c")
    open(src, "w", encoding="utf-8").write(d)
    exe = os.path.join(OUT, "sim_core2d_host_signed")
    p = subprocess.run(["gcc"] + t.FLAGS + ["-I", hdr, "-o", exe, src], capture_output=True, text=True, timeout=300)
    if p.returncode != 0:
        print("option A build failed:", p.stderr[-600:].replace(REPO + os.sep, ""))
        return None
    return exe


def model_same_but_y(sc, msc, log):
    r0, res0 = t.m_run(sc, log)
    r1, res1 = t.m_run(msc, log)
    if [row for row in r0.rows] != [row for row in r1.rows] or res0 != res1 or r0.contacts != r1.contacts or \
            r0.goal_tick != r1.goal_tick or r0.contact != r1.contact or r0.mid != r1.mid or r0.scans != r1.scans:
        return False
    return all(a[0] + DY * 1000 == b[0] and a[1:] == b[1:] for a, b in zip(r0.rows2d, r1.rows2d))


def main():
    os.makedirs(OUT, exist_ok=True)
    t.TMP = type("T", (), {"name": OUT})()
    plain, err = t.build(t.INCLUDE, "sim_core2d_host_probe")
    if plain is None:
        print("the driver did not build:", err)
        return 1
    signed = signed_build()
    na = nb = nm = 0
    for name, sc, log in cases():
        r, res = t.m_run(sc, log)
        a = t.first_difference(name, "option A", t.c_run(signed, sc, log), r, res) if signed else "not built"
        msc = moved(sc)
        rm, resm = t.m_run(msc, log)
        b = t.first_difference(name, "option B", t.c_run(plain, msc, log), rm, resm)
        same = model_same_but_y(sc, msc, log)
        na += a is None
        nb += b is None
        nm += same
        print("%s in_range=%s option_A=%s option_B=%s b_model_same_but_y=%s" % (
            name, in_range(sc), "EQUAL" if a is None else a, "EQUAL" if b is None else b, same))
    print("PROBE a_equal=%d/13 b_equal=%d/13 b_model_same_but_y=%d/13" % (na, nb, nm))
    return 0


if __name__ == "__main__":
    sys.exit(main())
