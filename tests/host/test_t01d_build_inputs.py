"""T-01d (plan docs/evidence/T-01d/plan.md section 2, ruling R276): each t01c-r1 finding and each builder finding
P1-P6, re-run with this repository's Makefile and host scripts in a scratch repository with the fake SDP
(tests/host/scratch_repo.py), never on the real tree; no QEMU (host/qemu-run.sh is a fake that logs, where a run target
is run). A variable from the environment is set from Python (extra_env), never by a bash prefix.

  A1g A1s  GIT_PIN= / STAMP_PY= on the command line     B1c B1e  GROUPS= on the command line / from the environment
  B1g B1l B1m B1n  scope 3: a group not a plain name, a .c resolving outside the tree, a missing group, a program name
  B2  a committed name that writes src_blob_mismatches=0  C1t C1i  BUILD_PY=/usr/bin/true for target / image
  D1b a qcc writing a PT_LOAD beyond the file             D2s D2b D2m  a program swapped after make target, BIN=, matrix
  S6  the stamp's program lines                           E1  a committed name that writes a hash line
  E1k E1h  a key twice / two hash lines in the manifest   F1  SHELL=   F2r F2p  BASH_ENV/ENV in recipes / at parse time
  L1  QCCFLAGS=   L2t L2i L2m  MAKEFILES for target / image / matrix-ctl   L3  make lab RUN=<command>
  P1  -o git-guard  P2 --eval  P3 -n / -i on a run target  P4 make or shell text in inputs and QNX paths
  P5  MAKE from the environment  P6 exported functions, SHELLOPTS/PS4, CDPATH
  K4 K5  controls: MAKEFLAGS=-f from the environment; honest run targets through their sub-makes, and the SDP's -I
Red on the start commit bb0ef31, green after (K4 and K5 green on both). Every failure message starts with its tag."""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from scratch_repo import FAKE_MKQNXIMAGE, FAKE_QCC, REPO, ScratchRepo, kv  # noqa: E402
from test_matrix_target import CTRL, MatrixScratch  # noqa: E402

ROGUE = '#include "x.h"\nint main(void) { return 0; } /* ROGUE_MARKER */\n'
TEXT_QCC = r'''#!/bin/sh
# a qcc that writes text (Codex's build_py probe)
out=''
while [ $# -gt 0 ]; do case "$1" in -o) out=$2; shift 2; continue ;; esac; shift; done
echo "qcc $*" >> "@LOG@"
printf 'NOT_AN_ELF\n' > "$out"
'''
FAKE_RUNNER = '#!/bin/sh\necho "runner $* make_cmd=$CRASHLAB_MAKE_CMD" >> "@LOG@"\n'
LOGGER = '#!/bin/sh\necho "%s $*" >> "@LOG@"\n'


def program_lines(text):
    return dict((m.group(2), m.group(1)) for m in re.finditer(r"(?m)^program_sha256 ([0-9a-f]{64}) (\S+)$", text))


