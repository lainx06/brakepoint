"""T-01f (plan docs/evidence/T-01f/plan.md section 2, rulings R286-R288): the parts of the fixes that need no make
run, on data and on a scratch SDP (tests/host/scratch_repo.py), never the real tree. Every program runs with an
environment built for the test (ScratchRepo(minimal_env=True).env()), never the caller's.

  FA1l  the Makefile's parse-time block: its letters and reasons are host/build_tools.py's REFUSED_LETTERS, its
        --eval reason is make-caller's
  FA2s  the Makefile read as text: every recipe's first line is @$(CALLER_CHECK)
  FC2u  sdp-tool for each tool it checks, sdp-target traceprinter, and make-id's check of the SDP's make, each with a
        link below the SDP folder on the file's path
  FC2i  a link below the SDP folder that leads to another folder inside it      FC2w  control: the whole SDP behind a link
  FE1   Codex elf_overflow: elf-check on vaddr and entry 0xffffffffffffffff, 64 bytes
  FE1b  elf_problem() at the edge: an address range that ends at 2^64 passes, one byte more is refused
Red on the start commit 214db3d for the named reason, green after; FC2w passes on both. Every failure message starts
with its tag."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(REPO, "host"))
import build_tools  # noqa: E402
from scratch_repo import ScratchRepo  # noqa: E402
from test_t01f_build_chain import codex_header  # noqa: E402

SCOPE4 = "a link inside the SDP leads elsewhere (T-01f scope 4)"
FAKE_TOOL = "#!/bin/sh\necho fake %s\n"
USR_BIN = ("qcc", "mkifs", "make", "traceprinter", "mkqnx6fsimg", "diskimage", "mkfatfsimg", "secpolcompile")
OPTIONAL = ("mkqnx6fsimg", "diskimage", "mkfatfsimg", "secpolcompile")


def makefile():
    with open(os.path.join(REPO, "Makefile"), encoding="utf-8") as f:
        return f.read()


def recipes(text):
    """(target, its line number, its first recipe line) for every rule of the Makefile that has a recipe"""
    lines = text.split("\n")
    out = []
    for i, l in enumerate(lines):
        m = re.match(r"^([a-z][a-z0-9-]*):(?!=)", l)
        if m and i + 1 < len(lines) and lines[i + 1].startswith("\t"):
            out.append((m.group(1), i + 1, lines[i + 1].strip()))
    return out


class FA1l(unittest.TestCase):
    longMessage = False

    def test_fa1l_the_blocks_letters_and_reasons_are_make_callers(self):
        mk = makefile()
        why = {m.group(1): m.group(2).replace("$$", "$")
               for m in re.finditer(r"(?m)^override CRASHLAB_MK_WHY_([a-z]) := (.*)$", mk)}
        self.assertTrue(why, "FA1l: the Makefile has no parse-time letter reasons (CRASHLAB_MK_WHY_*)")
        self.assertEqual(why, build_tools.REFUSED_LETTERS, "FA1l: the block's letters and reasons differ from "
                         "REFUSED_LETTERS: %r" % why)
        m = re.search(r"(?m)^override CRASHLAB_MK_REFUSED := \$\(strip \$\(foreach c,([a-z ]+),", mk)
        self.assertTrue(m, "FA1l: the block has no letter list")
        self.assertEqual(sorted(m.group(1).split()), sorted(build_tools.REFUSED_LETTERS),
                         "FA1l: the block checks the letters %r" % m.group(1))
        problems = build_tools.flag_problems("s --eval=X:=1")
        self.assertEqual(len(problems), 1, "FA1l: make-caller's --eval problems: %r" % problems)
        self.assertIn("$(error refusing: %s; make stopped while reading the Makefile (T-01f scope 1))" % problems[0],
                      mk, "FA1l: the block's --eval line does not give make-caller's reason %r" % problems[0])


class FA2s(unittest.TestCase):
    longMessage = False

    def test_fa2s_every_recipe_starts_with_make_caller(self):
        rs = recipes(makefile())
        self.assertGreaterEqual(len(rs), 24, "FA2s: the reader found %d recipes" % len(rs))
        bad = ["%s (line %d: %s)" % (t, n, first) for t, n, first in rs if first != "@$(CALLER_CHECK)"]
        self.assertEqual(bad, [], "FA2s: %d recipe(s) do not start with @$(CALLER_CHECK): %s" % (len(bad),
                                                                                              "; ".join(bad)))


class SdpCase(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = self._t.name
        self.r = ScratchRepo(os.path.join(self.root, "s"), minimal_env=True)
        shutil.copy2("/usr/bin/make", os.path.join(self.r.sdp_bin, "make"))   # a listed copy, the SDP's make
        for n in ("traceprinter",) + OPTIONAL:   # the host traceprinter and the optional image tools
            p = os.path.join(self.r.sdp_bin, n)
            with open(p, "w", encoding="utf-8") as f:
                f.write(FAKE_TOOL % n)
            os.chmod(p, 0o755)
        self.r.write_descriptor()

    def tearDown(self):
        self._t.cleanup()

    def tool(self, *args, env=None):
        p = subprocess.run([sys.executable, "-I", "-B", self.r.path("host/build_tools.py")] + list(args),
                           cwd=self.r.repo, env=self.r.env(env), capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def link_out(self, folder, name):
        out = os.path.join(self.root, "outside-" + name)
        os.rename(folder, out)
        os.symlink(out, folder)

    def sdp_shown(self):
        real = os.path.realpath(self.r.sdp)
        home = self.r.home.rstrip("/")
        return "~" + real[len(home):] if real == home or real.startswith(home + "/") else real

    def line(self, name, shown, rel):
        return "build_tools: refusing: %s (%s): its real path is not %s/%s: %s" % (name, shown, self.sdp_shown(), rel,
                                                                                SCOPE4)


class FC2u(SdpCase):
    def test_fc2u_each_usr_bin_tool_through_a_linked_folder(self):
        self.link_out(self.r.sdp_bin, "usr-bin")
        for n in USR_BIN:
            with self.subTest(tool=n):
                args = ["sdp-tool", "--optional", n] if n in OPTIONAL else ["sdp-tool", n]
                rc, out, err = self.tool(*args)
                self.assertEqual(rc, 1, "FC2u: sdp-tool %s passed with $QNX_HOST/usr/bin a link out of the SDP "
                                 "(exit %d)" % (n, rc))
                want = self.line(n, "<QNX_HOST>/usr/bin/" + n, "host/linux/x86_64/usr/bin/" + n)
                self.assertEqual(err.rstrip("\n").split("\n")[-1], want, "FC2u: sdp-tool %s: %r" % (n, err))

    def test_fc2u_mkqnximage_through_a_linked_folder(self):
        self.link_out(self.r.sdp_common_bin, "common-bin")
        rc, out, err = self.tool("sdp-tool", "mkqnximage")
        self.assertEqual(rc, 1, "FC2u: sdp-tool mkqnximage passed with host/common/bin a link out (exit %d)" % rc)
        want = self.line("mkqnximage", "<QNX_HOST>/../../common/bin/mkqnximage", "host/common/bin/mkqnximage")
        self.assertEqual(err.rstrip("\n").split("\n")[-1], want, "FC2u: sdp-tool mkqnximage: %r" % err)

    def test_fc2u_the_target_traceprinter_through_a_linked_folder(self):
        self.link_out(os.path.dirname(self.r.traceprinter), "target-bin")
        rc, out, err = self.tool("sdp-target", "traceprinter")
        self.assertEqual(rc, 1, "FC2u: sdp-target traceprinter passed with its folder a link out (exit %d)" % rc)
        want = self.line("traceprinter", "<QNX_TARGET>/x86_64/usr/bin/traceprinter",
                         "target/qnx/x86_64/usr/bin/traceprinter")
        self.assertEqual(err.rstrip("\n").split("\n")[-1], want, "FC2u: sdp-target traceprinter: %r" % err)

    def test_fc2u_make_ids_check_of_the_sdps_make(self):
        self.link_out(self.r.sdp_bin, "usr-bin")
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import build_tools as b\n"
                "p = sys.argv[2]\ndata = open(p, 'rb').read()\n"
                "try:\n    b.make_check(p, data)\n    print('PASSED')\n"
                "except b.Refused as e:\n    print('REFUSED: %s' % e)\n")
        p = subprocess.run([sys.executable, "-I", "-B", "-c", code, self.r.path("host"),
                            os.path.join(self.r.sdp_bin, "make")], cwd=self.r.repo, env=self.r.env(),
                           capture_output=True, text=True, timeout=60)
        want = "REFUSED: " + self.line("make", "<QNX_HOST>/usr/bin/make",
                                       "host/linux/x86_64/usr/bin/make")[len("build_tools: refusing: "):]
        self.assertEqual(p.stdout.strip(), want, "FC2u: make_check of the SDP's make through a linked folder: %r"
                         % (p.stdout + p.stderr))


class FC2i(SdpCase):
    def test_fc2i_a_link_that_stays_inside_the_sdp(self):
        real = os.path.join(self.r.qnx_host, "usr", "bin-real")
        os.rename(self.r.sdp_bin, real)
        os.symlink("bin-real", self.r.sdp_bin)
        rc, out, err = self.tool("sdp-tool", "qcc")
        self.assertEqual(rc, 1, "FC2i: sdp-tool qcc passed with $QNX_HOST/usr/bin a link to another folder of the "
                         "SDP (exit %d)" % rc)
        want = self.line("qcc", "<QNX_HOST>/usr/bin/qcc", "host/linux/x86_64/usr/bin/qcc")
        self.assertEqual(err.rstrip("\n").split("\n")[-1], want, "FC2i: %r" % err)


class FC2w(SdpCase):
    def test_fc2w_the_whole_sdp_behind_a_link(self):
        link = os.path.join(self.root, "sdp-link")
        os.symlink(self.r.sdp, link)
        env = {"QNX_HOST": os.path.join(link, "host", "linux", "x86_64"),
               "QNX_TARGET": os.path.join(link, "target", "qnx")}
        for args in (["sdp-tool", "qcc", "mkqnximage", "mkifs", "make", "traceprinter"],
                     ["sdp-tool", "--optional"] + list(OPTIONAL), ["sdp-target", "traceprinter"]):
            with self.subTest(args=" ".join(args)):
                rc, out, err = self.tool(*args, env=env)
                self.assertEqual(rc, 0, "FC2w: %s refused the SDP reached through a link: %r" % (" ".join(args), err))


class FE1(unittest.TestCase):
    longMessage = False

    def test_fe1_elf_overflow(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "prog")
            with open(p, "wb") as f:
                f.write(codex_header())
            r = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "host", "build_tools.py"), "elf-check",
                                p], cwd=t, env={"PATH": "/usr/bin:/bin", "HOME": t, "LC_ALL": "C"},
                               capture_output=True, text=True, timeout=60)
        want = "elf_check prog PT_LOAD 1: p_vaddr 0xffffffffffffffff + p_memsz 64 passes the end of the 64-bit " \
               "address space"
        self.assertEqual(r.stdout.split("\n")[0], want, "FE1: elf-check on Codex's header printed %r (exit %d)"
                         % (r.stdout.split("\n")[0], r.returncode))
        self.assertEqual(r.returncode, 1, "FE1: elf-check exited %d" % r.returncode)

    def test_fe1b_the_edge_of_the_address_space(self):
        top = 2 ** 64
        for vaddr, memsz, want in ((top - 64, 64, None),
                                   (top - 63, 64, "PT_LOAD 1: p_vaddr 0xffffffffffffffc1 + p_memsz 64 passes the end "
                                                  "of the 64-bit address space"),
                                   (1, top - 1, None),
                                   (2, top - 1, "PT_LOAD 1: p_vaddr 0x2 + p_memsz 18446744073709551615 passes the end "
                                                "of the 64-bit address space")):
            with self.subTest(vaddr=hex(vaddr), memsz=memsz):
                got = build_tools.elf_problem(codex_header(vaddr=vaddr, entry=vaddr, filesz=64, memsz=memsz))
                self.assertEqual(got, want, "FE1b: elf_problem with p_vaddr %#x and p_memsz %d gave %r" % (vaddr, memsz,
                                                                                                         got))


if __name__ == "__main__":
    unittest.main()
