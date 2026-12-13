## T-12b report

Card: `docs/tasks/T-12b.md` (R392; plan ruled by R394; rulings R393-R411; S-03's R412-R413 for the suite). Branch
`plant-2d`; nothing pushed, tagged, merged or frozen in this repository. Every result below is in emulation or on the
host, on a simplified software-in-the-loop plant; the assumption list is under "Assumptions". This close was written
under NEXT 134, unattended; the readings taken without an answer are in `step15.md`, `dryrun.md` and "Deviations"
below.

| Step | Exit code | Result |
|---|---|---|
| 1, 1b (A5 tools; R393's fixes) | 0 | `eb8d18d`, `5723dd2`; the owner's `make a5-check`: `A5 PASS` (`step1/a5-owner.txt`, made right after `15a9576`; its output names no commit) |
| 2, R397, 7c (spec amendments) | 0 | `2e1d85e`, `e77be9c`, `d3337a3`; each with its amend check |
| 3 (rules document v8, calibration list) | 0 | `b28f5a3`; `A2=PASS`; `calibration.txt` committed before any row ran |
| 4-10b (inputs, K5, K6, K8, compliance, plant copy, doubts, rule 9, timing gate) | 0 | one commit each, red first; mutants caught in every step (A3) |
| 11a, 11b (the v8b list, then A4) | 0 | `84b9ec7`, `5782c83`; `DIFF=0 LISTED=109`, `DIFF_V7=0 LISTED_V7=95`, 204 of 204 |
| 12 (lab-side reader, T-07 form) | 0 | `ce8f17f`; `MUTANTS caught=44 of 44` |
| 13, 14-14g (calibration on the host; blocks C and C2) | 0 | A5=PASS for C and C2 together under the R404 addendum (`eaa17f7`) |
| 14h-14k (block L; the rule-9 tie) | 0 | `A6=PASS malformed=0 inconclusive=0 differs=0`; `V8_RUN_GATE l1=accepted l2=accepted` (`9744da6`) |
| 16 (a full report read by a person) | 0 | `59d519d`; read by the lead (R410) |
| 15 (the swap's parts) | 0 | `776203a` (swap.sh, merge, 13 checker patches), `a66e8c9` (52 more), `c96ef2e` (one more after dry run 1): 66 patches, 302 hunks, each with its reason |
| 15, A7 (the dry run) | 0 (run 2) | run 1 on `a66e8c9`: `A7=FAIL`, exit 1 (three causes, fixed in `c96ef2e`); run 2 on `c96ef2e`: `A7=PASS` |
| 17 (this close) | 0 | the records in `close/`; suite `make host-test` PASS (`suite-close1.txt`) |

Acceptance:
- A1 PASS: `env -i PATH=/usr/bin:/bin HOME=<home> TMPDIR=<tmp> python3 -I -B docs/evidence/T-12b/paths_check.py` ->
  `branch=plant-2d master=2ac2596`,
  `paths_check=PASS (43 builder commits, 997 paths; 20 owner commits and 1 other commits listed apart; base 2ac2596, from 0ca7599)`
  (`close/paths-check.txt`); its seeds `seeds=PASS (35 seeds, 0 not as wanted)`
  (`close/paths-seeds.txt`). It prints three SPEC lines (the ruled amendments) and two RULED lines: T-12's
  `tests/host/fixtures-t12/EXPECTED.txt` changed at steps 7a and 7c, as the plan's table lists and R398 item 2 names
  (see "Deviations", 1).
- A2 PASS: `python3 -I -B docs/evidence/T-12b/a2_rules.py` -> `A2=PASS`; T-12's `a2_rules.py` -> `A2=PASS`
  (`close/a2-rules.txt`, `close/a2-rules-t12.txt`; red on planted copies at step 3 and R397: `r397/a2.txt`, 11 of 11).
  On the swapped document both print `A2=PASS` too (step 15, in the work clone).
- A3 PASS: host tests per rule and gate, each red first in a clone of the commit before (each step's `red*.txt`,
  `green*.txt`), and the seeded changes: `MUTANTS caught=` 5 of 5 (step 5), 9 of 9 (6), 2 of 2 (7a), 7 of 7 (7b), 14
  of 14 (7c), 12 of 12 (8), 18 of 18 (9), 7 of 7 (10a), 8 of 8 (10b), 44 of 44 (12), each line read from that step's
  `mutants.txt` for this report. Step 4's inputs tests have red runs and no mutant file.
- A4 PASS: `docs/evidence/T-12b/a4_v8b.py` (step 11b, again at step 14j after the rule-9 tie) -> `DIFF=0 LISTED=109`,
  `DIFF_V7=0 LISTED_V7=95`, `LISTED_TOTAL=204 of 204 UNSEEN=0` against `v8b-list.txt` (sha256 `453a8df4`, committed
  before the comparison ran). Through the swapped checker with all 66 patches, at this close: `DIFF=0 LISTED=109`,
  `DIFF_V7=0 LISTED_V7=95`, `LISTED_TOTAL=204 of 204 UNSEEN=0`
  (`close/swap-identity.txt`).
- A5 PASS under the R404 addendum; FAIL on the frozen list alone, as R403 and R404 record: `calibration.txt` (sha256
  `6ba326ea`, 591 lines) was committed and hashed before its first row ran (`b28f5a3`; R397's and R398's dated
  addenda after). Host rows: step 13 and 14e (`step14e.md:36`: `R404_HOST_ROWS PASS (both separable, K4 FAIL; the
  list with the addendum CAL=PASS)`). Target rows: blocks C and C2
  (`readout/readout-c2.txt:57` `A5=PASS`); together (`step14g.md:85`): `missed_on_separable=0 differs=0
  inconclusive=0 qs_pass_on_separable=0 separable_kinds_caught=cruise,fault,person a_max_counted=22 (at most 27)
  mutants_as_built=yes`. Block C alone was `A5=FAIL` (stop 14c); block C2 is the ruled repeat.
- A6 PASS: block L ran on the owner's machine (two boots, R408); `readout/readout-l.txt:133` `A6=PASS malformed=0
  inconclusive=0 differs=0`, and after the rule-9 tie `V8_RUN_GATE l1=accepted l2=accepted` (step 14k). Block L's 88
  cells through the swapped checker at this close: `L1 cells=88 same=88`.
- A7 PASS in run 2 (FAIL in run 1): `bash --norc docs/evidence/T-12b/swap/dryrun.sh <commit> build/t12b/<out>` on a
  fresh `git clone
  --shared` (`dryrun.md`, `dryrun/`): run 2 on `c96ef2e`: 66 patches applied;
  `make host-test exit=0`, `host-test: PASS (2216 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`;
  `./verify.sh --evidence-only exit=0`, 8 runs `verdicts EQUAL  replay SAME`, 8 reports `EQUAL EQUAL`; the planted
  edit row `EXPECTED  a6 FAIL  checker exit 3  INCONCLUSIVE 40 of 40 cells`; the planted cut row `EXPECTED  a6 FAIL
  checker exit 0  INCONCLUSIVE 40 of 40 cells  refused whole: simd.M3 has no SUMMARY line and TEST M3's hash
  7f512e0beb41797f is no printed section's`; the gate on the stand-in baseline exit 0, against `fbc7860`'s exit 3
  with 25 cells from PASS to INCONCLUSIVE, each in `v8b-list.txt`, none toward PASS; this repository the same before
  and after, no tag `checker-v8` here. Last lines: `A7_SUITE=PASS`, `A7_GATE=PASS`, `A7_VERIFY=PASS exit=0
  edit_row_expected=1 cut_row_expected=1`, `A7=PASS`. Run 1 on `a66e8c9` was `A7=FAIL` (`A7_SUITE=FAIL`: 13
  failures, 5 errors; `A7_GATE=FAIL`: the script's expectation), recorded with its causes in `dryrun.md`. The
  baseline, the `docs/verify-v8/` records and the tag are stand-ins made in the clone (R411 items 2, 3).
- A8 PASS for what a script can show: both identities at this close: T-15's
  `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99`; T-16's
  `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99 full=1192 scenario=788`
  (`close/identity-t15.txt`, `close/identity-t16.txt`); the baseline gate at `fbc7860`, R360's form:
  `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)`, exit 0
  (`close/baseline-gate.txt`); the suite before every commit (each step's
  `suite-<step>.txt`). The gate was run at the stops and steps that record it and at this close, not by a script at
  each of the 43 builder commits; no commit changes a file the baseline guards (A1's check over every commit), which is
  what
  the gate compares.
- A9: this report, with the freeze checklist below.

Tests: `make host-test` (serial, the close's mode, R413 item 2) on the staged close files
(`suite-close1.txt`): `host-test: PASS (2198 tests, 0 skipped)` for `tests/host` and PASS for each of the 11 tools
folders, 2539 tests in the 12 folders, 0 skipped; `hero-test: PASS (56 tests, 0 skipped)`; kernel log 0 fault lines
(R305); the hash list checked after the run. This paragraph and the table's last row were written after that run;
the suite on the finished index is `suite-close2.txt` (`suite-par.py`), its result line in the commit message.
Per-commit suites from NEXT 134 on are `tools/loop/suite-par.py` through `docs/evidence/T-12b/suite_par.sh` (`suite-step15.txt`: `host-test: PASS
(2539 tests, 0 skipped)`, hero 56).

Tool versions and exact command lines: host Ubuntu under WSL2; `python3 --version` Python 3.12.3, `make --version`
GNU Make 4.3, `bash --version` 5.2.21(1)-release, `git --version` 2.43.0 (read for this report). QNX SDP 8.0, QEMU
and qcc are the owner's, named in each block's records (`block-l/`, `readout/`, steps 14-14k); no block ran in this
NEXT. The dry
run's commands are `swap/dryrun.sh`'s, printed in its header.

Hashes: `calibration.txt` `6ba326eaf649eb59...`; `v8b-list.txt` `453a8df4600cbc8f...`; `swap/swap.sh`
`6f428d1f8e3416dd...`; the swap's patches at step 15 in `step15/patches.txt` (65; the three changed or added at
`c96ef2e` are in git); the dry run's logs' sha256 in `dryrun/run<N>/dryrun.txt`; each block's inputs and binaries in
its readout.

Commit: this report's commit (not pushed); the swap's parts at `a66e8c9` and `c96ef2e`; the dry run's records at
`c96ef2e` (run 1) and `1a2d426` (run 2).

Model / effort used, and any escalation: Fable 5.2 / high (the owner's choice for NEXT 134); helpers of the same model
for five groups of test files, their work read and finished by the builder (`step15.md` note 11). No escalation.
Compactions in this session: compactions=2 (auto 2, manual 0, other 0), both automatic: at step 15's test patches and at
dry run 1 (`close/compactions.txt`).

Assumptions every verdict depends on:
- Emulation (QEMU on the owner's machine) and a simplified 1D or 2D software plant; nothing here is a statement about
  a real robot, real hardware timing or any standard.
- The checker judges the plant's own records only; a run the run gate or a row gate refuses is INCONCLUSIVE in every
  cell; an open doubt (spec section 5) turns a PASS INCONCLUSIVE.
- Timing results (K8's span, the timing gate, CYCLE lines) hold in emulation under each run's printed assumption list
  (two CPUs, the recorded shift and priority, a quiet machine as R318 and R319 ask).
- The committed runs older than d5aceed carry the open doubt "inherited descriptor" (D5.4): checker-v8 gives them no
  PASS on the cells `v8b-list.txt` names.

UNVERIFIED (not run or not checked):
- `lab_judge.h`'s progress fact on the target: not built with qcc, not booted (host tests and a host sweep only).
- The swap on the real tree, the owner's baseline step, the tag and `verify.sh` against the real tag: the dry run uses
  stand-ins in a scratch clone.
- `make a5-check` on the close's tree (the owner's step; the sandbox has no SDP).
- A seeded change of verify.sh's own exit condition for the planted rows; the baseline gate's patch under seeded
  changes (`step15.md`).
- K6 on REJECT records and the timing gate inside `verify.sh`: its eight runs are all in the committed form (R410
  item 4); step 16's report shows both on a fresh run.

Deviations from the card and open questions:
1. T-12's `tests/host/fixtures-t12/EXPECTED.txt` (a committed fixture folder's file) was changed twice by this card
   (`00bcfe0`, step 7a: k5-new's reason; `d3337a3`, step 7c: f8-after's K3), as the plan's section 4 table says
   ("`f8-after` and
   `k5-new` change") and R398 item 2 names among the calibration's moved inputs. The
   card's Don't says "a committed fixture"; the close's paths script found both and prints them as RULED. For the
   lead to confirm.
2. Q-15-A (`step15.md`): patch 80 changes one line of T-04d's tool test at the swap commit; without it the suite fails
   once after the swap.
3. Q-15-B, Q-15-C (`step15.md`): C8's fault tick for the progress fact; a6's rule 11 on matrix rows.
4. The dry run's notes (`dryrun.md`): the checker-v8 baseline on R55's run holds no PASS cell (checklist item 6);
   `host/matrix_compare.py` is not tested against a checker-v8 baseline.
5. NEXT 134's two phases "test patches" and "verify.sh's patch" are one commit (`a66e8c9`).

Mistakes this round:
- Dry run 1 was `A7=FAIL` (`dryrun.md`, three causes). One was the swap's: two test files read the tree's baseline as
  a record of checker-v7's verdicts and failed on a checker-v8 baseline; step 15's work clone had kept checker-v7's
  baseline, so its passing suite did not show it. Two were the script's: no git identity in the home it made, and an
  expected exit 0 where the gate documents 3 for a stricter checker. All three were fixed before run 2.
- `verify_report.py`'s first v8 form no longer checked the run and rows of the record a report was made from; T-04g's
  G9 caught it (red), and the check was put back.
- A usage limit ended the session's first part with two helpers unfinished; their files were finished and re-run by
  the builder, and their seeded-change runs are missing (UNVERIFIED above).
- This close's paths script was written late: it found deviation 1, which no earlier step's record had put before
  the lead as a "Don't" question.

Lessons for CLAUDE.md (owner applies):
- A script that expects an exit status from a tool reads the tool's documented statuses first: a gate that compares
  with an earlier version exits 3, not 0, when the new version is stricter.
- A trial of a swap includes the step that follows it: tests that read a file the next owner step replaces (the
  baseline) pass until that step. Search the tests for every file an owner step writes.
- An environment made for a run (`env -i`, a fresh HOME) gets what the tests need from a real one: a git identity.
- When a check moves from one record to another (step 2 from the report's record to the freeze's), list what the old
  comparison also checked (the record's run and rows) and keep each.
- A change to a file under a fixtures folder is put to the lead as a "Don't" question at the step that makes it, even
  when the plan's table lists it; the card's paths script runs from the first step, not only at the close.
- R409 item 4's lesson (for `docs/lessons.md`): a checker that will be frozen judges at least one run the current
  HEAD makes before the freeze; a refused repeat writes nothing to the earlier record.

## The freeze checklist (plan section 6; R392 item 4, R409 item 4, R410, R411)

Before the swap commit:
1. The lead rules Q-15-A (patch 80), Q-15-B, Q-15-C and deviation 1, and reads `swap/reasons.txt` (302 hunks).
2. Codex's round and the dress rehearsal, as the card's "does not answer" says; any fix lands as a patch here first.

The swap commit (the owner's, on the real tree; `swap.sh` itself refuses anything but a scratch clone, so its steps
are done by the owner's own command or a ruled variant of it):
3. `checker8/` becomes `checker/`; `docs/checker-rules-v8.md` becomes `docs/checker-rules.md`; `merge_host.py` on
   `host/evidence.py` and `host/a6_check.py`; `host/evidence8.py` and `host/a6_forms8.py` removed.
4. Every patch of `swap/patches/` in name order (66; `dryrun/run2/reasons-check.txt`). By the plan's table:
   `checker/*` and `check.py`'s `baseline` command (10-); the rules document (20-); `host/baseline_gate.py`,
   `verify_compare.py`,
   `verify_report.py`, `verify_planted.py` (30-); `verify.sh` and `docs/verify-planted.txt` (40-); the tests (50-);
   `lab_judge.h` (60-); README and guide (70-); T-04d's tool test if ruled (80-). `docs/verify-runs.txt` is unchanged
   (R410 item 3).
5. From the swap commit the gate at `fbc7860` is expected to fail, because guarded files change (not run:
   UNVERIFIED); the suite itself passed on the swap commit in the dry run, before and after a stand-in baseline.

The owner's baseline step (Ubuntu terminal, after the swap commit):
6. `python3 -I checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z --rows
   C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard
   host/baseline_gate.py --guard host/freeze_check.py --guard target/include/lab_judge.h`; the owner reads the record
   and commits `tests/baseline/verdicts.json`. **To decide first:** on that run checker-v8's baseline holds no PASS
   cell: `rows=88 guarded=27 FAIL=6 INCONCLUSIVE=25 does not apply=57` (the dry run's stand-in). Its 25 former PASS
   cells are INCONCLUSIVE by D5.4 (the run is
   older than d5aceed), each a line of `v8b-list.txt`. A baseline with no PASS guards no PASS; a run made at or after
   block L's commit would hold some. `host/matrix_compare.py` (a matrix run against the baseline's C rows) reads the
   same file: against such a baseline a reference matrix run's PASS cells would differ (not run: UNVERIFIED).
7. `docs/verify-v8/<run>/` for each of the eight runs of `docs/verify-runs.txt` (`checker/check.py matrix <run>
   --rows <rows> --out docs/verify-v8/<run id>`), committed (R411 item 3); `verify.sh` refuses a run without it.
8. The gate from the owner's baseline commit on: `host/baseline_gate.py --repo . --baseline-commit <it>`, and once
   with `--previous fbc7860:tests/baseline/verdicts.json`: expected exit 3, "none toward PASS", K6-K8 listed as new.

The freeze:
9. `git fsck --full` (R305); the tag `checker-v8` on the swap commit (the name `host/freeze_check.py` accepts:
   `checker-vN`); LAB_FREEZE-4 in the freeze sequence (R350 items 6-7, R187).
10. `./verify.sh --evidence-only` with the real tag: exit 0; eight runs `verdicts EQUAL  replay SAME`; the planted
    `edit` row (exit 3, every cell INCONCLUSIVE) and `cut` row (run refused whole, exit 0, every cell INCONCLUSIVE)
    both EXPECTED; the summary's count of the reports' verdicts on which checker-v8 is stricter (30 in the dry run).
11. README items 7-8 and the guide's sentence: after the tag, the freeze writes "frozen as the tag `checker-v8`" and
    its own counts from step 10's run; R410 item 4's limit and R411's sentence ("an interrupted capture can never be
    judged PASS") are already in patch 70.
12. R409 item 4: the frozen checker has judged a run HEAD makes (block L's L1, step 16's report); if the swap commit
    changes what a run prints (`lab_judge.h`: every C4, C8, M3, M5 TEST line gains `task_speed_tick=`), one fresh
    lab run after the swap, judged before the tag.
13. The lessons above into `docs/lessons.md` or CLAUDE.md (the owner's).

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-12b/report.md`, then `make a5-check` on this commit.
