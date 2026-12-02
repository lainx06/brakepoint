# T-07b read stop after block A's second run (NEXT 72; R332 Q-L3)

Builder: Opus 5.5 / xhigh, the session of NEXT 71, in a shell that had not loaded the SDP (`compgen -e | grep -c
'^QNX_'` printed 0), HEAD `fabd48b`. Compaction: none at the time of writing. Nothing here booted or ran QEMU: this
stop reads the owner's block A run 2. The row is a learning row, never an E3 row (R332 Q-L3): no verdict, and nothing
below is a finding about E3. Every time below is in emulation (QEMU TCG, two CPUs, `-cpu max`, the e3l learning
image, open security policy mode), one run, one row.

Finished under NEXT 73 (`next-73.txt`, sha256 `2c2e293e…`, next.sh's): the session above was stopped uncommitted at
NEXT 72's step 3 by the stop marker (14:47); a fresh session (Opus 5.5; the effort setting is the owner's and is not
readable from inside the session) in a shell that had not loaded the SDP (`compgen -e | grep -c '^QNX_'` printed 0),
HEAD `fabd48b`, re-ran each run2/ script once (`run2/rerun.sh`, record `rerun.txt`), checked this file against its
records (`run2/facts.py`, record `facts.txt`) and fixed what they do not show; the fixes are listed in section 9.
Compaction: none in either session.