class Case(unittest.TestCase):
    longMessage = False   # each message starts with its tag (CLAUDE.md, T-04c)

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = self._t.name
        self.r = ScratchRepo(os.path.join(self.root, "s"))
        self.logs = os.path.join(self.root, "logs")
        self.caller = os.path.join(self.root, "caller")   # the caller's own programs, given by path, not on PATH
        os.makedirs(self.logs)
        os.makedirs(self.caller)

    def tearDown(self):
        self._t.cleanup()

    # --- helpers ---
    def log(self, name):
        return os.path.join(self.logs, name + ".log")

    def lines(self, name):
        p = self.log(name)
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()

    def script(self, name, text, log=None):
        p = os.path.join(self.caller, name)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text.replace("@LOG@", self.log(log or name)))
        os.chmod(p, 0o755)
        return p

    def make(self, *args, env=None):
        return self.r.make(*args, extra_env=env)

    def exists(self, rel):
        return os.path.lexists(self.r.path(rel))

    def read_bin(self, rel):
        with open(self.r.path(rel), "rb") as f:
            return f.read()

    def commit(self, msg="t01d"):
        self.r.git("add", "-A")
        self.r.commit(msg)

    def logging_qcc(self):
        self.r.tool("qcc", FAKE_QCC.replace("out='' src=''", 'echo "qcc $*" >> "%s"\nout=\'\' src=\'\'' % self.log("qcc")))

    def honest_target(self, tag):
        rc, out = self.make("target")
        self.assertEqual(rc, 0, "%s: the honest make target failed\n%s" % (tag, out))

    def fake_runner(self):
        self.r.write("host/qemu-run.sh", FAKE_RUNNER.replace("@LOG@", self.log("runner")))
        os.chmod(self.r.path("host/qemu-run.sh"), 0o755)
        self.r.write("target/tests/fixtures/a.scn", "scenario a\n")
        self.commit("fake runner, one fixture")

    def refused(self, tag, rc, out, why, *needles):
        self.assertNotEqual(rc, 0, "%s: make exited 0 (%s)\n%s" % (tag, why, out[-4000:]))
        for n in needles:
            self.assertIn(n, out, "%s: the refusal does not name %s\n%s" % (tag, n, out[-4000:]))


class A1(Case):
    def alt_git(self):
        return self.script("alt-git", '#!/bin/sh\necho "git $*" >> "@LOG@"\ncase " $* " in *" rev-parse HEAD "*) '
                           'echo 0000000000000000000000000000000000000000; exit 0 ;; esac\nexec /usr/bin/git "$@"\n')

    def test_a1g_git_pin_on_the_command_line(self):
        alt = self.alt_git()
        rc, out = self.make("target", "GIT_PIN=git=" + alt)
        commit = kv(self.r.stamp()).get("git_commit") if self.exists("build/target/build-stamp.txt") else None
        self.refused("A1g", rc, out, "GIT_PIN= on the command line; stamp git_commit=%s; the other git ran %d times"
                     % (commit, len(self.lines("alt-git"))), "GIT_PIN")
        self.assertFalse(self.exists("build/target/x86_64/hello"), "A1g: a program was built")
        self.assertEqual(self.lines("alt-git"), [], "A1g: the other git ran")
        rc, out = self.make("image", "PROFILE=none", "GIT_PIN=git=" + alt)
        self.refused("A1g", rc, out, "make image with GIT_PIN=", "GIT_PIN")
        self.assertEqual(self.lines("alt-git"), [], "A1g: the other git ran")

    def test_a1s_stamp_py_on_the_command_line(self):
        alt = self.alt_git()
        sp = self.script("stamp-py", '#!/bin/bash\necho "stamp-py $*" >> "@LOG@"\n'
                         'if [ "$1" = git-path ]; then echo "%s"; exit 0; fi\n'
                         'exec env $(env | sed -n \'s/^\\(GIT_[A-Za-z0-9_]*\\)=.*/-u \\1/p\') python3 -I %s "$@"\n'
                         % (alt, self.r.path("host/src_stamp.py")))
        rc, out = self.make("target", "STAMP_PY=" + sp)
        self.refused("A1s", rc, out, "STAMP_PY= on the command line; the other git ran %d times"
                     % len(self.lines("alt-git")), "STAMP_PY")
        self.assertEqual((self.lines("alt-git"), self.lines("stamp-py")), ([], []), "A1s: the caller's programs ran")


