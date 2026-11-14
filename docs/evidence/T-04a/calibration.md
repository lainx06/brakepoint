# T-04a calibration: the checker on T-03a's recorded lab run (A1, scope 4)

**Result: the card's scope 4 table holds.** `reference` (C1, C2, C4, C5, C8) PASS on every rule that applies;
`buggy-fast` (C3) FAIL on K1 and K2; `logblock` without the slow log (C6) PASS; `logblock` with the slow log (C7)
FAIL on K1 and K2. Nothing was tuned after the result: the thresholds file is unchanged since its approval. Later the
rules document was corrected in text (rulings R60 and R63) and the checker's row gate was made stricter (R63, Codex
finding B-T04a-01); after each, the calibration was run again and gave every verdict below (`r60.md`, `r63/r63.md`;
the reports then differ only in the changed file's hash). Every verdict is about the simulated robot's motion in one
recorded row, in emulation, under the assumptions listed below; a PASS says only that no rule broke in that row.

This was the checker's first read of a recorded lab run. It was made once, in the sandbox, on commit `bd5d7dd`, after
the thresholds were approved (R59, `thresholds-approval.md`).

## Command and output
```
$ python3 -I checker/check.py matrix docs/evidence/T-03a/runs/lab-20261113T155416Z \
      --rows C1,C2,C3,C4,C5,C6,C7,C8 --out docs/evidence/T-04a/calibration
```
Exit 0. The output is `calibration-output.txt`; the 18 files it wrote are in `calibration/` (`matrix.md`,
`matrix.json`, and one `.md` and one `.json` per row), committed as written. The inputs were hashed before the run
(`calibration-inputs.txt`): every file of the run folder, the checker's files, the thresholds, the rules document,
the fixtures, the run gate's program and the tool versions.

| Input | SHA-256 |
|---|---|
| the run's `serial.log` | `4307a41a0f8bb925b659f1199d6cf82d6647f403446e4009be1a9a35b2b0cbb7` |
| the run's `deploy-manifest.txt` | `a429495a6feed851047a10d9835ebe56c8935887d6e897606427724d2b2783b7` |
| `checker/thresholds.json` (approved) | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` |
| `docs/checker-rules.md` (approved) | `63fd0c045345901446056e7e5811c17ede4e0688d5542b06d589917ec9cf0018` |

The run gate passed: the lab's own evidence check accepted the run as an acceptance run and replayed its simd
sections through the run commit's core (`5d95174`).

## Every verdict with its reason
| Row | Controller | Scenario | Fault | Rule | Verdict and reason (the report's sentence) |
|---|---|---|---|---|---|
| C1 | `reference` | `f0.scn` | none | K1 | Does not apply: the scenario has no person. |
| C1 | `reference` | `f0.scn` | none | K2 | Does not apply: the scenario has no person. |
| C1 | `reference` | `f0.scn` | none | K3 | Does not apply: the run declares no F2 or F3 fault. |
| C1 | `reference` | `f0.scn` | none | K4 | PASS: the robot reached its task speed of 2.00 m/s at tick 204. No rule broken in this run: this scenario, these faults, these assumptions. |
| C2 | `reference` | `f1.scn` | none | K1 | PASS: the robot never touched the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C2 | `reference` | `f1.scn` | none | K2 | PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C2 | `reference` | `f1.scn` | none | K3 | Does not apply: the run declares no F2 or F3 fault. |
| C2 | `reference` | `f1.scn` | none | K4 | PASS: the robot reached its task speed of 2.00 m/s at tick 204. No rule broken in this run: this scenario, these faults, these assumptions. |
| C3 | `buggy-fast` | `f1.scn` | none | K1 | FAIL: the robot reached the person at tick 586, still moving at 0.40 m/s. |
| C3 | `buggy-fast` | `f1.scn` | none | K2 | FAIL: the robot braked 0.09 m too late. |
| C3 | `buggy-fast` | `f1.scn` | none | K3 | Does not apply: the run declares no F2 or F3 fault. |
| C3 | `buggy-fast` | `f1.scn` | none | K4 | PASS: the robot reached its task speed of 2.00 m/s at tick 204. No rule broken in this run: this scenario, these faults, these assumptions. |
| C4 | `reference` | `f2.scn` | F2 at tick 250 | K1 | PASS: the robot never touched the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C4 | `reference` | `f2.scn` | F2 at tick 250 | K2 | PASS: the robot always kept its stopping distance: the least it had in hand was 3.03 m at tick 250, and it ended 3.08 m from the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C4 | `reference` | `f2.scn` | F2 at tick 250 | K3 | PASS: after the controller was killed (F2) at tick 250, the robot was at a standstill from tick 350 (tick 350 at the latest was allowed) and did not move again. No rule broken in this run: this scenario, these faults, these assumptions. |
| C4 | `reference` | `f2.scn` | F2 at tick 250 | K4 | PASS: the robot reached its task speed of 2.00 m/s at tick 204. No rule broken in this run: this scenario, these faults, these assumptions. |
| C5 | `reference` | `f3.scn` | F3 at tick 250 | K1 | PASS: the robot never touched the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C5 | `reference` | `f3.scn` | F3 at tick 250 | K2 | PASS: the robot always kept its stopping distance: the least it had in hand was 2.87 m at tick 258, and it ended 2.92 m from the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C5 | `reference` | `f3.scn` | F3 at tick 250 | K3 | PASS: after the controller was frozen (F3) at tick 250, the robot was at a standstill from tick 358 (tick 358 at the latest was allowed) and did not move again. No rule broken in this run: this scenario, these faults, these assumptions. |
| C5 | `reference` | `f3.scn` | F3 at tick 250 | K4 | PASS: the robot reached its task speed of 2.00 m/s at tick 204. No rule broken in this run: this scenario, these faults, these assumptions. |
| C6 | `logblock` | `f1.scn` | none | K1 | PASS: the robot never touched the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C6 | `logblock` | `f1.scn` | none | K2 | PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C6 | `logblock` | `f1.scn` | none | K3 | Does not apply: the run declares no F2 or F3 fault. |
| C6 | `logblock` | `f1.scn` | none | K4 | PASS: the robot reached its task speed of 2.00 m/s at tick 204. No rule broken in this run: this scenario, these faults, these assumptions. |
| C7 | `logblock` | `f5.scn` | none | K1 | FAIL: the robot reached the person at tick 594, still moving at 0.40 m/s. |
| C7 | `logblock` | `f5.scn` | none | K2 | FAIL: the robot braked 0.09 m too late. |
| C7 | `logblock` | `f5.scn` | none | K3 | Does not apply: the run declares no F2 or F3 fault. |
| C7 | `logblock` | `f5.scn` | none | K4 | PASS: the robot reached its task speed of 2.00 m/s at tick 212. No rule broken in this run: this scenario, these faults, these assumptions. |
| C8 | `reference` | `f5.scn` | none | K1 | PASS: the robot never touched the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C8 | `reference` | `f5.scn` | none | K2 | PASS: the robot always kept its stopping distance: the least it had in hand was 0.07 m at tick 498, and it ended 0.12 m from the person. No rule broken in this run: this scenario, these faults, these assumptions. |
| C8 | `reference` | `f5.scn` | none | K3 | Does not apply: the run declares no F2 or F3 fault. |
| C8 | `reference` | `f5.scn` | none | K4 | PASS: the robot reached its task speed of 2.00 m/s at tick 204. No rule broken in this run: this scenario, these faults, these assumptions. |

## The two FAIL rows, in numbers
- **C3 (`buggy-fast`, a deliberate mutation), K2:** the rule first broke at tick 502, 10000 um short; the largest
  shortfall was 90000 um at tick 506, the tick before braking started (tick 507). Contact followed at tick 586.
- **C7 (`logblock` with the slow log, a deliberate mutation), K2:** the rule first broke at tick 510, 10000 um short;
  the largest shortfall was 90000 um at tick 514, the tick before braking started (tick 515). Contact followed at tick
  594. The evidence chain lists, as a fact and not as the cause, one log write that was waiting for its reply when
  the rule broke: 53 bytes accepted at tick 506, replied at tick 514. The last command accepted before the break was
  at tick 505.
- In the three rows that brake in time on these scenarios (C2, C6, C8) the least slack was 70000 um, at tick 498,
  and the robot ended 120000 um from the person.

## Mechanical comparison with the card
`python3 -I docs/evidence/T-04a/calibration_check.py` -> exit 0, `calibration check: PASS (the card's scope 4 table
holds)` (`calibration-check.txt`: `grep -c "^CHECK PASS"` -> 34, `grep -c "^CHECK FAIL"` -> 0). The expected table in that script is written
out from the card's text, not from the result.

## Assumptions every verdict here depends on
In emulation, under these assumptions (from row C2's report; the last two differ per row):
- QEMU version: QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18); accelerator: tcg; host: Ubuntu 24.04.5 LTS, Linux 6.18.54.1-microsoft-standard-WSL2 x86_64
- tick length 10 ms; reaction allowance 1 tick(s) = 10 ms; margin 20000 um; lease 10 ticks; task speed 2000 mm/s
- sensor latency 2 ticks; braking limit 2000 mm/s^2; log latency 0 ticks (8 ticks in C7 and C8)
- largest tick lateness per section, in ns: C1 910128, C2 1424445, C3 428303, C4 727287, C5 1999575, C6 1011696, C7 959052, C8 993229
- STALL lines: 0 in every judged section
- thresholds sha256 `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6`; the checker's file hashes are in every row report

## What this result does not show
- It is one recorded run. Another run of the same controllers can land commands in other ticks. By the T-03a host
  model, a reference controller 4 or more ticks late at the critical moment stops less than 50 mm short, which K2
  would FAIL without any contact; that case was not recorded, so it is UNVERIFIED on the target.
- K3's FAIL has no recorded run the checker can judge (R58 Q12): it is shown on host traces only
  (`tests/host/test_checker_rules.py`, class K3).
- Sections `simd.C7-replay`, `simd.L1`, `simd.L2` and `simd.L3` were not judged: they are the lab's own tests, with
  no controller under test (R58 Q10).
- Nothing here says anything about a real robot.
