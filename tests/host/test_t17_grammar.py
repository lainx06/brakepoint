"""T-17 A3 (R361 item 1, R362 items 1, 4 and 9; docs/scenario-format.md, "Keys new in v5", T-17's paragraph on the 2D
keys; docs/evidence/T-17/plan.md section 6.1): the 2D keys' grammar, each check at its edges, in simd's own parser
(target/include/sim_scenario.h through tests/host/sim_host.c's `scenario` command: `OK <the SCENARIO keys>`, or
`ERR <reason>` with exit 2) and in tests/host/sim_model.py's scenario_check, written from the document. Both must give
the same (line, word) for every row: the reason word in parentheses, or for a refusal the documents give no word a
class word (one table, REDUCE, each entry from its message's text); for an accepted file, C's SCENARIO keys must equal
the model's keys_text. Also 2000 seeded obstacle lines, the documented example file and the 2D fixtures
(target/tests/fixtures2d/). Each failure message starts with its tag (CLAUDE.md, T-04c)."""

import os
import random
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model as M  # noqa: E402
import t17_cases  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HOST_C = os.path.join(REPO, "tests", "host", "sim_host.c")
FIX2D = os.path.join(REPO, "target", "tests", "fixtures2d")
TMP = None
EXE = None

BASE = ("name=g\nticks_total=600\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\nlidar_latency_ticks=2\n"
        "accel_mm_s2=1000\nbrake_mm_s2=2000\n")   # 8 lines
V5 = BASE + "contract_version=5\n"                # line 9
GOAL = "goal=1000,1000,2000,2000\n"
D2 = V5 + GOAL                                    # the smallest 2D file: a goal only (line 10)
SQ = "5000,5000,6000,5000,6000,6000,5000,6000"    # a counter-clockwise square
F6 = "f6_at_tick=200\nf6_variant=a\nf6_ticks=100\n"
F7 = "f7_at_tick=200\nf7_ticks=150\nf7_priority=33\nf7_threads=2\n"
F8 = "f8_at_tick=300\n"

# C's messages for the refusals the documents name no word for (sim_scenario.h's texts), and the named form
REDUCE = ((r"^line (\d+): carriage return \(\\r\)$", "carriage_return"),
          (r"^line (\d+): byte 0x[0-9a-f]{2} is not printable ASCII$", "not_printable"),
          (r"^line (\d+): longer than 120 characters$", "too_long"),
          (r"^line (\d+): a space \(none allowed outside comments\)$", "space"),
          (r"^line (\d+): not key=value$", "not_key_value"),
          (r"^line (\d+): unknown key '[^']*'$", "unknown_key"),
          (r"^line (\d+): duplicate key '[a-z0-9_]+' \(first on line \d+\)$", "duplicate_key"),
          (r"^()missing key '[a-z0-9_]+' \(every key but log_latency_ticks and f4_at_tick is required\)$", "missing_key"),
          (r"^line (\d+): [a-z0-9_]+='[^']*' is malformed or out of range \(see docs/scenario-format.md\)$",
           "malformed"))
NAMED = r"^(?:line (\d+): )?.* \(([a-z0-9_]+), [^()]+\)$"


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "sim_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, HOST_C],
                   check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


_n = [0]


def c_parse(text):
    """simd's parser on text: (None, keys) when taken, else ((line, word), message)."""
    _n[0] += 1
    path = os.path.join(TMP.name, "s%d.scn" % _n[0])
    with open(path, "w", encoding="latin-1", newline="") as f:
        f.write(text)
    r = subprocess.run([EXE, "scenario", path], capture_output=True, text=True, timeout=30, encoding="latin-1")
    out = r.stdout.rstrip("\n")
    if r.returncode == 0 and out.startswith("OK "):
        return None, out[3:]
    if r.returncode != 2 or not out.startswith("ERR "):
        return ("exit %d" % r.returncode, out), out
    msg = out[4:]
    for pat, word in REDUCE:
        m = re.match(pat, msg)
        if m:
            return (int(m.group(1)) if m.group(1) else None, word), msg
    m = re.match(NAMED, msg)
    if m:
        return (int(m.group(1)) if m.group(1) else None, m.group(2)), msg
    return ("unreduced", msg), msg


def line_no(text, start, nth=1):
    """The number of the nth line of text that starts with `start`."""
    hits = [i for i, l in enumerate(text.split("\n"), 1) if l.startswith(start)]
    return hits[nth - 1]


def with_obstacles(n, base=D2):
    return base + "".join("obstacle=%d,%d,%d,%d,%d,%d\n" % (1000 * i, 0, 1000 * i + 500, 0, 1000 * i + 250, 400)
                          for i in range(n))


