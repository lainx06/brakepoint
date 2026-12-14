"""T-20 A3 (NEXT 140): docs/evidence/T-20/words_check.py on copies of the judge-facing files. The copy as committed
is green; each plant turns its own check red: a barred word in a README paragraph, in a voice line, a second copy of
the allowed option name, a timing number with no "in emulation", an exemption whose text is gone, a voice line whose
next line no longer says "in emulation", a replay page whose footer does not. Its barred list is T-13a's."""
import os
import re
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.dirname(HERE))
import words_check as W  # noqa: E402

T13A = os.path.join(REPO, "docs", "evidence", "T-13a", "tools", "test_t13a_words.py")


class Words(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        for rel in W.FILES + ([W.PAGE] if os.path.exists(os.path.join(REPO, W.PAGE)) else []):
            os.makedirs(os.path.dirname(os.path.join(self.d, rel)) or self.d, exist_ok=True)
            shutil.copyfile(os.path.join(REPO, rel), os.path.join(self.d, rel))

    def edit(self, rel, old, new):
        p = os.path.join(self.d, rel)
        with open(p, encoding="utf-8") as f:
            s = f.read()
        self.assertEqual(s.count(old), 1, "the plant's text %r is not in %s once" % (old, rel))
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace(old, new, 1))

    def red(self, kind):
        out, bad, _ = W.check(self.d)
        fails = [l for l in out if l.startswith("FAIL ")]
        self.assertGreater(bad, 0, "the plant was not caught")
        self.assertTrue(any(l.startswith("FAIL " + kind) for l in fails), "no FAIL %s line: %r" % (kind, fails))

    def test_green(self):
        out, bad, hits = W.check(self.d)
        self.assertEqual((bad, hits, [l for l in out if l.startswith("FAIL ")]), (0, 0, []))

    def test_the_list_is_t13as(self):
        with open(T13A, encoding="utf-8") as f:
            src = f.read()
        m = re.search(r'BARRED = re\.compile\(r"\\b\((.*?)\)\\b", re\.IGNORECASE\)', src.replace('"\n' + " " * 20 + 'r"', ""),
                      re.S)
        self.assertIsNotNone(m, "T-13a's BARRED line was not found")
        self.assertEqual(sorted(m.group(1).split("|")), sorted(W.WORDS))

    def test_barred_word_readme(self):
        self.edit("README.md", "Only the lab's device records showed it.", "Only the lab's device records showed it; "
                  "the robot is safe.")
        self.red("WORDS")

    def test_barred_word_voice(self):
        self.edit("docs/voice-lines.md", "L7 Same code. One slow device.", "L7 Same code. One slow device. Real-time.")
        self.red("WORDS")

    def test_allowed_option_twice(self):
        self.edit("README.md", "## Results words", "Again `--secpol=secure`.\n\n## Results words")
        self.red("ALLOW")

    def test_timing_without_emulation(self):
        self.edit("README.md", "Only the lab's device records showed it.", "Only the lab's device records showed it, "
                  "after 40 ms.")
        self.red("TIMING")

    def test_stale_exemption(self):
        self.edit("README.md", "about 11 minutes here", "about eleven minutes here")
        self.red("EXEMPT")

    def test_next_line_must_say_emulation(self):
        self.edit("docs/voice-lines.md", "L11 Measured in emulation, under the assumptions on screen.",
                  "L11 Measured, under the assumptions on screen.")
        self.red("TIMING")

    def test_page_footer(self):
        p = os.path.join(self.d, W.PAGE)
        if not os.path.exists(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write("<p>Recorded in emulation</p>\n")
        with open(p, encoding="utf-8") as f:
            s = f.read()
        with open(p, "w", encoding="utf-8") as f:
            f.write(s.replace("Recorded in emulation", "Recorded"))
        self.red("TIMING")


if __name__ == "__main__":
    unittest.main()
