#!/usr/bin/env python3
"""T-03b Milestone 3 (checker-v2, R100): the checker's tests red on the old checker, then green on checker-v2.

    python3 -I docs/evidence/T-03b/m3_redgreen.py V2_COMMIT

Three fresh clones of V2_COMMIT, each running the checker's tests (tests/host/test_checker_*.py), with the GIT_*
variables removed (the run gate's replay refuses them, R43):
  red, pre-M3:     checker/{check,evidence_in,report,rules}.py and host/baseline_gate.py taken from commit 3237675 (the
                   Milestone 3 plan; its checker files and gate are those of 6560712, before any checker-v2 code);
  red, the tag:    the same five files taken from the tag checker-v1 (the card's "red on checker-v1");
  green:           the clone as it is.
The tests are always V2_COMMIT's: only the code under test differs. A CHECK line is printed for every claim:
  - green: every checker test passes;
  - pre-M3: every new and changed test of Milestone 3 fails (each listed with its own message), except the guards
    named below; every other failure is a gate test (class Gate) whose own code is unchanged and that passes on the
    pre-M3 code with the pre-M3 test file (a fourth run): it fails only for the K5 cells of its shared made-up
    baseline (R88), which the old gate's K1-K4 grid refuses; nothing else fails;
  - the tag: every new and changed test fails, each listed with its message; most fail before their own assertion,
    because the tag refuses the T-03b form of the SCENARIO line (T-03b's Milestone 2 reading), so the pre-M3 run is
    the one that shows each test failing for its own reason. Every other failure on the tag is listed.
Exit 0 only if every CHECK passes. Nothing in the repository is written.
"""

import ast
import fnmatch
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SWAP = ("checker/check.py", "checker/evidence_in.py", "checker/report.py", "checker/rules.py", "host/baseline_gate.py")
PRE, TAG = "3237675", "checker-v1"
NEW = ["test_checker_rules.K5.*", "test_checker_rules.FrozenSinceV1.*",
       "test_checker_rules.AllRules.test_the_five_rules_in_order",
       "test_checker_gates.SectionReader.test_the_motor_lines_are_kept_in_their_order",
       "test_checker_gates.SectionReader.test_denied_and_witness_lines_are_read_strictly",
       "test_checker_gates.RowGateF4.*",
       "test_checker_report.Words.test_k5_sentences", "test_checker_report.Pipeline.test_the_run_scope_line",
       "test_checker_report.Pipeline.test_the_k5_column_and_the_opening_lines",
       "test_checker_report.Pipeline.test_a_k5_fail_report_carries_its_own_chain",
       "test_checker_recorded_t03b.*", "test_checker_baseline_gate.Previous.*",
       "test_checker_baseline_gate.RealTree.test_previous_records_of_an_earlier_checker"]
# changed for a stated reason: K5 added (R88), the PASS sentence split (B-T05-01), the checker-v2 baseline (card T-03b)
CHANGED = ["test_checker_rules.AllRules.test_which_rule_applies_where",
           "test_checker_report.Words.test_the_fixed_sentences",
           "test_checker_report.Pipeline.test_verdicts_of_the_made_up_run",
           "test_checker_report.Pipeline.test_command_line_writes_deterministic_reports",
           "test_checker_report.Pipeline.test_run_not_complete", "test_checker_report.Pipeline.test_corrupt_section",
           "test_checker_report.Pipeline.test_lost_records", "test_checker_report.Pipeline.test_replay_mismatch",
           "test_checker_report.Pipeline.test_missing_fault_line",
           "test_checker_report.Pipeline.test_fixture_changed_since_the_run",
           "test_checker_report.Pipeline.test_a_row_that_is_not_there_and_a_row_that_is_not_a_controller_run",
           "test_checker_report.Pipeline.test_thresholds_refused",
           "test_checker_report.Pipeline.test_run_folder_unreadable_after_the_gate",
           "test_checker_report.Pipeline.test_an_error_inside_a_rule_is_inconclusive_and_a_failing_exit",
           "test_checker_report.Pipeline.test_exit_0_and_the_matrix_on_stdout",
           "test_checker_recorded_run.RecordedRun.test_the_checker_gives_every_cell_inconclusive_on_it",
           "test_checker_recorded_run.RecordedRun.test_a_scenario_line_with_a_repeated_key",
           "test_checker_baseline_gate.Gate.test_the_grid_must_be_whole",
           "test_checker_baseline_gate.RealTree.test_the_proposed_baseline"]
