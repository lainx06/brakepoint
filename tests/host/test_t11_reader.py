"""T-11 step 3b (docs/evidence/T-11/plan.md Q-P5 "Same reason"; R333 A1, R352 B1-B4; R366): the runner's reading of a
scenario (tests/host/run_reader_host.c, as runner.c reads it before anything starts) against simd's
(tests/host/sim_host.c's `scenario` mode, sim_scenario_parse) on files that each break one rule of the plan's table
(F1-F13, K1-K14, T1), on R352's B1-B4 and R333 A1's files (built from their descriptions in
docs/evidence/T-07b/triage-T-07b-r1r2.md and docs/evidence/T-07/triage-T-07-r2.md; no attack file is committed), and on
valid files.

R1 every table file: both refuse with the same reason. R2 valid files: both accept. R3 a file whose only fault is in a
key the runner reads by name only: the runner accepts, simd refuses (simd does so before it attaches a device). R4
rf_key_names is sim_key_names, and the two key enums name the same keys in the same order. R5 runner.c reads the
scenario once (16385 bytes), hashes those bytes, runs rf_scenario_check before rf_read_f7 and refuses through usage()
with "scenario refused: " and the reason (exit 2). M3 R5's check fails on planted copies. Each failure message starts
with its tag. Before step 3b the driver runs only rf_read_f7 and rf_read_f8, as the runner did.
"""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
INCLUDE = os.path.join(REPO, "target", "include")
RUNNER = os.path.join(REPO, "target", "runner", "runner.c")
EXE = {}

B4 = ("name=t11\nticks_total=600\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\nlidar_latency_ticks=2\n"
      "accel_mm_s2=1000\nbrake_mm_s2=2000\n")
B5 = B4 + "contract_version=5\n"
F6 = "f6_at_tick=100\nf6_variant=a\nf6_ticks=50\n"
F7 = "f7_at_tick=100\nf7_ticks=50\nf7_priority=20\nf7_threads=1\n"
F8 = "f8_at_tick=300\n"
D2 = "robot_start_y_mm=0\nrobot_heading_mdeg=0\nperson_y_mm=0\ngoal=20000,0,21000,1000\n"


def pad(text, size):
    """text with comment lines added before its last line until it is size bytes (each line at most 120 bytes)."""
    head, last = text[:-1].rsplit("\n", 1)
    head, last = head + "\n", last + "\n"
    need = size - len(text)
    lines = []
    while need > 0:
        n = min(need, 121)
        lines.append("#" + "x" * (n - 2) + "\n" if n >= 2 else "\n")
        need -= len(lines[-1])
    out = head + "".join(lines) + last
    assert len(out) == size, (len(out), size)
    return out


