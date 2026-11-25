"""T-01e (plan docs/evidence/T-01e/plan.md section 2, rulings R280-R282): the pasted values (scope 4, D1) and the SDP's
target tree and traceprinter (scopes 5 and 6, E1 and E2), re-run with this repository's Makefile and host scripts in a
scratch repository with the fake SDP (tests/host/scratch_repo.py), never on the real tree; no QEMU. Every scratch
repository runs with an environment built for the test (ScratchRepo(..., minimal_env=True), R282 condition 3); a
variable from the environment is set from Python (extra_env), never by a bash prefix.

  D1 D1b  the checkout folder's name holding $(...) / backticks: make target
  D1m     the $(...) folder: make matrix and make ktrace-decode (git-guard, a prerequisite, pastes CURDIR)
  D1g     a GIT_* variable whose name holds $(...) (G3): make target, image, git-guard, require-qnx
  D1q     QNX_HOST holding a backtick: make ktrace-decode (its traceprinter line pastes QNX_HOST)
  D1h     HOME holding # and a GNU sed e command: make ktrace-decode runs, no command runs (R282 Q5); with a plain
          HOME that holds the SDP, decode.txt still writes the home folder as ~
  KT      a host traceprinter no SDP package descriptor lists: make ktrace-decode refuses (R282 Q8)
  E1 E1t  a QNX_TARGET of another tree: make image PROFILE=trace / make target
  E1u E1l E1x  the target tree's traceprinter unlisted / a link to a listed copy / listed but not ELF
  E1r     the trace manifest names traceprinter's package and SHA-256
  E2      a qcc writing programs whose entry point is in no file byte of an executable PT_LOAD
  E1c E1s controls: an honest trace image; the fake SDP reached through a link (R282 condition 2)
Red on the start commit f3b2e38 (E1c and E1s pass there too). Every failure message starts with its tag."""

import hashlib
import os
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from scratch_repo import FAKE_QCC, QNX_INTERP, ScratchRepo  # noqa: E402

RUN = "lab-20261114T000000Z"
RUN_DIR = "docs/evidence/T-02/runs/" + RUN
KEV = {"C6": b"\x00\x01kernel trace of C6\xff" * 30}
# a host traceprinter stand-in (tests/host/test_ktrace_decode.py's form): two version lines, then the input's bytes
FAKE_TRACEPRINTER = r'''#!/bin/sh
in='' out=''
while [ $# -gt 0 ]; do
  case "$1" in -f) in=$2; shift 2 ;; -o) out=$2; shift 2 ;; *) shift ;; esac
done
{
  echo "TRACEPRINTER version 1.02"
  echo "TRACEPARSER LIBRARY version 1.02"
  od -An -tx1 -v "$in"
} > "$out"
exit 0
'''
SCRIPT_TP = "#!/bin/sh\necho 'a script in traceprinter's place'\n"
CURDIR_RULE = "letters, digits and _ . / + -"   # R282 condition 1: the refusal's plain words


def sha(data):
    return hashlib.sha256(data).hexdigest()


def ktrace_report(rows):
    lines = ["ktrace_rows=%s" % " ".join(sorted(rows))]
    for r, data in sorted(rows.items()):
        lines.append("row=%s state=ok tracelogger_exit=0 kev_bytes=%d kev_sha256=%s dump_bytes=%d dump_sha256=%s "
                     "match=yes tracelogger_sha256=%s sdp_tracelogger_sha256=%s tracelogger_match=yes logger_lines=0 "
                     "usable=yes" % (r, len(data), sha(data), len(data), sha(data), "7" * 64, "7" * 64))
    return "\n".join(lines) + "\noverall=OK\n"


def elf_with_entry(entry, load_filesz, load_memsz):
    """scratch_repo.qnx_elf_header's layout (PT_INTERP, then one PT_LOAD with read and execute), with this entry
    point and this PT_LOAD's file and memory sizes"""
    path = QNX_INTERP + b"\0"
    phoff = 64 + len(path)
    ident = b"\x7fELF" + bytes([2, 1, 1, 0]) + b"\0" * 8
    eh = ident + struct.pack("<HHIQQQIHHHHHH", 3, 62, 1, entry, phoff, 0, 0, 64, 56, 2, 64, 0, 0)
    ph_interp = struct.pack("<IIQQQQQQ", 3, 4, 64, 64, 64, len(path), len(path), 1)
    ph_load = struct.pack("<IIQQQQQQ", 1, 5, 0, 0, 0, load_filesz, load_memsz, 0x1000)
    return eh + path + ph_interp + ph_load


