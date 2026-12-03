"""T-01e (plan docs/evidence/T-01e/plan.md section 2, ruling R282): t01d-r1's childmake, oldbuild and card probes
(R280's B1, B2, C1), re-run with this repository's Makefile and host scripts in a scratch repository with the fake SDP
(tests/host/scratch_repo.py), never on the real tree; no QEMU (host/qemu-run.sh is a fake that logs, where a run target
is run). Every scratch repository runs with an environment built for the test (ScratchRepo(minimal_env=True): named
variables only, R282 condition 3), and its parent make is /usr/bin/make started with argv[0] `make`.

  B1   a logging make first on PATH; make deploy PROFILE=none   B1r  the same, through boot-test, sim and lab
  B1s  a listed copy of /usr/bin/make as the SDP's make, first on PATH; make deploy PROFILE=none
  B1p  CRASHLAB_MK_PARENT_MAKE naming another make; make target
  B2   target/hello/hello.c changed after make target; make -o target target image PROFILE=none
  B2a  that change marked assume-unchanged; make image          B2d  README changed after make target; make image
  C1   a committed locks/card holding $(...); make boot-test    C1b  the backtick form; make sim
  C1o  make -o card-check lab with the $(...) card               C1t  each other target that uses the card
  C1w  control: a loop card id (SP-01): help prints it; boot-test refused by card-check's T rule
  NR   R283 Q3: a home .bashrc that leaves a marker; make target with stdin a socket, then with SSH_CLIENT set
Red on the start commit f3b2e38 for the named reason (the first failure line of each test), green after; C1w passes
on both. Every failure message starts with its tag."""

import hashlib
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from scratch_repo import FAKE_QCC, ScratchRepo, kv, planted  # noqa: E402

FAKE_RUNNER = '#!/bin/sh\necho "runner $* make_cmd=$CRASHLAB_MAKE_CMD" >> "@LOG@"\n'
SYSTEM_MAKE = "/usr/bin/make"
CTRL = "docs/evidence/T-04b/agent/plain.c"
SRC = '#include "x.h"\nint main(void) { return X; }\n'


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class Case(unittest.TestCase):
    longMessage = False   # each message starts with its tag (CLAUDE.md, T-04c)

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = self._t.name
        self.r = ScratchRepo(os.path.join(self.root, "s"), minimal_env=True)
        self.logs = os.path.join(self.root, "logs")
        self.markers = os.path.join(self.root, "markers")
        os.makedirs(self.logs)
        os.makedirs(self.markers)

    def tearDown(self):
        self._t.cleanup()

    # --- helpers (T-01d's Case, on a minimal_env repository) ---
    def log(self, name):
        return os.path.join(self.logs, name + ".log")

    def lines(self, name):
        p = self.log(name)
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()

    def clear(self, *names):
        for n in names:
            open(self.log(n), "w").close()

    def marker(self, name):
        return os.path.join(self.markers, name)

    def make(self, *args, env=None):
        return self.r.make(*args, extra_env=env)

    def exists(self, rel):
        return os.path.lexists(self.r.path(rel))

    def commit(self, msg="t01e"):
        self.r.git("add", "-A")
        self.r.commit(msg)

    def logging_qcc(self):
        self.r.tool("qcc", FAKE_QCC.replace("out='' src=''", 'echo "qcc $*" >> "%s"\nout=\'\' src=\'\'' % self.log("qcc")))

    def honest_target(self, tag):
        rc, out = self.make("target")
        self.assertEqual(rc, 0, "%s: the honest make target failed\n%s" % (tag, out[-4000:]))

    def fake_runner(self):
        self.r.write("host/qemu-run.sh", FAKE_RUNNER.replace("@LOG@", self.log("runner")))
        os.chmod(self.r.path("host/qemu-run.sh"), 0o755)
        self.r.write("target/tests/fixtures/a.scn", "scenario a\n")
        self.commit("fake runner, one fixture")

    def plant_make(self):
        self.r.plant("make", planted("make", self.log("make")))

    def refused(self, tag, rc, out, why, *needles):
        self.assertNotEqual(rc, 0, "%s: make exited 0 (%s)\n%s" % (tag, why, out[-4000:]))
        for n in needles:
            self.assertIn(n, out, "%s: the refusal does not name %s\n%s" % (tag, n, out[-4000:]))

    def stamp_from_system_make(self, tag):
        self.assertTrue(self.exists("build/target/build-stamp.txt"), "%s: no build stamp" % tag)
        s = kv(self.r.stamp())
        self.assertEqual(s.get("make_path"), SYSTEM_MAKE, "%s: the stamp's make_path is %r" % (tag, s.get("make_path")))
        self.assertEqual(s.get("make_sha256"), sha256_file(SYSTEM_MAKE),
                         "%s: the stamp's make_sha256 is not /usr/bin/make's file's" % tag)
        self.assertEqual(s.get("make_source"), "system", "%s: the stamp's make_source is %r" % (tag, s.get("make_source")))

    def card(self, text, folder=None):
        self.r.write("locks/card", text)
        if folder:
            self.r.write("docs/evidence/%s/plan.md" % folder, "scratch card folder\n")
        self.commit("card")


