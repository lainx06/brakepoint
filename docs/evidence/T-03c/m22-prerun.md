# T-03c R131 #3, run 3 of 5: `make lab MUTANT=m22` -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
A result that differs from the expectations below is recorded as it is, committed, and reported at the stop as a
finding; it does not change the code.

## State before the run
- Code `38e41ef` (R131 #1). HEAD is the commit that adds this record: docs only on top of `86bbf7c`, the commit of
  run 2. The tree is clean once this record is committed.
- Runs 1 and 2 of 5:
  - `lab-20261116T222413Z` (`327078a`): 15/15 PASS, a6 PASS (acceptance).
  - `sim-20261116T224747Z` (`86bbf7c`): 21/21 PASS, a6 PASS (acceptance).
- `docs/evidence/T-03b/mutants/m22.patch` is unchanged. It is applied to a clean copy of `target/` (R16); the change
  is one line in `motor_open`: `if (0 && wants_write && motor_perm != NULL && p_check_permission(...)`.
  `compile-check-r131.txt`: `OK m22.patch applies to a copy of target/ (target/sim/simd.c)`.
- Host tests at `86bbf7c`: `host-test: PASS (1072 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`.
- Disk and memory: `df -h --output=avail .` -> `930G`; `free -g` -> 19 total, 17 available.

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m22 > build/console/t03c-m22.txt 2>&1
```

## Expected (fixed now; plan section 7, with one correction)
| Item | Expected |
|---|---|
| Run | COMPLETE, built as m22 from a clean copy (R16); `TESTS total=15 pass=14 fail=1 inconclusive=0`; DONE rc=1 |
| C9 | FAIL `f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved`, with `runner_section_sha256=<64 hex>` and `trace_sha256=<64 hex>` on the line |
| simd.C9 | no DENIED line (the policy refusal is skipped); WRITER opens `uid=1000 gid=1000 type=default__unapproved` in the no-writer window; CLIENT lines of the rogue's granted motor opens, `device=motor access=w ... type=default__unapproved` (new in T-03c: `witness_open` records every granted open) |
| I1 | PASS: m22 does not touch `ctl_open` or `log_open`. simd.I1 has its `DENIED ... device=ctl` line and the stat's `CLIENT ... device=log access=none` |
| Every other row | PASS, with the controller's CLIENT witnesses as in run 1 |
| a6 (a mutant run: record only) | PASS. a6 applies the lab rules (CLIENT, section hashes, C9 counts) to acceptance runs only (`a6_check.py`, `if suite == "lab" and acceptance`); a mutant run gets the record-form checks, and every FAIL line carries its hashes |

**Correction to plan section 7's m22 row, stated before the run.** The row says "with no DENIED lines C9 also notes
R120's INCONCLUSIVE reasons, and R119 keeps the definite FAIL on top". lab_test's code does not do that. `common()`
returns as soon as `lj_witness_check` gives the FAIL (`target/tests/lab_test.c`, the `lj_witness_check` call, then
`note_hashes` and `return -1`), before row C9's `lj_judge_c9`. So the C9 line carries the FAIL reason and the hashes,
and no `denied=` counts or R120 notes. The verdict is the same: FAIL. The plan's wording came from the builder's
reading of the judge's rank order, not of `common()`'s order; checked in the code before this run.

## After the run
Check `evidence.py check-run`, a6 (`--only lab-20261116T222413Z --only <this run>`), the items above. Commit the run
folder by explicit path, then the m23 pre-run record.
