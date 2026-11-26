## T-01f report: build chain, the t01e-r1 fixes (-i at parse time, qemu's caller check, HOME as data, SDP paths, ELF addresses)

Card `docs/tasks/T-01f.md` (R286, R287; plan ruling R288, stop rulings R289, R290). NEXT 29-32 in two sessions: NEXT
29-30 in one (it auto-compacted after ddc9ea4 and before that stop's hand-off; nothing on the card was done after it,
R289), NEXT 31-32 in a fresh one (compaction: none). Builder: Opus 5.5 (`claude-opus-5-5`); the card names effort
xhigh, and the effort setting can't be read from inside a session (UNVERIFIED). Start commit 214db3d. Not pushed. No
QEMU ran in this card; no network was used. Every probe, test and suite ran under `env -i` with named variables
(PATH, HOME, LC_ALL, TMPDIR and the test's own); no command printed the environment.

| Step | Commit | Exit code | Result |
|---|---|---|---|
| Plan (NEXT 29) | 48d8ac3 | suite 0 | plan.md (design 1.1-1.7, the sweep table of 1.3, 35 new tests); facts.txt, make-probe.txt, block-trial.txt (the parse-time block 76/76 on make 4.3 and 4.4.1); host 1527 + tools 56/35/31/62/42/7, hero 56 |
| Ruling R288 (lead) | d668e67 | - | plan accepted (Q1-Q13); the two tools/loop files approved as bytes (common.sh `50ead59e…`, review.sh `d4fc150b…`) |
| Red (NEXT 30) | a5b893a | red 1, red_check 0 | `locks/card` = T-01f; 32 red for their named reasons and 75 controls on clean clones of 214db3d and a5b893a, 107 run; FB1r attributed to review.sh line 138 alone; the red tree's suite failed only the red tests |
| Stop (NEXT 30) | ddc9ea4 | suite 2 (fixes not committed) | the fixed tree's suite failed one existing test no part of the plan named (T-01e's E2u wrap case meets E1's new rule first); stop-fix.md Q1-Q2, fix-proposal.diff; the proposal tree: host 1560 + tools, hero 56 |
| Ruling R289 (lead) | 5de3ba3, 9bfae94 | - | Q1 (the E2u case expects E1's exact line) and Q2 (the fix commit holds exactly the nine files) accepted |
| Fixes (NEXT 31) | 42fcef2 | suite 0 | the nine files of fix-proposal.diff, byte for byte; host 1560 + tools 56/35/31/62/3/42/7, hero 56, 0 failed |
| Stop before A5 (NEXT 31) | 4263821 | suite 0 | green 119/119 on a clean clone; A3, A4, A6; A7 trial; R285's five on mutants M1-M4 (0 wrong); the A5 trial 11/11; a5check_seeds 0 wrong; stop-a5.md |
| Ruling R290 (lead) | 9cd6333 | - | 42fcef2 and its evidence accepted; a5.sh and a5_check.py approved; R289's duplicate removed |
| Owner's A5 and A7 (R290) | (owner, at 9cd6333) | 0, 0 | `a5=PASS` on the real SDP (A5.1-A5.9); `baseline gate: PASS`, `exit=0` |
| This report (NEXT 32) | this commit | suite 0 | `a5/` (the owner's A5, copied), `a7-owner.txt`, the E2u red on 214db3d, A6 listing and controls, this file |

### Acceptance
- **A1 PASS** (red): `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmpdir> bash docs/evidence/T-01f/redgreen.sh
  red-214db3d 214db3d tests/host/test_t01f_build_chain.py tests/host/test_t01f_units.py tests/host/test_t01f_scrub.py
  docs/evidence/T-01f/tools/test_t01f_loop.py tests/host/test_t01d_makefile.py tests/host/test_t01d_build_inputs.py
  tests/host/test_t01e_build_chain.py tests/host/test_t01e_paste_sdp.py`, then `red_check.py` on its run -> 42 named
  tests (32 RED-OK, 10 named controls) and 65 other tests of the changed files passing, 107 run = unittest's Ran
  totals, `red_check: 0 wrong` (`red-check-214db3d.txt`). The same on a clean clone of a5b893a, each file as
  committed there (`red-check-a5b893a.txt`). FB1r: 214db3d's review.sh with the approved common.sh still runs HOME as
  code, from line 138 alone (`fb1r-attribution.txt`). R289's changed test: `redgreen.sh red-e2u-214db3d 214db3d
  tests/host/test_t01e_units.py` (42fcef2's copy) -> `test_e2u_the_wrap_case_meets_e1s_rule` FAIL, `E2u: elf_problem
  gave 'the entry point 0x2 is not in the file bytes of an executable PT_LOAD' for an entry that is inside only if
  e_entry - p_vaddr wraps (E1's line expected)`; the other 11 tests of the file ok (`red-e2u-214db3d.txt`, run in
  NEXT 32: the red of this changed expectation had been stated in stop-fix.md, not recorded).
- **A2 PASS** (green): `redgreen.sh green-42fcef2 42fcef2 <the 8 files above> tests/host/test_t01e_units.py` -> **119 of
  119 ok** (15 + 10 + 7 + 3 + 5 + 37 + 14 + 16 + 12 = unittest's Ran totals), exit 0, each file "as committed at
  42fcef2" (`green-42fcef2.txt`). `make host-test` and `make hero-test` exit 0 on the fix tree, the stop-a5 tree and
  this report's tree, inside the builder's sandbox, with make-caller now their first command (R288 Q3); the tools/loop
  tests (P-01's and `docs/evidence/T-01f/tools/`) run inside host-test (`suite-42fcef2.txt`, `suite-stop-a5.txt`,
  `suite-report.txt`). The T-01d and T-01e tests, K1-K5 among them, are in host-test.
- **A3 PASS**: `bash docs/evidence/T-01f/a3.sh 42fcef2` -> the M test lists the seven inputs (PROFILE 93, MUTANT 104,
  SECPOL_MODE 134, CTRL 618, NAME 619, RUN 724, RUN_DIR 725); with `SEEDED := x` appended to a clone's Makefile it
  fails: "M: 8 names without override, not the seven inputs: SEEDED"; `A3 PASS` (`a3.txt`).
- **A4 PASS**: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C python3 -I -B host/freeze_check.py . T-01f` at 42fcef2
  (0 tracked changes) -> `checker_v7_changed_files=0`, exit 0 (`a4-42fcef2.txt`). After 42fcef2 only files under
  `docs/evidence/` and `docs/tasks/` changed (`git diff --quiet 42fcef2 HEAD -- . ':!docs/evidence' ':!docs/tasks'`:
  exit 0).
- **A5 PASS** (owner, the Ubuntu terminal app, the SDP loaded, 2026-11-26T17:42:06Z, at 9cd6333): `bash
  docs/evidence/T-01f/a5.sh 42fcef2` -> A5.1 make target at 214db3d exit 0; A5.2 make target at 42fcef2 exit 0; A5.3
  make image PROFILE=none exit 0, manifest 14125 bytes; A5.4 make image PROFILE=trace exit 0, the manifest's
  `traceprinter_package=com.qnx.qnx800.target.microkernel.tools 0.1.0.00132T202605281115L`, `traceprinter_sha256=
  b0da37a4…` and one `stage/bin/traceprinter` line with it (the real traceprinter passed scope 4's real-path rule);
  A5.5 the stamp's 24 program_sha256 lines equal to the 24 files; A5.6 the same 24 program names, `.text`, `.rodata`
  and `.data` EQUAL for 24 of 24 (whole files byte-identical: 24, not a condition); A5.7 make deploy PROFILE=none exit
  0, its sub-make's stamp `make_source=sdp com.qnx.qnx800.host.linux.x86_64.build.thirdparty
  0.0.1.00282T202404151301L` with green's make_sha256; **A5.8** `make -i target` with the SDP's make 4.4.1 (the make on
  PATH) and with `/usr/bin/make` 4.3: each exit 2 with `Makefile:35: *** refusing: the make flag -i is refused: it
  passes over a refused step and goes on; make stopped while reading the Makefile (T-01f scope 1).  Stop.`, the
  stamp's SHA-256 unchanged; **A5.9** `make ktrace-decode RUN_DIR=docs/evidence/T-03b/runs/lab-20261115T163055Z`
  exit 0, 2 rows (C6, C7), decode.txt's `traceprinter_sha256=dfbda585…` = the host traceprinter's; `a5=PASS`
  (`a5/a5.txt`). Copied into `a5/` by `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C python3 -I -B
  docs/evidence/T-01f/a5_copy.py`: 17 files (the clones start/ and green/ not copied), no line held the home folder,
  every SHA-256 the same before and after, the six byte copies included (the two stamps, deploy's stamp, the two
  manifests, decode.txt); `a5_check.py` on the copy prints the same 10 lines as the owner's a5.txt (`a5/copy.txt`).
- **A6 PASS**: `bash docs/evidence/T-01d/a6_listing.sh 48d8ac3 a5b893a ddc9ea4 42fcef2 4263821` -> PASS each (11, 20,
  16, 9, 26 files) (`a6-listing-report.txt`); `python3 -I -B docs/evidence/T-01f/a6_guarded.py <the same five>` ->
  none of their files is among the 19 files the baseline at fbc7860 guards (`a6-guarded-report.txt`). Controls
  (`a6-control.txt`): a6_listing.sh on be94658 FAILs naming docs/checker-rules.md, host/a6_check.py, host/evidence.py;
  a6_guarded.py FAILs be94658 (4 guarded files) and a69177d (host/src_stamp.py). This report's commit: the lead's
  listing (it adds only files under docs/evidence/T-01f/).
- **A7 PASS** (owner, after A5, at 9cd6333): WORKFLOW's gate command with `B=fbc7860` -> `baseline gate: PASS (every
  row equal, every guarded file unchanged before and after the checker ran)`, `exit=0` (`a7-owner.txt`, as pasted).
  The builder's sandbox trial at 42fcef2 gave the same (`a7-trial.txt`). No new baseline.
- **A8**: this file.

### What the card changed (42fcef2; `docs/build-chain.md` states each for readers, "From card T-01f")
- **Scope 1 (R286 A1):** a block at the Makefile's top, before any other line runs, refuses with make's own `$(error)`
  (exit 2, whatever -i or -k say) the letters e i n q t p in MAKEFLAGS (read unexpanded, `$(value MAKEFLAGS)`), `--eval`
  (both makes keep it in the raw MAKEFLAGS as the reference ` $(-*-eval-flags-*-)`), and a MAKEFLAGS set on make's
  command line. Its letters and reasons equal host/build_tools.py's REFUSED_LETTERS (FA1l); make-caller keeps its check.
- **Scope 2 (R286 A2):** `@$(CALLER_CHECK)` is the first line of all 24 recipes (the 10 that lacked it: help,
  check-prereqs, card-check, qemu, matrix-judge, host-test, hero-test, a5-check, a6-check, clean).
- **Scope 3 (R286 B1 and the sweep, plan 1.3):** host/qemu-run.sh `scrub()` and host/a5-check.sh `scrub()` are a
  literal `python3 -I -c` filter that reads HOME from its environment and replaces it as bytes; tools/loop/review.sh 138
  the same; tools/loop/common.sh `loop_show` cuts the home folder with quoted bash patterns, only at a path boundary;
  a5-check.sh writes the login as `<login>` with `${d//"$login"/<login>}` and searches it with `grep -wF`; verify.sh
  writes python3's path into its wrapper with `%q`.
- **Scope 4 (R286 C2):** sdp-tool, sdp-target and make-id require each SDP file's real path to equal the SDP folder's
  real path followed by the path its descriptor names (no link inside the SDP; a whole SDP behind a link passes).
- **Scope 5 (R286 E1):** `elf_problem()` refuses a PT_LOAD with `p_memsz > 2**64 - p_vaddr` (nothing wraps).
- **Scope 6 (R285):** B1p, E1, E1t, KT and E1u require their exact refusal lines (in the red commit; mutants below).
- **Scope 7:** docs/build-chain.md, one bullet per scope and the limits "Added by T-01f (R286)".

### Codex's findings (R286) and the builder findings (R288: plan 1.3 rows 3, 6, 9), each with its test (red reason on 214db3d -> green on 42fcef2)
| ID | Finding | Red on 214db3d (`red-check-214db3d.txt`) | Fix | Test |
|---|---|---|---|---|
| A1 (Codex `ignore_errors`) | make-caller's refusal was a recipe line, so `-i` (or `-k`, `-n`, `-q`, `-t`) passed over it | `make target` with MAKEFLAGS=-i exited 0; in FA1f i, n, t exit 0, q exit 1, e and p refused only by a recipe | scope 1 | FA1, FA1f (24 subTests), FA1m, FA1c, FA1e, FA1p, FA1l; FA1k a control |
| A2 (Codex `no_caller_qemu`) | `make qemu` and nine other recipes ran no make-caller | `make qemu` with MAKEFLAGS=-e (and -i) started the runner; `-o card-check qemu QCCFLAGS=-DX` too; 9 recipes ran with QCCFLAGS=-DX; 10 recipes lacked the line | scope 2 | FA2, FA2i, FA2c, FA2r (9), FA2s |
| B1 (Codex `qemu_home_sed`) and sweep rows 2, 4, 5 | HOME as sed program text in qemu-run.sh, a5-check.sh, review.sh 138, loop_show | HOME `/h#b#;e touch M;s#c`: the marker made in each; loop_show printed `/a/bc` as `~c` | scope 3 | FB1, FB1a, FB1r, FB1s, FB1sb; FB1c a control |
| Row 3 (builder) | a5-check.sh 141, 152 `sed "s/$login/<login>/g"`: the login name as sed program text | a planted `id` printing `x/x/;e touch M;s/x`: marker made | `${d//"$login"/<login>}` | FB1l; FB1lc a control |
| Row 6 (builder) | verify.sh 117 pasted python3's path unquoted into the wrapper it runs | python3 in a folder `py$(touch M)`: marker made | `%q` | FB1v |
| Row 9 (builder) | a5-check.sh 139, 146: the login as a basic regular expression (`a.c` counts `abc`) | items 4 and 4b FAIL, "login on 1 line(s)" for the word `abc` | `-wF` | FB1w |
| C2 (Codex `traceprinter_link`) | an SDP file reached through a link inside the SDP passed | `make image PROFILE=trace` exit 0 with the target tree's usr/bin a link out; the same for qcc, mkqnximage, each usr/bin tool, the SDP's make, and a link to another folder of the SDP | scope 4 | FC2, FC2q, FC2m, FC2u (4 tests), FC2i; the whole SDP behind a link a control |
| E1 (Codex `elf_overflow`) | `p_vaddr + p_memsz` could pass 2^64 | elf-check on Codex's header: `elf_check prog ok`; `make target` exit 0 with it | scope 5 | FE1, FE1b, FE1m |

Rows 7, 8 and 10 of plan 1.3 stay as listed there (values restricted by construction, a system file, a pattern meeting
only its own id).

### Changed expectations (each with its reason in its comment)
- **R285's five (scope 6):** B1p, E1, E1t, KT and E1u check their exact lines (the red commit). Each fails on a mutant
  of host/build_tools.py that still refuses, with a non-zero exit and nothing made, under another message holding the
  old needles: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmpdir> python3 -I -B
  docs/evidence/T-01f/mutants.py 42fcef2` -> M1-M4 each change exactly one place; on each, 214db3d's version of each
  named test passes and 42fcef2's fails on its exact line (each test run once); on the clean fix all five pass;
  `mutants: 0 wrong` (`mutants.txt`; the first try's M2 fault is under Mistakes).
- **Mx** (`tests/host/test_t01d_makefile.py`): `make -p help` is refused by the block now, so Mx runs `make -p -n help`
  on a scratch copy of the Makefile without the block (its first comment line to the end line `# (end of T-01f's
  parse-time block)`), and asserts the copy differs by exactly those lines (plan section 2, stop-fix.md section 3).
- **F2p** (`tests/host/test_t01d_build_inputs.py`): `make -n help` stops at the block before the parse-time `$(shell)`
  it is about, so it runs `make help` and also requires exit 0.
- **E1u's helper** `image_refused()` (`tests/host/test_t01e_paste_sdp.py`) returns its output, so E1u checks the same
  run's exact line.
- **R289 Q1, E2u** (`tests/host/test_t01e_units.py`, in 42fcef2): the case "an entry that is inside only if e_entry -
  p_vaddr wraps" left REFUSED_ENTRIES and became WRAP_CASE with `test_e2u_the_wrap_case_meets_e1s_rule`, which
  requires E1's line `PT_LOAD 1: p_vaddr 0xfffffffffffffffc + p_memsz 8 passes the end of the 64-bit address space`.
  Reason: under E1 no header can put a wrapped entry into a PT_LOAD's file bytes (`e_entry + 2^64 - p_vaddr >= 2^64 -
  p_vaddr >= p_memsz >= p_filesz`). The entry rule's lower bound stays exercised by "an entry inside a non-exec
  PT_LOAD only", which a mutant without `p_vaddr <= e_entry` passes (`e2u-mutant.txt`). Red on 214db3d (A1), green on
  42fcef2 (A2).

### Tests
Every builder commit's suite ran before it, was read, and the commit was made by explicit path in a separate step.
Plan 48d8ac3: host 1527 + tools 56/35/31/62/42/7, hero 56, 0 failed (`suite-plan.txt`). Red a5b893a: host 1559 run,
70 failure blocks, all in the 29 red tests of tests/host; tools folders run directly: T-01f/tools 3 red, the other six
pass; hero 56 (`suite-red.txt`). Stop ddc9ea4: the fixed tree failed only E2u's wrap case; the proposal tree host 1560
+ tools, hero 56 (`suite-fix.txt`, `suite-proposal.txt`). Fixes 42fcef2 and stop 4263821: host 1560 + tools
56/35/31/62/3/42/7, hero 56, 0 failed, 0 failure blocks (`suite-42fcef2.txt`, `suite-stop-a5.txt`); from ddc9ea4 on
they ran on the real tree with the commit's files present, uncommitted (each record's header lists them). This
report (HEAD 9cd6333, every file of this commit present but the three suite-report records; report.md changed after
the run only in this sentence): host 1560 + tools 56/35/31/62/3/42/7, hero 56, 0 failed, 0 failure blocks
(`suite-report.txt`). P01c-W1 not seen in any of them.

### Tool versions and exact command lines
- The owner's A5 (`a5/a5.txt`, `a5/green-stamp.txt`): Linux 6.18.58.1-microsoft-standard-WSL2 x86_64; make on PATH
  the SDP's GNU Make 4.4.1 (`make_sha256=d22477d6…`, `make_source=sdp com.qnx.qnx800.host.linux.x86_64.build.thirdparty
  0.0.1.00282T202404151301L`) and `/usr/bin/make` 4.3 for A5.8; bash 5.2.21; Python 3.12.3; SDP base package
  8.0.0.00141T202311271501L; gcc package 8.0.500, `x86_64-pc-nto-qnx8.0.0-gcc
  (QNX8.0.0-rfe1c11236e8a392fdc575fe111bbc8aa4f10d82b-500) 12.2.0`; qcc `com.qnx.qnx800.host.linux.x86_64.qcc
  8.0.0.00121T202510081309L` (`qcc_sha256=97beb779…`); git 2.43.0, pinned (`git_sha256=eb54b535…`);
  `MAKEFLAGS=-I~/qnx800/target/qnx/usr/include`; no loader variable set. Command lines: `make -C build/t01f/a5/start
  target`, `make -C build/t01f/a5/green target`, `… image PROFILE=none`, `… image PROFILE=trace`, `… deploy
  PROFILE=none`, `<make on PATH> -C build/t01f/a5/green -i target`, `/usr/bin/make -C build/t01f/a5/green -i target`,
  `make -C build/t01f/a5/green ktrace-decode RUN_DIR=docs/evidence/T-03b/runs/lab-20261115T163055Z` (all in
  `a5/a5.txt`). No QEMU.
- The builder's sandbox: GNU Make 4.3 (`/usr/bin/make`), and a copy of the SDP's 4.4.1 for make-probe.txt,
  block-trial.txt and the A5 trial; bash 5.2.21; Python 3.12.3; git 2.43.0; QNX_HOST unset (the scratch tests use the
  fake SDP). Each record names its command; stop-fix.md section 6 and stop-a5.md section 6 list them.

### Hashes (SHA-256)
- Code at 42fcef2 (= HEAD's code): Makefile `ba089e275c50fb731d6bcc0323f8cbd5a5499d25fde11980202044ea9df9b5c9`,
  host/build_tools.py `0c1e6929299b937960b2bcb2a5ccb0f126e2b5b638ec7fe2cb4e069a39c28d73`, host/qemu-run.sh
  `4280fd29d04b4259da709f4c23d85f739fc466de3097e152a25204f4f9587498`, host/a5-check.sh
  `40b62ec976582f3824189cafe955661c695f2a0b56a61b89b3176231275f0a5a`, verify.sh
  `fb7ce44fbef21c342e01e02a54523b43238af3d944823702e921117e60081405`, tools/loop/common.sh
  `50ead59efc50e09405aab1f72d015eacf68c6d21ae7fe0ebdd0b2358f6609a94`, tools/loop/review.sh
  `d4fc150be45798c426369affebad8d1663d0053aec13f13c9defbf877a742a05` (R288's approved bytes; the owner checked both
  before the stop-a5 hand-off), docs/build-chain.md `cfb877c8731e6a467cadefb9b36e2ffa71122341f2119a99195301657be28d0f`,
  tests/host/scratch_repo.py `e6811e1648e13085bf27aa46221595ad26917cda7743ed83db5c19b5af93cc24` (unchanged since
  214db3d, as are checker/ and tests/baseline/: `git diff --quiet 214db3d 42fcef2 -- tests/host/scratch_repo.py
  checker tests/baseline`, exit 0).
- The owner's 24 programs: `a5/green-bin.sha256` (its own SHA-256 `761445d17bceba53dac4d1e0e64c9b2e13e802f3d1e7743a1f2a4bfe8e4896ff`,
  equal to `a5/start-bin.sha256`'s), each equal to its stamp line. The real traceprinter
  `b0da37a44041f4d8ba14bb542367d4449baa63726412ff67724434b5a93cc7a6` (target) and host traceprinter
  `dfbda5858d4438ef1b7bc9b9eb9edcf99ba5ce46be3a249b4887dfae74d34a0c`. Every copied file's SHA-256: `a5/copy.txt`.
- Scripts: a5.sh `d3852dde…`, a5_check.py `0943b5c7…`, a2_sections.sh `9f838080…` (in `a5/a5.txt`, equal to the
  trial's and to R290's); the test files' SHA-256 in each red and green record's header.

### Commit
48d8ac3 (plan), a5b893a (red), ddc9ea4 (stop), 42fcef2 (fixes), 4263821 (stop before A5), and this report's commit.
The lead's rulings: d668e67 (R288), 5de3ba3 and 9bfae94 (R289), 9cd6333 (R290). Not pushed.

### Model / effort, escalation
Opus 5.5 in both sessions (effort setting UNVERIFIED); no fork or subagent; no escalation. One automatic compaction,
in the NEXT 29-30 session after ddc9ea4 and before its hand-off (R289); none in NEXT 31-32.

### Assumptions every verdict depends on
- The fake SDP (tests/host/scratch_repo.py) stands for the SDP's layout and descriptors in the tests and the trial; the
  real tools ran only in the owner's A5.
- GNU make 4.3 and 4.4.1 behave as measured (make-probe.txt, block-trial.txt); `/proc/<pid>/exe` names the running
  file (Linux).
- A PASS of a check means none of its refusal conditions was met in that run; it shows nothing about inputs not tried.

### Stated limits (docs/build-chain.md, "Added by T-01f (R286)"; plan section 7)
- A second process that writes the SDP or `build/` while a build runs, between a check and the read it speaks for
  (t01e-r1's C1 and D1): each check speaks only about the bytes it read.
- The SDP's headers and libraries that qcc reads are not checked against the package descriptors (C3).
- With `-p`, make prints its database, the environment's values included, before the Makefile's refusal stops it
  (docs/build-chain.md: never run `make -p` here). A future make that records `--eval` under another name, or adds an
  option letter, passes the parse-time block; make-caller still refuses such a flag in the recipe.
- Under 4.4.1, the environment's `MAKEFLAGS=-f FILE` makes make read FILE instead of the Makefile (T-01d's limit; the
  A5 trial's K4 case shows it again, nothing built).
- Rows 7, 8 and 10 of plan 1.3; an odd-named GIT_ variable passes through bash to git unchanged (not program text).

### UNVERIFIED (not run or not checked)
- `make qemu` with the real QEMU (the tests use a fake runner); the block under makes other than 4.3 and 4.4.1.
- `host/hero_page.py`: `<!--` is not escaped in the page's JSON (plan section 7, from reading only; not this card's
  file).
- The session's effort setting.

### Deviations from the plan, and open questions
- The stop at NEXT 30 (plan section 2's rule) moved the fix commit to NEXT 31; R289 accepted the E2u change.
- mutants.py's M2 search text: plan 1.6's fragment without its two quote marks (the substitution unchanged; R290
  accepted it).
- Scripts not in the plan: `a6_guarded.py` (the baseline-guarded part of A6), `a5check_seeds.py` (A5.8 and A5.9 shown
  failing), `e2u_mutant.py` and `honest_recipes.py` (stop-fix), `fb1r_attribution.sh`, and `a5_copy.py` (T-01e's with
  T-01f's paths, decode.txt among the byte copies, nine A5 lines). `a3.sh` gives its test a HOME and TMPDIR outside the
  repository. Each writes only under `build/` or prints.
- The red of R289's changed E2u test was recorded only in NEXT 32 (`red-e2u-214db3d.txt`), after the fix commit.
- Open: none from the builder.

### Mistakes this round
- Plan (NEXT 29, plan section 10): the first command of the card's work used the form the card fixes (`sed
  "s#$HOME#~#g"` on two paths; it ran with the session's HOME and made nothing else); the block's first trial refused
  every honest call (`$(foreach)` joins empty results with spaces; `$(strip)` fixed it) and the second missed `--eval`;
  make_probe.py's first runs read `-p`'s database as "the recipe ran".
- Red and stop (NEXT 30, stop-fix.md): a `cd` inside a `{ ...; }` group moved the shell before a relative `cp` (twice);
  ResourceWarnings split unittest's result lines in a first quick try (redgreen gained `-W ignore::ResourceWarning`
  before the formal runs); a fake traceprinter's shell quotes in a Python string were swallowed (rewritten as a raw
  string before any run).
- NEXT 31 (stop-a5.md): mutants.py's M2 text was copied from plan 1.6 and never tried against the source before its
  first run (its one-place check caught it); a `cd` inside a scan command moved the shell's working directory (the
  next command named its paths absolutely). stop-a5.md first spelled A5 item 4's path pattern in prose; reworded
  before its commit.
- NEXT 32: the red of R289's changed test had not been recorded (found while writing this report; run now, A1).

### Lessons for CLAUDE.md (owner applies)
- A mutant's search text is tried against the source before the run: plan text that quotes a fragment of a string
  literal with the literal's own quote marks matches nothing (T-01f M2; the script's one-place check caught it).
- A committed document that spells a guard's search pattern trips the guard as a script would: describe the pattern
  in words (T-01f stop-a5.md; A5 item 4 searches every tracked file but host/a5-check.sh, host/a5-check.sh 84 and
  148, read, not run on such a file).
- A diff of a file that holds a guard's pattern is made with GNU `diff -U0`, not `git diff`: git's hunk header quotes
  the nearest "function" line, which can be the pattern line (T-01f fix-proposal.diff).
- A parser of `unittest -v` result lines runs the tests with `-W ignore::ResourceWarning`: a warning printed between a
  test's name and its result splits the line (T-01f stop-fix.md).
- When a new check that runs first makes an old test case unreachable for the older check, the stop gives the proof
  that no input reaches it; the case then expects the new check's exact line, shown red on the old code, and the
  older check stays exercised by another case that a mutant passes (T-01f R289, E2u).
- GNU make: `$(foreach)` joins empty results with spaces, so `$(strip)` a list before `ifneq ($(list),)`; both 4.3 and
  4.4.1 keep `--eval` in the raw MAKEFLAGS as the reference ` $(-*-eval-flags-*-)`, not its text; `-p` prints the
  database, the environment's values included, even when a parse-time `$(error)` stops make (T-01f plan, block trials).

### The owner's first step
None before the lead's triage of this report; after it, the next card in R287's order (T-04f). No further Codex round
on the build chain (R287).
