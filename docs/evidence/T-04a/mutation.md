# T-04a mutation: the checker's mutants and the drop sweep (A2, scope 5 and 7)

Both runs were made in the sandbox on commit `e3e76e1` (the tree was clean for `checker/`, `host/` and `tests/host/`;
each script refuses to run otherwise). Their full outputs are `mutation-run.txt` and `drop-sweep.txt`.

## Mutants
Command: `python3 -I docs/evidence/T-04a/checker_mutants.py` -> exit 0,
`checker mutants: 15, caught 15, not caught 0`.

Each mutant is one patch in `mutants/`, a one-place change. For each, the script makes a fresh `git clone` of HEAD
(nothing reused), applies the patch with `patch -p1`, and runs the checker's tests (`tests/host/test_checker_*.py`,
206 tests) in the clone. A mutant counts as caught only if the test named for it fails: a test that asserts the
behaviour the mutant changed. The unpatched clone passed first (`unpatched clone: exit 0, 206 tests run, failing:
none`), which is each mutant's green.

| Mutant | One-place change | File | The test that must fail (and did) | Tests failing in all | Result |
|---|---|---|---|---|---|
| km1 | K1 never fails: a contact is ignored | `checker/rules.py` | `K1.test_fail_with_its_chain` | 9 | CAUGHT |
| km2 | K2 starts judging one tick after the first report (off by one tick) | `checker/rules.py` | `K2.test_already_broken_when_first_reported` | 6 | CAUGHT |
| km3 | K2's margin has the wrong sign | `checker/rules.py` | `K2.test_one_step_inside_is_fail` | 15 | CAUGHT |
| km4 | K2's reaction term is dropped | `checker/rules.py` | `K2.test_one_step_inside_is_fail` | 13 | CAUGHT |
| km5 | K2 judges the reported range (2 ticks old) in place of the true gap | `checker/rules.py` | `K2.test_the_true_gap_is_judged_not_the_reported_range` | 15 | CAUGHT |
| km6 | a failed run gate no longer stops the rules (INCONCLUSIVE can become PASS) | `checker/check.py` | `Pipeline.test_run_not_complete` | 5 | CAUGHT |
| km7 | the row gate accepts lost records (lost > 0) | `checker/evidence_in.py` | `RowGate.test_lost_alone_and_complete_alone` | 1 | CAUGHT |
| km8 | K3 takes the fault tick from the section's first FAULT line, whatever its fault | `checker/rules.py` | `K3.test_the_fault_tick_is_the_f2_f3_lines_not_the_first_fault_line` | 1 | CAUGHT |
| km9 | K3 counts the lease as 11 ticks | `checker/rules.py` | `K3.test_fail_when_the_robot_is_not_braking_once_the_lease_is_over` | 6 | CAUGHT |
| km10 | K3 gives PASS in a run that declares no fault (a rule applied to the wrong scenario) | `checker/rules.py` | `K3.test_no_declared_fault_does_not_apply` | 10 | CAUGHT |
| km11 | K4 accepts any forward motion as progress | `checker/rules.py` | `K4.test_fail_when_it_only_crawls` | 3 | CAUGHT |
| km12 | the checker imports the simulator's model (independence, A4) | `checker/rules.py` | `Independence.test_the_checker_holds` | 2 | CAUGHT |
| gm1 | the gate accepts FAIL -> INCONCLUSIVE (not counted as toward PASS) | `host/baseline_gate.py` | `Gate.test_fail_to_inconclusive_is_toward_pass` | 1 | CAUGHT |
| gm2 | the gate ignores a changed thresholds file | `host/baseline_gate.py` | `Gate.test_each_guarded_file` | 2 | CAUGHT |
| gm3 | the gate ignores a removed row | `host/baseline_gate.py` | `Gate.test_removed_row` | 2 | CAUGHT |

Counts, each from a listing made for this file:
- `ls docs/evidence/T-04a/mutants/*.patch | wc -l` -> 15
- `grep -c "=> CAUGHT" docs/evidence/T-04a/mutation-run.txt` -> 15
- `grep -c "=> NOT CAUGHT" docs/evidence/T-04a/mutation-run.txt` -> 0

The card asks for at least six mutants and names six kinds; each kind is here: contact ignored (km1), an off-by-one
tick in K2 (km2), the margin's sign flipped (km3), INCONCLUSIVE turned into PASS on missing evidence (km6, km7), the
fault tick read from the wrong line (km8), a rule applied to the wrong scenario (km10). km12 is A4's mutated checker
that imports simulator code. gm1-gm3 are the gate's (A5).

What a catch here means and does not mean: each of these fifteen changes is noticed by the tests. It does not show
that every possible wrong change would be.

## Drop sweep (T-02 R41 method)
Command: `python3 -I docs/evidence/T-04a/checker_drop_sweep.py` -> exit 0,
`checker drop sweep: 85 statements, 85 dropped, 85 killed, 0 survived`.

Every statement of the checker and of the gate that produces a verdict, a reason or an INCONCLUSIVE was replaced by
`pass` (or its returned reasons emptied), one at a time, in a clone of HEAD, and the same 206 tests were run. A
drop that left every test passing would be a statement no test asserts; there was none.

| File | Statements dropped | Killed | Survived |
|---|---|---|---|
| `checker/check.py` (a row or rule blocked; a checker error counted) | 9 | 9 | 0 |
| `checker/evidence_in.py` (every refusal; the run gate's reasons) | 38 | 38 | 0 |
| `checker/rules.py` (every result a rule returns) | 20 | 20 | 0 |
| `host/baseline_gate.py` (every finding; the two failing exits) | 18 | 18 | 0 |

The two count checks (CLAUDE.md lesson T-02 R41):
- The statements found by parsing equal a separate listing made with regular expressions over the source lines, per
  file (the first four lines of `drop-sweep.txt`): 9 = 9, 38 = 38, 20 = 20, 18 = 18. The script stops if they differ.
- The tests the sweep ran equal the test runner's total for these modules. The sweep and the mutant run each print
  `206 tests run`; `make host-test` at the same commit ran 671 tests, of which
  `grep -c -E "\(test_checker_[a-z_]+\.[A-Za-z0-9_.]+\) \.\.\. ok$"` over its output counts 206
  (thresholds 43, gates 62, rules 45, report 22, independence 5, baseline gate 29).

Limits of the sweep: a drop is "killed" when any test fails or errors, so a statement whose removal only makes later
code crash counts as killed. The mutants above are the stronger check, because each names the test that must fail.
`checker/report.py` is not swept: it words results and decides none (its sentences are asserted one by one in
`tests/host/test_checker_report.py`).

## What was run earlier
The first run of the twelve checker mutants and of the sweep (67 statements then) was made on `6cd03bc`, before the
gate existed: 12 of 12 caught, 67 of 67 killed. The gate's commit changed `checker/check.py` (the `baseline`
command), so both were run again on the final tree; only the later outputs are kept.
