# Writing a controller for the Crash-Test Lab (T-03a)

This guide says how a controller program uses the lab's devices, so that the lab can run it against a scenario and a
fault and record what the simulated robot did. It is the seed of the codelab (CONTEXT V9). The rules are in
`docs/device-contract.md` (contract version 4); this guide only shows how to follow them.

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

**Where a controller runs.** The runner starts it as the user `ctl_user` (uid 1000) with the security type
`default__ctl`, with only its stdin, stdout and stderr open (`target/runner/runner.c` 358-368; `docs/isolation.md`, "How
the controller is confined"). The lab's policy grants that type `sim_motor:write` and the self-abilities `fork`,
`prot_exec`, `pgrp` and `map_fixed`, and nothing else (`target/secpol/lab-policy.txt` 102, 105-114): it is refused
`/dev/sim/ctl`, and it cannot write the lab's files, to which it is "other" (they are owned by root). Row I1 tests these
refusals, and row I2 the cleanup of a child that leaves the controller's process group. This is a tested boundary for
the listed actions, not a security claim; the details are in `docs/isolation.md`.

## The motor
- Write one `struct sim_motor_cmd` per `write()`: `magic` `SIM_MOTOR_MAGIC`, `version` `SIM_MOTOR_VERSION`, `seq`
  (strictly increasing on this connection, the first >= 1) and `velocity_mm_s` (-2000 .. 2000).
- **The lease:** a command holds for 10 control cycles (`SIM_MOTOR_LEASE_TICKS`, nominally 100 ms). If no command is
  accepted for 10 control cycles, the motor goes to EXPIRED and the robot brakes to a stop at the plant's limit. Send a
  command every loop, even when the velocity doesn't change, to keep the lease alive.
- **EXPIRED latches:** every later command on that connection fails with `ETIMEDOUT`. The only way back is to close
  and reopen the motor. The lab's own controllers do not reopen: a stopped robot stays stopped.
- If the controller dies, its connection closes and the motor goes to DISCONNECTED (velocity 0). If it freezes, the
  lease runs out. Either way the robot stops: the lab's motor fails closed whatever the controller does.

## The lidar
- Each `read()` returns the reading reported during the current control cycle: `valid`, `measured_tick` and `range_mm`
  (the distance from the robot's front to the person, rounded up to whole millimetres; 10000 when no person is ahead).
- The reading is `lidar_latency_ticks` control cycles old (2 in the standard scenarios). Before the first measurement
  `valid` is 0: command 0 until it is 1.
- If `measured_tick` stops advancing, the data is stale. The lab's controllers command 0 after 5 loops without a new
  reading (stale data: the robot stops).

## The log, and why diagnostic logging belongs off the control loop
`/dev/sim/log` stands for slow storage. A `write()` to it returns only after `log_latency_ticks` control cycles (fault
F5); in normal scenarios that is 0 and the write returns at once. A control loop that writes to it directly therefore
runs normally under test conditions and stalls when storage is slow. The `reference` controller hands its log lines to a
second, lower-priority thread through a small ring buffer: the control thread never calls `write()` on the log, and a
line that finds the ring full is dropped and counted. The `logblock` controller (a deliberate mutation, below) writes
its "braking" line directly from the control loop, before it sends the brake command.

## What the lab does to a controller
| Fault | How | What the plant trace shows |
|---|---|---|
| F1 person steps out | the scenario places a person ahead from a stated control cycle | `FAULT <tick> F1`; the lidar range |
| F2 controller crash | armed by the runner, delivered by simd at the stated control cycle: SIGKILL to the controller's process group | `FAULT <tick> F2`, the motor's DISCONNECTED |
| F3 controller freeze | armed by the runner, delivered by simd at the stated control cycle: SIGSTOP, never resumed | `FAULT <tick> F3`, the lease's EXPIRED |
| F4 a second process tries to drive the motor | the scenario's `f4_at_tick` (`docs/scenario-format.md`); the runner (`--fault F4 --at-tick N`) starts the lab's `unapproved_client` once before the controller and again at control cycle N (`target/runner/runner.c` 710, 774-795); simd refuses its motor write open with `EPERM`, by the security policy (`docs/device-contract.md`, "Security policy") | `FAULT <tick> F4 at_tick=<n>`; a `DENIED <tick> device=motor ... result=EPERM` line for each refused open (`docs/trace-format.md`) |
| F5 slow log device | the scenario's `log_latency_ticks` | `FAULT 0 F5`; LOG lines with each write's accept and reply cycles |

The lab records the simulated robot's motion (`docs/trace-format.md`). The checker judges the simulated plant's records
only: the robot's motion and simd's records of which process was given or refused the motor (`docs/checker-rules.md`
4-7). It never reads a controller's own messages: a controller's standard output stays in a file in the guest (except
the reports of the lab's two isolation test programs, `docs/trace-format.md` 229-230), and the bytes written to the
log device are not kept.

## Running a controller
```
runner --simd /data/crashlab/bin/simd --controller /data/crashlab/bin/<name> \
       --scenario /data/crashlab/fixtures/<scenario>.scn --label <L> --out /data/crashlab/out \
       [--fault F2|F3|F4 --at-tick N]
```
The runner starts simd, waits for its devices, starts the controller in its own process group, arms the fault (if
any), waits for the scenario's last control cycle, then stops the controller's whole group and records how it ended
(`docs/trace-format.md`, "Runner section"). The lab suite (`make lab`) runs the calibration matrix this way.

## The lab's three controllers
| Controller | What it is |
|---|---|
| `reference` | cruises at 2000 mm/s; brakes when the range is at most `d_req(v) = v x T_r + v^2 / (2 x a) + M` (v its commanded speed, a = 2000 mm/s^2, the standard brake value it assumes, T_r = 50 ms, M = 50 mm); then holds 0; logs off the control loop |
| `buggy-fast` | **a deliberate mutation** of `reference`, labelled in its source: it brakes at `v^2 / (2 x a)` only, without the reaction and margin terms, so it brakes too late |
| `logblock` | **a deliberate mutation** of `reference`, labelled in its source: it writes its decision lines with a blocking `write()` inside the control loop, so a slow log delays its brake command |

These numbers are frozen (ruling R50 Q7). They were fixed before any target run by a host model of the loops on the real
core (`tests/host/ctrl_model.c`, `tests/host/test_ctrl.py`; output in `docs/evidence/T-03a/host-model-sweep.txt`): over
loop phases, 0 to 3 control cycles of controller lateness at the critical moment and startup offsets of 0 to 20 control
cycles, the reference stops at least 60 mm before the person in the F1 and F5 scenarios (up to 5 control cycles of
lateness, 20 mm), while buggy-fast, and logblock with the slow log, reach the person in every case. That is a model
result; the target rows are the evidence, in emulation, under the assumptions listed with them. The lab uses these
controllers to show that it tells them apart by the robot's motion alone (the calibration matrix,
`docs/evidence/T-03a/`). Whether any controller is acceptable is not decided here. Verdicts come from the checker
(`checker/check.py`, rules K1-K8 in `docs/checker-rules.md`): a host program that reads a recorded run after it ends,
contains no AI and shares no code with the simulator or the controllers (`tests/host/test_t12_independence.py`). These
are checker-v8's files, frozen as the tag `checker-v8` (on commit `013d2b5`); their working label is explained in the
README's "Limits".
