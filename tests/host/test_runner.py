"""R19: the host test runner fails on an empty test set, on a failing test and on a broken test module."""

import os
import subprocess
import sys
import tempfile
import unittest

RUNNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "run.py")


def run_in(files):
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(text)
        p = subprocess.run([sys.executable, "-I", RUNNER, d], capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout + p.stderr


class TestRunner(unittest.TestCase):
    def test_empty_dir_fails(self):
        rc, out = run_in({})
        self.assertEqual(rc, 1, out)
        self.assertIn("no tests found", out)

    def test_dir_with_only_non_test_files_fails(self):
        rc, out = run_in({"helper.py": "X = 1\n"})
        self.assertEqual(rc, 1, out)

    def test_passing_test_passes(self):
        rc, out = run_in({"test_ok.py": "import unittest\nclass T(unittest.TestCase):\n"
                                        "    def test_a(self):\n        self.assertTrue(True)\n"})
        self.assertEqual(rc, 0, out)
        self.assertIn("host-test: PASS (1 tests", out)

    def test_failing_test_fails(self):
        rc, out = run_in({"test_bad.py": "import unittest\nclass T(unittest.TestCase):\n"
                                         "    def test_a(self):\n        self.fail('x')\n"})
        self.assertEqual(rc, 1, out)

    def test_import_error_fails(self):
        rc, out = run_in({"test_broken.py": "import no_such_module_here\n"})
        self.assertEqual(rc, 1, out)


if __name__ == "__main__":
    unittest.main()
