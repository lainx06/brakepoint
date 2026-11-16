## T-03b report (the card's close, R102)

Card: `docs/tasks/T-03b.md`. Every result below is "in emulation (QEMU 8.2.2, TCG), under the assumptions listed
further down". Verdicts are PASS / FAIL / INCONCLUSIVE only; a result is a fact about one run, not a general statement.
Nothing is pushed. The checker (`checker-v2`) was not edited in this close: `git diff checker-v2 -- checker/
docs/checker-rules.md` prints nothing (0 bytes).

**Headline.** F4 (a second process trying to drive the motor), controller isolation and containment hold in the close
run for every action the card names, with one refusal not demonstrated (F-C3). **But the close lab run is not accepted
by the lab's own evidence check (a6), and so the frozen checker judges all 55 of its cells INCONCLUSIVE** (F-C1). A1
is therefore FAIL for the close run, and the "judge the new run and compare it with the baseline row by row" step ends
with 55 differences, all of them INCONCLUSIVE. Stopped for the lead; nothing was tuned.

| Step | Exit code | Result |
|---|---|---|
| R102 #1 `git diff checker-v2 -- checker/ docs/checker-rules.md \| wc -c` | 0 | `0` |
| Suites before the first commit: `make host-test`, `make hero-test` | 0, 0 | `host-test: PASS (916 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)` |
| Close run 1: `make lab` (enforcing), pre-run record `close-lab-prerun.md` | 0 | `lab-20261116T021919Z`: COMPLETE; lab_test `TESTS total=15 pass=15 fail=0 inconclusive=0`; **a6 FAIL** (F-C1) |
| Close run 2: `make sim`, pre-run record `close-sim-prerun.md` | 0 | `sim-20261116T024419Z`: COMPLETE; `TESTS total=21 pass=21 fail=0 inconclusive=0`; a6 PASS |
| `evidence.py check-run` on both runs | 0, 0 | `PASS run=... (0 problem(s))` each |
| Judge the close lab run with checker-v2, compare with the baseline (`close_compare.py` -> `close-compare.txt`) | 1 | 55 cells compared, 0 equal, 55 differ, every difference `->INCONCLUSIVE`; the same script on the baseline's own run: 55 of 55 equal (control) |
| The baseline gate from outside the tree, with `--previous` (`close-gate.txt`) | 0 | `baseline gate: PASS`; T-03a's 32 of 32 cells equal; T-05's 8 of 8 equal |
| Full suite before the close-run commit, after registering the run in a test | 0, 0 | 916 and 56 PASS (the first try failed, see Mistakes) |

## What was built in T-03b (all committed locally)
- **Lab fixes (M1):** the exact-reply rule needs `replied` (a `lost` reply only for a writer that was already dead,
  B-T03a-01); a6 checks the runner section's schema, `controller_pid == controller_pgid`, `args`, and binds the section
  by a hash (B-T03a-02); a6 refuses a repeated key (B-T04a-01); STALL lines past the 64-line cap are counted and refuse
  PASS with a stated reason (F-1); L2 notes the first late write and a count so its TEST line keeps `trace_sha256`
  (F-2); the log rule applies in every lab row (F-3); T-03a's `acceptance-checks.sh` runs in a plain shell (R57a);
  `__QNXNTO__` became `__QNX__` in `sim_motor.h`.
- **F4 (M2):** `simd` attaches the motor with `secpol_resmgr_attach()` and refuses an open by a client type without
  `sim_motor:write` with EPERM before the single-writer rule can answer EBUSY; it writes a `DENIED` line and the
  `FAULT F4` line itself. `unapproved_client` (a deliberate test program) is launched by the runner under a restricted
  type, in two windows (no writer held, the controller holding the writer). Row C9.
- **Isolation (M2):** the controller runs as user `ctl_user` (uid 1000) under the type `default__ctl`; files and
  folders are root-owned, so it cannot write fixtures, simd's trace or the output folder; uid separation protects the
  runner and simd from its signals; `/dev/sim/ctl` is guarded by the policy (`sim_ctl:open`). Probe: `boundary_probe`
  (a deliberate test program). Row I1. What refuses each action: `isolation.md`.
- **Containment (M2):** cleanup ends every process of the controller's user, including one that left its process
  group; `user_gone` is a claim about that user, `group_gone` keeps its old meaning. Test program: `forking_controller`
  (deliberate). Row I2.
