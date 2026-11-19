## T-04d report

Three changes, then the runs that test them:
- **R165:** the run gate and the freeze check accept runs under the newest checker tag, with no edit for each new tag.
- **R166:** simd stamps kernel-trace markers into each recorded `.kev`: one per control cycle and one per fault's
  onset. QNX System Profiler showed them beside simd's and logblock's thread states.
- **R167:** each run report says, from simd's own records, which devices the controller used.

R172 moved the AI fix loop (R168-R171, scopes 3-4, A4-A5) to T-09, after the final freeze. Rulings R165-R172 and
R198-R206.

Builder: Opus 5.5. Nothing is pushed. The owner did everything outside the sandbox: the checker-v7 baseline and tag,
LAB_FREEZE 3, every QEMU run (`make lab`, `make sim`, `make matrix`), the traceprinter decodes and the System Profiler
look. The builder ran no QEMU and changed nothing under the frozen paths after LAB_FREEZE 3
(`host/freeze_check.py . T-04d` -> `lab_freeze_changed_files=0`, `checker_v7_changed_files=0`).

| Step | Exit code | Result |
|---|---|---|
| Milestone 1: R165, R166, R167 and R198's tools, with tests (`f60f2b5`) | 0 | the suites passed before each commit |
| R165 red on `88b5dc9`, green after, from clean clones (`redgreen-r165.txt`) | 0 | 35 CHECK PASS, 0 CHECK FAIL |
| R165's rule on every committed run (`recheck-r165.txt`) | 0 | 30 CHECK PASS, 0 CHECK FAIL |
| Milestone 1 mutants (`mutants-m1.txt`) and host records (`records-m1.txt`) | 0 / 0 | 30 of 30 caught; 25 CHECK PASS |
| The owner's checker-v7 step rehearsed (`rehearsal-v7.txt`) | 0 | 43 CHECK PASS; 27 earlier records equal |
| The owner: checker-v7 baseline and annotated tag (`d416d11`) | - | the gate from outside the tree: PASS |
| R199 trial `lab-20261119T153608Z` (the owner's `make lab` and decode; `trial/trial.md`) | 0 / 0 | trial, not evidence of any verdict: no dropped buffer; User class recorded; one mark per cycle; the decoder refused traceprinter's real form (the finding R206 fixed) |
| R206: the decoder fix, red on `2b8f614`, green after (`redgreen-r206.txt`); mutants (`mutants-r206.txt`) | 0 / 0 | 34 CHECK PASS; 12 of 12 caught |
| LAB_FREEZE 3 rehearsed (`freeze-rehearsal.txt`); the owner's `d869a3d` records `f7d7ff4` | 0 | 11 CHECK PASS |
| Scope 2, the owner, at `644b86e`: `make lab` | 0 | `lab-20261119T173829Z`: COMPLETE, 15/15, C6 and C7 traced |
| `make sim` | 0 | `sim-20261119T174932Z`: COMPLETE, 21/21 |
| `make matrix CTRL=target/controllers/reference.c NAME=reference` | 0 | `matrix-reference-20261119T175128Z`: COMPLETE, 5 pass, M5 traced |
| `make matrix CTRL=target/controllers/logblock.c NAME=logblock` | 0 | `matrix-logblock-20261119T175705Z`: COMPLETE, 4 pass, 1 fail (M5, as before), M5 traced |
| Three `make ktrace-decode RUN_DIR=...` (the owner) | 0 / 0 / 0 | every row decoded twice, identical |
| Scope 2's checks (`scope2/checks.txt`) | 0 | 74 CHECK PASS, 0 CHECK FAIL |
| System Profiler on lab C7 (the owner, `c20c130`; `system-profiler.md`) | - | user events 1000 and 1001 shown |
| Scope 5: the card's verdict records (`scope5/verdict-records.txt`) | 0 | 14 CHECK PASS, 0 CHECK FAIL |
| Scope 5: the three run reports (`make_reports.sh`, `reports/`) | 0 | 3 reports, replay SAME on every row |
| Scope 5: the report checks in a second clone (`scope5/report-checks.txt`) | 0 | 80 CHECK PASS, 0 CHECK FAIL |
| `acceptance-checks.sh` (`acceptance-checks.txt`) | 0 | T-04d acceptance: every CHECK passed (55 CHECK PASS lines of its own, 0 CHECK FAIL; 102 more echoed from `close_checks.py` and the report checks) |

Acceptance:

Each line is re-run by `bash docs/evidence/T-04d/acceptance-checks.sh`; its output is `acceptance-checks.txt`. Its
`close_checks.py` runs scope 2's checks again from committed files only, into a temporary folder outside the tree.
- A1 PASS:
  - R165 red then green: `redgreen-r165.txt` -> "red/green R165: every CHECK passed", exit=0, from two clean
    clones. On `88b5dc9`, 7 tests fail with R165 in their text: the old code refuses a checker-v7 record, prints
    checker-v5's lines where v7 reaches, takes a newer tag off the run's line, skips a malformed tag name, and refuses
    a checker-v4-only record. All of them pass after.
  - `recheck-r165.txt` -> every committed run is still accepted under the new rule (exit=0). `mutants-m1.txt` -> 30
    of 30 caught.
  - checker-v7: `git cat-file -t checker-v7` -> `tag`, on `d416d11` (the owner's commit). `git diff checker-v6
    checker-v7 -- checker/rules.py` is empty (K1-K5 unchanged).
  - freeze_check: `python3 -I -B host/freeze_check.py . T-04d` -> `checker_v7=d416d11...`, 0 changed files, and
    LAB_FREEZE 3, 0 changed files.
  - The gate: a copy of `d416d11:host/baseline_gate.py`, run from outside the tree with the 27 earlier records of
    `owner-baseline.md` step 3 -> exit 0, "baseline gate: PASS", 27 "N of N cells equal" lines.
- A2 PASS:
  - **The markers:** the lab and matrix runs carry them. `host/ktrace.py check` on the committed filtered texts gives
    `trace: COMPLETE`, `markers: AGREE` and `crosscheck: AGREE` for all four traced rows: lab C6 (701 cycle marks, 1
    fault mark), lab C7, reference M5 and logblock M5 (701 and 2 each). Its output files equal the committed ones byte
    for byte. Every trace was accepted, so R204's "marker check not run" was never needed.
  - **The plant traces, as R198 rules:**
    - B1: every simd section of the four runs replays SAME through its own core and through T-04c's (`1eb4440`), 70
      of 70;
    - B2: the sim rows with committed inputs equal T-04c's sim run byte for byte, and C7-replay equals C7, 7 of 7;
    - B3 (reported, decides nothing): `scope2/checks.txt` part 4.
  - **System Profiler:** the owner's result is in `system-profiler.md`, with four screenshots.
    - Momentics IDE 8.0.3.202602121122 opened the committed `C7.kev` (SHA-256 `d0e9b4ee...`, the hash
      `acceptance-checks.sh` compares), with 0 of 372 buffers dropped. 372 is the decoder's count too: buffers 1 to
      185 on one CPU and 1 to 187 on the other (`scope2/checks.txt`).
    - Its Trace Event Log shows "User Event 1000" and "User Event 1001" on "simd Thread 1": cycle 507's mark `d0 0x1fb
      d1 0x2bc`, F1's `d0 0x12c d1 0x1`, and F5's `d0 0x0 d1 0x5`, which the IDE labels "string".
    - Its timeline shows logblock's thread 1 blocked from 5.175 s to 5.254 s (79.054 ms).
- A3 PASS: `python3 -I -B docs/evidence/T-04d/scope5/report_checks.py HEAD` -> exit 0, 80 CHECK PASS (record
  `scope5/report-checks.txt`, made at `5481730`).
  - **A3 itself:** in each of the three reports, every row's device use (21 rows) equals a count taken separately from
    the run's `serial.log` with awk. report.md holds exactly one device-use line per row.
  - **Reproducible:** each report, made twice in a second clone at another path, equals the committed report.md and
    report.json byte for byte.
  - **Contents:** each report holds:
    - the V7 fields, with checker-v7;
    - the checker's sentences, unchanged;
    - every traced row's marker check (AGREE);
    - one replay command, which prints SAME;
    - no claim word.
  - **The kernel facts:** the lab report's C7 and the logblock report's M5 each carry one. It equals the cross-check's
    record of that write: cycles 507 to 515, covering K2's first break at 511.
- A4: moved to T-09 (R172). The fix package is not part of this card.
- A5: moved to T-09 (R172). There were no AI attempts in this card.
- A6 PASS: all four runs were built at `644b86e`, whose frozen paths equal LAB_FREEZE 3's (`git diff --quiet f7d7ff4
  644b86e -- <freeze_check's LAB_PATHS>`).
  - **`make lab`:** `lab-20261119T173829Z` is COMPLETE, `TESTS total=15 pass=15 fail=0 inconclusive=0`, a6 PASS
    (acceptance).
  - **`make sim`:** `sim-20261119T174932Z` is COMPLETE, `TESTS total=21 pass=21 fail=0 inconclusive=0`, a6 PASS.
  - **The matrices:** checker-v7 gives 25 of 25 cells equal to the earlier record for both: `reference` (all applying
    cells PASS) and `logblock` (M5 K1 FAIL, K2 FAIL, as before). Both runs are COMPLETE with a6 PASS.
  - **The lab's verdicts:** 55 of 55 cells equal the checker-v7 baseline and T-04c's lab record.
  - **TEST lines:** every one equals the earlier run's (lab, sim, both matrices).
  - **The suites:** `make host-test` and `make hero-test` pass with 0 skipped.
- A7 PASS: this file, per the WORKFLOW template; `acceptance-checks.sh` checks its parts.

Tests: `make host-test` 1368 passed, 0 failed, 0 skipped; its tools suites 42 and 7 passed, 0 failed, 0 skipped;
`make hero-test` 56 passed, 0 failed, 0 skipped. That is the run inside `acceptance-checks.sh` (run 2), the last
suite run before the closing commit; the two scope-5 commits before it had their own suite runs, with the same
counts.

Tool versions and exact command lines:
- **Versions:**
  - QNX SDP 8.0: installed package 8.0.0.00141, built 2023-11-27 (QNX Software Center shows 8.0.5);
  - `ntox86_64-gcc` 12.2.0 (`gcc_ntox86_64`);
  - QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), TCG, no KVM;
  - the host: Ubuntu 24.04.5 LTS (WSL2), Python 3.12.3, gcc 13.3.0, git 2.43.0;
  - traceprinter 1.02;
  - Momentics IDE 8.0.3.202602121122 (the owner's System Profiler look).
- **Tracing:** each traced row ran `tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=<row> -f
  /dev/shmem/crashlab.<row>.kev` on QNX 8.0.0 in QEMU TCG.
- **The owner's commands** (`prerun-scope2.md`), each after `. ~/qnx800/qnxsdp-env.sh`:
  - `timeout --kill-after=30 1500 make lab`;
  - `... make sim`;
  - `... make matrix CTRL=target/controllers/reference.c NAME=reference`;
  - `... make matrix CTRL=target/controllers/logblock.c NAME=logblock`;
  - `timeout --kill-after=30 900 make ktrace-decode RUN_DIR=docs/evidence/T-04d/runs/<run>`, for the lab run and both
    matrix runs.
- **The builder:** every command above, inside the sandbox, as printed in `acceptance-checks.txt` and in each record.
  The reports: `bash docs/evidence/T-04d/make_reports.sh`, which runs `python3 -I -B host/run_report.py --run
  docs/evidence/T-04d/runs/<run> --verdicts docs/evidence/T-04d/scope2/verdicts/<run> --subjects
  docs/evidence/T-04c/subjects.json --checker-tag checker-v7 --out docs/evidence/T-04d/reports/<run> --timeline
  docs/evidence/T-04d/scope2/timeline/<run>`.

Hashes:
- **Built at `644b86e`** (each run's deploy manifest lists every staged file's SHA-256):
  - simd `3fa1ffb720d42592...`, with R166's markers (the trial's simd too);
  - runner `62c1f295c28e4a49...`;
  - logblock `a8bba17f6e436d92...`;
  - reference `58a0639de058aa9f...`.
- **The traced lab C7 trace:** `C7.kev`, 5 994 119 bytes, `d0e9b4eebb7ca7078a6e02ad409890d2d20b26353bd2687e27fd8e0498c7c1d7`.
- **The four runs:** their serial.log hashes are in `acceptance-checks.txt`. Every input, binary, checker file, plant
  trace and kernel trace hash is in each `reports/<run>/report.json` and in the evidence table of its report.md.
- **checker-v7** `d416d11eb5cc2b6a2f17625928207ded5acaa909`; LAB_FREEZE 3 `f7d7ff4dcbd9d6e9c34cc50120bac5479ec6344b`.
- **This card's scripts and tools:** `acceptance-checks.txt` prints the SHA-256 of each.

Commit: the commit that adds this file, on `5481730` (not pushed).
- `acceptance-checks.txt` is the script's second run, made at `5481730` with this file, the script,
  `close_checks.py` and `scope5/report-checks.txt` in the tree uncommitted. It ends with my wrapper's
  `script exit=0` line.
- Afterwards only the acceptance row of the table and the Tests line of this file were filled in.
- Run 1 (`acceptance-checks-run1.txt`) also passed every CHECK. It was made before three changes to this file: two
  wording fixes in the A3 and opening lines, and this Commit text.

Model / effort used, and any escalation: Opus 5.5 throughout (milestone 1 at xhigh, as the card set; later steps at
the session's setting). No escalation of tool permissions; nothing ran outside the sandbox on the builder's side.

Assumptions every verdict depends on:

In emulation, under these assumptions:
- QEMU TCG on this laptop (no KVM). One control cycle is 10 ms of simulated time. Wall time is recorded and decides
  nothing.
- The fixtures and thresholds:
  - lidar latency 2 cycles;
  - log device delay 8 cycles in f5.scn, 0 elsewhere;
  - braking limit 2.00 m/s^2, reaction allowance 1 cycle, margin 20 mm;
  - motor lease 10 cycles, task speed 2.00 m/s;
  - the thresholds in `checker/thresholds.json`.
- The plant is a simplified one-dimensional software-in-the-loop model. Nothing here is about a real robot, real
  hardware or real people.
- A PASS covers the recorded run only. A kernel fact says where the control thread waited, never why a row failed.
- The marker thread is inferred: traceprinter prints no pid or tid on a user event, so a marker belongs to the last
  thread seen running on its CPU (R206). It was simd's thread 1 for every marker, and System Profiler names "simd
  Thread 1" as each marker's owner.
- Measured, not required, for R176: from a cycle's timer pulse to simd's re-arm, the medians are 22 476, 22 144,
  21 171 and 21 488 ns in the four traced rows. The traced rows before the markers gave 16 268 to 18 287 ns. That is
  one run each, in emulation; the controlled measurement is R176's.

UNVERIFIED (not run or not checked):
- **Unseen decoder forms (R206):** other event numbers' padding, user string events, and a d0 with no NUL byte. The
  decoder refuses all three, and none occurred in this card's traces.
- **How System Profiler rounds times.** Its four marker times are 0 or 1 µs below the decoder's values rounded to the
  µs: 103 ms 928 µs against 103.929 ms, 103 ms 946 µs against 103.946 ms, 3 s 104 ms 491 µs against 3104.492 ms, 3 s
  104 ms 500 µs against 3104.501 ms, and 5 s 174 ms 661 µs (in the screenshot) against 5174.662 ms.
- **What the timeline's colours mean.** The owner's text gives logblock's thread 1 as in the Reply state from 5 s
  175 ms 622 µs. The blue stretch in the timeline screenshot is read from that text, not from a legend.
- **Why live rows differ from run to run** (B3): a command lands one cycle earlier or later. R198 rules that B3
  decides nothing.
- **How the reports look in a Markdown viewer:** their text was read, not their rendering.
- **`acceptance-checks.sh` in a plain shell:** it has run here inside the sandbox only. The owner's run is the first
  step below.

Deviations from the card and open questions:
- **R172:** the card's goal (4), scopes 3-4 and A4-A5 are T-09's. The card's title still names the AI fix loop.
- **Reports for three of the card's five runs.**
  - **The sim run:** its sections are the simulator's own tests, run by sim_test with no controller. Given its 10
    sections, checker-v7 reads no controller, scenario or fault and gives all 50 cells INCONCLUSIVE
    (`scope5/verdict-records.txt`). A report of it would say nothing.
  - **The trial run:** R199 labels it "trial, not evidence of any verdict", and `trial/trial.md`, committed before
    scope 2, says this card's acceptance names its own runs, never the trial.
  - Either can be made on the lead's word.
- **What "Matches the earlier committed record" means in these reports.**
  - **The rule:** the generator (frozen at LAB_FREEZE 3) compares a run no owner baseline names with
    `docs/evidence/<run's card>/verdicts/<run>/matrix.json` (T-04c plan.md section 12, item 4), and refuses without it.
  - **Here:** that is this card's own folder. So `scope5/verdict_records.py` runs checker-v7 again on the three runs
    into `docs/evidence/T-04d/verdicts/<run>/`; all 48 files equal scope 2's byte for byte.
  - **So the reports' "yes"** shows only that two checker-v7 runs on the same run agree. The comparisons with earlier
    runs (the baseline, T-04c's records, the TEST lines) are scope 2's and `close_checks.py`'s.
  - **Open, for the lead:** the generator cannot compare a new run with the previous run of the same controller. If a
    later report should say that, the change is to `host/run_report.py`, a lab file, so it waits for the next freeze.
- **The owner's System Profiler result block** gives cycle 507's mark at "5s 174ms 663us". Its screenshot
  (`system-profiler-C7-log-5174.png`, event 106956) shows User Event 1000 `d0 0x1fb d1 0x2bc` at 5 s 174 ms 661 µs. The
  next row, TimerSettime Enter, is at 663 µs. The decoder gives 5174.662 ms. I did not edit the owner's file.
- **System Profiler's timeline opens only files inside a workspace project** ("Editor input must be a workspace file",
  the owner's note). `system-profiler.md`'s expected step 3 (File > Open File...) was not enough. This is worth
  knowing for T-06 and the README.
- **R201:** T-04c's `acceptance-checks.sh` is a record of T-04c's close and is valid only at `1eb4440`. At this
  card's commits it fails by design: R165 changed `host/a6_check.py` and `docs/checker-rules.md`, so its check "no
  checker file differs from checker-v6" gives exit 1 (`git diff --quiet checker-v6 -- checker/ docs/checker-rules.md
  host/evidence.py host/a6_check.py`). This card's acceptance is `docs/evidence/T-04d/acceptance-checks.sh`.
- **Two wordings of the frozen generator** that a later card may want changed (lab files, so at the next freeze):
  "701 cycle marks and 1 fault marks" (lab C6); and the reports' last line, "checker-v7, a separate checker, frozen
  before the fix", which T-04c wrote for the AI runs, although no fix runs in this card.
- **Still open:**
  - plan Q7: a6 imports `host/freeze_check.py` and `host/src_stamp.py`, which are not in `CHECKER_PATHS`; the owner's
    baseline guards both. It is an observation, with no change made.
  - OI-3, OI-4, OI-6: no change in this card (R202).

Mistakes this round:
- **Milestone 1** (`stop-m1.md`):
  - the plan's literal R165 rule would have refused three committed runs. An existing test caught it before any
    commit.
  - I changed simd's tick handler without first looking for its source guard. The suite caught it.
  - Three record scripts failed on their first run for my own reasons, and each run 1 is kept: a tag expected at the
    start of a failure text; a count that included a header's inline functions; two test faults (a missing `build/`
    in a fresh clone, a `None` marker result).
  - A wait matched a child's `exit=1` line, so I started a second rehearsal while the first still ran. Both passed.
  - A suite started with `&` died.
  - For `f60f2b5`, one command ran both the home-path scan and the commit.
- **R206** (`stop-r206.md`): an edit script stopped at its first replacement, having changed nothing. A mutant list
  nested triple quotes.
- **Stop 2** (`stop-s2.md`): `scope2_checks.py` run 1 took the gate's last `--previous` value with its trailing `;`,
  failing two CHECKs for the script's reason (kept as `checks-run1.txt`). `profiler_numbers.py`'s first try passed
  `tick_of`'s arguments in the wrong order; nothing was saved.
- **Scope 5:** `close_checks.py`'s trial run (73 CHECK PASS, 0 CHECK FAIL) printed its temporary folder's path in
  the command lines it echoes, as T-04c's acceptance script once did. It now prints `<mktemp -d>`. The trial's output
  is not committed, because it holds that path.

Lessons for CLAUDE.md (owner applies):
- (R201, the owner's ruling) Acceptance scripts are records of their card's close commit.
- A wait for a script's end matches the script's own last line. A line it prints for a child, such as `exit=`, is
  not its end.
- A test that writes under `build/` creates `build/` itself: a fresh clone has none.
- A parser for another tool's output is written from that tool's real output, captured in a trial before the freeze.
- A value taken from a document's shell block is matched by its own form, never by `\S+`: the block's punctuation
  comes along.
- A report line that says a run "matches its record" names the record. For a new run, that record can be the same
  checker's output for the same run, and then the line compares nothing between runs.
- Compare a typed result with its screenshot before citing either.

The owner's first step: run `bash docs/evidence/T-04d/acceptance-checks.sh` in a plain shell at the repository root.
Its last line should be `T-04d acceptance: every CHECK passed`, the line before `script exit=0` in
`acceptance-checks.txt`. Then add R201's lesson to CLAUDE.md.
