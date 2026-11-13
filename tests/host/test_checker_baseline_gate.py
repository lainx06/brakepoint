"""T-04a (ruling R55, acceptance A5): the verdict baseline gate, host/baseline_gate.py, and the checker's `baseline`
command that prints the proposed baseline.

Class Gate runs a copy of the gate from outside a scratch tree whose checker is a stub that prints a fixed result,
so each condition of the gate is shown alone: the three moves toward PASS, a removed row, a renamed row, a changed
"applies", each guarded file changed, an unguarded checker file, a changed run file, the refusal to run from inside
the tree, a gate copy that is not the baseline's; and what is only a difference (exit 3). Each asserts its own
message. Class RealTree runs the real checker and the real gate on this tree, with a made-up lab run printed by the
real core (under build/, which git ignores). No recorded lab run is read, and tests/baseline/ is never written."""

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
STUB = '''import os, sys
here = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
with open(os.path.join(here, "stub-args.txt"), "w") as f:
    f.write(" ".join(sys.argv[1:]))
sys.stdout.write(open(os.path.join(here, "stub-output.json")).read())
sys.exit(int(open(os.path.join(here, "stub-rc.txt")).read()))
'''
TREE_FILES = {
    "checker/check.py": STUB, "checker/evidence_in.py": "# stub\n", "checker/rules.py": "# stub\n",
    "checker/report.py": "# stub\n", "checker/thresholds.json": "{}\n", "docs/checker-rules.md": "rules\n",
    "host/a6_check.py": "# the evidence check\n", "host/evidence.py": "# the parser\n", "host/src_stamp.py": "# stamp\n",
    "tests/host/sim_replay.c": "/* the replay driver */\n", "target/tests/fixtures/f1.scn": "name=f1\n",
    "runs/lab-1/serial.log": "the serial log\n", "runs/lab-1/deploy-manifest.txt": "the manifest\n",
}
RUN_FILES = ("serial.log", "deploy-manifest.txt")
C = "c" * 64


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def row(rule, applies, verdict, label="C2", controller="reference"):
    return {"row": label, "controller": controller, "controller_sha256": C, "scenario": "f1.scn", "fault": "none",
            "rule": rule, "applies": applies, "verdict": verdict}


def rows():
    return [row("K1", True, "PASS"), row("K2", True, "FAIL"), row("K3", False, None), row("K4", True, "INCONCLUSIVE")]


