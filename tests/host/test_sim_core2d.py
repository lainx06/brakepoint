"""T-16 (R356-R359): the 2D plant in simd's C core (target/include/sim_core.h, sim_scenario.h), run by the host
driver tests/host/sim_core2d_host.c and compared with tests/host/sim_model.py (docs/evidence/T-16/plan.md sections 3
and 6.1). Two implementations of one text, docs/scenario-format.md's section "The 2D plant (new in v5)".

P1 the 2D fields of a parsed file are the 1D values; P2 every committed core patch applies at fuzz 0.
X1-X6 the study's exactness points 1-5 and D1.1's half step, in C. N1 (R357 item 2): the per-tick 2D records' path
and the NULL path (beam 16 only) give the same 1D record. T1-T3 sin and cos equal the model's on T-15's A4 angles.
A2 (R357 item 5) 500 seeded 2D cases, every tick, contact, goal and entry equal (the 2000 run as evidence:
docs/evidence/T-16/a2_full.py). C1-C8 T-15's 2D cases through C, with T-15's own values; C4, C5 and C7 moved
+50000 mm in y, with the model's check that the move changes nothing but y (R359). B1-B4 the section's bounds with the
undefined-behaviour sanitizer. E1-E2 the footprint's rear and front edge mutants are caught. I1 integers only.
Every failure message starts with its tag (CLAUDE.md, T-04c); a driver that does not build fails every test with its
tag and the compiler's first error line."""

import os
import random
import re
import shutil
import subprocess
import tempfile
import unittest

