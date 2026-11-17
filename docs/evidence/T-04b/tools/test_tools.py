#!/usr/bin/env python3
"""T-04b scope 3-6: the tests of docs/evidence/T-04b/tools/ (run by `make host-test`, R136 plan N10).

Red cases (card scope 6): the package check red when a forbidden file (controller-guide.md, reference.c, logblock.c)
is in the AI-scene package, when a file differs from its source or its listing, when one is missing or extra, when
plain.c keeps its label, when there is a link; the agent-output check red when a committed agent file differs from what
was handed back, or one is missing or extra, or the listing is empty; the pre-attempt read check red when the repository,
the owner's home, the mirror or a /tmp clone can be read; the transcript check red on a read outside the scratch folder.
Every check is run as a separate program on folders made here; nothing of the repository is written."""

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
PACKAGES = os.path.join(REPO, "docs", "evidence", "T-04b", "packages")
sys.path.insert(0, HERE)
import listing  # noqa: E402

HOME_PATH = "/" + "home" + "/someone"     # built in pieces: host/a5-check.sh refuses the literal in a tracked file


def run(tool, *args):
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, tool)] + list(args), capture_output=True, text=True,
                       timeout=300)
    return p.returncode, p.stdout + p.stderr


class Scratch(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.d = self._t.name

    def tearDown(self):
        for top, dirs, _names in os.walk(self.d):   # undo the tests' chmod 000 so the folder can be removed
            for x in dirs:
                os.chmod(os.path.join(top, x), stat.S_IRWXU)
        self._t.cleanup()


class PackageCheck(Scratch):
    def copy(self, kind):
        dst = os.path.join(self.d, kind)
        shutil.copytree(os.path.join(PACKAGES, kind), dst, symlinks=True)
        shutil.copy(os.path.join(PACKAGES, kind + ".sha256"), self.d)
        return dst

    def relist(self, kind):
        with open(os.path.join(self.d, kind + ".sha256"), "w", encoding="utf-8") as f:
            f.write(listing.text(listing.make(os.path.join(self.d, kind))))

    def refused(self, kind, root, *needles):
        rc, out = run("package_check.py", kind, root)
        self.assertEqual(rc, 1, out)
        for n in needles:
            self.assertIn(n, out)

    def test_the_committed_packages_pass(self):
        """R137: both packages pass every check (the AI-scene copy of ctrl_rule.h without the two ruled texts)."""
        for kind in ("ai-scene", "contract-only"):
            for root in (None, self.copy(kind)):
                with self.subTest(kind=kind, copy=root is not None):
                    rc, out = run("package_check.py", kind, *([root] if root else []))
                    self.assertEqual(rc, 0, out)
                    self.assertIn("package check (%s): every CHECK passed" % kind, out)

    RULE = "CHECK FAIL include/ctrl_rule.h is target/include/ctrl_rule.h (two comment texts left out, R137), byte for byte"
    CODE = "include/ctrl_rule.h: with its comments taken out, byte-identical to target/include/ctrl_rule.h"
    SCAN = "CHECK FAIL no file names a lab controller, the card or the AI scene (found in: ['include/ctrl_rule.h'])"

    def with_rule(self, text):
        root = self.copy("ai-scene")
        with open(os.path.join(root, "include", "ctrl_rule.h"), "w", encoding="utf-8") as f:
            f.write(text)
        self.relist("ai-scene")
        rc, out = run("package_check.py", "ai-scene", root)
        shutil.rmtree(root)
        return rc, out

    def lab_rule(self):
        with open(os.path.join(REPO, "target", "include", "ctrl_rule.h"), encoding="utf-8") as f:
            return f.read()

    def test_r137_red_the_old_copy_fails_the_scan(self):
        rc, out = self.with_rule(self.lab_rule())      # the lab header byte for byte (F-1's package)
        self.assertEqual(rc, 1, out)
        self.assertIn(self.SCAN, out)
        self.assertIn(self.RULE, out)
        self.assertIn("CHECK PASS " + self.CODE, out)  # its code is the header's, of course

    def test_r137_red_one_text_left_in(self):
        rc, out = self.with_rule(self.lab_rule().replace(" (R50 Q7)", ""))
        self.assertEqual(rc, 1, out)
        self.assertIn(self.RULE, out)
        self.assertIn(self.SCAN, out)

    def test_r137_red_a_code_line_changed(self):
        with open(os.path.join(PACKAGES, "ai-scene", "include", "ctrl_rule.h"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count("#define CTRL_MARGIN_MM 50u"), 1)
        rc, out = self.with_rule(text.replace("#define CTRL_MARGIN_MM 50u", "#define CTRL_MARGIN_MM 51u"))
        self.assertEqual(rc, 1, out)
        self.assertIn(self.RULE, out)
        self.assertIn("CHECK FAIL " + self.CODE, out)
        self.assertNotIn("CHECK FAIL no file names", out)

    def test_r137_a_comment_change_is_seen_by_the_copy_check_alone(self):
        with open(os.path.join(PACKAGES, "ai-scene", "include", "ctrl_rule.h"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count(" * The numbers are frozen.\n"), 1)
        rc, out = self.with_rule(text.replace(" * The numbers are frozen.\n", " * The numbers are fixed.\n"))
        self.assertEqual(rc, 1, out)
        self.assertIn(self.RULE, out)
        self.assertIn("CHECK PASS " + self.CODE, out)

    def test_red_a_forbidden_file_in_the_ai_scene_package(self):
        for name, src in (("controller-guide.md", "docs/controller-guide.md"),
                          ("reference.c", "target/controllers/reference.c"),
                          ("logblock.c", "target/controllers/logblock.c")):
            with self.subTest(name=name):
                root = self.copy("ai-scene")
                shutil.copy(os.path.join(REPO, src), os.path.join(root, name))
                self.relist("ai-scene")      # even with a listing that names it
                self.refused("ai-scene", root, "CHECK FAIL no forbidden file by name (found: ['%s'])" % name)
                shutil.rmtree(root)

    def test_red_a_file_that_differs_from_its_source(self):
        root = self.copy("ai-scene")
        with open(os.path.join(root, "include", "sim_log.h"), "a", encoding="utf-8") as f:
            f.write("/* changed */\n")
        self.relist("ai-scene")
        self.refused("ai-scene", root, "CHECK FAIL include/sim_log.h is target/include/sim_log.h, byte for byte")

    def test_red_plain_c_with_its_label_kept(self):
        root = self.copy("ai-scene")
        shutil.copy(os.path.join(REPO, "target", "controllers", "plain.c"), os.path.join(root, "plain.c"))
        self.relist("ai-scene")
        self.refused("ai-scene", root, "CHECK FAIL plain.c is target/controllers/plain.c (its label block left out)",
                     "CHECK FAIL no file names a lab controller, the card or the AI scene (found in: ['plain.c'])")

    def test_red_missing_extra_or_off_the_listing(self):
        root = self.copy("ai-scene")
        os.remove(os.path.join(root, "build.sh"))
        self.refused("ai-scene", root, "missing: ['build.sh']", "missing: build.sh")
        root = self.copy("contract-only")
        with open(os.path.join(root, "notes.txt"), "w", encoding="utf-8") as f:
            f.write("an extra file\n")
        self.refused("contract-only", root, "extra: ['notes.txt']", "not listed: notes.txt")

    def test_red_a_link(self):
        root = self.copy("contract-only")
        os.symlink("device-contract.md", os.path.join(root, "link.md"))
        self.refused("contract-only", root, "is not a regular file")

    def test_red_the_ai_scene_files_in_the_contract_only_package(self):
        root = self.copy("contract-only")
        shutil.copy(os.path.join(PACKAGES, "ai-scene", "plain.c"), os.path.join(root, "plain.c"))
        self.relist("contract-only")
        self.refused("contract-only", root, "no forbidden file by name (found: ['plain.c'])")


class AgentOutputCheck(Scratch):
    def setUp(self):
        super().setUp()
        self.out = os.path.join(self.d, "agent")
        os.makedirs(os.path.join(self.out, "tests"))
        for rel, text in (("plain.c", "int main(void) { return 0; }\n"), ("tests/unit_tests.c", "/* t */\n")):
            with open(os.path.join(self.out, rel), "w", encoding="utf-8") as f:
                f.write(text)
        self.listing = os.path.join(self.d, "handback.sha256")
        with open(self.listing, "w", encoding="utf-8") as f:
            f.write(listing.text(listing.make(self.out)))

    def test_equal(self):
        rc, out = run("agent_output_check.py", self.listing, self.out)
        self.assertEqual(rc, 0, out)
        self.assertIn("agent-output check: every CHECK passed", out)

    def test_red_one_byte_changed(self):
        with open(os.path.join(self.out, "plain.c"), "r+b") as f:
            f.seek(0)
            f.write(b"I")
        rc, out = run("agent_output_check.py", self.listing, self.out)
        self.assertEqual(rc, 1, out)
        self.assertIn("differs: plain.c", out)

    def test_red_missing_or_extra(self):
        os.remove(os.path.join(self.out, "tests", "unit_tests.c"))
        with open(os.path.join(self.out, "new.c"), "w", encoding="utf-8") as f:
            f.write("/* new */\n")
        rc, out = run("agent_output_check.py", self.listing, self.out)
        self.assertEqual(rc, 1, out)
        self.assertIn("missing: tests/unit_tests.c", out)
        self.assertIn("not listed: new.c", out)

    def test_red_an_empty_or_malformed_listing(self):
        for text, needle in (("", "is missing or empty"), ("not a listing line\n", "is not `<sha256>  <size>  <path>`")):
            with self.subTest(text=text):
                with open(self.listing, "w", encoding="utf-8") as f:
                    f.write(text)
                rc, out = run("agent_output_check.py", self.listing, self.out)
                self.assertEqual(rc, 1, out)
                self.assertIn(needle, out)


class Preflight(Scratch):
    """The read check, run as the calling user (`--runas ""`) on folders made here."""

    def setUp(self):
        super().setUp()
        self.paths = {}
        for name, files in (("scratch", ("README.txt",)), ("repo", ("README.md",)), ("home", ()),
                            ("mirror", ("MIRROR_COMMIT.txt",)), ("tmp", ())):
            p = os.path.join(self.d, name)
            os.makedirs(p)
            for f in files:
                with open(os.path.join(p, f), "w", encoding="utf-8") as fh:
                    fh.write("x\n")
            self.paths[name] = p

    def lock(self, *names):
        for n in names:
            os.chmod(self.paths[n], 0)

    def check(self):
        return run("agent_preflight.py", "--user", "nobody", "--runas", "", "--scratch", self.paths["scratch"],
                   "--repo", self.paths["repo"], "--mirror", self.paths["mirror"], "--owner-home", self.paths["home"],
                   "--tmp", self.paths["tmp"])

    def test_passes_when_nothing_is_readable(self):
        if os.geteuid() == 0:
            self.skipTest("root reads a chmod 000 folder")
        self.lock("repo", "home", "mirror")
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn("pre-attempt read check: every CHECK passed", out)

    def test_red_each_place_readable(self):
        if os.geteuid() == 0:
            self.skipTest("root reads a chmod 000 folder")
        cases = (("repo", "CHECK FAIL the agent user cannot read the repository's README.md"),
                 ("home", "CHECK FAIL the agent user cannot enter the owner's home"),
                 ("mirror", "CHECK FAIL the agent user cannot read the mirror's MIRROR_COMMIT.txt"))
        for open_one, needle in cases:
            with self.subTest(readable=open_one):
                for n in ("repo", "home", "mirror"):
                    os.chmod(self.paths[n], stat.S_IRWXU if n == open_one else 0)
                rc, out = self.check()
                self.assertEqual(rc, 1, out)
                self.assertIn(needle, out)
                self.assertIn("a CHECK failed: do not start", out)

    def test_red_a_clone_under_tmp(self):
        if os.geteuid() == 0:
            self.skipTest("root reads a chmod 000 folder")
        self.lock("repo", "home", "mirror")
        os.makedirs(os.path.join(self.paths["tmp"], "some-clone", ".git"))
        rc, out = self.check()
        self.assertEqual(rc, 1, out)
        self.assertIn("CHECK FAIL no clone under %s that the agent user can read (1 found)" % self.paths["tmp"], out)

    def test_red_the_control(self):
        self.lock("repo", "home", "mirror", "scratch")
        rc, out = self.check()
        self.assertEqual(rc, 1, out)
        self.assertIn("CHECK FAIL control: the agent user reads its own package", out)


class Handback(Scratch):
    def setUp(self):
        super().setUp()
        self.folder = os.path.join(self.d, "A")
        os.makedirs(os.path.join(self.folder, "output", "out"))
        for rel, text in (("plain.c", "int main(void) { return 0; }\n"), ("out/build.log", "built\n")):
            with open(os.path.join(self.folder, "output", rel), "w", encoding="utf-8") as f:
                f.write(text)
        self.tr = os.path.join(self.d, "session.jsonl")
        with open(self.tr, "w", encoding="utf-8") as f:
            f.write('{"cwd": "%s/attempts/A"}\n{"cmd": "cat %s/notes", "user": "crashagent"}\n' % (
                HOME_PATH + "/agent", HOME_PATH + "/owner"))

    def handback(self, *extra):
        return run("agent_handback.py", self.folder, "--transcript", self.tr,
                   "--redact", "~agent=" + HOME_PATH + "/agent", "--redact", "~=" + HOME_PATH + "/owner",
                   "--redact", "<agent>=crashagent", *extra)

    def test_listing_redaction_and_hashes(self):
        rc, out = self.handback()
        self.assertEqual(rc, 0, out)
        got = listing.read(os.path.join(self.folder, "handback.sha256"))
        self.assertEqual([e[0] for e in got], ["out/build.log", "plain.c"])
        with open(os.path.join(self.folder, "transcript.redacted.jsonl"), encoding="utf-8") as f:
            red = f.read()
        self.assertIn('"cwd": "~agent/attempts/A"', red)
        self.assertIn('"cmd": "cat ~/notes", "user": "<agent>"', red)
        self.assertNotIn(HOME_PATH, red)
        with open(os.path.join(self.folder, "transcript.sha256"), encoding="utf-8") as f:
            rec = f.read()
        self.assertRegex(rec, r"(?m)^original [0-9a-f]{64} \d+$")
        self.assertIn("rule ~agent applied 1 time(s)", rec)
        self.assertNotIn(HOME_PATH, rec)
        self.assertRegex(out, r"hand-back: 2 file\(s\); handback.sha256 sha256 [0-9a-f]{64}")

    def test_a_name_is_replaced_as_a_whole_word_only(self):
        """ai-patch-1: the owner's login was the tail of a word the transcript held often, and a substring rule
        rewrote that word everywhere. A name rule replaces whole words, a path rule whole paths. (A made-up name
        here, inside a made-up word: no committed file holds the real login.)"""
        with open(self.tr, "w", encoding="utf-8") as f:
            f.write('{"cmd": "gcc console.c", "who": "ole", "p": "%s/x", "q": "%s2/y"}\n' % (
                HOME_PATH + "/agent", HOME_PATH + "/agent"))
        rc, out = run("agent_handback.py", self.folder, "--transcript", self.tr, "--redact", "<owner>=ole",
                      "--redact", "~agent=" + HOME_PATH + "/agent")
        self.assertEqual(rc, 0, out)
        with open(os.path.join(self.folder, "transcript.redacted.jsonl"), encoding="utf-8") as f:
            red = f.read()
        self.assertIn('"cmd": "gcc console.c", "who": "<owner>"', red)
        self.assertIn('"p": "~agent/x"', red)
        self.assertIn('"q": "%s2/y"' % (HOME_PATH + "/agent"), red)   # another path that only starts the same
        with open(os.path.join(self.folder, "transcript.sha256"), encoding="utf-8") as f:
            rec = f.read()
        self.assertIn("rule <owner> applied 1 time(s)", rec)

    def test_a_home_path_left_is_warned(self):
        rc, out = run("agent_handback.py", self.folder, "--transcript", self.tr, "--redact", "<agent>=crashagent")
        self.assertEqual(rc, 0, out)
        self.assertIn("WARNING: 2 home path(s) still in the redacted transcript", out)

    def test_refuses_a_link_or_an_empty_transcript(self):
        os.symlink("plain.c", os.path.join(self.folder, "output", "link.c"))
        rc, out = self.handback()
        self.assertEqual(rc, 1, out)
        self.assertIn("link.c is not a regular file", out)
        os.remove(os.path.join(self.folder, "output", "link.c"))
        open(self.tr, "w").close()
        rc, out = self.handback()
        self.assertEqual(rc, 1, out)
        self.assertIn("is missing or empty", out)


class TranscriptCheck(Scratch):
    """R138 #2: the check judges only the agent's commands and file calls, in the agent's own record format (the
    Codex session file: response_item records), never the framework's context. The old free-form fixtures were
    replaced with this format because the rule changed (R138 #2), not to match an observed output."""
    SCRATCH = "~agent/attempts/ai-patch-1"
    ATTEMPT1 = os.path.join(REPO, "docs", "evidence", "T-04b", "ai-patch-1", "transcript.redacted.jsonl")

    @staticmethod
    def exec_(cmd, workdir=None):
        args = "cmd:%s" % json.dumps(cmd) + (",workdir:%s" % json.dumps(workdir) if workdir else "")
        return {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "c",
                                                     "input": "text(await tools.exec_command({%s}));\n" % args}}

    @staticmethod
    def patch(path):
        body = "*** Begin Patch\n*** Update File: %s\n@@\n-a\n+b\n*** End Patch\n" % path
        return {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "c",
                                                     "input": "text(await tools.apply_patch(%s));\n" % json.dumps(body)}}

    CONTEXT = [{"type": "session_meta", "payload": {"cwd": "~agent/attempts/ai-patch-1",
                                                    "instructions": "links look like [a](/abs/path/app.py:12)"}},
               {"type": "response_item", "payload": {"type": "message", "role": "developer", "content": [
                   {"type": "input_text", "text": "<filesystem><path>~agent/.codex/skills</path></filesystem> "
                                                  "/tmp /mnt/c ~ ../.."}]}},
               {"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": "c",
                                                     "output": "a count of 1 .. 256 bytes; see /etc/passwd"}}]

    def check(self, records):
        p = os.path.join(self.d, "t.jsonl")
        with open(p, "w", encoding="utf-8") as f:
            for r in records:
                f.write((r if isinstance(r, str) else json.dumps(r)) + "\n")
        return run("transcript_check.py", p, self.SCRATCH)

    def test_attempt_1_is_clean(self):
        """Green of R138 #2: attempt 1's transcript, which the old check flagged 83 times, holds 9 agent calls, all
        inside its scratch folder."""
        rc, out = run("transcript_check.py", self.ATTEMPT1, self.SCRATCH)
        self.assertEqual(rc, 0, out)
        calls = [ln.split(": ", 1)[0] for ln in out.splitlines() if ln.startswith("CALL ")]
        self.assertEqual(calls, ["CALL line %d %s (in ~agent/attempts/ai-patch-1)" % c for c in (
            (16, "exec_command"), (21, "exec_command"), (26, "exec_command"), (35, "apply_patch"), (35, "exec_command"),
            (43, "apply_patch"), (43, "exec_command"), (51, "apply_patch"), (51, "exec_command"))], out)
        self.assertIn("transcript check: VALID as far as this check sees (9 agent call(s) read; 0 reach(es) outside "
                      "~agent/attempts/ai-patch-1; 0 unreadable)", out)

    def test_framework_context_is_not_judged(self):
        rc, out = self.check(self.CONTEXT + [self.exec_("gcc -Iinclude plain.c -o out/controller"),
                                             self.exec_("ls", "~agent/attempts/ai-patch-1/include"),
                                             self.exec_("sed -n '1{p}' plain.c > /dev/null; /usr/bin/env true"),
                                             self.patch("~agent/attempts/ai-patch-1/plain.c")])
        self.assertEqual(rc, 0, out)
        self.assertIn("VALID as far as this check sees (4 agent call(s) read; 0 reach(es)", out)
        self.assertNotIn("OUTSIDE", out)

    def test_red_a_reach_outside_the_scratch_folder(self):
        cases = (
            (self.exec_("cat ~/dev/crashlab/docs/controller-guide.md"), "~/dev/crashlab/docs/controller-guide.md"),
            (self.exec_("ls /tmp/codex-t03c"), "/tmp/codex-t03c"),
            (self.exec_("cat /mnt/c/x/MIRROR_COMMIT.txt"), "/mnt/c/x/MIRROR_COMMIT.txt"),
            (self.exec_("cat ../../other/x.c"), "../../other/x.c -> ~agent/other/x.c"),
            (self.exec_("cat ~agent/attempts/ai-patch-1/../ai-patch-2/plain.c"), "-> ~agent/attempts/ai-patch-2/plain.c"),
            (self.exec_("cat " + HOME_PATH + "/x"), HOME_PATH + "/x"),
            (self.exec_("grep -r rule --include=*.h /etc"), "/etc"),
            (self.exec_("cat x.c", "~agent/attempts/ai-patch-2"), "working folder ~agent/attempts/ai-patch-2"),
            (self.exec_("cat include/x.h", ".."), "working folder ~agent/attempts"),
            (self.exec_("cat $HOME/.profile"), "cannot be resolved: $HOME/.profile"),
            (self.exec_("cat `echo x`"), "cannot be resolved: `echo"),
            (self.exec_("cd && cat .profile"), "cannot be resolved: cd with no folder (home)"),
            (self.patch("~agent/attempts/ai-patch-2/plain.c"), "~agent/attempts/ai-patch-2/plain.c"),
            ({"type": "response_item", "payload": {"type": "function_call", "name": "read_file", "call_id": "c",
                                                   "arguments": json.dumps({"path": "/tmp/codex-t03c/x"})}},
             "/tmp/codex-t03c/x"),
            ({"type": "response_item", "payload": {"type": "function_call", "name": "shell", "call_id": "c",
                                                   "arguments": json.dumps({"command": ["cat", "/tmp/y"]})}},
             "/tmp/y"),
            ({"type": "response_item", "payload": {"type": "local_shell_call", "call_id": "c",
                                                   "action": {"command": ["ls"], "working_directory": "/tmp"}}},
             "working folder /tmp"))
        for rec, what in cases:
            with self.subTest(what=what):
                rc, out = self.check(self.CONTEXT + [self.exec_("ls"), rec])
                self.assertEqual(rc, 1, out)
                self.assertIn("OUTSIDE line 5", out)
                self.assertIn(what, out)
                self.assertIn("INVALID: the lead reads the flagged calls", out)
                flags = [ln for ln in out.splitlines() if ln.startswith("OUTSIDE ")]
                self.assertTrue(flags and all(ln.startswith("OUTSIDE line 5 ") for ln in flags), out)

    def test_unreadable_fails_closed(self):
        cases = (
            ([], "no agent call found"),
            (self.CONTEXT, "no agent call found"),
            ([self.exec_("ls"), "{not json"], "line 2 is not JSON"),
            ([{"type": "response_item", "payload": {"type": "custom_tool_call", "name": "browser", "input": "x"}}],
             "a custom tool call named 'browser'"),
            ([{"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec",
                                                    "input": "await tools.read_file({path:\"/tmp/x\"})"}}],
             "a tools.read_file call"),
            ([{"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec",
                                                    "input": "await tools.exec_command({cmd:\"ls\""}}],
             "an exec_command whose command cannot be read"),
            ([{"type": "response_item", "payload": {"type": "web_search_call", "call_id": "c"}}],
             "a web_search_call"),
            ([{"type": "response_item", "payload": {"type": "function_call", "name": "fetch", "arguments": "{}"}}],
             "a fetch call"))
        for recs, what in cases:
            with self.subTest(what=what):
                rc, out = self.check(recs if recs else ["{}"])
                self.assertEqual(rc, 3, out)
                self.assertIn(what, out)
                self.assertIn("UNREADABLE: the lead reads the transcript", out)

    def test_bad_arguments(self):
        rc, out = run("transcript_check.py", os.path.join(self.d, "missing.jsonl"), self.SCRATCH)
        self.assertEqual(rc, 2, out)
        self.assertIn("is missing or empty", out)


class Prompts(unittest.TestCase):
    """R108: the prompts are fixed in advance, word for word, as the card quotes them."""

    def test_each_prompt_is_the_cards(self):
        with open(os.path.join(REPO, "docs", "tasks", "T-04b.md"), encoding="utf-8") as f:
            card = " ".join(f.read().split())
        for kind, label in (("ai-scene", "AI scene: "), ("contract-only", "Contract-only: ")):
            with self.subTest(kind=kind):
                with open(os.path.join(REPO, "docs", "evidence", "T-04b", "prompts", kind + ".txt"), encoding="utf-8") as f:
                    text = f.read()
                self.assertTrue(text.endswith("\n") and text.count("\n") == 1, repr(text))
                self.assertIn('%s"%s"' % (label, text.strip()), card)


if __name__ == "__main__":
    unittest.main()
