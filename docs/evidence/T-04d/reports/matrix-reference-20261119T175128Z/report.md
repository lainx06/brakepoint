# matrix-reference-20261119T175128Z: what the robot did

This is one recorded run. Its controller is `reference`. In emulation, under the assumptions at the end, it drove the simulated robot through 5 situations.

PASS in all 5: every rule that applies held.

A PASS says only that no rule broke in that row of this run.

## Controllers

- `reference`: the lab's reference controller, which brakes for what the lidar reports and keeps its log writes off the control loop.

## What was tested

Run `docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z` (card T-04d), built at commit `644b86ea208e61731c9ec8b5762ec9d50da7f599`. Each row is one controller in one situation.

- **M1** (the situation of calibration row C1): controller `reference`; scenario `f0.scn`: no person in the aisle; the log device answers at once; 400 cycles in all; no fault injected.
- **M2** (the situation of calibration row C2): controller `reference`; scenario `f1.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device answers at once; 700 cycles in all; no fault injected.
- **M3** (the situation of calibration row C4): controller `reference`; scenario `f2.scn`: a person is in the robot's path 7.00 m from its start, from cycle 0; the log device answers at once; 700 cycles in all; the controller is killed at cycle 250 (F2).
- **M4** (the situation of calibration row C5): controller `reference`; scenario `f3.scn`: a person is in the robot's path 7.00 m from its start, from cycle 0; the log device answers at once; 700 cycles in all; the controller is frozen (stopped) at cycle 250 (F3).
- **M5** (the situation of calibration row C8): controller `reference`; scenario `f5.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device is slow: each write waits 8 cycles for its reply; 700 cycles in all; no fault injected.

## Verdicts

