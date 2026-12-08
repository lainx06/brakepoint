# T-12 stop 7: A4 finds a step-6 fault (a refused row's "applies"), and the plan's A4 red changes no verdict

NEXT 110 item 4: two results differ from the plan and a ruling, so the builder stops. This commit holds A4's script,
its record and these facts; A5, A7 and A8 (the rest of step 7) are not started. HEAD before this commit: `63fc254`
(step 6). checker-v8-pre is a working name, not a tag; engineering output, not published (R187).

## What ran
`timeout 7200 bash --norc docs/evidence/T-12/step7_a4_record.sh` (run 1: about 50 seconds by its files' times, the
checkout `build/t12/a4/v7-clone` at 17:57:35 and the records at 17:58:23 EST), which runs
`docs/evidence/T-12/a4_compare.py` three times (records in `step7/`):
- `a4-green.txt`: checker-v8-pre at `63fc254` on all 48 committed lab-/matrix- run folders. checker-v7 runs from a
  clone of this repository checked out at the tag `checker-v7` (`build/t12/a4/v7-clone`; its run gate calls git, so
  an export without git objects cannot run it). Inputs: `records=30 recorded_runs=19 run_folders=48
  unrecorded_runs=29 problems=0` (every record, row file and serial log is the committed blob; `v8-list.txt` says
  `LISTED=0`).
- `a4-red-plan.txt`: the plan's red (section 2, "How every other row is checked"): a clone of HEAD with K4 case 4
  judged to `ticks_total - 1` (`checker8/rules.py`, case 4: `held_to = total + 1` made `held_to = total`), on the
  records only (`--only-recorded`).
- `a4-info-start.txt`, information, not the plan's red: a clone of HEAD with case 4's span starting one tick before
  `R_t` (`range(r_t, held_to)` made `range(r_t - 1, held_to)`), on the records only.

The counts below are from `docs/evidence/T-12/stop7_facts.py` (`stop-7/facts.txt`), which reads those records and the
row files both checkers wrote under `build/t12/a4/green/`.

## Finding 1 (F-S7-1): a row the evidence refuses says `applies: true` in checker-v8-pre (step 6's fault)
- **Against the 19 recorded runs: `DIFF=0 LISTED=0`** over 1024 cells (30 records, K1-K5 as each record holds them,
  and K7 "does not apply" on every recorded row). A4's first count holds on this run.
- **Against checker-v7 on the 29 unrecorded folders: `DIFF_V7=2082`** (`a4-green.txt`, `exit=1`). 399 rows. On 52
  rows both checkers judge the section; those agree on K1-K5, and K7 does not apply. The other 347 rows (all 29 runs)
  are rows checker-v7 refuses: the run gate does not accept 327 of them (a6 exit 1), and the row gate refuses 20 (a
  `runner.L1` section missing, `RUN args=1`, a REPLAY line where a TRACE line belongs). On those 347 rows, every DIFF_V7
  line is one of two forms, and no verdict differs:
  - K1-K5 (1735 lines): checker-v8-pre `applies=yes verdict=INCONCLUSIVE`, checker-v7 `applies=None
    verdict=INCONCLUSIVE` (the script prints None as `no`). The reasons are the same on every rule.
  - K7 (347 lines): checker-v8-pre's K7 is INCONCLUSIVE with the same reason, where the script expects "does not
    apply" on every 1D row.
- **Cause: step 6's code.** `checker8/check.py:42-44`'s `blocked` builds each rule's result with
  `rules.inconclusive`, which sets `applies: True`. checker-v7's `blocked` (`checker/check.py:46-49`) sets
  `applies: None`, and both functions' docstrings say "not even 'applies' is known".
  `tests/host/test_checker_report.py:170` pins `None` for checker-v7. Step 6's comparison with checker-v7
  (`tests/host/test_t12_independence.py`, `test_verdicts_against_checker_v7`) uses a made-up lab run with no refused
  row, so it could not see this. The matrix cell and the row file both carry the wrong `applies`. The verdicts,
  reasons and sentences are unchanged.
- **The K7 lines** need a reading as well as the fix. A refused row is not known to be 1D (its evidence was not read),
  so K7 there is INCONCLUSIVE like every other rule, not "does not apply". `a4_compare.py` expects "does not apply" on
  every row; it should expect, on a row checker-v7 refuses, K7 INCONCLUSIVE with `applies: None` and the other rules'
  reason.

