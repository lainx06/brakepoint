# T-12b step 11b: A4 against the v8b list

Card `docs/tasks/T-12b.md` (R392, R394-R400). NEXT 122 item 2 (`next-122.txt`, sha256 `48bace3b` as printed, R317
item 3): A4 against `v8b-list.txt`, R389's red and the planted doubt as the reds; any cell outside the list (the K6, K7
and K8 cells and the 13 runs D5.1 calls closed included) a stop. Plan section 8 step 11 (`plan.md:469-473`), card A4
(`docs/tasks/T-12b.md:87-88`), R384 item 3's form, R389 item 2 and R391 item 5 (each comparator shown to change a cell).
Base: HEAD `84b9ec7`. No checker, reader, rule or test file changes in this step.

## 1. The comparer (`docs/evidence/T-12b/a4_v8b.py`)
T-12's A4 (`docs/evidence/T-12/a4_compare.py`, unchanged) with the committed list. checker-v8-pre (`checker8/check.py
matrix`) runs on each of the 48 committed lab-/matrix- run folders; each cell is compared with today's cell:
- **Today's cells, as T-12's A4:** on the 19 recorded runs, every cell of each committed verdict record (30 records:
  `docs/evidence/*matrix.json` with their row files, and `tests/baseline/verdicts.json`); on the 29 others,
  checker-v7's cells K1-K5 (`checker/check.py matrix` from a clone at the tag `checker-v7`, `d416d11`, the commit the
  list's header names: the comparer refuses another).
- **K6, K7 and K8 on every compared row** (NEXT 122 item 2): "does not apply" on a row whose other cells are read, and
  INCONCLUSIVE with applies unknown on a row the record or checker-v7 refuses (R389 item 1's form). K6 by D3.5 (a)
  (`docs/spec-v1.md:880-881`: "in a committed form it does not apply"); K7 by T-12's A4 (every row 1D); K8 by D2.8 (a)
  and the rules document's "Applies: the fixture declares F8" (`docs/checker-rules-v8.md:728`). The comparer refuses a
  serial log holding a LAUNCH, CYCLE or REJECT line or `f8_at_tick` (none of the 48 does), since these expectations
  hold only on a committed form without F8.
- **The list, read whole:** its blob at HEAD, its sha256 the one `v8b-list.sha256` records, every `LISTED=` line equal
  to its CELL lines, each key once and of K1-K5; per CELL line, the run's serial log has its `serial_sha256`, its
  `source` is exactly the records holding the cell today (or `checker-v7` on an unrecorded run) and its `from=` is
  today's cell. A listed cell counts only when v8 gives its `to=`; one v8 gives otherwise, or never compared (UNSEEN),
  is a DIFF.
- **Counts:** `DIFF=<n> LISTED=<m>` on the recorded runs, `DIFF_V7=<n> LISTED_V7=<m>` on the others,
  `LISTED_TOTAL=<m> of <list's count> UNSEEN=<n>`. A cell held by two records prints a LISTED line per record and
  counts once, only when both agree.
- **`--selftest`:** 23 planted cases in memory (the comparison's branches, the K6-K8 expectation, the list reader's
  and the list check's refusals): `SELFTEST 23 of 23 as expected` (`step11b/selftest.txt`).

**NEXT 122's "`DIFF=0 LISTED=204` on the recorded runs":** the list's 204 cells are 109 on the recorded runs and 95 on
the unrecorded ones (`source=checker-v7`, as step 11a's list says), so the recorded comparator gives `LISTED=109` and
the unrecorded one `LISTED_V7=95`; their sum is the list's 204 (`LISTED_TOTAL=204 of 204`). Counted by
`grep -c '^CELL .* source=checker-v7 ' docs/evidence/T-12b/v8b-list.txt` (95) and the same with `grep -v` (109).

## 2. Before the comparison: the list remade (`step11b/list-check.txt`)
`v8b_list.py --check` on the committed list, with checker-v7 from the record's own clone: `CHECK SAME
docs/evidence/T-12b/v8b-list.txt (65386 bytes, sha256 453a8df4...)`, exit 0. The list still follows from the
committed inputs at `84b9ec7`.

## 3. Red, then green (`step11b/red-r389.txt`, `red-doubt.txt`, `green.txt`, `reds.txt`)
All from `docs/evidence/T-12b/step11b_record.sh`, run 2; every child under `env -i` with PATH and TMPDIR (under
`build/t12b/step11b-rec/`); each v8 root a fresh `git clone --no-hardlinks` of HEAD, a red's plant applied by exact
text in one place and shown by GNU `diff -U0` against the committed blob (one file changed in each red clone).
- **Red 1, R389's planted change** (K4 case 4's span starting one tick before `R_t`, `checker8/rules.py:806`):
  `DIFF=30 LISTED=102`, `DIFF_V7=9 LISTED_V7=88`, `LISTED_TOTAL=190 of 204 UNSEEN=0`, exit 1. All on K4: on the
  recorded runs 21 lines on the 13 closed runs (`v8 FAIL, today PASS`) and 9 on D5.4's runs (`listed to INCONCLUSIVE,
  v8 FAIL, today PASS`: D5.2, a FAIL stands with the doubt listed); on the unrecorded ones 2 and 7, of the same kinds.
  Against T-12's R389 red (`DIFF=34`, `DIFF_V7=9`, `docs/evidence/T-12/step7/a4-r389-red.txt`): the DIFF_V7 lines'
  keys are the same 9; the 4 DIFF lines not seen here are the two L2 cells (T-04b's M1 and T-04d's C9 K4, each held by
  two records). There v8's timing gate withholds the planted FAIL as it withholds today's PASS, so they change as
  listed: `reds.txt`'s `L2CELL` lines give K4's gate `{"verdict": "FAIL", "withheld_by": "timing", "span": [1, 400]}`
  at cycles 317 and 327. (On the list's other L2 cells, T-05's C5 and T-03b's C6, in D5.4's runs, the doubts withhold
  the PASS first, `withheld_by: doubts`: D2.1's step 3 comes before the timing gate's step 4; the cell is the same.)
  The key comparison, run by hand on run 2's record (scratch files under `build/t12b/step11b/`):
  ```
  grep -E '^DIFF ' docs/evidence/T-12/step7/a4-r389-red.txt | sed 's/:.*//' | sort > t12.txt      (34 lines)
  grep -E '^DIFF ' docs/evidence/T-12b/step11b/red-r389.txt | sed 's/:.*//' | sort > t12b.txt     (30 lines)
  comm -23 t12.txt t12b.txt
  DIFF lab-20261119T173829Z C9 K4
  DIFF lab-20261119T173829Z C9 K4
  DIFF matrix-ai-patch-1-20261117T224649Z M1 K4
  DIFF matrix-ai-patch-1-20261117T224649Z M1 K4
  comm -13 t12.txt t12b.txt
  (nothing)
  ```
  The same with `^DIFF_V7 ` on both records: `cmp` of the two sorted key lists printed nothing (equal, 9 lines).
- **Red 2, a planted doubt** (`checker8/doubts.py`'s `inherited()` reads the run gate's ancestry answer as "no", so the
  inherited-descriptor doubt is open on every row): `DIFF=343 LISTED=109`, `DIFF_V7=25 LISTED_V7=95`,
  `LISTED_TOTAL=204 of 204 UNSEEN=0`, exit 1. Every line is on the 13 closed runs (none on D5.4's, where the doubt is
  open anyway), K1-K5, each `v8 INCONCLUSIVE, today PASS` (`reds.txt`); all 204 listed cells still change as listed.
- **Green** (a clean clone of HEAD): `DIFF=0 LISTED=109`, `DIFF_V7=0 LISTED_V7=95`, `LISTED_TOTAL=204 of 204
  UNSEEN=0`; `CELLS recorded=1262 unrecorded=3192` (K6, K7 and K8 included on every compared row); no DIFF, DIFF_V7 or
  UNSEEN line; exit 0. `RED red-r389 as expected`, `RED red-doubt as expected`, `GREEN as expected` (`reds.txt`).

**Not compared, by A4's scope (T-12's and the list's): UNVERIFIED by this step.** K5 on the rows of the two
checker-v1 records (`docs/evidence/T-04a/calibration/matrix.json`, run `lab-20261113T155416Z`; T-05's
`lab-20261114T043339Z`, both D5.4 runs: those records hold K1-K4 only); and the rows of a recorded run that no record
holds (T-05's `lab-20261114T043339Z` records hold rows C6 and C7 only). A comparison wider than the list's scope would
find cells the list never considered: that is the list's scope, set at step 11a, not a finding of this step.

## 4. Calibration (`step11b/calibration.txt`)
`CAL_ROWS_SAME=YES (458 lines)`; R398 item 2: `CAL_INPUTS=MOVED 2 of 68: docs/spec-v1.md
tests/host/fixtures-t12/EXPECTED.txt`, both by `d3337a3`, as at steps 10a-11a; this step stages none of the list's
inputs (`cal_inputs.py` exits 1 for the MOVED lines, as before).

## 5. Files, index and suite
Record run 2 is the committed record (no file changed after it). Run 1 (kept under
`build/t12b/step11b/record-run1/`) gave the same results: its DIFF, DIFF_V7, LISTED and UNSEEN lines are byte for byte
run 2's in each of the three comparisons (`grep -E '^(DIFF|DIFF_V7|LISTED|UNSEEN) ' <record> | sha256sum` on each
pair: `246edfe0`, `c3796a7f`, `deeca382`, the same in both runs). Run 2 adds to `reds.txt` each line's verdict change
and the `L2CELL` lines; before it, the lines over 120 characters in the two scripts were rewrapped (a record names its
script's sha256). Staged by path (`build/t12b/step11b-paths.txt`, 13 files), with the tests' lists searched for them
(`step11b/lists.txt`). Then `step11b-files.sha256`, `index-step11b.txt` and the suite `step11b`. Compactions this
session: none (`step11b/compactions.txt`: `compactions=0`, by `docs/evidence/T-16/compactions.py`).
Found (information for the owner): `build/` holds about 154 GB of scratch (`du -sh build`), most of it clones kept
from earlier steps and cards (`build/t12b` 43 GB); this step adds about 4 GB (four clones). Nothing was removed.

**Next: step 12** (the lab-side readers, plan section 5 as Q-L1 rules, red then green on the host).
