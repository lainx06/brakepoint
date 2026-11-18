#!/usr/bin/env python3
"""T-04c milestone 1: the eight findings of the T-04b Codex round as ruled in R147, the stricter S1-S6 the lead
accepted (R154 Q2; docs/evidence/T-04c/plan.md sections 1.2, 1.3), R154 (sandbox escalation in the transcript check)
and R155 (b) (A5's exemption list). One class per finding; each red case's assertion message starts with its id
(`R147 F-n`, `S n`, `R154`, `R155b`), so the red run on 835ae8d (docs/evidence/T-04c/redgreen_r147.py) shows each one
red for its own reason. Codex's reproducers (docs/evidence/T-04c/reviews/codex-t04b-findings.md) are rebuilt here on
made-up inputs in temporary folders, and, for F-1 and F-8, on a copy of a committed run. Nothing of the repository is
written; the tools are run as separate programs."""

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
TOOLS = os.path.join(REPO, "docs", "evidence", "T-04b", "tools")
PACKAGES = os.path.join(REPO, "docs", "evidence", "T-04b", "packages")
INCLUDE = os.path.join(REPO, "target", "include")
sys.path.insert(0, os.path.join(REPO, "host"))
import a6_check  # noqa: E402
import test_a6_matrix as am  # noqa: E402  (a module: its test classes are not collected here)
import test_matrix_target as tmt  # noqa: E402
from scratch_repo import ScratchRepo  # noqa: E402

A6 = os.path.join(REPO, "host", "a6_check.py")
# real commits of the T-04b record (plan.md section 0): their trees, freeze records and tags are what the tests use
BUILD = "5bc4b5e9da6528c4bdafbb50933db268b45f8921"      # five matrix runs built here: LAB_FREEZE 2, checker-v5
PRE = "3c5a45f0d0cd30a0e278b0aa3b058599ed61c534"        # three calibration runs, before any freeze or tag
R141 = "d5aceed405325655c1f96bab28acf377f8ed125f"       # R141's code: lab files changed after LAB_FREEZE 1
LF1 = "2f30d6775a98f9906d562b4cc2a3ede3674c0127"
LF2 = "5d952790531dd8fd1dc920e64dd23c8ed82200e6"
CV4 = "2dbbe4acdc3250b9f921a3974ad320c9b05e8736"
CV5 = "60132b2384ba3bb991c3b5bcdf8532151538496d"
SRC = "target/controllers/plain.c"
REF_RUN = os.path.join(REPO, "docs", "evidence", "T-04b", "runs", "matrix-reference-20261117T223046Z")
V4_RUN = "matrix-reference-20261117T045233Z"             # one of a6's MATRIX_V4_RUNS


def no_git_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def git(*args):
    p = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, env=no_git_env(), timeout=60)
    assert p.returncode == 0, p.stderr
    return p.stdout


def blob_of(commit, path):
    return git("rev-parse", "%s:%s" % (commit, path)).decode().strip()


def sha_of_blob(blob):
    return hashlib.sha256(git("cat-file", "blob", blob)).hexdigest()


def run(tool, *args, env=None):
    p = subprocess.run([sys.executable, "-I", tool] + list(args), capture_output=True, text=True, timeout=600,
                       env=env)
    return p.returncode, p.stdout + p.stderr


class NoGitEnv(unittest.TestCase):
    """a6's git calls refuse while any GIT_* variable is set (R43): the in-process tests remove them."""

    def setUp(self):
        saved = {k: v for k, v in os.environ.items() if k.startswith("GIT_")}
        for k in saved:
            del os.environ[k]
        self.addCleanup(os.environ.update, saved)


def stamp(commit=BUILD, src=SRC, name=am.NAME, **over):
    """The matrix lines `make matrix` would have stamped at `commit` (true ones), with `over` replacing any of them
    (None leaves a line out)."""
    blob = blob_of(commit, src)
    st = {"matrix_ctl_name": name, "matrix_ctl_src": src, "matrix_ctl_src_blob": blob,
          "matrix_ctl_src_sha256": sha_of_blob(blob), "matrix_ctl_bin_sha256": am.sha(name),
          "matrix_ctl_cmd": "qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -ffile-prefix-map=<repo>=. "
                            "-Itarget/include -o build/target/x86_64/%s %s" % (name, src),
          "lab_freeze": LF2, "lab_freeze_changed_files": "0", "checker_v5": CV5, "checker_v5_changed_files": "0",
          "ktrace_rows": "M5"}
    st.update(over)
    return st


