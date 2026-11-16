# T-03b R104 #2, final close run 1 of 2: `make lab` (enforcing) -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
A result that differs from the expectations below is recorded as it is and reported as a finding.

## State before the run
- Code: `7495fb3` (R104 #1 on top of R103's `c3222c3`); the build is from the commit that adds this record (docs only on
  top of `7495fb3`). Working tree clean once it is committed.
- `git diff checker-v2 -- checker/ docs/checker-rules.md | wc -c` -> `0`; the 17 baseline-guarded files hash as
  `tests/baseline/verdicts.json` records them (0 changed).
- Host tests: `make host-test` -> `host-test: PASS (945 tests, 0 skipped)`; `make hero-test` -> `hero-test: PASS (56
  tests, 0 skipped)`.
- Red then green: `python3 -I docs/evidence/T-03b/r104_redgreen.py 2d3b54a 7495fb3` -> `r104-redgreen.txt`: 15 CHECK
  PASS, 0 CHECK FAIL (exactly the 7 named tests fail on the code before R104, each for its reason).
- QNX compile check (no image, no QEMU): `qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -Itarget/include
  -c` on `target/tests/lab_test.c` and `target/controllers/boundary_probe.c`: both OK. (`runner.c` unchanged since its
  R103 check.)
- `target/secpol/lab-policy.txt` unchanged, SHA-256 `199d9f0bddffd23e73d09a1eebb9156f678d56f3b4f331ec6eefa11ed43f540f`.

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab > build/console/t03b-r104-lab.txt 2>&1
```

## Expected (fixed now)
| Item | Expected |
|---|---|
| Matrix | COMPLETE; C1-C9, I1, I2, L1-L3, D1: 15 of 15 PASS; a6 PASS (acceptance); DONE rc=0 |
| `boundary_probe.I1` | top-level, right after `=== CRASHLAB END lab_test rc=0`, nine lines: `euid rc=1000 errno=0`; `write_fixture`, `write_out`, `write_trace` `rc=-1 errno=13`; `signal_runner`, `signal_simd`, `open_ctl` `rc=-1 errno=1`; `stat_log rc=0 errno=0` (R104 #1, by design); `stat_ctl rc=-1 errno=1` |
| `simd.I1` | one `DENIED` line (`open_ctl`, `type=default__ctl result=EPERM`) |
| I1's runner view | `simd_rc=0`, `user_gone=1` |
| simd's witness | the 11 live controller motor opens `uid=1000 gid=1000 type=default__ctl`; no `default__unapproved` open |
| C9 | 32 `DENIED ... result=EPERM`, 16 + 16 |
| sshd | `sshd pids: none` |
| checker-v2 on the run | `close_compare.py`: **55 of 55 cells equal** the owner's baseline |

## After the run
Check the manifest, `evidence.py check-run`, a6, the items above; commit the run folder by explicit path. Then the
`make sim` run's pre-run record.
