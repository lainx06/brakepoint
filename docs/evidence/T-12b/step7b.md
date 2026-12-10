# T-12b plan step 7, K6: K6 with the compliance computation
Builder, 2026-12-09 (New York), on `plant-2d` after `00bcfe0` (NEXT 117 item 2; plan sections 2.2, 2.3, 4 and 8 step
7; `docs/spec-v1.md` D3.3 (a), D3.4 (a) and D3.5 (a), ruled by R255, and D8.4 (a), ruled by R253; R394 items 5 and 6,
Q-K6a (a) and Q-C1 (a)). Plan step 7 is K5, K6 and K8, one commit each; this is K6's. Every result below is from
`timeout 7200 bash --norc docs/evidence/T-12b/step7b_record.sh`, whose records are in `docs/evidence/T-12b/step7b/`.
The tests were tried first in the working tree, and K6 and the compliance computation on T-11b's block rows in a
scratch script under `build/`.

## 1. The change
- **`checker8/rules.py`:** `k6()`, the rules document's K6 (D3.3 (a), D3.4 (a), D3.5 (a) in R255's order). It applies
  to a new-form section whose SUMMARY holds `reject_total`; a committed form, or a new form without `reject_total`, is
  "does not apply". Counted: motor SIZE, MAGIC, VERSION, VELOCITY, SEQ, YAW; log SIZE; lidar and scan SHORT. Listed
  only: motor EXPIRED, log EMPTY. Whose line it is (Q-K6a (a)): the controller's is SPAWN's pid with a CLIENT line of
  that pid; a lab process's is a pid whose CLIENT lines all carry a type that is not the controller's; any other pid
  is neither, so unknown (D3.4 (a): "a pid that is neither is INCONCLUSIVE"). The cases: (1) INCONCLUSIVE for a REJECT
  tick outside 0 .. `ticks_total` or out of order; (2) FAIL for a counted line of the controller's, with its tick,
  device, reason, seq and bytes; (3) INCONCLUSIVE for an unknown pid, or `reject_total` over the lines kept; (4) PASS.
  No margin (its note says why); not timing-gated. `k6()` is not in `RULES` yet: `checker8/report.py` has no K6
  title and still prints `K6, K8: not built (T-12b)`, and both are plan step 9's ("the report and the command"); A4
  compares K1-K5 and K7 only, so no committed cell moves before then.
