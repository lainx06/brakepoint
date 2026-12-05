"""T-11 step 3c (R367 as amended by R368; docs/evidence/T-11/stop-3c.md option (b)): the runner's RUN line ends
` prefix=<the folder of SIM_CTL_PATH>` on a contract-5 run only; a contract-4 run's runner section stays byte for byte
(R346 Q-D3, which tests/host/test_t07b_runner_report.py checks on seven rows and which this test does not change).

P1 rf_dev_folder (target/include/run_faults.h) through tests/host/run_prefix_host.c: the folder of SIM_CTL_PATH is
SIM_DEV_PREFIX (R367's host test), and the function refuses a path with no folder or a buffer too small, writing
nothing past the buffer. P2 the report: test_t07b_runner_report's own harness (its functions imported, not edited) with
run_prefix set to /dev/sim on its plain row prints that row's recorded bytes with only ` prefix=/dev/sim` added at the
end of RUN. P3 runner.c: run_prefix is declared empty, set from SIM_CTL_PATH by rf_dev_folder only when the scenario's
contract_version is 5, right after rf_read_f7 and before anything starts, and printed at RUN's end only when set. M6
P3's check fails on planted copies. Each failure message starts with its tag.
"""

import os
import subprocess
import tempfile
import unittest

import test_t07b_runner_report as qd3

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
DRIVER = os.path.join(REPO, "tests", "host", "run_prefix_host.c")
EXE = {}
DECL = '    char run_prefix[64] = "";         /* T-11 (R367, R368): RUN\'s prefix, set on a contract-5 run only */\n'
F7_END = "        return usage(f7why);\n    }\n"
SET = ("    if (f7.contract == 5u && rf_dev_folder(SIM_CTL_PATH, run_prefix, sizeof run_prefix) != 0) {   "
       "/* T-11 (R368) */\n        fprintf(stderr, \"runner: no folder in %s for RUN's prefix\\n\", SIM_CTL_PATH);\n"
       "        free(scen_text);\n        return 1;\n    }\n")
F8_READ = "    if (rf_read_f8(scen_text, &f8, f8why, sizeof f8why) != 0) {"
F7_READ = "    if (rf_read_f7(scen_text, &f7, f7why, sizeof f7why) != 0) {"
PRINT = ("    printf(\" args=%d\", nargs);\n"
         "    if (run_prefix[0] != '\\0') {   /* T-11 (R367, R368): a contract-5 run only */\n"
         "        printf(\" prefix=%s\", run_prefix);\n    }\n    printf(\"\\n\");\n")
SET_LINE = "    if (argc > 2) {\n        strcpy(run_prefix, argv[2]);\n    }\n"
WHICH = "    const char *which = argc > 1 ? argv[1] : \"\";\n"


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    out = os.path.join(TMP.name, "run_prefix_host")
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", out, DRIVER],
                       capture_output=True, text=True, timeout=120)
    EXE["exe"] = out if r.returncode == 0 else None
    errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
    EXE["err"] = errs[0].replace(REPO + os.sep, "")


def tearDownModule():
    TMP.cleanup()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def runner_problems(src):
    p = []
    if src.count(DECL) != 1:
        p.append("P3: run_prefix is not declared empty, once")
    if src.count(F7_END + SET + F8_READ) != 1:
        p.append("P3: run_prefix is not set from SIM_CTL_PATH on a contract-5 run, right after rf_read_f7 (once)")
    if src.count(PRINT) != 1:
        p.append("P3: RUN does not end with the prefix field when it is set, once")
    if src.count("run_prefix") != 5:
        p.append("P3: run_prefix is named %d times (declared, set, and read twice: 5)" % src.count("run_prefix"))
    return p


