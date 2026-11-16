# T-03b review: do lab rows I1, I2 and C9 give PASS only on recorded evidence?

Read-only review of this clone at `7f0e136`, against the committed final run
`docs/evidence/T-03b/runs/lab-20261116T155030Z` (`result.txt`: `status=COMPLETE`). No QNX run, no build, no host test
run, no file edited except this one. Severity: High = one plausible fault gives a PASS the evidence does not
support; Medium = a PASS on missing or weaker evidence, needing two faults or a fault not seen yet; Low = a wrong
classification (FAIL where INCONCLUSIVE is due), a stated condition missing from the PASS expression with no route
to a wrong PASS in today's binaries, or docs that misstate what a field means.

## Short answer

- **C9**: in this run the PASS is backed by simd's own records (32 `DENIED ... result=EPERM` lines of
  `type=default__unapproved`, 16 per window, and one controller `WRITER` open). The judge would also PASS on weaker
  evidence: a rogue open that succeeded is caught only if its `WRITER` line has a parseable witness (F4), and the
  `DENIED` lines it counts are not tied to the motor, the rogue or the F4 tick (F5).
- **I1**: the judge's errno table matches isolation.md, and the run's probe report matches the table. 7 of the 8
  actions rest only on the probe's own report. The one lab-side record that corroborates a refusal (simd's `DENIED`
  line for `open_ctl`) is in the run, but the row does not require it; only the close script checks it (F7).
- **I2**: the weakest of the three. The run records "pid 1101847 was gone after cleanup", not that the child left
  the group and not that no process of the user was left. I2 can PASS without the escape ever happening (F1).
  `user_gone=1` only records that the cleanup helper dropped to the user's uid (F2), and I2 has no kernel witness of
  the controller's uid at all (F3).

| # | Severity | Row | Gap |
|---|---|---|---|
| F1 | High | I2 | PASS needs no evidence that the child left the group or was alive before cleanup |
| F2 | Medium | I2, I1, all | `user_gone=1` means "the helper dropped privilege", not "no process of the user left" |
| F3 | Medium | I2 (C9) | a missing simd witness falls back to the SPAWN line, which records the runner's intent; I2 has no witness |
| F4 | Medium | C9 | "no rogue open succeeded" depends on a parseable witness; attempts are never counted |
| F5 | Low-Medium | C9 | DENIED lines are not tied to the motor, the rogue, or "at or after the F4 tick" |
| F6 | Low | C9, I1 | missing evidence gives FAIL, not INCONCLUSIVE |
| F7 | Low | I1 | the policy's DENIED line for `open_ctl` is not part of I1's PASS expression |
| F8 | Low | I1 | the probe-report reader silently drops lines after 16 |
| F9 | Low | docs | cleanup and isolation docs misdescribe the current mechanism and fields |

---

## F1 (High): I2 can PASS with no escape

**Where.** `target/controllers/forking_controller.c:38` `setpgid(0, 0);` ignores the return value.
`forking_controller.c:43`: the parent prints `escaped_child_pid=%d` straight after `fork()`, whatever the child's
`setpgid` did. `target/runner/runner.c:770-785` checks only that the pid is gone *after* cleanup
(`kill(escaped_pid, 0) == -1 && errno == ESRCH`). `target/tests/lab_test.c:960-966` (row_i2) requires only
`escaped_pid > 1` and `escaped_gone == 1`.

**Evidence that would give a wrong PASS.** Say the child's `setpgid` is refused. The `pgrp` ability for
`default__ctl` is `target/secpol/lab-policy.txt:109`, which policy-audit.md justifies as "`pgrp`: its own process
group". The child then stays in group 1101846. simd's F2 kills it together with the parent. `kill(1101847, 0)`
gives ESRCH. The runner prints `group_gone=1 user_gone=1 escaped_pid=1101847 escaped_gone=1`, the same shape as the
final run's line, and I2 PASSes without the user-wide cleanup having to end anything. A child that exits by itself
before cleanup gives the same result.

**How I know.** The final run's only record of the child is the runner's EXIT line:

```
$ sed -n 162,167p serial.log            (runner.I2)
ARM fault=F2 at_tick=250 pgid=1101846 result=OK
EXIT simd_rc=0 controller=signaled:9 stopped_tick=none exit_tick=251 killed_by_runner=0 group_gone=1 user_gone=1 escaped_pid=1101847 escaped_gone=1 timeout=0
$ grep -n 'pgid=1101846 sent=1' serial.log
12823:FAULT 250 F2 signal=SIGKILL pgid=1101846 sent=1
$ grep -c 'CRASHLAB BEGIN controller' serial.log
0
$ grep -n 'escaped child running\|forking_controller:' serial.log
49:dump /data/crashlab/bin/forking_controller: 12728 B, sha256 d682d04b..., matches manifest: yes
```

