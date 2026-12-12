# T-12b stop 14c: block C's readout, and three rows that did not give their listed result (NEXT 125 items 2 and 4)

Builder stop note, committed with block C's readout in one commit on R402's `7b5a5e5`, plant-2d. Block L's scripts are
not written: NEXT 125 item 3 comes only when every block C row gave its listed result, and three did not (item 4).
Nothing under `target/` changed.

## What ran and what is committed
- **The owner's build** on `7b5a5e5` (R402 item 4's order): `build/t12b/build-t12b-c-console.txt` ends `exit=0`; the
  record `~/t12b-scratch/block-c/records/build-t12b-c.txt` (sha256 399e3164) ends `build_t12b_c=OK` with `trial=SAME`
  and `mutants_built=yes`.
- **Block C**, run alone by the owner: run `t12bc-20261211T230743Z`, 23:07:43Z to 23:10:42Z (3 min), `qemu_rc=0
  stop_how=guest done_lines=1`, serial.log sha256 bd3ef52f, 7 335 171 bytes; run-block.sh's log ends `run-block: block
  exit=0` and its guard file `execguard: PASS (execs checked: 440; ...)`. The builder was idle from the build's start
  to the block's end, and read the console lines from run-block.sh's own log (`build/run-block/<sha>-<time>.log`,
  copied); run-block.sh's lines before the block started are not in that log.
- **The copies** (`docs/evidence/T-12b/copy_runs_c.py`, T-11b's `copy_runs.py` with block C's inputs, each pinned by
  sha256 and size): `runs/t12bc-20261211T230743Z/` (run.txt, the three QEMU-line files, `serial-excerpt.txt` with the
  od lines of the 88 DUMP sections left out), `runs/build-c/` (build record, clone-ref manifest, console),
  `runs/run-block/` (log, guard; the excerpt is not in this commit: Q-14c-4); `readout/copy-c.txt` `copy_runs=OK (10 files)`, `readout/copy-c-check.txt`
  `copy_check=PASS (10 files)`. No `serial.log`, `deploy-manifest.txt` or `ktrace/` name and no `lab-` or `matrix-`
  folder (the walkers of every card's `runs/`: `tests/host/test_t12b_doubts.py:74-77`, `test_t12_aisle.py:113`,
  `test_t04b_r141.py:332-340`, `test_t04d_r165.py:243-249`, `test_t04d_r166_decoder.py:265-272`,
  `host/baseline_gate.py:386`), the layout T-11b's copies have.
- **The readout** (`docs/evidence/T-12b/readout_c.py`, `--selftest` 6 of 6): `readout/readout-c.txt`, exit 1. Its first
  line says the run gate is not run and why (R401 item 2); `BLOCK` checks ten facts of the records (all `yes`); the
  `MUTANTS` line says how the two programs were built (R402 item 2: clone-mut's one commit `aed3fae45b51` on
  `7b5a5e5f1ad7`, each program's sha256 the same in clone-mut's build and in image t12bc); `TIE` (run.txt's repo_head
  is the manifest's git_commit, the build record's sha256 is run.txt's, 8 staged files added to the manifest); one
  `ROW` line per row with its calibration lines (R402 item 3); one `CAL` line per listed cell.

## The results (readout-c.txt's CAL lines)
| Row | Cell | Expected | Given | Result |
|---|---|---|---|---|
| ss-f0, ss-f1, ss-f2 | K4 | FAIL | FAIL | caught (3) |
| ss-f1 | K1, K2 | PASS | PASS | as-expected |
| ss-f2 | K3 | PASS | PASS | as-expected |
| qs-f0 (cruise), qs-f1 (person), qs-2d | K4 | FAIL | FAIL | caught (3) |
| **qs-f2, qs-f3** | K4 | FAIL | **PASS** | **missed (2)** |
| lb-d0 | K1, K2 | PASS | PASS | as-expected |
| lb-d30, lb-d60, lb-d100, c7-whole | K2 | FAIL | FAIL | caught (4) |
| c7-cut | K2 | INCONCLUSIVE | INCONCLUSIVE | as-expected: its own row gate refused it ("section simd.c7-cut is not clean: line 9: DONE inside open section simd.c7-cut"); `slay -9 -f simd` exited 1, the number of processes it acted on (QNX `slay` docs, "Exit status"), the runner's EXIT line `simd_rc=-1`, the controller killed by the runner |
| f7-person | K1, K2 | INCONCLUSIVE | INCONCLUSIVE | as-expected in value, **not for the listed reason** ("the run has no section hog.f7-person") |
| **f7-person** | TG | outside | **unreadable** | **differs (1)** |

`CAL target caught=10 missed=2 inconclusive=0 as_expected=8 differs=1 rows=21`; with step 13's host rows
(`caught=31 missed=0 inconclusive=0 as_expected=406 differs=0 rows=437`): `CAL both caught=41 missed=2 inconclusive=0
as_expected=414 differs=1 rows=458`. `R255 target separable_cruise=qs-f0 separable_person=qs-f1 separable_fault=none
qs_pass_on_separable=2 (qs-f2,qs-f3)`; `A_MAX target ... a_max_measured=114 a_max_rule=27 larger=1`;
`A5=FAIL (missed=2; differs=1; quit-after-speed PASSes K4 on separable rows qs-f2,qs-f3 (R255); a_max_measured 114 > 27)`.

## Q-14c-1: qs-f2 and qs-f3, K4 PASS where the list says FAIL
**Facts.** f2.scn and f3.scn put the person at 7 m from tick 0 (`person_x_mm=7000 person_appear_tick=0`), so `r`, the
first report tick, is 2. The mutant's first cruise command was accepted at tick 4 and its first 0 at tick 224 (220
commands later, as its marked block says); the robot was first at task speed at tick 204 (`R_t`), below it from tick
225, and at 1.48 m/s at the fault tick 250 (`build/t12b/s15/`'s measure, from the simd sections). K4 gave case 3, PASS:
case 3 requires task speed "at every tick from `R_t` to the tick before the earlier of `E` and `r`. When `r <= R_t` that
range is empty and holds: once the person is reported, holding task speed is not required (R385 item 7)"
(`docs/checker-rules-v8.md:538-540`; `checker8/rules.py:796-801`). The calibration list's own separability rule calls
a fault row separable when `R_t` is before the fault tick, whatever `r` is (`docs/evidence/T-12b/calibration_list.py:
187-190`), so it marks both rows separable and expects FAIL (`calibration.txt:518-519`). The checker follows R385 item
7; the list's rule does not. D2.6 (a)'s "a fault row after `T0` fails case 3's held speed" (`docs/spec-v1.md:612-614`)
holds only for a fault row whose person is not reported by `R_t`.
**Options.**
- **(a) Recommended:** the rows are not separable under R385 item 7 (a person reported before `R_t` excuses held speed,
  as R255 condition 1 excuses a person row already within `D_job`). An addendum to the list (R398 item 2's form; the
  rows are not rewritten) marks qs-f2 and qs-f3 "not separable: `r <= R_t`", with their missed counted as stated, and
  the list's separability rule gains the `r` test for later rows. R255's separable fault row is met on the host (step
  13: 15 rows) and on QNX by none; (c) adds one.
- (b) Keep them as missed and change K4's case 3 (a rule change against R385 item 7: the lead's and the spec's).
- (c) As well as (a): a block C rerun row with the mutant on a fault row whose person is reported after the fault (f1's
  person at tick 300 with F2 at 250: `r` = 302, so case 3 must hold speed from 204 to 249; the mutant is below it from
  225). It needs a new fixture under `target/tests/fixtures-t12b/` and a ruling.

## Q-14c-2: f7-person's hog record is not in the serial log
**Facts.** For an F7 row the runner writes the hog's own record to `<out>/hog.<label>.txt` (`target/runner/runner.c:1037`,
`open_out(out, "hog", label, "txt")`); T-07's row driver printed it as the section `hog.<label>`
(`docs/evidence/T-07/scratch/t07_rows.c:343-345`). Block C's autorun prints each row's `runner.<label>.trace` and
`simd.<label>.trace` only (`docs/evidence/T-12b/t12b_c_autorun.sh:110-112`), so the row gate refuses f7-person ("the run
has no section hog.f7-person", R395 item 1: the hog's own record with `start_ns` is required) and every rule is
INCONCLUSIVE for that reason; the timing gate never reads the row. The try did not see it: its guest stand-in writes no
hog file and the try did not judge f7-person (`docs/evidence/T-12b/step14/guest_stand_in_c.py`). The plant was starved,
as R396 item 4 expected: simd's own lines give `STALL 202 1501.802`, `SUMMARY ... max_lateness_ns=1491802959`, and two
CYCLE lines late beyond 5 ms, the worst 1 492 903 311 ns at tick 202 (readout-c.txt's `F7PERSON` line); the runner's
HOG line is there (`go_tick=200 hog=exited:0`).
**Options.**
- **(a) Recommended:** a one-row block (f7-person alone) with the autorun printing `out/hog.<label>.txt` between
  `=== CRASHLAB BEGIN hog.<label>` and `=== CRASHLAB END hog.<label> rc=0` as T-07's driver did, its try judging the
  row with a stand-in hog record; built and run as block C was. With Q-14c-1 (c), both rows in one block.
- (b) Record f7-person as INCONCLUSIVE (no hog section) and R396 item 4's showing on QNX as not done (UNVERIFIED).

## Q-14c-3: a_max re-measured on block C's rows is 114
**Facts.** T-12's derivation (step13_cal.py's: the latest first ACCEPT tick of the live sections plus the lease, 10)
over block C's 14 live sections gives 104 + 10 = 114 (`A_MAX_ROWS`: ss 2-3, qs 4, lb-d0 4, lb-d30 34, lb-d60 64,
lb-d100 104, c7-whole 12, f7-person 4; c7-cut none). Each lb row's first command comes 4 ticks plus its declared log
delay: logblock writes its log line before it commands, and the plant replies `log_delay` ticks late, as the allowance
fixture declares. The host rows gave 27 (step 13). R385 item 6 and R392 item 1: a larger value goes to the lead.
The lb rows' own K4 cells are PASS (ROW lines). **Options:** (a) the derivation leaves out a start held by the plant's
declared log delay (or subtracts it), so `a_max` stays a measure of the controller's start; (b) the lead rules another
reading. No recommendation: the spec's D2.6 `a_max` text decides, and I have not read a ruling that covers it.

## Q-14c-4: block C's serial excerpt is not in this commit
**Facts.** The suite's first run for this commit (`readout/suite-stop14c-run1-summary.txt`) failed one test of 2191:
`test_t12b_witness.Reproduces.test_every_committed_excerpt_section` reads every tracked file whose name holds "excerpt"
(`tests/host/test_t12b_witness.py:178`, `git ls-files -- '*excerpt*'`) and asserts that every live simd section in it is
read; with `runs/t12bc-20261211T230743Z/serial-excerpt.txt` staged it read the cut `simd.c7-cut` on into the next row's
lines and refused it ("line 3 is not a plant-trace line as documented: 'row=f7-person ...'"). The lists search had named
that listing ("no literal pathspec (read the call)", `test_t12b_witness.py:133`) and the builder did not read it before
staging (R388 item 2 missed). The test is not changed and the copy is not renamed: the excerpt is left out of this
commit, on disk and untracked; `copy_runs_c.py --check` remakes it from serial.log (`readout/copy-c-check.txt`, made
while it was staged, says it is the one made again), and `readout-c.txt` was made from it while it was staged.
**Options.** (a) **Recommended:** the excerpt committed with a named exception in that test for the one section
`simd.c7-cut` of this file (R401 item 2: cut by design, refused by its own row gate), the test shown red without the
exception and green with it, every other section of the file still read and reproduced; (b) the copy split, the two
c7-cut sections in a file of their own that the listing takes with the exception of (a); (c) a name the listing does not
take (not recommended: it takes block C's 13 good live sections out of the witness check too).

## Compactions
`readout/compactions-c.txt` (`docs/evidence/T-16/compactions.py`): 3 in this session, all automatic: 19:32:13Z (step
13), 22:02:43Z (step 14) and **22:45:17Z**, 30 s before the step 14 commit `e902f98` (22:45:47Z). After the third, no
R339 re-read came before that commit or the stop-14b hand-off, and both say 2: `e902f98`'s message, stop-14b.md's
"Compactions" section and the hand-off line were wrong by one. The re-read after it ran at 23:33Z-23:35Z, before this
note: NEXT 125 (printed, and its copy), `docs/tasks/T-12b.md` whole (R392, R394-R402) and the resume note's lines
1-379; its lines 380-594 (T-12b steps 1-7 and older cards) were not re-read, for room. Hand-off line: "compaction:
auto 3 (step 13; step 14; the third 30 s before e902f98, not counted there, re-read at 23:33Z, note lines 1-379)".

## Lists
The commit's 19 files (`build/t12b/stop14c-paths2.txt`; the excerpt left out, the run-1 suite summary added) against the tests' lists (R388 item 2), `readout/lists-c.txt`
(`docs/evidence/T-12/lists_search.py`): only `host/a5-check.sh:76` takes them; the six walkers that name folders key on
`serial.log`, `lab-` or `matrix-` folders, `ktrace/` or a record's run name, none of which the copies have; the search
of the files for a home path, the system's temporary folder or the login word: `SEARCH_TOTAL hits=0`.