# guards: they hold on every version (K1-K4 equal the tag's; every committed T-03b run is listed)
GUARDS = ["test_checker_rules.FrozenSinceV1.*",
          "test_checker_recorded_t03b.EachRun.test_every_committed_t03b_lab_run_is_listed_here"]
GATE_TESTS = "tests/host/test_checker_baseline_gate.py"
FIXTURE_K5 = "test_checker_baseline_gate.Gate.*"      # the gate tests' made-up baseline has K5 cells (R88)
OLD_SCENARIO = "the SCENARIO line does not have the documented keys in the documented order (docs/trace-format.md, " \
               "T-03a form)"
FAILED_RE = re.compile(r"^(?:FAIL|ERROR): (\w+) \((\w+)\.(\w+)\.\w+\)", re.M)
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
CHECKS = []


def check(ok, text):
    CHECKS.append(ok)
    print("CHECK %s %s" % ("PASS" if ok else "FAIL", text))


def matches(test, patterns):
    return any(fnmatch.fnmatchcase(test, p) for p in patterns)


def git(*args, cwd=REPO):
    return subprocess.run(["git", "--no-replace-objects"] + list(args), cwd=cwd, capture_output=True, env=ENV,
                          check=True).stdout


def clone(tmp, commit, swap_from=None, also=()):
    tree = os.path.join(tmp, "tree")
    git("clone", "-q", "--no-local", REPO, tree)
    git("checkout", "-q", "--detach", commit, cwd=tree)
    if swap_from is not None:
        for path in SWAP + tuple(also):
            with open(os.path.join(tree, path), "wb") as f:
                f.write(git("show", "%s:%s" % (swap_from, path)))
    return tree


def blocks(out):
    """{test id: the text of its failure block}."""
    got = {}
    parts = re.split(r"^={20,}\n", out, flags=re.M)
    for part in parts:
        m = FAILED_RE.match(part)
        if m:
            name, mod, cls = m.groups()
            got.setdefault("%s.%s.%s" % (mod, cls, name), part)
    return got


def run(tree, pattern="test_checker_*.py"):
    p = subprocess.run([sys.executable, "-I", "-W", "ignore", "-m", "unittest", "discover", "-s", "tests/host", "-t",
                        "tests/host", "-p", pattern, "-v"], cwd=tree, capture_output=True, text=True,
                       timeout=3600, env=ENV)
    out = p.stdout + p.stderr
    ran = re.search(r"^Ran (\d+) tests? in", out, re.M)
    names = sorted(set(re.findall(r"^(\w+) \((\w+\.\w+)\.\1\)", out, re.M)))
    every = sorted("%s.%s" % (cls, name) for name, cls in names)
    return p.returncode, int(ran.group(1)) if ran else 0, blocks(out), every


def message(block):
    """The exception line of a failure block (the first one naming an exception, else the last line)."""
    lines = [l for l in block.split("\n") if l.strip() and not re.fullmatch(r"-{20,}", l.strip())]
    named = [l for l in lines if re.match(r"^[\w.]+(?:Error|Exception|Refused)\b", l)]
    return ((named[0] if named else (lines[-1] if lines else "(no message)"))).strip()[:150]


