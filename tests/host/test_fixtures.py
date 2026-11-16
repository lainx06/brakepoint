"""sim_test's fixtures and trace reader on the host (T-02).

- Every fixture under target/tests/fixtures/ parses (simd's own parser, via sim_host), and every accept log replays
  cleanly with its scenario.
- s1.expect and s3.expect (derived by hand from docs/scenario-format.md) equal tests/host/sim_model.py and simd's
  core at every listed tick.
- The properties the S tests rely on hold for the fixtures (S2: the reported range changes every tick from tick 64,
  R33i; S4: the replayed schedule covers EXPIRED, a close and a reopen).
- target/include/sim_trace_read.h (sim_test's reader, written from docs/trace-format.md) reads the core's traces
  exactly and refuses broken ones.
- sim_test.c reads simd only through the contract and the trace format: it includes neither sim_core.h nor
  sim_scenario.h, directly or through sim_trace_read.h.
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
FIX = os.path.join(REPO, "target", "tests", "fixtures")
HOSTS = {"sim_host": os.path.join(REPO, "tests", "host", "sim_host.c"),
         "trace_read_host": os.path.join(REPO, "tests", "host", "trace_read_host.c")}
SCENARIOS = {"t-motor": dict(ticks_total=6000, person_appear_tick=None),
             "s1": dict(name="s1-physics", ticks_total=500, person_appear_tick=None, lidar_latency_ticks=2),
             "s2": dict(name="s2-lidar", ticks_total=120, person_x_mm=6000, person_appear_tick=60,
                        lidar_latency_ticks=3),
             "s3": dict(name="s3-contact", ticks_total=260, person_x_mm=1500, person_appear_tick=0),
             "s4": dict(name="s4-determinism", ticks_total=300),
             "s5": dict(name="s5-prio", ticks_total=900, person_appear_tick=None),
             "s6": dict(name="s6-stall", ticks_total=200, person_appear_tick=None),
             # B-T02-06 (R39): S2's long invalid lidar phase
             "s2-early": dict(name="s2-early", ticks_total=120, person_x_mm=0, person_appear_tick=None,
                              lidar_latency_ticks=50),
             # T-03a (the lab suite; numbers frozen by tests/host/test_ctrl.py, R50 Q7)
             "f0": dict(name="f0-cruise", ticks_total=400, person_appear_tick=None, lidar_latency_ticks=2),
             "f1": dict(name="f1-person", ticks_total=700, person_x_mm=9000, person_appear_tick=300,
                        lidar_latency_ticks=2),
             "f2": dict(name="f2-crash", ticks_total=700, person_x_mm=7000, person_appear_tick=0, lidar_latency_ticks=2),
             "f3": dict(name="f3-freeze", ticks_total=700, person_x_mm=7000, person_appear_tick=0,
                        lidar_latency_ticks=2),
             # T-03b (the lab suite; C9): F4 declared at tick 40, no person (the robot's motion is as C1)
             "f4": dict(name="f4-motor", ticks_total=400, person_appear_tick=None, lidar_latency_ticks=2,
                        f4_at_tick=40),
             "f5": dict(name="f5-slowlog", ticks_total=700, person_x_mm=9000, person_appear_tick=300,
                        lidar_latency_ticks=2, log_latency_ticks=8),
             "l1": dict(name="l1-contract", ticks_total=400, person_appear_tick=None, log_latency_ticks=50),
             "l2": dict(name="l2-latency", ticks_total=400, person_appear_tick=None, log_latency_ticks=7),
             "l3": dict(name="l3-killed", ticks_total=300, person_appear_tick=None, log_latency_ticks=50)}
TMP = None
EXE = {}


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name, src in HOSTS.items():
        EXE[name] = os.path.join(TMP.name, name)
        subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE[name], src],
                       check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


def run(exe, *args):
    return subprocess.run([EXE[exe]] + list(args), capture_output=True, text=True, timeout=60)


def fixture(name):
    return os.path.join(FIX, name)


def scenario(stem):
    return sim_model.parse_scenario(open(fixture(stem + ".scn"), encoding="ascii").read())


def log_of(stem):
    out = []
    for line in open(fixture(stem + ".accept"), encoding="ascii").read().split("\n"):
        if not line or line.startswith("#"):
            continue
        f = line.split()
        out.append((int(f[1]), "accept", int(f[2]), int(f[3])) if f[0] == "ACCEPT" else (int(f[1]), f[2]))
    return out


def replay_text(stem, label):
    r = run("sim_host", "replay", fixture(stem + ".scn"), fixture(stem + ".accept"), label)
    assert r.returncode == 0, r.stdout[-500:] + r.stderr
    return r.stdout


def write(text):
    fd, path = tempfile.mkstemp(dir=TMP.name)
    with os.fdopen(fd, "w", encoding="latin-1") as f:
        f.write(text)
    return path


class TestFixtureFiles(unittest.TestCase):
    def test_scenarios_parse_with_the_stated_values(self):
        for stem, want in SCENARIOS.items():
            with self.subTest(stem=stem):
                r = run("sim_host", "scenario", fixture(stem + ".scn"))
                self.assertEqual(r.returncode, 0, r.stdout)
                sc = scenario(stem)
                for k, v in want.items():
                    self.assertEqual(sc[k], v, k)
                self.assertEqual((sc["accel_mm_s2"], sc["brake_mm_s2"]), (1000, 2000))   # standard values

    def test_the_fixture_folder_holds_exactly_these_files(self):
        want = {s + ".scn" for s in SCENARIOS} | {"s1.accept", "s2.accept", "s3.accept", "s4.accept", "s1.expect",
                                                   "s3.expect"}
        self.assertEqual(set(os.listdir(FIX)), want)

    def test_s2_early_lidar_phases(self):
        # B-T02-06 (R39): with no writer, ticks 0-49 are invalid (range 10000, measured tick 0), from 50 on valid
        r = run("sim_host", "replay", fixture("s2-early.scn"), write(""), "S2-early")
        self.assertEqual(r.returncode, 0, r.stdout[-500:] + r.stderr)
        rows = [l.split() for l in r.stdout.splitlines() if l.startswith("TRACE ")]
        self.assertEqual(len(rows), 121)
        for f in rows:
            k = int(f[1])
            want = ("10000", "0", "0") if k < 50 else ("10000", str(k - 50), "1")
            self.assertEqual((f[7], f[8], f[9]), want, k)
        m = sim_model.run(scenario("s2-early"), [])
        self.assertEqual([tuple(map(str, row[6:9])) for row in m.rows], [(f[7], f[8], f[9]) for f in rows])

    def test_accept_logs_replay_cleanly(self):
        for stem in ("s1", "s2", "s3", "s4"):
            with self.subTest(stem=stem):
                out = replay_text(stem, stem.upper())
                self.assertIn(" complete=1\n", out)
                self.assertTrue(out.rstrip().endswith("rc=0"))

    def test_fixture_files_are_lf_ascii(self):
        for name in os.listdir(FIX):
            data = open(fixture(name), "rb").read()
            with self.subTest(name=name):
                self.assertTrue(data.endswith(b"\n"))
                self.assertNotIn(b"\r", data)
                self.assertTrue(all(32 <= b < 127 or b == 10 for b in data))


class TestExpectedValues(unittest.TestCase):
    def check(self, stem):
        r = run("trace_read_host", "expect", fixture(stem + ".expect"))
        self.assertEqual(r.returncode, 0, r.stdout)
        m = sim_model.run(scenario(stem), log_of(stem))
        c_rows = {}
        for line in replay_text(stem, "X").splitlines():
            if line.startswith("TRACE "):
                f = line.split()
                c_rows[int(f[1])] = f
        n = 0
        for line in r.stdout.splitlines():
            f = line.split()
            if f[0] == "TICK":
                k, x, v, state = int(f[1]), int(f[2]), int(f[3]), f[4]
                self.assertEqual((m.rows[k][1], m.rows[k][2], m.rows[k][4]), (x, v, state), "model tick %d" % k)
                self.assertEqual((int(c_rows[k][2]), int(c_rows[k][3]), c_rows[k][5]), (x, v, state), "C tick %d" % k)
            elif f[0] == "RANGE":
                k, mm = int(f[1]), int(f[2])
                self.assertEqual(m.rows[k][5], mm, "model range tick %d" % k)
                self.assertEqual(int(c_rows[k][6]), mm, "C range tick %d" % k)
            else:
                self.assertEqual(m.contact, int(f[1]))
            n += 1
        return n

    def test_s1_expect(self):
        self.assertGreaterEqual(self.check("s1"), 30)

    def test_s3_expect(self):
        self.assertGreaterEqual(self.check("s3"), 10)
        text = open(fixture("s3.expect"), encoding="ascii").read()
        self.assertIn("TICK 200 1505000 1000000 OK", text)   # R33g: the contact tick keeps its v
        self.assertIn("TICK 201 1505000 0 OK", text)

    def test_s2_reported_range_changes_every_tick_from_64(self):
        rows = sim_model.run(scenario("s2"), log_of("s2")).rows
        self.assertTrue(all(rows[k][6] != rows[k - 1][6] for k in range(64, len(rows))))   # R33i
        self.assertEqual(min(k for k, r in enumerate(rows) if r[8] == 1 and r[6] < 10000), 63)
        self.assertGreaterEqual(len(rows) - 63, 40)   # room for 20 reads at distinct ticks

    def test_s4_schedule_covers_state_changes(self):
        m = sim_model.run(scenario("s4"), log_of("s4"))
        states = [r[4] for r in m.rows]
        self.assertEqual(states.index("EXPIRED"), 205)
        self.assertIn("DISCONNECTED", states)
        self.assertEqual(sum(1 for e in m.events if e[1] == "open"), 2)


class TestTraceReader(unittest.TestCase):
    def test_reads_the_cores_traces_exactly(self):
        for stem in ("s1", "s2", "s3", "s4"):
            text = replay_text(stem, "S" + stem[1])
            r = run("trace_read_host", "trace", write(text), "S" + stem[1])
            with self.subTest(stem=stem):
                self.assertEqual(r.returncode, 0, r.stdout[:300])
                head, rest = r.stdout.split("\n", 1)
                plant, alog, _ = rest.split("--\n", 2)
                want_plant = "".join(l.rsplit(" ", 1)[0] + "\n" for l in text.splitlines() if l.startswith("TRACE "))
                want_alog = "".join(l + "\n" for l in text.splitlines() if l.startswith(("WRITER ", "ACCEPT ")))
                self.assertEqual(plant, want_plant)
                self.assertEqual(alog, want_alog)
                self.assertIn("rows=%d " % (scenario(stem)["ticks_total"] + 1), head)

    def test_reads_stall_and_contact_lines(self):
        sp = write(sim_model.scenario_text(dict(scenario("s3"), ticks_total=8, person_x_mm=0)))
        ops = write("open\ncmd 1 100\ntick\ngap 250\ntick 6\ntrace\n")
        lines = subprocess.run([EXE["sim_host"], "script", sp, ops], capture_output=True, text=True).stdout.splitlines()
        first = next(i for i, l in enumerate(lines) if l.startswith(("TRACE ", "STALL ")))
        # the script mode prints the trace without a head: add the head the way simd prints it
        sec = "=== CRASHLAB BEGIN simd.script\nSCENARIO sha256=%s file=x name=s3-contact\n" % ("0" * 64) + \
            "".join(l + "\n" for l in lines[first:])
        r = run("trace_read_host", "trace", write(sec), "script")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertRegex(r.stdout, r"^OK rows=9 events=2 stalls=1 contacts=1 contact_tick=0 ")

    def test_reads_log_and_fault_lines(self):
        """T-03a: LOG and FAULT lines are read exactly; the accept log holds LOG and FAULT F2/F3, never F1/F5."""
        sp = write(sim_model.scenario_text(dict(scenario("s3"), ticks_total=30, person_x_mm=9000, person_appear_tick=4,
                                                log_latency_ticks=3)))
        ops = write("open\ncmd 1 100\nlog 10\ntick 2\nfault F3 4321 1\nlog 256\nresolve 0 unblocked\n"
                    "tick 26\nlog 9\ntick 2\ntrace\n")
        lines = subprocess.run([EXE["sim_host"], "script", sp, ops], capture_output=True, text=True).stdout.splitlines()
        first = next(i for i, l in enumerate(lines) if l.startswith(("TRACE ", "STALL ")))
        sec = "=== CRASHLAB BEGIN simd.script\nSCENARIO sha256=%s file=x name=s3-contact\n" % ("0" * 64) + \
            "".join(l + "\n" for l in lines[first:])
        r = run("trace_read_host", "trace", write(sec), "script")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertRegex(r.stdout, r"^OK rows=31 events=2 stalls=0 contacts=0 contact_tick=0 max_lateness=0 logs=3 faults=3\n")
        _, alog, parsed = r.stdout.split("\n", 1)[1].split("--\n", 2)
        self.assertEqual(alog, "WRITER 0 open\nACCEPT 0 1 100\nLOG 0 10 unblocked 2\n"
                               "FAULT 2 F3 signal=SIGSTOP pgid=4321 sent=1\nLOG 2 256 replied 5\nLOG 28 9 end none\n")
        self.assertEqual(parsed, "log 0 10 unblocked 2\nlog 2 256 replied 5\nlog 28 9 end -1\n"
                                 "fault 0 F5 3 -1\nfault 2 F3 4321 1\nfault 4 F1 9000 -1\n")
        bad = [
            ("LOG 0 10 unblocked 2", "LOG 0 0 unblocked 2"), ("LOG 0 10 unblocked 2", "LOG 0 257 unblocked 2"),
            ("LOG 0 10 unblocked 2", "LOG 0 10 waiting 2"), ("LOG 28 9 end none", "LOG 28 9 end 29"),
            ("LOG 0 10 unblocked 2", "LOG 0 10 unblocked none"), ("LOG 2 256 replied 5", "LOG 2 256 replied 1"),
            ("LOG 0 10 unblocked 2", "LOG 0 10 unblocked 2 x"), ("LOG 0 10 unblocked 2", "LOG 1 10 unblocked 2"),
            ("FAULT 2 F3 signal=SIGSTOP pgid=4321 sent=1", "FAULT 2 F3 signal=SIGKILL pgid=4321 sent=1"),
            ("FAULT 2 F3 signal=SIGSTOP pgid=4321 sent=1", "FAULT 2 F3 signal=SIGSTOP pgid=1 sent=1"),
            ("FAULT 2 F3 signal=SIGSTOP pgid=4321 sent=1", "FAULT 2 F3 signal=SIGSTOP pgid=4321 sent=2"),
            ("FAULT 2 F3 signal=SIGSTOP pgid=4321 sent=1", "FAULT 2 F4 signal=SIGSTOP pgid=4321 sent=1"),
            ("FAULT 0 F5 log_latency_ticks=3", "FAULT 0 F5 log_latency_ticks=0"),
            ("FAULT 4 F1 person_x_mm=9000", "FAULT 5 F1 person_x_mm=9000"),
        ]
        for old, new in bad:
            with self.subTest(line=new):
                self.assertIn(old + "\n", sec)
                self.refused(sec.replace(old + "\n", new + "\n", 1), "script", "malformed_line")
        for old, new in (("log=3 ", "log=2 "), ("fault=3 ", "fault=4 ")):
            with self.subTest(summary=new):
                self.assertIn(old, sec)
                self.refused(sec.replace(old, new, 1), "script", "incomplete_or_inconsistent")
        t02 = re.sub(r" log=\d+ fault=\d+", "", sec)   # the T-02 SUMMARY form is not read by the T-03a reader
        self.refused(t02, "script", "malformed_line")

    def test_writer_witness_reduced_to_plain_in_accept_log(self):
        """R97 #2: a live WRITER open carries simd's uid/gid/type witness (R96 #1). The target's own trace reader
        (sim_trace_read.h, run here via trace_read_host) must reduce it to the plain 'WRITER <t> open' in the accept
        log -- the witness is kernel evidence, not a replay input (the core cannot recompute it) -- so simd --replay
        (plain-only parser) accepts it and D1's C7-replay is not empty. Red before the fix (the extended line was
        kept), green after."""
        sp = write(sim_model.scenario_text(dict(scenario("s3"), ticks_total=4, person_x_mm=0)))
        ops = write("open_as 1000 1000 default__ctl\ncmd 1 100\ntick 4\ntrace\n")
        lines = subprocess.run([EXE["sim_host"], "script", sp, ops], capture_output=True, text=True).stdout.splitlines()
        first = next(i for i, l in enumerate(lines) if l.startswith(("TRACE ", "STALL ")))
        sec = "=== CRASHLAB BEGIN simd.script\nSCENARIO sha256=%s file=x name=s3\n" % ("0" * 64) + \
            "".join(l + "\n" for l in lines[first:])
        self.assertIn("WRITER 0 open uid=1000 gid=1000 type=default__ctl", sec)   # the section has the witness form
        r = run("trace_read_host", "trace", write(sec), "script")
        self.assertEqual(r.returncode, 0, r.stdout)
        _, alog, _ = r.stdout.split("\n", 1)[1].split("--\n", 2)
        self.assertIn("WRITER 0 open\n", alog)   # reduced to the plain form in the accept log
        self.assertNotIn("uid=", alog)           # the witness is dropped (it is evidence, not a replay input)
        replay = run("sim_host", "replay", sp, write(alog), "R")   # and the plain accept log replays through the core
        self.assertEqual(replay.returncode, 0, replay.stdout + replay.stderr)

    def test_empty_type_witness_stays_plain_writer(self):
        """R99 #1: a motor open with no security type (the no-secpol sim image) records no witness, so simd emits the
        plain 'WRITER <t> open' (the T-02 format) -- not an extended line with an empty 'type=', which the trace reader
        cannot parse. That empty-type witness was the regression `make sim` found (S4/S5/S6 malformed). Red before the
        fix (an extended WRITER, type= empty, unreadable), green after (plain, parses)."""
        sp = write(sim_model.scenario_text(dict(scenario("s3"), ticks_total=4, person_x_mm=0)))
        ops = write("open_anon 0 0\ncmd 1 100\ntick 4\ntrace\n")
        lines = subprocess.run([EXE["sim_host"], "script", sp, ops], capture_output=True, text=True).stdout.splitlines()
        first = next(i for i, l in enumerate(lines) if l.startswith(("TRACE ", "STALL ")))
        sec = "=== CRASHLAB BEGIN simd.script\nSCENARIO sha256=%s file=x name=s3\n" % ("0" * 64) + \
            "".join(l + "\n" for l in lines[first:])
        self.assertIn("WRITER 0 open\n", sec)   # the plain T-02 form
        self.assertNotIn("type=", sec)          # no empty-type witness was emitted
        r = run("trace_read_host", "trace", write(sec), "script")   # the target reader parses it (no malformed line)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertRegex(r.stdout, r"^OK ")

    def refused(self, text, label, needle):
        r = run("trace_read_host", "trace", write(text), label)
        self.assertEqual(r.returncode, 2, r.stdout[:200])
        self.assertIn(needle, r.stdout)

    def test_refusals(self):
        good = replay_text("s2", "S2")
        lines = good.splitlines()
        trace_at = next(i for i, l in enumerate(lines) if l.startswith("TRACE 5 "))
        cases = [
            ("\n".join(lines[:-1]) + "\n", "unfinished"),                                     # no END
            (good.replace("rc=0\n", "rc=3\n"), "incomplete_or_inconsistent"),
            (good.replace("complete=1", "complete=0"), "incomplete_or_inconsistent"),
            (good.replace("lost=0", "lost=1"), "incomplete_or_inconsistent"),
            ("\n".join(lines[:trace_at] + lines[trace_at + 1:]) + "\n", "malformed_line"),    # a tick missing
            ("\n".join(lines[:trace_at] + [lines[trace_at] + " 7"] + lines[trace_at + 1:]) + "\n", "malformed_line"),
            ("\n".join(lines[:trace_at] + ["NOISE here"] + lines[trace_at:]) + "\n", "malformed_line"),
            ("\n".join(lines[:trace_at] + ["STALL 5 31.0"] + lines[trace_at:]) + "\n", "malformed_line"),
            ("\n".join([lines[0]] + lines[2:]) + "\n", "malformed_line"),                     # no SCENARIO line
            (good.replace("accept=24", "accept=23"), "incomplete_or_inconsistent"),
            ("", "missing_or_empty"),
        ]
        for text, needle in cases:
            with self.subTest(needle=needle):
                self.refused(text, "S2", needle)
        self.refused(good, "S3", "malformed_line_1")   # another section's label


class TestIndependence(unittest.TestCase):
    ALLOWED = {"fc_common.h", "sim_lidar.h", "sim_motor.h", "sim_trace_read.h"}

    def includes(self, path):
        return re.findall(r'(?m)^#include "([^"]+)"', open(path, encoding="utf-8").read())

    def test_sim_test_does_not_include_simds_rules(self):
        src = os.path.join(REPO, "target", "tests", "sim_test.c")
        seen, todo = set(), self.includes(src)
        while todo:
            h = todo.pop()
            if h not in seen:
                seen.add(h)
                todo += self.includes(os.path.join(INCLUDE, h))
        self.assertTrue(seen <= self.ALLOWED | {"stddef.h", "stdint.h"}, sorted(seen))
        self.assertNotIn("sim_core.h", seen)
        self.assertNotIn("sim_scenario.h", seen)


class TestTraceReaderClientLines(unittest.TestCase):
    """T-03c, R115: the target reader (sim_trace_read.h, lab_test's) reads simd's CLIENT lines, keeps them out of its
    accept log -- as the host's (host/evidence.py) does: the two accept-log builders are separate (the T-03b R96
    lesson) -- and refuses one out of its tick's block or not in the documented form."""

    def section(self):
        sp = write(sim_model.scenario_text(dict(scenario("s3"), ticks_total=8, person_x_mm=0)))
        ops = write("open\nclient lidar r 1001 1000 1000 default__ctl\ncmd 1 100\ntick\n"
                    "client log w 900 0 0 default\ntick 7\ntrace\n")
        lines = subprocess.run([EXE["sim_host"], "script", sp, ops], capture_output=True, text=True).stdout.splitlines()
        first = next(i for i, l in enumerate(lines) if l.startswith(("TRACE ", "STALL ")))
        return "=== CRASHLAB BEGIN simd.script\nSCENARIO sha256=%s file=x name=s3\n" % ("0" * 64) + \
            "".join(l + "\n" for l in lines[first:])

    def test_read_and_not_an_accept_log_input(self):
        sys.path.insert(0, os.path.join(REPO, "host"))
        import evidence  # noqa: E402 (host/evidence.py, the host's accept-log builder)

        sec = self.section()
        self.assertIn("\nCLIENT 0 device=lidar access=r pid=1001 uid=1000 gid=1000 type=default__ctl\n", sec)
        self.assertIn("\nCLIENT 1 device=log access=w pid=900 uid=0 gid=0 type=default\n", sec)
        r = run("trace_read_host", "trace", write(sec), "script")
        self.assertEqual(r.returncode, 0, r.stdout)
        alog = r.stdout.split("--\n")[1]
        self.assertNotIn("CLIENT", alog)
        host = evidence.accept_log(sec.splitlines())
        self.assertEqual(alog, host)

    def test_refused_out_of_its_block_or_form(self):
        sec = self.section()
        for old, new in (("CLIENT 1 device=log", "CLIENT 2 device=log"), ("access=w pid=900", "access=x pid=900"),
                         ("pid=900 uid=0", "pid=900 uid=x"), ("type=default\n", "type=default extra\n")):
            with self.subTest(new=new):
                self.assertIn(old, sec)
                r = run("trace_read_host", "trace", write(sec.replace(old, new, 1)), "script")
                self.assertEqual(r.returncode, 2, r.stdout)

