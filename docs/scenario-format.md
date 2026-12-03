# Scenario format and plant rules (T-02; T-03a adds `log_latency_ticks` and the FAULT records)

A scenario file sets the simulated world that `simd` runs (`simd --scenario FILE`). This document is the spec for
the file format and for every rule simd applies per tick: the motor lease (detail in `docs/device-contract.md`), the
physics, contact and the lidar. The rules are integer-only (R31d): positions in micrometres and velocities in
micrometres per second, both `int64`, and no floating point anywhere in simd, so the same inputs give byte-identical
traces. The C implementation is `target/include/sim_scenario.h` and `target/include/sim_core.h`; host tests compare
it with a separate Python model of this document (`tests/host/sim_model.py`).

This is software-in-the-loop simulation of a 1-D aisle. The rules below are a model, chosen to be simple and exact;
they say nothing about a real robot.

## File format
- ASCII text. Every line ends with `\n`, including the last; a `\r` anywhere is refused (CRLF files are refused).
- At most 4096 bytes in total and at most 120 characters per line (the `\n` not counted).
- A line is empty, a comment (its first character is `#`), or `key=value` with no spaces anywhere.
- Every key below appears exactly once (ruling R32 Q3: all keys are required; nothing is filled in silently), except
  `log_latency_ticks` (T-03a) and `f4_at_tick` (T-03b): each may be left out, and is then its default (0 and `none`;
  rulings R47 and R85, so the T-02 and T-03a fixtures don't change). Each is always printed in the SCENARIO line, so
  the value used is never silent, and each may appear at most once.
- Numbers are decimal: `0` or `[1-9][0-9]{0,8}`. No sign, no leading zeros, no other characters.
- simd refuses the file, before it attaches any device, when a key is missing, unknown, duplicated, malformed or out
  of range, or when a line breaks a rule above. It prints the file, the line number and the reason to stderr and
  exits 2.

| Key | Allowed values | Meaning | Standard value |
|---|---|---|---|
| `name` | `[a-z0-9_-]{1,32}` | the scenario's name, printed in the trace | - |
| `ticks_total` | 1 .. 60000 | ticks to run after tick 0 | - |
| `robot_start_mm` | 0 .. 100000 | the robot's front at tick 0 | - |
| `person_x_mm` | 0 .. 100000 | where the person stands | - |
| `person_appear_tick` | 0 .. `ticks_total`, or `none` | the first tick the person is present; `none` = never | - |
| `lidar_latency_ticks` | 0 .. 50 | L: a lidar read during tick k returns the measurement of tick k − L | 2 |
| `accel_mm_s2` | 10 .. 20000, a multiple of 10 | the acceleration limit when speeding up | 1000 |
| `brake_mm_s2` | 10 .. 20000, a multiple of 10 | the deceleration limit when slowing or reversing | 2000 |
| `log_latency_ticks` | 0 .. 100; optional, 0 when absent | L_log: a `/dev/sim/log` write accepted during tick a is replied at the start of tick a + L_log (fault F5) | 0 |
| `f4_at_tick` | 1 .. `ticks_total` − 1, or `none`; optional, `none` when absent | the tick F4 is declared at (fault F4, a second process trying to drive the motor, refused by a QNX security policy; T-03b). `none` = no F4 | `none` |

The standard values are the card's defaults (T-02 scope 1); the fixtures use them unless a test needs another value.
Accel and brake must be multiples of 10 so that every per-tick velocity step is a multiple of 100 um/s, which makes
the position update exact (no rounding anywhere, see below).

**Constants** (not keys; printed in every SCENARIO line): robot length 600 mm (`SIM_ROBOT_LENGTH_MM`), velocity limit
2000 mm/s (`SIM_MOTOR_VMAX_MM_S`, the contract's), lidar maximum 10000 mm (`SIM_LIDAR_MAX_MM`), tick 10 ms
(`SIM_TICK_NS`), lease 10 ticks (`SIM_MOTOR_LEASE_TICKS`).

Example:
```
# robot starts at the aisle's origin; a person appears 6 m ahead at tick 60
name=s2-lidar
ticks_total=120
robot_start_mm=0
person_x_mm=6000
person_appear_tick=60
lidar_latency_ticks=3
accel_mm_s2=1000
brake_mm_s2=2000
```

## Ticks
Tick 0 is the start state, recorded when simd arms its tick timer. Tick k (k >= 1) starts when simd handles the k-th
timer pulse. At the start of tick k, in this order:
1. record the wall time (`CLOCK_MONOTONIC`; recorded, never used by a rule below), and a STALL record if it is more
   than 30 ms after tick k−1's (`docs/trace-format.md`); re-arm the timer for the next tick (below);
2. the lease check (`docs/device-contract.md`): if the motor state is OK and `k − last_accept_tick >= 10`, the
   commanded velocity (cmd) becomes 0 and the state EXPIRED;
3. the physics step from tick k−1 to tick k;
4. the contact check;
5. the lidar measurement for tick k;
6. the TRACE record for tick k;
7. the FAULT records the scenario makes for tick k (T-03a, below);
8. in replay mode, the accept log's entries for tick k (`docs/trace-format.md`);
9. if k = `ticks_total`, the run ends (after step 10, which still runs at the last tick).
10. (live mode, T-03a, right after the rules above and before any message of tick k is handled) the F2/F3 fault armed
    for tick k, if any (`docs/device-contract.md`, "Control"), then the replies of the log writes due at tick k.

In replay mode the log writes due at tick k are resolved between steps 2 and 3, so the record of each reply carries tick
k in both modes. Everything simd handles between the pulses that start ticks k and k+1 (a writer's open, command or
close; a lidar read; a log write, unblock or close) happens during tick k. A late pulse only makes a tick later: every
processed pulse is exactly one tick with dt = 10 ms, and no tick is skipped or computed from wall time (R31a). The run
ends after TRACE `ticks_total`, and nothing at or after the end is recorded (R33d): a writer that is still open when
simd stops is not recorded as closing.

**The tick timer** (R33b) is a one-shot `CLOCK_MONOTONIC` timer with an absolute expiry (`timer_settime()` with
`TIMER_ABSTIME` and a zero interval). Tick 0's deadline is the time it was armed; at the start of each tick the next
deadline is the previous deadline + 10 ms, or now + 10 ms if that is not in the future. While ticks are on time,
deadlines stay on a fixed 10 ms grid, so the handler's own latency does not add up; at most one tick pulse is ever
outstanding; and after a late or stopped tick the next tick comes 10 ms later, never as a catch-up burst. A stopped
simd therefore shows one long gap (a STALL line) and then normal 10 ms ticks.

## Physics (per tick, k−1 → k)
Two velocities are kept apart (R33c): the **commanded velocity** `cmd` (mm/s), set by accepted commands and by the
lease (`docs/device-contract.md`), and the **plant velocity** `v` (um/s), the robot's actual speed, which follows cmd
within the limits below. Lease expiry sets cmd to 0; the plant then brakes.

State: `x` = the robot's front (um), `v` (um/s). At tick 0: `x_0 = robot_start_mm × 1000`, `v_0 = 0`.

Per-tick limits (exact integers, um/s per 10 ms tick):
- `dv_acc = accel_mm_s2 × 10`
- `dv_brk = brake_mm_s2 × 10`

Target: `T_k = cmd × 1000` if the motor state is OK after tick k's lease check, else `T_k = 0`.

Velocity, from `v = v_(k−1)` to `v_k`:
- if `v = T_k`: `v_k = v`;
- **slowing or reversing**, i.e. `v > 0` and `T_k < v`, or `v < 0` and `T_k > v`: v moves toward zero by at most
  `dv_brk` and never past the limit `max(T_k, 0)` (when `v > 0`) or `min(T_k, 0)` (when `v < 0`):
  `v_k = max(v − dv_brk, max(T_k, 0))` for `v > 0`; `v_k = min(v + dv_brk, min(T_k, 0))` for `v < 0`.
  A reversal therefore brakes to exactly 0 first and speeds up the other way from the next tick. This rule
  supersedes the card's wording "by at most brake × dt (slowing or reversing)" (R33f): a reversal uses the brake
  limit only down to 0, never past it within one tick;
- **speeding up**, every other case (`v = 0`, or the same sign with `|T_k| > |v|`): v moves toward `T_k` by at most
  `dv_acc`: `v_k = min(v + dv_acc, T_k)` if `T_k > v`, else `v_k = max(v − dv_acc, T_k)`;
- **after contact** (below): `v_k = 0` from the tick after the contact tick on, whatever cmd is.

Position: `x_k = x_(k−1) + v_k / 100`, on every tick (the contact tick included, R33g).

**No rounding:** targets are multiples of 1000 um/s and every step is a multiple of 100 um/s, so every `v_k` is a
multiple of 100 and `v_k / 100` is exact. A host test checks this invariant on random inputs.

## Person and contact
- The person is a point obstacle at `p = person_x_mm × 1000` um, present at tick k when `person_appear_tick` is not
  `none` and `k >= person_appear_tick`.
- The robot occupies `[x − 600000, x]` (um): its front at x, its length 600 mm behind it.
- **Contact** (rulings R32 Q4, R33g): at tick k (tick 0 included), after the physics step, if there was no contact
  yet, the person is present and `x_k − 600000 <= p <= x_k`, the plant records one CONTACT at tick k. TRACE k keeps
  the `v_k` that moved the robot there; the robot stops from the next step: `v = 0` and x constant from tick k+1 on,
  whatever is commanded (contact latches), and every TRACE line from tick k on has contact flag 1. Moving forward,
  this is the front reaching the person; it also covers a person appearing inside the footprint and a reversing
  robot's rear reaching the person. x is not clamped: an overlap of at most one tick's motion (20 mm at 2000 mm/s)
  stays visible in the trace. CONTACT is a plant fact, not a verdict.

## Lidar
- **True range at tick k** (mm, R33h): if the person is present and `p >= x_k`: `min((p − x_k + 999) / 1000, 10000)`,
  the distance rounded up to whole millimetres (an integer division of a non-negative number); if the person is
  present and inside the footprint (`x_k − 600000 <= p < x_k`): 0; otherwise 10000. A range of 0 therefore means only
  "inside the footprint" (`p = x_k` counts as inside, and gives 0 by the first rule too); any distance ahead is at
  least 1 mm.
- **Reported at tick k**, with L = `lidar_latency_ticks`: if `k >= L`, the reading is valid, its `measured_tick` is
  k − L and its range is the true range of tick k − L; if `k < L`, it is invalid: `valid` 0, `measured_tick` 0,
  range 10000, the lidar maximum (R33h; a reader must check `valid`). A read of `/dev/sim/lidar` during tick k returns
  tick k's reported reading.
- A person who appears at tick a first shows in the reported range at tick a + L.

## Faults in the scenario and the FAULT records (T-03a, rulings R48 and R50)
The scenario carries two faults; simd records each with a FAULT line at the tick it takes effect
(`docs/trace-format.md`). Both are computed from the scenario, in live and replay mode alike:
- **F1, a person steps out:** when `person_appear_tick` is 1 or more, `FAULT <person_appear_tick> F1
  person_x_mm=<n>` at that tick. A person present from tick 0 is a standing obstacle, not an injected fault: no FAULT
  line (R50 Q2).
- **F5, a slow log device:** when `log_latency_ticks` is 1 or more, `FAULT 0 F5 log_latency_ticks=<n>` at tick 0.

The other two (F2, controller crash; F3, controller freeze) are armed by the runner and delivered by simd at the
stated tick (`docs/device-contract.md`, "Control"); their FAULT lines are events, kept in the accept log.

**The log rule:** a write accepted during tick a is due at tick a + L_log. A due write is replied at the start of its
due tick (step 10 live; between steps 2 and 3 in replay); with L_log = 0 it is replied during tick a, from the write
handler. At most 32 writes wait at once. A log write never changes the plant, the motor or the lidar.

## Closed forms (used to derive the S1 and S3 expected values)
- Speeding up from rest toward a target at least `n × dv_acc` away: after n ticks `v = n × dv_acc` and x has advanced
  `dv_acc × n (n + 1) / 200` um.
- Braking from `V > 0` toward 0 (and `V >= n × dv_brk`): after n ticks `v = V − n × dv_brk` and x has advanced
  `n V / 100 − dv_brk × n (n + 1) / 200` um.
- Constant velocity V: x advances `V / 100` um per tick.
- A command accepted during tick a is the target for the steps into ticks a+1 .. a+9 (if nothing newer is accepted);
  tick a+10's lease check makes the state EXPIRED and the target 0.

### Worked example: S1 (`target/tests/fixtures/s1.scn`, `s1.accept`)
Standard limits (`dv_acc` = 10000, `dv_brk` = 20000 um/s per tick), start 0, no person. The accept log opens a writer
at tick 0 and sends a command every 5 ticks (so the lease never runs out until the last one); velocities by phase:

| Phase | Commands (accepted during ticks) | Ticks of the step | v at the end (um/s) | x at the end (um) |
|---|---|---|---|---|
| speed up to 1000 mm/s | 1000 at 0, 5, .., 145 | 1 .. 100 | 1000000 | 505000 |
| hold | (same) | 101 .. 150 | 1000000 | 1005000 |
| brake to 0 | 0 at 150, 155, .., 215 | 151 .. 200 | 0 | 1250000 |
| stand | (same) | 201 .. 220 | 0 | 1250000 |
| speed up backwards to −500 mm/s | −500 at 220, 225, .., 295 | 221 .. 270 | −500000 | 1122500 |
| hold | (same) | 271 .. 300 | −500000 | 972500 |
| reverse: brake to 0 | 1000 at 300, 305, .., 430 | 301 .. 325 | 0 | 912500 |
| reverse: speed up to 1000 mm/s | (same) | 326 .. 425 | 1000000 | 1417500 |
| hold, then the lease runs out | last command at 430 | 426 .. 439 | 1000000 | 1557500 |
| EXPIRED at 440 (430 + 10): brake | none | 440 .. 489 | 0 | 1802500 |
| stand | none | 490 .. 500 | 0 | 1802500 |

`s1.expect` lists x and v at chosen ticks inside these phases; the host test checks every line against the Python
model, and S1 checks every line against simd's trace on the target.

## Keys new in v5 (T-07: the contract version, F6 and F7; R326 item 2)
Contract version 5 (spec D6.1 (a), as amended by the SP-02 amendment's OR4-OR8 and OR13) adds keys to the file. In T-07
a version-5 file is the grammar above plus only the keys below; every other key the spec gives version 5 (`seed`, the
`log_delay` and `lidar_age` keys, the 2D keys) and F8's `f8_at_tick` stay unknown keys, refused, until their cards add
them, and the version-5 file rules OR2 and OR3 (T-11) are not applied yet. Each key below is optional and may appear
at most once (OR7: an absent key has no value); each is new in v5. A refusal is exit 2 before any device is attached,
with the reason word in parentheses on stderr.

| Key | Allowed values | Meaning |
|---|---|---|
| `contract_version` | `4` or `5`; optional, 4 when absent (new in v5) | the contract the run is under. `4` (or no key) is today's grammar and behaviour; `5` allows the keys below. Any other value is refused (`bad_contract_version`, OR13) |
| `f6_at_tick` | 1 .. `ticks_total` - 1 (new in v5) | F6, the sensor goes silent (spec D6.9 (a)): its first tick |
| `f6_variant` | `a` or `b` (new in v5) | `a`: the lidar's `measured_tick` stops advancing and its reading repeats; `b`: also, reads are held without a reply (`docs/device-contract.md`, "Faults new in v5") |
| `f6_ticks` | 1 .. `ticks_total`, or `none` (new in v5) | how many ticks F6 lasts; `none`: to the end of the run. `f6_at_tick + f6_ticks` must be at most `ticks_total` (OR4, `f6_out_of_range`) |
| `f7_at_tick` | 1 .. `ticks_total` - 1 (new in v5) | F7, a CPU hog (spec D7.5 (a)): the tick the runner starts it |
| `f7_ticks` | 1 .. `ticks_total`, or `none` (new in v5) | how many ticks it lasts (as `f6_ticks`, OR5, `f7_out_of_range`) |
| `f7_priority` | 1 .. 63, except 30, 35 and 40 (new in v5) | the hog's `SCHED_FIFO` priority: never the controller's 30, the runner's 35 or simd's 40 (`f7_priority_excluded`); 1 .. 63 is QNX's default unprivileged range (`f7_out_of_range`) |
| `f7_threads` | 1 .. 2 (new in v5) | the hog's busy threads: at most the lab's two virtual CPUs (`D4.9=two-CPU`; `f7_out_of_range`) |
| `f8_at_tick` | 1 .. `ticks_total` - 1 (new in v5; T-07b) | F8, the controller killed for HAM to restart (spec D7.2, R328 item 3): the tick at which simd sends SIGKILL to the controller's process group (`f8_out_of_range`) |

- **Only in version 5** (OR8): any F6 or F7 key in a file with no `contract_version`, or with `contract_version=4`, is
  refused (`v5_key_in_v4_file`).
- **All or none** (OR6): F6's three keys come together, and F7's four; a file with some of a set is refused
  (`incomplete_fault_keys`, naming the first missing key).
- **The SCENARIO line** (R329 on Q-L2): a version-4 file prints the line above unchanged, `contract_version=4` included
  (the run's LAUNCH line records its version, `docs/trace-format.md`); a version-5 file adds, after `f4_at_tick` and
  before the constants, `contract_version=5`, then F6's three keys if declared, then F7's four if declared, in the
  table's order.
- **Faults and their FAULT lines:** F6's onset at `f6_at_tick` and, when `f6_ticks` is a number, its end at
  `f6_at_tick + f6_ticks`; F7's onset at `f7_at_tick` (`docs/trace-format.md`, "The T-07 form"). Both are made from the
  scenario, in live and replay mode alike. In a tick they come after F1 and F4 (spec D7.2 (a)).
- **What else the faults do:** F6 changes the lidar's reported reading from `f6_at_tick`, for `f6_ticks` ticks (or to
  the end): it is the reading of tick `f6_at_tick - 1` (rule 5 of "Ticks" uses it in TRACE's reported fields). F7
  changes nothing in simd's world: simd records its FAULT line, and the hog itself is the runner's.

**F8 (T-07b; R328 item 3, R346; new in v5).** `f8_at_tick` is F8's one key. From T-07b it is read as the table says,
in place of the refusal as an unknown key that the first paragraph of this section describes (T-07's text).
- It joins OR8: in a file with no `contract_version`, or with `contract_version=4`, it is refused (`v5_key_in_v4_file`).
- It joins the SCENARIO line: when F8 is declared, `f8_at_tick=<n>` comes after F7's keys (after F6's, or after
  `contract_version=5`, when those are not declared) and before the constants.
- F8 is exclusive with F2 and F3 (D7.2: all three act on the controller): the runner refuses `--fault F2` or
  `--fault F3` for a scenario that declares F8 (exit 2, before anything starts), and simd's arm refuses fault 2 or 3
  in such a run.
- Its FAULT line is not made from the scenario: the runner arms fault 8 at `f8_at_tick` and simd delivers it, so
  the line comes after the scenario's FAULT lines in its tick (`docs/trace-format.md`, "Faults new in v5 in the
  T-07 form"); in a replay it is accept-log input, as F2's line is.
- HAM's settings live in `/data/crashlab/ham.conf` (the image's copy of `target/image/ham.conf`), never in the
  scenario.

### What F7 means on the lab's two virtual CPUs (T-07; R326 item 6; `F7.m2=KEPT`)
In emulation, under the block's assumptions (`docs/evidence/T-07/readout/readout.md`: QEMU 8.2.2, TCG, two virtual
CPUs, 1 GiB, no `-icount`; the guest's `CLOCK_MONOTONIC`; tick 10 ms; `tracelogger` at priority 34 in the traced
rows): with `f7_threads=2` the hog takes both virtual CPUs at its priority; with 1 it takes one, and a controller free to run on the other CPU may not be delayed. The reading `F7.m2=KEPT` came from 4 traced rows of `reference` with `f7_priority=33` and `f7_threads=2`,
all 4 readable (0 dropped buffers, every lateness in the hog's window at most 5 ms), each with the controller's control
thread READY for 10 ms or more inside the hog's window (R326 item 6's rule, fixed before the rows ran). With
`f7_threads=1` at 33 (2 traced rows, data) no such interval was seen. A hog above simd's 40 (`f7_priority=50`) stops
the plant's ticks while it runs (1 501.741 ms of lateness in the one row, data). This is what was measured in these
rows only; it says nothing about another controller, another priority or real hardware.
