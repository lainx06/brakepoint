"""simd's portable rules on the host (T-02): target/include/sim_sha256.h, sim_scenario.h and sim_core.h, driven
through tests/host/sim_host.c and compared with hashlib and with tests/host/sim_model.py (a separate Python model of
docs/scenario-format.md, docs/device-contract.md and docs/trace-format.md). No QNX code runs here."""

import hashlib
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HOST_C = os.path.join(REPO, "tests", "host", "sim_host.c")
TMP = None
EXE = None

STD = {"name": "t", "ticks_total": 100, "robot_start_mm": 0, "person_x_mm": 5000, "person_appear_tick": None,
       "lidar_latency_ticks": 2, "accel_mm_s2": 1000, "brake_mm_s2": 2000}


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "sim_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, HOST_C],
                   check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


_n = [0]


def write(data, name=None):
    _n[0] += 1
    path = os.path.join(TMP.name, name or "f%d" % _n[0])
    with open(path, "wb") as f:
        f.write(data.encode("latin-1") if isinstance(data, str) else data)
    return path


def host(*args):
    return subprocess.run([EXE] + list(args), capture_output=True, text=True, timeout=60)


def scen(**kw):
    sc = dict(STD)
    sc.update(kw)
    return sc


def replay(sc, log_text, label="T"):
    sp = write(sim_model.scenario_text(sc) if isinstance(sc, dict) else sc)
    lp = write(log_text)
    return host("replay", sp, lp, label)


def trace_rows(out):
    rows = []
    for line in out.splitlines():
        if line.startswith("TRACE "):
            f = line.split()[1:-1]   # drop the keyword and wall_ns
            rows.append((int(f[0]), int(f[1]), int(f[2]), int(f[3]), f[4], int(f[5]), int(f[6]), int(f[7]),
                         int(f[8]), int(f[9]), int(f[10])))
    return rows


def summary(out):
    line = [l for l in out.splitlines() if l.startswith("SUMMARY ")]
    assert len(line) == 1, out[-500:]
    return dict(kv.split("=", 1) for kv in line[0].split()[1:])


def script(ops, sc=None, mode=None):
    sp = write(sim_model.scenario_text(sc or STD))
    p = write("".join(o + "\n" for o in ops))
    r = host("script", sp, p, *([mode] if mode else []))
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout.splitlines()


def kv_line(line):
    return dict(x.split("=", 1) for x in line.split()[1:] if "=" in x)


