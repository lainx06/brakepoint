"""T-07 M1 (card scope 1 and 2; spec D8.3 (a), D8.7 (a); R326 item 3; R329): the new section form, on the host.

simd's portable core (target/include/sim_core.h) prints the new form only when its caller turns it on
(sim_new_form): one `LAUNCH prefix=/dev/sim contract=<4|5> plant=1d` line right after the SCENARIO line (and REPLAY,
in a replay), and one `CYCLE <tick> deadline_ns=<n> wall_ns=<n> done_ns=<n> msgs=<n>` line right after each TRACE
line, ticks 0 .. ticks_total. Without that call the core prints the committed forms exactly as before (plan F-2: the
baseline guards tests/host/sim_replay.c, which never calls it). These tests drive the core through
tests/host/sim_host.c (`replay-new`, and `script` with `newform` and `cycle`) and compare it with tests/host/sim_model.py,
a separate model written from docs/trace-format.md. No QNX code runs here.

Each failure message starts with the test's tag (CLAUDE.md: T-04c lesson)."""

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
FIXTURES = os.path.join(REPO, "target", "tests", "fixtures")
TMP = None
EXE = None
WALL0 = 1000000000   # sim_host.c's fake clock: tick k at WALL0 + k x 10 ms

CYCLE_RE = re.compile(r"^CYCLE (0|[1-9][0-9]*) deadline_ns=(0|[1-9][0-9]*) wall_ns=(0|[1-9][0-9]*) "
                      r"done_ns=(0|[1-9][0-9]*) msgs=(0|[1-9][0-9]*)$")
LAUNCH_RE = re.compile(r"^LAUNCH prefix=/dev/sim contract=(4|5) plant=1d$")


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


def cases():
    """(name, scenario path, accept-log path): every committed fixture with a committed accept log, every committed
    fixture with an empty log, and 25 random cases of the model's."""
    out = []
    for name in sorted(os.listdir(FIXTURES)):
        if name.endswith(".scn"):
            acc = os.path.join(FIXTURES, name[:-4] + ".accept")
            out.append((name, os.path.join(FIXTURES, name), acc if os.path.exists(acc) else write("")))
    for seed in range(25):
        sc, log = sim_model.random_case(sim_model.rng_for(7000 + seed))
        out.append(("rand%d" % seed, write(sim_model.scenario_text(sc)), write(sim_model.log_text(log))))
    return out


def form_problems(lines, ticks_total, contract=4):
    """What is wrong with the new form in a section's lines (empty: as docs/trace-format.md's new-form section says)."""
    p = []
    launch = [i for i, l in enumerate(lines) if l.startswith("LAUNCH")]
    first_trace = next((i for i, l in enumerate(lines) if l.startswith("TRACE ")), None)
    head = [l.split()[0] for l in lines[:first_trace]] if first_trace is not None else []
    if len(launch) != 1:
        p.append("LAUNCH lines: %d" % len(launch))
    elif not LAUNCH_RE.match(lines[launch[0]]) or LAUNCH_RE.match(lines[launch[0]]).group(1) != str(contract):
        p.append("LAUNCH line %r" % lines[launch[0]])
    elif head[-1:] != ["LAUNCH"] or head[1] != "SCENARIO" or head[2:-1] not in ([], ["REPLAY"]):
        p.append("the head is %s, not BEGIN, SCENARIO, [REPLAY,] LAUNCH" % head)
    cycles = [i for i, l in enumerate(lines) if l.startswith("CYCLE")]
    if len(cycles) != ticks_total + 1:
        p.append("CYCLE lines: %d, not %d" % (len(cycles), ticks_total + 1))
    for k, i in enumerate(cycles):
        m = CYCLE_RE.match(lines[i])
        prev = lines[i - 1].split()
        if not m:
            p.append("malformed: %r" % lines[i])
        elif int(m.group(1)) != k:
            p.append("CYCLE %s out of order (expected %d)" % (m.group(1), k))
        elif prev[:2] != ["TRACE", m.group(1)]:
            p.append("CYCLE %s is not right after TRACE %s" % (m.group(1), m.group(1)))
        elif prev[-1] != m.group(3):
            p.append("CYCLE %s wall_ns %s is not TRACE's %s" % (m.group(1), m.group(3), prev[-1]))
    return p


