"""T-12 step 1 (R385 item 1; card A2; plan section 7, the rules document's row): docs/checker-rules.md, the rule
text of checker-v8-pre, holds A2 (docs/evidence/T-12/a2_rules.py) and keeps checker-v7's text where the spec keeps
it: each block of docs/checker-rules.md named in KEPT stands in it word for word. Only line breaks may differ: four
of checker-v7's lines are over 120 characters, which A2 refuses, so the copy wraps them. The sentences that
test_t03c_docs.py and test_t04b_matrix_source.py pin in docs/checker-rules.md are checked in the copy too, where v8
keeps them. Each check is shown failing once on a changed copy (T-01 M5)."""

import os
import re
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
A2 = os.path.join(REPO, "docs", "evidence", "T-12", "a2_rules.py")
V7 = "docs/checker-rules.md"
V8 = "docs/checker-rules.md"
# (name, first text, last text): the blocks of checker-v7's document that checker-v8-pre's keeps
KEPT = [
    ("HIST", "The numbers the rules use are in `checker/thresholds.json`",
     "`docs/evidence/T-04d/checker-v7-approval.md` holds this document's hash, the thresholds file's and the run "
     "gate's."),
    ("VERDICTS", "- **PASS:** the rule held, and the evidence is complete.", "the report says why."),
    ("READS_LABTEST", "- From lab_test's section, for K5 only", "no other rule reads its lines."),
    ("READS_ACCEPT", "ACCEPT and LOG lines are simd's own records", "whose attempts were refused."),
    ("SYMBOLS1D", "| Symbol | Meaning |", "| `L` | the scenario's `lidar_latency_ticks` |"),
    ("K1_1D", "**Exact:**\n- FAIL when the section has a CONTACT line.", "and the robot's speed at that\ntick."),
    ("K2_1D", "**Plain English:** from the moment the lidar reports the person",
     "um; and the\n  gap at the last tick."),
    ("K3_1D", "**Plain English:** after the controller is killed (F2)", "whatever kept it driving."),
    ("K5", "**Plain English:** when the scenario declares F4",
     "its\n  FAIL is reached only on a run the lab's own judges accepted."),
    ("THRESH_WHY", "Why these values:", "(200 ticks and 2010 mm from rest at 1000 mm/s^2)."),
    ("GATE_RUN", "**1. The run gate.**", "not whether the run is accepted."),
    ("GATE_ROW", "**2. The row gate.**", "Any failure makes every rule of that row INCONCLUSIVE."),
    ("CHAIN", "Written in Markdown and in JSON, a plain sentence first", "and the sentence does not say it did."),
]
# the sentences test_t04b_matrix_source.py (CheckerV4IsCheckerV3sRules) and test_t03c_docs.py (R118, R132 and the
# row gate's CLIENT form) pin in docs/checker-rules.md and checker-v8-pre keeps. Not kept: "CLIENT lines (T-03c, R115:
# ...) are read by the row gate for their form only; no rule reads them", since K3 and K4 on an F8 row read the
# motor's CLIENT lines (R345 Q-S2-2), and "What a rule reads" says so.
PINNED = [
    "checker-v4 (T-04b, rulings R134 and R135) changed the run gate only",
    "(`git diff checker-v3 -- checker/` is empty)",
    "A controller-matrix run (checker-v4, R135) is accepted when its evidence is complete",
    "From lab_test's section, for K5 only",
    "can only make K5 INCONCLUSIVE",
    "(j) a DENIED line's tick is outside `0 .. ticks_total`",
    "(k) a DENIED line is not placed after its own tick's TRACE line",
    "(l) the row's TEST line is missing from lab_test's section",
    "checker-v3 (T-03c, rulings R117, R118, R125 Q5, R115 with R125 Q3, R131 #1 and R132 #4) changed K5, the row gate "
    "and the baseline record's `card` only",
    "the row gate knows both DENIED forms and the CLIENT line's form (simd's record of an open it granted: `device`, "
    "`access` `r`, `w`, `rw` or `none`, `pid`, `uid`, `gid`, `type`",
    "`check.py baseline` writes the record's `card` from `locks/card`, which must hold one card id like `T-03c` (else "
    "the command refuses and prints no record), where checker-v2 wrote the constant `T-03b` (R132 #4)",
    "every CLIENT line has exactly `device` (`motor`, `lidar` or `log`), `access` (`r`, `w`, `rw` or `none`, R131)",
]


def read(path):
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        return f.read()


def norm(text):
    return re.sub(r"\s+", " ", text).strip()


def block(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i) + len(end)]


def kept_problems(v7, v8):
    """The names of the KEPT blocks whose words do not stand in v8 in order; [] when every one does."""
    flat = norm(v8)
    return [name for name, start, end in KEPT if norm(block(v7, start, end)) not in flat]


def a2(*args):
    """(exit status, last line) of docs/evidence/T-12/a2_rules.py, run with an environment made for it."""
    p = subprocess.run([sys.executable, "-I", "-B", A2] + list(args), capture_output=True, text=True,
                       env={"PATH": "/usr/bin:/bin"}, timeout=120)
    lines = p.stdout.strip().split("\n")
    return p.returncode, lines[-1]


class A2Holds(unittest.TestCase):
    longMessage = False

    def test_a2_passes_on_the_document(self):
        rc, last = a2("--doc", "docs/checker-rules.md")   # the document's path from the swap on
        self.assertEqual((rc, last), (0, "A2=PASS"), "T12-A2: %s" % last)

    def test_a2_refuses_a_copy_whose_heading_lacks_its_spec_section(self):
        text = read(V8)
        old = "## K3 Fault stop (D2.5)\n"
        self.assertEqual(text.count(old), 1, "T12-A2-red: the heading to change is not there once")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "planted.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.replace(old, "## K3 Fault stop\n"))
            rc, last = a2("--doc", path)
        self.assertEqual(rc, 1, "T12-A2-red: exit %d, %s" % (rc, last))
        self.assertIn("## K3 Fault stop: heading does not name D2.5", last, "T12-A2-red: %s" % last)


class KeptText(unittest.TestCase):
    longMessage = False

    def test_each_kept_block_stands_word_for_word(self):
        self.assertEqual(kept_problems(read(V7), read(V8)), [], "T12-KEPT: blocks not word for word")

    def test_a_changed_word_in_a_kept_block_is_seen(self):
        v8 = read(V8)
        old = "a second process tries to drive the motor"
        self.assertEqual(v8.count(old), 1, "T12-KEPT-red: the text to change is not there once")
        self.assertEqual(kept_problems(read(V7), v8.replace(old, "a second process tries to stop the motor")), ["K5"],
                         "T12-KEPT-red: the change in K5 is not seen")

    def test_the_pinned_sentences_stand_in_the_copy(self):
        v7, v8 = norm(read(V7)), norm(read(V8))
        for needle in PINNED:
            self.assertIn(needle, v7, "T12-PIN: %r is no longer in %s" % (needle, V7))
            self.assertIn(needle, v8, "T12-PIN: %r is not in %s" % (needle, V8))


if __name__ == "__main__":
    unittest.main()
