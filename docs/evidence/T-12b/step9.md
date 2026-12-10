# T-12b plan step 9: the report and the command, with R399 item 1
Builder, 2026-12-10 (New York), on `plant-2d` after `eae94cb` (NEXT 119 item 2; plan sections 2.7 and 8 step 9;
`docs/spec-v1.md` D2.1 (a), D4.8 (a) and D5.3 (a), ruled by R255; R394 item 5 (Q-K6b (a)); R392 item 3 with R180
(Q-V2 (a)); R231; R399 item 1). Every result below is from `timeout 7200 bash --norc
docs/evidence/T-12b/step9_record.sh`, whose records are in `docs/evidence/T-12b/step9/`. The code and tests were
written and tried in the working tree before the record (no build or run was in progress while it changed).

## 1. The change
- **`checker8/check.py`: D2.1 (a)'s order.** Step 1, the run gate, now with `--ancestry` (the doubts' answer, R394
  item 8) through `evidence_in.run_gate_checked()`; step 2, `gate_row()`: the row gate (`evidence_in.read_row`) and
  the allowance schedule's check (`compliance.problems`, Q-C1 (a)), a refusal making every rule of the row
  INCONCLUSIVE; `judge_row()`: steps 5 and 6 (each rule of `RULES`, now K1-K8), step 3 (`doubts.doubts` and
  `doubts.apply` on the rules' own results), step 4 (`gates.timing_gate`), step 7 (`witness.attribution` on the
  final verdicts; it never changes one). A checker error in a rule makes that rule INCONCLUSIVE; one in steps 3, 4 or
  7 counts as an error (exit 3), and in steps 3 or 4 makes every rule of the row INCONCLUSIVE. Step 8 is the report's.
  Exit status (Q-V2 (a), R180): 3 when the run gate refused a run because a record's sha256 does not match its claim
  (the reports are still written, every rule INCONCLUSIVE), as before 3 on a checker error. The checker's hashed files
  (`CHECKER_FILES`) now include `compliance.py`, `doubts.py`, `gates.py`, `plant.py`, `witness.py` and the two lists.
- **The doubts before the timing gate.** D2.1 (a) orders the doubts (step 3) before the timing gate (step 4), "each
  step only able to withhold what the steps after it would give": a PASS both would withhold is reported withheld by
  the doubt. `doubts.apply()`'s docstring had said "after the timing gate" (plan step 6); it now says step 3 is applied
  to the rules' own results, and the rules document says so (Precedence). The doubts read the timing gate's figures
  only for their entry "simd late", which D5.2 (a) leaves to the gate.
- **`checker8/evidence_in.py`:** `integrity(lines)` reads the run gate's lines (all of them, not only those a reason
  shows) for the three forms in which the gate says a record's sha256 does not match the manifest's claim
  (`INTEGRITY_RES`, each written from the gate's real output in a planted copy, section 3, and the two hashes
  differing); `gate_run()` and `run_gate_checked()` give them beside the reasons and the ancestry answer
  (`gate_lines()`, `run_gate()` and `run_gate_answers()` keep their results); `load_controllers()` reads
  `checker8/controllers.json` strictly; `run_assumptions(run_dir)` reads Requirement 4.A's values `env.txt` does not
  hold, as plan step 4's list names their records: `-smp` and `-icount` from `commands.txt`'s one `qemu: ` line, and
  `ktrace.txt`'s `ktrace_rows=` (row names separated by spaces, as every committed `ktrace.txt` writes them).
- **`checker8/controllers.json` (new):** R394 item 5 (Q-K6b (a)): each controller's declared contract version, frozen
  with the checker. The rules document says every committed controller declares version 4
  (`docs/evidence/S-01/allowances.md:69-74`); the 11 names are those of every committed RUN line, listed from git's tree
  by `docs/evidence/T-12b/step9_controllers.py` (`step9/controllers.txt`: `CONTROLLERS=SAME (11 names)`, from 134
  committed serial logs). `log_client` is among them: RUN lines name it as the controller, though its source is
  `target/tests/log_client.c`.
