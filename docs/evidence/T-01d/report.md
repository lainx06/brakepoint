## T-01d report: build-chain inputs (no caller-set make variable, no line-break path, programs tied to the image)

Card `docs/tasks/T-01d.md` (R273, R274; plan ruling R276, stop ruling R277). NEXT 22-24, one session, compaction:
none. Builder: Opus 5.5 (`claude-opus-5-5`); the card names effort xhigh, and the session's effort setting can't be
read from inside it (UNVERIFIED). Start commit bb0ef31. Not pushed.

| Step | Commit | Exit code | Result |
|---|---|---|---|
| Plan (NEXT 22) | c68fcc7 | suite 0 | plan.md, facts.txt (L1, L3, P1-P6 on bb0ef31), make-probe.txt (M1-M11 on make 4.3 and 4.4.1); host 1424 + tools, hero 56 |
| Red (NEXT 23) | 9033e19 | red 1, red_check 0 | 57 of 62 new tests red for their named reasons on clean clones of bb0ef31 and 9033e19, 5 controls pass; the red tree's suite failed exactly the 57 |
| Fixes | a69177d | suite 0 | Makefile, build_tools.py, src_stamp.py, docs/build-chain.md; host 1486 + tools 56/35/31/62/42/7, hero 56, 0 failed |
| Evidence, stop before A5 | 4aec7ba | suite 0 | green 62/62 on a clean clone of a69177d; A3, A4, A6; a5 scripts and their trial (9/9); A7 trial exit 1 (Q1) |
| Owner's A5 (R277) | (owner) | 0 | `a5=PASS` on the real SDP (make 4.4.1) |
| This report (NEXT 24) | this commit | suite 0 | A5 copied (`a5/`), the baseline proposal and B1-B4, their rehearsal, this file |

### Acceptance
- **A1 PASS** (red): `bash docs/evidence/T-01d/redgreen.sh red-bb0ef31 bb0ef31 tests/host/scratch_repo.py
  tests/host/test_t01d_units.py tests/host/test_t01d_build_inputs.py tests/host/test_t01d_makefile.py` then
  `python3 -I -B docs/evidence/T-01d/red_check.py build/t01d/red-bb0ef31/run.txt` -> 62 tests, 57 `RED-OK` (each
  failure block starts with its tag and holds its named reason), 5 `CONTROL-OK` (K4, K5, Mr, D1's and U's controls),
  `red_check: 0 wrong`, counts equal to unittest's 62 (`red-check-bb0ef31.txt`). The same on a clean clone of 9033e19
  (`red-check-9033e19.txt`), with the four test files' SHA-256 equal in both runs.
- **A2 PASS** (green): `redgreen.sh green-a69177d a69177d <the same four files>` -> 62 of 62 ok, exit 0, the same four
  files (`green-a69177d.txt`). Suites: `make host-test` and `make hero-test` exit 0 on the fix tree, the evidence tree
  and this report's tree (`suite-fix.txt`, `suite-ev.txt`, `suite-report.txt`).
- **A3 PASS**: `bash docs/evidence/T-01d/a3.sh a69177d` -> the M test prints the assignments without `override`:
  PROFILE (57), MUTANT (68), SECPOL_MODE (98), CTRL (530), NAME (531), RUN (625), RUN_DIR (626), the seven inputs;
  with `SEEDED := x` appended to a clone's Makefile it fails, "M: 8 names without override, not the seven inputs:
  SEEDED"; `A3 PASS` (`a3.txt`). Test Mx cross-checks the reader against GNU make's own database (66 variables).
- **A4 PASS**: `env <GIT_* removed> python3 -I -B host/freeze_check.py . T-01d` -> `checker_v7_changed_files=0`
  (`freeze-check.txt`).
