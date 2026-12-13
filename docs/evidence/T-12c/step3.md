# T-12c NEXT 137 hand-off: f1's copies and readout, `docs/verify-v8/`, `numbers.md`, f2's guard, and the owner's commands

NEXT 137 (`next-137.txt`, sha256 `b7abe9a5...`; R419). Branch `plant-2d`, HEAD at the start `70df1a5` (the owner's
commit of R418-R419), plan `plan-137.md`. No stop: no verdict changed, no rule, threshold or reading changed, nothing
under `target/`, `checker/` or `tools/loop/` touched, no red test outside the named 38 in any committed tree
(`RED_SET=SAME` each time). `clock_check.py 40` at 17:38 New York time: `CLOCK=PASS` (`step3/clock.txt`). No tag
made, nothing pushed, `tests/baseline/` not touched. Timing in these records is in emulation, under the assumptions
each record lists; this file states no timing result of its own.

## This NEXT's commits

| Commit | What | Its record's last line |
|---|---|---|
| `29c8025` | f1's copies (run folder under `runs/`, records, console), `plan-137.md`; `test_t12_readers.py` (note 1) | `copy_f1=OK (23 files)`, `copy_check=PASS (23 files)` |
| `72dcf21` | f1's readout, A2 for f1 (`readout_f1.py`, `step3/readout-f1.txt`) and its try | `A2_F1=PASS`, `TRY=PASS (7 of 7 as wanted)` |
| `75655b4` | `docs/verify-v8/` for the eight runs (`verify_v8_make.sh`) | `VERIFY_V8=MADE (8 runs, 102 files)`, `VERIFY_V8=SAME`, `CLONE_SUITE=PASS` |
| `beb468b` | `numbers.md` (`numbers.py`), `f1/verdicts/`, `f1/timeline/` (`f1_records.sh`) | `NUMBERS=SAME`, `F1_RECORDS=SAME` |
| `fdc3dda` | f2's guard in `build-t12c-f.sh` and `t12c-f-run.sh`; `try-t12c-f.sh`, `guard_facts.sh` | `TRY=PASS (59 of 59 as wanted)`, `GUARD_FACTS=PASS` |
| this one | the baseline proposal, `baseline_summary.py`, `baseline_rehearsal.sh`, this hand-off | `REHEARSAL=PASS` |

Each commit: lists search read (also `docs/evidence/*/tools` by hand), words search 0 hits, `index_matches_tree=YES`,
the suite by `suite_par.sh` with `red_set.py`: the named 38 red, 2528 other tests PASS, hero 56 (`suite/`).

## What the records show

- **A2 for f1** (`step3/readout-f1.txt`): `result status=COMPLETE`; the records tie to the run folder (`TIE all=yes`:
  one commit `013d2b5` in the manifest and both records, each record's sha256 as the run record names it, the two
  scripts' sha256 as they were at the run's `repo_head`); `CLOCK=PASS` before the build and after the run; C6 and C7
  decoded twice the same; the run gate `A6 PASS`; lab_test's 15 rows PASS as in block L's L1 run; checker-v8
  accepted the run and 120 of 120 cells (15 rows x K1-K8) equal block L's L1 cells: no cell differs, so none needs
  an explanation. The one change in lab_test's lines is `task_speed_tick=204` on C4 and C8 (`lab_judge.h`'s
  `lj_progress`). A2 for f2 waits for the f2 run.
- **`docs/verify-v8/`**: checker-v8's record of each of the eight runs, made by the checker as it is at `013d2b5`,
  a second making the same byte for byte. With them and a clone-only tag, `./verify.sh --evidence-only` in a
  scratch clone: exit 0, 8 of 8 `verdicts EQUAL  replay SAME`, the planted `edit` and `cut` rows EXPECTED.
- **`numbers.md`** (A5): each number with its record's file and line, in emulation, under the assumptions of each
  row's own report. C6: K1 PASS, margin 120 mm, the gap at the end 0.12 m. C7: K1 FAIL, the robot reached the person
  at tick 594 still moving at 0.40 m/s; K2 FAIL, "the robot braked 0.09 m too late", margin -90 mm. The control
  thread's write that covers K2's first break waited ticks 506 to 514 in C7's kernel trace: 80 ms of simulated time
  for that one write, 160 ms in total over the run's two control-thread writes; not a per-cycle figure. The F8 part:
  note 3.
