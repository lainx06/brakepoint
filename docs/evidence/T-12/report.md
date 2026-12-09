## T-12 report

Card `docs/tasks/T-12.md` (checker-v8 part 1) with R384, R385, R386, R388, R389 and R390; NEXT 107-112 (copies
`docs/evidence/T-12/next-<N>.txt`). The code is checker-v8-pre, a working name: not a tag, not frozen, nothing
published (R385 item 1). It sits beside checker-v7 (`checker8/`, `docs/checker-rules-v8.md`, `host/evidence8.py`,
`host/a6_forms8.py`); no guarded or pinned file changed. Host runs only: no QNX build, no QEMU, no network.
Branch `plant-2d`; master `2ac2596`.

| Step | Commit | Exit code | Result |
|---|---|---|---|
| Plan (Q-P1..Q-P6, 19 questions) | `447c35f` | suite 0 | SUITE=PASS host 1876, hero 56; ruled R385 |
| 1 the rules document v8, thresholds | `c27dfbf` | suite 0 | A2=PASS (8 items); SUITE=PASS 1924/56 |
| 2 the readers | `aa4fba8` | suite 0 | A3 red 13 failures, 3 errors on today's readers; green 20 OK; 1944/56 |
| 3 rule 9 by form | `8c3d15d` | suite 0 | red 3 failures; green 3 OK; 1947/56; steps 2-3 ruled R386 |
| 4 the integer geometry | `f088b27` | suite 0 | MUTANTS caught=17 of 18 (1 equivalent); green 10 OK; 1957/56 |
| Stop 5 (G3-v5 lists the new files) | `74be582` | suite 0 | the step-5 suite FAIL held; ruled R388 (a) |
| 5 K1, K7, K2, K3, K4 | `1b54d8b` | suite 0 | MUTANTS caught=12 of 12; green 9 OK; 1966/56 |
| 6 the report and command | `63fc254` | suite 0 | MUTANTS caught=21 of 21; green 14 + 10 OK; 1981/56 |
| Stop 7 (A4: refused-row `applies`) | `0046ae7` | suite 0 | `DIFF=0` (1024 cells), `DIFF_V7=2082`; ruled R389 |
| R389 item 1 (refused rows as v7) | `806c565` | suite 0 | red then green; 1983/56 |
| Stop 7b (A5's plan route refused) | `5f39a2b` | suite 0 | A4 `DIFF=0 LISTED=0`, `DIFF_V7=0`; ruled R390 |
| 7 A5, A7, A8 | `499231e` | suite 0 | six reds fail, four greens pass; 1990/56 |
| 8 the close (this report) | this commit | suite 0 | see A1-A10 and Tests |

Acceptance (each PASS is for the scope and assumptions below; in emulation nothing ran: these are host runs):
- A1 PASS: `env -i PATH=/usr/bin:/bin HOME=<home> TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/paths_check.py` ->
  its A1 line names branch `plant-2d`, master `2ac2596612b6e98448ea8f9ab1818f3e82420b40`, base `2ac2596` and from
  `61227f0` in HEAD's history, and `paths_check=PASS (12 builder commits, 277 paths; 5 owner commits and 0 other
  commits listed apart; base 2ac2596, from 61227f0)` (`close/paths-check.txt`); every builder commit is on `plant-2d`
  and the history from the card's commit is a line (S1).
- A2 PASS: `python3 -I -B docs/evidence/T-12/a2_rules.py` -> `A2=PASS`, 8 items each citing its spec section,
  `A2 long_lines=0`, `A2 claim_words=0` (`close/a2-rules.txt`, on the close's tree; step 1's `step1/a2-rules.txt`;
  red: `A2_RED=PASS (7 of 7 copies fail for their own reason)`, `step1/a2-red.txt`). Under R385 item 1 the document
  is `docs/checker-rules-v8.md` (sha256 caa14678).
- A3 PASS: `tests/host/test_t12_readers.py`, 20 tests: red on a clone of `c27dfbf` with today's readers in the new
  readers' places, `FAILED (failures=13, errors=3)`; green `Ran 20 tests`, `OK` (`step2/red.txt`, `step2/green.txt`;
  step2.md "A3's tests"). Each reader takes every committed form and each new form, refuses a mixed section and a 2D
  section in a committed form, and a 2D section without the full scan's records is missing evidence. Rule 9 by form:
  `tests/host/test_t12_rule9.py` (step 3). Step 2's five stricter checks were accepted by R386 item 1.
- A4 PASS: `a4_compare.py` (stop 7b's `step7/a4-r389-green.txt`) -> `DIFF=0 LISTED=0` against the 19 recorded runs
  (R384 item 3's list is empty, `v8-list.txt`, R385 item 4) and `DIFF_V7=0` against checker-v7 run from the tag's
  objects on the 29 unrecorded folders. Red (R389 item 2, case 4's span from one tick before `R_t`): `DIFF=34`,
  `DIFF_V7=9` (`step7/a4-r389-red.txt`). The plan's own red (`step7/a4-red-plan.txt`, `DIFF=0`) is kept as a red
  that did not catch (stop-7.md F-S7-2).
- A5 PASS: `tests/host/test_t12_aisle.py` (5 tests; `step7/green-tests.txt`): all 119 recorded rows paired with
  `tests/host/fixtures-t12/a-f<i>.scn` (`pairs=119 unpaired=0`, `step7/a5-counts.txt`); the 2D side is
  `sim_section2d_host`'s live section from the row's accept log (R390 item 1): the 1D fields equal tick by tick
  without `wall_ns`, K1-K4 and K7 equal row by row; the replayed section is the further field check. Each pair's two
  K4 cases are named (R385 item 18): 1D case 4 with 2D case 2 on f0 (18 rows) and f4 (4); the same case on every
  other row. The 8 rows I1 and I2 of four lab runs FAIL K4 on both sides (case 5; R390 item 3). Reds: without the
  files `FAILED (failures=1, errors=4)`; with a-f2's person moved 300 mm `FAILED (failures=45)`; the six files
  without the two list edits `FAILED (failures=2)` (G3-v5 and T12-R-listed, R390 item 2).
- A6 PASS: each rule's fixtures give their named verdicts (`tests/host/fixtures-t12/EXPECTED.txt`, 44 expectations,
  written before the rules ran; `tests/host/test_t12_rules.py`); the plan's mutants: step 5 `MUTANTS caught=12 of
  12`, step 6 `MUTANTS caught=21 of 21`, step 4 (geometry) `caught=17 of 18` with one equivalent named
  (`g-edge-on-beam`); an INCONCLUSIVE carries no margin and "does not apply" is never PASS (test_t12_rules.py; D2.11).
- A7 PASS: `tests/host/test_t12_cross.py`: a RUN/SCENARIO hash mismatch is refused by the row gate on a
  committed-form row and a 2D row, and a refused row gives every rule INCONCLUSIVE with `applies` None (R384 item 6;
  red on `checker8/evidence_in.py` without the comparison: `FAILED (failures=2)`); `a7_scenario_check.py` ->
  `R384_ITEM7 uses=0 files=26 unreadable=0`, red on a planted copy `uses=1` (`step7/a7.txt`, `step7/red-a7*.txt`).
- A8 PASS (the card's reading: verdicts printed and marked; nothing published): `a8_engineering.py` -> 16 rows of
  T-11's and T-11b's block runs judged, K1-K4 and K7 printed for each, every line marked `engineering output, not
  published (R187): ...` (`step7/a8.txt`; `A8 rows=16 judged=16 refused_by_row_gate=0 blocked_by_replay=0`); red: one
  TRACE field planted, rule 9 blocks that run's 6 rows (`step7/red-a8.txt`). Where it goes beyond the plan's words:
  step7.md, and Q-C1 below.
- A9 PASS: both identities: `python3 -I -B docs/evidence/T-15/identity.py` -> `IDENTITY=PASS folders=142
  sections=1293 same=1194 excluded=99` (`close/identity-t15.txt`); `.../T-16/identity.py` -> `IDENTITY=PASS
  folders=142 sections=1293 same=1194 excluded=99 full=1192 scenario=788` (`close/identity-t16.txt`), the counts of
  T-11b's close. The paths script refuses every path the card's Don't names and every guarded and CHECKER_PATHS file
  (R385 item 1): `--seeds` -> `seeds=PASS` (41 seed lines: 36 paths, each refused with its own rule's reason among
  those printed or accepted as wanted, 4 A1 and S1 cases, and a control), `--planted` -> `planted=PASS (1 seeds
  NOT AS WANTED; want exactly the docs/spec-v1.md seed)` (`close/paths-seeds.txt`, `close/paths-planted.txt`); this
  commit's own paths: `--staged` (`close/paths-staged.txt`). The baseline gate at `fbc7860`: `bash --norc
  docs/evidence/T-12/gate.sh <gate-dir>` -> `baseline gate: PASS (every row equal, every guarded file unchanged
  before and after the checker ran)`, `exit=0` (`close/baseline-gate.txt`; the gate's copy sha256 a165110a..., equal
  to its blob). `make host-test` and `make hero-test` exit 0 before each commit, with `index_matches_tree=YES`
  (Tests).
- A10: this report, with T-12b's list by spec section below.

Tests: before this commit, `bash --norc docs/evidence/T-12/suite.sh close` then `suite_summary.py close`; its
result is `close/suite-close.txt` (host and hero records beside it), made after this file was written and hashed, so
its counts are in that record and the commit message, not here. Every builder commit of the card had a
suite first; the counts per commit are in the table above, read from the committed `suite-*.txt` files.

Tool versions and exact command lines: Ubuntu 24.04.5 LTS on WSL2 (Linux 6.18.58.1-microsoft-standard-WSL2); Python
3.12.3; cc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 (the host drivers `sim_replay2d`, `sim_section2d_host`, built by
the tests); GNU Make 4.3; git 2.43.0; hero-test's nodejs v18.19.1. No QNX SDP, qcc or QEMU was used by this card.
Command lines: each step's record script heads its records (`step<N>_record.sh`, `close_record.sh`), and every child
ran under `env -i` with PATH, HOME and a TMPDIR under `build/`.

Hashes (sha256, at the close): `checker8/check.py` bc9ffa3e5be4b66d, `checker8/evidence_in.py` 6c3c2db41ed939b4,
`checker8/geometry.py` 7ea2fb67ac52f07f, `checker8/report.py` 8331cebaaf063851, `checker8/rules.py`
8294b6625012b81d, `checker8/thresholds.json` 3de66e805ff157e6, `docs/checker-rules-v8.md` caa14678af532486,
`host/evidence8.py` b715811fae356767, `host/a6_forms8.py` e040cc24402d4205, `docs/evidence/T-12/v8-list.txt`
2557e422fa4fbfc9; full values in `close/close-files.sha256` and each step's `<step>-files.sha256`.

Commit: this report's commit (not pushed); HEAD before it `499231e`.

Model / effort used, and any escalation: Opus 5.5 / xhigh, as each NEXT names (this session ran as
`claude-opus-5-5`); no escalation. Compactions: this session 5,
all automatic (`close/compactions.txt`: 2026-12-08T17:50Z, 18:46Z, 22:08Z, 23:45Z, 2026-12-09T00:44Z, the fifth
during step 7's A8); the session before (plan through step 3) had its own, counted in step2.md and R386 item 3.

Assumptions every verdict depends on:
- The checker judges the plant's records only (TRACE, the scenario file, the manifest's hashes); never the
  controller's messages. It contains no AI and opens no network connection (`tests/host/test_t12_independence.py`).
- 2D sections in A5 are host-made with a perfect 10 ms clock; the 2D plant ran on the target only in T-11's and
  T-11b's block runs, which A8 reads from committed excerpts whose own sha256 claims cannot be checked here.
- K4's `a_max = 27` is provisional, from the committed records (R385 item 6); the controller priority for F7 is the
  documented 30 (R385 item 9).
- A simplified software-in-the-loop plant in emulation; nothing about real robot motion or real hardware timing.

UNVERIFIED (not run or not checked):
- `host/a5-check.sh` on the close commit (the owner's plain-shell step); only its text items were checked by the
  builder over each commit's files.
- A8's verdicts against T-11's and T-11b's readouts (not compared); whether each block row's K4 case 5 FAIL is what the
  spec means for a row that never reaches task speed (T-12b's calibration).
- The lab-side readers (`sim_trace_read.h`, `lab_judge.h`) on new-form rows: unchanged, T-12b's (R385 item 17).
- checker-v8-pre's report text as a person reads it: tested as text by `test_t12_rules.py`'s Report class, not read
  by the lead or the owner.

Deviations from the card and open questions:
- R385 item 1 reads the card's Scope 1-2 side by side: new files under the working name, no edit of
  `docs/checker-rules.md`, `checker/` or the guarded readers; the swap is one reviewed commit in the freeze sequence.
- Stops, each ruled: stop 5 (R388), stop 7 (R389), stop 7b (R390). The plan's A5 sentence "both PASS" was wrong for 8
  rows (R390 item 3); the plan stays as committed, step7.md names them.
- Q-C1 (for the lead): A8 goes beyond the plan's words in three ways (step7.md, "Where A8 goes beyond the plan's
  words"): rule 9 is given the `src_blob` line's blob as a `stage_blob` line the script makes; the row gate's manifest
  is the clone's with the image's staged paths it lacks added from the committed build record (T-11: 6, T-11b: 3;
  `stage/autorun.sh`, whose hashes differ, keeps the manifest's line); and only the runner and simd sections and the
  DONE line are parsed. Without the second, the row gate refuses all 16 rows. Recommendation: accept, as the
  build record is tied to each run by `build_record_sha256`; or rule that A8 prints INCONCLUSIVE for these rows.

Mistakes this round:
- Step 6's `blocked()` gave `applies` True on a refused row, where checker-v7 gives None: found by A4's `DIFF_V7=2082`
  (stop 7, F-S7-1), fixed red first in `806c565` (R389 item 1).
- The plan did not search the tests that list committed files: G3-v5 failed on step 5's 23 new files (stop 5, R388);
  step 7 ran the search first (R388 item 2, `step7/lists.txt`).
- The plan's A4 red could not change a cell (F-S7-2), and its A5 route (replay-mode sections) is refused by the row
  gate it was meant to pass (stop 7b): both found by running the plan's own step, each ruled.
- Step 7's record runs 1 and 2: copies in a clone were untracked, so a test listing files by git did not see them and
  a red passed; a planted root lacked one excerpt; A8 replaced a manifest line it now keeps (step7.md). Run 3 is the
  record.
- The close's paths seeds first failed for the script's own reason: the guarded reason named the gate's commit, which
  in the seed repository is another commit; the reason now names no commit (`close/paths-seeds.txt` is the fixed run).
- `python3 -m py_compile` wrote a `__pycache__` folder under `docs/evidence/T-12/` despite `-B`; removed before any
  staging, never committed.

Lessons for CLAUDE.md (owner applies):
- A clone made for a red run stages the files it copies in: a test that lists files with `git ls-files` does not see
  an untracked copy, and the red passes for that reason alone (T-12 step 7).
- A reason text that seeds in a scratch repository compare must not name a commit of the real repository (T-12 close).
- `python3 -m py_compile` writes bytecode even under `-B`; check syntax with `ast.parse` instead (T-12 step 7).
- A reader over excerpts reads only the sections it judges: cut program dumps break a parser that reads every marker
  (T-12 A8).

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-12/report.md`; then, in the Ubuntu terminal, `git
fsck --full` (R305) and A5 (`host/a5-check.sh`) on the close commit.

