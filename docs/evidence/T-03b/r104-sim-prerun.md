# T-03b R104 #2, final close run 2 of 2: `make sim` -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.

## State before the run
- Code `7495fb3`; HEAD is the commit that adds this record (docs only on top of `3a73f81`, the final lab run's commit).
  Working tree clean once it is committed. `git diff checker-v2 -- checker/ docs/checker-rules.md | wc -c` -> `0`; the
  17 baseline-guarded files unchanged.
- Since the last sim run (`sim-20261116T024419Z`, built at `d18a945`, 21/21) four files changed under `target/`:
  `target/runner/runner.c`, `target/tests/lab_test.c`, `target/include/lab_judge.h`,
  `target/controllers/boundary_probe.c` (R103, R104). The image deploys every binary, so this run rebuilds them all.
- `make host-test` -> `host-test: PASS (945 tests, 0 skipped)`; `make hero-test` -> `hero-test: PASS (56 tests, 0
  skipped)` (before the final lab run's commit).
- The final lab run `lab-20261116T155030Z`: 15 of 15 PASS, a6 PASS, checker-v2 55 of 55 cells equal the baseline.

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim > build/console/t03b-r104-sim.txt 2>&1
```

## Expected
COMPLETE; `TESTS total=21 pass=21 fail=0 inconclusive=0` (T00-T14, S1-S6); DONE rc=0; a6 PASS (acceptance).
