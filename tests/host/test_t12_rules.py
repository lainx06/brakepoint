"""T-12 step 5 (NEXT 109 item 2; R385; plan sections 4-6): checker-v8-pre's rules K1, K7, K2, K3 and K4
(checker8/rules.py) on the host fixtures of tests/host/fixtures-t12/, against that folder's EXPECTED.txt.

A fixture is NAME.plan, a scenario file of the folder and the commands of a made-up live run (`open K`, `close K`,
`accept FROM TO EVERY V W`: one command every EVERY ticks from FROM to TO, V mm/s and W mrad/s; `fault K F2|F3|F8
SENT`, to the controller's process group 11; `run FAULT at_tick=N`, the RUN line's declared fault), or NAME.edit, one
change to the section of the fixture it names as base (`drop`, `set`, `insert`, below). Sections are made by
tests/host/sim_section2d_host.c (the T-17 driver: one live run through the core, printed as simd prints it, the T-07
form) and read through checker8's row gate (evidence_in.read_row) inside a made-up run, as
tests/host/test_t12_readers.py makes them. Also: no INCONCLUSIVE and no "does not apply" carries a margin (D2.11);
on 1D rows v8's K1, K2, K3 and K5 give checker-v7's results (checker/rules.py) with D2.11's margins added; and R385
item 15's one-sided sweep: K2's construction is never larger than a finely subdivided sweep of the plant's motion,
computed exactly, on the K2 fixtures and 2000 seeded turning cases.
"""

import hashlib
import importlib.util
import math
import os
import random
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOST = os.path.join(REPO, "host")
CHECKER8 = os.path.join(REPO, "checker8")
INCLUDE = os.path.join(REPO, "target", "include")
FIX = os.path.join(REPO, "tests", "host", "fixtures-t12")
FIX1D = os.path.join(REPO, "target", "tests", "fixtures")
CONTROLLER_SHA = "c" * 64
SIMD_SHA = "d" * 64
TMP = None
EXE = {}
M = {}
ROWS = {}
RULE_NAMES = ("K1", "K2", "K3", "K4", "K5", "K7")
SAMPLES = 16          # the sweep's samples per braking step
RAY_STEP = 1000       # um between the sweep's samples along the final ray
SEEDED = 2000         # R385 item 15


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    EXE["section"] = os.path.join(TMP.name, "sim_section2d_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE["section"],
                    os.path.join(REPO, "tests", "host", "sim_section2d_host.c")], check=True, capture_output=True,
                   timeout=120)
    if HOST not in sys.path:
        sys.path.insert(0, HOST)
    M["v8"] = load("t12_rules_v8_evidence_in", os.path.join(CHECKER8, "evidence_in.py"))
    M["e8"] = load("t12_rules_evidence8", os.path.join(HOST, "evidence8.py"))
    # checker8/rules.py imports geometry by name, as checker8's own programs do from their folder: the folder is on
    # sys.path only while it loads, so that no other test's import finds checker8's modules
    sys.path.insert(0, CHECKER8)
    try:
        M["r8"] = load("t12_rules_rules8", os.path.join(CHECKER8, "rules.py"))
    finally:
        sys.path.remove(CHECKER8)
    M["g"] = M["r8"].g
    M["r7"] = load("t12_rules_rules7", os.path.join(REPO, "checker", "rules.py"))
    M["th"] = M["v8"].load_thresholds()


def tearDownModule():
    TMP.cleanup()


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def text_lines(path):
    with open(path, encoding="ascii") as f:
        return [line for line in f.read().split("\n") if line and not line.startswith("#")]


def section(scn, entries, label="R"):
    """The live section the core prints for (scenario, entries): its lines, markers excluded."""
    ent = os.path.join(TMP.name, "entries-%s.txt" % hashlib.sha256("\n".join(entries).encode()).hexdigest()[:16])
    with open(ent, "w", encoding="ascii") as f:
        f.write("".join(e + "\n" for e in entries))
    p = subprocess.run([EXE["section"], "section", scn, ent, label], capture_output=True, text=True, timeout=300)
    lines = p.stdout.split("\n")[:-1]
    assert lines and lines[0] == "=== CRASHLAB BEGIN simd." + label, (scn, p.returncode, p.stderr[:200])
    return lines[1:-1]