def gate_methods(source):
    """{name: source} of the methods of the gate test classes (Gate, and GateCase, which v2 split out of it)."""
    tree = ast.parse(source)
    return {f.name: ast.get_source_segment(source, f) for c in tree.body
            if isinstance(c, ast.ClassDef) and c.name in ("Gate", "GateCase")
            for f in c.body if isinstance(f, ast.FunctionDef)}


def main(argv):
    if len(argv) != 1 or not re.fullmatch(r"[0-9a-f]{7,40}", argv[0]):
        print("usage: m3_redgreen.py V2_COMMIT")
        return 2
    v2 = git("rev-parse", "--verify", argv[0] + "^{commit}").decode().strip()
    print("checker-v2 commit %s; pre-M3 %s; tag %s (%s)" % (v2, PRE, TAG, git("rev-parse", TAG + "^{commit}").decode()
                                                         .strip()))
    results = {}
    for label, swap in (("green", None), ("pre-M3", PRE), ("tag", TAG)):
        with tempfile.TemporaryDirectory() as tmp:
            results[label] = run(clone(tmp, v2, swap))
        rc, ran, failed, every = results[label]
        print("%s: exit %d, %d tests run, %d failing" % (label, rc, ran, len(failed)))
    # the fourth run: the pre-M3 code with the pre-M3 gate tests (its made-up baseline without K5 cells)
    with tempfile.TemporaryDirectory() as tmp:
        rc4, ran4, failed4, _ = run(clone(tmp, v2, PRE, also=(GATE_TESTS,)), "test_checker_baseline_gate.py")
    print("pre-M3 with its own gate tests: exit %d, %d tests run, %d failing" % (rc4, ran4, len(failed4)))
    check(rc4 == 0 and ran4 > 0 and not failed4, "pre-M3: its own %d gate tests pass on it" % ran4)
    old_methods = gate_methods(git("show", "%s:%s" % (PRE, GATE_TESTS)).decode("utf-8"))
    new_methods = gate_methods(git("show", "%s:%s" % (v2, GATE_TESTS)).decode("utf-8"))
    rc, ran, failed, every = results["green"]
    check(rc == 0 and ran > 0 and not failed, "green: all %d checker tests pass on checker-v2" % ran)
    targets = [t for t in every if matches(t, NEW + CHANGED) and not matches(t, GUARDS)]
    print("new or changed tests that must be red: %d (guards: %s)" % (
        len(targets), ", ".join(t for t in every if matches(t, GUARDS))))
    for label in ("pre-M3", "tag"):
        rc, ran, failed, _ = results[label]
        check(ran == results["green"][1], "%s: the same %d tests ran" % (label, ran))
        for t in sorted(every):
            if matches(t, GUARDS):
                check(t not in failed, "%s: guard %s passes" % (label, t))
        for t in targets:
            check(t in failed, "%s: red %s%s" % (label, t, (": " + message(failed[t])) if t in failed else ""))
        others = sorted(t for t in failed if t not in targets)
        for t in others:
            if label == "pre-M3":
                name = t.split(".")[-1]
                own = matches(t, [FIXTURE_K5]) and name in old_methods and old_methods[name] == new_methods.get(name) \
                    and t not in failed4
                check(own, "pre-M3: %s fails%s" % (t, " only for its made-up baseline's K5 cells: its code is "
                                                      "unchanged and it passes with the pre-M3 gate tests" if own else
                                                   " for no stated reason: " + message(failed[t])))
            else:
                print("     tag, also failing: %s: %s" % (t, message(failed[t])))
        if label == "tag":
            print("tag: %d other test(s) fail on the tag (it predates T-03b's Milestone 2 reader)" % len(others))
            scen = sum(1 for t in failed if OLD_SCENARIO in failed[t])
            print("tag: %d of its %d failures show its refusal of the T-03b-form SCENARIO line" % (scen, len(failed)))
    print("m3 red/green: %d CHECK PASS, %d CHECK FAIL" % (CHECKS.count(True), CHECKS.count(False)))
    return 0 if CHECKS and all(CHECKS) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
