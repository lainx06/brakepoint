"""tests/host/sim_replay.c, the replay driver of host/a6_check.py's rule 9 (T-02, Codex finding B-T02-01, rulings R39
and R40): it compiles against the core headers of the T-02 run commits (git show), and every build gives the same
section for the same input, with a perfect clock and with a run's recorded wall times. Against a committed acceptance
run, its output equals the run's own section line for line.

T-03a (R50 Q5): a T-03a core prints the T-03a form (docs/trace-format.md: log_latency_ticks in SCENARIO, FAULT F1/F5
lines, SUMMARY with log= and fault=). Its output is compared after sim_model.to_t02_form(), which removes exactly
those additions and refuses a section the T-02 form cannot hold (a LOG or FAULT F2/F3 line, a log latency other than
0, SUMMARY counts that disagree). So every other line must still be byte-identical across the T-02 and T-03a cores.
test_both_forms_are_compared checks that the comparison covers both forms."""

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
DRIVER = os.path.join(REPO, "tests", "host", "sim_replay.c")
FIXTURES = os.path.join(REPO, "target", "tests", "fixtures")
RUN = os.path.join(REPO, "docs", "evidence", "T-02", "runs", "sim-20261112T162255Z")
COMMITS = ("2eaa949", "7f579c5", "HEAD")   # R40: the run commits of the acceptance runs, and HEAD


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), check=True, capture_output=True).stdout


def headers(commit, dest):
    os.makedirs(dest)
    for name in git("ls-tree", "--name-only", commit, "target/include/").decode().split():
        with open(os.path.join(dest, os.path.basename(name)), "wb") as f:
            f.write(git("show", "%s:%s" % (commit, name)))


def build(include, exe):
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", include, "-o", exe, DRIVER],
                   check=True, capture_output=True, timeout=120)


def section(serial, name):
    with open(serial, encoding="latin-1") as f:
        text = f.read().replace("\r", "")
    m = re.search(r"(?ms)^=== CRASHLAB BEGIN %s\n(.*?)^=== CRASHLAB END %s rc=0$" % (re.escape(name), re.escape(name)),
                  text)
    return m.group(1).splitlines()


class TestSimReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._t = tempfile.TemporaryDirectory()
        cls.exes = {}
        for c in COMMITS:
            inc = os.path.join(cls._t.name, c, "include")
            headers(c, inc)
            cls.exes[c] = os.path.join(cls._t.name, c, "sim_replay")
            build(inc, cls.exes[c])
        cls.exes["tree"] = os.path.join(cls._t.name, "sim_replay_tree")
        build(os.path.join(REPO, "target", "include"), cls.exes["tree"])

    @classmethod
    def tearDownClass(cls):
        cls._t.cleanup()

    def write(self, name, text):
        path = os.path.join(self._t.name, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    FORMS = {}   # build name -> "T-02" or "T-03a", as seen in its output

    def run_all(self, args):
        outs = {}
        for c, exe in self.exes.items():
            r = subprocess.run([exe] + args, capture_output=True, text=True, timeout=60)
            out = r.stdout
            if re.search(r"(?m)^SCENARIO .* log_latency_ticks=", out):
                self.FORMS[c] = "T-03a"
                out = "".join(l + "\n" for l in sim_model.to_t02_form(out.splitlines()))
            elif out.startswith("=== CRASHLAB BEGIN"):
                self.FORMS[c] = "T-02"
            outs[c] = (r.returncode, out)
        return outs

    def test_both_forms_are_compared(self):
        self.run_all([os.path.join(FIXTURES, "s4.scn"), os.path.join(FIXTURES, "s4.accept")])
        self.assertEqual(self.FORMS["2eaa949"], "T-02")
        self.assertEqual(self.FORMS["tree"], "T-03a")
        raw = subprocess.run([self.exes["tree"], os.path.join(FIXTURES, "s4.scn"), os.path.join(FIXTURES, "s4.accept")],
                             capture_output=True, text=True, timeout=60).stdout
        self.assertIn("FAULT 100 F1 person_x_mm=2500\n", raw)   # removed by the mapping, so it was there

    def test_every_build_gives_the_same_section(self):
        for scn, log in (("s1.scn", "s1.accept"), ("s3.scn", "s3.accept"), ("s4.scn", "s4.accept")):
            with self.subTest(fixture=scn):
                outs = self.run_all([os.path.join(FIXTURES, scn), os.path.join(FIXTURES, log)])
                self.assertEqual(len(set(outs.values())), 1, sorted(outs))
                self.assertEqual(outs["HEAD"][0], 0)

    def test_recorded_walls_reproduce_a_committed_section(self):
        for name in ("simd.S4-live", "simd.S6"):
            with self.subTest(section=name):
                lines = section(os.path.join(RUN, "serial.log"), name)
                scn = re.search(r"(?m)^SCENARIO .* file=(\S+) ", "\n".join(lines)).group(1)
                log = self.write(name + ".log", "".join(l + "\n" for l in lines if l.startswith(("WRITER", "ACCEPT"))))
                walls = self.write(name + ".walls", "".join(l.split()[-1] + "\n" for l in lines
                                                            if l.startswith("TRACE ")))
                want = [l for l in lines if l.startswith(("TRACE ", "CONTACT ", "STALL ", "SUMMARY ", "WRITER ",
                                                           "ACCEPT "))]
                for c, (rc, out) in self.run_all([os.path.join(FIXTURES, scn), log, walls, "X"]).items():
                    got = [l for l in out.splitlines() if l.startswith(("TRACE ", "CONTACT ", "STALL ", "SUMMARY ",
                                                                         "WRITER ", "ACCEPT "))]
                    self.assertEqual((rc, got), (0, want), c)

    def test_bad_walls_are_refused(self):
        log = os.path.join(FIXTURES, "s1.accept")
        short = self.write("short.walls", "1000000000\n1010000000\n")
        r = subprocess.run([self.exes["tree"], os.path.join(FIXTURES, "s1.scn"), log, short], capture_output=True,
                           text=True, timeout=60)
        self.assertEqual(r.returncode, 2)
        self.assertIn("walls for", r.stderr)



R39_RUN = os.path.join(REPO, "docs", "evidence", "T-02", "runs", "sim-20261112T184819Z")   # at 41c8e3d
GAPS_MS = range(1, 41)
SEEDS = range(1, 6)
W0 = 1000000000


def plant(lines):
    """TRACE lines without wall_ns, and CONTACT lines (docs/trace-format.md's plant trace)."""
    return [(" ".join(l.split()[:-1]) if l.startswith("TRACE ") else l) for l in lines
            if l.startswith(("TRACE ", "CONTACT "))]


def t03a_log(name, sc):
    """A made-up accept log for a lab fixture: a writer opened at tick 0 commanding 2000 mm/s every 5 ticks, a LOG
    write every 3 ticks (replied, or end near the end), and for f2 (F2) a FAULT and the writer's close at tick 250,
    for f3 (F3) a FAULT at 250 and no command after it."""
    lat, total = sim_model.log_latency(sc), sc["ticks_total"]
    lines, seq = ["WRITER 0 open"], 0
    for k in range(total):
        if name == "f2.scn" and k == 250:
            lines += ["FAULT 250 F2 signal=SIGKILL pgid=4242 sent=1", "WRITER 250 close"]
        if name == "f3.scn" and k == 250:
            lines.append("FAULT 250 F3 signal=SIGSTOP pgid=4242 sent=1")
        stopped = (name == "f2.scn" and k >= 250) or (name == "f3.scn" and k >= 250)
        if k % 5 == 0 and not stopped:
            seq += 1
            lines.append("ACCEPT %d %d 2000" % (k, seq))
        if k % 3 == 0:
            lines.append("LOG %d 32 replied %d" % (k, k + lat) if k + lat <= total else "LOG %d 32 end none" % k)
    return "".join(l + "\n" for l in lines)


class TestWallGapSweep(unittest.TestCase):
    """Codex round 2, R2-01(b) (R42): no wall clock moves a plant field. Every fixture is replayed through the working
    tree's core (sim_replay.c built against target/include) with tick gaps of 1, 2, ..., 40 ms and with 5 seeds of
    jitter (each tick's gap uniform in 1..40 ms, in 1 us steps); every TRACE field but wall_ns and every CONTACT line
    must equal the perfect-clock replay of the same input. The inputs: each simd section of the R39 acceptance run
    (its fixture, hash-checked against the SCENARIO line, and its own WRITER/ACCEPT lines), and t-motor.scn, which no
    section uses, with an empty accept log. T-03a: each lab fixture (f*.scn, l*.scn) with a made-up accept log
    (t03a_log: a writer cruising at 2000 mm/s, LOG writes every 3 ticks, and f2/f3's fault at tick 250), so the
    LOG and FAULT replay is swept too. This sees wall-time use at these clocks only."""

    @classmethod
    def setUpClass(cls):
        cls._t = tempfile.TemporaryDirectory()
        cls.exe = os.path.join(cls._t.name, "sim_replay")
        build(os.path.join(REPO, "target", "include"), cls.exe)

    @classmethod
    def tearDownClass(cls):
        cls._t.cleanup()

    def path(self, name, text):
        p = os.path.join(self._t.name, name)
        with open(p, "w", encoding="latin-1") as f:
            f.write(text)
        return p

    def inputs(self):
        with open(os.path.join(R39_RUN, "serial.log"), encoding="latin-1") as f:
            text = f.read().replace("\r", "")
        out = []
        for name, body in re.findall(r"(?ms)^=== CRASHLAB BEGIN (simd\.\S+)\n(.*?)^=== CRASHLAB END \1 rc=0$", text):
            lines = body.splitlines()
            sc = dict(tok.split("=", 1) for tok in lines[0].split()[1:])
            scn = os.path.join(FIXTURES, sc["file"])
            with open(scn, "rb") as f:
                self.assertEqual(hashlib.sha256(f.read()).hexdigest(), sc["sha256"], name)
            alog = "".join(l + "\n" for l in lines if l.startswith(("WRITER ", "ACCEPT ")))
            out.append((name, scn, alog, sum(1 for l in lines if l.startswith("TRACE "))))
        with open(os.path.join(FIXTURES, "t-motor.scn"), encoding="latin-1") as f:
            ticks = int(re.search(r"(?m)^ticks_total\s*[= ]\s*(\d+)", f.read()).group(1))
        out.append(("t-motor.scn (no section)", os.path.join(FIXTURES, "t-motor.scn"), "", ticks + 1))
        for f in sorted(os.listdir(FIXTURES)):
            if re.fullmatch(r"[fl]\d\.scn", f):
                sc = sim_model.parse_scenario(open(os.path.join(FIXTURES, f), encoding="ascii").read())
                out.append((f + " (made-up log)", os.path.join(FIXTURES, f), t03a_log(f, sc), sc["ticks_total"] + 1))
        return out

    def clocks(self, n):
        for g in GAPS_MS:
            yield "gap %d ms" % g, [W0 + k * g * 1000000 for k in range(n)]
        for seed in SEEDS:
            rnd, w, walls = random.Random(seed), W0, []
            for k in range(n):
                walls.append(w)
                w += rnd.randint(1000, 40000) * 1000
            yield "jitter seed %d" % seed, walls

    def test_every_fixture_at_every_clock(self):
        inputs = self.inputs()
        used = {os.path.basename(scn) for _, scn, _, _ in inputs}
        self.assertEqual(used, {f for f in os.listdir(FIXTURES) if f.endswith(".scn")})
        self.assertEqual(len(inputs), 20)   # 10 sections, t-motor, the 8 lab fixtures (T-03a) and f4.scn (T-03b)
        for name, scn, alog, n in inputs:
            with self.subTest(input=name):
                log = self.path("in.log", alog)
                r = subprocess.run([self.exe, scn, log, "-", "X"], capture_output=True, text=True, timeout=120)
                want = plant(r.stdout.splitlines())
                self.assertEqual(len([l for l in want if l.startswith("TRACE ")]), n, r.stderr)
                bad = []
                for clock, walls in self.clocks(n):
                    wf = self.path("in.walls", "".join("%d\n" % w for w in walls))
                    r = subprocess.run([self.exe, scn, log, wf, "X"], capture_output=True, text=True, timeout=120)
                    got = plant(r.stdout.splitlines())
                    if got != want:
                        i = next((i for i, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
                        bad.append("%s: line %d: perfect clock %r, this clock %r" % (
                            clock, i + 1, want[i] if i < len(want) else "(none)", got[i] if i < len(got) else "(none)"))
                self.assertEqual(bad, [], "%s: plant fields differ from the perfect clock at %d of %d clocks" % (
                    name, len(bad), len(GAPS_MS) + len(SEEDS)))


if __name__ == "__main__":
    unittest.main()
