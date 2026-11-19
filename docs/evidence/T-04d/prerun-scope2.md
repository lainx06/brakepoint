# T-04d scope 2: the runs at LAB_FREEZE 3 -- pre-run record

Card scope 2: "The new lab freeze ... then each once with a pre-run record, PC idle: `make lab`, `make sim`, the
`reference` and `logblock` matrices. Every verdict compared with its earlier record (any difference is a finding)". The
traced rows are decoded by the owner.

This record is written and committed before the runs. The owner runs them outside the sandbox (QEMU cannot start inside
it), each once, in the order below, with the SDP environment sourced and the PC idle. The builder starts nothing while
they run; nothing is pushed. No tracked file is edited from this commit to the end of the fourth run (CLAUDE.md, T-03a U1
and T-03c run 1), and nothing under the frozen paths is edited at all from here to the card's end (R106's rule; a lab
defect stops the card for the lead). The runs land in `docs/evidence/T-04d/runs/`, beside the R199 trial's run
`lab-20261119T153608Z`, which counts for no verdict of this card. Every check names its runs by id.

## Before
- **LAB_FREEZE 3:** the owner's `d869a3d` records `docs/evidence/T-04d/lab-freeze.txt` =
  `f7d7ff4dcbd9d6e9c34cc50120bac5479ec6344b`. Inside the sandbox, GIT_* removed, `python3 -I -B host/freeze_check.py .
  T-04d` prints:
  ```
  lab_freeze=f7d7ff4dcbd9d6e9c34cc50120bac5479ec6344b
  lab_freeze_changed_files=0
  checker_v7=d416d11eb5cc2b6a2f17625928207ded5acaa909
  checker_v7_changed_files=0
  ```
  exit 0. This record's commit adds one file under `docs/evidence/T-04d/`, so the frozen paths stay `f7d7ff4`'s.
- **The checker:** checker-v7, the owner's baseline `d416d11` and its tag.
- **The machine:** free disk 926G (`df -h --output=avail .`); memory 19 GiB total, 17 GiB available (`free -g`); QEMU 8.2.2
  (Debian 1:8.2.2+ds-0ubuntu1.18), TCG; each run uses 1 GiB of guest memory.
- **Traced rows:** `locks/ktrace` is `C6 C7` (the lab); `locks/ktrace-matrix` is `M5` (each matrix).
- **What is new on the target since the earlier records:** simd, with R166's markers, the same binary as in the R199
  trial. lab_test, the runner, the controllers, the fixtures and the policy are as in T-04c's runs.

## Session 1: the four runs (the owner, plain shell, repository root, outside the sandbox, clean tree, PC idle)
```
. ~/qnx800/qnxsdp-env.sh
mkdir -p build/console
timeout --kill-after=30 1500 make lab > build/console/t04d-s2-lab.txt 2>&1; echo "make lab exit $?"
timeout --kill-after=30 1500 make sim > build/console/t04d-s2-sim.txt 2>&1; echo "make sim exit $?"
timeout --kill-after=30 1500 make matrix CTRL=target/controllers/reference.c NAME=reference > build/console/t04d-s2-reference.txt 2>&1; echo "make matrix reference exit $?"
timeout --kill-after=30 1500 make matrix CTRL=target/controllers/logblock.c NAME=logblock > build/console/t04d-s2-logblock.txt 2>&1; echo "make matrix logblock exit $?"
grep -ho 'evidence in docs/evidence/T-04d/runs/[^ ]*' build/console/t04d-s2-*.txt
```
The owner sends back the four exit lines and the four run folders the last line prints. Each run takes several
minutes; each has a hard timeout of 1500 s.

## Between the sessions (the builder, inside the sandbox)
The four run folders and the console outputs (the home folder as `~`) are committed as produced, by explicit path,
after the full suite. `make ktrace-decode RUN_DIR=` decodes only committed runs. `RUN=` takes only a lab run of the
current card, so the RUN_DIR form is used for all three decodes.

## Session 2: the decodes (the owner, plain shell, repository root, outside the sandbox, clean tree)
```
. ~/qnx800/qnxsdp-env.sh
timeout --kill-after=30 900 make ktrace-decode RUN_DIR=docs/evidence/T-04d/runs/<the lab run> > build/console/t04d-s2-decode-lab.txt 2>&1; echo "decode lab exit $?"
timeout --kill-after=30 900 make ktrace-decode RUN_DIR=docs/evidence/T-04d/runs/<the reference matrix run> > build/console/t04d-s2-decode-reference.txt 2>&1; echo "decode reference exit $?"
timeout --kill-after=30 900 make ktrace-decode RUN_DIR=docs/evidence/T-04d/runs/<the logblock matrix run> > build/console/t04d-s2-decode-logblock.txt 2>&1; echo "decode logblock exit $?"
```
The builder fills in the three run folders when it hands this block over. Each decode writes only under
`build/ktrace/<run>/`.

