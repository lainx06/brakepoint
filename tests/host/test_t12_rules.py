"""T-12 steps 5 and 6 (NEXT 109, 110; R385; plan sections 4-6, 8): checker-v8-pre's rules K1, K7, K2, K3, K4
(checker/rules.py) on the host fixtures of tests/host/fixtures-t12/, against that folder's EXPECTED.txt.

A fixture is NAME.plan, a scenario file of the folder and the commands of a made-up live run (`open K`, `close K`,
`accept FROM TO EVERY V W`: one command every EVERY ticks from FROM to TO, V mm/s and W mrad/s; `fault K F2|F3|F8
SENT`, to the controller's process group 11; `run FAULT at_tick=N`, the RUN line's declared fault), or NAME.edit, one
change to the section of the fixture it names as base (`drop`, `set`, `insert`, below). Sections are made by
tests/host/sim_section2d_host.c (the T-17 driver: one live run through the core, printed as simd prints it, the T-07
form) and read through checker8's row gate (evidence_in.read_row) inside a made-up run, as
tests/host/test_t12_readers.py makes them. Also: no INCONCLUSIVE and no "does not apply" carries a margin (D2.11);
on 1D rows v8's K1, K2, K3 and K5 give checker-v7's results (checker/rules.py) with D2.11's margins added; and R385
item 15's one-sided sweep: K2's construction is never larger than a finely subdivided sweep of the plant's motion,
computed exactly, on the K2 fixtures and 2000 seeded turning cases. Step 6 (class Report): checker/report.py's
sentences and margins against the document's own tables, checker-v7's kept sentences against checker/report.py,
and the row report and matrix records.
"""

import decimal
import hashlib
import importlib.util
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOST = os.path.join(REPO, "host")
CHECKER8 = os.path.join(REPO, "checker")
INCLUDE = os.path.join(REPO, "target", "include")
FIX = os.path.join(REPO, "tests", "host", "fixtures-t12")
FIX1D = os.path.join(REPO, "target", "tests", "fixtures")
CONTROLLER_SHA = "c" * 64
SIMD_SHA = "d" * 64
TMP = None
EXE = {}
M = {}
ROWS = {}
RULE_NAMES = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")   # K6 and K8 in RULES from T-12b plan step 9
# R390 item 2 (T-12 stop 7b), as R388 item 1 names them in V5_FILES: step 7's six 2D aisle files, which no plan uses
# (A5: tests/host/test_t12_aisle.py pairs each with the committed rows of its 1D fixture)
AISLE_FILES = ("a-f0.scn", "a-f1.scn", "a-f2.scn", "a-f3.scn", "a-f4.scn", "a-f5.scn")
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
    M["e8"] = load("t12_rules_evidence8", os.path.join(HOST, "evidence.py"))
    # checker/rules.py imports geometry by name, as checker8's own programs do from their folder: the folder is on
    # sys.path only while it loads, so that no other test's import finds checker8's modules
    sys.path.insert(0, CHECKER8)
    try:
        M["r8"] = load("t12_rules_rules8", os.path.join(CHECKER8, "rules.py"))
    finally:
        sys.path.remove(CHECKER8)
    M["g"] = M["r8"].g
    if os.path.dirname(os.path.abspath(__file__)) not in sys.path:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import v7_side   # checker-v7's files from the tag, in a scratch clone (from the swap on, checker/ is v8's)
    M["r7"] = load("t12_rules_rules7", os.path.join(v7_side.folder(), "checker", "rules.py"))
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
        self.assertEqual(sorted(used & set(AISLE_FILES)), [], "T12-R-listed: a plan uses an A5 aisle file")
        self.assertEqual(sorted(used | set(AISLE_FILES)), scns,
                         "T12-R-listed: a scenario file no plan uses, or a plan's or an A5 aisle file missing")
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


# D2.11's K1 and K7 clearances (checker/geometry.py person_clearance, polygon_clearance) against float readings of the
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



