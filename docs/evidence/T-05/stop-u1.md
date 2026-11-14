# T-05 stop after U1, the capture trial (R70 Q5, R71)

Builder: Fable 5.2 / high. HEAD at the run: `8cd5b7a`. **Stopped by the stop rule "a `KTRACE state` is not `ok`":
tracelogger did not end by itself after the trace was stopped.** Nothing was changed after the run; U2 was not
run; no code is built for a variant before the lead rules. Not pushed.

## What ran
`timeout --kill-after=30 1500 make lab > build/console/t05-lab-1.txt 2>&1` (outside the sandbox, one approved
command; exit 0). Before it (`pre-run.txt`): 932G disk free, 17 GB memory available. Run folder:
`docs/evidence/T-05/runs/lab-20261114T041215Z` (12 files by `ls | wc -l`; the console output is
`make-output.txt`, home folder as `~`).

## What the run shows
| Fact | Value | Command |
|---|---|---|
| Run | COMPLETE; stopped by the guest; `dump_check_rc=0` | `cat result.txt` |
| Evidence check | `PASS run=lab-20261114T041215Z (0 problem(s))`; `A6 PASS run=lab-20261114T041215Z (acceptance)` with its rule 9 line (core `8cd5b7a`) | `python3 -I host/evidence.py check-run <run>`; `python3 -I host/a6_check.py docs/evidence/T-05/runs --only <run>` (GIT_* removed) |
| Rows | `TESTS total=12 pass=12 fail=0 inconclusive=0` | `grep '^TESTS ' serial.log` |
| Build | `git_commit=8cd5b7a...`, `git_modified_tracked_files=0`, `src_blob_mismatches=0`, `stage_blob_mismatches=0`; `ktrace_rows=C6 C7`; `stage_blob ... locks/ktrace stage/ktrace-rows ok` | `grep` on `deploy-manifest.txt` |
| tracelogger identity | guest `ed4d46d1...1083e4` = the SDP's (`tracelogger_match=yes`, both rows) | `ktrace.txt` |
| Start | the output file was there and `_NTO_TRACE_START` returned 0 at the first try: `start_ms=229` (C6), `228` (C7), `start_errno=0` | the two `KTRACE` lines of `serial.log` |
| Stop | `_NTO_TRACE_STOP` returned 0 (`stop_errno=0`) | same |
| **End** | **tracelogger was still running when the wait ran out** (`state=stop_timeout`, `stop_ms=12000` and `12003`). `lab_test` then ended it by its pid with `SIGTERM`, and it exited with status 0 (`tracelogger_exit=0`), not by the signal (that would read 143) | same |
| tracelogger's output | none (`logger_lines=0`, both rows) | same |
| Trace files | C6: 5 483 367 bytes, sha256 `1f4efd9b...017b03`; C7: 5 385 095 bytes, sha256 `c2c2b74f...e59c0d`; hashed in the guest, then **removed** (state not `ok`), so not dumped | same; `ktrace.txt`: `match=no usable=no`, `overall=OK` |
| Trace part of the run | no `.kev`, no `ktrace/` folder; `ktrace.txt` has no problem line | `ls`; `cat ktrace.txt` |
| Duration | 157 s from `date_utc` to the mtime of `result.txt` (T-03a's lab run: 140 s), with about 24 s of waiting for tracelogger in it | `env.txt`; `stat result.txt` |

`stop_ms` reads 12 s for a 10 s wait because the wait is counted in 5 ms sleeps, which run long in emulation. It is
a measurement in emulation, under the run's `env.txt` (QEMU 8.2.2, TCG, this host); no result depends on it.

Rows C6 and C7 with tracing on, in this one run: C6 `LOG 498 53 replied 498`, no contact; C7 `LOG 507 53 replied
515`, `CONTACT 595` (T-03a's recorded run: 506/514 and 594). The frozen checker on this run
(`python3 -I checker/check.py matrix <run> --rows C6,C7`, output not committed): C6 PASS on K1, K2, K4; C7 FAIL on
K1 and K2, PASS on K4; K3 does not apply. This run is **not** a demo candidate: it has no kernel trace.

## What this settles and what it does not
- Settled for these two captures: the readiness test (the file exists), the start, the stop, tracelogger's
  identity, and that tracelogger prints nothing in this mode.
- Settled: in daemon mode with `-c`, tracelogger does **not** end by itself after `_NTO_TRACE_STOP` within 10 s.
  The documentation says logging continues "until `_NTO_TRACE_STOP`, the duration expires, or tracelogger is
  terminated"; the run shows that the stop ends the logging, not the program.
- Observed twice: after the stop, `SIGTERM` makes it exit with status 0 within 2 s.
- **UNVERIFIED:** that the file it leaves after `SIGTERM` is complete. Both files existed and were hashed, but by
  the rule they were removed, so nothing was decoded. Whether `SIGINT` behaves the same is also UNVERIFIED (the
  documentation names `SIGINT` for ring mode only).
- The size estimate was wrong: 5.4 MB per row, not 2-3 MB (plan section 2.5 called it arithmetic). Still under the
  16 MiB limit. Two rows are about 10.9 MB, so about 32.6 MB of hex on the console.
- Dump time is still UNVERIFIED. Bounds from earlier runs: a boot-test run with 1 045 472 bytes of dumps took 61 s
  in all, and the trace run with 1 223 304 bytes took 67 s. If the 6 s between them is the extra 177 832 bytes plus
  `fc_trace`'s own work, the two traces add about 5-6 minutes to a lab run; if the whole 61 s were dump time (it
  is not), about 11 minutes. Both are under the 1200 s QEMU timeout.

## Proposal (nothing is built before the lead rules)
**A (recommended): end tracelogger by signal after the stop, and require a clean exit.**
After `TraceEvent(_NTO_TRACE_STOP)` returns 0, `lab_test` sends tracelogger one `SIGTERM` (by its pid) and waits up
to 5 s. The capture is `ok` only if tracelogger then exits by itself with status 0; anything else keeps today's
states (`stop_timeout` if it has to be killed, `exit_nonzero`). The 10 s wait goes. Changes: `lab_ktrace.h` (the
state rule gains "ended after our one signal, status 0"; the test shows each step failing once), `lab_test.c`
(`kt_end`), the trace-format section, the source-guard test. No evidence-chain script changes.
Whether the file is complete is then decided on the host, as planned: buffer sequence numbers and the aligner's
own rules (every tick found, every kernel-call entry with its exit). A trace cut short by the signal fails them
and is INCONCLUSIVE, never partial.
- Why `SIGTERM` and not `SIGINT`: `SIGTERM` is the one this run observed (exit status 0, twice). R70 named the
  `SIGINT` variant; I can build that instead, but its behaviour here is not yet seen. The lead's choice.

**B: a bounded duration** (`-s <seconds>` or `-n <buffers>` instead of `-c`), so tracelogger ends by itself. Not
recommended: the bound either cuts a slow row's trace or adds a wait to every row, and when the count starts in
daemon mode is not documented.

**C: no daemon mode** (tracelogger traces from its own start until signalled). Not recommended: it gives up the
exact window and what has just been settled.

Two smaller questions with A:
1. The traces are 5.4 MB each. Keep `od` (3 characters per byte) and measure the dump in the next run (my
   proposal), or change the dump now? If the next run comes near the 1200 s timeout I stop and propose a denser
   dump.
2. This run folder is committed as evidence of the trial and will be listed in the report with its outcome
   (R70 Q14). It is a valid lab acceptance run (evidence check PASS) without a kernel trace.

## Mistakes
- My size estimate (2-3 MB per row) was low by about a factor of two.
- The plan's primary flow assumed tracelogger ends by itself after the stop; it was marked UNVERIFIED and the
  trial was there to find out. None known beyond these in what has been tested.