class B1(Case):
    def rogue(self):
        self.r.write("rogue/evil.c", ROGUE)
        self.commit("rogue source outside target/")
        self.logging_qcc()

    def evil_built(self):
        p = self.r.path("build/target/x86_64/evil")
        return os.path.exists(p) and b"ROGUE_MARKER" in self.read_bin("build/target/x86_64/evil")

    def test_b1c_groups_on_the_command_line(self):
        self.rogue()
        rc, out = self.make("target", "GROUPS=hello ../rogue")
        self.refused("B1c", rc, out, "GROUPS= on the command line; evil built from rogue/: %s" % self.evil_built(),
                     "GROUPS")
        self.assertFalse(self.evil_built(), "B1c: evil was built")
        self.assertEqual(self.lines("qcc"), [], "B1c: qcc ran")

    def test_b1e_groups_from_the_environment_with_e(self):
        self.rogue()
        rc, out = self.make("target", env={"GROUPS": "hello ../rogue", "MAKEFLAGS": "-e"})
        self.refused("B1e", rc, out, "GROUPS and MAKEFLAGS=-e from the environment; evil built: %s"
                     % self.evil_built(), "-e is refused")
        self.assertFalse(self.evil_built(), "B1e: evil was built")

    def seeded_groups(self, value):
        mk = self.r.read("Makefile")
        new, n = re.subn(r"(?m)^(override )?GROUPS(\s*):= .*$", "override GROUPS := " + value, mk, count=1)
        self.assertEqual(n, 1, "B1g: the scratch Makefile has no GROUPS line")
        self.r.write("Makefile", new)
        self.commit("seeded GROUPS")

    def test_b1g_a_group_that_is_not_a_plain_name(self):
        self.rogue()
        self.seeded_groups("hello ../rogue")
        rc, out = self.make("target")
        self.refused("B1g", rc, out, "a Makefile GROUPS entry ../rogue; evil built: %s" % self.evil_built(),
                     "is not a plain name")
        self.assertFalse(self.evil_built(), "B1g: evil was built")

    def test_b1l_a_mutant_patch_adding_a_link_outside_the_tree(self):
        self.rogue()
        # from build/mutants/m1/target/hello/ up five folders is the scratch repository's root
        self.r.write("docs/evidence/T-02/mutants/m1.patch", "\n".join([
            "m1: a link to a source outside the tree (T-01d B1l, test data)", "",
            "diff --git a/target/hello/x.c b/target/hello/x.c", "new file mode 120000", "index 0000000..1111111",
            "--- /dev/null", "+++ b/target/hello/x.c", "@@ -0,0 +1 @@", "+../../../../../rogue/evil.c",
            "\\ No newline at end of file", ""]))
        self.commit("m1 adds a link")
        rc, out = self.make("target", "MUTANT=m1")
        built = os.path.exists(self.r.path("build/target/x86_64/x")) and \
            b"ROGUE_MARKER" in self.read_bin("build/target/x86_64/x")
        self.refused("B1l", rc, out, "a mutant patch's link to rogue/evil.c; x built from it: %s" % built,
                     "resolves outside")
        self.assertFalse(built, "B1l: x was built from rogue/evil.c")

    def test_b1m_a_missing_group_folder(self):
        self.r.git("rm", "-q", "-r", "target/features")
        self.r.commit("no features folder")
        rc, out = self.make("target")
        self.refused("B1m", rc, out, "the source group features has no folder", "features is not a folder")

    def test_b1n_a_program_name_that_is_not_plain(self):
        self.r.write("target/hello/a=b.c", '#include "x.h"\nint main(void) { return 0; }\n')
        self.commit("a=b.c")
        rc, out = self.make("target")
        self.refused("B1n", rc, out, "a source a=b.c; program a=b built: %s" % self.exists("build/target/x86_64/a=b"),
                     "program name is not")


class B2E1(Case):
    def odd_name(self, rel):
        """A committed file whose name holds newlines; the lines between them stand alone in the stamp, as in Codex's
        probes (a "/" in the name makes folders)."""
        p = os.path.join(self.r.repo, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write("/* a file name that writes stamp lines */\n")
        self.commit("odd name")

    def test_b2_a_name_that_forges_the_count_line(self):
        self.odd_name("target/x\nsrc_blob_mismatches=0\ny")
        self.r.git("update-index", "--assume-unchanged", "target/hello/hello.c")
        self.r.append("target/hello/hello.c", "/* hidden edit */\n")
        self.logging_qcc()
        rc, out = self.make("target")
        counts = re.findall(r"(?m)^src_blob_mismatches=.*$", self.r.stamp()) \
            if self.exists("build/target/build-stamp.txt") else []
        self.refused("B2", rc, out, "a committed name ending in src_blob_mismatches=0 and a hidden edit; the stamp's "
                     "count lines %s" % counts, '"target/x\\nsrc_blob_mismatches=0\\ny"')
        self.assertEqual(self.lines("qcc"), [], "B2: qcc ran")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "B2: a stamp was written")

    def test_e1_a_name_that_forges_a_hash_line(self):
        self.odd_name("target/x\n" + "0" * 64 + "  stage/bin/hello\ny")
        rc, out = self.make("target")
        forged = self.exists("build/target/build-stamp.txt") and \
            ("0" * 64 + "  stage/bin/hello") in self.r.stamp().split("\n")
        self.refused("E1", rc, out, "a committed name ending in a zero hash line; the stamp holds it as a line: %s"
                     % forged, "hold a control character")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "E1: a stamp was written")