# --- B1: every $(MAKE) runs the parent's checked make (plan 1.1) ---
class B1(Case):
    def test_b1_a_make_planted_first_on_path(self):
        self.plant_make()
        rc, out = self.make("deploy", "PROFILE=none")
        ran = self.lines("make")
        self.assertEqual(ran, [], "B1: the planted make ran %d times (make deploy's sub-makes looked make up on "
                         "PATH): %r" % (len(ran), ran))
        self.assertEqual(rc, 0, "B1: an honest make deploy PROFILE=none failed\n" + out[-4000:])
        self.stamp_from_system_make("B1")
        self.assertTrue(self.exists("build/deploy-manifest.txt"), "B1: no manifest")

    def test_b1r_the_run_targets_with_a_planted_make(self):
        self.fake_runner()
        self.plant_make()
        for target, suite in (("boot-test", "boot-test"), ("sim", "sim"), ("lab", "lab")):
            with self.subTest(target=target):
                self.clear("make", "runner")
                rc, out = self.make(target)
                ran = self.lines("make")
                self.assertEqual(ran, [], "B1r: make %s: the planted make ran %d times: %r" % (target, len(ran), ran))
                self.assertEqual(rc, 0, "B1r: an honest make %s failed\n%s" % (target, out[-4000:]))
                runs = self.lines("runner")
                self.assertEqual(len(runs), 1, "B1r: make %s reached the runner %d times: %r" % (target, len(runs),
                                                                                               runs))
                self.assertIn("--suite %s " % suite, runs[0] + " ", "B1r: %r" % runs)
                self.stamp_from_system_make("B1r")

    def test_b1s_the_sdps_make_first_on_path(self):
        sdp_make = os.path.join(self.r.sdp_bin, "make")
        shutil.copy2(SYSTEM_MAKE, sdp_make)   # a listed copy: make-id accepts it as the SDP's make
        self.r.write_descriptor()
        rc, out = self.make("deploy", "PROFILE=none")
        self.assertEqual(rc, 0, "B1s: make deploy PROFILE=none failed\n" + out[-4000:])
        s = kv(self.r.stamp())
        self.assertEqual(s.get("make_source"), "system", "B1s: the stamp says make_source=%s (make target ran the "
                         "make found on PATH, not the parent's /usr/bin/make)" % s.get("make_source"))
        self.stamp_from_system_make("B1s")

    def test_b1p_a_parent_identity_that_is_not_this_make(self):
        self.logging_qcc()
        env = {"CRASHLAB_MK_PARENT_MAKE": "0" * 64 + " " + SYSTEM_MAKE}
        rc, out = self.make("target", env=env)
        self.assertNotEqual(rc, 0, "B1p: make exited 0 (CRASHLAB_MK_PARENT_MAKE names a make that is not this one; "
                            "nothing reads it)\n" + out[-4000:])
        # T-01f (scope 6, R285): make-caller's exact refusal lines, not a word of them
        got = [l[:-1] if l.endswith("\r") else l for l in out.split("\n")]
        for want in ("build_tools: refusing: the caller's make (T-01d):",
                     "  this make is not the file its parent make checked (CRASHLAB_MK_PARENT_MAKE): run the build "
                     "with one make, from the top"):
            self.assertIn(want, got, "B1p: no refusal line %r\n%s" % (want, out[-4000:]))
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "B1p: a stamp was written")
        self.assertEqual(self.lines("qcc"), [], "B1p: qcc ran %d times" % len(self.lines("qcc")))


# --- B2: make image refuses a tracked file that differs from HEAD (plan 1.2) ---
README_RE = re.compile(r"(?m)(^|[\s'\"])README([\s'\":]|$)")


