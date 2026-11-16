## T-03b report (the final close, R104; after the R102 close and the R103 round)

Card: `docs/tasks/T-03b.md`. Every result below is "in emulation (QEMU 8.2.2, TCG), under the assumptions listed
further down". Verdicts are PASS / FAIL / INCONCLUSIVE only; a result is a fact about one run, not a general statement.
Nothing is pushed. The checker (`checker-v2`) was not edited: `git diff checker-v2 -- checker/ docs/checker-rules.md`
prints nothing (0 bytes), and the 17 baseline-guarded files (`host/a6_check.py` among them) hash as the owner's
baseline records them. The full record of every claim: `acceptance-checks.sh` -> `acceptance-checks.txt`.

**Headline.** The final close runs (R104 #2): `make lab` (enforcing) `lab-20261116T155030Z` is 15 of 15 PASS,
COMPLETE, and a6 accepts it as an acceptance run; the separate checker, frozen before the fix (checker-v2), judges it
equal to the owner-approved baseline in **55 of 55 cells**; the baseline gate, run from outside the tree, passes;
`make sim` `sim-20261116T160550Z` is 21 of 21 PASS. A second process trying to drive the motor is refused by a QNX
security policy in both windows (C9); the controller under test, as a non-root user under a restricted type, is refused
every forbidden action with the errno its mechanism documents (I1); cleanup leaves no process of the controller's user
(I2). Each of these holds in this emulated lab for the listed actions only (see "What isolation does not cover").

| Step | Exit code | Result |
|---|---|---|
| R104 recorded verbatim; the policy citation written before the code (`plan.md`) | - | commit `2d3b54a`; checker-v2 diff 0 bytes, 17 guarded files unchanged (checked first) |
| R104 #1: the I1 stat expectation by design, cited (`7495fb3`); suites before each commit | 0, 0 | `host-test: PASS (945 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)` |
| Red then green, fresh clones: `python3 -I docs/evidence/T-03b/r104_redgreen.py 2d3b54a 7495fb3` -> `r104-redgreen.txt` | 0 | 15 CHECK PASS, 0 CHECK FAIL: on the code before R104 exactly the 7 named tests fail, each for its reason; the policy-line tests pass in both |
| QNX compile check (`qcc -Vgcc_ntox86_64 ... -Werror -c`, outside the sandbox; no image, no QEMU) | 0, 0 | `lab_test.c`, `boundary_probe.c` OK |
| Final run 1: `make lab` (enforcing), pre-run record `r104-lab-prerun.md` | 0 | `lab-20261116T155030Z`: COMPLETE, `TESTS total=15 pass=15 fail=0 inconclusive=0`, DONE rc=0; `evidence.py check-run` PASS; **a6 PASS (acceptance)** |
| checker-v2 on run 1 vs the owner's baseline: `close_compare.py` -> `r104-compare.txt` | 0 | **55 compared, 55 equal, 0 differ** |
| Final run 2: `make sim`, pre-run record `r104-sim-prerun.md` | 0 | `sim-20261116T160550Z`: COMPLETE, `TESTS total=21 pass=21 fail=0 inconclusive=0`; a6 PASS (acceptance) |
| The baseline gate from outside the tree (inside `acceptance-checks.sh`) | 0 | `baseline gate: PASS`; T-03a's 32 of 32 and T-05's 8 of 8 cells equal |
| `docs/evidence/T-03b/acceptance-checks.sh` -> `acceptance-checks.txt` | 0 | every check gave its expected result |

## R104, item by item
| Item | What was done | Result |
|---|---|---|
| #1 | `lj_judge_i1`'s table: `{ "stat_log", 0 }` (0: the action must succeed; a refusal FAILs as `stat_log_refused`), `{ "stat_ctl", EPERM }`; the citation beside it and in `isolation.md`; `tests/host/test_t03b_r104.py` checks the cited lines say what the citation claims | the final run: `stat_log rc=0 errno=0`, `stat_ctl rc=-1 errno=1`; I1 PASS |
| #2 | the two final close runs, each once | lab 15/15, a6 PASS, checker-v2 55 of 55 equal; sim 21/21 |
| #2, m22 | not re-run | `lab-m22-20261116T040632Z` (R103): its I1 FAIL is the old stat expectation (`stat_log_not_refused`, the one R104 #1 replaced); its C9 FAIL is the result it exists for, and it now carries both hashes (F-C2) |
| #3 | recorded for the Codex round | **lab_test ranks INCONCLUSIVE above FAIL in a row's result**: `lab_judge.h`, `enum lj_verdict { LJ_PASS = 0, LJ_FAIL = 1, LJ_INC = 2 }`, and `lj_worsen` keeps the highest. A row with a missing piece of evidence and a failed condition is INCONCLUSIVE, with the failed condition's reason still on its TEST line. Existing code, unchanged |
| #4 | accepted as recorded | `dbf6858` (see "Mistakes"; the same slip happened once more this round, `fd5551e`) |

**The citation, as the policy reads** (`target/secpol/lab-policy.txt`; `plan.md`, "R104 applied"). `/dev/sim/ctl` is
not granted to the controller: lines 89-91 (`allow default default:sim_ctl { open };`) grant `sim_ctl:open` to the base
type `default` only, and lines 105-114, the rules for `default__ctl`, grant `fork`, `prot_exec`, `pgrp`, `map_fixed` and
`sim_motor:write`, no `sim_ctl`. For `/dev/sim/log`, **no line grants `default__ctl` the log device, because the policy
does not guard it**: lines 18-19 declare the only two device classes, `sim_motor` and `sim_ctl`, and line 83 (in
`allow_attach default`, lines 80-85) lets simd attach `/dev/sim/log`. So the controller's use of the log is not
restricted by the policy, which is the design R104 states (the controller writes its log there; C6 and C7 depend on it).
Stated for the lead: R104 says "granted"; in this policy that takes the form "not guarded". What answered each stat:
simd's log handler accepted the stat's connect; simd's ctl handler refused it (no write access) before its policy check,
so the run has no `DENIED` line for it.

## Findings, in plain words (the whole card's, with their state)
- **F-R103-1, closed by R104 #1.** In the R103 round I fixed EPERM for `stat("/dev/sim/log")` from T-03a's reading of
  the libc code; on QNX it returns 0. R104 set the expectation by design (above), not from the observation; the final
  run gives `rc=0` and I1 PASSes. What `stat()` sends to a resource manager stays UNVERIFIED.
- **F-C1, fixed.** R99 #2 had lab_test print the boundary_probe report inside its own section, and a6 refused the R102
  close run for it. lab_test now writes the report as its own section file, which autorun prints after lab_test's
  section; the final run's section is top-level and a6 accepts the run.
- **F-C2, fixed.** A FAIL found in lab_test's shared checks now carries `trace_sha256` and `runner_section_sha256`
  (the R103 m22 record). The first m22 record (`lab-m22-20261115T213402Z`) keeps its gap: its C9 FAIL line has neither,
  so a6's Q12 refuses it; it is committed evidence and stays as it is.
- **F-C3, fixed.** The probe no longer scans `/proc` (the scan found nothing in the R102 run, so no signal was sent);
  the runner gives row I1's controller simd's pid, and the signal is refused with EPERM. Without a target the probe
  reports `not_attempted`, which makes I1 INCONCLUSIVE, never a refusal.
- **F-C4, answered.** For the controller's user and type: `stat()` works on `/dev/sim/log`, and is refused EPERM on
  `/dev/sim/ctl`. Judged in I1 by design (R104 #1).
- **F-C5, a known limit (R103 #5).** Every SPAWN line still reads `euid=-1 euid_open_errno=2`; no verdict uses it; simd's
  witness (`uid=1000 gid=1000 type=default__ctl` on all 11 live controller opens) is the evidence.
- **The silent-root case, caught as INCONCLUSIVE.** For a while the controllers ran as root although `ctl_user` and the
  restricted type looked configured. The controller's own `geteuid()` is not trusted (it is the code under test), so
  R96 made simd the witness: on every motor open it records the client's uid, gid and type from the kernel. Mutant m23
  (no downgrade) reproduces the case: the restricted rows go INCONCLUSIVE (`simd_witness_not_uid_1000`), never PASS,
  and I2 FAILs. The card said the root mutant "makes I1 FAIL"; R94 #2 chose fail-closed, so I1 is INCONCLUSIVE: a
  deviation, stated.
- **The 16-bit spawn-flag bug simd's witness exposed (R97).** `posix_spawnattr_setflags()` takes a 16-bit value and
  `POSIX_SPAWN_SETCRED` (0x80000) does not fit, so the credentials were never applied; the type did take (set through
  the 32-bit path). The fix is `posix_spawnattr_setxflags()`; the witness shows uid 1000 on every controller open.
- **The cleanup fix (R96, R98).** The first I2 PASS rested on a `/proc` uid read that returned nothing (recorded
  UNVERIFIED, superseded). Cleanup now uses a helper that drops to the controller's user and signals all of that user's
  processes, allowed by one added policy rule (`allow default self:ability { nonroot signal:9 }`, not given to
  `default__ctl`); the runner (root) must see the escaped child's pid gone (`kill(pid, 0)` gives ESRCH) before it
  reports `user_gone=1`. Mutant m24 makes I2 FAIL.
- **B-T05-01 closed** (checker-v2): a rule's PASS sentence says only that this rule held; the run-scope line appears
  once, only when every rule held.
- **F-M3-2 fixed** (R101 #1: a run's files are hashed recursively). **F-M3-3 fixed** (R101 #2: the disk-data test XORs
  the first byte with 0xff, so it always differs).
- **I1's and I2's K4 "no progress", explained.** K4 asks whether the robot made progress. The boundary_probe and the
  forking_controller are deliberate test programs that do not drive, so K4 is FAIL for I1 and I2 in the owner's
  baseline and in the final run alike. That is the right reading for those programs; it says nothing about isolation.

## Acceptance: the builder's reading, the lead rules. Command: `docs/evidence/T-03b/acceptance-checks.sh` -> `acceptance-checks.txt`
- **A1 PASS**: `lab-20261116T155030Z`: C1-C9, I1, I2, L1-L3 and D1 PASS (the expected fact held), COMPLETE, a6 PASS.
- **A2 PASS**: C9 `denied=32 held0=16 held1=16`; 32 `DENIED ... result=EPERM` lines in `simd.C9` (16 with no writer
  held, 16 with the controller holding it); no EBUSY; no `WRITER` open by `default__unapproved`; one `FAULT ... F4
  at_tick=40`.
- **A3 PASS**: the probe section, top-level, right after `=== CRASHLAB END lab_test rc=0`:

  | Line | Refused (or allowed) by | As isolation.md documents |
  |---|---|---|
  | `euid rc=1000 errno=0` | (the probe's own report; simd's witness is the evidence) | - |
  | `write_fixture rc=-1 errno=13` | file ownership and mode | EACCES, yes |
  | `write_out rc=-1 errno=13` | folder ownership and mode | EACCES, yes |
  | `write_trace rc=-1 errno=13` | file ownership and mode | EACCES, yes |
  | `signal_runner rc=-1 errno=1` | uid separation | EPERM, yes |
  | `signal_simd rc=-1 errno=1` | uid separation, at simd's real pid | EPERM, yes |
  | `open_ctl rc=-1 errno=1` | the security policy, with a `DENIED` line from simd | EPERM, yes |
  | `stat_log rc=0 errno=0` | allowed by design: the policy guards no log device | rc=0, yes |
  | `stat_ctl rc=-1 errno=1` | not granted; simd's ctl handler, no `DENIED` line | EPERM, yes |

  I1's runner view `simd_rc=0 user_gone=1`. I2: `escaped_gone=1`; all 13 runner EXIT lines `user_gone=1`. sshd not
  running. simd's witness: all 11 live controller opens `uid=1000 gid=1000 type=default__ctl`.
- **A4 PASS** (m23's deviation stated). The mutant runs, from `mutation.md`:

  | Mutant | Run | FAIL rows | INCONCLUSIVE rows | pass / fail / inconclusive |
  |---|---|---|---|---|
  | m22 | `lab-m22-20261115T213402Z` | C9 | none | 14 / 1 / 0 |
  | m23 | `lab-m23-20261115T214900Z` | I2 | C1-C9, I1, L3 | 3 / 1 / 11 |
  | m24 | `lab-m24-20261115T220356Z` | I2 | none | 14 / 1 / 0 |
  | m22 (R103) | `lab-m22-20261116T040632Z` | C9 (the mutant's), I1 (the old stat expectation) | none | 13 / 2 / 0 |
- **A5 PASS**: B-T03a-01, B-T03a-02, repeated keys, F-1, F-2, F-3, R57a and `__QNX__` each with its test; the stat
  question with its recorded QNX result, judged in I1 by design with the policy lines cited.
- **A6 PASS**: checker-v2's K5 and PASS-sentence change red on v1 then green (`m3-redgreen.txt`, `r101-redgreen.txt`);
  25 of 25 checker-v2 mutants caught; the gate from outside the tree on the owner's baseline: PASS, the committed T-03a
  and T-05 verdicts unchanged; the final lab run equals the owner's baseline in 55 of 55 cells.
- **A7 PASS**: `make sim` 21/21 (the final sim run, built from the same `target/` tree as the final lab run); `make
  host-test` 945 and `make hero-test` 56 PASS; the T-03a rows PASS and their 32 cells equal the owner's T-03a baseline.
- **A8**: this file, including what isolation does not cover.

## What isolation does not cover
It is a tested boundary for the six listed actions, in this emulated image, not a general security property. Not
tested: any action not listed (other signals, other files, the lidar and log devices, which no policy class guards in
this card), a process with other privileges, anything on real hardware. `stat()` is answered for two devices only, and
only as the controller's user and type. The host still trusts the guest's `serial.log` as the guest's output
(B-T02-01). Results hold in emulation only.

## Wording (CONTEXT section 4)
Internal records keep "tick" (one tick is one 10 ms control cycle); a PASS says that rule held in that row; the terms
used are "separate checker, frozen before the fix" and "owner-approved baseline"; F4 is "a second process trying to
drive the motor", refused "by a QNX security policy". This report avoids the words the rules forbid;
`acceptance-checks.sh` checks that on this file.

Tests: `make host-test`: PASS (945 tests, 0 skipped); `make hero-test`: PASS (56 tests, 0 skipped) (run again inside
`acceptance-checks.sh`). Skipped: none.
Tool versions and exact command lines: QNX SDP 8.0 (`sdp_version_tree` 8.0 Build 141; the owner's reading 8.0.5; gcc
12.2.0 via `qcc -Vgcc_ntox86_64`); QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), `-accel tcg`, no KVM; host Ubuntu 24.04.5
on WSL2 (kernel 6.18.58.1); Python 3.12.3. Commands, outside the sandbox: `. ~/qnx800/qnxsdp-env.sh; timeout
--kill-after=30 1500 make lab`, then `... make sim`; each run's `commands.txt` has the QEMU line.
Hashes: (SHA-256) the final lab run's `serial.log` `0fd26b0994a7ffb8d7e569621adda9d3940ca37c68badb70c73e7d9f9e75846a`;
its `simd` `4d33a841b25ed89eb35fc0f73e6ca83163a879dd8f4657c1bd7e8086ceeecaaf`; `runner`
`509fb7ae0f906f74c69499b38a1fcf3d2e0f5683ba8ea84fdd59708c65340062`; `lab_test`
`f3fe1380ee6a659de29a9a19e640e46c6fb72160b3408ef1fff19f89a04febb1`; `boundary_probe`
`1cd1887f850becfabb379b8ba2c8c5ba2d99f9d9b56314778166d38559dda480`; `reference`
`bfe05d7bc3d5a065fa40893b1fbe9c4fcf1adfd15bc229a94413755221134b23`; `unapproved_client`
`b8873f63a9adb6e31e1aea7dbaf4f61c4944212b18f0d433f3fc95138730db4b`; `forking_controller`
`d682d04b4cb833f38009e41c7f00abe2336884150b1ba9f3cbc68e2bae9dcaa1`. The final sim run's `serial.log`
`6483c7cdb9c85bb02de08e7d99fb29d443bebab210366632d24ef78c84eb3d5d`, its `sim_test`
`d38d3cbd7df5c063fd51cc8725cc3202d970255c52cf95b5dcc74fc556c96cdf` and the same `simd`.
`target/secpol/lab-policy.txt` `199d9f0bddffd23e73d09a1eebb9156f678d56f3b4f331ec6eefa11ed43f540f`;
`tests/baseline/verdicts.json` `27799f3d505b0940a5b74cdb283007bc2fe0e24c812eefb3322292a779b89fef`; `checker/check.py`
`16e86c1d44c0fc4d7bd1d6cec9c9fca407ba620f1c95c8846146fb63f98e98ee`. Every other input's hash is in each run's
`deploy-manifest.txt` and in the first lines of `acceptance-checks.txt`.
Commit: R104 `2d3b54a` (ruling and citation), `7495fb3` (code and tests), `6c16955` (red/green record, lab pre-run),
`3a73f81` (final lab run), `fd5551e` (sim pre-run), `e3190c3` (final sim run); this report and the acceptance record
follow (`git log`). The R103 round: `259f100`..`90e6250`; the R102 close: `851a4fe`..`f87873b`. Not pushed.
Model / effort used, and any escalation: Opus 5.5 / xhigh for the R103 round and this one (the owner's `/model` and
`/effort`); the R102 close part of the session ran on Sonnet 5.5 / high, the lead's R102 choice. No Fable. No
escalation.
Assumptions every verdict depends on: QEMU 8.2.2 under TCG (virtual time, not hardware timing); the simulated plant and
fixtures as committed; `ctl_user` uid 1000 and the `default__ctl` type as the lab image defines them (witnessed by simd,
not by the controller); the enforcing policy with its two marked hand edits (`policy-audit.md`); the PC idle during a
run; `serial.log` is the guest's own output (B-T02-01); `checker/thresholds.json` unchanged.
UNVERIFIED (not run or not checked): what `stat()` sends to a resource manager on QNX 8.0 (why the log accepts it); the
reason for the runner's `euid_open_errno=2` (F-C5); `acceptance-checks.sh` in a plain shell with `TMPDIR` unset (inside
the sandbox `/tmp` is read-only, so it ran with the sandbox's `TMPDIR`; the owner runs it outside); the owner's Codex
round (runner, F4, isolation, checker-v2); a second-clone rebuild of the final runs' binaries; anything on real hardware.
Deviations from the card and open questions: (1) m23 makes I1 INCONCLUSIVE and I2 FAIL, not "I1 FAIL" (R94 #2);
(2) R104 #1 asks to cite the line that grants the log device; the policy has no such line because it does not guard the
log (stated above, with the lines that show it). No open question blocks the card's close.
Mistakes this round: (1) I committed `fd5551e` (the sim run's pre-run markdown file) without a fresh suite run: the
same slip as `dbf6858`, which R104 #4 had just accepted; the suite had passed just before `3a73f81` on the same code
and passed again before every later commit. Not amended (history is never rewritten). (2) My first isolation.md
citation test looked for the citation as plain text and the row has it in Markdown backticks; caught by its own first
run, the test now ignores backticks (the cited text is the same). (3) A first version of one acceptance check counted
the I1 row's own name (`..._refused`) as a failed action; caught before its first run.
Lessons for CLAUDE.md (owner applies): (1) never fix an expected QNX result from reasoning or disassembly; give it a
design reason or take it from a recorded target run; (2) a new section or line type reaches a6's grammar (or a place a6
already accepts) in the same commit that prints it, with a host test that runs a6 on a log containing it; (3) a probe's
fallback value must never look like a result: "refused" needs an attempt; (4) a commit of a pre-run record is a commit:
the suite runs before it too.
The owner's first step: re-run `docs/evidence/T-03b/acceptance-checks.sh` in a plain shell (no `TMPDIR`), then the
Codex round on a throwaway clone.
