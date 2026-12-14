"""T-23 A2 (NEXT 145, R431 item 4): docs/evidence/T-23/words_check.py's own checks on copies of its files, and the
whole check (T-20's and T-22's with T-23's) on the tree itself. A copy as committed is green; a barred word in the root
page or in the card's own text, and a timing number in the root page with no "in emulation", each turn their check
red; a listed file that is missing stops the check."""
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


WK = load("t23_words_check", os.path.join(HERE, "..", "words_check.py"))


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
        self.assertEqual(s.count(old), 1, "T23-PLANT the text %r is not in %s once" % (old, rel))
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(old, new, 1))

    def red(self, kind):
        out, bad, hits = WK.check(self.d, with_t22=False)
        fails = [l for l in out if l.startswith("FAIL ")]
        self.assertGreater(bad, 0, "T23-RED the plant was not caught")
        self.assertTrue(any(l.startswith("FAIL " + kind) for l in fails), "T23-RED no FAIL %s line: %r" % (kind, fails))
        return hits

    def test_green(self):
        out, bad, hits = WK.check(self.d, with_t22=False)
        self.assertEqual((bad, hits, [l for l in out if l.startswith("FAIL ")]), (0, 0, []))

    def test_the_tree_itself(self):
        out, bad, hits = WK.check(REPO)
        self.assertEqual((bad, hits, [l for l in out if l.startswith("FAIL ")]), (0, 0, []))
        self.assertTrue(any(l.startswith("T22 T20 PASS ") for l in out), "T23-TREE T-20's check did not run")
        self.assertTrue(any(l.startswith("T22 PASS ") for l in out), "T23-TREE T-22's check did not run")

    def test_main_prints_the_verdict(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = WK.main(["--root", REPO])
        self.assertIn(rc, (0, 1))
        self.assertTrue(out.getvalue().rstrip().endswith("A2=PASS" if rc == 0 else "A2=FAIL"))

    def test_word_in_the_root_page(self):
        w = WK.W.WORDS[3]
        self.edit(WK.ROOT, "Recorded in emulation.", "Recorded in emulation, %s." % w)
        self.assertEqual(self.red("WORDS"), 1)

    def test_word_in_the_stop(self):
        w = WK.W.WORDS[2].upper()
        self.edit(WK.E + "stop-144.md", "## Questions\n", "## Questions\nA %s answer.\n" % w)
        self.assertEqual(self.red("WORDS"), 1)

    def test_timing_without_emulation(self):
        self.edit(WK.ROOT, "Recorded in emulation.</p>", "Recorded in emulation.</p>\n\n<p>The write took 79 ms.</p>")
        self.red("TIMING")

    def test_timing_with_emulation(self):
        self.edit(WK.ROOT, "Recorded in emulation.</p>",
                  "Recorded in emulation.</p>\n\n<p>The write took 79 ms, in emulation.</p>")
        out, bad, hits = WK.check(self.d, with_t22=False)
        self.assertEqual((bad, [l for l in out if l.startswith("FAIL ")]), (0, []))

    def test_listed_file_missing(self):
        os.remove(os.path.join(self.d, WK.E + "stop-144.md"))
        with self.assertRaises(WK.W.Missing):
            WK.check(self.d, with_t22=False)

    def test_files_are_the_cards(self):
        for rel in WK.FILES:
            self.assertTrue(rel.startswith(WK.E) or rel == WK.ROOT, "T23-LIST %s" % rel)
            if rel not in WK.OPTIONAL:
                self.assertTrue(os.path.isfile(os.path.join(REPO, rel)), "T23-LIST %s is missing" % rel)


if __name__ == "__main__":
    unittest.main()
