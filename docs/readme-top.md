# Brakepoint: a crash-test lab for robot software, on QNX 8.0

**Before robot code goes near a real robot, run it here.** Brakepoint runs a robot's control program on QNX 8.0
against a simulated robot, then makes things go wrong: a person steps into its path, the program crashes or freezes,
a sensor goes quiet, the log device answers slowly, another program hogs the processor. A separate checker, with its
rules fixed before the test and no AI in it, reports what the simulated robot did: **PASS**, **FAIL**, or
**INCONCLUSIVE** when the evidence is incomplete.

{hero image: two replays of the same controller, stacked: normal log on top, slow log below}

**What it found.** We asked an AI coding agent to add logging to a robot's driving software. Both versions it wrote
passed the lab's collision and braking checks, but one of them wrote zero log lines: the system had refused a request,
and the program carried on without it. Only the lab's device records showed it.

**Same code, one slow device.** In a separate test, one controller ran twice. With the log answering normally it
stopped {0.12} m short of the person. With the log answering slowly it reached the person, still moving at {0.4} m/s.
The checker's verdict: FAIL, "braked {0.31} m too late". QNX's own kernel trace shows why: the control loop spent {90}
milliseconds {per cycle / in total} waiting on the slow log. In emulation, under the run's listed assumptions.

**Why it matters.** Robots are moving into places shared with people, and teams mostly test control code on the real
robot. The failures here come from the operating system's side (crashes, freezes, slow devices, busy processors), and
this lab lets a team find them in software first.

## Try it
- **Re-check the published verdicts on any Linux computer, no QNX needed:** `./verify.sh --evidence-only`. It re-checks
  every listed run's verdicts from the saved records; it does not re-run the robot. Change one byte of a record and the
  check refuses it.
- **Grade a run, for a team's CI:** `./brakepoint grade <run folder>` writes a JUnit file and a summary; exit 0 when
  every applying rule PASSes, 1 on any FAIL, 2 on INCONCLUSIVE, 3 when a record is tampered or broken.
  `./brakepoint diff <run A> <run B>` puts two versions' results and device facts side by side. {only if T-13a merges}
- **Run the lab itself:** QNX SDP 8.0, then `make lab` (see "Build and run").

## The report card, in plain words
{the plain table from report-card-plain-v0.md, filled from the fresh lab run after the freeze}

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
| F8 | the controller crashes and is restarted | **QNX's High Availability Manager** restarts it; in {4 of 4} runs it took the motor back before its stopping deadline, in emulation |

For each failure, **QNX's kernel trace** shows what the control loop was doing at that moment.

## How far to trust it
- The robot is a simplified simulated model, not a real robot; all timing is measured in emulation (QEMU, no hardware
  acceleration), under each run's listed assumptions. A PASS covers only the runs made.
- An interrupted recording can never be judged PASS: the checker refuses the whole run.
- The checker is frozen as the tag `checker-v8` at commit `{commit}`; the evidence bundle's sha256 is `{sha256}`.
- The baseline and the published numbers come from fresh runs made on a host clock checked steady before and after
  each run. A clock fault was found and fixed on 2026-12-13 (Ubuntu's own time service fighting Windows'); earlier
  committed runs were made without that check.
- `verify.sh`'s listed runs are in the older record form, so it does not exercise the refused-messages rule or the
  timing gate; the fresh-run report shows both. The eight older reports state the previous checker's verdicts; the
  new checker is stricter on {30} of their cells, and verify.sh counts them.
- An independent AI review (Codex) of the new checker found three cases where tampered or contradictory records could
  earn a PASS; all three were fixed before the freeze.
- No outside team has run the lab yet. Nothing here is a certification.

## What's next
The robot is the first machine the lab models. The same parts (QNX devices standing in for hardware, faults injected
through QNX, a separate checker that judges only the machine's motion) could be applied to other machines QNX runs,
such as vehicles and drones. Planned: a search for the worst fault combinations, a failure minimizer, controllers in
other languages, more robot profiles. {trim to what did not ship}
