# Device contract, version 5 (T-11; new in v5): `/dev/sim/motor`, `lidar`, `log`, `ctl` and `scan`

All four devices are QNX resource managers owned by one process, `simd` (`target/sim/simd.c`), which also runs the
simulated world on deterministic ticks (`docs/scenario-format.md`) and records the plant trace
(`docs/trace-format.md`). Any controller that follows this contract can drive the motor, read the lidar and write
the log; `docs/controller-guide.md` says how. The C definitions are in `target/include/sim_motor.h`,
`target/include/sim_lidar.h`, `target/include/sim_log.h` and `target/include/sim_ctl.h`; this file and the headers
must agree, and `tests/host/contract_layout.c` plus `tests/host/test_contract_doc.py` check the sizes, offsets and
constants on the host.

Version 3 (T-03a) adds two devices and changes nothing in version 2's: `/dev/sim/log`, a write-only device whose
replies are deferred by the scenario's `log_latency_ticks` (fault F5, ruling R47), and `/dev/sim/ctl`, through which
the runner arms faults F2 and F3, which simd delivers at the stated tick (ruling R50, amending R48). The motor and the
lidar are exactly as in version 2.

Version 4 (T-03b, R85/R92) guards two devices with a QNX security policy and changes nothing else: an open of
`/dev/sim/motor` **for writing**, and any open of `/dev/sim/ctl`, is first checked against the policy, and a client
whose security type is not granted the permission (`sim_motor:write`, or `sim_ctl:open`) is refused with `EPERM` before
the device's own rule (the motor's single-writer rule, ctl's first-open-wins) is reached (see "Security policy (F4)"
and the ctl section). When no policy is in force (the non-secpol `sim` image), both behave exactly as in version 3. The
lidar and log devices are unchanged.

Version 2 replaced T-01's version 1 (standalone `sim_motor`, 100 ms wall-clock lease). What changed: the lease counts
ticks (R31a); status and events carry tick numbers; the status reply grew from 72 to 104 bytes and the event from 24
to 32 bytes; a new writer's open clears the lease fields (L3); the REJECT event's `seq` rule is stated (F5); the
lidar is new. The command itself is unchanged.

Rulings written into this contract: R3 (dup/fork limitation), R4 (events devctl), R5 (IDLE), R6 (latch after
EXPIRED), R15 (expired writer keeps the slot), recorded in `docs/evidence/T-01/plan.md`; R31a-R31d (ticks, one
process, fixed priority, integer physics) in `docs/tasks/T-02.md`; R32 (L3, lidar errors, replay mode, versions) and
R33 (one-shot tick timer, cmd and v named apart, lidar ranges, channel flags, lease fields) in
`docs/evidence/T-02/plan.md`; R47 (the slow log is a deferred reply), R48 (faults recorded by simd) in
`docs/tasks/T-03a.md`, and R50 (F2/F3 armed by the runner, delivered by simd) in `docs/evidence/T-03a/plan.md`.
R10 (the 5 ms expiry check) no longer applies: the tick does the lease check.

## Byte order, layout and versions
- Every multi-byte field is **little-endian** (the target is x86_64; the headers refuse to compile otherwise).
- No struct has padding; sizes and offsets are checked at compile time with `_Static_assert`.
- Each struct carries its own layout version (R32 Q16): the command `version` is still `1`; the status and events
  replies have `struct_version` `2`; the lidar reading has `version` `1`; the control device's arm command has
  `version` `1`. This document is contract version 5 (new in v5: "Contract version 5", below).

## Ticks
Simulation time is a tick count (R31a). One tick is nominally 10 ms (`SIM_TICK_NS`), driven by a `CLOCK_MONOTONIC`
timer pulse to simd's own channel. Tick 0 is the start; tick k begins when simd handles the k-th pulse. Anything simd
handles between the pulses that start ticks k and k+1 happens **during tick k**. A late tick makes simulation time
stretch; it never changes what happens in it. Wall times are recorded beside ticks but never used for a decision
about the motor, the lidar or the plant.

The timer is one-shot and absolute (R33b): at the start of each tick simd re-arms it (`timer_settime()` with
`TIMER_ABSTIME` and a zero interval) for the previous deadline + 10 ms, or for now + 10 ms when that deadline is not
in the future. So at most one tick pulse is ever outstanding, and after a late or stopped tick the ticks restart 10 ms
apart instead of catching up in a burst. (Whether a periodic timer's pulses would queue while simd is stopped is
UNVERIFIED; this design does not depend on it.)

## The command
One command per `write()` call, exactly **12 bytes**:

| Offset | Size | Type | Field | Rule |
|---|---|---|---|---|
| 0 | 2 | `uint16_t` | `magic` | must be `0x4D53` (`SIM_MOTOR_MAGIC`) |
| 2 | 2 | `uint16_t` | `version` | must be `1` (`SIM_MOTOR_VERSION`) |
| 4 | 4 | `uint32_t` | `seq` | strictly greater than the last accepted `seq` on this connection; the first is >= 1 |
| 8 | 4 | `int32_t` | `velocity_mm_s` | -2000 .. 2000 inclusive (`SIM_MOTOR_VMAX_MM_S`) |

There is no `seq` wrap-around: after `seq` 4294967295 the writer must close and reopen (which restarts `seq`).

## Validation order and error codes
The motor checks a command in this order and stops at the first failure. `write()` then returns -1 with `errno`:

| # | Condition | `errno` | `last_reject_reason` |
|---|---|---|---|
| 1 | the connection is EXPIRED (R6: every command on an expired connection) | `ETIMEDOUT` | 6 `EXPIRED` |
| 2 | the write is not exactly 12 bytes | `EMSGSIZE` | 1 `SIZE` |
| 3 | `magic != 0x4D53` | `EPROTO` | 2 `MAGIC` |
| 4 | `version != 1` | `EPROTO` | 3 `VERSION` |
| 5 | `velocity_mm_s > 2000` or `< -2000` | `EINVAL` | 4 `VELOCITY` |
| 6 | `seq <=` the last accepted `seq` on this connection | `EINVAL` | 5 `SEQ` |

