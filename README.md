# Crash-Test Lab (working name)

A crash-test lab for robot software. Before control code goes near a real robot, the lab runs it on QNX against the
moments that cause accidents (a person stepping out, a frozen program, a dead sensor, a slow disk) and shows where it
failed. Everything here is **software-in-the-loop simulation**: the robot's devices are simulated QNX resource
managers, and every timing figure is measured in emulation, under the assumptions listed with it.

**This repository is at card T-02 (in progress).** It contains:
1. A QNX 8.0 image that boots in QEMU and runs our programs on the target.
2. Nine checks of the QNX features the lab relies on, each with its measured result (card T-01).
3. `simd`, one QNX process that runs the simulated world on deterministic 10 ms ticks and owns the simulated motor
   (`/dev/sim/motor`) and lidar (`/dev/sim/lidar`), with a recorded plant trace that can be replayed (card T-02).
4. `sim_test`, 21 tests of simd run on the QNX target, and 13 deliberate bugs (mutants) for them to catch. The T-02
   results are not recorded yet: the target runs come after the lead's review.

The scenario runner, the controllers, the independent checker and the dashboard come in later cards.

## Versions
| What | Version |
|---|---|
| QNX | QNX SDP 8.0 (8.0.5), QNX OS 8.0.0 kernel on the target (`uname -a` in every boot log) |
| Target | QEMU x86_64 (TCG emulation), QEMU 8.2.2; KVM is not available on the development machine |
| Toolchain | `qcc -Vgcc_ntox86_64` (gcc 12.2.0 for QNX) |
| Host | Linux (Ubuntu 24.04 under WSL2) |

Each run records all three QNX SDP version records, the QEMU and `qcc` versions, the exact commands and the SHA-256
of every binary in its `env.txt`, `commands.txt` and `deploy-manifest.txt`.

## What runs on QNX, and where the proof is
| QNX feature | Our file | Evidence (output) |
|---|---|---|
| Resource managers (`resmgr_attach`, `iofunc_*`, `devctl`) | `target/sim/simd.c` (T-02), `target/features/fc_resmgr.c` | `docs/evidence/T-01/runs/target-test-20261110T020917Z/serial.log` (T-01's motor); T-02 runs not recorded yet |
| Native message passing and pulses (`MsgSend`, `MsgReceive`, `MsgReply`, `MsgSendPulse`) | `target/features/fc_msgpass.c` | `docs/evidence/T-01/features.md` |
| Priority inheritance and `_NTO_CHF_FIXED_PRIORITY` | `target/features/fc_prio.c`; simd's channel (`target/sim/simd.c`) | `features.md`; T-02 test S5 (not run yet) |
| Disconnect notification when a client is killed | `target/features/fc_disconnect.c`, `simd.c` (`close_ocb`) | `features.md`, test T12 |
| `procmgr_event_notify` for process death | `target/features/fc_procdeath.c` | `features.md` |
| `SIGSTOP` / `SIGCONT` | `target/features/fc_sigstop.c`, test T13 | `features.md`, test T13 |
| `SCHED_FIFO` and timer pulses (`timer_create`, `timer_settime`) | `target/features/fc_timer.c`; simd's tick timer (one-shot, absolute, re-armed each tick) | `features.md`, test T07 |
| Security types and policies (`on -T`, `secpol_check_permission`) | `target/features/fc_secpol.c`, `target/secpol/policy.txt` | `features.md` |
| `tracelogger` with the instrumented kernel, decoded by `traceprinter` on the target | `target/features/fc_trace.c` | `features.md` |

The feature table with every measured number is `docs/evidence/T-01/features.md`. The device rules are
`docs/device-contract.md` (version 2); the world and its integer physics are `docs/scenario-format.md`; the plant
trace and replay are `docs/trace-format.md`. Card reports: `docs/evidence/T-01/report.md`, `docs/evidence/T-01b/report.md`.

## The simulated motor in one paragraph
`/dev/sim/motor` accepts one 12-byte command per write (velocity and a sequence number). Its rules allow only one
writer at a time. Since T-02 the lease counts simulation ticks: if no valid command is accepted for 10 ticks (nominally
100 ms), the commanded velocity becomes zero by itself, with no part played by the controller, and the simulated robot
brakes. T-01's standalone motor used a 100 ms wall-clock lease: in its tests, when the controller was frozen (SIGSTOP)
or killed (SIGKILL), the motor stopped, and in the recorded run 20 trials stopped between 100.5 and 104.2 ms after the
last command, in emulation under the assumptions in `docs/evidence/T-01/features.md`.

## Prerequisites (nothing in this repo installs anything)
- QNX SDP 8.0 installed, with `qnxsdp-env.sh` sourced in the shell (a QNX license is needed to build).
- `qemu-system-x86_64` installed.
- python3, gcc and GNU make on the host.

## Commands
Run from the repository root, in a shell where `qnxsdp-env.sh` has been sourced.

| Command | What it does |
|---|---|
| `make check-prereqs` | Prints tool locations and versions. Changes nothing. |
| `make host-test` | Host-side tests: log parsing, the run script against a fake QEMU, the device-contract layout. No QNX tools needed. |
| `make deploy PROFILE=hello` | Clean build of the target programs, then builds the QNX image. Profiles: `none`, `hello`, `features`, `sim`, `trace`, `secpol`. |
| `make qemu` | Boots the last built image with an interactive console. Leave it with Ctrl-a x. |
| `make boot-test` | Builds the `hello` image, boots it, and checks that our program printed on the target. |
| `make features` | Builds and boots the image that runs the seven feature checks. |
| `make sim` | Builds and boots the image that runs `sim_test` (T00-T14 and S1-S6, `TEST ...` lines) and prints simd's plant traces. `make sim MUTANT=m1` .. `m13` runs it on a deliberately broken simd. |
| `make secpol` | Builds and boots the security-policy image and runs that check. |
| `make trace` | Builds and boots the trace image and runs that check. |
| `make a5-check` | Repository hygiene check (clean tree, license, no build output or SDP files committed). Writes `build/a5/a5.txt`. |
| `make a6-check` | Checks that every test run recorded its binary hashes, versions and commands, and that its evidence files agree. Writes `build/a6/a6.txt`. |

`make target-test` (T-01's motor tests) was retired in T-02 with the standalone motor; its runs stay in
`docs/evidence/T-01/runs/` and `docs/evidence/T-01b/runs/`.

Every boot runs headless with no network device and writes its evidence to `docs/evidence/<card>/runs/<suite>-<UTC
time>/`, where `<card>` is the current card named in `locks/card`. The run script waits for the guest to shut down; if
it doesn't, the script stops QEMU itself. A boot that does not finish cleanly is marked INCONCLUSIVE, never PASS.

## Results words
Every result is PASS, FAIL, INCONCLUSIVE (evidence missing or incomplete) or NOT AVAILABLE (the feature could not be
tried in this image). A passing test shows the behaviour held in that run, under its assumptions; it doesn't prove
the behaviour holds in general.

## License
MIT, see `LICENSE`.