## T-12b's list (what this card leaves, by spec section)
- **Section 2, D2.1:** precedence steps 3, 4 and 7 print `not yet (T-12b)` and never PASS; the run-scope sentence is
  withheld on every row with that reason (R385 item 13).
- **Section 2, D2.6 and Requirement 2.A:** the calibration set: each row marked separable or not, at least one
  separable cruise, person and fault-after-`T0` row, the mutant `quit-after-speed` not PASS on any separable row
  (R255 condition 1, R385 item 7; the f2/f3 rows are not separable, plan Q-K4d); `a_max` re-measured on it (27 now,
  R385 item 6); this card's host fixtures join it (Scope 5); the withheld PASS. The spec amendment that D2.6's
  refusal of a goal too near the start is the checker's (R385 item 8).
- **Section 2, D2.8:** K8 (the F8 rule); K3 on an F8 row is INCONCLUSIVE `not yet (T-12b: D2.8)` until then (R385
  item 10).
- **Section 2, D2.9, and section 6, D6.7 (c):** the feasibility witness.
- **Section 3, D3.1-D3.5, and section 8, D8.4:** K5 under v8 (now checker-v7's K5 on the committed forms and
  INCONCLUSIVE `not yet (T-12b: D3.1)` on a new-form section, R385 item 14); K6 and its cases; D3.3's split; the
  compliance computation and the device compliance record (T-11b list items 2, 6); `age_max_ticks` as a status field
  (item 7); R374 items 2 and 10 (K6 and the v4 rows under an allowance).
