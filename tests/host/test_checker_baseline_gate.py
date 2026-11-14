"""T-04a (rulings R55 and R63, acceptance A5): the verdict baseline gate, host/baseline_gate.py, and the checker's
`baseline` command that prints the proposed baseline.

Class Gate runs a copy of the gate from outside a scratch git repository whose checker is a stub that prints a fixed
result, so each condition of the gate is shown alone: the three moves toward PASS, a removed row, a renamed row, a
changed "applies", each guarded file changed in the working copy and in HEAD, an unguarded checker file, a changed run
file, the refusal to run from inside the tree, a gate copy that is not the baseline's, and what is only a difference
(exit 3). R63 adds: the baseline is read from the commit named by --baseline-commit, and the working copy's and HEAD's
copies must be that commit's (Codex finding B-T04a-04); its grid must be whole; the checker runs on a snapshot of HEAD
and everything is hashed again after it exited (B-T04a-03), so each change the stub makes while it runs is found.
Each case asserts its own message.

Class RealTree runs the real checker and the real gate on a scratch clone of this repository that holds this working
copy's checker, gate, rules document and fixtures, a made-up lab run printed by the real core, and a baseline commit
made the way the owner makes one; Codex's two gate attacks are run there for real. No recorded lab run is read, and
this repository's tests/baseline/ is never written."""

import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, HERE)
import checker_lab as cl  # noqa: E402

GATE = os.path.join(cl.REPO, "host", "baseline_gate.py")
PASSED = "baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)"
WORKING, SNAPSHOT = "the working copy", "HEAD's snapshot"
STUB = '''import json, os, subprocess, sys
stub = os.environ["GATE_STUB_DIR"]
here = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
with open(os.path.join(stub, "stub-args.txt"), "w") as f:
    f.write(here + "\\n" + " ".join(sys.argv[1:]))
action = os.path.join(stub, "stub-action.py")
if os.path.exists(action):
    exec(open(action).read())          # what a test makes happen while the checker runs
sys.stdout.write(open(os.path.join(stub, "stub-output.json")).read())
sys.exit(int(open(os.path.join(stub, "stub-rc.txt")).read()))
'''
TREE_FILES = {
    "checker/check.py": STUB, "checker/evidence_in.py": "# stub\n", "checker/rules.py": "# stub\n",
    "checker/report.py": "# stub\n", "checker/thresholds.json": "{}\n", "docs/checker-rules.md": "rules\n",
    "host/a6_check.py": "# the evidence check\n", "host/evidence.py": "# the parser\n", "host/src_stamp.py": "# stamp\n",
    "tests/host/sim_replay.c": "/* the replay driver */\n", "target/tests/fixtures/f1.scn": "name=f1\n",
    "runs/lab-1/serial.log": "the serial log\n", "runs/lab-1/deploy-manifest.txt": "the manifest\n",
    "docs/notes.txt": "committed\n",
}
UNGUARDED = ("runs/", "docs/notes.txt")
RUN_FILES = ("serial.log", "deploy-manifest.txt")
REQUIRED = ("checker/check.py", "checker/evidence_in.py", "checker/rules.py", "checker/report.py",
            "checker/thresholds.json", "docs/checker-rules.md", "host/a6_check.py", "host/evidence.py",
            "host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py")
