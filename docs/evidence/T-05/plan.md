# T-05 plan (builder, Fable 5.2 / high)

Status: posted for the lead's review. No code is written until the lead's OK. Base `22b655b` (HEAD = origin/master,
tag `checker-v1` present). Baseline: `make host-test` -> `host-test: PASS (701 tests, 0 skipped)`. This is testing of
our own software in an emulator. No Fable step was declined so far.

**Read this first (question Q1).** `docs/tasks/T-05.md` is not in the repository, and `locks/card` still says
`T-04a`. I found a card at `~/T-05.md` (96 lines, sha256
`6db5395093cbe82fc8b0441efea0b41f7473948101a6131906caa5a7b3e9829e`) and planned against that copy. The repo wins
(R14): if the committed card differs, I re-read it and amend this plan before anything else.

## Rulings received
The card copy carries R65-R68. Rulings on this plan are recorded here verbatim as the owner relays them.

R70 (lead), on plan.md (`0493080`):
Lead ruling R70 on plan.md (0493080): approved. Record R70 verbatim in plan.md. The owner has now committed
docs/tasks/T-05.md (sha256 6db53950...3e9829e, the copy you planned against), docs/CONTEXT.md and locks/card = T-05.
Q2: approved (lab_test.c changes; the traced run is a normal make lab run). Q3: locks/ktrace. Q4: .kev allowed only at
docs/evidence/T-*/runs/*/ktrace/*.kev, tests both ways; always commit the filtered decoded text with the full text's
hash (the full text is regenerable by make ktrace-decode). Q5: approved with the capture-trial stop rules; if
tracelogger does not exit by itself, stop and report; you may propose the SIGINT variant, the lead rules before it is
built. Q6: approved. Q7: the one-offset check stays a reported measurement. Q8: keep "at most 1 tick" as the PASS
criterion; print every difference. Q9: the fixed line, labelled, with the close-up. Q10: approved; the full
assumption list in a section closed by default. Q11: make lab and make sim only. Q12: approved, plus the IDE version
and the .kev hash recorded. Q13: confirmed. Q14: approved. Q15: no lab mutant.
Yes: do commit 2 (the capture change, its tests, the trace-format section, review.md and the full R1/R26 diff,
compile check), then stop for the lead.

R71 (lead), on the review package (`fe7950d`):
Lead ruling R71: the review package at fe7950d is approved (diff sha256 a36477e2...3658f08 checked; points 1-12
accepted). Record R71 in plan.md.
Yes: run U1 (the capture trial) with review.md's exact command and stop rules. If U1 is clean, run U2 (decode), commit
the run, ktrace.txt, the .kev files and the timeline inputs, then continue with commits 4 and 5 (ktrace.py, the
alignment and cross-check, the checker's C6/C7 reports, the hero page). Stop if a cross-check is DISAGREE or a trace
is INCONCLUSIVE (plan section 10). Run U3 at the regression step. Stop for the owner's System Profiler step. No push.

R72 (lead), on stop-u1.md (`38786f6`):
Lead ruling R72 on stop-u1.md (38786f6): option A with SIGTERM. After TraceEvent(_NTO_TRACE_STOP), lab_test sends
tracelogger one SIGTERM and waits up to 5 s; state=ok only if it exits with status 0. Whether the file is complete is
decided only by the host's completeness checks (all of simd's ticks to the last, consecutive CONTROL buffer numbers,
entry/exit pairs, traceprinter decoding without error); a cut-off trace is INCONCLUSIVE, never partial. Options B and
C rejected. Keep the od dump; measure its time on the next run; if the run comes within 300 s of its 1200 s timeout,
stop and propose a denser format. lab-20261114T041215Z is listed in the report as capture trial 1 (no kernel trace;
the checker's C6 PASS / C7 FAIL with tracing on stands).
Record R72 in plan.md. Yes: make that change in lab_test.c and lab_ktrace.h with its tests (red first: the state rule
on a capture that needed SIGTERM), compile check, make host-test, commit; show the lead the diff of lab_test.c and
lab_ktrace.h with its sha256 in a short stop note, then stop. U1 is not re-run before the lead's OK on that diff.

R73 (lead), on the R72 diff (`dd13114`):
Lead ruling R73: the R72 diff at dd13114 is approved (sha256 0bc9b51b...6e2a checked; the 500 ms flush pause and the
clock-measured wait accepted). Record R73 in plan.md.
Yes: run trial 2 (timeout --kill-after=30 1500 make lab > build/console/t05-lab-2.txt 2>&1) with the same stop rules
plus R72's 900 s rule. If it is clean, continue as R71 said: U2 decode, commit the run and traces, then commits 4 and 5
(ktrace.py, alignment, cross-check, the checker's C6/C7 reports, the hero page), stopping on DISAGREE or an
INCONCLUSIVE trace; U3 at the regression step; stop for the owner's System Profiler step. No push.

R74 (lead), on stop-crosscheck.md (`8d32963`), relayed with the owner's instruction to commit the stop state first:
Lead ruling R74 on stop-crosscheck.md: proposal A accepted. The cross-check compares simd's LOG lines with the
writes simd received. A controller send with no receive event is tolerated only if (1) the kernel shows it failed with
an error, (2) there is no receive event for it, and (3) it was sent at or after tick ticks_total (recording frozen);
any other unreceived send stays DISAGREE. Every tolerated send is counted and listed in the crosscheck output and the
report. Trial 2 may be the demo run; the report states plainly that this rule was refined after trial 2's data, why,
and that it touches only the post-run write. Record R74 in plan.md. Yes: change crosscheck() with tests (red: a
tolerated-looking send inside the run, or without an error, or with a receive event, each still DISAGREE), regenerate
the crosscheck and align outputs, commit, then continue to commit 5 (the hero page) and the rest as R71/R73 said:
U3 (make sim) at the regression step, then stop for the owner's System Profiler step. No push.

Builder's notes on R70 (mine, not the lead's words):
- The committed card (`7143b3a`) is byte-identical to the copy this plan was written against
  (`sha256sum docs/tasks/T-05.md` -> `6db5395093cbe82fc8b0441efea0b41f7473948101a6131906caa5a7b3e9829e`), so no
  amendment is needed. `locks/card` now says `T-05`.
- Q4 changes section 3: the decoded text is never committed whole. The filtered text (the two processes' lines,
  the header and the CONTROL lines) is committed with the full text's hash.
- No ruling numbered R69 has reached me; none is recorded in a committed file (`grep -rn "R69" docs CLAUDE.md` is
  empty at `7143b3a`).

## 0. Facts found while planning
| # | Fact | Command or source | Consequence |
|---|---|---|---|
| P1 | The card and its lock are not committed. `~/CONTEXT.md` also differs from `docs/CONTEXT.md` (a T-05 schedule row, two section 7 items). | `git ls-files docs/tasks` (T-01 .. T-04a only); `cat locks/card` -> `T-04a`; `diff ~/CONTEXT.md docs/CONTEXT.md` | Q1. `make lab` would write runs to `docs/evidence/T-04a/runs` until the lock says T-05. |
| P2 | The frozen checker only judges a run that the lab's evidence check accepts as an acceptance run, and that check only knows runs named `target-test`, `sim` or `lab`. | `checker/evidence_in.py` `run_gate()`; `host/a6_check.py` `RUN_RE`, `LAB_ROWS`, `lab_problems()` | A run with any other name gets INCONCLUSIVE on every rule. The traced run must be an ordinary lab run (section 2.1). |
| P3 | That check also fixes the run's shape: commands.txt must say exactly `make: make lab`; simd sections exactly C1-C8, L1-L3, C7-replay; TEST ids exactly C1-C8, L1-L3, D1. Sections with other names, and lines that are not result lines, are ignored. | `host/evidence.py` `expected_for()`, `run_problems()`, `RESULT_RE`; `host/a6_check.py` lines 646-719, 755-771 | Tracing cannot be a make option or a new row. It can add its own section names and its own line words (not `TRACE`, `LOG` ..., which are plant-trace words). |
| P4 | The owner's baseline guards 16 files, among them `host/a6_check.py`, `host/evidence.py`, `host/src_stamp.py`, `host/baseline_gate.py`, `tests/host/sim_replay.c`, the checker's files and five fixtures. | `python3 -I -c` over `tests/baseline/verdicts.json` (`guarded` keys) | Touching any of them turns the gate to exit 1 until the owner regenerates the baseline (A5). This plan touches none. |
| P5 | The SDP has a Linux `traceprinter` (sha256 `dfbda585...d34a0c`), and it needs the QNX license: in the sandbox it prints `license check failed` (exit 129). | `timeout 20 ~/qnx800/host/linux/x86_64/usr/bin/traceprinter -f /nonexistent.kev </dev/null` | Decoding is an unsandboxed step (section 3). Everything after it must work from committed text, so the page and its tests need no license. |
| P6 | Target `tracelogger` is build `QNXOS_805_B132` (sha256 `ed4d46d1...1083e4`); its usage text lists `-w` (wide events), `-c`, `-n`, `-s`, `-d1`, `-E`, `-F <class>`, `-k` (kernel buffers per CPU, default 8 of about 16k), `-b`, `-A key=value`, `-f`. | the binary's `QNX_usage` and `QNX_info` ELF sections, read with Python (the SDP's `usemsg` also fails the license check) | Options for section 2.3. |
| P7 | `host/a5-check.sh` item 3 fails when any `.kev` file is tracked ("no image or trace file is tracked"). | `host/a5-check.sh` line 51 | The card wants the C7 `.kev` committed. Needs a ruling and a narrow change with tests (Q4). |
| P8 | The lab image runs the instrumented kernel. | T-03a lab run `serial.log` line 30: `procnto-smp-instr` | No kernel change is needed for tracing. |
| P9 | simd's tick: tick 0 arms a one-shot `CLOCK_MONOTONIC` timer with an absolute deadline; each timer pulse is one tick; each tick except the last re-arms the timer with the next absolute deadline, then delivers faults and replies to due log writes. One dispatch thread, FIFO 40. | `target/sim/simd.c` lines 456-483, 700-731; `docs/scenario-format.md`, "The tick timer" | The kernel trace already holds one `TimerSettime` call per tick, carrying a deadline that can be recomputed from simd's own TRACE lines (section 4). No simd change is needed for alignment, as far as documents show. |
| P10 | `logblock`'s control loop is its main thread (FIFO 30); its log thread is a second thread (FIFO 10). The blocking `write()` is in the main thread. | `target/controllers/logblock.c` lines 80-105, 135-170 | "The controller's control thread" is tid 1 of the controller's pid; wide thread events carry the priority as a second check. |
| P11 | In T-03a's recorded run: C7 has `LOG 506 53 replied 514`, the checker's K2 first break is tick 510, braking starts at 515, contact at 594; C6 has `LOG 498 53 replied 498` and no contact. Rows C6 and C7 are 700 ticks each. | `docs/evidence/T-04a/calibration/C7.json`, `C6.json`; the run's simd.C6 and simd.C7 LOG lines | What the traced rows should look like if they repeat. Live runs differ; a different result is reported as it is. |
| P12 | That lab run took 140 s from start to result, and its console carried 20 binary dumps (1 045 472 bytes, about 3.1 MB of hex text) plus 585 kB of sections. | `env.txt` `date_utc` against the mtime of `result.txt`; an `awk` sum over the `dump` lines of `serial.log`; `stat` on `serial.log` | Basis for the dump-time estimate in section 2.5. |
| P13 | `make target` builds every program and every profile stages all of them. | `Makefile` lines 161-169, 204 | A changed `lab_test` changes every profile's image (A5: `make lab` and `make sim` again). |
| P14 | T-01's trace check ran `tracelogger -s 1 -n 4` (fast events) and decoded on the target: 83 203 bytes, `TRACEPRINTER version 1.02`. | `docs/evidence/T-03a/runs/trace-20261113T160349Z/serial.log` | The only measured size so far; it was capped at 4 buffers, so it gives no rate. |
| P15 | Host: Python 3.12.3; 932G disk free, 17 GB memory available. | `df -h --output=avail .`; `free -g` | Well inside the 20 GB limits; the card adds megabytes. |

**QNX 8.0 documentation read for this plan** (read-only, the card's allowance; see Q13), all under
`https://www.qnx.com/developers/docs/8.0/`:
- `com.qnx.doc.neutrino.utilities/topic/t/tracelogger.html`: daemon mode (`-d1`) leaves start and stop to the
  application (`TraceEvent(_NTO_TRACE_START)` / `_NTO_TRACE_STOP`); `-E` still sets up the events; `-F` may be
  repeated; continuous mode logs "until terminated"; one tracelogger at a time; start tracelogger before any
  `_NTO_TRACE_START`.
- `com.qnx.doc.neutrino.utilities/topic/t/traceprinter.html`: options, the header fields
  (`TRACE_CYCLES_PER_SEC`, `TRACE_BOOT_DATE` ...), sample THREAD, PROCESS and CONTROL lines.
- `com.qnx.doc.neutrino.lib_ref/topic/t/traceevent.html`: `_NTO_TRACE_STOP` flushes the active buffer on every CPU;
  a pid filter names one process.
- `com.qnx.doc.sat/topic/kercall_table_Events.html`: the data of each event. Used below: wide `TIMER_SETTIME` entry
  carries the timer's flags and `itime` seconds and nanoseconds; wide `MSG_SENDV` entry carries `coid` and the
  first three words of the message; wide `MSG_RECEIVEV` exit carries `rcvid`, three words and the sender's pid and
  tid; `COMM` events carry `rcvid, pid` or `tid, pid`; THREAD state events carry `pid, tid` (wide: also priority
  and policy); `PROCCREATE_NAME` carries `ppid, pid, name`; `SYS_PATHMGR` carries `pid, tid, pathname`;
  `CONTROLBUFFER` carries a buffer sequence number and an event count.
- `com.qnx.doc.sat/topic/buffers.html`, `buffers_Overruns.html`: a buffer is 1011 slots of 16 bytes; when the
  logger falls behind, the kernel drops all events of that CPU until a buffer is free, and the timestamps then show
  a gap.

All of the above about trace content is from documents. None of it has been seen in a wide-mode trace of this
image: **UNVERIFIED until the first traced run**, and section 4 says what happens if it does not hold.

**Disclosure.** I read the recorded T-03a run's C6/C7 LOG lines and T-04a's C6/C7 reports (P11). The PASS
expressions for A2 and A4 in sections 4 and 5 are the card's, fixed here before any kernel trace exists.

## 1. Scope map
| Card scope | Where in this plan |
|---|---|
| 1 Traced rows C7 and C6, `.kev` through the evidence chain, lost events | section 2 |
| 2 Decoding and alignment, cross-check | sections 3, 4, 5 |
| 3 The hero page | section 6 |
| 4 System Profiler (owner step) | section 7 |
| 5 Tests | section 8 |
| Sequencing, review package, stops | sections 9, 10 |
| Exact unsandboxed commands | section 11 |
| Questions | section 12 |

## 2. Capture: how the trace is recorded, filtered, sized and brought out
### 2.1 The traced run is an ordinary `make lab` run
The goal says all three layers come from one recorded run, and the verdict is the frozen checker's. By P2-P4 the
checker gives a verdict only on a run folder named `lab-<UTC>` that the unchanged evidence check accepts. So rows
C6 and C7 are traced **inside the normal lab suite**: same 12 rows, same sections, same `make lab`, and the kernel
trace is extra evidence beside them. Nothing the baseline guards changes; the gate stays at exit 0.

Rejected: a new suite (for example `hero`). It needs `a6_check.py` and `evidence.py` to learn the name, both
guarded, so the owner would have to regenerate the baseline, and the checker's run gate would be judging through a
changed program. Also rejected: one trace over the whole of `lab_test` (only `autorun.sh` changes, but about 80 s
of events for 12 rows, most of it unused).

### 2.2 What switches tracing on
A new committed file `locks/ktrace` holds the rows to trace, one line: `C6 C7`. `make image` stages it as
`/data/crashlab/ktrace-rows` in the lab profile, with its blob check and hash in the manifest like `autorun.sh`.
It is not settable from the command line, so `make: make lab` stays the whole truth and the manifest shows that the
run was traced. A later card turns tracing off by changing that file in a reviewed commit. (Alternative: always
on, a constant in `lab_test`. Q3.)

### 2.3 Who starts and stops the trace: `lab_test`
`target/tests/lab_test.c` gets two small functions, called around `run_runner()` for the rows named in
`ktrace-rows`. simd, the runner, the controllers and the contract are not touched (R66); `lab_test` is the suite's
test program, which the card does not list, so this needs the lead's OK (Q2).

- **Start.** Spawn `/system/bin/tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=<row>
  -f /dev/shmem/crashlab.<row>.kev`, its output through a pipe. Wait for it to be ready, then
  `TraceEvent(_NTO_TRACE_START)`. This is the documented application-controlled flow: tracelogger sets up the
  events, `lab_test` opens and closes the window.
- **Stop.** After the runner returns: `TraceEvent(_NTO_TRACE_STOP)` (flushes every CPU's buffer), then wait up to
  10 s for tracelogger to exit by itself.
- **Record.** One line in `lab_test`'s own section:
  `KTRACE row=<row> state=<ok|...> tracelogger_exit=<n> kev_bytes=<n> kev_sha256=<hex> tracelogger_sha256=<hex>
  start_ms=<n> stop_ms=<n>`, and tracelogger's own output, each line prefixed `KTRACE-LOG <row> `. `state` is
  `ok` only when tracelogger started, exited 0 by itself and left a non-empty file within the size limit; the
  other values name what went wrong (`start_failed`, `not_ready`, `stop_timeout`, `exit_nonzero`,
  `over_capacity`, `no_file`). The file's SHA-256 is taken in the guest right after tracelogger exits.
- The row itself is judged exactly as today. A trace problem never changes a TEST line; it makes that row's
  **trace** INCONCLUSIVE for the page.

UNVERIFIED and settled by the first traced run (the capture trial, section 10): how `lab_test` can tell that
tracelogger is ready (planned: its output file exists; if `_NTO_TRACE_START` comes too early the docs say
tracelogger fails with a busy error, which shows as `exit_nonzero`), and that tracelogger exits by itself after
`_NTO_TRACE_STOP`. If the documented flow does not behave that way, I stop and report with the observed output.
The fallback I would propose then is continuous mode ended by `SIGINT`; it is not used without a ruling.

### 2.4 Filter
- Wide events (`-w`): alignment and the cross-check need the arguments only wide mode records (the event table
  cited in section 0).
- Class off: Interrupt (`-F 2`). Nothing in the page uses interrupt events.
- Classes kept, and why: Thread (the lanes), Communication (message, reply and pulse events), Kernel calls
  (`TimerSettime` for the tick identity; `MsgSendv` for the write's size and connection), Process (pid to name),
  System (the path-manager event that names `/dev/sim/log`), Control (buffer sequence numbers).
- No pid filter in the kernel: `TraceEvent`'s pid filter takes one process and the page needs two. The host keeps
  only the lines of simd and the controller.

### 2.5 Size
- Estimate: 150-250 slots of 16 bytes per tick (two message round trips of the control loop, the tick's pulse and
  timer calls, the runner's polling, the log thread's sleeps, idle threads on two CPUs), so **2-3 MB per row,
  about 5 MB for both**. This is arithmetic, not a measurement: UNVERIFIED. The measured sizes go in the report.
- Kernel ring: `-k 64` is about 1 MB per CPU, several hundred ticks of headroom if tracelogger (default priority,
  below the controller's 30 and simd's 40) is kept off the CPU.
- Limit: a `.kev` over 16 MiB is not dumped; `state=over_capacity`. That is a capacity limit and is reported as
  one, never as a malformed trace.
- Console cost: `od` prints 3 characters per byte, so about 15 MB of hex for both rows. From P12 the console
  moved about 3.7 MB within a 140 s run that also booted and ran 12 rows (I estimate 80 s of rows; not measured),
  so I expect 1-4 minutes more per lab run.
  UNVERIFIED. The lab timeout stays 1200 s; if a traced run comes near it I stop and propose a denser dump.

### 2.6 Out of the guest: dumped and hashed like the binaries (R22 style)
- `target/image/autorun.sh`, lab profile, after the plant traces: for each `/dev/shmem/crashlab.<row>.kev`,
  `=== CRASHLAB KDUMP BEGIN <row> <bytes>`, `od -An -tx1 -v`, `=== CRASHLAB KDUMP END <row>`.
- `host/serial_dump.py` learns the KDUMP section: decodes it, writes the bytes to a file, and replaces the section
  in the committed log by one line: `ktrace <row>: <bytes> B, sha256 <hex>, dump: ok`. A dump that is truncated,
  holds a non-hex token, has the wrong size, is repeated, sits inside a program's section, or names a row that
  `ktrace-rows` does not, is a problem: `dump_check_rc=3`, the run is INCONCLUSIVE (stricter than today). A KDUMP
  marker it fails to condense stays in the log, where the unchanged parser calls it a malformed marker: the run
  then fails the evidence check by itself.
- `host/qemu-run.sh` passes the output folder, copies `ktrace/<row>.kev` into the run's evidence folder and writes
  `ktrace.txt`: per row the size, the host's SHA-256 of the decoded bytes, the guest's `KTRACE` values, and
  `match=yes|no`. The raw console log stays under `build/` with its hash recorded, as today.
- **Three hashes must be equal** for a trace to be used: the guest's (taken before the dump), the host's (decoded
  from the console) and the committed file's. Plus: `tracelogger_sha256` from the guest equals the SDP's
  `tracelogger`, whose hash `make image` writes into the manifest.
- A5's text patterns skip binary files, so before a `.kev` is committed I scan it as bytes for the home folder and
  the login name (`grep -a -c`), and show the counts (expected 0: the file is made in the guest).

### 2.7 Lost events
Three independent signs, each recorded; any one makes that row's trace INCONCLUSIVE for the page, never partial:
1. `KTRACE state` is not `ok`, or tracelogger printed anything (`KTRACE-LOG` lines are shown in the report).
2. The decoded trace's `CONTROL BUFFER` sequence numbers are not consecutive per CPU. Recorded as
   `missing_buffers=<n>` (each up to 1011 slots; the exact event count cannot be known, and the report says so).
3. The aligner's own completeness rules (section 4): a missing tick, a kernel-call entry without its exit for the
   two threads, a state sequence with a hole.
The docs describe only a timestamp gap as the sign of an overrun; whether the sequence numbers also show it is
UNVERIFIED. Sign 3 does not depend on that.

## 3. Decoding (host, outside the sandbox, QNX's `traceprinter`)
New Makefile target `ktrace-decode RUN=<run id>` (needs the license, P5):
- asserts each `ktrace/<row>.kev` of that run exists, is non-empty and has the size and hash in `ktrace.txt`;
- runs `"$QNX_HOST/usr/bin/traceprinter" -f <kev> -o build/ktrace/<run>/<row>.txt` **twice**, under `timeout`,
  stdin from `/dev/null`; asserts both outputs are non-empty and identical;
- writes `build/ktrace/<run>/decode.txt`: the tool's SHA-256, the two version lines it prints, the SDP records
  already used in `env.txt`, each command line, and the SHA-256 of every input and output (home folder as `~`).

No custom binary parser: the host program reads `traceprinter`'s text only (CONTEXT section 3).

What is committed, under `docs/evidence/T-05/timeline/<run>/` (never inside the run folder, which stays as
`qemu-run.sh` wrote it): `decode.txt`, and the decoded text. If both rows' decoded text is over 25 MB together, I
commit instead the lines of the two processes plus the header and CONTROL lines, made by a stated filter, with the
full text's hash in `decode.txt` (Q4). The `.kev` files are committed in the run folder.

## 4. Alignment: kernel events onto simd's ticks, without changing simd (R66)
Host program `host/ktrace.py` (Python 3, standard library only, no simulator or checker import). Inputs: the
decoded text, the row's `simd.<row>` section, the row's `runner.<row>` SPAWN line.

1. **Which processes.** simd's pid and the controller's pid come from the runner's SPAWN line. The trace's
   `PROCCREATE_NAME` events must give those pids the names `simd` and `logblock`. Disagreement: INCONCLUSIVE.
2. **Tick identity, exact.** By P9 simd calls `TimerSettime` once in each of ticks 0 .. N-1 (N = `ticks_total`),
   with the absolute deadline of the next tick. The plant trace records `wall_ns` for every tick, and the documented
   rule gives each deadline from them: `D_0 = wall_0`; `D_(k+1) = D_k + 10 ms` if that is after `wall_k`, else
   `wall_k + 10 ms` (the rule in `docs/scenario-format.md`, "The tick timer"). So the aligner requires: simd's
   thread 1 has exactly N wide `TIMER_SETTIME` entries, and the j-th in trace order (j = 1 .. N, made during tick
   j-1) carries `itime` equal to `D_j` to the nanosecond. Two recordings made by different mechanisms (kernel call
   arguments; simd's own trace) then name every tick one by one. No clock conversion is involved.
3. **Tick boundaries.** simd's thread 1 must return from `MsgReceivev` with a pulse of one and the same code
   exactly once between each two consecutive `TimerSettime` entries, and once more after the last: N tick pulses.
   `T_k`, for k = 1 .. N, is the kernel timestamp of the k-th of them; `T_0` is the timestamp of the first
   `TimerSettime` entry (tick 0 has no pulse). A kernel event at time t belongs to tick k when
   `T_k <= t < T_(k+1)`. This is simd's own meaning of "during tick k": it handles one message at a time, so what
   it receives between two tick pulses is what it records in that tick.
4. **Complete or INCONCLUSIVE.** Every tick 0 .. N found (A2); section 2.7's signs clear; for both lane threads
   every kernel-call entry has its exit and every state event follows from the one before.
5. **Fallback, only if step 2's arguments are not in the decoded text.** Count the tick pulses (the k-th is
   tick k) and require that one constant clock offset puts every `wall_k` between its pulse receipt and its
   `TimerSettime` entry (cycles converted with the header's `TRACE_CYCLES_PER_SEC`). Which method is used is
   decided on the trace's form and recorded before any blocked interval is looked at. If neither works, I stop and
   propose the smallest simulator change (R66: one user trace event per tick); nothing in simd is edited without
   a ruling.
6. **Also reported, not required:** the same one-offset check when step 2 works (Q7), the offset found, and the
   time from pulse receipt to `TimerSettime` per tick. They are in the output as measurements, not in a PASS
   expression.

Output: `timeline/<run>/<row>.align.json` (per tick `T_k` in cycles; per lane thread its state intervals, each
with start and end as tick plus thousandths of that tick, the state, and for a send or reply block the server
pid, the connection id, the message's first words, and the path when the trace names it).

## 5. Cross-check against simd's LOG lines (R67)
Two sources, recorded by different mechanisms:
- **Kernel trace.** Every `MsgSendv` of a controller thread whose first message word is the write message type,
  sent to simd on the connection the trace ties to `/dev/sim/log` (the path-manager event followed by that
  thread's `ConnectAttach` to simd's pid). For each: the byte count (second message word), the tick in which simd
  received it (its `MsgReceivev` exit naming that sender), and the tick in which simd replied (`MsgReplyv` entry
  or the `COMM` reply event to that thread). The thread's REPLY-blocked interval lies between them.
- **simd.** The section's `LOG <tick> <bytes> <outcome> <done_tick>` lines.

Rule: both lists have the same length; in order, the byte counts are equal; the accept tick and the reply tick
each differ by at most one tick (the card's A2; the exact differences are printed, and by section 4's definition
I expect 0). Result per row, in `timeline/<run>/<row>.crosscheck.txt`: `AGREE`, `DISAGREE` (both values shown) or
`INCOMPLETE` (with the reason). If the trace has no path-manager event, the connection is the one on which every
matched write travels, and the page then says the device name comes from simd's record (honest label, R68).

A4, as mechanical checks in the same program: **C6**: no REPLY-blocked interval of the control thread on the log
connection spans more than one tick; **C7**: one such interval has accept tick <= the checker's
`first_break_tick` < reply tick. Each condition is in the PASS expression and has a test that makes it fail.

Use of the result (R67): the page draws the blocked interval only for a row that is complete and `AGREE`.
Otherwise the kernel lane shows an INCONCLUSIVE notice with the reason, and that run is not the demo. **Every
traced run made in this card is listed in the report with its outcome.** The demo run is the first one that is
COMPLETE, passes the evidence check, has both traces complete and both cross-checks `AGREE`: chosen by that rule,
stated here in advance, not by how it looks.

The verdicts: `python3 -I checker/check.py matrix <run folder> --rows C6,C7 --out
docs/evidence/T-05/verdicts/<run>/`, after showing that the checker's files, `thresholds.json`, the rules document,
`a6_check.py` and `evidence.py` at HEAD equal the tag (`git diff --quiet checker-v1 HEAD -- <those paths>`). The
card expects C7 FAIL and C6 PASS. A live run can differ; whatever the checker says is committed as it is.

## 6. The hero page
`host/hero_page.py` writes one HTML file, `docs/evidence/T-05/hero/hero.html`, from: the run folder (plant trace,
LOG lines, manifest, env), the checker's `C6.json` and `C7.json`, and the two `align.json` and `crosscheck.txt`
files. Inline CSS, inline script, inline SVG; the data embedded as JSON with sorted keys and integers only. No
network request, no external font or library, no clock, no absolute path, no random number: the same inputs give
the same bytes (A3: twice, and from a second clone).

### 6.1 Layout (one 16:9 stage, top to bottom)
1. **Title line.** "Crash-test of `logblock` (a deliberate mutation): a person steps out while the log device is
   slow", and the row switch **[ C7: slow log ] [ C6: normal log ] [ both ]**.
2. **The aisle** (about 35% of the height), from the plant trace: the aisle to scale, the robot (0.6 m), the
   person from the tick they appear, the red stopping line, the contact mark. Beside it a **close-up of the last
   2.5 m** at 4x, because the distances that matter are small (0.09 m in the recorded run, P11) and vanish at
   aisle scale. A readout: tick, speed, distance to the person, distance in hand.
   The red line is placed from the checker's K2 numbers, not recomputed: for a FAIL, person minus
   (`first_break_gap_um` + `first_break_shortfall_um`); for a PASS, the front at `smallest_slack_tick` plus
   `smallest_slack_um`. Label: "Stopping line: past this point a robot at `<v>` m/s can no longer stop in time
   (the checker's rule K2)", with `<v>` the plant speed at that tick (2.00 m/s in the recorded run). It is the
   line for that one speed and says so (Q9).
3. **The verdict** (about 20%): the word FAIL or PASS, large, with a shape as well as a colour; under it the
   checker's sentences for K1 and K2 exactly as its JSON gives them, and the evidence chain as six short lines.
   Nothing here is computed by the page.
4. **The kernel timeline** (about 35%), two lanes on one tick axis: "Controller: control thread" and
   "Simulator (simd): dispatch thread". States drawn as bars: running, ready, waiting for its next period,
   **blocked: waiting for a reply from simd, on `/dev/sim/log`**. Two zooms share the axis: an overview strip of
   all 700 ticks, and a 40-tick window around the scrub position where single loop turns are visible. Under the
   lanes, the LOG facts as simd recorded them ("53 bytes accepted at tick 506, replied at tick 514") and the
   cross-check result ("kernel trace and simd's record agree").
5. **The scrub bar**: one slider over ticks 0 .. 700, play and pause, and **"Jump to the moment it failed"**, which
   lands on the checker's K2 `first_break_tick`. One state drives all three bands. At that tick the blocked
   interval is highlighted in the lane and the matching LOG fact beneath it.
6. **Footer** (R68): "plant trace recorded by simd", "verdict by the checker, checker-v1", "kernel events recorded
   by QNX tracelogger, decoded by QNX traceprinter", each with its file hash; "in emulation, under these
   assumptions" and the checker's own assumption list; "`logblock` is a deliberate mutation"; "a simplified
   one-dimensional software-in-the-loop test plant".

"Both" shows C7 and C6 as two half-height columns with the same scrub position; the default is one row at full
size with the switch, which reads better on video.

### 6.2 Readable at video resolution
- Designed on a 1920x1080 stage that scales as a whole; no scrolling for the main view.
- Type: no text under 22 px on that stage (15 px when a 1080p capture is shown at 720p); verdict word 64 px or
  more; labels of at most about ten words.
- Lines and bars at least 3 px; the blocked interval is a filled bar with a text label inside, never colour alone.
- One fixed dark theme; every text and background pair has a contrast ratio of 7:1 or more.
- Nothing is shown only on hover. The page state is in the URL fragment (`#row=C7&tick=510`) and on keys (space,
  arrows, `F` for the jump, `6`/`7`), so a take can start from an exact state.
- These are guards, not intentions: a test reads the generated file's style constants and fails on a font size
  under the minimum or a contrast under 7:1.

### 6.3 Words
Only PASS, FAIL and INCONCLUSIVE as verdict words; no claim word from CONTEXT section 4; no vendor name other
than QNX and QEMU as tool names. A test scans the generated file for the banned list. Host details in the
assumption list are a question (Q10).

## 7. System Profiler (owner step)
`docs/evidence/T-05/system-profiler.md`: copy the committed C7 `.kev` out of the repo, open it in Momentics IDE
8.0.3's QNX System Profiler perspective, find the controller's process by the pid on the page, go to the tick the
page names (as a time offset from the trace start, which the document gives), and compare the control thread's
REPLY-blocked interval with the page's. It records the IDE version, the `.kev` hash, and the result either way:
a screenshot, or "could not open" with the IDE's message. The screenshot is the owner's commit; the note asks for
a crop that shows no home folder or login name, since A5 cannot read images (Q12).

## 8. Tests (host, in `make host-test`)
- `serial_dump.py`: a good KDUMP; truncated; a non-hex token; wrong size; repeated; inside a program section; a
  row not in `ktrace-rows`; a listed row with no dump. Each asserts its own message. Existing dump tests unchanged.
- `qemu-run.sh` with the fake QEMU: `ktrace.txt` written; guest and host hash differ -> `match=no`; run status.
- The unchanged evidence check accepts a made-up traced lab run (the new section names and line words do not
  disturb it), and still refuses the old cases.
- `a5-check.sh`: a `.kev` in a run's `ktrace/` folder passes; a `.kev` anywhere else still fails (Q4).
- `ktrace.py` on the recorded traces and on edited copies: a tick's `TimerSettime` removed; a deadline changed by
  1 ns; a tick pulse removed; the block moved by two ticks; a LOG line's tick changed; a byte count changed; a
  buffer sequence number skipped; an entry without exit; the wrong pid's name. Each asserts its own message, and
  each A2/A4 condition is shown failing once (T-01 M5 lesson). "Reset" style checks start from a non-zero value.
- `hero_page.py`: byte-identical twice; no timestamp, no absolute path; only the three verdict words; the banned
  list; the sentences equal the checker's JSON; the jump lands on `first_break_tick`; a `DISAGREE` input gives the
  INCONCLUSIVE notice and no blocked bar; the type and contrast guards.
- The test count is compared with the runner's total; no existing test is weakened or removed.
- No checker mutant or drop sweep is repeated: the checker is not changed.

## 9. Files
| File | Change | Guarded by the baseline? |
|---|---|---|
| `target/tests/lab_test.c` | trace start/stop around the named rows; `KTRACE` lines | no |
| `target/image/autorun.sh` | lab profile: KDUMP of each `.kev` | no |
| `Makefile` | stage `locks/ktrace`; record the SDP tracelogger's hash; `ktrace-decode` | no |
| `host/qemu-run.sh` | pass and copy the `.kev` files; `ktrace.txt` | no |
| `host/serial_dump.py` | the KDUMP section | no |
| `host/a5-check.sh` | allow `.kev` only in a run's `ktrace/` folder | no |
| `locks/ktrace` | new: `C6 C7` | no |
| `host/ktrace.py`, `host/hero_page.py` | new | no |
| `tests/host/test_*.py` | new tests; fixtures cut from the recorded traces | no |
| `docs/trace-format.md` | a short "Kernel trace" section: the `KTRACE` lines, the KDUMP, `ktrace.txt` | no |
| simd, runner, controllers, contract, fixtures, `checker/`, `thresholds.json`, `a6_check.py`, `evidence.py`, `src_stamp.py`, `baseline_gate.py`, `sim_replay.c`, `tests/baseline/`, CLAUDE.md, `.claude/` | **none** | - |

## 10. Sequence, commits and stops
Each commit after `make host-test`; nothing pushed; files added by explicit path.
1. This plan. **Stop for the lead** (and for the card commit, Q1).
2. Capture change: the first seven files of section 9 (`lab_test.c` down to `locks/ktrace`), their tests, the
   trace-format section; `docs/evidence/T-05/review.md` and the full diff against `22b655b` of the Makefile,
   `host/`, `target/image/`, `locks/` and `lab_test.c` (R1, R26). Compile check of `lab_test.c` with
   `ntox86_64-gcc` in the sandbox. **Stop for the lead.**
3. After the OK: U1, the traced lab run (the capture trial). Then in the sandbox: the evidence check, the three
   hashes, sizes, the byte scan. **Stop and report, changing nothing,** if the run is not COMPLETE, the evidence
   check does not pass, any TEST is not PASS (a timing-only FAIL stays a FAIL; no re-run without a ruling), a
   `KTRACE state` is not `ok`, a hash differs, or a size limit is hit. Otherwise U2 (decode) and commit the run,
   `ktrace.txt`, the `.kev` files and the timeline inputs.
4. `ktrace.py` with its tests on those traces; alignment and cross-check outputs; the checker's reports for C6 and
   C7. If a cross-check says `DISAGREE` or a trace is INCONCLUSIVE: committed as it is, **stop for the lead**.
5. `hero_page.py`, its tests, the page; generated twice and from a second clone (`git clone` under `build/`, made
   in the sandbox), inputs asserted non-empty before each comparison.
6. U3 (`make sim`); the baseline gate from outside on the owner's baseline `52c59b5` (WORKFLOW's command);
   `system-profiler.md`; **stop for the owner's** System Profiler step.
7. `acceptance-checks.sh` (plain shell, no sandbox-only variable, checks the runs it names, counts from listings),
   its output, `report.md` (WORKFLOW template). **Stop for the lead.**
A resume note in `~/crashlab-resume.md` at every stop.

## 11. Exact unsandboxed commands
One approved prompt each. Before each: `df -h --output=avail . | tail -1; free -g | sed -n 2p` (sandbox). Each
runs in the background under `timeout`; its console file is copied into the evidence folder with the home folder
as `~`.

| # | Command | Expected |
|---|---|---|
| U1 | `timeout --kill-after=30 1500 make lab > build/console/t05-lab-1.txt 2>&1` | COMPLETE; TESTS total=12 pass=12; `KTRACE row=C6 state=ok`, `row=C7 state=ok`; two `ktrace ... dump: ok` lines; evidence check PASS |
| U2 | `timeout --kill-after=30 600 make ktrace-decode RUN=<the run id U1 printed> > build/console/t05-decode-1.txt 2>&1` | two decoded files, each identical on the second pass; `decode.txt` |
| U3 | `timeout --kill-after=30 1500 make sim > build/console/t05-sim-1.txt 2>&1` | COMPLETE; 21/21 PASS; evidence check PASS |

A repeat of U1 (after a stop and a ruling) gets the next number in its console file name and its own line in the
report. Owner only: the System Profiler step; `make a5-check` outside the sandbox; the baseline gate at close.
Not planned: `make features`, `boot-test`, `secpol`, `trace`, and the second-clone binary comparison (Q11).

## 12. Questions for the lead
- **Q1 Card.** Not committed; `locks/card` says T-04a; `~/CONTEXT.md` is newer than the repo's. I planned against
  `~/T-05.md` (hash above). Please have the owner commit the card, the lock and the context change. Until the lock
  says T-05, no run can be made for this card.
- **Q2 The traced run is a normal `make lab` run, and `lab_test.c` changes** (section 2.1, 2.3). It keeps every
  guarded file and the gate untouched. The other route is a new suite plus a baseline regeneration by the owner.
  I recommend the first. OK to change `lab_test.c`?
- **Q3 The switch.** `locks/ktrace` (recommended: recorded in the manifest, reversible in one reviewed line) or
  always on?
- **Q4 Committing trace files.** A5 forbids tracked `.kev` files today (P7). Proposed: allow them only at
  `docs/evidence/T-*/runs/*/ktrace/*.kev`, with tests both ways. Expected about 5 MB per traced lab run
  (UNVERIFIED), in every lab run while `locks/ktrace` names rows; `docs/evidence` is 23 MB today. And the decoded
  text: commit it whole up to 25 MB for both rows, else the two processes' lines with the full text's hash? Or
  never whole?
- **Q5 Start and stop** by `TraceEvent` from `lab_test` with tracelogger in daemon mode (section 2.3), and the
  first lab run as a capture trial with the stop rules of section 10. OK? If tracelogger does not exit by itself
  after the stop, may I propose the `SIGINT` variant in the same terminal?
- **Q6 Filter and limits.** Wide events, every class but Interrupt, 16 MiB per row. OK?
- **Q7 Alignment.** Primary: the `TimerSettime` deadline of every tick equals the one recomputed from simd's
  `wall_ns` (exact). Fallback: pulse count plus the one-offset check. Should the one-offset check also be required
  when the primary works, or stay a reported measurement (my proposal)?
- **Q8 Cross-check tolerance.** The card says within one tick. I expect exactly 0 by construction and will print
  each difference. Keep the card's "at most 1", or require 0?
- **Q9 The red line.** Fixed at the cruise-speed stopping point from the checker's numbers, labelled as such, with
  a close-up (recommended); or a line that moves with the current speed?
- **Q10 Host details on screen.** The checker's assumption list names the host OS and kernel, and CONTEXT's own
  rule wants no distro branding on screen. Proposed: the footer shows "in emulation (QEMU 8.2.2, TCG), under the
  assumptions listed below" and the full list sits in a section that is closed by default. OK, or drop the host
  line from the page and point to the checker's report?
- **Q11 Regression runs.** Only `make lab` (the traced run) and `make sim`, as A5 says, though every profile's
  image changes with `lab_test` (P13). Do you also want features, boot-test, secpol, trace, or the second-clone
  binary comparison?
- **Q12 System Profiler screenshot.** Owner's file and commit; `system-profiler.md` will ask for a crop without
  home folder or login. Anything else you want recorded?
- **Q13 Docs access.** For this plan I fetched eight pages of `www.qnx.com/developers/docs/8.0/` under the card's
  allowance, before the card was committed: the six listed in section 0, plus the SAT guide's contents page
  (`com.qnx.doc.sat/topic/about.html`) and the event table's cover page (`kercall_table.html`), which only gave
  links. Nothing else was fetched. Please confirm.
- **Q14 Demo-run rule** (section 5): the first run that is complete and agrees, every run listed. OK?
- **Q15 Lab mutants.** I plan no new lab mutant run (the capture path is tested on the host with edited console
  logs). Do you want one, for example "trace window opened after the runner returns"?

## 13. What this plan does not cover
- Whether an AI agent produces this hazard (T-04b). Anything about a real robot.
- Timing outside emulation: every tick and timestamp is in QEMU TCG, under the listed assumptions. Tracing adds
  load; whether it changes a row's outcome is seen in the traced run and reported, not assumed.
- F4, isolation of the controller from `/dev/shmem` (T-03b): until then the three-hash check shows a changed
  trace file, it does not prevent one.
- The report card, README, codelab and video.
- Mistakes so far: none known in what has been done (reading and this plan). One note: the first
  `make host-test` outlived the tool's 120 s foreground limit and finished in the background; its result is the
  one quoted at the top.
