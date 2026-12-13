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
this repository's tests/baseline/ is never written.

T-12b (the swap to checker-v8; docs/evidence/T-12b/plan.md section 6, the `host/baseline_gate.py` row; R392 item 4):
the gate's grid is every judged row x K1-K8 and its required guards are every file of checker-v8's folder, so the
made-up baselines here have K6, K7 and K8 cells, the stub tree has the new checker files, and a record of an earlier
checker version lists K6, K7 and K8 as new beside K5. On the made-up rows K6, K7 and K8 do not apply, as checker-v8
says of every 1D section of a committed form (docs/checker-rules.md: K6 "Does not apply: a section of a committed
form", D3.5 (a); K7 "Otherwise it does not apply: 'no obstacle in this scenario' (every 1D row)", D2.3 (a); K8
"Applies: the fixture declares F8", D2.8 (a)). RealTree's made-up run gets the two manifest lines that rule out
checker-v8's doubt "wrote the control device" (see staged_policy below), so its K1-K5 cells are what they were."""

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
with open(os.path.join(stub, "stub-calls.txt"), "a") as f:          # T-03b: --previous runs the checker again
    f.write(os.path.relpath(sys.argv[2], here) + " " + " ".join(sys.argv[3:]) + "\\n")
action = os.path.join(stub, "stub-action.py")
if os.path.exists(action):
    exec(open(action).read())          # what a test makes happen while the checker runs
