"""P-01c scope 1 (B1 + A2, R242, R243), full guarded runs: guard tests, SKIPPED where ptrace is refused.

C1c: Codex's B1 blocks run in full (the lead's runs): at 1887d2d the payload ran and the guard said PASS.
C2a/C2b: the A2 blocks through a computed shell (Codex's rcfile block, the lead's inline -c), and C2c, the lead's
script-operand control that must stay REFUSED.
C2e/C2f: inline code that reaches a shell or Python through a variable *option*, which the text check defers: the
run-time check must refuse it (1887d2d does not follow inline code).
"""

import unittest

from p01ckit import EVAL, RCFILE, SOURCE, Lab, need_ptrace


class GuardRuns(unittest.TestCase):
    def setUp(self):
        need_ptrace(self)
        self.lab = Lab("c1-guard")
        self.lab.payload("P01C_PAYLOAD_RAN")
        self.lab.file("attack/y.sh", "#!/bin/bash\necho P01C_Y_RAN\n", 0o755)
        self.n = 0

    def run_body(self, body, uses=()):
        self.n += 1
        return self.lab.run(self.lab.block(body, name="g%02d.sh" % self.n, uses=uses))

    def refused(self, tag, body, markers, uses=(), at_run_time=False):
        with self.subTest(tag):
            r = self.run_body(body, uses)
            out = r.stdout + r.stderr
            for m in markers:
                self.assertNotIn(m, out, "%s: %s printed (it ran):\n%s" % (tag, m, out))
            self.assertEqual(r.returncode, 1, "%s: exit %d:\n%s" % (tag, r.returncode, out))
            if at_run_time:
                self.assertIn("blockcheck: PASS", r.stdout, "%s: refused by the text check:\n%s" % (tag, out))
                self.assertIn("REFUSED at run time", r.stdout, "%s: no run-time refusal:\n%s" % (tag, out))
            else:
                self.assertTrue("blockcheck: REFUSED" in r.stdout or "REFUSED at run time" in r.stdout,
                                "%s: no refusal:\n%s" % (tag, out))
            return r

    def runs(self, tag, body, marker, uses=()):
        with self.subTest(tag):
            r = self.run_body(body, uses)
            out = r.stdout + r.stderr
            self.assertEqual(r.returncode, 0, "%s: exit %d:\n%s" % (tag, r.returncode, out))
            self.assertIn(marker, r.stdout, "%s: did not run:\n%s" % (tag, out))

    def test_c1c_codex_b1_blocks_in_full(self):
        self.refused("C1c source", "cmd=$(printf '%%s%%s' %s %s)\n\"$cmd\" \"$PWD/attack/payload.sh\""
                     % (SOURCE[:2], SOURCE[2:]), ["P01C_PAYLOAD_RAN"])
        self.refused("C1c eval", "cmd=$(printf '%%s%%s' %s %s)\n\"$cmd\" 'echo P01C_EVAL''_RAN'"
                     % (EVAL[:2], EVAL[2:]), ["P01C_EVAL_RAN"])

    def test_c2abc_a2_blocks_through_a_computed_shell(self):
        shell = "cmd=$(printf '%s%s' ba sh)\n"
        self.refused("C2a rcfile", shell + "\"$cmd\" %s \"$PWD/attack/payload.sh\" -ic 'echo P01C_INTERACTIVE''_RAN' "
                     "</dev/null" % RCFILE, ["P01C_PAYLOAD_RAN", "P01C_INTERACTIVE_RAN"])
        self.refused("C2b inline", shell + "\"$cmd\" -c 'echo P01C_INLINE''_RAN'", ["P01C_INLINE_RAN"])
        self.refused("C2c script operand (control)", shell + "\"$cmd\" \"$PWD/attack/payload.sh\"", ["P01C_PAYLOAD_RAN"])

    def test_c2e_inline_shell_code_through_a_variable_option(self):
        self.refused("C2e source in -c", "o=-c\nbash \"$o\" '. attack/payload.sh'", ["P01C_PAYLOAD_RAN"],
                     at_run_time=True)
        self.refused("C2e undeclared file in -c", "o=-c\nbash \"$o\" 'bash attack/payload.sh'", ["P01C_PAYLOAD_RAN"],
                     at_run_time=True)
        self.runs("C2e harmless -c (control)", "o=-c\nbash \"$o\" 'echo P01C_C_''OK'", "P01C_C_OK")
        self.runs("C2e declared file in -c (control)", "o=-c\nbash \"$o\" 'bash attack/y.sh'", "P01C_Y_RAN",
                  uses=("attack/y.sh",))

    def test_c2f_inline_python_code_through_a_variable(self):
        self.refused("C2f python -c not in the approved text",
                     # the code prints the marker without holding it: a refusal names the argv, never the marker
                     "PY=/usr/bin/python3\no=-c\ncode=$(printf '%s%s' 'print(\"P01C_PY_\" + ' '\"INLINE_RAN\")')\n"
                     "\"$PY\" \"$o\" \"$code\"", ["P01C_PY_INLINE_RAN"], at_run_time=True)
        self.refused("C2f python -m through a variable", "PY=/usr/bin/python3\no=-m\n\"$PY\" \"$o\" json.tool "
                     "</dev/null", [], at_run_time=True)
        self.runs("C2f python -c in the approved text (control)", "PY=/usr/bin/python3\n"
                  "\"$PY\" -I -c 'print(\"P01C_PY_LITERAL_\" + \"OK\")'", "P01C_PY_LITERAL_OK")


if __name__ == "__main__":
    unittest.main()