def row_of(scn, lines, fault, label="R"):
    """checker8's row gate on a made-up one-row run: the row, or Refused raised."""
    s = sha(scn)
    run = ("RUN scenario=%s scenario_sha256=%s controller=reference controller_sha256=%s simd_sha256=%s fault=%s "
           "args=0" % (os.path.basename(scn), s, CONTROLLER_SHA, SIMD_SHA, fault))
    text = "\n".join([
        "=== CRASHLAB BEGIN runner." + label, run,
        "SPAWN simd_pid=10 controller_pid=11 controller_pgid=11 controller_tick=1 cred_uid=1000 cred_gid=1000 "
        "settypeid=ctl euid=-1 euid_open_errno=2 euid_devctl_errno=0",
        "EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=none killed_by_runner=1 group_gone=1 "
        "user_gone=1 escaped_pid=none escaped_pgid=none escaped_pgid_errno=0 controller_pgid_seen=11 "
        "escaped_gone=none user_probe_rc=0 user_probe_errno=0 timeout=0",
        "=== CRASHLAB END runner.%s rc=0" % label, "=== CRASHLAB BEGIN simd." + label] + list(lines) +
        ["=== CRASHLAB END simd.%s rc=0" % label, "=== CRASHLAB DONE rc=0"]) + "\n"
    man = "%s  stage/fixtures/%s\n%s  stage/bin/reference\n%s  stage/bin/simd\n" % (
        s, os.path.basename(scn), CONTROLLER_SHA, SIMD_SHA)
    v8 = M["v8"]
    return v8.read_row(M["e8"].parse(text, test_owner="lab_test"), man, label, M["th"], os.path.dirname(scn))


def plan_entries(lines):
    """(scenario file name, RUN fault text, entries for sim_section2d_host) of a plan's lines."""
    scenario, run, ents, seq = None, "none at_tick=none", [], 0
    for line in lines:
        f = line.split(" ")
        if f[0] == "scenario" and len(f) == 2:
            scenario = f[1]
        elif f[0] == "run" and len(f) == 3:
            run = " ".join(f[1:])
        elif f[0] in ("open", "close") and len(f) == 2:
            ents.append((int(f[1]), "%d %s" % (int(f[1]), f[0])))
        elif f[0] == "accept" and len(f) == 6:
            a, b, every, v, w = (int(x) for x in f[1:])
            for k in range(a, b + 1, every):
                seq += 1
                ents.append((k, "%d accept %d %d %d" % (k, seq, v, w)))
        elif f[0] == "fault" and len(f) == 4 and f[2] in ("F2", "F3", "F8"):
            ents.append((int(f[1]), "%d fault %s 11 %s" % (int(f[1]), f[2], f[3])))
        else:
            raise ValueError("a plan line: %r" % line)
    ents.sort(key=lambda e: e[0])   # stable: entries of one tick keep the plan's order
    return scenario, run, [e[1] for e in ents]


def one_line(lines, key, change):
    hits = [i for i, line in enumerate(lines) if line.split(" ")[:len(key)] == key]
    if len(hits) != 1:
        raise ValueError("the edit %r matches %d lines" % (change, len(hits)))
    return hits[0]


def apply_edit(lines, change):
    """One change: `drop TOKENS` removes the one line that starts with TOKENS; `set I VALUE TOKENS` sets that line's
    token I (0 = the line's kind) to VALUE, which must differ; `insert TOKENS | LINE` puts LINE after it."""
    f = change.split(" ")
    if f[0] == "drop":
        i = one_line(lines, f[1:], change)
        return lines[:i] + lines[i + 1:]
    if f[0] == "set":
        i = one_line(lines, f[3:], change)
        t = lines[i].split(" ")
        if t[int(f[1])] == f[2]:
            raise ValueError("the edit %r changes nothing" % change)
        t[int(f[1])] = f[2]
        return lines[:i] + [" ".join(t)] + lines[i + 1:]
    if f[0] == "insert":
        key, new = change[len("insert "):].split(" | ")
        i = one_line(lines, key.split(" "), change)
        return lines[:i + 1] + [new] + lines[i + 1:]
    raise ValueError("an edit: %r" % change)