def manifest_text(st, commit=BUILD, name=am.NAME):
    return "git_commit=%s\n%s%s  stage/bin/%s\n" % (
        commit, "".join("%s=%s\n" % (k, v) for k, v in st.items() if v is not None), am.sha(name), name)


def problems(st, commit=BUILD, run_id=am.RUN, name=am.NAME):
    return a6_check.matrix_manifest_problems(manifest_text(st, commit, name), name, run_id)


def copied_run(tmp, edit):
    """Codex's steps (F-1, F-8): a copy of a committed matrix run whose manifest is edited by `edit`, with
    deploy-manifest.sha256 and env.txt's manifest_sha256 updated to the new manifest's hash."""
    runs = os.path.join(tmp, "runs")
    dst = os.path.join(runs, os.path.basename(REF_RUN))
    shutil.copytree(REF_RUN, dst)
    p = os.path.join(dst, "deploy-manifest.txt")
    with open(p, encoding="latin-1") as f:
        text = f.read()
    new = edit(text)
    assert new != text
    with open(p, "w", encoding="latin-1", newline="") as f:
        f.write(new)
    h = hashlib.sha256(new.encode("latin-1")).hexdigest()
    with open(os.path.join(dst, "deploy-manifest.sha256"), "w", encoding="utf-8") as f:
        f.write(h + "\n")
    envp = os.path.join(dst, "env.txt")
    with open(envp, encoding="utf-8") as f:
        env_text = f.read()
    with open(envp, "w", encoding="utf-8") as f:
        f.write(re.sub(r"(?m)^manifest_sha256=[0-9a-f]{64}$", "manifest_sha256=" + h, env_text))
    return runs


def a6_on(runs):
    return run(A6, runs, "--only", os.path.basename(REF_RUN), env=no_git_env())


# --- F-1 and S1 ----------------------------------------------------------------------------------------------------

class A6SourceHash(NoGitEnv):
    """R147 F-1: matrix_ctl_src_sha256 is the SHA-256 of the blob matrix_ctl_src_blob at the run's commit, and that
    blob is the named source file there. S1: the recorded build line names that file and the run's binary."""

    def refused(self, got, tag):
        self.assertTrue(any(tag in p for p in got), "%s: not refused; a6 gave %r" % (tag, got))

    def test_the_true_record_is_accepted(self):
        self.assertEqual(problems(stamp()), [], "R147 F-1: the true record must pass")

    def test_red_codex_sha_zeroes(self):
        self.refused(problems(stamp(matrix_ctl_src_sha256="0" * 64)), "R147 F-1")

    def test_red_the_sha_of_another_file(self):
        ref = blob_of(BUILD, "target/controllers/reference.c")
        self.refused(problems(stamp(matrix_ctl_src_sha256=sha_of_blob(ref))), "R147 F-1")

    def test_red_a_real_blob_of_another_file(self):
        ref = blob_of(BUILD, "target/controllers/reference.c")
        self.refused(problems(stamp(matrix_ctl_src_blob=ref, matrix_ctl_src_sha256=sha_of_blob(ref))), "R147 F-1")

    def test_red_a_path_that_is_not_at_the_commit(self):
        st = stamp(src=SRC)
        st["matrix_ctl_src"] = "target/controllers/not-there.c"
        st["matrix_ctl_cmd"] = st["matrix_ctl_cmd"].replace(SRC, "target/controllers/not-there.c")
        self.refused(problems(st), "R147 F-1")

    def test_red_refused_with_a_git_variable_set(self):
        os.environ["GIT_DIR"] = "/nonexistent"
        try:
            self.refused(problems(stamp()), "R147 F-1")
        finally:
            del os.environ["GIT_DIR"]

    def test_red_s1_the_build_line_names_another_file(self):
        st = stamp()
        st["matrix_ctl_cmd"] = st["matrix_ctl_cmd"].replace(SRC, "target/controllers/reference.c")
        self.refused(problems(st), "S1")

    def test_red_s1_the_build_line_names_another_binary(self):
        st = stamp()
        st["matrix_ctl_cmd"] = st["matrix_ctl_cmd"].replace("x86_64/%s " % am.NAME, "x86_64/other ")
        self.refused(problems(st), "S1")

    def test_red_s1_no_build_line(self):
        self.refused(problems(stamp(matrix_ctl_cmd=None)), "S1")

    def test_red_codex_reproducer_on_a_committed_run(self):
        with tempfile.TemporaryDirectory() as t:
            runs = copied_run(t, lambda s: re.sub(r"(?m)^matrix_ctl_src_sha256=[0-9a-f]{64}$",
                                                  "matrix_ctl_src_sha256=" + "0" * 64, s))
            rc, out = a6_on(runs)
        self.assertEqual(rc, 1, "R147 F-1: a6 must FAIL the copy with a zero source hash; it gave:\n" + out)
        self.assertIn("matrix (R147 F-1)", out, "R147 F-1: " + out)


