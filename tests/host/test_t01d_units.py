"""T-01d (plan docs/evidence/T-01d/plan.md sections 1.3-1.8 and 2, ruling R276): the new checks of host/build_tools.py
and host/src_stamp.py, on data, without make.

  MF   make-caller's MAKEFLAGS rule on every form GNU make 4.3 and 4.4.1 wrote in make-probe.txt, and qnxsdp-env.sh's
  MC   make-caller's other rules: command-line names, make text, the inputs' lists, QNX paths, make's own origins,
       MAKEFILES and MAKEFILE_LIST, missing values, the command's exit status and output
  LD   make-caller refuses LD_PRELOAD, LD_AUDIT and LD_LIBRARY_PATH (R276 condition 2)
  D1   elf_problem(): a PT_LOAD beyond the file (Codex's specimen), p_filesz > p_memsz, an offset that would wrap
  S6u  elf-check prints program_sha256 lines from the bytes it checked, and refuses a name that is not plain
  PG   programs: the stamp's list against a folder
  MK   manifest-check's rules
  U    src_stamp.py tree, staged and tracked refuse a path with a control character or bytes that are not UTF-8
Red on the start commit bb0ef31 (none of this code is there), green after. Every failure message starts with its tag.
Nothing here touches the real repository."""

import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
sys.path.insert(0, HERE)
import build_tools  # noqa: E402
from scratch_repo import QNX_INTERP, qnx_elf_header  # noqa: E402

SRC_STAMP = os.path.join(REPO, "host", "src_stamp.py")
BUILD_TOOLS = os.path.join(REPO, "host", "build_tools.py")
INPUTS = "PROFILE MUTANT SECPOL_MODE CTRL NAME RUN RUN_DIR"


