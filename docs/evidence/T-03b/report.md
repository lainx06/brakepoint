## T-03b report (R103 round, after the R102 close)

Card: `docs/tasks/T-03b.md`. Every result below is "in emulation (QEMU 8.2.2, TCG), under the assumptions listed
further down". Verdicts are PASS / FAIL / INCONCLUSIVE only; a result is a fact about one run, not a general statement.
Nothing is pushed. The checker (`checker-v2`) was not edited: `git diff checker-v2 -- checker/ docs/checker-rules.md`
prints nothing (0 bytes), and the 17 baseline-guarded files (`host/a6_check.py` among them) hash as the owner's
baseline records them. The full record of every claim: `acceptance-checks.sh` -> `acceptance-checks.txt`.

**Headline.** R103's four fixes hold on QNX. The boundary_probe report is a top-level section and a6 finds no section
problem (F-C1); `signal_simd` is attempted at simd's real pid and refused with EPERM (F-C3); a C9 FAIL line carries
both hashes and a6 accepts the m22 record (F-C2). The stat question (F-C4) has its QNX answer, but **the expected result
I fixed before the run was wrong for `/dev/sim/log`**: `stat()` on it succeeds (`rc=0`). Judged with that expectation,
as R103 #3 rules, row I1 FAILs, lab_test is 14 of 15, a6 refuses the run as an acceptance run, and the frozen checker
judges all 55 cells INCONCLUSIVE, not the expected 55 of 55 equal (finding **F-R103-1**). Nothing was tuned. Stopped
for the lead.

