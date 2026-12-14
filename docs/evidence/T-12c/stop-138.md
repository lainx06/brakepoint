# T-12c NEXT 138: stop (R405 item 1), for the lead

NEXT 138 (`next-138.txt`, sha256 `6be53b5f31e7e901...`, hash-matched with next.sh's print). Plan: `plan-138.md`.
Branch `plant-2d`; HEAD at the start `131aded` (R420); master `2ac2596`, not merged. **Model: Opus 5.5 / xhigh**, the
owner's switch for this NEXT, in place of the Fable 5.2 / high that the NEXT and the card name (the lead's note asks
that it be recorded; `plan-138.md` records it too). Same session as NEXT 135-137 (`ecb67973`): 3 automatic compactions
in all (`docs/evidence/T-16/compactions.py`), the 3rd during this NEXT at 18:42 ET, after commit 2 (N-3).

**Why this stops:** the NEXT's goal says "`host/matrix_compare.py` on f2 against the new baseline". The tool, as
committed, refuses checker-v8's record (Q-138-1): this is a ruling that cannot be followed as written. Q-138-2 and
Q-138-3 are asked here too because they bear on the close: LAB_FREEZE-4, which the goal does not name, and the stamp
the frozen checker writes on every record. No verdict, rule, threshold or checker file changed; no tag; nothing pushed.

## This NEXT's commits (each: lists search read, words search 0, index check, suite with no red test)
| Commit | What | Result |
|---|---|---|
| `70aa508` | f2's copies: `copy_f2.py`, `runs/matrix-reference-20261213T230949Z/` (12), `f2/records/` (10), `f2/console/` (1); the plan; the NEXT | `copy_f2=OK (23 files)`, `copy_check=PASS` |
| `d20d7c3` | `readout_f2.py`, `readout_f2_try.sh` | `A2_F2=PASS`; `TRY=PASS (8 of 8 as wanted)` |
| `7e6f23a` | `numbers.md`'s F8 line (R420 item 3), by `numbers.py` | `NUMBERS=SAME` |
| `ad0797b` | `a4_verify.sh`: `./verify.sh --evidence-only` with the real tag | `A4=PASS` (run 1 kept, N-2) |
| this one | `compare_f2.py`, `gate_a3.sh` and their records; this file | as below |

