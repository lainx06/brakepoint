# Crash-Test Lab (working name)

A crash-test lab for robot software. Before control code goes near a real robot, the lab runs it on QNX against the
moments that cause accidents (a person stepping out, a frozen program, a dead sensor, a slow disk) and shows where it
failed. Everything here is **software-in-the-loop simulation**: the robot's devices are simulated QNX resource
managers, and every timing figure is measured in emulation, under the assumptions listed with it.

**This repository is at its first milestone (card T-01).** It contains:
1. A QNX 8.0 image that boots in QEMU and runs our programs on the target.
2. Nine checks of the QNX features the lab relies on, each with its measured result.
3. The first simulated device, the motor at `/dev/sim/motor`, designed to stop on its own when commands stop arriving.
4. Fifteen tests of that motor, run on the QNX target, and a mutation run in which the tests caught all five
   deliberate bugs.

The physics, the scenario runner, the independent checker and the dashboard come in later cards.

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
| Resource managers (`resmgr_attach`, `iofunc_*`, `devctl`) | `target/motor/sim_motor.c`, `target/features/fc_resmgr.c` | `docs/evidence/T-01/runs/target-test-20261110T020917Z/serial.log` |
| Native message passing and pulses (`MsgSend`, `MsgReceive`, `MsgReply`, `MsgSendPulse`) | `target/features/fc_msgpass.c` | `docs/evidence/T-01/features.md` |
| Priority inheritance and `_NTO_CHF_FIXED_PRIORITY` | `target/features/fc_prio.c` | `features.md` |
| Disconnect notification when a client is killed | `target/features/fc_disconnect.c`, `sim_motor.c` (`close_ocb`) | `features.md`, test T12 |
| `procmgr_event_notify` for process death | `target/features/fc_procdeath.c` | `features.md` |
| `SIGSTOP` / `SIGCONT` | `target/features/fc_sigstop.c`, test T13 | `features.md`, test T13 |
| `SCHED_FIFO` and periodic timer pulses (`timer_create`) | `target/features/fc_timer.c`, the motor's 5 ms expiry timer | `features.md`, test T07 |
| Security types and policies (`on -T`, `secpol_check_permission`) | `target/features/fc_secpol.c`, `target/secpol/policy.txt` | `features.md` |
| `tracelogger` with the instrumented kernel, decoded by `traceprinter` on the target | `target/features/fc_trace.c` | `features.md` |

The feature table with every measured number is `docs/evidence/T-01/features.md`. The motor's rules are
`docs/device-contract.md`. The full card report is `docs/evidence/T-01/report.md`.

## The simulated motor in one paragraph
`/dev/sim/motor` accepts one 12-byte command per write (velocity and a sequence number). Its rules allow only one
writer at a time, and say that if no valid command arrives for 100 ms, the motor sets its velocity to zero by itself,
using its own 5 ms timer, with no part played by the controller. In the tests, when the controller was frozen
(SIGSTOP) or killed (SIGKILL), the motor stopped. In the recorded run, 20 trials stopped between 100.5 and 104.2 ms after the last command, in emulation under the assumptions in
`features.md`.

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
| `make deploy PROFILE=hello` | Clean build of the target programs, then builds the QNX image. Profiles: `none`, `hello`, `features`, `tests`, `trace`, `secpol`. |
| `make qemu` | Boots the last built image with an interactive console. Leave it with Ctrl-a x. |
| `make boot-test` | Builds the `hello` image, boots it, and checks that our program printed on the target. |
| `make features` | Builds and boots the image that runs the seven feature checks. |
| `make target-test` | Builds and boots the image that runs the fifteen motor tests (`TEST ... PASS` lines). |
| `make secpol` | Builds and boots the security-policy image and runs that check. |
| `make trace` | Builds and boots the trace image and runs that check. |
| `make a5-check` | Repository hygiene check (clean tree, license, no build output or SDP files committed). Writes `build/a5/a5.txt`. |
| `make a6-check` | Checks that every motor-test run recorded its binary hashes, versions and commands. Writes `build/a6/a6.txt`. |

Every boot runs headless with no network device and writes its evidence to
`docs/evidence/T-01b/runs/<suite>-<UTC time>/` (T-01's runs are in `docs/evidence/T-01/runs/`). The run script waits for the guest to shut down; if it doesn't, the
script stops QEMU itself. A boot that does not finish cleanly is marked INCONCLUSIVE, never
PASS.

## Results words
Every result is PASS, FAIL, INCONCLUSIVE (evidence missing or incomplete) or NOT AVAILABLE (the feature could not be
tried in this image). A passing test shows the behaviour held in that run, under its assumptions; it doesn't prove
the behaviour holds in general.

## License
MIT, see `LICENSE`.
