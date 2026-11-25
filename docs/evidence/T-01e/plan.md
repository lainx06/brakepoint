# T-01e plan: the t01d-r1 fixes (the child make, the card text, the folder name, traceprinter, ELF entry)

Card: `docs/tasks/T-01e.md` (R280, R281; approved by the owner, "Approve, before T-04f"). NEXT 25 (next.sh: number 25,
sha256 `c89252a9…`). Start commit: **f3b2e38** (holds R280-R281; HEAD when this plan was written). Builder: Opus 5.5
(`claude-opus-5-5`); the card names effort xhigh (not read from inside the session: UNVERIFIED). Compaction: none.

**Nothing is built yet.** This plan changes no tracked file. It adds only this folder: `plan.md`, `facts.sh` and
`facts.txt` (the SDP's files, the card ids, the repository's patterns), `make_probe.py` with `make-probe.Makefile`,
`make-probe.fake-make` and `make-probe.txt` (GNU make 4.3 and the SDP's 4.4.1 on a small makefile), `gitname.py` and
`gitname.txt` (the start commit's Makefile in a scratch repository), and the suite records. `locks/card` is not set.

## 0. What I read, and the facts this plan rests on
Read: CLAUDE.md (with "Lessons from T-01d"), docs/CONTEXT.md, docs/WORKFLOW.md, the card,
`docs/evidence/T-01d/triage-t01d-r1.md` (R280, R281), `docs/evidence/reviews/raw/t01d-r1/codex-last-message.txt`,
`docs/build-chain.md`, `Makefile`, `host/build_tools.py`, `tests/host/scratch_repo.py`, `docs/tasks/T-01d.md`
(R276-R279), `docs/evidence/T-01d/plan.md` (its form, M11), `tests/host/test_t01d_build_inputs.py` (its helpers and
K4, K5), `host/src_stamp.py`'s usage text (`tracked`), `tools/loop/handoff.sh`, `host/baseline_gate.py` (no `card`
comparison), `docs/evidence/T-01d/a5.sh` (A5's form), and `~/qnx800/qnxsdp-env.sh`. I did not read Codex's
`.breaker/probes.py`; the tests are written from the report's descriptions.

**Measured (make-probe.txt: both makes, a fake `make` first on PATH, the parent started as `/usr/bin/make` or the SDP's
make with argv[0] `make`, as Codex did):**
- G1 With `override MAKE := /proc/$$PPID/exe`, `$(MAKE) child` ran the parent's own file (the child's
  `/proc/$PPID/exe` is `/usr/bin/make`, resp. `~/qnx800/host/linux/x86_64/usr/bin/make`); the fake never ran. The
  child's `MAKE` origin is `override` and its `MAKE_COMMAND` is `/proc/<pid>/exe`. With `-j2` the child got the
  jobserver (`--jobserver-auth=` in its MAKEFLAGS), so make still treats the line as a sub-make. A failing child
  prints `exe[1]: *** …` (make names itself after argv[0]'s last part); the parent's line still reads `make: ***`.
- G2 An environment variable named `GIT_X$(touch${IFS}inj-marker)` (one word) is listed in `$(.VARIABLES)`, and a
  recipe that pastes the GIT_ names as STAMP_ENV does (`env -u <name> true`) ran the `touch`: marker made, both makes.
  T-01d's M11 found nothing because its names held a space, which splits a `.VARIABLES` word.
- G3 (gitname.txt, f3b2e38's Makefile, scratch repository, fake SDP) `make target` with that variable: **the marker
  was made**, then the build refused (src_stamp.py refuses the GIT_* set), exit 2, no stamp. REQUIRE_QNX's
  `$(BUILD_PY)` (STAMP_ENV) is pasted before git-guard's check-caller-env runs. Builder finding **D1g**.

**The SDP and the programs (facts.txt):**
- F1 `qnxsdp-env.sh` 12-23: `QNX_BASE=$(cd "${SCRIPT_DIR}"; pwd)`; on Linux `QNX_HOST=$QNX_BASE/host/linux/x86_64`;
  `QNX_TARGET=$QNX_BASE/target/qnx`. One QNX_BASE for both.
- F2, F3 `$QNX_TARGET/x86_64/usr/bin/traceprinter`: a regular file, 177832 bytes, mode 755, SHA-256
  `b0da37a44041f4d8ba14bb542367d4449baa63726412ff67724434b5a93cc7a6`. Exactly one descriptor lists its SHA-512 (equal):
  `.packages/metadata/com.qnx.qnx800.target.microkernel.tools/0.1.0.00132T202605281115L/AssetDescriptor.json`,
  name `target/qnx/x86_64/usr/bin/traceprinter`, mimeType `Qnx/Elf`.
- F4 It passes `elf-check` at f3b2e38, and its entry 0xb0a0 lies in the file bytes of its `R E` PT_LOAD
  (vaddr 0, filesz 0x24080): the rule planned for scope 6 accepts it.
- F5 That rule accepts all 140 QNX programs earlier builds left under `build/` (T-01d's A5 clones included).
- F6 Every card id in `docs/tasks/` and `docs/evidence/` (23) matches handoff.sh 54's pattern.
- F7 The patterns that accept only T ids: Makefile 213 (card-check) and 637 (ktrace-decode's RUN_DIR),
  `host/qemu-run.sh` 104 and 109, `checker/check.py` 129 (a checker file), `host/freeze_check.py` 54 (guarded),
  `host/a5-check.sh` 55, `tests/host/test_qemu_run.py` 898.
- F8 `locks/card` held `S-01` once in its history.
- F9 The owner's baseline guards 19 files (verdicts.json `guarded`); none is a file this plan changes.
- F10 4062 tracked files, 509 MB.

- G4 (bash 5.2, the commands in section 11) `set -e; export X=$(false); echo …` printed its line: `export`'s own
  status hides a failing command substitution; `X=$(false)` alone stopped the shell (exit 1).

**Read in the Makefile at f3b2e38 (not run):** the 11 `$(MAKE)` recipe lines (`grep -n '$(MAKE)' Makefile`; a
twelfth match is the comment at 155) sit in 8 recipes: deploy (488, 489), boot-test
498, features 504, sim 512, lab 521, matrix (541-543), trace 604, secpol 610. `ktrace-decode` (629-688) runs no
make-caller; its prerequisites `require-qnx`, `git-guard` and `card-check` paste STAMP_ENV, CURDIR and CARD before
it; line 650 pastes `$(QNX_HOST)`; line 686 puts `$HOME` into a sed program.

## 1. The design

### 1.1 Scope 1 (B1): every `$(MAKE)` runs the parent's checked make
1. `override MAKE := /proc/$$PPID/exe`, right after the origins line (26), which reads MAKE's origin first. In a recipe
   (`.ONESHELL`: one bash per recipe, started by make) `$PPID` is the make that read this Makefile, and bash keeps
   the value in subshells. Executing `/proc/<pid>/exe` runs the file that process runs: the same inode (Linux refuses
   to open a running program for writing, ETXTBSY; a file renamed over its path is a new inode, which
   `/proc/<pid>/exe` does not follow). No name is looked up on PATH. The text `$(MAKE)` stays in the recipes, so make
   still treats those lines as sub-makes (G1).
2. `make-id` reads the running make's bytes through `/proc/PID/exe` and refuses unless their SHA-256 equals that of the
   file at its real path, which must still be `/usr/bin/make` or the SDP's make listed in a descriptor. So the file
   make-id checked is the file a sub-make runs. Its four output lines (the stamp's) do not change.
3. New `host/build_tools.py make-parent PID`: make-id's check, printing one line `<sha256> <real path>`. Each of the 8
   recipes that hold `$(MAKE)` runs, after make-caller and before its first `$(MAKE)`:
   `parent=$$($(BUILD_TOOL) make-parent "$$PPID")`, then `export CRASHLAB_MK_PARENT_MAKE=$$parent`, where `BUILD_TOOL`
   is `/usr/bin/env PATH=$(BUILD_PATH) python3 -I host/build_tools.py` (no STAMP_ENV, no program found on the run
   recipes' caller PATH). The plain assignment comes first because `bash -e` stops on it when make-parent refuses,
   and would not on `export X=$(…)` (G4).
4. **How a sub-make shows it:** CALLER_CHECK passes the make's pid (`make-caller "$$PPID"`). When
   `CRASHLAB_MK_PARENT_MAKE` is set, make-caller refuses unless the make running this recipe has that real path and
   SHA-256 (read through `/proc/PID/exe`): "this make is not the file its parent make checked". make-caller is the
   first command of every build and run recipe, so each sub-make (deploy, target, image, matrix-ctl) checks itself
   against its parent before anything else. `make target`'s stamp keeps its make lines (`make_path`, `make_sha256`),
   which the tests compare with the parent's file. A top-level make whose caller sets the variable is checked the same
   way: a wrong value refuses, a right one changes nothing.
5. A sub-make's own error lines now read `exe[1]: ***` (G1). No record reads them; the green run checks that no test
   matches `make[1]`.

### 1.2 Scope 2 (B2): `make image` refuses a tracked file that differs from HEAD
In `image`, after the stamp-commit and `programs` checks and before `rm -rf $(IMAGE_DIR)`:
`$(STAMP_PY) tracked "$(CURDIR)" > $(BUILD)/image-tracked.txt`, then refuse unless
`$(call one_zero,tracked_blob_mismatches,$(BUILD)/image-tracked.txt)`, listing the `tracked_blob` lines.
`src_stamp.py tracked` (unchanged; guarded) hashes every file of HEAD's tree on disk, so neither the index nor an
assume-unchanged or skip-worktree flag can hide a change. The stamp and the manifest keep their lines (the stamp still
describes `make target`'s tree). It covers every profile and the matrix image. Cost: 509 MB hashed per image in the
real tree (F10). Consequence: every run target refuses while a tracked file differs from HEAD; CLAUDE.md already rules
out editing tracked files between a build and its run.

### 1.3 Scope 3 (C1): the card text
1. Parse time: `override CARD := $(shell /usr/bin/env -u BASH_ENV -u ENV PATH=/usr/bin:/bin python3 -I
   host/build_tools.py card-id $(LOCKS)/card 2>/dev/null)`. New `card-id FILE` opens the file without following a link
   and accepts only the bytes `<id>\n`, the id matching `^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$` (handoff.sh 54, the loop's
   pattern). It prints the id; otherwise it prints nothing, gives the reason on stderr and exits 1. So CARD holds an
   id or nothing: the file's other bytes never become a make value, and nothing of them is expanded or pasted.
2. `CARD_CHECK` (no STAMP_ENV): `$(BUILD_TOOL) card-id $(LOCKS)/card > /dev/null` (prints the reason), then
   `[ -n "$(CARD)" ]`, then card-check's folder test. Every recipe that uses CARD or RUNS_DIR runs it in its own text
   (a prerequisite can be skipped with `-o`): card-check, help, boot-test, features, sim, lab, trace, secpol, matrix,
   matrix-ctl, matrix-judge, qemu, ktrace-decode, a6-check. It comes after make-caller where a recipe has one, first
   otherwise, and in the run recipes before `$(MAKE) deploy`, so a bad card refuses before anything is built.
3. card-check's run rule `^T-[0-9]{2}[a-z]?$` (213) stays for the run targets: qemu-run.sh, check.py, freeze_check.py
   and a5-check.sh accept only T ids (F7), and none of them changes here (Q3).
4. **The ids the loop accepts** (handoff.sh 54): one or two capital letters, `-`, two digits, then any number of
   lower-case letters or digits: `P-01`, `SP-01`, `ST-01`, `S-02`, `T-04b`, `P-01c`, `AB-12abc9`. In use (F6): P-01,
   P-01b, P-01c, S-01, SP-01, T-01, T-01b, T-01c, T-01d, T-01e, T-02, T-03a, T-03b, T-03c, T-04a, T-04b, T-04c, T-04d,
   T-04e, T-04f, T-04g, T-05, T-06. No other tools/loop script takes a card id (F7's grep).

### 1.4 Scope 4 (D1): every outside value a recipe pastes as shell text
| # | Value | From | Pasted in | Checked before its first paste, after this card |
|---|---|---|---|---|
| 1 | `CURDIR` | make's getcwd: the checkout's folder | GIT, GIT_PIN, GIT_GUARD, PATHMAP (unquoted, qcc's line), the `"$(CURDIR)"` arguments of src_stamp.py, matrix_input.py, freeze_check.py: target, image, matrix-ctl, matrix, git-guard, ktrace-decode | make-caller: `^/[A-Za-z0-9_./+-]*$`, and equal to its working folder (`CRASHLAB_MK_CURDIR`, exported, never pasted) |
| 2 | `CARD`, `RUNS_DIR` | `locks/card` | help, card-check, QEMU_RUNNER (7 run recipes), qemu, matrix, matrix-ctl, matrix-judge, ktrace-decode, a6-check | an id or empty by construction (1.3) |
| 3 | `QNX_HOST`, `QNX_TARGET` | environment | QCC, MKQNXIMAGE, MKQNXIMAGE_PATH (target, image, matrix-ctl); image's traceprinter and tracelogger paths; ktrace-decode 650 | make-caller's existing character check; new: ktrace-decode runs make-caller first |
| 4 | GIT_* variable **names** | environment (STAMP_GIT_NAMES) | STAMP_ENV inside BUILD_PY, STAMP_PY, GIT: target, image, matrix-ctl, matrix, require-qnx, git-guard, ktrace-decode | make-caller: each GIT_* name in its environment matches `^GIT_[A-Za-z0-9_]+$`, else refused (named as a JSON string). D1g (G2, G3) |
| 5 | `PROFILE`, `MUTANT`, `SECPOL_MODE` | inputs | target, image, deploy, the run recipes, matrix | make-caller's lists, as today: each recipe that pastes one runs make-caller as its first command (matrix's git-guard prerequisite pastes none of them). No change |
| 6 | `MAKE_VERSION` | make's own (origin checked) | target 232 | no change |

Not pasted: `CTRL`, `NAME`, `RUN`, `RUN_DIR` (quoted shell variables, T-01d P4); `MAKEFILE_LIST` and the
`CRASHLAB_MK_*` lists (environment only). **Another language:** `$HOME` in ktrace-decode 686
(`sed -i -e "s#$${HOME}#~#g"`) is not pasted by make, but the caller's HOME becomes sed program text (a `#` ends the
`s` command, and GNU sed's `e` command runs a shell command); read, not run. Q5: make-caller also requires HOME in the
plain set. make-caller becomes the first command of `git-guard`, `require-qnx` and `ktrace-decode` too, so it runs
before every line that pastes rows 1, 3 or 4, prerequisites included (matrix's and ktrace-decode's).

### 1.5 Scope 5 (E1): QNX_TARGET and traceprinter
1. **The relation (F1):** QNX_TARGET, normalized, must equal `QNX_BASE + "/target/qnx"`, QNX_BASE being QNX_HOST
   without `/host/linux/x86_64` (as `qnx_paths()` derives it). New `build_tools.py sdp-target [NAME ...]` checks it;
   REQUIRE_QNX runs it, so target, image, matrix-ctl and require-qnx refuse another target tree. qcc reads
   QNX_TARGET's headers and libraries, so `make target` refuses one too (Q6).
2. `sdp-target traceprinter`: `$QNX_TARGET/x86_64/usr/bin/traceprinter` must be a regular file (lstat: a link is
   refused), whose SHA-512 exactly one descriptor lists for `target/qnx/x86_64/usr/bin/traceprinter` (check_tool's
   rule; the real SDP's: F3), and which passes `elf_problem()` (scope 6 included). No execute-bit rule: it is a target
   file, and the image gives it mode 755 (Q7). It prints `traceprinter_path=<QNX_TARGET>/x86_64/usr/bin/traceprinter`,
   `traceprinter_sha256=` and `traceprinter_package=`.
3. In `image` with PROFILE=trace it runs with the checks before anything is staged; its lines are kept in
   `build/image-traceprinter.txt` and later added to `build/image-tools.txt`, so the manifest records them. After the copy, the staged file's SHA-256 must equal
   `traceprinter_sha256`. manifest-check's `--extra traceprinter` becomes `--extra traceprinter=<sha256>`: exactly one
   `stage/bin/traceprinter` line, with that hash.
4. **The fake SDP** (scratch helper) follows qnxsdp-env.sh: QNX_TARGET moves from `sdp/target/qnx8` (which no
   qnxsdp-env.sh makes) to `sdp/target/qnx`, with a fake traceprinter (the QNX-form ELF header) at
   `x86_64/usr/bin/traceprinter`, listed in the descriptor (write_descriptor also lists target files).
   `test_matrix_target.py` 327's literal `qnx8` path becomes the helper's attribute (Q11).

### 1.6 Scope 6 (E2): the entry point
`elf_problem()` reads `e_entry` (offset 24) and each PT_LOAD's `p_vaddr` (+16). After "no PT_LOAD with the execute
flag", it refuses unless some PT_LOAD with PF_X and `p_filesz >= 1` has `p_vaddr <= e_entry` and
`e_entry - p_vaddr < p_filesz`: the entry lies in bytes mapped from the file (written without an addition, so nothing
wraps). Reason: `the entry point 0x… is not in the file bytes of an executable PT_LOAD`. The real traceprinter and all
140 earlier programs pass (F4, F5); Q9 (file size, not memory size).

### 1.7 Scope 8 (docs)
`docs/build-chain.md` gains "From card T-01e (rulings R280, R281), after the review round t01d-r1:" with one plain
sentence for each of scopes 1-6 (no claim word), and its limits say: a planted *parent* make is still a limit, while
sub-makes run the parent's file; tracelogger is hashed from the checked target tree but not checked against a
descriptor (1.5).

## 2. Tests (scope 7)
All on scratch repositories with the fake SDP, never the real tree; variables from the environment are set from
Python (`extra_env`). New files: `tests/host/test_t01e_build_chain.py` (make in scratch repositories) and
`tests/host/test_t01e_units.py` (build_tools.py functions on data; make-caller with an injected make identity). Every
failure message starts with its tag; `longMessage = False`. "Red" = fails on a clean clone of f3b2e38 holding the new
tests and helper, for the row's reason (T-01d's redgreen.sh and red_check.py, adapted); "green" = passes on the fix.
A parent make is started as `/usr/bin/make` with argv[0] `make` (`subprocess.run(["make", …],
executable="/usr/bin/make")`), never by a PATH lookup, which would find the planted one.

| Tag | Probe re-run | Red on f3b2e38 (named reason) | Green |
|---|---|---|---|
| B1 | Codex childmake: a logging `make` that exits 0, first on PATH; `make deploy PROFILE=none` | exit 0, the planted make ran twice (target, image), no stamp | planted never ran; exit 0; stamp and manifest; stamp `make_path=/usr/bin/make`, `make_sha256` = its file's |
| B1r | the same planted make, a fake runner; `make boot-test`, `make sim`, `make lab` | planted ran for deploy; the runner ran with nothing built | planted never ran; the runner once each; stamp from /usr/bin/make |
| B1s | no planted make; a listed copy of /usr/bin/make in the fake `$QNX_HOST/usr/bin` (first on PATH); `make deploy PROFILE=none` | stamp `make_source=sdp` (PATH's make ran the child) | `make_source=system` (the parent's) |
| B1p | `make target` with `CRASHLAB_MK_PARENT_MAKE=<64 zeros> /usr/bin/make` | exit 0 (nothing reads it) | refused naming it; no stamp; qcc never ran |
| B1u | units: make-parent on a pid that is not a make (the test's own); make-caller with a parent identity equal, other path, other hash; make-id when the /proc bytes and the path's differ (injected) | no such code | refused, passes, refused, refused, refused |
| B2 | Codex oldbuild: `make target`; append to target/hello/hello.c; `make -o target target image PROFILE=none` | exit 0, manifest `git_modified_tracked_files=0` | refused naming target/hello/hello.c; no build/image, no manifest |
| B2a | that edit with `git update-index --assume-unchanged`; `make image PROFILE=none` | exit 0 | refused naming it |
| B2d | README (outside target/) changed after `make target`; `make image PROFILE=none` | exit 0 | refused naming README |
| C1 | Codex card: committed locks/card `T-02$(touch card-marker)`, fake runner, `make boot-test` | marker made, exit 0, runner ran | refused naming locks/card; no marker, no stamp; runner never ran |
| C1b | the backtick form; `make sim` | marker made | refused; no marker |
| C1o | `make -o card-check lab` with the `$(…)` card | marker made | refused; no marker |
| C1t | that card for each other target using CARD: help, a6-check, matrix-judge RUN=…, ktrace-decode RUN=…, qemu (the fake runner); and matrix-ctl CTRL=… NAME=… after an honest `make target` at the commit holding that card (set up as T-01d's D2m) | marker made (help's echo, a6-check's argument, card-check as a prerequisite, freeze_check's argument) | each exits non-zero naming locks/card; no marker |
| C1i | units: card-id accepts every id of 1.3.4 written as `<id>\n`; refuses `t-01`, `T-1`, `ABC-01`, `T-01-`, `T-01E`, `T-01\r\n`, no final newline, two lines, `T-02 `, a NUL byte, an empty file, a link | no card-id | as listed |
| C1w | control: committed `SP-01` (a loop id): `make help` prints it, exit 0; `make boot-test` refused by card-check's T rule | passes | passes |
| D1 | Codex curdir: repo renamed `repo$(touch curdir-marker)`, a `repo` link to it, `make target` from the renamed folder | marker, exit 0, stamp | refused naming CURDIR; no marker, no stamp |
| D1b | a backtick folder name; `make target` | marker | refused; no marker |
| D1m | from the `$(…)` folder: `make matrix CTRL=… NAME=…` (git-guard prerequisite) and `make ktrace-decode RUN=lab-…` | marker (from the prerequisite) | refused; no marker |
| D1g | G3: `GIT_X$(touch${IFS}gitname-marker)` in the environment; `make target`, `make image PROFILE=none`, `make git-guard`, `make require-qnx` | marker made | refused naming it (JSON form); no marker |
| D1q | `QNX_HOST` holding a backtick (a copy of the fake SDP at such a folder); `make ktrace-decode RUN=…` on a scratch lab run built as test_ktrace_decode.py builds one | marker made (line 650) | refused naming QNX_HOST; no marker |
| D1h | (if Q5) HOME holding `#` and a sed `e` command; ktrace-decode as in D1q | marker | refused naming HOME |
| E1 | Codex traceextra: after `make target`, a QNX_TARGET of another tree whose traceprinter is a shell script; `make image PROFILE=trace` | exit 0, the script staged | refused naming QNX_TARGET; build/image absent |
| E1t | that QNX_TARGET for `make target` | exit 0 | refused; qcc never ran |
| E1u | the SDP's traceprinter replaced by an unlisted file | exit 0 | refused: not listed |
| E1l | a link to a listed copy | exit 0 | refused: not a regular file |
| E1x | a listed traceprinter that is not ELF (the descriptor lists a script) | exit 0 | refused by the ELF check |
| E1m | units: manifest-check `--extra traceprinter=<h>` with another hash, two lines, none; equal | no such form | refused ×3; ok |
| E1r | honest trace image: `traceprinter_package=com.example.scratch.sdp 1.0.0` and `traceprinter_sha256` = the file's in the manifest | no such lines | present and equal |
| E1c | control: honest `make image PROFILE=trace`: exit 0, one `stage/bin/traceprinter` line equal to the file's SHA-256 | passes | passes |
| E2 | Codex elf: the fake qcc's header with entry 0xdeadbeef and its only exec PT_LOAD of file and memory size 0; `make target`, `make image PROFILE=none` | both exit 0, staged | target refused, no stamp; image refused (no stamp) |
| E2u | units: entry outside a non-empty exec load; a zero-size exec load; entry in a non-exec load; entry in the memory-only tail; entry at `p_vaddr + p_filesz` and at its last byte; values near 2**64 | ok in every case | refused, refused, refused, refused, refused / ok, no wrap; the honest fake header passes |

Controls: T-01d's tests (K1-K5 included) unchanged, C1w, E1c. **Existing tests that change, with the reason:**
`test_matrix_target.py` 327 (the fake SDP's target tree, 1.5.4); the make-caller environment in `test_t01d_units.py`
gains `CRASHLAB_MK_CURDIR` and the pid argument (1.1, 1.4). Any other change found in the red or green run (an image
made with a tracked file changed, a test reading `make[1]`) is stopped on and named.

## 3. Files this card changes (after the OK)
`Makefile`; `host/build_tools.py` (make-id, make-parent, make-caller, card-id, sdp-target, manifest-check, elf-check);
`tests/host/scratch_repo.py` (1.5.4); `tests/host/test_matrix_target.py` (one path); the two new test files;
`docs/build-chain.md`; `locks/card` (`T-01e`, in the red commit); `docs/evidence/T-01e/`. **A7:** none of these is
baseline-guarded (F9); `host/src_stamp.py`, `host/freeze_check.py`, `host/qemu-run.sh`, `checker/`, the CHECKER_PATHS
files, the thresholds, the runs and `tests/baseline/` are not touched. So the owner's gate at fbc7860 is expected to
exit 0 with no new baseline (the gate does not compare `card`).

## 4. Sequencing (each commit after the full suite, read, then committed by explicit path in a separate step)
1. This plan; wait for the OK.
2. Red commit: locks/card = T-01e; the new tests; the helper and test_matrix_target changes; redgreen.sh and
   red_check.py. Red on clean clones of f3b2e38 and of the red commit (A1); the suite on the red tree fails exactly the
   red set, with the later tools folders run directly (P-01b lesson).
3. Fix commit: Makefile, build_tools.py, docs/build-chain.md. Green on a clean clone (A2); the full suite; A3, A4, A6.
4. Evidence commit and `stop-a5.md` with a5.sh and a5_check.py; hand off; the lead reads both before the owner's run.
5. After the owner's A5: `a5/` copied (home as ~), `report.md` (A8); hand off.

## 5. A5: the owner's commands (Ubuntu terminal app, repository root, a clean tree, at the evidence commit)
```
. ~/qnx800/qnxsdp-env.sh
bash docs/evidence/T-01e/a5.sh <fix commit>
```
`a5.sh` (T-01d's form) refuses unless QNX_HOST and QNX_TARGET are set, no GIT_* variable is set, the tree is clean and
`build/t01e/a5/` is absent. It makes two local clones, `start/` (f3b2e38) and `green/` (the fix), runs `make target` in
start/ and, in green/, `make target`, `make image PROFILE=none`, `make image PROFILE=trace` and (Q10)
`make deploy PROFILE=none`, stdin from /dev/null; copies the stamps and both manifests; compares each program's
`.text`, `.rodata` and `.data` with T-01c's `a2_sections.sh`. `a5_check.py` prints one line per condition, each a FAIL
when its evidence is missing, then `a5=PASS` or `a5=FAIL`: every command exit 0; the trace manifest names
`traceprinter_package=com.qnx.qnx800.target.microkernel.tools 0.1.0.00132T202605281115L`, `traceprinter_sha256=b0da37a4…`
and exactly one `stage/bin/traceprinter` line with it; green's `program_sha256` lines equal its files; the three
sections equal for every program; (Q10) deploy's stamp names the SDP's make. No QEMU, no network; it writes under
`build/t01e/a5/` only.

## 6. Acceptance mapping
A1 redgreen.sh and red_check.py (section 2). A2 green clone and `make host-test`, `make hero-test`. A3
`test_t01d_makefile` M still lists the seven inputs (`override MAKE`, `CARD`, `BUILD_TOOL`, `CARD_CHECK` are
overrides). A4 `python3 -I -B host/freeze_check.py . T-01e`. A5 section 5. A6 `git show --name-only` of each builder
commit. A7 section 3; the owner runs WORKFLOW's gate command with `B=fbc7860`. A8 report.md.

## 7. Not covered, and stated limits
- A planted *parent* make (T-01c's limit): sub-makes are bound to the parent, not the parent to anything new.
- `/proc/<pid>/exe` needs Linux's /proc; the build runs on Linux only.
- tracelogger: hashed from the checked target tree (`sdp_tracelogger_sha256`), not checked against a descriptor; the
  SDP files mkqnximage puts into the image from QNX_TARGET are not checked one by one.
- ktrace-decode's host traceprinter (`$QNX_HOST/usr/bin/traceprinter`): only `-f` and `-x`, unless Q8.
- `make -o target target` skips the recipe and records nothing (R280, the rejected part of B2).
- Run folders of non-T cards (Q3). QNX_HOST itself and the descriptors' signatures (T-01c's limits).
- B2 checks tracked files; an untracked file outside `target/` does not stop an image.

## 8. Questions for the lead (each with my recommendation; I go ahead only after the OK)
- **Q1** B1's green is "the planted make never runs and the honest build completes with the parent's make", not a
  refusal (there is nothing left to refuse). Recommend yes.
- **Q2** The sub-make's showing (1.1.4): the parent's identity in `CRASHLAB_MK_PARENT_MAKE`, checked by each sub-make's
  make-caller, plus the stamp's make lines. Recommend yes.
- **Q3** card-check keeps its T rule for the run targets; the loop's pattern is the card text's check (C1). Widening
  the run rule would need qemu-run.sh, checker/check.py and the guarded freeze_check.py. Recommend keep.
- **Q4** `make help` with a bad card prints its other lines, then refuses (exit 1) with the card's message (it uses
  CARD). Recommend yes.
- **Q5** The builder's D1 findings go into this card as stricter checks with tests: D1g (GIT_* names, measured),
  ktrace-decode's QNX_HOST (read) and HOME as sed text (read). Recommend yes, joined to R280's table as builder
  findings, as T-01d's P1-P6 were.
- **Q6** The QNX_TARGET relation is checked in every build (REQUIRE_QNX), not only the trace image. Recommend yes.
- **Q7** No execute-bit rule for traceprinter (a target file). Recommend yes.
- **Q8** ktrace-decode's host traceprinter gets sdp-tool's descriptor check (`traceprinter: usr/bin/traceprinter` in
  TOOLS, with a test and the fake SDP's copy listed). Recommend yes; otherwise it stays a stated limit.
- **Q9** E2 takes the file-backed bytes (`p_filesz`), the stricter reading of "maps at least one byte from the file".
  Recommend yes.
- **Q10** A5 adds `make deploy PROFILE=none` in green/ (B1 under the SDP's 4.4.1). Recommend yes.
- **Q11** The fake SDP's QNX_TARGET becomes `sdp/target/qnx` with a listed traceprinter, and test_matrix_target 327
  uses the helper's path. Recommend yes.
- **Q12** B2 uses `src_stamp.py tracked` (hashes every tracked file; about 509 MB per image in the real tree).
  Recommend yes.

## 9. UNVERIFIED (not run or not checked)
- The design on the real SDP (A5 is the owner's); D1q and D1h are from reading (their red runs will show them).
- `make qemu` and `make matrix-judge` under `-p` (carried from R277).
- That no existing test reads `make[1]`; the session's effort setting.

## 10. Mistakes this round
- The make probe's first run gave the injected name a `;`, so `env` ran with no command and printed this process's
  whole environment, which in the sandbox holds proxy credentials and an API-key variable, into the session's output
  and into `build/t01e/probe1/probe.txt` (untracked). Caught on reading the output. The file was overwritten by the
  rerun with a one-word `$(…)` name (make-probe.txt; scanned: no proxy, key or token text); nothing of it is committed.
  Lesson proposed: a probe that pastes text into a command keeps the command whole (`env` with no command prints the
  environment), and runs with a minimal environment.
- A cleanup `rm -rf` of a new probe folder was refused by the harness's safety check; the probe ran in another new
  folder, and nothing was removed (`build/t01e/` holds both).
- Reading the plan again during its first suite run, I found 1.1.3's `export X=$(…)` (G4) and a wrong count (12 for
  11 `$(MAKE)` lines). That run was stopped (by its task id, about four minutes in, no process left), the plan
  corrected, and the suite run again on the corrected tree: the records are the second run's.

## 11. The commands behind section 0 (repository root, sandbox, QNX_HOST unset)
- `bash docs/evidence/T-01e/facts.sh > docs/evidence/T-01e/facts.txt 2>&1` (exit 0).
- In `build/t01e/probe1/` (w/Makefile = `make-probe.Makefile`, fake/make = `make-probe.fake-make`):
  `timeout 300 python3 -I probe.py > probe.txt 2>&1` (exit 0); copied as `make_probe.py`, `make-probe.txt`.
- `timeout 300 python3 -I -B - > build/t01e/probe2/gitname.txt 2>&1`, its text given on stdin by a quoted
  here-document, equal to `gitname.py` (exit 0); copied as `gitname.txt`.
- G4: `bash -c 'set -e; export X=$(false); echo "export hid the failure"'` printed that line;
  `bash -c 'set -e; X=$(false); echo "not reached"'; echo "plain assignment exit=$?"` printed `plain assignment exit=1`.
- `grep -n '$(MAKE)' Makefile` (11 recipe lines, and the comment at 155).
- The suite: `make host-test`, then `make hero-test` (`suite-plan-host.txt`, `suite-plan-hero.txt`).