# (tag, text, expected: None (taken) or (line, word); line None for a check after the last line)
CASES = [
    ("2d-goal-only", D2, None),
    ("1d-v4", BASE, None),
    ("1d-v5-every-group", V5 + F6 + F7 + F8, None),
    ("2d-every-key", D2 + "robot_start_y_mm=7\nrobot_heading_mdeg=8\nperson_y_mm=9\nperson_radius_mm=10\n"
     "yaw_accel_mrad_s2=1100\nobstacle=" + SQ + "\n", None),
    ("2d-any-order", "obstacle=" + SQ + "\n" + GOAL + "person_radius_mm=3\n" + F8 + V5, None),
    ("2d-with-v5-groups", D2 + F6 + F7 + F8 + "robot_heading_mdeg=180000\n", None),
]
for key, word, most in (("robot_start_y_mm", "position_out_of_range", 100000),
                        ("person_y_mm", "position_out_of_range", 100000),
                        ("robot_heading_mdeg", "heading_out_of_range", 359999),
                        ("person_radius_mm", "radius_out_of_range", 1000)):
    for v, ok in (("0", True), (str(most), True), (str(most + 1), False), (str(most // 2), True), ("-1", False),
                  ("01", False), ("1a", False), ("", False), ("+1", False), ("none", False), ("12345678901", False)):
        CASES.append(("%s=%s" % (key, v or "empty"), D2 + "%s=%s\n" % (key, v), None if ok else (11, word)))
for v, ok in (("100", True), ("20000", True), ("4000", True), ("1000", True), ("19900", True), ("0", False),
              ("50", False), ("99", False), ("150", False), ("20100", False), ("20001", False), ("0100", False),
              ("-100", False), ("", False)):
    CASES.append(("yaw_accel_mrad_s2=%s" % (v or "empty"), D2 + "yaw_accel_mrad_s2=%s\n" % v,
                  None if ok else (11, "yaw_accel_out_of_range")))
OBSTACLES = (
    ("triangle", "5000,5000,6000,5000,5500,6000", None),
    ("square", SQ, None),
    ("hexagon", "2000,0,4000,0,6000,2000,4000,4000,2000,4000,0,2000", None),
    ("at-the-edges", "0,0,100000,0,100000,100000", None),
    ("two-vertices", "5000,5000,6000,5000", "obstacle_out_of_range"),
    ("seven-vertices", "2000,0,4000,0,6000,2000,5000,3000,4000,4000,2000,4000,0,2000", "obstacle_out_of_range"),
    ("odd-count", "5000,5000,6000,5000,5500", "obstacle_out_of_range"),
    ("empty-field", "5000,5000,,6000,5000,5500,6000", "obstacle_out_of_range"),
    ("trailing-comma", "5000,5000,6000,5000,5500,6000,", "obstacle_out_of_range"),
    ("leading-comma", ",5000,5000,6000,5000,5500,6000", "obstacle_out_of_range"),
    ("over-100000", "5000,5000,100001,5000,5500,6000", "obstacle_out_of_range"),
    ("leading-zero", "05000,5000,6000,5000,5500,6000", "obstacle_out_of_range"),
    ("negative", "-5000,5000,6000,5000,5500,6000", "obstacle_out_of_range"),
    ("semicolons", "5000;5000;6000;5000;5500;6000", "obstacle_out_of_range"),
    ("empty", "", "obstacle_out_of_range"),
    ("square-clockwise", "5000,5000,5000,6000,6000,6000,6000,5000", "obstacle_clockwise"),
    ("triangle-clockwise", "5000,5000,5500,6000,6000,5000", "obstacle_clockwise"),
    ("collinear-triangle", "5000,5000,6000,5000,7000,5000", "obstacle_not_convex"),
    ("vertex-mid-edge", "5000,5000,5500,5000,6000,5000,6000,6000,5000,6000", "obstacle_not_convex"),
    ("repeated-vertex", "5000,5000,5000,5000,6000,5000,6000,6000", "obstacle_not_convex"),
    ("one-point", "5000,5000,5000,5000,5000,5000", "obstacle_not_convex"),
    ("bow-tie", "5000,5000,6000,6000,6000,5000,5000,6000", "obstacle_not_convex"),
    ("concave-pentagon", "0,0,4000,0,4000,4000,2000,1000,0,4000", "obstacle_not_convex"),
    ("pentagram-order", "2000,0,1000,3000,4000,1000,0,1000,3000,3000", "obstacle_not_convex"),
    ("twice-around", "4000,0,0,4000,0,0,4000,0,0,4000,0,0", "obstacle_not_convex"),
)
for tag, value, word in OBSTACLES:
    CASES.append(("obstacle-" + tag, D2 + "obstacle=%s\n" % value, None if word is None else (11, word)))
CASES += [
    ("obstacles-16", with_obstacles(16), None),
    ("obstacles-17", with_obstacles(17), (27, "too_many_obstacles")),
    ("obstacles-17-bad-value", with_obstacles(16) + "obstacle=x\n", (27, "too_many_obstacles")),
    ("obstacle-line-too-long", D2 + "obstacle=" + ",".join(["100000"] * 18) + "\n", (11, "too_long")),
    ("obstacle-first-refusal-wins", D2 + "obstacle=1,2,3\nrobot_heading_mdeg=360000\n", (11, "obstacle_out_of_range")),
    ("goal-at-the-edges", V5 + "goal=0,0,100000,100000\n", None),
    ("goal-three", V5 + "goal=1000,1000,2000\n", (10, "goal_out_of_range")),
    ("goal-five", V5 + "goal=1000,1000,2000,2000,3000\n", (10, "goal_out_of_range")),
    ("goal-over", V5 + "goal=1000,1000,2000,100001\n", (10, "goal_out_of_range")),
    ("goal-empty-field", V5 + "goal=1000,,2000,2000\n", (10, "goal_out_of_range")),
    ("goal-x-equal", V5 + "goal=1000,1000,1000,2000\n", (10, "goal_out_of_order")),
    ("goal-y-reversed", V5 + "goal=1000,2000,2000,1000\n", (10, "goal_out_of_order")),
    ("goal-x-reversed", V5 + "goal=2000,1000,1000,2000\n", (10, "goal_out_of_order")),
    ("goal-range-before-order", V5 + "goal=2000,1000,1000,x\n", (10, "goal_out_of_range")),
    # G1: every 2D key but obstacle at most once
    ("twice-goal", D2 + GOAL, (11, "duplicate_key")),
    ("twice-start-y", D2 + "robot_start_y_mm=1\nrobot_start_y_mm=1\n", (12, "duplicate_key")),
    ("twice-yaw", D2 + "yaw_accel_mrad_s2=100\nyaw_accel_mrad_s2=100\n", (12, "duplicate_key")),
    # G13: every 2D file has a goal; the check is the last one
    ("no-goal-start-y", V5 + "robot_start_y_mm=0\n", (None, "missing_goal")),
    ("no-goal-obstacle", V5 + "obstacle=" + SQ + "\n", (None, "missing_goal")),
    ("no-goal-radius", V5 + "person_radius_mm=5\n", (None, "missing_goal")),
    ("no-goal-missing-1d-key", V5.replace("brake_mm_s2=2000\n", "") + "person_y_mm=1\n", (None, "missing_key")),
    ("no-goal-in-v4", BASE + "person_y_mm=1\n", (9, "v5_key_in_v4_file")),
    # other v5 keys stay unknown in a 2D file
    # T-11b (R373 item 1, R374 item 1, R378 item 1): seed is an allowance key now, so this file is an allowance file
    # holding the v4-only lidar_latency_ticks (line 6): still refused, now by OR3 at line 6 (it was "2d-seed-unknown",
    # (11, "unknown_key"), before T-11b)
    ("2d-seed-or3", D2 + "seed=1\n", (6, "v4_key_in_v5_file")),
    ("2d-plant-unknown", D2 + "plant=2d\n", (11, "unknown_key")),
    ("2d-space", D2 + "person_y_mm= 1\n", (11, "space")),
    ("2d-no-equals", D2 + "obstacle\n", (11, "not_key_value")),
]
# G12 (OR8): each 2D key in a file with no contract_version, and with contract_version=4
for key, value in (("robot_start_y_mm", "1"), ("robot_heading_mdeg", "1"), ("person_y_mm", "1"),
                   ("person_radius_mm", "1"), ("yaw_accel_mrad_s2", "100"), ("obstacle", SQ), ("goal", "1,1,2,2")):
    CASES.append(("or8-%s-absent" % key, BASE + "%s=%s\n" % (key, value), (9, "v5_key_in_v4_file")))
    CASES.append(("or8-%s-v4" % key, BASE + "contract_version=4\n%s=%s\n" % (key, value), (10, "v5_key_in_v4_file")))
CASES += [
    # OR8 names the first key in the documents' order (the F6, F7 and F8 keys, then the 2D keys), not the first line
    ("or8-order-2d", BASE + GOAL + "person_y_mm=1\n", (10, "v5_key_in_v4_file")),
    ("or8-order-f8-first", BASE + "robot_start_y_mm=1\n" + F8, (10, "v5_key_in_v4_file")),
    ("or8-order-obstacle-first-line", BASE + "obstacle=" + SQ + "\n" + GOAL + "obstacle=" + SQ + "\n",
     (9, "v5_key_in_v4_file")),
]


def widest_text():
    with open(os.path.join(FIX2D, "d-max.scn"), encoding="ascii") as f:
        return f.read()


def example_text():
    with open(os.path.join(REPO, "docs", "scenario-format.md"), encoding="utf-8") as f:
        return f.read().split("Example (a 2D file):\n```\n", 1)[1].split("```\n", 1)[0]


class TestTable(unittest.TestCase):
    longMessage = False

    def check(self, tag, text, want):
        got, out = c_parse(text)
        self.assertEqual(got, want, "A3-c %s: C %r (%s), expected %r" % (tag, got, out, want))
        self.assertEqual(M.scenario_check(text), want, "A3-model %s: model %r, expected %r" % (
            tag, M.scenario_check(text), want))
        if want is None:
            self.assertEqual(out, M.keys_text(M.parse_scenario(text)), "A3-keys %s: C %r, model %r" % (
                tag, out, M.keys_text(M.parse_scenario(text))))

    def test_table(self):
        for tag, text, want in CASES:
            with self.subTest(case=tag):
                self.check(tag, text, want)

    def test_case_count(self):
        self.assertEqual(len({t for t, _, _ in CASES}), len(CASES), "A3-unique-tags")
        self.assertGreaterEqual(len(CASES), 80, "A3-count: %d" % len(CASES))
        words = {w[1] for _, _, w in CASES if w is not None}
        need = {"position_out_of_range", "heading_out_of_range", "radius_out_of_range", "yaw_accel_out_of_range",
                "obstacle_out_of_range", "obstacle_clockwise", "obstacle_not_convex", "goal_out_of_range",
                "goal_out_of_order", "too_many_obstacles", "v5_key_in_v4_file", "missing_goal", "duplicate_key"}
        self.assertEqual(need - words, set(), "A3-every-word: rows lack %r" % sorted(need - words))

    def test_the_documented_example(self):
        self.check("example", example_text(), None)

    def test_the_fixtures(self):
        names = sorted(n for n in os.listdir(FIX2D) if n.endswith(".scn"))
        self.assertEqual(names, ["d-aisle.scn", "d-contact.scn", "d-max.scn", "d-turn.scn"], "A3-fixtures: %r" % names)
        for n in names:
            with open(os.path.join(FIX2D, n), encoding="ascii") as f:
                self.check("fixture-" + n, f.read(), None)
        with open(os.path.join(FIX2D, "d-aisle.scn"), encoding="ascii") as f:
            self.assertEqual(f.read(), example_text(), "A3-fixture-d-aisle: not the documented example")

    def test_the_longest_line_is_not_cut(self):
        got, out = c_parse(widest_text())
        self.assertIsNone(got, "A3-longest: refused %s" % out)
        self.assertEqual(out, M.keys_text(M.parse_scenario(widest_text())), "A3-longest: keys differ")
        self.assertTrue(out.endswith(" " + M.CONSTANTS + " " + M.CONSTANTS_2D), "A3-longest: cut %r" % out[-80:])
        self.assertEqual(out.count(" obstacle="), 16, "A3-longest: obstacles %d" % out.count(" obstacle="))


def drawn_obstacle(seed):
    """Seeded: 3 to 6 points made convex counter-clockwise (a third), clockwise (a third) or as drawn."""
    rng = random.Random(seed)
    span = rng.choice([3, 10, 1000, 100000])
    pts = [(rng.randint(0, span), rng.randint(0, span)) for _ in range(rng.randint(3, 6))]
    kind = seed % 3
    if kind < 2:
        h = t17_cases.hull(pts)
        if 3 <= len(h) <= 6:
            pts = h if kind == 0 else h[::-1]
    return ",".join("%d,%d" % p for p in pts)


class TestDrawnObstacles(unittest.TestCase):
    longMessage = False

    def test_2000_seeds(self):
        seen = {}
        for seed in range(2000):
            text = D2 + "obstacle=%s\n" % drawn_obstacle(seed)
            got, out = c_parse(text)
            want = M.scenario_check(text)
            self.assertEqual(got, want, "A3-drawn seed %d: C %r (%s), model %r" % (seed, got, out, want))
            seen[None if want is None else want[1]] = seen.get(None if want is None else want[1], 0) + 1
        self.assertTrue({None, "obstacle_clockwise", "obstacle_not_convex"} <= set(seen), "A3-drawn-outcomes %r" % seen)


if __name__ == "__main__":
    unittest.main()
