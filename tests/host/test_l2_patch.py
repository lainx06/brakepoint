"""T-02 L2: docs/evidence/T-02/l2-prefix-map.patch (the reviewed Makefile change, applied after the red second-clone
build). Before it is applied it applies to the Makefile; after, it reverses; exactly one holds. Applied to a scratch
repository's Makefile (tests/host/scratch_repo.py, fake qcc), it passes -ffile-prefix-map=<checkout>=. to every compile
and records the flag in the manifest with the placeholder <repo>, so no absolute path reaches the manifest (plan fact
F7)."""

import os
import re
import subprocess
import tempfile
import unittest

from scratch_repo import REPO, ScratchRepo, kv

PATCH = os.path.join(REPO, "docs", "evidence", "T-02", "l2-prefix-map.patch")
LOGGING_QCC = r'''#!/bin/sh
# fake qcc that logs its arguments, then writes the helper's QNX-form ELF header (T-01c) and the source (last
# argument) to the -o output
echo "$@" >> "$QCC_ARGS_LOG"
out='' src=''
while [ $# -gt 0 ]; do
  case "$1" in -o) out=$2; shift 2; continue ;; esac
  src=$1; shift
done
cat "@ELF@" "$src" > "$out"
'''


class TestPatchState(unittest.TestCase):
    def test_applies_forward_or_is_applied(self):
        with open(PATCH, encoding="utf-8") as f:
            self.assertEqual(re.findall(r"(?m)^\+\+\+ (\S+)", f.read()), ["b/Makefile"])
        forward = subprocess.run(["git", "-C", REPO, "apply", "--check", PATCH], capture_output=True, text=True)
        reverse = subprocess.run(["git", "-C", REPO, "apply", "--check", "-R", PATCH], capture_output=True, text=True)
        self.assertEqual(sorted([forward.returncode == 0, reverse.returncode == 0]), [False, True],
                         forward.stderr + reverse.stderr)


class TestPatchedMakefile(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.r = ScratchRepo(self._t.name)
        text = self.r.read("Makefile")
        if "PATHMAP" not in text:   # not applied in this checkout yet: apply it to the scratch copy
            p = subprocess.run(["git", "-C", self.r.repo, "apply", PATCH], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.r.git("add", "Makefile")
            self.r.commit("L2 patch")
        self.args_log = os.path.join(self._t.name, "qcc-args.log")
        self.r.tool("qcc", LOGGING_QCC)

    def tearDown(self):
        self._t.cleanup()

    def test_every_compile_gets_the_path_map_and_the_manifest_only_the_placeholder(self):
        env = {"QCC_ARGS_LOG": self.args_log}
        rc, out = self.r.make("target", extra_env=env)
        self.assertEqual(rc, 0, out)
        rc, out = self.r.make("image", "PROFILE=hello", extra_env=env)
        self.assertEqual(rc, 0, out)
        with open(self.args_log, encoding="utf-8") as f:
            calls = f.read().splitlines()
        self.assertTrue(calls)
        root = os.path.realpath(self.r.repo)
        for c in calls:
            self.assertIn("-ffile-prefix-map=%s=." % root, c.replace(self.r.repo, root))
        man = self.r.manifest()
        self.assertTrue(kv(man)["qcc_flags"].endswith(" -ffile-prefix-map=<repo>=."), kv(man)["qcc_flags"])
        self.assertNotIn(self.r.repo, man)
        self.assertNotIn(root, man)
        self.assertNotIn(self._t.name, man)


if __name__ == "__main__":
    unittest.main()
