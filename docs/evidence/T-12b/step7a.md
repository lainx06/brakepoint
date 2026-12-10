# T-12b plan step 7, K5: K5 on every form
Builder, 2026-12-09 (New York), on `plant-2d` after `bd1f1d2` (NEXT 117 item 2; plan sections 2.1, 4 and 8 step 7;
`docs/spec-v1.md` D3.1 (a) and D3.2 (a), ruled by R255; R394 item 4, Q-K5a (a)). Plan step 7 is K5, K6 and K8, one
commit each; this is K5's. Every result below is from `timeout 7200 bash --norc docs/evidence/T-12b/step7a_record.sh`,
whose records are in `docs/evidence/T-12b/step7a/`. The tests and the mutants were tried first in the working tree and
in a scratch clone.

## 1. The change
- **`checker8/rules.py`:** `k5()` no longer gives `INCONCLUSIVE: not yet (T-12b: D3.1)` on a section of a new form.
  K5 is checker-v7's on every form (committed, T-07, 2D and allowance), as D3.1 (a) rules: the rule text unchanged.
  The copied checker-v7 code (`K5_V7_BEGIN` .. `K5_V7_END`) is unchanged, and so is K5's margin note (D2.11). A new
  form's section holds the same FAULT F4, WRITER, DENIED and ACCEPT lines; its CLIENT lines are not read by K5.
