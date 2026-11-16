# T-03c R131 #3, run 1 of 5 (again from the start): `make lab` (enforcing) -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
A result that differs from the expectations below is recorded as it is and reported as a finding. R131 #3 keeps R129's
stop rule: if this run is not 15/15 COMPLETE with a6 PASS, the other four runs are not made, nothing is changed, and
the lines are reported. The first attempt, `lab-20261116T212748Z`, stopped on `CLIENT ... access=?` (`stop-run1.md`).

## State before the run
- Code: `38e41ef` (R131 #1: CLIENT `access=none` for a connect with neither read nor write) on top of run 1's code;
  then `4f0f6c2` (R131's records). The build is from the commit that adds this record (docs only on top of `4f0f6c2`).
  `git status --porcelain --untracked-files=no` prints nothing.
- Runs go to `docs/evidence/T-03c/runs/` (`locks/card` = `T-03c`, R130). `locks/accel` `tcg`; `locks/ktrace` `C6 C7`.
- checker-v3, not yet tagged; K1-K4 byte-identical to `checker-v2` (`FrozenSinceV2`). SHA-256 (first 8 hex digits):
  `checker/check.py` `16e86c1d`, `checker/evidence_in.py` `ca244893`, `checker/rules.py` `dbdc4784`,
  `checker/report.py` `8a44c68e`, `checker/thresholds.json` `d677b9dd` (unchanged), `docs/checker-rules.md`
  `ce1d0862`, `host/a6_check.py` `662167bb`, `host/baseline_gate.py` `a165110a`, `target/include/lab_judge.h`
  `1aa91392`, `target/include/sim_core.h` `6dd2f97b`.
- Fixtures, `checker/thresholds.json` and `target/secpol/` unchanged since `7f0e136`; `target/secpol/lab-policy.txt`
  `199d9f0b...`.
- Host tests at `4f0f6c2`: `host-test: PASS (1072 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`.
- Red/green: `redgreen-m1.txt` (86 CHECK PASS), `redgreen-m2.txt` (75), `redgreen-r131.txt` (23); mutants
  `mutants-m1.txt`, `mutants-r131.txt` (45 CHECK PASS, every mutant caught); `compile-check-r131.txt` PASS;
  `qcc-check-m2.txt` PASS (the R131 change touches only headers the build compiles with qcc).
- Disk and memory: `df -h --output=avail .` -> `930G`; `free -g` -> 19 total, 17 available.

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab > build/console/t03c-lab2.txt 2>&1
```

## Expected (fixed now)
As `lab-prerun.md` (run 1's record), with what run 1 showed and R131 changed:
| Item | Expected |
|---|---|
| Matrix | COMPLETE; C1-C9, I1, I2, L1-L3, D1: 15 of 15 PASS; a6 PASS (acceptance, every T-03c rule); DONE rc=0 |
| I1's stat of the log (R131 #1) | in simd.I1, `CLIENT <tick> device=log access=none pid=<the controller's> uid=1000 gid=1000 type=default__ctl` (run 1 printed it `access=?`); I1 judged, PASS |
| CLIENT witness (R115, R125 Q3a) | in each of the 13 runner rows a CLIENT line of the controller's pid, `uid=1000 gid=1000 type=default__ctl`; every other CLIENT line `uid=0 gid=0 type=default` (as run 1 showed); no `unknown_client` |
| WRITER witness (R116) | every live `WRITER open` witnessed `uid=1000 gid=1000 type=default__ctl`; no plain open; no `default__unapproved` open |
| C9 (R117, R118, R128 #3) | 32 `DENIED ... device=motor ... type=default__unapproved result=EPERM`, 16 + 16; TEST C9 `denied=32 held0=16 held1=16 denied_ctl=0`; one `FAULT ... F4 at_tick=40` |
| I1 (R113, R126, R128 #2) | `boundary_probe.I1` top-level, nine lines as in T-03b, equal to TEST I1's `probe_section_sha256`; simd.I1's `DENIED <tick> device=ctl pid=<the controller's> type=default__ctl result=EPERM` |
| I2 (R114, R125 Q3b, R128 #2) | EXIT `escaped_pgid` and `controller_pgid_seen` numbers and different (as run 1: 1150999 and 1150998); `escaped_gone=1`; the escaped child's CLIENT line; `forking_controller.I2` naming EXIT's `escaped_pid`, equal to TEST I2's `fork_section_sha256` |
| Every EXIT | `controller_pgid_seen` equal to SPAWN's group; `timeout=0`; `user_probe_rc`, `user_probe_errno` present, recorded only (run 1: `0`, `0` on all 13 rows; R131 #2: uninformative on QNX 8.0) |
| sshd | `sshd pids: none` |
| checker-v3 on the run | 55 of 55 cells equal the owner's baseline (`4552fdc`, the T-03b table) |

## After the run
Check the manifest, `evidence.py check-run`, a6, the items above. If any differs, stop and report (R129, R131 #3).
Otherwise commit the run folder by explicit path, then the `make sim` pre-run record.
