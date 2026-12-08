"""T-12 step 4 (R385; plan sections 4 and 8 step 4): checker8/geometry.py, checker-v8-pre's integer geometry written
from docs/scenario-format.md ("Physics", "The 2D plant"), agrees with the core (target/include/sim_core.h). The
checker never names the core (R53); this test, outside the checker, compares the two:
  - the module's source: integers only (no float literal, no true division, the math module for isqrt only, no float()
    or complex()), math its only import, and no simulator or controller code named;
  - every function against the core's on the documents' edge values (quadrant edges, u = 2^29, R = 0 and 1000,
    touching corners and edges, an edge lying on a beam, a circle tangent to a beam, collinear and clockwise vertices)
    and on 20000 seeded inputs per function, or on every value where the key's range is smaller; the core's side is a
    C harness built here from sim_core.h and sim_scenario.h;
  - every committed 2D section (the T-11 and T-11b excerpts): the velocity rule and the pose step on every tick, the
    contact ticks and ids against the CONTACT lines, beam 16 of the true scan against range_true_mm, every recorded
    beam of every valid tick against the cast at its measured tick (33 per tick), and the first goal tick.
The red runs (docs/evidence/T-12/step4_record.sh) run this file on a clone of HEAD, which has no checker8/geometry.py,
and on clones with one seeded change in geometry.py each. committed_2d_counts() is the record's measurement; the tests
print nothing (R355)."""

import ast
import hashlib
import importlib.util
import math
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
CHECKER8 = os.path.join(REPO, "checker8")
INCLUDE = os.path.join(REPO, "target", "include")
PREFIX = re.compile(r"^ *[0-9]+(?:: | \| |\t)")   # the line numbers of the committed excerpts
FOLDERS = ("target/tests/fixtures2d", "target/tests/fixtures-t11", "target/tests/fixtures-t11b")
EXCERPTS = ("docs/evidence/T-11/runs/*/serial-excerpt.txt", "docs/evidence/T-11b/runs/*/serial-excerpt.txt")
SEEDS = 20000
FORBIDDEN_NAMES = ("sim_core", "sim_model", "sim_scenario", "sim_trace_read", "sim_replay", "sim_host", "lab_judge",
                   "ctrl_core", "ctrl_model", "target/include", "tests/host", "ctrl_rule", "plain_unit")

