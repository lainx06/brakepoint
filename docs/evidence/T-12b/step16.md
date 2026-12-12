# T-12b step 16: one full checker-v8-pre report, to be read before the swap (NEXT 131; plan step 16; R391 item 3)

Engineering output, not published (R187). checker-v8-pre is a working name: not a tag, not frozen. Every verdict in it
is about what simd recorded in one row, in emulation, under the assumptions each row's report lists.

- Branch `plant-2d`; master `2ac2596`; HEAD before this commit `9744da6` (step 14k). Plan step 16 comes after step 15;
  it is made here, before step 15, because step 15 stops on questions (`stop-15.md`, the next commit) and the NEXT asks
  for this report to be ready for the lead and the owner at the hand-off. Nothing in it depends on step 15.
- R405 item 1: no stop case; nothing under target/, checker/, checker8/ or tools/loop/ changes.

## The run, and why this one

Block L's L1 run, `lab-20261212T170149Z` (R408; the owner's run of 2026-12-12, HEAD `05b798a`'s image), from its
committed copy `docs/evidence/T-12b/block-l/l1/` (serial log sha256 88b345c8, as `readout/readout-l.txt` gives it).
It is the one committed run the run gate accepts whose sections are all in the form HEAD's simd makes (the T-07 form;
`step14i/rule9-forms.txt`), so every part of checker-v8-pre shows in it: K6 judged (the new form's REJECT records),
the timing gate on the CYCLE lines (measure 2 from simd's own deadline), the doubts, the witness line and the run's
assumptions. Its 11 rows have PASS, FAIL and "does not apply" cells. Its FAILs (C3 `buggy-fast` and C7 `logblock`
under f5, K1 and K2; I1 `boundary_probe` and I2 `forking_controller`, K4) are the committed T-04d run's too: step 14j's
`step14j/differences.txt` lists no difference between the two runs' cells but K6 and C9's K4.

The rows are C1-C9, I1 and I2, the rows `docs/verify-runs.txt` lists for a lab run. lab_test's own L1, L2, L3 and D1
are not rows checker-v8-pre judges (L1-L3 have no `runner.<row>` section, D1 no `simd.D1`: every cell INCONCLUSIVE,
"the run has no section ..."), so they are left out; the report names the sections it did not judge.

## How it was made

`docs/evidence/T-12b/step16/make_report.sh` (record `step16/make-report.txt`, with the sha256 of every checker8 file,
`host/a6_forms8.py` and `host/evidence8.py`, and of each of the 24 files checker8 made):

    bash --norc docs/evidence/T-12b/step16/make_report.sh > docs/evidence/T-12b/step16/make-report.txt 2>&1

It copies the committed run folder to `build/t12b/step16/runs/lab-20261212T170149Z/` (13 files, `serial-log.txt` as
`serial.log`) and runs

    env -i PATH=/usr/bin:/bin HOME="$HOME" LANG=C.UTF-8 python3 -I -B checker8/check.py matrix \
      build/t12b/step16/runs/lab-20261212T170149Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 \
      --out build/t12b/step16/out

then copies every file it made but `matrix.json` to `step16/report-l1/`. Exit 0, `REPORT files=24 copied=23 (all but
matrix.json) exit=0`. Made three times (the first two straight into the evidence folder): the 24 files the same byte
for byte each time (`diff -r`, `cmp`).

**Left out: `matrix.json`.** The lists search (R388 item 2) found `tests/host/test_t12_aisle.py:93` taking every
committed `docs/evidence/*matrix.json` as a verdict record whose run must have a folder under `docs/evidence/*/runs/`
with f0-f5 sections (`test_every_recorded_row_is_paired`, T12-A5-rows); block L's copy is kept outside `runs/`
(R407 item 4), so a committed matrix.json would fail that test. `matrix.md` holds the same matrix for a reader, and
the record gives matrix.json's sha256; `make_report.sh` makes it again under `build/t12b/step16/out/`.

## How to read it

1. `step16/report-l1/matrix.md` (19 lines): the matrix, one line per row, the controller, scenario and fault of each,
   the eight rules' cells, and the sections not judged.
2. Each row's `step16/report-l1/<row>.md` (about 190 lines each, 2086 lines in all with the matrix): the row's
   identity (controller, scenario, fault, their sha256), then one section per rule (K1-K8) with its verdict, the
   sentence that says why, the facts it was decided from and the doubts that could withhold it, then the feasibility
   witness (D2.9), "This run" (the run-scope sentence, or why none is made: C3's says "No run-scope statement: K1
   FAIL, K2 FAIL"), and the assumptions read from the run's records (Requirement 4.A).
3. The rows' `.json` files hold the same, for programs (matrix.json is left out, above).

A suggested order: C2 (a PASS row), C3 (a FAIL), C9 (K5 and the F4 fault), I2 (a FAIL of K4 beside PASSes), C1
(cells that do not apply).

## What to look for (the plan's reasons for this step)

Whether each sentence says what a person would take it to say; whether "does not apply" reads as what it is (the rule
has nothing to judge in this row) and never as a PASS; whether the stated limits and the assumptions are where a reader
looks for them; and whether anything reads as a claim beyond "what simd recorded, in emulation, under these
assumptions". Questions from that reading go to the lead before the swap.

## Before the commit

- **Lists search** (R388 item 2; `step16/lists.txt`, the 30 staged files): first run with matrix.json staged, it
  found `tests/host/test_t12_aisle.py:93` taking it (above); without it, only `host/a5-check.sh:76` takes the step's
  files (its text checks). The runs/ walkers take none: nothing of this step is under a `runs/` folder (the remade run
  folder is under build/).
- **Words** (`step16/words.txt`): `SEARCH_TOTAL hits=0`.
- **A5 in the sandbox** (`step16/a5-sandbox.txt`, the staged tree): FAIL for `git status` empty (staged, not
  committed) and the SDP comparison (`QNX_HOST` not set); PASS for the rest, the HEAD-blob check included (the step
  changes no file HEAD has).
- **Fast set** (`step16/fast-set.txt`; step 14j's set, test_t12_aisle in it): `Ran 382 tests`, `OK`. Then the full
  suite: `suite-step16*.txt`.
