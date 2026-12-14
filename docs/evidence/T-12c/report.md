## T-12c report

Card T-12c, the swap and the freeze (`docs/tasks/T-12c.md`, R414-R421), on branch `plant-2d` (master `2ac2596`, not
merged), five NEXTs (135-139) on 2026-12-13. What it leaves:
- checker-v8 is the lab's checker: the swap commit `c51554e`, then R415's fix `013d2b5` (F1-F3, the card's only change
  to the checker). The owner froze it as the tag `checker-v8` on `013d2b5`.
- The owner's checker-v8 baseline `c24befd` is on the fresh lab run `lab-20261213T210439Z`.
- `./verify.sh --evidence-only` exits 0 with the real tag.
- `numbers.md`, README items 7-8 and the README's limits come from those records.
- Nothing changed a rule, threshold or verdict beyond R415: A4 `DIFF=0 LISTED=204`, and block L's L1 88 of 88 cells
  the same through the fixed checker.
- LAB_FREEZE-4 is not made here (R421 item 2: the submission card, after the merges).

| Step | Exit code | Result |
|---|---|---|
| NEXT 135: plan `74032be`; the variant's fix `3dd2bdb`; STOP `d60a31c` (`stop-swap.md`) | 0 (each commit's suite) | The swap's suite fails 38 named tests, which need the tag and `docs/verify-v8/`; A1 as written could not be followed (R417) |
| NEXT 136: `6247813`; **the swap commit `c51554e`**; `swap.md` `65cc80d`; **R415's fix `013d2b5`**; `fix.md` + `step2.md` `11067a0` | 0 | Swap: the named 38 red, `RED_SET=SAME`; the clone's serial `make host-test` PASS. Fix: F1-F3 red then green, mutants 14 of 14; A4 and L1 the same (A1) |
| The owner's fresh runs: f1 `lab-20261213T210439Z`; f2's first attempt | f1 0; f2 stopped | f1 COMPLETE, C6 and C7 decoded, `CLOCK=PASS` before and after. f2 stopped at `make matrix-ctl`'s freeze check (R419 item 3: the order was the lead's error) |
| NEXT 137: `29c8025` f1's copies; `72dcf21` its readout; `75655b4` `docs/verify-v8/`; `beb468b` `numbers.md`; `fdc3dda` f2's guard; `9f5001f` `step3.md` and the baseline proposal | 0 | `A2_F1=PASS`; the records made twice the same; `TRY=PASS 59 of 59`; `REHEARSAL=PASS` |
| The owner: baseline `c24befd`; tag `checker-v8` on `013d2b5`; f2 rerun `matrix-reference-20261213T230949Z` | 0 | f2 COMPLETE, M5 decoded, `CLOCK=PASS` before and after, `t12c-f: f2 exit=0` |
| NEXT 138: `70aa508` f2's copies; `d20d7c3` its readout; `7e6f23a` the F8 line; `ad0797b` A4; `32a000c` STOP | 0 | `A2_F2=PASS`; `A4=PASS`; `A3=PASS`. Stop: `host/matrix_compare.py` reads K1-K5 only (R421) |
| NEXT 139: `a38887e` README items 7-8, the README's limits, the guide's sentence; this commit (the close) | 0 | README and guide as R421 rules. The close: `git fsck --full` exit 0; `make host-test` PASS, 2566 tests in 12 folders, hero 56 (`suite/suite-close1.txt`) |

Acceptance:
- **A1 PASS** (as R417 item 1 rules it; the card's text, `make host-test` PASS on the swap commit itself, could not
  hold before the tag, R417).
  - Command: `timeout 3700 bash --norc docs/evidence/T-12c/suite_par.sh swap`, then `python3 -I -B
    docs/evidence/T-12c/red_set.py swap`. Output: `RED_SET=SAME (38 red = the 38 named, each a FAIL whose block holds
    the tag line; no other failure or error; ...)` (`swap.md` rows 5-6, `step1/red-swap.txt`).
  - Command: `timeout 3700 bash --norc docs/evidence/T-12c/clone_suite.sh swapc close` (a clone at `c51554e`, serial
    `make host-test`). Output: `host-test: PASS (2216 tests, 0 skipped)`, the 11 tools folders PASS, 2557 in all
    (`swap.md` row 11, `step1/clone-suite-swapc.txt`).
  - Command: `bash --norc docs/evidence/T-12c/swap_identity.sh` at the swap commit, and again through the fixed checker.
    Output: `A4=PASS (wanted: DIFF=0 LISTED=109, DIFF_V7=0 LISTED_V7=95, LISTED_TOTAL=204 of 204 UNSEEN=0, exit 0)`,
    `L1 cells=88 same=88`, `IDENTITY=PASS` (`step1/swap-identity-commit.txt` lines 251-255, `fix/identity.txt` lines
    251-255).
  - From the tag on, the suite here has no red test (R417 item 2): every commit's suite from `70aa508` to this one,
    and this close's `make host-test` (Tests, below).
