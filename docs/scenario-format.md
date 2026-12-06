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

A contract-5 file may be up to 16384 bytes; the 120-character line limit and every line rule of "File format" are kept
(spec D7.4 (a), OR12; new in v5).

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

**The 2D keys (T-17; R361 items 1 and 2; spec D7.1, D7.7, D1.4, D1.7, D1.11, D1.12; new in v5).** From T-17 the
seven keys below are read as this paragraph says, in place of the refusal as an unknown key that the first paragraph
of this section describes (T-07's text). A file with any of them is a **2D file** and runs by "The 2D plant (new in
v5)" below; a file with none is a 1D file, read and printed as above, byte for byte. Numbers have the form of "File
format" (decimal, no sign, no leading zeros); lengths are in mm. Each key is new in v5.
- `robot_start_y_mm`: 0 .. 100000, default 0; the front centre's y at tick 0 ("The state").
- `robot_heading_mdeg`: 0 .. 359999, default 0; the heading at tick 0 in millidegrees, counter-clockwise from the
  x axis, turned into a binary angle as "The state" says.
- `person_y_mm`: 0 .. 100000, default 0; the y of the person's centre (its x is `person_x_mm`).
- `person_radius_mm`: 0 .. 1000, default 0 (a point person); the person's radius R ("Footprint and contact").
- `yaw_accel_mrad_s2`: 100 .. 20000, a multiple of 100, default 4000 (the standard value); A of "Yaw".
- `obstacle=<x1>,<y1>,<x2>,<y2>,...`: one obstacle, 3 to 6 vertices of two numbers each (6 to 12 numbers, one comma
  between each two, nothing else), each number 0 .. 100000, counter-clockwise and convex (below). The key may
  repeat, up to 16 lines: the one exception to the rule of "File format" that a key appears at most once (D7.7).
  The obstacles' ids are 1, 2, ... in file order. Default: no obstacle.
- `goal=<x1>,<y1>,<x2>,<y2>`: the goal region of "The goal", four numbers 0 .. 100000 with `x1 < x2` and `y1 < y2`.
  Required in every 2D file (D1.7), so a 1D file never has one.

The checks, each refusal with its reason word on stderr (exit 2, before any device is attached, as above). Each line
is checked when it is read, in file order, after the line rules of "File format":
- a repeated key other than `obstacle` is refused as every repeated key is (duplicate key);
- the 17th `obstacle` line: `too_many_obstacles`;
- `robot_start_y_mm` or `person_y_mm` not a number 0 .. 100000: `position_out_of_range`;
- `robot_heading_mdeg` not a number 0 .. 359999: `heading_out_of_range`;
- `person_radius_mm` not a number 0 .. 1000: `radius_out_of_range`;
- `yaw_accel_mrad_s2` not a multiple of 100 in 100 .. 20000: `yaw_accel_out_of_range`;
- `obstacle` not 6 to 12 numbers, an even count, each 0 .. 100000: `obstacle_out_of_range`; then the turn test
  below: `obstacle_clockwise` or `obstacle_not_convex`;
