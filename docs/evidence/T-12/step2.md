# T-12 step 2: the readers of checker-v8-pre (NEXT 108 item 2; R385 item 1; plan section 8 step 2)
Card `docs/tasks/T-12.md` with R384 and R385; NEXT 108 is `next-108.txt` (committed in step 1). Builder: Opus 5.5 /
xhigh, the session that wrote the plan and step 1. Compactions: 4, all automatic, at 00:56Z, 01:44Z, 02:10Z and
02:42Z on 2026-12-08 (`python3 -I -B docs/evidence/T-16/compactions.py <session>`, counted from the transcript). A
correction to `step1.md`, which says one, before the plan: by step 1's commit there had been three (the third during
step 1's suite); the fourth came during this step, before its tests were written, and the facts here were re-read from
the files after it (R339).

## What this step adds
- `checker8/evidence_in.py` (new): the checker's own reader. On the committed 1D forms it is checker-v7's reader
  (`checker/evidence_in.py`, unchanged beside it): the same numbers, the same refusals, word for word (the facts and the
  first two tests below). It reads the T-07 form, the 2D form and the allowance form (`docs/checker-rules-v8.md`,
  "Section forms"; `docs/trace-format.md`), refuses a mixed section and a 2D section in a committed form by name, and
  refuses a 2D section without the full scan's records as missing evidence (R362 item 6, R363). Its fixture reader
  reads contract-5 files itself (R383, R384 item 7) and refuses each rule of `docs/scenario-format.md` with the
  simulator's reason word. Its row gate adds the refusals of the rules document's row-gate list ("In checker-v8-pre
  the row gate also refuses"): the runner's EXIT `restarted_pid=overflow` (R352 E1, R366 item 8, T11-02), a CONTACT
  pose that is not its tick's TRACE pose, a CLIENT `device=scan` outside 2D, REJECT lines out of their form or above
  `reject_total`, and the goal too near the start for K4's case 2 (R385 item 8).
- `host/evidence8.py` (new): `host/evidence.py`'s parser with the new kinds (LAUNCH, CYCLE, REJECT) owned by simd
  sections, F8 kept in the accept log (`docs/trace-format.md:142`), `section_form` (the form of a section, or the mix
  that it is), F-S1-1 (check-run compares each TEST line's section hash with the printed sections) and F-S1-2 (a line
  kind the parser rules do not list, inside a simd section, marks the section).
- `host/a6_forms8.py` (new): a6's rules 8 and 10 by form. On a committed-form section each of the three functions is
  a6's own (a private copy that nothing changes); on the new forms they check the documented forms (LAUNCH, CYCLE
  right after its TRACE, the 2D TRACE width, FAULT F5 `delay_max`, F6, F7 and F8, REJECT, SUMMARY with or without
  `reject_total`) and recompute SUMMARY's `max_lateness_ns` and `contact` with the CONTACT lines. `gate()` is a
  private copy of `host/a6_check.py` with these and `host/evidence8.py`. Rule 9's driver by form is step 3's.
- `tests/host/test_t12_readers.py` (new): A3's 20 tests (below).
- `docs/evidence/T-12/step2_record.sh`, `step2_facts.py`, `step2_cover.py` and their records in `step2/`.

## Commands and results
- `timeout 1800 bash --norc docs/evidence/T-12/step2_record.sh` (records `step2/red.txt`, `step2/green.txt`,
  `step2/facts.txt`, `step2/cover.txt`):
  - red, on a clone of HEAD (c27dfbf) with today's readers in the new readers' places (three stand-ins that load
    `checker/evidence_in.py`, `host/evidence.py` and `host/a6_check.py`): Ran 20 tests in 13.877s, FAILED
    (failures=13, errors=3) (`exit=1`)
  - green, in the tree: Ran 20 tests in 22.068s, OK (`exit=0`)
- The facts (`step2/facts.txt`, from `step2_facts.py`; the 40 new refusal texts are listed there with their lines):
```
committed serial.log files: 134 (git ls-files 'docs/evidence/*serial.log')
their simd sections: 1016; refused by checker-v7's parse_section: 437, by checker8's: 437
their TEST lines' trace_sha256 and runner_section_sha256 fields: 871
committed lab and matrix run folders: 48; rows: 477; refused by checker-v7's row gate: 82, by checker8's: 82
committed excerpt files: 15; their simd sections by checker8's form: 2d=11 t07=63; refused by checker8: 0; read by checker-v7: 0
refusal texts in checker8/evidence_in.py not in checker/evidence_in.py: 40
exit=0
```
- The coverage of the reader's refusals and of the host files' problem lines by A3's tests (`step2/cover.txt`, from
  `step2_cover.py`; it lists the 33 calls not reached):
