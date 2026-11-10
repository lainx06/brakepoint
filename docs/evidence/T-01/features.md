# T-01 features table (A2: card steps 2 and 5)

Status: **complete.** Every feature in card steps 2 and 5 has a row with PASS / FAIL / NOT AVAILABLE, evidence and
QNX 8.0 doc links (www.qnx.com only, R12). Each row comes from the run whose image profile matches the check; the
security-policy row comes only from a secpol-profile image (R8).

Generated, unedited, by:
```
python3 -I host/features_table.py docs/evidence/T-01/runs/features-20261110T010410Z \
    docs/evidence/T-01/runs/secpol-20261110T023754Z docs/evidence/T-01/runs/trace-20261110T033210Z
```
(exit 0: every check has a PASS / FAIL / NOT_AVAILABLE row). Each check prints one `FEATURE` line; its program and
its PASS rule are in `target/features/fc_*.c`. Every run cited here is `status=COMPLETE` with its dump check OK (the
guest ran exactly the binaries in the run's manifest), built from a clean tree.

| Feature | Verdict | Measured (from the FEATURE line) | Evidence | QNX 8.0 docs |
|---|---|---|---|---|
| Resource manager framework (resmgr_attach, iofunc defaults) | PASS | `reason=open_read_stat_match path=/dev/fc/rm read_bytes=22 text_match=yes st_type=S_IFNAM st_size=22` | `runs/features-20261110T010410Z` (profile features, manifest d188c3c9efa2) | [resmgr_attach](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/r/resmgr_attach.html) |
| Message passing (MsgSend/MsgReceive/MsgReply) and pulses | PASS | `reason=reply_and_pulse_match reply_ok=yes pulse_rcvid=0 pulse_code=1(expected=1) pulse_value=12345(expected=12345) send_roundtrip_us=1371.0 server_errno=0` | `runs/features-20261110T010410Z` (profile features, manifest d188c3c9efa2) | [channelcreate](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html), [msgsendpulse](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgsendpulse.html) |
| Priority inheritance default; _NTO_CHF_FIXED_PRIORITY turns it off | PASS | `reason=inherits_by_default_fixed_when_flagged server_assigned=10 client=30 default_channel_running_prio=30(expected=30) fixed_priority_channel_running_prio=10(expected=10) before_receive_a=10 before_receive_b=10 assigned_on_a=30 assigned_on_b=10 server_errno=0` | `runs/features-20261110T010410Z` (profile features, manifest d188c3c9efa2) | [channelcreate](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html), [schedget](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/s/schedget.html), [sched_param](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/s/sched_param.html) |
| Disconnect notification when a client is killed (SIGKILL) | PASS | `reason=both_notified_within_1s raw_channel_pulse_us=927.6 raw_detail=ok raw_errno=0 resmgr_close_ocb_us=761.3 resmgr_detail=ok resmgr_errno=0 close_ocb_info_pid=495636 killed_child_pid=495636` | `runs/features-20261110T010410Z` (profile features, manifest d188c3c9efa2) | [channelcreate](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/channelcreate.html), [timertimeout](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timertimeout.html), [resmgr_attach](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/r/resmgr_attach.html) |
| procmgr_event_notify for process death | PASS | `reason=pulse_value_is_dying_pid child_pid=507924 delivered=before_reap pulse_code=2(expected=2) pulse_value=507924 kill_to_pulse_us=1506.6 other_pulses=0 registration=MsgRegisterEvent(SYSMGR_COID)+SIGEV_MAKE_UPDATEABLE` | `runs/features-20261110T010410Z` (profile features, manifest d188c3c9efa2) | [procmgr_event_notify](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/p/procmgr_event_notify.html), [msgregisterevent](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/m/msgregisterevent.html) |
| SIGSTOP / SIGCONT on a target process | PASS | `reason=stops_and_resumes count_running_200ms=101 count_stopped_200ms=0 count_resumed_200ms=101 waitpid_stopped=yes stop_signal=23` | `runs/features-20261110T010410Z` (profile features, manifest d188c3c9efa2) | [waitpid](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/w/waitpid.html) |
| SCHED_FIFO priority and a periodic 10 ms timer pulse | PASS | `reason=fifo20_all_500_median_within_0.5ms fifo_readback=SCHED_FIFO/20 policy=1 prio=20 periods=500/500 median_us=10009.0 min_us=9588.4 p99_us=10331.1 max_us=10393.1 clockperiod_ns=1000000 clock_getres_ns=1000000` | `runs/features-20261110T010410Z` (profile features, manifest d188c3c9efa2) | [timer_create](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timer_create.html), [clockperiod](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/c/clockperiod.html), [timertimeout](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/t/timertimeout.html), [sched_param](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/s/sched_param.html) |
| Security types and policies; resource-manager permission check (step 5) | PASS | `reason=types_read_back_rogue_denied_allowed_permitted mode=policy_enforced type_readback=ok allowed_exit=0(expected=0) rogue_exit=1(expected=1,EPERM) types_launched=fc_guard_t,fc_allowed_t,fc_rogue_t mechanism=secpol_check_permission(fc_guard:write)` | `runs/secpol-20261110T023754Z` (profile secpol, manifest 79006a26eb6d) | [mkqnximage_secpol](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/mkqnximage_secpol.html), [secpol_language](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/secpol_language.html), [restrict_permissions_by_object](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/manual/restrict_permissions_by_object.html), [secpol_get_type_name](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.security.system/topic/secpol_get_type_name.html) |
| tracelogger kernel trace, decoded with traceprinter (step 5) | PASS | `reason=decoded_own_msgsend_and_msgreceive_events tracelogger_exit=0 kev_bytes=78787 traceprinter_exit=0 decoded_lines=4987 kernel_call_lines=1330 msg_send_lines=420 msg_receive_lines=425 own_pid_lines=1646 own_receive_state_lines=200 own_reply_or_send_state_lines=204 msgsend_rounds=200/200 traceprinter=/data/crashlab/bin/traceprinter` | `runs/trace-20261110T033210Z` (profile trace, manifest 41cdc1bcb30b) | [tracelogger](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/t/tracelogger.html), [traceprinter](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.utilities/topic/t/traceprinter.html) |

## Step 5 details
**Security types and policies: PASS** (`runs/secpol-20261110T023754Z`, enforcing mode). In this image a policy is
in force (QNX's enforcing value of `--secpol`, policy compiled into `/proc/boot/secpol.bin`). `on -T` launched a guarded resource manager
(`/dev/fc/guarded`) as `fc_guard_t` and a client twice, as `fc_allowed_t` and `fc_rogue_t`; every process read back
the type it was launched as. The resource manager checks `secpol_check_permission(&ctp->info, secpol_type_id(),
fc_guard:write)` on each open for writing: `fc_allowed_t`'s open succeeded, `fc_rogue_t`'s got `EPERM`. This is the
mechanism fault F4 will use. How the policy was made (the documented open-mode workflow, over serial instead of sftp):
1. Pass 1, `--secpol=open` (`runs/secpol-20261110T022950Z`): nothing constrained; QNX's `secpolgenerate` recorded the
   rules the system used and autorun printed them (`/dev/secpolgenerate/policy`) between non-DUMP markers.
2. `target/secpol/policy.txt` = our declarations (class `fc_guard`, types) + that record, unchanged except for one
   removed rule: `fc_rogue_t`'s write permission on `fc_guard`.
3. Later passes: enforcing mode with that policy.

**tracelogger + traceprinter: PASS** (`runs/trace-20261110T033210Z`, ruling R27).
- Capture: `tracelogger -s 1 -n 4 -f /dev/shmem/fc_trace.kev` (instrumented kernel `procnto-smp-instr`) exited 0 and
  wrote 78787 bytes during 200/200 MsgSend round trips.
- Decode on the target: the SDP's `traceprinter` (staged into `/data/crashlab/bin` for the trace profile only, R27;
  hashed in the manifest, `b0da37a44041f4d8...` = the SDP file, and confirmed in the guest: `dump traceprinter: yes`)
  exited 0 and produced 4987 lines: 1330 kernel-call lines, 420 message-send and 425 message-receive lines.
- Attribution to this check: 200 thread-state lines with this process's pid in RECEIVE state (the echo server thread
  in MsgReceive) and 204 in REPLY or SEND state (the main thread in MsgSend), for 200 round trips. Sample decoded
  lines are in the run's `serial.log` (`trace head:` / `trace sample:`).
