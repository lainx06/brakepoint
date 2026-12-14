# Voice lines, v3 (lead, 2026-12-13): script v2 with the fresh run's numbers (T-12c numbers.md)
Sources: L5 C6 K1 margin 120 mm; L6 C7 K1 0.40 m/s at tick 594; L9 C7 K2 'braked 0.09 m too late'; L10 C7's kernel
trace: the control thread's 53-byte log write waited ticks 506-514 (80 ms of simulated time), covering K2's first
break at tick 510; L19 without a count (no F8 row in the fresh run or the verify runs; R420 item 3). All in emulation,
under the run's listed assumptions (L11). L21 is dropped (no robot-profile measurement). Record every line now.
```
L1 We asked an AI coding agent to add logging to a robot's driving software.
L2 It came back with two versions. Both passed the lab's collision and braking checks.
L3 But one of them wrote zero log lines. The system had refused a request, and the program carried on without it.
L4 Logging sounds harmless. So, a separate test: one controller, run twice. Below, the log answers slowly.
L5 Top: it stops 0.12 metres short of the person.
L6 Bottom: it reaches them, still moving at 0.4 metres a second.
L7 Same code. One slow device.
L8 This is Brakepoint: a crash-test lab for robot software, running on QNX 8.0.
L9 FAIL. The checker says it braked 0.09 metres too late.
L10 And QNX's own trace shows why: one log write held the control loop for 80 milliseconds, just when it should have started braking.
L11 Measured in emulation, under the assumptions on screen.
L12 On QNX, the simulated robot's motor, distance sensor and log are devices, served by the lab's simulator.
L13 The controller under test talks to them through the lab's published interface.
L14 Then the lab makes things go wrong: a person steps out, the controller crashes or freezes, a sensor goes quiet, another program hogs the processor.
L15 Every verdict comes from a separate checker, with rules fixed before the test, and no AI in it.
L16 It judges the simulated robot's motion. PASS. FAIL. Or, when the evidence is incomplete, INCONCLUSIVE.
L17 When a busy program starved the simulator itself, the checker said so, and refused to judge that stretch.
L18 QNX's security policy refuses a second program that tries to open the motor.
L19 When the controller crashes, QNX's High Availability Manager restarts it, and the checker judges whether the new controller takes the motor back before its stopping deadline.
L20 For a team, one command grades a change, and a FAIL or an INCONCLUSIVE can block it.
L22 The published verdicts can be re-checked from the saved records with one command, without QNX.
L23 We changed one byte in a copy, and the check refused it.
L24 Brakepoint. Test robot software on QNX before it goes near a real robot.
```