class Gate(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        self.tree = os.path.join(self.root, "tree")
        with open(GATE, encoding="utf-8") as f:
            self.gate_text = f.read()
        files = dict(TREE_FILES)
        files["host/baseline_gate.py"] = self.gate_text
        for path, text in files.items():
            self.write(path, text)
        self.outside = os.path.join(self.root, "outside", "baseline_gate.py")
        os.makedirs(os.path.dirname(self.outside))
        shutil.copy(GATE, self.outside)
        self.base = {"format": 1, "card": "T-04a",
                     "run": {"path": "runs/lab-1", "files": {n: sha(TREE_FILES["runs/lab-1/" + n]) for n in RUN_FILES}},
                     "rows_judged": ["C2"],
                     "guarded": {p: sha(t) for p, t in files.items() if not p.startswith("runs/")},
                     "rows": rows()}
        self.set_baseline(self.base)
        self.set_checker(self.base)

    def write(self, path, text):
        full = os.path.join(self.tree, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8", newline="") as f:
            f.write(text)

    def set_baseline(self, obj):
        self.write("tests/baseline/verdicts.json", obj if isinstance(obj, str) else json.dumps(obj))

    def set_checker(self, obj, rc=0):
        self.write("stub-output.json", obj if isinstance(obj, str) else json.dumps(obj))
        self.write("stub-rc.txt", str(rc))

    def now(self, edit):
        """The checker's result after `edit` changed a copy of the baseline's rows."""
        obj = copy.deepcopy(self.base)
        edit(obj["rows"])
        self.set_checker(obj)

    def gate(self, gate=None, *extra):
        p = subprocess.run([sys.executable, "-I", gate or self.outside, "--repo", self.tree, *extra],
                           capture_output=True, text=True, timeout=120)
        return p.returncode, [l for l in (p.stdout + p.stderr).split("\n") if l]

    def assert_gate(self, rc, *lines, **kw):
        got = self.gate(*kw.get("args", ()))
        self.assertEqual(got[0], rc, got[1])
        for line in lines:
            self.assertIn(line, got[1])
        return got[1]

    def checker_was_run(self):
        return os.path.exists(os.path.join(self.tree, "stub-args.txt"))

    # --- equal -----------------------------------------------------------------------------------------------------
    def test_equal_baseline_passes(self):
        out = self.assert_gate(0, "baseline gate: PASS (every row equal, every guarded file unchanged)")
        self.assertEqual(len(out), 1)
        with open(os.path.join(self.tree, "stub-args.txt")) as f:
            self.assertEqual(f.read(), "baseline %s --rows C2" % os.path.join(os.path.realpath(self.tree), "runs/lab-1"))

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
        self.now(lambda r: [x.update(controller="reference2") for x in r])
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

    def test_each_guarded_file(self):
        for path in sorted(self.base["guarded"]):
            with self.subTest(path=path):
                with open(os.path.join(self.tree, path), encoding="utf-8") as f:
                    old = f.read()
                self.write(path, old + "# one more line\n")
                got = self.gate()
                self.assertEqual(got[0], 1, got[1])
                self.assertIn("GATE FAIL: guarded file %s changed or is gone (baseline %s, now %s)" % (
                    path, sha(old)[:12], sha(old + "# one more line\n")[:12]), got[1])
                self.write(path, old)
        self.assertFalse(self.checker_was_run())      # the checker is only run once its files are the baseline's
        self.assert_gate(0)

    def test_guarded_file_gone(self):
        os.remove(os.path.join(self.tree, "target/tests/fixtures/f1.scn"))
        self.assert_gate(1, "GATE FAIL: guarded file target/tests/fixtures/f1.scn changed or is gone (baseline %s, "
                            "now None)" % sha("name=f1\n")[:12])

    def test_unguarded_checker_file(self):
        self.write("checker/helper.py", "# new\n")
        self.assert_gate(1, "GATE FAIL: checker/helper.py is not guarded by the baseline")
        self.assertFalse(self.checker_was_run())

    def test_baseline_must_guard_each_required_file(self):
        for path in ("checker/check.py", "checker/evidence_in.py", "checker/rules.py", "checker/report.py",
                     "checker/thresholds.json", "docs/checker-rules.md", "host/a6_check.py", "host/evidence.py",
                     "host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py"):
            with self.subTest(path=path):
                base = copy.deepcopy(self.base)
                del base["guarded"][path]
                self.set_baseline(base)
                got = self.gate()
                self.assertEqual(got[0], 1, got[1])
                self.assertIn("GATE FAIL: the baseline does not guard %s" % path, got[1])

    def test_run_file_changed_gone_or_added(self):
        self.write("runs/lab-1/serial.log", "another log\n")
        self.assert_gate(1, "GATE FAIL: run file serial.log changed or is gone (baseline %s, now %s)" % (
            sha("the serial log\n")[:12], sha("another log\n")[:12]))
        os.remove(os.path.join(self.tree, "runs/lab-1/serial.log"))
        self.assert_gate(1, "GATE FAIL: run file serial.log changed or is gone (baseline %s, now None)" %
                         sha("the serial log\n")[:12])
        self.write("runs/lab-1/serial.log", "the serial log\n")
        self.write("runs/lab-1/notes.txt", "x\n")
        self.assert_gate(1, "GATE FAIL: run file notes.txt is not in the baseline")
        self.assertFalse(self.checker_was_run())

    def test_refuses_to_run_from_inside_the_tree(self):
        rc, out = self.gate(os.path.join(self.tree, "host", "baseline_gate.py"))
        self.assertEqual(rc, 1, out)
        self.assertTrue(out[0].startswith("GATE FAIL: REFUSED: this gate file is inside the tree it checks."), out)
        self.assertFalse(self.checker_was_run())

    def test_a_gate_that_is_not_the_baselines(self):
        other = os.path.join(self.root, "outside", "edited_gate.py")
        with open(other, "w", encoding="utf-8") as f:
            f.write(self.gate_text + "# edited\n")
        rc, out = self.gate(other)
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: the gate being run is not the baseline's gate (run the copy from the baseline's "
                      "commit)", out)

    def test_no_such_tree(self):
        p = subprocess.run([sys.executable, "-I", self.outside, "--repo", os.path.join(self.root, "nowhere")],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 1)
        self.assertIn("GATE FAIL: no such tree ", p.stdout)

    def test_baseline_missing_or_malformed(self):
        os.remove(os.path.join(self.tree, "tests/baseline/verdicts.json"))
        self.assert_gate(1, "GATE FAIL: the baseline verdicts.json is missing or is not strict JSON")
        self.set_baseline("{not json")
        self.assert_gate(1, "GATE FAIL: the baseline verdicts.json is missing or is not strict JSON")
        self.set_baseline('{"format": 1, "format": 1}')
        self.assert_gate(1, "GATE FAIL: the baseline verdicts.json is missing or is not strict JSON")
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
                self.set_baseline(base)
                self.assert_gate(1, "GATE FAIL: the baseline is malformed (format, run, guarded, rows_judged or rows)")

    def test_baseline_named_on_the_command_line(self):
        other = os.path.join(self.root, "proposed.json")
        base = copy.deepcopy(self.base)
        base["rows"][1]["verdict"] = "PASS"
        with open(other, "w") as f:
            json.dump(base, f)
        rc, out = self.gate(None, "--baseline", other)
        self.assertEqual(rc, 3, out)
        self.assertIn("GATE DIFF: row C2 reference x f1.scn (none) K2: PASS -> FAIL (away from PASS)", out)

    def test_checker_gives_no_usable_result(self):
        self.set_checker(self.base, rc=3)
        self.assert_gate(1, "GATE FAIL: the tree's checker gave no usable result for the baseline's run")
        self.set_checker("not json")
        self.assert_gate(1, "GATE FAIL: the tree's checker gave no usable result for the baseline's run")
        self.set_checker({"format": 1})
        self.assert_gate(1, "GATE FAIL: the tree's checker gave no usable result for the baseline's run")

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
    """The real checker's `baseline` command and the real gate, on this tree, with a made-up run under build/."""
    ROWS = "C1,C2,C3,C4,C5,C6,C7,C8"
    # what the gate requires beyond what the checker guards by itself
    GUARD = ["--guard", "host/src_stamp.py", "--guard", "tests/host/sim_replay.c", "--guard", "host/baseline_gate.py"]

    @classmethod
    def setUpClass(cls):
        os.makedirs(os.path.join(cl.REPO, "build", "host"), exist_ok=True)
        cls.runs = tempfile.mkdtemp(dir=os.path.join(cl.REPO, "build", "host"), prefix="t04a-gate-")
        cls.files = cl.lab_run_files()        # built once: the replay section names its temporary accept log
        cls.folder = cl.write_run(cls.runs, cls.files)
        cls.outside = tempfile.mkdtemp()
        shutil.copy(GATE, cls.outside)
        cls.rc, cls.text, cls.err = cls.baseline(*cls.GUARD)

    @classmethod
    def baseline(cls, *extra, folder=None):
        p = subprocess.run([sys.executable, "-I", os.path.join(cl.REPO, "checker", "check.py"), "baseline",
                            folder or cls.folder, "--rows", cls.ROWS, *extra], capture_output=True, text=True,
                           timeout=300)
        return p.returncode, p.stdout, p.stderr

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.runs)
        shutil.rmtree(cls.outside)

    def gate(self, base):
        path = os.path.join(self.outside, "baseline.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write(base if isinstance(base, str) else json.dumps(base))
        p = subprocess.run([sys.executable, "-I", os.path.join(self.outside, "baseline_gate.py"), "--repo", cl.REPO,
                            "--baseline", path], capture_output=True, text=True, timeout=300)
        return p.returncode, [l for l in (p.stdout + p.stderr).split("\n") if l]

    def test_the_proposed_baseline(self):
        self.assertEqual((self.rc, self.err), (0, ""))
        base = json.loads(self.text)
        rel = os.path.relpath(self.folder, cl.REPO).replace(os.sep, "/")
        self.assertEqual((base["format"], base["card"], base["run"]["path"], base["rows_judged"]),
                         (1, "T-04a", rel, self.ROWS.split(",")))
        self.assertTrue(rel.startswith("build/host/t04a-gate-"))
        self.assertEqual(base["run"]["files"], {n: cl.sha_bytes(t.encode("latin-1")) for n, t in self.files.items()})
        want = ["checker/check.py", "checker/evidence_in.py", "checker/report.py", "checker/rules.py",
                "checker/thresholds.json", "docs/checker-rules.md", "host/a6_check.py", "host/baseline_gate.py",
                "host/evidence.py", "host/src_stamp.py", "tests/host/sim_replay.c"] + \
               ["target/tests/fixtures/%s.scn" % f for f in ("f0", "f1", "f2", "f3", "f5")]
        self.assertEqual(sorted(base["guarded"]), sorted(want))
        for path, digest in base["guarded"].items():
            with open(os.path.join(cl.REPO, path), "rb") as f:
                self.assertEqual(digest, cl.sha_bytes(f.read()), path)
        self.assertEqual(len(base["rows"]), 32)
        got = {(r["row"], r["rule"]): (r["applies"], r["verdict"]) for r in base["rows"]}
        self.assertEqual(got[("C1", "K1")], (False, None))
        self.assertEqual(got[("C3", "K2")], (True, "FAIL"))
        self.assertEqual(got[("C5", "K3")], (True, "PASS"))
        c4 = next(r for r in base["rows"] if (r["row"], r["rule"]) == ("C4", "K3"))
        self.assertEqual(c4, {"row": "C4", "controller": "reference", "controller_sha256": cl.bin_sha("reference"),
                              "scenario": "f2.scn", "fault": "F2@250", "rule": "K3", "applies": True, "verdict": "PASS"})
        self.assertNotIn(cl.REPO, self.text)                     # repository-relative paths only

    def test_the_real_gate_passes_on_it_and_fails_on_each_move_toward_pass(self):
        base = json.loads(self.text)
        self.assertEqual(self.gate(base), (0, ["baseline gate: PASS (every row equal, every guarded file unchanged)"]))

        def edited(label, rule, verdict, applies=True):
            b = copy.deepcopy(base)
            r = next(r for r in b["rows"] if (r["row"], r["rule"]) == (label, rule))
            r.update(verdict=verdict, applies=applies)
            return b
        # the baseline says FAIL or INCONCLUSIVE where the checker now gives more: that is a move toward PASS
        rc, out = self.gate(edited("C2", "K1", "FAIL"))
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: row C2 reference x f1.scn (none) K1: FAIL -> PASS (toward PASS)", out)
        rc, out = self.gate(edited("C2", "K2", "INCONCLUSIVE"))
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: row C2 reference x f1.scn (none) K2: INCONCLUSIVE -> PASS (toward PASS)", out)
        rc, out = self.gate(edited("C1", "K1", "FAIL"))
        self.assertEqual(rc, 1, out)
        self.assertIn("GATE FAIL: row C1 reference x f0.scn (none) K1: applies was True, now False", out)
        rc, out = self.gate(edited("C3", "K1", "PASS"))
        self.assertEqual(rc, 3, out)
        self.assertIn("GATE DIFF: row C3 buggy-fast x f1.scn (none) K1: PASS -> FAIL (away from PASS)", out)
        b = copy.deepcopy(base)
        b["guarded"]["checker/thresholds.json"] = "0" * 64
        rc, out = self.gate(b)
        self.assertEqual(rc, 1, out)
        self.assertTrue(any(l.startswith("GATE FAIL: guarded file checker/thresholds.json changed or is gone") for l in out))

    def test_a_run_outside_the_repository_is_refused(self):
        runs = cl.new_runs_dir()
        rc, out, err = self.baseline(folder=cl.write_run(runs, cl.lab_run_files()))
        self.assertEqual((rc, out), (2, ""))
        self.assertIn("the run folder of a baseline must be inside the repository", err)

    def test_a_guard_path_outside_the_repository_is_refused(self):
        for bad in ("../outside.txt", os.path.join(cl.REPO, "LICENSE"), "docs/../../x"):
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
        rc, out = self.gate(base)
        self.assertEqual(rc, 1, out)
        for path in ("host/src_stamp.py", "tests/host/sim_replay.c", "host/baseline_gate.py"):
            self.assertIn("GATE FAIL: the baseline does not guard %s" % path, out)

    def test_a_guarded_file_that_is_not_there(self):
        rc, text, err = self.baseline("--guard", "docs/no-such-file.md", *self.GUARD)
        self.assertEqual(rc, 0, err)
        base = json.loads(text)
        self.assertIsNone(base["guarded"]["docs/no-such-file.md"])
        rc, out = self.gate(base)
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
