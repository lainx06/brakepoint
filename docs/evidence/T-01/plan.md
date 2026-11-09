# T-01 plan (builder, Opus 5.5 / high)

Status: plan posted 2026-11-09. Ruling R2 received (below). The other questions in §9 await the lead's rulings.
No code written, nothing installed, QEMU not run.

## Rulings received
- **R2 (owner, 2026-11-09): accelerator.** `/dev/kvm` exists on the host (root:kvm, mode 660); the owner's user is not
  yet in the `kvm` group. The owner adds it after this plan is committed, then restarts WSL. **Until the owner
  confirms, no timing runs.** If the owner confirms KVM works, all timing runs (expiry trials, 10 ms timer, priority
  inheritance) run outside the sandbox with KVM. Otherwise all runs use TCG. **Never mix the two.** The accelerator is
  recorded in `env.txt` for every run. The builder makes no sudo or group changes.

## 0. Prerequisite checks (print only, run inside the sandbox on 2026-11-09)
| Check | Result |
|---|---|
| `which qemu-system-x86_64` | found; `qemu-system-x86_64 --version` → QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18) |
| `qcc -V` | `license check failed` (inside the sandbox; `~/.qnx` is read-denied there) |
| Image tool | `mkqnximage` at `$QNX_HOST/../../common/bin/mkqnximage`; `mkifs`, `ntox86_64-gcc`, host `secpolcompile` and `traceprinter` present |
| Target tools in the SDP | `tracelogger`, `traceprinter`, `on`, `od`, `pidin`, `/sbin/shutdown` present; no `base64`, `sha256sum` or `cksum` |
| Default kernel | `mkqnximage --help=proc`: default is `procnto-smp-instr` (instrumented) |
| `ls -l /dev/kvm` | absent inside the sandbox. Outside: exists, root:kvm 660, owner's user not yet in the group (R2) |
| Host | gcc 13.3, python3 3.12.3, make 4.4.1; disk and memory well under the 20 GB caps |

Consequences:
1. `qcc` can't build inside the sandbox. `mkifs` and `mkqnximage` probably fail the same way (UNVERIFIED). Every
   compile and image step runs outside the sandbox (§4).
2. No timing runs until the owner confirms the accelerator (R2).
3. `git status` inside the sandbox shows placeholder character devices (`.bashrc`, `.gitconfig`, ...) mounted by the
   sandbox. Files are staged by explicit path, never `git add -A`; A5 (clean status) is checked outside the sandbox.

SDP version: the card says 8.0.5. Not yet confirmed from a file outside `~/.qnx`: UNVERIFIED until found in the SDP
tree or confirmed by the owner. The target's `uname -a` is recorded too.

## 1. Repo layout and build
```
target/motor/        /dev/sim/motor resource manager + contract header (shared with tests)
target/features/     one program per feature check
target/tests/        motor_test (step-4 suite) + motor_client helper (child writer process)
target/image/        our own mkqnximage snippet templates + autorun.sh (target side)
host/                qemu run script, serial-log parser, od-dump decoder, evidence/hash script
tests/host/          host-only tests (parser, decoder, contract layout via gcc static asserts)
docs/device-contract.md, docs/evidence/T-01/, README.md, LICENSE (MIT), Makefile
build/               gitignored: target binaries, image work dir, run dirs
```
- `make target`: `qcc -Vgcc_ntox86_64 -Wall -Wextra -Werror` into `build/target/x86_64/`.
- `make image`: `mkqnximage --type=qemu --arch=x86_64 --ssh-ident=none --noprompt --force` run inside `build/image/`.
  It creates `local/` and `output/` there (`ifs.bin`, `disk-qemu.vmdk`). Nothing from the SDP or the image is
  committed.
- Our files enter the image through templates in `target/image/` copied into `build/image/local/snippets/`
  (`data_files.custom`, `post_start.custom`). Written by us; the tool's docs and help were read, no samples copied.

## 2. `make deploy`: image rebuild, no network, no shared folder
`make deploy [PROFILE=hello|features|tests|trace|secpol]`:
1. Clean build.
2. Stage binaries and a `profile` file under `/data/crashlab/` in the data partition (not the IFS, which `mkifs` may
   strip).
3. Rebuild the image.
4. Write `build/deploy-manifest.txt` with the SHA-256 of each staged binary, `ifs.bin` and the disk image.

