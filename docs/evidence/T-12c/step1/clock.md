# T-12c, NEXT 135: this boot's clocks (a note for the lead and the owner; found while the swap was prepared)

Scope: this machine, this WSL boot, 2026-12-13, measured in the builder's sandbox with two read-only scripts
(`docs/evidence/T-12c/clock_rtc.py`, `docs/evidence/T-12c/clock_check.py`). Nothing here judges a run; no committed
run or verdict is touched. What an unsteady host clock does to a QEMU run's records was not measured: UNVERIFIED.

## What was measured (`step1/clock.txt`, the commands and their whole output)

| Command | Result |
|---|---|
| `python3 -I -B docs/evidence/T-12c/clock_rtc.py 120` | over 115 s of the hardware clock (`/sys/class/rtc/rtc0/since_epoch`): `monotonic=120.722 monotonic_raw=114.998 realtime=114.604`, so `monotonic_over_rtc=1.0498 raw_over_rtc=1.0000 realtime_over_rtc=0.9966` |
| `python3 -I -B docs/evidence/T-12c/clock_check.py 300` | 9 `step` lines, one about every 30.7 s, each between -1.4457 s and -1.5554 s; `CLOCK seconds=300 samples=15259 steps=9 biggest_step=-1.5554 monotonic_over_raw=1.0493 CLOCK=FAIL` |
| `dmesg`, lines with "Time jumped backwards" | 5 |

In words: `CLOCK_MONOTONIC` runs about 4.9% faster than the hardware clock and than `CLOCK_MONOTONIC_RAW`; the wall
clock runs with it and is stepped back about 1.5 s about every 31 s, which keeps it near the true time. The record's
header gives the uptime (3510 s) and the clock source (`tsc`). The cause is not known: UNVERIFIED (a guess, not
measured: the host's time synchronisation correcting a wrongly calibrated guest clock).

## What it did here

- Suite run `fix` (commit `3dd2bdb`'s first run, `suite/suite-fix.txt`, `suite/suite-fix-run1-failure.txt`): 2 subtests
  of `test_sim_image` failed with "1 tracked file(s) differ from HEAD"; the module alone passed 3 of 3 and the rerun
  `fix2` passed. Those subtests rewrite a tracked file and restore it; git re-reads a file only when its size or its
  timestamps change, and a wall clock that steps back can give the restored file the old timestamp. That this is the
  cause of those two failures is the builder's reading, not measured: UNVERIFIED. Handled as R305's rule says (rerun
  once, both recorded).
- The builder guessed a time of day once instead of reading it (`apply-1.md`'s note); every time in these records is
  from `date`.

## What the fresh runs' scripts do about it (scope item 2)

`t12c-f.sh` (the owner's one command) runs `clock_check.py 40` before the build and again after the run:
`CLOCK=PASS` needs no step larger than 50 ms of (realtime - monotonic) and `monotonic_over_raw` within 1 +/- 0.002.
Before the build a FAIL means no build and no boot; after the run a FAIL makes the command's exit 1 and its console
says the run was made on a clock that was not steady at its end. This is a check added without being asked: it can
only refuse a run, never accept one (CLAUDE.md, "an unrequested change may only make checks stricter"); its selftest
judges five planted sample lists (`SELFTEST=PASS (5 of 5 as wanted)`), and `try-t12c-f.sh` part 0 ran the wrapper
with it on this machine's clock as it is now: it stopped before the build, nothing made (`step2/try-t12c-f.txt`).

## For the owner, before the fresh runs

On this boot the fresh runs' command would refuse to start. A restart of WSL (in a Windows terminal: `wsl --shutdown`,
then open Ubuntu again) is the usual way to get a newly calibrated clock; whether it cures this is UNVERIFIED. The
check, to be read before the runs are started:

    python3 -I -B docs/evidence/T-12c/clock_check.py 40      # wanted last line: ... CLOCK=PASS

## Open for the lead

Whether any committed run (block L's, block C's, the S-02 runs) was made on a boot whose clock was like this one is
not recorded anywhere the builder has read: UNVERIFIED either way. No run record holds the host's clock rates. The
fresh runs' consoles will hold the two `CLOCK` lines.