def fixture_names():
    return sorted({f.rsplit(".", 1)[0] for f in os.listdir(FIX) if f.endswith((".plan", ".edit"))})


def fixture(name):
    """(scenario path, RUN fault text, section lines) of a fixture."""
    edit = os.path.join(FIX, name + ".edit")
    if os.path.exists(edit):
        body = text_lines(edit)
        if len(body) != 2 or not body[0].startswith("base "):
            raise ValueError("%s: an edit fixture is one base line and one change" % name)
        scn, run, lines = fixture(body[0][len("base "):])
        return scn, run, apply_edit(lines, body[1])
    scenario, run, ents = plan_entries(text_lines(os.path.join(FIX, name + ".plan")))
    scn = os.path.join(FIX, scenario)
    return scn, run, section(scn, ents)


def row(name):
    if name not in ROWS:
        scn, run, lines = fixture(name)
        ROWS[name] = row_of(scn, lines, run)
    return ROWS[name]


def results(r):
    return {name: fn(r, M["th"]["values"]) for name, fn in M["r8"].RULES}


def expectations():
    out = []
    for line in text_lines(os.path.join(FIX, "EXPECTED.txt")):
        f = line.split(" ")
        out.append((f[0], f[1], None if f[2] == "none" else f[2], dict(kv.split("=", 1) for kv in f[3:])))
    return out


def mismatch(res, verdict, keys):
    """"" when the result is as expected, else what differs."""
    if res["verdict"] != verdict:
        return "verdict %s, expected %s (reason: %s)" % (res["verdict"], verdict, res["reason"])
    for key, want in keys.items():
        if key == "margin":
            if want == "none":
                if res["margin"] is not None or not (res["margin_note"] or "").startswith("not applicable: "):
                    return "margin %r, note %r; expected a not-applicable note" % (res["margin"], res["margin_note"])
                continue
            unit = "ticks" if want.endswith("ticks") else "mm"
            got = res["margin"] and "%d%s" % (res["margin"]["value"], res["margin"]["unit"])
            if got != want or res["margin"]["unit"] != unit:
                return "margin %s, expected %s" % (got, want)
        elif key == "id":
            if res["margin"] is None or str(res["margin"].get("id")) != want:
                return "margin id %s, expected %s" % (res["margin"] and res["margin"].get("id"), want)
        elif key == "reason":
            if want.replace("_", " ") not in res["reason"]:
                return "reason %r does not say %r" % (res["reason"], want.replace("_", " "))
        elif str(res["facts"].get(key, "<absent>")).replace(" ", "_") != want:
            return "fact %s=%r, expected %s" % (key, res["facts"].get(key, "<absent>"), want)
    return ""


