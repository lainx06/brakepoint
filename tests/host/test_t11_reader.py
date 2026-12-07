"""T-11 step 3b (docs/evidence/T-11/plan.md Q-P5 "Same reason"; R333 A1, R352 B1-B4; R366): the runner's reading of a
scenario (tests/host/run_reader_host.c, as runner.c reads it before anything starts) against simd's
(tests/host/sim_host.c's `scenario` mode, sim_scenario_parse) on files that each break one rule of the plan's table
(F1-F13, K1-K14, T1), on R352's B1-B4 and R333 A1's files (built from their descriptions in
docs/evidence/T-07b/triage-T-07b-r1r2.md and docs/evidence/T-07/triage-T-07-r2.md; no attack file is committed), and on
valid files.

R1 every table file: both refuse with the same reason. R2 valid files: both accept. R3 a file whose only fault is in a
key the runner reads by name only: the runner accepts, simd refuses (simd does so before it attaches a device). R4
rf_key_names is sim_key_names, and the two key enums name the same keys in the same order. R5 runner.c reads the
scenario once (16385 bytes), hashes those bytes, runs rf_scenario_check before rf_read_f7 and refuses through usage()
with "scenario refused: " and the reason (exit 2). M3 R5's check fails on planted copies. Each failure message starts
with its tag. Before step 3b the driver runs only rf_read_f7 and rf_read_f8, as the runner did.
T-11b step 4b (R375 T11-01: "the runner's reader also refuses every 2D key value rule (T-17's G2-G13) with simd's
reason and in simd's order; R3's expectation moves to the new rule"): the 2D keys' values are no longer read by name
only, so R3's two 2D files (a malformed goal, robot_heading_mdeg=x) moved to R6. R6 a file breaking one 2D value rule
(G2-G11, docs/evidence/T-17/plan.md section 6.1, each at its edges): both refuse with the same reason. R7 a file with
two faults, a 2D value fault before or after another the runner checks (T11-01's own case among them): both give the
same first reason. R8 600 seeded files, each a valid 2D file with one seeded 2D line added or changed (an obstacle, a
goal or a number): both accept, or both refuse with the same reason, and the seeds reach every 2D reason and an accept.
R2's valid files gain the 2D edges (16 obstacles, a hexagon, each number at its limit).
"""

import math
import os
import random
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
EXE = {}

B4 = ("name=t11\nticks_total=600\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\nlidar_latency_ticks=2\n"
      "accel_mm_s2=1000\nbrake_mm_s2=2000\n")
B5 = B4 + "contract_version=5\n"
F6 = "f6_at_tick=100\nf6_variant=a\nf6_ticks=50\n"
F7 = "f7_at_tick=100\nf7_ticks=50\nf7_priority=20\nf7_threads=1\n"
F8 = "f8_at_tick=300\n"
D2 = "robot_start_y_mm=0\nrobot_heading_mdeg=0\nperson_y_mm=0\ngoal=20000,0,21000,1000\n"


def pad(text, size):
    """text with comment lines added before its last line until it is size bytes (each line at most 120 bytes)."""
    head, last = text[:-1].rsplit("\n", 1)
    head, last = head + "\n", last + "\n"
    need = size - len(text)
    lines = []
    while need > 0:
        n = min(need, 121)
        lines.append("#" + "x" * (n - 2) + "\n" if n >= 2 else "\n")
        need -= len(lines[-1])
    out = head + "".join(lines) + last
    assert len(out) == size, (len(out), size)
    return out


SQ = "obstacle=30000,30000,31000,30000,31000,31000,30000,31000\n"   # a valid square, counter-clockwise


def sq(i):
    """The i-th of 17 valid squares, apart."""
    x = 1000 + 2000 * i
    return "obstacle=%d,50000,%d,50000,%d,51000,%d,51000\n" % (x, x + 1000, x + 1000, x)


def d2(old, new):
    return B5 + D2.replace(old, new)


