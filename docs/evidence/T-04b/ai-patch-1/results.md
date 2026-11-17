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

**Attempt 1: its logging never reached the log device in the lab: its connect to the pipe manager was refused
(EPERM).**
- **Where it is seen:** M5's kernel trace (`r138-item3.md`). The plant's records show no log open but not why (and the
  controller's own output stays in the guest, R50 Q16). The controller never created its log thread.
- **The cause, CONFIRMED by the QNX 8.0 documentation and the frozen policy text** (`r139-eperm.md`; no run):
  - the controller's type `default__ctl` has no rule to connect to a channel of the pipe manager's type
    (`lab-policy.txt:105-114`; no `channel_connect` for it, no `:channel connect` rule in the file);
  - QNX lets a process connect, without such a rule, only to channels of type `default`;
  - the pipe manager's channel is of its own type, `pipe_t`.
- **UNVERIFIED:**
  - that this refused connect is the one inside its `pipe()`, so that `start_diagnostics()` returned at
    `plain.c:66-67`;
  - why three spawn-time connects to devb-eide were allowed (`r139-eperm.md`).

The agent's transcript shows its own unit tests passing on its own Linux build, against its own fakes of the devices;
that says nothing about the lab.

(Wording corrected under R138 #4, after 7b2170e: the earlier text said the agent's Linux build ran "with logging
working" and that the trace was not decoded.)

## Finding F-2 (R139 #3): a controller may use only the lab's devices
"A controller may use only the lab's devices; the security policy refuses other system services (for example pipe()
fails with EPERM)."
- **Where it comes from:** attempt 1 (above; `r138-item3.md`, `r139-eperm.md`).
- **The ruling:** the policy stays as frozen, by least privilege: the device contract promises only the lab's devices
  (R139 #1).
- **For later:** an open item for T-04c's README and codelab (`../open-items.md`, OI-1).
- **Unchanged:** the packages (R139 #3), the lab, and this attempt's verdicts.

## What this attempt gives (R109)
No FAIL on a slow-log row: this attempt does not make the AI-scene hazard. It is attempt 1 of up to 3. The lead
ruled it valid (R138 #1).