```
tests run: 20; failures: 0; errors: 0
Refused calls in checker8/evidence_in.py: 79; reached by the tests: 46; not reached: 33
not reached and new in checker8 (no test shows them failing): 0
host/a6_forms8.py: problem lines 29; reached by the tests: 29; not reached: 0
host/evidence8.py: problem lines 4; reached by the tests: 3; not reached: 1
not reached host/evidence8.py:101 out.append((name, sum(1 for l in lines if l.startswith("TRACE ")), sha_text(plant_text(lines)),
exit=0
```
  The 33 Refused calls not reached all carry checker-v7's own texts. The one host line not reached,
  `host/evidence8.py:101`, appends a row of the `trace-hashes` command's output, not a problem text (the scan
  matches every `.append(`).
- The suite before this commit: `step2/suite-step2.txt` (run after this file was written; its result is in that
  record and in the commit message).

## A3's tests, and each one's reason on today's readers (`step2/red.txt`)
| class | test | on today's readers | reason (first 140 characters) |
|---|---|---|---|
| CheckerReaderCommittedForms | `test_every_committed_lab_row_passes_the_row_gate_as_under_checker_v7` | ok | passes by construction (compares the new reader with today's) |
| CheckerReaderCommittedForms | `test_every_committed_section_reads_as_checker_v7_reads_it` | ok | passes by construction (compares the new reader with today's) |
| CheckerReaderNewForms | `test_every_new_form_section_of_the_committed_excerpts_is_read` | FAIL | AssertionError: T12-A3-v8-excerpts: refused |
| CheckerReaderNewForms | `test_host_made_rows_of_each_new_form_pass_the_row_gate` | FAIL | AssertionError: T12-A3-v8-row t07 contract 4: simd.R: line 2 is not a plant-trace line as documented: 'LAUNCH prefix=/dev/sim contract=4 pla |
| CheckerReaderNewForms | `test_the_allowance_records_are_read` | FAIL | AssertionError: T12-A3-v8-allowance: simd.a-lb: the SCENARIO line does not have the documented keys in the documented order (docs/trace-form |
| CheckerReaderRefusals | `test_a_2d_section_without_the_full_scan_is_missing_evidence` | FAIL | AssertionError: T12-A3-v8-nofull: simd.R: the SCENARIO line does not have the documented keys in the documented order (docs/trace-format.md) |
| CheckerReaderRefusals | `test_mixed_sections_are_refused_by_name` | FAIL | AssertionError: T12-A3-v8-mixed launch 1d: simd.R: the SCENARIO line does not have the documented keys in the documented order (docs/trace-f |
| CheckerReaderRefusals | `test_the_row_gate_refuses_each_new_case_with_its_reason` | FAIL | AssertionError: T12-A3-v8-gate contact pose: simd.R: SCENARIO repeats the key obstacle |
| FixtureReader | `test_each_v5_file_rule_refuses_with_its_word` | FAIL | AssertionError: T12-A3-fixture-rule v5 key in v4: 'fixture line 10: key f8_at_tick is unknown or repeated' |
| FixtureReader | `test_every_committed_fixture_is_read` | FAIL | AssertionError: T12-A3-fixture-committed: ['target/tests/fixtures-t11/d-long.scn: fixture line 11: key contract_version is unknown or repeat |
| LabParser | `test_an_edited_judged_section_is_seen_by_check_run` | ERROR | AttributeError: module 't12_readers_evidence8' has no attribute 'section_hash_problems' |
| LabParser | `test_every_committed_serial_log_parses_as_under_host_evidence` | ERROR | AttributeError: module 't12_readers_evidence8' has no attribute 'section_hash_problems' |
| LabParser | `test_f8_is_in_the_accept_log` | FAIL | AssertionError: T12-A3-e8-f8 |
| LabParser | `test_new_kinds_are_owned_by_simd_sections_and_unknown_kinds_refused` | FAIL | AssertionError: T12-A3-e8-owner: [] |
| LabParser | `test_section_form` | ERROR | AttributeError: module 't12_readers_evidence8' has no attribute 'section_form'. Did you mean: 'section_text'? |
| RunGateForms | `test_each_new_form_fault_is_found` | FAIL | AssertionError: T12-A3-a6-fault mixed: ["simd.c: 3002 line(s) that are not plant-trace lines, first 'LAUNCH prefix=/dev/sim contract=5 plant |
| RunGateForms | `test_every_new_form_problem_is_found_once` | FAIL | AssertionError: T12-A3-a6-each launch place: ["simd.c: 3002 line(s) that are not plant-trace lines, first 'CYCLE 0 deadline_ns=1000000000 wa |
| RunGateForms | `test_host_made_new_form_sections_pass_rules_8_and_10` | FAIL | AssertionError: T12-A3-a6-forms a |
| RunGateForms | `test_on_committed_forms_rules_8_and_10_are_a6s_own` | ok | passes by construction (compares the new reader with today's) |
| RunGateForms | `test_the_gate_prints_what_a6_prints_on_the_baselines_run` | ok | passes by construction (compares the new reader with today's) |

The four tests that pass on today's readers compare the new readers with today's on the committed records (checker-v7's
sections and rows, a6's rules 8 and 10, a6's gate on the baseline's run); with today's readers in both places they
pass by construction. On the step's readers they are the "every committed form" half of A3.

## Where the readers go beyond the plan's words (for the lead; each comes with a test, each is stricter)
1. A RUN line with ` prefix=` on a contract-4 run is refused (`checker8/evidence_in.py`, "RUN prefix=... on a
   contract-4 run"): the rules document's form has the prefix "on a contract-5 run" only.
2. The row gate counts CYCLE lines, one per tick (`docs/trace-format.md`: "CYCLE k right after TRACE k").
3. The row gate refuses a RUN `fault=F2` or `F3` on a file that declares F8 (D7.2, as the runner refuses it).
4. REJECT lines in a section whose SUMMARY has no `reject_total` are refused (the T-07 form before T-11b prints no
   REJECT line).
5. `host/a6_forms8.py`'s LAUNCH form needs a prefix that starts with `/`; `host/evidence8.py`'s form check and the
   checker's take any non-blank prefix (every recorded prefix is `/dev/sim`). The gate is the stricter of the two.

## Findings
- **F-S2-a (pre-existing, a6 rule 10; `host/a6_check.py:342`):** `stall_summary_problems` calls
  `format_problems(name, [summary])` on the SUMMARY line alone; `t03a_form([summary])` is False (its first line is not
  SCENARIO), so a T-03a-form SUMMARY (`log=`, `fault=`) fails the T-02 key list and the recompute of
  `max_lateness_ns`, `contact` and the CONTACT lines is skipped without a message on every T-03a, T-03b and T-03c
  section. Measured with `format_problems("simd.x", [<a T-03a SUMMARY line>])` (the T-02 key message) and
  `t03a_form` (False). a6 is guarded (fbc7860; R385 item 1): not changed in T-12. `host/a6_forms8.py` keeps a6's
  own on the committed forms (so the gate prints what a6 prints) and, on the new forms, checks the SUMMARY line's form
  with the whole section, so the recompute runs there.
- Two faults of this step's own tests, found and fixed before the commit: a case that edited `sha256=bad0` was
  refused only because d-aisle.scn's hash happens to start with `bad0` (the case now changes the hash's first digit);
  `edit()` now refuses an edit that changes nothing.
- A fault of this step's record script, found and fixed before the commit: under `env -i` without TMPDIR, in the
  builder's sandbox (where /tmp is read-only), Python's `tempfile` falls back to the current folder; a coverage try
  that was ended by a signal left its folder of two host binaries in the repository root (removed by name). The
  script now gives every child `TMPDIR=build/t12/step2-tmp`, and the records were made again with it.

## Not run, or UNVERIFIED
- No target run, no QEMU (none in this card). The readers are tried on the committed records (serial logs, rows,
  excerpts) and on sections the core prints on the host (`tests/host/sim_section2d_host.c`, `tests/host/sim_host.c`);
  a new-form run folder through `host/a6_forms8.py`'s whole gate is not tried in this step: rule 9 by form is step 3,
  and until then the gate replays with `sim_replay.c` only (UNVERIFIED for the new forms).
- The checker8 copy of `tests/host/test_checker_independence.py` comes with `checker8/check.py` (steps 5 and 6).
- The lab-side readers: T-12b (R385 item 17).
