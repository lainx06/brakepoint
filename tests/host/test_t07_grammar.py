"""T-07 M2 (card scope 3, acceptance A2; R326 item 2; spec D6.1 (a), D7.5 (a) and the SP-02 amendment's OR4-OR8 and
OR13; R329 on Q-L2): the scenario grammar's new keys, run through simd's own parser (target/include/sim_scenario.h,
driven by tests/host/sim_host.c's `scenario` command, which prints `OK <the SCENARIO keys>` or `ERR <reason>` with
exit 2). Every boundary: each bound and one past it, each excluded priority, a lone key of each set, F6 or F7 keys in
a version-4 file, other v5 keys in a version-5 file, bad versions; and (T-07b M1, R328 item 3, R346) F8's key
f8_at_tick, 1 .. ticks_total - 1, only in a version-5 file. A refusal is exit 2 with its reason word
(docs/scenario-format.md, "Keys new in v5"); simd refuses the file before it attaches any device (simd.c: the parse
returns 2 before ChannelCreate). Each failure message starts with the test's tag."""

import os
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
SIMD = os.path.join(REPO, "target", "sim", "simd.c")
TMP = None
EXE = None

BASE = ("name=g\nticks_total=600\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=0\nlidar_latency_ticks=2\n"
        "accel_mm_s2=1000\nbrake_mm_s2=2000\n")
V5 = BASE + "contract_version=5\n"
F6 = "f6_at_tick=200\nf6_variant=a\nf6_ticks=100\n"
F7 = "f7_at_tick=200\nf7_ticks=150\nf7_priority=33\nf7_threads=2\n"
F8 = "f8_at_tick=300\n"   # T-07b M1 (R328 item 3)
# T-11b (R378 item 1): OR3's refusal of V5's own line 6 in an allowance file, as simd prints it
OR3_LINE6 = ("line 6: lidar_latency_ticks is v4-only; an allowance file gives lidar_age_min and lidar_age_max "
             "(v4_key_in_v5_file, OR3)")
TODAY = ("name=g ticks_total=600 robot_start_mm=0 person_x_mm=9000 person_appear_tick=0 lidar_latency_ticks=2 "
         "accel_mm_s2=1000 brake_mm_s2=2000 log_latency_ticks=0 f4_at_tick=none")
CONSTANTS = "robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10"


def setUpModule():
    global TMP, EXE
    TMP = tempfile.TemporaryDirectory()
    EXE = os.path.join(TMP.name, "sim_host")
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE, "-o", EXE, HOST_C],
                   check=True, capture_output=True, timeout=120)


def tearDownModule():
    TMP.cleanup()


_n = [0]


def parse(text):
    _n[0] += 1
    path = os.path.join(TMP.name, "s%d.scn" % _n[0])
    with open(path, "w", encoding="ascii", newline="") as f:
        f.write(text)
    return subprocess.run([EXE, "scenario", path], capture_output=True, text=True, timeout=30)


def sub(text, key, value):
    """text with key's line set to value (None: the line removed)."""
    out = re.sub(r"(?m)^%s=.*\n" % re.escape(key), "" if value is None else "%s=%s\n" % (key, value), text)
    assert out != text or value is not None and ("%s=%s\n" % (key, value)) in text, (key, value)
    return out


# (tag, text, None for accepted, or the reason word the refusal must name)
CASES = [
    ("v4-absent", BASE, None),
    ("v4-explicit", BASE + "contract_version=4\n", None),
    ("v5-bare", V5, None),
    ("v5-f6", V5 + F6, None),
    ("v5-f7", V5 + F7, None),
    ("v5-both", V5 + F6 + F7, None),
    ("v5-f8", V5 + F8, None),                       # T-07b M1 (R328 item 3)
    ("v5-all", V5 + F6 + F7 + F8, None),
    ("version-3", BASE + "contract_version=3\n", "bad_contract_version"),
    ("version-6", BASE + "contract_version=6\n", "bad_contract_version"),
    ("version-05", BASE + "contract_version=05\n", "bad_contract_version"),
    ("version-x", BASE + "contract_version=x\n", "bad_contract_version"),
    ("version-empty", BASE + "contract_version=\n", "bad_contract_version"),
    ("version-twice", V5 + "contract_version=5\n", "duplicate key"),
    # OR8: the F6 and F7 keys only in a version-5 file
    ("or8-f6-absent", BASE + F6, "v5_key_in_v4_file"),
    ("or8-f6-explicit4", BASE + "contract_version=4\n" + F6, "v5_key_in_v4_file"),
    ("or8-f7-absent", BASE + F7, "v5_key_in_v4_file"),
    ("or8-lone-f7-key", BASE + "f7_threads=1\n", "v5_key_in_v4_file"),
    ("or8-f8-absent", BASE + F8, "v5_key_in_v4_file"),       # T-07b M1: A4's "F8 in a v4 file"
    ("or8-f8-explicit4", BASE + "contract_version=4\n" + F8, "v5_key_in_v4_file"),
    # every other v5 key stays unknown (R326 item 2). T-07b M1 (R328 item 3, R344, R346 Q-D8): F8's key is a v5 key
    # now, so the two cases that pinned it unknown ("unknown-f8", "unknown-f8-v4") became "v5-f8" and "or8-f8-absent"
    ("unknown-other", V5 + "colour=1\n", "unknown key 'colour'"),   # R378 item 1: R326 item 2's kept guard
    # T-11b (R373 item 1, R374 item 1, R378 item 1): the allowance keys are v5 keys now, and a file that holds one is an
    # allowance file, where V5's lidar_latency_ticks (line 6) is v4-only: still refused, now by OR3 at line 6 (they were
    # "unknown-seed", "unknown-log-delay-min" and "unknown-lidar-age-max", "unknown key '<key>'", before T-11b)
    ("or3-seed", V5 + "seed=1\n", OR3_LINE6),
    ("or3-log-delay-min", V5 + "log_delay_min=0\n", OR3_LINE6),
    ("or3-lidar-age-max", V5 + "lidar_age_max=5\n", OR3_LINE6),
    # T-17 (R362 item 10): R361 item 1 makes the 2D keys known, so this file is a 2D file with no goal: still refused,
    # now as missing_goal (it was "unknown key 'robot_start_y_mm'" before T-17)
    ("unknown-2d", V5 + "robot_start_y_mm=0\n", "missing_goal"),
]
# OR6: each set all or none (a lone key, and each one key missing)
for k in ("f6_at_tick", "f6_variant", "f6_ticks"):
    CASES.append(("or6-f6-without-" + k, sub(V5 + F6, k, None), "incomplete_fault_keys"))
    CASES.append(("or6-f6-only-" + k, V5 + re.search(r"(?m)^%s=.*\n" % k, F6).group(0), "incomplete_fault_keys"))