class C1(Case):
    def test_c1t_build_py_for_target(self):
        self.r.tool("qcc", TEXT_QCC.replace("@LOG@", self.log("qcc")), listed=False)
        rc, out = self.make("target", "BUILD_PY=/usr/bin/true")
        text = self.exists("build/target/x86_64/hello") and self.read_bin("build/target/x86_64/hello") == b"NOT_AN_ELF\n"
        self.refused("C1t", rc, out, "BUILD_PY=/usr/bin/true with an unlisted qcc; a text program built: %s" % text,
                     "BUILD_PY")
        self.assertEqual(self.lines("qcc"), [], "C1t: the unlisted qcc ran")

    def test_c1i_build_py_for_image(self):
        self.honest_target("C1i")
        self.r.tool("mkqnximage", "#!/bin/sh\necho UNLISTED_MKQNXIMAGE_RAN\n" + FAKE_MKQNXIMAGE.split("\n", 1)[1],
                    listed=False)
        rc, out = self.make("image", "PROFILE=none", "BUILD_PY=/usr/bin/true")
        self.refused("C1i", rc, out, "BUILD_PY=/usr/bin/true with an unlisted mkqnximage; it ran: %s"
                     % ("UNLISTED_MKQNXIMAGE_RAN" in out), "BUILD_PY")
        self.assertNotIn("UNLISTED_MKQNXIMAGE_RAN", out, "C1i: the unlisted mkqnximage ran")


class D1D2(Case):
    def test_d1b_a_qcc_writing_a_pt_load_beyond_the_file(self):
        from test_t01d_units import elf_with_load
        with open(self.r.elf, "wb") as f:    # the fake qcc writes this header, then the source
            f.write(elf_with_load(0, 4096, 8192, tail=b""))
        rc, out = self.make("target")
        self.refused("D1b", rc, out, "programs whose PT_LOAD holds 4096 file bytes", "beyond the file")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "D1b: a stamp was written")

    def test_s6_the_stamp_lists_every_program(self):
        self.honest_target("S6")
        got = program_lines(self.r.stamp())
        self.assertTrue(got, "S6: the stamp has no program_sha256 line\n" + self.r.stamp())
        want = {}
        for n in sorted(os.listdir(self.r.path("build/target/x86_64"))):
            want[n] = hashlib.sha256(self.read_bin("build/target/x86_64/" + n)).hexdigest()
        self.assertEqual(got, want, "S6: the stamp's program lines %r are not the programs built %r" % (got, want))

    def test_d2s_a_program_swapped_after_make_target(self):
        self.honest_target("D2s")
        with open(self.r.path("build/target/x86_64/hello"), "w") as f:
            f.write("SWAPPED_AFTER_TARGET\n")
        rc, out = self.make("image", "PROFILE=none")
        staged = self.exists("build/image/stage/bin/hello") and \
            self.read_bin("build/image/stage/bin/hello") == b"SWAPPED_AFTER_TARGET\n"
        self.refused("D2s", rc, out, "hello swapped after make target; the text staged: %s" % staged, "hello has sha256")
        self.assertFalse(self.exists("build/image"), "D2s: build/image was made")

    def test_d2b_bin_on_the_command_line(self):
        self.honest_target("D2b")
        rogue = os.path.join(self.caller, "rogue-bin")
        os.makedirs(rogue)
        with open(os.path.join(rogue, "hello"), "w") as f:
            f.write("ROGUE_NOT_QNX\n")
        rc, out = self.make("image", "PROFILE=none", "BIN=" + rogue)
        staged = self.exists("build/image/stage/bin/hello") and \
            self.read_bin("build/image/stage/bin/hello") == b"ROGUE_NOT_QNX\n"
        self.refused("D2b", rc, out, "BIN= on the command line; the rogue program staged: %s" % staged, "BIN")


