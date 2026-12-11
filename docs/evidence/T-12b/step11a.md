# T-12b step 11a: the v8b list, before checker-v8 runs on a committed run

Card `docs/tasks/T-12b.md` (R392, R394-R400). NEXT 121 item 2 (`next-121.txt`, sha256 `dc7e23af` as printed, R317
item 3): step 11 is split; this is its first part. Plan section 8 step 11 (`plan.md:469-473`), R384 item 3's form
(`docs/tasks/T-12.md`): before checker-v8's new parts run on a committed run, a committed script makes, from the spec's
rules alone, the list by hash of every committed cell whose v8 verdict the spec changes. Base: HEAD `c732321`.
A4 itself (`a4_compare` with this list, `DIFF=0 LISTED=<n>`, `DIFF_V7`, and the plan's reds on the comparison) is step
11b, not run here: no checker-v8 code ran on a committed run in this step.

## 1. The list maker (`docs/evidence/T-12b/v8b_list.py`)
Scope: the 48 committed lab-/matrix- run folders and the cells that T-12's A4 compares (`docs/evidence/T-12/
a4_compare.py`): every cell of each committed verdict record (`docs/evidence/*matrix.json`, `tests/baseline/
verdicts.json`), and checker-v7's cells K1-K5 on the runs no record holds (`checker/check.py matrix` from a clone at
the tag `checker-v7`, `d416d11`). It reads the spec's text and applies two rules, each ruled (a) by R255 (the script
checks each section's Ruling line):
- **L1** (`docs/spec-v1.md:1210` D5.4 (a), with `:1176` D5.2 (a)): every one of D5.4's 35 runs is judged with the
  inherited-descriptor doubt open, so none gets a PASS: each PASS cell becomes INCONCLUSIVE; FAILs stand (none is
  listed). The table is read from the spec (35 rows, the count its Ruling line states), each run's card checked
  against its folder. D5.1's other doubts (`:1148`: ran as root, wrote the control device, another client given the
  motor) are open, by D5.1's "Committed runs" column, only in T-03a, T-05 and T-03b runs; the script refuses a folder
  of those cards outside the 35, and checks D5.1's "closed for the 13 runs" against the 48 - 35 folders.
- **L2** (`:1050` D4.7 (a), with `:969` D4.3 (a) and `:992` D4.4 (a)): on D4.7's four rows, each rule its "Under v8"
  column names INCONCLUSIVE becomes INCONCLUSIVE; each must be gated (D4.4) and PASS today.
- **The measure** (`:928` D4.1 (a), `:948` D4.2 (a)): every simd section of the 48 folders is measured, measure 2 with
  the deadline rebuilt from TRACE `wall_ns` (`d_1 = wall_0 + 10 ms`, `d_(k+1) = d_k + 10 ms` if after `wall_k`, else
  `wall_k + 10 ms`; tick 0 not judged; on a committed form this is D4.1's inference), late over 5 ms. Each D4.7 row's
  section must have exactly the table's late cycle, at the table's value to three decimals.
- **Refusals** (each a stop for the lead, never a guess): a late section outside D5.4's runs that D4.7 does not name; a
  FAIL of a gated rule in any late section (the script computes no span facts: no job point, no first breaking tick);
  sources that disagree on a cell; any input check (each record, row file, serial log and the spec exists, is
  non-empty and equals its blob at HEAD).
It imports only the standard library and names no `checker8` file (`step11a/independence.txt`: `checker8_mentions=0`,
`IMPORTS argparse copy hashlib json os re subprocess sys`, `NO_V8=YES`).

## 2. Red, then green (`step11a/red.txt`, `green.txt`, `check.txt`)
Command (all from `docs/evidence/T-12b/step11a_record.sh`, run 2, every child under `env -i` with PATH and TMPDIR
under `build/t12b/step11a-rec/`): `python3 -I -B docs/evidence/T-12b/v8b_list.py --v7-root <clone> --out <dir>
[--red | --check FILE]`.
- **Red:** nine planted inputs, in memory, each with its expected result: `RED 9 of 9 as expected`, exit 0.
  `planted-doubt` (one more run, `lab-20261119T173829Z`, in D5.4's table, counts moved with it): `LISTED 204 -> 228`,
  25 new CELL lines, all of that run (24 more PASS cells, and C9 K4's line with L1 added to its reason).
  Refused, each by its own reason: `d54-row-dropped` (34 runs, ruling says 35), `d47-measure` (14.366 ms against the
  TRACE's 14.365), `d47-not-late` (M1 with no late cycle), `d47-row-dropped` (3 rows), `d47-ungated` (K5 named),
  `fail-in-late` (a FAIL planted in T-05's C5 K1), `late-unnamed` (a late cycle planted in T-04d's C1),
  `other-doubt-card` (T-05's run taken out of D5.4).
- **Green:** the committed inputs: exit 0, nothing on stderr, `RUNS folders=48 d54=35 others=13`, `LISTED=204`.
  `--check` on the written list: `CHECK SAME` (65386 bytes); on a copy without its first CELL line: `CHECK DIFFERS`,
  naming the left-out line, exit 1.
The plan's step 11 reds (R389's planted change and one planted doubt, each comparator shown to change a cell) are for
the comparison and come with it at step 11b; the planted doubt above shows the list follows the spec's table.

## 3. The list (`docs/evidence/T-12b/v8b-list.txt`)
sha256 `453a8df4600cbc8fa04382a84e22f2057898974928b1844576d675537c1f5d30` (`v8b-list.sha256`), 65386 bytes. Its
header names the script's and the spec's sha256, one sha256 over the 251 committed input files' `path sha256` lines,
and checker-v7's clone commit and `check.py` sha256. Each `CELL` line: run, row, rule, today's cell, `to=` the v8
cell, the serial log's sha256, the source (record paths or `checker-v7`) and the spec reason.
- `LISTED=204`: by rule 50 K1, 50 K2, 24 K3, 76 K4, 4 K5; by reason L1 only 196, L1 and L2 6 (T-05's C5 K1-K4,
  T-03b's C6 K1-K2), L2 only 2 (T-04b's M1 K4, T-04d's C9 K4, each held by two records that agree).
- L1's cells come from 11 of the 35 runs; in each of the other 24, checker-v7 refuses every row (every cell
  INCONCLUSIVE with applies unknown), so no compared cell is a PASS (`step11a/runs.txt`: `D54RUNS runs=35 with_l1=11
  without_l1=24 without_l1_all_refused=24`).
- 25 `LATE` lines, one per section over 5 ms, the measure giving D4.7's four values exactly (M1 cycle 317 6844615 ns,
  C5 136 6706009, C6 598 17423618, C9 327 14365473). Outside D5.4's runs only D4.7's M1 and C9 are late. In D5.4's
  runs 21 other sections are late, each a row checker-v7 refuses (no FAIL cell in any late section, so no span
  question arises on the committed runs).
- Not on the list, by its scope: K6, K7 and K8 cells (K6 and K8 have no committed verdict to change; K7 is "does not
  apply" on every 1D row, as T-12's A4 expects). Whether step 11b's comparer also checks them is step 11b's
  (UNVERIFIED here).
- Taken from the spec's text, not recomputed per row: D5.1's per-row closing records (the SPAWN line, the I1 report,
  the CLIENT pairing, the policy in force) for the 13 runs D5.1 names closed. A row where checker-v8 opens a doubt
  outside D5.4's runs would show at step 11b as a difference not on the list: a stop.

## 4. Information: step 6's count (`step11a/runs.txt`, made by the record script; not a check)
`step6/facts.txt` said `pass_withheld=689` (checker8's doubts on 48 runs). That count read every row past the run
gate, with the timing gate first; A4 compares the matrix command's cells, after the run gate. Per D5.4 run, the list's
L1 cells against step 6's withheld count: equal in 8 runs (the 4 T-04b matrix runs, T-03a `lab-20261113T155416Z`,
T-03b `lab-20261115T211523Z`, T-03c `lab-20261116T222413Z`, T-04b `lab-20261117T151749Z`); T-05
`lab-20261114T041215Z` 20 against 16 and T-03b `lab-20261116T155030Z` 25 against 23 (C5's four and C6's two cells were
withheld by the timing gate before the doubts in step 6's count); T-05 `lab-20261114T043339Z` 4 against 20 (its two
records hold rows C6 and C7 only); 0 against a count in 23 of the 24 runs whose every row checker-v7 refuses
(`lab-m16-20261113T150254Z` has 0 in both).

## 5. Calibration (`step11a/calibration.txt`)
`CAL_ROWS_SAME=YES (458 lines)`; R398 item 2: `CAL_INPUTS=MOVED 2 of 68: docs/spec-v1.md
tests/host/fixtures-t12/EXPECTED.txt`, both by `d3337a3` as at steps 10a and 10b; this step stages none of the
list's inputs.

## 6. Files, index and suite
Record run 2 is the committed record (no file changed after it); run 1 (kept under `build/t12b/step11a/record-run1/`)
gave the same list, sha256 and results, and had no `runs.txt`, which run 2 adds so that section 4's counts come from a
committed script. Staged by path (`build/t12b/step11a-paths.txt`, 14 files: `v8b_list.py`, `step11a_record.sh`,
`next-121.txt`, `v8b-list.txt`, `v8b-list.sha256`, this report and `step11a/`'s eight records), with the tests' lists
searched for them (`step11a/lists.txt`). Then `step11a-files.sha256`, `index-step11a.txt` and the suite `step11a`
(its first start was stopped by the builder after about a minute to correct this report; partial records under
`build/t12b/step11a/suite-run1-stopped/`).
Found: a syntax check (`python3 -m py_compile`) wrote `docs/evidence/T-12b/__pycache__/` (ignored by git), removed
before record run 1; one comment line of `step11a_record.sh` (line 17) is 132 characters, left as recorded (a record
names its script's sha256). Compactions this session: none (`step11a/compactions.txt`: `compactions=0`, by
`docs/evidence/T-16/compactions.py`).

**Next: step 11b** (the comparison with this list: `DIFF=0 LISTED=204`, `DIFF_V7`, R389's planted change and one
planted doubt, each comparator shown to change at least one cell).
