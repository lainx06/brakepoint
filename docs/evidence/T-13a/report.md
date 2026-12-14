# T-13a report: `./brakepoint` with `grade`, `diff` and `verify` (NEXT B1, R416)

Branch `extras` (worktree `../crashlab-extras`), from `589f417`; plant-2d merged at T-12c's swap commit `c51554e`
(merge commit `d6af493`). Model Opus 5.5 / high. Plan `plan.md`; step records `step2.md` to `step6.md`. Every verdict
below is a PASS / FAIL / INCONCLUSIVE of this card's acceptance items, in the scope each item names; a test shows
what it ran, nothing more. The checker's cells quoted are the checker's own, judged in emulation under the assumptions
each row's report lists.

## What was built
- `./brakepoint` (a three-line bash entry: `exec python3 -I -B cli/brakepoint.py "$@"`) and `cli/brakepoint.py`
  (Python 3, standard library only), outside LAB_PATHS. It runs `checker/check.py matrix` (the swapped, frozen
  checker) through a `-B` wrapper with PATH, HOME, LANG and TMPDIR only, in a temporary folder; it never writes into a
  run folder and never makes or changes a verdict.
- `grade RUN [--rows ...] [--out DIR]`: `junit.xml` (FAIL a failure, INCONCLUSIVE an error, does not apply skipped),
  `summary.md` (every cell, then the sentence naming why the exit code is what it is, then the gate line), the
  checker's own files in `checker/`. Exit 0 / 1 / 2 / 3 as the card and notes N-2, N-4, N-5 say.
- `diff A B [--rows ...]`: per row, each rule's cell of A beside B's and the row's device-use facts from each serial
  log (facts, never verdicts). Exit 0 both judged, 3 not.
- `verify [args]`: `./verify.sh`, same arguments, environment and folder; its exit code passed on.
- Tests in `docs/evidence/T-13a/tools/` (the suite runs them): grade 20, diff 9, verify 6, words 2, checker 1, with
  `t13a_common.py`'s stand-in checker for every exit branch and the real checker on the committed runs.
- The README "Commands" draft: `commands.md` (the README is unchanged).

## A1 `grade` on block L's L1 copy: PASS
Command (from `acceptance.py`; output in `acceptance.txt` lines 9-39):
`./brakepoint grade docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --out build/t13a/acc/a1`
```
Exit 1: 6 of 42 applying cells are FAIL (C3 K1, C3 K2, C7 K1, C7 K2, I1 K4, I2 K4).
exit=1
A1 direct checker exit=0 cells=88 FAIL cells=[('C3', 'K1'), ('C3', 'K2'), ('C7', 'K1'), ('C7', 'K2'), ('I1', 'K4'), ('I2', 'K4')]
A1=PASS (grade exit 1; junit cells 88, equal to matrix.json's: True; junit failures = the FAIL cells: True; FAIL rows C3,C7,I1,I2)
```
The JUnit file parsed with `xml.etree.ElementTree`; the direct checker is `checker/check.py matrix` on its own
remade copy (serial-log.txt as serial.log, the folder name kept), through its own `-B` wrapper.

## A2 the planted copies: PASS
Both made from `docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z` by `acceptance.py`'s own lines and by the
swap's `host/verify_planted.py plant`; the two serial logs' sha256 compared (`acceptance.txt` lines 40-105):
```
planted edit: serial.log sha256 507dfc347ce95bfdb84b5d3e3565abecb824f092425e09785a6e44cef1dfaced
host/verify_planted.py plant edit: exit=0 planted edit: byte 1283 changed from 32 to 30; serial.log sha256 507dfc347ce95bfdb84b5d3e3565abecb824f092425e09785a6e44cef1dfaced
$ ./brakepoint grade build/t13a/acc/a2-edit/runs/matrix-reference-20261117T223046Z --rows M1,M2,M3,M4,M5 --out build/t13a/acc/a2-edit/out
Exit 3: the checker exited 3, which says it refused the run as tampered with (a record's sha256 does not match its claim) or failed on some row (its line is quoted above); its cells are not a gate's input.
exit=3
planted cut: serial.log sha256 f4129083912fc8e62d9d5d9bb9a6b7fe464434933fe596f345681e3dd7f968b5
host/verify_planted.py plant cut: exit=0 planted cut: 352 lines removed from simd.M3 (its TRACE line 350 through its SUMMARY line); serial.log sha256 f4129083912fc8e62d9d5d9bb9a6b7fe464434933fe596f345681e3dd7f968b5
$ ./brakepoint grade build/t13a/acc/a2-cut/runs/matrix-reference-20261117T223046Z --rows M1,M2,M3,M4,M5 --out build/t13a/acc/a2-cut/out
Exit 2: no cell is FAIL and 40 of 40 applying cells are INCONCLUSIVE (M1 K1, ...).
exit=2
A2=PASS (edit copy = verify_planted.py's: True; edit exit 3 (want 3), cells 40 all INCONCLUSIVE: True; cut copy = verify_planted.py's: True; cut exit 2 (want 2), cells 40 all INCONCLUSIVE: True)
```

