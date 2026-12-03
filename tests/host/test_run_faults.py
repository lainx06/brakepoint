"""T-07 M2 (card scope 6, acceptance A2; R326 item 5; R329 on Q-L6): the runner refuses a row that breaks D7.2 with
exit 2 before the run. target/include/run_faults.h holds the checks; tests/host/run_faults_host.c drives them on the
host; the source test below shows target/runner/runner.c calling both before it starts anything. Before T-07 the
runner already refused a repeated --fault with exit 2, for the generic reason "unknown or repeated argument"
(runner.c's argument loop); the red record shows that reason, the green D7.2's (R329 on Q-L6). Each failure message
starts with the test's tag.

T-07b M2 (R328 item 3, R346; docs/evidence/T-07b/stop-3-design.md section (b)): rf_read_f8, F8's key read by the
runner (declared, absent, twice, unreadable, 10 digits, a v4 file, a longer key), and rf_f8_alone, D7.2's refusal of
F8 with F2 or F3 (F4 allowed); the source test shows runner.c calling both before it starts anything."""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HOST_C = os.path.join(REPO, "tests", "host", "run_faults_host.c")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
HEADER = os.path.join(INCLUDE, "run_faults.h")
TMP = None
EXE = None
ROW = ["--simd", "s", "--controller", "c", "--scenario", "x.scn", "--label", "R", "--out", "o"]
SCN = ("name=g\nticks_total=600\nrobot_start_mm=0\nperson_x_mm=0\nperson_appear_tick=none\nlidar_latency_ticks=2\n"
       "accel_mm_s2=1000\nbrake_mm_s2=2000\n")
F7 = "contract_version=5\nf7_at_tick=200\nf7_ticks=150\nf7_priority=33\nf7_threads=2\n"
F8 = "contract_version=5\nf8_at_tick=300\n"   # T-07b


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "run_faults_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, HOST_C],
                   check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


def run(*args):
    return subprocess.run([EXE] + list(args), capture_output=True, text=True, timeout=30)


def f7(text):
    path = os.path.join(TMP.name, "s.scn")
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return run("f7", path)


class TestArgv(unittest.TestCase):
    CASES = [  # (tag, the --fault part, None or the reason)
        ("none", [], None),
        ("f2", ["--fault", "F2", "--at-tick", "250"], None),
        ("f3", ["--fault", "F3", "--at-tick", "250"], None),
        ("f4", ["--fault", "F4", "--at-tick", "250"], None),
        ("f2-f3", ["--fault", "F2", "--at-tick", "250", "--fault", "F3", "--at-tick", "260"],
         "D7.2: F2 and F3 cannot share a row (both act on the controller's group)"),
        ("f3-f2", ["--fault", "F3", "--at-tick", "250", "--fault", "F2", "--at-tick", "260"],
         "D7.2: F2 and F3 cannot share a row (both act on the controller's group)"),
        ("f2-twice", ["--fault", "F2", "--at-tick", "250", "--fault", "F2", "--at-tick", "260"],
         "D7.2: fault F2 given twice"),
        ("f3-twice", ["--fault", "F3", "--at-tick", "250", "--fault", "F3", "--at-tick", "260"],
         "D7.2: fault F3 given twice"),
        ("f4-twice", ["--fault", "F4", "--at-tick", "250", "--fault", "F4", "--at-tick", "260"],
         "D7.2: fault F4 given twice"),
        ("f2-f4", ["--fault", "F2", "--at-tick", "250", "--fault", "F4", "--at-tick", "260"], None),   # the generic refusal's
        ("after-dashdash", ["--", "--fault", "F2", "--fault", "F3"], None),   # the controller's own arguments
    ]

    def test_cases(self):
        for tag, part, want in self.CASES:
            with self.subTest(case=tag):
                r = run("argv", *(ROW + part))
                if want is None:
                    self.assertEqual((r.returncode, r.stdout), (0, "OK\n"), "A2-runner-argv %s" % tag)
                else:
                    self.assertEqual((r.returncode, r.stdout), (2, "REFUSED %s\n" % want), "A2-runner-argv %s" % tag)


