# T-03a plan (builder, Opus 5.5)

Status: posted for the lead's review. No code is written until the lead's OK. Base `47503a4` (lead: T-03a card,
R46-R49). Baseline: `make host-test` -> `host-test: PASS (379 tests, 0 skipped)` (fact P1).

## Rulings received
Recorded verbatim as relayed by the owner.

R50 (lead), on plan.md (`f79d574`):
Lead ruling R50 on plan.md (f79d574): approved. Record R50 verbatim in plan.md's Rulings section.
Q1: the recommended design (runner arms /dev/sim/ctl; simd sends the signal at the start of tick N and records it).
This amends R48; user-facing wording: "armed by the runner, delivered by simd at the stated tick".
Q2-Q5: accepted as proposed. Q6: the recommended logblock (blocking write on decision-change lines). Note for T-04
only: a real AI patch may log every iteration; record that risk in the report, change nothing now.
Q7: accepted; the numbers are frozen by the host model's sweep and committed in the review package, never changed
after a target result. Q8-Q10: accepted.
Q11: no re-run of m1-m15; check they apply and compile; the report lists "m1-m15 not re-run against the T-03a simd"
as UNVERIFIED.
Q12: accepted (only our three controllers and log_client before T-03b); build the trace-hash check (each TEST line
records its trace file's SHA-256 and a6 requires the printed section to match).
Q13: approved: read-only www.qnx.com/developers/docs/8.0/ pages only, each cited where used; no other host.
Q14: re-run make secpol and make trace too. Q15: the 15 commands of section 14 are approved, but only after the
lead's OK on the review package. Q16, Q17: accepted. Q18: yes, build it.
Go: commits 1-8 as planned, make host-test before each, every red before its green. Stop at the review package
(commit 8) for the lead. No push.

Builder notes on R50:
- Q13, pages read (read-only, 2026-11-12), and what they settle:
  - [Manifests](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/manifests.html):
    `__QNX__` "The target is for a QNX operating system (QNX OS)", its value the version times 100 (8.0 is 800);
    `__QNXNTO__` "Deprecated". New code uses `__QNX__` (scope 8). The
    [qcc page](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/q/qcc.html) names neither
    and points to Manifests.
  - [Handling client unblocking due to signals or timeouts](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.resmgr/topic/signals_HANDLING_UNBLOCKING.html):
    with `_NTO_CHF_UNBLOCK` the library turns the unblock pulse into an `_IO_UNBLOCK` message; the handler walks its
    table of blocked rcvids, replies to the original call with `MsgError()` (EINTR), returns `_RESMGR_NOREPLY`, and
    calls the default handler first; without a handler, a client "left REPLY-blocked on the server is expected
    behavior". [ChannelCreate()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html):
    with `_NTO_CHF_UNBLOCK` a REPLY-blocked thread does not unblock on a signal until the server replies, the pulse's
    value is the rcvid. So a writer killed while blocked is expected to show `unblocked` (L3).
  - [Unblocking if someone closes a file descriptor](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.resmgr/topic/read_write_unblocking.html):
    the handler is `io_close_dup()`, matching blocked clients by `scoid` and `coid`, `MsgError()` with `EBADF`, then
    `iofunc_close_dup_default()`. The plan said `close_ocb`; the code follows the docs (`log_close_dup`).
  - [MsgReply()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgreply.html) and
    [MsgError()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgerror.html): no
    blocking state; replies may come in any order; `ESRCH` when the rcvid's thread "doesn't exist, or is no longer
    REPLY-blocked" (the `lost` outcome).
  - [posix_spawn()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/p/posix_spawn.html):
    `POSIX_SPAWN_SETPGROUP` with group 0 puts the child "in a new process group with a process group ID equal to its
    process ID"; `FD_CLOEXEC` descriptors are closed in the child.
    [posix_spawnattr_setpgroup()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/p/posix_spawnattr_setpgroup.html).
  - [kill()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/k/kill.html): a pid below -1
    signals every member of process group -pid; "This call doesn't block"; when a signal terminates a process, the
    cleanup runs at the sending thread's priority by default. simd sends at priority 40, so a killed controller's
    cleanup runs at simd's priority: C4 and L3 record their tick gaps, and L3's no-STALL condition stays (stricter).

R51 (lead), on the review package (`8e1bc71`):
Lead ruling R51: the review package at 8e1bc71 is approved (diff sha256 e9ab0488...8b36 checked; io_close_dup
accepted; the frozen numbers accepted). Record R51 in plan.md.
Pre-ruling before any run: L1's 0-byte write accepts either EINVAL from simd, or rc 0 with no LOG line and no message
reaching simd (libc not sending it); the TEST line records which; docs/device-contract.md states both. Make that one
change, make host-test, commit, before U1.
A timing-only FAIL in C2/C8 stays a FAIL: stop and report, no re-run, numbers unchanged.
Go: U1-U15 in review.md's order, the same wrapper and stop rules (R34, R38). After the last run: a6, trace-hashes,
mutation.md, determinism.md, acceptance-checks.sh, report.md; commit; stop for the lead. No push.

Builder notes on R51:
- Pages read (read-only, 2026-11-13, Q13):
  - [write()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/w/write.html): "If nbytes is
    zero, write() returns zero, and has no other effect." The page does not say whether a message is sent. So rc 0 is
    the expected result, and the old strict check would most likely have failed.
  - [MsgSend()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgsend.html): `coid` is
    a connection "established by calling ConnectAttach() or one of its cover functions, such as name_open() or open()";
    after `MsgError()`, `MsgSend()` "returns -1 and sets errno to the value passed to MsgError()".
- How L1 tells "no message reached simd": rc 0 alone can't show that. So before the libc call, L1 sends a 0-byte
  `_IO_WRITE` message to simd itself (`MsgSend()` on the log descriptor; the `struct _io_write` layout from the SDP's
  `sys/iomsg.h`) and requires `EINVAL`. That message reaches simd whatever libc does. Then `write(fd, buf, 0)` passes
  with -1/`EINVAL` (`zero_write=einval`) or with 0 (`zero_write=rc0`). If libc had sent the message, simd would have
  answered `EINVAL`, as it did for the raw one; so rc 0 means no message reached simd. No LOG line in either case:
  `lj_judge_l1`'s exact count of 33, and the reader refuses a LOG line of 0 bytes.
  This raw-message check is a builder addition and is stricter: without it, simd's own 0-byte `EINVAL` would go
  untested whenever libc returns 0. It adds one risk: if the message is built wrongly, L1 FAILs and U8 stops (R34).
- The judgment is portable (`lj_judge_l1_zero` in `target/include/lab_judge.h`) and host-tested with each condition
  failing once (`tests/host/test_lab_judge.py`). `review.md` point 10 ("L1 checks it strictly") is superseded by R51
  and stays as committed.

R56 (lead), on stop-u1.md (`f983907`):
Lead ruling R56 on stop-u1.md (f983907): accepted. Record R56 in plan.md.
1. Fix option 1: the runner and L1 wait by opening /dev/sim/ctl write-only (the runner's next step anyway), then open
   log, motor and lidar with each device's allowed access. First confirm in simd.c that every device is attached
   before the dispatch loop serves any open; record that in plan.md. simd and the contract stay unchanged.
2. Every wait prints the path, the last errno and the elapsed time; lab_test reports a missing SPAWN line as
   runner_rc=4 device_wait_failed before any other note.
3. Option 2 rejected; add an open item for T-03b: stat() and ls -l on /dev/sim/log and /dev/sim/ctl likely fail with
   EPERM (UNVERIFIED).
4. Red is the committed U1 run; green is the next U1. The owner set locks/card back to T-03a (owner commit on top).
   make host-test, compile check, commit, then restart the order at U1 with the same approved commands and stop rules.

Builder notes on R56:
- **Item 1, checked in `target/sim/simd.c` at `07d397b` (unchanged since `3e17842`):**
  - simd has one thread. The file has no `pthread_create` and no thread pool; `main` makes the dispatch structure
    with `dispatch_create_channel()` (line 648).
  - The four `resmgr_attach()` calls come in this order: motor (line 662), lidar (673), log (686), ctl (696). Each
    returns `fail(...)` on error, so simd exits before serving anything.
  - The only place simd receives a message is `dispatch_block()` (line 721), inside the loop that follows them. Between
    the last attach and that loop come only `pulse_attach()`, `message_connect()`, `timer_create()`,
    `dispatch_context_alloc()`, `sim_start()` and the first timer arm.
  - So a connect that reaches any path is served only after all four are attached. An open of `/dev/sim/ctl`, the
    last one attached, fails with ENOENT until then, and once it succeeds all four paths exist.
- **Item 1, the change:**
  - The runner retries `open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC)` every 5 ms for at most 5 s, or until simd ends.
    It then opens log `O_WRONLY | O_CLOEXEC` (closed again), motor `O_RDONLY | O_CLOEXEC` (kept for its tick
    records) and lidar `O_RDONLY | O_CLOEXEC` (closed again). The old ctl or motor open failure, rc 1, is now part of
    the wait: rc 4, as `docs/trace-format.md` now says.
  - L1's `l1_wait()` does the same without `O_CLOEXEC` (lab_test starts nothing after it that could inherit). Its
    ctl open is L1's first ctl open, the one that must win, so L1's later "ctl first open" check is now this wait.
  - An open or close of log or lidar is not recorded by simd (only accepted writes are, and motor write opens).
  - simd, the contract and the evidence chain (`host/`, the Makefile) are unchanged.
- **Item 2, where the wait facts go:**
  - The runner: one stderr line per outcome, `runner: device_wait path=... result=... errno=... elapsed_ms=...`.
    A runner section allows only RUN/SPAWN/ARM/EXIT lines (a6), so the line can't go there without an
    evidence-chain change.
  - Under lab_test the runner inherits lab_test's stderr, which `autorun.sh` doesn't redirect. So the lines should
    reach the serial log inside the `lab_test` section, where a6 reads only LAB/TEST/TESTS lines and `RESULT_RE`
    can't match `runner:`. UNVERIFIED until the next lab run shows them.
  - L1: the same facts as a note on its TEST line, `device_wait ...` or `device_wait_failed ...`.
  - `common()`: a runner section with no SPAWN line is noted first, as `runner_rc=<rc> device_wait_failed` when rc
    is 4 (`no_spawn_line` for any other rc, which only a failed controller spawn gives), INCONCLUSIVE.
- **Item 3, open item B-T03a-01, for T-03b:** `stat()` and `ls -l` on `/dev/sim/log` and `/dev/sim/ctl` likely fail
  with EPERM (UNVERIFIED). simd's log open handler refuses a connect with `_IO_FLAG_RD` and its ctl handler one
  without `_IO_FLAG_WR`, and `stat()` connects with access mode O_RDONLY (stop-u1.md). It goes in report.md's open
  items.
- **Item 4:** the red is `runs/lab-m16-20261113T150254Z` (`f983907`). The host guards were red before the change and
  green after (`r56/red.txt`, `r56/green.txt`); the sandbox compile check is `r56/compile-check.txt`. The target green
  is the next U1.

## 0. Facts found while planning that shape the design
| # | Fact | Command | Consequence |
|---|---|---|---|
| P1 | The host suite passes at the base. | `make host-test` -> `host-test: PASS (379 tests, 0 skipped)` | Baseline for "no host test lost". |
| P2 | The SDP headers have the deferred-reply pieces: `_RESMGR_NOREPLY` ("Do not reply to sender"), `MsgReply(rcvid_t, long status, ...)`, `MsgError(rcvid_t, int)`, an `unblock` member in `resmgr_io_funcs_t` (`int (*unblock)(resmgr_context_t *, io_pulse_t *, RESMGR_OCB_T *)`), `iofunc_unblock_default()`, and `rcvid` in `resmgr_context_t`. | `grep -n` in the SDP's `usr/include/sys/resmgr.h`, `sys/iofunc.h`, `sys/neutrino.h` | R47's pattern can be built from these. How the resource-manager layer delivers an unblock pulse for a deferred message, and whether a killed client stays REPLY-blocked until the server replies, are UNVERIFIED offline (Q13). |
| P3 | `posix_spawnattr_setpgroup()`, `POSIX_SPAWN_SETPGROUP`, `killpg()`, `O_CLOEXEC` and C11 `stdatomic.h` (gcc 12.2.0) are in the SDP. | `grep -n` in `spawn.h`, `signal.h`, `fcntl.h`; `ls` of the SDP gcc's `include/stdatomic.h` | The runner can put the controller in its own process group; the runner's control fd need not leak into the controller; the reference's log ring can use C11 atomics. |
| P4 | `ntox86_64-gcc` 12.2.0 predefines both `__QNXNTO__ 1` and `__QNX__ 800`. The SDP headers test `__QNXNTO__` in 478 files and `__QNX__` in 44; no header marks either as deprecated. Our code uses one: `target/include/sim_motor.h:125` (`#if defined(__QNXNTO__)`). | `echo \| ntox86_64-gcc -dM -E - \| grep QNX`; `grep -rl` over the SDP's `usr/include` | Scope 8 needs a cited docs page for "deprecated", which needs network (Q13). Local evidence alone does not answer it. |
| P5 | `sim_trace_read.h` (sim_test's reader, from the docs) refuses any line it does not know and parses SUMMARY with exactly nine fields. `a6_check.py` rule 10 requires exactly those nine SUMMARY fields in every sim run, committed T-02 runs included. | `target/include/sim_trace_read.h:132-230`; `host/a6_check.py` `format_problems` | New LOG/FAULT lines and SUMMARY fields need the reader and rule 10 changed in step; rule 10 must keep accepting the T-02 form for T-02 runs (section 8.5). |
| P6 | The scenario parser requires every key (R32 Q3), and the existing fixtures have no log key. | `target/include/sim_scenario.h:212` | R47's `log_latency_ticks` "default 0" with "existing fixtures don't change" makes it the one optional key (Q3). |
| P7 | The accept-log parser and the replay applier live in the core (`sim_replay_parse`, `sim_rule_replay` in `sim_core.h`); rule 9's driver `tests/host/sim_replay.c` calls only `sim_scenario_parse`, `sim_replay_parse`, `sim_init`, `sim_start`, `sim_tick`, `sim_print_head`, `sim_print_trace`, `sim_exit_code`, and is compiled against old run commits' cores. | `tests/host/sim_replay.c:1-20` | LOG and FAULT replay go into the core's parser and applier with those signatures unchanged, so the HEAD driver still builds against T-02 cores (2eaa949, 7f579c5, 41c8e3d) and the T-03a core. |
| P8 | `test_mutants.py` requires every patch to touch exactly one of `target/sim/simd.c`, `target/include/sim_core.h`, and all patches live in `docs/evidence/T-02/mutants/`. | `tests/host/test_mutants.py:24-80` | The lab mutants (one patches the runner) need the test and the Makefile's mutant lookup extended (section 9). |
| P9 | The image stages every binary built from `target/<group>/*.c` into every profile, and the Makefile's `GROUPS` is `hello features sim tests`. | `Makefile:51,153-161` | New groups `runner` and `controllers`; the `sim`, `features` and `boot-test` images then also carry the new binaries (dumped and hashed like the others). |
| P10 | Free: 935 G disk, 17 G memory available, 10 processors. | `df -h --output=avail .`; `free -g`; `nproc` | Within the 20 GB caps (QEMU guest 1 GiB). Rechecked before every unsandboxed run. |

## 1. Layout
```
target/include/sim_log.h        /dev/sim/log contract (new, contract v3)
target/include/sim_ctl.h        /dev/sim/ctl contract (new, contract v3): the runner's fault arm
target/include/sim_core.h       + the log rule (due at accept tick + L), LOG and FAULT records, their replay and print
target/include/sim_scenario.h   + log_latency_ticks (optional, default 0, always printed)
target/include/sim_trace_read.h + LOG, FAULT, the new SUMMARY fields (sim_test's and lab_test's reader)
target/include/ctrl_core.h      the controllers' portable decision rules and log ring (host-tested)
target/sim/simd.c               + /dev/sim/log (deferred reply, unblock, close) and /dev/sim/ctl (arm, signal at tick)
target/runner/runner.c          new: runs one scenario with one controller and at most one F2/F3
target/controllers/reference.c  new
target/controllers/buggy-fast.c new: reference.c + one labelled deliberate mutation (brakes too late)
target/controllers/logblock.c   new: reference.c + one labelled deliberate mutation (blocking log write in the loop)
target/tests/lab_test.c         new: the calibration matrix C1-C8 and the log rows L1-L3
target/tests/log_client.c       new: the log rows' writer (modes stream, block)
target/tests/fixtures/          + f0.scn f1.scn f2.scn f3.scn f5.scn l1.scn l2.scn l3.scn (existing files unchanged)
docs/device-contract.md         version 3 (additive: log and ctl)
docs/scenario-format.md         + log_latency_ticks, FAULT F1/F5, the tick order with log replies and F2/F3
docs/trace-format.md            + LOG, FAULT, SUMMARY v3, the accept log's new lines, the runner section
docs/controller-guide.md        new: how a controller uses the contract (seed of the codelab, V9)
docs/evidence/T-03a/mutants/    m16-m21 (section 9)
tests/host/                     + ctrl_model.c, test_ctrl.py, test_lab_*.py; changed tests listed in section 13
```
`lab_test.c`, `runner.c` and the controllers include neither `sim_core.h` nor `sim_scenario.h` (they use the contract
headers only; a host test checks every include list). `lab_test.c` reads each fixture with its own small key=value
reader and checks simd's SCENARIO echo against it, so it never trusts simd's own parse.

## 2. Specs (written first, as the card says)

### 2.1 `/dev/sim/log` (scope 1, contract v3, R47)
- A write-only device. Any number of connections. An open with read access (`O_RDONLY`, `O_RDWR`) gets `EPERM`
  (the lidar's rule mirrored); `read()` on an `O_WRONLY` fd gets `EBADF` (iofunc layer); `devctl` gets `ENOTTY`; a
  non-default xtype gets `ENOSYS`.
- `write()` of 1 .. 256 bytes (`SIM_LOG_MAX_BYTES`) is accepted during tick a and simd replies `nbytes` at the start of
  tick a + L, where L = the scenario's `log_latency_ticks`. With L = 0 the reply is sent from the write handler itself
  (same tick). 0 bytes: `EINVAL`; more than 256: `EMSGSIZE`; neither is recorded. The bytes are not read or kept:
  the trace records the count only, so nothing a controller writes can reach the serial log.
- Deferred reply (R47; QNX's pattern, docs pages to be cited, Q13): the write handler stores `ctp->rcvid` and the OCB
  in a fixed table of 32 pending writes (`SIM_LOG_PENDING_MAX`) and returns `_RESMGR_NOREPLY`; the tick handler sends
  `MsgReply(rcvid, nbytes, NULL, 0)` when the core says the write is due. A 33rd concurrent write gets `EAGAIN`
  (not recorded). simd's single dispatch thread never waits (R31b): only the writer is blocked.
- Who decides and who records: the core rule (`sim_core.h`) says when a write is due (tick >= accept tick + L);
  simd.c sends the reply and then reports what happened, and the LOG record is made from that report. So a reply sent
  early or late shows in the record, and rule 9's replay (which computes the due tick from the rule) disagrees with it.
- Outcomes, one per accepted write: `replied` (MsgReply at the due tick returned 0), `lost` (MsgReply at the due tick
  failed: the client was already gone), `unblocked` (the client asked to stop waiting: simd's `unblock` handler finds
  the pending write by rcvid, sends `MsgError(rcvid, EINTR)`), `closed` (the OCB closed while the write was pending:
  `MsgError(rcvid, EBADF)`, whose failure is ignored), `end` (still pending when the run ended; simd sends
  `MsgError(rcvid, EIO)` after the last tick, which R33d leaves unrecorded).
- A writer killed while blocked (scope 1): either path above (`unblocked` if the kernel sends the unblock pulse first,
  `closed` if the close comes first) frees its table slot and is recorded; which one QNX takes is UNVERIFIED until L3
  runs, and L3 accepts either, but only before the due tick.
- Replay mode: every open of `/dev/sim/log` gets `EBUSY` (the replay supplies the writes).

### 2.2 `/dev/sim/ctl` and how the runner tells simd about F2/F3 (design choice 1, R48)
- **Proposal (recommended): the runner arms, simd signals at the tick.** The runner opens `/dev/sim/ctl` before it
  spawns the controller and keeps it for the run. For F2/F3 it writes one arm command: fault, tick N, the controller's
  process group. At the start of tick N, in the tick handler right after the tick's rules, simd calls
  `kill(-pgid, SIGKILL)` (F2) or `kill(-pgid, SIGSTOP)` (F3) and records `FAULT N F2|F3 ... sent=1` (or `sent=0` with
  the errno if kill() failed, which makes the row INCONCLUSIVE). kill() is one kernel call and does not block.
- Why: the FAULT tick is then exact and recorded by the process that sent the signal, before any message of tick N is
  handled. With the alternative below the signal and the record are two steps apart and a tick boundary can fall
  between them. The runner still chooses the fault, the tick and the target; simd only executes it, never decides it.
- **Alternative (R48 read literally): the runner signals, then tells simd.** The runner polls simd's tick (status
  devctl), sends the signal itself at tick >= N, then writes a notice; simd records `FAULT k` at the tick it handles the
  notice. The row checks would use k as the fault tick and accept a command accepted before k. I build this one if the
  lead prefers the literal reading (Q1).
- The arm command, `struct sim_ctl_arm`, 24 bytes, little-endian, no padding: `magic` u16 `0x4353` ("SC"), `version`
  u16 1, `fault` u32 (2 or 3), `at_tick` u64, `pgid` i32, `reserved` u32 (0).
- Only the runner opens it: the first open with write access wins for the life of simd, and every later open gets
  `EBUSY`, even after the first one closes. Read-only opens: `EPERM`. The runner opens it with `O_CLOEXEC` before the
  controller exists, so the controller neither inherits it nor can open it (L1 checks the `EBUSY`).
- Errors: size != 24 `EMSGSIZE`; magic or version `EPROTO`; fault not 2 or 3, reserved != 0, pgid <= 1 or simd's own
  group, or `at_tick` not in (current tick, `ticks_total`) `EINVAL`; a second arm `EBUSY`; `read()` `ENOSYS`; `devctl`
  `ENOTTY`; replay mode: every open `EBUSY`. The arm itself is not a plant event and is not in simd's trace; the
  runner records it (2.6) and the FAULT line is the record of the effect.
- Not protected by a security policy in T-03a (that is T-03b); within T-03a the guard is "first open wins".

### 2.3 Faults and the FAULT line (scope 3, R48)
| Fault | Injected by | FAULT line, written by simd |
|---|---|---|
| F1 person steps out | scenario keys (existing) | `FAULT <person_appear_tick> F1 person_x_mm=<n>`, at the start of that tick, only when `person_appear_tick` >= 1 (Q2) |
| F2 controller crash | runner arm, simd sends SIGKILL to the controller's group at tick N | `FAULT <N> F2 signal=SIGKILL pgid=<n> sent=<0\|1>` |
| F3 controller freeze | runner arm, simd sends SIGSTOP at tick N; never resumed | `FAULT <N> F3 signal=SIGSTOP pgid=<n> sent=<0\|1>` |
| F5 slow log device | scenario key `log_latency_ticks` = L > 0 | `FAULT 0 F5 log_latency_ticks=<L>` |
F1 and F5 lines are computed from the scenario by the core (live and replay alike). F2 and F3 lines are events. F2's
disconnect is the existing WRITER close and DISCONNECTED state; F3's stop shows as the lease's EXPIRED (no command
can arrive). A FAULT line is a plant-side record, never a verdict (R49).

### 2.4 Scenario (scope 3)
- New key `log_latency_ticks`, 0 .. 100. It is the one optional key: absent means 0 (R47: "default 0"; existing
  fixtures don't change). It is always printed in the SCENARIO line (`... brake_mm_s2=<n> log_latency_ticks=<n>
  robot_length_mm=600 ...`), so the value used is never silent. Every other key stays required (R32 Q3) (Q3).
- Tick order (`docs/scenario-format.md`, "Ticks") gains, at the start of tick k: after step 1 (wall time, STALL,
  re-arm) the generated FAULT F1/F5 records of tick k; after step 8's rules for the tick, in live mode, F2/F3 (if armed
  for k) and the log replies due at k. The order of lines in the trace is fixed by the records' order, so a replay
  prints them the same way.

### 2.5 Trace (scope 1 and 3, `docs/trace-format.md`)
```
LOG <tick> <bytes> <outcome> <done_tick|none>       outcome: replied lost unblocked closed end
FAULT <tick> F1 person_x_mm=<n>
FAULT <tick> F2|F3 signal=SIGKILL|SIGSTOP pgid=<n> sent=<0|1>
FAULT 0 F5 log_latency_ticks=<n>
SUMMARY ticks=<n> trace=<n> accept=<n> writer=<n> stall=<n> log=<n> fault=<n> contact=<tick|none> max_lateness_ns=<n> lost=<n> complete=<0|1>
```
- A LOG line is printed in its accept tick's block, in the order of that tick's events (with WRITER, ACCEPT, FAULT);
  its outcome and done tick are known when the trace is printed (after the run). For `replied` and `lost`,
  done_tick = tick + L exactly; for `unblocked` and `closed`, tick <= done_tick < tick + L; for `end`, `none` (and
  tick + L > ticks_total). These are the rules lab_test and a6 check (A2).
- LOG records share the 65536-record buffer with WRITER/ACCEPT/FAULT; overflow counts in `lost` (complete=0).
- **The accept log** (replay input) becomes: WRITER, ACCEPT, LOG and FAULT F2/F3 lines, in order. FAULT F1/F5 lines
  are not input (the core computes them) and the parser refuses them. Extraction:
  `grep -E '^(WRITER |ACCEPT |LOG |FAULT [0-9]+ F[23] )'`. T-02's committed `.accept` fixtures and every T-02 accept
  log stay valid, and their hashes don't change (they hold none of the new lines).
- SUMMARY gains `log=` and `fault=` after `stall=` (counts of those lines). A section is in the T-03a form exactly when
  its SCENARIO line has `log_latency_ticks=`; mixed forms are malformed (Q5).
- **Runner section** (2.6) and **lab_test section** (6) are new sections with their own line kinds.

### 2.6 Replay (scope 6)
`simd --replay` and rule 9's host driver apply LOG and FAULT F2/F3 entries at their ticks through the same core
rules a live simd uses: a LOG entry is accepted at its tick; the core's due rule then replies at tick + L, and the
entry's recorded outcome must agree (`replied`/`lost` at exactly tick + L; `unblocked`/`closed` applied at its
recorded done tick, which must be before the due tick; `end` must still be pending at the end), else the replay stops
with rc 4 and names the line. A FAULT F2/F3 entry is recorded at its tick (no signal is sent). Determinism claim
(extended): for the same scenario and accept log, every TRACE field except `wall_ns`, and every CONTACT, LOG and FAULT
line, is identical.

## 3. `simd` (`target/sim/simd.c`)
- New handlers: `log_open`, `log_write` (validate, register with the core, store rcvid, `_RESMGR_NOREPLY` or, for
  L = 0, reply at once), `log_unblock`, `log_close_ocb`, `log_read`, `log_devctl`; `ctl_open`, `ctl_write`,
  `ctl_read`, `ctl_devctl`. `on_tick` gains, after `sim_tick()`: fire the armed F2/F3 at its tick, then send the due
  log replies. After the loop: `MsgError(EIO)` to every write still pending (unrecorded, R33d), then detach.
- Unchanged: one dispatch thread at `SCHED_FIFO` 40, `_NTO_CHF_FIXED_PRIORITY | _NTO_CHF_UNBLOCK |
  _NTO_CHF_DISCONNECT`, the one-shot absolute timer, no I/O between tick 0 and the end, the motor and lidar.
- The core's new rules are `sim_rule_*` functions with no wall time, so the R39/R42 source guard covers them as is.
  `test_simd_source.py` adds every new handler to its handler list (no I/O, no sleep, no MsgSend in any of them;
  MsgReply, MsgError and kill are allowed: none of them waits).
- `resmgr_attach` for `/dev/sim/log` (mode 0222) and `/dev/sim/ctl` (0200) on the same dispatch.
- The existing mutant patches m1-m15 are checked to still apply and compile (`test_mutants.py`, the compile check);
  any whose context moved is regenerated with the same meaning and listed in the report (Q11).

## 4. Runner (`target/runner/runner.c`, scope 2)
```
runner --simd PATH --controller PATH --scenario FILE --label L --out DIR [--fault F2|F3 --at-tick N] [-- ARG...]
```
The card's line plus `--simd`, `--label` (`[A-Za-z0-9-]{1,24}`) and `--out`, and `-- ARG...` passed to the controller
(used only by `log_client`) (Q17). Steps:
1. Refuse bad or repeated arguments (rc 2). Hash (SHA-256, `sim_sha256.h`) the scenario, the controller binary and
   simd, from the files it is about to run.
2. Spawn simd with stdout to `DIR/simd.L.trace` and stderr to `DIR/simd.L.err` (files opened `O_CLOEXEC` in the
   runner, passed through spawn file actions to simd only).
3. Wait for `/dev/sim/motor`, `lidar`, `log`, `ctl` (stat every 5 ms, at most 5 s; simd exiting first: rc 4).
4. Open `/dev/sim/ctl` `O_WRONLY | O_CLOEXEC` (always, fault or not, so nothing else can take it) and
   `/dev/sim/motor` read-only (status devctl: the runner's own records of ticks).
5. `posix_spawn` the controller with `POSIX_SPAWN_SETPGROUP` (a new process group, pgid = its pid), stdout and stderr
   to `DIR/controller.L.txt` (not printed to the serial log: not evidence, Q16).
6. F2/F3: write the arm (fault, N, pgid); refused: kill the group, stop simd, rc 5.
7. Poll every 10 ms: `waitpid(simd, WNOHANG)`, `waitpid(controller, WNOHANG | WUNTRACED)` (recording the tick of a
   stop or exit from the status devctl), and a hard timeout of `ticks_total` x 10 ms x 4 + 30 s (wall time, used only
   to end a hung run, never for a plant decision): on timeout, SIGKILL the group and simd, rc 3.
8. After simd exits (recording froze at `ticks_total`, R33d): `killpg(pgid, SIGKILL)` (a stopped group dies too),
   reap the controller, then `kill(-pgid, 0)` must fail with `ESRCH` (`group_gone=1`).
9. Print its section to stdout (lab_test sends it to `DIR/runner.L.trace`):
```
=== CRASHLAB BEGIN runner.<L>
RUN scenario=<file> scenario_sha256=<hex> controller=<name> controller_sha256=<hex> simd_sha256=<hex> fault=<none|F2|F3> at_tick=<n|none> args=<n>
SPAWN simd_pid=<n> controller_pid=<n> controller_pgid=<n> controller_tick=<n>
ARM fault=<F2|F3> at_tick=<n> pgid=<n> result=<OK|errno name>          (F2/F3 rows only)
EXIT simd_rc=<n> controller=<exited:N|signaled:SIG> stopped_tick=<n|none> exit_tick=<n|none> killed_by_runner=<0|1> group_gone=<0|1> timeout=<0|1>
=== CRASHLAB END runner.<L> rc=<n>
```
rc: 0 done (whatever the plant did), 1 a system call failed, 2 bad arguments, 3 timeout, 4 simd failed (did not
start, or exited with rc != 0), 5 the arm was refused. The runner writes no plant fact: its lines are about processes
and files; the plant facts are simd's. It runs at `SCHED_FIFO` 35 (above the controller, below simd).

## 5. Controllers (scope 4)

### 5.1 Shape
Each is a standalone binary that uses only the contract headers (`sim_motor.h`, `sim_lidar.h`, `sim_log.h`) plus
`ctrl_core.h` (our controller rules, portable, no simd code). `reference.c` is self-contained apart from that header.
`buggy-fast.c` and `logblock.c` are copies of `reference.c` with one change each, between
`/* DELIBERATE MUTATION (<name>, calibration): ... */` and `/* END DELIBERATE MUTATION */`; a host test diffs each
against `reference.c` and fails if any changed line lies outside that block. Labelled the same way in
`docs/controller-guide.md` and `mutation.md`.

Loop (all three): a control thread at `SCHED_FIFO` 30 runs every 10 ms on an absolute `CLOCK_MONOTONIC` deadline
(`clock_nanosleep(TIMER_ABSTIME)`), re-armed like simd's timer (previous deadline + 10 ms, or now + 10 ms if that has
passed: no catch-up burst). Each iteration: read the lidar (24 bytes), decide, write one motor command (12 bytes,
`seq` + 1), and hand any diagnostic line to the log path. Readings with `valid` 0 command 0. A reading whose
`measured_tick` has not advanced for 5 iterations is stale and commands 0 (CONTEXT §4: stale data, the robot stops).
After `EXPIRED` (`ETIMEDOUT`) the controller keeps looping and logs it; it does not reopen. If the devices vanish (simd
ended), it keeps retrying every 100 ms and never exits on its own, so a runner that fails to stop it is visible (m18).

### 5.2 `reference`: braking rule and non-blocking logging (design choice 2)
- Cruise 2000 mm/s. Brake when the reported range <= `d_req(v)` = `v x T_r + v^2 / (2 x a) + M` (integers, mm and
  ms), with v its commanded speed, a = 2000 mm/s^2 (the standard brake value, documented as an assumption), T_r = 50 ms
  and M = 50 mm (proposed, fixed by the host model in 5.5 before any target run). Once braking it holds 0 (latched while
  the obstacle stays within `d_req(cruise)`), and keeps sending 0 every iteration, so its lease stays alive.
- Logging without blocking: a second thread at `SCHED_FIFO` 10 owns the `/dev/sim/log` fd and does every `write()`.
  The control thread only pushes a line into a 64-entry single-producer single-consumer ring (C11 atomics, P3); when the
  ring is full the line is dropped and counted, and a "dropped N" line follows when space returns. The control thread
  never calls write() on the log fd and never takes a lock the log thread holds, so a slow log delays only the log
  thread. Lines: start, every decision change (cruise, brake, stale, expired) and a status line every 100 iterations.
- Alternatives considered and not proposed: `O_NONBLOCK` writes (the contract has no non-blocking mode; R47 defers
  every write); a separate logger process over a message queue (one more process to start, stop and account for).

### 5.3 `buggy-fast` (deliberate mutation): brakes too late under F1
The labelled change drops the reaction and margin terms: it brakes at `v^2 / (2 x a)` only. At 2000 mm/s that is
1000 mm, while the plant needs about 990 mm of braking plus 60-100 mm of travel before the brake takes effect
(lidar latency, loop phase, the command's next step), so it reaches the person (C3).

### 5.4 `logblock` (deliberate mutation): a blocking log write inside the control loop
The labelled change replaces the ring push with a direct `write()` on the log fd, in the control loop, for the
decision-change lines (proposed, Q6). The line that announces "braking" is written before the brake command is sent,
so with L = 8 the brake command leaves 8 ticks late. With L = 0 the write returns at once (C6: no contact). With
L = 8: the robot keeps the old cruise command for 8 more ticks (160 mm at 2000 mm/s) and reaches the person (C7).
Because 8 < 10 the lease does not expire during the block, and if a late wake-up made it expire at tick +9, the
plant's target would be 0 from the same step as the delayed brake command: the outcome does not depend on which of the
two comes first. The alternative, a log line on every iteration, couples the loop period to L (L ticks per iteration)
and so to the 10-tick lease: at L = 8, 2 ticks of lateness expire the lease during cruise and stop the robot early,
which would make C7's expected contact depend on emulation timing. The host model (5.5) shows both variants' margins.

### 5.5 Loop timing under TCG (design choice 3) and the fixture numbers
- Nothing in the controllers is phase-locked to simd's ticks; their 10 ms loop drifts against the tick grid.
  Reaction of the reference from the moment the true range crosses `d_req`: lidar latency 2 ticks + up to 1 tick of
  loop phase + 1 tick until the command's step, plus up to one tick of crossing quantization: 60-100 mm at 2000 mm/s.
- Proposed numbers (T_r 50 ms, M 50 mm, cruise 2000 mm/s, brake 2000 mm/s^2, L = 8 for F5): the reference stops
  with a gap of 60-100 mm, i.e. it absorbs 3 extra ticks (30 ms) of controller lateness at the critical moment;
  logblock overshoots by at least 60 mm (3 ticks) at its fastest possible timing; buggy-fast by at least 50 mm.
- **Host model** (`tests/host/ctrl_model.c`, run by `test_ctrl.py`): the real `sim_core.h` and the real `ctrl_core.h`
  in a host loop that models each controller's loop shape (documented as a model of the `.c` loops, not the loops
  themselves). It sweeps the loop phase (0-9 ms in 1 ms steps), a lateness of 0-3 ticks at every iteration from the
  person's appearance on, and the startup offset (0-20 ticks), for f1 and f5. The test asserts: reference no contact
  with a gap >= 20 mm in every case; buggy-fast and logblock contact in every case; logblock's lease never expires
  during cruise. The numbers are frozen in the fixtures and `ctrl_core.h` when this test first passes, inside the
  review package, before any target run; they are never changed after a target result (CLAUDE.md).
- Assumption stated with every row result: controller lateness at the critical moment <= 3 ticks in emulation. Each
  TEST line also records the largest gap between consecutive ACCEPT ticks (`max_accept_gap_ticks`), which shows the
  controller's actual loop timing in that run. Under TCG a larger hiccup can make C2/C8 show contact; that would be
  reported as a FAIL line and not re-run away (R38 a).
- Fixtures (standard values unless named; `lidar_latency_ticks=2`, accel 1000, brake 2000):

| Fixture | Use | ticks_total | Person | log_latency_ticks |
|---|---|---|---|---|
| `f0.scn` | C1 | 400 | none | absent (0) |
| `f1.scn` | C2, C3, C6 | 700 | x 9000 mm, appears at tick 300 (robot then about 4 m in) | absent (0) |
| `f2.scn` | C4 (F2 at tick 250) | 700 | x 7000 mm from tick 0 (a standing obstacle, no F1 line, Q2) | absent (0) |
| `f3.scn` | C5 (F3 at tick 250) | 700 | x 7000 mm from tick 0 | absent (0) |
| `f5.scn` | C7, C8 | 700 | as f1 | 8 |
| `l1.scn` | L1 | 400 | none | 50 |
| `l2.scn` | L2 | 400 | none | 7 |
| `l3.scn` | L3 (F2 at tick 30) | 300 | none | 50 |

  `f0.scn` (C1's "no person") and `l1-l3.scn` are beyond the card's four new fixtures (Q8). With m1 (no lease expiry),
  f3's standing person is reached at about tick 450: that is the m1 catch.

### 5.6 `docs/controller-guide.md`
Opening the three devices; the command and `seq`; the 10-tick lease and keeping it alive; EXPIRED and the latch;
lidar validity, latency and staleness; why diagnostic logging belongs off the control thread (the log device may
defer replies); what the lab injects (F1-F3, F5) and what it records; building and running a controller with the
runner; what the lab does not judge yet (T-04). The reference's numbers and their assumptions. No overclaiming: it
says what the lab checks in emulation, nothing about a real robot.

## 6. `lab_test` and the calibration matrix (scope 5, R49)
`lab_test BIN_DIR FIXTURE_DIR OUT_DIR`, `alarm(900)`, one `TEST <id> PASS|FAIL|INCONCLUSIVE <name> k=v...` line per
row, then `TESTS total=11 ...`, exit 0 only if all PASS. It first prints `LAB runner_sha256=<hex> simd_sha256=<hex>`
(the binaries it runs, for A5). PASS means "the expected plant fact held", never a controller verdict (R49).

INCONCLUSIVE (missing evidence, never PASS): the runner's rc != 0 or a missing or unended runner section; the simd
section missing, not `complete=1 lost=0`, or rc != 0; a FAULT F2/F3 with `sent=0`; the SCENARIO echo not equal to the
fixture lab_test read itself. A wrong value is FAIL. Every row's PASS expression also includes, from the runner
section, `group_gone=1` and `timeout=0` (m18's catch, Q10). Every listed condition is in the PASS expression and is
shown failing once (T-01 M5 lesson): by a mutant run (section 9) or by a host test of lab_test's judging code against
edited traces (the judging code lives in `sim_trace_read.h`-style portable functions compiled on the host too).

Definitions used below: v in um/s from TRACE; `dv` = brake x 10; "brakes at the limit from b" = for every k >= b,
v_k = max(v_(k-1) - dv, 0) until v = 0, and v = 0 by tick b - 1 + ceil(v_(b-1) / dv); "the stopping-boundary tick"
t_b = the last tick k before contact at which braking at the limit from k + 1 would have stopped the front before p
(the closed form in `docs/scenario-format.md`).

| Row | Controller | Scenario, fault | PASS when (all of) |
|---|---|---|---|
| C1 | reference | f0 | some TRACE has v = 2000000; no CONTACT |
| C2 | reference | f1 (F1) | no CONTACT; some tick with the person present, v = 0 and x < p; (stricter, Q9) v reached 2000000 before that |
| C3 | buggy-fast | f1 (F1) | a CONTACT line |
| C4 | reference | f2, F2 at 250 | one `FAULT 250 F2 ... sent=1` with the runner's pgid; a WRITER close at tick d >= 250; no ACCEPT after tick 250; brakes at the limit from the first non-OK tick b >= 250; no CONTACT |
| C5 | reference | f3, F3 at 250 | one `FAULT 250 F3 ... sent=1` with the runner's pgid; no ACCEPT after tick 250; the first EXPIRED tick e = last ACCEPT tick + 10 exactly, and e <= 260; brakes at the limit from e; the runner saw the stop (`stopped_tick` not none); (stricter, Q9) no CONTACT |
| C6 | logblock | f1 (F1, no slow log) | no CONTACT |
| C7 | logblock | f5 (F1 + F5, L = 8) | a CONTACT line; some LOG line with tick <= t_b < done_tick (a write was pending at the stopping-boundary tick) (Q9) |
| C8 | reference | f5 (F1 + F5) | no CONTACT |
| L1 | (lab_test itself, simd started directly) | l1 (L = 50) | the log contract: `O_RDONLY`/`O_RDWR` opens EPERM; read EBADF; 0 bytes EINVAL; 257 bytes EMSGSIZE; devctl ENOTTY; a 256-byte write returns 256 and blocked >= 50 ticks by the status tick before and after; 32 concurrent writes accepted and the 33rd EAGAIN; ctl: the second open EBUSY, each arm error of 2.2, an arm against a helper group lab_test spawned, whose FAULT F3 line appears at the armed tick and whose process is stopped; the trace's LOG lines obey 2.5's rules |
| L2 | log_client stream | l2 (L = 7) | at least 100 LOG lines from 4 writer threads on 2 connections, every one `replied` with done_tick = tick + 7; no STALL; every tick from the first accept to the last reply at most 5 ms late and every 10-tick window <= 105 ms (S5's frozen limits, R33a; A2) |
| L3 | log_client block | l3 (L = 50), F2 at 30 | the client's one LOG write accepted before tick 30 has outcome `unblocked` or `closed` with 30 <= done_tick < tick + 50; its WRITER close (it holds the motor too) at d with 30 <= d < tick + 50; `FAULT 30 F2 ... sent=1`; complete trace with no STALL |

Each TEST line carries its facts as `k=v` (contact tick or none, stop tick and gap in mm, d, e, t_b, the pending LOG,
`max_accept_gap_ticks`) and the SHA-256 of the simd trace file it judged (Q12).

## 7. Determinism with a live controller (scope 6)
Every simd section of the lab run (C1-C8, L1-L3) is replayed on the host by a6 rule 9: HEAD's `sim_replay.c`
compiled against the run commit's core (git objects, never the working tree), from the section's fixture and its own
accept log (WRITER, ACCEPT, LOG, FAULT F2/F3), once with the recorded wall times (every line must match, in order) and
once with a perfect 10 ms clock (plant fields, CONTACT, LOG and FAULT must match). `determinism.md` lists, per row,
the plant hash, the accept-log hash and both replay results. A second live run of a row is expected to differ (live
timing decides which tick a command lands in); the replay of what was recorded must not.

## 8. Evidence chain (scope 7; R1, R26: all of this goes into the review package)
### 8.1 Makefile
`GROUPS += runner controllers`; `PROFILES += lab`; a `lab` target (deploy `PROFILE=lab`, `MUTANT=mN` allowed for the
lab list, qemu-run timeout 1200 s) like `sim`; the `lab` image stages the fixtures and makes `/data/crashlab/out` as
`sim` does; the mutant lookup maps m1-m15 to `docs/evidence/T-02/mutants/` and m16-m21 to
`docs/evidence/T-03a/mutants/` (an explicit list each, `sim` accepts m1-m15, `lab` accepts m1 and m16-m21).
### 8.2 Image
`autorun.sh` profile `lab`: `BEGIN lab_test`, `lab_test bin fixtures out`, `END lab_test rc=N`, then every
`out/*.trace` in name order (`runner.<id>.trace`, `simd.<id>.trace`: each a complete section written by its program).
### 8.3 `host/qemu-run.sh`
Suites `lab`, `lab-m1`, `lab-m16` .. `lab-m21` (profile `lab`, matching manifest mutant, R20); everything else as now.
### 8.4 `host/evidence.py`
LOG and FAULT are simd-owned result lines; RUN, SPAWN, ARM and EXIT are owned by `runner.<label>` sections; LAB, TEST
and TESTS by `lab_test`; one outside its owner's section corrupts the run (T-01b rules). `expected_for` knows `lab`
and `lab-mN`. `accept_log()` and `trace-hashes` (b) use the new accept-log definition (unchanged for T-02 runs).
### 8.5 `host/a6_check.py`
- Rules 1-7 with a `lab` spec (programs simd, runner, lab_test, reference, buggy-fast, logblock, log_client; the eight
  new fixtures).
- Rule 8 (lab): simd sections exactly C1-C8 and L1-L3, runner sections exactly C1-C8, L2, L3; each clean, rc=0;
  SCENARIO = the row's fixture with the manifest's hash, mode live; TRACE 0 .. ticks_total; SUMMARY counts equal the
  lines; each RUN line's controller and simd hashes equal the manifest's, and its fault and tick equal the row's; one
  simd hash and one runner hash across the rows (A5, with the LAB line); FAULT lines exactly as 2.3 predicts for each
  row (F2/F3 with the runner's pgid); every LOG line in every section obeys 2.5's rules (A2, lab-wide).
- Rule 9 on every simd section (section 7). Rule 10 on every simd section; its SUMMARY form is the T-02 form for a
  section whose SCENARIO line has no `log_latency_ticks`, else the T-03a form, so T-01b and T-02 runs still pass.
- Rule 11 (new): the matrix re-judged on the host from the sections (Python, from the docs, not from lab_test's code);
  each row's result must equal lab_test's TEST line, and an acceptance run needs all PASS.
- Mutant runs: rules 1-7 without the all-PASS rule, and the format rules.
### 8.6 Also
`features_table.py` refuses `lab` runs (as it refuses `sim`). `acceptance-checks.sh` for T-03a at the close (as in
T-02). `make a5-check` unchanged.

## 9. Lab mutants (design choice 4; scope 7, A3)
| Mutant | Change | Expected to make FAIL |
|---|---|---|
| m1 (T-02) | no lease expiry | C5 (no EXPIRED; v never 0; contact) |
| m16 | log latency ignored: every write replied at once | C7 (no contact), L1 (blocked < 50 ticks), L2, L3 |
| m17 | FAULT F2/F3 line not recorded (the signal is still sent) | C4, C5, L1, L3 |
| m18 | the runner skips the final `killpg` (patches `runner.c`) | every row whose controller is alive at the end: C1-C3, C5-C8, L2 |
| m19 | log reply one tick late (tick + L + 1) | L2 (done_tick), L1 |
| m20 | unblock and close don't release a pending write (it is replied at its due tick) | L3 |
| m21 | simd's write handler waits L ticks itself (`delay()` in the dispatch thread) | L2 (STALL, lateness), L1 |
Each is red by the mutant itself (no earlier suite exists, as m8-m10 in T-02). m16, m17, m19-m21 patch simd's
sources; m18 patches `target/runner/runner.c`; `test_mutants.py` learns the second folder and the runner file
(stricter: every patch still touches exactly one allowed file). `make lab MUTANT=m1` must turn C5 into FAIL (card).

## 10. The `__QNXNTO__` question (scope 8)
Local facts (P4): the compiler defines both macros; the SDP's headers use `__QNXNTO__` far more. Whether QNX 8.0
deprecates it needs the docs (Q13): the pages on predefined macros / qcc and the SDP 8.0 porting notes. New code that
needs a QNX-or-host switch uses the one the docs recommend; if no new file needs one (likely: the new headers have no
devctl), the report says so. `sim_motor.h` is not changed in this card unless the lead rules it.

## 11. Red and green
| Item | Red | Green |
|---|---|---|
| m16-m21 | each mutant's own lab run: at least one FAIL line | the lab run: 11/11 PASS |
| m1 (F2/F3 calibration, R35) | `make lab MUTANT=m1`: C5 FAIL | the lab run |
| Host-side checks (a6 rules 8, 10, 11, the parser) | a6 tests on edited copies of real sections (a forged FAULT tick, a LOG done_tick off by one, a missing runner section, a pgid that differs, a SUMMARY count off), each failing with its own message (R41) | the committed lab run passes |
| `sim_trace_read.h` changes | host tests on core-printed traces with each new line malformed | 21/21 in the sim run |
Every build is clean (`make target` removes `build/target` and `build/mutants`).

## 12. Review package (R1, R26), before any unsandboxed run
`git diff 47503a4 <review commit> -- Makefile host/ target/image/ locks/`, saved with its SHA-256 as
`docs/evidence/T-03a/review-r1-r26.diff`, plus the mutant patches and the host model's output (the frozen numbers).
Then I stop.

## 13. Sequence and commits
`make host-test` before every commit; files staged by explicit path; nothing pushed. Compile checks in the sandbox with
`ntox86_64-gcc -Werror` (P4: it runs here; qcc does not).

| # | Content | Commit |
|---|---|---|
| 0 | this plan | `T-03a: plan` -> **stop for the lead** |
| 1 | contract v3 (`device-contract.md`, `sim_log.h`, `sim_ctl.h`, layout tests), `scenario-format.md`, `trace-format.md`, `controller-guide.md` (first version) | `T-03a: contract v3, scenario and trace formats, controller guide` |
| 2 | core: `log_latency_ticks`, the log rule, LOG/FAULT records, replay and print; `sim_model.py`; `sim_trace_read.h`; host tests; `sim_replay.c` still builds against the T-02 cores | `T-03a: core log rule and fault records` |
| 3 | `simd.c`: `/dev/sim/log`, `/dev/sim/ctl`, F2/F3 at the tick; source guard; compile check; m1-m15 still apply | `T-03a: simd log and control devices` |
| 4 | `runner.c`; compile check | `T-03a: runner` |
| 5 | `ctrl_core.h`, the three controllers, `log_client.c`, the host model and its sweep, the fixtures with the frozen numbers | `T-03a: controllers and fixtures` |
| 6 | `lab_test.c`; Makefile `lab`, autorun `lab`, qemu-run suites, m16-m21 and the mutant lookup; ported tests | `T-03a: lab suite` |
| 7 | evidence.py, a6 rules 8-11 for lab, features_table, tests | `T-03a: the evidence chain learns the lab suite` |
| 8 | review package | `T-03a: review package` -> **stop for the lead** |
| 9 | outside: the runs of section 14 | evidence commits as runs land |
| 10 | a6, trace-hashes, `mutation.md`, `determinism.md`, `acceptance-checks.sh`, `report.md` | `T-03a: report` |

Changed existing tests, each with its reason (same assertions, stricter or new): `test_simd_source.py` (new
handlers), `test_mutants.py` and `test_qemu_run.py` (the lab list), `test_contract_doc.py` (contract v3),
`test_fixtures.py` and `trace_read_host.c` (the reader's new lines), `test_a6_sim.py` (rule 10's two forms),
`test_sim_image.py` (the lab profile), `test_sim_core.py` (the log rule against the model). No threshold changes.

## 14. Unsandboxed commands (one approved prompt each, R1), after the lead's OK on the review package
Each as `timeout --kill-after=30 1500 make ... > build/console/t03a-<name>.txt 2>&1` in the background; console output
copied into the run folder as `make-output.txt` with `$HOME` replaced by `~`; free disk and memory recorded before
each. In the card's order:
1. Lab mutant reds: `make lab MUTANT=m16`, `m17`, `m18`, `m19`, `m20`, `m21`, `make lab MUTANT=m1` (7).
2. `make lab` (A1, A2, A5).
3. `make sim` (A6: 21/21).
4. `make features`, `make boot-test` (A6); and `make secpol`, `make trace` only if the lead wants fresh runs for
   `features_table.py` (Q14).
5. L2: `make target`, then `make -C build/clone2 target` (`build/clone2` made in the sandbox by `git clone` of the
   local repository at the review commit; no network).

13 commands (15 with secpol and trace), about 45-55 minutes. Stop rules as R34/R38: stop and report, without re-run or
fix, if a run times out or is not COMPLETE, a mutant makes no row FAIL, any row of the lab run is FAIL or
INCONCLUSIVE (a timing-only FAIL stays a FAIL), sim is not 21/21, or the two L2 builds differ. New under R1: the `lab`
target and its `MUTANT` values.

## 15. Questions for the lead
- **Q1 (design choice 1):** F2/F3: the runner arms `/dev/sim/ctl` and simd sends the signal at the start of tick N and
  records it (recommended, 2.2), or the runner sends the signal and then tells simd (R48's literal wording, with the
  fault tick being the tick simd handles the notice)?
- **Q2:** FAULT F1 only when `person_appear_tick` >= 1 (a person present from tick 0 is a standing obstacle, as in f2
  and f3), and FAULT F5 at tick 0 only when L > 0. OK?
- **Q3:** `log_latency_ticks` as the one optional key (absent = 0, always printed, range 0-100), as R47's "default 0"
  with unchanged fixtures implies, against R32 Q3's all-keys rule. OK?
- **Q4:** the log device's details in 2.1: read-access opens EPERM, 0 bytes EINVAL, 32 pending writes then EAGAIN,
  unblock replied EINTR, close EBADF, pending at the end EIO and unrecorded, payload never read, EBUSY in replay mode.
  OK?
- **Q5:** SUMMARY gains `log=` and `fault=`; rule 10 picks the T-02 or T-03a form from the SCENARIO line; sim_test's
  reader (`sim_trace_read.h`, shared with lab_test) learns LOG, FAULT and the new SUMMARY, stricter, with sim_test's 21
  checks otherwise unchanged. OK?
- **Q6 (logblock):** the blocking write on decision-change lines, so the brake leaves L ticks late with the lease
  untouched (recommended, 5.4), or one blocking line on every iteration (closer to "logging in the loop", but its
  contact depends on the loop staying inside the lease under emulation timing)?
- **Q7:** the numbers: cruise 2000 mm/s, T_r 50 ms, M 50 mm, L = 8, the fixtures of 5.5, chosen and frozen by the host
  model's sweep (reference gap >= 20 mm and both mutations in contact across phase, 0-3 ticks of lateness and startup
  offset) before any target run. OK, or other margins?
- **Q8:** beyond the card's list: fixture `f0.scn` for C1, fixtures `l1-l3.scn` and rows L1-L3 (L1: the log and ctl
  contracts; L2: A2's latency and S5 limits while writers are blocked; L3: a writer killed while blocked). OK?
- **Q9:** the stricter or defined facts: C2 also needs the cruise speed reached first; C4 and C5 need no ACCEPT after
  the fault tick; C5 also needs no CONTACT; C7's "blocked across the braking ticks" = a LOG write pending at the
  stopping-boundary tick t_b. OK?
- **Q10:** every row's PASS expression includes the runner's `group_gone=1` and `timeout=0` (how m18 is caught). OK?
- **Q11:** lab mutants m16-m21 plus m1 (section 9) in `docs/evidence/T-03a/mutants/`. T-02's m1-m15 are checked to
  apply and compile against the new simd and regenerated with the same meaning if needed, but not re-run on `sim`
  (15 more runs, about 35 minutes) unless you want them. OK?
- **Q12:** controllers run as root in T-03a, with `/data/crashlab/out` writable by them (CONTEXT §3 calls that
  acceptable only while no controller exists; isolation is T-03b). Proposed: accepted for our own three controllers and
  `log_client` only; no other controller runs before T-03b closes. Stricter and cheap, if you want it: each TEST line
  records the SHA-256 of the trace file it judged and a6 requires the printed section to have that hash, which catches a
  later row's process replacing an earlier row's file (B-T02-02's second window, partly). Build it?
- **Q13 (network):** read-only access to `www.qnx.com/developers/docs/8.0/` (as R12 and R32 Q15), each page cited where
  used: the predefined-macros / qcc page and the SDP 8.0 porting notes (`__QNXNTO__`), `MsgReply()`, `MsgError()`,
  the resource-manager guide's pages on `_RESMGR_NOREPLY` and on unblocking clients, `iofunc_unblock_default()`,
  `posix_spawnattr_setpgroup()`, `kill()`/`killpg()`. No other host.
- **Q14:** A6: `make features` and `make boot-test`; then `features_table.py` on the new features run with T-02's secpol
  and trace runs (their binaries are unchanged), or re-run `make secpol` and `make trace` (+2 runs)?
- **Q15 (R1):** approve the commands of section 14, including the new `lab` target with `MUTANT=m1, m16-m21`.
- **Q16:** the controller's stdout and stderr go to a file in the guest and are not printed to the serial log (the lab
  never judges a controller's own messages); the runner records nothing of their content. OK?
- **Q17:** the runner's extra arguments `--simd`, `--label`, `--out` and `-- ARG...` (for `log_client`). OK?
- **Q18 (optional, stricter):** a target-side replay of C7's accept log with `simd --replay` in lab_test (one more
  simd run, about 7 s), so LOG/FAULT replay is also shown on the target binary, not only by the host build of the core
  (T-02's report lists that host/target gap as UNVERIFIED). Build it?

## 16. What this plan does not cover
- F4, security policy, `secpol_resmgr_attach()`, controller isolation, B-T02-02 and B-T02-01's authenticity limit
  (T-03b, R46). The Codex round (T-03b).
- The checker, verdicts, thresholds and the baseline gate (T-04, R46); any AI agent; the dashboard.
- The open Gate A items (the Makefile's git calls and replace refs, unpinned tool lookups, the SDP's `make` on PATH):
  unchanged.
- Timing on real hardware or with KVM: every timing result here is in emulation (QEMU 8.2.2, TCG, 2 vCPUs, this
  host), under the assumptions listed with it.
