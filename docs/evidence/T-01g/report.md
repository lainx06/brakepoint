## T-01g report: build chain, the calibration matrix build (NAME=reference) refused since T-01d

Card `docs/tasks/T-01g.md` (b6fb141; plan ruling R316 at 4da4358). NEXT 50-52, three sessions, each fresh (compaction:
none in each, this one included when this file was written). NEXT 52's text is in `next-52.txt` (R317 item 3), its
SHA-256 `516db8a2b2f9…` equal to the one next.sh printed for NEXT.md number 52. Builder: Opus 5.5 (`claude-opus-5-5`);
the card and the NEXTs name effort xhigh, and the effort setting can't be read from inside a session (UNVERIFIED).
Start commit **b6fb141**. Not pushed. No QEMU ran in this card; no network was used. Every probe, test and suite run
ran under `env -i` with named variables (PATH, HOME, LC_ALL, TMPDIR and the test's own) or in a session shell that had
not loaded the SDP (`compgen -e | grep -c '^QNX_'` printed 0); no command printed the environment.

| Step | Commit | Exit code | Result |
|---|---|---|---|
| Plan (NEXT 50) | 4ca846a | suite 0 | plan.md (design 1.1-1.7, 15 new tests, mutants m1-m9), facts.txt, probe.txt (P1-P9 on the start commit); host 1560 + the nine tools folders, hero 56 |
| Ruling R316 (lead) | 4da4358 | - | plan accepted (Q1-Q7), one added item (the manifest read by the checker side's readers) |
| Red (NEXT 51) | dce6eda | red 1, red_check 0 | `locks/card` = T-01g; GC0, GC0m, GC1, GU1-GU7 red for their exact lines, GS2c, GS2b, GS2m, GS2n, GK controls, on clean clones of b6fb141 and dce6eda; the red tree's suite failed exactly the 10 red tests (19 failure blocks, 1575 run) |
| Fix (NEXT 51) | 12cead3 | suite 0 | Makefile (matrix-ctl), host/build_tools.py (`matrix-program`), docs/build-chain.md (one sentence, R316); host 1575 + tools, hero 56 |
| Stop before A5 (NEXT 51) | 359b662 | suite 0 | green 15/15; A3, A4, A6; mutants m1-m10 0 wrong; stamps=PASS; A5 trial 10/10; manifest_read PASS on the trial's manifest; a5check_seeds 0 wrong; A7 trial PASS; stop-a5.md |
| The owner's R317 commit | 449782e | - | WORKFLOW's "Amendment R317", CONTEXT v4.7, docs/tasks/P-02.md (nothing of this card's code) |
| Owner's A5 and A7 (NEXT 52) | (owner, at 359b662) | 0, 0 | `a5=PASS` on the real SDP (A5.1-A5.7); `baseline gate: PASS`, `exit=0` |
| This report (NEXT 52) | this commit | suite: `suite-report.txt` | `next-52.txt`; `a5/` (the owner's A5, copied); R316's added item on the real manifest; `a7-owner.txt`; A6 over the four earlier commits; `locks/card` back to T-04f; this file |

### Acceptance
- **A1 PASS** (red): `timeout 1200 bash docs/evidence/T-01g/redgreen.sh red-b6fb141 b6fb141
  tests/host/test_t01g_build_chain.py tests/host/test_t01g_units.py` (exit 1), then `python3 -I -B
  docs/evidence/T-01g/red_check.py build/t01g/red-b6fb141/run.txt` -> `0 wrong`: 15 named, 15 ran = unittest's Ran
  totals (8 + 7); GC0, GC0m, GC1 and GU1-GU7 FAIL, each failure block's first line exactly its tag and named reason
  (GC0: `make image PROFILE=matrix exited 2, not 0; its refusing lines: build_tools: refusing: the stamp names the
  program reference twice`); the five controls ok (`red-check-b6fb141.txt`). The same on a clean clone of dce6eda,
  both test files as committed (`red-check-dce6eda.txt`).
- **A2 PASS** (green): `timeout 1200 bash docs/evidence/T-01g/redgreen.sh green-12cead3 12cead3 <the two files>` ->
  **15 of 15 ok** = unittest's Ran totals, exit 0 (`green-12cead3.txt`). `make host-test` and `make hero-test` exit 0
  on the fix tree and the stop-a5 tree (`suite-fix.txt`, `suite-stop-a5.txt`); this report's tree: `suite-report.txt`.
- **A3 PASS**: `timeout 900 bash docs/evidence/T-01g/a3.sh 12cead3` -> the M test lists the seven inputs (PROFILE 93,
  MUTANT 104, SECPOL_MODE 134, CTRL 618, NAME 619, RUN 732, RUN_DIR 733); with `SEEDED := x` appended: `M: 8 names
  without override, not the seven inputs: SEEDED`; `A3 PASS` (`a3.txt`).
- **A4 PASS**: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C python3 -I -B host/freeze_check.py . T-01g` at 12cead3
  (0 tracked changes) -> `checker_v7_changed_files=0`, exit 0 (`a4-12cead3.txt`). On this report's tree, with
  `locks/card` back to T-04f, `freeze_check.py . T-04f` and `. T-01g` print the same four lines, among them
  `checker_v7_changed_files=0`, exit 0 each (`a4-close.txt`). After 12cead3 only files under `docs/` changed (`git
  diff --quiet 12cead3 HEAD -- . ':!docs/evidence' ':!docs/tasks' ':!docs/WORKFLOW.md' ':!docs/CONTEXT.md'`: exit 0).
- **A5 PASS** (owner, the real SDP, 2026-11-30T02:30:43Z (2026-11-29 New York), at 359b662): `bash
  docs/evidence/T-01g/a5.sh 12cead3` -> in two clean clones (start/ at b6fb141, green/ at 12cead3, 0 status lines
  each): **A5.1** start: make target exit 0, make matrix-ctl `CTRL=target/controllers/reference.c NAME=reference` exit
  0; **A5.2** start: make image PROFILE=matrix exit 2 with `build_tools: refusing: the stamp names the program reference
  twice`, no deploy manifest; **A5.3** fix: make target exit 0, make image PROFILE=none exit 0, its manifest there;
  **A5.4** fix: the calibration build's make target, make matrix-ctl and make image PROFILE=matrix exit 0 0 0, and
  matrix-ctl printed `the calibration build: reference is the lab's own binary (the stamp's program line for it); no
  second line`; **A5.5** the calibration stamp's one `program_sha256 … reference` line equals matrix_ctl_bin_sha256
  (`58a0639de058aa9f20f15ec4c2017f4331b99cb526837cf8c628831de7155bc2`), the file's SHA-256 and the manifest's one
  `stage/bin/reference` line; stage/bin is lab_test, reference, runner, simd; **A5.6** each make target stamp's 24
  program lines equal its 24 files; **A5.7** the same 24 program names, `.text`, `.rodata` and `.data` EQUAL for 24 of
  24 (whole files equal for all 24: data, not a condition); `a5=PASS` (`a5/a5.txt`). Copied into `a5/` by `env -i
  PATH=/usr/bin:/bin HOME=<home> LC_ALL=C python3 -I -B docs/evidence/T-01g/a5_copy.py` (exit 0): 22 files (the
  clones not copied), no line held the home folder (a5.sh had written it as `~`), every SHA-256 the same before and
  after, the six byte copies included; `a5_check.py` on the copy prints the same 8 lines as the owner's a5.txt
  (`a5/copy.txt`). NEXT 52's quoted A5 lines are each one whole line of the copied a5.txt (`a5-owner.txt`). The stamps
  (`a5-facts.txt`): start's matrix stamp holds two equal reference lines (the refused case), green's calibration stamp
  one; the two make target stamps differ only in `git_commit=`; the program lists of start's make target, green's
  make target and green's calibration build have one SHA-256 (`761445d1…`, 24 lines).
- **R316's added item: PASS** (the checker side's readers, on a manifest alone, on the host, no CHECKER_PATHS file
  edited): `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C timeout 300 python3 -I -B
  docs/evidence/T-01g/manifest_read.py docs/evidence/T-01g/a5/green-manifest-matrix.txt reference` (exit 0) ->
  `a6_check.matrix_manifest_problems(manifest, 'reference'): 0 problem(s)`; `evidence_in.manifest_sha(manifest,
  'stage/bin/reference') = 58a0639d… (1 line(s))` = matrix_ctl_bin_sha256; stage/bin/simd `3fa1ffb7…`;
  `manifest_read=PASS` (`manifest-read-a5.txt`). A row gate or a whole a6 run on a run folder is not tried here.
- **A6 PASS**: `bash docs/evidence/T-01d/a6_listing.sh 4ca846a dce6eda 12cead3 359b662` -> PASS each (9, 15, 3, 38
  files) (`a6-listing-report.txt`); `python3 -I -B docs/evidence/T-01f/a6_guarded.py <the same four>` -> none of their
  files is among the 19 the baseline at fbc7860 guards (`a6-guarded-report.txt`). This report's commit adds files
  under `docs/evidence/T-01g/` and changes `locks/card`: its listing is the lead's.
- **A7 PASS** (owner, after A5, at 359b662): WORKFLOW's gate command with `B=fbc7860` -> `baseline gate: PASS (every
  row equal, every guarded file unchanged before and after the checker ran)`, `exit=0` (`a7-owner.txt`, as NEXT 52
  quotes it). The builder's sandbox trial at 12cead3 gave the same (`a7-trial.txt`). No new baseline.
- **A8**: this file.

### What the card changed (12cead3; `docs/build-chain.md` names R316)
`make matrix-ctl`, after the controller's elf-check, runs `build_tools.py matrix-program STAMP NAME CTRL ELF_CHECK
$(GROUPS)` and appends its output in place of the elf-check's program line. It prints the elf-check's lines unchanged,
except when CTRL is `target/<g>/NAME.c` for a source group g and the stamp holds exactly one well-formed line for NAME:
then the rebuilt binary's SHA-256 must equal that line (else `build_tools: refusing: the calibration build's <NAME> has
sha256 <new>, but the stamp's line for the lab's own <NAME> (make target) is <old>: the rebuilt program is not the
lab's binary (T-01g)`), and it prints nothing, so the stamp keeps make target's one line. `make image`,
`stamp_programs`, `programs`, `manifest-check`, `wanted_programs`, `elf-check` and `host/matrix_input.py` are
unchanged: every other duplicate is refused by make image with today's lines (GS2c, GS2b, GS2m, GS2n; scope 2).

**Why the suite did not see it (the card's question, plan section 0):** `tests/host/test_matrix_target.py:89`
(`test_the_calibration_name_is_the_programs_own_source`) runs make target and matrix-ctl for `NAME=reference` and
stops there; every test that ran `make image PROFILE=matrix` (MatrixImage, T-01d's D2m) used `ctl-x`.

### Tests
Every builder commit's suite ran before it, was read, and the commit was made by explicit path in a separate step.
Plan 4ca846a: host 1560 + the nine tools folders, hero 56, 0 failed (`suite-plan.txt`). Red (the red tree): host 1575
run, 19 failure blocks, all in the 10 red tests; the tools folders run directly, each PASS; hero 56 (`suite-red.txt`).
Fix 12cead3 and stop 359b662: host 1575 + tools, hero 56, 0 failed, 0 failure blocks (`suite-fix.txt`,
`suite-stop-a5.txt`). This report: HEAD 449782e with every file of this commit present but the suite-report records
(`suite-report.txt`; its result is read before the commit and given in the hand-off line). Before it, `git fsck
--full` (R305, under `env -i`): exit 0, 233 lines, every one `dangling` (5 blob, 221 commit, 7 tree)
(`fsck-report.txt`). Mutants (`mutants.txt`):
m1-m10 each change one place, each named test ran and failed with its tag first, every new test caught by at least one;
on the clean fix all 15 pass; `mutants: 0 wrong`.

### Tool versions and exact command lines
- The owner's A5 (`a5/a5.txt`, `a5/green-matrix-stamp.txt`): Linux 6.18.58.1-microsoft-standard-WSL2 x86_64; the SDP's
  GNU Make 4.4.1 by its full path (`make_sha256=d22477d6…`, `make_source=sdp
  com.qnx.qnx800.host.linux.x86_64.build.thirdparty 0.0.1.00282T202404151301L`); bash 5.2.21; Python 3.12.3; SDP base
  package 8.0.0.00141T202311271501L; gcc package 8.0.500, `x86_64-pc-nto-qnx8.0.0-gcc
  (QNX8.0.0-rfe1c11236e8a392fdc575fe111bbc8aa4f10d82b-500) 12.2.0`; qcc `com.qnx.qnx800.host.linux.x86_64.qcc
  8.0.0.00121T202510081309L` (`qcc_sha256=97beb779…`); git 2.43.0 (`git_sha256=eb54b535…`); no loader variable set;
  every make under `env -i` with HOME, PATH, the four QNX_ variables, `LC_ALL=C`, `PYTHONDONTWRITEBYTECODE=1`, stdin
  `/dev/null`, MAKEFLAGS unset (R316 Q5). The make command lines are in `a5/a5.txt` (`## command:` lines); the
  calibration compile: `<QNX_HOST>/usr/bin/qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror
  -ffile-prefix-map=<repo>=. -Itarget/include -o build/target/x86_64/reference target/controllers/reference.c`
  (`matrix_ctl_cmd=`). No QEMU.
- The builder's sandbox: GNU Make 4.3 (`/usr/bin/make`) and a copy of the SDP's 4.4.1 for the A5 trial; bash 5.2.21;
  Python 3.12.3; git 2.43.0; QNX_HOST unset (the scratch tests use the fake SDP). Each record names its command;
  stop-a5.md section 6 lists those behind section 1 there.

### Hashes (SHA-256)
- Code at 12cead3 (= HEAD's code): Makefile `c2da3987998a728cc2501ef9e3e72db726d88a9091debd12dde6eb649c966232`,
  host/build_tools.py `37fa930ab98bdf71ac28cbeb97a27791134e998dc34063124d743d466fe20a70`, docs/build-chain.md
  `4e298125f81e974c254272c2c44c7b8e6dee052f759a303f9516b11b4b5df5b9`, tests/host/test_t01g_build_chain.py
  `8d96650c6ae3fe60dbcc987dfdf33983cb32119cc18faa7aaf58a33dd7225b6d`, tests/host/test_t01g_units.py
  `75691da8b879eb531cfd6a37d19e39e63117b038f35f843156d9508ae15459c8`, tests/host/scratch_repo.py
  `e6811e1648e13085bf27aa46221595ad26917cda7743ed83db5c19b5af93cc24` (from the commit's blobs). `git diff --quiet
  b6fb141 12cead3 -- checker tests/baseline tests/host/scratch_repo.py tests/host/test_matrix_target.py
  host/matrix_input.py`: exit 0.
- The owner's programs: the calibration build's reference `58a0639de058aa9f20f15ec4c2017f4331b99cb526837cf8c628831de7155bc2`
  (= make target's at b6fb141 and at 12cead3, and the value plan 1.3 recorded); simd
  `3fa1ffb720d425926a04fb51db08af822d04aa43296e851d896bea475f72f5e2`; the 24 programs' list `a5/green-target-bin.sha256`
  (its own SHA-256 `761445d17bceba53dac4d1e0e64c9b2e13e802f3d1e7743a1f2a4bfe8e4896ff`, the same for start's and the
  calibration build's lists). The calibration manifest `a5/green-manifest-matrix.txt`
  `b8d69d2a4abd8966097d9af9dce1a5a1e468049a847d0f4aec278ffc6a4b6123`. Every copied file's SHA-256: `a5/copy.txt`.
- Scripts (in `a5/a5.txt`, equal to stop-a5.md's): a5.sh `1b5e2acc4860…`, a5_check.py `3129b712f91a…`,
  a2_sections.sh `9f8380803343…`; manifest_read.py `a921641fa3ad…` (`manifest-read-a5.txt`).

### Commit
4ca846a (plan), dce6eda (red), 12cead3 (fix), 359b662 (stop before A5), and this report's commit. Rulings and owner
commits: 4da4358 (R316), 449782e (R317). Not pushed.

### Model / effort, escalation
Opus 5.5 in all three sessions (effort setting UNVERIFIED); no fork or subagent; no escalation; no automatic
compaction in any of the three sessions up to this file.

### Assumptions every verdict depends on
- The fake SDP (tests/host/scratch_repo.py) stands for the SDP's layout and tools in the tests, mutants and trial; the
  real compiler ran only in the owner's A5.
- The real compile is deterministic at one path (plan 1.3): seen again in A5 (make target and matrix-ctl gave the same
  `58a0639d…`, and the two clones gave equal whole files, with `-ffile-prefix-map=<repo>=.` in the command), never
  proven; if a later SDP writes the time or a random build ID, the calibration build is refused at matrix-ctl (fails
  closed).
- make target's stamp line is the lab's own binary: make target wrote it from the bytes elf-check checked.
- A PASS of a check means none of its refusal conditions was met in that run; it shows nothing about inputs not tried.

### What this card does not answer (stated limits, plan section 7)
- build-q4a.sh's own end with the fix: A5 ran the three calibration steps, not S-02's E5 build script. That is S-02's
  next owner build (S-02 resumes at stop Q4a).
- A row gate or a whole a6 run on a calibration run folder (R316's item was run on a manifest alone).
- A stamp written or edited by hand is outside every build check (build-chain.md), as before.
- Found while reading, not run, no change (R316): matrix-ctl does not read the stamp's `mutant=` line, so a hand-run
  `make target MUTANT=mN` then `make matrix-ctl` builds on a mutant tree; for the T-12 list and Gate B.

### UNVERIFIED (not run or not checked)
- build-q4a.sh at 12cead3 or later on the real SDP; a row gate or a6 on a calibration run (above).
- Whether a6 refuses a matrix run built on a mutant tree (the `mutant=` finding).
- The session's effort setting; that the owner ran A5 and A7 in the Ubuntu terminal app (stop-a5.md asked for it;
  NEXT 52 does not say).

### Deviations from the plan, and open questions
- m10 (GU7) was added in NEXT 51 (accepted in NEXT 52). Scripts the plan does not name: stamps.py, manifest_read.py,
  a5check_seeds.py, suite_summary.py (stop-a5.md section 3, accepted in NEXT 52), and in NEXT 52 a5_copy.py (T-01f's
  form with T-01g's paths, its six byte copies and 8 check lines; it also refuses an empty source file before it makes
  the destination folder, where T-01f's refused after). Records not in the plan: `next-52.txt` (R317 item 3),
  `a5-owner.txt`, `a5-facts.txt`, `manifest-read-a5.txt`, `a4-close.txt`. None of them changes a check of the lab.
- `a7-owner.txt` holds NEXT 52's quotation of the owner's paste, not the paste itself: its second line starts at "HEAD"
  as NEXT 52 quotes it.
- Open: none from the builder.

### Mistakes this round
- NEXT 51 (stop-a5.md section 8): a5_check.py's A5.7 pattern (found by the trial); mutants.py's first form named no
  mutant for GU7; the first resume-note write from a shell command (the sandbox refuses the home folder).
- NEXT 52: `next-52.txt` was first written as this session showed next.sh's print, with `&lt;step&gt;` for `<step>`;
  its SHA-256 (`9261bd32…`) did not match next.sh's `516db8a2…`, and the text with `<step>` did; corrected before any
  commit.
- NEXT 52: `a5-facts.txt`'s first sections count used a pattern (` EQUAL` after a space) that does not match
  sections.txt's form (`.text=EQUAL(…)`), and printed 0; the file was made again with a whole-line pattern (24 of 24)
  before any commit. A5.7 itself is a5_check.py's, which judged the sections separately.
- NEXT 52: `a5-owner.txt`'s header first named `grep -c -F` while its command also used `-x`; the header was
  corrected to the command before any commit.
- NEXT 52: one command printed a commit's author to the session's terminal while checking the R317 commit's files
  (nothing written to any file).

### Lessons for CLAUDE.md (owner applies)
- A NEXT copied "verbatim" is checked by its SHA-256 against the hash next.sh printed: the session's view of the print
  showed `<` and `>` as `&lt;` and `&gt;` (T-01g next-52.txt).

### The owner's first step
`! tools/loop/handoff.sh docs/evidence/T-01g/report.md`; after the lead's triage, S-02 resumes at stop Q4a (R315).