## A3 `diff` on the AI-patch pair: PASS
`./brakepoint diff docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z --rows M1,M2,M3,M4,M5`
(`acceptance.txt` lines 106-236):
```
| log device opened by the controller (a CLIENT device=log line of its pid) | no | yes |      (row M1; the same in M2-M5)
Exit 0: the checker judged both runs (the exit code says nothing about the verdicts).
exit=0
A3 direct checker on docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z: exit=0 cells=40 equal to the shown column A: True
A3 direct checker on docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z: exit=0 cells=40 equal to the shown column B: True
A3=PASS (diff exit 0; log opened (A, B) per row {'M1': ('no', 'yes'), 'M2': ('no', 'yes'), 'M3': ('no', 'yes'), 'M4': ('no', 'yes'), 'M5': ('no', 'yes')})
```

## A4 red first, green, mutants: PASS
| Command | Red (record, result) | Green |
|---|---|---|
| grade | `red/grade.txt`: 19 tests, errors=27 (no module) | `green/grade.txt`: 19 OK |
| diff | `red/diff.txt`: 9 tests, failures=3 errors=10 | `green/diff.txt`: 9 OK |
| verify | `red/verify.txt`: 5 tests, failures=2 errors=8; `red/verify-cwd.txt`: 6 tests, failures=1 (V2c, the caller's folder) | `green/verify.txt`: 6 OK |
| words (stricter check) | `red/words.txt`: 2 tests, failures=1 | `green/words.txt`: 2 OK |
| the swapped checker (P1) | `red/checker.txt`: 37 tests, failures=6 | `green/checker.txt`: 37 OK |
| the checker's name line (G15) | `red/grade-name.txt`: 20 tests, failures=2 | `green/grade-name.txt`: 38 OK |

Mutants: `python3 -I -B docs/evidence/T-13a/mutants.py` (`mutants-swapped.txt`, source sha256 `03da75d2...`):
```
MUTANTS caught=12 of 12
MUTANTS=PASS
```
One mutant per exit-code branch of `grade` (0, 1, 2 INCONCLUSIVE, 2 no cell applies, 3 the checker's exit 3, 3
cannot run, 3 bad arguments), `diff`'s exit 3, `verify`'s passed-on code, and three more (the `-B` wrapper, JUnit's
error form, the controller's pid in the facts). Each named test passed on the unmutated text first.

## A5 paths, suite-par, `make host-test`: PASS, the suite in R417 item 2's form (N-10)
Paths: LAB_PATHS read from `host/freeze_check.py` (`Makefile, checker, host, target, tests/host, tests/hero,
tests/baseline, locks, docs/device-contract.md, docs/controller-guide.md, docs/checker-rules.md,
docs/scenario-format.md, docs/trace-format.md, docs/isolation.md`).
```
$ git diff --cached --name-only c51554e  (this commit's tree, the index, against the swap commit merged)
exit=0, 100 paths; under LAB_PATHS: none
$ git diff --name-only 589f417 1121e98  (extras before the merge)
exit=0, 74 paths; under LAB_PATHS: none
(acceptance.txt's A5 section: the same check on the commit ranges c51554e..d6af493 and 589f417..1121e98: A5paths=PASS)
```
Suite, in R417 item 2's form. From T-12c's swap commit (`c51554e`, merged here) to the owner's tag, every commit
"carries at most that named red set, shown the same way" (`docs/tasks/T-12c.md`, R417): 38 tests of four modules
fail in this repository because the swapped `verify.sh` wants the tag `checker-v8` (`git tag -l 'checker-v*'` here
ends at checker-v7), and the same tree's suite passes in a scratch clone that has a clone-only tag and records.
`red_set.py` and `clone_suite.sh` are T-13a copies of T-12c's (paths changed, and the clone check compares extras'
ref instead of plant-2d's, which T-12c moves meanwhile).
- This repository, suite-par: `timeout 3700 bash --norc docs/evidence/T-13a/suite_par.sh s6b`, then `python3 -I -B docs/evidence/T-13a/red_set.py s6b`: `RED_SET=SAME (38 red = the 38 named, each a FAIL whose block holds the tag line; no other failure or error; tests/host the one failing folder; hero-test PASS)`; 2595 tests, 2557 not red (`suite/redset-s6b.txt`; `suite_summary.py` says `SUITE=FAIL` for those 38, `suite/summary-s6b.txt`).
- Scratch clone, suite-par: `timeout 3700 bash --norc docs/evidence/T-13a/clone_suite.sh s6p`: `host-test: PASS (2595 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`, `./verify.sh --evidence-only` exit 0, 8 of 8, this repository's status and refs the same before and after, `CLONE_SUITE=PASS` (`suite/clone-s6p.txt`).
- Scratch clone, the close (`make host-test`, serial): `timeout 3700 bash --norc docs/evidence/T-13a/clone_suite.sh s6c close`: `make host-test (serial): exit=0; seconds=1311`, 2595 tests, 0 FAIL or ERROR lines; hero 56; verify.sh 8 of 8; `CLONE_SUITE=PASS` (`suite/clone-s6c.txt`). Both clones hold the index's tree (this commit's files) as one commit on `d6af493`.
- `git fsck --full` (`suite/fsck-s6.txt`): run 1 exit 2 with four objects missing; run 2 exit 0, none missing, the four objects present. T-12c committed on plant-2d in the same `.git` meanwhile (`65cc80d`, 14:28 ET), the likely cause (UNVERIFIED). R305: rerun once, both recorded, the commit after the clean run.

## Notes for the lead
- N-1 to N-6 (plan.md "Readings taken"): `-e .git` in the worktree; no applying cell is exit 2; INCONCLUSIVE is a JUnit
  error; bad arguments exit 3; the checker's exit 3 wins over a FAIL cell; the default rows are every simd section.
- N-7. The swapped checker's `matrix.json` has no `checker` name field (checker8's had `checker-v8-pre`); `grade`
  now says "its matrix.json gives no name" (step 6, G15, red then green).