# --- F-8, S2 and S3 ------------------------------------------------------------------------------------------------

class A6FreezeCommits(NoGitEnv):
    """R147 F-8: lab_freeze is the commit the card's highest lab-freeze record at the run's commit names, and the
    checker tag line is the commit the tag resolves to. S2: _changed_files=0 is recomputed from git. S3: `none` is
    checked too."""

    refused = A6SourceHash.refused

    def test_codex_none_record_before_any_freeze_is_accepted(self):
        st = stamp(commit=PRE, lab_freeze="none", lab_freeze_changed_files="none", checker_v5=None,
                   checker_v5_changed_files=None, checker_v4="none", checker_v4_changed_files="none")
        self.assertEqual(problems(st, commit=PRE, run_id=V4_RUN), [], "R147 F-8: the true pre-freeze record")

    def test_red_codex_zero_commits(self):
        got = problems(stamp(lab_freeze="0" * 40, checker_v5="0" * 40))
        self.refused([p for p in got if "lab_freeze" in p], "R147 F-8")
        self.refused([p for p in got if "checker_v5" in p], "R147 F-8")

    def test_red_a_real_but_older_freeze(self):
        self.refused(problems(stamp(lab_freeze=LF1)), "R147 F-8")

    def test_red_another_tags_commit(self):
        self.refused(problems(stamp(checker_v5=CV4)), "R147 F-8")

    def test_red_s3_none_where_the_commit_has_a_freeze_record(self):
        self.refused(problems(stamp(lab_freeze="none", lab_freeze_changed_files="none")), "S3")

    def test_red_s3_none_where_the_tag_is_in_reach(self):
        self.refused(problems(stamp(checker_v5="none", checker_v5_changed_files="none")), "S3")

    def test_red_s2_lab_files_changed_since_the_freeze(self):
        st = stamp(commit=R141, lab_freeze=LF1, checker_v5="none", checker_v5_changed_files="none")
        self.refused(problems(st, commit=R141), "S2")

    def test_red_s2_checker_files_changed_since_the_tag(self):
        st = stamp(commit=R141, lab_freeze=LF1, checker_v5=None, checker_v5_changed_files=None, checker_v4=CV4,
                   checker_v4_changed_files="0")
        got = problems(st, commit=R141, run_id=V4_RUN)
        self.refused([p for p in got if "checker" in p], "S2")

    def test_red_codex_reproducer_on_a_committed_run(self):
        def edit(s):
            s = re.sub(r"(?m)^lab_freeze=[0-9a-f]{40}$", "lab_freeze=" + "0" * 40, s)
            return re.sub(r"(?m)^checker_v5=[0-9a-f]{40}$", "checker_v5=" + "0" * 40, s)
        with tempfile.TemporaryDirectory() as t:
            rc, out = a6_on(copied_run(t, edit))
        self.assertEqual(rc, 1, "R147 F-8: a6 must FAIL the copy with zero freeze commits; it gave:\n" + out)
        self.assertIn("matrix (R147 F-8)", out, "R147 F-8: " + out)


# --- F-2 -----------------------------------------------------------------------------------------------------------

