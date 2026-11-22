"""P-01 A4: tools/loop/review.sh, with a fake `codex` on PATH (no network, no real review round)."""

import os
import unittest

from loopkit import Scratch

# Lines in the form `codex exec --help` (codex-cli 0.169.0) prints them; the fake prints these.
HELP = """Run Codex non-interactively

Usage: codex exec [OPTIONS] [PROMPT]

Options:
  -c, --config <key=value>
          Override a configuration value that would otherwise be loaded from `~/.codex/config.toml`.
  -s, --sandbox <SANDBOX_MODE>
          Select the sandbox policy to use when executing model-generated shell commands
          [possible values: read-only, workspace-write, danger-full-access]
  -C, --cd <DIR>
          Tell the agent to use the specified directory as its working root
      --cyber-access-program <PROGRAM>
          [possible values: standard, daybreak_blue, daybreak_red]
      --ephemeral
          Run without persisting session files to disk
      --color <COLOR>
          [possible values: always, never, auto]
      --json
          Print events to stdout as JSONL
  -o, --output-last-message <FILE>
          Specifies file where the last message from the agent should be written
"""

FAKE = r"""#!/bin/bash
case "$1 ${2:-}" in
  "--version ") echo "codex-cli 0.0-fake"; exit 0 ;;
  "exec --help") cat "$(dirname "$0")/help.txt"; exit 0 ;;
  "login status") echo "Logged in (fake)"; exit 0 ;;
esac
log=$HOME/fake-codex-calls.txt
{ echo "cwd=$PWD"; printf 'arg=%s\n' "$@"; echo "stdin=$(cat)"; } >> "$log"
for a in "$@"; do [ "${prev:-}" = --output-last-message ] && echo "last message from fake" > "$a"; prev=$a; done
echo "{\"type\":\"event\",\"cwd\":\"$PWD\"}"
exit 0
"""