class TestF7Keys(unittest.TestCase):
    def test_read(self):
        for tag, text, want in (
                ("no-f7", SCN, "F7 declared=0 contract=4 at=0 ticks=0 priority=0 threads=0"),
                ("f7", SCN + F7, "F7 declared=1 contract=5 at=200 ticks=150 priority=33 threads=2"),
                ("none", SCN + F7.replace("f7_ticks=150", "f7_ticks=none"),
                 "F7 declared=1 contract=5 at=200 ticks=none priority=33 threads=2"),
                ("comment", SCN + "#f7_priority=50\n" + F7, "F7 declared=1 contract=5 at=200 ticks=150 priority=33 "
                                                            "threads=2"),
                ("order", F7 + SCN, "F7 declared=1 contract=5 at=200 ticks=150 priority=33 threads=2")):
            with self.subTest(case=tag):
                r = f7(text)
                self.assertEqual((r.returncode, r.stdout.strip()), (0, want), "A2-runner-f7 %s" % tag)

    def test_refused(self):
        for tag, text, want in (
                ("f7-twice", SCN + F7 + "f7_priority=20\n", "D7.2: F7 declared twice (f7_priority on two lines)"),
                ("at-twice", SCN + F7 + "f7_at_tick=300\n", "D7.2: F7 declared twice (f7_at_tick on two lines)"),
                ("version-twice", SCN + F7 + "contract_version=5\n", "contract_version given twice"),
                ("bad-number", SCN + F7.replace("f7_priority=33", "f7_priority=033"), "cannot read f7_priority"),
                ("zero-ticks", SCN + F7.replace("f7_ticks=150", "f7_ticks=0"), "cannot read f7_ticks"),
                ("lone", SCN + "contract_version=5\nf7_threads=2\n",
                 "F7's keys are not all four (f7_at_tick, f7_ticks, f7_priority, f7_threads)")):
            with self.subTest(case=tag):
                r = f7(text)
                self.assertEqual((r.returncode, r.stdout.strip()), (2, "REFUSED " + want), "A2-runner-f7 %s" % tag)


def f8(text, *argv):
    path = os.path.join(TMP.name, "s8.scn")
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return run("f8argv", path, *argv) if argv else run("f8", path)


class TestF8Key(unittest.TestCase):
    """T-07b M2: rf_read_f8."""

    def test_read(self):
        for tag, text, want in (
                ("no-f8", SCN, "F8 declared=0 contract=4 at=0"),
                ("v5-no-f8", SCN + "contract_version=5\n", "F8 declared=0 contract=5 at=0"),
                ("f8", SCN + F8, "F8 declared=1 contract=5 at=300"),
                ("order", F8 + SCN, "F8 declared=1 contract=5 at=300"),
                ("comment", SCN + "#f8_at_tick=5\n" + F8, "F8 declared=1 contract=5 at=300"),
                ("nine-digits", SCN + F8.replace("300", "999999999"), "F8 declared=1 contract=5 at=999999999"),
                ("with-f7", SCN + F7 + "f8_at_tick=300\n", "F8 declared=1 contract=5 at=300")):
            with self.subTest(case=tag):
                r = f8(text)
                self.assertEqual((r.returncode, r.stdout.strip()), (0, want), "A4-runner-f8 %s" % tag)

    def test_refused(self):
        for tag, text, want in (
                ("twice", SCN + F8 + "f8_at_tick=301\n", "D7.2: F8 declared twice (f8_at_tick on two lines)"),
                ("version-twice", SCN + F8 + "contract_version=5\n", "contract_version given twice"),
                ("unreadable", SCN + F8.replace("300", "3x0"), "cannot read f8_at_tick"),
                ("leading-zero", SCN + F8.replace("300", "0300"), "cannot read f8_at_tick"),
                ("ten-digits", SCN + F8.replace("300", "1234567890"), "cannot read f8_at_tick"),
                ("empty", SCN + F8.replace("300", ""), "cannot read f8_at_tick"),
                ("v4-absent", SCN + "f8_at_tick=300\n", "f8_at_tick needs contract_version=5 (OR8)"),
                ("v4-explicit", SCN + "contract_version=4\nf8_at_tick=300\n",
                 "f8_at_tick needs contract_version=5 (OR8)")):
            with self.subTest(case=tag):
                r = f8(text)
                self.assertEqual((r.returncode, r.stdout.strip()), (2, "REFUSED " + want), "A4-runner-f8 %s" % tag)

    def test_a_longer_key_is_not_f8s(self):
        r = f8(SCN + "contract_version=5\nf8_at_tick_x=300\n")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "F8 declared=0 contract=5 at=0"), "A4-runner-f8-key")


