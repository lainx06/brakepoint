"""T-17 (docs/evidence/T-17/plan.md section 6.2): the seeded cases of tests/host/test_t17_sections.py (A4) and
tests/host/test_t17_replay.py (A5), and the files they write. A test-input generator, not a test: it holds no rule of
the plant, the grammar or the record forms (those are tests/host/sim_model.py's and the core's). Every value it draws
is inside the documented ranges, so simd's parser takes every file it writes; an entry may still be refused by the
motor (VELOCITY, YAW, SEQ, EXPIRED, no writer), which leaves no line on either side.

case(seed, two=True) -> (sc, entries): sc a scenario dict (sim_model's form; a 2D one holds 2D keys, a goal always),
entries [(tick, "open"), (tick, "close"), (tick, "accept", seq, v, w), (tick, "fault", "F2"|"F3"|"F8", pgid, sent)]
in tick order, every tick below ticks_total (an entry at the last tick is never recorded, R33d). A 2D case draws:
0 .. 16 obstacles (convex and counter-clockwise by construction, checked with sim_model.turn_test), the person's y,
radius and appear tick, the start's y and heading, the yaw acceleration (each 2D number key sometimes left out, so
its default is used), a goal (sometimes on the path), lidar latency 0 .. 50, F1, F4, F5, F6, F7, F8 or armed F2/F3,
and commands with v and w in -2500 .. 2500. A 1D case draws the same but no 2D key, and w mostly 0.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model as M  # noqa: E402

LIM = 100000


def clamp(v):
    return max(0, min(LIM, v))


def hull(pts):
    """The strictly convex hull of integer points, counter-clockwise (monotone chain)."""
    pts = sorted(set(pts))

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def ahead(x, y, theta, dist, side=0):
    """A point dist mm ahead of (x, y) along the binary angle theta and side mm to its left (the model's sin, cos)."""
    s, c = M.sin_cos(theta)
    return clamp(x + (dist * c - side * s) // M.Q30), clamp(y + (dist * s + side * c) // M.Q30)


def polygon(rng, cx, cy, size):
    """A convex counter-clockwise polygon of 3 to 6 vertices around (cx, cy), every number 0 .. 100000, or None."""
    for _ in range(30):
        h = hull([(clamp(cx + rng.randint(-size, size)), clamp(cy + rng.randint(-size, size)))
                  for _ in range(rng.randint(3, 9))])
        if 3 <= len(h) <= 6 and M.turn_test(h) is None:
            return h
    return None


def case(seed, two=True):
    rng = random.Random(seed)
    ticks = rng.choice([rng.randint(20, 120), rng.randint(20, 160), rng.randint(20, 400)])
    sc = {"name": "t17-%d" % seed, "ticks_total": ticks, "robot_start_mm": rng.randint(3000, 97000),
          "person_x_mm": rng.randint(0, LIM), "person_appear_tick": None,
          "lidar_latency_ticks": rng.choice([0, 0, 1, 2, 5, rng.randint(0, 50)]),
          "accel_mm_s2": rng.choice([500, 1000, 5000, 20000, rng.randint(1, 2000) * 10]),
          "brake_mm_s2": rng.choice([1000, 2000, 20000, rng.randint(1, 2000) * 10])}
    x0, y0, th = sc["robot_start_mm"], 0, 0
    if two:
        sc["contract_version"] = 5
        if rng.random() < 0.8:
            y0 = sc["robot_start_y_mm"] = rng.choice([rng.randint(3000, 97000), rng.randint(0, LIM)])
        if rng.random() < 0.8:
            sc["robot_heading_mdeg"] = rng.choice([rng.randint(0, 359999), 0, 90000, 180000, 270000, 359999])
            th = M.heading_from_mdeg(sc["robot_heading_mdeg"])
        if rng.random() < 0.7:
            sc["yaw_accel_mrad_s2"] = rng.choice([100, 4000, 20000, rng.randint(1, 200) * 100])
    elif rng.random() < 0.3:
        sc["contract_version"] = rng.choice([4, 5])
    if rng.random() < 0.6:   # the person near the path, in reach (contact-prone), at some tick
        if two:
            px, py = ahead(x0, y0, th, rng.randint(-800, 2500), rng.randint(-700, 700))
            sc["person_x_mm"] = px
            if rng.random() < 0.9:
                sc["person_y_mm"] = py
            if rng.random() < 0.8:
                sc["person_radius_mm"] = rng.choice([0, 1000, rng.randint(0, 1000)])
        else:
            sc["person_x_mm"] = clamp(x0 + rng.randint(-800, 2500))
        sc["person_appear_tick"] = rng.choice([0, rng.randint(0, ticks), rng.randint(1, ticks)])
    if two:
        n_obs = rng.choice([0, 0, 1, 1, 2, 3, 4, rng.randint(0, 16), 16]) if rng.random() < 0.97 else 16
        obs = []
        for _ in range(n_obs):
            near = rng.random() < 0.7
            cx, cy = ahead(x0, y0, th, rng.randint(-1500, 4000) if near else rng.randint(-60000, 60000),
                           rng.randint(-1500, 1500) if near else rng.randint(-60000, 60000))
            p = polygon(rng, cx, cy, rng.randint(50, 900))
            if p is not None:
                obs.append(p)
        if obs:
            sc["obstacle"] = obs[:M.OBSTACLES_MAX]
        if rng.random() < 0.5:
            gx, gy = ahead(x0, y0, th, rng.randint(0, 2500), rng.randint(-300, 300))
        else:
            gx, gy = rng.randint(0, LIM), rng.randint(0, LIM)
        half = rng.randint(50, 3000)
        x1, y1 = min(clamp(gx - half), LIM - 1), min(clamp(gy - half), LIM - 1)
        sc["goal"] = (x1, y1, max(x1 + 1, clamp(gx + half)), max(y1 + 1, clamp(gy + half)))
    if rng.random() < 0.2:
        sc["log_latency_ticks"] = rng.randint(1, 20)            # FAULT 0 F5
    if rng.random() < 0.15:
        sc["f4_at_tick"] = rng.randint(1, ticks - 1)            # FAULT F4
    v5 = sc.get("contract_version") == 5
    if v5 and rng.random() < 0.25 and ticks >= 4:               # F6: the scan held
        at = rng.randint(1, ticks - 2)
        sc.update(f6_at_tick=at, f6_variant=rng.choice("ab"), f6_ticks=rng.choice([None, rng.randint(1, ticks - at)]))
    if v5 and rng.random() < 0.15:                              # F7: its FAULT line only
        at = rng.randint(1, ticks - 1)
        sc.update(f7_at_tick=at, f7_ticks=rng.choice([None, rng.randint(1, ticks - at)]),
                  f7_priority=rng.choice([1, 33, 63]), f7_threads=rng.choice([1, 2]))
    if v5 and rng.random() < 0.15:                              # F8: armed by the runner, at f8_at_tick
        sc["f8_at_tick"] = rng.randint(1, ticks - 1)
    return sc, entries(rng, sc, two)


def entries(rng, sc, two):
    ticks, out, seq = sc["ticks_total"], [], 0
    k = rng.choice([0, 0, rng.randint(0, 5)])
    out.append((k, "open"))
    while True:
        k += rng.randint(12, 30) if rng.random() < 0.05 else rng.randint(1, 9)   # sometimes the lease runs out
        if k >= ticks:
            break
        roll = rng.random()
        if roll < 0.03:
            out.append((k, "close"))
        elif roll < 0.06:
            out.append((k, "open"))
        elif roll < 0.08 and "f8_at_tick" not in sc:            # an armed F2 or F3 (none in a run that declares F8)
            out.append((k, "fault", rng.choice(["F2", "F3"]), rng.randint(2, 99999), rng.randint(0, 1)))
        else:
            seq += 1 if rng.random() < 0.95 else rng.choice([0, -1])
            v = rng.choice([2000, 1000, 500, rng.randint(-2000, 2000), rng.randint(-2500, 2500)])
            if two:
                w = rng.choice([0, 2000, -2000, rng.randint(-2000, 2000), rng.randint(-300, 300),
                                rng.randint(-2500, 2500)])
            else:
                w = 0 if rng.random() < 0.95 else rng.randint(-2500, 2500)
            out.append((k, "accept", max(seq, 0), v, w))
    if "f8_at_tick" in sc:
        out.append((sc["f8_at_tick"], "fault", "F8", rng.randint(2, 99999), rng.randint(0, 1)))
    # stable: an armed fault before the motor's entries of its tick, as simd delivers it in the tick handler
    out.sort(key=lambda e: (e[0], 0 if e[1] == "fault" else 1))
    return out


def scenario_text(sc):
    return M.scenario_text_2d(sc) if M.is_2d(sc) else M.scenario_text(sc)


def entries_text(ents):
    return "".join(" ".join("%s" % x for x in e) + "\n" for e in ents)


def write_case(folder, tag, sc, ents):
    """Writes <tag>.scn and <tag>.ent into folder; returns their paths."""
    scn, ent = os.path.join(folder, tag + ".scn"), os.path.join(folder, tag + ".ent")
    with open(scn, "w", encoding="ascii", newline="") as f:
        f.write(scenario_text(sc))
    with open(ent, "w", encoding="ascii", newline="") as f:
        f.write(entries_text(ents))
    return scn, ent
