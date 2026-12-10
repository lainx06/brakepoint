"""checker-v8-pre's plant model for the feasibility witness (docs/spec-v1.md D2.9 (a), ruled by
R255; D6.7 (c), ruled by R253; R394 item 10, Q-W2 (b); docs/checker-rules-v8.md, "The feasibility witness").

A frozen copy, made by docs/evidence/T-12b/step8_plant.py, of the host model's plant and generator: the Python model
of simd's per-tick rules that T-02 wrote from docs/scenario-format.md, docs/device-contract.md and
docs/trace-format.md, T-15 extended to the 2D plant and T-11b (R373 item 3) to the allowance generator, from the
ruled text and not from simd's code (R53). Every definition below is that model's own, word for word and in its
order: the ones its Run class and run() use, and the generator's. T-12b's witness test holds the copy equal to the
original, definition by definition, and shows that it reproduces the committed live sections checker-v8-pre reads,
field for field without wall_ns; a section it does not reproduce is listed there. Integers only; no imports; it
opens no file. The witness's plant is the host model's copy: it is not independent of that model (R394 item 10).
"""

LEASE_TICKS = 10
ROBOT_UM = 600 * 1000
LIDAR_MAX_MM = 10000
VMAX = 2000


def f6_end(sc):
    """T-07 (D6.9 (a)): the first tick after F6 (ticks_total + 1 when it lasts to the end)."""
    return sc["ticks_total"] + 1 if sc["f6_ticks"] is None else sc["f6_at_tick"] + sc["f6_ticks"]


def f6_on(sc, k):
    """T-07: F6 is on at tick k: the lidar's reading is the one of tick f6_at_tick - 1."""
    return "f6_at_tick" in sc and sc["f6_at_tick"] <= k < f6_end(sc)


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


Q30 = 1 << 30
TURN = 1 << 32
HALF_PI_Q30 = 1686629713
TURN_PER_MRAD_Q32 = 683565
SIM_MOTOR_WMAX = 2000
ROBOT_HALF_UM = 250 * 1000
BEAMS = 33
CENTRE_BEAM = 16
BEAM_STEP = 1 << 25
YAW_ACCEL_STANDARD = 4000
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


ALLOW_KEYS = ("seed", "log_delay_min", "log_delay_max", "log_delay", "lidar_age_min", "lidar_age_max", "lidar_age")


GEN_GAMMA = 0x9E3779B97F4A7C15
MASK64 = (1 << 64) - 1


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