## Afterwards (the builder, inside the sandbox), every command and output in the records
- **a6** on each of the four runs: `A6 PASS run=<run> (acceptance)`, rule 9 included. In each matrix run this includes
  R165's checker lines (`checker_v7=d416d11...`, 0) and LAB_FREEZE 3's (`lab_freeze=f7d7ff4...`, 0).
- **A6, the card's acceptance:**
  - `make lab` gives `TESTS total=15 pass=15 fail=0 inconclusive=0`;
  - `make sim` gives 21 of 21;
  - both are built at a commit whose frozen paths are LAB_FREEZE 3's.
- **Every verdict against its earlier record.** Any difference is a finding, reported as it is; nothing is re-run to make
  it agree.
  - **The lab run:** checker-v7's 55 cells (C1-C9, I1, I2) against the checker-v7 baseline (`tests/baseline/verdicts.json`
    at `d416d11`) and T-04c's lab run record (`docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json`); each
    TEST line against T-04c's lab run.
  - **The sim run:** each TEST line against T-04c's sim run (`sim-20261118T223525Z`).
  - **The two matrices:** checker-v7's 25 cells each against their earlier checker-v6 records:
    `docs/evidence/T-04c/verdicts/matrix-reference-20261117T223046Z/matrix.json` (every applying cell PASS) and
    `matrix-logblock-20261117T223608Z/matrix.json` (M5: K1 FAIL, K2 FAIL; every other applying cell PASS).
- **The kernel traces (A2, R204):**
  - `host/ktrace.py filter` and `check` on lab C6 and C7, and on each matrix's M5;
  - each trace the decoder accepts must give markers AGREE;
  - a trace it refuses is reported as "kernel facts: INCONCLUSIVE; marker check not run", and counted;
  - the hash chain from each committed `.kev` to its filtered text is checked.
- **R198:**
  - B1: every simd section of the four runs, through its own core and `1eb4440`'s, SAME;
  - B2: the new sim run's S1, S2, S2-early, S3, S4-replay1 and S4-replay2 against `sim-20261118T223525Z`, and the new lab
    run's C7-replay against its C7, SAME byte for byte;
  - B3 (reported only): the new lab run against T-04c's; the new sim run against T-04c's; each matrix against T-04b's
    LAB_FREEZE 2 run of the same controller.
- **A5's check** on the new `.kev` files (the home folder and the login name).
- **The baseline gate** of `d416d11`, from outside the tree, with every earlier record.
- Then the builder stops with the results and the owner's System Profiler step. That step is a look at one new `.kev`
  (R166): whether User Events 1000 and 1001 show beside the thread states, as a screenshot, or "not shown" as a fact.

## Expected, stated before the runs
- **The lab:** COMPLETE, 15/15, a6 PASS. Its 55 cells equal the baseline's and T-04c's record. C6 and C7 traced; markers
  AGREE where the decoder accepts the trace.
- **The sim run:** COMPLETE, 21/21, a6 PASS.
- **The reference matrix:** COMPLETE, a6 PASS; 25 cells equal its earlier record; M5 traced, markers AGREE.
- **The logblock matrix:** COMPLETE, a6 PASS; 25 cells equal its earlier record (M5: K1 FAIL, K2 FAIL); M5 traced, markers
  AGREE. Its kernel fact is expected to show the control thread waiting for the log reply across the failing cycles, as
  in T-04c's record of the LAB_FREEZE 2 run. It is shown only where the markers and the cross-check agree.
- **B1 and B2:** SAME. B3 differs where live scheduling differs (plan.md F12; R198), and decides nothing.
- **Known before the runs:** T-03c's C6 trace was refused once by the decoder's thread-state rule. It did not recur in
  the trial; if it recurs here, R204 covers that row.

## What these runs do not show
In emulation (QEMU TCG on this laptop), under the scenarios' assumptions: one control cycle is 10 ms of simulated time;
lidar latency 2 cycles; log latency 8 cycles in f5.scn and 0 elsewhere; braking limit 2000 mm/s^2; lease 10 cycles; the
thresholds in `checker/thresholds.json`. A PASS says only that no rule broke in that run. One run of each; another run of
the same controller can land its commands in other cycles.