- `goal` not four numbers 0 .. 100000: `goal_out_of_range`; `x1 >= x2` or `y1 >= y2`: `goal_out_of_order`.
After the last line, after the file checks above (missing keys, OR8, OR6, OR4, OR5 and F8's):
- OR8 covers these keys too: any of them in a file with no `contract_version`, or with `contract_version=4`, is
  refused (`v5_key_in_v4_file`), naming the first such key in this section's order (the table, then this list);
- last, a 2D file with no `goal` line is refused (`missing_goal`).

**The turn test, in integers.** For an obstacle with vertices V_0 .. V_(n−1) in file order (mm; after V_(n−1) comes
V_0), let `cross(j, i) = (x_(j+1) − x_j) × (y_i − y_j) − (y_(j+1) − y_j) × (x_i − x_j)` for each edge j and each vertex
i other than V_j and V_(j+1). The obstacle is accepted when every `cross(j, i)` is above 0: every other vertex lies
strictly to the left of every edge, so the polygon is convex and counter-clockwise. A vertex on the line of an edge
(collinear vertices, a repeated vertex) is refused. When every `cross(j, i)` is below 0 the polygon is convex but
clockwise (`obstacle_clockwise`); otherwise it is `obstacle_not_convex`. Each product is at most 10^10 in magnitude,
so `int64` holds every value.

**The SCENARIO line of a 2D file.** After `contract_version=5` and the F6, F7 and F8 keys the file declares (as
above), and before the constants, it carries `plant=2d`, then the five number keys in the list's order, each always
printed (its default when the file leaves it out), then one `obstacle=...` per obstacle in id order, then `goal=...`;
an obstacle's and the goal's numbers are printed as parsed, which is the file's text. After `lease_ticks` come two
more constants, `robot_width_mm=500 wmax_mrad_s=2000` (`SIM_ROBOT_WIDTH_MM` and `SIM_MOTOR_WMAX`, "Constants" below).
`docs/trace-format.md`, "The 2D form", gives the whole line. A 2D file of the largest kind (16 obstacles of 6
vertices) is under 2000 bytes, inside the 4096-byte limit of "File format"; the 16384-byte limit that spec D7.4 gives
contract-5 files is not built yet (T-11).

Example (a 2D file):
```
# an aisle along y = 50 m, a shelf 3 m to the right of it, a person 3 m to the left; the goal 50 m ahead
name=d-aisle
ticks_total=3000
robot_start_mm=10000
person_x_mm=40000
person_appear_tick=100
lidar_latency_ticks=2
accel_mm_s2=1000
brake_mm_s2=2000
contract_version=5
robot_start_y_mm=50000
person_y_mm=53000
person_radius_mm=250
obstacle=30000,46000,34000,46000,34000,47000,30000,47000
goal=60000,45000,65000,55000
```

### What F7 means on the lab's two virtual CPUs (T-07; R326 item 6; `F7.m2=KEPT`)
In emulation, under the block's assumptions (`docs/evidence/T-07/readout/readout.md`: QEMU 8.2.2, TCG, two virtual
CPUs, 1 GiB, no `-icount`; the guest's `CLOCK_MONOTONIC`; tick 10 ms; `tracelogger` at priority 34 in the traced
rows): with `f7_threads=2` the hog takes both virtual CPUs at its priority; with 1 it takes one, and a controller free
to run on the other CPU may not be delayed. The reading `F7.m2=KEPT` came from 4 traced rows of `reference` with
`f7_priority=33` and `f7_threads=2`,
all 4 readable (0 dropped buffers, every lateness in the hog's window at most 5 ms), each with the controller's control
thread READY for 10 ms or more inside the hog's window (R326 item 6's rule, fixed before the rows ran). With
`f7_threads=1` at 33 (2 traced rows, data) no such interval was seen. A hog above simd's 40 (`f7_priority=50`) stops
the plant's ticks while it runs (1 501.741 ms of lateness in the one row, data). This is what was measured in these
rows only; it says nothing about another controller, another priority or real hardware.

