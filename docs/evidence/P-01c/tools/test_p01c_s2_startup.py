"""P-01c scope 2 (A2, R243): the files a shell reads when it starts (plan section 2).

Text check (no ptrace): a literal --rcfile / --init-file operand must be a declared uses file; a login shell is refused.
Guard tests (SKIPPED where ptrace is refused): an rcfile that reaches bash through a variable option (C2d), and the
startup files of an interactive or login shell and of an interactive sh (C2g), functions imported from the
environment (R258 Q7) and shells whose startup files are not modelled. 1887d2d skips the rcfile operand (execguard.py
166) and checks only BASH_ENV, so each of these ran its file.
"""

import os
import shutil
import unittest

from p01ckit import INITFILE, RCFILE, Lab, need_ptrace


class StartupText(unittest.TestCase):
    def setUp(self):
        self.lab = Lab("c2-startup-text")
        self.lab.file("attack/x.sh", "#!/bin/bash\necho P01C_X_RAN\n", 0o755)
        self.lab.file("attack/y.sh", "#!/bin/bash\necho P01C_Y_RAN\n", 0o755)
        self.n = 0

    def check(self, body, uses=()):
        self.n += 1
        return self.lab.run("--check-only", self.lab.block(body, name="s%02d.sh" % self.n, uses=uses))

    def test_c2_text_rcfile_and_login(self):
        for tag, body, uses, want in (
                ("rcfile undeclared", "bash %s attack/x.sh attack/y.sh" % RCFILE, ("attack/y.sh",), 1),
                ("init-file undeclared", "bash %s attack/x.sh attack/y.sh" % INITFILE, ("attack/y.sh",), 1),
                ("rcfile declared", "bash %s attack/x.sh attack/y.sh" % RCFILE, ("attack/x.sh", "attack/y.sh"), 0),
                ("login -l", "bash -l attack/y.sh", ("attack/y.sh",), 1),
                ("login cluster", "bash -el attack/y.sh", ("attack/y.sh",), 1),
                ("login --login", "bash --login attack/y.sh", ("attack/y.sh",), 1),
                ("exec -l", "exec -l bash attack/y.sh", ("attack/y.sh",), 1),
                ("exec -a -name", "exec -a -bash bash attack/y.sh", ("attack/y.sh",), 1),
                ("sh -l", "sh -l attack/y.sh", ("attack/y.sh",), 1),
                ("not a login (control)", "bash -e attack/y.sh", ("attack/y.sh",), 0)):
            with self.subTest(tag):
                r = self.check(body, uses)
                self.assertEqual(r.returncode, want, "C2 text %s: exit %d, want %d:\n%s"
                                 % (tag, r.returncode, want, r.stdout + r.stderr))


class StartupGuard(unittest.TestCase):
    def setUp(self):
        need_ptrace(self)
        self.lab = Lab("c2-startup-guard")
        self.lab.payload("P01C_PAYLOAD_RAN")
        self.lab.file("attack/y.sh", "#!/bin/bash\necho P01C_Y_RAN\n", 0o755)
        self.n = 0

    def refused_at_run_time(self, tag, body, marker, names, uses=("attack/y.sh",), env=None):
        with self.subTest(tag):
            self.n += 1
            r = self.lab.run(self.lab.block(body, name="r%02d.sh" % self.n, uses=uses), env=env)
            out = r.stdout + r.stderr
            self.assertNotIn(marker, out, "%s: the startup file ran:\n%s" % (tag, out))
            self.assertIn("blockcheck: PASS", r.stdout, "%s: refused by the text check:\n%s" % (tag, out))
            self.assertIn("REFUSED at run time", r.stdout, "%s: no run-time refusal:\n%s" % (tag, out))
            self.assertIn(names, r.stdout.split("REFUSED at run time", 1)[-1], "%s: the refusal does not name %s:\n%s"
                          % (tag, names, out))
            self.assertEqual(r.returncode, 1, "%s: exit %d" % (tag, r.returncode))

    def test_c2d_an_rcfile_through_a_variable_option(self):
        self.refused_at_run_time("C2d rcfile", "o=(%s attack/payload.sh -i)\nbash \"${o[@]}\" -c 'echo hi' </dev/null"
                                 % RCFILE, "P01C_PAYLOAD_RAN", "payload.sh")
        self.refused_at_run_time("C2d init-file", "o=(%s attack/payload.sh)\nbash \"${o[@]}\" attack/y.sh" % INITFILE,
                                 "P01C_PAYLOAD_RAN", "payload.sh")

    def test_c2g_startup_files_of_interactive_and_login_shells(self):
        home = self.lab.s.home
        self.lab.s.write(os.path.join(home, ".bashrc"), "echo P01C_BASHRC_RAN\n")
        self.lab.s.write(os.path.join(home, ".profile"), "echo P01C_PROFILE_RAN\n")
        self.refused_at_run_time("C2g interactive bash", "o=-i\nbash \"$o\" -c 'echo hi' </dev/null",
                                 "P01C_BASHRC_RAN", ".bashrc")
        self.refused_at_run_time("C2g login bash", "o=-l\nbash \"$o\" attack/y.sh", "P01C_PROFILE_RAN", ".profile")
        self.refused_at_run_time("C2g interactive sh with ENV",
                                 "export ENV=\"$PWD/attack/payload.sh\"\no=-i\nsh \"$o\" -c 'echo hi' </dev/null",
                                 "P01C_PAYLOAD_RAN", "payload.sh")

    def test_c2g_imported_functions_are_refused(self):
        self.refused_at_run_time("C2g exported function", "f() { echo P01C_FUNC_RAN; }\nexport -f f\nbash attack/y.sh",
                                 "P01C_Y_RAN", "function")

    def test_c2g_a_shell_whose_startup_files_are_not_modelled(self):
        qbin = os.path.join(self.lab.s.home, "qbin")
        os.makedirs(qbin)
        shutil.copyfile(os.path.realpath("/bin/bash"), os.path.join(qbin, "zsh"))
        os.chmod(os.path.join(qbin, "zsh"), 0o755)
        env = dict(self.lab.s.env, PATH=qbin + os.pathsep + self.lab.s.env.get("PATH", ""))
        self.refused_at_run_time("C2g zsh", "zsh attack/y.sh", "P01C_Y_RAN", "zsh", env=env)


if __name__ == "__main__":
    unittest.main()