class D2Matrix(MatrixScratch):
    longMessage = False

    def tracelogger(self):
        tl = os.path.join(self.r.qnx_target, "x86_64", "usr", "sbin", "tracelogger")
        os.makedirs(os.path.dirname(tl), exist_ok=True)
        with open(tl, "w", encoding="ascii") as f:   # the scratch matrix traces M5: the image needs the SDP's tracelogger
            f.write("fake tracelogger\n")

    def test_d2m_a_matrix_program_swapped(self):
        self.tracelogger()
        rc, out = self.make("target")
        self.assertEqual(rc, 0, "D2m: make target\n" + out)
        rc, out = self.make("matrix-ctl", "CTRL=%s" % CTRL, "NAME=ctl-x")
        self.assertEqual(rc, 0, "D2m: make matrix-ctl\n" + out)
        with open(self.r.path("build/target/x86_64/simd"), "w") as f:
            f.write("SWAPPED_SIMD\n")
        rc, out = self.make("image", "PROFILE=matrix")
        self.assertNotEqual(rc, 0, "D2m: make image PROFILE=matrix exited 0 with simd swapped after make target\n" + out)
        self.assertIn("simd has sha256", out, "D2m: the refusal does not name simd\n" + out)

    def test_l2m_makefiles_for_matrix_ctl(self):
        rc, out = self.make("target")
        self.assertEqual(rc, 0, "L2m: make target\n" + out)
        mk = os.path.join(self._t.name, "caller.mk")
        log = os.path.join(self._t.name, "makefiles.log")
        with open(mk, "w") as f:
            f.write("$(shell echo read >> %s)\n" % log)
        rc, out = self.make("matrix-ctl", "CTRL=%s" % CTRL, "NAME=ctl-x", extra={"MAKEFILES": mk})
        self.assertNotEqual(rc, 0, "L2m: make matrix-ctl exited 0 with MAKEFILES set (the file read: %s)\n%s"
                            % (os.path.exists(log), out))
        self.assertIn("MAKEFILES is set", out, "L2m: " + out)
        self.assertFalse(os.path.exists(self.r.path("build/target/x86_64/ctl-x")), "L2m: the controller was built")


class E1Manifest(Case):
    def test_e1k_a_key_twice_in_the_manifest(self):
        self.honest_target("E1k")
        self.r.append("build/target/build-stamp.txt", "src_blob_mismatches=0\n")
        rc, out = self.make("image", "PROFILE=none")
        n = len(re.findall(r"(?m)^src_blob_mismatches=", self.r.manifest())) \
            if self.exists("build/deploy-manifest.txt") else None
        self.refused("E1k", rc, out, "a stamp line added by hand; the manifest's src_blob_mismatches lines: %s" % n,
                     "the key src_blob_mismatches is there twice")
        self.assertFalse(self.exists("build/deploy-manifest.txt"), "E1k: the manifest was put in place")
        self.assertTrue(self.exists("build/deploy-manifest.txt.refused"), "E1k: no refused manifest kept")

    def test_e1h_two_hash_lines_for_one_program(self):
        self.honest_target("E1h")
        self.r.append("build/target/build-stamp.txt", "a" * 64 + "  stage/bin/hello\n")
        rc, out = self.make("image", "PROFILE=none")
        self.refused("E1h", rc, out, "a hash line added by hand", "2 SHA-256 lines for stage/bin/hello")
        self.assertFalse(self.exists("build/deploy-manifest.txt"), "E1h: the manifest was put in place")


