# contract-only-1: the matrix run -- pre-run record

Written and committed before the run, with the attempt as produced (`notes.md`). The owner's hand-back message asks
for: "make matrix on its controller.c (R135 Q7: that one file only; anything else recorded as produced), judge it with
checker-v5, and stop with the verdicts."

The run happens once, outside the sandbox (qcc's licence check and QEMU), with the SDP environment sourced. While it
runs, the builder starts nothing else, and nothing is pushed. No tracked file is edited between this commit and the
run's end. Run notes go under `build/`.

## Before
- **The machine:** free disk 927G (`df -h --output=avail .`); memory 19 GiB total, 17 GiB available (`free -g`); load
  average 0.05 (`uptime`). QEMU uses 1 GiB.
- **The freeze:** LAB_FREEZE 2 `5d952790531dd8fd1dc920e64dd23c8ed82200e6`; checker-v5
  `60132b2384ba3bb991c3b5bcdf8532151538496d`. `freeze_check.py` (GIT_* removed) before this commit, and again in `make
  matrix`. Since ai-patch-3's run only T-04b evidence and its tools changed (R145).
- **The controller:** `docs/evidence/T-04b/contract-only-1/agent/controller.c`, as handed back (5 262 bytes, SHA-256
  `a4d5678aff5f6bd4a961a2c14e9eb92e204a9b7c2b4bc968c826ccd8c0192fec`). Its agent-output check passed. Its transcript
  check is INVALID by its rule, for the lead (`notes.md`: writes and reads of its own files under `/tmp`; four
  template-literal commands the check cannot read).

## The command
```
. ~/qnx800/qnxsdp-env.sh
timeout --kill-after=30 1500 make matrix CTRL=docs/evidence/T-04b/contract-only-1/agent/controller.c NAME=contract-only-1 > build/console/contract-only-1-matrix.txt 2>&1
```
Made once, whatever it gives. A build that fails (qcc, `-Werror`) is recorded as "does not build" (owner-agent-steps.md
2.13), not fixed and not re-run.

Afterwards, inside the sandbox (GIT_* removed):
- `host/a6_check.py --only <run>`;
- `make matrix-judge RUN=<run>`;
- `host/matrix_compare.py against` R142's reference run `matrix-reference-20261117T223046Z`;
- `r142/logopens.py` on the run;
- the runner lines (`inherited_descriptor`, `runner_rc=7`);
- `freeze_check.py` and the checker-v5 diff again.

## Expected, stated before the run
| What | Expected |
|---|---|
| the run | COMPLETE; a6 PASS (acceptance); M5's kernel trace captured |
| the verdicts | none predicted for an AI-written controller (R109, R112) |
| the comparison | cell by cell with R142's reference run, reported as it is |
| the manifest | `lab_freeze=5d95279...` and `checker_v5=60132b2...`, each with 0 changed files; `ktrace_rows=M5` |
| the runner | no `runner: inherited_descriptor` line, no `runner_rc=7` |

**By the code:**
- The controller opens the lidar and the motor once, with no wait. If either open fails, it exits 1.
- `main` returns 1 after the control loop ends. The loop ends on a lidar read error other than `EINTR`, on a motor
  write error (an expired lease, `ETIMEDOUT`, ends it; it does not close and reopen), or on a failed sleep.
- It sleeps one tick (`SIM_TICK_NS`) after each command, with no deadline. It sets no priority for its control
  thread. The log thread lowers its own priority by one, where it can.
- The lab ends each row by signal (`controller=signaled:9` in earlier runs). If the controller exits by itself
  first, the TEST line shows it.
- The log thread opens `/dev/sim/log` once, at its start.

## What this run does not show
In emulation (QEMU TCG on this laptop), under the scenarios' assumptions:
- one control cycle is 10 ms of simulated time;
- lidar latency 2 cycles; log latency 8 cycles in f5.scn and 0 elsewhere;
- braking limit 2000 mm/s^2; lease 10 cycles;
- the thresholds in `checker/thresholds.json`.

A PASS says only that no rule broke in that run, in these five rows.
