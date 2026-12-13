"""T-02: the evidence chain learns the sim suite (plan section 7; rulings R32 Q13, R33a, R33b, R33j).

- host/evidence.py: plant-trace lines belong in simd sections; the suite's test program owns the TEST lines;
  `trace-hashes` prints A2's hashes.
- host/a6_check.py: a complete, self-consistent sim run passes; each rule-8 condition (simd sections, fixture
  hashes, modes, REPLAY sources, tick sequence, SUMMARY, the A2 pairs, S5's lateness and window, S6's stall and the
  gaps after it) fails it alone; mutant runs are record-only.
- host/a6_check.py rule 9 (Codex finding B-T02-01, ruling R39): every simd section of an acceptance run is replayed
  through the run commit's core, with its recorded wall times and with a perfect clock; Codex's forged copy fails.
  Rule 10 (B-T02-04): STALL lines against the TRACE gaps, every SUMMARY field parsed, max_lateness_ns and contact
  recomputed; both of Codex's copies fail. Because rule 9 recomputes every section, a run that must PASS is built
  from a committed acceptance run (made-up traces are not what the core computes); the rule-8 tests keep their
  made-up runs, which now also fail rule 9.
- host/features_table.py refuses a sim run (it gives no row).
- Regression: the committed T-01b runs still give A6 PASS and the same 9 PASS feature rows with the new parser and
  the moved locks (plan fact F5).
"""

import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import test_a6_check as base  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
HOST = os.path.join(REPO, "host")
sys.path.insert(0, HOST)
import evidence  # noqa: E402

SRUN = "sim-20261110T030000Z"
SMRUN = "sim-m8-20261110T040000Z"
SBINS = {"prio_break": "c" * 64, "sim_client": "d" * 64, "sim_test": "e" * 64, "simd": "f" * 64}
FIXTURES = ("t-motor.scn", "s1.scn", "s1.accept", "s1.expect", "s2.scn", "s2.accept", "s3.scn", "s3.accept",
            "s3.expect", "s4.scn", "s4.accept", "s5.scn", "s6.scn")
TESTS = ["T%02d" % i for i in range(15)] + ["S%d" % i for i in range(1, 7)]
W0 = 1000000000
LIVE_EVENTS = {0: ["WRITER 0 open"], 1: ["ACCEPT 1 1 100"], 4: ["ACCEPT 4 2 200"]}
LIVE_LOG = "WRITER 0 open\nACCEPT 1 1 100\nACCEPT 4 2 200\n"


REAL = "sim-20261112T162255Z"       # the R37 acceptance run, at 7f579c5
REAL_R34 = "sim-20261112T153241Z"   # the R34 acceptance run, at 2eaa949


def real_files(name=REAL):
    """Every file of a committed acceptance run (rule 9 replays its sections through its own commit's core)."""
    d = os.path.join(REPO, "docs", "evidence", "T-02", "runs", name)
    out = {}
    for f in sorted(os.listdir(d)):
        with open(os.path.join(d, f), encoding="latin-1", newline="") as fh:
            out[f] = fh.read()
    return out


def edit_section(text, label, fn):
    """Apply fn to every line of one simd section of a CRLF serial log."""
    lines = text.split(base.EOL)
    begin = lines.index("=== CRASHLAB BEGIN simd.%s" % label)
    end = next(i for i in range(begin, len(lines)) if lines[i].startswith("=== CRASHLAB END simd.%s " % label))
    lines[begin + 1:end] = [fn(l) for l in lines[begin + 1:end]]
    return base.EOL.join(lines)


def fx(name):
    return base.sha("fixture " + name)


def simd_section(label, scen, mode, replay=None, ticks=20, walls=None, events=None, stalls=None, rc=0,
                 complete=1, x_of=lambda k: k * 100):
    walls = walls or [W0 + k * 10000000 for k in range(ticks + 1)]
    events, stalls = events or {}, stalls or {}
    lines = ["=== CRASHLAB BEGIN simd.%s" % label,
             "SCENARIO sha256=%s file=%s name=x ticks_total=%d robot_start_mm=0 mode=%s" % (fx(scen), scen, ticks,
                                                                                            mode)]
    if replay:
        lines.append("REPLAY sha256=%s file=%s entries=%d" % replay)
    for k in range(ticks + 1):
        if k in stalls:
            lines.append("STALL %d %s" % (k, stalls[k]))
        lines.append("TRACE %d %d 0 0 IDLE 10000 10000 0 0 0 0 %d" % (k, x_of(k), walls[k]))
        lines += events.get(k, [])
    acc = sum(1 for v in events.values() for l in v if l.startswith("ACCEPT"))
    wri = sum(1 for v in events.values() for l in v if l.startswith("WRITER"))
    lines.append("SUMMARY ticks=%d trace=%d accept=%d writer=%d stall=%d contact=none max_lateness_ns=0 lost=0 "
                 "complete=%d" % (ticks, ticks + 1, acc, wri, len(stalls), complete))
    lines.append("=== CRASHLAB END simd.%s rc=%d" % (label, rc))
    return lines


def stall_walls(ticks=20, at=5, gap_ms=250, after_ns=10000000):
    w, t = [], W0
    for k in range(ticks + 1):
        if k > 0:
            t += gap_ms * 1000000 if k == at else (after_ns if at < k <= at + 10 else 10000000)
        w.append(t)
    return w


