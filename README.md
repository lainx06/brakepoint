# Crash-Test Lab (working name)

A crash-test lab for robot software. Before control code goes near a real robot, the lab runs it on QNX against the
moments that cause accidents (a person stepping out, a frozen program, a dead sensor, a slow disk) and shows where it
failed. Everything here is **software-in-the-loop simulation**: the robot's devices are simulated QNX resource
managers, and every timing figure is measured in emulation, under the assumptions listed with it.

**What this repository holds** (at the commit that closes card T-04f; each item names the record that shows it):
1. A QNX 8.0 image that boots in QEMU (x86_64, software emulation) and runs the lab's programs (card T-01,
   `docs/evidence/T-01/report.md`).
2. `simd`, one QNX program that runs the simulated world in fixed control cycles of 10 ms of simulated time and serves
   the simulated robot's devices: the motor, the lidar, a log device and the lab's fault control (`/dev/sim/motor`,
   `/dev/sim/lidar`, `/dev/sim/log`, `/dev/sim/ctl`). Their rules are device contract version 4
   (`docs/device-contract.md`). simd records what the simulated robot did, cycle by cycle, in a plant trace that can be
   replayed (`docs/trace-format.md`).
3. The runner (`target/runner/runner.c`): runs one controller against one scenario with at most one fault (F1 a person
   steps out, F2 the controller crashes, F3 it freezes, F4 a second program tries to drive the motor, F5 the log device
   is slow). It starts the controller as a separate non-root user under a restricted QNX security type
   (`docs/isolation.md`).
4. The lab's controllers: `reference`, and two deliberate mutations of it, `buggy-fast` (brakes too late) and
   `logblock` (writes its log inside the control loop) (`docs/controller-guide.md`); `plain`, the reference without its
   logging, the starting point given to an AI coding agent (`target/controllers/plain.c` 3-5); and three test programs
   for the lab's own boundaries, `boundary_probe`, `forking_controller` and `unapproved_client` (`docs/isolation.md`).
5. The lab suite (`make lab`), 15 rows (`target/tests/lab_test.c` 1378-1392). Each row names the plant facts the lab
   expects for it, and in two rows a deliberately mutated controller is expected to reach the person (C3, `buggy-fast`;
   C7, `logblock` with the slow log). In the latest committed lab run each row's plant facts were the ones the lab
   expects for that row, those two rows included: `TESTS total=15 pass=15 fail=0 inconclusive=0`
   (`docs/evidence/T-04d/runs/lab-20261119T173829Z/serial.log`, line 98), in emulation, under the assumptions in that
   run's records.
6. The controller matrix (`make matrix`): one controller under test through five situations, rows M1-M5
   (`docs/trace-format.md`, "The controller matrix"); its committed runs are in `docs/evidence/T-04b/runs/` and
   `docs/evidence/T-04d/runs/`.
7. A separate checker (`checker/check.py`; rules K1-K8 in `docs/checker-rules.md`): a host program with no AI and no
   network calls that shares no code with the simulator or the controllers (`tests/host/test_t12_independence.py`),
   and judges only the simulated plant's own records, never a controller's messages. These are checker-v8's files,
   put here by the swap commit (T-12b) and frozen as the tag `checker-v8` (on commit `013d2b5`, T-12c); the owner's
   verdict baseline for it is the commit `c24befd` (item 10). Their working label is explained under "Limits".
8. `./verify.sh --evidence-only`: checks the eight runs listed in `docs/verify-runs.txt` again on a Linux computer,
   without QNX: their records, the checker's verdicts (each cell against the run's checker-v8 record in
   `docs/verify-v8/`), the replays and the reports. The eight reports state checker-v6's verdicts; where checker-v8
   is stricter the cell is counted, never taken as equal. It then plants one change in a copy of a run, twice
   (`docs/verify-planted.txt`: one byte edited; one section cut short, as an interrupted capture), and the checker
   must refuse each copy with every rule INCONCLUSIVE: an edited or interrupted record can never be judged PASS.
   It needs the tag `checker-v8` (a full clone has it; without it, it exits 2). Run at the freeze, in this
   repository with that tag (`docs/evidence/T-12c/step4/a4-verify.txt`), it exited 0:
   8 of 8 runs `verdicts EQUAL  replay SAME`; the checker's verdicts PASS 87, FAIL 10, INCONCLUSIVE 30 (does not
   apply 217); checker-v8 stricter than the reports' checker-v6 verdicts on 30 of them; both planted copies refused,
   every rule INCONCLUSIVE. These are the recorded runs, in emulation, under the assumptions in each run's report;
   that run was on this computer only. Its limit: the eight runs are all in the committed form, so it does not
   exercise K6 on REJECT records or the timing gate (`docs/evidence/T-12b/step16.md` shows both on a fresh run).
