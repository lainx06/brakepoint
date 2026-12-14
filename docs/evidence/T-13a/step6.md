# T-13a step 6: the merge, the swapped checker, A1-A3, the close (NEXT B1)

## The swap commit and the merge
The owner's second message of NEXT B1 made this the owner's word: "when git ls-tree plant-2d checker8 prints nothing
(checker8/ has moved into checker/ on plant-2d), treat that as the owner's word that the swap commit exists and do step
6". A watcher (`until [ -z "$(git ls-tree plant-2d checker8)" ]; do sleep 60; done`, under `timeout 10800`) printed
`swap seen: plant-2d c51554ec465c8d2bbcc38a3a810f6435675b9770 at 18:52Z`; `git ls-tree plant-2d checker8 | wc -l`
printed 0 and `git ls-tree -r plant-2d --name-only checker | wc -l` 13 (c51554e: "T-12c scope item 1, the swap").

`git merge-tree --write-tree HEAD plant-2d` exit 0 (no conflict), then `git merge --no-ff -q -m "..." plant-2d`
exit 0: merge commit `d6af493` (parents `1121e98`, `c51554e`). No conflict, so no stop.

The merge left `checker8/` in the work tree holding only `__pycache__/` (seven `.pyc` files from this card's suite
runs at 12:58-12:59, ignored by `.gitignore`'s `__pycache__/`); removed (`rm -rf -- "${PWD:?}/checker8/__pycache__"`,
`rmdir`). The pin test checks `checker8/check.py`, not the folder, so stale bytecode cannot fail it.

## Red, then green: the checker brakepoint runs
- Test `tools/test_t13a_checker.py` (P1): `CHECKER` is `checker/check.py`, the file is in the tree, and
  `checker8/check.py` is not.
- Red (`red/checker.txt`, after the merge, `CHECKER` still `checker8/check.py`): `tests_run.py` on the checker,
  grade, diff, verify and words tests: 37 tests, failures=6 (P1, and the five tests that run the real checker:
  A1, A2 edit and cut, the shell entry, A3).
- The change: `cli/brakepoint.py` line 43, `CHECKER = "checker/check.py"`.
- Green (`green/checker.txt`): 37 tests OK.

## Red, then green: the checker's name line
The swapped checker's `matrix.json` holds no `checker` field (checker8's held `checker-v8-pre`), so `grade`'s summary
said "it names itself not recorded". Test G15 (`test_t13a_grade.StandIn.test_checker_name_line`): a matrix that names
its checker gives "(its matrix.json names it stand-in)", one that does not gives "(its matrix.json gives no name)".
Red (`red/grade-name.txt`): 20 tests, failures=2 (both subtests). The change: the summary's checker line. Green
(`green/grade-name.txt`): 38 tests OK (the checker, grade, diff, verify and words tests). Wording only; no cell, exit
code or file of the checker's changes.

## A4 again on the final source
`python3 -I -B docs/evidence/T-13a/mutants.py` on `cli/brakepoint.py` sha256 `03da75d2...` (`mutants-swapped.txt`):
`MUTANTS caught=12 of 12`, `MUTANTS=PASS`; every named test passed on the unmutated text first.

## A1-A3 and A5's paths, against the swapped checker
`python3 -I -B docs/evidence/T-13a/acceptance.py c51554e..HEAD 589f417..1121e98` (`acceptance.txt`; HEAD `d6af493`
with this step's changes in the work tree, `cli/brakepoint.py` sha256 `03da75d2...`, the committed text): `A1=PASS`,
`A2=PASS` (both planted copies equal to `host/verify_planted.py plant`'s, sha256 compared), `A3=PASS`,
`A5paths=PASS`, `ACCEPTANCE=PASS (4 items)`, exit 0. The A5 ranges in that file are the commits; this step's own
files are checked against LAB_PATHS in report.md (the index against `c51554e`).

## The Commands draft
`commands.md` gains two examples cut from `acceptance.txt` (grade on L1, diff on the AI-patch pair) and one sentence on
the planted copies' exits.

## Per-commit
Lists search (`suite/lists-s6.txt`, 12 files): host/a5-check.sh item 4 takes them (no absolute path or login word:
checked); the listings the swap added (`test_t12_readers.py`, `test_t12b_witness.py`, `test_t12_aisle.py`,
`test_t12_rule9.py`) take `*serial.log`, `*.scn`, `*excerpt*` and `*matrix.json` patterns: none of this card's files.
The walkers read `docs/evidence/*/runs/`: this card has none. `index_matches_tree=YES`.

## The suite after the merge: R417 item 2's form
The first suite run (`s6`, 10 files) gave `SUITE=FAIL`: 38 failures in tests/host. They are T-12c's named red set
(`docs/evidence/T-12c/step1/suite-swap-failures.txt`, 38 tests of test_t01f_scrub, test_t04e_verify_reports,
test_t04g_verify and test_verify_sh), each failing on `verify.sh: the tag checker-v8 is not in this clone (git fetch
--tags)`: the swapped `verify.sh` has `TAG=checker-v8`, and `git tag -l 'checker-v*'` lists checker-v1 to checker-v7
only. R417 (`docs/tasks/T-12c.md`) rules this case: item 1, the swap commit with exactly those 38 red and the same
tree's suite green in a scratch clone with a clone-only tag and records; item 2, "Every commit from the swap to the
owner's tag carries at most that named red set, shown the same way". This commit is one of those, so it is shown that
way (a note for the lead, N-10 in report.md, not a stop: the ruling covers it).
- `red_set.py` and `clone_suite.sh`: T-13a copies of T-12c's (diffs: paths `build/t12c` to `build/t13a` and
  `docs/evidence/T-12c/` to `docs/evidence/T-13a/` for the script itself, and the refs compared before and after are
  the tags, extras, master and the remote's, not plant-2d, which T-12c moves meanwhile). The named red set is read
  from T-12c's own file.
- This repository: `suite_par.sh s6` then `red_set.py s6`: `RED_SET=SAME`; with the two copies staged,
  `suite_par.sh s6b`, `red_set.py s6b`: `RED_SET=SAME` (38 red = the 38 named; 2557 not red; hero 56) (`suite/redset-s6b.txt`, `suite/summary-s6b.txt`).
- Scratch clone (the index's tree as one commit on HEAD): `clone_suite.sh s6p`: `CLONE_SUITE=PASS` (2595 tests, hero 56, `verify.sh --evidence-only` exit 0, 8 of 8; `suite/clone-s6p.txt`); the close,
  `clone_suite.sh s6c close` (`make host-test`, serial): `CLONE_SUITE=PASS` (2595 tests, 1311 s; hero 56; verify.sh 8 of 8; `suite/clone-s6c.txt`).
- `git fsck --full` (`suite/fsck-s6.txt`): run 1 exit 2, four objects missing; run 2 (`--name-objects`) exit 0, none
  missing, and the four objects are there (`git cat-file -t`: tree, tree, blob, tree). plant-2d moved to `65cc80d`
  (14:28 ET) during this step: T-12c commits into the same `.git`, so run 1 most likely read objects being written
  (UNVERIFIED: the writer was not seen). R305: rerun once, both recorded; the commit follows the clean run.
- Fast set (`suite/fast-s6.txt`): PASS 135 tests (the step 5 set and test_t13a_checker).

## Notes for the lead
- N-7, N-10 (report.md): the checker's name line; the suite in R417 item 2's form.
- The merged tree's `checker8/` held only ignored bytecode from this card's earlier suites; removed by hand.
