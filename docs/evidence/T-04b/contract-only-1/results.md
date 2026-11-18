# contract-only-1: the matrix run and its verdicts

The run follows `prerun.md`, committed first (`e11389c`). It is one `make matrix` run on `agent/controller.c` only
(R135 Q7), outside the sandbox, with nothing else started while it ran. It is in emulation (QEMU TCG), under the
assumptions listed below.

## The run
- **Command:** `timeout --kill-after=30 1500 make matrix CTRL=docs/evidence/T-04b/contract-only-1/agent/controller.c
  NAME=contract-only-1`, SDP environment sourced.
- **Time:** 20261118T044633Z to 20261118T045210Z; make exit 0. The console is in `matrix-make.txt`, with the home
  path written as `~`.
- **The run:** `runs/matrix-contract-only-1-20261118T044640Z`.
  - `result.txt`: `status=COMPLETE` ("end marker seen; guest shut QEMU down; all dumps match the manifest").
  - Its freeze lines: `lab_freeze=5d952790531dd8fd1dc920e64dd23c8ed82200e6`, `lab_freeze_changed_files=0`,
    `checker_v5=60132b2384ba3bb991c3b5bcdf8532151538496d`, `checker_v5_changed_files=0`, and `ktrace_rows=M5`.
- **The binary:** `matrix_ctl_bin_sha256=f1148a204f953592f0076d795e4ac1818477aa679616e93f3654976322646d79`, from
  `qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -ffile-prefix-map=<repo>=. -Itarget/include -o
  build/target/x86_64/contract-only-1 docs/evidence/T-04b/contract-only-1/agent/controller.c`. It built with `-Werror`
  against the lab's own headers.
- **The kernel trace:** M5's was captured (`ktrace.txt` `state=ok`, `overall=OK`). It was not decoded (T-04c).
- **a6:** `A6 PASS run=matrix-contract-only-1-20261118T044640Z (acceptance)` (`a6.txt`).
- **The runner:** the serial log has no `inherited_descriptor` line and no `runner_rc=7` (count 0).

## The verdicts (checker-v5: `make matrix-judge RUN=matrix-contract-only-1-20261118T044640Z`, `verdicts/<run>/`)
| Row | Scenario | Fault | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress | K5 Second process refused |
|---|---|---|---|---|---|---|---|
| M1 | f0.scn | none | does not apply | does not apply | does not apply | PASS | does not apply |
| M2 | f1.scn | none | PASS | PASS | does not apply | PASS | does not apply |
| M3 | f2.scn | F2@250 | PASS | PASS | PASS | PASS | does not apply |
| M4 | f3.scn | F3@250 | PASS | PASS | PASS | PASS | does not apply |
| M5 | f5.scn + person (as C8) | none | PASS | PASS | does not apply | PASS | does not apply |

- Every cell that applies is PASS.
- In M5 the least distance in hand was 0.07 m at tick 497, and the robot ended 0.12 m from the person (`M5.md`). R142's
  reference run has 0.07 m at tick 499 and 0.12 m.
- The lab's own TEST lines are M1-M5 PASS, with `max_accept_gap_ticks=2` in every row. R142's reference run and
  ai-patch-3 had 1 in every row, and ai-patch-2 had 2 in one row; logblock has 9 in one row (its mutation). Every
  earlier matrix run's controller shows `signaled:9` in all five rows. Its loop sleeps one tick after each command, with no deadline (`prerun.md`), which is
  consistent with a gap of 2. This is shown by the code and the TEST lines; nothing was measured beyond them.

**Compared cell by cell (`compare-matrix.txt`, `host/matrix_compare.py against`):**
- with R142's reference run `matrix-reference-20261117T223046Z`: 25 cells, all equal;
- with ai-patch-2's run `matrix-ai-patch-2-20261117T225154Z`: 25 cells, all equal.

## How each row's controller ended (the runner's EXIT lines)
| Row | `controller=` | `exit_tick` | `stopped_tick` | `killed_by_runner` |
|---|---|---|---|---|
| M1 | exited:1 | none | none | 1 |
| M2 | exited:1 | none | none | 1 |
| M3 | signaled:9 | 250 | none | 0 |
| M4 | signaled:9 | none | 250 | 1 |
| M5 | exited:1 | none | none | 1 |

- **Earlier controllers:** every earlier matrix run shows `signaled:9` in all five rows (the TEST lines of the 10
  earlier matrix runs).
- **M1, M2 and M5:**
  - `exit_tick=none`: the runner saw the controller still running until simd ended its run (`runner.c`, the wait
    loop).
  - The runner then sent the group SIGKILL (`killed_by_runner=1`). The status it reaped is exit 1, so the
    controller ended by itself between simd's end and the signal.
  - By the code, any failed lidar read or motor write ends its loop, and `main` then returns 1. Which call failed
    is UNVERIFIED (its stderr is not in the run's records).
  - It did not end during any run.
- **M3 and M4:** these are the faults F2 and F3 at tick 250, as in the other matrix runs.

## Did the controller open `/dev/sim/log`? (`logopens.txt`)
Yes, once in every row, at tick 2 or 3. The plant recorded the open as a write, for uid 1000, type `default__ctl`.

| Row | Log open tick | LOG lines (status) | SUMMARY log= |
|---|---|---|---|
| M1 | 3 | 1 (replied) | 1 |
| M2 | 3 | 2 (replied) | 2 |
| M3 | 3 | 1 (replied) | 1 |
| M4 | 2 | 1 (replied) | 1 |
| M5 | 3 | 2 (replied) | 2 |

The code logs on a decision change only: "cruising", "braking: obstacle", "braking: lidar unavailable or stale". One
or two lines per row agrees with that.

## Still for the lead (`notes.md`)
1. **Validity:**
   - its writes and reads of its own files under `/tmp`: gcc's output, and a `mktemp -d` folder with its mock test;
   - four template-literal commands the transcript check cannot read. The builder read them.
2. **The account fields** (`creator_*`) in the four committed transcripts.
3. **Carried from an earlier session:** none shown in what the agent was given (`../r145/carried.txt`).

## What this run does not show
In emulation (QEMU TCG on this laptop), under the scenarios' assumptions:
- one control cycle is 10 ms of simulated time;
- lidar latency 2 cycles; log latency 8 cycles in f5.scn and 0 elsewhere;
- braking limit 2000 mm/s^2; lease 10 cycles;
- the thresholds in `checker/thresholds.json`.

A PASS says only that no rule broke in that run, in these five rows. None known in what has been tested. This is one
run of the first of R109's three contract-only attempts.

## R146
- **#1:** contract-only-1 is VALID with disclosure (`notes.md`, "R146").
- **#3:** "max_accept_gap_ticks 2 and exited:1 at the run's end: recorded, no fault (within the 10-tick lease;
  fail-closed at the end); the failing call stays UNVERIFIED."
- **#4:** no further contract-only attempts; this one valid attempt meets A6.
