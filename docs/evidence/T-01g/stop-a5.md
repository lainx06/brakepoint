# T-01g stop before A5: red dce6eda, the fix 12cead3, green, A3, A4, A6, mutants m1-m10, the stamp comparison, R316's manifest reading, the A5 trial, and the owner's A5 and A7 commands

Card `docs/tasks/T-01g.md` (b6fb141; plan accepted by R316 at 4da4358). NEXT 51 (next.sh: number 51, sha256
`a0adf628db14dee67a489b1c4af6894637105cf102040a52da38658c27646c89`, print 5 of 12 on 2026-11-29). Builder: Opus 5.5
(`claude-opus-5-5`); effort xhigh per NEXT 51 (not readable from inside the session: UNVERIFIED). A fresh session,
started from `~/crashlab-resume.md` and 4da4358; **compaction: none** when this file was written. Start commit
**b6fb141**; plan **4ca846a**; R316 **4da4358**; red **dce6eda**; fix **12cead3**; this file's commit holds evidence
only. Nothing is pushed. No QEMU, no network. Every probe, test and suite run here ran with an environment built for
it (`env -i` plus named variables: PATH, HOME, LC_ALL, TMPDIR, and the test's own), or in this session's shell, which
had not loaded the SDP (`compgen -e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)'` printed 0 before each
suite); no command printed the environment.

## 1. Results (the command of each is in section 6; every output is in this folder)
| Step | Exit | Result |
|---|---|---|
| A1 red, clean clone of b6fb141 (`redgreen.sh red-b6fb141`, the two test files copied in) | 1 | GC0, GC0m, GC1 and GU1-GU7 FAIL, GS2c, GS2b, GS2m, GS2n, GK ok; `red_check.py`: **0 wrong**, 15 named, 15 ran = unittest's Ran totals (8 + 7); each failure block's first line is exactly its tag and named reason (GC0: `make image PROFILE=matrix exited 2, not 0; its refusing lines: build_tools: refusing: the stamp names the program reference twice`; GC0m: the same line through `make matrix`, the runner ran 0 times; GC1: matrix-ctl exited 0, image the "twice" line; GU1-GU7: `matrix-program exited 2, not N; stderr begins: T-01c (scopes 3 and 4, ...` (the usage text: no such command)) (`red-b6fb141.txt`, `-run.txt`, `red-check-b6fb141.txt`) |
| The suite on the red tree (HEAD 4da4358, the red files untracked, locks/card=T-01g) | 2 | host-test **1575 run, 19 failures in exactly the 10 red tests** (GC0 1, GC0m 1, GC1 1, GU1 1, GU2 1, GU3 3, GU4 3, GU5 2, GU6 4, GU7 2); the nine tools folders run directly, each PASS (56, 35, 31, 39, 62, 3, 42, 7, 4); hero-test 56 PASS; red files unchanged after it; 0 kernel fault lines (`suite-red.txt`). `red_check.py` over the whole suite output: the 10 RED-OK, 1528 others CONTROL-OK; its count line cannot hold there (23 method names repeat across classes; see `suite-red.txt`) (`red-check-suite.txt`) |
| The red commit dce6eda | - | 15 files: locks/card, the two test files, redgreen.sh, red_check.py, suite_summary.py and the red records (`a6-listing.txt`) |
| A1 red, clean clone of dce6eda (both test files as committed) | 1 | `red_check.py`: **0 wrong**, the same 10 red and 5 controls (`red-dce6eda.txt`, `-run.txt`, `red-check-dce6eda.txt`) |
| The suite on the fix tree (HEAD dce6eda and the three fix files) | 0 | host-test **1575 PASS** and its nine tools folders PASS; hero-test **56 PASS**; 0 failure blocks; the three files unchanged after it (`sha256sum -c`); 0 kernel fault lines (`suite-fix.txt`) |
| The fix commit 12cead3 | - | `git show --name-only`: exactly Makefile, docs/build-chain.md, host/build_tools.py; their blobs' SHA-256 the files the suite ran on; Makefile and host/build_tools.py `cmp`-equal to dce6eda plus `build/t01g/draft-fix.diff` (the draft the tests were tried on before the red commit); every other path unchanged since dce6eda (`fix-check-12cead3.txt`) |
| A2 green, clean clone of 12cead3 (both test files as committed) | 0 | **15 of 15 ok** = unittest's Ran totals (8 + 7); tmp files left: 0 (`green-12cead3.txt`, `-run.txt`); `make host-test` and `make hero-test` exit 0 on the fix tree (the row above) |
| A3 (`a3.sh 12cead3`) | 0 | the M test prints the 7 inputs (PROFILE 93, MUTANT 104, SECPOL_MODE 134, CTRL 618, NAME 619, RUN 732, RUN_DIR 733); with `SEEDED := x` appended to the clone's Makefile: `M: 8 names without override, not the seven inputs: SEEDED`; `A3 PASS` (`a3.txt`) |
| A4 (`host/freeze_check.py . T-01g`, the tree at 12cead3, 0 tracked changes) | 0 | `checker_v7_changed_files=0`; `lab_freeze=none` (`a4-12cead3.txt`) |
| A6 (`T-01d/a6_listing.sh 4ca846a dce6eda 12cead3`; `T-01f/a6_guarded.py`, the same three) | 0, 0 | `A6 PASS` for each: 9, 15 and 3 files; none among the 19 `guarded` keys of `tests/baseline/verdicts.json` at fbc7860 (`a6-listing.txt`, `a6-guarded.txt`). This commit is listed in the report |
| Mutants (`mutants.py 12cead3`), first try, m1-m9 | 0 | `mutants: 0 wrong`; but no mutant names GU7 (section 3) (`mutants-try1.txt`) |
| Mutants, m10 added | 0 | **`mutants: 0 wrong`**: each of m1-m10 changes exactly one place; each named test ran (`ran=1`), FAILed, and its first failure line starts with its tag and holds the text named for that mutant (17 runs, CAUGHT); every one of the 15 new tests is caught by at least one mutant; on the clean fix all 15 pass (`mutants.txt`) |
| The stamp comparison (`stamps.py b6fb141 12cead3`) | 0 | `stamps=PASS`: ctl-x's stamps (3091 bytes each) differ only in `git_commit=`; the calibration stamp at 12cead3 (3007 bytes) is b6fb141's (3097 bytes) without its second `program_sha256 ... reference` line (line 53, equal to line 41) and with another `git_commit=`; inputs checked to exist, be non-empty and have the expected size first (`stamps.txt`, `stamps/`) |
| A5 trial (`a5_trial.py 12cead3 12cead3 --overlay`), first try | 1 | 8 of 10: `a5=FAIL` with A5.7 the only FAIL, a fault in a5_check.py (section 3) (`a5-trial-try1.txt`) |
| A5 trial, a5_check.py's A5.7 pattern corrected | 0 | **10 of 10** (`a5-trial.txt`): seven refusals (a GIT_* variable, MAKEFLAGS set, QNX_CONFIGURATION unset, no argument, an unknown commit, a tree that is not clean, an existing output folder); the full run with a copy of the SDP's make 4.4.1 by its full path, `env -i`, no MAKEFLAGS: every command as wanted (start: 0, 0, image 2 with the "twice" line, no manifest; fix: 0, 0, then 0, 0, 0), A5.1-A5.7 PASS, `a5=PASS`; 24 programs, sections EQUAL 24 of 24 (the fake objcopy) |
| R316's added item, on the trial's calibration manifest (git_commit 12cead3) | 0 | `manifest_read.py`: `a6_check.matrix_manifest_problems(manifest, 'reference')`: **0 problems**; `evidence_in.manifest_sha(manifest, 'stage/bin/reference')` = matrix_ctl_bin_sha256, one line; stage/bin/simd found; `manifest_read=PASS` (`a5-trial.txt`, its end). The real SDP's manifest is A5's (section 5) |
| a5_check.py's and manifest_read.py's conditions shown failing (`a5check_seeds.py`) | 0 | control `a5=PASS`; 17 seeds, at least one per condition A5.1-A5.7, each `a5=FAIL` with exactly its condition FAIL; manifest_read.py: control PASS, 3 seeds each exit 1 with its line: `a5check_seeds: 0 wrong` (`a5check-seeds.txt`) |
| A7 trial: the owner's gate command, in the sandbox, at 12cead3, `B=fbc7860` | 0 | `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)` (`a7-trial.txt`). The owner's own run is still to come |
| The suite before this commit (HEAD 12cead3, this folder's new files untracked) | - | `suite-stop-a5.txt` (read before the commit; the hand-off line gives its result) |

## 2. R316, as done
- **Q1, Q2:** in the calibration case the stamp keeps make target's one line for `reference` and matrix-ctl writes none
  (GC0, stamps.txt); every other case appends as before (GK; ctl-x's stamps equal but for git_commit); scope 2's cases
  are refused by the unchanged make image with today's lines on both commits (GS2c, GS2b, GS2m, GS2n, controls in
  every run above). `stamp_programs`, `programs`, `manifest-check`, `wanted_programs`, `elf-check` and
  `host/matrix_input.py` are unchanged (fix-check; `git show 12cead3`: build_tools.py gains one function, one `elif`
  in `main()` and its docstring entry, and nothing else of it changes).
- **Q3:** `locks/card` is `T-01g` from dce6eda; the close commit sets it back to `T-04f`.
- **Q4:** the new tests build their own scratch repositories with `minimal_env=True`; `tests/host/scratch_repo.py` and
  `tests/host/test_matrix_target.py` are unchanged.
- **Q5:** A5's makes run in build-q4a.sh's form (section 5).
- **Q6:** R315 at the end of `docs/tasks/S-02.md` is the owner's (4da4358); nothing of the builder's.
- **Q7:** GC0m beside GC0, red and green as planned.
- **The added item:** run, on a manifest alone, on the host, with no CHECKER_PATHS file edited (manifest_read.py only
  imports `host/a6_check.py` and `checker/evidence_in.py` by path): on the fake SDP's calibration manifest, no
  refusal (section 1). On the real SDP's manifest it is still to be run (A5's output, section 5): UNVERIFIED until then.
- **Section 7's last item** (matrix-ctl does not read the stamp's `mutant=` line) is a finding for the T-12 list and
  Gate B; no change in this card.
