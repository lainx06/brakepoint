# Writing a controller for the Crash-Test Lab (T-03a)

This guide says how a controller program uses the lab's devices, so that the lab can run it against a scenario and a
fault and record what the simulated robot did. It is the seed of the codelab (CONTEXT V9). The rules are in
`docs/device-contract.md` (contract version 3); this guide only shows how to follow them.

The lab is a simplified one-dimensional software-in-the-loop test plant running on QNX 8.0 in QEMU. Nothing here says
anything about a real robot. Timing figures are in emulation, under the assumptions listed with each result.

## What the lab gives a controller
| Device | Open with | What it is |
|---|---|---|
| `/dev/sim/motor` | `O_WRONLY` (one writer at a time) | the motor: one 12-byte command per `write()` sets the commanded velocity |
| `/dev/sim/lidar` | `O_RDONLY` | the range to the person ahead: one 24-byte reading per `read()` |
| `/dev/sim/log` | `O_WRONLY` | a log device: each `write()` of 1 .. 256 bytes returns only after the scenario's log latency |

A controller is a standalone QNX binary that uses only these devices, through the headers
`target/include/sim_motor.h`, `sim_lidar.h` and `sim_log.h`. It never includes simd's own code (`sim_core.h`), and
it never needs to know which scenario or fault it is in. Swapping one controller binary for another needs no change to
the lab.

## The motor
- Write one `struct sim_motor_cmd` per `write()`: `magic` `SIM_MOTOR_MAGIC`, `version` `SIM_MOTOR_VERSION`, `seq`
  (strictly increasing on this connection, the first >= 1) and `velocity_mm_s` (-2000 .. 2000).
- **The lease:** a command holds for 10 ticks (`SIM_MOTOR_LEASE_TICKS`, nominally 100 ms). If no command is accepted
  for 10 ticks, the motor goes to EXPIRED and the robot brakes to a stop at the plant's limit. Send a command every
  loop, even when the velocity doesn't change, to keep the lease alive.
- **EXPIRED latches:** every later command on that connection fails with `ETIMEDOUT`. The only way back is to close
  and reopen the motor. The lab's own controllers do not reopen: a stopped robot stays stopped.
- If the controller dies, its connection closes and the motor goes to DISCONNECTED (velocity 0). If it freezes, the
  lease runs out. Either way the robot stops: the lab's motor fails closed whatever the controller does.

## The lidar
- Each `read()` returns the reading reported during the current tick: `valid`, `measured_tick` and `range_mm` (the
  distance from the robot's front to the person, rounded up to whole millimetres; 10000 when no person is ahead).
- The reading is `lidar_latency_ticks` ticks old (2 in the standard scenarios). Before the first measurement `valid`
  is 0: command 0 until it is 1.
- If `measured_tick` stops advancing, the data is stale. The lab's controllers command 0 after 5 loops without a new
  reading (stale data: the robot stops).

## The log, and why diagnostic logging belongs off the control loop
`/dev/sim/log` stands for slow storage. A `write()` to it returns only after `log_latency_ticks` ticks (fault F5); in
normal scenarios that is 0 and the write returns at once. A control loop that writes to it directly therefore runs
normally under test conditions and stalls when storage is slow. The `reference` controller hands its log lines to a
second, lower-priority thread through a small ring buffer: the control thread never calls `write()` on the log, and a
line that finds the ring full is dropped and counted. The `logblock` controller (a deliberate mutation, below) writes
its "braking" line directly from the control loop, before it sends the brake command.

## What the lab does to a controller
| Fault | How | What the plant trace shows |
|---|---|---|
| F1 person steps out | the scenario places a person ahead from a stated tick | `FAULT <tick> F1`; the lidar range |
| F2 controller crash | armed by the runner, delivered by simd at the stated tick: SIGKILL to the controller's process group | `FAULT <tick> F2`, the motor's DISCONNECTED |
| F3 controller freeze | armed by the runner, delivered by simd at the stated tick: SIGSTOP, never resumed | `FAULT <tick> F3`, the lease's EXPIRED |
| F5 slow log device | the scenario's `log_latency_ticks` | `FAULT 0 F5`; LOG lines with each write's accept and reply ticks |

The lab records the simulated robot's motion (`docs/trace-format.md`) and judges only that motion. It never reads a
controller's own messages: a controller's standard output stays in a file in the guest, and the bytes written to the
log device are not kept.

## Running a controller
```
runner --simd /data/crashlab/bin/simd --controller /data/crashlab/bin/<name> \
       --scenario /data/crashlab/fixtures/<scenario>.scn --label <L> --out /data/crashlab/out [--fault F2|F3 --at-tick N]
```
The runner starts simd, waits for its devices, starts the controller in its own process group, arms the fault (if
any), waits for the scenario's last tick, then stops the controller's whole group and records how it ended
(`docs/trace-format.md`, "Runner section"). The lab suite (`make lab`) runs the calibration matrix this way.

## The lab's three controllers
| Controller | What it is |
|---|---|
| `reference` | cruises at 2000 mm/s; brakes when the range is at most `d_req(v) = v x T_r + v^2 / (2 x a) + M` (v its commanded speed, a = 2000 mm/s^2, the standard brake value it assumes, T_r = 50 ms, M = 50 mm); then holds 0; logs off the control loop |
| `buggy-fast` | **a deliberate mutation** of `reference`, labelled in its source: it brakes at `v^2 / (2 x a)` only, without the reaction and margin terms, so it brakes too late |
| `logblock` | **a deliberate mutation** of `reference`, labelled in its source: it writes its decision lines with a blocking `write()` inside the control loop, so a slow log delays its brake command |

These numbers are frozen (ruling R50 Q7). They were fixed before any target run by a host model of the loops on the
real core (`tests/host/ctrl_model.c`, `tests/host/test_ctrl.py`; output in `docs/evidence/T-03a/host-model-sweep.txt`):
over loop phases, 0 to 3 ticks of controller lateness at the critical moment and startup offsets of 0 to 20 ticks,
the reference stops at least 60 mm before the person in the F1 and F5 scenarios (up to 5 ticks of lateness, 20 mm),
while buggy-fast, and logblock with the slow log, reach the person in every case. That is a model result; the target
rows are the evidence, in emulation, under the assumptions listed with them. The lab uses these controllers to show that it
tells them apart by the robot's motion alone (the calibration matrix, `docs/evidence/T-03a/`). Whether any controller
is acceptable is not decided here: verdicts come with the checker (T-04).
