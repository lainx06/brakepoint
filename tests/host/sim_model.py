"""A separate model of simd's per-tick rules, written in Python from docs/scenario-format.md, docs/device-contract.md
and docs/trace-format.md (T-02), for host tests only. It does not import or read simd's C code; test_sim_core.py
compares the two and checks the S1/S3 expected values (target/tests/fixtures/*.expect) against this model.

Model limits: scenario and accept-log files are assumed well-formed (the refusal rules are tested against the C
parser directly); wall time, STALL and lateness are not modelled.
"""

import random

TICK_NS = 10_000_000
LEASE_TICKS = 10
ROBOT_UM = 600 * 1000
LIDAR_MAX_MM = 10000
VMAX = 2000
KEYS = ("name", "ticks_total", "robot_start_mm", "person_x_mm", "person_appear_tick", "lidar_latency_ticks",
        "accel_mm_s2", "brake_mm_s2")


def parse_scenario(text):
    sc = {}
    for line in text.split("\n"):
        if line and not line.startswith("#"):
            k, v = line.split("=", 1)
            sc[k] = v if k == "name" else (None if v == "none" else int(v))
    assert set(sc) == set(KEYS), sorted(sc)
    return sc


def scenario_text(sc):
    return "".join("%s=%s\n" % (k, "none" if sc[k] is None else sc[k]) for k in KEYS)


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


class Motor:
    """The motor's state as far as the trace sees it (docs/device-contract.md)."""

    def __init__(self):
        self.state, self.cmd, self.writer, self.seq, self.accept_tick = "IDLE", 0, False, 0, 0

    def open(self):
        if self.writer:
            return False
        self.writer, self.cmd, self.seq, self.accept_tick, self.state = True, 0, 0, 0, "IDLE"
        return True

    def close(self):
        if not self.writer:
            return False
        self.writer, self.cmd, self.state = False, 0, "DISCONNECTED"
        return True

    def accept(self, tick, seq, v):
        if not self.writer or self.state == "EXPIRED" or seq <= self.seq or abs(v) > VMAX:
            return False
        self.cmd, self.seq, self.accept_tick, self.state = v, seq, tick, "OK"
        return True

    def lease(self, tick):
        if self.state == "OK" and tick - self.accept_tick >= LEASE_TICKS:
            self.state, self.cmd = "EXPIRED", 0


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
    rep_tick, rep_valid, person, contact): the TRACE fields without wall_ns."""

    def __init__(self, sc):
        self.sc, self.m = sc, Motor()
        self.x, self.v, self.p = sc["robot_start_mm"] * 1000, 0, sc["person_x_mm"] * 1000
        self.contact, self.rows, self.events, self.tick = None, [], [], 0
        self.sample()

    def present(self, k):
        a = self.sc["person_appear_tick"]
        return a is not None and k >= a

    def true_range(self, present):
        return true_range_mm(present, self.x, self.p)

    def sample(self):
        k, pres, lat = self.tick, self.present(self.tick), self.sc["lidar_latency_ticks"]
        if self.contact is None and pres and in_footprint(self.x, self.p):
            self.contact = k                         # TRACE k keeps the v that moved it (R33g)
        rt = self.true_range(pres)
        if lat == 0:
            rep = (rt, k, 1)                         # this tick's own measurement
        elif k >= lat:
            rep = (self.rows[k - lat][5], k - lat, 1)
        else:
            rep = (LIDAR_MAX_MM, 0, 0)               # invalid: range at the lidar maximum (R33h)
        self.rows.append((k, self.x, self.v, self.m.cmd, self.m.state, rt) + rep +
                         (int(pres), int(self.contact is not None)))

    def step(self):
        self.tick += 1
        k = self.tick
        self.m.lease(k)
        target = self.m.cmd * 1000 if self.m.state == "OK" else 0
        if self.contact is not None:             # stopped from the step after the contact tick (R33g)
            self.v = 0
        else:
            self.v = next_velocity(self.v, target, self.sc["accel_mm_s2"] * 10, self.sc["brake_mm_s2"] * 10)
            assert self.v % 100 == 0, self.v
            self.x += self.v // 100
        self.sample()

    def apply(self, entry):
        """entry: ("open",) / ("close",) / ("accept", seq, v), applied during the current tick. False if refused."""
        ok = {"open": self.m.open, "close": self.m.close}[entry[0]]() if entry[0] != "accept" \
            else self.m.accept(self.tick, entry[1], entry[2])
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
