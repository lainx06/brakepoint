"""T-01e (plan docs/evidence/T-01e/plan.md section 2, rulings R280-R282): the new checks of host/build_tools.py, on
data, without the Makefile.

  B1u  the child make (scope 1): make-parent, make_identity() and make-caller's parent check
  C1i  card-id (scope 3): the card text checked against the loop's card-id pattern
  E1m  manifest-check's --extra traceprinter=<sha256> (scope 5)
  E2u  elf_problem()'s entry-point rule (scope 6)
  B2s  R283 Q1's condition: src_stamp.py staged still counts a staged copy changed after staging (DIFF, count 1)
       while src_stamp.py tracked sees no change; a control (src_stamp.py is unchanged), shown failing on a mutant of
       src_stamp.py's count in a scratch clone

The interface these tests set for the fix:
  build_tools.py make-parent PID
      /proc/PID/exe must be /usr/bin/make or the SDP's listed make (make-id's check); prints one line
      `<sha256> <real path>`, exit 0. Anything else (a pid that is not a make) is refused: exit 1, the reason on stderr.
  build_tools.make_identity(exe_path, exe_bytes) -> (sha256 hex, real path)
      exe_bytes are the bytes read through /proc/PID/exe; Refused when their SHA-256 differs from that of the file at
      exe_path's real path, or when that real path is neither /usr/bin/make nor the SDP's make.
  build_tools.make_caller_problems(env, cwd=".", make=None)
      make = (sha256, real path) of the make running the recipe. When env holds CRASHLAB_MK_PARENT_MAKE =
      "<sha256> <real path>" and make differs from it in either, a problem holding "this make is not the file its
      parent make checked"; equal adds none. The honest environment includes CRASHLAB_MK_CURDIR = cwd (plan 1.4 row 1).
  build_tools.py card-id FILE
      accepts only the bytes `<id>\\n`, id matching ^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$ (tools/loop/handoff.sh's pattern),
      the file not a link; prints the id, exit 0. Otherwise nothing on stdout, the reason on stderr, exit 1.
  build_tools.py manifest-check MANIFEST STAMP --extra traceprinter=<sha256> [NAME ...]
      exactly one `<sha256>  stage/bin/traceprinter` line, with that hash: refused when its hash differs ("not the
      --extra's"), when there are two lines ("2 SHA-256 lines for stage/bin/traceprinter") or none ("0 SHA-256 lines
      for stage/bin/traceprinter").
  build_tools.elf_problem(data)
      also refuses, with a reason holding "the entry point", unless some PT_LOAD with PF_X and p_filesz >= 1 has
      p_vaddr <= e_entry and e_entry - p_vaddr < p_filesz (no arithmetic that wraps).

Red on the start commit f3b2e38 (none of this code is there), green after; test_e2u_the_entry_inside_passes and
test_b2s_staged_counts_a_changed_copy are controls (pass on both). Every failure message starts with its tag. Each process here runs with an environment built
for the test (R282 condition 3), never the caller's. Nothing here touches the real repository."""

import hashlib
import inspect
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "host"))
sys.path.insert(0, HERE)
import build_tools  # noqa: E402
from scratch_repo import QNX_INTERP, ScratchRepo, qnx_elf_header  # noqa: E402

BUILD_TOOLS = os.path.join(REPO, "host", "build_tools.py")
SYSTEM_MAKE = "/usr/bin/make"
INPUTS = "PROFILE MUTANT SECPOL_MODE CTRL NAME RUN RUN_DIR"
PARENT_PROBLEM = "this make is not the file its parent make checked"

# plan 1.3.4: the ids the loop accepts (handoff.sh's examples), then every card id in use (plan F6)
LOOP_IDS = ["P-01", "SP-01", "ST-01", "S-02", "T-04b", "P-01c", "AB-12abc9"]
IN_USE_IDS = ["P-01", "P-01b", "P-01c", "S-01", "SP-01", "T-01", "T-01b", "T-01c", "T-01d", "T-01e", "T-02", "T-03a",
              "T-03b", "T-03c", "T-04a", "T-04b", "T-04c", "T-04d", "T-04e", "T-04f", "T-04g", "T-05", "T-06"]
