"""T-03a: the core's log rule, FAULT records and the optional scenario key, on the host (target/include/sim_core.h and
sim_scenario.h through tests/host/sim_host.c), against tests/host/sim_model.py and docs/device-contract.md,
docs/scenario-format.md and docs/trace-format.md. No QNX code runs here.

What is checked: log_latency_ticks is optional (0 when absent), always printed, bounded and not duplicated; FAULT F1
and F5 come from the scenario exactly as the documents say; a replay reproduces LOG and FAULT F2/F3 entries line for
line, and its plant is the same as without them (a log write never moves the robot); every way the replay must
refuse a LOG or FAULT entry, at load (rc 2) or at its tick (rc 4), with its own message; the live rules simd uses
(a write is due at accept + L, 32 waiting at most, resolve) through the script mode; a live run's accept log
replays to the same section.
"""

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

STD = {"name": "t", "ticks_total": 60, "robot_start_mm": 0, "person_x_mm": 5000, "person_appear_tick": None,
       "lidar_latency_ticks": 2, "accel_mm_s2": 1000, "brake_mm_s2": 2000}
INPUT = ("WRITER ", "ACCEPT ", "LOG ")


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
    with open(path, "w", encoding="ascii") as f:
        f.write(text)
    return path


def host(*args):
    return subprocess.run([EXE] + list(args), capture_output=True, text=True, timeout=60)


def scen(**kw):
    sc = dict(STD)
    sc.update(kw)
    return sc


def replay(sc, log_text):
    return host("replay", write(sim_model.scenario_text(sc)), write(log_text), "T")


def script(sc, ops):
    return host("script", write(sim_model.scenario_text(sc)), write("".join(o + "\n" for o in ops)))


def is_input(line):
    # T-07b M1 (R346 Q-D2, Q-D8): FAULT F8 is accept-log input as F2 and F3, so the input lines gain it
    return line.startswith(INPUT) or (line.startswith("FAULT ") and line.split()[2] in ("F2", "F3", "F8"))


def lines_of(text, pred):
    return [l for l in text.splitlines() if pred(l)]


def summary(text):
    line = next(l for l in text.splitlines() if l.startswith("SUMMARY "))
    return dict(t.split("=", 1) for t in line.split()[1:])


def plant(text):
    return [l.rsplit(" ", 1)[0] for l in text.splitlines() if l.startswith("TRACE ")]


class TestScenarioKey(unittest.TestCase):
    def parse(self, text):
        return host("scenario", write(text))

    def test_absent_means_zero_and_is_printed(self):
        r = self.parse(sim_model.scenario_text(STD))
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn(" brake_mm_s2=2000 log_latency_ticks=0 f4_at_tick=none robot_length_mm=600 ", r.stdout)

    def test_present_values(self):
        for v in (0, 1, 8, 100):
            with self.subTest(v=v):
                r = self.parse(sim_model.scenario_text(scen(log_latency_ticks=v)))
                self.assertEqual(r.returncode, 0, r.stdout)
                self.assertIn(" log_latency_ticks=%d " % v, r.stdout)

    def test_refusals(self):
        base = sim_model.scenario_text(STD)
        for text, needle in ((base + "log_latency_ticks=101\n", "log_latency_ticks='101' is malformed or out of range"),
                             (base + "log_latency_ticks=08\n", "log_latency_ticks='08' is malformed"),
                             (base + "log_latency_ticks=-1\n", "log_latency_ticks='-1' is malformed"),
                             (base + "log_latency_ticks=3\nlog_latency_ticks=3\n", "duplicate key 'log_latency_ticks'")):
            with self.subTest(needle=needle):
                r = self.parse(text)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn(needle, r.stdout)

    def test_the_other_keys_stay_required(self):
        for k in sim_model.KEYS:
            with self.subTest(key=k):
                text = "".join(l + "\n" for l in sim_model.scenario_text(scen(log_latency_ticks=3)).splitlines()
                               if not l.startswith(k + "="))
                r = self.parse(text)
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertIn("missing key '%s'" % k, r.stdout)

    def test_doc_names_the_key(self):
        doc = open(os.path.join(REPO, "docs", "scenario-format.md"), encoding="utf-8").read()
        self.assertIn("| `log_latency_ticks` | 0 .. 100; optional, 0 when absent |", doc)


