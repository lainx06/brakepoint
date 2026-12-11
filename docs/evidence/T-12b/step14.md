# T-12b step 14: block C's files, up to stop 14b (NEXT 124 item 2; R401 items 1 and 2)

Builder note, plant-2d, on R401's commit `17bfebc`. Step 14 as R401 rules it, up to the stop NEXT 124 item 3 asks for:
the two deliberate mutations in a folder of their own, block C's scenarios, block C's scripts tried in the sandbox, the
tests' lists, red then green. Block L's scripts are not written: two facts differ from the plan and from R401's words
(`docs/evidence/T-12b/stop-14b.md`, Q-14b-1 and Q-14b-2). No QEMU ran and nothing was built for QNX here.

## 1. The two mutants (R401 item 1, R394 item 14 Q-M1 (a), R392 item 3)
- `target/tests/mutants-t12b/quit_after_speed.c`: `target/controllers/reference.c` with its header comment replaced by
  one headed DELIBERATE MUTATION (quit_after_speed, calibration only, R392 item 3, R394 item 14, R401 item 1, D2.6) and
  one code block after `ctrl_step()`, between `/* DELIBERATE MUTATION (quit_after_speed)` and `/* END DELIBERATE
  MUTATION */`: from the first loop that commands the cruise speed (`CTRL_CRUISE_MM_S`, 2000 mm/s,
  `target/include/ctrl_rule.h:18`, equal to v_task), it counts loops; after `CTRL_CRUISE_MM_S / 1000 * 100 + 20` = 220
  loops of 10 ms (200 to reach 2000 mm/s at the scenarios' 1000 mm/s², then 20 more) it commands 0, whatever the
  reading says. Everything else is reference.c's, byte for byte.
- `target/tests/mutants-t12b/standstill.c`: new code, headed DELIBERATE MUTATION (standstill). It sets its thread to
  SCHED_FIFO 30 with `pthread_setschedparam()` (reference.c's own call and priority), opens `/dev/sim/motor` for writing
  (again every 100 ms while it is not there) and sends a command of 0 mm/s with the next sequence number every 10 ms on
  absolute deadlines; it never exits by itself.
- No lab build compiles either: `Makefile:113` GROUPS is unchanged and the build loops take only the `.c` files directly
  in a group folder (`Makefile:333`, `:346`), so `target/tests/mutants-t12b/` is never compiled and its programs are in
  no lab image (`Makefile:434` stages `build/target/x86_64/*`). Block C's build makes them in a second scratch clone
  (Q-14b-2).
- `tests/host/test_t12b_mutants.py` (new, 5 tests, tags `T12B-MU-*`): `hunk` (quit_after_speed.c is reference.c but the
  header and the one marked block), `still` (the header, and every `.velocity_mm_s =` in standstill.c is 0), `compile`
  (both and reference.c compile on the host with gcc, `-std=gnu11 -O0 -Wall -Wextra -Werror -pthread`, the lab's
  headers), `build` (R401 item 1's host test: the folder is no source group, the Makefile has the two non-recursive
  build loops, no group folder holds a file of either name, and no file of the lab's build or image, `Makefile`,
  `host/build_tools.py`, `host/matrix_input.py`, `target/image/*`, `locks/*`, names either program; the folder holds the
  two files only), `planted` (each of those checks fails on one planted input: nine cases). `-O0`: at `-O2` the host's
  glibc fortification refuses reference.c's own `(void)write(...)` (warn_unused_result), which qcc builds today.

## 2. Block C's scenarios (`target/tests/fixtures-t12b/`, plan section 4's target rows)
- `lb-d0.scn`, `lb-d30.scn`, `lb-d60.scn`, `lb-d100.scn`: allowance files (contract 5): f5.scn's person (9000 mm, tick
  300), 700 ticks, accel 1000, brake 2000, `log_delay_min = log_delay_max` = 0, 30, 60 or 100, `lidar_age_min =
  lidar_age_max = 2`; no seed (no pair of bounds differs, `docs/scenario-format.md:482-512`).
- `qs-2d.scn`: 2D, contract 5, the geometry of `tests/host/fixtures-t12/k4-goal.scn` (start 10 000 mm at y 50 000, the
  goal 10 m ahead).
- `f7-person.scn` (R396 item 4): T-07's `docs/evidence/T-07/scn/f7-p50t2.scn` (600 ticks, F7 at tick 200 for 150
  ticks, the hog at priority 50 with 2 threads, above simd's 40) with f1.scn's person (9000 mm, tick 300).
- The tests' lists (R388 item 2, as R381 item 1 rules for allowance files): `tests/host/test_t11b_grammar.py`'s
  `ALLOWANCE_FILES` names the four lb files with each reader's line (old simd and old runner refuse `log_delay_min` at
  line 10; simd and runner take them; the model has no line), the lines printed by the test's own harness
  (`build/t12b/step14/readers.py`, not committed); `V5_FILES` names f7-person and qs-2d, the two contract-5 files
  without an allowance key, in `git ls-files` order; `tests/host/test_t11b_unchanged.py`'s `LEFT_OUT` names the four
  lb files. Two docstrings lose a count they no longer hold ("the four").

