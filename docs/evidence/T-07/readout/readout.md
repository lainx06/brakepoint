# T-07 readout of the owner's block (NEXT 63 steps 1 and 2)

Builder: Opus 5.5 / xhigh, same session; compaction: none. NEXT 63 verbatim in `../next-63.txt` (sha256 `84feaaff...`,
equal to next.sh's). The owner's build and block ran at `ed099a0` (R330 listed `block-t07.sh`, `32d4f18e...`); this
session ran no build and no QEMU. No image, `.kev`, raw serial log or decoded trace is committed; their hashes and
sizes are (`readcheck.txt`), with dump-free serial excerpts (`records/<run>/serial-excerpt.txt`).

## Results (each line is a fact of these runs, never a verdict on a controller)
| Check | Result | Record |
|---|---|---|
| Read checks: the build record (`48507ce0...`, `build_t07=OK`, `trial=SAME`), the block log (summary all exit 0, `run-block: block exit=0`, run-time check PASS, 2784 execs), each boot's `run.txt` against NEXT 63's lines and its serial log's hash and size, the booted images against the build record, the three QEMU lines (only the five run-folder paths differ), the trace extraction (`extract=OK`, 4 and 3 `.kev`, each matching its KTRACE line) and decode (`same=yes` for all 7) | `readcheck=PASS (44 checks)` | `readcheck.txt` (`python3 -I -B docs/evidence/T-07/readout/readcheck.py`); my first try FAILed one check whose pattern was mine (the log says "run-time check: PASS"), kept as `readcheck-try1.txt` |
| A1 records, every simd section (5 lab_test M rows, 8 t07n rows, 4 t07t1 rows, 3 t07t2 rows) | 20 of 20 `records=PASS` | `readout.txt` |
| A4 F6 (f6a100, f6anone, f6b100, f6bnone, tf6b100) | replay `SAME` in all 5 (the host C core, `sim_host replay-new` at `38e0af8`); FAULT lines `PASS` in all 5; variant a's `rep_tick` constant (`frozen=PASS`) in both a rows; the traced F6b row: 1 REPLY interval of `reference`'s control thread on simd (simd received its send), 997.094 ms, 0 dropped buffers. The model column is `n/a(log)` in all 5: `sim_model.run` takes WRITER and ACCEPT lines only and these accept logs hold `reference`'s LOG lines, so A4's replay rests on the C core | `readout.txt` |
| A5 F7 (f7p20t2, f7p33t1, f7p33t2, f7p50t2 and the 6 traced rows) | 10 of 10 `fault=PASS hog=PASS`: the FAULT F7 line at 200 with the scenario's priority and threads; the hog's record: the asked priority, `SCHED_FIFO` on every busy thread, uid 1001, gid 1001, `type=default__hog` (`type_errno=0`), equal to the runner's `cred_uid`, `cred_gid`, `settypeid=hog`; start tick 200 (201 in tf7p33t1b), stop tick 350 with `stop_by=signal`; f7p50t2 by R329 Q-L3: `stop_by=wall`, span within 10 ms of 1 500 ms, stop tick 200 (data: the plant stood still) | `readout.txt`, `data.txt` |
| A6 F7.m2 (R326 item 6) | **`F7.m2=KEPT readable=4 withheld=0`**: the 4 traced rows at 33 with 2 threads had 0 dropped buffers, largest measure-2 lateness in the hog's window 0.367-0.750 ms, and each a READY interval of 10 ms or more of `reference`'s control thread starting in the window | `readout.txt` |
| Data, no rule: at 33 with 1 thread (2 traced rows) | readable, 0 READY intervals of 10 ms or more (0.460 and 1.350 ms largest lateness) | `readout.txt` |
| Data, no rule: f7_priority=50, 2 threads | largest lateness in the window 1 501.741 ms (E5's c1 says such rows are withheld) | `readout.txt` |
| lab_test's M1-M5 in the new form (R329 Q-L1) | all `INCONCLUSIVE ... M<n>_trace_malformed_line_3`, `TESTS total=5 pass=0 fail=0 inconclusive=5` | `data.txt` |
| Dump time and bytes per tick (A9, plan Q-P7) | 600-tick sections of 91 534-104 304 bytes (152-174 bytes per tick, all lines), printed in 312.8-450.6 ms; CYCLE lines 80.8-83.8 bytes each | `data.txt` (`DUMPTIME`) |
| Priorities (plan Q-P5) | the t07n boot's `pidin` before the rows (96 lines) | `data.txt` (`pidin`) |
| Kernel log (R305) | 493 lines, 0 fault or I/O-error lines (the block's window on the kernel clock is an estimate) | `readcheck.txt` |

## In emulation, under these assumptions (Requirement 4.A)
QEMU 8.2.2 (`/usr/bin/qemu-system-x86_64` sha256 `8a35ccba...`), TCG, two virtual CPUs (`-smp 2`), 1 GiB, no
`-icount`, no `sleep=`; the host Linux 6.18.58.1-microsoft-standard-WSL2 x86_64 on the owner's PC, Docker Desktop quit
(the owner's word), its other load UNVERIFIED; the clock is the guest's `CLOCK_MONOTONIC` (simd's CYCLE lines and the
hog's `start_ns`/`stop_ns`), with no host time per cycle; the virtual CPU speed UNVERIFIED; tick 10 ms; the gate's
measure 2 (`wall_ns - deadline_ns`) against 5,000,000 ns, exactly 5 ms within it; kernel tracing on in the t07t1 and
t07t2 rows only, with `tracelogger` started at `SCHED_RR` 34 (R329 Q-L4 (b); whether `exec` kept that priority is
UNVERIFIED, R330); the scenarios `../scn/*.scn` (contract 5 as of T-07, F6 and F7 only, R326 item 2), controller
`reference`; the hog at uid/gid 1001 under `default__hog`.

## UNVERIFIED
- Whether tracelogger ran at 34 after its `exec` (no record shows a running tracelogger's priority).
- Why tf7p33t1b's start tick is 201 (data: within one tick, A5 PASS).
- The host's other load during the block.