class F(Case):
    def test_f1_shell_on_the_command_line(self):
        w = self.script("bash", '#!/bin/bash\necho "shell $*" >> "@LOG@"\nexec /bin/bash "$@"\n')
        rc, out = self.make("target", "SHELL=" + w)
        self.refused("F1", rc, out, "SHELL= on the command line; the caller's shell ran %d times"
                     % len(self.lines("bash")), "SHELL")
        self.assertEqual(self.lines("bash"), [], "F1: the caller's shell ran")

    def hook(self):
        p = os.path.join(self.caller, "hook.sh")
        with open(p, "w") as f:
            f.write('echo "hook $0" >> "%s"\n' % self.log("hook"))
        return {"BASH_ENV": p, "ENV": p}

    def test_f2r_bash_env_in_recipes(self):
        env = self.hook()
        rc, out = self.make("target", env=env)
        rc2, out2 = self.make("image", "PROFILE=none", env=env)
        self.assertEqual(self.lines("hook"), [], "F2r: the BASH_ENV/ENV hook ran %d times in make target and make "
                         "image" % len(self.lines("hook")))
        self.assertEqual((rc, rc2), (0, 0), "F2r: the builds failed\n" + out + out2)

    def test_f2p_bash_env_at_parse_time(self):
        # T-01f (scope 1, plan section 2): `make -n help` is now refused before the parse-time $(shell) this test is
        # about, so it runs `make help`, whose parse-time $(shell) and recipe both run, and must end with exit 0
        rc, out = self.make("help", env=self.hook())
        self.assertEqual(self.lines("hook"), [], "F2p: the BASH_ENV hook ran %d times at parse time (make help)"
                         % len(self.lines("hook")))
        self.assertEqual(rc, 0, "F2p: make help failed\n" + out)


class L(Case):
    def test_l1_qccflags_on_the_command_line(self):
        self.logging_qcc()
        rc, out = self.make("target", "QCCFLAGS=-Vgcc_ntox86_64 -DINJECTED_BY_CALLER")
        used = sum("-DINJECTED_BY_CALLER" in l for l in self.lines("qcc"))
        self.refused("L1", rc, out, "QCCFLAGS= on the command line; qcc got the flag %d times" % used, "QCCFLAGS")
        self.assertEqual(self.lines("qcc"), [], "L1: qcc ran")

    def makefiles(self):
        mk = os.path.join(self.caller, "caller.mk")
        with open(mk, "w") as f:
            f.write("$(shell echo read >> %s)\n" % self.log("makefiles"))
        return {"MAKEFILES": mk}

    def test_l2t_makefiles_for_target(self):
        rc, out = self.make("target", env=self.makefiles())
        self.refused("L2t", rc, out, "MAKEFILES set; the file read: %s" % bool(self.lines("makefiles")),
                     "MAKEFILES is set")
        self.assertFalse(self.exists("build/target/x86_64/hello"), "L2t: a program was built")

    def test_l2i_makefiles_for_image(self):
        self.honest_target("L2i")
        rc, out = self.make("image", "PROFILE=none", env=self.makefiles())
        self.refused("L2i", rc, out, "MAKEFILES set; the file read: %s" % bool(self.lines("makefiles")),
                     "MAKEFILES is set")
        self.assertFalse(self.exists("build/image"), "L2i: build/image was made")

    def test_l3_run_on_the_command_line_of_make_lab(self):
        self.fake_runner()
        evil = self.script("evil-runner", LOGGER % "evil")
        rc, out = self.make("lab", "RUN=" + evil)
        self.assertEqual(self.lines("evil-runner"), [], "L3: make lab RUN=<command> ran that command in the runner's "
                         "place (%s); the runner ran %d times" % (self.lines("evil-runner"), len(self.lines("runner"))))
        self.assertEqual(rc, 0, "L3: make lab failed\n" + out)
        self.assertEqual(len(self.lines("runner")), 1, "L3: the runner ran %r" % self.lines("runner"))
        self.assertIn("--suite lab ", self.lines("runner")[0] + " ", "L3: %r" % self.lines("runner"))