HARNESS = r'''
/* T-12 step 4: the core's answers for the inputs of tests/host/test_t12_geometry.py, one line each. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sim_core.h"

static struct sim S;
static char *p;

static long long nx(void)
{
    char *e;
    long long v = strtoll(p, &e, 10);

    if (e == p) {
        fprintf(stderr, "harness: a number is missing\n");
        exit(2);
    }
    p = e;
    return v;
}

static void obstacle(struct sim_obstacle *o)
{
    memset(o, 0, sizeof *o);
    o->n_vertices = (uint32_t)nx();
    for (uint32_t j = 0; j < o->n_vertices; j++) {
        o->x_mm[j] = (uint32_t)nx();
        o->y_mm[j] = (uint32_t)nx();
    }
}

int main(int argc, char **argv)
{
    static char line[8192];
    char fn[16];
    FILE *f = argc == 2 ? fopen(argv[1], "r") : NULL;

    if (f == NULL) {
        return 2;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        int n;
        int64_t s, c, a, b;

        if (sscanf(line, "%15s%n", fn, &n) != 1) {
            return 2;
        }
        p = line + n;
        if (strcmp(fn, "tdiv") == 0) {
            long long x = nx(), y = nx();
            printf("%lld\n", (long long)sim_tdiv(x, y));
        } else if (strcmp(fn, "isqrt") == 0) {
            printf("%lld\n", (long long)sim_isqrt(nx()));
        } else if (strcmp(fn, "sincos") == 0) {
            sim_sin_cos((uint32_t)nx(), &s, &c);
            printf("%lld %lld\n", (long long)s, (long long)c);
        } else if (strcmp(fn, "heading") == 0) {
            printf("%u\n", sim_heading_from_mdeg((uint32_t)nx()));
        } else if (strcmp(fn, "yawrate") == 0) {
            printf("%lld\n", (long long)sim_yaw_rate((int32_t)nx()));
        } else if (strcmp(fn, "yawstep") == 0) {
            printf("%lld\n", (long long)sim_yaw_step((uint32_t)nx()));
        } else if (strcmp(fn, "nextv") == 0) {
            long long v = nx(), t = nx(), up = nx(), down = nx();
            printf("%lld\n", (long long)sim_next_velocity(v, t, up, down));
        } else if (strcmp(fn, "frame") == 0) {
            long long px = nx(), py = nx(), x = nx(), y = nx();
            sim_sin_cos((uint32_t)nx(), &s, &c);
            sim_frame(px, py, x, y, c, s, &a, &b);
            printf("%lld %lld\n", (long long)a, (long long)b);
        } else if (strcmp(fn, "pmeets") == 0) {
            long long ap = nx(), bp = nx(), r = nx();
            printf("%d\n", sim_person_meets(ap, bp, r, (int64_t)SIM_ROBOT_LENGTH_MM * 1000,
                                            (int64_t)SIM_ROBOT_WIDTH_MM * 1000 / 2));
        } else if (strcmp(fn, "polymeets") == 0) {
            struct sim_obstacle o;
            long long x = nx(), y = nx();
            sim_sin_cos((uint32_t)nx(), &s, &c);
            obstacle(&o);
            printf("%d\n", sim_polygon_meets(&o, x, y, c, s));
        } else if (strcmp(fn, "scan") == 0) {
            uint32_t mask;
            int present;

            memset(&S, 0, sizeof S);
            S.x_um = nx();
            S.y_um = nx();
            S.theta = (uint32_t)nx();
            present = (int)nx();
            S.person_um = nx();
            S.person_y_um = nx();
            S.person_r_um = nx();
            S.sc.n_obstacles = (uint32_t)nx();
            for (uint32_t j = 0; j < S.sc.n_obstacles; j++) {
                obstacle(&S.sc.obstacle[j]);
            }
            mask = sim_meets_mask(&S, present);
            printf("%u", mask);
            for (uint32_t i = 0; i < 33u; i++) {
                printf(" %u", sim_beam_range(&S, present, mask, i));
            }
            printf("\n");
        } else if (strcmp(fn, "goal") == 0) {
            memset(&S, 0, sizeof S);
            S.x_um = nx();
            S.y_um = nx();
            S.sc.has_goal = 1u;
            S.sc.goal_x1_mm = (uint32_t)nx();
            S.sc.goal_y1_mm = (uint32_t)nx();
            S.sc.goal_x2_mm = (uint32_t)nx();
            S.sc.goal_y2_mm = (uint32_t)nx();
            sim_rule_goal(&S);
            printf("%u\n", S.goal_reached);
        } else if (strcmp(fn, "turn") == 0) {
            struct sim_obstacle o;
            obstacle(&o);
            printf("%d\n", sim_turn_test(&o));
        } else {
            return 2;
        }
    }
    return fclose(f) == 0 ? 0 : 2;
}
'''

TMP = None
EXE = None
G = None
EV = None


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def setUpModule():
    global TMP, EXE, G, EV
    TMP = tempfile.TemporaryDirectory()
    src = os.path.join(TMP.name, "geometry_core.c")
    with open(src, "w", encoding="ascii") as f:
        f.write(HARNESS)
    EXE = os.path.join(TMP.name, "geometry_core")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, src],
                   check=True, capture_output=True, timeout=120)
    G = load("t12_geometry", os.path.join(CHECKER8, "geometry.py"))
    EV = load("t12_geometry_evidence_in", os.path.join(CHECKER8, "evidence_in.py"))


def tearDownModule():
    TMP.cleanup()


