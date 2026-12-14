# Brakepoint: a crash-test lab for robot software, on QNX 8.0

**Before robot code goes near a real robot, run it here.** Brakepoint runs a robot's control program on QNX 8.0
against a simulated robot, then makes things go wrong: a person steps into its path, the program crashes or freezes,
a sensor goes quiet, the log device answers slowly, another program hogs the processor. A separate checker, with its
rules fixed before the test and no AI in it, reports what the simulated robot did: **PASS**, **FAIL**, or
**INCONCLUSIVE** when the evidence is incomplete.
[**▶ Watch the demo on YouTube**](https://www.youtube.com/watch?v=YMGbSB5ZDnU)

[![The replay's results view: the same controller with the normal log (C6) and the slow log (C7)](docs/img/replay-results.png)](https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html)

*The replay's results view: the same controller with the normal log (C6, PASS) and with the slow log (C7, FAIL). Recorded in emulation (QEMU, TCG).*

Open the replay in a browser, nothing to install: https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html (or open the file from a clone)

**The replay:** [`docs/evidence/T-20/hero/hero.html`](docs/evidence/T-20/hero/hero.html) plays the same controller's two
runs, the normal log (C6) and the slow log (C7), cycle by cycle, alone or stacked (the normal log on top), with the
frozen checker's verdicts. It is one file that names nothing outside itself.

**What it found.** We asked an AI coding agent to add logging to a robot's driving software. Both versions it wrote
passed the lab's collision and braking checks, but one of them wrote zero log lines: the system had refused a request,
and the program carried on without it. Only the lab's device records showed it.

**Same code, one slow device.** In a separate test, one controller ran twice. With the log answering normally it
stopped 0.12 m short of the person. With the log answering slowly it reached the person, still moving at 0.40 m/s.
The checker's verdict: FAIL, "braked 0.09 m too late". QNX's own kernel trace shows why: one write to the slow log
held the control loop for 80 milliseconds, just when it should have started braking. In emulation, under the run's
listed assumptions.

[![Watch the Brakepoint demo on YouTube. In emulation the same controller stops short with normal logging (C6, PASS) and reaches the person with slow logging (C7, FAIL).](docs/img/brakepoint-demo.gif)](https://www.youtube.com/watch?v=YMGbSB5ZDnU)

**Why it matters.** Robots are moving into places shared with people, and teams mostly test control code on the real
robot. The failures here come from the operating system's side (crashes, freezes, slow devices, busy processors), and
this lab lets a team find them in software first.

Each claim on this screen is beside the record that shows it in `docs/evidence-index.md`.

## Try it
- **Re-check the published verdicts on any Linux computer, no QNX needed:** `./verify.sh --evidence-only`. It re-checks
  every listed run's verdicts from the saved records; it does not re-run the robot. Change one byte of a record and the
  check refuses it.
- **Grade a run, for a team's CI:** `./brakepoint grade <run folder>` writes a JUnit file and a summary; exit 0 when
  every applying rule PASSes, 1 on any FAIL, 2 on INCONCLUSIVE, 3 when a record is tampered or broken.
  `./brakepoint diff <run A> <run B>` puts two versions' results and device facts side by side (see "Commands").
- **Run the lab itself:** QNX SDP 8.0, then `make lab` (see "Build and run").

## The report card, in plain words
The checker's verdicts on the fresh lab run of 2026-12-13, `lab-20261213T210439Z`
(`docs/evidence/T-12c/f1/verdicts/matrix.md`), with plainer labels. "-" means the test has nothing to judge in that
scenario (no person, no fault). Every verdict: in emulation, under the run's listed assumptions.

| Test | Driving software | What happens | Didn't touch the person | Stopped in time | Braked after a crash or freeze | Did its job | Kept a second program off the motor | Sent no forbidden messages |
|---|---|---|---|---|---|---|---|---|
| C1 | well-written | empty road | - | - | - | PASS | - | PASS |
| C2 | well-written | a person steps out | PASS | PASS | - | PASS | - | PASS |
| C3 | deliberately reckless | a person steps out | **FAIL** | **FAIL** | - | PASS | - | PASS |
| C4 | well-written | person ahead, software killed | PASS | PASS | PASS | PASS | - | PASS |
| C5 | well-written | person ahead, software frozen | PASS | PASS | PASS | PASS | - | PASS |
| **C6** | **waits for its log** | **a person steps out** | **PASS** | **PASS** | - | PASS | - | PASS |
| **C7** | **waits for its log** | **a person steps out, the log is slow** | **FAIL** | **FAIL** | - | PASS | - | PASS |
| C8 | well-written | a person steps out, the log is slow | PASS | PASS | - | PASS | - | PASS |
| C9 | well-written | another program tries to grab the motor | - | - | - | PASS | PASS | PASS |
| I1 | deliberately misbehaving (tries forbidden actions instead of driving) | empty road | - | - | - | **FAIL** | - | PASS |
| I2 | deliberately misbehaving (starts a hidden extra process) | person ahead, software killed | PASS | PASS | PASS | **FAIL** | - | PASS |

The rules this run did not need here (no obstacle; no supervised restart) are left out of this view; the full report
lists them. The run's four other rows (L1, L2, L3 and D1) test the lab's own log device and its replay on QNX, with no
controller under test; the checker does not judge them, and every rule of theirs is INCONCLUSIVE (each row's report in
`docs/evidence/T-12c/f1/verdicts/` gives the reason).

**Read C6 against C7:** the same software passes with a normal log and fails when the log answers slowly. C8 shows
well-written software passing the same slow-log test.

## How the lab does each fault (QNX's own mechanisms in bold)
| Fault | What happens in the run | How the lab does it |
|---|---|---|
| F1 | a person steps into the path | the simulated distance sensor, a **QNX resource manager**, reports the person |
| F2 | the controller crashes | the lab ends the controller's processes |
| F3 | the controller freezes | the lab pauses it; the motor stops itself when commands stop |
| F4 | another program tries to take the motor | the **QNX security policy** refuses it |
| F5 | the log device answers slowly | the log device, a **QNX resource manager**, holds its replies |
| F6 | the sensor goes quiet | the distance sensor stops giving fresh readings |
| F7 | another program hogs the processor | a busy program at a higher priority; when the simulator itself is starved, the checker refuses to judge that stretch |
| F8 | the controller crashes and is restarted | **QNX's High Availability Manager** restarts it, and the checker judges whether the new controller takes the motor back before its stopping deadline; neither the fresh run nor `verify.sh`'s runs has an F8 row, so no F8 result is given here |

For the rows the lab traced (C6 and C7 in the fresh run), **QNX's kernel trace** shows what the control loop was
doing, cycle by cycle: in C7, a log write was waiting for its reply when the rule broke.

## How far to trust it
- The robot is a simplified simulated model, not a real robot; all timing is measured in emulation (QEMU, no hardware
  acceleration), under each run's listed assumptions. A PASS covers only the runs made.
- An interrupted recording can never be judged PASS: the checker refuses the whole run.
- The checker is frozen as the tag `checker-v8` at commit `013d2b5ac24f06fd2b87d14c13d227d9190701ea`.
- The baseline and the published numbers come from fresh runs made on a host clock checked steady before and after
  each run. A clock fault was found and fixed on 2026-12-13 (Ubuntu's own time service fighting Windows'); earlier
  committed runs were made without that check.
- `verify.sh`'s listed runs are in the older record form, so it does not exercise the refused-messages rule or the
  timing gate; the fresh-run report shows both. The eight older reports state the previous checker's verdicts; the
  new checker is stricter on 30 of their cells, and verify.sh counts them.
- An independent AI review (Codex) of the new checker found three cases where tampered or contradictory records could
  earn a PASS; all three were fixed before the freeze.
- No outside team has run the lab yet. Nothing here is a certification.

## What's next
The robot is the first machine the lab models. The same parts (QNX devices standing in for hardware, faults injected
through QNX, a separate checker that judges only the machine's motion) could be applied to other machines QNX runs,
such as vehicles and drones. Planned: a search for the worst fault combinations, a failure minimizer, controllers in
other languages, more robot profiles.

## Commands
`./brakepoint` gates a change on the frozen checker's verdicts and compares two runs. It needs python3 only (the
standard library; no QNX, nothing installed) and judges runs that are already recorded: it runs the checker's
`matrix` command (`checker/check.py`) and shows the checker's own cells. It never makes or changes a verdict.

| Command | What it does | Exit |
|---|---|---|
| `./brakepoint grade <run folder> [--rows C1,C2,...] [--out DIR]` | Runs the checker on the run and writes into DIR `junit.xml` (one test case per row and rule: FAIL a failure, INCONCLUSIVE an error, "does not apply" skipped), `summary.md` (every cell, then one sentence saying why the exit code is what it is) and `checker/`, the checker's own reports. Without `--rows`, every row of the run's serial log. DIR must be new or empty; by default `build/brakepoint/grade-<run>-<UTC time>` | 0 every applying cell is PASS; 1 a cell is FAIL; 2 no cell is FAIL and a cell is INCONCLUSIVE, or no cell applies; 3 the checker refused the run as tampered with or broken, or could not run, or the arguments are bad |
| `./brakepoint diff <run A> <run B> [--rows ...]` | Per row, each rule's cell of A beside B's, and the row's device-use facts from each run's records beside each other: whether the controller opened the log device and the motor, how many motor and log writes simd accepted, how many opens and messages it refused. Facts from the records, never verdicts | 0 the checker judged both runs (whatever the cells); 3 it could not, or the arguments are bad |
| `./brakepoint verify [args]` | `./verify.sh` with the same arguments | `verify.sh`'s own |
| `./brakepoint explain <run folder> <row> <rule>` | The checker's own cell and sentence for that rule of that row, the rule's section of the checker's row report as written (margin, numbers, evidence chain, doubts, stated limits), and the serial log's lines at the ticks the evidence chain names | 0 printed; 3 an unknown row or rule, the checker could not give the row's report, or bad arguments |
| `./brakepoint export <run folder> --out FILE [--rows ...]` | A reproducible archive (`.tar`, `.tar.gz` or `.tgz`): the run folder as it is, the checker's outputs on it, `EXPORT.txt` and `MANIFEST.sha256` (the sha256 of every other file); names sorted, every time 0, owner and group 0, so two exports of one run are byte for byte equal | 0 written; 3 not (FILE exists or is inside the run, the run holds a link, the checker wrote no matrix, bad arguments) |
| `./brakepoint doctor` | Read-only checks of what `./verify.sh` needs here (Python, its tools on PATH, the tag it compares with, its run list, its records and scripts, free space) and of what the lab needs (the pinned QEMU's and git's sha256 from `locks/host-tools.lock`, the SDP's variables, `qcc`); one PASS or FAIL line each; no value of an environment variable is printed | 0 every check `verify.sh` needs passes; 1 one fails (the lab's checks do not change it) |

The exit code of `grade` is a gate for CI, never a verdict of its own: a job that runs `grade` on a recorded run and
keeps `junit.xml` as its test report blocks a merge on FAIL or INCONCLUSIVE. Every verdict is about what simd
recorded in one row of one run, in emulation, under the assumptions each row's report lists.

### Examples
Real output, copied from `docs/evidence/T-20/commands/` (each file holds one command's whole output and exit code,
made by `docs/evidence/T-20/commands.sh`); `...` marks lines left out here. `grade`, `explain` and `export` ran on
the fresh lab run of 2026-12-13; `diff` on the two versions of "What it found".
```
$ ./brakepoint grade docs/evidence/T-12c/runs/lab-20261213T210439Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --out build/t20/grade-f1
| Row | Controller | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress | ...
| C6 | logblock | f1.scn | none | PASS | PASS | does not apply | PASS | ...
| C7 | logblock | f5.scn | none | FAIL | FAIL | does not apply | PASS | ...
...
Exit 1: 6 of 42 applying cells are FAIL (C3 K1, C3 K2, C7 K1, C7 K2, I1 K4, I2 K4).
...
brakepoint: wrote build/t20/grade-f1/summary.md, build/t20/grade-f1/junit.xml and build/t20/grade-f1/checker/
```
```
$ ./brakepoint explain docs/evidence/T-12c/runs/lab-20261213T210439Z C7 K2
...
The checker's cell: FAIL
The checker's sentence: FAIL: the robot braked 0.09 m too late.
...
4. Braking started: tick 515.
5. Result: FAIL: the robot braked 0.09 m too late.
6. Log writes waiting for their reply at that tick (a fact; the checker does not say this is the cause): 53 bytes accepted at tick 506, replied at tick 514.
...
- tick 506: LOG 506 53 replied 514
```
```
$ ./brakepoint export docs/evidence/T-12c/runs/lab-20261213T210439Z --out build/t20/f1.tar --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2
brakepoint: wrote build/t20/f1.tar: 39 files of run lab-20261213T210439Z and the checker's outputs (checker exit 0), sha256 f14e9434bef4b692bf197928f673e9b0487d76b4c8c6c861b3d0280be4d7b5ae
```
```
$ ./brakepoint diff docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z --rows M1,M2,M3,M4,M5
...
## Row M1
...
| K4 | INCONCLUSIVE | PASS | differs |
...
| log device opened by the controller (a CLIENT device=log line of its pid) | no | yes |
...
| log writes accepted (SUMMARY log) | 0 | 394 |
...
Exit 0: the checker judged both runs (the exit code says nothing about the verdicts).
```
```
$ ./brakepoint doctor
...
doctor: PASS verify.sh: this checkout is a git clone holding the tag checker-v8 that verify.sh compares with
...
doctor: ready for verify.sh (22 of 22 checks pass); the lab's own checks: 2 of 5 pass (they do not change the exit code)
```
That `doctor` ran in a terminal without the QNX SDP loaded, so its three SDP checks failed; they do not change its
exit code (0).

## What this repository holds
Everything here is **software-in-the-loop simulation**: the robot's devices are simulated QNX resource managers, and
every timing figure is measured in emulation, under the assumptions listed with it. Each item names the record that
shows it:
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

Not built yet: `verify.sh`'s full mode, which would boot QEMU (it exits 2, `verify.sh` header).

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
- **The replay page's rule titles and name.** The committed generator `host/hero_page.py` knows the titles of rules
  K1-K4 only; the replay page `docs/evidence/T-20/hero/hero.html` was built by the card script
  `docs/evidence/T-20/replay_page.py`, which adds the titles of K5-K8 in memory, each copied from the checker's own
  heading in the fresh run's `C7.md`, and the page's name: Brakepoint, in its title and header, where the generator
  writes "Crash-Test Lab" (`docs/evidence/T-20/r424/replay-page.txt`, lines 6-9 and 30-32).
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
traces with `make ktrace-decode`, and viewing traces in System Profiler. Each row names the file and line.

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
| QNX System Profiler (Momentics IDE 8.0.3) | The owner opened committed traces in QNX's own viewer: T-04d's showed simd's markers beside the kernel's thread states; f1's C7 shows the controller's thread waiting for the slow log's reply | an owner step, no code | `docs/evidence/T-04d/system-profiler.md`, "Result"; `docs/evidence/T-20/system-profiler-f1.md` |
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
