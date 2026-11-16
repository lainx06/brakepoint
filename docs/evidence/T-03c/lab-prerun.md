# T-03c R129, run 1 of 5: `make lab` (enforcing) -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
A result that differs from the expectations below is recorded as it is and reported as a finding. R129: if this run is
not 15/15 COMPLETE with a6 PASS, the other four runs are not spent, nothing is changed, and the lines are reported
(in particular any `unknown_client` or missing `getpgid` read).

## State before the run
- Code: milestone 2's `514e950`, with `02ef5fe` (eight comment or doc lines reworded, text only), the R129 and R130
  records (`7665949`, `4c85f74`) and `02353b7` (`locks/card` = `T-03c`, R130). The build is from the commit that adds
  this record (docs only on top of `02353b7`). `git status --porcelain --untracked-files=no` prints nothing.
- Runs go to `docs/evidence/T-03c/runs/` (`locks/card`). `locks/accel` `tcg`; `locks/ktrace` `C6 C7` (unchanged).
- checker-v3 (not yet tagged; `git diff --stat checker-v2 -- checker/ docs/checker-rules.md`: 3 files changed, 121
  insertions, 22 deletions; K1-K4 byte-identical to `checker-v2`, `FrozenSinceV2`). SHA-256: `checker/check.py`
  `16e86c1d...`, `checker/evidence_in.py` `c8e6f37a...`, `checker/rules.py` `dbdc4784...`, `checker/report.py`
  `8a44c68e...`, `checker/thresholds.json` `d677b9dd...` (unchanged), `docs/checker-rules.md` `27b83224...`,
  `host/a6_check.py` `fd30cd0e...`, `host/baseline_gate.py` `a165110a...`, `target/include/lab_judge.h` `1aa91392...`.
- Fixtures, `checker/thresholds.json` and `target/secpol/` unchanged since `7f0e136` (`git diff --quiet`);
  `target/secpol/lab-policy.txt` SHA-256 `199d9f0bddffd23e73d09a1eebb9156f678d56f3b4f331ec6eefa11ed43f540f`.
- Host tests at `02353b7`: `host-test: PASS (1062 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`.
- Red/green: `redgreen-m1.txt` (86 CHECK PASS), `redgreen-m2.txt` (75 CHECK PASS); mutants `mutants-m1.txt`,
  `mutants-m2.txt`: every mutant caught. Compile checks: `compile-check-m2.txt` (sandbox), `qcc-check-m2.txt` (`qcc
  -Werror`, outside the sandbox): PASS.
- Disk and memory before the run: `df -h --output=avail .` -> `931G`; `free -g` -> 19 total, 17 available.

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab > build/console/t03c-lab.txt 2>&1
```

## Expected (fixed now)
| Item | Expected |
|---|---|
| Matrix | COMPLETE; C1-C9, I1, I2, L1-L3, D1: 15 of 15 PASS; a6 PASS (acceptance), under every T-03c rule (a run made after T-03b); DONE rc=0 |
| CLIENT witness (R115) | in each of the 13 rows the runner starts (C1-C9, I1, I2, L2, L3): a CLIENT line of the controller's pid (SPAWN's `controller_pid`) with `uid=1000 gid=1000 type=default__ctl`; every other CLIENT line the lab's own, `uid=0 type=default` (R125 Q3a; **UNVERIFIED**: if QNX names the runner's type otherwise, rows go INCONCLUSIVE `unknown_client`, and R129 stops here) |
| WRITER witness (R116) | every live `WRITER open` witnessed `uid=1000 gid=1000 type=default__ctl`; no plain open; no `default__unapproved` open |
| C9 (R117, R118, R128 #3) | 32 `DENIED <tick> device=motor ... type=default__unapproved result=EPERM`, 16 with `writer_held=0` and 16 with `writer_held=1`; TEST C9 `denied=32 held0=16 held1=16 denied_ctl=0`; one `FAULT ... F4 at_tick=40` |
| I1 (R113, R126, R128 #2) | `boundary_probe.I1` top-level, nine lines as in T-03b (`euid rc=1000`; the three writes `rc=-1 errno=13`; `signal_runner`, `signal_simd`, `open_ctl` `rc=-1 errno=1`; `stat_log rc=0 errno=0`; `stat_ctl rc=-1 errno=1`), equal to TEST I1's `probe_section_sha256`; `simd.I1` holds `DENIED <tick> device=ctl pid=<the controller's> type=default__ctl result=EPERM` |
| I2 (R114, R125 Q3b, R128 #2) | EXIT `escaped_pgid` and `controller_pgid_seen` both numbers and different (**UNVERIFIED**: `getpgid` of the child by the root runner; a failed read makes I2 INCONCLUSIVE and R129 stops here); `escaped_gone=1`; a CLIENT line of the escaped child's pid, `uid=1000 type=default__ctl`; `forking_controller.I2` naming EXIT's `escaped_pid`, equal to TEST I2's `fork_section_sha256` |
| Every EXIT (R114, R128 #6) | `controller_pgid_seen` equal to SPAWN's `controller_pgid`; `user_probe_rc`, `user_probe_errno` present (recorded only: no value is expected; whether QNX counts the calling helper is UNVERIFIED) |
| Timing (R128 #4) | `timeout=0` on every row |
| sshd | `sshd pids: none` |
| checker-v3 on the run | 55 of 55 cells equal the owner's baseline (`4552fdc`, the T-03b table) |

## After the run
Check the manifest, `evidence.py check-run`, a6, the items above. If any differs, stop and report (R129). Otherwise
commit the run folder by explicit path, then the `make sim` pre-run record.