- **A2 PASS.**
  - f1: `python3 -I -B docs/evidence/T-12c/readout_f1.py` -> `RESULT status=COMPLETE ...` (`step3/readout-f1.txt:12`);
    `TIE all=yes` (:24); `DECODE rows=C6,C7 usable=2 second_pass_identical=2 ...: OK` (:27); `RUNGATE a6=PASS` (:28);
    `V8_RUN_GATE f1=accepted` (:53); `CELLS f1=120 same=120 differ=0` (:71); `A2_F1=PASS (...)`, the last line.
    The one change in lab_test's lines is `task_speed_tick` on C4 and C8, `lab_judge.h`'s.
  - f2: `python3 -I -B docs/evidence/T-12c/readout_f2.py` -> `RESULT status=COMPLETE ...` (`step4/readout-f2.txt:12`);
    `TIE all=yes` (:24); `FREEZE lab_freeze=none checker_v8=013d2b5... checker_v8_changed_files=0 ...: OK` (:27);
    `CONTROLLER reference matrix_ctl_src_blob=5c510674...` (:28, one blob with block L's L2); `DECODE rows=M5 usable=1
    second_pass_identical=1 ...: OK` (:29); `RUNGATE a6=PASS` (:30); `V8_RUN_GATE f2=accepted` (:45); `CELLS f2=40
    same=40 differ=0` (:53); `A2_F2=PASS (...)` (:54). The one change is `task_speed_tick` on M3 and M5.
  - No cell differs from block L's, so none needs an explanation. Each readout's own check: `readout_f1_try.sh` ->
    `TRY=PASS (7 of 7 as wanted)`; `readout_f2_try.sh` -> `TRY=PASS (8 of 8 as wanted)`.
- **A3 PASS.** The owner's baseline commit `c24befd` (`owner: T-12c checker-v8 verdict baseline (R419)`).
  - Command: `bash --norc docs/evidence/T-12c/gate_a3.sh`, step3.md's owner command 3 as written. Output:
    `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)`, `exit=0`
    (`step4/gate-a3.txt:7-8`).
  - With `--previous fbc7860:tests/baseline/verdicts.json`: `30 of 55 cells equal`; rules K6, K7 and K8 new; 25 `GATE
    DIFF` lines, each PASS -> INCONCLUSIVE; `baseline gate: DIFFERS (25 difference(s), none toward PASS)`, `exit=3`
    (:51-52); `A3=PASS` (:54).
- **A4 PASS.** Command: `bash --norc docs/evidence/T-12c/a4_verify.sh`, which runs `./verify.sh --evidence-only` in
  this repository with the tag `checker-v8` (annotated, on `013d2b5`). Output (`step4/a4-verify.txt`):
  - `CLOCK=PASS` before and after (lines 8-9).
  - 8 run lines ending `verdicts EQUAL  replay SAME` (lines 11, 13, ..., 25), each followed by `report verdicts EQUAL
    report text EQUAL`.
  - The planted `edit` (`a6 FAIL  checker exit 3  INCONCLUSIVE 40 of 40 cells`) and `cut` (`refused whole`,
    INCONCLUSIVE 40 of 40) rows both `EXPECTED` (lines 27, 29).
  - The summary: `PASS 87, FAIL 10, INCONCLUSIVE 30 (does not apply 217)`; "checker-v8, the checker here, is
    stricter on 30 of them" (lines 37, 39).
  - `# verify.sh exit=0` (:47); `A4=PASS (...)` (:51).