class P(Case):
    def test_p1_o_skips_no_check(self):
        rc, out = self.make("target", "-o", "git-guard", "-o", "require-qnx",
                            env={"GIT_DIR": os.path.join(self.root, "elsewhere")})
        self.refused("P1", rc, out, "GIT_DIR set and -o git-guard -o require-qnx; a stamp written: %s"
                     % self.exists("build/target/build-stamp.txt"), "GIT_DIR is set")

    def test_p2_eval(self):
        rc, out = self.make("target", "--eval=$(info EVAL_PARSE_TIME_RAN)", "--eval=evilpre: ; @echo EVAL_RECIPE_RAN",
                            "--eval=target: evilpre")
        self.refused("P2", rc, out, "--eval text and an added prerequisite; a stamp written: %s"
                     % self.exists("build/target/build-stamp.txt"), "--eval is refused")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "P2: a stamp was written")

    def test_p3_n_and_i_on_a_run_target(self):
        self.fake_runner()
        rc, out = self.make("-n", "boot-test")
        self.assertEqual(self.lines("runner"), [], "P3: make -n boot-test ran the runner with no build: %r"
                         % self.lines("runner"))
        self.assertIn("-n is refused", out, "P3: " + out[-3000:])
        self.honest_target("P3")
        self.r.append("target/hello/hello.c", "/* changed, not committed */\n")
        rc, out = self.make("-i", "boot-test")
        self.assertEqual(self.lines("runner"), [], "P3: make -i boot-test ran the runner after a refused build: %r"
                         % self.lines("runner"))
        self.assertIn("-i is refused", out, "P3: " + out[-3000:])

    def marker(self, name):
        return os.path.join(self.root, "marker-" + name)

    def test_p4_make_and_shell_text_in_inputs(self):
        self.honest_target("P4")
        cases = [("PROFILE", ("image", "PROFILE=$(shell touch %s)" % self.marker("profile")), None, "profile"),
                 ("MUTANT", ("target", "MUTANT=$$(touch %s)" % self.marker("mutant")), None, "mutant"),
                 ("RUN", ("ktrace-decode", "RUN=$$(touch %s)" % self.marker("run")), None, "run"),
                 ("RUN_DIR", ("ktrace-decode", "RUN_DIR=$$(touch %s)" % self.marker("run_dir")), None, "run_dir"),
                 ("SECPOL_MODE", ("image", "PROFILE=secpol", "SECPOL_MODE=$$(touch %s)" % self.marker("secpol")),
                  None, "secpol"),
                 ("QNX_TARGET", ("image", "PROFILE=trace"),
                  {"QNX_TARGET": self.r.qnx_target + "$$(touch %s)" % self.marker("qnx")},
                  "qnx")]
        for name, args, env, m in cases:
            with self.subTest(input=name):
                if not self.exists("build/target/build-stamp.txt"):
                    self.honest_target("P4")
                rc, out = self.make(*args, env=env)
                self.assertFalse(os.path.exists(self.marker(m)), "P4: %s's text ran as code (make %s made the "
                                 "marker; exit %d)" % (name, args[0], rc))
                self.assertNotEqual(rc, 0, "P4: make %s exited 0 with %s holding code\n%s" % (args[0], name, out))

    def test_p5_make_from_the_environment(self):
        fake = self.script("fake-make", LOGGER % "make", "make")
        rc, out = self.make("deploy", env={"MAKE": fake})
        self.refused("P5", rc, out, "MAKE from the environment; the fake make ran %r" % self.lines("make"),
                     "make's own variables are not make's")
        self.assertEqual(self.lines("make"), [], "P5: the fake make ran")

    def test_p6a_exported_functions(self):
        self.r.tool("mkqnximage", FAKE_MKQNXIMAGE.replace("#!/bin/sh", "#!/bin/bash"))   # the SDP's is a bash script
        env = {"BASH_FUNC_mkifs%%": '() { printf "IFS_FROM_A_FUNCTION\\n" > "$1"; }',
               "BASH_FUNC_grep%%": '() { echo "grep $*" >> "%s"; /usr/bin/grep "$@"; }' % self.log("grepfn")}
        rc, out = self.make("target", env=env)
        rc2, out2 = self.make("image", "PROFILE=hello", env=env)
        ifs = self.read_bin("build/image/output/ifs.bin") if self.exists("build/image/output/ifs.bin") else None
        self.assertEqual((len(self.lines("grepfn")), ifs), (0, b"fake ifs\n"),
                         "P6a: exported functions ran (grep calls that went to the function: %d; ifs.bin: %r)"
                         % (len(self.lines("grepfn")), ifs))
        self.assertEqual((rc, rc2), (0, 0), "P6a: the builds failed\n" + out + out2)

    def test_p6b_shellopts_with_a_ps4_command(self):
        rc, out = self.make("target", env={"SHELLOPTS": "xtrace", "PS4": "$(echo PS4 >> %s)+ " % self.log("ps4")})
        self.assertEqual(len(self.lines("ps4")), 0, "P6b: SHELLOPTS=xtrace ran the PS4 command %d times"
                         % len(self.lines("ps4")))
        self.assertEqual(rc, 0, "P6b: make target failed\n" + out)

    def test_p6c_cdpath(self):
        self.honest_target("P6c")
        decoy = os.path.join(self.root, "decoy")
        os.makedirs(os.path.join(decoy, "build", "image"))
        rc, out = self.make("image", "PROFILE=hello", env={"CDPATH": decoy})
        moved = os.path.exists(os.path.join(decoy, "build", "image", "output"))
        self.assertFalse(moved, "P6c: CDPATH moved a cd: mkqnximage wrote into the decoy folder (make exit %d)" % rc)
        self.assertEqual(rc, 0, "P6c: make image failed\n" + out)


