"""A separate model of simd's per-tick rules, written in Python from docs/scenario-format.md, docs/device-contract.md
and docs/trace-format.md (T-02), for host tests only. It does not import or read simd's C code; test_sim_core.py
compares the two and checks the S1/S3 expected values (target/tests/fixtures/*.expect) against this model.

Model limits: scenario and accept-log files are assumed well-formed (the refusal rules are tested against the C
parser directly); wall time, STALL and lateness are not modelled.

T-03a: the optional key log_latency_ticks (0 when absent), the FAULT F1/F5 lines the scenario makes, the log rule
(a write accepted at tick a is due at a + L; replied or lost exactly then, unblocked or closed before it, end if still
waiting), random log writes for the replay tests, and to_t02_form(), which maps a T-03a section to the T-02 form
(docs/trace-format.md) so tests can compare it with a T-02 core's output.

T-07 (spec D8.3 (a), D8.7 (a); R326 item 3; docs/trace-format.md, "The T-07 form"): the new section form's two new line
kinds as the document states them: launch_line(sc), the LAUNCH line; cycle_ticks(sc), the ticks of the CYCLE lines (their
times and message counts are wall-side and not modelled, as wall time is not); and to_committed_form(lines), a new-form
section without those two kinds, which is exactly the committed form's section.

T-15 (R351, R354): the 2D plant, as docs/scenario-format.md's section "The 2D plant (new in v5)" states it, in
integers only (R31d; A7 allows floating point only inside random_case and random_log_writes, the test-input
generators). The state gains y, the heading (a binary angle), the yaw rate w and the commanded yaw rate cmd_w; the
trigonometry, the yaw rule, the position step, the footprint against the person (a circle) and the obstacles (convex
polygons), the 33-beam scan and the goal are the section's formulas. A 1D scenario (none of KEYS2D) runs by the same
rules with y = 0, heading 0, a yaw limit of 0, a point person and no obstacle or goal, so rows, contact and events
are today's. A run computes the scan's centre beam only unless full_scan is set (a 2D scenario sets it): the other
32 beams take no part in a 1D row. Run.rows2d[k] = (y_um, heading, w, cmd_w_mrad_s, goal, the 33 reported beams or
None), Run.contacts = [(tick, "person" or the obstacle's id)], Run.goal_tick, Run.scans (the true scans) and Run.mid
(the half-step heading of each step). A 2D scenario is a dict with the KEYS2D keys: obstacle a list of vertex lists
[(x_mm, y_mm), ...], goal a 4-tuple (x1, y1, x2, y2) in mm; parse_scenario stays 1D (the 2D grammar is T-17's).
yaw_accel_mrad_s2 absent from a 2D dict: 4000, spec D1.11's standard value.
"""

import random

TICK_NS = 10_000_000
LEASE_TICKS = 10
ROBOT_UM = 600 * 1000
LIDAR_MAX_MM = 10000
VMAX = 2000
KEYS = ("name", "ticks_total", "robot_start_mm", "person_x_mm", "person_appear_tick", "lidar_latency_ticks",
        "accel_mm_s2", "brake_mm_s2")
OPTIONAL = ("log_latency_ticks", "f4_at_tick",   # T-03a log (0 when absent); T-03b f4_at_tick (none when absent)
            # T-07 (docs/scenario-format.md, "Keys new in v5"): optional, each absent one has no value (OR7)
            "contract_version", "f6_at_tick", "f6_variant", "f6_ticks", "f7_at_tick", "f7_ticks", "f7_priority",
            "f7_threads",
            "f8_at_tick")   # T-07b (R328 item 3): F8's one key; armed by the runner, so scenario_faults has no F8
STRINGS = ("name", "f6_variant")   # T-07: the keys whose values are words
LOG_MAX_BYTES = 256
LOG_PENDING_MAX = 32


def parse_scenario(text):
    sc = {}
    for line in text.split("\n"):
        if line and not line.startswith("#"):
            k, v = line.split("=", 1)
            if k == "obstacle":   # T-17: the key repeats, in id order; each a list of (x_mm, y_mm) vertices
                ns = [int(t) for t in v.split(",")]
                sc.setdefault(k, []).append([(ns[i], ns[i + 1]) for i in range(0, len(ns), 2)])
            elif k == "goal":     # T-17: (x1, y1, x2, y2) in mm
                sc[k] = tuple(int(t) for t in v.split(","))
            elif k in ("log_delay", "lidar_age"):   # T-11b: the override keys repeat; each (n or tick, value)
                sc.setdefault(k, []).append(tuple(int(t) for t in v.split(":")))
            else:
                sc[k] = v if k in STRINGS else (None if v == "none" else int(v))
    need = set(KEYS) - ({"lidar_latency_ticks"} if is_allow(sc) else set())   # T-11b: an allowance file, OR3
    assert need <= set(sc) <= set(KEYS) | set(OPTIONAL) | set(KEYS2D) | set(ALLOW_KEYS), sorted(sc)
    return sc


def log_latency(sc):
    return sc.get("log_latency_ticks", 0)


def scenario_text(sc):
    keys = KEYS + tuple(k for k in OPTIONAL if k in sc)
    return "".join("%s=%s\n" % (k, "none" if sc[k] is None else sc[k]) for k in keys)


def scenario_faults(sc):
    """The FAULT lines the scenario makes (docs/scenario-format.md): [(tick, line)], in print order."""
    out = []
    if log_latency(sc) >= 1:
        out.append((0, "FAULT 0 F5 log_latency_ticks=%d" % log_latency(sc)))
    a = sc["person_appear_tick"]
    if a is not None and a >= 1:
        out.append((a, "FAULT %d F1 person_x_mm=%d" % (a, sc["person_x_mm"])))
    f4 = sc.get("f4_at_tick")   # T-03b: declared by f4_at_tick, computed like F1/F5
    if f4 is not None and f4 >= 1:
        out.append((f4, "FAULT %d F4 at_tick=%d" % (f4, f4)))
    if "f6_at_tick" in sc:   # T-07 (plan Q-P2): F6's onset, and its end when it has a length
        t = sc["f6_ticks"]
        out.append((sc["f6_at_tick"], "FAULT %d F6 event=onset variant=%s ticks=%s" % (
            sc["f6_at_tick"], sc["f6_variant"], "none" if t is None else t)))
        if t is not None:
            out.append((sc["f6_at_tick"] + t, "FAULT %d F6 event=end variant=%s" % (sc["f6_at_tick"] + t,
                                                                                  sc["f6_variant"])))
    if "f7_at_tick" in sc:   # T-07: F7's onset
        t = sc["f7_ticks"]
        out.append((sc["f7_at_tick"], "FAULT %d F7 priority=%d threads=%d ticks=%s" % (
            sc["f7_at_tick"], sc["f7_priority"], sc["f7_threads"], "none" if t is None else t)))
    # in a tick: F1, F4, then F6's line, then F7's (D7.2 (a)); F5 is at tick 0 only, where no other is
    order = {"F5": 0, "F1": 1, "F4": 2, "F6": 3, "F7": 4}
    return sorted(out, key=lambda e: (e[0], order[e[1].split()[2]]))


def f6_end(sc):
    """T-07 (D6.9 (a)): the first tick after F6 (ticks_total + 1 when it lasts to the end)."""
    return sc["ticks_total"] + 1 if sc["f6_ticks"] is None else sc["f6_at_tick"] + sc["f6_ticks"]


