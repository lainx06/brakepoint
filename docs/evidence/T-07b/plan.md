# T-07b plan: E3 (HAM restarts the controller), then the amendment and F8

Builder: Opus 5.5 / xhigh (the card's line). Instruction: NEXT 64 (2026-12-01), verbatim in `next-64.txt` (sha256
`b6e8e45f...`, the hash next.sh printed; copied from the mirror's `_lead/NEXT.md` and checked equal). A fresh session in
a shell that has not loaded the SDP (`compgen -e | grep -c '^QNX_'` printed 0). HEAD at the start: `83f770d` (the
owner's commit of R331). Compaction: none. No lab code and no scratch code is written before the OK.

Read in full: CLAUDE.md, `docs/CONTEXT.md`, `docs/WORKFLOW.md`, `docs/tasks/T-07b.md` (R327, R328),
`docs/tasks/T-07.md` (R326, R329, R330, R331), `docs/evidence/T-07b/ham-install-20261201.txt`,
`target/secpol/lab-policy.txt`, `target/runner/runner.c`. By heading or line range: `docs/spec-v1.md` D2.8 (647-675),
D3.4 (854-876), D7.2 (1596-1613), D7.5 (1658-1675), D8.1 (1730-1745), section 10 (2038-2100), the one dated amendment
section, "Amendments from S-02 (SP-02)" (2329-2510), and D8.5's amended line (1836): at `83f770d` these are the file's
two amendment texts, read as the card's "both amendment sections"; `docs/tasks/S-02.md` (E3 at 25, scope and "Don't" at
40-57, R299, R321, R322); `docs/evidence/S-02/plan.md` E3 (266-273); `docs/evidence/S-02/e3/` (both records);
`docs/device-contract.md` 100-158, "Control" (306-336) and "Faults new in v5" (367-398); `docs/trace-format.md` 30-49,
72-79, 118-122, 446-454; `target/include/run_faults.h` 1-60; `target/controllers/reference.c` (priorities);
`target/tests/lab_test.c` 1395-1404 (the matrix rows); `docs/evidence/T-07/` block, autorun and build script (headers).
QNX's documentation, read locally in the SDP (no network), paths under `~/qnx800/target/qnx/usr/help/eclipse/plugins/`:
the HAM guide `com.qnx.doc.ham/topic/` (`hamover_SECURELAUNCH.html`, `hamover_Attaching_others.html`,
`hamover_HAMSTARTSTOP.html`, `hamover_HAMSTOP.html`, `hamover_ENTITIES.html`, `hamover_CONDTYPES.html`,
`hamover_CONDFLAGS.html`, `hamover_ACTIONS.html`, `hamover_HAMSTATE.html`, `hamover_PROCHAMVIEW.html`,
`examples_DEATH.html`, `hamapi/ham_attach.html`, `ham_action_restart.html`, `ham_condition.html`, `ham_connect.html`,
`ham_stop.html`, `ham_detach.html`); the Utilities Reference `com.qnx.doc.neutrino.utilities/topic/h/ham.html`,
`h/hamctrl.html`, `o/on.html`, `s/secpollaunch.html`; the security guide
`com.qnx.doc.security.system/topic/manual/secpol_language.html`; the header
`~/qnx800/target/qnx/usr/include/secpol/secpol.h`.
The SDP's `ham` binary was read with `strings` (never run). Line numbers below are of the file at `83f770d` unless
another file is named; "UNVERIFIED" marks what I have not checked or run. Nothing in this plan has run on the target.

## 0. Facts found while reading that shape this plan
- **F-1 The SDP's HAM files equal the owner's record.** `sha256sum` of `~/qnx800/target/qnx/x86_64/usr/sbin/ham`,
  `.../usr/sbin/hamctrl` and `.../usr/lib/libham.so.2` printed `60867c28...`, `c2c8cb2c...` and `08828cfa...`, the
  record's lines 51, 53 and 47. `.../usr/lib/libham.so` is a symbolic link to `libham.so.2` (dated the install day), not
  in the record and never staged. A2 repeats the check on the staged copies (section 2.8).
- **F-2 HAM reads no configuration file.** Its command line is `ham [-?dh] [-f file] [-s <launcher>] [-t ...] [-V
  level] [-v...]` (`ham.html:42`), `-f` being the log file (`ham.html:79`); the binary's usage string adds `-G <gid>`
  ("Set gid for /proc/ham/.ctl device"). `hamctrl` only suspends, resumes or queries heartbeats, changes verbosity and
  stops HAM (`hamctrl.html:48`, "-stop" at 93). Entities, conditions and actions are made only through libham calls.
- **F-3 HAM can watch a process it did not start.** `ham_attach(ename, 0, pid, line, flags)` with `pid` > 0 attaches
  the running process and ignores `line` (`hamover_Attaching_others.html:51-56`; `ham_attach.html`, "pid").
- **F-4 Who a HAM launch runs as.** "Normally when HAM launches a process (without -s), the UID is forced to that of the
  process that sent HAM the process-creation action. If -s is specified, HAM doesn't specify the UID at the process
  creation time" (`hamover_SECURELAUNCH.html:56`). With `-s`, every launch but the Guardian's runs as `<launcher>
  <restart line>` (same page, its example).
- **F-5 HAM sets no security type on what it spawns** (from the binary's imports, not behaviour: UNVERIFIED on the
  target). `strings -n 3 ~/qnx800/target/qnx/x86_64/usr/sbin/ham` lists `posix_spawn`, `posix_spawnattr_setcred`,
  `_setschedparam`, `_setschedpolicy`, `_setsigdefault`, `_setsigmask`, `_setxflags`, `_getxflags`, and no
  `posix_spawnattr_settypeid`, no `secpol_posix_spawnattr_settypeid` and no `posix_spawnattr_setpgroup`. It does list
  `secpol_transition_type`, `secpol_resmgr_attach`, `secpol_open`, `procmgr_daemon`, `procmgr_event_notify`,
  `ConnectClientInfo`, `/proc/ham`, `/proc/ham/.ctl`, `/proc/dumper`, `/proc/%d/as` and `/proc/%d/ctl`. A child keeps
  its parent's type unless the spawn sets one (`secpol_language.html:250`, `default_spawn_type`, the one other way).
- **F-6 Death of an attached process.** "An entity's death is detected for all processes in session 1, for processes
  that terminate abnormally (typically due to the delivery of a signal), and for processes that are attached as
  self-attached entities" (`ham_condition.html:191-192`). F2's kill is SIGKILL, a signal. The guide also warns that
  arbitrary processes "aren't necessarily trackable for failure (i.e., they're not in session 1, not child processes,
  etc.)" (`hamover_ENTITIES.html:63`) and says HAM "also receives notification, from the system, of the termination of
  any process" (`hamover_ENTITIES.html:132`). Whether HAM sees this kill on this image is UNVERIFIED (E3's (a)).
- **F-7 One restart per entity by default.** Death conditions "automatically get removed across restarts of the
  entity" unless `HREARMAFTERRESTART` (`ham_condition.html:286-292`); restart actions "get pruned across restarts"
  (`ham_action_restart.html:184`); "There can be only one restart action over all the death conditions in an entity"
  (`ham_action_restart.html:113`); entities that are not restarted are removed (`ham_attach.html:144`). So a restarted
  controller that is later killed is not restarted again unless a flag asks for it. E3 sets no flag.
- **F-8 HAM's own output.** Its log (`-f`) has lines whose formats the binary holds: `Attached Other Entity: %s`,
  `Entity "%s" with pid: %d died`, `Entity "%s" with pid: %d died abnormally`, `Restarted: %s`, `Restart Failed: %s`;
  its read-only state under `/proc/ham/<entity>/.info` shows `Entity Pid`, `Last Death`, `Restarted` and `Num Restarts`
  (`hamover_PROCHAMVIEW.html:77, 132, 139`, where the new pid replaces the old after a restart). Which verbosity
  prints which line is UNVERIFIED.
- **F-9 Derived types and type changes.** `derive_type type1 name type2;` and `secpol_transition_type(NULL, "name", 0)`
  switch a running process to the derived type (`secpol_language.html:319-321`; `secpol.h:249-311`, whose listed
  errors are `ENOTSUP` and `ESECTYPEINVAL` only; switching by a type's own name needs `settypeid`,
  `secpol_language.html`, "Specifying which privileges can be acquired by switching type"). By default a process may
  connect only to channels of type `default`, and a channel takes its creator's type (`secpol_language.html`, "Rules
  for connecting to channels"). Abilities in an `allow` rule apply to root only unless the rule says `nonroot`
  (`secpol_language.html`, "Granting abilities to non-root processes").
- **F-10 `default` cannot host HAM.** `default` (simd, the runner, lab_test) may attach only `/dev/sim/*`
  (`lab-policy.txt:80-85`), and HAM attaches `/proc/ham` through `secpol_resmgr_attach` (F-5; "Ham couldn't attach
  pathname: %s" in its strings). HAM therefore needs its own type (card scope 1), and adding `/proc/ham` to `default`
  would widen the lab's own type ("Don't").
- **F-11 The runner today** spawns the controller in a new group whose id is its pid, SCHED_RR 10, as `ctl_user`, with
  the type tag `ctl` (`runner.c:340-395`, 874-890; tag at 89, the call at 385), arms F2 with `pgid` = that pid
  (922-936), prints `SPAWN ... controller_pid=` (1079), and after simd ends SIGKILLs that group (1019-1030) and then
  has a helper drop to `ctl_user` and `kill(-1, SIGKILL)` every process of that uid (`reap_user`, 447-486, called at
  1049).
- **F-12 `/proc/<pid>/as` is not readable in the lab image:** every committed SPAWN line in `docs/evidence/T-07/` (20)
  and `docs/evidence/T-04*/runs` (130) reads `euid=-1 euid_open_errno=2` (ENOENT;
  `grep -rho 'euid=[-0-9]* euid_open_errno=[0-9]* euid_devctl_errno=[0-9]*' ... | sort | uniq -c`). The E3 driver
  does not rely on `/proc/<pid>` files; `pidin`, which T-07's autorun ran as root, is the path (R322: `pidin -f a_n`
  prints a type).
- **F-13 `reference`'s priorities:** its control thread runs SCHED_FIFO 30 and its log thread 10, set by itself
  (`reference.c:22-23`, 126-135), whatever priority it is spawned at.
- **F-14 Matrix row M1** is `f0.scn` with no fault (`lab_test.c:1399`): 400 ticks, no person, braking 2000 mm/s²
  (`target/tests/fixtures/f0.scn`).
- **F-15 F8 today:** `f8_at_tick` is an unknown key, refused (`target/include/sim_scenario.h:11`,
  `docs/scenario-format.md:193`); the arm's `fault` is 2 or 3, anything else `EINVAL` (`docs/device-contract.md:319`,
  328-331; `target/include/sim_ctl.h:24-26`); FAULT F2/F3 lines are accept-log inputs (`docs/trace-format.md:118-122`),
  printed at `target/include/sim_core.h:1318`.
- **F-16 D2.8's two readings of `R_regain`.** `R_regain` "is the tick the robot ... would come to a standstill: `N +
  lease − 1 + ceil(|v_(N+lease−1)| / dv_brk)`" (spec 659-660), while K8 passes when "`c <= N + R_regain`" and the
  margin is "`N + R_regain − c`" (655, 660): read as a tick, `N + R_regain` counts N twice. E3 prints both readings as
  data (Q-L5); the amendment states one by ruling.

## 1. Answers to the plan questions

**Q-P1 How HAM is told to watch and restart a process it did not start, and what "configuration file" means.** Only
through libham (F-2): a set-up program calls `ham_attach(<entity>, 0, <controller pid>, NULL, 0)` (F-3), then
`ham_connect(0)` (required before `ham_condition()`: `ham_attach.html`, its note; `ham_connect.html`),
`ham_condition(ehdl, CONDDEATH, "death", 0)`, `ham_action_restart(chdl, "restart", <restart line>, 0)` and
`ham_disconnect(0)`. `hamctrl` cannot attach or configure (F-2), and HAM has no configuration file format (F-2). So the
card's "configuration file" is a file **our own set-up program reads**: one committed text file of `key=value` lines
(HAM's options: log file, verbosity, launcher path; the entity name; the condition; the restart line; no re-arm), which
the set-up refuses on any unknown, repeated or missing key and echoes line by line with each libham call's result and
errno. Its SHA-256 is in E3's records (stop 1) and in every F8 run's manifest (stop 3). HAM's own start
(`ham_attach` with pid -1) is not used: the runner keeps starting the controller, so F2's arm (pgid = the runner's
spawn) and the runner's records stay as they are today.

**Q-P2 The restarted process's uid, gid and type, and what the policy needs.** Without a launcher: the uid of the
sender of the restart action (F-4); the gid probably the sender's too (`posix_spawnattr_setcred` sets both; UNVERIFIED);
the type HAM's own (F-5). Such a process is not `default__ctl`, so simd refuses its motor write open with `EPERM` and a
DENIED line (`docs/device-contract.md:166-171`): E3 would FAIL on (b) and (c). With `-s <launcher>`, HAM starts
`<launcher> <restart line>` as HAM's uid (root, as HAM is started) and HAM's type (F-4, F-5), and the launcher gives the
process the killed controller's uid, gid and type before it becomes the controller (section 2.2, Q-L1). The policy then
needs (Q-L2), appended after the file's last line so every cited line keeps its number:
- (a) HAM's own type `default__ham`, derived from `default` with the tag `ham` (as the hog's, `lab-policy.txt:492-493`),
  holding only what HAM uses (its attach of `/proc/ham`, its connects, its abilities), taken from block A's learning
  record (section 2.6) and nothing that names a plant device;
- (b) one rule into the controller's type, `derive_type default__ham ctl default__ctl;`, so the launcher, running as
  `default__ham`, enters exactly `default__ctl` by `secpol_transition_type(NULL, "ctl", 0)`, the tag the runner uses
  (`runner.c:89`, 385; F-9). `default__ctl`'s own rules (`lab-policy.txt:105-114`) do not change: no broader type, no
  root;
- (c) the attacher's connect to HAM's channel, which takes HAM's type (F-9): `channel_connect:default__ham` for
  `default` (the runner's type, the attacher at stop 3), only if block A's record shows it is needed. It is a rule on
  `default`, so the lead rules on it (Q-L2 (c)).

**Q-P3 The restarted controller's process group and session, and how the runner still ends it.** HAM daemonizes
(`procmgr_daemon` and "DaemonFork o:%d, n:%d" in its strings), and it imports no `setpgroup` (F-5), so the launcher, and
with (a) the controller in the same pid, are expected in HAM's process group and session, not the runner's
(UNVERIFIED: `setxflags` could carry a new-group or new-session flag). E3 records it: the driver prints `getpgid()` and
`getsid()` of the new pid with their errno (root may be refused across sessions: `runner.c:1009-1011`). Ending it: the
runner's `killpg` reaches only the killed controller's old group (F-11), but `reap_user` kills every process of
`ctl_user`'s uid (F-11), which is the restarted controller whenever E3's (b) holds; HAM does not restart it again (F-7).
A restarted process under another uid (a FAIL row) is not reached: in E3 the driver, as root, then kills it by pid after
the runner returns and prints `leftover_killed=1` (data). After the last row the driver runs `hamctrl -stop`
(`hamctrl.html:93`) and prints its exit status. For stop 3 (outline): before its cleanup, the runner ends HAM's watch of
the entity (`ham_detach_name()` or `hamctrl -stop`, chosen in stop 3's design) so nothing restarts, then its
`reap_user` ends the restarted controller, and EXIT gains a gone-check of the new pid as `escaped_gone` does
(`runner.c:1050-1061`).

**Q-P4 How F8's kill differs from F2's, and the FAULT F8 form.** F2 today: the runner's argv `--fault F2 --at-tick N`,
the 24-byte arm on `/dev/sim/ctl` (`fault`=2, `at_tick`, `pgid`=the controller's), and simd's `kill(-pgid, SIGKILL)`
at the start of tick N with `FAULT N F2 signal=SIGKILL pgid=<n> sent=<0|1>` (`docs/device-contract.md:313-327`,
`docs/trace-format.md:44`, 78). F8 at stop 3 (R328 item 3): the tick is the scenario's `f8_at_tick` (v5-only, 1 ..
`ticks_total` − 1), never argv; the runner reads it with a reader of its own, as `rf_read_f7` (`run_faults.h:1-13`),
and refuses with exit 2 before anything starts a row that also has `--fault F2` or `F3` (D7.2's reason named) or
declares F8 twice; it arms with a new `fault` value 8 (`SIM_FAULT_F8`) in the same struct; simd accepts 8 only when its
own parse declared F8 and `at_tick` equals `f8_at_tick` (`EINVAL` otherwise: stricter than F2), delivers it as F2's
(the same kill, the same place in the tick: after the scenario's FAULT lines, D7.2 (a)), and records `FAULT <tick> F8
signal=SIGKILL pgid=<n> sent=<0|1>` (D8.1 (a): F2's fields under F8's name). What differs beyond the name: HAM was set
up to restart the controller before the arm (the set-up's own record), and the runner's after-run steps (Q-P3). The v4
lines of `docs/device-contract.md` stay; fault 8 is described in "Faults new in v5". Open for stop 3's design: whether
FAULT F8 joins the accept log's input lines and `simd --replay`'s reader, and what that means for the baseline-guarded
`tests/host/sim_replay.c` (UNVERIFIED now).

**Q-P5 HAM's priority against simd (40), the runner (35) and the controller (30).** Not known before a run. HAM starts
at its starter's priority (the driver's, under the autorun's root shell: 10 by QNX's default, UNVERIFIED as T-07's F-10
said), and its imports include `pthread_attr_setschedparam`, `pthread_attr_setschedpolicy`, `pthread_getschedparam` and
`sched_get_priority_max`, so it may raise some threads, perhaps to a maximum (UNVERIFIED). Its spawn also sets the
child's policy and priority (F-5); `reference` then sets its control thread to FIFO 30 itself (F-13). Fixed before any
run: E3 gives HAM no priority (no `on -p`), since HAM's own choice is part of what F8 would exercise; the block prints
`pidin` for HAM's and its Guardian's threads (priority and policy) after HAM starts and after the last row; the readout
prints, per row and as data with no rule, the largest CYCLE lateness (`wall_ns − deadline_ns`) in ticks N .. c. A HAM
thread above simd's 40 during the restart would show there, in emulation.

**Q-P6 The blocks.** Proposed (Q-L3), each through `tools/loop/run-block.sh`, two virtual CPUs, 1 GiB, no `-icount`, no
`sleep=` (the lab's normal run), each QEMU under `timeout 1200` (the matrix run's own), the owner's one command `bash
<build script> HEAD && tools/loop/run-block.sh <block>` with Docker Desktop quit:
- **Block A, the learning boot** (stop 1a; `# timeout: 1800`, one boot, expected 5-8 minutes, UNVERIFIED): image `e3l`,
  the matrix image's form built in the policy-generation mode (as T-03b's pass 1 and S-02's q5a), with E3's files
  staged (section 2.5). One row: M1's `f0.scn`, F2 at N = 150, HAM set up as in section 2.1. Then the autorun prints
  secpolgenerate's record (`/dev/secpolgenerate/policy`, as the lab's generation branch) and HAM's log. No kernel
  tracing. The row is data for the read stop, never an E3 row.