## Finding 2 (F-S7-2): the plan's A4 red gives `DIFF=0`
`a4-red-plan.txt`: `CELLS recorded=1024`, `DIFF=0 LISTED=0`, `exit=0`. Judging case 4 to `ticks_total - 1` changes no
recorded verdict. The reading `rec-present` puts 70 of `q-p1-facts.txt`'s rows in case 4, 22 of them recorded;
all 22 hold task speed through their last tick (`first_below=None`, `top=2000000`, `v_end=2000000`). Judging one
tick fewer cannot turn any of them into a FAIL. The plan expected `DIFF>0` on a stated row, so the red shows nothing
about A4's script.

The information run (`a4-info-start.txt`), case 4's span starting one tick before `R_t`, gives `DIFF=34`, `exit=1`.
Every DIFF line is K4 `FAIL` against a recorded `PASS`, on the cruise rows of the 19 recorded runs (rows listed in
`stop-7/facts.txt`; for example `lab-20261113T155416Z C1`, the T-04a calibration record).

## Q-S7-1 for the lead: the refused rows' "applies"
- **(a) Recommended:** `checker8/check.py`'s `blocked` gives checker-v7's result (`applies: None`, no facts, no chain;
  `margin` and `margin_note` None), for every rule, K7 included. The test is red first: step 6's comparison with
  checker-v7 also runs on a lab run the run gate refuses (a `checker_lab` run with one record changed), and a
  checker8 test asserts `applies` None on every rule of a refused row. `a4_compare.py` expects, on a row checker-v7
  refuses, K7 INCONCLUSIVE with `applies: None` and the other rules' reason, and on every other row "does not apply".
  Then A4 is run again: `DIFF_V7=0` is expected, from the facts above.
- (b) Keep `applies: True` and list the 2082 cells as differences. Not recommended: checker-v7's tests pin None, and
  the function's own docstring says None.
The fix is in a file step 6 committed (`checker8/check.py`), so it is either a commit of its own before step 7 or a
part of step 7's commit; the builder recommends its own commit (red, then green, the suite), named for this stop.

## Q-S7-2 for the lead: A4's red
- **(a) Recommended:** the red is the information run's change: case 4's span starting one tick before `R_t` gives
  `DIFF=34` on the stated cruise rows (`lab-20261113T155416Z C1` first). This is the same kind of fault as the plan's
  (an off-by-one in case 4's judged span), at the span's other end.
- (b) Another planted change, named by the lead.

## What this commit holds
`docs/evidence/T-12/a4_compare.py`, `step7_a4_record.sh`, `stop7_facts.py`, `step7/a4-green.txt`,
`step7/a4-red-plan.txt`, `step7/a4-info-start.txt`, `stop-7/facts.txt`, this file, and the suite's records
(`stop-7/`). Nothing else changes: `checker8/` is as step 6 committed it.

## R388 item 2
`stop-7/lists.txt` (`lists_search.py` over the 8 files above): `LS_LINES 30 LS_TAKING 1 WALK_LINES 71 WALK_NAMING 5`,
the same listings as step 6's (`step6/lists.txt`; a sorted diff of the `LS` and `WALK` lines without line numbers
differs only in A5's `takes=` count). The one listing that takes these files is A5's text guard: its item 4 over
the 8 files (the absolute-path pattern read from `host/a5-check.sh:148` at run time, the home folder, the login name
as a whole word, the git e-mail) 0 files, item 6's name pattern (`host/a5-check.sh:195`) 0 paths. This stop adds no
`runs/` folder and no `.scn`, `.accept` or other file of a kind a test lists by name.

## Not done, UNVERIFIED
- A5 (the aisle pairs, with the six `a-f<i>.scn` named in `V5_FILES`, R388 item 1), A7 and A8: not started.
- `a4_compare.py`'s list handling: the list is empty (R385 item 4) and the script refuses a list with rows, so no
  listed difference was ever compared.
- A5 (`host/a5-check.sh`) on this commit: the owner's close step.
- Compaction: auto, three in this session by the builder's count (the last during step 6); to be counted from the
  transcript with `docs/evidence/T-16/compactions.py` at hand-off.

## Commands
- `timeout 7200 bash --norc docs/evidence/T-12/step7_a4_record.sh` (run 1): `step7/a4-green.txt`,
  `step7/a4-red-plan.txt`, `step7/a4-info-start.txt`.
- `env -i PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-12/stop7_facts.py` (`stop-7/facts.txt`; run after
  `step7_a4_record.sh`, reading its records and `build/t12/a4/green/`).
- `env -i PATH=/usr/bin:/bin HOME=<home> TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/lists_search.py <paths>`
  (`stop-7/lists.txt`, R388 item 2), the index check and the suite: `stop-7/`.