class TestF8Alone(unittest.TestCase):
    """T-07b M2: rf_f8_alone, D7.2 for F8 (R328 item 3)."""

    WHY = "D7.2: F8 cannot share a row with F2 or F3 (all three act on the controller)"

    def test_cases(self):
        for tag, text, part, want in (
                ("f8-alone", SCN + F8, [], None),
                ("f8-f2", SCN + F8, ["--fault", "F2", "--at-tick", "250"], self.WHY),
                ("f8-f3", SCN + F8, ["--fault", "F3", "--at-tick", "250"], self.WHY),
                ("f8-f4", SCN + F8, ["--fault", "F4", "--at-tick", "250"], None),
                ("f8-after-dashdash", SCN + F8, ["--", "--fault", "F2"], None),
                ("no-f8-f2", SCN, ["--fault", "F2", "--at-tick", "250"], None),
                ("no-f8-f3", SCN + "contract_version=5\n", ["--fault", "F3", "--at-tick", "250"], None)):
            with self.subTest(case=tag):
                r = f8(text, *(ROW + part))
                if want is None:
                    self.assertEqual((r.returncode, r.stdout), (0, "OK\n"), "A4-runner-f8-alone %s" % tag)
                else:
                    self.assertEqual((r.returncode, r.stdout), (2, "REFUSED %s\n" % want),
                                     "A4-runner-f8-alone %s" % tag)


class TestRunnerSource(unittest.TestCase):
    """runner.c calls both checks before it starts anything: argv's before its own argument loop, the F7 reader on
    the scenario text it hashed, before simd's start; each refusal goes through usage(), which returns 2."""

    def test_order(self):
        with open(RUNNER, encoding="utf-8") as f:
            code = re.sub(r"/\*.*?\*/", " ", f.read(), flags=re.S)
        main = code[code.index("int main(int argc, char **argv)"):]
        a = main.find("rf_argv_faults(argc, argv)")
        b = main.find("for (int i = 1; i < argc; i++)")
        c = main.find("rf_read_f7(scen_text, &f7, f7why, sizeof f7why)")
        d = main.find("start_child(")
        self.assertTrue(0 <= a < b, "A2-runner-source: rf_argv_faults before the argument loop")
        self.assertTrue(0 <= c < d, "A2-runner-source: rf_read_f7 before the first start_child")
        self.assertRegex(main[a:a + 200], r"return usage\(d72\);", "A2-runner-source: argv refusal via usage")
        self.assertRegex(main[c:c + 200], r"return usage\(f7why\);", "A2-runner-source: F7 refusal via usage")
        self.assertRegex(code, r"static int usage\(const char \*why\)\s*\{[^}]*return 2;", "A2-runner-source: exit 2")

    def test_header_holds_no_simulator_code(self):
        with open(HEADER, encoding="utf-8") as f:
            inc = set(re.findall(r'(?m)^#include [<"]([^>"]+)[>"]', f.read()))
        self.assertEqual(inc, {"stddef.h", "stdio.h", "string.h"}, "A2-runner-header: %s" % sorted(inc))


if __name__ == "__main__":
    unittest.main()
