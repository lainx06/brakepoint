"""T-01f (plan docs/evidence/T-01f/plan.md section 2, rulings R286-R288): t01e-r1's ignore_errors, no_caller_qemu,
traceprinter_link and elf_overflow probes and the builder's cases, re-run with this repository's Makefile and host
scripts in a scratch repository with the fake SDP (tests/host/scratch_repo.py), never on the real tree; no QEMU
(host/qemu-run.sh is a fake that logs, where a run target is run). Every scratch repository runs with an environment
built for the test (ScratchRepo(minimal_env=True)); its parent make is /usr/bin/make started with argv[0] `make`; a
variable from the environment is set from Python.

  FA1   Codex ignore_errors: MAKEFLAGS=-i from the environment; make target
  FA1f  each refused letter (e i n q t p) in four forms; make target     FA1m  -e -i -n together
  FA1c  MAKEFLAGS=-i on make's command line   FA1e  --eval, -E and MAKEFLAGS=--eval   FA1p  make -p help
  FA1k  control: honest flags and an input on the command line
  FA2   Codex no_caller_qemu: make qemu, MAKEFLAGS=-e     FA2i  MAKEFLAGS=-i, the runner exits 7
  FA2c  make -o card-check qemu QCCFLAGS=-DX (make-caller in qemu's own recipe)
  FA2r  the same for the nine other recipes that gain make-caller
  FC2   Codex traceprinter_link: the target tree's usr/bin a link out; make image PROFILE=trace
  FC2q  $QNX_HOST/usr/bin a link out; make target    FC2m  host/common/bin a link out; make image PROFILE=none
  FE1m  a qcc writing Codex's overflowing header; make target
Red on the start commit 214db3d for the named reason, green after; FA1k passes on both. Every failure message starts
with its tag."""

import os
import re
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "host"))
import build_tools  # noqa: E402
from scratch_repo import FAKE_QCC, QNX_INTERP, ScratchRepo  # noqa: E402

FAKE_RUNNER = '#!/bin/sh\necho "runner $* make_cmd=$CRASHLAB_MAKE_CMD" >> "@LOG@"\nexit @RC@\n'
END = "make stopped while reading the Makefile (T-01f scope 1)"
CALLER_LINES = ("build_tools: refusing: the caller's make (T-01d):",
                "  the variable QCCFLAGS is set on the command line and is not an input (the inputs: PROFILE MUTANT "
                "SECPOL_MODE CTRL NAME RUN RUN_DIR)")
SCOPE4 = "a link inside the SDP leads elsewhere (T-01f scope 4)"


def letters_text(cs):
    """the parse-time refusal's text for the refused letters cs (plan 1.1), with make-caller's reasons"""
    return "refusing: %s %s" % (" ".join("the make flag -%s is refused: it %s;" % (c, build_tools.REFUSED_LETTERS[c])
                                         for c in cs), END)


CMDLINE_TEXT = "refusing: MAKEFLAGS is set on make's command line; " + END
EVAL_TEXT = "refusing: the make flag --eval is refused: its text is the caller's make code; " + END


def lines_of(out):
    return [l[:-1] if l.endswith("\r") else l for l in out.split("\n")]


def make_error(out, text):
    """make's own line for a parse-time $(error): Makefile:<n>: *** <text>.  Stop."""
    pat = re.compile(r"^Makefile:[0-9]+: \*\*\* " + re.escape(text) + r"\.  Stop\.$")
    return any(pat.match(l) for l in lines_of(out))


def codex_header(vaddr=0xffffffffffffffff, entry=0xffffffffffffffff, filesz=64, memsz=64):
    """scratch_repo.qnx_elf_header's layout (PT_INTERP, then one PT_LOAD with read and execute) with this entry and
    this PT_LOAD's address and sizes: Codex's elf_overflow header by default"""
    path = QNX_INTERP + b"\0"
    phoff = 64 + len(path)
    ident = b"\x7fELF" + bytes([2, 1, 1, 0]) + b"\0" * 8
    eh = ident + struct.pack("<HHIQQQIHHHHHH", 3, 62, 1, entry, phoff, 0, 0, 64, 56, 2, 64, 0, 0)
    ph_interp = struct.pack("<IIQQQQQQ", 3, 4, 64, 64, 64, len(path), len(path), 1)
    ph_load = struct.pack("<IIQQQQQQ", 1, 5, 0, vaddr, vaddr, filesz, memsz, 0x1000)
    return eh + path + ph_interp + ph_load


