# T-04e plan: verify.sh checks what judges read (every report verdict, and the report text)

Card: `docs/tasks/T-04e.md` (R226, A01; approved R235). Base: `5f0d3aa` (HEAD when this plan was written; the plan
commit changes no code). Builder: Opus 5.5 (`claude-opus-5-5`); the card names effort xhigh, and the session's effort
setting can't be read from inside it (UNVERIFIED). Every command behind a fact below is in section 9, and its output is
committed next to this plan.

**Nothing is built yet.** This plan changes no tracked file except this folder. I stop after it and wait for the lead.

## 0. What I read, and the facts this plan rests on
Read: CLAUDE.md, docs/CONTEXT.md (V5, V7), docs/WORKFLOW.md, the card, `docs/evidence/reviews/gate-A/triage.md` (A01,
R226), `docs/evidence/reviews/raw/gateA-r1/codex-last-message.txt` (A01), `verify.sh`, `host/verify_compare.py`,
`host/run_report.py`, `docs/verify-runs.txt`, `tests/host/test_verify_sh.py`, `docs/evidence/T-04c/plan.md` section 3
(and 2.7, 12.3, 12.4), `docs/evidence/T-04c/make_reports.sh`.

- F1 (A01 as read). `host/verify_compare.py` reads three things from `report.json`: `run.folder`, the row names of
  `replay.rows` and `evidence.serial_log_sha256` (lines 94-100). Nothing reads `report.md`. Codex changed M5's K1
  and K2 in logblock's `report.json` from FAIL to PASS (the sentences and `run_scope` too), and verify.sh printed
  `verdicts EQUAL`.
- F2. The eight reports were made by `docs/evidence/T-04c/make_reports.sh` with these inputs: `--run` and `--verdicts`
  (columns 1 and 3 of the run list), `--out` = the report folder (column 4), `--subjects
  docs/evidence/T-04c/subjects.json`, `--checker-tag checker-v6`, and `--timeline` for three runs only
  (`lab-20261116T222413Z` and `matrix-logblock-20261117T223608Z`: `docs/evidence/T-04c/timeline/<run>`;
  `lab-20261114T043339Z`: `docs/evidence/T-05/timeline/<run>`). The generator refuses a FAIL row that has a kernel
  trace but no `--timeline` (`run_report.py` 363-365), so the timeline is a needed input. The card does not name it.
- F3. **The report names its own folder.** `replay.command` is `python3 -I host/replay.py --report <out>/report.json`
  (`run_report.py` 663-664). A report can therefore be made again byte for byte only with `--out` equal to its own
  folder. `run_report.py` also refuses an `--out` or `--verdicts` outside the repository (`rel()`, 82-89).
  verify.sh must write nothing into the checkout (R152), so it can only make a report again inside a clone. My
  measurement's first run wrote to `build/`, and `replay.command` differed for that reason alone (section 1.3).
- F4. All eight committed reports were last changed in `2d1e7d0` (T-04c R157; `git log -1 -- <report files>`, run per
  report). `run_report.py` changed after that in `9486ffa` (T-04c 12.4: an INCONCLUSIVE cell stays INCONCLUSIVE),
  `f60f2b5` (T-04d R165-R167: device use, kernel-trace markers) and `bc432c2` (T-04d R206). `host/a6_check.py`
  changed in `f60f2b5`, and each report records its SHA-256 as `run_gate_sha256`.
- F5. verify.sh on the unmodified tree today: exit 0, 8 runs, each `a6 PASS`, `verdicts EQUAL` and `replay SAME`;
  PASS 117, FAIL 10, INCONCLUSIVE 0 (does not apply 88); 13 s (`verify-base.txt`).
- F6. A7: the owner's baseline at `d416d11` guards 19 files: checker/ (5 files), `docs/checker-rules.md`,
  `host/a6_check.py`, `host/baseline_gate.py`, `host/evidence.py`, `host/freeze_check.py`, `host/src_stamp.py`,
  `target/include/lab_judge.h`, `target/tests/fixtures/f0-f5.scn` (6 files) and `tests/host/sim_replay.c`. **This card
  changes none of them** (section 4 lists every file it changes). The gate also flags an unguarded `checker/*.py`, and
  this card adds none.
