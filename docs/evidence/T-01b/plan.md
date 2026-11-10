# T-01b plan (builder, Opus 5.5 / xhigh)

Status: approved by the lead 2026-11-10 (review of `74f910d`) with ruling R28 below. Commits 1-7 of §4 were done in
the sandbox; the lead reviewed the package (`2ad70ac`) and gave ruling R29 and the Go for §4 steps 8-11.

## Rulings received
Recorded verbatim as relayed by the owner.

R28 (lead, 2026-11-10):
Q1 No test-only QEMU skip variable; the tests pin the fake in their scratch lock (stricter than the card).
Q2 safe.directory accepted as git's literal key name; never in user-facing text.
Q3 F5: T-02 corrects the contract text (seq is 0 when a command is rejected before its payload is read). T-01b does not check seq.
Q4 Keep all recommended extras (tool provenance check, #!/bin/bash, a6 output to build/, A5 content item, one-DONE rule). The provenance refusal message must name the tool and the reason (owned or writable by the invoking user).
Q5 Locks stay in docs/evidence/T-01/ for this card; T-02 moves them to a card-independent folder.
Section 8 (unpinned Makefile tool lookups) is accepted as out of scope; it goes on the Gate A list.
If an escalation to Fable meets a refusal, stay on Opus xhigh and report it; never reword to get around it.

Go: commits 1-7 per plan §4 (sandbox only, make host-test passing before each, files staged by explicit path). Stop after commit 7 (the review package) and give me its hash. No unsandboxed run until the lead reviews review-r1-r26.diff and motor_test-T06-T08.patch.

R29 (lead, 2026-11-10): QEMU's absolute system path (/usr/bin/qemu-system-x86_64) in commands.txt is accepted in committed evidence: it is the exact path that was hashed, not a home path or user name. $HOME scrubbing stays. The core.worktree correction, --locks, the evidence.py dependency of serial_dump.py and the two changed test expectations are accepted as reported. The SDP make on PATH joins the unpinned-tool item on the Gate A list.

Go: plan §4 steps 8-11.
- Red at 2ad70ac: make target-test MUTANT=m6, then MUTANT=m7 (expected to survive; report the result as it is).
- git apply the reviewed T06/T08 patch, committed alone, with the check that the committed change equals the patch.
- Green and regression: MUTANT=m1 ... m7, then target-test, features, secpol, trace, boot-test.
- a6_check, features_table and evidence.py check-run on the new runs; mutation.md, redgreen.md, report.md; A5 of the card (git diff 3007b6d -- target/motor/sim_motor.c docs/device-contract.md empty).
If any run doesn't give the expected result, report it as it is and stop; nothing is tuned. Stop after step 11 and report with the commit hash and the owner's card-close commands.

## Plan as posted (74f910d)
Base `3007b6d`. HEAD `900bfe6` adds only
`docs/evidence/T-01/breaker/BREAKER-T01.md` and `docs/tasks/T-01b.md` (`git diff --stat 3007b6d 900bfe6`), so the
host and target code at HEAD is the code at `3007b6d`. Baseline: `make host-test` → `host-test: PASS (117 tests, 0 skipped)`.

## 0. Facts found while planning that shape the design
| # | Fact | Command | Consequence |
|---|---|---|---|
| F1 | This session's environment injects git config. `GIT_CONFIG_COUNT=2` with keys `safe.directory` ×2; `GIT_CONFIG_PARAMETERS` with keys `http.proxyAuthMethod` and `credential.<local proxy URL>.helper`. `GIT_SSH_COMMAND`, `GIT_ASKPASS` and `GIT_EDITOR` are also set. Only names were read; no value was read or printed. | `env \| grep -E '^GIT_' \| sed 's/=.*/=<set>/'`; key names via `shlex.split` of `GIT_CONFIG_PARAMETERS` and `GIT_CONFIG_KEY_<n>` | A blanket refusal of config injection would block every `make target` from this harness. The guard allows only keys whose section matters just for ownership checks and network access, and refuses every other injected key (scope 1). |
| F2 | `host/a6_check.py` calls no git at `3007b6d`. It reads the stamp from the copied manifest. Only the Makefile and `host/a5-check.sh` call git. | `grep -n '\bgit\b' Makefile host/* tests/host/*.py target/image/*` | a6 stays git-free. It checks the stamp's new blob counts instead (scope 2). |
| F3 | Inside the sandbox, root's files show as uid 65534 (the system QEMU binary, for one). | `ls -ln "$(readlink -f "$(command -v qemu-system-x86_64)")"` | Any ownership rule has to be "not owned by, and not writable by, the invoking user", not "uid 0". Otherwise it can't be tested in the sandbox. |
| F4 | `qemu-system-x86_64` resolves to the system package's binary, sha256 `8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854`, version line `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)`. The same hash is recorded in all 16 T-01 `env.txt` files. | `sha256sum "$(command -v qemu-system-x86_64)"`; `qemu-system-x86_64 --version \| head -1`; `grep -h 'qemu-system-x86_64: ' docs/evidence/T-01/runs/*/env.txt \| sort \| uniq -c` → `16 ... 8a35ccba…0854` | These are the scope-4 lock values. |
| F5 | Contract and motor disagree. `docs/device-contract.md:130` says a REJECT event's `seq` is "the command's". `sim_motor.c` records `seq` 0 for EXPIRED and SIZE rejections, because it rejects them before reading the payload. Line 47 ("one REJECT event" per rejection) does match the motor. | `sed -n 124,134p docs/device-contract.md`; `grep -n 'reject(' target/motor/sim_motor.c` | The card forbids changing either file. T08's new checks assert the event type and reason, not `seq`. Open question Q3. |
| F6 | A T-01 run took about one minute including its build (consecutive mutant run ids are 1 min apart). | run ids in `docs/evidence/T-01/runs/` | The 14 unsandboxed runs (§5) take about 30 min in total. |

## 1. Shared pieces
- `host/src_stamp.py` (new, evidence chain): the git-environment guard and the git blob hashes (scope 1).
- `host/evidence.py` (new, evidence chain): a single marker parser (scope 3) and a single set of run cross-checks
  (scopes 1, 2, 4, 5). Both `a6_check.py` and `features_table.py` use them, so the two checkers can't drift apart.
  Both run as `python3 -I`, which leaves the script's own folder off `sys.path`, so each script inserts its own
  folder explicitly (`os.path.dirname(os.path.realpath(__file__))`). The cwd is never added.
- Evidence location: new runs go to `docs/evidence/T-01b/runs/` (CLAUDE.md: evidence goes in docs/evidence/<card>/).
  The Makefile sets `RUNS_DIR := docs/evidence/T-01b/runs` and passes it as `qemu-run.sh --runs-dir`. The locks stay
  where they are: `docs/evidence/T-01/accel` and the new `docs/evidence/T-01/host-tools.lock` (the card's example
  path). No T-01 evidence file is edited.

## 2. Scope items

### Scope 1, E-02: git environment
Files: `host/src_stamp.py` (new), `Makefile` (`target`, `image`, new `git-guard`), `host/a5-check.sh`,
`tests/host/test_git_guard.py` (new).

**Guard rule** (`src_stamp.py check-env ROOT`). It exits 1 with a message that names each variable or key and never a
value. It refuses when:
- any of these is set, even to the empty string: the card's `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`,
  `GIT_OBJECT_DIRECTORY`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_COMMON_DIR` and `GIT_NAMESPACE`, plus (stricter)
  `GIT_CONFIG`, `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_SYSTEM` (config-file redirection);
- (stricter) `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_<n>` or `GIT_CONFIG_PARAMETERS` inject any key outside
  `safe.directory`, `http.*` and `credential.*` (F1: these only affect ownership checks and network access, and this
  card's git calls are all local), or are malformed (the count is not an integer, or a key is missing). Reason:
  injected `core.worktree` or `core.fsmonitor` can redirect `git status` or make it report nothing, just as
  `GIT_WORK_TREE` does. A test first shows whether an injected `core.worktree` really redirects `git status` in a
  scratch repo, and the result is recorded either way;
- `git -C ROOT rev-parse --show-toplevel` is not ROOT (compared as physical paths).

After the guard, every git call in the Makefile and in `a5-check.sh` becomes `git -C <root>`. In the Makefile that is
`GIT := git -C "$(CURDIR)"`, and `git-guard` is a prerequisite of `target` and `image`. `a5-check.sh` takes `root`
from its own location, runs the guard and exits 1 if the guard refuses.

**Content rule** (does not depend on `git status`). blob(file) = SHA-1 of `"blob <size>\0" + bytes`, computed in Python
rather than by git. `src_stamp.py tree ROOT target/ [--dir DIR]` compares every file on disk under `target/` (or under
DIR, a copy of it) with `git -C ROOT ls-tree -r -z HEAD -- target/`. Each of these counts as one mismatch: a
different blob, a file that is not in HEAD (ignored files included), a HEAD file missing on disk, or a symlink. This
covers more than "every source file actually compiled": the compiler only sees `target/` (sources plus
`-I target/include`).
- `make target` runs `tree` before compiling and again afterwards. It refuses if the two lists differ ("target/
  changed during the build").
- For `MUTANT=mN`, the check runs on the copy in `build/mutants/mN/target` before the patch is applied, and must find
  0 mismatches or the build is refused. The patch file's blob must equal HEAD's (the patch is committed unmodified).
  The stamp records which files the patch changed. The mutant still compiles from that copy.
- The stamp (copied into the manifest by `make image`, as under R20) gains `src_blob_files=N`,
  `src_blob_mismatches=M`, `mutant_patch_blob=<sha1>|none`, and one `src_blob <sha1> <path> <ok|DIFF|EXTRA|MISSING|SYMLINK>`
  line per file. Those lines have no `=`, so the existing key=value readers ignore them.
- `make image` runs `src_stamp.py staged ROOT stage/autorun.sh=target/image/autorun.sh
  local/snippets/post_start.custom=target/image/post_start.custom [stage/policy.txt=target/secpol/policy.txt]`.
  It hashes the staged copies against HEAD's blobs and writes `stage_blob …` lines plus `stage_blob_mismatches=M` into
  the manifest.
- Building from a dirty tree is still allowed and recorded, as at T-01. The evidence checkers refuse such builds
  (scope 2): `git_modified_tracked_files`, `src_blob_mismatches` and `stage_blob_mismatches` must all be 0, and
  `src_blob_files` must be at least 1.

**Red on 3007b6d.** In a scratch clone `build/redgreen/old` I use a fake `qcc` that copies its source to the output (as
Codex did), a no-op `mkqnximage`, and fake `QNX_HOST`/`QNX_TARGET`.
- (a) Codex's `GIT_WORK_TREE` attack with a dirty `hello.c`: the stamp says `git_modified_tracked_files=0` and the
  sentinel is in the artifact.
- (b) Codex's A5 attack: `A5 PASS` while the real tree is dirty.
- (c) My addition, aimed at the content rule: `git update-index --assume-unchanged target/hello/hello.c` plus an edit.
  `git status` is empty and the stamp says 0 modified.

**Green.** A scratch clone of the new commit, same steps. (a) and (b) exit 1 with "refusing: GIT_WORK_TREE is set".
(c) gives `src_blob_mismatches=1` with `target/hello/hello.c DIFF`.

**New tests** (`test_git_guard.py`: a scratch git repo with a minimal Makefile, host/ and target/, plus a fake qcc and
a fake mkqnximage):
- one subtest per refused variable;
- an injected `core.worktree` is refused, and the allowed keys pass;
- Codex's `GIT_WORK_TREE` case is refused by `make target` and by `a5-check.sh`;
- a clean tree gives 0 mismatches;
- an assume-unchanged edit gives 1 mismatch while `git status --porcelain` is empty (both asserted);
- an extra ignored `.c` file in `target/` gives 1 mismatch, and so does a symlink;
- a source changed by the fake compiler in the middle of the build is refused;
- a mutant build on a dirty `target/` is refused;
- a staged `autorun.sh` that differs from HEAD gives `stage_blob_mismatches=1`;
- a subdirectory given as the root is refused.

### Scope 2, E-03: A6 cross-checks
Files: `host/evidence.py` (new), `host/a6_check.py`, `host/features_table.py`, `tests/host/test_a6_check.py`,
`tests/host/test_features_table.py`.

**Rule** (`evidence.run_problems(run_dir, locks)`). Any problem means A6 FAIL for that run, and every features row taken
from that run is INCONCLUSIVE.
- The folder name has the form `<suite>-<YYYYmmddTHHMMSSZ>`. The expected mutant is `mN` for `target-test-mN` and
  `none` otherwise. The expected profile comes from the suite, using the same map as `qemu-run.sh`.
- `deploy-manifest.sha256` and `env.txt`'s `manifest_sha256` must both equal the SHA-256 of the run's
  `deploy-manifest.txt`.
- `suite`, `profile` and `mutant` must agree across:
  - `env.txt` (`suite`, `profile`, `mutant`, and `run_id` equal to the folder name);
  - the manifest (`profile`, `mutant`);
  - `commands.txt` (`make: make <target>[ MUTANT=mN]`, and `--suite <suite>` on the `qemu-run:` line);
  - the folder name.
- `result.txt` must have `status=COMPLETE`, `stopped_by=guest`, `qemu_exit=0` and `dump_check_rc=0`, with the
  scope-5 keys OK. `dumps.txt` must have `overall=OK`.
- A non-mutant `target-test` run must have, inside the `motor_test` section: `TESTS total=15 pass=15 fail=0
  inconclusive=0`; 15 `TEST` lines, all PASS and in agreement with that summary; and `END motor_test rc=0`. The log
  must contain exactly one `=== CRASHLAB DONE rc=0`.
- Stricter checks on the same theme:
  - `dumps.txt`'s `raw_serial_log_sha256` must equal `serial-raw.sha256`;
  - each condensed line `dump /data/crashlab/bin/<name>: … sha256 <h>, matches manifest: yes` must carry the same hash
    as the manifest's line for `stage/bin/<name>`;
  - the manifest must show `git_modified_tracked_files=0`, `git_untracked_target_files=0`, `src_blob_mismatches=0`,
    `stage_blob_mismatches=0` and `src_blob_files` of at least 1 (scope 1);
  - `qemu_identity` must pass the scope-4 rule.
- a6 now also checks mutant runs (`target-test-mN-*`), since they are A2 evidence. Every rule above applies to them
  except the fail=0 rule. Exit 0 still needs at least one non-mutant run, and every checked run must pass.
- `features_table.py` applies the same rules (each suite with its own make target) and R21 as well, so a run built
  from a dirty tree can't produce a row (stricter).

**Red on 3007b6d.** Codex's exact relabel of `runs/target-test-m1-20261110T021124Z` into
`build/redgreen/a6/runs/target-test-20990101T000000Z` → old a6 prints `A6 PASS`.

**Green.** The same copy → new a6 prints `A6 FAIL` and lists each scope-2 contradiction: the stored manifest hashes
(two of them) against the actual one; env's suite and mutant against the folder and the manifest; `--suite
target-test-m1`; `TESTS … fail=7`; `DONE rc=1`. The old run also lacks the scope-1, 4 and 5 fields, which are listed
separately. After the regression runs, the same relabel of the new T-01b m1 run gives FAIL for scope-2 reasons only.

**New tests:**
- the A6 fixture becomes a complete run in the new format (see §6);
- one test per rule above;
- Codex's relabel applied to the fixture;
- a mutant run with FAIL lines passes the record checks;
- each cross-check failure makes every features row from that run INCONCLUSIVE.

### Scope 3, E-05: marker parsing
Files: `host/evidence.py` (parser), `host/features_table.py`, `host/a6_check.py`, `host/serial_dump.py`,
`host/qemu-run.sh` (one DONE line, stricter), `tests/host/test_markers.py` (new), `tests/host/test_features_table.py`,
`tests/host/test_a6_check.py`, `tests/host/test_serial_dump.py`, `tests/host/test_qemu_run.py`.

**Rule** (one parser for both checkers). Lines are split on `\n` only and a trailing `\r` is dropped. Today
`splitlines()` also splits on `\x0b \x0c \x1c-\x1e \x85`, while the regexes in a6 split on `\n`, so the parsers can
disagree about what a line is.
- These make sections corrupt:
  - `BEGIN X` while a section is open: both sections;
  - `END X` that doesn't match the open section: both sections;
  - `END X` with no section open: X;
  - a second section named X: X;
  - a section still open at the end of the log: that section.
- A result line (`FEATURE <id>`, `TEST`, `TESTS`, `TRIAL`, `EXPIRY_TRIALS`) outside its own section makes two
  sections corrupt: its owner (the program for that FEATURE id, or `motor_test` for the others) and the section it
  appeared in.
- (Stricter) Any other line starting with `=== CRASHLAB` is a malformed marker, which makes the open section (or the
  run) corrupt. `DONE` must appear exactly once and outside any section. A marker or result line after it makes its
  section corrupt.
- A corrupt section's row is INCONCLUSIVE, with the reason (features_table), or A6 FAIL (a6).

`serial_dump.py` changes (the dump check fails, so the run is INCONCLUSIVE):
- a `DUMP END` with no dump open is a problem (today it is copied as an ordinary line);
- a `DUMP BEGIN` inside an open `CRASHLAB BEGIN` section is a problem (autorun prints dumps only outside program
  sections);
- lines are split on `\n` only.
Its existing rules for nested, mismatched and duplicate dumps stay.

`qemu-run.sh` (stricter): COMPLETE also needs exactly one `=== CRASHLAB DONE` line in the raw log, so a program that
prints an early DONE makes the run INCONCLUSIVE.

**Red on 3007b6d.** Codex's forged copy of `runs/features-20261110T010410Z` → old `features_table.py` gives msgpass
PASS (`reason=forged_by_fc_resmgr reply_ok=no`).

**Green.** The same copy → resmgr and msgpass are INCONCLUSIVE ("BEGIN fc_msgpass inside open section fc_resmgr";
"END fc_resmgr does not match open section fc_msgpass"). Inside the sandbox the old run also shows run-level problems
(it has no scope-1, 4 or 5 fields), so I also call the parser directly on Codex's text to show the per-section
verdicts. After the regression runs, the same forgery spliced into the new T-01b features run makes those two rows
INCONCLUSIVE for section reasons only, and the other rows PASS.

**New tests:**
- `test_markers.py`: one test per rule, including Codex's exact text and a marker embedded after `\x0c` that no parser
  treats as a marker;
- features and a6 tests: TEST lines outside `motor_test`, a second DONE, and a FEATURE line in the wrong program's
  section (both rows INCONCLUSIVE);
- serial_dump: a stray END, and a dump inside a section;
- qemu-run: fake mode `twodone` → INCONCLUSIVE.

### Scope 4, E-01: pinned QEMU
Files: `docs/evidence/T-01/host-tools.lock` (new), `host/qemu-run.sh`, `host/evidence.py`, `tests/host/fakeqemu.py`,
`tests/host/test_qemu_run.py`, `tests/host/test_a6_check.py`, `tests/host/test_features_table.py`.

**Lock.** One line per tool; changing it needs the lead's OK. There is no path in it (no absolute paths in committed
files):
`qemu-system-x86_64 sha256=8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854 version=QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)` (F4).

**Rule in `qemu-run.sh`.** These checks run before any run folder exists, and a refusal exits 1:
1. Resolve `qemu-system-x86_64` once. The result must be an absolute path P to a regular file; a shell function or
   alias of that name is refused.
2. Refuse unless the lock exists with exactly one well-formed line for QEMU and SHA-256(P) equals the lock's. This is
   checked before P is ever executed.
3. Run `P --version`; its first line must equal the lock's version.
4. QEMU is then started as P, with no second PATH lookup.
5. After QEMU exits, P is hashed again. A change makes the run INCONCLUSIVE (`qemu_binary_after=CHANGED`, stricter).
`env.txt` gets `qemu_identity=PINNED sha256=<h> version=<v>`.

**Test-only skip variable: I recommend none.** The fake-QEMU tests pin the fake in their scratch copy's own lock, so the
production script has no bypass at all. The evidence checkers (`evidence.py`) accept a run only if it has
`qemu_identity=PINNED` with a sha256 and version equal to the lock they are given (by default the repo's lock). That
refuses a run made with a scratch-pinned fake, an `UNPINNED-TEST` value, a missing line, or any other value. If the
lead prefers the card's `UNPINNED-TEST` variable, I'll implement it as the card describes instead.

**Stricter, recommended (the lead may cut it).** Every other external command `qemu-run.sh` runs after its checks
(`awk cat cp cut date df grep head ls mkdir python3 rm sed sha256sum sleep stat timeout tr uname wc`) must resolve to a
file (`type -t` = file, so no exported shell function) that, along with its folder, the invoking user neither owns nor
can write (F3). The shebang also becomes `#!/bin/bash` instead of `#!/usr/bin/env bash`. Reason: a leaked test PATH
with a fake `timeout` or `sha256sum` is the same attack as E-01. `qcc` and the SDP tools are exempt: they run only for
the `env.txt` record, before the image copy (scope 5).