- History: the first trace run (`runs/trace-20261110T023936Z`) was NOT AVAILABLE: the default image has
  `tracelogger` but no `traceprinter`. R27 approved staging it; `traceprinter` needs only `libc.so.6` and
  `libgcc_s.so.1` (`ntox86_64-readelf -d`), which the image already has, so nothing else was staged.

## Timing results: in emulation, under these assumptions
QEMU 8.2.2, TCG (`-accel tcg -cpu max`), TCG CPU model lacks PCID (kernel warning at boot), 2 vCPUs, 1 GiB,
WSL2 host (Windows 11 build 26200, Ryzen 7 7800X3D), one run per row, `ClockPeriod(CLOCK_MONOTONIC)` = 1000000 ns and
`clock_getres(CLOCK_MONOTONIC)` = 1000000 ns (both recorded by `fc_timer`). The microsecond figures in the
disconnect, process-death and message-passing rows are recorded, not judged (their checks only require "within 1 s").

## Run history (every run is kept and committed)
| Run | Commit | Result |
|---|---|---|
| `runs/features-20261110T005951Z` | `1d9964f` | 4 PASS; prio_inherit FAIL; disconnect FAIL (raw part); procmgr_death no result line (SIGSEGV). Red record. |
| `runs/features-20261110T010410Z` | `e42eb27` | 7 PASS (cited above). |
| `runs/secpol-20261110T022950Z` | `e3f091d` | Pass 1, open mode: types read back; no enforcement (FAIL by the check's rule, as expected); policy record printed. |
| `runs/secpol-20261110T023227Z` | `482842c` | Enforcing mode: rogue denied, allowed permitted, but every type name read back "unknown"; the check's code did not test the readback and printed PASS. **That PASS is not valid** and is not cited. |
| `runs/secpol-20261110T023520Z` | `934729b` | Readback added to the PASS rule plus diagnostics: FAIL `guarded_server_not_up` (server exit 200, type "unknown"). Policy file present and readable, type IDs right, names NULL with a NULL handle. |
| `runs/secpol-20261110T023754Z` | `438f918` | Names looked up through one installed default handle (`secpol_open(NULL, SECPOL_USE_AS_DEFAULT)`): PASS (cited above). |
| `runs/trace-20261110T023936Z` | `84ce00e` | Capture OK, decode NOT AVAILABLE (no `traceprinter` in the default image). Superseded. |
| `runs/trace-20261110T033210Z` | `34f6115` | R27 `traceprinter` staged: captured, decoded on the target, events attributed to the check: PASS (cited above). |

What changed between the step-2 runs (`e42eb27`), and why each was a fault in the check, not in QNX:
- `fc_prio`: run 1 used one server thread for both channels. It inherited 30 on channel A and was still at 30 when
  channel B's message arrived; a fixed-priority channel leaves the receiver's priority as it is. Run 2 uses one fresh
  thread per channel and also requires a before-receive reading of 10 (stricter).
- `fc_disconnect`: run 1 created the raw channel with `_NTO_CHF_PRIVATE`, which the ChannelCreate docs say refuses
  connections from other processes, so the forked child never connected.
- `fc_procdeath`: run 1 crashed (SIGSEGV) before printing anything. Run 2 adds progress lines, prints the result
  before cleanup and calls `procmgr_event_notify(0, &ev)` instead of `(0, NULL)`; its progress lines reach the end.
  That fits a NULL-event crash in run 1, but the cause is UNVERIFIED.
The PASS rules did not change (the lead confirmed this for the step-2 runs).

## Observations (not judged)
- `prio_inherit`: while handling the message on the default channel, `SchedGet()` reported `sched_priority=30` as
  well as `sched_curpriority=30`. The sched_param docs say `sched_priority` excludes temporary changes. What QNX
  counts as temporary here is UNVERIFIED; the PASS rule uses `sched_curpriority`, as planned.
- `procmgr_death`: the pulse's value was the dying child's pid (`pulse_value=507924`, `child_pid=507924`), delivered
  before the parent reaped the child, as the docs describe for an updateable, registered event.
- `secpol`: with a NULL handle, `secpol_get_type_name()` returned NULL in enforcing mode although the type IDs were
  right; through an installed default handle it returned the names. Why the NULL-handle form fails is UNVERIFIED.
- Known image noise (R25): `Memory fault (core dumped)` after `---> Starting sshd`, and no network interface.