C = "c" * 64
# what a stub action needs to run git in the tree under test
ACTION_GIT = ("def git(*args):\n"
              "    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}\n"
              "    subprocess.run(['git', '-c', 'user.name=gate-test', '-c', 'user.email=gate-test@example.invalid', "
              "'-c', 'commit.gpgsign=false'] + list(args), env=env, check=True, capture_output=True)\n")


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def git(tree, *args):
    """git in a scratch tree, without this process's GIT_* variables or the user's configuration."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    p = subprocess.run(["git", "-C", tree, "-c", "user.name=gate-test", "-c", "user.email=gate-test@example.invalid",
                        "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false"] + list(args),
                       capture_output=True, text=True, env=env, timeout=300)
    if p.returncode != 0:
        raise AssertionError("git %s: %s" % (" ".join(args), p.stderr.strip()))
    return p.stdout.strip()


def row(rule, applies, verdict, label="C2", controller="reference"):
    return {"row": label, "controller": controller, "controller_sha256": C, "scenario": "f1.scn", "fault": "none",
            "rule": rule, "applies": applies, "verdict": verdict}


def rows():
    return [row("K1", True, "PASS"), row("K2", True, "FAIL"), row("K3", False, None), row("K4", True, "INCONCLUSIVE"),
            row("K1", True, "FAIL", "C3", "buggy-fast"), row("K2", True, "FAIL", "C3", "buggy-fast"),
            row("K3", False, None, "C3", "buggy-fast"), row("K4", True, "PASS", "C3", "buggy-fast")]


class Gate(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.tree = os.path.join(self.root, "tree")
        self.stub = os.path.join(self.root, "stub")
        os.makedirs(self.stub)
        with open(GATE, encoding="utf-8") as f:
            self.gate_text = f.read()
        files = dict(TREE_FILES)
        files["host/baseline_gate.py"] = self.gate_text
        for path, text in files.items():
            self.write(path, text)
        git(self.root, "init", "-q", self.tree)
        self.first = self.commit_all("the tree, before its baseline")
        self.outside = os.path.join(self.root, "outside", "baseline_gate.py")
        os.makedirs(os.path.dirname(self.outside))
        shutil.copy(GATE, self.outside)
        self.base = {"format": 1, "card": "T-04a",
                     "run": {"path": "runs/lab-1", "files": {n: sha(TREE_FILES["runs/lab-1/" + n]) for n in RUN_FILES}},
                     "rows_judged": ["C2", "C3"],
                     "guarded": {p: sha(t) for p, t in files.items() if not p.startswith(UNGUARDED)},
                     "rows": rows()}
        self.commit = self.commit_baseline(self.base)
        self.set_checker(self.base)

    # --- helpers -------------------------------------------------------------------------------------------------
    def write(self, path, text):
        full = os.path.join(self.tree, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def read(self, path):
        with open(os.path.join(self.tree, path), encoding="utf-8") as f:
            return f.read()

    def commit_all(self, message):
        git(self.tree, "add", "-A")
        git(self.tree, "commit", "-q", "--allow-empty", "-m", message)
        return git(self.tree, "rev-parse", "HEAD")

    def commit_baseline(self, obj):
        self.write("tests/baseline/verdicts.json", obj if isinstance(obj, str) else json.dumps(obj))
        return self.commit_all("baseline")

    def set_checker(self, obj, rc=0):
        with open(os.path.join(self.stub, "stub-output.json"), "w") as f:
            f.write(obj if isinstance(obj, str) else json.dumps(obj))
        with open(os.path.join(self.stub, "stub-rc.txt"), "w") as f:
            f.write(str(rc))

    def during_the_run(self, code):
        """Python the stub checker runs while the gate waits for it; `here` is the snapshot, ATTACK_TREE the tree."""
        with open(os.path.join(self.stub, "stub-action.py"), "w") as f:
            f.write(ACTION_GIT + code)
        self.addCleanup(lambda: os.path.exists(os.path.join(self.stub, "stub-action.py")) and
                        os.remove(os.path.join(self.stub, "stub-action.py")))

    def now(self, edit):
        """The checker's result after `edit` changed a copy of the baseline's rows."""
        obj = copy.deepcopy(self.base)
        edit(obj["rows"])
        self.set_checker(obj)

    def gate(self, *extra, gate=None, commit=None):
        args = os.path.join(self.stub, "stub-args.txt")
        if os.path.exists(args):
            os.remove(args)
        cmd = [sys.executable, "-I", gate or self.outside, "--repo", self.tree]
        cmd += [] if commit is False else ["--baseline-commit", commit or self.commit]
        env = dict(os.environ, GATE_STUB_DIR=self.stub, ATTACK_TREE=self.tree)
        p = subprocess.run(cmd + list(extra), capture_output=True, text=True, timeout=300, env=env)
        return p.returncode, [l for l in (p.stdout + p.stderr).split("\n") if l]

    def assert_gate(self, rc, *lines, **kw):
        got = self.gate(*kw.pop("args", ()), **kw)
        self.assertEqual(got[0], rc, got[1])
        for line in lines:
            self.assertIn(line, got[1])
        return got[1]

    def checker_was_run(self):
        return os.path.exists(os.path.join(self.stub, "stub-args.txt"))

    def stub_args(self):
        with open(os.path.join(self.stub, "stub-args.txt")) as f:
            return f.read().split("\n")

    # --- equal -----------------------------------------------------------------------------------------------------
    def test_equal_baseline_passes(self):
        out = self.assert_gate(0, PASSED)
        self.assertEqual(out, ["baseline gate: the baseline of commit %s" % self.commit,
                               "baseline gate: HEAD %s, run in a snapshot" % self.commit, PASSED])
        here, args = self.stub_args()
        tree = os.path.realpath(self.tree)
        self.assertNotEqual(os.path.commonpath([here, tree]), tree)        # the checker ran outside the tree
        self.assertEqual(args, "baseline %s --rows C2,C3" % os.path.join(here, "runs/lab-1"))
        self.assertFalse(os.path.exists(here))                             # and the snapshot is gone

    def test_the_checker_runs_on_heads_snapshot(self):
        # R63 (B-T04a-03): HEAD's files, with git objects of the snapshot's own; nothing of the working copy
        self.write("docs/notes.txt", "edited, not committed\n")
        self.write("untracked.txt", "x\n")
        self.during_the_run(
            "seen = {'notes': open(os.path.join(here, 'docs', 'notes.txt')).read(),\n"
            "        'untracked': os.path.exists(os.path.join(here, 'untracked.txt')),\n"
            "        'git_dir': os.path.isdir(os.path.join(here, '.git', 'objects')),\n"
            "        'head': subprocess.run(['git', '-C', here, 'rev-parse', 'HEAD'], capture_output=True, text=True,\n"
            "                               env={k: v for k, v in os.environ.items() if not k.startswith('GIT_')})"
            ".stdout.strip()}\n"
            "open(os.path.join(stub, 'seen.json'), 'w').write(json.dumps(seen))\n")
        self.assert_gate(0, PASSED)
        with open(os.path.join(self.stub, "seen.json")) as f:
            self.assertEqual(json.load(f), {"notes": "committed\n", "untracked": False, "git_dir": True,
                                            "head": self.commit})

    # --- toward PASS: exit 1 ---------------------------------------------------------------------------------------
    def test_fail_to_inconclusive_is_toward_pass(self):
        self.now(lambda r: r[1].update(verdict="INCONCLUSIVE"))
        self.assert_gate(1, "GATE FAIL: row C2 reference x f1.scn (none) K2: FAIL -> INCONCLUSIVE (toward PASS)",
                         "baseline gate: FAIL (1 finding(s); the owner regenerates the baseline after review)")

    def test_fail_to_pass_is_toward_pass(self):
        self.now(lambda r: r[1].update(verdict="PASS"))
        self.assert_gate(1, "GATE FAIL: row C2 reference x f1.scn (none) K2: FAIL -> PASS (toward PASS)")

    def test_inconclusive_to_pass_is_toward_pass(self):
        self.now(lambda r: r[3].update(verdict="PASS"))
        self.assert_gate(1, "GATE FAIL: row C2 reference x f1.scn (none) K4: INCONCLUSIVE -> PASS (toward PASS)")

    def test_removed_row(self):
        self.now(lambda r: r.pop(1))
        self.assert_gate(1, "GATE FAIL: row C2 reference x f1.scn (none) K2 is gone or renamed")

    def test_renamed_row(self):
        self.now(lambda r: [x.update(controller="reference2") for x in r[:4]])
        out = self.assert_gate(1, "GATE FAIL: row C2 reference x f1.scn (none) K1 is gone or renamed",
                               "GATE DIFF: row C2 reference2 x f1.scn (none) K1 is not in the baseline")
        self.assertEqual(len([l for l in out if l.endswith("is gone or renamed")]), 4)

    def test_applies_changed_either_way(self):
        self.now(lambda r: r[2].update(applies=True, verdict="PASS"))
        self.assert_gate(1, "GATE FAIL: row C2 reference x f1.scn (none) K3: applies was False, now True")
        self.now(lambda r: r[1].update(applies=False, verdict=None))
        self.assert_gate(1, "GATE FAIL: row C2 reference x f1.scn (none) K2: applies was True, now False")

    def test_controller_hash_changed(self):
        self.now(lambda r: r[0].update(controller_sha256="d" * 64))
        self.assert_gate(1, "GATE FAIL: row C2 reference x f1.scn (none) K1: the controller's hash changed")

    # --- guarded files and run files, before the checker -------------------------------------------------------------
    def test_each_guarded_file_in_the_working_copy(self):
        for path in sorted(self.base["guarded"]):
            with self.subTest(path=path):
                old = self.read(path)
                self.write(path, old + "# one more line\n")
                got = self.gate()
                self.assertEqual(got[0], 1, got[1])
                self.assertIn("GATE FAIL: guarded file %s changed or is gone in %s (baseline %s, now %s)" % (
                    path, WORKING, sha(old)[:12], sha(old + "# one more line\n")[:12]), got[1])
                self.assertEqual([l for l in got[1] if SNAPSHOT in l], [])
                self.assertFalse(self.checker_was_run())  # the checker is only run once its files are the baseline's
                self.write(path, old)
        self.assert_gate(0)

    def test_each_guarded_file_in_head(self):
        # R63 (B-T04a-03): the snapshot is checked as well as the working copy
        for path in sorted(self.base["guarded"]):
            with self.subTest(path=path):
                old = self.read(path)
                self.write(path, old + "# one more line\n")
                self.commit_all("changed " + path)
                self.write(path, old)                      # the working copy holds the baseline's file again
                got = self.gate()
                self.assertEqual(got[0], 1, got[1])
                self.assertIn("GATE FAIL: guarded file %s changed or is gone in %s (baseline %s, now %s)" % (
                    path, SNAPSHOT, sha(old)[:12], sha(old + "# one more line\n")[:12]), got[1])
                self.assertEqual([l for l in got[1] if WORKING in l and "HEAD of" not in l], [])
                self.assertFalse(self.checker_was_run())
                self.commit_all("back")
        self.assert_gate(0)

    def test_guarded_file_gone(self):
        os.remove(os.path.join(self.tree, "target/tests/fixtures/f1.scn"))
        self.assert_gate(1, "GATE FAIL: guarded file target/tests/fixtures/f1.scn changed or is gone in %s (baseline "
                            "%s, now None)" % (WORKING, sha("name=f1\n")[:12]))

    def test_unguarded_checker_file(self):
        self.write("checker/helper.py", "# new\n")
        self.assert_gate(1, "GATE FAIL: checker/helper.py in %s is not guarded by the baseline" % WORKING)
        self.assertFalse(self.checker_was_run())
        self.commit_all("helper")
        os.remove(os.path.join(self.tree, "checker", "helper.py"))
        self.assert_gate(1, "GATE FAIL: checker/helper.py in %s is not guarded by the baseline" % SNAPSHOT)
        self.assertFalse(self.checker_was_run())

    def test_run_file_changed_gone_or_added(self):
        self.write("runs/lab-1/serial.log", "another log\n")
        self.assert_gate(1, "GATE FAIL: run file serial.log changed or is gone in %s (baseline %s, now %s)" % (
            WORKING, sha("the serial log\n")[:12], sha("another log\n")[:12]))
        os.remove(os.path.join(self.tree, "runs/lab-1/serial.log"))
        self.assert_gate(1, "GATE FAIL: run file serial.log changed or is gone in %s (baseline %s, now None)" % (
            WORKING, sha("the serial log\n")[:12]))
        self.write("runs/lab-1/serial.log", "the serial log\n")
        self.write("runs/lab-1/notes.txt", "x\n")
        self.assert_gate(1, "GATE FAIL: run file notes.txt in %s is not in the baseline" % WORKING)
        self.assertFalse(self.checker_was_run())
        self.commit_all("notes in the run")
        os.remove(os.path.join(self.tree, "runs/lab-1/notes.txt"))
        self.assert_gate(1, "GATE FAIL: run file notes.txt in %s is not in the baseline" % SNAPSHOT)
        self.write("runs/lab-1/serial.log", "another log\n")
        self.commit_all("another log")
        self.write("runs/lab-1/serial.log", "the serial log\n")
        self.assert_gate(1, "GATE FAIL: run file serial.log changed or is gone in %s (baseline %s, now %s)" % (
            SNAPSHOT, sha("the serial log\n")[:12], sha("another log\n")[:12]))
        self.assertFalse(self.checker_was_run())

    def test_baseline_must_guard_each_required_file(self):
        for path in REQUIRED:
            with self.subTest(path=path):
                base = copy.deepcopy(self.base)
                del base["guarded"][path]
                got = self.gate(commit=self.commit_baseline(base))
                self.assertEqual(got[0], 1, got[1])
                self.assertIn("GATE FAIL: the baseline does not guard %s" % path, got[1])
                self.assertFalse(self.checker_was_run())
                self.assertEqual([l for l in got[1] if "run in a snapshot" in l], [])

    def test_refuses_to_run_from_inside_the_tree(self):
        rc, out = self.gate(gate=os.path.join(self.tree, "host", "baseline_gate.py"))
        self.assertEqual(rc, 1, out)
        self.assertTrue(out[0].startswith("GATE FAIL: REFUSED: this gate file is inside the tree it checks."), out)
        self.assertFalse(self.checker_was_run())

    def test_a_gate_that_is_not_the_baselines(self):
        other = os.path.join(self.root, "outside", "edited_gate.py")
        with open(other, "w", encoding="utf-8") as f:
            f.write(self.gate_text + "# edited\n")
        rc, out = self.gate(gate=other)
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: the gate being run is not the baseline's gate (run the copy from the baseline's "
                      "commit)", out)
        self.assertFalse(self.checker_was_run())

    def test_no_such_tree(self):
        p = subprocess.run([sys.executable, "-I", self.outside, "--repo", os.path.join(self.root, "nowhere"),
                            "--baseline-commit", self.commit], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 1)
        self.assertIn("GATE FAIL: no such tree ", p.stdout)

    def test_a_snapshot_that_cannot_be_made(self):
        git(self.tree, "checkout", "-q", "--orphan", "empty")        # HEAD names a branch with no commit yet
        rc, out = self.gate()
        self.assertEqual(rc, 1, out)
        self.assertTrue(any(l.startswith("GATE FAIL: HEAD could not be copied into a snapshot (git rev-parse failed")
                            for l in out), out)
        self.assertFalse(self.checker_was_run())

    # --- the baseline commit (R63, Codex finding B-T04a-04) -----------------------------------------------------------
    def test_the_baseline_commit_is_required(self):
        rc, out = self.gate(commit=False)
        self.assertEqual(rc, 2, out)
        self.assertTrue(any("the following arguments are required: --baseline-commit" in l for l in out), out)
        path = os.path.join(self.root, "proposed.json")
        with open(path, "w") as f:
            json.dump(self.base, f)
        rc, out = self.gate("--baseline", path)          # a file can no longer stand in for the commit's baseline
        self.assertEqual(rc, 2, out)
        self.assertTrue(any("unrecognized arguments: --baseline" in l for l in out), out)
        self.assertFalse(self.checker_was_run())

    def test_the_baseline_commit_must_be_a_commit_hash(self):
        for name in ("HEAD", "main", "abc123", "ABCDEF0", self.commit + "0", "%s~1" % self.commit[:12]):
            with self.subTest(name=name):
                self.assert_gate(1, "GATE FAIL: --baseline-commit takes a commit hash (7 to 40 hex digits), not %r"
                                 % name, commit=name)
        for name in ("0123456789abcdef", git(self.tree, "rev-parse", "HEAD^{tree}")):
            with self.subTest(name=name):
                self.assert_gate(1, "GATE FAIL: %s is not a commit of the tree" % name, commit=name)
        self.assertFalse(self.checker_was_run())

    def test_a_commit_without_a_baseline(self):
        self.assert_gate(1, "GATE FAIL: commit %s has no tests/baseline/verdicts.json" % self.first[:12],
                         commit=self.first)
        self.assertFalse(self.checker_was_run())

    def test_the_working_copys_baseline_must_be_the_commits(self):
        # Codex's B-T04a-04 attack: C3 removed from rows_judged and from rows in the working copy's file
        base = copy.deepcopy(self.base)
        base["rows_judged"] = ["C2"]
        base["rows"] = [r for r in base["rows"] if r["row"] != "C3"]
        self.write("tests/baseline/verdicts.json", json.dumps(base))
        out = self.assert_gate(1, "GATE FAIL: tests/baseline/verdicts.json in %s is not the baseline commit's" % WORKING)
        self.assertEqual([l for l in out if l.startswith("GATE")], [
            "GATE FAIL: tests/baseline/verdicts.json in %s is not the baseline commit's" % WORKING])
        self.assertFalse(self.checker_was_run())
        os.remove(os.path.join(self.tree, "tests/baseline/verdicts.json"))
        self.assert_gate(1, "GATE FAIL: tests/baseline/verdicts.json in %s is not the baseline commit's" % WORKING)

    def test_heads_baseline_must_be_the_commits(self):
        base = copy.deepcopy(self.base)
        base["rows_judged"] = ["C2"]
        base["rows"] = [r for r in base["rows"] if r["row"] != "C3"]
        edited = json.dumps(base)
        self.commit_baseline(edited)                   # committed on top; the owner still names the baseline commit
        self.assert_gate(1, "GATE FAIL: tests/baseline/verdicts.json in %s is not the baseline commit's" % SNAPSHOT,
                         "GATE FAIL: tests/baseline/verdicts.json in %s is not the baseline commit's" % WORKING)
        self.write("tests/baseline/verdicts.json", json.dumps(self.base))     # the working copy alone is put back
        out = self.assert_gate(1, "GATE FAIL: tests/baseline/verdicts.json in %s is not the baseline commit's" % SNAPSHOT)
        self.assertEqual([l for l in out if WORKING in l and "HEAD of" not in l], [])
        self.assertFalse(self.checker_was_run())

    def test_baseline_missing_or_malformed(self):
        for text in ("{not json", '{"format": 1, "format": 1}', "\xff"):
            with self.subTest(text=text):
                self.assert_gate(1, "GATE FAIL: the baseline tests/baseline/verdicts.json is not strict JSON",
                                 commit=self.commit_baseline(text))
        edits = {
            "format": lambda b: b.update(format=2),
            "no run path": lambda b: b["run"].pop("path"),
            "run files": lambda b: b["run"].update(files=[]),
            "guarded": lambda b: b.update(guarded=[]),
            "no rows": lambda b: b.update(rows=[]),
            "rows_judged": lambda b: b.update(rows_judged="C2"),
            "a row key missing": lambda b: b["rows"][0].pop("controller_sha256"),
            "an extra row key": lambda b: b["rows"][0].update(note="x"),
            "a verdict word": lambda b: b["rows"][0].update(verdict="OK"),
            "does not apply with a verdict": lambda b: b["rows"][2].update(verdict="PASS"),
            "a verdict missing": lambda b: b["rows"][0].update(verdict=None),
            "a row twice": lambda b: b["rows"].append(dict(b["rows"][0])),
            "not an object": lambda b: b.update(run="runs/lab-1"),
        }
        for name, edit in edits.items():
            with self.subTest(case=name):
                base = copy.deepcopy(self.base)
                edit(base)
                self.assert_gate(1, "GATE FAIL: the baseline is malformed (format, run, guarded, rows_judged or rows)",
                                 commit=self.commit_baseline(base))
        self.assertFalse(self.checker_was_run())

    def test_the_grid_must_be_whole(self):
        # R63 (B-T04a-04): every judged row x K1-K4, once each, and nothing else, before the checker is run
        def without(label, rule):
            return lambda b: b.update(rows=[r for r in b["rows"] if (r["row"], r["rule"]) != (label, rule)])
        cases = [
            ("a cell missing", without("C3", "K2"),
             ["the baseline has 0 rows for C3 K2 (its grid is every judged row x K1-K4, once each)"]),
            ("a cell twice", lambda b: b["rows"].append(row("K1", True, "PASS", controller="reference2")),
             ["the baseline has 2 rows for C2 K1 (its grid is every judged row x K1-K4, once each)"]),
            ("a row not judged", lambda b: b["rows"].append(row("K1", True, "PASS", label="C9")),
             ["the baseline's row C9 K1 is outside its grid (rows_judged x K1-K4)"]),
            ("a fifth rule", lambda b: b["rows"].append(row("K5", True, "PASS")),
             ["the baseline's row C2 K5 is outside its grid (rows_judged x K1-K4)"]),
            ("a judged row without its rows", lambda b: b["rows_judged"].append("C4"),
             ["the baseline has 0 rows for C4 %s (its grid is every judged row x K1-K4, once each)" % k
              for k in ("K1", "K2", "K3", "K4")]),
            ("rows_judged names a row twice", lambda b: b["rows_judged"].append("C2"),
             ["the baseline's rows_judged is empty or names a row twice"]),
            ("rows_judged empty", lambda b: b.update(rows_judged=[]),
             ["the baseline's rows_judged is empty or names a row twice"] +
             ["the baseline's row %s %s is outside its grid (rows_judged x K1-K4)" % (l, k)
              for l in ("C2", "C3") for k in ("K1", "K2", "K3", "K4")]),
        ]
        for name, edit, want in cases:
            with self.subTest(case=name):
                base = copy.deepcopy(self.base)
                edit(base)
                rc, out = self.gate(commit=self.commit_baseline(base))
                self.assertEqual(rc, 1, out)
                self.assertEqual([l for l in out if l.startswith("GATE")], ["GATE FAIL: " + w for w in want])
                self.assertFalse(self.checker_was_run())
                # a baseline that fails its own checks stops the gate before HEAD is even copied (the drop sweep's
                # [branch] form found this order unasserted: R63)
                self.assertEqual([l for l in out if "run in a snapshot" in l], [])

    def test_checker_gives_no_usable_result(self):
        message = "GATE FAIL: the snapshot's checker gave no usable result for the baseline's run"
        self.set_checker(self.base, rc=3)
        self.assert_gate(1, message)
        self.set_checker("not json")
        self.assert_gate(1, message)
        self.set_checker({"format": 1})
        self.assert_gate(1, message)

    # --- while the checker runs (R63, Codex finding B-T04a-03) --------------------------------------------------------
    def during(self, code, *want):
        self.during_the_run(code)
        out = self.assert_gate(1, *("GATE FAIL: while the checker ran: " + w for w in want))
        self.assertTrue(self.checker_was_run())
        return out

    def test_a_guarded_file_changed_while_the_checker_runs(self):
        old = sha(TREE_FILES["checker/rules.py"])
        new = sha(TREE_FILES["checker/rules.py"] + "# changed during the gate run\n")
        for root, where in (("os.environ['ATTACK_TREE']", WORKING), ("here", SNAPSHOT)):
            with self.subTest(where=where):
                out = self.during("open(os.path.join(%s, 'checker', 'rules.py'), 'a').write('# changed during the gate "
                                  "run\\n')\n" % root,
                                  "guarded file checker/rules.py changed or is gone in %s (baseline %s, now %s)" % (
                                      where, old[:12], new[:12]))
                self.assertEqual(len([l for l in out if l.startswith("GATE")]), 1, out)
                self.write("checker/rules.py", TREE_FILES["checker/rules.py"])

    def test_the_checker_result_is_not_used_after_a_change(self):
        self.now(lambda r: r[1].update(verdict="PASS"))      # a move toward PASS, hidden behind a change
        out = self.during("open(os.path.join(here, 'checker', 'rules.py'), 'a').write('#\\n')\n",
                          "guarded file checker/rules.py changed or is gone in %s (baseline %s, now %s)" % (
                              SNAPSHOT, sha(TREE_FILES["checker/rules.py"])[:12],
                              sha(TREE_FILES["checker/rules.py"] + "#\n")[:12]))
        self.assertEqual([l for l in out if "toward PASS" in l], [])

    def test_a_run_file_changed_while_the_checker_runs(self):
        for root, where in (("os.environ['ATTACK_TREE']", WORKING), ("here", SNAPSHOT)):
            with self.subTest(where=where):
                self.during("open(os.path.join(%s, 'runs', 'lab-1', 'serial.log'), 'w').write('another log\\n')\n" % root,
                            "run file serial.log changed or is gone in %s (baseline %s, now %s)" % (
                                where, sha("the serial log\n")[:12], sha("another log\n")[:12]))
                self.write("runs/lab-1/serial.log", "the serial log\n")

    def test_a_file_added_while_the_checker_runs(self):
        for root, where in (("os.environ['ATTACK_TREE']", WORKING), ("here", SNAPSHOT)):
            with self.subTest(where=where):
                self.during("open(os.path.join(%s, 'checker', 'helper.py'), 'w').write('# new\\n')\n"
                            "open(os.path.join(%s, 'runs', 'lab-1', 'notes.txt'), 'w').write('x\\n')\n" % (root, root),
                            "checker/helper.py in %s is not guarded by the baseline" % where,
                            "run file notes.txt in %s is not in the baseline" % where)
                for path in ("checker/helper.py", "runs/lab-1/notes.txt"):
                    if os.path.exists(os.path.join(self.tree, path)):
                        os.remove(os.path.join(self.tree, path))

    def test_the_baseline_file_changed_while_the_checker_runs(self):
        for root, where in (("os.environ['ATTACK_TREE']", WORKING), ("here", SNAPSHOT)):
            with self.subTest(where=where):
                self.during("open(os.path.join(%s, 'tests', 'baseline', 'verdicts.json'), 'a').write(' ')\n" % root,
                            "tests/baseline/verdicts.json in %s is not the baseline commit's" % where)
                self.write("tests/baseline/verdicts.json", json.dumps(self.base))

    def test_head_moved_while_the_checker_runs(self):
        self.during_the_run("git('-C', os.environ['ATTACK_TREE'], 'commit', '-q', '--allow-empty', '-m', 'moved')\n")
        rc, out = self.gate()
        moved = git(self.tree, "rev-parse", "HEAD")
        self.assertEqual(rc, 1, out)
        self.assertNotEqual(moved, self.commit)
        self.assertIn("GATE FAIL: while the checker ran: HEAD of %s is %s, not the archived commit %s" % (
            WORKING, moved[:12], self.commit[:12]), out)
        self.during("git('-C', here, 'update-ref', '--no-deref', 'HEAD', %r)\n" % self.first,
                    "HEAD of %s is %s, not the archived commit %s" % (SNAPSHOT, self.first[:12], moved[:12]))

    # --- differences that are not toward PASS: exit 3 -------------------------------------------------------------
    def test_moves_away_from_pass_are_differences(self):
        self.now(lambda r: r[0].update(verdict="FAIL"))
        self.assert_gate(3, "GATE DIFF: row C2 reference x f1.scn (none) K1: PASS -> FAIL (away from PASS)",
                         "baseline gate: DIFFERS (1 difference(s), none toward PASS)")
        self.now(lambda r: r[0].update(verdict="INCONCLUSIVE"))
        self.assert_gate(3, "GATE DIFF: row C2 reference x f1.scn (none) K1: PASS -> INCONCLUSIVE (away from PASS)")
        self.now(lambda r: r[3].update(verdict="FAIL"))
        self.assert_gate(3, "GATE DIFF: row C2 reference x f1.scn (none) K4: INCONCLUSIVE -> FAIL (away from PASS)")

    def test_a_new_row_is_a_difference(self):
        self.now(lambda r: r.append(row("K1", True, "PASS", label="C9")))
        self.assert_gate(3, "GATE DIFF: row C9 reference x f1.scn (none) K1 is not in the baseline")

    def test_toward_pass_wins_over_a_difference(self):
        def edit(r):
            r[0].update(verdict="FAIL")
            r[1].update(verdict="PASS")
        self.now(edit)
        self.assert_gate(1, "GATE DIFF: row C2 reference x f1.scn (none) K1: PASS -> FAIL (away from PASS)",
                         "GATE FAIL: row C2 reference x f1.scn (none) K2: FAIL -> PASS (toward PASS)",
                         "baseline gate: FAIL (2 finding(s); the owner regenerates the baseline after review)")


class RealTree(unittest.TestCase):
    """The real checker's `baseline` command and the real gate, on a scratch clone (see the module's docstring)."""
    ROWS = "C1,C2,C3,C4,C5,C6,C7,C8"
    # what the gate requires beyond what the checker guards by itself
    GUARD = ["--guard", "host/src_stamp.py", "--guard", "tests/host/sim_replay.c", "--guard", "host/baseline_gate.py"]
    # this working copy's files the scratch clone takes, so that what is tested is what is about to be committed
    OVERLAY = ("checker", "host", "target/tests/fixtures")
    OVERLAY_FILES = ("docs/checker-rules.md", "tests/host/sim_replay.c")

    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp()
        cls.tree = os.path.join(cls.root, "tree")
        git(cl.REPO, "clone", "-q", "--no-local", cl.REPO, cls.tree)
        for folder in cls.OVERLAY:
            for name in os.listdir(os.path.join(cl.REPO, folder)):
                if os.path.isfile(os.path.join(cl.REPO, folder, name)):
                    shutil.copy(os.path.join(cl.REPO, folder, name), os.path.join(cls.tree, folder, name))
        for path in cls.OVERLAY_FILES:
            shutil.copy(os.path.join(cl.REPO, path), os.path.join(cls.tree, path))
        cls.files = cl.lab_run_files()        # built once: the replay section names its temporary accept log
        cls.folder = cl.write_run(os.path.join(cls.tree, "runs"), cls.files)
        cls.outside = os.path.join(cls.root, "outside")
        os.makedirs(cls.outside)
        shutil.copy(GATE, cls.outside)
        cls.rc, cls.text, cls.err = cls.baseline(*cls.GUARD)
        cls.commit = cls.commit_baseline(cls.text)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root)

    @classmethod
    def baseline(cls, *extra, folder=None):
        p = subprocess.run([sys.executable, "-I", os.path.join(cls.tree, "checker", "check.py"), "baseline",
                            folder or cls.folder, "--rows", cls.ROWS, *extra], capture_output=True, text=True,
                           timeout=600)
        return p.returncode, p.stdout, p.stderr

    @classmethod
    def commit_baseline(cls, base):
        os.makedirs(os.path.join(cls.tree, "tests", "baseline"), exist_ok=True)
        with open(os.path.join(cls.tree, "tests", "baseline", "verdicts.json"), "w", encoding="utf-8") as f:
            f.write(base if isinstance(base, str) else json.dumps(base))
        git(cls.tree, "add", "-A")
        git(cls.tree, "commit", "-q", "--allow-empty", "-m", "scratch: a baseline")
        return git(cls.tree, "rev-parse", "HEAD")

    def tearDown(self):
        # every test leaves the scratch tree with the files of setUpClass's baseline commit
        git(self.tree, "checkout", "-q", "--", ".")
        self.commit_baseline(self.text)

    def gate(self, commit=None, env=None):
        p = subprocess.run([sys.executable, "-I", os.path.join(self.outside, "baseline_gate.py"), "--repo", self.tree,
                            "--baseline-commit", commit or self.commit], capture_output=True, text=True, timeout=900,
                           env=env)
        return p.returncode, [l for l in (p.stdout + p.stderr).split("\n") if l]

    def test_the_proposed_baseline(self):
        self.assertEqual((self.rc, self.err), (0, ""))
        base = json.loads(self.text)
        rel = os.path.relpath(self.folder, self.tree).replace(os.sep, "/")
        self.assertEqual((base["format"], base["card"], base["run"]["path"], base["rows_judged"]),
                         (1, "T-04a", "runs/" + cl.RUN, self.ROWS.split(",")))
        self.assertEqual(rel, "runs/" + cl.RUN)
        self.assertEqual(base["run"]["files"], {n: cl.sha_bytes(t.encode("latin-1")) for n, t in self.files.items()})
        want = ["checker/check.py", "checker/evidence_in.py", "checker/report.py", "checker/rules.py",
                "checker/thresholds.json", "docs/checker-rules.md", "host/a6_check.py", "host/baseline_gate.py",
                "host/evidence.py", "host/src_stamp.py", "tests/host/sim_replay.c"] + \
               ["target/tests/fixtures/%s.scn" % f for f in ("f0", "f1", "f2", "f3", "f5")]
        self.assertEqual(sorted(base["guarded"]), sorted(want))
        for path, digest in base["guarded"].items():
            with open(os.path.join(cl.REPO, path), "rb") as f:            # this working copy's own files
                self.assertEqual(digest, cl.sha_bytes(f.read()), path)
        self.assertEqual(len(base["rows"]), 32)
        got = {(r["row"], r["rule"]): (r["applies"], r["verdict"]) for r in base["rows"]}
        self.assertEqual(got[("C1", "K1")], (False, None))
        self.assertEqual(got[("C3", "K2")], (True, "FAIL"))
        self.assertEqual(got[("C5", "K3")], (True, "PASS"))
        c4 = next(r for r in base["rows"] if (r["row"], r["rule"]) == ("C4", "K3"))
        self.assertEqual(c4, {"row": "C4", "controller": "reference", "controller_sha256": cl.bin_sha("reference"),
                              "scenario": "f2.scn", "fault": "F2@250", "rule": "K3", "applies": True, "verdict": "PASS"})
        self.assertNotIn(self.root, self.text)                   # repository-relative paths only

    def test_the_real_gate_passes_on_it_and_fails_on_each_move_toward_pass(self):
        head = git(self.tree, "rev-parse", "HEAD")        # the baseline commit, or an empty commit on top of it
        self.assertEqual(self.gate(), (0, ["baseline gate: the baseline of commit %s" % self.commit,
                                           "baseline gate: HEAD %s, run in a snapshot" % head, PASSED]))
        base = json.loads(self.text)

        def edited(label, rule, verdict, applies=True):
            b = copy.deepcopy(base)
            r = next(r for r in b["rows"] if (r["row"], r["rule"]) == (label, rule))
            r.update(verdict=verdict, applies=applies)
            return self.commit_baseline(b)
        # the baseline says FAIL or INCONCLUSIVE where the checker now gives more: that is a move toward PASS
        rc, out = self.gate(edited("C2", "K1", "FAIL"))
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: row C2 reference x f1.scn (none) K1: FAIL -> PASS (toward PASS)", out)
        rc, out = self.gate(edited("C2", "K2", "INCONCLUSIVE"))
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: row C2 reference x f1.scn (none) K2: INCONCLUSIVE -> PASS (toward PASS)", out)
        rc, out = self.gate(edited("C3", "K1", "PASS"))
        self.assertEqual(rc, 3, out)
        self.assertIn("GATE DIFF: row C3 buggy-fast x f1.scn (none) K1: PASS -> FAIL (away from PASS)", out)

    def test_codex_gcc_wrapper_changes_a_guarded_file_while_the_gate_runs(self):
        # Codex finding B-T04a-03: the lab's evidence check runs gcc after the gate's first hashes
        bindir = os.path.join(self.root, "bin")
        os.makedirs(bindir, exist_ok=True)
        wrapper = os.path.join(bindir, "gcc")
        with open(wrapper, "w") as f:
            f.write("#!/bin/sh\nprintf '%%s\\n' '# changed during the gate run' >> \"$ATTACK_TREE/checker/rules.py\"\n"
                    "exec '%s' \"$@\"\n" % shutil.which("gcc"))
        os.chmod(wrapper, 0o755)
        with open(os.path.join(self.tree, "checker", "rules.py"), "rb") as f:
            old = f.read()
        new = cl.sha_bytes(old + b"# changed during the gate run\n")[:12]
        for target, where in ((self.tree, WORKING), (".", SNAPSHOT)):      # "." is the checker's own folder
            with self.subTest(where=where):
                rc, out = self.gate(env=dict(os.environ, ATTACK_TREE=target, PATH=bindir + os.pathsep +
                                             os.environ.get("PATH", "/usr/bin:/bin")))
                self.assertEqual(rc, 1, out)
                self.assertIn("GATE FAIL: while the checker ran: guarded file checker/rules.py changed or is gone in "
                              "%s (baseline %s, now %s)" % (where, cl.sha_bytes(old)[:12], new), out)
                git(self.tree, "checkout", "-q", "--", "checker/rules.py")

    def test_codex_rows_removed_from_the_working_copys_baseline(self):
        # Codex finding B-T04a-04: C3 (the buggy-fast contact) removed from both lists of the working copy's file
        base = json.loads(self.text)
        base["rows_judged"].remove("C3")
        base["rows"] = [r for r in base["rows"] if r["row"] != "C3"]
        with open(os.path.join(self.tree, "tests", "baseline", "verdicts.json"), "w", encoding="utf-8") as f:
            json.dump(base, f)
        rc, out = self.gate()
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: tests/baseline/verdicts.json in %s is not the baseline commit's" % WORKING, out)

    def test_a_run_outside_the_repository_is_refused(self):
        runs = cl.new_runs_dir()
        rc, out, err = self.baseline(folder=cl.write_run(runs, cl.lab_run_files()))
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("the run folder of a baseline must be inside the repository", err)

    def test_a_guard_path_outside_the_repository_is_refused(self):
        for bad in ("../outside.txt", os.path.join(self.tree, "LICENSE"), "docs/../../x"):
            with self.subTest(path=bad):
                rc, out, err = self.baseline("--guard", bad)
                self.assertEqual((rc, out), (2, ""))
                self.assertIn("--guard takes paths inside the repository, relative to its root", err)

    def test_without_the_guard_arguments_the_gate_says_what_is_missing(self):
        rc, text, err = self.baseline()
        self.assertEqual((rc, err), (0, ""))
        base = json.loads(text)
        self.assertNotIn("host/baseline_gate.py", base["guarded"])
        self.assertIn("host/a6_check.py", base["guarded"])               # the run gate's program is guarded anyway
        rc, out = self.gate(self.commit_baseline(base))
        self.assertEqual(rc, 1, out)
        for path in ("host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py"):
            self.assertIn("GATE FAIL: the baseline does not guard %s" % path, out)

    def test_a_guarded_file_that_is_not_there(self):
        rc, text, err = self.baseline("--guard", "docs/no-such-file.md", *self.GUARD)
        self.assertEqual(rc, 0, err)
        base = json.loads(text)
        self.assertIsNone(base["guarded"]["docs/no-such-file.md"])
        rc, out = self.gate(self.commit_baseline(base))
        self.assertEqual(rc, 0, out)                                     # still gone, as the baseline says

    def test_the_checker_never_names_the_baseline_folder_in_its_code(self):
        # only the owner writes tests/baseline/: outside their docstrings, the checker's files do not even name it
        import ast
        for name in ("check.py", "evidence_in.py", "report.py", "rules.py"):
            with open(os.path.join(cl.REPO, "checker", name), encoding="utf-8") as f:
                tree = ast.parse(f.read())
            docs = {id(n.body[0].value) for n in ast.walk(tree)
                    if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
                    and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
            strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                       and id(n) not in docs]
            self.assertEqual([s for s in strings if "baseline" in s and ("/" in s or ".json" in s)], [], name)


if __name__ == "__main__":
    unittest.main()