- **A5 PASS** (owner, Ubuntu terminal app, the SDP loaded, 2026-11-25T00:54:56Z): `bash docs/evidence/T-01d/a5.sh
  a69177d` -> A5.1 make target at bb0ef31 exit 0; A5.2 make target at a69177d exit 0; A5.3 make image PROFILE=none exit
  0, manifest 14125 bytes; A5.4 the stamp's 24 program_sha256 lines equal to the 24 files built; A5.5 the same 24
  program names, `.text`, `.rodata` and `.data` EQUAL for 24 of 24 (whole files byte-identical: 24, not a condition);
  `a5=PASS` (`a5/a5.txt`). Copied into `a5/` with the home folder as ~ (no line held it; the three byte copies' SHA-256
  are the same before and after); `a5_check.py` on the copy prints the same lines (`a5/copy.txt`).
- **A6 PASS**: `bash docs/evidence/T-01d/a6_listing.sh c68fcc7 9033e19 a69177d 4aec7ba` -> PASS each, 4aec7ba with 30
  files (`a6-listing-report.txt`; the first three also in `a6-listing.txt`); control be94658 FAIL naming docs/checker-rules.md, host/a6_check.py, host/evidence.py
  (`a6-control.txt`). This report's commit: the lead's listing (it adds only files under docs/evidence/T-01d/).
