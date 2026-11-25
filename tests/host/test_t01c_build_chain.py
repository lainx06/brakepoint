"""T-01c (plan docs/evidence/T-01c/plan.md section 2, ruling R268): the build chain names its own tools.

Each test runs this repository's Makefile and host scripts in a scratch repository (tests/host/scratch_repo.py: fake
qcc, mkqnximage and mkifs in an SDP layout with a package descriptor, and a planted folder first on PATH). Red on the
base commit, green after:
  T1 D01 a forging git first on PATH; T2 the lock's git line refusals; T3 the stamp names the pinned git;
  T4/T5 D02 a replace ref (normal and mutant build); T6 a staged change and an untracked source (A3's form);
  T7 D03 a qcc writing text; T8 a qcc writing a host ELF; T9 a planted qcc; T10 command-line tool overrides;
  T11 a qcc no SDP descriptor lists; T12 a planted mkqnximage; T13 a planted mkifs; T14 an honest build;
  T15 the make running the Makefile; T16 E1 planted python3, env and grep; T18 freeze_check.py and matrix_input.py
  with a planted git; T19 path_git's one caller; T20 the committed lock's git line is this machine's git.
T17 (the frozen readers on copies, plan 1.5) is in test_t01c_frozen_readers.py.
Nothing here touches the real repository. Every failure message starts with its tag."""

import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
from scratch_repo import FAKE_QCC, REPO, SIMD, SYSTEM_GIT, ScratchRepo, git_lock_line, kv, planted, scratch_lock  # noqa: E402

TEXT_QCC = r'''#!/bin/sh
# a qcc that writes text, as Codex's D03 fake did
out=''
while [ $# -gt 0 ]; do case "$1" in -o) out=$2; shift 2; continue ;; esac; shift; done
printf 'FAKE_QCC_OUTPUT\n' > "$out"
'''
HOST_ELF_QCC = r'''#!/bin/sh
# a qcc that writes a host (Linux x86-64) program
out=''
while [ $# -gt 0 ]; do case "$1" in -o) out=$2; shift 2; continue ;; esac; shift; done
cat /usr/bin/true > "$out"
'''