def sections(**over):
    """The nine simd sections of a good acceptance run; over replaces one label's lines."""
    s = {
        "S1": simd_section("S1", "s1.scn", "replay", (fx("s1.accept"), "s1.accept", 3)),
        "S2": simd_section("S2", "s2.scn", "replay", (fx("s2.accept"), "s2.accept", 3)),
        "S3": simd_section("S3", "s3.scn", "replay", (fx("s3.accept"), "s3.accept", 3)),
        "S4-live": simd_section("S4-live", "s4.scn", "live", events=LIVE_EVENTS),
        "S4-live-replay": simd_section("S4-live-replay", "s4.scn", "replay",
                                       (base.sha(LIVE_LOG), "S4-live.accept", 3), events=LIVE_EVENTS),
        "S4-replay1": simd_section("S4-replay1", "s4.scn", "replay", (fx("s4.accept"), "s4.accept", 3)),
        "S4-replay2": simd_section("S4-replay2", "s4.scn", "replay", (fx("s4.accept"), "s4.accept", 3)),
        "S5": simd_section("S5", "s5.scn", "live"),
        "S6": simd_section("S6", "s6.scn", "live", walls=stall_walls(), stalls={5: "250.000"}),
    }
    s.update(over)
    return s


def serial_log(verdicts, secs, extra_in_sim_test=()):
    rc = 0 if all(v == "PASS" for v in verdicts) else 1
    log = ["boot", "=== CRASHLAB BEGIN env", "uname -a: QNX", "=== CRASHLAB END env rc=0"]
    log += ["dump /data/crashlab/bin/%s: 100 B, sha256 %s, matches manifest: yes" % (b, h)
            for b, h in sorted(SBINS.items())]
    log += ["=== CRASHLAB BEGIN sim_test"] + list(extra_in_sim_test)
    log += ["TEST %s %s name" % (t, v) for t, v in zip(TESTS, verdicts)]
    log += ["TESTS total=21 pass=%d fail=%d inconclusive=%d" % (verdicts.count("PASS"), verdicts.count("FAIL"),
                                                               verdicts.count("INCONCLUSIVE"))]
    log += ["=== CRASHLAB END sim_test rc=%d" % rc]
    for label in sorted(secs):
        log += secs[label]
    log += ["=== CRASHLAB DONE rc=%d" % rc]
    return base.EOL.join(log) + base.EOL


def manifest(mutant):
    lines = ["profile=sim", "mutant=%s" % mutant, "git_commit=" + "a" * 40, "git_modified_tracked_files=0",
             "git_untracked_target_files=0", "mutant_patch_blob=none",
             "src_blob %s target/sim/simd.c ok" % ("b" * 40), "src_blob_files=1", "src_blob_mismatches=0",
             "stage_blob_mismatches=0", "# sha256, paths relative to build/image/"]
    lines += ["%s  stage/bin/%s" % (h, b) for b, h in sorted(SBINS.items())]
    lines += ["%s  stage/fixtures/%s" % (fx(f), f) for f in FIXTURES]
    lines += ["%s  %s" % (h, f) for f, h in sorted(base.IMAGES.items())]
    return "\n".join(lines) + "\n"


def good_sim_files(run=SRUN, mutant="none", fails=(), secs=None, extra_in_sim_test=()):
    suite = run.rsplit("-", 1)[0]
    f = base.good_files(run=run, mutant=mutant)
    man = manifest(mutant)
    verdicts = ["FAIL" if t in fails else "PASS" for t in TESTS]
    f["deploy-manifest.txt"] = man
    f["dumps.txt"] = "raw_serial_log_sha256=%s\nmanifest_binaries=4\n%soverall=OK\n" % (
        base.RAW, "".join("dump %s: yes\n" % b for b in sorted(SBINS)))
    f["env.txt"] = f["env.txt"].replace("profile=tests", "profile=sim")
    make = "make sim" + (" MUTANT=%s" % mutant if mutant != "none" else "")
    f["commands.txt"] = ("make: %s\nqemu-run: host/qemu-run.sh --mode headless --accel tcg --runs-dir "
                         "docs/evidence/T-02/runs --suite %s --timeout 1200\n"
                         "qemu: timeout --kill-after=10 1200 qemu-system-x86_64 -smp 2 -nic none\n" % (make, suite))
    f["serial.log"] = serial_log(verdicts, sections() if secs is None else secs, extra_in_sim_test)
    return base.rehash(f)