- **A5 PASS.** Command: `python3 -I -B docs/evidence/T-12c/numbers.py --check` -> `NUMBERS=SAME`, `exit=0`
  (`close/numbers-check.txt`). numbers.py prints each number with its record's file and line and the line itself,
  with "in emulation, under these assumptions" and the row's assumption list; a pattern that does not match exactly
  once exits 1, so no number is printed without its record. R420 item 3's F8 line (section 5, `7e6f23a`): the A4
  records hold no K8 cell of T-07b's F8 rows, so the video's L19 has no count (R421).
- **A6** the owner's `make a5-check` on the card's last commit: not run yet, UNVERIFIED until the owner's run. The
  builder's sandbox cannot pass its rows that need a clean tree and the SDP (`fix.md` note 7). Each commit's lists
  search here read `host/a5-check.sh:76`, the scan over every tracked file. Each commit's files gave 0 lines for its
  four patterns (absolute paths, home, login name, e-mail), by the builder's grep of the same patterns.

R421 item 1, f2's comparison (scope item 3's "after item 4"), from `step4/compare-f2.txt` (`32a000c`):
- The K1-K5 copy through the unchanged tool: `matrix compare (baseline): 25 cell(s) compared, all equal`, exit 0
  (lines 9, 35).
- The card script, the tool's own code with K1-K8: `40 cell(s) compared, 0 differ` (line 77). 15 of its CHECK lines
  are K6-K8, all PASS (`grep -c '^  | CHECK PASS M[1-5] K[678] ' docs/evidence/T-12c/step4/compare-f2.txt` -> 15).
- The tool as committed refuses checker-v8's record (line 8): the README's limits say so.

