# ai-patch-1, R138 item 3: the pipe manager and M5's kernel trace (read-only: no run, no lab change)

These are diagnostic findings. The verdicts are unchanged: the checker judges the plant's records only (`results.md`),
and the kernel trace is not one of its inputs.

## (a) Does the lab image start QNX's pipe manager? Yes
The image the run booted starts the pipe manager.

**The boot steps:**
- The SDP's mkqnximage template, `~/qnx800/host/common/mkqnximage/inputs/startup.sh` lines 98-99, holds
  `STARTU_P(pipe_t,__PIPE_ID__) pipe DROPROOT_N(__PIPE_ID__)` and `waitfor /dev/pipe`.
  - It is the SDP's file, read, not copied.
  - The lab passes no option that removes it: Makefile lines 93-94, `MKQNXIMAGE_ARGS`.
- mkqnximage generated `build/image/output/build/startup.sh`. Its lines 47-48 are `on -T pipe_t -u 24:24 pipe` and
  `waitfor /dev/pipe`.
- `build/image/output/build/ifs.build`:
  - line 51, `startup.sh=output/build/startup.sh`, puts that file in the boot image;
  - line 42, `/proc/boot/startup.sh`, runs it.
- `build/image/output/build/system.build` line 234, `bin/pipe=sbin/pipe`, puts the program in the system image.

**The booted image holds that text:**
- `grep -c -a 'on -T pipe_t -u 24:24 pipe' build/image/output/ifs.bin` gives 1, and `waitfor /dev/pipe` is in it too.
- That `ifs.bin`'s SHA-256, `4025f6a4eb4024dd…`, is the one the run's `deploy-manifest.txt` records for
  `output/ifs.bin`. This build is the run's own: no image was built after it.

**The pipe manager ran during M5:**
- The decoded trace (`ktrace-m5.txt`) has a process named `system/bin/pipe`, pid 188426 (text line 376).
- The controller's connect at text line 33373 woke that process's thread 3 (lines 33379-33380).

**The lab's policy** (`target/secpol/lab-policy.txt`):
- lines 361-374: the pipe manager's type `pipe_t` attaches `pipe:/` and `/dev/pipe`, with the `public_channel` ability;
- lines 105-114: the controller's type `default__ctl` is given `fork`, `prot_exec`, `pgrp` and `map_fixed`, and write
  on `sim_motor`, and no `channel_connect`.

Whether the policy is why the connect below was refused is **UNVERIFIED**. I have not checked how QNX's policy rules
decide a connect to a `public_channel` server.

## (b) What M5's kernel trace shows about the controller's pipe() and its log thread
**The decode** (record: `ktrace-m5.txt`):
- The decoder is T-05's, by the same command `make ktrace-decode` runs: traceprinter twice, the two texts compared.
  The run was by hand, because that target takes only `lab-<UTC>` run names and the Makefile is frozen.
- `M5.kev` is 5 111 959 bytes, SHA-256 `6caa2ec7…`, the dump `ktrace.txt` records (`match=yes`, `overall=OK`).
- The two decodes are identical.
- The text was parsed and attributed by `host/ktrace.py`'s `parse_text` and `attribute`, through `ktrace_m5.py`.
- The controller is pid 606231 (runner.M5's SPAWN).

**Confirmed in the trace (M5 only), in this order:**
1. The controller asked the process manager to resolve a path (text line 33321; the reply status is `0x800b0000`).
   It then made **one ConnectAttach to the pipe manager**, pid 188426 chid 1, at text line 33373. The connect exited
   at line 33382 with `ret_val:-1, errno:1`, and errno 1 is EPERM (`~/qnx800/target/qnx/usr/include/errno.h:52`).
   It is the controller's only connect to the pipe manager in its life.
2. Next, two ConnectAttach calls to simd, pid 606230 (lines 33435 and 33609): its motor and lidar opens.
3. Then SCHED_SET (line 33721), then its first TimerTimeout (line 33735), and its loop's sleeps from there.
4. **The controller never had a second thread.**
   - It had one THCREATE, tid 1 (line 27589), and that is its only thread up to THDEAD tid 1 (line 273736).
   - It made no ThreadCreate kernel call in its life. Its kernel calls: ConnectAttach 20, ConnectDetach 20,
     ConnectServerInfo 29, MsgSendv 1448, MsgSendvnc 30, SchedSet 1, SysCpupageGet 3, SysCpupageSet 1, ThreadCtl 1,
     TimerInfo 1, TimerTimeout 701.
   - No message ever went to the pipe manager, so there was no `fcntl` on a pipe.
   - There was no connect to the log device.

**This matches the agent's code** (`agent/plain.c`):
- `main` calls `start_diagnostics()` first (line 122), then `open_devices()`, then `pthread_setschedparam`, then the
  loop.
- `start_diagnostics()` returns at lines 66-67 when `pipe()` fails, before its `fcntl` and its `pthread_create`
  (lines 69-70).

**UNVERIFIED:**
- That the refused ConnectAttach is the one `pipe()` makes. The trace does not name libc functions, though `pipe()` is
  the agent's only call that reaches the pipe manager.
- That `pipe()` returned failure. The controller's own output stays in the guest (R50 Q16).
- Why the connect was refused (see (a)).
- What happened in rows M1-M4. Only M5 is traced. Their plant records show no log open by the controller
  (`results.md`), but their cause is not seen.

## The wording (R138 #4)
In the lab, the controller's logging never reached the log device. In M5 the kernel trace shows why at the kernel
level:
- its one connect to the pipe manager was refused with EPERM;
- it never created its log thread.

That this refusal is its `pipe()` failing at `plain.c:66-67` fits the code and the trace's order, and is UNVERIFIED.