class TestSimdMarkers(unittest.TestCase):
    def parse(self, lines, owner=evidence.SIM_TEST):
        return evidence.parse("\n".join(lines + ["=== CRASHLAB DONE rc=0"]) + "\n", test_owner=owner)

    def test_trace_lines_in_simd_sections_are_fine(self):
        log = self.parse(simd_section("S1", "s1.scn", "live", ticks=2) + simd_section("S2", "s2.scn", "live", ticks=2))
        self.assertEqual((log.problems, log.corrupt), ([], {}))

    def test_plant_line_outside_any_section_is_a_run_problem(self):
        for kind in evidence.SIMD_KINDS:
            with self.subTest(kind=kind):
                log = self.parse(["%s 1 2 3" % kind])
                self.assertTrue(any("outside a simd section" in p for p in log.problems), log.problems)

    def test_plant_line_in_another_section_corrupts_it_and_the_run(self):
        log = self.parse(["=== CRASHLAB BEGIN sim_test", "TRACE 0 0 0 0 IDLE 1 1 0 1 0 0 5",
                          "=== CRASHLAB END sim_test rc=0"])
        # R41: the problem itself, both as the run problem and as the reason the section is corrupt
        want = "line 2: plant-trace line 'TRACE' outside a simd section"
        self.assertEqual(log.problems, [want])
        self.assertEqual(log.corrupt, {"sim_test": [want]})

    def test_test_lines_belong_to_the_suites_program(self):
        lines = ["=== CRASHLAB BEGIN motor_test", "TEST T00 PASS x", "=== CRASHLAB END motor_test rc=0"]
        self.assertEqual(self.parse(lines, owner=evidence.MOTOR_TEST).corrupt, {})
        why = "line 2: result line 'TEST T00' for sim_test inside section motor_test"
        self.assertEqual(self.parse(lines, owner=evidence.SIM_TEST).corrupt, {"sim_test": [why], "motor_test": [why]})

    def test_test_line_inside_a_simd_section_corrupts_both(self):
        sec = simd_section("S1", "s1.scn", "live", ticks=1)
        log = self.parse([sec[0], "TEST S1 PASS forged"] + sec[1:])
        why = "line 2: result line 'TEST S1' for sim_test inside section simd.S1"
        self.assertEqual(log.corrupt, {"simd.S1": [why], "sim_test": [why]})

    def test_duplicate_or_nested_simd_sections_are_corrupt(self):
        a = simd_section("S1", "s1.scn", "live", ticks=1)
        n = len(a)
        self.assertEqual(self.parse(a + a).corrupt, {"simd.S1": ["line %d: a second section named simd.S1" % (n + 1)]})
        # S2 opens inside S1 (line 4), closes S1's section as its own, and S1's END then finds no section open
        nested = self.parse(a[:3] + simd_section("S2", "s2.scn", "live", ticks=1) + a[3:]).corrupt
        why = "line 4: BEGIN simd.S2 inside open section simd.S1"
        self.assertEqual(nested, {"simd.S1": [why, "line %d: END simd.S1 with no section open" % (2 * n)],
                                  "simd.S2": [why]})

    def test_section_names(self):
        for name, ok in (("simd", True), ("simd.S4-live", True), ("simd.", False), ("simd.a.b", False),
                         ("simd." + "x" * 25, False), ("simdx", False), ("sim_test", False)):
            self.assertEqual(evidence.is_simd_section(name), ok, name)


class SimCase(base.Case):
    def __init__(self, runs):
        super().__init__(runs)


with open(os.path.join(REPO, "locks", "host-tools.lock"), encoding="utf-8") as _f:
    _REAL_QEMU = [l for l in _f.read().splitlines() if l.startswith("qemu-system-x86_64 ")][0]
REAL_QEMU_SHA, REAL_QEMU_VER = _REAL_QEMU.split(" sha256=", 1)[1].split(" version=", 1)


class RealCase(base.Case):
    """A runs folder with the repository's own locks: a committed run carries the real QEMU identity."""

    def __init__(self, runs):
        super().__init__(runs)
        for name in ("accel", "host-tools.lock"):
            shutil.copy(os.path.join(REPO, "locks", name), os.path.join(self.card, name))


def with_real_qemu(files):
    """A made-up run that names the real QEMU identity, so it can sit next to a committed run (one lock)."""
    files["env.txt"] = files["env.txt"].replace(base.QEMU_SHA, REAL_QEMU_SHA).replace(base.QEMU_VER, REAL_QEMU_VER)
    return files


