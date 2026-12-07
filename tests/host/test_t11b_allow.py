"""T-11b A4 (R373 item 3, R374 items 8, 11 and 12; docs/evidence/T-11b/plan.md section 6, "A4"): allowance runs, simd's
core against tests/host/sim_model.py, which is written from the documents apart from the C (docs/device-contract.md,
"Allowances"; docs/scenario-format.md, "Allowance keys"; docs/trace-format.md, "REJECT and the allowance records").

A4-runs: 1000 seeded allowance files (T-17's case maker, tests/host/t17_cases.py, made allowance files by the model's
random_allow: 600 2D and 400 1D; bounds, overrides, seeds, F6 sometimes), each with the entries the model takes and a
random log valid under its delays (random_allow_log_writes), mixed within a tick. tests/host/sim_replay2d.c (the 2D
replay driver, unchanged; the full scan in a 2D run) replays it, and its section must equal the one the model gives,
line for line, but the wall-side fields (TRACE's wall_ns, CYCLE's three times, SUMMARY's max_lateness_ns): the
SCENARIO line's allowance form, every TRACE field, every LOG and FAULT line (F5's allowance form), SUMMARY. A replay
refuses a LOG line its rule does not reproduce (rc 4), so every write's d_n is checked twice. A4-sched: every drawn
value through tests/host/t11b_host.c (each d_n of the run's writes and two past them; the delay of the write after an
EAGAIN, which takes no n; each L_k of the run; the version-3 status's age_max_ticks). A4-records: TRACE k outside F6
shows L_k as docs/trace-format.md says (rep_valid 1: tick - rep_tick = L_k; rep_valid 0: k < L_k). A4-kinds: each
kind of case at least 10 times.

Named cases: A4-d0 (a delay of 0, replied in its own tick), A4-d100 (a delay of 100, replied or still waiting at the
end), A4-cut (the document's example: the override 50 at tick 10 applied as 6), A4-drop (an age that drops 30 ticks at
once; L_0 its own raw age), A4-f6 (F6's reading wins over the age; the ages go on under F6), A4-status (age_max_ticks
with and without an override above the bound), A4-beyond (overrides beyond the bounds), A4-unused (an override of a
write the run never makes changes no record), A4-f5 (F5's allowance form, declared from overrides alone, not declared
at 0), A4-lostrec (writes past the record buffer still count n), A4-long (the longest SCENARIO line, whole). Each
failure message starts with its tag."""

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import sim_model as M  # noqa: E402
import t17_cases as C  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HOST = os.path.join(REPO, "tests", "host")
SEEDS_2D = range(600)
SEEDS_1D = range(100000, 100400)
LABEL = "a4"
TMP = None
EXE = {}

# a 1D allowance base for the named cases (the model's dict form): 1D, contract 5, no client
BASE = {"name": "a4-named", "ticks_total": 200, "robot_start_mm": 0, "person_x_mm": 5000,
        "person_appear_tick": None, "accel_mm_s2": 1000, "brake_mm_s2": 2000, "contract_version": 5}
EXAMPLE = dict(BASE, name="allow-example", ticks_total=600, seed=42, log_delay_min=0, log_delay_max=20,
               log_delay=[(3, 100)], lidar_age_min=1, lidar_age_max=8, lidar_age=[(10, 50)])


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name in ("sim_replay2d", "t11b_host"):
        EXE[name] = build(name, os.path.join(HOST, name + ".c"))


def build(name, src):
    """The driver's path, or "BUILD FAILED: <name>: <its first error line>"."""
    out = os.path.join(TMP.name, name)
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", out, src],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
        return "BUILD FAILED: %s: %s" % (name, errs[0].replace(REPO + os.sep, ""))
    return out


def tearDownModule():
    TMP.cleanup()


def write(name, text):
    path = os.path.join(TMP.name, name)
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return path


