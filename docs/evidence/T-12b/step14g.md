# T-12b step 14g: block C2's copies and readout; A5 for blocks C and C2 together

NEXT 128 item 1 (copy `docs/evidence/T-12b/next-128.txt`, sha256 35cb522e); R403 items 1, 3 and 6; R404; R406
items 1, 2 (b) and 3. Branch plant-2d, master 2ac2596, HEAD 9a63a1c (the owner's R406 commit). Nothing under `target/`,
`checker/`, `checker8/` or `tools/loop/` changed. This is engineering output, not published (R187).

## 1. Block C2's copies

`docs/evidence/T-12b/copy_runs_c2.py` (sha256 3893bd0f) is block C's `copy_runs_c.py` with block C2's inputs. It
copies the following from the owner's block C2 (built and run at cd7af02 in one command; run
`t12bc2-20261212T033009Z`, R406 item 1):

- into `runs/t12bc2-20261212T033009Z/`: `run.txt`, `qemu-line.txt`, `ref-qemu.txt`, `qemu-word-diff.txt` and
  `serial-excerpt.txt`. The excerpt is made from serial.log (sha256 486ab39f, 5937375 bytes) with the dumps' od lines
  left out;
- into `runs/build-c2/`: `build-t12b-c2.txt` (e6c1a863, R406 item 1's record) and `clone-ref-deploy-manifest.txt`;
- into `runs/run-block/`: run-block.sh's log of the block and its guard verdict
  (`9a99aec7...-20261212T033009Z.log` and `-guard.txt`).

The script checks every input against its sha256 and size before copying, and checks every copy for home or temporary
paths and the login name.

```
env -i PATH=/usr/bin:/bin HOME=<HOME> python3 -I -B docs/evidence/T-12b/copy_runs_c2.py > docs/evidence/T-12b/readout/copy-c2.txt
  last line: copy_runs=OK (9 files)
env -i PATH=/usr/bin:/bin HOME=<HOME> python3 -I -B docs/evidence/T-12b/copy_runs_c2.py --check > docs/evidence/T-12b/readout/copy-c2-check.txt
  last line: copy_check=PASS (9 files)
```

The run folder's name starts with neither `lab-` nor `matrix-`. There is no `ktrace/`, `serial.log` or
`deploy-manifest.txt`, the same as block C's copies, for the tests that walk every card's `runs/` (T-11's lesson).

## 2. Block C2's readout

`docs/evidence/T-12b/readout_c2.py` (sha256 dda13d79) is block C's `readout_c.py` (e6ca12dd) with these changes:

- block C2's inputs, and its rows f7-person (calibration.txt:528-530), qs-f0f2 (:589) and qs-f1f2 (:590);
- no build-console check, because block C2 kept no console (Note 1);
- block C's cells read from its committed readout;
- A5 for both blocks at its end.

Its selftest gives `SELFTEST 6 of 6 as expected`. Record `docs/evidence/T-12b/readout/readout-c2.txt` (sha256
932e2bb7), made from the staged copies:

```
env -i PATH=/usr/bin:/bin HOME=<HOME> python3 -I -B docs/evidence/T-12b/readout_c2.py > docs/evidence/T-12b/readout/readout-c2.txt   (exit 0)
```

Its lines, quoted:

```
BLOCK excerpt_of_serial=yes run_qemu_rc_0=yes run_stop_how_guest=yes run_done_lines_1=yes build_record_is_runs=yes build_ok=yes manifest_is_builds=yes block_exit_0=yes guard_pass=yes
ROW f7-person lines=calibration.txt:528,529,530 gate=ok K1=INCONCLUSIVE K2=INCONCLUSIVE K3=none K4=none K5=none K6=PASS K7=none K8=none TG=outside W=none
ROW qs-f0f2 lines=calibration.txt:589 gate=ok K1=none K2=none K3=PASS K4=FAIL K5=none K6=PASS K7=none K8=none TG=within W=fault
ROW qs-f1f2 lines=calibration.txt:590 gate=ok K1=PASS K2=PASS K3=PASS K4=FAIL K5=none K6=PASS K7=none K8=none TG=within W=fault
CAL target (as listed) caught=2 missed=0 inconclusive=0 as_expected=3 differs=0 rows=5
CAL target (under the R404 addendum) caught=2 missed=0 inconclusive=0 as_expected=3 differs=0 rows=5
CAL frozen list alone: CAL=FAIL (no separable fault_after_T0 row): superseded by the R404 addendum
CAL with the R404 addendum: CAL=PASS (CAL separable fault_after_T0: h-qs-f0f2 h-qs-f1f2)
R255 target separable_cruise=none separable_person=none separable_fault=qs-f0f2,qs-f1f2 qs_pass_on_separable=0
A_MAX target counted (R403 item 3) latest_first_accept=4 at qs-f1f2 lease=10 a_max_measured_counted=14 a_max_rule=27 larger_counted=0
F7PERSON cycles from CYCLE lines: 1 late (lateness or overrun above 5000000 ns), worst lateness 1498807471 ns at tick 201, worst overrun 1498928722 ns at tick 201; STALL 201 1508.598; SUMMARY max_lateness_ns=1498598299; the runner's HOG line present (go_tick=200 hog=exited:0); section hog.f7-person present
```

These timings are in emulation, under the assumptions block C's readout lists (QEMU 8.2.2, TCG, `-smp 2 -m 1G`, the
WSL host). The one late cycle is the hog's 1.5 s run, which F7 expects (TG outside: as expected).

Each row is tied, gated and judged on its own sections (R401 item 2: the run gate knows `sim-`, `lab-` and `matrix-`
runs only). The two quit_after_speed rows are separable fault rows on QNX and are caught by K4. The hog section
`hog.f7-person` that block C lacked is present, and f7-person's TG is now read (outside, as expected).

## 3. A5 for blocks C and C2 together (R403 item 6, R404): PASS

The cells come from two places:

- block C's 21 cells, from its committed readout (`readout/readout-c.txt`, c79f2002), each under the R404 addendum
  where its line gives that result. f7-person's three cells are dropped, because block C2's run replaces them (Q-14c-2).
  Block C's one differs cell was f7-person's TG, unreadable with no hog section;
- block C2's 5 cells.

```
BLOCK_C_CELLS 21 from docs/evidence/T-12b/readout/readout-c.txt (sha256 c79f2002ff7301437a16ca90b3605ecbefa80d3c23099ec54654313a7de7783b): separable kinds caught cruise,person, qs_pass_on_separable=0, a_max counted 22, mutants_as_built=yes
A_MAX block C2 counted=14; block C counted=22 (docs/evidence/T-12b/readout/readout-c.txt)
A5_CELLS blocks C and C2 together: block C's 21 cells but f7-person's (18 taken, docs/evidence/T-12b/readout/readout-c.txt), block C2's 5 (f7-person, qs-f0f2, qs-f1f2): caught=12 missed=0 inconclusive=0 as_expected=11 differs=0 cells=23
A5 blocks C and C2 together (R403 items 1, 3 and 6; R404): missed_on_separable=0 differs=0 inconclusive=0 qs_pass_on_separable=0 separable_kinds_caught=cruise,fault,person a_max_counted=22 (at most 27) mutants_as_built=yes
A5=PASS
```

R403 item 6 names three conditions: no missed cell on a separable row, `differs=0`, and the counted `a_max` at most 27.
The A5 line also tests these, which makes it stricter, each shown red in section 4:

- `inconclusive=0`;
- quit_after_speed passes K4 on no separable row (R255);
- the separable kinds caught over host and target are cruise, person and fault (R255, R404 item 1);
- both images' mutants are the ones their clone-mut built (R402 item 2).

## 4. The A5 line's conditions, each shown failing once (CLAUDE.md T-01 M5)

`docs/evidence/T-12b/readout_c2_red.py` (sha256 f1bd5e31) runs the readout in one fresh scratch clone of HEAD that holds
the index's files (`build/t12b/c2-red`). It runs green first, then one planted fault per condition, each put back
afterwards, then green again. Record `docs/evidence/T-12b/step14g/readout-c2-red.txt`:

```
env -i PATH=/usr/bin:/bin HOME=<HOME> LANG=C.UTF-8 python3 -I -B docs/evidence/T-12b/readout_c2_red.py build/t12b/c2-red > docs/evidence/T-12b/step14g/readout-c2-red.txt   (exit 0)
GREEN rc=0 last=A5=PASS ... same_as_docs/evidence/T-12b/readout/readout-c2.txt=yes as wanted
RED missed ... last=A5=FAIL (missed on separable rows: qs-f0 K4 (C)) | as wanted
RED differs ... last=A5=FAIL (differs=1) | as wanted
RED inconclusive ... last=A5=FAIL (inconclusive=1) | as wanted
RED qs_pass ... last=A5=FAIL (quit-after-speed PASSes K4 on separable rows (block C: 1) (R255)) | as wanted
RED person ... last=A5=FAIL (no separable person row caught) | as wanted
RED a_max ... last=A5=FAIL (a_max counted 28 > 27) | as wanted
RED mutants ... last=A5=FAIL (a mutant in an image is not the one its clone-mut built) | as wanted
RED readout_c ... last=readout_c2: docs/evidence/T-12b/readout/readout-c.txt is not block C's readout as committed (cells 20) | as wanted
GREEN_AGAIN rc=0 same_as_docs/evidence/T-12b/readout/readout-c2.txt=yes as wanted
RED=PASS (10 of 10 runs as wanted)
```

## 5. R406 item 2 (b): A5 item 4's exemption

One line is appended to `host/a5-exemptions.txt`. `docs/evidence/T-12b/try-t12b-c.sh` is not edited.

```
4 abs_path 1 docs/evidence/T-12b/try-t12b-c.sh its scratch variant's folder named home sits under the try's own work folder (a subfolder named home of variant-no_mut_commit, under $PWD and $T), a relative scratch path, not a home folder; the try file is not edited, its hash being in step 14's records (T-12b R406 item 2 (b))
```

The first draft of the reason spelled the variant's path, and A5 item 4 flagged the exemptions file itself for it. The
reason now says it in words. Record `docs/evidence/T-12b/step14g/a5-sandbox.txt` (the staged tree, in the builder's
sandbox):

```
env -i PATH=/usr/bin:/bin HOME=<HOME> LANG=C.UTF-8 bash --norc host/a5-check.sh   (exit 1)
PASS  no absolute paths, login name or git e-mail in tracked files
```

Its three FAIL lines are expected before the commit and in the sandbox:

- `git status --porcelain is empty`, because the step's files are staged;
- `every tracked file's content equals HEAD's blob`, for the same reason;
- `no tracked file is identical to an SDP file`, because the sandbox has no SDP.

The owner's A5 run is the one that counts (UNVERIFIED here).

## 6. Lists, words, tests

- **Lists:** `docs/evidence/T-12/lists_search.py` over the step's files, record `step14g/lists.txt`. Only
  `host/a5-check.sh:76` takes them. I read every "read the call" and name-keyed listing:
  - `tests/host/test_t12b_witness.py:141` (`*excerpt*`) reads the new excerpt; its test is in the fast set;
  - `host/baseline_gate.py:386` looks only at run names a record names;
  - `test_t04b_r141`, `test_t04d_r165`, `test_t04d_r166_decoder`, `test_t12b_doubts` and `test_t12_readers` key on
    `lab-` and `matrix-` names, `ktrace/` or `serial.log`, which the copies avoid.
- **Words:** `docs/evidence/T-12b/words_search.py` over the same list: `SEARCH_TOTAL hits=0`.
- **Fast set:** `test_a5_check test_t04c_r147 test_t12b_*` with `unittest -f`: 262 tests OK.
- **Full suite:** `docs/evidence/T-12b/suite-step14g.txt`.

## 7. Compactions and R339

Record `step14g/compactions.txt`, made by `docs/evidence/T-16/compactions.py`: 2 this session, both automatic.

- The second (03:40:31Z) came while I waited for the lead, before NEXT 128 was printed.
- At NEXT 128's start I read NEXT 128 (printed fresh), R406 and R402 from the card.
- I re-read R403, R404 and the resume note's NOW section late, at 03:47Z, after the copies, the readout and the red
  runs were made. I checked those files against the re-read: the A5 line holds R403 item 6's three conditions with
  items 1 and 3, and prints R404's two counts, labelled. Nothing changed.

## Notes for the lead

1. Block C2 kept no build console. The owner's one command joined the build and the block with `&&` (R405 item 5), so
   the block ran only after the build exited 0. The readout drops block C's `console_exit_0` check and keeps these:
   - `build_ok`: the record ends `build_t12b_c2=OK` and holds `trial=SAME`;
   - `build_record_is_runs`;
   - `block_exit_0`;
   - `guard_pass`.
2. The together A5 reads block C's cells as text from its committed readout; it does not judge block C's excerpt again.
   The readout prints that file's sha256 (c79f2002) and checks that it is the index's blob. It refuses a readout without
   block C's 21 cells and its R255, A_MAX and last lines (red `readout_c`).
3. The red does not plant the fault kind (no separable fault row). It is the same loop as person, and block C2's fault
   rows are judged live from the excerpt, which a plant would have to cut.
4. Block C's committed `readout_c.py` still exits 0 and prints "A5 not judged here" (R403 item 6). The A5 verdict for
   blocks C and C2 is `readout-c2.txt`'s last line.
