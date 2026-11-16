# T-03b R103, run 2 of 2: `make lab MUTANT=m22` -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
A result that differs from the expectations below is recorded as it is.

## Why this run
R103 #4 (F-C2): with m22 (the F4 policy check skipped in simd's motor open handler) the unapproved client gets the
motor, and lab_test's witness check in `common()` FAILs row C9. In the committed m22 run (`lab-m22-20261115T213402Z`,
before R103) that FAIL line carried no `trace_sha256` or `runner_section_sha256`, and a6's Q12 refused the record. Since
`c3222c3`, `common()` notes both hashes on that path. This run shows it on QNX. The committed m22 record is not edited.

## State before the run
- Code `c3222c3`; HEAD is the commit that adds this record (docs only on top of `9a64ff4`, the R103 lab run's commit).
  Working tree clean once it is committed. `git diff checker-v2 -- checker/ docs/checker-rules.md | wc -c` -> `0`; the
  17 baseline-guarded files unchanged.
- `make host-test` -> `host-test: PASS (938 tests, 0 skipped)`; `make hero-test` -> `hero-test: PASS (56 tests, 0
  skipped)` (before the R103 lab run's commit).
- `docs/evidence/T-03b/mutants/m22.patch` unchanged; it touches `target/sim/simd.c` only, which R103 did not change.
- The unmutated run of this code, `lab-20261116T034948Z`: 14 of 15 PASS, I1 FAIL (`stat_log_not_refused rc=0
  errno=0`: `stat()` on `/dev/sim/log` succeeds, against the EPERM fixed before that run; a finding for the lead).

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m22 > build/console/t03b-r103-m22.txt 2>&1
```

## Expected (fixed now)
| Item | Expected |
|---|---|
| Run | COMPLETE, built as m22 from a clean copy (R16) |
| C9 | FAIL, `f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved`, and on the same line `controller=... runner_section_sha256=<64 hex> trace_sha256=<64 hex>` (F-C2) |
| I1 | FAIL `stat_log_not_refused rc=0 errno=0`, as in the unmutated run (m22 does not touch it) |
| Every other row | PASS: `TESTS total=15 pass=13 fail=2 inconclusive=0` |
| a6 (a mutant run: record only) | PASS: no Q12 or B-T03a-02 problem (every FAIL line carries its hashes) |