Tests: `make host-test` (serial, the close's mode, R413 item 2) on the staged close files
(`build/t12c/flow2.sh close1 close`; `suite/suite-close1.txt`, `suite/suite-close1-host.txt`):
- `host-test: PASS (2225 tests, 0 skipped)` for `tests/host`, and PASS for each of the 11 tools folders: 2566 tests in
  the 12 folders, 0 skipped, 0 result lines ending FAIL or ERROR, `host-test exit=0`.
- `hero-test: PASS (56 tests, 0 skipped)`, `hero-test exit=0`.
- Kernel log: 0 fault lines (R305). The hash list: 5 files OK. `compgen -e`: no QNX_ name (R311).
- Before it, `git fsck --full`: exit 0, its only other lines 588 `dangling` objects (`close/fsck.txt`).

This paragraph and the table's last row were written after that run (`close/report-after-suite.diff.txt`). The suite
on the finished index is `suite/suite-close2.txt` (suite-par), and its result line is in the commit message.

Tool versions and exact command lines:
- This computer: Ubuntu 24.04.5 LTS under WSL2 (the runs' `env.txt`), Python 3.12.3, GNU Make 4.3 (`/usr/bin/make`),
  GNU bash 5.2.21(1)-release, git 2.43.0 (read for this report).
- The fresh runs, the owner's, as their `env.txt` records: QNX SDP 8.0 (`sdp_version_owner=8.0.5`), QEMU 8.2.2
  (`qemu_identity=PINNED sha256=8a35ccba...`), qcc (sha256 `97beb779...`, gcc 12.2.0 for QNX), the target's
  `uname -a: QNX noname 8.0.0 ... x86pc x86_64` (`runs/lab-20261213T210439Z/serial.log:25`).
- The commands are each script's header and `step3.md`'s five owner commands. Every builder script runs under
  `env -i` with PATH, HOME and LANG, or `python3 -I -B`.

Hashes:
- The NEXTs' copies: `next-135.txt` ... `next-139.txt`, each hash-matched with next.sh's print (`next-139.txt`
  `47987c93...`).
- The fresh runs' copies: pinned by SHA-256 and size in `copy_f1.py` and `copy_f2.py` (`copy_check=PASS`); f1's
  `serial.log` `d03e20e7...`, f2's `93bc0dd7...`.
- The baseline file at `c24befd`: `tests/baseline/verdicts.json` `c009083b...`.
- The scripts each record names: `a4_verify.sh` `1dc593d6...`, `gate_a3.sh` `dd5265bb...`, `compare_f2.py` (its
  record's inputs).
- The hand-offs: `step3.md` `fa173b28...`, `stop-138.md` `e5147c19...`.

Commit: this report's commit (not pushed). The swap `c51554e`; the tag's commit `013d2b5`; the baseline `c24befd`
(the owner's).

Model / effort used, and any escalation:
- NEXT 135-137 on Fable 5.2 / high, as their NEXTs say. NEXT 138-139 on Opus 5.5 / xhigh, the owner's switch (R421
  item 4 accepted it).
- NEXT 135 ran in an earlier session. NEXT 136-139 ran in one session, started at 12:50 ET, with 3 automatic
  compactions (14:19, 16:52 and 18:42 ET; `close/compactions.txt`).
- No helpers, no escalation.

Assumptions every verdict depends on:
- Emulation: QEMU x86_64 with TCG on the owner's computer, and a simplified software plant. Nothing here is a
  statement about a real robot, real hardware timing or any standard.
- The checker judges the plant's own records only. A run the run gate or a row gate refuses is INCONCLUSIVE in every
  cell, and an open doubt turns a PASS INCONCLUSIVE.
- Timing figures hold in emulation, under each run's printed assumption list. The clock check samples the host's
  clocks for 40 s before a fresh run's build and 40 s after its run, not during it.
- The verdict baseline is checker-v8's verdicts on f1, as the owner approved them (`c24befd`).

UNVERIFIED (not run or not checked):
- A6, the owner's `make a5-check`.
- Whether the committed QNX runs before 2026-12-13 had a steady clock, and how much a fast host clock changes a run's
  records (the README's limits).
- Whether any committed row holds a motor open by the killed pid after its F8 (`fix.md` note 4).
- The fast set's output before the swap's suite (`swap.md` note 2).
- `fix.md`'s CYCLE line counts, counted in the session.
- An R187 dress rehearsal record under another name (`stop-138.md`, Q-138-2; the search was narrow).
- Every command here ran on this computer only.

Deviations from the card and open questions (all ruled; none open):
- A1's form (R417 item 1).
- The fresh runs built from `013d2b5`, not the swap commit (R417 item 4).
- f2's order (R419 item 3).
- `test_t12_readers.py` changed (R420 item 1).
- f1's `matrix.json` not committed (R420 item 2).
- The F8 line without a count (R420 item 3).
- The sixth guard (R420 item 4).
- f2's guard's extra file (R420 item 5).
- `host/matrix_compare.py` unchanged, with its limit in the README (R421 item 1).
- No LAB_FREEZE-4 (R421 item 2).
- The checker's working label kept, with its README sentence (R421 item 3).

For the submission card: the README's first line still names T-04f's close as its point in time, and its list of
what the repository holds is the full README's work (a later card).

Mistakes this round:
- NEXT 135: suite run 1 failed 2 subtests of `test_sim_image` because this boot's wall clock stepped back about 1.5 s
  every 32 s. The clock check came from it.
- NEXT 135: the variant's first apply stopped part way and was fixed in `3dd2bdb`.
- NEXT 136: `fix_red_green.sh` ran four times. Run 2's mutant text was mistyped; run 3's test had no tag for its
  `assertRaises` (`fix.md` note 6).
- NEXT 136: `try-red-clone` run 1 saw `refs/heads/extras` move, because T-13a's builder shares the `.git`.
- NEXT 137: `readout_f1_try.sh` run 1 gave `TRY=FAIL 6 of 7`: the readout did not read a scratch copy's `.kev`.
  Fixed, both kept.
- NEXT 137: `beb468b`'s first suite was red in 4 tests because `matrix.json` was staged. The commit message says 3,
  my miscount (`step3.md` N-3).
- NEXT 138: A4 run 1's count pattern was wrong.
- NEXT 138: A3 run 1 put the gate's copy inside the tree, and the gate refused it.
- NEXT 138: the post-compaction re-read was finished late.
- `plan-138.md` and `plan-139.md` say "Same session as NEXT 135-...": the session began at NEXT 136.
- NEXT 139: an edit joined a README line to 147 characters. It was caught by the line-length check before the
  commit, and the suite ran again.

Lessons for CLAUDE.md (owner applies):
- Try a record-reading pattern on a line of the real output before a long run that ends in it (A4 run 1).
- A copied gate runs from `mktemp -d`, never under `build/` (A3 run 1; the gate refuses a copy inside the tree).

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-12c/report.md`, then `make a5-check` on this commit.
