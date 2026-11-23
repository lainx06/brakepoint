"""P-01c scope 7 (B2, R248): a `[[ ]]` test across lines (C7). Text check only (`run-block.sh --check-only`).

Red on 1887d2d's loop files: skip_test() stops at a newline, so a valid multi-line `[[ ]]` is refused. Green: it is
read across lines with the line count kept, a `#` word inside it is a comment (as bash reads it), and an unclosed `[[`
is still refused.
"""

import unittest

from p01ckit import SOURCE, Lab


class C7MultilineTest(unittest.TestCase):
    def setUp(self):
        self.lab = Lab("c7-test")
        self.lab.file("attack/x.sh", "#!/bin/bash\necho P01C_X_RAN\n", 0o755)
        self.n = 0

    def check(self, body):
        self.n += 1
        return self.lab.run("--check-only", self.lab.block(body, name="t%02d.sh" % self.n))

    def test_c7_valid_multiline_tests_pass(self):
        for tag, body in (("three lines", "[[\n  1 == 1\n]]"),
                          ("an operator at a line end", "[[ -n x &&\n   -n y ]] && echo ok"),
                          ("a comment holding ]]", "[[ 1 == 1 # ]] here\n]]"),
                          ("a continued line", "[[ -n x \\\n  && -n y ]]")):
            with self.subTest(tag):
                r = self.check(body)
                self.assertEqual(r.returncode, 0, "C7 %s: a valid [[ ]] was refused:\n%s" % (tag, r.stdout + r.stderr))

    def test_c7_the_line_count_stays_right(self):
        # header: 3 lines, so the body starts on block line 4 and the source is on line 7
        r = self.check("[[\n  1 == 1\n]]\n%s attack/x.sh" % SOURCE)
        out = r.stdout + r.stderr
        self.assertEqual(r.returncode, 1, "C7 line count: the undeclared source was accepted:\n" + out)
        self.assertIn("block line 7: sources attack/x.sh", out, "C7 line count: not refused at line 7:\n" + out)

    def test_c7_a_command_after_the_comment_is_still_read(self):
        r = self.check("[[ 1 == 1 # c\n]] && %s attack/x.sh" % SOURCE)
        out = r.stdout + r.stderr
        self.assertIn("block line 5: sources attack/x.sh", out, "C7 comment: the source after ]] was not read:\n"
                      + out)

    def test_c7_an_unclosed_test_is_refused(self):
        for tag, body in (("one line", "[[ 1 == 1"), ("two lines", "[[ 1 == 1\n  && 2 == 2\n")):
            with self.subTest(tag):
                r = self.check(body)
                self.assertEqual(r.returncode, 1, "C7 unclosed %s: accepted:\n%s" % (tag, r.stdout))
                self.assertIn("cannot read the shell text", r.stdout, "C7 unclosed %s: no reader refusal" % tag)


if __name__ == "__main__":
    unittest.main()