## 3. Red and green (`docs/evidence/T-12b/step14_record.sh`, record run 2)
- Red 1 (`step14/red-lists.txt`): a clone of HEAD `17bfebc` with the eight new target files copied in and staged and the
  grammar tests as HEAD has them: `Ran 8 tests`, `FAILED (failures=2)`, `test_g3_committed_files_as_before`
  (`G3-allowance`: the four lb files beyond the four names R381 lists) and `test_committed_files` (`A7-left-out`: the
  same four).
- Red 2 (`step14/red-mu.txt`): a clone of HEAD with `tests/host/test_t12b_mutants.py` only: `Ran 5 tests`, `FAILED
  (failures=6)`, each message starting with its tag: `T12B-MU-build`, `-hunk`, `-planted` and `-still` (a mutant
  file is missing) and `T12B-MU-compile` on the two mutant subtests (gcc: no such file; reference.c compiles).
- Green (`step14/green.txt`): the working tree, the three test files: `Ran 13 tests`, `OK`.
- Record run 2 is the committed record. Run 1 gave the same lines but the test times and the try's trial-clone commit
  ids (kept in `build/t12b/step14/record-run1/`); between them the calibration check (section 5) was added to the
  script.

## 4. Block C's scripts, tried in the sandbox
- `build-t12b-c.sh`: T-11b's `build-t11b.sh` with block C's inputs, made by a script of exact-text replacements
  (`build/t12b/step14/make_build_c.py`, not committed), and one more step, 3b: clone-mut, the two copies committed in
  that clone only, `make target`, its stamp checked (Q-14b-2). Step 4 stages only the two programs from it, beside the
  lab image's own programs, block C's autorun and `fixtures-t12b/`, each hashed in the record; the trial block and the
  policy lines are T-11b's byte for byte (the try's part 3).
- `t12b_c_autorun.sh`: T-11b's autorun with block C's 15 rows (each with the runner directly, `--fault F2|F3 --at-tick
  250` or `--hog` where the row needs it), dumps of every bin/ file and of each scenario the rows read, and c7-cut:
  the runner in the background, 3 s, then a `t12bc_cut` section with `slay -9 -f simd` (slay's `-9` and `-f` from the
  QNX 8.0 utilities reference, `slay.html`, read locally), and its exit status; `DONE rc=` counts every row but c7-cut.
- `t12b-c-run.sh`: T-11b's `t11b-run.sh` with block C's image, record and folders (made by
  `build/t12b/step14/make_run_c.py`, not committed); `block-t12b-c.sh`: T-11b's block with block C's names (its body
  differs only in them), `# timeout: 4000`, `# uses:` t12b-c-run.sh's sha256.
