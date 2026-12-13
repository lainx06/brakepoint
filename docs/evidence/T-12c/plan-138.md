# T-12c NEXT 138: plan (the close)

NEXT 138 (`next-138.txt`, sha256 `6be53b5f...`, hash-matched with next.sh's print). Branch `plant-2d`, HEAD at the
start `131aded` (the lead's R420), after the owner's baseline commit `c24befd` and the tag `checker-v8` (annotated, on
`013d2b5`). The f2 rerun: `matrix-reference-20261213T230949Z`, `t12c-f: f2 exit=0` (the console's last line),
COMPLETE, M5 decoded, CLOCK=PASS before and after. **Model:** the owner switched this session to Opus 5.5 / xhigh for
NEXT 138, in place of the Fable 5.2 / high the NEXT and the card name (the owner's decision; the lead's note asks it
recorded here). Same session as NEXT 135-137 (`ecb67973`), 2 automatic compactions before this NEXT.

First fact: this tree's whole suite at `131aded`, nothing changed (`suite_par.sh tagged`): `host-test: PASS (2566
tests, 0 skipped)`, hero 56, `SUITE=PASS`. The named 38 are green from the tag and the committed `docs/verify-v8/`
on, as R417 item 2 said. From here every commit's suite must have no red test (`suite_summary.py`: `SUITE=PASS`).

## The commits, in order (each: lists search read, words search, index check, the suite with no red test)
1. **f2's copies:** `copy_f2.py` (copy_f1.py's code, f2's 23 inputs pinned), the run folder under
   `runs/matrix-reference-20261213T230949Z/`, `f2/records/`, `f2/console/`; this plan; `next-138.txt`.
2. **f2's readout (A2 for f2):** `readout_f2.py` from `readout_f1.py`: the records tied to the run folder, the clock,
   the decode (M5), the run gate, checker-v8's 40 cells against block L's L2 run (the last matrix-reference run
   before the swap, judged by the same checker), lab_test's matrix TEST lines against L2's, every difference
   explained by `lab_judge.h`'s change; its try with planted changes.
3. **R420 item 3's F8 line** in `numbers.md` (`numbers.py`): the A4 records that hold K8 cells of T-07b's F8 rows,
   by file and line, or, if A4 holds none, the line says so.
4. **A4 with the real tag:** `./verify.sh --evidence-only` in this repository, its record.
5. **The stop (R405 item 1):** `host/matrix_compare.py baseline tests/baseline/verdicts.json <f2's matrix.json>`
   refuses checker-v8's record: `row M1 does not hold exactly the rules K1, K2, K3, K4, K5` (exit 1; the tool reads
   K1-K5 only, and the swap's patches did not touch it). R414 item 4 meant f2 to give it "its first test against a
   checker-v8 baseline"; NEXT 138 asks for it. A ruling that cannot be followed as written: the stop record asks how
   (Q-138-1), with what the comparison gives by the tool's own map on the K1-K8 cells, made by a card script.
   LAB_FREEZE-4 (scope item 6), which NEXT 138's goal does not name, is asked there too (Q-138-2).
After the ruling: the matrix comparison as ruled, README items 7-8 and the guide's sentence with the freeze's counts,
`make host-test`, `git fsck --full`, the close report (A1-A6).

## Stops
R405 item 1's cases: a verdict that changes (checker-v8's cells of f2 against block L's L2, explained only by
`lab_judge.h`); anything under `target/`, `checker/`, `tools/loop/`; a red test; a ruling that cannot be followed.