def core(lines):
    """The core's answer to each input line, in order."""
    path = os.path.join(TMP.name, "inputs.txt")
    with open(path, "w", encoding="ascii") as f:
        f.write("".join(" ".join(str(x) for x in line) + "\n" for line in lines))
    p = subprocess.run([EXE, path], capture_output=True, text=True, timeout=600)
    assert p.returncode == 0, "T12-G-harness: rc=%d %s" % (p.returncode, p.stderr[:200])
    out = p.stdout.split("\n")[:-1]
    assert len(out) == len(lines), "T12-G-harness: %d answers for %d inputs" % (len(out), len(lines))
    return [tuple(int(x) for x in o.split(" ")) for o in out]


def poly_line(poly_mm):
    return [len(poly_mm)] + [v for xy in poly_mm for v in xy]


def um(poly_mm):
    return tuple((x * 1000, y * 1000) for x, y in poly_mm)


def convex(rng, cx, cy, rr, n):
    """A seeded convex counter-clockwise polygon of n vertices (mm), as the reader's turn test accepts it."""
    while True:
        cut = sorted(rng.sample(range(3600), n))
        vs = []
        for a in cut:
            t = a * 2 * math.pi / 3600
            vs.append((min(max(cx + round(rr * math.cos(t)), 0), 100000),
                       min(max(cy + round(rr * math.sin(t)), 0), 100000)))
        if EV.turn(vs) == "ccw":
            return tuple(vs)


def edge_angles():
    q = [0, 1 << 30, 1 << 31, 3 << 30]
    out = set()
    for base in q:
        for d in (0, 1, (1 << 29) - 1, 1 << 29, (1 << 29) + 1, (1 << 30) - 1):
            out.add((base + d) % (1 << 32))
            out.add((base - d) % (1 << 32))
    return sorted(out)


def touching_world(x_mm, y_mm):
    """Edge cases at heading 0 with the front centre at (x_mm, y_mm): footprint x in [x - 600, x] mm, y in
    [y - 250, y + 250] mm. Each entry: (polygon in mm, does it meet)."""
    X, Y = x_mm, y_mm + 250   # the front-left corner
    return [
        (((x_mm - 300, Y), (x_mm + 700, Y), (x_mm + 700, Y + 900), (x_mm - 300, Y + 900)), True),    # on the side
        (((x_mm - 300, Y + 1), (x_mm + 700, Y + 1), (x_mm + 700, Y + 900), (x_mm - 300, Y + 900)), False),
        (((x_mm, y_mm), (x_mm + 900, y_mm - 400), (x_mm + 900, y_mm + 400)), True),     # a vertex on the front
        (((x_mm + 1, y_mm), (x_mm + 900, y_mm - 400), (x_mm + 900, y_mm + 400)), False),
        (((X + 1000, Y - 1000), (X + 3000, Y + 1000), (X + 1000, Y + 3000), (X - 1000, Y + 1000)), True),   # corner
        (((X + 1000, Y - 999), (X + 2999, Y + 1000), (X + 1000, Y + 2999), (X - 999, Y + 1000)), False),
        (((x_mm - 600 - 900, y_mm - 100), (x_mm - 600, y_mm - 100), (x_mm - 600, y_mm + 100)), True),   # the rear
        (((x_mm - 601 - 900, y_mm - 100), (x_mm - 601, y_mm - 100), (x_mm - 601, y_mm + 100)), False),
    ]


