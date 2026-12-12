# T-12b stop 14d: separable()'s `r` test changes 15 more rows than R403 item 1 expects (NEXT 126 items 2 and 4)

Builder stop note, committed on R403's `1a6b8c6`, plant-2d. NEXT 126 item 2's first part ran: `separable()` gained the
`r` test and the list was re-derived with it. R403 item 1 says which rows may change ("expected: qs-f2 and qs-f3 only;
any other row is a stop"); 15 other rows change, so this is NEXT 126 item 4's stop. Nothing else of item 2 is done:
no addendum, no host rows for qs-f0f2 and qs-f1f2, no `a_max` counted value or rules-doc sentence, no witness-test
exception, `readout-c.txt` not remade, block C's excerpt still untracked (Q-14c-4). Item 3 (block C2) not reached.
Nothing under `target/` changed.

## What ran
- `docs/evidence/T-12b/calibration_list.py` (staged): `facts()` gains `r`, K4's `r` as the rules document defines it
  (`docs/checker-rules-v8.md:337`: the first tick with `rep_valid = 1` and `range_rep_mm < 10000`;
  `checker8/rules.py:68-71`), at line 175; `separable()` (line 190) calls a fault row not separable when its person is
  first reported at or before `R_t`, its reason gaining `; r=<r> <= R_t (R385 item 7, R403 item 1)` (line 199); every
  other row's line is as before. The docstring's rule says the same.
- `docs/evidence/T-12b/r403_separable.py`, run from the staged files:
  `env -i PATH=/usr/bin:/bin HOME=<home> python3 -I -B docs/evidence/T-12b/r403_separable.py build/t12b/r403/rec >
  docs/evidence/T-12b/stop14d/separable.txt` (exit 1, the stop). It runs HEAD's `calibration_list.py` and the staged
  one, each on HEAD's committed inputs: the old rows are the committed list's, line for line (`CAL_ROWS_SAME=YES`, 458
  rows); then block C's `readout` rows by both rules (as `readout_c.py` computes them, from the excerpt on disk whose
  sha256 5c4c9bfd is the one `readout/copy-c.txt` names).

## The result (`stop14d/separable.txt`)
- **Block C's readout rows:** qs-f2 and qs-f3 change `yes -> no` (`r=2 <= R_t=204`), as R403 item 1 says; ss-f0,
  ss-f1, ss-f2 stay `no`, qs-f0 (cruise) and qs-f1 (person row) stay `yes`; qs-2d is a 2D row, which the list's rule
  does not read.
- **The list's own rows: 15 change `yes -> no`**, each by the `r` clause alone (no other field changes). All are K4
  fault rows on `f2.scn` (F2 at 250) or `f3.scn` (F3 at 250), whose person stands at 7 m from tick 0
  (`person_x_mm=7000 person_appear_tick=0`), so `r = 2` and `R_t` is 203, 204 or 205: `r-m3` (calibration.txt:92),
  `r-m4` (:100), `fd-m3` (:189), `fd-m4` (:197), `d47-c5` (:221), `6a-ai-patch-1-m3` (:304), `6a-ai-patch-1-m4` (:309),
  `6a-ai-patch-2-m3` (:329), `6a-ai-patch-2-m4` (:334), `6a-contract-only-1-m3` (:354), `6a-contract-only-1-m4`
  (:359), `6a-logblock-m3` (:379), `6a-logblock-m4` (:384), `6a-reference-m3` (:404), `6a-reference-m4` (:409). Their
  expected verdicts do not change (7 PASS, 8 INCONCLUSIVE, as listed); separability is a mark, not a verdict.
- **They were the list's only separable fault-after-`T0` rows.** HEAD's script prints `CAL separable fault_after_T0:`
  with these 15 and `CAL=PASS`; the staged one prints `CAL separable fault_after_T0: none` and `CAL=FAIL (no separable
  fault_after_T0 row)`. Step 13's committed `R255` line (`step13/readout.txt:475`, read with the list's column) names
  the same 15 as its separable fault rows.

