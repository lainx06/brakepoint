"""T-11 step 3a (docs/evidence/T-11/plan.md Q-P5, "R352 E1, the launcher records"; R366): launch_list, launch_pid_of
and main's restarted-set loop moved from target/runner/runner.c into target/include/run_launch.h with no behaviour
change, so that a host test can drive them.

L1 the header holds ebb52d2's launch_list and launch_pid_of (each with its comment) byte for byte, and
   launch_restarted's loop is ebb52d2's loop with only hc.launch_records -> dir and a 4-space indent changed; its
   LAUNCH_MAX is runner.c's 64. L2 the header's includes. L3 runner.c no longer defines the two functions, includes the
   header, and calls launch_restarted once between the after-run listing and the kill loop (the lines T-07b's tests
   anchor on stay). L4 the moved code on the host through tests/host/run_launch_host.c, whose listing order is planted.
M1 L1's and L3's checks each fail on a planted copy.
Step 3b (R352 E1, R366 item 8): E1 the overflow on the host: when either listing counts more than LAUNCH_MAX (64)
records, launch_overflowed is 1 (the driver prints "O"; before step 3b the header has no such function and the driver
prints no O line); with the new record listed last, the set misses it (red on step 3a: R 0 and nothing else). E2
runner.c prints restarted_pid=overflow on the HAM and EXIT lines and exits 9 when rc is still 0. M2 E2's check fails on
planted copies.
Step 3c (R367, Q-S3b-1): in an overflow the runner signals no pid taken from a launcher record. The driver's "S" line
is the set runner.c signals (launch_signalled's count; before step 3c the whole set, as 3f96ce8's kill loop does):
every behaviour case gains it, and an overflow's is "S 0" (red on 3f96ce8: the new-first and reordered cases signal
4000 and 3064). E3 runner.c bounds its kill and confirm loops by launch_signalled, right after the overflow line, and
sets restarted_gone to 0 in an overflow before user_gone reads it; L3 keeps the call between the after-run listing
and the overflow line (the kill loop now follows launch_signalled's line, E3). M3 E3's check fails on planted copies.
Each failure message starts with its tag.
"""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HEADER = os.path.join(INCLUDE, "run_launch.h")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
DRIVER = os.path.join(REPO, "tests", "host", "run_launch_host.c")
OLD = "ebb52d2"   # the owner's commit of R366: runner.c before T-11's code
AFTER_LIST = "        nlaunch1 = launch_list(hc.launch_records, launch1, LAUNCH_MAX);\n"
CALL = "        nrestarted = launch_restarted(hc.launch_records, launch0, nlaunch0, launch1, nlaunch1, restarted);\n"
KILLED = "        restarted_killed = nrestarted > 0;\n"
OVERFLOW = "        launch_overflow = launch_overflowed(nlaunch0, nlaunch1);   /* T-11 (R352 E1) */\n"
HAM_OVER = ("        if (launch_overflow) {   /* T-11 (R352 E1) */\n"
            "            printf(\" restarted_pid=overflow restarted_killed=%d\", restarted_killed);\n"
            "        } else if (nrestarted == 0) {\n"
            "            printf(\" restarted_pid=none restarted_killed=none\");\n")
EXIT_OVER = ("        if (launch_overflow) {   /* T-11 (R352 E1) */\n"
             "            printf(\" restarted_pid=overflow restarted_gone=%d\", restarted_gone);\n"
             "        } else if (nrestarted == 0) {\n"
             "            printf(\" restarted_pid=none restarted_gone=none\");\n")
SIGNALLED = ("        nrestarted = launch_signalled(nrestarted, launch_overflow);   /* T-11 (R367): none in an overflow"
             " */\n")
LOOP_END = "            restarted_gone = restarted_gone && gone;\n        }\n"
CONFIRMED = ("        restarted_gone = restarted_gone && !launch_overflow;   /* T-11 (R367): none confirmed in an "
             "overflow */\n")
