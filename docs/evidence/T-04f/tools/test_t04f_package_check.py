#!/usr/bin/env python3
"""T-04f QF2 (finding F2, ruling R294): T-04b's package check reads each copied file's source as it was at the commit
that committed the package, a fixed full hash in the tool, never the working tree.

Each case runs this checkout's docs/evidence/T-04b/tools/ inside a scratch clone of this repository (`git clone
--shared --no-checkout`, then only the paths the check reads), so nothing of the repository is written:
  P1  both packages pass while docs/controller-guide.md and docs/device-contract.md are edited in the clone (red
      before R294: the check compared the copies with the working tree, so any doc edit failed it);
  P2  a one-byte change to the contract-only package's copy of each doc, with the package's listing remade so that
      only the byte check can see it, fails that file's byte check and no other file's;
  P3  the check names, for each package, the commit it reads, and that commit is the last one that changed the
      package (its folder or its listing);
  P4  with no git to run (PATH holds an empty folder), every copied file's byte check fails and the check exits 1:
      sources it cannot read are a failure, never a pass (red before R294, which read the working tree, not git).
git runs with every GIT_* variable removed and no system or global config (R43), as the check's own git does."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
TOOLS = "docs/evidence/T-04b/tools"
PACKAGES = "docs/evidence/T-04b/packages"
DOCS = ("controller-guide.md", "device-contract.md")
# what the check reads: the packages, its own folder, and the sources the old (working-tree) form read
PATHS = (PACKAGES, TOOLS, "docs/controller-guide.md", "docs/device-contract.md", "target/include",
         "target/controllers/plain.c", "tests/host/plain_unit.c")


def git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return env


def git(root, *args):
    p = subprocess.run(["git", "--no-replace-objects", "-C", root] + list(args), capture_output=True, text=True,
                       env=git_env(), timeout=300)
    if p.returncode != 0:
        raise AssertionError("git %s: %s" % (" ".join(args), p.stderr.strip()))
    return p.stdout


class PackageCheckAtCommit(unittest.TestCase):
    longMessage = False

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.clone = os.path.join(self._t.name, "repo")
        git(REPO, "clone", "--quiet", "--shared", "--no-checkout", "--", REPO, self.clone)
        git(self.clone, "checkout", "--quiet", "HEAD", "--", *PATHS)
        shutil.rmtree(os.path.join(self.clone, TOOLS))   # this checkout's tool, not the committed one
        shutil.copytree(os.path.join(REPO, TOOLS), os.path.join(self.clone, TOOLS),
                        ignore=shutil.ignore_patterns("__pycache__"))

    def tearDown(self):
        self._t.cleanup()

    def check(self, kind, env=None):
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(self.clone, TOOLS, "package_check.py"), kind],
                           capture_output=True, text=True, env=env or git_env(), timeout=300)
        return p.returncode, p.stdout + p.stderr

    def test_p1_the_docs_edited_in_the_clone_change_nothing(self):
        for doc in DOCS:
            with open(os.path.join(self.clone, "docs", doc), "a", encoding="utf-8") as f:
                f.write("\nA line a later card added.\n")
        for kind in ("ai-scene", "contract-only"):
            rc, out = self.check(kind)
            self.assertEqual(rc, 0, "P1 %s: the package check failed with the docs edited\n%s" % (kind, out))
            self.assertIn("package check (%s): every CHECK passed" % kind, out,
                          "P1 %s: no every-CHECK-passed line\n%s" % (kind, out))

    def test_p2_one_byte_changed_in_each_doc_copy_fails(self):
        sys.path.insert(0, os.path.join(self.clone, TOOLS))
        try:
            import listing
        finally:
            sys.path.pop(0)
        root = os.path.join(self.clone, PACKAGES, "contract-only")
        for doc in DOCS:
            path = os.path.join(root, doc)
            with open(path, "rb") as f:
                orig = f.read()
            i = len(orig) // 2
            with open(path, "wb") as f:
                f.write(orig[:i] + bytes([orig[i] ^ 0x01]) + orig[i + 1:])
            with open(os.path.join(self.clone, PACKAGES, "contract-only.sha256"), "w", encoding="utf-8") as f:
                f.write(listing.text(listing.make(root)))
            rc, out = self.check("contract-only")
            other = [d for d in DOCS if d != doc][0]
            self.assertEqual(rc, 1, "P2 %s: a one-byte change was not refused\n%s" % (doc, out))
            self.assertIn("CHECK FAIL %s is docs/%s, byte for byte" % (doc, doc), out,
                          "P2 %s: the byte check did not fail\n%s" % (doc, out))
            self.assertIn("CHECK PASS %s is docs/%s, byte for byte" % (other, other), out,
                          "P2 %s: the other doc's check did not pass\n%s" % (doc, out))
            self.assertIn("CHECK PASS the folder equals contract-only.sha256 (no difference)", out,
                          "P2 %s: the remade listing was not accepted, so the byte check was not alone\n%s"
                          % (doc, out))
            with open(path, "wb") as f:
                f.write(orig)
            git(self.clone, "checkout", "--quiet", "HEAD", "--", PACKAGES + "/contract-only.sha256")

    def test_p3_each_package_names_its_commit(self):
        for kind in ("ai-scene", "contract-only"):
            last = git(REPO, "log", "-1", "--format=%H", "--", "%s/%s" % (PACKAGES, kind),
                       "%s/%s.sha256" % (PACKAGES, kind)).strip()
            self.assertRegex(last, r"\A[0-9a-f]{40}\Z", "P3 %s: no commit changed the package" % kind)
            rc, out = self.check(kind)
            self.assertIn("package sources: read at commit %s, the commit that committed the %s package" % (last, kind),
                          out, "P3 %s: the check does not name %s\n%s" % (kind, last, out))

    def test_p4_no_git_is_a_failure(self):
        empty = os.path.join(self._t.name, "no-git")
        os.mkdir(empty)
        for kind, rels in (("ai-scene", ("include/ctrl_rule.h", "include/sim_motor.h", "plain.c")),
                           ("contract-only", ("controller-guide.md", "device-contract.md", "include/sim_motor.h"))):
            rc, out = self.check(kind, dict(git_env(), PATH=empty))
            self.assertEqual(rc, 1, "P4 %s: the check did not fail without git\n%s" % (kind, out))
            self.assertIn("package sources: git could not be run", out, "P4 %s: no git message\n%s" % (kind, out))
            for rel in rels:
                self.assertRegex(out, r"(?m)^CHECK FAIL %s is " % rel.replace(".", r"\."),
                                 "P4 %s: %s's byte check did not fail\n%s" % (kind, rel, out))
            self.assertNotRegex(out, r"(?m)^CHECK PASS \S+ is \S+.*, byte for byte$",
                                "P4 %s: a byte check passed without git\n%s" % (kind, out))


if __name__ == "__main__":
    unittest.main()
