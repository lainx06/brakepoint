"""T-13a step 6 (R416 item 1): after T-12c's swap commit, the checker brakepoint runs is the swapped checker/, the
frozen one; checker8/ is gone from the tree."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import t13a_common as C  # noqa: E402


class Checker(unittest.TestCase):
    longMessage = False

    def test_the_swapped_checker(self):
        bp = C.module()
        self.assertEqual(bp.CHECKER, "checker/check.py", "P1: brakepoint runs %r, not checker/check.py" % bp.CHECKER)
        self.assertTrue(os.path.isfile(os.path.join(C.REPO, bp.CHECKER)), "P1: %s is not in the tree" % bp.CHECKER)
        self.assertFalse(os.path.exists(os.path.join(C.REPO, "checker8", "check.py")),
                         "P1: checker8/check.py is still in the tree")


if __name__ == "__main__":
    unittest.main()