F8_USER = "        if (f8.declared) {\n            user_gone = user_gone && restarted_gone;\n"
RC9 = ("        rc = 4;\n    }\n    if (rc == 0 && launch_overflow) {   /* T-11 (R352 E1, R366 item 8): the cleanup is "
       "incomplete */\n        rc = 9;\n    }\n\nreport:\n")
EXE = {}


def setUpModule():
    global TMP, OLD_RUNNER
    TMP = tempfile.TemporaryDirectory()
    OLD_RUNNER = subprocess.run(["git", "-C", REPO, "--no-replace-objects", "show", "%s:target/runner/runner.c" % OLD],
                                check=True, capture_output=True, text=True, timeout=60).stdout
    out = os.path.join(TMP.name, "run_launch_host")
    r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", out, DRIVER],
                       capture_output=True, text=True, timeout=120)
    EXE["exe"] = out if r.returncode == 0 else None
    errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
    EXE["err"] = errs[0].replace(REPO + os.sep, "")


def tearDownModule():
    TMP.cleanup()


def read(path):
    if not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8") as f:
        return f.read()


def old_parts(old):
    """ebb52d2's two functions (each with its comment) and its restarted-set loop, as the header must hold them."""
    f1 = re.search(r"(?ms)^/\* T-07b: the pids of the launcher's records in dir.*?^static int launch_list\(.*?^}\n",
                   old)
    f2 = re.search(r"(?ms)^/\* T-07b: the pid= of the HAMLAUNCH line.*?^static pid_t launch_pid_of\(.*?^}\n", old)
    a = old.find(AFTER_LIST)
    b = old.find(KILLED, a)
    loop = old[a + len(AFTER_LIST):b]
    loop = "".join(l[4:] if l.startswith("    ") else l for l in loop.splitlines(True))
    loop = loop.replace("launch_pid_of(hc.launch_records, launch1[i])", "launch_pid_of(dir, launch1[i])")
    return f1.group(0), f2.group(0), loop


def header_problems(hdr, old):
    if hdr == "":
        return ["L1: target/include/run_launch.h is missing or empty"]
    p = []
    f1, f2, loop = old_parts(old)
    for name, part in (("launch_list", f1), ("launch_pid_of", f2)):
        if hdr.count(part) != 1:
            p.append("L1: the header does not hold ebb52d2's %s with its comment byte for byte, once" % name)
    m = re.search(r"(?ms)^static int launch_restarted\([^)]*\)\n\{\n    int nrestarted = 0;\n\n(.*?)    return "
                  r"nrestarted;\n}\n", hdr)
    if m is None or m.group(1) != loop:
        p.append("L1: launch_restarted's loop is not ebb52d2's restarted-set loop (dir for hc.launch_records)")
    if re.findall(r"(?m)^#define LAUNCH_MAX (\S+)", hdr) != ["64"]:
        p.append("L1: the header's LAUNCH_MAX is not one #define of 64")
    return p


def runner_problems(src):
    p = []
    for d in ("static int launch_list(", "static pid_t launch_pid_of(", "static int launch_restarted("):
        if d in src:
            p.append("L3: runner.c still defines %s" % d[:-1].split()[-1])
    if len(re.findall(r'(?m)^#include "run_launch\.h"$', src)) != 1:
        p.append('L3: runner.c does not include "run_launch.h" once')
    if src.count(CALL) != 1 or src.count(AFTER_LIST + CALL + OVERFLOW) != 1:
        p.append("L3: launch_restarted is not called once, between the after-run listing and the overflow line")
    if "seen = seen || launch0[j] == launch1[i];" in src:
        p.append("L3: runner.c still holds the restarted-set loop")
    if re.findall(r"(?m)^#define LAUNCH_MAX (\S+)", src) != ["64"]:
        p.append("L3: runner.c's LAUNCH_MAX is not one #define of 64 (T-07b's report test reads it)")
    return p


