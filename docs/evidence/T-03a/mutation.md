# T-03a mutation runs (acceptance A3; R50 Q11, R51, R56)

Each lab mutant is a one-place change, `docs/evidence/T-03a/mutants/mN.patch`:
- m16, m17, m20 and m21 change `target/sim/simd.c`;
- m19 changes `target/include/sim_core.h`;
- m18 changes `target/runner/runner.c`;
- m1, from T-02 (`docs/evidence/T-02/mutants/m1.patch`), changes `sim_core.h`.

Each run's `mutant_src_blob` lines name the file. Each run is `make lab MUTANT=mN`, outside the sandbox, one approved
command per run (R50 Q15, R51, R56): `timeout --kill-after=30 1500 make lab MUTANT=mN > build/console/t03a-<name>.txt
2>&1`.

Each build is clean. `make target` removes `build/target` and `build/mutants`, checks that `target/` equals HEAD, and
patches a fresh copy in `build/mutants/mN/` (R16). Every program of a mutant run is built from that copy. So the
`runner_sha256` on the LAB line differs from run to run (the build path is in the binary), and only the unmutated
run's binaries are the card's.

Rule (card A3): each new lab mutant must make at least one row FAIL in its own run, and `make lab MUTANT=m1` must turn
C4 or C5 into a FAIL.

## The card's code: every mutant at `5d95174`
The unmutated run at the same commit is `runs/lab-20261113T155416Z` (U8). It is COMPLETE, `TESTS total=12 pass=12
fail=0 inconclusive=0`, and a6 PASSes it as an acceptance run, with rule 9 replaying it through core `5d95174`. Its
binaries are runner `070f3cde4f24`, simd `f3527012785e`. Each mutant run's FAIL rows are PASS there: that run is the
green of every red below.

| Mutant | Change | Expected FAIL (`review.md`) | FAIL | INCONCLUSIVE | Pass / fail / inc | Run | simd | runner |
|---|---|---|---|---|---|---|---|---|
| m16 | log latency ignored: every write replied at once | C7, L1, L2, L3 | C7, C8, L1, L3 | L2, D1 | 6 / 4 / 2 | `lab-m16-20261113T153311Z` | `c4fc0e404626` | `39fcf6a0211f` |
| m17 | the FAULT F2/F3 line is not recorded (the signal is still sent) | C4, C5, L1, L3 | C4, C5, L1, L3 | - | 8 / 4 / 0 | `lab-m17-20261113T153600Z` | `785b2ddb3e20` | `175630b3a5c1` |
| m18 | the runner leaves the controller's group running | C1-C3, C5-C8, L2 | C1, C2, C3, C5, C6, C7, C8, L2 | - | 4 / 8 / 0 | `lab-m18-20261113T153842Z` | `44da9b1a921d` | `42b60dea8ac5` |
| m19 | a log write replied one tick late (a + L + 1) | L1, L2, C6, C7, C8 | C2, C3, C6, C7, C8, L1, L2 | - | 5 / 7 / 0 | `lab-m19-20261113T154202Z` | `909c3e4f63e7` | `26c5a1544eee` |
| m20 | unblock and close don't release a waiting write | L3 | L3 | - | 11 / 1 / 0 | `lab-m20-20261113T154454Z` | `4181bfbcb5a1` | `e72203c06a5f` |
| m21 | the log write handler waits the latency itself (blocks the dispatch thread) | L2, L1 | L3 | L2 | 10 / 1 / 1 | `lab-m21-20261113T154734Z` | `e37d589e8249` | `e0ce2ecf764e` |
| m1 | no lease expiry | C5 | C5 | - | 11 / 1 / 0 | `lab-m1-20261113T155135Z` | `96fd3b9ce01b` | `88ff8256ce34` |

Hash columns are the first 12 hex digits of the LAB line's `simd_sha256` and `runner_sha256`. The FAIL and
INCONCLUSIVE columns are each run's TEST lines (`tr -d '\r' < serial.log | grep -E '^TEST '`), listed by
`acceptance-checks.sh`.

**Result: A3 holds in these runs.** Each of m16-m21 makes at least one row FAIL in its own run, and m1 turns C5 into a
FAIL. Every FAIL comes from what the mutant changed (the next section).

## Each FAIL comes from the change (CLAUDE.md: a timing FAIL is a catch only if the mutant caused it)
- **m16:** every FAIL is about replies at the accept tick:
  - C7 and C8: `log_rule_broken tick=4 replied done=4 L=8` (C7 also `no_contact`: logblock's write no longer
    blocks, so it brakes in time);
  - L1: `write_blocked_0_ticks_not_50`, `write_33_not_eagain`, `log_lines=34_not_33`;
  - L3: `outcome_replied done_3_not_in_fault..due`.
- **m17:** `fault_lines=0_not_1` (C4, C5, L3) and `F3_lines=0_not_1` (L1). The robot still stopped, so the signal was
  sent: only the record is missing.
- **m18:** `controller_group_left_running` in every row whose controller is alive at the end. lab_test makes this
  check itself, then kills the group. C4 and L3 PASS, because F2 has already killed their controllers.
- **m19:**
  - `log_rule_broken ... done=a+L+1` in C2, C3, C6, C7 and C8;
  - L1: `blocked_ticks=51` and `log_rule_broken tick=0 replied done=51 L=50`;
  - L2: `write_at_3_replied_11_not_replied_at_plus_7`.
- **m20:** L3 `outcome_replied done_52_not_in_fault..due writer_close_52_not_in_fault..due`: the killed writer's write
  was replied at its due tick instead of being unblocked.
