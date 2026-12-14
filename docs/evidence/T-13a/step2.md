# T-13a step 2: `brakepoint grade` (NEXT B1; plan.md step 2)

Files: `brakepoint` (the bash entry), `cli/brakepoint.py` (grade only; diff and verify come in steps 3 and 4, each
with its own red), `docs/evidence/T-13a/tools/t13a_common.py` (helpers, not a test module) and
`test_t13a_grade.py` (19 tests), `docs/evidence/T-13a/tests_run.py` (runs named modules as run.py discovers them and
writes the output with the repository's path as `<repo>`).

## Red, then green (the checker: `checker8/check.py`, this tree's, before the swap)
- Red: `python3 -I -B docs/evidence/T-13a/tests_run.py docs/evidence/T-13a/red/grade.txt test_t13a_grade.py` with
  neither `brakepoint` nor `cli/` in the tree: `Ran 19 tests`, `FAILED (errors=27)` (subtests counted), each
  `ModuleNotFoundError: No module named 'brakepoint'`; exit=1 (`red/grade.txt`).
  A first try with `python3 -I -m unittest` from the tools folder never imported the module (`-I` leaves the current
  folder off `sys.path`): not a red, not kept; hence `tests_run.py`.
- Green: the same command into `green/grade.txt`: `Ran 19 tests`, `OK`, exit=0.
- What the tests hold: stand-in checkers for every exit branch (0; 1 with FAIL beside INCONCLUSIVE; 2 for
  INCONCLUSIVE and for no applying cell; 3 for the checker's exit 3 beside a FAIL cell, for eight ways the checker
  cannot give a result, for a missing checker and for seven kinds of bad arguments), the JUnit form read back as CI
  reads it, the summary (every cell, the gate line last, the printed text = summary.md), default rows, the committed
  copy remade without changing it, the checker's environment and -I/-B, the wrapper giving a grandchild -B; and the
  real checker on L1's copy (exit 1; junit cells = the checker's own matrix.json cells, run directly; FAIL rows C3,
  C7, I1, I2) and on the planted edit (exit 3) and cut (exit 2) copies, 40 cells INCONCLUSIVE each; and `./brakepoint`
  itself (exit 1 on L1, 3 without a run).

## One look at the real output (not a record of A1, which is step 6's, on the swapped checker)
`./brakepoint grade docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --out
build/t13a/look/l1`: exit 1, `Exit 1: 6 of 42 applying cells are FAIL (C3 K1, C3 K2, C7 K1, C7 K2, I1 K4, I2 K4).`;
junit.xml tests=88 failures=6 errors=0 skipped=46.

## Per-commit
Lists search (`suite/lists-s2.txt`): the same listings as step 1; host/a5-check.sh item 4 takes all 7 files (no
absolute path or login word in any: checked), P-01b's reader lists `*.sh` only (`brakepoint` has no suffix), the
walkers read `docs/evidence/<card>/runs/`, which this card never makes. `index_matches_tree=YES` (7 files). Fast set
(`suite-par.py --failfast --only test_t13a_grade test_a5_check test_p01b_forms test_t04b_r141 test_t04d_r165
test_t04d_r166_decoder test_t12b_doubts`): PASS 116 tests. Suite (suite-par): PASS 2558 tests, hero 56
(`suite/summary-s2.txt`).

## Notes for the lead
- The checker's run gate child writes `host/__pycache__` into the checkout when started without the -B wrapper (the
  plan's probe). The suite's own modules write `__pycache__` folders too (suite-par runs `python3 -I` without -B), so
  the test is on the wrapper's behaviour (a grandchild has `dont_write_bytecode`), not on the tree.
