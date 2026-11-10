# Crash-Test Lab (working name)

A crash-test lab for robot motion-control software on QNX: it runs a controller against the moments that cause
accidents (a person stepping out, a frozen program, a dead sensor, a slow disk) and shows where it failed. This is
software-in-the-loop simulation.

**Status: stub (card T-01, milestone M0).** Nothing here runs on QNX yet. This README is filled in at M6 with the
QNX files and APIs used, the evidence for each, and the assumptions behind every timing number.

## Versions
- QNX SDP 8.0 (8.0.5). The three version records are written to each run's `env.txt`.
- Target: QEMU x86_64 (TCG emulation). KVM is not available on the development machine, so every run uses TCG and
  every timing result lists TCG among its assumptions.
- Toolchain: `qcc -Vgcc_ntox86_64`.
- Host: Linux (WSL2).

## Prerequisites (nothing here installs anything)
- QNX SDP 8.0 installed, with `qnxsdp-env.sh` sourced in the shell.
- `qemu-system-x86_64` installed (TCG emulation; KVM is not needed).
- python3, gcc, GNU make.

## Commands
| Command | What it does | Needs the QNX toolchain / QEMU |
|---|---|---|
| `make check-prereqs` | prints tool locations and versions; changes nothing | no |
| `make host-test` | host-side tests (log parsing, run script against a fake QEMU) | no |
| `make deploy PROFILE=<none\|hello\|features\|tests\|trace\|secpol>` | clean build + image rebuild | yes |
| `make boot-test` | builds the `hello` image, boots it headless, collects evidence | yes |
| `make qemu` | interactive console on the last built image (leave with Ctrl-a x) | yes |

Run evidence goes to `docs/evidence/T-01/runs/<suite>-<UTC time>/`.

## License
MIT, see `LICENSE`.