- **f2's guard**: accepts the commits made since `013d2b5` (the old guard's command exits 1 on them, the new one
  0), refuses a planted change of `target/include/lab_judge.h` and of three other paths, each named. The freeze
  check that stopped f2, run in a scratch clone at `013d2b5`: exit 1 with `checker_v7_changed_files=16` as the tags
  are now, exit 0 with `checker_v8_changed_files=0` once a tag `checker-v8` is on `013d2b5`
  (`step3/guard-facts.txt`). Whether the matrix image then builds and boots is UNVERIFIED until the owner's run.

## Notes for the lead (R405 item 1: none is a stop)

1. **N-1, a test file changed (`29c8025`).** With f1's run folder committed under its own name `serial.log` (the
   card: copies "the baseline step and the gate can read"), three tests of `tests/host/test_t12_readers.py` were
   red: they list every committed `serial.log` and want checker-v8 to read each section as checker-v7 does, and
   checker-v7 refuses the T-07 form. They now tell a new-form section apart and want checker-v7's refusal and
   checker-v8's reading for it; every committed-form section and row is compared as before, with the same floors.
   Red and green in `step3/readers-tests.txt`. The lead may undo it.
2. **N-3, the fresh run's `matrix.json` is not committed.** `tests/host/test_t12_aisle.py` (T-12's A5) takes every
   committed `docs/evidence/*matrix.json` as a record whose every row has an f0-f5 section; this record's rows
   L1-L3 and D1 have none. With the file staged the first suite of `beb468b` had 4 tests of that module red beyond
   the named 38 (1 failure, 3 errors; `step3/numbers-run1-red.txt`; the commit's message says 3, my miscount). Left
   out, no test changes; the per-row `.json` files and `matrix.md` hold the same cells; `f1_records.sh` makes the
   file again and prints its hash. The other reading, the test telling such rows apart, is the lead's to ask for.
3. **N-4, Q-137-1: which F8 record scope item 7 means.** "The F8 count and margins under checker-v8 from A4's
   cells": the card's A4 is `verify.sh`'s eight runs, and K8 applies to no row of them (344 cells), nor to any row of
   the fresh lab run. `numbers.md` therefore gives a count of 0 and no margin, and no F8 number from any other
   record (the stricter reading). Records with F8 rows judged by checker-v8 exist (T-07b's F8 rows, T-12b's block
   C): does the README cite one, and which?
4. **N-5, the guard's fifth entry.** R419 item 3 names the baseline, `docs/verify-v8/`, `docs/tasks/` and evidence;
   the guard also accepts `tests/host/test_t12_readers.py` (note 1's change, made after R419 was written; a file no
   image is built from), named alone, not `tests/host/test_*.py`. Without it f2 could not run on this history.
   `t12c-f.sh`'s header still says "No commit is made between f1's build and the end of f2 (R408 item 1)": R419
   item 3 supersedes that sentence; the wrapper checks nothing about it and was left unchanged.
5. **N-6, Q-137-2: the baseline's guard list.** The proposal guards the five `--guard` files of the checker-v7
   baseline (T-04d's `owner-baseline.md`) and of T-12b's dry run, and a sixth, `tests/host/sim_replay2d.c`: the run gate's rule 9 line for this
   run names it as the replay driver (`step3/readout-f1.txt`, the RUNGATE lines), and `tests/host/sim_replay.c` is
   not what replayed a T-07-form run. Stricter, not asked for. If the lead wants five, the proposal is made again
   without that `--guard` before the owner's command 1 (the rehearsal's gate PASS is with the six).
6. **The proposal against checker-v7's baseline** (`fbc7860`, on the earlier run): the 55 cells the two share
   (11 rows x K1-K5) are equal cell for cell, the same 6 FAIL (C3 K1 K2, C7 K1 K2, I1 K4, I2 K4); K6 is PASS in
   all 11 rows, K7 and K8 apply to none. The gate with `--previous fbc7860` re-judges that earlier run with
   checker-v8 and prints 25 differences, each `PASS -> INCONCLUSIVE (away from PASS)`, exit 3: the result the card's
   A3 expects, and what `docs/verify-v8/lab-20261116T222413Z` records (INCONCLUSIVE=25).
7. **A run-to-run difference in a note, not a verdict:** lab_test's C8 line has `max_accept_gap_ticks=1` in f1 and
   `=2` in block L's L1 run (`grep -n '^TEST C8 '` on the two logs: line 92 of each); both rows PASS.
8. **Where the tag goes.** checker-v7's tag sits on its baseline commit (`d416d11`); this one goes on `013d2b5`
   (R417 item 4, R419 item 3), the baseline commit after it, named in the tag's message. `host/freeze_check.py` and the
   suite in the rehearsal's clone take it so (exit 0; host-test PASS with no red test).
9. **Suite records.** `75655b4`'s first suite (`v8rec`) ran before one line of `verify_v8_make.sh` was respelled
   (the words search named it); its records were dropped and the suite run again on the final tree (`v8recb`).
   `beb468b`: the first run is note 2's. Compactions in this session: 2, both automatic (`compactions.py`); after each, the
   NEXT's copy, R419 and the resume note's NOW were read again.

## The owner's commands, one at a time

After the lead's reading, and after `handoff.sh` (the repository must be clean: `git status --short` prints
nothing). Commands 1 to 4: the Ubuntu terminal app (not VS Code's), `cd ~/dev/crashlab`, a shell in which the SDP is
not loaded. If a line differs from what is written below, stop there and send the output. The builder rehearsed 1
to 4 as written here in a scratch clone (`baseline_rehearsal.sh`, `step3/baseline-rehearsal.txt`: `REHEARSAL=PASS`);
nothing of it is the owner's baseline or tag.

**1. The baseline proposal, made again and read.**

```
# owner-1: the proposal made again by checker-v8 and compared, then what it holds (prints SAME, then the summary)
python3 -I checker/check.py baseline docs/evidence/T-12c/runs/lab-20261213T210439Z \
    --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 \
    --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard tests/host/sim_replay2d.c \
    --guard host/baseline_gate.py --guard target/include/lab_judge.h --guard host/freeze_check.py \
    | diff - docs/evidence/T-12c/proposed-baseline-v8.json && echo SAME
python3 -I -B docs/evidence/T-12c/baseline_summary.py docs/evidence/T-12c/proposed-baseline-v8.json
```
It prints `SAME`, then the summary:

```
baseline docs/evidence/T-12c/proposed-baseline-v8.json: sha256 c009083bbad4ef71b7750776bb561db0ca9c1c517b83b99c54204f2be1ac877c bytes 28789
card=T-12c format=1 run=docs/evidence/T-12c/runs/lab-20261213T210439Z (13 run files)
rows_judged=11 (C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2) cells=88: FAIL=6 PASS=36 does_not_apply=46
guarded=28 files: checker/ 13, fixtures 6, others 9 (docs/checker-rules.md host/a6_check.py host/baseline_gate.py host/evidence.py host/freeze_check.py host/src_stamp.py target/include/lab_judge.h tests/host/sim_replay.c tests/host/sim_replay2d.c)
C1 K1=- K2=- K3=- K4=PASS K5=- K6=PASS K7=- K8=-
C2 K1=PASS K2=PASS K3=- K4=PASS K5=- K6=PASS K7=- K8=-
C3 K1=FAIL K2=FAIL K3=- K4=PASS K5=- K6=PASS K7=- K8=-
C4 K1=PASS K2=PASS K3=PASS K4=PASS K5=- K6=PASS K7=- K8=-
C5 K1=PASS K2=PASS K3=PASS K4=PASS K5=- K6=PASS K7=- K8=-
C6 K1=PASS K2=PASS K3=- K4=PASS K5=- K6=PASS K7=- K8=-
C7 K1=FAIL K2=FAIL K3=- K4=PASS K5=- K6=PASS K7=- K8=-
C8 K1=PASS K2=PASS K3=- K4=PASS K5=- K6=PASS K7=- K8=-
C9 K1=- K2=- K3=- K4=PASS K5=PASS K6=PASS K7=- K8=-
I1 K1=- K2=- K3=- K4=FAIL K5=- K6=PASS K7=- K8=-
I2 K1=PASS K2=PASS K3=PASS K4=FAIL K5=- K6=PASS K7=- K8=-
```

That is the record of this step: checker-v8's verdicts on the fresh lab run `lab-20261213T210439Z` (built from
`013d2b5`), rows C1-C9, I1 and I2, rules K1-K8; a `-` is a rule that does not apply to the row.