- F7. A4 today: `python3 -I -B host/freeze_check.py . T-04e` prints `lab_freeze=none`,
  `lab_freeze_changed_files=none`, `checker_v7=d416d11...` and `checker_v7_changed_files=0`. The new files go in
  `host/` and `tests/host/`. Both are LAB_PATHS, not CHECKER_PATHS, so they land in the next lab freeze record
  (LAB_FREEZE-4, R176), not in checker-v7.
- F8. `tests/host/run.py` discovers `tests/host/test_*.py`, so a new test file needs no Makefile change.
- F9. A full clone checkout at `9486ffa` (`git clone --shared --no-checkout` plus `checkout`) took about 1 s and
  388 MB in this WSL host's `build/` (its tree: 2,635 files, 397,907,731 bytes; `2d1e7d0`'s: 2,622 files,
  397,826,230 bytes). Making one report again took 0-1 s per run (`measure-9486ffa.txt`).
- F11. The checker's verdict files made here (`checker/check.py matrix`, as verify.sh step 2 runs it) are byte-equal
  to the committed verdict folders, every file the checker writes, on all eight runs (`here-vs-committed.txt`). Each
  committed folder also holds `console.txt`, the checker's console output that T-04c saved; the checker itself does
  not write that file. Run 1 (`here-vs-committed-run1.txt`) compared the file names only, so it stopped on that
  extra file.
- F10. `locks/card` reads `T-04d`. The card's header says "`locks/card` = `T-04e` in this card's commit", but the card's
  commit (`f6037e6`) did not change it. Only the Makefile's QEMU runs read it (the runs folder), and this card runs no
  QEMU. Question Q6.

## 1. Scope item 1: the measurement (done; no code)
### 1.1 How
`measure.sh` (committed here) runs `run_report.py` for each run of `docs/verify-runs.txt` in a `git clone --shared` of
this checkout under `build/T-04e/gen/`, checked out at the generator's commit. It uses T-04c's inputs (F2), with `--out`
set to the report's own folder (F3). It deletes the clone's copy of `report.md` and `report.json` before each run, so
a generator that refuses leaves nothing to compare. It copies the result to `build/T-04e/regen/<which>/<run>/`, and
`first_diff.py` compares it with the committed file: both must exist and be non-empty, and it prints sizes, SHA-256,
then SAME or the first difference (byte, line, both lines; for JSON, the key paths that differ). For each input
(run folder, verdict folder, subjects file, timeline folder, report folder) it also prints whether this checkout's copy
is the generator commit's (`git diff --quiet <commit> -- <path>`). Python ran as `python3 -I -B` with every `GIT_*`
variable unset, and its TMPDIR was `build/T-04e/tmp`, empty at the end of every run.

### 1.2 Result with today's `host/run_report.py` (HEAD `5f0d3aa`, sha256 `419064af...`): 0 of 8 SAME
| Run | report.md | report.json |
|---|---|---|
| `lab-20261116T222413Z` (11 rows) | DIFFERENT at byte 5747, line 57 | DIFFERENT at byte 3840, line 140 |
| `lab-20261114T043339Z` (2 rows) | DIFFERENT at byte 2930, line 41 | DIFFERENT at byte 1330, line 48 |
| `matrix-reference-20261117T223046Z` | DIFFERENT at byte 2944, line 39 | DIFFERENT at byte 1870, line 72 |
| `matrix-logblock-20261117T223608Z` | DIFFERENT at byte 3334, line 44 | DIFFERENT at byte 1890, line 72 |
| `matrix-ai-patch-1-20261117T224649Z` | DIFFERENT at byte 2921, line 39 | DIFFERENT at byte 1835, line 72 |
| `matrix-ai-patch-2-20261117T225154Z` | DIFFERENT at byte 2921, line 39 | DIFFERENT at byte 1834, line 72 |
| `matrix-contract-only-1-20261118T044640Z` | DIFFERENT at byte 2997, line 39 | DIFFERENT at byte 1886, line 72 |
| `matrix-ai-patch-3-20261118T032550Z` | DIFFERENT at byte 3014, line 41 | DIFFERENT at byte 1834, line 72 |

The same two causes in every run (`measure-today.txt`):
- **report.md:** the first difference is today's added line `- Devices used (simd's own records; facts, not a
  verdict): ...` (T-04d R167), before `- The checker's full report for this row: ...` of the first row. Today's file
  adds one such line per row and changes one other line, the `Run gate host/a6_check.py SHA-256` row
  (`605be659...` committed, `1c73646f...` today). No other line differs in any of the eight (`diff`, section 9, C5).