## 1. The run's records (NEXT 72 step 1): `docs/evidence/T-07b/e3a/run2/`
- **Read checks.** `python3 -I -B docs/evidence/T-07b/e3a/run2/readcheck.py` (`readcheck.txt`): exit 0,
  `readcheck=PASS (49 checks)`. It is run 1's `readcheck.py` with run 2's facts only (run, commit `fabd48b`, build
  record `40302e61…`, block log and guard names, serial `39601e3f…` 2856213 bytes, execs checked 184, the NEXT cited);
  the same 49 checks: the build record (`build_e3a=OK`, clone-ref at `fabd48b` clean, `trial=SAME` and its six parts,
  one `a2_sdp=PASS`), the block log (HEAD, summary line, `block exit=0`, the run-time check), the kept block file
  `161a8961…`, run.txt (`qemu_rc=0 stop_how=guest done_lines=1`, serial hash and size, the image's three files), the
  QEMU line and word diff (5 words, the paths), and the 13 od dumps against the build record's staged files, with A2's
  three against the committed HAM record. Data: block log `79ebb7f9…`, guard `ba46b046…`, start 19:33:54Z, end
  19:34:42Z; kernel log 485 lines, 0 matching its fault and I/O-error pattern (R305). NEXT 72's `blockcheck PASS`
  is not checked (no file the block wrote holds it). The 49 check labels are run 1's but for the commit they name
  (aba501d there, fabd48b here: `facts.txt` item 8).
- **Re-run (NEXT 73):** `bash --norc docs/evidence/T-07b/e3a/run2/rerun.sh > docs/evidence/T-07b/e3a/run2/rerun.txt
  2>&1` (exit 0): `learned.txt`, `excerpt.txt` and `rowdata.txt` are byte-equal to a fresh run (`SAME (cmp)` each),
  `readcheck.txt` is not: its line 55, the data line, read the live kernel log, `lines=485` when the draft was made and
  `lines=487` at the re-run (2026-12-02T20:31:28Z), `fault_or_io_error_lines=0` both times; its 49 checks and
  `readcheck=PASS (49 checks)` are the same. The committed `readcheck.txt` is the draft's run, unchanged; the count is
  data (no check reads it), and it changes as the machine logs.
- **learned.py, as committed** (`81524d74…`, unchanged since stop 1a): `python3 -I -B docs/evidence/T-07b/e3/learned.py
  --rev fabd48b --run ~/t07b-scratch/e3a/runs/e3l-20261202T193354Z` (`learned.txt`): exit 0, `script_at_rev=same`,
  `learned=OK kept_a=4 kept_b=1 listed_c=0 left_out=8 comments=40`. Part A (subject `default__ham`): policy lines 13,
  17, 21, 35. Part B (another subject naming `default__ham`): line 42, `allow default__ham__run self:ability {...
  channel_connect:devb_t,default__ham ...}`. Part C (`default__ctl`): none. Left out, as learned.py's rule says:
  `type default__ham__run;` (9), `type default__ham__run__ctl;` (10), the `default__ham__run` statements 38 and 52
  (they name `default__ham__run`, which learned.py's whole-word match does not count as `default__ham`), and the
  `devb_t`, `devb_t__run`, `dumper_t`, `dumper_t__run` rules (55, 61, 67, 73: `nonroot`, `priority:0-253` each). The
  errors section: the two known `dumper` lines (as in run 1) and the runner's cleanup helper's two known lines:
  `signal:9` as non-root (T-03b `policy-audit.md` lines 192-196 and 256-261; that file names no `signal:0`) and
  `signal:0` as non-root (with `signal:9`, S-02 `stop-q5r.md` line 57; `facts.txt` item 9). The lab policy grants
  `default` `nonroot` `signal:9` only (`lab-policy.txt` lines 98-101).
- **The excerpt.** `python3 -I -B docs/evidence/T-07b/e3a/run2/excerpt.py > docs/evidence/T-07b/e3a/run2/excerpt.txt`:
  exit 0, `excerpt=OK lines_kept=1619 dumps=13`, every line but the dumps' od lines. Its policy section (serial lines
  56473-56579 with its BEGIN and END lines) holds the whole generated policy, 105 lines, policy line k at serial
  line 56473 + k (`facts.txt` item 7); section 4 quotes the statements it uses. Line 56597 is `=== CRASHLAB DONE
  rc=0`.

## 2. The row, as data (NEXT 72 step 2): `run2/rowdata.py` and `rowdata.txt`
`python3 -I -B docs/evidence/T-07b/e3a/run2/rowdata.py > docs/evidence/T-07b/e3a/run2/rowdata.txt`: exit 0,
`rowdata=OK`; each item with its serial lines. In order:
- **HAM started.** `HAM spawn_errno=0 settypeid_rc=0 libsecpol=1 starter_pid=778261 starter_exit=0 proc_ham_info=1
  ms=53` (55172); `.info`: Ham Pid 778261, Guardian Pid 778262, `Current Verbosity : 4`.
- **The libham calls** (55301-55306): `ham_attach entity=e3e3l1 pid=794650 ok=1`, `ham_connect rc=0`,
  `ham_condition type=CONDDEATH name=death ok=1`, `ham_action_restart ... ok=1`, `ham_disconnect rc=0`, all errno 0;
  `ARMED calls_ok=1 armed_ns=46691642852`. Against simd's `CYCLE 150 ... wall_ns=48141235628` (55881):
  armed_ns − wall_ns = −1449592776 ns, so the calls ended about 1.45 s before tick N = 150.
- **HAM's log**, every line (section 1 of rowdata.txt): 40 HAM log lines, serial 56426-56465, then a blank line
  (56466) and the driver's `HAMLOG bytes=2105` (56467). The 40 lines with one newline each are 2105 bytes, the
  driver's count (`facts.txt` item 1). rowdata.txt's header for the section and learned.txt's `data: e3_ham_log`
  both say 42 lines: they count the whole section `e3_ham_log`, the blank line and `HAMLOG` line included (the
  scripts are left as run). The lines for the row:
  ```
  0.294895805s: Ham: Attached Other Entity: e3e3l1
  0.297993655s: Ham: Condition Added: e3e3l1/death
  0.299935000s: Ham: Action Restart Added: e3e3l1/death/restart
  1.754879051s: Ham: Process Pid 794650 died
  1.755160636s: Ham: Entity "e3e3l1" with pid: 794650 died
  1.763749371s: Ham: Restarted: /data/crashlab/bin/reference
  1.764468313s: Ham: Removing condition: e3e3l1/death
  1.790851166s: Ham: Process Pid 798744 died
  1.791034724s: Ham: Entity "e3e3l1" with pid: 798744 died
  1.791693696s: Ham: Deleting e3e3l1
  ```
  F2's SIGKILL at tick 150 (`FAULT 150 F2 signal=SIGKILL pgid=794650 sent=1`, 55882) killed 794650 (the runner's
  `EXIT ... controller=signaled:9`, 55421); HAM logged its death, and `Restarted:` 8.59 ms after the entity's `died`
  line (8.87 ms after `Process Pid 794650 died`) on HAM's log clock (`facts.txt` item 3).
