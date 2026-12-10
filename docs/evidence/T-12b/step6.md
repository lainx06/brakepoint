# T-12b plan step 6: the doubts
Builder, 2026-12-09 (New York), on `plant-2d` after `bf64ebf` (NEXT 117 item 2; plan sections 2.6 and 8 step 6;
`docs/checker-rules-v8.md`, "The doubts"; `docs/spec-v1.md` D5.1, D5.2 and D5.4, each ruled (a) by R255; R394 items 8
and 9; R397 item 2). Every result below is from `timeout 7200 bash --norc docs/evidence/T-12b/step6_record.sh`, whose
records are in `docs/evidence/T-12b/step6/`. The doubts, the ancestry answer and the motor pairing were tried first in
scratch scripts over the same 48 run folders, with the same results row by row.

## 1. The change
- **The ancestry answer (R394 item 8, Q-D1 (a))** is the run gate's, `host/a6_forms8.py`.
  - With `--ancestry`, after a run's rule 9 lines, the gate prints
    `ancestry: run=<run> commit=<the manifest's git_commit> d5aceed=yes|no e61bfbd=yes|no`. "yes" means the commit is
    that commit or descends from it (`git merge-base --is-ancestor`, with a6's git environment). When git cannot tell,
    or GIT_* variables are set, or the manifest has no single `git_commit` line, the gate prints
    `ancestry: run=<run> no answer (<why>)`.
  - Without `--ancestry` the gate's output is a6's, unchanged; T-12's T12-A3-a6-gate still holds that.
  - "Made before `e61bfbd`" is read as `e61bfbd=no`: the commit is not `e61bfbd` and does not descend from it. On all
    48 run folders this reading gives D5.4's "Also root" column (section 4).
- **checker8's reader** (`checker8/evidence_in.py`):
  - `run_gate()` is unchanged: same command, same result. `run_gate_answers()` starts the gate with `--ancestry`.
  - `ancestry_answer()` takes the answer only from exactly one line of the whole form that names the run, in the
    run's block of gate lines.
  - `image_secpol()` reads the image's `--secpol` mode: the one `--secpol=<word>` of the manifest's one
    `mkqnximage_cmd` line, else None. `read_row()` keeps it as `secpol`. `manifest_identity()` is step 4's,
    unchanged (record run 1 below).
  - `read_row()` also keeps `i1_row`: whether the run holds the lab's row I1 (a `TEST I1` line, or a section named
    `<program>.I1`).
  - `load_policies()` reads `checker8/policies.json` and refuses a malformed list.
- **`checker8/policies.json` (R394 item 9, Q-D2 (a))** is the list frozen with the checker. It names five blobs of
  `target/secpol/lab-policy.txt`: every committed blob with exactly one `sim_ctl` allow rule,
  `allow default default:sim_ctl {` (line 89), and no wildcard or attribute rule. Each blob is listed with the commit
  that committed it. Two other blobs were committed and are not listed:
  - `aa797474` (`b282dae`) has no `sim_ctl` class;
  - `b744071b` (`150af0c`) declares the class but has no allow rule.
- **`checker8/doubts.py` (new)** is D2.1's step 3. `doubts()` gives D5.1 (a)'s seven doubts in the table's order, each
  with the record that rules it out or the reason it is open. `apply()` is D5.2 (a): an open row doubt turns every
  PASS INCONCLUSIVE, naming the doubts; a FAIL stands and lists them under `could_be_wrong`. "simd late" is the timing
  gate's; "trace lost" and "replay diverged" are the row and run gates'. `doubts.py` imports nothing.