def e1_problems(src):
    p = []
    for name, text in (("the overflow line after launch_restarted", OVERFLOW), ("the HAM line's overflow", HAM_OVER),
                       ("EXIT's overflow", EXIT_OVER), ("exit 9 when rc is still 0, before report:", RC9)):
        if src.count(text) != 1:
            p.append("E2: runner.c lacks %s (once)" % name)
    if len(re.findall(r"\blaunch_overflow\b", src)) != 7:
        p.append("E2: launch_overflow is not declared, set once and read five times (step 3c: two more reads)")
    return p


def e3_problems(src):
    p = []
    if src.count(OVERFLOW + SIGNALLED + KILLED) != 1:
        p.append("E3: the kill loop does not follow launch_signalled's line, right after the overflow line (once)")
    if src.count(SIGNALLED) != 1 or len(re.findall(r"\blaunch_signalled\(", src)) != 1:
        p.append("E3: runner.c does not call launch_signalled once")
    if src.count(LOOP_END + CONFIRMED + F8_USER) != 1:
        p.append("E3: restarted_gone is not 0 in an overflow after the confirm loop, before user_gone reads it")
    return p


class TestMove(unittest.TestCase):
    longMessage = False

    def test_l1_moved_byte_for_byte(self):
        self.assertEqual(header_problems(read(HEADER), OLD_RUNNER), [], "L1: %s" % header_problems(read(HEADER),
                                                                                                    OLD_RUNNER))

    def test_l2_header_includes(self):
        self.assertTrue(os.path.isfile(HEADER), "L2: target/include/run_launch.h is missing")
        inc = set(re.findall(r'(?m)^#include [<"]([^>"]+)[>"]', read(HEADER)))
        self.assertEqual(inc, {"dirent.h", "stdio.h", "string.h", "sys/types.h", "run_faults.h"},
                         "L2: the header's includes are %s" % sorted(inc))

    def test_l3_runner_calls_the_header(self):
        self.assertEqual(runner_problems(read(RUNNER)), [], "L3: %s" % runner_problems(read(RUNNER)))

    def test_m1_checks_fail_on_planted_copies(self):
        hdr, src = read(HEADER), read(RUNNER)
        self.assertEqual(header_problems(hdr, OLD_RUNNER) + runner_problems(src), [],
                         "M1: the checks fail on the files themselves, so a planted copy shows nothing")
        planted = (
            ("header", hdr.replace("rf_number(s + 11, len - 15, &v) && v > 1u", "rf_number(s + 11, len - 15, &v)", 1),
             "L1: the header does not hold ebb52d2's launch_list"),
            ("header", hdr.replace("launch_pid_of(dir, launch1[i])", "launch_pid_of(dir, launch0[i])", 1),
             "L1: launch_restarted's loop"),
            ("header", hdr.replace("#define LAUNCH_MAX 64 ", "#define LAUNCH_MAX 65 ", 1),
             "L1: the header's LAUNCH_MAX"),
            ("runner", src.replace(CALL, "", 1), "L3: launch_restarted is not called once"),
            ("runner", src.replace(AFTER_LIST + CALL, CALL + AFTER_LIST, 1), "L3: launch_restarted is not called"),
            ("runner", src.replace('#include "run_launch.h"\n', "", 1), 'L3: runner.c does not include'),
        )
        for i, (kind, text, want) in enumerate(planted):
            with self.subTest(planted=i):
                self.assertNotEqual(text, hdr if kind == "header" else src, "M1: planted copy %d changed nothing" % i)
                got = header_problems(text, OLD_RUNNER) if kind == "header" else runner_problems(text)
                self.assertTrue(any(g.startswith(want) for g in got), "M1: planted copy %d: %s" % (i, got))


