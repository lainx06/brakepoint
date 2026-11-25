## T-01e report: build chain, the t01d-r1 fixes (the child make, the card text, the folder name, traceprinter, ELF entry)

Card `docs/tasks/T-01e.md` (R280, R281; plan ruling R282, stop rulings R283, R284). NEXT 25-28 in two sessions (NEXT
25-26, then NEXT 27-28), compaction: none in either. Builder: Opus 5.5 (`claude-opus-5-5`); the card names effort
xhigh, and the effort setting can't be read from inside a session (UNVERIFIED). Start commit f3b2e38. Not pushed. No
QEMU ran in this card; no network was used.

| Step | Commit | Exit code | Result |
|---|---|---|---|
| Plan (NEXT 25) | f836571 | suite 0 | plan.md; facts.txt (the SDP's traceprinter and its descriptor, F1-F8), make-probe.txt (4.3 and 4.4.1), gitname.txt (D1g measured); host 1486 + tools 56/35/31/62/42/7, hero 56 |
| Red (NEXT 26) | d9c30b7 | red 1, red_check 0 | 39 tests: 35 red for their named reasons and 4 controls on clean clones of f3b2e38 and d9c30b7; the red tree's suite failed exactly the 35; `locks/card` = T-01e |
| Stop (NEXT 26) | dc868b1 | suite 2 (the red set; no fix committed) | fixes not committed: 14 existing tests failed only because the new checks refuse earlier (plan section 2's stop rule); stop-fix.md Q1-Q4, fix-proposal.diff |
| Ruling R283 (lead) | 7d53f5a | - | the 14 changes accepted (Q1, with a condition), the forks recorded (Q2), `--norc` in this card (Q3), order (Q4) |
| Fixes (NEXT 27) | 58579bd | suite 0 | Makefile, host/build_tools.py, docs/build-chain.md, 6 test files; host 1527 + tools 56/35/31/62/42/7, hero 56, 0 failed |
| Stop before A5 (NEXT 27) | 16aad7a | suite 0 | green 120/120 on a clean clone; NR red on f3b2e38; B2s mutants; A3, A4, A6; A7 trial; the A5 trial 11/11; stop-a5.md |
| Ruling R284 (lead) | 1a3cbb6 | - | 58579bd and its evidence accepted; a5.sh and a5_check.py approved |
| Owner's A5 and A7 (R284) | (owner, at 1a3cbb6) | 0, 0 | `a5=PASS` on the real SDP (make 4.4.1; 24 programs; the real traceprinter); `baseline gate: PASS`, `exit=0` |
| This report (NEXT 28) | this commit | suite 0 | `a5/` (the owner's A5, copied), `a7-owner.txt`, A6 listing and control, this file |

### Acceptance
- **A1 PASS** (red): `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C bash docs/evidence/T-01e/redgreen.sh red-f3b2e38
  f3b2e38 tests/host/scratch_repo.py tests/host/test_t01e_units.py tests/host/test_t01e_build_chain.py
  tests/host/test_t01e_paste_sdp.py`, then `red_check.py` -> 39 tests, **35 RED-OK, 4 CONTROL-OK** (C1w, E1c, E1s,
  `test_e2u_the_entry_inside_passes`), `red_check: 0 wrong`, counts equal to unittest's Ran totals
  (`red-check-f3b2e38.txt`). The same on a clean clone of d9c30b7 (`red-check-d9c30b7.txt`). The two tests added by
  R283: `redgreen.sh red-q-f3b2e38 f3b2e38 <helper, units, build_chain>` -> **NR FAIL** in both cases (the line
  `/etc/bash.bashrc: line 7: PS1: unbound variable`), **B2s ok** (a control); the other 23 tests of those files the
  same result and failure lines as in `red-f3b2e38.txt`, 23 of 23 (`red_compare.py` -> `red-q-compare.txt`).
- **A2 PASS** (green): `redgreen.sh green-58579bd 58579bd tests/host/scratch_repo.py tests/host/test_t01e_units.py
  tests/host/test_t01e_build_chain.py tests/host/test_t01e_paste_sdp.py tests/host/test_git_guard.py
  tests/host/test_ktrace_decode.py tests/host/test_sim_image.py tests/host/test_t01d_units.py` -> **120 of 120 ok**,
  exit 0, each file "as committed at 58579bd" (`green-58579bd.txt`). `make host-test` and `make hero-test` exit 0 on
  the fix tree, the stop-a5 tree and this report's tree (`suite-58579bd.txt`, `suite-stop-a5.txt`,
  `suite-report.txt`). The T-01d tests and K1-K5 are in host-test.
- **A3 PASS**: `bash docs/evidence/T-01e/a3.sh 58579bd` -> the M test lists the seven inputs (PROFILE 68, MUTANT 79,
  SECPOL_MODE 109, CTRL 589, NAME 590, RUN 693, RUN_DIR 694); with `SEEDED := x` appended to a clone's Makefile it
  fails: "M: 8 names without override, not the seven inputs: SEEDED"; `A3 PASS` (`a3.txt`).
- **A4 PASS**: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C python3 -I -B host/freeze_check.py . T-01e` at 58579bd
  (0 tracked changes) -> `checker_v7_changed_files=0`, exit 0 (`a4-58579bd.txt`). After 58579bd only files under
  `docs/evidence/` and `docs/tasks/` changed (`git diff --name-only 58579bd HEAD` outside them: 0 files).
- **A5 PASS** (owner, the Ubuntu terminal app, the SDP loaded, 2026-11-25T16:47:08Z, at 1a3cbb6): `bash
  docs/evidence/T-01e/a5.sh 58579bd` -> A5.1 make target at f3b2e38 exit 0; A5.2 make target at 58579bd exit 0; A5.3
  make image PROFILE=none exit 0, manifest 14125 bytes; **A5.4** make image PROFILE=trace exit 0, the manifest's
  `traceprinter_package=com.qnx.qnx800.target.microkernel.tools 0.1.0.00132T202605281115L`, `traceprinter_sha256=
  b0da37a4…` and one `stage/bin/traceprinter` line with it (the real traceprinter passed sdp-target's checks); A5.5 the
  stamp's 24 program_sha256 lines equal to the 24 files; A5.6 the same 24 program names, `.text`, `.rodata` and `.data`
  EQUAL for 24 of 24 (whole files byte-identical: 24, not a condition); A5.7 make deploy PROFILE=none exit 0, its
  sub-make's stamp `make_source=sdp com.qnx.qnx800.host.linux.x86_64.build.thirdparty 0.0.1.00282T202404151301L` with
  green's make_sha256; `a5=PASS` (`a5/a5.txt`). Copied into `a5/` by `python3 -I -B docs/evidence/T-01e/a5_copy.py`
  (env -i): 14 files, no line held the home folder, every SHA-256 the same before and after (the five byte copies
  included); `a5_check.py` on the copy prints the same 8 lines (`a5/copy.txt`).
- **A6 PASS**: `bash docs/evidence/T-01d/a6_listing.sh f836571 d9c30b7 dc868b1 58579bd 16aad7a` -> PASS each (12, 19,
  22, 9, 29 files) (`a6-listing-report.txt`); control be94658: FAIL naming docs/checker-rules.md, host/a6_check.py,
  host/evidence.py (`a6-control.txt`). This report's commit: the lead's listing (it adds only files under
  docs/evidence/T-01e/).
- **A7 PASS** (owner, after A5, at 1a3cbb6): WORKFLOW's gate command with `B=fbc7860` -> `baseline gate: PASS (every
  row equal, every guarded file unchanged before and after the checker ran)`, `exit=0` (`a7-owner.txt`, as pasted).
  No file this card changed is guarded (`a7-guarded.txt`); the builder's sandbox trial at 58579bd gave the same
  (`a7-trial.txt`). No new baseline.
- **A8**: this file.

### What the card changed (58579bd; `docs/build-chain.md` states each for readers)
- **B1 (scope 1):** `override MAKE := /proc/$$PPID/exe`; every sub-make target sets `CRASHLAB_MK_PARENT_MAKE` from
  `build_tools.py make-parent`, and each sub-make's make-caller refuses "this make is not the file its parent make
  checked" (real path and SHA-256, as make-id checks the parent).
- **B2 (scope 2):** `make image` runs `src_stamp.py tracked` before anything is staged and refuses unless
  `tracked_blob_mismatches=0`, naming each file.
- **C1 (scope 3):** `CARD` comes from `build_tools.py card-id` (O_NOFOLLOW, a regular file, exactly `<id>\n`, the loop's
  pattern `^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$`); `CARD_CHECK` in every target that uses the card; card-check keeps its T
  rule (R282 Q3).
- **D1 (scope 4):** make-caller refuses a CURDIR outside `^/[A-Za-z0-9_./+-]*$` (in R282 condition 1's words) or not
  the recipe's folder, and a GIT_* name outside `^GIT_[A-Za-z0-9_]+$` (named as JSON); it is first in git-guard,
  require-qnx and ktrace-decode. ktrace-decode writes the home folder as `~` with `build_tools.py tilde-file` (HOME as
  data); HOME is not refused (R282 Q5).
- **E1 (scope 5):** `sdp-target`: QNX_TARGET's real path must be `realpath(QNX_BASE/target/qnx)`; traceprinter must
  be a regular file, listed once with its SHA-512 in a package descriptor, and pass `elf_problem()`, before it is
  staged; the staged copy's SHA-256 is checked; its three lines go into the manifest, `manifest-check --extra
  traceprinter=<sha256>`. ktrace-decode's host traceprinter gets sdp-tool's descriptor check (R282 Q8).
- **E2 (scope 6):** `elf_problem()` refuses unless an executable PT_LOAD with `p_filesz >= 1` holds the entry point in
  its file bytes (no wrapping arithmetic).
- **R283 Q3:** `.SHELLFLAGS` is `--norc -p -euo pipefail -c`.

### Builder findings (R282 Q5, Q8 joined them to R280's table; R283 Q3), each fixed here with its test
| ID | Finding | On f3b2e38 | Fix | Test |
|---|---|---|---|---|
| D1g | an environment variable's *name* is pasted as shell text: STAMP_ENV's `env -u <name>` for every GIT_* name in `$(.VARIABLES)` | `GIT_X$(touch${IFS}gitname-marker)` in the environment: `make target`, `image`, `git-guard` made the marker, then refused (`gitname.txt` G3; `red-f3b2e38.txt`) | make-caller checks each GIT_* name, first in each recipe that pastes them | D1g |
| D1q | ktrace-decode pasted QNX_HOST (its traceprinter line) before any check | QNX_HOST through a folder named ``sdp`{touch,qnxhost-marker}` ``: marker made, exit 2 (`red-f3b2e38.txt`) | make-caller first in ktrace-decode | D1q |
| D1h | ktrace-decode's `sed -i -e "s#$${HOME}#~#g"` made the caller's HOME sed program text (`#` ends the `s` command; GNU sed's `e` runs a command) | HOME `/h#b#;e touch <m>;s#c`: marker made, exit 0 (`red-f3b2e38.txt`; the plan had it from reading only) | `build_tools.py tilde-file` replaces HOME as data; HOME not refused (R282 Q5) | D1h (no command runs; a plain HOME still shows `~`) |
| KT | ktrace-decode's host traceprinter was checked only for `-f` and `-x` | with an unlisted host traceprinter, `make ktrace-decode` exit 0 (`red-f3b2e38.txt`) | sdp-tool's descriptor check (R282 Q8) | KT |
| Startup files | a recipe's bash (`-p -euo pipefail -c`) runs `/etc/bash.bashrc` and `~/.bashrc` for its `-c` command when SHLVL is unset or 0 and stdin is a socket, or when `SSH_CLIENT`/`SSH2_CLIENT` is set; `-p` does not stop it | here `/etc/bash.bashrc` runs and fails at its line 7 under `-u`, which ends the startup files (`bashrc-probe.txt`, `norc-probe.txt`); `make target` printed its line twice per case (NR's red) | `--norc` first in `.SHELLFLAGS` (bash takes a long option only before the short ones: `-p --norc` is refused) | NR |

### Changed expectations (accepted: R283 Q1, Q2; plan section 2)
- **R283 Q1, 14 tests** (each with its reason in its comment; applied from the committed `fix-proposal.diff`,
  `fix-vs-proposal.txt`): `test_ktrace_decode` x9 (setUp lists the fake host traceprinter in the descriptor, as the
  real SDP lists its own: `host-tp-fact.txt`); `test_git_guard` `test_hidden_edit_of_a_staged_file_is_counted` and
  `test_sim_image` `test_a_hidden_fixture_change_is_a_mismatch`, `test_a_hidden_change_of_the_rows_is_a_mismatch`
  (B2 refuses the hidden edit before staging: they expect `<path> DIFF` and no manifest); `test_sim_image`
  `test_a_missing_or_symlinked_file_is_refused` (`locks/ktrace MISSING`, then `SYMLINK`); `test_git_guard`
  `test_make_still_refuses_a_redirect_on_the_command_line` (make-caller's refusal of a command-line non-input comes
  first). Q1's condition: B2s keeps `src_stamp.py staged`'s DIFF count exercised; it fails on two mutants
  (`b2s-mutant.txt`); `host/src_stamp.py` is unchanged.
- **R283 Q2:** the helper's target tree moved to `sdp/target/qnx`, so the `qnx8` path became `r.qnx_target` in
  `test_matrix_target.py` 327 (planned), `test_sim_image.py` 110 and `test_t01d_build_inputs.py` 308, 464 (named in
  d9c30b7's message).
- **Plan section 2:** `test_t01d_units.py`'s make-caller helper adds `CRASHLAB_MK_CURDIR`, and its CLI test passes a pid.

### Which tests each fork wrote, and the reading (R283 Q2)
In the NEXT 26 session, three forks of that session (the same model, Opus 5.5) wrote the three new test files in
parallel, one file each (stop-fix.md section 4; d9c30b7's message):
- `tests/host/test_t01e_units.py`: B1u (4 tests), C1i (2), E1m (2), E2u (2);
- `tests/host/test_t01e_build_chain.py`: B1, B1r, B1s, B1p, B2, B2a, B2d, C1, C1b, C1o, C1t (2), C1w;
- `tests/host/test_t01e_paste_sdp.py`: D1, D1b, D1m, D1g, D1q, D1h, KT, E1, E1t, E1u, E1l, E1x, E1r, E1c, E1s, E2.
The committed records do not say whether a fork or the session itself changed `tests/host/scratch_repo.py`, or wrote
the 14 test changes of fix-proposal.diff (UNVERIFIED). In this session (NEXT 27) I wrote B2s (`test_t01e_units.py`)
and NR (`test_t01e_build_chain.py`) myself; no fork or subagent ran in NEXT 27-28.
**Reading:** the NEXT 26 session checked every red run and read B1 and D1g against the plan's table (stop-fix.md
section 4). This session read all three files in full (NEXT 27-28; `test_t01e_paste_sdp.py` at NEXT 28), against the
plan's section 2. Each test's refusal is checked by its exit status, a reason in the output and the absence of what
the attack would have made (a marker, a stamp, a manifest, a decode record, or a qcc run). Weak points found, none
that lets a test pass on f3b2e38's code (A1 shows each red): B1p accepts "its parent make" or the bare name
`CRASHLAB_MK_PARENT_MAKE` anywhere in the output; E1 and E1t need only the word `QNX_TARGET`; KT and E1u need only
`traceprinter` and `listed`. Each also needs a non-zero exit and nothing made. Not changed (a test change after the
red run needs the lead's word).

### Tests
Every builder commit's suite was run before it, read, then the commit made by explicit path in a separate step. From
dc868b1 on, each ran in a clone holding the tree then committed as one scratch commit; the red and fix suites of NEXT
26 held their files uncommitted (stop-fix.md section 1's limit). Plan f836571: host 1486 + tools, hero 56, 0 failed. Red d9c30b7: host 1525 run, the
failing tests exactly the 35 red ones, tools and hero pass. Stop dc868b1: the same red set (no fix committed). Fixes
58579bd and stop 16aad7a: host 1527 + tools 56/35/31/62/42/7, hero 56, 0 failed, 0 failure blocks. This report:
`suite-report.txt`. P01c-W1 not seen in any of them.

### Tool versions and exact command lines
- The owner's A5 (`a5/a5.txt`, `a5/green-stamp.txt`): Linux 6.18.58.1-microsoft-standard-WSL2 x86_64; make on PATH
  the SDP's GNU Make 4.4.1 (`make_sha256=d22477d6…`, `make_source=sdp com.qnx.qnx800.host.linux.x86_64.build.thirdparty
  0.0.1.00282T202404151301L`); bash 5.2.21; Python 3.12.3; SDP base package 8.0.0.00141T202311271501L; gcc package
  8.0.500, `x86_64-pc-nto-qnx8.0.0-gcc (QNX8.0.0-rfe1c11236e8a392fdc575fe111bbc8aa4f10d82b-500) 12.2.0`; qcc
  `com.qnx.qnx800.host.linux.x86_64.qcc 8.0.0.00121T202510081309L` (`qcc_sha256=97beb779…`); git 2.43.0, pinned
  (`git_sha256=eb54b535…`); `MAKEFLAGS=-I~/qnx800/target/qnx/usr/include`; no loader variable set. Command lines:
  `make -C build/t01e/a5/start target`, `make -C build/t01e/a5/green target`, `… image PROFILE=none`, `… image
  PROFILE=trace`, `… deploy PROFILE=none`. No QEMU.
- The builder's sandbox: GNU Make 4.3 (`/usr/bin/make`), and a copy of the SDP's 4.4.1 for make-probe.txt and the A5
  trial; bash 5.2.21; Python 3.12.3; git 2.43.0; QNX_HOST unset (the scratch tests use the fake SDP). Every probe,
  test and suite ran under `env -i` with named variables (R282 condition 3; the commands are in each record and in
  stop-fix.md, stop-a5.md section 7).

### Hashes (SHA-256)
- Code at 58579bd (= HEAD's code): Makefile `cbc27c6284dee6064d0572adf8eb00b04431be7012e556f16f25cc8cb5ad5e44`,
  host/build_tools.py `1937717a5074f1c549472686272e2a2d3a53e399983950668b78e055ad1b3924`, host/src_stamp.py
  `d79581a552c5497fe83c733c2456fba04d8d0f775d2f855dfce07d3d0cf10592` (unchanged since T-01d), docs/build-chain.md
  `900c19bfda6a1bf6eaa8ea348d617cf2ef3fa4337c53706def8f4b0d2290e574`, tests/host/scratch_repo.py
  `e6811e1648e13085bf27aa46221595ad26917cda7743ed83db5c19b5af93cc24`.
- The owner's 24 programs: `a5/green-bin.sha256` (its own SHA-256 `761445d17bceba53dac4d1e0e64c9b2e13e802f3d1e7743a1f2a4bfe8e4896ff`,
  equal to `a5/start-bin.sha256`'s and to T-01d's A5 list's), each equal to its stamp line. The real traceprinter
  `b0da37a44041f4d8ba14bb542367d4449baa63726412ff67724434b5a93cc7a6` (in the trace manifest and plan fact F2). Every
  copied file's SHA-256: `a5/copy.txt`.
- Scripts: a5.sh `cc1c4d45…`, a5_check.py `a8b0385d…`, a2_sections.sh `9f838080…` (in `a5/a5.txt`, equal to the trial's
  and to R284's); the test files' SHA-256 in each red and green record's header.

### Commit
f836571 (plan), d9c30b7 (red), dc868b1 (stop), 58579bd (fixes), 16aad7a (stop before A5), and this report's commit.
The lead's rulings: 1182bf4 (R282), 7d53f5a (R283), 1a3cbb6 (R284). Not pushed.

### Model / effort, escalation
Opus 5.5 in both sessions (effort setting UNVERIFIED); three forks of the NEXT 26 session, the same model, for the
three test files; no escalation, no compaction.

### Assumptions every verdict depends on
- The fake SDP (tests/host/scratch_repo.py) stands for the SDP's layout and descriptors; the real tools ran only in
  the owner's A5.
- GNU make 4.3 and 4.4.1 behave as measured (make-probe.txt); bash 5.2.21's startup-file rules as measured
  (`bashrc-probe.txt`, `norc-probe.txt`); `/proc/<pid>/exe` names the running file (Linux).
- A PASS of a check means none of its refusal conditions was met in that run; it shows nothing about inputs not tried.

### Stated limits (docs/build-chain.md, "Added by T-01e")
- A planted *parent* make (T-01c's limit): sub-makes run the parent's file; nothing new binds the parent itself.
  `/proc/<pid>/exe` needs Linux's /proc.
- tracelogger is hashed from the checked target tree but not checked against a descriptor; the SDP files mkqnximage
  puts into the image from QNX_TARGET are not checked one by one.
- `make -o target target` skips the build and records nothing; an untracked file outside `target/` does not stop an
  image; run folders of non-T cards are not accepted by the run targets.
- A5.7 does not tell the fix from the start commit: in the owner's environment the SDP's make is also the first `make`
  on PATH; the B1 tests (a planted make) do.
- For T-04f's README (R283): a checkout path may hold only letters, digits and `_ . / + -`; with the real qcc a space
  would already have split PATHMAP (UNVERIFIED there).

### UNVERIFIED (not run or not checked)
- `make matrix-judge` and `make qemu` under `-p` and `--norc` (no test runs them; require-qnx, features, trace and
  secpol were run once at 58579bd: `cond3-norc.txt`).
- The bash children of host scripts that recipes call, and other machines' startup files; the cause of the
  SSH_CLIENT trigger (not read in bash's source).
- Who changed `scratch_repo.py` and the 14 tests in NEXT 26 (a fork or the session; above).
- The session's effort setting; where NEXT 27's empty `MODEL_API_KEY` name came from (R284: the owner deleted the
  Windows variable; a Windows restart clears it, outside this card).

### Deviations from the plan, and open questions
- Three test files where the plan named two (R283 Q2: accepted); the `qnx8` changes in two files outside the plan's
  list (R283 Q2: accepted); KT and E1s added (R282); B2s and NR added (R283).
- The stop at NEXT 26 (plan section 2's rule) moved the fix commit to NEXT 27.
- T-01d's `cond3_runs.py` run again at 58579bd for `--norc` (not asked).
- Open: the weak points of the reading section (B1p, E1, E1t, KT, E1u), if the lead wants them tightened in a later
  card.

### Mistakes this round
- Plan section 10: the make probe's first run gave the injected name a `;`, so `env` ran with no command and printed
  the whole environment (proxy credentials and an API-key variable, in the sandbox) into the session and an untracked
  `build/` file. Caught on reading; the file was overwritten, nothing committed. This led to R282 condition 3.
- NEXT 25: the plan's first suite run was stopped (a design error found while it ran), the plan corrected, the suite
  run again.
- NEXT 26: the first space probe put the fake SDP under the space too (it measured QNX_HOST's refusal, not CURDIR); the
  `qnx8` changes in two more files went in without a stop; the red and fix suites' clones held their files
  uncommitted; stop-fix.md first said every later suite used a scratch commit (corrected before its commit); the
  resume note's clock time was misread once.
- stop-fix.md section 5 said the socket case needs "SHLVL unset or below 2" from two measured values (unset and 2);
  measured at NEXT 27: unset and 0 trigger it, 1 does not (stop-a5.md section 3).
- NEXT 27: I first planned to say T-01d's `cond3_runs.py` "would now be refused" without running it; run, it passed,
  and the sentence was not written.

### Lessons for CLAUDE.md (owner applies)
- Every probe and test that runs make, env or a tool runs with an environment built for it (`env -i` plus the named
  variables it needs), never the session's own; no command is used whose output can include the environment's values
  (list names with `compgen -e`). `env` given options but no command prints the whole environment: a probe that pastes
  text into a command keeps the command whole (T-01e plan section 10, R282 condition 3).
- An environment variable's *name* is text too: make's `$(.VARIABLES)` lists a name holding `$(...)`, and a recipe
  that pastes names runs it. Check names against a plain pattern before any line pastes them (T-01e D1g).
- A value substituted into a program's text (`sed "s#$HOME#~#g"`) is program text for that program: replace it as data
  (`python3 -I`, `str.replace`) (T-01e D1h, R282 Q5).
- bash runs `/etc/bash.bashrc` and `~/.bashrc` for a `-c` command when SHLVL is unset or 0 and stdin is a socket, or
  when SSH_CLIENT is set; `-p` does not stop it. Recipes use `--norc`, and bash takes long options only before the
  single-letter ones (T-01e R283 Q3).
- A fact measured at two values is stated as those values, not as a range between them (T-01e, stop-fix.md's SHLVL).
- When a new check refuses earlier than an old test's step, the old test stops reaching the later check: keep that
  check exercised by a test of its own, and show the test failing on a mutant (T-01e R283 Q1, B2s).

### The owner's first step
None before the lead's triage of this report; after it, the Codex round `t01e-r1` on this card's close (approved, R281).