- **The launcher's record** (56387; R334's order), one line: `pid=798744 ppid=778261` (HAM) `argc=2
  arg1=/data/crashlab/bin/reference`, `secpol_open_errno=0`, **`type0=default__ham__run`**, `getpwnam_errno=0
  want_uid=1000 want_gid=1000`, `setgid_rc=0 setgid_errno=0`, `setuid_rc=0 setuid_errno=0`, `transition_rc=0
  transition_errno=0`, **`type=default__ham__run__ctl`** `type_errno=0`, `uid=1000 euid=1000 gid=1000 egid=1000`,
  `pgid=778261 sid=1`, **`result=refused:type_not_default__ctl`**. No `E3LAUNCH_EXEC` line. Its start
  (`mono_ns=48165051492`) is 23815864 ns after CYCLE 150's wall_ns.
- **So the controller was not restarted.** HAM spawned the launcher with the restart line as its one argument (the
  record holds the fields the launcher sets after its argument check: type0, the ids, the transition); the launcher
  set the ids and made the transition, read back a type that is not `default__ctl`, and refused at its type check
  (e3_launch.c lines 203-205: `why = "type_not_" E3_TYPE; goto done;`), executing nothing (no `E3LAUNCH_EXEC`
  line). Its exit status is in no record: HAM's log says only `Process Pid 798744 died`. HAM logged that death 27 ms
  after `Restarted:` and deleted the entity.
- **simd** (55430-55440, 55882-55883): CLIENT lines only of the runner (782359, uid 0, type `default`) and the killed
  controller (794650, uid 1000, gid 1000, type `default__ctl`; WRITER open at tick 3); `WRITER 150 close`; no CLIENT
  line of another pid, no WRITER open after tick 150; the last ACCEPT is `ACCEPT 149 145 2000`, none after N; `SUMMARY
  ... accept=145 writer=2 ... fault=1 ... complete=1`.
- **c − N and R_regain** (R332 Q-L5, a tick): c = none, c − N = none. R_regain = N + lease − 1 + ceil(|v| / dv_brk)
  = 150 + 10 − 1 + ceil(1270000 / 20000) = 223, with lease 10 and tick_ns 10000000 from SCENARIO, v = TRACE 159's
  `v_um_s` 1270000 (55900), dv_brk = 2000 × 1000 × 10000000 / 10^9 = 20000 µm/s per tick (SCENARIO, 55424:
  `brake_mm_s2=2000 ... tick_ns=10000000 lease_ticks=10`). The motor was `OK` at tick 150 and `DISCONNECTED` at
  every tick from 151 to 400, the last (250 TRACE lines), v reaching 0 at tick 223 (serial 56028; `facts.txt` item 5).
- **HAM's view after the row** (56389-56424): both views (`restart`, 307600795 ns after the driver's
  `first_seen_ns` of the launcher record, ROWEND 55307, against the view's `mono_ns`, 56390, `facts.txt` item 4; `end`)
  show `Num Entities : 0`, and `/proc/ham/e3e3l1/.info` and `.../death/.info` `not read (errno=2)`: the entity was
  deleted before the first view. So no entity `.info` text was seen in this run.
- **pidin's lines for HAM** (55287-55295): pid 778261, eight threads, tids 3 and 4 at `253r`, tids 1, 2, 5-8 at
  `10r`, all RECEIVE; the Guardian 778262, one thread at `10r`. Neither pidin listing has a line of the runner
  (782359), simd (790553) or the controller (794650) (`facts.txt` item 6: the first was taken before the row, the
  second after it), so this run does not show their priorities; the plan's (Q-P5) are simd 40, runner 35,
  controller 30, UNVERIFIED here. The listing after `hamctrl -stop` has no HAM line; `HAMSTOP exit=0
  proc_ham_info_after=0`.
