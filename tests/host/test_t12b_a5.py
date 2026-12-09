"""T-12b step 1 (R392 item 7, R394 item 13, Q-A5 (a)): A5 item 3's exemption kind `trace`, by exact path.

A tracked kernel trace outside a run's ktrace folder fails item 3 unless host/a5-exemptions.txt lists it as
`3 trace 1 <path> <reason>`: the count is 1 (the file itself), the path one tracked .kev that item 3 refuses; a line
for a trace item 3 already accepts, a count other than 1, or a malformed line fails. A `3 trace` line exempts nothing
else: item 4b still reads the file as bytes. Each case runs host/a5-check.sh in tests/host/scratch_repo.py's scratch
repository (as test_a5_check.py), with TMPDIR in a scratch folder under build/.
"""

import os
import pwd
import re
import shutil
import tempfile
import unittest

from scratch_repo import ScratchRepo

REPO = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SCRATCH = os.path.join(REPO, "build", "t12b-tests", "a5")

ITEM3 = "build/ is ignored, no image file is tracked, and a trace file only in a run's ktrace folder"
ITEM4 = "no absolute paths, login name or git e-mail in tracked files"
ITEM4B = "no home folder or login name in tracked trace files (read as bytes)"
OUTSIDE = "docs/evidence/T-99/a7/run/ktrace/C6.kev"            # not under runs/<run>-<UTC>/ktrace/
OUTSIDE2 = "docs/evidence/T-99/a7-run1/run/ktrace/C7.kev"
INSIDE = "docs/evidence/T-99/runs/lab-20261114T000000Z/ktrace/C7.kev"


class TraceKind(unittest.TestCase):
    maxDiff = None
    longMessage = False

    def setUp(self):
        os.makedirs(SCRATCH, exist_ok=True)
        self.top = tempfile.mkdtemp(dir=SCRATCH)
        self.addCleanup(shutil.rmtree, self.top, True)
        self.tmp = os.path.join(self.top, "tmp")
        os.makedirs(self.tmp)
        self.r = ScratchRepo(tempfile.mkdtemp(dir=self.top))

    def fresh(self):
        self.r = ScratchRepo(tempfile.mkdtemp(dir=self.top))

    def track(self, rel, data):
        os.makedirs(os.path.dirname(self.r.path(rel)), exist_ok=True)
        with open(self.r.path(rel), "wb") as f:
            f.write(data)
        self.r.git("add", "-f", rel)

    def a5(self, exemptions=None):
        if exemptions is not None:
            self.track("host/a5-exemptions.txt", exemptions.encode())
        self.r.commit("scratch files")
        return self.r.make("a5-check", extra_env={"TMPDIR": self.tmp})

    @staticmethod
    def item(out, name):
        m = re.search(r"(?m)^(PASS|FAIL)  %s$" % re.escape(name), out)
        return m.group(1) if m else None

    def test_red_an_exact_trace_line_passes_item_3(self):
        self.track(OUTSIDE, b"\x00\x01kernel trace\xff" * 40)
        rc, out = self.a5("# item kind count path reason\n3 trace 1 %s an owner run kept beside its card's run\n"
                          % OUTSIDE)
        self.assertEqual(self.item(out, ITEM3), "PASS", "T12b-A5-1: item 3: " + out)
        self.assertEqual(self.item(out, ITEM4), "PASS", "T12b-A5-1: item 4 must accept a `3 trace` line: " + out)
        self.assertEqual(self.item(out, ITEM4B), "PASS", "T12b-A5-1: item 4b: " + out)
        self.assertEqual(rc, 0, "T12b-A5-1: " + out)
        self.assertIn("A5 PASS", out, "T12b-A5-1: " + out)

    def test_red_the_count_must_be_one(self):
        self.track(OUTSIDE, b"\x00kernel trace\xff")
        rc, out = self.a5("3 trace 2 %s an owner run kept beside its card's run\n" % OUTSIDE)
        self.assertEqual(self.item(out, ITEM3), "FAIL", "T12b-A5-2: " + out)
        self.assertIn("%s: listed 2, found 1" % OUTSIDE, out, "T12b-A5-2: " + out)

    def test_red_a_line_for_a_trace_item_3_accepts_fails(self):
        self.track(INSIDE, b"\x00kernel trace\xff")
        rc, out = self.a5("3 trace 1 %s a run's own trace needs no line\n" % INSIDE)
        self.assertEqual(self.item(out, ITEM3), "FAIL", "T12b-A5-3: " + out)
        self.assertIn("%s: listed 1, found 0" % INSIDE, out, "T12b-A5-3: " + out)

    def test_an_unlisted_trace_still_fails(self):
        self.track(OUTSIDE, b"\x00kernel trace\xff")
        self.track(OUTSIDE2, b"\x00kernel trace\xff")
        rc, out = self.a5("3 trace 1 %s an owner run kept beside its card's run\n" % OUTSIDE)
        self.assertEqual(self.item(out, ITEM3), "FAIL", "T12b-A5-4: " + out)
        self.assertIn(OUTSIDE2, out, "T12b-A5-4: " + out)
        self.assertNotEqual(rc, 0, "T12b-A5-4: " + out)

    def test_a_trace_line_leaves_the_byte_search(self):
        login = pwd.getpwuid(os.getuid()).pw_name
        self.track(OUTSIDE, b"\x00\xff\x00 user " + login.encode() + b" \x00\xff")
        rc, out = self.a5("3 trace 1 %s an owner run kept beside its card's run\n" % OUTSIDE)
        self.assertEqual(self.item(out, ITEM3), "PASS", "T12b-A5-5: item 3: " + out)
        self.assertEqual(self.item(out, ITEM4B), "FAIL", "T12b-A5-5: item 4b still reads the file: " + out)

    def test_malformed_trace_lines_fail(self):
        for bad in ("3 trace 1 %s\n" % OUTSIDE,                                   # no reason
                    "3 home 1 %s a reason\n" % OUTSIDE,                           # not item 3's kind
                    "3 trace 1 docs/ a folder\n",                                 # not a tracked file
                    "3 trace 1 docs/evidence/T-99/a7/run/ktrace/*.kev a glob\n",
                    "3 trace 1 %s a\n3 trace 1 %s again\n" % (OUTSIDE, OUTSIDE)):
            with self.subTest(line=bad):
                self.fresh()
                self.track(OUTSIDE, b"\x00kernel trace\xff")
                rc, out = self.a5(bad)
                self.assertEqual(self.item(out, ITEM3), "FAIL", "T12b-A5-6: %r must fail: %s" % (bad, out))
                self.assertIn("a5-exemptions.txt", out, "T12b-A5-6: %r: %s" % (bad, out))


if __name__ == "__main__":
    unittest.main()