class Case(unittest.TestCase):
    longMessage = False   # each message starts with its tag (CLAUDE.md, T-04c)

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = self._t.name
        self.r = ScratchRepo(os.path.join(self.root, "s"), minimal_env=True)
        self.logs = os.path.join(self.root, "logs")
        os.makedirs(self.logs)

    def tearDown(self):
        self._t.cleanup()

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

    def make(self, *args, env=None):
        return self.r.make(*args, extra_env=env)

    def exists(self, rel):
        return os.path.lexists(self.r.path(rel))

    def commit(self, msg="t01f"):
        self.r.git("add", "-A")
        self.r.commit(msg)

    def logging_qcc(self):
        self.r.tool("qcc", FAKE_QCC.replace("out='' src=''", 'echo "qcc $*" >> "%s"\nout=\'\' src=\'\'' % self.log("qcc")))

    def honest_target(self, tag):
        rc, out = self.make("target")
        self.assertEqual(rc, 0, "%s: the honest make target failed\n%s" % (tag, out[-4000:]))

    def fake_runner(self, rc=0):
        self.r.write("host/qemu-run.sh", FAKE_RUNNER.replace("@LOG@", self.log("runner")).replace("@RC@", str(rc)))
        os.chmod(self.r.path("host/qemu-run.sh"), 0o755)
        self.commit("fake runner")

    def link_out(self, folder, name):
        """move folder out of the SDP and leave a link to it in its place (the same files, so every descriptor
        digest still matches)"""
        out = os.path.join(self.root, "outside-" + name)
        os.rename(folder, out)
        os.symlink(out, folder)
        return out

    def sdp_shown(self):
        """the SDP folder's real path as build_tools prints it (tilde(), with this repository's HOME)"""
        real = os.path.realpath(self.r.sdp)
        home = self.r.home.rstrip("/")
        return "~" + real[len(home):] if real == home or real.startswith(home + "/") else real


class FA1(Case):
    """Scope 1 (R286 A1): the flags make-caller refuses are refused while make reads the Makefile."""

    def test_fa1_ignore_errors(self):
        self.logging_qcc()
        rc, out = self.make("target", env={"MAKEFLAGS": "-i"})
        self.assertEqual(rc, 2, "FA1: make target with MAKEFLAGS=-i exited %d, not 2 (make-caller's refusal "
                         "ignored: %s; a stamp: %s)\n%s" % (rc, "the caller's make" in out,
                                                            self.exists("build/target/build-stamp.txt"), out[-3000:]))
        self.assertTrue(make_error(out, letters_text("i")), "FA1: no parse-time -i line\n" + out[-3000:])
        self.assertNotIn("the caller's make", out, "FA1: make-caller ran (a recipe started)")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "FA1: a stamp was written")
        self.assertEqual(self.lines("qcc"), [], "FA1: qcc ran")

    def test_fa1f_each_refused_letter_in_four_forms(self):
        self.logging_qcc()
        for c in "einqtp":
            for form, args, env in (("-%s on the command line" % c, ["-" + c], {}),
                                    ("MAKEFLAGS=-%s" % c, [], {"MAKEFLAGS": "-" + c}),
                                    ("MAKEFLAGS=%s" % c, [], {"MAKEFLAGS": c}),
                                    ("GNUMAKEFLAGS=-%s" % c, [], {"GNUMAKEFLAGS": "-" + c})):
                with self.subTest(form=form):
                    self.clear("qcc")
                    rc, out = self.make(*(args + ["target"]), env=env)
                    self.assertEqual(rc, 2, "FA1f: make target with %s exited %d, not 2\n%s" % (form, rc, out[-2000:]))
                    self.assertTrue(make_error(out, letters_text(c)),
                                    "FA1f: no parse-time -%s line with %s (the refusal came from a recipe: %s)\n%s"
                                    % (c, form, "the caller's make" in out, out[-2000:]))
                    self.assertFalse(self.exists("build/target/build-stamp.txt"), "FA1f: a stamp with %s" % form)
                    self.assertEqual(self.lines("qcc"), [], "FA1f: qcc ran with %s" % form)

    def test_fa1m_three_refused_letters(self):
        rc, out = self.make("-e", "-i", "-n", "target")
        self.assertEqual(rc, 2, "FA1m: make -e -i -n target exited %d, not 2\n%s" % (rc, out[-3000:]))
        self.assertTrue(make_error(out, letters_text("ein")), "FA1m: no parse-time line naming -e, -i, -n\n" + out[-3000:])

    def test_fa1c_makeflags_on_the_command_line(self):
        self.logging_qcc()
        rc, out = self.make("target", "MAKEFLAGS=-i")
        self.assertEqual(rc, 2, "FA1c: make target MAKEFLAGS=-i exited %d, not 2\n%s" % (rc, out[-3000:]))
        self.assertTrue(make_error(out, CMDLINE_TEXT), "FA1c: no parse-time command-line line\n" + out[-3000:])
        self.assertEqual(self.lines("qcc"), [], "FA1c: qcc ran")

    def test_fa1e_eval_in_three_forms(self):
        for form, args, env in (("--eval", ["--eval=X:=1"], {}), ("-E", ["-E", "X:=1"], {}),
                                ("MAKEFLAGS=--eval", [], {"MAKEFLAGS": "--eval=X:=1"})):
            with self.subTest(form=form):
                rc, out = self.make(*(args + ["target"]), env=env)
                self.assertEqual(rc, 2, "FA1e: make target with %s exited %d, not 2\n%s" % (form, rc, out[-2000:]))
                self.assertTrue(make_error(out, EVAL_TEXT), "FA1e: no parse-time --eval line with %s (the refusal "
                                "came from a recipe: %s)\n%s" % (form, "the caller's make" in out, out[-2000:]))
                self.assertFalse(self.exists("build/target/build-stamp.txt"), "FA1e: a stamp with %s" % form)

    def test_fa1p_p_on_help(self):
        rc, out = self.make("-p", "help")
        self.assertEqual(rc, 2, "FA1p: make -p help exited %d, not 2 (help's lines printed: %s)"
                         % (rc, "Outside the sandbox (R1):" in out))
        self.assertTrue(make_error(out, letters_text("p")), "FA1p: no parse-time -p line\n" + out[-2000:])
        self.assertNotIn("Outside the sandbox (R1):", out, "FA1p: help's recipe ran")
        self.assertNotIn("CRASHLAB_MK_INPUTS", out, "FA1p: make read the Makefile past the block (its database "
                         "names CRASHLAB_MK_INPUTS)")

    def test_fa1k_honest_flags_pass(self):
        for args in (["-s"], ["-k"], ["-j2"], ["--trace"], ["--warn-undefined-variables"], ["PROFILE=none"]):
            with self.subTest(args=" ".join(args)):
                rc, out = self.make(*(args + ["target"]))
                self.assertEqual(rc, 0, "FA1k: make %s target failed\n%s" % (" ".join(args), out[-3000:]))
                self.assertTrue(self.exists("build/target/build-stamp.txt"), "FA1k: no stamp with %s" % args)