class B2(Case):
    def no_image(self, tag):
        self.assertFalse(self.exists("build/image"), "%s: build/image was made" % tag)
        self.assertFalse(self.exists("build/deploy-manifest.txt"), "%s: a manifest was written" % tag)

    def test_b2_a_source_changed_after_make_target(self):
        self.honest_target("B2")
        self.r.append("target/hello/hello.c", "/* changed after make target */\n")
        rc, out = self.make("-o", "target", "target", "image", "PROFILE=none")
        modified = None
        if self.exists("build/deploy-manifest.txt"):
            modified = kv(self.r.manifest()).get("git_modified_tracked_files")
        self.refused("B2", rc, out, "target/hello/hello.c changed after make target; the manifest says "
                     "git_modified_tracked_files=%s" % modified, "target/hello/hello.c")
        self.no_image("B2")

    def test_b2a_a_change_marked_assume_unchanged(self):
        self.honest_target("B2a")
        self.r.append("target/hello/hello.c", "/* changed after make target */\n")
        self.r.git("update-index", "--assume-unchanged", "target/hello/hello.c")
        rc, out = self.make("image", "PROFILE=none")
        self.refused("B2a", rc, out, "target/hello/hello.c changed after make target and marked assume-unchanged",
                     "target/hello/hello.c")
        self.no_image("B2a")

    def test_b2d_a_file_outside_target_changed(self):
        self.honest_target("B2d")
        self.r.append("README", "changed after make target\n")
        rc, out = self.make("image", "PROFILE=none")
        self.refused("B2d", rc, out, "README changed after make target")
        self.assertRegex(out, README_RE, "B2d: the refusal does not name README\n" + out[-4000:])
        self.no_image("B2d")


# --- C1: the card text (plan 1.3) ---
class C1(Case):
    def attack(self, form="dollar", name="card-marker"):
        m = self.marker(name)
        code = "$(touch %s)" % m if form == "dollar" else "`touch %s`" % m
        return "T-02%s\n" % code, m

    def card_refused(self, tag, target, rc, out, m):
        self.assertFalse(os.path.lexists(m), "%s: make %s: the card's text ran as code (marker made; exit %d)" % (
            tag, target, rc))
        self.refused(tag, rc, out, "make %s with a card holding shell code" % target, "locks/card")

    def test_c1_a_card_holding_shell_code(self):
        text, m = self.attack()
        self.card(text)
        self.fake_runner()
        rc, out = self.make("boot-test")
        self.card_refused("C1", "boot-test", rc, out, m)
        self.assertEqual(self.lines("runner"), [], "C1: the runner ran")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "C1: a stamp was written")

    def test_c1b_the_backtick_form(self):
        text, m = self.attack("backtick")
        self.card(text)
        self.fake_runner()
        rc, out = self.make("sim")
        self.card_refused("C1b", "sim", rc, out, m)
        self.assertEqual(self.lines("runner"), [], "C1b: the runner ran")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "C1b: a stamp was written")

    def test_c1o_o_card_check(self):
        text, m = self.attack()
        self.card(text)
        self.fake_runner()
        rc, out = self.make("-o", "card-check", "lab")
        self.card_refused("C1o", "-o card-check lab", rc, out, m)
        self.assertEqual(self.lines("runner"), [], "C1o: the runner ran")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "C1o: a stamp was written")

    def test_c1t_each_target_that_uses_the_card(self):
        text, m = self.attack()
        self.card(text)
        self.fake_runner()
        for args in (("help",), ("a6-check",), ("matrix-judge", "RUN=matrix-x-20261120T120000Z"),
                     ("ktrace-decode", "RUN=lab-20261114T120000Z"), ("qemu",)):
            with self.subTest(target=args[0]):
                if os.path.lexists(m):
                    os.remove(m)
                self.clear("runner")
                rc, out = self.make(*args)
                self.card_refused("C1t", args[0], rc, out, m)
                self.assertEqual(self.lines("runner"), [], "C1t: make %s: the runner ran" % args[0])

    def test_c1w_a_loop_card_id(self):
        self.card("SP-01\n", folder="SP-01")
        self.fake_runner()
        rc, out = self.make("help")
        self.assertEqual(rc, 0, "C1w: make help with the card SP-01 failed\n" + out[-4000:])
        self.assertIn("SP-01", out, "C1w: make help does not print the card SP-01\n" + out[-4000:])
        rc, out = self.make("boot-test")
        self.assertNotEqual(rc, 0, "C1w: make boot-test exited 0 with the card SP-01 (card-check's T rule)\n" +
                            out[-4000:])
        self.assertEqual(self.lines("runner"), [], "C1w: the runner ran")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "C1w: a stamp was written")


