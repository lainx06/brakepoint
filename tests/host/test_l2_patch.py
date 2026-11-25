"""T-02 L2: docs/evidence/T-02/l2-prefix-map.patch (the reviewed Makefile change, applied after the red second-clone
build). It is in the Makefile: it no longer applies forward, each line it adds is a Makefile line, in the patch's order
(R269), and no line it removes is back. (Until T-01c the check was that it reverses; T-01c's scope 3 rewrote its
context line `QCC := qcc`, so the context lines are not checked.) Applied to a scratch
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
        self.assertNotEqual(forward.returncode, 0, "the L2 patch applies forward: it is not in the Makefile")
        # T-01c (the stated reason for the changed check): T-01c rewrote the patch's context line `QCC := qcc` (scope
        # 3), so `git apply --check -R` no longer matches although every L2 line is in the Makefile. The check is now
        # the patch's own lines: each line it adds is a line of the Makefile, and each line it removes is not.
        with open(PATCH, encoding="utf-8") as f:
            body = [l for l in f.read().split("\n") if not l.startswith(("+++", "---"))]
        with open(os.path.join(REPO, "Makefile"), encoding="utf-8") as f:
            makefile = f.read().split("\n")
        added = [l[1:] for l in body if l.startswith("+")]
        removed = [l[1:] for l in body if l.startswith("-")]
        self.assertTrue(added and removed)
        # T-01d (scope 1, R276; the stated reason for the changed check): every Makefile assignment but the inputs is an
        # override, so the patch's two assignment lines (PATHMAP, PATHMAP_RECORD) stand in the Makefile with
        # `override ` before them. An added line that is an assignment must be there with that prefix (stricter);
        # every other added line is compared word for word, as before.
        assign = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\s*(:=|\?=|\+=|=)")
        added = ["override " + l if assign.match(l) else l for l in added]
        self.assertEqual([l for l in added if l not in makefile], [], "L2 lines missing from the Makefile")
        self.assertEqual([l for l in removed if l in makefile], [], "lines the L2 patch removed are back")
        # R269 (the stated reason for the stricter check): the lines the patch adds must also stand in the Makefile in
        # the patch's order, as an ordered subsequence of the Makefile's lines. The context lines stay unchecked, since
        # T-01c's scope 3 rewrote the context line `QCC := qcc`.
        at, out_of_order = 0, []
        for line in added:
            try:
                at = makefile.index(line, at) + 1
            except ValueError:
                out_of_order.append(line)
        self.assertEqual(out_of_order, [], "R269: L2 lines not in the patch's order in the Makefile")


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
        # T-01c (the stated reason for the changed check): the manifest's qnx_host line names $QNX_HOST (plan 1.3),
        # and the scratch SDP sits beside the checkout under the same temporary root; no other line may hold that root
        self.assertEqual([l for l in man.split("\n") if self._t.name in l], ["qnx_host=" + self.r.qnx_host])


if __name__ == "__main__":
    unittest.main()
