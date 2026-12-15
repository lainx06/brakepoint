# Brakepoint · Follow a missed stop from motion to code

[Watch the demo](https://www.youtube.com/watch?v=YMGbSB5ZDnU) · [Open the replay](https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html#row=both&cycle=440) · [Run the checker](../README.md#try-it) · [QNX trace codelab](CODELAB.md)

A developer adds a diagnostic log to a warehouse robot. The braking calculation is unchanged. Could the robot still miss its stop?

## Watch the decision

[Start just before braking](https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html#row=both&cycle=440). Select **Both** if needed, slow playback to **0.25×**, then press **Play**. Watch the blue robot in each aisle. The person stands in the same place. The lower controller is still waiting for the log device when it needs to brake.

The replay shows recorded positions. The README animation aligns the runs at the relevant log write and slows the wait for readability. The replay uses each run's original cycle numbers. All times and motion here are **in emulation, under [these assumptions](evidence/T-12c/numbers.md)**.

| Run | Controller and device | What the checker found |
|---|---|---|
| [C6](evidence/T-12c/f1/verdicts/C6.md) | A deliberately blocking controller, normal reply | **PASS** on contact and braking. Stopped 0.12 m short. |
| [C7](evidence/T-12c/f1/verdicts/C7.md) | Same controller binary, slow reply | **FAIL** on both. Braked 0.09 m too late and reached the person at 0.40 m/s. |
| [C8](evidence/T-12c/f1/verdicts/C8.md) | Reference controller, same slow device as C7 | **PASS** on both. Stopped 0.12 m short. |

C6 and C7 isolate the device delay. C7 and C8 compare controller designs. The [reference controller](../target/controllers/reference.c#L155-L179) hands off the log entry to a worker. Its [bounded queue](controller-guide.md#the-log-and-why-diagnostic-logging-belongs-off-the-control-loop) can drop entries under load, so a developer should also check what reached the device.

## Follow C7 into QNX

The [guest boot log](evidence/T-12c/runs/lab-20261213T210439Z/serial.log#L25) identifies QNX OS 8.0.0. The [build record](evidence/T-12c/runs/lab-20261213T210439Z/env.txt) identifies QNX SDP 8.0.5 and software emulation. The controller, device servers and fault injection run in the guest. The independent checker runs on the host.

| Simulation cycle | Evidence |
|---|---|
| 506 | The [controller](../target/controllers/logblock.c#L161-L183) writes a decision to the log before sending its motor command. The write is 53 bytes. |
| 510 | The robot no longer has the required stopping distance. The [checker records the first violation](evidence/T-12c/f1/verdicts/C7.md#L61-L68). |
| 514 | The [log device](../target/sim/simd.c#L728-L742) replies. The [decoded kernel trace and simulator records](evidence/T-12c/f1/timeline/C7.check-console.txt#L15-L21) agree on the wait. |
| 515 | Recorded speed begins to fall. |
| 594 | [Contact](evidence/T-12c/f1/verdicts/C7.md#L9-L27). The motor was already receiving a zero-velocity command, but the simulated robot was still moving. |

In emulation, under the run's assumptions, the eight cycles span **80 ms of simulation time**. The [System Profiler notes](evidence/T-20/system-profiler-f1.md#the-number) explain why the manually selected interval in the screenshot and the kernel call duration differ from that figure.

[View the QNX System Profiler screenshot](evidence/T-20/profiler/profiler-f1-C7-selection.png)

**Why the console says PASS while the checker says FAIL.** The [lab test](evidence/T-12c/runs/lab-20261213T210439Z/serial.log#L90) expects the deliberately faulty controller to make contact. PASS means the lab reproduced that fault. The checker asks whether the robot avoided contact and stayed within its stopping distance. Both rules return FAIL.

## Reproduce the comparison on Linux

Use a full Git clone with history, Bash, system Python 3, Git and GCC. Run these from the repository root. No QNX installation is needed for saved runs.

```bash
run=docs/evidence/T-12c/runs/lab-20261213T210439Z
./brakepoint explain "$run" C7 K2
./brakepoint grade "$run" --rows C6,C7,C8
```

The explanation identifies how far beyond the braking point the robot went before slowing down. The grade command returns **exit 1** because C7 fails K1 and K2. The terminal prints the path to the summary, JUnit XML and individual reports. [See saved output for the broader suite](evidence/T-20/commands/grade-f1.txt).

For a separate check of eight archived runs, use `./verify.sh --evidence-only`. It compares the results to the checker-v8 baselines and checks replays and reports. [The saved verification output](evidence/T-12c/step4/a4-verify.txt) includes a one-byte edit and an interrupted copy. Both yielded INCONCLUSIVE on every affected check. An archive download or shallow clone lacks history the tools need.

## A different question for AI-written code

Did a logging change actually log anything? Two AI-written versions passed the collision and braking checks wherever those rules applied. In the [five recorded scenarios](evidence/T-20/commands/diff-ai.txt), the device accepted the following writes.

| Version | M1 | M2 | M3 | M4 | M5 |
|---|---:|---:|---:|---:|---:|
| A | 0 | 0 | 0 | 0 | 0 |
| B | 394 | 696 | 245 | 246 | 87 |

[Version A tried to use a pipe](evidence/T-04b/report.md#L26-L30). QNX policy refused that request and the controller never opened the log device. M1 has no applicable collision or braking rule. These counts measure accepted writes. They tell us nothing about the contents of the messages. The checker uses fixed rules without an AI model.

## Explore another failure mode

- **Motor access.** [C9](evidence/T-12c/f1/verdicts/C9.md#L53-L65) records 32 refused attempts by a second program. The [open handler](../target/sim/simd.c#L230-L255) checks permission before granting write access.
- **Missing timing evidence.** In a [separate overload test](evidence/T-12b/readout/readout-c2.txt#L35-L37), the simulator itself ran late. The checker returned INCONCLUSIVE for the contact and braking rules.
- **Recovery.** [The runner](../target/runner/runner.c#L1128-L1144) attaches the controller to QNX High Availability Manager for supervised restart tests. The [available restart measurements](evidence/T-12c/numbers.md#L83-L99) predate the current grading rule. No restart verdict is claimed here.

[Build a new QNX image](../README.md#build-and-run) · [Adapt a controller](controller-guide.md) · [Read the device contract](device-contract.md) · [Inspect the rules](checker-rules.md)