# (tag, rule, file bytes): each breaks one rule of the plan's table; both readers must refuse with one reason
TABLE = (
    ("F1", "empty", b""),
    ("F2", "v4 4097 bytes", pad(B4, 4097).encode()),
    ("F2", "v5 16385 bytes", pad(B5, 16385).encode()),
    ("F2", "v4 4097 bytes, contract_version=5 in a comment", pad(B4 + "#contract_version=5\n", 4097).encode()),
    ("F3", "no final newline", B4[:-1].encode()),
    ("F4", "carriage return", B4.replace("name=t11\n", "name=t11\r\n").encode()),
    ("F5", "NUL", (B4 + "#a\x00b\n").encode()),
    ("F5", "0x7f", (B4 + "#\x7f\n").encode()),
    ("F5", "0x80", B4.encode() + b"#\x80\n"),
    ("F6", "121 characters", (B4 + "#" + "x" * 120 + "\n").encode()),
    ("F7", "a space", (B5 + F7.replace("f7_ticks=50", "f7_ticks= 50")).encode()),
    ("F8", "not key=value", (B4 + "garbage\n").encode()),
    ("F9", "unknown key after the F7 set (R333 A1)", (B5 + F7 + "f7_extra=1\n").encode()),
    ("F10", "name twice", (B4 + "name=again\n").encode()),
    ("F10", "an F7 key twice", (B5 + F7 + "f7_priority=21\n").encode()),
    ("F10", "contract_version twice", (B5 + "contract_version=5\n").encode()),
    ("F11", "no brake_mm_s2", B4.replace("brake_mm_s2=2000\n", "").encode()),
    ("F12", "contract_version=6", (B4 + "contract_version=6\n").encode()),
    ("F13", "an F6 key in v4", (B4 + F6).encode()),
    ("F13", "an F7 key in v4", (B4 + F7).encode()),
    ("F13", "F8 in v4", (B4 + F8).encode()),
    ("F13", "a 2D key in v4", (B4 + "robot_start_y_mm=0\n").encode()),
    ("K1", "f6_at_tick=0", (B5 + F6.replace("f6_at_tick=100", "f6_at_tick=0")).encode()),
    ("K2", "f6_variant=c", (B5 + F6.replace("f6_variant=a", "f6_variant=c")).encode()),
    ("K3", "f6_ticks=0", (B5 + F6.replace("f6_ticks=50", "f6_ticks=0")).encode()),
    ("K4", "F6 past ticks_total", (B5 + F6.replace("f6_at_tick=100", "f6_at_tick=590")).encode()),
    ("K5", "F6 without f6_ticks", (B5 + F6.replace("f6_ticks=50\n", "")).encode()),
    ("K6", "f7_at_tick=0", (B5 + F7.replace("f7_at_tick=100", "f7_at_tick=0")).encode()),
    ("K7", "f7_ticks=0", (B5 + F7.replace("f7_ticks=50", "f7_ticks=0")).encode()),
    ("K8", "f7_priority=64", (B5 + F7.replace("f7_priority=20", "f7_priority=64")).encode()),
    ("K9", "f7_priority=35 (R333 A1)", (B5 + F7.replace("f7_priority=20", "f7_priority=35")).encode()),
    ("K10", "f7_threads=3", (B5 + F7.replace("f7_threads=1", "f7_threads=3")).encode()),
    ("K11", "F7 past ticks_total", (B5 + F7.replace("f7_ticks=50", "f7_ticks=600")).encode()),
    ("K12", "F7 without f7_threads", (B5 + F7.replace("f7_threads=1\n", "")).encode()),
    ("K13", "f8_at_tick=0 (B4)", (B5 + "f8_at_tick=0\n").encode()),
    ("K14", "f8_at_tick=ticks_total (B4)", (B5 + "f8_at_tick=600\n").encode()),
    ("K14", "f8_at_tick=1234567890", (B5 + "f8_at_tick=1234567890\n").encode()),
    ("T1", "ticks_total=x", B4.replace("ticks_total=600", "ticks_total=x").encode()),
    ("T1", "ticks_total=0600", B4.replace("ticks_total=600", "ticks_total=0600").encode()),
    ("B1", "a NUL byte in an F8 file (R352 B1)", (B5 + F8).encode().replace(b"name=t11", b"name=t\x0011")),
    ("B2", "an F8 file of 16385 bytes (R352 B2; 4097 is valid in v5, D7.4)", pad(B5 + F8, 16385).encode()),
    ("B3", "an F8 file without its final newline (R352 B3)", (B5 + F8)[:-1].encode()),
    ("A1", "a NUL line after the F7 set (R333 A1)", (B5 + F7 + "\x00\n").encode()),
    ("D1.7", "a 2D file without goal", (B5 + D2.replace("goal=20000,0,21000,1000\n", "")).encode()),
)
VALID = (
    ("v4", B4), ("v5", B5), ("v5 F6", B5 + F6), ("v5 F6 none", B5 + F6.replace("f6_ticks=50", "f6_ticks=none")),
    ("v5 F7", B5 + F7), ("v5 F8", B5 + F8), ("v5 2D", B5 + D2), ("v4 4096 bytes", pad(B4, 4096)),
    ("v5 4097 bytes with F7 (R333 A1's size, now valid: D7.4)", pad(B5 + F7, 4097)), ("v5 16384 bytes", pad(B5, 16384)),
    ("comments, empty lines and an obstacle",
     B5 + "# c\n\n" + D2 + "obstacle=30000,30000,31000,30000,31000,31000,30000,31000\n"),
    # T-11b step 4b (R375 T11-01): the 2D edges, accepted by both
    ("16 obstacles", B5 + D2 + "".join(sq(i) for i in range(16))),
    ("a hexagon", B5 + D2 + "obstacle=1000,0,2000,0,3000,1000,2000,2000,1000,2000,0,1000\n"),
    ("a triangle at the field's corner", B5 + D2 + "obstacle=99998,99998,100000,99998,100000,100000\n"),
    ("each 2D number at its limit", B5 + D2.replace("robot_start_y_mm=0", "robot_start_y_mm=100000")
     .replace("robot_heading_mdeg=0", "robot_heading_mdeg=359999").replace("person_y_mm=0", "person_y_mm=100000")
     .replace("goal=20000,0,21000,1000", "goal=0,0,100000,100000") +
     "person_radius_mm=1000\nyaw_accel_mrad_s2=20000\n"),
    ("the lower limits", B5 + D2.replace("goal=20000,0,21000,1000", "goal=0,0,1,1") +
     "person_radius_mm=0\nyaw_accel_mrad_s2=100\n"),
)
# R3 (T-11b step 4b, R375 T11-01: its two 2D files moved to TABLE_2D, which R6 reads)
SIMD_ONLY = (
    ("a name of 33 characters", B4.replace("name=t11", "name=" + "n" * 33)),
    ("person_appear_tick after ticks_total", B4.replace("person_appear_tick=0", "person_appear_tick=700")),
    ("f4_at_tick at ticks_total", B4 + "f4_at_tick=600\n"),
    ("accel_mm_s2=x", B4.replace("accel_mm_s2=1000", "accel_mm_s2=x")),
)
# R6 (T-11b step 4b, R375 T11-01): (rule, file text), each breaking one 2D key value rule; the first two moved from R3
TABLE_2D = (
    ("G10 a malformed goal (from R3)", d2("goal=20000,0,21000,1000", "goal=20000,0")),
    ("G4 robot_heading_mdeg=x (from R3)", d2("robot_heading_mdeg=0", "robot_heading_mdeg=x")),
    ("G2 a 17th obstacle", B5 + D2 + "".join(sq(i) for i in range(17))),
    ("G2 a 17th obstacle, malformed", B5 + D2 + "".join(sq(i) for i in range(16)) + "obstacle=1\n"),
    ("G3 robot_start_y_mm=100001", d2("robot_start_y_mm=0", "robot_start_y_mm=100001")),
    ("G3 robot_start_y_mm=01", d2("robot_start_y_mm=0", "robot_start_y_mm=01")),
    ("G3 person_y_mm=x", d2("person_y_mm=0", "person_y_mm=x")),
    ("G3 person_y_mm empty", d2("person_y_mm=0", "person_y_mm=")),
    ("G4 robot_heading_mdeg=360000", d2("robot_heading_mdeg=0", "robot_heading_mdeg=360000")),
    ("G5 person_radius_mm=1001", B5 + D2 + "person_radius_mm=1001\n"),
    ("G5 person_radius_mm=-1", B5 + D2 + "person_radius_mm=-1\n"),
    ("G6 yaw_accel_mrad_s2=99 (T11-01)", B5 + D2 + "yaw_accel_mrad_s2=99\n"),
    ("G6 yaw_accel_mrad_s2=150", B5 + D2 + "yaw_accel_mrad_s2=150\n"),
    ("G6 yaw_accel_mrad_s2=20100", B5 + D2 + "yaw_accel_mrad_s2=20100\n"),
    ("G6 yaw_accel_mrad_s2=0", B5 + D2 + "yaw_accel_mrad_s2=0\n"),
    ("G7 five numbers", B5 + D2 + "obstacle=0,0,10,0,10\n"),
    ("G7 four vertices and a half", B5 + D2 + "obstacle=0,0,10,0,10,10,0,10,5\n"),
    ("G7 seven vertices", B5 + D2 + "obstacle=" + ",".join(["1"] * 14) + "\n"),
    ("G7 100001", B5 + D2 + "obstacle=0,0,100001,0,0,100\n"),
    ("G7 a trailing comma", B5 + D2 + SQ.replace("\n", ",\n")),
    ("G7 an empty value", B5 + D2 + "obstacle=\n"),
    ("G8 clockwise", B5 + D2 + "obstacle=30000,30000,30000,31000,31000,31000,31000,30000\n"),
    ("G9 a vertex on an edge's line", B5 + D2 + "obstacle=0,0,500,0,1000,0,1000,1000,0,1000\n"),
    ("G9 a repeated vertex", B5 + D2 + "obstacle=0,0,1000,0,1000,0,1000,1000,0,1000\n"),
    ("G9 a bow-tie", B5 + D2 + "obstacle=0,0,1000,1000,1000,0,0,1000\n"),
    ("G9 a dent", B5 + D2 + "obstacle=0,0,1000,0,500,200,1000,1000,0,1000\n"),
    ("G9 three points on a line", B5 + D2 + "obstacle=0,0,500,500,1000,1000\n"),
    ("G10 five numbers", d2("goal=20000,0,21000,1000", "goal=20000,0,21000,1000,5")),
    ("G10 100001", d2("goal=20000,0,21000,1000", "goal=20000,0,100001,1000")),
    ("G11 x1 = x2", d2("goal=20000,0,21000,1000", "goal=20000,0,20000,1000")),
    ("G11 y1 > y2", d2("goal=20000,0,21000,1000", "goal=20000,2000,21000,1000")),
)
F6C = F6.replace("f6_variant=a", "f6_variant=c")
F7P = F7.replace("f7_priority=20", "f7_priority=64")
# R7: (case, file text), two faults each; the runner's first reason must be simd's
ORDER = (
    ("T11-01: an F6 fault, then yaw_accel_mrad_s2=99", B5 + F6C + D2 + "yaw_accel_mrad_s2=99\n"),
    ("T11-01 reversed: yaw_accel_mrad_s2=99, then an F6 fault", B5 + D2 + "yaw_accel_mrad_s2=99\n" + F6C),
    ("an F7 fault, then a clockwise obstacle", B5 + F7P + D2 + "obstacle=0,0,0,10,10,10,10,0\n"),
    ("a clockwise obstacle, then an F7 fault", B5 + D2 + "obstacle=0,0,0,10,10,10,10,0\n" + F7P),
    ("a 2D value fault in a v4 file (the line before OR8)", B4 + "robot_heading_mdeg=x\n"),
    ("a 2D value fault and no goal (the line before D1.7)", B5 + "robot_heading_mdeg=360000\n"),
    ("a 2D value fault, then a repeated 2D key", B5 + D2 + "person_radius_mm=2000\nperson_radius_mm=1\n"),
    ("a repeated 2D key, then a 2D value fault", B5 + D2 + "person_radius_mm=1\nperson_radius_mm=2000\n"),
    ("a 2D value fault, then F7 past ticks_total", B5 + D2 + "yaw_accel_mrad_s2=1\n" +
     F7.replace("f7_ticks=50", "f7_ticks=600")),
    ("a 17th obstacle, then a bad goal", B5 + D2.replace("goal=20000,0,21000,1000\n", "") +
     "".join(sq(i) for i in range(17)) + "goal=1,1,0,0\n"),
)
# the reason word of each rule of TABLE_2D (docs/evidence/T-17/plan.md section 6.1)
WORDS = {"G2": "too_many_obstacles", "G3": "position_out_of_range", "G4": "heading_out_of_range",
         "G5": "radius_out_of_range", "G6": "yaw_accel_out_of_range", "G7": "obstacle_out_of_range",
         "G8": "obstacle_clockwise", "G9": "obstacle_not_convex", "G10": "goal_out_of_range",
         "G11": "goal_out_of_order"}