class TestSha256(unittest.TestCase):
    def test_against_hashlib(self):
        rng = random.Random(7)
        cases = [b"", b"abc", b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq", b"a" * 1000000]
        cases += [bytes(rng.randrange(256) for _ in range(n)) for n in (1, 55, 56, 57, 63, 64, 65, 119, 120, 127,
                                                                          128, 129, 200, 1000, 4096)]
        for data in cases:
            with self.subTest(n=len(data)):
                r = host("sha256", write(data))
                self.assertEqual(r.stdout.strip(), hashlib.sha256(data).hexdigest())

    def test_fips_180_4_abc_vector(self):
        r = host("sha256", write(b"abc"))
        self.assertEqual(r.stdout.strip(), "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")


class TestScenarioParse(unittest.TestCase):
    def parse(self, text):
        return host("scenario", write(text))

    def test_valid_file_formats_every_key_and_constant(self):
        r = self.parse(sim_model.scenario_text(STD))
        self.assertEqual(r.returncode, 0, r.stdout)
        # T-03a: log_latency_ticks after brake_mm_s2 (0 when absent); T-03b: f4_at_tick after it (none when absent).
        self.assertEqual(r.stdout.strip(),
                         "OK name=t ticks_total=100 robot_start_mm=0 person_x_mm=5000 person_appear_tick=none "
                         "lidar_latency_ticks=2 accel_mm_s2=1000 brake_mm_s2=2000 log_latency_ticks=0 f4_at_tick=none "
                         "robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10")

    def test_comments_and_empty_lines_are_allowed(self):
        r = self.parse("# a comment, with spaces = and all\n\n" + sim_model.scenario_text(STD) + "#end\n")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_the_documents_example_parses(self):
        doc = open(os.path.join(REPO, "docs", "scenario-format.md"), encoding="utf-8").read()
        block = doc.split("Example:\n```\n", 1)[1].split("```", 1)[0]
        r = self.parse(block)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("name=s2-lidar ticks_total=120", r.stdout)

    def refused(self, text, needle):
        r = self.parse(text)
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertTrue(r.stdout.startswith("ERR "), r.stdout)
        self.assertIn(needle, r.stdout)

    def test_every_key_is_required(self):
        for k in sim_model.KEYS:
            with self.subTest(key=k):
                text = "".join(l + "\n" for l in sim_model.scenario_text(STD).splitlines() if not l.startswith(k + "="))
                self.refused(text, "missing key '%s'" % k)

    def test_refusals(self):
        base = sim_model.scenario_text(STD)

        def sub(key, value):
            return re.sub(r"(?m)^%s=.*$" % key, "%s=%s" % (key, value), base)
        cases = [
            (base + "foo=1\n", "unknown key 'foo'"),
            (base + "ticks_total=100\n", "duplicate key 'ticks_total'"),
            (sub("ticks_total", "0"), "ticks_total='0'"),
            (sub("ticks_total", "60001"), "ticks_total='60001'"),
            (sub("ticks_total", "010"), "ticks_total='010'"),
            (sub("robot_start_mm", "100001"), "robot_start_mm='100001'"),
            (sub("robot_start_mm", "-5"), "robot_start_mm='-5'"),
            (sub("robot_start_mm", "+5"), "robot_start_mm='+5'"),
            (sub("person_x_mm", "1e3"), "person_x_mm='1e3'"),
            (sub("lidar_latency_ticks", "51"), "lidar_latency_ticks='51'"),
            (sub("accel_mm_s2", "9"), "accel_mm_s2='9'"),
            (sub("accel_mm_s2", "1005"), "accel_mm_s2='1005'"),
            (sub("accel_mm_s2", "20010"), "accel_mm_s2='20010'"),
            (sub("brake_mm_s2", "0"), "brake_mm_s2='0'"),
            (sub("brake_mm_s2", ""), "brake_mm_s2=''"),
            (sub("person_appear_tick", "never"), "person_appear_tick='never'"),
            (sub("person_appear_tick", "101"), "person_appear_tick=101 is after ticks_total=100"),
            (sub("name", "Upper"), "name='Upper'"),
            (sub("name", "a" * 33), "name="),
            (sub("name", ""), "name=''"),
            (base.replace("\n", "\r\n"), "carriage return"),
            (base[:-1], "does not end with \\n"),
            (base.replace("ticks_total=100", "ticks_total = 100"), "a space"),
            (base + "#" + "x" * 120 + "\n", "longer than 120"),
            (base + "garbage\n", "not key=value"),
            (base + "#caf\xe9\n", "byte 0xe9 is not printable ASCII"),
            (base + "#tab\there\n", "byte 0x09"),
            ("", "the file is empty"),
            (base + ("#" + "x" * 100 + "\n") * 41, "over 4096 bytes"),
        ]
        for text, needle in cases:
            with self.subTest(needle=needle):
                self.refused(text, needle)


class TestPhysicsSteps(unittest.TestCase):
    def test_random_steps_match_the_model(self):
        rng = random.Random(11)
        cases = []
        for _ in range(3000):
            v = rng.randint(-20000, 20000) * 100
            t = rng.choice([rng.randint(-2000, 2000) * 1000, 0, v - v % 1000, -v - (-v) % 1000])
            a, b = rng.randint(1, 2000) * 100, rng.randint(1, 2000) * 100
            cases.append((v, t, a, b))
        r = host("steps", write("".join("%d %d %d %d\n" % c for c in cases)))
        self.assertEqual(r.returncode, 0)
        got = [int(x) for x in r.stdout.split()]
        self.assertEqual(got, [sim_model.next_velocity(*c) for c in cases])

    def test_documented_cases(self):
        cases = [((0, 1000000, 10000, 20000), 10000),         # speeding up
                 ((995000, 1000000, 10000, 20000), 1000000),   # never past the target
                 ((1000000, 0, 10000, 20000), 980000),         # braking
                 ((5000, -1000000, 10000, 20000), 0),          # a reversal brakes to exactly 0 first
                 ((0, -1000000, 10000, 20000), -10000),        # ... then speeds up the other way
                 ((-500000, 1000000, 10000, 20000), -480000),  # reversing from backwards: brake
                 ((300000, 200000, 10000, 20000), 280000),     # slowing: at most dv_brk per tick
                 ((210000, 200000, 10000, 20000), 200000)]     # ... and never past the target
        r = host("steps", write("".join("%d %d %d %d\n" % c for c, _ in cases)))
        self.assertEqual([int(x) for x in r.stdout.split()], [want for _, want in cases])


class TestReplayAgainstModel(unittest.TestCase):
    def check_case(self, sc, log):
        text = sim_model.log_text([(e[0],) + e[1:] for e in log])
        r = replay(sc, text)
        self.assertEqual(r.returncode, 0, r.stdout[-800:] + r.stderr)
        m = sim_model.run(sc, log)
        rows = trace_rows(r.stdout)
        self.assertEqual(len(rows), sc["ticks_total"] + 1)
        self.assertEqual(rows, m.rows)
        got_log = "".join(l + "\n" for l in r.stdout.splitlines() if l.startswith(("WRITER ", "ACCEPT ")))
        self.assertEqual(got_log, text)   # the replay's WRITER/ACCEPT lines equal its input (A2)
        s = summary(r.stdout)
        self.assertEqual((s["ticks"], s["trace"], s["complete"], s["lost"], s["stall"]),
                         (str(sc["ticks_total"]), str(sc["ticks_total"] + 1), "1", "0", "0"))
        self.assertEqual(s["contact"], "none" if m.contact is None else str(m.contact))
        contacts = [l for l in r.stdout.splitlines() if l.startswith("CONTACT ")]
        self.assertEqual(len(contacts), 0 if m.contact is None else 1)
        for a, b in zip(rows, rows[1:]):   # no rounding: x advances by exactly v / 100 on every tick (R33g)
            self.assertEqual(b[2] % 100, 0)
            self.assertEqual(b[1] - a[1], b[2] // 100)

    def test_random_cases(self):
        for seed in range(80):
            sc, log = sim_model.random_case(sim_model.rng_for(seed))
            with self.subTest(seed=seed):
                self.check_case(sc, log)

    def test_random_contact_prone_cases(self):
        contacts = 0
        for seed in range(40):
            sc, log = sim_model.random_case(sim_model.rng_for(1000 + seed), contact_prone=True)
            contacts += sim_model.run(sc, log).contact is not None
            with self.subTest(seed=seed):
                self.check_case(sc, log)
        self.assertGreaterEqual(contacts, 20)   # the comparison must actually cover contact

    def test_s1_worked_example_in_the_doc(self):
        sc = scen(name="s1-physics", ticks_total=500, person_x_mm=0)
        log, seq = [(0, "open")], 0
        for lo, hi, v in ((0, 150, 1000), (150, 220, 0), (220, 300, -500), (300, 431, 1000)):
            for t in range(lo, hi, 5):
                seq += 1
                log.append((t, "accept", seq, v))
        self.check_case(sc, log)
        rows = {r[0]: r for r in sim_model.run(sc, log).rows}
        doc = open(os.path.join(REPO, "docs", "scenario-format.md"), encoding="utf-8").read()
        table = doc.split("### Worked example: S1", 1)[1]
        for m in re.finditer(r"^\| [^|]+ \| [^|]+ \| (\d+) \.\. (\d+) \| (-?\d+) \| (\d+) \|$", table, re.M):
            end = int(m.group(2))
            self.assertEqual((rows[end][2], rows[end][1]), (int(m.group(3)), int(m.group(4))), "tick %d" % end)
        self.assertEqual(len(re.findall(r"^\| [^|]+ \| [^|]+ \| \d+ \.\. \d+ \|", table, re.M)), 11)

    def test_contact_latches_and_overlap_is_kept(self):
        sc = scen(ticks_total=260, person_x_mm=1500, person_appear_tick=0)
        log = [(0, "open")] + [(t, "accept", t // 5 + 1, 1000) for t in range(0, 260, 5)]
        r = replay(sc, sim_model.log_text(log))
        rows = trace_rows(r.stdout)
        self.assertEqual([l for l in r.stdout.splitlines() if l.startswith("CONTACT ")],
                         ["CONTACT 200 1505000 1500000"])
        self.assertEqual(rows[199][5], 5)                       # 5 mm ahead the tick before
        self.assertEqual(rows[200][1:3], (1505000, 1000000))    # R33g: TRACE k keeps the v that moved it
        self.assertEqual(rows[200][5], 0)                       # inside the footprint: range 0
        self.assertTrue(all(r[10] == 1 for r in rows[200:]))
        self.assertTrue(all(r[1:3] == (1505000, 0) for r in rows[201:]))   # stopped from tick k+1 on
        self.assertTrue(all(r[10] == 0 for r in rows[:200]))

    def test_true_range_rounds_up(self):
        # The robot moves 100, 300, 600 um in ticks 1-3 (speeding up at 1000 mm/s^2); the person is 3 mm ahead.
        sc = scen(ticks_total=4, person_x_mm=3, person_appear_tick=0, lidar_latency_ticks=0)
        rows = trace_rows(replay(sc, "WRITER 0 open\nACCEPT 0 1 2000\n").stdout)
        self.assertEqual([(r[1], r[5]) for r in rows], [(0, 3), (100, 3), (300, 3), (600, 3), (1000, 2)])
        sc = scen(ticks_total=1, person_x_mm=0, person_appear_tick=0, lidar_latency_ticks=0)
        self.assertEqual(trace_rows(replay(sc, "").stdout)[0][5], 0)   # p = x: inside the footprint

    def test_same_replay_twice_is_identical(self):
        sc, log = sim_model.random_case(sim_model.rng_for(1234))
        text = sim_model.log_text(log)
        a, b = replay(sc, text), replay(sc, text)
        self.assertTrue(trace_rows(a.stdout))
        self.assertEqual(trace_rows(a.stdout), trace_rows(b.stdout))


HOST_MUTANTS = os.path.join(REPO, "docs", "evidence", "T-02", "mutants", "host")
X = 600000
# T-02 B-T02-05 (Codex round, R39): the footprint [x - 600 mm, x] includes both edges (docs/scenario-format.md,
# "Contact"); the true range is 0 inside, rounded up to whole mm ahead, the maximum behind ("Lidar").
# (x_um, p_um, present) -> (in the footprint, true range mm), derived by hand from those sections.
EDGES = [((X, X, 1), (1, 0)), ((X, X + 1, 1), (0, 1)), ((X, X - 600000, 1), (1, 0)), ((X, X - 600001, 1), (0, 10000)),
         ((X, X, 0), (1, 10000)), ((X, X - 600000, 0), (1, 10000))]
# End to end through a replay: (name, scenario keys, accept log, tick, contact tick or None, true range, x_um at tick).
# accel_mm_s2=10 moves the robot exactly 1 um in its first tick (v = 100 um/s, x += v / 100).
E2E = [
    ("rear edge inside", dict(robot_start_mm=600, person_x_mm=0, person_appear_tick=0, lidar_latency_ticks=0,
                              ticks_total=1), "", 0, 0, 0, 600000),
    ("front edge inside", dict(robot_start_mm=600, person_x_mm=600, person_appear_tick=0, lidar_latency_ticks=0,
                               ticks_total=1), "", 0, 0, 0, 600000),
    ("rear 1 um outside", dict(robot_start_mm=600, person_x_mm=0, person_appear_tick=1, lidar_latency_ticks=0,
                               ticks_total=1, accel_mm_s2=10), "WRITER 0 open\nACCEPT 0 1 1\n", 1, None, 10000, 600001),
    ("front 1 um outside", dict(robot_start_mm=1, person_x_mm=1, person_appear_tick=1, lidar_latency_ticks=0,
                                ticks_total=1, accel_mm_s2=10), "WRITER 0 open\nACCEPT 0 1 -1\n", 1, None, 1, 999),
]


def edge_problems(exe):
    """Every footprint edge case through the sim_host at exe; the list of mismatches (empty: all as documented)."""
    probs = []
    fp = write("".join("%d %d %d\n" % c for c, _ in EDGES))
    r = subprocess.run([exe, "footprint", fp], capture_output=True, text=True, timeout=60)
    got = r.stdout.splitlines()
    for (c, (inside, rng)), line in zip(EDGES, got + [""] * len(EDGES)):
        if line != "in=%d range=%d" % (inside, rng):
            probs.append("footprint %s: %r, expected in=%d range=%d" % (c, line, inside, rng))
    for name, keys, log, k, contact, rng, x in E2E:
        r = subprocess.run([exe, "replay", write(sim_model.scenario_text(scen(**keys))), write(log), "E"],
                           capture_output=True, text=True, timeout=60)
        rows = trace_rows(r.stdout)
        contacts = [l for l in r.stdout.splitlines() if l.startswith("CONTACT ")]
        want = [] if contact is None else ["CONTACT %d %d %d" % (contact, x, keys["person_x_mm"] * 1000)]
        if r.returncode != 0 or len(rows) <= k or contacts != want or rows[k][1] != x or rows[k][5] != rng \
                or rows[k][10] != (contact is not None):
            probs.append("%s: rc=%d row %s contacts %s, expected x=%d range=%d contact %s" % (
                name, r.returncode, rows[k] if len(rows) > k else None, contacts, x, rng, want))
    return probs


class TestFootprintEdges(unittest.TestCase):
    """B-T02-05: both footprint edges, and 1 um outside each, in the core, in the model and end to end."""

    def test_core(self):
        self.assertEqual(edge_problems(EXE), [])

    def test_model(self):
        for (x, p, present), (inside, rng) in EDGES:
            self.assertEqual((int(sim_model.in_footprint(x, p)), sim_model.true_range_mm(present, x, p)),
                             (inside, rng), (x, p, present))
        for name, keys, log, k, contact, rng, x in E2E:
            entries = []
            for f in (l.split() for l in log.splitlines()):
                entries.append((int(f[1]), f[2]) if f[0] == "WRITER" else (int(f[1]), "accept", int(f[2]), int(f[3])))
            m = sim_model.run(scen(**keys), entries)
            self.assertEqual((m.rows[k][1], m.rows[k][5], m.contact), (x, rng, contact), name)

    def test_host_mutants_are_caught(self):
        patches = sorted(f for f in os.listdir(HOST_MUTANTS) if f.endswith(".patch"))
        self.assertEqual(patches, ["h1.patch", "h2.patch"])
        for name in patches:
            with self.subTest(mutant=name), tempfile.TemporaryDirectory() as d:
                os.makedirs(os.path.join(d, "target"))
                subprocess.run(["cp", "-a", INCLUDE, os.path.join(d, "target", "include")], check=True)
                with open(os.path.join(HOST_MUTANTS, name), "rb") as f:
                    p = subprocess.run(["patch", "-p1", "--batch", "--forward", "-d", d], stdin=f, capture_output=True,
                                       text=True, timeout=30)
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                exe = os.path.join(d, "sim_host")
                subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I",
                                os.path.join(d, "target", "include"), "-o", exe, HOST_C],
                               check=True, capture_output=True, timeout=120)
                self.assertNotEqual(edge_problems(exe), [], "%s survives the footprint edge tests" % name)


class TestReplayRefusals(unittest.TestCase):
    def test_load_refusals(self):
        sc = scen(ticks_total=50)
        cases = [("WRITER 0 open\r\n", "carriage return"),
                 ("WRITER 5 open\nACCEPT 4 1 100\n", "tick 4 is lower than the line before"),
                 ("WRITER 50 open\n", "tick 50 is not below ticks_total=50"),
                 ("WRITER 0 shut\n", "not 'WRITER"),
                 ("ACCEPT 0 01 100\n", "not 'WRITER"),
                 ("ACCEPT 0 1 -0\n", "not 'WRITER"),
                 ("ACCEPT 0 1 +5\n", "not 'WRITER"),
                 ("ACCEPT 0 1 10000\n", "not 'WRITER"),
                 ("ACCEPT 0  1 100\n", "not 'WRITER"),
                 ("ACCEPT 0 1 100 \n", "not 'WRITER"),
                 ("ACCEPT 0 1 100 7\n", "not 'WRITER"),
                 ("REJECT 0 1 100\n", "not 'WRITER"),
                 ("WRITER 0 open", "does not end with \\n"),
                 ("#" + "x" * 64 + "\n", "longer than 64")]
        for text, needle in cases:
            with self.subTest(needle=needle, text=text):
                r = replay(sc, text)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn(needle, r.stdout)

    def test_comments_and_empty_lines_are_allowed(self):
        r = replay(scen(ticks_total=20), "# schedule\n\nWRITER 0 open\nACCEPT 0 1 100\n")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("REPLAY sha256=", r.stdout)
        self.assertIn(" entries=2\n", r.stdout)

    def test_refused_at_its_tick(self):
        cases = [("ACCEPT 3 1 100\n", 3),                                     # no writer
                 ("WRITER 0 open\nWRITER 2 open\n", 2),                      # second open
                 ("WRITER 4 close\n", 4),                                     # close with no writer
                 ("WRITER 0 open\nACCEPT 0 5 100\nACCEPT 1 5 100\n", 1),      # old seq
                 ("WRITER 0 open\nACCEPT 0 1 2001\n", 0),                     # velocity out of range
                 ("WRITER 0 open\nACCEPT 0 1 100\nACCEPT 12 2 100\n", 12)]    # while EXPIRED (from tick 10)
        for text, tick in cases:
            with self.subTest(text=text):
                r = replay(scen(ticks_total=40), text)
                self.assertEqual(r.returncode, 4, r.stdout)
                s = summary(r.stdout)
                self.assertEqual((s["complete"], s["ticks"]), ("0", str(tick)))
                self.assertTrue(r.stdout.rstrip().endswith("=== CRASHLAB END simd.T rc=4"))
                self.assertIn("refused", r.stderr)


class TestMotorRules(unittest.TestCase):
    def test_single_writer(self):
        out = script(["open", "open", "close", "open"])
        self.assertEqual(out, ["open OK", "open EBUSY", "close", "open OK"])

    def test_validation_order_and_reasons(self):
        out = script(["open", "cmd 1 100", "raw 11", "raw 13", "magic 2 100", "version 3 100", "cmd 4 2001",
                      "cmd 1 100", "cmd 0 100", "status"])
        self.assertEqual(out[1:9], ["cmd 1 100 OK", "raw 11 EMSGSIZE", "raw 13 EMSGSIZE", "magic 2 100 EPROTO",
                                    "version 3 100 EPROTO", "cmd 4 2001 EINVAL", "cmd 1 100 EINVAL",
                                    "cmd 0 100 EINVAL"])
        st = kv_line(out[9])
        self.assertEqual((st["v"], st["seq"], st["accepted"], st["rejected"], st["reason"]), ("100", "1", "1", "7",
                                                                                            "5"))

    def test_lease_is_exactly_10_ticks(self):
        out = script(["open", "tick 3", "cmd 1 500", "tick 9", "status", "tick", "status"])
        a, b = kv_line(out[4]), kv_line(out[6])
        self.assertEqual((a["state"], a["tick"], a["accept_tick"]), ("OK", "12", "3"))
        self.assertEqual((b["state"], b["v"], b["tick"], b["change_tick"], b["expired"]),
                         ("EXPIRED", "0", "13", "13", "1"))

    def test_rejected_commands_do_not_renew_the_lease(self):
        out = script(["open", "cmd 1 500", "tick 5", "cmd 1 500", "raw 3", "tick 4", "status", "tick", "status"])
        self.assertEqual(kv_line(out[6])["state"], "OK")
        b = kv_line(out[8])
        self.assertEqual((b["state"], b["change_tick"], b["accept_tick"]), ("EXPIRED", "10", "0"))

    def test_latch_after_expired_and_recovery_by_reopen(self):
        out = script(["open", "cmd 1 500", "tick 10", "cmd 2 100", "raw 11", "cmd 3 0", "status", "close", "open",
                      "cmd 1 250", "status"])
        self.assertEqual(out[3:6], ["cmd 2 100 ETIMEDOUT", "raw 11 ETIMEDOUT", "cmd 3 0 ETIMEDOUT"])
        a = kv_line(out[6])
        self.assertEqual((a["state"], a["v"], a["rejected"], a["reason"]), ("EXPIRED", "0", "3", "6"))
        b = kv_line(out[10])
        self.assertEqual((b["state"], b["v"], b["seq"]), ("OK", "250", "1"))

    def test_l3_open_clears_the_lease_fields(self):
        out = script(["open", "tick 2", "cmd 1 500", "tick 3", "close", "open", "status"])
        st = kv_line(out[-1])
        self.assertEqual((st["state"], st["accept_ns"], st["accept_tick"], st["seq"], st["v"]),
                         ("IDLE", "0", "0", "0", "0"))
        self.assertNotEqual(st["change_ns"], "0")

    def test_f5_reject_event_seq(self):
        out = script(["open", "cmd 7 100", "raw 11", "magic 9 100", "cmd 7 100", "tick 10", "cmd 8 100", "events"])
        evs = [tuple(int(x) for x in e.split(":")) for e in out[-1].split()[4:]]
        rejects = [(e[2], e[4]) for e in evs if e[0] == 3]   # (seq, reason)
        self.assertEqual(rejects, [(0, 1), (9, 2), (7, 5), (0, 6)])   # SIZE 0, MAGIC 9, SEQ 7, EXPIRED 0

    def test_events_carry_ticks_and_version_2(self):
        out = script(["open", "tick 4", "cmd 1 100", "tick 10", "close", "events", "status"])
        head = out[-2].split()[:4]
        self.assertEqual(head, ["events", "total=4", "count=4", "version=2"])
        evs = [tuple(int(x) for x in e.split(":")) for e in out[-2].split()[4:]]
        self.assertEqual([(e[0], e[1]) for e in evs], [(1, 0), (2, 4), (4, 14), (5, 14)])
        st = kv_line(out[-1])
        self.assertEqual((st["version"], st["mode"], st["prio"]), ("2", "0", "0"))

    def test_replay_mode_refuses_a_live_writer(self):
        out = script(["open", "status"], mode="replay")
        self.assertEqual(out[0], "open EBUSY")
        self.assertEqual(kv_line(out[1])["mode"], "1")

    def test_lidar_reading(self):
        sc = scen(person_x_mm=3000, person_appear_tick=1, lidar_latency_ticks=2)
        out = script(["lidar", "tick", "lidar", "tick", "lidar", "tick", "lidar"], sc=sc)
        self.assertEqual(out[0], "lidar magic=0x4c53 version=1 valid=0 measured_tick=0 range_mm=10000")   # R33h
        self.assertEqual(out[2], "lidar magic=0x4c53 version=1 valid=0 measured_tick=0 range_mm=10000")
        self.assertEqual(out[4], "lidar magic=0x4c53 version=1 valid=1 measured_tick=0 range_mm=10000")
        self.assertEqual(out[6], "lidar magic=0x4c53 version=1 valid=1 measured_tick=1 range_mm=3000")

    def test_stall_lines_and_lateness(self):
        out = script(["tick", "gap 30", "gap 31", "gap 250", "gap 14", "trace"])
        text = "\n".join(out)
        self.assertEqual([l for l in out if l.startswith("STALL ")], ["STALL 3 31.000", "STALL 4 250.000"])
        self.assertEqual(text.index("STALL 4 250.000") + len("STALL 4 250.000\n"), text.index("TRACE 4 "))
        s = kv_line([l for l in out if l.startswith("SUMMARY ")][0])
        self.assertEqual((s["stall"], s["max_lateness_ns"]), ("2", "240000000"))
        rows = trace_rows(text)
        self.assertEqual([r[0] for r in rows], [0, 1, 2, 3, 4, 5])   # no tick skipped by a stall

    def test_nothing_is_recorded_after_the_last_tick(self):
        """R33d: a writer still open at the end is not recorded as closing, and no late command is recorded."""
        out = script(["open", "cmd 1 100", "tick 5", "events", "close", "cmd 2 100", "events", "trace"],
                     sc=scen(ticks_total=5))
        self.assertEqual(out[2], "tick now=5")
        self.assertEqual(out[3], out[6])   # the motor event log did not grow
        self.assertEqual([l for l in out if l.startswith(("WRITER ", "ACCEPT "))], ["WRITER 0 open", "ACCEPT 0 1 100"])
        s = kv_line([l for l in out if l.startswith("SUMMARY ")][0])
        self.assertEqual((s["writer"], s["accept"], s["complete"]), ("1", "1", "1"))


class TestTickDeadline(unittest.TestCase):
    """R33b: the one-shot timer's next deadline (sim_next_deadline)."""

    def test_rule(self):
        t = 10000000
        cases = [((5 * t, 5 * t + 1000), 6 * t),         # on time: the fixed 10 ms grid
                 ((5 * t, 5 * t + t - 1), 6 * t),         # late but the next deadline is still ahead
                 ((5 * t, 6 * t), 7 * t),                 # the next deadline is now: restart from now
                 ((5 * t, 5 * t + 250000000), 5 * t + 260000000)]   # after a 250 ms stop: no catch-up
        r = host("deadline", write("".join("%d %d\n" % c for c, _ in cases)))
        self.assertEqual([int(x) for x in r.stdout.split()], [want for _, want in cases])

    def test_grid_does_not_drift_and_never_bursts(self):
        t, d, now = 10000000, 0, 0
        lines = []
        for k in range(200):   # each tick handled 0.3 ms after its deadline; tick 100 handled 250 ms late
            lines.append((d, now))
            d = d + t if d + t > now else now + t
            now = d + (250000000 if k == 99 else 300000)
        r = host("deadline", write("".join("%d %d\n" % c for c in lines)))
        got = [int(x) for x in r.stdout.split()]
        self.assertEqual(len(got), 200)
        for (prev, now), nxt in zip(lines, got):
            self.assertGreater(nxt, now)
            self.assertTrue(nxt == prev + t or nxt == now + t)
        self.assertEqual(got[98] - got[0], 98 * t)     # on time: exactly on the grid, no drift

class TestTraceLineFormat(unittest.TestCase):
    def test_head_and_end_lines(self):
        r = replay(scen(ticks_total=3), "WRITER 0 open\nACCEPT 1 1 10\nWRITER 2 close\n", label="S9")
        lines = r.stdout.splitlines()
        self.assertEqual(lines[0], "=== CRASHLAB BEGIN simd.S9")
        self.assertRegex(lines[1], r"^SCENARIO sha256=[0-9a-f]{64} file=f\d+ name=t ticks_total=3 .* mode=replay$")
        self.assertRegex(lines[2], r"^REPLAY sha256=[0-9a-f]{64} file=f\d+ entries=3$")
        self.assertEqual(lines[-1], "=== CRASHLAB END simd.S9 rc=0")
        self.assertEqual(lines[3:-1][:2], ["TRACE 0 0 0 0 IDLE 10000 10000 0 0 0 0 1000000000", "WRITER 0 open"])
        self.assertIn("TRACE 1 0 0 0 IDLE 10000 10000 0 0 0 0 1010000000", lines)
        self.assertEqual(lines[lines.index("TRACE 1 0 0 0 IDLE 10000 10000 0 0 0 0 1010000000") + 1],
                         "ACCEPT 1 1 10")
        # T-03a form (R50 Q5): log= and fault= after stall=; the other fields as in T-02.
        self.assertEqual(lines[-2], "SUMMARY ticks=3 trace=4 accept=1 writer=2 stall=0 log=0 fault=0 contact=none "
                                    "max_lateness_ns=0 lost=0 complete=1")


if __name__ == "__main__":
    unittest.main()
