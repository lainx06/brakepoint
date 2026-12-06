#!/usr/bin/env python3
"""T-11b plan, Q-P1: the generator as plan.md proposes it (spec D7.3 (a), OR14), written out once here so the plan's
sample values come from a committed script (CLAUDE.md, T-04f: an inline check leaves no record of its code). It is the
plan's arithmetic only: neither simd's C nor the model; both are written after the ruling, from the ruled text.

    env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-11b/gen_vectors.py

Prints: SplitMix64's first three outputs from state 0; the first five outputs of streams 1 and 2 for seeds 0, 1 and
999999999; a sample schedule (the plan's example file in section 4.2) as d_1 .. d_12 and L_0 .. L_15 after the
monotone rule; and the modulo bias for the largest ranges (101 and 51 values). Writes nothing. Exit 0."""

import sys
from fractions import Fraction

MASK = (1 << 64) - 1
GAMMA = 0x9E3779B97F4A7C15
C1 = 0xBF58476D1CE4E5B9
C2 = 0x94D049BB133111EB
LOG_STREAM, LIDAR_STREAM = 1, 2


def mix(z):
    z = ((z ^ (z >> 30)) * C1) & MASK
    z = ((z ^ (z >> 27)) * C2) & MASK
    return z ^ (z >> 31)


def output(seed, stream, i):
    """The i-th output (i from 1) of the stream: SplitMix64's i-th next() from state stream * 2^32 + seed."""
    return mix(((stream << 32) + seed + i * GAMMA) & MASK)


def draw(seed, stream, i, lo, hi):
    return lo + output(seed, stream, i) % (hi - lo + 1)


def delays(sc, count):
    ov = dict(sc["log_delay"])
    lo, hi = sc.get("log_delay_min", 0), sc.get("log_delay_max", 0)
    return [ov[n] if n in ov else (lo if lo == hi else draw(sc["seed"], LOG_STREAM, n, lo, hi))
            for n in range(1, count + 1)]


def ages(sc, ticks_total):
    ov = dict(sc["lidar_age"])
    lo, hi = sc["lidar_age_min"], sc["lidar_age_max"]
    out = []
    for k in range(ticks_total + 1):
        raw = ov[k] if k in ov else (lo if lo == hi else draw(sc["seed"], LIDAR_STREAM, k + 1, lo, hi))
        out.append(raw if k == 0 else min(raw, out[-1] + 1))
    return out


def main():
    state, firsts = 0, []
    for _ in range(3):   # SplitMix64 as usually written: state += GAMMA, then mix
        state = (state + GAMMA) & MASK
        firsts.append(mix(state))
    print("splitmix64 from state 0, outputs 1-3: %s" % " ".join("0x%016X" % v for v in firsts))
    for seed in (0, 1, 999999999):
        for stream in (LOG_STREAM, LIDAR_STREAM):
            print("seed %d stream %d outputs 1-5: %s" % (seed, stream, " ".join(
                "0x%016X" % output(seed, stream, i) for i in range(1, 6))))
    sc = {"seed": 42, "log_delay_min": 0, "log_delay_max": 20, "log_delay": [(3, 100)],
          "lidar_age_min": 1, "lidar_age_max": 8, "lidar_age": [(10, 50)]}
    print("example: seed=42 log_delay_min=0 log_delay_max=20 log_delay=3:100 lidar_age_min=1 lidar_age_max=8 "
          "lidar_age=10:50")
    print("  d_1 .. d_12: %s" % " ".join(str(d) for d in delays(sc, 12)))
    raw = [dict(sc["lidar_age"]).get(k, draw(42, LIDAR_STREAM, k + 1, 1, 8)) for k in range(16)]
    print("  raw ages, ticks 0 .. 15: %s" % " ".join(str(a) for a in raw))
    print("  L_0 .. L_15 (applied): %s" % " ".join(str(a) for a in ages(sc, 15)))
    for m in (101, 51):
        q, r = divmod(1 << 64, m)
        print("bias, %d values: %d of them have %d preimages, the rest %d; largest relative excess %s ~ %.3g" % (
            m, r, q + 1, q, Fraction(1, q), float(Fraction(1, q))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
