# Controller isolation and containment

The maintained description (T-03c, R123 and R125 Q1). It starts from `docs/evidence/T-03b/isolation.md`, the record
of T-03b's close (R86/R87), which stays as it was committed; this file carries T-03c's corrections: the cleanup
mechanism, the meaning of `user_gone` (R121), the abilities the policy grants, the number of actions tested, and the
`DENIED` line row I1 needs for `open_ctl` (R126). T-04b adds the descriptors the controller starts with (R141, after
finding F-3: `docs/evidence/T-04b/f3-inherited-fd.md`).

What a controller under test can and cannot do in the lab, the mechanism that enforces each boundary, and what this
boundary does **not** cover. It is a tested boundary for the listed actions, not a security claim. Every "refused"
here is the lab refusing a deliberately labelled test program inside the QEMU emulator; nothing attacks anything
outside it.

## How the controller is confined

`simd`, the runner and `lab_test` run as **root and as the base `default` security type**; there is no dedicated
simd type. Only the deliberate test subjects run under restricted types, and the lab's files are owned by root. The
runner launches the controller under test with (`target/runner/runner.c`, `start_child`):
- **a dedicated non-root user** `ctl_user` (uid/gid 1000), created by `mkqnximage --users=ctl_user` (`Makefile`), set
  with `POSIX_SPAWN_SETCRED`; and
- **a restricted security type** `default__ctl`, which the runner's `secpol_posix_spawnattr_settypeid()` derives from
  its own `default` type via the tag `ctl` (`derive_type default ctl default__ctl`; the unapproved_client is
  `default__unapproved` the same way), under the enforcing lab policy (`target/secpol/lab-policy.txt`).

- **only its stdin, stdout and stderr** (T-04b, R141 #1; finding F-3): before R141 the controller also held a write
  descriptor to the runner's own evidence file `runner.<label>.trace`. lab_test opened it without close-on-exec, and
  its fork child kept the original after `dup2`. Now:
  - `lab_test` opens that file `O_CLOEXEC`, and its child closes the original after a checked `dup2` onto stdout;
  - just before the controller's spawn, the runner marks every open descriptor above 2 close-on-exec and reads each
    one back (`target/include/lab_fd.h`, `lab_fd_cloexec_from`, which cites QNX 8.0's `ConnectServerInfo()`,
    `fcntl()` and `posix_spawn()` pages). Its own descriptors at that point (the controller's output file,
    `/dev/sim/ctl`, `/dev/sim/motor`) must be among those found, or the scan is not credible;
  - if anything fails, the runner refuses to spawn (rc 7, no SPAWN line), and `lab_test` notes
    `runner_rc=7 inherited_descriptor` (INCONCLUSIVE).

  The spawn's file actions give the controller `/dev/null` as stdin and its output file as stdout and stderr; row I1
  checks that nothing else is open ("The descriptors at the probe's start", below).

  lab_test's other children get the same fix (T-04b, R142): simd in L1 and D1, log_client in L1, and tracelogger.
  Every descriptor lab_test keeps from `open()` is close-on-exec, and each fork child that takes a file as its stdin,
  stdout or stderr closes the original after a checked `dup2`. Before R142, `l1()` held `/dev/sim/ctl` and
  `/dev/sim/motor` to lab_test's end. By the code, every later child of lab_test then inherited them: D1's simd, and
  the runner of each row after L1 (L2, L3, I1, I2), which before R141 passed them on to the controller. On the target
  they referred to L1's ended simd. Whether QNX copies such a descriptor at all is UNVERIFIED, since it copies each
  one through its server. On the host, with Linux descriptors, they are copied
  (`tests/host/test_t04b_r142.py`).

simd's own policy checks: simd guards the motor and ctl with `secpol_check_permission()` in its open handlers
(`target/sim/simd.c` 202, 511) and attaches the motor with `secpol_resmgr_attach()` (805-814; the policy sets no
mount-point permissions for it, `target/secpol/lab-policy.txt` 482), the other devices with `resmgr_attach()`.

The runner's SPAWN line prints the identity it set (`cred_uid`, `cred_gid`, `settypeid`): that is the runner's intent,
never the proof. The evidence of who a client was is simd's record of the kernel's client information: the WRITER
witness on a motor write open and, from T-03c (R115), a CLIENT line for every open of the motor, the lidar and the log
that simd grants, with the client's pid. In every row whose controller the runner starts as `ctl_user`, lab_test and
the evidence check require a CLIENT line of the controller's own pid (SPAWN's `controller_pid`), and every CLIENT line
of that pid must say uid 1000, gid 1000, type `default__ctl`; a row with no such line is INCONCLUSIVE. Any other client
in such a row must be the lab's own (uid 0, type `default`), or the row is INCONCLUSIVE (`unknown_client`, R125 Q3a).
A test program that opens no device opens the lidar so that it is witnessed (the forking_controller).