BAD_CARDS = [("lower case", b"t-01\n"), ("one digit", b"T-1\n"), ("three letters", b"ABC-01\n"),
             ("a trailing dash", b"T-01-\n"), ("a capital suffix", b"T-01E\n"), ("CRLF", b"T-01\r\n"),
             ("no final newline", b"T-01"), ("two lines", b"T-01\nT-02\n"), ("a trailing space", b"T-02 \n"),
             ("a NUL byte", b"T-0\x001\n"), ("an empty file", b""), ("a newline only", b"\n"),
             ("an empty second line", b"T-01\n\n"), ("bytes that are not UTF-8", b"T-01\xff\n"),
             ("a $(...) command (Codex's card probe)", b"T-02$(touch card-marker)\n"),
             ("a backtick command", b"T-02`touch card-marker`\n")]


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def honest(**kw):
    """make-caller's environment as the Makefile exports it for an honest `make target` (test_t01d_units.py's honest()
    values, made-up lists), with T-01e's CRASHLAB_MK_CURDIR added by the caller."""
    env = {"CRASHLAB_MK_CALLER": "", "CRASHLAB_MK_INPUTS": INPUTS, "CRASHLAB_MK_MAKE_TEXT": "",
           "CRASHLAB_MK_ORIGINS": "MAKE=default MAKE_COMMAND=default MAKE_VERSION=default",
           "CRASHLAB_MK_LIST": "Makefile", "CRASHLAB_MK_PROFILE": "none",
           "CRASHLAB_MK_PROFILES": "none hello features sim lab trace secpol matrix", "CRASHLAB_MK_MUTANT": "",
           "CRASHLAB_MK_MUTANTS": "m1 m2 m3", "CRASHLAB_MK_SECPOL_MODE": "mode-a",
           "CRASHLAB_MK_SECPOL_MODES": "mode-a open", "MAKEFLAGS": "s --no-builtin-rules --no-print-directory"}
    env.update(kw)
    return env


def elf(entry, loads, pad=256):
    """A QNX-form ELF header (scratch_repo.qnx_elf_header()'s layout) with e_entry = entry and, after the PT_INTERP,
    one PT_LOAD per (flags, offset, vaddr, filesz, memsz), then pad zero bytes, so every PT_LOAD lies in the file."""
    path = QNX_INTERP + b"\0"
    phoff = 64 + len(path)
    ident = b"\x7fELF" + bytes([2, 1, 1, 0]) + b"\0" * 8
    eh = ident + struct.pack("<HHIQQQIHHHHHH", 3, 62, 1, entry, phoff, 0, 0, 64, 56, 1 + len(loads), 64, 0, 0)
    ph_interp = struct.pack("<IIQQQQQQ", 3, 4, 64, 64, 64, len(path), len(path), 1)
    phs = b"".join(struct.pack("<IIQQQQQQ", 1, fl, off, va, va, fs, ms, 0x1000) for fl, off, va, fs, ms in loads)
    return eh + path + ph_interp + phs + b"\0" * pad


RX, R = 5, 4   # PF_R | PF_X, PF_R
REFUSED_ENTRIES = [
    ("an entry outside the only exec PT_LOAD", elf(0x2000, [(RX, 0, 0x1000, 64, 64)])),
    ("the only exec PT_LOAD with p_filesz 0", elf(0, [(RX, 0, 0, 0, 0)])),
    ("an entry inside a non-exec PT_LOAD only", elf(0x10, [(R, 0, 0, 64, 64), (RX, 0, 0x10000, 64, 64)])),
    ("an entry in the memory-only tail", elf(0x100, [(RX, 0, 0, 64, 0x1000)])),
    ("an entry at p_vaddr + p_filesz", elf(0x1040, [(RX, 0, 0x1000, 64, 0x1000)])),
]
# T-01f (R286 E1; T-01f stop-fix.md): this case's PT_LOAD passes 2^64, so elf_problem() now refuses it by E1's rule,
# before the entry rule. With E1 in place no header can make e_entry - p_vaddr wrap into a PT_LOAD's file bytes (an
# entry below p_vaddr gives at least 2^64 - p_vaddr, which is p_memsz or more), so the case now expects E1's line; the
# entry rule's lower bound stays exercised by "an entry inside a non-exec PT_LOAD only" (T-01f e2u_mutant.py)
WRAP_CASE = ("an entry that is inside only if e_entry - p_vaddr wraps", elf(2, [(RX, 0, 2 ** 64 - 4, 8, 8)]))
WRAP_LINE = "PT_LOAD 1: p_vaddr 0xfffffffffffffffc + p_memsz 8 passes the end of the 64-bit address space"
ACCEPTED_ENTRIES = [
    ("the honest header (entry 0, its exec PT_LOAD at 0 with 64 file bytes)", qnx_elf_header()),
    ("an entry at the last file byte", elf(0x103f, [(RX, 0, 0x1000, 64, 64)])),
    ("an entry in the second exec PT_LOAD", elf(0x4010, [(RX, 0, 0, 64, 64), (RX, 0, 0x4000, 64, 64)])),
    ("an entry near 2**64 inside its PT_LOAD", elf(2 ** 64 - 1, [(RX, 0, 2 ** 64 - 8, 8, 8)])),
]


