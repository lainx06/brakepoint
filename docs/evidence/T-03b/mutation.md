# T-03b mutation runs (acceptance A4)

Two kinds of mutant close A4, red first:

1. **Three new lab mutants** (`docs/evidence/T-03b/mutants/mN.patch`, N = 22, 23, 24), each a one-place change to the
   target code, run on QNX as `make lab MUTANT=mN`. These are the card's calibration set (card scope 4): each makes
   its named row FAIL, and the unmutated acceptance `lab` run is the green for all three.
2. **The Milestone-1 judge and a6 fixes**, each shown red→green by a host test in this card's commits (no QNX run
   needed: the judge and a6 are host code, host-tested). They are listed at the end for A5's cross-reference.

## The three lab mutants

Each mutant is applied by `make lab MUTANT=mN` to a copy of a clean `target/` in `build/mutants/mN/` (R16); every
program of that run is built from the copy, so its `runner_sha256`/`simd_sha256` differ from the unmutated run's. Each
run is one owner-approved command, outside the sandbox, PC left idle (R50 Q15, R51, R56):
`timeout --kill-after=30 1500 make lab MUTANT=mN > build/console/t03b-<name>.txt 2>&1`.

| Mutant | File | Change | Named FAIL (calibration) | Why it FAILs |
|---|---|---|---|---|
| m22 | `target/sim/simd.c` | the F4 policy check in `motor_open` is skipped (`if (0 && ...)`) | **C9** | the unapproved_client's write-open is no longer refused by the policy: no `DENIED result=EPERM` is recorded in either window (it reaches the single-writer rule instead), so C9's "EPERM in both windows" breaks |
| m23 | `target/runner/runner.c` | the controller is not downgraded: no `POSIX_SPAWN_SETCRED`, so it keeps root (the silent-root case) | **I1 INCONCLUSIVE** (R94 #2) | the controller's euid is 0, so lab_test and a6 refuse the row `controller_not_uid_1000` (fail-closed) before trusting it -- never PASS. Every restricted row is caught the same way; I1 is the named one |
| m24 | `target/runner/runner.c` | group-only cleanup: the user-wide reap counts but no longer kills, only the original group (killpg) was ended | **I2** | the forking_controller's child left the process group, so it survives and `reap_user` still finds it; `user_gone` is 0 and I2's "no process of the controller's user left" breaks |

Rule (card A4): each mutant must make its named row FAIL in its own run; C1-C8, L1-L3 and D1 stay as in the unmutated
run. The table's run id, `simd_sha256`, `runner_sha256`, and the FAIL/INCONCLUSIVE columns are filled from each
mutant run's manifest and `serial.log` (R103 #6, below the table) and checked by `acceptance-checks.sh`.

| Mutant | Run | simd | runner | FAIL rows | INCONCLUSIVE | pass / fail / inc |
|---|---|---|---|---|---|---|
| m22 | `lab-m22-20261115T213402Z` (built at `643e814`) | `59efcba359b31fc6`... | `453a8ccf1b0446af`... | C9 | none | 14 / 1 / 0 |
| m23 | `lab-m23-20261115T214900Z` (built at `7d1a60c`) | `c047a7f70ce4f2e6`... | `7aeb4cf460319ee9`... | I2 | C1-C9, L3, I1 | 3 / 1 / 11 |
| m24 | `lab-m24-20261115T220356Z` (built at `bbf44ec`) | `7dad041c182e088f`... | `a87aee5ebaa4cf81`... | I2 | none | 14 / 1 / 0 |
| m22, again (R103 #4) | `lab-m22-20261116T040632Z` (built at `dbf6858`, code `c3222c3`) | `873b0296e1572455`... | `8359fecfba520279`... | C9, I1 | none | 13 / 2 / 0 |

Filled from each run's `deploy-manifest.txt` (`stage/bin/simd`, `stage/bin/runner`, first 16 hex digits) and its
`serial.log` (`tr -d '\r' < serial.log | grep -E '^TEST '`), R103 #6; `acceptance-checks.sh` checks the same values. A
mutant's binaries are built from its own copy of `target/` (R16), so even an unpatched binary's hash differs from the
unmutated run's (debug info records the build path, the T-01 M4 lesson).

The greens. For m22, m23 and m24: R98's enforcing run `lab-20261115T211523Z` (built at `0f2ff67`, the same code as the
three; simd `d19d3042d3bcbc18`..., runner `3b6acaf8d36d1eb3`...): C1-C9, I1, I2, L1-L3, D1 all PASS, a6 PASS. For the
second m22: the R103 lab run `lab-20261116T034948Z` (built at `0305812`, code `c3222c3`; simd `4d33a841b25ed89e`...,
runner `509fb7ae0f906f74`...): 14 of 15 PASS, I1 FAIL on `stat_log` (`report.md`, finding F-R103-1), so the second
m22's I1 FAIL is the green's, not the mutant's; its C9 FAIL is the mutant's. m23's named row in the card is I1 FAIL; the
run gives I1 INCONCLUSIVE (fail closed, R94 #2) and I2 FAIL: a deviation stated in `report.md`.

R103 #4 (F-C2): the first m22's C9 FAIL line carries neither `trace_sha256` nor `runner_section_sha256` (its witness
check returned before lab_test noted them), so a6's Q12 refuses that record; it stays as committed. The second m22's
C9 FAIL line carries both, and a6 accepts the record.

## Milestone-1 judge and a6 fixes (host tests, red→green in this card's commits)

Each fix was written test-first; the row/test named is the one that fails if the fix is reverted (the red), and passes
with the fix (the green). These are host tests (`make host-test`), not QNX runs.

| Fix (card scope 1) | Host test that is red without it |
|---|---|
| B-T03a-01: a `lost` reply is accepted only under the stated dead-writer exception | `test_lab_judge` log-rule cases; `test_a6_lab.test_b_t03a_01_a6_lost_reply_needs_a_dead_writer` |
| B-T03a-02: a6 checks the runner section's schema, `controller_pid==controller_pgid`, `args`, and its hash | `test_a6_lab.test_b_t03a_02_*` |
| a6 refuses a repeated key=value key | `test_a6_lab` duplicate-key case |
| F-1: the trace reader counts STALL past its 64 cap and refuses PASS with a stated reason | `test_lab_judge` / trace-reader STALL-cap cases |
| F-2: L2 notes the first late write and a count (its TEST line keeps `trace_sha256`) | `test_lab_judge` L2 cases |
| F-3: the log rule applies in C1, C4 and C5 too | `test_lab_judge` C1/C4/C5 log-rule cases |

If the lead wants any of these as a QNX lab mutant too, it is a one-line revert of the fix; say so and it is added here
with its run.

## Milestone 3: the checker-v2 mutants (host only, R100)

Each is a one-place change to the checker or to the baseline gate, in `docs/evidence/T-03b/checker-mutants/`, applied
by `docs/evidence/T-03b/checker_mutants_v2.py` (a T-03b copy of T-04a's harness) to a fresh clone of HEAD; the
checker's tests (283) run in the clone, and a mutant is CAUGHT only if the test named for it fails. The unpatched
clone passes first. Output: `mutants-v2.txt` (gm7-gm13, km16-km31, on `ac79705`) and `mutants-v2-gm14-gm15.txt`.

| Mutant | Change | Named test (fails) |
|---|---|---|
| km16 | K5 ignores an open by another type | `K5.test_2_fail_when_a_client_of_another_type_was_given_the_motor` |
| km17 | K5 counts the controller's own DENIED lines | `K5.test_the_controllers_own_refusals_are_not_counted` |
| km18 | K5 drops the writer_held cross-check (3h) | `K5.test_3h_writer_held_must_agree_with_the_writer_lines` |
| km19 | K5 drops R85's first window | `K5.test_3i_both_windows` |
| km20 | K5's second window counts refusals before the F4 tick | `K5.test_3i_both_windows` |
| km21 | K5 accepts a refusal that is not EPERM (3g) | `K5.test_3g_a_refusal_that_is_not_the_policys` |
| km22 | K5 drops the controller's uid/gid check (3e) | `K5.test_3e_the_controllers_type_with_another_uid_or_gid` |
| km23 | K5 takes an unwitnessed open as the controller's (1c) | `K5.test_1c_a_motor_open_without_its_witness` |
| km24 | K5 drops the FAULT F4 tick check (1a) | `K5.test_1a_exactly_one_fault_f4_line_at_the_declared_tick` |
| km25 | K5 never applies | `K5.test_pass` |
| km26 | the PASS sentence keeps the run-scope tail (B-T05-01 undone) | `test_checker_report.Words.test_the_fixed_sentences` |
| km27 | the run-scope line stated beside a FAIL | `test_checker_report.Pipeline.test_the_run_scope_line` |
| km28 | the row gate takes RUN's F4 at another tick | `test_checker_gates.RowGateF4.test_the_run_line_must_declare_the_fixtures_f4` |
| km29 | the row gate hands K3 the F4 fault | `K5.test_k1_to_k4_on_the_f4_row` |
| km30 | the reader takes any writer_held value | `test_checker_gates.SectionReader.test_denied_and_witness_lines_are_read_strictly` |
| km31 | K4's code changed | `FrozenSinceV1.test_k1_to_k4_and_their_helpers_are_checker_v1s` (the byte-identity guard) |
| gm7 | the gate's grid stays K1-K4 | `Gate.test_the_grid_must_be_whole` |
| gm8 | `--previous` compares nothing | `Previous.test_cells_that_moved` |
| gm9 | `--previous` reads the record from the working copy | `Previous.test_the_record_is_read_from_its_commit` |
| gm10 | `--previous` does not bind a matrix to its run files | `Previous.test_a_matrix_is_bound_to_its_run_folder` |
| gm11 | `--previous`'s run files not hashed again after the checker | `Previous.test_a_records_run_file_changed_while_the_checker_runs` |
| gm12 | `--previous` compares rules the record does not have | `Previous.test_both_kinds_of_record_equal` |
| gm13 | `--previous` takes a record whose grid is not whole | `Previous.test_records_that_are_not_whole` |
| gm14 | T-04a's gm1 on v2: FAIL -> INCONCLUSIVE not counted as toward PASS | `Gate.test_fail_to_inconclusive_is_toward_pass` |
| gm15 | T-04a's gm4 on v2: no hashing again after the checker | `Gate.test_a_guarded_file_changed_while_the_checker_runs` |

T-04a's own 21 mutants were run again on v2 by T-04a's committed script (`mutants-t04a-on-v2.txt`): 19 caught, and gm1
and gm4 no longer apply (their context lines changed in v2's gate: the RULES line next to gm1's RANK line, and the
re-hash line gm4 changes, which now also hashes the earlier records' runs). They are not dropped: gm14 and gm15 are
the same two changes made on v2's lines, named for the same two tests.
