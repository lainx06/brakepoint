"""T-01f (plan docs/evidence/T-01f/plan.md 1.3 and section 2, rulings R286-R288): an outside value never becomes sed
or bash program text in host/qemu-run.sh, host/a5-check.sh and verify.sh. Each script runs on a scratch copy (the
qemu-run.sh copy and pinned fake QEMU of tests/host/test_qemu_run.py; a scratch repository of
tests/host/scratch_repo.py for a5-check.sh), or, for verify.sh, in this checkout writing only into a test folder (as
tests/host/test_verify_sh.py runs it). Every script runs with an environment built for the test, never the caller's.

  FB1   Codex qemu_home_sed: qemu-run.sh with HOME holding a sed `e` command (T-01e D1h's form)
  FB1c  control: qemu-run.sh with a plain HOME that holds the fake SDP: env.txt writes it as ~
  FB1a  a5-check.sh's scrub() with that HOME (an untracked file gives it a line to read)
  FB1l  a5-check.sh with a planted `id` whose login holds a sed `e` command, and one absolute-path finding
  FB1lc control: a plain planted login: the finding's file name is shown with <login>
  FB1w  a5-check.sh with the login `a.c`: the word `abc` in a tracked file and a tracked .kev is not the login
  FB1v  verify.sh with python3 found in a folder whose name holds $(...)
Red on the start commit 214db3d for the named reason, green after; FB1c and FB1lc pass on both. Every failure message
starts with its tag."""

import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import test_qemu_run as tqr  # noqa: E402  (its Scratch only: imported as a module, so its tests are not run here)
from scratch_repo import ScratchRepo  # noqa: E402

ITEM4 = "no absolute paths, login name or git e-mail in tracked files"
ITEM4B = "no home folder or login name in tracked trace files (read as bytes)"
KEV = "docs/evidence/T-02/runs/lab-20261114T000000Z/ktrace/C6.kev"


def sed_home(marker):
    """T-01e D1h's HOME: sed's program `s#HOME#~#g` becomes s#/h#b# ; e touch MARKER;s#c#~#g"""
    return "/h#b#;e touch %s;s#c" % marker


def abs_text():
    """a line holding a home-folder path, built here so this file does not hold A5's pattern (P-01's lesson)"""
    return "see /ho" + "me/someone/notes\n"


