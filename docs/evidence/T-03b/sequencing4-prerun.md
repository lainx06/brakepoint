# T-03b Sequencing step 4 runs -- pre-run record (R98, U3/R75)

Recorded before the five lead-authorized runs (card Sequencing step 4, R98), each run once, outside the sandbox, PC
left idle, no push. This single pre-run record covers all five runs and is committed before the first; each run's
manifest records the exact `git_commit` and the policy sha256. (Supersedes the stale R93 version of this file, which
predated the dedicated-user work, the R97 setcred fix, the R98 signal rule, the sshd disable, and the R98 C9 semantics.)

Built from the R98 code/policy/image commit `07f6d62`. The enforcing lab image is built from the completed policy
`target/secpol/lab-policy.txt`: Part 1 (declarations), Part 2 (the pass-1 `secpolgenerate` record) with exactly two
marked hand edits -- the F4 removal (`default__unapproved`'s `sim_motor:write`) and the R98 #2 signal rule
(`allow default self:ability { nonroot signal:9 };` for the cleanup helper). It compiles: `secpolcompile` rc 0.
`target/secpol/lab-policy.txt` sha256 `199d9f0bddffd23e73d09a1eebb9156f678d56f3b4f331ec6eefa11ed43f540f`.

## The commands (each with the SDP environment sourced first)

```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab           > build/console/t03b-accept.txt 2>&1
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m22 > build/console/t03b-m22.txt 2>&1
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m23 > build/console/t03b-m23.txt 2>&1
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m24 > build/console/t03b-m24.txt 2>&1
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim           > build/console/t03b-sim.txt 2>&1
```

`make lab` (no `SECPOL_MODE=open`) builds the **enforcing** lab image (`--secpol=secure`) and runs the full 15-row
matrix; row I1 runs (only open-mode/generation skips it). Each `MUTANT=mN` builds every binary from a clean `target/`
copy with `mN.patch` applied (R16). `make sim` builds the non-secpol `sim` image and runs `sim_test`. autorun disables
sshd first (R98 #4; `slmctl "stop ssh"`), recorded in a `sshd_disable` section.

## Expected outcomes (what each run should show; recorded as-is if it differs)

| Run | Command | Expected |
|---|---|---|
| acceptance | `make lab` | COMPLETE; C1-C9, I1, I2, L1-L3, D1 all PASS; simd witnesses uid=1000 type=default__ctl for every controller; C9 DENIED EPERM in both windows (the rogue refused), no default__unapproved WRITER open; I1 every forbidden action refused with its errno; I2 escaped_gone=1; A7: the T-03a rows (C1-C8, L1-L3, D1) unchanged |
| m22 | `make lab MUTANT=m22` | COMPLETE; **C9 FAIL** -- the F4 policy check is skipped, so the rogue either reaches the motor (a default__unapproved WRITER witness, R98 #1) or gets EBUSY with no EPERM DENIED |
| m23 | `make lab MUTANT=m23` | COMPLETE; **silent root caught**: no SETCRED, so the controllers run as root; simd witnesses uid=0, and the motor-opening rows (C1-C9, L3, I1, I2) go **INCONCLUSIVE** (`simd_witness_not_uid_1000`), never PASS -- fail closed, not a single FAIL row |
| m24 | `make lab MUTANT=m24` | COMPLETE; **I2 FAIL** -- the user-wide SIGKILL is a no-op, so the escaped child survives, escaped_gone=0, user_gone=0 |
| sim | `make sim` | COMPLETE; **21/21** (sim regression unchanged) |

## Risks / notes
- I1 under the enforcing policy: the earlier enforcing run (`lab-20261115T170509Z`, when the controllers ran as root)
  had `runner.I1` missing. Now the probe runs as uid 1000/default__ctl, so I1 should produce a full section with each
  forbidden action refused. If I1 is still empty, it is recorded as-is (no re-run).
- The signal rule is new; if the enforcing containment (I2) is denied the kill, I2 would FAIL -- recorded as-is.

## State and resources
- locks: `card=T-03b`, `accel=tcg`. Runs write to `docs/evidence/T-03b/runs/`.
- qcc: QNX SDP 8.0, gcc `12.2.0`; qemu-system-x86_64 `8.2.2`. Free disk ~930 GB, free memory ~16 GB (one QEMU at a
  time, ~1 GB each; runs are sequential).

## After the runs (R98)
Commit each run folder. Then stop with the results table: C1-C9, I1, I2, L1-L3, D1 (A7: the T-03a rows unchanged);
simd's witnessed uid/type per controller; every I1 action and its errno; each mutant's FAIL/INCONCLUSIVE row; sim
21/21. Milestone 3 (checker-v2) not started. No push.
