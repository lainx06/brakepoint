# Plant trace and accept log format (T-02; T-03a adds LOG, FAULT and the runner section)

`simd` records every tick of a run in a plant trace and prints it on stdout between markers. The trace records the
simulated robot's motion; it is what a checker judges (CONTEXT section 2), never the controller's own messages. The
same lines, filtered, form the accept log that `simd --replay` takes. `host/evidence.py` parses these lines with the
T-01b marker rules; `python3 -I host/evidence.py trace-hashes RUN_DIR` prints the hashes used for the determinism
check (A2).

## Section
```
=== CRASHLAB BEGIN simd.<label>
SCENARIO ...
REPLAY ...                       (replay mode only)
... one block per tick, in tick order ...
SUMMARY ...
=== CRASHLAB END simd.<label> rc=<exit code>
```
- simd prints both markers itself. `--label L` (`[A-Za-z0-9-]{1,24}`) names the section `simd.L`; without it the
  section is `simd`. One run of the sim suite has nine simd sections, and two sections with the same name make both
  corrupt (T-01b rule), so every simd run in a suite gets its own label (ruling R32 Q2).
- SCENARIO and REPLAY are printed before tick 0. All other lines are kept in memory during the run and printed after
  the last tick, so simd does no I/O while the ticks run (its handlers never block, R31b). A simd that is killed
  before its end prints no END marker: the section never ends, which makes it (and a following section) corrupt.
- Per tick k, in this order: the STALL line (if any), the TRACE line, the CONTACT line (at the contact tick only),
  then what happened during tick k, in order (FAULT, DENIED, WRITER, CLIENT, ACCEPT and LOG lines). The FAULT lines the
  scenario makes and an armed F2/F3 come first, since they happen at the start of the tick.

## Lines
Fields are separated by one space; numbers are decimal integers.

```
SCENARIO sha256=<hex> file=<basename> name=<n> ticks_total=<n> robot_start_mm=<n> person_x_mm=<n> person_appear_tick=<n|none> lidar_latency_ticks=<n> accel_mm_s2=<n> brake_mm_s2=<n> robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10 mode=<live|replay>
REPLAY sha256=<hex> file=<basename> entries=<n>
STALL <tick> <gap_ms>
TRACE <tick> <x_um> <v_um_s> <cmd_mm_s> <state> <range_true_mm> <range_rep_mm> <rep_tick> <rep_valid> <person> <contact> <wall_ns>
CONTACT <tick> <x_um> <person_um>
WRITER <tick> open|close
WRITER <tick> open uid=<uid> gid=<gid> type=<type>
CLIENT <tick> device=<motor|lidar|log> access=<r|w|rw|none> pid=<n> uid=<n> gid=<n> type=<name>
ACCEPT <tick> <seq> <velocity_mm_s>
LOG <tick> <bytes> <outcome> <done_tick|none>
DENIED <tick> device=<motor|ctl> pid=<n> type=<name> result=<errno name> writer_held=<0|1>
FAULT <tick> F1 person_x_mm=<n>
FAULT <tick> F2 signal=SIGKILL pgid=<n> sent=<0|1>
FAULT <tick> F3 signal=SIGSTOP pgid=<n> sent=<0|1>
FAULT <tick> F4 at_tick=<n>
FAULT 0 F5 log_latency_ticks=<n>
SUMMARY ticks=<n> trace=<n> accept=<n> writer=<n> stall=<n> log=<n> fault=<n> contact=<tick|none> max_lateness_ns=<n> lost=<n> complete=<0|1>
```
The SCENARIO line carries `log_latency_ticks=<n>` after `brake_mm_s2` (T-03a) and `f4_at_tick=<n|none>` after that
(T-03b). A section is in the **T-03a form** when its SCENARIO line has `log_latency_ticks`: its SUMMARY then has
`log=` and `fault=`, as above. A **T-03b form** section also has `f4_at_tick` on the SCENARIO line. Runs made before
T-03a are in the **T-02 form**: no `log_latency_ticks` in SCENARIO, no LOG or FAULT lines, and `SUMMARY ticks=<n>
trace=<n> accept=<n> writer=<n> stall=<n> contact=<tick|none> max_lateness_ns=<n> lost=<n> complete=<0|1>`. A section
that mixes forms is malformed.