- **The rules document's K5 section** says K5 runs on every form, names the plan step that coded it, and says that a
  section whose WRITER open carries no witness is INCONCLUSIVE by case 1 (c) first. The Precedence table's step 6
  row says the same ("K5 checker-v7's on every form"). Its report sentence ("a check of
  the lab's isolation (R231), not a grade of the controller") and D3.2's stated limit are named as plan step 9's
  (plan step 9: "R231's K5 description"). A2 PASS.
- **`tests/host/sim_section_t12b_host.c` (new)** is plan section 4's new host driver. It is T-17's
  `tests/host/sim_section2d_host.c`, which stays as it is, with two entries changed, each through the core's own
  function as simd calls it:
  - `K open UID GID TYPE`: a motor open followed by `sim_writer_client`, the witness simd records with a security
    policy in force (`K open` alone is the old open, with no witness);
  - `K denied PID TYPE RESULT`: `sim_rule_denied` with the type and the result (EPERM or EBUSY), where T-17's driver
    fixed `t17_t` and EPERM.
  K6's and K8's entries (CLIENT, REJECT, a restarted holder) are added at their commits.
- **`tests/host/fixtures-t12/EXPECTED.txt`:** T-12's `k5-new` keeps its verdict, INCONCLUSIVE. Its reason changes
  from `not_yet_(T-12b:_D3.1)` to `carries_no_uid/gid/type_witness`, with a comment line giving the reason: plan
  section 4's table names this line as changing. The new reason is checker-v7's case 1 (c). k5-new's plan opens the
  motor through T-17's driver's `open`, which records no witness, so case (c) decides before case (l).

## 2. A finding: the calibration list's stated reason for `t12-k5-new`
`docs/evidence/T-12b/calibration.txt` (committed at `e77be9c`) gives `t12-k5-new` K5 INCONCLUSIVE, with the stated
reason "K5 on a new-form row reads lab_test's TEST line, which a host fixture has none of: checker-v7's case (l)".
The verdict is the one K5 now gives. The case named is not: case 1 (c) matches first, as section 1 says. The list is
not changed (NEXT 117 item 4: a row's verdict is reported, never changed; here the verdict agrees). Its rows are
remade unchanged by `calibration_list.py` (section 4), because its line for `t12-k5-new` is its own text, not
`EXPECTED.txt`'s.

## 3. Red, then green (`step7a/red.txt`, `step7a/green.txt`)
`tests/host/test_t12b_k5.py` has 7 tests, tagged `T12B-K5-*`. Each runs on the 2D form (`k5-new.scn`, F4 at 300)
and on the T-07 form (`target/tests/fixtures/f4.scn`, F4 at 40), with the driver's sections wrapped in a made-up
one-row run (the runner's SPAWN, simd's section, lab_test's TEST line where the row has one):
- `h-k5-pass`: refusals of type `t12b_second` at N - 30 (motor free) and N + 10 (held), the controller's witnessed
  open at N - 20, lab_test's counts 2/1/1. K5 PASS, with the facts and K5's margin note.
- `h-k5-fail`: the open witnessed as type `default__second`. K5 FAIL, naming that type, the tick and the 21 commands
  accepted from it.
- `h-k5-notest`: as `h-k5-pass` with no lab_test section. K5 INCONCLUSIVE by case (l).
- `k5-result`: the held refusal with result EBUSY (counts 2/1/0). K5 INCONCLUSIVE: "says result=EBUSY, not EPERM".
- An open with no witness: INCONCLUSIVE by case 1 (c).
- The form of each scenario's section (`2d`, `t07`); and `k5()` holds no `NOT_YET`.
The commands come every 5 ticks, inside the lease, as T-12's plans do. A first try with commands 10 ticks apart let
the lease run out and the core refused the rest, which the test then expected wrongly; that was the test's fault.

The red runs in a clone of HEAD `bd1f1d2` with the new test file, its driver and `EXPECTED.txt` copied in and staged:
- in the new file, 6 tests FAIL (10 failures with their subtests), because K5 there is still `not yet`; the form test
  passes, as it reads no rule (the control);
- in T-12's `tests/host/test_t12_rules.py` (unchanged), `T12-R-k5-new-K5` FAILs: the reason is `not yet (T-12b:
  D3.1)`, where `EXPECTED.txt` now says `carries no uid/gid/type witness`.
The green runs in the working tree: the two files pass (7 and 14 tests OK), and so do all 201 tests of
`tests/host/test_t12*.py`.

## 4. Mutants, the calibration list and A4 (`step7a/mutants.txt`, `step7a/calibration.txt`, `step7a/a4.txt`)
Two mutants, run in a clone of HEAD with the step's files copied in and staged; each is caught by the test it names,
which ran and FAILed (`MUTANTS caught=2 of 2`):
- `k5-newform-pass` (plan section 2.1: on a new-form row a refusal by any result counts as EPERM): T12B-K5-result;
- `k5-stub-2d` (the stub left on the 2D form): T12B-K5-pass.

The calibration list (`step7a/calibration.txt`): `calibration_list.py` remade from the tree gives the same rows as
the committed `calibration.txt` (`CAL_ROWS_SAME=YES`, `CAL=PASS`). Two header lines differ: the input hashes it
records for `checker8/thresholds.json` and `docs/spec-v1.md`. Neither is this step's:
- `thresholds.json` was changed by step 5 (`bf64ebf`, `timing_limit_ns`);
- the committed list (`e77be9c`) records `docs/spec-v1.md` as `e3576b26`, the spec before that same commit's
  amendment, though the spec committed with it is `606b39a8`.
Record run 1 compared the whole file byte for byte and printed `CAL_SAME=NO` for these header lines alone. Its records
are kept in `build/`, not committed. Run 2 was stopped while it ran, for the Precedence table edit. Run 3, the
committed record, compares the rows and prints the header lines and the commits that changed those inputs. The list
is not remade into the repository here: Q-S1 (a) froze it with its sha256.

A4 (`step7a/a4.txt`): `DIFF=0 LISTED=0`, `DIFF_V7=0`. No committed lab or matrix run holds a new-form F4 row, so K5's
change moves no committed cell.

## 5. The host calibration rows of plan steps 5 and 6
Plan section 4's calibration list names host rows "made at plan step 5" (`h-tg-in`, `h-tg-after`, `h-tg-tick0`,
`h-tg-k3`, `h-tg-f7` (K1, K2, TG) and `h-doubt-gate`) and "made at plan step 6" (`h-doubt-root`, `h-doubt-fail`).
Steps 5 and 6 committed their behaviours as unit tests:
- `tests/host/test_t12b_timing.py`, on T-12's fixtures with chosen CYCLE lines made late; R396 item 4 names `h-tg-f7`
  "the unit test at plan step 5";
- `tests/host/test_t12b_doubts.py`'s T12B-DB-root-uid (a PASS withheld by "ran as root") and T12B-DB-apply (a FAIL
  standing with the doubt listed).
Neither step committed a section file or a named entry for those row ids. This step's K5 rows are named by their ids
in `tests/host/test_t12b_k5.py` (`ROWS`), so plan step 13 can print each one beside its expected verdict. For the
rows of steps 5 and 6, step 13 has to make them from those tests' inputs. Reported here, because `step5.md` and
`step6.md` do not say it.

## 6. Files, index and suite
Staged by path (`build/t12b/step7a-paths.txt`), with the tests' lists searched for them (`step7a/lists.txt`). Then
`step7a-files.sha256`, `index-step7a.txt` (`index_matches_tree=YES`) and the suite `step7a` (`suite-step7a*.txt`).
Next: plan step 7's K6 commit (K6 with the compliance computation).
