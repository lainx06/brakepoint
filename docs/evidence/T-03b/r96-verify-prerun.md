# T-03b R96 verification run -- pre-run record (R96 #4, U3/R75)

Recorded before the one lead-authorized open-mode verification run (R96 #4), outside the sandbox, PC idle, no push.
Built from the R96 code commit (`67f382b`); this pre-run file is a docs-only commit on top. The run's manifest records
the exact `git_commit` and hashes.

## The command (SDP environment sourced first)

```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab SECPOL_MODE=open > build/console/t03b-r96-verify.txt 2>&1
```

Open mode, so nothing is enforced and `secpolgenerate` records the rules the lab's processes needed. Row I1 is skipped
in this mode (R92 #1: the boundary_probe's forbidden actions must not be recorded as grants for `ctl_t`).

## What this run must show (R96 #4)

- **simd's recorded uid 1000**: every controller that opens `/dev/sim/motor` (C1-C9 and I2) has a
  `WRITER <tick> open uid=1000 gid=1000 type=default__ctl` line -- the kernel witness of who held the motor (R96 #1),
  not the controller's own `geteuid()`.
- **I2's escaped pid gone**: `runner.I2`'s EXIT line carries `escaped_pid=<n> escaped_gone=1`, and `user_gone=1`,
  proving the forking controller's escaped child was ended by the no-enumeration cleanup and confirmed gone
  (`kill(pid,0)==ESRCH`, R96 #2). lab_test's `TEST I2` prints `escaped_pid`/`escaped_gone`.
- **I1's cause**: recorded in `policy-audit.md` from the earlier enforcing run `lab-20261115T170509Z` (R96 #3);
  this open-mode run skips I1, and its `lab_test` section prints `NOTE lab_test skipped row I1 (policy generation ...)`.
  The root cause of that run's empty I1 stays UNVERIFIED (needs an enforcing run, not authorized here).
- **the policy delta**: the `secpol_generated_policy` section vs the committed `target/secpol/lab-policy.txt`, written
  up in `policy-audit.md` after the run.

A new result is possible: the user-wide `kill(-1)` cleanup is new code, never run on QNX. Whatever it shows
(`escaped_gone=1` or `0`) is recorded as the run's evidence; no fix-and-re-run (budget: one run, R96 #4).

## State and resources

- `target/secpol/lab-policy.txt` is unchanged since the R93 policy commit. sshd stays queued (not disabled; no
  enforcing run).
- locks: `card=T-03b`, `accel=tcg` (no `/dev/kvm`). qcc SDP 8.0 / gcc 12.2.0; qemu 8.2.2. Free disk ~932 GB, free
  memory ~17 GB (one QEMU, ~1 GB). `build/` ~1.6 GB before the image rebuild; well under the 20 GB scratch/memory caps.
- After the run: a6-check the new run folder, write the R96 #4 results into `policy-audit.md`, commit the run, and stop.
