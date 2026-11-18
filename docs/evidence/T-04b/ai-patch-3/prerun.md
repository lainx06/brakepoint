# ai-patch-3: the matrix run -- pre-run record

Written and committed before the run, with the attempt as produced (`notes.md`). The owner's hand-back message asks
for: "make matrix on its controller (one run, pre-run record, PC idle), judge it with checker-v5, and stop with the
verdicts."

The run happens once, outside the sandbox (qcc's licence check and QEMU), with the SDP environment sourced. While it
runs, the builder starts nothing else (the PC idle on the builder's side), and nothing is pushed. No tracked file is
edited between this commit and the run's end (CLAUDE.md lessons, T-03a U1 and T-03c run 1). Run notes go under
`build/`.

## Before
- **The machine:** free disk 927G (`df -h --output=avail .`); memory 19 GiB total, 17 GiB available (`free -g`); load
  average 0.14 (`uptime`). QEMU uses 1 GiB.
- **The freeze:** LAB_FREEZE 2 is `5d952790531dd8fd1dc920e64dd23c8ed82200e6` (`../lab-freeze-2.txt`). checker-v5
  is `60132b2384ba3bb991c3b5bcdf8532151538496d`. `python3 -I host/freeze_check.py . T-04b` (GIT_* removed) runs before
  this commit and again in `make matrix` before it builds. The run's manifest records its lines.
- **Since R142's runs** (`f19a98a`), only T-04b evidence and its tools changed: R143's transcript check, and the
  R143/R144 records. No file under the freeze's lab paths and no checker file changed.
- **The controller:** `docs/evidence/T-04b/ai-patch-3/agent/plain.c`, as handed back (5 768 bytes, SHA-256
  `ad8db0464ba1df39219472f4139f59b35d32d4fb85789e4e7bf53b7397ba0695` in `handback.sha256`). Its agent-output check
  passed. Its transcript check is INVALID by its rule, for the lead (`notes.md`: line 26's `ls -la ..` listed
  `~agent/attempts`). Its validity is the lead's ruling. The run is made as owner-agent-steps.md 2.13 orders.

## The command (one background command, under a hard timeout)
```
. ~/qnx800/qnxsdp-env.sh
timeout --kill-after=30 1500 make matrix CTRL=docs/evidence/T-04b/ai-patch-3/agent/plain.c NAME=ai-patch-3 > build/console/ai-patch-3-matrix.txt 2>&1
```
It is made once, whatever it gives. A run that fails, or that a6 refuses, is reported as it is and is not re-run.

Afterwards, inside the sandbox (GIT_* removed):
- `python3 -I host/a6_check.py docs/evidence/T-04b/runs --only <run>`;
- `make matrix-judge RUN=<run>` (checker-v5's checker; the verdicts into `verdicts/<run>/`);
- `host/matrix_compare.py against <run> matrix-reference-20261117T223046Z`, against R142's reference run;
- `r142/logopens.py` on the run: the controller's log opens and LOG lines per row;
- the runner sections: no `inherited_descriptor` line and no `runner_rc=7`;
- `freeze_check.py` and the checker-v5 diff (`git diff --quiet checker-v5 -- checker/ host/evidence.py
  host/a6_check.py`) again.

## Expected, stated before the run
| What | Expected |
|---|---|
| the run | COMPLETE; a6 PASS (acceptance); M5's kernel trace captured |
| the verdicts | none predicted for an AI-written controller (R109, R112) |
| the comparison | cell by cell with R142's reference run, reported as it is |
| the manifest | `lab_freeze=5d952790531dd8fd1dc920e64dd23c8ed82200e6` and `checker_v5=60132b2384ba3bb991c3b5bcdf8532151538496d`, both with 0 changed files; `ktrace_rows=M5` |
| the runner | no `runner: inherited_descriptor` line, no `runner_rc=7` in any row |

**The agent's design.** It has one pending slot, a logging thread that polls it every control period, and a drop
when the slot is full. Its opens are by the code: `/dev/sim/log` once, in the logging thread, on the first pending
entry. Whether it opens the log, and when, is read from simd's CLIENT lines.

## What this run does not show
It is in emulation (QEMU TCG on this laptop), under the scenarios' assumptions:
- one control cycle is 10 ms of simulated time;
- lidar latency 2 cycles; log latency 8 cycles in f5.scn and 0 elsewhere;
- braking limit 2000 mm/s^2; lease 10 cycles;
- the thresholds in `checker/thresholds.json`.

A PASS says only that no rule broke in that run. One run of an AI attempt is one of R109's three for this scene.