- **`checker8/gates.py`, R399 item 1:** K8's timing span runs from cycle 1 to the later of `R_regain` and the last
  tick of the span K4 judged from `c` is judged over (`span_end`); without K4 from `c` (no command by `R_regain`),
  1 .. `R_regain`; a missing end withholds K8 ("cannot read this rule's timing span"). `checker8/rules.py`'s
  `k4_span_last_tick()` gives that end from K4's result as the timing gate reads K4's spans (a PASS by its case: the job
  point, the excuse or `ticks_total`; a FAIL: the first tick below task speed when it was not held, else its judged
  span's last tick), and `k8()` records it as `k4_from_c_span_last_tick`.
- **`checker8/rules.py`:** `RULES` holds K1-K8 (K6 and K8 join the reports, as plan step 7 left them for this step);
  `NOT_YET` and `NOT_BUILT` are gone (the plan's section 2.7: "the not yet text go[es]"); K6's facts gain
  `ticks_total` (its PASS sentence names the span).
- **`checker8/report.py`:** K6's and K8's titles and sentences; the run-scope sentence as checker-v7 words it, once
  per row, only when at least one rule applies and every rule that applies is PASS after steps 3 and 4, otherwise
  "No run-scope statement: <rule verdict, ...>." (or "no rule applies"); `NO_SCOPE` is gone; every verdict cell's seven
  doubts in D5.1's order, each "ruled out by <record>" or "open: <record>", and the three stated limits (D5.3 (a));
  a FAIL's open doubts as "How this verdict could be wrong"; the timing gate's withholding sentence as the document
  gives it; the assumption list's Requirement 4.A values (virtual CPUs, `-icount`, the clock, the virtual CPU speed
  UNVERIFIED, kernel tracing for the row, the timing gate's line of D4.8 (a)); the witness's section with its line and
  R53's label; K5's description (R231); the contract line beside K6 on an allowance row (D6.1 (a)).
- **The rules document:** the opening, Verdicts and Precedence say every step is built; the K6, K8, timing gate,
  doubts and witness sections no longer say "until then ... not yet"; the timing gate's span table gives R399 item 1's
  K8 span; the run gate section states the exit 3 and what a one-byte edit can and cannot be caught by (section 3);
  table 2's "Not yet" and "Run scope" rows are gone and a third table, "The sentences T-12b adds", gives each new
  sentence; the assumption list names Requirement 4.A's values and the two lists' hashes.
- **Tests.** `tests/host/test_t12b_pipeline.py` (new, 15 tests; section 4). Changed, each for a stated reason:
  `test_t12_rules.py` (`NO_SCOPE` and the made-up "not yet" result go with the code's texts, plan section 2.7; the
  run scope expected as checker-v7 words it, read from the document's table 1; K6 and K8 sentences read from table
  3; `RULE_NAMES` and the matrix header with K6 and K8); `test_t12_independence.py` (check.py's own imports; the two
  lists as declared reads; the one run gate call with `--ancestry`; the comparisons with checker-v7 compare a cell the
  doubts or the timing gate withheld by the rule's own verdict, which its gate record keeps, and K6 and K8 in a
  refused row's results); `test_t12b_timing.py` (D4.7's verdict tables list K6 and K8, which apply on none of the four
  committed rows).

## 2. Findings
1. **A one-byte edit is caught only where a recorded hash covers the byte** (`step9/probes.txt`, information). No record
   in a run folder holds the committed `serial.log`'s own hash (`serial-raw.sha256` is the raw log's, which is not
   committed), so the run gate refuses a changed `serial.log` only where another check reads the changed byte. Of four
   planted changes in copies of `matrix-reference-20261117T223046Z`: a hex digit of lab_test's dump line, refused
   (`PROBE dump: serial.log byte 1283 0x32 -> 0x30; a6 exit 1`, `INTEGRITY=1`); a byte of `deploy-manifest.txt`, refused
   with two lines (`a6 exit 1`, `INTEGRITY=2`); the letter after `KTRACE ` in `serial.log`, accepted (`PROBE
   ktrace-line: serial.log byte 3702 0x72 -> 0x39; a6 exit 0`: no check reads that line); the middle byte of
   `ktrace/M5.kev`, accepted (`PROBE kev: ktrace/M5.kev byte 2854499 0x08 -> 0x09; a6 exit 0`: the run gate does not
   hash `.kev` files). The calibration row h-byte-edit is therefore made with the dump line's digit, and the rules
   document says what a byte elsewhere is caught by (B-T02-01's stated limit). A check of the `.kev`'s hash against the
   KTRACE line's `kev_sha256` would be a stricter run gate; it is not this step's and is not made.
2. **No A4 at this step.** Plan step 11: "before v8's new parts run on a committed run", `v8b-list.txt` lists every
   committed row whose verdict the spec changes, then `a4_compare.py` runs. `check.py` now runs the doubts, the timing
   gate and the witness, so running A4 here would run them on the 48 committed runs before the list exists. The only
   committed run `check.py` meets at this step is the h-byte-edit copy, which the run gate refuses at step 1, before
   any new step runs; the in-process half of that test runs the rules alone (steps 5 and 6, which earlier steps ran on
   committed rows already).
3. **The calibration row h-byte-edit** ("planned:plan-step-9") is made by `T12B-P-step1`: exit 3 and every cell
   INCONCLUSIVE, as the list expects; the list is not changed (append-only).

## 3. Red, then green (`step9/red.txt`, `step9/green.txt`)
**Red** (`step9/red.txt`): a clone of HEAD `eae94cb` (no `checker8/controllers.json`, no `step9_controllers.py`, no
`step9_probes.py`) with the four test files copied in and staged:
- `test_t12b_pipeline.py`: `Ran 15 tests ... FAILED (failures=2, errors=13)`. The two failures are the step's own
  checks: `T12B-P-step1: exit 0` (HEAD's `check.py` does not exit 3 on the byte edit) and R399 item 1's red,
  `T12B-P-r399: K8 kept its PASS with cycle 550 late` (HEAD's span for K8 is 1 .. `R_regain`). The 13 errors are the new
  functions' absence (`judge_row` 7, `gate_row`, `integrity`, `load_controllers`, `run_assumptions`) and two
  `IndexError`s in `test_contract_line` and `test_k6_and_k8_sentences` (my reading, the record keeping no traceback:
  `doc_table3()`, the first call of both, finds no third table in HEAD's document).
- `test_t12_rules.py`: `Ran 14 tests ... FAILED (failures=1, errors=1)`: `T12-R-report-coverage: no result gives ['Not
  yet']` (the test no longer makes the "not yet" result, and HEAD's document still lists the row) and `KeyError: 'K6'`
  in `test_row_report_and_matrix` (my reading: it asks each fixture's results for every rule of `RULE_NAMES`, K6 among
  them, which HEAD's `RULES` does not give).
- `test_t12_independence.py`: `Ran 12 tests ... FAILED (failures=2)`: the audit (HEAD's run gate call without
  `--ancestry`) and `T12-I-refused-result-gate-C1` (no K6, K8).
- `test_t12b_timing.py`: `Ran 17 tests ... FAILED (failures=4)`: D4.7's four rows (no K6, K8 in HEAD's `RULES`).

**Green** (`step9/green.txt`), the tree: `Ran 15 tests ... OK`, `Ran 14 tests ... OK`, `Ran 12 tests ... OK`, `Ran 17
tests ... OK`; every test file of T-12 and T-12b: `Ran 261 tests ... OK`.

**Record runs.** This record is run 3. Run 1 (kept in `build/t12b/step9/record-run1/`, not committed) found two faults
of the new test, fixed in it before run 2 (no checker file changed): `MUTANTS caught=16 of 18`, `p-no-doubts` and
`p-no-timing` failing their named tests with a `KeyError` on a result's `gate` record instead of an assertion, so no
tag was printed (now read through `gate()`, `{}` when absent); and R399's red an `AttributeError` (the row builder read
the new controller list for the manifest's lines; it now reads only the policy list, which HEAD has), where R399 item 1
asks for a red on the row itself.
Run 2 (kept in `build/t12b/step9/record-run2/`) gave the same results as run 3 (the red's lines differ only in one
temporary folder's name, the times aside; the other five records equal); after it two lines of
`docs/evidence/T-12b/step9_mutants.py` over 120 characters were rewrapped (each a string literal split in two, no
mutant's text changed), and the record names that script's sha256, so it was run again (the T-17 close lesson).

## 4. The cases of `test_t12b_pipeline.py`
- D2.1's S-02 test, one fixture per step, each withholding a PASS that the next step would give: step 1 (the byte
  edit: exit 3 and 40 INCONCLUSIVE cells, the rules alone giving PASSes on the same rows); step 2 (a host allowance row
  whose reading has the wrong age: refused with the compliance reason, where the same row in schedule gives K6 PASS);
  step 3 (an open doubt: K6's PASS withheld naming it, K4's FAIL standing with it listed); step 4 (a late cycle at 300:
  K3, K4 and K8 withheld with the document's sentence, K6 not timing-gated); steps 3 and 4 together (the doubt named);
  step 5 (K6's `reject_total` above its REJECT lines: INCONCLUSIVE by the rule's own input); step 8 (the run scope
  given, and withheld naming each rule).
- R399 item 1: the F8 row of `test_t12b_k8.py` (R_regain 500, 600 ticks, K4 from `c` PASS case 4) with cycle 550 late:
  K8 withheld over span 1 .. 600 while K4's own span ends earlier and keeps its PASS; K4 from `c` FAILing (never at task
  speed, span end 600); no command by `R_regain`: span 1 .. 500.
- The report: K6's and K8's sentences against table 3; the doubt block per verdict cell, the limits, K5's description,
  the run scope and the assumptions; "could be wrong" and the witness's section; the contract line (version 4, not
  listed, version 5, no allowance); `run_assumptions` on the committed run and on made-up records; the integrity
  forms (the gate's three real lines, and equal hashes or a line not of the whole form refused); the controller list
  read strictly.

## 5. Mutants (`step9/mutants.txt`)
`MUTANTS caught=18 of 18`, each by the failure tag it names: D2.1's order (`p-timing-first`, the timing gate before the
doubts; `p-no-doubts`; `p-no-timing`; `p-no-compliance`, the row gate without the schedule's check); Q-V2
(`p-integrity-exit`, exit 0; `p-integrity-search`, a line that only contains a form; `p-integrity-equal`, equal hashes
counted); R399 item 1 (`r399-regain-only`, K8's span `R_regain` alone as at plan step 5; `r399-fail-end`, K4 from
`c`'s FAIL span read from the first tick below task speed whatever its heading); the run scope (`p-scope-fail-only`);
D5.3 (`p-open-doubts-only`, D5.3 (b) in place of (a); `p-limit-missing`); D6.1 (`p-contract-v4-silent`); table 3
(`p-k6-fail-seq`, `p-k8-pass-c`); Requirement 4.A (`p-traced-inverted`, `p-icount-none`); Q-K6b
(`p-controllers-twice`). Plan section 2.7 names no mutant; these were listed in `step9_mutants.py` before the record.

## 6. The calibration list (`step9/calibration.txt`)
Remade at HEAD by its own script: `CAL rows=168 lines=458`, `CAL=PASS`; `CAL_ROWS_SAME=YES (458 lines)`. R398 item 2:
`CAL_INPUTS=MOVED 2 of 68: docs/spec-v1.md tests/host/fixtures-t12/EXPECTED.txt`, both changed by `d3337a3` (step
7c), as `step7c.md` and `step8.md` said; this step stages none of the list's inputs (no INDEX line).

## 7. Files, index and suite Staged by path (`build/t12b/step9-paths-full.txt`, 25 files: the 16 of the change, this
report and `step9/`), with the tests' lists searched for them (`step9/lists.txt`: as at step 8, only
`host/a5-check.sh:76`, A5's scan of every tracked text file, takes them; its kinds now include `.json`, for
`checker8/controllers.json`). Then `step9-files.sha256`, `index-step9.txt` (`index_matches_tree=YES`) and the suite
`step9` (`suite-step9*.txt`).

**Compactions** (`step9/compactions.txt`, `docs/evidence/T-16/compactions.py` on this session's transcript): 3, all
automatic, at 20:01:17Z, 21:16:54Z and 22:01:09Z (transcript lines 1259, 2716 and 4240). Hand-off line: "compaction:
auto at step 8 (before its commit) and twice at step 9".
- The first came 27 seconds after `step8/compactions.txt` was written (`compactions=0`; its file time 20:00:50Z):
  `step8.md`'s "0" was true when it was counted but not at step 8's commit (`eae94cb`, 21:02:09Z).
  Corrected here; `step8.md` is not changed. R339's re-read after it (this NEXT's copy, the card whole, the resume note
  whole) came at 21:02:47Z, after step 8's commit: the suite runs `step8` and `step8b`, record run 3 and the commit came
  between the compaction and the re-read.
- The second came during this step (the rules document's checks). The re-read after it (the same three files, whole)
  came at 22:01:04Z, after record runs 1 and 2 of this step and the test changes between them.
- The third came at 22:01:09Z, 5 seconds after that re-read; the three files' text was among the messages it kept word
  for word (the transcript holds the three reads again after the compaction's line), so they were not read a fourth
  time. The lead may rule otherwise; this is how it went.
- The resume note's clock times written in this session ("~18:10 ET" for record run 1) were wrong by about 90 minutes;
  the times above are the transcript's.

**Next: plan step 10** (R386 item 2 and Requirement 5.A in `host/a6_forms8.py`: the pre-scan, then the recompute on the
committed forms; the rule-9 line-kind tests).