class TestA6Sim(unittest.TestCase):
    def run_a6(self, runs):
        return SimCase(runs).run()

    def assert_fails(self, files, needle, run=SRUN):
        rc, out = self.run_a6({run: files})
        self.assertEqual(rc, 1, out)
        self.assertIn(needle, out)

    # These two expected PASS on made-up runs before rule 9; rule 9 recomputes every section, so the acceptance run is
    # now a committed one (R39, B-T02-01). The made-up runs still check every rule-8 condition below.
    def test_complete_sim_run_passes(self):
        rc, out = RealCase({REAL: real_files()}).run()
        self.assertEqual(rc, 0, out)
        self.assertIn("A6 PASS run=%s (acceptance)" % REAL, out)

    def test_mutant_run_is_record_only(self):
        files = with_real_qemu(good_sim_files(run=SMRUN, mutant="m8", fails=("S2",), secs={}))
        rc, out = RealCase({REAL: real_files(), SMRUN: files}).run()
        self.assertEqual(rc, 0, out)
        self.assertIn("A6 PASS run=%s (mutant m8, record only)" % SMRUN, out)

    def test_acceptance_needs_21_of_21(self):
        self.assert_fails(good_sim_files(fails=("S5",)), "acceptance run needs TESTS total=21 pass=21")

    def test_missing_and_unexpected_sections(self):
        s = sections()
        del s["S6"]
        self.assert_fails(good_sim_files(secs=s), "missing simd section simd.S6")
        self.assert_fails(good_sim_files(secs=sections(S7=simd_section("S7", "s1.scn", "live"))),
                          "unexpected simd section simd.S7")

    def test_fixture_hashes_and_names(self):
        bad = [l.replace(fx("s1.scn"), "0" * 64) for l in sections()["S1"]]
        self.assert_fails(good_sim_files(secs=sections(S1=bad)), "simd.S1: SCENARIO file=s1.scn sha256=000")
        bad = [l.replace("file=s2.scn", "file=s1.scn").replace(fx("s2.scn"), fx("s1.scn")) for l in sections()["S2"]]
        self.assert_fails(good_sim_files(secs=sections(S2=bad)), "expected s2.scn")
        bad = [l.replace(fx("s3.accept"), "1" * 64) for l in sections()["S3"]]
        self.assert_fails(good_sim_files(secs=sections(S3=bad)), "simd.S3: REPLAY file=s3.accept")
        files = good_sim_files()
        files["deploy-manifest.txt"] = files["deploy-manifest.txt"].replace("  stage/fixtures/s5.scn\n", "  x\n")
        self.assert_fails(base.rehash(files), "manifest has no sha256 for fixture s5.scn")

    def test_modes_and_replay_lines(self):
        bad = [l.replace("mode=live", "mode=replay") for l in sections()["S5"]]
        self.assert_fails(good_sim_files(secs=sections(S5=bad)), "simd.S5: SCENARIO mode=replay, expected live")
        bad = sections()["S5"][:2] + ["REPLAY sha256=%s file=x entries=0" % ("2" * 64)] + sections()["S5"][2:]
        self.assert_fails(good_sim_files(secs=sections(S5=bad)), "simd.S5: a live run with a REPLAY line")
        bad = [l for l in sections()["S1"] if not l.startswith("REPLAY ")]
        self.assert_fails(good_sim_files(secs=sections(S1=bad)), "simd.S1: needs exactly one REPLAY line")

    def test_live_replay_must_come_from_the_live_accept_log(self):
        bad = [l.replace(base.sha(LIVE_LOG), "3" * 64) for l in sections()["S4-live-replay"]]
        self.assert_fails(good_sim_files(secs=sections(**{"S4-live-replay": bad})), "the live run's accept log")

    def test_a2_pairs(self):
        bad = simd_section("S4-replay2", "s4.scn", "replay", (fx("s4.accept"), "s4.accept", 3),
                           x_of=lambda k: k * 100 + (1 if k == 7 else 0))
        self.assert_fails(good_sim_files(secs=sections(**{"S4-replay2": bad})), "A2: S4-replay1 and S4-replay2 differ")
        bad = simd_section("S4-live-replay", "s4.scn", "replay", (base.sha(LIVE_LOG), "S4-live.accept", 3),
                           events=LIVE_EVENTS, x_of=lambda k: 0)
        self.assert_fails(good_sim_files(secs=sections(**{"S4-live-replay": bad})), "A2: S4-live and S4-live-replay")

    def test_wall_time_alone_may_differ(self):
        # every wall time of S4-replay2 5 ns later: the gaps, STALL lines and lateness stay as they were (R39: the
        # section must still be what the core computes from those wall times)
        def later(l):
            if not l.startswith("TRACE "):
                return l
            f = l.split(" ")
            return " ".join(f[:-1] + [str(int(f[-1]) + 5)])
        files = real_files()
        files["serial.log"] = edit_section(files["serial.log"], "S4-replay2", later)
        rc, out = RealCase({REAL: files}).run()
        self.assertEqual(rc, 0, out)

    def test_tick_sequence_summary_and_rc(self):
        bad = [l for l in sections()["S1"] if not l.startswith("TRACE 7 ")]
        self.assert_fails(good_sim_files(secs=sections(S1=bad)), "simd.S1: TRACE lines are not ticks")
        self.assert_fails(good_sim_files(secs=sections(S1=simd_section("S1", "s1.scn", "replay",
                                                                       (fx("s1.accept"), "s1.accept", 3),
                                                                       complete=0))),
                          "simd.S1: SUMMARY disagrees")
        self.assert_fails(good_sim_files(secs=sections(S1=simd_section("S1", "s1.scn", "replay",
                                                                       (fx("s1.accept"), "s1.accept", 3), rc=3))),
                          "simd.S1: not ended with rc=0")
        bad = sections()["S1"][:3] + ["NOTE something"] + sections()["S1"][3:]
        self.assert_fails(good_sim_files(secs=sections(S1=bad)), "not plant-trace lines")

    def test_forged_trace_line_in_sim_test_section(self):
        self.assert_fails(good_sim_files(extra_in_sim_test=["TRACE 0 0 0 0 OK 1 1 0 1 0 0 1"]),
                          "plant-trace line 'TRACE' outside a simd section")

    def test_s5_lateness_and_window(self):
        w = [W0 + k * 10000000 for k in range(21)]
        w = w[:8] + [t + 6000000 for t in w[8:]]          # tick 8 is 6 ms late
        self.assert_fails(good_sim_files(secs=sections(S5=simd_section("S5", "s5.scn", "live", walls=w))),
                          "S5: a tick later than 5 ms")
        w = [W0 + k * 10600000 for k in range(21)]          # every tick 0.6 ms late: windows of 106 ms
        self.assert_fails(good_sim_files(secs=sections(S5=simd_section("S5", "s5.scn", "live", walls=w))),
                          "S5: a 10-tick window over 105 ms")
        self.assert_fails(good_sim_files(secs=sections(S5=simd_section("S5", "s5.scn", "live",
                                                                       stalls={3: "31.000"}))), "S5: a STALL line")

    def test_s6_stall_and_no_burst(self):
        self.assert_fails(good_sim_files(secs=sections(S6=simd_section("S6", "s6.scn", "live"))),
                          "S6: no STALL line")
        w = stall_walls(after_ns=1000000)                    # ticks 1 ms apart after the stall: a burst
        self.assert_fails(good_sim_files(secs=sections(S6=simd_section("S6", "s6.scn", "live", walls=w,
                                                                       stalls={5: "250.000"}))),
                          "S6: the 10 tick gaps after the STALL at tick 5")

    def test_unknown_test_id(self):
        files = good_sim_files()
        files["serial.log"] = files["serial.log"].replace("TEST S6 PASS name", "TEST S6 PASS name\r\nTEST S7 PASS x")
        self.assert_fails(files, "TEST line for unknown test S7")

    def test_relabelled_mutant_run_fails(self):
        files = good_sim_files(run=SMRUN, mutant="m8")
        self.assert_fails(files, "env.txt mutant=m8, folder %s says none" % SRUN, run=SRUN)