class Source(unittest.TestCase):
    longMessage = False

    def test_integers_only_and_no_simulator_code(self):
        with open(os.path.join(CHECKER8, "geometry.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(source_problems(src), [], "T12-G-source")

    def test_each_source_breach_is_found(self):
        with open(os.path.join(CHECKER8, "geometry.py"), encoding="utf-8") as f:
            src = f.read()
        for what, old, new, word in (
                ("float", "Q30 = 1 << 30", "Q30 = 1 << 30\nHALF = 0.5", "a float literal"),
                ("div", "q = abs(a) // b", "q = abs(a) / b", "true division"),
                ("math", "return math.isqrt(n)", "return int(math.sqrt(n))", "math.sqrt"),
                ("float()", "return math.isqrt(n)", "return int(float(n) ** 0.5)", "float()"),
                ("import", "import math", "import math\nimport os", "imports os"),
                ("names", "import math", "import math\n# sim_core", "names sim_core")):
            self.assertEqual(src.count(old), 1, "T12-G-source-seed %s: %r" % (what, old))
            got = source_problems(src.replace(old, new))
            self.assertTrue(any(word in g for g in got), "T12-G-source-seed %s: %r" % (what, got))


def source_problems(src):
    p = []
    for bad in FORBIDDEN_NAMES:
        if bad in src:
            p.append("geometry.py names %s" % bad)
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Constant) and isinstance(node.value, (float, complex)):
            p.append("a float literal %r" % node.value)
        if isinstance(node, ast.Div):
            p.append("true division")
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "math" and \
                node.attr != "isqrt":
            p.append("math.%s" % node.attr)
        if isinstance(node, ast.Name) and node.id in ("float", "complex"):
            p.append("%s()" % node.id)
        if isinstance(node, ast.Import):
            p += ["imports %s" % a.name for a in node.names if a.name != "math"]
        if isinstance(node, ast.ImportFrom):
            p.append("imports from %s" % node.module)
    return p


class AgreesWithTheCore(unittest.TestCase):
    longMessage = False

    def same(self, tag, inputs, mine):
        theirs = core(inputs)
        bad = [(i, m, t) for i, m, t in zip(inputs, mine, theirs) if m != t]
        self.assertEqual(bad[:3], [], "T12-G-%s: %d of %d differ" % (tag, len(bad), len(inputs)))

    def test_tdiv_isqrt_ceil(self):
        rng = random.Random(20261208)
        ins = [(a, b) for b in (1, 2, 100, 200, 1000, 1 << 30) for a in (0, 1, -1, b - 1, -(b - 1), b, -b, b + 1,
                                                                          -(b + 1), (1 << 62), -(1 << 62))]
        ins += [(rng.randint(-(1 << 62), 1 << 62), rng.randint(1, 1 << 31)) for _ in range(SEEDS)]
        self.same("tdiv", [("tdiv",) + i for i in ins], [(G.tdiv(*i),) for i in ins])
        sq = [0, 1, 2, 3, 4, 8, 9, (1 << 62), (1 << 63) - 1] + [k * k + d for k in (2, 3037000499, 1 << 30, 999999)
                                                                for d in (-1, 0, 1)]
        sq += [rng.randint(0, (1 << 63) - 1) for _ in range(SEEDS // 2)]
        sq += [k * k + rng.randint(-1, 1) for k in (rng.randint(1, 3037000499) for _ in range(SEEDS // 2))]
        self.same("isqrt", [("isqrt", n) for n in sq], [(G.isqrt(n),) for n in sq])
        for a, b in [(0, 1), (1, 1000), (999, 1000), (1000, 1000), (1001, 1000)] + \
                [(rng.randint(0, 1 << 62), rng.randint(1, 1 << 31)) for _ in range(SEEDS)]:
            self.assertEqual(G.ceil_div(a, b), -((-a) // b), "T12-G-ceil: %d %d" % (a, b))

    def test_sin_cos_and_heading(self):
        rng = random.Random(20261209)
        th = edge_angles() + [rng.randint(0, (1 << 32) - 1) for _ in range(SEEDS)]
        self.same("sincos", [("sincos", t) for t in th], [G.sin_cos(t) for t in th])
        self.assertEqual([G.sin_cos(t) for t in (0, 1 << 30, 1 << 31, 3 << 30)],
                         [(0, 1 << 30), (1 << 30, 0), (0, -(1 << 30)), (-(1 << 30), 0)], "T12-G-sincos-quarters")
        md = list(range(0, 360000))   # every value of robot_heading_mdeg
        self.same("heading", [("heading", m) for m in md], [(G.heading_from_mdeg(m),) for m in md])
        self.assertEqual(G.heading_from_mdeg(90000), 1 << 30, "T12-G-heading-90000")

    def test_yaw(self):
        cs = list(range(-9999, 10000))   # every yaw rate an accept log may hold (magnitude at most 9999)
        self.same("yawrate", [("yawrate", c) for c in cs], [(G.yaw_rate(c),) for c in cs])
        self.assertEqual((G.yaw_rate(0), G.yaw_rate(2000), G.yaw_rate(-2000)), (0, 1367130000, -1367130000),
                         "T12-G-yawrate-doc")
        As = list(range(0, 20001))
        self.same("yawstep", [("yawstep", a) for a in As], [(G.yaw_step(a),) for a in As])
        self.assertEqual((G.yaw_step(4000), G.yaw_step(100)), (27342600, 683400), "T12-G-yawstep-doc")

    def test_velocity_rule(self):
        rng = random.Random(20261210)
        ins = []
        for v in (0, 100, -100, 2000000, -2000000):
            for t in (0, 1000, -1000, 2000000, -2000000, v):
                for up, down in ((10000, 20000), (100, 100), (27342600, 27342600)):
                    ins.append((v, t, up, down))
        for _ in range(SEEDS):
            up, down = rng.randint(1, 2000) * 100, rng.randint(1, 2000) * 100
            v = rng.randint(-20000, 20000) * 100
            t = rng.choice((0, v, rng.randint(-2000, 2000) * 1000, v + rng.randint(-3, 3) * up))
            ins.append((v, t, up, down))
        for _ in range(SEEDS // 2):   # the yaw rate: targets W(c), both limits dw
            dw = G.yaw_step(rng.randint(1, 200) * 100)
            ins.append((rng.randint(-6835650, 6835650) * 200, G.yaw_rate(rng.randint(-2000, 2000)), dw, dw))
        self.same("nextv", [("nextv",) + i for i in ins], [(G.next_velocity(*i),) for i in ins])

    def test_frame_and_person(self):
        rng = random.Random(20261211)
        ins = []
        for t in edge_angles():
            ins.append((0, 0, 0, 0, t))
            ins.append((1300000000, -1300000000, -1300000000, 1300000000, t))
            ins.append((5000000, 3000000, 0, 0, t))
        for _ in range(SEEDS):
            x, y = rng.randint(-1300000000, 1300000000), rng.randint(-1300000000, 1300000000)
            ins.append((x + rng.randint(-3000000, 3000000), y + rng.randint(-3000000, 3000000), x, y,
                        rng.randint(0, (1 << 32) - 1)))
        self.same("frame", [("frame",) + i for i in ins], [G.frame(*i) for i in ins])
        H, L = G.H, G.L
        pm = [(3000, H + 4000, 5000), (3000, H + 4001, 5000), (-L - 3000, -H - 4000, 5000),
              (-L - 3001, -H - 4000, 5000)]
        for r in (0, 1000, 5000, 1000000):
            for a in (1, 0, -1, -L, -L - 1, -L + 1, r, r + 1, -L - r, -L - r - 1):
                for b in (0, H, H + 1, -H, -H - 1, H + r, H + r + 1, -(H + r), -(H + r + 1)):
                    pm.append((a, b, r))
        for i in ins[-SEEDS:]:
            a, b = G.frame(*i)
            pm.append((a, b, rng.randint(0, 1000) * 1000))
        self.same("pmeets", [("pmeets",) + i for i in pm], [(int(G.person_meets(*i)),) for i in pm])
        self.assertEqual([G.person_meets(*i) for i in pm[:4]], [True, False, True, False], "T12-G-pmeets-corner")

    def test_polygons(self):
        rng = random.Random(20261212)
        ins, want = [], []
        for t in (0,):
            for poly, meet in touching_world(50000, 50000):
                ins.append((50000000, 50000000, t, poly))
                want.append(meet)
        for _ in range(SEEDS):
            cx, cy = rng.randint(5000, 95000), rng.randint(5000, 95000)
            poly = convex(rng, cx, cy, rng.randint(2, 3000), rng.randint(3, 6))
            ins.append(((cx + rng.randint(-4000, 4000)) * 1000 + rng.randint(-999, 999),
                        (cy + rng.randint(-4000, 4000)) * 1000 + rng.randint(-999, 999),
                        rng.randint(0, (1 << 32) - 1), poly))
        mine = [(int(G.polygon_meets(um(p), x, y, t)),) for x, y, t, p in ins]
        self.same("polymeets", [("polymeets", x, y, t, *poly_line(p)) for x, y, t, p in ins], mine)
        self.assertEqual([bool(m[0]) for m in mine[:len(want)]], want, "T12-G-polymeets-edges")
        self.assertTrue(10 < sum(m[0] for m in mine[len(want):]) < SEEDS - 10, "T12-G-polymeets-mix")
        turns = [((0, 0), (10, 0), (10, 10), (0, 10)), ((0, 0), (0, 10), (10, 10), (10, 0)),
                 ((0, 0), (5, 0), (10, 0), (10, 10)), ((0, 0), (10, 0), (10, 0), (0, 10)),
                 ((0, 0), (10, 0), (5, 2), (10, 10), (0, 10)), ((0, 0), (10, 10), (10, 0), (0, 10))]
        for _ in range(SEEDS // 2):
            turns.append(tuple((rng.randint(0, 50), rng.randint(0, 50)) for _ in range(rng.randint(3, 6))))
        code = {"ccw": 0, "clockwise": 1, "not_convex": 2}
        self.same("turn", [("turn", *poly_line(p)) for p in turns], [(code[EV.turn(p)],) for p in turns])
        self.assertEqual([EV.turn(p) for p in turns[:6]], ["ccw", "clockwise", "not_convex", "not_convex",
                                                           "not_convex", "not_convex"], "T12-G-turn-edges")

    def test_scan_and_goal(self):
        rng = random.Random(20261213)
        cases = []
        X, Y = 50000000, 50000000
        on_beam = ((52000, 50000), (53000, 50000), (53000, 51000), (52000, 51000))   # bottom edge on beam 16
        behind = ((45000, 50000), (46000, 50000), (46000, 51000), (45000, 51000))
        cases += [(X, Y, 0, 0, (0, 0, 0), [on_beam]), (X, Y, 0, 0, (0, 0, 0), [behind]),
                  (X, Y, 0, 1, (55000000, 51000000, 1000000), []),                 # tangent to beam 16 (|q| = R)
                  (X, Y, 0, 1, (55000000, 51000001, 1000000), []),
                  (X, Y, 0, 1, (48000000, 50000000, 1000000), []),                 # behind the front centre
                  (X, Y, 0, 1, (X, Y, 0), []), (X, Y, 0, 1, (X + 1, Y, 0), []),    # a point at the front centre
                  (X, Y, 0, 1, (X + 9999000, Y, 0), []), (X, Y, 0, 1, (X + 9999001, Y, 0), [])]   # at the cap
        for t in (1 << 30, 1 << 31, 3 << 30, 12345):
            cases.append((X, Y, t, 1, (X + 3000000, Y + 3000000, 1000000), [on_beam, behind]))
        for _ in range(SEEDS):
            cx, cy = rng.randint(8000, 92000), rng.randint(8000, 92000)
            obst = [convex(rng, cx + rng.randint(-6000, 6000), cy + rng.randint(-6000, 6000), rng.randint(2, 2500),
                           rng.randint(3, 6)) for _ in range(rng.randint(0, 3))]
            present = rng.random() < 0.7
            person = ((cx + rng.randint(-8000, 8000)) * 1000, (cy + rng.randint(-8000, 8000)) * 1000,
                      rng.randint(0, 1000) * 1000)
            cases.append((cx * 1000 + rng.randint(-999999, 999999), cy * 1000 + rng.randint(-999999, 999999),
                          rng.randint(0, (1 << 32) - 1), int(present), person, obst))
        ins, mine = [], []
        for x, y, t, present, person, obst in cases:
            ins.append(("scan", x, y, t, present, *person, len(obst), *[v for o in obst for v in poly_line(o)]))
            world = (person if present else None, [um(o) for o in obst])
            mask = sum(1 << i for i in G.meets(x, y, t, *world))
            mine.append((mask,) + G.true_scan(x, y, t, *world))
        self.same("scan", ins, mine)
        self.assertEqual([m[17] for m in mine[:9]], [2000, 10000, 5000, 10000, 10000, 0, 1, 9999, 10000],
                         "T12-G-scan-edges")
        hits = sum(1 for m in mine[9:] for r in m[1:] if 0 < r < 10000)
        self.assertTrue(hits > SEEDS, "T12-G-scan-mix: %d hits" % hits)
        gins = []
        for gx in ((10000, 20000), (0, 100000)):
            for gy in ((10000, 20000), (0, 100000)):
                goal = (gx[0], gy[0], gx[1], gy[1])
                for x in (gx[0] * 1000 - 1, gx[0] * 1000, gx[1] * 1000, gx[1] * 1000 + 1):
                    for y in (gy[0] * 1000 - 1, gy[0] * 1000, gy[1] * 1000, gy[1] * 1000 + 1):
                        gins.append((x, y) + goal)
        for _ in range(SEEDS):
            x1, y1 = rng.randint(0, 99000), rng.randint(0, 99000)
            goal = (x1, y1, rng.randint(x1 + 1, 100000), rng.randint(y1 + 1, 100000))
            gins.append((rng.randint(x1 - 2000, goal[2] + 2000) * 1000 + rng.randint(-1, 1),
                         rng.randint(y1 - 2000, goal[3] + 2000) * 1000 + rng.randint(-1, 1)) + goal)
        self.same("goal", [("goal",) + g for g in gins], [(int(G.in_goal(g[0], g[1], g[2:])),) for g in gins])


def committed_2d_sections():
    """[(excerpt path, section name, parsed section, fixture path, scenario numbers)] of every committed 2D section."""
    env = {"PATH": "/usr/bin:/bin", "HOME": TMP.name, "LC_ALL": "C"}

    def git(*args):
        return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True, check=True,
                              env=env).stdout

    def read(path):
        with open(os.path.join(REPO, path), "rb") as f:
            return f.read()

    by_sha = {hashlib.sha256(read(p)).hexdigest(): p for d in FOLDERS
              for p in git("ls-files", "--", d + "/*.scn").split()}
    out = []
    for path in git("ls-files", "--", *EXCERPTS).split():
        text = "".join(l[m.end():] + "\n" for l in read(path).decode("latin-1").split("\n")
                       for m in [PREFIX.match(l)] if m)
        for m in re.finditer(r"(?ms)^=== CRASHLAB BEGIN (simd\.\S+)\n(.*?)\n=== CRASHLAB END", text):
            name, lines = m.group(1), m.group(2).split("\n")
            if " plant=2d " not in lines[0]:
                continue
            sec = EV.parse_section(name, lines)
            fixture = by_sha[sec["head"]["sha256"]]
            sc = EV.scenario_numbers(EV.read_fixture(read(fixture)))
            out.append((path, name, sec, fixture, sc))
    return out


def committed_2d_counts():
    """The comparison over every committed 2D section: (counts, differences). The record script prints both."""
    n = dict(sections=0, ticks=0, steps=0, turning_steps=0, braking_turns=0, true16=0, casts=0, beams=0, contacts=0,
             goals=0)
    bad = []
    for path, name, sec, fixture, sc in committed_2d_sections():
        tr, t2 = sec["trace"], sec["trace2d"]   # tr: tick x v cmd state range_true range_rep rep_tick rep_valid
        if [r[0] for r in tr] != list(range(len(tr))):   # person contact wall; t2: y heading w cmd_w goal beams
            bad.append((name, "ticks"))
            continue
        obst = [um(o) for o in sc["obstacles"]]
        person = (sc["person_x_mm"] * 1000, sc["person_y_mm"] * 1000, sc["person_radius_mm"] * 1000)
        world = [(person if r[9] else None, obst) for r in tr]
        pose = [(r[1], d[0], d[1]) for r, d in zip(tr, t2)]
        dva, dvb, dw = sc["accel_mm_s2"] * 10, sc["brake_mm_s2"] * 10, G.yaw_step(sc["yaw_accel_mrad_s2"])
        true = [G.true_scan(*pose[k], *world[k]) for k in range(len(tr))]
        n["sections"] += 1
        n["ticks"] += len(tr)
        first, contact, goal = {}, None, None
        for k, (r, d) in enumerate(zip(tr, t2)):
            if k > 0:
                ok = r[4] == "OK"
                if contact is not None:
                    want = (0, 0)
                else:
                    want = (G.next_velocity(tr[k - 1][2], r[3] * 1000 if ok else 0, dva, dvb),
                            G.next_velocity(t2[k - 1][2], G.yaw_rate(d[3]) if ok else 0, dw, dw))
                if want != (r[2], d[2]):
                    bad.append((name, k, "velocity", want, (r[2], d[2])))
                if G.pose_step(*pose[k - 1], r[2], d[2]) != pose[k]:
                    bad.append((name, k, "pose"))
                n["steps"] += 1
                n["turning_steps"] += d[2] != 0
                n["braking_turns"] += abs(d[2]) < abs(t2[k - 1][2])
            for i in G.meets(*pose[k], *world[k]):
                if i not in first:
                    first[i] = k
                    contact = k if contact is None else contact
            if true[k][16] != r[5]:
                bad.append((name, k, "range_true_mm"))
            n["true16"] += 1
            if r[8] == 1:
                if true[r[7]] != d[5]:
                    bad.append((name, k, "beams", r[7]))
                n["casts"] += 1
                n["beams"] += len(d[5])
            if d[5][16] != r[6]:
                bad.append((name, k, "range_rep_mm"))
            if sc["goal"] is not None and goal is None and G.in_goal(pose[k][0], pose[k][1], sc["goal"]):
                goal = k
        lines = sorted((c[0], 0 if c[1] == "person" else c[1]) for c in sec["contacts2d"])
        if lines != sorted((k, i) for i, k in first.items()):
            bad.append((name, "contacts", lines, sorted((k, i) for i, k in first.items())))
        n["contacts"] += len(lines)
        recorded = next((k for k, d in enumerate(t2) if d[4] == 1), None)
        if recorded != goal:
            bad.append((name, "goal", recorded, goal))
        n["goals"] += recorded is not None
    return n, bad


class CommittedRows(unittest.TestCase):
    longMessage = False

    def test_every_committed_2d_section_agrees(self):
        n, bad = committed_2d_counts()
        self.assertEqual(bad[:3], [], "T12-G-rows: %d differences" % len(bad))
        # docs/evidence/T-12/step4.md: 11 sections (T-11's t11-2d run, T-11b's b-2d rows), every tick and beam; 548
        # steps with w != 0 and 152 where |w| shrank (the yaw rule's braking), so the turning rules are exercised
        self.assertEqual(n, dict(sections=11, ticks=77311, steps=77300, turning_steps=548, braking_turns=152,
                                 true16=77311, casts=77296, beams=2550768, contacts=4, goals=3),
                         "T12-G-rows: counts %r" % (n,))


if __name__ == "__main__":
    unittest.main()