def no_git_env(extra=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(extra or {})
    return env


def need(case, tag, name):
    case.assertTrue(hasattr(build_tools, name), "%s: host/build_tools.py has no %s (the T-01d check is not there)"
                    % (tag, name))
    if name == "make_caller_problems":   # T-01e (plan section 2): the Makefile now exports CRASHLAB_MK_CURDIR too
        def mcp(env, cwd=".", **kw):
            env = dict(env)
            env.setdefault("CRASHLAB_MK_CURDIR", os.path.realpath(cwd))
            return build_tools.make_caller_problems(env, cwd, **kw)
        return mcp
    return getattr(build_tools, name)


class T(unittest.TestCase):
    longMessage = False   # each message starts with its tag (CLAUDE.md, T-04c)


def honest(**kw):
    """make-caller's environment as the Makefile exports it for an honest `make target` (made-up lists)."""
    env = {"CRASHLAB_MK_CALLER": "", "CRASHLAB_MK_INPUTS": INPUTS, "CRASHLAB_MK_MAKE_TEXT": "",
           "CRASHLAB_MK_ORIGINS": "MAKE=default MAKE_COMMAND=default MAKE_VERSION=default",
           "CRASHLAB_MK_LIST": "Makefile", "CRASHLAB_MK_PROFILE": "none",
           "CRASHLAB_MK_PROFILES": "none hello features sim lab trace secpol matrix", "CRASHLAB_MK_MUTANT": "",
           "CRASHLAB_MK_MUTANTS": "m1 m2 m3", "CRASHLAB_MK_SECPOL_MODE": "mode-a",
           "CRASHLAB_MK_SECPOL_MODES": "mode-a open", "MAKEFLAGS": "s --no-builtin-rules --no-print-directory"}
    env.update(kw)
    return env


# The MAKEFLAGS forms of make-probe.txt (M2), as a recipe sees them, jobserver values filled in
ALLOWED_FORMS = ["Bs", "ds", "s --debug=b", "s -I/tmp", "s -j2 --jobserver-auth=3,4",
                 "s -j2 --jobserver-auth=fifo:/tmp/GMfifo123", "ks", "s -l4", "Ls", "rs", "rRs", "s", "sS",
                 "s --trace", "sw", "s --no-print-directory", "s --warn-undefined-variables", " --no-silent",
                 "s -Oline", "s -Otarget", "s --shuffle=2212012379", "s -j", "",
                 "s --no-builtin-rules --no-print-directory", "w -I/tmp/x -- P=x", " -I/tmp/x -- P=x",
                 # qnxsdp-env.sh's MAKEFLAGS, as a recipe sees it (R276 condition 1)
                 " -I/home/someone/qnx800/target/qnx/usr/include --no-builtin-rules --no-print-directory",
                 "s -I/a\\ b --no-print-directory -- PROFILE=none"]
REFUSED_FORMS = [("es", "-e"), ("is", "-i"), ("ns", "-n"), ("qs", "-q"), ("st", "-t"), ("ps", "-p"),
                 ("s --eval=$$(info\\ EVAL_RAN)", "--eval"), ("xs", "-x"), ("s --frobnicate", "--frobnicate"),
                 ("s -fother.mk", "-fother.mk"), ("eiknst", "-e")]


class MF(T):
    def test_mf_every_allowed_form_passes(self):
        mcp = need(self, "MF", "make_caller_problems")
        with tempfile.TemporaryDirectory() as t:
            open(os.path.join(t, "Makefile"), "w").close()
            for form in ALLOWED_FORMS:
                with self.subTest(form=form):
                    self.assertEqual(mcp(honest(MAKEFLAGS=form), t), [], "MF: an allowed form was refused: %r" % form)

    def test_mf_each_refused_flag_is_refused_by_name(self):
        mcp = need(self, "MF", "make_caller_problems")
        with tempfile.TemporaryDirectory() as t:
            open(os.path.join(t, "Makefile"), "w").close()
            for form, flag in REFUSED_FORMS:
                with self.subTest(form=form):
                    p = mcp(honest(MAKEFLAGS=form), t)
                    self.assertTrue(any(flag in x for x in p), "MF: %r not refused naming %s: %r" % (form, flag, p))


class MC(T):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        open(os.path.join(self._t.name, "Makefile"), "w").close()

    def tearDown(self):
        self._t.cleanup()

    def problems(self, **kw):
        return need(self, "MC", "make_caller_problems")(honest(**kw), self._t.name)

    def test_mc_the_honest_environment_passes(self):
        self.assertEqual(self.problems(), [], "MC: the honest environment was refused")
        self.assertEqual(self.problems(CRASHLAB_MK_CALLER="MUTANT PROFILE", CRASHLAB_MK_MUTANT="m2",
                                       CRASHLAB_MK_PROFILE="lab", QNX_HOST="/home/u/qnx800/host/linux/x86_64",
                                       QNX_TARGET="/home/u/qnx800/target/qnx"), [], "MC: honest inputs were refused")

    def test_mc_each_rule(self):
        cases = [
            ({"CRASHLAB_MK_CALLER": "QCCFLAGS"}, "QCCFLAGS"),
            ({"CRASHLAB_MK_CALLER": "PROFILE GIT_PIN"}, "GIT_PIN"),
            ({"CRASHLAB_MK_CALLER": "CURDIR"}, "CURDIR"),
            ({"CRASHLAB_MK_CALLER": 'A"B'}, '"A\\"B"'),
            ({"CRASHLAB_MK_MAKE_TEXT": "PROFILE"}, "make text"),
            ({"CRASHLAB_MK_PROFILE": "bogus"}, "PROFILE must be one of: none hello"),
            ({"CRASHLAB_MK_PROFILE": ""}, "PROFILE must be one of"),
            ({"CRASHLAB_MK_MUTANT": "m9"}, "MUTANT must be one of: m1 m2 m3"),
            ({"CRASHLAB_MK_MUTANT": "m1 m2"}, "MUTANT must be one of"),
            ({"CRASHLAB_MK_SECPOL_MODE": "x"}, "SECPOL_MODE is not one of"),
            ({"QNX_HOST": "/a b/host/linux/x86_64"}, "QNX_HOST holds"),
            ({"QNX_TARGET": "/a/$(touch m)"}, "QNX_TARGET holds"),
            ({"CRASHLAB_MK_ORIGINS": "MAKE=environment MAKE_COMMAND=default MAKE_VERSION=default"}, "make's own"),
            ({"CRASHLAB_MK_ORIGINS": "MAKE=default MAKE_COMMAND=default MAKE_VERSION=command line"}, "make's own"),
            ({"MAKEFILES": "extra.mk"}, "MAKEFILES is set"),
            ({"CRASHLAB_MK_LIST": "extra.mk Makefile"}, "other than this repository's Makefile"),
            ({"CRASHLAB_MK_LIST": "Makefile other.mk"}, "other than this repository's Makefile"),
            ({"CRASHLAB_MK_LIST": "/elsewhere/Makefile"}, "other than this repository's Makefile"),
            ({"CRASHLAB_MK_LIST": ""}, "other than this repository's Makefile"),
        ]
        for kw, needle in cases:
            with self.subTest(kw=kw):
                p = self.problems(**kw)
                self.assertTrue(any(needle in x for x in p), "MC: %r not refused (%s): %r" % (kw, needle, p))

    def test_mc_a_value_is_never_printed(self):
        p = self.problems(CRASHLAB_MK_PROFILE="SECRET-VALUE", QNX_HOST="/x/SECRET-PATH y")
        self.assertTrue(p, "MC: nothing refused")
        self.assertFalse(any("SECRET" in x for x in p), "MC: a value was printed: %r" % p)

    def test_mc_without_the_makefiles_values_it_refuses(self):
        mcp = need(self, "MC", "make_caller_problems")
        env = honest()
        del env["CRASHLAB_MK_CALLER"]
        p = mcp(env, self._t.name)
        self.assertTrue(p and "CRASHLAB_MK_CALLER" in p[0], "MC: a missing value was not refused: %r" % p)

    def test_mc_the_command(self):
        need(self, "MC", "make_caller_problems")
        # T-01e (plan section 2): make-caller takes the pid of the make running the recipe, and CRASHLAB_MK_CURDIR
        here = dict(PATH=os.environ["PATH"], CRASHLAB_MK_CURDIR=os.path.realpath(self._t.name))
        ok = subprocess.run([sys.executable, "-I", "-B", BUILD_TOOLS, "make-caller", str(os.getpid())],
                            cwd=self._t.name, env=honest(**here), capture_output=True, text=True, timeout=60)
        self.assertEqual((ok.returncode, ok.stdout, ok.stderr), (0, "", ""), "MC: the honest make-caller: %r"
                         % ((ok.returncode, ok.stdout, ok.stderr),))
        bad = subprocess.run([sys.executable, "-I", "-B", BUILD_TOOLS, "make-caller", str(os.getpid())],
                             cwd=self._t.name, env=honest(MAKEFLAGS="is", **here), capture_output=True, text=True,
                             timeout=60)
        self.assertEqual(bad.returncode, 1, "MC: make-caller with -i: " + bad.stdout + bad.stderr)
        self.assertIn("build_tools: refusing: the caller's make (T-01d)", bad.stderr, "MC: " + bad.stderr)


class LD(T):
    def test_ld_each_loader_variable_is_refused(self):
        mcp = need(self, "LD", "make_caller_problems")
        with tempfile.TemporaryDirectory() as t:
            open(os.path.join(t, "Makefile"), "w").close()
            self.assertEqual(mcp(honest(LD_PRELOAD="", LD_AUDIT="", LD_LIBRARY_PATH=""), t), [],
                             "LD: empty loader variables were refused")
            for k in ("LD_PRELOAD", "LD_AUDIT", "LD_LIBRARY_PATH"):
                with self.subTest(var=k):
                    p = mcp(honest(**{k: "/tmp/caller.so"}), t)
                    self.assertTrue(any(x.startswith(k + " is set") for x in p), "LD: %s not refused: %r" % (k, p))
                    self.assertFalse(any("caller.so" in x for x in p), "LD: the value was printed")


def elf_with_load(p_offset, p_filesz, p_memsz, tail=b"x" * 64):
    """qnx_elf_header()'s layout (PT_INTERP, then one PT_LOAD with read and execute) with the PT_LOAD's numbers given."""
    path = QNX_INTERP + b"\0"
    phoff = 64 + len(path)
    ident = b"\x7fELF" + bytes([2, 1, 1, 0]) + b"\0" * 8
    eh = ident + struct.pack("<HHIQQQIHHHHHH", 3, 62, 1, 0, phoff, 0, 0, 64, 56, 2, 64, 0, 0)
    ph_interp = struct.pack("<IIQQQQQQ", 3, 4, 64, 64, 64, len(path), len(path), 1)
    ph_load = struct.pack("<IIQQQQQQ", 1, 5, p_offset, 0, 0, p_filesz, p_memsz, 0x1000)
    return eh + path + ph_interp + ph_load + tail


class D1(T):
    def test_d1_the_control_passes(self):
        self.assertIsNone(build_tools.elf_problem(qnx_elf_header() + b"x" * 64), "D1: the fake qcc's header refused")
        self.assertIsNone(build_tools.elf_problem(elf_with_load(0, 64, 64)), "D1: a PT_LOAD inside the file refused")

    def test_d1a_a_pt_load_beyond_the_file(self):
        data = elf_with_load(0, 4096, 8192)    # Codex's specimen: 4096 file bytes in a file of a few hundred
        why = build_tools.elf_problem(data)
        self.assertIsNotNone(why, "D1a: elf_problem accepted a PT_LOAD of 4096 file bytes in a %d-byte file" % len(data))
        self.assertIn("beyond the file", why, "D1a: " + str(why))

    def test_d1c_p_filesz_larger_than_p_memsz(self):
        why = build_tools.elf_problem(elf_with_load(0, 64, 32))
        self.assertIsNotNone(why, "D1c: elf_problem accepted a PT_LOAD with p_filesz 64 > p_memsz 32")
        self.assertIn("larger than p_memsz", why, "D1c: " + str(why))

    def test_d1d_an_offset_that_would_wrap(self):
        why = build_tools.elf_problem(elf_with_load(2 ** 64 - 8, 16, 16))   # 2**64 - 8 + 16 wraps to 8 in 64-bit
        self.assertIsNotNone(why, "D1d: elf_problem accepted a PT_LOAD at offset 2**64-8 (it wraps to 8 in 64-bit)")
        self.assertIn("beyond the file", why, "D1d: " + str(why))


class S6u(T):
    def test_s6u_program_lines_from_the_checked_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            data = qnx_elf_header() + b"body\n"
            for n in ("hello", "buggy-fast"):
                with open(os.path.join(t, n), "wb") as f:
                    f.write(data)
            p = subprocess.run([sys.executable, "-I", "-B", BUILD_TOOLS, "elf-check", os.path.join(t, "buggy-fast"),
                                os.path.join(t, "hello")], capture_output=True, text=True, timeout=60)
            want = "program_sha256 %s" % hashlib.sha256(data).hexdigest()
            self.assertEqual(p.returncode, 0, "S6u: " + p.stdout + p.stderr)
            self.assertIn(want + " hello", p.stdout.split("\n"), "S6u: no program_sha256 line for hello\n" + p.stdout)
            self.assertIn(want + " buggy-fast", p.stdout.split("\n"), "S6u: " + p.stdout)
            with open(os.path.join(t, "a=b"), "wb") as f:
                f.write(data)
            p = subprocess.run([sys.executable, "-I", "-B", BUILD_TOOLS, "elf-check", os.path.join(t, "a=b")],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(p.returncode, 1, "S6u: elf-check took the name a=b\n" + p.stdout + p.stderr)
            self.assertIn("not a plain program name", p.stderr, "S6u: " + p.stderr)


class Files(T):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.t = self._t.name
        self.bin = os.path.join(self.t, "bin")
        os.makedirs(self.bin)
        self.hashes = {}
        for n in ("hello", "simd", "lab_test"):
            data = ("program %s\n" % n).encode()
            with open(os.path.join(self.bin, n), "wb") as f:
                f.write(data)
            self.hashes[n] = hashlib.sha256(data).hexdigest()
        self.stamp = os.path.join(self.t, "stamp")
        self.write_stamp(["program_sha256 %s %s" % (h, n) for n, h in sorted(self.hashes.items())])

    def tearDown(self):
        self._t.cleanup()

    def write_stamp(self, lines):
        with open(self.stamp, "w", encoding="utf-8") as f:
            f.write("mutant=none\n" + "".join(l + "\n" for l in lines) + "elf_check_failures=0\n")

    def run_tool(self, *args):
        p = subprocess.run([sys.executable, "-I", "-B", BUILD_TOOLS] + list(args), capture_output=True, text=True,
                           timeout=60)
        return p.returncode, p.stdout + p.stderr


class PG(Files):
    def test_pg_the_control_passes(self):
        need(self, "PG", "cmd_programs")
        rc, out = self.run_tool("programs", self.stamp, self.bin)
        self.assertEqual(rc, 0, "PG: an honest folder was refused\n" + out)
        rc, out = self.run_tool("programs", self.stamp, self.bin, "hello", "simd", "lab_test")
        self.assertEqual(rc, 0, "PG: an honest named list was refused\n" + out)

    def test_pg_each_rule(self):
        need(self, "PG", "cmd_programs")
        cases = []

        def extra():
            open(os.path.join(self.bin, "extra"), "w").close()
        cases.append((extra, (), "does not name"))

        def link():
            os.remove(os.path.join(self.bin, "simd"))
            os.symlink(os.path.join(self.bin, "hello"), os.path.join(self.bin, "simd"))
        cases.append((link, (), "not a regular file"))
        cases.append((lambda: os.remove(os.path.join(self.bin, "hello")), (), "has no hello"))

        def changed():
            with open(os.path.join(self.bin, "hello"), "a") as f:
                f.write("swapped\n")
        cases.append((changed, (), "changed after make target"))
        cases.append((lambda: self.write_stamp(["program_sha256 %s hello" % self.hashes["hello"]] * 2), (), "twice"))
        cases.append((lambda: self.write_stamp(["program_sha256 xyz hello"]), (), "malformed program line"))
        cases.append((lambda: self.write_stamp([]), (), "no program_sha256 line"))
        cases.append((lambda: None, ("hello", "runner"), "runner is not in the stamp"))
        cases.append((lambda: None, ("hello",), "does not name"))   # a named list: simd and lab_test are extra
        for i, (setup, names, needle) in enumerate(cases):
            with self.subTest(case=i, needle=needle):
                self.tearDown()
                self.setUp()
                setup()
                rc, out = self.run_tool("programs", self.stamp, self.bin, *names)
                self.assertEqual(rc, 1, "PG: case %d (%s) passed\n%s" % (i, needle, out))
                self.assertIn(needle, out, "PG: case %d\n%s" % (i, out))


class MK(Files):
    def manifest(self, extra_lines=(), hashes=None):
        hashes = dict(self.hashes, **(hashes or {}))
        lines = ["profile=none", "mutant=none", "git_commit=" + "c" * 40, "# sha256, paths relative to build/image/"]
        lines += ["%s  stage/bin/%s" % (h, n) for n, h in sorted(hashes.items())]
        lines += ["%s  stage/autorun.sh" % ("d" * 64)] + list(extra_lines)
        p = os.path.join(self.t, "manifest")
        with open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return p

    def test_mk_the_control_passes(self):
        need(self, "MK", "cmd_manifest_check")
        rc, out = self.run_tool("manifest-check", self.manifest(), self.stamp)
        self.assertEqual(rc, 0, "MK: an honest manifest was refused\n" + out)
        tp = self.manifest(["%s  stage/bin/traceprinter" % ("e" * 64)])
        rc, out = self.run_tool("manifest-check", tp, self.stamp, "--extra", "traceprinter")
        self.assertEqual(rc, 0, "MK: traceprinter with --extra was refused\n" + out)

    def test_mk_each_rule(self):
        need(self, "MK", "cmd_manifest_check")
        cases = [((["mutant=m1"], None), (), "the key mutant is there twice"),
                 ((["%s  stage/bin/hello" % ("a" * 64)], None), (), "2 SHA-256 lines for stage/bin/hello"),
                 ((["%s  stage/autorun.sh" % ("a" * 64)], None), (), "2 SHA-256 lines for stage/autorun.sh"),
                 (([], {"hello": "f" * 64}), (), "not the stamp's"),
                 ((["%s  stage/bin/traceprinter" % ("e" * 64)], None), (), "not a program of this image"),
                 (([], None), ("hello", "simd"), "lab_test is in the manifest but is not a program"),
                 (([], None), ("hello", "runner"), "runner is not in the stamp")]
        for (lines, hashes), names, needle in cases:
            with self.subTest(needle=needle):
                rc, out = self.run_tool("manifest-check", self.manifest(lines, hashes), self.stamp, *names)
                self.assertEqual(rc, 1, "MK: %s: the manifest passed\n%s" % (needle, out))
                self.assertIn(needle, out, "MK: %s\n%s" % (needle, out))


class U(T):
    """src_stamp.py on a small git repository whose committed names hold the characters of scope 4."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = os.path.join(self._t.name, "r")
        os.makedirs(os.path.join(self.root, "target"))
        self.git("init", "-q")
        self.add(b"target/ok.c", b"int ok;\n")

    def tearDown(self):
        self._t.cleanup()

    def git(self, *args):
        p = subprocess.run(["/usr/bin/git", "-C", self.root] + list(args), capture_output=True, timeout=60,
                           env=no_git_env({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}))
        if p.returncode:
            raise AssertionError("git %s: %s" % (args, p.stderr))
        return p.stdout

    def add(self, rel, data):
        with open(os.path.join(os.fsencode(self.root), rel), "wb") as f:
            f.write(data)
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "x")

    def stamp(self, *args, cwd=None):
        p = subprocess.run([sys.executable, "-I", "-B", SRC_STAMP] + list(args), capture_output=True, timeout=120,
                           env=no_git_env(), cwd=cwd or self.root)
        return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

    def test_u_the_control_passes(self):
        rc, out, err = self.stamp("tree", self.root, "target/")
        self.assertEqual(rc, 0, "U: a plain tree was refused\n" + err)
        self.assertIn("src_blob_mismatches=0", out.split("\n"), "U: " + out)

    def test_u_tree_refuses_each_kind(self):
        for label, name in (("newline", b"target/x\nsrc_blob_mismatches=0"), ("carriage return", b"target/b\rc.c"),
                            ("tab", b"target/t\tx.c"), ("DEL", b"target/d\x7fe.c"), ("not UTF-8", b"target/\xff.c")):
            with self.subTest(kind=label):
                self.tearDown()
                self.setUp()
                self.add(name, b"int x;\n")
                rc, out, err = self.stamp("tree", self.root, "target/")
                self.assertNotEqual(rc, 0, "U: tree printed a path with a %s instead of refusing\n%s" % (label, out))
                self.assertIn("hold a control character or bytes that are not UTF-8", err,
                              "U: tree did not refuse the %s path by name\n%s" % (label, err))
                self.assertEqual(out, "", "U: tree printed lines before refusing\n" + out)
                shown = json.dumps(os.fsdecode(name), ensure_ascii=True)
                self.assertIn(shown, err, "U: the path is not named escaped (%s)\n%s" % (shown, err))

    def test_u_staged_and_tracked_refuse(self):
        self.add(b"target/x\nstage_blob_mismatches=0", b"int x;\n")
        rc, out, err = self.stamp("tracked", self.root)
        self.assertNotEqual(rc, 0, "U: tracked printed a path with a newline instead of refusing\n" + out)
        self.assertIn("hold a control character", err, "U: " + err)
        rc, out, err = self.stamp("staged", self.root, "target/x\nstage_blob_mismatches=0=target/ok.c")
        self.assertNotEqual(rc, 0, "U: staged printed a pair holding a newline instead of refusing\n" + out)
        self.assertIn("hold a control character", err, "U: " + err)


if __name__ == "__main__":
    unittest.main()
