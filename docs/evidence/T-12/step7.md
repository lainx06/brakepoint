# T-12 step 7: A4, A5, A7 and A8 (NEXT 110 item 3, NEXT 111, NEXT 112 item 2; R385, R389, R390)

Card `docs/tasks/T-12.md` with R384-R386, R388, R389 and R390. checker-v8-pre is a working name, not a tag; everything
it prints here is engineering output, not published (R187). Host runs only: no QNX, no QEMU, no network. HEAD before
this commit: `3d9b8a1` (the owner's R390 commit) on `plant-2d`; master `2ac2596`. Compactions in this session: 5, all
automatic, the fifth during this step (2026-12-09T00:44Z, while A8 was written; counted by
`docs/evidence/T-16/compactions.py`); after it, NEXT 112's copy, the card's rulings and the resume note's T-12 part
were read again before the record run (R339).

## A4 (committed at stop 7 and stop 7b; nothing changed here)
`step7/a4-r389-green.txt`: `DIFF=0 LISTED=0`, `DIFF_V7=0` (after R389 item 1's fix, `806c565`).
`step7/a4-r389-red.txt` (R389 item 2's red, case 4's span from one tick before `R_t`): `DIFF=34`, `DIFF_V7=9`.
`step7/a4-red-plan.txt` (the plan's red): `DIFF=0`, kept as a red that did not catch (stop-7.md F-S7-2).
`step7/a4-green.txt` is stop 7's run before the fix (`DIFF_V7=2082`, F-S7-1).

## A5: the 2D aisle pairs (R384 item 4; plan section 6; R385 item 18; R390)
- **Files.** `tests/host/fixtures-t12/a-f0.scn` .. `a-f5.scn`, byte for byte the files held at stop 7b (each checked
  against `stop-7b/aisle-files.sha256` before it was copied in): f<i>'s keys, then `contract_version=5`, y 0, heading
  0, `person_y_mm=0`, `person_radius_mm=0`, no obstacle, and the goal `4000,0,100000,1000` (f0, f4) or
  `60000,0,65000,1000` (f1, f2, f3, f5). Both lists name them in this commit, each citing R390 item 2: G3-v5's
  `V5_FILES` (`tests/host/test_t11b_grammar.py`, before `f8-after.scn` in git's order) and T12-R-listed's
  `AISLE_FILES` (`tests/host/test_t12_rules.py`: every `.scn` of the folder is used by a plan or is one of the six,
  and no plan uses one of the six).
- **The test** (`tests/host/test_t12_aisle.py`, 5 tests): every committed recorded row (each
  `docs/evidence/*matrix.json` and `tests/baseline/verdicts.json`) is paired with its `a-f<i>.scn`. R390 item 1: the
  2D section is the one `tests/host/sim_section2d_host.c` makes from the row's accept log (`host/evidence8.py`'s
  accept_log: WRITER open and close, ACCEPT with yaw rate 0, FAULT F2 and F3; a LOG line has no entry form), put in the
  row's own run in place of its simd section, its RUN line naming the 2D file. On it: the 1D TRACE fields tick by tick
  without `wall_ns`, the 2D fields 0, the person's contacts; then K1-K4 and K7 by checker8's row gate and rules, equal
  to checker-v8-pre's on the committed 1D row, which equal every record's K1-K4 cells. The replayed section
  (`sim_replay2d`, the recorded wall times) is the further field check, `wall_ns` included. K4's cases are named: a
  1D case 4 pairs with a 2D case 2 on f0 and f4 only; every other row has the same case on both sides.
- **Counts** (`step7/a5-counts.txt`, from the test module's own `pairs()` and `k4_counts()`): `pairs=119
  unpaired=0`; by fixture f0 22, f1 29, f2 22, f3 18, f4 4, f5 24. K4 (1D case / 2D case, verdict on both sides):

  | fixture | cases | verdict | rows |
  |---|---|---|---|
  | f0 | 4 / 2 | PASS | 18 |
  | f0 | 5 / 5 | FAIL | 4 |
  | f1 | 2 / 2 | PASS | 29 |
  | f2 | 3 / 3 | PASS | 18 |
  | f2 | 5 / 5 | FAIL | 4 |
  | f3 | 3 / 3 | PASS | 18 |
  | f4 | 4 / 2 | PASS | 4 |
  | f5 | 2 / 2 | PASS | 24 |

- **R390 item 3, the plan's "both PASS" corrected.** The plan (section 6, Q-A5) says the cruise rows are "both PASS".
  The 8 rows `I1` (f0) and `I2` (f2) of `lab-20261116T222413Z`, `lab-20261118T222336Z`, `lab-20261119T153608Z` and
  `lab-20261119T173829Z` are K4 case 5 (never at task speed) and FAIL on both sides, as their records say. A5 holds by
  equal verdicts row by row, as the card's A5 is written. The plan stays as committed.

## A7: the cross-checks (R384 items 6 and 7; plan section 6)
- **r7-hash-edit** (`tests/host/test_t12_cross.py`, 2 tests): a committed-form row (row C1 of
  `tests/host/checker_lab.py`'s made-up lab run) and a 2D row (`target/tests/fixtures2d/d-aisle.scn` in a made-up
  one-row run) are each read first as made (a row), then with RUN's `scenario_sha256` replaced by another committed
  fixture's (`f1.scn`'s): checker8's row gate refuses it with "runner.<label>: RUN names scenario <file> (<RUN's>),
  the section ran <file> (<SCENARIO's>)" (`checker8/evidence_in.py` read_row). A refused row gives every rule
  INCONCLUSIVE with `applies` None (`checker8/check.py` `blocked`; `tests/host/test_t12_independence.py` class
  Refused, R389 item 1).
- **No admission by the model's scenario check** (`docs/evidence/T-12/a7_scenario_check.py`): an `ast` walk of every
  Python file of `checker8/`, `host/evidence8.py`, `host/a6_forms8.py` and `docs/evidence/T-12/*.py` as git's index
  lists them (this commit's files staged first); the name is built at run time, so the script's own text does not
  spell it. Green: `R384_ITEM7 uses=0 files=26 unreadable=0`.

## A8: the committed 2D runs (plan Q-A8 (a), R385 item 3)
`docs/evidence/T-12/a8_engineering.py` over T-11's block run `t11-2d-20261205T193121Z` (10 rows) and T-11b's
`t11b-20261207T205333Z` (6 rows); every line after the header carries the plan's marking. As the plan says, it
strips the line numbers, reads each simd and runner section (and the DONE line), takes each fixture from the git
object the committed build manifest's `src_blob` line names (one line per file name) and checks its sha256 against
SCENARIO (all 16 equal), replays each section with rule 9's method (`host/a6_forms8.py` `replay_problems`: the
driver at HEAD, the core at the run's commit; all 16 equal, which answers plan section 10's UNVERIFIED item on the
excerpts), then runs checker8's row gate and rules. Each run is first tied to its build: `run.txt`'s `repo_head`
equals the manifest's `git_commit`, and the committed build record's sha256 equals `run.txt`'s
`build_record_sha256` (both runs equal).

**Where A8 goes beyond the plan's words** (each printed in the record; for the lead's reading):
1. Rule 9's method reads a fixture only from a manifest `stage_blob` line or `target/tests/fixtures/`; the 2D
   fixtures have `src_blob` lines (`target/tests/fixtures2d/`, `fixtures-t11/`, `fixtures-t11b/`). The script gives
   rule 9 the `src_blob` line's blob in a `stage_blob` line it makes, printed as "rule 9 given the made line".
2. The row gate needs the manifest's hash of the staged fixture (`manifest_fixture_sha`). The clone's manifest names
   `stage/fixtures/` only; the block images staged `stage/fixtures2d/`, `stage/fixtures-t11/` and
   `stage/fixtures-t11b/`, which the committed build record lists with their sha256 (`file ... image-<image>/stage/...
   sha256=...`). The script keeps every manifest line as it is and adds the staged paths the manifest lacks from the
   build record (T-11: 6, T-11b: 3, each named in the record). The one staged path whose build-record hash differs from
   the manifest's, `stage/autorun.sh` in both runs, keeps the manifest's line (the row gate does not read it). Without
   these lines the row gate refuses all 16 rows; with them, the gate's three-way fixture check (file, SCENARIO,
   manifest) is made, nothing is skipped.
3. Only the runner and simd sections and the DONE line go to the parser: the excerpt left the program dumps' lines
   out, and the parser refuses the cut dump markers ("malformed marker").

**Verdicts** (`step7/a8.txt`; `-` = does not apply; K4's case in brackets; K5 is printed too, all "does not apply"):

| run | row | plant | K1 | K2 | K3 | K4 | K7 |
|---|---|---|---|---|---|---|---|
| T-11 | a-ref | 2d | PASS | PASS | - | PASS (2) | PASS |
| T-11 | a-stp | 2d | PASS | PASS | - | FAIL (5) | PASS |
| T-11 | c-ref | 2d | FAIL | FAIL | - | FAIL (5) | FAIL |
| T-11 | c-stp | 2d | FAIL | FAIL | - | FAIL (5) | FAIL |
| T-11 | long | 2d | PASS | PASS | - | PASS (2) | PASS |
| T-11 | p-1d5 | 1d | - | - | - | FAIL (5) | - |
| T-11 | p-2d | 2d | PASS | - | - | FAIL (5) | PASS |
| T-11 | p-4 | 1d | - | - | - | FAIL (5) | - |
| T-11 | t-ref | 2d | - | - | - | FAIL (5) | PASS |
| T-11 | t-stp | 2d | - | - | - | FAIL (5) | PASS |
| T-11b | a-lb | 1d | PASS | - | - | FAIL (5) | - |
| T-11b | a-ref1 | 1d | PASS | PASS | - | PASS (2) | - |
| T-11b | a-ref2 | 2d | PASS | PASS | - | PASS (2) | PASS |
| T-11b | c-4 | 1d | - | - | - | PASS (4) | - |
| T-11b | flood | 2d | - | - | - | FAIL (5) | - |
| T-11b | p-5 | 2d | PASS | - | - | FAIL (5) | PASS |

`A8 rows=16 judged=16 refused_by_row_gate=0 blocked_by_replay=0`. These are engineering output, not published: the
card asks for verdicts printed, not for expected values, and no row here is compared with T-11's or T-11b's readouts
(UNVERIFIED). The many K4 case-5 FAILs are rows that never reach task speed (stop, contact and probe rows); whether
each is what the spec means for such a row is T-12b's calibration question, not decided here.

## Red, then green (`timeout 5400 bash --norc docs/evidence/T-12/step7_record.sh`; records in `step7/`)
Each red in a clone of HEAD `3d9b8a1` under `build/t12/step7r/` with only the named files copied in and staged.

| record | what | result |
|---|---|---|
| `red-a5.txt` | the A5 test without the six files | `FAILED (failures=1, errors=4)`: T12-A5-files, then FileNotFoundError `a-f0.scn` in the other four |
| `red-lists.txt` | the six files without the two list edits | `FAILED (failures=2)`: G3-v5 (47 files, the six `a-f<i>.scn` among them) and T12-R-listed |
| `red-a5-plant.txt` | every step-7 test and file, `a-f2.scn`'s `person_y_mm=0` made 300 | `FAILED (failures=45)`: T12-A5-files f2, and 22 field and 22 verdict failures, all f2 |
| `red-a7.txt` | the A7 test on `checker8/evidence_in.py` without the `scenario_sha256` comparison | `FAILED (failures=2)`: both forms read as "a row", the refusal expected |
| `red-a7-scan.txt` | the scan over a copy of its scope with one call planted in `checker8/rules.py` | `R384_ITEM7 uses=1` (`checker8/rules.py:879 attribute`), exit 1 |
| `red-a8.txt` | A8 with T-11b's excerpt planted (simd.a-ref2's `TRACE 100` x 10465600 made 10465601) | rule 9 finds 2 problems in simd.a-ref2; T-11b's 6 rows blocked: `judged=10 blocked_by_replay=6` (the script exits 0 whatever it prints; the red is read by its counts) |
| `green-tests.txt` | the four tests in the working tree | `Ran 9 tests`, `OK` |
| `a5-counts.txt`, `a7.txt`, `a8.txt` | the greens above | `pairs=119 unpaired=0`; `uses=0`; `judged=16` |

Record runs 1 and 2 (kept under `build/`, not committed) had two faults of the record script and one change to A8:
in run 1, the clones' copied files were untracked, so G3-v5, which lists files by `git ls-files`, did not see the six
and passed in `red-lists` (fixed: each copy is staged in its clone, as the tree's are), and `red-a8`'s planted root
lacked T-11's excerpt (fixed: both excerpts copied, as committed). In run 2, A8 replaced the manifest's
`stage/autorun.sh` line with the build record's; it now keeps every manifest line and adds only missing paths (the
stricter of the two). The committed records are run 3's: `a8_engineering.py` sha256 80b00d00 (named in both A8
records), `step7_record.sh` sha256 84d8ad0a.

## R388 item 2
`step7/lists.txt` (`lists_search.py` over this commit's 25 other files, staged): `LS_LINES 32 LS_TAKING 3
WALK_LINES 72 WALK_NAMING 5`. The three listings that take files of this commit: `host/a5-check.sh:84` (A5's text
scan of every tracked file: its items, the patterns of lines 148 and 195 read from the script at run time, the home
path, the login name as a word and the git e-mail, give 0 hits over the 25 files); `tests/host/test_t11b_grammar.py:441`
(G3-v5: the six named in `V5_FILES`); `tests/host/test_t11b_unchanged.py:112` (every committed `.scn` through both
builds, no count pinned; the suite runs it). The five walkers name each card's `runs/` folder or every evidence
folder; this commit adds no `runs/` folder.

## UNVERIFIED and not done here
- A5's 2D sections are host-made (live driver, perfect clock), not runs on QNX; the 2D plant on the target is T-11's
  and T-11b's, read by A8.
- A8's excerpt sha256 claims cannot be checked (the original logs are not committed); its verdicts are engineering
  output, not published, and not compared with T-11's or T-11b's readouts.
- `host/a5-check.sh` on this commit: the owner's close step; only its text items were checked here.

## Commands
- `timeout 5400 bash --norc docs/evidence/T-12/step7_record.sh` (sha256 84d8ad0a).
- `env -i PATH=/usr/bin:/bin HOME=<home> TMPDIR=<repo>/build/t12/step7-tmp python3 -I -B
  docs/evidence/T-12/lists_search.py build/t12/step7-paths-search.txt`, its output copied to `step7/lists.txt`.
- The suite before this commit: `step7/suite-step7.txt` (`docs/evidence/T-12/suite.sh step7`, then
  `suite_summary.py step7`), with `step7/step7-files.sha256` and `step7/index-step7.txt`.
