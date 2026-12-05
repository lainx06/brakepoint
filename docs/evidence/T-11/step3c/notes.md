# T-11 step 3c: RUN's prefix field on contract-5 runs, and no record pid signalled in an overflow (NEXT 98 item 2)

Builder notes for the commit after 0aa0f3e (the owner's commit of R368). R367 rules step 3c, amended by R368. Every
result below is in a record in this folder, with the command that made it; anything not run is marked UNVERIFIED.
Host results only: nothing here ran on QNX.

## What changed
- **The overflow half (R367, Q-S3b-1; "as drafted in stop-3c/", R368).**
  `docs/evidence/T-11/stop-3c/patch_3c_overflow.py` was applied unchanged. The result is byte for byte the trial
  clone's (`cmp` of both files against build/t11/try3c's).
  - `target/include/run_launch.h`: `launch_signalled(nrestarted, overflow)` (0 in an overflow), and the overflow
    comment now says the runner signals none of the pids it kept.
  - `target/runner/runner.c` gains two lines, `nrestarted = launch_signalled(nrestarted, launch_overflow);` right
    after the overflow line, and `restarted_gone = restarted_gone && !launch_overflow;` after the confirm loop. Its
    header comment gains one sentence.
  - In an overflow the runner sends no SIGKILL and no `kill(pid, 0)` to any pid taken from a launcher record, prints
    HAM's `restarted_killed=0` and EXIT's `restarted_gone=0`, and on an F8 row `user_gone` is 0. `reap_user` and exit 9
    are unchanged.
  - `tests/host/test_t11_launch.py` and `tests/host/run_launch_host.c` are the drafts in `stop-3c/`, byte for byte
    (`cmp`).
- **The prefix half (R367 as amended by R368: option (b) of stop-3c.md).**
  - `target/include/run_faults.h`: `rf_dev_folder(path, out, outlen)`, a device path's text before its last '/'. It
    refuses (-1, nothing written) a path with no '/', an empty folder, or a buffer too small. A header bullet names
    it. The includes are unchanged (stddef.h, stdio.h, string.h; test_run_faults.py pins them).
  - `target/runner/runner.c`:
    - `char run_prefix[64] = "";` among main's declarations.
    - Right after `rf_read_f7`'s refusal, before anything starts: on a scenario with `contract_version=5`,
      `rf_dev_folder(SIM_CTL_PATH, run_prefix, sizeof run_prefix)`. A failure prints
      `runner: no folder in /dev/sim/ctl for RUN's prefix` and exits 1, as the snapshot's failure does. P1 shows it
      gives 0 for SIM_CTL_PATH.
    - The report: `printf(" args=%d", nargs);`, then ` prefix=<run_prefix>` only when it is set, then the newline.
    - A contract-4 run's RUN line is byte for byte as before.
  - `tests/host/run_prefix_host.c` and `tests/host/test_t11_run_prefix.py` (4 tests, new):
    - P1: the folder of SIM_CTL_PATH equals SIM_DEV_PREFIX (`/dev/sim`; R367's host test), and the refusals.
    - P2: test_t07b_runner_report's own harness, its functions imported and not edited. With run_prefix set on its
      plain row, the output is the record's bytes with ` prefix=/dev/sim` added at RUN's end; without it, the
      record's bytes.
    - P3: runner.c's declaration, its set line in place and its print block, each once, and `run_prefix` named 5
      times.
    - M6: P3 fails on five planted copies.
- **The record scripts:** `record.sh`, `checks.sh` and `mutants.py`, all in this folder.
- `docs/evidence/T-11/next-98.txt`: NEXT 98 verbatim (R317 item 3). Its sha256 equals the one next.sh printed,
  `3855546d…`.

## R368's lesson, applied before the change: what pins the lines step 3c changes
- **RUN** (runner.c's report):
  - R346 Q-D3, with `tests/host/test_t07b_runner_report.py` and its record `tests/host/t07b_report_base.txt`: seven
    non-F8 rows byte for byte. They keep passing, 8 of 8 in red and green, because run_prefix is empty on those rows,
    as on any contract-4 run.
  - `docs/trace-format.md:179` documents RUN's form. That is step 4's doc change.
  - `tests/host/checker_lab.py`, `test_a6_lab.py` and `test_a6_matrix.py` build RUN lines of their own and do not
    read runner.c.
  - `checker/evidence_in.py` and `host/a6_check.py` read RUN by key (stop-3.md's item 3).
- **HAM and EXIT's overflow fields:**
  - `test_t11_launch.py`'s HAM_OVER and EXIT_OVER texts are unchanged, and E2 passes.
  - test_t07b_runner_report's four F8 cases have no overflow and are unchanged.
- **The T-07b anchors on the kill and confirm loops** (`test_t07b_spawn_source.py:113-119`, its R-after-run-order
  mutant at `:226-233`) stay as they are, and the test passes 3 of 3.

## Records (this folder)
Red and green were made by `env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc
docs/evidence/T-11/step3c/record.sh NAME`, the others by the same with `docs/evidence/T-11/step3c/checks.sh NAME`.
- **`red.txt`** (HEAD 0aa0f3e, whose target/ is 3f96ce8's, with step 3c's tests in place):
  - test_t11_launch: 19 tests, failures 8. The two overflow cases signal a record pid: `['N0 65', 'N1 66', 'R 1 4000',
    'O 1', 'S 1 4000']`, and the reordered case `S 1 3064`. E2, E3 and M3 fail by their tags.
  - test_t11_run_prefix: 4 tests, failures 4. P1's driver does not build (no rf_dev_folder), P2's harness does not
    build (no run_prefix), and P3 and M6 fail.
  - Every failure message starts with its tag, 12 of 12.
  - The nine older modules pass: test_t07b_runner_report 8, test_t07b_spawn_source 3, test_runner_source 4,
    test_run_faults 9, test_t07_runner_hog 5, test_t11_reader 6, test_t11_snapshot 7, test_t11_spawn 3,
    test_ham_conf 8.
- **`green.txt`:** every module OK, exit 0 each (19, 4, 8, 3, 4, 9, 5, 6, 7, 3, 8 tests).
- **`compile-try.txt`:** ntox86_64-gcc 12.2.0, `-c` only, on ham_setup.c and runner.c (the target sources that include
  run_faults.h or run_launch.h, listed by grep in the record). Each exit=0, `overall=OK`.
- **`mutants.txt`, run 2:** `MUTANTS=PASS caught=4/4 control=ok`. The four mutants are an overflow that signals the
  set, a folder that keeps its '/', a folder that fills the buffer without its NUL, and an empty folder taken.
- **Run 1 was set aside.** Its record is build/t11/step3c-mutants-run1.txt, not committed. Run 1 counted m-s1 as caught
  through the message "E1: the driver did not build" (`-Werror=unused-parameter`: that mutant left `overflow`
  unused), so the test never reached its behaviour check. Before run 2, `mutants.py`'s catch rule was made to refuse a
  FAIL that says "did not build" (the T-04c lesson), and m-s1 was rewritten to keep the parameter used
  (`return overflow * 0 + nrestarted;`). In run 2 it is caught by behaviour (`S 1 3064`). The new refusal's branch is
  not shown failing on a build failure here (UNVERIFIED).

## UNVERIFIED
- Everything on QNX: RUN's prefix on a contract-5 row and its absence on a contract-4 row, and an overflow's records.
  The 2D block's rows (step 4, run by the owner) show the first.
- `make target` with qcc. The owner's build at step 5 is the record.