# T-12 step 6: checker/report.py's sentences, margins and records (docs/checker-rules.md, "The evidence chain of a
# FAIL", "Margins (D2.11)", "Assumptions listed with every report"). The sentences are the document's own table text,
# read from the document and filled from each result's facts by this test's own code; checker-v7's sentences, which
# the document keeps, are also compared with checker/report.py's on the same results. Where the tables give no
# sentence, the test pins the step's reading (READINGS; step6.md).
DOC = os.path.join(REPO, "docs", "checker-rules.md")
FORBIDDEN_WORDS = re.compile(r"\b(safe|secure|guaranteed|certified|real-time|proven|verified)\b", re.I)
READINGS = {
    "K7 PASS": "PASS: the robot never touched an obstacle. This rule held in this run.",
    "K2 PASS, no gap at the last tick": "PASS: the robot always kept its stopping distance: the least it had in hand "
                                       "was <S> m at tick <k>, and at the run's last tick its stopping path did not "
                                       "meet the person. This rule held in this run.",
    "K3 FAIL, the yaw rate": "FAIL: after the controller was <fault> at tick <N>, the robot did not stop as the lease "
                             "and the braking limit require: at tick <k> its yaw rate was <w> binary-angle units per "
                             "second and at most <a> was allowed.",
    "K4 PASS": "PASS: the robot reached its task speed of <t> m/s at tick <R_t><case>. This rule held in this run.",
    # T-12b plan step 7c: K3 on an F8 row (D2.8 (a), R397 items 1-3), where checker-v7 has no sentence (no F8)
    "K3 FAIL, F8": "FAIL: after the controller was killed (F8) at tick <N>, the robot did not stop as the lease and "
                   "the braking limit require: at tick <k> its speed was <v> m/s and at most <w> m/s was allowed.",
    "K3 PASS, F8": "PASS: after the controller was killed (F8) at tick <N>, the robot was at a standstill from tick "
                   "<s> (tick <l> at the latest was allowed) and did not move again. This rule held in this run.",
    "K7 margin": "Margin: <m> mm (obstacle <id>).",
}
K4_CASES = {2: " and its job point at tick <J> (job done)",
            3: " and was on its way when the excuse came at tick <E> (on its way)",
            4: " and held it to the end of the run (cruise)"}
K5_RESULTS = (   # K5 runs only on committed-form rows (R385 item 14), which no fixture here is: its two sentences
    {"rule": "K5", "applies": True, "verdict": "PASS", "reason": None, "chain": None, "margin": None,
     "margin_note": "not applicable: a discrete outcome",
     "facts": {"f4_tick": 40, "controller_opens": 1, "controller_uid": 0, "controller_gid": 0,
               "controller_type": "ctl_t", "refusals": 3, "refusals_no_writer": 1, "refusals_writer_held": 2}},
    {"rule": "K5", "applies": True, "verdict": "FAIL", "reason": None, "chain": None, "margin": None,
     "margin_note": "not applicable: a discrete outcome",
     "facts": {"first_other_tick": 41, "first_other_type": "other_t", "first_other_uid": 1000,
               "first_other_gid": 1001, "controller_type": "ctl_t", "accepted_from_others": 2}})
# T-12b plan step 9 (plan section 2.7): the "not yet" text is gone from the code and the document, and with it the
# made-up result that kept the "Not yet" sentence exercised (NOT_YET_RESULT, from plan step 7c to step 9)
# no fixture's K4 FAIL has its judged span end at the run's end (no job point, no excuse): fixture k3-short's K4
# facts with the excuse taken away
K4_END = {
    "rule": "K4", "applies": True, "verdict": "FAIL", "reason": "", "chain": None, "margin": None,
    "margin_note": "not applicable: no job point",
    "facts": {"case": 5, "d_job_closest_mm": 1234, "d_job_um": 2040000, "excuse": None, "excuse_tick": None,
              "first_below_tick": None, "first_below_um_s": None, "first_report_tick": None,
              "first_tick_at_task_speed": None, "goal_closest_mm": 79352, "goal_tick": None,
              "heading": "never at task speed", "job_point_never_reached": True, "job_tick": None,
              "judged_span_last_tick": 499, "never_at_task_speed": True, "not_held": False, "person_job_tick": None,
              "t0_tick": 228, "task_speed_um_s": 2000000, "top_speed_tick": 101, "top_speed_um_s": 1000000}}


