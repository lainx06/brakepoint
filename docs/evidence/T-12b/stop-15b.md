# T-12b stop 15b: R410 item 2's cut row cannot give its stated result through the run gate (NEXT 132; plan step 15)

Engineering output, not published (R187). checker-v8-pre is a working name: not a tag, not frozen.

- Branch `plant-2d`; master `2ac2596`; HEAD before this commit `3b13e50` (the owner's R410 commit, as NEXT 132 names).
- Why a stop (R405 item 1, "a ruling that cannot be followed as written"): R410 item 2 expects the planted cut row to
  give "that row's cells INCONCLUSIVE ("incomplete") and every other row's as the source run's". Through
  `check.py matrix` the run gate judges the run first and refuses it whole (section 1), so every cell of every row is
  INCONCLUSIVE; nothing in the checker judges a row past a refused run gate, by design (D2.1 (a): "There is no option
  to skip a step", `checker8/check.py:12-19`). Two more decisions verify.sh's patch needs are asked with it (Q-15b-2,
  Q-15b-3). The rest of step 15 is not stopped: what is done is committed here (section 2).
- Compactions this session: 2, both automatic, both before this NEXT (`stop15b/compactions.txt`, from the transcript:
  2026-12-12T18:10:22Z and 19:54:07Z); none during NEXT 132.

## 1. The planted rows, measured

`stop15b/planted_probe.sh` (sha256 5968e4ed; record `stop15b/planted-probe.txt`) plants each row in a copy of
`matrix-reference-20261117T223046Z` (the run `plan.md:303-304` names) and judges it with `checker8/check.py matrix`
(HEAD's; the swapped checker gives the same cells on every committed run, section 2):

    bash --norc docs/evidence/T-12b/stop15b/planted_probe.sh > docs/evidence/T-12b/stop15b/planted-probe.txt 2>&1

| Row | Planted | checker exit | Cells | Run gate |
|---|---|---|---|---|
| cut | simd.M3 from TRACE 350 through its SUMMARY removed (serial.log lines 2927-3278; END kept) | 0 | all 40 INCONCLUSIVE (M1-M5 x K1-K8) | refused: `TEST M3 trace_sha256=7f512e0b... is not the hash of any printed simd section`, Q12, `simd.M3: TRACE lines are not ticks 0 .. ticks_total=700`, `simd.M3: needs exactly one SUMMARY line, last` |
| edit | serial.log byte 1283 (lab_test's dump line's hash, first digit 2 to 0), as `tests/host/test_t12b_pipeline.py:45-53` | 3 | all 40 INCONCLUSIVE | refused: `serial.log dump line for lab_test says sha256 0f2aa726..., matches manifest: yes; manifest says 2f2aa726...`; `check: the run gate refused run ... because a record's sha256 does not match its claim` |

The edit row gives Q-V2 (a)'s result. The cut row cannot give R410 item 2's: an acceptance run whose section stops
before its SUMMARY fails the run gate twice over, by rule 8 (a section's TRACE ticks and its one SUMMARY) and by the
TEST line's section hash (Q12, check-run), and a run the gate refuses has every rule INCONCLUSIVE in every row
(D2.1 (a) step 1). The calibration's `c7-cut` gave its row-only result because block C's run is not a lab or matrix
run, so its rows were judged without the run gate (`readout/readout-c.txt:1`, `RUNGATE not run (R401 item 2)`;
`:44`, the row gate refused `simd.c7-cut` alone).

## 2. Step 15 so far (committed here, not finished)

Under `docs/evidence/T-12b/swap/` (plan section 6):
- `swap.sh`: on a `git clone --shared` (refused otherwise), `checker8/` becomes `checker/`, `docs/checker-rules-v8.md`
  becomes `docs/checker-rules.md`, the run gate is merged (`merge_host.py`), every patch in `patches/` is applied in
  name order with `git apply --index`, and one commit is made in the clone.
- `merge_host.py`: host/evidence.py and host/a6_check.py take host/evidence8.py's names and host/a6_forms8.py's
  functions ("the two become one run gate"; `host/freeze_check.py:49`'s CHECKER_PATHS keeps naming exactly these two
  host files, so it is not changed, as plan section 6 says). Each merged file is the old file's text without its
  `__main__` tail, a marker line, then the v8 file's code after its docstring; the v8 code's private copies of the
  old reader and gate (evidence8's `import evidence`, a6_forms8's `load_a6`) are made from the merged file's own text
  up to the marker, so each part runs as it was tested.
- `patches/10-checker-*.diff` (13 files, 55 hunks) and `reasons.txt` (each hunk's reasons): the working paths to the
  swapped ones, the working name's PREFIX and NAME removed (plan section 6), and the `baseline` command (from
  checker-v7's, for K1-K8; each row's fixture found by name and SHA-256 in the fixture folders).

**The swap changes no verdict** (`stop15b/swap_identity.sh`, sha256 04e8564f, record `stop15b/swap-identity.txt`):

    bash --norc docs/evidence/T-12b/stop15b/swap_identity.sh > docs/evidence/T-12b/stop15b/swap-identity.txt 2>&1

- swap.sh on a clone of `3b13e50`: the two merged files written (host/evidence.py 738 lines, host/a6_check.py 2167),
  13 patches applied, the clone's commit `cc3d4a8` (in the clone only).
- A4 (step 11b's `a4_v8b.py`) with the swapped checker as its v8 side: `DIFF=0 LISTED=109`, `DIFF_V7=0 LISTED_V7=95`,
  `LISTED_TOTAL=204 of 204 UNSEEN=0`, exit 0: the swapped checker and run gate give every committed run's cells as
  checker-v8-pre does today (step 14j's result).
- Block L's L1 run (the new form, which A4 holds none of) judged by the swapped checker: `L1 cells=88 same=88` against
  step 16's committed report.

**The suite on the swapped clone, before any test patch** (information, `stop15b/clone-suite.txt`): on a clone after
swap.sh (the same parts, `cmp`), `make host-test` ran 1825 tests: 109 failures and 103 errors in 38 modules (the T-12
and T-12b tests that load `checker8/`, `host/evidence8.py` or `host/a6_forms8.py` by path, and the v7 pins plan section
6's table lists: `test_checker_*`, `test_t04e_verify_reports`, `test_t04g_verify`, `test_verify_sh`, `test_t03c_docs`,
...); it stops at its first failing part, so the tests after it did not run.
These are the pins the test patches (plan section 6's rows for tests) move; none is written yet.

Not started: the test patches, verify.sh's patch and its two lists (waiting on Q-15b-1 to Q-15b-3), `lab_judge.h`'s
D13.1 (c) part, the README and guide words, A7's dry run, step 17.

## 3. Questions (recommendation first; none decided)

- **Q-15b-1 The cut row** (R410 item 2). (a) Recommended: the cut row expects what the checker gives (section 1):
  the run gate refuses the run, naming the cut row's section (`simd.<row>: needs exactly one SUMMARY line, last`) and
  its TEST line's hash, every rule of every row INCONCLUSIVE, exit 0; the list line names the row and the cut, and
  verify.sh checks those lines and cells. It shows an interrupted capture can never be judged PASS; the row-only
  "incomplete" stays shown by block C's `c7-cut` in the calibration. (b) verify.sh judges the cut row without the
  run gate, as the calibration did: a path around D2.1 step 1 that the checker does not have and should not gain.
  (c) No cut row; the edit row is the planted INCONCLUSIVE row.
- **Q-15b-2 The tag in the dry run.** verify.sh resolves `refs/tags/$TAG` and stops without it (`verify.sh:91-92`),
  and `host/verify_compare.py:107-109` requires the committed record's checker files to be the tag's blobs; the
  freeze's tag (`checker-v8`, the next `checker-vN` that `host/freeze_check.py:50` allows) is made only after the
  owner's baseline. (a) Recommended: the dry run makes a lightweight tag `checker-v8` at the swap commit in its
  scratch clone only (never in this repository, never pushed, removed with the clone), and the record says so.
  (b) verify.sh takes a commit for TAG during the dry run (a second way to name the checker: a weakening).
- **Q-15b-3 Where the v8 records live** (R410 item 1: step 4 compares each report with the checker-v6 record it was
  made from, which is the run list's field 3 today; item 3: the list keeps its seven fields). (a) Recommended: field
  3 stays the checker-v6 record (step 4's); step 2 on v8 reads each run's checker-v8 record from
  `docs/verify-v8/<run folder name>/` (matrix.json and the row files, made by the owner's baseline step at the swap;
  in the dry run, by the dry run in its clone); verify.sh refuses a run without it. (b) Field 3 becomes the v8 record,
  and step 4 finds the v6 record through the report's own `verdicts[].checker_report` paths (each report names
  them: `docs/evidence/T-04c/verdicts/<run>/C1.md`, ...).
- Step 4's text check regenerates each report with the run list's generator and `--checker-tag` (`host/
  verify_report.py:258-266`); the reports name checker-v6, so on v8 verify.sh passes `checker-v6` to step 4 and the
  freeze's tag to step 2 (R410 item 1 keeps the text check). Stated, not asked.

## Notes for the lead

1. **The run gate's merge is two parts in one file.** `merge_host.py` keeps each file's committed-form part and the
   new forms' code as they were tested, and makes the new forms' private copies from the file's own text up to a
   marker line, where host/a6_forms8.py and host/evidence8.py loaded the old files. A rewrite into one body would need
   the same A4 and the same L1 check again; this form needs neither to change. `host/freeze_check.py` is unchanged
   (plan section 6).
2. **The identity script's first run was wrong and is not the record.** It copied `block-l/l1/` (which holds
   `console/`, the run folder and `records/`) as the run folder, so the run gate found no manifest and every L1 cell
   was INCONCLUSIVE. Kept in `build/t12b/stop15b/swap-identity-run1.txt`; the record is the second run, with the
   folder `block-l/l1/lab-20261212T170149Z/`. A4's part gave the same counts both times.
3. **The probe's record was made again after a rewrap** (two lines over 120 characters); it is the same but its
   first line (the script's sha256).
4. **The patches are the record of the checker's edits.** I made them in a work clone (the path and name edits by a
   script, the `baseline` command by hand from checker-v7's code) and wrote each file's diff with GNU `diff -u`;
   `reasons.txt` gives every hunk its reasons, by a script that reads the hunks, and counts 55.
5. **The baseline command was tried once** on the T-03c run (R55's) in the work clone: 88 rows, 13 run files, 22
   guarded paths (the six f0-f5 fixtures found in `target/tests/fixtures/`), exit 0. It has no test yet: its tests
   are among the test patches (`tests/host/test_checker_report.py:475-477`, `test_checker_baseline_gate.py`).
6. `docs/evidence/T-12b/next-132.txt` is NEXT 132 byte for byte (sha256 41e4c735, next.sh's).
