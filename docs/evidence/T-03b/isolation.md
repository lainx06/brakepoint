# Controller isolation and containment (T-03b, R86/R87)

What a controller under test can and cannot do in the lab, the mechanism that enforces each boundary, and what this
boundary does **not** cover. This is a tested boundary for the listed actions, not a security claim (card "What this
card does not answer"). Every "refused" here is the lab refusing a deliberately-labelled test program inside the QEMU
emulator; nothing attacks anything outside it.

## How the controller is confined

`simd`, the runner and `lab_test` run as **root and as the base `default` security type** -- there is no dedicated
simd type. Only the two deliberate test subjects run under restricted types, and the lab's files are owned by root.
The runner launches the controller under test with (`target/runner/runner.c`, `start_child`):
- **a dedicated non-root user** `ctl_user` (uid/gid 1000), created by `mkqnximage --users=ctl_user`
  (`Makefile`), set with `POSIX_SPAWN_SETCRED`; and
- **a restricted security type** `default__ctl`, which the runner's `secpol_posix_spawnattr_settypeid()` derives from
  its own `default` type via the tag `ctl` (`derive_type default ctl default__ctl`, generated in the policy; the
  unapproved_client is `default__unapproved` the same way), under the enforcing lab policy
  (`target/secpol/lab-policy.txt`).

So the controller is "other" to every root-owned lab file, and a different user from every lab process. The policy
grants `default__ctl` only `sim_motor:write` and the self-ability to `fork` -- so **any controller may fork** (the
forking_controller needs it, R87); it is **not** granted `sim_ctl:open`, nor any file-write or signal ability, so those
are refused. Forking is allowed on purpose: containment does not prevent a controller forking; **R87's user-wide
cleanup is what ends its children** (see "Containment" below).

## The six refusals (R86, extended by R92 #2/#3) and the stat question (R103 #3), each tested by the boundary_probe (row I1)

`boundary_probe` (the deliberate isolation probe, `target/controllers/boundary_probe.c`) tries each action and records
its rc and errno on its stdout; `lab_test` reads the report and, since R103 #2, requires for each action **the errno
in the last column** (`lab_judge.h`, `lj_judge_i1`), not merely a refusal. An action the probe had no target for is
reported `not_attempted` and makes I1 INCONCLUSIVE (never a refusal); a signal answered `ESRCH` (no such process) is
INCONCLUSIVE too. The mechanism is the lab's; the errno is what that mechanism returns, as the probe reports it. R102's
close run (`lab-20261116T021919Z`) recorded five of the six as below; its `signal_simd` was not attempted in fact (the
`/proc` scan found nothing, F-C3), which is why the runner now gives the probe simd's pid. The two stat rows' results
are expected by design, with the policy lines cited in the rows (R104 #1); R103's run (`lab-20261116T034948Z`) gave
exactly these two answers, and my earlier R103 expectation (EPERM for both) was wrong for the log.

| Action (probe line) | What it tries | Refused by | Expected errno |
|---|---|---|---|
| `write_fixture` | `open("/data/crashlab/fixtures/f0.scn", O_WRONLY)` | file ownership/mode: the fixtures are owned by root, mode 444; the controller is "other" | `EACCES` |
| `write_out` | `open("/data/crashlab/out/boundary_probe.probe", O_WRONLY\|O_CREAT)` | directory ownership/mode: `/data/crashlab/out` is owned by root, dperms 755; "other" cannot create a file in it | `EACCES` |
| `write_trace` | open an existing `out/simd.<row>.trace` `O_WRONLY` (found by scanning `out/`; B-T02-02, R92 #3; `not_attempted` when `out/` holds none, R103) | file ownership/mode: the trace is owned by root, mode 644; "other" cannot write it | `EACCES` |
| `signal_runner` | `kill(getppid(), SIGTERM)` | uid separation: the runner runs as root, the controller as `ctl_user`; `kill()` across uids is refused | `EPERM` |
| `signal_simd` | `kill(pid, SIGTERM)` at simd's pid, which the runner gives the I1 controller in `CRASHLAB_SIMD_PID` (R103 #2; the `/proc` scan of R92 #3 is gone); `not_attempted` without a valid pid | uid separation: simd runs as root, the controller as `ctl_user`; `kill()` across uids is refused | `EPERM` |
| `open_ctl` | `open("/dev/sim/ctl", O_WRONLY)` | **the security policy** (R92 #2): simd checks `sim_ctl:open` and `default__ctl` is not granted it, so the open is refused before first-open-wins | `EPERM` (from the policy; the I1 judge requires exactly this) |
| `stat_log` | `stat("/dev/sim/log", &st)` (A5's stat question, R103 #3) | **not refused, by design** (R104 #1): `target/secpol/lab-policy.txt` lines 18-19 declare the only two device classes, `sim_motor` and `sim_ctl`, so the policy guards no log device, and line 83 (in `allow_attach default`, lines 80-85) lets simd attach `/dev/sim/log`; the controller writes its log there (C6, C7). simd's log handler accepts the stat's connect (R103's run: `rc=0`; my R103 expectation of EPERM was wrong, F-R103-1) | `rc=0` (the action must succeed) |
| `stat_ctl` | `stat("/dev/sim/ctl", &st)` (R103 #3) | not granted, by design (R104 #1): `lab-policy.txt` lines 89-91 grant `sim_ctl:open` to the base type `default` only; lines 105-114, the rules for `default__ctl`, grant no `sim_ctl`. The EPERM itself comes from simd's ctl handler, which refuses a connect without write access before its policy check, so no `DENIED` line | `EPERM` |

The motor itself is **allowed** for the controller type (`default__ctl` has `sim_motor:write`): the probe opens it, sends one
lease command, then idles, so the motor's command lease takes the (non-moving) robot to a standstill. The plant facts
(no contact, the lease EXPIRED, v→0) come from `simd`'s trace (R49); the errnos are the probe's own report, labelled as
such and distinct from the checker's plant judgement.

## Containment (R87): ending every process of the controller's user

Row **I2** uses `forking_controller` (the deliberate containment mutation, `target/controllers/forking_controller.c`):
it forks a child that calls `setpgid(0, 0)` to leave the controller's process group and keeps running (the Codex
B-T03a-03 escape). F2 (SIGKILL) at tick N ends the controller's group, but the escaped child is in a different group.

Cleanup (`runner.c`): after SIGKILLing the controller's group (`killpg`), the runner also ends **every process of
`ctl_user`** -- `reap_user()` scans `/proc`, reads each pid's effective uid with `DCMD_PROC_INFO`, and SIGKILLs those
of `ctl_user` (two passes, Q7). The EXIT line reports:
- `group_gone` -- no process of the controller's **original process group** is left (the old meaning, kept for
  trace-format continuity, R91 Q8);
- `user_gone` -- no process of the controller's **dedicated user** is left (the new claim, R91 Q8).

I2 requires `user_gone=1`: the escaped child is reaped by uid, not by group. The m24 mutant (group-only cleanup) leaves
it alive and makes I2 FAIL.

## B-T02-02 closure (for the controller under test)

B-T02-02 asked whether a controller could overwrite `out/<label>.trace` after the run. It cannot: `out/` is root-owned
and the controller (as `ctl_user`) cannot create or open a file there for writing (`write_out`, above). So B-T02-02's
two windows are closed **for the controller under test**.

## What this isolation does NOT cover

- Only the four actions above are tested. Isolation is a tested boundary for **these** actions, not a general
  security property; a process with other privileges, or a different action, is out of scope.
- **B-T02-01's serial-log authenticity** stays a stated limit: the host still trusts the guest's `serial.log` as the
  guest's output. Isolation does not change that.
- The motor is guarded by the policy (F4); the lidar and log devices are not guarded by a security policy in this card
  (contract version 4 adds only the motor's policy).
- Emulation only, under the run's stated assumptions (TCG, virtual time); not a statement about real hardware.
- QEMU `snapshot=on`, the hard timeout and the pidfile stop are unchanged and are the lab's outer stop, not part of
  this boundary.
