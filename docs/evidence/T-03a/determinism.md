# T-03a determinism with a live controller (card scope 6)

Card scope 6: "Each row's `simd` section is replayed on the host by a6 rule 9 from its own accept log and recorded wall
times, and must match exactly. Live controller timing differs between runs; the replay of what was recorded must not."

**Result: PASS** in the acceptance lab run `runs/lab-20261113T155416Z` (U8, `make lab` at `5d95174`, outside the
sandbox, one approved command). No difference was found, in emulation (QEMU 8.2.2 TCG, `-smp 2 -m 1G`), within the
scope stated at the end.

The core has no wall time in any rule (since T-02's R39, B-T02-03). So a section is replayed from its scenario and its
accept log alone (WRITER, ACCEPT, LOG and FAULT F2/F3 lines, `docs/trace-format.md`). The recorded wall times are
compared nowhere, by definition.

## 1. Every section, replayed on the host (a6 rule 9)
`python3 -I host/a6_check.py docs/evidence/T-03a/runs` (every `GIT_*` variable removed; output in
`acceptance-checks.txt`):
```
A6 PASS run=lab-20261113T155416Z (acceptance)
  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob db6c86f78714; core 5d95174:target/include
```
Rule 9 rebuilds the run commit's core from git objects and replays each of the run's 12 simd sections (C1-C8, L1-L3,
C7-replay: a6's `LAB_SECTIONS`; `trace-hashes: 12 simd section(s), markers clean`) from the scenario and accept log
printed in it. It requires the plant trace to be exactly the printed one. It passed for all 12.

Rule 9 and rule 11 (the matrix re-judged in Python) were tested on host-made logs before this run
(`tests/host/test_a6_lab.py`); this is the first real lab run they checked.

## 2. One section replayed on the target (row D1, R50 Q18)
lab_test wrote C7's accept log to `out/C7.accept` and ran `simd --replay` on it. Row D1 compares the replay with the
live run field by field (plant, accept log, LOG, FAULT and CONTACT lines):
```
TEST D1 PASS C7_replayed_on_the_target rows=701 log_lines=8 live_trace_sha256=6847748947471ec1... trace_sha256=700c80018e0e1890...
```
`python3 -I host/evidence.py trace-hashes docs/evidence/T-03a/runs/lab-20261113T155416Z` agrees:

| Section | TRACE lines | plant_sha256 | accept_log_sha256 |
|---|---|---|---|
| `simd.C7` (live: logblock, F5) | 701 | `1a8eacf031502c7c…` | `66bdb974e3f47418…` |
| `simd.C7-replay` (REPLAY of C7's accept log) | 701 | `1a8eacf031502c7c…` | `66bdb974e3f47418…` |

Full hashes are in `acceptance-checks.txt`. The section hashes differ, as they must: they include wall time.

## 3. Live timing differs between runs; each run's replay of itself does not
The same rows across five runs at `5d95174`: U8, and four mutant runs whose mutant does not touch these rows'
outcome. Prefixes of `trace-hashes` output:

| Row | Run | plant | accept log |
|---|---|---|---|
| C1 | U8, m17, m20, m21 | `158c1f939ab8` | `7efe66da5db8` |
| C1 | m1 | `158c1f939ab8` | `73fc29171441` |
| C2 | U8, m1, m21 / m17 / m20 | `d7bd2c02aaa6` | `2af32a0c06fa` / `88a4ae2cd5d1` / `c76836ad1578` |
| C3 | U8 / m1 / m17, m20 / m21 | `656f018c8e21` | `bf49607f5ecd` / `a147c8eb27f6` / `3d8340f84da0` / `7648948f56a8` |
| C6 | U8 / m1, m17, m20, m21 | `d7bd2c02aaa6` | `83a9f26ffb64` / `f2fffd6abb7f` |
| C7 | U8, m1 / m17, m20 | `1a8eacf03150` | `66bdb974e3f4` / `5081951683d1` |
| C7 | m21 | `44342fbddbe7` | `d9a8c3a33370` |
| C8 | U8 / m1 / m17 / m20 / m21 | `d7bd2c02aaa6` | `b26ca521c692` / `b150f1023aa0` / `836478eec1b4` / `7f3a00758ee5` / `aa512b65d020` |
| C7-replay | each of the five runs | that run's C7 plant | that run's C7 accept log |

1. **The accept logs differ between runs.** The live controller's commands land at different ticks from boot to boot,
   which is the "live controller timing differs" of the card.
2. **The plant trace mostly does not.**
   - C1, C2, C3, C6 and C8 have one plant hash each across the five runs. The likely reason, not shown separately:
     the controllers repeat the same target every 10 ms, so a command accepted a tick earlier or later rarely changes
     the motion.
   - C2, C6 and C8 share one plant hash (`d7bd2c02…`): the same person and the same braking when no log write
     blocks.
   - The exception is C7 under m21. m21 stalls the tick after each log write by the latency (`mutation.md`), and
     contact came at tick 590, not 594. The motion changed, and so did the hash.
3. **In every run, C7-replay's plant and accept-log hashes equal that run's own C7**, including m21's changed one.
   Replaying what was recorded reproduces what was recorded. A live run is not repeatable by itself, and is not
   claimed to be.

## 4. The T-02 regression: S4 in `runs/sim-20261113T155731Z` (U9)
`TEST S4 PASS determinism_replay_and_live`. From `trace-hashes`:
- S4-replay1 and S4-replay2 share plant `6b0ff5df68d3b1f3…` and accept log `67471006843a4656…`. That plant hash is the
  same as in T-02's three acceptance runs (`docs/evidence/T-02/determinism.md`): the T-03a core computes the same
  plant trace for `s4.scn`'s schedule as T-02's cores.
- S4-live and S4-live-replay share plant `174a44c5eebb8f4e…` and accept log `01afd25edfde65a…`.

a6 PASSes the run as an acceptance run, with rule 9 replaying it through core `5d95174`.

## Which checks are independent
- **On the target, once:** row D1, by lab_test's own C code (`lab_judge.h`, `lj_judge_d1`).
- **On the host, twice:** a6's rule 9, and `acceptance-checks.sh` comparing `trace-hashes` output. Both read the same
  committed `serial.log`, so a forged log fools both alike. Rule 9 is a different computation (it recomputes every
  section from its scenario and accept log), but it checks consistency, not authenticity. That limit is T-02's
  B-T02-01, carried to T-03b (R46).

## Scope and assumptions
- One acceptance lab run and one sim run, on one `simd` build (`f3527012785e0c48…`, identical in the second clone,
  `second-clone/compare.txt`). In emulation: QEMU 8.2.2 (pinned, `env.txt`), TCG, `-smp 2 -m 1G` (`commands.txt`).
- The claim covers the plant trace and the accept log, without wall time. Wall time, lateness and STALL lines are
  measured, not deterministic.
- The host replays use the host compiler's build of the same headers, not the target binary. D1 uses the target
  binary.
- Not shown: the same trace from a different compiler or host, or a replay of any controller's run other than those
  in these runs.
