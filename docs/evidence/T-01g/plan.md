# T-01g plan: the calibration matrix build (NAME=reference) refused since T-01d

Card: `docs/tasks/T-01g.md` (the owner's commit b6fb141, "Fix it first"). NEXT 50 (next.sh: number 50, sha256
`2c7b7e93…`, print 4 of 12 on 2026-11-29). Start commit: **b6fb141** (HEAD when this plan was written; it holds the
card). Builder: Opus 5.5 (`claude-opus-5-5`); the card names effort xhigh (not readable from inside the session:
UNVERIFIED). Fresh session, compaction: none. The session's shell has not loaded the SDP: `compgen -e | grep -c
'^QNX_'` printed 0.

**Nothing is built or changed yet.** This plan changes no tracked file. It adds only this folder: `plan.md`;
`facts.py` and `facts.txt` (section 0's facts, from git's objects at HEAD and the owner's refused build); `probe.py`
and `probe.txt` (the calibration build and scope 2's cases tried at the start commit in scratch repositories with the
fake SDP); and the suite records. `locks/card` is not set (the red commit sets it to `T-01g`).

## 0. What I read, and the facts this plan rests on
Read: CLAUDE.md, docs/CONTEXT.md, docs/WORKFLOW.md, `docs/tasks/T-01g.md`, the end of `docs/tasks/S-02.md` (R314),
`docs/tasks/T-01d.md` (scope 6), `docs/tasks/T-01f.md`, `docs/evidence/T-01f/plan.md` (its form and its A5),
`docs/build-chain.md`, the `Makefile`
(target, image, matrix, matrix-ctl, CARD_CHECK, the parse-time CARD), `host/build_tools.py` (`elf-check`,
`stamp_programs`, `wanted_programs`, `programs`, `manifest-check`, `main`, the docstring), `host/matrix_input.py`,
`host/freeze_check.py`, `host/a6_check.py` (matrix_manifest_problems, matrix_record_problems, freeze_expected),
`docs/evidence/S-02/q4a/build-q4a.sh` (its checks and step 2), `tests/host/scratch_repo.py`,
`tests/host/test_matrix_target.py`, `tests/host/test_t01d_build_inputs.py` (its helpers, D2m, K5),
`tests/host/test_t01d_units.py` (PG, MK), `tests/host/test_t04b_matrix_source.py` (MakefileMatrix),
`docs/evidence/T-01f/a5.sh` and `a3.sh`, `tests/baseline/verdicts.json` at fbc7860 (its guarded list).

**F-1: R315 is not in `docs/tasks/S-02.md`** (facts.txt S1). The R315 commit b6fb141 adds `docs/tasks/T-01g.md` only;
S-02.md ends with the stop-Q4a ruling (R314) and "Next ruling number: R315." This plan rests only on the card's own
words ("S-02 pauses at stop Q4a (R315) until this card closes"). Q6.

**The refusal, on the real SDP (facts.txt O1-O4; the owner's build at ec73e61, not committed, under
`~/s02-scratch/q4a/`):** record `build-q4a.txt` sha256 `44ca7aad…`: `rc make-target=0`, `rc make-matrix-ctl=0`, `rc
make-image=2`; the make-image log: `build_tools: refusing: the stamp names the program reference twice`. The stamp
(sha256 `a92d5d91…`) holds 25 program lines for 24 names: line 128 `program_sha256 58a0639d… reference` (make
target's) and line 143 the same line (matrix-ctl's), with `matrix_ctl_bin_sha256=58a0639d…` (line 140); the binary on
disk is `58a0639d…` too. Toolchain in the record: the SDP's make 4.4.1, `ntox86_64-gcc` 12.2.0 (QNX8.0.0).

**The rebuilt binary has been byte-equal every time it was recorded (facts.txt R1, R2; committed manifests read from
git at HEAD):** in the three committed matrix-reference runs (T-04b at 3c5a45f0 and 5bc4b5e9, T-04d at 644b86ea),
`stage/bin/reference` (matrix-ctl's binary, which overwrote make target's) is `58a0639d…` and equals
`matrix_ctl_bin_sha256`; at 5bc4b5e9 and 644b86ea it equals the same commit's lab and sim runs' `stage/bin/reference`
(make target's own). With the owner's build, three same-commit pairs (make target's binary and matrix-ctl's) were
equal, and all four matrix builds gave `58a0639d…`. That is data, not a proof (1.3).

**The two compile commands (facts.txt M1):** `Makefile:350` (make target) `$(QCC) $(QCCFLAGS) $(PATHMAP)
-I"$$src/include" -o "$(BIN)/$$p" "$$c"`, and `Makefile:662` (matrix-ctl) `$(QCC) $(QCCFLAGS) $(PATHMAP)
-I"target/include" -o "$(BIN)/$$NAME" "$$CTRL"`. No file under `target/` names `__DATE__`, `__TIME__` or
`__TIMESTAMP__` (T1).

**The start commit in scratch repositories (probe.txt; this checkout's Makefile and host scripts, the fake SDP,
`minimal_env`; each case runs make target, matrix-ctl, image PROFILE=matrix, every step even after a failure):**

| Case | matrix-ctl | image | refusing line | stamp lines for NAME |
|---|---|---|---|---|
| P1 calibration (`CTRL=target/controllers/reference.c NAME=reference`) | 0 | 2 | `build_tools: refusing: the stamp names the program reference twice` | 2, equal |
| P2 a byte-identical copy at `target/image/reference.c` (not a source group), CTRL that copy | 0 | 2 | the same | 2, equal |
| P3 P1 with the SDP's qcc replaced after make target by one whose output differs | 0 | 2 | the same | 2, different |
| P4 control `NAME=ctl-x CTRL=docs/evidence/T-04b/agent/plain.c` | 0 | 0 | none | 1 |
| P5 P4 with `program_sha256 xyz hello` appended to the stamp | 0 | 2 | `build_tools: refusing: the stamp has a malformed program line: "program_sha256 xyz hello"` | 1 |
| P6 P4 with every program line removed from the stamp | 0 | 2 | `build_tools: refusing: build/target/x86_64 holds hello, which the stamp's program list for it does not name; ...` | 1 |
| P7 P4 with `program_sha256 <64 a's> ctl-x` appended (NAME is not a lab program) | 0 | 2 | `build_tools: refusing: the stamp names the program ctl-x twice` | 2, different |

