"""T-23 A1 (NEXT 145, R431 item 4): docs/evidence/T-23/claims_check.py's root-page checks on copies of their inputs,
and the whole check (T-20's and T-22's with T-23's) on the tree itself. A copy as committed is green; each planted
change turns its own check red: the root page's bytes changed, a target not tracked, a link with a scheme, a refresh
that is not the first link, a fragment key the page does not read, a row not in the page's data, a cycle past END,
a view other than results, link words that disagree with the fragment, the page's reader changed."""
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


CK = load("t23_claims_check", os.path.join(HERE, "..", "claims_check.py"))
INPUTS = [CK.ROOT, CK.PAGE]


class Claims(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        for rel in INPUTS:
            os.makedirs(os.path.dirname(os.path.join(self.d, rel)), exist_ok=True)
            shutil.copyfile(os.path.join(REPO, rel), os.path.join(self.d, rel))
        self.tracked = set(INPUTS)

    def edit(self, rel, old, new, count=1):
        p = os.path.join(self.d, rel)
        with open(p, encoding="utf-8") as f:
            s = f.read()
        self.assertEqual(s.count(old), count, "T23-PLANT the text %r is not in %s %d time(s)" % (old, rel, count))
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(old, new))

    def run_check(self):
        out, bad = CK.check(self.d, tracked=self.tracked, with_t22=False)
        return [l for l in out if l.startswith("FAIL ")], bad

    def red(self, kind):
        fails, bad = self.run_check()
        self.assertGreater(bad, 0, "T23-RED the plant was not caught")
        self.assertTrue(any(l.startswith("FAIL " + kind) for l in fails), "T23-RED no FAIL %s line: %r" % (kind, fails))

    def test_green(self):
        fails, bad = self.run_check()
        self.assertEqual((bad, fails), (0, []))

    def test_the_tree_itself(self):
        out, bad = CK.check(REPO)
        self.assertEqual((bad, [l for l in out if l.startswith("FAIL ")]), (0, []))
        self.assertTrue(any(l.startswith("T22 T20 PASS ") for l in out), "T23-TREE T-20's check did not run")
        self.assertTrue(any(l.startswith("T22 PASS ") for l in out), "T23-TREE T-22's check did not run")
        self.assertTrue(any(l.startswith("PASS FRAGMENT ") for l in out), "T23-TREE T-23's check did not run")

    def test_main_prints_the_verdict(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = CK.main(["--root", REPO])
        self.assertIn(rc, (0, 1))
        self.assertTrue(out.getvalue().rstrip().endswith("A1=PASS" if rc == 0 else "A1=FAIL"))

    def test_root_missing(self):
        os.remove(os.path.join(self.d, CK.ROOT))
        with self.assertRaises(CK.T20.Missing):
            CK.check(self.d, tracked=self.tracked, with_t22=False)

    def test_root_bytes_changed(self):
        self.edit(CK.ROOT, "Recorded in emulation.", "Recorded in emulation (QEMU).")
        self.red("ROOT")

    def test_target_not_tracked(self):
        self.tracked.discard(CK.PAGE)
        self.red("TARGET")

    def test_link_with_a_scheme(self):
        self.edit(CK.ROOT, '<a href="evidence/T-20/hero/hero.html#row=both&amp;cycle=440">',
                  '<a href="https://example.org/evidence/T-20/hero/hero.html#row=both&amp;cycle=440">')
        self.red("TARGET")

    def test_refresh_not_the_first_link(self):
        self.edit(CK.ROOT, 'url=evidence/T-20/hero/hero.html#row=both&amp;cycle=700&amp;view=results"',
                  'url=evidence/T-20/hero/hero.html#row=both&amp;cycle=440"')
        self.red("TARGET")

    def test_key_the_page_does_not_read(self):
        self.edit(CK.ROOT, "row=both&amp;cycle=440", "row=both&amp;tick=440")
        self.red("FRAGMENT")

    def test_row_not_in_the_data(self):
        self.edit(CK.ROOT, "row=both&amp;cycle=440", "row=C9&amp;cycle=440")
        self.red("FRAGMENT")

    def test_cycle_past_end(self):
        self.edit(CK.ROOT, "cycle=700", "cycle=701", count=2)
        self.red("FRAGMENT")

    def test_view_other_than_results(self):
        self.edit(CK.ROOT, "view=results", "view=replay", count=2)
        self.red("FRAGMENT")

    def test_words_disagree(self):
        self.edit(CK.ROOT, "watch both runs from cycle 440", "watch both runs from cycle 450")
        self.red("TEXT")

    def test_words_name_nothing(self):
        self.edit(CK.ROOT, "open the results view", "open the page")
        self.red("TEXT")

    def test_reader_changed(self):
        self.edit(CK.PAGE, 'if(kv[0]==="view"&&kv[1]==="results")', 'if(kv[0]==="show"&&kv[1]==="results")')
        self.red("READER")


if __name__ == "__main__":
    unittest.main()