class Markers(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = self._t.name
        self.markers = os.path.join(self.root, "markers")
        os.makedirs(self.markers)

    def tearDown(self):
        self._t.cleanup()

    def marker(self, name):
        return os.path.join(self.markers, name)


class FB1(Markers):
    """host/qemu-run.sh's scrub()"""

    def run_qemu(self, s, home):
        env = {"PATH": s.bin + ":/usr/bin:/bin", "HOME": home, "LC_ALL": "C", "QNX_HOST": s.qnx_host,
               "FAKE_MODE": "clean", "FAKE_DUMP_NAME": "hello", "FAKE_DUMP_FILE": s.payload,
               "FAKE_EXEC_LOG": s.exec_log}
        p = subprocess.run([os.path.join(s.repo, "host", "qemu-run.sh"), "--mode", "headless", "--accel", "tcg",
                            "--runs-dir", tqr.RUNS_DIR, "--suite", "boot-test", "--timeout", "30"], env=env,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)
        return p.returncode, p.stdout + p.stderr

    def evidence(self, s, out):
        for l in out.split("\n"):
            if "evidence in " in l:
                return os.path.join(s.repo, l.split("evidence in ", 1)[1].strip())
        return None

    def test_fb1_qemu_home_sed(self):
        s = tqr.Scratch(os.path.join(self.root, "q"))
        m = self.marker("fb1")
        rc, out = self.run_qemu(s, sed_home(m))
        self.assertFalse(os.path.exists(m), "FB1: HOME's text ran as code in qemu-run.sh (marker made; exit %d)" % rc)
        self.assertEqual(rc, 0, "FB1: qemu-run.sh with that HOME did not end COMPLETE\n" + out[-3000:])
        ev = self.evidence(s, out)
        self.assertTrue(ev and os.path.isfile(os.path.join(ev, "env.txt")), "FB1: no env.txt in the evidence\n" + out)

    def test_fb1c_a_plain_home_is_written_as_tilde(self):
        s = tqr.Scratch(os.path.join(self.root, "q"))
        home = os.path.realpath(s.home)
        rc, out = self.run_qemu(s, home)
        self.assertEqual(rc, 0, "FB1c: qemu-run.sh failed\n" + out[-3000:])
        with open(os.path.join(self.evidence(s, out), "env.txt"), encoding="utf-8") as f:
            env_txt = f.read()
        self.assertIn("(from ~/sdp/.packages/metadata/", env_txt, "FB1c: env.txt does not write the home folder as "
                      "~\n" + env_txt)
        self.assertNotIn(home, env_txt, "FB1c: env.txt holds the home folder's path")


class FB1A5(Markers):
    """host/a5-check.sh's scrub() and its login name"""

    def setUp(self):
        super().setUp()
        self.r = ScratchRepo(os.path.join(self.root, "s"), minimal_env=True)

    def a5(self, env=None):
        p = subprocess.run(["/bin/bash", self.r.path("host/a5-check.sh")], cwd=self.r.repo, env=self.r.env(env),
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        return p.returncode, p.stdout + p.stderr

    def login(self, name):
        self.r.plant("id", "#!/bin/sh\n[ \"$1\" = -un ] && { printf '%%s\\n' '%s'; exit 0; }\nexec /usr/bin/id \"$@\"\n"
                     % name)

    def commit_file(self, rel, data):
        p = self.r.path(rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
        self.r.git("add", "-f", rel)
        self.r.commit("a file for the test")

    def test_fb1a_home_holding_a_sed_command(self):
        m = self.marker("fb1a")
        self.r.write("notes.txt", "untracked: item 1 has a line to show\n")
        rc, out = self.a5({"HOME": sed_home(m)})
        self.assertFalse(os.path.exists(m), "FB1a: HOME's text ran as code in a5-check.sh (marker made; exit %d)" % rc)
        self.assertIn("FAIL  git status --porcelain is empty", out, "FB1a: A5's first item did not print\n" + out)
        self.assertIn("?? notes.txt", out, "FB1a: item 1's detail is not shown\n" + out)

    def test_fb1l_a_login_holding_a_sed_command(self):
        m = self.marker("fb1l")
        self.login("x/x/;e touch %s;s/x" % m)
        self.commit_file("docs/finding.txt", abs_text().encode())
        rc, out = self.a5()
        self.assertFalse(os.path.exists(m), "FB1l: the login name ran as code in a5-check.sh (marker made; exit %d)"
                         % rc)
        self.assertIn("      docs/finding.txt: abs_path on 1 line(s)", out.split("\n"),
                      "FB1l: item 4's finding is not shown\n" + out)

    def test_fb1lc_a_plain_login_is_shown_as_login(self):
        self.login("zqlogin")
        self.commit_file("docs/zqlogin.txt", abs_text().encode())
        rc, out = self.a5()
        self.assertIn("      docs/<login>.txt: abs_path on 1 line(s)", out.split("\n"),
                      "FB1lc: the login name in the finding is not shown as <login>\n" + out)

    def test_fb1w_the_login_is_a_fixed_string(self):
        self.login("a.c")
        self.commit_file("docs/w.txt", b"the word abc is not the login\n")
        self.commit_file(KEV, b"\x00abc\x00")
        rc, out = self.a5()
        lines = out.split("\n")
        self.assertNotIn("      docs/w.txt: login on 1 line(s)", lines, "FB1w: the login a.c was read as a pattern: "
                         "docs/w.txt's word abc counted as the login (item 4)")
        self.assertNotIn("      %s: home folder on 0 line(s), login name on 1 line(s)" % KEV, lines,
                         "FB1w: the login a.c was read as a pattern in the .kev (item 4b)")
        self.assertIn("PASS  " + ITEM4B, lines, "FB1w: item 4b did not pass\n" + out)


class FB1V(Markers):
    """verify.sh's python3 wrapper"""

    def test_fb1v_python3_in_a_folder_holding_shell_code(self):
        m = self.marker("fb1v")
        folder = os.path.join(self.root, "py$(touch %s)" % m)
        os.makedirs(folder)
        os.symlink("/usr/bin/python3", os.path.join(folder, "python3"))
        home, tmp = os.path.join(self.root, "home"), os.path.join(self.root, "tmp")
        os.makedirs(home)
        os.makedirs(tmp)
        runs = os.path.join(self.root, "runs.txt")
        with open(runs, "w", encoding="utf-8") as f:
            f.write("bad\n")
        p = subprocess.run(["/bin/bash", os.path.join(REPO, "verify.sh"), "--evidence-only", "--runs", runs],
                           cwd=REPO, env={"PATH": folder + ":/usr/bin:/bin", "HOME": home, "LC_ALL": "C",
                                          "TMPDIR": tmp},
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
        out = p.stdout + p.stderr
        self.assertFalse(os.path.exists(m), "FB1v: the python3 folder's name ran as code in verify.sh's wrapper "
                         "(marker made; exit %d)" % p.returncode)
        self.assertEqual(p.returncode, 2, "FB1v: verify.sh exited %d\n%s" % (p.returncode, out[-3000:]))
        self.assertIn("verify.sh: bad line in %s (needs 7 fields" % runs, out, "FB1v: no bad-line message\n" + out)
        self.assertEqual(os.listdir(tmp), [], "FB1v: verify.sh left files in its TMPDIR")


if __name__ == "__main__":
    unittest.main()
