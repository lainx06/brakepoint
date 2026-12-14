"""T-20 A1 (NEXT 140): docs/evidence/T-20/claims_check.py on copies of its inputs, and on the tree itself. A copy as
committed is green, and so is the tree (its index's files tracked, by git ls-files); each planted change
turns its own check red: a wrong number, a report-card cell, a number no claim covers, a changed example line, a
line out of a copied table, a placeholder, a fault-table count, an index row whose record text is not on its line."""
import contextlib
import io
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.dirname(HERE))
import claims_check as CC  # noqa: E402



def inputs():
    files = {"README.md", "docs/voice-lines.md", "docs/evidence/T-13a/commands.md", CC.F1 + "matrix.md"}
    files |= {c[2] for c in CC.CLAIMS}
    files |= {CC.CMD + n for n in os.listdir(os.path.join(REPO, CC.CMD))}
    idx = os.path.join(REPO, "docs/evidence-index.md")
    if os.path.exists(idx):
        files.add("docs/evidence-index.md")
        with open(idx, encoding="utf-8") as f:
            files |= set(re.findall(r"\| `([^`:]+):\d+(?:-\d+)?` \|", f.read()))
    return sorted(files)


class Claims(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        for rel in inputs():
            os.makedirs(os.path.dirname(os.path.join(self.d, rel)), exist_ok=True)
            shutil.copyfile(os.path.join(REPO, rel), os.path.join(self.d, rel))

    def edit(self, rel, old, new, must=True):
        p = os.path.join(self.d, rel)
        with open(p, encoding="utf-8") as f:
            s = f.read()
        if must:
            self.assertEqual(s.count(old), 1, "the plant's text %r is not in %s once" % (old, rel))
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(old, new, 1))

    def run_check(self):
        out, bad = CC.check(self.d, tracked=set(inputs()))
        return [l for l in out if l.startswith("FAIL ")], bad

    def red(self, kind):
        fails, bad = self.run_check()
        self.assertGreater(bad, 0, "the plant was not caught")
        self.assertTrue(any(l.startswith("FAIL " + kind) for l in fails), "no FAIL %s line: %r" % (kind, fails))

    def test_green(self):
        fails, bad = self.run_check()
        self.assertEqual((bad, fails), (0, []))

    def test_the_tree_itself(self):
        out, bad = CC.check(REPO)
        self.assertEqual((bad, [l for l in out if l.startswith("FAIL ")]), (0, []))

    def test_main_prints_the_verdict(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = CC.main(["--root", REPO])
        self.assertIn(rc, (0, 1))
        self.assertTrue(out.getvalue().rstrip().endswith("A1=PASS" if rc == 0 else "A1=FAIL"))

    def test_wrong_stopping_gap(self):
        self.edit("README.md", "stopped 0.12 m short", "stopped 0.13 m short")
        self.red("CLAIM")

    def test_wrong_record_value(self):
        self.edit(CC.F1 + "C7.md", "- `v_um_s`: 400000", "- `v_um_s`: 410000")
        self.red("CLAIM")

    def test_wrong_wait(self):
        self.edit("README.md", "for 80 milliseconds", "for 90 milliseconds")
        self.red("CLAIM")

    def test_wrong_voice_number(self):
        self.edit("docs/voice-lines.md", "0.4 metres a second", "0.5 metres a second")
        self.red("CLAIM")

    def test_card_cell(self):
        self.edit("README.md", "| C8 | well-written | a person steps out, the log is slow | PASS |",
                  "| C8 | well-written | a person steps out, the log is slow | FAIL |")
        self.red("CARD")

    def test_card_row_left_out(self):
        self.edit("README.md", "| C5 | well-written | person ahead, software frozen | PASS | PASS | PASS | PASS | - | "
                  "PASS |\n", "")
        self.red("CARD")

    def test_loose_number(self):
        self.edit("README.md", "Only the lab's device records showed it.",
                  "Only the lab's device records showed it, 3 times.")
        self.red("NUMBER")

    def test_fault_count(self):
        self.edit("README.md", "so no F8 result is given here |", "in 4 of 4 runs |")
        self.red("NUMBER")

    def test_example_line(self):
        self.edit("README.md", "| log writes accepted (SUMMARY log) | 0 | 394 |",
                  "| log writes accepted (SUMMARY log) | 1 | 394 |")
        self.red("BLOCK")

    def test_copied_table(self):
        self.edit("README.md", "| `./brakepoint verify [args]` | `./verify.sh` with the same arguments |",
                  "| `./brakepoint verify [args]` | `./verify.sh` with other arguments |")
        self.red("COPY")

    def test_placeholder(self):
        self.edit("README.md", "## Try it", "{a number}\n\n## Try it")
        self.red("PLACEHOLDER")


    def index_text(self):
        p = os.path.join(self.d, "docs/evidence-index.md")
        self.assertTrue(os.path.exists(p), "docs/evidence-index.md is not in the copy")
        with open(p, encoding="utf-8") as f:
            return p, f.read()

    def test_index_record_text(self):
        p, s = self.index_text()
        m = re.search(r"^\| .*`docs/evidence/T-12c/f1/verdicts/C6\.md:38` \| .*120000.* \|$", s, re.M)
        self.assertIsNotNone(m, "the index has no row citing C6.md:38 with its 120000")
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(m.group(0), m.group(0).replace("120000", "120001"), 1))
        self.red("INDEX")

    def test_index_claim_not_in_readme(self):
        p, s = self.index_text()
        old = '| "stopped 0.12 m short of the person" |'
        self.assertEqual(s.count(old), 1)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(old, '| "stopped 0.21 m short of the person" |'))
        self.red("INDEX")

    def test_index_noted_claim_not_in_readme(self):
        """R424 item 3: a claim cell may carry a note after its quotes; the quoted claim must still be the README's."""
        self.edit("README.md", "passed the lab's collision and braking checks, but",
                  "passed the lab's driving checks, but")
        out, bad = CC.check(self.d, tracked=set(inputs()))
        fails = [l for l in out if l.startswith("FAIL INDEX \"Both versions it wrote passed")]
        self.assertEqual(len(fails), 7, fails)   # the claim's seven rows, each with a note

    def test_index_two_notes(self):
        p, s = self.index_text()
        old = "checks\" (K1, ai-patch-1) |"
        self.assertEqual(s.count(old), 1)
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(old, "checks\" (K1) (ai-patch-1) |"))
        self.red("INDEX")


if __name__ == "__main__":
    unittest.main()