class Fixtures(unittest.TestCase):
    longMessage = False

    def test_every_fixture_is_listed(self):
        names = fixture_names()
        listed = {e[0] for e in expectations()}
        self.assertEqual(sorted(listed), names, "T12-R-listed: EXPECTED.txt and the fixtures differ")
        used = set()
        for name in names:
            if os.path.exists(os.path.join(FIX, name + ".edit")):
                body = text_lines(os.path.join(FIX, name + ".edit"))
                self.assertEqual(len(body), 2, "T12-R-listed: %s is not one base and one change" % name)
                self.assertIn(body[0][len("base "):], names, "T12-R-listed: %s's base is not a fixture" % name)
            else:
                used.add(plan_entries(text_lines(os.path.join(FIX, name + ".plan")))[0])
        scns = sorted(f for f in os.listdir(FIX) if f.endswith(".scn"))
        self.assertEqual(sorted(used), scns, "T12-R-listed: a scenario file no plan uses, or a plan's missing file")
        self.assertEqual(sorted(f for f in os.listdir(FIX) if not f.endswith((".scn", ".plan", ".edit"))),
                         ["EXPECTED.txt"], "T12-R-listed: a file of another kind in the folder")

    def test_every_fixture_passes_the_row_gate(self):
        for name in fixture_names():
            with self.subTest(fixture=name):
                try:
                    r = row(name)
                except M["v8"].Refused as e:
                    self.fail("T12-R-gate-%s: refused: %s" % (name, e))
                self.assertEqual(r["form"], "2d", "T12-R-gate-%s: not a 2D section" % name)

    def test_expected(self):
        for name, rule, verdict, keys in expectations():
            with self.subTest(fixture=name, rule=rule):
                res = dict(results(row(name)))[rule]
                why = mismatch(res, verdict, keys)
                self.assertEqual(why, "", "T12-R-%s-%s: %s" % (name, rule, why))


class Margins(unittest.TestCase):
    longMessage = False

    def check(self, tag, res):
        if res["verdict"] in (None, "INCONCLUSIVE"):
            self.assertTrue(res["margin"] is None and res["margin_note"] is None,
                            "%s: %s %s carries a margin or a note: %r %r" % (
                                tag, res["rule"], res["verdict"], res["margin"], res["margin_note"]))
        else:
            self.assertTrue((res["margin"] is None) != (res["margin_note"] is None),
                            "%s: %s %s has %r and %r (exactly one needed)" % (
                                tag, res["rule"], res["verdict"], res["margin"], res["margin_note"]))
            if res["margin"] is None:
                self.assertTrue(res["margin_note"].startswith("not applicable: "), "%s: %s note %r" % (
                    tag, res["rule"], res["margin_note"]))
            else:
                m = res["margin"]
                self.assertEqual(sorted(m), ["id", "unit", "value"] if res["rule"] == "K7" else ["unit", "value"],
                                 "%s: %s margin %r" % (tag, res["rule"], m))
                self.assertIsInstance(m["value"], int, "%s: %s margin %r" % (tag, res["rule"], m))
                self.assertEqual(m["unit"], "ticks" if res["rule"] in ("K3", "K4") else "mm",
                                 "%s: %s margin %r" % (tag, res["rule"], m))

    def test_no_margin_without_a_verdict(self):
        seen = set()
        for name in fixture_names():
            for rule, res in results(row(name)).items():
                with self.subTest(fixture=name, rule=rule):
                    seen.add(res["verdict"])
                    self.check("T12-R-margins-%s" % name, res)
        self.assertEqual(seen, {None, "PASS", "FAIL", "INCONCLUSIVE"}, "T12-R-margins: the fixtures miss a verdict")


ONE_D = (   # 1D rows of the committed fixtures: (case, scenario, RUN fault, plan lines, an edit or None)
    ("cruise", "f1.scn", "none at_tick=none", ["open 1", "accept 1 696 5 2000 0"], None),
    ("brake", "f1.scn", "none at_tick=none", ["open 1", "accept 1 301 5 2000 0", "accept 304 696 5 0 0"], None),
    ("late", "f1.scn", "none at_tick=none", ["open 1", "accept 1 496 5 2000 0", "accept 500 696 5 0 0"], None),
    ("f2", "f1.scn", "F2 at_tick=250", ["open 1", "accept 1 246 5 2000 0", "fault 250 F2 1"], None),
    # the plant takes no command after F2: a robot still driving after the lease is an edit (tick 299 has v 1120000)
    ("f2-held-edit", "f1.scn", "F2 at_tick=250", ["open 1", "accept 1 246 5 2000 0", "fault 250 F2 1"],
     "set 3 1120000 TRACE 300"),
    ("f3-short", "f1.scn", "F3 at_tick=695", ["open 1", "accept 1 691 5 2000 0", "fault 695 F3 1"], None),
    ("no-person", "f0.scn", "none at_tick=none", ["open 1", "accept 1 396 5 2000 0"], None),
)