class T(unittest.TestCase):
    longMessage = False   # each message starts with its tag (CLAUDE.md, T-04c)

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.t = self._t.name
        self.home = os.path.join(self.t, "home")
        os.makedirs(self.home)

    def tearDown(self):
        self._t.cleanup()

    def env(self, **kw):
        """R282 condition 3: an environment built for the test, never the caller's."""
        env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": self.home}
        env.update(kw)
        return env

    def run_tool(self, *args, cwd=None):
        p = subprocess.run([sys.executable, "-I", "-B", BUILD_TOOLS] + list(args), capture_output=True, text=True,
                           timeout=60, env=self.env(), cwd=cwd or self.t, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout, p.stderr

    def write(self, name, data):
        p = os.path.join(self.t, name)
        with open(p, "wb") as f:
            f.write(data)
        return p


class B1u(T):
    def test_b1u_make_parent_refuses_a_pid_that_is_not_a_make(self):
        rc, out, err = self.run_tool("make-parent", str(os.getpid()))
        self.assertTrue(rc == 1 and out == "" and err.strip(),
                        "B1u: make-parent did not refuse a pid that is not a make (this test's python; exit %d)\n%s%s"
                        % (rc, out, err[-2000:]))

    def test_b1u_make_parent_names_the_make_of_the_recipe(self):
        mf = self.write("probe.mk", ('all:\n\t@"%s" -I -B "%s" make-parent "$$PPID"\n'
                                     % (sys.executable, BUILD_TOOLS)).encode())
        p = subprocess.run(["make", "-s", "-f", mf], executable=SYSTEM_MAKE, cwd=self.t, env=self.env(),
                           capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        want = "%s %s\n" % (sha256_file(SYSTEM_MAKE), SYSTEM_MAKE)
        self.assertTrue(p.returncode == 0 and p.stdout == want,
                        "B1u: make-parent under /usr/bin/make did not print its sha256 and real path (exit %d; "
                        "wanted %r)\n%s%s" % (p.returncode, want, p.stdout, p.stderr[-2000:]))

    def test_b1u_make_identity_checks_the_running_bytes(self):
        if not hasattr(build_tools, "make_identity"):
            self.fail("B1u: build_tools has no make_identity")
        with open(SYSTEM_MAKE, "rb") as f:
            data = f.read()
        got = build_tools.make_identity(SYSTEM_MAKE, data)
        self.assertEqual(tuple(got), (hashlib.sha256(data).hexdigest(), SYSTEM_MAKE),
                         "B1u: make_identity of /usr/bin/make with its own bytes: %r" % (got,))
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("QNX_HOST", None)
            for why, path, blob in (("the running bytes differ from the path's file", SYSTEM_MAKE, data + b"x"),
                                    ("the real path is not a make", "/usr/bin/env", None)):
                with self.subTest(case=why):
                    if blob is None:
                        with open(path, "rb") as f:
                            blob = f.read()
                    with self.assertRaises(build_tools.Refused, msg="B1u: make_identity accepted %s" % why):
                        build_tools.make_identity(path, blob)

    def test_b1u_make_caller_checks_the_parent_make(self):
        if "make" not in inspect.signature(build_tools.make_caller_problems).parameters:
            self.fail("B1u: make_caller_problems takes no make identity")
        cwd = os.path.realpath(self.t)
        self.write("Makefile", b"# scratch\n")
        sha = sha256_file(SYSTEM_MAKE)
        me = (sha, SYSTEM_MAKE)
        parent = "%s %s" % (sha, SYSTEM_MAKE)
        env = honest(CRASHLAB_MK_CURDIR=cwd)
        self.assertEqual(build_tools.make_caller_problems(env, cwd=cwd, make=me), [],
                         "B1u: a top-level make (no CRASHLAB_MK_PARENT_MAKE) was refused")
        env = honest(CRASHLAB_MK_CURDIR=cwd, CRASHLAB_MK_PARENT_MAKE=parent)
        self.assertEqual(build_tools.make_caller_problems(env, cwd=cwd, make=me), [],
                         "B1u: a sub-make equal to its parent's make was refused")
        for why, other in (("another real path", (sha, "/opt/other/make")), ("another hash", ("0" * 64, SYSTEM_MAKE))):
            with self.subTest(case=why):
                got = build_tools.make_caller_problems(env, cwd=cwd, make=other)
                self.assertTrue(any(PARENT_PROBLEM in p for p in got),
                                "B1u: make-caller did not refuse a sub-make with %s than its parent's: %r" % (why, got))


class C1i(T):
    def test_c1i_card_id_accepts_every_loop_id(self):
        for cid in sorted(set(LOOP_IDS + IN_USE_IDS)):
            with self.subTest(card=cid):
                p = self.write("card", (cid + "\n").encode())
                rc, out, err = self.run_tool("card-id", p)
                self.assertTrue(rc == 0 and out == cid + "\n",
                                "C1i: card-id refused the loop id %s (exit %d, stdout %r)\n%s" % (cid, rc, out,
                                                                                                   err[-1000:]))

    def test_c1i_card_id_refuses_each_bad_text(self):
        cases = [(why, data, False) for why, data in BAD_CARDS] + [("a link to a good card file", b"T-02\n", True),
                                                                   ("a missing file", None, False)]
        for why, data, link in cases:
            with self.subTest(case=why):
                good = os.path.join(self.t, "good-card")
                card = os.path.join(self.t, "card")
                for p in (good, card):
                    if os.path.lexists(p):
                        os.unlink(p)
                if link:
                    self.write("good-card", data)
                    os.symlink(good, card)
                elif data is not None:
                    self.write("card", data)
                rc, out, err = self.run_tool("card-id", card)
                self.assertTrue(rc == 1 and out == "" and err.strip(),
                                "C1i: card-id did not refuse %s (exit %d, stdout %r)\n%s" % (why, rc, out, err[-1000:]))
                self.assertFalse(os.path.exists(os.path.join(self.t, "card-marker")),
                                 "C1i: card-id ran the card's text as a command (%s)" % why)


class E1m(T):
    TP = "e" * 64

    def setUp(self):
        super().setUp()
        self.hashes = {}
        for n in ("hello", "simd"):
            self.hashes[n] = hashlib.sha256(("program %s\n" % n).encode()).hexdigest()
        self.stamp = self.write("stamp", ("mutant=none\n" + "".join("program_sha256 %s %s\n" % (h, n) for n, h in
                                                                    sorted(self.hashes.items()))
                                          + "elf_check_failures=0\n").encode())

    def manifest(self, tp_lines):
        lines = ["profile=trace", "mutant=none", "git_commit=" + "c" * 40, "# sha256, paths relative to build/image/"]
        lines += ["%s  stage/bin/%s" % (h, n) for n, h in sorted(self.hashes.items())]
        lines += ["%s  stage/bin/traceprinter" % h for h in tp_lines]
        lines += ["%s  stage/autorun.sh" % ("d" * 64)]
        return self.write("manifest", ("\n".join(lines) + "\n").encode())

    def test_e1m_the_equal_traceprinter_line_passes(self):
        rc, out, err = self.run_tool("manifest-check", self.manifest([self.TP]), self.stamp,
                                     "--extra", "traceprinter=" + self.TP)
        self.assertEqual(rc, 0, "E1m: --extra traceprinter=<sha256> refused a manifest whose one traceprinter line "
                         "has that hash (exit %d)\n%s%s" % (rc, out, err[-2000:]))

    def test_e1m_each_wrong_traceprinter_line_is_refused(self):
        for why, lines, needle in (("another hash", ["f" * 64], "not the --extra's"),
                                   ("two lines", [self.TP, self.TP], "2 SHA-256 lines for stage/bin/traceprinter"),
                                   ("no line", [], "0 SHA-256 lines for stage/bin/traceprinter")):
            with self.subTest(case=why):
                rc, out, err = self.run_tool("manifest-check", self.manifest(lines), self.stamp,
                                             "--extra", "traceprinter=" + self.TP)
                self.assertTrue(rc == 1 and needle in err,
                                "E1m: --extra traceprinter=<sha256> did not refuse %s for its reason (exit %d, wanted "
                                "%r)\n%s%s" % (why, rc, needle, out, err[-2000:]))


class E2u(T):
    def test_e2u_an_entry_outside_the_file_bytes_of_an_exec_load_is_refused(self):
        for why, data in REFUSED_ENTRIES:
            with self.subTest(case=why):
                got = build_tools.elf_problem(data)
                self.assertTrue(got is not None and "the entry point" in got,
                                "E2u: elf_problem did not refuse the entry point of %s (it said %r)" % (why, got))

    def test_e2u_the_wrap_case_meets_e1s_rule(self):
        got = build_tools.elf_problem(WRAP_CASE[1])
        self.assertEqual(got, WRAP_LINE, "E2u: elf_problem gave %r for %s (E1's line expected)" % (got, WRAP_CASE[0]))

    def test_e2u_the_entry_inside_passes(self):
        for why, data in ACCEPTED_ENTRIES:
            with self.subTest(case=why):
                got = build_tools.elf_problem(data)
                self.assertIsNone(got, "E2u: elf_problem refused %s: %r" % (why, got))


def git_blob_sha1(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


class B2s(T):
    """R283 Q1's condition: src_stamp.py staged still counts a changed staged copy (DIFF, stage_blob_mismatches=1).
    make image now refuses a changed tracked file before staging (B2), so the rows of test_git_guard and test_sim_image
    that showed this count through make image no longer reach it. Here src_stamp.py staged runs as make image runs it
    (the scratch repository's copy, from the image folder, STAGED=REPO_PATH pairs), on a copy changed after staging
    while the repository's file stays unchanged, which src_stamp.py tracked (B2's check) does not see."""

    def stamp(self, r, cwd, *args):
        p = subprocess.run([sys.executable, "-I", "-B", r.path("host/src_stamp.py")] + list(args), cwd=cwd,
                           env=r.base_env(), capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout.splitlines(), p.stderr

    def test_b2s_staged_counts_a_changed_copy(self):
        r = ScratchRepo(os.path.join(self.t, "s"), minimal_env=True)
        img = r.path("build/image")
        os.makedirs(os.path.join(img, "stage"))
        files = (("stage/autorun.sh", "target/image/autorun.sh"), ("stage/hello.c", "target/hello/hello.c"))
        for staged, rel in files:
            shutil.copyfile(r.path(rel), os.path.join(img, staged))
        pairs = ["%s=%s" % f for f in files]

        def lines(*verdicts):
            out = []
            for (staged, rel), verdict in zip(files, verdicts):
                with open(os.path.join(img, staged), "rb") as f:
                    out.append("stage_blob %s %s %s %s" % (git_blob_sha1(f.read()), rel, staged, verdict))
            return out + ["stage_blob_mismatches=%d" % sum(v != "ok" for v in verdicts)]

        got = self.stamp(r, img, "staged", r.repo, *pairs)
        self.assertEqual(got, (0, lines("ok", "ok"), ""), "B2s: the unchanged copies are not both ok: %r" % (got,))
        with open(os.path.join(img, "stage/autorun.sh"), "a", encoding="utf-8") as f:
            f.write("echo hidden\n")   # the edit test_git_guard's hidden-edit row made, here to the staged copy
        got = self.stamp(r, img, "staged", r.repo, *pairs)
        self.assertEqual(got, (0, lines("DIFF", "ok"), ""),
                         "B2s: src_stamp.py staged did not count the changed copy once: %r" % (got,))
        rc, out, err = self.stamp(r, r.repo, "tracked", r.repo)
        self.assertEqual((rc, out[-1:], err), (0, ["tracked_blob_mismatches=0"], ""),
                         "B2s: the repository's files are not unchanged, so B2's check would see this edit: %r"
                         % ((rc, out, err),))


if __name__ == "__main__":
    unittest.main()