9. QNX kernel traces of chosen rows, decoded with QNX's `traceprinter`; QNX System Profiler showed simd's markers in
   one of them beside the kernel's thread states (`docs/evidence/T-04d/system-profiler.md`).
10. An owner-approved verdict baseline (`tests/baseline/verdicts.json`) and a gate that fails when any verdict moves
    toward PASS (`host/baseline_gate.py`; `docs/WORKFLOW.md`, "Baseline gate").

Not built yet: `verify.sh`'s full mode, which would boot QEMU (it exits 2, `verify.sh` header), and the full README
(a later card).

## Limits
- **The host's clocks.** On 2026-12-13 this computer's `CLOCK_MONOTONIC` was found running about 4.9% faster than its
  hardware clock (`docs/evidence/T-12c/step1/clock.md`), and the QEMU guest takes its time from the host (how much a
  fast host clock changes a run's records was not measured: UNVERIFIED). Since then each fresh run checks the clocks
  before its build and after its run (`docs/evidence/T-12c/clock_check.py`). The committed QNX runs made before
  2026-12-13 had no such check: whether their boots had a steady clock is UNVERIFIED. The verdict baseline and the
  numbers in `docs/evidence/T-12c/numbers.md` come from the fresh lab run of 2026-12-13 (`lab-20261213T210439Z`), and
  the fresh matrix run of that day was compared with that baseline; each had `CLOCK=PASS` before and after
  (`docs/evidence/T-12c/step3/readout-f1.txt`, `docs/evidence/T-12c/step4/readout-f2.txt`).
- **The checker's working label.** The frozen checker's files and every record it writes carry the label they had
  during development: "checker-v8-pre" and "engineering output, not published (R187)". The frozen version is the tag
  `checker-v8`; the label was left because changing it would change frozen files.
- **K8 and the motor doubt.** After an F8 restart, a motor open by the controller's first process (the one F8 killed)
  does not raise the checker's doubt "another client was given the motor": the checker does not know that process was
  killed. K8 still gives no PASS on such a record (INCONCLUSIVE: the restarted controller must have a new process id),
  and it is a record the lab does not write (Codex round T-12b-r3, ruled in R419; `docs/evidence/T-12c/fix.md`,
  note 4).
- **The matrix comparison tool.** `host/matrix_compare.py` compares a matrix run's rules K1-K5 with the baseline's
  rows, not K6-K8; the fresh matrix run's 40 cells, K1-K8, were compared by a card script, all equal
  (`docs/evidence/T-12c/step4/compare-f2.txt`).

## Versions
| What | Version |
|---|---|
| QNX | QNX SDP 8.0 (8.0.5), QNX OS 8.0.0 kernel on the target (`uname -a` in every boot log) |
| Target | QEMU x86_64 (TCG emulation), QEMU 8.2.2 (Ubuntu's package `1:8.2.2+ds-0ubuntu1.18`, `locks/host-tools.lock`); KVM is not available on the development machine |
| Toolchain | `qcc -Vgcc_ntox86_64` (gcc 12.2.0 for QNX) |
| GNU make | the SDP's 4.4.1 (the owner's builds) or the system's 4.3 (`host/build_tools.py`, `make-id`) |
| Host | Linux (Ubuntu 24.04 under WSL2) |

Each run records all three QNX SDP version records, the QEMU and `qcc` versions, the exact commands and the SHA-256
of every binary in its `env.txt`, `commands.txt` and `deploy-manifest.txt`.

## Where QNX is
Everything below runs on QNX 8.0 inside QEMU, except three steps on the Linux host: building the image, decoding
traces with `make ktrace-decode`, and viewing one trace in System Profiler. Each row names the file and line.

| QNX feature | What the lab uses it for, in plain words | Where (file and line) | What shows it ran |
|---|---|---|---|
| Resource managers (`dispatch_create_channel()`, `resmgr_attach()`, `iofunc_open_default()`) | The simulated robot's devices are files that one QNX program, simd, serves. A controller opens and writes them as it would a real device driver's files | `target/sim/simd.c` 791, 398, 812, 824, 837, 847 | the lab runs' serial logs, e.g. `docs/evidence/T-04d/runs/lab-20261119T173829Z/serial.log` |
| `secpol_resmgr_attach()` | When QNX's security library is in the image, simd attaches the motor with this call, QNX's policy-aware form of `resmgr_attach()`. The lab's policy sets no permissions for that mount point, so here it attaches the motor as `resmgr_attach()` would; the refusal is the next row | `target/sim/simd.c` 153, 808-810; `target/secpol/lab-policy.txt` 482 (a comment) | the lab policy's generated record, `target/secpol/lab-policy.txt` 27-29 and 457-459 |
| `secpol_check_permission()` | When a program opens the motor for writing, simd asks QNX's security policy whether that program's security type may drive the motor. One that may not is refused ("operation not permitted"), and simd writes the refusal down. The same check guards `/dev/sim/ctl`, through which the runner sets faults | `target/sim/simd.c` 155, 202, 511; `target/secpol/lab-policy.txt` 112-114 (the controller may), 122-124 (the second program may not) | row C9, `TEST C9 PASS reference_F4_unapproved_refused` (that serial.log, line 87) |
| Security types and users at launch (`secpol_posix_spawnattr_settypeid()`, `posix_spawnattr_setcred()`) | The runner starts the controller as its own non-root user and under a restricted security type. Row I1 checks that its tries to write the lab's files, signal the lab's programs or open `/dev/sim/ctl` are refused | `target/runner/runner.c` 359, 368; `target/secpol/lab-policy.txt` 102; `Makefile` 149 | row I1 (that serial.log, line 95) |
| Who opened a device (`ConnectClientInfo()`) | simd asks the kernel which user and security type opened each device and records it, so the record of who held the motor comes from the kernel, not from the runner | `target/sim/simd.c` 188, 238 | the WRITER and CLIENT lines (`docs/trace-format.md`) |
| A fixed-priority channel, `SCHED_FIFO`, timer pulses (`timer_create()`, `timer_settime()`) | simd's channel keeps its own priority, simd runs at a fixed priority, and a QNX timer pulse wakes it for each 10 ms control cycle | `target/sim/simd.c` 69, 787, 782, 856-857, 605 | each run's `max_lateness_ns` (the SUMMARY line, `docs/trace-format.md`) |
| Signals to a process group (`kill()` with `SIGKILL`, `SIGSTOP`) | Faults F2 (crash) and F3 (freeze) are sent by simd to the controller's whole process group at the planned control cycle | `target/sim/simd.c` 587-588 | rows C4 and C5 (that serial.log, lines 75, 77) |
| Replies held back (`MsgReply()`, `MsgError()`) | The log device holds back its answer to each write for as many control cycles as the scenario says: slow storage (fault F5) | `target/sim/simd.c` 468, 480, 492, 889 | row C7 (that serial.log, line 83) |
| Close-on-exec scan (`ConnectServerInfo()`) | Before it starts the controller, the runner finds every file it has open and marks it close-on-exec, so the controller starts with only its input and output | `target/include/lab_fd.h` 57 | row I1 |
| The kernel trace (`tracelogger`, `TraceEvent()`, the instrumented kernel `procnto-smp-instr`) | For chosen rows the lab records QNX's own kernel trace around the run; simd adds a marker at each control cycle and at each fault | `target/tests/lab_test.c` 587, 627, 712; `target/sim/simd.c` 108 | the runs' `ktrace/` folders; the kernel's name: that serial.log, lines 29-31 |
| `traceprinter` | QNX's tool that turns a trace into text: on the target in T-01's trace image, and on the host with `make ktrace-decode` | `Makefile` 430-438, 751-754 | `docs/evidence/T-04d/` decodes |
| QNX System Profiler (Momentics IDE 8.0.3) | The owner opened one committed trace in QNX's own viewer; it showed simd's markers beside the kernel's thread states | an owner step, no code | `docs/evidence/T-04d/system-profiler.md`, "Result" |
| The image (`mkqnximage`, the policy compiled in with `--secpol=secure`) | The lab builds a bootable QNX 8.0 image with the SDP's `mkqnximage` and boots it in QEMU x86_64 with TCG (software emulation) | `Makefile` 120, 134-141, 156-157, 518; `locks/accel` | `uname -a` in every boot log (that serial.log, line 25) |

The feature checks of card T-01, each with its measured number, are `docs/evidence/T-01/features.md`. The device
rules are `docs/device-contract.md` (version 4); the world and its integer physics are `docs/scenario-format.md`; the
plant trace and replay are `docs/trace-format.md`. Card reports: `docs/evidence/<card>/report.md`.

## The simulated motor in one paragraph
`/dev/sim/motor` accepts one 12-byte command per write (velocity and a sequence number). Its rules allow only one
writer at a time. Since T-02 the lease counts control cycles: if no valid command is accepted for 10 control cycles
(nominally 100 ms), the commanded velocity becomes zero by itself, with no part played by the controller, and the
simulated robot brakes. T-01's standalone motor used a 100 ms wall-clock lease: in its tests, when the controller was
frozen (SIGSTOP) or killed (SIGKILL), the motor stopped, and in the recorded run 20 trials stopped between 100.5 and
104.2 ms after the last command, in emulation under the assumptions in `docs/evidence/T-01/features.md`.

## Build and run
Nothing in this repository installs anything. You need:
- Linux on x86_64 (the lab is built on Ubuntu 24.04 under WSL2).
- QNX SDP 8.0, installed and licensed (the lab's records say 8.0.5): `qcc`, its compiler, and `mkqnximage`, which
  builds the image, need the licence. The build uses the SDP's own GNU make 4.4.1 or the system's 4.3.
- QEMU, exactly the file pinned in `locks/host-tools.lock` (QEMU 8.2.2, Ubuntu's package `1:8.2.2+ds-0ubuntu1.18`).
  The target is QEMU x86_64 with TCG, software emulation (`locks/accel`); no hardware acceleration is used.
- git, exactly the file pinned there (`/usr/bin/git`, git 2.43.0). The build and `make lab` refuse any other git or
  QEMU, by its SHA-256, so on another computer they refuse until the lock names that computer's files (a change the
  lead approves, `locks/host-tools.lock` line 4). The last column below says which steps need the pinned files.
- python3 and gcc on the host; nodejs for `make hero-test`.

Three rules:
- Clone into a folder whose path has only letters, digits and `_ . / + -`; the build refuses any other.
- Run the commands in a plain terminal, from the repository's top folder. The build refuses a terminal that sets
  `GIT_*` variables (VS Code's does).
- Never run `make -p` here: make prints its whole database, your environment's values included, before the Makefile
  stops it.

The commands, in order. Steps 1 to 4 run in a terminal where the SDP is not loaded: the host tests build with a fake SDP
of their own, and with the real one loaded its make is first on PATH and their builds refuse it
(`docs/evidence/T-04f/a7-run1/`).

| # | Command | What it does | It ends with | Needs the pinned git or QEMU |
|---|---|---|---|---|
| 1 | `git clone <this repository> crashlab` then `cd crashlab` | A full clone, tags included (`verify.sh` needs them) | exit 0 | no: any git |
| 2 | `make host-test` | The host tests (Python and C; no QNX needed); about 11 minutes here | exit 0; each `host-test` line says `PASS (... tests, 0 skipped)` | git: yes, its test T20 fails unless `/usr/bin/git` is the pinned file (`tests/host/test_t01c_build_chain.py` 364-371); QEMU: no, its tests run stand-ins for QEMU, never QEMU |
| 3 | `make hero-test` | The demo page's script, under nodejs | `hero-test: PASS (... tests, 0 skipped)`, exit 0 | no: nodejs and python3 only (`Makefile` 812-817) |
| 4 | `./verify.sh --evidence-only` | Checks the eight committed runs of `docs/verify-runs.txt` again, without QNX: their records, the checker's verdicts, the replays and the reports. Needs about 390 MB of temporary space | its summary, exit 0 | no: it runs the git found on PATH (`verify.sh` 107; `host/src_stamp.py` 197-198) and no QEMU; the runs' QEMU is checked against the lock's text, not run |
| 5 | `. <your SDP folder>/qnxsdp-env.sh` | The SDP's own script: sets `QNX_HOST` and `QNX_TARGET`, puts the SDP's tools (its make included) first on PATH | it prints `QNX_HOST=`, `QNX_TARGET=` and `MAKEFLAGS=` lines; exit 0 | no |
| 6 | `make check-prereqs` | Prints where each tool is, its version, disk and memory. Changes nothing | exit 0 | no: it prints the version of the QEMU found on PATH, whatever its hash, and runs no git (`Makefile` 247-258) |
| 7 | `make lab` | Builds every lab program with `qcc`, builds the QNX image with the enforcing security policy, boots it in QEMU (no network, a throwaway copy of the disk, a 1200 s limit) and runs the 15 lab rows. The run's folder is `docs/evidence/<the card in locks/card>/runs/lab-<UTC time>/` | `qemu-run: COMPLETE (...)`, exit 0; the rows' results are the `TEST` lines in that folder's `serial.log`, ending with a `TESTS total=15 ...` line | yes, both: the build checks git's hash (`Makefile` 222-226) and the run script QEMU's (`host/qemu-run.sh` 152-154) |
| 8 | `make a6-check` | Checks the run just made: its records name each other (hashes, commands, versions) | its summary in `build/a6/a6.txt`, exit 0 | no file is run: it reads the records of step 7's run, made with them, and runs the git found on PATH (`host/a6_check.py` 377) |

Steps 2 to 4 and 6 have been run in this repository's sandbox, on this computer only: none was tried on another
computer. A run that does not finish cleanly is INCONCLUSIVE, never PASS, and `make lab` exits 2. `make help` lists
every other target. Each run records the SDP version, QEMU's and qcc's versions, the exact commands and the SHA-256 of
every binary in its `env.txt`, `commands.txt` and `deploy-manifest.txt`.

## Results words
Every result is PASS, FAIL, INCONCLUSIVE (evidence missing or incomplete) or NOT AVAILABLE (the feature could not be
tried in this image). A passing test shows the behaviour held in that run, under its assumptions; it doesn't prove
the behaviour holds in general.

## License
MIT, see `LICENSE`.
