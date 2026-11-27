#!/usr/bin/env python3
# throwaway, not product code: S-02 E6 (R186, R299 Q4), host tests of the scratch scenario parser ../scratch/e6_scn.py.
"""Hermetic tests of docs/evidence/S-02/scratch/e6_scn.py: every file is built here from text; nothing else of the
repository is read, so a later card's edits cannot break them (R201). `make host-test` runs this folder (Makefile,
T-04b R136). Every assertion message starts with its tag. Shown red first on a planted fault by
../scratch/e6_redgreen.py (the parser stops refusing F2 together with F3)."""

import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
PARSER = os.path.normpath(os.path.join(HERE, "..", "scratch", "e6_scn.py"))
_spec = importlib.util.spec_from_file_location("e6_scn_under_test", PARSER)
scn = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(scn)

V4 = ("name=t-v4\nticks_total=700\nrobot_start_mm=0\nperson_x_mm=9000\nperson_appear_tick=300\n"
      "lidar_latency_ticks=2\naccel_mm_s2=1000\nbrake_mm_s2=2000\nlog_latency_ticks=8\n")
V5_EXTRA = ("seed=7\nlog_delay_min=0\nlog_delay_max=100\nlidar_age_min=0\nlidar_age_max=50\nf6_at_tick=400\n"
            "f6_variant=a\nf6_ticks=50\nf7_at_tick=200\nf7_ticks=30\nf7_priority=33\nf7_threads=1\n")
V5_BASE = ("contract_version=5\nname=t-v5\nticks_total=700\nrobot_start_mm=0\nperson_x_mm=9000\n"
           "person_appear_tick=300\nlidar_latency_ticks=2\naccel_mm_s2=1000\nbrake_mm_s2=2000\n")
HUNT = V5_BASE + V5_EXTRA
MIN = (V5_BASE + "seed=7\nlog_delay_min=0\nlog_delay_max=0\nlidar_age_min=2\nlidar_age_max=2\n"
       "f6_at_tick=400\nf6_variant=a\nf6_ticks=50\nf7_at_tick=200\nf7_ticks=30\nf7_priority=33\nf7_threads=1\n"
       "log_delay=5:50\n")


def padded(text, target):
    need, out = target - len(text), []
    while need > 0:
        take = min(121, need)
        if 0 < need - take < 2:
            take = need - 2
        out.append("#" + "x" * (take - 2) + "\n")
        need -= take
    data = (text + "".join(out)).encode("ascii")
    assert len(data) == target
    return data