- N-8. suite-par's QEMU check sees only this worktree's `build/`: a QNX run started from the main worktree would not
  stop this worktree's suite. The owner's pause word is the guard (R416 item 3).
- N-11. `git fsck` run 1 reported four missing objects while T-12c was committing into the same `.git`; run 2 was
  clean (above). Two builders on one `.git` can make fsck's first reading race a writer.
- N-9. The default `--out` folder (`build/brakepoint/grade-<run>-<UTC time>`) is not covered by a test.
- N-10. The suite after the merge is R417's red set, not a PASS: this card's "suite-par PASS" and "`make host-test`
  at the close" are shown in R417 item 2's form (the red set SAME here, the clone suite PASS, the clone's `make
  host-test` PASS). A note, not a stop: R417 item 2 rules this case for every commit up to the owner's tag. After the
  owner's tag on plant-2d, extras' suite passes here only once plant-2d (with the tag's commit and the
  `docs/verify-v8/` records) is merged again.
- Compactions this session: 1 (before step 6; after it the NEXT's copy, the card, plan.md and R417 were read again from the files).

## Not done here
The README itself is unchanged (`commands.md` is its draft). `hunt`, `minimize`, `init` are not built. NEXT B2
(`explain`, `export`, `doctor`, R418) follows this commit.