- **Block B, E3** (stop 1b; `# timeout: 1800`, one boot, expected 6-9 minutes, UNVERIFIED): image `e3`, the matrix
  image's form with the enforcing policy, its policy file the lab's with E3's part appended (the lab's own file is not
  changed; S-02's E8 copy is the precedent). Rows `e3a`, `e3b`, `e3c`: M1's `f0.scn` unchanged, F2 at N = 120, 150, 180
  (R328: between 100 and 200; Q-L6). No kernel tracing (R328 asks for none, and tracelogger would be one more process
  beside HAM). HAM is started once before the rows and stopped after them.

## 2. Stop 1: E3 (scratch code under `docs/evidence/T-07b/e3/`, each file headed "throwaway, not product code")

### 2.1 One row, in order
1. (Once per boot, before the rows) the driver starts HAM: `posix_spawn` of the staged `ham` with the configuration
   file's options (`-V <n> -f /data/crashlab/out/ham.log -s /data/crashlab/bin/e3_launch`), as root, under the type tag
   `ham` (`secpol_posix_spawnattr_settypeid(NULL, &at, "ham", 0)`, as the runner tags its children), waits for HAM's
   starter to exit (it daemonizes) and for `/proc/ham/.info` to exist (5 s at most), and prints `pidin` (Q-P5).