- **A7 (the owner's, after this report: B4 below).** At baseline 6af950b the gate exits 1 on `host/src_stamp.py` alone
  (`a7-trial.txt`), which scope 4 must change (R277 Q1). The proposal and the steps are below; the rehearsal of B1-B4
  in a scratch clone ends B4 `baseline gate: PASS`, `exit=0` (`baseline-rehearsal.txt`).
- **A8**: this file.

### The owner's baseline steps (R277 Q1; T-01c's B1-B4 form, B3 one command per step as R271)
`host/src_stamp.py` is one of the 19 files the owner's baseline `6af950b` guards and the only one this card changed
(`proposal-diff.txt`: `git diff --name-only 6af950b HEAD -- <the 19>`). The proposal `proposed-baseline.json` (18 716
bytes, SHA-256 `e79f7a4d767b43da79e66a5ea393e8d9965f23e46dfcea731d126d97353e4226`) is `checker/check.py baseline` at
this card's code on the run, rows and `--guard` files of 6af950b's; its 55 cells, `rows_judged`, `run` and guarded keys
equal 6af950b's, and it differs in two lines: `host/src_stamp.py`'s hash (`6fe4766c…` -> `d79581a5…`, this card's
file) and `card` (`T-01c` -> `T-01d`, which check.py writes from `locks/card`, as T-01c's accepted proposal did, R271:
"2 lines changed (the card and src_stamp.py's hash)"). R277 named only the hash; the card line is stated here for the
lead. No checker file changed, so no new checker tag. In the Ubuntu terminal app (R43), from the repository root, a
clean tree, one command each:

- **B1** the gate of the current baseline (expected: two `GATE FAIL` lines, both only `host/src_stamp.py`, `exit=1`):
  ```
  B=6af950bed8f6586dfcaf6abcdf6383069aeb43d7; D=$(mktemp -d); git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"; python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"
  ```
- **B2** the proposal, regenerated and compared (expected: `SAME`):
  ```
  python3 -I checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py --guard target/include/lab_judge.h --guard host/freeze_check.py | diff - docs/evidence/T-01d/proposed-baseline.json && echo SAME
  ```
- **B3a** the proposal into place:
  ```
  cp docs/evidence/T-01d/proposed-baseline.json tests/baseline/verdicts.json
  ```
- **B3b** staged by path:
  ```
  git add tests/baseline/verdicts.json
  ```
- **B3c** the owner's commit (the lead may add a ruling number to the message):
  ```
  git commit -m "owner: T-01d verdict baseline"
  ```
- **B4** its gate, with every earlier verdict record (A7 is this step):
  ```
  B=$(git rev-parse HEAD); D=$(mktemp -d); git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"; python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" --previous 52c59b5:tests/baseline/verdicts.json --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json --previous 4552fdc:tests/baseline/verdicts.json --previous 61385e5:tests/baseline/verdicts.json --previous 2dbbe4a:tests/baseline/verdicts.json --previous 60132b2:tests/baseline/verdicts.json --previous dac28f4:tests/baseline/verdicts.json --previous d416d11:tests/baseline/verdicts.json --previous 6af950bed8f6586dfcaf6abcdf6383069aeb43d7:tests/baseline/verdicts.json --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-reference-20261117T045233Z/matrix.json --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T045803Z/matrix.json --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-plain-20261117T050323Z/matrix.json --previous 7b2170e:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-reference-20261117T223046Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T223608Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-plain-20261117T224144Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json --previous 5bd9abd:docs/evidence/T-04b/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json --previous fd430c2:docs/evidence/T-04b/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/lab-20261114T043339Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-reference-20261117T223046Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json --previous a62120b:docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json --previous 61384c1:docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/matrix.json --previous 61384c1:docs/evidence/T-04d/scope2/verdicts/matrix-reference-20261119T175128Z/matrix.json --previous 61384c1:docs/evidence/T-04d/scope2/verdicts/matrix-logblock-20261119T175705Z/matrix.json --previous dc4e33a:docs/evidence/T-04d/verdicts/lab-20261119T173829Z/matrix.json --previous dc4e33a:docs/evidence/T-04d/verdicts/matrix-reference-20261119T175128Z/matrix.json --previous dc4e33a:docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z/matrix.json; echo "exit=$?"; rm -rf -- "${D:?}"
  ```

B4's records are the 34 of T-01c's B4 and T-01c's baseline 6af950b. Expected: one `previous ...: <n> of <n> cells
equal` line per record, information lines only, no `GATE FAIL`, `baseline gate: PASS (...)`, `exit=0`.

The rehearsal (`bash docs/evidence/T-01d/baseline_rehearsal.sh`; it reads the six lines above from this file before it
changes folder and runs them in a clone of HEAD plus the proposal as a scratch commit): see `baseline-rehearsal.txt`
and section "Rehearsal" below. The steps were not run by the builder in this repository; only the owner writes
`tests/baseline/`.

### What the card changed (a69177d; docs/build-chain.md states it for readers)
- **Scope 1:** every Makefile assignment is an `override` except the seven inputs (Q1 added SECPOL_MODE); the command
  line's names are read before any assignment, and an input or QNX path holding make text is emptied unexpanded;
  `host/build_tools.py make-caller` is the first command of target, image, matrix-ctl, deploy and every run recipe and
  refuses a non-input command-line variable (A1, B1, C1, D2's BIN, F1, L1), make text, an input outside its list, a QNX
  path with other characters, make's own MAKE/MAKE_COMMAND/MAKE_VERSION set from outside. L3: `QEMU_RUNNER`.
- **Scope 2:** `bash -p` in every recipe and the one `$(shell)` (read by `/usr/bin/env` with `/usr/bin:/bin`), an
  `unexport` of BASH_ENV, ENV, SHELLOPTS, BASHOPTS, CDPATH, GLOBIGNORE and every BASH_FUNC_*; make-caller refuses
  MAKEFILES, any makefile besides the repository's, the flags -e -i -n -q -t -p and --eval and any unknown one, and
  LD_PRELOAD, LD_AUDIT, LD_LIBRARY_PATH (R276 condition 2; qnxsdp-env.sh sets none).
- **Scope 3:** plain group names that are real folders, every `.c` inside the tree (a mutant patch's link is refused),
  plain unique program names.
- **Scope 4:** src_stamp.py tree, staged and tracked (Q8) refuse a path with a control character or non-UTF-8 bytes
  (Q9), named as JSON; one count line per gate; the manifest checked as `.new` and moved into place only on a pass.
- **Scope 5:** every PT_LOAD and the PT_INTERP inside the file, `p_filesz <= p_memsz`, no wrap.
- **Scope 6:** `program_sha256 <hash> <name>` from elf-check; make image checks `$(BIN)` before staging, `stage/bin`
  after the copy, and the manifest's hash lines; the matrix image its four programs.
- **Scope 8:** `docs/build-chain.md`.

### Builder findings P1-P6 (for R273's table; R276 Q4: fixed in this card, each with its test)
| ID | Builder | Effect on bb0ef31 (facts.txt) | Fix | Test |
|---|---|---|---|---|
| P1 | `make target -o git-guard -o require-qnx` skips the prerequisites' checks (`-o`/`-W` are not in MAKEFLAGS) | GIT_DIR set: exit 0, stamp written | the checks run inside the build recipes | P1 |
| P2 | `--eval` text runs at parse time and can add a prerequisite whose recipe runs inside the build | exit 0, the added recipe ran | make-caller refuses `--eval` | P2 |
| P3 | `make -n` / `make -i` on a run target still runs the runner (recipes holding `$(MAKE)`) | the runner ran with no build / after a refused build | make-caller first in the run recipes, refusing -n -i -q -t | P3 |
| P4 | inputs and QNX paths pasted into recipe text before or inside their checks (shell text), or expanded as make text | `PROFILE`, `MUTANT`, `RUN` (and RUN_DIR, SECPOL_MODE, QNX_TARGET in the test) ran a marker | the `$(value)` guard; make-caller checks before any paste; RUN/RUN_DIR read as quoted variables | P4 |
| P5 | `MAKE` from the environment replaces `$(MAKE)` without `-e` | `make deploy` ran the fake make twice, nothing built | make-caller refuses make's own variables not set by make | P5 |
| P6 | exported bash functions, SHELLOPTS with a PS4 command, CDPATH in recipes and in the SDP's bash mkqnximage | grep went to the function, ifs.bin from a function, PS4 ran 73 times | `bash -p` and the unexport list | P6a-P6c |

### Changed expectations (R277: accepted with the reasons written in the tests)
T-01c **T10** (refused now, still neither tool ran); **test_l2_patch** (`override ` before the patch's two assignment
lines); **test_mutants** (its MUTANTS reader allows `override `; the message it checks is unchanged: make-caller words
PROFILE's and MUTANT's refusals as the recipes do); **test_git_guard** `src_blob_files` 7 -> 11 (Q3's placeholders).

### Tests
Every builder commit's suite was run before it, read, then the commit made in a separate step. Plan c68fcc7: host 1424
+ tools 56/35/31/62/42/7, hero 56, 0 failed. Red 9033e19 (in a clone holding its tree): host 1486 run, 84 failure
blocks, the failing tests exactly the 57 red ones; tools run directly, all pass; hero 56. Fixes a69177d (in a clone
holding its tree): host 1486 + tools, hero 56, 0 failed. Evidence 4aec7ba (in a clone holding its tree less its suite
records): the same. This report: `suite-report.txt`. P01c-W1 not seen in any of them.

### Tool versions and exact command lines
- The owner's A5 (`a5/a5.txt`): Linux 6.18.58.1-microsoft-standard-WSL2 x86_64; make on PATH the SDP's GNU Make 4.4.1
  (`make_source=sdp com.qnx.qnx800.host.linux.x86_64.build.thirdparty 0.0.1.00282T202404151301L`); bash 5.2.21; Python
  3.12.3; SDP base package 8.0.0.00141T202311271501L; gcc package 8.0.500, `x86_64-pc-nto-qnx8.0.0-gcc
  (QNX8.0.0-rfe1c11236e8a392fdc575fe111bbc8aa4f10d82b-500) 12.2.0`; qcc `com.qnx.qnx800.host.linux.x86_64.qcc
  8.0.0.00121T202510081309L`; git 2.43.0 (pinned); `MAKEFLAGS=-I~/qnx800/target/qnx/usr/include`; no loader variable
  set. Command lines: `make -C build/t01d/a5/start target`, `make -C build/t01d/a5/green target`, `make -C
  build/t01d/a5/green image PROFILE=none`. No QEMU ran in this card.
- The builder's sandbox: GNU Make 4.3 (`/usr/bin/make`), and the SDP's 4.4.1 for make-probe.txt and the A5 trial; bash
  5.2.21; Python 3.12.3; git 2.43.0; QNX_HOST unset (the scratch tests use the fake SDP).

### Hashes (SHA-256)
- Code at a69177d (= HEAD): Makefile `d16cea62428ff824b601b58d7892bbda42fb203ed9b6b0f3244d9d83d28e2d0e`,
  host/build_tools.py `1228e27a80121a13fff2ec31eeffa754c9ed964959ed3ca597ee20ec755f36c0`, host/src_stamp.py
  `d79581a552c5497fe83c733c2456fba04d8d0f775d2f855dfce07d3d0cf10592`, docs/build-chain.md (as amended at 4aec7ba)
  `49d89bec180e65cb1674cbd14fe72134f77d317ebc6c2a2bee11b154fe58d109`.
- The owner's 24 programs: `a5/green-bin.sha256` (its own SHA-256 `761445d17bceba53dac4d1e0e64c9b2e13e802f3d1e7743a1f2a4bfe8e4896ff`),
  each equal to its stamp line and byte-identical to the bb0ef31 build's (`a5/start-bin.sha256`); the stamp, the
  manifest and the start stamp as copied: `a5/copy.txt`. Tools: `make_sha256`, `git_sha256`, `qcc_sha256` in
  `a5/green-stamp.txt`.
- Scripts: a5.sh `707e2067…`, a5_check.py `631383a2…`, a2_sections.sh `9f838080…` (in `a5/a5.txt`); the four test
  files in `red-bb0ef31.txt` (the same in every red and green run); the proposal `e79f7a4d…`.

### Commit
c68fcc7 (plan), 9033e19 (red), a69177d (fixes), 4aec7ba (evidence, stop), and this report's commit. Not pushed.

### Model / effort, escalation
Opus 5.5 throughout (effort setting UNVERIFIED from inside the session); no escalation, no compaction.

### Assumptions every verdict depends on
- The fake SDP (tests/host/scratch_repo.py) stands for the SDP's layout and descriptors; the real tools ran only in the
  owner's A5.
- GNU make 4.3 and 4.4.1 behave as measured (make-probe.txt; the 4.4.1 MAKEFLAGS `-f` fact from the A5 trial); bash
  5.2.21's privileged mode as measured (M8).
- A PASS of a check means none of its refusal conditions was met in that run; it shows nothing about inputs not tried.

### Stated limits (docs/build-chain.md)
Kept: a stamp or manifest written by hand, outside `make`; T-01c's (a planted make, other git callers, PATH lookups
outside the build recipes, QNX_HOST itself, mkqnximage's own folder, the tools' behaviour). Added: code that runs before
the Makefile (a MAKEFILES file, `--eval` text, a `-f` file read first, a planted make, a library the loader puts into
make) could undo the checks, and the build refuses the plain forms; GNU make 4.4 reads a MAKEFLAGS `-f` file from the
environment instead of the Makefile (Q2: our recipes then never run); an input given in the environment still takes
effect and is checked; `-o`/`-W` on targets that are not builds; the readers' first-occurrence rule (T-12).

### UNVERIFIED (not run or not checked)
- `make matrix-judge` and `make qemu` under `-p` (R277: carried to the first card that runs either).
- B1-B4 and A7 on the owner's side (rehearsed only).
- The session's effort setting.

### Deviations from the plan, and open questions
- The proposal differs from 6af950b's in `card` as well as the hash (above; R277 named the hash only).
- make-caller's PROFILE and MUTANT messages use the recipes' words ("... must be one of: <the Makefile's list>"), so
  test_mutants' expectation stays; the plan had other words.
- CARD's `$(shell)` is `/usr/bin/env -u BASH_ENV -u ENV PATH=/usr/bin:/bin cat ...` (stricter than the plan's form,
  after T16).
- test_mutants changed (not in the plan's list; found by the first suite run).
- Open: B3c's commit message has no ruling number (the lead may give one).

### Mistakes this round
- The plan did not see that `host/src_stamp.py` is guarded by the owner's baseline, so A7 at 6af950b could not pass
  (found with the fix, by the A7 trial; R277 Q1).
- My first fix ran `env` by name at parse time, where the caller's PATH applies; T-01c's T16 caught it in the first
  suite run.
- The first red run gave D2m the wrong reason (the matrix image stopped at a missing tracelogger) and put unittest's
  text before the tags; both were fixed before the red commit and the red runs repeated.
- `red_check.py`'s first parse missed Python 3.12's form for tests with subTests (3 tests "did not run").
- `a3.sh`'s first form used `python3 -I -m unittest <module>`, which can't import (a known pitfall); fixed before use.
- The A5 trial's first form expected the SDP's make to refuse a MAKEFLAGS `-f` file; it reads it instead (3.2 of
  stop-a5.md); the case was corrected.
- `redgreen.sh` scrubbed the checkout's path but not its `~` form: 17 lines of the committed `red-bb0ef31-run.txt`.

### Lessons for CLAUDE.md (owner applies)
- A make variable given on the command line is make text: it runs when first expanded. Fix every assignment with
  `override` and read an input with `$(value NAME)` before using it; a variable's origin is readable only before the
  Makefile's own assignment (T-01d M1, M7).
- A check in a prerequisite can be skipped with `make -o NAME` or `-W NAME`, and neither shows in MAKEFLAGS: a check
  that must hold runs inside the recipe (T-01d P1).
- A parse-time `$(shell ...)` has the caller's PATH even when the recipes have a fixed one: name its programs by full
  path (T-01d, T-01c T16).
- Try a make behaviour on both makes, the system's 4.3 and the SDP's 4.4.1, before relying on it: 4.4.1 reads a
  MAKEFLAGS `-f` file from the environment instead of the Makefile (T-01d A5 trial).
- Before planning a change to a file, check whether the owner's baseline guards it; if it does, the plan includes the
  owner's baseline steps (T-01d A7).
- With Python 3.12, `unittest -v` prints a test with subTests as a bare line and the subTests under it, and an assert's
  message follows unittest's own text unless `longMessage = False`: parsers read both, and tests set it so the tag
  comes first (T-01d).

### Rehearsal
`bash docs/evidence/T-01d/baseline_rehearsal.sh` (exit 0), in a throwaway clone of 6de1728 plus the proposal as a
scratch commit; record `baseline-rehearsal/rehearsal.txt`, the lines it ran `baseline-rehearsal/B1.cmd`-`B4.cmd` (each
equal to its line above: `diff` of each, run after this section was written, the rest of this file unchanged):
- B1: `GATE FAIL: guarded file host/src_stamp.py changed or is gone in HEAD's snapshot (baseline 6fe4766ca63e, now
  d79581a552c5)`, the same line for `the working copy`, `baseline gate: FAIL (2 finding(s); ...)`, `exit=1`: the
  expected finding; any other `GATE FAIL` line stops the steps.
- B2: `SAME`.
- B3a-B3c: the commit `owner: T-01d verdict baseline`, `1 file changed, 2 insertions(+), 2 deletions(-)`.
- B4: one `previous <record>: <n> of <n> cells equal` line for each of the 35 records (32, 8, ten of 55, 55 for
  6af950b, twenty-one of 25, 10), information lines only (guarded files changed since a record, rule K5 new since the
  first), no `GATE FAIL`, `baseline gate: PASS (every row equal, every guarded file unchanged before and after the
  checker ran)`, `exit=0`.
The clone's `git status --porcelain` printed no line after B4.

### The owner's first step
B1 above, in the Ubuntu terminal app, a clean tree, after the lead's triage of this report.