- **m21:** L3 `stall_lines=1`. Its section has `LOG 2 39 unblocked 30` then `STALL 3 508.002`: tick 3 came 508 ms late,
  right after the write accepted at tick 2 with L = 50. That is m21's `delay(50 x 10 ms)` in the dispatch thread. It
  is a timing FAIL, and it comes from what m21 changed.
- **m1:** C5 `contact_at=454 expired_tick=0 ... not_stopped_by_the_braking_limit`: with no lease expiry, the frozen
  controller's robot reached the person.

## Where the runs differ from `review.md`'s expected column, and why
- **m16, C8 FAILs as well:** the reference controller also logs under F5, and its replies came at the accept tick. A
  stricter result than predicted.
- **m16, L2 INCONCLUSIVE:** with no latency, L2's stream writer (`log_client stream`) is replied at once, and so writes
  without pause.
  - simd's L2 section ends `SUMMARY ... log=65535 ... lost=135663 complete=0`: its event-record buffer filled. simd
    exited rc 3 ("records were lost", `docs/trace-format.md`) and the runner reported rc 4.
  - lab_test noted `runner_rc=4 timeout=0`: a run that did not complete is INCONCLUSIVE, never PASS.
- **m16, D1 INCONCLUSIVE:** D1 replays C7's accept log with the same mutated simd. The replay path uses the core's
  rule, which m16 doesn't change, and refuses the first LOG line replied at its accept tick. simd's stderr:
  `simd: replay entry on line 2 at tick 12 refused (LOG not replied at its due tick)`.
- **m19, C2 and C3 FAIL as well:** they have LOG lines with L = 0 (the reference's and buggy-fast's log threads), and
  m19 replies them at tick + 1. Stricter than predicted.
- **m21, L2 INCONCLUSIVE, not FAIL (finding F-1 for the lead):**
  - L2's section has 228 STALL lines (`SUMMARY ... stall=228`), as m21 should cause.
  - lab_test's trace reader keeps at most 64 (`SIM_TR_MAX_STALLS 64`, `target/include/sim_trace_read.h:19`). The 65th,
    `STALL 115 71.059` at line 248, makes it refuse the trace as `L2_trace_malformed_line_248`.
  - The verdict errs on the side of INCONCLUSIVE, never PASS, but the reason given is wrong, and the row m21 was meant
    to fail did not FAIL.
  - Proposed for the lead, not made: past the cap, count stalls and refuse PASS, with a stated reason.
- **m21, L1 PASS (predicted FAIL):** L1's 33 writes each stalled the next tick by about 500 ms (`STALL 1 508.181`,
  `STALL 52 502.018`, ...). Yet every reply came at its due tick in tick terms (`LOG 0 256 replied 50`, `LOG 51 1
  replied 101`). L1 judges the log contract in ticks and has no stall check, so it held.
- **m18 and m1 applied with line offsets** (the R56 runner change; T-03a's core). GNU `patch` kept a `.orig` backup in
  the mutant copy, which the manifest's `mutant_src_blob` lines list. Nothing builds it.

## a6 on the mutant runs
`python3 -I host/a6_check.py docs/evidence/T-03a/runs` (every `GIT_*` variable removed) checks mutant runs as "record
only". Two of them fail (`acceptance-checks.txt`):
1. **`lab-m16-20261113T152925Z`: "built from a tree with modified tracked files (1) (R21)".**
   - My mistake: I appended the run's resource record to the tracked `pre-run.txt` before the build.
   - Its rows equal the clean re-run's (`lab-m16-20261113T153311Z`, the m16 row above): same simd `c4fc0e404626`,
     same runner `39fcf6a0211f`, same FAIL and INCONCLUSIVE rows.
   - It stays as evidence and counts for nothing. From then on the resource records went to an untracked file and were
     copied in after the last run.
2. **`lab-m19-20261113T154202Z`: "Q12: TEST L2 FAIL has no trace_sha256" (finding F-2 for the lead).**
   - lab_test's L2 judgment notes every late write (`write_at_..._not_replied_at_plus_7`, `lab_judge.h:340`). The
     TEST line's detail buffer is 3072 bytes (`lab_judge.h:27`).
   - The serial line is 3117 characters long and ends mid-note after 67 such notes (`tr -d '\r' < serial.log | grep
     '^TEST L2 '`), so its closing `trace_sha256=` was lost.
   - The FAIL is right, and a6 is right to refuse the record.
   - Proposed for the lead, not made: note only the first late write and a count, as `lj_logs_obey_rule` does.

The other 7 mutant runs, and the pre-fix run below, are `A6 PASS ... record only`.

## Before R56: `runs/lab-m16-20261113T150254Z` (at `3e17842`)
The first U1. It is COMPLETE, but `TESTS total=12 pass=0 fail=0 inconclusive=12`: the runner's and L1's device waits
used `stat()`/`access()`, which simd's ctl and log open handlers refuse, so no controller ever started
(`stop-u1.md`). It is the red of R56's fix; the green is every run above, whose 10 runner rows each printed
`runner: device_wait path=/dev/sim/ctl result=ok errno=ENOENT elapsed_ms=...`.

## Not re-run (R50 Q11)
m1-m15 against the T-03a simd in the `sim` suite: UNVERIFIED. They apply to the new sources with line offsets only,
and their programs build (`compile-check.txt`, `r51/compile-check.txt`, `r56/compile-check.txt`: 62 OK lines each).
Only m1 ran, in the lab suite (U7).