class OneD(unittest.TestCase):
    longMessage = False

    def test_v7_results_on_1d_rows(self):
        r7, r8 = M["r7"], M["r8"]
        seen = set()
        for case, scenario, run, plan, change in ONE_D:
            scn = os.path.join(FIX1D, scenario)
            _, _, ents = plan_entries(["scenario " + scenario] + plan)
            lines = section(scn, ents)
            r = row_of(scn, apply_edit(lines, change) if change else lines, run)
            self.assertEqual(r["form"], "t07", "T12-R-1d-%s: not a 1D section of the T-07 form" % case)
            new = results(r)
            for rule in ("K1", "K2", "K3", "K5"):
                with self.subTest(case=case, rule=rule):
                    old = getattr(r7, rule.lower())(r, M["th"]["values"])
                    got = {k: new[rule][k] for k in old}
                    self.assertEqual(got, old, "T12-R-1d-%s-%s: v8 %r, v7 %r" % (case, rule, got, old))
                    seen.add((rule, old["verdict"]))
                    Margins.check(self, "T12-R-1d-%s" % case, new[rule])
            self.assertIsNone(new["K7"]["verdict"], "T12-R-1d-%s-K7: applies to a 1D row" % case)
        self.assertTrue({("K1", "PASS"), ("K1", "FAIL"), ("K2", "PASS"), ("K2", "FAIL"), ("K3", "PASS"),
                         ("K3", "FAIL"), ("K3", "INCONCLUSIVE"), ("K3", None)} <= seen,
                        "T12-R-1d: the 1D cases miss a verdict: %r" % sorted(seen, key=str))


# D2.11's K1 and K7 clearances (checker8/geometry.py person_clearance, polygon_clearance) against float readings of the
# same distances: the exact value is the float distance rounded down, and no pair of sampled boundary points is closer.
class Clearance(unittest.TestCase):
    longMessage = False

    def test_person_clearance(self):
        g = M["g"]
        rng = random.Random(1211)
        apart = 0
        for n in range(3000):
            a, b, r = rng.randint(-2000000, 1500000), rng.randint(-1500000, 1500000), rng.randint(0, 1000000)
            got = g.person_clearance(a, b, r)
            if g.person_meets(a, b, r):
                self.assertEqual(got, 0, "T12-R-clearance-person-%d: %d where they meet" % (n, got))
                continue
            apart += 1
            ea = a if a > 0 else (-g.L - a if a < -g.L else 0)
            eb = abs(b) - g.H if abs(b) > g.H else 0
            want = math.hypot(ea, eb) - r
            self.assertTrue(got <= want + 1e-6 and want < got + 1, "T12-R-clearance-person-%d: %d for %r" % (
                n, got, want))
        self.assertGreater(apart, 1000, "T12-R-clearance-person: only %d cases apart" % apart)

    def test_polygon_clearance(self):
        g = M["g"]
        rng = random.Random(1212)
        apart = 0
        rect = ((-g.L, -g.H), (0, -g.H), (0, g.H), (-g.L, g.H))
        for n in range(1000):
            cx, cy, rad = rng.randint(1000, 4000), rng.randint(1000, 4000), rng.randint(200, 1500)
            angles = sorted(rng.sample(range(360), rng.randint(3, 6)))
            poly = [(cx + round(rad * math.cos(math.radians(t))), cy + round(rad * math.sin(math.radians(t))))
                    for t in angles]
            if not convex_ccw(poly):
                continue
            poly = [(px * 1000, py * 1000) for px, py in poly]
            x, y, th = rng.randint(0, 5000000), rng.randint(0, 5000000), rng.randrange(g.TURN)
            got = g.polygon_clearance(poly, x, y, th)
            if g.polygon_meets(poly, x, y, th):
                self.assertEqual(got, 0, "T12-R-clearance-polygon-%d: %d where they meet" % (n, got))
                continue
            apart += 1
            m = [g.frame(vx, vy, x, y, th) for vx, vy in poly]
            want = min([point_segment(p, m) for p in rect] + [point_segment(p, rect) for p in m])
            sampled = min(math.dist(p, q) for p in boundary(m, 20) for q in boundary(rect, 20))
            self.assertTrue(got <= want + 1e-6 and want < got + 1 and got <= sampled + 1e-6,
                            "T12-R-clearance-polygon-%d: %d, float %r, sampled %r" % (n, got, want, sampled))
        self.assertGreater(apart, 300, "T12-R-clearance-polygon: only %d cases apart" % apart)


