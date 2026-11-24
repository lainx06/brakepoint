# T-01d plan: build-chain inputs (no caller-set make variable, no line-break path, programs tied to the image)

Card: `docs/tasks/T-01d.md` (R273, R274; approved by the owner, "Approve, after T-04g"). NEXT 22 (its copy in the
resume note checked against next.sh's recorded SHA-256 `a0685762…`: equal). Start commit: `bb0ef31` (R275, T-04g
closed; HEAD when this plan was written). Builder: Opus 5.5 (`claude-opus-5-5`); the card names effort xhigh, and the
session's effort setting can't be read from inside it (UNVERIFIED). Compaction: none so far.

**Nothing is built yet.** This plan changes no tracked file. It adds only this folder: `plan.md`, `facts.py` and
`facts.txt` (the start commit's Makefile in scratch repositories), `make_probe.sh` and `make-probe.txt` (GNU make and
bash on small makefiles of their own), and the suite record. `locks/card` is not set (the first commit after the OK
does that). I stop after the hand-off and wait for the lead.

## 0. What I read, and the facts this plan rests on
Read: CLAUDE.md (with "Lessons from T-04g"), docs/CONTEXT.md, docs/WORKFLOW.md, the card,
`docs/evidence/T-01c/triage-t01c-r1.md` (R273, R274), `docs/evidence/reviews/raw/t01c-r1/codex-last-message.txt`,
`Makefile`, `host/src_stamp.py`, `host/build_tools.py`, `tests/host/scratch_repo.py`,
`tests/host/test_t01c_build_chain.py`, `tests/host/test_t01c_frozen_readers.py`; also docs/evidence/T-01c/plan.md
(section 6, its stated limits) and report.md, `docs/evidence/T-01c/a2.sh` and `a2_sections.sh` (the form A5 reuses),
`host/qemu-run.sh` (its manifest checks, 170-185, and where `deploy-manifest.sha256` is written, 515),
`host/evidence.py` `kv()` and `lines_of()`, `host/a6_check.py` `manifest_sha()`, the tests that pass make variables
(`test_git_guard.py`, `test_matrix_target.py`, `test_ktrace_decode.py`), and `~/qnx800/qnxsdp-env.sh`.

Two makes matter, and every make fact below was measured on both (`make-probe.txt`): `/usr/bin/make` (GNU Make 4.3,
the sandbox's and the tests') and the SDP's `<QNX_HOST>/usr/bin/make` (GNU Make 4.4.1). `qnxsdp-env.sh` puts the SDP's
first on PATH, so the owner's build uses it, and it exports `MAKEFLAGS=-I$QNX_BASE/target/qnx/usr/include`. bash is
5.2.21.

**GNU make and bash (`make_probe.sh`, output `make-probe.txt`; same result on both makes unless stated):**
- M1 A command-line `X=` has origin `command line` and replaces a plain `X :=`; `override X :=` wins. With `-e` (or
  `MAKEFLAGS=-e`), an environment `X` has origin `environment override` and replaces a plain `:=` too. A name given on
  the command line is listed by `$(foreach v,$(.VARIABLES),...$(origin $(v))...)` as `command line` until an
  `override` assigns it; after that its origin is `override`. So "was it set by the caller" can only be read before the
  Makefile's own assignment.
- M2 How each option shows in MAKEFLAGS: single letters in the first word (`B d e i k L n p q r R s t w`, and `S` in
  4.4.1 only), the rest as words (`-I<dir>`, `-j<n>`, `--jobserver-auth=…`, `-l<n>`, `-O<type>` (4.4.1), `--debug=…`, `--trace`,
  `--no-print-directory`, `--warn-undefined-variables`, `--no-silent`, `--shuffle=<n>` (4.4.1 only), `--eval=…`, which
  `-E` also gives), then ` -- NAME=value …` for command-line variables. 4.3 puts `-I`, `-j`, `-l` and `--debug` in
  MAKEFLAGS only at recipe time; 4.4.1 already at parse time. In 4.3, `-Oline` showed nothing (why: UNVERIFIED).
- M3 `-o pre` and `-W pre` skip the recipe of a phony prerequisite `pre`, and neither appears in MAKEFLAGS.
- M4 A file named in MAKEFILES (environment) is read before the Makefile and is listed in MAKEFILE_LIST before it; a
  second `-f` file is listed after it, and only at recipe time.
- M5 `--eval` text runs at parse time, before the Makefile, and is kept in MAKEFLAGS (so sub-makes run it again).
- M6 `MAKE` from the environment replaces `$(MAKE)` without `-e` (origin `environment`). `CURDIR=` and
  `MAKE_VERSION=` on the command line replace both (origin `command line`).
- M7 A command-line value is make text: `P='$(shell touch marker)'` runs when `$(P)` is first expanded, even in
  `ifeq ($(P),a)` at parse time. A guard that reads `$(value P)` (the text, not expanded), sees a `$` and empties P
  with an `override` runs nothing. A value from the environment reaches a recipe's environment unchanged.