class TestRule9Replay(unittest.TestCase):
    """B-T02-01 (Codex round, R39, R40): rule 9 replays every section of an acceptance run through its commit's core."""

    def run_a6(self, name, files):
        return RealCase({name: files}).run()

    def test_the_committed_acceptance_runs_pass_and_name_the_driver(self):
        blob = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD:tests/host/sim_replay.c"], check=True,
                              capture_output=True, text=True).stdout.strip()
        for name, commit in ((REAL, "7f579c5"), (REAL_R34, "2eaa949")):
            with self.subTest(run=name):
                rc, out = self.run_a6(name, real_files(name))
                self.assertEqual(rc, 0, out)
                self.assertIn("rule 9: replay driver tests/host/sim_replay.c at HEAD, blob %s; core %s:target/include"
                              % (blob[:12], commit), out)

    def test_codex_forged_copy_fails(self):
        files = real_files()
        for label in ("S4-replay1", "S4-replay2"):
            files["serial.log"] = edit_section(files["serial.log"], label,
                                               lambda l: l.replace("TRACE 100 484000 ", "TRACE 100 123456789 "))
        self.assertEqual(files["serial.log"].count("TRACE 100 123456789 "), 2)
        rc, out = self.run_a6(REAL, files)
        self.assertEqual(rc, 1, out)
        for label in ("S4-replay1", "S4-replay2"):   # both replays: with the recorded walls and a perfect clock
            self.assertIn("rule 9: simd.%s is not what the core computes from its scenario, its accept log and its "
                          "recorded wall times" % label, out)
            # the run gate of T-12b's swap (host/a6_check.py, merged): the perfect-clock replay compares the
            # determinism claim's lines (TRACE without wall_ns, CONTACT, FAULT, WRITER, ACCEPT, LOG), which hold the
            # plant fields checker-v7's gate compared there, and its line is worded for the claim (R400 item 1;
            # docs/checker-rules.md, "The run gate on the v5 forms"; docs/evidence/T-12b/step10b.md section 1)
            self.assertIn("rule 9: simd.%s's determinism-claim lines are not what the core computes with a perfect 10 "
                          "ms clock" % label, out)
        self.assertNotIn("plant fields are not what the core computes", out)   # no line of the older wording beside it
        self.assertIn("TRACE 100 123456789", out)

    def test_a_replay_must_print_its_source_schedule(self):
        files = real_files()
        files["serial.log"] = edit_section(files["serial.log"], "S3",
                                           lambda l: l.replace("ACCEPT 5 2 ", "ACCEPT 5 3 ") if l.startswith(
                                               "ACCEPT 5 ") else l)
        rc, out = self.run_a6(REAL, files)
        self.assertEqual(rc, 1, out)
        # T-03a: the accept log also holds LOG and FAULT F2/F3 lines, so the message says accept-log lines
        self.assertIn("rule 9: simd.S3's accept-log lines are not its replay source s3.accept", out)


