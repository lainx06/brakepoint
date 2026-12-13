# T-12b step 15, A7: the swap's dry run on a scratch clone (NEXT 134; R410, R411; plan section 6)

`docs/evidence/T-12b/swap/dryrun.sh COMMIT OUT` makes a fresh `git clone --shared` of this repository under `build/`,
checks out COMMIT, runs `swap.sh` there (65 patches), and then, all in the clone: a stand-in for the owner's baseline
step, the baseline gate, `make host-test` and `make hero-test`, and `./verify.sh --evidence-only`. Nothing in this
repository's tree, index, refs or tags changes (its last lines check it). The tag `checker-v8` exists in the clone
only (R411 item 2); `docs/verify-v8/` and `tests/baseline/verdicts.json` are made in the clone only (R411 item 3):
they are stand-ins, never the owner's baseline. Records: `dryrun/run<N>/` (copied by
`dryrun_record.sh`, this machine's paths written as names); the whole suite logs stay in `build/`, their sha256 in
each `suite-lines.txt`.

## Results: A7=PASS in run 2

| | Run 1 (`a66e8c9`) | Run 2 (`c96ef2e`) |
|---|---|---|
| swap | 65 patches applied | 66 patches applied |
| stand-in baseline (`check.py baseline` on `lab-20261116T222413Z`, 11 rows) | `rows=88 guarded=27 FAIL=6 INCONCLUSIVE=25 does not apply=57` | the same line |
| gate on the stand-in baseline | exit 0, `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)` | the same: exit 0 |
| gate with `--previous fbc7860:tests/baseline/verdicts.json` | exit 3, `baseline gate: DIFFERS (25 difference(s), none toward PASS)`; K6, K7, K8 listed as new | the same: exit 3; `lines=25 other_lines=0 cells=25 listed=25 unlisted=0 list_only=0` |
| `make host-test` (serial), `make hero-test` | `make host-test exit=2`, `host-test: FAIL (13 failures, 5 errors)` of 2216 tests run; `hero-test: PASS (56 tests, 0 skipped)` | `make host-test exit=0`, `host-test: PASS (2216 tests, 0 skipped)` (1224 s with hero-test); `hero-test: PASS (56 tests, 0 skipped)` |
| `./verify.sh --evidence-only` | exit 0; 8 run lines `verdicts EQUAL  replay SAME`; 8 report lines `EQUAL EQUAL`; stricter on 30 of the reports' verdicts | the same: exit 0, 8 and 8, 30 |
| planted edit row | `planted edit EXPECTED  a6 FAIL  checker exit 3  INCONCLUSIVE 40 of 40 cells` | the same line |
| planted cut row | `planted cut EXPECTED  a6 FAIL  checker exit 0  INCONCLUSIVE 40 of 40 cells  refused whole: simd.M3 ...` | the same line |
| this repository before and after | `status and refs before and after: same; tag checker-v8 here: 0` | the same line |
| the script's lines | `A7_SUITE=FAIL`, `A7_GATE=FAIL`, `A7_VERIFY=PASS exit=0 edit_row_expected=1 cut_row_expected=1`, `A7=FAIL`, exit 1 | `A7_SUITE=PASS`, `A7_GATE=PASS`, `A7_VERIFY=PASS exit=0 edit_row_expected=1 cut_row_expected=1`, `A7=PASS`, exit 0 |

## Run 1: A7=FAIL, for three reasons, each fixed in `c96ef2e` before run 2

