# T-04d (R166): simd's markers in QNX System Profiler (owner step)

The card (A2): "the owner opens one new `.kev` in System Profiler and records whether the markers show (a screenshot,
or "not shown" as a fact)". It answers one question: in QNX's own tool, reading a committed trace of this card, do
simd's user events 1000 (each control cycle) and 1001 (each fault's onset) show beside the kernel's thread states?
The result is recorded either way.

Nothing here has been tried by the builder: the sandbox has no IDE. The click path is how I expect the IDE to be laid
out, from T-05's owner step (`docs/evidence/T-05/system-profiler.md`, where Momentics IDE 8.0.3 opened a C7 trace),
**UNVERIFIED** for user events. Only the numbers come from committed evidence.

## The file
| | |
|---|---|
| File | `docs/evidence/T-04d/runs/lab-20261119T173829Z/ktrace/C7.kev` (row C7 of scope 2's lab run: logblock on `f5.scn`) |
| Size, SHA-256 | 5 994 119 bytes, `d0e9b4eebb7ca7078a6e02ad409890d2d20b26353bd2687e27fd8e0498c7c1d7` (`ktrace.txt`: the guest's hash, the host's hash of the console dump and the committed file agree) |
| Recorded by | `tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=C7 -f /dev/shmem/crashlab.C7.kev`, QNX 8.0.0, in QEMU TCG |
| Trace header | `TRACE_DATE` Thu Nov 19 17:40:25 2026; `TRACE_CYCLES_PER_SEC` 3914851540; 2 CPUs |
| Length | 7371.915 ms from the first event to the last one the decoder's filter keeps (the IDE shows every event, so its length can be a little longer) |

## What to look for
From `docs/evidence/T-04d/scope2/profiler-numbers.txt` (`python3 -I -B docs/evidence/T-04d/scope2/profiler_numbers.py`,
which reads the committed filtered text with `host/ktrace.py`'s own functions). Times are milliseconds after the trace's
first event, in emulation (QEMU TCG), for this one recorded run.

| | |
|---|---|
| simd | pid **983062**, thread 1: every marker is on this thread, by inference (traceprinter prints no pid or tid on a user event; R206) |
| The controller | `logblock`, pid **983063**; its control thread is **thread 1** |
| User event 1000 | **701** of them, one per cycle: data0 = the cycle (0 .. 700), data1 = 700 (ticks_total), all on CPU 1 |
| User event 1001 | **2**: data0 = the tick, data1 = the fault number. F5 at tick 0: **103.946 ms**. F1 at tick 300: **3104.501 ms** |
| Cycle marks to find | cycle 0 at 103.929 ms; cycle 300 at 3104.492 ms; cycle 507 at **5174.662 ms**; cycle 515 at **5254.552 ms** |
| The blocked write | the control thread's write of 53 bytes to `/dev/sim/log`: sent at **5175.614 ms** (tick 507), its call exits at **5254.588 ms** (tick 515), 78.974 ms; simd's cycle marks 508 to 515 fall inside it |

How traceprinter 1.02 prints them (`docs/trace-format.md`, "Markers"; lines 117903 and 6860 of the filtered text):
```
t:0x6f490352f5 CPU:01 USREVENT        :EVENT:1000        , d0:0x000001fb d1:0x000002bc
t:0x6aa9cb9c0c CPU:01 USREVENT        :EVENT:1001         STR:"", d0:0x00000000 d1:0x00000005
```
The first is cycle 507's mark. The second is the F5 mark: its data0 is 0, whose bytes up to the first NUL are an
empty, printable string, so traceprinter adds `STR:""`. How the IDE names or draws them is not known: record what it
shows.

## Steps (expected; adjust to what the IDE shows)
1. Copy the file out of the repository first, so the IDE writes nothing into the evidence folder:
   `mkdir -p ~/t04d-profiler && cp docs/evidence/T-04d/runs/lab-20261119T173829Z/ktrace/C7.kev ~/t04d-profiler/`
   then `sha256sum ~/t04d-profiler/C7.kev` (it must print the hash above).
2. Start Momentics IDE 8.0.3. Note its exact version (Help > About).
3. Open the copy (File > Open File...), with the System Profiler editor if the IDE asks, and switch to the
   **QNX System Profiler** perspective. Note the Summary line (state, events, buffers dropped).
4. In the timeline, show only the processes `simd` (pid 983062) and `logblock` (pid 983063), with their threads.
5. Go to about 5.17 s after the start of the trace and zoom until about 100 ms are visible (5.17 s to 5.27 s).
6. Look for user events on simd's thread 1 (or on CPU 1), about one every 10 ms: cycles 507 to 515. If the IDE has an
   event list or filter by class, select the user events and note the count it gives (701 + 2 expected) and whether
   data0 shows the cycle numbers.
7. Then go to about 3.104 s (the F1 mark, user event 1001 with data1 1) and about 0.104 s (the F5 mark, data1 5).
8. If the markers show, take a screenshot of the timeline at step 5 with the markers and logblock's thread 1 visible.
   Crop it so that it shows **no home folder, no login name and no workspace path** (window title, file tabs, status
   bar): `host/a5-check.sh` cannot read images.

## What to commit (owner)
- The screenshot, if the IDE showed the markers: `docs/evidence/T-04d/system-profiler-C7.png`.
- The result block below, filled in. If the IDE shows no user event, that is the result: write "not shown" and what
  it showed instead.

```
Momentics IDE version (Help > About):
SHA-256 of the file opened (sha256sum):
Opened in System Profiler (its Summary line):
If not opened, the IDE's message:
User events 1000 beside simd's thread states: shown / not shown
  how the IDE shows them (name, data0/data1, which thread or CPU they are drawn on):
  the one of cycle 507 (about 5174.662 ms), its time and data as the IDE shows them:
  the count the IDE gives, if it gives one:
User events 1001: shown / not shown
  at about 103.946 ms (data1 5) and 3104.501 ms (data1 1), as the IDE shows them:
Thread 1 of logblock (pid 983063) in the Reply state from ... to ... (duration ...):
Screenshot: docs/evidence/T-04d/system-profiler-C7.png / none
```


## Result (owner, 2026-11-19)

Momentics IDE version (Help > About): 8.0.3.202602121122
SHA-256 of the file opened (sha256sum): d0e9b4eebb7ca7078a6e02ad409890d2d20b26353bd2687e27fd8e0498c7c1d7
Opened in System Profiler (its Summary line): t04d-C7.kev (OK); 159,406 events; 0 of 372 buffers dropped; 2 CPUs; 7.371 s
If not opened, the IDE's message: opened. Note: the timeline only opens files inside a workspace project ("Editor input must be a workspace file"), so the copy was placed in a project; the Trace Event Log opened it from outside.
User events 1000 beside simd's thread states: shown
  how the IDE shows them: Trace Event Log type "User Event 1000", owner "simd Thread 1", data "d0 0x... d1 0x2bc"; events with d0 = 0 are shown as "string d0 0x0 d1 ..."
  the one of cycle 507 (about 5174.662 ms), its time and data as the IDE shows them: 5s 174ms 661us, User Event 1000, simd Thread 1, d0 0x1fb d1 0x2bc
  cycle 0: 103ms 928us, User Event 1000, "string d0 0x0 d1 0x2bc"; cycle 300: 3s 104ms 491us, User Event 1000, d0 0x12c d1 0x2bc
User events 1001: shown
  F1: 3s 104ms 500us, User Event 1001, simd Thread 1, d0 0x12c d1 0x1
  F5: 103ms 946us, User Event 1001, simd Thread 1, "string d0 0x0 d1 0x5"
The blocked write: logblock (pid 983063) Thread 1, MsgSend (64) Enter type _IO_WRITE(258) to simd (pid 983062) at 5s 175ms 524us, Reply state from 5s 175ms 622us; timeline selection of the blocked stretch 5.175 s - 5.254 s (79.054 ms).
User event count in the IDE: not counted.
Screenshots: system-profiler-C7.png (timeline, 5.175-5.254 s selected), system-profiler-C7-log-5174.png, system-profiler-C7-log-3104.png, system-profiler-C7-log-0104.png (Trace Event Log). Cropped: no title bar, file tab or path.
Correction (owner, 2026-11-19): cycle 507's time first read as 663 us; the screenshot row is 661 us (663 us is the next event). The decoder gives 5174.662 ms.