- M8 bash with `-p` (privileged mode, bash(1) `set -p`) reads neither BASH_ENV nor ENV, imports no function and
  ignores SHELLOPTS, BASHOPTS, CDPATH and GLOBIGNORE; without it, an exported function replaced a command in the
  recipe, `SHELLOPTS=xtrace` with a `PS4` holding `$(...)` ran that command on every traced line, CDPATH moved a
  `cd`, and BASH_ENV ran. A child bash (a bash script the recipe starts, such as the SDP's mkqnximage) still imports
  them unless make leaves them out of its environment: `unexport` of `BASH_ENV ENV SHELLOPTS BASHOPTS CDPATH
  GLOBIGNORE $(filter BASH_FUNC_%,$(.VARIABLES))` does (both makes list `BASH_FUNC_name%%` in `.VARIABLES`). In 4.3 a
  `$(shell ...)` child still sees BASH_ENV after `unexport`; in 4.4.1 it does not. GLOBIGNORE from the environment
  hid nothing in this bash (measured, M8); it is on bash(1)'s privileged-mode list and is left out anyway.
- M9 `override` works on `.DEFAULT_GOAL`, on `MAKEFLAGS +=` (the flags are still added) and with `export`.
- M10 GNU patch 2.7.6 makes a symbolic link from a git-style diff (`new file mode 120000`), so a mutant patch can put
  a link in the copy of `target/`.
- M11 A GIT_* name holding shell text never reached a list built as STAMP_GIT_NAMES builds it: make took
  `GIT_a;touch m;b=1` on the command line as a goal, and did not list `` GIT_x`touch m` `` or `GIT_y$(touch m)` from
  the environment; no marker was made.

**The start commit's Makefile, in scratch repositories with the fake SDP (`facts.py`, output `facts.txt`):**
- L1 (the triage had it from code reading; now measured) `make target QCCFLAGS='… -DINJECTED_BY_CALLER'`: exit 0,
  qcc got the flag in 2 of 2 calls; a later plain `make image` wrote the default `qcc_flags=` line.
- L3 (measured) `make lab RUN=<other program>`: exit 0, the other program ran with `--suite lab --timeout 1200`, the
  runner did not. Seven recipes use the runner variable: boot-test, features, sim, lab, matrix, trace **and secpol**
  (408, 413, 420, 428, 449, 503, 508; the triage listed six).
- Found while planning (each is caller text reaching a checked build; Q4 asks whether this card fixes them):
  - P1 With `GIT_DIR` set, `make target` refuses (git-guard's check-caller-env), but `make target -o git-guard
    -o require-qnx` exits 0 and writes a stamp: the checks in prerequisites can be skipped (M3).
  - P2 `make target --eval='$(info …)' --eval='evilpre: ; @echo …' --eval='target: evilpre'`: exit 0; the parse-time
    text ran and the added prerequisite's recipe ran inside the build.
  - P3 `make -n boot-test` ran the runner with `CRASHLAB_MAKE_CMD=make boot-test` and no build (the recipe holds
    `$(MAKE)`, so it runs under `-n`; CLAUDE.md's T-04b lesson); `make -i boot-test` after a refused build ran it too.
  - P4 Inputs pasted into recipe text before or inside their own check: `make image 'PROFILE=$(shell touch m)'` (make
    text, parse time), `make target 'MUTANT=$$(touch m)'` (exit 0) and `make ktrace-decode 'RUN=$$(touch m)'` (shell
    text) each made the marker.
  - P5 `MAKE=<fake make>` in the environment: `make deploy` exit 0, the fake ran twice, nothing was built.
  - P6 Exported bash functions (`BASH_FUNC_grep%%`, `BASH_FUNC_mkifs%%`, set from Python): 2 grep calls in the
    recipes went to the function, and a bash mkqnximage (the SDP's is bash) wrote `ifs.bin` from the function's
    mkifs. `SHELLOPTS=xtrace` with `PS4='$(echo … >> log)'`: the command ran 73 times in `make target`.
- Tried, nothing found: a GIT_* name holding shell text pasted through STAMP_ENV's `env -u` list (M11).

**Other facts (as read):** `make image` never writes `deploy-manifest.sha256`; host/qemu-run.sh writes it into the
run's evidence folder (515) from `build/deploy-manifest.txt`. No file under `docs/` outside `docs/evidence/` and
`docs/tasks/` states T-01c's limits; they are in `docs/evidence/T-01c/plan.md` section 6 and its report. The Makefile
has 55 assignment lines (50 names, no `define`).

## 1. The design
### 1.1 Scope 1: every assignment, override or input
Today's lines (bb0ef31). **Inputs** keep their operator and get no `override`; each is checked before use (1.2):

| Line | Name | Op | Why the caller sets it | Checked |
|---|---|---|---|---|
| 39 | PROFILE | `?=` | which image `make image` builds | in PROFILES, by make-caller (1.3) |
| 50 | MUTANT | `?=` | which mutant `make target`/`sim`/`lab` builds (R13, R16) | empty or in MUTANTS, by make-caller; sim and lab keep their own lists |
| 80 | SECPOL_MODE | `:=` | `make lab SECPOL_MODE=open`, T-03b's pass 1 (policy generation; Q1) | one of its two values, by make-caller; `make matrix` still refuses `open` |
| 436 | CTRL | `?=` | the matrix controller's committed source (T-04b) | unchanged: exported, read as `"$CTRL"`, matrix_input.py first |
| 437 | NAME | `?=` | the matrix controller's name | unchanged, as CTRL |
| 522 | RUN | `?=` | a run id for ktrace-decode and matrix-judge | now exported and read as `"$RUN"` (P4), then their own patterns |
| 523 | RUN_DIR | `?=` | a committed run folder for ktrace-decode | as RUN |

**Every other assignment gets `override`** (the lines without it today): 17 SHELL, 18 .SHELLFLAGS (also `-p`, 1.4),
21 .DEFAULT_GOAL, 22 MAKEFLAGS `+=`, 24 BUILD, 25 BIN (D2), 27 STAMP, 28 IMAGE_DIR, 29 STAGE, 30 MANIFEST, 34 LOCKS,
38 PROFILES, 44 MUTANTS, 45 SIM_MUTANTS, 46 LAB_MUTANTS, 47 T03A_MUTANTS, 48 T03B_MUTANTS, 49 mutant_patch (`=`),
57 FIXTURES, 59 and 100 GROUPS (B1), 65 QCC_RECORD, 67 MKQNXIMAGE_RECORD, 69 MKQNXIMAGE_PATH_RECORD, 70 QCCFLAGS (L1),
75 PATHMAP, 76 PATHMAP_RECORD, 82/87/89 SECPOL_ARGS, 95/97 LAB_USER_ARGS, 102 MKQNXIMAGE_ARGS, 114 STAMP_GIT_NAMES,
116 STAMP_ENV, 117 STAMP_PY (A1), 123 GIT_PIN (A1), 124 BUILD_PY (C1). Already `override`: 35 CARD, 36 RUNS_DIR,
53 ACCEL, 64 QCC, 66 MKQNXIMAGE, 68 MKQNXIMAGE_PATH, 122 GIT, 127 BUILD_PATH, 128 PATH (target-specific).
**L3:** 105 `RUN := host/qemu-run.sh …` becomes `override QEMU_RUNNER := host/qemu-run.sh --mode headless --accel
$(ACCEL) --runs-dir $(RUNS_DIR)`, and the seven recipes run `$(QEMU_RUNNER)`; `RUN` is then only 522's run id. New
lines this card adds are all `override` (1.3). **One existing test meets this:** test_l2_patch requires each line that
`docs/evidence/T-02/l2-prefix-map.patch` adds to be a line of the Makefile, word for word and in the patch's order
(R269). Two of those lines are 75 and 76 (`PATHMAP        := …`, `PATHMAP_RECORD := …`), which gain `override `. Its
check changes, with this reason: an added line that is an assignment matches the Makefile's line with `override `
before it, and must have that prefix there (stricter); every other line is compared as today. The patch's two recipe
lines (the qcc call with `$(PATHMAP)`, the `qcc_flags=` echo) stay word for word.

`override` alone would ignore a caller's value silently; the card asks for a refusal, so the caller check (1.3) refuses
any command-line variable not in the input list.

### 1.2 Inputs and environment values never reach make or the shell as code (P4)
- **At the Makefile's top, before any assignment:** `override export CRASHLAB_MK_CALLER := <the names whose origin
  is command line>` (M1), and `CRASHLAB_MK_MAKE_TEXT := <the inputs, QNX_HOST and QNX_TARGET whose $(value) holds a
  $>`; each of those is then emptied with `$(eval override NAME :=)`, so nothing expands it (M7). `QNX_HOST` is
  expanded at parse time today (line 64), so it is on that list.
- **PROFILE, MUTANT, SECPOL_MODE** are checked by make-caller (1.3), the first command of every recipe that uses them,
  so their later pastes hold only a listed word. Their values reach make-caller through exported copies
  (`CRASHLAB_MK_PROFILE` …, set after their defaults), never through recipe text.
- **RUN and RUN_DIR** are exported, and ktrace-decode and matrix-judge read `"$$RUN"` and `"$$RUN_DIR"` (the form CTRL
  and NAME use since T-04b); nothing reads a RUN variable from the environment today (grep of host/qemu-run.sh).
- **QNX_HOST and QNX_TARGET** (environment, not Makefile assignments; pasted through `$(QCC)`, `$(MKQNXIMAGE)` and
  the traceprinter/tracelogger paths): make-caller refuses a value outside `[A-Za-z0-9_./+-]`. The owner's paths fit.

### 1.3 The caller check: `host/build_tools.py make-caller`, the first command of every build and run recipe
It reads only its environment, never recipe text, and refuses (exit 1, each reason on one line, names and option words
escaped as JSON strings when not plain, a variable's value never printed):
- a name in `CRASHLAB_MK_CALLER` that is not an input (A1 GIT_PIN/STAMP_PY, B1 GROUPS, C1 BUILD_PY, D2 BIN, F1 SHELL,
  L1 QCCFLAGS, and make's own CURDIR or MAKE_VERSION, M6);
- a name in `CRASHLAB_MK_MAKE_TEXT` (P4); an input value outside its list or pattern; a QNX path with other characters;
- `CRASHLAB_MK_ORIGINS` not `MAKE=default MAKE_COMMAND=default MAKE_VERSION=default` (P5, M6);
- `MAKEFILES` non-empty, or `CRASHLAB_MK_LIST` (a recursive copy of MAKEFILE_LIST, so it holds every makefile read,
  M4) other than exactly one word naming this repository's Makefile (L2, and a second `-f` file);
- MAKEFLAGS (as make writes it for the recipe) with a flag outside the allowed list of 1.4 (`-e`, `-i`, `-n`, `-q`,
  `-t`, `-p`, `--eval`, or one it does not know).

It runs as `/usr/bin/env PATH=/usr/bin:/bin python3 -I host/build_tools.py make-caller` (the run recipes keep the
caller's PATH for host/qemu-run.sh; this one call doesn't), first in the recipes of **target, image, matrix-ctl** (the
card) and **deploy, boot-test, features, sim, lab, trace, secpol, matrix** (P3, P5; Q4). First, because the later
lines paste inputs, and a check in a prerequisite can be skipped (P1).
**P1:** target, image and matrix-ctl no longer take `require-qnx git-guard` as prerequisites; their recipes run the same
commands right after make-caller (one `override define` text each, which the `require-qnx` and `git-guard` targets
also run, so `make git-guard` prints what it prints today). `-o` and `-W` then have nothing to skip.

### 1.4 Scope 2: BASH_ENV, ENV, the rest of bash's startup list, MAKEFILES, --eval and MAKEFLAGS
- **Recipe shells:** `override SHELL := /bin/bash` (F1) and `override .SHELLFLAGS := -p -euo pipefail -c`: a recipe's
  bash reads neither BASH_ENV nor ENV, imports no function, and ignores SHELLOPTS, BASHOPTS, CDPATH, GLOBIGNORE (M8).
- **Their children** (mkqnximage is bash; host/qemu-run.sh too): `unexport BASH_ENV ENV SHELLOPTS BASHOPTS CDPATH
  GLOBIGNORE $(filter BASH_FUNC_%,$(.VARIABLES))` near the top, so none of them is in a recipe's environment (M8). The
  list is bash(1)'s privileged-mode list plus BASH_ENV and ENV (Q4, P6: the card names only BASH_ENV and ENV). They
  are left out, not refused: a login shell or a harness may set them.
- **Parse-time `$(shell ...)`:** there is one, CARD's `cat locks/card`. It runs under the same SHELL and .SHELLFLAGS
  (both makes, M8), so its bash reads neither; it becomes `$(shell env -u BASH_ENV -u ENV cat $(LOCKS)/card
  2>/dev/null)` because 4.3 still hands BASH_ENV to a `$(shell)` child (M8b). No other parse-time shell call is added.
- **MAKEFILES:** refused by make-caller when non-empty, and any makefile other than this repository's in MAKEFILE_LIST
  is refused too (M4). The file has already been read by then (M4); the build refuses after it (section 7).
- **--eval (and -E):** refused by make-caller, from MAKEFLAGS (M5). Its parse-time text and any prerequisite it adds
  have run by then (P2); the build still refuses before anything is compiled or staged (section 7).
- **MAKEFLAGS:** read as make writes it into the recipe's environment (env, command line and GNUMAKEFLAGS merged; M2).
  The table is every option of `make --help` in both versions:

| Option | In MAKEFLAGS | Decision | Why |
|---|---|---|---|
| -B -k -L -r -R -s -S -w; --no-print-directory, --no-builtin-rules/-variables, --print-directory, --no-silent | yes | allowed | change output or rule lookup only; every target is phony; the Makefile itself adds `r` and `--no-print-directory` |
| -d, --debug, --trace, --warn-undefined-variables | yes | allowed | print only |
| -j, -l, -O, --jobserver-auth, --jobserver-style, --shuffle | yes | allowed | parallel or output order; the build recipes are one shell each and lose their prerequisites (P1) |
| -I dir | yes | allowed | the Makefile has no `include`; qnxsdp-env.sh sets it |
| -e | yes | refused | lets the environment replace assignments (B1 from the environment) |
| -i | yes | refused | a refused step is passed over and the run goes on (P3) |
| -n -q -t | yes | refused | recipes holding `$(MAKE)` still run, without the build (P3) |
| -p | yes | refused | prints every variable's value, the environment's included |
| --eval, -E | yes | refused | caller make text (P2) |
| anything else | - | refused | fails closed |
| -o, -W | no | answered by P1 | nothing left to skip |
| -f | no | MAKEFILE_LIST | one Makefile only |
| -C, -h, -v, -b, -m | no | allowed | a folder; help and version exit; -b and -m are ignored |

### 1.5 Scope 3: source groups
In `make target`, before the first qcc: each GROUPS word must match `[a-z0-9_]+` and name a directory (not a link)
directly under the tree being built (`target`, or the mutant copy); a missing folder is refused too (the card's words;
the real tree has all six; Q3). Each `.c` found must resolve (`realpath -e`) inside that tree's real path (M10: a
mutant patch can add a link), and its program name must match `[a-z0-9][a-z0-9_-]*` and not repeat (two `.c` with one
name would share one binary, and scope 6's line form needs a plain name; today's 24 programs fit).

### 1.6 Scope 4: stamped paths, the count lines and the manifest
- `src_stamp.py tree`, `staged` (and `tracked`, A5's content check: Q8) refuse, before printing any line, a path that
  holds a character below 0x20 or 0x7f, or bytes that are not UTF-8 (today a traceback; Q9), naming it as a JSON string
  (`json.dumps(…, ensure_ascii=True)`, the form of `host/verify_compare.py` `name()`). For `tree`: every HEAD path
  under the prefix and every path on disk; for `staged`: both sides of every pair.
- The four gates (197, 203, 210, 464) require exactly one `src_blob_mismatches=` (or `stage_blob_mismatches=`) line,
  and that it is `…=0`.
- `make image` writes the manifest to `build/deploy-manifest.txt.new`, runs `build_tools.py manifest-check` on it,
  and moves it to `build/deploy-manifest.txt` only when it passes; a refused one is kept as `….refused`. So no
  refused manifest reaches host/qemu-run.sh, which is what writes `deploy-manifest.sha256` (Q5). manifest-check refuses
  a repeated key (a line with `=` that starts with neither `#` nor a space, key = the text before the first `=`:
  `evidence.kv()`'s rule), more than one SHA-256 line for one path, and the program lines of 1.8 (c).

### 1.7 Scope 5: ELF
`elf_problem()` checks every PT_LOAD (not only the executable one) and the PT_INTERP: refused when `p_filesz >
p_memsz` (PT_LOAD), or when `p_offset > len(data)` or `p_filesz > len(data) - p_offset` (the comparison written so it
cannot wrap in any language; Python's integers don't). `p_memsz` is read at offset 40 of the header.

### 1.8 Scope 6: the programs tied to the image
- **Line form:** `program_sha256 <64 hex> <name>`, one per program, from `elf-check` itself, hashed from the same bytes
  it checked (no window between the check and the hash). No `=`, so `evidence.kv()` skips it; it does not start with
  64 hex digits, so `a6_check.manifest_sha()` and host/qemu-run.sh's awk (2 fields) skip it. It goes into the stamp
  with the elf-check lines; matrix-ctl appends the controller's line too (beside today's `matrix_ctl_bin_sha256=`).
- **What make image checks, and when** (`build_tools.py programs STAMP DIR [NAME ...]`):
  (a) right after the stamp's commit check, before anything is removed or staged: the stamp's program lines are
  well formed, with unique plain names; `$(BIN)` holds exactly those names, each a regular file (not a link) whose
  SHA-256 is its line's (D2: a swap; `BIN=` is already refused by 1.3);
  (b) right after the programs are copied into `stage/bin`, before traceprinter: `stage/bin` holds exactly the programs
  of that profile (all; for matrix, simd, runner, lab_test and the controller) with those hashes;
  (c) in manifest-check, before the manifest is moved into place: one `<hash>  stage/bin/<name>` line per staged
  program, equal to the stamp's (mkqnximage runs between (b) and the manifest's hashing); the only other `stage/bin/`
  line allowed is `traceprinter` in the trace profile.
