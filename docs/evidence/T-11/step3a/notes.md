# T-11 step 3a: the launcher records' code moved into a header (NEXT 96 item 2; plan step 3a; Q-P5 "R352 E1")

Builder notes for the commit after b78a6d0 (step 2). The plan: "first a commit that moves `launch_list` and the
restarted-set loop, unchanged, into a portable header `target/include/run_launch.h` (`dirent.h` only)" and "3a the
verbatim move of `launch_list` (no behaviour change)". Host results only; nothing here ran on QNX.

## What changed
- `target/include/run_launch.h` (new): ebb52d2's `launch_list` and `launch_pid_of`, each with its comment, byte for
  byte (cut from runner.c by `build/t11/draft3/patch_3a.py`, not retyped); `launch_restarted`, main's restarted-set
  loop with its body unchanged but for `hc.launch_records`, which is the parameter `dir`, and a 4-space indent; and
  `LAUNCH_MAX` 64 under `#ifndef`. Includes: dirent.h, stdio.h, string.h, sys/types.h and run_faults.h
  (`launch_list` and `launch_pid_of` call `rf_number`), so not "dirent.h only": the moved code needs the others.
- `target/runner/runner.c`: the two functions removed, `#include "run_launch.h"` after run_faults.h, and the loop
  replaced by `nrestarted = launch_restarted(hc.launch_records, launch0, nlaunch0, launch1, nlaunch1, restarted);`.
- `tests/host/test_runner_source.py`: ALLOWED gains `run_launch.h`, with its stated reason in the comment above it
  (as T-07 and T-07b added theirs). This allows one more header in runner.c; test L2 pins that header's includes.
- Tests (new): `tests/host/test_t11_launch.py` (10 tests) and its driver `tests/host/run_launch_host.c`.
- Evidence (new): `record.sh` (step 2's form with this step's files and tests).

## Kept where they were, and why (no plan rule changed)
- `nlaunch1 = launch_list(hc.launch_records, launch1, LAUNCH_MAX);` stays in runner.c, right before the call:
  `tests/host/test_t07b_spawn_source.py`'s mutant R-after-run-order anchors on that line (and on the kill loop, which
  also stays). Moving it would have meant editing T-07b's test.
- `#define LAUNCH_MAX 64` stays in runner.c: `tests/host/test_t07b_runner_report.py` cuts it from runner.c for its
  harness. The header defines the same value under `#ifndef`, so runner.c's later `#define` is an identical
  redefinition, which C allows (C11 6.10.3p2); L1 and L3 each require one `#define LAUNCH_MAX 64` in their file.

## The tests (tests/host/test_t11_launch.py)
- L1: the header holds ebb52d2's two functions with their comments byte for byte (read from git at ebb52d2), and
  `launch_restarted`'s loop equals ebb52d2's loop with only the two stated changes; LAUNCH_MAX is 64.
- L2: the header's includes are exactly the five above.
- L3: runner.c no longer defines the functions, includes the header once, and calls `launch_restarted` once, between
  the after-run listing and `restarted_killed = nrestarted > 0;`; the loop's text is gone; LAUNCH_MAX is 64.
- L4 (six cases): the moved code on the host. The driver names its own `opendir`, `readdir` and `closedir` to the
  header by macros, so the listing's order is planted by the test (a real folder's order depends on its file system;
  step 3b's E1 needs a fixed order). One new record; none new; a record whose HAMLAUNCH pid= is another pid (the
  stderr line); a new name without a file (pid=-1 on stderr, still kept); twelve names that are not records
  (`ham_launch.1.txt`, a leading zero, ten digits, other prefixes and suffixes, `.` and `..`); 70 records listed twice
  (`N0 70`, `N1 70`, `R 0`: the count is returned whole while 64 are kept, as before).
- M1: L1's and L3's checks each fail on six planted copies (the header without `v > 1u`, the loop reading `launch0[i]`,
  LAUNCH_MAX 65; runner.c without the call, with the call before the listing, without the include), and pass on the
  files themselves.

## Records (this folder)
- `red.txt`: `env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc docs/evidence/T-11/step3a/record.sh
  red`, on b78a6d0's runner.c (the record's hash of runner.c is b78a6d0's blob; run_launch.h "missing"): the 10 new
  tests FAIL, each with its tag (L4: "the driver did not build: ... run_launch.h: No such file or directory"); the
  older runner tests OK (test_runner_source 4, test_t07b_spawn_source 3, test_t07b_runner_report 8).
- `green.txt`: the same with `green`: 10 + 4 + 3 + 8 OK, exit 0 each.
- `compile-try.txt`: ntox86_64-gcc 12.2.0, `-c` only, on runner.c (the one target source that includes the header,
  listed by grep in the record): exit=0, `overall=OK`.
- Every other test that reads runner.c ran in the suite (`suite-step3a.txt`).

## UNVERIFIED
- The runner's behaviour on QNX (the after-run cleanup of an F8 row): the owner's blocks after step 5.
- `make target` with qcc (the owner's build at step 5 is the record).