class TestRule8And10Messages(unittest.TestCase):
    """R41: each rule-8 and rule-10 check of a sim acceptance run, asserted with its own message on an edited copy of
    a committed run (each was untested before: a6_drop_sweep.py)."""

    def assert_fails_with(self, label, fn, needle):
        files = real_files()
        files["serial.log"] = edit_section(files["serial.log"], label, fn)
        rc, out = RealCase({REAL: files}).run()
        self.assertEqual(rc, 1, out)
        self.assertIn("  - " + needle, out)

    def test_rule_8(self):
        self.assert_fails_with("S1", lambda l: "" if l.startswith("SCENARIO ") else l,
                               "simd.S1: the first line is not SCENARIO")
        self.assert_fails_with("S1", lambda l: "" if l.startswith("SUMMARY ") else l,
                               "simd.S1: needs exactly one SUMMARY line, last")

    def test_rule_8_names_a_corrupt_sections_reason(self):
        # a result line of sim_test inside simd.S1 marks both; the simd section's own reason (not evidence.py's
        # "serial.log: ..." copy for sim_test) is rule 8's
        files = real_files()
        def after_scenario(l):
            return l + base.EOL + "TEST T99 PASS x" if l.startswith("SCENARIO ") else l
        files["serial.log"] = edit_section(files["serial.log"], "S1", after_scenario)
        n = files["serial.log"].split(base.EOL).index("TEST T99 PASS x") + 1
        rc, out = RealCase({REAL: files}).run()
        self.assertEqual(rc, 1, out)
        self.assertIn("  - simd.S1: line %d: result line 'TEST T99' for sim_test inside section simd.S1" % n, out)

    def test_rule_10_a_trace_tick_that_is_not_a_number(self):
        self.assert_fails_with("S1", lambda l: l.replace("TRACE 5 ", "TRACE x ", 1) if l.startswith("TRACE 5 ") else l,
                               "simd.S1: a TRACE line without a numeric tick and wall_ns")

    def test_rule_10_summary_fields_in_order(self):
        def swap(l):
            return l.replace("SUMMARY ticks=500 trace=501 ", "SUMMARY trace=501 ticks=500 ") if l.startswith(
                "SUMMARY ") else l
        self.assert_fails_with("S1", swap, "simd.S1: SUMMARY does not have exactly the fields ticks trace accept "
                                           "writer stall contact max_lateness_ns lost complete in order")

    def test_rule_10_stall_lines(self):
        stall = "STALL 64 252.731"
        def after_its_trace(l):
            return "" if l == stall else (l + base.EOL + stall if l.startswith("TRACE 64 ") else l)
        def twice(l):
            return l + base.EOL + stall if l == stall else l
        def at_tick_0(l):
            return "STALL 0 1.000" + base.EOL + l if l.startswith("TRACE 0 ") else l
        self.assert_fails_with("S6", after_its_trace, "simd.S6: STALL 64 is not right before TRACE 64")
        self.assert_fails_with("S6", twice, "simd.S6: a second STALL line for tick 64")
        self.assert_fails_with("S6", at_tick_0, "simd.S6: STALL 0 1.000 names no TRACE gap")

    def test_rule_10_contact(self):
        self.assert_fails_with("S3",
                               lambda l: l.replace("contact=200", "contact=201") if l.startswith("SUMMARY ") else l,
                               "simd.S3: SUMMARY contact=201, the first TRACE tick with contact=1 is 200")
        self.assert_fails_with("S3", lambda l: "" if l.startswith("CONTACT ") else l,
                               "simd.S3: CONTACT lines [], expected one at tick 200")


class TestRule9FixtureChecks(unittest.TestCase):
    """R41: rule 9's own fixture checks, called directly (rule 8 refuses these sections before rule 9 would see them
    through the CLI). Called as its callers call it since R43: with every GIT_* variable removed."""

    def setUp(self):
        p = base.without_git_env()
        p.start()
        self.addCleanup(p.stop)

    def sections_and_manifest(self):
        sys.path.insert(0, HOST)
        import a6_check
        files = real_files()
        log = evidence.parse(files["serial.log"], test_owner=evidence.SIM_TEST)
        return a6_check, {n: s for n, s in log.sections.items() if n == "simd.S1"}, files["deploy-manifest.txt"]

    def test_a_scenario_file_missing_at_the_run_commit(self):
        a6_check, secs, man = self.sections_and_manifest()
        secs["simd.S1"]["lines"][0] = secs["simd.S1"]["lines"][0].replace("file=s1.scn", "file=nofile.scn")
        self.assertIn("rule 9: simd.S1: no fixture nofile.scn at 7f579c5", a6_check.replay_problems(REAL, secs, man))

    def test_a_scenario_hash_that_is_not_the_fixtures(self):
        a6_check, secs, man = self.sections_and_manifest()
        line = secs["simd.S1"]["lines"][0]
        sha = line.split("sha256=", 1)[1].split()[0]
        secs["simd.S1"]["lines"][0] = line.replace(sha, "0" * 64)
        self.assertIn("rule 9: simd.S1: SCENARIO sha256=%s is not s1.scn's at 7f579c5" % ("0" * 64),
                      a6_check.replay_problems(REAL, secs, man))

    # R41: rule 9's refusals, each with its own message (untested before: a6_drop_sweep.py, its second kind)
    def test_refused_when_the_git_environment_is_redirected(self):
        # R43: any GIT_* variable, not only a redirect
        # (before R43 the message was "the git environment is redirected (GIT_DIR is set)")
        a6_check, secs, man = self.sections_and_manifest()
        for env, names in (({"GIT_DIR": os.path.join(REPO, ".git")}, "GIT_DIR"),
                           ({"GIT_ASKPASS": "x", "GIT_CONFIG_COUNT": "0"}, "GIT_ASKPASS GIT_CONFIG_COUNT")):
            with self.subTest(names=names), mock.patch.dict(os.environ, env):
                got = a6_check.replay_problems(REAL, secs, man)
                self.assertEqual(got, ["rule 9: refused, GIT_* variables are set (%s); run it with them removed (R43)"
                                       % names])
                self.assertTrue(a6_check.has_s2_early(man), "any GIT_* variable asks for the stricter section set")

    def test_a_manifest_without_git_commit(self):
        a6_check, secs, man = self.sections_and_manifest()
        man = re.sub(r"(?m)^git_commit=.*\n", "", man)
        self.assertEqual(a6_check.replay_problems(REAL, secs, man), ["rule 9: the manifest has no git_commit"])

    def test_a_commit_the_repository_does_not_have(self):
        a6_check, secs, man = self.sections_and_manifest()
        missing = "0" * 40
        man = re.sub(r"(?m)^git_commit=.*$", "git_commit=" + missing, man)
        got = a6_check.replay_problems(REAL, secs, man)
        self.assertEqual(len(got), 1, got)
        self.assertTrue(got[0].startswith("rule 9: git ls-tree --name-only %s target/include/: " % missing), got)