- **Readings beyond the words, each stricter and each with a test and a mutant (section 3).** The rules document now
  states each.
  - A listed policy counts as in force only in an image built in the enforcing `--secpol` mode. In open mode the
    policy is only the base of policy generation and processes are unconstrained (`docs/evidence/S-02/q5/facts.md`,
    F-Q5-1). This follows the spec's "the lab policy in force" and D5.1's committed-runs column ("closed from T-03b's
    enforcing image; open before it"). It opens the doubt in three T-03b runs that stage the listed `27b83d01` in an
    image built in open mode. All three are in D5.4's table, so no verdict moves (section 4).
  - R134's pairing is read both ways and one to one: at every tick, as many motor-write CLIENT lines as WRITER opens,
    each CLIENT line with its WRITER's uid, gid and type.
  - The ancestry answer counts only for the commit the row's manifest names.
  - In a run that holds row I1, the inherited descriptor needs lab_test's I1 descriptor report to be clean: no
    `fd_open` line, one `fd_scan rc=0` and one `fd_scan_check` with rc 3 or more (`docs/isolation.md`).
- **R397 item 2:** on an F8 row, the restarted controller is one new pid, after the FAULT F8 line's `N`. Its first
  motor-write CLIENT line carries the controller's uid, gid and type; its WRITER open is at that tick with the same
  witness; and its pid equals EXIT's `restarted_pid`. From `N` on it counts as the controller for the pairing. Any
  other holder of the motor, the supervisor's own type among them (R342), keeps the doubt open. Plan step 7's K8 is
  to use the same identification.
- **The rules document's doubts section** names the files and states the four readings above.
  `tests/host/test_t12_independence.py` lists `doubts.py` with `gates.py`'s allowances: no imports, no files.
- **Not called yet.** `checker8/check.py` does not call the doubts yet. Plan step 9 replaces D2.1's steps 3, 4 and 7
  stubs. Its run gate call then becomes `run_gate_answers()` (T-12's FilesRead test pins the gate's command line, and
  moves with it), and `CHECKER_FILES` gains `doubts.py` and `policies.json`. Step 9 also writes D5.3's list and its
  three limit sentences in `report.py`. So A4 is unchanged (section 4).

## 2. Red, then green (`step6/red.txt`, `step6/green.txt`)
`tests/host/test_t12b_doubts.py` has 17 tests, tagged `T12B-DB-*`:
- **Ancestry:**
  - every committed lab and matrix run folder's answer against D5.4's table;
  - two manifests under other names: an old commit under a new name, and a new commit under a D5.4 name;
  - the cases with no answer (GIT_* set, no or two `git_commit` lines, an unknown commit), and the answer lines
    checker8 must not read;
  - the gate run end to end with `--ancestry` on `matrix-reference-20261119T175128Z`, through `run_gate_answers()`.
- **Each doubt on committed rows:** `lab-20261119T173829Z` C1, `lab-20261115T211523Z` C1 and
  `matrix-reference-20261119T175128Z` M1, read by checker8's row gate. All four row doubts are ruled out on the lab
  row, and its verdicts stay. Then one planted change opens each:
  - "ran as root": the controller's CLIENT lines with uid 0; the answer "made before"; an answer for another commit;
    the T-03b row's WRITER witness with uid 0.
  - "inherited descriptor": the answer "no"; an `fd_open` line in the I1 report; the I1 section taken out.
  - "wrote the control device": the open mode; no mode; two modes; an unlisted blob; no staged policy; a stray F2.
  - "another client was given the motor": another pid; another type; the CLIENT line taken out; a second CLIENT line.
- **T-07b's four F8 rows (R397 item 2)** from the committed excerpts: the restarted controller found, with its pid
  equal to EXIT's `restarted_pid`, and the doubt ruled out. Then planted: another new pid, the supervisor's type, and
  the row without F8.
- **D5.2:** on made-up results, a PASS is withheld and a FAIL stands with the doubt listed; the gates' own doubts are
  not applied twice.
- **D4.7's four rows after both gates:** M1's and C9's row doubts ruled out; C5 with "ran as root" and "inherited
  descriptor" open; C6 with "inherited descriptor" open; their verdicts as D4.7 (a)'s table gives them.
- **D5.4:** every row of D5.4's runs that the row gate reads has the inherited descriptor open, no PASS, and every
  FAIL standing.
- **The policy list:**
  - each listed blob is its commit's `target/secpol/lab-policy.txt`, holds its line, and has no other `sim_ctl` allow
    rule and no wildcard or attribute rule;
  - every blob a committed run staged in the enforcing mode is listed;
  - five malformed lists are refused.
- **The reader:** the mode, three manifests with none, `manifest_identity()`'s two keys, and `i1_row`.

The red runs in a clone of HEAD `bf64ebf` with the two test files copied in and staged:
- Every test of the new file FAILs (17 of 17). Each stops at its first assertion, because the step's functions are
  not there. So the red shows that they are absent. What each planted input catches is shown by the mutants
  (section 3), each of which takes one check out.
- In T-12's independence test, T12-I-holds FAILs, 19 subtests are ERROR, and 8 tests pass. The record keeps result
  lines only. Run again in the red clone (`env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -B -W
  ignore::ResourceWarning -m unittest discover -t tests/host -s tests/host -p test_t12_independence.py`, the
  exception lines counted), the 19 are all `FileNotFoundError: ... checker8/doubts.py`: the test copies checker8's
  listed files, and the step's file is not there. Step 5's same 19 ERRORs, left UNVERIFIED in `step5.md`, have this
  form with `gates.py`.

The green runs in the working tree: the two files pass (17 and 12 tests OK), and so do all 194 tests of
`tests/host/test_t12*.py`.

**Record run 1 (kept in `build/`, not committed):** the green's broad run FAILED 6 subtests of step 4's
`tests/host/test_t12b_reader.py` (T12B-M1 and T12B-M2). They compare `manifest_identity()`'s result whole, and the
first version of this step had added the `--secpol` mode to it. I had not listed what pins that result before changing
it (CLAUDE.md, T-11's lesson). Step 4's expected values were not changed. Instead `manifest_identity()` went back to
step 4's form, and the mode moved to `image_secpol()`. `T12B-DB-reader` now also holds `manifest_identity()`'s two
keys. Record run 2 is the committed one; its red, mutants, facts and A4 are as run 1's.

## 3. Mutants (`step6/mutants.txt`)
Nine mutants, run in a clone of HEAD with the step's files copied in and staged; each is caught by the test it
names, which ran and FAILed (`MUTANTS caught=9 of 9`):
- the plan's three:
  - `doubt-fail-withheld` (an open doubt turns a FAIL INCONCLUSIVE): T12B-DB-apply;
  - `doubt-root-uid` ("ran as root" ruled out without the uid): T12B-DB-root-uid;
  - `doubt-d5aceed-name` (the answer by a6's two name lists, `PRE_R141_I1_RUNS` and `MATRIX_V4_RUNS`, 19 names):
    T12B-DB-d54, by D5.4's 16 other runs;
- `doubt-d5aceed-name-table` (the answer by the run names the spec holds): T12B-DB-name;
- one for each stricter reading of section 1:
  - `doubt-answer-commit`: T12B-DB-root-before;
  - `doubt-ctl-mode`: T12B-DB-ctl;
  - `doubt-i1-report`: T12B-DB-inherited;
  - `doubt-r134-count`: T12B-DB-motor;
- `doubt-f8-restart` (R397 item 2 never applied): T12B-DB-f8.

## 4. Facts and A4 (`step6/facts.txt`, `step6/a4.txt`)
`step6_facts.py` judges every committed lab and matrix run folder's rows with the working tree's files: the row
gate, the rules, the timing gate, then the doubts with the gate's ancestry line. It does not apply the run gate, so
the 16 mutant runs (`lab-m<N>-...`), which check.py's run gate refuses as record-only runs, are judged here as
information only. In the record:
- `ancestry_equal=48`: every run folder's answer is D5.4's. The table's 35 runs answer `d5aceed=no`, and their
  "Also root" column is the `e61bfbd=no` answer. The 13 others answer `d5aceed=yes`, `e61bfbd=yes`.
- Open, by run and by row the row gate reads (395 rows read, 153 refused, as before this step):
  - ran as root: 25 runs, 153 rows;
  - inherited descriptor: 34 runs, 306 rows. The 35th of D5.4's runs, `lab-m16-20261113T150254Z`, has every row
    refused by the row gate.
  - simd late: 15 runs, 19 rows;
  - wrote the control device: 15 runs, 128 rows;
  - another client was given the motor: 26 runs, 233 rows;
  - trace lost and replay diverged: none.
- `OUTSIDE_D54 rows_with_a_row_doubt_open=0`: on the 13 runs after `d5aceed` no row doubt is open, so the doubts
  withhold no PASS outside D5.4's runs. `pass_withheld=689`, `fail_kept_with_doubt=146`, `fail_turned=0`.
- "Ran as root" is open in 10 runs made at or after `e61bfbd`, all in D5.4's table (listed by script from
  `step6/facts.txt`):
  - in 8 runs of T-03b's folder, on row I2 only: no CLIENT line and no motor open, so no record of the controller's
    uid. D5.1's committed-runs column closes T-03b's runs by the WRITER witness, and I2's controller opens no motor.
    Missing evidence leaves the doubt open; the inherited descriptor is open on these rows too, so no verdict moves.
  - in the two `lab-m23` mutant runs (T-03b's and T-03c's), on rows C1-C9, every row the row gate reads there: the
    WRITER witness's uid is 0 in one and the CLIENT line's uid is 0 in the other, mutant m23's root controller.
- D4.7's rows: C5 and C6 also have open doubts that D4.7's "Under v8" column does not name: "wrote the control
  device" on C5 (T-05, no policy) and "another client was given the motor" on both (no CLIENT line before T-03c). Both
  are D5.1's committed-runs column, and neither changes a verdict D4.7 states.

A4 (`step6/a4.txt`): `DIFF=0 LISTED=0`, `DIFF_V7=0`, as asked. check.py does not call the doubts yet.

## 5. Files, index and suite
Staged by path (`build/t12b/step6-paths.txt`), with the tests' lists searched for them (`step6/lists.txt`). Then
`step6-files.sha256`, `index-step6.txt` (`index_matches_tree=YES`) and the suite `step6` (`suite-step6*.txt`).

After compaction 5 (automatic, at this step), I re-read NEXT 117's copy, the card's rulings and lines 1-362 of the
resume note (T-12b and T-12). Lines 363-3081, the history of closed cards, were not re-read.

Next: plan step 7 (K8).