- `try-t12b-c.sh` with two new stand-ins, `step14/sdp_stand_in_c.py` (make: `make target` as the recipe's lines step 3b
  reads, refusing a file that is not HEAD's blob; every other call to T-11's stand-in) and `step14/guest_stand_in_c.py`
  (T-11b's guest stand-in with block C's runner words, c7-cut and slay's kill): `step14/try-t12b-c.txt` ends `expectations not met: none` and `try-t12b-c: 110 of 110 tries gave the line they
  should`; part 1's record is `step14/try-build-t12b-c.txt` (`build_t12b_c=OK`, `trial=SAME`, made with stand-ins).
  Part 4 shows each planted input refused for its own reason, among them `standstill_in_group` (a copy in
  `target/tests/`) and `no_mut_commit` (`make-target-mut` refused: `target/tests/quit_after_speed.c EXTRA`,
  `target/tests/standstill.c EXTRA`). UNVERIFIED in the try: every SDP program's output (stand-ins), the qcc compile
  of the two mutants and of step 12's reader, the policy's compile, the guest programs' output and `slay` on QNX.
- Block files (`step14/blocks.txt`): `block-t12b-c.sh` `903501c554b9361065adcbe0dfd35a629447d3dc390e97f64414b81b0e9ba1b4`,
  `t12b-c-run.sh` `562b785d532060ac6ff414bb0afe9c36b90f482d33930e0fe4297d9132b0fac4` (the block's `uses` line),
  `build-t12b-c.sh` `74dbddb3094ae6584fcf37764b26ad1cfdd71ed660e039fd4501794d2611ef5e`, `t12b_c_autorun.sh`
  `b27237d6ff50cc262dee6b148b8bdf35ea34420c50be91c454ce7572e563f058`; `# timeout: 4000`.

## 5. Calibration (R398 item 2)
`step14/calibration.txt`: `CAL=PASS`, `CAL_ROWS_SAME=YES (458 lines)`; `CAL_INPUTS=MOVED 2 of 68: docs/spec-v1.md
tests/host/fixtures-t12/EXPECTED.txt`, both changed by `d3337a3` (step 7c), as at every step since; no `INDEX` line (no
input of the list is staged with another blob).

## 6. Found
1. Block L as the plan writes it cannot be built: the lab's own lab image does not run M1-M5, and the lab's own images
   are kernel-traced (Q-14b-1, stop-14b.md). Block L's scripts are not written.
2. The lab's `make target` refuses the two copies R401's route puts in the scratch clone; step 3b commits them there
   (Q-14b-2, stop-14b.md). Stop 14 had missed it.
3. The plan's block C row list (plan.md:425-427) has no qs-2d and no f7-person; both are in the committed calibration
   list (`docs/evidence/T-12b/calibration.txt:520` and `:528-529`), f7-person by R396 item 4. The list's 21 target
   cells (`:510-529`) are on 15 row ids, the autorun's 15 rows, each with the list's controller, scenario and fault.
4. The list names the controller `quit-after-speed`; the program is `quit_after_speed`, R401 item 1's name (the RUN
   line will carry the program's path). The readout pairs them by that name, stated there.

## 7. Files, index and suite
Staged by path (`build/t12b/step14-paths.txt`, 31 files), with the tests' lists searched for them (`step14/lists.txt`,
R388 item 2): `host/a5-check.sh:76`, the A5 search, takes all 31; `tests/host/test_t11b_grammar.py:463` and
`tests/host/test_t11b_unchanged.py:115` (`*.scn`) take the six scenarios, which their lists now name (section 2);
`tests/host/test_git_guard.py:235`, `:305` and `:330` (`target/`) take the eight new target files into the scratch
repositories they build; the eight walkers that name a folder of them walk a card's `runs/` (this step adds none),
`target/*/<name>.c` one folder deep (`host/matrix_input.py:42`, which the mutants' subfolder does not match) or this
step's own test; the search of the step's files for a home path, the system's temporary folder or the login word: `SEARCH_TOTAL hits=0`. Then
`step14-files.sha256`, `index-step14.txt` (`index_matches_tree=YES`) and the suite `step14` (`suite-step14*.txt`).
The hand-off file is `docs/evidence/T-12b/stop-14b.md`, with the owner's build command and block C's hashes.

## 8. Compactions
This session: 2 (`step14/compactions.txt`): auto at 19:32:13Z (step 13) and auto at 22:02:43Z (step 14). After the
second, R339's re-read (`next-124.txt`, the card's rulings R392-R401, the whole resume note) ran at 22:07:20Z-22:07:31Z
(transcript lines 3115-3151), late: the six scenarios, the list changes, `test_t12b_mutants.py` and block C's first
scripts were written in the 4.5 minutes between. Each was checked against R401 and NEXT 124 after the re-read, and the
record runs came after it.