class TestOverflowSource(unittest.TestCase):
    longMessage = False

    def test_e2_runner_prints_overflow_and_exits_9(self):
        self.assertEqual(e1_problems(read(RUNNER)), [], "E2: %s" % e1_problems(read(RUNNER)))

    def test_m2_e2_fails_on_planted_copies(self):
        src = read(RUNNER)
        planted = (src.replace(OVERFLOW, "", 1), src.replace(HAM_OVER, HAM_OVER.replace("overflow", "many"), 1),
                   src.replace(EXIT_OVER, EXIT_OVER.replace("launch_overflow", "0"), 1),
                   src.replace("        rc = 9;\n", "        rc = 1;\n", 1))
        for i, text in enumerate(planted):
            with self.subTest(planted=i):
                self.assertNotEqual(text, src, "M2: planted copy %d changed nothing" % i)
                self.assertTrue(e1_problems(text), "M2: planted copy %d passes E2" % i)


class TestSignalledSource(unittest.TestCase):
    longMessage = False

    def test_e3_runner_signals_launch_signalled(self):
        self.assertEqual(e3_problems(read(RUNNER)), [], "E3: %s" % e3_problems(read(RUNNER)))

    def test_m3_e3_fails_on_planted_copies(self):
        src = read(RUNNER)
        planted = (src.replace(SIGNALLED, "", 1),
                   src.replace(SIGNALLED, SIGNALLED.replace("launch_overflow)", "0)"), 1),
                   src.replace(CONFIRMED, "", 1), src.replace(OVERFLOW + SIGNALLED, SIGNALLED + OVERFLOW, 1))
        for i, text in enumerate(planted):
            with self.subTest(planted=i):
                self.assertNotEqual(text, src, "M3: planted copy %d changed nothing" % i)
                self.assertTrue(e3_problems(text) or e1_problems(text), "M3: planted copy %d passes E3" % i)