- docs/build-chain.md's sentence names R316. A1's start commit is b6fb141.

## 3. Notes and deviations (for the lead; nothing here changes a ruled point)
- **m10 is new.** The plan's mutant table names no mutant for GU7 (the argument count and an unreadable stamp), and
  the card's scope 3 asks for each new test to be shown failing on a mutant. m10 (`if len(args) < 5:` becomes `< 4`)
  is caught by GU7 (four arguments read as a case with no own source: exit 0, not 1). The first try's record, made
  by mutants.py before m10 was added, is kept (`mutants-try1.txt`); it was otherwise the same, 0 wrong.
- **a5_check.py's first fault, found by the trial.** Its A5.7 pattern required a space before `.text`, which
  `SECTION_LINE`'s `": "` had already taken, so A5.7 could not pass (sections.txt showed 24 of 24 EQUAL). Corrected
  (one regular expression, a comment naming it); the first trial's record is kept (`a5-trial-try1.txt`, made with the
  faulty a5_check.py). `a5check_seeds.py` then shows every condition failing once.
- **New files the plan does not name:** `stamps.py` (the plan's "stamp comparison" was under redgreen.sh; it is a
  script of its own, since redgreen.sh runs test files), `manifest_read.py` (R316's added item), `a5check_seeds.py`
  (CLAUDE.md T-01 M5, T-01f's form), `suite_summary.py` (the suite records, home as `~` and the sandbox's TMPDIR as
  `<tmpdir>`, both read as data). None of them changes a check of the lab.
- **Stricter than planned:** red_check.py compares each failure block's whole first line, not a part of it; GU6 has a
  fourth case (one malformed program line in ELF_CHECK); GC0 also checks that the stamp's line is make target's own,
  and GC1 that matrix-ctl left the stamp byte-equal.
- **Before the red commit,** the 15 tests were tried once on a draft of the fix in a scratch clone under build/ (all
  passed); the fix commit is that draft byte for byte (fix-check). That try is not evidence; green-12cead3 is.
- The fake qcc makes identical programs in both clones, so the trial's sections are EQUAL by construction; it shows
  a5.sh's and a5_check.py's branches, not the real compiler (section 7).

## 4. The design, in one paragraph (the fix, `git show 12cead3`)
`make matrix-ctl`, after the controller's elf-check, runs `build_tools.py matrix-program STAMP NAME CTRL ELF_CHECK
$(GROUPS)` and appends its output in place of the elf-check's program line. `matrix-program` prints the elf-check's
`program_sha256` lines unchanged, except when CTRL is `target/<g>/NAME.c` for a g of `$(GROUPS)` and the stamp holds
exactly one well-formed line for NAME: then the elf-check must hold one well-formed line for NAME with that SHA-256,
or it refuses (`build_tools: refusing: the calibration build's <NAME> has sha256 <new>, but the stamp's line for the
lab's own <NAME> (make target) is <old>: the rebuilt program is not the lab's binary (T-01g)`), and it prints nothing.
When it printed nothing, matrix-ctl prints `the calibration build: <NAME> is the lab's own binary (the stamp's program
line for it); no second line`.

## 5. A5 and A7: the owner's commands (after the lead has read this file; the Ubuntu terminal app, not VS Code's terminal; the repository root; at this file's commit)
```
git status --porcelain
. ~/qnx800/qnxsdp-env.sh
unset MAKEFLAGS
bash docs/evidence/T-01g/a5.sh 12cead3
```
- The first line must print nothing (a5.sh refuses a tree that is not clean, and `build/t01g/a5/` must not exist).
  a5.sh refuses unless QNX_HOST, QNX_TARGET, QNX_CONFIGURATION and QNX_CONFIGURATION_EXCLUSIVE are set, no GIT_*
  variable is set, and none of MAKEFLAGS MFLAGS GNUMAKEFLAGS MAKELEVEL MAKEFILES is set (qnxsdp-env.sh sets MAKEFLAGS,
  hence `unset MAKEFLAGS`, R316 Q5).
- It makes two local clones under `build/t01g/a5/` (start/ at b6fb141, green/ at 12cead3). Every make is the SDP's
  make by its full path, under `env -i` with HOME, PATH, the four QNX_ variables, `LC_ALL=C` and
  `PYTHONDONTWRITEBYTECODE=1`, stdin `/dev/null` (build-q4a.sh's form). In start/: make target, make matrix-ctl
  `CTRL=target/controllers/reference.c NAME=reference`, make image PROFILE=matrix. In green/: make target, make image
  PROFILE=none, then make target, make matrix-ctl (the same arguments), make image PROFILE=matrix. Then the sections
  of each program of the two first make targets (the SDP's `ntox86_64-objcopy`, `docs/evidence/T-01c/a2_sections.sh`).
- Expected (A5): the last line `a5=PASS`, exit 0; A5.2 shows the start commit's refusal line, A5.4 the fix commit's
  three steps exit 0. No QEMU, no network; it writes under `build/t01g/a5/` only (the clones too). Expected time:
  UNVERIFIED (three make targets of 24 programs and two images on the real SDP).
- **If A5.4 fails at make matrix-ctl with the "rebuilt program is not the lab's binary" line,** the real compiler
  made a different binary in the two compiles (plan 1.3): nothing is accepted, and the builder records both hashes
  and stops for the lead (no fallback). Any other FAIL: send the output; nothing is changed before the lead reads it.

A7, after A5, in the same folder (WORKFLOW.md's gate command, the owner's baseline commit fbc7860):
```
B=fbc7860; D=$(mktemp -d)
git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"
```
Expected: `baseline gate: PASS ...` and `exit=0` (the sandbox trial printed both at 12cead3, `a7-trial.txt`).

**After A5 and A7** (the builder, plan section 4 step 5): `build/t01g/a5/` copied into `docs/evidence/T-01g/a5/`
without the clones and with the home folder as `~` (by a `python3 -I` step); R316's added item run on the real
manifest (`manifest_read.py docs/evidence/T-01g/a5/green-manifest-matrix.txt reference`); the A7 output recorded;
`report.md` (A8); `locks/card` back to `T-04f` (Q3); `git fsck --full` before the close (R305); the suite; hand-off.

## 6. The commands behind section 1 (repository root, the builder's sandbox, no QNX_ variable set)
- Red: `timeout 1200 bash docs/evidence/T-01g/redgreen.sh red-b6fb141 b6fb141 tests/host/test_t01g_build_chain.py
  tests/host/test_t01g_units.py > build/t01g/red-b6fb141.txt 2>&1 < /dev/null` (exit 1); `python3 -I -B
  docs/evidence/T-01g/red_check.py build/t01g/red-b6fb141/run.txt` (exit 0). The same with `red-dce6eda dce6eda`.
- The red suite: `timeout 4500 bash build/t01g/suite-red.sh` (its commands in `suite-red.txt`'s header); the fix
  suite: `timeout 4000 bash build/t01g/suite-fix.sh` (make host-test, then make hero-test; `suite-fix.txt`).
- Fix-check: the shell lines whose output is `fix-check-12cead3.txt` (each section header names its command).
- Green: `timeout 1200 bash docs/evidence/T-01g/redgreen.sh green-12cead3 12cead3 tests/host/test_t01g_build_chain.py
  tests/host/test_t01g_units.py` (exit 0).
- A3: `timeout 900 bash docs/evidence/T-01g/a3.sh 12cead3` (exit 0). A4: `env -i PATH=/usr/bin:/bin HOME="$HOME"
  LC_ALL=C timeout 120 python3 -I -B host/freeze_check.py . T-01g` (exit 0). A6: `bash docs/evidence/T-01d/a6_listing.sh
  4ca846a dce6eda 12cead3` (exit 0); `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C python3 -I -B
  docs/evidence/T-01f/a6_guarded.py 4ca846a dce6eda 12cead3` (exit 0).
- Mutants: `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C TMPDIR="$TMPDIR" timeout 1800 python3 -I -B
  docs/evidence/T-01g/mutants.py 12cead3` (exit 0; the first try's the same command before m10).
- Stamps: `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C TMPDIR="$TMPDIR" timeout 900 python3 -I -B
  docs/evidence/T-01g/stamps.py b6fb141 12cead3` (exit 0).
- A5 trial: `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C TMPDIR="$TMPDIR" timeout 3000 python3 -I -B
  docs/evidence/T-01g/a5_trial.py 12cead3 12cead3 --overlay` (first try exit 1, second exit 0); seeds: `env -i
  PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C timeout 900 python3 -I -B docs/evidence/T-01g/a5check_seeds.py` (exit 0).
- A7 trial: WORKFLOW's three lines with `B=fbc7860`, under `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C
  TMPDIR="$TMPDIR" timeout 1500 bash --norc -c '...'`, preceded by a line printing B, D, HEAD and the tracked changes
  (0); the sandbox's TMPDIR written as `<tmpdir>` and the home folder as `~` by a `python3 -I` step (exit 0).
- Script SHA-256 (this commit): a5.sh `1b5e2acc4860…`, a5_check.py `3129b712f91a…`, manifest_read.py `a921641fa3ad…`,
  a5_trial.py `d309fa54b276…`, a5check_seeds.py `129eedb665c8…`, mutants.py `7d6e26ad8275…`, stamps.py
  `6763278d3975…`, a3.sh `54ceb3358767…`.

## 7. UNVERIFIED (not run or not checked)
- Everything on the real SDP: whether the real compiler makes `reference` byte-equal in make target and matrix-ctl at
  12cead3 (plan 1.3: three same-commit pairs were, at earlier commits), the sections at b6fb141 against 12cead3, and
  R316's reading of the real manifest. These are A5's.
- A7 on the owner's machine (the sandbox trial passed).
- The session's effort setting.

## 8. Mistakes this round
- a5_check.py's A5.7 pattern (section 3), found by the trial before any commit of it.
- mutants.py's first form named no mutant for GU7 (section 3), found by reading its output against the card's scope 3.
- The first resume-note update failed: the sandbox does not let a shell command write the home folder; it was then
  written with the editor tool (nothing in the repository).
