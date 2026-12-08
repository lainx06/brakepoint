# T-12 step 6: the report and the command of checker-v8-pre (NEXT 110, item 3; R385; plan step 6)

checker-v8-pre is a working name, not a tag; engineering output, not published (R187). Every result below is from host
runs of the checker's Python and of the plant's own C core (`target/include/sim_core.h`, through
`tests/host/sim_section2d_host.c` and `tests/host/checker_lab.py`); nothing ran on QNX or in QEMU.

## What this step adds
| File | What |
|---|---|
| `checker8/report.py` | the sentences, margins, evidence chains, assumptions and records of `docs/checker-rules-v8.md` ("The evidence chain of a FAIL", "Margins (D2.11)", "Assumptions listed with every report"): checker-v7's sentences kept, the second table's added, a margin sentence beside every PASS and FAIL |
| `checker8/check.py` | the command: `matrix RUN_DIR --rows ... [--out]` only; every printed line starts with the working name; the run gate is `host/a6_forms8.py` (step 2's) |
| `checker8/rules.py` | two changes for the report: K4's "does not apply" (a declared fault at or before T0) carries its fault, tick and T0 as facts (its reason text is unchanged); K5's PASS and FAIL carry D2.11's note "not applicable: a discrete outcome" |
| `tests/host/test_t12_rules.py` | class `Report`, 5 tests: every result's sentence against the document's tables, filled by the test's own code; checker-v7's kept sentences against `checker/report.py`; the margin sentences; K5 on two committed F4 rows; the row report and the matrix records |
| `tests/host/test_t12_independence.py` | R53 for `checker8/` (plan section 7, the "checker/ file set and imports" row): a copy of `tests/host/test_checker_independence.py` with checker8's files, imports, gate and fixture folders, 10 tests |
| `docs/evidence/T-12/step6_record.sh`, `step6_mutants.py`, `step6/` | the records below |

## Results
All by `timeout 3600 bash --norc docs/evidence/T-12/step6_record.sh` (run 1; every child under `env -i` with PATH and
TMPDIR only), records in `docs/evidence/T-12/step6/`:
- **Red 1** (`red.txt`): a clone of HEAD `1b54d8b` (step 5; no `checker8/report.py`, no `checker8/check.py`) with
  this step's two test files copied in. `test_t12_rules.py`: `setUpClass (test_t12_rules.Report) ... ERROR`
  (`FileNotFoundError` for `checker8/report.py`), the 9 tests of step 5 OK, `FAILED (errors=1)`, `exit=1`.
  `test_t12_independence.py`: `FAILED (failures=2, errors=20)`, `exit=1`; every error a `FileNotFoundError`, for
  `checker8/check.py` (the 19 breach copies) or for the audit run's event log (`setUpClass` of `FilesRead`: its child
  could not run the missing command, so it wrote no log); the failures `T12-I-holds` (the folder's files) and
  `T12-I-isolated` (no command to run).
- **Red 2** (`mutants.txt`): the same clone with this step's `checker8/report.py`, `checker8/check.py` and
  `checker8/rules.py`, one seeded change at a time: `MUTANTS caught=21 of 21`, each by the failure tag it names:

  | Mutant | Change | Named tag (the test that catches it) |
  |---|---|---|
  | `m-k7-sentence` | K7's FAIL sentence reworded | `T12-R-report-sentence` (`k7-two`, `k7-vertex`) |
  | `m-k4-span` | K4's span never ends at the excuse | `T12-R-report-sentence` (`k3-short` and others) |
  | `m-k4-also` | a second K4 heading without "Also:" | `T12-R-report-sentence` |
  | `m-k4-within` | "came within" rounded to the nearest | `T12-R-report-sentence` (`k2-turn` and others) |
  | `m-k4-cruise` | K4's cruise PASS without its case words | `T12-R-report-sentence` (`1d-no-person`) |
  | `m-k3-yaw` | K3's FAIL always in speed words | `T12-R-report-sentence` (`k3-spin-edit`) |
  | `m-k2-nomeet` | K2's clear-only PASS in checker-v7's words | `T12-R-report-sentence` (`k2-passby`) |
  | `m-k2-nogap` | K2's PASS without its last-tick words | `T12-R-report-sentence` (`k2-turn`) |
  | `m-k1-fail` | checker-v7's K1 FAIL sentence reworded | `T12-R-report-sentence` (the 1D rows) |
  | `m-k1-pass` | checker-v7's K1 PASS fact reworded | `T12-R-report-v7` (the 1D rows) |
  | `m-margin-id` | K7's margin without its obstacle | `T12-R-report-margin` (`k7-diag`, `k7-two`, `k7-vertex`) |
  | `m-run-scope` | no run-scope sentence in the row record | `T12-R-report-row` |
  | `m-chain-2d` | the evidence chain without y, heading and yaw rate | `T12-R-report-row` (`k1-corner`) |
  | `m-assume-2d` | the robot width's unit wrong | `T12-R-report-row` |
  | `m-k4-dna-facts` | K4's early-fault "does not apply" without its facts | `T12-R-report-coverage` |
  | `m-k5-note` | K5's PASS and FAIL without D2.11's note | `T12-R-report-k5` |
  | `m-k7-1d` | K7 "PASS" on a row without obstacles | `T12-I-v7-cells` |
  | `m-prefix` | printed lines without the working name | `T12-I-prefix` |
  | `m-check-import` | `check.py` imports `subprocess` | `T12-I-holds` |
  | `m-check-opens` | `check.py` opens `docs/checker-rules-v8.md` | `T12-I-audit` |
  | `m-gate-v7` | the run gate is checker-v7's `a6_check.py` | `T12-I-holds` (and `T12-I-audit`) |

  `m-k4-dna-facts` shows why the coverage test is there: without the facts, both the report and the test fall back
  to checker-v7's "Does not apply: <reason>." and agree; only the check that the table's "K4 does not apply" row is
  used at least once fails.
- **Green** (`green.txt`): `test_t12_rules.py` `Ran 14 tests`, `OK`, `exit=0`; `test_t12_independence.py` `Ran 10
  tests`, `OK`, `exit=0`.
- **Every result's sentence** (`sentences.txt`, 243 results: 33 fixtures x 6 rules, the 7 1D rows x 6, the two K5 and
  the one K4 results the test makes; by `awk '/^[a-z0-9]/ && $2 ~ /^(PASS|FAIL|INCONCLUSIVE|none)$/ {print $2}'
  docs/evidence/T-12/step6/sentences.txt | sort | uniq -c`): 48 PASS, 41 FAIL, 13 INCONCLUSIVE, 141 does not apply;
  89 margin sentences (`grep -c '^ *Margin: '`), one beside each PASS and FAIL. Among them: `k3-spin-edit` K3 "FAIL:
  ... at tick 412 its yaw rate was 519509400 binary-angle units per second and at most 492166800 was allowed." with
  "Margin: 0 ticks." (the document's K3 margin is defined for a FAIL whose robot stands still by `ticks_total`;
  `EXPECTED.txt` gives `margin=0ticks`); `k4-early` K4 "Does not apply: the declared fault F2 at tick 100 is at or
  before the start allowance (tick 228)."; `k3-short` K4 "FAIL (no progress): the robot never reached its task speed
  of 2.00 m/s by tick 399 (the excuse); its top speed was 1.00 m/s at tick 101. Also: The robot never reached its job
  point: it came within 79.36 m of the goal."