- **getpgid and getsid:** the launcher's own record `pgid=778261 sid=1` (HAM's pid as its group); the driver's GROUP
  lines at both views: `alive=0 pgid=-1 pgid_errno=3 sid=-1 sid_errno=3` (the pid was gone). The runner: `SPAWN ...
  controller_pid=794650 controller_pgid=794650`, `EXIT ... controller=signaled:9 exit_tick=151 group_gone=1
  user_gone=1 escaped_pid=none`.
- HAM's stdout and stderr and `hamctrl`'s output: empty.

## 3. What surprised me
- **S1. HAM's children run in `default__ham__run`, not `default__ham`.** The plan (section 2.2, 2.3) and
  `e3-type-a.txt` assumed the launcher runs as HAM's type `default__ham`. The record shows `type0=default__ham__run`,
  and the learned policy has `settypeid:default__ham__run` for `default__ham` and `derive_type default__ham run
  default__ham__run;` (lines 32, 35). QNX's `secpol_transition_type()` page (local SDP docs,
  `com.qnx.doc.security.system/topic/secpol_transition_type.html`, the `name` argument and the Description) says the
  default derived name is `"run"` and the call is "expected ... to be called only once following initialization";
  the lab's own policy has the same pattern for every system service (`type devb_t__run;`, `settypeid:devb_t__run`,
  `derive_type devb_t run devb_t__run;`, `target/secpol/lab-policy.txt` lines 35, 152, 154). My reading: HAM drops to
  `default__ham__run` after its start, and the launcher it spawns starts there. Whether HAM itself or only its spawn
  takes the `run` type is UNVERIFIED (the record names types, not pids). In open mode the launcher's `ctl` transition
  had no rule, so secpolgenerate derived `default__ham__run__ctl` (lines 10, 52), and the launcher refused it, as
  written. e3-type-a.txt's `derive_type default__ham ctl default__ctl;` was never used.
- **S2.** `default__ham` holds `nonroot settypeid:default__ham__run__ctl` (lines 17-20), though HAM was started by the
  root driver with no credential change (e3_rows.c `spawn_io`, no setcred), and the non-root transition was the
  launcher's, in `default__ham__run` (lines 38-41 hold the same). Which process the record charges it to is
  UNVERIFIED. The same doubling is in the record for `devb_t`/`devb_t__run` and `dumper_t`/`dumper_t__run` (equal
  rules each); `default__ham` and `default__ham__run` also share `setuid:1000`, `setgid:1000`,
  `xprocess_mem_read:1000`.
- **S3.** The restarted pid's process group is HAM's (pgid 778261) and its session is 1, not the runner's group: the
  runner's group kill does not reach a restarted controller (plan Q-P3).
