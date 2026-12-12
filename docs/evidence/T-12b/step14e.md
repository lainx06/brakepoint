# T-12b step 14e: R403 items 1, 3 and 4 with R404 (NEXT 127 item 1)

Engineering record, not published (R187). checker-v8-pre is a working name: not a tag, not frozen. HEAD before this
commit: `f702da3` (the owner's R404 + R405 commit); branch plant-2d; master 2ac2596. NEXT 127 copied as
`next-127.txt` (sha256 fc55989a, the mirror's `_lead/NEXT.md`). Every command runs from the repository root under
`env -i PATH=/usr/bin:/bin HOME=<HOME>` (TMPDIR added where named); outputs are the files named.

## 1. The two host rows and the R404 addendum (R403 item 1 (c); R404 items 1 and 2)

`python3 -I -B docs/evidence/T-12b/r404_cal.py addendum build/t12b/r404/addendum-out2` -> `r404/addendum.txt`
(exit 0; script sha256 224fcf34). It appends the addendum to `calibration.txt` (HEAD's list, sha256 64fabc6b, before;
6ba326ea, 591 lines, after; the 554 lines above are not rewritten, Q-S1 (a)):
- the 17 re-classified rows, each as `calibration.txt:<line> <id> K4 r=<r> R_t=<R_t> <expected>`, from HEAD's
  `stop14d/separable.txt`: the 15 host rows (7 PASS, 8 INCONCLUSIVE, unchanged) and qs-f2, qs-f3 (FAIL as listed;
  "under this addendum: PASS, case 3", R403 item 1);
- the four new rows: `h-qs-f0f2` and `h-qs-f1f2` (where `host`, separable `yes`, K4 FAIL), and `qs-f0f2` and `qs-f1f2`
  (where `target`, separable `readout`, source `target:block-C2`, K4 FAIL), each quit-after-speed, F2 at tick 250, on
  `fixtures/f0.scn` (no person) or `fixtures/f1.scn` (person at tick 300);
- one dated count line, both counts labelled: "frozen list alone: CAL=FAIL (no separable fault_after_T0 row):
  superseded by the R404 addendum; with the R404 addendum: CAL=PASS (CAL separable fault_after_T0: h-qs-f0f2
  h-qs-f1f2)".

The host rows' sections are made from block C's own commands on the same fixture: the motor's WRITER open tick (2 in
qs-f0, 3 in qs-f1) and every ACCEPT before tick 250 (246 each, ticks 4 to 249: 2000 mm/s to tick 223, 0 from 224),
then `250 fault F2 11 1`, printed by `tests/host/sim_section2d_host.c` through `test_t12_readers.section()` and
`row_log()` (RUN `fault=F2 at_tick=250`). Their TRACE lines before tick 250 equal block C's (fields 1 to 11).

`python3 -I -B docs/evidence/T-12b/r404_cal.py judge build/t12b/r404/judge-out2` -> `r404/host-rows.txt` (exit 0):
each section's sha256 is the one the addendum names; gate_row passes; step13_cal.py's `host_judge` (unchanged) gives

| row | K4 | case | separable (calibration_list.py, 7a15597) | other rules | TG | W |
|---|---|---|---|---|---|---|
| h-qs-f0f2 | FAIL (caught) | 5, task speed not held: first below 225 | yes: R_t=204, fault 250, T0=228, no report | K3 PASS, K6 PASS | within | fault |
| h-qs-f1f2 | FAIL (caught) | 5, the same; first report 302 | yes: R_t=204, fault 250, T0=228 | K1, K2, K3, K6 PASS | within | fault |

and `R404_HOST_ROWS PASS (both separable, K4 FAIL; the list with the addendum CAL=PASS)`. R404 item 1's condition
for building block C2 holds.

## 2. The counted a_max and its sentence (R403 item 3)

`docs/checker-rules-v8.md`'s `a_max` note gains one sentence (lines 1098-1099): "In that re-measure a row whose
fixture declares `log_delay_min = N > 0` counts its first ACCEPT tick minus N, the plant's declared delay read from
the fixture, not the trace (R403 item 3)." The value 27 and the tables are unchanged. The readout (section 4) prints
both: raw 104 + 10 = 114 at lb-d100; counted: lb-d30, lb-d60 and lb-d100 each 4 (34 - 30, 64 - 60, 104 - 100), the
latest c7-whole 12, so 12 + 10 = 22, at most 27.

## 3. The witness test's named exception (R403 item 4)

`tests/host/test_t12b_witness.py`: `CUT` names `simd.c7-cut` of block C's excerpt.
`test_every_committed_excerpt_section` requires that section refused exactly once, every other refusal as before
(`T12B-W-excerpts`), and every other simd section of that file read; its two messages now print the sections they
name. A new test,
`test_the_cut_section_is_refused_and_the_next_row_is_read` (`T12B-W-cut`), cuts the row as the row gate reads one row
(`readout_c.py`'s `row_text`: a section with no END line ends before the next marker line) and requires: that reading
ends at a BEGIN line; the cut section holds only simd's own lines (SCENARIO, LAUNCH); the row gate refuses it with
"section simd.c7-cut is not clean: ..."; and the whole-file parse reads the next row's runner and simd sections whole.
The excerpt (sha256 5c4c9bfd, 1844467 bytes, as `readout/copy-c.txt` names it) is committed.

`TMPDIR=<TMPDIR> python3 -I -B docs/evidence/T-12b/r404_witness_rg.py build/t12b/r404/rg` -> `r404/witness-rg.txt`
(exit 0), four fresh clones of HEAD, block C's excerpt staged in each:

| run | test file | planted | result |
|---|---|---|---|
| red | HEAD's | none | `test_every_committed_excerpt_section` FAIL, T12B-W-excerpts on simd.c7-cut |
| green | staged | none | both tests ok |
| red2 | staged | S-02 e2-crash's simd.M1 cut (208 lines, its END line included) | FAIL, T12B-W-excerpts "sections not reproduced" naming that file and simd.M1 |
| red3 | staged | a second cut in block C's file: simd.qs-f0 (608 lines) | FAIL, T12B-W-excerpts "does not read" naming simd.qs-f0 |

`RG=PASS (red, green, red2, red3 as listed)`.

## 4. readout-c remade

`python3 -I -B docs/evidence/T-12b/readout_c.py` -> `readout/readout-c.txt` (exit 0; script sha256 e6ca12dd; the old
readout, sha256 c0748ffa, stays in `51448f1`). Changes: only rows whose source is `target:block-C` (the list's C2
rows are `target:block-C2`); each CAL line where the addendum changes the expected verdict gives both results; the
counts both ways:
- `CAL target (as listed) caught=10 missed=2 inconclusive=0 as_expected=8 differs=1 rows=21`
- `CAL target (under the R404 addendum) caught=10 missed=0 inconclusive=0 as_expected=10 differs=1 rows=21`
- the two list counts, labelled, as in section 1;
- `R255 target separable_cruise=qs-f0 separable_person=qs-f1 separable_fault=none` (the fault kind on QNX waits for
  block C2); host and target together: cruise, fault (from `r404/host-rows.txt`), person;
- a_max raw 114 and counted 22 (section 2);
- its last line: A5 not judged here, blocks C and C2 together after C2's readout (R403 item 6); block C's part:
  `missed_on_separable=0 differs=1 inconclusive=0 qs_pass_on_separable=0 a_max_counted=22 (at most 27: yes)`. The one
  `differs` is f7-person's TG (no hog section), which block C2 runs again.

## Notes for the lead

1. The whole-file parser (`host/evidence.py`) keeps two lines of the autorun's row header in `simd.c7-cut` (`row=...`
   and `runner: device_wait ...`): the header's marker `=== CRASHLAB BEGIN t12bc_row f7-person` holds a space, so it
   is a malformed marker for the parser, not a BEGIN. The test reads the cut section as the row gate reads one row,
   where the reading ends at that line, and checks that the next row's own sections are read whole. Block C2's
   autorun can print the header as before; its excerpt has no cut section.
2. red2's planted cut is caught as "not reproduced", not "not read": the test reads a section of another file as far
   as it goes, as it did before this change.
3. readout_c.py's input lines compare each code file with the index's blob (was HEAD's: r404_cal.py has none), and it
   exits 0 when it runs to its end (it judges no A5 now; was 1 on A5=FAIL).
4. `docs/tasks/T-12b.md` holds the R404 section twice (lines 331 and 348), the same text.
5. `docs/evidence/T-12b/words_search.py` is new: the home-path, temporary-folder and login-word search, committed so
   the record is remade from it (the earlier records' search was run inline).

## Compactions, lists, tests

- Compactions this session: 1 (`step14e/compactions.txt`, by `docs/evidence/T-16/compactions.py`: auto, transcript
  line 1302, 2026-12-12T02:10:57Z). In my context it came after NEXT 127 was printed and before its first step, the
  copy of `next-127.txt`. (That copy printed the local time as 21:03 -0500, 02:03Z, which is earlier than the
  transcript's time.) R339's re-read (this NEXT's copy, R403 and R404 in the card, the resume note's NOW) was done
  late, at 02:20Z, after sections 1 to 4's files were made. Nothing it showed changed them.
- Lists (R388 item 2), `step14e/lists.txt`: only `host/a5-check.sh:76` takes the 16 files; every "read the call"
  listing was read (a5-check's whole-tree name checks; freeze_check's caller paths; `test_t12_readers.py:71`'s callers;
  `test_t12b_witness.py:141`, the excerpt listing this step answers). The six walkers that name folders key on
  `serial.log`, `ktrace/`, `deploy-manifest.txt`, `lab-` and `matrix-`, none of them in this commit. Word search 0.
- Fast set first (R405 item 4): `test_a5_check test_t12_rules_doc test_t12_thresholds test_t12b_*` (18 modules),
  `unittest -f`: 257 tests OK. The full suite: `docs/evidence/T-12b/suite-step14e.txt`.
- index_matches_tree: `docs/evidence/T-12b/index-step14e.txt`.
