## T-04f report: the docs match the lab (README status, Where QNX is, Build and run; controller guide, trace format, device contract, isolation, build chain)

Card `docs/tasks/T-04f.md` (R235, widened by R292; plan ruling R293, stop-A7 ruling R294, A7 rulings R295 and R296).
NEXT 33-38 in three sessions: NEXT 33 (the plan) in one, which auto-compacted after the plan commit and before its
hand-off (R293); NEXT 34-35 in a fresh one (compaction: none through the stop-qf2 hand-off; it auto-compacted after
that hand-off, and NEXT 36, printed there, was not started); NEXT 37-38 in a fresh one (this session; compaction:
none). Builder: Opus 5.5 (`claude-opus-5-5`) at the card's effort, high (the effort setting can't be read from inside a
session: UNVERIFIED). Start commit `bc407d7` (holds R291-R292). Not pushed, not tagged. The builder ran no QEMU and used
no network; the owner's two A7 runs ran QEMU through `make lab`, on the owner's computer.

No code file, `docs/checker-rules.md`, CONTEXT.md, threshold, committed run, verdict, report or `tests/baseline/` file
was changed. One committed record's tool was changed, by ruling: T-04b's `package_check.py` (R294 QF2, section F2).

| Step | Commit | Exit code | Result |
|---|---|---|---|
| Plan (NEXT 33) | 4931724 | suite 0 | `plan.md`: the change list (R1-R8, C1-C11, T1-T4, D1, I1, B1-B10 and five plain-word changes), the README drafts, a7's design, Q1-Q11 |
| Ruling R293 (lead) | e7ed3ae | - | plan accepted, with the pins column (Q2), two status-block conditions and a7.sh read first |
| Edits (NEXT 34) | 1d3b261 | suite 0 | README (status, Where QNX is, Build and run), trace-format T1-T4, isolation I1, build-chain B1-B10, `locks/card` = T-04f; C1-C11 and D1 held back (F2) |
| Stop A7 (NEXT 34) | 909dd0d | suite 0 | finding F2 and QF2; `a7.sh` (`4263c95f…`), its branch record and sandbox trial (steps 1, 3-6 PASS) |
| Ruling R294 (lead) | 88b4837 | - | 1d3b261 accepted; QF2 (a); QA1 (4 GiB memory floor); QA2 (copy A7's lab run); a7.sh approved after QF2 |
| QF2 (NEXT 35) | 1dd684d | suite 0 | `package_check.py` reads each copied file at its package's fixed commit; test P1-P4 red, green, mutant; C1-C11 and D1 applied |
| Stop QF2 (NEXT 35) | 29b5df1 | suite 0 | `stop-qf2.md` |
| Owner's A7 run 1 | (owner, at 29b5df1) | 1 | `A7 FAIL`: step 4 `make host-test` exit 2 (101 failures) after step 2 loaded the SDP; steps 1-3, 5-8 exit 0 |
| Ruling R295 (lead) | 3fea79e | - | QF2 accepted; cause: the README's order; fix: host steps first, one sentence, a7.sh follows |
| Order fix (NEXT 37) | dd269ae | suite 0 | README's new order and sentence; a7.sh rows and order (`89259ca9…`); A7 run 1 kept as `a7-run1/`; `copy_a7_run.py` |
| Stop a7b (NEXT 37) | f5b5a40 | suite 0 | `stop-a7b.md`; trial at dd269ae steps 1-4, 6 PASS |
| Ruling R296 (lead) | 073e90d | - | dd269ae, f5b5a40 and the a7.sh diff approved; A7 run 2 PASS |
| Owner's A7 run 2 | (owner, at f5b5a40) | 0 | `A7 PASS`: steps 1-8 exit 0 |
| This report (NEXT 38) | this commit | suite 0 | `a7/` (run 2, copied), `verify-close.txt`, A1 locator and its control, A2, A3, A5 at the close, this file |

### Acceptance
- **A1 PASS**: `env -i HOME="$HOME" PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-04f/a1_lines.py 073e90d` ->
  `a1_lines rows=58 all found once`, `locks/card 'T-04f\n'`, exit 0 (`a1-close.txt`). The locator (`a1_lines.py`, new
  in this commit) holds one fragment of each change-list row's new text and reads each file at the given commit with
  `git show`; it prints where each row is. Where each row is, as committed (from `a1-close.txt`; README.md, the five
  docs and `locks/card` are the same at this report's commit, which adds only `docs/evidence/T-04f/` paths, A5):
  - README.md: R1 the status block 8 (items 1-10, 9-45); R2 11; R3 33 (item 7); R4 "Where QNX is" 62, its rows 68-80,
    the resource managers 68, `secpol_resmgr_attach()` 69, `secpol_check_permission()` 70; R5 83 (version 4) and 84
    (card reports); R6 88; R7 "Build and run" 94, the path rule 107, `make -p` 110, the R295 sentence 113, the table
    117-126 with R293 Q2's column (117), host-test at row 2 (120), the SDP at row 5 (123), `make a6-check` at row 8
    (126); R8 54 (the QEMU package) and 56 (GNU make).
  - `docs/controller-guide.md`: C1 5; C6 22; C2 33; C3 42, 44, 50; C4 60 (F1) and 64 (F5); C5 63 (F4); C7 66; C8 76;
    C9 79; C10 91; C11 96.
  - `docs/trace-format.md`: T1 169; T2 170; T3 179; T4 200. `docs/device-contract.md`: D1 161. `docs/isolation.md`:
    I1 48.
  - `docs/build-chain.md`: B1 6; B2 18; B3 25 and 80; B4 28; B5 36; B6 42 and 44; B7 46; B8 69; B9 120; B10 131-132;
    the plain-word changes 53, 72, 130, 140, 149.
  Control: the same locator at the plan commit 4931724 finds **0 of the 58 rows** and `locks/card 'T-01f\n'`, `a1_lines
  rows=58 FAIL`, exit 1 (`a1-control-plan.txt`), so each fragment is new text. Each row's "Shown by" (plan.md section
  1) names the file, line or record behind its words; a fragment being found shows where the row is, not that it is
  true. The lead reads them at the close check (A1). The plan-text changes I made while writing (stop-a7.md section 1,
  "Changes from the plan's text") were accepted as recorded by R294.
- **A2 PASS**: `grep -n -w -i -E 'ticks?|independent checker' README.md docs/controller-guide.md` -> README.md none;
  `docs/controller-guide.md` 60-63 and 76 only, exit 0 (`a2-close.txt`; the same hits as `a2-qf2.txt` and
  `a2-a7b.txt`, compared by `diff` past the header). Each remaining hit, and why it stays:
  - 60, 61, 62: the record forms `FAULT <tick> F1`, `FAULT <tick> F2`, `FAULT <tick> F3`, quoted as the trace writes
    them (`docs/trace-format.md` 43-45, 77-78).
  - 63: `--at-tick` (the runner's option, a command), `FAULT <tick> F4 at_tick=<n>` and `DENIED <tick> ...`, quoted
    records (`docs/trace-format.md` 42, 46, 77, 79).
  - 76: `[--fault F2|F3|F4 --at-tick N]`, the runner's command line (`target/runner/runner.c` 182-183).
- **A3 PASS**: `env -i HOME="$HOME" PATH=/usr/bin:/bin python3 -I -B host/freeze_check.py . T-04f` -> `checker_v7=
  d416d11eb5cc2b6a2f17625928207ded5acaa909`, `checker_v7_changed_files=0`, exit 0, at the close tree
  (`freeze-close.txt`); the same at the edits, QF2 and a7b trees (`freeze-edits.txt`, `freeze-qf2.txt`,
  `freeze-a7b.txt`).
- **A4 PASS**: `make host-test` and `make hero-test` exit 0 before each builder commit, in the builder's sandbox:
  `host-test: PASS (1560 tests, 0 skipped)` and PASS for each `docs/evidence/*/tools` folder (7 before QF2's test
  folder, 8 after), `hero-test: PASS (56 tests, 0 skipped)` (`suite-plan*.txt`, `suite-edits*.txt`, `suite-stop*.txt`,
  `suite-qf2*.txt`, `suite-qf2-note*.txt`, `suite-a7b*.txt`, `suite-a7b-note*.txt`, `suite-report*.txt` for this
  commit). In A7 run 2 the owner's fresh clone gave the same totals at f5b5a40 (`a7/a7-log/step2.txt`,
  `step3.txt`). No test's expected text changed (scope 5); one test was added, beside T-04b's tools
  (`docs/evidence/T-04f/tools/test_t04f_package_check.py`, P1-P4, R294).
- **A5 PASS**: for each builder commit, `git show --name-only --format= <commit>` against README.md, the five docs,
  `locks/card` and `docs/evidence/T-04f/` (`a5-close.txt`): 4931724, 1d3b261, 909dd0d, 29b5df1, dd269ae and f5b5a40
  outside: none; 1dd684d outside: `docs/evidence/T-04b/tools/package_check.py` only, which R294 adds to A5's list for
  QF2's commit. This commit: `docs/evidence/T-04f/` paths only (`git diff --cached --name-only` before the commit).
- **A6 PASS**: this file, per the WORKFLOW template.
- **A7 PASS on the second run** (R296). Both runs, by the owner, in the Ubuntu terminal app, with `a7.sh`, on fresh
  clones of this repository on the owner's computer (Ubuntu 24.04.5 under WSL2, QNX SDP 8.0, QEMU x86_64 with TCG):
  - **Run 1: `A7 FAIL`** (2026-11-26, `bash ~/dev/crashlab/docs/evidence/T-04f/a7.sh ~/dev/crashlab ~/t04f-a7`, a7.sh
    `4263c95f…` at 29b5df1; records `a7-run1/`, the home folder as `~`). Steps 1, 2 (the SDP), 3 (`make
    check-prereqs`), 5, 6, 7 and 8 exit 0; `make lab` `COMPLETE`, `TESTS total=15 pass=15 fail=0 inconclusive=0`
    (`a7-run1/run/`); **step 4 `make host-test` exit 2**, `host-test: FAIL (101 failures, 0 errors)`, every failure a
    scratch-repository build test, the first one's text `build_tools: refusing: the make running this Makefile is
    ~/qnx800/host/linux/x86_64/usr/bin/make, neither /usr/bin/make nor the SDP's make (<QNX_HOST>/usr/bin/make)`
    (`a7-run1/a7-log/step4.txt` 1711). Cause (R295): the README ran the host tests after loading the SDP; the scratch
    helper's builds find `make` on PATH (`tests/host/scratch_repo.py` 249-250, 286), the real SDP's then, and make-id
    refuses it because their `QNX_HOST` is the fake SDP. T-01d had recorded the fact (`docs/evidence/T-01d/stop-a5.md`
    68-69). Fixed in dd269ae (README order and sentence; a7.sh rows and order), R295.
  - **Run 2: `A7 PASS`** (2026-11-27, a new terminal without the SDP, `bash ~/dev/crashlab/docs/evidence/T-04f/a7.sh
    ~/dev/crashlab ~/t04f-a7b`, a7.sh `89259ca9…` at f5b5a40; records `a7/`, copied by `copy_a7_run.py`). Its lines
    (`a7/a7-log/a7.txt`):
    ```
    A7 1 exit=0 expected=0 PASS
    A7 2 exit=0 expected=0 PASS
    A7 3 exit=0 expected=0 PASS
    A7 4 exit=0 expected=0 PASS
    A7 5 exit=0 expected=0 PASS
    A7 6 exit=0 expected=0 PASS
    A7 7 exit=0 expected=0 PASS
    A7 7 record: new lab run folders: 1
    A7 7 record: run docs/evidence/T-04f/runs/lab-20261127T022339Z
    A7 7 record: result.txt status=COMPLETE
    A7 7 record: serial.log TESTS total=15 pass=15 fail=0 inconclusive=0
    A7 8 exit=0 expected=0 PASS
    A7 PASS
    ```
    Step 2 `host-test: PASS (1560 tests, 0 skipped)` and the 8 tools folders, with `/usr/bin/make` 4.3 (the SDP not yet
    loaded); step 3 `hero-test: PASS (56 tests, 0 skipped)`; step 4 `PASS 117, FAIL 10, INCONCLUSIVE 0`, exit 0; step 7
    built with the SDP's make (`make_source=sdp com.qnx.qnx800.host.linux.x86_64.build.thirdparty
    0.0.1.00282T202404151301L`, `a7/a7-log/step7.txt`) and `qemu-run: COMPLETE (end marker seen; guest shut QEMU down;
    all dumps match the manifest)`; the run's 15 `TEST` lines C1-C9, L1-L3, D1, I1, I2 each PASS (`a7/run/serial.log`);
    step 8 `A6 PASS (1 run(s) checked, 0 failed)` (`a7/a7-log/step8.txt`; its report `build/a6/a6.txt` in the clone is
    `a7/a6.txt`, SHA-256 `dc1504b6…`, the same before and after the copy). The lab run (`a7/run/`) is the README's
    `make lab` row's record (R294 QA2); it is not added to `docs/verify-runs.txt` and is not a verdict record.
  So the README's eight commands, in its order, on a fresh clone, each ended with exit 0 as its "It ends with" column
  says, in emulation, on the owner's computer, under the assumptions below. a7.sh judges exit statuses only; the
  `TESTS` line and the `COMPLETE` status are the lab's own records, printed for information.

The copies. `env -i HOME="$HOME" PATH=/usr/bin:/bin python3 -I -B docs/evidence/T-04f/copy_a7_run.py ~/t04f-a7b
lab-20261127T022339Z docs/evidence/T-04f/a7` -> `copy_a7_run: files=22 scan=clean (home path, login name as a word)`,
exit 0; `a7/copy.txt`: `files=22 a7-log=9 run=13 run_byte_identical=13`, every file's source and copy SHA-256 (the home
folder replaced 6 times, in steps 1, 5, 6 and 7). Run 1, the same tool into `a7-run1/` (dd269ae): `files=22`,
`run_byte_identical=13`, 158 replacements. The source counts were listed for this report: `ls ~/t04f-a7b/a7-log | wc
-l` 9, `find ~/t04f-a7b/crashlab/docs/evidence/T-04f/runs/lab-20261127T022339Z -type f | wc -l` 13.

`verify-close.txt`: `env -i HOME="$HOME" PATH=/usr/bin:/bin TMPDIR="$TMPDIR" LANG=C.UTF-8 ./verify.sh --evidence-only` at
073e90d (with `a7/` untracked in the tree), exit 0, `PASS 117, FAIL 10, INCONCLUSIVE 0 (does not apply 88)`, checker-v6
comparison record, run list SHA-256 `c4a29c69…`. Both files are 3422 bytes, and the two are identical past line 1, the
commit (`diff`, no output), so the README's status item 8 keeps its numbers (plan section 2.1: the block takes the
close's numbers only if they differ).

### Findings
- **F1 (R293 Q5): build-chain.md said every other command-line variable is refused; nine are not.** The Makefile assigns
  nine names (lines 22-33, its parse-time flag check) before make-caller lists the caller's, so their command-line
  values are replaced unused and not refused. Corrected in build-chain.md (B5, line 36); the Makefile change (list the
  caller's names first) is carried to the next build-chain card, low.
- **F2 (stop A7, QF2): two scope docs were pinned, byte for byte, by a committed agent package's check.**
  `docs/evidence/T-04b/tools/package_check.py` compared the contract-only package's copies of
  `docs/controller-guide.md` and `docs/device-contract.md` with the working tree, so any edit to them failed
  host-test (`f2-red.txt`). C1-C11 and D1 were held back (`proposed-c-d.diff`) until R294's QF2 (a).
  **The changed T-04b tool (R294, 1dd684d):** each copied file is compared with its source at the package's commit, a
  fixed full hash per package in the tool (ai-scene `80ea206`, contract-only `52027b5`, with the reason in a comment),
  read with `git show`, GIT_* removed; the folder still equals its committed listing. New test
  `docs/evidence/T-04f/tools/test_t04f_package_check.py` P1-P4: red on the old tool (P1, P3, P4), green after, and a
  mutant fails P2 and P4 (`qf2-redgreen.txt`). This is a change to a closed card's record script with the reason
  (R201); a package made by a later card names its own commit (R294).

### Carried (for later cards; none is done in this card)
- **The scratch helper and the SDP (R295, low, the next build-chain card):** the helper always starts the parent make as
  `/usr/bin/make` and keeps the real SDP's PATH entries and `QNX_*` values out of its builds, so `make host-test` passes
  whatever the caller's terminal holds. Until then, the README's order is the rule.
- **The Makefile's early names (R293 Q5, F1, low):** list the caller's command-line names before line 22.
- **R293 Q6:** `tests/host/test_runner_source.py` 12 and 87 give the same stale reason trace-format line 199 gave ("simd's
  ctl and log open handlers refuse the connects") in a docstring and a failure message; the test reads `runner.c`, not
  the docs (outside scope 5).
- **R293 Q8:** README "Results words" lists NOT AVAILABLE (T-01's word) beside the three verdicts: for the V8 README.
- Lead items from R293, named here so they are not lost: Q2 (how a judge's machine meets the git and QEMU pins: the V8
  README / Gate B); Q3 (the "frozen before the fix" sentence waits for the claims review with R193's dates).

Tests: `make host-test` 1560 tests and 8 tools folders (P-01 56, P-01b 35, P-01c 31, SP-01 62, T-01f 3, T-04b 42,
T-04d 7, T-04f 4), 0 failed, 0 skipped; `make hero-test` 56, 0 failed, 0 skipped; before this commit
(`suite-report.txt`, its two files). One test added in this card (P1-P4); none changed.

Tool versions and exact command lines:
- A7 run 2 (`a7/run/env.txt`, `commands.txt`): QNX SDP 8.0.5 (the owner's reading, R17), packages `buildversion:
  com.qnx.qnx800.host.linux.x86_64.gcc (8.0.500)`, tree `8.0.0.00141T202311271501L`; `qcc -Vgcc_ntox86_64` (gcc
  12.2.0); QEMU `8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)` `PINNED`, TCG; host Ubuntu 24.04.5 LTS, Linux
  6.18.58.1-microsoft-standard-WSL2 x86_64; git 2.43.0 (`/usr/bin/git`); GNU Make 4.3 (`/usr/bin/make`, steps 2-4) and
  the SDP's make (step 7, `make_source=sdp`); bash 5.2.21; nodejs v18.19.1. The QEMU line is in `a7/run/commands.txt`
  (`-smp 2 -m 1G -accel tcg -cpu max ... snapshot=on ... -nic none`, `timeout --kill-after=10 1200`).
- Builder: the commands are in each record's first line(s) (`a1-close.txt`, `a2-close.txt`, `a5-close.txt`,
  `freeze-close.txt`, `verify-close.txt`, `a7/copy.txt`, `suite-report.txt`).

Hashes:
- A7 run 2: a7.sh `89259ca90cf1237e740cce16b0d84e350cf8859192f2e0528426591a6157ec26`; source commit f5b5a40; the run's
  manifest `394816387ce8106829c2d8df11b205ecaf916feb33e5ed8a9686940ad0b76267` (`deploy-manifest.sha256`); raw serial log
  `5b622afe6cb2c4217b5b6612e5c0d93719bde2b6d233678c2255cec48ea798bb` (`serial-raw.sha256`), the kept serial.log
  `a445aad4…` (`a7/copy.txt`); tools (`env.txt`): qcc `97beb779…`, ntox86_64-gcc `85d879fc…`, mkqnximage `39089b2b…`,
  mkifs `4c48513a…`, qemu-system-x86_64 `8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854`.
- A7 run 1: a7.sh `4263c95f9aaa550931034ef2176a5fdb15cf1f664f7ab437e656599769844ade`, source 29b5df1; its files'
  hashes in `a7-run1/copy.txt`.
- This card's tools: `copy_a7_run.py` `07e2c3f0…`, `a1_lines.py` `40d9fc2b…`, `a7b_rows.py` `4cda7574…`,
  `a7-branches.sh` `df8a2c96…`; T-04b's `package_check.py` `f09e890f…`, its test `4a43a39e…`. README.md at the close
  `2886e5854d7d628c3dab94ff7f1b73941969d404917c29ea37b180da14540314`; `verify-close.txt` `2c9c7d2f…`.

Commit: this report's commit (not pushed). The card's builder commits: 4931724, 1d3b261, 909dd0d, 1dd684d, 29b5df1,
dd269ae, f5b5a40.

Model / effort used, and any escalation: Opus 5.5 (`claude-opus-5-5`) in all three sessions, high as the card says
(UNVERIFIED from inside a session); no escalation, no subagent in this session.

Assumptions every verdict depends on:
- A7 is the owner's two runs on one computer, in emulation (QEMU x86_64, TCG); a7.sh judges each step by its exit status
  against the README row's "exit 0", and checks each row's command word for word at the source commit.
- The lab's `TESTS` line and `COMPLETE` status are the lab's own records (the checker's verdicts are `verify.sh`'s),
  under the assumptions in that run's records.
- A1's locator shows where each row's text is; whether each sentence is true rests on the record its row names, read
  for the plan and the edits, and read again by the lead at the close.
- The copies (`a7-run1/`, `a7/`) are the owner's files with only the home folder's path changed, and only in the a7 logs.

UNVERIFIED (not run or not checked):
- Any README step on a computer other than this one, and the pins on any other computer (R293 Q2).
- The peak memory of any step (a7.sh checks 4 GiB available before steps 1 and 7 only).
- The effort setting of each session.
- That `a7/run/` passes `make a6-check` again from this repository (it passed in the owner's clone, step 8; the copy
  is byte for byte, `run_byte_identical=13`, but `a6-check` was not run on the copy).

Deviations from the card and open questions:
- R292 widened the card (items 6-8, A7). R294 added `package_check.py` and its test to A5's list for QF2. R295 changed
  the README's step order after A7 run 1. Each by ruling.
- Records added beyond the plan's list, each for a reason: `a7-run1/` (R295), `copy_a7_run.py` (both copies),
  `a7b_rows.py`/`a7b-rows.txt` (the moved rows unchanged), `a7b-branches.txt` with two stricter cases, `a1_lines.py`
  and its control (A1 by machine), `a7/a6.txt` (step 8's untracked report).
- **Open, for the lead:** README status item 7 cites `freeze-edits.txt` (made at 1d3b261) for "its files are unchanged at
  this commit"; at the close `freeze-close.txt` shows the same (`checker_v7_changed_files=0`). *Recommend:* leave the
  README as A7 ran it, and switch the citation in the next README card (V8), which re-reads the status block anyway.
  The same for "Steps 2 to 4 and 6 have been run in this repository's sandbox": all eight have now been run by the
  owner on this computer (A7 run 2); the sentence is still true as written.

Mistakes this round:
- The plan's test survey (section 1.5) grepped tests for the docs' names and missed a tool that names them in a path
  table (F2); caught by the first suite after the edits; the two docs' edits were held back and the stop made.
- I reused suite output file names, so a red run's record was overwritten by the next run; the failure was shown again
  from a clean clone (`f2-red.txt`).
- The README's order (my plan's section 2.3) ran `make host-test` after loading the SDP, though T-01d had recorded that
  the suite's scratch builds can't run under the SDP's make; the sandbox trial has no SDP, so it could not show it, and
  stop-a7.md did not name that step as UNVERIFIED for that reason. Caught by the owner's A7 run 1; fixed by R295's
  order.
- At stop a7b the moved-rows check first ran as an inline script, which leaves no record of its code; it was committed
  as `a7b_rows.py` and its record made from it, with the same output.

Lessons for CLAUDE.md (owner applies):
- A plan's command order is checked against every recorded fact about the environment each command needs: T-01d had
  recorded that the suite's scratch builds refuse the real SDP's make, and the README ran the suite after loading it
  (T-04f A7 run 1, R295).
- A trial that can't reproduce a step's environment (the sandbox has no SDP) names that step UNVERIFIED with the reason,
  not only the steps it skipped (T-04f A7 run 1).
- Before planning a doc edit, search tools, packages and their checks for the doc's file name too, not only tests: a
  committed package's check pinned two docs byte for byte through a table of paths (T-04f F2).
- A check run as an inline script leaves no record of its code: commit the script and make the record from it (T-04f
  stop a7b).

The owner's first step: type `! tools/loop/handoff.sh docs/evidence/T-04f/report.md`.

### What this card does not answer
Whether the README persuades a judge (the claims review and the V8 README card); anything in `docs/checker-rules.md`;
whether the README's steps work on another computer, or with the pins changed; whether any controller is acceptable.
