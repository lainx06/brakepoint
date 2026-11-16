# T-03c R131 #3, run 5 of 5: `make lab MUTANT=m24` -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
A result that differs from the expectations below is recorded as it is, committed, and reported at the stop as a
finding; it does not change the code.

## State before the run
- Code `38e41ef` (R131 #1). HEAD is the commit that adds this record: docs only on top of `a607daf`, the commit of
  run 4. The tree is clean once this record is committed.
- Runs 1 to 4 of 5:
  - `lab-20261116T222413Z` (`327078a`): 15/15 PASS, a6 PASS (acceptance).
  - `sim-20261116T224747Z` (`86bbf7c`): 21/21 PASS, a6 PASS (acceptance).
  - `lab-m22-20261116T230230Z` (`8af38d6`): 14/1/0 as recorded before it.
  - `lab-m23-20261116T232547Z` (`a607daf`): 2/1/12 as recorded before it, row by row.
- `docs/evidence/T-03b/mutants/m24.patch` is unchanged. Its change is in the runner's `reap_user` helper: it still drops
  to the dedicated user and reports `k`, but its `kill(-1, SIGKILL)` is replaced by `(void)0;`, so only the
  controller's original group (the runner's `killpg`) is ended. `compile-check-r131.txt`: `OK m24.patch applies to a
  copy of target/ (target/runner/runner.c)`.
- The last m24 run, `docs/evidence/T-03b/runs/lab-m24-20261115T220356Z`, had `TESTS total=15 pass=14 fail=1
  inconclusive=0`, with `TEST I2 FAIL ... runner_says_user_not_gone i2_escaped_child_not_gone pid=<n> escaped_gone=0`.
- Host tests at `a607daf`: `host-test: PASS (1072 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`.
- Disk and memory: `df -h --output=avail .` -> `930G`; `free -g` -> 19 total, 17 available.

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m24 > build/console/t03c-m24.txt 2>&1
```

## Expected (fixed now; plan section 7, with the reasons taken from the code)
`TESTS total=15 pass=14 fail=1 inconclusive=0`; DONE rc=1; COMPLETE, built as m24 from a clean copy (R16).

| Item | Expected | Why (the code as it is) |
|---|---|---|
| I2 | FAIL with `runner_says_user_not_gone` and `i2_escaped_child_not_gone pid=<the escaped child's> escaped_gone=0` on the line, plus `fork_section_sha256=<64 hex>`, `runner_section_sha256` and `trace_sha256` | the child that left the group (uid 1000) survives the helper's no-op: `escaped_gone=0`, so `user_gone = reap_user(...) && escaped_gone` is 0, and `common()`'s `CHECK(r->user_gone == 1)` is a FAIL. The controller's and the child's CLIENT lines are uid 1000, `default__ctl`, so `common()` returns 0 and `row_i2` goes on: the fork section is written; `lj_i2_escape` holds (the runner's two group reads differ); `CHECK(r.escaped_gone == 1)` adds the second FAIL reason |
| EXIT of I2 | `user_gone=0 escaped_gone=0`; `escaped_pgid` and `controller_pgid_seen` numbers and different | the escape is shown by the runner (R114) |
| Every other row | PASS, as in run 1, including I1 with `CLIENT ... device=log access=none`. Their EXIT lines have `user_gone=1` | a controller that leaves no escaped process has nothing of its user outside the group `killpg` ended |
| `user_probe_rc`, `user_probe_errno` | present on every EXIT, recorded only (R131 #2) | -- |
| a6 (a mutant run: record only, with `--only lab-20261116T222413Z`) | PASS: the lab rules apply to acceptance runs only, and the FAIL line carries its hashes | -- |

## After the run
Check `evidence.py check-run`, a6 and the items above. Commit the run folder by explicit path. Then the rest of R129,
in this order:
1. checker-v3 on `lab-20261116T222413Z` against the owner's 55 cells.
2. The evidence mutants that need a milestone-2 run (M114, M115, M117a) on that run.
3. What `kill(-1, 0)` returned.
4. `owner-baseline.md` with `--guard target/include/lab_judge.h`, and its rehearsal in a /tmp clone.
5. The stop, with the results table.
