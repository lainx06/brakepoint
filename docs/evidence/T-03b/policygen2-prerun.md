# T-03b pass-1 run 1 (re-generation + diagnostic) -- pre-run record (R95 #2, U3/R75)

Recorded before the first of up to two lead-authorized pass-1 runs (R95 #2), outside the sandbox, PC idle, no push.
Run 1 is also the dedicated-user diagnostic (R95 #1).

## The command (same as the earlier pass-1; SDP environment sourced first)

```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab SECPOL_MODE=open > build/console/t03b-policygen2.txt 2>&1
```

Open mode, so nothing is enforced. autorun prints a `passwd_diag` section (R95 #1: `ls -l /etc /etc/passwd
/data/var/etc/passwd`, `grep ctl_user` on both, `id ctl_user`, `mount`), and the runner records whether it could set
the dedicated user's credentials -- the SPAWN line carries `cred_uid cred_gid settypeid euid`, and when it cannot, the
runner prints `getpwnam(ctl_user) failed (errno=...)` and the row is INCONCLUSIVE (fail closed, R94 #2). Row I1 is
skipped (R92 #1).

## What run 1 decides (R95 #2)

- If the controllers show **euid=1000**: getpwnam works, run 1 is the **generation** run -- commit it and write the
  audit delta (the new rules vs the first pass, especially the user-switching ability for `default`).
- If it **fails closed** (euid not 1000 / INCONCLUSIVE): read the `passwd_diag` + the getpwnam errno, fix the image
  build, host-test, and do run 2 without asking. Stop after run 2 whatever its result.

## State and resources

- Built from the R95 commit (HEAD; this pre-run file is a docs-only commit on top; the run's manifest records the exact
  git_commit and hashes). `target/secpol/lab-policy.txt` sha256
  `17037bb75278170b1be9e3911107c505327cbc1e67f29a18c289b377844d5e35` (unchanged from the R93 policy commit).
- locks: `card=T-03b`, `accel=tcg`. qcc SDP 8.0 / gcc 12.2.0; qemu 8.2.2. Free disk ~932 GB, free memory ~17 GB (one
  QEMU, 1 GB).

## Run 2 (after the run-1 fix)

Run 1 was diagnostic-only (euid=-1 from read_euid racing the spawn, not a root controller; getpwnam works). Fixed in
commit `a4f7098` (read_euid retries for the /proc entry; the diagnostic prints only name:uid:gid). Run 2 is the same
command, built from the run-2 commit, and should show the controllers at `euid=1000` -> the generation run. Stop after
run 2 whatever its result (R95 #2), with the diagnostics, the fix, and (if generated) the audit delta.