2. The driver starts the lab's own runner, unchanged: `runner --simd ... --controller .../reference --scenario
   .../f0.scn --label <row> --out /data/crashlab/out --fault F2 --at-tick N`, its stdout on `out/runner.<row>.trace`.
3. The driver finds the controller's pid: the process named `reference` whose parent is the runner, polled from
   `pidin` output every 20 ms for at most 1000 ms (the pidin options are read from its local page at stop 1; the
   readout requires the pid to equal SPAWN's `controller_pid`).
4. The driver makes the libham calls of Q-P1 (entity `e3<row>`), prints each call's result and errno, then
   `armed_ns=<CLOCK_MONOTONIC>`. The readout requires `armed_ns` < the `wall_ns` of CYCLE N (simd's clock is the same
   `CLOCK_MONOTONIC`, spec section 4; R329 C1 placed the hog the same way), so HAM watched the controller before the
   kill. The driver opens no plant device, so no CLIENT line comes from it (R329 C1's reason).
5. At tick N simd kills the controller's group (today's F2). HAM (F-6) runs the restart action: `e3_launch
   /data/crashlab/bin/reference` in a new pid (F-4).
6. `e3_launch` (section 2.2) gives that pid `default__ctl`, `ctl_user`'s gid and uid, writes its record, and execs
   `reference`, which opens the motor (WRITER, CLIENT) and commands (ACCEPT).
7. The runner ends as today when simd ends; the driver waits for it, then reads `/proc/ham/e3<row>/.info` and the
   death condition's files, prints `getpgid`/`getsid` of the new pid (Q-P3), and kills a leftover restarted process
   (Q-P3). Sections: the runner's, simd's, the launcher's record, HAM's entity state, one `E3ROW` line.
8. (After the last row) `hamctrl -stop` and its status, HAM's log (`out/ham.log`) as its own section, `pidin`.

### 2.2 The launcher (Q-L1)
HAM's `-s` option runs every launch through a program the system names, with the program to launch as its first
argument (F-4); HAM's guide calls that program a launcher "wedge" (`hamover_SECURELAUNCH.html`). Proposed: a scratch
`e3_launch.c` (a lab program at stop 3) that
1. refuses (exit 2, nothing executed) unless its arguments are exactly the configured restart line;
2. calls `secpol_transition_type(NULL, "ctl", 0)` (F-9; Q-P2 (b)), then reads its type name back
   (`secpol_open(NULL, SECPOL_USE_AS_DEFAULT)` first, the T-01 M5 lesson);
3. sets the gid and uid of `ctl_user` from `getpwnam("ctl_user")`, as the runner looks it up (`runner.c:112-124`), and
   reads them back (`getuid`, `geteuid`, `getgid`, `getegid`);
4. writes one record line (pid, ppid, each step's result and errno, the type read back, uid, gid, pgid, sid) to
   `/data/crashlab/out/e3_launch.<pid>.txt`, opened close-on-exec so the controller does not inherit it (T-04b F-3);
5. `execv`s the restarted program in the same pid. Any failed step: exit 2 with the step named; it never execs as
   another type or as root.
Type first, then the ids: secpollaunch's `preswitch` option does the same order ("switch its own type, UID, and GID
prior to spawning", `secpollaunch.html`). Whether the derived transition is allowed here is UNVERIFIED (block A shows
it in open mode, block B in force). The launcher decides nothing about when or whether to restart: HAM does (F-6, F-7).
Whether that keeps it inside the card's "Restart the controller by any mechanism but HAM" is the lead's to rule (Q-L1).

### 2.3 The security types (Q-L2)
The E3 policy copy = `target/secpol/lab-policy.txt` byte for byte, then one appended part headed as E3's: `type
default__ham;`, `derive_type default ham default__ham;`, block A's learned statements that name `default__ham`
(extracted mechanically, as S-02's `learned.py`), `derive_type default__ham ctl default__ctl;`, and Q-L2 (c) if ruled.
Nothing for `default__ctl`, nothing that names `sim_motor` or `sim_ctl`, no `nonroot` ability for `default__ham`
unless the learned record shows HAM needs it non-root. The build checks the copy's first 501 lines equal the lab's file.

### 2.4 The configuration file (scratch)
`docs/evidence/T-07b/e3/e3-ham.conf`, staged unchanged as `/data/crashlab/e3/e3-ham.conf`: `ham_log=`, `ham_verbosity=`,
`ham_launcher=`, `entity_prefix=e3`, `condition=death`, `restart_line=/data/crashlab/bin/reference`, `rearm=no`. Its
SHA-256 is in the build record and printed by the driver (the image's copy, from its od dump).

### 2.5 Scratch files and their tries
`e3/e3_rows.c` (the driver, with the libham calls; links `libham.so.2`), `e3/e3_launch.c`, `e3/e3_autorun.sh`
(T-07's autorun form: env, od dumps of `bin/` and the staged HAM files, `pidin`, sshd_disable, the driver, in `e3l`
the generation record, DONE, shutdown), `e3/e3-ham.conf`, `e3/rows-e3l.txt`, `e3/rows-e3.txt`, `build-e3a.sh` and
`build-e3b.sh` (or one `build-e3.sh`, Q-L3), `block-e3a.sh`, `block-e3b.sh`, a uses file in `t07-run.sh`'s form,
`e3/learned.py`, `e3/readout.py`, `e3/readout_tries.py`. `ham`, `hamctrl` and the driver need `libham.so.2` at run time:
where it goes in the image (the boot image or `/data/crashlab/lib` with `LD_LIBRARY_PATH` in the autorun) is read from
mkqnximage's local docs at stop 1 (UNVERIFIED). The C files get a compile try before the stop is committed, in a
subshell under `env -i` with the SDP's variables (R329), never in the suite's shell.

### 2.6 Build and blocks (Q-L3)
The build script follows `docs/evidence/T-07/build-t07.sh`: a clone at the commit; `make matrix`'s three build steps for
`reference`; S-02's unchanged-image trial (its function `trial_of`, byte for byte) before any scratch image is trusted;
the scratch C by the clone manifest's qcc line (plus `-lham` for the driver); each image folder a copy of the clone's
with exactly the listed changes (stage/autorun.sh, stage/bin additions, stage/e3/, the policy copy in `e3` only, the
generation mode in `e3l` only, `data_files.custom` lines for them); mkqnximage with the manifest's own arguments, only
the policy mode differing where named; the record with every command line and every input's and output's SHA-256 and
size; `build_e3=OK` last. Everything under `~/t07b-scratch/` (refused if it exists); no `rm` without `${VAR:?}`.
**Two stops are proposed (S-02's E8 precedent, R321-R322):** stop 1a (block A, learning) then a read stop (the learned
statements, the lead rules the copy), then stop 1b (block B, E3). The card says one build and one block; with one, the
HAM type must be written from the docs and the binary's strings, and a policy that stops HAM ends E3 as "HAM did not
run", which spends R328 item 2's one re-run on the policy.

### 2.7 The readout (`e3/readout.py`, `python3 -I -B`, over block B's serial log, CRLF stripped)
Per row it prints the four facts of R328 item 1 and the data:
- `E3ROW <row> N=<n> killed_pid=<p> armed_before_N=<0|1> complete=<0|1> ham_ran=<0|1>`
- (a) `ham_restart=<0|1>`: HAM's log has `Entity "e3<row>" with pid: <killed_pid> died` (or `died abnormally`), then a
  `Restarted:` line for that entity; and `.info` shows `Num Restarts : 1` and `Entity Pid : <new_pid>`, new_pid ≠
  killed_pid.
- (b) `client=<0|1> new_pid=<p> uid=<u> gid=<g> type=<t>`: a CLIENT line of new_pid, with uid, gid and type equal to the
  killed controller's own CLIENT line (pid = SPAWN's `controller_pid`).
- (c) `writer=<0|1>`: a `WRITER <tick> open uid= gid= type=` line right before a CLIENT line of the same tick with
  `device=motor`, `access=w` or `rw`, `pid=<new_pid>` (trace-format.md:73's pairing), its uid, gid and type equal too.
- (d) `accept=<0|1> c=<tick|none>`: the first ACCEPT at a tick c > N after that WRITER open, with no WRITER close
  between.
- data, no rule, in emulation: `c_minus_N`, `regain_tick=N+lease−1+ceil(|v|/dv_brk)` with v the TRACE `v_um_s` of tick
  N+lease−1, lease from SCENARIO's `lease_ticks`, `dv_brk` = `brake_mm_s2` × 1000 × `tick_ns` / 10^9 µm/s per tick,
  and both of F-16's margins; `max_lateness_ns` over CYCLE N .. c; `leftover_killed`, `pgid`, `sid`.
- `complete=1` when the runner's section ends rc=0 with SPAWN and `ARM ... result=OK`, simd's section has
  `SUMMARY ... complete=1`, exactly one `FAULT N F2 ... sent=1`, and the launcher's record (when HAM restarted) is
  present. `ham_ran=1` when every libham call of the row returned success and HAM's log has `Attached Other Entity:
  e3<row>`.
- Last line, R328 item 1 as written, with the precedence fixed here before any run (Q-L4): `E3=INCONCLUSIVE "HAM did
  not run"` when no row has `ham_ran=1`; else `E3=FAIL` when a row with `ham_ran=1` and `complete=1` lacks or differs
  in any of (a)-(d); else `E3=INCONCLUSIVE` when any row is not `complete=1`, has `ham_ran=0` or `armed_before_N=0`;
  else `E3=PASS` (all three rows complete, HAM ran, (a)-(d) hold).