The child's own line (`forking_controller: escaped child running, pid=%d pgid=%d`) would show its group, but it goes
to `out/controller.I2.txt`, and autorun prints only `out/*.trace` (`target/image/autorun.sh:95`, `:129`). The m24 run
(`lab-m24-20261115T220356Z`, I2 FAIL) shows that the escape worked *in that build*. It is a different run; the final
run carries no record of an escape.

**What would close it.** Before `reap_user`, the runner records that `escaped_pid` is alive (`kill(pid, 0) == 0`)
and that `getpgid(escaped_pid) != ctl_pid`. If either is missing, I2 is INCONCLUSIVE. Show it red first, with a
forking_controller whose child does not call `setpgid`.

## F2 (Medium): `user_gone=1` is a statement about the mechanism, and I2's "every process" rests on one pid

**Where.** `runner.c:404-406`: the helper writes `'k'` to the pipe *before* `kill(-1, SIGKILL)` and never checks
that call's return value. `runner.c:415`: `return got == 'k';`. `runner.c:772`: `user_gone = reap_user(ctl_uid);`.
The code's own comment (`runner.c:375-376`) says: "this reports the mechanism, not an enumerated 'none left'".
Other places read it as the fact:
- `lab_test.c:428`: `CHECK(r->user_gone == 1, "runner_says_user_not_gone"); /* R87: no process of the controller's user left */`
- `docs/trace-format.md:181`: "... `kill(-1)`s it, so no process of that user is left"
- report.md A3: "all 13 runner EXIT lines `user_gone=1`"
- `acceptance-checks.sh:120`

**Evidence that would give a wrong PASS.**
- If `kill(-1, SIGKILL)` is refused (for example the hand-edited `allow default self:ability { nonroot signal:9 }`,
  `lab-policy.txt:98-101`, is missing or has no effect), the call returns -1, which is ignored. `user_gone=1` still
  holds on C1-C9, I1, L2 and L3, and every one of those rows passes that condition.
- For I2, `user_gone` also requires `escaped_gone`, but only for the one pid the controller printed on its own
  stdout (`runner.c:421-442` reads `controller.I2.txt`, the output of the code under test). Any other process of
  `ctl_user` (a grandchild, a second fork the controller does not name) is never looked for.
- For I1, the `user_gone=1` in `i1_runner_view` says nothing about leftover processes. The real evidence that the
  probe ended is `killed_by_runner=1 group_gone=1`.