def seeded_2d(n, seed=20261207):
    """n file texts, each B5 + D2 with one seeded 2D line added (an obstacle, a number key) or the goal replaced."""
    rng = random.Random(seed)

    def num(limit):
        pick = rng.randrange(4)
        if pick == 0:
            return rng.choice(["", "x", "-1", "01", "1.5", str(limit + 1), str(limit + 100), "4294967296"])
        if pick == 1:
            return str(rng.choice([0, 1, limit - 1, limit]))
        return str(rng.randrange(limit + 1))

    out = []
    for i in range(n):
        kind = i % 4
        if kind == 0:   # an obstacle: a small grid makes repeats, lines, dents and turns of both ways
            cnt = rng.choice([1, 4, 5, 6, 6, 6, 7, 8, 8, 8, 9, 10, 10, 12, 12, 13, 14])
            vals = [str(rng.randrange(4) * 1000) if rng.randrange(20) else num(100000) for _ in range(cnt)]
            out.append(B5 + D2 + "obstacle=" + ",".join(vals) + "\n")
        elif kind == 1:   # a goal
            vals = [num(100000) for _ in range(rng.choice([3, 4, 4, 4, 4, 5]))]
            if rng.randrange(2):
                vals = [str(rng.randrange(4)) for _ in range(4)]
            out.append(d2("goal=20000,0,21000,1000", "goal=" + ",".join(vals)))
        elif kind == 2:   # a convex polygon, maybe reversed, with a vertex maybe moved
            k = rng.choice([3, 4, 5, 6])
            turn = [2 * math.pi * j / k + 0.3 for j in range(k)]
            pts = [(50000 + int(10000 * math.cos(t)), 50000 + int(10000 * math.sin(t))) for t in turn]
            if rng.randrange(3) == 0:
                pts.reverse()
            if rng.randrange(3) == 0:
                j = rng.randrange(k)
                pts[j] = (50000, 50000)
            out.append(B5 + D2 + "obstacle=" + ",".join("%d,%d" % p_ for p_ in pts) + "\n")
        else:   # a number key
            key, limit = rng.choice([("robot_start_y_mm", 100000), ("person_y_mm", 100000),
                                     ("robot_heading_mdeg", 359999), ("person_radius_mm", 1000),
                                     ("yaw_accel_mrad_s2", 20000)])
            val = num(limit)
            if key == "yaw_accel_mrad_s2" and rng.randrange(2):
                val = str(rng.randrange(201) * 100)
            if key in ("robot_start_y_mm", "person_y_mm", "robot_heading_mdeg"):
                out.append(d2(key + "=0", key + "=" + val))
            else:
                out.append(B5 + D2 + key + "=" + val + "\n")
    return out