## Why
The 15 rows have the same shape as qs-f2 and qs-f3: the person is reported at tick 2, before `R_t`, so K4's case 3
range "from `R_t` to the tick before the earlier of `E` and `r`" is empty (`docs/checker-rules-v8.md:538-540`) and a
controller that quits after task speed would PASS there too. R385 item 7 (`docs/tasks/T-12.md:141-143`) defines the
separable fault-after-`T0` row as one whose person is "reported after `R_t`, or none"; R403 item 1 applies it to the
whole list. The plan's rule (step 3), which the list followed, left `r` out for every fault row, not only the target
ones; stop-14c (Q-14c-1) named only the two rows that ran on QNX, and I did not re-derive the list before that stop.

## Q-14d-1: the 15 host rows
- **(a) Recommended:** the 15 rows are not separable, as qs-f2 and qs-f3 are not, by R385 item 7. R403 item 1's
  addendum lists all 17 (each with its line, `r` and `R_t`, its expected verdict unchanged), and R255 condition 1's
  separable fault-after-`T0` row then rests only on R403 item 1 (c)'s two new rows: `h-qs-f0f2` and `h-qs-f1f2` on the
  host (judged before block C2 is built, each to be separable and K4 FAIL) and `qs-f0f2` and `qs-f1f2` on QNX (block
  C2). Step 13's committed readout stands as the record of the list's rule then; later readouts state R255 under the
  addendum.
- (b) Keep the 15 host rows separable and apply the `r` test to the target rows only: not recommended, since it would
  count as separable rows on which the mutant would PASS, against R385 item 7.

## Q-14d-2: the list's own count after the addendum
With (a), `calibration_list.py` on the frozen rows prints `CAL=FAIL (no separable fault_after_T0 row)` from now on.
- **(a) Recommended:** the script stays as staged here; the addendum holds the four new rows (two host, two target)
  with the host rows' separability computed by the list's rule on their host-made TRACE, and one dated count line
  under the addendum (CAL=PASS only if both host rows are separable); the records from then on print both counts.
- (b) `calibration_list.py` itself writes the two host rows (a new section), so its own count passes; its rows then
  differ from the frozen list by those additions, which every later `CAL_ROWS_SAME` check must name.

## Compactions
`stop14d/compactions.txt` (`docs/evidence/T-16/compactions.py` on this session's transcript): 0 so far, made before
the suite for this commit; hand-off line "compaction: none". R339's re-read ran in
full at the session's start, before any step: NEXT 126 (printed, and its copy `next-126.txt`, sha256 e44b5423),
`docs/tasks/T-12b.md` whole (R392-R403), R393's triage, and the resume note whole (628 lines).

## Lists
The commit's 7 files (`build/t12b/stop14d-paths.txt`) against the tests' lists (R388 item 2), `stop14d/lists.txt`
(`docs/evidence/T-12/lists_search.py`): only `host/a5-check.sh:76` takes them (`takes=7`). Each listing it marks "read
the call" was read: `host/a5-check.sh:142`, `:147`, `:148`, `:150` and `:175` (A5's whole-tree checks: home path, login,
temporary folder, tracked build files, images, traces, SDP copies by hash), `host/freeze_check.py:147-206` (the frozen
checker's paths its caller gives), `tests/host/test_t12_readers.py:71` (callers: serial logs, T-07's excerpts,
`fixtures*/*.scn`) and `tests/host/test_t12b_witness.py:133` (callers: runs' serial logs, `*.scn`, `*excerpt*`); none
of them takes a file of this commit beyond A5's searches. The six walkers that name folders key on `runs/` folders and
serial logs, which this commit does not add. The search of the 7 files for a home path, the system's temporary folder
or the login word (patterns built at run time, the login as a whole word): `SEARCH_TOTAL hits=0`.