class TestRunPrefix(unittest.TestCase):
    longMessage = False

    def drv(self, *args):
        self.assertIsNotNone(EXE["exe"], "P1: the driver did not build: %s" % EXE["err"])
        r = subprocess.run([EXE["exe"]] + list(args), capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout.splitlines()

    def test_p1_folder(self):
        rc, lines = self.drv()
        self.assertEqual(rc, 0, "P1: the driver exited %d" % rc)
        self.assertEqual(len(lines), 2, "P1: %s" % lines)
        self.assertEqual(lines[0], "CTL 0 " + lines[1][4:], "P1: the folder of SIM_CTL_PATH is not SIM_DEV_PREFIX: %s"
                         % lines)
        self.assertEqual(lines[1], "DEV /dev/sim", "P1: SIM_DEV_PREFIX: %s" % lines[1])
        for path, size, want in (("/dev/sim/ctl", "9", "0 /dev/sim tail=0"), ("/dev/sim/ctl", "8", "-1 - tail=0"),
                                 ("ctl", "64", "-1 - tail=0"), ("/ctl", "64", "-1 - tail=0"),
                                 ("/a/b/", "64", "0 /a/b tail=0"), ("/a/b", "1", "-1 - tail=0")):
            with self.subTest(path=path, size=size):
                self.assertEqual(self.drv(path, size), (0, [want]), "P1: %s in %s bytes" % (path, size))

    def test_p2_report_adds_only_the_field(self):
        base = qd3.read_base()
        src = read(RUNNER)
        text = qd3.harness(src, False)
        self.assertEqual(text.count(WHICH), 1, "P2: test_t07b_runner_report's harness has changed")
        c = os.path.join(TMP.name, "p2.c")
        exe = os.path.join(TMP.name, "p2")
        with open(c, "w", encoding="utf-8") as f:
            f.write(text.replace(WHICH, WHICH + SET_LINE, 1))
        r = subprocess.run(["gcc", "-std=gnu11", "-w", "-I", INCLUDE, "-o", exe, c], capture_output=True, text=True,
                           timeout=120)
        errs = [l for l in r.stderr.splitlines() if " error: " in l] or ["?"]
        self.assertEqual(r.returncode, 0, "P2: the harness did not build: %s" % errs[0].replace(TMP.name, "<tmp>"))
        got = subprocess.run([exe, "plain", "/dev/sim"], capture_output=True, text=True, timeout=30).stdout
        want = base["plain"].split("\n")
        self.assertTrue(want[1].startswith("RUN ") and want[1].endswith(" args=0"),
                        "P2: the record's RUN: %s" % want[1])
        want[1] += " prefix=/dev/sim"
        self.assertEqual(got, "\n".join(want), "P2: the plain row with run_prefix set differs from its record by more "
                         "than RUN's field")
        plain = subprocess.run([exe, "plain"], capture_output=True, text=True, timeout=30).stdout
        self.assertEqual(plain, base["plain"], "P2: the plain row without run_prefix differs from its record")

    def test_p3_runner_source(self):
        self.assertEqual(runner_problems(read(RUNNER)), [], "P3: %s" % runner_problems(read(RUNNER)))

    def test_m6_p3_fails_on_planted_copies(self):
        src = read(RUNNER)
        self.assertEqual(runner_problems(src), [], "M6: P3 fails on runner.c itself, so a planted copy shows nothing")
        planted = (src.replace("    if (f7.contract == 5u && rf_dev_folder(", "    if (rf_dev_folder(", 1),
                   src.replace(F7_END + SET, F7_END, 1).replace(F7_READ, SET + F7_READ, 1),
                   src.replace("    if (run_prefix[0] != '\\0') {", "    if (1) {", 1),
                   src.replace(DECL, DECL.replace('""', '"/dev/sim"'), 1),
                   src.replace(PRINT, PRINT + "    strcpy(run_prefix, \"/dev/sim\");\n", 1))
        for i, text in enumerate(planted):
            with self.subTest(planted=i):
                self.assertNotEqual(text, src, "M6: planted copy %d changed nothing" % i)
                self.assertTrue(runner_problems(text), "M6: planted copy %d passes P3" % i)


if __name__ == "__main__":
    unittest.main()