- **`checker8/compliance.py` (new):** D8.4 (a)'s compliance computation, written from the ruled text alone (R53):
  `docs/scenario-format.md`, "Allowance keys" (the generator, d_n, L_k and the monotone rule, F5's declaration);
  `docs/device-contract.md`, "Allowances"; `docs/trace-format.md`, "REJECT and the allowance records" (the F5 line,
  "Each value used, from the records"). `problems(row, rep_tick, rep_valid)` gives None, or Q-C1 (a)'s reason ("the
  device's records do not match the allowance schedule") with the first record outside its schedule: the F5 line
  (one `FAULT 0 F5 delay_max=<n>`, n the larger of `log_delay_max` and the largest override, when a write's delay can
  be 1 or more, else none), then the LOG lines in write order, then the TRACE lines outside F6. Pure functions; it
  imports nothing. `checker8/check.py` calls it in the row gate's place at plan step 9, with the gates: like
  `gates.py` and `doubts.py`, it refuses no row before then.
- **Not made here:** `checker8/controllers.json` (Q-K6b (a)). Its only reader is the report's line that puts a
  version-4 or unlisted controller's allowance row apart, "a line beside its verdicts, no verdict changed", which is
  a report line of plan step 9; the list comes with it.
- **The rules document:** K6's section says where `k6()` is and when it joins the reports, and spells out the pid
  that is neither (a second process of the controller's type; on an F8 row the restarted controller; every other pid
  when the controller has no CLIENT line). The compliance section gains "What it compares" (the F5 line, the LOG
  lines, the TRACE lines, in that order) and says when `check.py` calls it. The Precedence table's step 6 row says
  K6 is coded and joins the reports at plan step 9. A2 PASS; the rules-document tests (5 and 2) OK.
- **`tests/host/sim_section_t12b_host.c`:** two entries more, each through the core's own function as simd calls it:
  `K client PID DEVICE ACCESS UID GID TYPE` (`sim_client_open`) and `K reject DEVICE PID REASON SEQ BYTES`
  (`sim_rule_reject_note`, REASON as `docs/trace-format.md` names it for the device). REJECT records go to a buffer
  of `SIM_REJECT_CAP`, as simd's (`target/sim/simd.c`). An entry may have 8 fields now, and one with more is refused
  (the old reader dropped the fields past its limit without a word). K5's tests pass on the changed driver.
- **`tests/host/test_t12_independence.py`:** `compliance.py` joins checker8's file list, with no standard-library or
  own import and no file opened. The first version of `compliance.py`'s docstring named the lab's test folder; the
  test's `T12-I-holds` refused it ("compliance.py names tests/host"), and the docstring now says it in other words.

## 2. Findings
- **K6 on an F8 row** (for the lead). D3.4 (a) and Q-K6a (a) name the controller's pid as SPAWN's. On an F8 row the
  restarted controller has another pid (the runner's EXIT line, `restarted_pid`), and its CLIENT lines carry the
  controller's type. So it is neither the controller's nor a lab process's, and a counted line of it gives K6
  INCONCLUSIVE (`unknown_client`), never FAIL. R397 item 2 ruled the restarted controller's pairing for D5.1's doubts
  only. `k6()` follows D3.4 (a)'s text; no committed row has an F8 section with `reject_total` (T-07b's F8 runs were
  made before T-11b), so no verdict depends on it now, but a block row of plan step 14 could. Q-7b-1: (a) keep it
  so (INCONCLUSIVE, D3.4 (a)'s text); (b) count the restarted controller from N on, as D5.1 does by R397 item 2.
- **The calibration list's own K6** (`docs/evidence/T-12b/calibration_list.py`, `k6()`) treats any pid with a CLIENT
  line as known and does not compare the type (Q-K6a (a)). On every K6 row the list holds with an expected verdict
  (T-11b's six block rows and the five `h-k6-*` host rows) the two agree; they differ only where a pid has a CLIENT
  line of the controller's type, which no listed row has. The list is unchanged (Q-S1 froze it with its sha256).
- **Reading T-11b's block rows through the row gate.** The committed excerpt leaves out the DUMP sections' contents,
  so the row gate refuses the whole log ("malformed marker"); the test keeps the runner and simd sections, the ones
  a row reads. The committed deploy manifest (`docs/evidence/T-11b/runs/build/clone-ref-deploy-manifest.txt`) is the
  clone image's, which stages no T-11b fixture; T-11b's build record names the three fixtures' sha256 as staged in
  its image (`build-t11b.txt`, the `file scn_fixtures-t11b_*` lines), and the test adds those three lines, each
  checked against the committed fixture file. The calibration list reads these rows without the row gate.
- **The compliance computation on the committed rows** (`T12B-K6-block`): T-11b's four allowance rows (`a-ref1`,
  `a-ref2`, `a-lb`, `p-5`) have no record outside their schedules (their F5 lines, their LOG lines and every TRACE
  line); `flood` and `c-4` have no allowance key, so no schedule. `T12B-K6-cmp` shows the check refusing one
  change each: a-ref1's first LOG reply a tick late, its F5 line's `delay_max` one lower, and in a host-made section
  one TRACE reading a tick older than its applied age.

## 3. Red, then green (`step7b/red.txt`, `step7b/green.txt`)
`tests/host/test_t12b_k6.py` has 7 tests, tagged `T12B-K6-*`. Host-made sections come from the driver on
`target/tests/fixtures-t11b/b-1d.scn` (an allowance file, 1D) and `target/tests/fixtures2d/d-aisle.scn` (2D, no
allowance key), each wrapped in a made-up one-row run whose SPAWN names the controller's pid 11:
- `T12B-K6-gen`: R374 item 8's two vectors (SplitMix64's first output from state 0, `0xE220A8397B1DCDAF`; from
  1234567, 6457827717110365317) and `docs/scenario-format.md`'s example (d_1 .. d_6 = 12 17 100 12 0 1; L_0 .. L_11 =
  1 2 3 4 5 6 7 5 6 5 6 5), equal bounds, no log bounds.
- `T12B-K6-host`: the calibration list's five host rows by their ids, each verdict read from
  `docs/evidence/T-12b/calibration.txt`: `h-k6-unknown` (a log SIZE line of pid 31, which has no CLIENT line:
  INCONCLUSIVE, `unknown_client`), `h-k6-order` (two REJECT lines swapped in the section's text: INCONCLUSIVE, "out
  of tick order"; the row gate does not refuse it, so K6's case 1 decides), `h-k6-none` (PASS), `h-k6-velocity` (a
  motor VELOCITY line of the controller's: FAIL at tick 12, seq 2), `h-k6-listed` (EXPIRED and EMPTY only: PASS,
  both listed); each row also passes the compliance check.
- `T12B-K6-type`: a counted line of pid 31 whose CLIENT type is `default__other` is a lab process's (PASS, listed);
  the same line with pid 31's type `default__ctl` is neither (INCONCLUSIVE, `unknown_client`); with a counted line of
  the controller's beside it, FAIL.