class TestRule9ReplaceRefs(unittest.TestCase):
    """Codex round 2, R2-02 (R42/R43): a replace ref in the repository's own .git (run commit 41c8e3d -> 2eaa949)
    changes neither the core rule 9 compiles nor rule 8's S2-early lookup (git --no-replace-objects)."""
    PROBE = ("import os, subprocess, sys; sys.path.insert(0, 'host'); import a6_check; c = sys.argv[1]; "
             "exe, _ = a6_check.replay_driver(c); "
             "got = open(os.path.join(os.path.dirname(exe), 'include', 'sim_core.h'), 'rb').read(); "
             "real = subprocess.run(['git', '--no-replace-objects', 'cat-file', 'blob', "
             "c + ':target/include/sim_core.h'], capture_output=True, check=True).stdout; "
             "print('the run commit core' if got == real else 'another commit core')")

    def test_a_replace_ref_changes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            clone = os.path.join(d, "repo")
            subprocess.run(["git", "clone", "-q", REPO, clone], check=True, capture_output=True, timeout=120)
            for name in os.listdir(HOST):   # this checkout's a6 and the modules it imports
                if name.endswith(".py"):
                    shutil.copy(os.path.join(HOST, name), os.path.join(clone, "host", name))

            def full(c):
                return subprocess.run(["git", "-C", clone, "rev-parse", c + "^{commit}"], check=True,
                                      capture_output=True, text=True).stdout.strip()
            new, old = full("41c8e3d"), full("2eaa949")
            subprocess.run(["git", "-C", clone, "replace", new, old], check=True, capture_output=True)
            env = base.no_git_env()
            p = subprocess.run([sys.executable, "-I", "-c", self.PROBE, new], cwd=clone, env=env, capture_output=True,
                               text=True, timeout=300)
            self.assertEqual((p.returncode, p.stdout), (0, "the run commit core\n"), p.stderr)
            p = subprocess.run([sys.executable, "-I", os.path.join(clone, "host", "a6_check.py"),
                                os.path.join(clone, "docs", "evidence", "T-02", "runs"),
                                "--only", "sim-20261112T184819Z"],
                               cwd=clone, env=env, capture_output=True, text=True, timeout=600)
            self.assertEqual(p.returncode, 0, p.stdout)
            self.assertIn("A6 PASS run=sim-20261112T184819Z (acceptance)", p.stdout)


class TestS2EarlySection(unittest.TestCase):
    """B-T02-06 (R39): S2-early is required exactly for runs whose commit has target/tests/fixtures/s2-early.scn."""

    def setUp(self):
        p = base.without_git_env()   # R43: as a6's callers run it
        p.start()
        self.addCleanup(p.stop)

    def test_the_section_set_follows_the_run_commit(self):
        sys.path.insert(0, HOST)
        import a6_check
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                return subprocess.run(["git", "-C", d] + list(a), check=True, capture_output=True,
                                      text=True).stdout.strip()
            git("init", "-q")
            git("config", "user.email", "t@example.invalid")
            git("config", "user.name", "t")
            os.makedirs(os.path.join(d, "target", "tests", "fixtures"))
            with open(os.path.join(d, "target", "tests", "fixtures", "s1.scn"), "w") as f:
                f.write("x\n")
            git("add", "-A")
            git("commit", "-q", "-m", "without")
            without = git("rev-parse", "HEAD")
            with open(os.path.join(d, a6_check.EARLY_FIXTURE), "w") as f:
                f.write("x\n")
            git("add", "-A")
            git("commit", "-q", "-m", "with")
            with_ = git("rev-parse", "HEAD")
            saved = a6_check.REPO
            a6_check.REPO = d
            try:
                self.assertFalse(a6_check.has_s2_early("git_commit=%s\n" % without))
                self.assertTrue(a6_check.has_s2_early("git_commit=%s\n" % with_))
                self.assertFalse(a6_check.has_s2_early("no commit\n"))
            finally:
                a6_check.REPO = saved
        self.assertFalse(a6_check.has_s2_early("git_commit=%s\n" % git_commit_of(REAL)))   # 7f579c5: nine sections


def git_commit_of(run):
    with open(os.path.join(REPO, "docs", "evidence", "T-02", "runs", run, "deploy-manifest.txt")) as f:
        return re.search(r"(?m)^git_commit=(\w+)$", f.read()).group(1)