import sim_model as M
import test_sim_model_2d as T15

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
DRIVER_C = os.path.join(HERE, "sim_core2d_host.c")
INT_CHECK = os.path.join(REPO, "docs", "evidence", "T-16", "int_check.py")
Q30 = 1 << 30
TURN = 1 << 32
FLAGS = ["-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]
UBSAN = ["-fsanitize=undefined", "-fno-sanitize-recover=all"]

TMP = None
BUILT = {}


def build(include, name, extra=()):
    """The driver built against include; (path, None) or (None, the compiler's first error line)."""
    exe = os.path.join(TMP.name, name)
    p = subprocess.run(["gcc"] + FLAGS + list(extra) + ["-I", include, "-o", exe, DRIVER_C], capture_output=True,
                       text=True, timeout=300)
    if p.returncode != 0:
        lines = [l for l in p.stderr.split("\n") if "error" in l] or [p.stderr.strip() or "rc=%d" % p.returncode]
        return None, lines[0].replace(REPO + os.sep, "")
    return exe, None


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    BUILT["plain"] = build(INCLUDE, "sim_core2d_host")
    BUILT["ubsan"] = build(INCLUDE, "sim_core2d_host_ubsan", UBSAN)


def tearDownModule():
    TMP.cleanup()


def driver(test, tag, kind="plain"):
    exe, err = BUILT[kind]
    if exe is None:
        test.fail("%s: the driver did not build: %s" % (tag, err))
    return exe


_n = [0]


def tmpfile(text):
    _n[0] += 1
    path = os.path.join(TMP.name, "f%d" % _n[0])
    with open(path, "w", encoding="ascii") as f:
        f.write(text)
    return path


def plant_text(sc):
    """The driver's PLANT file for a scenario dict: form=2d exactly when the model takes it as 2D."""
    two = M.is_2d(sc)
    out = ["form=%s" % ("2d" if two else "1d")]
    for k in ("robot_start_y_mm", "robot_heading_mdeg", "person_y_mm", "person_radius_mm"):
        if k in sc:
            out.append("%s=%d" % (k, sc[k]))
    if two:
        out.append("yaw_accel_mrad_s2=%d" % sc.get("yaw_accel_mrad_s2", M.YAW_ACCEL_STANDARD))
    if sc.get("goal") is not None:
        out.append("goal=%d,%d,%d,%d" % tuple(sc["goal"]))
    for poly in sc.get("obstacle", []):
        out.append("obstacle=" + ",".join("%d,%d" % v for v in poly))
    return "".join(l + "\n" for l in out)


def entry_text(log):
    out = []
    for e in log:
        if e[1] == "accept":
            out.append("%d accept %d %d %d" % (e[0], e[2], e[3], e[4] if len(e) > 4 else 0))
        elif e[1] == "set":
            out.append("%d set %d %d %d" % (e[0], e[2], e[3], e[4]))
        else:
            out.append("%d %s" % (e[0], e[1]))
    return "".join(l + "\n" for l in out)


def c_run(exe, sc, log, beam16=False):
    """The driver's run of one case, parsed: rows R, rows T, entry results, contacts, goal tick, latch."""
    args = [exe, "run", tmpfile(M.scenario_text(sc)), tmpfile(plant_text(sc)), tmpfile(entry_text(log))]
    p = subprocess.run(args + (["beam16"] if beam16 else []), capture_output=True, text=True, timeout=600)
    out = {"rc": p.returncode, "err": p.stderr.strip(), "R": [], "T": [], "E": [], "C": [], "G": None, "X": None}
    for line in p.stdout.split("\n"):
        f = line.split(" ")
        if f[0] == "R":
            out["R"].append((int(f[1]), int(f[2]), int(f[3]), int(f[4]), f[5]) + tuple(int(x) for x in f[6:12]))
        elif f[0] == "T":
            out["T"].append((int(f[1]), int(f[2]), int(f[3]), None if f[4] == "-" else int(f[4]), int(f[5]),
                             int(f[6]), int(f[7]), tuple(int(x) for x in f[8].split(",")),
                             tuple(int(x) for x in f[9].split(","))))
        elif f[0] == "E":
            out["E"].append((int(f[1]), f[2], f[3]))
        elif f[0] == "C":
            out["C"].append((int(f[1]), f[2] if f[2] == "person" else int(f[2])))
        elif f[0] in ("G", "X"):
            out[f[0]] = None if f[1] == "none" else int(f[1])
    return out


def m_run(sc, log):
    """The model's run of the same case, recording each entry's result (the reason before it is applied)."""
    r = M.Run(sc, full_scan=True)
    res, i = [], 0
    while True:
        while i < len(log) and log[i][0] == r.tick:
            e = log[i][1:]
            if e[0] == "set":
                r.theta, r.w, r.dw = e[1], e[2], e[3]
                res.append((r.tick, "set", "OK"))
            elif e[0] == "accept":
                why = r.m.reason(*e[1:])
                ok = r.apply(e)
                assert ok == (why is None), (e, why)
                res.append((r.tick, "accept", why or "OK"))
            else:
                ok = r.apply(e)
                res.append((r.tick, e[0], "OK" if ok else ("BUSY" if e[0] == "open" else "NOWRITER")))
            i += 1
        if r.tick == sc["ticks_total"]:
            break
        r.step()
    return r, res


def offsets():
    """T-15's 14 boundary offsets and its 2000 seeded ones (test_sim_model_2d.Exactness.offsets)."""
    return T15.Exactness.offsets(T15.Exactness)


def m_row(row):
    return (int(row[0]), int(row[1]), int(row[2]), int(row[3]), row[4]) + tuple(int(x) for x in row[5:11])


def differences(c, r, res):
    """Every (tick, field, C value, model value) where the driver's run and the model's differ; tick -1 for the
    run-level fields."""
    d = []
    if c["rc"] != 0:
        return [(-1, "driver_exit", c["rc"], "a run (the driver's stderr: %s)" % c["err"][:120])]
    n = len(r.rows)
    if len(c["R"]) != n or len(c["T"]) != n:
        return [(-1, "rows", (len(c["R"]), len(c["T"])), n)]
    names = ("tick", "x_um", "v_um_s", "cmd_mm_s", "state", "range_true_mm", "range_rep_mm", "rep_tick",
             "rep_valid", "person", "contact")
    for k in range(n):
        mr = m_row(r.rows[k])
        for i, name in enumerate(names):
            if c["R"][k][i] != mr[i]:
                d.append((k, name, c["R"][k][i], mr[i]))
        y, th, w, cw, goal, rep = r.rows2d[k]
        want = (k, y, th, r.mid[k], w, cw, int(goal), tuple(r.scans[k]), tuple(rep))
        for i, name in enumerate(("tick", "y_um", "theta", "mid", "w", "cmd_w", "goal", "true33", "rep33")):
            if c["T"][k][i] != want[i]:
                d.append((k, name, c["T"][k][i], want[i]))
    for name, cv, mv in (("contacts", c["C"], [(k, i) for k, i in r.contacts]), ("goal_tick", c["G"], r.goal_tick),
                         ("latch", c["X"], r.contact), ("entries", c["E"], res)):
        if cv != mv:
            d.append((-1, name, cv, mv))
    return d


def first_difference(tag, what, c, r, res):
    d = differences(c, r, res)
    if not d:
        return None
    k, name, cv, mv = d[0]
    return "%s %s tick=%d field=%s: C %r, model %r (%d fields differ)" % (tag, what, k, name, cv, mv, len(d))


# ---- the seeded 2D cases (A2) ----------------------------------------------------------------------------------

KINDS = ("left", "right", "obstacles", "radius", "point", "lease", "latency", "f6", "goal", "latch")


def hull(pts):
    """The strictly convex hull, counter-clockwise (Andrew's monotone chain, integers only)."""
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


def ahead(x_mm, y_mm, theta, dist_mm, side_mm=0):
    """A point dist_mm ahead of (x, y) along theta and side_mm to its left (integers: the model's sin and cos)."""
    s, c = M.sin_cos(theta)
    return (x_mm + (dist_mm * c - side_mm * s) // Q30, y_mm + (dist_mm * s + side_mm * c) // Q30)


def polygon(rng, cx, cy, size):
    """A convex counter-clockwise polygon of 3 to 6 vertices around (cx, cy), inside the quadrant, or None."""
    for _ in range(20):
        pts = [(cx + rng.randint(-size, size), cy + rng.randint(-size, size)) for _ in range(rng.randint(3, 9))]
        h = hull(pts)
        if 3 <= len(h) <= 6 and all(0 <= x <= 100000 and 0 <= y <= 100000 for x, y in h):
            return h
    return None


def clamp(v):
    return max(0, min(100000, v))


def random_2d_case(rng, kind):
    """A seeded 2D case of the given kind (KINDS): the scenario dict and its entries, every value inside the
    section's ranges. Each case also draws its other inputs at random."""
    ticks = rng.randint(40, 260)
    x0, y0 = rng.randint(5000, 95000), rng.randint(5000, 95000)
    th0 = rng.randint(0, 359999)
    theta = M.heading_from_mdeg(th0)
    sc = {"name": "t16", "ticks_total": ticks, "robot_start_mm": x0, "person_x_mm": 0, "person_appear_tick": None,
          "lidar_latency_ticks": rng.choice([0, 0, 1, 2, 5]), "accel_mm_s2": rng.choice([10, 500, 1000, 5000, 20000]),
          "brake_mm_s2": rng.choice([10, 1000, 2000, 20000]), "robot_start_y_mm": y0, "robot_heading_mdeg": th0,
          "person_y_mm": 0, "person_radius_mm": 0,
          "yaw_accel_mrad_s2": rng.choice([100, 4000, 20000, rng.randint(1, 200) * 100]), "obstacle": [],
          "goal": None}
    if rng.random() < 0.5 or kind in ("radius", "point", "latch"):
        px, py = ahead(x0, y0, theta, rng.randint(-800, 2500), rng.randint(-700, 700))
        sc["person_x_mm"], sc["person_y_mm"] = clamp(px), clamp(py)
        sc["person_appear_tick"] = rng.choice([0, rng.randint(0, ticks)])
        sc["person_radius_mm"] = 0 if kind == "point" else rng.randint(1, 1000) if kind == "radius" else \
            rng.choice([0, rng.randint(0, 1000)])
    n_obs = rng.randint(1, 4) if kind in ("obstacles", "latch") else rng.randint(0, 3)
    for _ in range(n_obs):
        cx, cy = ahead(x0, y0, theta, rng.randint(300, 4000), rng.randint(-1500, 1500))
        poly = polygon(rng, clamp(cx), clamp(cy), rng.randint(50, 900))
        if poly is not None:
            sc["obstacle"].append(poly)
    if kind == "latch":   # a shelf at the start's front, then the person inside the latched footprint, later
        cx, cy = ahead(x0, y0, theta, rng.randint(0, 300), rng.choice([-250, 0, 250]))
        poly = polygon(rng, clamp(cx), clamp(cy), rng.randint(100, 400))
        if poly is not None:
            sc["obstacle"].insert(0, poly)
        px, py = ahead(x0, y0, theta, -rng.randint(100, 500), rng.randint(-200, 200))
        sc["person_x_mm"], sc["person_y_mm"] = clamp(px), clamp(py)
        sc["person_appear_tick"] = rng.randint(ticks // 2, ticks)
    if kind == "goal" or rng.random() < 0.3:
        gx, gy = ahead(x0, y0, theta, rng.randint(0, 2000), rng.randint(-300, 300))
        half = rng.randint(50, 800)
        x1, y1 = min(clamp(gx - half), 99999), min(clamp(gy - half), 99999)
        sc["goal"] = (x1, y1, max(x1 + 1, clamp(gx + half)), max(y1 + 1, clamp(gy + half)))
    if kind == "latency":
        sc["lidar_latency_ticks"] = rng.randint(1, 50)
    if kind == "f6" and ticks >= 4:
        at = rng.randint(1, ticks - 2)
        sc.update(contract_version=5, f6_at_tick=at, f6_variant=rng.choice("ab"),
                  f6_ticks=rng.choice([None, rng.randint(1, ticks - at)]))
    log, seq, k = [(rng.choice([0, 0, rng.randint(0, 5)]), "open")], 0, 0
    k = log[0][0]
    while True:
        k += rng.randint(12, 30) if kind == "lease" and rng.random() < 0.3 else rng.randint(1, 9)
        if k >= ticks:
            break
        roll = rng.random()
        if roll < 0.03:
            log.append((k, "close"))
            continue
        if roll < 0.06:
            log.append((k, "open"))
            continue
        seq += 1 if rng.random() < 0.95 else 0
        v = rng.choice([rng.randint(-2000, 2000), 2000, 1000, 0, rng.choice([2001, -2001, 2600])])
        if kind == "left":
            w = rng.choice([rng.randint(1, 2000), 2000])
        elif kind == "right":
            w = rng.choice([rng.randint(-2000, -1), -2000])
        else:
            w = rng.choice([0, 0, rng.randint(-2000, 2000), 2000, -2000])
        if rng.random() < 0.04:
            w = rng.choice([2001, -2001, 2500])
        log.append((k, "accept", seq, v, w))
    return sc, log


def a2_case(seed):
    return random_2d_case(random.Random(16000 + seed), KINDS[seed % len(KINDS)])


def a2_coverage(runs):
    """What the model's runs of the cases reached: counts of the situations A2 must cover."""
    cov = dict.fromkeys(("contact", "contact_after_latch", "polygon_contact", "goal", "YAW", "VELOCITY", "EXPIRED",
                         "f6", "turn_left", "turn_right", "radius", "latency"), 0)
    for sc, r, res in runs:
        cov["contact"] += bool(r.contacts)
        cov["contact_after_latch"] += any(k > r.contact for k, _ in r.contacts) if r.contacts else 0
        cov["polygon_contact"] += any(i != "person" for _, i in r.contacts)
        cov["goal"] += r.goal_tick is not None
        for why in ("YAW", "VELOCITY", "EXPIRED"):
            cov[why] += any(x[2] == why for x in res)
        cov["f6"] += "f6_at_tick" in sc
        cov["turn_left"] += any(row[2] > 0 for row in r.rows2d)
        cov["turn_right"] += any(row[2] < 0 for row in r.rows2d)
        cov["radius"] += sc.get("person_radius_mm", 0) > 0 and sc["person_appear_tick"] is not None
        cov["latency"] += sc["lidar_latency_ticks"] > 0
    return cov


def a2_check(exe, seeds):
    """(the first difference or None, the coverage counts, the cases run)."""
    runs = []
    for seed in seeds:
        sc, log = a2_case(seed)
        r, res = m_run(sc, log)
        bad = first_difference("A2", "seed=%d" % seed, c_run(exe, sc, log), r, res)
        if bad:
            return bad, None, len(runs)
        runs.append((sc, r, res))
    return None, a2_coverage(runs), len(runs)


class Fields(unittest.TestCase):
    longMessage = False

    def test_p1_a_parsed_file_holds_the_1d_values(self):
        exe = driver(self, "P1")
        v5 = dict(T15.sc2d(), contract_version=5, f6_at_tick=10, f6_variant="a", f6_ticks=5)
        for sc in (T15.sc2d(), v5):
            p = subprocess.run([exe, "fields", tmpfile(M.scenario_text(sc))], capture_output=True, text=True,
                               timeout=60)
            self.assertEqual((p.returncode, p.stdout), (0, "plant_2d=0 robot_start_y_mm=0 robot_heading_mdeg=0 "
                             "person_y_mm=0 person_radius_mm=0 yaw_accel_mrad_s2=0 n_obstacles=0 has_goal=0 "
                             "goal=0,0,0,0\n"), "P1: the 2D fields of a parsed file: %r" % (p.stdout,))
        one = {k: v for k, v in T15.sc2d().items() if k not in M.KEYS2D}
        c = c_run(exe, one, [])
        self.assertEqual({row[1:7] for row in c["T"]}, {(0, 0, 0, 0, 0, 0)} | {(0, 0, None, 0, 0, 0)},
                         "P1: a 1D run's y, heading, mid, w, cmd_w or goal is not 0")

    def test_p2_every_committed_core_patch_applies_at_fuzz_0(self):
        driver(self, "P2")
        found = []
        for folder in (("T-02", "mutants"), ("T-03a", "mutants"), ("T-02", "mutants", "host")):
            d = os.path.join(REPO, "docs", "evidence", *folder)
            for name in sorted(os.listdir(d)):
                path = os.path.join(d, name)
                if name.endswith(".patch"):
                    with open(path, encoding="utf-8") as f:
                        if re.search(r"(?m)^\+\+\+ b/target/include/sim_core\.h$", f.read()):
                            found.append(path)
        self.assertEqual(len(found), 16, "P2: %d committed patches change sim_core.h, not 16" % len(found))
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "target"))
            shutil.copytree(INCLUDE, os.path.join(d, "target", "include"))
            for path in found:
                with open(path, "rb") as f:
                    p = subprocess.run(["patch", "-p1", "--batch", "--forward", "--fuzz=0", "--dry-run", "-d", d],
                                       stdin=f, capture_output=True, text=True, timeout=30)
                self.assertEqual(p.returncode, 0, "P2: %s does not apply at fuzz 0: %s" % (
                    os.path.relpath(path, REPO), (p.stdout + p.stderr)[-200:]))
            core = os.path.join(d, "target", "include", "sim_core.h")
            with open(core, encoding="utf-8") as f:
                text = f.read()
            line = "    int present = sim_person_present(&s->sc, k);\n"
            self.assertEqual(text.count(line), 1, "P2: m8's context line is not once in the core")
            with open(core, "w", encoding="utf-8") as f:
                f.write(text.replace(line, "    int present = sim_person_present(&s->sc, k) ;\n"))
            m8 = [p for p in found if p.endswith(os.path.join("T-02", "mutants", "m8.patch"))][0]
            with open(m8, "rb") as f:
                p = subprocess.run(["patch", "-p1", "--batch", "--forward", "--fuzz=0", "--dry-run", "-d", d],
                                   stdin=f, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(p.returncode, 0, "P2: m8 applies at fuzz 0 to a core whose context line changed")


class Exactness(unittest.TestCase):
    longMessage = False

    def test_x1_sin_0_cos_0(self):
        exe = driver(self, "X1")
        p = subprocess.run([exe, "trig", tmpfile("0\n")], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.stdout, "0 0 %d\n" % Q30, "X1: sin 0 and cos 0: %r" % p.stdout)

    def test_x2_every_reachable_speed_moves_x_by_v_over_100_at_heading_0(self):
        exe = driver(self, "X2")
        seen = set()
        for start, v in ((0, 2000), (100000, -2000)):
            ticks = 20100
            sc = {"name": "t16", "ticks_total": ticks, "robot_start_mm": start, "person_x_mm": 0,
                  "person_appear_tick": None, "lidar_latency_ticks": 0, "accel_mm_s2": 10, "brake_mm_s2": 10}
            log = T15.drive_log(ticks, v=v, first=1)   # tick 1 has v = 0: the step at speed 0 is checked too
            c = c_run(exe, sc, log)
            self.assertEqual(c["rc"], 0, "X2: the run failed: %s" % c["err"])
            for k in range(1, ticks + 1):
                vk, dx, y = c["R"][k][2], c["R"][k][1] - c["R"][k - 1][1], c["T"][k][1]
                self.assertEqual((dx, y), (vk // 100 if vk >= 0 else -(-vk // 100), 0),
                                 "X2: tick %d, v %d: x moved %d, y is %d" % (k, vk, dx, y))
                seen.add(vk)
            self.assertEqual([row[:11] for row in c["R"]], [m_row(row) for row in M.run(sc, log).rows],
                             "X2: the rows differ from the model's")
        missing = [v for v in range(-2000000, 2000001, 100) if v not in seen]
        self.assertEqual(missing, [], "X2: speeds not reached: %r" % missing[:5])

    def test_x3_1d_cases_keep_y_heading_w_cmd_w_zero_and_equal_the_model(self):
        exe = driver(self, "X3")
        for seed in range(200):
            sc, log = M.random_case(M.rng_for(seed), contact_prone=bool(seed % 2))
            c = c_run(exe, sc, log)
            r, res = m_run(sc, log)
            self.assertIsNone(first_difference("X3", "seed=%d" % seed, c, r, res), first_difference(
                "X3", "seed=%d" % seed, c, r, res))
            bad = [row[0] for row in c["T"] if (row[1], row[2], row[4], row[5]) != (0, 0, 0, 0)]
            self.assertEqual(bad, [], "X3: seed %d: y, heading, w or cmd_w not 0 at ticks %r" % (seed, bad[:3]))

    def scan(self, exe, lines):
        p = subprocess.run([exe, "scan", tmpfile("".join(l + "\n" for l in lines))], capture_output=True, text=True,
                           timeout=120)
        return [(int(l.split(" ")[0]), tuple(int(x) for x in l.split(" ")[1].split(","))) for l in
                p.stdout.strip().split("\n")]

    def test_x4_beam_16_is_todays_range_for_a_point_person_at_y_0(self):
        exe = driver(self, "X4")
        cases = [(x, x + d, present) for x in (0, 1000000, 77777777) for d in offsets()
                 for present in (1, 0)]
        got = self.scan(exe, ["%d 0 0 %d 0 0 %d" % c for c in cases])
        for (x, p, present), (_, ranges) in zip(cases, got):
            self.assertEqual(ranges[16], M.true_range_mm(bool(present), x, p), "X4: x=%d p=%d present=%d: %d" % (
                x, p, present, ranges[16]))
        self.assertEqual(len(got), len(cases), "X4: %d answers for %d lines" % (len(got), len(cases)))

    def test_x5_the_footprint_is_todays_contact_rule_for_any_width(self):
        exe = driver(self, "X5")
        offs = offsets()
        lines = ["%d 0 0 %d" % (d, h) for h in (0, 1, 250000, 1000000) for d in offs]
        p = subprocess.run([exe, "meets", tmpfile("".join(l + "\n" for l in lines))], capture_output=True, text=True,
                           timeout=120)
        got = p.stdout.split()
        want = ["1" if M.in_footprint(5000000, 5000000 + d) else "0" for _ in range(4) for d in offs]
        self.assertEqual(len(got), len(want), "X5: %d answers for %d lines" % (len(got), len(want)))
        bad = [lines[i] for i in range(len(want)) if got[i] != want[i]]
        self.assertEqual(bad, [], "X5: sim_person_meets differs from today's rule at 'a b r h' = %r" % bad[:3])
        mask = self.scan(exe, ["5000000 0 0 %d 0 0 1" % (5000000 + d) for d in offs])
        want = [M.in_footprint(5000000, 5000000 + d) for d in offs]
        self.assertEqual([m == 1 for m, _ in mask], want, "X5: the core's meets mask differs from today's rule")

    def test_x6_half_step_heading_in_c(self):
        exe = driver(self, "X6")
        rng = random.Random(3516)
        for case in range(40):
            ticks = rng.randint(20, 200)
            sc = T15.sc2d(ticks_total=ticks, robot_heading_mdeg=rng.randint(0, 359999),
                          yaw_accel_mrad_s2=rng.choice([100, 4000, 20000, rng.randint(1, 200) * 100]))
            log, seq = [(0, "open")], 0
            for k in range(0, ticks, rng.randint(1, 9)):
                seq += 1
                log.append((k, "accept", seq, rng.randint(-2000, 2000), rng.choice([0, 0, 2000, -2000,
                                                                                    rng.randint(-2000, 2000)])))
            c = c_run(exe, sc, log)
            for k in range(1, ticks + 1):
                t0, t1, phi, w = c["T"][k - 1][2], c["T"][k][2], c["T"][k][3], c["T"][k][4]
                self.assertEqual(w % 200, 0, "X6: case %d tick %d: w %d is not a multiple of 200" % (case, k, w))
                if w == 0:
                    self.assertEqual(phi, t0, "X6: case %d tick %d: w = 0 but the half step moved" % (case, k))
                self.assertEqual((t1 - t0) % TURN, (2 * (phi - t0)) % TURN,
                                 "X6: case %d tick %d: the step is not twice the half step" % (case, k))
            r, res = m_run(sc, log)
            self.assertIsNone(first_difference("X6", "case=%d" % case, c, r, res),
                              first_difference("X6", "case=%d" % case, c, r, res))


class NullPath(unittest.TestCase):
    longMessage = False

    def test_n1_the_null_path_gives_the_same_1d_record(self):
        exe = driver(self, "N1")
        for seed in range(500):
            sc, log = M.random_case(M.rng_for(5000 + seed), contact_prone=bool(seed % 2))
            full, null = c_run(exe, sc, log), c_run(exe, sc, log, beam16=True)
            self.assertEqual((full["rc"], null["rc"], null["T"]), (0, 0, []), "N1: seed %d: rc or T lines" % seed)
            self.assertEqual(len(full["R"]), sc["ticks_total"] + 1, "N1: seed %d: %d R lines" % (seed, len(full["R"])))
            bad = [k for k in range(len(full["R"])) if full["R"][k] != null["R"][k]]
            self.assertEqual(bad, [], "N1: seed %d: the 1D record differs between the paths at ticks %r" % (
                seed, bad[:3]))
            self.assertEqual((full["C"], full["G"], full["X"], full["E"]), (null["C"], null["G"], null["X"], null["E"]),
                             "N1: seed %d: contacts, goal or entries differ between the paths" % seed)


class Trig(unittest.TestCase):
    longMessage = False

    def check(self, tag, angles):
        exe = driver(self, tag)
        p = subprocess.run([exe, "trig", tmpfile("".join("%d\n" % a for a in angles))], capture_output=True,
                           text=True, timeout=300)
        got = [tuple(int(x) for x in l.split(" ")) for l in p.stdout.strip().split("\n")]
        self.assertEqual(len(got), len(angles), "%s: %d answers for %d angles" % (tag, len(got), len(angles)))
        bad = [g for g in got if g[1:] != M.sin_cos(g[0])]
        self.assertEqual(bad, [], "%s: C's sin and cos differ from the model's at %r" % (tag, bad[:3]))
        return dict((g[0], g[1:]) for g in got)

    def test_t1_0_and_every_quarter_turn(self):
        got = self.check("T1", [0, 1 << 30, 1 << 31, 3 << 30])
        self.assertEqual([got[a] for a in (0, 1 << 30, 1 << 31, 3 << 30)], [(0, Q30), (Q30, 0), (0, -Q30), (-Q30, 0)],
                         "T1: the quarter turns are not exact: %r" % (got,))

    def test_t2_the_24_octant_boundary_angles(self):
        self.check("T2", T15.t2_angles())

    def test_t3_the_100000_seeded_angles(self):
        self.check("T3", T15.t3_angles())


class SeededCases(unittest.TestCase):
    longMessage = False

    def test_a2_500_seeded_2d_cases_equal_the_model(self):
        exe = driver(self, "A2")
        bad, cov, n = a2_check(exe, range(500))
        self.assertIsNone(bad, bad)
        low = {k: v for k, v in cov.items() if v < 5}
        self.assertEqual(low, {}, "A2: situations reached fewer than 5 times in %d cases: %r" % (n, low))


DY = 50000   # R359: C4, C5 and C7 run moved +50000 mm in y (T-15 sets y < 0 on the model, which no scenario holds)


def moved_case(sc):
    """The case moved +DY mm in y: start y, person y, every vertex and the goal, but T-15's never-reached FAR_GOAL,
    which moved would leave the quadrant (R359)."""
    m = dict(sc, robot_start_y_mm=sc["robot_start_y_mm"] + DY, person_y_mm=sc["person_y_mm"] + DY,
             obstacle=[[(x, y + DY) for x, y in poly] for poly in sc["obstacle"]])
    if sc["goal"] is not None and tuple(sc["goal"]) != tuple(T15.FAR_GOAL):
        x1, y1, x2, y2 = sc["goal"]
        m["goal"] = (x1, y1 + DY, x2, y2 + DY)
    return m


def shift_differences(r0, res0, r1, res1):
    """Where the model's moved run (r1, res1) differs from its run of T-15's inputs (r0, res0) other than by DY mm in
    y on every tick: the names of the outputs that differ (R359)."""
    d = [name for name in ("rows", "scans", "reported", "mid", "contacts", "contact", "goal_tick")
         if getattr(r0, name) != getattr(r1, name)]
    if res0 != res1:
        d.append("entries")
    if len(r0.rows2d) != len(r1.rows2d) or any((a[0] + DY * 1000,) + tuple(a[1:]) != tuple(b)
                                               for a, b in zip(r0.rows2d, r1.rows2d)):
        d.append("rows2d (y + %d um, the rest equal)" % (DY * 1000))
    return d


class Cases2D(unittest.TestCase):
    longMessage = False

    def both(self, tag, sc, log, exe=None):
        exe = exe or driver(self, tag)
        c = c_run(exe, sc, log)
        r, res = m_run(sc, log)
        bad = first_difference(tag, "", c, r, res)
        self.assertIsNone(bad, bad)
        return c, r

    def moved(self, tag, sc, log):
        # R359: C on the case moved +DY mm in y equals the model there, and the model's moved run equals its run of
        # T-15's own inputs but for y, so every value T-15's case asserts (none is on y) is checked on C's output
        c, _ = self.both(tag, moved_case(sc), log)
        r0, res0 = m_run(sc, log)
        r1, res1 = m_run(moved_case(sc), log)
        bad = shift_differences(r0, res0, r1, res1)
        self.assertEqual(bad, [], "%s: the model's run moved %d mm in y differs from T-15's in %r" % (tag, DY, bad))
        return c

    def test_c1_full_turn_returns_exactly(self):
        w = 838860800
        for theta0 in (0, 12345, (1 << 31) + 5):
            c, _ = self.both("C1", T15.sc2d(ticks_total=512), [(0, "set", theta0, w, 0)])
            self.assertEqual((c["T"][512][2], c["T"][512][4]), (theta0, w),
                             "C1: 512 ticks at 2^23 from %d end at %r" % (theta0, c["T"][512][2:5]))
        ticks = 300
        c, _ = self.both("C1", T15.sc2d(ticks_total=ticks, yaw_accel_mrad_s2=4000), T15.drive_log(ticks, v=0, w=2000))
        ws = [min(k * 27342600, 1367130000) for k in range(ticks + 1)]
        self.assertEqual([row[4] for row in c["T"]], ws, "C1: the yaw rate does not ramp by dw to W(2000)")
        self.assertEqual([row[2] for row in c["T"]], [sum(ws[1:k + 1]) // 100 % TURN for k in range(ticks + 1)],
                         "C1: the heading is not the closed sum of w / 100")

    def test_c2_straight_path_at_y_above_0_moves_as_the_1d_run(self):
        exe = driver(self, "C2")
        for seed in range(50):
            sc, log = M.random_case(M.rng_for(2000 + seed), contact_prone=bool(seed % 2))
            one = c_run(exe, sc, log)
            two, _ = self.both("C2", dict(sc, robot_start_y_mm=50000, person_y_mm=50000, goal=T15.FAR_GOAL), log, exe)
            self.assertEqual(two["R"], one["R"], "C2: seed %d: the rows at y = 50 m differ from the 1D rows" % seed)
            self.assertEqual({row[1] for row in two["T"]}, {50000000}, "C2: seed %d: y moved" % seed)

    def test_c3_quarter_turn_heading_moves_along_y_as_the_1d_run_along_x(self):
        exe = driver(self, "C3")
        for seed in range(50):
            sc, log = M.random_case(M.rng_for(3000 + seed), contact_prone=bool(seed % 2))
            one = c_run(exe, sc, log)
            turned = dict(sc, robot_heading_mdeg=90000, robot_start_mm=40000, robot_start_y_mm=sc["robot_start_mm"],
                          person_x_mm=40000, person_y_mm=sc["person_x_mm"], goal=T15.FAR_GOAL)
            two, _ = self.both("C3", turned, log, exe)
            self.assertEqual([row[1] for row in two["T"]], [row[1] for row in one["R"]],
                             "C3: seed %d: y does not follow the 1D x" % seed)
            self.assertEqual({row[1] for row in two["R"]}, {40000000}, "C3: seed %d: x moved" % seed)
            self.assertEqual([row[:1] + row[2:] for row in two["R"]], [row[:1] + row[2:] for row in one["R"]],
                             "C3: seed %d: a field other than x differs from the 1D row" % seed)

    def test_c4_polygon_contact_at_its_first_tick_with_its_id(self):
        box, away, far = T15.Cases2D.BOX, T15.Cases2D.AWAY, T15.Cases2D.FAR
        c = self.moved("C4", T15.sc2d(ticks_total=420, accel_mm_s2=190, obstacle=[away, far]), T15.drive_log(420))
        self.assertEqual((c["R"][393][1], c["C"], c["X"]), (2470999, [(394, 2)], 394), "C4: %r" % (c["C"],))
        self.assertEqual({row[1] for row in c["R"][394:]}, {2478485}, "C4: x moved after the contact tick")
        c = self.moved("C4", T15.sc2d(ticks_total=393, accel_mm_s2=190, obstacle=[away, far]), T15.drive_log(393))
        self.assertEqual((c["R"][393][1], c["C"]), (2470999, []), "C4: 1 um short records %r" % (c["C"],))
        c = self.moved("C4", T15.sc2d(ticks_total=100, obstacle=[[(1020, 251), (1520, 251), (1520, 800),
                                                                    (1020, 800)]]), T15.drive_log(100))
        self.assertEqual(c["C"], [], "C4: a shelf 1 mm beside the path records %r" % (c["C"],))
        c = self.moved("C4", T15.sc2d(ticks_total=100, obstacle=[[(1020, 250), (1520, 250), (1520, 800),
                                                                    (1020, 800)]]), T15.drive_log(100))
        self.assertEqual(c["C"], [(20, 1)], "C4: a shelf touching the side records %r" % (c["C"],))
        c = self.moved("C4", T15.sc2d(ticks_total=40, obstacle=[box], person_x_mm=1010, person_appear_tick=30),
                         T15.drive_log(40))
        self.assertEqual(c["C"], [(20, 1), (30, "person")], "C4: the person inside a latched robot: %r" % (c["C"],))

    def test_c5_scans(self):
        c = self.moved("C5", T15.sc2d(ticks_total=1, person_x_mm=4000, person_radius_mm=250, person_appear_tick=0),
                         [])
        true, rep = c["T"][0][7], c["T"][0][8]
        self.assertEqual((true[16], true[0], true[32], rep), (2750, 10000, 10000, true), "C5: the person: %r" % (true,))
        wall = [(5000, -5000), (5100, -5000), (5100, 5000), (5000, 5000)]
        c = self.moved("C5", T15.sc2d(ticks_total=1, obstacle=[wall]), [])
        true = c["T"][0][7]
        self.assertEqual(true[16], 4000, "C5: a wall 4 m ahead: beam 16 reads %r" % true[16])
        self.assertEqual([true[16 - j] for j in range(1, 16)], [true[16 + j] for j in range(1, 16)],
                         "C5: the wall's scan is not symmetric: %r" % (true,))
        self.assertTrue(all(true[16 + j] < true[17 + j] for j in range(15)), "C5: the wall's ranges do not grow")
        c = self.moved("C5", T15.sc2d(ticks_total=1, obstacle=[[(700, -100), (900, -100), (900, 100), (700, 100)]]),
                         [])
        self.assertEqual(set(c["T"][0][7]), {0}, "C5: an obstacle inside the footprint: %r" % (c["T"][0][7],))
        c = self.moved("C5", T15.sc2d(ticks_total=40, obstacle=[wall], lidar_latency_ticks=3), T15.drive_log(40))
        for k in range(41):
            want = (c["T"][k - 3][7], k - 3, 1) if k >= 3 else ((10000,) * 33, 0, 0)
            self.assertEqual((c["T"][k][8], c["R"][k][7], c["R"][k][8]), want, "C5: latency 3, tick %d" % k)
        c = self.moved("C5", T15.sc2d(ticks_total=40, obstacle=[wall], lidar_latency_ticks=1, contract_version=5,
                                        f6_at_tick=10, f6_variant="a", f6_ticks=5), T15.drive_log(40))
        for k in range(10, 15):
            self.assertEqual((c["T"][k][8], c["R"][k][7]), (c["T"][9][8], c["R"][9][7]), "C5: F6 at tick %d" % k)
        self.assertEqual((c["T"][15][8], c["R"][15][7]), (c["T"][14][7], 14), "C5: F6 did not end at tick 15")

    def test_c6_yaw_refused_in_a_1d_form_run_and_the_check_order(self):
        one = {"name": "t15", "ticks_total": 50, "robot_start_mm": 1000, "person_x_mm": 0, "person_appear_tick": None,
               "lidar_latency_ticks": 0, "accel_mm_s2": 1000, "brake_mm_s2": 2000}
        log = [(0, "open"), (0, "accept", 1, 0, 1), (0, "accept", 1, 2001, 1), (0, "accept", 0, 0, 1),
               (1, "accept", 1, 500, 0), (1, "accept", 1, 0, 0), (12, "accept", 5, 2001, 1)]
        c, _ = self.both("C6", one, log)
        self.assertEqual([e[2] for e in c["E"]], ["OK", "YAW", "VELOCITY", "YAW", "OK", "SEQ", "EXPIRED"],
                         "C6: results %r" % (c["E"],))
        self.assertEqual((c["R"][1][3], c["R"][1][4]), (0, "IDLE"), "C6: the refused command changed the motor")
        log = [(0, "open"), (0, "accept", 1, 0, 2000), (0, "accept", 2, 0, -2000), (0, "accept", 3, 0, 2001),
               (0, "accept", 3, 0, -2001)]
        c, _ = self.both("C6", T15.sc2d(), log)
        self.assertEqual([e[2] for e in c["E"]], ["OK", "OK", "OK", "YAW", "YAW"], "C6: 2D form: %r" % (c["E"],))

    def test_c7_goal_first_entry(self):
        c = self.moved("C7", T15.sc2d(ticks_total=40, goal=(1019, 0, 2000, 100)), T15.drive_log(40))
        self.assertEqual((c["G"], [row[6] for row in c["T"]]), (19, [0] * 19 + [1] * 22), "C7: goal %r" % c["G"])
        c = self.moved("C7", T15.sc2d(ticks_total=10, goal=(900, 0, 1100, 100)), T15.drive_log(10, v=0))
        self.assertEqual(c["G"], 0, "C7: a robot starting inside the goal: %r" % c["G"])
        c = self.moved("C7", T15.sc2d(ticks_total=40, goal=(3000, -100, 4000, 100)), T15.drive_log(40))
        self.assertIsNone(c["G"], "C7: a goal never reached has a tick %r" % c["G"])
        sc = T15.sc2d(ticks_total=40, goal=(1019, 0, 2000, 100))
        r0, res0 = m_run(sc, T15.drive_log(40))
        r1, res1 = m_run(dict(moved_case(sc), robot_start_y_mm=DY + 1), T15.drive_log(40))
        self.assertEqual(shift_differences(r0, res0, r1, res1), ["rows2d (y + %d um, the rest equal)" % (DY * 1000)],
                         "C7: the shift check does not see a start moved 1 mm more than the rest")

    def test_c8_yaw_rule(self):
        for cw, want in ((0, 0), (1, 683400), (-1, -683400), (2000, 1367130000), (-2000, -1367130000)):
            c, _ = self.both("C8", T15.sc2d(ticks_total=12, yaw_accel_mrad_s2=20000), T15.drive_log(12, v=0, w=cw))
            self.assertEqual(c["T"][12][4], want, "C8: W(%d) = %d, not %d" % (cw, c["T"][12][4], want))
        for a, want in ((100, 683400), (4000, 27342600), (20000, 136713000)):
            c, _ = self.both("C8", T15.sc2d(ticks_total=2, yaw_accel_mrad_s2=a), T15.drive_log(2, v=0, w=2000))
            self.assertEqual(c["T"][1][4], want, "C8: dw(%d) = %d, not %d" % (a, c["T"][1][4], want))
        big, dw = 1366446400, 27342600
        log, seq = [(0, "open")], 0
        for k in range(0, 126, 5):
            seq += 1
            log.append((k, "accept", seq, 0, 1999 if k < 60 else -1999))
        c, _ = self.both("C8", T15.sc2d(ticks_total=170), log)
        want = [min(k * dw, big) for k in range(61)] + [max(big - (k - 60) * dw, 0) for k in range(61, 111)]
        want += [-(k - 110) * dw for k in range(111, 135)] + [min(-(24 - (k - 134)) * dw, 0) for k in range(135, 171)]
        self.assertEqual([row[4] for row in c["T"]], want, "C8: the yaw rate differs from the rule")
        self.assertEqual((c["R"][134][4], c["R"][135][4]), ("OK", "EXPIRED"), "C8: the lease did not run out at 135")
        c, _ = self.both("C8", T15.sc2d(ticks_total=50, person_x_mm=1000, person_appear_tick=30),
                         T15.drive_log(50, v=0, w=2000))
        self.assertEqual((c["X"], c["T"][30][4] != 0), (30, True), "C8: no contact while turning at 30")
        self.assertEqual(({row[4] for row in c["T"][31:]}, {row[2] for row in c["T"][30:]}), ({0}, {c["T"][30][2]}),
                         "C8: w or the heading moved after the contact tick")


def hexagon(cx, cy):
    return [(cx - 400, cy - 200), (cx, cy - 450), (cx + 400, cy - 200), (cx + 400, cy + 200), (cx, cy + 450),
            (cx - 400, cy + 200)]


class Bounds(unittest.TestCase):
    longMessage = False

    def test_b1_60000_ticks_at_2000_mm_s_from_two_corners(self):
        exe = driver(self, "B1", "ubsan")
        for start, mdeg in ((0, 45000), (100000, 225000)):
            sc = T15.sc2d(ticks_total=60000, robot_start_mm=start, robot_start_y_mm=start, robot_heading_mdeg=mdeg,
                          accel_mm_s2=20000, goal=None, person_x_mm=100000, person_y_mm=0, person_radius_mm=1000,
                          person_appear_tick=0)
            c, _ = Cases2D.both(self, "B1", sc, T15.drive_log(60000, v=2000), exe)
            self.assertEqual(c["err"], "", "B1: the sanitizer reported: %s" % c["err"][:200])

    def test_b2_corners_with_a_1000_mm_person_and_16_hexagons(self):
        exe = driver(self, "B2", "ubsan")
        obstacles = [hexagon(5000 + 6000 * (i % 4), 5000 + 6000 * (i // 4)) for i in range(16)]
        for x, y, mdeg in ((0, 0, 225000), (100000, 0, 315000), (0, 100000, 135000), (100000, 100000, 45000)):
            sc = T15.sc2d(ticks_total=300, robot_start_mm=x, robot_start_y_mm=y, robot_heading_mdeg=mdeg,
                          accel_mm_s2=20000, obstacle=obstacles, person_x_mm=x, person_y_mm=y, person_radius_mm=1000,
                          person_appear_tick=250, goal=(0, 0, 100000, 100000))
            c, _ = Cases2D.both(self, "B2", sc, T15.drive_log(300, v=-2000, w=2000), exe)
            self.assertEqual(c["err"], "", "B2: the sanitizer reported: %s" % c["err"][:200])

    def test_b3_the_largest_yaw_rates_and_steps(self):
        exe = driver(self, "B3", "ubsan")
        for a in (20000, 100):
            for cw in (2000, -2000):
                c, _ = Cases2D.both(self, "B3", T15.sc2d(ticks_total=300, yaw_accel_mrad_s2=a),
                                    T15.drive_log(300, v=2000, w=cw), exe)
                self.assertEqual(c["err"], "", "B3: the sanitizer reported: %s" % c["err"][:200])

    def test_b4_every_beam_at_its_maximum_and_the_trig_on_every_2_20th_angle(self):
        exe = driver(self, "B4", "ubsan")
        c, _ = Cases2D.both(self, "B4", T15.sc2d(ticks_total=50, goal=None), T15.drive_log(50), exe)
        self.assertEqual({x for row in c["T"] for x in row[7] + row[8]}, {10000}, "B4: a beam is not at 10000")
        angles = list(range(0, TURN, 1 << 20))
        p = subprocess.run([exe, "trig", tmpfile("".join("%d\n" % a for a in angles))], capture_output=True,
                           text=True, timeout=300)
        self.assertEqual((p.returncode, p.stderr), (0, ""), "B4: the sanitizer reported: %s" % p.stderr[:200])
        got = [tuple(int(x) for x in l.split(" ")) for l in p.stdout.strip().split("\n")]
        self.assertEqual([g[1:] for g in got], [M.sin_cos(a) for a in angles], "B4: the trig differs from the model")


# The two edge mutants (R357 item 1): each moves one edge of the footprint's person test by 1 um, in a copy of the
# headers; the text it replaces must occur exactly once in today's core (T-07: anchor a mutant on unique text).
EDGE_MUTANTS = {
    "E1": ("rear edge", "ap < -l ? -l - ap : 0", "ap < -l + 1 ? -l + 1 - ap : 0"),
    "E2": ("front edge", "ap > 0 ? ap :", "ap > -1 ? ap + 1 :"),
}


class EdgeMutants(unittest.TestCase):
    longMessage = False

    def mutant(self, tag):
        driver(self, tag)
        what, old, new = EDGE_MUTANTS[tag]
        d = os.path.join(TMP.name, "mut-" + tag)
        if not os.path.isdir(d):
            shutil.copytree(INCLUDE, d)
        core = os.path.join(d, "sim_core.h")
        with open(core, encoding="utf-8") as f:
            text = f.read()
        if new not in text:
            self.assertEqual(text.count(old), 1, "%s: the %s text is not once in the core: %r" % (tag, what, old))
            with open(core, "w", encoding="utf-8") as f:
                f.write(text.replace(old, new, 1))
        exe, err = build(d, "sim_core2d_host_" + tag)
        self.assertIsNotNone(exe, "%s: the mutant did not build: %s" % (tag, err))
        return exe

    def caught(self, tag, sc, log):
        exe = self.mutant(tag)
        offs = offsets()
        p = subprocess.run([exe, "meets", tmpfile("".join("%d 0 0 250000\n" % d for d in offs))], capture_output=True,
                           text=True, timeout=120)
        x5 = p.stdout.split() != ["1" if M.in_footprint(5000000, 5000000 + d) else "0" for d in offs]
        r, res = m_run(sc, log)
        end = first_difference(tag, "", c_run(exe, sc, log), r, res) is not None
        self.assertEqual((x5, end), (True, True), "%s: the %s mutant survives (X5 caught: %s, end to end: %s)" % (
            tag, EDGE_MUTANTS[tag][0], x5, end))

    def test_e1_the_rear_edge_mutant_is_caught(self):
        # reversing from x0 = 3000 mm at accel 1000 to -1000 mm/s: x_k = 3e6 - 50 k (k + 1) um to tick 100, then
        # 10000 um a tick, so x_110 = 2395000 um; a person at 1795 mm is exactly at the rear edge at tick 110
        self.caught("E1", T15.sc2d(ticks_total=130, robot_start_mm=3000, person_x_mm=1795, person_appear_tick=0),
                    T15.drive_log(130, v=-1000))

    def test_e2_the_front_edge_mutant_is_caught(self):
        # forward from 1000 mm at accel 1000: x_19 = 1019000 um (T-15's C7), a person there is at the front edge
        self.caught("E2", T15.sc2d(ticks_total=60, person_x_mm=1019, person_appear_tick=0), T15.drive_log(60))


class Integers(unittest.TestCase):
    longMessage = False

    def test_i1_no_floating_point_in_the_core_headers(self):
        driver(self, "I1")
        p = subprocess.run(["python3", "-I", "-B", INT_CHECK], capture_output=True, text=True, timeout=120)
        self.assertEqual((p.returncode, p.stdout.strip().split("\n")[-1]), (0, "A6=PASS files=2"),
                         "I1: int_check.py: %s" % (p.stdout + p.stderr)[-300:])
        p = subprocess.run(["python3", "-I", "-B", INT_CHECK, "--planted"], capture_output=True, text=True,
                           timeout=120)
        self.assertEqual((p.returncode, p.stdout.strip().split("\n")[-1][:14]), (0, "PLANTED=PASS p"),
                         "I1: int_check.py --planted: %s" % (p.stdout + p.stderr)[-300:])


if __name__ == "__main__":
    unittest.main()