READ = ("    scen_text = run_read_head(scen, RF_SCENARIO_V5_MAX_BYTES + 1u, &scen_len);   /* T-11 (R333 A2): one "
        "read */\n")
HASH = "    sim_sha256_hex(scen_text, scen_len, scen_sha);\n"
CHECK = ("    if (rf_scenario_check(scen_text, scen_len, scen_why, sizeof scen_why) != 0) {   /* T-11: simd's "
         "rules and reasons */\n        char refused[300];\n\n"
         "        snprintf(refused, sizeof refused, \"scenario refused: %s\", scen_why);\n"
         "        free(scen_text);\n        return usage(refused);\n    }\n")


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name, src in (("runner", os.path.join(REPO, "tests", "host", "run_reader_host.c")),
                      ("simd", os.path.join(REPO, "tests", "host", "sim_host.c"))):
        out = os.path.join(TMP.name, name)
        r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", out, src],
                           capture_output=True, text=True, timeout=120)
        EXE[name] = out if r.returncode == 0 else None
        errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
        EXE[name + "_err"] = errs[0].replace(REPO + os.sep, "")


def tearDownModule():
    TMP.cleanup()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def both(tag, data):
    """(the runner's line, simd's line) for one file's bytes: "OK" or "ERR <reason>"."""
    for k in ("runner", "simd"):
        if EXE[k] is None:
            raise AssertionError("%s: the %s driver did not build: %s" % (tag, k, EXE[k + "_err"]))
    fd, path = tempfile.mkstemp(dir=TMP.name, suffix=".scn")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    out = []
    for k, argv in (("runner", [EXE["runner"], path]), ("simd", [EXE["simd"], "scenario", path])):
        r = subprocess.run(argv, capture_output=True, timeout=60)
        text = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()
        line = text[0] if text else "(no output, exit %d)" % r.returncode
        out.append("OK" if line.startswith("OK") else line)
    return out[0], out[1]