for k in ("f7_at_tick", "f7_ticks", "f7_priority", "f7_threads"):
    CASES.append(("or6-f7-without-" + k, sub(V5 + F7, k, None), "incomplete_fault_keys"))
    CASES.append(("or6-f7-only-" + k, V5 + re.search(r"(?m)^%s=.*\n" % k, F7).group(0), "incomplete_fault_keys"))
# OR4 (F6) and OR5 (F7): every bound and one past it (ticks_total 600)
for g, word in (("f6", "f6_out_of_range"), ("f7", "f7_out_of_range")):
    S = V5 + (F6 if g == "f6" else F7)
    for at, ticks, ok in ((1, 1, True), (0, 1, False), (599, 1, True), (600, 1, False), (599, 2, False),
                          (1, 599, True), (1, 600, False), (300, 300, True), (300, 301, False), (599, "none", True),
                          (1, "none", True), (600, "none", False), (1, 0, False), (1, 601, False),
                          ("01", 1, False), ("-1", 1, False), (1, "None", False), (1, "", False)):
        t = sub(sub(S, g + "_at_tick", at), g + "_ticks", ticks)
        CASES.append(("%s-at%s-ticks%s" % (g, at, ticks), t, None if ok else word))
for v, ok in (("a", True), ("b", True), ("c", False), ("A", False), ("ab", False), ("", False), ("none", False)):
    CASES.append(("f6-variant-%s" % (v or "empty"), sub(V5 + F6, "f6_variant", v), None if ok else "f6_out_of_range"))
for p in (1, 20, 29, 31, 33, 34, 36, 39, 41, 50, 63):
    CASES.append(("f7-priority-%d" % p, sub(V5 + F7, "f7_priority", p), None))
for p in (30, 35, 40):
    CASES.append(("f7-priority-%d" % p, sub(V5 + F7, "f7_priority", p), "f7_priority_excluded"))
for p in (0, 64, 255, "033", "x"):
    CASES.append(("f7-priority-%s" % p, sub(V5 + F7, "f7_priority", p), "f7_out_of_range"))
for n, ok in ((1, True), (2, True), (0, False), (3, False), ("02", False)):
    CASES.append(("f7-threads-%s" % n, sub(V5 + F7, "f7_threads", n), None if ok else "f7_out_of_range"))
CASES.append(("f7-key-twice", V5 + F7 + "f7_priority=20\n", "duplicate key 'f7_priority'"))
CASES.append(("f6-key-twice", V5 + F6 + "f6_variant=b\n", "duplicate key 'f6_variant'"))
# T-07b M1 (R328 item 3; A4): f8_at_tick 1 .. ticks_total - 1 (600), each bound and one past it, and bad numbers
for at, ok in ((1, True), (0, False), (599, True), (600, False), (300, True), (60000, False), (60001, False),
               ("01", False), ("-1", False), ("", False), ("x", False), ("none", False), ("12345678901", False)):
    CASES.append(("f8-at%s" % (at if at != "" else "empty"), sub(V5 + F8, "f8_at_tick", at),
                  None if ok else "f8_out_of_range"))
CASES.append(("f8-key-twice", V5 + F8 + "f8_at_tick=301\n", "duplicate key 'f8_at_tick'"))


