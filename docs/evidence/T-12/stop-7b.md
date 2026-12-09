# T-12 stop 7b: A4 holds after R389; A5's plan route gives no 2D verdict (the row gate refuses a replayed section)

NEXT 111 item 4: a result differs from the plan, so the builder stops. This commit holds A4 run again as R389 rules
it (green and red, both counts), the A5 facts and this note. A5's files and test are not committed (held under
`build/`); A7 and A8 are not started. HEAD before this commit: `806c565` (R389 item 1, the `blocked()` fix).
checker-v8-pre is a working name, not a tag; engineering output, not published (R187). Host runs only; no QNX, no QEMU.

## Done: A4 again (NEXT 111 item 2; R389 items 1 and 2)
`docs/evidence/T-12/a4_compare.py` now expects K7 INCONCLUSIVE with `applies` None on a row whose cells (a record's,
or checker-v7's) are all INCONCLUSIVE with `applies` None, and "does not apply" on every other row (R389 item 1);
the rest of the script is stop 7's. `timeout 7200 bash --norc docs/evidence/T-12/a4_r389_record.sh` (script sha256
cf13f3b4; `a4_compare.py` sha256 3c3c050c, printed in each record), records in `step7/`:
- `a4-r389-green.txt`: checker-v8-pre at `806c565`; checker-v7 from a clone at the tag `checker-v7`.
  `INPUTS records=30 recorded_runs=19 run_folders=48 unrecorded_runs=29 problems=0`, `CELLS recorded=1024
  unrecorded=2394`, `DIFF=0 LISTED=0`, `DIFF_V7=0`, `exit=0`. The 2394 unrecorded cells are 399 rows x 6 rules: 347
  rows both checkers refuse (K7 INCONCLUSIVE, `applies` None) and 52 judged rows (K7 "does not apply"), counted from
  the row files checker-v8-pre wrote under `build/t12/a4r/green/v8/` (a count made for this note, by a `python3 -I`
  one-off over those files; not a committed script).
- `a4-r389-red.txt`: R389 item 2's red, a clone of `806c565` with K4 case 4's span starting one tick before `R_t`
  (`checker8/rules.py`, case 4: `range(r_t, held_to)` made `range(r_t - 1, held_to)`), on the records and the
  unrecorded folders: `DIFF=34 LISTED=0` (the 34 cells named, each K4 FAIL where the record says PASS: rows C1 and C9
  of the lab runs, M1 of the matrix runs) and `DIFF_V7=9` (C1 and C9 of five unrecorded lab runs, K4 FAIL where
  checker-v7 says PASS), `exit=1`. Each comparator catches the change.
- The plan's first red (`step7/a4-red-plan.txt`, stop 7: case 4 judged to `ticks_total - 1`) stays in the record as
  a red that did not catch (`DIFF=0`): every recorded case-4 row holds task speed through its last tick (stop-7.md,
  F-S7-2; R389 item 2).

## Finding F-S7b-1: the plan's A5 route gives no verdict on the 2D side
Plan section 6: "Each committed recorded 1D row is paired with the section `sim_replay2d` makes from its own accept
log (yaw 0) and `a-f<i>.scn`; the test first checks the 1D fields of both are equal tick by tick ..., then that K1-K4
and K7 give equal verdicts row by row (A5)." `tests/host/sim_replay2d.c` runs the core in replay mode: its section
has a `REPLAY` line after SCENARIO and SCENARIO ends with `mode=replay`. checker8's row gate refuses such a section
(`checker8/evidence_in.py:667`, `read_row`: "<section> is not a live run (mode=<mode>)"; checker-v7 has the same
refusal at `checker/evidence_in.py:306`), so the 2D row has no K1-K4 or K7 verdict by this route. The plan did not
say how the 2D section reaches the rules.

`env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/stop7b_a5_facts.py build/t12/stop7b`
(`stop-7b/a5-facts.txt`, script sha256 0a126979; at `806c565`), over every committed recorded row whose section ran
f0-f5 (all 119 recorded rows do; the six files made by the plan's recipe, their sha256 printed):
- The plan's first check holds on every row: the 1D TRACE fields of both sections (checker8's `parse_section`, the
  12 fields with `wall_ns`, the replay given the row's recorded wall times) equal tick by tick on 119 of 119; the 2D
  fields `y`, `heading`, `w` and `cmd_w` 0 on every tick on 119; the person's CONTACT ticks and x equal on 119 (14
  rows with one contact, 105 with none). Every row's record cells equal checker-v8-pre's 1D cells (119).
- The plan's route to verdicts (the replayed section, `REPLAY` left out, inside the row's own run with its RUN line
  naming `a-f<i>.scn` and the manifest given its line): refused on 119 of 119, each with the line above.
