# T-03b R97 verification run -- pre-run record (R97 #3, U3/R75)

Recorded before the one lead-authorized open-mode run (R97 #3), outside the sandbox, PC idle, no push. Committed in
the same commit as the two R97 fixes it verifies (the run's manifest records that commit as `git_commit`).

## The two fixes under test
- **R97 #1 (uid drop):** `start_child` now applies the spawn flags with `posix_spawnattr_setxflags` (32-bit), not
  `posix_spawnattr_setflags` (16-bit `short`). QNX 8.0 SDP `spawn.h`: `POSIX_SPAWN_SETCRED` is `0x00080000` and
  `POSIX_SPAWN_SETTYPEID` is `0x20000000`, both past bit 15; `setflags()` truncated `SETCRED` away, which is why the
  R96 run showed `type=default__ctl` (set via `secpol_posix_spawnattr_settypeid`, which uses `setxflags`) but `uid=0`.
  Host: `test_runner_source` asserts `setxflags`/32-bit and no `setflags`. The uid drop itself is only provable on
  target by simd's witness (R97 #1).
- **R97 #2 (D1 regression):** `sim_trace_read.h` `load_trace` reduces a live WRITER open to the plain
  `WRITER <t> open` in the accept log (mirrors the host's `evidence.writer_plain`), so `simd --replay` accepts it.
  Host: `test_fixtures.TestTraceReader.test_writer_witness_reduced_to_plain_in_accept_log` -- red on HEAD, green now.

## The command (SDP environment sourced first)

```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab SECPOL_MODE=open > build/console/t03b-r97-verify.txt 2>&1
```

Open mode; `secpolgenerate` records the rules needed. Row I1 is skipped (R92 #1).

## What this run must show (R97 #3)
- simd's witness **uid=1000 type=default__ctl** for the controllers (the uid drop now takes).
- I2 **escaped_gone=1** (the uid-1000 cleanup now reaches the uid-1000 escaped child).
- **D1 replaying** (a non-empty `simd.C7-replay` section; `TEST D1` not `C7-replay_trace_missing_or_empty`).
- The **policy delta** in `policy-audit.md` -- expect a user-switching rule for `default` now that `setcred` takes.

## Timebox (R97 #4)
If the run still shows uid 0, **stop and report**; do not fix-and-re-run. The lead will then narrow R86 to a stated
limit (controller not run as a separate user; file-write isolation not in place) and keep F4, the ctl refusal and
containment as the card's results.

## State and resources
- `target/secpol/lab-policy.txt` unchanged since the R93 policy commit. sshd stays queued (no enforcing run).
- locks: `card=T-03b`, `accel=tcg`. qcc SDP 8.0 / gcc 12.2.0; qemu 8.2.2. Free disk ~930 GB, free memory ~17 GB (one
  QEMU, ~1 GB); under the 20 GB scratch/memory caps.
- After the run: record the witness/escaped/D1 results and the policy delta in `policy-audit.md`, commit the run, stop.