class TestReplayNew(unittest.TestCase):
    def test_every_case_is_in_the_new_form(self):
        for name, sp, lp in cases():
            with self.subTest(case=name):
                r = host("replay-new", sp, lp, "N")
                self.assertIn(r.returncode, (0, 3), "M1-form: %s: rc %d %s" % (name, r.returncode, r.stdout[-300:]))
                lines = r.stdout.splitlines()
                ticks = int(re.search(r" ticks_total=(\d+) ", lines[1]).group(1))
                self.assertEqual(form_problems(lines, ticks), [], "M1-form: %s" % name)

    def test_host_cycle_values_are_the_fake_clock(self):
        # sim_host's stated host values: deadline = wall = done = WALL0 + k x 10 ms, msgs 0 (CYCLE may differ, R253)
        for name, sp, lp in cases()[:8]:
            with self.subTest(case=name):
                for l in host("replay-new", sp, lp, "N").stdout.splitlines():
                    m = CYCLE_RE.match(l)
                    if m:
                        k = int(m.group(1))
                        want = str(WALL0 + k * 10000000)
                        self.assertEqual(m.groups()[1:], (want, want, want, "0"), "M1-host-values: %s %r" % (name, l))

    def test_without_the_new_lines_it_is_the_committed_form(self):
        # the new form adds exactly LAUNCH and CYCLE, and from T-11b REJECT lines and SUMMARY's reject_total (D8.6 (a),
        # R374 item 2; a replay has no REJECT line and reject_total=0); every other line is byte for byte the old form's
        for name, sp, lp in cases():
            with self.subTest(case=name):
                new = host("replay-new", sp, lp, "N")
                old = host("replay", sp, lp, "N")
                self.assertEqual(new.returncode, old.returncode, "M1-same-rc: %s" % name)
                summ = [l for l in new.stdout.splitlines() if l.startswith("SUMMARY ")]
                self.assertTrue(len(summ) == 1 and "REJECT " not in new.stdout
                                and re.search(r" max_lateness_ns=-?\d+ reject_total=0 lost=\d+ ", summ[0]),
                                "M1-reject: %s %r" % (name, summ))
                self.assertEqual(sim_model.to_committed_form(new.stdout.splitlines()), old.stdout.splitlines(),
                                 "M1-old-form: %s" % name)

    def test_the_old_commands_print_no_new_line(self):
        for name, sp, lp in cases():
            with self.subTest(case=name):
                out = host("replay", sp, lp, "N").stdout
                self.assertNotRegex(out, r"(?m)^(LAUNCH|CYCLE)( |$)", "M1-opt-in: %s" % name)

    def test_the_model_makes_the_same_launch_line_and_cycle_ticks(self):
        for name, sp, lp in cases():
            with self.subTest(case=name):
                with open(sp, encoding="ascii") as f:
                    sc = sim_model.parse_scenario(f.read())
                lines = host("replay-new", sp, lp, "N").stdout.splitlines()
                self.assertEqual([l for l in lines if l.startswith("LAUNCH")], [sim_model.launch_line(sc)],
                                 "M1-model-launch: %s" % name)
                self.assertEqual([int(l.split()[1]) for l in lines if l.startswith("CYCLE ")],
                                 sim_model.cycle_ticks(sc), "M1-model-cycles: %s" % name)


