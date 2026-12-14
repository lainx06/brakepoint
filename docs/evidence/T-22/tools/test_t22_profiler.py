"""T-22 scope 3 (NEXT 143): the committed record docs/evidence/T-22/profiler-numbers.txt is what
docs/evidence/T-22/profiler_numbers.py prints from the committed trace records now, line for line; its text line is
the filter record's filtered text, by sha256."""
import contextlib
import importlib.util
import io
import os
import re
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PN = load("t22_profiler_numbers", os.path.join(HERE, "..", "profiler_numbers.py"))
RECORD = os.path.join(REPO, "docs", "evidence", "T-22", "profiler-numbers.txt")


class Profiler(unittest.TestCase):
    longMessage = False

    def test_record_equals_a_fresh_run(self):
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)          # lines() changes to the repository's root
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = PN.main()
        with open(RECORD, encoding="utf-8") as f:
            rec = f.read()
        self.assertEqual(rc, 0)
        self.assertTrue(len(rec) > 0, "T22-PN the record is empty")
        self.assertEqual(out.getvalue(), rec, "T22-PN the record differs from a fresh run")

    def test_text_is_the_filter_records(self):
        with open(RECORD, encoding="utf-8") as f:
            first = f.readline()
        with open(os.path.join(REPO, PN.FILTER), encoding="utf-8") as f:
            filt = f.read()
        m = re.search(r"sha256 ([0-9a-f]{64})", first)
        self.assertIsNotNone(m, "T22-PN no sha256 on the record's first line")
        self.assertIn("filtered_text_sha256=%s " % m.group(1), filt)


if __name__ == "__main__":
    unittest.main()