class TestGrammar(unittest.TestCase):
    def test_every_boundary(self):
        for tag, text, word in CASES:
            with self.subTest(case=tag):
                r = parse(text)
                if word is None:
                    self.assertEqual(r.returncode, 0, "A2-accept %s: %s" % (tag, r.stdout))
                    self.assertTrue(r.stdout.startswith("OK "), "A2-accept %s: %s" % (tag, r.stdout))
                else:
                    self.assertEqual(r.returncode, 2, "A2-refuse %s: exit %d %s" % (tag, r.returncode, r.stdout))
                    self.assertIn(word, r.stdout, "A2-reason %s: %s" % (tag, r.stdout))

    def test_case_count(self):
        # a listing made for this test, so the record's count comes from the cases themselves
        self.assertEqual(len({t for t, _, _ in CASES}), len(CASES), "A2-unique-tags")
        self.assertGreaterEqual(len(CASES), 100, "A2-count: %d" % len(CASES))


class TestScenarioLine(unittest.TestCase):
    """R329 on Q-L2: a version-4 file prints today's SCENARIO keys, contract_version=4 included; a version-5 file
    prints contract_version=5 and only its declared groups' keys, before the constants."""

    def keys(self, text):
        r = parse(text)
        self.assertEqual(r.returncode, 0, "Q-L2 %s" % r.stdout)
        return r.stdout.strip()[3:]

    def test_version_4(self):
        self.assertEqual(self.keys(BASE), TODAY + " " + CONSTANTS, "Q-L2-v4-absent")
        self.assertEqual(self.keys(BASE + "contract_version=4\n"), TODAY + " " + CONSTANTS, "Q-L2-v4-explicit")

    def test_version_5(self):
        self.assertEqual(self.keys(V5), TODAY + " contract_version=5 " + CONSTANTS, "Q-L2-v5-bare")
        self.assertEqual(self.keys(V5 + F6), TODAY + " contract_version=5 f6_at_tick=200 f6_variant=a f6_ticks=100 " +
                         CONSTANTS, "Q-L2-v5-f6")
        self.assertEqual(self.keys(V5 + sub(F7, "f7_ticks", "none")), TODAY + " contract_version=5 f7_at_tick=200 "
                         "f7_ticks=none f7_priority=33 f7_threads=2 " + CONSTANTS, "Q-L2-v5-f7")
        # the order is fixed whatever the file's order
        self.assertEqual(self.keys(F7 + F6 + "contract_version=5\n" + BASE),
                         TODAY + " contract_version=5 f6_at_tick=200 f6_variant=a f6_ticks=100 f7_at_tick=200 "
                         "f7_ticks=150 f7_priority=33 f7_threads=2 " + CONSTANTS, "Q-L2-v5-order")
        # T-07b M1: F8's key after F7's, only when declared
        self.assertEqual(self.keys(V5 + F8), TODAY + " contract_version=5 f8_at_tick=300 " + CONSTANTS, "Q-L2-v5-f8")
        self.assertEqual(self.keys(F8 + F7 + F6 + "contract_version=5\n" + BASE),
                         TODAY + " contract_version=5 f6_at_tick=200 f6_variant=a f6_ticks=100 f7_at_tick=200 "
                         "f7_ticks=150 f7_priority=33 f7_threads=2 f8_at_tick=300 " + CONSTANTS, "Q-L2-v5-f8-order")

    def test_the_longest_line_is_not_cut(self):
        big = ("name=" + "n" * 32 + "\nticks_total=60000\nrobot_start_mm=100000\nperson_x_mm=100000\n"
               "person_appear_tick=60000\nlidar_latency_ticks=50\naccel_mm_s2=20000\nbrake_mm_s2=20000\n"
               "log_latency_ticks=100\nf4_at_tick=59999\ncontract_version=5\nf6_at_tick=59999\nf6_variant=b\n"
               "f6_ticks=1\nf7_at_tick=59999\nf7_ticks=1\nf7_priority=63\nf7_threads=2\nf8_at_tick=59999\n")
        # T-07b M1: with F8's key the line still ends with every constant (simd's v5 buffer holds the longest part)
        self.assertTrue(self.keys(big).endswith(" f7_priority=63 f7_threads=2 f8_at_tick=59999 " + CONSTANTS),
                        "Q-L2-longest")

    def test_the_model_reads_and_writes_the_new_keys(self):
        for text in (V5 + F6, V5 + F7, V5 + F6 + F7, BASE + "contract_version=4\n", V5 + F8, V5 + F6 + F7 + F8):
            sc = sim_model.parse_scenario(text)
            self.assertEqual(self.keys(sim_model.scenario_text(sc)), self.keys(text), "Q-L2-model %r" % sorted(sc))


class TestRefusedBeforeAttach(unittest.TestCase):
    def test_simd_parses_before_it_creates_its_channel(self):
        with open(SIMD, encoding="utf-8") as f:
            code = f.read()
        i = code.index("sim_scenario_parse(buf, len, &sc, err, sizeof err) != 0")
        self.assertLess(i, code.index("ChannelCreate(SIMD_CHANNEL_FLAGS)"), "A2-before-attach")
        self.assertRegex(code[i:i + 200], r"return 2;", "A2-exit-2")


if __name__ == "__main__":
    unittest.main()