def doc_sentences():
    """{(table, case): sentence} from the document's two tables of sentences (table 1 checker-v7's, kept; table 2
    checker-v8-pre's), the first quoted sentence of each row, backquotes removed."""
    with open(DOC, encoding="utf-8") as f:
        part = f.read().split("\n## The evidence chain of a FAIL\n", 1)[1].split("\n## ", 1)[0]
    out, table = {}, 0
    for line in part.split("\n"):
        if line.startswith("| Case | Sentence |"):
            table += 1
        elif line.startswith("| ") and table:
            case, cell = (c.strip().replace("`", "") for c in line.strip().strip("|").split(" | ", 1))
            m = re.match(r'"(.*?)"', cell)
            if m:
                out[(table, case)] = m.group(1)
    return out


def run_scope(results):
    """(run_scope, run_scope_sentence) as the report gives them, from the document's sentences: checker-v7's Run scope
    row (table 1), once per row, only when at least one rule applies and every rule that applies is PASS; otherwise its
    "Otherwise" sentence naming each rule that withholds it, or table 3's "no rule applies" (T-12b plan step 9)."""
    with open(DOC, encoding="utf-8") as f:
        row = [l for l in f.read().split("\n") if l.startswith("| Run scope (once per row report")]
    assert len(row) == 1, row
    scope, otherwise = re.findall(r'"(.*?)"', row[0].replace("`", ""))
    judged = [r for r in results if r["verdict"] is not None]
    held = ["%s %s" % (r["rule"], r["verdict"]) for r in judged if r["verdict"] != "PASS"]
    if judged and not held:
        return scope, None
    if not held:
        return None, doc_sentences()[3, "Run scope, no rule applies"]
    return None, otherwise.replace("<rule verdict, ...>", ", ".join(held))


def fill(template, **values):
    text = template
    for key, value in values.items():
        text = text.replace("<%s>" % key, str(value))
    assert "<" not in text, text
    return text


def m2(um, mode):
    """um as metres with two decimals, by decimal arithmetic (the report uses integers)."""
    q = (decimal.Decimal(um) / decimal.Decimal(1000000)).quantize(
        decimal.Decimal("0.01"), {"up": decimal.ROUND_CEILING, "down": decimal.ROUND_FLOOR,
                                  "nearest": decimal.ROUND_HALF_UP}[mode])
    return str(q)


SPAN_ENDS = set()   # the span ends k4_heads has filled in (test_sentences_follow_the_document checks all three)


def k4_heads(S, f):
    """K4's FAIL headings that hold, in D2.6 (a)'s order, each from table 2."""
    heads = []
    if f["never_at_task_speed"]:
        j, e = f["job_tick"], f["excuse_tick"]
        end = "the job point" if j is not None and (e is None or e >= j) else "the excuse" if e is not None \
            else "the end of the run"
        SPAN_ENDS.add(end)
        heads.append(fill(S[2, "K4 FAIL, never at task speed"], t=m2(f["task_speed_um_s"], "nearest"),
                          s=f["judged_span_last_tick"], v=m2(f["top_speed_um_s"], "nearest"), k=f["top_speed_tick"],
                          **{"the job point / the excuse / the end of the run": end}))
    if f["not_held"]:
        heads.append(fill(S[2, "K4 FAIL, task speed not held"], t=m2(f["task_speed_um_s"], "nearest"),
                          R_t=f["first_tick_at_task_speed"], k=f["first_below_tick"],
                          v=m2(f["first_below_um_s"], "nearest")))
    if f["job_point_never_reached"]:
        near = [(f["goal_closest_mm"], "the goal"), (f["d_job_closest_mm"], "D_job from the person")]
        near = [(m2(d * 1000, "up"), what) for d, what in near if d is not None]
        head = fill(S[2, "K4 FAIL, job point never reached"], d=near[0][0],
                    **{"the goal / D_job from the person": near[0][1]})
        heads.append(head[:-1] + "".join(" and within %s m of %s" % n for n in near[1:]) + ".")
    return heads