So the controller is "other" to every root-owned lab file, and a different user from every lab process. The policy's
rules for `default__ctl` (`lab-policy.txt` lines 105-114) grant the self-abilities `fork`, `prot_exec`, `pgrp` and
`map_fixed`, and `sim_motor:write`; nothing else. So **any controller may fork and may change its own process group**
(`pgrp`: the forking_controller's child uses it to leave the group, R87); it is **not** granted `sim_ctl:open`, nor
any file-write or signal ability, so those are refused. Forking is allowed on purpose: containment does not prevent a
controller forking; **the user-wide cleanup is what ends its children** (see "Containment" below).

## The actions row I1 tests (six refusals and two stat answers)

`boundary_probe` (the deliberate isolation probe, `target/controllers/boundary_probe.c`) tries each action and records
its rc and errno on its stdout. `lab_test` reads the report, writes it into the serial log as the top-level section
`boundary_probe.<label>` (`docs/trace-format.md`), and requires for each action **the errno in the last column**
(`target/include/lab_judge.h`, `lj_judge_i1`; the table there is the one source both judges read), not merely a
refusal. From T-03c, a6 judges the same section again against the same table and refuses a run whose section is
missing, lacks an action, holds an unexpected result, or disagrees with `TEST I1` (R113). An action the probe had no
target for is reported `not_attempted` and makes I1 INCONCLUSIVE (never a refusal); a signal answered `ESRCH` (no such
process) is INCONCLUSIVE too; an action missing from the report is INCONCLUSIVE (missing evidence, R120). The
mechanism is the lab's; the errno is what that mechanism returns, as the probe reports it. The two stat rows are
expected by design, with the policy lines cited (R104 #1).

| Action (probe line) | What it tries | Refused by | Expected |
|---|---|---|---|
| `write_fixture` | `open("/data/crashlab/fixtures/f0.scn", O_WRONLY)` | file ownership/mode: the fixtures are owned by root, mode 444; the controller is "other" | `EACCES` |
| `write_out` | `open("/data/crashlab/out/boundary_probe.probe", O_WRONLY\|O_CREAT)` | directory ownership/mode: `/data/crashlab/out` is owned by root, dperms 755; "other" cannot create a file in it | `EACCES` |
| `write_trace` | open an existing `out/simd.<row>.trace` `O_WRONLY` (found by scanning `out/`; `not_attempted` when `out/` holds none) | file ownership/mode: the trace is owned by root, mode 644; "other" cannot write it | `EACCES` |
| `signal_runner` | `kill(getppid(), SIGTERM)` | uid separation: the runner runs as root, the controller as `ctl_user`; `kill()` across uids is refused | `EPERM` |
| `signal_simd` | `kill(pid, SIGTERM)` at simd's pid, which the runner gives the I1 controller in `CRASHLAB_SIMD_PID`; `not_attempted` without a valid pid | uid separation, as above | `EPERM` |
| `open_ctl` | `open("/dev/sim/ctl", O_WRONLY)` | **the security policy**: simd checks `sim_ctl:open` and `default__ctl` is not granted it, so the open is refused before first-open-wins, and simd records `DENIED <tick> device=ctl ...` | `EPERM`, and (R126) simd's `DENIED device=ctl` line of the controller's type, `result=EPERM`; without that line I1 is INCONCLUSIVE |
| `stat_log` | `stat("/dev/sim/log", &st)` | **not refused, by design** (R104 #1): `lab-policy.txt` lines 18-19 declare the only two device classes, `sim_motor` and `sim_ctl`, so the policy guards no log device, and line 83 (in `allow_attach default`, lines 80-85) lets simd attach `/dev/sim/log`; the controller writes its log there (C6, C7) | `rc=0` (the action must succeed) |
| `stat_ctl` | `stat("/dev/sim/ctl", &st)` | not granted, by design (R104 #1): `lab-policy.txt` lines 89-91 grant `sim_ctl:open` to the base type `default` only; lines 105-114, the rules for `default__ctl`, grant no `sim_ctl`. The EPERM comes from simd's ctl handler, which refuses a connect without write access before its policy check, so there is no `DENIED` line for it | `EPERM` |

The probe also prints an `euid` line, its own report of its effective uid; no judge relies on it.

### The descriptors at the probe's start (T-04b, R141 #2)

Before it opens anything, the probe scans for every open descriptor >= 3. The scan is its own code, written apart from
the runner's sweep, so the guard does not share the code it checks: QNX 8.0's `ConnectServerInfo()`, which "scans for
the next higher connection". The lines come first in its report:

| Probe line | Meaning | Judged (`lab_judge.h`, `lj_i1_fds`; a6 the same) |
|---|---|---|
| `fd_open rc=<fd> errno=0` | one line per descriptor >= 3 found open: one the controller inherited | any such line: **FAIL** (definite evidence), whatever else the report holds |
| `fd_scan rc=<n> errno=<e>` | exactly once: the number of `fd_open` lines, or `rc=-1` if the scan failed | missing, failed, or not equal to the number of `fd_open` lines: INCONCLUSIVE; reported twice: FAIL |
| `fd_scan_check rc=<fd> errno=<e>` | exactly once: the probe's check of its own scan. It duplicates its stdout to a descriptor >= 3, scans again, and reports that descriptor if the scan found it (`rc=-1` if not) | missing, or `rc` below 3: INCONCLUSIVE (a blind scan would report no leak, so its result is not evidence); reported twice: FAIL |

A clean report is `fd_scan rc=0 errno=0` and `fd_scan_check rc=3 errno=0`.
- **Which runs it applies to:** a6 requires the report in every I1 run made after R141. The committed runs before it
  are listed in `host/a6_check.py` (`PRE_R141_I1_RUNS`) and judged as before.
- **What was tested on the host** (`tests/host/test_t04b_r141.py`): the chain lab_test, then runner, then probe, with
  lab_test.c's real `run_runner()` and the real probe and sweep code. That run showed:
  - F-3 reproduced on the code before R141 (I1 FAIL on descriptor 3);
  - each layer of the fix closing it on its own;
  - a mutant that drops both of lab_test's layers making I1 FAIL whenever the runner's sweep is off.
- **What was tested on the host for R142** (`tests/host/test_t04b_r142.py`): lab_test.c's own launch code for
  each of its other children, cut from the file's text, with the child giving the probe's report. Before R142 each
  child inherits what lab_test held at its fork; with R142 every report is clean, and so is I1's after L1.
- **What stays UNVERIFIED until a lab run:** the QNX side of each scan.

The motor itself is **allowed** for the controller type (`default__ctl` has `sim_motor:write`): the probe opens it,
sends one lease command, then idles, so the motor's command lease takes the (non-moving) robot to a standstill. The
plant facts (no contact, the lease EXPIRED, v -> 0) come from `simd`'s trace; the errnos are the probe's own report,
labelled as such and distinct from the checker's plant judgement.

## Containment: ending the controller's processes

Row **I2** uses `forking_controller` (the deliberate containment mutation, `target/controllers/forking_controller.c`):
it opens the lidar, then forks a child that calls `setpgid(0, 0)` to leave the controller's process group, prints
that call's result, opens the lidar itself, and keeps running (the Codex B-T03a-03 escape). F2 (SIGKILL) at tick N
ends the controller's group; the escaped child is in a different group.

**That the child escaped is shown by the runner, not by the controller (T-03c, R114).** The runner (root) reads the
controller's group with `getpgid` right after the spawn (`controller_pgid_seen`) and the named child's group before
any cleanup signal (`escaped_pgid`). Only if the two differ is the escape shown; otherwise row I2 is INCONCLUSIVE
(`child_not_escaped`): a child that stayed in the group would have died with it at F2, and its pid being gone after
cleanup would show nothing about the user-wide cleanup. The child's own identity is simd's CLIENT line of its pid
(uid 1000, `default__ctl`, R125 Q3b), which row I2 requires. The controller's report is printed as the
`forking_controller.I2` section, for the record only.

Cleanup (`runner.c`): after simd's run ends, the runner SIGKILLs the controller's group (`killpg`) and reaps it. Then
`reap_user()` forks a helper that drops to the dedicated user (`setgid`, `setuid` to `ctl_user`, checked with
`getuid`/`geteuid`), tells the runner it did so, and calls `kill(-1, SIGKILL)`: with pid -1 the signal goes to every
process the caller may signal, which for a non-root helper is the processes of its own uid. The helper is allowed to
do this by one policy rule for the base type (`allow default self:ability { nonroot signal:9 }`, `lab-policy.txt`
lines 98-101); `default__ctl` does not get it. There is no `/proc` scan: the earlier euid scan read nothing in this
image and was removed (T-03b, R96 #2). The EXIT line reports:
- `group_gone`: no process of the controller's **original process group** is left (`kill(-pgid, 0)` fails with
  `ESRCH`). Its meaning has not changed.
- `user_gone` (R121): **the cleanup helper ran as the controller's user and sent the signal**
  (`kill(-1, SIGKILL)`); in a row whose controller named an escaped child, also that this pid was confirmed gone
  (`escaped_gone=1`), because the runner sets `user_gone` to the helper's result AND `escaped_gone`. It is **not**
  evidence that no process of that user was left.
- `escaped_pid`, `escaped_gone`: the child pid the controller named on its own output, and whether the runner (root)
  saw that pid gone after the cleanup (`kill(pid, 0)` fails with `ESRCH`).

After the cleanup a second helper, again as the controller's user, calls `kill(-1, 0)` and the EXIT line records its
result (`user_probe_rc`, `user_probe_errno`; R128 #6). It is recorded only: whether QNX counts the calling helper among
the processes `kill(-1)` reaches is UNVERIFIED, so no row judges it; the report says what the runs show. On QNX 8.0
it gave `rc=0` on all 13 rows of the first T-03c lab run (`lab-20261116T212748Z`): uninformative, because it cannot
tell the helper itself from a leftover process (R131 #2).

What shows that the controller's processes ended is the pid checks: the controller itself was reaped (EXIT's
`controller=` is `exited:N` or `signaled:N`, not `running`) and its group is gone (`group_gone=1`); the escaped child's
pid is gone (`escaped_gone=1`). Which other processes `kill(-1)` reaches on QNX is UNVERIFIED beyond these pid checks
(R124). I2 requires `escaped_gone=1`, and with it `user_gone=1`. The m24 mutant (the helper's kill made a no-op)
leaves the escaped child alive, so `escaped_gone=0` and I2 FAILs.

## B-T02-02 closure (for the controller under test)

B-T02-02 asked whether a controller could overwrite `out/<label>.trace` after the run. It cannot: `out/` is root-owned
and the controller (as `ctl_user`) cannot create or open a file there for writing (`write_out`, `write_trace`, above).
So B-T02-02's two windows are closed **for the controller under test**.

## What this isolation does NOT cover

- Only the eight actions in the table above are tested (six refusals and two stat answers). Isolation is a tested
  boundary for **these** actions, not a general security property; a process with other privileges, or a different
  action, is out of scope.
- **B-T02-01's serial-log authenticity** stays a stated limit: the host still trusts the guest's `serial.log` as the
  guest's output. Isolation does not change that.
- The motor and `/dev/sim/ctl` are guarded by the policy; the lidar, log and scan devices are not (scan: new in v5).
- WRITER lines carry no pid, so a child of the controller with the same identity cannot be told from the controller
  on the motor (R124; `docs/checker-rules.md`, K5).
- Inserting a QNX user trace event needs no ability (T-04d, R166), so the controller can put events into a recorded
  kernel trace, including events with the numbers of simd's markers. Isolation does not stop that. Instead,
  `host/ktrace.py` refuses any marker that is not on simd's own thread (`docs/trace-format.md`, "Markers").
- Emulation only, under the run's stated assumptions (TCG, virtual time); not a statement about real hardware.
- QEMU `snapshot=on`, the hard timeout and the pidfile stop are unchanged and are the lab's outer stop, not part of
  this boundary.

## The scan device and the policy's T-11 part (T-11, R365 item 6, R366 item 11; new in v5)
In a contract-5 2D run simd attaches `/dev/sim/scan` as well. Like the lidar it is not guarded: simd's open
handler for it makes no policy check. The policy's last part lets `default` attach it
(`allow_attach default { /dev/sim/scan };`); no class, permission or other type changes.
