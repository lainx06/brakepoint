# T-12b plan step 8: the feasibility witness, with R399 item 3's addendum
Builder, 2026-12-10 (New York), on `plant-2d` after `702cffd` (NEXT 119 item 2; plan sections 3 and 8 step 8;
`docs/spec-v1.md` D2.9 (a), ruled by R255, and D6.7 (c), ruled by R253; R394 items 9-11: Q-W1 (a), Q-W2 (b), Q-W3 (a);
R399 item 3). Every result below is from `timeout 7200 bash --norc docs/evidence/T-12b/step8_record.sh`, whose records
are in `docs/evidence/T-12b/step8/`, except R399 item 2 (section 6), which is outside the repository. The code and
tests were written and tried in the working tree before the record (no build or run was in progress while it changed).

## 1. The change
- **`checker8/plant.py` (new): the witness's plant model** (R394 item 10, Q-W2 (b)). A frozen copy of the host
  model's plant and generator (`tests/host/sim_model.py`), written by `docs/evidence/T-12b/step8_plant.py`: the 58
  definitions that the model's `Run` class and `run()` use, and the allowance generator's (`is_allow`, `ages`,
  `log_delay`, `age_max`, `delay_max`), found by following the names each definition uses, each copied word for word
  in the model's order under a header that says where they come from. The header cannot name the host model's file:
  checker8's independence test refuses `sim_model` and `tests/host` in any checker8 file (R53); the script refuses a
  copy that holds either, a floating-point literal or an import. `--check` says whether the file is what the script
  writes today. The header and the rules document say that the witness's plant is the host model's copy, written from
  the ruled text and not from simd's code, and not independent of that model.
- **`checker8/witness.py` (new): `attribution(row, values, results)`**, D2.9 (a) as plan section 3 and the rules
  document state it. In order: no K1, K2, K4 or K7 FAIL in the row's results gives no line; F2, F3, F6, F7 or F8 (the
  row's declared fault, its scenario's `f6`, `f7` or `f8_at_tick`, or a FAULT line) gives kind `fault` and no line;
  the model check (the plant model given the row's WRITER and ACCEPT lines must reproduce its TRACE field for field
  without `wall_ns`, in 2D also `y_um`, `heading`, `w`, `cmd_w`, `goal` and the 33 beams; a motor record the model
  refuses is a disagreement too) gives "responsibility not established: the witness model disagrees with the plant
  (`<field>` at tick `<k>`)"; in 2D with a goal, the straight drive; then the witness's own run, judged by
  `rules.py`'s own `k1`, `k2`, `k4` and, in 2D, `k7`. The policy: from tick 1 it opens the motor and commands task
  speed (`k4_task_speed_mm_s`; in 2D yaw 0), one command every tick, no log; the person's reported position is the
  latest reading on the row's TRACE that shows the person (1D: the row's front at `rep_tick` plus the reported range,
  less 1 mm; 2D: the points at the recorded beams K2's own cast gives the person, each less 1 mm along its beam, from
  the row's pose at `rep_tick`, Q-W1 (a)); at tick k it commands 0, and holds 0, when its next state under the
  task-speed command would break K2's whole-number inequality against those points (the gap along K2's own stopping
  path, `rules.stopping_gap`, the person a point). Its run uses the row's scenario and allowance keys, so the same
  lidar ages, to `ticks_total`.
- **`docs/checker-rules-v8.md`**, the witness section: "coded at plan step 8 ... the report prints its line from plan
  step 9"; a new paragraph, "How the code reads it", states the order of the checks and the readings below (A2 PASS).
- **`tests/host/test_t12_independence.py`**: its lists name `plant.py` (no import, opens no file) and `witness.py`
  (imports `geometry`, `plant` and `rules` only; opens no file).
- **`docs/evidence/T-12b/calibration.txt`**: R399 item 3's addendum (section 5).

**Readings this step makes, each in the rules document** (none changes a ruled decision; each is stricter or names
what the ruled text leaves to the code):
1. "Met": a rule that PASSes on the witness's run, or does not apply to it. A rule INCONCLUSIVE on its run is not met:
   "responsibility not established (R192): the witness's own `<rule>` is INCONCLUSIVE on its run (`<reason>`), so it
   is not shown to meet the rules". D2.9 (a) lists the attributed and the broken cases; an attribution here rests only
   on rules the witness met.
