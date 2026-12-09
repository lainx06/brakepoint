"""T-12b step 1 (R392 item 7, R394 items 2 and 13, Q-A5b (a)): tools/loop/review.sh writes the mirror folder as
`<mirror>` in every raw file, as it writes the home folder as `~`.

The mirror's path comes from the `mirror=` line of ~/.crashlab-loop.conf when there is one; it is replaced as data
before the home folder (a mirror under the home folder is still named `<mirror>`). With no conf, or a mirror line that
is `/` or not absolute, nothing is replaced. The round runs with P-01's fake `codex` and its scratch helper
(docs/evidence/P-01/tools/loopkit.py and test_loop_review.py, read only), in build/p01-tests/<name>/ with TMPDIR in
that folder. P-01's own review tests stay as they are.
"""

import os
import sys
import unittest

P01_TOOLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "P-01", "tools")
sys.path.insert(0, os.path.realpath(P01_TOOLS))

from loopkit import Scratch                      # noqa: E402
from test_loop_review import FAKE, HELP          # noqa: E402

RAW_NAMES = ("commands.txt", "versions.txt", "codex-exec-help.txt", "codex-events.jsonl", "codex-stderr.txt",
             "codex-last-message.txt", "scrub.txt")


class ReviewMirror(unittest.TestCase):
    maxDiff = None
    longMessage = False

    def start(self, name, where="repo", conf_line=None):
        """where: "repo" (no mirror), "mirror" (the scratch's mirror/), "home" (a mirror inside the scratch home)."""
        self.s = Scratch(name)
        self.head = self.s.make_repo({"README.md": "r\n", "docs/x.md": "x\n"})
        tmp = os.path.join(self.s.top, "tmp")
        os.makedirs(tmp)
        self.bin = os.path.join(self.s.top, "bin")
        self.s.write(os.path.join(self.bin, "help.txt"), HELP)
        self.s.write(os.path.join(self.bin, "codex"), FAKE, 0o755)
        self.s.write(os.path.join(self.s.home, ".codex", "config.toml"),
                     'model = "fake-model"\nmodel_reasoning_effort = "low"\n')
        self.env = dict(self.s.env, PATH=self.bin + ":/usr/bin:/bin", TMPDIR=tmp)
        mirror = {"repo": None, "mirror": self.s.mirror, "home": os.path.join(self.s.home, "mirror")}[where]
        if conf_line is not None:
            self.s.write(os.path.join(self.s.home, ".crashlab-loop.conf"), conf_line + "\n")
        elif mirror is not None:
            self.s.conf(mirror)
        self.mirror = mirror
        self.prompt = os.path.join(mirror or os.path.join(self.s.repo, "docs"), "_lead", "p.md")
        self.s.write(self.prompt, "Say hello in one line.\n# file: docs/x.md\n")

    def round(self, tag):
        r = self.s.run("review.sh", "R-7", self.head[:10], self.prompt, "codex", env=self.env)
        self.assertEqual(r.returncode, 0, "%s: review.sh exit %d: %s%s" % (tag, r.returncode, r.stdout, r.stderr))
        raw = os.path.join(self.s.repo, "docs", "evidence", "reviews", "raw", "R-7")
        self.assertEqual(sorted(os.listdir(raw)), sorted(RAW_NAMES), "%s: raw files" % tag)
        text = {}
        for name in RAW_NAMES:
            with open(os.path.join(raw, name), encoding="utf-8") as f:
                text[name] = f.read()
        return text

    def test_red_the_mirror_becomes_a_name(self):
        self.start("t12b-mirror-1", "mirror")
        text = self.round("T12b-RM-1")
        for name, body in text.items():
            self.assertNotIn(self.mirror, body, "T12b-RM-1: the mirror's path is in %s" % name)
            self.assertNotIn(self.s.home, body, "T12b-RM-1: the home folder is in %s" % name)
        self.assertIn("prompt=<mirror>/_lead/p.md sha256=", text["commands.txt"], "T12b-RM-1: " + text["commands.txt"])

    def test_red_a_mirror_in_the_home_folder_is_named_first(self):
        self.start("t12b-mirror-2", "home")
        text = self.round("T12b-RM-2")
        self.assertIn("prompt=<mirror>/_lead/p.md sha256=", text["commands.txt"], "T12b-RM-2: " + text["commands.txt"])
        self.assertNotIn("~/mirror", text["commands.txt"], "T12b-RM-2: " + text["commands.txt"])

    def test_no_conf_replaces_nothing(self):
        self.start("t12b-mirror-3")
        text = self.round("T12b-RM-3")
        for name, body in text.items():
            if name != "scrub.txt":                  # its note names both replacements
                self.assertNotIn("<mirror>", body, "T12b-RM-3: %s" % name)
        self.assertIn("prompt=%s sha256=" % self.prompt, text["commands.txt"], "T12b-RM-3: " + text["commands.txt"])

    def test_a_root_or_relative_mirror_line_is_not_used(self):
        for i, line in enumerate(("mirror=/", "mirror=relative/mirror", "mirror=")):
            with self.subTest(line=line):
                self.start("t12b-mirror-4%d" % i, conf_line=line)
                text = self.round("T12b-RM-4")
                for name, body in text.items():
                    if name != "scrub.txt":
                        self.assertNotIn("<mirror>", body, "T12b-RM-4: %r: %s" % (line, name))
                self.assertIn("prompt=%s sha256=" % self.prompt, text["commands.txt"],
                              "T12b-RM-4: %r: %s" % (line, text["commands.txt"]))


if __name__ == "__main__":
    unittest.main()