class Base(unittest.TestCase):
    longMessage = False   # each message starts with its tag (CLAUDE.md, T-04c)

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = self._t.name
        self.r = ScratchRepo(os.path.join(self.root, "s"), minimal_env=True)
        self.logs = os.path.join(self.root, "logs")
        os.makedirs(self.logs)

    def tearDown(self):
        self._t.cleanup()

    # --- helpers (tests/host/test_t01d_build_inputs.py's Case, on a minimal environment) ---
    def log(self, name):
        return os.path.join(self.logs, name + ".log")

    def lines(self, name):
        p = self.log(name)
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()

    def make(self, *args, env=None, cwd=None):
        return self.r.make(*args, extra_env=env, cwd=cwd)

    def exists(self, rel):
        return os.path.lexists(self.r.path(rel))

    def read_bin(self, path):
        with open(path, "rb") as f:
            return f.read()

    def commit(self, msg="t01e"):
        self.r.git("add", "-A")
        self.r.commit(msg)

    def logging_qcc(self):
        self.r.tool("qcc", FAKE_QCC.replace("out='' src=''", 'echo "qcc $*" >> "%s"\nout=\'\' src=\'\'' % self.log("qcc")))

    def honest_target(self, tag, env=None):
        rc, out = self.make("target", env=env)
        self.assertEqual(rc, 0, "%s: the honest make target failed\n%s" % (tag, out[-4000:]))

    def refused(self, tag, rc, out, why, *needles):
        self.assertNotEqual(rc, 0, "%s: make exited 0 (%s)\n%s" % (tag, why, out[-4000:]))
        for n in needles:
            self.assertIn(n, out, "%s: the refusal does not name %s\n%s" % (tag, n, out[-4000:]))

    def exact_line(self, tag, out, want):
        """T-01f (scope 6, R285): the refusal's whole line, not a word of it"""
        got = [l[:-1] if l.endswith("\r") else l for l in out.split("\n")]
        self.assertIn(want, got, "%s: no refusal line %r\n%s" % (tag, want, out[-4000:]))

    def shown(self, path):
        """a path as host/build_tools.py's tilde() prints it, with this repository's HOME"""
        p, home = os.path.normpath(path), self.r.home.rstrip("/")
        return "~" + p[len(home):] if p == home or p.startswith(home + "/") else p

    def target_line(self, other):
        return ("build_tools: refusing: QNX_TARGET (%s) is not the target tree of the SDP of QNX_HOST (%s/target/qnx, "
                "both compared by their real paths; qnxsdp-env.sh sets both from one QNX_BASE)"
                % (self.shown(other), self.shown(self.r.sdp)))

    # --- a traced lab run of the scratch card, as tests/host/test_ktrace_decode.py builds one ---
    def lab_run(self, listed=True):
        self.r.tool("traceprinter", FAKE_TRACEPRINTER, listed=listed)   # $QNX_HOST/usr/bin/traceprinter
        self.r.write(RUN_DIR + "/ktrace.txt", ktrace_report(KEV))
        self.r.write(RUN_DIR + "/result.txt", "status=COMPLETE\nreason=x\n")
        os.makedirs(self.r.path(RUN_DIR + "/ktrace"), exist_ok=True)
        for row, data in KEV.items():
            with open(self.r.path(RUN_DIR + "/ktrace/%s.kev" % row), "wb") as f:
                f.write(data)
        self.r.git("add", "-f", "docs/evidence/T-02/runs")
        self.r.commit("a traced run")

    def decode(self, env=None, cwd=None):
        return self.make("ktrace-decode", "RUN=%s" % RUN, env=env, cwd=cwd)

    # --- the checkout folder renamed (D1): a `repo` link keeps the helper's paths ---
    def rename_checkout(self, name):
        new = os.path.join(self.r.root, name)
        os.rename(self.r.repo, new)
        os.symlink(name, self.r.repo)
        return new


