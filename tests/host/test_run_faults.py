"""T-07 M2 (card scope 6, acceptance A2; R326 item 5; R329 on Q-L6): the runner refuses a row that breaks D7.2 with
exit 2 before the run. target/include/run_faults.h holds the checks; tests/host/run_faults_host.c drives them on the
host; the source test below shows target/runner/runner.c calling both before it starts anything. Before T-07 the
runner already refused a repeated --fault with exit 2, for the generic reason "unknown or repeated argument"
(runner.c's argument loop); the red record shows that reason, the green D7.2's (R329 on Q-L6). Each failure message
starts with the test's tag."""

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