class TestScenarioFaults(unittest.TestCase):
    def faults(self, sc):
        r = replay(sc, "")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return lines_of(r.stdout, lambda l: l.startswith("FAULT ")), r.stdout

    def test_f1_at_the_appear_tick_only_from_tick_1(self):
        for appear, want in ((None, []), (0, []), (1, ["FAULT 1 F1 person_x_mm=5000"]),
                             (40, ["FAULT 40 F1 person_x_mm=5000"]), (60, ["FAULT 60 F1 person_x_mm=5000"])):
            with self.subTest(appear=appear):
                sc = scen(person_appear_tick=appear)
                got, out = self.faults(sc)
                self.assertEqual(got, want)
                self.assertEqual(got, [l for _, l in sim_model.scenario_faults(sc)])
                if want:   # printed in its tick's block, right after TRACE (and CONTACT)
                    lines = out.splitlines()
                    i = lines.index(want[0])
                    self.assertTrue(lines[i - 1].startswith(("TRACE %d " % appear, "CONTACT %d " % appear)))

    def test_f5_at_tick_0_when_the_latency_is_at_least_1(self):
        for lat, want in ((0, []), (1, ["FAULT 0 F5 log_latency_ticks=1"]), (100, ["FAULT 0 F5 log_latency_ticks=100"])):
            with self.subTest(lat=lat):
                got, _ = self.faults(scen(log_latency_ticks=lat))
                self.assertEqual(got, want)

    def test_both_and_the_summary_counts(self):
        sc = scen(log_latency_ticks=8, person_appear_tick=30)
        got, out = self.faults(sc)
        self.assertEqual(got, ["FAULT 0 F5 log_latency_ticks=8", "FAULT 30 F1 person_x_mm=5000"])
        s = summary(out)
        self.assertEqual((s["log"], s["fault"]), ("0", "2"))


