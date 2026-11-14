# T-05 stop after the R72 change (the lead reviews the diff; U1 is not re-run before the OK)

Builder: Fable 5.2 / high. Base of this change: `38786f6` (capture trial 1 and `stop-u1.md`). R72 is recorded
verbatim in `plan.md`. Nothing has run on the target since trial 1. Not pushed.

## The diff
`r72-lab_test-lab_ktrace.diff`: `git diff 38786f6 -- target/tests/lab_test.c target/include/lab_ktrace.h`, taken
from the tree that the commit carrying this note holds; 160 lines (`wc -l`), SHA-256
`0bc9b51b18ba9a15b90297e785ceb71c696213350640bacab18bbd83cb326e2a` (`sha256sum`). `git diff --numstat`:
`target/include/lab_ktrace.h` +12/-5, `target/tests/lab_test.c` +36/-16.

What it does (ruling R72, option A with `SIGTERM`):
1. After `TraceEvent(_NTO_TRACE_STOP)`, `lab_test` sends tracelogger **one** `SIGTERM` by its pid and waits up to
   5 s. `state=ok` needs: the stop returned 0, the signal was sent, tracelogger then ended within the wait without
   being killed, and its exit status is 0.
2. New fact `signalled` and new state `stop_signal_failed` (the `kill()` call failed). A tracelogger that is ended
   by the signal itself reads 143 and is `exit_nonzero`. One still running after the 5 s is ended with `SIGKILL`
   (never a second `SIGTERM`), reads 137 and is `stop_timeout`.
3. `ok` no longer claims anything about completeness: the comments and `docs/trace-format.md` say that only the
   host's checks decide it (R72's list), and that a cut-off trace is INCONCLUSIVE, never used in part.

## Points for the lead
1. **A 500 ms pause between the stop and the signal (`KT_FLUSH_MS`) is mine; R72 does not name it.** In trial 1 the
   `SIGTERM` came more than 10 s after the stop. Sent at once, it could reach tracelogger before it has written
   what the stop flushed; whether its `SIGTERM` handling writes that out is UNVERIFIED. The pause costs 1 s per lab
   run and is one constant. If the lead strikes it, I set it to 0 and the host's completeness checks alone say
   what a trace is worth.
2. **The wait is now measured on the clock** (`kt_reap`). Trial 1's "10 s" wait was counted in 5 ms sleeps and took
   12 s in emulation; "up to 5 s" now means 5 s of `CLOCK_MONOTONIC`. A source condition guards it.
3. **The `KTRACE` line's fields are unchanged**; `stop_ms` now runs from the stop to tracelogger's end, the pause
   included. `host/serial_dump.py`, `host/qemu-run.sh`, `target/image/autorun.sh`, the Makefile, `host/a5-check.sh`
   and `locks/` are unchanged since `38786f6` (`git diff --stat 38786f6 --` over them is empty), and so is every
   file the baseline guards.
4. Also changed, outside the two files: `docs/trace-format.md` (step 3, the states, the note on completeness),
   `tests/host/lab_ktrace_host.c` (the new fact), `tests/host/test_lab_ktrace.py`.

## Red, then green
`r72_redgreen.py 38786f6`, output `r72-redgreen.txt` (`r72 red/green: ALL PASS`, 7 CHECK PASS lines). The red side
was first run alone, before the change was written: `r72-red.txt`.
- **Red**, built from git objects of `38786f6` in a temporary folder: the old state rule on trial 1's capture (not
  ended within the wait; exit status 0 after `lab_test`'s `SIGTERM`) says `stop_timeout`; and the R72 source
  conditions name 4 things missing in the old `lab_test.c`.
- **Green**, built fresh from the working tree: the same capture, recorded the R72 way, is `ok`; without the
  signal `stop_signal_failed`, still running after the wait `stop_timeout`, ended by the signal itself
  `exit_nonzero`; the source conditions find nothing in the new `lab_test.c`.
- Before the change the updated test module could not build at all against the old header (no `signalled` fact),
  which is why the red side uses the old harness from git.

## Checks
- `compile-check-r72.txt` (`docs/evidence/T-05/compile-check.sh`, sandbox, `ntox86_64-gcc -Werror`):
  `compile check: PASS`, 63 OK lines (`grep -c '^OK'`); `lab_test.c` sha256 `4e1cd187...79e0e6`.
- `make host-test`: `host-test: PASS (772 tests, 0 skipped)` (771 before; `test_lab_ktrace` 14 -> 15: the R72
  test; the state, constants and source-condition tests were updated for the new fact, with the reason in the
  file).

## UNVERIFIED until the next target run
- That tracelogger exits with status 0 when the `SIGTERM` comes 0.5 s after the stop (trial 1: 10 s after).
- That the file it then leaves is complete (the host's checks, commit 4).
- The dump time of two 5.4 MB traces.

## Next, only after the lead's OK on this diff
U1 again, as trial 2: `timeout --kill-after=30 1500 make lab > build/console/t05-lab-2.txt 2>&1` (outside the
sandbox), with `review.md`'s stop rules, plus R72's: I measure the run's duration, and if it takes more than 900 s
of its 1200 s QEMU timeout I stop and propose a denser dump format. If it is clean: U2, then commits 4 and 5 as
R71 says.

## Mistakes this round
- `r72_redgreen.py`'s first run read its arguments one position off and failed before doing anything; fixed, and
  the committed `r72-red.txt` is the run after the fix.
- None known beyond that in what has been tested.
