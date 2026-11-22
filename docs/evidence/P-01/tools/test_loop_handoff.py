"""P-01 A3: tools/loop/next.sh and tools/loop/handoff.sh, on scratch paths only."""

import hashlib
import os
import re
import unittest

from loopkit import Scratch, sha_tree


class NextSh(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("next")
        self.s.make_repo()
        os.makedirs(self.s.mirror)
        self.s.write(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        self.state = os.path.join(self.s.home, ".crashlab-loop-state")
        self.s.conf(self.s.mirror)

    def put(self, text):
        self.s.write(os.path.join(self.s.mirror, "_lead", "NEXT.md"), text)

    def test_a3_prints_a_new_next_and_refuses_repeat_and_lower(self):
        self.put("number: 5\ndate: 2026-11-21\nRun item 2's tests, then stop.\n")
        r = self.s.run("next.sh")
        self.assertEqual(r.returncode, 0, "A3: " + r.stderr)
        self.assertIn("Run item 2's tests, then stop.", r.stdout)
        self.assertIn("NEXT.md number 5 (previous 0)", r.stdout)
        with open(self.state) as f:
            self.assertIn("next_last=5\n", f.read())
        # the same file again: refused, nothing of it printed
        r = self.s.run("next.sh")
        self.assertEqual(r.returncode, 1, "A3: a repeated number was accepted")
        self.assertNotIn("Run item 2", r.stdout)
        self.assertIn("not greater than the last one printed (5)", r.stderr)
        # a lower number, with new text: refused
        self.put("number: 4\ndate: 2026-11-21\nOld instruction.\n")
        r = self.s.run("next.sh")
        self.assertEqual(r.returncode, 1, "A3: a lower number was accepted")
        self.assertNotIn("Old instruction", r.stdout)
        # a higher number: printed
        self.put("number: 6\ndate: 2026-11-22\nNext one.\n")
        r = self.s.run("next.sh")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Next one.", r.stdout)

    def test_a3_numbers_compare_as_numbers(self):
        with open(self.state, "w") as f:
            f.write("next_last=9\n")
        self.put("number: 10\ndate: 2026-11-21\nten\n")
        self.assertEqual(self.s.run("next.sh").returncode, 0, "A3: 10 must be greater than 9")

    def test_a3_refuses_malformed_headers(self):
        bad = ["date: 2026-11-21\nnumber: 1\nswapped\n", "number: 01\ndate: 2026-11-21\nleading zero\n",
               "number: 0\ndate: 2026-11-21\nzero\n", "number: -3\ndate: 2026-11-21\nneg\n",
               "number: 2\ndate: 21.11.2026\nbad date\n", "number: 2\ndate: 2026-11-21\n",
               "number: 2 \ndate: 2026-11-21\ntrailing space\n", ""]
        for text in bad:
            self.put(text)
            r = self.s.run("next.sh")
            self.assertEqual(r.returncode, 1, "A3: accepted %r" % text)
            self.assertFalse(os.path.exists(self.state), "A3: state written for %r" % text)

    def test_a3_crlf_header_is_read(self):
        self.put("number: 2\r\ndate: 2026-11-21\r\nfrom Windows\r\n")
        r = self.s.run("next.sh")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_a3_refuses_missing_next_and_bad_state(self):
        r = self.s.run("next.sh")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no _lead/NEXT.md", r.stderr)
        self.put("number: 2\ndate: 2026-11-21\ngo\n")
        with open(self.state, "w") as f:
            f.write("garbage\n")
        r = self.s.run("next.sh")
        self.assertEqual(r.returncode, 1, "A3: a state file without next_last was read as 0")

    def test_a3_refuses_when_state_cannot_be_written(self):
        self.put("number: 2\ndate: 2026-11-21\nmust not print\n")
        r = self.s.run("next.sh", "--state", os.path.join(self.s.top, "no-dir", "state"))
        self.assertEqual(r.returncode, 1)
        self.assertNotIn("must not print", r.stdout, "A3: printed without recording the number")


class HandoffSh(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("handoff")
        self.s.make_repo({"README.md": "r\n", "docs/evidence/P-01/plan.md": "the plan\n"})
        os.makedirs(self.s.mirror)
        self.s.write(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt"), "x y\n")
        self.s.write(os.path.join(self.s.mirror, "_lead", "NEXT.md"), "number: 1\ndate: 2026-11-21\nz\n")
        self.s.conf(self.s.mirror)
        self.hdir = os.path.join(self.s.mirror, "_handoff")

    def header_and_body(self, name):
        with open(os.path.join(self.hdir, name), encoding="utf-8") as f:
            text = f.read()
        head, _, body = text.partition("\n\n")
        return head, body

    def test_a3_copies_with_header_and_syncs(self):
        lead_before = sha_tree(os.path.join(self.s.mirror, "_lead"))
        report = os.path.join(self.s.repo, "docs", "evidence", "P-01", "report.md")
        self.s.write(report, "## P-01 report\nuncommitted\n")
        r = self.s.run("handoff.sh", "docs/evidence/P-01/report.md")
        self.assertEqual(r.returncode, 0, "A3: " + r.stderr)
        head, body = self.header_and_body("P-01-report.md")
        self.assertEqual(body, "## P-01 report\nuncommitted\n")
        m = re.fullmatch(r"# handoff: card=(\S+) commit=([0-9a-f]{40}) file=(\S+) time=(\S+) source=(\S+) "
                         r"sha256=([0-9a-f]{64})", head)
        self.assertIsNotNone(m, "A3: header %r" % head)
        self.assertEqual(m.group(1), "P-01")
        self.assertEqual(m.group(2), self.s.head())
        self.assertEqual(m.group(3), "untracked")
        self.assertRegex(m.group(4), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(m.group(5), "docs/evidence/P-01/report.md")
        self.assertEqual(m.group(6), hashlib.sha256(b"## P-01 report\nuncommitted\n").hexdigest())
        # lead-sync ran: the mirror now holds HEAD, and _lead/ is untouched
        with open(os.path.join(self.s.mirror, "MIRROR_COMMIT.txt")) as f:
            self.assertTrue(f.read().startswith(self.s.head() + " "))
        self.assertEqual(sha_tree(os.path.join(self.s.mirror, "_lead")), lead_before)
        self.assertTrue(os.path.isfile(os.path.join(self.hdir, "P-01-report.md")), "A3: sync removed the handoff")

    def test_a3_file_state_committed_and_changed(self):
        r = self.s.run("handoff.sh", "--no-sync", "docs/evidence/P-01/plan.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(" file=committed ", self.header_and_body("P-01-plan.md")[0])
        self.s.write(os.path.join(self.s.repo, "docs/evidence/P-01/plan.md"), "the plan, edited\n")
        # P-01b item 4 (B04, ruling R237 Q2): handoff.sh now refuses an existing destination, so the second hand-off
        # of the same file passes another name. The file=changed check is kept.
        r = self.s.run("handoff.sh", "--no-sync", "--as", "plan-2.md", "docs/evidence/P-01/plan.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        head, body = self.header_and_body("P-01-plan-2.md")
        self.assertIn(" file=changed ", head)
        self.assertEqual(body, "the plan, edited\n")

    def test_a3_card_option_and_refusals(self):
        r = self.s.run("handoff.sh", "--no-sync", "README.md")
        self.assertEqual(r.returncode, 2, "A3: no card accepted")
        r = self.s.run("handoff.sh", "--no-sync", "--card", "P-01", "README.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(self.hdir, "P-01-README.md")))
        r = self.s.run("handoff.sh", "--no-sync", "--card", "../x", "README.md")
        self.assertEqual(r.returncode, 2, "A3: a bad card id was accepted")
        outside = os.path.join(self.s.top, "outside.md")
        self.s.write(outside, "x\n")
        r = self.s.run("handoff.sh", "--no-sync", "--card", "P-01", outside)
        self.assertEqual(r.returncode, 2, "A3: a file outside the repo was accepted")
        r = self.s.run("handoff.sh", "--no-sync", "--card", "P-01", "no-such.md")
        self.assertEqual(r.returncode, 2)

    def test_a3_refuses_a_file_with_the_home_path(self):
        p = "docs/evidence/P-01/leaky.md"
        self.s.write(os.path.join(self.s.repo, p), "see %s/s01-scratch\n" % self.s.home)
        r = self.s.run("handoff.sh", "--no-sync", p)
        self.assertEqual(r.returncode, 2, "A3: a file holding the home path was handed off")
        self.assertFalse(os.path.exists(os.path.join(self.hdir, "P-01-leaky.md")))

    def test_a3_refuses_without_a_mirror(self):
        r = self.s.run("handoff.sh", "--no-sync", "--mirror", os.path.join(self.s.top, "nope"),
                       "docs/evidence/P-01/plan.md")
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
