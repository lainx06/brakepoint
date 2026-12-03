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
            sc[k] = v if k in STRINGS else (None if v == "none" else int(v))
    assert set(KEYS) <= set(sc) <= set(KEYS) | set(OPTIONAL), sorted(sc)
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
    """T-07: a new-form section's lines without its LAUNCH and CYCLE lines (each line's first word decides)."""
    return [l for l in lines if l.split(" ", 1)[0] not in ("LAUNCH", "CYCLE")]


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
        if f6_on(self.sc, k):                         # T-07: the reading of tick f6_at_tick - 1 repeats
            rep = self.rows[self.sc["f6_at_tick"] - 1][6:9]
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
