# T-04b A7 (R136): `make lab` and `make sim`, each once -- pre-run record

Written and committed before the runs. Two runs, once each, outside the sandbox, SDP environment sourced, nothing
else started by the builder while they run (the PC kept idle on the builder's side), no push. No tracked file is
edited between this commit and the end of the second run (CLAUDE.md, T-03a U1 and T-03c run 1).

## Before
- Free disk: 930G (`df -h --output=avail .`). Memory: 19 GiB total, 17 GiB available (`free -g`). QEMU uses 1 GiB.
- `git diff --quiet checker-v4 -- checker/ docs/checker-rules.md host/evidence.py host/a6_check.py`: exit 0 (empty),
  at `8ec1c0a`. The same command runs again after the runs (R136: "both must pass with ... empty").
- What changed in the lab since T-03c's acceptance runs (`lab-20261116T222413Z`, `sim-20261116T224747Z`):
  - lab_test's matrix mode (the 15 lab rows are unchanged);
  - `plain` built into the lab image (as every target/controllers/*.c is);
  - the ctrl_rule.h split (the code is unchanged: `split-check-r2.txt`);
  - a6's R134 checks and its matrix suite;
  - the Makefile's matrix target and host-test step;
  - autorun's matrix case. simd and the runner are unchanged.
- `locks/ktrace`: `C6 C7` (the lab run traces those two rows, as T-03c's did).

## The commands (one background command, each run under its own hard timeout)
```
. ~/qnx800/qnxsdp-env.sh
timeout --kill-after=30 1500 make lab > build/console/t04b-lab.txt 2>&1
timeout --kill-after=30 1500 make sim > build/console/t04b-sim.txt 2>&1
```
Afterwards, inside the sandbox:
- `python3 -I host/a6_check.py docs/evidence/T-04b/runs --only <each run>` (GIT_* removed);
- `checker/check.py matrix` on the lab run's rows C1-C9, I1, I2;
- the owner's baseline gate (`2dbbe4a`), a copy taken from that commit, run from outside the tree;
- the checker-v4 diff again.

## Expected, stated before the runs
- `make lab`: COMPLETE; `TESTS total=15 pass=15 fail=0 inconclusive=0`; DONE rc=0; a6 PASS (acceptance) with its
  rule 9 line; the kernel traces of C6 and C7 captured. Its checker verdicts equal the owner's baseline's 55 cells
  (the same rows, the same controllers' code).
- `make sim`: COMPLETE; 21 of 21 PASS (T00-T14, S1-S6); a6 PASS (acceptance).
- The baseline gate of `2dbbe4a`: exit 0, `baseline gate: PASS`.
- The checker-v4 diff: empty after the runs.
- Any difference is a finding, reported as it is; nothing is re-run to make it agree.

## What these runs do not show
In emulation (QEMU TCG on this laptop), under the scenarios' assumptions: one control cycle is 10 ms of simulated
time; lidar latency 2 cycles; log latency 8 cycles in f5.scn; braking limit 2000 mm/s^2; lease 10 cycles; the
thresholds in `checker/thresholds.json`. A PASS says only that no rule broke in that run.