class PastedValues(Base):
    """Scope 4 (D1): each value from outside the Makefile that a recipe pastes as shell text."""

    def curdir_case(self, tag, folder, marker, *args):
        new = self.rename_checkout(folder)
        m = os.path.join(new, marker)
        rc, out = self.make(*args, cwd=new)
        made = os.path.exists(m)
        if made:
            os.unlink(m)
        self.assertFalse(made, "%s: the folder name ran as code (make %s made the marker; exit %d)" % (
            tag, " ".join(args), rc))
        self.refused(tag, rc, out, "the checkout folder's name holds shell text", "CURDIR", CURDIR_RULE)
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "%s: a stamp was written" % tag)

    def test_d1_curdir_holding_a_command_substitution(self):
        self.curdir_case("D1", "repo$(touch${IFS}curdir-marker)", "curdir-marker", "target")

    def test_d1b_curdir_holding_backticks(self):
        self.curdir_case("D1b", "repo`touch${IFS}curdir-marker-b`", "curdir-marker-b", "target")

    def test_d1m_curdir_in_a_prerequisite(self):
        self.lab_run()
        new = self.rename_checkout("repo$(touch${IFS}curdir-marker-m)")
        m = os.path.join(new, "curdir-marker-m")
        for args in (("matrix", "CTRL=target/hello/hello.c", "NAME=ctl-x"), ("ktrace-decode", "RUN=%s" % RUN)):
            with self.subTest(target=args[0]):
                rc, out = self.make(*args, cwd=new)
                made = os.path.exists(m)
                if made:
                    os.unlink(m)
                self.assertFalse(made, "D1m: the folder name ran as code (make %s made the marker; exit %d)" % (
                    args[0], rc))
                self.refused("D1m", rc, out, "the checkout folder's name holds shell text", "CURDIR", CURDIR_RULE)

    def test_d1g_a_git_variable_name_holding_code(self):
        name = "GIT_X$(touch${IFS}gitname-marker)"
        m = self.r.path("gitname-marker")
        for args in (("target",), ("image", "PROFILE=none"), ("git-guard",), ("require-qnx",)):
            with self.subTest(target=args[0]):
                rc, out = self.make(*args, env={name: "1"})
                made = os.path.exists(m)
                if made:
                    os.unlink(m)
                self.assertFalse(made, "D1g: a GIT_* variable's name ran as code (make %s made the marker; exit %d)"
                                 % (" ".join(args), rc))
                # make-caller names it as a JSON string (plan 1.4 row 4)
                self.refused("D1g", rc, out, "a GIT_* name holding code", '"GIT_X$(touch${IFS}gitname-marker)"')
                self.assertFalse(self.exists("build/target/build-stamp.txt"), "D1g: a stamp was written")

    def test_d1q_qnx_host_holding_a_backtick(self):
        self.lab_run()
        # the fake SDP reached through a folder whose name holds a backtick (no $: the Makefile empties a QNX path
        # holding $, T-01d); bash's brace expansion makes `{touch,m}` the command `touch m`
        odd = os.path.join(self.root, "sdp`{touch,qnxhost-marker}`")
        os.symlink(self.r.sdp, odd)
        env = {"QNX_HOST": os.path.join(odd, "host", "linux", "x86_64"),
               "QNX_TARGET": os.path.join(odd, "target", "qnx")}
        rc, out = self.decode(env=env)
        made = os.path.exists(self.r.path("qnxhost-marker"))
        self.assertFalse(made, "D1q: QNX_HOST's text ran as code (make ktrace-decode made the marker; exit %d)\n%s"
                         % (rc, out[-3000:]))
        self.refused("D1q", rc, out, "QNX_HOST holds a backtick", "QNX_HOST")
        self.assertFalse(self.exists("build/ktrace/%s/decode.txt" % RUN), "D1q: a decode record was written")

    def test_d1h_home_holding_a_sed_command(self):
        self.lab_run()
        m = os.path.join(self.root, "home-marker")
        home = "/h#b#;e touch %s;s#c" % m   # sed's program becomes s#/h#b#;e touch M;s#c#~#g
        rc, out = self.decode(env={"HOME": home})
        self.assertFalse(os.path.exists(m), "D1h: HOME's text ran as code (make ktrace-decode made the marker; exit "
                         "%d)" % rc)
        self.assertEqual(rc, 0, "D1h: make ktrace-decode with that HOME failed (R282 Q5: HOME is not refused)\n" +
                         out[-4000:])
        # control: a plain HOME that holds the fake SDP; the record writes it as ~ (ktrace-decode's own rule)
        rc, out = self.decode(env={"HOME": self.r.root})
        self.assertEqual(rc, 0, "D1h: make ktrace-decode with a plain HOME failed\n" + out[-4000:])
        rec = self.r.read("build/ktrace/%s/decode.txt" % RUN)
        self.assertIn("traceprinter=~/sdp/host/linux/x86_64/usr/bin/traceprinter\n", rec,
                      "D1h: decode.txt does not write the home folder as ~\n" + rec)
        self.assertNotIn(self.r.root, rec, "D1h: decode.txt holds the home folder's path")

    def test_kt_an_unlisted_host_traceprinter(self):
        self.lab_run(listed=False)
        rc, out = self.decode()
        self.refused("KT", rc, out, "a host traceprinter no descriptor lists", "traceprinter", "listed")
        self.exact_line("KT", out, "build_tools: refusing: traceprinter (<QNX_HOST>/usr/bin/traceprinter): its SHA-512 is "
                        "not listed in any SDP package descriptor for host/linux/x86_64/usr/bin/traceprinter")
        self.assertFalse(self.exists("build/ktrace/%s/decode.txt" % RUN), "KT: a decode record was written")


