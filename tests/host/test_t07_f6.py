"""T-07 M2 (card scope 4; spec D6.9 (a); docs/device-contract.md, "Faults new in v5"; plan Q-P2 and Q-P8): F6 and the F7
FAULT line in simd's portable core, on the host. From f6_at_tick, for f6_ticks (or to the end), the lidar's reading
is the one of tick f6_at_tick - 1 (measured_tick stops advancing, the reading repeats), in both variants; variant b
also holds reads, which the core tells simd's handlers through sim_f6_hold and sim_f6_release_now. FAULT lines:
`FAULT <at> F6 event=onset variant=<a|b> ticks=<n|none>`, `FAULT <at + ticks> F6 event=end variant=<a|b>` (only for a
number), `FAULT <at> F7 priority=<p> threads=<n> ticks=<n|none>`, after F1 and F4 in a tick (D7.2 (a)). The C core
(tests/host/sim_host.c) is compared with tests/host/sim_model.py, written from the documents. The held reads
themselves run only on QNX (the block's traced F6b row). Each failure message starts with the test's tag."""

import os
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


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "sim_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, HOST_C],
                   check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


_n = [0]


def write(text):
    _n[0] += 1
    path = os.path.join(TMP.name, "f%d" % _n[0])
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return path


def host(*args):
    return subprocess.run([EXE] + list(args), capture_output=True, text=True, timeout=60)


def trace_rows(lines):
    rows = []
    for line in lines:
        if line.startswith("TRACE "):
            f = line.split()[1:-1]
            rows.append((int(f[0]), int(f[1]), int(f[2]), int(f[3]), f[4], int(f[5]), int(f[6]), int(f[7]),
                         int(f[8]), int(f[9]), int(f[10])))
    return rows


def f6_cases():
    """[(tag, sc, log)]: the model's random cases made version 5 with F6 (and some with F7), and hand-made edges."""
    out = []
    for seed in range(60):
        rng = sim_model.rng_for(9100 + seed)
        sc, log = sim_model.random_case(rng)
        n = sc["ticks_total"]
        if n < 2:
            continue
        at = rng.randint(1, n - 1)
        ticks = rng.choice([None, rng.randint(1, n - at)])
        sc.update({"contract_version": 5, "f6_at_tick": at, "f6_variant": rng.choice("ab"), "f6_ticks": ticks})
        if seed % 3 == 0:
            sc.update({"f7_at_tick": rng.randint(1, n - 1), "f7_priority": rng.choice([20, 33, 50]),
                       "f7_threads": rng.choice([1, 2])})
            sc["f7_ticks"] = rng.choice([None, rng.randint(1, n - sc["f7_at_tick"])])
        out.append(("rand%d" % seed, sc, log))
    base = {"name": "e", "ticks_total": 600, "robot_start_mm": 0, "person_x_mm": 9000, "person_appear_tick": 0,
            "lidar_latency_ticks": 2, "accel_mm_s2": 1000, "brake_mm_s2": 2000, "contract_version": 5}
    for tag, extra in (("a-100", {"f6_at_tick": 200, "f6_variant": "a", "f6_ticks": 100}),
                       ("b-none", {"f6_at_tick": 200, "f6_variant": "b", "f6_ticks": None}),
                       ("ends-last-tick", {"f6_at_tick": 500, "f6_variant": "b", "f6_ticks": 100}),
                       ("at-1", {"f6_at_tick": 1, "f6_variant": "a", "f6_ticks": 5}),
                       ("invalid-frozen", {"f6_at_tick": 3, "f6_variant": "a", "f6_ticks": 40, "lidar_latency_ticks": 10}),
                       ("lat0", {"f6_at_tick": 50, "f6_variant": "b", "f6_ticks": 1, "lidar_latency_ticks": 0}),
                       ("lat50", {"f6_at_tick": 70, "f6_variant": "a", "f6_ticks": 30, "lidar_latency_ticks": 50}),
                       ("with-f7-same-tick", {"f6_at_tick": 200, "f6_variant": "a", "f6_ticks": 50,
                                              "f7_at_tick": 250, "f7_ticks": 150, "f7_priority": 33, "f7_threads": 2}),
                       ("with-f1-f4", {"f6_at_tick": 100, "f6_variant": "b", "f6_ticks": 10, "person_appear_tick": 100,
                                       "f4_at_tick": 100, "f7_at_tick": 100, "f7_ticks": None, "f7_priority": 20,
                                       "f7_threads": 1})):
        sc = dict(base)
        sc.update(extra)
        out.append((tag, sc, []))
    return out


