"""P-01c scope 10 (R260): P01c-L1 (coproc), P01c-L2 (an unquoted here-document's body) and the table of R260 (c), every
row of p01c_s10_rows.ROWS REFUSED and every control passing (`run-block.sh --check-only`; nothing runs).

Red on 1887d2d's loop files and on 63dc40d's for the rows those miss (coproc, here-document bodies); the other rows were
refused already and stay refused (the table, s10-table.md, shows each row on both and after).
"""

import unittest

from p01c_s10_rows import CONTROLS, ROWS
from p01ckit import Lab


class C11Table(unittest.TestCase):
    def setUp(self):
        self.lab = Lab("c11-table")
        self.lab.file("attack/x.sh", "#!/bin/bash\necho P01C_X_RAN\n", 0o755)
        self.n = 0

    def check(self, body):
        self.n += 1
        return self.lab.run("--check-only", self.lab.block(body, name="t%03d.sh" % self.n))

    def test_c11_every_row_is_refused(self):
        for rid, section, place, body, why in ROWS:
            with self.subTest(rid):
                r = self.check(body)
                msg = "C11 %s (%s, %s): accepted, must be refused\n-- body:\n%s\n-- output:\n%s" % (
                    rid, section, place, body, r.stdout + r.stderr)
                self.assertEqual(r.returncode, 1, msg)
                self.assertIn("blockcheck: REFUSED", r.stdout, msg)
                self.assertIn(why, r.stdout.split("blockcheck: REFUSED")[0], msg)
                self.assertNotIn("cannot read the shell text", r.stdout, "C11 %s: refused as unreadable, not for the "
                                 "source:\n%s" % (rid, r.stdout))

    def test_c11_every_control_passes(self):
        for rid, section, place, body in CONTROLS:
            with self.subTest(rid):
                r = self.check(body)
                self.assertEqual(r.returncode, 0, "C11 %s (%s, %s): refused, must pass\n-- body:\n%s\n-- output:\n%s"
                                 % (rid, section, place, body, r.stdout + r.stderr))


if __name__ == "__main__":
    unittest.main()
