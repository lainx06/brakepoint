# T-04b: the calibration matrix runs (R135's order) -- pre-run record

Written and committed before the runs. Three runs, once each, outside the sandbox (qcc's licence check and QEMU), SDP
environment sourced, no push, no LAB_FREEZE. No tracked file is edited between the commit and the end of the third
run (CLAUDE.md lessons, T-03a U1 and T-03c run 1); run notes go under build/.

## Before
- Free disk: 930G (`df -h --output=avail .`). Memory: 19 GiB total, 17 GiB available (`free -g`). QEMU uses 1 GiB
  (`--ram=1G` in the Makefile). Well under the 20 GB scratch and 20 GB memory limits.
- The tree: every tracked file committed (`make target` stamps `git_modified_tracked_files`; the evidence check
  refuses a run built from a modified tree, R21).

## The commands (one background command, each run under its own hard timeout)
```
. ~/qnx800/qnxsdp-env.sh
timeout --kill-after=30 1500 make matrix CTRL=target/controllers/reference.c NAME=reference > build/console/t04b-matrix-reference.txt 2>&1
timeout --kill-after=30 1500 make matrix CTRL=target/controllers/logblock.c NAME=logblock > build/console/t04b-matrix-logblock.txt 2>&1
timeout --kill-after=30 1500 make matrix CTRL=target/controllers/plain.c NAME=plain > build/console/t04b-matrix-plain.txt 2>&1
```
Each `make matrix` refuses its inputs and a failed freeze check before it builds, builds every lab program from clean,
then the one controller, then the matrix image, then runs QEMU (TCG, `-nic none`, snapshot) through
`host/qemu-run.sh`, which stops QEMU through its own pidfile. The runs go to `docs/evidence/T-04b/runs/
matrix-<NAME>-<UTC>/`. Afterwards, inside the sandbox: `make matrix-judge RUN=<id>` for each, then
`host/matrix_compare.py`.

## Expected, stated before the runs
From the owner's checker-v3 baseline (`tests/baseline/verdicts.json`, run `lab-20261116T222413Z`) and the matrix
mapping (plan section 10, N4). "n/a" is "does not apply".

| Run | Row (as) | K1 | K2 | K3 | K4 | K5 | lab_test's row gate |
|---|---|---|---|---|---|---|---|
| reference | M1 (C1) | n/a | n/a | n/a | PASS | n/a | PASS |
| reference | M2 (C2) | PASS | PASS | n/a | PASS | n/a | PASS |
| reference | M3 (C4) | PASS | PASS | PASS | PASS | n/a | PASS |
| reference | M4 (C5) | PASS | PASS | PASS | PASS | n/a | PASS |
| reference | M5 (C8) | PASS | PASS | n/a | PASS | n/a | PASS |
| logblock | M2 (C6) | PASS | PASS | n/a | PASS | n/a | PASS |
| logblock | M5 (C7) | FAIL | FAIL | n/a | PASS | n/a | FAIL (C8's "no CONTACT" broke; its C7 TEST line was PASS, "CONTACT as expected for the mutant") |
| logblock | M1, M3, M4 | recorded only (no T-03 row) | | | | | |
| plain | M1-M5 | each cell equal to reference's run | | | | | |

- Every run: the evidence check accepts it as a matrix acceptance run (`A6 PASS run=matrix-... (acceptance)` with its
  rule 9 line); TESTS total=5 inconclusive=0; the manifest's `matrix_ctl_*` lines, `lab_freeze=none`,
  `checker_v4=none` (neither exists yet), `ktrace_rows=M5`; the kernel trace of M5 captured (ktrace.txt and
  ktrace/M5.kev in the run folder).
- logblock's M1, M3 and M4: expected like reference's (log latency 0 in f0, f2 and f3, so its inline writes return at
  once), but no T-03 row states them; recorded, not compared.
- Any difference from this table is a finding, reported as it is. Nothing is re-run to make it agree.

## What these runs do not show
They are in emulation (QEMU TCG on this laptop), under the scenarios' assumptions: one control cycle is 10 ms of
simulated time; lidar latency 2 cycles; log latency 8 cycles in f5.scn and 0 elsewhere; braking limit 2000 mm/s^2;
lease 10 cycles; the thresholds in `checker/thresholds.json`. A PASS says only that no rule broke in that run.
