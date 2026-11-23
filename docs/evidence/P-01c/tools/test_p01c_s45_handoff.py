"""P-01c scopes 4 and 5 (D1, D2; R245, R246): handoff.sh reads its source once and never replaces a name silently.

C4 (D1): a source swapped for a symlink to a file outside the repository, after each of 1887d2d's four reads of it
(handoff.sh 46, 54, 59, 74), as the lead's close-count table, but deterministic: PATH shims for grep, git, sha256sum
and cat swap the source on their first call, then run the real tool. Each trial must end refused with nothing
published, or with the original bytes and a header sha256 equal to the body's; never the outside file.
C4h (D1, stricter): a hard link inside the repository to a file outside it is refused.
C5 (D2): a writer that writes into the hand-off's name as soon as the hand-off's hidden temp file appears; the writer's
text must survive and the hand-off must refuse. Red on 1887d2d's loop files: the final `mv -f` replaces it.
"""

import hashlib
import os
import shutil
import threading
import time
import unittest

from p01ckit import body_of, mirror_scratch, sha256

ORIGINAL = b"P01C_ORIGINAL_SOURCE\n" * 40
OUTSIDE = b"P01C_OUTSIDE_FILE\n"
SHIM = """#!/bin/bash
# P-01c C4 shim: on its first call, when P01C_SWAP_AT names this tool, the hand-off's source becomes a symlink to a
# file outside the repository; then the real tool runs.
if [ "${P01C_SWAP_AT:-}" = %(tool)s ] && [ ! -e "$P01C_SWAP_DONE" ]; then
  : > "$P01C_SWAP_DONE"
  /usr/bin/mv -- "$P01C_SWAP_SRC" "$P01C_SWAP_SRC.moved" && /usr/bin/ln -s -- "$P01C_SWAP_TO" "$P01C_SWAP_SRC"
fi
exec %(real)s "$@"
"""


class C4OneRead(unittest.TestCase):
    TOOLS = ("grep", "git", "sha256sum", "cat")

    def setUp(self):
        self.s = mirror_scratch("c4-handoff")
        self.bin = os.path.join(self.s.top, "shims")
        os.makedirs(self.bin)
        for tool in self.TOOLS:
            real = shutil.which(tool, path="/usr/bin:/bin")
            self.assertIsNotNone(real, "C4: no %s in /usr/bin or /bin" % tool)
            self.s.write(os.path.join(self.bin, tool), SHIM % {"tool": tool, "real": real}, 0o755)
        self.outside = os.path.join(self.s.home, "outside.txt")
        with open(self.outside, "wb") as f:
            f.write(OUTSIDE)
        self.hdir = os.path.join(self.s.mirror, "_handoff")

    def handoff_with_swap(self, tool):
        rel = "docs/evidence/P-01/src-%s.md" % tool
        src = os.path.join(self.s.repo, rel)
        os.makedirs(os.path.dirname(src), exist_ok=True)
        with open(src, "wb") as f:
            f.write(ORIGINAL)
        done = os.path.join(self.s.top, "swapped-%s" % tool)
        env = dict(self.s.env, PATH=self.bin + os.pathsep + self.s.env.get("PATH", ""), P01C_SWAP_AT=tool,
                   P01C_SWAP_SRC=src, P01C_SWAP_TO=self.outside, P01C_SWAP_DONE=done)
        r = self.s.run("handoff.sh", "--no-sync", rel, env=env)
        return r, os.path.join(self.hdir, "P-01-src-%s.md" % tool), os.path.exists(done)

    def test_c4_a_source_swapped_after_any_read_is_never_published_as_the_outside_file(self):
        bad = []
        for tool in self.TOOLS:
            r, dest, swapped = self.handoff_with_swap(tool)
            if not swapped:
                result = "no swap happened (the hand-off never ran %s)" % tool
            elif r.returncode != 0:
                left = [n for n in os.listdir(self.hdir) if n.startswith((".P-01-src-%s.md" % tool, "P-01-src-%s.md" % tool))] \
                    if os.path.isdir(self.hdir) else []
                result = "refused (exit %d), left in _handoff/: %s" % (r.returncode, left)
                if left:
                    bad.append("swap before %s: refused but left %s" % (tool, left))
            else:
                head, body = body_of(dest)
                hsha = head.rsplit("sha256=", 1)[-1].strip()
                result = "published: body %s, header sha256 %s the body's" % (
                    "the ORIGINAL" if body == ORIGINAL else "the OUTSIDE file" if body == OUTSIDE else "other bytes",
                    "equals" if hsha == hashlib.sha256(body).hexdigest() else "DIFFERS from")
                if body != ORIGINAL or hsha != hashlib.sha256(body).hexdigest():
                    bad.append("swap before %s: %s" % (tool, result))
            print("C4 swap before %s: %s" % (tool, result))
        self.assertEqual(bad, [], "C4 D1: a swapped source reached _handoff/:\n" + "\n".join(bad))

    def test_c4h_a_hard_link_to_a_file_outside_is_refused(self):
        rel = "docs/evidence/P-01/linked.md"
        os.makedirs(os.path.join(self.s.repo, "docs/evidence/P-01"), exist_ok=True)
        os.link(self.outside, os.path.join(self.s.repo, rel))
        r = self.s.run("handoff.sh", "--no-sync", rel)
        self.assertEqual(r.returncode, 2, "C4h: a file with two hard links was handed off (exit %d):\n%s"
                         % (r.returncode, r.stdout + r.stderr))
        self.assertFalse(os.path.exists(os.path.join(self.hdir, "P-01-linked.md")), "C4h: copied")