class TestScriptCycle(unittest.TestCase):
    """The core records exactly what simd hands it (sim_cycle_done), with wall_ns from the tick's own TRACE record."""

    SC = "name=t\nticks_total=3\nrobot_start_mm=0\nperson_x_mm=5000\nperson_appear_tick=none\nlidar_latency_ticks=2\n" \
         "accel_mm_s2=1000\nbrake_mm_s2=2000\n"

    def run_script(self, ops):
        r = host("script", write(self.SC), write("".join(o + "\n" for o in ops)))
        self.assertEqual(r.returncode, 0, "M1-script: %s" % (r.stdout + r.stderr))
        return r.stdout.splitlines()

    def test_cycle_records_the_given_values(self):
        out = self.run_script(["newform", "cycle 999000000 1000500000 0", "gap 12", "cycle 1010000000 1012100000 3",
                               "tick", "cycle 1022000000 1022000001 0", "tick", "cycle 1032000000 1032300000 7",
                               "trace"])
        cyc = [l for l in out if l.startswith("CYCLE ")]
        trace = [l.split() for l in out if l.startswith("TRACE ")]
        self.assertEqual(cyc, ["CYCLE 0 deadline_ns=999000000 wall_ns=%s done_ns=1000500000 msgs=0" % trace[0][-1],
                               "CYCLE 1 deadline_ns=1010000000 wall_ns=%s done_ns=1012100000 msgs=3" % trace[1][-1],
                               "CYCLE 2 deadline_ns=1022000000 wall_ns=%s done_ns=1022000001 msgs=0" % trace[2][-1],
                               "CYCLE 3 deadline_ns=1032000000 wall_ns=%s done_ns=1032300000 msgs=7" % trace[3][-1]],
                         "M1-script-values")
        self.assertEqual(trace[1][-1], "1012000000", "M1-script-gap: tick 1 started 12 ms after tick 0")

    def test_a_cycle_after_the_last_tick_records_nothing_more(self):
        out = self.run_script(["newform", "cycle 1 2 0", "tick 3", "cycle 5 6 1", "cycle 7 8 2", "trace"])
        cyc = [l for l in out if l.startswith("CYCLE ")]
        self.assertEqual(len(cyc), 4, "M1-script-bounds: %s" % cyc)
        self.assertEqual(cyc[3].split()[2], "deadline_ns=7", "M1-script-last: the last call for a tick wins")

    def test_without_newform_cycle_is_refused_and_nothing_new_is_printed(self):
        r = host("script", write(self.SC), write("cycle 1 2 0\n"))
        self.assertEqual(r.returncode, 2, "M1-script-off: %s" % r.stdout)
        out = self.run_script(["tick", "trace"])
        self.assertFalse([l for l in out if l.startswith(("LAUNCH", "CYCLE"))], "M1-script-off-trace: %s" % out)


class TestModelForm(unittest.TestCase):
    def test_to_committed_form_drops_only_the_new_lines(self):
        lines = ["=== CRASHLAB BEGIN simd.X", "SCENARIO a=1", "LAUNCH prefix=/dev/sim contract=4 plant=1d",
                 "TRACE 0 1", "CYCLE 0 deadline_ns=1 wall_ns=1 done_ns=1 msgs=0", "SUMMARY x", "=== CRASHLAB END"]
        self.assertEqual(sim_model.to_committed_form(lines),
                         ["=== CRASHLAB BEGIN simd.X", "SCENARIO a=1", "TRACE 0 1", "SUMMARY x", "=== CRASHLAB END"],
                         "M1-model-strip")

    def test_launch_line_and_cycle_ticks(self):
        self.assertEqual(sim_model.launch_line({"ticks_total": 3}), "LAUNCH prefix=/dev/sim contract=4 plant=1d",
                         "M1-model-launch-4")
        self.assertEqual(sim_model.cycle_ticks({"ticks_total": 3}), [0, 1, 2, 3], "M1-model-ticks")


class TestFormProblemsSeeds(unittest.TestCase):
    """The form check used above sees each kind of break (a check that cannot fail checks nothing)."""

    def good(self):
        sp = os.path.join(FIXTURES, "f0.scn")
        return host("replay-new", sp, write(""), "N").stdout.splitlines(), 400

    def test_good_passes(self):
        lines, n = self.good()
        self.assertEqual(form_problems(lines, n), [], "M1-seed-good")

    def test_each_seed_is_seen(self):
        lines, n = self.good()
        ci = [i for i, l in enumerate(lines) if l.startswith("CYCLE ")]
        li = [i for i, l in enumerate(lines) if l.startswith("LAUNCH")][0]
        swapped = lines[ci[5]].split()
        swapped[2], swapped[3] = swapped[3], swapped[2]
        seeds = {
            "cycle_missing": lines[:ci[7]] + lines[ci[7] + 1:],
            "fields_swapped": lines[:ci[5]] + [" ".join(swapped)] + lines[ci[5] + 1:],
            "second_launch": lines[:li + 1] + [lines[li]] + lines[li + 1:],
            "launch_after_trace": lines[:li] + lines[li + 1:li + 3] + [lines[li]] + lines[li + 3:],
            "contract_5": lines[:li] + [lines[li].replace("contract=4", "contract=5")] + lines[li + 1:],
            "cycle_moved": lines[:ci[3]] + lines[ci[3] + 1:ci[4] + 1] + [lines[ci[3]]] + lines[ci[4] + 1:],
            "wall_changed": lines[:ci[2]] + [re.sub(r"wall_ns=\d+", "wall_ns=1", lines[ci[2]])] + lines[ci[2] + 1:],
        }
        for name, seeded in seeds.items():
            with self.subTest(seed=name):
                self.assertNotEqual(form_problems(seeded, n), [], "M1-seed: %s not seen" % name)


if __name__ == "__main__":
    unittest.main()