- **S4.** HAM's `Restarted:` line names the restart line, not the entity or the new pid; it follows the entity's
  `died` line. HAM removed the condition right after the restart (`rearm=no`, no re-arm flag), and deleted the entity
  when the restarted pid died; in this run the entity was gone before the first view, so its `.info` was never read
  (one run: whether an entity's `.info` exists only while the restarted pid lives is a reading, UNVERIFIED).
- **S5.** HAM's log has a `Received process Death Pulse code 3` and a `Process Pid <p> died` line, at verbosity 4,
  for eleven pids (`facts.txt` item 2): the driver's `pidin` 778263 (its own line in the first listing, 55296), the
  controller 794650, the launcher 798744, simd 790553, the runner's helpers 811032 and 815128, the runner 782359 and
  the Guardian 778262, and three pids no other line of the excerpt names (782360, 790552, 794648). Whether HAM is
  told of every process that ends is UNVERIFIED.
- **S6.** Two of HAM's threads run at priority 253, above the plan's simd (40), runner (35) and controller (30)
  (Q-P5; not in this run's pidin listings, section 2).
- **S7.** `Ham: Successfully registered with dumper. CONDABNORMALDEATH conditions will work.` (the log's third line).

## 4. The proposed policy part for block B (proposed, not made; for the lead's ruling)
R332 Q-L2 (a) takes learned.py's part A mechanically, and R334 says the launcher enters exactly `default__ctl` by a
derive rule from HAM's type. S1 means the derive rule must start from `default__ham__run`, which learned.py left out.
So the part below takes statements beyond part A and renames one type in two of them: each needs the ruling.
**P1 (recommended): HAM's type as the record shows it, with the launcher's derive rule moved to `default__ham__run`.**
Appended, as block A's part, after the lab policy's lines unchanged; the source of each statement on its right:
```
type default__ham;                                  # e3-type-a.txt line 8, unchanged
derive_type default ham default__ham;               # e3-type-a.txt line 9, unchanged
type default__ham__run;                             # learned line 9, verbatim (learned.py: left out)
allow_attach default__ham {                         # learned lines 13-16, verbatim (part A)
    /proc/ham
    /proc/ham/.ctl
};
allow default__ham self:ability {                   # learned lines 21-34, verbatim (part A)
    setuid:1000
    setgid:1000
    pathspace
    mem_lock
    spawn
    prot_exec
    priority:0-253
    map_fixed
    public_channel
    channel_connect:devb_t,dumper_t,default__ham
    settypeid:default__ham__run
    xprocess_mem_read:1000
};
derive_type default__ham run default__ham__run;     # learned line 35, verbatim (part A)
allow default__ham__run self:ability {              # learned lines 42-51, verbatim (part B)
    setuid:1000
    setgid:1000
    spawn
    prot_exec
    priority:0-253
    map_fixed
    channel_connect:devb_t,default__ham
    xprocess_mem_read:1000
};
allow default__ham__run self:ability {              # learned lines 38-41, default__ham__run__ctl -> default__ctl
    nonroot
    settypeid:default__ctl
};
derive_type default__ham__run ctl default__ctl;     # learned line 52, default__ham__run__ctl -> default__ctl;
                                                    # in place of e3-type-a.txt line 10
```
- Left out: learned lines 17-20 (`allow default__ham self:ability { nonroot settypeid:default__ham__run__ctl }`, S2):
  plan section 2.3 gives `default__ham` no `nonroot` ability unless the record shows HAM needs it non-root, and it
  does not show which process used it. Learned line 10 (`type default__ham__run__ctl;`): with the rename no such type
  is needed. e3-type-a.txt line 10 (`derive_type default__ham ctl default__ctl;`): unused in block A (S1); keeping it
  would let `default__ham` itself enter `default__ctl`, which nothing needs. The `devb_t`, `devb_t__run`, `dumper_t`
  and `dumper_t__run` rules (lines 55-76) are not E3's and are not taken (and R322: a learning run cannot show what
  enforcing mode serves another way).
- Nothing for `default__ctl`, nothing that names `sim_motor` or `sim_ctl`, no rule on `default` (R334, R332 Q-L2).
- The rename is a reading, not a record: open mode named the launcher's target `default__ham__run__ctl` only because
  no rule existed; with the derive rule above the target is `default__ctl`, so the ability it needs is presumed to be
  `settypeid:default__ctl`. Whether the enforcing policy then allows the non-root transition is UNVERIFIED (R334);
  block B shows it.
- **R332 Q-L2 (c):** the record has no statement letting `default` connect to `default__ham`'s channel (the driver,
  root under `default`, made all five libham calls in open mode without one being recorded), so no such rule is
  proposed. Whether the root driver's libham calls pass in enforcing mode is UNVERIFIED; if they are refused, the rows
  get `ham_ran=0` and E3 is INCONCLUSIVE "HAM did not run" (plan 2.7).
- **P2 (not recommended):** leave out `type default__ham__run` and line 35, so HAM's own `run` transition fails (the
  page says a failure "should not be considered fatal"); the launcher then starts in `default__ham` and e3-type-a.txt
  line 10 applies, with `default__ham` holding learned lines 38-51's abilities (renamed as above). No run has shown HAM
  with a failed transition (R322), so P2 tests a set-up block A never ran.

