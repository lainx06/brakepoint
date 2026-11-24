## T-04e report: verify.sh checks what judges read (every report verdict, and the report text)

Card `docs/tasks/T-04e.md` (R226 A01; plan ruling R263). Base `0b35958` (the lead's R263 commit; its code is
`5f0d3aa`'s). Builder commits: `b089936` plan, `0d09ab8` the red tests, `e5cb4c6` the fix, `86f957e` step 3's
evidence, and the commit that adds this report. Nothing is pushed. This card ran no QNX and no QEMU and built no target
code: every check here reads committed records on the host.

| Step | Exit code | Result |
|---|---|---|
| Plan `b089936`: scope item 1's measurement (`measure.sh`) | today 1; `2d1e7d0` 0; `9486ffa` 0 | today's `run_report.py`: 0 of 8 reports SAME; `2d1e7d0`'s and `9486ffa`'s: 8 of 8 SAME, both files (plan 1.2-1.4) |
| Plan suite (two runs) | 0, 0 | host-test 1368 + tools 56/35/31/62/42/7; hero-test 56 |
| Lead ruling R263 (`0b35958`) | - | plan accepted; Q1 `2d1e7d0`, Q5 the alternative, Q6 `locks/card` |
| Step 2 `0d09ab8`: red on a clean clone of `0b35958` (`redgreen.sh red`) | 1 | 16 of 16 new tests fail, each for its reason (`red.txt`) |
| Step 2 suite | host-test 2; tools 0; hero 0 | 17 failures: the 16 new tests, and P01c-W1's clone fault in `test_checker_baseline_gate` (below) |
| Step 3 `e5cb4c6`: the fix; its suite | 0, 0 | host-test 1384 + tools; hero-test 56 |
| Green on a clean clone of `e5cb4c6` (`redgreen.sh green`) | 0 | 16 of 16 new tests and 8 of 8 `test_verify_sh.py` pass (`green.txt`) |
| A2 `./verify.sh --evidence-only` (checkout; clean clone) | 0; 0 | 8 runs, each `a6 PASS`, `verdicts EQUAL`, `report verdicts EQUAL  report text EQUAL`, `replay SAME` |
| A3 `a3.py 0b35958 e5cb4c6` | 0 | each mutation: exit 0 on the base, exit 1 on the fix, naming the row and rule or the file |
| A4 `freeze_check.py . T-04e` | 0 | `checker_v7_changed_files=0` |
| Step 3 evidence `86f957e`; its suite | 0, 0 | host-test 1384 + tools; hero-test 56 |
| A6 `a6_listing.sh` | 0 | each builder commit: no CHECKER_PATHS file, nothing under `tests/baseline/`, no run, verdict record, report or timeline |

Acceptance:
- **A1 PASS:** `docs/evidence/T-04e/redgreen.sh red 0b35958 tests/host/test_t04e_verify_reports.py` -> exit 1,
  `Ran 16 tests`, `FAILED (failures=16)` (`red.txt`; full output `red-run.txt`). Each fails for the reason it names:
  T1, T2, T3, T5, T6a, T6b, T7: `verify.sh exit 0, not 1`; T4: `no report check line for run lab-20261116T222413Z`;
  T10a: `verify.sh exit 0, not 2` (a 4-field line accepted). T8, T9, T10b-f fail because the base has no report columns
  (`exit 2, not 1`, or a refusal without the field's reason), red for the missing feature as R263 allows, labelled
  so in `red.txt`.
- **A2 PASS:** `./verify.sh --evidence-only` at `e5cb4c6` in this checkout -> exit 0, `8 committed run(s)`, each run
  line `a6 PASS ... verdicts EQUAL  replay SAME` and under it `  report verdicts EQUAL  report text EQUAL  (made again
  by run_report.py of 2d1e7d0)`; PASS 117, FAIL 10, INCONCLUSIVE 0 (does not apply 88), as before the card; 17 s
  (`verify.txt`). The same on a clean `--no-local` clone under `env -i` (`bash docs/evidence/T-04c/verify-clean-clone.sh
  e5cb4c6`): exit 0, 8 of 8 report lines EQUAL, 0 files left in its TMPDIR, 0 lines of `git status --porcelain
  --ignored` in the clone after it (`verify-clean-clone.txt`).
- **A3 PASS:** `python3 -I -B docs/evidence/T-04e/a3.py 0b35958 e5cb4c6` -> exit 0 (`a3.txt`). On a clean clone of
  `e5cb4c6`, with the run list's own line for logblock's run:
  - Codex's `report.json` mutation -> exit 1, `report verdicts DIFFERENT  report text DIFFERENT ... [M5 K1:
    report.json says PASS, here FAIL] [M5 K2: report.json says PASS, here FAIL] [M5 run scope: report.json says "No rule
    broken in this run.", made again "No run-scope statement: K1 FAIL, K2 FAIL."] [report.json: verdicts[4].rules[0]
    .sentence, ...]`;
  - Codex's `report.md` FAIL-to-PASS edit -> exit 1, `report verdicts EQUAL  report text DIFFERENT ... [report.md: line
    84, under M5]`;
  - one changed scope sentence -> exit 1, `[M5 run scope: report.json says "No rule broken in this run: this scenario,
    these faults, these assumptions.", made again "No run-scope statement: K1 FAIL, K2 FAIL."] [report.json:
    verdicts[4].run_scope]`.
  On the base `0b35958` each of the three gives exit 0: the A01 hole, reproduced.
- **A4 PASS:** `python3 -I -B host/freeze_check.py . T-04e` at `e5cb4c6` -> `lab_freeze=none`,
  `lab_freeze_changed_files=none`, `checker_v7=d416d11eb5cc2b6a2f17625928207ded5acaa909`, `checker_v7_changed_files=0`,
  exit 0 (`freeze-check.txt`).
- **A5 PASS:** `make host-test` and `make hero-test` exit 0 on the fix (`suite-fix.txt`) and on the evidence commit
  (`suite-ev.txt`): host-test 1384 tests, 0 skipped, and the tools folders P-01 56, P-01b 35, P-01c 31, SP-01 62, T-04b
  42, T-04d 7; hero-test 56. On the red commit the suite failed as planned (17 failures, `suite-red.txt`).
- **A6 PASS:** `docs/evidence/T-04e/a6_listing.sh b089936 0d09ab8 e5cb4c6 86f957e` -> `A6 PASS` for each, exit 0
  (`a6-listing.txt`). The check fails on two controls that do touch those paths, `2d1e7d0` (reports) and `d416d11`
  (`tests/baseline/verdicts.json`) (`a6-listing-control.txt`). This report's own commit adds only files under
  `docs/evidence/T-04e/` (its staged list was checked before the commit); the owner's check after it:
  `docs/evidence/T-04e/a6_listing.sh HEAD`.
- **A7 UNVERIFIED (the owner runs it):** the baseline gate at `d416d11`. None of its 19 guarded files was changed
  (plan F6; A6 above). The owner's command, from the repository root in the Ubuntu terminal app (not VS Code's, R43):
  `B=d416d11eb5cc2b6a2f17625928207ded5acaa909; D=$(mktemp -d); git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"; python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"`
- **A8:** this file.

Tests: plan `b089936`: 1368 + 56/35/31/62/42/7, hero 56, 0 failed, 0 skipped (two runs). Red `0d09ab8`: 1384 run, 17
failed (the 16 new tests; P01c-W1), tools and hero passed. Fix `e5cb4c6`: 1384 + tools, hero 56, 0 failed, 0 skipped.
Evidence `86f957e`: 1384 + tools, hero 56, 0 failed, 0 skipped. This report's commit: `suite-report.txt`, written after
its suite ran.

**P01c-W1 again (R262).** On the red commit's suite, `test_checker_baseline_gate.RealTree.
test_a_file_in_a_run_subfolder_is_hashed_and_guarded` failed: the gate's snapshot clone printed `git clone failed:
fatal: did not receive expected object 7c24fc51ac56f1178b53935bc70e20a79b3aeb5b` / `fatal: fetch-pack: invalid
index-pack output` (`suite-red-host.txt`). It ran before the new tests (the runner takes files in name order), and the
same test passed in the four other full runs of this card (the plan's two, the fix's, the evidence
commit's). Not re-run away; its cause is UNVERIFIED. Per P-01c's
ruling, the lead opens a finding.

Tool versions and exact command lines: Ubuntu 24.04.5 LTS on WSL2 (kernel 6.18.58.1-microsoft-standard-WSL2);
Python 3.12.3; git 2.43.0; gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), the host compiler `host/replay.py` uses;
nodejs v18.19.1 (hero-test). No QNX SDP, QEMU or qcc was run; each run's own versions are in its report's evidence
summary. Every command line is in the evidence file it produced (the header lines of `measure-*.txt`, `red.txt`,
`green.txt`, `a3.txt`, `verify-clean-clone.txt`, `freeze-check.txt`, `suite-*.txt`) and in plan section 9.

Hashes (SHA-256, at `e5cb4c6`):
- `verify.sh` `4c9c71efdacc32fa88bc6d47e1a2afe2c5994f31a0883405fe779f9654fb8d3f`
- `host/verify_report.py` `616067a31215dc77b44f735c20c0ff746aa0081534a3377600c92a79ed8a9989` (new)
- `host/verify_compare.py` `522f52e43f4418ad558ae813efea448860c19e3c61075568902d15ea589bb3b0` (unchanged)
- `docs/verify-runs.txt` `c4a29c69fc12c0441246d2c4d453de87a839daa397086e6c8f8c17eff5f24fc0`
- `tests/host/test_t04e_verify_reports.py` `c122123c29f831f68f1dcfc901ef9a77f65ea9e36b02d7b31267bb2e98ea11a4`
- `tests/host/test_verify_sh.py` `76ca03706af3a34633568360fdb98cb9e46dc6f2db32ef97859e2d417e4b809f`
- the generator, `git show 2d1e7d0:host/run_report.py`: `4634782e07b59672bdd7f8a7d408065296efa0d9faa94489651a5f8271ea7811`
- the eight committed reports: in `measure-2d1e7d0.txt` (each file's size and SHA-256, all SAME)

Commit: `e5cb4c6` (the fix), `86f957e` (its evidence), and this report's commit. Not pushed.

Model / effort used, and any escalation: Opus 5.5 (`claude-opus-5-5`), one session, same terminal from the plan to
this report (R263: same session). The card names effort xhigh; the session's setting can't be read from inside it
(UNVERIFIED). No escalation. Compaction: none.

What changed, in one place:
- `verify.sh`: step 4 runs `host/verify_report.py` per run and prints its line under the run's line (the run's line
  keeps its form). A run-list line needs 7 fields, and each refusal names its reason (`needs 7 fields`, `no subjects
  file`, `the timeline is neither - nor a folder`, `is not 40 lowercase hex`, `is not a commit of this clone`, `is not
  an ancestor of HEAD`). The summary, the header comment and `--help` say what it checks, and the clone's size.
- `host/verify_report.py` (new): the verdict check (every stated verdict against the cells made here with
  `verify_compare.word()`; the rows; each row's `run_scope` and the opening lines against the report made again) and
  the text check (the report made again by the run list's commit's `run_report.py` in a `git clone --shared` of the
  checkout, `--out` the report's own folder; both files byte for byte; the records it reads byte-equal to that
  commit's, R263 Q4).
- `docs/verify-runs.txt`: three columns (subjects, timeline or `-`, `2d1e7d0544f8d21e44c388bc6be3bab9e8e84b4e`).
- `tests/host/test_verify_sh.py`: `LINE` (7 fields), `NEW_FILES` (+ `host/verify_report.py`), `copied()` rebuilt on an
  in-place scratch clone; the unchanged copy still expects exit 0 and now also `report verdicts EQUAL  report text
  EQUAL` (R263 Q5). No test's expected result moved from pass to fail.
- `locks/card`: `T-04e` (R263 Q6).

Assumptions every verdict depends on:
- `run_report.py` of `2d1e7d0` makes the same bytes on the judge's host as on this one. Its docstring says "made twice,
  or from a second clone, the bytes are the same"; measured on this host only.
- The clone is checked out from this checkout's own objects (`git clone --shared`), so the generator is the commit's
  blob as this clone holds it. Its git calls run with `--no-replace-objects` and without system or global git config.
- A full clone with its tags (for a6, as before, and now for the generator commit).
- These are checks of committed records on this host. Nothing in them was run on QNX, and no timing is claimed.

UNVERIFIED (not run or not checked):
- The same bytes on another host, Python, git or gcc: not measured (verify.sh says DIFFERENT if they differ: it fails
  closed).
- Branches read but not exercised by a test, each giving DIFFERENT when it fires: a report with fewer or more opening
  lines than the one made again; `report.json` with the same values in other bytes; `report.md` missing; the
  generator's clone failing; verify.sh's fallback when the helper prints no line of its form, and its rule that a
  non-zero exit is never EQUAL.
- The record check was mutated on the verdict folder only (T7). The run folder, subjects file, timeline folder and
  earlier record go through the same code; `test_red_one_changed_plant_trace_byte...` changes the run folder in place
  but asserts only the replay line.
- P01c-W1's cause.
- A7 until the owner runs it; this session's effort setting.
- The earlier cards' scripts that read the run list or run verify.sh (plan section 8, C8): not run here. By reading:
  `T-04c/verify-red-case.sh` writes 4-field lines, which verify.sh now refuses (exit 2), so `T-04c/acceptance-checks.sh`
  A5's red case through it changes too; `T-04d/recheck_r165.py` reads only the first field (unchanged by reading);
  `P-01/audit.sh` only greps verify.sh's text. `T-04c/verify-clean-clone.sh` ran unchanged here (A2). Not changed, as
  R263 rules (R201: records of their closes).
- Space: about 390 MB per generator clone, measured for `9486ffa`'s tree (388 MB); `2d1e7d0`'s tree is 81,501 bytes
  smaller.

Deviations from the card and open questions:
- The report line puts both words first, at fixed places, then the differences: `report verdicts EQUAL|DIFFERENT
  report text EQUAL|DIFFERENT  (made again by run_report.py of 2d1e7d0) [..]...`. Plan 2.1 had each word followed
  by its own brackets. This way verify.sh reads the two words without parsing text taken from a report, and every
  such text is printed JSON-escaped, so a report can't print a line of its own.
- A report.md difference is named `line N, under M5` (the row's `### M5` heading, without the hashes).
- Step 3's evidence (green, A2, A3, A4) is its own commit after the fix commit, because green runs on a clean clone of
  the committed fix.
- Seen while building, not changed (the plan keeps `host/verify_compare.py` as it is): `verify_compare.py` prints
  `report.json`'s `run.folder` as it is (line 96), so a folder string holding a newline would print a line of its own
  in verify.sh's output. Such a run still differs (exit 1; the text check names `report.json`), so no exit code moves.
  UNVERIFIED by a test; the lead decides whether it needs a card.
- Red ran on `0b35958`, the lead's ruling commit, whose code is the plan commit's (`git diff --stat 5f0d3aa 0b35958 --
  . ':!docs'` is empty).

Mistakes this round:
- Measurement run 1 wrote the regenerated reports under `build/`, so `replay.command` differed for that reason alone.
  I caught it from the key paths that differed and redid the measurement in clones with `--out` = the report's folder
  (plan 1.3).
- The first verdict-folder comparison checked file names only and stopped on `console.txt`; redone file by file
  (plan F11).
- The plan's first draft named `2d1e7d0` for the clone timing, which was measured at `9486ffa`; fixed before the plan
  commit.
- Red run 1: in T4 and T10b-f, unittest put its own text before the tag (`assertIn`, `assertRegex`). Caught by
  reading `red-run1.txt`; `longMessage = False`; red ran again.
- I first wrote `host/verify_report.py` in the tree before the red commit. I moved it to `build/` before that commit's
  suite, so no red suite or commit saw it.

Lessons for CLAUDE.md (owner applies):
- A generated file that names its own output path can be made again byte for byte only at that path: regenerate it in
  a clone, never compare a copy made elsewhere (T-04e plan 1.3).
- A check that makes a file again in a clone at an old commit reads that commit's records: compare the checkout's
  records with the commit's too, or an edit made here only goes unseen (T-04e R263 Q4).
- unittest's `assertIn` and `assertRegex` put their own text before the message: set `longMessage = False` when the
  tag must come first (T-04e red run 1).
- A line a script reads back puts its verdict words at fixed places before any text taken from a checked file, and
  prints that text escaped (T-04e).

The owner's first step: run A7's baseline gate command above (from the repository root, Ubuntu terminal app) and
keep its output; then, after the lead's triage, the Codex round `t04e-r1` on the close commit (WORKFLOW loop 6), on
the owner's approval.