## The 2D plant (new in v5)
The plant's per-tick rules in two dimensions (T-15, R351; spec `docs/spec-v1.md` section 1, D7.1 and D8.2). A 1D
scenario file (one with none of the spec's 2D keys, D7.1) runs by these rules with y = 0, heading 0, every yaw rate 0,
a point person on the line y = 0, no obstacle and no goal, and they then give exactly the rules of "Physics", "Person
and contact" and "Lidar" above ("Today's aisle as the special case", below). The 2D scenario keys, the 2D SCENARIO,
TRACE and CONTACT lines and the scan device are later cards' (T-17; T-11); this section states the rules
only. Every quantity is an integer and no rule uses floating point (R31d). Like everything in this file, the rules
are a simplified software-in-the-loop model chosen to be exact; they say nothing about a real robot.

### Numbers and the three integer operations
- Positions are in um and speeds in um/s, `int64`, as above. An angle is a binary angle: 2^32 units per turn, a
  `uint32` taken modulo 2^32 after every addition (it wraps). A quarter turn is 2^30 units. Q30 is a fixed-point
  number scaled by 2^30 (2^30 is 1.0).
- `floor(a / b)` (used only with `a >= 0` and `b > 0`) is the integer quotient. `tdiv(a, b)` (with `b > 0`) is the
  quotient rounded toward zero: `floor(|a| / b)`, negated when `a < 0`. `ceil(a / b)` (with `a >= 0`, `b > 0`) is
  `floor((a + b − 1) / b)`.
- `isqrt(n)` (with `n >= 0`) is the largest integer r with `r × r <= n`; any method that gives that value may be used.
- Every intermediate value of every rule below stays inside the signed 64-bit range for every input the plant can meet
  (the bound is given with each rule). The inputs: scenario positions 0 .. 100000 mm in x and y; at most 60000 ticks
  of at most 20000 um each, so a robot coordinate stays within ±1.3 × 10^9 um.

### Constants
- `SIM_ROBOT_WIDTH_MM` = 500 (spec D1.2), so the footprint's half width is H = 250000 um. The length is
  `SIM_ROBOT_LENGTH_MM` above, L = 600000 um.
- `HALF_PI_Q30` = 1686629713: π/2 × 2^30, rounded to the nearest integer.
- `TURN_PER_MRAD_Q32` = 683565: binary-angle units per milliradian, 2^32 / (2000 × π) rounded to the nearest integer.
- `SIM_MOTOR_WMAX` = 2000 mrad/s: the yaw-rate limit of a 2D-form run. The yaw limit of a 1D-form run is 0 (spec
  D1.13).
- The scan has 33 beams, numbered 0 to 32. Beam i's bearing from the heading is (i − 16) × 2^25 units: beam 16 is
  bearing 0, beam 0 is 45° to the right and beam 32 is 45° to the left (spec D1.3).

### The state
At tick k: the front centre `x_k`, `y_k` (um, `int64`); the heading `θ_k` (binary angle); the speed along the heading
`v_k` (um/s, `int64`, signed); the yaw rate `w_k` (binary-angle units per second, `int64`, signed, counter-clockwise
positive, always a multiple of 200); the commanded speed `cmd` (mm/s) and yaw rate `cmd_w` (mrad/s). At tick 0:
`x_0 = robot_start_mm × 1000`, `y_0 = robot_start_y_mm × 1000`, `θ_0 = trunc(robot_heading_mdeg × 2^32 / 360000)`
(spec D7.1; the key is not negative (D1.4), so this is `floor`; 90000 mdeg gives 2^30 exactly; the product is under
1.6 × 10^15), `v_0 = 0`, `w_0 = 0`. A 1D file has `y_0 = 0` and `θ_0 = 0`.

### Sine and cosine (spec D1.9)
`sin θ` and `cos θ` are Q30 integers, for any θ, by these four steps. From step 1 to step 3 every operand is
non-negative, so each `floor` is also a rounding toward zero.
1. `q = floor(θ / 2^30)` (the quadrant, 0 to 3) and `u = θ − q × 2^30` (`0 <= u < 2^30`).
2. If `u < 2^29`: `t = floor(u × HALF_PI_Q30 / 2^30)`, `s' = S(t)`, `c' = C(t)`. Otherwise:
   `t = floor((2^30 − u) × HALF_PI_Q30 / 2^30)`, `s' = C(t)`, `c' = S(t)`. Here t is an angle in radians, in Q30,
   from 0 to 843314856 (about π/4).
3. With `m(a, b) = floor(a × b / 2^30)` and `t2 = m(t, t)`, S and C are the Taylor polynomials of sin to t^9 and of
   cos to t^10, evaluated in this nested order:
   - S(t): `h = 2^30 − floor(t2 / 72)`; `h = 2^30 − floor(m(t2, h) / 42)`; `h = 2^30 − floor(m(t2, h) / 20)`;
     `h = 2^30 − floor(m(t2, h) / 6)`; then `S = m(t, h)`.
   - C(t): `h = 2^30 − floor(t2 / 90)`; `h = 2^30 − floor(m(t2, h) / 56)`; `h = 2^30 − floor(m(t2, h) / 30)`;
     `h = 2^30 − floor(m(t2, h) / 12)`; then `C = 2^30 − floor(m(t2, h) / 2)`.
4. By quadrant, `(sin θ, cos θ)` is `(s', c')` for q = 0, `(c', −s')` for q = 1, `(−s', −c')` for q = 2 and
   `(−c', s')` for q = 3.

t = 0 gives S = 0 and C = 2^30, so sin 0 = 0, cos 0 = 2^30, and every quarter turn gives 0 and ±2^30 exactly. Every
product is at most `2^29 × HALF_PI_Q30`, under 9.1 × 10^17.

### Yaw (spec D1.11, D1.13)
- Two conversions from milliradians to binary-angle units per second, each rounded toward zero to a multiple of 200:
  - a yaw-rate command of c mrad/s: `W(c) = 200 × tdiv(c × 683565, 200)`; W(0) = 0 and W(±2000) = ±1367130000;
  - the per-tick yaw step for `yaw_accel_mrad_s2` = A: `dw = 200 × floor(A × 683565 / 20000)`; A = 4000 (the standard
    value) gives 27342600 and A = 100 gives 683400.
- The yaw target: `T_w = W(cmd_w)` if the motor state is OK after tick k's lease check, else 0 (as `T_k` for v above).
- The yaw rate follows its target by the velocity rule of "Physics" with both limits equal to dw (`dv_acc` and
  `dv_brk` replaced by dw): toward zero by at most dw when slowing or reversing, never past 0 within a tick, else
  toward `T_w` by at most dw. After contact, `w_k = 0` from the tick after the contact tick, as v.
- Every `T_w` and dw is a multiple of 200, so every `w_k` is a multiple of 200 and `w_k / 200` and `w_k / 100` are
  exact. Largest value: |W| <= 1367130000; `A × 683565` <= 1.4 × 10^10.
- The lease's expiry, a writer's close (DISCONNECTED) and a writer's open set `cmd_w` to 0 whenever they set cmd to 0
  (`docs/device-contract.md:104-152`, "States", "Lease and command expiry", "Single writer"; spec D6.4: "its expiry sets
  both targets to 0"). A command whose yaw
  rate's magnitude is above the run's yaw limit is refused with reason 7 `YAW`, checked right after `VELOCITY`
  (spec D6.4, D1.13; the device contract's v5 text is T-11's). A 12-byte v1 command is a command with yaw 0. In a
  1D-form run the limit is 0, so every accepted command has `cmd_w = 0`, `T_w = 0` and `w_k = 0` on every tick.

### Position and heading (spec D1.1 (b)), per tick k−1 → k
After `v_k` and `w_k` are set, in this order:
1. `φ = θ_(k−1) + w_k / 200` (modulo 2^32): the heading at the middle of the step;
2. `d = v_k / 100` (exact: the um moved along the heading in this tick);
3. `x_k = x_(k−1) + tdiv(d × cos φ, 2^30)` and `y_k = y_(k−1) + tdiv(d × sin φ, 2^30)`;
4. `θ_k = θ_(k−1) + w_k / 100` (modulo 2^32).

After contact `v_k = 0` and `w_k = 0`, so x, y and θ stay. Largest product: |d × cos φ| <= 20000 × 2^30, about
2.1 × 10^13.

### The robot's frame
A point P = (P_x, P_y) (um) seen from a pose (x, y, θ), with `c = cos θ` and `s = sin θ`:
- `a(P) = tdiv((P_x − x) × c + (P_y − y) × s, 2^30)`: how far P is ahead of the front centre (negative: behind);
- `b(P) = tdiv((P_y − y) × c − (P_x − x) × s, 2^30)`: how far P is to the left (negative: to the right).
At heading 0 these are exactly `P_x − x` and `P_y − y`. Bound: each difference is at most 1.3 × 10^9 um, so each sum
of products is at most 2.8 × 10^18, under 2^63 (about 9.2 × 10^18).

### Footprint and contact (spec D1.2, D1.5, D1.12)
- **The footprint** at tick k is the rectangle `−L <= a <= 0`, `−H <= b <= H` of the frame of (`x_k`, `y_k`, `θ_k`):
  L behind the front centre and H to each side, edges included.
- **The person** is a circle of radius R = `person_radius_mm × 1000` um (0 .. 1000 mm, D1.12) around
  (`person_x_mm × 1000`,
  `person_y_mm × 1000`), present from `person_appear_tick` as above; R = 0 is a point. With (`a_p`, `b_p`) its centre
  in the frame: `e_a = a_p` if `a_p > 0`, `−L − a_p` if `a_p < −L`, else 0; `e_b = |b_p| − H` if `|b_p| > H`, else 0.
  The footprint meets the person when `e_a <= R`, `e_b <= R` and `e_a × e_a + e_b × e_b <= R × R` (the first two
  keep the squares under 10^12).
- **An obstacle** is a convex polygon of 3 to 6 integer vertices (mm × 1000), counter-clockwise, present on every
  tick; a scenario has at most 16, with ids 1, 2, ... in file order (spec D1.12, D7.7), and one person. Map each vertex
  `V_j` to (`a_j`, `b_j`) = (`a(V_j)`, `b(V_j)`). The footprint and the polygon are apart when
  one of these holds: `max a_j < −L`; `min a_j > 0`; `max b_j < −H`; `min b_j > H`; or, for some edge from vertex j to
  vertex j+1 (the last vertex to the first), with `n = (b_(j+1) − b_j, a_j − a_(j+1))` and `V·n = a × n_a + b × n_b`,
  the four corners K of the footprint, (−L, −H), (−L, H), (0, −H) and (0, H), all have `K·n` below the smallest
  `V_i·n` of the mapped vertices, or all above the largest. Otherwise they meet (touching counts). Bound: a mapped
  coordinate is at most 2.6 × 10^9 um and an edge under 1.42 × 10^8 um, so each `V·n` is under 7.4 × 10^17.
- **Contact** (at tick k, tick 0 included, after the physics step): every present obstacle that the footprint meets
  and that has no contact recorded yet gets one contact record at tick k, the person first, then the polygons in id
  order (their file order, 1 first; spec D7.7). The first contact tick latches the robot: v = 0 and w = 0 from tick
  k+1 on, whatever is commanded. x, y and θ are not clamped (an overlap of at most one tick's motion stays visible).

### The scan (spec D1.3, D6.5)
- **The true scan** at tick k holds 33 ranges in mm. Beam i leaves the front centre F = (`x_k`, `y_k`) along
  `β_i = θ_k + (i − 16) × 2^25`.
- If the footprint meets any present obstacle at tick k (the tests above, whether or not a contact is latched), every
  beam's range is 0.
- Otherwise each present obstacle the beam hits gives a range in mm (below), and the beam's range is the smallest of
  them, at most 10000; a beam that hits nothing reads 10000. With `c = cos β_i` and `s = sin β_i`:
  - **the person** (centre C, radius R): with (D_x, D_y) = C − F, `p = D_x × c + D_y × s` and
    `q = D_y × c − D_x × s` (both exact). The beam's line meets the circle when `|q| <= R × 2^30`. Then
    `g = isqrt(R × R − tdiv(q, 2^30)^2)` and `p_u = tdiv(p, 2^30)`: if `p_u + g < 0` the circle is behind and is not
    hit; else the hit distance is `max(p_u − g, 0)` um and its range `ceil(max(p_u − g, 0) / 1000)` mm;
  - **a polygon**: each edge from `V_j` to `V_(j+1)` in the beam's frame, `(u, w) = (a(V), b(V))` with θ replaced by
    `β_i`. The edge crosses the beam's line when `min(w_j, w_(j+1)) <= 0 <= max(w_j, w_(j+1))`. If `w_j = w_(j+1)`
    (both 0: the edge lies on the line), it is hit when `max(u_j, u_(j+1)) >= 0`, with range
    `ceil(max(min(u_j, u_(j+1)), 0) / 1000)`. Otherwise, with `N = u_j × w_(j+1) − u_(j+1) × w_j` and
    `D = w_(j+1) − w_j`, both negated when D < 0, it is hit when `N >= 0`, with range `ceil(N / (D × 1000))`. For a
    crossing edge, `|w_j|` and `|w_(j+1)|` are at most the edge's length (under 1.42 × 10^8 um), so |N| stays under
    7.4 × 10^17.
- **The reported scan** at tick k, with L = `lidar_latency_ticks`: if `k >= L`, it is valid, its measured tick is
  k − L and its 33 ranges are the true scan of tick k − L; if `k < L`, it is invalid: valid 0, measured tick 0, every
  range 10000. During F6 ("Keys new in v5") it is the reported scan of tick `f6_at_tick − 1`, all 33 ranges.
- The reading of `/dev/sim/lidar` (contract version 1) is beam 16 of the reported scan with the scan's valid and
  measured tick; TRACE's `range_true_mm` is beam 16 of the true scan.

### The goal (spec D1.7)
With `goal=x1,y1,x2,y2` (mm, `x1 < x2`, `y1 < y2`), the front centre is in the goal at tick k when
`x1 × 1000 <= x_k <= x2 × 1000` and `y1 × 1000 <= y_k <= y2 × 1000` (edges included). The plant records the first
such tick (tick 0 included); from that tick on the TRACE `goal` field (spec D8.2) is 1. A 1D file has no goal.

### Order within a tick
Step 3 of "Ticks" sets `v_k`, then `w_k`, then position and heading; step 4 is the contact check, then the goal check;
step 5 makes the true scan of tick k and the reported scan. The other steps are unchanged.

### Today's aisle as the special case
At y = 0, heading 0, every yaw rate 0, a point person at (p, 0) and no obstacle and no goal:
- every command's yaw rate is 0, so `w_k = 0` and `θ_k = 0` on every tick, and `φ = 0`;
- `cos 0 = 2^30` and `sin 0 = 0`, so `x_k = x_(k−1) + tdiv(d × 2^30, 2^30) = x_(k−1) + v_k / 100` and `y_k = 0`: the
  position rule of "Physics";
- `a = p − x` and `b = 0`, so with R = 0 the footprint meets the person exactly when `−600000 <= p − x <= 0`, that is
  `x − 600000 <= p <= x`, for any width: the contact rule of "Person and contact", with its latch;
- beam 16 has `c = 2^30` and `s = 0`, so `q = 0` and its hit distance is `p − x` when `p >= x`: the range
  `min(ceil((p − x) / 1000), 10000)`, 0 inside the footprint, and 10000 for a person behind the footprint: the true
  range of "Lidar"; the latency, the invalid reading and F6 are applied as there.
## Allowance keys (T-11b; spec D7.3 (a), D7.4 (a), D7.7 (a), OR2, OR3, OR8-OR11, OR14; new in v5)
A contract-5 file may hold the keys below. A file that holds any of them is an **allowance file**, and its run an
allowance run (`docs/device-contract.md`, "Allowances"). Each key is new in v5 and is refused in a contract-4 file
(OR8, `v5_key_in_v4_file`). Numbers have the form of "File format". A contract-5 file that holds none of them is read
and run as "Keys new in v5" says, its `lidar_latency_ticks` and `log_latency_ticks` included: the rules OR2 and OR3
below apply to allowance files.

| Key | Allowed values | Meaning |
|---|---|---|
| `seed` | 0 .. 999999999 | the generator's seed (below); required when a pair of bounds below differs |
| `log_delay_min` | 0 .. 100, with `log_delay_max` | the smallest delay, in ticks, the generator gives a log write |
| `log_delay_max` | 0 .. 100, with `log_delay_min` | the largest; a fixed delay n is both bounds n |
| `log_delay` | `<n>:<ticks>`: n 1 .. 999999999, ticks 0 .. 100 | write n's delay; may repeat |
| `lidar_age_min` | 0 .. 50; required in an allowance file | the smallest age, in ticks, the generator gives a tick |
| `lidar_age_max` | 0 .. 50; required in an allowance file | the largest; a fixed age L is both bounds L |
| `lidar_age` | `<tick>:<age>`: tick 0 .. `ticks_total`, age 0 .. 50 | tick k's age before the monotone rule; repeats |

- **Repeats (spec D7.7 (a)).** `log_delay` and `lidar_age` may each appear up to 256 times (`too_many_overrides` on
  the 257th); every other key at most once. A repeated n, or a repeated tick, is refused (`duplicate_override`,
  OR10); the lines may come in any order.
- **Refused at the line.** A `seed` not a number: `seed_out_of_range`. A `log_delay_min`, `log_delay_max` or
  `log_delay` value not of its form or out of its range: `log_delay_out_of_range`. The same for the three lidar keys:
  `lidar_age_out_of_range` (OR11).
- **Refused after the last line**, after every check of the sections above, in this order: `log_latency_ticks` or
  `lidar_latency_ticks` in an allowance file (`v4_key_in_v5_file`, OR2, OR3); no lidar bound in it
  (`missing_lidar_age`, OR3); one bound of a pair without the other (`unpaired_bound`, OR9); a minimum over its
  maximum (`bounds_reversed`, OR9); a `lidar_age` tick over `ticks_total` (`lidar_age_out_of_range`, OR11); a pair
  of bounds that differ with no `seed` (`missing_seed`).
- **The generator (spec D7.3 (a), OR14).** SplitMix64 in unsigned 64-bit arithmetic (every sum and product mod 2^64):
  `mix(z)` is `z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9; z = (z ^ (z >> 27)) * 0x94D049BB133111EB; return
  z ^ (z >> 31)`. Stream 1 is the log delays and stream 2 the lidar ages. A stream's i-th value (i from 1) is
  x_i = mix(stream × 2^32 + seed + i × 0x9E3779B97F4A7C15): SplitMix64's i-th output from the state
  stream × 2^32 + seed. A value in lo .. hi is lo + (x_i mod (hi − lo + 1)). Its bias is small: for 101 values, 79 of
  them have one preimage more than the other 22, out of about 1.8 × 10^17 each.
- **Write n's delay d_n** (n from 1: the n-th write the log accepts): t when a line `log_delay=n:t` exists; else
  `log_delay_min` when the bounds are equal; else stream 1's x_n drawn into `log_delay_min` .. `log_delay_max`; 0 when
  the file has no log bounds (OR2: a file with no `log_delay` key delays no write).
- **Tick k's age L_k** (k from 0): the raw age is a when a line `lidar_age=k:a` exists; else `lidar_age_min` when the
  bounds are equal; else stream 2's x_(k+1) drawn into `lidar_age_min` .. `lidar_age_max`. L_0 is tick 0's raw age
  and L_k = min(the raw age, L_(k−1) + 1): the applied age (spec D6.3 (a)), computed for every tick, F6's included.
  A value depends only on the seed, its stream and its own n or k, so an override changes no other value.
- **F5 (OR2).** An allowance run declares F5 when a write's delay can be 1 or more: `log_delay_max` of 1 or more, or
  a `log_delay` line of 1 or more ticks. Its FAULT line is in `docs/trace-format.md`, "REJECT and the allowance
  records".
- **The SCENARIO line (spec D7.3 (a), D7.7 (a)).** An allowance file's line leaves out `lidar_latency_ticks` and
  `log_latency_ticks` (the file has neither) and adds, after the F6, F7 and F8 keys and before the 2D keys, the
  allowance keys the file holds, in this order: `seed`, `log_delay_min`, `log_delay_max`, each `log_delay` line in
  file order, `lidar_age_min`, `lidar_age_max`, each `lidar_age` line in file order.

An allowance file (the example of the generator's sample values; 1D, 600 ticks):
```
name=allow-example
ticks_total=600
robot_start_mm=0
person_x_mm=5000
person_appear_tick=none
accel_mm_s2=1000
brake_mm_s2=2000
contract_version=5
seed=42
log_delay_min=0
log_delay_max=20
log_delay=3:100
lidar_age_min=1
lidar_age_max=8
lidar_age=10:50
```
Its first delays d_1 .. d_6 are 12 17 100 12 0 1, and its applied ages L_0 .. L_11 are 1 2 3 4 5 6 7 5 6 5 6 5.
