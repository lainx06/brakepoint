#!/usr/bin/env python3
# THROWAWAY, NOT PRODUCT CODE. S-01 part 5 (R205): one host prototype of the 2D plant design study
# (docs/evidence/S-01/plant-2d.md). It is not the lab, not the checker and not a model the lab relies on.
"""plant2d_proto.py: a 2D integer plant core, run as its 1D special case (y = 0, heading 0, no turning) on committed
runs, to see whether every committed 1D section replays identically.

    python3 -I -B plant2d_proto.py [--mutant NAME] RUN_DIR [RUN_DIR ...]

--mutant seeds one change, to show the comparison sees it (each must give DIFF somewhere): brake (one more 100 um/s
of braking per tick), lease (lease 11 ticks), lidar (range rounded down), heading (start 1 binary-angle unit, about
0.0055 degrees, off the aisle), yaw (every command turns 1 unit per tick), width0 (a footprint of width 0: must still
be SAME, since the person stands on the centre line).

For every simd section of each run's serial.log it takes the section's own scenario (its SCENARIO line: simd's parse
of the fixture, every key and constant) and its own accept log (its WRITER, ACCEPT, LOG and FAULT F2/F3 lines, the live
WRITER witness removed: docs/trace-format.md, "Accept log and replay"). It runs them through the 2D core below with the
1D mapping (robot at y = 0, heading 0, person at (person_x_mm, 0), every command with yaw rate 0) and prints the TRACE
lines without wall_ns and the CONTACT line in today's form. A section is SAME when those lines equal the recorded
section's TRACE lines without their last field and its CONTACT line, line for line; DIFF otherwise, with the first
differing line. A run is SAME when every section is. It also prints, per section, the largest |y| and |heading| the
2D state reached (both must stay 0).

Written from docs/scenario-format.md and docs/device-contract.md; it imports nothing from the repository (not
tests/host/sim_model.py, not host/). Integer arithmetic only. Writes nothing. Exit 0: every section SAME; 1: a DIFF or
a section it cannot read; 2: bad arguments.
"""
import sys

# ---- integer trigonometry: a binary angle (65536 units per turn), values in Q30 -------------------------------
TURN = 65536
QUARTER = TURN // 4
EIGHTH = TURN // 8
ONE = 1 << 30                      # Q30 fixed point: cos(0) is exactly ONE
HALF_PI_Q30 = 1686629713           # round(pi/2 * 2^30): a stated integer constant of the design, not computed here


def _divt(a, d):
    """a / d rounded toward zero."""
    return a // d if a >= 0 else -((-a) // d)


def _poly_sin(t):
    """sin(t) for 0 <= t <= pi/4, t in Q30; Taylor to t^9, each step rounded toward zero (integers only)."""
    t2 = mul_q30(t, t)
    term, acc = t, t
    for d in (6, 20, 42, 72):      # successive ratios of t^3/3!, t^5/5!, t^7/7!, t^9/9!: 2*3, 4*5, 6*7, 8*9
        term = -_divt(mul_q30(term, t2), d)
        acc += term
    return acc


def _poly_cos(t):
    """cos(t) for 0 <= t <= pi/4, t in Q30; Taylor to t^10. cos(0) = ONE exactly."""
    t2 = mul_q30(t, t)
    term, acc = ONE, ONE
    for d in (2, 12, 30, 56, 90):  # successive ratios of t^2/2!, t^4/4!, ...: 1*2, 3*4, 5*6, 7*8, 9*10
        term = -_divt(mul_q30(term, t2), d)
        acc += term
    return acc


def sin_cos(a):
    """(sin, cos) of binary angle a, both Q30, by octant reduction. Exact at multiples of a quarter turn."""
    a %= TURN
    q, r = divmod(a, QUARTER)      # quadrant, angle inside it
    if r <= EIGHTH:
        t = r * HALF_PI_Q30 // QUARTER
        s, c = _poly_sin(t), _poly_cos(t)
    else:
        t = (QUARTER - r) * HALF_PI_Q30 // QUARTER
        s, c = _poly_cos(t), _poly_sin(t)
    for _ in range(q):             # rotate by a quarter turn: (s, c) -> (c, -s)
        s, c = c, -s
    return s, c


def mul_q30(v, f):
    """v * f / 2^30, rounded toward zero (the design's stated rounding)."""
    p = v * f
    return p >> 30 if p >= 0 else -((-p) >> 30)


# ---- the 2D plant ------------------------------------------------------------------------------------------------
IDLE, OK, EXPIRED, DISCONNECTED = "IDLE", "OK", "EXPIRED", "DISCONNECTED"


