#!/usr/bin/env python3
"""T-04a scope 5 (acceptance A2): every checker mutant makes at least one checker test fail. Sandbox, host only.
Ruling R63 adds km13-km15 and gm4-gm6, and gm1-gm3 are made again on the R63 gate (the same three changes).

For each patch in docs/evidence/T-04a/mutants/ (a one-place change to the checker or to the baseline gate):
  1. a fresh `git clone` of HEAD is made, so nothing is reused from an earlier mutant or from the working tree. It is
     a clone and not an archive because the run gate's replay reads the run commit's files from git objects;
  2. the patch is applied with `patch -p1`;
  3. the checker's tests (tests/host/test_checker_*.py) run inside the clone.
A mutant is CAUGHT only if the test named for it below fails, that is, a test that targets what the mutant changed;
some other test failing does not count (CLAUDE.md lesson T-02 S5). The unpatched clone must pass first.

The script refuses to run if checker/, host/, tests/host/ or the mutants folder differ from HEAD, so what is tested
is what is committed.

Usage: checker_mutants.py [--only NAME ...] [--jobs N]
Prints one line per mutant and a summary; exit 0 only if every mutant was caught.
"""

import argparse
import concurrent.futures
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MUTANTS = os.path.join(HERE, "mutants")
GUARDED = ("checker", "host", "tests/host", "docs/evidence/T-04a/mutants")
# mutant -> the tests that must fail (module.Class.test), each chosen because it asserts the changed behaviour
EXPECTED = {
    "km1": ["test_checker_rules.K1.test_fail_with_its_chain"],
    "km2": ["test_checker_rules.K2.test_already_broken_when_first_reported"],
    "km3": ["test_checker_rules.K2.test_one_step_inside_is_fail"],
    "km4": ["test_checker_rules.K2.test_one_step_inside_is_fail"],
    "km5": ["test_checker_rules.K2.test_the_true_gap_is_judged_not_the_reported_range"],
    "km6": ["test_checker_report.Pipeline.test_run_not_complete"],
    "km7": ["test_checker_gates.RowGate.test_lost_alone_and_complete_alone"],
    "km8": ["test_checker_rules.K3.test_the_fault_tick_is_the_f2_f3_lines_not_the_first_fault_line"],
    "km9": ["test_checker_rules.K3.test_fail_when_the_robot_is_not_braking_once_the_lease_is_over"],
    "km10": ["test_checker_rules.K3.test_no_declared_fault_does_not_apply"],
    "km11": ["test_checker_rules.K4.test_fail_when_it_only_crawls"],
    "km12": ["test_checker_independence.Independence.test_the_checker_holds"],
    # R63: Codex's own two lines (B-T04a-02, B-T04a-05), and the SCENARIO line's form taken away (B-T04a-01)
    "km13": ["test_checker_recorded_run.RecordedRun.test_a_copy_that_is_not_complete"],
    "km14": ["test_checker_independence.FilesRead.test_matrix_opens_only_its_inputs"],
    "km15": ["test_checker_gates.RowGate.test_scenario_line_of_the_row"],
    # gm1-gm3 were made again on the R63 gate, with the same changes
    "gm1": ["test_checker_baseline_gate.Gate.test_fail_to_inconclusive_is_toward_pass"],
    "gm2": ["test_checker_baseline_gate.Gate.test_each_guarded_file_in_the_working_copy"],
    "gm3": ["test_checker_baseline_gate.Gate.test_removed_row"],
    # R63: no hashing after the checker (B-T04a-03), the baseline from the working copy, no grid (B-T04a-04)
    "gm4": ["test_checker_baseline_gate.Gate.test_a_guarded_file_changed_while_the_checker_runs"],
    "gm5": ["test_checker_baseline_gate.Gate.test_heads_baseline_must_be_the_commits"],
    "gm6": ["test_checker_baseline_gate.Gate.test_the_grid_must_be_whole"],
}
FAILED_RE = re.compile(r"^(?:FAIL|ERROR): (\w+) \((\w+)\.(\w+)\.\w+\)", re.M)


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True)