class TestRule10StallSummary(unittest.TestCase):
    """B-T02-04 (Codex round, R39, R40): STALL lines against the TRACE gaps; every SUMMARY field parsed; lateness and
    contact recomputed. Semantic checks on acceptance runs, format checks on every sim run."""

    def run_a6(self, runs):
        return RealCase(runs).run()

    def test_codex_copy_1_shifted_walls_keep_a_stale_stall(self):
        def shift(l):
            if not l.startswith("TRACE "):
                return l
            f = l.split(" ")
            return " ".join(f[:-1] + [str(int(f[-1]) - 242731496)]) if int(f[1]) >= 64 else l
        files = real_files()
        self.assertIn("STALL 64 252.731", files["serial.log"])
        files["serial.log"] = edit_section(files["serial.log"], "S6", shift)
        rc, out = self.run_a6({REAL: files})
        self.assertEqual(rc, 1, out)
        self.assertIn("simd.S6: STALL 64 252.731, but the TRACE gap at tick 64 is 10.000 ms", out)
        self.assertIn("simd.S6: SUMMARY max_lateness_ns=242731496, recomputed from the TRACE wall times", out)

    def test_codex_copy_2_malformed_fields(self):
        def bad(l):
            l = l.replace("STALL 64 252.731", "STALL 64 nan")
            return l.replace("contact=none", "contact=abc").replace("max_lateness_ns=242731496", "max_lateness_ns=xyz")
        files = real_files()
        files["serial.log"] = edit_section(files["serial.log"], "S6", bad)
        rc, out = self.run_a6({REAL: files})
        self.assertEqual(rc, 1, out)
        self.assertIn("simd.S6: malformed STALL line 'STALL 64 nan'", out)
        self.assertIn("simd.S6: SUMMARY contact='abc' is malformed", out)
        self.assertIn("simd.S6: SUMMARY max_lateness_ns='xyz' is malformed", out)

    def test_a_gap_over_30_ms_needs_its_stall_line(self):
        files = real_files()
        files["serial.log"] = edit_section(files["serial.log"], "S6",
                                           lambda l: "" if l == "STALL 64 252.731" else l).replace(
            base.EOL + base.EOL, base.EOL)
        rc, out = self.run_a6({REAL: files})
        self.assertEqual(rc, 1, out)
        self.assertIn("simd.S6: the TRACE gap at tick 64 is 252.731 ms (> 30 ms), but there is no STALL line for it",
                      out)

    def test_format_checks_apply_to_mutant_runs(self):
        s = sections()
        s["S1"] = [l.replace("max_lateness_ns=0", "max_lateness_ns=1.5") for l in s["S1"]]
        files = with_real_qemu(good_sim_files(run=SMRUN, mutant="m8", fails=("S2",), secs=s))
        rc, out = self.run_a6({REAL: real_files(), SMRUN: files})
        self.assertEqual(rc, 1, out)
        self.assertIn("A6 FAIL run=%s (mutant m8, record only)" % SMRUN, out)
        self.assertIn("simd.S1: SUMMARY max_lateness_ns='1.5' is malformed", out)


class TestTraceHashesCli(unittest.TestCase):
    def test_hashes_of_a_good_run(self):
        with tempfile.TemporaryDirectory() as d:
            run = os.path.join(d, SRUN)
            os.makedirs(run)
            with open(os.path.join(run, "serial.log"), "w", newline="") as f:
                f.write(good_sim_files()["serial.log"])
            p = subprocess.run([sys.executable, "-I", os.path.join(HOST, "evidence.py"), "trace-hashes", run],
                               capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stdout)
        rows = {l.split()[0]: dict(t.split("=", 1) for t in l.split()[1:]) for l in p.stdout.splitlines()
                if l.startswith("simd.")}
        self.assertEqual(len(rows), 9)
        self.assertEqual(rows["simd.S4-replay1"]["plant_sha256"], rows["simd.S4-replay2"]["plant_sha256"])
        self.assertEqual(rows["simd.S4-live"]["accept_log_sha256"], base.sha(LIVE_LOG))
        self.assertEqual(rows["simd.S1"]["trace_lines"], "21")
        self.assertIn("trace-hashes: 9 simd section(s), markers clean", p.stdout)   # B-T02-08 wording (R39)


class TestFeaturesTableRefusesSim(unittest.TestCase):
    def test_sim_run_is_refused(self):
        import test_features_table as tf
        r = tf.Runs()
        try:
            d = r.add(tf.all_pass_log(), profile="sim")
            p = subprocess.run([sys.executable, "-I", os.path.join(HOST, "features_table.py"), d, "--locks",
                                os.path.join(REPO, "locks")], capture_output=True, text=True, timeout=30)
        finally:
            r.close()
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("profile sim gives no feature row", p.stderr)


class TestT01bRunsStillCheck(unittest.TestCase):
    """Regression (plan fact F5): the new parser, the sim rules and the moved locks don't change T-01b's verdicts."""

    RUNS = os.path.join(REPO, "docs", "evidence", "T-01b", "runs")

    def test_a6_still_passes_on_t01b_runs(self):
        p = subprocess.run([sys.executable, "-I", os.path.join(HOST, "a6_check.py"), self.RUNS],
                           capture_output=True, text=True, timeout=120, env=base.no_git_env())
        self.assertEqual(p.returncode, 0, p.stdout)
        self.assertRegex(p.stdout, r"A6 PASS \(\d+ run\(s\) checked, 0 failed\)")

    def test_features_table_still_gives_9_pass_rows(self):
        dirs = [sorted(glob.glob(os.path.join(self.RUNS, "%s-*" % s)))[-1] for s in ("features", "secpol", "trace")]
        p = subprocess.run([sys.executable, "-I", os.path.join(HOST, "features_table.py")] + dirs,
                           capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(sum(1 for l in p.stdout.splitlines() if l.startswith("| ") and "| PASS |" in l), 9)


if __name__ == "__main__":
    unittest.main()