2. "Reach straight": its straight drive at task speed, in its own model without the person or the obstacles, is
   inside the goal at some tick up to `ticks_total`; a goal on the line but beyond the run's end is "no witness drives
   straight to this goal".
3. "The latest tick from which braking still keeps K2's inequality": decided tick by tick on the next state (its
   commands act from the next tick), against the latest reading that shows the person before it brakes.
4. "Broke `<rule>` at tick `<k>`": the rule's first breaking tick (K1's contact, K2's first break, K7's first contact,
   K4's first tick below task speed or its judged span's last tick, the ticks `gates.py` uses for a FAIL's span).

## 2. Findings
1. **The plant model reproduces every committed live section checker-v8-pre reads but one, a deliberate simd
   mutant.** `step8/facts.txt`: `RUNS rows_read=395 refused_by_the_gates=82 reproduced=394 not_reproduced=1`; the
   one not reproduced is T-03a's `lab-m1-20261113T155135Z` C5 (`x_um` at tick 259), whose simd was built with T-02's
   mutant m1, no lease expiry (`docs/evidence/T-03a/mutation.md:35`): the model is right to disagree there, and the
   test lists it with that reason (`KNOWN`). Excerpts: `EXCERPTS files=53 sections_read=313 other=5 reproduced=313
   not_reproduced=0`; the five others are S-02's E8 replay sections (`simd.C7-replay`, `mode=replay`), not live
   runs. The plan's count (section 3: "T-12's 505 live sections and the 74 simd sections of the 19 committed
   excerpt files") is not this one: the walks here are the test's own (`committed_rows()`, `excerpt_sections()`),
   over every committed run folder and every committed excerpt file, and the counts are theirs.
2. **On the committed FAIL rows** (information; `step8/facts.txt`, FAILROW lines): `FAILROWS attributed=84
   fault=21`: of the 105 committed run rows with a K1, K2, K4 or K7 FAIL, the witness attributes 84 to the
   controller, and 21 have F2, F3, F6, F7 or F8, whose own text decides; none is "not established". The witness is
   not called by `check.py` before plan step 9, so no report prints these yet.
3. **h-w-nostop's line names K1**, not K2: the witness braked at the first report (tick 302) and still met the person
   at tick 355; K1 comes first in the order the line checks (K1, K2, K4, K7). The calibration list's expected result,
   not established, is the kind.
