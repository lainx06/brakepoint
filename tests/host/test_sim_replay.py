"""tests/host/sim_replay.c, the replay driver of host/a6_check.py's rule 9 (T-02, Codex finding B-T02-01, rulings R39
and R40): it compiles against the core headers of the T-02 run commits (git show), and every build gives the same
section for the same input, with a perfect clock and with a run's recorded wall times. Against a committed acceptance
run, its output equals the run's own section line for line."""

import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DRIVER = os.path.join(REPO, "tests", "host", "sim_replay.c")
FIXTURES = os.path.join(REPO, "target", "tests", "fixtures")
RUN = os.path.join(REPO, "docs", "evidence", "T-02", "runs", "sim-20261112T162255Z")
COMMITS = ("2eaa949", "7f579c5", "HEAD")   # R40: the run commits of the acceptance runs, and HEAD


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), check=True, capture_output=True).stdout


def headers(commit, dest):
    os.makedirs(dest)
    for name in git("ls-tree", "--name-only", commit, "target/include/").decode().split():
        with open(os.path.join(dest, os.path.basename(name)), "wb") as f:
            f.write(git("show", "%s:%s" % (commit, name)))


def build(include, exe):
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", include, "-o", exe, DRIVER],
                   check=True, capture_output=True, timeout=120)


def section(serial, name):
    with open(serial, encoding="latin-1") as f:
        text = f.read().replace("\r", "")
    m = re.search(r"(?ms)^=== CRASHLAB BEGIN %s\n(.*?)^=== CRASHLAB END %s rc=0$" % (re.escape(name), re.escape(name)),
                  text)
    return m.group(1).splitlines()


class TestSimReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._t = tempfile.TemporaryDirectory()
        cls.exes = {}
        for c in COMMITS:
            inc = os.path.join(cls._t.name, c, "include")
            headers(c, inc)
            cls.exes[c] = os.path.join(cls._t.name, c, "sim_replay")
            build(inc, cls.exes[c])
        cls.exes["tree"] = os.path.join(cls._t.name, "sim_replay_tree")
        build(os.path.join(REPO, "target", "include"), cls.exes["tree"])

    @classmethod
    def tearDownClass(cls):
        cls._t.cleanup()

    def write(self, name, text):
        path = os.path.join(self._t.name, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def run_all(self, args):
        outs = {}
        for c, exe in self.exes.items():
            r = subprocess.run([exe] + args, capture_output=True, text=True, timeout=60)
            outs[c] = (r.returncode, r.stdout)
        return outs

    def test_every_build_gives_the_same_section(self):
        for scn, log in (("s1.scn", "s1.accept"), ("s3.scn", "s3.accept"), ("s4.scn", "s4.accept")):
            with self.subTest(fixture=scn):
                outs = self.run_all([os.path.join(FIXTURES, scn), os.path.join(FIXTURES, log)])
                self.assertEqual(len(set(outs.values())), 1, sorted(outs))
                self.assertEqual(outs["HEAD"][0], 0)

    def test_recorded_walls_reproduce_a_committed_section(self):
        for name in ("simd.S4-live", "simd.S6"):
            with self.subTest(section=name):
                lines = section(os.path.join(RUN, "serial.log"), name)
                scn = re.search(r"(?m)^SCENARIO .* file=(\S+) ", "\n".join(lines)).group(1)
                log = self.write(name + ".log", "".join(l + "\n" for l in lines if l.startswith(("WRITER", "ACCEPT"))))
                walls = self.write(name + ".walls", "".join(l.split()[-1] + "\n" for l in lines
                                                            if l.startswith("TRACE ")))
                want = [l for l in lines if l.startswith(("TRACE ", "CONTACT ", "STALL ", "SUMMARY ", "WRITER ",
                                                           "ACCEPT "))]
                for c, (rc, out) in self.run_all([os.path.join(FIXTURES, scn), log, walls, "X"]).items():
                    got = [l for l in out.splitlines() if l.startswith(("TRACE ", "CONTACT ", "STALL ", "SUMMARY ",
                                                                         "WRITER ", "ACCEPT "))]
                    self.assertEqual((rc, got), (0, want), c)

    def test_bad_walls_are_refused(self):
        log = os.path.join(FIXTURES, "s1.accept")
        short = self.write("short.walls", "1000000000\n1010000000\n")
        r = subprocess.run([self.exes["tree"], os.path.join(FIXTURES, "s1.scn"), log, short], capture_output=True,
                           text=True, timeout=60)
        self.assertEqual(r.returncode, 2)
        self.assertIn("walls for", r.stderr)


if __name__ == "__main__":
    unittest.main()
