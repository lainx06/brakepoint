"""T-22 A1 (NEXT 143): docs/evidence/T-22/claims_check.py's own checks on copies of their inputs, and the whole check
(T-20's with T-22's) on the tree itself. A copy as committed is green; each planted change turns its own check red: the
image line gone, a caption with no "in emulation", the card's line changed, a github.io link to an untracked file, a
non-empty .nojekyll, the System Profiler row without the new page, a quoted record text changed, a changed trace file,
a screenshot reading not marked, a heading naming an untracked screenshot, a derived number changed, a loose number, a
record's line changed under a claim."""
import contextlib
import importlib.util
import io
import os
import re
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


CK = load("t22_claims_check", os.path.join(HERE, "..", "claims_check.py"))
SHOTS = ["docs/evidence/T-20/profiler/profiler-f1-C7-summary.png", "docs/evidence/T-20/profiler/profiler-f1-C7-timeline.png",
         "docs/evidence/T-20/profiler/profiler-f1-C7-selection.png"]


def inputs():
    files = {"README.md", CK.IMG, CK.PAGE, CK.NOJEKYLL, CK.T04D, CK.PROF, CK.KEV, CK.CARD, CK.CC, CK.C7, CK.TICK[0]}
    files |= {c[0] for c in CK.DOC_CLAIMS}
    with open(os.path.join(REPO, CK.PROF), encoding="utf-8") as f:
        files |= {m.group(1) for m in CK.CITE.finditer(f.read())}
    return sorted(files)


class Claims(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        for rel in inputs():
            os.makedirs(os.path.dirname(os.path.join(self.d, rel)), exist_ok=True)
            shutil.copyfile(os.path.join(REPO, rel), os.path.join(self.d, rel))
        self.tracked = set(inputs()) | set(SHOTS)

    def edit(self, rel, old, new):
        p = os.path.join(self.d, rel)
        with open(p, encoding="utf-8") as f:
            s = f.read()
        self.assertEqual(s.count(old), 1, "T22-PLANT the text %r is not in %s once" % (old, rel))
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(old, new, 1))

    def run_check(self):
        out, bad = CK.check(self.d, tracked=self.tracked, with_t20=False)
        return [l for l in out if l.startswith("FAIL ")], bad

    def red(self, kind):
        fails, bad = self.run_check()
        self.assertGreater(bad, 0, "T22-RED the plant was not caught")
        self.assertTrue(any(l.startswith("FAIL " + kind) for l in fails), "T22-RED no FAIL %s line: %r" % (kind, fails))

    def test_green(self):
        fails, bad = self.run_check()
        self.assertEqual((bad, fails), (0, []))

    def test_the_tree_itself(self):
        out, bad = CK.check(REPO)
        self.assertEqual((bad, [l for l in out if l.startswith("FAIL ")]), (0, []))
        self.assertTrue(any(l.startswith("T20 PASS ") for l in out), "T22-TREE T-20's check did not run")

    def test_main_prints_the_verdict(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = CK.main(["--root", REPO])
        self.assertIn(rc, (0, 1))
        self.assertTrue(out.getvalue().rstrip().endswith("A1=PASS" if rc == 0 else "A1=FAIL"))

    def test_image_line_gone(self):
        p = os.path.join(self.d, "README.md")
        with open(p, encoding="utf-8") as f:
            s = f.read()
        m = re.search(r"\n\[!\[[^\n]*\n", s)
        self.assertIsNotNone(m, "T22-PLANT no image line")
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(m.group(0), "\n", 1))
        self.red("IMAGE")

    def test_caption_not_in_emulation(self):
        self.edit("README.md", "Recorded in emulation (QEMU, TCG).*", "Recorded (QEMU, TCG).*")
        self.red("IMAGE")

    def test_card_line_changed(self):
        self.edit("README.md", "nothing to install: https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html",
                  "nothing to install: https://lainx06.github.io/brakepoint/evidence/T-20/hero/index.html")
        self.red("IMAGE")
        self.red("LINK")

    def test_link_to_untracked_file(self):
        self.edit("README.md", "**The replay:**", "See https://lainx06.github.io/brakepoint/img/none.png too.\n\n"
                  "**The replay:**")
        self.red("LINK")

    def test_nojekyll_not_empty(self):
        with open(os.path.join(self.d, CK.NOJEKYLL), "w", encoding="utf-8") as f:
            f.write("x\n")
        self.red("NOJEKYLL")

    def test_row_without_the_new_page(self):
        self.edit("README.md", "; `docs/evidence/T-20/system-profiler-f1.md` |", " |")
        self.red("ROW")

    def test_quoted_record_text(self):
        self.edit(CK.PROF, "`last kept event 7392.497 ms after it`", "`last kept event 7392.498 ms after it`")
        self.red("QUOTE")

    def test_trace_file_changed(self):
        with open(os.path.join(self.d, CK.KEV), "ab") as f:
            f.write(b"\0")
        self.red("FILE")

    def test_reading_not_marked(self):
        self.edit(CK.PROF, "| \"160,715\" (owner's screenshot) |", "| 160,715 |")
        self.red("NUMBER")
        self.red("SHOT the card's reading '160,715'")

    def test_heading_names_an_untracked_screenshot(self):
        self.edit(CK.PROF, "## Summary (`docs/evidence/T-20/profiler/profiler-f1-C7-summary.png`)",
                  "## Summary (`docs/evidence/T-20/profiler/profiler-f1-C7-other.png`)")
        self.red("SHOT")

    def test_derived_number(self):
        self.edit(CK.PROF, "that is 8 ticks, 80 ms of simulated", "that is 8 ticks, 90 ms of simulated")
        self.red("CLAIM")
        self.red("NUMBER")

    def test_loose_number(self):
        self.edit(CK.PROF, "## The number\n", "## The number\nThe trace has 3 parts.\n")
        self.red("NUMBER")

    def test_record_changed_under_a_claim(self):
        self.edit(CK.CC, "waits from tick 506 to tick 514 in the kernel trace",
                  "waits from tick 506 to tick 515 in the kernel trace")
        self.red("CLAIM")
        self.red("QUOTE")


if __name__ == "__main__":
    unittest.main()