**Red on 3007b6d.** Codex's E-01 command → `COMPLETE` with `qemu_version=… FAKE`.

**Green.** The same harness, with the scratch lock holding the real QEMU's values (F4) and the fake on PATH → exit 1,
"qemu-system-x86_64 (<path with ~>) sha256 … does not match docs/evidence/T-01/host-tools.lock". No run folder is
created, and the fake's execution log stays empty (it was never run). A run made with a pinned fake is refused by
`a6_check.py` and by `features_table.py` when they check it against the real lock.

**New tests:**
- a hash mismatch is refused and the fake is never executed;
- a version mismatch with a matching hash is refused;
- a missing, duplicated or malformed lock line is refused;
- a pinned fake runs and records PINNED;
- a QEMU binary that changes during the run makes it INCONCLUSIVE;
- a6 and features_table refuse an `UNPINNED-TEST` identity, a missing one, and a hash that differs from the lock;
- (if the stricter check is kept) a fake `timeout` on PATH is refused;
- the real lock passes a format test. Its hash is checked in redgreen.md, not in host-test, so a QEMU update can't fail
  host-test on a second clone.

### Scope 5, E-04: boot what was checked
Files: `host/qemu-run.sh`, `tests/host/fakeqemu.py` (records the `-kernel`/`-drive` paths and their SHA-256 at start;
new mode `mutatekernel`), `tests/host/test_qemu_run.py`.

