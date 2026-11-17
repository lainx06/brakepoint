# T-04b: stop after R141's build and tests, before any QNX run (R141: "Stop after the build and tests with owner-baseline.md ready")

No QNX run, no QEMU, no push, no tag. Attempt ai-patch-2's hand-back is not committed: R141 #4 places it after the
owner's tag and the new LAB_FREEZE.

## What was built (`d5aceed`), and what each item rests on
- **R141 #1, the fix.**
  - **`target/tests/lab_test.c`:** `run_runner()` opens `runner.<label>.trace` with `O_CLOEXEC`, and the fork child
    closes the original after a checked `dup2`.
  - **Defence in depth, `target/include/lab_fd.h`:** just before the controller's spawn, `runner.c` marks every open
    descriptor above 2 close-on-exec and reads each back.
    - **The calls, from QNX 8.0's local pages:** `ConnectServerInfo()`, which "scans for the next higher connection",
      with pid 0 for the current process; `fcntl()` `F_GETFD`/`F_SETFD`/`FD_CLOEXEC`; and `posix_spawn()`, where the
      file actions run first and `FD_CLOEXEC` descriptors are closed after them.
    - **The runner's positive control:** its own `cout_fd`, `ctl_fd` and `motor_fd` must be among those found.
    - **On any failure:** rc 7, no SPAWN line, and lab_test notes `runner_rc=7 inherited_descriptor`
      (`lj_runner_rc_reason`).
- **R141 #2, the guard.**
  - **The probe:** `boundary_probe.c` reports every descriptor >= 3 open at its start (`fd_open`, `fd_scan`). Its scan
    is its own code, written apart from the runner's.
  - **The judges:** `lab_judge.h` (`lj_i1_fds`, called by `lj_judge_i1`) and a6 judge the report the same way. An
    `fd_open` line makes I1 FAIL.
  - **Which runs:** a6 requires the report in every I1 run except the 15 committed before R141 (`PRE_R141_I1_RUNS`).
- **R141 #3, checker-v5's code.**
  - **The checker is unchanged:** `git diff checker-v4 -- checker/` is empty.
  - **The freeze check:** `host/freeze_check.py` checks the newest checker tag and names its lines after it. A later
    freeze goes in `lab-freeze-2.txt`, so the committed `lab-freeze.txt` is not rewritten.
  - **The matrix manifests:** a6 wants `checker_v5` lines in every matrix run but the four checker-v4 ones
    (`MATRIX_V4_RUNS`).
  - **The documents:** `docs/isolation.md`, `docs/trace-format.md` and `docs/checker-rules.md` were updated with the
    code.
- **R141 #5, the review.** `r141/fd-review.md`, from `r141/fd-writes.txt`, found none in what was read: no program
  read writes through a descriptor it did not open, other than its stdout and stderr. ai-patch-1's M1-M4 stay
  UNVERIFIED until the re-run.
- **R141 #6, the devb-eide count.** The correction is recorded, and the policy question is now `open-items.md` OI-2.

## The tests (all from the commands in their records)
- **The suite:** host-test 1185 and tools 29 OK, hero-test 56 PASS (`make host-test`, `make hero-test`), before each
  commit. The 22 new tests include the host chain, `tests/host/test_t04b_r141.py` (below).
- **The host chain:** lab_test.c's real `run_runner()` (cut from the file's text), then a stand-in runner with the real
  `lab_fd.h` sweep and runner.c's three file actions, then the real probe's `probe_fds()`, then `lj_i1_fds`.
  - **Red, F-3 reproduced:** the F-3 commit's lab_test.c (`0d9df1c`) with the sweep off makes I1
    `FAIL inherited_descriptor fd=3`.
  - **Green:** R141's lab_test.c alone, the sweep alone, and both give PASS.
- **`redgreen.py r141fix d5aceed`** (`r141/redgreen-r141fix.txt`): every CHECK passed, green 94 of 94, red exactly the
  10 named. Among them, with lab_test.c and runner.c from `0d9df1c`, the new probe reports `fd_open rc=3`.
- **`redgreen.py r141guard d5aceed`** (`r141/redgreen-r141guard.txt`): every CHECK passed, green 181 of 181, red
  exactly the 27 named. Among them:
  - the old `lab_judge.h` gives `PASS ... probes=11` on a report with an inherited descriptor;
  - the old a6 refuses the report's actions;
  - the old freeze check knows neither `lab-freeze-2.txt` nor checker-v5.
- **a6 on the committed evidence:** a6 at `0d9df1c` and at `d5aceed` print byte-identical output for all eight
  committed runs folders.