P8, P9: `make matrix` itself with a committed fake `host/qemu-run.sh` (T-01d's FAKE_RUNNER form): the calibration build
exits 2 with P1's line and the runner never runs; ctl-x exits 0 and the runner runs once (`--suite matrix-ctl-x`,
`make_cmd=make matrix CTRL=docs/evidence/T-04b/agent/plain.c NAME=ctl-x`).

**Why the suite did not see it (for the report):** `tests/host/test_matrix_target.py:89`
(`test_the_calibration_name_is_the_programs_own_source`) runs make target and matrix-ctl for `NAME=reference`, and
stops there; every test that runs `make image PROFILE=matrix` (MatrixImage, T-01d's D2m) uses `ctl-x`.

**Cards and freezes (facts.txt C1, C2, M2):** `locks/card` is `T-04f`. `host/freeze_check.py . T-01g` and `. T-04f`
both exit 0 and print the same four lines: `lab_freeze=none lab_freeze_changed_files=none
checker_v7=d416d11eb5cc2b6a2f17625928207ded5acaa909 checker_v7_changed_files=0` (A4's form, at the start commit).
None of the 37 files under `docs/evidence/S-02/q4a/` and `scratch/` names `locks/card`, `CARD`, `freeze_check` or
`T-04f`; three name "card" (as a run folder's card in a path, or a comment). The recipes holding `$(CARD_CHECK)` are
help, card-check, boot-test, features, sim, lab, matrix, matrix-ctl, matrix-judge, trace, secpol, qemu, ktrace-decode
and a6-check; `host/freeze_check.py` runs in matrix and matrix-ctl only.

**Guards (facts.txt B1, D1):** none of `Makefile`, `host/build_tools.py`, `docs/build-chain.md`, `locks/card`, and
the two new test files is baseline-guarded (fbc7860 guards 19 files) or under CHECKER_PATHS (`checker`,
`docs/checker-rules.md`, `host/evidence.py`, `host/a6_check.py`). The code files naming `build-chain` are T-01f's
facts.py (it hashes the file as a record of its own commit) and T-04f's a1_lines.py (it looks for T-04f's texts at a
commit it is given); no check pins the document's current bytes. Start-commit SHA-256s (H1): Makefile `ba089e27…`,
host/build_tools.py `0c1e6929…`, docs/build-chain.md `33dfdbf0…`, locks/card `2fed619d…`.

## 1. The design (scope 1)

### 1.1 Where, and why that place is the narrowest
The second line is written by `make matrix-ctl` (`Makefile:674`, `grep '^program_sha256 ' .../matrix-elf-check.txt`
appended to the stamp), and matrix-ctl is the only recipe that knows CTRL and NAME, the two inputs that decide the
calibration case. `make image` reads only the stamp: to accept a second line there, it would have to learn the
condition from the stamp's matrix lines, and the change would reach `stamp_programs`, `programs` and `manifest-check`,
which every image profile runs, and the manifest would then hold two program lines for one name. So the fix is in
matrix-ctl's recipe (the card's preferred form): one new command after the controller's elf-check, and the append's
program line taken from that command's output instead of the grep. The decision is a new `host/build_tools.py`
subcommand, `matrix-program`, rather than shell text, so that the stamp's lines are read with the module's own
`PROGRAM_LINE_RE` and `lines_of()` (the parser `make image` uses, not a second one) and the rule can be unit-tested on
data. No existing function changes: make target, make image, `elf-check`, `stamp_programs`, `wanted_programs`,
`programs`, `manifest-check` and `host/matrix_input.py` stay byte for byte. Every refusal make image makes today it
still makes with today's line, and a matrix build of any other controller writes the same stamp bytes as today.

### 1.2 The rule (`build_tools.py matrix-program STAMP NAME CTRL ELF_CHECK GROUP ...`)
Run by matrix-ctl after the controller's elf-check, before anything is appended to the stamp. `own` is
`target/<g>/<NAME>.c` for each g of `$(GROUPS)` (the folders make target compiles, `Makefile:329-353`); `have` is the
stamp's lines that are exactly `program_sha256 <64 hex> <NAME>` (`PROGRAM_LINE_RE`, name equal to NAME); `new` is
ELF_CHECK's lines that start `program_sha256 ` (what today's grep appends).
- **The calibration case:** CTRL is in `own` and `have` holds exactly one line. (matrix_input.py has already required
  CTRL to be a tracked regular file and refused a lab program's NAME with another source; matrix-ctl has required the
  stamp's `git_commit` to be HEAD and CTRL to be HEAD's blob; make target compiles every `target/<g>/*.c`. So NAME is a
  lab program and make target built it from exactly this file at this commit.) Then `new` must be exactly one line
  naming NAME, else refused: `build_tools: refusing: matrix-program: <ELF_CHECK> holds <n> program line(s), not one
  for <NAME> (T-01g)`. Its SHA-256 must equal `have`'s, else refused: `build_tools: refusing: the calibration build's
  <NAME> has sha256 <new>, but the stamp's line for the lab's own <NAME> (make target) is <old>: the rebuilt program
  is not the lab's binary (T-01g)`. When they are equal it prints nothing: matrix-ctl writes no second program line,
  and the stamp keeps make target's one line for NAME, which make image then checks against the file in `$(BIN)`, the
  staged copy and the manifest (T-01d scope 6, unchanged).