- The frozen readers are shown to skip the new lines on a copy of a committed run (test M2, T17c's method).

### 1.9 Scope 8: docs
No `docs/` page holds T-01c's limits (section 0). Recommendation (Q6): a new `docs/build-chain.md`: what `make target`
and `make image` check (T-01b, T-01c, T-01d, one line each), T-01c's stated limits as its plan states them (source
named), one sentence for each of scopes 1-6 saying what is now refused, the limit kept (a stamp or manifest written by
hand, outside `make`), and section 7's new ones.

## 2. Tests (scope 7)
All on scratch repositories with the fake SDP (`tests/host/scratch_repo.py`), never the real tree. **A variable from
the environment is set from Python:** `ScratchRepo.make(..., extra_env={...})` passes a dict to `subprocess.run`
(the helper first drops inherited MAKEFLAGS and MAKELEVEL, so `MAKEFLAGS=-e` is the test's own); never a bash `NAME=`
prefix (R273: bash's GROUPS ignores it). New files: `tests/host/test_t01d_build_inputs.py` (make in scratch
repositories), `tests/host/test_t01d_units.py` (build_tools.py and src_stamp.py functions on data),
`tests/host/test_t01d_makefile.py` (M, M2, M3). Every failure message starts with its tag. "Red" = the test fails on a
clean clone of bb0ef31 for the reason given; "green" = it passes on the fix commit.

| Tag | Probe re-run | Red on bb0ef31 (named reason) | Green |
|---|---|---|---|
| A1g | Codex git_pin_forge: `make target GIT_PIN=git=<alt git>` then `make image PROFILE=none` with it; the alt git prints 40 zeros for `rev-parse HEAD` and logs | both exit 0, stamp `git_commit=000…0`, alt git ran | refused naming GIT_PIN; no program built; alt git never ran |
| A1s | Codex stamp_py: `STAMP_PY=<script whose git-path prints the alt git>` | exit 0, alt git calls logged | refused naming STAMP_PY; alt git never ran |
| B1c | Codex source_groups: `make target 'GROUPS=hello ../rogue'`, rogue/evil.c with a marker | exit 0, `evil` built with the marker | refused naming GROUPS; no `evil`; qcc never ran |
| B1e | Codex makeflags_env: `GROUPS='hello ../rogue'` and `MAKEFLAGS=-e`, both in `extra_env` | exit 0, `evil` built | refused naming the `-e` flag |
| B1g | scope 3 on a scratch Makefile with `override GROUPS := hello ../rogue` committed | exit 0, `evil` built | refused: not a plain name |
| B1l | scope 3: a committed mutant patch (git form) adding `target/hello/x.c` as a link to rogue/evil.c (M10) | exit 0, `x` built from rogue | refused: resolves outside the tree |
| B1m | scope 3: a group folder missing (Q3) | exit 0 | refused naming the folder |
| B1n | scope 3: `target/hello/a=b.c` committed | exit 0, program `a=b` | refused: program name |
| B2 | Codex newline_stamp: a committed name `…\nsrc_blob_mismatches=0`, an assume-unchanged edit to hello.c | exit 0, three count lines, the edit compiled | refused naming the path escaped; qcc never ran |
| C1t | Codex build_py: `make target BUILD_PY=/usr/bin/true`, a qcc no descriptor lists, writing text | exit 0, `NOT_AN_ELF` binary | refused naming BUILD_PY; qcc never ran |
| C1i | Codex build_py_image: `make image PROFILE=none BUILD_PY=/usr/bin/true`, unlisted mkqnximage | exit 0, its marker printed | refused naming BUILD_PY; marker absent |
| D1a | Codex elf_header: elf-check on the specimen (PT_LOAD file size 4096 > file) | `elf_check … ok` | refused: beyond the file |
| D1b | Codex elf_build: a listed qcc writing that specimen | exit 0 | refused; no stamp |
| D1c | `p_filesz > p_memsz` | ok | refused |
| D1d | `p_offset = 2**64 - 8`, `p_filesz = 16` (wraps to 8 in 64-bit) | ok | refused |
| D2s | Codex image_swap: after `make target`, hello replaced by text; `make image PROFILE=none` | exit 0, text staged | refused naming hello; `build/image` absent |
| D2b | Codex image_bin: `make image PROFILE=none BIN=<rogue folder>` | exit 0, rogue staged | refused naming BIN |
| D2m | matrix: target, matrix-ctl, simd swapped, `make image PROFILE=matrix` | exit 0 | refused naming simd |
| S6 | `make target`: one `program_sha256` line per program, equal to `sha256sum` of each | no such line | equal |
| E1 | Codex hash_line: a committed name `…\n<64 zeros>  stage/bin/hello`; target, image | both exit 0, zero line first, `manifest_sha()` gives zeros | `make target` refused naming the path escaped |
| E1k | a stamp line `git_commit=<HEAD>` added by hand after `make target`; `make image` | exit 0, key repeated in the manifest | refused naming the key; no `build/deploy-manifest.txt` |
| E1h | a stamp line `<hash>  stage/bin/hello` added by hand; `make image` | exit 0, two hash lines | refused naming the path |
| F1 | Codex shell_path: `make target SHELL=<wrapper>` | exit 0, wrapper ran | refused naming SHELL; wrapper never ran |
| F2r | Codex bash_env: `BASH_ENV` and `ENV` = a logging hook (extra_env); `make target`, `make image PROFILE=none` | the hook ran | hook never ran; both exit 0 |
| F2p | the parse-time `$(shell)`: same hook, `make -n help` (no recipe runs) | the hook ran once | hook never ran |
| L1 | `make target QCCFLAGS='… -DINJECTED'` with a logging qcc | exit 0, flag reached qcc | refused naming QCCFLAGS; qcc never ran |
| L2 | `MAKEFILES=<file that logs from $(shell)>` (extra_env); `make target`, `make image`, `make matrix-ctl` | each exit 0, the file read | each refused naming MAKEFILES before compiling or staging |
| L3 | `make lab RUN=<logging program>`, fake host/qemu-run.sh committed in the scratch | the program ran, not the runner | program never ran; the runner ran once with `--suite lab` |
| P1 | `GIT_DIR` set (extra_env); `make target -o git-guard -o require-qnx` | exit 0, stamp written | refused naming GIT_DIR |
| P2 | `make target --eval=…` (three forms of facts.txt P2) | exit 0 | refused naming --eval; no stamp |
| P3 | `make -n boot-test`; `make -i boot-test` after a refused build (fake runner) | the runner ran | make-caller refuses (under `-i` make itself then exits 0, the recipe's shell having stopped); the runner never ran |
| P4 | `PROFILE='$(shell touch m)'` (image), `MUTANT='$$(touch m)'` (target), `RUN='$$(touch m)'` and `RUN_DIR` (ktrace-decode), `SECPOL_MODE='$$(touch m)'` (image PROFILE=secpol), `QNX_TARGET` with `$` (extra_env; image PROFILE=trace) | each marker made | refused; no marker |
| P5 | `MAKE=<logging fake make>` (extra_env); `make deploy` | the fake ran | refused naming MAKE's origin; fake never ran |
| P6 | `BASH_FUNC_grep%%`, `BASH_FUNC_mkifs%%` (bash mkqnximage), `SHELLOPTS=xtrace` with a PS4 command, `CDPATH` (extra_env) | each took effect | none did; target and image exit 0; `ifs.bin` is the SDP fake's |
| MF | make-caller on every MAKEFLAGS form of make-probe.txt (both makes) and qnxsdp-env.sh's | no make-caller | allowed forms pass; each refused letter and option refused by name; an unknown option refused |
| U | units: the path refusal (`\n`, `\r`, `\t`, `\x7f`, non-UTF-8) in tree/staged/tracked; `programs` (extra file, link, missing, changed, repeated or malformed line); manifest-check (each rule) | no such code | each refused, each control passes |
| M | reads the Makefile: every assignment form (`:= ::= ?= += != =`, target-specific, `export`, `define`, continued lines, indented ones) and prints the list without `override`; it must equal the input list. Cross-checked against GNU make's own database (`make -p … help` in a scratch copy, with a minimal environment so no value of the caller's is printed): every variable make reports as set from the Makefile is in the reader's list | 41 names (46 lines) without override | the printed list equals the seven inputs |
| M2 | T17c's method: a scratch build's program lines inserted into a copy of a committed matrix run; `evidence.run_problems()` and a6 (frozen) | the scratch build writes no program line | same results as the control copy |
| M3 | manifest-check's line rules on every committed `deploy-manifest.txt` (counted from a listing made in the test) | no manifest-check | none refused |
| K1-K4 | Codex's controls, kept: planted git and qcc first on PATH (T-01c T1, T9); an assume-unchanged edit without the newline name (test_git_guard `test_assume_unchanged_edit_is_counted`); `GIT_CONFIG_COUNT` with core.fsmonitor (test_git_guard's injected-key tests); added: `MAKEFLAGS='-f <other.mk>'` from the environment builds with the repository Makefile and never reads other.mk | pass (controls) | pass |