- Seeds (new read checks, R317 item 4) and mutants (the readings that decide E3), made by `readout_tries.py` from
  sections a host script writes in E3's form (none exists before block B): each of A1's three (a CLIENT line with
  another type, a missing WRITER open, no ACCEPT after N) turns PASS into FAIL; also new_pid equal to killed_pid (FAIL),
  no `Restarted:` line (FAIL), HAM's log missing (INCONCLUSIVE "HAM did not run"), `SUMMARY complete=0` (INCONCLUSIVE),
  `armed_ns` after CYCLE N (INCONCLUSIVE), and a CLIENT line with access `r` only (FAIL). Each try prints the line it
  expects and the line it got.

### 2.8 A2
The build script hashes `~/qnx800/target/qnx/x86_64/usr/sbin/ham`, `.../hamctrl`, `.../usr/lib/libham.so.2` and their
staged copies and stops unless each equals its line (51, 53, 47) of `docs/evidence/T-07b/ham-install-20261201.txt`; the
readout repeats the check on the image's od dumps of the staged files.

### 2.9 The stop's commit and hand-off
Scratch code, the build and block scripts, the uses file, the tries' output, the compile try's record, and `stop-1a.md`
(or `stop-1.md`), the suite before the commit; then the owner's hand-off. The block's records come back from the owner's
run; the readout's output and `E3=` go into `docs/evidence/T-07b/e3/` with the command. Not PASS: commit, hand off,
stop (R328 item 2).

