# T-12c plan for NEXT 137 (R419): f1's copies and readout, numbers, docs/verify-v8, f2's guard, the owner's commands

- Branch `plant-2d`, HEAD `70df1a5` (the owner's commit of R418-R419), master `2ac2596`. `next-137.txt`: sha256
  `b7abe9a5...`, equal to the hash `next.sh` printed. The same session as NEXT 136 (one compaction so far).
- Read: R419 in the card, the card's scope items 3-7 and A2-A5, the consoles `build/t12c/f1-console.txt` (last line
  `t12c-f: f1 exit=0`) and `f2-console.txt` (`STOPPED: make-matrix-ctl failed`, `t12c-f: f2 exit=1`), T-12b's block L
  scripts (`copy_runs_l.py`, `readout_l.py`), T-12b's `swap/dryrun.sh` (the stand-in baseline and records), T-01d's
  report (the owner's baseline steps B1-B4).

## The commits, in order (each: lists search, words search, index check, suite-par with `red_set.py`)

1. **f1's copies** (scope item 3): `copy_f1.py` copies the run folder to `runs/lab-20261213T210439Z/` (serial.log
   under its own name: the baseline step and the gate read a run folder under a card's `runs/`), the records to
   `f1/records/`, the console to `f1/console/`; `step3/copy-f1.txt`, `step3/copy-f1-check.txt`. With it, the change
   to `tests/host/test_t12_readers.py` that the committed serial.log needs (note N-1), red first.
2. **f1's readout** (A2 for f1): `readout_f1.py`, from T-12b's `readout_l.py`: the run gate, lab_test's rows against
   block L's L1 run, the records tied to the run folder, the decode, checker-v8's cells against block L's L1 cells
   with every difference explained by `lab_judge.h`'s change.
3. **`numbers.md` from f1** (scope item 7, A5): each number by a script from the committed copies, with file and
   line, and "in emulation, under these assumptions".
4. **`docs/verify-v8/<run>/` for the eight runs** of `docs/verify-runs.txt`, made by the fix commit's checker
   (`checker/check.py matrix <run> --rows <rows> --out docs/verify-v8/<run>`), compared with a second making.
5. **f2's guard** (R419 item 3): `build-t12c-f.sh` and `t12c-f-run.sh` accept commits after the built commit that
   change only listed paths (evidence, `docs/tasks/`, `docs/verify-v8/`, the baseline, host test files); the try
   shows a planted change under `target/` refused.
6. **The hand-off** `step3.md`: the owner's commands, one at a time: the baseline step on f1 (with what its record
   should show), the tag `checker-v8` on `013d2b5`, the f2 rerun after renaming the failed folder.

Stops (R405 item 1): a verdict of a committed run that changes; a cell of f1 that differs from block L's and is
not explained by `lab_judge.h`'s change; a red test outside the named 38 in a commit's suite; a rule or threshold.

## Readings taken (notes for the lead)

- **N-1. A committed new-form serial.log and T-12's reader tests.** Three tests of `tests/host/test_t12_readers.py`
  list every committed `serial.log` and want checker-v8 to read each section as checker-v7 does. They held while
  every committed log was in a committed form (T-12b kept block L's logs under another name for this reason, R407
  item 4). f1's run folder under `runs/` makes them red (`step3/readers-tests.txt`): checker-v7 refuses the T-07
  form. The card asks for copies the baseline step and the gate can read, which is a run folder with its
  serial.log. Taken as a note (R405 item 1: a list's membership): the three tests now tell a new-form section
  apart (`host/evidence.py`'s `section_form`) and want, for it, checker-v7's refusal and checker-v8's reading; every
  committed-form section and row is compared as before, with the same floors (1000 sections, 400 rows).
- **N-2. Which commit f2 builds.** Unchanged: `013d2b5`, the last commit that changes `checker/`; the owner's tag on
  it is what `make matrix-ctl`'s freeze check needs (R419 item 3).
- **N-3. The order of commits 3 and 4, and the fresh run's `matrix.json`** (added while working). `docs/verify-v8/`
  was committed before `numbers.md` (R419 item 3's own order), because scope item 7's last part ("the F8 count and
  margins under checker-v8 from A4's cells") reads the card's A4, whose cells are those records. The fresh run's
  checker-v8 reports that `numbers.md` cites are committed as `f1/verdicts/` without `matrix.json`: T-12's A5 test
  (`tests/host/test_t12_aisle.py`) takes every committed `docs/evidence/*matrix.json` as a record whose every row has
  an f0-f5 section, and this record's rows L1-L3 and D1 have none. With the file staged that test was red (4 tests:
  1 failure and 3 errors; commit beb468b's message says 3, the count of names in the record's last line;
  `step3/numbers-run1-red.txt`); left out, no test changes. The per-row `.json` files and `matrix.md` hold the same
  cells, and `f1_records.sh` makes the file again and prints its hash. Taken as a note (R405 item 1: a list's
  membership); the other reading, the test telling such rows apart, is the lead's to ask for.
- **N-4. Q-137-1: which F8 record scope item 7 means.** A4's cells (the eight runs) and the fresh lab run hold no
  row K8 applies to, so `numbers.md` gives a count of 0 and no margin, and gives no F8 number from any other record
  (the stricter reading of a case the card does not cover). Records with F8 rows judged by checker-v8 exist (T-07b's
  F8 rows, T-12b's block C); the lead says whether the README and the video cite one.
- **N-5. f2's guard (commit 5).** `build-t12c-f.sh` and `t12c-f-run.sh` now accept, after the built commit, changes
  under `docs/evidence/`, `docs/tasks/` and `docs/verify-v8/`, of `tests/baseline/verdicts.json`, and of one host
  test, `tests/host/test_t12_readers.py`. R419 item 3 names the first four; the fifth is 29c8025's change (N-1),
  made after R419 was written, a file no image is built from (R419's own criterion). It is named alone, not as
  `tests/host/test_*.py`: the stricter reading; any other path refuses with its name (the try plants
  `target/include/lab_judge.h`, `tests/host/sim_replay2d.c`, another host test and `README.md`). NEXT 136's try
  did not meet f2's freeze stop because its stand-in `make` runs no recipe; `guard_facts.sh` part 3 now runs the
  real `host/freeze_check.py` in a scratch clone at `013d2b5`, without a tag `checker-v8` (exit 1, 16 files: the
  owner's f2 stop) and with a clone-only one (exit 0). The scripts' sha256 change; f1's records name the earlier
  ones, as they were at f1's `repo_head` (`readout_f1.py`'s TIE lines read them there).