def convex_ccw(poly):
    n = len(poly)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
        if (bx - ax) * (cy - by) - (by - ay) * (cx - bx) <= 0:
            return False
    return len(set(poly)) == n


def point_segment(p, pts):
    """The float distance from p to the closed polygon pts's nearest edge."""
    best = None
    for i in range(len(pts)):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / float(dx * dx + dy * dy)))
        d = math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)
        best = d if best is None else min(best, d)
    return best


def boundary(pts, per_edge):
    out = []
    for i in range(len(pts)):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
        out += [(ax + (bx - ax) * j / per_edge, ay + (by - ay) * j / per_edge) for j in range(per_edge)]
    return out

# --- R385 item 15: the one-sided sweep -------------------------------------------------------------------------------

def sample_meets(g, cx, cy, r, xm, ym, theta, m):
    """Whether the footprint with its front centre at (xm / m, ym / m) um and heading theta meets the person's circle:
    the test of "Footprint and contact" on exact fractions (everything multiplied by m x 2^30)."""
    s, c = g.sin_cos(theta % g.TURN)
    dx, dy = cx * m - xm, cy * m - ym
    a = dx * c + dy * s
    b = dy * c - dx * s
    lim = g.L * m * g.Q30
    ea = a if a > 0 else (-lim - a if a < -lim else 0)
    hb = g.H * m * g.Q30
    eb = abs(b) - hb if abs(b) > hb else 0
    rr = r * m * g.Q30
    return ea * ea + eb * eb <= rr * rr


def near(cx, cy, reach, x0, y0, x1, y1):
    """Whether the segment from (x0, y0) to (x1, y1) comes within `reach` um of (cx, cy) (exact)."""
    dx, dy, ux, uy = x1 - x0, y1 - y0, cx - x0, cy - y0
    n, t = dx * dx + dy * dy, ux * dx + uy * dy
    if n == 0 or t <= 0:
        return ux * ux + uy * uy <= reach * reach
    if t >= n:
        return (cx - x1) ** 2 + (cy - y1) ** 2 <= reach * reach
    cross = dx * uy - dy * ux
    return cross * cross <= reach * reach * n


