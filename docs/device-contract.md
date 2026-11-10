# `/dev/sim/motor` device contract (T-01, version 1)

The simulated motor is a QNX resource manager at `/dev/sim/motor` (`target/motor/sim_motor.c`). Any controller that
follows this contract can drive it. The C definitions are in `target/include/sim_motor.h`; this file and the header
must agree, and `tests/host/contract_layout.c` plus `tests/host/test_contract_doc.py` check the sizes, offsets and
constants on the host. T-02 may extend the contract (card T-01, "What this card does not answer").

Rulings written into this contract: R3 (dup/fork limitation), R4 (events devctl), R5 (IDLE), R6 (latch after
EXPIRED), R10 (5 ms expiry check), R15 (expired writer keeps the slot). They are recorded verbatim in
`docs/evidence/T-01/plan.md`.

## Byte order and layout
- Every multi-byte field is **little-endian** (the target is x86_64; the header refuses to compile otherwise).
- No struct has padding; sizes and offsets are checked at compile time with `_Static_assert`.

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

Other errors: a second open with write access while a writer exists → `EBUSY`; `write()` on a read-only fd →
`EBADF` (from the iofunc layer, not counted as a command); `read()` → `ENOSYS` (not part of the contract); an unknown
`devctl` → `ENOTTY`; a `devctl` buffer smaller than the reply → `EINVAL`.

Plan §5 listed the EXPIRED check last. It is first here because R6 says *every* command on an expired connection is
rejected with `ETIMEDOUT`, so a malformed command on an expired connection also gets `ETIMEDOUT` (tested by T08).

**A rejected command changes nothing** except the `rejected` counter, `last_reject_reason` and one REJECT event. In
particular it never renews the lease, never changes `seq` and never changes the commanded velocity.

**An accepted command** sets the commanded velocity and `last_accepted_seq`, sets `last_accept_ns` to now (renewing
the lease), increments `accepted`, and moves the state to OK.

## States
| State | Value | Commanded velocity | Entered when |
|---|---|---|---|
| `IDLE` | 0 | 0 | the motor starts; a new writer opens (R5). No lease is held |
| `OK` | 1 | the last accepted command's | a command is accepted (from IDLE or OK) |
| `EXPIRED` | 2 | 0 | state OK and no accepted command for 100 ms |
| `DISCONNECTED` | 3 | 0 | the writer closes or its process dies (from any state) |

Transitions: IDLE → OK (accepted command); OK → EXPIRED (lease lost); any state → DISCONNECTED (writer gone);
DISCONNECTED or the start state → IDLE (a writer opens). EXPIRED does not go back to OK (see below).

## Lease and command expiry
- Only an **accepted** command renews the lease (`last_accept_ns`). A rejected command never renews it.
- **Expiry (R10):** a periodic `CLOCK_MONOTONIC` timer delivers a pulse to the motor's own channel every
  `SIM_MOTOR_EXPIRY_CHECK_NS` = **5 ms**. On each pulse, if the state is OK and `now - last_accept_ns >= 100 ms`
  (`SIM_MOTOR_LEASE_NS`), the motor sets the commanded velocity to 0 and the state to EXPIRED, increments
  `expired`, and records an EXPIRED event. The client plays no part in expiry.
- **Expected window:** EXPIRED is set between **100 and 105 ms** after the last accepted command, plus the clock
  granularity (`ClockPeriod()`, 1 ms in the T-01 runs) plus scheduling delay. The T-01 acceptance window (A3) is
  **[100, 120] ms**, measured on the motor's clock as `last_state_change_ns - last_accept_ns`. Timing figures are in
  emulation, under the assumptions listed in `docs/evidence/T-01/features.md`.
- The motor's thread runs at `SCHED_FIFO` priority 40, and the expiry pulse carries priority 40, so a low-priority
  client's inherited priority doesn't delay the check.

## Behaviour after EXPIRED (R6, R15)
- EXPIRED **latches** for that connection. Every command on it is rejected with `ETIMEDOUT` (reason EXPIRED,
  `rejected` + 1), and the commanded velocity stays 0.
- The only recovery is **close and reopen**: the close sets DISCONNECTED; the new writer's open sets IDLE with `seq`
  restarting, and its next valid command (`seq` >= 1) resumes motion.