## 3. Stop 2: the amendment (only if E3=PASS), outline
One dated section at the end of `docs/spec-v1.md`, "Amendments from E3 (T-07b)", nothing above it edited (so every line
number another record cites stays true): D10.1 (a) applies and D10.2 (a) and the SP-02 E3 paragraph no longer do; K8
exists as D2.8 (a) ruled, graded in T-12, with `R_regain`'s reading as the lead rules Q-L5; R328 item 3's grammar
quoted; the configuration file's path; what the README must state about HAM's set-up (the launcher, the types, the
options, the one restart per entity); each paragraph naming its rulings and records. A3's script lists scope 2's items
and finds each paragraph, and checks every quoted string word for word in the file it quotes (SP-02's check form), shown
red on a planted copy.

## 4. Stop 3: F8 in the lab, outline (its own design note before code)
- simd's parser (`sim_scenario.h`): `f8_at_tick` v5-only (OR8), 1 .. `ticks_total` − 1, on the SCENARIO line; the arm's
  fault 8 (`sim_ctl.h`), accepted only for a declared F8 at that tick; FAULT F8 (Q-P4) after the scenario's FAULT lines.
- The runner: `rf_read_f8` beside `rf_read_f7`; refusals with exit 2 before anything starts (F8 with `--fault F2|F3`,
  F8 twice); the arm; HAM's set-up for an F8 row (after the controller's spawn, before the arm, with `ctl_pid`) from the
  committed configuration file, whose SHA-256 the run's manifest records; the after-run steps of Q-P3.