class TestReplayLogAndFaults(unittest.TestCase):
    def case(self, seed):
        rng = sim_model.rng_for(5000 + seed)
        sc, log = sim_model.random_case(rng)
        sc["log_latency_ticks"] = rng.choice([0, 1, 3, 8, rng.randint(0, 100)])
        writes = sim_model.random_log_writes(rng, sc)
        entries = [(e[0], 0, sim_model.log_text([e]).rstrip("\n")) for e in log]
        entries += [(w[0], 1, sim_model.log_write_line(w)) for w in writes]
        for _ in range(rng.choice([0, 0, 1])):
            k = rng.randint(0, sc["ticks_total"] - 1)
            f = rng.choice(["F2 signal=SIGKILL", "F3 signal=SIGSTOP"])
            entries.append((k, 2, "FAULT %d %s pgid=%d sent=%d" % (k, f, rng.randint(2, 99999), rng.choice([0, 1]))))
        entries.sort(key=lambda e: (e[0], e[1]))   # stable: WRITER/ACCEPT, then LOG, then FAULT, within a tick
        return sc, log, writes, "".join(e[2] + "\n" for e in entries)

    def test_random_cases_reproduce_their_input_and_plant(self):
        n_logs = 0
        for seed in range(50):
            sc, log, writes, text = self.case(seed)
            with self.subTest(seed=seed):
                r = replay(sc, text)
                self.assertEqual(r.returncode, 0, r.stdout[-600:] + r.stderr)
                self.assertEqual("".join(l + "\n" for l in r.stdout.splitlines() if is_input(l)), text)
                plain = replay(sc, sim_model.log_text([(e[0],) + e[1:] for e in log]))
                self.assertEqual(plant(r.stdout), plant(plain.stdout))   # a log write never moves the robot
                self.assertEqual(lines_of(r.stdout, lambda l: l.startswith("FAULT ") and l.split()[2] in ("F1", "F5")),
                                 [l for _, l in sim_model.scenario_faults(sc)])
                s = summary(r.stdout)
                self.assertEqual(int(s["log"]), len(writes))
                self.assertEqual(int(s["fault"]), len(lines_of(r.stdout, lambda l: l.startswith("FAULT "))))
                for w in writes:
                    self.assertTrue(sim_model.log_done_ok(sc, w[0], w[2], w[3]), w)
                n_logs += len(writes)
        self.assertGreater(n_logs, 200)   # the cases do exercise the rule

    def refused_at(self, sc, text, rc, needle):
        r = replay(sc, text)
        self.assertEqual(r.returncode, rc, r.stdout[-300:] + r.stderr)
        self.assertIn(needle, r.stdout + r.stderr)

    def test_entries_the_rule_does_not_reproduce_stop_the_run(self):
        sc = scen(log_latency_ticks=5)
        cases = [
            ("LOG 3 10 replied 9\n", "line 1 at tick 8 refused (LOG not replied at its due tick)"),     # due 8
            ("LOG 3 10 lost 7\n", "line 1 at tick 8 refused (LOG not replied at its due tick)"),
            ("LOG 3 10 unblocked 8\n", "line 1 at tick 8 refused (LOG not replied at its due tick)"),  # not before due
            ("LOG 3 10 closed 12\n", "line 1 at tick 8 refused (LOG not replied at its due tick)"),
            ("LOG 3 10 end none\n", "line 1 at tick 8 refused (LOG not replied at its due tick)"),     # due in the run
            ("LOG 58 10 replied 60\n", "line 1 at tick 60 refused (LOG still waiting at the end)"),    # due 63 > 60
            ("".join("LOG 2 5 replied 7\n" for _ in range(33)), "line 33 at tick 2 refused (more than 32 LOG writes"),
        ]
        for text, needle in cases:
            with self.subTest(text=text[:30]):
                self.refused_at(sc, text, 4, needle)
        self.refused_at(scen(), "LOG 3 10 unblocked 3\n", 4, "LOG not replied at its due tick")   # latency 0

    def test_the_rule_reproduces_each_outcome(self):
        sc = scen(log_latency_ticks=5)
        text = "LOG 3 10 replied 8\nLOG 3 20 lost 8\nLOG 4 30 unblocked 4\nLOG 4 40 closed 8\nLOG 57 50 end none\n"
        r = replay(sc, text)
        self.assertEqual(r.returncode, 0, r.stdout[-300:] + r.stderr)
        self.assertEqual(lines_of(r.stdout, lambda l: l.startswith("LOG ")), text.splitlines())
        self.assertEqual(summary(r.stdout)["complete"], "1")

    def test_load_refusals(self):
        sc = scen(log_latency_ticks=5)
        cases = [
            # T-07b M1 (R346 Q-D2, Q-D8): the message names F8 beside F2 and F3, the accept log's input faults
            ("FAULT 3 F1 person_x_mm=10\n",
             "only FAULT F2, F3 and F8 lines are input (F1 and F5 come from the scenario)"),
            ("FAULT 0 F5 log_latency_ticks=5\n", "only FAULT F2, F3 and F8 lines are input"),
            ("FAULT 3 F2 signal=SIGSTOP pgid=5 sent=1\n", "not 'FAULT <tick> F2 signal=SIGKILL|F3 signal=SIGSTOP"),
            ("FAULT 3 F3 signal=SIGKILL pgid=5 sent=1\n", "not 'FAULT <tick> F2"),
            ("FAULT 3 F2 signal=SIGKILL pgid=1 sent=1\n", "not 'FAULT <tick> F2"),
            ("FAULT 3 F2 signal=SIGKILL pgid=5 sent=2\n", "not 'FAULT <tick> F2"),
            ("FAULT 3 F2 signal=SIGKILL pgid=5\n", "not 'FAULT <tick> F2"),
            ("LOG 3 0 replied 8\n", "not 'LOG <tick> <1..256 bytes> <outcome> <done_tick|none>'"),
            ("LOG 3 257 replied 8\n", "not 'LOG <tick> <1..256 bytes>"),
            ("LOG 3 10 waiting 8\n", "not 'LOG <tick> <1..256 bytes>"),
            ("LOG 3 10 end 8\n", "a LOG line with outcome end has done tick none"),
            ("LOG 3 10 replied none\n", "a LOG line's done tick is from its tick to ticks_total"),
            ("LOG 3 10 unblocked 2\n", "a LOG line's done tick is from its tick to ticks_total"),
            ("LOG 3 10 replied 61\n", "a LOG line's done tick is from its tick to ticks_total"),
            ("LOG 60 10 end none\n", "tick 60 is not below ticks_total=60"),
            ("LOG 5 10 replied 10\nLOG 4 10 replied 9\n", "line 2: tick 4 is lower than the line before (5)"),
        ]
        for text, needle in cases:
            with self.subTest(text=text[:34]):
                self.refused_at(sc, text, 2, needle)

    def test_a_fault_entry_is_recorded_at_its_tick(self):
        r = replay(scen(), "FAULT 7 F3 signal=SIGSTOP pgid=4321 sent=1\n")
        self.assertEqual(r.returncode, 0, r.stdout[-300:])
        lines = r.stdout.splitlines()
        i = lines.index("FAULT 7 F3 signal=SIGSTOP pgid=4321 sent=1")
        self.assertTrue(lines[i - 1].startswith("TRACE 7 "))

    def test_t02_accept_logs_still_replay_unchanged(self):
        fix = os.path.join(REPO, "target", "tests", "fixtures")
        for stem in ("s1", "s2", "s3", "s4"):
            with self.subTest(stem=stem):
                r = host("replay", os.path.join(fix, stem + ".scn"), os.path.join(fix, stem + ".accept"), "T")
                self.assertEqual(r.returncode, 0, r.stdout[-300:] + r.stderr)
                body = open(os.path.join(fix, stem + ".accept"), encoding="ascii").read().splitlines()
                want = [l for l in body if l and not l.startswith("#")]
                self.assertEqual(lines_of(r.stdout, is_input), want)