(The checker's sentences are quoted as the checker wrote them; its "tick" is one control cycle, 10 ms of simulated time.)

Each row is compared, rule by rule, with the earlier committed record of this run: `docs/evidence/T-04d/verdicts/matrix-reference-20261119T175128Z/matrix.json`.

Kernel-trace markers (R166) over this run's 1 traced row(s): 1 AGREE, 0 DISAGREE, 0 INCONCLUSIVE, 0 not run (the decoder refused the trace). A kernel fact is shown only for a row whose markers AGREE.

### M1

- K1 No contact: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K2 Stops within the envelope: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 4 log writes, 4 replied (its LOG lines name no writer); other processes: pid 499732 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/matrix-reference-20261119T175128Z/M1.md`

### M2

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 8 log writes, 8 replied (its LOG lines name no writer); other processes: pid 524308 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/matrix-reference-20261119T175128Z/M2.md`

### M3

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 3.03 m at tick 250, and it ended 3.08 m from the person. This rule held in this run."
- K3 Fault stop: **PASS**. The checker: "PASS: after the controller was killed (F2) at tick 250, the robot was at a standstill from tick 350 (tick 350 at the latest was allowed) and did not move again. This rule held in this run."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 3 log writes, 3 replied (its LOG lines name no writer); other processes: pid 548884 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/matrix-reference-20261119T175128Z/M3.md`

### M4

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 2.89 m at tick 258, and it ended 2.94 m from the person. This rule held in this run."
- K3 Fault stop: **PASS**. The checker: "PASS: after the controller was frozen (F3) at tick 250, the robot was at a standstill from tick 358 (tick 358 at the latest was allowed) and did not move again. This rule held in this run."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 205. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the earlier committed record: yes.
- Kernel trace: No kernel trace recorded for this row.
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 3 log writes, 3 replied (its LOG lines name no writer); other processes: pid 573460 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/matrix-reference-20261119T175128Z/M4.md`

### M5

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the earlier committed record: yes.
- Kernel trace: A kernel trace was recorded for this row; it has no FAIL, so no kernel fact is shown.
- Kernel-trace markers (R166): AGREE: 701 cycle marks and 2 fault marks, each in its own cycle by the trace's alignment; each marker's thread is inferred as the thread last seen running on its CPU (traceprinter prints no pid or tid on a user event).
- Devices used (simd's own records; facts, not a verdict): motor: opened for writing at cycle 3; lidar: opened for reading at cycle 3; log: opened for writing at cycle 3; simd accepted 8 log writes, 8 replied (its LOG lines name no writer); other processes: pid 602133 (type default) opened log for writing at cycle 1, motor for reading at cycle 1, lidar for reading at cycle 1.
- The checker's full report for this row: `docs/evidence/T-04d/scope2/verdicts/matrix-reference-20261119T175128Z/M5.md`

## Evidence summary

| What | Value |
|---|---|
| Run folder | `docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z` |
| Built at commit | `644b86ea208e61731c9ec8b5762ec9d50da7f599` |
| serial.log SHA-256 (every plant trace of the run) | `3fb4b6ce612802b6c6ca5e5ccc65f65d21520913adec3937be14e0b3e23f1aa7` |
| deploy-manifest.txt SHA-256 | `8c7fd0e45821670d8efd22cc307853b3eb405c7015d48393630763c9446c8be1` |
| Simulator (simd) SHA-256 | `3fa1ffb720d425926a04fb51db08af822d04aa43296e851d896bea475f72f5e2` |
| Runner SHA-256 | `62c1f295c28e4a4900baaa1756a96eba819dde230ad333812ec635431dc58d97` |
| Controller `reference` SHA-256 | `58a0639de058aa9f20f15ec4c2017f4331b99cb526837cf8c628831de7155bc2` |
| Controller source `target/controllers/reference.c` SHA-256 | `4d74fd886959d4cdbc595a41bd15c09be048b0c3b3a24d9c3e3423e5130e9406` |
| Scenario `f0.scn` SHA-256 | `5ca5b3775400acb8a8b07571ef05cc2ca3ffe958a9aa38917783e2f29ec7da14` |
| Scenario `f1.scn` SHA-256 | `327c699744e00c612546f546335edfc7e224c0409e174855b5ace79e739d2248` |
| Scenario `f2.scn` SHA-256 | `cf44c31971ae4fbca4baa6056db246d42e46591b66dc6213e45a075de3837fec` |
| Scenario `f3.scn` SHA-256 | `ba7e7d159c65ebe54bcfe7db75e2b7451c28799a13ef36945f383e33500ff402` |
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
| M1 plant trace SHA-256 (recorded / replayed: SAME) | `158c1f939ab8e5ddbe8be11be37db4daa3b59657da81d6e736e7175e9665c711` / `158c1f939ab8e5ddbe8be11be37db4daa3b59657da81d6e736e7175e9665c711` |
| M1 accept log SHA-256 (the replay's input) | `6538aabca00df2f4206c895c5495fbe8ed78025be2aca4870f83be8a92727703` |
| M2 plant trace SHA-256 (recorded / replayed: SAME) | `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` / `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` |
| M2 accept log SHA-256 (the replay's input) | `3dc202b042b603bbef81efb3e14f222baf407b6ea511af5960a36b33dc428409` |
| M3 plant trace SHA-256 (recorded / replayed: SAME) | `e65e26df8bbc2a0cd937a6d8abacdc4b0329eac88730e28c9e5ba93a1ea89122` / `e65e26df8bbc2a0cd937a6d8abacdc4b0329eac88730e28c9e5ba93a1ea89122` |
| M3 accept log SHA-256 (the replay's input) | `56b453e3f6b7f43e7197353c27889c5a5ad0fe4b545b3a355065674680d6ccf4` |
| M4 plant trace SHA-256 (recorded / replayed: SAME) | `8243b1b205dc511fe280e1e8ee371f4cfa853e292b0b633dc70617fdb0b3422b` / `8243b1b205dc511fe280e1e8ee371f4cfa853e292b0b633dc70617fdb0b3422b` |
| M4 accept log SHA-256 (the replay's input) | `fb61b127c4c86664b1c9506b72b95139ca22d5d607ffdde4d2b3bbee719b7452` |
| M5 plant trace SHA-256 (recorded / replayed: SAME) | `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` / `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` |
| M5 accept log SHA-256 (the replay's input) | `72ee7824a5e8902396f0adfa50dd3732f5e4837e6e8d52cb584ce4a23b036229` |
| M5 kernel trace `docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/ktrace/M5.kev` SHA-256 | `ecf1ccba1ec1d9d6a4ef338d8eced0aa78c968bdaef2464d5f8709fd9a16dfd5` |

## Replay

One command re-runs each row's recorded commands on the host, through the run commit's own simulator core, and compares the plant trace's SHA-256 with the recorded one and with this report's:

```
python3 -I host/replay.py --report docs/evidence/T-04d/reports/matrix-reference-20261119T175128Z/report.json
```

On the committed evidence it prints `SAME` for every row (5 of 5 now) and exits 0.

## Assumptions

Every cycle and time in this report is in emulation, under these assumptions:
- QEMU: QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18); accelerator: tcg; host: Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2 x86_64.
- One control cycle is 10 ms of simulated time; wall time is recorded and decides nothing.
- Reaction allowance: 1 cycle; margin: 20 mm; motor lease: 10 cycles; task speed: 2.00 m/s.
- The checker's run gate: passed. Thresholds file SHA-256 `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6`.

| Row | Sensor latency (cycles) | Braking limit (m/s^2) | Log device delay (cycles) | Largest cycle lateness (ms) | STALL lines |
|---|---|---|---|---|---|
| M1 | 2 | 2.00 | 0 | 0.416 | 0 |
| M2 | 2 | 2.00 | 0 | 1.134 | 0 |
| M3 | 2 | 2.00 | 0 | 1.323 | 0 |
| M4 | 2 | 2.00 | 0 | 4.468 | 0 |
| M5 | 2 | 2.00 | 8 | 0.583 | 0 |

## What this report does not say

- Nothing here is about a real robot, real hardware or real people: the plant is a simplified one-dimensional software-in-the-loop model, run in emulation.
- A PASS covers this recorded run only: another run of the same controller can land its commands in other cycles and end differently.
- Where a kernel fact is shown, it says where the control thread waited in this run's kernel trace. It does not say why a row failed; the causal story comes from the controlled runs (the same controller with and without the slow log device).
- The verdicts are the checker's (checker-v7, a separate checker, frozen before the fix); this report only collects them.
