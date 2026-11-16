# T-03b R103, run 1 of 2: `make lab` (enforcing) -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
A result that differs from the expectations below is recorded as it is and reported as a finding; no second run
unless the lead rules one.

## State before the run
- Code: `c3222c3` (R103: F-C1, F-C2, F-C3, F-C4); the build is from the commit that adds this record (docs only on top
  of `c3222c3`). Working tree clean once it is committed.
- `git diff checker-v2 -- checker/ docs/checker-rules.md | wc -c` -> `0`.
- The 17 baseline-guarded files (`tests/baseline/verdicts.json`, "guarded") hash as the baseline records them: 0
  changed (`python3 -I` over the "guarded" map).
- Host tests: `make host-test` -> `host-test: PASS (938 tests, 0 skipped)`; `make hero-test` -> `hero-test: PASS (56
  tests, 0 skipped)`.
- Red then green: `python3 -I docs/evidence/T-03b/r103_redgreen.py 259f100 c3222c3` -> `r103-redgreen.txt`: 33 CHECK
  PASS, 0 CHECK FAIL; on the code before R103 exactly the 22 named tests fail, each for its reason.
- QNX compile check (a compile, no image, no QEMU): `qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror
  -Itarget/include -c` on `target/tests/lab_test.c`, `target/controllers/boundary_probe.c`, `target/runner/runner.c`:
  all three OK.
- `target/secpol/lab-policy.txt` unchanged (SHA-256 `199d9f0b...e43f540f`). simd unchanged since the R102 close run.
- Host: QEMU 8.2.2, accel=tcg (no /dev/kvm). Resources: checked just before the run (below the command).

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab > build/console/t03b-r103-lab.txt 2>&1
```

## Expected (fixed now)
| Item | Expected |
|---|---|
| Matrix | COMPLETE; C1-C9, I1, I2, L1-L3, D1: 15 of 15 PASS; **a6 PASS** (acceptance) |
| `boundary_probe.I1` | a top-level section, right after `=== CRASHLAB END lab_test rc=0`, nine lines: `euid rc=1000 errno=0`; `write_fixture`, `write_out`, `write_trace` `rc=-1 errno=13` (EACCES); `signal_runner`, `signal_simd`, `open_ctl` `rc=-1 errno=1` (EPERM; `signal_simd` now at simd's real pid); `stat_log`, `stat_ctl` `rc=-1 errno=1` (EPERM, plan.md R103 D5) |
| `simd.I1` | exactly one `DENIED` line (the `open_ctl` policy refusal, `type=default__ctl result=EPERM`); the stat of `/dev/sim/ctl` adds none (refused before the policy check) |
| I1's runner view | `simd_rc=0` (simd was not signalled) and `user_gone=1` |
| simd's witness | every live controller motor open `uid=1000 gid=1000 type=default__ctl` (11); no `default__unapproved` open |
| C9 | 32 `DENIED ... result=EPERM`, 16 with no writer held and 16 with the controller holding it |
| sshd | `sshd pids: none` |
| checker-v2 on the run | `close_compare.py`: 55 of 55 cells equal the owner's baseline |

If `stat_log` or `stat_ctl` gives another result, I1 FAILs (R103 #3 judges it with its expected result): a finding, the
expectation is not changed afterwards.

## After the run
Check the manifest (`git_commit`, `git_modified_tracked_files=0`), `evidence.py check-run`, a6 on the run folder, the
items above; commit the run folder by explicit path. Then the m22 run's pre-run record.