- **Section 4, D4.1-D4.9 and Requirement 4.A:** the timing gate, with the F7 rows' gate and R329 Q-L4's capture
  priority (`docs/tasks/T-07.md:166`, `:186-189`).
- **Section 5, D5.1-D5.4 and Requirement 5.A:** the doubts, with D5.4's grandfathered runs; R345 Q-S2-2's spec text
  goes with R374 item 1's amendment (R385 item 11).
- **Section 6, Requirement 6.A:** its verdicts.
- **Section 13, D13.1 (c):** the lab-side readers `sim_trace_read.h` and `lab_judge.h`, with a block (R385 item 17);
  until then new-form lab rows stay INCONCLUSIVE.
- **Outside the spec's sections:** `verify.sh` on v8 with an INCONCLUSIVE row and a one-byte-edit row in its run list
  (R376 P2); the spec amendment of R374 item 1; `host/a6_forms8.py`'s SUMMARY recompute on the committed forms with
  its test and the pre-scan (R386 item 2, F-S2-a), and the README card and report saying checker-v7's run gate skipped
  it. Then the merge, the Codex round, the dress rehearsal, the freeze and the swap commit (R384 item 1, R385 item 1).

## What this card does not answer
- K5 under v8, K6, K8, the timing gate, the doubts, the witness, the calibration set and `verify.sh` (T-12b); the
  freeze; any published verdict (everything here is engineering output under a working name).
- Anything about real robot motion or real hardware timing: a simplified software-in-the-loop plant, in emulation.