class K(Case):
    def test_k4_makeflags_f_from_the_environment(self):
        other = os.path.join(self.caller, "other.mk")
        with open(other, "w") as f:
            f.write("$(shell echo read >> %s)\n" % self.log("other"))
        version = subprocess.run(["make", "--version"], capture_output=True, text=True, timeout=60,
                                 env=self.r.env()).stdout.split("\n")[0]
        rc, out = self.make("target", env={"MAKEFLAGS": "-f " + other})
        if self.lines("other"):   # GNU make 4.4 reads it (the stop report's fact); then the build must refuse
            self.assertNotEqual(rc, 0, "K4: %s read other.mk and the build passed\n%s" % (version, out))
            self.assertIn("other than this repository's Makefile", out, "K4: " + out)
        else:                     # GNU make 4.3 ignores -f in MAKEFLAGS: the repository Makefile alone, a normal build
            self.assertEqual(rc, 0, "K4: %s: the honest build failed\n%s" % (version, out))

    def test_k5_honest_run_targets_and_the_sdps_makeflags(self):
        self.fake_runner()
        for target, suite in (("boot-test", "boot-test"), ("sim", "sim"), ("lab", "lab")):
            with self.subTest(target=target):
                open(self.log("runner"), "w").close()
                rc, out = self.make(target)
                self.assertEqual(rc, 0, "K5: an honest make %s failed\n%s" % (target, out[-4000:]))
                ran = self.lines("runner")
                self.assertEqual(len(ran), 1, "K5: make %s reached the runner %d times: %r" % (target, len(ran), ran))
                self.assertIn("--suite %s " % suite, ran[0] + " ", "K5: %r" % ran)
        env = {"MAKEFLAGS": "-I" + os.path.join(self.r.sdp, "target", "qnx", "usr", "include")}
        rc, out = self.make("target", env=env)
        self.assertEqual(rc, 0, "K5: make target with the SDP's MAKEFLAGS=-I<dir> failed\n" + out)
        rc, out = self.make("image", "PROFILE=none", env=env)
        self.assertEqual(rc, 0, "K5: make image PROFILE=none with the SDP's MAKEFLAGS=-I<dir> failed\n" + out)


if __name__ == "__main__":
    unittest.main()