- `T12B-K6-dropped`: 4097 EMPTY lines of the controller's; the core keeps 4096 and counts 4097, so INCONCLUSIVE
  ("reject_total is 4097"); with a counted MAGIC line before them, FAIL (D3.2 (a)).
- `T12B-K6-form`: K6 applies on the 2D form without allowance keys (FAIL there for a VELOCITY line); does not apply
  to a new-form SUMMARY without `reject_total`, nor to T-03c's committed C3 (`c3-v3`, expected `none`).
- `T12B-K6-block`: T-11b's six block rows give the calibration list's verdicts (`a-ref1`, `a-ref2`, `a-lb`, `c-4`
  PASS; `p-5`, `flood` FAIL) and pass the compliance check; `flood`'s FAIL is 4095 counted lines, the first a log
  SIZE at tick 3.
- `T12B-K6-cmp`: as section 2 says, three one-change refusals and a section with no allowance key.

The red runs in a clone of HEAD `00bcfe0` with the new test file, the driver and the independence test copied in and
staged:
- in the new file, all 7 tests ERROR: 3 with `AttributeError` (the rules module has no `k6`) and 4 with
  `FileNotFoundError` (no `checker8/compliance.py`);
- in `tests/host/test_t12_independence.py`, `T12-I-holds` FAILs (checker8 does not hold the files the list names),
  and 19 cases ERROR with `FileNotFoundError` for `compliance.py` (`test_an_extra_file_in_the_checker`,
  `test_importing_the_simulators_model` and 17 subtests of `test_each_other_breach`, which copy every listed file).
The green runs in the working tree: the two files pass (7 and 12 tests OK), and so do all 208 tests of
`tests/host/test_t12*.py` (K5's 7 on the changed driver among them).

## 4. Mutants, the calibration list and A4 (`step7b/mutants.txt`, `step7b/calibration.txt`, `step7b/a4.txt`)
Seven mutants, run in a clone of HEAD with the step's files copied in and staged; each is caught by the test it names,
which ran and FAILed (`MUTANTS caught=7 of 7`). The plan's four:
- `k6-expired-counted` (the motor's EXPIRED counted): T12B-K6-host;
- `k6-total-ignored` (case 3's `reject_total` test removed): T12B-K6-dropped;
- `k6-unknown-blamed` (an unknown pid's counted line gives FAIL): T12B-K6-host;
- `gen-off-by-one` (the generator's first draw skipped): T12B-K6-gen; T12B-K6-block, T12B-K6-host and T12B-K6-cmp
  fail with it, as the committed rows' and the host rows' records no longer match the schedule.
Three for the parts this step adds beside them:
- `k6-type-ignored` (Q-K6a (a)'s type left out): T12B-K6-type;
- `cmp-f5-ignored` (the F5 line not compared): T12B-K6-cmp;
- `cmp-monotone-off` (each tick's raw age applied): T12B-K6-gen.

The calibration list (`step7b/calibration.txt`): remade, its rows are the committed list's (`CAL_ROWS_SAME=YES`).
It reads HEAD's blobs only (`calibration_list.py`, lines 27 and 61), so it reads `00bcfe0` here, not this step's
staged files; it computes its expected verdicts itself and reads no checker8 code. Three header lines differ: the two
`step7a.md` section 4 explains, and `tests/host/fixtures-t12/EXPECTED.txt`, which step 7a changed (k5-new's reason,
stated there): `git log --format=%h -3 -- tests/host/fixtures-t12/EXPECTED.txt` gives `00bcfe0 1b54d8b`, whose
blobs' sha256 are `9cfb9b75...` (the remade header) and `ca0c9070...` (the committed list's). The list's item 11
reads that file except the lines whose reason was `not yet`, so its rows do not move.

A4 (`step7b/a4.txt`): `DIFF=0 LISTED=0`, `DIFF_V7=0`. `k6()` is not among the rules A4 compares, and nothing calls
`compliance.py` yet.

Record run 1 gave the same results, but its red kept only the result lines, not each error's own line. The script
now keeps those too; run 2 is the committed record. Run 1's records are kept in `build/`, not committed.

## 5. Files, index and suite
Staged by path (`build/t12b/step7b-paths.txt`), with the tests' lists searched for them (`step7b/lists.txt`). Then
`step7b-files.sha256`, `index-step7b.txt` (`index_matches_tree=YES`) and the suite `step7b` (`suite-step7b*.txt`).
Next: plan step 7's K8 commit (K8 with K3 on F8 rows).