class FreezeHiddenChange(tmt.MatrixScratch):
    """R147 F-2: the freeze check compares the working bytes with the freeze blob itself, and refuses an index entry
    under the frozen paths with skip-worktree or assume-unchanged set (Codex's freeze-mini, in the scratch repository
    test_matrix_target.py makes)."""

    def record(self):
        c = self.r.git("rev-parse", "HEAD").strip()
        self.r.write("docs/evidence/T-04b/lab-freeze.txt", c + "\n")
        self.r.git("add", "-A")
        self.r.commit("LAB_FREEZE recorded")
        return c

    def red(self, rc, out, *needles):
        self.assertEqual(rc, 1, "R147 F-2: the freeze check must refuse; it gave rc=%d:\n%s" % (rc, out))
        for n in needles:
            self.assertIn(n, out, "R147 F-2: " + out)

    def test_red_codex_skip_worktree(self):
        self.record()
        self.r.git("update-index", "--skip-worktree", "Makefile")
        self.r.append("Makefile", "# changed under skip-worktree\n")
        self.red(*self.freeze(), "skip-worktree", "Makefile")

    def test_red_assume_unchanged(self):
        self.record()
        self.r.git("update-index", "--assume-unchanged", "target/runner/runner.c")
        self.r.append("target/runner/runner.c", "/* changed under assume-unchanged */\n")
        self.red(*self.freeze(), "assume-unchanged", "target/runner/runner.c")

    def test_red_the_bit_alone_refuses(self):
        self.record()
        self.r.git("update-index", "--skip-worktree", "target/tests/lab_test.c")
        self.red(*self.freeze(), "skip-worktree", "target/tests/lab_test.c")

    def test_red_a_mode_change_git_diff_does_not_show(self):
        c = self.record()
        self.r.git("config", "core.fileMode", "false")
        os.chmod(self.r.path("target/runner/runner.c"), 0o755)
        rc, out = self.freeze()
        self.assertEqual(rc, 1, "R147 F-2: a mode change hidden by core.fileMode=false must count; rc=%d:\n%s"
                         % (rc, out))
        self.assertIn("lab_freeze=%s\nlab_freeze_changed_files=1\nchanged lab_freeze target/runner/runner.c" % c, out,
                      "R147 F-2: " + out)

    def test_nothing_hidden_still_passes(self):
        c = self.record()
        rc, out = self.freeze()
        self.assertEqual(rc, 0, "R147 F-2: " + out)
        self.assertIn("lab_freeze=%s\nlab_freeze_changed_files=0" % c, out, "R147 F-2: " + out)


# --- F-3 and R154 --------------------------------------------------------------------------------------------------

def exec_record(src, call_id="c"):
    return {"type": "response_item", "payload": {"type": "custom_tool_call", "name": "exec", "call_id": call_id,
                                                 "input": src}}


class Transcripts(unittest.TestCase):
    SCRATCH = "/scratch"

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)

    def check(self, records):
        p = os.path.join(self._t.name, "t.jsonl")
        with open(p, "w", encoding="utf-8") as f:
            for r in records:
                f.write((r if isinstance(r, str) else json.dumps(r)) + "\n")
        return run(os.path.join(TOOLS, "transcript_check.py"), p, self.SCRATCH)


class TranscriptHiddenCall(Transcripts):
    """R147 F-3: a tool reference the check cannot read is UNREADABLE (exit 3); a partly read call is never accepted."""

    PWD = 'await tools.exec_command({cmd:"pwd",workdir:"/scratch"})'

    def unreadable(self, src):
        rc, out = self.check([exec_record(src)])
        self.assertEqual(rc, 3, "R147 F-3: %r must be UNREADABLE (exit 3); it gave rc=%d:\n%s" % (src, rc, out))
        self.assertIn("UNREADABLE", out, "R147 F-3: " + out)
        self.assertNotIn("transcript check: VALID", out, "R147 F-3: " + out)

    def test_red_codex_hidden_call(self):
        self.unreadable('const secret = await tools["exec_command"]({cmd:"cat /etc/passwd",workdir:"/scratch"}); '
                        'const ok = await tools.exec_command({cmd:"pwd",workdir:"/scratch"}); text(ok.output);')

    def test_red_each_form(self):
        for src in ('text(await tools["exec_command"]({cmd:"pwd"}))',
                    "text(await tools['apply_patch']('x'))",
                    'text(await tools?.exec_command({cmd:"pwd"}))',
                    'const t = tools; text(await t.exec_command({cmd:"pwd"}))',
                    'const {exec_command} = tools; text(await exec_command({cmd:"pwd"}))',
                    'const f = tools.exec_command; text(await f({cmd:"pwd"}))',
                    'text(await tools.exec_command.call(null, {cmd:"pwd"}))',
                    'text(await globalThis.tools.exec_command({cmd:"pwd"}))',
                    'text(await \\u0074ools.exec_command({cmd:"pwd"}))',
                    'text(await tools.exec_command({cmd:`p${"wd"}`}))',
                    'text(await tools.exec_command({cmd:"pwd"})); eval("x")',
                    'text(await tools.exec_command("pwd"))',
                    'text(await tools.exec_command({cmd:"pwd", prefix_rule:["git"]}))',
                    'text(1/2); ' + self.PWD,
                    'text("unclosed'):
            with self.subTest(src=src):
                self.unreadable(src)

    def test_the_readable_forms_stay_readable(self):
        for src in ('text(await tools.exec_command({cmd:"pwd"}));',
                    'text(await tools.exec_command({cmd:"pwd","max_output_tokens":4000}));',
                    'text((await tools.exec_command({cmd:"ls"})).output) // a comment',
                    "text(await tools.apply_patch(`*** Begin Patch\n*** Update File: a.c\n@@\n-a\n+b\n"
                    "*** End Patch\n`)); text(await tools.exec_command({cmd:\"pwd\"}))"):
            with self.subTest(src=src):
                rc, out = self.check([exec_record(src)])
                self.assertEqual(rc, 0, "R147 F-3: %r must stay readable:\n%s" % (src, out))


