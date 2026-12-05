"""T-11 step 3b (docs/evidence/T-11/plan.md Q-P5 "The snapshot"; R333 A2 "one read, two readers"; R366): the runner
reads the scenario once, checks those bytes and writes them to <out>/snap.<label>/<basename>, which simd is started
with. target/include/run_snapshot.h through tests/host/run_snapshot_host.c, and runner.c's use of it as text.

N1 a snapshot: the folder is 0700, the file 0400, its bytes are the input's, its path <out>/snap.<label>/<base>. N2
refused when anything is at snap.<label> already: a folder, a file, a link to a folder (mkdir, EEXIST), and nothing
is written there. N3 a read-back that differs is refused ("differs"). N4 run_read_head: at most MAX bytes, NUL after
them; a missing file is refused. N5 the header's includes. N6 runner.c: simd's --scenario is the snapshot's path, the
snapshot is made after the scenario's checks and before the output files, a failure exits 1, and the scenario's
bytes are freed after it. M4 N6's check fails on planted copies. Each failure message starts with its tag.
"""

import os
import re
import stat
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
HEADER = os.path.join(INCLUDE, "run_snapshot.h")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
DRIVER = os.path.join(REPO, "tests", "host", "run_snapshot_host.c")
EXE = {}
ARGV = '        char *sargv[] = { (char *)simd, "--scenario", snap, "--label", (char *)label, NULL };'
SNAP = ("    if (run_snapshot(out, label, base_name(scen), scen_text, scen_len, snap, sizeof snap, &snap_why) != 0) {\n"
        "        fprintf(stderr, \"runner: the scenario's snapshot in %s: %s (errno %d)\\n\", out, snap_why, errno);"
        "   /* T-11 */\n        free(scen_text);\n        return 1;\n    }\n    free(scen_text);\n"
        "    trace_fd = open_out(out, \"simd\", label, \"trace\");\n")


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    out = os.path.join(TMP.name, "run_snapshot_host")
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


def runner_problems(src):
    p = []
    if src.count(ARGV) != 1:
        p.append("N6: simd's argv does not name the snapshot (snap) as --scenario, once")
    if '"--scenario", (char *)scen,' in src:
        p.append("N6: simd is still started with the runner's --scenario path")
    s, f8, a = src.find(SNAP), src.find("        return usage(f8why);\n"), src.find(ARGV)
    if src.count(SNAP) != 1:
        p.append("N6: the snapshot (exit 1 on failure, then free, then the output files) is not there once")
    elif not 0 <= f8 < s < a:
        p.append("N6: the snapshot is not after the scenario's checks and before simd's start")
    return p


class TestSnapshot(unittest.TestCase):
    longMessage = False

    def drv(self, tag, *args):
        self.assertIsNotNone(EXE["exe"], "%s: the driver did not build: %s" % (tag, EXE["err"]))
        r = subprocess.run([EXE["exe"]] + list(args), capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout.strip()

    def case(self, data=b"name=t11\nticks_total=600\n"):
        d = tempfile.mkdtemp(dir=TMP.name)
        out = os.path.join(d, "out")
        os.mkdir(out)
        src = os.path.join(d, "in.scn")
        with open(src, "wb") as f:
            f.write(data)
        return out, src

    def test_n1_snapshot(self):
        data = b"name=t11\nticks_total=600\n#\x01 kept as bytes\n"
        out, src = self.case(data)
        rc, line = self.drv("N1", "snap", out, "row-1", "row.scn", src)
        path = os.path.join(out, "snap.row-1", "row.scn")
        self.assertEqual((rc, line), (0, "OK " + path), "N1: %r" % ((rc, line),))
        self.assertEqual(stat.S_IMODE(os.lstat(os.path.dirname(path)).st_mode), 0o700, "N1: the folder is not 0700")
        self.assertTrue(stat.S_ISREG(os.lstat(path).st_mode), "N1: the snapshot is not a regular file")
        self.assertEqual(stat.S_IMODE(os.lstat(path).st_mode), 0o400, "N1: the file is not 0400")
        with open(path, "rb") as f:
            self.assertEqual(f.read(), data, "N1: the snapshot's bytes differ from the input's")
        self.assertEqual(os.listdir(os.path.dirname(path)), ["row.scn"], "N1: the folder holds more than the file")

    def test_n2_refused_when_something_is_there(self):
        for kind in ("folder", "file", "link"):
            with self.subTest(kind=kind):
                out, src = self.case()
                there = os.path.join(out, "snap.row-1")
                if kind == "folder":
                    os.mkdir(there)
                elif kind == "file":
                    with open(there, "w", encoding="ascii") as f:
                        f.write("x")
                else:
                    os.mkdir(os.path.join(out, "elsewhere"))
                    os.symlink(os.path.join(out, "elsewhere"), there)
                rc, line = self.drv("N2", "snap", out, "row-1", "row.scn", src)
                self.assertEqual((rc, line), (1, "ERR mkdir errno=17"), "N2: %s: %r" % (kind, (rc, line)))
                if kind != "file":
                    self.assertEqual(os.listdir(there), [], "N2: %s: something was written there" % kind)

    def test_n3_read_back_differs(self):
        out, src = self.case()
        rc, line = self.drv("N3", "snap", out, "row-1", "row.scn", src, "flip")
        self.assertEqual((rc, line), (1, "ERR differs errno=0"), "N3: %r" % ((rc, line),))

    def test_n4_read_head(self):
        out, src = self.case(b"x" * 20000)
        self.assertEqual(self.drv("N4", "head", src, "16385"), (0, "LEN 16385 FIRST 78 NUL 1"), "N4: 20000 bytes")
        out, src = self.case(b"y" * 100)
        self.assertEqual(self.drv("N4", "head", src, "16385"), (0, "LEN 100 FIRST 79 NUL 1"), "N4: 100 bytes")
        out, src = self.case(b"")
        self.assertEqual(self.drv("N4", "head", src, "16385"), (0, "LEN 0 FIRST none NUL 1"), "N4: an empty file")
        self.assertEqual(self.drv("N4", "head", os.path.join(out, "missing"), "16385"), (1, "ERR"), "N4: missing")

    def test_n5_header_includes(self):
        inc = set(re.findall(r'(?m)^#include [<"]([^>"]+)[>"]', read(HEADER)))
        self.assertEqual(inc, {"errno.h", "fcntl.h", "stdio.h", "stdlib.h", "string.h", "sys/stat.h", "sys/types.h",
                               "unistd.h"}, "N5: the header's includes are %s" % sorted(inc))

    def test_n6_runner_uses_the_snapshot(self):
        self.assertEqual(runner_problems(read(RUNNER)), [], "N6: %s" % runner_problems(read(RUNNER)))

    def test_m4_n6_fails_on_planted_copies(self):
        src = read(RUNNER)
        planted = (src.replace(ARGV, ARGV.replace("snap,", "(char *)scen,"), 1),
                   src.replace("        return 1;\n    }\n    free(scen_text);\n    trace_fd",
                               "        return 2;\n    }\n    free(scen_text);\n    trace_fd", 1),
                   src.replace(SNAP, "    trace_fd = open_out(out, \"simd\", label, \"trace\");\n", 1))
        for i, text in enumerate(planted):
            with self.subTest(planted=i):
                self.assertNotEqual(text, src, "M4: planted copy %d changed nothing" % i)
                self.assertTrue(runner_problems(text), "M4: planted copy %d passes N6" % i)


if __name__ == "__main__":
    unittest.main()