def no_git_env(extra=None):
    """This process's environment without GIT_* variables (src_stamp.py's callers remove them, R43)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(extra or {})
    return env


class Case(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._t.name)
        self.logs = os.path.join(self._t.name, "logs")
        os.makedirs(self.logs)

    def tearDown(self):
        self._t.cleanup()

    def log(self, name):
        return os.path.join(self.logs, name + ".log")

    def ran(self, name):
        p = self.log(name)
        return os.path.exists(p) and os.path.getsize(p) > 0

    def plant_logging(self, *names):
        for n in names:
            self.r.plant(n, planted(n, self.log(n)))

    def plant_text(self, name, body):
        """A planted tool that logs, then runs body (shell text)."""
        self.r.plant(name, '#!/bin/sh\necho "%s $*" >> "%s"\n%s' % (name, self.log(name), body))

    def stamp_kv(self):
        return kv(self.r.stamp())


class T01GitOnPath(Case):
    def test_t1_a_forging_git_first_on_path_is_never_run(self):
        head_blob = self.r.git("rev-parse", "HEAD:target/sim/simd.c").strip()
        self.r.append("target/sim/simd.c", "/* changed source, fake git */\n")
        with open(self.r.path("target/sim/simd.c"), "rb") as f:
            data = f.read()
        disk_blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
        self.r.plant("git", '#!/bin/sh\necho "git $*" >> "%s"\ncase " $* " in\n'
                     '  *" ls-tree "*) %s "$@" | sed "s/%s/%s/g"; exit 0 ;;\n'
                     '  *" status "*) exit 0 ;;\nesac\nexec %s "$@"\n'
                     % (self.log("git"), SYSTEM_GIT, head_blob, disk_blob, SYSTEM_GIT))
        rc, out = self.r.make("target")
        self.assertNotEqual(rc, 0, "T1: the build passed with a changed source and a forging git first on PATH\n" + out)
        self.assertIn("target/sim/simd.c", out, "T1: the refusal does not name the changed file\n" + out)
        self.assertFalse(self.ran("git"), "T1: the planted git ran\n" + out)


class T02Lock(Case):
    def git_pin(self):
        p = subprocess.run([sys.executable, "-I", "-B", self.r.path("host/src_stamp.py"), "git-pin", self.r.repo],
                           capture_output=True, text=True, timeout=120, env=no_git_env())
        return p.returncode, p.stdout + p.stderr

    def put_lock(self, text):
        self.r.write("locks/host-tools.lock", text)

    def test_t2_the_pinned_git_is_printed(self):
        rc, out = self.git_pin()
        self.assertEqual(rc, 0, "T2: git-pin refused the scratch lock\n" + out)
        path, sha, version = re.fullmatch(r"git path=(\S+) sha256=(\S+) version=(.+)", git_lock_line()).groups()
        self.assertEqual(kv(out), {"git_path": path, "git_sha256": sha, "git_version": version}, "T2: " + out)

    def test_t2_each_bad_lock_is_refused_with_its_reason(self):
        good = git_lock_line()
        path, sha, version = re.fullmatch(r"git path=(\S+) sha256=(\S+) version=(.+)", good).groups()
        link = os.path.join(self._t.name, "git-link")
        os.symlink(SYSTEM_GIT, link)
        qemu = scratch_lock().split("\n")[1]
        cases = [
            ("none", "# lock\n%s\n" % qemu, "needs exactly one git line (found 0)"),
            ("two", "%s\n%s\n%s\n" % (qemu, good, good), "needs exactly one git line (found 2)"),
            ("malformed", "%s\ngit path=%s sha256=%s\n" % (qemu, path, sha), "malformed git line"),
            ("relative", "%s\ngit path=usr/bin/git sha256=%s version=%s\n" % (qemu, sha, version),
             "malformed git line"),
            ("link", "%s\ngit path=%s sha256=%s version=%s\n" % (qemu, link, sha, version), "is not a regular file"),
            ("sha", "%s\ngit path=%s sha256=%s version=%s\n" % (qemu, path, "0" * 64, version), "does not match"),
            ("version", "%s\ngit path=%s sha256=%s version=git version 0.0.0\n" % (qemu, path, sha), "differs"),
        ]
        for name, text, reason in cases:
            with self.subTest(case=name):
                self.put_lock(text)
                rc, out = self.git_pin()
                self.assertNotEqual(rc, 0, "T2 %s: git-pin accepted the lock\n%s" % (name, out))
                self.assertIn("locks/host-tools.lock", out, "T2 %s: the refusal does not name the lock\n%s" % (name, out))
                self.assertIn(reason, out, "T2 %s: the refusal does not say %r\n%s" % (name, reason, out))

    def test_t2_a_bad_lock_stops_the_build(self):
        self.put_lock(scratch_lock().split("\n")[1] + "\n")      # the QEMU line only
        self.r.git("add", "-A")
        self.r.commit("a lock with no git line")
        rc, out = self.r.make("target")
        self.assertNotEqual(rc, 0, "T2: the build passed with no git line in the lock\n" + out)
        self.assertIn("needs exactly one git line", out, "T2: " + out)


class T03Stamp(Case):
    def test_t3_the_stamp_names_the_pinned_git(self):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, "T3: the honest build failed\n" + out)
        path, sha, version = re.fullmatch(r"git path=(\S+) sha256=(\S+) version=(.+)", git_lock_line()).groups()
        k = self.stamp_kv()
        self.assertEqual((k.get("git_path"), k.get("git_sha256"), k.get("git_version")), (path, sha, version),
                         "T3: the stamp's git lines\n" + self.r.stamp())


class T04ReplaceRef(Case):
    def replace_head_with_a_changed_simd(self):
        changed = SIMD + "/* changed under a replace ref */\n"
        self.r.write("target/sim/simd.c", changed)
        self.r.git("add", "target/sim/simd.c")
        self.r.commit("changed simd.c")
        changed_commit = self.r.git("rev-parse", "HEAD").strip()
        self.r.git("reset", "-q", "--hard", "HEAD~1")
        self.r.git("replace", "HEAD", changed_commit)
        self.r.write("target/sim/simd.c", changed)
        self.r.git("add", "target/sim/simd.c")

    def test_t4_a_replace_ref_does_not_hide_a_change_from_a_normal_build(self):
        self.replace_head_with_a_changed_simd()
        rc, out = self.r.make("target")
        self.assertNotEqual(rc, 0, "T4: the build passed under a replace ref with a changed source\n" + out)
        self.assertIn("target/sim/simd.c", out, "T4: the refusal does not name the file\n" + out)

    def test_t5_the_makefiles_git_does_not_follow_a_replace_ref(self):
        self.replace_head_with_a_changed_simd()
        rc, out = self.r.make("target", "MUTANT=m1")
        self.assertNotEqual(rc, 0, "T5: the mutant build passed under a replace ref\n" + out)
        self.assertIn("target/ has uncommitted changes", out,
                      "T5: the Makefile's git diff followed the replace ref (refused only later)\n" + out)


class T06Mismatch(Case):
    def test_t6_a_staged_change_to_a_tracked_source_is_refused(self):
        self.r.append("target/sim/simd.c", "/* a3 */\n")
        self.r.git("add", "target/sim/simd.c")
        rc, out = self.r.make("target")
        self.assertNotEqual(rc, 0, "T6: the build passed with a staged change\n" + out)
        self.assertIn("target/sim/simd.c DIFF", out, "T6: the refusal does not name the file\n" + out)
        self.assertFalse(os.path.exists(self.r.path("build/target/x86_64/simd")), "T6: a program was compiled")

    def test_t6_an_untracked_source_is_refused(self):
        self.r.write("target/sim/extra.c", "int main(void) { return 0; }\n")
        rc, out = self.r.make("target")
        self.assertNotEqual(rc, 0, "T6: the build passed with an untracked source\n" + out)
        self.assertIn("target/sim/extra.c EXTRA", out, "T6: the refusal does not name the file\n" + out)


class T07Executables(Case):
    def test_t7_a_qcc_writing_text_is_refused(self):
        self.r.tool("qcc", TEXT_QCC)            # the SDP's own qcc, listed in the descriptor
        rc, out = self.r.make("target")
        self.assertNotEqual(rc, 0, "T7: the build passed with text programs\n" + out)
        self.assertIn("are not QNX x86_64 executables", out, "T7: " + out)
        for p in ("hello (", "simd ("):
            self.assertIn(p, out, "T7: the refusal does not name %s\n%s" % (p, out))

    def test_t8_a_qcc_writing_a_host_program_is_refused(self):
        self.r.tool("qcc", HOST_ELF_QCC)
        rc, out = self.r.make("target")
        self.assertNotEqual(rc, 0, "T8: the build passed with host programs\n" + out)
        self.assertIn("interpreter /lib64/ld-linux-x86-64.so.2", out, "T8: " + out)


class T09Qcc(Case):
    def test_t9_a_planted_qcc_is_never_run(self):
        self.plant_text("qcc", 'out=""\nwhile [ $# -gt 0 ]; do case "$1" in -o) out=$2; shift 2; continue ;; esac; '
                               'shift; done\nprintf "PLANTED\\n" > "$out"\n')
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, "T9: the honest build failed\n" + out)
        self.assertFalse(self.ran("qcc"), "T9: the planted qcc ran\n" + out)
        k = self.stamp_kv()
        self.assertEqual((k.get("qcc_path"), k.get("qcc_package")),
                         ("<QNX_HOST>/usr/bin/qcc", "com.example.scratch.sdp 1.0.0"), "T9: " + self.r.stamp())

    def test_t10_command_line_tool_values_are_not_used(self):
        self.plant_text("qcc", 'out=""\nwhile [ $# -gt 0 ]; do case "$1" in -o) out=$2; shift 2; continue ;; esac; '
                               'shift; done\nprintf "PLANTED\\n" > "$out"\n')
        self.plant_logging("git")
        rc, out = self.r.make("target", "QCC=%s" % os.path.join(self.r.tools, "qcc"),
                              "GIT=%s -C %s" % (os.path.join(self.r.tools, "git"), self.r.repo))
        # (changed in T-01d, with this reason, R276 Q2: make-caller now refuses every command-line variable that is not
        # one of the Makefile's inputs, before anything runs; T10 expected exit 0, the values being ignored. It now
        # expects that refusal, naming both, and still that neither command-line tool ran)
        self.assertNotEqual(rc, 0, "T10: the build passed with QCC= and GIT= on the command line\n" + out)
        for n in ("variable QCC is set on the command line", "variable GIT is set on the command line"):
            self.assertIn(n, out, "T10: the refusal does not name it: %s\n%s" % (n, out))
        self.assertFalse(self.ran("qcc"), "T10: QCC= from the command line ran\n" + out)
        self.assertFalse(self.ran("git"), "T10: GIT= from the command line ran\n" + out)

    def test_t11_a_qcc_no_descriptor_lists_is_refused(self):
        self.r.tool("qcc", FAKE_QCC.replace("# fake qcc", "# fake qcc (not the SDP's)"), listed=False)
        rc, out = self.r.make("target")
        self.assertNotEqual(rc, 0, "T11: the build passed with a qcc the SDP did not install\n" + out)
        self.assertIn("not listed in any SDP package descriptor", out, "T11: " + out)
        self.assertIn("qcc", out, "T11: " + out)


class T12Image(Case):
    def image(self):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, "T12/T13: make target failed\n" + out)
        return self.r.make("image", "PROFILE=hello")

    def test_t12_a_planted_mkqnximage_is_never_run(self):
        self.plant_text("mkqnximage", "mkdir -p output\nprintf 'planted ifs\\n' > output/ifs.bin\n"
                        "printf '# Disk DescriptorFile\\nRW 2 FLAT \"disk-qemu\" 0\\n' > output/disk-qemu.vmdk\n"
                        "head -c 1024 /dev/zero > output/disk-qemu\n")
        rc, out = self.image()
        self.assertEqual(rc, 0, "T12: make image failed\n" + out)
        self.assertFalse(self.ran("mkqnximage"), "T12: the planted mkqnximage ran\n" + out)
        k = kv(self.r.manifest())
        self.assertEqual((k.get("mkqnximage_path"), k.get("mkqnximage_package")),
                         ("<QNX_HOST>/../../common/bin/mkqnximage", "com.example.scratch.sdp 1.0.0"),
                         "T12: " + self.r.manifest())

    def test_t13_a_planted_mkifs_is_never_run(self):
        self.plant_text("mkifs", 'for a in "$@"; do o=$a; done\nprintf "planted ifs\\n" > "$o"\n')
        rc, out = self.image()
        self.assertEqual(rc, 0, "T13: make image failed\n" + out)
        self.assertFalse(self.ran("mkifs"), "T13: the planted mkifs ran\n" + out)
        k = kv(self.r.manifest())
        self.assertEqual((k.get("mkifs_path"), k.get("mkifs_package")),
                         ("<QNX_HOST>/usr/bin/mkifs", "com.example.scratch.sdp 1.0.0"), "T13: " + self.r.manifest())


class T14Honest(Case):
    def test_t14_an_honest_build_passes_and_names_its_tools(self):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, "T14: make target failed\n" + out)
        stamp = self.r.stamp()
        k = kv(stamp)
        for key in ("git_path", "git_sha256", "git_version", "make_path", "make_sha256", "make_version",
                    "make_source", "qnx_host", "qcc_path", "qcc_sha256", "qcc_package"):
            self.assertIn(key, k, "T14: the stamp has no %s line\n%s" % (key, stamp))
        self.assertEqual((k.get("elf_check_programs"), k.get("elf_check_failures"), k.get("src_blob_mismatches")),
                         ("2", "0", "0"), "T14: " + stamp)
        for p in ("hello", "simd"):
            self.assertIn("elf_check %s ok" % p, stamp.split("\n"), "T14: " + stamp)
        # (changed after the red run, with this reason: plan 1.3 records qnx_host as $QNX_HOST with the home folder
        # as ~, and the scratch SDP is outside the home folder, so its path is right on that one line; no other stamp
        # line may hold it)
        self.assertEqual([l for l in stamp.split("\n") if self._t.name in l], ["qnx_host=" + self.r.qnx_host],
                         "T14: the scratch folder's absolute path is on a stamp line other than qnx_host")
        rc, out = self.r.make("image", "PROFILE=hello")
        self.assertEqual(rc, 0, "T14: make image failed\n" + out)
        man = kv(self.r.manifest())
        for key in ("mkqnximage_path", "mkqnximage_sha256", "mkqnximage_package", "mkifs_path", "mkifs_sha256",
                    "mkifs_package"):
            self.assertIn(key, man, "T14: the manifest has no %s line\n%s" % (key, self.r.manifest()))


class T15Make(Case):
    def test_t15_the_system_make_is_recorded(self):
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, "T15: make target failed\n" + out)
        version = subprocess.run(["/usr/bin/make", "--version"], capture_output=True, text=True,
                                 timeout=60).stdout.split("\n")[0].split()[-1]
        k = self.stamp_kv()
        self.assertEqual((k.get("make_path"), k.get("make_source"), k.get("make_version")),
                         ("/usr/bin/make", "system", version), "T15: " + self.r.stamp())

    def test_t15_another_make_is_refused(self):
        other = os.path.join(self._t.name, "othermake", "make")
        os.makedirs(os.path.dirname(other))
        shutil.copy2("/usr/bin/make", other)
        rc, out = self.r.run([other, "--no-print-directory", "target"])
        self.assertNotEqual(rc, 0, "T15: a make that is neither the system's nor the SDP's ran the build\n" + out)
        self.assertIn("neither /usr/bin/make nor the SDP's make", out, "T15: " + out)


class T16FixedPath(Case):
    def test_t16_planted_python3_env_and_grep_are_never_run(self):
        self.plant_logging("python3", "env", "grep")
        rc, out = self.r.make("target")
        self.assertEqual(rc, 0, "T16: make target failed\n" + out)
        for n in ("python3", "env", "grep"):
            self.assertFalse(self.ran(n), "T16: the planted %s ran in a build recipe\n%s" % (n, out))


class T18Scripts(Case):
    def run_script(self, *argv):
        env = no_git_env({"PATH": self.r.tools + os.pathsep + os.environ["PATH"]})
        p = subprocess.run([sys.executable, "-I", "-B"] + list(argv), capture_output=True, text=True, timeout=120,
                           env=env, cwd=self.r.repo)
        return p.returncode, p.stdout + p.stderr

    def test_t18_freeze_check_and_matrix_input_never_run_a_planted_git(self):
        for name in ("freeze_check.py", "matrix_input.py"):
            shutil.copy2(os.path.join(REPO, "host", name), self.r.path("host/" + name))
        self.plant_logging("git")
        rc, out = self.run_script(self.r.path("host/freeze_check.py"), self.r.repo, "T-02")
        self.assertFalse(self.ran("git"), "T18: freeze_check.py ran the planted git\n" + out)
        rc, out = self.run_script(self.r.path("host/matrix_input.py"), self.r.repo, "target/hello/hello.c", "ctl-x")
        self.assertFalse(self.ran("git"), "T18: matrix_input.py ran the planted git\n" + out)


class T19PathGit(unittest.TestCase):
    def test_t19_path_git_has_one_caller(self):
        name = "path" + "_git("
        callers = set()
        for top in ("host", "checker", "tools", "docs/evidence"):
            for d, _dirs, files in os.walk(os.path.join(REPO, top)):
                for f in files:
                    if f.endswith((".py", ".sh")):
                        p = os.path.join(d, f)
                        with open(p, encoding="utf-8", errors="replace") as fh:
                            if name in fh.read():
                                callers.add(os.path.relpath(p, REPO).replace(os.sep, "/"))
        for f in ("Makefile", "verify.sh"):
            with open(os.path.join(REPO, f), encoding="utf-8") as fh:
                if name in fh.read():
                    callers.add(f)
        self.assertEqual(callers, {"host/src_stamp.py", "host/verify_report.py"},
                         "T19: the unpinned git is used by %s" % sorted(callers))


class T20CommittedLock(unittest.TestCase):
    def test_t20_the_committed_git_line_is_this_machines_git(self):
        with open(os.path.join(REPO, "locks", "host-tools.lock"), encoding="utf-8") as f:
            lines = [l for l in f.read().split("\n") if l.startswith("git ")]
        self.assertEqual(lines, [git_lock_line()],
                         "T20: locks/host-tools.lock's git line is not this machine's /usr/bin/git (a new git needs "
                         "the lead's OK for a new line)")


if __name__ == "__main__":
    unittest.main()