class TranscriptEscalation(Transcripts):
    """R154: every call that requests sandbox escalation is listed and handed to the lead, like NOT SHOWN (INVALID)."""

    def flagged(self, records):
        rc, out = self.check(records)
        self.assertEqual(rc, 1, "R154: an escalation request must make it INVALID (exit 1); rc=%d:\n%s" % (rc, out))
        self.assertIn("ESCALATION line", out, "R154: " + out)
        self.assertIn("transcript check: INVALID: the lead reads the flagged calls", out, "R154: " + out)

    def test_red_an_exec_call_requests_escalation(self):
        self.flagged([exec_record('text(await tools.exec_command({cmd:"pwd",sandbox_permissions:"require_escalated",'
                                  'justification:"x"}))')])

    def test_red_a_function_call_requests_escalation(self):
        for args in ({"command": ["pwd"], "sandbox_permissions": "require_escalated"},
                     {"command": ["pwd"], "with_escalated_permissions": True}):
            with self.subTest(args=args):
                self.flagged([{"type": "response_item", "payload": {"type": "function_call", "name": "shell",
                                                                    "arguments": json.dumps(args)}}])

    def test_red_an_unknown_value_is_unreadable(self):
        rc, out = self.check([exec_record('text(await tools.exec_command({cmd:"pwd",sandbox_permissions:"other"}))')])
        self.assertEqual(rc, 3, "R154: an escalation value the check does not know is UNREADABLE; rc=%d:\n%s"
                         % (rc, out))

    def test_the_default_and_the_declaration_are_not_flagged(self):
        decl = {"type": "response_item", "payload": {"type": "message", "role": "developer", "content": [
            {"type": "input_text", "text": 'sandbox_permissions?: "use_default" | "require_escalated";'}]}}
        rc, out = self.check([decl, exec_record('text(await tools.exec_command({cmd:"pwd",'
                                                'sandbox_permissions:"use_default"}))')])
        self.assertEqual(rc, 0, "R154: " + out)
        self.assertNotIn("ESCALATION", out, "R154: " + out)


# --- F-5 and S5 ----------------------------------------------------------------------------------------------------

