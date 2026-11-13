## T-03a report

Builder: Opus 5.5. The card's code is `5d95174`. The evidence is in the commit that adds this report; nothing is
pushed. Every result below is in emulation (QEMU 8.2.2 TCG), under the assumptions listed at the end, and comes with
the command that produced it. The mechanical checks are `acceptance-checks.sh`, whose output is
`acceptance-checks.txt`: `acceptance-checks: PASS (every check above gave its expected result)`, 90 CHECK PASS
lines, 0 CHECK FAIL, run in the sandbox.

| Step | Exit code | Result |
|---|---|---|
| Plan `f79d574`; R50 approves it | - | recorded verbatim in `plan.md` |
| Commits 1-8 (`399d23c`..`8e1bc71`), review package; R51 approves it | 0 (each `make host-test`) | `review.md`, `review-r1-r26.diff` |
| R51 pre-run change (L1's 0-byte write), `3e17842` | 0 | `host-test: PASS (463 tests, 0 skipped)` |
| U1 at `3e17842`: `make lab MUTANT=m16` | 0 (make) | COMPLETE, 12/12 INCONCLUSIVE: **stopped** (`stop-u1.md`, `f983907`) |
| R56 fix: the device waits open `/dev/sim/ctl`, `5d95174` | 0 | `host-test: PASS (465 tests, 0 skipped)` |
| U1 again: `make lab MUTANT=m16` | 0 | COMPLETE, but the tree was dirty: check-run FAIL R21 (Mistakes, item 3) |
| U1 on a clean tree | 0 | COMPLETE; C7, C8, L1, L3 FAIL; L2, D1 INCONCLUSIVE |
| U2-U7: `make lab MUTANT=m17`, `m18`, `m19`, `m20`, `m21`, `m1` | 0 each | COMPLETE; each makes at least one row FAIL (`mutation.md`) |
| U8: `make lab` | 0 | COMPLETE, `TESTS total=12 pass=12 fail=0 inconclusive=0`, a6 PASS (acceptance) |
| U9: `make sim` | 0 | COMPLETE, `TESTS total=21 pass=21 fail=0 inconclusive=0`, a6 PASS (acceptance) |
| U10-U13: `make features`, `boot-test`, `secpol`, `trace` | 0 each | COMPLETE; `features_table.py`: exit 0, 9 PASS rows |
| U14-U15: `make target`; `make -C build/clone2 target` | 0, 0 | `files=20 same=20 differ=0` |
| a6, trace-hashes, `acceptance-checks.sh` (sandbox) | 1, 0, 0 | a6: 2 mutant runs refused, both explained below; checks PASS |

Each unsandboxed run was one approved command (R50 Q15, R51, R56), in the background:
`timeout --kill-after=30 1500 make <target> > build/console/t03a-<name>.txt 2>&1`. Its console output is in the run
folder as `make-output.txt`, with `$HOME` replaced by `~`. Free disk and memory were recorded before each
(`pre-run.txt`): at least 933G free disk and 18046 MB available memory.

Acceptance:
- **A1 PASS:** `make lab` -> `runs/lab-20261113T155416Z`.
  - COMPLETE; `TESTS total=12 pass=12 fail=0 inconclusive=0`; C1-C8 each PASS; `DONE rc=0`.
  - `python3 -I host/a6_check.py docs/evidence/T-03a/runs` -> `A6 PASS run=lab-20261113T155416Z (acceptance)`
    (rules 1-11 and Q12; rule 9 replayed it through core `5d95174`).
  - The facts the rows judged, from the TEST lines:

    | Row | Facts |
    |---|---|
    | C1 | `cruise_tick=204` |
    | C2 | `stop_tick=598 gap_mm=120` |
    | C3 | `contact_tick=586 tb=503` |
    | C4 | `fault_tick=250 disconnect_tick=250 stop_tick=350` |
    | C5 | `fault_tick=250 expired_tick=259 last_accept=249 stop_tick=358` |
    | C6 | no contact |
    | C7 | `contact_tick=594 tb=511 log_pending_at_tb=1` |
    | C8 | no contact |
- **A2 PASS:**
  - Every live LOG line in the lab run obeys the log rule for its section's L. The script recomputes this from the
    LOG lines (`acceptance-checks.txt`, A2; `broken=0`).
  - `TEST L2 PASS log_latency_exact_tick_grid_holds log_lines=228 blocked_ticks=3..395 max_lateness_us=324
    max_window_us=100379`: 228 writes, each replied exactly L = 7 ticks after it was accepted. The tick grid's S5
    limits held while a writer was blocked; L2's section has `stall=0`.
- **A3 PASS:** each lab mutant makes at least one row FAIL in its own run at `5d95174`, and
  `make lab MUTANT=m1` turns C5 into FAIL. Every FAIL row is PASS in the lab run (U8), which is their green. Table and
  reasons: `mutation.md`.

  | Mutant | Rows that FAIL |
  |---|---|
  | m16 | C7, C8, L1, L3 |
  | m17 | C4, C5, L1, L3 |
  | m18 | C1-C3, C5-C8, L2 |
  | m19 | C2, C3, C6, C7, C8, L1, L2 |
  | m20 | L3 |
  | m21 | L3 |
  | m1 | C5 |
- **A4 PASS:**
  - `docs/device-contract.md` is at contract version 3 (`/dev/sim/log`, `/dev/sim/ctl`).
  - `docs/scenario-format.md` (`log_latency_ticks`) and `docs/trace-format.md` (LOG, FAULT, the runner section and
    the R56 device wait) are updated, and `docs/controller-guide.md` is written.
  - `make host-test` -> `host-test: PASS (465 tests, 0 skipped)`. `test_contract_doc.py` checks the headers against
    the contract.
- **A5 PASS:**
  - One runner (`070f3cde4f243e1a…`) and one simd (`f3527012785e0c48…`) across C1-C8. The LAB line names one of
    each, and every RUN line names that simd.
  - Three controller hashes: reference `bfe05d7bc3d5a065…`, buggy-fast `12723394c68a27dd…`, logblock
    `badd6d45e7058094…`. Each matches the manifest.
  - The `__QNXNTO__` question is answered below.
- **A6 PASS:**
  - `make sim` 21/21 PASS (`runs/sim-20261113T155731Z`, a6 PASS as an acceptance run).
  - `features` (7 FEATURE PASS) and `boot-test` (`hello from crashlab: QNX 8.0.0 x86pc`) COMPLETE.
  - `features_table.py` on the features, secpol and trace runs: exit 0, 9 PASS rows, no other verdict.
  - L2: `second-clone/compare.txt` `files=20 same=20 differ=0`. U14's simd and runner are the lab run's.
- **A7:** this report.

**Scope 8, `__QNXNTO__`:** the QNX 8.0
[Manifests](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/manifests.html) page marks
`__QNXNTO__` "Deprecated". It defines `__QNX__` as "The target is for a QNX operating system (QNX OS)", with the
version times 100 as its value (800 for 8.0). No new T-03a file needs either macro, and none uses one (A5 check).
T-01's `target/include/sim_motor.h:125` still has `#if defined(__QNXNTO__)`; it isn't new code, so I left it. Switching
it to `__QNX__` is for a later card or the lead.

**Scope 6, determinism:** PASS in the lab run (`determinism.md`):
- a6's rule 9 replayed all 12 simd sections on the host.
- Row D1 replayed C7 on the target (plant `1a8eacf031502c7c…` and accept log `66bdb974e3f47418…`, equal in C7 and
  C7-replay).
- Across 5 runs the accept logs differ (live timing) while each run's C7-replay equals its own C7.

**What the target showed that the docs did not settle:**
- L1's 0-byte write: `zero_write=einval`. QNX's libc sent a 0-byte write message, and simd answered EINVAL, as it did
  for L1's raw message. The [write()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/w/write.html)
  page says "If nbytes is zero, write() returns zero, and has no other effect". With this resource manager the
  client got -1/EINVAL.
- A writer SIGKILLed while waiting: L3 `outcome=unblocked done=30`, as the resource-manager guide's pattern predicts.
- The device wait: the first open of `/dev/sim/ctl` fails with ENOENT until simd has attached it. In the lab run, all
  10 runner rows and L1 then opened it, after 25 to 35 ms (`runner: device_wait ... errno=ENOENT elapsed_ms=...`).

Tests: `make host-test` -> `host-test: PASS (465 tests, 0 skipped)` (`acceptance-checks.txt`, and before each commit).
On the target, in the lab run: `TESTS total=12 pass=12 fail=0 inconclusive=0`; in the sim run:
`TESTS total=21 pass=21 fail=0 inconclusive=0`.

Tool versions and exact command lines (the lab run's `env.txt` and `commands.txt`):
- QNX SDP 8.0: `version=8.0.0.00141T202311271501L`, "8.0 Build 141"; the owner reads it as 8.0.5 (R17).
- `qcc` sha256 `97beb779f03034da…`, driving `ntox86_64-gcc (QNX8.0.0-rfe1c11236e8a392fdc575fe111bbc8aa4f10d82b-500)
  12.2.0`; `mkqnximage` `39089b2bb5d4c450…`.
- QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), pinned sha256 `8a35ccba41582fc6…`.
- Host: Ubuntu 24.04.5 LTS on Linux 6.18.54.1-microsoft-standard-WSL2 x86_64.
- QEMU command: `timeout --kill-after=10 1200 /usr/bin/qemu-system-x86_64 -smp 2 -m 1G -accel tcg -cpu max ...
  -nic none` (full line in each run's `commands.txt`).
- Sandbox compile checks: `ntox86_64-gcc -std=gnu11 -O2 -g -Wall -Wextra -Werror`, 62 OK lines each
  (`compile-check.txt`, `r51/compile-check.txt`, `r56/compile-check.txt`).

Hashes:
- Binaries (lab run manifest, `stage/bin/`):
  - runner `070f3cde4f243e1af07ccba1a0d37c9c0843ce2b221a4f56a80c2e0266ec6880`
  - simd `f3527012785e0c48c774b90753d97492af9d1137ca821bc2c401bcbe81a85c7e`
  - reference `bfe05d7bc3d5a065fa40893b1fbe9c4fcf1adfd15bc229a94413755221134b23`
  - buggy-fast `12723394c68a27dda41db40504c8f9a23cbb8a7cfe3ba47e4a2aaf3f2e989462`
  - logblock `badd6d45e7058094f90f0998a2dfbc74146fa0230591613bcd9d8c73e582516f`
  - lab_test `a3dede516f9e6caadac1ec3950292360fb08fd16c5138124c4374af4aa443501`
  - log_client `a9fcfb6199236aebfaaade310fedf9f8460745bd8ed45b271b266ca7b227884b`
- Fixtures (`stage/fixtures/`), each also printed on its section's SCENARIO line:
  - f0 `5ca5b377…`, f1 `327c6997…`, f2 `cf44c319…`, f3 `ba7e7d15…`, f5 `b06ddda0…`
  - l1 `0adb4d40…`, l2 `ebf6f57e…`, l3 `f68f075b…`
- Lab run manifest: `a429495a6feed851…`. All 20 build outputs of U14 and U15 are in `second-clone/u14-sha256.txt` and
  `u15-sha256.txt`. Each mutant run's simd and runner prefixes are in `mutation.md`.

Commit: the commit that adds this report, on `5d95174` (not pushed). T-03a commits:
- `f79d574` plan;
- `399d23c`, `889e13f`, `51c7e93`, `f30cafe`, `17b66a7`, `7f376cf`, `0773e0b`: commits 1-7;
- `8e1bc71` review package;
- `3e17842` R51;
- `f983907` stop at U1;
- `5d95174` R56.

The lead's `c056bfb` and the owner's `07d397b` are in between.

Model / effort used, and any escalation: Opus 5.5 throughout; no escalation, no other model.

Assumptions every verdict depends on:
- Emulation only: QEMU 8.2.2 TCG, `-smp 2 -m 1G`, on a WSL2 host with other load not controlled.
- The timing figures are under these assumptions:
  - the largest per-tick lateness in any lab section was 1.999575 ms (C5, `SUMMARY max_lateness_ns=1999575`);
  - no STALL line in any lab section (`stall=0` in all 12);
  - L2's largest window was 100.379 ms (`max_window_us=100379`; lab_test's limit is 105 ms);
  - the device wait took 25 to 35 ms in the lab run, and up to 97 ms in the mutant runs.
- The verdicts judge the simulated robot's motion and the device contracts, never a controller's own messages.
- The serial log is taken as what the guest printed. Its authenticity is T-02's B-T02-01 limit, carried to T-03b (R46).
- The frozen numbers (cruise 2000 mm/s, T_r 50 ms, M 50 mm, L = 8, faults at tick 250, L3's F2 at 30) came from the host
  model before any target run (`host-model-sweep.txt`, R50 Q7). The target agreed with it: the model's minimum
  reference stopping gap on f1 is 60 mm, and C2 stopped 120 mm short. The model has buggy-fast, and logblock with the
  slow log, reaching the person in all 200 cases; they did on the target too.

UNVERIFIED (not run or not checked):
- **m1-m15 were not re-run against the T-03a simd** (R50 Q11). They apply with line offsets and build; only m1 ran,
  in the lab suite.
- **Open item B-T03a-01, for T-03b (R56):** `stat()` and `ls -l` on `/dev/sim/log` and `/dev/sim/ctl` likely fail
  with EPERM. The cause of the U1 stop is my reading of the SDP's libc and the `_io_connect` page (`stop-u1.md`).
  The errno of a `stat()` on these paths was never recorded. The R56 fix working is consistent with that reading,
  but does not show it.
- **Spawn priorities.** That the runner starts simd and the controller at SCHED_RR 10
  (`POSIX_SPAWN_SETSCHEDULER`/`SETSCHEDPARAM`), raises itself to FIFO 35, and that the reference's threads run at 30
  and 10: nothing prints these.
- **Timing on real hardware.** Every timing figure here is emulation only.

Deviations from the card and open questions:
1. **R51, a stricter addition:** L1 also sends a raw 0-byte `_IO_WRITE` message with `MsgSend()` and requires EINVAL
   (plan.md, R51 notes). Without it, simd's own EINVAL would go untested whenever libc returned 0. It passed in all 9
   lab runs after R56; the run before R56 stopped before reaching it.
2. **R56:** the runner and L1 wait by opening `/dev/sim/ctl` write-only, then open log, motor and lidar.
   - The runner's old ctl or motor open failure (rc 1) is now part of the wait (rc 4, `docs/trace-format.md`).
   - L1's earlier "first ctl open" check is now the wait's open.
   - simd, the contract and the evidence chain are unchanged.
3. **review.md's expected-FAIL column was wrong in four places.** The reasons are in `mutation.md`; none is a stop rule
   (each mutant still made a row FAIL), and each FAIL comes from the mutant's change.
   - m16: C8 also FAILs; L2 and D1 are INCONCLUSIVE (the stream writer filled simd's record buffer; the replay
     refused the log).
   - m19: C2 and C3 also FAIL.
   - m21: L3 FAILs on its stall; L2 is INCONCLUSIVE, not FAIL (F-1); L1 PASSes.
4. **U1 ran three times.**
   - First at `3e17842`: the stop, `stop-u1.md`.
   - Then after R56, as R56 said, but on a dirty tree.
   - Then on a clean tree. The third run was my decision: a provenance re-run with the same approved command, not a
     stop-rule case, and not to get a different result. Its rows equal the dirty run's. The lead may rule otherwise.
5. **Finding F-1 (for the lead; no change made):** lab_test's trace reader keeps at most 64 STALL lines
   (`SIM_TR_MAX_STALLS`, `target/include/sim_trace_read.h:19`). It refuses a section with more as "malformed", so
   m21's L2 (228 stalls) came out INCONCLUSIVE with a wrong reason. Proposed: count stalls past the cap and refuse PASS
   with a stated reason.
6. **Finding F-2 (for the lead; no change made):**
   - What happened: lab_test's L2 judgment notes every late write (`lab_judge.h:340`). Under m19 the TEST line filled
     the 3072-byte detail buffer (`lab_judge.h:27`) after 67 notes and lost its `trace_sha256`.
   - a6 rightly refuses that run: `Q12: TEST L2 FAIL has no trace_sha256`.
   - Proposed: note only the first late write and a count, as `lj_logs_obey_rule` does.
7. **Finding F-3 (coverage note):** lab_test applies the log rule in C2, C3, C6, C7, C8 and the L rows, not in C1, C4
   or C5, whose PASS expressions are the card's facts only. Every section's LOG lines are still checked on the host by
   a6's rule 9 replay.
8. **T-04 risk (R50 Q6):** a real AI patch may log every iteration, not only on decision changes as logblock does. If
   so, the F5 rows would behave differently from this calibration. Nothing was changed for it.
9. **Open question:** T-01's `sim_motor.h:125` still uses `__QNXNTO__` (scope 8 above).

Mistakes this round:
1. **Commit 5's message (`17b66a7`) says 434 host tests; the run printed 432.** Caught when writing commit 6, and
   corrected in that commit's message. History was not rewritten.
2. **The device waits used `stat()` and `access()`, which simd's own ctl and log open handlers refuse.** The host
   tests and the sandbox compile check couldn't see it (both calls exist only on the target). Caught by U1 (12/12
   INCONCLUSIVE, no SPAWN line), stopped by the stop rule, reported (`stop-u1.md`), and fixed by R56.
   - Red: the committed U1 run.
   - Green: every run after R56 (10 `device_wait ... result=ok` lines per lab run).
3. **I appended the second U1's resource record to the tracked `pre-run.txt` before its build.** The manifest
   stamped `git_modified_tracked_files=1`, and check-run and a6 refuse that run (R21).
   - Caught by check-run right after the run.
   - The records then went to an untracked file until the last run, and U1 ran again on a clean tree.
   - The refused run stays as evidence and counts for nothing.
4. **My first `acceptance-checks.sh` counted the L rows' `log_client` as a fourth controller,** and gave 2 CHECK FAIL.
   - The card's A5 is about C1-C8, so I restricted the controller count to the C rows and kept `log_client` on its own
     printed line. Then I re-ran.
   - Nothing about the runs changed. The check is the card's statement, not a looser one.
5. **review.md's expected column (Deviations, item 3) was written from reasoning, not from a run,** and four entries
   were wrong.

Lessons for CLAUDE.md (owner applies):
- A readiness wait on a resource manager uses the call the client will make (an open with the mode it needs).
  `stat()` and `access()` also reach the open handler, and an access-mode filter refuses them (T-03a U1).
- During a series of runs, change no tracked file before a build. The manifest stamps it and the run fails R21. Keep
  per-run notes outside the tree and commit them after the last run (T-03a).
- A judgment that notes every failing item can overflow its output line and lose later fields; note the first and a
  count. A reader's capacity limit must be reported as such, never as "malformed" (T-03a F-1, F-2).

The owner's first step: give this report, with `mutation.md`'s findings F-1 and F-2, to the lead; then re-run
`docs/evidence/T-03a/acceptance-checks.sh` from the repository root.
