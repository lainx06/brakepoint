"""P-01c scope 9 (R250): handoff.sh's card ids take one or two capital letters before the dash (C8).

Red on 1887d2d's loop files: `SP-01` is refused ("not an ID like P-01 or T-04b"). Green: SP-01, ST-01, S-02, P-01 and
T-04b are accepted; ABC-01, S-1 and other forms are still refused.
"""

import os
import unittest

from p01ckit import mirror_scratch


class C8CardIds(unittest.TestCase):
    def setUp(self):
        self.s = mirror_scratch("c8-cards", {"README.md": "r\n", "docs/evidence/SP-01/plan.md": "P01C_SP_PLAN\n",
                                             "notes/n.md": "P01C_NOTE\n"})
        self.hdir = os.path.join(self.s.mirror, "_handoff")

    def test_c8_a_two_letter_card_from_its_path(self):
        r = self.s.run("handoff.sh", "--no-sync", "docs/evidence/SP-01/plan.md")
        self.assertEqual(r.returncode, 0, "C8 SP-01: refused:\n" + r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.hdir, "SP-01-plan.md")), "C8 SP-01: no _handoff/SP-01-plan.md")

    def test_c8_card_option_forms(self):
        for card in ("ST-01", "S-02", "P-01", "T-04b", "SP-01"):
            with self.subTest(card):
                r = self.s.run("handoff.sh", "--no-sync", "--card", card, "notes/n.md")
                self.assertEqual(r.returncode, 0, "C8 %s: refused:\n%s" % (card, r.stderr))
                self.assertTrue(os.path.isfile(os.path.join(self.hdir, card + "-n.md")), "C8 %s: no copy" % card)
        for card in ("ABC-01", "S-1", "sp-01", "SP01", "SP-1", "SP-01-x", "-01"):
            with self.subTest(card):
                r = self.s.run("handoff.sh", "--no-sync", "--card", card, "notes/n.md")
                self.assertEqual(r.returncode, 2, "C8 %s: accepted (exit %d)" % (card, r.returncode))
                self.assertFalse(os.path.exists(os.path.join(self.hdir, card + "-n.md")), "C8 %s: copied" % card)


if __name__ == "__main__":
    unittest.main()