class TestR131NoAccessOpen(unittest.TestCase):
    """T-03c R131 #1: a connect simd grants with neither read nor write -- the boundary_probe's stat() of /dev/sim/log,
    which stopped the first T-03c lab run -- is recorded with access=none (the core's printer, as simd's witness_open
    passes it access 0), read by the target reader, kept out of the accept log; an undocumented access value is
    refused."""

    def section(self, access):
        sp = write(sim_model.scenario_text(dict(scenario("s3"), ticks_total=8, person_x_mm=0)))
        ops = write("open\ncmd 1 100\ntick\nclient log %s 1001 1000 1000 default__ctl\ntick 7\ntrace\n" % access)
        lines = subprocess.run([EXE["sim_host"], "script", sp, ops], capture_output=True, text=True).stdout.splitlines()
        first = next(i for i, l in enumerate(lines) if l.startswith(("TRACE ", "STALL ")))
        return "=== CRASHLAB BEGIN simd.script\nSCENARIO sha256=%s file=x name=s3\n" % ("0" * 64) + \
            "".join(l + "\n" for l in lines[first:])

    def test_a_stat_is_recorded_as_access_none_and_read(self):
        sec = self.section("none")
        self.assertIn("\nCLIENT 1 device=log access=none pid=1001 uid=1000 gid=1000 type=default__ctl\n", sec)
        r = run("trace_read_host", "trace", write(sec), "script")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("CLIENT", r.stdout.split("--\n")[1])

    def test_an_undocumented_access_value_is_refused(self):
        sec = self.section("zzz")   # sim_host records an access no open has; the printer's fallback is "?"
        self.assertIn(" access=? ", sec)
        self.assertEqual(run("trace_read_host", "trace", write(sec), "script").returncode, 2)
        good = self.section("none")
        for bad in ("access=rwx", "access=nonex", "access=", "access=NONE"):
            with self.subTest(bad=bad):
                r = run("trace_read_host", "trace", write(good.replace("access=none", bad, 1)), "script")
                self.assertEqual(r.returncode, 2, r.stdout)

if __name__ == "__main__":
    unittest.main()
