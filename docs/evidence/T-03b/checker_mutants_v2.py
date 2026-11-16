#!/usr/bin/env python3
"""T-03b (checker-v2, R88, R100): every checker-v2 mutant makes the checker test named for it fail. Sandbox, host only.
A copy of T-04a's harness (docs/evidence/T-04a/checker_mutants.py, which stays as committed), with its own mutants
(docs/evidence/T-03b/checker-mutants/: K5's cases, the row gate's F4 changes, the PASS-sentence split and the gate's
--previous) and its own table of named tests.

For each patch (a one-place change to the checker or to the baseline gate):
  1. a fresh `git clone` of HEAD is made, so nothing is reused from an earlier mutant or from the working tree;
  2. the patch is applied with `patch -p1`;
  3. the checker's tests (tests/host/test_checker_*.py) run inside the clone.
A mutant is CAUGHT only if the test named for it below fails, that is, a test that targets what the mutant changed;
some other test failing does not count (CLAUDE.md lesson T-02 S5). The unpatched clone must pass first.

The script refuses to run if checker/, host/, tests/host/ or the mutants folder differ from HEAD, so what is tested
is what is committed. Run it with the GIT_* variables removed (the run gate's replay refuses them, R43).

Usage: checker_mutants_v2.py [--only NAME ...] [--jobs N]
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
MUTANTS = os.path.join(HERE, "checker-mutants")
GUARDED = ("checker", "host", "tests/host", "docs/evidence/T-03b/checker-mutants")
R = "test_checker_rules.K5."
# mutant -> the tests that must fail (module.Class.test), each chosen because it asserts the changed behaviour
EXPECTED = {
    "km16": [R + "test_2_fail_when_a_client_of_another_type_was_given_the_motor"],
    "km17": [R + "test_the_controllers_own_refusals_are_not_counted"],
    "km18": [R + "test_3h_writer_held_must_agree_with_the_writer_lines"],
    "km19": [R + "test_3i_both_windows"],
    "km20": [R + "test_3i_both_windows"],
    "km21": [R + "test_3g_a_refusal_that_is_not_the_policys"],
    "km22": [R + "test_3e_the_controllers_type_with_another_uid_or_gid"],
    "km23": [R + "test_1c_a_motor_open_without_its_witness"],
    "km24": [R + "test_1a_exactly_one_fault_f4_line_at_the_declared_tick"],
    "km25": [R + "test_pass"],
    "km26": ["test_checker_report.Words.test_the_fixed_sentences"],
    "km27": ["test_checker_report.Pipeline.test_the_run_scope_line"],
    "km28": ["test_checker_gates.RowGateF4.test_the_run_line_must_declare_the_fixtures_f4"],
    "km29": [R + "test_k1_to_k4_on_the_f4_row"],
    "km30": ["test_checker_gates.SectionReader.test_denied_and_witness_lines_are_read_strictly"],
    "km31": ["test_checker_rules.FrozenSinceV1.test_k1_to_k4_and_their_helpers_are_checker_v1s"],
    "gm7": ["test_checker_baseline_gate.Gate.test_the_grid_must_be_whole"],
    "gm8": ["test_checker_baseline_gate.Previous.test_cells_that_moved"],
    "gm9": ["test_checker_baseline_gate.Previous.test_the_record_is_read_from_its_commit"],
    "gm10": ["test_checker_baseline_gate.Previous.test_a_matrix_is_bound_to_its_run_folder"],
    "gm11": ["test_checker_baseline_gate.Previous.test_a_records_run_file_changed_while_the_checker_runs"],
    "gm12": ["test_checker_baseline_gate.Previous.test_both_kinds_of_record_equal"],
    "gm13": ["test_checker_baseline_gate.Previous.test_records_that_are_not_whole"],
    # T-04a's gm1 and gm4 no longer apply to v2's gate (mutants-t04a-on-v2.txt): the same changes, made again on v2
    "gm14": ["test_checker_baseline_gate.Gate.test_fail_to_inconclusive_is_toward_pass"],
    "gm15": ["test_checker_baseline_gate.Gate.test_a_guarded_file_changed_while_the_checker_runs"],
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
        print("checker_mutants_v2: refused, these differ from HEAD:\n%s" % dirty)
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
        print("checker_mutants_v2: the checker's tests do not pass on the unpatched clone; nothing to judge")
        return 2
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as pool:
        results = list(pool.map(one, names))
    caught = 0
    for name, text, ok in results:
        print(text)
        caught += ok
    print("checker-v2 mutants: %d, caught %d, not caught %d" % (len(results), caught, len(results) - caught))
    return 0 if results and caught == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