- HAM itself started once per boot from the image's startup step, from the same configuration file; the launcher as a
  lab program if Q-L1 (a); the policy's new part appended after line 501.
- Docs, additions only and each marked "new in v5": `docs/scenario-format.md`, `docs/trace-format.md`,
  `docs/device-contract.md` ("Faults new in v5").
- Tests red then green from clean builds: A4's bounds, F8 in a v4 file, F8 with F2 or F3 (runner exit 2); simd's refusal
  of an arm with fault 8 when F8 is not declared; the source-guard tests' first-occurrence anchors written around
  (T-07 lesson); every build-chain scratch tree given the new programs' sources (T-07 lesson).
- The owner's second block: at least 3 F8 rows with `reference` (one traced) and M1-M5 in the new form; the readout per
  row of scope 4's facts and A5's manifest hash check.

## 5. Questions for the lead
- **Q-L1 The launcher.** (a) Recommended: HAM's `-s` with the lab's own launcher of section 2.2: the controller runs in
  the pid HAM spawned (HAM's `Entity Pid` is the pid on simd's CLIENT line), the type change uses the runner's own tag
  `ctl`, and no QNX utility needs a new ability. (b) QNX's `secpollaunch` as HAM's `-s` program: it requires a non-root
  caller (`secpollaunch.html:75`), so HAM would run non-root (UNVERIFIED that it can; `hamctrl` must be run as root,
  `hamctrl.html`), a setuid-root `secpollaunch` in the boot image and a configuration under `/proc/boot` named by HAM's
  type; it spawns the controller in a new pid. (c) QNX's `on -T default__ctl -u ctl_user` as the `-s` program: HAM's
  type then needs `settypeid:default__ctl`, and `on` waits for the controller as its child, so HAM watches `on`'s pid.
  (d) No launcher: by F-4 and F-5, a FAIL on (b) and (c) is expected.
