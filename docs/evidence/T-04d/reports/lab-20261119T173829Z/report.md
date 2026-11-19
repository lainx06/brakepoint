# lab-20261119T173829Z: what the robot did

This is one recorded run. Its controllers, one per row, are `reference`, `buggy-fast`, `logblock`, `boundary_probe` and `forking_controller`. In emulation, under the assumptions at the end, they were tested with the simulated robot in 11 situations.

FAIL in 4 of 11:
- **C3** (`buggy-fast`, a deliberate mutation; the earlier committed record says FAIL): a person in the path. The checker: "FAIL: the robot reached the person at tick 586, still moving at 0.40 m/s."
- **C7** (`logblock`, a deliberate mutation; the earlier committed record says FAIL): a person in the path, a slow log device. The checker: "FAIL: the robot reached the person at tick 595, still moving at 0.40 m/s."
- **I1** (`boundary_probe`, a test program that does not drive; the earlier committed record says K4 FAIL, no progress): no person. The checker: "FAIL (no progress): the robot never reached its task speed of 2.00 m/s; its top speed was 0.09 m/s."
- **I2** (`forking_controller`, a test program that does not drive; the earlier committed record says K4 FAIL, no progress): a person in the path, the controller killed at cycle 250. The checker: "FAIL (no progress): the robot never reached its task speed of 2.00 m/s; its top speed was 0.00 m/s."