- **The command** (`matrix.txt`): `checker8/check.py matrix` on the made-up 1D lab run of `tests/host/checker_lab.py`
  (rows C1-C8): `matrix exit=0`; 18 printed lines, each starting "checker-v8-pre (working name; not a tag, not
  frozen):" (`grep -c`), then its `matrix.md`. The independence test compares the same run's cells with checker-v7's:
  K1-K5 equal, K7 "does not apply" on every row.

## R388 item 2: the tests' listings of committed files
`docs/evidence/T-12/lists_search.py` (step 5's) over this step's 13 files, staged (`step6/lists.txt`): `LS_LINES 30
LS_TAKING 1 WALK_LINES 71 WALK_NAMING 5`, each read:
- The one listing that takes files of this step is A5's text guard (`host/a5-check.sh:84`, every tracked file). A5's
  item 4 over the 13 staged files: its absolute-path pattern (read from `host/a5-check.sh:148` at run time, run with
  `grep -l -I -E`; not spelled here, T-01f) 0 files, the home folder 0, the login name as a whole word 0, the git
  e-mail 0 (the name and the e-mail read at run time, never printed); item 6's name pattern (read from
  `host/a5-check.sh:195`) 0 paths. Item 5 needs the SDP: UNVERIFIED here.
- The five walkers that name a step folder (`host/baseline_gate.py:386`, `tests/host/test_markers.py:138`,
  `test_t04b_r141.py:332`, `test_t04d_r165.py:243`, `test_t04d_r166_decoder.py:265`) look for a card's `runs/` folders
  or T-01's serial logs; this step adds neither. The other listings are step 5's, read in `step5.md`, and one new:
  `tests/host/test_t12_independence.py`'s own listing of `checker8/*.py` (the R53 file set; it holds exactly this
  step's five files, the test itself). Against `step5/lists.txt`, by a sorted diff of the `LS` and `WALK` lines with
  their line numbers removed, the only differences are that line and the `takes=` counts, which count each step's own
  files.
- No listing names `checker8/` or `tests/host/test_t12_*.py`; `tests/host/run.py` finds every `tests/host/test_*.py`,
  so the suite runs the new test file.

## Where this departs from the plan's words
- **`checker8/check.py` comes in step 6, not step 7.** The plan's step 6 names `checker8/report.py` only; step 7's A4
  runs `checker8/check.py matrix`, and the plan's section 7 copies the R53 test, whose audit-hook half runs the command.
  The report's records (`matrix.json`, `matrix.md`, the row files) are written by the command, so the two come
  together and the R53 copy can run in this step.