def model_faults(sc):
    return [l for _, l in sim_model.scenario_faults(sc)]


class TestF6AgainstTheModel(unittest.TestCase):
    def test_trace_and_fault_lines(self):
        for tag, sc, log in f6_cases():
            with self.subTest(case=tag):
                r = host("replay-new", write(sim_model.scenario_text(sc)), write(sim_model.log_text(log)), "F")
                self.assertIn(r.returncode, (0, 3), "F6-run %s: %s" % (tag, r.stdout[-300:]))
                lines = r.stdout.splitlines()
                self.assertEqual(trace_rows(lines), sim_model.run(sc, log).rows, "F6-trace %s" % tag)
                self.assertEqual([l for l in lines if l.startswith("FAULT ")], model_faults(sc), "F6-faults %s" % tag)
                self.assertEqual([l for l in lines if l.startswith("LAUNCH")], [sim_model.launch_line(sc)],
                                 "F6-launch %s" % tag)


class TestF6Rules(unittest.TestCase):
    def section(self, sc):
        r = host("replay-new", write(sim_model.scenario_text(sc)), write(""), "F")
        self.assertEqual(r.returncode, 0, "F6-section: %s" % r.stdout[-300:])
        return r.stdout.splitlines()

    def test_variant_a_rep_tick_is_constant_over_the_fault(self):
        for tag, sc, _ in f6_cases():
            with self.subTest(case=tag):
                rows = trace_rows(self.section(sc))
                at, n = sc["f6_at_tick"], sc["ticks_total"]
                end = n + 1 if sc["f6_ticks"] is None else at + sc["f6_ticks"]
                frozen = rows[at - 1][6:9]
                for k in range(at, end):
                    self.assertEqual(rows[k][6:9], frozen, "F6-frozen %s tick %d" % (tag, k))
                lat = sc["lidar_latency_ticks"]
                for k in range(end, n + 1):   # after the end: the normal reading again
                    want = (rows[k - lat][5], k - lat, 1) if k >= lat else (10000, 0, 0)
                    self.assertEqual(rows[k][6:9], want, "F6-after %s tick %d" % (tag, k))

    def test_fault_line_forms_and_ticks(self):
        base = {"name": "e", "ticks_total": 600, "robot_start_mm": 0, "person_x_mm": 9000, "person_appear_tick": 0,
                "lidar_latency_ticks": 2, "accel_mm_s2": 1000, "brake_mm_s2": 2000, "contract_version": 5,
                "f6_at_tick": 200, "f6_variant": "b", "f6_ticks": 100, "f7_at_tick": 300, "f7_ticks": None,
                "f7_priority": 33, "f7_threads": 2}
        self.assertEqual([l for l in self.section(base) if l.startswith("FAULT ")],
                         ["FAULT 200 F6 event=onset variant=b ticks=100", "FAULT 300 F6 event=end variant=b",
                          "FAULT 300 F7 priority=33 threads=2 ticks=none"], "Q-P2-forms")
        base.update({"f6_ticks": None, "f7_ticks": 150, "f6_variant": "a"})
        self.assertEqual([l for l in self.section(base) if l.startswith("FAULT ")],
                         ["FAULT 200 F6 event=onset variant=a ticks=none",
                          "FAULT 300 F7 priority=33 threads=2 ticks=150"], "Q-P2-forms-none")

    def test_an_end_at_the_last_tick_is_recorded(self):
        sc = {"name": "e", "ticks_total": 600, "robot_start_mm": 0, "person_x_mm": 9000, "person_appear_tick": 0,
              "lidar_latency_ticks": 2, "accel_mm_s2": 1000, "brake_mm_s2": 2000, "contract_version": 5,
              "f6_at_tick": 500, "f6_variant": "a", "f6_ticks": 100}
        self.assertIn("FAULT 600 F6 event=end variant=a", self.section(sc), "Q-P2-end-at-last-tick")

    def test_a_version_4_run_has_no_new_fault(self):
        sc = {"name": "e", "ticks_total": 600, "robot_start_mm": 0, "person_x_mm": 9000, "person_appear_tick": 0,
              "lidar_latency_ticks": 2, "accel_mm_s2": 1000, "brake_mm_s2": 2000}
        lines = self.section(sc)
        self.assertFalse([l for l in lines if re.match(r"FAULT \d+ F[67] ", l)], "F6-v4")
        self.assertIn("LAUNCH prefix=/dev/sim contract=4 plant=1d", lines, "F6-v4-launch")