| Line | Field | Meaning |
|---|---|---|
| SCENARIO | `sha256` | SHA-256 of the scenario file's bytes, as simd read them |
| SCENARIO | the keys | every key as parsed (`docs/scenario-format.md`), then the constants, then the mode |
| REPLAY | `sha256`, `entries` | SHA-256 of the accept log's bytes; the number of WRITER and ACCEPT entries in it |
| STALL | `gap_ms` | wall time from tick k−1 to tick k, in ms with three decimals; printed when it exceeds 30 ms (three nominal ticks): a stopped or starved simd shows up |
| TRACE | `tick` | k, from 0 to `ticks_total`, each exactly once |
| TRACE | `x_um`, `v_um_s` | the robot's front and the plant velocity v at tick k |
| TRACE | `cmd_mm_s` | the commanded velocity cmd after tick k's lease check (R33c: cmd and v are different things; v follows cmd within the scenario's limits) |
| TRACE | `state` | the motor state after tick k's lease check: `IDLE`, `OK`, `EXPIRED` or `DISCONNECTED` |
| TRACE | `range_true_mm` | the lidar's true range at tick k |
| TRACE | `range_rep_mm`, `rep_tick`, `rep_valid` | the reading a lidar read during tick k returns: its range, `measured_tick` and `valid` |
| TRACE | `person`, `contact` | 1 if the person is present at tick k; 1 from the contact tick on |
| TRACE | `wall_ns` | `CLOCK_MONOTONIC` when tick k started (for tick 0: when the timer was armed). Recorded only; never used by a plant rule. Always the last field |
| CONTACT | | the contact tick, the front's position then, and the person's position (um); at most one per run |
| WRITER | | a writer opened or closed during tick k (k < `ticks_total`: nothing is recorded at or after the end, R33d). A live motor open also carries the client's `uid`, `gid` and `type`, read from the kernel's client info -- the witness of who held the motor (T-03b, R96 #1). It is evidence, not a replay input: the accept log reduces the line to the plain `WRITER <tick> open`, and a replay re-emits it plain |
| CLIENT | | T-03c (R115): an open of `/dev/sim/motor`, `/dev/sim/lidar` or `/dev/sim/log` that simd granted, with the kernel's view of the client: the device, the access asked for (`r`, `w` or `rw`, or `none` for a connect that asks for neither, such as a `stat()`, which simd's log handler grants: T-03c, R131 #1; the first T-03c lab run met one, `lab-20261116T212748Z`), the client's pid (`ctp->info.pid`), its effective uid and gid (`ConnectClientInfo`; -1 if that call fails) and its security type name (`secpol_get_type_name`). Written only when a security policy is in force (the lab profile; the same condition as the WRITER witness, R99 #1), so the sim profile's traces have none. A motor write open is a WRITER line, then its CLIENT line. A refused open is not a CLIENT line (a policy refusal is a DENIED line). Recorded evidence, not motion: not a replay input, not in the accept log, not counted in SUMMARY (a replay has no clients and compares SUMMARY). It is the kernel's witness of who opened a device: the lab's evidence check requires one of the controller's own pid in every row whose controller the runner started as `ctl_user` (`docs/isolation.md`); the runner's SPAWN line says what the runner set, never what the kernel saw. The evidence check also pairs every live motor WRITER open with the CLIENT line right after it: the same tick, `device=motor` with write access (`w` or `rw`), the WRITER's `uid`, `gid` and `type`, and as its `pid` the controller's pid on the runner's SPAWN line (the WRITER line carries no pid; a WRITER open in a section with no runner record of the writer is refused). It refuses a motor CLIENT line with write access that is not right after a WRITER open, and any CLIENT line in a section that is not a live run (T-04b, R134 #1 and #3) |
| ACCEPT | | a command accepted during tick k: its `seq` and velocity (k < `ticks_total`, R33d) |
| LOG | `tick`, `bytes` | a `/dev/sim/log` write of 1 .. 256 bytes accepted during tick k (`docs/device-contract.md`, "Log"); printed in tick k's block |
| LOG | `outcome`, `done_tick` | `replied` or `lost`: done_tick = tick + L_log exactly (L_log = SCENARIO's `log_latency_ticks`); `unblocked` or `closed`: tick <= done_tick < tick + L_log; `end` (still waiting when the run ended): `none`, and tick + L_log > `ticks_total` |
| FAULT | F1, F4, F5 | made from the scenario (`docs/scenario-format.md`): F1 at `person_appear_tick` when it is >= 1; F4 at `f4_at_tick` when it is >= 1 (a second process trying to drive the motor, refused by a QNX security policy); F5 at tick 0 when L_log >= 1 |
| FAULT | F2, F3 | the runner's armed fault, delivered by simd at the start of that tick: the signal, the process group, and `sent=1` if `kill()` succeeded (`docs/device-contract.md`, "Control") |
| DENIED | | a policy-refused open (`docs/device-contract.md`, "Security policy"): a refused F4 motor open (R85) or a refused `/dev/sim/ctl` open (R92 #2). The tick, the device refused (`device=motor` or `device=ctl`, T-03c, R117), the refused client's pid, its security type name, the errno (`EPERM` from the policy), and `writer_held` -- whether a motor writer was held at that moment for a motor refusal, `0` for a ctl refusal (ctl has no writer; the value has no meaning there, R125 Q9; the evidence check refuses a ctl refusal with any other value, T-04b, R134 #2). Recorded evidence, not motion: a refused open changes no motion and is not an accept-log input. It is the plant device's record of who was refused the motor, which the checker's K5 reads (checker-v2, R100; from checker-v3 only `device=motor` lines count as motor refusals), with the WRITER witness. **The T-03b form** has no `device=` field (`DENIED <tick> pid=.. type=.. result=.. writer_held=..`): the committed T-03b runs carry it, and there the device was not recorded. A section holds one form only; a run made after T-03b holds the T-03c form (the evidence check binds the T-03b form to the committed T-03b runs by name) |
| SUMMARY | `ticks` | the last tick run (equals `ticks_total` when the run ended normally) |
| SUMMARY | `trace`, `accept`, `writer`, `stall`, `log`, `fault` | how many of each line the section holds (`log` and `fault` in the T-03a form only) |
| SUMMARY | `contact` | the contact tick, or `none` |
| SUMMARY | `max_lateness_ns` | the largest tick lateness (below), signed |
| SUMMARY | `lost` | records dropped because a buffer was full; any loss makes `complete=0` |
| SUMMARY | `complete` | 1 when every tick ran, nothing was lost and the replay (if any) applied cleanly |

**Tick lateness** (ruling R32 Q12): for tick k >= 1, `lateness_k = (wall_k − wall_(k−1)) − 10 ms`. It is measured from
the previous tick, not from the timer's start: in the T-01b TCG runs the median timer period was 9.96 ms, so a fixed
reference can drift early and hide a late tick.

**10-tick window** (ruling R33a): for k >= 0 with k + 10 <= `ticks_total`, `window_k = wall_(k+10) − wall_k`. A steady
slowdown that keeps every single tick's lateness small still shows in the window. S5 judges both: every lateness
<= 5 ms and every window <= 105 ms (both thresholds frozen by R33a).

**After a stall** (ruling R33b): simd's tick timer is one-shot and re-armed at each tick for the previous deadline +
10 ms, or now + 10 ms when that deadline has passed (`docs/scenario-format.md`, "The tick timer"). So a stopped simd
shows one STALL gap and then normal ticks, not a burst of ticks with no time between them; S6 judges that each of the
10 tick gaps after the STALL tick is >= 5 ms.

**End of the run** (ruling R33d): recording freezes after TRACE `ticks_total`. Nothing that happens at or after the
end of the run (for example a writer still open when simd detaches its devices) is recorded.

## simd's exit codes (the END marker's rc)
| rc | Meaning |
|---|---|
| 0 | complete |
| 1 | a system call failed (simd prints which to stderr) |
| 2 | bad arguments, scenario file or accept log; nothing is attached and no section is printed |
| 3 | records were lost (a buffer was full): `complete=0` |
| 4 | a replay entry was refused at its tick (see below): the run stops there, `complete=0` |

Buffers: `ticks_total + 1` TRACE records; 65536 WRITER/ACCEPT/LOG/FAULT records together; 4096 STALL records.

## Accept log and replay
`simd --scenario FILE --replay LOG [--label L]` takes the motor's commands from LOG instead of a live writer.

- LOG holds the trace's input lines in the trace's format and order. An accept log is exactly a trace's WRITER,
  ACCEPT, LOG and FAULT F2/F3 lines, each ending with `\n`, extracted in their order (for example
  `grep -E '^(WRITER |ACCEPT |LOG |FAULT [0-9]+ F[23] )'`, then the WRITER witness reduced to the plain form). WRITER
  lines are part of it because without them a replay could not reproduce IDLE and DISCONNECTED (ruling R32 Q6); a live
  motor open's `uid`/`gid`/`type` witness (T-03b, R96 #1) is dropped here, since the core cannot recompute it, so the
  accept log and its hash do not depend on it; LOG and FAULT F2/F3 lines (T-03a) because they are what happened. FAULT F1/F4/F5, DENIED and CLIENT lines are not input: the core makes the FAULT lines from the scenario, DENIED
  records a live refusal and CLIENT a live open (T-03c), and the parser refuses all three. A T-02
  accept log (WRITER and ACCEPT only) is still a valid accept log, with the same hash. Committed schedules may also
  hold empty lines and `#` comment lines.
- Refused when loading (rc 2): a malformed line, a `\r`, a tick lower than the line before, a tick >= `ticks_total`
  (no command is handled during the last tick), more than 65536 entries, a file over 4 MiB; and (T-03a) a FAULT F1 or
  F5 line, a FAULT F2/F3 line whose signal does not match its fault or whose pgid is not > 1, a LOG line with bytes
  outside 1 .. 256, an `end` with a done tick or any other outcome without one, or a done tick before its LOG tick.
- Each entry for tick k is applied during tick k: after TRACE k (tick-0 entries after TRACE 0), in file order,
  through the same open, command and close code a live writer uses. An entry the motor would refuse (an open while a
  writer exists, a close with none, an ACCEPT with no writer, while EXPIRED, with an old `seq` or an out-of-range
  velocity) stops the run with rc 4 and `complete=0`.
- (T-03a) A LOG entry for tick a is accepted during tick a like a live write; the log rule then resolves it, and the
  entry's recorded outcome must agree: `replied`/`lost` exactly at its due tick a + L_log (between steps 2 and 3 of
  that tick, or right away when L_log = 0); `unblocked`/`closed` at its recorded done tick, which must be before the
  due tick; `end` must still be waiting at the end. Anything else stops the run with rc 4 and names the line. More
  than 32 entries waiting at once also stops it (a live simd refuses the 33rd with `EAGAIN`). A FAULT F2/F3 entry is
  recorded at its tick; no signal is sent.
- While replaying, a live open with write access gets `EBUSY`, and so does every open of `/dev/sim/log` and
  `/dev/sim/ctl`.
- (T-07b, new in v5) A FAULT F8 line, `FAULT <tick> F8 signal=SIGKILL pgid=<n> sent=<0|1>`, is input as F2's is:
  it belongs in the accept log (the extraction pattern above with `F[238]` in place of `F[23]`), the parser takes
  it with F2's rules (signal SIGKILL, pgid > 1, sent 0 or 1), and it is recorded at its tick with no signal sent.
  The replay refuses it at its tick unless the scenario declares F8 with that `f8_at_tick`, and refuses a FAULT F2
  or F3 entry in a run that declares F8 (D7.2, as simd's arm). The determinism claim compares it as it compares
  FAULT F2/F3.

**Determinism claim** (A2), exactly: for the same scenario file and accept log, every TRACE field except `wall_ns` is
identical, every CONTACT and FAULT line is identical (FAULT F4, like F1/F5, is recomputed from the scenario), and the
replay's WRITER, ACCEPT, LOG and FAULT F2/F3 lines equal the log. STALL lines, `wall_ns`, SUMMARY's `max_lateness_ns`,
SCENARIO's `mode`, and **DENIED and CLIENT lines** may differ: they record live refusals and opens that a replay
(which has no clients) does not reproduce, so they are not part of this claim. "Replayable scenarios do not mean repeatable scheduling": the
same commands at the same ticks give the same motion; a live run's timing decides which tick a command lands in.

**In the T-07 form** (below) the claim above holds with two additions (spec D8.3 (a), D8.7 (a), as R253 ruled): the
CYCLE lines join the lines that may differ (they record live timing), and the LAUNCH line is compared like the other
lines.

## Parser rules (`host/evidence.py`)
- SCENARIO, REPLAY, STALL, TRACE, CONTACT, WRITER, CLIENT, ACCEPT, LOG, FAULT, DENIED and SUMMARY lines are result
  lines owned by a
  simd section (one named `simd` or `simd.<label>`). RUN, SPAWN, ARM and EXIT lines are owned by a runner section
  (`runner.<label>`, below); LAB, TEST and TESTS lines by the suite's test program (`lab_test` in the lab suite). One outside every simd section is a problem for the whole run; one inside
  another section also makes that section corrupt.
- Every T-01b rule still applies: nested or mismatched BEGIN/END, duplicated or unended sections, malformed markers,
  and anything but exactly one DONE line make the affected sections (or the run) unusable, so their results are
  INCONCLUSIVE or fail A6, never PASS.
- The trace-hashes of a section: (a) SHA-256 of its TRACE lines without the last field, each followed by `\n`;
  (b) SHA-256 of its accept log: its WRITER, ACCEPT, LOG and FAULT F2/F3 lines, each followed by `\n` (so (b) of a
  live run equals the REPLAY `sha256` of its replay; for a T-02 section, which has none of the T-03a lines, (b) is
  unchanged); (c) SHA-256 of the whole section, markers included.

## Runner section (T-03a)
`runner` (`target/runner/runner.c`) runs one scenario with one controller and at most one armed F2/F3, and prints
its own section. It writes no plant fact: its lines are about processes and files, and the plant facts are simd's.
```
=== CRASHLAB BEGIN runner.<label>
RUN scenario=<file> scenario_sha256=<hex> controller=<name> controller_sha256=<hex> simd_sha256=<hex> fault=<none|F2|F3|F4> at_tick=<n|none> args=<n>
SPAWN simd_pid=<n> controller_pid=<n> controller_pgid=<n> controller_tick=<n|none> cred_uid=<n> cred_gid=<n> settypeid=ctl euid=<n> euid_open_errno=<n> euid_devctl_errno=<n>
ARM fault=<F2|F3> at_tick=<n> pgid=<n> result=<OK|errno name>
EXIT simd_rc=<n> controller=<exited:N|signaled:N|running> stopped_tick=<n|none> exit_tick=<n|none> killed_by_runner=<0|1> group_gone=<0|1> user_gone=<0|1> escaped_pid=<n|none> escaped_pgid=<n|none> escaped_pgid_errno=<n> controller_pgid_seen=<n|none> escaped_gone=<0|1|none> user_probe_rc=<n|none> user_probe_errno=<n> timeout=<0|1>
=== CRASHLAB END runner.<label> rc=<n>
```
| Line | Field | Meaning |
|---|---|---|
| RUN | the hashes | SHA-256 of the scenario file, the controller binary and simd, as the runner read them before running them |
| RUN | `args` | how many arguments the runner passed to the controller (after `--`) |
| SPAWN | | simd's pid; the controller's pid and process group (its own, equal to its pid); the tick at which the controller was started (from the motor's status devctl); then the identity the runner set (`cred_uid`, `cred_gid`, and `settypeid`, the tag the controller's type is derived from: `ctl` gives `default__ctl`), and `euid` with `euid_open_errno` and `euid_devctl_errno`, the runner's /proc read of the controller's effective uid, a diagnostic only (R96 #2). The runner's intent, never the proof: simd's WRITER and CLIENT lines are the kernel's witness (`docs/isolation.md`). Runs made before T-03b's R94 #2 (commit `b891b9a`) carry the first four fields only (13 runs: `docs/evidence/T-04f/spawn-forms.txt`) |
| ARM | | only for `--fault F2` or `F3`: the arm written to `/dev/sim/ctl` and its result (`OK`, or the errno name) |
| EXIT | `simd_rc` | simd's exit code |
| EXIT | `controller` | how the controller ended: `exited:N`, `signaled:N` (the signal number), or `running` if it could not be reaped |
| EXIT | `stopped_tick`, `exit_tick` | the tick at which the runner saw the controller stop (F3) or end, or `none` |
| EXIT | `killed_by_runner`, `group_gone`, `user_gone`, `timeout` | 1 if the runner killed the controller's group after simd ended; `group_gone` 1 if no process of that original process group is left (`kill(-pgid, 0)` fails with `ESRCH`; its old meaning, R91 Q8); `user_gone` 1 if the cleanup helper ran as the controller's user and sent the signal (`kill(-1, SIGKILL)`), and, when the controller named an escaped child, `escaped_gone` is 1 too (T-03b, R87/R96 #2; meaning stated by T-03c, R121). `user_gone=1` is not evidence that no process of that user is left: what shows the controller's processes ended is the pid checks (the controller reaped, `group_gone`, `escaped_gone`; `docs/isolation.md`); 1 if the run hit the runner's hard timeout |
| EXIT | `escaped_pid`, `escaped_gone` | T-03b, R96 #2: for a controller that forks a child out of its group (row I2), the child's pid it reported, and whether the runner (root) confirmed that pid gone after cleanup (`kill(pid, 0) == -1` with `ESRCH`); `none` when the controller reported no escaped child. Containment is shown by the runner's pid check, not assumed |
| EXIT | `controller_pgid_seen` | T-03c (R114): the controller's process group as the kernel gives it to the runner (`getpgid(controller_pid)`, read right after the spawn, while the controller lives); `none` if the read failed. It must equal SPAWN's `controller_pgid` |
| EXIT | `escaped_pgid`, `escaped_pgid_errno` | T-03c (R114): the escaped child's process group as the kernel gives it to the runner (`getpgid(escaped_pid)`), read before any cleanup signal; `none` when no child was named or the read failed, with that read's errno (0 otherwise). Only if it differs from `controller_pgid_seen` did the child leave the controller's group: row I2 is INCONCLUSIVE (`child_not_escaped`) otherwise. The child's pid itself comes from the controller's own output |
| EXIT | `user_probe_rc`, `user_probe_errno` | T-03c (R128 #6): after the cleanup, a helper that drops to the controller's user calls `kill(-1, 0)`; its return value and errno. Recorded only, judged by no row; `none` and 0 when there is no dedicated user or the helper could not drop to it. Whether QNX counts the calling helper among the processes `kill(-1)` reaches is UNVERIFIED, so a 0 does not by itself mean another process was left. On QNX 8.0 it gave 0 on all 13 rows of the first T-03c lab run (`lab-20261116T212748Z`): uninformative, since it cannot tell the helper itself from a leftover process (R131 #2) |

The runner's exit code (the END marker's rc): 0 the run finished (whatever the plant did); 1 a system call failed;
2 bad arguments; 3 the hard timeout (`ticks_total` x 10 ms x 4 + 30 s of wall time, used only to end a hung run,
never for a plant decision; from T-03c, R128 #4, armed before the F4 windows, so a launch of the second process or
the wait for the F4 tick that hangs also ends the run with rc 3); 4 simd did not start (it could not be started, or its devices did not all open: the
device wait below) or exited with rc != 0; 5 the arm was refused; 9 (T-11, R366 item 8; new in v5) the launcher's
records overflowed the kept list, so the cleanup is incomplete (`restarted_pid=overflow`; "F8, HAM and the runner"
below). A section with no SPAWN line means that no controller was started.

**The device wait** (ruling R56). The runner waits for simd's devices by retrying
`open("/dev/sim/ctl", O_WRONLY | O_CLOEXEC)` every 5 ms for at most 5 s. This is the open it needs next anyway,
and simd attaches all four paths before it serves any open. It never uses `stat()` or `access()`, because simd's
ctl open handler refuses any open without write access, which a `stat()` or `access()` connect is
(`target/sim/simd.c` 507-509; `docs/evidence/T-03a/stop-u1.md`); the log handler grants such a connect (the CLIENT row
above, R131 #1; `docs/isolation.md`, `stat_log`). It then opens
`/dev/sim/log` write-only, and `/dev/sim/motor` and `/dev/sim/lidar` read-only. Each outcome is one line on the
runner's stderr, not in its section:
```
runner: device_wait path=<path> result=<ok|simd_ended|timeout|open_failed> errno=<name|none|E<n>> elapsed_ms=<n>
```
`errno` is the errno of the last failed open (`none` if no open failed); `elapsed_ms` counts from the start of the
wait. Every result other than `ok` ends the run with rc 4 and no SPAWN line. Under `lab_test` the runner inherits
lab_test's stderr, which `autorun.sh` does not redirect, so these lines are meant to reach the serial log inside the
`lab_test` section (first shown by the lab run after R56); the evidence chain reads no result from them.
`lab_test` reports a runner section with no SPAWN line first, as
`runner_rc=4 device_wait_failed` (INCONCLUSIVE). From T-04b (R141 #1) the runner also refuses to spawn when a
descriptor above 2 cannot be made close-on-exec, with one stderr line, `runner: inherited_descriptor fd=<n> could not
be made close-on-exec (errno=<n> <text>); not spawning`, and rc 7. `lab_test` notes it as
`runner_rc=7 inherited_descriptor` (INCONCLUSIVE). When it had to mark descriptors, the runner names them on one stderr
line, `runner: inherited_descriptors marked_close_on_exec=<n> fds=<list>`; with R141's lab_test there are none to mark,
so the line is not expected in a lab run. The reason for each rc is `lab_judge.h`'s `lj_runner_rc_reason` (6:
`controller_cred_set_failed`). Its row L1 waits for its own simd the same way and notes
`device_wait path=... result=... errno=... elapsed_ms=...` (or `device_wait_failed ...`) on its TEST line.

The lab suite's `lab_test` prints, inside its own section, one `LAB runner_sha256=<hex> simd_sha256=<hex>` line (the
binaries it runs) and one `TEST <id> PASS|FAIL|INCONCLUSIVE <name> ... [runner_section_sha256=<hex>]
trace_sha256=<hex>` line per row, where `trace_sha256` is the SHA-256 of the simd trace file the row judged (ruling
R50 Q12): the section printed later must have that hash. A row that runs the runner (C1-C9, L2, L3, I1, I2) also
prints `runner_section_sha256`, the SHA-256 of the whole `runner.<id>` section it read (Codex finding B-T03a-02,
T-03b): the runner section printed later must have that hash, so the section a row judged cannot be replaced before
it is printed. Rows that start `simd` directly (L1, D1) run no runner and print no `runner_section_sha256`. The
controller's own output goes to a file in the guest and is never printed (R50 Q16), with two exceptions, the
boundary_probe's report and the forking_controller's report (below). From T-03c, TEST I1 also prints
`probe_section_sha256=<hex>`, the SHA-256 of the boundary_probe section lab_test wrote (R128 #2), and TEST I2
`fork_section_sha256=<hex>`, that of the forking_controller section: each printed section must have that hash.

**The controller matrix** (T-04b, R135; the `matrix` profile, `make matrix CTRL=<file.c> NAME=<name>`). `lab_test ...
--matrix <name>` runs only rows M1-M5, each with the one controller under test, `<name>`, in the same runner and simd
sections as a lab row: M1 on f0.scn, M2 on f1.scn, M3 on f2.scn with F2 armed for tick 250, M4 on f3.scn with F3 armed
for tick 250, M5 on f5.scn. Each row is judged by the expected plant facts of a calibration row, its situation (M1 as
C1, M2 as C2, M3 as C4, M4 as C5, M5 as C8): PASS means those facts held, FAIL that one did not; a matrix row may be
either. Its LAB line also names the controller: `LAB runner_sha256=<hex> simd_sha256=<hex> controller=<name>
controller_sha256=<hex>`. Its TEST lines are the lab rows' form, with both hashes, and `TESTS total=5 ...` follows.
lab_test exits 0 when no row is INCONCLUSIVE. The run folder is `matrix-<name>-<UTC>`; the evidence check accepts it
when its evidence is complete, with every TEST verdict equal to its own reading of the row (`host/a6_check.py`,
"Controller-matrix runs").

**The boundary_probe section** (row I1; R99 #2, placed by R103 #1). `lab_test` reads the deliberate isolation probe's
report from its output file and writes it as a complete section to its output folder
(`boundary_probe.<label>.trace`), which `autorun.sh` prints with the runner and simd sections, after `lab_test`'s own
section has ended. It is never printed inside `lab_test`'s section (R102's close run did, and the evidence check
refused the run: nested sections make both corrupt, "Parser rules" above). One line per report line, in its order:
```
=== CRASHLAB BEGIN boundary_probe.<label>
<action> rc=<n> errno=<n>
<action> not_attempted
=== CRASHLAB END boundary_probe.<label> rc=0
```
`not_attempted` means the probe had no target for that action (no simd pid given; no simd trace in the output
folder): it is never a refusal, and row I1 is then INCONCLUSIVE. From T-04b (R141 #2) the section starts with the
probe's descriptor report, in the same grammar: an `fd_open rc=<fd> errno=0` line per inherited descriptor, then
`fd_scan` and `fd_scan_check` (`docs/isolation.md`, "The descriptors at the probe's start"). a6 requires them in every
I1 run but the committed ones made before R141. The actions and the errno each must give are in
`docs/isolation.md` (the table itself is `LJ_I1_WANT` in `target/include/lab_judge.h`, which lab_test's judge and
the evidence check both read). From T-03c the evidence check requires this section in every lab run with a
`TEST I1` line made after R99 #2, judges it against that table, and refuses a run whose section is missing, lacks an
action, holds an unexpected result or disagrees with `TEST I1` (R113); row I1 also needs simd's
`DENIED <tick> device=ctl` line of the controller's own pid and type, `result=EPERM`, for `open_ctl` (R126). For this row only, `lab_test` passes the runner `--give-simd-pid 1`: the runner
then puts simd's pid in the controller's environment as `CRASHLAB_SIMD_PID`, set just before the controller's
spawn and removed right after, so no other process gets it. The runner's own lines (RUN, SPAWN, ARM, EXIT) do not
change.

**The forking_controller section** (row I2; T-03c, R114). `lab_test` reads the deliberate containment mutation's
report from its output file (`controller.I2.txt`) and writes it, as it does the boundary_probe's, as a complete section
file `forking_controller.<label>.trace` that autorun prints after lab_test's section. Only lines in the forms below are
written, re-made from their parsed values (so no text of the controller's reaches the serial log as it printed it),
one per report line in its order, then a count of the lines it could not read:
```
=== CRASHLAB BEGIN forking_controller.<label>
escaped_child_pid=<n>
setpgid rc=<n> errno=<n> pid=<n> pgid=<n>
lidar_open who=<parent|child> rc=<n> errno=<n>
running who=<parent|child> pid=<n> pgid=<n>
fork_failed
unparsed_lines=<n>
=== CRASHLAB END forking_controller.<label> rc=0
```
It is the controller's own word, kept for the record: no judge takes a fact from it. The escape is shown by the
runner's `getpgid` reads on the EXIT line and the child's identity by simd's CLIENT line of its pid; the evidence check
requires the section's `escaped_child_pid` to equal EXIT's `escaped_pid`. A report with more lines than lab_test holds
(16) is INCONCLUSIVE, never cut.

## Kernel trace (T-05)
Beside the plant trace, a lab run can carry a QNX kernel trace of some rows: what the kernel recorded about every
thread while the row ran. It is extra evidence. It never decides a row's `TEST` line or a verdict, and the plant
trace above is unchanged by it. Rulings R66 and R70; `docs/evidence/T-05/plan.md`.

**Which rows.** `locks/ktrace` holds one line: `none`, or row labels `C1` .. `C8` separated by single spaces
(today `C6 C7`). `make image PROFILE=lab` stages it as `/data/crashlab/ktrace-rows`, blob-checked against HEAD and
hashed in the manifest like `autorun.sh`, and writes into the manifest `ktrace_rows=<rows|none>` and, when rows are
named, `sdp_tracelogger_sha256=<hex>` (the SDP's `x86_64/usr/sbin/tracelogger`). It cannot be set from the command
line.

**Capture** (`target/tests/lab_test.c`, `target/include/lab_ktrace.h`). For a named row, around the row's runner:
1. start `/system/bin/tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=<row> -f
   /dev/shmem/crashlab.<row>.kev` (daemon mode; wide events; continuous; 64 kernel buffers per CPU; the Interrupt
   class off) and wait until its output file exists;
2. `TraceEvent(_NTO_TRACE_START)`; run the row exactly as without a trace; `TraceEvent(_NTO_TRACE_STOP)`;
3. 500 ms later send tracelogger one `SIGTERM` and wait up to 5 s for it to exit (ruling R72: in daemon mode it
   does not end after the stop, `docs/evidence/T-05/stop-u1.md`), then read the file and take its SHA-256.

`lab_test` prints, inside its own section:
```
KTRACE-ROWS <rows|none>
KTRACE-LOG <row> <a line tracelogger printed>
KTRACE row=<row> state=<state> tracelogger_exit=<n> kev_bytes=<n> kev_sha256=<hex|none> tracelogger_sha256=<hex> logger_lines=<n> start_ms=<n> stop_ms=<n> start_errno=<n> stop_errno=<n>
```
| Field | Meaning |
|---|---|
| `state` | `ok`, or the first step that did not happen: `start_failed` (tracelogger could not be started, or ended before the trace was started), `not_ready` (its file did not appear within 5 s), `trace_start_failed`, `trace_stop_failed` (the `TraceEvent` call failed; its errno is in `start_errno` / `stop_errno`), `stop_signal_failed` (the `SIGTERM` could not be sent), `stop_timeout` (tracelogger was still running 5 s after the `SIGTERM` and was killed), `exit_nonzero` (it did not exit with status 0; a signal that ends it counts as this), `no_file`, `over_capacity` |
| `tracelogger_exit` | its exit status; 128 + the signal if a signal ended it (143: the `SIGTERM` itself; 137: killed); -1 if it never ended |
| `kev_bytes`, `kev_sha256` | the trace file's size and SHA-256, taken in the guest after tracelogger ended. A file over the limit is not hashed and is reported as limit + 1 bytes |
| `tracelogger_sha256` | the SHA-256 of `/system/bin/tracelogger` as the guest read it |
| `logger_lines` | how many lines tracelogger printed (at most 20 are shown as `KTRACE-LOG` lines) |
| `start_ms`, `stop_ms` | from starting tracelogger to the trace being started; from the stop to tracelogger's end (the 500 ms before the signal included) |

Only a capture whose state is `ok` can be evidence. Any other state means that row has no kernel trace: `lab_test`
removes the file, so it is never dumped. `ok` says that every step happened and tracelogger exited with status 0.
It does **not** say the trace is complete: that is decided only by the host's completeness checks (every tick of
simd to the last, consecutive CONTROL buffer numbers, every kernel-call entry with its exit, `traceprinter`
decoding without error); a trace that was cut off is INCONCLUSIVE, never used in part (R72).
**`over_capacity` is a capacity limit** (16 MiB per row), reported as such, never as a malformed trace.
tracelogger is always ended before the next row (by its pid, with `SIGKILL` if the `SIGTERM` did not end it).

The line words are chosen so that the evidence parser ignores them: none starts with a word it owns (`TRACE`, `LOG`
and the others in "Parser rules"). The lab's evidence check (`host/a6_check.py`) and the checker read none of them.

**Out of the guest.** After the plant traces, `autorun.sh` prints each trace file left in `/dev/shmem` as the
binaries are printed (T-01b R22):
```
=== CRASHLAB KDUMP BEGIN <row> <bytes>
<od -An -tx1 -v>
=== CRASHLAB KDUMP END <row>
```
These lines exist only in the raw console log, which stays under `build/` with its SHA-256 recorded. In the
committed `serial.log`, `host/serial_dump.py` replaces each section by one line,
`ktrace <row>: <bytes> B, sha256 <hex>, dump: ok|bad`, writes the bytes to `ktrace/<row>.kev` in the run folder, and
writes the report `ktrace.txt`:
```
ktrace_rows=<rows|none>
row=<row> state=.. tracelogger_exit=.. kev_bytes=.. kev_sha256=.. dump_bytes=.. dump_sha256=.. match=yes|no tracelogger_sha256=.. sdp_tracelogger_sha256=.. tracelogger_match=yes|no logger_lines=.. usable=yes|no
problem: <reason>
overall=OK|PROBLEM
```
- `match=yes`: the dump is well formed and is the file `lab_test` hashed in the guest (same size, same SHA-256).
- `usable=yes`: `state=ok`, `match=yes`, the guest's tracelogger is the SDP's (`tracelogger_match=yes`), and
  tracelogger printed nothing (`logger_lines=0`). Only a usable trace may be shown as evidence.
- A **problem** makes the whole run INCONCLUSIVE (`dump_check_rc=3`), like a binary whose dump does not match: a
  truncated, malformed, repeated or oversized dump; a dump inside a program's section, or of a row the manifest does
  not name; a row with `state=ok` and no dump, or whose dump is not the file the guest hashed; a dump of a capture
  that is not `ok`; a named row without exactly one `KTRACE` line; a `KTRACE` line outside `lab_test`'s section, for
  an unnamed row, or with a repeated key; a `KTRACE-ROWS` line that is missing, repeated or not the manifest's rows.
- A row whose state is not `ok` and that has no dump is **not** a problem of the run: the run stays COMPLETE and
  that row has no kernel trace (`usable=no`).
- A `KDUMP` marker that is ever left in a committed log is a malformed marker to the evidence parser, so that run
  fails the evidence check by itself.
- A run whose manifest names no row has neither `ktrace.txt` nor a `ktrace/` folder.

`host/a5-check.sh` allows a tracked `.kev` only at `docs/evidence/T-<card>/runs/<run>/ktrace/<row>.kev`, and reads
each as bytes for the home folder and the login name.

**Decoding** needs the SDP's host `traceprinter`, which needs the QNX license:
`make ktrace-decode RUN=<lab run id>` (outside the sandbox) decodes every row with `match=yes` twice into
`build/ktrace/<run>/<row>.txt`, requires both passes to be non-empty and identical, and writes `decode.txt` (the
tool's SHA-256, the first lines it prints, each command, the size and SHA-256 of every input and output). The
kernel trace's own format is QNX's; this project reads it only through `traceprinter`'s text.

**Markers** (T-04d, ruling R166; `target/include/sim_marks.h`). simd stamps its own control cycles and fault onsets
into the kernel trace, so the trace and QNX System Profiler show the lab's cycle numbers beside the kernel's thread
states. Each marker is a QNX user simple event, class `_NTO_TRACE_USER`, made with
`TraceEvent(_NTO_TRACE_INSERTSUSEREVENT, event, data0, data1)`. The QNX 8.0 C Library Reference, TraceEvent(),
"User-generated trace events", says these commands need no `PROCMGR_AID_TRACE` ability, and that the event is the
caller's choice from `_NTO_TRACE_USERFIRST` to `_NTO_TRACE_USERLAST` (0 .. 1023).

| Event | data0 | data1 | When simd makes it |
|---|---|---|---|
| 1000, the cycle mark | the cycle k (simd's tick), 0 .. `ticks_total` | `ticks_total` | tick 0: after the core's start, before the first TimerSettime; tick k >= 1: after the core's step of tick k, before the timer's re-arm |
| 1001, the fault mark | the tick of the FAULT line | the fault's number, 1 .. 5 for F1 .. F5 | right after its tick's cycle mark (F1, F4, F5, and F2/F3 in a replay), or right after the signal (a live F2/F3) |

traceprinter prints them as class `USREVENT` (the IDE: "User Event"), followed by the event number (the SAT guide,
"User class"). simd ignores the call's result and records nothing about a marker, so the plant trace above does not
change. With no trace running, nothing depends on what the call does. A marker never decides a row or a verdict.

**How traceprinter 1.02 prints them** (T-04d R206, from the R199 trial's 1 405 user events,
`docs/evidence/T-04d/trial/trial.md`). The class is padded to 16 columns, then comes the event field `EVENT:<n>`,
then one of two forms:
- form A: `, d0:0x<8 hex> d1:0x<8 hex>`, with the comma in column 18 of the event field;
- form B: `STR:"<text>", d0:0x<8 hex> d1:0x<8 hex>`, from column 19.
`<text>` is d0's own bytes, little endian, up to its first NUL byte. traceprinter prints form B exactly when those
bytes are all printable (0x20 .. 0x7e; none at all counts), for example `STR:""` for d0 = 0 and `STR:"~"` for d0 =
126. `host/ktrace.py` reads exactly these two forms, with:
- the padding as printed for the event number's width;
- the STR text equal to d0's bytes;
- form A only where those bytes are not printable.
Any other user-event line refuses the text: the SAT guide's unpadded form, a string event, a d0 with no NUL in its four
bytes.

**Who made a marker.** No pid or tid is printed on a user event, so the decoder infers it: a marker belongs to the
thread last seen running on its CPU before it, and its report says so. Any process may insert user events, so the
marker check (check 5) refuses a marker whose inferred thread is not simd's thread 1: DISAGREE. A marker with no
running event before it on its CPU has no inferred thread: INCONCLUSIVE.

**What else the check requires**, in a run made after R166:
- every cycle has exactly one cycle mark, in its own cycle by the trace's TimerSettime alignment;
- every FAULT line has exactly one fault mark, in that line's cycle.
Anything but AGREE makes a FAIL row's kernel facts INCONCLUSIVE in the run report. A trace the decoder refuses gets
"kernel facts: INCONCLUSIVE; marker check not run" (R204), and the report counts its traced rows by result. Kernel
traces of runs made before R166 (`PRE_R166_TRACED_RUNS`) have no markers, and are read as before.

**What a kernel trace does not show.** Events the kernel dropped because its buffers were full are not in it (the
host's later checks look for the signs). It is a recording made in emulation, with tracing switched on, which adds
load to the rows it covers.

## The T-07 form (the new section form; T-07, spec D8.3 (a) and D8.7 (a), R326 item 3, R329)
Every run simd makes from T-07 on, live or replay, is in this form. It is a committed section's form plus two line
kinds; every other line keeps the form described above (the 1D SCENARIO and TRACE lines included), and every committed
section keeps its own form. The readers learn it in T-12 (R326 item 1; R329 on Q-L1: `host/evidence.py`, the checker's
reader, `host/a6_check.py`, and lab_test's and sim_test's `target/include/sim_trace_read.h`); until then each of them
refuses a section in this form, and a run made in it has no verdict.
```
=== CRASHLAB BEGIN simd.<label>
SCENARIO ...
REPLAY ...                       (replay mode only)
LAUNCH prefix=/dev/sim contract=<4|5> plant=1d
... per tick k: STALL (if any), TRACE k, CYCLE k, CONTACT (at the contact tick), then the tick's events ...
SUMMARY ...
=== CRASHLAB END simd.<label> rc=<exit code>
```
```
LAUNCH prefix=/dev/sim contract=<4|5> plant=1d
CYCLE <tick> deadline_ns=<n> wall_ns=<n> done_ns=<n> msgs=<n>
```
| Line | Field | Meaning |
|---|---|---|
| LAUNCH | | how this simd was launched: exactly one line, right after SCENARIO (and REPLAY), printed with them before tick 0 |
| LAUNCH | `prefix` | the path prefix simd attached its devices under: `/dev/sim` unless simd is given `--prefix P` (T-11, spec D6.6 (a); new in v5; a contract-4 run under another prefix is refused before any attach) |
| LAUNCH | `contract` | the contract version the run is under. It is every new-form run's record of its contract (R329 on Q-L2): a version-4 scenario prints the committed SCENARIO line unchanged, `contract_version=4` included, so LAUNCH is where its version shows |
| LAUNCH | `plant` | `1d` (the 2D cards add `2d`) |
| CYCLE | | one per tick, ticks 0 .. `ticks_total` in order, each right after its tick's TRACE line, kept in its own buffer of `ticks_total + 1` records and printed with the other records after the last tick (no I/O while the ticks run). Fields in this order, decimal |
| CYCLE | `deadline_ns` | the deadline simd armed for this tick's pulse, `CLOCK_MONOTONIC` (for tick 0: the arm time, which is also its `wall_ns`) |
| CYCLE | `wall_ns` | when the tick started: the TRACE line's `wall_ns` |
| CYCLE | `done_ns` | when the tick's step 10 had ended (`docs/scenario-format.md`, "Ticks"): simd reads the clock once more after its armed fault and its due log replies |
| CYCLE | `msgs` | the spec's words (D8.3 (a)): "the client messages simd handled during the previous cycle". Exactly (R329): every message and client pulse simd's dispatch loop handled between the previous tick pulse and this one, the tick pulse itself not counted; 0 for tick 0, since no message is handled before tick 0. Opens, reads, writes, devctls, closes, and the unblock and disconnect pulses all count |
- **Lateness** (spec D4.1 (a), measure 2): for each tick k from 1, `wall_ns − deadline_ns`, and the overrun `done_ns −
  deadline_ns`. Tick 0 is the arm time and is not judged. The committed sections' tick lateness above (measure 1) is
  unchanged; SUMMARY's `max_lateness_ns` keeps that meaning.
- **SUMMARY** keeps its committed form: it counts no CYCLE line (a reader counts `ticks_total + 1` of them itself).
- **Not replay input.** LAUNCH and CYCLE are not accept-log lines; the accept log is as above.
- **Determinism** (the addition to the claim above): a replay prints its own LAUNCH, equal to the live run's, and its
  own CYCLE lines, which may differ.
- **Cost** (plan Q-P7, arithmetic): 32 bytes of memory per CYCLE record; about 85 bytes of serial log per CYCLE line
  at 11-digit times, and one LAUNCH line of 42 bytes per section. The dump time is measured on the block's runs.

### Faults new in v5 in the T-07 form (T-07; plan Q-P2)
A version-5 scenario can declare F6 and F7 (`docs/scenario-format.md`, "Keys new in v5"). Their FAULT lines keep the
FAULT shape (`FAULT <tick> F<n> key=value ...`, each key once, in this order):
```
FAULT <f6_at_tick> F6 event=onset variant=<a|b> ticks=<n|none>
FAULT <f6_at_tick + f6_ticks> F6 event=end variant=<a|b>
FAULT <f7_at_tick> F7 priority=<n> threads=<n> ticks=<n|none>
```
- F6's end line exists only when `f6_ticks` is a number; it can be at `ticks_total`, which is recorded (the scenario's
  FAULT lines are step 7 of the last tick, before the run ends).
- In a tick the scenario's FAULT lines come in the order F1, F4, F5, F6, F7 (F5 is at tick 0 only, where none of the
  others can be), then the armed F2/F3 (spec D7.2 (a)); an F6 end and an F7 onset in one tick print in that order.
- Like F1, F4 and F5 they are made from the scenario in live and replay mode alike, are compared by the determinism
  claim, and are never accept-log input (the accept-log parser refuses every FAULT line but F2 and F3).
- simd's fault mark (`Markers` above) carries their numbers, 6 and 7, as `data1`.
- The SCENARIO line of a version-5 file carries `contract_version=5` and the declared keys before the constants
  (`docs/scenario-format.md`, "Keys new in v5"); a version-4 file's SCENARIO line is unchanged.
- During F6 the TRACE line's `range_rep_mm`, `rep_tick` and `rep_valid` are the reading of tick `f6_at_tick - 1`,
  which is what a read during the tick gets (in variant b, what a read would get; a held read gets the reading of the
  fault's end tick, `docs/device-contract.md`, "Faults new in v5").

### The runner and F7's hog in the T-07 form (T-07, card scope 5; R326 item 6; R329 Q-L3, Q-L5, C1)
`runner ... [--hog PATH]`: for a scenario that declares F7 (and only then; either way round is refused, exit 2) the runner
starts the hog, `target/runner/hog.c`, a lab program of its own (no busy work in simd or the runner). Before anything
starts it refuses a row that breaks D7.2 (F2 with F3, a fault given twice, F7 declared twice; exit 2, the reason on
stderr), reading the scenario's F7 keys with its own reader (`target/include/run_faults.h`); simd's parser stays the
grammar's judge. From T-11 (R365 item 3; new in v5) the runner first refuses every file-level rule and every F6, F7
and F8 key rule simd's parser refuses, with the parser's reason on stderr and exit 2 (`rf_scenario_check`, the same
header): for such a file stderr holds the parser's line, not the D7.2 text above (an F7 key given twice:
`line 14: duplicate key 'f7_priority' (first on line 12)`). Steps:
1. after the device wait, before the controller: the hog, in its own process group, under uid and gid 1001 (no passwd
   entry) and the security type `default__hog` (tag `hog`; `target/secpol/lab-policy.txt`, Part 3), never root, at
   the children's start priority, with SIGUSR1 and SIGTERM blocked and its output on `DIR/hog.<label>.txt`, with
   `--priority <f7_priority> --threads <f7_threads> --wall-ms <W>`;
2. in the wait loop (a poll every 10 ms of the motor's tick): SIGUSR1 (go) at the first poll that reads a tick
   `>= f7_at_tick`, SIGTERM at the first that reads `>= f7_at_tick + f7_ticks`;
3. after simd ends: SIGTERM if it still runs (`f7_ticks=none`, or simd ended first), at most 5 s, then SIGKILL to its
   group, recorded.
`W` is `f7_ticks x 10` ms (with `none`: the ticks left after `f7_at_tick`) when `f7_priority` is above the runner's 35:
then neither the runner nor simd can run while the hog spins, so its own bound ends it (R329 Q-L3). Below 35 it is that
plus 2000 ms, a backstop a normal row does not reach. The runner section gains one line in an F7 row (every other row's
section is unchanged):
```
HOG path=<file> hog_sha256=<hex> pid=<n> pgid=<n> cred_uid=1001 cred_gid=1001 settypeid=hog wall_ms=<n> go_tick=<n|none> term_tick=<n|none|end> hog=<exited:N|signaled:N|running> killed_by_runner=<0|1>
```
`go_tick` and `term_tick` are the ticks the runner's polls read when it sent the two signals (`end`: simd had ended).

**The hog's own record** (`DIR/hog.<label>.txt`, its stdout; it opens no device, R329 C1):
```
HOG pid=<n> uid=<n> gid=<n> type=<name|?> type_errno=<n> priority=<n> threads=<n> wall_ms=<n> start_ns=<n|none> stop_ns=<n> stop_by=<signal|wall|before_go|thread_create_failed>
HOG-THREAD <i|main> policy=<SCHED_FIFO|SCHED_RR|SCHED_OTHER|?> priority=<n> errno=<n>
```
- `uid`, `gid` and `type` are the hog's own view (`getuid`, `getgid`, libsecpol's `secpol_type_id` and
  `secpol_get_type_name`; `?` with its errno when it cannot read the type). A5 requires them to agree with the HOG
  line's `cred_uid`, `cred_gid` and `settypeid` (R329 C1).
- `start_ns` and `stop_ns` are the hog's `CLOCK_MONOTONIC` at its go and at its stop, the clock simd's CYCLE lines
  use; the hog's start and stop ticks are read on the host by placing them on the run's CYCLE `wall_ns` (R329 C1).
- One `HOG-THREAD` line per busy thread (the `SCHED_FIFO` priority it reads back once it runs, `SchedGet`'s
  `sched_curpriority`) and one for the main thread, which runs at `min(priority + 1, 63)` so it can stop the others.
- The busy threads spin on one flag and call nothing; the record is printed after they have been joined, so the hog
  does no I/O while it spins.

### F8, HAM and the runner (T-07b; R328 items 3-5, R346 Q-D1, Q-D3, Q-D5; new in v5)
**F8's FAULT line.** A version-5 scenario can declare F8 (`f8_at_tick`, `docs/scenario-format.md`, "Keys new in
v5"). Its FAULT line has F2's fields under F8's name:
```
FAULT <f8_at_tick> F8 signal=SIGKILL pgid=<n> sent=<0|1>
```
- simd makes it when it delivers the runner's armed fault 8 (SIGKILL to the controller's process group), never
  from the scenario: in its tick it comes after the scenario's FAULT lines, after the armed F2/F3's place (a run
  that declares F8 never has an armed F2 or F3). An F7 onset in the same tick prints before it.
- Unlike F6 and F7, it is accept-log input, as F2/F3 are ("Accept log and replay" above).
- simd's fault mark carries 8 as `data1`, right after the signal.

**The runner on an F8 row.** For a scenario that declares F8 the runner, before anything starts, refuses `--fault
F2` or `--fault F3`, reads and hashes HAM's configuration file (`/data/crashlab/ham.conf`), and refuses a file that
does not parse, a `restart_line` that is not the row's `--controller`, and controller arguments (exit 2). With HAM
not running it exits 8. After the controller's spawn it runs `ham_setup attach <label> <pid>` (anything but exit 0
is rc 8, with no arm), then arms fault 8 at `f8_at_tick` (the ARM line names `fault=F8`). After the run, before
the cleanup's signals, it runs `ham_setup detach <label>`, SIGKILLs each controller HAM restarted (each named by a
new launcher record) and, after the user's processes are reaped, confirms each gone. On F8 rows only, the runner
section gains one line after ARM, and EXIT gains two fields after `timeout`; every other row's section is byte for
byte as before (the ARM, RUN and EXIT lines above are unchanged for them):
```
HAM conf_sha256=<hex> entity=<name> attach_rc=<n|none> detach_rc=<n|none> restarted_pid=<n|none|many> restarted_killed=<0|1|none> policy_enforced=<0|1>
... timeout=<0|1> restarted_pid=<n|none|many> restarted_gone=<0|1|none>
```
`restarted_pid` is the restarted controller's pid when there is one (`many`: more than one; `none`: HAM restarted
nothing). `restarted_killed` is 1 when the runner's SIGKILL reached every one, and `restarted_gone` 1 when every one
was confirmed gone (`kill(pid, 0)` gave ESRCH); `user_gone` needs that too. `restarted_pid=overflow` (T-11, R352 E1,
R367; new in v5): a listing of the launcher's records held more than the 64 the runner keeps, so the runner signals
no pid taken from a record, prints `restarted_killed=0` and `restarted_gone=0` (and `user_gone=0`), still ends the
controller's user's processes, and exits 9.

**HAM's set-up program** (`target/runner/ham_setup.c`), as root in `default`; the program that runs a boot's rows
runs `start` once before the boot's first F8 row and `stop` once after its last:
```
HAMSTART conf_sha256=<hex> ham_sha256=<hex> libham_sha256=<hex> pid=<n|none> ms=<n> result=<OK|step>
POLICY policy_enforced=<0|1> libsecpol=<0|1> secpolgenerate=<0|1> secpol_open=<0|1> secpol_open_errno=<n>
HAMCALL <call> rc=<n> errno=<n>
HAMSTOP rc=<n> ham_gone=<0|1>
```
HAMSTART and POLICY are `start`'s; `attach` and `detach` print one HAMCALL line per libham call (`rc` is 0 or -1
for a call that returns a handle); HAMSTOP is `stop`'s. The two binary hashes are of the image's copies.

**The launcher** (`target/runner/ham_launch.c`), which HAM runs to restart the controller, writes one line to its
own record, `<launch_records>/ham_launch.<pid>.txt`, before it runs the restart line in the same pid:
```
HAMLAUNCH pid=<n> ppid=<n> mono_ns=<n> type0=<name> setgid=<step> setuid=<step> transition=<step> type=<name> uid=<n> euid=<n> gid=<n> egid=<n> pgid=<n> sid=<n> result=<exec|refused:<step>>
```
A step is `ok`, `failed:<errno>` or `none` (not reached). If the exec returns, one more line, `HAMLAUNCH_EXEC
pid=<n> errno=<n>`, and the launcher exits 2.

## The 2D form (T-17; R361 items 1 and 2; spec D8.1 (a), D8.2 (a), D8.7 (a); new in v5)
A run of a 2D scenario file (`docs/scenario-format.md`, "Keys new in v5": a file with any 2D key) prints its section
in the T-07 form above, with five line kinds in their 2D form: SCENARIO, LAUNCH, TRACE, CONTACT and ACCEPT. Every
other line keeps the form given above: REPLAY, STALL, CYCLE, WRITER, CLIENT, LOG, DENIED, FAULT (F1 keeps
`person_x_mm` only) and SUMMARY (its `contact` is the first contact tick, of the person or an obstacle; it counts no
CONTACT line). A 1D file's run prints every line as above, byte for byte. A section holds one form: a 2D section
with a 1D TRACE, CONTACT or ACCEPT line, or a 1D section with a 2D one, is malformed. The readers learn this form in
T-12 (R361 item 3); until then no 2D run is published or judged. New in v5.

**SCENARIO.** `SCENARIO sha256=<hex> file=<basename>`, the 1D keys, `contract_version=5` and the declared F6, F7 and
F8 keys as above, then the 2D part, the constants, two 2D constants and the mode, each piece after one space:
```
plant=2d robot_start_y_mm=<n> robot_heading_mdeg=<n> person_y_mm=<n> person_radius_mm=<n> yaw_accel_mrad_s2=<n>
obstacle=<x1>,<y1>,...,<xn>,<yn>        (one per obstacle, in id order; none when the file has none)
goal=<x1>,<y1>,<x2>,<y2>
robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10
robot_width_mm=500 wmax_mrad_s=2000 mode=<live|replay>
```
These pieces are one line in the record. Every 2D key is printed, its default when the file leaves it out; the
numbers of an obstacle and of the goal are printed as parsed, so they equal the file's text. With 16 obstacles of 6
vertices and every field at its widest, the keys and constants are 2125 characters (`plan_arith.txt` in
`docs/evidence/T-17/`); the whole line adds the hash, the file name and the mode.

**LAUNCH.** `LAUNCH prefix=/dev/sim contract=5 plant=2d`: `plant=2d` in place of `1d` (spec D8.7 (a)). A 2D file is
always under contract 5.

**CLIENT and RUN** (T-11; new in v5). A 2D run attaches `/dev/sim/scan` as well, and a granted open of it is a
CLIENT line in the form above with `device=scan`. On every contract-5 run (2D, or 1D with `contract_version=5`) the
runner's RUN line ends ` prefix=<path>` after `args=<n>`: the folder of the device paths the runner opens
(`/dev/sim`). A contract-4 run's RUN line is as above, byte for byte (R346 Q-D3, R368).

**TRACE** (spec D8.2 (a)): the 1D line's fields up to `contact`, then the 2D fields, then `wall_ns`, still last; 50
fields after the word TRACE, in one line:
```
TRACE <tick> <x_um> <v_um_s> <cmd_mm_s> <state> <range_true_mm> <range_rep_mm> <rep_tick> <rep_valid> <person>
      <contact> <y_um> <heading> <w> <cmd_w_mrad_s> <goal> <beam_0> <beam_1> ... <beam_32> <wall_ns>
```
The fields, from `docs/scenario-format.md`, "The 2D plant (new in v5)":
- `x_um`, `v_um_s`: the front centre's x and the speed along the heading. `cmd_mm_s`, `state`, `rep_tick`,
  `rep_valid`, `person` and `wall_ns`: as in 1D. `contact`: 1 from the first contact tick on (the person or any
  obstacle).
- `range_true_mm`: beam 16 of the true scan; `range_rep_mm`: beam 16 of the reported scan (the v1 lidar reading).
- `y_um`: the front centre's y.
- `heading`: θ, the heading as a binary angle, 0 .. 4294967295 (2^32 units per turn, counter-clockwise from the x
  axis; 1073741824 is a quarter turn).
- `w`: the yaw rate in binary-angle units per second, signed, counter-clockwise positive (a multiple of 200).
- `cmd_w_mrad_s`: the commanded yaw rate in mrad/s after the tick's lease check, signed.
- `goal`: 1 from the goal's first tick on, else 0.
- `beam_0` .. `beam_32`: the reported scan's 33 ranges in mm, 0 .. 10000, beam 0 first (45° to the right of the
  heading): every range 10000 while the scan is invalid, and the held scan during F6 ("The scan").

**CONTACT** (spec D8.1 (a)): one line per contact record ("Footprint and contact"), at the record's tick, in the
place of the 1D CONTACT line (after the tick's CYCLE line): the person's first, then obstacles in id order.
```
CONTACT <tick> with=<person|id> x_um=<n> y_um=<n> heading=<n>
```
- `with`: `person`, or the obstacle's id, 1 .. 16 (its place in the file's order).
- `x_um`, `y_um`, `heading`: the robot's front centre and heading at that tick, as on the tick's TRACE line.
- A run has at most 17. The first is at the contact tick; several can share a tick, and a later one can come after
  it, since the robot is held still but the person can appear on it.
- A 2D run given no full-scan records (simd always keeps them) prints no CONTACT line, since the robot's y and heading
  at a tick are kept only there; its contact tick stays in TRACE's `contact` field and SUMMARY's `contact`, and the run
  ends incomplete (`complete=0`, rc 3), every tick lost (R363).

**ACCEPT** (positional, as the 1D line):
```
ACCEPT <tick> <seq> <velocity_mm_s> <yaw_rate_mrad_s>
```
- `yaw_rate_mrad_s`: the accepted command's yaw rate in mrad/s, signed; 0 for a contract-1 command (12 bytes, no yaw
  rate), the only kind a controller can send before the motor command of T-11. From T-11 (new in v5) a version-2
  command (16 bytes) carries a yaw rate, and the accepted command's is the one recorded.
- It is accept-log input. The accept log of a 2D section holds this form; the core's accept-log parser takes it
  only with a 2D scenario file and the 1D form only with a 1D file (anything else is a malformed line, rc 2). The
  yaw rate's magnitude must be at most 9999 there, as the velocity's; a yaw rate the motor refuses (above 2000 in
  magnitude, reason 7 `YAW`) stops the replay with rc 4, as any refused entry does.
- The extraction pattern of "Accept log and replay" is unchanged. The determinism claim holds as written, with the
  2D TRACE fields, every 2D CONTACT line and the 2D ACCEPT lines in it, and LAUNCH compared as in the T-07 form.

**Memory and serial cost** (arithmetic, `docs/evidence/T-17/plan_arith.txt`; estimates until the first QNX 2D run
measures them, T-11): a 2D run keeps 296 more bytes of record memory per tick (the full scan's record; 17760296 bytes
for 60000 ticks) and prints a TRACE line of about 300 characters (330 at most with a 13-digit `wall_ns`). simd
refuses a 2D run whose record memory it cannot allocate as it refuses a 1D one (`simd: out of memory for the trace`,
exit 1, before any device is attached). A 1D run allocates and prints as before.
## REJECT and the allowance records (T-11b; spec D3.3, D3.4, D8.4 (a)-D8.7 (a); new in v5)
Lines new in a section of the T-07 form (and the 2D form), each new in v5:
```
REJECT <tick> pid=<n> device=<motor|log|lidar|scan> reason=<word> seq=<n> bytes=<n>
FAULT 0 F5 delay_max=<n>
```
- **REJECT** (spec D8.5 (a), D3.4): one line for each message a device refuses for its content or size during ticks
  0 .. `ticks_total`, printed among its tick's events in the order they happened. Recorded evidence only: it is not
  accept-log input (the parser refuses it), no plant rule reads it, and a replay (which has no clients) has none.
- `pid`: the kernel's client pid of the message, as on CLIENT. `seq`: for the motor, the `seq` its REJECT event
  records ("Events devctl": 0 for `SIZE` and `EXPIRED`); 0 for the other devices. `bytes`: the write's size, or the
  size the read asked for.
- `reason`, by device: motor `SIZE`, `MAGIC`, `VERSION`, `VELOCITY`, `SEQ`, `EXPIRED` or `YAW` (the command's reason,
  "Validation order and error codes"); log `SIZE` (over 256 bytes, `EMSGSIZE`) or `EMPTY` (0 bytes, `EINVAL`, when the
  write reaches simd); lidar and scan `SHORT` (a read smaller than the reading, `EMSGSIZE`). No other refusal is a
  REJECT: `EAGAIN`, `EBADF`, `EBUSY`, `EPERM` (DENIED records a policy's), `ENOTTY` and `ENOSYS` refuse no content,
  and `/dev/sim/ctl`, the lab's own device, has no REJECT.
- **Buffer** (spec D8.6 (a)): REJECT records have their own buffer of 4096; SUMMARY's `reject_total` counts every
  refusal of ticks 0 .. `ticks_total`. Past the first 4096 a refusal is counted and not kept, and `lost` and
  `complete` do not change.
- **SUMMARY** in this form carries `reject_total=<n>` between `max_lateness_ns` and `lost` (0 in a replay).
- **F5 in an allowance run** (`docs/scenario-format.md`, "Allowance keys"; OR2): `delay_max` is the largest delay the
  scenario can give a write (the larger of `log_delay_max` and the largest `log_delay` override), at least 1. A run
  that is not an allowance run keeps `FAULT 0 F5 log_latency_ticks=<n>`.
- **The SCENARIO line** of an allowance file carries the allowance keys and leaves out `lidar_latency_ticks` and
  `log_latency_ticks` (`docs/scenario-format.md`, "Allowance keys").
- **Each value used, from the records** (spec D8.4 (a): simd writes no compliance verdict). The scenario file alone
  gives every d_n and L_k. The section's LOG lines, in file order, are writes 1, 2, ...: for `replied` and `lost`,
  `done_tick − tick` is d_n; for `unblocked` and `closed`, `tick <= done_tick < tick + d_n`; for `end`,
  `tick + d_n > ticks_total`. TRACE k, outside F6: with `rep_valid` 1, `tick − rep_tick` is L_k; with `rep_valid` 0,
  k < L_k; during F6 it holds F6's reading. A value no record shows (a write n after the last LOG line) is unused.
  A section with `lost` above 0 shows only part of them.
- **Determinism** (the addition to the claim above, spec D8.5 (a)): REJECT lines join DENIED and CLIENT, and SUMMARY's
  `reject_total` joins the fields that may differ (a replay has no clients).
- The readers learn these lines in T-12 and refuse them until then (spec D8.7 (a)).
- **Cost:** 4096 records of 32 bytes (128 KiB) beside the other buffers; about 70 bytes of serial log per REJECT line.
- **The runner's exit code** (R375, T11-02): it is the first failure's, and 9 only when the overflow is the only one;
  a run whose HAM attach failed (8) or whose simd failed (4) keeps that code, and its EXIT line still shows
  `restarted_pid=overflow`.
