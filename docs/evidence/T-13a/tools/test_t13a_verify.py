"""T-13a scope 4: `brakepoint verify` (card A4): ./verify.sh with the same arguments, its exit code passed on."""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import t13a_common as C  # noqa: E402

ENV = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}


class StandIn(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name
        self.rec = os.path.join(self.d, "args.txt")

    def tearDown(self):
        self.tmp.cleanup()

    def script(self, body):
        p = os.path.join(self.d, "verify.sh")
        with open(p, "w") as f:
            f.write("#!/bin/bash --norc\nprintf '%%s\\n' \"$@\" > %s\n%s\n" % (self.rec, body))
        os.chmod(p, 0o755)
        return p

    def run_quiet(self, args, script):
        fd = os.open(os.devnull, os.O_WRONLY)
        keep = os.dup(1), os.dup(2)
        try:
            os.dup2(fd, 1)
            os.dup2(fd, 2)
            return C.module().verify(args, script)
        finally:
            os.dup2(keep[0], 1)
            os.dup2(keep[1], 2)
            os.close(fd)
            os.close(keep[0])
            os.close(keep[1])

    def test_exit_codes_passed_on(self):
        for n in (0, 1, 2, 3, 7):
            with self.subTest(n=n):
                code = self.run_quiet(["--evidence-only"], self.script("exit %d" % n))
                self.assertEqual(code, n, "V1: verify.sh's exit %d comes back as %r" % (n, code))

    def test_arguments_unchanged(self):
        args = ["--runs", "a list with spaces.txt", "--evidence-only", "", "--help"]
        self.run_quiet(args, self.script("exit 0"))
        with open(self.rec) as f:
            self.assertEqual(f.read().split("\n")[:-1], args, "V2: the arguments reached verify.sh changed")

    def test_callers_folder_kept(self):
        here = os.getcwd()
        os.chdir(self.d)
        try:
            self.run_quiet(["--runs", "list.txt"], self.script("pwd -P >> %s" % self.rec))
        finally:
            os.chdir(here)
        with open(self.rec) as f:
            got = f.read().split("\n")[:-1]
        self.assertEqual(got[-1], os.path.realpath(self.d),
                         "V2c: verify.sh runs in %r, not the caller's folder (its --runs FILE is read from there)" %
                         got[-1])

    def test_signal(self):
        code = self.run_quiet([], self.script("kill -TERM $$"))
        self.assertEqual(code, 143, "V3: a TERM signal comes back as %r, not 143" % code)

    def test_cannot_start(self):
        code = self.run_quiet([], os.path.join(self.d, "none.sh"))
        self.assertEqual(code, 3, "V4: a missing verify.sh gives %r, not 3" % code)


class RealVerify(unittest.TestCase):
    longMessage = False

    def same(self, args):
        mine = subprocess.run([os.path.join(C.REPO, "brakepoint"), "verify"] + args, capture_output=True, env=ENV,
                              timeout=120, stdin=subprocess.DEVNULL)
        theirs = subprocess.run([os.path.join(C.REPO, "verify.sh")] + args, capture_output=True, env=ENV,
                                timeout=120, stdin=subprocess.DEVNULL)
        return mine, theirs

    def test_help_and_unknown_argument(self):
        for args, want in ((["--help"], 0), (["--no-such-flag"], 2)):
            with self.subTest(args=args):
                mine, theirs = self.same(args)
                self.assertEqual(theirs.returncode, want, "V5: verify.sh %r exits %r" % (args, theirs.returncode))
                self.assertEqual(mine.returncode, want, "V5: brakepoint verify %r exits %r" % (args,
                                                                                             mine.returncode))
                self.assertEqual((mine.stdout, mine.stderr), (theirs.stdout, theirs.stderr),
                                 "V5: brakepoint verify %r prints other text than verify.sh" % args)


if __name__ == "__main__":
    unittest.main()