class E6Scn(unittest.TestCase):
    longMessage = False

    def ok(self, tag, text, arms=()):
        data = text if isinstance(text, bytes) else text.encode("ascii")
        try:
            parsed = scn.parse(data)
            return parsed, scn.check_row(parsed, list(arms))
        except scn.Refused as e:
            self.fail("%s: refused, expected accepted: %s" % (tag, e))

    def refused(self, tag, text, reason, arms=()):
        data = text if isinstance(text, bytes) else text.encode("ascii")
        try:
            parsed = scn.parse(data)
            scn.check_row(parsed, list(arms))
        except scn.Refused as e:
            self.assertEqual(e.reason, reason, "%s: refused as %s, expected %s" % (tag, e.reason, reason))
            return e
        self.fail("%s: accepted, expected refused as %s" % (tag, reason))

    # accepted forms
    def test_v4_file(self):
        p, row = self.ok("E6T-V4", V4)
        self.assertEqual(p["version"], 4, "E6T-V4: version %r" % p["version"])
        self.assertEqual(row, ["F1", "F5"], "E6T-V4: faults %r" % row)

    def test_v4_optional_keys_absent(self):
        p, row = self.ok("E6T-V4OPT", V4.replace("log_latency_ticks=8\n", ""))
        self.assertEqual((p["keys"]["log_latency_ticks"], p["keys"]["f4_at_tick"]), (0, None),
                         "E6T-V4OPT: defaults %r" % ((p["keys"]["log_latency_ticks"], p["keys"]["f4_at_tick"]),))
        self.assertEqual(row, ["F1"], "E6T-V4OPT: faults %r" % row)

    def test_explicit_version_4(self):
        p, _row = self.ok("E6T-CV4", "contract_version=4\n" + V4)
        self.assertEqual(p["version"], 4, "E6T-CV4: version %r" % p["version"])

    def test_hunt_file(self):
        p, row = self.ok("E6T-HUNT", HUNT)
        self.assertEqual(p["version"], 5, "E6T-HUNT: version %r" % p["version"])
        self.assertEqual(row, ["F1", "F5", "F6", "F7"], "E6T-HUNT: faults %r" % row)
        self.assertEqual(p["keys"]["seed"], 7, "E6T-HUNT: seed %r" % p["keys"].get("seed"))
        self.assertEqual(p["lidar_latency_role"], "open", "E6T-HUNT: lidar role %r" % p["lidar_latency_role"])

    def test_min_file(self):
        p, row = self.ok("E6T-MIN", MIN)
        self.assertEqual(p["log_delay"], [(5, 50)], "E6T-MIN: overrides %r" % p["log_delay"])
        self.assertEqual(row, ["F1", "F5", "F6", "F7"], "E6T-MIN: faults %r" % row)

    def test_f5_from_override_only(self):
        text = MIN.replace("log_delay=5:50\n", "log_delay=5:0\n")
        _p, row = self.ok("E6T-F5NONE", text)
        self.assertNotIn("F5", row, "E6T-F5NONE: F5 with every delay 0: %r" % row)

    def test_repeatable_keys(self):
        p, _row = self.ok("E6T-REPEAT", HUNT + "log_delay=1:8\nlog_delay=2:9\nlidar_age=0:0\nlidar_age=10:3\n")
        self.assertEqual(p["log_delay"], [(1, 8), (2, 9)], "E6T-REPEAT: log_delay %r" % p["log_delay"])
        self.assertEqual(p["lidar_age"], [(0, 0), (10, 3)], "E6T-REPEAT: lidar_age %r" % p["lidar_age"])

    def test_override_file_order_kept(self):
        p, _row = self.ok("E6T-ORDER", HUNT + "log_delay=9:1\nlog_delay=2:3\n")
        self.assertEqual(p["log_delay"], [(9, 1), (2, 3)], "E6T-ORDER: %r" % p["log_delay"])

    def test_comments_and_empty_lines(self):
        self.ok("E6T-COMMENT", "# a comment with spaces\n\n" + HUNT + "\n# end\n")

    def test_row_with_one_arm(self):
        for arm in ("F2", "F3"):
            with self.subTest(arm=arm):
                _p, row = self.ok("E6T-ARM1", HUNT, [(arm, "250")])
                self.assertEqual(row[-1], arm, "E6T-ARM1: %s not last in %r" % (arm, row))

    # refusals
    def test_f2_with_f3(self):
        self.refused("E6T-F2F3", HUNT, "f2_with_f3", [("F2", "250"), ("F3", "250")])
        self.refused("E6T-F2F3", V4, "f2_with_f3", [("F3", "100"), ("F2", "300")])

    def test_arm_repeated(self):
        self.refused("E6T-ARMREP", HUNT, "fault_repeated", [("F2", "250"), ("F2", "300")])

    def test_arm_not_armable(self):
        self.refused("E6T-ARMKIND", HUNT, "not_armable", [("F6", "250")])

    def test_arm_tick(self):
        for at in ("0", "700", "01", "x"):
            with self.subTest(at=at):
                self.refused("E6T-ARMTICK", HUNT, "bad_arm_tick", [("F2", at)])

    def test_duplicate_key(self):
        for line in ("seed=1\n", "name=again\n", "f7_priority=40\n", "contract_version=5\n"):
            with self.subTest(line=line):
                self.refused("E6T-DUP", HUNT + line, "duplicate_key")

    def test_v5_key_without_version(self):
        for line in ("seed=1\n", "log_delay_min=0\nlog_delay_max=0\n", "lidar_age_min=0\nlidar_age_max=0\n",
                     "log_delay=1:8\n", "lidar_age=3:2\n", "f6_at_tick=10\nf6_variant=a\nf6_ticks=none\n",
                     "f7_at_tick=10\nf7_ticks=5\nf7_priority=33\nf7_threads=1\n", "robot_start_y_mm=0\n",
                     "obstacle=1,1,2,2\n"):
            for head in ("", "contract_version=4\n"):
                with self.subTest(line=line, head=head):
                    self.refused("E6T-V5ONLY", head + V4 + line, "v5_key_without_contract_version")

    def test_2d_keys_not_modelled(self):
        for line in ("robot_heading_mdeg=0\n", "goal=1,1,2,2\n", "obstacle=1,1,2,2\n"):
            with self.subTest(line=line):
                self.refused("E6T-2D", HUNT + line, "2d_key_not_modelled")

    def test_256_overrides_accepted(self):
        for kind, fmt in (("log_delay", "log_delay=%d:8\n"), ("lidar_age", "lidar_age=%d:2\n")):
            with self.subTest(kind=kind):
                p, _row = self.ok("E6T-OVR256", HUNT + "".join(fmt % i for i in range(1, 257)))
                self.assertEqual(len(p[kind]), 256, "E6T-OVR256: %s lines %d" % (kind, len(p[kind])))

    def test_257th_override_refused(self):
        for kind, fmt in (("log_delay", "log_delay=%d:8\n"), ("lidar_age", "lidar_age=%d:2\n")):
            with self.subTest(kind=kind):
                text = HUNT + "".join(fmt % i for i in range(1, 258))
                e = self.refused("E6T-OVR257", text, "too_many_overrides")
                self.assertEqual(e.line, HUNT.count("\n") + 257, "E6T-OVR257: refused at line %r" % e.line)

    def test_two_kinds_256_each(self):
        text = (HUNT + "".join("log_delay=%d:8\n" % i for i in range(1, 257))
                + "".join("lidar_age=%d:2\n" % i for i in range(1, 257)))
        self.ok("E6T-OVRKINDS", text)

    def test_v5_size_limit(self):
        self.ok("E6T-SIZE16384", padded(HUNT, 16384))
        self.refused("E6T-SIZE16385", padded(HUNT, 16385), "file_too_long")

    def test_v4_size_limit(self):
        self.ok("E6T-SIZE4096", padded(V4, 4096))
        self.refused("E6T-SIZE4097", padded(V4, 4097), "file_too_long")

    def test_line_length(self):
        self.ok("E6T-LINE120", HUNT + "#" + "x" * 119 + "\n")
        self.refused("E6T-LINE121", HUNT + "#" + "x" * 120 + "\n", "line_too_long")

    def test_byte_rules(self):
        self.refused("E6T-CR", HUNT.replace("\n", "\r\n", 1), "cr")
        self.refused("E6T-FINALNL", HUNT[:-1], "no_final_newline")
        self.refused("E6T-ASCII", HUNT.encode("ascii") + b"#\xc3\xa9\n", "not_ascii")

    def test_malformed_lines(self):
        for line in ("seed = 1\n", "seed=1 \n", "seed\t=1\n", "Seed=1\n", "=1\n", "seed\n"):
            with self.subTest(line=line):
                self.refused("E6T-MALFORMED", HUNT + line, "malformed_line")

    def test_unknown_key(self):
        self.refused("E6T-UNKNOWN", HUNT + "f8_at_tick=10\n", "unknown_key")

    def test_missing_key(self):
        for key in scn.V4_REQUIRED:
            with self.subTest(key=key):
                text = "".join(l for l in HUNT.splitlines(True) if not l.startswith(key + "="))
                self.refused("E6T-MISSING", text, "missing_key")

    def test_numbers(self):
        for line in ("seed=01\n", "seed=+1\n", "seed=-1\n", "seed=1000000000\n", "seed=1x\n", "seed=\n"):
            with self.subTest(line=line):
                self.refused("E6T-NUMBER", HUNT.replace("seed=7\n", line), "bad_number")

    def test_ranges(self):
        cases = (("log_delay_max=100\n", "log_delay_max=101\n"), ("lidar_age_max=50\n", "lidar_age_max=51\n"),
                 ("f6_at_tick=400\n", "f6_at_tick=0\n"), ("f6_at_tick=400\n", "f6_at_tick=700\n"),
                 ("f7_priority=33\n", "f7_priority=256\n"), ("f7_threads=1\n", "f7_threads=0\n"),
                 ("f7_ticks=30\n", "f7_ticks=701\n"), ("f6_ticks=50\n", "f6_ticks=701\n"),
                 ("ticks_total=700\n", "ticks_total=60001\n"))
        for old, new in cases:
            with self.subTest(new=new):
                self.refused("E6T-RANGE", HUNT.replace(old, new), "out_of_range")
        for line in ("log_delay=0:8\n", "log_delay=1:101\n", "lidar_age=701:2\n", "lidar_age=1:51\n"):
            with self.subTest(line=line):
                self.refused("E6T-RANGE", HUNT + line, "out_of_range")

    def test_f6_ticks_none(self):
        p, _row = self.ok("E6T-F6NONE", HUNT.replace("f6_ticks=50\n", "f6_ticks=none\n"))
        self.assertIsNone(p["keys"]["f6_ticks"], "E6T-F6NONE: %r" % p["keys"]["f6_ticks"])

    def test_f6_variant(self):
        self.ok("E6T-F6VAR", HUNT.replace("f6_variant=a\n", "f6_variant=b\n"))
        self.refused("E6T-F6VAR", HUNT.replace("f6_variant=a\n", "f6_variant=c\n"), "bad_value")

    def test_bad_override(self):
        for line in ("log_delay=8\n", "log_delay=1:2:3\n", "lidar_age=:2\n", "log_delay=1,8\n"):
            with self.subTest(line=line):
                self.refused("E6T-BADOVR", HUNT + line, "bad_override")

    def test_duplicate_override(self):
        self.refused("E6T-DUPOVR", HUNT + "log_delay=3:8\nlog_delay=3:9\n", "duplicate_override")
        self.refused("E6T-DUPOVR", HUNT + "lidar_age=3:8\nlidar_age=3:9\n", "duplicate_override")

    def test_bounds(self):
        self.refused("E6T-BOUNDS", HUNT.replace("log_delay_min=0\n", "log_delay_min=60\n").replace(
            "log_delay_max=100\n", "log_delay_max=59\n"), "bounds_reversed")
        self.refused("E6T-BOUNDS", HUNT.replace("lidar_age_max=50\n", ""), "unpaired_bound")

    def test_log_latency_with_log_delay(self):
        self.refused("E6T-LOGLAT", HUNT + "log_latency_ticks=8\n", "log_latency_with_log_delay")
        no_bounds = HUNT.replace("log_delay_min=0\n", "").replace("log_delay_max=100\n", "")
        self.refused("E6T-LOGLAT", no_bounds + "log_latency_ticks=8\nlog_delay=1:3\n", "log_latency_with_log_delay")
        self.ok("E6T-LOGLAT", no_bounds + "log_latency_ticks=8\n")

    def test_incomplete_fault_keys(self):
        for key in scn.F6_KEYS + scn.F7_KEYS:
            with self.subTest(key=key):
                text = "".join(l for l in HUNT.splitlines(True) if not l.startswith(key + "="))
                self.refused("E6T-FKEYS", text, "incomplete_fault_keys")

    def test_bad_version(self):
        self.refused("E6T-CVBAD", HUNT.replace("contract_version=5\n", "contract_version=6\n"),
                     "bad_contract_version")

    def test_bad_name_and_multiple(self):
        self.refused("E6T-NAME", HUNT.replace("name=t-v5\n", "name=T_v5\n"), "bad_name")
        self.refused("E6T-MULT10", HUNT.replace("accel_mm_s2=1000\n", "accel_mm_s2=1005\n"), "not_multiple_of_10")

    def test_open_rules_listed(self):
        ids = [r[0] for r in scn.OPEN_RULES]
        self.assertEqual(len(ids), len(set(ids)), "E6T-OPENRULES: repeated ids %r" % ids)
        for rid, where, choice, need in scn.OPEN_RULES:
            self.assertRegex(where, r"^docs/spec-v1\.md:\d+$", "E6T-OPENRULES: %s place %r" % (rid, where))
            self.assertTrue(choice and need, "E6T-OPENRULES: %s has no choice or need" % rid)


if __name__ == "__main__":
    unittest.main()