def clone(into):
    dst = os.path.join(into, "repo")
    subprocess.run(["git", "clone", "-q", REPO, dst], check=True, capture_output=True)
    return dst


def run_tests(tree):
    """(exit status, tests run, [failed test ids], the runner's output)."""
    r = subprocess.run([sys.executable, "-I", "-W", "ignore", "-m", "unittest", "discover", "-s", "tests/host", "-t",
                        "tests/host", "-p", "test_checker_*.py"], cwd=tree, capture_output=True, text=True, timeout=1800)
    out = r.stdout + r.stderr
    ran = re.search(r"^Ran (\d+) tests? in", out, re.M)
    failed = sorted({"%s.%s.%s" % (mod, cls, name) for name, mod, cls in FAILED_RE.findall(out)})
    return r.returncode, int(ran.group(1)) if ran else 0, failed, out


def own_message(out, test):
    """The last line of the named test's first failure block (its assertion), shortened."""
    mod, cls, name = test.split(".")
    m = re.search(r"^(?:FAIL|ERROR): %s \(%s\.%s\.%s\).*?\n-{20,}\n(.*?)(?=\n={20,}|\n-{20,}\nRan )" % (
        name, mod, cls, name), out, re.M | re.S)
    lines = [l for l in (m.group(1).strip().split("\n") if m else []) if l.strip()]
    named = [l for l in lines if re.match(r"^\w+(?:Error|Exception)\b", l)]   # the exception line, not a diff's tail
    return ((named or lines or ["(no message found)"])[0 if named else -1].strip())[:160]


def one(name):
    with tempfile.TemporaryDirectory() as tmp:
        tree = clone(tmp)
        patch = os.path.join(MUTANTS, name + ".patch")
        p = subprocess.run(["patch", "-p1", "-s", "-d", tree, "-i", patch], capture_output=True, text=True)
        if p.returncode != 0:
            return name, "PATCH DOES NOT APPLY: %s" % (p.stdout + p.stderr).strip()[:200], False
        changed = subprocess.run(["git", "-C", tree, "status", "--porcelain"], capture_output=True, text=True).stdout
        files = [l[3:] for l in changed.splitlines()]
        rc, ran, failed, out = run_tests(tree)
        want = EXPECTED.get(name, [])
        caught = bool(want) and all(t in failed for t in want) and rc != 0
        title = open(patch, encoding="utf-8").readline().strip()
        text = "%s\n    changes: %s; tests run: %d; failing: %d\n" % (title, " ".join(files), ran, len(failed))
        for t in want:
            text += "    %s %s\n        %s\n" % ("FAILS  " if t in failed else "PASSES ", t, own_message(out, t))
        others = [t for t in failed if t not in want]
        text += "    also failing: %s\n" % (", ".join(others) if others else "none")
        return name, text + "    => %s" % ("CAUGHT" if caught else "NOT CAUGHT"), caught


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args(argv)
    dirty = git("status", "--porcelain", "--", *GUARDED).stdout.strip()
    if dirty:
        print("checker_mutants: refused, these differ from HEAD:\n%s" % dirty)
        return 2
    names = sorted((f[:-6] for f in os.listdir(MUTANTS) if f.endswith(".patch")), key=lambda n: (n[:2], int(n[2:])))
    if a.only:
        names = [n for n in names if n in a.only]
    print("HEAD %s" % git("rev-parse", "HEAD").stdout.strip())
    print("mutants: %d (%s)" % (len(names), " ".join(names)))
    with tempfile.TemporaryDirectory() as tmp:
        rc, ran, failed, _ = run_tests(clone(tmp))
    print("unpatched clone: exit %d, %d tests run, failing: %s" % (rc, ran, ", ".join(failed) or "none"))
    if rc != 0 or ran == 0:
        print("checker_mutants: the checker's tests do not pass on the unpatched clone; nothing to judge")
        return 2
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
        results = list(pool.map(one, names))
    caught = 0
    for name, text, ok in results:
        print(text)
        caught += ok
    print("checker mutants: %d, caught %d, not caught %d" % (len(results), caught, len(results) - caught))
    return 0 if results and caught == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
