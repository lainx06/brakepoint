# t01c-r1 triage (R273, R274, 2026-11-24; lead, on 5169b6a)
Destination: `docs/evidence/T-01c/triage-t01c-r1.md`. Raw output: `docs/evidence/reviews/raw/t01c-r1/` (5169b6a).

## R273 The round and its findings
- Reviewed commit `dd03d22` (`commands.txt`), the T-01c close; prompt `_lead/t01c-r1-codex-prompt.md` (the lead's
  draft). Codex 0.169.0, model recorded as `gpt-6-sol`, memories off, the real repository outside Codex's trusted
  folders. Scrub: no home-folder path in the raw files. All of Codex's probes ran in scratch repositories with the fake
  SDP (`tests/host/scratch_repo.py`); no QEMU and no real QNX tool ran.
- How the lead checked: the mirror is not a git repository, so Codex's probe driver (`.breaker/probes.py`, not
  committed) was not re-run. Each finding was checked against the code at 5169b6a, and the GNU make and grep mechanisms
  behind A1, B1, B2, C1, F1 and F2 were run in a ten-line scratch Makefile (GNU Make 4.3, bash) in the lead's VM.
- No committed result is affected: no file or folder name at 5169b6a holds a newline or carriage return, and none of
  the 134 committed `deploy-manifest.txt` files has a repeated `key=` line or a repeated program hash line (listing
  made for this triage).

| ID | Codex | Lead | Level | Where |
|---|---|---|---|---|
| A1 `GIT_PIN=` / `STAMP_PY=` on the command line replace the pinned git; the stamp says another commit | CONFIRMED | **Accepted** | high | T-01d |
| B1 `GROUPS=` compiles a `.c` outside `target/`; the stamp does not name it | CONFIRMED | **Accepted** | high | T-01d |
| B2 a committed file name holding a newline forges `src_blob_mismatches=0` | CONFIRMED | **Accepted** | high | T-01d (writer), T-12 (reader) |
| C1 `BUILD_PY=/usr/bin/true` turns off the SDP descriptor and ELF checks | CONFIRMED | **Accepted** | high | T-01d |
| D1 a `PT_LOAD` larger than the file passes `elf-check` | CONFIRMED | **Accepted** | low | T-01d |
| D2 a program swapped after `make target`, or `BIN=`, is staged under the old `elf_check ... ok` | CONFIRMED | **Accepted** | medium | T-01d |
| E1 a newline file name puts a false hash line first; `a6_check.manifest_sha()` reads it | CONFIRMED | **Accepted** | medium | T-01d (writer), T-12 (reader) |
| F1 `SHELL=` on the command line runs the caller's shell | CONFIRMED | **Accepted** | medium | T-01d |
| F2 `BASH_ENV=` runs the caller's file inside every recipe | CONFIRMED | **Accepted** | medium | T-01d |
| L1 (lead) every other plain `:=` variable the build uses can be replaced the same way | lead | **Accepted** | high | T-01d |
| L2 (lead) a `MAKEFILES=` file is read before the Makefile and can run code at parse time | lead | **Accepted** | low | T-01d |
| L3 (lead) `RUN` names both the QEMU runner command and a run id; `make lab RUN=<cmd>` replaces the runner | lead | **Accepted** | low | T-01d |