At boot, `post_start.custom` runs `/data/crashlab/autorun.sh`, which runs the profile and prints results between
`=== CRASHLAB BEGIN <suite>` / `=== CRASHLAB END <suite> rc=N` markers.

The image may not be a byte-for-byte copy of the staged binaries (UNVERIFIED). To check, autorun prints
`od -An -tx1 -v` of each deployed binary between markers; the host reassembles them and compares SHA-256 against the
manifest. A mismatch, or a missing or empty dump, makes the run's evidence INCONCLUSIVE.

No network or shared folder: the image tool's own runner uses `-netdev bridge` (needs a root-owned setuid
`qemu-bridge-helper` and sudo setup), and the card forbids the network. The trace file leaves the guest the same way
(od dump over serial).

## 3. `make qemu` and headless runs
`host/qemu-run.sh` (our own command, modelled on the image tool runner's flags, no NIC):
```
timeout <T> qemu-system-x86_64 -smp 2 -m 1G <ACCEL>
  -drive file=build/image/output/disk-qemu.vmdk,if=ide -kernel build/image/output/ifs.bin
  -nographic -nic none -no-reboot -pidfile build/run/<id>/qemu.pid
  -monitor unix:build/run/<id>/mon.sock,server,nowait  -serial <stdio | file:build/run/<id>/serial.log>
```
- `<ACCEL>` is fixed per R2: `-enable-kvm -cpu host` (KVM) or `-cpu max` (TCG). The script refuses to run if the
  requested accelerator isn't the one recorded for the card's timing runs, so the two can't be mixed silently.
- `make qemu`: interactive, `-serial mon:stdio`, `timeout 3600`.
- `make boot-test | features | target-test | trace | secpol`: headless, serial to a file, `timeout 600`.
- Shutdown, in order: autorun ends with `shutdown` and `-no-reboot` makes QEMU exit; else `quit` on the monitor
  socket; last resort `kill <pid>` from the pidfile (never `pkill -f`), and that run is INCONCLUSIVE.
- Evidence: serial logs copied to `docs/evidence/T-01/`, with `commands.txt` (exact command lines), `env.txt`
  (`qcc -V`, `qemu --version`, SDP version source, host OS, **accelerator**, target `uname -a` and `pidin info`) and
  `hashes.txt`.
- Disk and memory: 1 GB guest RAM, image a few hundred MB. `df` and `free` checked before every build or boot.

## 4. Handoffs outside the sandbox
1. Before the first build: the owner chooses how compile and image steps run outside the sandbox: (a) the owner runs
   `make deploy PROFILE=...` and pastes the output back, or (b) the builder runs exactly those `make` targets with
   the sandbox disabled, one permission prompt per command, after showing the recipe. Builder recommends (b). The
   builder won't suggest allowlisting `~/.qnx`.
2. First boot (`make boot-test`, not a timing run): tried inside the sandbox first with TCG. If QEMU can't start, the
   builder stops and gives the owner the exact command to run outside.
3. Timing runs: per R2. None until the owner confirms the accelerator; then all of them with that accelerator only.
4. Card stop points: a missing prerequisite; an expensive check reaching 3 hours (record NOT AVAILABLE, report); a
   step failing twice (escalate to Opus xhigh in the same terminal, noted in the report).

## 5. `/dev/sim/motor` design
- Threads and priority: one thread, no locks. Every handler and the expiry pulse are serialized through one
  `dispatch` loop; handlers never block. The motor runs `SCHED_FIFO` at priority 40; the expiry pulse also has
  priority 40, so a low-priority client's inherited priority can't hold it back. `_NTO_CHF_FIXED_PRIORITY` is a T-02
  decision after the feature-check numbers.
- Command: `struct sim_motor_cmd {uint16_t magic; uint16_t version; uint32_t seq; int32_t velocity_mm_s;}`, 12 bytes,
  no padding. `_Static_assert` on size, each field's `offsetof`, and little-endian byte order. Magic `0x4D53`,
  version 1. Sent with `write()`.
- Validation order (documented) and error codes: size != 12 → `EMSGSIZE`; bad magic or version → `EPROTO`;
  |v| > 2000 → `EINVAL`; `seq` <= last accepted on this connection → `EINVAL` (reason `SEQ`); lease expired →
  `ETIMEDOUT` (§7). `seq` starts at 0 per connection, so the first valid `seq` is >= 1. No wrap: at `UINT32_MAX` the
  writer must reopen.
- A rejected command: rejected counter +1 and a reason code. Lease, `seq` and velocity untouched.
- Lease: only an accepted command sets `last_accept_ns = now` (`CLOCK_MONOTONIC`).
- Expiry: `timer_create(CLOCK_MONOTONIC)` with a periodic `SIGEV_PULSE` to the motor's own channel. On each pulse: if
  state == OK and `now - last_accept_ns >= 100 ms` → velocity = 0, state = EXPIRED, expired counter +1, event logged.
  Proposed check period 5 ms (named constant): expected window [100, 105 ms] plus clock granularity plus scheduling
  delay. `ClockPeriod()` is recorded. The 120 ms ceiling is A3's and is not changed. The client plays no part in
  expiry.
- Single writer: the `io_open` handler returns `EBUSY` for any open with `_IO_FLAG_WR` (including `O_RDWR`) while a
  writer OCB exists. Read-only opens are allowed, for status.
- Disconnect: the writer OCB's `io_close_ocb` (close or process death) → velocity = 0, state = DISCONNECTED,
  disconnected counter +1, event logged, writer slot freed.
- Known limitation (documented): `dup` and `fork` share the OCB, so a forked copy holding the fd delays DISCONNECTED.
  Optional stricter change, with tests: refuse `dup` on the writer OCB (pending ruling).
- Status `devctl`: `DCMD_SIM_MOTOR_STATUS = __DIOF(_DCMD_MISC, 1, struct sim_motor_status)`, read-only, any fd.
  Returns `{struct_version, commanded_velocity_mm_s, last_accepted_seq, state, writer_connected, last_reject_reason,
  accepted, rejected, expired, disconnected, last_accept_ns, last_state_change_ns}`, size static-asserted. Tests read
  state only through it.
- Event log: `{t_ns, type, seq, velocity, reason}` in a 64-entry ring with a total count so overwritten entries can be
  detected. Optional second read-only `devctl` (`DCMD_SIM_MOTOR_EVENTS`) to read it (pending ruling).
- States: OK, EXPIRED, DISCONNECTED, plus a proposed IDLE (no lease yet, v = 0) at start and after a new writer opens.
  IDLE → OK on an accepted command; OK → EXPIRED after 100 ms without one; any state → DISCONNECTED when the writer
  goes; a new writer → IDLE (pending ruling; the alternative without IDLE: a writer's open starts the 100 ms lease
  with v = 0).
- `read()` is not part of the contract and returns `ENOSYS`.

## 6. How each check measures its result
Each check prints `FEATURE <id> PASS|FAIL|NOT_AVAILABLE reason=... <numbers>`. The host parser turns these into
`features.md` rows; evidence pointers and doc links are added by hand. Rows marked (timing) wait for R2's
confirmation.

| Check | Measurement | PASS when |
|---|---|---|
| Resource manager | Attach `/dev/fc/rm` with `iofunc` defaults and a custom read handler; a child opens, reads, `stat`s | Bytes and `stat` type match |
| Messages and pulses | Child `MsgSend`s a payload; server `MsgReceive` → `MsgReply` with a transformed payload; then `MsgSendPulse` | Reply matches; pulse arrives with `rcvid == 0` and the same code and value |
| Priority inheritance (timing) | Server thread at priority 10 (FIFO); client thread at 30 sends; server reads its own current priority (`SchedGet` → `sched_curpriority`) while handling; default channel and `_NTO_CHF_FIXED_PRIORITY` | Two numbers printed, expected 30 and 10 |
| Disconnect on SIGKILL | Raw channel with `_NTO_CHF_DISCONNECT`, child connects, parent `SIGKILL`s it, server waits (1 s `TimerTimeout`) for `_PULSE_CODE_DISCONNECT`; resource-manager variant via `io_close_ocb` flag | Both seen within 1 s; kill-to-notification time recorded |
| `procmgr_event_notify` | Register `PROCMGR_EVENT_PROCESS_DEATH` with a pulse (`MsgRegisterEvent` first if QNX 8 requires it: UNVERIFIED), spawn child, kill it | Pulse within 1 s; record what it carries |
| SIGSTOP / SIGCONT | Child increments a shared-memory counter; parent samples every 50 ms | Rises; flat for 200 ms after SIGSTOP (`pidin` shows STOPPED); rises after SIGCONT |
| SCHED_FIFO + 10 ms pulse (timing) | Set FIFO priority 20, read back; periodic 10 ms timer pulse; time 500 pulses with `clock_gettime` | Readback FIFO/20, all 500 pulses, median period 10 ± 0.5 ms (proposed threshold, pending ruling); min/median/p99/max reported |
| Security policy (≤ 3 h) | Own policy text with a restricted `rogue_t` type, built in via `--policy` and `--secpol`; launch with `on -T`; read the type back; attempt a disallowed action; also try a resource-manager-side permission check | Denial observed, mode recorded; else NOT AVAILABLE with what's missing |
| `tracelogger` (≤ 3 h) | `tracelogger` for about 1 s during the message-passing check; decode with target `traceprinter`; also send the `.kev` out over serial and decode with host `traceprinter` | Both decode and contain the check's MsgSend/MsgReceive events |

Step-4 tests (target only; `motor_test` plus the `motor_client` child; counter deltas from the status `devctl`; each
prints `TEST <name> PASS|FAIL ...`):
- Valid command → accepted.
- 3000 → `EINVAL`; wrong size → `EMSGSIZE`; repeated `seq` → `EINVAL`, and the lease isn't renewed: after one accepted
  command, a repeated `seq` every 20 ms; EXPIRED must still arrive 100-120 ms after the accepted one (timing).
- Second writer → `EBUSY` from the same process and from a child; a read-only open still succeeds.
- Expiry, 20 trials (timing): fresh writer, one command at v = 500, stop, poll status every 1 ms (500 ms timeout).
  Trial value = `last_state_change_ns - last_accept_ns` (motor clock). Every trial in [100, 120] ms and v = 0;
  min / median / max reported. Client-observed delay reported, not judged.
- SIGKILL mid-stream → DISCONNECTED, v = 0, disconnected +1, slot freed (a new writer can open).
- SIGSTOP → EXPIRED within [100, 120] ms (timing), v = 0; after SIGCONT the child's next command gets `ETIMEDOUT` and
  v stays 0 (§7).

Proposed stricter extra (pending ruling): a mutation run from clean builds into `build/mutants/` with motors that
have no expiry, renew on reject, or no `EBUSY`. Each must make at least one step-4 test FAIL.

Full suite before each commit = host tests (parser, od decoder, contract layout with gcc) + the target suite via QEMU.
Host tests never run the step-4 tests.

## 7. Proposed behaviour after EXPIRED: latch on that connection
Once a connection's lease has expired, every command on it is rejected with `ETIMEDOUT` (counted as rejected, no
renewal); velocity stays 0 and state stays EXPIRED. Recovery is close and reopen: a fresh connection starts at IDLE
with a new `seq` space, and the next valid command resumes motion.

