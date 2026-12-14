# f1's C7 trace in QNX System Profiler (owner step, T-22)

The owner opened the kernel trace of row C7 of the fresh lab run of 2026-12-13 (f1, `lab-20261213T210439Z`: the
controller that waits for its log, with the slow log) in QNX's own viewer and took three screenshots. This page says
what the owner did, which file it was, and what each screenshot shows, each beside the record that agrees or
disagrees with it. It answers one question: does QNX's own tool, on the committed trace, show the same log wait that
the lab's records give?

How to read the numbers: a number in quotes followed by **(owner's screenshot)** is what the owner's IDE showed on the
screen, read off the owner's screenshot (named in the section's heading, or beside the mark); no record holds it, and
how the IDE computes it is not known here. Every other number is a record's, quoted from the line its `file:line` names. Every time on this page
is in emulation (QEMU TCG), for this one recorded row, and says nothing about a real robot.

## What the owner did
- The owner copied f1's `ktrace/C7.kev` into the IDE's workspace as `t05-trace/f1-C7.kev` (the card,
  `docs/tasks/T-22.md:14`: `IDE workspace as`), opened it with QNX System Profiler in
  Momentics IDE (`docs/tasks/T-22.md:13`: `QNX System Profiler (Momentics IDE 8.0.3)`), and took the three screenshots
  below. Each screenshot's title bar names "t05-trace/f1-C7.kev" (owner's screenshot).
- The SHA-256 of the copy the owner opened is not recorded: that it is the committed file is the card's statement,
  UNVERIFIED here. The Summary's counts agree with the committed file's records (below), which fits the same file but
  does not show it.

## The file
| | |
|---|---|
| File | `docs/evidence/T-12c/runs/lab-20261213T210439Z/ktrace/C7.kev` |
| Size and SHA-256, as the run recorded them | `docs/evidence/T-12c/runs/lab-20261213T210439Z/ktrace.txt:3`: `kev_bytes=6052583 kev_sha256=daab64cbe65618d524de54ea085adfbc98e42c180859420df9e028088a3657a0` (the guest's file and the host's copy of the console dump agree: `match=yes`) |
| The committed file | the same size and SHA-256 (`stat -c %s` and `sha256sum` on the path above; the claims check computes both) |
| Recorded by | `docs/evidence/T-22/profiler-numbers.txt:3`: `tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=C7 -f /dev/shmem/crashlab.C7.kev` |
| The record's numbers | `docs/evidence/T-22/profiler-numbers.txt`, made by `python3 -I -B docs/evidence/T-22/profiler_numbers.py` (the decoder's committed filtered text read with `host/ktrace.py`'s own functions) |

## Summary (`docs/evidence/T-20/profiler/profiler-f1-C7-summary.png`)
The IDE's Summary page of the file, beside the trace's own records (in emulation, for this one recorded row):

