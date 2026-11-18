# T-04c scope 4 (A6): `make lab` and `make sim`, each once -- pre-run record

Written and committed before the runs. The owner runs them outside the sandbox (QEMU cannot start inside it), once
each, the SDP environment sourced, nothing else started by the builder while they run, no push. No tracked file is
edited between this commit and the end of the second run (CLAUDE.md, T-03a U1 and T-03c run 1). The runs land in
`docs/evidence/T-04c/runs/` (`locks/card` is `T-04c`).

## Why they run
`target/` changed in this card, in the host branches only:
- `target/include/lab_fd.h` (R147 F-4, `cbe21ae`): the Linux descriptor scan lists `/proc/self/fd`;
- `target/controllers/boundary_probe.c` (R156 (b), `6a4ab59`): the probe's Linux scan the same way.

The QNX side of both is unchanged: their QNX preprocessed text and stripped objects are byte-identical before and
after (`qnx-path-check.txt`, `qnx-path-check-2.txt`). The binaries' whole-file hashes will still differ from earlier
runs' (another build path and time: the T-01 M4 lesson). simd, the scenarios and the thresholds did not change.

## Before
- Free disk: 927G (`df -h --output=avail .`). Memory: 19 GiB total, 17 GiB available (`free -g`). QEMU uses 1 GiB.
- `git diff --quiet checker-v6 -- checker/ docs/checker-rules.md host/evidence.py host/a6_check.py`: exit 0 (empty).
  The same command runs again after the runs.
- `locks/ktrace`: `C6 C7` (the lab run traces those two rows, as T-03c's and T-04b's did).

## The commands (the owner, in a plain shell at the repository root, outside the sandbox)
```
. ~/qnx800/qnxsdp-env.sh
mkdir -p build/console
timeout --kill-after=30 1500 make lab > build/console/t04c-lab.txt 2>&1; echo "make lab exit $?"
timeout --kill-after=30 1500 make sim > build/console/t04c-sim.txt 2>&1; echo "make sim exit $?"
```
Then the owner tells the builder the two run ids and exit codes. Afterwards, inside the sandbox, the builder runs:
- `python3 -I host/a6_check.py docs/evidence/T-04c/runs --only <each run>` (GIT_* removed);
- `checker/check.py matrix` on the lab run's rows C1-C9, I1, I2, compared cell by cell with the owner's checker-v6
  baseline (`tests/baseline/verdicts.json` at `dac28f4`);
- the owner's baseline gate (`owner-baseline.md` step 3, `B=dac28f4`), a copy taken from that commit, run from
  outside the tree;
- the checker-v6 diff again.

## Expected, stated before the runs
- `make lab`: COMPLETE; `TESTS total=15 pass=15 fail=0 inconclusive=0`; DONE rc=0; a6 PASS (acceptance) with its
  rule 9 line; the kernel traces of C6 and C7 captured. Its checker-v6 verdicts equal the baseline's 55 cells (the
  same rows, the same controllers' QNX code). I1 (the isolation probe, now with the new host scan, which QNX does not
  compile) gives K4 FAIL (no progress), as the baseline expects.
- `make sim`: COMPLETE; 21 of 21 PASS (T00-T14, S1-S6); a6 PASS (acceptance).
- The baseline gate of `dac28f4`: exit 0, `baseline gate: PASS`.
- The checker-v6 diff: empty after the runs.
- Any difference is a finding, reported as it is; nothing is re-run to make it agree.

## What these runs do not show
In emulation (QEMU TCG on this laptop), under the scenarios' assumptions: one control cycle is 10 ms of simulated
time; lidar latency 2 cycles; log latency 8 cycles in f5.scn; braking limit 2000 mm/s^2; lease 10 cycles; the
thresholds in `checker/thresholds.json`. A PASS says only that no rule broke in that run.
