# Evidence index: what the README's first screen and the video's voice lines claim, and the record that shows it

T-20 item 3. Each row puts a claim (the README's words in quotes, or a voice line of `docs/voice-lines.md` by its
number and a short form) beside a committed file, the line, and that line's text as written there. The check
`python3 -I -B docs/evidence/T-20/claims_check.py` reads every row: the file is tracked, the text is on the cited
line, and the quoted claim is in the README or the voice line is in `docs/voice-lines.md`; it also checks each number
of the README's new sections against its record (A1). A `\|` in a cell is a `|` of the record's line.

Every tick, time, distance and speed here is **in emulation, under the assumptions each run lists** (QEMU, TCG, no
hardware acceleration; for the fresh run, the list at the end of each row's report, e.g.
`docs/evidence/T-12c/f1/verdicts/C7.md` lines 175-211). The fresh lab run is `lab-20261213T210439Z`, judged by the
checker frozen as the tag `checker-v8`; its records are in `docs/evidence/T-12c/`. A row shows that the record says
what the claim says, in that run; it says nothing about any other run or about a real robot.

## The README's first screen
Every tick, time, distance and speed in these rows is in emulation, under the listed assumptions of the run it
comes from.

| Claim | Record (file:line) | The record's text |
|---|---|---|
| "Brakepoint runs a robot's control program on QNX 8.0 against a simulated robot" | `docs/evidence/T-12c/runs/lab-20261213T210439Z/serial.log:25` | `uname -a: QNX noname 8.0.0` |
| "Brakepoint runs a robot's control program on QNX 8.0 against a simulated robot" | `docs/device-contract.md:3` | `` All four devices are QNX resource managers owned by one process, `simd` `` |
| "a person steps into its path" | `docs/evidence/T-12c/f1/verdicts/C2.md:11` | `PASS: the robot never touched the person. This rule held in this run.` |
| "the program crashes or freezes" | `docs/evidence/T-12c/f1/verdicts/C4.md:59` | `PASS: after the controller was killed (F2) at tick 250, the robot was at a standstill from tick 350` |
| "the program crashes or freezes" | `docs/evidence/T-12c/f1/verdicts/C5.md:59` | `PASS: after the controller was frozen (F3) at tick 250, the robot was at a standstill from tick 358` |
| "a sensor goes quiet" | `docs/evidence/T-07/report.md:29` | `` A4 PASS: `readout.txt`, 5 F6 sections: replay `SAME` (host C core), FAULT lines `PASS` `` |
| "the log device answers slowly" | `target/tests/fixtures/f5.scn:10` | `log_latency_ticks=8` |
| "another program hogs the processor" | `docs/evidence/T-12b/readout/readout-c2.txt:35` | `the plant ran late: cycle 201 was 1498.929 ms after its deadline (limit 5 ms), in emulation` |
| "A separate checker, with its rules fixed before the test and no AI in it" | `checker/check.py:25` | `output; it contains no AI and makes no network call (R53, R54a, R100).` |
| "A separate checker, with its rules fixed before the test and no AI in it" | `docs/evidence/T-12c/numbers.md:6` | `` built from `013d2b5` (R415's fix commit), judged by checker-v8 as it is at that commit. `` |
| "A separate checker, with its rules fixed before the test and no AI in it" | `tests/host/test_t12_independence.py:2` | `(checker/) shares no code with the simulator or the controllers.` |
| "or **INCONCLUSIVE** when the evidence is incomplete" | `docs/evidence/T-12c/f1/verdicts/L1.md:9` | `INCONCLUSIVE: the run has no section runner.L1. Missing or incomplete evidence is never PASS.` |
| "plays the same controller's two runs, the normal log (C6) and the slow log (C7)" | `docs/evidence/T-20/r424/page-check.txt:39` | `PASS DATA rows ['C6', 'C7'] (R424 item 1: ['C6', 'C7'])` |
| "cycle by cycle, alone or stacked" | `docs/evidence/T-20/r424/page-check.txt:52` | `PASS SCRIPT view both: 701 frames (ticks 0 .. 700), threw ''` |
| "alone or stacked (the normal log on top)" | `docs/evidence/T-20/r424/page-check.txt:57` | `PASS ORDER stacked view, 117 sampled frames: top and bottom [('Normal log', 'Slow log')]` |
| "with the frozen checker's verdicts" | `docs/evidence/T-20/r424/page-check.txt:42` | `PASS DATA checker 'checker-v8'` |
| "with the frozen checker's verdicts" | `docs/evidence/T-20/r424/page-check.txt:55` | `PASS SCRIPT Results card 1 (C7, Slow log): draws ['FAIL'], f1's worst verdict FAIL` |
| "It is one file that names nothing outside itself" | `docs/evidence/T-20/r424/page-check.txt:37` | `PASS OFFLINE 2 <script> blocks, attributes ['', '']` |
| "It is one file that names nothing outside itself" | `docs/evidence/T-20/r424/page-check.txt:36` | `PASS OFFLINE [a-z][a-z0-9+.-]*://=0, <link\b=0, <img\b=0` |
| "Recorded in emulation" | `docs/evidence/T-20/r424/page-check.txt:43` | `PASS DATA footer 'Recorded in emulation (QEMU, TCG) · QNX 8.0 · checker-v8'` |
| "the same controller with the normal log (C6, PASS) and with the slow log (C7, FAIL)" | `docs/evidence/T-20/r424/page-check.txt:54` | `PASS SCRIPT Results card 0 (C6, Normal log): draws ['PASS'], f1's worst verdict PASS` |
| "the same controller with the normal log (C6, PASS) and with the slow log (C7, FAIL)" | `docs/evidence/T-20/r424/page-check.txt:55` | `PASS SCRIPT Results card 1 (C7, Slow log): draws ['FAIL'], f1's worst verdict FAIL` |
| "Open the replay in a browser, nothing to install" | `docs/evidence/T-20/r424/page-check.txt:36` | `PASS OFFLINE [a-z][a-z0-9+.-]*://=0, <link\b=0, <img\b=0` |
| "We asked an AI coding agent to add logging to a robot's driving software." | `docs/evidence/T-04b/report.md:28` | `\| ai-patch-1 \| Codex codex-cli 0.169.0, gpt-6.1-sol \| VALID (R138) \|` |
| "Both versions it wrote passed the lab's collision and braking checks" (the two versions) | `docs/evidence/T-04b/report.md:29` | `\| ai-patch-2 \| Codex codex-cli 0.169.0, gpt-6.1-sol \| VALID with disclosure (R143, R144)` |
| "Both versions it wrote passed the lab's collision and braking checks" (K1, ai-patch-1) | `docs/verify-v8/matrix-ai-patch-1-20261117T224649Z/M2.md:11` | `PASS: the robot never touched the person. This rule held in this run.` |
| "Both versions it wrote passed the lab's collision and braking checks" (K2, ai-patch-1) | `docs/verify-v8/matrix-ai-patch-1-20261117T224649Z/M2.md:33` | `PASS: the robot always kept its stopping distance` |
| "Both versions it wrote passed the lab's collision and braking checks" (K3, ai-patch-1) | `docs/verify-v8/matrix-ai-patch-1-20261117T224649Z/M3.md:59` | `PASS: after the controller was killed (F2) at tick 250` |
| "Both versions it wrote passed the lab's collision and braking checks" (K1, ai-patch-2) | `docs/verify-v8/matrix-ai-patch-2-20261117T225154Z/M2.md:11` | `PASS: the robot never touched the person. This rule held in this run.` |
| "Both versions it wrote passed the lab's collision and braking checks" (K2, ai-patch-2) | `docs/verify-v8/matrix-ai-patch-2-20261117T225154Z/M2.md:33` | `PASS: the robot always kept its stopping distance` |
| "Both versions it wrote passed the lab's collision and braking checks" (K3, ai-patch-2) | `docs/verify-v8/matrix-ai-patch-2-20261117T225154Z/M3.md:59` | `PASS: after the controller was killed (F2) at tick 250` |
| "one of them wrote zero log lines" | `docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z/serial.log:893` | `SUMMARY ticks=400 trace=401 accept=396 writer=1 stall=0 log=0` |
| "one of them wrote zero log lines" | `docs/evidence/T-20/commands/diff-ai.txt:29` | `\| log writes accepted (SUMMARY log) \| 0 \| 394 \|` |
| "the system had refused a request, and the program carried on without it" | `docs/evidence/T-04b/report.md:28` | `In the lab the controller's connect to the pipe manager was refused (EPERM, the security policy), so it never opened` |
| "Only the lab's device records showed it." | `docs/evidence/T-20/commands/diff-ai.txt:26` | `\| log device opened by the controller (a CLIENT device=log line of its pid) \| no \| yes \|` |
| "one controller ran twice" | `docs/evidence/T-12c/numbers.md:12` | `- C6 and C7 are the same controller on two scenarios that differ` |
| "stopped 0.12 m short of the person" | `docs/evidence/T-12c/f1/verdicts/C6.md:38` | `` - `final_gap_um`: 120000 `` |
| "it reached the person, still moving at 0.40 m/s" | `docs/evidence/T-12c/f1/verdicts/C7.md:11` | `FAIL: the robot reached the person at tick 594, still moving at 0.40 m/s.` |
| "FAIL, "braked 0.09 m too late"" | `docs/evidence/T-12c/f1/verdicts/C7.md:44` | `FAIL: the robot braked 0.09 m too late.` |
| "one write to the slow log held the control loop for 80 milliseconds" | `docs/evidence/T-12c/f1/timeline/C7.check-console.txt:15` | `write 6: thread 1, bytes kernel=53 simd=53, accept tick kernel=506 simd=506 (difference 0), reply tick kernel=514 simd=514` |
| "one write to the slow log held the control loop for 80 milliseconds" | `docs/evidence/T-12c/f1/verdicts/C7.md:179` | `- tick length: 10 ms` |
| "just when it should have started braking" | `docs/evidence/T-12c/f1/timeline/C7.check-console.txt:21` | `the checker's K2 first break is tick 510: the control thread's write of 53 bytes waits from tick 506 to tick 514 in the kernel trace` |
| "In emulation, under the run's listed assumptions." | `docs/evidence/T-12c/f1/verdicts/C7.md:175` | `Every tick and time above is in emulation, under these assumptions:` |

## Try it
Every tick, time, distance and speed in these rows is in emulation, under the listed assumptions of the run it
comes from.

| Claim | Record (file:line) | The record's text |
|---|---|---|
| "`./verify.sh --evidence-only`. It re-checks every listed run's verdicts from the saved records" | `docs/evidence/T-12c/step4/a4-verify.txt:48` | `A4_COUNTS runs_verdicts_EQUAL_replay_SAME=8 of 8 run-list lines; reports_EQUAL=8; planted_EXPECTED=2` |
| "Change one byte of a record and the check refuses it." | `docs/evidence/T-12c/step4/a4-verify.txt:27` | `planted edit: byte 1283 changed from 32 to 30")  planted edit EXPECTED  a6 FAIL  checker exit 3  INCONCLUSIVE 40 of 40 cells` |
| "exit 0 when every applying rule PASSes, 1 on any FAIL, 2 on INCONCLUSIVE, 3 when a record is tampered or broken" | `docs/evidence/T-20/commands/grade-f1.txt:27` | `0 every applying cell is PASS; 1 a cell is FAIL; 2 no cell is FAIL and a cell is INCONCLUSIVE` |
| "`./brakepoint diff <run A> <run B>` puts two versions' results and device facts side by side" | `docs/evidence/T-20/commands/diff-ai.txt:29` | `\| log writes accepted (SUMMARY log) \| 0 \| 394 \|` |

## The report card
Every tick, time, distance and speed in these rows is in emulation, under the listed assumptions of the run it
comes from.

| Claim | Record (file:line) | The record's text |
|---|---|---|
| "The checker's verdicts on the fresh lab run of 2026-12-13, `lab-20261213T210439Z`" | `docs/evidence/T-12c/f1/verdicts/matrix.md:1` | `# Verdict matrix of run lab-20261213T210439Z` |
| "the same software passes with a normal log and fails when the log answers slowly" | `docs/evidence/T-12c/f1/verdicts/C6.md:11` | `PASS: the robot never touched the person. This rule held in this run.` |
| "the same software passes with a normal log and fails when the log answers slowly" | `docs/evidence/T-12c/f1/verdicts/C7.md:11` | `FAIL: the robot reached the person at tick 594, still moving at 0.40 m/s.` |
| "C8 shows well-written software passing the same slow-log test." | `docs/evidence/T-12c/f1/verdicts/C8.md:11` | `PASS: the robot never touched the person. This rule held in this run.` |
| "the checker does not judge them, and every rule of theirs is INCONCLUSIVE" | `docs/evidence/T-12c/f1/verdicts/L2.md:9` | `INCONCLUSIVE: runner.L2: RUN args=1 (a controller under test gets no argument). Missing or incomplete evidence is never PASS.` |
| "the checker does not judge them, and every rule of theirs is INCONCLUSIVE" | `docs/evidence/T-12c/f1/verdicts/D1.md:9` | `INCONCLUSIVE: the run has no section simd.D1. Missing or incomplete evidence is never PASS.` |

## How the lab does each fault
Every tick, time, distance and speed in these rows is in emulation, under the listed assumptions of the run it
comes from.

| Claim | Record (file:line) | The record's text |
|---|---|---|
| "the simulated distance sensor, a **QNX resource manager**, reports the person" | `docs/device-contract.md:3` | `` All four devices are QNX resource managers owned by one process, `simd` `` |
| "the lab ends the controller's processes" | `docs/evidence/T-12c/f1/verdicts/C4.md:59` | `PASS: after the controller was killed (F2) at tick 250` |
| "the lab pauses it; the motor stops itself when commands stop" | `docs/evidence/T-12c/f1/verdicts/C5.md:59` | `PASS: after the controller was frozen (F3) at tick 250` |
| "the **QNX security policy** refuses it" | `docs/evidence/T-12c/f1/verdicts/C9.md:55` | `a QNX security policy refused each of the 32 attempts of a second process` |
| "the log device, a **QNX resource manager**, holds its replies" | `docs/evidence/T-12c/f1/timeline/C7.check-console.txt:15` | `write 6: thread 1, bytes kernel=53 simd=53, accept tick kernel=506 simd=506 (difference 0), reply tick kernel=514 simd=514` |
| "the distance sensor stops giving fresh readings" | `docs/evidence/T-07/report.md:29` | `` A4 PASS: `readout.txt`, 5 F6 sections: replay `SAME` (host C core), FAULT lines `PASS` `` |
| "when the simulator itself is starved, the checker refuses to judge that stretch" | `docs/evidence/T-12b/readout/readout-c2.txt:35` | `the plant ran late: cycle 201 was 1498.929 ms after its deadline (limit 5 ms), in emulation` |
| "the checker judges whether the new controller takes the motor back before its stopping deadline" | `docs/checker-rules.md:716` | `## K8 Regains control (D2.8)` |
| "neither the fresh run nor `verify.sh`'s runs has an F8 row, so no F8 result is given here" | `docs/evidence/T-12c/numbers.md:65` | `- **F8 count in A4's cells: 0 row(s)**` |
| "neither the fresh run nor `verify.sh`'s runs has an F8 row, so no F8 result is given here" | `docs/evidence/T-12c/f1/verdicts/C7.md:161` | `Does not apply: the fixture declares no F8.` |
| "For the rows the lab traced (C6 and C7 in the fresh run)" | `docs/evidence/T-12c/runs/lab-20261213T210439Z/ktrace.txt:1` | `ktrace_rows=C6 C7` |
| "in C7, a log write was waiting for its reply when the rule broke" | `docs/evidence/T-12c/f1/timeline/C7.check-console.txt:21` | `the checker's K2 first break is tick 510: the control thread's write of 53 bytes waits from tick 506 to tick 514 in the kernel trace` |

## How far to trust it
Every tick, time, distance and speed in these rows is in emulation, under the listed assumptions of the run it
comes from.

| Claim | Record (file:line) | The record's text |
|---|---|---|
| "all timing is measured in emulation (QEMU, no hardware acceleration)" | `docs/evidence/T-12c/runs/lab-20261213T210439Z/env.txt:7` | `accelerator=tcg` |
| "An interrupted recording can never be judged PASS: the checker refuses the whole run." | `docs/evidence/T-12c/step4/a4-verify.txt:29` | `planted cut: 352 lines removed from simd.M3 (its TRACE line 350 through its SUMMARY line)")  planted cut EXPECTED` |
| "The checker is frozen as the tag `checker-v8` at commit `013d2b5ac24f06fd2b87d14c13d227d9190701ea`." | `docs/evidence/T-12c/step4/a4-verify.txt:45` | `checker: checker-v8 (013d2b5ac24f06fd2b87d14c13d227d9190701ea)` |
| "A clock fault was found and fixed on 2026-12-13 (Ubuntu's own time service fighting Windows')" | `docs/evidence/T-12c/swap.md:11` | `- The cause and the fix, as the owner found them (NEXT 136's words; not measured by the builder): Ubuntu's` |
| "a host clock checked steady before and after each run" | `docs/evidence/T-12c/step3/readout-f1.txt:25` | `CLOCK seconds=40 samples=1993 steps=0 biggest_step=+0.0000 monotonic_over_raw=1.0000 CLOCK=PASS` |
| "the fresh-run report shows both" | `docs/evidence/T-12c/f1/verdicts/C6.md:164` | `- timing gate (D4.8): measure 2 from the CYCLE lines; largest lateness 1.505 ms at cycle 2` |
| "the fresh-run report shows both" | `docs/evidence/T-12c/f1/verdicts/C2.md:101` | `PASS: no message of the controller's was refused for its content or size in ticks 0 .. 700 (0 REJECT line(s), none the controller's).` |
| "the new checker is stricter on 30 of their cells" | `docs/evidence/T-12c/step4/a4-verify.txt:39` | `checker-v8, the checker here, is stricter on 30 of them.` |
| "found three cases where tampered or contradictory records could earn a PASS; all three were fixed before the freeze" | `docs/evidence/T-12c/fix.md:1` | `# T-12c: R415's fix commit and its record (NEXT 136; Codex round T-12b-r3, F1-F3)` |

## The video's voice lines (docs/voice-lines.md)
Every tick, time, distance and speed in these rows is in emulation, under the listed assumptions of the run it
comes from.

| Claim | Record (file:line) | The record's text |
|---|---|---|
| L1 We asked an AI coding agent to add logging | `docs/evidence/T-04b/report.md:28` | `\| ai-patch-1 \| Codex codex-cli 0.169.0, gpt-6.1-sol \| VALID (R138) \|` |
| L2 Two versions; both passed the collision and braking checks (the two versions) | `docs/evidence/T-04b/report.md:29` | `\| ai-patch-2 \| Codex codex-cli 0.169.0, gpt-6.1-sol \| VALID with disclosure (R143, R144)` |
| L2 Two versions; both passed the collision and braking checks (K1, ai-patch-1) | `docs/verify-v8/matrix-ai-patch-1-20261117T224649Z/M2.md:11` | `PASS: the robot never touched the person. This rule held in this run.` |
| L2 Two versions; both passed the collision and braking checks (K2, ai-patch-1) | `docs/verify-v8/matrix-ai-patch-1-20261117T224649Z/M2.md:33` | `PASS: the robot always kept its stopping distance` |
| L2 Two versions; both passed the collision and braking checks (K3, ai-patch-1) | `docs/verify-v8/matrix-ai-patch-1-20261117T224649Z/M3.md:59` | `PASS: after the controller was killed (F2) at tick 250` |
| L2 Two versions; both passed the collision and braking checks (K1, ai-patch-2) | `docs/verify-v8/matrix-ai-patch-2-20261117T225154Z/M2.md:11` | `PASS: the robot never touched the person. This rule held in this run.` |
| L2 Two versions; both passed the collision and braking checks (K2, ai-patch-2) | `docs/verify-v8/matrix-ai-patch-2-20261117T225154Z/M2.md:33` | `PASS: the robot always kept its stopping distance` |
| L2 Two versions; both passed the collision and braking checks (K3, ai-patch-2) | `docs/verify-v8/matrix-ai-patch-2-20261117T225154Z/M3.md:59` | `PASS: after the controller was killed (F2) at tick 250` |
| L3 Zero log lines; a refused request | `docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z/serial.log:893` | `SUMMARY ticks=400 trace=401 accept=396 writer=1 stall=0 log=0` |
| L3 Zero log lines; a refused request | `docs/evidence/T-04b/report.md:28` | `In the lab the controller's connect to the pipe manager was refused (EPERM, the security policy), so it never opened` |
| L4 One controller, run twice; below, the log answers slowly | `docs/evidence/T-12c/numbers.md:12` | `- C6 and C7 are the same controller on two scenarios that differ` |
| L4 One controller, run twice; below, the log answers slowly | `target/tests/fixtures/f5.scn:10` | `log_latency_ticks=8` |
| L5 Top: stops 0.12 metres short | `docs/evidence/T-12c/f1/verdicts/C6.md:38` | `` - `final_gap_um`: 120000 `` |
| L6 Bottom: reaches them at 0.4 metres a second | `docs/evidence/T-12c/f1/verdicts/C7.md:18` | `` - `v_um_s`: 400000 `` |
| L7 Same code. One slow device. | `docs/evidence/T-12c/numbers.md:12` | `- C6 and C7 are the same controller on two scenarios that differ` |
| L8 Brakepoint, running on QNX 8.0 | `docs/evidence/T-12c/runs/lab-20261213T210439Z/serial.log:25` | `uname -a: QNX noname 8.0.0` |
| L9 FAIL: braked 0.09 metres too late | `docs/evidence/T-12c/f1/verdicts/C7.md:44` | `FAIL: the robot braked 0.09 m too late.` |
| L10 One log write held the control loop for 80 milliseconds | `docs/evidence/T-12c/f1/timeline/C7.check-console.txt:21` | `the checker's K2 first break is tick 510: the control thread's write of 53 bytes waits from tick 506 to tick 514 in the kernel trace` |
| L10 One log write held the control loop for 80 milliseconds | `docs/evidence/T-12c/f1/verdicts/C7.md:179` | `- tick length: 10 ms` |
| L11 Measured in emulation, under the assumptions on screen | `docs/evidence/T-12c/f1/verdicts/C7.md:175` | `Every tick and time above is in emulation, under these assumptions:` |
| L12 On QNX, the simulated robot's motor, distance sensor and log are devices, served by the lab's simulator | `docs/device-contract.md:3` | `` All four devices are QNX resource managers owned by one process, `simd` `` |
| L13 The controller talks to them through the lab's published interface | `docs/device-contract.md:1` | `` # Device contract, version 5 (T-11; new in v5): `/dev/sim/motor`, `lidar`, `log`, `ctl` and `scan` `` |
| L14 A person steps out, a crash or freeze, a quiet sensor, a busy processor | `docs/evidence/T-12c/f1/verdicts/C4.md:59` | `PASS: after the controller was killed (F2) at tick 250` |
| L14 A person steps out, a crash or freeze, a quiet sensor, a busy processor | `docs/evidence/T-12c/f1/verdicts/C5.md:59` | `PASS: after the controller was frozen (F3) at tick 250` |
| L14 A person steps out, a crash or freeze, a quiet sensor, a busy processor | `docs/evidence/T-07/report.md:29` | `` A4 PASS: `readout.txt`, 5 F6 sections: replay `SAME` (host C core), FAULT lines `PASS` `` |
| L15 A separate checker, rules fixed before the test, no AI | `checker/check.py:25` | `output; it contains no AI and makes no network call (R53, R54a, R100).` |
| L15 A separate checker, rules fixed before the test, no AI | `docs/evidence/T-12c/numbers.md:6` | `` built from `013d2b5` (R415's fix commit), judged by checker-v8 as it is at that commit. `` |
| L16 PASS, FAIL or INCONCLUSIVE when the evidence is incomplete | `docs/evidence/T-12c/f1/verdicts/L1.md:9` | `INCONCLUSIVE: the run has no section runner.L1. Missing or incomplete evidence is never PASS.` |
| L17 A busy program starved the simulator; the checker refused to judge that stretch | `docs/evidence/T-12b/readout/readout-c2.txt:35` | `the plant ran late: cycle 201 was 1498.929 ms after its deadline (limit 5 ms), in emulation` |
| L18 QNX's security policy refuses a second program that tries to open the motor | `docs/evidence/T-12c/f1/verdicts/C9.md:55` | `a QNX security policy refused each of the 32 attempts of a second process` |
| L19 HAM restarts it; the checker judges whether it takes the motor back in time (no count) | `docs/checker-rules.md:716` | `## K8 Regains control (D2.8)` |
| L19 HAM restarts it; the checker judges whether it takes the motor back in time (no count) | `docs/evidence/T-12c/numbers.md:65` | `- **F8 count in A4's cells: 0 row(s)**` |
| L20 One command grades a change; a FAIL or an INCONCLUSIVE can block it | `docs/evidence/T-20/commands/grade-f1.txt:25` | `Exit 1: 6 of 42 applying cells are FAIL (C3 K1, C3 K2, C7 K1, C7 K2, I1 K4, I2 K4).` |
| L22 The verdicts can be re-checked from the saved records with one command, without QNX | `docs/evidence/T-12c/step4/a4-verify.txt:48` | `A4_COUNTS runs_verdicts_EQUAL_replay_SAME=8 of 8 run-list lines; reports_EQUAL=8; planted_EXPECTED=2` |
| L23 One byte changed in a copy; the check refused it | `docs/evidence/T-12c/step4/a4-verify.txt:27` | `planted edit: byte 1283 changed from 32 to 30")  planted edit EXPECTED  a6 FAIL  checker exit 3  INCONCLUSIVE 40 of 40 cells` |

## Statements with no record
These are the README's or the video's framing, not results; no record is cited for them, and none is claimed.
- "Why it matters" (the README): why robot teams might test this way. A view, not a measured result.
- "No outside team has run the lab yet. Nothing here is a certification." (the README): a statement of what has not
  happened.
- "What's next" (the README): plans; none of them is built.
- L24 "Brakepoint. Test robot software on QNX before it goes near a real robot." (the voice lines): the closing line.
- L21 is not in `docs/voice-lines.md` (dropped by the lead: no robot-profile measurement was made).

## Notes (where a claim and its record differ in wording or scope)
- **"Both versions it wrote passed the lab's collision and braking checks"** (README) and **L2**: under checker-v8 both
  versions have PASS in every row where K1 (no contact), K2 (stopping distance) and K3 (fault stop) apply
  (`docs/verify-v8/matrix-ai-patch-1-20261117T224649Z/matrix.md` and `.../matrix-ai-patch-2-20261117T225154Z/matrix.md`,
  rows M1-M5). K4 (progress) of the first version's row M1 is INCONCLUSIVE: the plant ran late in that row, 6.845 ms
  after a deadline (limit 5 ms), in emulation (`docs/verify-v8/matrix-ai-patch-1-20261117T224649Z/M1.md` line 23). The
  claim names the collision and braking checks, K1-K3, and not K4 (R424 item 3); each row above names its rule.
- **"one of them wrote zero log lines"**: in each of its five rows simd accepted no log write (`SUMMARY ... log=0`;
  `docs/evidence/T-20/commands/diff-ai.txt`, every row); the other version's rows accepted 394, 696, 245, 246 and 87.
