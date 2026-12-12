# T-12b stop 15: the swap's parts need three decisions the plan and rulings do not make (NEXT 131; plan step 15)

Engineering output, not published (R187). checker-v8-pre is a working name: not a tag, not frozen.

- Branch `plant-2d`; master `2ac2596`; HEAD before this commit `59d519d` (step 16). This NEXT's commits: `dbbc579`
  (step 14j, R409 items 1-2), `9744da6` (step 14k, R409 item 3), `59d519d` (step 16's report, made before step 15:
  `step16.md`), and this stop.
- NEXT 131's "Done when": A4 `DIFF=0 LISTED=204` (step 14j, `step14j/a4.txt`: `DIFF=0 LISTED=109`, `DIFF_V7=0
  LISTED_V7=95`, `LISTED_TOTAL=204 of 204`); readout-l.txt `A6=PASS` with `V8_RUN_GATE l1=accepted l2=accepted` (step
  14k); step 15's dry run: **not done**, this stop; each item committed with the suite (yes, three suites PASS).
- Why a stop: the card's Don't ("Decide a case the spec and the rulings do not cover (stop instead).",
  `docs/tasks/T-12b.md:79`) and R405 item 1 (a judge-facing claim that would change: what verify.sh says of the
  reports judges read). Nothing of the swap's parts is written yet; nothing under `docs/evidence/T-12b/swap/`.
- Compactions this session: 2 (`stop15/compactions.txt`, from the transcript): auto 2026-12-12T18:10:22Z, at NEXT
  131's start; auto 19:54:07Z, after step 16's commit (19:50:59Z) while this stop's probe ran. After the second, R339's
  re-read (next-131.txt sha256 8279c85b, R409, the resume note's NOW) came late, before this commit, not before the
  probe's second run and this note's draft; it changed one fact in the note's draft (ai-patch-1's v8b cells: 1, from
  the file, not 2).

## 1. What step 15 needs that is not decided

Plan section 6 (`plan.md:362-384`) and R392 item 4 name the parts: `swap.sh`, one patch per test file with its
reasons, `verify-runs-v8.txt` ("the eight runs, an INCONCLUSIVE row, a one-byte-edit row"), `verify.sh`'s patch; A7
(`docs/tasks/T-12b.md:92-93`): a dry run on a scratch clone, the suite and `verify.sh` on v8, "the INCONCLUSIVE and
one-byte-edit rows giving their expected results". Q-V1 (a) (R394 item 11, `plan.md:545-548`): step 2's cells are
compared with the owner's checker-v8 baseline records (the dry run's own records until then). Q-V2 (a): exit 3 from
`checker8/check.py` on a one-byte edit, every rule INCONCLUSIVE. Three things are not said:

### 1.1 verify.sh's step 4 (the report check) on v8

verify.sh's step 4 (`host/verify_report.py`, T-04e; `verify.sh:17-22`, `:177-190`) checks each run's committed
report.json and report.md, what judges read: "Every verdict the report states must be the cell made in step 2, and its
scope sentences the ones made again; and both files must be byte for byte what the run list's commit's
host/run_report.py makes from the committed records". The eight reports were made from checker-v6's records.

**The probe** (`stop15/report_check_probe.sh`, sha256 dde60155, record `stop15/report-check-probe.txt`): for each run
line, as verify.sh's loop does it, `checker8/check.py matrix` on the run, then `host/verify_report.py` with that
matrix.json and the line's other fields (TAG `checker-v6`, an absolute work folder as verify.sh's `$T/gen`). Nothing
swapped, nothing in the tree changed:

    timeout 7200 bash --norc docs/evidence/T-12b/stop15/report_check_probe.sh \
      > docs/evidence/T-12b/stop15/report-check-probe.txt 2>&1

| run (rows) | checker8 exit | report verdicts | report text | differences | v8b cells |
|---|---|---|---|---|---|
| T-03c lab-20261116T222413Z (C1-C9, I1, I2) | 0 | DIFFERENT | EQUAL | 58 (12 shown + 46) | 25 |
| T-05 lab-20261114T043339Z (C6, C7) | 0 | DIFFERENT | EQUAL | 10 | 4 |
| matrix-reference-20261117T223046Z (M1-M5) | 0 | DIFFERENT | EQUAL | 15 (12 + 3) | 0 |
| matrix-logblock-20261117T223608Z (M1-M5) | 0 | DIFFERENT | EQUAL | 15 (12 + 3) | 0 |
| matrix-ai-patch-1-20261117T224649Z (M1-M5) | 0 | DIFFERENT | EQUAL | 16 (12 + 4) | 1 |
| matrix-ai-patch-2-20261117T225154Z (M1-M5) | 0 | DIFFERENT | EQUAL | 15 (12 + 3) | 0 |
| matrix-contract-only-1-20261118T044640Z (M1-M5) | 0 | DIFFERENT | EQUAL | 15 (12 + 3) | 0 |
| matrix-ai-patch-3-20261118T032550Z (M1-M5) | 0 | DIFFERENT | EQUAL | 15 (12 + 3) | 0 |

("v8b cells": the run's `CELL` lines in `v8b-list.txt`, `grep -c "^CELL <run> "`.) Every `verify_report.py` exit is
1. The text check is EQUAL on all eight (both files made again byte for byte); the verdict check is DIFFERENT on all
eight, for two reasons, and the counts add up to each run's total:
- **K6, K7, K8: 3 per row.** The reports state no verdict for the three new rules, and checker-v8-pre's cells for
  them are "does not apply" on these committed-form runs: `[M1 K6: report.json says none, here does not apply]`.
  5 rows x 3 = 15 on each matrix run; 11 x 3 = 33 on T-03c; 2 x 3 = 6 on T-05.
- **The v8b list's changed cells of K1-K5** (step 11a), each PASS to INCONCLUSIVE: T-03c 25 (33 + 25 = 58; all by
  the inherited-descriptor doubt, each line's `reason=L1 D5.4 (a) with D5.2 (a): inherited descriptor open`); T-05 4
  (6 + 4 = 10); ai-patch-1 1, M1 K4 (15 + 1 = 16).
So with the eight committed reports, `verify.sh` on v8 cannot exit 0 as step 4 is written: A7's "verify.sh on v8"
needs a decision on what step 4 checks. Steps 1 (run gate), 2 (`verify_compare.py`, which reads report.json only for
the run folder, rows and serial.log hash it names: `host/verify_compare.py:12`, `:115-119`) and 3 (replay) were not
probed.

### 1.2 Which run is the INCONCLUSIVE row

R392 item 4 lists "the INCONCLUSIVE row" beside the eight runs (`plan.md:382`: "the eight runs, an
INCONCLUSIVE row, a one-byte-edit row"); no plan text or ruling names the run it comes from. R392 item 3's calibration
has "an interrupted capture whose affected rule turns INCONCLUSIVE", which Q-C2 (a) (R394 item 12) made a real
capture in block C. Facts:
- That capture (`c7-cut`, `calibration.txt:527`, block C) is kept as serial excerpts
  (`docs/evidence/T-12b/runs/t12bc-20261211T230743Z/serial-excerpt.txt`), not as a run folder the run gate can read
  whole, so verify.sh (which runs the run gate on a run folder) cannot take it as committed. Whether block C's
  whole serial log is kept outside the repository was not checked.
- Under v8 the T-03c run, one of the eight, already gives 25 INCONCLUSIVE cells (above).
- Block L's L1 run (the only committed run in the form HEAD's simd makes) gives none on its 11 rows (`step16/`); its
  copy is kept outside `runs/` (R407 item 4), and a committed matrix.json of it fails `test_t12_aisle` (step 16).

### 1.3 The run list's form for the two added rows

The plan names the one-byte edit's source (`plan.md:303-304`: "a copy of `matrix-reference-20261117T223046Z` with one
byte of `serial.log` changed: exit 3 and every rule INCONCLUSIVE"). `docs/verify-runs.txt` lines have seven fields
(run folder, rows, verdict folder, report folder, subjects file, timeline or `-`, generator commit), and verify.sh
refuses a line without them, without a report.json, a subjects file or a generator commit that is an ancestor of HEAD
(`verify.sh:126-150`). A one-byte-edit row has no report of its own (Q-V2 (a): exit 3, every rule INCONCLUSIVE), and
an INCONCLUSIVE row may have none; steps 3 (replay, which reads report.json) and 4 have nothing to read for them.
Where the edited copy is made is not said either: by verify.sh in its temporary folder (as
`tests/host/test_t12b_pipeline.py:45` plants three one-byte changes in a copy of matrix-reference-20261117T223046Z for
the run gate), or committed.

## 2. Questions (recommendation first; none decided)

- **Q-15-1 verify.sh's step 4 on v8.** (a) Recommended: the text check stays as it is; the verdict check compares each
  report with the committed checker-v6 record it was made from (the run line's verdict folder), and each run's line
  also counts the cells where checker-v8-pre's verdict differs from what the report states (shown, never a pass), with
  one sentence in the summary saying the reports state checker-v6's verdicts. New reports from v8 are a later card.
  (b) The swap also makes new reports from checker-v8's records (run_report.py taught K6-K8, the doubts and the timing
  gate), and step 4 checks those: a larger change than plan section 6 lists. (c) On v8, step 4 is not run for the
  eight runs, each run's line saying so, until (b).
- **Q-15-2 The INCONCLUSIVE row.** (a) Recommended: a planted row like the one-byte edit: verify.sh copies a committed
  run into its temporary folder and ends one row's section before its SUMMARY, expecting that row's cells
  INCONCLUSIVE ("incomplete") and the other rows' cells as the source run's. This is the host form Q-C2 (b) named and
  R394 item 12 did not take for the calibration; there the capture stays block C's real one. (b) Block C's real
  `c7-cut` capture committed as a run folder, if its whole log is kept (not checked), with its own run-list line.
  (c) The T-03c run's 25 INCONCLUSIVE cells (already among the eight) are the row. (d) Another committed run the lead
  names.
- **Q-15-3 The run list's form for the added rows.** (a) Recommended: one list, an eighth field per line, `as=run` for
  the eight and `as=edit` / `as=cut` for the planted rows, whose fields 4-7 are `-` and for which steps 3 and 4 are not
  run (said in their lines); verify.sh makes the planted copies in its temporary folder, as the tests do. (b) A second
  list file for planted rows, read after the run list. (c) The planted copies committed as run folders under
  `docs/evidence/T-12b/runs/`, each with its own line of seven fields (the report fields `-`).
- **Q-15-4 A new-form run in verify.sh's list (stricter, optional).** The eight runs are all in the committed form, so
  verify.sh on v8 never runs K6 on REJECT records or the timing gate on CYCLE lines. (a) Recommended: not in this
  swap; named in the freeze checklist as not covered. (b) Add block L's L1 run, committed again under a `runs/`
  folder with its serial.log (the walkers of every card's `runs/` then take it: a lists search and its own stop
  first).

## 3. Not done, and what is ready

- Step 15's parts and A7's dry run: not started (this stop).
- Step 16's report: committed (`step16.md`, `step16/report-l1/`), for the lead and the owner to read now; it does not
  depend on these questions.
- R409 item 4's lesson waits for the close.

## Notes for the lead

1. **Step 16 before step 15.** The plan orders 15 then 16; step 16's report needs nothing from step 15, so it is
   committed first (`59d519d`), as the NEXT asks it to be ready at this hand-off. One file of it is left out
   (`matrix.json`: `test_t12_aisle.py:93` takes every committed `docs/evidence/*matrix.json`); `step16.md` says why.
2. **The probe's first run was faulty and is not the record.** I gave `verify_report.py` a relative work folder, where
   verify.sh gives an absolute one; every run's text check then read DIFFERENT (8 of 8), and the one refusal printed
   in full (T-05's, `run_report.py` refused with exit 2 on a doubled path) holds an absolute home path. It is kept
   out of the repository (`build/t12b/stop15/report-check-probe-run1.txt`); the record is the second run, after the
   fix (a comment in the script says why the folder is absolute).
3. **verify_report.py shows the first 12 differences** and counts the rest ("and N more"); the split above is from the
   counts (3 per row for K6-K8 plus the run's v8b cells), and it matches each run's total.
4. **A7 as written assumes step 4 can pass.** Whichever Q-15-1 answer is taken changes what verify.sh says to a
   judge about the reports; the freeze checklist will carry it.
