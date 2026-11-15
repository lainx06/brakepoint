# T-03b Milestone 2 stop (Sequencing step 3): hand-off to the lead

Milestone 2's sandbox work (R90/R91) is committed and `make host-test` is green (857 pass, 0 fail). This is the card's
first stop: **before any unsandboxed run**. No QNX run has been made, nothing is pushed, nothing in `tests/baseline/`,
`CLAUDE.md` untouched. Model: all steps after the mid-card stop were done by **Opus 4.8** (auto-switched from Opus 5.5
after a safeguard flag, recorded in plan.md).

## R92 update (done since the first stop; committed `150af0c`)

The lead reviewed this stop and issued R92 (verbatim in `plan.md`), all applied before the pass-1 run:
1. **Pass 1 skips the boundary_probe** so no forbidden action it attempts is recorded as a grant for `ctl_t`:
   `lab_test` skips row I1 when `LAB_POLICY_GEN` is set; `autorun.sh` exports it in open mode. **After pass 1 I write
   `docs/evidence/T-03b/policy-audit.md`** (every `ctl_t`/`unapproved_t` grant in the record, with the program that
   needed it) and **stop again for your review before Part 2 is committed**.
2. **`/dev/sim/ctl` is policy-guarded** (not timing): `simd`'s `ctl_open` checks `sim_ctl:open`, records a `DENIED`
   line and returns `EPERM`; only the runner's type is granted it. `isolation.md`/device-contract/trace-format revised.
3. **`boundary_probe` adds `write_trace` and `signal_simd`**; the I1 judge requires every action refused and
   `open_ctl == EPERM`.
4. **A7**: the enforcing acceptance run must show C1-C8, L1-L3, D1 unchanged with the policy in force (checked at Close).

## (a) The open-mode policy-generation command (one run, as in T-01)

The lab's enforcing policy is built in two passes (as T-01's `target/secpol/policy.txt` was). `target/secpol/lab-policy.txt`
currently holds **Part 1** only (the project declarations). Part 2 is generated on QNX in open mode:

```
# Pass 1 -- generate the lab policy record. One run, PC left idle. locks/card is already T-03b.
timeout --kill-after=30 1500 make lab SECPOL_MODE=open > build/console/t03b-policygen.txt 2>&1
```

This builds the lab image with `--secpol=open --policy=stage/policy.txt --users ctl_user`, boots it under TCG, and runs
`lab_test` with `LAB_POLICY_GEN=1` (autorun sets it because `/dev/secpolgenerate` is present) so **row I1 is skipped**
(R92 #1): simd, the runner, the reference controller, the `unapproved_client` and the `forking_controller` all run
under their types and exercise their legitimate permissions, but the `boundary_probe` does not. `autorun.sh` dumps
`/dev/secpolgenerate/policy` into the run's `serial.log`, section `secpol_generated_policy`. The run's verdict does not
matter (open mode enforces nothing); only the dumped record does.

Then, from that record (as in T-01): paste it into `lab-policy.txt` as Part 2, **remove the one rule** granting
`unapproved_t` `sim_motor:write` on `simd_t`, mark the removal, commit the policy with the generation run's evidence,
and build the enforcing acceptance image with the default `make lab` (secure mode). The acceptance and mutant runs
(card Sequencing step 4) follow, on the lead's OK.

## (b) The Sequencing-3 diffs to review (all committed; baseline = cd1c475, the last T-05 commit)

`git diff cd1c475..HEAD -- <path>` shows each. Summary of what changed and why:

| File | What changed | Review focus / flags |
|---|---|---|
| `target/secpol/lab-policy.txt` (new) | Part 1: `class sim_motor { write }`; types `simd_t`, `ctl_t`, `unapproved_t`; the two-pass plan | the type names must match what pass 1 generates (see flags below) |
| `Makefile` | lab profile gets `--secpol=$(SECPOL_MODE) --policy=stage/policy.txt` and `--users ctl_user`; stages `lab-policy.txt`; routes `T03B_MUTANTS` (m22-m24) to the T-03b folder | `make lab` now needs a complete policy; the open-mode pass builds it first |
| `host/qemu-run.sh` | accepts the `lab-m22`..`lab-m24` suites | — |
| `target/image/autorun.sh` | the lab case dumps `/dev/secpolgenerate/policy` in open mode (as the secpol case does) | only fires when `/dev/secpolgenerate/policy` exists (open mode); the secure run is unchanged |
| `host/a6_check.py` | (evidence-chain script) the T-03b lab structure, rule 11 for C9/I1/I2, `user_gone` on new runs, the I-row TEST_RE | host-tested red/green; committed in 2f249f7 and earlier |
| `host/evidence.py` | (evidence-chain script) `DENIED` added to the simd line kinds | host-tested |

Mutant patches for the lead too: `docs/evidence/T-03b/mutants/m22.patch` (C9), `m23.patch` (I1), `m24.patch` (I2);
`docs/evidence/T-03b/mutation.md` and `isolation.md`; the `docs/device-contract.md` v4 diff.

## Flags for the lead (UNVERIFIED until the QNX runs; I could not run QNX in the sandbox)

1. **`mkqnximage --users ctl_user`**: read from the SDP's `processusers` script (uid/gid start at 1000, creates the
   passwd/group/shadow entry and a data home dir), **not run**. Confirm `ctl_user` lands as uid/gid 1000 and that the
   runner's `getpwnam("ctl_user")` resolves it on the booted image.
2. **Type derivation (Part 2)**: per `secpol.h`, the runner's `settypeid("ctl"/"unapproved")` uses the name as a
   **derive tag**, so pass 1 should generate `derive_type <runner_type> ctl ctl_t;` (and `... unapproved unapproved_t;`),
   the runner's settypeid abilities, and both types' `sim_motor:write` rules. If the generated record names the types
   differently, Part 1's type names (`ctl_t`, `unapproved_t`, `simd_t`) may need to match the generated names before
   the one rule is removed.
3. **simd's guard type**: `secpol_check_permission(&client, p_type_id(), motor_perm)` guards the motor with simd's own
   type. Confirm simd runs under a stable type (`simd_t`) in the enforcing image so the check is against the intended
   type.
4. **The refusal errnos** (`isolation.md`): `EACCES` (fixtures, out/), `EPERM` (signal the runner), `EBUSY`/`EPERM`
   (open ctl) are the expected values of each mechanism; the probe records the **actual** errno on QNX. The I1 judge
   only requires each action refused (rc < 0); the report states the recorded errno.
5. **Containment `reap_user` (Q7)**: the `/proc` scan + `DCMD_PROC_INFO` euid idiom to kill all of a uid is
   **unverified on QNX**; confirm it reaps the forking_controller's escaped child.
6. **The enforcing lab image runs at all**: every lab process needs generated rules to run in secure mode; only the
   pass-1 generation + the secure acceptance run confirm the policy is complete (that is what pass 1 is for).

I stop here for the lead's review of the above before any unsandboxed run. Milestone 3 (checker-v2, K5) is a separate
stop (Sequencing step 5) and is not started.