class FA2(Case):
    """Scope 2 (R286 A2): make-caller is the first command of every recipe."""

    def test_fa2_no_caller_qemu(self):
        self.fake_runner()
        rc, out = self.make("qemu", env={"MAKEFLAGS": "-e"})
        self.assertEqual(self.lines("runner"), [], "FA2: make qemu with MAKEFLAGS=-e started the runner (exit %d)"
                         % rc)
        self.assertEqual(rc, 2, "FA2: make qemu with MAKEFLAGS=-e exited %d, not 2\n%s" % (rc, out[-3000:]))
        self.assertTrue(make_error(out, letters_text("e")), "FA2: no parse-time -e line\n" + out[-3000:])

    def test_fa2i_ignore_errors_qemu(self):
        self.fake_runner(rc=7)
        rc, out = self.make("qemu", env={"MAKEFLAGS": "-i"})
        self.assertEqual(rc, 2, "FA2i: make qemu with MAKEFLAGS=-i exited %d, not 2 (the runner, which exits 7, ran "
                         "%d times)\n%s" % (rc, len(self.lines("runner")), out[-3000:]))
        self.assertEqual(self.lines("runner"), [], "FA2i: the runner ran")

    def test_fa2c_qemus_own_recipe(self):
        self.fake_runner()
        rc, out = self.make("-o", "card-check", "qemu", "QCCFLAGS=-DX")
        self.assertEqual(self.lines("runner"), [], "FA2c: make -o card-check qemu QCCFLAGS=-DX started the runner "
                         "(exit %d; qemu's recipe has no make-caller)" % rc)
        for line in CALLER_LINES:
            self.assertIn(line, lines_of(out), "FA2c: no make-caller line %r\n%s" % (line, out[-3000:]))
        self.assertNotEqual(rc, 0, "FA2c: make exited 0")

    def test_fa2r_the_other_recipes(self):
        tests_run = os.path.join(self.r.repo, "tests", "host", "run.py")
        os.makedirs(os.path.dirname(tests_run))
        with open(tests_run, "w", encoding="utf-8") as f:
            f.write("open(%r, 'a').write('run.py ran\\n')\n" % self.log("run-py"))
        sentinel = self.r.path("build/sentinel")

        def effect(target, rc, out):
            if target == "help":
                return any(l.startswith("Outside the sandbox (R1):") for l in lines_of(out))
            if target == "check-prereqs":
                return any(l.startswith("qcc ") for l in lines_of(out))
            if target == "card-check":
                return rc == 0
            if target == "matrix-judge":
                return "no run folder" in out
            if target == "host-test":
                return bool(self.lines("run-py"))
            if target == "hero-test":
                return any(l.startswith("hero-test:") for l in lines_of(out))
            if target == "a5-check":
                return self.exists("build/a5/a5.txt")
            if target == "a6-check":
                return self.exists("build/a6")
            if target == "clean":
                return not os.path.exists(sentinel)
            raise AssertionError("FA2r: no effect for %s" % target)

        for target, pre, post in (("help", [], []), ("check-prereqs", [], []), ("card-check", [], []),
                                  ("matrix-judge", ["-o", "card-check"], ["RUN=matrix-x-20261120T120000Z"]),
                                  ("host-test", [], []), ("hero-test", [], []), ("a5-check", [], []),
                                  ("a6-check", [], []), ("clean", [], [])):
            with self.subTest(target=target):
                os.makedirs(os.path.dirname(sentinel), exist_ok=True)
                open(sentinel, "w").close()
                rc, out = self.make(*(pre + [target] + post + ["QCCFLAGS=-DX"]))
                self.assertFalse(effect(target, rc, out), "FA2r: make %s QCCFLAGS=-DX ran its recipe (exit %d; no "
                                 "make-caller first)\n%s" % (target, rc, out[-1500:]))
                for line in CALLER_LINES:
                    self.assertIn(line, lines_of(out), "FA2r: make %s: no make-caller line %r" % (target, line))
                self.assertNotEqual(rc, 0, "FA2r: make %s exited 0" % target)


