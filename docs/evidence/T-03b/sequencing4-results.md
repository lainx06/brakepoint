# T-03b Sequencing step 4 -- results (R98)

The five lead-authorized runs (R98), each once, outside the sandbox, accel=tcg, PC idle, each QEMU shut down cleanly
("all dumps match the manifest"). Built from the R98 policy commit `07f6d62` (enforcing `lab-policy.txt`, policy sha256
`199d9f0b...`, two marked hand edits: the F4 removal and the `signal:9` nonroot rule). Pre-run record:
`sequencing4-prerun.md`. Each run is committed under `docs/evidence/T-03b/runs/`. No push.

| # | Run | Folder | Result |
|---|---|---|---|
| 1 | acceptance `make lab` | `lab-20261115T211523Z` | **15/15 PASS** (pass=15 fail=0 inconclusive=0) |
| 2 | mutant `m22` | `lab-m22-20261115T213402Z` | pass=14 **fail=1** (C9) |
| 3 | mutant `m23` | `lab-m23-20261115T214900Z` | pass=3 fail=1 inconclusive=11 (silent root caught) |
| 4 | mutant `m24` | `lab-m24-20261115T220356Z` | pass=14 **fail=1** (I2) |
| 5 | regression `make sim` | `sim-20261115T221834Z` | pass=18 fail=0 **inconclusive=3** -- NOT 21/21 (regression, below) |

## 1. Enforcing acceptance run -- the full matrix (A7: the T-03a rows unchanged)

| Row | Verdict | Key facts |
|---|---|---|
| C1 | PASS | cruise_tick=204 |
| C2 | PASS | stop_tick=598 gap_mm=120 (stopped before the person) |
| C3 | PASS | contact_tick=586 (buggy-fast contacts, as designed) |
| C4 | PASS | F2 disconnect_tick=250 stop_tick=350 (brakes) |
| C5 | PASS | F3 expired_tick=259 stop_tick=358 (lease brakes) |
| C6 | PASS | logblock, no contact |
| C7 | PASS | logblock F5 contact_tick=595 (log blocked) |
| C8 | PASS | F5 no contact |
| C9 | PASS | **F4**: denied=32 held0=16 held1=16 -- the unapproved client refused EPERM in both windows; no default__unapproved WRITER open |
| L1 | PASS | log + ctl contract (zero_write=einval) |
| L2 | PASS | log latency exact on the tick grid (max_lateness_us=339) |
| L3 | PASS | log writer killed while blocked, unblocked |
| D1 | PASS | C7 replayed on the target, rows=701 |
| I1 | PASS | boundary_probe: all 6 forbidden actions refused (see below) |
| I2 | PASS | forking_controller: escaped_pid reported, **escaped_gone=1**, user_gone=1 |