class TestHoldPredicates(unittest.TestCase):
    """sim_f6_hold (variant b, F6 on at the current tick) and sim_f6_release_now (the first tick after a variant-b
    fault with a length), as simd's lidar and tick handlers read them; and the reading a read gets."""

    def script(self, extra, ops):
        sc = ("name=p\nticks_total=20\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\n"
              "lidar_latency_ticks=2\naccel_mm_s2=1000\nbrake_mm_s2=2000\ncontract_version=5\n" + extra)
        r = host("script", write(sc), write("".join(o + "\n" for o in ops)))
        self.assertEqual(r.returncode, 0, "F6-script: %s" % (r.stdout + r.stderr))
        return r.stdout.splitlines()

    def flags(self, extra):
        out = self.script(extra, ["f6"] + ["tick", "f6"] * 20)
        return [tuple(int(x.split("=")[1]) for x in l.split()[2:]) for l in out if l.startswith("f6 ")]

    def test_variant_b_with_a_length(self):
        got = self.flags("f6_at_tick=5\nf6_variant=b\nf6_ticks=3\n")
        want = [(int(5 <= k < 8), int(5 <= k < 8), int(k == 8)) for k in range(21)]
        self.assertEqual(got, want, "Q-P8-b-3")

    def test_variant_b_to_the_end(self):
        got = self.flags("f6_at_tick=5\nf6_variant=b\nf6_ticks=none\n")
        self.assertEqual(got, [(int(k >= 5), int(k >= 5), 0) for k in range(21)], "Q-P8-b-none")

    def test_variant_a_holds_nothing(self):
        got = self.flags("f6_at_tick=5\nf6_variant=a\nf6_ticks=3\n")
        self.assertEqual(got, [(int(5 <= k < 8), 0, 0) for k in range(21)], "Q-P8-a")

    def test_no_f6_holds_nothing(self):
        self.assertEqual(self.flags(""), [(0, 0, 0)] * 21, "Q-P8-none")

    def test_a_read_during_the_fault_gets_the_frozen_reading(self):
        out = self.script("f6_at_tick=5\nf6_variant=a\nf6_ticks=3\n", ["tick 4", "lidar", "tick", "lidar", "tick 2",
                                                                       "lidar", "tick", "lidar"])
        reads = [l for l in out if l.startswith("lidar ")]
        self.assertEqual(reads[0], reads[1], "F6-read-frozen-onset")
        self.assertEqual(reads[0], reads[2], "F6-read-frozen-last")
        self.assertIn("measured_tick=6", reads[3], "F6-read-after: %s" % reads[3])


class TestAcceptLogRefusesNewFaults(unittest.TestCase):
    """A FAULT F6 or F7 line is never accept-log input: the core makes it from the scenario (as F1, F4, F5). The
    parser already refuses every FAULT line but F2/F3 (a guard, not a change). T-07b M1 (R346 Q-D2, Q-D8): F8 joins
    F2 and F3 as input, so the message the refusal must name says "F2, F3 and F8"."""

    def test_refused(self):
        sc = write("name=p\nticks_total=20\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\n"
                   "lidar_latency_ticks=2\naccel_mm_s2=1000\nbrake_mm_s2=2000\ncontract_version=5\n"
                   "f6_at_tick=5\nf6_variant=a\nf6_ticks=3\n")
        for line in ("FAULT 5 F6 event=onset variant=a ticks=3", "FAULT 8 F6 event=end variant=a",
                     "FAULT 5 F7 priority=33 threads=2 ticks=3"):
            with self.subTest(line=line):
                r = host("replay-new", sc, write(line + "\n"), "F")
                self.assertEqual(r.returncode, 2, "F6-accept-log %s: %s" % (line, r.stdout))
                self.assertIn("only FAULT F2, F3 and F8 lines are input", r.stdout, "F6-accept-log %s" % line)


if __name__ == "__main__":
    unittest.main()
