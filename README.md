# Brakepoint · Crash-test robot code on QNX 8.0

**Before robot code goes near a real robot, run it here.** Brakepoint runs a robot's control program on QNX 8.0
against a simulated robot. It injects faults, then checks whether the robot stopped in time.<br><br>
[**▶ Watch on YouTube**](https://www.youtube.com/watch?v=YMGbSB5ZDnU) · [**Open the replay**](https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html) · [**Judge’s guide**](docs/JUDGES.md) · [**Try it locally**](#try-it)<br><br>
<a href="https://www.youtube.com/watch?v=YMGbSB5ZDnU"><img src="docs/img/brakepoint-demo.gif" alt="Watch Brakepoint on YouTube. In emulation, the same controller stops short with a normal log (C6, PASS) and reaches the person with a slow log (C7, FAIL)."></a>
<details>
<summary>Inspect the replay dashboard and QNX kernel trace</summary>

[![The replay's results view: the same controller with the normal log (C6) and the slow log (C7)](docs/img/replay-results.png)](https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html)

*The replay's results view: the same controller with the normal log (C6, PASS) and with the slow log (C7, FAIL). Recorded in emulation (QEMU, TCG).*

Open the replay in a browser, nothing to install: https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html (or open the file from a clone)

**The replay:** [`docs/evidence/T-20/hero/hero.html`](docs/evidence/T-20/hero/hero.html) plays the same controller's two
runs, the normal log (C6) and the slow log (C7), cycle by cycle, alone or stacked (the normal log on top), with the
frozen checker's verdicts. It is one file that names nothing outside itself.

</details>

## Can a log write change where a robot stops?

Imagine reviewing a change that adds logging to a warehouse robot. The braking calculation stays the same.
But what if the controller waits for the log device before it sends the motor command?

In C6 and C7, one controller ran twice. Only the log device's delay changed. C8 tests a different controller with the same slow log as C7.

| Run | Where the log write happens | What the simulated robot did | Collision and braking checks |
|---|---|---|---|
| [C6](docs/evidence/T-12c/f1/verdicts/C6.md) · Normal log | Inside the control loop | It stopped 0.12 m short of the person. | **PASS** |
| [C7](docs/evidence/T-12c/f1/verdicts/C7.md) · Slow log | Inside the control loop | This time it reached the person, still moving at 0.40 m/s. | **FAIL** |
| [C8](docs/evidence/T-12c/f1/verdicts/C8.md) · Slow log | A separate thread | It stopped with the same gap as C6. | **PASS** |

**What changed in C7?** The checker reported **FAIL, "braked 0.09 m too late"**.
The [QNX kernel trace](docs/evidence/T-20/system-profiler-f1.md) shows that one write to the slow log held the control loop for 80 milliseconds, just when it should have started braking.
*In emulation, under the run's listed assumptions.* [Measurements and assumptions](docs/evidence/T-12c/numbers.md)

**What can a developer change?** Compare the [deliberately blocking controller](target/controllers/logblock.c)
with the [reference controller](target/controllers/reference.c). The reference queues the log entry so the motor
command can go out while another thread handles storage. A full queue can drop entries, which the controller counts.

## What the lab checks

Brakepoint injects faults while the controller runs on QNX. For example, a person steps into its path,
the program crashes or freezes, a sensor goes quiet, the log device answers slowly, or another program hogs the processor.
A separate checker, with its rules fixed before the test and no AI in it, reads the simulator's records.
Each applicable rule gets **PASS**, **FAIL**, or **INCONCLUSIVE** when the evidence is incomplete.

**Why QNX?** [QNX resource managers](target/sim/simd.c) serve the simulated motor, distance sensor and log.
A delayed reply makes a real controller thread wait. The [kernel trace](docs/evidence/T-12c/f1/timeline/C7.check-console.txt)
shows the wait, and the [motion record](docs/evidence/T-12c/f1/verdicts/C7.md) shows when the robot braked.
[Explore the QNX implementation](#where-qnx-is) or [see each fault](#how-the-lab-does-each-fault).

### Did the AI-written change actually log anything?

We asked an AI coding agent to add logging to a robot's driving software. Both versions it wrote
passed the lab's collision and braking checks, but one of them wrote zero log lines. In that version,
the system had refused a request, and the program carried on without it. Only the lab's device records showed it.

[Compare the accepted writes](docs/evidence/T-20/commands/diff-ai.txt) across the five scenarios.
The first version never opened the log device. The second opened it in every scenario.
[See the comparison table](docs/JUDGES.md#a-different-question-for-ai-written-code).
The [experiment report](docs/evidence/T-04b/report.md) explains the refused request and discloses the excluded attempt.

## Try it

**In a browser** · [Explore the replay](https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html) or [walk through the evidence](docs/JUDGES.md).
No installation is needed.

**On Linux without QNX** · Start with a full clone. The checker uses Git history to interpret older recordings.
Use the system Python, Bash, Git and GCC. These commands grade saved records.

```
git clone https://github.com/lainx06/brakepoint.git
cd brakepoint
run=docs/evidence/T-12c/runs/lab-20261213T210439Z
./brakepoint explain "$run" C7 K2
./brakepoint grade "$run" --rows C6,C7,C8
```

The explanation identifies the late braking in C7. **The nonzero exit from `grade` is expected.** C7 deliberately reproduces late braking and contact.
A lab console PASS means the scenario ran as expected. The independent checker judges how the robot moved.

- **Recheck the eight archived runs** with `./verify.sh --evidence-only`. It re-checks every listed run's verdicts from the saved records
  against the [checker-v8 baselines](docs/verify-v8/). This is a separate set from the example above.
  The [recorded integrity test](docs/evidence/T-12c/step4/a4-verify.txt) used a copy of a run. *Change one byte of a record and the check refuses it.*
- **Use a build pipeline.** `./brakepoint grade <run folder>` writes a JUnit file and a summary. It returns exit 0 when
  every applying rule PASSes, 1 on any FAIL, 2 on INCONCLUSIVE, 3 when a record is tampered or broken.
  `./brakepoint diff <run A> <run B>` puts two versions' results and device facts side by side. [Command reference](#commands).
- **Run a new simulation.** QNX SDP 8.0, then `make lab` with the [pinned build tools](#build-and-run).
  To adapt a controller, start with the [device contract](docs/device-contract.md) and [controller guide](docs/controller-guide.md).

[Evidence index](docs/evidence-index.md) · [Checker rules](docs/checker-rules.md) · [Scope and limits](#how-far-to-trust-it) · [MIT license](LICENSE)

## The report card, in plain words

C7 can reach its progress target and still hit the person. Each column asks a different question.
The progress check covers speed and position. The collision and stopping checks cover the encounter.

<details>
<summary>Compare the controller scenarios and their rule-by-rule results</summary>

The checker's verdicts on the fresh lab run of 2026-12-13, `lab-20261213T210439Z`
(`docs/evidence/T-12c/f1/verdicts/matrix.md`), with plainer labels. "-" means the test has nothing to judge in that
scenario (no person, no fault). Every verdict: in emulation, under the run's listed assumptions.

| Test | Driving software | What happens | Didn't touch the person | Stopped in time | Braked after a crash or freeze | Met progress target | Kept a second program off the motor | No messages rejected for size or content |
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

</details>

## How the lab does each fault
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

**Each verdict covers one rule in one recorded scenario.** The simulator can also miss a deadline under load.
In the [overload example](docs/evidence/T-12b/readout/readout-c2.txt), the checker returned INCONCLUSIVE for the affected motion checks.

<details>
<summary>Clock checks, prior recordings and checker independence</summary>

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

</details>

## What's next

Repeat the slow-log comparison on a hardware target, then test a controller from another team against
the same device contract. The comparison would show which observations carry over from emulation.

## Commands
`./brakepoint` gates a change on the frozen checker's verdicts and compares two runs. The CLI uses the Python standard library. The run checks also use Git and GCC to replay saved records. The CLI runs the checker's
`matrix` command (`checker/check.py`) and shows the checker's own cells. It never makes or changes a verdict.

<details>
<summary>Command options, exit codes and recorded examples</summary>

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

</details>

## What this repository holds

<details>
<summary>Repository map, saved runs, checker versions and verification records</summary>

Everything here is **software-in-the-loop simulation**: the robot's devices are simulated QNX resource managers, and
every timing figure is measured in emulation, under the assumptions listed with it. Each item names the record that
shows it:
1. A QNX 8.0 image that boots in QEMU (x86_64, software emulation) and runs the lab's programs (card T-01,
   `docs/evidence/T-01/report.md`).
2. [`simd`](target/sim/simd.c) advances the simulated world in fixed control cycles of 10 ms of simulated time and serves the motor, lidar, log and fault-control devices. [Device contract v5](docs/device-contract.md) also specifies the scan device for two-dimensional scenarios. The [trace format](docs/trace-format.md) describes the recorded motion.
3. The [runner](target/runner/runner.c) starts the controller under a restricted QNX security type and a separate non-root user. It configures the scenario and coordinates fault injection. See [isolation](docs/isolation.md).
4. The lab's controllers: `reference`, and two deliberate mutations of it, `buggy-fast` (brakes too late) and
   `logblock` (writes its log inside the control loop) (`docs/controller-guide.md`); `plain`, the reference without its
   logging, the starting point given to an AI coding agent (`target/controllers/plain.c` 3-5); and three test programs
   for the lab's own boundaries, `boundary_probe`, `forking_controller` and `unapproved_client` (`docs/isolation.md`).
5. The lab suite (`make lab`), 15 rows (`target/tests/lab_test.c` 1378-1392). Each row names the plant facts the lab
   expects for it, and in two rows a deliberately mutated controller is expected to reach the person (C3, `buggy-fast`;
   C7, `logblock` with the slow log). In the November lab run cited below each row's plant facts were the ones the lab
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

</details>

## Limits

<details>
<summary>Clock checks, checker labels, restart coverage and replay limitations</summary>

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

</details>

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
The controller and simulated devices run in the QNX 8.0 guest. The host builds the image, grades recorded runs and decodes traces. [Follow C7 from the write to the missed stop](docs/JUDGES.md#follow-c7-into-qnx).

| QNX feature | What to look for | Source and evidence |
|---|---|---|
| Resource managers | `simd` exposes devices as files. The controller uses ordinary reads and writes. | [Device registration](target/sim/simd.c#L1171-L1249) · [Device contract](docs/device-contract.md) |
| Message passing | A slow log holds the reply to a write. The controller waits until `MsgReply()` completes the request. | [Write handler](target/sim/simd.c#L655-L696) · [Deferred replies](target/sim/simd.c#L728-L742) · [C7 trace](docs/evidence/T-12c/f1/timeline/C7.check-console.txt#L15-L21) |
| Fixed-priority scheduling | The simulator uses `SCHED_FIFO` and a fixed-priority channel. A timer pulse wakes it for each 10 ms control cycle. | [Priority and channel](target/sim/simd.c#L1160-L1174) · [Pulse timer](target/sim/simd.c#L1250-L1266) |
| Security policy | The motor's open handler calls `secpol_check_permission()` through a function pointer. In C9 a second process tried 32 times and QNX policy refused all 32. | [Policy](target/secpol/lab-policy.txt#L102-L125) · [Open handler](target/sim/simd.c#L230-L255) · [C9](docs/evidence/T-12c/f1/verdicts/C9.md#L53-L65) |
| Process identity | The runner sets credentials and a security type. The simulator uses `ConnectClientInfo()` to identify the client. | [Launch](target/runner/runner.c#L405-L432) · [Client identity](target/sim/simd.c#L272-L286) · [Descriptor scan](target/include/lab_fd.h#L52-L66) |
| Process signals | The simulator sends `SIGKILL` or `SIGSTOP` to the controller's process group. | [Fault injection](target/sim/simd.c#L824-L838) · [Crash](docs/evidence/T-12c/f1/verdicts/C4.md) · [Freeze](docs/evidence/T-12c/f1/verdicts/C5.md) |
| High Availability Manager | For supervised restarts the runner invokes `ham_setup` to register the controller. These measurements predate K8. | [Attach](target/runner/runner.c#L1128-L1144) · [Restart scope](docs/evidence/T-12c/numbers.md#L83-L99) |
| Kernel tracing | `tracelogger` captures thread states. The simulator inserts cycle markers with `TraceEvent()`. | [Capture](target/tests/lab_test.c#L584-L629) · [Markers](target/sim/simd.c#L145-L153) · [Host decoding](Makefile#L769-L816) |
| QNX System Profiler (Momentics IDE 8.0.3) | [Open the C7 screenshot](docs/evidence/T-20/profiler/profiler-f1-C7-selection.png). The control thread waits for the log reply. | `docs/evidence/T-04d/system-profiler.md`, "Result"; `docs/evidence/T-20/system-profiler-f1.md` |
| Image build | `mkqnximage` builds the guest with the policy compiled in using `--secpol=secure`. QEMU x86_64 uses software emulation. | [Settings](Makefile#L120-L149) · [Image command](Makefile#L548) · [Guest identification](docs/evidence/T-12c/runs/lab-20261213T210439Z/serial.log#L25) |

## The simulated motor

<details>
<summary>How the motor responds when commands stop</summary>

`/dev/sim/motor` accepts one 12-byte command per write (velocity and a sequence number). Its rules allow only one
writer at a time. Since T-02 the lease counts control cycles: if no valid command is accepted for 10 control cycles
(nominally 100 ms), the commanded velocity becomes zero by itself, with no part played by the controller, and the
simulated robot brakes. T-01's standalone motor used a 100 ms wall-clock lease: in its tests, when the controller was
frozen (SIGSTOP) or killed (SIGKILL), the motor stopped, and in the recorded run 20 trials stopped between 100.5 and
104.2 ms after the last command, in emulation under the assumptions in `docs/evidence/T-01/features.md`.

</details>

## Build and run

**For saved results**, follow [Try it](#try-it). You can skip the QNX build tools and the host test suite.
**For a new QNX run**, the following steps describe the development setup. The full lab checks exact host binary hashes. Read the [lock file](locks/host-tools.lock) before starting.

A new run requires the following tools.
- Linux on x86_64 (the lab is built on Ubuntu 24.04 under WSL2).
- QNX SDP 8.0, installed and licensed (the lab's records say 8.0.5): `qcc`, its compiler, and `mkqnximage`, which
  builds the image, need the licence. The build uses the SDP's own GNU make 4.4.1 or the system's 4.3.
- QEMU, exactly the file pinned in `locks/host-tools.lock` (QEMU 8.2.2, Ubuntu's package `1:8.2.2+ds-0ubuntu1.18`).
  The target is QEMU x86_64 with TCG, software emulation (`locks/accel`); no hardware acceleration is used.
- git, exactly the file pinned there (`/usr/bin/git`, git 2.43.0). The build and `make lab` refuse any other git or
  QEMU, by its SHA-256, so on another computer they refuse until the lock names that computer's files (a change the
  lead approves, `locks/host-tools.lock` line 4). The last column below says which steps need the pinned files.
- python3 and gcc on the host; nodejs for `make hero-test`.

Before you build, check the following.
- Clone into a folder whose path has only letters, digits and `_ . / + -`; the build refuses any other.
- Run the commands in a plain terminal, from the repository's top folder. The build refuses a terminal that sets
  `GIT_*` variables (VS Code's does).
- Never run `make -p` here: make prints its whole database, your environment's values included, before the Makefile
  stops it.

Run the commands in order. Steps 1 to 4 run in a terminal where the SDP is not loaded: the host tests build with a fake SDP
of their own, and with the real one loaded its make is first on PATH and their builds refuse it
(`docs/evidence/T-04f/a7-run1/`).

| # | Command | What it does | It ends with | Needs the pinned git or QEMU |
|---|---|---|---|---|
| 1 | `git clone https://github.com/lainx06/brakepoint.git crashlab` then `cd crashlab` | A full clone, tags included (`verify.sh` needs them) | exit 0 | no: any git |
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

The checker returns **PASS**, **FAIL** or **INCONCLUSIVE** for each applicable rule.
A dash marks a rule that does not apply. Older feature inventories use `NOT AVAILABLE` to mark a feature that could not be tried in an image. That label describes test coverage.
A PASS applies only to the recorded row, rule and assumptions.

## License
[MIT](LICENSE).