def sweep_before(g, person, x, y, th, v, w, dv_brk, dw, limit):
    """The first sample of the plant's braking motion (the front centre on the straight line from each pose to the
    next, the heading turned linearly, SAMPLES per step; then the final ray every RAY_STEP um) at a distance along the
    path below `limit` (None: no limit) at which the footprint meets the person, as that distance (a fraction
    (num, den)); None when there is none. `limit` None searches the ray only while it can still reach the person."""
    cx, cy, r = person
    reach = r + 650001                       # the footprint lies within 650000 um of its front centre
    dist = 0
    while v != 0 or w != 0:
        v1, w1 = g.next_velocity(v, 0, 0, dv_brk), g.next_velocity(w, 0, dw, dw)
        d = v1 // 100
        if limit is not None and dist >= limit:
            return None
        x1, y1, th1 = g.pose_step(x, y, th, v1, w1)
        if near(cx, cy, reach, x, y, x1, y1):
            turn = w1 // 100
            for i in range(SAMPLES):
                at = (dist * SAMPLES + i * d, SAMPLES)
                if limit is not None and at[0] >= limit * SAMPLES:
                    break
                xm, ym = x * SAMPLES + i * (x1 - x), y * SAMPLES + i * (y1 - y)
                if sample_meets(g, cx, cy, r, xm, ym, (th * SAMPLES + i * turn + SAMPLES // 2) // SAMPLES, SAMPLES):
                    return at
        dist += d
        x, y, th, v, w = x1, y1, th1, v1, w1
    s, c = g.sin_cos(th)
    # the ray: the front centre at (x, y) + u x (c, s) / 2^30; sample u where the front centre is within reach
    a = (cx - x) * c + (cy - y) * s          # the person's distance along the ray, x 2^30
    lo = max(0, (a - reach * g.Q30) // g.Q30)
    hi = (a + reach * g.Q30) // g.Q30 + 1
    if limit is not None:
        hi = min(hi, limit - dist)
    u = lo
    while u < hi:
        if sample_meets(g, cx, cy, r, x * g.Q30 + u * c, y * g.Q30 + u * s, th, g.Q30):
            return (dist + u, 1)
        u += RAY_STEP
    return None


class Sweep(unittest.TestCase):
    longMessage = False

    def one(self, tag, person, x, y, th, v, w, dv_brk, dw):
        """K2's construction against the sweep: no sample of the motion before the construction's gap meets the
        person (so the construction is never the larger); returns the construction's gap."""
        g, r8 = M["g"], M["r8"]
        gap = r8.stopping_gap(person, x, y, th, v, w, dv_brk, dw)
        hit = sweep_before(g, person, x, y, th, v, w, dv_brk, dw, gap)
        self.assertIsNone(hit, "%s: the construction's gap is %s um, but the sweep meets the person at %s um "
                               "(pose %d %d %d, v %d, w %d, person %r)" % (
                                   tag, gap, hit and "%d/%d" % hit, x, y, th, v, w, person))
        return gap

    def test_on_the_k2_fixtures(self):
        r8 = M["r8"]
        met = 0
        for name in [n for n in fixture_names() if n.startswith("k2-") and not n.endswith("-edit")] + ["k4-person"]:
            rw = row(name)
            first = r8.k2_report_tick(rw)
            if first is None:
                continue
            sc = rw["sc"]
            for t in rw["trace"][first:]:
                k = t[r8.TICK]
                gap = self.one("T12-R-sweep-%s-%d" % (name, k), r8.person_of(rw), *r8.pose(rw, k), max(t[r8.V], 0),
                               r8.yaw(rw, k), sc["brake_mm_s2"] * 10, M["g"].yaw_step(sc["yaw_accel_mrad_s2"]))
                met += gap is not None
        self.assertGreater(met, 1000, "T12-R-sweep-fixtures: only %d ticks whose path meets the person" % met)

    def test_on_seeded_turning_cases(self):
        g = M["g"]
        rng = random.Random(1215)
        turning = 0
        for n in range(SEEDED):
            x, y = 50000000, 50000000
            th = rng.randrange(g.TURN)
            v = 10000 * rng.randint(0, 200)
            w = 200 * rng.randint(-1367130000 // 200, 1367130000 // 200)
            if n % 10 == 0:
                w = 0                                        # straight, at a heading off the quarter turns
            dv_brk = 100 * rng.randint(1, 200)
            dw = g.yaw_step(100 * rng.randint(10, 200))
            r = 1000 * rng.randint(0, 1000)
            ahead = rng.randint(0, 3000000)
            side = rng.randint(-(g.H + r + 1500000), g.H + r + 1500000)
            s, c = g.sin_cos(th)
            person = (x + (ahead * c - side * s) // g.Q30, y + (ahead * s + side * c) // g.Q30, r)
            gap = self.one("T12-R-sweep-seed-%d" % n, person, x, y, th, v, w, dv_brk, dw)
            turning += w != 0 and gap is not None
        self.assertGreater(turning, SEEDED // 4, "T12-R-sweep-seeded: only %d turning cases meet the person" % turning)


if __name__ == "__main__":
    unittest.main()