- **The QNX build:** `make target`, a clean rebuild with qcc outside the sandbox and no QEMU, exit 0 with no warning.
  `boundary_probe` and `runner` import `ConnectServerInfo` and `fcntl`, not `sysconf`, so the QNX branches were built.
- **checker-v5's baseline:**
  - **The proposal, `proposed-baseline-v5.json`:** 18 620 bytes, `f794a3d2…`. Its 55 cells equal checker-v4's
    baseline, and it differs only in the hashes of the three guarded files R141 changed.
  - **The rehearsal, `gate-trial-v5.sh be963b0`** (`rehearsal-v5.txt`), run in a clone under /tmp that was removed:
    every CHECK passed. The checker-v4 baseline's gate fails at that commit, as it must, and the owner's steps 1-3 give
    `SAME`, the scratch commit, and a gate PASS. That gate holds 32/32, 8/8, 55/55 three times, and 25/25 for each of
    the four matrix records, ai-patch-1's included.

## For the lead: readings and additions to check
1. **R141 #2's mutant ("drops the O_CLOEXEC and must make I1 FAIL").**
   - **Why it can't be one change:** R141 ruled three layers. Dropping lab_test's `O_CLOEXEC` alone leaves its close
     after `dup2`, so nothing leaks and I1 PASSes. Dropping the close alone leaves the `O_CLOEXEC`, and I1 PASSes.
   - **What makes I1 FAIL:** a mutant that drops both of lab_test's layers, while the runner's sweep is off. With the
     sweep on, I1 PASSes, which is the defence in depth working.
   - **The sweep's own mutants:**
     - dropping its `F_SETFD` is caught by its read-back, which refuses with rc 7, INCONCLUSIVE;
     - dropping the read-back too lets the leak through, and I1 FAILs;
     - a blind scan misses the runner's own descriptor and refuses with rc 7.
   - **Where it is shown:** all of these are host runs, in `test_t04b_r141.py`, `Chain`. A QNX mutant run was not made
     (R141: no QNX run before the tag).
2. **Two checks added beyond the ruling, both stricter, with tests.**
   - **The probe's `fd_scan_check`:** after its scan, the probe duplicates its stdout to a descriptor >= 3, scans
     again, and must find it. If it doesn't, I1 is INCONCLUSIVE. A blind scan would otherwise report "no leak" and
     PASS: on the host, a probe mutant with a blind scan and a real leak gives INCONCLUSIVE, not PASS.
   - **The runner's positive control:** its own three descriptors must be among those found.
3. **Two exemption lists in a6.**
   - **`PRE_R141_I1_RUNS` (15) and `MATRIX_V4_RUNS` (4).** The test checks each list against the committed run folders,
     and that every other committed run carries the new form.
   - **Why lists:** a run cannot show by itself that it was made after R141.
4. **lab_test's other children (O-1 to O-3 in `r141/fd-review.md`).** simd in L1 and D1, log_client in L1, and
   tracelogger inherit descriptors in F-3's pattern. None is a controller under test, and none was changed. Whether to
   close them too is the lead's call.
5. **Probe report capacity.** The report now has 11 lines, plus one per inherited descriptor; lab_test holds 16. The
   `fd_open` lines come first, so a leak of more than 5 descriptors still FAILs, with an over-capacity note beside it.
6. **The harness change.** `redgreen.py`'s green check now counts a class whose `setUpClass` errors on the old code as
   present when its tests ran on green. The earlier milestones (r134, matrix, split) were not re-run with it. Their
   test ids are exact, so the change does not touch them, but that is UNVERIFIED by a run.
7. **UNVERIFIED until the lab run after the tag.** The QNX side of both scans (`ConnectServerInfo`); the runner's rc 7
   path on the target; the I1 row's new lines in a real run. In emulation, `make lab`'s I1 must show `fd_scan rc=0`
   and `fd_scan_check rc=3` (or another descriptor >= 3).

## Next
- **The owner:** `owner-baseline-v5.md` steps 1-4, in a plain shell. That makes the baseline commit and the
  `checker-v5` tag; nothing is pushed.
- **Then the builder, R141 #4:**
  - LAB_FREEZE 2 in `lab-freeze-2.txt`;
  - then, each once, with a pre-run record and the PC idle: `make lab`, `make sim`, the three calibration matrices,
    ai-patch-1 again, and ai-patch-2. ai-patch-2's hand-back is committed as produced first, with the owner's daemon
    note in its `notes.md`.
  - Every verdict is compared with its earlier run, and any difference is a finding.
