"""T-11 step 4 (R365 item 4, R366 item 7; docs/evidence/T-11/plan.md Q-P6, Q-P7): the lab test programs
target/tests/steer_probe.c, contract_probe.c and mono_ns.c, run on the host. steer_probe and contract_probe are each
compiled with tests/host/t11_probe_shim.h given first (gcc -include) and linked with tests/host/t11_probe_host.c,
which answers their device calls from the core of target/include/sim_core.h (the rules simd's handlers hold
themselves are written there from the contract; see its head). Their QNX runs are the 2D block's (UNVERIFIED here).

  P1  steer_probe on fixtures2d's d-aisle, d-contact and d-turn exits 0, its last line an end line after the run's
      last tick; its commands are seq 1, 2, ... at ticks 0, 5, 10, ... below ticks_total, each accepted and each the
      record's ACCEPT (tick, seq, velocity, yaw rate); the yaw rate is +1000 at ticks 100-199, -1000 at 300-399,
      else 0; the speed is 1000 exactly when that tick's reported scan (its TRACE line) is valid and beams 14-18 read
      more than 1500 mm, else 0; the valid it prints is the record's.
  P2  the heading's range (TRACE, unwrapped) is 1 rad within 1 % in d-aisle and d-turn, and 0 in d-contact (50 ticks:
      the S-turn starts at tick 100).
  C1  contract_probe in the three kinds of run (docs/evidence/T-11/probe-expect.txt) exits 0; its output is PROBE
      lines only, their cases exactly the table's for the kind in the table's order, each holding the table's pairs.
  C2  every table line parses, and each kind has a line for every case c00-c23.
  M1  mono_ns prints one line mono_ns=<digits>; a second run's value is not smaller.
  F1  each check above fails on a copy of its input with one planted change.
Each failure message starts with its tag."""

