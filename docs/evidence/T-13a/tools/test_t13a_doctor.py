"""T-13a R418 item 3: `brakepoint doctor` (read-only checks of what verify.sh and the lab need), on a planted
checkout in a temporary folder with a stand-in git, and once on this machine."""
import contextlib
import hashlib
import io
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import t13a_common as C  # noqa: E402

VERIFY = ("#!/bin/bash\nTAG=checker-vX          # a comment\nRUNS=docs/verify-runs.txt\n"
          "PLANTED=docs/verify-planted.txt\nV8=docs/verify-v8\n"
          "for tool in python3 gcc git; do\n  :\ndone\n# runs host/a6_check.py and checker/check.py\n")
SECRET = "doctor-test-value-never-printed"


def quiet(fn, *a, **k):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        r = fn(*a, **k)
    return r, out.getvalue(), err.getvalue()


class Planted(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "repo")
        self.bin = os.path.join(self.tmp.name, "bin")
        for path, text in (("verify.sh", VERIFY), ("docs/verify-runs.txt", "# list\nruns/a M1 x\nruns/b M1 x\n"),
                           ("docs/verify-planted.txt", "#\n"), ("host/a6_check.py", ""), ("checker/check.py", ""),
                           ("runs/a/serial.log", ""), ("runs/b/serial.log", ""),
                           ("docs/verify-v8/a/matrix.json", ""), ("docs/verify-v8/b/matrix.json", "")):
            self.write(os.path.join(self.root, path), text)
        os.chmod(os.path.join(self.root, "verify.sh"), 0o755)
        self.git(0)
        self.qemu = os.path.join(self.bin, "qemu-system-x86_64")
        self.write(self.qemu, "#!/bin/sh\n", 0o755)
        with open(self.qemu, "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()
        self.write(os.path.join(self.root, "locks", "host-tools.lock"),
                   "# pins\nqemu-system-x86_64 sha256=%s version=x\ngit path=%s sha256=%s version=y\n" % (
                       h, os.path.join(self.bin, "git"), "0" * 64))
        self.env = {"PATH": self.bin, "TMPDIR": self.tmp.name, "QNX_HOST": SECRET}

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, text, mode=0o644):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        os.chmod(path, mode)

    def git(self, code):
        """A stand-in git: `rev-parse` (the tag check) exits code."""
        self.write(os.path.join(self.bin, "git"), "#!/bin/sh\nexit %d\n" % code, 0o755)
        for t in ("python3", "gcc"):
            self.write(os.path.join(self.bin, t), "#!/bin/sh\n", 0o755)

    def doctor(self):
        return quiet(C.module().doctor, self.root, self.env)

    def lines(self, out):
        return [l for l in out.split("\n") if l.startswith("doctor: PASS") or l.startswith("doctor: FAIL")]

    def test_all_needed_pass(self):
        code, out, _ = self.doctor()
        self.assertEqual(code, 0, "D1: every check verify.sh needs passes, exit %r:\n%s" % (code, out))
        fails = [l for l in self.lines(out) if l.startswith("doctor: FAIL verify.sh")]
        self.assertEqual(fails, [], "D1: %r" % fails)
        for want in ("PASS verify.sh: docs/verify-runs.txt is in the checkout",
                     "PASS verify.sh: docs/verify-planted.txt is in the checkout",
                     "PASS verify.sh: host/a6_check.py is in the checkout", "PASS verify.sh: checker/check.py is in",
                     "PASS verify.sh: the 2 run folders of docs/verify-runs.txt are in the checkout",
                     "PASS verify.sh: this checkout is a git clone holding the tag checker-vX",
                     "PASS verify.sh: the 2 checker records docs/verify-v8/<run>/ verify.sh compares with are in the "
                     "checkout",
                     "PASS verify.sh: gcc on PATH", "PASS lab: qemu-system-x86_64 at",
                     "FAIL lab: git at", "FAIL lab: QNX_HOST is set to a folder", "FAIL lab: qcc on PATH"):
            self.assertIn("doctor: " + want, out, "D1: no line %r" % want)
        self.assertNotIn(SECRET, out, "D1: an environment value is printed")

    def test_each_planted_missing_item_fails(self):
        cases = {"the run list": ("docs/verify-runs.txt", "FAIL verify.sh: docs/verify-runs.txt is in the checkout"),
                 "a script verify.sh names": ("host/a6_check.py", "FAIL verify.sh: host/a6_check.py is in"),
                 "a run folder": ("runs/b/serial.log", "FAIL verify.sh: the 2 run folders of docs/verify-runs.txt are "
                                                       "in the checkout: missing runs/b"),
                 "a tool": (os.path.join("..", "bin", "gcc"), "FAIL verify.sh: gcc on PATH"),
                 "a checker record": ("docs/verify-v8/a/matrix.json", "FAIL verify.sh: the 2 checker records "
                                      "docs/verify-v8/<run>/ verify.sh compares with are in the checkout: missing "
                                      "docs/verify-v8/a")}
        for why, (path, want) in cases.items():
            with self.subTest(why=why):
                p = os.path.join(self.root, path)
                with open(p, "rb") as f:
                    keep = f.read()
                os.remove(p)
                if why in ("a run folder", "a checker record"):
                    os.rmdir(os.path.dirname(p))
                try:
                    code, out, _ = self.doctor()
                finally:
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "wb") as f:
                        f.write(keep)
                    os.chmod(p, 0o755)
                self.assertEqual(code, 1, "D2: %s missing gives exit %r, not 1" % (why, code))
                self.assertIn("doctor: " + want, out, "D2: %s: no line %r" % (why, want))

    def test_no_tag_fails(self):
        self.git(1)
        code, out, _ = self.doctor()
        self.assertEqual(code, 1, "D3: no tag gives exit %r, not 1" % code)
        self.assertIn("doctor: FAIL verify.sh: this checkout is a git clone holding the tag checker-vX", out, "D3")

    def test_lab_lines_do_not_change_the_exit(self):
        os.remove(self.qemu)
        code, out, _ = self.doctor()
        self.assertEqual(code, 0, "D4: a lab check's FAIL changes the exit to %r" % code)
        self.assertIn("doctor: FAIL lab: qemu-system-x86_64 is not on PATH", out, "D4: no QEMU line")
        self.assertIn("NOT ready" if code else "ready for verify.sh", out, "D4: the last line")

    def test_reads_only(self):
        def listing():
            got = []
            for d, _, names in os.walk(self.tmp.name):
                for n in names:
                    p = os.path.join(d, n)
                    with open(p, "rb") as f:
                        got.append((p, os.stat(p).st_mtime_ns, f.read()))
            return sorted(got)
        before = listing()
        self.doctor()
        self.assertEqual(listing(), before, "D5: doctor changed a file")


class ThisMachine(unittest.TestCase):
    longMessage = False

    def test_runs_here(self):
        env = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/nonexistent"), "LANG": "C.UTF-8"}
        p = subprocess.run([os.path.join(C.REPO, "brakepoint"), "doctor"], capture_output=True, text=True, env=env,
                           timeout=300, stdin=subprocess.DEVNULL)
        lines = p.stdout.split("\n")[:-1]
        self.assertIn(p.returncode, (0, 1), "DM: ./brakepoint doctor exits %r" % p.returncode)
        self.assertTrue(lines and all(l.startswith(("doctor: PASS ", "doctor: FAIL ")) for l in lines[:-1]),
                        "DM: a line is neither PASS nor FAIL: %r" % lines)
        bad = [l for l in lines if l.startswith("doctor: FAIL verify.sh")]
        self.assertEqual(p.returncode, 1 if bad else 0, "DM: exit %r beside %d verify.sh FAIL lines" % (
            p.returncode, len(bad)))


if __name__ == "__main__":
    unittest.main()