1. **`A7_SUITE=FAIL`, 13 failures: two test files read the tree's baseline as a record of checker-v7's verdicts.**
   `tests/host/test_matrix_compare.py` (3 tests) and `tests/host/test_t12_aisle.py`
   (`test_verdicts_equal_row_by_row`, 10 rows of `lab-20261116T222413Z`) open `tests/baseline/verdicts.json` and expect
   checker-v7's cells in it. They pass on the swap commit and fail once the baseline is checker-v8's (the stand-in
   here; the owner's at the freeze). This is the swap's finding, and the dry run's stand-in baseline is what showed
   it: step 15's work clone kept checker-v7's baseline and passed. Fix: both read checker-v7's baseline from the
   owner's checker-v7 baseline commit `fbc7860`, through `tests/host/v7_side.py`'s new `baseline_text()` (git's
   objects, never the tree): patches `50-tests-test_matrix_compare.py.diff` (new), `50-tests-test_t12_aisle.py.diff`
   and `50-tests-v7_side.py.diff` (changed), reason `v7base` in `swap/reasons.txt` (now 66 patches, 302 hunks:
   `dryrun/run1/reasons-check.txt`, `REASONS=PASS`). Tried in run 1's clone, which holds the stand-in baseline:
   `suite-par.py --only` those two modules and `test_t04d_r165.py`: `only: PASS (26 tests, 0 skipped)`.
2. **`A7_SUITE=FAIL`, 5 errors: the run's own home had no git identity.** `tests/host/test_t04d_r165.py`'s
   `FreezeNewestTag` tests commit in scratch repositories ("empty ident name"). The script made an empty HOME for the
   run; it now writes a `.gitconfig` with a made-up identity there, as the owner's home has one. Not the swap's.
3. **`A7_GATE=FAIL`: the script's own expectation.** It wanted exit 0 from the gate's comparison with checker-v7's
   baseline. The gate's header documents exit 3 for "a verdict that moved away from PASS", which is what a stricter
   checker gives: 25 cells of the baseline's run go from PASS to INCONCLUSIVE, each a `CELL` line of `v8b-list.txt`
   for that run (`lines=25 other_lines=0 cells=25 listed=25 unlisted=0 list_only=0`, the corrected script's line
   tried on run 1's gate output), and none moves toward PASS. The expectation is corrected for that stated reason
   (CLAUDE.md: never change an expected output without one): the script wants exit 0, or exit 3 with no `GATE FAIL`
   line and every `GATE DIFF` cell named by the list.

The script's changes between the runs are items 2 and 3 only: `dryrun/script-diff.txt`. `A7_VERIFY=PASS` in run 1:
verify.sh on v8 exits 0 with the edit and cut rows as R411 expects.

## Notes for the lead

1. **The owner's v8 baseline on R55's run would hold no PASS cell** (`dryrun/run2/stand-in-baseline.json`, the same cells in run 1's: FAIL 6,
   INCONCLUSIVE 25, does not apply 57). `lab-20261116T222413Z` is older than d5aceed, so D5.4's doubt turns each of its
   25 PASS cells INCONCLUSIVE, as `v8b-list.txt` listed before any v8 code ran. The gate still guards the files and
   the 6 FAILs, but a move toward PASS has nothing to start from. Which run the v8 baseline uses is the owner's and
   the lead's choice at the freeze (checklist item 6); block L's L1 run is the only committed run of the new form.
2. The stand-in baseline's `--guard` list is checker-v7's baseline's extra guards (read from `fbc7860`'s "guarded"
   keys): `host/src_stamp.py`, `tests/host/sim_replay.c`, `host/baseline_gate.py`, `host/freeze_check.py`,
   `target/include/lab_judge.h`. The checker adds its own 13 files, the thresholds, the rules document, the run gate
   and the rows' fixtures: 27 guarded files.
3. The suite and verify.sh ran under `env -i` with PATH, LANG, TMPDIR and an empty HOME made for the run.
4. `host/matrix_compare.py` (T-04b's comparison of a matrix run with the owner's baseline) is tested on checker-v7's
   baseline only from the swap on; what it prints against a checker-v8 baseline is not tested (UNVERIFIED). With the
   stand-in's cells, a reference matrix run's PASS cells would meet INCONCLUSIVE baseline cells.
5. verify.sh's counts in the clone are the dry run's, not the freeze's: the freeze's own run gives the README's.