A3's seeded run: the M module is run once in a clean clone whose Makefile has one added plain `SEEDED := x`; it must
fail naming SEEDED (output in the evidence). K1-K4 pass on both commits (controls, as T-04g's G12).
**Existing expectations that change, with the reason:** T-01c T10 (`make target QCC=… GIT=…`) expects exit 0 today; it
will expect the refusal naming QCC and GIT, and still that neither command-line tool ran (scope 1 refuses every
command-line variable outside the inputs, Q2). test_l2_patch's line check (1.1: `override ` before the patch's two
assignment lines). If Q3 is accepted, the scratch helper gets a placeholder file in each of target/features, tests,
runner and controllers, and test_git_guard's two `src_blob_files` counts change by that number. Any other change found
in the red or green run is stopped on and named.

## 3. Files this card changes (after the OK)
`Makefile`; `host/build_tools.py` (make-caller, programs, manifest-check, elf-check); `host/src_stamp.py` (the path
refusal); the three new test files; `tests/host/scratch_repo.py` (Q3's folders, a fake runner helper if needed);
`tests/host/test_t01c_build_chain.py` (T10) and `tests/host/test_l2_patch.py` (stated in 1.1 and 2);
`docs/build-chain.md` (Q6); `locks/card`; evidence under
`docs/evidence/T-01d/`. No CHECKER_PATHS file, nothing under `tests/baseline/`, no threshold, no committed run, verdict
record or report.

## 4. Sequencing and commits (each commit after the full suite, read, then committed by path in a separate step)
1. This plan (with facts and the suite record). Stop for the lead.
2. Red: `locks/card` = `T-01d`, the three test files, the helper; `redgreen.sh` (T-04g's, T-01d's paths) runs the new
   modules on a clean clone of bb0ef31 and of the red commit: every new test except K1-K4 fails, each for its named
   reason (`red.txt`, a parser that matches each failure's tag and reason, counted against unittest's own totals).
   Suite on the red commit: the failures are exactly the red set.
3. Fix: Makefile, build_tools.py, src_stamp.py, T10, test_l2_patch, docs/build-chain.md. Suite green.
4. Evidence: green on a clean clone of the fix commit (`green.txt`); A3's seeded run; A4
   (`python3 -I -B host/freeze_check.py . T-01d`); A6 (`a6_listing.sh`, T-04g's with T-01d's Don't list); `a5.sh` and
   `a5_check.py` written and tried in the sandbox as far as it goes (the fake SDP with the system make; the SDP make's
   branch of make-id is T-01c's, owner-run); `stop-a5.md` with the owner's commands; hand-off (Q10).
5. After the owner's A5 and A7: their outputs copied in (home folder as ~), `report.md` (A8), suite, commit, hand-off.
Never a tracked-file edit between a build and its run; drafts under `build/t01d/` while anything runs.

## 5. A5: the owner's commands (Ubuntu terminal app, the SDP loaded; written as `a5.sh` in step 4)
```
cd <the checkout>            # the owner's clone of this repository, at the evidence commit, clean
. ~/qnx800/qnxsdp-env.sh     # puts the SDP's make and tools first; exports MAKEFLAGS=-I...
bash docs/evidence/T-01d/a5.sh <fix commit>
```
`a5.sh` refuses unless QNX_HOST and QNX_TARGET are set, no GIT_* variable is set (not VS Code's terminal, R43), the
tree is clean and `build/t01d/a5/` does not exist. Then, every output under `build/t01d/a5/`:
1. `git clone -q --no-hardlinks . build/t01d/a5/start` then `git -C build/t01d/a5/start checkout -q bb0ef31`, and the
   same to `build/t01d/a5/green` at the fix commit; each clone's HEAD and `git status --porcelain` count recorded.
2. `make -C build/t01d/a5/start target` (the make on PATH, as the owner runs it), console kept.
3. `make -C build/t01d/a5/green target`, then `make -C build/t01d/a5/green image PROFILE=none` (no QEMU), consoles
   kept, exit statuses recorded.
4. The green stamp's `program_sha256` lines against `sha256sum` of every file in the green clone's
   `build/target/x86_64/`: the same names, the same hashes, one line per file.
5. Stripped code sections (CLAUDE.md, T-01 M4): for each program, `docs/evidence/T-01c/a2_sections.sh
   "$QNX_HOST/usr/bin/ntox86_64-objcopy" start/…/<p> green/…/<p> <work>` (its SHA-256 recorded): `.text`, `.rodata` and
   `.data` extracted with `objcopy -O binary --only-section=S` from both builds and compared byte for byte; every one
   EQUAL, and both builds hold the same program names. Whole-file SHA-256 of both recorded beside it (not a condition).
6. Recorded: `make --version`, `bash --version`, qcc and gcc versions, the SDP package versions (T-01c's lines), the
   scripts' SHA-256, every command line; the home folder as ~.
7. `a5_check.py`: one line per A5 condition and `a5=PASS` or `a5=FAIL`; the exit status is its.
A7, also the owner's (WORKFLOW's form, baseline commit 6af950b):
```
B=6af950bed8f6586dfcaf6abcdf6383069aeb43d7; D=$(mktemp -d)
git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"
```

## 6. Acceptance mapping
A1 `red.txt` (step 2). A2 `green.txt` and the suites (steps 3-4). A3 the M module's printed list and the seeded run.
A4 `freeze-check.txt`. A5 the owner's `a5.txt` with `a5=PASS`. A6 `a6-listing.txt` per builder commit. A7 the owner's
gate, exit 0. A8 `report.md`.

## 7. Not covered, and stated limits
- **Code that runs before the Makefile:** a MAKEFILES file, `--eval` text, a `-f` file read before the Makefile, a
  planted make (T-01c 1.4), and the dynamic loader's variables (`LD_PRELOAD`, `LD_LIBRARY_PATH`, `LD_AUDIT`: the
  caller's library runs inside make itself). Each runs before any check of the Makefile and, written to hide itself,
  could undo them. This card refuses the plain forms (MAKEFILES set, `--eval` in MAKEFLAGS, another makefile in
  MAKEFILE_LIST); a prerequisite that `--eval` or such a file adds has run by the time the build refuses (P2).
- A stamp or manifest written by hand, outside `make` (the card's kept limit; E1k and E1h refuse only what `make
  image` then copies).
- An input from the environment without `-e` (PROFILE, MUTANT, CTRL, NAME, RUN, RUN_DIR through `?=`) still takes
  effect, as today, and is checked like a command-line one. An environment value of any other Makefile name has no
  effect (`override`) and is not refused.
- `-o`/`-W` on targets that are not builds (ktrace-decode, matrix's own git-guard prerequisite): those recipes check
  again or build through `$(MAKE) target`.
- The readers' first-occurrence rule (T-12); a GLOBIGNORE effect (none measured).
- Program names are limited to `[a-z0-9][a-z0-9_-]*` (today's 24 and the matrix NAME form fit).

## 8. Questions for the lead (each with my recommendation; I go ahead only after the OK)
- **Q1** SECPOL_MODE is an input the card's list lacks: `make lab SECPOL_MODE=open` is T-03b's documented pass 1, and
  test_matrix_target passes it to show matrix refuses it. Recommendation: an input, `:=` kept (the command line sets
  it, the environment doesn't, as today), checked against its two values.
- **Q2** "Refused" means make-caller refuses a command-line variable outside the inputs in the build and run recipes
  (override alone would ignore it). T10's expectation changes as stated in 2; `make git-guard GIT_DIR=…` (test_git_guard)
  keeps its message, because git-guard has no caller check. Recommendation: yes.
- **Q3** Scope 3's missing group folder: refused (the card's words; the scratch helper gets four placeholder folders,
  two counts change) or skipped as today. Recommendation: refused.
- **Q4** P1-P6, found while planning, each stricter with its test: P1 the checks inside the build recipes; P3 make-caller
  in the run recipes; P4 inputs and QNX paths never pasted as code; P5 make's own variables' origins; P6 bash's whole
  privileged-mode list, not only BASH_ENV and ENV. They share one cause with the card's findings and touch no file
  outside the card's. Recommendation: all in this card; any can be cut to a later card.
- **Q5** Scope 4's "before writing deploy-manifest.sha256": make image doesn't write that file (host/qemu-run.sh does,
  515). Reading proposed: the manifest is checked under a temporary name and moved into place only when it passes, so
  no refused manifest can be run or hashed. Recommendation: this reading.
- **Q6** Scope 8's place: a new `docs/build-chain.md` (1.9), since no docs/ page holds T-01c's limits; T-01c's own
  plan and report stay as committed. Recommendation: the new page.
- **Q7** F2, P6 and L3 test that the caller's code never runs (scope 2 "run without", scope 7 L3 "does not run"), not a
  refusal; the Goal's "ends in a refusal" then holds for the other findings. Recommendation: as scope 2 says.
- **Q8** `src_stamp.py tracked` (host/a5-check.sh's content check) gets the same path refusal. Recommendation: yes.
- **Q9** Non-UTF-8 bytes in a path refused with the control characters, named escaped (today a traceback).
  Recommendation: yes.
- **Q10** A5 as its own stop (`stop-a5.md`, handed off; the lead approves the owner's commands), then the report.
  Recommendation: yes.

## 9. UNVERIFIED (not run or not checked)
- Everything in section 1 and every green column of section 2: no code is written yet.
- That `-p` changes nothing else in the recipes; that the real programs pass the new PT_LOAD checks and that the
  sections compare EQUAL (A5); the owner's bash and make versions (A5 records them).
- Why 4.3 printed nothing for `-Oline` (M2); 4.3 has no `--shuffle`.
- The time the new tests add to `make host-test` (about 40 scratch builds; estimated, not measured).

## 10. The commands behind section 0 (repository root, sandbox, QNX_HOST unset)
```
python3 -I -B docs/evidence/T-01d/facts.py > docs/evidence/T-01d/facts.txt 2>&1          # exit 0
bash docs/evidence/T-01d/make_probe.sh > docs/evidence/T-01d/make-probe.txt 2>&1          # exit 0
grep -nE '^[[:space:]]*(override[[:space:]]+)?(export[[:space:]]+)?[A-Za-z_.][A-Za-z0-9_.]*[[:space:]]*(::=|:=|\?=|\+=|!=|=)|^[^#[:space:]][^:=#]*:[[:space:]]+override[[:space:]]+export' Makefile | grep -v $'^[0-9]*:\t'
                                     # 55 lines: 17 18 21 22 24 25 27-30 34-36 38 39 44-50 53 57 59 64-70 75 76 80 82
                                     # 87 89 95 97 100 102 105 114 116 117 122-124 127 128 436 437 522 523
grep -n 'MAKEFLAGS\|export' ~/qnx800/qnxsdp-env.sh                                       # lines 27 and 36
grep -n 'deploy-manifest.sha256' host/qemu-run.sh                                       # 515
```
