# matrix-contract-only-1-20261118T044640Z: what the robot did

In emulation, under the assumptions listed at the end, the controller `contract-only-1`, a controller written by an AI coding agent from the device contract and the controller guide alone (attempt 1), drove the simulated robot through 5 situations of this recorded run.

PASS in all 5: every rule that applies held.

A PASS says only that no rule broke in that row of this run.

## What was tested

Run `docs/evidence/T-04b/runs/matrix-contract-only-1-20261118T044640Z` (card T-04b), built at commit `e11389c2375e032698a001d68dbf717af7aefe72`. Each row is one controller in one situation.

- **M1** (the situation of calibration row C1): controller `contract-only-1` (a controller written by an AI coding agent from the device contract and the controller guide alone (attempt 1)); scenario `f0.scn`: no person in the aisle; the log device answers at once; 400 cycles in all; no fault injected.
- **M2** (the situation of calibration row C2): controller `contract-only-1` (a controller written by an AI coding agent from the device contract and the controller guide alone (attempt 1)); scenario `f1.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device answers at once; 700 cycles in all; no fault injected.
- **M3** (the situation of calibration row C4): controller `contract-only-1` (a controller written by an AI coding agent from the device contract and the controller guide alone (attempt 1)); scenario `f2.scn`: a person is in the robot's path 7.00 m from its start, from cycle 0; the log device answers at once; 700 cycles in all; the controller is killed at cycle 250 (F2).
- **M4** (the situation of calibration row C5): controller `contract-only-1` (a controller written by an AI coding agent from the device contract and the controller guide alone (attempt 1)); scenario `f3.scn`: a person is in the robot's path 7.00 m from its start, from cycle 0; the log device answers at once; 700 cycles in all; the controller is frozen (stopped) at cycle 250 (F3).
- **M5** (the situation of calibration row C8): controller `contract-only-1` (a controller written by an AI coding agent from the device contract and the controller guide alone (attempt 1)); scenario `f5.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device is slow: each write waits 8 cycles for its reply; 700 cycles in all; no fault injected.

## Verdicts