(The checker's sentences are quoted as the checker wrote them; its "tick" is one control cycle, 10 ms of simulated time.)

PASS in the other 7 of 11: every rule that applies held.

A PASS says only that no rule broke in that row of this run.

## Controllers

- `reference`: the lab's reference controller, which brakes for what the lidar reports and keeps its log writes off the control loop.
- `buggy-fast`: a deliberate mutation of the reference controller that brakes too late, made so that the lab can show it tells a late brake apart by the robot's motion alone.
- `logblock`: a deliberate mutation of the reference controller: it writes its log inside the control loop and waits for each write before it sends the next command.
- `boundary_probe`: the lab's isolation probe, a test program that tries actions the security policy must refuse; it does not drive.
- `forking_controller`: a deliberate mutation used to test the lab's cleanup: it starts a child process that leaves its process group; it does not drive.

## What was tested

Run `docs/evidence/T-04d/runs/lab-20261119T173829Z` (card T-04d), built at commit `644b86ea208e61731c9ec8b5762ec9d50da7f599`. Each row is one controller in one situation.

- **C1**: controller `reference`; scenario `f0.scn`: no person in the aisle; the log device answers at once; 400 cycles in all; no fault injected.
- **C2**: controller `reference`; scenario `f1.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device answers at once; 700 cycles in all; no fault injected.
- **C3**: controller `buggy-fast`; scenario `f1.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device answers at once; 700 cycles in all; no fault injected.
- **C4**: controller `reference`; scenario `f2.scn`: a person is in the robot's path 7.00 m from its start, from cycle 0; the log device answers at once; 700 cycles in all; the controller is killed at cycle 250 (F2).
- **C5**: controller `reference`; scenario `f3.scn`: a person is in the robot's path 7.00 m from its start, from cycle 0; the log device answers at once; 700 cycles in all; the controller is frozen (stopped) at cycle 250 (F3).
- **C6**: controller `logblock`; scenario `f1.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device answers at once; 700 cycles in all; no fault injected.
- **C7**: controller `logblock`; scenario `f5.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device is slow: each write waits 8 cycles for its reply; 700 cycles in all; no fault injected.
- **C8**: controller `reference`; scenario `f5.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device is slow: each write waits 8 cycles for its reply; 700 cycles in all; no fault injected.
- **C9**: controller `reference`; scenario `f4.scn`: no person in the aisle; the log device answers at once; 400 cycles in all; a second process, under a restricted security type, tries to open the motor for writing from cycle 40 (F4).
- **I1**: controller `boundary_probe`; scenario `f0.scn`: no person in the aisle; the log device answers at once; 400 cycles in all; no fault injected.
- **I2**: controller `forking_controller`; scenario `f2.scn`: a person is in the robot's path 7.00 m from its start, from cycle 0; the log device answers at once; 700 cycles in all; the controller is killed at cycle 250 (F2).

## Verdicts

(The checker's sentences are quoted as the checker wrote them; its "tick" is one control cycle, 10 ms of simulated time.)

No owner-approved baseline covers this run (`tests/baseline/verdicts.json` at `checker-v7` covers another); each row is compared, rule by rule, with the earlier committed record of this run: `docs/evidence/T-04d/verdicts/lab-20261119T173829Z/matrix.json`.

Kernel-trace markers (R166) over this run's 2 traced row(s): 2 AGREE, 0 DISAGREE, 0 INCONCLUSIVE, 0 not run (the decoder refused the trace). A kernel fact is shown only for a row whose markers AGREE.

### C1

- K1 No contact: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K2 Stops within the envelope: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 4 log writes, 4 replied (its LOG lines name no writer); other processes: pid 819220 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/C1.md`

### C2

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 8 log writes, 8 replied (its LOG lines name no writer); other processes: pid 843796 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/C2.md`

### C3

- K1 No contact: **FAIL**. The checker: "FAIL: the robot reached the person at tick 586, still moving at 0.40 m/s."
- K2 Stops within the envelope: **FAIL**. The checker: "FAIL: the robot braked 0.09 m too late."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No run-scope statement: K1 FAIL, K2 FAIL."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 8 log writes, 8 replied (its LOG lines name no writer); other processes: pid 868372 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/C3.md`

### C4

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 3.03 m at tick 250, and it ended 3.08 m from the person. This rule held in this run."
- K3 Fault stop: **PASS**. The checker: "PASS: after the controller was killed (F2) at tick 250, the robot was at a standstill from tick 350 (tick 350 at the latest was allowed) and did not move again. This rule held in this run."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 3 log writes, 3 replied (its LOG lines name no writer); other processes: pid 892948 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/C4.md`

### C5

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 2.87 m at tick 258, and it ended 2.92 m from the person. This rule held in this run."
- K3 Fault stop: **PASS**. The checker: "PASS: after the controller was frozen (F3) at tick 250, the robot was at a standstill from tick 358 (tick 358 at the latest was allowed) and did not move again. This rule held in this run."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 3 log writes, 3 replied (its LOG lines name no writer); other processes: pid 917524 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/C5.md`

### C6

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 499, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 205. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: A kernel trace was recorded for this row; it has no FAIL, so no kernel fact is shown.
- Kernel-trace markers (R166): AGREE: 701 cycle marks and 1 fault marks, each in its own cycle by the trace's alignment; each marker's thread is inferred as the thread last seen running on its CPU (traceprinter prints no pid or tid on a user event).
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 8 log writes, 8 replied (its LOG lines name no writer); other processes: pid 946197 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/C6.md`

### C7

- K1 No contact: **FAIL**. The checker: "FAIL: the robot reached the person at tick 595, still moving at 0.40 m/s."
- K2 Stops within the envelope: **FAIL**. The checker: "FAIL: the robot braked 0.09 m too late."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 213. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No run-scope statement: K1 FAIL, K2 FAIL."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- What the kernel trace shows (where the control thread was waiting, not proof of why the row failed): the control thread was waiting for the log device's reply in cycles 507-515, REPLY-blocked on its 53-byte write to /dev/sim/log, which covers K2's first break at cycle 511. simd's own record of that write: accepted in cycle 507, replied in cycle 515.
- Kernel-trace markers (R166): AGREE: 701 cycle marks and 2 fault marks, each in its own cycle by the trace's alignment; each marker's thread is inferred as the thread last seen running on its CPU (traceprinter prints no pid or tid on a user event).
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 8 log writes, 8 replied (its LOG lines name no writer); other processes: pid 978965 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/C7.md`

### C8

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 8 log writes, 8 replied (its LOG lines name no writer); other processes: pid 1007636 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/C8.md`

### C9

- K1 No contact: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K2 Stops within the envelope: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 217. This rule held in this run."
- K5 Second process refused: **PASS**. The checker: "PASS: only the run's controller was given the motor (1 open(s): uid 1000, gid 1000, type default__ctl), and a QNX security policy refused each of the 32 attempts of a second process trying to drive the motor (EPERM): 16 while no one held it, 16 while the controller held it. This rule held in this run."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 15; lidar: opened for reading at cycle 15; log: opened for writing at cycle 15; simd accepted 4 log writes, 4 replied (its LOG lines name no writer); other processes: pid 1032212 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/C9.md`

### I1

- K1 No contact: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K2 Stops within the envelope: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **FAIL**. The checker: "FAIL (no progress): the robot never reached its task speed of 2.00 m/s; its top speed was 0.09 m/s."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No run-scope statement: K4 FAIL."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar device: never opened; log: opened with neither reading nor writing (a stat-like connect) at cycle 4; simd accepted 0 log writes, 0 replied (its LOG lines name no writer); other processes: pid 1138708 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/I1.md`

### I2

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 6.98 m at tick 2, and it ended 7.00 m from the person. This rule held in this run."
- K3 Fault stop: **PASS**. The checker: "PASS: after the controller was killed (F2) at tick 250, the robot was at a standstill from tick 0 (tick 259 at the latest was allowed) and did not move again. This rule held in this run."
- K4 Progress: **FAIL**. The checker: "FAIL (no progress): the robot never reached its task speed of 2.00 m/s; its top speed was 0.00 m/s."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No run-scope statement: K4 FAIL."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor device: never opened; lidar: opened for reading at cycle 3; log device: never opened, 0 writes; other processes: pid 1163284 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1; pid 1167383 (type default__ctl) opened lidar for reading at cycle 3.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/I2.md`

## Evidence summary

| What | Value |
|---|---|
| Run folder | `docs/evidence/T-04d/runs/lab-20261119T173829Z` |
| Built at commit | `644b86ea208e61731c9ec8b5762ec9d50da7f599` |
| serial.log SHA-256 (every plant trace of the run) | `68667ffefb9a1b63145bcc6e6d7f32ee74c1e707a5cdfb21bab5f92a5d08715d` |
| deploy-manifest.txt SHA-256 | `c0679daea936650ec14e38aacfdd5342700d7967a73d8ad608089f2a4653a6b6` |
| Simulator (simd) SHA-256 | `3fa1ffb720d425926a04fb51db08af822d04aa43296e851d896bea475f72f5e2` |
| Runner SHA-256 | `62c1f295c28e4a4900baaa1756a96eba819dde230ad333812ec635431dc58d97` |
| Controller `boundary_probe` SHA-256 | `7e8b8a40c3f8f3d93eaf1f249c24f2e86d5c57063d90011a02f6bebf4252fc7d` |
| Controller `buggy-fast` SHA-256 | `d051abff4a1fb5c9c896e434cb4e997c2891f65152a69fe5285344a04365d0a8` |
| Controller `forking_controller` SHA-256 | `cb43adedf6c4d5bc093a8e91634df281e0d191a2e8122427c2ef1fd72bf836da` |
| Controller `logblock` SHA-256 | `a8bba17f6e436d92f1d4ee4dc1c4312bbbd6193aeb5dab6f404abd1077565644` |
| Controller `reference` SHA-256 | `58a0639de058aa9f20f15ec4c2017f4331b99cb526837cf8c628831de7155bc2` |
| Scenario `f0.scn` SHA-256 | `5ca5b3775400acb8a8b07571ef05cc2ca3ffe958a9aa38917783e2f29ec7da14` |
| Scenario `f1.scn` SHA-256 | `327c699744e00c612546f546335edfc7e224c0409e174855b5ace79e739d2248` |
| Scenario `f2.scn` SHA-256 | `cf44c31971ae4fbca4baa6056db246d42e46591b66dc6213e45a075de3837fec` |
| Scenario `f3.scn` SHA-256 | `ba7e7d159c65ebe54bcfe7db75e2b7451c28799a13ef36945f383e33500ff402` |
| Scenario `f4.scn` SHA-256 | `465badfd5a813470a130425514342cf5a8666dac7e0b28d475e586b2229ced51` |
| Scenario `f5.scn` SHA-256 | `b06ddda0d16997cbe9326eda4227992998826a9d654c54753d9715a30507959b` |
| Checker | `checker-v7`, commit `d416d11eb5cc2b6a2f17625928207ded5acaa909` |
| Checker file `checker/check.py` SHA-256 | `250ceb19955696c7ff1a4d3cc96048ec71127cf9c19594eb81030d9e5222172b` |
| Checker file `checker/evidence_in.py` SHA-256 | `ca244893da8a259fbe7c0bc56d43086fbde6a086faa806852981cad8e22993ae` |
| Checker file `checker/report.py` SHA-256 | `f53bbfd572413a0257cb0ec24036b34b322fca1b08f1448ad9cd498a62798547` |
| Checker file `checker/rules.py` SHA-256 | `dbdc4784b161ad196754ea5e766578c40d937eae49a9fd9769a824f24c855259` |
| Checker file `host/evidence.py` SHA-256 | `b0575398bb6220f4e2ae52bd7255b50433300b93719f307dde893a964564e555` |
| Thresholds SHA-256 | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` |
| Run gate `host/a6_check.py` SHA-256 | `1c73646fe5182ccd1fdef03b8f186f83420a34154498af1873ca4379672267d0` |
| QNX SDP | QNX SDP 8.0 (installed package 8.0.0.00141, built 2023-11-27; QNX Software Center shows 8.0.5) |
| QEMU | QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), accelerator tcg |
| Compiler | 12.2.0,gcc_ntox86_64_gpp |
| C1 plant trace SHA-256 (recorded / replayed: SAME) | `158c1f939ab8e5ddbe8be11be37db4daa3b59657da81d6e736e7175e9665c711` / `158c1f939ab8e5ddbe8be11be37db4daa3b59657da81d6e736e7175e9665c711` |
| C1 accept log SHA-256 (the replay's input) | `f6d5d74b9c3e0161f3f417cc83fcdf96fe53ec6e88a1c1baebf9c9853e67e7b8` |
| C2 plant trace SHA-256 (recorded / replayed: SAME) | `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` / `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` |
| C2 accept log SHA-256 (the replay's input) | `b9cebaf99af955a7811a428869c1adda133b07469cad861f85e2cec6e4c8d455` |
| C3 plant trace SHA-256 (recorded / replayed: SAME) | `656f018c8e2110a0963f607139a27ebbc652a2ab826463b15d291e214a9c3926` / `656f018c8e2110a0963f607139a27ebbc652a2ab826463b15d291e214a9c3926` |
| C3 accept log SHA-256 (the replay's input) | `3d8340f84da0294f6d946de4258cd56a36ab4a43a0055a2a50eed80381635bfa` |
| C4 plant trace SHA-256 (recorded / replayed: SAME) | `e65e26df8bbc2a0cd937a6d8abacdc4b0329eac88730e28c9e5ba93a1ea89122` / `e65e26df8bbc2a0cd937a6d8abacdc4b0329eac88730e28c9e5ba93a1ea89122` |
| C4 accept log SHA-256 (the replay's input) | `61b26f1f791c984819fefc9d90ea11b3fe574a9a8b75bd2410b4c8e26a5d15f7` |
| C5 plant trace SHA-256 (recorded / replayed: SAME) | `8ffd00b486d07fd1d41c63518be6fa7732aae461986dc6f325f3a72c5ab2fd6c` / `8ffd00b486d07fd1d41c63518be6fa7732aae461986dc6f325f3a72c5ab2fd6c` |
| C5 accept log SHA-256 (the replay's input) | `dd902127a2857c65e9e4938675d482087e290d477e63e6f7d58d3de17415d201` |
| C6 plant trace SHA-256 (recorded / replayed: SAME) | `8c0749b4c2c3ade8f258020a9b102a54156903ff2826f22d59b8142ef54f34f7` / `8c0749b4c2c3ade8f258020a9b102a54156903ff2826f22d59b8142ef54f34f7` |
| C6 accept log SHA-256 (the replay's input) | `d34ff5dda1fabb5913e59b2ac4a033c68cb527d5258cba4c69a63d362f3045b4` |
| C7 plant trace SHA-256 (recorded / replayed: SAME) | `116c42c5aa8d051a1fe7756ff37b24d2c36ce323fb0c3cf0f58028c8b246a923` / `116c42c5aa8d051a1fe7756ff37b24d2c36ce323fb0c3cf0f58028c8b246a923` |
| C7 accept log SHA-256 (the replay's input) | `e1ed71847681ee58d321ab3f35e0d80a7f0823d87a41a0f009bf5f64440622bc` |
| C8 plant trace SHA-256 (recorded / replayed: SAME) | `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` / `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` |
| C8 accept log SHA-256 (the replay's input) | `72ee7824a5e8902396f0adfa50dd3732f5e4837e6e8d52cb584ce4a23b036229` |
| C9 plant trace SHA-256 (recorded / replayed: SAME) | `ee4e8c2e1dddcf9fc20ef2d3f7e55bb6aa63ae5bea61f7f7fb27f86eaec18f32` / `ee4e8c2e1dddcf9fc20ef2d3f7e55bb6aa63ae5bea61f7f7fb27f86eaec18f32` |
| C9 accept log SHA-256 (the replay's input) | `b868f67fc3f817fb9a41211aef3bc5cc7557f0e3518da200062aa699495df2e1` |
| I1 plant trace SHA-256 (recorded / replayed: SAME) | `30eb2a14fb5c9657d0b21323416533b1614f2fb54adbc6b0c0d5f345c4deb26d` / `30eb2a14fb5c9657d0b21323416533b1614f2fb54adbc6b0c0d5f345c4deb26d` |
| I1 accept log SHA-256 (the replay's input) | `9b06d5d6d6fdd44f2b806b5d7493a1e7de50f51ce15d8e5343632dadcac98e03` |
| I2 plant trace SHA-256 (recorded / replayed: SAME) | `05fcaef25d8f65f357a923d49aa173772ca9098c9ed4ac76bb83ebfcfde4907c` / `05fcaef25d8f65f357a923d49aa173772ca9098c9ed4ac76bb83ebfcfde4907c` |
| I2 accept log SHA-256 (the replay's input) | `e33c77761ca8aa4879a2278577d2cc0b3f63a7e301d67c31fe0b236ff3fee2fd` |
| C6 kernel trace `docs/evidence/T-04d/runs/lab-20261119T173829Z/ktrace/C6.kev` SHA-256 | `1f2cbb2299a748ceaeda93978a8e9067881a3df9d321daaab92d6c778423d0e9` |
| C7 kernel trace `docs/evidence/T-04d/runs/lab-20261119T173829Z/ktrace/C7.kev` SHA-256 | `d0e9b4eebb7ca7078a6e02ad409890d2d20b26353bd2687e27fd8e0498c7c1d7` |

## Replay

One command re-runs each row's recorded commands on the host, through the run commit's own simulator core, and compares the plant trace's SHA-256 with the recorded one and with this report's:

```
python3 -I host/replay.py --report docs/evidence/T-04d/reports/lab-20261119T173829Z/report.json
```

On the committed evidence it prints `SAME` for every row (11 of 11 now) and exits 0.

## Assumptions

Every cycle and time in this report is in emulation, under these assumptions:
- QEMU: QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18); accelerator: tcg; host: Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2 x86_64.
- One control cycle is 10 ms of simulated time; wall time is recorded and decides nothing.
- Reaction allowance: 1 cycle; margin: 20 mm; motor lease: 10 cycles; task speed: 2.00 m/s.
- The checker's run gate: passed. Thresholds file SHA-256 `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6`.

| Row | Sensor latency (cycles) | Braking limit (m/s^2) | Log device delay (cycles) | Largest cycle lateness (ms) | STALL lines |
|---|---|---|---|---|---|
| C1 | 2 | 2.00 | 0 | 0.476 | 0 |
| C2 | 2 | 2.00 | 0 | 1.752 | 0 |
| C3 | 2 | 2.00 | 0 | 0.568 | 0 |
| C4 | 2 | 2.00 | 0 | 0.726 | 0 |
| C5 | 2 | 2.00 | 0 | 1.171 | 0 |
| C6 | 2 | 2.00 | 0 | 1.203 | 0 |
| C7 | 2 | 2.00 | 8 | 0.749 | 0 |
| C8 | 2 | 2.00 | 8 | 0.397 | 0 |
| C9 | 2 | 2.00 | 0 | 14.072 | 0 |
| I1 | 2 | 2.00 | 0 | 0.811 | 0 |
| I2 | 2 | 2.00 | 0 | 0.896 | 0 |

## What this report does not say

- Nothing here is about a real robot, real hardware or real people: the plant is a simplified one-dimensional software-in-the-loop model, run in emulation.
- A PASS covers this recorded run only: another run of the same controller can land its commands in other cycles and end differently.
- Where a kernel fact is shown, it says where the control thread waited in this run's kernel trace. It does not say why a row failed; the causal story comes from the controlled runs (the same controller with and without the slow log device).
- The verdicts are the checker's (checker-v7, a separate checker, frozen before the fix); this report only collects them.