# (tag, rule, file bytes): each breaks one rule of the plan's table; both readers must refuse with one reason
TABLE = (
    ("F1", "empty", b""),
    ("F2", "v4 4097 bytes", pad(B4, 4097).encode()),
    ("F2", "v5 16385 bytes", pad(B5, 16385).encode()),
    ("F2", "v4 4097 bytes, contract_version=5 in a comment", pad(B4 + "#contract_version=5\n", 4097).encode()),
    ("F3", "no final newline", B4[:-1].encode()),
    ("F4", "carriage return", B4.replace("name=t11\n", "name=t11\r\n").encode()),
    ("F5", "NUL", (B4 + "#a\x00b\n").encode()),
    ("F5", "0x7f", (B4 + "#\x7f\n").encode()),
    ("F5", "0x80", B4.encode() + b"#\x80\n"),
    ("F6", "121 characters", (B4 + "#" + "x" * 120 + "\n").encode()),
    ("F7", "a space", (B5 + F7.replace("f7_ticks=50", "f7_ticks= 50")).encode()),
    ("F8", "not key=value", (B4 + "garbage\n").encode()),
    ("F9", "unknown key after the F7 set (R333 A1)", (B5 + F7 + "f7_extra=1\n").encode()),
    ("F10", "name twice", (B4 + "name=again\n").encode()),
    ("F10", "an F7 key twice", (B5 + F7 + "f7_priority=21\n").encode()),
    ("F10", "contract_version twice", (B5 + "contract_version=5\n").encode()),
    ("F11", "no brake_mm_s2", B4.replace("brake_mm_s2=2000\n", "").encode()),
    ("F12", "contract_version=6", (B4 + "contract_version=6\n").encode()),
    ("F13", "an F6 key in v4", (B4 + F6).encode()),
    ("F13", "an F7 key in v4", (B4 + F7).encode()),
    ("F13", "F8 in v4", (B4 + F8).encode()),
    ("F13", "a 2D key in v4", (B4 + "robot_start_y_mm=0\n").encode()),
    ("K1", "f6_at_tick=0", (B5 + F6.replace("f6_at_tick=100", "f6_at_tick=0")).encode()),
    ("K2", "f6_variant=c", (B5 + F6.replace("f6_variant=a", "f6_variant=c")).encode()),
    ("K3", "f6_ticks=0", (B5 + F6.replace("f6_ticks=50", "f6_ticks=0")).encode()),
    ("K4", "F6 past ticks_total", (B5 + F6.replace("f6_at_tick=100", "f6_at_tick=590")).encode()),
    ("K5", "F6 without f6_ticks", (B5 + F6.replace("f6_ticks=50\n", "")).encode()),
    ("K6", "f7_at_tick=0", (B5 + F7.replace("f7_at_tick=100", "f7_at_tick=0")).encode()),
    ("K7", "f7_ticks=0", (B5 + F7.replace("f7_ticks=50", "f7_ticks=0")).encode()),
    ("K8", "f7_priority=64", (B5 + F7.replace("f7_priority=20", "f7_priority=64")).encode()),
    ("K9", "f7_priority=35 (R333 A1)", (B5 + F7.replace("f7_priority=20", "f7_priority=35")).encode()),
    ("K10", "f7_threads=3", (B5 + F7.replace("f7_threads=1", "f7_threads=3")).encode()),
    ("K11", "F7 past ticks_total", (B5 + F7.replace("f7_ticks=50", "f7_ticks=600")).encode()),
    ("K12", "F7 without f7_threads", (B5 + F7.replace("f7_threads=1\n", "")).encode()),
    ("K13", "f8_at_tick=0 (B4)", (B5 + "f8_at_tick=0\n").encode()),
    ("K14", "f8_at_tick=ticks_total (B4)", (B5 + "f8_at_tick=600\n").encode()),
    ("K14", "f8_at_tick=1234567890", (B5 + "f8_at_tick=1234567890\n").encode()),
    ("T1", "ticks_total=x", B4.replace("ticks_total=600", "ticks_total=x").encode()),
    ("T1", "ticks_total=0600", B4.replace("ticks_total=600", "ticks_total=0600").encode()),
    ("B1", "a NUL byte in an F8 file (R352 B1)", (B5 + F8).encode().replace(b"name=t11", b"name=t\x0011")),
    ("B2", "an F8 file of 16385 bytes (R352 B2; 4097 is valid in v5, D7.4)", pad(B5 + F8, 16385).encode()),
    ("B3", "an F8 file without its final newline (R352 B3)", (B5 + F8)[:-1].encode()),
    ("A1", "a NUL line after the F7 set (R333 A1)", (B5 + F7 + "\x00\n").encode()),
    ("D1.7", "a 2D file without goal", (B5 + D2.replace("goal=20000,0,21000,1000\n", "")).encode()),
)
VALID = (
    ("v4", B4), ("v5", B5), ("v5 F6", B5 + F6), ("v5 F6 none", B5 + F6.replace("f6_ticks=50", "f6_ticks=none")),
    ("v5 F7", B5 + F7), ("v5 F8", B5 + F8), ("v5 2D", B5 + D2), ("v4 4096 bytes", pad(B4, 4096)),
    ("v5 4097 bytes with F7 (R333 A1's size, now valid: D7.4)", pad(B5 + F7, 4097)), ("v5 16384 bytes", pad(B5, 16384)),
    ("comments, empty lines and an obstacle",
     B5 + "# c\n\n" + D2 + "obstacle=30000,30000,31000,30000,31000,31000,30000,31000\n"),
)
SIMD_ONLY = (
    ("a name of 33 characters", B4.replace("name=t11", "name=" + "n" * 33)),
    ("person_appear_tick after ticks_total", B4.replace("person_appear_tick=0", "person_appear_tick=700")),
    ("f4_at_tick at ticks_total", B4 + "f4_at_tick=600\n"),
    ("accel_mm_s2=x", B4.replace("accel_mm_s2=1000", "accel_mm_s2=x")),
    ("a malformed goal", B5 + D2.replace("goal=20000,0,21000,1000", "goal=20000,0")),
    ("robot_heading_mdeg=x", B5 + D2.replace("robot_heading_mdeg=0", "robot_heading_mdeg=x")),
)
READ = ("    scen_text = run_read_head(scen, RF_SCENARIO_V5_MAX_BYTES + 1u, &scen_len);   /* T-11 (R333 A2): one "
        "read */\n")
HASH = "    sim_sha256_hex(scen_text, scen_len, scen_sha);\n"
CHECK = ("    if (rf_scenario_check(scen_text, scen_len, scen_why, sizeof scen_why) != 0) {   /* T-11: simd's "
         "rules and reasons */\n        char refused[300];\n\n"
         "        snprintf(refused, sizeof refused, \"scenario refused: %s\", scen_why);\n"
         "        free(scen_text);\n        return usage(refused);\n    }\n")


def setUpModule():
    global TMP
    TMP = tempfile.TemporaryDirectory()
    for name, src in (("runner", os.path.join(REPO, "tests", "host", "run_reader_host.c")),
                      ("simd", os.path.join(REPO, "tests", "host", "sim_host.c"))):
        out = os.path.join(TMP.name, name)
        r = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", out, src],
                           capture_output=True, text=True, timeout=120)
        EXE[name] = out if r.returncode == 0 else None
        errs = [l for l in r.stderr.splitlines() if " error: " in l] or r.stderr.strip().splitlines() or ["?"]
        EXE[name + "_err"] = errs[0].replace(REPO + os.sep, "")


