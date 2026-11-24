"""T-01c T17 (plan 1.5, scope 5, ruling R268): the frozen readers still accept the lock file and the stamp the new
Makefile writes, shown on copies.

  T17a  the three readers of locks/host-tools.lock (host/evidence.py read_locks(), frozen; host/qemu-run.sh;
        tools/loop/execguard.py pinned_qemu_sha256()) read the committed lock, which holds a git line, as they read
        it without that line;
  T17b  evidence.run_problems() on a committed run gives the same problems with a copy of the committed locks/ as
        with that copy less its git line;
  T17c  a committed matrix run, copied twice: the control copy unchanged, the other with the lines a scratch build
        by this repository's Makefile adds (the stamp's and the manifest's new keys) inserted where `make image` puts
        them, and the copy's deploy-manifest.sha256 and env.txt manifest_sha256 made to match. evidence.run_problems()
        and host/a6_check.py (frozen) give the same result on both copies, and the same as on the committed folder.
Red on the base commit: the committed lock has no git line and the base Makefile writes none of the new lines.
Nothing here writes the real repository. Every failure message starts with its tag."""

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
from scratch_repo import REPO, ScratchRepo  # noqa: E402

sys.path.insert(0, os.path.join(REPO, "host"))
import evidence  # noqa: E402

sys.path.insert(0, os.path.join(REPO, "tools", "loop"))
import execguard  # noqa: E402

import test_qemu_run  # noqa: E402

LOCK = os.path.join(REPO, "locks", "host-tools.lock")
MATRIX_RUN = os.path.join(REPO, "docs", "evidence", "T-04d", "runs", "matrix-logblock-20261119T175705Z")
SIM_RUN = os.path.join(REPO, "docs", "evidence", "T-04d", "runs", "sim-20261119T174932Z")
# the keys plan 1.5 adds: in the build stamp (make target) and in the manifest (make image)
# (qcc_flags= and mkqnximage_cmd= are older lines, not new ones)
STAMP_KEYS = re.compile(r"^(git_path|git_sha256|git_version|make_[a-z]+|qnx_host|qcc_(?!flags=)[a-z]+|elf_check_[a-z]+)=|"
                        r"^elf_check \S+ \S+$")
IMAGE_KEYS = re.compile(r"^(mkqnximage_(?!cmd=)|mkifs_|mkqnx6fsimg_|diskimage_|mkfatfsimg_|secpolcompile_)[a-z]+=")


def no_git_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def committed_lock_lines():
    with open(LOCK, encoding="utf-8") as f:
        return f.read().split("\n")


def git_lines():
    return [l for l in committed_lock_lines() if l.startswith("git ")]