- The expired writer **keeps the writer slot** until it closes (R15): while its connection is EXPIRED, other writers
  get `EBUSY`, and the velocity stays 0. Handling a frozen controller is the T-02 runner's job.

## Single writer
- At most one open with write access (`O_WRONLY` or `O_RDWR`) at a time; a second one gets `EBUSY`.
- Any number of read-only opens are allowed, for the devctls.
- When the writer closes, or its process dies (the resource-manager layer closes the dead client's open), the motor
  sets velocity 0 and state DISCONNECTED, increments `disconnected`, records a DISCONNECTED event and frees the slot.

### Known limitation: `dup()` and `fork()` (R3)
A `dup()`'d or `fork()`-inherited writer fd shares the writer's open (OCB). The DISCONNECTED transition happens only
when the *last* reference closes, so a forked copy holding the fd delays it, and two processes sharing the fd share
one `seq` space. Command expiry still stops the motor: if no accepted command arrives for 100 ms, the state becomes
EXPIRED and the velocity 0, whatever holds the fd. Nothing is built for this in T-01.

## Status devctl
`DCMD_SIM_MOTOR_STATUS = __DIOF(_DCMD_MISC, 0x01, struct sim_motor_status)`: read-only (data flows from the motor),
allowed on any fd. Reply: **72 bytes**.

| Offset | Type | Field |
|---|---|---|
| 0 | `uint32_t` | `struct_version` (1) |
| 4 | `int32_t` | `commanded_velocity_mm_s` |
| 8 | `uint32_t` | `last_accepted_seq` |
| 12 | `uint32_t` | `state` (0 IDLE, 1 OK, 2 EXPIRED, 3 DISCONNECTED) |
| 16 | `uint32_t` | `writer_connected` (0 or 1) |
| 20 | `uint32_t` | `last_reject_reason` (0 none, 1 SIZE, 2 MAGIC, 3 VERSION, 4 VELOCITY, 5 SEQ, 6 EXPIRED) |
| 24 | `uint64_t` | `accepted` |
| 32 | `uint64_t` | `rejected` |
| 40 | `uint64_t` | `expired` |
| 48 | `uint64_t` | `disconnected` |
| 56 | `uint64_t` | `last_accept_ns` (`CLOCK_MONOTONIC`, 0 = never) |
| 64 | `uint64_t` | `last_state_change_ns` (`CLOCK_MONOTONIC`, 0 = never) |

Counters count since the motor started; they are not reset by a new writer.

## Events devctl (R4)
`DCMD_SIM_MOTOR_EVENTS = __DIOF(_DCMD_MISC, 0x02, struct sim_motor_events)`: read-only, any fd. Reply:
**1552 bytes** = 16-byte header + 64 events of **24 bytes**.

| Offset | Type | Field |
|---|---|---|
| 0 | `uint64_t` | `total`: events recorded since the motor started |
| 8 | `uint32_t` | `count`: events in `ev[]` (at most 64) |
| 12 | `uint32_t` | reserved (0) |
| 16 | `struct sim_motor_event[64]` | `ev[0 .. count-1]`: the newest `count` events, oldest first |

Each event: `uint64_t t_ns` (`CLOCK_MONOTONIC`), `uint32_t type` (1 WRITER_OPEN, 2 ACCEPT, 3 REJECT, 4 EXPIRED,
5 DISCONNECTED), `uint32_t seq` (the command's, for ACCEPT and REJECT; else 0), `int32_t velocity_mm_s` (commanded
velocity after the event), `uint32_t reason` (for REJECT; else 0). Every recorded event carries its timestamp.

**Lost events:** the ring keeps the newest 64. `total > count` means `total - count` older events were overwritten.
A test that needs events that were overwritten is never PASS: it reports INCONCLUSIVE (events lost).

## QNX 8.0 documentation relied on
- [resmgr_attach()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/r/resmgr_attach.html)
- [ChannelCreate()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html)
  (priority inheritance is the default on channels)
- [timer_create()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timer_create.html)
  (a pulse event for a timer needn't be registered)
- [ClockPeriod()](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/clockperiod.html)
- [sched_param](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/s/sched_param.html)