class SdpTarget(Base):
    """Scopes 5 and 6 (E1, E2): QNX_TARGET belongs to QNX_HOST's SDP; its traceprinter is listed, a regular file and
    passes elf-check; a program's entry point lies in the file bytes of an executable PT_LOAD."""

    def other_target(self):
        other = os.path.join(self.root, "other", "target", "qnx")
        tp = os.path.join(other, "x86_64", "usr", "bin", "traceprinter")
        os.makedirs(os.path.dirname(tp))
        with open(tp, "w", encoding="utf-8") as f:
            f.write(SCRIPT_TP)
        os.chmod(tp, 0o755)
        return other

    def staged_tp(self):
        p = self.r.path("build/image/stage/bin/traceprinter")
        return self.read_bin(p) if os.path.exists(p) else None

    def image_refused(self, tag, why, *needles):
        rc, out = self.make("image", "PROFILE=trace")
        staged = self.staged_tp()
        self.assertNotEqual(rc, 0, "%s: make image exited 0 %s (staged traceprinter: %s)\n%s" % (
            tag, why, "none" if staged is None else "%d bytes" % len(staged), out[-3000:]))
        for n in needles:
            self.assertIn(n, out, "%s: the refusal does not name %s\n%s" % (tag, n, out[-4000:]))
        self.assertFalse(self.exists("build/deploy-manifest.txt"), "%s: a manifest was written" % tag)
        return out

    def test_e1_a_qnx_target_of_another_tree(self):
        self.honest_target("E1")
        other = self.other_target()
        rc, out = self.make("image", "PROFILE=trace", env={"QNX_TARGET": other})
        staged = self.staged_tp()
        self.assertNotEqual(rc, 0, "E1: make image exited 0 with another QNX_TARGET (the script staged: %s)\n%s" % (
            staged == SCRIPT_TP.encode(), out[-3000:]))
        self.assertIn("QNX_TARGET", out, "E1: the refusal does not name QNX_TARGET\n" + out[-4000:])
        self.exact_line("E1", out, self.target_line(other))
        self.assertFalse(self.exists("build/image"), "E1: build/image was made")

    def test_e1t_a_qnx_target_of_another_tree_for_make_target(self):
        self.logging_qcc()
        other = self.other_target()
        rc, out = self.make("target", env={"QNX_TARGET": other})
        self.assertNotEqual(rc, 0, "E1t: make target exited 0 with another QNX_TARGET (qcc ran %d times)\n%s" % (
            len(self.lines("qcc")), out[-3000:]))
        self.assertIn("QNX_TARGET", out, "E1t: the refusal does not name QNX_TARGET\n" + out[-4000:])
        self.exact_line("E1t", out, self.target_line(other))
        self.assertEqual(self.lines("qcc"), [], "E1t: qcc ran")
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "E1t: a stamp was written")

    def test_e1u_an_unlisted_traceprinter(self):
        self.honest_target("E1u")
        with open(self.r.traceprinter, "ab") as f:   # other bytes; the descriptor keeps the old digest
            f.write(b"another traceprinter\n")
        out = self.image_refused("E1u", "with an unlisted traceprinter", "traceprinter", "listed")
        self.exact_line("E1u", out, "build_tools: refusing: traceprinter (<QNX_TARGET>/x86_64/usr/bin/traceprinter): its "
                        "SHA-512 is not listed in any SDP package descriptor for target/qnx/x86_64/usr/bin/traceprinter")

    def test_e1l_traceprinter_a_link_to_a_listed_copy(self):
        self.honest_target("E1l")
        copy = os.path.join(self.root, "tp-copy")
        os.rename(self.r.traceprinter, copy)   # the same bytes, so the descriptor's digest still matches them
        os.symlink(copy, self.r.traceprinter)
        self.image_refused("E1l", "with traceprinter a link", "traceprinter", "regular file")

    def test_e1x_a_listed_traceprinter_that_is_not_elf(self):
        self.honest_target("E1x")
        with open(self.r.traceprinter, "w", encoding="utf-8") as f:
            f.write(SCRIPT_TP)
        self.r.write_descriptor()   # the descriptor lists the script
        self.image_refused("E1x", "with a traceprinter that is not ELF", "traceprinter", "not an ELF file")

    def test_e1r_the_manifest_names_traceprinter(self):
        self.honest_target("E1r")
        rc, out = self.make("image", "PROFILE=trace")
        self.assertEqual(rc, 0, "E1r: the honest make image PROFILE=trace failed\n" + out[-4000:])
        lines = self.r.manifest().splitlines()
        want = sha(self.read_bin(self.r.traceprinter))
        pkg = [l for l in lines if l.startswith("traceprinter_package=")]
        self.assertEqual(pkg, ["traceprinter_package=com.example.scratch.sdp 1.0.0"],
                         "E1r: the manifest has no traceprinter_package line (found %r)" % pkg)
        self.assertEqual([l for l in lines if l.startswith("traceprinter_sha256=")], ["traceprinter_sha256=" + want],
                         "E1r: the manifest's traceprinter_sha256 line is not the file's")

    def test_e1c_the_honest_trace_image(self):
        self.honest_target("E1c")
        rc, out = self.make("image", "PROFILE=trace")
        self.assertEqual(rc, 0, "E1c: the honest make image PROFILE=trace failed\n" + out[-4000:])
        want = sha(self.read_bin(self.r.traceprinter))
        tp = [l for l in self.r.manifest().splitlines() if l.endswith("  stage/bin/traceprinter")]
        self.assertEqual(tp, ["%s  stage/bin/traceprinter" % want], "E1c: the manifest's traceprinter lines %r" % tp)

    def test_e1s_the_sdp_through_a_link(self):
        link = os.path.join(self.root, "sdp-link")
        os.symlink(self.r.sdp, link)
        via = lambda base: {"QNX_HOST": os.path.join(base, "host", "linux", "x86_64"),  # noqa: E731
                            "QNX_TARGET": os.path.join(base, "target", "qnx")}
        cases = {"both through the link": via(link),
                 "QNX_HOST through the link": dict(via(link), QNX_TARGET=self.r.qnx_target),
                 "QNX_TARGET through the link": dict(via(self.r.sdp), QNX_TARGET=via(link)["QNX_TARGET"])}
        for name, env in cases.items():
            with self.subTest(case=name):
                rc, out = self.make("target", env=env)
                self.assertEqual(rc, 0, "E1s: make target failed (%s)\n%s" % (name, out[-4000:]))
                rc, out = self.make("image", "PROFILE=trace", env=env)
                self.assertEqual(rc, 0, "E1s: make image PROFILE=trace failed (%s)\n%s" % (name, out[-4000:]))

    def test_e2_an_entry_point_in_no_file_byte(self):
        with open(self.r.elf, "wb") as f:   # what the fake qcc writes before each source
            f.write(elf_with_entry(0xdeadbeef, 0, 0))
        rc, out = self.make("target")
        self.assertNotEqual(rc, 0, "E2: make target exited 0 with entry 0xdeadbeef in an empty exec PT_LOAD\n" +
                            out[-3000:])
        self.assertIn("entry point", out, "E2: the refusal does not name the entry point\n" + out[-4000:])
        self.assertFalse(self.exists("build/target/build-stamp.txt"), "E2: a stamp was written")
        rc, out = self.make("image", "PROFILE=none")
        self.assertNotEqual(rc, 0, "E2: make image exited 0 after the refused make target\n" + out[-3000:])
        self.assertFalse(self.exists("build/image/stage/bin/hello"), "E2: hello was staged")


if __name__ == "__main__":
    unittest.main()