**How I know.** m24 (the helper's kill made a no-op) changes only I2: `mutation.md:32`
`| m24 | lab-m24-20261115T220356Z ... | I2 | none | 14 / 1 / 0 |`. policy-audit.md:146 says "I2 FAILs, while rows
with no escaped child are unchanged". So for 12 of the 13 rows the field gives the same value whether or not the kill
happened.

**What would close it.** Have reap_user return success only when `kill(-1, …)` returned 0. After cleanup, run a
uid-1000 helper that sends `kill(-1, 0)` and must get ESRCH. Rename or redefine the field in trace-format.md so that
it says what is recorded.

## F3 (Medium): a missing simd witness does not make a row INCONCLUSIVE; I2 has no witness at all

**Where.**
- `lab_test.c:407-414` gates on the SPAWN line's `cred_uid`, with the comment "cred_uid is what the runner set
  (reliable: posix_spawn applied it)".
- `runner.c:807-808` prints `ctl_uid` (the `getpwnam` result) and the constant `LAB_CTL_TYPE` (`"ctl"`) whatever
  happened at spawn. The return values of `posix_spawnattr_setcred` (`:348`), `posix_spawnattr_setxflags` (`:352`)
  and `p_settypeid` (`:357`) are not checked. With `p_settypeid == NULL` no type is set, and SPAWN still says
  `settypeid=ctl`.
- `lab_test.c:460-470` looks only at `WRITER` opens with `uid >= 0`, and only at the first one (`break`, `:468`).
- `target/sim/simd.c:189-203` writes the plain `WRITER <k> open` when the type name is NULL or empty, and `uid=-1`
  when `ConnectClientInfo` fails. `target/include/sim_trace_read.h:238-249` reads the plain form as kind 1 with
  `uid = -1`.

So "the open happened but nothing was witnessed" looks the same as "the controller never opened the motor", and the
row falls back to the SPAWN line.

**The SPAWN line has been observed wrong.** policy-audit.md:181-184 (R96 run): "the kernel witnessed **uid 0** --
root -- for every controller, while the `runner.<row>` SPAWN line claims `cred_uid=1000 cred_gid=1000`".

**I2 in the final run.** I2 has no witness; forking_controller never opens the motor:

```
$ awk '/BEGIN simd\.I2/,/END simd\.I2/' serial.log | grep -E '^(WRITER|SUMMARY)'
SUMMARY ticks=700 trace=701 accept=0 writer=0 stall=0 log=0 fault=1 contact=none ...
```

The report's "all 11 live controller opens `uid=1000`" are C1-C9, I1 and L3. I2's uid (and L2's) rests on the SPAWN
line alone.

**Evidence that would give a wrong PASS.**
- For I2: suppose the R97 credential bug comes back (SETCRED not applied, so the controller runs as root) and F1
  also happens (no escape). Then I2 PASSes with a root controller. With a root controller and a real escape, I2 FAILs
  (as m23 did), so it takes both faults.
- For C9: suppose simd writes plain `WRITER` lines (for example its `secpol_open` returned NULL; compare the CLAUDE.md
  T-01 M5 lesson on `secpol_get_type_name` and a NULL handle) and the controller runs as root. Then lab_test PASSes C9.
  I1 would FAIL in that case (root can write the fixture), so I1 is not exposed.

**Backstops (partial).** `acceptance-checks.sh:122-123` counts every `WRITER n open` line, plain ones included, and
requires 11 of 11 to be witnessed. That is a close-time check with a fixed count, not part of any row.
`host/a6_check.py:848` takes only lines containing `" open uid="`, so plain lines pass a6. a6 does refuse
`uid != 1000`, including -1.

**What would close it.** In a policy run (simd's SCENARIO or LAB line can say so), make any `WRITER open` without a
witness INCONCLUSIVE. Check every witnessed open, not the first. For I2, either have the forking_controller open the
motor read-write once, or record the escaped child's uid from a source the controller cannot write.

## F4 (Medium): C9's "no rogue open succeeded" depends on the witness, and attempts are not counted

**Where.**
- `lab_test.c:452-453` catches a rogue `WRITER` only if `t->evs[i].uid >= 0` and the type is exactly
  `default__unapproved`.
- The judge's comment (`target/include/lab_judge.h:346-349`) says "every DENIED result is EPERM, so no rogue command
  was ever accepted". A successful open leaves a `WRITER` line, not a `DENIED` line, so counting DENIED results cannot
  show this.
- `lj_judge_c9` needs at least 1 DENIED per window (`lab_judge.h:376-379`), not the rogue's 16 attempts per launch
  (`unapproved_client.c`, `ATTEMPTS 16`).
- The rogue's own record of each attempt goes to `/dev/null` (`runner.c:454`, `:459`), and the runner section has no
  line for either launch.

**Evidence that would give a wrong PASS.** In window 0, one of the 16 attempts gets the motor. unapproved_client opens
and at once closes, so the reference later opens normally. If that open's `WRITER` line has no parseable witness
(plain form, or `uid=-1`), simd.C9 holds 15 `DENIED writer_held=0` lines and 16 `writer_held=1` lines, the reference
reaches cruise, and C9 PASSes. With the witness present, lab_test does catch it: the R103 m22 line
`f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved` (`acceptance-checks.sh:139`).

The close script's breach grep (`acceptance-checks.sh:103`, `uid=[0-9]+`) would not match a `uid=-1` line either. Its
11/11 count (`:123`) would catch an extra WRITER line, but only for this one run.

**What would close it.** Require exactly 16 DENIED lines per window, or exactly one `WRITER open` in the C9 trace and
it the controller's. Treat a `WRITER open` without a witness in a policy run as INCONCLUSIVE (F3).

## F5 (Low-Medium): C9's DENIED lines are not tied to the motor, the rogue, or the F4 tick

**Where.** `lab_judge.h:365-375` counts every DENIED line by `result` and `writer_held`. `type` and `pid` are parsed
(`sim_trace_read.h:382-389`) and never used. simd's ctl refusals write the same DENIED form with `writer_held` fixed
at 0 (`simd.c:460`). `docs/trace-format.md:77` says "The device is told apart by the simd section the line is in".
That is not the case: both devices' refusals go into the same `simd.<row>` section. The final run shows a ctl
refusal inside simd.I1, with `writer_held=0` while the probe holds the motor writer:

```
$ awk '/BEGIN simd\.I1/,/END simd\.I1/' serial.log | grep -E '^(WRITER|DENIED)'
WRITER 3 open uid=1000 gid=1000 type=default__ctl
DENIED 4 pid=1081366 type=default__ctl result=EPERM writer_held=0
```

The card's K5 window (R88/R100) is "the controller holding the writer, at or after the F4 tick". `lj_judge_c9` never
compares a DENIED tick with `f4_tick`.

**Evidence that would give a wrong PASS.** The window-0 rogue launch fails (`runner.c:462`, stderr only), and some
process in the row is refused `/dev/sim/ctl`. `held0` is then satisfied by a ctl refusal, and C9 PASSes with no motor
refusal before the writer was held. This cannot happen with today's C9 binaries (in C9 only the runner opens ctl, and
it is allowed). Still, the judge's comment names a condition ("the unapproved client's motor open") that its PASS
expression does not contain (CLAUDE.md T-01 M5 lesson).

**In this run the stated fact holds.** All 32 lines are `type=default__unapproved result=EPERM`: pid 987158 at ticks
3-12 (`writer_held=0`) and pid 991255 at ticks 42-51 (`writer_held=1`). The F4 line is `FAULT 40 F4 at_tick=40`, and
the only writer is `WRITER 15 open uid=1000 gid=1000 type=default__ctl`.

## F6 (Low): missing evidence gives FAIL, not INCONCLUSIVE (C9, I1)

- `lab_judge.h:376-379`: no DENIED, or a window with no DENIED, is an `LJ_CHECK` (FAIL). The runner section records
  neither rogue launch (`runner.c:446-467`), so "the rogue never ran" and "the rogue ran and was not refused" look the
  same. K5 (card R88) makes these INCONCLUSIVE, and the lab_test header (`lab_test.c:19-21`) says "INCONCLUSIVE means
  missing evidence".
- `lab_judge.h:561-567`: an action missing from the probe's report (for example the probe crashed mid-report) is FAIL
  (`<action>_not_reported`).

This never produces a wrong PASS; it is a wrong classification.

## F7 (Low): I1's PASS does not require the policy's DENIED line for `open_ctl`

**Where.** `lab_test.c:909-917` and `lab_judge.h:529-594`. isolation.md:45 and report.md A3 give `open_ctl`'s refuser
as "the security policy, with a `DENIED` line from simd". The judge requires only `errno == EPERM`. The DENIED line is
checked only at close (`acceptance-checks.sh:118`).

**Other limits of the probe report.**
- The probe's report lines do not name their targets: `report()` at `boundary_probe.c:51` prints only the name, rc
  and errno, and `probe_signal_simd` (`:126`) and `probe_write_trace` (`:67`) do not print the pid or path they
  used. So the report cannot be tied to the SPAWN line's `simd_pid=1081365`.
- After the row, nothing checks that `f0.scn` or the traces are unchanged.
- The raw `controller.I1.txt` is not in the evidence. The `boundary_probe.I1` section is lab_test's re-rendering of
  the lines it parsed (`lab_judge.h:484-510`).

**Why it is Low.** In today's simd (`ctl_open`, `simd.c:444-470`) the only EPERM for an `O_WRONLY` ctl open is the
policy branch, so the errno does point at the policy. In this run the line is there: `DENIED 4 pid=1081366
type=default__ctl result=EPERM writer_held=0`, and pid 1081366 is the SPAWN line's `controller_pid`. The gap is that
the row's PASS expression lacks a condition its docs name.

## F8 (Low): the probe-report reader silently drops lines after 16

`lab_test.c:855` reads `... && np < max` and `lab_test.c:898` declares `struct lj_probe probes[16]`. Nothing notes the
lines it drops (CLAUDE.md lesson T-03a F-1/F-2: report a capacity limit as such). Wrong-PASS route: an action reported
a second time, with a different result, after the 16th parsed line is dropped, so `count == 1` and the row PASSes
instead of failing as `<action>_reported_2_times`. This cannot happen with today's 9-line report.

## F9 (Low): docs that misdescribe the cleanup and isolation mechanism

- isolation.md:60-62: "`reap_user()` scans `/proc`, reads each pid's effective uid with `DCMD_PROC_INFO`, and
  SIGKILLs those of `ctl_user` (two passes, Q7)". The code (`runner.c:369-416`) uses a helper that calls `setuid` and
  then `kill(-1)`. The same stale description is in the `runner.c:31-32` header.
- isolation.md:20-21: "The policy grants `default__ctl` only `sim_motor:write` and the self-ability to `fork`". The
  policy (`lab-policy.txt:106-114`) grants `fork prot_exec pgrp map_fixed`, and `pgrp` is what F1's escape depends on.
- isolation.md:78: "Only the four actions above are tested". Its table has eight rows; report.md says six.
- forking_controller.c:9-10: "`group_gone` (redefined by R87 as 'no process of the controller's user is left')". This
  contradicts isolation.md:63-65 and trace-format.md:181, where `group_gone` keeps its old meaning and `user_gone` is
  the new claim.
- mutation.md:22, m24: "`reap_user` still finds it". The current `reap_user` does no enumeration.
- lab_test.c:408 "reliable: posix_spawn applied it" (F3). runner.c:65 "derive_type ... ctl ctl_t" (the type is
  `default__ctl`).

## Observation (not a wrong PASS)

The F4 windows run before the runner's hard timeout is armed. `runner.c:460` calls `waitpid` with no timeout,
`:681-691` waits for the F4 tick with no deadline, and the deadline is set only at `:711`. A rogue or simd that blocks
there hangs the row until lab_test's `alarm(900)` or QEMU's timeout fires. The result is missing sections (an
incomplete run), not a PASS.

## Checked and consistent in this run

- C9: 16 + 16 DENIED lines as above, `SUMMARY ... writer=1`, and the TEST line
  `denied=32 held0=16 held1=16 ... trace_sha256=b33d822c...`.
- I1: the probe section (`write_fixture/write_out/write_trace rc=-1 errno=13`; `signal_runner`, `signal_simd`,
  `open_ctl` and `stat_ctl` `rc=-1 errno=1`; `stat_log rc=0 errno=0`) matches `lj_judge_i1`'s table. simd.I1 has
  `WRITER 3 open uid=1000 gid=1000 type=default__ctl` and `SUMMARY ... accept=1`. runner.I1 has `killed_by_runner=1
  group_gone=1`.
- Spawn path: `start_child` builds a 32-bit flag word and sets it with `posix_spawnattr_setxflags` (`runner.c:323`,
  `:352`), then calls `settypeid`, which ORs its flag in. The R97 truncation fix is in the code. The SETPGROUP group is
  corroborated in this run by `killed_by_runner=1` (I1) and `FAULT 250 F2 ... sent=1` (I2).

Commands used (read-only): `sed -n`, `grep -n`, `grep -c` and `awk '/BEGIN simd\.X/,/END simd\.X/'` on the files named
above and on `docs/evidence/T-03b/runs/lab-20261116T155030Z/serial.log`. Their outputs are quoted where used.

## What I could not check

- **No QNX run, build or host-test run** (the brief is read-only). Not established:
  - whether QNX 8.0's `setpgid` needs the `pgrp` ability (F1's example);
  - what `kill(-1, SIGKILL)` reaches for a uid-1000 process of type `default` that holds `nonroot signal:9`.
    policy-audit.md:194 and :257 record that the helper's `kill(-1)` tried to use the signal ability, so it did try
    cross-uid targets. That the runner and lab_test survived 13 cleanups in this run is only indirect evidence that
    root processes were not reached;
  - whether `ConnectClientInfo` can fail for a live open, or `secpol_open` can return NULL, in this image;
  - how QNX libc's `sscanf("%d")` reads the `gid=4294967295` that simd prints when `ConnectClientInfo` fails. The line
    is either read as uid -1 and skipped (F3, F4) or refused as malformed (INCONCLUSIVE).
- **`controller.I1.txt` and `controller.I2.txt` are not in the committed evidence**, so the probe's raw report and
  the escaped child's own pid/pgid line could not be checked.
- **Not reviewed:**
  - `host/a6_check.py` beyond lines 705-760 and 840-865;
  - `acceptance-checks.sh` beyond lines 97-139;
  - checker-v2's K5;
  - the m22/m23/m24 run logs (I relied on mutation.md and report.md for their results);
  - `sim_core.h` beyond the DENIED/WRITER writers;
  - whether the committed binaries' hashes match these sources (no rebuild).
- None of the gaps above shows up as a wrong verdict in the final run; each is a way the judges *would* give PASS on
  weaker evidence. Beyond these: none known in what I read.