import math
import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
TESTS = os.path.join(REPO, "target", "tests")
SHIM = os.path.join(REPO, "tests", "host", "t11_probe_shim.h")
HOSTC = os.path.join(REPO, "tests", "host", "t11_probe_host.c")
TABLE = os.path.join(REPO, "docs", "evidence", "T-11", "probe-expect.txt")
CFLAGS = ["-std=gnu11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE]
KINDS = {"2d": os.path.join(TESTS, "fixtures2d", "d-aisle.scn"),
         "1d5": os.path.join(TESTS, "fixtures-t11", "v5-1d.scn"),
         "4": os.path.join(TESTS, "fixtures", "s1.scn")}
STEER = ("d-aisle", "d-contact", "d-turn")
BASE_CASES = ["c%02d" % i for i in range(24)]
EXE = {}
OUT = {}


def gcc(args):
    r = subprocess.run(["gcc"] + CFLAGS + args, capture_output=True, text=True, timeout=120,
                       env={"PATH": "/usr/bin:/bin"})
    errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
    return r.returncode == 0, errs[0].replace(REPO + os.sep, "")


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    host_o = os.path.join(TMP.name, "host.o")
    ok, why = gcc(["-c", HOSTC, "-o", host_o])
    for p in ("steer_probe", "contract_probe"):
        obj, exe = os.path.join(TMP.name, p + ".o"), os.path.join(TMP.name, p)
        if ok:
            pok, why = gcc(["-include", SHIM, "-c", os.path.join(TESTS, p + ".c"), "-o", obj])
            if pok:
                pok, why = gcc([obj, host_o, "-o", exe])
        EXE[p] = (exe, None) if ok and pok else (None, why)
    exe = os.path.join(TMP.name, "mono_ns")
    mok, mwhy = gcc([os.path.join(TESTS, "mono_ns.c"), "-o", exe])
    EXE["mono_ns"] = (exe, None) if mok else (None, mwhy)


def tearDownModule():
    TMP.cleanup()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def run_probe(tag, prog, scenario, key):
    """(exit status, stdout, trace) of one shim run, kept per key so each run happens once."""
    if key not in OUT:
        exe, why = EXE[prog]
        if exe is None:
            raise AssertionError("%s: %s did not build: %s" % (tag, prog, why))
        trace = os.path.join(TMP.name, key + ".trace")
        r = subprocess.run([exe], capture_output=True, text=True, timeout=300,
                           env={"PATH": "/usr/bin:/bin", "T11_PROBE_SCENARIO": scenario, "T11_PROBE_TRACE": trace})
        OUT[key] = (r.returncode, r.stdout, read(trace) if os.path.exists(trace) else "")
    return OUT[key]


def yaw_at(t):
    return 1000 if 100 <= t <= 199 else -1000 if 300 <= t <= 399 else 0


def trace_ticks(trace):
    """tick -> (rep_valid, the 33 reported beams, heading) from a 2D record's TRACE lines."""
    got = {}
    for line in trace.splitlines():
        w = line.split()
        if len(w) == 51 and w[0] == "TRACE":
            got[int(w[1])] = (int(w[9]), [int(x) for x in w[17:50]], int(w[13]))
    return got


def steer_problems(rc, out, trace):
    p = []
    lines = out.splitlines()
    ticks_total = int((re.search(r"(?m)^SUMMARY ticks=(\d+)", trace) or [0, -1])[1])
    if rc != 0 or not lines or not lines[-1].startswith("end status3="):
        p.append("P1-end: exit %d, last line %r" % (rc, lines[-1] if lines else None))
    cmds = [dict(kv.split("=", 1) for kv in l.split()[1:]) for l in lines if l.startswith("cmd ")]
    if [int(c["seq"]) for c in cmds] != list(range(1, len(cmds) + 1)):
        p.append("P1-seq: the seqs are not 1, 2, ...")
    if [int(c["tick"]) for c in cmds] != list(range(0, ticks_total, 5)):
        p.append("P1-every: the ticks are not 0, 5, ... below %d" % ticks_total)
    rec = trace_ticks(trace)
    for c in cmds:
        t, v, w = int(c["tick"]), int(c["v"]), int(c["w"])
        if c["rc"] != "OK":
            p.append("P1-rc: seq %s rc %s" % (c["seq"], c["rc"]))
        if w != yaw_at(t):
            p.append("P1-yaw: tick %d w %d" % (t, w))
        valid, beams, _ = rec.get(t, (None, [0] * 33, 0))
        if int(c["valid"]) != valid:
            p.append("P1-valid: tick %d printed %s, the record %r" % (t, c["valid"], valid))
        want = 1000 if valid == 1 and all(b > 1500 for b in beams[14:19]) else 0
        if v != want:
            p.append("P1-speed: tick %d v %d, the rule %d" % (t, v, want))
    accepts = [tuple(int(x) for x in l.split()[1:]) for l in trace.splitlines() if l.startswith("ACCEPT ")]
    if accepts != [(int(c["tick"]), int(c["seq"]), int(c["v"]), int(c["w"])) for c in cmds]:
        p.append("P1-accept: the record's ACCEPT lines are not the commands")
    return p


def heading_range(trace):
    rec = trace_ticks(trace)
    acc, prev, seen = 0, None, []
    for k in sorted(rec):
        h = rec[k][2]
        acc = h if prev is None else acc + ((h - prev + 2 ** 31) % 2 ** 32 - 2 ** 31)
        prev = h
        seen.append(acc)
    return (max(seen) - min(seen)) * 2 * math.pi / 2 ** 32 if seen else -1.0


def parse_table(text):
    """(kind -> [(case, {key: value})] in first-appearance order, problems)."""
    table, p = {k: [] for k in KINDS}, []
    for n, line in enumerate(text.splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        w = line.split()
        kinds = w[0].split(",") if w else []
        if len(w) < 3 or not set(kinds) <= set(KINDS) or not re.fullmatch(r"c\d\d(e\d+)?", w[1]) or \
                any(not re.fullmatch(r"[a-z_0-9]+=\S+", kv) for kv in w[2:]):
            p.append("C2-line: line %d does not parse: %r" % (n, line))
            continue
        for k in kinds:
            rows = table[k]
            have = [c for c, _ in rows]
            if w[1] not in have:
                rows.append((w[1], {}))
            dict(rows)[w[1]].update(kv.split("=", 1) for kv in w[2:])
    for k, rows in table.items():
        missing = [c for c in BASE_CASES if c not in [x for x, _ in rows]]
        if missing:
            p.append("C2-cover: kind %s has no line for %s" % (k, ", ".join(missing)))
    return table, p


def probe_problems(rc, out, rows):
    p = []
    lines = out.splitlines()
    other = [l for l in lines if not l.startswith("PROBE ")]
    if rc != 0 or other:
        p.append("C1-other: exit %d, lines that are not PROBE lines: %r" % (rc, other[:3]))
    got = [(l.split()[1], dict(kv.split("=", 1) for kv in l.split()[2:] if "=" in kv)) for l in lines
           if l.startswith("PROBE ") and len(l.split()) > 1]
    if [c for c, _ in got] != [c for c, _ in rows]:
        p.append("C1-cases: the cases printed are not the table's: %r" % [c for c, _ in got])
    have = dict(got)
    for case, want in rows:
        for k, v in want.items():
            if case in have and have[case].get(k) != v:
                p.append("C1-pair: %s %s=%r, the table %s" % (case, k, have[case].get(k), v))
    return p


class T11Probes(unittest.TestCase):
    maxDiff = None
    longMessage = False


class TestSteer(T11Probes):
    def test_p1_commands(self):
        for f in STEER:
            with self.subTest(scenario=f):
                rc, out, trace = run_probe("P1", "steer_probe", os.path.join(TESTS, "fixtures2d", f + ".scn"), f)
                got = steer_problems(rc, out, trace)
                self.assertEqual(got, [], "P1: %s: %r" % (f, got[:5]))

    def test_p2_heading(self):
        for f, lo, hi in (("d-aisle", 0.99, 1.01), ("d-contact", 0.0, 0.0), ("d-turn", 0.99, 1.01)):
            with self.subTest(scenario=f):
                got = heading_range(run_probe("P2", "steer_probe", os.path.join(TESTS, "fixtures2d", f + ".scn"),
                                              f)[2])
                self.assertTrue(lo <= got <= hi, "P2: %s: the heading's range is %.4f rad, not %s-%s" % (f, got, lo,
                                                                                                         hi))


class TestContractProbe(T11Probes):
    def test_c1_each_kind(self):
        table, bad = parse_table(read(TABLE))
        self.assertEqual(bad, [], "C1: the table: %r" % bad)
        for kind, scenario in KINDS.items():
            with self.subTest(kind=kind):
                rc, out, _ = run_probe("C1", "contract_probe", scenario, "probe-" + kind)
                got = probe_problems(rc, out, table[kind])
                self.assertEqual(got, [], "C1: kind %s: %r" % (kind, got[:5]))

    def test_c2_table(self):
        got = parse_table(read(TABLE))[1]
        self.assertEqual(got, [], "C2: %r" % got)


class TestMonoNs(T11Probes):
    def test_m1_two_runs(self):
        exe, why = EXE["mono_ns"]
        self.assertIsNotNone(exe, "M1: mono_ns did not build: %s" % why)
        vals = []
        for _ in range(2):
            r = subprocess.run([exe], capture_output=True, text=True, timeout=30, env={"PATH": "/usr/bin:/bin"})
            m = re.fullmatch(r"mono_ns=(\d+)\n", r.stdout)
            self.assertTrue(r.returncode == 0 and m, "M1: exit %d, output %r" % (r.returncode, r.stdout))
            vals.append(int(m.group(1)))
        self.assertLessEqual(vals[0], vals[1], "M1: the second value %d is smaller than the first %d" % tuple(vals[::-1]))


class TestPlanted(T11Probes):
    def test_f1_each_check_fails_once(self):
        rc, out, trace = run_probe("F1", "steer_probe", os.path.join(TESTS, "fixtures2d", "d-aisle.scn"), "d-aisle")
        table, _ = parse_table(read(TABLE))
        prc, pout, _ = run_probe("F1", "contract_probe", KINDS["2d"], "probe-2d")
        text = read(TABLE)
        one = "cmd seq=21 tick=100 v=1000 w=1000 valid=1 rc=OK"
        self.assertEqual((out.count(one), pout.count("PROBE c14 scan_open_wr rc=EPERM")), (1, 1),
                         "F1-anchor: the planted copies' anchors are not each once in the outputs")
        steer = (
            ("P1-end", 1, out, trace),
            ("P1-end", rc, out.replace("end status3=", "end write="), trace),
            ("P1-seq", rc, out.replace("cmd seq=21 ", "cmd seq=22 "), trace),
            ("P1-every", rc, out.replace("tick=100 ", "tick=101 "), trace),
            ("P1-rc", rc, out.replace(one, one.replace("rc=OK", "rc=EINVAL")), trace),
            ("P1-yaw", rc, out.replace(one, one.replace("w=1000", "w=0")), trace),
            ("P1-speed", rc, out.replace(one, one.replace("v=1000", "v=0")), trace),
            ("P1-valid", rc, out.replace(one, one.replace("valid=1", "valid=0")), trace),
            ("P1-accept", rc, out, trace.replace("ACCEPT 100 21 1000 1000\n", "ACCEPT 100 21 1000 999\n")),
        )
        for tag, nrc, nout, ntrace in steer:
            with self.subTest(tag=tag):
                self.assertNotEqual((nrc, nout, ntrace), (rc, out, trace), "%s-mutant: nothing changed" % tag)
                got = steer_problems(nrc, nout, ntrace)
                self.assertTrue(any(g.startswith(tag) for g in got), "%s-mutant: not among %r" % (tag, got[:5]))
        probe = (
            ("C1-other", prc, pout + "a line\n"),
            ("C1-cases", prc, pout.replace("PROBE c14 scan_open_wr rc=EPERM\n", "")),
            ("C1-pair", prc, pout.replace("PROBE c14 scan_open_wr rc=EPERM", "PROBE c14 scan_open_wr rc=EACCES")),
        )
        for tag, nrc, nout in probe:
            with self.subTest(tag=tag):
                self.assertNotEqual(nout, pout, "%s-mutant: nothing changed" % tag)
                got = probe_problems(nrc, nout, table["2d"])
                self.assertTrue(any(g.startswith(tag) for g in got), "%s-mutant: not among %r" % (tag, got[:5]))
        tables = (
            ("C2-line", text + "2d c99 rc OK\n"),
            ("C2-cover", text.replace("2d,1d5,4 c23 rc=0\n", "2d,1d5 c23 rc=0\n")),
        )
        for tag, ntext in tables:
            with self.subTest(tag=tag):
                self.assertNotEqual(ntext, text, "%s-mutant: nothing changed" % tag)
                got = parse_table(ntext)[1]
                self.assertTrue(any(g.startswith(tag) for g in got), "%s-mutant: not among %r" % (tag, got))
        with self.subTest(tag="P2"):
            self.assertEqual(heading_range(trace.replace("TRACE ", "TRACX ")), -1.0, "P2-mutant: no TRACE line read")


if __name__ == "__main__":
    unittest.main()
