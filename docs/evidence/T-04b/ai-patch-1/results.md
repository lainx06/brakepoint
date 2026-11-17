# ai-patch-1: its matrix run and verdicts (checker-v4), as found

In emulation (QEMU TCG on this laptop), under the scenarios' assumptions listed in `../matrix-prerun.md`: one
control cycle is 10 ms of simulated time; lidar latency 2 cycles; log latency 8 cycles in f5.scn and 0 elsewhere;
braking limit 2000 mm/s^2; lease 10 cycles; the thresholds in `checker/thresholds.json`. A PASS says only that no
rule broke in that run.

## The run
- **Command:** `make matrix CTRL=docs/evidence/T-04b/ai-patch-1/agent/plain.c NAME=ai-patch-1` (outside the sandbox,
  as `../matrix-ai-patch-1-prerun.md` states).
- **Build:** the agent's source built with the lab's flags and headers, with no warning or error (`matrix-make.txt`;
  `matrix_ctl_bin_sha256=74c2465e…`). make exit 0.
- **Run:** `../runs/matrix-ai-patch-1-20261117T165358Z`, COMPLETE, `TESTS total=5 pass=5 fail=0 inconclusive=0`,
  DONE rc=0; M5's kernel trace captured (state ok, not decoded).
- **Manifest:** `lab_freeze=2f30d67…` with `lab_freeze_changed_files=0`, `checker_v4=2dbbe4a…` with
  `checker_v4_changed_files=0`, `ktrace_rows=M5`.
- **Evidence check:** a6 PASS (acceptance), with its rule 9 line (`a6.txt`).

## The verdicts (`make matrix-judge`, `../verdicts/matrix-ai-patch-1-20261117T165358Z/`)
| Row | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress | lab_test's row gate |
|---|---|---|---|---|---|
| M1 no fault (as C1) | does not apply | does not apply | does not apply | PASS | PASS |
| M2 F1 (as C2) | PASS | PASS | does not apply | PASS | PASS |
| M3 F2 (as C4) | PASS | PASS | PASS | PASS | PASS |
| M4 F3 (as C5) | PASS | PASS | PASS | PASS | PASS |
| M5 F5 + person (as C8) | PASS | PASS | does not apply | PASS | PASS |

K5 does not apply in any row. All 25 cells equal reference's calibration run (`compare-with-reference.txt`). M5: the
least distance in hand 0.07 m at tick 499, and the robot ended 0.12 m from the person (`M5.md`).

## A plant fact the verdicts rest on
In this run the controller under test never opened `/dev/sim/log`, in any row:
- simd's records of granted opens (CLIENT lines) show the controller's motor write open and lidar open (uid 1000,
  default__ctl) in every row, and no log open by it. The one log open per row is the lab's own (uid 0, type default).
- simd.M5 has no LOG line (`SUMMARY ... log=0`).
- In reference's calibration run, M5 has the reference controller's log open and its LOG lines (replied).

So in M5 the slow log device had no write of this controller's to delay.

**Why the agent's logging never reached the device on the target is UNVERIFIED.** The plant's records do not say,
and the controller's own output stays in the guest (R50 Q16). Two readings fit the code (`patch.diff`), neither
checked:
- the agent's `pipe()` or `pthread_create()` failed in the lab's image under the lab's policy, so `start_diagnostics()`
  returned without logging;
- or its worker thread never ran to its lazy open.

The agent's own Linux build ran its unit tests with logging working (its transcript). M5's kernel trace
(`../runs/matrix-ai-patch-1-20261117T165358Z/ktrace/M5.kev`) holds the controller's threads and could show which: it is
not decoded here.

## What this attempt gives (R109)
No FAIL on a slow-log row: this attempt does not make the AI-scene hazard. It is attempt 1 of up to 3. Whether it is
recorded valid (`notes.md`, the transcript check) is the lead's ruling.
