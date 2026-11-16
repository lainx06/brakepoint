# T-03c stop after milestone 2: for the lead's review

Card `docs/tasks/T-03c.md`, plan `plan.md` (R113-R124; R125-R126 in section 12; R128 in section 13). Milestone 2 is
plan section 9 step 3 with R128: R114, R115 with R125 Q3, the CLIENT line, R128 #1-#7, the qcc compile check. No QNX lab
run, nothing in `tests/baseline/`, no tag, no push.

## What was done (commits, oldest first)
| Commit | What |
|---|---|
| `b680b76` | R128 recorded verbatim in plan.md (section 13) |
| `6d74eed` | Docs first: trace-format.md (the CLIENT line; EXIT's `controller_pgid_seen`, `escaped_pgid`, `escaped_pgid_errno`, `user_probe_rc`, `user_probe_errno`; the forking_controller section; `probe_section_sha256`, `fork_section_sha256`; the deadline armed before the F4 windows), checker-rules.md (the CLIENT form in the row gate; no rule reads it), device-contract.md, docs/isolation.md; 7 doc tests. Its message says "counts in build/console": the suite before it gave `host-test: PASS (1020 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)` (not amended; history is not rewritten) |
| `514e950` | The code and tests of R114, R115 (Q3 a, b), R128 #1-#6 |
| this commit | The records below, the scripts that made them, and this file; and eight comment or doc lines reworded to avoid a word CLAUDE.md forbids ("proven"/"prove"; found by this milestone's banned-word scan; one of them was mine, in docs/isolation.md): `docs/trace-format.md`, `docs/isolation.md`, comments in `runner.c` (2), `lab_test.c`, `simd.c`, `a6_check.py` and a test docstring. Text only: no code line changes, so the records made at `514e950` stand |

Suite before every commit; the last, at `514e950`: `host-test: PASS (1062 tests, 0 skipped)`, `hero-test: PASS (56 tests,
0 skipped)`.

## Ruling by ruling
| Ruling | Change | Where |
|---|---|---|
| R115 | simd records `CLIENT <tick> device= access= pid= uid= gid= type=` on every open its motor, lidar and log handlers grant, when a policy is in force (none in the sim profile). lab_test (`lj_client_check`) and a6 require, in every row the runner started as `ctl_user`, a CLIENT line of the controller's pid with uid 1000, gid 1000, `default__ctl`; the readers, `host/evidence.py` and the checker's row gate (form only) know the line; neither accept-log builder takes it | `sim_core.h`, `simd.c` (`witness_open`), `sim_trace_read.h`, `lab_judge.h`, `lab_test.c`, `a6_check.py`, `evidence_in.py` |
| R125 Q3a | any other client in such a row must be the lab's own (uid 0, type `default`), else INCONCLUSIVE `unknown_client`; a6 refuses the same | `lab_judge.h`, `a6_check.py` |
| R125 Q3b | the escaped child opens the lidar after `setpgid`; row I2 requires its CLIENT witness (pid = EXIT's `escaped_pid`) | `forking_controller.c`, `lab_judge.h`, `a6_check.py` |
| R114 | the runner reads `getpgid(ctl_pid)` right after the spawn and `getpgid(escaped_pid)` before any cleanup signal; I2 is INCONCLUSIVE (`child_not_escaped`) unless both were read and differ; forking_controller checks and prints `setpgid`; lab_test writes the report as the `forking_controller.I2` section, re-made from parsed lines (capacity refused, R120); a6 requires the EXIT keys on every row (`controller_pgid_seen` equal to SPAWN's group), the groups to differ in I2, the section in its form, naming EXIT's `escaped_pid` | `runner.c`, `forking_controller.c`, `lab_judge.h`, `lab_test.c`, `a6_check.py` |
| R128 #1 | `target/include/lab_judge.h` in the gate's REQUIRED list (`trusted()`, the current baseline only; earlier records read by `--previous` are not affected) | `baseline_gate.py` |
| R128 #2 | TEST I1 carries `probe_section_sha256`, and (builder's addition, the same binding, stricter) TEST I2 `fork_section_sha256`; lab_test hashes the bytes it writes (`write_section`); a6 refuses a printed section with another hash | `lab_test.c`, `a6_check.py` |
| R128 #3 | `target/include/lab_f4.h`: `LAB_F4_ATTEMPTS 16`, used by unapproved_client (`ATTEMPTS`) and `lj_judge_c9`, which needs exactly that many policy refusals per window (fewer or more: INCONCLUSIVE) | `lab_f4.h`, `unapproved_client.c`, `lab_judge.h` |
| R128 #4 | the runner's hard deadline is armed before window 0; each launch of unapproved_client polls against it (killed and reaped at the deadline); the wait for the F4 tick checks it; either ends the run as rc 3, `timeout=1` | `runner.c` |
| R128 #5 | missing or repeated lines the row needs give INCONCLUSIVE: `fault_lines` (and then the one line is not judged), `f4_fault_lines`, `F3_lines`, `log_lines` in L1, L2 and L3; a single line with wrong values stays FAIL | `lab_judge.h` |
| R128 #6 | after the cleanup a helper drops to the controller's user and calls `kill(-1, 0)`; EXIT records `user_probe_rc`, `user_probe_errno` (`none`/0 with no dedicated user); judged by no row; a6 checks only their form | `runner.c`, `a6_check.py` |
| R128 #7 | T-03b's red/green records re-checked, below | `t03b_redgreen_recheck.py` |

## Records
- **Red/green (card A1, milestone 2), `redgreen-m2.txt`:** `python3 -I docs/evidence/T-03c/redgreen.py m2 514e950` -> exit
  0, 75 CHECK PASS, 0 CHECK FAIL. Green: `467 tests run, 467 ok` (14 modules). Red: code and docs taken from `b680b76`
  (milestone 1's code), `target/include/lab_f4.h` removed, the tests kept: `51 failed or errored`, exactly the 51 listed,
  each with its reason. By ruling: R114 16, R115 18, R125 Q3a 2, Q3b 2, R128 #1 1, #2 6, #3 2, #4 4, #5 3, #6 4 (a test
  can serve two). What the reds show on the old code: no CLIENT line printed, read or required (the old checker refuses
  every CLIENT line, so a new section would be INCONCLUSIVE in every rule); I2 passes on equal groups; no forking section;
  the gate accepts a baseline that does not guard `lab_judge.h`; 1/1 refusals per window PASS; a missing FAULT line is
  FAIL; no deadline before window 0, no user probe, no section hash. Two reds are on shape rather than on a wrong
  verdict, stated: a CLIENT line added to the committed T-03b run is refused by the old a6 too, but as an unknown line
  (the test asserts the new reason); three T-03b section-place tests fail because `write_section` did not exist.
- **Mutants (card scope 2; R128), `mutants-m2.txt`:** `python3 -I docs/evidence/T-03c/mutants_m2.py` -> exit 0, 38 CHECK
  PASS. Evidence mutants on the complete made-up lab run (a6 accepts it unedited): M114a (the child stayed in the group:
  a6 and the row judge), M114b (forking section removed), M115a (the controller's CLIENT removed: a6, judge), M115b (its
  uid 0: a6, judge), M115c (an unknown client, Q3a: a6, judge), M115d (the escaped child's CLIENT removed, Q3b: a6,
  judge), M117a (window 0's refusal named ctl), M117b (the T-03b form in a new run), M128-2a/b (each section edited
  after it was hashed), M128-5 (C4's FAULT line removed: a6, and the judge INCONCLUSIVE `fault_lines=0_not_1`), M128-6
  (the user probe's keys removed). Code mutants in a throwaway copy, each caught by its host test: M128-1 (REQUIRED
  without lab_judge.h), M128-4 (deadline after window 0), M128-6c (no user probe), M114c (no read of the child's group),
  M114d (setpgid skipped), M115e (lidar handler without a witness), M128-3 (unapproved_client with its own count). K5 is
  not used on the made-up run (its C9 holds the motor from tick 0, so K5 is INCONCLUSIVE on it unedited, 3h); K5's own
  catches are on a real run (`mutants-m1.txt`) and again at the close. M114a, M115a-b and M117a run on the new lab run
  at the close too (plan section 4).
- **a6 on every committed run, `a6-committed-m2.txt`:** `python3 -I docs/evidence/T-03c/a6_on_committed.py b680b76
  514e950` -> exit 0: the same verdict on all 30 committed runs; none newly refused (the milestone-2 rules bind to runs
  made after T-03b).
- **The gate, `gate-trial-m2.txt`:** `docs/evidence/T-03c/gate-trial-m1.sh 514e950` -> exit 0: C1's reproducer red on the
  gate of 7f0e136, green on the gate of `514e950` (with `lab_judge.h` now REQUIRED and guarded by the scratch baseline);
  `32 of 32`, `8 of 8`, `55 of 55` cells equal.
- **Compile checks:** in the sandbox, `compile-check-m2.txt` (`ntox86_64-gcc`, every target program and every mutant
  patch m1-m24; m23 with fuzz 1 as before): PASS, 72 OK. Outside the sandbox, the one approved command, `qcc-check-m2.txt`:
  `. ~/qnx800/qnxsdp-env.sh; docs/evidence/T-03c/qcc-check.sh` -> `qcc check: PASS`, six programs (simd, runner,
  lab_test, forking_controller, unapproved_client, boundary_probe) with `-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra
  -Werror`, from `514e950`, into `build/qcc-check/` only.

## R128 #5: every test and mutant whose expected result moves FAIL -> INCONCLUSIVE
Tests (each still checks its reason text, which is unchanged; the verdict, not asserted there, moves; the new class
`TestR128LineCountsAreEvidence` asserts the verdict for the same inputs):
- `test_lab_judge.TestRowsC.test_c4`: two FAULT F2 lines, `fault_lines=2_not_1`.
- `test_lab_judge.TestRowsL.test_l2`: 4 LOG lines, `log_lines=4_below_100`.
- `test_lab_judge.TestRowsL.test_l3`: no FAULT line, `fault_lines=0_not_1`; two LOG lines, `log_lines=2_not_1`.
- `test_lab_judge.TestRowsL.test_l1`: 33 LOG lines for 34, `log_lines=33_not_34`; no F3 line, `F3_lines=0_not_1`.
Mutants: the only recorded one caught by these checks is T-03a's **m17** ("the FAULT F2/F3 line is not recorded, the
signal is still sent"; `lab-m17-20261113T153600Z`): C4, C5, L3 FAIL `fault_lines=0_not_1` and L1 FAIL `F3_lines=0_not_1`,
TESTS 8 / 4 / 0. Under R128 #5 those four rows are INCONCLUSIVE with the same reasons: 8 / 0 / 4, still caught, never
PASS. Reason: the line is the plant's record that the fault happened; without it the record does not show what
happened. m17 is not re-run (scope 4 names m22-m24). Found by `grep` of every committed lab run's TEST lines for these
four reasons (T-03a and T-03b runs; no other run carries one). m22-m24's restated results (plan section 7) are unchanged
by R128 #5; R128 #3 needs 16 refusals per window, which the T-03b runs carry.

## R128 #7: T-03b's red/green records re-checked with the fixed parser
`t03b-redgreen-recheck.txt`, made by `python3 -I docs/evidence/T-03c/t03b_redgreen_recheck.py` (a throwaway clone of
`514e950`; nothing committed was edited). In the clone, `r103_redgreen.py` and `r104_redgreen.py` had their parser (the
form with the docstring flaw) replaced by the fixed one with its count check; `m3_redgreen.py` and `r101_redgreen.py`
read failures from the `FAIL:`/`ERROR:` header lines split on the `=====` lines, which a docstring line does not
change, so they ran as committed. Each ran once with its record's arguments; their whole outputs are kept in
`t03b-recheck/` (temporary folders masked). **Result: no difference.** Every CHECK line and every verdict line equals
the committed record: r103 33 CHECK lines (`259f100 c3222c3`), r104 15 (`2d3b54a 7495fb3`), m3 165 (`89ac9b3`), r101
16 (`183c142`); in r103 and r104 every module's failure blocks equalled unittest's own totals (else the count check
would have added an ERROR entry and a CHECK would differ). So none of T-03b's red/green records missed a red test.
How the comparison got there, stated: the first full run compared a record's trailing `exit=0` line (added when the
record was saved) with the script's last line; the second compared r101 lines that the record cuts short inside a
scratch commit hash, which its mask missed (whole hashes only). Both were the comparison's faults, not the records';
the final comparison (`--from-saved`, on the outputs the second run kept) masks those hashes and gives every record
the same.

## For the lead
1. **The lab's own clients (Q3a) are assumed to be uid 0, type `default`.** The runner, simd and lab_test run as root
   under the base type (docs/isolation.md); the runner opens the motor, the lidar and the log in its device wait, so
   every restricted row's section will hold its CLIENT lines. If QNX names the runner's type otherwise, every
   restricted row goes INCONCLUSIVE `unknown_client` (fail closed, never PASS). UNVERIFIED until the run.
2. **`getpgid()` on the escaped child by the root runner** is UNVERIFIED on QNX 8.0 (POSIX allows EPERM across sessions;
   the child stays in the runner's session). A failed read makes I2 INCONCLUSIVE, with its errno on EXIT.
3. **`user_probe_rc`**: whether QNX counts the calling helper among the processes `kill(-1)` reaches is UNVERIFIED; the
   run will show the values; no row reads them.
4. `fork_section_sha256` on TEST I2 is a builder's addition beside R128 #2 (the same binding for the other report
   section); stricter, with its test and mutant.
5. Restated for the runs (plan section 7, now with milestone 2): `make lab` 15/0/0 with every restricted row's
   controller witnessed by a CLIENT line, I2's groups different and its child witnessed, C9 16/16 refusals; `make sim`
   21/0/0 (no CLIENT lines: no policy); m22 14/1/0 (C9 FAIL); m23 2/1/12 (I2 FAIL from `user_gone=0`; L2 INCONCLUSIVE by
   R115; in I2 the controller's CLIENT line says uid 0, an INCONCLUSIVE reason under that FAIL, R119); m24 14/1/0 (I2 FAIL `i2_escaped_child_not_gone`).

## UNVERIFIED (not run or not checked)
Everything in this milestone is host-tested only, plus the qcc compile check: no QNX run; no CLIENT line, runner group
read, user probe, deadline or forking section has run on QNX. Items 1-3 above.

## Mistakes this milestone
1. An empty untracked file `INCONCLUSIVE,` appeared in the repository root during the command that appended R128 to
   plan.md (its time matches; the heredoc was quoted and plan.md is complete, so how is not known). Found before the
   code commit by `git status`; it held nothing and was removed.
2. Test-construction slips, each caught by the test's first run: a doc needle with a leading `**` that the doc test's
   comment-star stripping removes; a scripted trace one tick short (incomplete); a duplicated FAULT line without its
   SUMMARY count (the reader refused it first); two red-list reason texts with a scratch commit and a temporary path
   (made run-independent); in the mutant script a K5 control that is INCONCLUSIVE on the made-up C9 (removed, reason
   above) and an a6 reason missing a comma; a code mutant (M114c) whose first form a test could not catch (made a
   removal).
3. `6d74eed`'s message gives no test counts (above).
4. The R128 #7 comparison needed two corrections (a record's trailing `exit=0` line; a cut-off commit hash), each
   found by its own run's output; neither changed what the records say (R128 #7 above).

## Next (after the lead's OK)
The runs of plan section 7, each once, outside the sandbox, SDP sourced, PC idle, each after a committed pre-run record:
`make lab`, `make sim`, m22, m23, m24; then a6, checker-v3's cell comparison with the owner's baseline, the evidence
mutants on the new run; then owner-baseline.md and its rehearsal; then the report.

Model: Opus 5.5 (the card names xhigh; the effort is the owner's setting). No escalation.
The owner's first step: give this file, `redgreen-m2.txt` and `mutants-m2.txt` to the lead.
