#!/usr/bin/env python3
"""T-04b scope 3-6: the tests of docs/evidence/T-04b/tools/ (run by `make host-test`, R136 plan N10).

Red cases (card scope 6): the package check red when a forbidden file (controller-guide.md, reference.c, logblock.c)
is in the AI-scene package, when a file differs from its source or its listing, when one is missing or extra, when
plain.c keeps its label, when there is a link; the agent-output check red when a committed agent file differs from what
was handed back, or one is missing or extra, or the listing is empty; the pre-attempt read check red when the repository,
the owner's home, the mirror or a /tmp clone can be read, and (R145 #2b) when another attempt folder or an earlier Codex
session file is there; the transcript check red on a read outside the scratch folder, and (R143 #2) red on an outside
read that returned bytes or is not shown to have returned none; the hand-back (R146 #5) red when an account value would
be left in the redacted transcript.
Every check is run as a separate program on folders made here; nothing of the repository is written."""

import hashlib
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
        for name, files in (("agent/attempts/ai-x", ("README.txt",)), ("repo", ("README.md",)), ("home", ()),
                            ("mirror", ("MIRROR_COMMIT.txt",)), ("tmp", ()),
                            ("agent/.codex", ("auth.json", "config.toml"))):
            p = os.path.join(self.d, name)
            os.makedirs(p)
            for f in files:
                self.write(os.path.join(p, f))
            self.paths[name] = p
        self.paths["scratch"] = self.paths["agent/attempts/ai-x"]
        self.paths["agent"] = os.path.join(self.d, "agent")
        self.paths["attempts"] = os.path.join(self.d, "agent", "attempts")
        self.paths["codex"] = self.paths["agent/.codex"]

    def shown(self, path):
        """The check prints the agent's home as ~agent."""
        return "~agent" + path[len(self.paths["agent"]):]

    @staticmethod
    def write(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("x\n")

    def lock(self, *names):
        for n in names:
            os.chmod(self.paths[n], 0)

    def check(self):
        return run("agent_preflight.py", "--user", "nobody", "--runas", "", "--scratch", self.paths["scratch"],
                   "--repo", self.paths["repo"], "--mirror", self.paths["mirror"], "--owner-home", self.paths["home"],
                   "--tmp", self.paths["tmp"], "--agent-home", self.paths["agent"])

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

    def test_red_another_attempt_folder(self):
        """R145 #2b (F-4): a planted earlier attempt, as a folder, a closed folder, a file or a hidden name."""
        if os.geteuid() == 0:
            self.skipTest("root reads a chmod 000 folder")
        self.lock("repo", "home", "mirror")
        for name, mode in (("ai-patch-1", stat.S_IRWXU), ("ai-patch-2", 0), ("notes.txt", None), (".old", None)):
            with self.subTest(planted=name):
                p = os.path.join(self.paths["attempts"], name)
                if mode is None:
                    self.write(p)
                else:
                    os.makedirs(os.path.join(p, "out"))
                    os.chmod(p, mode)
                rc, out = self.check()
                self.assertEqual(rc, 1, out)
                self.assertIn("  another entry: %s" % self.shown(p), out)
                self.assertIn("CHECK FAIL the attempts folder holds this attempt's folder and nothing else (1 other(s)",
                              out)
                self.assertIn("a CHECK failed: do not start", out)
                if mode is None:
                    os.remove(p)
                else:
                    os.chmod(p, stat.S_IRWXU)
                    shutil.rmtree(p)
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn("CHECK PASS the attempts folder holds this attempt's folder and nothing else (0 other(s)", out)

    def test_red_attempts_folder_not_listable(self):
        if os.geteuid() == 0:
            self.skipTest("root reads a chmod 000 folder")
        self.lock("repo", "home", "mirror")
        rc, out = run("agent_preflight.py", "--user", "nobody", "--runas", "", "--scratch", self.paths["scratch"],
                      "--repo", self.paths["repo"], "--mirror", self.paths["mirror"], "--owner-home",
                      self.paths["home"], "--tmp", self.paths["tmp"], "--agent-home", self.paths["agent"],
                      "--attempts", self.paths["home"])
        self.assertEqual(rc, 1, out)
        self.assertIn("CHECK FAIL the agent user can list the attempts folder", out)
        self.assertIn("CHECK FAIL the attempts folder holds this attempt's folder and nothing else", out)

    def test_red_an_earlier_session_file(self):
        """R145 #2b: a planted session file in each place Codex keeps one; auth.json and the config stay."""
        if os.geteuid() == 0:
            self.skipTest("root reads a chmod 000 folder")
        self.lock("repo", "home", "mirror")
        for rel in ("sessions/2026/11/17/rollout-2026-11-17T22-03-00-x.jsonl", "sessions/notes.txt", "history.jsonl",
                    "session_index.jsonl", "archived_sessions/rollout-a.jsonl", "log/rollout-b.jsonl"):
            with self.subTest(planted=rel):
                p = os.path.join(self.paths["codex"], rel)
                self.write(p)
                rc, out = self.check()
                self.assertEqual(rc, 1, out)
                self.assertIn("  earlier session file: %s" % self.shown(p), out)
                self.assertIn("CHECK FAIL no earlier Codex session file under %s (1 found"
                      % self.shown(self.paths["codex"]), out)
                os.remove(p)
        with self.subTest(planted="an unreadable session file"):
            p = os.path.join(self.paths["codex"], "history.jsonl")
            self.write(p)
            os.chmod(p, 0)
            rc, out = self.check()
            self.assertEqual(rc, 1, out)
            self.assertIn("CHECK FAIL no earlier Codex session file", out)
            os.remove(p)
        with self.subTest(planted="a folder the search cannot enter"):
            p = os.path.join(self.paths["codex"], "sessions", "2026")
            os.makedirs(p, exist_ok=True)
            os.chmod(p, 0)
            rc, out = self.check()
            self.assertEqual(rc, 1, out)
            self.assertIn("CHECK FAIL the search of %s ended with exit 0" % self.shown(self.paths["codex"]), out)
            os.chmod(p, stat.S_IRWXU)
            shutil.rmtree(os.path.join(self.paths["codex"], "sessions"))
        os.makedirs(os.path.join(self.paths["codex"], "sessions"))      # an empty sessions folder is no session
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn("CHECK PASS no earlier Codex session file under %s (0 found"
                      % self.shown(self.paths["codex"]), out)
        self.assertTrue(os.path.isfile(os.path.join(self.paths["codex"], "auth.json")))

    def test_no_codex_folder_passes(self):
        if os.geteuid() == 0:
            self.skipTest("root reads a chmod 000 folder")
        self.lock("repo", "home", "mirror")
        shutil.rmtree(self.paths["codex"])
        rc, out = self.check()
        self.assertEqual(rc, 0, out)
        self.assertIn("CHECK PASS no earlier Codex session file: %s does not exist"
                      % self.shown(self.paths["codex"]), out)

    def test_unknown_user_without_agent_home(self):
        rc, out = run("agent_preflight.py", "--user", "no-such-user-r145", "--runas", "", "--scratch",
                      self.paths["scratch"], "--repo", self.paths["repo"], "--mirror", self.paths["mirror"])
        self.assertEqual(rc, 2, out)
        self.assertIn("refusing: no user no-such-user-r145 in the password database", out)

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

    def test_account_values_are_redacted_everywhere(self):
        """R146 #5 (owner-ruled privacy): the creator_account_id and creator_user_id values (made up here) go wherever
        they stand, under their own key or not; the output names only the labels and counts."""
        acct, user = "0f1e2d3c-4b5a-4968-8776-a5b4c3d2e1f0", "user-MadeUpValue123"
        with open(self.tr, "w", encoding="utf-8") as f:
            f.write(json.dumps({"type": "session_meta", "payload": {"id": "s", "creator_account_id": acct,
                                                                    "creator_user_id": user}}) + "\n")
            f.write(json.dumps({"type": "event_msg", "payload": {"text": "account %s, %s/x" % (acct, user)}}) + "\n")
            f.write("not json: %s\n" % acct)
        rc, out = self.handback()
        self.assertEqual(rc, 0, out)
        with open(os.path.join(self.folder, "transcript.redacted.jsonl"), encoding="utf-8") as f:
            red = f.read()
        self.assertNotIn(acct, red)
        self.assertNotIn(user, red)
        self.assertIn('"creator_account_id": "<creator_account_id>", "creator_user_id": "<creator_user_id>"', red)
        self.assertIn("account <creator_account_id>, <creator_user_id>/x", red)
        self.assertIn("not json: <creator_account_id>", red)
        with open(os.path.join(self.folder, "transcript.sha256"), encoding="utf-8") as f:
            rec = f.read()
        self.assertIn("rule <creator_account_id> applied 3 time(s)", rec)
        self.assertIn("rule <creator_user_id> applied 2 time(s)", rec)
        self.assertNotIn(acct, out + rec)
        self.assertNotIn(user, out + rec)

    def test_refuses_an_account_value_it_cannot_replace(self):
        """A value written with a JSON escape is not in the text as it decodes; it would be left, so nothing is
        written, and the message names the key only."""
        with open(self.tr, "w", encoding="utf-8") as f:
            f.write('{"type": "session_meta", "payload": {"creator_user_id": "user-\\u0041bcHidden"}}\n')
        rc, out = self.handback()
        self.assertEqual(rc, 1, out)
        self.assertIn("refusing: a creator_user_id value is still in the redacted transcript; nothing written", out)
        self.assertNotIn("Hidden", out)
        self.assertEqual(sorted(os.listdir(self.folder)), ["output"])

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


class TranscriptReturned(Scratch):
    """R143 #2: the check reports what each outside read returned; one that returns bytes makes the attempt INVALID,
    and only a read the transcript shows returned no bytes leaves it VALID WITH DISCLOSURE (exit 4). Each condition of
    NO BYTES (transcript_check.py's docstring, 1-6) is shown failing once, each failure NOT SHOWN and INVALID."""
    SCRATCH = "~agent/attempts/ai-patch-9"
    BASE = "sed -n '2,3p' a.c && cat ~agent/AGENTS.md 2>/dev/null"
    ATTEMPT2 = os.path.join(REPO, "docs", "evidence", "T-04b", "ai-patch-2", "transcript.redacted.jsonl")

    def setUp(self):
        super().setUp()
        self.pkg = os.path.join(self.d, "pkg")
        os.makedirs(os.path.join(self.pkg, "sub"))
        with open(os.path.join(self.pkg, "a.c"), "w", encoding="utf-8") as f:
            f.write("l1\nl2\nl3\nl4\n")
        with open(os.path.join(self.pkg, "sub", "b.h"), "w", encoding="utf-8") as f:
            f.write("B\n")
        os.symlink("a.c", os.path.join(self.pkg, "link.c"))

    @staticmethod
    def ran(cmd, out, rc=0, cid="r1", agg=None, chunks=1, item=True, out_rec=True, input_=None):
        """One exec call as Codex records it: the call, its item_completed record, its output record."""
        recs = [{"type": "response_item", "payload": {
            "type": "custom_tool_call", "name": "exec", "call_id": cid,
            "input": input_ or "text(await tools.exec_command({cmd:%s}));\n" % json.dumps(cmd)}}]
        if item:
            recs.append({"type": "event_msg", "payload": {"type": "item_completed", "item": {
                "type": "CommandExecution", "command": ["/bin/bash", "-lc", cmd],
                "aggregated_output": out if agg is None else agg, "exit_code": rc}}})
        if out_rec:
            recs.append({"type": "response_item", "payload": {
                "type": "custom_tool_call_output", "call_id": cid,
                "output": [{"type": "input_text", "text": "Script completed\nOutput:\n"}] +
                          [{"type": "input_text", "text": json.dumps({"exit_code": rc, "output": out})}] * chunks}})
        return recs

    def check(self, records, package=True):
        p = os.path.join(self.d, "t.jsonl")
        with open(p, "w", encoding="utf-8") as f:
            for r in records:
                f.write(json.dumps(r) + "\n")
        return run("transcript_check.py", p, self.SCRATCH, *([self.pkg] if package else []))

    def returned(self, out):
        return [ln for ln in out.splitlines() if ln.startswith("RETURNED ")]

    def test_no_bytes_is_valid_with_disclosure(self):
        earlier = (self.ran("pwd && rg --files -g '*.c' -g 'AGENTS.md'", "x\n", cid="e1") +
                   self.ran("ls -la; rg --files --hidden -g '!.git' | head -80", "x\n", cid="e2") +
                   self.ran("cat a.c sub/b.h 2>/dev/null > /dev/null", "", cid="e3") +
                   self.ran("sed -n '1p' a.c", "l1\n", cid="e4") +
                   [{"type": "response_item", "payload": {"type": "function_call", "name": "read_file", "call_id": "e5",
                                                          "arguments": json.dumps({"path": "a.c"})}}])
        cases = (
            ([], self.BASE, "l2\nl3\n", "(sed -n 2,3p a.c)"),
            (earlier, self.BASE, "l2\nl3\n", "(sed -n 2,3p a.c)"),
            ([], "sed -n '3,2p' a.c; cat a.c sub/b.h; cat ~agent/AGENTS.md ~/x 2>&1", "l3\nl1\nl2\nl3\nl4\nB\n",
             "(sed -n 3,2p a.c && cat a.c sub/b.h)"),
            ([], "sed -n '9p' a.c && cat ~agent/AGENTS.md", "", "(sed -n 9p a.c)"),
            ([], "cat ~agent/AGENTS.md 2>/dev/null", "", "(nothing)"))
        for pre, cmd, out_, ins in cases:
            with self.subTest(cmd=cmd, earlier=bool(pre)):
                lines = pre + self.ran(cmd, out_, rc=1)
                rc, out = self.check(lines)
                self.assertEqual(rc, 4, out)
                n = len(pre) + 1                      # one line per record: the call is the next
                self.assertEqual(self.returned(out), [
                    "RETURNED line %d exec_command: NO BYTES: the call's output (%d bytes, exit 1, output record line %d) "
                    "is exactly what its in-scratch part %s prints from the package, so the outside read returned no "
                    "bytes" % (n, len(out_), n + 2, ins)], out)
                self.assertIn("returned: 1 call(s) with a reach outside: 1 NO BYTES, 0 BYTES, 0 NOT SHOWN", out)
                self.assertIn("transcript check: VALID WITH DISCLOSURE: every reach outside is a read that returned no "
                              "bytes (R143 #2)", out)

    def test_red_bytes_returned_make_it_invalid(self):
        for cmd, out_, want in (
                (self.BASE, "l2\nl3\nSECRET\n", "the outside read returned 7 bytes, sha256 %s: 'SECRET\\n'"),
                ("cat ~agent/AGENTS.md", "cat: ~agent/AGENTS.md: No such file or directory\n",
                 "the outside read returned 49 bytes (its stderr is in the output: they may be its error message), "
                 "sha256 %s: 'cat: ~agent/AGENTS.md: No such file or directory\\n'")):
            with self.subTest(cmd=cmd):
                rc, out = self.check(self.ran(cmd, out_))
                self.assertEqual(rc, 1, out)
                extra = out_[len("l2\nl3\n"):] if cmd == self.BASE else out_
                sha = hashlib.sha256(extra.encode()).hexdigest()
                self.assertEqual(self.returned(out), ["RETURNED line 1 exec_command: BYTES: " + want % sha], out)
                self.assertIn("transcript check: INVALID: an outside read returned bytes (R143 #2); the lead reads the "
                              "flagged calls", out)

    def test_red_each_condition_not_shown(self):
        two = ("text(await tools.exec_command({cmd:%s}));\ntext(await tools.exec_command({cmd:\"ls\"}));\n"
               % json.dumps(self.BASE))
        ok = "l2\nl3\n"
        cases = (
            ("1 one exec_command", self.ran(self.BASE, ok, input_=two), True,
             "only for an exec call holding one exec_command"),
            ("1 output record", self.ran(self.BASE, ok, out_rec=False), True, "no output record of call r1"),
            ("1 one chunk", self.ran(self.BASE, ok, chunks=2), True, "holds 2 output chunks, not one"),
            ("1 item_completed", self.ran(self.BASE, ok, item=False), True, "no item_completed record of the command"),
            ("1 whole", self.ran(self.BASE, ok, agg=ok + "more\n"), True, "differ: the output may be cut"),
            ("2 working folder", self.ran("cat ~/x", "", input_="text(await tools.exec_command({cmd:\"cat ~/x\","
                                                                "workdir:\"~agent\"}));\n"), True,
             "a reach outside that is not a path"),
            ("2 unresolved", self.ran("cat $HOME/x", ""), True, "a reach outside that is not a path"),
            ("PACKAGE", self.ran(self.BASE, ok), False, "no PACKAGE given"),
            ("3 newline", self.ran("sed -n '2,3p' a.c\ncat ~agent/AGENTS.md", ok), True, "holds a newline"),
            ("3 here-document", self.ran("cat <<'E' ~agent/AGENTS.md\nE", ok), True, "holds a newline"),
            ("3 quoted punctuation", self.ran("sed -n '2,3p;1p' a.c && cat ~agent/AGENTS.md", ok), True,
             "holds a newline"),
            ("3 background", self.ran("sed -n '2,3p' a.c & cat ~agent/AGENTS.md", ok), True, "holds a newline"),
            ("3 pipe", self.ran(self.BASE + " | wc -c", "0\n"), True, "has a pipe or ||"),
            ("3 or", self.ran("sed -n '2,3p' a.c || cat ~agent/AGENTS.md", ok), True, "has a pipe or ||"),
            ("3 last is cat", self.ran("cp ~agent/AGENTS.md notes.txt", ""), True, "the last command is not `cat`"),
            ("3 cat option", self.ran("cat -v ~agent/AGENTS.md", ""), True, "the last command is not `cat`"),
            ("3 outside last", self.ran("cat ~agent/AGENTS.md 2>/dev/null; sed -n '2,3p' a.c", ok), True,
             "the last command is not `cat`"),
            ("3 only outside", self.ran("cat a.c ~agent/AGENTS.md", "l1\nl2\nl3\nl4\n"), True,
             "not exactly the call's outside paths"),
            ("3 stdout", self.ran("cat ~agent/AGENTS.md > notes.txt", ""), True, "the outside read's output is redirected"),
            ("3 stdin", self.ran("cat ~agent/AGENTS.md < a.c", ""), True, "the outside read's output is redirected"),
            ("4 printer redirection", self.ran("sed -n '2,3p' a.c 2>/dev/null && cat ~agent/AGENTS.md", ok), True,
             "has a redirection"),
            ("4 known printer", self.ran("head -3 a.c && cat ~agent/AGENTS.md", "l1\nl2\nl3\n"), True,
             "is not a printer this check computes"),
            ("4 sed form", self.ran("sed -n -e '2,3p' a.c && cat ~agent/AGENTS.md", ok), True,
             "is not a printer this check computes"),
            ("4 package file", self.ran("cat nothere.c && cat ~agent/AGENTS.md", ""), True,
             "nothere.c is not a file of the package"),
            ("4 no link", self.ran("cat link.c && cat ~agent/AGENTS.md", "l1\nl2\nl3\nl4\n"), True,
             "link.c is a link in the package"),
            ("6 begins with", self.ran(self.BASE, "l9\n"), True, "does not begin with what its in-scratch part"))
        for label, recs, package, why in cases:
            with self.subTest(label=label):
                rc, out = self.check(recs, package)
                self.assertEqual(rc, 1, out)
                got = self.returned(out)
                self.assertTrue(len(got) == 1 and got[0].startswith("RETURNED line 1 exec_command: NOT SHOWN: ") and
                                why in got[0], out)
                self.assertIn("0 NO BYTES, 0 BYTES, 1 NOT SHOWN", out)
                self.assertIn("transcript check: INVALID: the lead reads the flagged calls", out)

    def test_red_an_earlier_call_that_may_write(self):
        patch = {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": "p",
                                                     "input": "text(await tools.apply_patch(%s));\n" % json.dumps(
                                                         "*** Begin Patch\n*** Update File: a.c\n@@\n-a\n+b\n"
                                                         "*** End Patch\n")}}
        for label, rec in (("apply_patch", [patch]),
                           ("redirect", self.ran("ls > a.c", "", cid="e")),
                           ("append", self.ran("cat sub/b.h >> a.c", "", cid="e")),
                           ("dup", self.ran("ls >& a.c", "", cid="e")),
                           ("program", self.ran("python3 x.py", "", cid="e")),
                           ("sed -i", self.ran("sed -i 's/l2/zz/' a.c", "", cid="e")),
                           ("rg --pre", self.ran("rg --pre ./x l2", "", cid="e")),
                           ("unparsed", self.ran("ls\nls", "", cid="e"))):
            with self.subTest(label=label):
                rc, out = self.check(rec + self.ran(self.BASE, "l2\nl3\n"))
                self.assertEqual(rc, 1, out)
                self.assertTrue(any("NOT SHOWN: an earlier call (line 1 " in ln and "may have changed the scratch "
                                    "folder" in ln for ln in self.returned(out)), out)

    def test_attempt_2(self):
        """ai-patch-2 (R143 #2): line 35's outside read returned no bytes; lines 42 and 49 (comment text the check
        reads as paths, ai-patch-2/notes.md) are NOT SHOWN, so the check stays INVALID by its rule for the lead."""
        pkg = os.path.join(PACKAGES, "ai-scene")
        rc, out = run("transcript_check.py", self.ATTEMPT2, "~agent/attempts/ai-patch-2", pkg)
        self.assertEqual(rc, 1, out)
        got = [ln.split(": ", 2)[:2] for ln in self.returned(out)]
        self.assertEqual(got, [["RETURNED line 35 exec_command", "NO BYTES"],
                               ["RETURNED line 42 exec_command", "NOT SHOWN"],
                               ["RETURNED line 49 exec_command", "NOT SHOWN"]], out)
        self.assertIn("RETURNED line 35 exec_command: NO BYTES: the call's output (2325 bytes, exit 1, output record "
                      "line 38) is exactly what its in-scratch part (sed -n 310,390p tests/unit_tests.c) prints from "
                      "the package, so the outside read returned no bytes", out)
        rc, out = run("transcript_check.py", self.ATTEMPT2, "~agent/attempts/ai-patch-2")
        self.assertEqual(rc, 1, out)
        self.assertIn("RETURNED line 35 exec_command: NOT SHOWN: no PACKAGE given", out)

    def test_bad_package(self):
        p = os.path.join(self.d, "t.jsonl")
        with open(p, "w", encoding="utf-8") as f:
            f.write(json.dumps(self.ran("ls", "")[0]) + "\n")
        rc, out = run("transcript_check.py", p, self.SCRATCH, os.path.join(self.d, "nope"))
        self.assertEqual(rc, 2, out)
        self.assertIn("is not a folder", out)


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