def runner_problems(src):
    p = []
    a, h, c, f7 = src.find(READ), src.find(HASH), src.find(CHECK), src.find("    if (rf_read_f7(scen_text, &f7")
    if src.count(READ) != 1 or src.count(HASH) != 1 or src.count(CHECK) != 1:
        p.append("R5: runner.c does not read the scenario once (16385 bytes), hash those bytes and check them once")
    elif not 0 <= a < h < c < f7:
        p.append("R5: the read, the hash, rf_scenario_check and rf_read_f7 are not in that order")
    if "hash_file(scen," in src:
        p.append("R5: runner.c still reads the scenario with hash_file")
    return p


class TestSameReason(unittest.TestCase):
    longMessage = False

    def test_r1_each_rule_same_reason(self):
        for tag, rule, data in TABLE:
            with self.subTest(rule=tag + " " + rule):
                run, sim = both("R1", data)
                self.assertTrue(sim.startswith("ERR "), "R1: %s %s: simd accepts it (%s): the file is wrong" %
                                (tag, rule, sim))
                self.assertEqual(run, sim, "R1: %s %s: runner %r, simd %r" % (tag, rule, run, sim))

    def test_r2_valid_files_accepted(self):
        for name, text in VALID:
            with self.subTest(file=name):
                run, sim = both("R2", text.encode())
                self.assertEqual((run, sim), ("OK", "OK"), "R2: %s: runner %r, simd %r" % (name, run, sim))

    def test_r3_left_to_simd(self):
        for name, text in SIMD_ONLY:
            with self.subTest(file=name):
                run, sim = both("R3", text.encode())
                self.assertEqual(run, "OK", "R3: %s: the runner refuses it: %r" % (name, run))
                self.assertTrue(sim.startswith("ERR "), "R3: %s: simd accepts it: %r" % (name, sim))

    def test_r6_each_2d_value_rule_same_reason(self):
        for rule, text in TABLE_2D:
            with self.subTest(rule=rule):
                run, sim = both("R6", text.encode())
                word = WORDS[rule.split()[0]]
                self.assertIn("(%s, " % word, sim, "R6: %s: simd's reason is not %s: %r" % (rule, word, sim))
                self.assertEqual(run, sim, "R6: %s: runner %r, simd %r" % (rule, run, sim))

    def test_r7_two_faults_same_first_reason(self):
        for case, text in ORDER:
            with self.subTest(case=case):
                run, sim = both("R7", text.encode())
                self.assertTrue(sim.startswith("ERR "), "R7: %s: simd accepts it (%s): the file is wrong" % (case, sim))
                self.assertEqual(run, sim, "R7: %s: runner %r, simd %r" % (case, run, sim))

    def test_r8_seeded_2d_lines(self):
        seen = set()
        for i, text in enumerate(seeded_2d(600)):
            run, sim = both("R8", text.encode())
            if run != sim:
                self.fail("R8: seed case %d: runner %r, simd %r; the line: %r" % (i, run, sim, text.splitlines()[-1]))
            m = re.search(r"\((\w+), D[0-9.]+\)$", sim)
            seen.add("accept" if sim == "OK" else m.group(1) if m else sim)
        want = set(WORDS.values()) - {"too_many_obstacles"} | {"accept"}
        self.assertEqual(want - seen, set(), "R8: the seeds reach no %s" % sorted(want - seen))

    def test_r4_key_lists(self):
        rf, sim = read(os.path.join(INCLUDE, "run_faults.h")), read(os.path.join(INCLUDE, "sim_scenario.h"))

        def names(text, var):
            m = re.search(r"%s\[[A-Z_]+\] = \{(.*?)\};" % var, text, re.S)
            return re.findall(r'"([^"]+)"', m.group(1)) if m else None

        def keys(text, prefix):
            m = re.search(r"enum \w+ \{(.*?)\};", text[text.find("enum " + ("rf_key" if prefix == "RF" else
                                                                             "sim_key")):], re.S)
            return re.findall(r"\b%s_K_(\w+)" % prefix, m.group(1)) if m else None

        self.assertIsNotNone(names(rf, "rf_key_names"), "R4: run_faults.h has no rf_key_names")
        self.assertEqual(names(rf, "rf_key_names"), names(sim, "sim_key_names"), "R4: the key names differ")
        self.assertEqual(keys(rf, "RF"), keys(sim, "SIM"), "R4: the key enums differ")

    def test_r5_runner_reads_once_and_checks_first(self):
        self.assertEqual(runner_problems(read(RUNNER)), [], "R5: %s" % runner_problems(read(RUNNER)))

    def test_m3_r5_fails_on_planted_copies(self):
        src = read(RUNNER)
        planted = (src.replace(CHECK, "", 1), src.replace(HASH, "", 1),
                   src.replace(CHECK, "", 1).replace("        return usage(f8why);\n    }\n",
                                                     "        return usage(f8why);\n    }\n" + CHECK, 1),
                   src.replace("RF_SCENARIO_V5_MAX_BYTES + 1u, &scen_len)", "RF_SCENARIO_V5_MAX_BYTES, &scen_len)", 1))
        for i, text in enumerate(planted):
            with self.subTest(planted=i):
                self.assertNotEqual(text, src, "M3: planted copy %d changed nothing" % i)
                self.assertTrue(runner_problems(text), "M3: planted copy %d passes R5" % i)


if __name__ == "__main__":
    unittest.main()