- Information, not A5, two routes the plan does not name, each compared with checker-v8-pre's K1-K4 and K7 on the
  committed 1D row:
  - (i) the same replayed section with SCENARIO's `mode=replay` made `mode=live` (two changes to a made section:
    that token and the `REPLAY` line left out): equal on 119 of 119;
  - (ii) `tests/host/sim_section2d_host.c` (step 5's live driver: a perfect 10 ms clock; LOG lines have no entry
    form) with the row's accept log as entries (`K open|close`, `K accept SEQ V 0`, `K fault F PGID SENT`): its 1D
    TRACE fields without `wall_ns` equal on 119, and its verdicts equal on 119.

## Finding F-S7b-2: 8 recorded rows are K4 case 5 on both sides, where the plan says PASS
Plan section 6 and Q-A5 (R385 item 18): for f0 and f4, "the 1D row is case 4 and the 2D row case 2, both PASS for
every recorded cruise row". K4's cases in `a5-facts.txt` (1D/2D, by route (i)): f0 `4/2` PASS 18 rows and `5/5` FAIL
4 rows; f4 `4/2` PASS 4; f1 `2/2` PASS 29; f5 `2/2` PASS 24; f2 `3/3` PASS 18 and `5/5` FAIL 4; f3 `3/3` PASS 18. The
case-5 rows ("no progress": never at task speed, `checker8/rules.py:667`) are I1 (f0) and I2 (f2) of
`lab-20261116T222413Z`, `lab-20261118T222336Z`, `lab-20261119T153608Z` and `lab-20261119T173829Z`; their records say
K4 FAIL, and both sides give FAIL. The verdicts are equal on every row; the plan's sentence holds for 22 of the 26
recorded f0 and f4 rows.

## Finding F-S7b-3: a step-5 test lists the six files' folder
R388 item 2's search (`docs/evidence/T-12/lists_search.py` with the six files staged in `tests/host/fixtures-t12/`,
`stop-7b/aisle-lists.txt`): three `ls-files` listings take them: `host/a5-check.sh:84` (the text guard, which they
pass), `tests/host/test_t11b_grammar.py:438` (G3-v5: `V5_FILES`, R388 item 1 rules it) and
`tests/host/test_t11b_unchanged.py:112` (every committed `.scn` without an allowance key run through an old and a
new build of `sim_section2d_host` and compared byte for byte, `both` and `differs`; it counts the files it takes, so
six more change no pinned number; its pinned count is the five `.accept` logs, and A5 adds none). The search lists
`tests/host/test_t12_rules.py:253` as a folder walker without a literal name: step 5's
`test_every_fixture_is_listed` (T12-R-listed) requires every `.scn` in that folder to be used by a `.plan`, and no
plan uses an `a-f<i>.scn`. The plan does not name it; R388 item 1 names `V5_FILES` only.

## Questions for the lead (recommendation first; none decided)
- **Q-S7b-1 How the 2D side of a pair reaches the rules.** (a) Recommended: the 2D section is the one step 5's live
  driver makes (`sim_section2d_host`, which made every step-5 fixture) from the row's accept log as entries, and both
  checks run on it: the 1D fields tick by tick without `wall_ns` (its clock is the perfect one), then K1-K4 and K7;
  the plan's replay stays as a further check that the 1D fields with `wall_ns` equal under the row's recorded wall
  times. (b) The replayed section with the `REPLAY` line left out and `mode=replay` made `mode=live`, both checks on
  it, the two changes named in the test. (c) Another route the lead names.
- **Q-S7b-2 T12-R-listed.** (a) Recommended: as R388 item 1 does for `V5_FILES`: T12-R-listed names the six files
  (each must be in the folder and used by no plan; every other `.scn` still used by a plan), and its failure on adding
  them is the red. (b) The six files in a folder of their own (`tests/host/fixtures-t12-aisle/`), which no test
  lists; `V5_FILES` takes them by that path.
- **Q-S7b-3 The plan's "both PASS".** (a) Recommended: A5 holds by equal verdicts as A5 is written; step 7's note
  names the 8 case-5 rows and corrects the plan's sentence there (the plan stays as committed). (b) The lead rules
  otherwise.

## Held, not committed
`build/t12/step7-held/aisle/a-f0.scn` .. `a-f5.scn`, byte for byte the files `stop7b_a5_facts.py` makes (their
sha256 in `stop-7b/aisle-files.sha256`; `diff` of the two `sha256sum` listings printed nothing). The A5 test is not
written; A7 (`r7-hash-edit`, `a7_scenario_check.py`) and A8 (`a8_engineering.py`) are not started.

## UNVERIFIED and not run
- No step-7 test of A5 exists yet; the counts above are from the facts script only.
- Route (ii)'s sections lack the LOG lines (the live driver has no entry for a log write); K1-K4 and K7 read none.

## Commands
- `timeout 7200 bash --norc docs/evidence/T-12/a4_r389_record.sh`: `step7/a4-r389-green.txt`, `a4-r389-red.txt`.
- `env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/stop7b_a5_facts.py build/t12/stop7b`:
  `stop-7b/a5-facts.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/lists_search.py <paths>` with
  the six files staged: `stop-7b/aisle-lists.txt`; with this commit's files staged: `stop-7b/lists.txt`.
- The suite before this commit: `stop-7b/suite-stop7b.txt` (run after this file was written).