class TestLiveRules(unittest.TestCase):
    """The rules simd's handlers use (sim_rule_log_accept, sim_log_due, sim_rule_log_resolve, sim_rule_fault), driven
    by sim_host's script mode as simd drives them."""

    def test_due_at_accept_plus_latency_and_replied_then(self):
        r = script(scen(log_latency_ticks=4), ["log 10", "tick 3", "status", "tick", "trace"])
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("LOG 0 10 replied 4", r.stdout)

    def test_latency_zero_is_replied_at_once(self):
        r = script(scen(), ["tick 5", "log 256", "trace"])
        self.assertIn("log 256 slot=0 waiting=0", r.stdout)
        self.assertIn("LOG 5 256 replied 5", r.stdout)

    def test_at_most_32_wait_and_the_33rd_is_refused_unrecorded(self):
        r = script(scen(log_latency_ticks=50), ["log 1"] * 33 + ["tick", "log 2", "trace"])
        self.assertEqual(r.stdout.count(" EAGAIN"), 2, r.stdout[:400])   # the 33rd, and one more while 32 wait
        self.assertIn("log 1 slot=31 waiting=32", r.stdout)
        self.assertEqual(summary(r.stdout)["log"], "32")

    def test_unblocked_and_closed_free_their_slot(self):
        r = script(scen(log_latency_ticks=50), ["log 1", "log 2", "tick 2", "resolve 0 unblocked",
                                                "resolve 1 closed", "log 3", "trace"])
        self.assertIn("resolve 1 closed waiting=0", r.stdout)
        self.assertIn("log 3 slot=0 waiting=1", r.stdout)
        self.assertIn("LOG 0 1 unblocked 2", r.stdout)
        self.assertIn("LOG 0 2 closed 2", r.stdout)

    def test_a_late_or_early_reply_is_recorded_as_it_happened(self):
        """The record keeps what the caller did: a reply sent before its due tick shows its own tick, which the
        replay (and lab_test, and a6) then disagree with."""
        r = script(scen(log_latency_ticks=5), ["autoreply off", "log 9", "resolve 0 replied", "tick 7", "trace"])
        self.assertIn("LOG 0 9 replied 0", r.stdout)
        text = "".join(l + "\n" for l in r.stdout.splitlines() if is_input(l))
        rr = replay(scen(log_latency_ticks=5, ticks_total=60), text)
        self.assertEqual(rr.returncode, 4, rr.stdout[-200:])

    def test_fault_record(self):
        r = script(scen(), ["tick 4", "fault F2 777 1", "fault F3 778 0", "trace"])
        self.assertIn("FAULT 4 F2 signal=SIGKILL pgid=777 sent=1", r.stdout)
        self.assertIn("FAULT 4 F3 signal=SIGSTOP pgid=778 sent=0", r.stdout)

    def test_live_accept_log_replays_to_the_same_section(self):
        sc = scen(log_latency_ticks=3, person_appear_tick=5, ticks_total=40)
        ops = ["open", "cmd 1 500", "log 10", "log 20", "tick 2", "log 30", "fault F2 1234 1", "log 5",
               "resolve 3 closed", "tick 20", "cmd 2 0", "log 7", "tick 16", "log 8", "tick 2", "trace"]
        live = script(sc, ops)
        self.assertEqual(live.returncode, 0, live.stdout)
        text = "".join(l + "\n" for l in live.stdout.splitlines() if is_input(l))
        self.assertIn("LOG 38 8 end none", text)
        rep = replay(sc, text)
        self.assertEqual(rep.returncode, 0, rep.stdout[-300:] + rep.stderr)

        def norm(out):
            keep = ("TRACE", "CONTACT", "WRITER", "ACCEPT", "LOG", "FAULT")
            return [re.sub(r" \d+$", "", l) if l.startswith("TRACE ") else l
                    for l in out.splitlines() if l.split(" ", 1)[0] in keep]
        self.assertEqual(norm(rep.stdout), norm(live.stdout))


class TestT02Form(unittest.TestCase):
    """sim_model.to_t02_form maps a T-03a section to the T-02 form; it refuses what the T-02 form cannot hold."""

    def test_maps_a_section_without_log_lines(self):
        r = replay(scen(person_appear_tick=10), "WRITER 0 open\nACCEPT 0 1 100\n")
        out = sim_model.to_t02_form(r.stdout.splitlines())
        self.assertFalse(any(l.startswith("FAULT ") for l in out))
        self.assertTrue(any(" brake_mm_s2=2000 robot_length_mm=600 " in l for l in out))
        self.assertTrue(any(re.match(r"^SUMMARY ticks=60 trace=61 accept=1 writer=1 stall=0 contact=", l) for l in out))

    def test_refuses_what_t02_cannot_hold(self):
        for sc, text in ((scen(log_latency_ticks=2), ""), (scen(log_latency_ticks=2), "LOG 1 4 replied 3\n"),
                         (scen(), "FAULT 3 F2 signal=SIGKILL pgid=9 sent=1\n")):
            with self.subTest(text=text):
                r = replay(sc, text)
                with self.assertRaises(AssertionError):
                    sim_model.to_t02_form(r.stdout.splitlines())


if __name__ == "__main__":
    unittest.main()
