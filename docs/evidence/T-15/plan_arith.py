#!/usr/bin/env python3
"""T-15 plan, Q-P1/Q-P5/Q-P6: arithmetic on the DRAFT rules of plan.md section 1, for the lead's ruling. Not the model
(tests/host/sim_model.py is written after the ruling, from the ruled section), not imported by anything, writes nothing.

    python3 -I -B docs/evidence/T-15/plan_arith.py

It evaluates the draft trigonometry exactly as plan.md section 1.2 words it and prints: the exact values at every
quarter turn; the largest error against math.sin/math.cos (floating point, for the A4 bound only) on every octant
boundary +-1 unit and on 100 000 seeded random angles (seed 351); the odd/even symmetry; the yaw conversions of
section 1.4; whether any yaw command in mrad/s gives a per-tick heading step that divides 2^32; and the largest
intermediate of each formula over the domain of plan.md section 5 (Q-P5), against 2^63. Exit 0."""

import math
import random

Q30 = 1 << 30
TURN = 1 << 32
HALF_PI_Q30 = 1686629713
TURN_PER_MRAD_Q32 = 683565
WMAX_MRAD = 2000
MAXI = []


def track(name, v):
    MAXI.append((name, abs(v)))
    return v


def mulq(a, b):                      # both operands >= 0 in the trig (section 1.2)
    assert a >= 0 and b >= 0
    track("trig product a*b", a * b)
    return (a * b) >> 30


def sin_poly(t):
    t2 = mulq(t, t)
    h = Q30 - t2 // 72
    h = Q30 - mulq(t2, h) // 42
    h = Q30 - mulq(t2, h) // 20
    h = Q30 - mulq(t2, h) // 6
    return mulq(t, h)


def cos_poly(t):
    t2 = mulq(t, t)
    h = Q30 - t2 // 90
    h = Q30 - mulq(t2, h) // 56
    h = Q30 - mulq(t2, h) // 30
    h = Q30 - mulq(t2, h) // 12
    return Q30 - mulq(t2, h) // 2


def sincos(theta):
    theta %= TURN
    q, u = theta >> 30, theta & (Q30 - 1)
    if u < (1 << 29):
        t = track("u*HALF_PI_Q30", u * HALF_PI_Q30) >> 30
        s, c = sin_poly(t), cos_poly(t)
    else:
        t = track("u*HALF_PI_Q30", (Q30 - u) * HALF_PI_Q30) >> 30
        s, c = cos_poly(t), sin_poly(t)
    return [(s, c), (c, -s), (-s, -c), (-c, s)][q]


def err(theta):
    s, c = sincos(theta)
    a = theta * 2 * math.pi / TURN
    return max(abs(s - math.sin(a) * Q30), abs(c - math.cos(a) * Q30))


def tdiv(n, d):                      # toward zero, d > 0
    q = abs(n) // d
    return q if n >= 0 else -q


def yaw_units(mrad):
    return (1 if mrad >= 0 else -1) * ((abs(mrad) * TURN_PER_MRAD_Q32) // 200) * 200


def yaw_step(acc):
    return ((acc * TURN_PER_MRAD_Q32) // 20000) * 200


def main():
    print("HALF_PI_Q30=%d (pi/2*2^30=%.3f)" % (HALF_PI_Q30, math.pi / 2 * Q30))
    for k in range(4):
        print("quarter %d: sincos(%d)=%s" % (k, k * Q30, sincos(k * Q30)))
    bounds = [k * (1 << 29) + d for k in range(8) for d in (-1, 0, 1)]
    e_b = max(err(t % TURN) for t in bounds)
    rng = random.Random(351)
    angles = [rng.randrange(TURN) for _ in range(100000)]
    e_r = max(err(t) for t in angles)
    worst = max(angles, key=err)
    print("max error, octant boundaries +-1 (24 angles): %.3f Q30 units" % e_b)
    print("max error, 100000 random angles (seed 351): %.3f Q30 units at theta=%d" % (e_r, worst))
    bad = sorted({t % TURN for t in angles[:20000] + bounds if sincos(-t) != (-sincos(t)[0], sincos(t)[1])})
    print("odd/even symmetry sin(-t)=-sin t, cos(-t)=cos t on 20000 random angles and the 24 boundary angles: %d "
          "fail, %s; each an odd multiple of 2^29 (45 deg): %s" % (
              len(bad), bad, all(t % (1 << 30) == (1 << 29) for t in bad)))
    sq = [sincos(t) for t in angles[:20000]]
    dev = max(abs(s * s + c * c - Q30 * Q30) for s, c in sq) / Q30
    print("largest |s^2+c^2-2^60| / 2^30 on 20000 angles: %.1f (information)" % dev)
    print("heading 90000 mdeg -> %d (2^30=%d); 359999 mdeg -> %d" % (90000 * TURN // 360000, Q30, 359999 * TURN // 360000))
    print("yaw target: 0 -> %d; 1 -> %d; -1 -> %d; 2000 -> %d; -2000 -> %d" % (
        yaw_units(0), yaw_units(1), yaw_units(-1), yaw_units(2000), yaw_units(-2000)))
    print("yaw step per tick: 100 -> %d; 4000 -> %d; 20000 -> %d" % (yaw_step(100), yaw_step(4000), yaw_step(20000)))
    divs = [m for m in range(1, WMAX_MRAD + 1) if TURN % (yaw_units(m) // 100) == 0]
    print("commands 1..2000 mrad/s whose per-tick heading step divides 2^32: %s" % (divs or "none"))
    w_turn = 100 * (1 << 23)
    th = 12345
    for _ in range(512):
        th = (th + w_turn // 100) % TURN
    print("w=%d units/s (per tick 2^23, %.1f mrad/s): 512 ticks from 12345 -> %d" % (
        w_turn, w_turn / TURN_PER_MRAD_Q32, th))
    # Q-P5: the domain (plan.md section 5)
    D = 100000 * 1000 + 60000 * 20000          # |x|,|y| of the robot; obstacles, person, goal within [0, 1e8]
    print("Q-P5 domain: |robot x,y| <= %d um; |difference| <= %d um" % (D, D))
    rows = [
        ("heading mdeg*2^32", 359999 * TURN),
        ("yaw |cmd|*683565", WMAX_MRAD * TURN_PER_MRAD_Q32),
        ("yaw acc*683565", 20000 * TURN_PER_MRAD_Q32),
        ("position d*cos (|d|<=20000)", 20000 * Q30),
        ("frame dot dx*c+dy*s", 2 * D * Q30),
        ("circle R*2^30", 1000000 * Q30),
        ("circle R^2", 1000000 ** 2),
        ("frame coordinate (um)", 2 * D),
        ("SAT vertex . edge normal", 2 * (2 * D) * (int(100000 * 1000 * math.sqrt(2)) + 4)),
        ("ray-segment u1*w2-u2*w1 (crossing edges)", 2 * (2 * D) * (int(100000 * 1000 * math.sqrt(2)) + 4)),
        ("goal compare", D),
    ]
    for name in sorted({n for n, _ in MAXI}):
        rows.append(("measured " + name, max(v for n, v in MAXI if n == name)))
    for name, v in rows:
        print("Q-P5 %-45s %22d  %.3e of 2^63" % (name, v, v / 2 ** 63))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