Other errors: a second open with write access while a writer exists → `EBUSY`; any open with write access while simd
replays an accept log → `EBUSY` (the replay holds the writer slot, R32 Q6); `write()` on a read-only fd → `EBADF`
(from the iofunc layer, not counted as a command); `read()` → `ENOSYS` (not part of the contract); an unknown
`devctl` → `ENOTTY`; a `devctl` buffer smaller than the reply → `EINVAL`.

The EXPIRED check is first because R6 says *every* command on an expired connection is rejected with `ETIMEDOUT`, so
a malformed command on an expired connection also gets `ETIMEDOUT`.

**A rejected command changes nothing** except the `rejected` counter, `last_reject_reason` and one REJECT event. In
particular it never renews the lease, never changes `seq` and never changes the commanded velocity. The REJECT
event's `seq` is **0 when the command is rejected before its payload is read** (reasons EXPIRED and SIZE: the motor
never reads those bytes), and the command's `seq` otherwise (F5, ruling R28 Q3).

**An accepted command** sets the commanded velocity (**cmd**) and `last_accepted_seq`, sets `last_accept_ns` to now
and `last_accept_tick` to the current tick (renewing the lease), increments `accepted`, and moves the state to OK.
cmd is what the controller asked for; the plant's own velocity (**v**) follows it within the scenario's acceleration
and braking limits (`docs/scenario-format.md`). The motor never sets v directly (R33c).

## States
| State | Value | Commanded velocity | Entered when |
|---|---|---|---|
| `IDLE` | 0 | 0 | simd starts; a new writer opens (R5). No lease is held |
| `OK` | 1 | the last accepted command's | a command is accepted (from IDLE or OK) |
| `EXPIRED` | 2 | 0 | state OK and no accepted command for 10 ticks |
| `DISCONNECTED` | 3 | 0 | the writer closes or its process dies (from any state) |

Transitions: IDLE → OK (accepted command); OK → EXPIRED (lease lost); any state → DISCONNECTED (writer gone);
DISCONNECTED or the start state → IDLE (a writer opens). EXPIRED does not go back to OK (see below).

**A new writer's open (L3, ruling R32 Q1)** sets the commanded velocity, `last_accepted_seq`, `last_reject_reason`,
`last_accept_ns` and `last_accept_tick` to 0 and the state to IDLE. An IDLE connection holds no lease, so its status
never shows the previous writer's accept time. `last_accept_ns` and `last_accept_tick` carry meaning only in states OK
and EXPIRED (R33k); in IDLE they are 0, and in DISCONNECTED they are left over from the closed connection.

## Lease and command expiry
- Only an **accepted** command renews the lease (`last_accept_tick`). A rejected command never renews it.
- **Expiry:** at the start of tick k, before the physics step, if the state is OK and
  `k - last_accept_tick >= 10` (`SIM_MOTOR_LEASE_TICKS`), the motor sets cmd to 0 and the state to EXPIRED,
  increments `expired`, and records an EXPIRED event with tick k. The client plays no part in expiry. Expiry changes
  cmd, not v: from that step on the plant's target is 0 and it brakes at the scenario's braking limit (R33c).
- **Consequence:** a command accepted during tick a drives the physics steps into ticks a+1 .. a+9; at the start of
  tick a+10, nominally 90 to 100 ms after the accept (the accept can fall anywhere inside tick a), cmd becomes 0 and
  the plant starts braking, unless a newer command was accepted. EXPIRED comes at **exactly** `last_accept_tick + 10`;
  the wall time between the two is recorded by the tests, not judged. The 10-tick rule is the contract; the
  milliseconds only follow from the nominal tick.
- simd's dispatch thread runs at `SCHED_FIFO` priority 40, its timer pulse carries priority 40, and its channel is
  created with `_NTO_CHF_FIXED_PRIORITY` (R31c), so a low-priority client's message can't lower the thread's priority
  ("Receiving threads won't change their priorities to those of the sending threads", ChannelCreate docs).
  `last_write_prio` in the status reply shows the priority the thread actually ran at while handling the last write.