class C5NoSilentReplace(unittest.TestCase):
    NAME = "P-01-big.md"
    TEXT = b"EXISTING_CONTENT\n"

    def setUp(self):
        self.s = mirror_scratch("c5-handoff")
        self.hdir = os.path.join(self.s.mirror, "_handoff")
        src = os.path.join(self.s.repo, "docs/evidence/P-01/big.md")
        os.makedirs(os.path.dirname(src))
        with open(src, "wb") as f:
            for _ in range(32):
                f.write(b"P01C_BIG_SOURCE_LINE_0123456789abcdef\n" * 27594)        # about 1 MiB a round
        self.dest = os.path.join(self.hdir, self.NAME)

    def writer(self, state, stop):
        """When a hidden file of this hand-off appears in _handoff/, write TEXT into the hand-off's name."""
        while not stop.is_set():
            try:
                names = os.listdir(self.hdir)
            except FileNotFoundError:
                names = []
            if any(n.startswith("." + self.NAME + ".") for n in names):
                with open(self.dest, "wb") as f:
                    f.write(self.TEXT)
                state["wrote"] = time.monotonic()
                return
            time.sleep(0.0005)

    def test_c5_a_writer_into_the_name_is_never_replaced_silently(self):
        results = []
        for trial in range(5):
            if os.path.isdir(self.hdir):
                assert self.hdir.startswith(self.s.top + os.sep)
                shutil.rmtree(self.hdir)
            os.makedirs(self.hdir)
            state, stop = {}, threading.Event()
            t = threading.Thread(target=self.writer, args=(state, stop))
            t.start()
            r = self.s.run("handoff.sh", "--no-sync", "docs/evidence/P-01/big.md")
            stop.set()
            t.join(10)
            with open(self.dest, "rb") if os.path.exists(self.dest) else open(os.devnull, "rb") as f:
                kept = f.read() == self.TEXT
            if "wrote" not in state:
                results.append("trial %d: the writer never saw a hidden file (exit %d)" % (trial, r.returncode))
                continue
            if not kept:
                self.fail("C5 D2: the writer's text in _handoff/%s was replaced; the hand-off exited %d:\n%s"
                          % (self.NAME, r.returncode, r.stdout + r.stderr))
            if r.returncode == 0:
                results.append("trial %d: inconclusive (the writer came after the publish)" % trial)
                continue
            self.assertEqual(r.returncode, 2, "C5: refused with exit %d:\n%s" % (r.returncode, r.stderr))
            self.assertIn("exists", r.stderr, "C5: the refusal does not say the name exists:\n" + r.stderr)
            left = [n for n in os.listdir(self.hdir) if n != self.NAME]
            self.assertEqual(left, [], "C5: the refused hand-off left %s" % left)
            print("C5: trial %d: refused (exit 2), the writer's text kept, sha256 %s" % (trial, sha256(self.dest)))
            return
        self.fail("C5: no conclusive trial in 5:\n" + "\n".join(results))


if __name__ == "__main__":
    unittest.main()