def tearDownModule():
    TMP.cleanup()


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def both(tag, data):
    """(the runner's line, simd's line) for one file's bytes: "OK" or "ERR <reason>"."""
    for k in ("runner", "simd"):
        if EXE[k] is None:
            raise AssertionError("%s: the %s driver did not build: %s" % (tag, k, EXE[k + "_err"]))
    fd, path = tempfile.mkstemp(dir=TMP.name, suffix=".scn")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    out = []
    for k, argv in (("runner", [EXE["runner"], path]), ("simd", [EXE["simd"], "scenario", path])):
        r = subprocess.run(argv, capture_output=True, timeout=60)
        text = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()
        line = text[0] if text else "(no output, exit %d)" % r.returncode
        out.append("OK" if line.startswith("OK") else line)
    return out[0], out[1]


def runner_problems(src):
    p = []
    a, h, c, f7 = src.find(READ), src.find(HASH), src.find(CHECK), src.find("    if (rf_read_f7(scen_text, &f7")
    if src.count(READ) != 1 or src.count(HASH) != 1 or src.count(CHECK) != 1:
        p.append("R5: runner.c does not read the scenario once (16385 bytes), hash those bytes and check them once")
    elif not 0 <= a < h < c < f7:
        p.append("R5: the read, the hash, rf_scenario_check and rf_read_f7 are not in that order")
    if "hash_file(scen," in src:
        p.append("R5: runner.c still reads the scenario with hash_file")
    return p


class TestSameReason(unittest.TestCase):
    longMessage = False

    def test_r1_each_rule_same_reason(self):
        for tag, rule, data in TABLE:
            with self.subTest(rule=tag + " " + rule):
                run, sim = both("R1", data)
                self.assertTrue(sim.startswith("ERR "), "R1: %s %s: simd accepts it (%s): the file is wrong" %
                                (tag, rule, sim))
                self.assertEqual(run, sim, "R1: %s %s: runner %r, simd %r" % (tag, rule, run, sim))

    def test_r2_valid_files_accepted(self):
        for name, text in VALID:
            with self.subTest(file=name):
                run, sim = both("R2", text.encode())
                self.assertEqual((run, sim), ("OK", "OK"), "R2: %s: runner %r, simd %r" % (name, run, sim))

    def test_r3_left_to_simd(self):
        for name, text in SIMD_ONLY:
            with self.subTest(file=name):
                run, sim = both("R3", text.encode())
                self.assertEqual(run, "OK", "R3: %s: the runner refuses it: %r" % (name, run))
                self.assertTrue(sim.startswith("ERR "), "R3: %s: simd accepts it: %r" % (name, sim))

    def test_r4_key_lists(self):
        rf, sim = read(os.path.join(INCLUDE, "run_faults.h")), read(os.path.join(INCLUDE, "sim_scenario.h"))

        def names(text, var):
            m = re.search(r"%s\[[A-Z_]+\] = \{(.*?)\};" % var, text, re.S)
            return re.findall(r'"([^"]+)"', m.group(1)) if m else None

        def keys(text, prefix):
            m = re.search(r"enum \w+ \{(.*?)\};", text[text.find("enum " + ("rf_key" if prefix == "RF" else
                                                                             "sim_key")):], re.S)
            return re.findall(r"\b%s_K_(\w+)" % prefix, m.group(1)) if m else None

        self.assertIsNotNone(names(rf, "rf_key_names"), "R4: run_faults.h has no rf_key_names")
        self.assertEqual(names(rf, "rf_key_names"), names(sim, "sim_key_names"), "R4: the key names differ")
        self.assertEqual(keys(rf, "RF"), keys(sim, "SIM"), "R4: the key enums differ")

    def test_r5_runner_reads_once_and_checks_first(self):
        self.assertEqual(runner_problems(read(RUNNER)), [], "R5: %s" % runner_problems(read(RUNNER)))

    def test_m3_r5_fails_on_planted_copies(self):
        src = read(RUNNER)
        planted = (src.replace(CHECK, "", 1), src.replace(HASH, "", 1),
                   src.replace(CHECK, "", 1).replace("        return usage(f8why);\n    }\n",
                                                     "        return usage(f8why);\n    }\n" + CHECK, 1),
                   src.replace("RF_SCENARIO_V5_MAX_BYTES + 1u, &scen_len)", "RF_SCENARIO_V5_MAX_BYTES, &scen_len)", 1))
        for i, text in enumerate(planted):
            with self.subTest(planted=i):
                self.assertNotEqual(text, src, "M3: planted copy %d changed nothing" % i)
                self.assertTrue(runner_problems(text), "M3: planted copy %d passes R5" % i)


if __name__ == "__main__":
    unittest.main()
