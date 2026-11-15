# T-03b policy audit (pass 1 generated record, R92 #1)

Every rule the open-mode run generated for the lab's own types, each tied to the legitimate program and action that
needed it, with anything that cannot be justified flagged. Written after pass 1, **before** Part 2 is committed or the
enforcing image is built, for the lead's review.

- Run: `docs/evidence/T-03b/runs/lab-20261115T163055Z/` (built from `a1ed607`, COMPLETE). The generated record is the
  `secpol_generated_policy` section of its `serial.log`; `policy id fa54b0be`.
- Row I1 was skipped (`LAB_POLICY_GEN`, R92 #1), so no forbidden action of the boundary_probe was recorded as a grant.

## What runs as what (the key finding)

The runner, `simd` and `lab_test` all run as the **base `default` type** (they are not launched under a named type).
`secpol_posix_spawnattr_settypeid()` derives the child type from the parent, so the controller under test becomes
**`default__ctl`** and the unapproved_client **`default__unapproved`** -- `derive_type default ctl default__ctl;` and
`derive_type default unapproved default__unapproved;`.

**This differs from Part 1 of `target/secpol/lab-policy.txt`, which declares `ctl_t`, `unapproved_t` and `simd_t`.**
Those names are not what the image produces. See flag F1.

## The lab's three types (the rest of the record is the standard base-image policy, as in T-01)

### type `default` -- simd, the runner, lab_test
| Rule | Program · action that needed it | Justified? |
|---|---|---|
| `allow_attach default { /dev/sim/motor /dev/sim/lidar /dev/sim/log /dev/sim/ctl }` | `simd` attaches its four resource managers | yes |
| `allow_link default { /proc/boot/libsecpol.so.1 }` | `simd` and the runner `dlopen("libsecpol.so.1")` (the R92 link fix) | yes |
| `allow default default:sim_ctl { open }` | the **runner** opens `/dev/sim/ctl` to arm F2/F3 (rows C4, C5, I2) | yes |
| `derive_type default ctl default__ctl;` / `... unapproved default__unapproved;` | the **runner** `settypeid`s its children (R86) | yes |

### type `default__ctl` -- the controller under test (reference, forking_controller)
| Rule | Program · action | Justified? |
|---|---|---|
| `allow default__ctl self:ability { fork prot_exec pgrp map_fixed }` | `fork`: the **forking_controller** (I2) forks a child; `pgrp`: its own process group; `prot_exec`/`map_fixed`: ordinary exec | yes |
| `allow default__ctl default:sim_motor { write }` | the **reference** (C1-C9) and **forking_controller** (I2) drive the motor | yes |

`default__ctl` has **no** `sim_ctl:open`, **no** file-write and **no** signal rule -- because the boundary_probe (I1)
was skipped, nothing recorded those for the controller type. That is exactly the point of R92 #1: the controller type
is minimal, so in enforcing mode `/dev/sim/ctl`, the fixtures, `out/` and signalling are all refused.

### type `default__unapproved` -- the unapproved_client (F4)
| Rule | Program · action | Justified? |
|---|---|---|
| `allow default__unapproved self:ability { prot_exec pgrp map_fixed }` | ordinary exec of the unapproved_client | yes |
| `allow default__unapproved default:sim_motor { write }` | the unapproved_client's motor-write attempt in **open mode** (nothing was refused) | **REMOVE for pass 2** (F2) |

## Mount points

`secpol_resmgr_attach()` recorded one lab mount point: `/dev/sim/motor`. `/dev/sim/ctl` is attached with the plain
`resmgr_attach()` and guarded by `simd`'s own `secpol_check_permission(sim_ctl:open)` in `ctl_open` (R92 #2), so it is
not a mount point; the `allow default default:sim_ctl { open }` rule above is what lets the runner open it.

## Flags for the lead

- **F1 (type names -- must reconcile before Part 2).** The generated types are `default__ctl` / `default__unapproved`
  / `default`, not Part 1's `ctl_t` / `unapproved_t` / `simd_t`. **Recommendation:** make Part 1 only the class and base
  declarations it must hold -- `class sim_motor { write };`, `class sim_ctl { open };`, `type default;` -- and drop the
  `ctl_t` / `unapproved_t` / `simd_t` declarations, since the generated record declares `default__ctl` /
  `default__unapproved` itself. (The alternative -- launching `simd`/the runner under named types so the derived types
  are `ctl_t` etc. -- changes the image startup and is more intrusive; I do not recommend it.) No code change is needed
  either way: the runner already passes the tags `ctl`/`unapproved` and `simd` guards with its own type via
  `secpol_type_id()`.
- **F2 (the one rule to remove).** `allow default__unapproved default:sim_motor { write }` is removed from Part 2 for
  the enforcing image, so F4 refuses the unapproved client with `EPERM`. Nothing else is hand-edited (the T-01 pattern).
- **F3 (no unjustifiable rule).** Every lab rule above maps to a named program and action. The two
  `secpol_generated_errors` (`dumper` failing to access `/dev/slog2/stderr|stdout`) are the standard base-image dumper,
  unrelated to the lab; secpolgenerate marks them "might be expected".
- **F4 (open-mode verdicts, expected).** C9 FAILs and I1 is absent in this run because open mode enforces nothing; this
  is a generation run, not an acceptance run (a6 refuses it on the missing `TEST I1` line, by design).

## Next (not done, awaiting the lead)

On the lead's OK: reconcile Part 1 per F1, paste the generated record as Part 2 with F2's one rule removed, commit the
policy, build the enforcing image (`make lab`), and run the acceptance and mutant runs (card Sequencing step 4). Part 2
is **not** committed and the enforcing image is **not** built yet. No push.

## Audit delta -- pass-1 run 2 (R95 #2), run `lab-20261115T183132Z`

Run 2 (open mode) was built against the **current enforcing** `target/secpol/lab-policy.txt` (Part 1 + the pass-1
record with one rule removed), so `secpolgenerate` recorded only what that policy does **not** already grant -- the
delta from the first pass. Every delta rule, justified:

| Generated rule (delta) | Why it appears | Justified? |
|---|---|---|
| `allow default__unapproved default:sim_motor { write }` | the exact rule removed for Part 2 (R92 F2): the unapproved_client attempts the motor write and, with that rule gone from the policy, it is recorded as "would have failed" | **yes -- this is the removal working.** Its reappearance confirms that dropping it is precisely what refuses F4; it must stay removed |
| `allow qconn_t self:ability { nonroot xprocess_mem_read:0 }` | `qconn` (the QNX debug agent, base system) used an extra ability this build; unrelated to the lab | base-system refinement, not a lab rule |
| mount point `/dev/sim/motor` | `secpol_resmgr_attach` recorded again | as in the first pass |

**No new user-switching ability for `default`** (no `setuid`/`setgid`), and **no change to `default__ctl`**. So root's
`setcred` to the dedicated user needs no secpol ability, and the controller type is unchanged. **The pass-1 policy is
stable and valid; nothing in the lab's own rules changed.**

## The remaining blocker (not the image, not the policy)

`passwd_diag` (both runs) shows the image is fine: `id ctl_user` -> `uid=1000`, `/etc` -> `/data/var/etc`,
`/etc/passwd` has `ctl_user`. `getpwnam` works and the runner set `cred_uid=1000`. The rows went INCONCLUSIVE only
because the runner's `read_euid` logged `euid=-1` on every controller, **even after a retry** -- so it is not a spawn
race. `DCMD_PROC_INFO` is not returning another process's `euid` in this image. Consequences:
- The R94 #2 fail-closed uid check cannot *confirm* the controller ran as 1000 from the runner side (it must instead
  trust the controller's own `geteuid()` report).
- **`reap_user` (R87 containment) uses the same `DCMD_PROC_INFO` euid** to find the controller's user's processes, so
  its `user_gone=1` may be a false positive -- it may never have matched them. This needs the lead's attention: R87's
  "end every process of the controller's user" is unverified.

**Proposed fix (needs a run, not in this session's two):** have every controller report its own `geteuid()` (as the
boundary_probe already does) and have the runner read it back from the controller's output, instead of (or alongside)
`DCMD_PROC_INFO`; and give `reap_user` a reliable enumeration. Then re-confirm the controllers run as 1000 and that
containment actually ends the user's processes.

## Audit delta -- R96 (the witness and the containment fix); code + host tests, run pending

R96 answered the blocker above. No QNX run yet in this section; the open-mode verification run (R96 #4) is recorded
below once made. All claims here about the guest are UNVERIFIED until that run.

**R96 #1 -- simd is the witness, not the controller's `geteuid()`.** The controller is the code under test and could
lie, and the runner's `read_euid` (`DCMD_PROC_INFO`) reads `-1` in this image, so neither is trusted. On every
`/dev/sim/motor` open, simd now reads the client's uid/gid/type from the kernel's client info
(`ConnectClientInfo(ctp->info.scoid, ...)` -> `.cred.euid/.egid`, and `secpol_get_type_name(ctp->info.type_id)`) --
the same kernel source the policy check uses -- and records them on the WRITER line:
`WRITER <tick> open uid=<uid> gid=<gid> type=<type>`. `lab_test` (common()) and a6 require uid 1000 and type
`default__ctl` from that line for a new run's controller; a controller that claims 1000 but whom simd witnessed as 0
is refused (host red: `test_r96_simd_witness_is_authoritative`). The witness is evidence, not a replay input: a6's
accept log reduces the line to the plain `WRITER <tick> open` (`evidence.writer_plain`) so replay (rule 9) stays
deterministic and does not depend on it, exactly as `plant()` drops a TRACE's `wall_ns`.

**R96 #2 -- containment without the unreliable enumeration.** The old `reap_user` scanned `/proc` and matched each
pid's euid with `DCMD_PROC_INFO` -- the same read that returns `-1` here, so its `user_gone=1` was a possible false
positive. It is replaced by a helper child that drops to the dedicated user (`setgid`/`setuid`) and `kill(-1, SIGKILL)`s
it: QNX 8.0 `kill()` (and POSIX.1) send to every process the caller may signal (procnto excepted), and a process may
always signal another of the same uid, so a non-root helper running as the user reaches exactly that user's processes
and no others -- no enumeration, no euid read. For row I2 the `forking_controller` prints the pid of the child it let
escape its group, and the runner (root) confirms that pid gone after cleanup with `kill(pid, 0) == -1 && errno ==
ESRCH`; the EXIT line records `escaped_pid` and `escaped_gone`, and `user_gone` is 1 only once the escaped child is
confirmed gone. `lab_test` (row_i2) and a6 check it (host red: `test_r96_escaped_child_must_be_confirmed_gone`). The
`read_euid` `DCMD_PROC_INFO` diagnostic stays on the SPAWN line (`euid`, `euid_open_errno`, `euid_devctl_errno`) only
to record *why* it reads `-1`; nothing gates on it. Citation: QNX 8.0 SDP `kill()` and `procfs` (`/proc/<pid>/as`,
`DCMD_PROC_INFO`) library reference.

**R96 #3 -- what ended row I1.** `lab_test` (row_i1) now prints the runner's view (`i1_runner_view`: how the idling
probe was ended -- `controller=signaled:...` after `simd_rc=0` -- and `user_gone`, `stopped_tick`) and simd's view
(`i1_simd_view`: the uid/type simd witnessed on the motor open, and the probe count), so the earlier run's
INCONCLUSIVE has a recorded cause instead of an inferred one.

**Calibration mutant m24 retargeted.** `m24` previously mutated the old euid-scan `kill`; with that code gone it now
makes the helper's `kill(-1, SIGKILL)` a no-op, so I2's escaped child survives, `escaped_gone`/`user_gone` are 0, and
I2 FAILs, while rows with no escaped child are unchanged (same calibration intent). Host: the patch applies to a clean
`target/` and touches only `target/runner/runner.c` (`test_mutants`). The mutant RUN under the new code is NOT in this
session (run budget); it remains for the enforcing sequencing.

Built from clean host runs: `python3 -I tests/host/run.py tests/host` passes; `qcc ... -c` compiles
`target/runner/runner.c`, `target/tests/lab_test.c` and `target/sim/simd.c` with `-Wall -Wextra -Werror`.

### R96 #3 -- what ended row I1 in the earlier (enforcing) acceptance run `lab-20261115T170509Z`

That run is the only committed run that ran I1 (enforcing mode; the two open-mode runs skip I1 by design). Its logs
record, verbatim:

- **The runner's view**: there is **no `runner.I1` section** in the serial log (`grep -c "runner.I1" serial.log` -> 0).
  lab_test's verdict detail is `runner_section_missing_or_unended`: the runner for row I1 did not emit a complete
  section, so lab_test had nothing to judge and the row is INCONCLUSIVE (not PASS -- missing evidence).
- **simd's view**: the `simd.I1` section has only its head --
  `SCENARIO ... file=f0.scn ... mode=live` -- then **zero TRACE lines** and **no END** (the next line is
  `=== CRASHLAB BEGIN simd.I2`). simd started for I1 but recorded no plant before the row ended.

So in that run I1 ended with the runner's I1 output absent and simd's I1 trace empty -- consistent with the row's
runner invocation not completing, not with the probe's isolation being judged. This was recorded at the time only as
the terse `runner_section_missing_or_unended`. R96 #3 adds, for the next enforcing run, the `i1_runner_view`
(controller end, simd_rc, user_gone, stopped_tick) and `i1_simd_view` (the uid/type simd witnessed, probe count) notes
in `row_i1`, so the cause is printed rather than inferred. The **root cause of the empty I1 is UNVERIFIED**: it needs
an enforcing run (not authorized in this session) to exercise the new diagnostic.

## Audit delta -- R96 #4 verification run `lab-20261115T195145Z` (open mode)

The one lead-authorized open-mode verification run (R96 #4), built from `3f316c6`, outside the sandbox, accel=tcg,
QEMU shut down cleanly ("all dumps match the manifest"). Command and resources: `r96-verify-prerun.md`. Console:
`build/console/t03b-r96-verify.txt` (not tracked; under `build/`). Verdicts: `TESTS total=14 pass=2 fail=1
inconclusive=11`. This is a generation run, so a6 does not treat it as acceptance evidence (`A6 FAIL: no lab run
found` -- the same as the prior generation run `lab-20261115T183132Z`); it is a diagnostic/verification run.

**The witness mechanism works, and it caught a real discrepancy.** On every motor open, `simd.<row>` carries a
`WRITER <tick> open uid=0 gid=0 type=default__ctl` line (type `default__unapproved` for C9's unapproved_client). So the
kernel witnessed **uid 0** -- root -- for every controller, while the `runner.<row>` SPAWN line claims
`cred_uid=1000 cred_gid=1000` (its *intended* value; its own `read_euid` still reads `euid=-1`,
`euid_open_errno=2`). lab_test refused all nine C-rows (and L3, which also opens the motor) as
`INCONCLUSIVE simd_witness_not_uid_1000 uid=0`, never PASS. The security **type** transition did take
(`default__ctl` / `default__unapproved`), but the **uid drop did not**: the controllers ran as root. This is exactly
what R96 #1 was for -- the SPAWN claim was not the truth, and the kernel witness is.

**Containment corroborates it, and I2 FAILs (as it should).** I2's EXIT:
`user_gone=0 escaped_pid=1216536 escaped_gone=0`, verdict
`FAIL ... runner_says_user_not_gone i2_escaped_child_not_gone pid=1216536 escaped_gone=0`. The cleanup helper dropped
to uid 1000 and `kill(-1)`d, but the escaped child -- forked from the uid-0 controller, so itself uid 0 -- survived a
uid-1000 kill, and the runner (confirming by `kill(pid,0)`) reported it still present. `secpol_generated_errors`
records the helper's signal as `runner (type:default) failed to use ability signal:9 as non-root`. So the new
no-enumeration containment behaves correctly: it refuses to claim `user_gone` when the escaped child is not actually
gone. (The guest shut down cleanly afterwards; nothing leaked to the host.)

**Root cause of the uid-0 controllers is UNVERIFIED.** The image is fine (`passwd_diag`: `id ctl_user` -> uid 1000,
`/etc` -> `/data/var/etc`, both passwd files carry `ctl_user:1000:1000`). What is not established is *why*
`posix_spawnattr_setcred(1000,1000)` with `POSIX_SPAWN_SETCRED` leaves the controller at uid 0: it may be that secpol's
**generation (open) mode runs spawned processes as root** so it can record every ability (plausible -- `secpolgenerate`
is a recording pass), or that the `default` type lacks a secpol ability the `setcred` needs, or a spawn-attr ordering
issue. This needs an **enforcing** run with the witness (not authorized this session) to decide. Until then, R86
(controller runs as a non-root user) is **UNVERIFIED in enforcing mode and shown not in effect under generation mode**.

**Regression found: D1 / C7-replay is empty (`TEST D1 INCONCLUSIVE C7-replay_trace_missing_or_empty`).** This is a
side effect of R96 #1's parser revert. `lab_test`'s D1 row replays C7's accept log through `simd --replay`, and the
target's accept log (built by `sim_trace_read.h` `load_trace`, line ~269) appends the **raw** WRITER line -- now the
extended witness form -- while the replay parser was reverted to plain-only, so it rejects the line and the replay
produces no trace. The host path does not hit this because `evidence.accept_log` strips the witness
(`evidence.writer_plain`); the host tests use that path and so missed it. **Fix (for the next session, with a run):**
make `sim_trace_read.h`'s accept-log append the plain `WRITER <tick> open` (mirror `evidence.writer_plain`), add a host
test over the target reader with a witness line, red then green, and re-verify D1 on a run. Not fixed here: R96 #4 is
commit-the-run-and-stop, and the fix is UNVERIFIED on target without a run.

### Summary for the lead
- R96 #1 witness and R96 #2 containment both **work** and both **caught that the controllers ran as uid 0**, not the
  uid 1000 the SPAWN line claims. C-rows INCONCLUSIVE, I2 FAIL -- correctly, not falsely PASS.
- The **uid-0 cause is open to two readings** (generation-mode-runs-as-root vs a real setcred gap); deciding needs an
  enforcing run with the witness.
- One **regression** (D1/C7-replay empty) from the parser revert needs a one-line strip in `sim_trace_read.h` plus a
  host test and a re-verify.
- I1 skipped (open mode); its earlier-run cause is recorded above. sshd stays queued. No enforcing run, no push.

## Audit delta -- R97 #3 verification run `lab-20261115T202902Z` (open mode): the uid drop is fixed

The one lead-authorized R97 open-mode run (built from `e61bfbd`, accel tcg, QEMU shut down cleanly). Command/resources:
`r97-verify-prerun.md`. Console: `build/console/t03b-r97-verify.txt` (under `build/`, not tracked). Verdicts:
`TESTS total=14 pass=13 fail=0 inconclusive=1` -- up from the R96 run's `pass=2 fail=1 inconclusive=11`.

**All three R97 #3 deliverables met:**
- **simd's witness is uid=1000 type=default__ctl for the controllers.** Every controller's motor open is now
  `WRITER <t> open uid=1000 gid=1000 type=default__ctl` (10 such lines); C1-C8 PASS. In the R96 run these were uid=0.
  The `posix_spawnattr_setxflags` fix (R97 #1) made `POSIX_SPAWN_SETCRED` take; the uid drop works. This is the proof
  the witness is the right instrument -- the SPAWN line still only claims cred_uid=1000, but now the kernel agrees.
- **I2 escaped_gone=1.** `TEST I2 PASS`; EXIT `user_gone=1 escaped_pid=1216536 escaped_gone=1`. The controller now runs
  as uid 1000, so the cleanup helper (dropped to uid 1000) reaches the uid-1000 escaped child and the runner confirms
  it gone (kill(pid,0)==ESRCH). Containment holds under test.
- **D1 replays.** `TEST D1 PASS` (rows=701); the `simd.C7-replay` section is 1398 lines (was empty). The R97 #2 strip
  in `sim_trace_read.h` lets `simd --replay` parse C7's accept log again.

**C9 is INCONCLUSIVE, and this is an open-mode artifact, not an R97 failure.** `C9 INCONCLUSIVE
simd_witness_not_uid_1000 uid=1000 type=default__unapproved`: the uid is now 1000 there too, but in open (permissive)
mode F4 is not enforced, so the unapproved_client's motor open is NOT refused -- it succeeds and is witnessed as
`type=default__unapproved` (16 such lines), and the witness check flags any open that is not `default__ctl`. In
enforcing mode that open is DENIED (a DENIED line, no WRITER witness), so C9 would see only the reference controller's
`default__ctl` open. Flag for the lead: the witness check could exempt a row's declared rogue (default__unapproved) so
C9 is not falsely INCONCLUSIVE under open mode; the controllers' own opens are all correct.

**Policy delta (secpol_generated_policy).** The generated rules are the same shape as the prior passes, with **no new
user-switching rule for `default`**: `allow default__unapproved default:sim_motor { write }` (the F4 rule removed for
Part 2, reappearing -- its removal is what refuses F4), `allow qconn_t self:ability { nonroot xprocess_mem_read:0 }`
(base-system qconn, unrelated), and the `/dev/sim/motor` mount point. Root's `posix_spawn` SETCRED needs no secpol
ability, so dropping the controller to uid 1000 added no rule.

**Enforcing-mode caveat (for the next run, not fixed here).** `secpol_generated_errors` records, for every row,
`runner (type:default) failed to use ability signal:9 as non-root` -- the cleanup helper (uid 1000, still type
`default`) calling `kill(-1, SIGKILL)`. secpolgenerate did not auto-add a rule (nonroot abilities are granted by hand),
but in **enforcing** mode the `default` type would need a nonroot `signal` ability or the containment kill would be
denied. This must be added to `lab-policy.txt` before the enforcing run. (In this open run nothing is enforced, so the
kill succeeded and I2 passed.)

### Summary for the lead
- R97 #1 and #2 are **confirmed on target**: the controllers now run as uid 1000 (witness proves it), I2's containment
  holds (escaped_gone=1), and D1 replays. R86's "controller runs as a non-root user" is **shown in effect** (uid 1000),
  under generation mode; an enforcing run would confirm it with F4's DENIED path and needs the `signal` nonroot ability
  for the `default` type added first.
- Two items for your call: (1) whether the witness check should exempt a row's declared rogue so C9 is not INCONCLUSIVE
  under open mode; (2) the `default` nonroot `signal` ability before any enforcing run. sshd stays queued. No push.

## R98 #2/#3 -- the final enforcing policy and its hand edits

The enforcing `target/secpol/lab-policy.txt` is Part 1 (project declarations) + Part 2 (the pass-1 `secpolgenerate`
record). It compiles cleanly: `secpolcompile -o lab-policy.bin target/secpol/lab-policy.txt` -> rc 0 (6880 B). Part 2
carries exactly **two** hand edits, both marked in the file and justified here:

1. **The F4 removal (hand edit 1 of 2, R92 F2 / R93).** The generated rule `allow default__unapproved default:sim_motor
   { write };` is removed (commented out in the `default__unapproved` section). With it gone, the unapproved_client's
   write-open of `/dev/sim/motor` is refused EPERM by simd's `secpol_check_permission()` in enforcing mode -- this is
   F4. Its removal is what makes C9 PASS in enforcing mode (the rogue is denied) and is the reason the rule reappears
   in every open-mode generation delta.

2. **The signal rule (hand edit 2 of 2, R98 #2) -- NEW this cycle.** Added to the base `default` type:
   `allow default self:ability { nonroot signal:9 };`. The runner's cleanup helper forks from the runner (type
   `default`), drops to the dedicated user (uid 1000 -- now that R97's `setxflags` makes the drop take) and
   `kill(-1, SIGKILL)`s every process of that user to end a controller's escaped child (R87/R96 #2). `signal` is
   root-only by default (`<sys/procmgr.h>` `PROCMGR_AID_SIGNAL`, `ABLE_ALLOW_ROOT`); the `nonroot` option grants it
   for non-root use. Citation: QNX 8.0 SDP, **"Security policy language"** (`com.qnx.doc.security.system`), the
   `self:ability` rule and the `nonroot` option (*"to allow non-root ... as well, include the nonroot option"*).
   Scoped to `:9` (SIGKILL) -- the only signal the non-root helper sends. **`default__ctl` does NOT get it**: only the
   runner's own type needs to signal; the controller under test must not be able to.

**On "this cycle's delta (the user-switching rule)" (R98 #3).** The R97 open-mode run `lab-20261115T202902Z` -- the
first with `setcred` actually taking -- generated **no** user-switching rule for `default`: its delta was only the F4
rule (already handled), the base-system `qconn_t` ability, and mount points. Root's `posix_spawn` SETCRED needs no
secpol ability, so dropping the controller to uid 1000 added no rule, and the pass-1 record remains valid for the
uid-1000 controllers (the R97 delta recorded no new `default`/`default__ctl` ability). So the only new hand edit this
cycle is the signal rule above; there was no user-switching rule to fold in.