class FC2(Case):
    """Scope 4 (R286 C2): each checked SDP file's real path is the SDP folder's real path and its descriptor path."""

    def line(self, name, shown, rel):
        return "build_tools: refusing: %s (%s): its real path is not %s/%s: %s" % (name, shown, self.sdp_shown(), rel,
                                                                                SCOPE4)

    def test_fc2_traceprinter_link(self):
        self.honest_target("FC2")
        self.link_out(os.path.dirname(self.r.traceprinter), "target-bin")
        rc, out = self.make("image", "PROFILE=trace")
        staged = self.exists("build/image/stage/bin/traceprinter")
        self.assertNotEqual(rc, 0, "FC2: make image PROFILE=trace exited 0 with the target tree's usr/bin a link out "
                            "of QNX_TARGET (traceprinter staged: %s)" % staged)
        want = self.line("traceprinter", "<QNX_TARGET>/x86_64/usr/bin/traceprinter",
                         "target/qnx/x86_64/usr/bin/traceprinter")
        self.assertIn(want, lines_of(out), "FC2: no line %r\n%s" % (want, out[-3000:]))
        self.assertFalse(self.exists("build/deploy-manifest.txt"), "FC2: a manifest was written")

    def test_fc2q_qnx_host_usr_bin_a_link_out(self):
        self.logging_qcc()
        self.link_out(self.r.sdp_bin, "usr-bin")
        rc, out = self.make("target")
        self.assertNotEqual(rc, 0, "FC2q: make target exited 0 with $QNX_HOST/usr/bin a link out of the SDP (qcc ran "
                            "%d times)" % len(self.lines("qcc")))
        want = self.line("qcc", "<QNX_HOST>/usr/bin/qcc", "host/linux/x86_64/usr/bin/qcc")
        self.assertIn(want, lines_of(out), "FC2q: no line %r\n%s" % (want, out[-3000:]))
        self.assertEqual(self.lines("qcc"), [], "FC2q: qcc ran")

    def test_fc2m_common_bin_a_link_out(self):
        self.honest_target("FC2m")
        self.link_out(self.r.sdp_common_bin, "common-bin")
        rc, out = self.make("image", "PROFILE=none")
        self.assertNotEqual(rc, 0, "FC2m: make image PROFILE=none exited 0 with host/common/bin a link out of the SDP")
        want = self.line("mkqnximage", "<QNX_HOST>/../../common/bin/mkqnximage", "host/common/bin/mkqnximage")
        self.assertIn(want, lines_of(out), "FC2m: no line %r\n%s" % (want, out[-3000:]))
        self.assertFalse(self.exists("build/deploy-manifest.txt"), "FC2m: a manifest was written")


class FE1(Case):
    """Scope 5 (R286 E1): a PT_LOAD whose address plus memory size passes 2^64."""

    def test_fe1m_make_target_with_codexs_header(self):
        with open(self.r.elf, "wb") as f:
            f.write(codex_header())
        rc, out = self.make("target")
        self.assertNotEqual(rc, 0, "FE1m: make target exited 0 with Codex's header (vaddr and entry "
                            "0xffffffffffffffff, 64 bytes; a stamp: %s)" % self.exists("build/target/build-stamp.txt"))
        for prog in ("hello", "simd"):
            want = "elf_check %s PT_LOAD 1: p_vaddr 0xffffffffffffffff + p_memsz 64 passes the end of the 64-bit " \
                   "address space" % prog
            self.assertIn(want, lines_of(out), "FE1m: no line %r\n%s" % (want, out[-3000:]))
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "FE1m: a stamp was written")


if __name__ == "__main__":
    unittest.main()
