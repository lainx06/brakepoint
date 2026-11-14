# T-05 scope 4: the same blocked interval in QNX System Profiler (owner step)

This is a bonus shot, done by the owner in QNX Momentics IDE. It answers one question: does QNX's own tool, reading
the committed C7 trace file, show the controller's control thread waiting for a reply during the interval the hero
page shows? The result is recorded either way: a screenshot, or "could not open" with the IDE's message.

Nothing here has been tried by the builder: the sandbox has no IDE. The click path below is how I expect the IDE
to be laid out, **UNVERIFIED**. Only the numbers come from committed evidence.

## The file
| | |
|---|---|
| File | `docs/evidence/T-05/runs/lab-20261114T043339Z/ktrace/C7.kev` |
| Size, SHA-256 | 5 358 087 bytes, `5717531e717dd78b410ac07059b79bd320a44c00b875d24ffaa7a2a7fa91afcb` (`ktrace.txt`: the guest's hash, the host's hash of the console dump and the committed file agree) |
| Recorded by | `tracelogger -d1 -E -w -c -k 64 -b 256 -F 2` (wide events, the Interrupt class off), QNX 8.0.0, in QEMU TCG, capture trial 2 |
| Trace header | `TRACE_DATE` Sat Nov 14 04:35:24 2026; `TRACE_CYCLES_PER_SEC` 3931785948; 2 CPUs |
| Length | about 7192 ms from the first event to the last |

## What to look for
All of it from `timeline/lab-20261114T043339Z/C7.filtered.txt`, `C7.align.json` and `C7.crosscheck.txt`
(`python3 -I host/ktrace.py check ...`, and a short Python call of `ktrace.kernel_writes()` for the times):

| | |
|---|---|
| Process | `logblock`, pid **774167**; the control thread is **thread 1** (priority 30) |
| Its server | `simd`, pid **774166**, thread 1 (priority 40) |
| The write | `MsgSendv` of 53 bytes on connection 6 (`/dev/sim/log`), entered in tick 506 |
| Blocked from | **5190.685 ms** after the trace's first event (timestamp `0x656f192742`) |
| Blocked until | **5268.585 ms** after the first event (timestamp `0x65815ab60c`), in tick 514 |
| Duration | **77.900 ms**: the thread is REPLY-blocked on simd for about 8 ticks of 10 ms |
| In between | simd keeps receiving its timer pulse every 10 ms (ticks 507 to 514) and re-arming its timer; the checker's K2 first break is tick 510, which starts 5228.568 ms after the first event |
| For contrast | the same thread's lidar read just before it, in the same tick, took about 0.1 ms from entry (`0x656f0d41ee`) to exit (`0x656f132e86`) |

The times are in emulation (QEMU TCG), for this one recorded run.

## Steps (expected; adjust to what the IDE shows)
1. Copy the file out of the repository first, so the IDE writes nothing into the evidence folder:
   `mkdir -p ~/t05-profiler && cp docs/evidence/T-05/runs/lab-20261114T043339Z/ktrace/C7.kev ~/t05-profiler/`
   then `sha256sum ~/t05-profiler/C7.kev` (it must print the hash above).
2. Start Momentics IDE 8.0.3. Note its exact version (Help > About).
3. Open the copy (File > Open File...), with the System Profiler editor if the IDE asks, and switch to the
   **QNX System Profiler** perspective.
4. In the timeline, show only the processes `logblock` (pid 774167) and `simd` (pid 774166), with their threads.
5. Go to about 5.19 s after the start of the trace and zoom until about 100 ms are visible.
6. Thread 1 of `logblock` should be in the Reply state (waiting for simd) from about 5190.7 ms to 5268.6 ms, while
   `simd` wakes every 10 ms. Select that interval; note the duration the IDE reports.
7. Take a screenshot of the timeline with that interval visible. Crop it so that it shows **no home folder, no
   login name and no workspace path** (window title, file tabs, status bar): `host/a5-check.sh` cannot read images.

## What to commit (owner)
- The screenshot, if the IDE showed the trace: `docs/evidence/T-05/system-profiler-C7.png`.
- The result block below, filled in. If the IDE could not read the file, that is the result: write its message.

```
Momentics IDE version (Help > About): 8.0.3.202602121122
SHA-256 of the file opened (sha256sum): 5717531e717dd78b410ac07059b79bd320a44c00b875d24ffaa7a2a7fa91afcb
Opened in System Profiler: yes (Summary: C7.kev (OK), 7.192 s, 141,195 events, 0 of 332 buffers dropped, 2 CPUs, OS 8.0.0)
If no, the IDE's message: n/a
Thread 1 of logblock (pid 774167) in the Reply state from 5190.694 ms to 5268.539 ms (duration 77.845 ms):
event 103353 at 5s 190ms 685us is logblock Thread 1 MsgSend (64) Enter, type _IO_WRITE(258); at 689us the message
is sent to simd (pid 774166); at 694us Thread 1 enters Reply. At 5s 268ms 537us simd replies, and at 539us
Thread 1 is Ready.
Same interval as the hero page (5190.685 ms to 5268.585 ms, 77.900 ms): yes. The start is the same kernel event
(MsgSend Enter at 5190.685 ms). The IDE's Reply state runs 9 us after the send to 46 us before the hero page's
end, which uses the thread's kernel-call exit event.
Screenshot committed: yes (system-profiler-C7.png)
Date: 2026-11-14
```

## What this step does not show
It is a second reading of the same trace file by another tool, not a second measurement. Whether the IDE (8.0.3)
reads a trace of an 8.0.5 target is itself part of the question. If it cannot, the hero page stands on QNX's
`traceprinter` decoding, which is what the cross-check used.
