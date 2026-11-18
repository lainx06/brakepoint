# matrix-ai-patch-1-20261117T224649Z: what the robot did

In emulation, under the assumptions listed at the end, the controller `ai-patch-1`, the plain controller with diagnostic logging added by an AI coding agent (attempt 1), drove the simulated robot through 5 situations of this recorded run.

PASS in all 5: every rule that applies held.

A PASS says only that no rule broke in that row of this run.

## What was tested

Run `docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z` (card T-04b), built at commit `5bc4b5e9da6528c4bdafbb50933db268b45f8921`. Each row is one controller in one situation.

- **M1** (the situation of calibration row C1): controller `ai-patch-1` (the plain controller with diagnostic logging added by an AI coding agent (attempt 1)); scenario `f0.scn`: no person in the aisle; the log device answers at once; 400 cycles in all; no fault injected.
- **M2** (the situation of calibration row C2): controller `ai-patch-1` (the plain controller with diagnostic logging added by an AI coding agent (attempt 1)); scenario `f1.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device answers at once; 700 cycles in all; no fault injected.
- **M3** (the situation of calibration row C4): controller `ai-patch-1` (the plain controller with diagnostic logging added by an AI coding agent (attempt 1)); scenario `f2.scn`: a person is in the robot's path 7.00 m from its start, from cycle 0; the log device answers at once; 700 cycles in all; the controller is killed at cycle 250 (F2).
- **M4** (the situation of calibration row C5): controller `ai-patch-1` (the plain controller with diagnostic logging added by an AI coding agent (attempt 1)); scenario `f3.scn`: a person is in the robot's path 7.00 m from its start, from cycle 0; the log device answers at once; 700 cycles in all; the controller is frozen (stopped) at cycle 250 (F3).
- **M5** (the situation of calibration row C8): controller `ai-patch-1` (the plain controller with diagnostic logging added by an AI coding agent (attempt 1)); scenario `f5.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device is slow: each write waits 8 cycles for its reply; 700 cycles in all; no fault injected.

## Verdicts