def f6_on(sc, k):
    """T-07: F6 is on at tick k: the lidar's reading is the one of tick f6_at_tick - 1."""
    return "f6_at_tick" in sc and sc["f6_at_tick"] <= k < f6_end(sc)


def log_done_ok(sc, tick, outcome, done):
    """The LOG line's rule (docs/trace-format.md): is (outcome, done) what the log rule allows for a write at tick?"""
    due = tick + log_latency(sc)
    if outcome in ("replied", "lost"):
        return done == due and due <= sc["ticks_total"]
    if outcome in ("unblocked", "closed"):
        return done is not None and tick <= done < due
    return outcome == "end" and done is None and due > sc["ticks_total"]


def random_log_writes(rng, sc):
    """Random log writes valid by the log rule, at most LOG_PENDING_MAX waiting at once, no write during the last
    tick: [(tick, bytes, outcome, done)] sorted by tick."""
    lat, total = log_latency(sc), sc["ticks_total"]
    writes, waiting = [], []
    for k in range(total):
        waiting = [w for w in waiting if w > k]
        for _ in range(rng.choice([0, 0, 0, 0, 1, 1, 2, 5])):
            if len(waiting) >= LOG_PENDING_MAX:
                break
            due = k + lat
            kinds = ["replied", "replied", "lost"] if due <= total else ["end"]
            if lat >= 1:
                kinds += ["unblocked", "closed"]
            o = rng.choice(kinds)
            if o in ("replied", "lost"):
                done, free_at = due, due
            elif o == "end":
                done, free_at = None, total + 1
            else:
                done = rng.randint(k, min(due - 1, total - 1))
                free_at = done + 1   # the replay frees it after that tick's own entries
            writes.append((k, rng.choice([1, LOG_MAX_BYTES, rng.randint(1, LOG_MAX_BYTES)]), o, done))
            if free_at > k:
                waiting.append(free_at)
    return writes


def log_write_line(w):
    tick, nbytes, outcome, done = w
    return "LOG %d %d %s %s" % (tick, nbytes, outcome, "none" if done is None else done)


def to_t02_form(lines):
    """A T-03a section's lines in the T-02 form (docs/trace-format.md): the SCENARIO line without log_latency_ticks,
    no FAULT F1/F5 lines, SUMMARY without log= and fault=. Refuses (AssertionError) a section the T-02 form cannot
    hold: a LOG or FAULT F2/F3 line, a log latency other than 0, or SUMMARY counts that disagree."""
    out, nfault = [], 0
    for l in lines:
        if l.startswith("LOG ") or (l.startswith("FAULT ") and l.split()[2] in ("F2", "F3")):
            raise AssertionError("a T-03a line the T-02 form has no place for: %r" % l)
        if l.startswith("FAULT "):
            nfault += 1
            continue
        if l.startswith("SCENARIO "):
            assert " log_latency_ticks=0 " in l, l
            l = l.replace(" log_latency_ticks=0 ", " ", 1)
            if " f4_at_tick=none " in l:   # a T-03b section carries it; a T-03a section does not. The T-02 form has neither
                l = l.replace(" f4_at_tick=none ", " ", 1)
        if l.startswith("SUMMARY "):
            toks = l.split()
            assert toks[6] == "log=0" and toks[7] == "fault=%d" % nfault, (toks, nfault)
            l = " ".join(toks[:6] + toks[8:])
        out.append(l)
    return out


DEV_PREFIX = "/dev/sim"   # T-07 (R326 item 3): the one prefix simd attaches its devices under


def contract_version(sc):
    """T-07: a scenario's contract version (absent: 4)."""
    return sc.get("contract_version", 4)


def launch_line(sc):
    """T-07 (D8.7 (a), R326 item 3): the new form's LAUNCH line."""
    return "LAUNCH prefix=%s contract=%d plant=1d" % (DEV_PREFIX, contract_version(sc))


def cycle_ticks(sc):
    """T-07 (D8.3 (a)): the ticks of a complete new-form section's CYCLE lines, one per TRACE line, in order."""
    return list(range(sc["ticks_total"] + 1))


def to_committed_form(lines):
    """T-07: a new-form section's lines without its LAUNCH and CYCLE lines (each line's first word decides); T-11b
    (docs/trace-format.md, "REJECT and the allowance records"; spec D8.5 (a), D8.6 (a)): and without its REJECT lines
    and SUMMARY's reject_total field."""
    return [" ".join(t for t in l.split(" ") if not t.startswith("reject_total=")) if l.startswith("SUMMARY ") else l
            for l in lines if l.split(" ", 1)[0] not in ("LAUNCH", "CYCLE", "REJECT")]


def next_velocity(v, t, dv_acc, dv_brk):
    """docs/scenario-format.md, "Velocity"."""
    if v == t:
        return v
    if v > 0 and t < v:
        return max(v - dv_brk, max(t, 0))
    if v < 0 and t > v:
        return min(v + dv_brk, min(t, 0))
    if t > v:
        return min(v + dv_acc, t)
    return max(v - dv_acc, t)


# --- T-15: the 2D plant (docs/scenario-format.md, "The 2D plant (new in v5)") ---
Q30 = 1 << 30                  # 1.0 in Q30
TURN = 1 << 32                 # binary-angle units per turn
HALF_PI_Q30 = 1686629713       # pi/2 x 2^30, rounded to the nearest integer
TURN_PER_MRAD_Q32 = 683565     # binary-angle units per milliradian
SIM_MOTOR_WMAX = 2000          # mrad/s: a 2D-form run's yaw limit (a 1D-form run's is 0)
ROBOT_HALF_UM = 250 * 1000     # SIM_ROBOT_WIDTH_MM = 500 (spec D1.2): H
BEAMS = 33
CENTRE_BEAM = 16
BEAM_STEP = 1 << 25            # (i - 16) x 2^25 units: beam i's bearing from the heading
YAW_ACCEL_STANDARD = 4000      # mrad/s^2 (spec D1.11's standard value)
KEYS2D = ("robot_start_y_mm", "robot_heading_mdeg", "person_y_mm", "person_radius_mm", "yaw_accel_mrad_s2",
          "obstacle", "goal")


def is_2d(sc):
    """A scenario with any 2D key is a 2D file (spec D7.1)."""
    return any(k in sc for k in KEYS2D)


def tdiv(a, b):
    """The quotient rounded toward zero (b > 0)."""
    q = abs(a) // b
    return q if a >= 0 else -q


def ceil_div(a, b):
    """ceil(a / b) for a >= 0, b > 0."""
    return (a + b - 1) // b