def run(args):
    if args[0].startswith("BUILD FAILED"):
        raise AssertionError("A4-build: " + args[0])
    p = subprocess.run(args, capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout.split("\n")[:-1], p.stderr


def make_case(seed, two):
    """An allowance case: (sc, the motor's and the faults' entries, the log writes, the rng that made them)."""
    sc, ents = C.case(seed, two)
    rng = M.rng_for(120000 + seed)
    sc = M.random_allow(rng, sc)
    sc["name"] = "a4-%d" % seed
    return sc, ents, M.random_allow_log_writes(rng, sc), rng


def replay_log(sc, ents, writes, rng):
    """The replay log as lines per tick and the model's run of it: each entry the model takes (a refused open, close
    or accept leaves no line; an armed fault always its FAULT line), each log write, mixed within a tick in a random
    order that keeps each kind's own order (LOG lines stay in write order: they are writes 1, 2, ...)."""
    two, r = M.is_2d(sc), M.Run(sc)
    own, i = {}, 0
    while True:
        while i < len(ents) and ents[i][0] == r.tick:
            e, i = ents[i], i + 1
            if e[1] == "fault":
                own.setdefault(r.tick, []).append(M.fault_line(r.tick, e[2], e[3], e[4]))
            elif r.apply(e[1:]):
                if e[1] == "accept":
                    line = "ACCEPT %d %d %d" % (r.tick, e[2], e[3]) + (" %d" % e[4] if two else "")
                else:
                    line = "WRITER %d %s" % (r.tick, e[1])
                own.setdefault(r.tick, []).append(line)
        if r.tick == sc["ticks_total"]:
            break
        r.step()
    assert i == len(ents), "entries after the last tick"
    logs = {}
    for w in writes:
        logs.setdefault(w[0], []).append(M.log_write_line(w))
    per_tick = {}
    for k in sorted(set(own) | set(logs)):
        a, b, merged = list(own.get(k, [])), list(logs.get(k, [])), []
        while a or b:
            merged.append((a if a and (not b or rng.random() < 0.5) else b).pop(0))
        per_tick[k] = merged
    return per_tick, r


def expected(sc, per_tick, r, sha, name, rsha, rname, n_entries):
    """The replay's section as the documents give it, the wall-side fields MASK."""
    two, sec = M.is_2d(sc), "simd." + LABEL
    lines = ["=== CRASHLAB BEGIN " + sec,
             "SCENARIO sha256=%s file=%s %s mode=replay" % (sha, name, M.allow_keys_text(sc)),
             "REPLAY sha256=%s file=%s entries=%d" % (rsha, rname, n_entries),
             "LAUNCH prefix=%s contract=5 plant=%s" % (M.DEV_PREFIX, "2d" if two else "1d")]
    faults = {}
    for t, l in M.allow_faults(sc):
        faults.setdefault(t, []).append(l)
    count = {"ACCEPT": 0, "WRITER": 0, "FAULT": 0, "LOG": 0}
    for k in range(sc["ticks_total"] + 1):
        row = r.rows[k]
        trace = "TRACE %d %d %d %d %s %d %d %d %d %d %d" % row
        if two:
            y, theta, w, cmd_w, goal, beams = r.rows2d[k]
            trace += " %d %d %d %d %d %s" % (y, theta, w, cmd_w, goal, " ".join("%d" % b for b in beams))
        lines.append(trace + " " + M.MASK)
        lines.append("CYCLE %d deadline_ns=%s wall_ns=%s done_ns=%s msgs=0" % (k, M.MASK, M.MASK, M.MASK))
        if two:
            lines.extend("CONTACT %d with=%s x_um=%d y_um=%d heading=%d" % (k, o, row[1], r.rows2d[k][0],
                                                                          r.rows2d[k][1])
                         for t, o in r.contacts if t == k)
        elif r.contact == k:
            lines.append("CONTACT %d %d %d" % (k, row[1], r.p))
        for l in faults.get(k, []) + per_tick.get(k, []):
            lines.append(l)
            count[l.split(" ", 1)[0]] += 1
    lines.append("SUMMARY ticks=%d trace=%d accept=%d writer=%d stall=0 log=%d fault=%d contact=%s max_lateness_ns=%s "
                 "reject_total=0 lost=0 complete=1" % (sc["ticks_total"], sc["ticks_total"] + 1, count["ACCEPT"],
                                                       count["WRITER"], count["LOG"], count["FAULT"],
                                                       "none" if r.contact is None else r.contact, M.MASK))
    lines.append("=== CRASHLAB END %s rc=0" % sec)
    return lines


def replay(tag, sc, per_tick):
    """C's replay of (sc, the log): (rc, masked lines, stderr, scenario sha256, log sha256, entries)."""
    scn = write(tag + ".scn", M.allow_text(sc))
    body = "".join(l + "\n" for k in sorted(per_tick) for l in per_tick[k])
    log = write(tag + ".log", body)
    rc, lines, err = run([EXE["sim_replay2d"], scn, log, "-", LABEL])
    with open(scn, "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return (rc, [M.mask_line(l) for l in lines], err, sha, hashlib.sha256(body.encode()).hexdigest(),
            sum(len(v) for v in per_tick.values()))


def first_difference(got, want):
    for i in range(max(len(got), len(want))):
        a = got[i] if i < len(got) else None
        b = want[i] if i < len(want) else None
        if a != b:
            return "line %d: C %r, model %r" % (i + 1, (a or "")[:300], (b or "")[:300])
    return None


def section_difference(tag, sc, per_tick, r):
    """None when C's replay of the case equals the model's section, else the reason."""
    rc, got, err, sha, rsha, n = replay(tag, sc, per_tick)
    want = expected(sc, per_tick, r, sha, tag + ".scn", rsha, tag + ".log", n)
    d = first_difference(got, want)
    if rc != 0 or d is not None:
        return "rc %d, %d lines (model %d); first difference at %s (%s)" % (rc, len(got), len(want), d,
                                                                           err.strip()[:200])
    return None


def sched(tag, sc, n):
    """The core's schedule (t11b_host sched): {"d", "eagain", "L", "age_max", "rep"} or {"rc", "err"}."""
    rc, lines, err = run([EXE["t11b_host"], "sched", write(tag + ".scn", M.allow_text(sc)), "%d" % n])
    if rc != 0:
        return {"rc": rc, "err": (lines[:2], err.strip()[:300])}
    out = {"rep": []}
    for l in lines:
        t = l.split(" ")
        if t[0] == "rep":
            out["rep"].append(tuple(int(x) for x in t[1:]))
        else:
            out[t[0]] = [int(x) for x in t[1:]]
    return out


def sched_difference(tag, sc, n):
    """None when the core's drawn values equal the model's, else the first that differs."""
    got = sched(tag, sc, n)
    want = {"d": [M.log_delay(sc, i) for i in range(1, n + 1)], "eagain": [M.log_delay(sc, 33)],
            "L": M.ages(sc, sc["ticks_total"]), "age_max": [M.age_max(sc)]}
    for k in ("d", "eagain", "L", "age_max"):
        if got.get(k) != want[k]:
            g = got.get(k)
            j = next((j for j in range(max(len(g or []), len(want[k]))) if (g or [])[j:j + 1] != want[k][j:j + 1]),
                     None)
            return "%s differs at %r: C %r, model %r (%r)" % (k, j, (g or [])[j:j + 1], want[k][j:j + 1],
                                                              got.get("err"))
    return None


def records_difference(sc, lines):
    """None when C's TRACE lines show each L_k as docs/trace-format.md says (outside F6), else the first that does
    not."""
    ages = M.ages(sc, sc["ticks_total"])
    for l in lines:
        t = l.split(" ")
        if t[0] != "TRACE":
            continue
        k, rep_tick, valid = int(t[1]), int(t[8]), int(t[9])
        if M.f6_on(sc, k):
            continue
        if (valid == 1 and k - rep_tick != ages[k]) or (valid == 0 and not k < ages[k]) or valid not in (0, 1):
            return "TRACE %d: rep_tick %d rep_valid %d, L_%d = %d" % (k, rep_tick, valid, k, ages[k])
    return None


def kinds_of(sc, writes, lines):
    """The kinds of case this one is, for A4-kinds."""
    ages, total = M.ages(sc, sc["ticks_total"]), sc["ticks_total"]
    raw = [M.age_raw(sc, k) for k in range(total + 1)]
    out = {"2d" if M.is_2d(sc) else "1d", "log_bounds" if "log_delay_min" in sc else "no_log_bounds"}
    if "f6_at_tick" in sc:
        out.add("f6")
    if sc.get("log_delay"):
        out.add("log_override")
    if sc.get("lidar_age"):
        out.add("age_override")
    if "log_delay_min" in sc and sc["log_delay_min"] < sc["log_delay_max"]:
        out.add("log_drawn")
    out.add("age_drawn" if sc["lidar_age_min"] < sc["lidar_age_max"] else "age_fixed")
    if any(raw[k] > ages[k - 1] + 1 for k in range(1, total + 1)):
        out.add("monotone_cut")
    if any(ages[k] < ages[k - 1] - 1 for k in range(1, total + 1)):
        out.add("age_drop")
    if any(l.startswith("TRACE ") and int(l.split(" ")[1]) >= 1 and l.split(" ")[9] == "0" for l in lines):
        out.add("invalid_after_0")
    if any(l.startswith("FAULT 0 F5 ") for l in lines):
        out.add("f5")
    n = 0
    for w in writes:
        n += 1
        out.add("write_" + w[2])
        if M.log_delay(sc, n) >= 1:
            out.add("delay_ge1")
    return out


def named(tag, sc, writes=(), ents=()):
    """A named case through both checks: (C's masked lines, the core's schedule); each difference fails."""
    rng = M.rng_for(130000)
    per_tick, r = replay_log(sc, list(ents), list(writes), rng)
    d = section_difference(tag, sc, per_tick, r)
    if d is not None:
        raise AssertionError("%s: %s" % (tag, d))
    d = sched_difference(tag, sc, len(writes) + 2)
    if d is not None:
        raise AssertionError("%s: sched: %s" % (tag, d))
    rc, got, err, _, _, _ = replay(tag, sc, per_tick)
    return got, sched(tag, sc, len(writes) + 2)


def trace(lines, k):
    """TRACE k's fields as text."""
    return next(l.split(" ") for l in lines if l.startswith("TRACE %d " % k))


class TestRuns(unittest.TestCase):
    longMessage = False

    def test_seeded_runs(self):
        kinds, n_writes = {}, 0
        for seed in list(SEEDS_2D) + list(SEEDS_1D):
            sc, ents, writes, rng = make_case(seed, seed < 100000)
            per_tick, r = replay_log(sc, ents, writes, rng)
            tag = "a4-%d" % seed
            d = section_difference(tag, sc, per_tick, r)
            self.assertIsNone(d, "A4-runs: seed %d: %s" % (seed, d))
            d = sched_difference(tag, sc, len(writes) + 2)
            self.assertIsNone(d, "A4-sched: seed %d: %s" % (seed, d))
            rc, got, err, _, _, _ = replay(tag, sc, per_tick)
            d = records_difference(sc, got)
            self.assertIsNone(d, "A4-records: seed %d: %s" % (seed, d))
            for k in kinds_of(sc, writes, got):
                kinds[k] = kinds.get(k, 0) + 1
            n_writes += len(writes)
        want = ("2d", "1d", "log_bounds", "no_log_bounds", "f6", "log_override", "age_override", "log_drawn",
                "age_drawn", "age_fixed", "monotone_cut", "age_drop", "invalid_after_0", "f5", "delay_ge1",
                "write_replied", "write_lost", "write_unblocked", "write_closed", "write_end")
        self.assertTrue(all(kinds.get(k, 0) >= 10 for k in want), "A4-kinds: %r" % kinds)
        self.assertGreater(n_writes, 5000, "A4-kinds: only %d log writes" % n_writes)


class TestNamed(unittest.TestCase):
    longMessage = False

    def test_delay_zero(self):
        sc = dict(BASE, log_delay_min=0, log_delay_max=0, lidar_age_min=0, lidar_age_max=0)
        got, _ = named("A4-d0", sc, [(5, 10, "replied", 5), (5, 256, "lost", 5), (199, 1, "replied", 199)])
        self.assertIn("LOG 5 10 replied 5", got, "A4-d0: no write replied in its own tick")
        self.assertFalse(any(l.startswith("FAULT 0 F5") for l in got), "A4-d0: F5 declared with no delay")

    def test_delay_100(self):
        sc = dict(BASE, ticks_total=150, log_delay_min=0, log_delay_max=0, log_delay=[(1, 100), (2, 100)],
                  lidar_age_min=0, lidar_age_max=0)
        got, s = named("A4-d100", sc, [(3, 10, "replied", 103), (60, 10, "end", None)])
        self.assertEqual(s.get("d", [])[:2], [100, 100], "A4-d100: %r" % s.get("d"))
        self.assertIn("LOG 3 10 replied 103", got, "A4-d100: write 1 not replied at tick 103")
        self.assertIn("LOG 60 10 end none", got, "A4-d100: write 2 not waiting at the end")
        self.assertIn("FAULT 0 F5 delay_max=100", got, "A4-d100: F5's allowance form")

    def test_monotone_cut(self):
        got, s = named("A4-cut", EXAMPLE, [(0, 5, "replied", 12)])
        self.assertEqual(s.get("L", [])[9:12], [5, 6, 5], "A4-cut: L_9 .. L_11 %r" % s.get("L", [])[9:12])
        t = trace(got, 10)
        self.assertEqual((t[8], t[9]), ("4", "1"), "A4-cut: TRACE 10 shows rep_tick %s rep_valid %s" % (t[8], t[9]))

    def test_age_drop(self):
        sc = dict(BASE, ticks_total=80, lidar_age_min=30, lidar_age_max=30, lidar_age=[(40, 0)])
        got, s = named("A4-drop", sc)
        self.assertEqual(s.get("L", [])[:2], [30, 30], "A4-drop: L_0 is not its raw age 30: %r" % s.get("L", [])[:2])
        self.assertEqual([trace(got, k)[8:10] for k in (29, 30, 39, 40, 41)],
                         [["0", "0"], ["0", "1"], ["9", "1"], ["40", "1"], ["40", "1"]],
                         "A4-drop: %r" % [trace(got, k)[8:10] for k in (29, 30, 39, 40, 41)])

    def test_f6(self):
        sc = dict(BASE, ticks_total=40, lidar_age_min=2, lidar_age_max=2, f6_at_tick=5, f6_variant="a", f6_ticks=10)
        got, _ = named("A4-f6", sc)
        self.assertEqual({tuple(trace(got, k)[8:10]) for k in range(5, 15)}, {("2", "1")},
                         "A4-f6: F6's reading (tick 4's) does not win over the age")
        self.assertEqual(trace(got, 15)[8:10], ["13", "1"], "A4-f6: after F6 %r" % trace(got, 15)[8:10])
        sc = dict(BASE, ticks_total=40, lidar_age_min=30, lidar_age_max=30, lidar_age=[(0, 0)], f6_at_tick=10,
                  f6_variant="b", f6_ticks=10)
        got, s = named("A4-f6", sc)
        self.assertEqual(s.get("L", [])[:21], list(range(21)), "A4-f6: the ages under F6 %r" % s.get("L", [])[:21])
        self.assertEqual(trace(got, 20)[8:10], ["0", "1"], "A4-f6: after F6 %r" % trace(got, 20)[8:10])

    def test_status(self):
        for over, want in (([], 8), ([(10, 50)], 50), ([(3, 2)], 8), ([(3, 2), (7, 9)], 9)):
            sc = dict(BASE, seed=7, lidar_age_min=1, lidar_age_max=8, lidar_age=over)
            if not over:
                del sc["lidar_age"]
            _, s = named("A4-status", sc)
            self.assertEqual(s.get("age_max"), [want], "A4-status: %r gives %r, %d expected" % (over, s.get("age_max"),
                                                                                                 want))

    def test_beyond(self):
        sc = dict(BASE, seed=3, log_delay_min=0, log_delay_max=5, log_delay=[(2, 90)], lidar_age_min=1,
                  lidar_age_max=2, lidar_age=[(30, 40), (0, 45)])
        got, s = named("A4-beyond", sc, [(1, 3, "replied", 1 + M.log_delay(sc, 1)), (2, 4, "replied", 92)])
        self.assertEqual(s.get("d", [])[1], 90, "A4-beyond: d_2 %r" % s.get("d"))
        self.assertEqual(s.get("L", [])[0], 45, "A4-beyond: L_0 %r" % s.get("L", [])[:1])
        self.assertIn("FAULT 0 F5 delay_max=90", got, "A4-beyond: F5")

    def test_unused(self):
        writes = [(1, 3, "replied", None), (4, 3, "replied", None), (9, 3, "unblocked", 9)]
        sc = dict(BASE, seed=11, log_delay_min=0, log_delay_max=10, lidar_age_min=0, lidar_age_max=3)
        writes = [(t, b, o, t + M.log_delay(sc, n) if d is None else d) for n, (t, b, o, d) in enumerate(writes, 1)]
        plain, _ = named("A4-unused", sc, writes)
        over, _ = named("A4-unused", dict(sc, log_delay=[(50, 7)]), writes)
        self.assertEqual([l for l in over if not l.startswith("SCENARIO ")],
                         [l for l in plain if not l.startswith("SCENARIO ")],
                         "A4-unused: an override of write 50 changed a record of a 3-write run")

    def test_f5(self):
        cases = (({"log_delay": [(4, 3)]}, "FAULT 0 F5 delay_max=3"),
                 ({"log_delay_min": 0, "log_delay_max": 0}, None),
                 ({"log_delay_min": 0, "log_delay_max": 0, "log_delay": [(4, 0)]}, None),
                 ({"seed": 5, "log_delay_min": 2, "log_delay_max": 7}, "FAULT 0 F5 delay_max=7"),
                 ({"seed": 5, "log_delay_min": 0, "log_delay_max": 3, "log_delay": [(9, 12)]},
                  "FAULT 0 F5 delay_max=12"),
                 ({}, None))
        for keys, want in cases:
            sc = dict(BASE, lidar_age_min=0, lidar_age_max=0, **keys)
            got, _ = named("A4-f5", sc)
            f5 = [l for l in got if l.startswith("FAULT 0 F5")]
            self.assertEqual(f5, [want] if want else [], "A4-f5: %r gives %r" % (keys, f5))

    def test_lost_records(self):
        sc = dict(BASE, seed=99, log_delay_min=0, log_delay_max=100, lidar_age_min=0, lidar_age_max=0)
        n = 66000   # past the 65536 records the core keeps (SIM_TREV_CAP)
        got = sched("A4-lostrec", sc, n)
        want = [M.log_delay(sc, i) for i in range(1, n + 1)]
        self.assertEqual(len(got.get("d", [])), n, "A4-lostrec: %r" % (got.get("err"),))
        bad = next((j for j in range(n) if got["d"][j] != want[j]), None)
        self.assertIsNone(bad, "A4-lostrec: write %r's delay: C %r, model %r" % (
            bad is not None and bad + 1, bad is not None and got["d"][bad], bad is not None and want[bad]))

    def test_longest_line(self):
        text, got, want = longest_line()
        self.assertLessEqual(len(text), 16384, "A4-long: the file is %d bytes" % len(text))
        self.assertEqual(got, want, "A4-long: C's line has %d characters, the model's %d; first difference at %r" % (
            len(got), len(want), next((i for i in range(len(want)) if got[i:i + 1] != want[i:i + 1]), None)))
        self.assertGreater(len(got), 13000, "A4-long: the longest line is only %d characters" % len(got))


def longest_line():
    """The widest allowance file (T-17's d-max, every field at its widest, made an allowance file with every allowance
    key at its widest: 256 overrides of each kind) and its SCENARIO line from C (t11b_host head) and from the model:
    (the file's text, C's line, the model's line). docs/evidence/T-11b/step3/measure.py prints the measured sizes."""
    with open(os.path.join(REPO, "target", "tests", "fixtures2d", "d-max.scn"), encoding="ascii") as f:
        sc = M.parse_scenario(f.read())
    sc = {k: v for k, v in sc.items() if k not in ("lidar_latency_ticks", "log_latency_ticks")}
    sc.update(seed=999999999, log_delay_min=100, log_delay_max=100,
              log_delay=[(999999999 - i, 100) for i in range(256)], lidar_age_min=50, lidar_age_max=50,
              lidar_age=[(60000 - i, 50) for i in range(256)])
    text = M.allow_text(sc)
    rc, lines, err = run([EXE["t11b_host"], "head", write("a4-long.scn", text)])
    if rc != 0:
        raise AssertionError("A4-long: rc %d %r %s" % (rc, lines[:2], err.strip()[:200]))
    with open(os.path.join(TMP.name, "a4-long.scn"), "rb") as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    return (text, next((l for l in lines if l.startswith("SCENARIO ")), ""),
            "SCENARIO sha256=%s file=a4-long.scn %s mode=live" % (sha, M.allow_keys_text(sc)))


if __name__ == "__main__":
    unittest.main()