class LockCase(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.assertEqual(len(git_lines()), 1, "T17: the committed locks/host-tools.lock has no single git line")
        self.new = os.path.join(self._t.name, "new")
        self.old = os.path.join(self._t.name, "old")
        shutil.copytree(os.path.join(REPO, "locks"), self.new)
        shutil.copytree(os.path.join(REPO, "locks"), self.old)
        with open(os.path.join(self.old, "host-tools.lock"), "w", encoding="utf-8") as f:
            f.write("\n".join(l for l in committed_lock_lines() if not l.startswith("git ")))

    def tearDown(self):
        self._t.cleanup()


class T17aLockReaders(LockCase):
    def test_t17a_evidence_and_execguard_read_the_same_qemu_line(self):
        new, old = evidence.read_locks(self.new), evidence.read_locks(self.old)
        self.assertIsNotNone(new["qemu"], "T17a: evidence.read_locks() found no single qemu line in the new lock")
        self.assertEqual((new["qemu"], new["accel"]), (old["qemu"], old["accel"]), "T17a: evidence.read_locks()")
        a = execguard.pinned_qemu_sha256(os.path.join(self.new, "host-tools.lock"))
        b = execguard.pinned_qemu_sha256(os.path.join(self.old, "host-tools.lock"))
        self.assertIsNotNone(a, "T17a: execguard found no single qemu line in the new lock")
        self.assertEqual(a, b, "T17a: execguard.pinned_qemu_sha256()")

    def test_t17a_qemu_run_accepts_a_lock_with_the_git_line(self):
        results = {}
        for label, extra in (("without", []), ("with", git_lines())):
            with tempfile.TemporaryDirectory() as t:
                s = test_qemu_run.Scratch(t)
                with open(os.path.join(s.bin, "qemu-system-x86_64"), "rb") as f:
                    sha = hashlib.sha256(f.read()).hexdigest()
                s.pin_qemu(lines=["# test lock", "qemu-system-x86_64 sha256=%s version=%s"
                                  % (sha, test_qemu_run.FAKE_VERSION)] + extra)
                rc, out, ev = s.run("clean")
                self.assertEqual(rc, 0, "T17a: qemu-run.sh refused the lock %s the git line\n%s" % (label, out))
                env = s.read_kv(os.path.join(ev, "env.txt"))
                results[label] = (env.get("qemu_identity"), env.get("qemu_version"))
        self.assertEqual(results["with"], results["without"], "T17a: qemu-run.sh's QEMU identity")


class T17bRunProblems(LockCase):
    def test_t17b_run_problems_with_the_new_lock(self):
        for run in (SIM_RUN, MATRIX_RUN):
            with self.subTest(run=os.path.basename(run)):
                self.assertEqual(evidence.run_problems(run, self.new), evidence.run_problems(run, self.old),
                                 "T17b: evidence.run_problems() differs with the git line")
                self.assertEqual(evidence.run_problems(run, self.new), [], "T17b: the committed run has problems")


def new_lines_from_a_scratch_build(root):
    """The lines this repository's Makefile adds (plan 1.5), from a scratch build: (stamp lines, image lines)."""
    r = ScratchRepo(root)
    for target in (["target"], ["image", "PROFILE=hello"]):
        rc, out = r.make(*target)
        if rc != 0:
            raise AssertionError("T17c: the scratch make %s failed\n%s" % (" ".join(target), out))
    lines = r.manifest().split("\n")
    stamp = [l for l in lines if STAMP_KEYS.match(l)]
    image = [l for l in lines if IMAGE_KEYS.match(l)]
    return stamp, image


def insert_lines(run_dir, stamp, image):
    """Put the stamp lines after src_blob_mismatches= and the image lines after mkqnximage_cmd= (where `make image`
    writes them), then make deploy-manifest.sha256 and env.txt's manifest_sha256 match the new manifest."""
    man_path = os.path.join(run_dir, "deploy-manifest.txt")
    with open(man_path, "rb") as f:
        lines = f.read().decode("latin-1").split("\n")
    out = []
    for l in lines:
        out.append(l)
        if l.startswith("src_blob_mismatches="):
            out += stamp
        elif l.startswith("mkqnximage_cmd="):
            out += image
    data = "\n".join(out).encode("latin-1")
    with open(man_path, "wb") as f:
        f.write(data)
    digest = hashlib.sha256(data).hexdigest()
    sha_path = os.path.join(run_dir, "deploy-manifest.sha256")
    with open(sha_path, encoding="latin-1") as f:
        old = f.read()
    with open(sha_path, "w", encoding="latin-1") as f:
        f.write(re.sub(r"^[0-9a-f]{64}", digest, old))
    env_path = os.path.join(run_dir, "env.txt")
    with open(env_path, encoding="latin-1") as f:
        env = f.read()
    with open(env_path, "w", encoding="latin-1") as f:
        f.write(re.sub(r"(?m)^manifest_sha256=[0-9a-f]{64}$", "manifest_sha256=" + digest, env))
    return data


def a6(runs_dir, run_id):
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(REPO, "host", "a6_check.py"), runs_dir, "--only",
                        run_id], capture_output=True, text=True, timeout=600, env=no_git_env(), cwd=REPO)
    return p.returncode, (p.stdout + p.stderr).replace(runs_dir, "<RUNS>")


class T17cStampLines(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._t.cleanup()

    def test_t17c_the_frozen_readers_accept_the_new_stamp_lines(self):
        stamp, image = new_lines_from_a_scratch_build(os.path.join(self._t.name, "scratch"))
        keys = {l.split("=", 1)[0] if "=" in l else l.split()[0] for l in stamp + image}
        for k in ("git_path", "make_path", "qcc_path", "elf_check_failures", "elf_check", "mkqnximage_path",
                  "mkifs_path"):
            self.assertIn(k, keys, "T17c: the scratch build wrote no %s line" % k)
        run_id = os.path.basename(MATRIX_RUN)
        control = os.path.join(self._t.name, "control")
        changed = os.path.join(self._t.name, "changed")
        for d in (control, changed):
            shutil.copytree(MATRIX_RUN, os.path.join(d, run_id))
        data = insert_lines(os.path.join(changed, run_id), stamp, image)
        for l in stamp + image:
            self.assertIn(l.encode("latin-1"), data, "T17c: line not inserted: %s" % l)
        locks = os.path.join(REPO, "locks")
        self.assertEqual(evidence.run_problems(os.path.join(control, run_id), locks),
                         evidence.run_problems(MATRIX_RUN, locks), "T17c: the control copy differs (the copying)")
        self.assertEqual(evidence.run_problems(os.path.join(changed, run_id), locks), [],
                         "T17c: evidence.run_problems() refuses the run with the new lines")
        rc_c, out_c = a6(control, run_id)
        rc_n, out_n = a6(changed, run_id)
        self.assertEqual((rc_n, out_n), (rc_c, out_c), "T17c: host/a6_check.py differs with the new lines")


if __name__ == "__main__":
    unittest.main()