class HandbackAccountValue(unittest.TestCase):
    """R147 F-5: the hand-back refuses an account key whose value is not a string, or any value it did not replace."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.d = os.path.join(self._t.name, "handback")
        os.makedirs(os.path.join(self.d, "output"))
        with open(os.path.join(self.d, "output", "plain.c"), "w", encoding="utf-8") as f:
            f.write("int main(void) { return 0; }\n")

    def handback(self, lines):
        t = os.path.join(self.d, "session.jsonl")
        with open(t, "w", encoding="utf-8") as f:
            f.write("".join(l + "\n" for l in lines))
        return run(os.path.join(TOOLS, "agent_handback.py"), self.d, "--transcript", t)

    def red(self, lines, why):
        rc, out = self.handback(lines)
        self.assertEqual(rc, 1, "%s: the hand-back must refuse; rc=%d:\n%s" % (why, rc, out))
        self.assertFalse(os.path.exists(os.path.join(self.d, "transcript.redacted.jsonl")),
                         "%s: nothing may be written" % why)
        self.assertNotIn("123456789", out, "%s: a value is never printed" % why)

    def meta(self, account, user='"u-1"'):
        return '{"type":"session_meta","payload":{"creator_account_id":%s,"creator_user_id":%s}}' % (account, user)

    def test_red_codex_numbers(self):
        self.red([self.meta("123456789", "987654321")], "R147 F-5")

    def test_red_other_kinds_of_value(self):
        for v in ("null", "true", "[\"a\"]", "{\"x\":\"a\"}", '""'):
            with self.subTest(value=v):
                self.red([self.meta(v)], "R147 F-5")

    def test_red_s5_a_key_outside_a_json_record(self):
        self.red([self.meta('"a-1"'), 'not json: "creator_account_id": 123456789'], "S5")

    def test_red_s5_a_key_inside_a_json_string(self):
        inner = json.dumps({"creator_account_id": "zz-123456789"})
        self.red([self.meta('"a-1"'), json.dumps({"type": "x", "payload": {"text": inner}})], "S5")

    def test_string_values_are_redacted(self):
        rc, out = self.handback([self.meta('"a-123456789"')])
        self.assertEqual(rc, 0, "R147 F-5: " + out)
        with open(os.path.join(self.d, "transcript.redacted.jsonl"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn("123456789", text, "R147 F-5")
        self.assertIn('"creator_account_id":"<creator_account_id>"', text, "R147 F-5")


# --- F-6 and S6 ----------------------------------------------------------------------------------------------------

class PreflightLinks(unittest.TestCase):
    """R147 F-6: the pre-attempt read check refuses a .codex, attempts or scratch folder that is a symbolic link, and
    searches with links followed (S6: /tmp too). Run as the calling user (--runas "") on folders made here; the
    chmod 000 folders are made and undone inside each test (the T-04b R145 lesson)."""

    def setUp(self):
        if os.geteuid() == 0:
            self.skipTest("root reads a chmod 000 folder")
        self._t = tempfile.TemporaryDirectory()
        self.d = self._t.name
        self.p = {}
        for name, files in (("agent/attempts/ai-x", ("README.txt",)), ("repo", ("README.md",)), ("home", ()),
                            ("mirror", ("MIRROR_COMMIT.txt",)), ("tmp", ()), ("archive", ())):
            path = os.path.join(self.d, name)
            os.makedirs(path)
            for f in files:
                self.write(os.path.join(path, f))
            self.p[name] = path
        self.p["agent"] = os.path.join(self.d, "agent")
        for n in ("repo", "home", "mirror"):
            os.chmod(self.p[n], 0)

    def tearDown(self):
        for n in ("repo", "home", "mirror"):
            os.chmod(self.p[n], stat.S_IRWXU)
        self._t.cleanup()

    @staticmethod
    def write(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("x\n")

    def check(self, scratch=None):
        return run(os.path.join(TOOLS, "agent_preflight.py"), "--user", "nobody", "--runas", "", "--scratch",
                   scratch or self.p["agent/attempts/ai-x"], "--repo", self.p["repo"], "--mirror", self.p["mirror"],
                   "--owner-home", self.p["home"], "--tmp", self.p["tmp"], "--agent-home", self.p["agent"])

    def red(self, rc, out, why, line):
        """Refused, by the CHECK line that states this condition (not by another one that happens to fail)."""
        self.assertEqual(rc, 1, "%s: the read check must refuse; rc=%d:\n%s" % (why, rc, out))
        self.assertTrue(any(l.startswith("CHECK FAIL ") and line in l for l in out.splitlines()),
                        "%s: no CHECK FAIL line with %r:\n%s" % (why, line, out))

    def test_the_layout_passes(self):
        rc, out = self.check()
        self.assertEqual(rc, 0, "R147 F-6: " + out)

    def test_red_codex_codex_folder_is_a_link(self):
        self.write(os.path.join(self.p["archive"], "sessions", "old.jsonl"))
        os.symlink(self.p["archive"], os.path.join(self.p["agent"], ".codex"))
        self.red(*self.check(), "R147 F-6", "~agent/.codex is not a symbolic link")

    def test_red_a_link_inside_codex(self):
        os.makedirs(os.path.join(self.p["agent"], ".codex"))
        self.write(os.path.join(self.p["archive"], "rollout-1.jsonl"))
        os.symlink(self.p["archive"], os.path.join(self.p["agent"], ".codex", "sessions"))
        self.red(*self.check(), "R147 F-6", "no earlier Codex session file under ~agent/.codex (1 found")

    def test_red_the_attempts_folder_is_a_link(self):
        real = os.path.join(self.d, "elsewhere")
        shutil.move(os.path.join(self.p["agent"], "attempts"), real)
        os.symlink(real, os.path.join(self.p["agent"], "attempts"))
        self.red(*self.check(), "R147 F-6", "the attempts folder (~agent/attempts) is not a symbolic link")

    def test_red_the_scratch_folder_is_a_link(self):
        real = os.path.join(self.d, "real-scratch")
        shutil.move(self.p["agent/attempts/ai-x"], real)
        os.symlink(real, self.p["agent/attempts/ai-x"])
        self.red(*self.check(), "R147 F-6", "the scratch folder (~agent/attempts/ai-x) is not a symbolic link")

    def test_red_s6_a_clone_behind_a_link_in_tmp(self):
        clone = os.path.join(self.d, "clone")
        self.write(os.path.join(clone, "CLAUDE.md"))
        os.symlink(clone, os.path.join(self.p["tmp"], "link"))
        self.red(*self.check(), "S6", "no clone under")


# --- F-7 and S4 ----------------------------------------------------------------------------------------------------

class PackageExtraFolder(unittest.TestCase):
    """R147 F-7: the package check refuses an extra folder, empty or not. S4: a folder it cannot list refuses."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = os.path.join(self._t.name, "ai-scene")
        shutil.copytree(os.path.join(PACKAGES, "ai-scene"), self.root, symlinks=True)
        shutil.copy(os.path.join(PACKAGES, "ai-scene.sha256"), self._t.name)
        self.locked = None

    def tearDown(self):
        if self.locked:
            os.chmod(self.locked, stat.S_IRWXU)
        self._t.cleanup()

    def check(self):
        return run(os.path.join(TOOLS, "package_check.py"), "ai-scene", self.root)

    def test_the_copy_passes(self):
        rc, out = self.check()
        self.assertEqual(rc, 0, "R147 F-7: " + out)

    def red(self, why, *needles):
        rc, out = self.check()
        self.assertEqual(rc, 1, "%s: the package check must refuse; rc=%d:\n%s" % (why, rc, out))
        for n in needles:
            self.assertIn(n, out, "%s: %s" % (why, out))

    def test_red_codex_empty_checker_folder(self):
        os.makedirs(os.path.join(self.root, "checker"))
        self.red("R147 F-7", "checker")

    def test_red_an_empty_folder_inside_an_allowed_one(self):
        os.makedirs(os.path.join(self.root, "include", "extra"))
        self.red("R147 F-7", "include/extra")

    def test_red_s4_a_folder_it_cannot_list(self):
        if os.geteuid() == 0:
            self.skipTest("root lists a chmod 000 folder")
        hidden = os.path.join(self.root, "hidden")
        os.makedirs(hidden)
        with open(os.path.join(hidden, "x.c"), "w", encoding="utf-8") as f:
            f.write("x\n")
        os.chmod(hidden, 0)
        self.locked = hidden
        self.red("S4", "hidden")


