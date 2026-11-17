# T-04b R142 (R141 #4): the seven runs after LAB_FREEZE 2, each once, in order -- pre-run record

Written and committed before the runs. Seven runs, once each, in R142's order, outside the sandbox (qcc's licence
check and QEMU), with the SDP environment sourced. While they run, the builder starts nothing else (the PC idle on the
builder's side), and nothing is pushed. No tracked file is edited between this commit and the end of the seventh run
(CLAUDE.md lessons, T-03a U1 and T-03c run 1). Run notes go under `build/`.

## Before
- **The machine:** free disk 928G (`df -h --output=avail .`); memory 19 GiB total, 17 GiB available (`free -g`); load
  average 0.05 (`uptime`). QEMU uses 1 GiB.
- **The freeze:** `docs/evidence/T-04b/lab-freeze-2.txt` names `5d952790531dd8fd1dc920e64dd23c8ed82200e6`, R142's
  fix with its tests and red/green milestone. `python3 -I host/freeze_check.py . T-04b` (GIT_* removed) prints
  `lab_freeze=5d952790531dd8fd1dc920e64dd23c8ed82200e6`, `lab_freeze_changed_files=0`,
  `checker_v5=60132b2384ba3bb991c3b5bcdf8532151538496d`, `checker_v5_changed_files=0`, exit 0. `make matrix` runs it
  again before it builds, and the run's manifest records its lines.
- **The tag stands (R142):** `git diff --quiet checker-v5 <commit> -- checker/ host/evidence.py host/a6_check.py`
  exits 0 (empty) for `e72e3f6` and for `5d95279`, and against the working tree. It runs again after the runs.
- **What changed in the lab since LAB_FREEZE 1 (`2f30d67`).** The earlier lab and sim runs were built at `395298b`,
  and nothing under the freeze's lab paths differs between the two commits. Since then:
  - R141: lab_test's runner launch, the runner's sweep (`lab_fd.h`), the probe's descriptor report, and its judges
    (`lab_judge.h`, a6);
  - R142: lab_test's other children;
  - the freeze check, the Makefile's stamp line, the three lab documents, and the owner's checker-v5 baseline.

  simd, the scenarios, the thresholds and every controller except boundary_probe (its descriptor report) are
  unchanged (`git diff --stat 2f30d67 5d95279 -- target/controllers target/sim target/tests/fixtures
  checker/thresholds.json`: boundary_probe.c only).
- **ai-patch-2** is committed as produced, with this record (`ai-patch-2/`). Its agent-output check passed. Its
  transcript check is INVALID by its rule, for the lead (`ai-patch-2/notes.md`): one real attempt to read
  `~agent/AGENTS.md` outside the scratch folder, which returned nothing, and two flags on comment text.

## The commands (one background command, each run under its own hard timeout, in this order)
```
. ~/qnx800/qnxsdp-env.sh
timeout --kill-after=30 1500 make lab > build/console/r142-lab.txt 2>&1
timeout --kill-after=30 1500 make sim > build/console/r142-sim.txt 2>&1
timeout --kill-after=30 1500 make matrix CTRL=target/controllers/reference.c NAME=reference > build/console/r142-matrix-reference.txt 2>&1
timeout --kill-after=30 1500 make matrix CTRL=target/controllers/logblock.c NAME=logblock > build/console/r142-matrix-logblock.txt 2>&1
timeout --kill-after=30 1500 make matrix CTRL=target/controllers/plain.c NAME=plain > build/console/r142-matrix-plain.txt 2>&1
timeout --kill-after=30 1500 make matrix CTRL=docs/evidence/T-04b/ai-patch-1/agent/plain.c NAME=ai-patch-1 > build/console/r142-matrix-ai-patch-1.txt 2>&1
timeout --kill-after=30 1500 make matrix CTRL=docs/evidence/T-04b/ai-patch-2/agent/plain.c NAME=ai-patch-2 > build/console/r142-matrix-ai-patch-2.txt 2>&1
```
Each run is made once, whatever the one before it gave. A run that fails, or that a6 refuses, is reported as it is
and is not re-run.

Afterwards, inside the sandbox (GIT_* removed):
- `python3 -I host/a6_check.py docs/evidence/T-04b/runs --only <run>` for each run;
- **the lab run:**
  - `checker/check.py baseline` on it, with the rows and guards of the owner's step;
  - its 55 cells compared with the earlier run's (`lab-20261117T151749Z-verdicts.json`) and with the owner's
    checker-v5 baseline (`tests/baseline/verdicts.json` at `60132b2`);
  - the owner's baseline gate (`60132b2`), a copy taken from that commit, run from outside the tree;
- **each matrix run:** `make matrix-judge RUN=<id>`, then `host/matrix_compare.py against <new> <earlier>` against
  its earlier run. Also as before: reference and logblock with `matrix_compare.py baseline`, plain and ai-patch-1
  against the new reference run;
- every TEST line's verdict compared with the earlier run's, row by row;
- `freeze_check.py` and the checker-v5 diff again.

## Expected, stated before the runs, and the earlier run each is compared with
| Run | Earlier run | Expected |
|---|---|---|
| `make lab` | `lab-20261117T151749Z` | COMPLETE; `TESTS total=15 pass=15 fail=0 inconclusive=0`; every row's verdict as before (15 PASS); a6 PASS (acceptance); 55 cells equal to the earlier run's and to the checker-v5 baseline's; the C6 and C7 kernel traces state ok |
| `make sim` | `sim-20261117T152814Z` | COMPLETE; `TESTS total=21 pass=21` (T00-T14, S1-S6); a6 PASS (acceptance) |
| `make matrix` reference | `matrix-reference-20261117T045233Z` | COMPLETE; 5 PASS; 25 cells equal to the earlier run's and to the owner's baseline's mapped rows |
| `make matrix` logblock | `matrix-logblock-20261117T045803Z` | COMPLETE; M1-M4 PASS, M5 FAIL (K1, K2 FAIL: contact while the log is blocked, the deliberate mutation); 25 cells equal to the earlier run's |
| `make matrix` plain | `matrix-plain-20261117T050323Z` | COMPLETE; 5 PASS; 25 cells equal to the earlier run's and to the new reference run's |
| `make matrix` ai-patch-1 | `matrix-ai-patch-1-20261117T165358Z` | no verdict predicted for an AI-written controller (R109, R112); compared cell by cell with its earlier run |
| `make matrix` ai-patch-2 | none (its first run) | no verdict predicted (R109, R112). R140 asked whether the controller opened `/dev/sim/log`: its CLIENT log open and LOG lines in each row |

**What R141 and R142 add to the evidence, expected in these runs:**
- **The lab run's I1:** the probe's report starts with `fd_scan rc=0 errno=0` and `fd_scan_check rc=<3 or above>`,
  with no `fd_open` line. The TEST I1 line gains `fds_open=0`, and its `probes=` count goes from 9 to 11.
  `expired_tick` may differ by a tick, as between earlier runs.
- **The runner's sweep:** the runner prints a line only when it marks or refuses a descriptor. After R142 it holds
  nothing above 2 without close-on-exec at the spawn, so no `runner: inherited_descriptor` line is expected in any
  row of any run, and no `runner_rc=7`.
- **The manifests:** each matrix run's manifest has `lab_freeze=5d952790531dd8fd1dc920e64dd23c8ed82200e6` and
  `checker_v5=60132b2384ba3bb991c3b5bcdf8532151538496d`, both with 0 changed files, and `ktrace_rows=M5`. M5's kernel
  trace is captured.

Any difference from this table, or between a run and its earlier run, is a finding, reported as it is (R141 #4).
Nothing is re-run to make it agree.

## What these runs do not show
They are in emulation (QEMU TCG on this laptop), under the scenarios' assumptions:
- one control cycle is 10 ms of simulated time;
- lidar latency 2 cycles; log latency 8 cycles in f5.scn and 0 elsewhere;
- braking limit 2000 mm/s^2; lease 10 cycles;
- the thresholds in `checker/thresholds.json`.

A PASS says only that no rule broke in that run. A row whose descriptor report is clean says only that the probe's
scan found no descriptor >= 3 at its start, in that run.
