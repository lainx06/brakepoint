"""T-12b step 3 (R392 item 1; card A2; plan step 3): docs/checker-rules.md holds T-12b's A2
(docs/evidence/T-12b/a2_rules.py): a section per rule and gate of R392 item 1, each citing its spec section with the
option and ruling the spec records, and each section that describes code naming the plan step that codes it. One
planted copy is shown failing for its own reason (T-01 M5); the script's --red holds the rest."""

import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
A2 = os.path.join(REPO, "docs", "evidence", "T-12b", "a2_rules.py")
V8 = os.path.join(REPO, "docs", "checker-rules.md")


def a2(*args):
    """(exit status, last line) of T-12b's A2, run with an environment made for it."""
    p = subprocess.run([sys.executable, "-I", "-B", A2] + list(args), capture_output=True, text=True,
                       env={"PATH": "/usr/bin:/bin"}, timeout=120)
    lines = p.stdout.strip().split("\n")
    return p.returncode, lines[-1]


class A2HoldsForT12b(unittest.TestCase):
    longMessage = False

    def test_a2_passes_on_the_document(self):
        rc, last = a2("--doc", "docs/checker-rules.md")   # the document's path from the swap on
        self.assertEqual((rc, last), (0, "A2=PASS"), "T12B-A2: %s" % last)

    def test_a2_refuses_a_copy_whose_k8_section_cites_no_ruling(self):
        with open(V8, encoding="utf-8") as f:
            text = f.read()
        old = "`docs/spec-v1.md` D2.8 (a), ruled by R255"
        self.assertEqual(text.count(old), 1, "T12B-A2-red: the text to change is not there once")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "planted.md")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text.replace(old, "`docs/spec-v1.md` D2.8 (a)"))
            rc, last = a2("--doc", path)
        self.assertEqual(rc, 1, "T12B-A2-red: exit %d, %s" % (rc, last))
        self.assertIn("## K8 Regains control: body lacks '`docs/spec-v1.md` D2.8 (a), ruled by R255'", last,
                      "T12B-A2-red: %s" % last)


if __name__ == "__main__":
    unittest.main()