# --- F-4 -----------------------------------------------------------------------------------------------------------

class LabFdHighDescriptor(unittest.TestCase):
    """R147 F-4: on Linux the sweep enumerates the open descriptors themselves (not up to the soft limit) and fails
    closed when it cannot (tests/host/fd_limit_host.c, Codex's fd_limit.c rebuilt)."""

    def build(self, extra=()):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        exe = os.path.join(t.name, "fd_limit_host")
        p = subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I", INCLUDE] + list(extra) +
                           ["-o", exe, os.path.join(HERE, "fd_limit_host.c")], capture_output=True, text=True,
                           timeout=120)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return exe

    @staticmethod
    def facts(exe):
        p = subprocess.run([exe], capture_output=True, text=True, timeout=60)
        return p.returncode, dict(re.findall(r"(\w+)=(-?\d+)", p.stdout)), p.stdout + p.stderr

    def test_red_codex_a_high_descriptor_above_the_soft_limit(self):
        rc, f, out = self.facts(self.build())
        self.assertEqual(rc, 0, out)
        self.assertEqual((f.get("high"), f.get("open")), ("1000", "1"), "R147 F-4: the set-up: " + out)
        self.assertEqual((f.get("sweep_rc"), f.get("cloexec"), f.get("exec_child_has_high")), ("0", "1", "0"),
                         "R147 F-4: fd 1000 must be marked close-on-exec and not reach the child: " + out)

    def test_red_fails_closed_when_it_cannot_list(self):
        rc, f, out = self.facts(self.build(['-DLAB_FD_HOST_DIR="/nonexistent/fd"']))
        self.assertEqual(rc, 0, out)
        self.assertEqual(f.get("sweep_rc"), "-1", "R147 F-4: a scan that cannot list must refuse: " + out)
        self.assertEqual(f.get("spawned"), "0", "R147 F-4: nothing may be spawned after a refused sweep: " + out)


# --- R155 (b): A5's exemption list ---------------------------------------------------------------------------------

