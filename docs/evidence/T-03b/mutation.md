# T-03b mutation runs (acceptance A4)

Two kinds of mutant close A4, red first:

1. **Three new lab mutants** (`docs/evidence/T-03b/mutants/mN.patch`, N = 22, 23, 24), each a one-place change to the
   target code, run on QNX as `make lab MUTANT=mN`. These are the card's calibration set (card scope 4): each makes
   its named row FAIL, and the unmutated acceptance `lab` run is the green for all three.
2. **The Milestone-1 judge and a6 fixes**, each shown red→green by a host test in this card's commits (no QNX run
   needed: the judge and a6 are host code, host-tested). They are listed at the end for A5's cross-reference.

## The three lab mutants

Each mutant is applied by `make lab MUTANT=mN` to a copy of a clean `target/` in `build/mutants/mN/` (R16); every
program of that run is built from the copy, so its `runner_sha256`/`simd_sha256` differ from the unmutated run's. Each
run is one owner-approved command, outside the sandbox, PC left idle (R50 Q15, R51, R56):
`timeout --kill-after=30 1500 make lab MUTANT=mN > build/console/t03b-<name>.txt 2>&1`.

| Mutant | File | Change | Named FAIL (calibration) | Why it FAILs |
|---|---|---|---|---|
| m22 | `target/sim/simd.c` | the F4 policy check in `motor_open` is skipped (`if (0 && ...)`) | **C9** | the unapproved_client's write-open is no longer refused by the policy: no `DENIED result=EPERM` is recorded in either window (it reaches the single-writer rule instead), so C9's "EPERM in both windows" breaks |
| m23 | `target/runner/runner.c` | the controller is not downgraded: no `POSIX_SPAWN_SETCRED`, so it keeps root (the silent-root case) | **I1 INCONCLUSIVE** (R94 #2) | the controller's euid is 0, so lab_test and a6 refuse the row `controller_not_uid_1000` (fail-closed) before trusting it -- never PASS. Every restricted row is caught the same way; I1 is the named one |
| m24 | `target/runner/runner.c` | group-only cleanup: the user-wide reap counts but no longer kills, only the original group (killpg) was ended | **I2** | the forking_controller's child left the process group, so it survives and `reap_user` still finds it; `user_gone` is 0 and I2's "no process of the controller's user left" breaks |

Rule (card A4): each mutant must make its named row FAIL in its own run; C1-C8, L1-L3 and D1 stay as in the unmutated
run. The table's run id, `simd_sha256`, `runner_sha256`, and the FAIL/INCONCLUSIVE columns are filled from each
mutant run's `serial.log` (`tr -d '\r' < serial.log | grep -E '^TEST '`), by `acceptance-checks.sh`, after the stop.

| Mutant | Run | simd | runner | FAIL rows | INCONCLUSIVE | pass / fail / inc |
|---|---|---|---|---|---|---|
| m22 | _(after the stop)_ | - | - | - | - | - |
| m23 | _(after the stop)_ | - | - | - | - | - |
| m24 | _(after the stop)_ | - | - | - | - | - |

The unmutated acceptance run (A1) is the green: C1-C9, I1, I2, L1-L3, D1 all PASS, a6 PASS. Its id and binary hashes
are filled in here and in `report.md` when it exists.

## Milestone-1 judge and a6 fixes (host tests, red→green in this card's commits)

Each fix was written test-first; the row/test named is the one that fails if the fix is reverted (the red), and passes
with the fix (the green). These are host tests (`make host-test`), not QNX runs.

| Fix (card scope 1) | Host test that is red without it |
|---|---|
| B-T03a-01: a `lost` reply is accepted only under the stated dead-writer exception | `test_lab_judge` log-rule cases; `test_a6_lab.test_b_t03a_01_a6_lost_reply_needs_a_dead_writer` |
| B-T03a-02: a6 checks the runner section's schema, `controller_pid==controller_pgid`, `args`, and its hash | `test_a6_lab.test_b_t03a_02_*` |
| a6 refuses a repeated key=value key | `test_a6_lab` duplicate-key case |
| F-1: the trace reader counts STALL past its 64 cap and refuses PASS with a stated reason | `test_lab_judge` / trace-reader STALL-cap cases |
| F-2: L2 notes the first late write and a count (its TEST line keeps `trace_sha256`) | `test_lab_judge` L2 cases |
| F-3: the log rule applies in C1, C4 and C5 too | `test_lab_judge` C1/C4/C5 log-rule cases |

If the lead wants any of these as a QNX lab mutant too, it is a one-line revert of the fix; say so and it is added here
with its run.