- **checker-v2 (M3):** rule K5 (a second process's motor write refused; both windows required, R100); B-T05-01's
  PASS sentence split so a rule's PASS says only that this rule held and the run-scope line appears once, only when
  every rule held (**B-T05-01 closed**; `docs/checker-rules.md`); K1-K4 and the thresholds unchanged (a byte-identity
  test against the tag `checker-v1`); the baseline and the gate hash every file of a run, subfolders included (F-M3-2).
  The owner re-approved the baseline (`4552fdc`, 55 cells) and tagged `checker-v2`.

## Findings, in plain words
**New in this close (F-C1 to F-C5) -- none is tuned away, none is fixed here (each needs code and a new lab run).**
- **F-C1 (blocks A1): the lab's evidence check refuses the close lab run.** R99 #2 made `lab_test` print the
  `boundary_probe.I1` report as its own section so each errno is in the committed log. It prints it while
  `lab_test`'s own section is still open. a6 does not allow one section inside another, so it stops at that line
  (`serial.log: line 94: BEGIN boundary_probe.I1 inside open section lab_test`) and then reports the rest of the
  `lab_test` section (the I1 and I2 results and the summary) as outside any section. The run gate of the checker takes
  a6's answer, so every rule of every row is INCONCLUSIVE: the checker did what it is built to do with a run its gate
  does not accept. The host suite did not catch it because no host test runs a6 on a log containing this section
  (R99 had no QNX run before the close). The earlier enforcing run (`lab-20261115T211523Z`, built before R99 #2) has no
  such section: a6 PASS, 15/15, and checker-v2 gives the baseline's 55 cells (control). Two ways to fix it, for the
  lead; either needs one new `make lab`: (a) a6 learns the section as a strict, named case (inside `lab_test`'s section,
  once per I1, the six action lines, each agreeing with the TEST I1 line) with host tests red then green; (b) `lab_test`
  prints it in a place a6 already accepts. Not made.
- **F-C2 (small): a FAIL line from the witness check carries no hashes.** In the committed m22 run the `TEST C9 FAIL`
  line is `... f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved` and nothing after it: the check
  sits in `common()`, which returns before `lab_test` prints `trace_sha256` and `runner_section_sha256`. a6's Q12
  therefore refuses that mutant run ("record only"); the FAIL verdict itself is right. Same family as T-03a's F-2.
- **F-C3 (A3): `signal_simd` does not show a refusal.** The probe's report for it is `signal_simd rc=-1 errno=3`
  (ESRCH). In `boundary_probe.c` `err` starts as ESRCH and is replaced only if the `/proc` scan finds simd and a
  `kill()` is sent; so no signal was sent. Why the scan did not find simd (for example `/proc/<pid>/as` of a root
  process not readable by `ctl_user`) was not examined: UNVERIFIED. The I1 judge accepts any non-zero errno, so I1
  PASS does not mean "uid separation refused a signal to simd". What the run does show: simd was not killed
  (`simd_rc=0`), and `signal_runner` got EPERM (`errno=1`) by the same uid separation, since the runner and simd both
  run as root.
- **F-C4 (A5): the `stat()` question has no QNX result.** The probe planned in `plan.md` (item 8, Q4) was never
  written: `grep stat_log target/tests/lab_test.c` finds nothing and the close run has no `stat_log=` text. The question
  (what `stat()` does on `/dev/sim/log` and `/dev/sim/ctl`) is open. `lab_test.c` only notes that `stat()` and
  `access()` cannot be used as readiness waits (the connect flags, T-03a).
- **F-C5 (small): the runner's own euid read is still -1.** Every SPAWN line shows `euid=-1 euid_open_errno=2`. No
  verdict uses it since R96 (simd's witness is the record used); the reason for the errno was not found: UNVERIFIED.

**From earlier in the card, stated plainly (so the lead has all of them in one place):**
- **The silent-root case, caught as INCONCLUSIVE.** For a while the controllers ran as root while `ctl_user` and the
  restricted type looked configured. The controller's own `geteuid()` report could not be trusted (it is the code under
  test), so R96 made simd the witness: on every motor open it records the client's uid, gid and type from the kernel on
  the `WRITER` line. Mutant m23 (no downgrade, controllers keep root) reproduces the case: simd witnesses uid 0 and the
  restricted rows go INCONCLUSIVE (`simd_witness_not_uid_1000`), never PASS; I2 FAILs (the escaped child is root, so the
  uid-1000 cleanup cannot end it). Result in the table below. Deviation from the card's text, which said the root mutant
  "makes I1 FAIL": R94 #2 chose fail-closed, so I1 is INCONCLUSIVE.
- **The 16-bit spawn-flag bug simd's witness exposed (R97).** `posix_spawnattr_setflags()` takes a 16-bit value, and
  `POSIX_SPAWN_SETCRED` (0x80000) does not fit: it was cut off, so the credentials were never applied and the
  controller kept the runner's uid, although the type (set through the 32-bit path) did take. The fix is
  `posix_spawnattr_setxflags()` (32-bit), from the QNX 8.0 `spawn.h`; the witness now shows uid 1000 on every
  controller open.
- **The cleanup fix (R96, R98).** The first I2 PASS used a `/proc` read of each process's uid that returned nothing
  (the euid -1 above), so it could not have found the escaped child; it was recorded UNVERIFIED and superseded. Cleanup
  now uses a helper that drops to the controller's user and signals all of that user's processes, and a process of that
  user may be signalled only because the policy has one added rule (`allow default self:ability { nonroot signal:9 }`,
  not given to `default__ctl`; `policy-audit.md`). I2 now requires that the runner (root) sees the escaped child's pid
  gone (`kill(pid, 0)` gives ESRCH) before it says `user_gone=1`. Mutant m24 (the kill made a no-op) makes I2 FAIL.
- **The D1 regression from the witness (R97), the sim regression (R99 #1).** Both came from the extended `WRITER` line
  and were fixed with host tests red then green; the close sim run is 21 of 21 (it was 18 of 21 before).

## Acceptance: the builder's reading, the lead rules. Command: `docs/evidence/T-03b/acceptance-checks.sh` -> `acceptance-checks.txt`
- **A1 FAIL** for the close lab run (a6 refuses it, F-C1); in it lab_test says C1-C9, I1, I2, L1-L3, D1 all PASS,
  COMPLETE. R98's enforcing run `lab-20261115T211523Z` (the owner's baseline run): 15/15 and a6 PASS.
- **A2 PASS.** C9: `denied=32 held0=16 held1=16`; 32 `DENIED ... result=EPERM` lines in `simd.C9`, 16 with no writer held
  and 16 with the controller holding it; no EBUSY; no `WRITER` open by `default__unapproved`; one `FAULT ... F4
  at_tick=40`.
- **A3 INCONCLUSIVE** for I1's `signal_simd` cell (F-C3); I2 PASS. I1's six reports:

  | Action | rc, errno | Refused by |
  |---|---|---|
  | `write_fixture` | -1, 13 (EACCES) | file ownership and mode |
  | `write_out` | -1, 13 (EACCES) | folder ownership and mode |
  | `write_trace` | -1, 13 (EACCES) | file ownership and mode |
  | `signal_runner` | -1, 1 (EPERM) | uid separation |
  | `signal_simd` | -1, 3 (ESRCH) | **not shown**: no signal was sent (F-C3) |
  | `open_ctl` | -1, 1 (EPERM) | the security policy (`sim_ctl:open`), with a `DENIED` line from simd |

  I2: `escaped_pid=1101847 escaped_gone=1`, every EXIT line `user_gone=1`. sshd not running (`sshd pids: none`). simd's
  witness: all 11 live controller opens are `uid=1000 gid=1000 type=default__ctl` (the D1 replay's one `WRITER` line is
  plain by design). An I1 `DENIED` for the controller type's `/dev/sim/ctl` open is in `simd.I1`.
- **A4 PASS** (with the m23 deviation above). m22 (F4 check skipped): C9 FAIL only (`pass=14 fail=1`). m23: `pass=3 fail=1
  inconclusive=11`. m24 (cleanup made a no-op): I2 FAIL only. Table in the next section. The M1 fixes' mutants are host
  tests (`mutation.md`).
- **A5 FAIL**: B-T03a-01, B-T03a-02, repeated keys (a6), F-1, F-2, F-3, R57a and `__QNX__` each closed with its test or
  its check (listed in the script's A5 block); the `stat()` question is not (F-C4).
- **A6 PASS** for the checker: K5 and the PASS-sentence change, tests red on the old checker then green
  (`m3-redgreen.txt` 165 CHECK PASS, 0 CHECK FAIL; `r101-redgreen.txt` 16, 0), 25 of 25 checker-v2 mutants caught
  (`mutants-v2-r101.txt`), the gate from outside the tree on the owner's baseline: PASS, every verdict of the committed
  T-03a and T-05 runs unchanged. For the close run: 55 of 55 cells differ from the baseline, all INCONCLUSIVE (F-C1).
- **A7 PASS**: `make sim` 21/21 (a6 PASS); `make host-test` 916 and `make hero-test` 56 PASS; the T-03a rows (C1-C8,
  L1-L3, D1) are PASS in both lab runs.
- **A8**: this file, including what isolation does not cover (below).

**Mutant runs (from the committed R98 runs, one each; the unmutated close run is the green for all three):**

| Mutant | Run | FAIL rows | INCONCLUSIVE rows | pass / fail / inconclusive |
|---|---|---|---|---|
| m22 | `lab-m22-20261115T213402Z` | C9 | none | 14 / 1 / 0 |
| m23 | `lab-m23-20261115T214900Z` | I2 | C1-C9, I1, L3 | 3 / 1 / 11 |
| m24 | `lab-m24-20261115T220356Z` | I2 | none | 14 / 1 / 0 |

(`mutation.md`'s own table still says "after the stop" in its three run cells: committed evidence, not edited here.
The lead can have it filled from this table.)

## Open items
- **F-M3-3 fixed** (R101 #2): the disk-data test XORs the original first byte with 0xff, so it always differs; the old
  test with that byte forced to 0xff fails, the new one passes with 0xff, 0x00 and as it is (`r101-redgreen.txt`). The
  full suite has passed on every run since (916 tests).
- **F-M3-2 fixed** (R101 #1): the baseline and the gate hash every file below a run folder; a changed `ktrace/C6.kev`
  now fails the gate (shown red then green; no verdict changed).
- **I1's and I2's K4 "no progress", explained.** K4 asks whether the robot made progress. The `boundary_probe` and the
  `forking_controller` are deliberate test programs that do not drive, so the robot does not move and K4 is FAIL in
  the owner's baseline for I1 and I2. That is the correct reading of "this controller made no progress"; it says
  nothing about the isolation, which K5 and the lab's own row judge, and it is not a defect of either row.
- F-C1 to F-C5 above; plus: B-T02-01 (the authenticity of `serial.log`) stays a stated limit.

## What isolation does not cover
It is a tested boundary for the six listed actions, in this emulated image, not a general security property. Not
tested: any action not listed (other signals, other files, the lidar and log devices, which have no policy of their
own in this card), a process with other privileges, anything on real hardware. `signal_simd` is not demonstrated (F-C3).
The host still trusts the guest's `serial.log` as the guest's output (B-T02-01). Timing is in emulation only.

## Wording (CONTEXT section 4)
This report says "control cycles"-style facts only where the evidence says "tick" (internal records keep "tick"); a
PASS says that rule held in that row; "separate checker, frozen before the fix" and "owner-approved baseline" are the
terms used; F4 is "a second process trying to drive the motor", refused "by a QNX security policy". It does not use the
words the rules forbid. `acceptance-checks.sh` checks that mechanically on this file.

Tests: `make host-test`: PASS (916 tests, 0 skipped); `make hero-test`: PASS (56 tests, 0 skipped) (run again inside
`acceptance-checks.sh`; see its output). Skipped: none.
Tool versions and exact command lines: QNX SDP 8.0 (`sdp_version_tree` 8.0 Build 141; the owner's reading 8.0.5;
`gcc` package 12.2.0); QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), `-accel tcg`, no KVM; host Ubuntu 24.04.5 on
WSL2 (kernel 6.18.58.1); Python 3.12.3. Commands: `. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab`
and `... make sim`, outside the sandbox; the run's `commands.txt` has the QEMU line.
Hashes: (SHA-256) close lab run `serial.log` `df192c6030fa0c4b61a260e45f05f90852ee83f66ddad5ac218b0f00293bb8f7`;
`simd` `4d33a841b25ed89eb35fc0f73e6ca83163a879dd8f4657c1bd7e8086ceeecaaf`; `runner`
`3b6acaf8d36d1eb3419af98b08c3108c4b9e4539177bf1ecb8c862a231e22d12`; `lab_test`
`1002e5fb58a94f135b440efa3b24f1c1ec37d1516ec4dd61434581d8bf868b85`; `reference`
`bfe05d7bc3d5a065fa40893b1fbe9c4fcf1adfd15bc229a94413755221134b23`; `boundary_probe`
`8d7f2b2669bfbd49b5f2a0368ae54459514cac055ec85dd2169578c563cd6e69`; the sim run's `sim_test`
`d38d3cbd7df5c063fd51cc8725cc3202d970255c52cf95b5dcc74fc556c96cdf` (its `simd` and `runner` are the same two hashes);
`target/secpol/lab-policy.txt` `199d9f0bddffd23e73d09a1eebb9156f678d56f3b4f331ec6eefa11ed43f540f`;
`tests/baseline/verdicts.json` `27799f3d505b0940a5b74cdb283007bc2fe0e24c812eefb3322292a779b89fef`; `checker/check.py`
`16e86c1d44c0fc4d7bd1d6cec9c9fca407ba620f1c95c8846146fb63f98e98ee`. The other inputs' hashes are in each run's
`deploy-manifest.txt` and in the first lines of `acceptance-checks.txt`.
Commit: the runs were committed at `c4c4ec3` (lab) and `4c8e728` (sim); this report and the acceptance output are in the
commit that follows them (`git log -3`). Not pushed.
Model / effort used, and any escalation: this close session ran on Sonnet 5.5 at high effort (the owner's `/model` and
`/effort` settings at its start); the card named Opus 5.5 / xhigh for the builder, so that is a deviation, stated. No
Fable. No escalation. Earlier sessions of this card: Opus 5.5 / xhigh, and Opus 4.8 from `964b373` (`progress.md`).
Assumptions every verdict depends on: QEMU 8.2.2 under TCG (virtual time, not hardware timing); the simulated plant and
fixtures as committed; `ctl_user` uid 1000 and the `default__ctl` type as the lab image defines them (witnessed by simd,
not by the controller); the enforcing policy with its two marked hand edits (`policy-audit.md`); the PC idle during a
run; `serial.log` is the guest's own output (B-T02-01); the thresholds of `checker/thresholds.json` unchanged.
UNVERIFIED (not run or not checked): the reason the `signal_simd` scan found nothing (F-C3); the reason for the runner's
`euid_open_errno=2` (F-C5); the `stat()` result on `/dev/sim/log` and `/dev/sim/ctl` (F-C4); the close lab run under
checker-v2 with a6 accepting it (it cannot be judged until F-C1 is fixed and a lab run made); a Codex round on the
runner, F4, isolation and checker-v2 (the owner's, after this); any run on real hardware; a second-clone rebuild for
this close (the binaries were built once, at `000e00c` and `d18a945`).
Deviations from the card and open questions: (1) m23 makes I1 INCONCLUSIVE and I2 FAIL, not "I1 FAIL" (R94 #2);
(2) the stat probe not built (F-C4); (3) this session's model. Questions for the lead: how to fix F-C1 (a or b above)
and whether to make the one new `make lab` it needs in this card; whether `signal_simd` should record "not attempted"
instead of an errno, and whether I1 should then require an attempt; whether the stat probe goes in the same run.
Mistakes this round: (1) the first `host-test` after the lab run failed: a guard test refuses any committed T-03b lab run
that is not listed; I listed the new run (an addition to the test, not a change to an expectation) and the suite passed
before the commit. (2) The first a6 call and the first gate call used the sandbox's `GIT_*` variables and a mistyped path
(`T-03b/../T-05`): a6 refused (R43), the gate exited 1 on the path; both were rerun with the variables removed and the
right path, the outputs kept are the reruns. (3) I read "a6 PASS" in the pre-run expectations as likely; the run showed
the nesting problem that no host test covered.
Lessons for CLAUDE.md (owner applies): (1) a new section or line type must reach a6's grammar in the same commit that
makes lab_test print it, with a host test that runs a6 on a log containing it; (2) a probe whose fallback value looks
like a refusal must record whether the action was attempted; "refused" needs an attempt; (3) every path of a row's TEST
line, FAIL included, carries its hashes; (4) an acceptance item that needs a QNX probe goes in the pre-run record with
the probe's code, so a missing probe shows before the run, not after.
The owner's first step: read F-C1, decide fix (a) or (b), and rule whether one more `make lab` is made in this card.
