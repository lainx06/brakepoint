# T-13a step 4: `brakepoint verify` (NEXT B1; plan.md step 4)

Files: `cli/brakepoint.py` (verify added), `docs/evidence/T-13a/tools/test_t13a_verify.py` (6 tests).

## Red, then green
- Red: `python3 -I -B docs/evidence/T-13a/tests_run.py docs/evidence/T-13a/red/verify.txt test_t13a_verify.py` on the
  step 3 CLI (no verify): `Ran 5 tests`, `FAILED (failures=2, errors=8)`, exit=1 (`red/verify.txt`).
- First green (`build/`, not kept): 5 tests OK, 33 with grade and diff. Reading the change then showed a fault: the
  first `verify` ran `verify.sh` with the repository as its current folder, and `verify.sh` reads a relative
  `--runs FILE` from `$PWD`, so called from another folder it would read another list. A test was added first
  (`test_callers_folder_kept`) and run red on that code: `Ran 6 tests`, `FAILED (failures=1)`, `V2c: verify.sh runs in
  '<repo>', not the caller's folder` (`red/verify-cwd.txt`). Then the fix (no `cwd`: the caller's folder, stdin and
  environment, as a shell runs it).
- Green: `green/verify.txt`: `Ran 6 tests`, `OK`, exit=0; with grade and diff (`build/`, not kept): 34 tests OK.
- What the tests hold: a stand-in `verify.sh`'s exits 0, 1, 2, 3 and 7 come back unchanged; the arguments arrive
  unchanged (spaces, an empty one, `--help`); the caller's folder is kept; a TERM signal comes back as 143; a missing
  script gives 3; and the real `verify.sh`: `./brakepoint verify --help` and `./brakepoint verify --no-such-flag`
  exit 0 and 2 with stdout and stderr byte for byte those of `./verify.sh` with the same arguments. The full
  `./verify.sh --evidence-only` is not run by these tests (it clones about 390 MB per run); `verify` only passes it on.

## Per-commit
Lists search (`suite/lists-s4.txt`): host/a5-check.sh item 4 takes the 5 files (no absolute path or login word:
checked); the walkers are step 2's. `index_matches_tree=YES` (5 files: 4 added, 1 changed). Fast set (step 3's plus
`test_t13a_verify`): PASS 131 tests. Suite (suite-par): PASS 2573 tests, hero 56 (`suite/summary-s4.txt`).