Why: a frozen controller resumed by SIGCONT would otherwise resume with commands built on an old view of the world.
Latching makes recovery deliberate ("lost lease → robot stops", CONTEXT §4).
Alternatives considered: auto-resume on the next valid command (lets a stale controller restart motion); an explicit
re-arm `devctl` (more API).
Sub-question: the expired writer keeps the slot (others get `EBUSY` until it closes). Proposed to keep that; the
runner kills frozen controllers in T-02.

## 8. Milestones (commit locally after the full suite; never push)
| Milestone | Delivers | Acceptance |
|---|---|---|
| M0 | Skeleton, MIT LICENSE, `.gitignore` (`build/`), `make check-prereqs`, README stub | |
| M1 | Image, `make qemu`, `make deploy`, hello over serial | A1 |
| M2 | Seven cheap feature checks (timing rows wait for R2) | A2, part |
| M3 | Motor and `device-contract.md` | A4 |
| M4 | Step-4 tests, 20 trials, hashes (timing rows wait for R2) | A3, A6 |
| M5 | Security policy and tracing, each time-boxed | A2, rest |
| M6 | `features.md`, README, `report.md`, resume note in `~/crashlab-resume.md` | |

## 9. Open questions (pending)
1. Outside-sandbox builds: (a) owner runs them, or (b) builder runs them unsandboxed with per-command approval (§4).
2. MIT copyright holder line, given "no user names in committed files" (e.g. "Crash-Test Lab contributors").
3. May the builder fetch `www.qnx.com/developers/docs/8.0` only? If not, doc links and API details from memory are
   UNVERIFIED until checked.
4. Rulings: IDLE state; events `devctl`; 5 ms expiry check period; refusing `dup` on the writer OCB; the
   10 ± 0.5 ms timer threshold; the mutation run; latching after EXPIRED (§7).
5. Source for the SDP version (8.0.5).