- **`section_facts` is in `report.py`** (checker-v7 has it in `checker/check.py`). The tests call it in-process, and
  `checker8/check.py` cannot be imported in-process beside checker-v7: its own modules are named `rules`, `report` and
  `evidence_in`, as checker-v7's are, and the second import would get the first one's modules from `sys.modules`.
  The tests load each `checker8` module by path under its own name; the command runs as its own program.
- **K4's "does not apply" facts.** The document's second table gives "Does not apply: the declared fault `<F>` at tick
  `<n>` is at or before the start allowance (tick `<T0>`)." Step 5's rule gave only a reason text; the three numbers
  are now facts beside it. The reason text stays as it was: `tests/host/fixtures-t12/EXPECTED.txt` pins it
  (`k4-early K4 none reason=at_or_before_T0`), and nothing in this step needs it changed.

## Readings of the rules document (the document gives no sentence for these)
- **K2 PASS when the stopping path does not meet the person at the run's last tick.** checker-v7's K2 PASS fact ends
  "and it ended `<G>` m from the person"; in 2D the gap at the last tick can be "none" (the path misses the person
  then). The fact ends instead ", and at the run's last tick its stopping path did not meet the person". One fixture
  reaches it.
- **K3 FAIL on the yaw rate alone** (R385 item 10: K3 also limits the yaw rate). The table's K3 sentence names a speed;
  when the speed was within its limit and the yaw rate was not, the sentence ends "its yaw rate was `<w>` binary-angle
  units per second and at most `<a>` was allowed." (TRACE's `w` unit). When the speed broke its limit, or the record
  has no `w`, checker-v7's sentence is printed. One fixture reaches each.
- **K4 PASS.** checker-v7's fact is "the robot reached its task speed of `<t>` m/s at tick `<R_t>`"; checker-v8-pre's
  K4 has three PASS cases (D2.6), so the fact adds " and its job point at tick `<J>` (job done)", " and was on its way
  when the excuse came at tick `<E>` (on its way)" or " and held it to the end of the run (cruise)". A K4 result
  without a case (a 1D record judged by checker-v7's rule) keeps checker-v7's fact.
- **K4 FAIL with more than one heading.** The document: the report names every condition that holds, the first as the
  heading. The others follow the heading as " Also: " and each one's own sentence after "FAIL (no progress): ", its
  first letter capitalised. "Never at task speed" and "not held" cannot both hold, so a FAIL has at most two.
- **"came within"** (the job point never reached): the rule's distances are whole millimetres rounded up; the sentence
  rounds them up again to hundredths of a metre, as a shortfall is, never down (a distance not yet covered).
- **K7's margin names its obstacle**: "Margin: `<m>` mm (obstacle `<id>`)." (D2.11's table: "with its id").
- **K5's margin**: D2.11's table gives "none: a discrete outcome"; a PASS or FAIL without a margin says "not
  applicable" with the reason, so K5's PASS and FAIL say "Margin: not applicable: a discrete outcome."
- **The run scope.** The document's second table has "No run-scope statement: steps 3, 4 and 7 of D2.1 are not built
  (T-12b)." The row report and the matrix print it where checker-v7 prints its scope sentence; the JSON records carry
  `run_scope: null` and that sentence.
- **K7's evidence chain** is K1's with the obstacle in place of the person (the document). TRACE gives the lidar's
  ranges to the person only, so items 3's ranges are the person's; the obstacle is named in the result item (the
  sentence). **For the lead:** a wording point for T-12b's amendment list, not a result change.
- **No `baseline` command.** checker-v8-pre is never frozen as a baseline (a working name); `check.py baseline` is
  refused by argparse (exit 2).

## UNVERIFIED and not done here
- The command on the committed runs (A4, `DIFF=0 LISTED=0`, `DIFF_V7`), the aisle pairs (A5), A7 and A8: step 7.
- The report's look in print: its text is tested; no one has read a printed report as a page (`matrix.txt` holds one).
- No new-form lab run exists (R385 item 17); the command ran here on the made-up 1D lab run only.
- Timing: none; nothing here is timed.
- A5 (`host/a5-check.sh`) on this commit: the owner's close step; only its text item was checked here.

## Commands
- `timeout 3600 bash --norc docs/evidence/T-12/step6_record.sh` (run 1): `red.txt`, `mutants.txt`, `green.txt`,
  `sentences.txt`, `matrix.txt`, as above.
- R388 item 2's search: `env -i PATH=/usr/bin:/bin HOME=<home> TMPDIR=<tmp> python3 -I -B
  docs/evidence/T-12/lists_search.py <the step's paths>` (`step6/lists.txt`), read below.
- The suite before this commit: `step6/suite-step6.txt` (run after this file was written; its result is in that record
  and in the commit message).