- **Q-L2 The policy part:** (a) and (b) of Q-P2 as written; (c) the connect rule on `default`, only if block A shows
  it, or the attacher under a derived type of its own.
- **Q-L3 The blocks:** two stops (block A learning, a read stop, block B E3) or the card's one block.
- **Q-L4 E3's precedence and "HAM ran"** as section 2.7 fixes them, before any run.
- **Q-L5 `R_regain`'s reading** (F-16): both printed as data now; the amendment states the ruled one.
- **Q-L6 Rows:** N = 120, 150, 180 on M1's committed `f0.scn`, run with today's `--fault F2 --at-tick N`.

## 6. UNVERIFIED (not run, not checked)
- Everything about HAM on this image: that it starts on this SDP's kernel and libc (R327), sees F2's SIGKILL, accepts
  `ham_attach` of a process of another uid, runs `-s`, which verbosity prints which line, its priorities, group and
  session, its Guardian's behaviour, and what its type needs under the policy.
- That `secpol_transition_type(NULL, "ctl", 0)` from `default__ham` and the later `setuid`/`setgid` succeed as root, in
  that order; that `execv` keeps the type.
- The gid HAM sets without a launcher; F-5 and every other reading of the binary's strings (imports are not behaviour).
- `pidin`'s options for a parent and name filter; where `libham.so.2` goes in the image; mkqnximage's snippet names.
- Expected block times; whether the learning mode's record covers what the enforcing run needs (R322's lesson: a
  learning run cannot show a need its own mode serves another way).
- The accept-log and replay questions for FAULT F8 (Q-P4), and everything in sections 3 and 4.

## 7. This commit
`locks/card` set to `T-07b`; `docs/evidence/T-07b/next-64.txt` (NEXT 64 verbatim) and this plan. Before it:
`compgen -e | grep -c '^QNX_'` prints 0, then `make host-test` and `make hero-test` exit 0, with no kernel fault line
after them (R305); the suite is run and read, and the commit is a separate step.
