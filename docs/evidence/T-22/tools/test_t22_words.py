"""T-22 A2 (NEXT 143): docs/evidence/T-22/words_check.py's own checks on copies of its files, and the whole check
(T-20's with T-22's) on the tree itself. The copy as committed is green; each plant turns its own check red: a barred
word in the System Profiler page, one in the plan, a timing number in a unit with no "in emulation", a listed file
missing. The planted words are taken from T-20's own list, never spelled here."""
import contextlib
import importlib.util
import io
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


WK = load("t22_words_check", os.path.join(HERE, "..", "words_check.py"))


class Words(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        for rel in WK.FILES:
            if not os.path.exists(os.path.join(REPO, rel)):
                continue
            os.makedirs(os.path.dirname(os.path.join(self.d, rel)), exist_ok=True)
            shutil.copyfile(os.path.join(REPO, rel), os.path.join(self.d, rel))

    def edit(self, rel, old, new):
        p = os.path.join(self.d, rel)
        with open(p, encoding="utf-8") as f:
            s = f.read()
        self.assertEqual(s.count(old), 1, "T22-PLANT the text %r is not in %s once" % (old, rel))
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(old, new, 1))

    def red(self, kind):
        out, bad, hits = WK.check(self.d, with_t20=False)
        fails = [l for l in out if l.startswith("FAIL ")]
        self.assertGreater(bad, 0, "T22-RED the plant was not caught")
        self.assertTrue(any(l.startswith("FAIL " + kind) for l in fails), "T22-RED no FAIL %s line: %r" % (kind, fails))
        return hits

    def test_green(self):
        out, bad, hits = WK.check(self.d, with_t20=False)
        self.assertEqual((bad, hits, [l for l in out if l.startswith("FAIL ")]), (0, 0, []))

    def test_the_tree_itself(self):
        out, bad, hits = WK.check(REPO)
        self.assertEqual((bad, hits, [l for l in out if l.startswith("FAIL ")]), (0, 0, []))
        self.assertTrue(any(l.startswith("T20 PASS ") for l in out), "T22-TREE T-20's check did not run")

    def test_main_prints_the_verdict(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = WK.main(["--root", REPO])
        self.assertIn(rc, (0, 1))
        self.assertTrue(out.getvalue().rstrip().endswith("A2=PASS" if rc == 0 else "A2=FAIL"))

    def test_word_in_the_page(self):
        w = WK.W.WORDS[3]
        self.edit(WK.TIMED[0], "## The number\n", "## The number\nThe owner's copy is %s.\n" % w)
        self.assertEqual(self.red("WORDS"), 1)

    def test_word_in_the_plan(self):
        w = WK.W.WORDS[2].upper()
        self.edit(WK.E + "plan-143.md", "## Plan\n", "## Plan\nA %s plan.\n" % w)
        self.assertEqual(self.red("WORDS"), 1)

    def test_timing_without_emulation(self):
        self.edit(WK.TIMED[0], "## The number\n", "## The number\nThe write took 79 ms.\n\n")
        self.red("TIMING")

    def test_listed_file_missing(self):
        os.remove(os.path.join(self.d, WK.E + "plan-143.md"))
        with self.assertRaises(WK.W.Missing):
            WK.check(self.d, with_t20=False)

    def test_files_are_the_cards(self):
        """Every listed file but the report (written at the close) exists in the tree, under T-22's folder or the
        System Profiler page."""
        for rel in WK.FILES:
            self.assertTrue(rel.startswith(WK.E) or rel in WK.TIMED, "T22-LIST %s" % rel)
            if rel not in WK.OPTIONAL:
                self.assertTrue(os.path.isfile(os.path.join(REPO, rel)), "T22-LIST %s is missing" % rel)


if __name__ == "__main__":
    unittest.main()
