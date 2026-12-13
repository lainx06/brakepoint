# T-13a step 3: `brakepoint diff` (NEXT B1; plan.md step 3)

Files: `cli/brakepoint.py` (diff and its device-use facts added; verify still absent, step 4),
`docs/evidence/T-13a/tools/test_t13a_diff.py` (9 tests), `t13a_common.py` (the stand-in checker takes `by_run`, a
matrix and an exit per judged run folder).

## Red, then green (the checker: `checker8/check.py`, before the swap)
- Red: `python3 -I -B docs/evidence/T-13a/tests_run.py docs/evidence/T-13a/red/diff.txt test_t13a_diff.py` on the
  step 2 CLI (grade only): `Ran 9 tests`, `FAILED (failures=3, errors=10)` (subtests counted), exit=1
  (`red/diff.txt`). A first red run had `test_exit3_bad_arguments` passing: the grade-only CLI refuses `diff` as an
  unknown command, also with exit 3. The test was made stricter before any diff code existed (each case's message
  must name its own problem: `run_b`, `no such run folder`, `--rows needs`), and the red run was made again; the kept
  `red/diff.txt` is that second run, every test failing.
- Green: the same command into `green/diff.txt`: `Ran 9 tests`, `OK`, exit=0; with `test_t13a_grade.py` beside it
  (`build/`, not kept): 28 tests OK.
- What the tests hold: cells side by side as the stand-in checker wrote them, with "same"/"differs"; exit 3 when run
  B's checker exits 3, 1 or writes no matrix.json (and B's cells still shown when written); default rows (A's, then
  B's that A lacks); bad arguments 3 with their own message; a committed copy remade and its facts read; the facts
  reader (the controller's pid from SPAWN, a log open by another pid not counted, DENIED and REJECT counts, SUMMARY's
  accept and log, "not recorded" without SPAWN, without CLIENT lines, without SUMMARY or without the section); and A3
  on the real checker: rows M1-M5, the log fact `no` (A) and `yes` (B) in every row, every shown cell equal to the
  checker's own matrix.json cell for that run, run directly.

## One look at the real output (A3 itself is step 6's, on the swapped checker)
`./brakepoint diff docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z
docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z`: exit 0; M1's K4 `INCONCLUSIVE` (A) beside `PASS` (B),
`differs`, every other cell of M1-M5 `same`; M1's facts: devices granted `lidar r, motor w` (A) and `lidar r, log w,
motor w` (B); SUMMARY log 0 (A) and 394 (B).

## Notes for the lead
- Both AI-patch runs record the same pids row by row (`SPAWN ... controller_pid=503830` in M1 of both, read from the
  serial logs with CR removed): the two boots ran the same sequence of processes. The facts reader takes the pid
  from each run's own SPAWN line, so the equal numbers change nothing.

## Per-commit
Lists search (`suite/lists-s3.txt`): host/a5-check.sh item 4 takes the 5 files (no absolute path or login word:
checked); the walkers are step 2's. `index_matches_tree=YES` (5 files: 3 added, 2 changed). Fast set (step 2's plus
`test_t13a_diff`): PASS 125 tests. Suite (suite-par): PASS 2567 tests, hero 56 (`suite/summary-s3.txt`).
