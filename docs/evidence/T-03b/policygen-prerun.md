# T-03b pass-1 policy-generation run -- pre-run record (R92, U3/R75)

Recorded before the one authorized open-mode run that generates the lab policy (Part 2). The lead authorized exactly
one run, outside the sandbox, PC left idle; no push.

## The command (lead-authorized, verbatim)

```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab SECPOL_MODE=open > build/console/t03b-policygen.txt 2>&1
```

`make lab SECPOL_MODE=open` builds the lab binaries (qcc), builds the lab image with `--secpol=open
--policy=stage/policy.txt --users ctl_user` (open mode: enforce nothing, record what each process uses), and boots it
once under TCG. `autorun.sh` runs `lab_test` with `LAB_POLICY_GEN=1` (set because `/dev/secpolgenerate` is present), so
**row I1 is skipped** (R92 #1: the boundary_probe must not run in the generation pass), and dumps
`/dev/secpolgenerate/policy` into the run's `serial.log` (section `secpol_generated_policy`). The run's verdict does not
matter; only the dumped record does.

## State at the run

- Commit built from: **`26a4ec4`** (the re-run, below). The first attempt (built from `19745f1`) failed at the qcc
  link -- `secpol_resmgr_attach` and `secpol_posix_spawnattr_settypeid` were called directly instead of through
  dlopen, which `-fsyntax-only` could not catch; `26a4ec4` fixes that (verified with a real `make target` build). The
  re-run builds from `26a4ec4` (plus this docs-only note).
- locks: `card=T-03b`, `accel=tcg` (R24: KVM not used even where present). The run writes to
  `docs/evidence/T-03b/runs/lab-<UTC>/`.

## Resources (host, before the run)

- qcc: QNX SDP 8.0, gcc `12.2.0` target `gcc_ntox86_64_gpp` (license valid outside the sandbox; the full
  `sdp_version_*` lines are recorded in the run's `env.txt`/manifest).
- mkqnximage: the SDP 8.0 image builder (`~/qnx800/host/common/bin/mkqnximage`).
- qemu-system-x86_64: `8.2.2`.
- Free disk (repo filesystem): ~932 GB. Free memory: ~15 GB (QEMU uses 1 GB; well under the 20 GB scratch/memory
  bounds).

## Inputs (sha256, before the run)

- `target/secpol/lab-policy.txt`: `1cf84495ef6bb6c516770870c9ebf6b0882e4348bca5fab66dca83ef3a547cff` (Part 1 only; the
  starting policy for open-mode generation).
- `target/image/autorun.sh`: `0087802c21ef57feba9139e1d8dda7825197aa762e08ace57d1d942dc54e6eef`.
- The binaries' sources are at commit `20a62ff`; each binary's sha256 and the exact command lines are recorded in the
  run's deploy manifest.

## Expected outputs

- `build/console/t03b-policygen.txt` -- the console of the whole `make lab SECPOL_MODE=open`.
- `docs/evidence/T-03b/runs/lab-<UTC>/` -- the run folder (`serial.log` with `secpol_generated_policy`,
  `deploy-manifest.txt`, `env.txt`, ...). lab_test prints a `NOTE` that row I1 was skipped; the run carries 14 TEST
  lines and is **not** an acceptance run (a6 refuses it on the missing TEST I1 line, by design).

## After the run (per R92)

Commit the run, then write `docs/evidence/T-03b/policy-audit.md` (every rule the generated record grants to `ctl_t`,
`unapproved_t` and the runner's type, each with the legitimate program and action that needed it; flag any rule that
cannot be justified), commit, and **stop for the lead's review**. Do **not** commit Part 2 or build the enforcing
image yet. No push.