- **One cause for A1, B1, C1, D2's `BIN`, F1 and L1.** GNU make lets a command-line assignment (and, with `-e` or
  `MAKEFLAGS=-e`, an environment variable) replace any variable not set with `override`. In the Makefile at 5169b6a,
  `SHELL` (17), `BIN` (25), `GROUPS` (59, 100), `STAMP_PY` (117), `GIT_PIN` (123) and `BUILD_PY` (124) are plain `:=`.
  The lead's scratch Makefile reproduced each form: `make t SHELL=<alt>` ran the other shell, `GROUPS='hello ../rogue'`
  and `BUILD_PY=/usr/bin/true` on the command line replaced the values, and `G=b MAKEFLAGS=-e make` gave `origin
  environment override`. (Typing `GROUPS=... make` in bash changes nothing, because bash's own `GROUPS` array ignores
  the assignment; Codex's driver set it from Python, which works.) T-01c's comment at Makefile 118-121 says "A
  command-line GIT= cannot replace it": true of `GIT`, but `GIT_PIN` chooses the binary `GIT` runs.
- **L1 (lead):** the same holds for every other plain `:=` the build and image recipes use: `.SHELLFLAGS`, `QCCFLAGS`,
  `PATHMAP`, `BUILD`, `STAMP`, `IMAGE_DIR`, `STAGE`, `MANIFEST`, `LOCKS`, `FIXTURES`, `MKQNXIMAGE_ARGS`, the `*_RECORD`
  strings, `STAMP_ENV`, `STAMP_GIT_NAMES`, `PROFILES` and the mutant lists. One worked case, from the code and not run:
  `make target QCCFLAGS='... -include <file>'` compiles code that no file under `target/` holds, and the manifest's
  `qcc_flags=` line is written by `make image` (Makefile 378), so a plain `make image` afterwards records the default
  flags. Fixing only Codex's six names would leave these, so T-01d fixes the class: every variable is `override` except
  a short list of named inputs, and a test reads the Makefile and fails on any other.
- **B2 and E1 (one writer fault, two readers).** `src_stamp.py cmd_tree` (242-266) writes each path as it is, and git
  allows a newline in a committed file name, so such a name writes extra lines of its own choosing. The Makefile's gate
  (`grep -qx 'src_blob_mismatches=0'`, 210) accepts any whole line that matches; the lead checked that `grep -qx` passes
  on a file whose path line ends in `src_blob_mismatches=0`. Two frozen readers then take the first occurrence:
  `host/evidence.py kv()` (254-261, "first occurrence wins") and `host/a6_check.py manifest_sha()` (982-984). Both are
  CHECKER_PATHS, so the writer is fixed in T-01d (refuse a control character in any stamped path; exactly one count
  line) and the readers in T-12 (refuse a repeated key or hash line). Until T-12, T-01d's writer check is what stops it.
  B2 needs a crafted name committed at HEAD and an assume-unchanged edit; the name is visible in the tree, but the
  stamp said 0.
- **C1:** `make target` and `make image` call `$(BUILD_PY)` for `sdp-tool` and `elf-check`; with `/usr/bin/true` both
  print nothing and exit 0, and the recipes test only the exit status. Codex's control (no override) refused the
  unlisted qcc, so the checks themselves work.
- **D1 (low):** `elf_problem()` (`host/build_tools.py` 150-189) bounds-checks the program header table and the
  `PT_INTERP` string but not a `PT_LOAD`'s file range, and does not compare `p_filesz` with `p_memsz`. It needs a
  compiler that writes such a file, and qcc is already checked against the SDP descriptor, so the level is low.
- **D2 (medium):** `make image` checks only that `$(STAMP)` names HEAD (264-265), then `cp -p $(BIN)/* $(STAGE)/bin/`
  (279) and copies the stamp's `elf_check` lines. Nothing ties the staged programs to the ones `make target` checked.
- **F1 and F2 (medium):** F1 is the `override` fix. F2: bash reads `BASH_ENV` in every non-interactive shell, so a
  caller's file runs inside each recipe after PATH is set to `/usr/bin:/bin`, and inside parse-time `$(shell ...)`
  calls. Both let caller code run in the middle of a checked build.
- **L2 (lead, low):** with `MAKEFILES=<file>` in the environment, make reads that file first. The lead's scratch run
  printed the file's `$(info ...)` before the Makefile ran; a later `override` in the Makefile still won, so its main
  effect is parse-time code, the same class as F2. T-01d refuses a non-empty `MAKEFILES`, and its plan says how
  `--eval` is handled.
- **L3 (lead, low; code reading, not run):** Makefile 105 sets `RUN := host/qemu-run.sh ...`, the command that
  `boot-test`, `features`, `sim`, `lab`, `matrix` and `trace` run (408-503); 522 sets `RUN ?=` for `ktrace-decode` and
  `matrix-judge`, where `RUN=` is a run id. So `make lab RUN=<command>` runs another program in the runner's place, and
  the run's `CRASHLAB_MAKE_CMD` still says `make lab`. A program the caller chooses could write any run folder (the
  stated limit below), but the record would name the wrong command. T-01d gives the runner command its own `override`
  name, so `RUN=` means only a run id.
- **Tried without a finding (Codex, not re-run by the lead):** failing `git` and `qcc` planted first on PATH (neither
  ran); an assume-unchanged edit without the newline name (refused); `GIT_CONFIG_COUNT` with `core.fsmonitor`
  (refused); `MAKEFLAGS=-f <other.mk>` (the repository Makefile was used).
- **Stated limit, unchanged:** a caller who writes a stamp or manifest by hand, rather than through `make`, is outside
  every build check; the run checks and the replay are what catch that.

## R274 Follow-up card T-01d (approved by the owner, 2026-11-24)
All twelve findings go to one lab card, **T-01d** (`docs/tasks/T-01d.md`, draft `_lead/T-01d.md`): Makefile,
`host/src_stamp.py`, `host/build_tools.py` and tests; no CHECKER_PATHS file. Proposed order: T-04g (now running),
T-01d, T-04f, so the README's build steps in T-04f describe the final build chain. The reader-side halves of B2 and E1
(refuse a repeated `key=` line in a manifest, and a repeated hash line for one program) are added to T-12's list.
The owner approved the card and the order (2026-11-24: "Approve, after T-04g") and a Codex round `t01d-r1` on
T-01d's close (2026-11-24: "Yes, run t01d-r1").
Next ruling number: R275.