- **Every other case** (CTRL not in `own`; `have` with no line, or two or more): it prints `new` unchanged, matrix-ctl
  appends it as today, and make image refuses what it refuses today with today's line: a name twice (P2, P7), a
  malformed line (P5), a program the stamp does not name (P6).
- Other stamp lines are not read (make image's `programs` and `manifest-check` check them, as today). A refusal goes
  to stderr with exit 1 (`main()`'s form); bash `-e` stops the recipe before the append, so the stamp gets no
  `matrix_ctl_` line, and a following make image PROFILE=matrix refuses (for two hashes, check (a): the rebuilt file
  is not the stamp's line; in every case, the stamp names no matrix controller).
  Fewer than five arguments: `build_tools: refusing: matrix-program takes STAMP NAME CTRL ELF_CHECK GROUP ...` (the
  form `programs` uses); a file that cannot be read: `read_text()`'s line.

### 1.3 Is the rebuilt binary byte-equal to the lab's?
From the Makefile's own commands (section 0, M1): for `CTRL=target/controllers/reference.c NAME=reference`, line 350
(src=target, c=`target/controllers/reference.c` from the glob `"$$src/$$g"/*.c`, p=reference) and line 662 expand to
the same words: the same `$(QCC)` (`$QNX_HOST/usr/bin/qcc`), `$(QCCFLAGS)`, `$(PATHMAP)` (CURDIR mapped to `.`),
`-I"target/include"`, `-o "build/target/x86_64/reference"`, `"target/controllers/reference.c"`. Both recipes run in
CURDIR with PATH `/usr/bin:/bin` (`Makefile:193`), on the same source bytes (make target's tree check before and after
compiling; matrix-ctl's HEAD-blob check and its before/after hash of CTRL), at the same path, so CLAUDE.md's T-01 M4
case (a different path) does not arise. What differs between the two compiles: the time, and the environment's make
variables (MAKEFLAGS and `CRASHLAB_MK_CALLER` carry `CTRL=` and `NAME=`; `CTRL` and `NAME` are exported with their
values). No source names a time macro (T1); whether qcc or the compiler reads any of those variables is UNVERIFIED
(QNX's driver was not read). The three recorded same-commit pairs (section 0) were byte-equal.
**If they are not equal:** matrix-ctl refuses with 1.2's line, naming both hashes, before it writes the stamp; the
calibration build stops at matrix-ctl (build-q4a.sh would record `build_q4a=STOPPED make-matrix-ctl failed`); nothing
is accepted. The card's goal would then not be met by this fix: the builder records the two hashes and stops for the
lead. No fallback that accepts two different binaries is planned.

### 1.4 The Makefile change (matrix-ctl only; `Makefile:664-678` at b6fb141)
After the controller's elf-check, a new command, and the append's program line from its output:
```
	# T-01g (scope 1): the controller's program line for the stamp, from the elf-check that checked it. The calibration
	# build (CTRL the lab program NAME's own source, target/<group>/NAME.c, built by make target) adds none: matrix-program
	# refuses unless the rebuilt binary's SHA-256 is the stamp's one line for NAME (the lab's own binary), which stays
	$(BUILD_PY) matrix-program $(STAMP) "$$NAME" "$$CTRL" $(BUILD)/target/matrix-elf-check.txt $(GROUPS) \
	  > $(BUILD)/target/matrix-program.txt
	{
	  ... (the five matrix lines, unchanged)
	  # T-01d (scope 6): the controller's program line, so make image ties it too (none for the calibration build, T-01g)
	  cat $(BUILD)/target/matrix-program.txt
	  cat $(BUILD)/target/freeze-check.txt
	} >> $(STAMP)
	[ -s $(BUILD)/target/matrix-program.txt ] || echo "the calibration build: $$NAME is the lab's own binary (the stamp's program line for it); no second line"
```
CTRL and NAME stay quoted shell variables (`test_t04b_matrix_source` MakefileMatrix: no `$(CTRL)`/`$(NAME)` in the
recipe, the compile line unchanged, no blank line inside it); `$(STAMP)`, `$(BUILD)`, `$(GROUPS)`, `$(BUILD_PY)` are
overrides; no assignment is added (A3); the recipe's first line stays `@$(CALLER_CHECK)` (FA2s).

### 1.5 host/build_tools.py
One function, `cmd_matrix_program(args)`, after `cmd_manifest_check`, one `elif` in `main()`, and its entry in the
module docstring:
```
  matrix-program STAMP NAME CTRL ELF_CHECK GROUP ...
      T-01g (scope 1): the program line `make matrix-ctl` adds to the stamp for its controller NAME. Prints
      ELF_CHECK's `program_sha256 ` lines unchanged, except in the calibration build: CTRL is target/<GROUP>/NAME.c
      for one of the GROUPs make target compiles (NAME a lab program, CTRL its own source) and STAMP holds exactly one
      `program_sha256 <sha256> NAME` line. Then ELF_CHECK must hold exactly one program line, for NAME, with that
      line's SHA-256 (the rebuilt binary is the lab's own), and nothing is printed: the stamp keeps make target's one
      line. STAMP's other lines are not read here; make image checks them (programs, manifest-check).
```

### 1.6 Docs (scope 4)
`docs/build-chain.md` gains one sentence, as a one-bullet block after T-01f's (the document's per-card form), "From
card T-01g (<the plan ruling's number>):", before "Stated limits":
"- **The calibration build (scope 1).** `make matrix CTRL=target/controllers/reference.c NAME=reference` builds one lab
program twice, so `make matrix-ctl` adds no second program line for it and refuses unless the rebuilt binary's SHA-256
is the line `make target` wrote (the image then holds the lab's own binary); a name twice in any other way is refused
by `make image` as before."

### 1.7 locks/card and S-02 (scope 5)
- **What S-02's committed scripts read from `locks/card`:** nothing directly (section 0: no file under
  `docs/evidence/S-02/q4a/` or `scratch/` names it). They reach it only through the Makefile recipes build-q4a.sh runs
  (make target, make matrix-ctl, make image PROFILE=matrix), and of those only matrix-ctl reads it: `CARD_CHECK`
  (`Makefile:208-211`: `build_tools.py card-id` must accept the file's one line, and the parse-time CARD must not be
  empty) and `freeze_check.py "$(CURDIR)" "$(CARD)"` (`Makefile:656`), whose four lines (lab_freeze from
  `docs/evidence/<CARD>/lab-freeze*.txt`, then the newest checker tag's) go into the stamp and from there into the
  manifest. make target and make image read no card. a6's `freeze_expected` reads `<run commit>:locks/card` when a6
  judges a matrix run; S-02's E5 readout does not run a6 (`docs/evidence/S-02/scratch/e5_gate.py:172` replaces the
  checker's run gate with one that returns no problems, R212).
- **With T-01g or T-04f the lines are the same** (C1): neither card folder has a lab-freeze record, so both give
  `lab_freeze=none`, `lab_freeze_changed_files=none`, `checker_v7=d416d11…`, `checker_v7_changed_files=0`; T-01g
  changes nothing under CHECKER_PATHS (A4).
- **The value the close leaves:** the red commit sets `T-01g` (the card). The close (report) commit sets it back to
  `T-04f`, the value at ec73e61, when S-02's E5 build was refused, so S-02's next owner build differs from that one
  only by T-01g's own changes (Q3). Its freeze lines would be the same with either value.

## 2. Tests (scopes 2 and 3) and mutants
All in scratch repositories with the fake SDP, never the real tree, with `ScratchRepo(..., minimal_env=True)` (make is
`/usr/bin/make`, every process an environment built for it: R282 condition 3) and MatrixScratch's files (Q4). Every
failure message starts with its tag; `longMessage = False`. New files: `tests/host/test_t01g_build_chain.py` (make)
and `tests/host/test_t01g_units.py` (`matrix-program` on data files, run as `python3 -I -B host/build_tools.py`).
"Red" = fails on a clean clone of b6fb141 holding the new tests, for the reason named; "green" = passes on the fix.

| Tag | Case | Red on b6fb141 (named reason) | Green |
|---|---|---|---|
| GC0 | the calibration build, build-q4a.sh's three steps (P1) | image exit 2, `build_tools: refusing: the stamp names the program reference twice` | each step exit 0; exactly one `program_sha256 … reference` line in the stamp, equal to `matrix_ctl_bin_sha256`, to the file and to the manifest's `stage/bin/reference` line; stage/bin holds lab_test, reference, runner, simd; the calibration line printed |
| GC0m | the calibration build through `make matrix`, fake runner (P8) | exit 2, the same line, the runner never ran | exit 0, the runner ran once, `--suite matrix-reference`, `make_cmd=make matrix CTRL=target/controllers/reference.c NAME=reference` |
| GC1 | P1 with a different rebuilt binary (P3) | matrix-ctl exit 0; image exit 2 with the "twice" line | matrix-ctl exit 2 with 1.2's line naming both hashes; no `matrix_ctl_` line in the stamp; image refuses with `build/target/x86_64/reference has sha256 <new>, not the stamp's <old> (changed after make target)` |
| GS2c | CTRL not its own source: a byte-identical copy at `target/image/reference.c` (P2) | control | matrix-ctl exit 0; image exit 2, `… names the program reference twice` (both commits) |
| GS2b | NAME not a lab program: `program_sha256 <64 a's> ctl-x` in the stamp (P7) | control | image exit 2, `… names the program ctl-x twice` (both) |
| GS2m | a malformed program line (P5) | control | matrix-ctl exit 0; image exit 2, P5's line (both) |
| GS2n | no program line (P6) | control | matrix-ctl exit 0; image exit 2, P6's line from its start to the first `;` (both) |
| GK | the honest ctl-x build (P4) | control | each step exit 0; one ctl-x line, right after `matrix_ctl_elf_check=ok`, equal to `matrix_ctl_bin_sha256` (both) |
| GU1 | units: the calibration case, equal hashes | `matrix-program` is not a command (usage, exit 2) | exit 0, nothing printed |
| GU2 | units: the calibration case, different hashes | as GU1 | exit 1, 1.2's line exactly |
| GU3 | units: CTRL not in `own` (`target/image/reference.c`; `target/controllers/other.c` with NAME reference; a group not listed) | as GU1 | prints `new` unchanged |
| GU4 | units: CTRL its own source, and `have` with no line, and with two | as GU1 | prints `new` unchanged |
| GU5 | units: a malformed `program_sha256 xyz reference` beside the good line (compared with the good one), and alone (fall-through) | as GU1 | as stated |
| GU6 | units: the calibration case with ELF_CHECK holding no program line, two, or one for another name | as GU1 | exit 1, 1.2's ELF_CHECK line |
| GU7 | units: four arguments; a STAMP that cannot be read | as GU1 | the usage line; read_text()'s line |

Scope 2's cases (GS2c, GS2b, GS2m, GS2n) are refused on both commits with the same exact line, by the unchanged make
image; GC1 (the calibration case with two SHA-256 values) is refused on both, with the "twice" line at b6fb141 and
1.2's line at the fix (the card's "refuses if they differ"). No existing test changes; `test_matrix_target.py:89`
stays and passes on both.

**Mutants** (`mutants.py`, T-01f's form: each applied to a clean clone of the fix commit, its search text checked to
occur once before the run, its named tests run and shown failing; a mutant counts only if its named test runs):

| Mutant | Change | Caught by |
|---|---|---|
| m1 | never the calibration case (always print `new`: the start commit's behaviour) | GC0, GC0m, GU1 |
| m2 | no own-source condition (any CTRL with one stamp line is the calibration case) | GS2c (image exits 0), GS2b (1.2's line, not "twice"), GU3 |
| m3 | no SHA-256 comparison | GC1 (image's "changed after make target", not 1.2's line), GU2 |
| m4 | compared with the stamp's first program line instead of NAME's | GC0, GU1 |
| m5 | the stamp read with `stamp_programs()` (every line checked here) | GS2m (refused at matrix-ctl, not image), GU5 |
| m6 | `have` count `!= 1` read as `> 1` | GU4 (no line: an error, not `new`) |
| m7 | ELF_CHECK's line taken without its count or name | GU6 |
| m8 | nothing printed when the stamp has no program line at all | GS2n (image: "no program_sha256 line", not P6's) |
| m9 | the Makefile appends nothing from matrix-program's output | GK (image: "holds ctl-x, which ... does not name") |

**Stamp comparison (redgreen.sh, evidence, not a test):** ctl-x and the calibration build in scratch clones of b6fb141
and of the fix: ctl-x's stamps differ only in `git_commit=`; the calibration stamp at the fix is the start's without
its second reference line (and `git_commit=`). Both inputs checked to exist, be non-empty and have the expected
size before the comparison.

## 3. Files this card changes (after the OK)
`Makefile` (matrix-ctl, 1.4); `host/build_tools.py` (1.5); `docs/build-chain.md` (1.6); the two new test files;
`locks/card` (`T-01g` in the red commit, `T-04f` in the close commit, Q3); `docs/evidence/T-01g/`. Not changed:
`tests/host/scratch_repo.py`, `tests/host/test_matrix_target.py`, `host/matrix_input.py`, `checker/`, any CHECKER_PATHS
or baseline-guarded file, `tests/baseline/`, the thresholds, any committed run, verdict record or report. A7: none of
the changed files is baseline-guarded or under CHECKER_PATHS (B1), so the owner's gate at fbc7860 is expected to exit 0
with no new baseline.

## 4. Sequencing (each commit after the full suite, run with no `QNX_` variable set (R311), read, then committed by explicit path in a separate step; R305 holds)
1. This plan; the suite; commit; hand-off; wait for the lead's ruling.
2. Red commit: `locks/card` = T-01g; the two test files; `redgreen.sh`, `red_check.py`. Red on clean clones of b6fb141
   and of the red commit (A1): each red test fails for its named reason (its exact line), each control passes; the
   suite on the red tree fails exactly the red set (later tools folders run directly, P-01b lesson).
3. Fix commit: Makefile, host/build_tools.py, docs/build-chain.md. Green on a clean clone (A2); the full suite; A3
   (T-01f's a3.sh form at the fix), A4, A6; `mutants.py`; the stamp comparison; the A5 trial on the fake SDP.
4. Evidence commit with `stop-a5.md`, `a5.sh`, `a5_check.py`, the trial; hand-off; the lead reads them before the
   owner's A5 and A7.
5. After A5 and A7: `a5/` copied (the home folder as `~`), `report.md` (A8), `locks/card` back to T-04f (Q3); `git
   fsck --full` before the close; hand-off.

## 5. A5: the owner's commands (Ubuntu terminal app, repository root, a clean tree, at the evidence commit)
```
git status --porcelain
. ~/qnx800/qnxsdp-env.sh
unset MAKEFLAGS
bash docs/evidence/T-01g/a5.sh <fix commit>
```
`a5.sh` is T-01f's approved a5.sh form (its refusals: QNX_HOST and QNX_TARGET set, no GIT_* variable (`compgen -e`),
a clean tree, `build/t01g/a5/` absent) with START = b6fb141 and these steps; every make runs as build-q4a.sh runs it
(`env -i` with HOME, PATH, the four QNX_ variables, `LC_ALL=C`, `PYTHONDONTWRITEBYTECODE=1`; the SDP's make by its full
path; refused if MAKEFLAGS is set: Q5), stdin `/dev/null`:
1. two clean clones, `start/` (b6fb141) and `green/` (the fix);
2. start/: make target (its programs' SHA-256 and its stamp kept), make matrix-ctl `CTRL=target/controllers/reference.c
   NAME=reference`, make image PROFILE=matrix: want 0, 0, non-zero with `build_tools: refusing: the stamp names the
   program reference twice`, and no deploy manifest;
3. green/: make target (programs and stamp kept), make image PROFILE=none (exit 0, manifest kept); then make target,
   make matrix-ctl (the same arguments), make image PROFILE=matrix: each exit 0; the stamp holds one reference line,
   equal to `matrix_ctl_bin_sha256`, the file's SHA-256 and the manifest's `stage/bin/reference` line; stage/bin is
   lab_test, reference, runner, simd;
4. each program of start's make target against green's first make target: `.text`, `.rodata` and `.data` compared by
   `docs/evidence/T-01c/a2_sections.sh` with the SDP's `ntox86_64-objcopy` (T-01e's a5 method); whole-file SHA-256s
   listed as data;
5. `a5_check.py`: one line per condition, a FAIL when its evidence is missing, then `a5=PASS` or `a5=FAIL`.
No QEMU, no network; it writes under `build/t01g/a5/` only; the home folder as `~` by a `python3 -I` step.

## 6. Acceptance mapping
A1 redgreen.sh and red_check.py (section 2). A2 the green clone, `make host-test`, `make hero-test`. A3 T-01d's
Makefile test M still lists exactly the seven inputs (no assignment is added; T-01f's a3.sh form, with its seeded
`:=`). A4 `python3 -I -B host/freeze_check.py . T-01g` prints `checker_v7_changed_files=0`. A5 section 5. A6 `git show
--name-only` of each builder commit (no CHECKER_PATHS or baseline-guarded file, nothing under tests/baseline/, no
committed run, verdict record or report). A7 the owner runs WORKFLOW's gate command with `B=fbc7860`. A8 report.md.

## 7. Not covered, and stated limits
- The fix relies on the compile being deterministic at one path (1.3): three same-commit pairs show it, none proves it; if a later
  SDP writes the time or a random build ID, the calibration build is refused at matrix-ctl (it fails closed).
- A stamp written or edited by hand is outside every build check (build-chain.md), as before. For example, with NAME's
  line removed by hand, matrix-ctl appends its own line (the fall-through), as today.
- The rule takes make target's stamp line as the lab's own binary: make target wrote it from the bytes elf-check checked.
- The fake qcc writes a header and the source, so P2's copy gives the same bytes; the real compiler would likely differ
  there (the source path is in the debug info: UNVERIFIED, not needed, since the own-source rule refuses P2 by its path).
- Seen while reading, not run, outside this card, no change: matrix-ctl does not read the stamp's `mutant=` line, so a
  hand-run `make target MUTANT=mN` followed by matrix-ctl builds on a mutant tree (`make matrix` itself runs make target
  without MUTANT and refuses MUTANT). Whether a6 refuses such a run is UNVERIFIED.

## 8. Questions for the lead (each with my recommendation; I go ahead only after the OK)
- **Q1** In the calibration case the stamp keeps one program line for NAME (matrix-ctl writes no second), rather than
  two equal lines that make image would accept. One line keeps `stamp_programs`, `programs`, `manifest-check` and the
  manifest's one-line-per-name form unchanged. Recommend one line.
- **Q2** The calibration case is decided as 1.2 states it (CTRL is `target/<g>/NAME.c` for a g of `$(GROUPS)`, and the
  stamp holds exactly one well-formed line for NAME); every other case appends as today, so scope 2's cases are refused
  by the unchanged make image with today's lines (controls on both commits), and only the calibration case with a
  different binary moves to matrix-ctl's new line. Recommend yes.
- **Q3** `locks/card`: T-01g from the red commit, back to T-04f in the close commit (1.7). Recommend yes; leaving
  T-01g gives the same freeze lines.
- **Q4** The new tests build their own scratch repository with `minimal_env=True` and MatrixScratch's files (MatrixScratch
  itself uses the session's environment); no change to scratch_repo.py or test_matrix_target.py. Recommend yes.
- **Q5** A5's makes run in build-q4a.sh's form (`env -i`, the SDP's make by its full path, MAKEFLAGS unset), the form
  of S-02's next owner build, rather than T-01f's (the shell's make, with qnxsdp-env.sh's MAKEFLAGS). Recommend yes.
- **Q6** R315 (F-1): is it to be committed in docs/tasks/S-02.md? This card's work does not depend on it.
- **Q7** GC0m (the calibration build through `make matrix` with a fake runner, P8) as a red test beside build-q4a.sh's
  three steps. Recommend yes: it is the target the Makefile's own comment names (`Makefile:612-617`).

## 9. UNVERIFIED (not run or not checked)
- The design on the real SDP (A5 is the owner's); whether qcc or the compiler reads the environment variables that
  differ between the two compiles (1.3).
- The red and green results of section 2, except the premises P1-P9 (probe.txt, at the start commit).
- The session's effort setting.

## 10. Mistakes this round
- facts.py's first run printed one compile line (M1): its test stripped only tabs, and make target's line is indented
  with spaces after the tab. Fixed; the same run listed all 52 manifests in R1, now only the 3 commits with a matrix run.
  facts.txt is the second run.
- probe.py's P8 and P9 were added after its first run (P1-P7 only) and first placed before P1; probe.txt is the second
  run, with P1-P9 in order.
- The first draft of section 0 said docs/CONTEXT.md and docs/WORKFLOW.md were not read in full, though the card lists
  them; caught on rereading NEXT 50 step 1. I read them, and docs/tasks/T-01f.md and docs/build-chain.md in full,
  before the suite; nothing in them changed the design.

## 11. The commands behind section 0 (repository root, sandbox, no QNX_ variable set)
- `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C timeout 600 python3 -I -B docs/evidence/T-01g/facts.py >
  build/t01g/facts.txt 2>&1 < /dev/null` (exit 0, 69 lines), copied as facts.txt; `grep -c -F "$HOME"` on it: 0.
- `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C TMPDIR="$TMPDIR" timeout 900 python3 -I -B
  docs/evidence/T-01g/probe.py > build/t01g/probe.txt 2>&1 < /dev/null` (exit 0), copied as probe.txt; `grep -c -F
  "$HOME"`: 0. Its scratch folders are `mkdtemp()` folders under TMPDIR, outside the repository, removed at the end.
- The S-02 card's end: `sed -n 440,482p docs/tasks/S-02.md`; `git show --stat HEAD` (one file, docs/tasks/T-01g.md).
- `grep -n 'run_gate' docs/evidence/S-02/scratch/e5_gate.py`: line 172, `check.evidence_in.run_gate = lambda run_dir:
  []   # the one change: the run gate is not run (R212)`.
- The suite: `make host-test`, then `make hero-test` (`suite-plan-host.txt`, `suite-plan-hero.txt`).
