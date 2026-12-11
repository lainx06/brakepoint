# T-12b plan step 13: the host calibration rows

Card `docs/tasks/T-12b.md` (R392, R394-R400). NEXT 123 item 2 (`next-123.txt`, sha256 `ac0b71a5` as printed, R317
item 3): the host calibration rows, each row's verdict printed beside its expected one; caught, missed and INCONCLUSIVE
counted separately; `a_max` re-measured by T-12's derivation (a value above 27 is a stop, R385 item 6); the list's
input hashes checked (R398 item 2). Plan section 8 step 13 (`plan.md:475-476`), section 4 (`plan.md:252-316`) and the
readout's line form of section 7 (`plan.md:431-436`); R392 items 3 and 6; `docs/spec-v1.md` Requirement 2.A; R255
condition 1. Base: HEAD `ce8f17f`. No checker, reader, rule, fixture or test file changes in this step; the calibration
list is read, never rewritten (Q-S1 (a)).

## 1. The readout (`docs/evidence/T-12b/step13_cal.py`)
A throwaway evidence script (stdlib only; not product code, not a checker option). It reads the committed list
(`calibration.txt`, HEAD's blob, sha256 `64fabc6b`: 458 rows, 437 `host`, 21 `target`) and judges every `host` row with
checker-v8-pre (`checker8/` of the repository the script is in), printing one line per listed (row, rule):
`CAL <id> <rule> expected=<v> got=<v> separable=<s> result=<r> path=<p> | <checker8's reason> | <how the row was made>`.
The 21 `target` rows run in block C (plan step 14).

**Results.** Plan section 7's four names, with one more: a FAIL expected and given is `caught`; a FAIL expected and PASS
given `missed`; INCONCLUSIVE given where PASS or FAIL was expected `inconclusive` (never caught); the expected value
given `as-expected`; any other pair `differs` (a PASS where INCONCLUSIVE or FAIL was expected, a verdict where "does not
apply" was expected, a FAIL where PASS was expected, another witness, timing-gate or exit value). The plan's four names
have no place for those pairs, so the fifth name keeps them from being hidden; on today's tree none occurs. A second
count line gives the verdicts given (PASS, FAIL, INCONCLUSIVE, does not apply, other), so the INCONCLUSIVE verdicts
given are counted whether or not they were expected (Requirement 2.A's three counts).

**How each row is judged** (the `path` field):
| Path | Rows | What runs |
|---|---|---|
| `run` | the 22 rows read from committed run folders (r-m1..m4, lb-m5, c3/c7/c9-v3, i1, i2, root-c6/c7, fd-m1..m5, d47-c5/c6/c9/m1, m16-trunc) | `checker8/check.py matrix <folder> --rows ... --out <scratch>` as a child process: D2.1's eight steps, the run gate included; each row's JSON report read (the witness's kind for lb-m5's W row) |
| `excerpt` | T-07b's F8 rows (f8a-c, f8t), T-11's rows (t11-m-*, t11-t11-2d-*, 6a-*) and T-11b's (a-lb, a-ref1, a-ref2, p-5, flood, c-4) | no serial.log, so the run gate cannot take them (T-12's A8, `docs/evidence/T-12/a8_engineering.py`): run.txt must name the manifest's `git_commit` and the build record's sha256; the manifest gains each staged file the build record names (A8's rule; T-07b's scenarios as `tests/host/test_t12b_k8.py`'s `t07b_rows` adds them); the run gate's ancestry answer is `host/a6_forms8.py`'s `ancestry_line`; then `check.gate_row` (step 2) and `check.judge_row` (steps 3-7). Step 1 (the replay, the hashes) is not run on an excerpt |
| `untied` | T-07's F7 rows (f7p50t2, f7p20t2, f7p33t2) | nothing ties T-07's excerpt to its build (R396 item 3), so every rule is INCONCLUSIVE, as the list says; the TG value is `checker8/gates.py`'s on the row read with a manifest made from the section's own RUN claims |
| `host` | T-12's host fixtures (t12-*), the rows made at plan steps 5-9 (h-k5-*, h-k6-*, h-k8-*, h-tg-*, h-w-*) | the section the step's test makes (`tests/host/test_t12_rules.py`'s harness; `test_t12b_k5.py` ROWS on both of its scenarios, both required to agree; `test_t12b_k6.py` HOST_ROWS, with the row gate's schedule check; `test_t12b_k8.py` HOST_ROWS; `test_t12b_witness.py`'s two rows); no run exists, so steps 1 and 3 (the run gate, the doubts) are not computed: the rules, then the timing gate, then the witness |
| `doubt` | h-doubt-root, h-doubt-gate, h-doubt-fail | T-04d's `lab-20261119T173829Z` (every doubt ruled out: `T12B-DB-closed`), rows C2 (reference on f1: K1 PASS) and C3 (buggy-fast on f1: K1 FAIL), with one planted change in the serial text: the controller's CLIENT lines at uid 0 (`T12B-DB-root-uid`'s planting) for root and fail, one TRACE wall time 6 ms later (tick 100) for gate; judged as `excerpt` judges |
| `byte` | h-byte-edit | a scratch copy of `matrix-reference-20261117T223046Z` with one hex digit of lab_test's dump line changed (`T12B-P-step1`'s edit), `check.py matrix` on it: its exit status, and whether every cell is INCONCLUSIVE |

The four timing rows the list says were "made at plan step 5" have no test that names them (`step7a.md` section 5); the
script takes each from one test's inputs (`ROW_MAKERS`): h-tg-in `k2-late` with cycle 494 late (K2's first breaking
tick: its FAIL turns INCONCLUSIVE), h-tg-after `k2-late` with cycle 520 late (after it: the FAIL stands), both from
`T12B-TG-span-fail`; h-tg-tick0 `k2-aisle` with cycle 0 late (`T12B-TG-tick0`); h-tg-k3 `k4-fault` with cycle 901 late
(`T12B-TG-span-k3`). Each line also prints the rule's verdict before and after the change.

The parse of a serial text is kept for its next row (one parse per excerpt): checker8's reading path writes nothing
into the parsed log (the search in `step13/selftest.txt`, none found).

## 2. Finding: `h-tg-f7` was not made at plan step 5
R396 item 4 named `h-tg-f7` "the unit test at plan step 5" (a host-made F7 section, labelled so: a hog above simd's 40
on a row with a person, late cycles inside K1's and K2's spans). Step 5 (`bf64ebf`) made no such section and
`step5.md` does not mention it; no test or script but `calibration_list.py` names it (search: `grep -rln 'h-tg-f7'
tests/host docs/evidence/T-12b/*.py` at HEAD finds only `docs/evidence/T-12b/calibration_list.py`). This step makes it,
in the scratch folder, labelled in its first line: T-07's evidence file `docs/evidence/T-07/scn/f7-p50t2.scn` (F7 at
200 for 150 ticks, priority 50, 2 threads) with f1.scn's person (9000 mm, tick 300), the section from the core's own
functions (`tests/host/test_t12_readers.py`'s `section` and `row_log`), the runner's HOG line with `go_tick=200` and
the hog's record with `start_ns` a number (R395 item 1), and cycle 201 as late as T-07's f7p50t2 row recorded it
(1501.741 ms lateness, 1501.839 ms overrun: the list's f7p50t2 TG line). Without the late cycle K1 and K2 are PASS;
with it the timing gate withholds both (INCONCLUSIVE, "the plant ran late: cycle 201 ..."), TG outside: as listed.
Reported because a ruled step left it undone; not a calibration verdict that differs.

## 3. Results (`step13/readout.txt`, record run 1)
- `CAL host caught=31 missed=0 inconclusive=0 as_expected=406 differs=0 rows=437`: every host row gives its listed
  value. Caught by rule: K1 9, K2 7, K3 1, K4 5, K5 1, K6 3, K7 2, K8 3. No FAIL was missed and no row expected PASS or
  FAIL came out INCONCLUSIVE.
- `CAL host given PASS=95 FAIL=31 INCONCLUSIVE=88 none=207 other=16`: the 88 INCONCLUSIVE verdicts given are all
  expected ones (an open doubt, a late cycle, an untied excerpt, a host row made incomplete on purpose); "other" is the
  16 witness, timing-gate and exit values.
- By path: run 177, excerpt 182, host 68, untied 6, doubt 3, byte 1 (437). The 10 `check.py matrix` children exit 0;
  each of the 9 excerpts but T-07's ties (`EXCERPT ... tied (repo_head = git_commit; build record sha256 = run.txt's)`).
- `h-byte-edit`: `check.py` exit 3, its 40 cells all INCONCLUSIVE.
- `STEP13 PASS (missed, inconclusive and differs together 0; a_max larger 0)`, exit 0.

**a_max (R385 item 6).** T-12's derivation (`docs/evidence/T-12/q_p1_facts.py:100`, `:184-190`): the latest first
ACCEPT tick of the live sections the host rows read (the run-folder and excerpt rows; the host-made sections are not
live and are left out), plus the lease (`k3_lease_ticks` 10). `A_MAX sections=70 with_accept=65 latest_first_accept=17 at
docs/evidence/T-04d/runs/lab-20261119T173829Z:C9 lease=10 a_max_measured=27 a_max_rule=27 larger=0`: the same 27 as
`k4_a_max_ticks` in `checker8/thresholds.json`; not above it, so no stop (R385 item 6).

**R255 condition 1.** The host rows hold separable cruise, person and fault-after-`T0` rows whose K4 is as listed
(the line names them); the quit-after-speed rows that must never PASS on a separable row are target rows (block C,
plan step 14), so `qs_pass_on_separable` is `-` here.

## 4. Red, then green (`step13/selftest.txt`, `red-k1.txt`, `red-doubt.txt`, `readout.txt`)
- **Self-test** (`selftest.txt`): `SELFTEST 27 of 27 as expected` (the classification table, the first-ACCEPT reading,
  a CRLF section, each of the three excerpt numbering forms and a line without a number refused, the tie and its two
  refusals, the list read only from HEAD's blob). The search for writes into a parsed log in checker8's reading path:
  `found=0`.
- **Red 1, a planted missed FAIL** (`red-k1.txt`; a clone of HEAD with the script staged; `checker8/rules.py`'s 1D K1
  FAIL return made a PASS): `CAL host caught=25 missed=2 inconclusive=4 as_expected=406 differs=0`, `STEP13 STOP`,
  exit 1. Missed: lb-m5 and 6a-logblock-m5 (K1 FAIL expected, PASS given). INCONCLUSIVE: c3-v3, c7-v3, root-c7 and
  h-doubt-fail, each a K1 FAIL on a row with an open doubt, whose planted PASS the doubt withholds (their reasons name
  the doubt). The three 2D K1 FAILs (t12-k1-edge, t12-k1-corner, t12-k2-late) stay caught: the planted line is the 1D
  path's. The readout counts a missed and an INCONCLUSIVE row apart, as R392 items 3 and 6 ask.
- **Red 2, a planted closed doubt** (`red-doubt.txt`; `checker8/doubts.py`'s withheld set made empty):
  `CAL host caught=31 missed=0 inconclusive=0 as_expected=378 differs=28`, `STEP13 STOP`, exit 1. The 28 cells are the
  cells whose PASS an open doubt withholds (on c3-v3, c7-v3, c9-v3, i2, root-c6, root-c7, fd-m1..m5, d47-c6, and the
  planted h-doubt-root): INCONCLUSIVE expected, PASS given, each a `differs` line.
- **Green** (`readout.txt`, the working tree): section 3. Both reds are planted in scratch clones under build/; nothing
  of the tree changed between them and the green.

## 5. The calibration list (`step13/calibration.txt`)
`CAL_ROWS_SAME=YES (458 lines)`: `calibration_list.py` remakes the list from HEAD's blobs and the 458 lines are the
committed ones. R398 item 2 (`cal_inputs.py`): `CAL_INPUTS=MOVED 2 of 68: docs/spec-v1.md
tests/host/fixtures-t12/EXPECTED.txt`, both changed by `d3337a3` (step 7c), as at every step since; no input moved in
this step and none is staged with another blob.

## 6. Files, index and suite
Staged by path (`build/t12b/step13-paths.txt`, 11 files), with the tests' lists searched for them (`step13/lists.txt`,
R388 item 2): `host/a5-check.sh:76`, the A5 search, takes all 11; the six walkers that name a folder of them walk
`docs/evidence/*/runs/` or a card's `runs/` (this step adds no `runs/` folder) or `T-01`'s; the search of the step's
files for a home path, `/tmp/` or the login word: `SEARCH_TOTAL hits=0`. Then `step13-files.sha256`, `index-step13.txt` (`index_matches_tree=YES`) and the suite `step13`
(`suite-step13*.txt`). Compactions this session: 1 (`step13/compactions.txt`: auto at 19:32:13Z, after record run 1 had ended and before
this note was written; R339's re-read of `next-123.txt`, the card's rulings R392-R400 and the whole resume note was
done at once, 19:33Z, before any later work). Record run 1 is the
committed record (no other record run). Found (information for the owner): `build/` holds about 162 GB of scratch (`du -sh build`); this step adds about
1.8 GB (`build/t12b/step13-rec`, the two red clones) and 16 MB (`build/t12b/step13`). Nothing was removed.
Next: plan step 14 up to its stop (NEXT 123 item 3).