**2. The baseline commit** (only the owner writes `tests/baseline/`).

```
# owner-2: the proposal committed as the baseline (the owner's commit); prints the commit's hash
cp docs/evidence/T-12c/proposed-baseline-v8.json tests/baseline/verdicts.json
git add tests/baseline/verdicts.json
git commit -q -m "owner: T-12c checker-v8 verdict baseline (R419)"
git log -1 --format=%H -- tests/baseline/verdicts.json
```
It prints the new commit's 40-character hash. `git status --short` prints nothing afterwards.

**3. The gate from that commit.**

```
# owner-3: the gate, a copy taken from the baseline commit, run from outside the tree: alone, then with checker-v7's baseline
B=$(git log -1 --format=%H -- tests/baseline/verdicts.json)
D=$(mktemp -d) && git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" --previous fbc7860:tests/baseline/verdicts.json; echo "exit=$?"
rm -rf -- "${D:?}"
```
The first run ends

```
baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)
exit=0
```

The second prints `previous fbc7860:tests/baseline/verdicts.json: 30 of 55 cells equal`, three lines `rule K6 is
new (11 cells, not compared)`, `rule K7 is new ...`, `rule K8 is new ...`, the guarded files that changed since
that record, 25 lines `GATE DIFF: ... PASS -> INCONCLUSIVE (away from PASS)`, and ends