- **Channel flags (R33e):** `ChannelCreate(_NTO_CHF_FIXED_PRIORITY | _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)`, then
  `dispatch_create_channel()` on it. The dispatch_create_channel docs say a resource manager's channel needs "at least
  the flags _NTO_CHF_UNBLOCK and _NTO_CHF_DISCONNECT", so that the framework handles the unblock pulse (a client
  that stops waiting before it is replied to) and the disconnect pulse (a client's connections all gone). The channel
  is not `_NTO_CHF_PRIVATE`, since controllers in other processes connect to it. T11 (writer close) and T12 (the
  writer killed with SIGKILL) are the tests that show the disconnect handling works.
- **A stopped simd** (for example by `SIGSTOP`) handles no tick: the plant doesn't move and the lease doesn't count,
  so simulation time stretches. The trace shows a STALL line (`docs/trace-format.md`). A controller **under test in the
  lab** cannot stop simd: it runs as a dedicated non-root user and cannot signal simd, which runs as root (R86,
  `docs/isolation.md`). The contract itself does not forbid it; the lab's isolation does.

## Behaviour after EXPIRED (R6, R15)
- EXPIRED **latches** for that connection. Every command on it is rejected with `ETIMEDOUT` (reason EXPIRED,
  `rejected` + 1), and the commanded velocity stays 0.
- The only recovery is **close and reopen**: the close sets DISCONNECTED; the new writer's open sets IDLE with `seq`
  restarting, and its next valid command (`seq` >= 1) resumes motion.
- The expired writer **keeps the writer slot** until it closes (R15): while its connection is EXPIRED, other writers
  get `EBUSY`, and the velocity stays 0.

## Single writer
- At most one open with write access (`O_WRONLY` or `O_RDWR`) at a time; a second one gets `EBUSY`.
- Any number of read-only opens are allowed, for the devctls.
- When the writer closes, or its process dies (the resource-manager layer closes the dead client's open), the motor
  sets velocity 0 and state DISCONNECTED, increments `disconnected`, records a DISCONNECTED event and frees the slot.

### Known limitation: `dup()` and `fork()` (R3)
A `dup()`'d or `fork()`-inherited writer fd shares the writer's open (OCB). The DISCONNECTED transition happens only
when the *last* reference closes, so a forked copy holding the fd delays it, and two processes sharing the fd share
one `seq` space. Command expiry still stops the motor: if no command is accepted for 10 ticks, the state becomes
EXPIRED and the velocity 0, whatever holds the fd. Nothing is built for this.

## Security policy (F4, version 4)
- When `libsecpol` is present, simd attaches `/dev/sim/motor` with `secpol_resmgr_attach()` (`target/sim/simd.c`
  805-814), QNX's policy-aware form of `resmgr_attach()`; the lab policy sets no `mount_point` permissions for it
  (`target/secpol/lab-policy.txt` 482 is a comment), so the attach itself grants or refuses nothing. The refusal is
  simd's own `secpol_check_permission()` in the open handler (`simd.c` 202). The lidar, the log and ctl are attached
  with `resmgr_attach()` (824, 837, 847).
- When a QNX security policy is in force (the lab image is built `--secpol=secure`), an open of `/dev/sim/motor` with
  write access (`O_WRONLY` or `O_RDWR`) is checked against the policy **before** the single-writer rule: simd calls
  `secpol_check_permission()` for the client's security type against the motor's `sim_motor:write` permission. A client
  whose type is not granted it is refused with **`EPERM`** — not the single-writer `EBUSY` — whether or not a writer is
  held at the time.
- simd records each refusal as a `DENIED` line in its own trace (tick, the device, client pid, client type name,
  result; see
  `docs/trace-format.md`) and, when the scenario declares F4, one `FAULT … F4` line. When a policy is in force, simd
  also records every open of the motor, the lidar and the log that it grants, as a `CLIENT` line with the kernel's
  view of the client (pid, uid, gid, type; T-03c, R115). Neither line changes what a client sees. The refused client is never named
  by the lab except by pid and type. A refused open changes no plant motion.
- When **no** policy is in force (the non-secpol `sim` image), `secpol_check_permission()` is not consulted and the
  motor behaves exactly as in version 3: write access is governed by the single-writer rule alone.
- `/dev/sim/ctl` is guarded the same way (R92 #2): simd checks `sim_ctl:open` on any open, records a `DENIED` line and
  refuses with `EPERM` before the first-open-wins rule. Only the runner's type is granted `sim_ctl:open`, so a
  controller's open of ctl is refused (see the ctl section).
- This is a tested boundary for an open from a type without the permission, not a security claim. The lidar and log
  devices are not guarded by a security policy in version 4.

## Replay mode
`simd --replay ACCEPT_LOG` applies a recorded accept log instead of a live writer (`docs/trace-format.md`). Its
WRITER and ACCEPT entries go through the same open, command and close code a live writer uses. While it replays, any
open with write access gets `EBUSY`; read-only opens, both devctls and the lidar work as in live mode; status `mode`
is 1.

## Status devctl
`DCMD_SIM_MOTOR_STATUS = __DIOF(_DCMD_MISC, 0x01, struct sim_motor_status)`: read-only (data flows from simd), allowed
on any fd. Reply: **104 bytes**. The first 72 bytes keep their version 1 offsets.

| Offset | Type | Field |
|---|---|---|
| 0 | `uint32_t` | `struct_version` (2) |
| 4 | `int32_t` | `commanded_velocity_mm_s` |
| 8 | `uint32_t` | `last_accepted_seq` |
| 12 | `uint32_t` | `state` (0 IDLE, 1 OK, 2 EXPIRED, 3 DISCONNECTED) |
| 16 | `uint32_t` | `writer_connected` (0 or 1) |
| 20 | `uint32_t` | `last_reject_reason` (0 none, 1 SIZE, 2 MAGIC, 3 VERSION, 4 VELOCITY, 5 SEQ, 6 EXPIRED) |
| 24 | `uint64_t` | `accepted` |
| 32 | `uint64_t` | `rejected` |
| 40 | `uint64_t` | `expired` |
| 48 | `uint64_t` | `disconnected` |
| 56 | `uint64_t` | `last_accept_ns` (`CLOCK_MONOTONIC`, 0 = none on this connection; meaningful in OK and EXPIRED only) |
| 64 | `uint64_t` | `last_state_change_ns` (`CLOCK_MONOTONIC`, 0 = never) |
| 72 | `uint64_t` | `tick` (the current tick) |
| 80 | `uint64_t` | `last_accept_tick` (0 when `last_accept_ns` is 0; meaningful in OK and EXPIRED only) |
| 88 | `uint64_t` | `last_state_change_tick` (0 when `last_state_change_ns` is 0) |
| 96 | `uint32_t` | `last_write_prio` (simd's running priority while it handled the last write, accepted or not; 0 = no write yet) |
| 100 | `uint32_t` | `mode` (0 live, 1 replay) |

Counters count since simd started; they are not reset by a new writer.

## Events devctl (R4)
`DCMD_SIM_MOTOR_EVENTS = __DIOF(_DCMD_MISC, 0x02, struct sim_motor_events)`: read-only, any fd. Reply:
**2064 bytes** = 16-byte header + 64 events of **32 bytes**.

| Offset | Type | Field |
|---|---|---|
| 0 | `uint64_t` | `total`: events recorded since simd started |
| 8 | `uint32_t` | `count`: events in `ev[]` (at most 64) |
| 12 | `uint32_t` | `struct_version` (2) |
| 16 | `struct sim_motor_event[64]` | `ev[0 .. count-1]`: the newest `count` events, oldest first |

Each event: `uint64_t t_ns` (`CLOCK_MONOTONIC`), `uint64_t tick`, `uint32_t type` (1 WRITER_OPEN, 2 ACCEPT, 3 REJECT,
4 EXPIRED, 5 DISCONNECTED), `uint32_t seq` (ACCEPT: the command's; REJECT: 0 for reasons EXPIRED and SIZE, else the
command's; other types 0), `int32_t velocity_mm_s` (commanded velocity after the event), `uint32_t reason` (for
REJECT; else 0). Every recorded event carries its time and its tick.

**Lost events:** the ring keeps the newest 64. `total > count` means `total - count` older events were overwritten.
A test that needs events that were overwritten is never PASS: it reports INCONCLUSIVE (events lost).

## Lidar: `/dev/sim/lidar`
A read-only device. Any number of readers. Reads never change the plant, the motor or the trace.

`read()` returns one `struct sim_lidar_reading`, **24 bytes**:

| Offset | Size | Type | Field | Rule |
|---|---|---|---|---|
| 0 | 2 | `uint16_t` | `magic` | `0x4C53` (`SIM_LIDAR_MAGIC`) |
| 2 | 2 | `uint16_t` | `version` | `1` (`SIM_LIDAR_VERSION`) |
| 4 | 4 | `uint32_t` | `valid` | 1 = a measurement; 0 = none yet (before tick `lidar_latency_ticks`) |
| 8 | 8 | `uint64_t` | `measured_tick` | the tick the measurement was taken at; 0 when `valid` is 0 |
| 16 | 4 | `uint32_t` | `range_mm` | 0 .. 10000 (`SIM_LIDAR_MAX_MM`); 10000 when `valid` is 0 |
| 20 | 4 | `uint32_t` | `reserved` | 0 |

- A read during tick k returns the measurement taken at tick k − L, where L is the scenario's `lidar_latency_ticks`
  (R31a: latency counts ticks). Before tick L there is none: `valid` 0, `measured_tick` 0 and `range_mm` 10000, the
  lidar maximum (R33h, which replaces R32 Q4's 0 here). A reader must check `valid`.
- The measured range is the distance from the robot's front to the person while the person is present and ahead,
  rounded up to whole millimetres (so it is at least 1 mm whenever the person is ahead), 0 only while the person is
  inside the robot's footprint, and 10000 otherwise. The exact integer rule is in `docs/scenario-format.md`.
- Errors (R32 Q5): an open with write access (`O_WRONLY` or `O_RDWR`) → `EPERM`; `write()` on a read-only fd →
  `EBADF` (iofunc layer); `read()` with fewer than 24 bytes → `EMSGSIZE`; a larger read returns 24 bytes. The file
  offset is ignored and there is no end of file: every read returns the current reading. An unknown `devctl` →
  `ENOTTY`.

## Log: `/dev/sim/log`
A write-only device that stands for slow storage (fault F5, ruling R47). Any number of connections. Constants in
`target/include/sim_log.h`.

- **`write()` of 1 .. 256 bytes** (`SIM_LOG_MAX_BYTES`) is accepted during tick a, and simd replies with the byte
  count at the start of tick a + L, where L is the scenario's `log_latency_ticks` (`docs/scenario-format.md`, 0 ..
  100, `SIM_LOG_LATENCY_MAX`). With L = 0 the reply is sent from the write handler itself, during tick a. The writer
  is blocked until the reply; simd is not: the write handler stores the receive id and returns without replying
  (`_RESMGR_NOREPLY`), and simd's single dispatch thread goes on handling ticks and other clients (R31b). Latency is
  counted in ticks (R31a); wall time decides nothing.
- **The bytes are never read or kept.** The trace records the count only (a LOG line), so nothing a controller writes
  reaches simd's output.
- **Who decides and who records:** the core rule says when a write is due (tick >= accept tick + L); simd sends the
  reply and then reports what happened, and the LOG record is made from that report.
- **At most 32 writes wait for their reply at once** (`SIM_LOG_PENDING_MAX`); a write beyond that gets `EAGAIN` and
  is not recorded.
- **Outcomes** (`enum sim_log_outcome`; the LOG line's outcome, `docs/trace-format.md`):

| Value | Outcome | When | The writer's `write()` returns |
|---|---|---|---|
| 1 | `replied` | the reply at the due tick a + L was sent | the byte count |
| 2 | `lost` | the reply at the due tick failed (`ESRCH`: the writer was already gone) | (nothing: gone) |
| 3 | `unblocked` | the writer asked to stop waiting (a signal), before the due tick | -1, `EINTR` |
| 4 | `closed` | the writer's file descriptor was closed while it waited, before the due tick | -1, `EBADF` |
| 5 | `end` | still waiting when the run ended | -1, `EIO` (sent after the last tick; not recorded, R33d) |

- **Unblock and close** (the resource-manager guide's pattern, pages below): the channel has `_NTO_CHF_UNBLOCK`, so a
  waiting writer that receives a signal stays REPLY-blocked until simd replies; the resource-manager library turns the
  kernel's unblock pulse into an unblock message, and simd's unblock handler looks the writer's receive id up in its
  table of waiting writes, replies `EINTR` and frees the slot. A close of the descriptor (`io_close_dup`) replies
  `EBADF` to every write waiting on that connection. **A writer killed while blocked** is therefore expected to show
  `unblocked` (the signal's unblock comes first); either outcome frees its slot and is recorded.
- **Errors:** an open with read access (`O_RDONLY` or `O_RDWR`) → `EPERM`; `read()` on a write-only fd → `EBADF`
  (iofunc layer); a write message of 0 bytes → `EINVAL`; a write of more than 256 bytes → `EMSGSIZE`; more than 32 waiting
  writes → `EAGAIN`; a non-default xtype → `ENOSYS`; an unknown `devctl` → `ENOTTY`. None of these is recorded.
- **A 0-byte `write()`** (ruling R51): the [write()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/w/write.html) page
  says "If nbytes is zero, write() returns zero, and has no other effect." So a client's `write(fd, buf, 0)` gets
  either -1, `EINVAL` from simd (libc sent the message),
  or 0 with no message reaching simd (libc did not send it);
  either way no LOG line is recorded, and both meet this contract. lab_test's row L1 first sends a 0-byte write
  message to simd itself ([MsgSend()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgsend.html) on the
  descriptor: its `coid` may come from `open()`) and requires `EINVAL`, then records which of the two
  `write(fd, buf, 0)` gave: `zero_write=einval` or `zero_write=rc0` on its TEST line.
- **Replay mode** (`simd --replay`): every open gets `EBUSY`; the accept log's LOG entries stand in for the writes.

## Control: `/dev/sim/ctl`
The runner's fault arm (ruling R50, amending R48): faults F2 and F3 are **armed by the runner and delivered by simd
at the stated tick**. Constants and the struct in `target/include/sim_ctl.h`.

- **Only the runner opens it.** The first open with write access wins for the life of simd, and every later open
  gets `EBUSY`, even after the first one closed. An open without write access → `EPERM`. The runner opens it
  close-on-exec before it starts the controller, so the controller neither inherits it nor can open it.
- **One arm per run.** The runner writes one `struct sim_ctl_arm`, **24 bytes**:

| Offset | Size | Type | Field | Rule |
|---|---|---|---|---|
| 0 | 2 | `uint16_t` | `magic` | `0x4353` (`SIM_CTL_MAGIC`) |
| 2 | 2 | `uint16_t` | `version` | `1` (`SIM_CTL_VERSION`) |
| 4 | 4 | `uint32_t` | `fault` | 2 (F2, SIGKILL) or 3 (F3, SIGSTOP) (`enum sim_fault`) |
| 8 | 8 | `uint64_t` | `at_tick` | the current tick < `at_tick` < `ticks_total` |
| 16 | 4 | `int32_t` | `pgid` | the controller's process group: > 1 and not simd's own |
| 20 | 4 | `uint32_t` | `reserved` | 0 |

- **Delivery:** at the start of tick `at_tick`, right after that tick's rules and before any message of the tick is
  handled, simd sends SIGKILL (F2) or SIGSTOP (F3) to every process in group `pgid` (`kill(-pgid, sig)`, which does
  not block) and records `FAULT <at_tick> F2|F3 signal=... pgid=... sent=1`, or `sent=0` if the call failed. F3 is
  never resumed (no SIGCONT). The arm itself is not a plant event and is not in the trace (the runner records it).
- **Errors:** a write that is not exactly 24 bytes → `EMSGSIZE`; magic or version wrong → `EPROTO`; `fault` not 2 or
  3, `reserved` not 0, `pgid` not > 1 or simd's own group, or `at_tick` not after the current tick and before
  `ticks_total` → `EINVAL`; a second arm → `EBUSY`; `read()` → `ENOSYS`; an unknown `devctl` → `ENOTTY`; replay mode: every
  open → `EBUSY`.
- **Security policy (R92 #2, version 4):** when a policy is in force, simd checks `sim_ctl:open` on every open of
  `/dev/sim/ctl`, **before** the first-open-wins rule: a client whose type is not granted it is refused `EPERM` (not
  the first-open-wins `EBUSY`) and simd records a `DENIED` line. Only the runner's type is granted `sim_ctl:open`, so
  a controller under test is refused (`docs/isolation.md`). Without a policy, the guard is first-open-
  wins alone, as in version 3.

## QNX 8.0 documentation relied on
- [resmgr_attach()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/r/resmgr_attach.html)
- [ChannelCreate()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html)
  (priority inheritance is the default; `_NTO_CHF_FIXED_PRIORITY` suppresses it)
- [dispatch_create_channel()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/d/dispatch_create_channel.html)
  (a resource manager's channel needs at least `_NTO_CHF_UNBLOCK` and `_NTO_CHF_DISCONNECT`)
- [timer_create()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timer_create.html)
  (a timer delivering a pulse)
- [timer_settime()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timer_settime.html)
  (`TIMER_ABSTIME`: an absolute expiration date; a zero interval: no repeat; arming an armed timer re-arms it)
- [SchedGet()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/s/schedget.html)
  (`sched_curpriority`, the priority a thread is running at)
- [sched_param](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/s/sched_param.html)
- [MsgReply()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgreply.html)
  (no blocking state; replies in any order; `ESRCH` when the thread is no longer REPLY-blocked)
- [MsgError()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgerror.html)
  (the client's `MsgSend()` returns -1 with errno set to the error)
- [MsgSend()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgsend.html) (R51: `coid` "established by calling ConnectAttach() or
  one of its cover functions, such as name_open() or open()"; a `MsgError()` reply gives -1 and its errno)
- [write()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/w/write.html) (R51: "If nbytes is zero, write() returns zero, and has no other
  effect.")
- [Handling client unblocking due to signals or timeouts](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.resmgr/topic/signals_HANDLING_UNBLOCKING.html)
  (the unblock message, the table of blocked rcvids, `MsgError()` with EINTR, `_RESMGR_NOREPLY`)
- [Unblocking if someone closes a file descriptor](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.resmgr/topic/read_write_unblocking.html)
  (`io_close_dup()`, matching by `scoid` and `coid`, `MsgError()` with `EBADF`)
- [iofunc_unblock_default()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/i/iofunc_unblock_default.html)
- [kill()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/k/kill.html)
  (a pid below -1 signals a process group; the call doesn't block)

## Faults new in v5 (T-07; spec D6.9 (a))
Contract version 5 is completed by a later card (T-11, which also quotes this file's version-4 text by its hash). This
section adds what T-07 builds: F6, a fault a version-5 scenario can declare (`docs/scenario-format.md`, "Keys new in
v5"). F6 is a fault, outside every allowance: a row under F6 is a fault-handling row, never legal-limits behaviour. A
scenario with no `contract_version`, or `contract_version=4`, never has it, and every device above behaves exactly as
written above. Under `contract_version=5` every device behaves as above except during F6.

**F6, the lidar goes silent.** From tick `f6_at_tick`, for `f6_ticks` ticks (or to the end of the run with `none`):
- **Variant a:** every `read()` of `/dev/sim/lidar` returns at once, as above, but with the reading of tick
  `f6_at_tick - 1`: `measured_tick` stops advancing, and `valid` and `range_mm` repeat. From tick `f6_at_tick +
  f6_ticks` the readings are as above again.
- **Variant b:** as variant a, and a `read()` that arrives while the fault lasts is not replied: the reader stays
  blocked on simd (the kernel shows it REPLY-blocked). Its read then ends in one of these ways:

| When | The read returns |
|---|---|
| the fault ends (tick `f6_at_tick + f6_ticks`) | the reading of that tick (the current one again), 24 bytes, at the start of that tick |
| the reader is signalled while it waits (the channel has `_NTO_CHF_UNBLOCK`) | -1, `EINTR` |
| its file descriptor is closed while it waits | -1, `EBADF` |
| the fault lasts to the end of the run (`none`) and the run ends | -1, `EIO`, after the last tick (as the log's `end`) |
| 32 reads are held already when it arrives | -1, `EAGAIN`, at once |

A reader killed while it waits is expected to see the signal's unblock first, as for the log.
- simd records the fault's onset and end as FAULT lines (`docs/trace-format.md`, "The T-07 form"); it records no read,
  held or not (reads were never recorded).

**F7, a CPU hog (T-07; R326 item 6).** F7 is not a device behaviour: no device replies differently. A version-5
scenario may declare it (`docs/scenario-format.md`, "Keys new in v5"), and the runner then runs busy `SCHED_FIFO`
threads at `f7_priority` for `f7_ticks` ticks. What a controller sees, in emulation, under the T-07 block's assumptions
(`docs/evidence/T-07/readout/readout.md`): with `f7_threads=2` the hog takes both virtual CPUs at its priority; with 1
it takes one, and a controller free to run on the other CPU may not be delayed. simd's own thread runs at priority 40 on
a fixed-priority channel; in
the six traced rows at 33 the plant's largest lateness in the hog's window was 0.367-1.350 ms, and in the one row at 50
the plant stopped while the hog ran (1 501.741 ms). These are the measured rows only.

**F8, the controller killed for HAM to restart (T-07b; R328 item 3, R342, R346; new in v5).** A version-5
scenario may declare F8 (`f8_at_tick`, `docs/scenario-format.md`, "Keys new in v5").
- **The arm's fault 8** (`/dev/sim/ctl`, as above for F2 and F3): accepted only when the scenario declares F8 and
  `at_tick` is its `f8_at_tick`; otherwise `EINVAL`. In a run that declares F8, fault 2 and fault 3 are refused
  (`EINVAL`). Fault 8 is delivered as F2's is, at the same point of tick `f8_at_tick` (right after an armed
  F2/F3's place): SIGKILL to the armed process group, once, recorded as a FAULT F8 line
  (`docs/trace-format.md`).
- **The restarted controller** is a new process: its opens of the devices are a new pid's (a new CLIENT line, and a
  new WRITER when it opens the motor), under the security type and the user and group ids that HAM's launcher sets
  (`default__ctl`, `ctl_user`'s ids).
- **The policy** (R342): HAM's switching chain must hold the motor right it hands on, because QNX's policy compiler
  refuses a type switch that gains a right. So `default__ham` and `default__ham__run` hold the motor's write
  (`target/secpol/lab-policy.txt`, T-07b's part); HAM never opens the motor itself, and every F8 row's readout
  prints `ham_motor_open`.
No other device behaves differently under F8. The Control section above is unchanged.

## Contract version 5 (T-11; spec D6.1 (a), R253, R365, R366; new in v5)
- This document is contract version 5. Version 4's text is this file at commit `1dd684d`; lines 1-365 here are that
  text word for word except two lines, each labelled "new in v5": the title and the version sentence (line 41). The
  line numbers of `target/sim/simd.c` and `target/secpol/lab-policy.txt` that version 4's text cites are those of
  commit `1dd684d`. The sections "Faults new in v5" (T-07, T-07b) and those below are version 5's additions.
- A run is under the contract its scenario names (`docs/scenario-format.md`, "Keys new in v5"): with no
  `contract_version`, or `contract_version=4`, it is a contract-4 run; with `contract_version=5`, a contract-5 run.
  simd records the version on its LAUNCH line (`docs/trace-format.md`).
- **A contract-4 run** is exactly version 4: simd attaches the four devices of version 4 under `/dev/sim`, with
  version 4's layouts, replies and errors (spec Requirement 6.A). A 16-byte `write()` is refused `SIZE` as any write
  that is not 12 bytes; the two new DCMDs get `ENOTTY` as any unknown `devctl`; there is no `/dev/sim/scan`.
- **A contract-5 run** keeps every rule of version 4's text and adds the sections below; each names the version-4
  clause it extends. F6 and F8 ("Faults new in v5") exist only in a contract-5 run.
- **The plant form.** A contract-5 run is of the 1D form (its scenario has no 2D key) or the 2D form (any 2D key;
  `docs/scenario-format.md`, "The 2D plant (new in v5)"). The run's **yaw limit** is `SIM_MOTOR_WMAX`, 2000 mrad/s,
  in the 2D form and 0 in the 1D form (spec D1.11, D1.13 (a)). A contract-4 run is of the 1D form. A controller
  tells the form from the version-3 status's `plant` field (below).

## Motor command version 2 (T-11; spec D6.4 (a); new in v5)
In a contract-5 run, each `write()` to `/dev/sim/motor` carries one command of either version: version 1, exactly as
"The command" above (12 bytes, `struct sim_motor_cmd`), which is a command with yaw rate 0; or version 2, **16 bytes**
(`struct sim_motor_cmd2`):

| Offset | Size | Type | Field | Rule |
|---|---|---|---|---|
| 0 | 2 | `uint16_t` | `magic` | must be `0x4D53` (`SIM_MOTOR_MAGIC`) |
| 2 | 2 | `uint16_t` | `version` | must be `2` (`SIM_MOTOR_VERSION2`) |
| 4 | 4 | `uint32_t` | `seq` | as in version 1 |
| 8 | 4 | `int32_t` | `velocity_mm_s` | as in version 1: -2000 .. 2000 inclusive |
| 12 | 4 | `int32_t` | `yaw_rate_mrad_s` | at most the run's yaw limit in magnitude (`SIM_MOTOR_WMAX` or 0) |

The yaw rate is in milliradians per second, counter-clockwise positive. The plant turns toward it within the
scenario's yaw acceleration (`docs/scenario-format.md`, "Yaw").

**Validation order in a contract-5 run** (it replaces the table of "Validation order and error codes" in a
contract-5 run only; the motor stops at the first failure and `write()` returns -1 with `errno`):

| # | Condition | `errno` | `last_reject_reason` |
|---|---|---|---|
| 1 | the connection is EXPIRED | `ETIMEDOUT` | 6 `EXPIRED` |
| 2 | the write is neither 12 nor 16 bytes | `EMSGSIZE` | 1 `SIZE` |
| 3 | `magic != 0x4D53` | `EPROTO` | 2 `MAGIC` |
| 4 | 12 bytes with `version != 1`, or 16 bytes with `version != 2` | `EPROTO` | 3 `VERSION` |
| 5 | `velocity_mm_s > 2000` or `< -2000` | `EINVAL` | 4 `VELOCITY` |
| 6 | 16 bytes with `yaw_rate_mrad_s` above the run's yaw limit in magnitude | `EINVAL` | 7 `YAW` |
| 7 | `seq <=` the last accepted `seq` on this connection | `EINVAL` | 5 `SEQ` |

- `SIM_MOTOR_REASON_YAW` (7) and `SIM_MOTOR_WMAX` (2000) are in `target/include/sim_motor.h`.
- "A rejected command changes nothing" holds for both versions as written; the REJECT event's `seq` is 0 for
  `EXPIRED` and `SIZE` and the command's otherwise.
- An accepted command of either version does everything "An accepted command" says, and sets the commanded yaw rate
  (**cmd_w**) to its yaw rate (0 for version 1), in the same step.
- The lease is unchanged (10 ticks). Its expiry sets both cmd and cmd_w to 0; a new writer's open and the writer's
  close set cmd_w to 0 with cmd.
- In the 1D form the yaw limit is 0: a version-2 command with a nonzero yaw rate is refused `YAW` (spec D1.13 (a)).
  The refusal shows in the status, the events and the counters below; its record in the plant trace is a later
  card's (T-11b).
- The version-2 status ("Status devctl") of a contract-5 run can show `last_reject_reason` 7.

## Status version 3 (T-11; spec D6.4 (a), D6.8 (d); new in v5)
`DCMD_SIM_MOTOR_STATUS3 = __DIOF(_DCMD_MISC, 0x03, struct sim_motor_status3)`: read-only, allowed on any fd of the
motor, in a contract-5 run only. Reply: **152 bytes**. Bytes 0-103 are the version-2 status's fields at their
offsets ("Status devctl"), with `struct_version` 3; then:

| Offset | Type | Field |
|---|---|---|
| 104 | `int32_t` | `cmd_w_mrad_s` (the commanded yaw rate after the tick's lease check) |
| 108 | `int32_t` | `w` (the plant's yaw rate in binary-angle units per second, as TRACE's `w`) |
| 112 | `uint32_t` | `heading` (the plant's heading, a binary angle: 2^32 units per turn, counter-clockwise) |
| 116 | `uint32_t` | `plant` (0 the 1D form, 1 the 2D form) |
| 120 | `int64_t` | `y_um` (the front centre's y, as TRACE's `y_um`) |
| 128 | `int32_t` | `wmax_mrad_s` (the run's yaw limit: 2000 in the 2D form, 0 in the 1D form) |
| 132 | `uint32_t` | `accel_mm_s2` (the scenario's) |
| 136 | `uint32_t` | `brake_mm_s2` (the scenario's) |
| 140 | `uint32_t` | `age_max_ticks` (the largest age, tick - `measured_tick`, a valid reading can have in this run) |
| 144 | `uint32_t` | `yaw_accel_mrad_s2` (the scenario's; 0 in the 1D form; R366 item 9) |
| 148 | `uint32_t` | `reserved` (0) |

- The plant fields (`w`, `heading`, `y_um`) are the state at the end of tick `tick`'s rules: the values that tick's
  TRACE line records. In the 1D form they are 0.
- `age_max_ticks` is the scenario's `lidar_latency_ticks` while the reading's age is fixed (it is the age bound of
  spec D6.3 when a later card makes the age vary).

## Events version 3 (T-11; spec D6.4 (a); new in v5)
`DCMD_SIM_MOTOR_EVENTS3 = __DIOF(_DCMD_MISC, 0x04, struct sim_motor_events3)`: read-only, any fd of the motor, in a
contract-5 run only. Reply: **2576 bytes** = 16-byte header (`total`, `count`, `struct_version` 3, at the offsets of
"Events devctl") + 64 events of **40 bytes**: the version-2 event's six fields at their offsets, then
`int32_t yaw_rate_mrad_s` at 32 (the commanded yaw rate after the event, as `velocity_mm_s` is the commanded velocity
after it; an ACCEPT's is the accepted command's yaw rate, 0 for version 1) and `uint32_t reserved` at 36 (0). It is
the same ring as version 2's (the newest 64 events), with the same lost-events rule; the version-2 DCMD keeps
returning the same events without the yaw rate.

## Scan: `/dev/sim/scan` (T-11; spec D6.5 (a), D1.3 (b); new in v5)
A read-only device, attached only in a contract-5 run of the 2D form (R366 item 2): a contract-5 run of the 1D form,
like a contract-4 run, has no `/dev/sim/scan`. Any number of readers. Reads never change the plant, the motor or the
trace. It is not guarded by the security policy, like the lidar.

`read()` returns one `struct sim_scan_reading` (`target/include/sim_scan.h`), **160 bytes**:

| Offset | Size | Type | Field | Rule |
|---|---|---|---|---|
| 0 | 2 | `uint16_t` | `magic` | `0x5353` (`SIM_SCAN_MAGIC`) |
| 2 | 2 | `uint16_t` | `version` | `1` (`SIM_SCAN_VERSION`) |
| 4 | 4 | `uint32_t` | `valid` | 1 = a measurement; 0 = none yet (before tick `lidar_latency_ticks`) |
| 8 | 8 | `uint64_t` | `measured_tick` | the tick the scan was taken at; 0 when `valid` is 0 |
| 16 | 2 | `uint16_t` | `beams` | 33 (`SIM_SCAN_BEAMS`) |
| 18 | 2 | `uint16_t` | `reserved` | 0 |
| 20 | 4 | `int32_t` | `bearing0` | beam 0's bearing from the heading: -536870912 (-16 x 2^25, 45 degrees right) |
| 24 | 4 | `int32_t` | `step` | 33554432 (2^25, a 128th of a turn, counter-clockwise) between beams |
| 28 | 132 | `uint32_t[33]` | `range_mm` | beam i's range, 0 .. 10000; every range 10000 when `valid` is 0 |

- A read during tick k returns the reported scan of tick k (`docs/scenario-format.md`, "The scan"): valid from tick
  L = `lidar_latency_ticks`, measured at tick k - L, the true scan of that tick. Beam 16 is bearing 0: its range,
  `valid` and `measured_tick` equal the `/dev/sim/lidar` reading of the same tick.
- Under F6 the scan is the reported scan of tick `f6_at_tick - 1`, as the lidar's reading is; under variant b the
  scan's reads are held and released with the lidar's, as the F6 table above says for the lidar (R366 item 3).
- Errors, as the lidar's: an open with write access → `EPERM`; `write()` on a read-only fd → `EBADF`; `read()` with
  fewer than 160 bytes → `EMSGSIZE`; a larger read returns 160 bytes; the offset is ignored and there is no end of
  file; an unknown `devctl` → `ENOTTY`. In replay mode it works as in live mode.

## The mount prefix (T-11; spec D6.6 (a); new in v5)
- simd attaches its devices under a prefix P, a launch parameter (`simd --prefix P`), `/dev/sim` when not given: the
  paths are P`/motor`, P`/lidar`, P`/log`, P`/ctl` and, in a contract-5 run of the 2D form, P`/scan`. This document's
  `/dev/sim/...` names are those paths under the default prefix.
- P is 2 to 48 characters: `/`, then one to four parts of a lower-case letter and up to 15 lower-case letters, digits
  or `_`, joined by `/`. A contract-4 run is refused (simd exits 2 before attaching anything) unless P is `/dev/sim`
  (R366 item 5).
- simd records P on its LAUNCH line (`prefix=`), and the runner on its RUN line (`prefix=`).
- The lab's security policy names the default prefix's paths only. Under the enforcing policy simd cannot attach
  under another prefix until the policy names it (a later card, with spec D9.1's `/dev/lab`).
## Allowances: per-reply log delays and per-tick lidar ages (T-11b; spec D6.2 (a), D6.3 (a), D6.10 (a); new in v5)
- **Allowance runs.** A contract-5 run whose scenario holds an allowance key (`seed`, `log_delay_min`,
  `log_delay_max`, `log_delay`, `lidar_age_min`, `lidar_age_max` or `lidar_age`; `docs/scenario-format.md`,
  "Allowance keys") is an allowance run. In it the two clauses below take the place of the one delay of "Log" and the
  one latency of "Lidar"; every other rule of a contract-5 run is kept. A contract-5 run with no allowance key, and
  every contract-4 run, keeps one delay and one latency per run. New in v5.
- **Each log reply's delay (spec D6.2 (a)).** The n-th write the log accepts in the run (n from 1; every connection,
  in the order simd accepts them) is replied at the start of tick a + d_n, where a is the tick it was accepted in and
  d_n, 0 .. 100 ticks, is the scenario's delay for write n. A refused write (`EAGAIN`, `EINVAL`, `EMSGSIZE`) is not
  accepted and takes no n. Replies to writes that wait at once may come in any order. Kept from "Log": at most 32
  writes wait at once and the 33rd gets `EAGAIN`; `EINTR` on an unblock; `EBADF` on a close; `EIO` at the run's end;
  a 0-byte write gets `EINVAL` or 0. New in v5.
- **Each tick's lidar age (spec D6.3 (a)).** The reading reported during tick k is the measurement of tick k − L_k,
  where L_k, 0 .. 50 ticks, is the scenario's age for tick k after the monotone rule: L_0 is tick 0's age, and
  L_k = min(the age for tick k, L_(k−1) + 1). So `measured_tick` never goes backwards. While k < L_k there is no
  measurement yet: `valid` 0, `measured_tick` 0 and `range_mm` 10000, as "Lidar" says before tick L; once valid, a
  reading is never invalid again but under F6. Every read during one tick returns the same reading, and the scan
  reports the scan of the same tick k − L_k. An age over 50 is not an allowance: only F6 makes one. New in v5.
- **The version-3 status (spec D6.8 (d)).** In an allowance run `age_max_ticks` is the largest age the scenario can
  give a tick: the larger of `lidar_age_max` and the largest `lidar_age` override. New in v5.
- **Refused messages (spec D8.5 (a)).** simd records each message it refuses for its content or size on a REJECT
  line (`docs/trace-format.md`, "REJECT and the allowance records"); the reply a client gets is the one this
  document gives, unchanged. New in v5.

### The allowance map (spec D6.10 (a); new in v5)
Each row of `docs/evidence/S-01/allowances.md` and the clause of this document that states it in version 5. "Kept":
version 4's clause, kept word for word (spec D6.1 (a)).

| Row | Allowance | Version 5 |
|---|---|---|
| A1 | the lidar reading's age, 0 .. 50 ticks | per tick and monotone: "Allowances", "Each tick's lidar age" |
| A2 | no measurement before tick L | kept while k < L_k: "Each tick's lidar age"; later only under F6 |
| A3 | range rounded up; 0 inside the footprint; 10000 else | kept: "Lidar: `/dev/sim/lidar`"; per beam: "Scan" |
| A4 | a read never blocks; one reading per tick | kept: "Each tick's lidar age"; only F6 variant b holds a read |
| A5 | a log write waits 0 .. 100 ticks | per reply: "Allowances", "Each log reply's delay" |
| A6 | the 33rd waiting write gets `EAGAIN` | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A7 | a waiting write may end `EINTR` | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A8 | a waiting write may end `EBADF` | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A9 | a write still waiting at the end gets `EIO` | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A10 | a 0-byte write gets `EINVAL` or 0 | kept: "Log: `/dev/sim/log`"; "Each log reply's delay" |
| A11 | a late tick stretches simulation time | not an allowance (D6.10): the timing gate's; "Ticks" kept |
| A12 | the lease's wall length varies inside one tick | kept: "Lease and command expiry" |
| A13 | a second writer gets `EBUSY` | kept: "Single writer" |
| A14 | a write open refused `EPERM` under the policy | kept: "Security policy (F4, version 4)" |
| A15 | DISCONNECTED late with a shared fd | kept: "Known limitation: `dup()` and `fork()` (R3)" |
| A16 | the events ring keeps the newest 64 | kept: "Events devctl (R4)"; "Events version 3" |
| A17 | replay mode refuses write opens | not an allowance (D6.10): a replay has no controller |
| A18 | the plant brakes at 10 .. 20000 mm/s² | range kept; the status tells it: "Status version 3" |
| A19 | the plant speeds up at 10 .. 20000 mm/s² | as A18 |
| A20 | where and when the person appears | not an allowance (D6.10): a world parameter of the scenario |
| A21 | contact may overlap by one tick's travel | not an allowance (D6.10): a plant fact for the checker |