class Plant2D:
    """x, y: the robot's front centre (um); heading: binary angle; v: speed along the heading (um/s); w: yaw rate
    (binary-angle units per tick). Footprint: a rectangle `length` behind the front, `width` across (um). Obstacles:
    the person, a point (px, py) present from `appear`. Commands carry (velocity_mm_s, yaw_rate)."""

    def __init__(self, sc, width_um=500000, y0=0, heading0=0, py=0):
        self.sc = sc
        self.x, self.y, self.h = sc["robot_start_mm"] * 1000, y0, heading0
        self.v, self.w = 0, 0
        self.cmd, self.cmd_w, self.state = 0, 0, IDLE
        self.last_accept = 0
        self.length, self.width = sc["robot_length_mm"] * 1000, width_um
        self.px, self.py = sc["person_x_mm"] * 1000, py
        self.appear = sc["person_appear_tick"]
        self.dv_acc, self.dv_brk = sc["accel_mm_s2"] * 10, sc["brake_mm_s2"] * 10
        self.contact = None
        self.true_range = {}
        self.max_abs_y, self.max_abs_h = abs(y0), abs(heading0)

    def present(self, k):
        return self.appear is not None and k >= self.appear

    def _local(self):
        """The person in the robot's frame: (along the heading from the front, across). Integers, Q30 trig."""
        s, c = sin_cos(self.h)
        dx, dy = self.px - self.x, self.py - self.y
        return mul_q30(dx, c) + mul_q30(dy, s), -mul_q30(dx, s) + mul_q30(dy, c)

    def _inside(self, along, across):
        return -self.length <= along <= 0 and 2 * abs(across) <= self.width

    def _range(self, k):
        """v1-compatible reading: the centre beam. The person ahead on the beam: distance rounded up to mm, capped
        at the lidar maximum; inside the footprint: 0; otherwise the maximum."""
        lmax = self.sc["lidar_max_mm"]
        if not self.present(k):
            return lmax
        along, across = self._local()
        if self._inside(along, across) and along < 0:
            return 0
        if along >= 0 and across == 0:
            return min(along // 1000 if MUTANT == "lidar" else (along + 999) // 1000, lmax)
        return lmax

    def step_velocity(self, target):
        v = self.v
        if v == target:
            return v
        if (v > 0 and target < v) or (v < 0 and target > v):
            return max(v - self.dv_brk, max(target, 0)) if v > 0 else min(v + self.dv_brk, min(target, 0))
        return min(v + self.dv_acc, target) if target > v else max(v - self.dv_acc, target)

    def tick(self, k):
        if k > 0:
            if self.state == OK and k - self.last_accept >= self.sc["lease_ticks"]:
                self.cmd, self.cmd_w, self.state = 0, 0, EXPIRED
            target = self.cmd * 1000 if self.state == OK else 0
            target_w = self.cmd_w if self.state == OK else 0
            if self.contact is not None:
                self.v, self.w = 0, 0
            else:
                self.v = self.step_velocity(target)
                self.w = target_w          # the design study's yaw limits are not exercised at yaw 0
            s, c = sin_cos(self.h)
            self.x += mul_q30(self.v // 100, c)
            self.y += mul_q30(self.v // 100, s)
            self.h = (self.h + self.w) % TURN
        if self.contact is None and self.present(k):
            along, across = self._local()
            if self._inside(along, across):
                self.contact = k
        self.true_range[k] = self._range(k)
        self.max_abs_y = max(self.max_abs_y, abs(self.y))
        self.max_abs_h = max(self.max_abs_h, min(self.h, TURN - self.h))

    def trace_line(self, k):
        lat = self.sc["lidar_latency_ticks"]
        if k >= lat:
            rep, rtick, valid = self.true_range[k - lat], k - lat, 1
        else:
            rep, rtick, valid = self.sc["lidar_max_mm"], 0, 0
        return "TRACE %d %d %d %d %s %d %d %d %d %d %d" % (
            k, self.x, self.v, self.cmd, self.state, self.true_range[k], rep, rtick, valid,
            1 if self.present(k) else 0, 1 if self.contact is not None and k >= self.contact else 0)

    def apply(self, entry):
        kind = entry[0]
        if kind == "WRITER":
            if entry[2] == "open":
                self.cmd, self.cmd_w, self.state, self.last_accept = 0, 0, IDLE, 0
            else:
                self.cmd, self.cmd_w, self.state = 0, 0, DISCONNECTED
        elif kind == "ACCEPT":
            self.cmd, self.cmd_w, self.state, self.last_accept = (int(entry[3]), 1 if MUTANT == "yaw" else 0, OK,
                                                                 int(entry[1]))
        # LOG and FAULT F2/F3 entries change no plant state (docs/scenario-format.md, "The log rule"; F2/F3's effect
        # reaches the plant only through the WRITER close the accept log records)


# ---- reading committed sections ----------------------------------------------------------------------------------
INT_KEYS = ("ticks_total", "robot_start_mm", "person_x_mm", "lidar_latency_ticks", "accel_mm_s2", "brake_mm_s2",
            "robot_length_mm", "vmax_mm_s", "lidar_max_mm", "tick_ns", "lease_ticks")


def scenario(line):
    kv = dict(f.split("=", 1) for f in line.split(" ")[1:])
    sc = {k: int(kv[k]) for k in INT_KEYS}
    sc["person_appear_tick"] = None if kv["person_appear_tick"] == "none" else int(kv["person_appear_tick"])
    if sc["tick_ns"] != 10000000:
        raise ValueError("tick_ns %d is not the 10 ms the step rules assume" % sc["tick_ns"])
    return sc


def sections(path):
    with open(path, encoding="utf-8", errors="strict", newline="") as fh:
        lines = [l.rstrip("\n").rstrip("\r") for l in fh]
    out, name, body = [], None, None
    for l in lines:
        if l.startswith("=== CRASHLAB BEGIN simd"):
            name, body = l.split(" ")[3], []
        elif l.startswith("=== CRASHLAB END simd") and name is not None:
            out.append((name, body))
            name = None
        elif name is not None:
            body.append(l)
    return out


MUTANT = None


def judge(body):
    scl = [l for l in body if l.startswith("SCENARIO ")]
    if len(scl) != 1:
        return "DIFF", "unreadable: %d SCENARIO lines" % len(scl), None
    sc = scenario(scl[0])
    want_trace = [l.rsplit(" ", 1)[0] for l in body if l.startswith("TRACE ")]
    want_contact = [l for l in body if l.startswith("CONTACT ")]
    if len(want_trace) != sc["ticks_total"] + 1:
        return "DIFF", "unreadable: %d TRACE lines for ticks_total %d" % (len(want_trace), sc["ticks_total"]), None
    log = {}
    for l in body:
        f = l.split(" ")
        if f[0] in ("WRITER", "ACCEPT", "LOG") or (f[0] == "FAULT" and f[2] in ("F2", "F3")):
            log.setdefault(int(f[1]), []).append(f[:3] if f[0] == "WRITER" else f)
    if MUTANT == "lease":
        sc["lease_ticks"] += 1
    p = Plant2D(sc, heading0=1 if MUTANT == "heading" else 0, width_um=0 if MUTANT == "width0" else 500000)
    if MUTANT == "brake":
        p.dv_brk += 100
    got_trace, got_contact = [], []
    for k in range(sc["ticks_total"] + 1):
        p.tick(k)
        got_trace.append(p.trace_line(k))
        if p.contact == k:
            got_contact.append("CONTACT %d %d %d" % (k, p.x, p.px))
        for e in log.get(k, []):
            p.apply(e)
    extra = "max|y|=%d um max|heading|=%d" % (p.max_abs_y, p.max_abs_h)
    for a, b, what in ((want_trace, got_trace, "TRACE"), (want_contact, got_contact, "CONTACT")):
        if a != b:
            i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            return "DIFF", "%s line %d: recorded %r, prototype %r" % (
                what, i, a[i] if i < len(a) else None, b[i] if i < len(b) else None), extra
    return "SAME", "%d TRACE, %d CONTACT lines equal" % (len(a := want_trace), len(want_contact)), extra


def main(argv):
    global MUTANT
    if len(argv) >= 3 and argv[1] == "--mutant":
        MUTANT = argv[2]
        if MUTANT not in ("brake", "lease", "lidar", "heading", "yaw", "width0"):
            print("unknown mutant %s" % MUTANT)
            return 2
        argv = argv[:1] + argv[3:]
        print("MUTANT %s" % MUTANT)
    if len(argv) < 2:
        print(__doc__)
        return 2
    print("2D-core self-check: sin_cos(0) = %r (must be (0, %d)); sin_cos(16384) = %r" % (
        sin_cos(0), ONE, sin_cos(QUARTER)))
    every = True
    for run in argv[1:]:
        secs = sections(run.rstrip("/") + "/serial.log")
        if not secs:
            print("RUN %s: DIFF (no simd section)" % run)
            every = False
            continue
        n_same = 0
        for name, body in secs:
            verdict, why, extra = judge(body)
            n_same += verdict == "SAME"
            print("  %s %-24s %s: %s%s" % (verdict, name, run.rstrip("/").split("/")[-1], why,
                                          "; " + extra if extra else ""))
        run_ok = n_same == len(secs)
        every &= run_ok
        print("RUN %s: %s (%d of %d sections SAME)" % (run, "SAME" if run_ok else "DIFF", n_same, len(secs)))
    return 0 if every else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