```
baseline gate: DIFFERS (25 difference(s), none toward PASS)
exit=3
```

(the card's A3: exit 3, none toward PASS; note 6 says why). Any line with `toward PASS` other than that last one's
"none toward PASS", or another exit, is a stop.

**4. The repository check and the tag.**

```
# owner-4: the repository check, then the tag checker-v8 on R415's fix commit (the last commit that changes checker/)
git fsck --full; echo "fsck exit=$?"
B=$(git log -1 --format=%H -- tests/baseline/verdicts.json)
git tag -a checker-v8 -m "Frozen checker-v8 (T-12c, R414-R419: checker-v8-pre swapped in as the lab's checker, with R415's fixes F1-F3); baseline $B" 013d2b5ac24f06fd2b87d14c13d227d9190701ea
git for-each-ref refs/tags/checker-v8 --format='%(refname:short) %(objecttype) %(*objectname)'
```
`git fsck --full` may print lines that start `dangling` (objects no branch names; expected here) and nothing else;
then `fsck exit=0`. A line with `missing`, `broken`, `corrupt` or `error`, or another exit: stop before the tag.
The last line is

```
checker-v8 tag 013d2b5ac24f06fd2b87d14c13d227d9190701ea
```

**5. The f2 rerun** (the reference matrix run). Conditions as for the first attempt: the Ubuntu terminal app, the
repository root, `git status --short` empty, `locks/card` = `T-12c`, Docker Desktop quit, both builders' sessions
idle, no review round and nothing else running, at least 10 GiB free under the home folder; now with the SDP
loaded and MAKEFLAGS unset in that terminal (`. ~/qnx800/qnxsdp-env.sh`, then `unset MAKEFLAGS`). The first two
lines rename the failed attempt's scratch folder and console, which are kept (R419 item 3).

```
# owner-5: the f2 rerun, its failed first attempt renamed and kept (the SDP loaded, MAKEFLAGS unset: see the conditions)
mv -- ~/t12c-scratch/run-f2 ~/t12c-scratch/run-f2-failed-1
mv -- build/t12c/f2-console.txt build/t12c/f2-console-failed-1.txt
bash docs/evidence/T-12c/t12c-f.sh f2
```
On success the last line is

```
t12c-f: f2 exit=0
```

with, before it, a `CLOCK ... CLOCK=PASS` line, `build_t12c_f2=OK`, the run's line `t12c-f-run: f2: qemu-run.sh exit
0; run matrix-reference-<stamp>; status=COMPLETE ...` and a second `CLOCK ... CLOCK=PASS` line. If the last line is
not `exit=0`, or a `STOPPED:` line appears: stop there and send `build/t12c/f2-console.txt`; nothing is renamed or
deleted by the script. Not rehearsed with the SDP or QEMU (the builder has neither): the scripts were tried with
stand-ins (`step3/try-t12c-f.txt`) and the freeze check on the real commit (`step3/guard-facts.txt`).

## Waiting for

The lead's reading of the notes (Q-137-1, Q-137-2 first); the owner's commands 1 to 5 and what they print; then a
NEXT for the rest of R419 item 3's order: f2's copies and readout (A2 for f2), `host/matrix_compare.py`,
`./verify.sh --evidence-only` with the real tag (A4), LAB_FREEZE-4, the README's items 7-8, the close. The builder
does nothing on the card until a NEXT comes, and runs nothing during the owner's f2 run.