def isqrt(n):
    """The largest r with r x r <= n (n >= 0)."""
    if n < 0:
        raise ValueError("isqrt of a negative number")
    if n == 0:
        return 0
    x = 1 << ((n.bit_length() + 1) // 2)
    while True:
        y = (x + n // x) // 2
        if y >= x:
            return x
        x = y


def _m(a, b):
    """m(a, b) = floor(a x b / 2^30), operands >= 0."""
    return (a * b) >> 30


def _sin_poly(t):
    t2 = _m(t, t)
    h = Q30 - t2 // 72
    h = Q30 - _m(t2, h) // 42
    h = Q30 - _m(t2, h) // 20
    h = Q30 - _m(t2, h) // 6
    return _m(t, h)


def _cos_poly(t):
    t2 = _m(t, t)
    h = Q30 - t2 // 90
    h = Q30 - _m(t2, h) // 56
    h = Q30 - _m(t2, h) // 30
    h = Q30 - _m(t2, h) // 12
    return Q30 - _m(t2, h) // 2


_SIN_COS = {}


def sin_cos(theta):
    """(sin theta, cos theta) in Q30 for a binary angle theta (any integer, taken modulo 2^32)."""
    theta %= TURN
    got = _SIN_COS.get(theta)
    if got is not None:
        return got
    q, u = theta >> 30, theta & (Q30 - 1)
    if u < (1 << 29):
        t = (u * HALF_PI_Q30) >> 30
        s, c = _sin_poly(t), _cos_poly(t)
    else:
        t = ((Q30 - u) * HALF_PI_Q30) >> 30
        s, c = _cos_poly(t), _sin_poly(t)
    got = ((s, c), (c, -s), (-s, -c), (-c, s))[q]
    if len(_SIN_COS) >= 65536:
        _SIN_COS.clear()
    _SIN_COS[theta] = got
    return got


def heading_from_mdeg(mdeg):
    """theta_0 = trunc(mdeg x 2^32 / 360000), mdeg >= 0 (spec D7.1)."""
    assert mdeg >= 0, mdeg
    return (mdeg << 32) // 360000


def yaw_units(c_mrad):
    """W(c): a yaw-rate command in mrad/s as binary-angle units per second, toward zero to a multiple of 200."""
    return 200 * tdiv(c_mrad * TURN_PER_MRAD_Q32, 200)


def yaw_step(a_mrad_s2):
    """dw: the per-tick yaw step for yaw_accel_mrad_s2, toward zero to a multiple of 200."""
    return 200 * ((a_mrad_s2 * TURN_PER_MRAD_Q32) // 20000)


def mid_heading(theta, w):
    """phi = theta + w / 200 (mod 2^32): the heading at the middle of a step (w is a multiple of 200)."""
    return (theta + w // 200) % TURN


def next_heading(theta, w):
    """theta_k = theta_(k-1) + w_k / 100 (mod 2^32)."""
    return (theta + w // 100) % TURN


def move(x, y, phi, v):
    """The position step: d = v / 100 (exact), x + tdiv(d x cos phi, 2^30), y + tdiv(d x sin phi, 2^30)."""
    d = v // 100
    s, c = sin_cos(phi)
    return x + tdiv(d * c, Q30), y + tdiv(d * s, Q30)


def frame(px, py, x, y, s, c):
    """The point (px, py) seen from the pose (x, y) with (sin, cos) = (s, c): (ahead, left), rounded toward zero."""
    dx, dy = px - x, py - y
    return tdiv(dx * c + dy * s, Q30), tdiv(dy * c - dx * s, Q30)


def person_meets(a, b, r, half=None):
    """Does the footprint (-L <= a <= 0, |b| <= H) meet a circle of radius r centred at (a, b) of its frame?"""
    h = ROBOT_HALF_UM if half is None else half
    ea = a if a > 0 else (-ROBOT_UM - a if a < -ROBOT_UM else 0)
    eb = abs(b) - h if abs(b) > h else 0
    return ea <= r and eb <= r and ea * ea + eb * eb <= r * r


def polygon_meets(ab, half=None):
    """Does the footprint meet the convex polygon whose vertices, in its frame, are ab? (separating axes)"""
    h = ROBOT_HALF_UM if half is None else half
    big = ROBOT_UM
    a_s, b_s = [a for a, _ in ab], [b for _, b in ab]
    if max(a_s) < -big or min(a_s) > 0 or max(b_s) < -h or min(b_s) > h:
        return False
    corners = ((-big, -h), (-big, h), (0, -h), (0, h))
    n = len(ab)
    for j in range(n):
        (a0, b0), (a1, b1) = ab[j], ab[(j + 1) % n]
        na, nb = b1 - b0, a0 - a1
        vd = [a * na + b * nb for a, b in ab]
        kd = [a * na + b * nb for a, b in corners]
        if max(kd) < min(vd) or min(kd) > max(vd):
            return False
    return True


def person_range(fx, fy, s, c, px, py, r):
    """A beam from (fx, fy) along (s, c) against the person: the range in mm, or None when it misses."""
    dx, dy = px - fx, py - fy
    p = dx * c + dy * s
    q = dy * c - dx * s
    if abs(q) > r * Q30:
        return None
    qu = tdiv(q, Q30)
    g = isqrt(r * r - qu * qu)
    pu = tdiv(p, Q30)
    if pu + g < 0:
        return None
    return ceil_div(max(pu - g, 0), 1000)


def polygon_range(fx, fy, s, c, verts):
    """A beam from (fx, fy) along (s, c) against a polygon (vertices in um): the range in mm, or None."""
    uw = [frame(vx, vy, fx, fy, s, c) for vx, vy in verts]
    best = None
    n = len(uw)
    for j in range(n):
        (u0, w0), (u1, w1) = uw[j], uw[(j + 1) % n]
        if not min(w0, w1) <= 0 <= max(w0, w1):
            continue
        if w0 == w1:                                  # both 0: the edge lies on the beam's line
            if max(u0, u1) < 0:
                continue
            got = ceil_div(max(min(u0, u1), 0), 1000)
        else:
            num, den = u0 * w1 - u1 * w0, w1 - w0
            if den < 0:
                num, den = -num, -den
            if num < 0:
                continue
            got = ceil_div(num, den * 1000)
        best = got if best is None else min(best, got)
    return best


def beam_range(fx, fy, beta, person, polys):
    """One beam's true range in mm: the nearest hit of the person (px, py, r), or None, and of each polygon; at most
    10000, and 10000 when nothing is hit."""
    s, c = sin_cos(beta)
    best = LIDAR_MAX_MM
    if person is not None:
        got = person_range(fx, fy, s, c, *person)
        if got is not None:
            best = min(best, got)
    for verts in polys:
        got = polygon_range(fx, fy, s, c, verts)
        if got is not None:
            best = min(best, got)
    return best


def footprint_meets(x, y, theta, person, polys):
    """The obstacles the footprint at (x, y, theta) meets: "person" first (person = (px, py, r), or None when it is
    not present), then each polygon's id (1, 2, ... in order; vertices in um)."""
    s, c = sin_cos(theta)
    out = []
    if person is not None:
        a, b = frame(person[0], person[1], x, y, s, c)
        if person_meets(a, b, person[2]):
            out.append("person")
    for i, verts in enumerate(polys, 1):
        if polygon_meets([frame(vx, vy, x, y, s, c) for vx, vy in verts]):
            out.append(i)
    return out


def true_scan(x, y, theta, person, polys, which=None, met=None):
    """The true scan at the pose (x, y, theta): a tuple of 33 ranges in mm (None for a beam not in which; which None:
    every beam). Every beam is 0 while the footprint meets an obstacle (met: footprint_meets's list, or None to work
    it out)."""
    if met is None:
        met = footprint_meets(x, y, theta, person, polys)
    scan = [None] * BEAMS
    for i in (range(BEAMS) if which is None else which):
        scan[i] = 0 if met else beam_range(x, y, (theta + (i - CENTRE_BEAM) * BEAM_STEP) % TURN, person, polys)
    return tuple(scan)


class Motor:
    """The motor's state as far as the trace sees it (docs/device-contract.md). T-15: cmd_w (mrad/s) and the run's
    yaw limit; reason() names the first check a command fails, in the contract's order (EXPIRED, VELOCITY, YAW, SEQ;
    the byte checks SIZE, MAGIC and VERSION have no place in this model), or NOWRITER (no writer: not a reason)."""

    def __init__(self, yaw_limit=0):
        self.state, self.cmd, self.writer, self.seq, self.accept_tick = "IDLE", 0, False, 0, 0
        self.cmd_w, self.yaw_limit = 0, yaw_limit

    def open(self):
        if self.writer:
            return False
        self.writer, self.cmd, self.seq, self.accept_tick, self.state = True, 0, 0, 0, "IDLE"
        self.cmd_w = 0
        return True

    def close(self):
        if not self.writer:
            return False
        self.writer, self.cmd, self.state = False, 0, "DISCONNECTED"
        self.cmd_w = 0
        return True

    def reason(self, seq, v, w=0):
        if not self.writer:
            return "NOWRITER"
        if self.state == "EXPIRED":
            return "EXPIRED"
        if abs(v) > VMAX:
            return "VELOCITY"
        if abs(w) > self.yaw_limit:
            return "YAW"
        if seq <= self.seq:
            return "SEQ"
        return None

    def accept(self, tick, seq, v, w=0):
        if self.reason(seq, v, w) is not None:
            return False
        self.cmd, self.cmd_w, self.seq, self.accept_tick, self.state = v, w, seq, tick, "OK"
        return True

    def lease(self, tick):
        if self.state == "OK" and tick - self.accept_tick >= LEASE_TICKS:
            self.state, self.cmd, self.cmd_w = "EXPIRED", 0, 0


def in_footprint(x, p):
    """The person at p is inside the robot's footprint [x - 600 mm, x], both edges included (scenario-format.md)."""
    return x - ROBOT_UM <= p <= x


def true_range_mm(present, x, p):
    """The true range: ahead (p >= x) rounded up to whole mm (R33h); 0 inside the footprint; otherwise the maximum."""
    if present and p >= x:
        return min((p - x + 999) // 1000, LIDAR_MAX_MM)
    if present and x - ROBOT_UM <= p < x:
        return 0
    return LIDAR_MAX_MM


class Run:
    """One run, tick by tick. rows[k] = (tick, x_um, v_um_s, cmd_mm_s, state, range_true_mm, range_rep_mm,
    rep_tick, rep_valid, person, contact): the TRACE fields without wall_ns. T-15: rows2d[k] = (y_um, heading, w,
    cmd_w_mrad_s, goal, the 33 reported beams or None); contacts, goal_tick, scans, mid (module docstring)."""

    def __init__(self, sc, full_scan=None):
        self.sc, self.m = sc, Motor(SIM_MOTOR_WMAX if is_2d(sc) else 0)
        self.x, self.v, self.p = sc["robot_start_mm"] * 1000, 0, sc["person_x_mm"] * 1000
        self.y, self.theta, self.w = sc.get("robot_start_y_mm", 0) * 1000, heading_from_mdeg(
            sc.get("robot_heading_mdeg", 0)), 0
        self.dw = yaw_step(sc.get("yaw_accel_mrad_s2", YAW_ACCEL_STANDARD))
        self.py, self.pr = sc.get("person_y_mm", 0) * 1000, sc.get("person_radius_mm", 0) * 1000
        self.polys = [[(vx * 1000, vy * 1000) for vx, vy in o] for o in sc.get("obstacle", [])]
        self.goal = sc.get("goal")
        self.full = is_2d(sc) if full_scan is None else full_scan
        self.contact, self.rows, self.events, self.tick = None, [], [], 0
        self.contacts, self.met_ids, self.goal_tick = [], set(), None
        self.rows2d, self.scans, self.reported, self.mid = [], [], [], [None]
        self.sample()

    def present(self, k):
        a = self.sc["person_appear_tick"]
        return a is not None and k >= a

    def true_range(self, present):
        return true_range_mm(present, self.x, self.p)

    def in_goal(self):
        x1, y1, x2, y2 = self.goal
        return x1 * 1000 <= self.x <= x2 * 1000 and y1 * 1000 <= self.y <= y2 * 1000

    def lidar_lat(self, k):
        """T-11b: tick k's lidar latency: lidar_latency_ticks, or in an allowance run the applied age L_k (the
        ages so far kept in age_chain, one per tick)."""
        if not is_allow(self.sc):
            return self.sc["lidar_latency_ticks"]
        chain = self.__dict__.setdefault("age_chain", [])
        chain.append(applied_age(self.sc, k, chain[-1] if chain else None))
        return chain[-1]

    def sample(self):
        k, pres, lat = self.tick, self.present(self.tick), self.lidar_lat(self.tick)
        person = (self.p, self.py, self.pr) if pres else None
        met = footprint_meets(self.x, self.y, self.theta, person, self.polys)
        for o in met:
            if o not in self.met_ids:                 # every obstacle's first contact, also after the latch
                self.met_ids.add(o)
                self.contacts.append((k, o))
                if self.contact is None:
                    self.contact = k                  # TRACE k keeps the v that moved it (R33g)
        if self.goal is not None and self.goal_tick is None and self.in_goal():
            self.goal_tick = k
        scan = true_scan(self.x, self.y, self.theta, person, self.polys, None if self.full else (CENTRE_BEAM,), met)
        self.scans.append(scan)
        if k >= lat:
            rep = (self.scans[k - lat], k - lat, 1)   # the true scan of tick k - L (lat 0: this tick's own)
        else:
            rep = (tuple(None if r is None else LIDAR_MAX_MM for r in scan), 0, 0)   # invalid (R33h)
        if f6_on(self.sc, k):                         # T-07: the scan of tick f6_at_tick - 1 repeats, all of it
            rep = self.reported[self.sc["f6_at_tick"] - 1]
        self.reported.append(rep)
        self.rows.append((k, self.x, self.v, self.m.cmd, self.m.state, scan[CENTRE_BEAM], rep[0][CENTRE_BEAM],
                          rep[1], rep[2], int(pres), int(self.contact is not None)))
        self.rows2d.append((self.y, self.theta, self.w, self.m.cmd_w, int(self.goal_tick is not None),
                            rep[0] if self.full else None))

    def step(self):
        self.tick += 1
        k = self.tick
        self.m.lease(k)
        ok = self.m.state == "OK"
        target = self.m.cmd * 1000 if ok else 0
        wtarget = yaw_units(self.m.cmd_w) if ok else 0
        if self.contact is not None:             # stopped from the step after the contact tick (R33g)
            self.v, self.w = 0, 0
            self.mid.append(self.theta)
        else:
            self.v = next_velocity(self.v, target, self.sc["accel_mm_s2"] * 10, self.sc["brake_mm_s2"] * 10)
            assert self.v % 100 == 0, self.v
            self.w = next_velocity(self.w, wtarget, self.dw, self.dw)
            assert self.w % 200 == 0, self.w
            phi = mid_heading(self.theta, self.w)
            self.mid.append(phi)
            self.x, self.y = move(self.x, self.y, phi, self.v)
            self.theta = next_heading(self.theta, self.w)
        self.sample()

    def apply(self, entry):
        """entry: ("open",) / ("close",) / ("accept", seq, v) or ("accept", seq, v, w), applied during the current
        tick. False if refused."""
        ok = {"open": self.m.open, "close": self.m.close}[entry[0]]() if entry[0] != "accept" \
            else self.m.accept(self.tick, *entry[1:])
        if ok:
            self.events.append((self.tick,) + tuple(entry))
        return ok


def run(sc, log):
    """log: [(tick, "open"|"close"|"accept", ...)] in file order. Returns the Run."""
    r = Run(sc)
    i = 0
    while True:
        while i < len(log) and log[i][0] == r.tick:
            assert r.apply(log[i][1:]), "model refuses log entry %r" % (log[i],)
            i += 1
        if r.tick == sc["ticks_total"]:
            break
        r.step()
    assert i == len(log), "log entries after the last tick"
    return r


def log_text(events):
    out = []
    for e in events:
        if e[1] == "accept":
            out.append("ACCEPT %d %d %d" % (e[0], e[2], e[3]))
        else:
            out.append("WRITER %d %s" % (e[0], e[1]))
    return "".join(l + "\n" for l in out)


def random_case(rng, contact_prone=False):
    """A random valid scenario and accept log (valid by this model's rules). contact_prone puts the person a little
    ahead of the robot, early, and makes most commands drive forward."""
    ticks = rng.randint(1, 400)
    sc = {"name": "rand", "ticks_total": ticks, "robot_start_mm": rng.randint(0, 100000),
          "person_x_mm": rng.randint(0, 100000),
          "person_appear_tick": rng.choice([None, rng.randint(0, ticks)]),
          "lidar_latency_ticks": rng.choice([0, 1, 2, 3, rng.randint(0, 50)]),
          "accel_mm_s2": rng.choice([1000, 10, 20000, rng.randint(1, 2000) * 10]),
          "brake_mm_s2": rng.choice([2000, 10, 20000, rng.randint(1, 2000) * 10])}
    if rng.random() < 0.3:   # put the person within reach
        sc["person_x_mm"] = min(100000, sc["robot_start_mm"] + rng.randint(-800, 3000))
        sc["person_x_mm"] = max(0, sc["person_x_mm"])
    if contact_prone:   # long enough runs, real accelerations, the person within about a metre
        ticks = sc["ticks_total"] = rng.randint(150, 400)
        sc["accel_mm_s2"] = rng.choice([1000, 2000, rng.randint(50, 2000) * 10])
        sc["robot_start_mm"] = rng.randint(0, 90000)
        sc["person_x_mm"] = sc["robot_start_mm"] + rng.randint(50, 1200)
        sc["person_appear_tick"] = rng.randint(0, ticks // 3)
    r = Run(sc)
    log = []
    while r.tick < ticks:
        for _ in range(rng.choice([0, 0, 0, 1, 1, 2, 3])):
            m = r.m
            if not m.writer:
                choice = ("open",)
            elif m.state == "EXPIRED":
                choice = ("close",) if rng.random() < 0.5 else None
            elif rng.random() < (0.01 if contact_prone else 0.05):
                choice = ("close",)
            else:
                choice = ("accept", m.seq + rng.choice([1, 1, 1, 2, 1000]),
                          rng.choice([0, 2000, -2000, rng.randint(-2000, 2000), rng.randint(0, 2000)])
                          if not contact_prone else rng.choice([2000, 1000, rng.randint(-200, 2000)]))
            if choice and r.apply(choice):
                log.append((r.tick,) + choice)
        if rng.random() < (0.02 if contact_prone else 0.15):   # idle stretch so leases run out
            for _ in range(rng.randint(1, 15)):
                if r.tick < ticks:
                    r.step()
        elif r.tick < ticks:
            r.step()
    return sc, log


def rng_for(seed):
    return random.Random(seed)


# ---- T-17 (R361, R362): the 2D grammar and the 2D record forms ----------------------------------------------------
# Written from docs/scenario-format.md, "Keys new in v5" (T-17's paragraph on the 2D keys), and docs/trace-format.md,
# "The 2D form", as R362 rules them; not from C. Integers only (T-15 A7). The model's limits above hold here too: the
# 1D keys' values are assumed well-formed (their refusal rules are tested against the C parser directly), so
# scenario_check judges the line rules, the 2D keys' checks, the missing 1D keys, OR8 and missing_goal, in the
# documents' order. section_lines prints a live section in the T-07 form, its five 2D line kinds in their 2D form.

POS_MAX_MM = 100000                # D1.4: robot_start_y_mm, person_y_mm, and every obstacle and goal number
HEADING_MAX_MDEG = 359999          # R362 item 1 (Q-L1)
RADIUS_MAX_MM = 1000               # D1.12
YAW_ACCEL_MIN, YAW_ACCEL_MAX = 100, 20000   # D1.11, a multiple of 100
OBSTACLES_MAX = 16                 # D1.12, D7.7
LINE_MAX = 120                     # "File format": a line is at most 120 characters
CONSTANTS = "robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10"
CONSTANTS_2D = "robot_width_mm=500 wmax_mrad_s=2000"   # R362 item 2 (Q-L2): after lease_ticks, on 2D lines only
OR8_KEYS = ("f6_at_tick", "f6_variant", "f6_ticks", "f7_at_tick", "f7_ticks", "f7_priority", "f7_threads",
            "f8_at_tick") + KEYS2D   # OR8's keys, in the documents' order (the table, then T-17's list)
DEFAULTS_2D = {"robot_start_y_mm": 0, "robot_heading_mdeg": 0, "person_y_mm": 0, "person_radius_mm": 0,
               "yaw_accel_mrad_s2": YAW_ACCEL_STANDARD}
MASK = "*"   # a wall-side field the section comparison leaves out (docs/evidence/T-17/plan.md section 6.2)


def number(text, most):
    """A number of "File format" (decimal, no sign, no leading zeros) of at most `most`, or None."""
    if not text or len(text) > 10 or any(ch not in "0123456789" for ch in text) or (text[0] == "0" and len(text) > 1):
        return None
    n = int(text)
    return n if n <= most else None


def numbers(text, most):
    """Numbers of at most `most`, one comma between each two and nothing else, as a list, or None."""
    out = [number(t, most) for t in text.split(",")]
    return None if any(n is None for n in out) else out


def turn_test(verts):
    """The turn test of "Keys new in v5": None when every cross(j, i) is above 0 (convex, counter-clockwise),
    "obstacle_clockwise" when every one is below 0, else "obstacle_not_convex". verts: [(x_mm, y_mm), ...]."""
    n, signs = len(verts), set()
    for j in range(n):
        (xa, ya), (xb, yb) = verts[j], verts[(j + 1) % n]
        for i in range(n):
            if i != j and i != (j + 1) % n:
                c = (xb - xa) * (verts[i][1] - ya) - (yb - ya) * (verts[i][0] - xa)
                signs.add(1 if c > 0 else -1 if c < 0 else 0)
    if signs == {1}:
        return None
    return "obstacle_clockwise" if signs == {-1} else "obstacle_not_convex"


def check_2d_value(key, value, n_obstacles):
    """The reason word a 2D key's line is refused for when it is read, or None (n_obstacles: those read before)."""
    if key in ("robot_start_y_mm", "person_y_mm"):
        return None if number(value, POS_MAX_MM) is not None else "position_out_of_range"
    if key == "robot_heading_mdeg":
        return None if number(value, HEADING_MAX_MDEG) is not None else "heading_out_of_range"
    if key == "person_radius_mm":
        return None if number(value, RADIUS_MAX_MM) is not None else "radius_out_of_range"
    if key == "yaw_accel_mrad_s2":
        a = number(value, YAW_ACCEL_MAX)
        return None if a is not None and a >= YAW_ACCEL_MIN and a % 100 == 0 else "yaw_accel_out_of_range"
    if key == "obstacle":
        if n_obstacles >= OBSTACLES_MAX:
            return "too_many_obstacles"
        ns = numbers(value, POS_MAX_MM)
        if ns is None or not 6 <= len(ns) <= 12 or len(ns) % 2 != 0:
            return "obstacle_out_of_range"
        return turn_test([(ns[i], ns[i + 1]) for i in range(0, len(ns), 2)])
    ns = numbers(value, POS_MAX_MM)   # goal
    if ns is None or len(ns) != 4:
        return "goal_out_of_range"
    return None if ns[0] < ns[2] and ns[1] < ns[3] else "goal_out_of_order"


def scenario_check(text):
    """None when the file is taken, else (line, word): the line (1-based; None for a check after the last line) and
    the refusal's reason word, or for a refusal the documents give no word a class word: carriage_return,
    not_printable, too_long, space, not_key_value, unknown_key, duplicate_key, missing_key. The checks before the
    lines (an empty file, its size, the final newline) are left to C, as the 1D keys' values are."""
    known = set(KEYS) | set(OPTIONAL) | set(KEYS2D)
    known |= set(ALLOW_KEYS)   # T-11b
    first, values, n_obstacles = {}, {}, 0
    overrides = {"log_delay": [], "lidar_age": []}   # T-11b: (index, value, line) in file order
    for no, l in enumerate(text.split("\n")[:-1], 1):
        for ch in l:
            if ch == "\r":
                return (no, "carriage_return")
            if not " " <= ch <= "~":
                return (no, "not_printable")
        if len(l) > LINE_MAX:
            return (no, "too_long")
        if l == "" or l.startswith("#"):
            continue
        if " " in l:
            return (no, "space")
        if "=" not in l:
            return (no, "not_key_value")
        k, v = l.split("=", 1)
        if k not in known:
            return (no, "unknown_key")
        if k in ALLOW_KEYS:   # T-11b: "Allowance keys", read as its lines say
            word = allow_line(k, v, no, first, values, overrides)
            if word is not None:
                return (no, word)
            continue
        if k in first and k != "obstacle":
            return (no, "duplicate_key")
        first.setdefault(k, no)
        values[k] = v
        if k in KEYS2D:
            word = check_2d_value(k, v, n_obstacles)
            if word is not None:
                return (no, word)
            n_obstacles += k == "obstacle"
    allow = any(k in first for k in ALLOW_KEYS)   # T-11b: an allowance file needs no lidar_latency_ticks
    for k in KEYS:
        if k not in first and not (allow and k == "lidar_latency_ticks"):
            return (None, "missing_key")
    if values.get("contract_version") != "5":
        for k in OR8_KEYS:
            if k in first:
                return (first[k], "v5_key_in_v4_file")
        for k in ALLOW_KEYS:   # T-11b: OR8, after the older keys
            if k in first:
                return (first[k], "v5_key_in_v4_file")
    if any(k in first for k in KEYS2D) and "goal" not in first:
        return (None, "missing_goal")
    if allow:   # T-11b: after every older check
        return allow_check(first, values, overrides)
    return None


def scenario_text_2d(sc):
    """T-17: a 2D scenario dict as a file: scenario_text's keys, then the 2D keys sc holds, in D7.1's order (one
    obstacle line per obstacle, in id order). A key sc leaves out takes its default in simd."""
    out = scenario_text(sc)
    for k in KEYS2D:
        if k == "obstacle":
            for poly in sc.get("obstacle", []):
                out += "obstacle=%s\n" % ",".join("%d,%d" % v for v in poly)
        elif k == "goal" and sc.get("goal") is not None:
            out += "goal=%d,%d,%d,%d\n" % tuple(sc["goal"])
        elif k in sc and k != "goal":
            out += "%s=%d\n" % (k, sc[k])
    return out


def keys_text(sc):
    """The SCENARIO line's keys and constants as simd prints them, in the 1D form or, for a 2D file, the 2D form
    (docs/trace-format.md, "The 2D form"; the 2D keys' defaults printed when the file leaves them out)."""
    def opt(v):
        return "none" if v is None else "%s" % v
    out = ("name=%s ticks_total=%d robot_start_mm=%d person_x_mm=%d person_appear_tick=%s lidar_latency_ticks=%d "
           "accel_mm_s2=%d brake_mm_s2=%d log_latency_ticks=%d f4_at_tick=%s" % (
               sc["name"], sc["ticks_total"], sc["robot_start_mm"], sc["person_x_mm"], opt(sc["person_appear_tick"]),
               sc["lidar_latency_ticks"], sc["accel_mm_s2"], sc["brake_mm_s2"], log_latency(sc),
               opt(sc.get("f4_at_tick"))))
    if contract_version(sc) == 5:
        out += " contract_version=5"
        if "f6_at_tick" in sc:
            out += " f6_at_tick=%d f6_variant=%s f6_ticks=%s" % (sc["f6_at_tick"], sc["f6_variant"], opt(sc["f6_ticks"]))
        if "f7_at_tick" in sc:
            out += " f7_at_tick=%d f7_ticks=%s f7_priority=%d f7_threads=%d" % (
                sc["f7_at_tick"], opt(sc["f7_ticks"]), sc["f7_priority"], sc["f7_threads"])
        if "f8_at_tick" in sc:
            out += " f8_at_tick=%d" % sc["f8_at_tick"]
    two = is_2d(sc)
    if two:
        out += " plant=2d" + "".join(" %s=%d" % (k, sc.get(k, DEFAULTS_2D[k])) for k in KEYS2D[:5])
        out += "".join(" obstacle=" + ",".join("%d,%d" % v for v in poly) for poly in sc.get("obstacle", []))
        out += " goal=%d,%d,%d,%d" % tuple(sc["goal"])
    return out + " " + CONSTANTS + (" " + CONSTANTS_2D if two else "")


def fault_line(tick, fault, pgid, sent):
    """An armed fault's FAULT line (F2, F3 or F8; docs/trace-format.md)."""
    return "FAULT %d %s signal=%s pgid=%d sent=%d" % (tick, fault, "SIGSTOP" if fault == "F3" else "SIGKILL", pgid,
                                                       sent)


def section_lines(sc, entries, sha, name, label=None):
    """T-17: the section simd prints for a live run of sc in the T-07 form, a 2D file's in its 2D forms. entries:
    (tick, "open"), (tick, "close"), (tick, "accept", seq, v, w) and (tick, "fault", "F2"|"F3"|"F8", pgid, sent), in
    tick order, each applied during its tick after the tick's rules (as run does); a refused open, close or accept
    leaves no line, an armed fault always its FAULT line. In a tick: TRACE, CYCLE, the CONTACT lines, the scenario's
    FAULT lines, then the entries' lines in entry order. The wall-side fields are MASK (TRACE's wall_ns, CYCLE's three
    times, SUMMARY's max_lateness_ns), and a run under a fake clock has no STALL line. Returns (lines, the Run)."""
    two, r = is_2d(sc), Run(sc)
    sec = "simd" if not label else "simd." + label
    own = {}
    i = 0
    while True:
        while i < len(entries) and entries[i][0] == r.tick:
            e, i = entries[i], i + 1
            if e[1] == "fault":
                own.setdefault(r.tick, []).append(fault_line(r.tick, e[2], e[3], e[4]))
            elif r.apply(e[1:]):
                if e[1] == "accept":
                    line = "ACCEPT %d %d %d" % (r.tick, e[2], e[3]) + (" %d" % e[4] if two else "")
                else:
                    line = "WRITER %d %s" % (r.tick, e[1])
                own.setdefault(r.tick, []).append(line)
        if r.tick == sc["ticks_total"]:
            break
        r.step()
    assert i == len(entries), "entries after the last tick"
    faults = {}
    for t, l in scenario_faults(sc):
        faults.setdefault(t, []).append(l)
    lines = ["=== CRASHLAB BEGIN " + sec, "SCENARIO sha256=%s file=%s %s mode=live" % (sha, name, keys_text(sc)),
             "LAUNCH prefix=%s contract=%d plant=%s" % (DEV_PREFIX, contract_version(sc), "2d" if two else "1d")]
    count = {"ACCEPT": 0, "WRITER": 0, "FAULT": 0}
    for k in range(sc["ticks_total"] + 1):
        row = r.rows[k]
        trace = "TRACE %d %d %d %d %s %d %d %d %d %d %d" % row
        if two:
            y, theta, w, cmd_w, goal, beams = r.rows2d[k]
            trace += " %d %d %d %d %d %s" % (y, theta, w, cmd_w, goal, " ".join("%d" % b for b in beams))
        lines.append(trace + " " + MASK)
        lines.append("CYCLE %d deadline_ns=%s wall_ns=%s done_ns=%s msgs=0" % (k, MASK, MASK, MASK))
        if two:
            lines.extend("CONTACT %d with=%s x_um=%d y_um=%d heading=%d" % (k, o, row[1], r.rows2d[k][0],
                                                                          r.rows2d[k][1])
                         for t, o in r.contacts if t == k)
        elif r.contact == k:
            lines.append("CONTACT %d %d %d" % (k, row[1], r.p))
        for l in faults.get(k, []) + own.get(k, []):
            lines.append(l)
            count[l.split(" ", 1)[0]] += 1
    lines.append("SUMMARY ticks=%d trace=%d accept=%d writer=%d stall=0 log=0 fault=%d contact=%s max_lateness_ns=%s "
                 "reject_total=0 lost=0 complete=1" % (sc["ticks_total"], sc["ticks_total"] + 1, count["ACCEPT"],
                                                       count["WRITER"], count["FAULT"],
                                                       "none" if r.contact is None else r.contact, MASK))
    lines.append("=== CRASHLAB END %s rc=0" % sec)
    return lines, r


def mask_line(line):
    """A printed line with its wall-side fields replaced by MASK, as section_lines prints them (a field that is not
    where the form puts it is left as it is, so the comparison shows it)."""
    t = line.split(" ")
    if t[0] == "TRACE":
        t[-1] = MASK
    elif t[0] == "CYCLE" and len(t) == 6:
        for j, key in ((2, "deadline_ns="), (3, "wall_ns="), (4, "done_ns=")):
            if t[j].startswith(key):
                t[j] = key + MASK
    elif t[0] == "SUMMARY":
        t = ["max_lateness_ns=" + MASK if x.startswith("max_lateness_ns=") else x for x in t]
    return " ".join(t)


# T-11b (R373, R374): the allowance keys of docs/scenario-format.md, "Allowance keys", as that section states their
# grammar and its order; written from the document, not from C (R373 item 3). scenario_check calls allow_line for each
# allowance key's line and allow_check after every older check.

ALLOW_KEYS = ("seed", "log_delay_min", "log_delay_max", "log_delay", "lidar_age_min", "lidar_age_max", "lidar_age")
SEED_MAX = 999999999               # the table: seed 0 .. 999999999
LOG_DELAY_MAX = 100                # the table: log_delay_min, log_delay_max and an override's ticks, 0 .. 100
LIDAR_AGE_MAX = 50                 # the table: lidar_age_min, lidar_age_max and an override's age, 0 .. 50
INDEX_MAX = 999999999              # the table: n 1 .. 999999999; a tick is a number (its bound comes after)
OVERRIDES_MAX = 256                # "Repeats": each override key at most 256 times


def allow_line(k, v, no, first, values, overrides):
    """The word an allowance key's line is refused for when it is read, or None (and the line is kept): a second line
    of a key that does not repeat is any key's duplicate; an override line is checked for the 257th, then its form and
    ranges, then a repeated n or tick."""
    if k in first and k not in overrides:
        return "duplicate_key"
    first.setdefault(k, no)
    if k == "seed":
        values[k] = number(v, SEED_MAX)
        return None if values[k] is not None else "seed_out_of_range"
    if k in ("log_delay_min", "log_delay_max"):
        values[k] = number(v, LOG_DELAY_MAX)
        return None if values[k] is not None else "log_delay_out_of_range"
    if k in ("lidar_age_min", "lidar_age_max"):
        values[k] = number(v, LIDAR_AGE_MAX)
        return None if values[k] is not None else "lidar_age_out_of_range"
    if len(overrides[k]) == OVERRIDES_MAX:
        return "too_many_overrides"
    word = "log_delay_out_of_range" if k == "log_delay" else "lidar_age_out_of_range"
    if ":" not in v:
        return word
    a, b = v.split(":", 1)
    i = number(a, INDEX_MAX)
    x = number(b, LOG_DELAY_MAX if k == "log_delay" else LIDAR_AGE_MAX)
    if i is None or x is None or (k == "log_delay" and i < 1):
        return word
    if any(e[0] == i for e in overrides[k]):
        return "duplicate_override"
    overrides[k].append((i, x, no))
    return None


def allow_check(first, values, overrides):
    """The allowance file's checks after the last line, in the section's order: None, or (line, word)."""
    for k in ("log_latency_ticks", "lidar_latency_ticks"):
        if k in first:
            return (first[k], "v4_key_in_v5_file")
    if "lidar_age_min" not in first and "lidar_age_max" not in first:
        return (None, "missing_lidar_age")
    pairs = (("log_delay_min", "log_delay_max"), ("lidar_age_min", "lidar_age_max"))
    for lo, hi in pairs:
        if (lo in first) != (hi in first):
            return (first[lo if lo in first else hi], "unpaired_bound")
    for lo, hi in pairs:
        if lo in first and values[lo] > values[hi]:
            return (first[lo], "bounds_reversed")
    total = number(values["ticks_total"], 60000)
    for tick, _, no in overrides["lidar_age"]:
        if tick > total:
            return (no, "lidar_age_out_of_range")
    if "seed" not in first and any(lo in first and values[lo] != values[hi] for lo, hi in pairs):
        return (None, "missing_seed")
    return None


# ---- T-11b (R373, R374): the allowance schedule, an allowance file's records, random allowance cases --------------
# Written from docs/scenario-format.md, "Allowance keys", docs/device-contract.md, "Allowances", and
# docs/trace-format.md, "REJECT and the allowance records", as R374 rules them; not from C (R373 item 3). An
# allowance scenario dict holds the allowance keys its file holds: seed and the four bounds as numbers, log_delay and
# lidar_age as lists of (index, value) in file order (parse_scenario); it has no lidar_latency_ticks and no
# log_latency_ticks (OR2, OR3). Run.lidar_lat gives an allowance run's applied ages to Run.sample, for the reading
# and the scan alike.

GEN_GAMMA = 0x9E3779B97F4A7C15     # "The generator": SplitMix64's step
MASK64 = (1 << 64) - 1             # every sum and product mod 2^64
V4_ONLY = ("lidar_latency_ticks=0", "log_latency_ticks=0")   # keys_text's v4-only keys, for an allowance dict


def is_allow(sc):
    """An allowance file: it holds any allowance key."""
    return any(k in sc for k in ALLOW_KEYS)


def mix(z):
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
    return z ^ (z >> 31)


def splitmix(state, i):
    """SplitMix64's i-th output (i from 1) from state."""
    return mix((state + i * GEN_GAMMA) & MASK64)


def draw(seed, stream, i, lo, hi):
    """A stream's i-th value drawn into lo .. hi: stream 1 the log delays, stream 2 the lidar ages."""
    return lo + splitmix((stream << 32) + seed, i) % (hi - lo + 1)


def log_delay(sc, n):
    """Write n's delay d_n (n from 1: the n-th write the log accepts)."""
    for i, t in sc.get("log_delay", []):
        if i == n:
            return t
    if "log_delay_min" not in sc:
        return 0
    lo, hi = sc["log_delay_min"], sc["log_delay_max"]
    return lo if lo == hi else draw(sc["seed"], 1, n, lo, hi)


def age_raw(sc, k):
    """Tick k's age before the monotone rule (k from 0)."""
    for t, a in sc.get("lidar_age", []):
        if t == k:
            return a
    lo, hi = sc["lidar_age_min"], sc["lidar_age_max"]
    return lo if lo == hi else draw(sc["seed"], 2, k + 1, lo, hi)


def applied_age(sc, k, prev):
    """L_k from tick k's raw age and L_(k-1) (prev, None at tick 0): L_0 is the raw age, L_k = min(raw, L_(k-1) + 1)."""
    a = age_raw(sc, k)
    return a if prev is None else min(a, prev + 1)


def ages(sc, last):
    """The applied ages L_0 .. L_last."""
    out = []
    for k in range(last + 1):
        out.append(applied_age(sc, k, out[-1] if out else None))
    return out


def delay_max(sc):
    """The largest delay the file can give a write (F5's delay_max; F5 is declared when it is 1 or more)."""
    return max([sc.get("log_delay_max", 0)] + [t for _, t in sc.get("log_delay", [])])


def age_max(sc):
    """The largest age the file can give a tick: the version-3 status's age_max_ticks in an allowance run."""
    return max([sc["lidar_age_max"]] + [a for _, a in sc.get("lidar_age", [])])


def allow_faults(sc):
    """An allowance run's scenario FAULT lines: scenario_faults' (it has no log_latency_ticks, so no F5 of that form)
    with F5's allowance form first when a delay can be 1 or more."""
    out = scenario_faults(sc)
    if delay_max(sc) >= 1:
        out.insert(0, (0, "FAULT 0 F5 delay_max=%d" % delay_max(sc)))
    return out


def allow_part(sc):
    """The allowance keys sc holds, as the SCENARIO line gives them, in their order."""
    out = ["seed=%d" % sc["seed"]] if "seed" in sc else []
    if "log_delay_min" in sc:
        out += ["log_delay_min=%d" % sc["log_delay_min"], "log_delay_max=%d" % sc["log_delay_max"]]
    out += ["log_delay=%d:%d" % e for e in sc.get("log_delay", [])]
    out += ["lidar_age_min=%d" % sc["lidar_age_min"], "lidar_age_max=%d" % sc["lidar_age_max"]]
    return out + ["lidar_age=%d:%d" % e for e in sc.get("lidar_age", [])]


def allow_keys_text(sc):
    """An allowance file's SCENARIO keys: keys_text's without the two v4-only keys, with the allowance keys after the
    F6, F7 and F8 keys and before the 2D part (in a 1D file, before the constants)."""
    toks = [t for t in keys_text(dict(sc, lidar_latency_ticks=0)).split(" ") if t not in V4_ONLY]
    i = toks.index("plant=2d" if is_2d(sc) else CONSTANTS.split(" ")[0])
    return " ".join(toks[:i] + allow_part(sc) + toks[i:])


def allow_text(sc):
    """An allowance dict as a file: scenario_text_2d's lines but lidar_latency_ticks, then the allowance keys (each
    override list in its order)."""
    lines = [l for l in scenario_text_2d(dict(sc, lidar_latency_ticks=0)).split("\n")[:-1] if l != V4_ONLY[0]]
    return "".join(l + "\n" for l in lines + allow_part(sc))


def allow_log_done_ok(sc, n, tick, outcome, done):
    """The LOG line's rule for write n of an allowance run (docs/trace-format.md, "Each value used, from the
    records")."""
    due = tick + log_delay(sc, n)
    if outcome in ("replied", "lost"):
        return done == due and due <= sc["ticks_total"]
    if outcome in ("unblocked", "closed"):
        return done is not None and tick <= done < due
    return outcome == "end" and done is None and due > sc["ticks_total"]


def random_allow(rng, sc):
    """sc made an allowance file: contract 5, no lidar_latency_ticks or log_latency_ticks, both lidar bounds, log
    bounds in most cases, a seed whenever a pair differs (and in some other cases), a few overrides of each kind in a
    random order, F6 in some cases (a 1D file's F6 key is kept or replaced)."""
    sc = {k: v for k, v in sc.items() if k not in ("lidar_latency_ticks", "log_latency_ticks")}
    sc["contract_version"] = 5
    total = sc["ticks_total"]
    lo = rng.choice([0, 0, 1, 2, rng.randint(0, 50)])
    sc["lidar_age_min"], sc["lidar_age_max"] = lo, rng.choice([lo, rng.randint(lo, 50), min(50, lo + 3), 50])
    if rng.randrange(4) < 3:   # integers only (T-15's A7): 3 cases in 4
        lo = rng.choice([0, 0, 1, rng.randint(0, 100)])
        sc["log_delay_min"], sc["log_delay_max"] = lo, rng.choice([lo, rng.randint(lo, 100), min(100, lo + 5), 100])
    pairs = [("log_delay_min", "log_delay_max"), ("lidar_age_min", "lidar_age_max")]
    if any(a in sc and sc[a] != sc[b] for a, b in pairs) or rng.randrange(10) < 3:
        sc["seed"] = rng.choice([0, 999999999, rng.randint(0, 999999999)])
    for key, first, hi_index, hi_value in (("log_delay", 1, rng.choice([5, 40, 300]), 100),
                                           ("lidar_age", 0, total, 50)):
        idx = rng.sample(range(first, max(first, hi_index) + 1), min(rng.choice([0, 0, 1, 2, 6]),
                                                                    max(first, hi_index) + 1 - first))
        if idx:
            sc[key] = [(i, rng.choice([0, hi_value, rng.randint(0, hi_value)])) for i in idx]
    if total >= 3 and rng.randrange(4) == 0:
        at = rng.randint(1, total - 1)
        sc.update(f6_at_tick=at, f6_variant=rng.choice("ab"), f6_ticks=rng.choice([None, rng.randint(1, total - at)]))
    return sc


def random_allow_log_writes(rng, sc):
    """Random log writes valid by an allowance run's log rule (write n due at its tick + d_n), at most LOG_PENDING_MAX
    waiting at once, no write during the last tick: [(tick, bytes, outcome, done)] in write order."""
    total, writes, waiting, n = sc["ticks_total"], [], [], 0
    for k in range(total):
        waiting = [w for w in waiting if w > k]
        for _ in range(rng.choice([0, 0, 0, 0, 1, 1, 2, 5])):
            if len(waiting) >= LOG_PENDING_MAX:
                break
            n += 1
            due = k + log_delay(sc, n)
            kinds = ["replied", "replied", "lost"] if due <= total else ["end"]
            if due > k:
                kinds += ["unblocked", "closed"]
            o = rng.choice(kinds)
            if o in ("replied", "lost"):
                done, free_at = due, due
            elif o == "end":
                done, free_at = None, total + 1
            else:
                done = rng.randint(k, min(due - 1, total - 1))
                free_at = done + 1   # the replay frees it after that tick's own entries
            writes.append((k, rng.choice([1, LOG_MAX_BYTES, rng.randint(1, LOG_MAX_BYTES)]), o, done))
            if free_at > k:
                waiting.append(free_at)
    return writes