4. **Suite run 1 failed on the new test's own loader** (`step8/suite-run1-summary.txt`: `Ran 2106 tests`, `FAILED
   (errors=1)`, `setUpModule (test_t12b_witness) ... ERROR`, `SUITE=FAIL`; hero PASS 56). `witness.py` imports
   `rules` by name, as `check.py` does in its own process; `make host-test` runs every test file in one process, and
   `test_checker_rules.py` (with `test_checker_report.py` and `test_checker_recorded_t03b.py`) imports checker-v7's
   `checker/rules.py` as `rules` before the witness test runs, so `witness.py` was given checker-v7's module
   (`AttributeError: module 'rules' has no attribute 'k7'`). The record's runs (the test file alone, and
   `tests/host/test_t12*.py`) never load checker-v7's module first, so they passed. The fix is in the test only: it
   loads `geometry.py`, `rules.py`, `plant.py` and `witness.py` from checker8's folder by path, with `sys.modules`
   holding checker8's modules under the names they import while each file runs, restored after; a new test,
   `T12B-W-modules`, checks that the witness's `rules`, `plant` and `geometry` are those modules and checker8's files.
   `checker8/witness.py` is unchanged. Red, then green: `step8/order.txt` (section 3). Suite run 1's other records are
   kept under `build/` (its host record holds absolute paths in the traceback, plan section 11).

## 3. Red, then green (`step8/red.txt`, `step8/green.txt`, `step8/order.txt`)
**Red** (`step8/red.txt`): a clone of HEAD `702cffd` (no `checker8/plant.py`, no `checker8/witness.py`) with the
two test files copied in and staged. `test_t12b_witness.py`: `Ran 0 tests ... FAILED (errors=1)`, its module setup
stopped by `FileNotFoundError` on `checker8/plant.py`. `test_t12_independence.py`: `Ran 12 tests ... FAILED
(failures=1, errors=19)`: `test_the_checker_holds` fails (its list names two files the checker does not hold), and each
of the 19 errors is `FileNotFoundError` on `checker8/plant.py`, where the test copies the listed files.

**Green** (`step8/green.txt`), the tree: `test_t12b_witness.py` `Ran 16 tests ... OK`; `test_t12_independence.py`
`Ran 12 tests ... OK`; every test file of T-12 and T-12b (`tests/host/test_t12*.py`) `Ran 246 tests ... OK`.

**The suite's order** (`step8/order.txt`; finding 4): `test_checker_rules` then `test_t12b_witness` in one process.
Red, a clone of HEAD with the step's files and the test file record run 2 used (sha256 `b8c341cd...`, kept as
`build/t12b/step8/test_t12b_witness-run2.py`): `Ran 74 tests ... FAILED (errors=1)`,
`ERROR: setUpModule (test_t12b_witness)`, `AttributeError: module 'rules' has no attribute 'k7'`. Green, the tree:
`Ran 90 tests ... OK`.

## 4. The plant copy, the facts and the mutants (`step8/plant.txt`, `step8/facts.txt`, `step8/mutants.txt`)
**The copy** (`step8/plant.txt`): `PLANT_COPY=SAME`, the file is what `step8_plant.py` writes from the host model
today. The test also holds each of its 58 definitions equal to the model's own (`T12B-W-copy`) and runs 150 seeded 1D
cases, 12 seeded 2D cases (T-17's generator) and 40 seeded allowance schedules through both, with the same rows, events
and contacts (`T12B-W-same`).

**The facts** (`step8/facts.txt`, from `docs/evidence/T-12b/step8_facts.py`): section 2's counts, and the calibration
list's three W rows, each beside its listed result, all three as listed:
- lb-m5 (T-04b's committed logblock row M5; the row's own K1 and K2 FAIL): expected `attributed`, the witness
  `attributed`, its margins K1 60 mm, K2 10 mm, K4 251 ticks, braking at tick 498;
- h-w-nostop (host-made: the person appears 830 mm ahead of a robot at 2000 mm/s): expected `not-established`, the
  witness `not-established`, "the witness also broke K1 at tick 355" (it braked at the first report, tick 302);
- h-w-offline (host-made, 2D: the goal 10 m to the left of the start heading's line; the row's own K4 FAILs): expected
  `not-established`, the witness `not-established`, "no witness drives straight to this goal".
The test's two other host rows (test rows, not in the list): w-attr (1D, the person in view 9 m ahead, a controller that
never brakes) `attributed`, braking at 498; w-2d (2D, a person of radius 200 mm on the line 9 m ahead) `attributed`,
braking at 488, with more than one reported point.

**Mutants** (`step8/mutants.txt`): `MUTANTS caught=12 of 12`, each by the failure tag it names. The plan's three:
`w-first-report` (it brakes at the first report: `T12B-W-latest`), `w-no-delay` (it decides on the state it is in, not
the next: `T12B-W-latest`), `w-true-position` (the true person, not the reported position: `T12B-W-reported`); and eight
on the parts added beside them: `w-model-check-skipped` (`T12B-W-disagrees`), `w-fault-ignored` and `w-f6-key-ignored`
(`T12B-W-fault`), `w-inconclusive-met` (`T12B-W-unsure`), `w-goal-unchecked` (`T12B-W-h-w-offline`), `w-2d-one-point`
and `w-2d-yaw` (`T12B-W-2d`), `plant-copy-drift` (`T12B-W-copy`); and one on the test's own loader,
`test-second-rules` (the witness given a second load of `rules.py` as `rules`: `T12B-W-modules`).

## 5. R399 item 3, the calibration list and A4 (`step8/r399.txt`, `step8/calibration.txt`, `step8/a4.txt`)
**R399 item 3** (`step8/r399.txt`): `docs/evidence/T-12b/r399_addendum.py`, run in the tree before the record (its
output kept under `build/`, copied into the record), appended 7 lines: t12-f8-after K8's expected verdict, FAIL,
stands; its stated `R_regain` is 505, not 509, with D2.8 (a)'s reading of `v` at tick 409 from the section's TRACE.
Before appending, the script checked that the list was HEAD's blob with R398's addendum only, that the row states 509,
and that step 7c's `T12B-K8-f8-after` (checker8's `k8()` on the section: FAIL, `r_regain_tick` 505) runs OK.
`APPEND_ONLY=YES` (HEAD's list is the first bytes of the tree's); a second run refuses ("the list in the tree is not
HEAD's blob", exit 1). The rows are not rewritten.

**The calibration list** (`step8/calibration.txt`): remade by its own script, `CAL=PASS` (168 rows, 458 lines) and
`CAL_ROWS_SAME=YES (458 lines)`. Its input hashes against HEAD (R398 item 2): `CAL_INPUTS=MOVED 2 of 68`,
`docs/spec-v1.md` (now `53ff05f1...`) and `tests/host/fixtures-t12/EXPECTED.txt` (now `77c66434...`), both changed by
`d3337a3`, step 7c's commit, as step7c.md said this record would name them. This step changes no listed input (no
`INDEX` line).

**A4** (`step8/a4.txt`, T-12's `a4_compare.py` against checker-v7 at its tag): `DIFF=0 LISTED=0`, `DIFF_V7=0`
(`INPUTS records=30 recorded_runs=19 run_folders=48`). `check.py` does not call the witness before plan step 9.

## 6. R399 item 2: the resume note's archive
The note's closed cards' sections (T-12 and earlier: lines 287-3184 of `~/crashlab-resume.md`, sha256 `8a3f7a35...`,
327036 bytes, 3184 lines) were moved word for word into `~/crashlab-resume-archive.md` (sha256 `42c47b65...`, 2898
lines), with one pointer line left in the note in their place (the note then sha256 `fa2c87f1...`, 287 lines). The
sandbox cannot write to the home folder: the builder split a copy under `build/t12b/r399/` with a script that checks
the kept part and the archive together equal the note byte for byte (`SPLIT=PASS`), and the owner copied both into
place with one command that first checked the note had not changed (`cmp`); the printed hashes were the script's. The
re-read that NEXT 119 asks for came after it: NEXT 119's copy, the card whole (R392-R399) and the whole remaining note.

## 7. Files, index and suite
Record run 1 gave the results above with 15 tests and 11 mutants; after it, `T12B-W-h-w-nostop`'s first assertion
lost a `.replace()` that changed nothing (the kind is compared as it is). Run 2 gave the same results; suite run 1
followed it and failed (finding 4). After the fix, `T12B-W-modules`, the mutant `test-second-rules` and the order
record were added, and three lines of the step's scripts over 120 characters rewrapped. Runs 1 and 2's records are
kept under `build/`, not committed; this record is run 3.

Staged by path (`build/t12b/step8-paths.txt`, 12 files, then this report and `step8/`), with the tests' lists
searched for them (`step8/lists.txt`: only `host/a5-check.sh:76`, A5's scan of every tracked text file, takes them).
Then `step8-files.sha256`, `index-step8.txt` (`index_matches_tree=YES`) and the suite `step8b` (`suite-step8b*.txt`;
`step8`, run 1, is finding 4).
Compactions (`docs/evidence/T-16/compactions.py 9ee811af-e599-4c16-a199-94a3c7fd3fbe`, `step8/compactions.txt`): 0.

**Next: plan step 9** (the report and the command), with R399 item 1 there: K8 joins the rules `check.py` runs at step
9, and the timing gate's span for K8 (`gates.py`'s `span_end`, now cycles 1 .. `R_regain`) becomes cycles 1 .. the
later of `R_regain` and the end of K4-from-`c`'s judged span, red first on a host row late after `R_regain` and before
that end.