class TestBehaviour(unittest.TestCase):
    longMessage = False

    def run_case(self, tag, before, after, records):
        self.assertIsNotNone(EXE["exe"], "%s: the driver did not build: %s" % (tag, EXE["err"]))
        d = tempfile.mkdtemp(dir=TMP.name)
        for name, text in records.items():
            with open(os.path.join(d, name), "w", encoding="ascii") as f:
                f.write(text)
        lists = []
        for k, names in enumerate((before, after)):
            lists.append(os.path.join(d, "list%d" % k))
            with open(lists[-1], "w", encoding="ascii") as f:
                f.write("".join(n + "\n" for n in names))
        r = subprocess.run([EXE["exe"], d, lists[0], lists[1]], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, "%s: the driver exited %d: %s" % (tag, r.returncode, r.stderr[:200]))
        return r.stdout.splitlines(), r.stderr.splitlines()

    @staticmethod
    def rec(pid, lpid=None):
        return {"ham_launch.%d.txt" % pid: "HAMLAUNCH name=ctl pid=%d tick=5\n" % (pid if lpid is None else lpid)}

    def test_l4_one_new_record(self):
        old = ["ham_launch.1100.txt", "ham_launch.1101.txt"]
        recs = {**self.rec(1100), **self.rec(1101), **self.rec(1200)}
        out, err = self.run_case("L4", old, old + ["ham_launch.1200.txt"], recs)
        self.assertEqual(out, ["N0 2", "N1 3", "R 1 1200", "O 0", "S 1 1200"], "L4: one new record: %s" % out)
        self.assertEqual(err, [], "L4: one new record: stderr %s" % err)

    def test_l4_none_new(self):
        old = ["ham_launch.1100.txt", "ham_launch.1101.txt"]
        out, err = self.run_case("L4", old, list(reversed(old)), {**self.rec(1100), **self.rec(1101)})
        self.assertEqual(out, ["N0 2", "N1 2", "R 0", "O 0", "S 0"], "L4: no new record: %s" % out)

    def test_l4_record_names_another_pid(self):
        out, err = self.run_case("L4", [], ["ham_launch.1200.txt"], self.rec(1200, 1300))
        self.assertEqual(out, ["N0 0", "N1 1", "R 1 1200", "O 0", "S 1 1200"], "L4: another pid: %s" % out)
        self.assertEqual(err, ["runner: launcher record ham_launch.1200.txt: HAMLAUNCH pid=1300"],
                         "L4: another pid: stderr %s" % err)

    def test_l4_record_without_file(self):
        out, err = self.run_case("L4", [], ["ham_launch.1200.txt"], {})
        self.assertEqual(out, ["N0 0", "N1 1", "R 1 1200", "O 0", "S 1 1200"], "L4: no file: %s" % out)
        self.assertEqual(err, ["runner: launcher record ham_launch.1200.txt: HAMLAUNCH pid=-1"],
                         "L4: no file: stderr %s" % err)

    def test_l4_names_that_are_not_records(self):
        bad = ["ham_launch.1.txt", "ham_launch.txt", "ham_launch..txt", "ham_launch.01200.txt",
               "ham_launch.1234567890.txt", "xham_launch.1300.txt", "ham_launch.1300.log", "ham_launch.1300.txt.bak",
               "ham_launch.13a0.txt", "ham_launch.-1300.txt", ".", ".."]
        out, err = self.run_case("L4", bad, bad + ["ham_launch.123456789.txt"], self.rec(123456789))
        self.assertEqual(out, ["N0 0", "N1 1", "R 1 123456789", "O 0", "S 1 123456789"],
                         "L4: names that are not records: %s" % out)

    def test_l4_count_over_the_cap(self):
        old = ["ham_launch.%d.txt" % (2000 + i) for i in range(70)]
        out, err = self.run_case("L4", old, old, {})
        self.assertEqual(out, ["N0 70", "N1 70", "R 0", "O 1", "S 0"], "L4: 70 records, none new: %s" % out)

    def overflow_case(self, before, after, records, want, what):
        out, err = self.run_case("E1", before, after, records)
        self.assertEqual(out, want, "E1: %s: got %s" % (what, out))

    def test_e1_65_earlier_new_last(self):
        old = ["ham_launch.%d.txt" % (3000 + i) for i in range(65)]
        self.overflow_case(old, old + ["ham_launch.4000.txt"], self.rec(4000),
                           ["N0 65", "N1 66", "R 0", "O 1", "S 0"],
                           "65 earlier records and one new listed last (the set misses it; overflow reported)")

    def test_e1_64_earlier_new_last(self):
        old = ["ham_launch.%d.txt" % (3000 + i) for i in range(64)]
        self.overflow_case(old, old + ["ham_launch.4000.txt"], self.rec(4000),
                           ["N0 64", "N1 65", "R 0", "O 1", "S 0"], "64 earlier records and one new listed last")

    def test_e1_63_earlier_new_last(self):
        old = ["ham_launch.%d.txt" % (3000 + i) for i in range(63)]
        self.overflow_case(old, old + ["ham_launch.4000.txt"], self.rec(4000),
                           ["N0 63", "N1 64", "R 1 4000", "O 0", "S 1 4000"],
                           "63 earlier records and one new: 64 kept, no overflow")

    def test_e1_65_earlier_new_first(self):
        old = ["ham_launch.%d.txt" % (3000 + i) for i in range(65)]
        self.overflow_case(old, ["ham_launch.4000.txt"] + old, self.rec(4000),
                           ["N0 65", "N1 66", "R 1 4000", "O 1", "S 0"],
                           "65 earlier records and one new listed first (no record pid signalled)")

    def test_e1_65_earlier_reordered_none_new(self):
        old = ["ham_launch.%d.txt" % (3000 + i) for i in range(65)]
        self.overflow_case(old, list(reversed(old)), self.rec(3064), ["N0 65", "N1 65", "R 1 3064", "O 1", "S 0"],
                           "65 earlier records listed in another order, none new (an earlier record in the set; "
                           "no record pid signalled)")


if __name__ == "__main__":
    unittest.main()
