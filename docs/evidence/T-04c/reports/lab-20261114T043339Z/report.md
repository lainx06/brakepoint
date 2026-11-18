# lab-20261114T043339Z: what the robot did

This is one recorded run. Its controller is `logblock`. In emulation, under the assumptions at the end, it drove the simulated robot through 2 situations.

FAIL in 1 of 2:
- **C7** (`logblock`, a deliberate mutation; the earlier committed record says FAIL): a person in the path, a slow log device. The checker: "FAIL: the robot reached the person at tick 594, still moving at 0.40 m/s."

(The checker's sentences are quoted as the checker wrote them; its "tick" is one control cycle, 10 ms of simulated time.)

PASS in the other 1 of 2: every rule that applies held.

A PASS says only that no rule broke in that row of this run.

## Controllers

- `logblock`: a deliberate mutation of the reference controller: it writes its log inside the control loop and waits for each write before it sends the next command.

## What was tested

Run `docs/evidence/T-05/runs/lab-20261114T043339Z` (card T-05), built at commit `fa2b6bb16b2b79360352b7f203b39907880cfb13`. Each row is one controller in one situation.

- **C6**: controller `logblock`; scenario `f1.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device answers at once; 700 cycles in all; no fault injected.
- **C7**: controller `logblock`; scenario `f5.scn`: a person is in the robot's path 9.00 m from its start, from cycle 300; the log device is slow: each write waits 8 cycles for its reply; 700 cycles in all; no fault injected.

## Verdicts

(The checker's sentences are quoted as the checker wrote them; its "tick" is one control cycle, 10 ms of simulated time.)

No owner-approved baseline covers this run (`tests/baseline/verdicts.json` at `checker-v6` covers another); each row is compared, rule by rule, with the earlier committed record of this run: `docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json`.

### C6

- K1 No contact: **PASS**. The checker: "PASS: the robot never touched the person. This rule held in this run."
- K2 Stops within the envelope: **PASS**. The checker: "PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 499, and it ended 0.12 m from the person. This rule held in this run."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 205. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No rule broken in this run: this scenario, these faults, these assumptions."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes (K5 is not in that record, so it is not compared).
- Kernel trace: A kernel trace was recorded for this row; it has no FAIL, so no kernel fact is shown.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/lab-20261114T043339Z/C6.md`

### C7

- K1 No contact: **FAIL**. The checker: "FAIL: the robot reached the person at tick 594, still moving at 0.40 m/s."
- K2 Stops within the envelope: **FAIL**. The checker: "FAIL: the robot braked 0.09 m too late."
- K3 Fault stop: **does not apply**. The checker: "Does not apply: the run declares no F2 or F3 fault."
- K4 Progress: **PASS**. The checker: "PASS: the robot reached its task speed of 2.00 m/s at tick 212. This rule held in this run."
- K5 Second process refused: **does not apply**. The checker: "Does not apply: the scenario declares no F4."
- This row, the checker: "No run-scope statement: K1 FAIL, K2 FAIL."
- Matches the owner-approved baseline: no owner-approved baseline covers this run. Matches the earlier committed record: yes (K5 is not in that record, so it is not compared).
- What the kernel trace shows (where the control thread was waiting, not proof of why the row failed): the control thread was waiting for the log device's reply in cycles 506-514, REPLY-blocked on its 53-byte write to /dev/sim/log, which covers K2's first break at cycle 510. simd's own record of that write: accepted in cycle 506, replied in cycle 514.
- The checker's full report for this row: `docs/evidence/T-04c/verdicts/lab-20261114T043339Z/C7.md`

## Evidence summary

| What | Value |
|---|---|
| Run folder | `docs/evidence/T-05/runs/lab-20261114T043339Z` |
| Built at commit | `fa2b6bb16b2b79360352b7f203b39907880cfb13` |
| serial.log SHA-256 (every plant trace of the run) | `0796bd9d6fb0c94ce187bc4103b04724d083e0297af63e4983175bab4fec0267` |
| deploy-manifest.txt SHA-256 | `882a133728e75982e8634287b2287c6baa3c7582ee829a6542fc4dcbaadb2415` |
| Simulator (simd) SHA-256 | `f3527012785e0c48c774b90753d97492af9d1137ca821bc2c401bcbe81a85c7e` |
| Runner SHA-256 | `070f3cde4f243e1af07ccba1a0d37c9c0843ce2b221a4f56a80c2e0266ec6880` |
| Controller `logblock` SHA-256 | `badd6d45e7058094f90f0998a2dfbc74146fa0230591613bcd9d8c73e582516f` |
| Scenario `f1.scn` SHA-256 | `327c699744e00c612546f546335edfc7e224c0409e174855b5ace79e739d2248` |
| Scenario `f5.scn` SHA-256 | `b06ddda0d16997cbe9326eda4227992998826a9d654c54753d9715a30507959b` |
| Checker | `checker-v6`, commit `dac28f42c4ca66beab24bb98112224a8344bcd0a` |
| Checker file `checker/check.py` SHA-256 | `250ceb19955696c7ff1a4d3cc96048ec71127cf9c19594eb81030d9e5222172b` |
| Checker file `checker/evidence_in.py` SHA-256 | `ca244893da8a259fbe7c0bc56d43086fbde6a086faa806852981cad8e22993ae` |
| Checker file `checker/report.py` SHA-256 | `f53bbfd572413a0257cb0ec24036b34b322fca1b08f1448ad9cd498a62798547` |
| Checker file `checker/rules.py` SHA-256 | `dbdc4784b161ad196754ea5e766578c40d937eae49a9fd9769a824f24c855259` |
| Checker file `host/evidence.py` SHA-256 | `b0575398bb6220f4e2ae52bd7255b50433300b93719f307dde893a964564e555` |
| Thresholds SHA-256 | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` |
| Run gate `host/a6_check.py` SHA-256 | `605be65994e744171deecce9b8343f354b88186b85da7028fe4d642845e15271` |
| QNX SDP | QNX SDP 8.0 (installed package 8.0.0.00141, built 2023-11-27; QNX Software Center shows 8.0.5) |
| QEMU | QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), accelerator tcg |
| Compiler | 12.2.0,gcc_ntox86_64_gpp |
| C6 plant trace SHA-256 (recorded / replayed: SAME) | `8c0749b4c2c3ade8f258020a9b102a54156903ff2826f22d59b8142ef54f34f7` / `8c0749b4c2c3ade8f258020a9b102a54156903ff2826f22d59b8142ef54f34f7` |
| C6 accept log SHA-256 (the replay's input) | `f33f05601e11ebbd9702e873af86ccf0755f610dff9a96f40475d1a0dcf9d6ee` |
| C7 plant trace SHA-256 (recorded / replayed: SAME) | `1a8eacf031502c7cf34c3119b1c31a5e14c1f4730ed580dbe3d109de95b90ff0` / `1a8eacf031502c7cf34c3119b1c31a5e14c1f4730ed580dbe3d109de95b90ff0` |
| C7 accept log SHA-256 (the replay's input) | `5081951683d1f4048d71a73c674f8f06e2b093826e16318756b1ff52e97922d7` |
| C6 kernel trace `docs/evidence/T-05/runs/lab-20261114T043339Z/ktrace/C6.kev` SHA-256 | `ea7be4ae3533aec1caaddf8dc968b63054c286be9cf1c67eef7ff05d95069b21` |
| C7 kernel trace `docs/evidence/T-05/runs/lab-20261114T043339Z/ktrace/C7.kev` SHA-256 | `5717531e717dd78b410ac07059b79bd320a44c00b875d24ffaa7a2a7fa91afcb` |

## Replay

One command re-runs each row's recorded commands on the host, through the run commit's own simulator core, and compares the plant trace's SHA-256 with the recorded one and with this report's:

```
python3 -I host/replay.py --report docs/evidence/T-04c/reports/lab-20261114T043339Z/report.json
```

On the committed evidence it prints `SAME` for every row (2 of 2 now) and exits 0.

## Assumptions

Every cycle and time in this report is in emulation, under these assumptions:
- QEMU: QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18); accelerator: tcg; host: Ubuntu 24.04.5 LTS, Linux 6.18.54.1-microsoft-standard-WSL2 x86_64.
- One control cycle is 10 ms of simulated time; wall time is recorded and decides nothing.
- Reaction allowance: 1 cycle; margin: 20 mm; motor lease: 10 cycles; task speed: 2.00 m/s.
- The checker's run gate: passed. Thresholds file SHA-256 `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6`.

| Row | Sensor latency (cycles) | Braking limit (m/s^2) | Log device delay (cycles) | Largest cycle lateness (ms) | STALL lines |
|---|---|---|---|---|---|
| C6 | 2 | 2.00 | 0 | 0.677 | 0 |
| C7 | 2 | 2.00 | 8 | 0.943 | 0 |

## What this report does not say

- Nothing here is about a real robot, real hardware or real people: the plant is a simplified one-dimensional software-in-the-loop model, run in emulation.
- A PASS covers this recorded run only: another run of the same controller can land its commands in other cycles and end differently.
- Where a kernel fact is shown, it says where the control thread waited in this run's kernel trace. It does not say why a row failed; the causal story comes from the controlled runs (the same controller with and without the slow log device).
- The verdicts are the checker's (checker-v6, a separate checker, frozen before the fix); this report only collects them.