class ReviewSh(unittest.TestCase):
    def setUp(self):
        self.s = Scratch("review")
        self.head = self.s.make_repo({"README.md": "r\n", "docs/x.md": "x\n"})
        self.bin = os.path.join(self.s.top, "bin")
        self.s.write(os.path.join(self.bin, "help.txt"), HELP)
        self.s.write(os.path.join(self.bin, "codex"), FAKE, 0o755)
        self.s.write(os.path.join(self.s.home, ".codex", "config.toml"),
                     'model = "fake-model"\nmodel_reasoning_effort = "low"\n')
        self.env = dict(self.s.env, PATH=self.bin + ":/usr/bin:/bin")
        self.prompt = os.path.join(self.s.repo, "docs", "prompt.txt")
        self.s.write(self.prompt, "Say hello in one line.\n# file: docs/x.md\n")

    def run_review(self, *args):
        return self.s.run("review.sh", *args, env=self.env)

    def test_a4_dry_run_prints_the_codex_line_with_quoted_flags(self):
        r = self.run_review("--dry-run", "R-1", self.head[:12], self.prompt, "both")
        self.assertEqual(r.returncode, 0, "A4: " + r.stderr)
        self.assertIn("codex command: codex exec -C ~/breaker/R-1 --sandbox workspace-write "
                      "--cyber-access-program daybreak_blue --config model_reasoning_effort=\\\"xhigh\\\" "
                      "--ephemeral --json --color never --output-last-message "
                      "~/breaker/R-1/.review-codex-last-message.txt -", r.stdout.replace(self.s.home, "~"))
        for flag, line in [("-C", "-C, --cd <DIR>"), ("--sandbox", "-s, --sandbox <SANDBOX_MODE>"),
                           ("--sandbox workspace-write", "[possible values: read-only, workspace-write"),
                           ("--cyber-access-program daybreak_blue", "standard, daybreak_blue, daybreak_red]"),
                           ("--config", "-c, --config <key=value>"), ("--ephemeral", "--ephemeral"),
                           ("--json", "--json"), ("--color never", "always, never, auto"),
                           ("--output-last-message", "-o, --output-last-message <FILE>")]:
            q = [l for l in r.stdout.split("\n") if l.startswith("quoted: codex %s: " % flag)]
            self.assertEqual(len(q), 1, "A4: no quote for %s:\n%s" % (flag, r.stdout))
            self.assertIn(line, q[0])
        self.assertIn("quoted: codex -c model_reasoning_effort: the key is in ~/.codex/config.toml", r.stdout)
        self.assertIn("gemini reads only: docs/x.md", r.stdout)
        self.assertIn("OWNER STEP: gemini: not on PATH", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.s.home, "breaker")), "A4: a dry run made the clone")
        self.assertFalse(os.path.exists(os.path.join(self.s.repo, "docs", "evidence", "reviews")))

    def test_a4_a_flag_missing_from_help_is_an_owner_step(self):
        self.s.write(os.path.join(self.bin, "help.txt"), HELP.replace("--cyber-access-program", "--other"))
        r = self.run_review("R-2", self.head, self.prompt, "codex")
        self.assertEqual(r.returncode, 3, "A4: " + r.stdout + r.stderr)
        self.assertIn("OWNER STEP: codex: flag --cyber-access-program is not in its --help", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.s.home, "breaker", "R-2")), "A4: ran despite the step")

    def test_a4_missing_codex_and_missing_effort_key(self):
        os.remove(os.path.join(self.bin, "codex"))
        r = self.run_review("--dry-run", "R-3", self.head, self.prompt, "codex")
        self.assertIn("OWNER STEP: codex: not on PATH", r.stdout)
        self.s.write(os.path.join(self.bin, "codex"), FAKE, 0o755)
        self.s.write(os.path.join(self.s.home, ".codex", "config.toml"), 'model = "m"\n')
        r = self.run_review("R-3", self.head, self.prompt, "codex")
        self.assertEqual(r.returncode, 3)
        self.assertIn("model_reasoning_effort is not a key", r.stdout)

    def test_a4_refusals(self):
        cases = [("bad/round", self.head, self.prompt, "codex"), ("..", self.head, self.prompt, "codex"),
                 ("R-4", "master", self.prompt, "codex"), ("R-4", "f" * 40, self.prompt, "codex"),
                 ("R-4", self.head, os.path.join(self.s.top, "none.txt"), "codex"),
                 ("R-4", self.head, self.prompt, "claude")]
        for c in cases:
            r = self.run_review(*c)
            self.assertEqual(r.returncode, 2, "A4: accepted %r: %s" % (c, r.stdout))
        no_files = os.path.join(self.s.top, "p.txt")
        self.s.write(no_files, "no file lines\n")
        r = self.run_review("--dry-run", "R-4", self.head, no_files, "gemini")
        self.assertEqual(r.returncode, 2, "A4: Gemini without named files")
        os.makedirs(os.path.join(self.s.home, "breaker", "R-5"))
        r = self.run_review("R-5", self.head, self.prompt, "codex")
        self.assertEqual(r.returncode, 2, "A4: an existing clone folder was reused")

    def test_a4_a_round_with_the_fake_codex(self):
        self.s.write(os.path.join(self.s.repo, "README.md"), "changed after the commit\n")   # not in the clone
        r = self.run_review("R-6", self.head[:10], self.prompt, "codex")
        self.assertEqual(r.returncode, 0, "A4: " + r.stdout + r.stderr)
        clone = os.path.join(self.s.home, "breaker", "R-6")
        g = lambda *a: self.s.git("-C", clone, *a).stdout.strip()   # noqa: E731
        self.assertEqual(g("rev-parse", "HEAD"), self.head)
        self.assertEqual(g("remote"), "", "A4: the clone kept a remote")
        with open(os.path.join(clone, "README.md")) as f:
            self.assertEqual(f.read(), "r\n")
        with open(os.path.join(self.s.home, "fake-codex-calls.txt")) as f:
            calls = f.read()
        self.assertIn("cwd=" + clone + "\n", calls)
        self.assertIn("arg=--sandbox\narg=workspace-write\n", calls)
        self.assertIn("arg=--cyber-access-program\narg=daybreak_blue\n", calls)
        self.assertIn('arg=model_reasoning_effort="xhigh"\n', calls)
        self.assertIn("stdin=Say hello in one line.\n# file: docs/x.md\n", calls)
        raw = os.path.join(self.s.repo, "docs", "evidence", "reviews", "raw", "R-6")
        for name in ("commands.txt", "versions.txt", "codex-exec-help.txt", "codex-events.jsonl",
                     "codex-stderr.txt", "codex-last-message.txt", "scrub.txt"):
            self.assertTrue(os.path.isfile(os.path.join(raw, name)), "A4: no %s" % name)
        for name in os.listdir(raw):
            with open(os.path.join(raw, name)) as f:
                self.assertNotIn(self.s.home, f.read(), "A4: the home folder is in %s" % name)
        with open(os.path.join(raw, "codex-events.jsonl")) as f:
            self.assertIn('"cwd":"~/breaker/R-6"', f.read())
        with open(os.path.join(raw, "commands.txt")) as f:
            c = f.read()
        self.assertIn("codex exit=0", c)
        self.assertIn("commit=" + self.head, c)
        r = self.run_review("R-6", self.head, self.prompt, "codex")
        self.assertEqual(r.returncode, 2, "A4: a round was run twice")


if __name__ == "__main__":
    unittest.main()