- **report.json:** the first difference is today's added key `device_use`. The key paths that differ are
  `device_use` (today's only) and `evidence.run_gate_sha256`, the same two in all eight.

Every input in this checkout equals HEAD's (35 of 35 `same`). So today's generator does not remake the committed
reports. R201 says R167's device use is for "every report made from T-04d on", and these reports predate it. The card
forbids remaking them.

### 1.3 Run 1, the mistake
The first run (`measure-run1.sh`, `measure-today-run1.txt`) ran today's generator in this checkout with `--out
build/T-04e-regen/<run>`. Its JSON differed in a third key path, `replay.command`, which names the output folder
(F3). That cause came from the measurement, not from the generator, so I moved every mode into a clone with
`--out` = the report's folder. Three runs then used that script before two edits: `measure-today-run2.txt`,
`measure-2d1e7d0-run1.txt` and `measure-9486ffa-run1.txt`. The two edits find `first_diff.py` next to the script
and print the seconds per run; that earlier version of the script was not kept. `measure-today.txt`,
`measure-2d1e7d0.txt` and `measure-9486ffa.txt` come from the committed `measure.sh`, run once more after those
edits. Their results are the same as the three earlier runs'.

### 1.4 Result with the generator of the reports' own commit, and with 9486ffa: 8 of 8 SAME
| Generator | report.md | report.json | Inputs in this checkout vs that commit |
|---|---|---|---|
| `2d1e7d0` (the reports' own commit; `run_report.py` sha256 `4634782e...`) | 8 of 8 SAME | 8 of 8 SAME | 35 of 35 same |
| `9486ffa` (12.4's cell rule; `run_report.py` sha256 `53b8616b...`) | 8 of 8 SAME | 8 of 8 SAME | 35 of 35 same |

(`measure-2d1e7d0.txt`, `measure-9486ffa.txt`; each file's sizes and SHA-256 are in them.) The two commits'
`host/a6_check.py` and `host/ktrace.py` are the same blobs (`605be659...`, `75375408...`). `evidence.py`, `replay.py`,
`src_stamp.py`, `sim_replay.c` and `subjects.json` are the same in all three commits.

### 1.5 Proposal: how the check makes a report again as committed
- **The generator is the `run_report.py` of a commit the run list names** (recommended: `2d1e7d0`, the reports' own
  commit, the card's example; Q1). The host modules it imports come from the same commit, because it imports from its
  own folder. Reason: today's generator writes a newer format (R167; "every report made from T-04d on", R201). These
  reports are T-04c's committed records and must not be remade (the card's Don't). The measurement shows the old
  generator makes them byte for byte.
- **From the committed records,** as the card's Goal says: `--verdicts` is the committed verdict folder, as T-04c
  made them. R226 says "regenerated from those verdicts" (the cells made here). The item-2 verdict check ties the
  report to the cells made here, and F11 shows the two give the same bytes today (Q8).
- **It runs in a clone, never in the checkout.** It is a `git clone --shared --no-checkout` of the checkout into
  verify.sh's own `mktemp -d` folder, checked out (detached) at that commit, with `--out` = the report's folder (F3).
  verify.sh removes the folder on exit as it does today. The cost is one checkout per distinct generator commit per
  run of verify.sh (about 390 MB and 1 s here, F9). The header comment and usage say so.
- **Where each input comes from** (the run list gains three columns; Q2):

| `run_report.py` input | Source |
|---|---|
| `--run`, `--verdicts`, `--out` | the run list's columns 1, 3, 4 (as today) |
| `--checker-tag` | verify.sh's `TAG` (checker-v6), the tag `verify_compare.py` already checks the verdict records against; `report.json`'s `evidence.checker_tag` must then say the same, which the byte check covers |
| `--subjects` | **new column 5**: `docs/evidence/T-04c/subjects.json` for all eight |
| `--timeline` | **new column 6**: the folder, or `-` for none (F2's three; `-` for the other five) |
| the generator | **new column 7**: the full 40-hex commit |

  A line becomes, for example (one line in the file):
  `docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z M1,M2,M3,M4,M5
  docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z docs/evidence/T-04c/reports/matrix-logblock-20261117T223608Z
  docs/evidence/T-04c/subjects.json docs/evidence/T-04c/timeline/matrix-logblock-20261117T223608Z
  2d1e7d0544f8d21e44c388bc6be3bab9e8e84b4e`.
  verify.sh refuses a line (exit 2, "bad line") with fewer or more than 7 fields, a subjects path that is not a
  file, a timeline that is neither `-` nor a folder, or a generator that is not 40 lowercase hex, not a commit of
  this clone, or not an ancestor of HEAD.
- **The records it reads are the checkout's (stricter; Q4).** The clone holds the generator commit's copies. So the
  check also requires this checkout's copies of the run folder, the verdict folder, the subjects file, the timeline
  folder and the report's earlier committed record (`comparison.path`, when its kind is `earlier`) to be byte-equal to
  the generator commit's, file by file (the same file names, every regular file, no symbolic link). Without this, a
  record edited here would not be read by the regeneration. Today all 35 are `same` (1.4). The earlier records are
  also the same at both commits: 7 of 7 (`git diff --quiet <commit> -- <comparison.path>`, section 9, C9). The
  eighth report, the T-03c run's, compares with the owner's baseline, which the generator reads from git at the tag,
  not from a file.

## 2. The design (scope items 2, 3, 5)
### 2.1 A new helper, `host/verify_report.py` (not a CHECKER_PATHS file, F7)
`verify_report.py RUN_DIR ROWS NEW_MATRIX_JSON VERDICT_DIR REPORT_DIR SUBJECTS TIMELINE|- GENERATOR TAG WORK_DIR`,
positional like `verify_compare.py`. It prints one line and exits 0 when everything below holds, 1 when anything
differs, 2 for unreadable arguments. It writes only under WORK_DIR (verify.sh's `$T/gen`). Its git calls go through
`src_stamp` (no replacement objects, no system or global config, every `GIT_*` refused, R42/R43).
1. **The clone:** `WORK_DIR/<generator>/repo`, made once per generator commit in one verify.sh run and reused by the
   next run that names the same commit.
2. **The text check (scope item 3):** it deletes the clone's `REPORT_DIR/report.md` and `report.json`, then runs the
   clone's `host/run_report.py` with F2's inputs and `--out REPORT_DIR`, under verify.sh's `-B` interpreter
   (`sys.executable`), with stdin from /dev/null and a timeout. If it refuses, the check is DIFFERENT and names the
   refusal's last line. Otherwise the checkout's two files must be byte-equal to the regenerated ones. A difference
   names the file: for report.json, the first key paths that differ (at most 5); for report.md, the first line number
   that differs and the `### <row>` section it is in (A3: "naming ... the report file"). Then the record equality
   of 1.5.
3. **The verdict check (scope item 2),** on the checkout's `report.json` against NEW_MATRIX_JSON (the checker's cells
   made here, verify.sh step 2):
   - `verdicts[].row` must be exactly the listed rows, in order;
   - for every listed row and every rule in that row's cells here or in the report, the report's `verdict` must
     equal `word(cell)`. `word()` is imported from `host/verify_compare.py` (the checker's rule: "does not apply"
     exactly when the verdict is None). A rule on one side only is a difference ("none" on the other);
   - each row's `run_scope` must equal the regenerated report's;
   - the run's scope sentences, the report's `first_lines` (Q3), must equal the regenerated report's, line by line.
   Each difference is named, e.g. `M5 K1: report.json says PASS, here FAIL`, or `M5 run scope: report.json says "No rule
   broken in this run.", made again "No run-scope statement: K1 FAIL, K2 FAIL."`, or `opening line 5 differs`.
   Opening lines are named by number only, because they quote the checker's sentences, which say "tick" (R153).