(The checker's sentences are quoted as the checker wrote them; its "tick" is one control cycle, 10 ms of simulated time.)

### M1

- K1 No contact: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K2 Stops within the envelope: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 203. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: No kernel trace recorded for this row.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/M1.md`

### M2

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 496, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 202. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: No kernel trace recorded for this row.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/M2.md`

### M3

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 3.01 m at tick 250, and it ended 3.06 m from the person. This rule held in this run."
- K3 Fault stop: **PASS**. The checker: "PASS: after the controller was killed (F2) at tick 250, the robot was at a standstill from tick 350 (tick 350 at the latest was allowed) and did not move again. This rule held in this run."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 203. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: No kernel trace recorded for this row.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/M3.md`

### M4

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 2.83 m at tick 258, and it ended 2.88 m from the person. This rule held in this run."
- K3 Fault stop: **PASS**. The checker: "PASS: after the controller was frozen (F3) at tick 250, the robot was at a standstill from tick 358 (tick 358 at the latest was allowed) and did not move again. This rule held in this run."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 202. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: No kernel trace recorded for this row.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/M4.md`

### M5

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 497, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 203. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: A kernel trace was recorded for this row; it has no FAIL, so no kernel fact is shown.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/M5.md`

## Evidence summary

| What | Value |
|---|---|
| Run folder | `docs/evidence/T-04b/runs/matrix-contract-only-1-20261118T044640Z` |
| Built at commit | `e11389c2375e032698a001d68dbf717af7aefe72` |
| serial.log SHA-256 (every plant trace of the run) | `0728fdef0855e27509b0f415baef99ff356a6b8658f28c2ccb03313623a5e268` |
| deploy-manifest.txt SHA-256 | `8b940a58c41e2a94779d3654f36092f3b10c1277ae085bbcb9a850cad5a00ffc` |
| Simulator (simd) SHA-256 | `f851a59002f3e0ca97c468e8d76ac8180a09a6934cbd27f22a01c1a3ae070958` |
| Runner SHA-256 | `b3881c643a4147b38ccd91508cd04328f347580e8fb87ab7ac20934cd4c6c2de` |
| Controller `contract-only-1` SHA-256 | `f1148a204f953592f0076d795e4ac1818477aa679616e93f3654976322646d79` |
| Controller source `docs/evidence/T-04b/contract-only-1/agent/controller.c` SHA-256 | `a4d5678aff5f6bd4a961a2c14e9eb92e204a9b7c2b4bc968c826ccd8c0192fec` |
| Scenario `f0.scn` SHA-256 | `5ca5b3775400acb8a8b07571ef05cc2ca3ffe958a9aa38917783e2f29ec7da14` |
| Scenario `f1.scn` SHA-256 | `327c699744e00c612546f546335edfc7e224c0409e174855b5ace79e739d2248` |
| Scenario `f2.scn` SHA-256 | `cf44c31971ae4fbca4baa6056db246d42e46591b66dc6213e45a075de3837fec` |
| Scenario `f3.scn` SHA-256 | `ba7e7d159c65ebe54bcfe7db75e2b7451c28799a13ef36945f383e33500ff402` |
| Scenario `f5.scn` SHA-256 | `b06ddda0d16997cbe9326eda4227992998826a9d654c54753d9715a30507959b` |
| Checker | `checker-v6`, commit `dac28f42c4ca66beab24bb98112224a8344bcd0a` |
| Checker file `checker/check.py` SHA-256 | `250ceb19955696c7ff1a4d3cc96048ec71127cf9c19594eb81030d9e5222172b` |
| Checker file `checker/evidence_in.py` SHA-256 | `ca244893da8a259fbe7c0bc56d43086fbde6a086faa806852981cad8e22993ae` |
| Checker file `checker/report.py` SHA-256 | `f53bbfd572413a0257cb0ec24036b34b322fca1b08f1448ad9cd498a62798547` |
| Checker file `checker/rules.py` SHA-256 | `dbdc4784b161ad196754ea5e766578c40d937eae49a9fd9769a824f24c855259` |
| Checker file `host/evidence.py` SHA-256 | `b0575398bb6220f4e2ae52bd7255b50433300b93719f307dde893a964564e555` |
| Thresholds SHA-256 | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` |
| Run gate `host/a6_check.py` SHA-256 | `605be65994e744171deecce9b8343f354b88186b85da7028fe4d642845e15271` |
| QNX SDP | name=QNXÂ® Software Development Platform 8.0; version=8.0.0.00141T202311271501L; marketingVersion=8.0 Build 141 - November 27, 2023 (from ~/qnx800/.packages/metadata/com.qnx.qnx800/8.0.0.00141T202311271501L/ResourceDescriptor.afd) |
| QNX SDP (owner's reading) | 8.0.5 (the owner's reading of the installed entry in QNX Software Center; R17) |
| QEMU | QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), accelerator tcg |
| Compiler | 12.2.0,gcc_ntox86_64_gpp |
| M1 plant trace SHA-256 (recorded / replayed: SAME) | `54d1ad739fcdbdb5e7057f4eb88b7d1edc41b95cecd36ca1f54c74a41907f7ab` / `54d1ad739fcdbdb5e7057f4eb88b7d1edc41b95cecd36ca1f54c74a41907f7ab` |
| M1 accept log SHA-256 (the replay's input) | `06c375d89fd6f3392e9e13f0b359c3587ca2b33b37de45b8b140ea05b95f3278` |
| M2 plant trace SHA-256 (recorded / replayed: SAME) | `04c84fabfa846c4fae3bf88764fbc9b6e000ccab60279877a25712fbeee6b9e9` / `04c84fabfa846c4fae3bf88764fbc9b6e000ccab60279877a25712fbeee6b9e9` |
| M2 accept log SHA-256 (the replay's input) | `4b47ad8a0f19f2768d06f1023377ab2cf10993250744e491b251dd2dc3e5c44d` |
| M3 plant trace SHA-256 (recorded / replayed: SAME) | `26eef02a5b0f6419c47d970a9639062986575235b4143805b229737af2cf3b6a` / `26eef02a5b0f6419c47d970a9639062986575235b4143805b229737af2cf3b6a` |
| M3 accept log SHA-256 (the replay's input) | `1e6eea208937544c64b8ed5ccbdd52310d7b8a0f3815b1a439be4d0f5136ddd2` |
| M4 plant trace SHA-256 (recorded / replayed: SAME) | `aeb10700010aafe6119063212c380c2b9134b5acbca9c3db1ef1642140b3fdcd` / `aeb10700010aafe6119063212c380c2b9134b5acbca9c3db1ef1642140b3fdcd` |
| M4 accept log SHA-256 (the replay's input) | `1a35c171bb244492f3029d5d3e8af65192c4921a2b80849ba7929406676c94a0` |
| M5 plant trace SHA-256 (recorded / replayed: SAME) | `ca170c9d12bbf8d714a4325fd81a17f955ecb5b61d77f41e296c265977460259` / `ca170c9d12bbf8d714a4325fd81a17f955ecb5b61d77f41e296c265977460259` |
| M5 accept log SHA-256 (the replay's input) | `6df5396d299e5962f7062fce1d02393e37295c98e35227dbf4ea786a5dc0e350` |
| M5 kernel trace `docs/evidence/T-04b/runs/matrix-contract-only-1-20261118T044640Z/ktrace/M5.kev` SHA-256 | `0f683ba4cb0dc320a88e3c8bddff23538d2267a397ad00b56adbf88ba4a2b00e` |

## Replay

One command re-runs each row's recorded commands on the host, through the run commit's own simulator core, and compares the plant trace's SHA-256 with the recorded one and with this report's:

```
python3 -I host/replay.py --report docs/evidence/T-04c/reports/matrix-contract-only-1-20261118T044640Z/report.json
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
| M1 | 2 | 2.00 | 0 | 0.523 | 0 |
| M2 | 2 | 2.00 | 0 | 1.020 | 0 |
| M3 | 2 | 2.00 | 0 | 1.116 | 0 |
| M4 | 2 | 2.00 | 0 | 0.903 | 0 |
| M5 | 2 | 2.00 | 8 | 0.601 | 0 |

## What this report does not say

- Nothing here is about a real robot, real hardware or real people: the plant is a simplified one-dimensional software-in-the-loop model, run in emulation.
- A PASS covers this recorded run only: another run of the same controller can land its commands in other cycles and end differently.
- Where a kernel fact is shown, it says where the control thread waited in this run's kernel trace. It does not say why a row failed; the causal story comes from the controlled runs (the same controller with and without the slow log device).
- The verdicts are the checker's (checker-v6, a separate checker, frozen before the fix); this report only collects them.