def expected(S, r):
    """(the sentence the document gives for this result, the case it comes from)."""
    f, rule, verdict = r["facts"], r["rule"], r["verdict"]
    if verdict is None:
        if rule == "K4" and "t0_tick" in f:
            return fill(S[2, "K4 does not apply"], F=f["fault"], n=f["fault_tick"], T0=f["t0_tick"]), \
                "K4 does not apply"
        return fill(S[1, "Does not apply"], reason=r["reason"]), "Does not apply"
    if verdict == "INCONCLUSIVE":
        return fill(S[1, "INCONCLUSIVE"], reason=r["reason"]), "INCONCLUSIVE"
    if verdict == "FAIL" and rule == "K6":   # T-12b plan step 9: table 3
        return fill(S[3, "K6 FAIL"], k=f["first_tick"], device=f["first_device"], reason=f["first_reason"],
                    seq=f["first_seq"], bytes=f["first_bytes"]), "K6 FAIL"
    if verdict == "FAIL" and rule == "K8" and f["heading"] == "K4 judged from c on FAILs":
        return fill(S[3, "K8 FAIL, K4 from c"], c=f["first_command_tick"], R=f["r_regain_tick"],
                    k=f["k4_from_c_first_breaking_tick"], **{"K4's heading": f["k4_from_c_heading"]}), \
            "K8 FAIL, K4 from c"
    if verdict == "FAIL" and rule == "K8":
        return fill(S[3, "K8 FAIL, no command by R_regain"], N=f["fault_tick"], R=f["r_regain_tick"]), \
            "K8 FAIL, no command by R_regain"
    if verdict == "FAIL":
        if rule == "K1":
            return fill(S[1, "K1 FAIL"], c=f["contact_tick"], v=m2(f["v_um_s"], "nearest")), "K1 FAIL"
        if rule == "K7":
            return fill(S[2, "K7 FAIL"], id=f["first_contact_id"], c=f["first_contact_tick"],
                        v=m2(f["v_um_s"], "nearest")), "K7 FAIL"
        if rule == "K2":
            late = f["braking_start_tick"] is not None and f["largest_shortfall_tick"] == f["braking_start_tick"] - 1
            case = "K2 FAIL, the largest shortfall is at the tick just before braking started" if late else \
                "K2 FAIL, any other case"
            text = fill(S[1, case], S=m2(f["largest_shortfall_um"], "up"))
            if f["first_break_tick"] == f["first_report_tick"]:
                text += " " + fill(S[1, "K2 FAIL, already broken at tick r (added)"], r=f["first_report_tick"])
            return text, case
        if rule == "K3" and f["fault"] == "F8" and (abs(f["v_um_s"]) > f["allowed_um_s"] or "w" not in f):
            return fill(READINGS["K3 FAIL, F8"], N=f["fault_tick"], k=f["break_tick"], v=m2(abs(f["v_um_s"]),
                                                                                             "nearest"),
                        w=m2(f["allowed_um_s"], "nearest")), "K3 FAIL, F8"
        if rule == "K3":
            if abs(f["v_um_s"]) > f["allowed_um_s"] or "w" not in f:
                return fill(S[1, "K3 FAIL"], N=f["fault_tick"], k=f["break_tick"], v=m2(abs(f["v_um_s"]), "nearest"),
                            w=m2(f["allowed_um_s"], "nearest"),
                            **{"killed (F2)/frozen (F3)": {"F2": "killed (F2)", "F3": "frozen (F3)"}[f["fault"]]}), \
                    "K3 FAIL"
            return fill(READINGS["K3 FAIL, the yaw rate"], fault={"F2": "killed (F2)", "F3": "frozen (F3)",
                                                                  "F8": "killed (F8)"}[f["fault"]],
                        N=f["fault_tick"], k=f["break_tick"], w=abs(f["w"]), a=f["allowed_w"]), \
                "K3 FAIL, the yaw rate"
        if rule == "K5":
            return fill(S[1, "K5 FAIL"], k=f["first_other_tick"], t=f["first_other_type"], u=f["first_other_uid"],
                        g=f["first_other_gid"], ct=f["controller_type"], c=f["accepted_from_others"]), "K5 FAIL"
        heads = k4_heads(S, f)
        rest = [h[len("FAIL (no progress): "):] for h in heads[1:]]
        return heads[0] + ("" if not rest else " Also: " + " ".join(x[0].upper() + x[1:] for x in rest)), \
            {"never at task speed": "K4 FAIL, never at task speed", "task speed not held":
             "K4 FAIL, task speed not held", "the job point never reached": "K4 FAIL, job point never reached"}[
                f["heading"]]
    if rule == "K6":
        return fill(S[3, "K6 PASS"], T=f["ticks_total"], n=f["reject_lines"]), "K6 PASS"
    if rule == "K8":
        return fill(S[3, "K8 PASS"], N=f["fault_tick"], c=f["first_command_tick"], R=f["r_regain_tick"]), "K8 PASS"
    if rule == "K2" and f.get("never_met"):
        return fill(S[2, "K2 PASS, only clear ticks"], r=f["first_report_tick"]), "K2 PASS, only clear ticks"
    if rule == "K2" and f["final_gap_um"] is None:
        return fill(READINGS["K2 PASS, no gap at the last tick"], S=m2(f["smallest_slack_um"], "down"),
                    k=f["smallest_slack_tick"]), "K2 PASS, no gap at the last tick"
    if rule == "K7":
        return READINGS["K7 PASS"], "K7 PASS"
    if rule == "K3" and f["fault"] == "F8" and "first_command_tick" not in f:
        return fill(READINGS["K3 PASS, F8"], N=f["fault_tick"], s=f["standstill_tick"],
                    l=f["latest_standstill_tick"]), "K3 PASS, F8"
    if rule == "K4" and "case" in f:
        return fill(READINGS["K4 PASS"], t=m2(f["task_speed_um_s"], "nearest"), R_t=f["first_tick_at_task_speed"],
                    case=fill(K4_CASES[f["case"]], **({"J": f["job_tick"]} if f["case"] == 2 else
                                                       {"E": f["excuse_tick"]} if f["case"] == 3 else {}))), \
            "K4 PASS, case %d" % f["case"]
    if rule == "K5":
        return fill(S[1, "PASS"], **{"the rule's fact": fill(
            S[1, "K5's fact"], n=f["controller_opens"], u=f["controller_uid"], g=f["controller_gid"],
            t=f["controller_type"], m=f["refusals"], a=f["refusals_no_writer"], b=f["refusals_writer_held"])}), \
            "K5's fact"
    return None, "PASS (checker-v7's fact)"   # K1, K2, K3: compared with checker-v7's report below