class C1Matrix(Case):
    """matrix-ctl with the $(...) card, after an honest make target at the commit holding that card (T-04b's
    MatrixScratch tree, test_matrix_target.py, on a minimal_env repository)."""

    def setUp(self):
        super().setUp()
        for rel in ("host/matrix_input.py", "host/freeze_check.py", "host/evidence.py"):
            self.r.copy_in(rel)
        self.m = self.marker("card-marker")
        self.r.write("locks/card", "T-04b$(touch %s)\n" % self.m)
        self.r.write("locks/ktrace-matrix", "M5\n")
        self.r.write("docs/evidence/T-04b/plan.md", "scratch card folder\n")
        self.r.write("target/controllers/reference.c", SRC)
        self.r.write("target/tests/lab_test.c", SRC)
        self.r.write("target/runner/runner.c", SRC)
        self.r.write("target/runner/ham_setup.c", SRC)   # T-07b (design section (c)): the runner group's new sources
        self.r.write("target/runner/ham_launch.c", SRC)
        self.r.write("target/tests/fixtures/f0.scn", "name=f0\n")
        self.r.write(CTRL, SRC.replace("return X;", "return X + 1;"))
        self.commit("matrix scratch, the card holding shell code")

    def test_c1t_matrix_ctl_after_an_honest_target(self):
        self.honest_target("C1t")
        self.assertFalse(os.path.lexists(self.m), "C1t: make target made the marker (setup)")
        rc, out = self.make("matrix-ctl", "CTRL=%s" % CTRL, "NAME=ctl-x")
        self.assertFalse(os.path.lexists(self.m), "C1t: make matrix-ctl: the card's text ran as code (marker made; "
                         "exit %d)" % rc)
        self.refused("C1t", rc, out, "make matrix-ctl with a card holding shell code", "locks/card")
        self.assertFalse("matrix_ctl_name=" in self.r.stamp(), "C1t: matrix-ctl added its lines to the stamp")


# --- NR: a recipe's bash reads no startup file (R283 Q3) ---
class NR(Case):
    """bash runs /etc/bash.bashrc (Debian's SYS_BASHRC), then ~/.bashrc, for a -c command when it thinks rshd or sshd
    started it: SHLVL unset or 0, and stdin a socket or SSH_CLIENT set (T-01e norc-probe.txt). HOME here holds a
    .bashrc that leaves a marker; on this machine /etc/bash.bashrc stops first (line 7 under -u) with an error line that
    names it. Either one is a startup file run by a recipe's (or the parse-time $(shell)'s) bash."""

    def build_with(self, stdin, env=None):
        marker = self.marker("home-bashrc")
        if os.path.lexists(marker):
            os.remove(marker)
        with open(os.path.join(self.r.home, ".bashrc"), "w", encoding="utf-8") as f:
            f.write('touch "%s"\necho NR_HOME_BASHRC_RAN >&2\n' % marker)
        p = subprocess.run(["make", "--no-print-directory", "target"], executable=SYSTEM_MAKE, cwd=self.r.repo,
                           env=self.r.env(env), stdin=stdin, capture_output=True, text=True, timeout=300)
        out = p.stdout + p.stderr
        startup = [l for l in out.splitlines() if "bashrc" in l or "NR_HOME_BASHRC_RAN" in l]
        return p.returncode, startup, os.path.lexists(marker), out

    def test_nr_a_recipe_reads_no_startup_file(self):
        a, b = socket.socketpair()
        try:
            for why, stdin, env in (("stdin a socket", a, None),
                                    ("SSH_CLIENT set, stdin /dev/null", subprocess.DEVNULL,
                                     {"SSH_CLIENT": "192.0.2.1 22 22"})):
                with self.subTest(case=why):
                    rc, startup, marked, out = self.build_with(stdin, env)
                    self.assertEqual((rc, startup[:1], marked), (0, [], False),
                                     "NR: %s: make target exit %d; a recipe's bash ran a startup file: %d line(s) "
                                     "naming one, the first %r; the home .bashrc's marker %s\n%s"
                                     % (why, rc, len(startup), startup[:1], "made" if marked else "not made",
                                        out[-3000:]))
        finally:
            a.close()
            b.close()


if __name__ == "__main__":
    unittest.main()
