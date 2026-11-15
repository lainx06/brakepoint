# T-03b Sequencing step 4 runs -- pre-run record (R93, U3/R75)

Recorded before the five lead-authorized runs (card Sequencing step 4), each run once, outside the sandbox, PC left
idle, no push. The enforcing lab image is built from the completed policy `target/secpol/lab-policy.txt` (Part 1
reconciled per R93 F1; Part 2 is the pass-1 generated record with `default__unapproved`'s `sim_motor:write` removed,
R93 F2).

## The commands (each with the SDP environment sourced first)

```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab          > build/console/t03b-accept.txt 2>&1
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m22 > build/console/t03b-m22.txt 2>&1
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m23 > build/console/t03b-m23.txt 2>&1
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m24 > build/console/t03b-m24.txt 2>&1
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim          > build/console/t03b-sim.txt 2>&1
```

`make lab` (no `SECPOL_MODE=open`) builds the **enforcing** lab image (`--secpol=secure --policy=stage/policy.txt
--users=ctl_user`) and runs the full 15-row matrix; each `MUTANT=mN` builds every binary from a clean `target/` copy
with `mN.patch` applied (R16). `make sim` builds the non-secpol `sim` image and runs `sim_test` (T00-T14, S1-S6).

## Expected outcomes

| Run | Command | Expected |
|---|---|---|
| acceptance | `make lab` | COMPLETE; C1-C9, I1, I2, L1-L3, D1 all PASS; a6 PASS; A7: the T-03a rows (C1-C8, L1-L3, D1) unchanged under the enforcing policy; C9 shows DENIED EPERM in both windows; I1 shows every action refused with its errno |
| m22 | `make lab MUTANT=m22` | COMPLETE; **C9 FAIL** (policy check skipped: no DENIED EPERM) |
| m23 | `make lab MUTANT=m23` | COMPLETE; **I1 FAIL** (controller keeps root: forbidden actions succeed) |
| m24 | `make lab MUTANT=m24` | COMPLETE; **I2 FAIL** (group-only cleanup: the escaped child survives, user_gone=0) |
| sim | `make sim` | COMPLETE; **21/21** (sim regression unchanged) |

## State and resources

- Built from the policy commit (this pre-run file is a docs-only commit on top of it; each run's manifest records the
  exact `git_commit` and the policy's sha256). `target/secpol/lab-policy.txt` sha256:
  `17037bb75278170b1be9e3911107c505327cbc1e67f29a18c289b377844d5e35`.
- locks: `card=T-03b`, `accel=tcg`. Runs write to `docs/evidence/T-03b/runs/`.
- qcc: QNX SDP 8.0, gcc `12.2.0`. qemu-system-x86_64 `8.2.2`. Free disk ~932 GB, free memory ~16 GB (QEMU 1 GB each;
  the runs are sequential, so only one QEMU at a time).

## After the runs (R93)

Commit each run folder, then stop with the results table (C1-C9, I1, I2, L1-L3, D1 for the acceptance run; each
mutant's FAIL row; sim 21/21; the recorded errnos of every I1 action). Milestone 3 (checker-v2) is not started. No push.