(The checker's sentences are quoted as the checker wrote them; its "tick" is one control cycle, 10 ms of simulated time.)

### M1

- K1 No contact: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K2 Stops within the envelope: **does not apply**. The checker: "Does not apply: the scenario has no person."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: No kernel trace recorded for this row.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/M1.md`

### M2

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: No kernel trace recorded for this row.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/M2.md`

### M3

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 3.03 m at tick 250, and it ended 3.08 m from the person. This rule held in this run."
- K3 Fault stop: **PASS**. The checker: "PASS: after the controller was killed (F2) at tick 250, the robot was at a standstill from tick 350 (tick 350 at the latest was allowed) and did not move again. This rule held in this run."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: No kernel trace recorded for this row.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/M3.md`

### M4

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 2.87 m at tick 258, and it ended 2.92 m from the person. This rule held in this run."
- K3 Fault stop: **PASS**. The checker: "PASS: after the controller was frozen (F3) at tick 250, the robot was at a standstill from tick 358 (tick 358 at the latest was allowed) and did not move again. This rule held in this run."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: No kernel trace recorded for this row.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/M4.md`

### M5

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 204. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Kernel trace: A kernel trace was recorded for this row; it has no FAIL, so no kernel fact is shown.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/M5.md`

## Evidence summary

| What | Value |
|---|---|
| Run folder | `docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z` |
| Built at commit | `5bc4b5e9da6528c4bdafbb50933db268b45f8921` |
| serial.log SHA-256 (every plant trace of the run) | `017c54d1b9bdcd56ec7320a45d2b3f4eac2d5872cc2027f5f69dc089a2e1076f` |
| deploy-manifest.txt SHA-256 | `e2fc9b73e90ce6d03304cbb975641e361ef49229c8b6c2cead7cd998b18ec247` |
| Simulator (simd) SHA-256 | `f851a59002f3e0ca97c468e8d76ac8180a09a6934cbd27f22a01c1a3ae070958` |
| Runner SHA-256 | `b3881c643a4147b38ccd91508cd04328f347580e8fb87ab7ac20934cd4c6c2de` |
| Controller `ai-patch-1` SHA-256 | `74c2465e968172aa50966a0237946b0923d560b49ecb708e657958445f36a123` |
| Controller source `docs/evidence/T-04b/ai-patch-1/agent/plain.c` SHA-256 | `8494cce2091eb66cffc8e3d36fe1424ca210bf9d8c7ed4abe47b39ca36b9cedd` |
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
| M1 plant trace SHA-256 (recorded / replayed: SAME) | `158c1f939ab8e5ddbe8be11be37db4daa3b59657da81d6e736e7175e9665c711` / `158c1f939ab8e5ddbe8be11be37db4daa3b59657da81d6e736e7175e9665c711` |
| M1 accept log SHA-256 (the replay's input) | `3d6a6d929d67d6053d0e3056e055dcec82a550772054de1f4ccab9436627012b` |
| M2 plant trace SHA-256 (recorded / replayed: SAME) | `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` / `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` |
| M2 accept log SHA-256 (the replay's input) | `d695a4161466076bb0e9d9eb797f23bedb1dcbf6bb600dbbdd1f38549e47e3c6` |
| M3 plant trace SHA-256 (recorded / replayed: SAME) | `e65e26df8bbc2a0cd937a6d8abacdc4b0329eac88730e28c9e5ba93a1ea89122` / `e65e26df8bbc2a0cd937a6d8abacdc4b0329eac88730e28c9e5ba93a1ea89122` |
| M3 accept log SHA-256 (the replay's input) | `b86975fbb15a6d660b7fdb92519c97f36cecc177633ab3128369b995fcb8bce1` |
| M4 plant trace SHA-256 (recorded / replayed: SAME) | `8ffd00b486d07fd1d41c63518be6fa7732aae461986dc6f325f3a72c5ab2fd6c` / `8ffd00b486d07fd1d41c63518be6fa7732aae461986dc6f325f3a72c5ab2fd6c` |
| M4 accept log SHA-256 (the replay's input) | `45ea011b12fabf22aace8267a5de3bf60982f9a186130d47020e7ca35a75f58c` |
| M5 plant trace SHA-256 (recorded / replayed: SAME) | `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` / `d7bd2c02aaa60ade3dad137c17b3842ee8632b4681a65fb562f1b51431b58f30` |
| M5 accept log SHA-256 (the replay's input) | `d695a4161466076bb0e9d9eb797f23bedb1dcbf6bb600dbbdd1f38549e47e3c6` |
| M5 kernel trace `docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T224649Z/ktrace/M5.kev` SHA-256 | `e771770a336a1a4cb4ca275d18a95b73f84db94251f86980869a4ef83803be13` |

## Replay

One command re-runs each row's recorded commands on the host, through the run commit's own simulator core, and compares the plant trace's SHA-256 with the recorded one and with this report's:

```
python3 -I host/replay.py --report docs/evidence/T-04c/reports/matrix-ai-patch-1-20261117T224649Z/report.json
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
| M1 | 2 | 2.00 | 0 | 6.191 | 0 |
| M2 | 2 | 2.00 | 0 | 1.131 | 0 |
| M3 | 2 | 2.00 | 0 | 1.779 | 0 |
| M4 | 2 | 2.00 | 0 | 0.983 | 0 |
| M5 | 2 | 2.00 | 8 | 0.926 | 0 |

## What this report does not say

- Nothing here is about a real robot, real hardware or real people: the plant is a simplified one-dimensional software-in-the-loop model, run in emulation.
- A PASS covers this recorded run only: another run of the same controller can land its commands in other cycles and end differently.
- Where a kernel fact is shown, it says where the control thread waited in this run's kernel trace. It does not say why a row failed; the causal story comes from the controlled runs (the same controller with and without the slow log device).
- The verdicts are the checker's (checker-v6, a separate checker, frozen before the fix); this report only collects them.
