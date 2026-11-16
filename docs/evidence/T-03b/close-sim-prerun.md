# T-03b close, run 2 of 2: `make sim` -- pre-run record (R102 #2, R99 #4)

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.

## State before the run
- HEAD `c4c4ec3` (the commit of the close lab run `lab-20261116T021919Z`); tag `checker-v2` on `4552fdc`. Working tree
  clean once this file is committed. `git diff checker-v2 -- checker/ docs/checker-rules.md | wc -c` -> `0` (checked
  again before this run).
- The only change to `target/` since the last `make sim` run (`sim-20261115T221834Z`, 18/21) is R99 #1's fix (simd
  writes a plain `WRITER <tick> open` when there is no security-policy type). The close lab run was built from the
  same `target/` tree.
- Suites before the commit of the lab run: `make host-test` -> `host-test: PASS (916 tests, 0 skipped)`; `make
  hero-test` -> `hero-test: PASS (56 tests, 0 skipped)`.
- Resources: disk 931 GB free, memory 16 GB free; no other process using CPU. QEMU 8.2.2, accel=tcg (no /dev/kvm).

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim > build/console/t03b-close-sim.txt 2>&1
```

## Expected (R102 #2)
COMPLETE; `TESTS total=21 pass=21 fail=0 inconclusive=0` (T00-T14, S1-S6); a6 on the run. If it differs it is recorded as
it is; no second run unless the lead rules one.
