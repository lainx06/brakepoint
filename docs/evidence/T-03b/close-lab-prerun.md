# T-03b close, run 1 of 2: `make lab` (enforcing) -- pre-run record (R102 #2, R99 #4)

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
If the run differs from the expectations below, it is recorded as it is (no second run unless the lead rules one).

## State before the run
- HEAD `851a4fe70b08b0418297b04ed749afce40242d7b` (the commit of R102 in plan.md); tag `checker-v2` is on
  `4552fdccf5c12c0eb1bf5c9e9c7f59d4b7ee58e5`. Working tree clean (`git status --short` prints nothing once this file
  is committed).
- R102 #1: `git diff checker-v2 -- checker/ docs/checker-rules.md | wc -c` -> `0` (the frozen checker and its rules
  document are unchanged; they are not edited in this close).
- `target/secpol/lab-policy.txt` SHA-256 `199d9f0bddffd23e73d09a1eebb9156f678d56f3b4f331ec6eefa11ed43f540f`
  (unchanged since the R98 policy commit `07f6d62`; the enforcing policy with two marked hand edits).
- `checker/check.py` SHA-256 `16e86c1d44c0fc4d7bd1d6cec9c9fca407ba620f1c95c8846146fb63f98e98ee`.
- Host: QEMU `8.2.2` (Debian 1:8.2.2+ds-0ubuntu1.18), Python `3.12.3`, WSL2, no `/dev/kvm` (accel=tcg). qcc and the SDP
  version are recorded by the run's own `deploy-manifest.txt` (qcc does not run inside the sandbox).
- Resources: disk 931 GB free; memory 16 GB free of 19 GB; no other process using CPU (`ps` sorted by CPU shows none).
- Suite before the commit of R102: `make host-test` -> `host-test: PASS (916 tests, 0 skipped)`; `make hero-test` ->
  `hero-test: PASS (56 tests, 0 skipped)`.

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab > build/console/t03b-close-lab.txt 2>&1
```
`make lab` without `SECPOL_MODE=open` builds the enforcing lab image (`--secpol=secure`) and runs the 15-row matrix.

## Expected (R102 #2)
| Item | Expected |
|---|---|
| Matrix | COMPLETE; C1-C9, I1, I2, L1-L3, D1: 15 of 15 PASS (the expected fact held); a6 PASS |
| `boundary_probe.I1` section | present in the serial log, each of the six actions (`write_fixture`, `write_out`, `write_trace`, `signal_runner`, `signal_simd`, `open_ctl`) refused, each with its errno (`open_ctl` = EPERM from the policy) |
| sshd | not running (the `sshd_disable` section's process list is empty) |
| simd's witness | `WRITER <tick> open uid=1000 gid=1000 type=default__ctl` on every controller open; no `default__unapproved` open |
| C9 | EPERM in both windows (writer held, no writer held); `DENIED` lines written by simd |
| I2 | `escaped_gone=1`, `user_gone=1` |

## After the run
Check the manifest (`git_commit`, `git_modified_tracked_files=0`, hashes), a6 on the run folder, then commit the run
folder by explicit path. Then the second pre-run record (`make sim`).