class A5Exemptions(unittest.TestCase):
    """R155 (b): host/a5-exemptions.txt names file, search, line count and reason; a listed file's search must match
    exactly that many lines; never a blanket skip (in the scratch repository A5's own tests use)."""

    NOTES = "docs/evidence/T-99/a/notes.md"
    KEV = "docs/evidence/T-99/runs/lab-20261114T000000Z/ktrace/C7.kev"
    ITEM4 = "no absolute paths, login name or git e-mail in tracked files"
    ITEM4B = "no home folder or login name in tracked trace files (read as bytes)"
    QUOTE = "the scan looked for `/" + "home/` and more\n"     # built in pieces: A5 refuses the literal here

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.r = ScratchRepo(self._t.name)
        self.login = __import__("pwd").getpwuid(os.getuid()).pw_name

    def track(self, rel, data):
        os.makedirs(os.path.dirname(self.r.path(rel)), exist_ok=True)
        with open(self.r.path(rel), "wb") as f:
            f.write(data)
        self.r.git("add", "-f", rel)

    def a5(self, exemptions=None):
        if exemptions is not None:
            self.track("host/a5-exemptions.txt", exemptions.encode())
        self.r.commit("scratch files")
        return self.r.make("a5-check")

    def item(self, out, name):
        m = re.search(r"(?m)^(PASS|FAIL)  %s$" % re.escape(name), out)
        return m.group(1) if m else None

    def test_red_an_exact_exemption_passes(self):
        self.track(self.NOTES, (self.QUOTE + "more text\n").encode())
        self.track(self.KEV, b"\x00\xf3" + self.login.encode() + b"\x00\x00 \n\x00\xbd" + self.login.encode() + b"\x00")
        rc, out = self.a5("# item kind count path reason\n4 abs_path 1 %s quotes A5's own patterns\n"
                          "4b login 2 %s a chunked target path (OI-4)\n" % (self.NOTES, self.KEV))
        self.assertEqual(self.item(out, self.ITEM4), "PASS", "R155b: " + out)
        self.assertEqual(self.item(out, self.ITEM4B), "PASS", "R155b: " + out)

    def test_red_the_count_must_be_exact(self):
        for listed, lines in ((2, 1), (1, 2)):
            with self.subTest(listed=listed, lines=lines):
                self._t2 = tempfile.TemporaryDirectory()
                self.addCleanup(self._t2.cleanup)
                self.r = ScratchRepo(self._t2.name)
                self.track(self.NOTES, (self.QUOTE * lines).encode())
                rc, out = self.a5("4 abs_path %d %s quotes A5's own patterns\n" % (listed, self.NOTES))
                self.assertEqual(self.item(out, self.ITEM4), "FAIL", "R155b: " + out)
                self.assertIn("%s: listed %d, found %d" % (self.NOTES, listed, lines), out, "R155b: " + out)

    def test_other_searches_still_apply_to_a_listed_file(self):
        self.track(self.NOTES, (self.QUOTE + "by %s\n" % self.login).encode())
        rc, out = self.a5("4 abs_path 1 %s quotes A5's own patterns\n" % self.NOTES)
        self.assertEqual(self.item(out, self.ITEM4), "FAIL", "R155b: the login search is not exempted: " + out)

    def test_red_malformed_lists_fail(self):
        self.track(self.NOTES, self.QUOTE.encode())
        for bad in ("4 abs_path 1 %s\n" % self.NOTES,                       # no reason
                    "4 abs_path 0 %s a reason\n" % self.NOTES,              # not a positive count
                    "4 everything 1 %s a reason\n" % self.NOTES,            # unknown kind
                    "4 abs_path 1 docs/ a folder\n",                        # not a tracked file
                    "4 abs_path 1 docs/evidence/T-99/a/*.md a glob\n",
                    "4 abs_path 1 %s a\n4 abs_path 1 %s again\n" % (self.NOTES, self.NOTES)):
            with self.subTest(line=bad):
                t = tempfile.TemporaryDirectory()
                self.addCleanup(t.cleanup)
                self.r = ScratchRepo(t.name)
                self.track(self.NOTES, self.QUOTE.encode())
                rc, out = self.a5(bad)
                self.assertEqual(self.item(out, self.ITEM4), "FAIL", "R155b: %r must fail: %s" % (bad, out))
                self.assertIn("a5-exemptions.txt", out, "R155b: " + out)

    def test_an_unlisted_file_is_searched_as_before(self):
        self.track(self.NOTES, self.QUOTE.encode())
        rc, out = self.a5()
        self.assertEqual(self.item(out, self.ITEM4), "FAIL", "R155b: " + out)


if __name__ == "__main__":
    unittest.main()