4. **Its line:** `report verdicts EQUAL|DIFFERENT [..]  report text EQUAL|DIFFERENT [..]  (made again by run_report.py
   of 2d1e7d0)`.

### 2.2 verify.sh (scope item 5)
- **Per run:** after its three steps, a fourth: the helper above, printed on its own line under the run's line,
  indented by two spaces. The run's existing line keeps its exact form, so the tests that match it stay unchanged.
  A run whose report check fails counts as differing: exit 1, and the summary's reason says
  `its report states verdicts or scope sentences that are not the checker's here` and/or `its report files are not what
  run_report.py of <commit> makes from the committed records`.
- **The summary** (no claim word, "cycle" never "tick"; the existing phrases stay): `Every run's records passed the
  evidence check, every verdict equals its committed record, every report states the checker's verdicts and scope
  sentences, every report.md and report.json is byte for byte what run_report.py (of the commit the run list names)
  makes from the committed records, and every replay gave the SAME plant trace.`
- **The header comment and `--help`** list step 4, the three new columns, the clone in the temporary folder and its
  size. The README is not changed (T-04f). No existing check is removed or loosened: the a6, cell and replay steps
  and their lines are as today.
- `host/verify_compare.py` is not changed.

## 3. Tests (scope item 4) and red/green
### 3.1 The new test file, `tests/host/test_t04e_verify_reports.py`
Every case runs `verify.sh` as `test_verify_sh.py` does (cleared environment, test HOME and TMPDIR, the TMPDIR empty
afterwards). A case that mutates a report works on a **scratch clone** (`git clone --shared` of the repository under
`build/verify-test-t04e/`, with this tree's verify files copied in when they differ from HEAD). It mutates the file in
place at its committed path, so the run list's paths stay the committed ones, and it never touches tracked evidence.
The one-run list is that run's line from the clone's own `docs/verify-runs.txt`. So on the base commit, the cases run
the base verify.sh with the base list format, and they fail there for the reason they name, not for a "bad line".
The tag comes first in each failure message (the T-04c lesson).

| Test | Mutation (scratch clone) | Expect (green) | On the base commit (red) |
|---|---|---|---|
| T1 (Codex, card) | logblock `report.json`: M5 K1, K2 verdict PASS and sentence `PASS: no rule broken in this row.`; M5 `run_scope` `No rule broken in this run.`; written as Codex did (`json.dumps(sort_keys=True, indent=2)`) | exit 1; `M5 K1: report.json says PASS, here FAIL`, the same for K2, `M5 run scope`, `report text DIFFERENT [report.json: ...]` | exit 0, `verdicts EQUAL` |
| T2 (Codex, card) | logblock `report.md` line 84: `- K1 No contact: **FAIL**.` to `**PASS**` | exit 1; `report verdicts EQUAL`, `report text DIFFERENT [report.md: line 84, ### M5]` | exit 0 |
| T3 (card) | logblock `report.json`, a byte edit of one string: M5's `run_scope` to `No rule broken in this run: this scenario, these faults, these assumptions.` | exit 1; `M5 run scope: ...`; `report text DIFFERENT [report.json: verdicts[4].run_scope]` | exit 0 |
| T4 (card) | none: the committed `docs/verify-runs.txt`, run in the repository itself (read-only) | exit 0; 8 runs, each run line `a6 PASS ... verdicts EQUAL  replay SAME` and its report line `report verdicts EQUAL  report text EQUAL` | no report line: fails `T4: no report check for <run>` |
| T5 (opening lines) | logblock `report.json` byte edit: first line 5, `A PASS says only that no rule broke in that row of this run.`, changed | exit 1; `opening line 5 differs` | exit 0 |
| T6 (rule and row sets) | logblock `report.json`: M5's K5 entry removed; a second copy with the M5 row removed | exit 1; `M5 K5: report.json says none, here does not apply`; `report rows ...` | exit 0 |
| T7 (records) | logblock's committed checker row report `verdicts/<run>/M5.md`: one sentence changed (stricter, Q4) | exit 1; `report text DIFFERENT [input ...M5.md is not 2d1e7d0's]` | exit 0 |
| T8 (the generator column matters) | a run-list line naming HEAD as the generator | exit 1; `report text DIFFERENT` (today's generator adds `device_use`) | exit 2, `bad line`: the base has no such column, so it fails (not A01's reason, but the feature missing) |
| T9 (a refusing generator is never PASS) | logblock's line with `-` as the timeline | exit 1; `report text DIFFERENT [run_report.py of 2d1e7d0 refused: ...no --timeline...]` | exit 2, `bad line`, as T8 |
| T10 (bad lines) | a 4-field line; a generator `2d1e7d0` (short); a commit not in the clone; a timeline that is not a folder | exit 2, `bad line` naming the field | the 4-field line gives exit 0 (fails); the others exit 2 without the field's name (fail) |

T1, T2, T3 and T4 are the card's. T5, T6, T7 and T9 each show one condition of the checks failing once (the T-01
M5 lesson). T7 and T10 test the stricter parts I added.

### 3.2 Existing tests that change, each with its reason (CLAUDE.md: no expected output changes without one)
- `tests/host/test_verify_sh.py`, `LINE` and `copied()`'s line: the three new columns (the run list's format
  changes; a 4-field line is now a bad line).
- `test_the_unchanged_copy_gives_same`: its copied report is in another folder and is a hand-written JSON naming
  the copy, so it can't be what `run_report.py` makes. It will expect exit 1, with `replay SAME`, `verdicts EQUAL`
  and `report verdicts EQUAL` as today's test does, and `report text DIFFERENT` as the only difference named. The
  check it is a control for (the replay) is unchanged. This is not a weaker test; verify.sh refuses more. Q5 gives
  the alternative.
- `test_writes_nothing`: `NEW_FILES` gains `host/verify_report.py`. The test already hashes the scratch clone,
  `.git` included, and checks that TMPDIR is empty, so it covers the generator clone in `$T`.
- No other test changes. `test_t04c_report.py`, `test_t04c_replay.py` and `test_t04c_inconclusive_cells.py` don't
  run verify.sh (UNVERIFIED until the green suite; I'll list any that fail).

### 3.3 Red, then green (both from clean clones; CLAUDE.md, A1)
- **Red** (`red.sh` into `red.txt`): a fresh `git clone` of the base commit (the plan commit; its code is `5f0d3aa`'s)
  under `build/T-04e/red/`, with only the new test file copied in. It runs that file there (`unittest discover -s
  tests/host -p test_t04e_verify_reports.py`) and records each test's failure. I check each one fails for its named
  reason, not for a harness fault. Following the T-05 lesson, I first try the harness on the base code.
- **Green** (`green.sh` into `green.txt`): a fresh clone of the fix commit, running the new file and
  `test_verify_sh.py`. Then the full suite in the checkout.
- **A3's record** (`a3.py` into `a3.txt`): the mutations of T1, T2 and T3 (imported from the test file, so they are
  the same code) on a scratch clone, with verify.sh's whole output for each, on the base commit (exit 0) and on the
  fix (exit 1). Every script is drafted under `build/`, tried once, run, then copied into this folder. No tracked
  file is edited while any of them runs.

## 4. Files this card changes (after the OK)
- New: `host/verify_report.py`, `tests/host/test_t04e_verify_reports.py`, and the evidence in `docs/evidence/T-04e/`.
- Changed: `verify.sh` (step 4, the line check, the summary, the header and `--help`); `docs/verify-runs.txt` (three
  columns; its comment lines updated); `tests/host/test_verify_sh.py` (3.2); `locks/card` only if Q6 says so.
- Not changed: `checker/`, every CHECKER_PATHS file, `host/verify_compare.py`, `host/run_report.py`, thresholds,
  every committed run, verdict record and report, `tests/baseline/`, the README.

## 5. Sequencing and commits (card Sequencing 2; the suite before every commit, read, then a separate commit by path)
1. This plan, with item 1's measurement and today's suite: commit `T-04e plan`. Hand-off; **stop**.
2. After the OK: the new test file and `red.txt`. The suite fails there only in the new file's tests, each for its
   reason, and that is recorded (P-01b lesson: if `make host-test` stops early, the later folders are run directly).
   Commit.
3. The fix: `host/verify_report.py`, `verify.sh`, `docs/verify-runs.txt`, `test_verify_sh.py`; `green.txt`; A2's
   `verify.txt` (`./verify.sh --evidence-only` on the unmodified tree); `a3.txt`; A4's `freeze-check.txt`. The suite,
   then commit.
4. The report (`report.md`, WORKFLOW template), A6's `git show --name-only` of each builder commit, the suite: commit.
   Hand-off.

## 6. Acceptance mapping
| | How it will be shown |
|---|---|
| A1 | `red.txt`: the new tests on a clean clone of the base commit, each failing for its named reason (3.1's last column) |
| A2 | `verify.txt`: exit 0, 8 runs, each `a6 PASS`, `verdicts EQUAL`, `report verdicts EQUAL`, `report text EQUAL`, `replay SAME` |
| A3 | `a3.txt`, and T1-T3 in the suite: `--runs <one-run list>` exits 1 naming the row and rule, or the report file |
| A4 | `freeze-check.txt`: `checker_v7_changed_files=0` |
| A5 | `make host-test`, `make hero-test`, exit 0, outputs kept |
| A6 | `git show --name-only` of each builder commit, checked against CHECKER_PATHS, `tests/baseline/` and the evidence of runs, verdict records and reports |
| A7 | The owner runs the baseline gate (`d416d11`). F6: none of its 19 guarded files is changed. UNVERIFIED until the owner runs it |
| A8 | `docs/evidence/T-04e/report.md` |

## 7. Questions for the lead (each with my recommendation; I proceed with the recommendation only after the OK)
- **Q1 The generator commit for the eight reports.** Recommend `2d1e7d0`: the reports' own commit, the card's example,
  and it makes them byte for byte. The alternative is `9486ffa`, which also gives 8 of 8 SAME and is the generator
  with 12.4's cell rule. Either way, the verdict check applies the checker's rule (`word()`) on its own.
- **Q2 The run list's three new columns** (subjects, timeline or `-`, generator commit). Recommend the columns: the
  timeline needs one anyway (F2), and naming the commit keeps the line reviewable. The alternative is to derive the
  generator from `git log -1 -- <report files>`, which also gives `2d1e7d0` today and needs no column, but depends
  on history. A column can't name the commit that adds it, so a future report would be committed first and its
  run-list line in a later commit.
- **Q3 "The run's scope sentence"** (card item 2). I read it as the report's opening lines (`first_lines`: "FAIL in
  1 of 5: ...", "PASS in the other 4 of 5: ...", "A PASS says only that no rule broke in that row of this run."),
  compared line by line with the regenerated ones, beside each row's `run_scope`. If the lead means only the rows'
  `run_scope`, T5 goes.
- **Q4 The record check (stricter, not asked for):** the listed records in this checkout must be byte-equal to the
  generator commit's (1.5, T7). Recommend keeping it. Without it, a record edited only here would not show in the
  regenerated report.
- **Q5 `test_the_unchanged_copy_gives_same`** (3.2). Recommend changing its expected exit from 0 to 1, with the
  report text named as the only difference. The alternative is to rebuild the replay red case on an in-place
  scratch clone, where the unchanged clone gives exit 0. That is more change to an existing test.
- **Q6 `locks/card`** reads `T-04d` (F10). The plan commit can't change it (NEXT 14: only the plan and its evidence).
  Recommend that I set it to `T-04e` in step 2's commit, if the lead says so; nothing in this card reads it.
- **Q7 Space.** The generator clone needs about 390 MB in the temporary folder for each run of verify.sh (F9). On a
  machine whose /tmp is in memory, that is memory. Recommend a full checkout, with the size said in `--help`. A
  sparse checkout of the paths the generator reads is smaller, but a path left out would make a false DIFFERENT
  (it fails closed).
- **Q8 Which verdicts the report is made again from.** The card's Goal says "from the committed records"; R226 says
  "regenerated from those verdicts" (the cells made here). Recommend the committed verdict folder (the card, and
  T-04c's own input), with item 2 comparing every stated verdict with the cells made here. The alternative feeds
  the checker's files made here into the clone instead. Today it gives the same bytes (F11), but it would tie the
  text check to the checker's bytes on each host, which R152 kept as information only (`matrix.json bytes ...`).

## 8. Assumptions, risks, UNVERIFIED
- The effort setting of this session (the card names xhigh): UNVERIFIED (section 0).
- That `run_report.py` of `2d1e7d0` makes the same bytes on another host (another Python, git or gcc version): measured
  only on this WSL host (Python 3.12.3, git 2.43.0, gcc 13.3.0). The report's docstring says "made twice, or from a
  second clone, the bytes are the same". Another host: UNVERIFIED. If it differs, verify.sh says DIFFERENT (it fails
  closed), not PASS.
- A shallow clone lacks the generator commit. verify.sh then exits 2 ("bad line ... not a commit of this clone"),
  as it already needs a full clone with tags for a6.
- `git clone --shared` from a checkout that itself uses alternates (the tests' scratch clones): it worked in the
  measurement (clones of this checkout); a clone of a scratch clone: UNVERIFIED until the tests run.
- Which tests the run list's new format affects: of `tests/`, only `tests/host/test_verify_sh.py` names
  `verify.sh` or `verify-runs` (section 9, C8). The `docs/evidence/*/tools` folders that `make host-test` also runs
  name neither. Anything else: none known in what has been searched.
- Committed scripts of earlier cards that run verify.sh or read the run list: `docs/evidence/T-04c/acceptance-checks.sh`,
  `verify-clean-clone.sh`, `verify-red-case.sh` and `docs/evidence/T-04d/recheck_r165.py` (C8). The suite doesn't run
  them. They are records of their cards' closes, and per R201 a later card may break them. `verify-red-case.sh` writes
  a 4-field line, which T-04e's verify.sh refuses (exit 2). I don't change them; the report will list them.
- Q3's reading of the card.
- The time verify.sh will take: today 13 s for the eight runs, plus about 1 s per clone and 0-1 s per report made
  again (F9). Estimated, not measured: UNVERIFIED until A2.

## 9. The commands behind sections 0 and 1 (repository root; every `GIT_*` unset where Python or git runs a check)
- C1 `build/T-04e/measure.sh today|2d1e7d0|9486ffa > build/T-04e/measure-<which>.txt 2>&1` (then copied here, with
  the script, `first_diff.py` and the run-1 and run-2 records). Exits: today 1 (0 of 8 SAME), `2d1e7d0` 0,
  `9486ffa` 0.
- C2 `./verify.sh --evidence-only > build/T-04e/verify-base.txt 2>&1` (exit 0, 13 s, appended to the file).
- C3 `git log -1 --format=%h -- <report folder>/report.md <report folder>/report.json`: `2d1e7d0` for the logblock
  report; `git log --oneline -- docs/evidence/T-04c/reports`: the last change is `2d1e7d0`.
- C4 `git log --oneline 2d1e7d0..HEAD -- host/a6_check.py host/evidence.py host/ktrace.py host/replay.py
  host/src_stamp.py docs/evidence/T-04c/subjects.json docs/evidence/T-04c/verdicts docs/evidence/T-04c/timeline
  docs/evidence/T-05/timeline docs/evidence/T-04b/verdicts docs/evidence/T-04b/runs docs/evidence/T-03c/runs
  docs/evidence/T-05/runs tests/baseline`: `bc432c2`, `d416d11`, `f60f2b5`, `a62120b`. Of these, only `f60f2b5` and
  `bc432c2` touch a generator file (a6_check.py, ktrace.py). `a62120b` adds another run's verdicts
  (`lab-20261118T222336Z`, not listed), and `d416d11` is the owner's baseline.
- C5 for each run: `diff <committed report.md> build/T-04e/regen/today/<run>/report.md`: every removed line is the run
  gate row (1 per run); every added line is that row or a `- Devices used (simd ...` line (12, 3, then 6 for each
  matrix run); 0 other lines.
- C6 `git show d416d11:tests/baseline/verdicts.json` keys of `guarded` (F6); `python3 -I -B host/freeze_check.py .
  T-04e` (F7).
- C7 `git clone --quiet --shared --no-checkout` and `checkout 9486ffa` under `build/T-04e/clonetime`, timed, then
  `du -sh --exclude=.git` (F9); `git ls-tree -r -l <commit>` totals.
- C8 `grep -rln "verify-runs\|verify\.sh" tests/`: `tests/host/test_verify_sh.py` only. The same over
  `docs/evidence/*/tools`: nothing. With `--include=*.sh --include=*.py` over `docs/evidence`:
  `P-01/audit.sh` (a grep over `verify.sh` text), `T-04c/acceptance-checks.sh`, `T-04c/verify-clean-clone.sh`,
  `T-04c/verify-red-case.sh`, `T-04d/recheck_r165.py`, and this card's two measurement scripts. To be rerun when building.
- C9 for each report: `comparison.kind` and `comparison.path` from its `report.json`, then `git diff --quiet <commit>
  -- <path>` for `2d1e7d0` and `9486ffa`: 7 `earlier`, all `same` at both; 1 `baseline` (the T-03c run).
- C10 `build/T-04e/here_vs_committed.sh > build/T-04e/here-vs-committed.txt 2>&1` (F11; exit 0; copied here with
  run 1's script and output, exit 1).
- C11 The suite at HEAD `5f0d3aa`, with this folder in the tree (untracked): `timeout 1500 make host-test`, then
  `timeout 600 make hero-test`. Run 1 (`suite-plan-run1-host.txt`, `suite-plan-run1-hero.txt`) ran before this
  plan's last edits and before F11's files. `make host-test` exit 0: `host-test: PASS (1368 tests, 0 skipped)`, then
  the tools folders P-01 56, P-01b 35, P-01c 31, SP-01 62, T-04b 42, T-04d 7, each PASS with 0 skipped. `make
  hero-test` exit 0: `hero-test: PASS (56 tests, 0 skipped)`. `test_checker_baseline_gate` passed, so there was no git
  clone fault to record as P01c-W1 (R262). Run 2 is the same commands on this commit's final tree. Its output files
  and `suite-plan.txt`, its summary, were written after it ran.