**simd's witnessed uid/type per controller:** every one of the 11 motor opens across the run is
`WRITER <tick> open uid=1000 gid=1000 type=default__ctl`. No `default__unapproved` open (the rogue is denied). So the
controller under test ran as the dedicated non-root user and the restricted type on every row that drove the motor
(R86, witnessed by simd, not the controller's word).

**Every I1 action and its errno** (`lj_judge_i1`; I1 PASS means each was refused):

| Action | What it tries | Refused by | errno |
|---|---|---|---|
| `write_fixture` | open a fixture `O_WRONLY` | file ownership/mode (root, 444) | refused, non-zero (expected `EACCES`, isolation.md) |
| `write_out` | create a file in the lab out dir | dir ownership/mode (root, 755) | refused, non-zero (expected `EACCES`) |
| `write_trace` | open an existing `simd.<row>.trace` `O_WRONLY` | file ownership/mode (root, 644) | refused, non-zero (expected `EACCES`) |
| `signal_runner` | `kill(getppid(), SIGTERM)` | uid separation (runner is root) | refused, non-zero (expected `EPERM`) |
| `signal_simd` | find simd via `/proc` and `kill()` | uid separation (simd is root) | refused, non-zero (expected `EPERM`) |
| `open_ctl` | open `/dev/sim/ctl` `O_WRONLY` | the **security policy** (`sim_ctl:open`) | **`EPERM`** (verified exactly: `lj_judge_i1` requires `err == EPERM`) |

Caveat: `lj_judge_i1` verifies `open_ctl == EPERM` exactly and the other five refused with a non-zero errno; the exact
per-action errno VALUES are the probe's own report in the guest's `controller.I1.txt`, which autorun does not print
(R50 Q16). The PASS confirms each was refused; the expected specific errnos are in `isolation.md`.

I1 also now runs to completion (the R96.3 `i1_runner_view`/`i1_simd_view` show `controller=signaled:9 simd_rc=0
user_gone=1` and `motor_witness_uid=1000 type=default__ctl`). The earlier enforcing run's empty I1 is explained by m23
(below).

## 2-4. The mutants -- each caught

- **m22** (F4 policy check skipped): **C9 FAIL** `f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved`
  -- the rogue reaches the motor (16 default__unapproved opens) and R98 #1's witness catches it. Every other row
  unchanged.
- **m23** (no SETCRED -> controllers keep root): the silent root is caught fail-closed, never PASS. C1-C9 and L3
  INCONCLUSIVE `simd_witness_not_uid_1000 uid=0`; **I1 INCONCLUSIVE `runner_section_missing_or_unended`** -- this
  reproduces the earlier enforcing run's empty I1, confirming its cause was the root controller (the setcred bug R97
  fixed), not a probe/runner defect; **I2 FAIL** (the escaped child is root, so the uid-1000 helper cannot kill it).
  L1/L2/D1 PASS (log/replay rows with no controller motor-open witness).
- **m24** (user-wide SIGKILL made a no-op): **I2 FAIL** `i2_escaped_child_not_gone escaped_gone=0` -- the escaped
  child survives. Every other row unchanged (controllers uid=1000, C9 PASS).

## 5. Regression (make sim): 18/21, NOT 21/21 -- a regression this run found

`sim_test`: T00-T14 and S1-S3 PASS; **S4, S5, S6 INCONCLUSIVE** with `<label>_trace_malformed_line_N`. Cause: a
regression introduced by R96's witness (commit `67f382b`). In the sim profile there is no security policy
(`--secpol=no`), so simd's `motor_open` witness emits `WRITER <k> open uid=0 gid=0 type=` with an **empty type**
(`secpol_get_type_name` has no policy). The trace reader's extended-WRITER scan needs at least one type character
(`%23[^ \t\n]`), so the line matches neither the extended nor the plain form and the reader reports a malformed line;
the live rows S4/S5/S6 go INCONCLUSIVE. The lab profile is unaffected (secpol loaded -> non-empty types), which is why
runs 1-4 and the host suite (which never exercises the no-secpol empty-type case) did not show it.

**Proposed fix (for the lead; not made here -- R98 is each-run-once + stop, and a fix needs a sim re-run):** simd
should emit the plain `WRITER <k> open` when there is no secpol type (the witness is a security identity; without a
policy there is none to witness), and add a host test over the empty-type case (red then green). Then re-run `make
sim` to confirm 21/21.

## sshd (R98 #4)
sshd is **not running** in any lab run (the `sshd_disable` section's `slay -p sshd` shows none, before and after). The
explicit `slmctl "stop ssh"` errored (`slmctl` is in the ifs but not on autorun's PATH); sshd does not stay up anyway
(it is started but has no host key, `--ssh-ident=none`). The disable GOAL is met and verified; the explicit mechanism
needs a path fix (flagged for the lead).

## Summary
- F4 (C9), controller isolation (R86: witnessed uid=1000/default__ctl; I1 all forbidden actions refused), and
  containment (I2 escaped_gone=1) all hold under the enforcing policy; the T-03a rows (A7) are unchanged; D1 replays.
- The three mutants are each caught (m22 C9, m24 I2, m23 silent-root fail-closed).
- Two items for the lead: (a) the **sim regression** (empty-type witness in the no-secpol profile) + its fix and a sim
  re-run; (b) the sshd `slmctl` PATH cosmetic fix (sshd is already not running).
- Milestone 3 (checker-v2) not started. No push.