per = os.path.join(stub, "stub-output-%s.json" % os.path.relpath(sys.argv[2], here).replace(os.sep, "_"))
sys.stdout.write(open(per if os.path.exists(per) else os.path.join(stub, "stub-output.json")).read())
sys.exit(int(open(os.path.join(stub, "stub-rc.txt")).read()))
'''
TREE_FILES = {
    "checker/check.py": STUB, "checker/evidence_in.py": "# stub\n", "checker/rules.py": "# stub\n",
    "checker/report.py": "# stub\n", "checker/thresholds.json": "{}\n", "docs/checker-rules.md": "rules\n",
    "host/a6_check.py": "# the evidence check\n", "host/evidence.py": "# the parser\n", "host/src_stamp.py": "# stamp\n",
    "tests/host/sim_replay.c": "/* the replay driver */\n", "target/tests/fixtures/f1.scn": "name=f1\n",
    "target/include/lab_judge.h": "/* the I1 table */\n",   # T-03c R128 #1: a required guard
    # T-12b (plan section 6): the files checker-v8 adds to the checker folder, each a required guard
    "checker/compliance.py": "# stub\n", "checker/doubts.py": "# stub\n", "checker/gates.py": "# stub\n",
    "checker/geometry.py": "# stub\n", "checker/plant.py": "# stub\n", "checker/witness.py": "# stub\n",
    "checker/controllers.json": "{}\n", "checker/policies.json": "{}\n",
    "runs/lab-1/serial.log": "the serial log\n", "runs/lab-1/deploy-manifest.txt": "the manifest\n",
    "docs/notes.txt": "committed\n",
}
UNGUARDED = ("runs/", "docs/notes.txt")
RUN_FILES = ("serial.log", "deploy-manifest.txt")
# T-12b (plan section 6, R392 item 4): every file of checker-v8's folder, its ten Python files and its three lists
CHECKER_V8 = ("checker/check.py", "checker/compliance.py", "checker/doubts.py", "checker/evidence_in.py",
              "checker/gates.py", "checker/geometry.py", "checker/plant.py", "checker/report.py", "checker/rules.py",
              "checker/witness.py", "checker/controllers.json", "checker/policies.json", "checker/thresholds.json")
REQUIRED = CHECKER_V8 + ("docs/checker-rules.md", "host/a6_check.py", "host/evidence.py",
                         "host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py",
                         "target/include/lab_judge.h")   # T-03c R128 #1
RULES = ("K1", "K2", "K3", "K4", "K5", "K6", "K7", "K8")   # the gate's grid from T-12b on
V1_RULES = RULES[:4]                                       # what a checker-v1 record has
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
    # T-03b (R88): checker-v2's grid has K5 too; it applies to neither made-up row
    # T-12b (plan section 6): checker-v8's grid has K6, K7 and K8 too; none applies to a made-up row, a 1D section of
    # a committed form on f1.scn, which has no obstacle and declares no F8 (docs/checker-rules.md, K6 "Applies", K7's
    # first bullet, K8 "Applies"; RealTree shows the real checker giving exactly that on such rows)
    return [row("K1", True, "PASS"), row("K2", True, "FAIL"), row("K3", False, None), row("K4", True, "INCONCLUSIVE"),
            row("K5", False, None), row("K6", False, None), row("K7", False, None), row("K8", False, None),
            row("K1", True, "FAIL", "C3", "buggy-fast"), row("K2", True, "FAIL", "C3", "buggy-fast"),
            row("K3", False, None, "C3", "buggy-fast"), row("K4", True, "PASS", "C3", "buggy-fast"),
            row("K5", False, None, "C3", "buggy-fast"), row("K6", False, None, "C3", "buggy-fast"),
            row("K7", False, None, "C3", "buggy-fast"), row("K8", False, None, "C3", "buggy-fast")]


class GateCase(unittest.TestCase):
    """A scratch tree with a stub checker and an owner's baseline (the set-up and helpers Gate and Previous share)."""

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

class Gate(GateCase):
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

    def test_a_file_in_a_run_subfolder(self):
        # T-03b R101 (F-M3-2): every file below the run folder is a file of the run (a ktrace/*.kev too): listed, it is
        # hashed before and after the checker; changed, or added without being listed, the gate fails
        self.write("runs/lab-1/ktrace/C6.kev", "trace bytes\n")
        base = copy.deepcopy(self.base)
        base["run"]["files"]["ktrace/C6.kev"] = sha("trace bytes\n")
        self.commit = self.commit_baseline(base)
        self.set_checker(base)
        self.assert_gate(0, PASSED)
        self.write("runs/lab-1/ktrace/C6.kev", "trace bytes, changed\n")
        self.assert_gate(1, "GATE FAIL: run file ktrace/C6.kev changed or is gone in the working copy (baseline %s, now "
                            "%s)" % (sha("trace bytes\n")[:12], sha("trace bytes, changed\n")[:12]))
        self.write("runs/lab-1/ktrace/C6.kev", "trace bytes\n")
        self.write("runs/lab-1/ktrace/C7.kev", "another trace\n")
        self.assert_gate(1, "GATE FAIL: run file ktrace/C7.kev in the working copy is not in the baseline")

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
        # R63 (B-T04a-04): every judged row x K1-K8 (T-03b, R88: K5 added; T-12b, plan section 6: K6, K7, K8 added),
        # once each, and nothing else, before the checker is run
        def without(label, rule):
            return lambda b: b.update(rows=[r for r in b["rows"] if (r["row"], r["rule"]) != (label, rule)])
        cases = [
            ("a cell missing", without("C3", "K2"),
             ["the baseline has 0 rows for C3 K2 (its grid is every judged row x K1-K8, once each)"]),
            ("a cell twice", lambda b: b["rows"].append(row("K1", True, "PASS", controller="reference2")),
             ["the baseline has 2 rows for C2 K1 (its grid is every judged row x K1-K8, once each)"]),
            ("a row not judged", lambda b: b["rows"].append(row("K1", True, "PASS", label="C9")),
             ["the baseline's row C9 K1 is outside its grid (rows_judged x K1-K8)"]),
            ("a ninth rule", lambda b: b["rows"].append(row("K9", True, "PASS")),     # T-12b: K6-K8 are in the grid now
             ["the baseline's row C2 K9 is outside its grid (rows_judged x K1-K8)"]),
            # T-12b: each rule the grid gained is required of every judged row (a K1-K5 baseline, checker-v7's form)
            ("a checker-v7 baseline, K1-K5 only", lambda b: b.update(rows=[r for r in b["rows"]
                                                                          if r["rule"] not in ("K6", "K7", "K8")]),
             ["the baseline has 0 rows for %s %s (its grid is every judged row x K1-K8, once each)" % (l, k)
              for l in ("C2", "C3") for k in ("K6", "K7", "K8")]),
            ("a judged row without its rows", lambda b: b["rows_judged"].append("C4"),
             ["the baseline has 0 rows for C4 %s (its grid is every judged row x K1-K8, once each)" % k
              for k in RULES]),
            ("rows_judged names a row twice", lambda b: b["rows_judged"].append("C2"),
             ["the baseline's rows_judged is empty or names a row twice"]),
            ("rows_judged empty", lambda b: b.update(rows_judged=[]),
             ["the baseline's rows_judged is empty or names a row twice"] +
             ["the baseline's row %s %s is outside its grid (rows_judged x K1-K8)" % (l, k)
              for l in ("C2", "C3") for k in RULES]),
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


BASELINE = "tests/baseline/verdicts.json"
MATRIX = "docs/evidence/T-x/verdicts/lab-1/matrix.json"
MATRIX_RUN = "docs/evidence/T-x/runs/lab-1/"


def matrix_of(base, run="lab-1"):
    """A checker matrix.json (report.matrix's shape) holding the cells of `base`'s rows."""
    by = {}
    for r in base["rows"]:
        e = by.setdefault(r["row"], {k: r[k] for k in ("row", "controller", "controller_sha256", "scenario", "fault")})
        e.setdefault("rules", {})[r["rule"]] = {"applies": r["applies"], "verdict": r["verdict"]}
    return {"format": 1, "run": run, "rows": [by[l] for l in base["rows_judged"]], "not_judged": [],
            "timing": "in emulation, under these assumptions", "thresholds_sha256": C,
            "checker_sha256": {"checker/rules.py": sha("# the v1 rules\n")},
            "evidence": {"serial_log_sha256": sha(TREE_FILES["runs/lab-1/serial.log"]),
                         "manifest_sha256": sha(TREE_FILES["runs/lab-1/deploy-manifest.txt"]), "run_gate": []}}


class Previous(GateCase):
    """T-03b (R88, R100 Q-M3-5): --previous COMMIT:PATH, a verdict record of an earlier checker version (a baseline, or
    a checker matrix.json), read from its commit and compared cell by cell, by the gate's own comparison, with what
    HEAD's checker gives now on that record's run. A rule the record does not have is listed, not compared."""

    def setUp(self):
        super().setUp()
        self.v1 = copy.deepcopy(self.base)                    # what checker-v1 gave: K1-K4, its own rules file
        self.v1["rows"] = [r for r in self.v1["rows"] if r["rule"] in V1_RULES]   # (T-12b: without K6-K8 as well as K5)
        self.v1["guarded"]["checker/rules.py"] = sha("# the v1 rules\n")
        for n in RUN_FILES:                                   # the matrix's run, where the lab keeps runs
            self.write(MATRIX_RUN + n, TREE_FILES["runs/lab-1/" + n])
        self.prev = self.previous(self.v1, matrix_of(self.v1))
        self.spec_b, self.spec_m = self.prev + ":" + BASELINE, self.prev + ":" + MATRIX

    def previous(self, v1, matrix):
        """Commit the earlier records, then the v2 baseline again on top (it stays HEAD's and the named commit's)."""
        self.write(MATRIX, matrix if isinstance(matrix, str) else json.dumps(matrix))
        prev = self.commit_baseline(v1)
        self.commit = self.commit_baseline(self.base)
        return prev

    def calls(self):
        with open(os.path.join(self.stub, "stub-calls.txt")) as f:
            return f.read().split("\n")[:-1]

    def test_both_kinds_of_record_equal(self):
        changed = "guarded file checker/rules.py changed since that record (%s, now %s)" % (
            sha("# the v1 rules\n")[:12], sha("# stub\n")[:12])
        out = self.assert_gate(0, args=("--previous", self.spec_b, "--previous", self.spec_m))
        # T-12b (plan section 6): a K1-K4 record lacks K6, K7 and K8 as it lacks K5; each is listed, in rule order
        new = ["rule %s is new (2 cells, not compared)" % k for k in ("K5", "K6", "K7", "K8")]
        self.assertEqual(out[2:], [
            "baseline gate: previous %s: 8 of 8 cells equal" % self.spec_b] + [
            "baseline gate: previous %s: %s" % (self.spec_b, n) for n in new] + [
            "baseline gate: previous %s: %s" % (self.spec_b, changed),
            "baseline gate: previous %s: its run is %s" % (self.spec_m, MATRIX_RUN[:-1]),
            "baseline gate: previous %s: 8 of 8 cells equal" % self.spec_m] + [
            "baseline gate: previous %s: %s" % (self.spec_m, n) for n in new] + [
            "baseline gate: previous %s: %s" % (self.spec_m, changed), PASSED])
        # the checker ran three times, on the snapshot: the baseline's run, then each record's run
        self.assertEqual(self.calls(), ["runs/lab-1 --rows C2,C3", "runs/lab-1 --rows C2,C3",
                                        MATRIX_RUN[:-1] + " --rows C2,C3"])

    def test_cells_that_moved(self):
        for kind, spec in (("baseline", BASELINE), ("matrix", MATRIX)):
            with self.subTest(record=kind):
                v1 = copy.deepcopy(self.v1)
                v1["rows"][1].update(verdict="PASS")            # C2 K2: the record said PASS, the checker says FAIL
                v1["rows"][7].update(verdict="FAIL")            # C3 K4: the record said FAIL, the checker says PASS
                prev = self.previous(v1 if kind == "baseline" else self.v1, matrix_of(v1))
                self.assert_gate(1, "GATE DIFF: previous %s:%s: row C2 reference x f1.scn (none) K2: PASS -> FAIL "
                                    "(away from PASS)" % (prev, spec),
                                 "GATE FAIL: previous %s:%s: row C3 buggy-fast x f1.scn (none) K4: FAIL -> PASS "
                                 "(toward PASS)" % (prev, spec), args=("--previous", "%s:%s" % (prev, spec)))
                v1["rows"][7].update(verdict="PASS")
                prev = self.previous(v1 if kind == "baseline" else self.v1, matrix_of(v1))
                self.assert_gate(3, "baseline gate: DIFFERS (1 difference(s), none toward PASS)",
                                 args=("--previous", "%s:%s" % (prev, spec)))

    def test_a_cell_gone_or_its_applies_changed(self):
        v1 = copy.deepcopy(self.v1)
        for r in v1["rows"][:4]:
            r.update(scenario="f9.scn")                          # C2's cells, recorded on another fixture
        v1["rows"][6].update(applies=True, verdict="PASS")      # C3 K3 applied then
        prev = self.previous(v1, matrix_of(self.v1))
        spec = prev + ":" + BASELINE
        self.assert_gate(1, "GATE FAIL: previous %s: row C2 reference x f9.scn (none) K1 is gone or renamed" % spec,
                         "GATE FAIL: previous %s: row C3 buggy-fast x f1.scn (none) K3: applies was True, now False"
                         % spec, args=("--previous", spec))

    def test_the_record_is_read_from_its_commit(self):
        v1 = copy.deepcopy(self.v1)
        v1["rows"][0].update(verdict="FAIL")
        self.write(MATRIX, json.dumps(matrix_of(v1)))                 # edited in the working copy only
        self.assert_gate(0, "baseline gate: previous %s: 8 of 8 cells equal" % self.spec_m,
                         args=("--previous", self.spec_m))

    def test_a_matrix_is_bound_to_its_run_folder(self):
        cases = [
            ("serial.log of another run", dict(matrix_of(self.v1), evidence=dict(
                matrix_of(self.v1)["evidence"], serial_log_sha256=C)),
             "%sserial.log does not hash to the record's in HEAD's snapshot (record %s, now %s)" % (
                 MATRIX_RUN, C[:12], sha(TREE_FILES["runs/lab-1/serial.log"])[:12])),
            ("no such run", matrix_of(self.v1, run="lab-2"),
             "no single run folder docs/evidence/*/runs/lab-2 in HEAD's snapshot (0 found)"),
            ("not a run name", matrix_of(self.v1, run="../lab-1"),
             "is not a verdict record (a baseline, or a checker matrix.json)"),
        ]
        for name, matrix, want in cases:
            with self.subTest(case=name):
                prev = self.previous(self.v1, matrix)
                self.assert_gate(1, "GATE FAIL: previous %s:%s: %s" % (prev, MATRIX, want),
                                 args=("--previous", prev + ":" + MATRIX))
                self.assertFalse(self.checker_was_run())
        for n in RUN_FILES:
            self.write("docs/evidence/T-y/runs/lab-1/" + n, TREE_FILES["runs/lab-1/" + n])
        prev = self.previous(self.v1, matrix_of(self.v1))
        self.assert_gate(1, "GATE FAIL: previous %s:%s: no single run folder docs/evidence/*/runs/lab-1 in HEAD's "
                            "snapshot (2 found)" % (prev, MATRIX), args=("--previous", prev + ":" + MATRIX))

    def test_r122_the_whole_run_folder_is_the_records_commits(self):
        """T-03c, R122 (Codex C1): a matrix record's run folder must be byte-identical to that folder in the record's
        own commit, every file and subfolder included; a changed, added or missing file is a finding (exit 1). Before,
        only serial.log and deploy-manifest.txt were checked, and a changed result.txt passed."""
        self.write(MATRIX_RUN + "result.txt", "status=COMPLETE\n")
        self.write(MATRIX_RUN + "ktrace/C6.kev", "kev\n")
        prev = self.previous(self.v1, matrix_of(self.v1))
        spec, c12 = prev + ":" + MATRIX, prev[:12]
        self.assert_gate(0, "baseline gate: previous %s: 8 of 8 cells equal" % spec, args=("--previous", spec))
        run = MATRIX_RUN[:-1]
        cases = [
            ("result.txt", "status=FAILED\n", "run file %s/result.txt changed since the record's commit %s in the "
                                               "working copy (then %s, now %s)" % (run, c12, sha("status=COMPLETE\n")[:12],
                                                                                   sha("status=FAILED\n")[:12])),
            ("ktrace/C6.kev", "kev\x00\n", "run file %s/ktrace/C6.kev changed since the record's commit %s in the "
                                           "working copy (then %s, now %s)" % (run, c12, sha("kev\n")[:12],
                                                                               sha("kev\x00\n")[:12])),
            ("env.txt", "added\n", "run file %s/env.txt in the working copy is not in the record's commit %s" % (run,
                                                                                                           c12)),
        ]
        for name, text, want in cases:
            with self.subTest(file=name):
                old = self.read(MATRIX_RUN + name) if os.path.exists(os.path.join(self.tree, MATRIX_RUN + name)) \
                    else None
                self.write(MATRIX_RUN + name, text)
                self.assert_gate(1, "GATE FAIL: previous %s: %s" % (spec, want), args=("--previous", spec))
                if old is None:
                    os.remove(os.path.join(self.tree, MATRIX_RUN + name))
                else:
                    self.write(MATRIX_RUN + name, old)
        os.remove(os.path.join(self.tree, MATRIX_RUN + "result.txt"))
        self.assert_gate(1, "GATE FAIL: previous %s: run file %s/result.txt of the record's commit %s is gone in the "
                            "working copy" % (spec, run, c12), args=("--previous", spec))
        # changed in a later commit: HEAD's snapshot differs from the record's commit too
        self.write(MATRIX_RUN + "result.txt", "status=FAILED\n")
        self.commit = self.commit_baseline(self.base)
        self.assert_gate(1, "GATE FAIL: previous %s: run file %s/result.txt changed since the record's commit %s in "
                            "HEAD's snapshot (then %s, now %s)" % (spec, run, c12, sha("status=COMPLETE\n")[:12],
                                                                  sha("status=FAILED\n")[:12]),
                         args=("--previous", spec))

    def test_the_records_run_files(self):
        self.write("runs/lab-1/serial.log", "edited\n")                 # the baseline record's run, working copy only
        spec = self.spec_b
        rc, out = self.gate("--previous", spec)
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: previous %s: run file serial.log changed or is gone in the working copy (record %s, "
                      "now %s)" % (spec, sha(TREE_FILES["runs/lab-1/serial.log"])[:12], sha("edited\n")[:12]), out)
        self.write("runs/lab-1/serial.log", TREE_FILES["runs/lab-1/serial.log"])
        self.write(MATRIX_RUN + "serial.log", "edited\n")
        self.assert_gate(1, "GATE FAIL: previous %s: %sserial.log does not hash to the record's in the working copy "
                            "(record %s, now %s)" % (self.spec_m, MATRIX_RUN, sha(TREE_FILES["runs/lab-1/serial.log"])
                                                     [:12], sha("edited\n")[:12]), args=("--previous", self.spec_m))
        self.assertFalse(self.checker_was_run())

    def test_a_records_run_file_changed_while_the_checker_runs(self):
        self.during_the_run("open(os.path.join(os.environ['ATTACK_TREE'], %r), 'a').write('x\\n')\n"
                            % (MATRIX_RUN + "serial.log"))
        rc, out = self.gate("--previous", self.spec_m)
        self.assertEqual(rc, 1, out)
        self.assertTrue(any(l.startswith("GATE FAIL: while the checker ran: previous %s: %sserial.log does not hash"
                                         % (self.spec_m, MATRIX_RUN)) for l in out), out)

    def test_the_checker_gives_no_usable_result_on_the_records_run(self):
        with open(os.path.join(self.stub, "stub-output-%s.json" % MATRIX_RUN[:-1].replace("/", "_")), "w") as f:
            f.write("not json")
        self.assert_gate(1, "GATE FAIL: previous %s: the snapshot's checker gave no usable result for its run"
                         % self.spec_m, args=("--previous", self.spec_m))

    def test_specs_and_records_that_are_refused(self):
        first = git(self.tree, "rev-list", "--max-parents=0", "HEAD")
        cases = [
            ("no colon", self.prev, "GATE FAIL: --previous takes COMMIT:PATH (a commit hash, and the repository path of a "
                                    "committed verdict record: %s or a .../matrix.json), not %r" % (BASELINE, self.prev)),
            ("not a hash", "HEAD:" + BASELINE, None), ("a path outside", self.prev + ":../x/matrix.json", None),
            ("not a record's path", self.prev + ":docs/notes.txt", None),
            ("no such file at the commit", self.prev + ":docs/evidence/T-x/verdicts/lab-9/matrix.json",
             "GATE FAIL: previous %s:docs/evidence/T-x/verdicts/lab-9/matrix.json: commit %s has no such file" % (
                 self.prev, self.prev[:12])),
            ("a commit without a baseline", first + ":" + BASELINE,
             "GATE FAIL: previous %s:%s: commit %s has no such file" % (first, BASELINE, first[:12])),
        ]
        for name, spec, want in cases:
            with self.subTest(case=name):
                rc, out = self.gate("--previous", spec)
                self.assertEqual(rc, 1, out)
                self.assertIn(want or "GATE FAIL: --previous takes COMMIT:PATH (a commit hash, and the repository path "
                                      "of a committed verdict record: %s or a .../matrix.json), not %r" % (BASELINE, spec),
                              out)
                self.assertFalse(self.checker_was_run())

    def test_records_that_are_not_whole(self):
        def without(rows, label, rule):
            return [r for r in rows if (r["row"], r["rule"]) != (label, rule)]
        cases = [
            ("not JSON", self.v1, "not json", MATRIX, "is not strict JSON"),
            ("a cell missing", dict(self.v1, rows=without(self.v1["rows"], "C3", "K2")), None, BASELINE,
             "its grid is not whole: the baseline has 0 rows for C3 K2 (its grid is every judged row x K1-K4, once "
             "each)"),
            ("rules that are not K1-Kn", dict(self.v1, rows=[r for r in self.v1["rows"] if r["rule"] != "K2"]), None,
             BASELINE, "its rules K1 K3 K4 are not K1 to Kn"),
            ("a verdict word that is not one", dict(self.v1, rows=[dict(r, verdict="MAYBE") if i == 0 else r
                                                                 for i, r in enumerate(self.v1["rows"])]), None,
             BASELINE, "is not a verdict record (a baseline, or a checker matrix.json)"),
        ]
        for name, v1, matrix, path, want in cases:
            with self.subTest(case=name):
                prev = self.previous(v1, matrix if matrix is not None else matrix_of(self.v1))
                self.assert_gate(1, "GATE FAIL: previous %s:%s: %s" % (prev, path, want),
                                 args=("--previous", "%s:%s" % (prev, path)))
                self.assertFalse(self.checker_was_run())

    def test_a_records_run_files_below_a_subfolder(self):
        # T-03b R101 (F-M3-2): a baseline record's run is every file below its folder, as the baseline's own run is
        self.write("runs/lab-1/ktrace/C6.kev", "trace bytes\n")                 # in the working copy only
        rc, out = self.gate("--previous", self.spec_b)
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: previous %s: run file ktrace/C6.kev in the working copy is not in the record"
                      % self.spec_b, out)
        self.assertIn("GATE FAIL: run file ktrace/C6.kev in the working copy is not in the baseline", out)

    def test_k5_cells_are_listed_and_never_compared(self):
        # T-12b (plan section 6): so are the K6, K7 and K8 cells, which a K1-K4 record lacks too
        for r in self.base["rows"]:
            if r["rule"] not in V1_RULES:
                r.update(applies=True, verdict="PASS")
        self.commit = self.commit_baseline(self.base)
        self.set_checker(self.base)
        out = self.assert_gate(0, "baseline gate: previous %s: 8 of 8 cells equal" % self.spec_b,
                               *("baseline gate: previous %s: rule %s is new (2 cells, not compared)" % (self.spec_b, k)
                                 for k in ("K5", "K6", "K7", "K8")), PASSED, args=("--previous", self.spec_b))
        self.assertEqual(len([l for l in out if " is new (" in l]), 4, out)

    def test_a_k1_to_k5_record_lists_k6_k7_k8_only(self):
        # T-12b (plan section 6): a record of checker-v2 to checker-v7 has K1-K5. Its K5 cells are compared like its
        # others, and K6, K7 and K8 are the rules listed as new; a K5 cell of the record that moved is a finding
        v7 = copy.deepcopy(self.base)
        v7["rows"] = [r for r in v7["rows"] if r["rule"] in RULES[:5]]
        prev = self.previous(v7, matrix_of(v7))
        for path in (BASELINE, MATRIX):
            with self.subTest(record=path):
                spec = "%s:%s" % (prev, path)
                out = self.assert_gate(0, "baseline gate: previous %s: 10 of 10 cells equal" % spec, PASSED,
                                       args=("--previous", spec))
                self.assertEqual([l for l in out if " is new (" in l], [
                    "baseline gate: previous %s: rule %s is new (2 cells, not compared)" % (spec, k)
                    for k in ("K6", "K7", "K8")], out)
        v7["rows"][4].update(applies=True, verdict="FAIL")         # C2 K5: the record said FAIL, now "does not apply"
        prev = self.previous(v7, matrix_of(self.v1))
        spec = prev + ":" + BASELINE
        self.assert_gate(1, "GATE FAIL: previous %s: row C2 reference x f1.scn (none) K5: applies was True, now False"
                         % spec, "baseline gate: previous %s: 9 of 10 cells equal" % spec, args=("--previous", spec))


ENFORCING = "sec" "ure"   # mkqnximage's enforcing --secpol mode, spelled in parts (as checker/doubts.py does)


def staged_policy(files):
    """The made-up run's files with the two manifest lines that rule out checker-v8's doubt "wrote the control device"
    (docs/checker-rules.md, "The doubts": D5.1 (a)'s table and "In detail", R394 item 9): one staged lab policy of
    checker/policies.json's list and the image's enforcing --secpol mode. checker_lab.lab_run_files()'s manifest has
    neither, as no run before T-12b needed them; with that doubt open D5.2 (a) turns every PASS of the run
    INCONCLUSIVE (tests/host/test_checker_report.py shows it on the files as they come), and the gate's moves toward
    PASS could not be shown on a real PASS cell. The manifest's sha256 in deploy-manifest.sha256 and env.txt moves
    with the text, so the run gate still accepts the run."""
    files = dict(files)
    with open(os.path.join(cl.REPO, "checker", "policies.json"), encoding="utf-8") as f:
        blob = sorted(p["blob"] for p in json.load(f)["policies"])[0]
    old = files["deploy-manifest.txt"]
    new = old + "stage_blob %s target/secpol/lab-policy.txt stage/policy.txt ok\nmkqnximage_cmd=mkqnximage " \
                "--secpol=%s\n" % (blob, ENFORCING)
    old_sha, new_sha = (hashlib.sha256(t.encode("latin-1")).hexdigest() for t in (old, new))
    files["deploy-manifest.txt"] = new
    for name in ("deploy-manifest.sha256", "env.txt"):
        assert files[name].count(old_sha) == 1, name
        files[name] = files[name].replace(old_sha, new_sha)
    return files


class RealTree(unittest.TestCase):
    """The real checker's `baseline` command and the real gate, on a scratch clone (see the module's docstring)."""
    ROWS = "C1,C2,C3,C4,C5,C6,C7,C8"
    # what the gate requires beyond what the checker guards by itself
    # T-03c R128 #1: the gate requires the baseline to guard target/include/lab_judge.h (a6 reads I1's table from it);
    # the checker may not name target/include itself (test_checker_independence), so the owner's command passes it
    GUARD = ["--guard", "host/src_stamp.py", "--guard", "tests/host/sim_replay.c", "--guard", "host/baseline_gate.py",
             "--guard", "target/include/lab_judge.h"]
    # this working copy's files the scratch clone takes, so that what is tested is what is about to be committed
    OVERLAY = ("checker", "host", "target/tests/fixtures")
    OVERLAY_FILES = ("docs/checker-rules.md", "tests/host/sim_replay.c", "target/include/lab_judge.h")   # T-03c R128 #1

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
        # built once: the replay section names its temporary accept log (T-12b: with a listed policy staged, so that
        # checker-v8 rules its doubt "wrote the control device" out and gives the run's PASS cells)
        cls.files = staged_policy(cl.lab_run_files())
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
    def baseline(cls, *extra, folder=None, rows=None):
        p = subprocess.run([sys.executable, "-I", os.path.join(cls.tree, "checker", "check.py"), "baseline",
                            folder or cls.folder, "--rows", rows or cls.ROWS, *extra], capture_output=True, text=True,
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

    def gate(self, commit=None, *extra, env=None):
        p = subprocess.run([sys.executable, "-I", os.path.join(self.outside, "baseline_gate.py"), "--repo", self.tree,
                            "--baseline-commit", commit or self.commit, *extra], capture_output=True, text=True,
                           timeout=900, env=env)
        return p.returncode, [l for l in (p.stdout + p.stderr).split("\n") if l]

    def put_card(self, content, link_to=None):
        path = os.path.join(self.tree, "locks", "card")
        if os.path.lexists(path):
            os.remove(path)
        if link_to is not None:
            os.symlink(link_to, path)
        elif content is not None:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(content)

    def keep_card(self):
        with open(os.path.join(self.tree, "locks", "card"), encoding="utf-8", newline="") as f:
            self.addCleanup(self.put_card, f.read())

    def test_r132_the_card_is_the_trees_locks_card(self):
        # T-03c R132 #4: a made-up card id in the scratch tree's locks/card, which no constant in the checker can match
        self.keep_card()
        for content, want in (("T-99z\n", "T-99z"), ("T-99z", "T-99z"), ("T-98\n", "T-98")):   # T-98: the T-02 form
            with self.subTest(content=content):
                self.put_card(content)
                rc, text, err = self.baseline(*self.GUARD)
                self.assertEqual((rc, err), (0, ""))
                self.assertEqual(json.loads(text)["card"], want)

    def test_r132_a_missing_or_malformed_card_lock_refuses(self):
        # T-03c R132 #4: refused before any row is judged; exit 2, nothing on stdout, the reason names locks/card
        self.keep_card()
        other = os.path.join(self.root, "card-elsewhere")
        with open(other, "w", encoding="ascii") as f:
            f.write("T-03c\n")
        # (T-03 is a well-formed id, as the Makefile's form takes cards like T-02: not among these)
        cases = [(c, None) for c in ("", "\n", "T-3c\n", "T-003c\n", "t-03c\n", " T-03c\n", "T-03c \n", "T-03cc\n",
                                     "T-03c\r\n", "T-03c\n\n", "T-03c\nT-04a\n", "T-0\u00b33c\n")]
        cases += [(None, None), (None, other)]      # no locks/card; locks/card a link to a well-formed file
        for content, link in cases:
            with self.subTest(content=content, link=link):
                self.put_card(content, link)
                rc, text, err = self.baseline(*self.GUARD)
                self.assertEqual((rc, text), (2, ""))
                self.assertIn("the record's card comes from locks/card (R132 #4)", err)

    def test_the_proposed_baseline(self):
        self.assertEqual((self.rc, self.err), (0, ""))
        base = json.loads(self.text)
        rel = os.path.relpath(self.folder, self.tree).replace(os.sep, "/")
        with open(os.path.join(self.tree, "locks", "card"), encoding="ascii") as f:
            card = f.read().rstrip("\n")
        # (T-03c R132 #4, the stated reason for the changed expectation: the card is the tree's locks/card, no longer
        # checker-v2's constant "T-03b")
        self.assertEqual((base["format"], base["card"], base["run"]["path"], base["rows_judged"]),
                         (1, card, "runs/" + cl.RUN, self.ROWS.split(",")))
        self.assertEqual(rel, "runs/" + cl.RUN)
        self.assertEqual(base["run"]["files"], {n: cl.sha_bytes(t.encode("latin-1")) for n, t in self.files.items()})
        # T-12b (plan section 6): the guarded files are checker-v8's, that is every Python file and every list of
        # this working copy's checker folder, which is also what the gate requires (CHECKER_V8)
        with_v8 = sorted("checker/" + n for n in os.listdir(os.path.join(cl.REPO, "checker"))
                         if n.endswith((".py", ".json")))
        self.assertEqual(with_v8, sorted(CHECKER_V8))
        want = with_v8 + ["docs/checker-rules.md", "host/a6_check.py", "host/baseline_gate.py",
                          "host/evidence.py", "host/src_stamp.py", "tests/host/sim_replay.c",
                          "target/include/lab_judge.h"] + \
            ["target/tests/fixtures/%s.scn" % f for f in ("f0", "f1", "f2", "f3", "f5")]   # (T-03c R128 #1 guard)
        self.assertEqual(sorted(base["guarded"]), sorted(want))
        self.assertEqual([p for p in REQUIRED if p not in base["guarded"]], [])
        for path, digest in base["guarded"].items():
            with open(os.path.join(cl.REPO, path), "rb") as f:            # this working copy's own files
                self.assertEqual(digest, cl.sha_bytes(f.read()), path)
        self.assertEqual(len(base["rows"]), 64)                  # T-03b (R88): K5; T-12b: 8 rows x K1-K8
        self.assertEqual([(r["row"], r["rule"]) for r in base["rows"]],
                         [(l, k) for l in self.ROWS.split(",") for k in RULES])
        self.assertEqual({(r["applies"], r["verdict"]) for r in base["rows"] if r["rule"] == "K5"}, {(False, None)})
        # T-12b: K6, K7 and K8 apply to none of C1-C8, 1D sections of a committed form whose fixtures have no
        # obstacle and declare no F8 (docs/checker-rules.md: K6 "Does not apply: a section of a committed form", D3.5
        # (a); K7 "no obstacle in this scenario (every 1D row)", D2.3 (a); K8 "Applies: the fixture declares F8")
        for rule in ("K6", "K7", "K8"):
            self.assertEqual({(r["applies"], r["verdict"]) for r in base["rows"] if r["rule"] == rule},
                             {(False, None)}, rule)
        got = {(r["row"], r["rule"]): (r["applies"], r["verdict"]) for r in base["rows"]}
        # the K1-K5 cells are what checker-v7 gave on this made-up run (tests/host/test_checker_report.py's EXPECTED)
        words = {"C1": "---P", "C2": "PP-P", "C3": "FF-P", "C4": "PPPP", "C5": "PPPP", "C6": "PP-P", "C7": "FF-P",
                 "C8": "PP-P"}
        cell = {"P": (True, "PASS"), "F": (True, "FAIL"), "-": (False, None)}
        self.assertEqual({(l, k): got[(l, k)] for l in words for k in V1_RULES},
                         {(l, k): cell[w] for l in words for k, w in zip(V1_RULES, words[l])})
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

    def test_previous_records_of_an_earlier_checker(self):
        # T-03b (R100 Q-M3-5): the owner's step, end to end on a scratch clone: a K1-K4 baseline and a K1-K4 matrix of
        # the same run, as checker-v1 wrote them, both compared by the real gate with the real checker
        base = json.loads(self.text)
        v1 = dict(base, rows=[r for r in base["rows"] if r["rule"] in V1_RULES])   # (T-12b: without K6-K8 too)
        out = os.path.join(self.root, "matrix-out")
        p = subprocess.run([sys.executable, "-I", os.path.join(self.tree, "checker", "check.py"), "matrix", self.folder,
                            "--rows", self.ROWS, "--out", out], capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr)
        with open(os.path.join(out, "matrix.json"), encoding="utf-8") as f:
            matrix = json.load(f)
        self.assertEqual(sorted(matrix["rows"][0]["rules"]), sorted(RULES))
        for r in matrix["rows"]:
            for rule in RULES[4:]:
                del r["rules"][rule]
        record = "docs/evidence/T-x/verdicts/%s/matrix.json" % cl.RUN
        os.makedirs(os.path.dirname(os.path.join(self.tree, record)))
        with open(os.path.join(self.tree, record), "w", encoding="utf-8") as f:
            json.dump(matrix, f)
        shutil.copytree(self.folder, os.path.join(self.tree, "docs", "evidence", "T-x", "runs", cl.RUN))
        prev = self.commit_baseline(v1)
        main = self.commit_baseline(self.text)
        rc, got = self.gate(main, "--previous", prev + ":tests/baseline/verdicts.json", "--previous", prev + ":" + record)
        self.assertEqual(rc, 0, got)
        for spec in (prev + ":tests/baseline/verdicts.json", prev + ":" + record):
            self.assertIn("baseline gate: previous %s: 32 of 32 cells equal" % spec, got)
            # T-12b (plan section 6): K6, K7 and K8 are new to a K1-K4 record, as K5 is
            self.assertEqual([l for l in got if l.startswith("baseline gate: previous %s: rule " % spec)], [
                "baseline gate: previous %s: rule %s is new (8 cells, not compared)" % (spec, k)
                for k in ("K5", "K6", "K7", "K8")], got)
        self.assertEqual(got[-1], PASSED)
        # one cell of the earlier record moved toward PASS: the gate fails
        v1["rows"] = [dict(r, verdict="FAIL") if (r["row"], r["rule"]) == ("C2", "K1") else r for r in v1["rows"]]
        prev = self.commit_baseline(v1)
        main = self.commit_baseline(self.text)
        rc, got = self.gate(main, "--previous", prev + ":tests/baseline/verdicts.json")
        self.assertEqual(rc, 1, got)
        self.assertIn("GATE FAIL: previous %s:tests/baseline/verdicts.json: row C2 reference x f1.scn (none) K1: FAIL -> "
                      "PASS (toward PASS)" % prev, got)

    def test_a_file_in_a_run_subfolder_is_hashed_and_guarded(self):
        # T-03b R101 (F-M3-2), on the committed enforcing run: its ktrace/C6.kev and C7.kev are files of the run; the
        # real checker's baseline lists them with their hashes, and the real gate catches a changed .kev file (before
        # R101 the baseline recorded the folder "ktrace" as null, and the gate compared null with null)
        run = os.path.join(self.tree, "docs", "evidence", "T-03b", "runs", "lab-20261115T211523Z")
        rc, text, err = self.baseline(*self.GUARD, folder=run, rows="C9")
        self.assertEqual((rc, err), (0, ""))
        commit = self.commit_baseline(text)
        rc, out = self.gate(commit)
        self.assertEqual(rc, 0, out)
        kev = os.path.join(run, "ktrace", "C6.kev")
        with open(kev, "rb") as f:
            old = f.read()
        with open(kev, "ab") as f:
            f.write(b"\0")                                                  # one byte more, in the working copy
        rc, out = self.gate(commit)
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: run file ktrace/C6.kev changed or is gone in the working copy (baseline %s, now %s)" % (
            cl.sha_bytes(old)[:12], cl.sha_bytes(old + b"\0")[:12]), out)
        files = json.loads(text)["run"]["files"]
        self.assertNotIn("ktrace", files)
        self.assertNotIn(None, files.values())
        for name in ("ktrace/C6.kev", "ktrace/C7.kev"):
            with open(os.path.join(run, *name.split("/")), "rb") as f:
                data = f.read()
            self.assertEqual(files[name], cl.sha_bytes(old if name == "ktrace/C6.kev" else data), name)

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
        names = sorted(n for n in os.listdir(os.path.join(cl.REPO, "checker")) if n.endswith(".py"))
        self.assertEqual(["checker/" + n for n in names], sorted(p for p in CHECKER_V8 if p.endswith(".py")))   # T-12b
        for name in names:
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