## 5. The proposed log patterns (from the real log above; for the lead to fix before block B, R332 Q-L4)
Each line of HAM's log is `<seconds with 9 decimals>s: Ham: <text>`. With `<row>` the row's label, `<killed>` the
runner's `SPAWN controller_pid`, and `<line>` e3-ham.conf's `restart_line`:
- **`ham_ran=1`** when the row's five HAMCALL lines are `ok=1` or `rc=0` and HAM's log has, in this order, exactly one
  line each matching
  `^[0-9]+\.[0-9]{9}s: Ham: Attached Other Entity: e3<row>$`,
  `^[0-9]+\.[0-9]{9}s: Ham: Condition Added: e3<row>/death$` and
  `^[0-9]+\.[0-9]{9}s: Ham: Action Restart Added: e3<row>/death/restart$`
  (the plan's 2.7 asks for the first only; the other two are this run's real lines and make it stricter).
- **(a) `ham_restart=1`** when HAM's log has exactly one line `^[0-9]+\.[0-9]{9}s: Ham: Entity "e3<row>" with pid:
  <killed> died$`, the line after it matches `^[0-9]+\.[0-9]{9}s: Ham: Restarted: <line>$`, and the row's launcher
  section has exactly one `E3LAUNCH` line, with `ppid` = `.info`'s `Ham Pid`, `pid` ≠ `<killed>` and
  `result=exec`; new_pid is that `pid` (the pid the restarted controller keeps across `execv`, plan 2.2).
- Changes against plan 2.7, proposed: the `Restarted:` line is tied to the entity by its position (S4), not by a
  name in it; `died abnormally` is dropped (not seen; R307: exact forms seen only); the `.info` conditions (`Num
  Restarts : 1`, `Entity Pid : <new_pid>`) leave the rule and stay as data, because no entity `.info` text has been
  seen (S4: the entity was gone before the view), so no pattern can come from a real output yet.

## 6. What block B's files would need (proposed, not made)
- **B1.** The policy part of section 4 as a committed file for block B's image (P1 as ruled), appended by block B's
  build as block A's part is.
- **B2.** `e3_launch.c`'s header (lines 6-7, 17-18) and `e3-type-a.txt`'s comment say the launcher runs as
  `default__ham` and derives from it; under P1 they would say `default__ham__run`. No code change: the launcher's own
  check (`type` read back equals `default__ctl`, all four ids `ctl_user`'s, uid not 0) stays.
- **B3.** The readout (`e3/readout.py`, not written yet) with section 5's patterns.
- **B4.** Q-P3 for block B: a restarted controller is in HAM's group (S3), so it outlives the runner's group kill. At
  the run's end the runner's cleanup helper (uid 1000, `kill(-1, SIGKILL)`; the lab policy's `nonroot signal:9` for
  `default`, lines 92-101; its `signal:0` as non-root is not granted there, section 1) can reach it, and the
  driver's LEFTOVER SIGKILL after the runner. What the runner's EXIT
  line reports then (`user_gone`, `escaped_pid`, its exit status) is UNVERIFIED: if it ends the runner non-zero, the
  row is `complete=0` and E3 INCONCLUSIVE by plan 2.7. A host try of the runner with a lingering ctl_user process
  could show it before block B (proposed).
- **B5.** Nothing else in e3_rows.c, e3-ham.conf or rows-e3.txt: every libham call worked, `armed_before_N` held by
  1.45 s at N = 150 (by about 1.15 s for N = 120 if the timing repeats, UNVERIFIED), and the view after the launcher
  record (307.6 ms after it in this run) would read the entity while a restarted controller lives (UNVERIFIED: no
  entity `.info` has been read yet, S4).

## 7. UNVERIFIED
- Which process used each learned ability (the record names types); whether HAM transitions itself to `run`.
- Everything in enforcing mode: HAM's start and its `run` transition under P1, the root driver's libham calls, the
  launcher's non-root transition into `default__ctl`, and the restarted controller's opens.
- The format of an entity's `.info` and `.../death/.info` (never read in a run).
- The runner's EXIT line with a restarted controller still alive (B4).
- The launcher's exit status (no record holds it); the lab processes' priorities in this run (S6); whether HAM is
  told of every process that ends (S5).

## 8. The suite and the files
The suite: `timeout 3700 bash --norc docs/evidence/T-07b/suite-read.sh` (`suite-fix2.sh` with this stop's names; R311's
check before, R305's after; the hash list of the files below checked after the run). Its records (`suite-read-host.txt`,
`-hero.txt`, `-times.txt`, `suite-read-files.sha256`) and its summary `suite-read.txt` are written after this file.
New files (sha256 in `suite-read-files.sha256`): `next-72.txt` (NEXT 72 byte for byte: the `&`, `<` and `>` the
terminal showed as `&amp;`, `&lt;` and `&gt;` restored; it hashes to next.sh's `cfa3a803…`), `next-73.txt` (NEXT 73
the same way; next.sh's `2c2e293e…`), `e3a/run2/readcheck.py`, `readcheck.txt`, `learned.txt`, `excerpt.py`,
`excerpt.txt`, `rowdata.py`, `rowdata.txt`, `rerun.sh`, `rerun.txt`, `facts.py`, `facts.txt`, `suite-read.sh` and
this file. No file of stop 1a changes; `block-e3a.sh` `161a8961…`, `e3a-run.sh` `0e245f66…` and `build-e3a.sh`
`511ddc65…` are as at `fabd48b`.

## 9. Fixes made under NEXT 73 (each from `facts.txt` or `rerun.txt`; nothing else in this file changed)
1. Section 2, HAM's log: "serial 56426-56467, 42 lines" was the whole section; it is 40 HAM log lines (56426-56465),
   a blank line and the driver's `HAMLOG bytes=2105`, whose count the 40 lines match (item 1). rowdata.txt's and
   learned.txt's "42 lines" are their scripts' section counts, said so, not changed.
2. Section 1, the re-run: added; `readcheck.txt`'s kernel-log data line differs (485 then 487 lines, 0 fault lines
   both), its checks do not (`rerun.txt`). Also added: the 49 check labels equal run 1's but for the commit (item 8).
3. Section 1, learned.py's errors: `signal:0` was cited to T-03b `policy-audit.md`, which names only `signal:9`; it
   is cited to S-02 `stop-q5r.md` line 57 now, and the lab policy's `signal:9`-only grant is noted (item 9; B4 too).
4. Section 1, the excerpt: "the whole learned record quoted below" said more than section 4 quotes; now the policy
   section's size and line mapping (item 7).
5. Section 2, the restart's timing: "8.6 ms later" named no start line; now 8.59 ms after the entity's `died` line,
   8.87 ms after `Process Pid 794650 died` (item 3).
6. Section 2, the launcher: "exited 2 as written" is in no record (no exit status is recorded); now it refused at its
   type check (e3_launch.c 203-205, item 9) and its exit status is named as unrecorded. "the argument check accepted
   it" is now what the record shows (the fields set after that check).
7. Section 2, the first view: "300 ms after the launcher record was seen" is 307600795 ns in the records (item 4);
   B5's "the 300 ms view will read the entity" is now marked UNVERIFIED.
8. Section 2, R_regain: the trace facts ("`DISCONNECTED` from tick 151 to the end, v 0 at tick 223") came from no
   cited record; now from the excerpt's TRACE lines (item 5) and the SCENARIO line (55424).
9. Section 2 and S6, priorities: simd 40, runner 35, controller 30 are the plan's (Q-P5); neither pidin listing has
   those processes (item 6), so they are marked UNVERIFIED in this run.
10. S4: "an entity's `.info` exists only while the restarted pid lives" generalised one run; now a reading,
    UNVERIFIED.
11. S5: "a death pulse for every process that ends" said more than the log shows; now the eleven pids it names, three
    of them named by no other excerpt line (item 2), and "every process" UNVERIFIED.
12. Section 4: e3-type-a.txt's statements are its lines 8, 9 and 10, not 7, 8 and 9 (five places; item 9).
13. The header: this session's line (NEXT 73) and the compaction statement for both sessions.