Each suite: `host-test: PASS (2566 tests, 0 skipped)`, hero 56, `SUITE=PASS` (`suite/suite-<name>.txt`; names
`f2copy`, `f2read`, `numf8`, `a4`, and this commit's `stop138`).

## Where the acceptance items stand (the close report will give each with its command and output)
- **A1** (NEXT 136, R419): unchanged.
- **A2** f1 `A2_F1=PASS` (NEXT 137). f2 (`step4/readout-f2.txt`): `python3 -I -B docs/evidence/T-12c/readout_f2.py`
  prints `RESULT status=COMPLETE ...`; `TIE all=yes`; two `CLOCK=PASS` lines; `FREEZE lab_freeze=none
  checker_v8=013d2b5... checker_v8_changed_files=0`; `CONTROLLER reference matrix_ctl_src_blob=5c510674...` (the build
  record's and block L's L2 manifest's: one blob); `DECODE rows=M5 ... second_pass_identical=1 ...: OK`;
  `RUNGATE a6=PASS`; 5 `LABROW`s with block L's L2 verdicts, `new_notes=task_speed_tick` on M3 and M5 only (`lab_judge.h`'s); `V8_RUN_GATE f2=accepted`;
  `CELLS f2=40 same=40 differ=0`; last line `A2_F2=PASS (...)`. Its try plants seven changes, each giving `A2_F2=FAIL`
  with its reason.
- **A3** (`step4/gate-a3.txt`): `bash --norc docs/evidence/T-12c/gate_a3.sh` runs step3.md's owner command 3 as
  written. The gate from `c24befd` gives `baseline gate: PASS (every row equal, every guarded file unchanged before
  and after the checker ran)`, `exit=0`. With `--previous fbc7860:tests/baseline/verdicts.json`: `30 of 55 cells
  equal`, K6, K7 and K8 new, 25 `GATE DIFF` lines each PASS -> INCONCLUSIVE, `baseline gate: DIFFERS (25
  difference(s), none toward PASS)`, `exit=3`. Then `A3=PASS`. Run 1 (`step4/gate-a3-run1.txt`, kept) put the gate's
  copy under `build/`, inside the tree, and the gate refused it (`REFUSED: this gate file is inside the tree it
  checks`, exit 1 twice). That was my script's fault: the gate did what it is built to do. Run 2 uses `mktemp -d`, as
  step3.md does.
- **A4** (`step4/a4-verify.txt`): CLOCK=PASS before and after; verify.sh `exit=0`; 8 of 8 run lines `verdicts EQUAL
  replay SAME`; 8 `report verdicts EQUAL  report text EQUAL`; `planted edit EXPECTED` (a6 FAIL, checker exit 3,
  INCONCLUSIVE 40 of 40) and `planted cut EXPECTED` (refused whole, INCONCLUSIVE 40 of 40); the summary: `PASS 87,
  FAIL 10, INCONCLUSIVE 30 (does not apply 217)`, "checker-v8, the checker here, is stricter on 30 of them" (30 in
  T-12b's dry run too); `checker: checker-v8 (013d2b5...)`. Then `A4=PASS`.
- **A5** `numbers.md` with R420 item 3's F8 line (below); `numbers.py --check`: `NUMBERS=SAME`.
- **A6** the owner's `make a5-check` on the card's last commit: at the close.

**R420 item 3, the F8 line** (`numbers.md`, section 5, "The F8 line"):
- It cites T-07b's four F8 rows by file and line as T-12b's calibration list names them.
- **The A4 records hold no K8 cell of them.** The card's A4 (`docs/verify-v8/`) has no F8 row. T-12's A4, run through
  the fixed checker (`fix/identity.txt`), lists K1 50, K2 50, K3 24, K4 76 and K5 4 of its 204 cells, and no K6, K7 or
  K8 cell.
- The only printed K8 verdicts on them are `docs/evidence/T-12b/step13/readout.txt` lines 381, 385, 389 and 393. Those
  are checker-v8-pre's (`ce8f17f`), from before the swap and before R415's F2 changed K8's restarted controller, and
  they carry no margin.
- The runs were made on 2026-12-03, before the clock check: whether their boots had a steady clock is UNVERIFIED.
- So, as R420 item 3 says, **the video's L19 loses its count**.

## Q-138-1: `host/matrix_compare.py` reads K1-K5 only
Facts (`step4/compare-f2.txt`, `python3 -I -B docs/evidence/T-12c/compare_f2.py`; the tool file's sha256 is the same
before and after, `b992fca3...`):
- Step 1: `checker/check.py matrix` on f2's committed copy gives exit 0, rows M1-M5, `run_gate accepted`.
- Step 2: `host/matrix_compare.py baseline tests/baseline/verdicts.json <f2's matrix.json>` gives `matrix compare:
  refusing: ... row M1 does not hold exactly the rules K1, K2, K3, K4, K5`, exit 1. The cause is the tool's `RULES =
  ("K1", "K2", "K3", "K4", "K5")` (`host/matrix_compare.py:23`, refused at line 52; T-04b, `be94658`). The swap's
  patches did not touch the tool. T-12b's report (its freeze list, item 6) expected only that "a reference matrix run's
  PASS cells would differ" against a new baseline ("not run: UNVERIFIED"); the refusal itself was not foreseen.
- Step 3: the unchanged tool on a copy of that matrix.json that holds K1-K5 only gives `matrix compare (baseline): 25
  cell(s) compared, all equal`, exit 0.
- Step 4: the tool's own `compare_baseline()` and its map (M1->C1, M2->C2, M3->C4, M4->C5, M5->C8), with RULES set to
  K1-K8 in the script's process only, gives `40 cell(s) compared, 0 differ`.
- The tool is called only by its own test (`tests/host/test_matrix_compare.py`; `git grep matrix_compare` over the
  Makefile, `host/`, `tests/`, `tools/` and verify.sh).

How should scope item 3's "`host/matrix_compare.py` on the matrix run" be met?
- **(a) Recommended:** change the tool so it compares every rule the matrix holds: exactly K1-K5 (the committed
  checker-v7-form records) or exactly K1-K8 (checker-v8's), each cell against the baseline's, refusing a baseline
  that lacks one. Red first on f2's case copied into a host test, then green; its K1-K5 tests kept unchanged; one
  commit. Then the tool on f2: by step 4, 40 cells. `host/` is a lab path, so this must come before LAB_FREEZE-4.
  It gives the lab's own tool for later matrix runs against this baseline (such as T-19's C++ controller, R377's
  new item 6 in `docs/CONTEXT.md`).
- (b) The tool unchanged on a K1-K5 copy (25 cells, step 3), plus K6-K8 by a card script (15 cells): no `host/`
  change, but the card script carries part of the comparison.
- (c) `compare_f2.py`'s step 4 as scope item 3's answer; the tool keeps T-04b's limit, stated in the close report.

## Q-138-2: LAB_FREEZE-4
The card's scope item 6 says "LAB_FREEZE-4 as the freeze sequence says (R350 items 6-7)", and the NEXT's goal does not
name it. The sequence it points to:
- R350 item 6: "The merge ... the identity check on every committed run, all suites and a Codex round on the branch,
  before the full dress rehearsal and the final freeze (R205 (c))".
- R205 (c): `plant-2d` "merges only when its tests pass and before checker-v8 and LAB_FREEZE-4".
- CONTEXT section 5, items 6-7: the full dress rehearsal (R187), then "The final freeze: checker-v8 and LAB_FREEZE-4,
  with hashes of contract versions, scenario schema, binaries, rules, thresholds and the calibration set".

Where things stand:
- The tag `checker-v8` exists on `plant-2d` (`013d2b5`, the owner's, R417 item 4).
- `plant-2d` is not merged: `git merge-base --is-ancestor plant-2d master` is false; master is `2ac2596`.
- `git ls-files | grep -i rehears` finds baseline rehearsals only, no R187 dress rehearsal. That search is narrow: a
  rehearsal record under another name is UNVERIFIED.
- `host/freeze_check.py` reads LAB_FREEZE from `docs/evidence/<card>/lab-freeze*.txt` of the card a build names.
  After that record, no file under its LAB_PATHS may differ for a build to go: Makefile, `checker`, `host`, `target`,
  `tests/host`, `tests/hero`, `tests/baseline`, `locks`, and six lab documents including `docs/controller-guide.md`
  and `docs/checker-rules.md`.

**(a) Recommended:** T-12c closes without LAB_FREEZE-4. The close report lists it as the freeze's remaining step, with
what must come first: the merge (R205 (c), R350 item 6), the dress rehearsal (R187), and any lab-path change still
wanted (Q-138-1 (a) in `host/`, the guide's sentence in `docs/controller-guide.md`). The record is the owner's, in the
card the lead names.
(b) The owner records it now on `plant-2d` (which commit?), before the merge. Every later lab-path change would then
need LAB_FREEZE-5.

## Q-138-3: the frozen checker stamps its records "not published"
In the tag's tree (`git show checker-v8:<file>`):
- `checker/report.py:18`: `NOT_PUBLISHED = "engineering output, not published (R187)"  # every record`. Every
  checker-v8 record carries it: `docs/verify-v8/*/matrix.json` `"status"`, the first line of `f1/verdicts/<row>.md`.
- Headers `checker/report.py:3`, `checker/rules.py:2`, `checker/evidence_in.py:2-3` and `checker/geometry.py:2`:
  "Working name checker-v8-pre: not a tag, not frozen; engineering output, not published (R187)".
- `docs/checker-rules.md:20-22`: "Until the freeze makes its tag this checker is not a tag and not frozen, nothing it
  prints is published (R187), and every record it writes says `engineering output, not published (R187)`". Its
  limits section (line 1306): "Nothing checker-v8 prints is published: it is engineering output until the freeze".

Every one of these files is under the tag. `host/freeze_check.py`'s CHECKER_PATHS include `checker/` and
`docs/checker-rules.md`; today `git diff --quiet checker-v8 HEAD -- checker docs/checker-rules.md host/evidence.py
host/a6_check.py` gives no difference. Changing them would be a change under `checker/` (R405 item 1). The tag would
then no longer be on "the last commit that changes `checker/`", and a new tag is the owner's. Left as they are, the
records that `numbers.md`, README items 7-8 and the video cite say "not published" for good. R176 puts "any
published measurement" after the final freeze, checker-v8 with LAB_FREEZE-4, so the stamp and the files' text are
stale only once LAB_FREEZE-4 exists.

The question: how do README items 7-8 (and the guide's sentence) speak of it?
- **(a) Recommended:** the frozen files stay. README item 7 says the checker is frozen as the tag `checker-v8`, and
  that the "working name ... not frozen; engineering output, not published" text in its files and records was
  written before the tag and is kept as frozen. Whether a record counts as published follows R176 (after
  LAB_FREEZE-4), not the stamp.
- (b) One more checker commit replaces the stamp and the headers (with tests, red first), and the owner makes a new
  tag on it. Then the baseline, `docs/verify-v8/` and every record are made again: a new freeze.
- (c) Nothing is said; the stamp stays unexplained.

I hold README items 7-8 and the guide's sentence until this ruling, as `plan-138.md` planned ("after the ruling").
The README also still owes two limits the rulings ask for: R417 item 3, that the committed QNX runs before
2026-12-13 were made without the clock check (UNVERIFIED); and R419 item 1 note 3, Codex's second F2 sentence (the
motor doubt), as a stated limit. `grep -n -i 'clock\|motor doubt' README.md` finds neither.

## Notes for the lead
- **N-1** The model switch (above), as the lead asked.
- **N-2** A4 ran twice. Run 1's count line wanted text between `verdicts EQUAL` and `replay SAME`, so it counted 0 and
  printed `A4=FAIL`. That was my pattern's fault, fixed before run 2. Both records are kept; verify.sh's output is the
  same in both (diffed) and exited 0 both times. Each record names its script's sha256.
- **N-3** After the 3rd compaction (18:42 ET) I re-read `plan-138.md` at once. The full re-read (`next-138.txt` with its
  hash, R415, R417, R419, R420, the resume note's NOW) came late, at 19:04 ET, after commits 3 and 4. Neither of those
  commits depended on a fact I had not re-read from a file.
- **N-4** f2's matrix.json is not committed (as f1's, R420 item 2). `compare_f2.py` and `readout_f2.py` remake it under
  `build/` and print its sha256 (`b72df0de...`).
- **N-5** A3 also ran twice: run 1 put the gate's copy inside the tree, and the gate refused it. That was the same
  kind of slip as N-2, and it is recorded under A3 above.

## What I ask
The owner: `! tools/loop/handoff.sh docs/evidence/T-12c/stop-138.md`. Then I wait for the lead's ruling on Q-138-1 to
Q-138-3. After it: the matrix comparison as ruled, README items 7-8 with A4's counts and the two ruled limits, the
guide's sentence, `make host-test`, `git fsck --full`, and the close report (A1-A6) for the lead's close ruling and the
owner's `make a5-check`.