| | The screenshot | The record | |
|---|---|---|---|
| Opened | "f1-C7.kev (OK)" (owner's screenshot) | | |
| Total log file time | "7.392 s" (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:4`: `last kept event 7392.497 ms after it` | agrees, to the IDE's three decimals |
| Events | "160,715" (owner's screenshot) | `docs/evidence/T-12c/f1/timeline/C7.filter.txt:2`: `full_text_events=161090`; `docs/evidence/T-22/profiler-numbers.txt:6`: `the full text's count less one BUFFER event per buffer: 160715` | the decoded text has more; the IDE's number equals the decoded count less one BUFFER event per buffer. That the IDE leaves those events out of its count is an inference, UNVERIFIED |
| Dropped buffers | "0 of 375" (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:5`: `375 in all, 0 missing`; `docs/evidence/T-12c/f1/timeline/C7.check-console.txt:3`: `cpu0 1..179, cpu1 1..196` | agrees |
| CPUs | "2" (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:2`: `TRACE_CPU_NUM 2` | agrees |
| OS version | "8.0.0" (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:2`: `TRACE_SYS_RELEASE 8.0.0` | agrees |

## Timeline (`docs/evidence/T-20/profiler/profiler-f1-C7-timeline.png`)
The whole trace, ".000 ns" to "7.392 s" on the time axis (owner's screenshot), filtered to the processes simd and logblock
(the controller), with simd's thread and logblock's two threads. What the timeline shows is read off the image by eye;
positions are approximate (in emulation, for this one recorded row):

| | The screenshot | The record | |
|---|---|---|---|
| logblock Thread 1 | one long blue span, between the axis marks "4.500 s" and "5.625 s" (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:30`: `log write 6: thread 1, 53 bytes, sent at 5169.977 ms (tick 506)`, `its call exits at 5248.832 ms (tick 514)` | agrees: that log write is the one long wait of the control thread |
| logblock Thread 1, near the start | a short blue mark (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:25`: `log write 1: thread 1, 56 bytes, sent at 157.310 ms (tick 4)` | fits, by position only |
| logblock Thread 2 | short blue marks spread over the run (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:26-32`: every log write on these lines is thread 2's, except the long one above | fits, by position only; the marks were not counted against the writes |

What the IDE's colours stand for is not read here: blue is taken to be a wait for a reply only because the records
put the log writes there.

## Selection (`docs/evidence/T-20/profiler/profiler-f1-C7-selection.png`)
The owner zoomed to "4.235 s" to "6.084 s" (owner's screenshot) and selected the long blue span on logblock Thread 1
by hand. Beside the records (in emulation, for this one recorded row):

| | The screenshot | The record | |
|---|---|---|---|
| The selection | "5.169 s - 5.252 s (82.967 ms)" (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:30`: `sent at 5169.977 ms (tick 506)`, `its call exits at 5248.832 ms (tick 514): 78.855 ms in the kernel between send and exit` | the start agrees to the millisecond; the end and the length are longer than the record's: the selection is drawn by hand |
| The thread's state across it | the selection covers the blue span (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:22`: `THREPLY at 5169.985 ms`; `docs/evidence/T-22/profiler-numbers.txt:23`: `THREADY at 5248.788 ms` | agrees: the thread is in the Reply state, waiting for the log's reply, across the span |
| The event list's selected row | event "107392", time "5s 169ms 837us", owner "logblock Thread 1", type "Ready", data "policy_name FIFO pid 1097751 tid 1 priority 30" (owner's screenshot; the row is cut by the window's edge) | `docs/evidence/T-22/profiler-numbers.txt:20`: `THREADY at 5169.838 ms, priority 30 policy 1` | agrees: the time within the IDE's last digit, as T-04d's correction found too (`docs/evidence/T-04d/system-profiler.md`, "Correction"), and the priority; the IDE names the policy where the record gives its number. No record numbers events as the IDE does |
| The pid | "pid 1097751" (owner's screenshot) | `docs/evidence/T-22/profiler-numbers.txt:7`: `the controller (logblock): pid 1097751`; `docs/evidence/T-12c/f1/verdicts/C7.md:30`: `the controller's pid 1097751` (a doubt line of C7's report) | agrees |

## The number
The selection is drawn by hand: "82.967 ms" (owner's screenshot, `docs/evidence/T-20/profiler/profiler-f1-C7-selection.png`)
is how far the owner's mouse went, not a measurement. The record's figure is the control thread's log write, accepted
at tick 506 and answered at tick 514: `docs/evidence/T-12c/f1/timeline/C7.check-console.txt:21`: `the control
thread's write of 53 bytes waits from tick 506 to tick 514 in the kernel trace`; that is 8 ticks, 80 ms of simulated
time at `docs/evidence/T-12c/f1/verdicts/C7.md:179`: `tick length: 10 ms`. In the kernel trace the call itself takes
`docs/evidence/T-22/profiler-numbers.txt:30`: `78.855 ms in the kernel between send and exit`. All three are in
emulation, for this one recorded row. The README and the video use the record's figure, 80 ms.
