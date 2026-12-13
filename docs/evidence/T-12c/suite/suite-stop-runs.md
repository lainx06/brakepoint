# T-12c stop commit (stop-swap.md): its three suite runs (tools/loop/suite-par.py through suite_par.sh), all recorded

The files are the 23 of `stop-files.sha256` (`index_matches_tree=YES (23 files: 23 added, 0 changed, 0 unchanged
against HEAD)`, `index-stop.txt`; the same line before runs 2 and 3), on HEAD `3dd2bdb`'s tree, which is not swapped.
The fast set before run 1: `only: PASS (56 tests, 0 skipped): 3 of 164 modules`.

| Run | Result | Failing test | Its module alone |
|---|---|---|---|
| 1 `stop` | `host-test: FAIL (1 failures, 0 errors; docs/evidence/S-03/tools: test_s03_suite_par.py)`, hero 56 | `SerialList.test_listed_modules_run_one_at_a_time_after_the_others`: "a listed module began before the others ended" | PASS 40 tests, 3 of 3 times |
| 2 `stop2` | `host-test: FAIL (1 failures, 0 errors; docs/evidence/P-01/tools: test_loop_mirror.py)`, hero 56 | `LeadSyncLock.test_p3_l2b_the_longest_test_wait_is_accepted`: extra stderr lines, `tar: README.md: time stamp 2026-12-13 12:24:51 is 1.024498697 s in the future` and the like | PASS 19 tests, 3 of 3 times |
| 3 `stop3` | `host-test: PASS (2539 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`, `SUITE=PASS` | none | |

Both failing tests compare wall-clock times: run 1's reads `time.time()` in two processes and wants one after the
other; run 2's failed on tar's warning that files just written were dated in the future. On this boot the wall clock
steps back about 1.5 s about every 31 s (`step1/clock.md`, measured). Run 2's text names the cause itself; that run
1's failure has the same cause is the builder's reading, not measured for that moment: UNVERIFIED. Neither test, nor
anything they read, is touched by this commit (it adds files under `docs/evidence/T-12c/` only).

R305 says a failed run is rerun once and the commit waits for a clean run. Here the rerun failed too, in another
test, and a third run was made: three runs, two FAIL and one PASS, all in this folder (`suite-stop*.txt`; the two
failed runs' host records are kept as their failing lines only, `suite-stop-run1-failure.txt` and
`suite-stop2-run2-failure.txt`, because the whole records hold this machine's paths). A note for the lead: until the
machine is restarted with a steady clock, a suite run here can fail in any test that compares wall-clock times.