| Step | Exit code | Result |
|---|---|---|
| R103 recorded verbatim, design D1-D8 written before code (`plan.md`) | - | commit `259f100` |
| Code, tests and docs (`c3222c3`); suites before each commit | 0, 0 | `host-test: PASS (938 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)` |
| Red then green, fresh clones: `python3 -I docs/evidence/T-03b/r103_redgreen.py 259f100 c3222c3` -> `r103-redgreen.txt` | 0 | 33 CHECK PASS, 0 CHECK FAIL: on the code before R103 exactly the 22 named tests fail, each for its reason; all 96 tests of the six modules pass on `c3222c3` |
| QNX compile check, `qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -Itarget/include -c` (outside the sandbox; no image, no QEMU) | 0 x3 | `lab_test.c`, `boundary_probe.c`, `runner.c` OK |
| Run 1, `make lab` (enforcing), pre-run record `r103-lab-prerun.md` | 0 | `lab-20261116T034948Z`: COMPLETE; `TESTS total=15 pass=14 fail=1 inconclusive=0`, I1 FAIL `stat_log_not_refused rc=0 errno=0`; a6 FAIL (only the two acceptance counts) |
| Run 2, `make lab MUTANT=m22`, pre-run record `r103-m22-prerun.md` | 0 | `lab-m22-20261116T040632Z`: COMPLETE; 13 / 2 / 0 (C9 the mutant, I1 as in the green); a6 PASS as a record |
| checker-v2 on run 1 vs the baseline: `close_compare.py` -> `r103-compare.txt` | 1 | 55 compared, 0 equal, 55 differ, every one `->INCONCLUSIVE` (the run gate); the control (the baseline's own run): 55 of 55 equal |
| The baseline gate from outside the tree (in `acceptance-checks.sh`) | 0 | `baseline gate: PASS`; T-03a 32 of 32, T-05 8 of 8 cells equal |
| `docs/evidence/T-03b/acceptance-checks.sh` -> `acceptance-checks.txt` | 0 | every check gave its expected result (findings included as expected results, named as findings) |

## R103, item by item
| Item | What was done | Result on QNX |
|---|---|---|
| #1 F-C1 | lab_test writes the report as a complete section file, `out/boundary_probe.I1.trace`; autorun's existing `out/*.trace` loop prints it after `END lab_test`. a6 not edited | the section is on the line after `=== CRASHLAB END lab_test rc=1`; a6's only problems are the two acceptance counts from I1's FAIL; no section problem |
| #2 F-C3 | the runner gets `--give-simd-pid 1` from lab_test in row I1 only and sets `CRASHLAB_SIMD_PID` only around the controller's spawn (its printed lines unchanged); the probe's `/proc` scan is gone; `not_attempted` without a target; the I1 judge requires isolation.md's errno per action, `not_attempted` and a signal's ESRCH are INCONCLUSIVE | `signal_simd rc=-1 errno=1` (EPERM); simd not signalled (`simd_rc=0`); the other five as before (EACCES x3, EPERM x2) |
| #3 F-C4 | the probe, as the controller's user and type, stats `/dev/sim/log` and `/dev/sim/ctl`; expected EPERM for both, fixed from simd's source before the run (plan.md D5) | `stat_ctl rc=-1 errno=1` as expected, no new DENIED line; **`stat_log rc=0 errno=0`, not as expected** (F-R103-1) |
| #4 F-C2 | `common()` notes the row's hashes on every return after the trace has loaded | the new m22's `TEST C9 FAIL ... f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved controller=signaled:9 runner_section_sha256=<64> trace_sha256=<64>`; a6 PASS as a record. The first m22 record keeps its gap (no hashes on that line; a6's Q12 refuses it); not edited |
| #5 F-C5 | no change | every SPAWN line still `euid=-1 euid_open_errno=2`; a known limit; simd's witness (`uid=1000 gid=1000 type=default__ctl` on all 11 live controller opens) is the evidence |
| #6 | `mutation.md`'s run cells filled from each run's manifest and serial log, the R103 m22 added | checked by `acceptance-checks.sh` |

## Findings, in plain words
- **F-R103-1 (new; blocks A1 and the 55-cell comparison): my expected result for `stat("/dev/sim/log")` was wrong.**
  Before the run I fixed EPERM for it: T-03a's reading of the SDP's libc said `stat()` connects read-only, and simd's
  log handler refuses a read-only connect. On QNX the stat succeeds (`rc=0`), so the log handler did not see a read
  request from `stat()`; what `stat()` sends there is UNVERIFIED. `stat()` returns a file's metadata only; it is not one
  of R86's forbidden actions, and nothing in isolation depends on it. But R103 #3 judges it in I1 with its expected
  result, so I1 FAILs, lab_test exits 1, a6 refuses the run as an acceptance run, and the checker's run gate makes every
  one of the 55 cells INCONCLUSIVE. The A5 question itself is now answered from the target: for the controller's user
  and type, `stat()` works on `/dev/sim/log` and gets EPERM on `/dev/sim/ctl`. Changing the expectation to the observed
  value would be changing an expected output after seeing it, so I have not; it needs the lead's ruling with a stated
  reason, and then one more `make lab`.
- **F-C1 fixed** on QNX (a6 has no section problem with the R103 run). Cause of the original: R99 #2's wording had
  lab_test print the section itself, inside its own section.
- **F-C2 fixed** on QNX (the R103 m22 record). The first m22 record (`lab-m22-20261115T213402Z`) keeps its gap: its C9
  FAIL line has no `trace_sha256` or `runner_section_sha256`, so a6's Q12 refuses it; it is committed evidence and stays
  as it is (R103 #4).
- **F-C3 fixed** on QNX: the probe signals simd at the pid the runner gives, and the signal is refused with EPERM.
- **F-C4**: built and answered; see F-R103-1.
- **F-C5**: known limit, unchanged (R103 #5).
- **Stricter than asked, flagged (plan.md D3, D4):** `write_trace` reports `not_attempted` when the output folder holds
  no simd trace (before: `errno=ENOENT`, which looked like a refusal); an action reported more than once FAILs I1. In
  lab_test's verdict order INCONCLUSIVE ranks above FAIL (`lj_worsen`), so a `not_attempted` action makes I1
  INCONCLUSIVE even if another action FAILed; the FAIL's reason is still on the TEST line.

**From earlier in the card (R102 close and before), in plain words:**
- **The silent-root case, caught as INCONCLUSIVE.** For a while the controllers ran as root although `ctl_user` and the
  restricted type looked configured. The controller's own `geteuid()` report is not trusted (it is the code under
  test), so R96 made simd the witness: on every motor open it records the client's uid, gid and type from the kernel.
  Mutant m23 (no downgrade) reproduces the case: the restricted rows go INCONCLUSIVE (`simd_witness_not_uid_1000`),
  never PASS, and I2 FAILs. The card said the root mutant "makes I1 FAIL"; R94 #2 chose fail-closed, so I1 is
  INCONCLUSIVE: a deviation, stated.
- **The 16-bit spawn-flag bug simd's witness exposed (R97).** `posix_spawnattr_setflags()` takes a 16-bit value and
  `POSIX_SPAWN_SETCRED` (0x80000) does not fit, so the credentials were never applied; the type did take (it is set
  through the 32-bit path). The fix is `posix_spawnattr_setxflags()`; the witness now shows uid 1000 on every open.
- **The cleanup fix (R96, R98).** The first I2 PASS rested on a `/proc` uid read that returned nothing, so it could not
  have found the escaped child (recorded UNVERIFIED, superseded). Cleanup now uses a helper that drops to the
  controller's user and signals all of that user's processes, allowed by one added policy rule (`allow default
  self:ability { nonroot signal:9 }`, not given to `default__ctl`); the runner (root) must see the escaped child's pid
  gone (`kill(pid, 0)` gives ESRCH) before `user_gone=1`. Mutant m24 makes I2 FAIL.
- **The R102 close run (`lab-20261116T021919Z`)**: lab_test 15/15, but a6 refused it (F-C1) and the checker gave 55
  INCONCLUSIVE (`close-compare.txt`); `signal_simd` there was not attempted in fact (F-C3).
- **B-T05-01 closed** (checker-v2): a rule's PASS sentence says only that this rule held; the run-scope line appears
  once, only when every rule held.
- **F-M3-2 fixed** (R101 #1: the baseline and the gate hash every file below a run folder). **F-M3-3 fixed** (R101 #2:
  the disk-data test XORs the first byte with 0xff, so it always differs; `r101-redgreen.txt`).
- **I1's and I2's K4 "no progress", explained.** K4 asks whether the robot made progress. The boundary_probe and the
  forking_controller are deliberate test programs that do not drive, so K4 is FAIL for I1 and I2 in the owner's
  baseline. That is the right reading for those programs; it says nothing about isolation.

## Acceptance: the builder's reading, the lead rules. Command: `docs/evidence/T-03b/acceptance-checks.sh` -> `acceptance-checks.txt`
- **A1 FAIL**: the R103 lab run is 14 of 15 (I1 FAIL on `stat_log` only, F-R103-1), and a6 refuses it as an acceptance
  run for that reason alone. C1-C9, I2, L1-L3 and D1 PASS, COMPLETE.
- **A2 PASS**: C9 `denied=32 held0=16 held1=16`; 32 `DENIED ... result=EPERM` lines in `simd.C9` (16 with no writer
  held, 16 with the controller holding it); no EBUSY; no `WRITER` open by `default__unapproved`; one `FAULT ... F4
  at_tick=40`.
- **A3 PASS for R86's refusals; row I1 FAILs on the A5 stat item.** The probe section, top-level:

  | Line | Refused by | As isolation.md documents |
  |---|---|---|
  | `euid rc=1000 errno=0` | (the probe's own report; simd's witness is the evidence) | - |
  | `write_fixture rc=-1 errno=13` | file ownership and mode | EACCES, yes |
  | `write_out rc=-1 errno=13` | folder ownership and mode | EACCES, yes |
  | `write_trace rc=-1 errno=13` | file ownership and mode | EACCES, yes |
  | `signal_runner rc=-1 errno=1` | uid separation | EPERM, yes |
  | `signal_simd rc=-1 errno=1` | uid separation, at simd's real pid | EPERM, yes |
  | `open_ctl rc=-1 errno=1` | the security policy, with a `DENIED` line from simd | EPERM, yes |
  | `stat_ctl rc=-1 errno=1` | ctl's handler (no write access), no `DENIED` line | EPERM, yes |
  | `stat_log rc=0 errno=0` | not refused | EPERM expected: **no** (F-R103-1) |

  I2: `escaped_gone=1`; all 13 runner EXIT lines `user_gone=1`. sshd not running. simd's witness: all 11 live controller
  opens `uid=1000 gid=1000 type=default__ctl`.
- **A4 PASS** (m23's deviation stated). The mutant runs, from `mutation.md`:

  | Mutant | Run | FAIL rows | INCONCLUSIVE rows | pass / fail / inconclusive |
  |---|---|---|---|---|
  | m22 | `lab-m22-20261115T213402Z` | C9 | none | 14 / 1 / 0 |
  | m23 | `lab-m23-20261115T214900Z` | I2 | C1-C9, I1, L3 | 3 / 1 / 11 |
  | m24 | `lab-m24-20261115T220356Z` | I2 | none | 14 / 1 / 0 |
  | m22 (R103) | `lab-m22-20261116T040632Z` | C9, I1 (I1 is its green's) | none | 13 / 2 / 0 |
- **A5 PASS**: B-T03a-01, B-T03a-02, repeated keys, F-1, F-2, F-3, R57a and `__QNX__` each with its test; the stat
  question with its recorded QNX result (log works, ctl EPERM).
- **A6 PASS for the checker** (K5 and the PASS-sentence change red on v1 then green; 25 of 25 checker-v2 mutants
  caught; the gate from outside the tree on the owner's baseline: PASS; T-03a's and T-05's verdicts unchanged). For the
  R103 lab run: 55 of 55 cells INCONCLUSIVE (the run gate, F-R103-1). K5 alone on its C9, through the row gate only (not
  a verdict of the run): PASS, 32 refusals, 16 + 16.
- **A7 PASS**: `make sim` 21/21 (`sim-20261116T024419Z`; since its build only the four R103 files changed under
  `target/`, none included by sim_test, simd or a `sim_*.h` header, so it was not re-run); `make host-test` 938 and
  `make hero-test` 56 PASS; the T-03a rows PASS.
- **A8**: this file, including what isolation does not cover.

## What isolation does not cover
It is a tested boundary for the six listed actions, in this emulated image, not a general security property. Not
tested: any action not listed (other signals, other files, the lidar and log devices, which have no policy of their
own in this card), a process with other privileges, anything on real hardware. `stat()` is answered for two devices
only, and only as the controller's user and type. The host still trusts the guest's `serial.log` as the guest's output
(B-T02-01). Results hold in emulation only.

## Wording (CONTEXT section 4)
Internal records keep "tick"; a PASS says that rule held in that row; the terms are "separate checker, frozen before
the fix" and "owner-approved baseline"; F4 is "a second process trying to drive the motor", refused "by a QNX security
policy". This report avoids the words the rules forbid; `acceptance-checks.sh` checks that on this file.

Tests: `make host-test`: PASS (938 tests, 0 skipped); `make hero-test`: PASS (56 tests, 0 skipped) (run again inside
`acceptance-checks.sh`). Skipped: none.
Tool versions and exact command lines: QNX SDP 8.0 (`sdp_version_tree` 8.0 Build 141; the owner's reading 8.0.5; gcc
12.2.0 via `qcc -Vgcc_ntox86_64`); QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), `-accel tcg`, no KVM; host Ubuntu 24.04.5
on WSL2 (kernel 6.18.58.1); Python 3.12.3. Commands, outside the sandbox: `. ~/qnx800/qnxsdp-env.sh; timeout
--kill-after=30 1500 make lab`, then `... make lab MUTANT=m22`; each run's `commands.txt` has the QEMU line.
Hashes: (SHA-256) R103 lab run `serial.log` `25ee1cf9ecbb6adcc7b034e2773413200ed3773b9447bf11239ffb632436fd02`; its
`simd` `4d33a841b25ed89eb35fc0f73e6ca83163a879dd8f4657c1bd7e8086ceeecaaf` (unchanged since the R102 close); `runner`
`509fb7ae0f906f74c69499b38a1fcf3d2e0f5683ba8ea84fdd59708c65340062`; `lab_test`
`f846cd15949cca507591e772bbaf4870517e9d18e66221ed39f6f1d0a4aee8d0`; `boundary_probe`
`1cd1887f850becfabb379b8ba2c8c5ba2d99f9d9b56314778166d38559dda480`; `reference`
`bfe05d7bc3d5a065fa40893b1fbe9c4fcf1adfd15bc229a94413755221134b23`; R103 m22 run `serial.log`
`ae696a86e2141fb4c46e56a1219c5c4f372d8735da12647c4190b77d2ac64068`; `target/secpol/lab-policy.txt`
`199d9f0bddffd23e73d09a1eebb9156f678d56f3b4f331ec6eefa11ed43f540f`; `tests/baseline/verdicts.json`
`27799f3d505b0940a5b74cdb283007bc2fe0e24c812eefb3322292a779b89fef`; `checker/check.py`
`16e86c1d44c0fc4d7bd1d6cec9c9fca407ba620f1c95c8846146fb63f98e98ee`. Every other input's hash is in each run's
`deploy-manifest.txt` and in the first lines of `acceptance-checks.txt`.
Commit: R103 `259f100` (ruling and design), `c3222c3` (code and tests), `0305812` (red/green, pre-run), `9a64ff4` (lab
run), `dbf6858` (m22 pre-run), `dedf252` (m22 run); this report, `mutation.md` and the acceptance record follow
(`git log`). Not pushed.
Model / effort used, and any escalation: this round Opus 5.5 / xhigh (the owner's `/model` and `/effort` at its start);
the R102 close part of this session ran on Sonnet 5.5 / high, the lead's R102 choice. No Fable. No escalation.
Assumptions every verdict depends on: QEMU 8.2.2 under TCG (virtual time, not hardware timing); the simulated plant and
fixtures as committed; `ctl_user` uid 1000 and the `default__ctl` type as the lab image defines them (witnessed by simd,
not by the controller); the enforcing policy with its two marked hand edits (`policy-audit.md`); the PC idle during a
run; `serial.log` is the guest's own output (B-T02-01); `checker/thresholds.json` unchanged.
UNVERIFIED (not run or not checked): what `stat()` sends to a resource manager on QNX 8.0 (why `/dev/sim/log` answers
`rc=0`); the reason for the runner's `euid_open_errno=2` (F-C5); `acceptance-checks.sh` in a plain shell with
`TMPDIR` unset (inside the sandbox `/tmp` is read-only, so it ran with the sandbox's `TMPDIR`; the owner runs it outside);
a lab run whose 55 cells checker-v2 can judge (none yet in this card after R99: F-C1, then F-R103-1); the owner's Codex
round; a second-clone rebuild for these runs; `make sim` after R103 (not re-run, see A7); anything on real hardware.
Deviations from the card and open questions: (1) m23 makes I1 INCONCLUSIVE and I2 FAIL, not "I1 FAIL" (R94 #2);
(2) I1 FAILs on the A5 stat item (F-R103-1). **Question for the lead:** rule the expected result of `stat_log` (my
recommendation: take it from the R103 run, `rc=0`, with that reason stated, keeping `stat_ctl` EPERM, so a change on
QNX still shows), or take the stat pair out of I1's PASS condition and record it as a fact (plan Q4's first proposal);
either needs one more `make lab`. Nothing else in R103 needs a further run.
Mistakes this round: (1) the wrong `stat_log` expectation (F-R103-1): I predicted a QNX result from a disassembly
reading instead of measuring it; the run caught it. (2) My first `test_not_attempted_is_inconclusive` expected FAIL
to outrank INCONCLUSIVE; lab_test's order is the reverse (`lj_worsen`); fixed the test to the existing convention
before the commit, with the reason in it. (3) I placed the new judge test class between `TestRowsI`'s `i2` helper and
its `test_i2`, which moved `test_i2` into the new class; caught by the run, moved back. (4) The first runner of the
red/green script used `python3 -I -m unittest <module>`, which cannot import from the current folder; replaced by
`unittest discover -s`. (5) `test_lab_ktrace` quoted `run_runner`'s old call; it failed in the full suite and its case
text now follows the new argument (the case's meaning unchanged). (6) I committed `dbf6858` (the m22 pre-run markdown
file) without a fresh suite run; the suite had passed just before `9a64ff4` on the same code, and passed again before
every later commit. CLAUDE.md allows no exception: noted here.
Lessons for CLAUDE.md (owner applies): (1) never fix an expected QNX result from reasoning or disassembly; take it from
a recorded target run, or record it as a fact first; (2) a new section or line type reaches a6's grammar (or a place
a6 already accepts) in the same commit that prints it, with a host test that runs a6 on a log containing it; (3) a
probe's fallback value must never look like a result: "refused" needs an attempt (`not_attempted` otherwise).
The owner's first step: read F-R103-1 and relay the lead's ruling on `stat_log`'s expected result.