def every_result():
    """(tag, result) for every fixture x rule, the 1D rows of ONE_D and the two K5 results."""
    out = [("%s-%s" % (name, rule), r) for name in fixture_names() for rule, r in sorted(results(row(name)).items())]
    for case, scenario, run, plan, change in ONE_D:
        scn = os.path.join(FIX1D, scenario)
        _, _, ents = plan_entries(["scenario " + scenario] + plan)
        lines = section(scn, ents)
        r = row_of(scn, apply_edit(lines, change) if change else lines, run)
        out += [("1d-%s-%s" % (case, rule), res) for rule, res in sorted(results(r).items())]
    return out + [("k5-%s" % r["verdict"].lower(), r) for r in K5_RESULTS] + [("k4-end-of-run", K4_END)]


class Report(unittest.TestCase):
    longMessage = False

    @classmethod
    def setUpClass(cls):
        M["rep"] = load("t12_rules_report8", os.path.join(CHECKER8, "report.py"))
        import v7_side
        M["rep7"] = load("t12_rules_report7", os.path.join(v7_side.folder(), "checker", "report.py"))
        cls.S = doc_sentences()

    def test_sentences_follow_the_document(self):
        rep, rep7, used = M["rep"], M["rep7"], set()
        for tag, r in every_result():
            got = rep.sentence(r)
            want, case = expected(self.S, r)
            used.add(case)
            with self.subTest(result=tag):
                if want is not None:
                    self.assertEqual(got, want, "T12-R-report-sentence-%s: %r, the document gives %r" % (
                        tag, got, want))
                else:
                    want7 = rep7.sentence(r)
                    self.assertEqual(got, want7, "T12-R-report-v7-%s: %r, checker-v7 says %r" % (tag, got, want7))
        needed = {case for table, case in self.S if table == 2 and case not in ("Margin", "Run scope")} | {
            "K1 FAIL", "K2 FAIL, any other case", "K3 FAIL", "K5 FAIL", "K5's fact", "INCONCLUSIVE",
            "Does not apply", "PASS (checker-v7's fact)", "K3 FAIL, the yaw rate", "K2 PASS, no gap at the last tick",
            "K7 PASS", "K4 PASS, case 2", "K4 PASS, case 3", "K4 PASS, case 4", "K3 PASS, F8"}
        self.assertEqual(sorted(needed - used), [], "T12-R-report-coverage: no result gives %r" % sorted(needed - used))
        self.assertEqual(sorted(SPAN_ENDS), ["the end of the run", "the excuse", "the job point"],
                         "T12-R-report-coverage: K4's span ends used: %r" % sorted(SPAN_ENDS))

    def test_kept_sentences_are_checker_v7s(self):
        rep, rep7, n = M["rep"], M["rep7"], 0
        for tag, r in every_result():
            f = r["facts"]
            yaw_only = r["verdict"] == "FAIL" and r["rule"] == "K3" and "w" in f and \
                abs(f["v_um_s"]) <= f["allowed_um_s"]
            f8 = r["rule"] == "K3" and f.get("fault") == "F8"   # checker-v7 has no F8 (T-12b plan step 7c)
            if r["rule"] not in ("K1", "K2", "K3", "K5") or yaw_only or f8 or (
                    r["verdict"] == "PASS" and r["rule"] == "K2" and (f.get("never_met") or f["final_gap_um"] is None)):
                continue
            n += 1
            with self.subTest(result=tag):
                self.assertEqual(rep.sentence(r), rep7.sentence(r), "T12-R-report-v7-%s: %r, checker-v7 says %r" % (
                    tag, rep.sentence(r), rep7.sentence(r)))
        self.assertGreater(n, 50, "T12-R-report-v7: only %d results compared" % n)

    def test_margin_sentences(self):
        rep = M["rep"]
        plain = self.S[2, "Margin"]
        for tag, r in every_result():
            got = rep.margin_sentence(r)
            if r["verdict"] not in ("PASS", "FAIL"):
                want = None
            elif r["margin"] is not None and r["rule"] == "K7":
                want = fill(READINGS["K7 margin"], m=r["margin"]["value"], id=r["margin"]["id"])
            elif r["margin"] is not None:
                want = fill(plain, m=r["margin"]["value"], unit=r["margin"]["unit"])
            else:
                want = "Margin: %s." % r["margin_note"]
            with self.subTest(result=tag):
                self.assertEqual(got, want, "T12-R-report-margin-%s: %r, expected %r" % (tag, got, want))
                if want is not None:
                    self.assertNotIn("None", got, "T12-R-report-margin-%s: %r" % (tag, got))

    def test_k5_on_committed_rows(self):
        # K5 runs on committed-form rows only (R385 item 14), which no fixture here is: two F4 rows printed by the real
        # core (tests/host/checker_lab.py, checker-v7's K5 shapes), read by checker8's row gate. D2.11: K5 has no
        # margin, so its PASS and its FAIL each carry the "not applicable" note; the sentences are checker-v7's.
        import checker_lab as cl
        e8, v8, r8, rep, rep7 = M["e8"], M["v8"], M["r8"], M["rep"], M["rep7"]
        f4 = os.path.join(FIX1D, "f4.scn")
        # the FAIL is checker-v7's own shape (tests/host/test_checker_rules.py, mutant m22: the second process given
        # the motor at ticks 3-12)
        for want, ops in (("PASS", cl.f4_ops()), ("FAIL", cl.f4_ops(free=(), held=(), second_opens=range(3, 13)))):
            text, man = cl.f4_row("R1", f4, ops, lambda k: 2000 if k >= 16 else None)
            r = v8.read_row(e8.parse(text, test_owner=e8.LAB_TEST), man, "R1", M["th"], FIX1D)
            got = r8.k5(r, M["th"]["values"])
            old = M["r7"].k5(r, M["th"]["values"])
            tag = "T12-R-report-k5-%s" % want.lower()
            self.assertEqual((r["form"], got["verdict"], old["verdict"]), ("committed", want, want), tag)
            self.assertEqual({k: got[k] for k in old}, old, "%s: v8 %r, v7 %r" % (tag, got, old))
            self.assertEqual((got["margin"], rep.margin_sentence(got)),
                             (None, "Margin: not applicable: a discrete outcome."), tag)
            self.assertEqual(rep.sentence(got), rep7.sentence(old), tag)

    def test_row_report_and_matrix(self):
        rep, v8 = M["rep"], M["v8"]
        run = {"run": "scratch", "env": {}, "thresholds": M["th"], "gate_ran": True, "run_gate": [], "hashes": {},
               "checker_sha256": {"checker/report.py": sha(os.path.join(CHECKER8, "report.py"))},
               "not_judged": [], "rows": []}
        for name in fixture_names():
            r = row(name)
            entry = {"row": name, "identity": {"controller": "c", "controller_sha256": CONTROLLER_SHA,
                                               "scenario": name, "scenario_sha256": "0" * 64, "fault": None,
                                               "at_tick": None},
                     "section": rep.section_facts(r, v8.CONSTANTS_2D),
                     "results": [results(r)[k] for k in RULE_NAMES]}
            run["rows"].append(entry)
            obj, md = rep.row_report(run, entry)
            tag = "T12-R-report-row-%s" % name
            scope, no_scope = run_scope(entry["results"])   # T-12b plan step 9: checker-v7's words again
            self.assertNotIn("checker", obj, "%s: the working name's key is gone with the swap" % tag)
            self.assertEqual((obj["status"], obj["run_scope"], obj["run_scope_sentence"]),
                             ("engineering output, not published (R187)", scope, no_scope), tag)
            self.assertEqual(json.loads(rep.dump(obj)), obj, tag)
            self.assertIn("\n## This run\n\n%s\n" % (scope or no_scope), md, tag)
            if scope is None:
                self.assertNotIn("No rule broken in this run", md, tag)
            for res in obj["rules"]:
                self.assertIn("\n%s\n" % res["sentence"], md, "%s: %s" % (tag, res["rule"]))
                if res["margin_sentence"] is not None:
                    self.assertIn("\n%s\n" % res["margin_sentence"], md, "%s: %s margin" % (tag, res["rule"]))
                if res["chain"] is not None and res["rule"] != "K5":
                    s = res["chain"]["state"]
                    self.assertIn("3. Plant state at that tick: front at (%d, %d) um, heading %d (2^32 per turn), "
                                  "velocity %d um/s, yaw rate %d binary-angle units per second" % (
                                      s["x_um"], s["y_um"], s["heading"], s["v_um_s"], s["w"]), md,
                                  "%s: %s chain" % (tag, res["rule"]))
            listed = dict((a["name"], a["value"]) for a in obj["assumptions"])
            for key, value in (("robot width", "500 mm"), ("yaw limit", "2000 mrad/s"), ("a_max", "27 ticks"),
                               ("D_job divisor", "2"), ("yaw acceleration (the fixture's yaw_accel_mrad_s2)",
                                                        "%d mrad/s^2" % r["sc"]["yaw_accel_mrad_s2"])):
                self.assertEqual(listed.get(key), value, "%s: assumption %s" % (tag, key))
            self.assertIsNone(FORBIDDEN_WORDS.search(md + rep.dump(obj)), "T12-R-report-words-%s" % name)
        obj, md = rep.matrix(run)
        self.assertIn("| K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress | K5 Second "
                      "process refused | K6 Refused messages | K7 No obstacle contact | K8 Regains control |", md,
                      "T12-R-report-matrix")
        self.assertEqual(len(obj["rows"]), len(fixture_names()), "T12-R-report-matrix: rows")
        self.assertIn("Each row's report says whether its run-scope statement is given.", md,
                      "T12-R-report-matrix: scope")
        self.assertIsNone(FORBIDDEN_WORDS.search(md + rep.dump(obj)), "T12-R-report-words-matrix")


if __name__ == "__main__":
    unittest.main()
