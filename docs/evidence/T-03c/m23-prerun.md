# T-03c R131 #3, run 4 of 5: `make lab MUTANT=m23` -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
A result that differs from the expectations below is recorded as it is, committed, and reported at the stop as a
finding; it does not change the code.

## State before the run
- Code `38e41ef` (R131 #1). HEAD is the commit that adds this record: docs only on top of `8af38d6`, the commit of
  run 3. The tree is clean once this record is committed.
- Runs 1 to 3 of 5:
  - `lab-20261116T222413Z` (`327078a`): 15/15 PASS, a6 PASS (acceptance).
  - `sim-20261116T224747Z` (`86bbf7c`): 21/21 PASS, a6 PASS (acceptance).
  - `lab-m22-20261116T230230Z` (`8af38d6`): 14/1/0, C9 FAIL as recorded before it, a6 PASS (record only).
- `docs/evidence/T-03b/mutants/m23.patch` is unchanged. Its change is one line in the runner's `start_child`:
  `flags |= 0;` in place of `flags |= POSIX_SPAWN_SETCRED;`, so the controller keeps root while the runner still
  records its intent, `cred_uid=1000`. `compile-check-r131.txt`: `OK m23.patch applies to a copy of target/
  (target/runner/runner.c, with fuzz)`, as in T-03b.
- The last m23 run, `docs/evidence/T-03b/runs/lab-m23-20261115T214900Z`, had `TESTS total=15 pass=3 fail=1
  inconclusive=11`.
- Host tests at `8af38d6`: `host-test: PASS (1072 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`.
- Disk and memory: `df -h --output=avail .` -> `930G`; `free -g` -> 19 total, 17 available.

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m23 > build/console/t03c-m23.txt 2>&1
```

## Expected (fixed now; plan section 7, with the reasons taken from the code)
`TESTS total=15 pass=2 fail=1 inconclusive=12`; DONE rc=1; COMPLETE, built as m23 from a clean copy (R16).

| Row | Expected | Why (the code as it is) |
|---|---|---|
| C1-C9, L3 | INCONCLUSIVE `simd_witness_not_uid_1000 uid=0 gid=<0 expected> type=default__ctl tick=<n>` | `common()` passes the runner's intent (`cred_uid=1000`) and `user_gone=1` (no escaped child; the helper ran); `lj_witness_check` finds the motor's WRITER open is uid 0 |
| L2 | INCONCLUSIVE `simd_witness_not_ctl_user pid=<the controller's> uid=0 ...` | log_client never opens the motor, so no WRITER witness; R115's CLIENT witness of its log open says uid 0. **PASS in T-03b, INCONCLUSIVE now**: a stricter catch, the reason for the changed expectation (plan section 7) |
| I1 | INCONCLUSIVE `runner_section_missing_or_unended` | as in T-03b: the probe runs as root, so its `signal_runner` (`kill(getppid(), SIGTERM)`) ends the runner before its section is written |
| I2 | FAIL `runner_says_user_not_gone`, with `simd_witness_not_ctl_user pid=<the controller's> uid=0 ...` on the line | the escaped root child survives the uid-1000 helper: `escaped_gone=0`, so `user_gone = reap_user(...) && escaped_gone` is 0 (`runner.c`), and `common()`'s `CHECK(r->user_gone == 1)` is a FAIL. The CLIENT check after it is INCONCLUSIVE and returns, and the FAIL stays on top (R119). Unlike T-03b's line, `i2_escaped_child_not_gone` is not expected: `row_i2` returns at `common()` before that check |
| L1, D1 | PASS | not runner rows; m23 changes only the runner's spawn |

| Item | Expected |
|---|---|
| EXIT | `user_gone=0 escaped_gone=0` on I2; `user_gone=1` on the other runner rows that end their section; `user_probe_rc` and `user_probe_errno` present, recorded only |
| a6 (a mutant run: record only, with `--only lab-20261116T222413Z`) | PASS: the lab rules apply to acceptance runs only, and the FAIL line carries its hashes |

## After the run
Check `evidence.py check-run`, a6 and the items above. Commit the run folder by explicit path, then the m24 pre-run
record.