**Rule, in this order:**
1. The existing early manifest check (unchanged; refuses with exit 1).
2. `env.txt` and `commands.txt`. This is the last step that runs non-system tools, such as `qcc -V`.
3. Copy `ifs.bin`, the descriptor and each extent into `build/run/<id>/image/output/` (`cp --sparse=always`).
4. Run `vmdk_extents.py` on the copied descriptor (its extent list must equal the original's) and `sha256sum --check`
   the copies against the manifest lines. Any mismatch makes the run INCONCLUSIVE ("image copy differs from the
   manifest before launch"). QEMU is not started, the evidence is written, and the script exits 2.
5. Start QEMU at once, with `-kernel` and `-drive file=` pointing only at the copies.
6. After QEMU exits, hash the copies again. A change makes the run INCONCLUSIVE ("image copy changed during the run").

`result.txt` gains `image_check_before=OK|MISMATCH`, `image_check_after=OK|CHANGED|skipped` and
`qemu_binary_after=OK|CHANGED`. `image-check.txt` lists every hash. COMPLETE needs all of them OK. The exit trap
deletes the copies (about 150 MB) after the second hash; the hashes are kept.

**Red on 3007b6d.** Codex's E-04 command (a fake `qcc -V` appends a byte to `build/image/output/ifs.bin`) →
`COMPLETE` with `hashes_match=False`. A variant, where the fake QEMU appends to its `-kernel` file while it runs, also
gives `COMPLETE`.

**Green.** Codex's case → INCONCLUSIVE before launch (the fake QEMU is never started). The variant → INCONCLUSIVE after
the run.

**New tests:**
- Codex's case and the variant;
- QEMU receives only the copy paths, and their hashes equal the manifest's;
- a copied descriptor whose extent list differs makes the run INCONCLUSIVE;
- the copies are gone after the run.
The existing refusal tests are unchanged.

### Scope 6, test gaps T-01 and T-02 (m6, m7, T06, T08)
Files: `docs/evidence/T-01b/mutants/m6.patch` and `m7.patch` (new: Codex's diffs, in the m1-m5 patch format);
`Makefile` (`MUTANTS` m1-m7, with a patch folder per mutant); `host/qemu-run.sh` (`target-test-m[1-7]`);
`target/tests/motor_test.c` (T06, T08); `tests/host/test_mutants.py` (new). `sim_motor.c` is not touched (A5).

**The mutants:**
- m6: `if (wants_write && writer_ocb != NULL && st.state != SIM_MOTOR_OK) {` (a second writer is admitted only while
  the first is OK).
- m7: in the EXPIRED branch, `if (nbytes != sizeof cmd) return ETIMEDOUT;` before `reject()` (a malformed write on an
  expired connection is rejected without being counted).

**T06** (stricter, same PASS meaning):
1. Keep today's IDLE probes.
2. The original writer sends seq 1, so the state is OK.
3. For each of `O_WRONLY` and `O_RDWR`:
   - send the next seq, which is accepted;
   - open; it must fail with `EBUSY`;
   - read status: state OK, `writer_connected` 1, `last_accepted_seq` equal to that seq, `accepted` up by exactly 1.
   If the state is no longer OK when status is read (the 100 ms lease ran out between the accept and the read under
   TCG), the probe shows nothing: INCONCLUSIVE, never PASS.
4. The original writer's next seq is accepted.
I am not adding a probe from a child process while the state is OK: a fork+exec under TCG could outlast the 100 ms
lease. The lead can ask for one (a child spawned in advance that waits on a pipe).

**T08.** For each of the three rejections on the expired connection (valid next seq, 11-byte write, zero velocity):
- the write fails with `ETIMEDOUT`;
- status: `rejected` up by exactly 1, reason EXPIRED, v = 0, state EXPIRED;
- events: `total` up by exactly 1, and the newest event is REJECT with reason EXPIRED (contract line 47: "one REJECT
  event").
Lost events make the test INCONCLUSIVE (R4). `seq` is not checked (F5).

**Red** (unsandboxed, after the lead's OK). `make target-test MUTANT=m6` and `MUTANT=m7`, built at the commit that has
every guard but the unchanged suite. `git diff --exit-code 3007b6d <that commit> -- target/` must be empty; I first
assert that both file lists are non-empty and equal. Both mutants are expected to give 15/15 PASS, i.e. to survive.

**Green.** After the T06/T08 commit, `MUTANT=m1` … `m7` must each give at least one FAIL. Expected catchers: T06 for
m6, T08 for m7, and for m1-m5 the same tests as in T-01 (the new T06 probes should also catch m4).

The T06/T08 change is first committed as `docs/evidence/T-01b/motor_test-T06-T08.patch` for review. After the red runs
it is applied with `git apply`, so the applied change is exactly the reviewed one (checked by comparing `git diff` with
the patch).

**Compile checks** in the sandbox before any run: `ntox86_64-gcc` with the Makefile's flags on the m6 and m7 sources
and on the new `motor_test.c` (qcc can't run here).

**New host test** (`test_mutants.py`):
- each mutant in the Makefile's list has exactly one patch file, and each patch file is in the list;
- each patch applies with `patch --dry-run -p1` to a copy of `target/` and touches only `target/motor/sim_motor.c`;
- `qemu-run.sh` accepts `target-test-m6` and `target-test-m7` with a matching manifest, and refuses `m0` and `m8`.

### Scope 7, A5 must not touch what it checks (L4)
Files: `Makefile` (`a5-check` writes to `build/a5/a5.txt`), `README.md` (where the A5 and A6 output goes),
`tests/host/test_a5_check.py` (new).

**Rule.** `make a5-check` writes only under `build/`, which is ignored. The owner copies the result of the run outside
the sandbox into `docs/evidence/T-01b/a5.txt` by hand.
- Recommended (a process change; the lead may cut it): `make a6-check` also writes to `build/a6/a6.txt` instead of the
  tracked `docs/evidence/T-01/a6.txt`, and checks `docs/evidence/T-01b/runs`.
- Stricter, together with scope 1: A5 gets one more item, "every tracked file's content equals HEAD's blob"
  (`src_stamp.py tracked`). A change hidden by assume-unchanged or by an fsmonitor then fails A5 even when
  `git status` is empty.

**Red on 3007b6d** (scratch clone, fake `QNX_HOST`). Running `make a5-check` twice leaves `docs/evidence/T-01/a5.txt`
modified, and the second run's git-status item FAILs because of the first run's output.

**Green.** Two runs leave `git status --porcelain` empty after each, and the report is in `build/a5/a5.txt`.

**New tests:** the above, in a scratch repo; the content item fails on an assume-unchanged edit.

## 3. What the lead reviews before any unsandboxed run (R1, R26)
The review package is committed. It is shown as `git diff 3007b6d <review commit> -- Makefile host/
docs/evidence/T-01/host-tools.lock`, also saved with its SHA-256 as `docs/evidence/T-01b/review-r1-r26.diff`, together
with the not-yet-applied `motor_test-T06-T08.patch`. Then I stop.

**Makefile:**
1. `GIT := git -C "$(CURDIR)"`, used for every git call.
2. A new phony `git-guard` (`python3 -I host/src_stamp.py check-env "$(CURDIR)"`), as a prerequisite of `target` and
   `image`.
3. `target`: `src_stamp.py tree` before and after compiling, refusing if the two differ. For a mutant: refuse on any
   pre-patch mismatch or a patch file that differs from HEAD. The stamp gains `src_blob_*` and `mutant_patch_blob`.
   Compile commands, flags and source paths are unchanged. A non-mutant build still compiles from `target/`, so its
   binaries can be compared with T-01's.
4. `image`: `$(GIT) rev-parse HEAD`, and `src_stamp.py staged` for `autorun.sh`, `post_start.custom` and `policy.txt`,
   writing the `stage_blob*` lines into the manifest.
5. `MUTANTS_T01 := m1 m2 m3 m4 m5` and `MUTANTS_T01B := m6 m7`. Each patch is read from `docs/evidence/T-01/mutants/`
   or `docs/evidence/T-01b/mutants/` according to which list the mutant is in.
6. `RUNS_DIR := docs/evidence/T-01b/runs`; `RUN` and the `qemu` target pass `--runs-dir $(RUNS_DIR)`.
7. `a5-check` writes to `build/a5/a5.txt`. Recommended: `a6-check` writes to `build/a6/a6.txt` and checks
   `$(RUNS_DIR)`.
8. The help text and header comments.
Unchanged: `QCCFLAGS`, `MKQNXIMAGE_ARGS`, the profiles, `override ACCEL := tcg`, the timeouts, the R27 traceprinter
staging, the `deploy` order, and no network.

**`host/qemu-run.sh`:**
1. (Recommended) `#!/bin/bash`.
2. `--runs-dir` is required. It must match `^docs/evidence/T-[0-9]{2}[a-z]?/runs$`, and its parent folder must exist.
3. The QEMU pin (scope 4): the lock check before the first execution, QEMU run by its absolute path, a second hash
   after it exits, and `qemu_identity` in env.txt.
4. (Recommended) The tool provenance check (scope 4).
5. Copy the image, check the copies, boot only the copies, and hash them again after QEMU exits. This adds the new
   result keys and `image-check.txt`, and the copies are deleted afterwards (scope 5).
6. COMPLETE also needs exactly one DONE line (scope 3, stricter).
7. Mutant suites `m[1-7]`.
Unchanged: the accelerator lock and fix b, `-nic none`, the stop order (guest, then monitor quit, then kill by pidfile,
then timeout), the timeouts, the R22 condensing, the `$HOME` scrub, one run at a time, and the memory and disk checks.

**Other evidence-chain files (R26):**
- `host/serial_dump.py` (scope 3);
- `host/a6_check.py` (scopes 2-5);
- `host/features_table.py` (scopes 2-5);
- new `host/evidence.py` and `host/src_stamp.py`;
- `host/a5-check.sh` (scopes 1, 7);
- `docs/evidence/T-01/host-tools.lock`;
- `tests/host/fakeqemu.py` (test-only).
`host/vmdk_extents.py` does not change.

## 4. Sequence and commits
`make host-test` runs before every commit. Files are staged by explicit path. Nothing is pushed.

| # | Where | Content | Commit |
|---|---|---|---|
| 0 | sandbox | this plan | `T-01b: plan` |
| 1 | sandbox | scope 1, with its red/green in `redgreen.md` | `T-01b scope 1: …` |
| 2 | sandbox | scope 7 | `T-01b scope 7: …` |
| 3 | sandbox | scope 3 | `T-01b scope 3: …` |
| 4 | sandbox | scope 2 | `T-01b scope 2: …` |
| 5 | sandbox | scope 4 | `T-01b scope 4: …` |
| 6 | sandbox | scope 5 | `T-01b scope 5: …` |
| 7 | sandbox | scope 6 preparation: m6, m7, the Makefile and qemu-run lists, `test_mutants.py`, the compile checks, `motor_test-T06-T08.patch` (not applied), the review diff | `T-01b: review package` → **stop for the lead** |
| 8 | outside the sandbox, after the OK | red runs: m6, m7 | evidence commit |
| 9 | sandbox | `git apply` the T06/T08 patch | `T-01b scope 6: T06 and T08` |
| 10 | outside the sandbox | green runs m1-m7; regression runs `target-test`, `features`, `secpol`, `trace`, `boot-test` | evidence commit |
| 11 | sandbox | a6 and features_table on the new runs; the real-run greens for E-03 and E-05; `mutation.md`, `redgreen.md`, `report.md`; `git diff 3007b6d -- target/motor/sim_motor.c docs/device-contract.md` empty | `T-01b: report` |
| 12 | owner, outside the sandbox | `make a5-check`, copied by hand to `docs/evidence/T-01b/a5.txt` | owner |

Before each unsandboxed step I record free disk and memory. Every run is under the Makefile's `timeout`, and QEMU is
stopped by guest shutdown (the script's fallbacks act by PID only). If the same problem fails twice at xhigh, I move
to Fable 5.2 / high as the card allows, and the report says so.

## 5. Unsandboxed commands (14 runs, one approved prompt each; R1/R18 extended to m6 and m7)
- At commit 7: `make target-test MUTANT=m6`, `make target-test MUTANT=m7`.
- At commit 9: `make target-test MUTANT=m1` … `MUTANT=m7`, then `make target-test`, `make features`, `make secpol`,
  `make trace` and `make boot-test`.

No other unsandboxed command. A3 is judged mechanically:
- `python3 -I host/a6_check.py docs/evidence/T-01b/runs`;
- `python3 -I host/features_table.py <features> <secpol> <trace>`: exit 0 with 9 PASS rows;
- boot-test: `python3 -I host/evidence.py check-run <dir>` with the A1 conditions (the hello line, `END hello rc=0`,
  COMPLETE, dump OK). This is a small CLI added to evidence.py for the purpose.

Also recorded, but not as acceptance: whether T-01b's `sim_motor` equals T-01's (same source, path and flags), as a
whole file or, failing that, as stripped code sections (lesson M4).

## 6. Changed expected outputs, each with its reason
- `test_a6_check.test_fail_lines_still_count_as_recorded` (a FAIL line in an acceptance run gives A6 PASS) is
  replaced. Scope 2 requires `fail=0 inconclusive=0` for a non-mutant run, so that case is now A6 FAIL. The "still
  recorded" meaning moves to a mutant-run test, where FAIL lines still pass the record checks.
- The A6 and features_table test fixtures gain the evidence fields that scopes 1, 2, 4 and 5 make required. No other
  existing verdict changes.
- The T-01 runs would fail the new a6 and features_table, because they lack the blob, identity and image-check fields.
  That is expected. T-01's acceptance results stand as judged at `3007b6d`, and they are not re-judged or edited.

## 7. Open questions for the lead
- **Q1** Test-only QEMU skip variable: none (my recommendation, scope 4), or the card's `UNPINNED-TEST` variable?
- **Q2** `safe.directory` is git's literal config key. It appears in `src_stamp.py` and in this plan only as that literal
  (as with QNX's `secure` option value). Is that accepted?
- **Q3** F5, the REJECT event `seq` in the contract against the motor: for T-02 to rule on.
- **Q4** The recommended extras (the tool provenance check, `#!/bin/bash`, a6 output to `build/`, the A5 content item,
  the one-DONE rule): keep all of them?
- **Q5** Locks stay in `docs/evidence/T-01/` while runs go to `docs/evidence/T-01b/runs/`. Is that OK, or should the
  locks move to a folder that doesn't belong to a card, in T-02?

## 8. What this plan does not cover
- M-01 and M-02 (T-02).
- Tampering by anyone who can edit the repo, the locks or the guards.
- A hostile environment beyond PATH and git variables (`BASH_ENV`, exported shell functions in the Makefile's recipe
  shells, `LD_PRELOAD`).
- The Makefile's own tool lookups (`git`, `python3`, `sha256sum`, `qcc` from the caller's PATH) are not pinned. A
  fake `git` or `python3` there during `make target` could still forge the stamp. Not addressed in this card;
  UNVERIFIED.
