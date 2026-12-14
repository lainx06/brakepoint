"""T-13a (CLAUDE.md "Honesty"): the command's files, its README draft and the text it prints hold none of the words
CLAUDE.md bars from code, output and docs (the list as tests/host/test_checker_report.py and test_verify_sh.py spell
it)."""
import contextlib
import io
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import t13a_common as C  # noqa: E402

BARRED = re.compile(r"\b(proven|proved|verified|safe|safely|safety|secure|securely|guaranteed|guarantee|certified|"
                    r"certify|real-time|realtime|no bugs)\b", re.IGNORECASE)
FILES = ("brakepoint", "cli/brakepoint.py", "docs/evidence/T-13a/commands.md")


class Words(unittest.TestCase):
    longMessage = False

    def test_files(self):
        for path in FILES:
            with self.subTest(path=path):
                with open(os.path.join(C.REPO, path), encoding="utf-8") as f:
                    hits = [(n, m.group(0)) for n, line in enumerate(f, 1) for m in BARRED.finditer(line)]
                self.assertEqual(hits, [], "W1: %s holds barred words at (line, word) %r" % (path, hits))

    def test_printed_text(self):
        bp = C.module()
        with tempfile.TemporaryDirectory() as d:
            a = C.run_folder(os.path.join(d, "a"), rows=("R1",))
            b = C.run_folder(os.path.join(d, "b"), rows=("R1",))
            texts = []
            for cell, code in (("PASS", 0), ("FAIL", 0), ("INCONCLUSIVE", 0), (None, 0), ("INCONCLUSIVE", 3)):
                chk = C.stand_in(d, C.matrix({"R1": {k: cell for k in C.RULES}}), code, "check: x")
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    bp.grade(a, None, os.path.join(d, "out-%s-%d" % (cell, code)), chk, 60)
                    bp.diff(a, b, None, chk, 60)
                    bp.main(["grade"])
                with open(os.path.join(d, "out-%s-%d" % (cell, code), "junit.xml"), encoding="utf-8") as f:
                    texts.append(f.read())
                texts += [out.getvalue(), err.getvalue()]
        hits = sorted({m.group(0) for t in texts for m in BARRED.finditer(t)})
        self.assertEqual(hits, [], "W2: the printed text holds barred words %r" % hits)


if __name__ == "__main__":
    unittest.main()
