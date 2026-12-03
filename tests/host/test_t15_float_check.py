"""T-15 A7 (R351; R354 item 2, option (a)): tests/host/sim_model.py uses integers only outside its two test-input
generators, random_case and random_log_writes, which stay byte for byte as at 2ac2596.

Runs docs/evidence/T-15/float_check.py on the model (A7=PASS: no finding; the bodies compared with git's 2ac2596
copy) and with --planted (PLANTED=PASS: each planted kind found, the model unplanted clean), each in a child with an
environment of PATH and HOME only (the script's git read refuses GIT_* names). Each failure message starts with its
tag (CLAUDE.md, T-04c)."""

import os
import subprocess
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", ".."))
SCRIPT = os.path.join(REPO, "docs", "evidence", "T-15", "float_check.py")


def run(*args):
    env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/")}
    p = subprocess.run([sys.executable, "-I", "-B", SCRIPT] + list(args), capture_output=True, env=env, timeout=300,
                       stdin=subprocess.DEVNULL, cwd=REPO)
    out = p.stdout.decode("utf-8", "replace")
    return p.returncode, out.rstrip("\n").split("\n")[-1], out


class FloatCheck(unittest.TestCase):
    longMessage = False

    def test_a7_the_model_passes(self):
        rc, last, out = run()
        self.assertEqual((rc, last.split(" ", 1)[0]), (0, "A7=PASS"),
                         "A7-model: float_check.py exit %d, last line %r" % (rc, last))

    def test_a7_each_planted_kind_is_found(self):
        rc, last, out = run("--planted")
        bad = [l for l in out.split("\n") if l.startswith("PLANTED ") and not l.endswith("; AS-EXPECTED")]
        self.assertEqual((rc, last.split(" ", 1)[0], bad), (0, "PLANTED=PASS", []),
                         "A7-planted: exit %d, last line %r, not as expected %r" % (rc, last, bad[:3]))
        self.assertEqual(sum(1 for l in out.split("\n") if l.startswith("PLANTED ")), 12,
                         "A7-planted: not 12 PLANTED lines (the model and 11 copies)")


if __name__ == "__main__":
    unittest.main()
