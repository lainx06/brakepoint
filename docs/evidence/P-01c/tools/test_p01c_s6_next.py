"""P-01c scope 6 (C1, R247): next.sh's daily cap survives a clock moved back (C6).

Red on 1887d2d's loop files: after 12 prints a day for 18 days, a clock set back to the first day prints a 13th
instruction on it (the 200-record window has dropped that day's records; Codex's 217-print revisit). Green: a print
whose time is earlier than the latest recorded print is refused, naming both times, and the state file stays bounded.
"""

import os
import time
import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from p01ckit import mirror_scratch


def at(y, mo, d, h, mi):
    return str(int(datetime(y, mo, d, h, mi, tzinfo=ZoneInfo("America/New_York")).timestamp()))


class C6ClockBack(unittest.TestCase):
    def setUp(self):
        self.s = mirror_scratch("c6-next")
        os.makedirs(os.path.join(self.s.mirror, "_lead"))
        self.state = os.path.join(self.s.home, ".crashlab-loop-state")

    def next_at(self, n, now):
        self.s.write(os.path.join(self.s.mirror, "_lead", "NEXT.md"),
                     "number: %d\ndate: 2026-11-01\nP01C_INSTRUCTION_%d\n" % (n, n))
        return self.s.run("next.sh", env=dict(self.s.env, CRASHLAB_LOOP_TEST="1", CRASHLAB_LOOP_NOW=now))

    def test_c6_codex_revisit_is_refused(self):
        n = 0
        for day in range(18):                                  # 2026-11-01 .. 2026-11-18
            for k in range(12):
                n += 1
                r = self.next_at(n, at(2026, 11, 1 + day, 8, 2 * k))
                self.assertEqual(r.returncode, 0, "C6: print %d (day %d) refused: %s" % (n, day, r.stderr))
            if day == 0:
                r = self.next_at(n + 1, at(2026, 11, 1, 20, 0))
                self.assertEqual(r.returncode, 1, "C6: a 13th print on 2026-11-01 was printed")
        self.assertEqual(n, 216)
        r = self.next_at(217, at(2026, 11, 1, 12, 0))
        out = r.stdout + r.stderr
        self.assertNotIn("P01C_INSTRUCTION_217", r.stdout, "C6: number 217 was printed on 2026-11-01 again:\n" + out)
        self.assertEqual(r.returncode, 1, "C6: exit %d:\n%s" % (r.returncode, out))
        self.assertIn("earlier than the latest print", r.stderr, "C6: not refused for the clock:\n" + out)
        clock = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(at(2026, 11, 1, 12, 0))))
        self.assertIn(clock, r.stderr, "C6: the refusal does not name the clock's time %s:\n%s" % (clock, out))
        self.assertIn("2026-11-18T", r.stderr, "C6: the refusal does not name the latest print:\n" + out)
        with open(self.state) as f:
            lines = f.read().splitlines()
        self.assertLessEqual(len(lines), 203, "C6: the state file has %d lines" % len(lines))

    def test_c6_the_same_second_and_later_are_accepted(self):
        now = at(2026, 11, 2, 9, 0)
        self.assertEqual(self.next_at(1, now).returncode, 0)
        r = self.next_at(2, now)
        self.assertEqual(r.returncode, 0, "C6: a print in the same second as the latest was refused: " + r.stderr)
        r = self.next_at(3, at(2026, 11, 3, 9, 0))
        self.assertEqual(r.returncode, 0, "C6: a later print was refused: " + r.stderr)

    def test_c6_a_malformed_print_record_is_refused(self):
        self.s.write(self.state, "next_last=4\nnext_sha256=x\nnext_print=2026-11-02 4 not-a-time\n")
        r = self.next_at(5, at(2026, 11, 2, 9, 0))
        self.assertEqual(r.returncode, 1, "C6: a state file with a malformed next_print line was used:\n" + r.stdout)
        self.assertNotIn("P01C_INSTRUCTION_5", r.stdout)


if __name__ == "__main__":
    unittest.main()
