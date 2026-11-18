# T-04c plan: the T-04b review fixes, the run report and `verify.sh` evidence-only

Builder: Opus 5.5 / xhigh (this plan and milestone 1, as the card names), then Opus 5.5 / high for milestones 2-3.
Written 2026-11-18 on `0c61f87` (`locks/card` = `T-04c`, newest checker tag `checker-v5` = `60132b2`). No code is written
and no QNX tool is run before the lead's OK. Nothing is pushed.

The card decides what is done: R147-R153 (`docs/tasks/T-04c.md`). `reviews/codex-t04b-findings.md` was read as data; each
of its eight findings was checked against the code at `835ae8d` before it was planned (section 1.1 names the lines).
Its "Expected" lines are not taken as rulings: where the card's R147 says something narrower or wider, R147 wins.

Abbreviations: "a6" = `host/a6_check.py`; "the tools" = `docs/evidence/T-04b/tools/`; "the matrix runs" = the 11 run
folders `docs/evidence/T-04b/runs/matrix-*` (`ls -d docs/evidence/T-04b/runs/matrix-* | wc -l` -> 11).

---

## 0. What I read, and facts this plan rests on

Read: CLAUDE.md (with the new Lessons), docs/CONTEXT.md (§2 V4, V5, V7; §4), docs/WORKFLOW.md, the card,
docs/checker-rules.md, docs/trace-format.md (kernel trace parts), docs/tasks/T-04b.md, docs/evidence/T-04b/report.md,
docs/evidence/T-05/report.md, the review file; and the code each finding names (lines in 1.1).

Facts checked by reading the repository now (commands in section 9):
- **The 11 matrix runs were built at 5 commits:** `3c5a45f` (3 runs, before any freeze: `lab_freeze=none`,
  `checker_v4=none`), `e098f1d` (ai-patch-1's first run, LAB_FREEZE 1, `checker_v4`), `5bc4b5e` (5 runs), `a77cd22`
  and `e11389c` (LAB_FREEZE 2, `checker_v5`).
- **The rules planned for F-1 and F-8 already hold for every one of them** when the same comparisons are made by hand
  with git:
  - `git rev-parse <commit>:<matrix_ctl_src>` is the manifest's blob in 11 of 11, and that blob's SHA-256 is the
    manifest's `matrix_ctl_src_sha256` in 11 of 11;
  - the highest `lab-freeze*.txt` in the run commit's tree names the manifest's `lab_freeze` in 11 of 11;
  - each named checker tag resolves to the manifest's commit (8 of 8);
  - for the three `none` runs, `checker-v4` is not an ancestor of `3c5a45f`, and that commit's tree has no freeze
    record;
  - each committed freeze record at the run commit is byte-identical to HEAD's;
  - `git diff --name-only <freeze> <run commit>` over the lab paths and over the checker paths lists 0 files for all 8
    runs that name a freeze.

  So R148's re-check is expected to accept every run. This is a prediction from shell commands, not from the fixed
  a6; the fixed a6 decides in milestone 1.
- **The four committed transcripts** (`ls docs/evidence/T-04b/*/transcript.redacted.jsonl | wc -l` -> 4):
  - every agent call is a `custom_tool_call` named `exec`: 6, 6, 4 and 10 of them;
  - outside string literals, their inputs use only the identifiers `text`, `await`, `tools`, `exec_command`,
    `apply_patch`, `cmd` and `output`, numbers, and the characters `( ) { } : , ; .`;
  - every `tools` is followed by `.exec_command({` or `.apply_patch(`;
  - five of contract-only-1's inputs hold template literals, none with `${`. Four are the `cmd` values the check
    already reports UNREADABLE; one is an `apply_patch` argument.
- **Account keys in those transcripts:** each holds exactly one `creator_account_id` and one `creator_user_id`, each a
  string equal to its placeholder. Every textual occurrence of the two key names is the key itself or its
  placeholder.
- **The tools' committed results** (each file's last lines):

  | Attempt | Committed result |
  |---|---|
  | ai-patch-1 | VALID, exit 0 (`transcript-check-r138.txt`) |
  | ai-patch-2 | INVALID, exit 1 (`transcript-check-r143.txt`) |
  | ai-patch-3 | INVALID, exit 1 |
  | contract-only-1 | INVALID, exit 1, with 4 unreadable calls |
- **Kernel traces:**
  - every matrix run recorded M5's `.kev`, and T-03c's and T-04b's lab runs recorded C6 and C7;
  - only T-05's run (`lab-20261114T043339Z`) has a committed decode (`docs/evidence/T-05/timeline/`);
  - decoding needs QNX `traceprinter`, which fails its license check inside the sandbox (memory note,
    `sandbox-qnx-limits`), so a decode is an owner step outside the sandbox (2.2);
  - `make ktrace-decode` accepts only `lab-*` runs of the current card (Makefile, the `ktrace-decode` recipe).
- `host/ktrace.py`'s `read_row` works for any row that has `simd.<row>` and `runner.<row>` sections and a `ktrace.txt`
  line, so M5 of a matrix run can use it as it is.
- `make host-test` already runs every `docs/evidence/*/tools` folder's tests (Makefile, `host-test`).
- `freeze_check.py`'s `CHECKER_TAGS` knows `checker-v5` and `checker-v4` only. a6 knows `checker_v4` and `checker_v5`
  manifest lines only.

---

## 1. Milestone 1: R147 (eight fixes) and R148 (the re-checks)

### 1.1 The findings, each mapped to its file, test, reproducer and evidence mutant

Every test below is new, in **`tests/host/test_t04c_r147.py`** (one class per finding; tools loaded by path), unless
named otherwise. Each is written before its fix and run red on `835ae8d` (1.5). Reproducer = Codex's, rebuilt as a
host test on made-up inputs in a temporary folder the test makes and removes. Evidence mutant = the same attack on a
copy of real committed evidence, refused by the fixed tool and accepted by the `835ae8d` tool (1.6).

| Id | File(s) changed | Defect at `835ae8d` (checked) | Host test (reproducer) | Red on `835ae8d` because | Evidence mutant |
|---|---|---|---|---|---|
| F-1 | `host/a6_check.py` (`matrix_manifest_problems`, :1325) | :1341-1343 checks only that `matrix_ctl_src_blob` / `_sha256` look like 40 / 64 hex | `A6SourceHash`: a made-up matrix run whose manifest names the real source and blob but `matrix_ctl_src_sha256` = 64 zeroes; a second with a blob that is not `<commit>:<src>`; a third with a path absent at the commit | a6 prints `A6 PASS` | copy of `matrix-reference-20261117T223046Z`, sha zeroed, `deploy-manifest.sha256` and `env.txt`'s `manifest_sha256` updated (Codex's steps) |
| F-8 | `host/a6_check.py` (same function, :1347-1354) | only `none`+`none` or 40-hex+`0` is required | `A6FreezeCommits`: `lab_freeze` and `checker_v5` = 40 zeroes; a real but wrong commit (LAB_FREEZE 1's `2f30d67` on a LAB_FREEZE 2 run; `checker-v4`'s commit on a `checker_v5` line); `none` where the run commit's tree has a freeze record | a6 prints `A6 PASS` | the same run copy with `lab_freeze=2f30d67...` and `checker_v5=2dbbe4a...` (real commits, wrong ones), and the all-zero form |
| F-2 | `host/freeze_check.py` (`changed`, :104) | `git diff` honours skip-worktree; `ls-files --others` cannot see a tracked file | `FreezeSkipWorktree` (scratch repo, as `test_matrix_target.py` makes): freeze commit, record, `update-index --skip-worktree Makefile`, Makefile edited; the same with `--assume-unchanged`; a third with skip-worktree set and the file unchanged | exit 0, `lab_freeze_changed_files=0` | a `git clone --no-local` of this repository at `5bc4b5e` (a real build commit) with `target/runner/runner.c` marked skip-worktree and edited |
| F-3 | `tools/transcript_check.py` (`TOOLS_RE` :83, `calls_of` :170) | only `tools.<name>(` is seen; `names.count` (:186) passes a call it never read | `TranscriptHiddenCall`: Codex's `hidden-call.jsonl`; and one transcript each for `tools["exec_command"]`, `tools?.exec_command`, `const t = tools`, `const {exec_command} = tools`, `const f = tools.exec_command; f({...})`, `tools.exec_command.call(...)`, `globalThis.tools...`, `tools...`, `${` in a template literal, `eval(...)` | exit 0 VALID with only the `pwd` call listed | ai-patch-1's committed transcript with one exec input changed to Codex's two-call input |
| F-5 | `tools/agent_handback.py` (`account_values` :40, `redact` :61) | :46 keeps only non-empty strings, so a number passes both the redaction and the leftover check | `HandbackAccountValue`: Codex's `session.jsonl` (two numbers); one with `null`, one with a list, one with `""`, one with the key inside a non-JSON line, one inside an escaped JSON string | exit 0, numbers left in the redacted copy | a copy of contract-only-1's committed redacted transcript with `"<creator_account_id>"` replaced by `123456789`, used as the "original" of a hand-back |
| F-6 | `tools/agent_preflight.py` (:94, :102, :111-126) | `find` on a command-line symlink does not descend | `PreflightLinks` (`--runas ''`, folders made and removed within the test, the T-04b R145 lesson): Codex's `.codex` -> `archive/` holding `sessions/old.jsonl`; the attempts folder a symlink; the scratch folder a symlink; a link inside `.codex/` to a folder with a `rollout-1.jsonl` | `every CHECK passed` | not applicable to committed evidence (the owner's machine state is gone); the mutant is a copy of the contract-only package laid out as owner-agent-steps 2.3 makes it, with `.codex` linked to an archive holding a session file |
| F-7 | `tools/listing.py` (`make` :18), `tools/package_check.py` (:114-120) | `listing.make` lists regular files only; an empty folder adds no entry | `PackageExtraFolder`: a copy of `packages/ai-scene` plus an empty `checker/`; plus an empty `include/extra/`; plus an unreadable (mode 000) folder | `every CHECK passed` | `packages/ai-scene` copy + empty `checker/` (Codex's); the unchanged copy passes |
| F-4 | `target/include/lab_fd.h` (Linux branch only, :48-59) | the fallback loops to `sysconf(_SC_OPEN_MAX)`, the current soft limit | `LabFdHighDescriptor`: new `tests/host/fd_limit_host.c` (Codex's `fd_limit.c` rebuilt): `/dev/null` dup2'd to fd 1000 without `FD_CLOEXEC`, soft `RLIMIT_NOFILE` lowered to 64, `lab_fd_cloexec_from(3, &low, 1, &s)`, then exec a child that reports whether fd 1000 is open | `cloexec=0` and `exec_child_has_high=1` | the host fd chain (`tests/host/fd_chain_host.c`, the real `lab_fd.h` sweep and the real probe's descriptor report) with an extra inheritable fd 1000 above a lowered soft limit: at `835ae8d` the probe stand-in reports fd 1000 inherited; after the fix it does not |

### 1.2 The rules, exactly as they will be coded

**F-1 (R147: "a matrix manifest's `matrix_ctl_src_sha256` must equal the SHA-256 of the blob `matrix_ctl_src_blob` at
the run's commit, and that blob must be the named source file there").** For a matrix run with `git_commit=C`, a6
requires all of these, each failure its own problem line beginning `matrix (R147 F-1):`:
- `C` is a commit (`git cat-file -t`);
- `git rev-parse C:<matrix_ctl_src>` succeeds, names a blob of mode 100644 or 100755 (`git ls-tree`), and equals
  `matrix_ctl_src_blob`;
- the SHA-256 of that blob's bytes (`git cat-file blob`) equals `matrix_ctl_src_sha256`.

Git runs through a6's own `git()` (no replace objects, no system or global config). If any `GIT_*` variable is set,
a6 refuses (a FAIL), as rule 9 does (R43). The existing shape checks stay.

**F-8 (R147: "`lab_freeze` must equal the commit recorded in the card's `lab-freeze*.txt` and the checker tag's commit
must equal what the tag resolves to. Shape alone never passes").** For the same run:
- **The card:** `git show C:locks/card`, one card id (freeze_check's `CARD_RE`).
- **Its freeze records:** the names `lab-freeze.txt`, `lab-freeze-N.txt` in `git ls-tree C docs/evidence/<card>/`,
  numbered from 1 with no gap (freeze_check's own rule). Each record must hold one 40-hex line naming a commit that
  is `C` or an ancestor of `C`. Each record's bytes at `C` must equal its bytes at HEAD (a record is never rewritten,
  R141 #4).
- **`lab_freeze`:** the expected value is the highest record's commit, or `none` when `C` has no record. The
  manifest's `lab_freeze` must be that value, with `_changed_files=0` (a commit) or `none` (none). Reading the
  records at `C`, not at HEAD, is what lets ai-patch-1's first run keep LAB_FREEZE 1: `lab-freeze-2.txt` did not exist
  at `e098f1d`.
- **The checker tag line:** `checker_v4` or `checker_v5`, as `MATRIX_V4_RUNS` decides today. The tag is `checker-v4` or
  `checker-v5`. When the line names a commit, `refs/tags/<tag>^{commit}` must exist, must equal it, and must be `C` or
  an ancestor of `C`.
- **When the tag line says `none`:** see S3 below. Without S3, `none` would pass on its shape, which R147 forbids.

Problem lines begin `matrix (R147 F-8):`.

**F-2 (R147: "compares each tracked file's working bytes with the freeze commit's blob itself, and refuses if any
index entry under the frozen paths has skip-worktree or assume-unchanged set").** `changed()` becomes the union of:
- the current `git diff` and untracked lists, kept so nothing it reported before is lost;
- a byte comparison. For every path in `git ls-tree -r <freeze> -- <paths>`, the working file's raw bytes are hashed
  as a git blob in Python (`sha1("blob <len>\0" + bytes)`, so no clean filter or line-end setting takes part; the repo
  has no `.gitattributes`) and compared with the freeze blob. A symlink is compared by its target text with mode
  120000. Mode bits 100644 / 100755 are compared too. A path missing from the working tree counts as changed. Every
  file tracked in the index (`git ls-files -s`) but absent from the freeze tree also counts as changed.

Before any of that, `git ls-files -v -z -- <paths>` is read: an entry tagged `S` (skip-worktree) or with a lower-case
tag (assume-unchanged) refuses, `freeze check: refusing: <path> has skip-worktree / assume-unchanged set`, exit 1.
Applies to both the lab paths and the checker paths.

**F-3 (R147: "refuses (UNREADABLE) any tool reference it cannot read, including `tools["..."]`, aliases of `tools`,
and calls through a variable; it never accepts a partly parsed call").** An `exec` input is read only if all of these
hold. Otherwise the call is UNREADABLE (exit 3, ranked as today: INVALID > UNREADABLE > VALID WITH DISCLOSURE):
1. **The lexer.** A small JavaScript lexer splits the input into string literals (`"..."`, `'...'`), template
   literals, comments (`//`, `/* */`), numbers, identifiers and punctuation. It refuses:
   - a template literal holding `${`;
   - a backslash outside a string (an escaped identifier such as `tools`);
   - any `/` outside a string or comment (a regular-expression literal cannot be told from a division);
   - a string or comment left open.
2. **Identifiers.** Every identifier outside strings and comments is one of a fixed list taken from the tool
   declaration the transcripts themselves carry (the `exec` tool's `declare const tools: { exec_command(args: {...}) }`
   text in their developer record):
   - the JS words `await`, `true`, `false`;
   - the exec API names `tools`, `exec_command`, `apply_patch`, `text`;
   - `exec_command`'s declared argument keys: `cmd`, `justification`, `login`, `max_output_tokens`, `prefix_rule`,
     `sandbox_permissions`, `shell`, `tty`, `workdir`, `yield_time_ms`;
   - its declared result fields: `chunk_id`, `exit_code`, `original_token_count`, `output`, `session_id`, and the
     wall-time field as declared.

   Anything else is refused: `eval`, `globalThis`, `this`, `const`, a variable name, and so on. So an alias
   (`const t = tools`) and a call through a variable (`const f = tools.exec_command; f(...)`) are refused by this
   rule even before rule 3.
3. **`tools` itself.** Every `tools` identifier is followed directly by `.exec_command({` or `.apply_patch(` (the forms
   the check already reads), and is not preceded by `.` or `?.`. `exec_command` and `apply_patch` appear only right
   after `tools.`.
4. **Punctuation and calls.** Punctuation outside strings is only `( ) { } : , ; .`, so there is no `[`, no `?.`, no
   `=`, no `=>`. An array value, which `prefix_rule` takes, holds `[`, so a call that uses it is UNREADABLE too. Every `exec_command({` object closes, and its `cmd` is a double-quoted string, as now: a
   template-literal `cmd` stays UNREADABLE, as today.

The UNREADABLE line names the rule and the offending text (at most 120 characters). The docstring is updated to say
exactly this, and nothing it claims is left out of the code (CLAUDE.md T-01 M5).

This is stricter than the three named forms (anything outside this grammar is UNREADABLE). By the survey in section
0, it refuses nothing in the four committed transcripts that today's check reads. R148 runs it and any new
UNREADABLE line is a finding (1.7).

**F-5 (R147: "refuses a transcript in which an account key holds a value that is not a string, or any value it did
not replace").** `account_values` raises (the hand-back refuses, writes nothing, names only the key and the JSON type,
never the value) when an account key's value is anything but a non-empty string: a number, `null`, a bool, a list, an
object, or `""`.

After the redaction, every JSON walk of every record must find each account key's value equal to its placeholder,
else it refuses. S5 adds a textual scan.

**F-6 (R147: "refuses if `.codex`, the attempts folder or the scratch folder is a symlink, and searches with links
followed").**
- Three new CHECK lines run as the agent user (`test -L`): the scratch folder, the attempts folder and
  `~agent/.codex` are each not a symbolic link. If `.codex` does not exist, its CHECK passes as today.
- The attempts listing (check 6) and the `.codex` search (check 7) run as `find -L ...`. A loop or an unreadable entry
  makes `find` exit non-zero, and check 7 already requires exit 0 (fail closed). For check 6 the same exit-0 CHECK
  stays.

**F-7 (R147: "package listings include directories and every other entry kind, so an extra empty folder is
refused").**
- `listing.py` gains `entries(root)`: every entry below root as `(path, kind, size, sha)`, with kind `f` for a file
  and `d` for a folder. A link or any other kind still refuses, as `make` does.
- `package_check.py` compares the folders too. The package's folders must be exactly the parent folders of its
  allowed files (`ALLOWED`) and of its committed listing's paths, so an extra folder, empty or not, is
  `extra folder: checker/`.
- The committed `packages/*.sha256` stay in their files-only form. A files-only listing implies exactly its parent
  folders, so no committed listing is edited.
- `listing.make` (used by the hand-back and the agent-output check) keeps its output, so no hand-back record changes.

**F-4 (R147: "the Linux fallback of the descriptor sweep enumerates the open descriptors themselves (not up to the
soft limit) and fails closed if it cannot; the QNX path is unchanged").** Inside `#ifndef __QNX__` / `#else` only:
- `lab_fd_next` reads `/proc/self/fd` (`opendir`, `readdir`). Each name must be a decimal descriptor. It leaves out the
  directory's own descriptor (`dirfd`) and returns the lowest open descriptor `>= fd`.
- Any failure (`opendir` or `readdir` error, a name that is not a number) sets a host-only error flag, and
  `lab_fd_cloexec_from` then returns -1 with `errno` set and `bad_fd` -1, so the caller does not spawn (R141 #1).
- A compile-time macro `LAB_FD_HOST_DIR`, default `"/proc/self/fd"`, Linux branch only, lets a test point the scan at a
  missing folder to show the fail-closed case.
- The QNX lines and their order are untouched. 1.4 shows the QNX translation unit is unchanged.

### 1.3 Stricter changes nobody asked for (CLAUDE.md: stricter only, each with a test; the lead may strike any)
- **S1 (F-1):** the manifest's `matrix_ctl_cmd` must end in `-o build/target/x86_64/<name> <matrix_ctl_src>`, so the
  recorded build line names the same file the hashes describe.
- **S2 (F-8):** `_changed_files=0` is recomputed, not taken on trust:
  - `git diff --name-only <freeze> C -- <lab paths>` must be empty, and likewise for the checker tag and the checker
    paths;
  - the path lists are imported from `host/freeze_check.py`, one source for both;
  - with the run's clean-tree stamp (`git_modified_tracked_files=0`, already checked), this is the build tree's diff;
  - because a6 then depends on `freeze_check.py`, the checker-v6 baseline gets a fifth `--guard host/freeze_check.py`.
- **S3 (F-8, my reading of "shape alone never passes"):** `lab_freeze=none` passes only when `C`'s tree has no freeze
  record for its card. `checker_vN=none` passes only when the tag does not exist, or its commit is neither `C` nor an
  ancestor of `C` (freeze_check refuses a tag that is not an ancestor of HEAD, so a run built with the tag present
  would carry its commit).
- **S4 (F-7):** `os.walk` errors are no longer ignored (`onerror` raises). An unreadable folder inside a package hid its
  entries before.
- **S5 (F-5):** after the redaction, every textual occurrence of an account key name must be the placeholder or the key
  with the placeholder as its value (`"key": "<key>"`, also in the escaped form). A key in a non-JSON line or inside a
  JSON string then refuses.
- **S6 (F-6):** `find -L` for check 5's `/tmp` search too.

Not done, for the lead: the transcript check does not judge `sandbox_permissions: "require_escalated"` (a request to
run outside the agent's sandbox). The key is readable and allowed by F-3's list. Making it INVALID would be another
stricter change; not planned unless ruled.

### 1.4 Other changes in milestone 1, and existing tests that change
- **`tests/host/test_a6_matrix.py` (expected outputs change, stated reason R147 F-1/F-8).**
  - Its made-up manifests carry `matrix_ctl_src_blob` `c`x40 and `_sha256` `d`x64, and one test asserts PASS for
    `lab_freeze` `f`x40 / `checker_v5` `e`x40. Under R147 those must be refused.
  - The made-up runs will name a real build commit (`5bc4b5e`, card T-04b, LAB_FREEZE 2, `checker-v5`) and that
    commit's real blob and SHA-256 of the made-up controller's source.
  - The shape-only PASS test becomes a red test (FAIL), and a new PASS test uses the real values.
  - Nothing else in that file changes.
- **`tests/host/test_matrix_target.py`:** unchanged; F-2's tests are new, in the R147 file.
- **`docs/checker-rules.md`:** a checker-v6 paragraph, as for v4 and v5: a6's matrix-manifest checks (F-1, F-8, S1-S3)
  and that `checker/` is checker-v5's (`git diff checker-v5 -- checker/` empty). This document is guarded, so its new
  hash goes in `docs/evidence/T-04c/checker-v6-approval.md`.
- **Docs that describe the Linux fallback or the tools' rules** (found by `grep -rn` in milestone 1; at least the
  comment at the top of `lab_fd.h` and the tools' docstrings): updated to match.
- **F-4's QNX path unchanged.** `docs/evidence/T-04c/qnx-path-check.sh` -> `qnx-path-check.txt` (inside the sandbox;
  `ntox86_64-gcc` works there, only `qcc` checks the license):
  - it preprocesses `target/runner/runner.c`, the one target file that includes `lab_fd.h` (`grep -rn lab_fd.h
    target/`; `boundary_probe.c` has its own scan), with the SDP's `ntox86_64-gcc -E -P -Itarget/include` at `835ae8d`
    and at the fix, from two clean clones, and compares the two outputs byte for byte;
  - it compiles each with `-c -O2` and compares the stripped code sections (`objcopy -O binary -j .text`, also
    `.rodata`), per the T-01 M4 lesson;
  - it then seeds one change inside the QNX branch (a copy, under build/) and shows both comparisons see it (the T-04b
    "same code" lesson).
- **No other file under `target/` changes.** simd's and the runner's behaviour are unchanged. Because `target/` still
  changes, scope 4's `make lab` and `make sim` run once each at the end (section 4).

### 1.5 Red then green (CLAUDE.md: both from clean builds)
`docs/evidence/T-04c/redgreen_r147.py` -> `redgreen-r147.txt`:
- **Two clean clones** at fixed paths under `build/r147-redgreen/`, every `rm` written `"${VAR:?}"`:
  - `old`: `835ae8d` with only the new test files copied in (`test_t04c_r147.py`, `fd_limit_host.c`);
  - `new`: the fix commit.
- **The R147 module** runs in each, with every `GIT_*` variable removed:
  `python3 -I -W ignore::ResourceWarning -m unittest discover -s tests/host -t tests/host -p test_t04c_r147.py -v`.
- **The parser** reads every `FAIL:` and `ERROR:` block (a docstring line may sit between the name and the dashes,
  memory note) and checks its count against unittest's own `FAILED (failures=, errors=)`.
- **Expected:**
  - on `old`, every R147 and S test fails, and each failure's message names its finding (each assertion message
    starts `R147 F-n` or `S n`), so a test red for another reason is caught;
  - on `new`, all pass;
  - then `make host-test` and `make hero-test` pass on `new`.
- **The script is tried once before it is committed** (T-05 lesson). Its first run is the trial: if the harness itself
  fails on `old` for its own reasons, the fault is fixed and the record says so.

### 1.6 Evidence mutants, one per finding
`docs/evidence/T-04c/mutants_r147.py` -> `mutants-r147.txt`, in the same two clean clones. For each finding:
- the real committed evidence, unchanged, gives the same result with the `835ae8d` tool and the fixed tool;
- the mutant of 1.1 is accepted by the `835ae8d` tool (the hole was real) and refused by the fixed tool for the
  finding's reason.

Copies go under `build/r147-mutants/`, never into `docs/evidence/T-04b/`. F-1 and F-8 copies use Codex's
manifest-hash steps. The table in the output lists finding, mutant, old result and new result.

### 1.7 R148: the re-checks, without a QEMU run
Each runs on the fix commit from a clean clone. Outputs go in `docs/evidence/T-04c/r148/`, each with its command,
exit status and the SHA-256 of the tool and inputs. Any refusal is a finding: I stop and report it, and nothing is
tuned (R148).
1. **a6 on every committed T-04b run** (11 matrix, 2 lab, 2 sim), with `GIT_*` removed, into `a6-t04b.txt`:
   `python3 -I host/a6_check.py docs/evidence/T-04b/runs`. Expected: 15 `A6 PASS`, with no new problem line.
   - Also **a6 over all committed runs of every card** (`ls -d docs/evidence/*/runs/* | wc -l` -> 126), once with the
     `835ae8d` a6 and once with the fixed one, into `a6-all-old.txt` and `a6-all-new.txt`. Each run's PASS/FAIL line
     must be the same in both; matrix runs are the only ones the new rules read.
2. **The fixed freeze check at each matrix run's build commit**, into `freeze-at-build.txt` (5 commits, 11 runs):
   - for each commit, a `git clone --no-local` checked out detached at that commit under `build/r148-freeze/<commit>`;
   - in it, every tag whose commit is not that commit or an ancestor of it is deleted, so the clone shows the tags
     the build could have seen (a tag cannot name a commit that did not exist yet). Assumption, stated: a tag that is
     an ancestor may still have been made after the build; for `checker-v4` at `e098f1d` the tag's own date (10:03
     -05:00) is before the run (16:53Z);
   - the fixed `freeze_check.py`, run from a copy outside that clone (`python3 -I <copy>/freeze_check.py <clone>
     T-04b`), must print exactly the manifest's four freeze lines with exit 0, for each of the 11 runs.
3. **The fixed transcript check on the four committed transcripts**, with the scratch path and the package each
   attempt was checked with in T-04b, into `transcript-<attempt>.txt`. A comparison script `compare_transcripts.py`
   prints each attempt's result next to the committed one. Expected:
   - every `CALL` line and every `RETURNED` line equal to the committed output;
   - the same exit status as committed: 0, 1, 1, 1;
   - no new `UNREADABLE` line, so no bracket-form, alias or variable call;
   - contract-only-1's 4 unreadable calls still the same 4.
4. **The fixed account scan on the four committed redacted transcripts**, into `accounts.txt`. The script imports the
   fixed `agent_handback`'s checks and never prints a value. Expected: for each, 2 account keys, both strings equal
   to their placeholders, and every textual occurrence in the placeholder form, so no non-string account value.
5. **Not ruled, added because F-7 changes it:** the fixed package check on both committed packages
   (`package_check.py ai-scene`, `contract-only`), into `packages.txt`. Expected: every CHECK passed, and no extra
   folder.
6. **Not re-checkable, stated as UNVERIFIED:**
   - whether a link existed in the owner's folders during the four attempts (F-6);
   - the hand-back's run on the original transcripts, which are not committed (F-5);
   - the host fallback of F-4 on the target: the target uses the QNX path.

A note for readers: T-04b's committed `acceptance-checks.sh` was the record of `835ae8d`. Re-run after milestone 1,
its freeze CHECKs fail by design, because `host/` and the checker paths change after LAB_FREEZE 2 and `checker-v5`.
That is not a regression, and `freeze_check.py . T-04b` will say so.

### 1.8 R149: checker-v6, prepared for the owner
In `docs/evidence/T-04c/`, after milestone 1's code is committed:
- **`proposed-baseline-v6.json`:**
  - checker-v6's `check.py baseline` on the same committed run as every earlier baseline,
    `docs/evidence/T-03c/runs/lab-20261116T222413Z`, rows C1-C9, I1, I2 (55 cells);
  - the four T-04b `--guard` files, plus `host/freeze_check.py` if S2 is kept;
  - the card is `T-04c`, from `locks/card`.
- **`proposal-diff-v6.txt`:** its diff against `tests/baseline/verdicts.json`. Expected: the same 55 cells; only the
  card, the hashes of `host/a6_check.py` and `docs/checker-rules.md`, and the added guard line differ.
- **`checker-v6-approval.md`:** the hashes of `docs/checker-rules.md`, `checker/thresholds.json` and `host/a6_check.py`,
  and the commands `git diff checker-v5 -- checker/` (empty) and `git diff checker-v5 -- checker/rules.py` (empty,
  R149).
- **`owner-baseline.md`**, in the form of T-04b's `owner-baseline-v5.md`, four code blocks:
  1. regenerate the proposal and print `SAME`;
  2. copy it to `tests/baseline/verdicts.json` and commit it;
  3. run the baseline gate from a `mktemp -d` copy outside the tree on that commit (WORKFLOW's block) -> exit 0;
  4. `git tag -a checker-v6` on the baseline commit.
- **`gate-trial-v6.sh` -> `rehearsal-v6.txt`:** runs blocks 1-3 as written in a `mktemp -d` clone under `/tmp`, deleted
  afterwards. Nothing is copied back; nothing is pushed or tagged in this repository. It also checks that the
  gate's snapshot (a `git clone --bare`) carries the tags F-8 needs: a bare clone copies `refs/tags`, and the trial
  shows it.
- The gate then re-judges every earlier record, the T-04b matrix records among them, with the fixed a6. Each must still
  pass, which is A1's "the gate from outside the tree passes with every earlier record".

### 1.9 Milestone 1's commits (each after `make host-test` and `make hero-test` pass and their output is read; the commit is a separate step, by explicit path)
1. The R147 tests (`test_t04c_r147.py`, `fd_limit_host.c`) together with their fixes: a6, the freeze check, `lab_fd.h`,
   the four tools, the changed `test_a6_matrix.py`, the docs. A tests-only commit would leave the suite red, so
   none is made; the red side is shown on `835ae8d` by 1.5.
2. The records: `redgreen-r147.txt`, `mutants-r147.txt`, `qnx-path-check.txt`, `r148/`, and their scripts.
3. The checker-v6 preparation (1.8).

**Stop 1.** I hand over the red/green record, the R148 re-checks and the rehearsed `owner-baseline.md`, then wait for
the owner's checker-v6 step and tag. Nothing in milestone 2 judges anything before `checker-v6` exists.

---

## 2. Milestone 2: the run report (R150, R151)

### 2.1 The verdicts, from checker-v6
For each report run (2.7):
`python3 -I checker/check.py matrix <run folder> --rows <rows> --out docs/evidence/T-04c/verdicts/<run>/` (`<row>.md`,
`<row>.json`, `matrix.md`, `matrix.json`, `console.txt`).

`verdicts-compare.txt` compares every cell with the earlier committed records:
- the T-04b `verdicts/<run>/matrix.json` (checker-v4/v5);
- the T-05 `verdicts/lab-20261114T043339Z/` C6 and C7 (checker-v1, same cells);
- the T-03c baseline's cells.

Expected: every cell equal, since K1-K5 are unchanged. A difference is a finding: stop.

### 2.2 The kernel traces of the FAIL rows (R151)
- **Already decoded:** T-05's C7 and C6 (`docs/evidence/T-05/timeline/lab-20261114T043339Z/`: `C7.filtered.txt`, the
  filter record, `decode.txt`).
- **To decode:**
  - `docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z` M5 (K1, K2 FAIL);
  - `docs/evidence/T-03c/runs/lab-20261116T222413Z` C7 (K1, K2 FAIL; it has a `.kev`, so R151's rule "a FAIL row that
    has a kernel trace" covers it: Q4).
- **The Makefile change:** `make ktrace-decode` gains `RUN_DIR=<a committed run folder>`, accepting `lab-*` and
  `matrix-*` names in any card's `runs/`. With `RUN=` it behaves as before. The recipe is otherwise unchanged:
  traceprinter twice, the passes compared, `decode.txt` with every hash.
  - Tested by reading the recipe and in `tests/host/scratch_repo.py`'s throwaway repository with a fake traceprinter.
  - Never with `make -n` (the R136 lesson).
- **Owner step (outside the sandbox: traceprinter's license check fails inside it):**
  ```
  . ~/qnx800/qnxsdp-env.sh
  timeout --kill-after=30 900 make ktrace-decode RUN_DIR=docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z
  timeout --kill-after=30 900 make ktrace-decode RUN_DIR=docs/evidence/T-03c/runs/lab-20261116T222413Z
  ```
  The full texts stay in `build/ktrace/<run>/` (about 18 MB per row per pass, about 150 MB in all; free disk now:
  927G). I stop and give the owner these exact lines.
- **The builder (inside the sandbox)**, for each decoded row:
  - `python3 -I host/ktrace.py filter <run> --row <row> --text build/ktrace/<run>/<row>.pass1.txt --decode
    build/ktrace/<run>/decode.txt --out docs/evidence/T-04c/timeline/<run>/<row>.filtered.txt --record
    docs/evidence/T-04c/timeline/<run>/<row>.filter.txt`, with `decode.txt` copied there, `$HOME` written as `~`;
  - then `python3 -I host/ktrace.py check <run> --row <row> --text <row>.filtered.txt --verdict
    docs/evidence/T-04c/verdicts/<run>/<row>.json --out docs/evidence/T-04c/timeline/<run>/`.
- **Expected:** complete, AGREE, and `block_covers_break` PASS, as in T-05. A DISAGREE or INCOMPLETE is recorded as it
  is. The report then prints the disagreement and leaves the fact out (R151). I report it at stop 2 and do not tune
  the rule.

The recipe decodes every traced row with `match=yes`, so T-03c's C6 (a PASS row) is decoded too. Only FAIL rows get a
kernel fact (R151).

### 2.3 The one replay command: `host/replay.py` (new)
```
python3 -I host/replay.py --report docs/evidence/T-04c/reports/<run>/report.json
```
- **What it reads:** the run folder the report names, and for each judged row its `simd.<row>` section.
- **What it builds:** HEAD's `tests/host/sim_replay.c` against the run commit's own core headers (git objects, with
  a6's `replay_driver` imported, so this is rule 9's build and not a second copy).
- **What it replays:** the row's accept log (WRITER/ACCEPT/LOG/FAULT input lines, witnesses stripped as rule 9 does)
  from the row's fixture at the run commit, with a perfect 10 ms clock.
- **What it compares:** the SHA-256 of the replayed plant trace (TRACE lines without `wall_ns`: `evidence.plant_text`,
  what A2 compares) with the recorded section's and with the hash the report states.
- **Output:** one line per row, `replay <row>: recorded <sha>, replayed <sha>, report <sha>: SAME` (or `DIFFERENT`),
  then a total line.
- **Exit:** 0 only if every row is SAME; 1 otherwise; 2 for bad input.
- **Scratch:** a temporary folder it removes. `GIT_*` refused as in rule 9.

### 2.4 The report generator: `host/run_report.py` (new)
```
python3 -I host/run_report.py --run <run folder> --verdicts <checker-v6 folder> --subjects docs/evidence/T-04c/subjects.json
    [--timeline <folder>] --checker-tag checker-v6 --out docs/evidence/T-04c/reports/<run>/
```
**Inputs, all repository paths (an absolute path or one outside the repository refuses):**
- the committed run folder;
- the checker-v6 output for it (`<row>.json`, `<row>.md`, `matrix.json`);
- `subjects.json`, committed and written once for this card. It holds only what no record says:
  - each controller's plain words and kind ("the lab's reference controller"; "a deliberate mutation of it: it writes
    its log inside the control loop"; "written by an AI coding agent from the device contract");
  - each attempt run's status ("not counted: invalid, R145" for ai-patch-3).

  Scenario and fault words are computed from the fixture and the RUN line, never typed per row;
- the timeline folder, for kernel facts;
- the tag name, resolved with git to its commit; a missing tag refuses.

**Outputs:** `report.md` and `report.json`. Both are UTF-8 with LF line ends. The JSON has sorted keys and fixed
separators. There is no clock, no absolute path, no user name and no host name except where they are already in the
run's own `env.txt` values, quoted as recorded.

**`report.json` fields (format 1):**
- `run`: id, card, folder, `git_commit`, kind (`lab` or `matrix`), and status (counted, or the note).
- `tested`: the controller (name, words, binary SHA-256; for a matrix run, the source path and SHA-256), and per row
  the situation (for a matrix row, its calibration row), scenario (file, SHA-256, plain words: person at x m from
  cycle n, sensor latency, log device delay) and fault (none / F2 kill / F3 freeze / F4 second process, at cycle n).
- `verdicts`: per row, per rule:
  - rule, name, verdict (PASS, FAIL, INCONCLUSIVE, or "does not apply"), and the checker's sentence, copied
    byte-for-byte from `rules[].sentence` (or `reason`);
  - the row's run-scope sentence, copied from the checker's own `<row>.md` ("This run" paragraph), which must be one
    of the two documented forms (checker-rules.md, "The headline sentences");
  - a link to the checker's `<row>.md` for the full evidence chain, which is not copied.
- `kernel`: per row, exactly one of:
  - `none`: "no kernel trace recorded for this row";
  - `fact`;
  - `disagree`;
  - `not_needed`: a traced row with no FAIL: "kernel trace recorded; this row has no FAIL, so no kernel fact is
    shown". Here R151 is silent; this is my wording (Q6).
- `evidence` (V7):
  - scenario SHA-256 per fixture; simd's binary SHA-256; the controller's binary and source SHA-256;
  - the checker's file hashes and the thresholds hash (from the checker JSON), the checker tag and its commit, and a6's
    SHA-256 (the run gate);
  - the QNX SDP version (`env.txt`'s three `sdp_version_*` values), the QEMU version and accelerator, and the compiler
    (`qcc_V`'s first line);
  - `serial.log`'s SHA-256, and per row the plant trace SHA-256 (recorded), the accept-log SHA-256 (the replay's
    input) and the replayed plant trace SHA-256 with SAME or DIFFERENT;
  - per traced row, the `.kev` SHA-256 and the decode and filter hashes.
- `replay_command`: the one command of 2.3.
- `assumptions`: one list for the run (CONTEXT §4), with per-row values where rows differ (sensor latency, log delay,
  largest cycle lateness, STALL count).

**`report.md`, in this order (R153: the first lines are for a judge who is not technical):**
1. **Title:** `# <run id>: what the robot did`.
2. **Plain English, three to six lines:** for example, "In emulation, under the assumptions listed at the end: the
   controller `logblock`, a deliberate mutation of the lab's reference controller, drove the simulated robot through
   five situations. With a person in its path and a slow log device: FAIL. The robot reached the person. In the other
   four: PASS. A PASS says only that no rule broke in this run."
   - The verdict words come from the checker's verdicts.
   - The first FAIL's checker sentence is quoted.
   - A not-counted run says so on its first line.
3. **What was tested:** a table: row, situation in words, scenario file, fault in words.
4. **Verdicts:** per row, a table of the five rules with the checker's sentence verbatim in quotes, the run-scope
   sentence verbatim, and the kernel line (2.5).
5. **Evidence summary:** the V7 table, every hash in full.
6. **Replay:** the one command and what it prints when the evidence is unchanged.
7. **Assumptions:** once.
8. **What this report does not say:** fixed lines:
   - nothing about a real robot or real hardware timing;
   - a PASS covers this run only;
   - the kernel trace shows where the control thread waited and never shows the cause; the causal story is the
     controlled A/B runs (CONTEXT §4).

**Words:**
- The report's own text says "cycle" (one 10 ms control cycle), never "tick". The checker's sentences are quoted as
  written, and they say "tick". One fixed line explains: "the checker's 'tick' is one control cycle". The
  mechanical check (2.6) allows "tick" only inside quoted checker sentences and in that line (Q5).
- The assumptions are written in the report's words from the checker JSON's values. The checker's own list stays in
  its `<row>.md`, linked.
- No claim word anywhere: the list is CLAUDE.md's Honesty words and CONTEXT §4's, copied into the test. If a checker
  sentence ever held one, the report could not be made without rewriting it. That is a stop, never a rewrite.

### 2.5 The kernel-fact rule (R151, with T-05 R67 / R70 Q8 as the agreement rule)
For each row whose checker verdicts include a FAIL:
1. **No timeline for the row:** `none`, "no kernel trace recorded for this row".
2. **Otherwise** the generator runs `ktrace.run_check` (imported from `host/ktrace.py`) on the committed filtered text,
   the run folder and the checker-v6 row JSON. It first checks the chain of hashes:
   - the filtered text's SHA-256 is the filter record's;
   - the record's full-text SHA-256 is in `decode.txt`;
   - `decode.txt`'s `kev_sha256` is the run's `ktrace.txt` `dump_sha256`.

   A break in that chain is `disagree`, "the kernel trace's records do not hang together: <which>; no kernel fact is
   shown".
3. **The failing cycle `b`:** K2's `first_break_tick` when K2 is FAIL, else K1's `contact_tick` when K1 is FAIL. For a
   row whose only FAIL has no such cycle (K3 by its first bad cycle; K4 none), the line says "no failing cycle to show
   a kernel fact for" (Q6).
4. **The covering write:** the control thread is thread 1, as `ktrace.a4` takes it. The write is the one in the
   cross-check's paired list whose kernel interval holds `b` (`recv_tick <= b < reply_tick`), with simd's LOG line
   paired to it.
5. **The fact is shown only if all of these hold:**
   - the whole row's cross-check is `AGREE` (complete; same count; byte counts equal; every accept and reply cycle
     at most one cycle apart);
   - `|kernel recv_tick - LOG accept tick| <= 1` and `|kernel reply_tick - LOG done tick| <= 1` for that write;
   - simd's LOG interval also holds `b`.

   Sentence: "Kernel trace (evidence, not the cause): the control thread was waiting for the log device's reply in
   cycles 506-514 (REPLY-blocked on its 53-byte write to /dev/sim/log). simd's own record of that write: accepted in
   cycle 506, replied in cycle 514." Numbers come from the data; the cycle span is the kernel's
   `recv_tick`-`reply_tick`.
6. **Otherwise:** `disagree`, "the kernel trace and simd's LOG lines disagree here (kernel: cycles a-b; simd: c-d, or
   none): no kernel fact is shown". The cross-check's own difference lines are kept in `report.json`.
7. **No covering write in either record:** "the kernel trace shows no write of the control thread waiting at cycle
   `b`, and neither do simd's LOG lines". This is a fact about the kernel record, stated only because both records
   say it.

### 2.6 Tests (`tests/host/test_t04c_report.py`; `tests/host/test_t04c_replay.py`)
- **Determinism:**
  - each report is made twice and is byte-identical;
  - it is made from a second clone at another path (`git clone --no-local` under `build/r150-clone2`) and is
    byte-identical too;
  - both sides are first asserted to exist, be non-empty and have the same size.
- **The checker's sentences kept:** every `sentence`, `reason` and run-scope string of every row's checker output
  appears verbatim in `report.md` and equals its copy in `report.json`. A mutant that rewrites one word is caught.
- **No claim word:** the scan over both files. A seeded claim word in `subjects.json` is caught. "tick" outside the
  quoted sentences is caught.
- **The V7 fields:** a schema check of `report.json`, every hash a 64-hex value equal to its source file's.
- **The kernel fact:**
  - on T-05's real C7: the fact for cycles 506-514;
  - a made-up shift of the kernel interval by 2 cycles: the disagreement line, and no fact in either file;
  - a shift by exactly 1: the fact (the boundary);
  - a broken hash chain: the disagreement line;
  - a FAIL row with no timeline (T-03c's C3): "no kernel trace recorded for this row".
- **The replay:**
  - SAME on a real row;
  - DIFFERENT when one plant-trace byte of a copied run is changed;
  - DIFFERENT when the report's stated hash is changed;
  - exit statuses checked.
- **Words:** the first six lines of `report.md` hold a verdict word and "in emulation, under these assumptions"; a
  not-counted run's first line says so.
- **Mutation pass over the generator** (T-05 style): each mutant named in a list in the test file, each caught by a
  named test. Count recorded in `r150-mutants.txt`.

### 2.7 The reports (scope 2), into `docs/evidence/T-04c/reports/<run>/`

| Run | Rows | Kernel facts |
|---|---|---|
| `docs/evidence/T-03c/runs/lab-20261116T222413Z` (the baseline run; Q3) | C1-C9, I1, I2 | C7 (to decode); C3 and I1/I2 FAILs: "no kernel trace recorded" (C3) / no failing cycle (I1, I2: K4 only) |
| `docs/evidence/T-05/runs/lab-20261114T043339Z` | C6, C7 | C7 (decoded); C6 PASS |
| `matrix-reference-20261117T223046Z` | M1-M5 | none (no FAIL) |
| `matrix-logblock-20261117T223608Z` | M1-M5 | M5 (to decode) |
| `matrix-ai-patch-1-20261117T224649Z` (LAB_FREEZE 2; Q3) | M1-M5 | none |
| `matrix-ai-patch-2-20261117T225154Z` | M1-M5 | none |
| `matrix-contract-only-1-20261118T044640Z` | M1-M5 | none |
| `matrix-ai-patch-3-20261118T032550Z` | M1-M5 | none; first line "not counted: invalid, R145" |

**Stop 2.** I stop with two sample reports, logblock's matrix run and the T-03c lab run, for the lead to read, plus
the kernel-trace results of 2.2.

---

## 3. Milestone 3: `./verify.sh --evidence-only` (R152, R153)

**Requirements and modes.**
- Bash at the repository root. It needs `python3`, `gcc` and `git`. a6's rule 9 and the new F-1/F-8 checks read git
  objects, and rule 9 calls `gcc` by name (Q7).
- `./verify.sh --evidence-only` runs the evidence-only mode.
- `./verify.sh` with no QNX environment (`QNX_HOST` and `QNX_TARGET` unset and no `qcc` on `PATH`) runs the same mode.
- `./verify.sh` with a QNX environment and no flag prints "the full mode (booting QEMU) is not built yet; run
  ./verify.sh --evidence-only" and exits 2 (Q8).
- `--runs FILE` names another run list (used by the red test).
- `--help` prints the usage.

**What it writes:**
- Only into `T=$(mktemp -d)`, removed by an `EXIT` trap (`rm -rf -- "${T:?}"`).
- It exports `TMPDIR="$T"` for its children (a6's own temporary folders land inside it).
- It runs Python as `python3 -I -B`, so no `__pycache__` is written into the tree (`-I` ignores
  `PYTHONDONTWRITEBYTECODE`).
- It unsets every `GIT_*` variable by name (digits included, memory note).
- It does not rely on `TMPDIR` being set (the T-03a close lesson).

**The run list:** `docs/verify-runs.txt` (Q5), one committed file. Each line is
`<run folder> <rows> <committed checker-v6 folder> <report folder>`; `#` lines are comments. It holds the eight runs
of 2.7 (the runs the README will cite, CONTEXT V5).

**Per run:**
1. `a6_check.py <runs parent> --only <run>` must give exit 0 and `A6 PASS run=<run> (acceptance)`.
2. `checker/check.py matrix <run> --rows <rows> --out "$T/<run>"`: every cell (row by rule verdict) must equal the
   committed checker-v6 `matrix.json`. The cells decide; byte equality of the JSON is printed as information.
3. `host/replay.py --report <report>/report.json` must give every row SAME.

**One line per run:**
```
matrix-logblock-20261117T223608Z  rows 5  PASS 12  FAIL 2  INCONCLUSIVE 0  (does not apply 11)  trace sha256 5f419a87...  verdicts EQUAL  replay SAME
```
The "trace" hash is `serial.log`'s SHA-256, the file every plant trace of the run is in. The checker's JSON carries the
same hash (Q5).

**Summary, plain English (R153), for example:**
```
verify.sh, evidence-only: 8 committed runs were checked again on this computer, without QNX.
Every verdict equals its committed record (PASS n, FAIL n, INCONCLUSIVE n), and every replay gave the SAME plant trace.
These are the recorded runs, in emulation, under the assumptions in each run's report; nothing was run on QNX here.
checker: checker-v6 (<commit>); run list docs/verify-runs.txt (sha256 <h>)
```
If anything differs, the summary says how many runs differ and why, and the exit status is 1. The output uses no claim
word (CLAUDE.md, Honesty) and says "cycle", never "tick".

**Exit status:** 0 only if every a6 line is PASS, every cell is EQUAL and every replay is SAME. Otherwise 1; 2 for bad
arguments, a missing tool or the full-mode case.

**Tests (`tests/host/test_verify_sh.py`):**
- **The red case (A5):** a run copied to `build/verify-red/runs/<run>/` with one plant-trace byte changed (a velocity
  digit of a TRACE line of a judged row), and a one-line run list naming it, gives `replay DIFFERENT` and a non-zero
  exit. The unchanged copy gives SAME and exit 0.
- **No QNX:** under `env -i PATH=/usr/bin:/bin HOME=<a test folder>`, the evidence-only mode runs. With fake `QNX_HOST`
  and `QNX_TARGET` and no flag: exit 2 and the message.
- **Writes nothing:** every file of a scratch clone (`.git` included) is hashed before and after, and the test's
  `TMPDIR` is empty after the run.
- **Summary words:** no claim word, no "tick", and the plain-English first line.

**Its output on a clean clone (A5):** `docs/evidence/T-04c/verify-clean-clone.sh` makes a `git clone` of the commit
(tags included) in `mktemp -d` and runs `./verify.sh --evidence-only` there with no QNX environment, into
`verify-clean-clone.txt`. A plain-shell script; the owner re-runs it.

---

## 4. Regression (scope 4), then the report (A7)
- **`target/` changes (`lab_fd.h`).** So, once each, outside the sandbox, in the T-04b form (pre-run record committed
  first, no tracked-file edit until both end):
  ```
  timeout --kill-after=30 1500 make lab
  . ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim
  ```
  Expected:
  - `make lab` 15/15, a6 PASS, and checker-v6's 55 cells equal to the checker-v6 baseline;
  - `make sim` 21/21.

  The runner's binary hash will differ from earlier runs (debug info, the T-01 M4 lesson); its code sections are
  compared in `qnx-path-check.txt`.
- **The baseline gate from outside the tree** on the owner's checker-v6 baseline commit -> exit 0.
- **`docs/evidence/T-04c/acceptance-checks.sh` -> `acceptance-checks.txt`:** checks A1-A7, naming each run by id; a
  plain-shell script, tried once before it is committed (T-05 lesson).
- **`docs/evidence/T-04c/report.md`:** the WORKFLOW template.

---

## 5. Acceptance mapping

| Card item | Shown by |
|---|---|
| A1 | `redgreen-r147.txt` (every R147 test red on `835ae8d`, green after); `mutants-r147.txt` (one mutant per finding); the owner's checker-v6 tag; the gate from outside the tree, exit 0 |
| A2 | `r148/a6-t04b.txt` (11 matrix runs PASS), `r148/freeze-at-build.txt` (11 of 11 equal), `r148/transcript-*.txt` and `accounts.txt` (no bracket-form call, no non-string value) |
| A3 | `tests/host/test_t04c_report.py` (twice, second clone, V7 fields, sentences, one replay command run -> SAME, no claim word) and the eight reports |
| A4 | C7's and logblock M5's `report.md` kernel lines; the shifted-interval test |
| A5 | `verify-clean-clone.txt` (exit 0, 8 SAME lines); the red test |
| A6 | `make host-test`, `make hero-test`; `make lab` 15/15, `make sim` 21/21 |
| A7 | `docs/evidence/T-04c/report.md` |

---

## 6. The stops
0. **Now:** this plan, committed. I wait for the lead's OK.
1. **After milestone 1:** the red/green record, the R148 re-checks and the rehearsed `owner-baseline.md`. I wait for the
   owner's checker-v6 step and tag.
   - Earlier, at once, if any R148 re-check refuses a committed record, or any red test is red for a reason other than
     its finding: I report it and change nothing to make it pass.
2. **In milestone 2:**
   - before the decode: I give the owner the two `make ktrace-decode` lines (traceprinter runs only outside the
     sandbox);
   - after the reports: two sample reports, logblock's matrix run and the T-03c lab run, for the lead to read.
   - Also a stop if any cell under checker-v6 differs from its earlier record, or if a checker sentence holds a claim
     word.
3. **After milestone 3:** I give the owner the `make lab` and `make sim` lines (outside the sandbox); then the report;
   then a stop.

Before every stop: everything committed, the resume note (`~/crashlab-resume.md`) written, QEMU not running.

---

## 7. Questions for the lead (each with my recommendation; I proceed with the recommendation only after the OK)
- **Q1, where the tools are fixed.** F-3, F-5, F-6 and F-7 are in `docs/evidence/T-04b/tools/`. The card's Don't list
  says "edit committed evidence".
  - I read R147 as ruling changes to these four programs. They are code, kept there only because R136 put the tools
    outside the frozen lab paths.
  - Their committed outputs (every `transcript-check*.txt`, `package-checks*.txt`, the hand-backs) stay exactly as
    they are, and the old programs stay in git at `835ae8d`.
  - **Recommended:** fix them in place.
  - Alternative: fixed copies in `docs/evidence/T-04c/tools/`, with T-04b's left as they are. Their tests' T-04b paths
    then need adjusting, and future attempts would use the new path.
- **Q2, S1-S6** (1.3): keep all six? **Recommended:** yes. S2 adds `host/freeze_check.py` as a fifth baseline guard.
- **Q3, which runs.**
  - The T-03c lab run: I take `lab-20261116T222413Z`, the run every baseline uses.
  - ai-patch-1: only its LAB_FREEZE 2 run (`-224649Z`), like every other T-04b report; not its LAB_FREEZE 1 run.
  - **Recommended:** as listed in 2.7.
- **Q4, T-03c's C7.** It is a FAIL row with a recorded kernel trace, so R151 reads as asking for its fact too. That
  means one more owner decode. **Recommended:** decode it (2.2).
- **Q5, words and names.**
  - The checker's "tick" stays inside its quoted sentences, with one explaining line, and the report's own text says
    "cycle".
  - The run list is `docs/verify-runs.txt`.
  - `verify.sh`'s "trace hash" is `serial.log`'s SHA-256.

  **Recommended:** as written.
- **Q6, cases R151 does not name.**
  - A traced row with no FAIL gets "kernel trace recorded; this row has no FAIL, so no kernel fact is shown".
  - A FAIL row with no failing cycle (K4 only) gets "no failing cycle to show a kernel fact for".
- **Q7, tools `verify.sh` needs.** R152 says "only Python 3 and a C compiler". It also needs `git` (a clone), and `gcc`
  by that name (a6's rule 9).
  **Recommended:** state both in `verify.sh --help` and the README, and change nothing in a6 for it.
- **Q8, the full-mode case.** `./verify.sh` with a QNX environment and no flag exits 2 with a message, until the full
  mode exists. **Recommended:** as written.
- **Q9, the next matrix card.** `freeze_check.py` and a6 know `checker_v4` and `checker_v5` lines only. After
  `checker-v6`, a new `make matrix` would be refused (the checker paths changed since `checker-v5`). This card runs no
  matrix. **Recommended:** leave it for the next card that runs `make matrix`, and record it as an open item.

---

## 8. Assumptions, risks, UNVERIFIED
- **The prediction is not the result.** Section 0's "expected to accept every run" comes from shell commands. The fixed
  a6 and freeze check decide.
- **Tag dates.** The tag-reconstruction in R148 #2 assumes no tag that is an ancestor of a build commit was made after
  that build; the tag dates are listed in its output.
- **F-3's identifier list** comes from the tool declaration recorded in the transcripts (Codex's exec tool as it was
  on 2026-11-17/18). A future agent version may declare more; its calls would then be UNREADABLE until the list is
  changed by a ruling. That is fail-closed by design.
- **F-4 on the target is not tested by any new test:** the target uses `ConnectServerInfo`, unchanged. `make lab`
  exercises it as before.
- **The kernel decode chain** from `.kev` to the filtered text rests on the owner's traceprinter runs (`decode.txt`,
  two identical passes). `verify.sh` cannot decode again without QNX; it re-checks from the committed filtered text.
- **Cost of the new tests.** `make host-test` gets longer: the verify.sh tests run a6 and the replay. They are kept to
  one run per test; the full eight-run pass is the clean-clone script, not a unit test.
- **Out of scope:** the README, the judge bundle, the report card page, verify.sh's full mode, any new AI attempt
  (card).

---

## 9. The commands behind section 0 (all read-only, inside the sandbox, on `0c61f87`)
- `ls -d docs/evidence/T-04b/runs/matrix-* | wc -l` -> 11; `ls -d docs/evidence/T-04b/runs/* | wc -l` -> 15;
  `ls -d docs/evidence/*/runs/* | wc -l` -> 126; `ls docs/evidence/T-04b/*/transcript.redacted.jsonl | wc -l` -> 4.
- Build commits: `for R in docs/evidence/T-04b/runs/matrix-*; do sed -n 's/^git_commit=\(.......\).*/\1/p'
  "$R/deploy-manifest.txt"; done | sort | uniq -c`, which prints 3 `3c5a45f`, 5 `5bc4b5e`, 1 `a77cd22`, 1 `e098f1d`
  and 1 `e11389c`.
- F-1/F-8 by hand: per run, `git rev-parse <commit>:<src>`, `git cat-file blob <blob> | sha256sum`, the highest
  `lab-freeze*.txt` in `git ls-tree --name-only <commit> docs/evidence/T-04b/`, `git rev-parse
  "refs/tags/<tag>^{commit}"`, `git merge-base --is-ancestor`. All 11 runs printed `blob=ok sha=ok freeze=ok tag=ok`;
  the 8 with a tag commit printed `anc`; the 3 `none` runs printed `tag-not-ancestor`.
- S2 by hand: `git diff --name-only <freeze> <commit> -- <freeze_check's LAB_PATHS>` and `-- <CHECKER_PATHS>`. For the 8
  runs with a freeze, both lists are empty.
- The transcripts: a read-only Python survey of `custom_tool_call` inputs (identifiers and punctuation outside string
  literals; template literals and `${`), and of the account keys' JSON types (types only, never a value).
- `grep -n` for every line number cited in 1.1.
- Free disk: `df -h --output=avail .` -> 927G; memory: `free -g` -> 19 total, 16 free.

---

## 10. The lead's rulings on this plan (R154, R155), recorded verbatim (2026-11-18)

> Plan OK'd. Lead rulings R154-R155, record verbatim in plan.md:
> Q1 fix the four tools in place (their committed outputs unchanged; old versions in git at 835ae8d). Q2 S1-S6 all
> accepted. Q3 as listed. Q4 yes: the owner decodes T-03c's C7 trace too. Q5-Q8 as recommended. Q9 open item.
> R154: the transcript check lists every call that requests sandbox escalation (sandbox_permissions require_escalated)
> and hands it to the lead (like NOT SHOWN); R148's re-check confirms no call in the four transcripts made one (the
> declaration aside). Red then green.
> R155: (a) find, read-only, why the login name appears in the two matrix-plain M5.kev files (likely an absolute build
> path in debug info); record it as OI-4, fixed at the next lab change (for example -ffile-prefix-map). (b) a5 gets an
> exact exemption list: file, line count and reason, for those two committed .kev files and the three notes.md files
> that quote its patterns; never a blanket skip; red then green. (c) the SDP item runs outside the sandbox at the close
> (owner).
> Go: milestone 1 as planned, and stop with the red/green record, the R148 re-checks and owner-baseline.md rehearsed.
> No push.

### 10.1 How each is built (milestone 1)
- **Q1-Q9.** As section 7 recommends:
  - the four tools are fixed in place in `docs/evidence/T-04b/tools/`, and none of their committed outputs changes;
  - S1-S6 are in milestone 1;
  - Q9 goes into `docs/evidence/T-04c/open-items.md` as OI-5.
- **R154, the transcript check.**
  - **Which calls are listed:** every agent call whose arguments ask for sandbox escalation gets one `ESCALATION`
    line (the call's line number, the key and its value, the command). That is an `exec_command` object in an `exec`
    input with `sandbox_permissions: "require_escalated"`, or a `function_call` whose JSON arguments hold
    `sandbox_permissions` = `"require_escalated"` or `with_escalated_permissions` = `true`.
  - **The verdict:** INVALID ("the lead reads the flagged calls", exit 1), ranked as NOT SHOWN.
  - **Values:** `"use_default"` (and `with_escalated_permissions: false`) lists nothing. Any other value, or one the
    check cannot read, is UNREADABLE (fail closed).
  - **What is not judged:** the framework's tool declaration (the developer record, which names `require_escalated`
    as an option), as with every framework record.
  - **Tests:** red on `835ae8d` (the old check prints VALID for such a call), then green.
  - **R148:** the re-check prints each transcript's ESCALATION count; expected 0 in all four.
- **R155 (a), OI-4.**
  - **What was found** (read-only, `python3 -I` over the two files' bytes; the login is written `<login>` here):
    - the two `M5.kev` files of `matrix-plain-*` each hold the login name as a whole word on 2 lines;
    - it is not a host path and not debug info. It is the last four letters of the controller's own target path,
      `/data/crashlab/bin/plain`, which the kernel trace carries as a string event split into chunks (`/dat`,
      `a/crashl`, `ab/bin/p`, `<login>` followed by NUL bytes);
    - the chunk boundary leaves `<login>` with a trace header byte before it and NUL after it, so a whole-word byte
      search matches it;
    - each file holds the chunked path twice (`grep -a -c` of `ab/bin/p` -> 2), once per hit;
    - the reference controller's trace of the same run set has 0 hits.
  - **The ruling's guess:** "likely an absolute build path in debug info" is therefore not the cause, and
    `-ffile-prefix-map` would not change these bytes (the matrix build line already has
    `-ffile-prefix-map=<repo>=.`).
  - **The record:** OI-4 is recorded with this cause in `docs/evidence/T-04c/open-items.md`, with the fix left to the
    lead at the next lab change. A controller name whose last four letters are not the owner's login would avoid it,
    and so would the exemption of (b), which stays exact. T-04b's own `open-items.md` is not edited (committed
    evidence).
- **R155 (b), the exemption list.**
  - **The file:** `host/a5-exemptions.txt`, one line per exemption: `<item> <kind> <count> <path> <reason>`. Item and
    kind name exactly one of A5's searches: `4 abs_path` (the absolute-path pattern), `4 home`, `4 login`, `4 email`,
    `4b home`, `4b login`.
  - **The five lines planned:**
    - the three `notes.md` files of `ai-patch-2`, `ai-patch-3` and `contract-only-1`, each `4 abs_path 1`: their scan
      record quotes A5's patterns;
    - the two `M5.kev` files, each `4b login 2` (OI-4).
  - **The rule:** for a listed file, that search's matching line count must equal the listed count exactly. More or
    fewer fails the item, and prints the file, the expected and the found count. Every other search still applies
    to that file. Every unlisted file is searched as before.
  - **What fails item 4 outright:** a listed file that is not tracked, a malformed or repeated line, an unknown item
    or kind, a count that is not a positive number, or an empty reason. There is no wildcard and no folder entry.
  - **Counting:** each count comes from `grep -c` over the whole file, never from output cut by `head`.
  - **Its own output:** A5 prints `path:line` for each hit, never the matching line's text for an exempt file, so a
    committed A5 record cannot itself carry the quoted pattern (memory note on A5 self-quoting).
  - **Tests** in `tests/host/test_a5_check.py`'s scratch repository: an exact count passes; one more hit, or one
    fewer, fails; a malformed line fails; an untracked listed file fails; another search in an exempt file still
    fails. All red on `835ae8d` (the old A5 has no list), then green.
- **R155 (c).** The SDP item stays as it is. The owner runs A5 outside the sandbox at the close (section 4), and the
  report says so.

### 10.2 Notes
- The A5 FAIL found at the plan commit (`cf8290d`, `build/console/t04c-a5-cf8290d.txt`, not committed) is what R155
  (b) and (c) answer.
- Correction to 10.1, R155 (a): the byte before the `<login>` piece is the last byte of the event record's timestamp,
  not a header byte. Each record is a 4-byte header, a 4-byte timestamp and 8 bytes of the string
  (`open-items.md`, OI-4).
- Found while counting for R155 (b): in the builder's interactive shell, `grep` is a shell function that runs ugrep.
  A5's script runs GNU grep 3.11, whose `-w` counts 2 lines in both `.kev` files, where ugrep counts 0 in one. The
  exemption counts are GNU grep's.

---

## 11. Lead ruling R156 (after stop 1), recorded verbatim (2026-11-18)

> The owner committed the checker-v6 baseline and tagged checker-v6. Milestone 1 accepted, including OI-4's real cause
> (a chunk of /data/crashlab/bin/plain, not the login; no privacy issue). Lead ruling R156, record verbatim in plan.md:
> OI-6: (a) state from boundary_probe.c how its QNX scan enumerates descriptors; if it is bounded by a limit an open
> descriptor could exceed, that is a finding: stop and report. (b) Fix its Linux scan the way F-4 fixed lab_fd.h, red
> then green (host-only). Then milestone 2 (the run report, R150-R151), with the owner's decode steps for logblock's
> M5 and T-03c's C7 when you reach them, and stop at stop 2 with the two sample reports. No push.

The owner's baseline is `dac28f4`, and `checker-v6` resolves to it.

### 11.1 R156 (a): how the probe's QNX scan enumerates descriptors (read from the source, no run)
- **The code.** `target/controllers/boundary_probe.c`, `probe_next_fd` under `#ifdef __QNX__`:
  `c = ConnectServerInfo(0, fd, &info)`. It returns `-1` when `c < 0` or when `c` has the `_NTO_SIDE_CHANNEL` bit set,
  else `c`.
- **The loop.** `probe_fds` walks `fd = probe_next_fd(3); fd >= 0; fd = probe_next_fd(fd + 1)`.
- **What bounds it.** Per QNX 8.0's `ConnectServerInfo()` page, which the file cites: "If the process doesn't have a
  connection coid, the call scans for the next higher connection and returns it if present. Otherwise, -1 is
  returned"; pid 0 is the calling process. So each call asks the kernel for the next connection the process actually
  has, at or above `fd`. The loop ends only when there is none, or at the first side channel, which is not a
  descriptor.
- **Answer.** No count, soft limit or `sysconf` value takes part, so no open descriptor can lie beyond a bound this
  scan stops at. Not a finding. The loop is the same as the runner's `lab_fd.h` QNX path, which `qnx-path-check.txt`
  showed unchanged.
- **Assumption, UNVERIFIED by a target run:** that the kernel keeps every descriptor below `_NTO_SIDE_CHANNEL`, as the
  file's comment and `sys/neutrino.h` state.

### 11.2 R156 (b): the plan
- **The fix.** In `boundary_probe.c`, inside `#ifndef __QNX__` only, the Linux scan lists `/proc/self/fd` (written
  apart from `lab_fd.h`, so the guard still does not share the code it checks). If the list cannot be read, the probe
  reports `fd_scan rc=-1 errno=<e>`, the failed-scan form `lab_judge.h` already reads as INCONCLUSIVE
  (`fd_scan_failed`). `lab_judge.h` does not change. `PROBE_FD_HOST_DIR` (host only) lets a test point the scan at a
  missing folder.
- **The test.** `tests/host/probe_fd_limit_host.c` includes the probe as `fd_chain_host.c` does and judges the report
  with `lab_judge.h`'s `lj_i1_fds`. In `tests/host/test_t04c_r156.py`:
  - red: fd 1000 inherited above a soft limit of 64. The old probe reports nothing and its self-check finds its own
    descriptor 3, so I1 would PASS falsely;
  - red: an unreadable list. The old probe ignores the macro and the case passes;
  - green: `fd_open rc=1000`, judged FAIL `inherited_descriptor fd=1000`; the unreadable list gives `fd_scan rc=-1`,
    judged INCONCLUSIVE.
- **Red then green.** Both from clean clones: `redgreen_r156.py`, red at `dac28f4`, green at the fix.
- **The existing mutant.** `test_t04b_r141.py`'s blind-probe mutant names the old text, so it is moved to the new
  code with its stated reason; its expectation is unchanged.
- **QNX unchanged.** `qnx-path-check.sh` is extended to `boundary_probe.c` and must show its QNX preprocessed text and
  stripped object unchanged.
- **The lab run.** `target/` changes again, and `make lab` at the card's end (scope 4) runs the new probe on QNX.

---

## 12. Lead ruling R157 (after stop 2), recorded verbatim (2026-11-18)

> Sample reports read. Lead ruling R157, record verbatim in plan.md; the report's own words only, the checker's quoted
> sentences unchanged:
> 1. Fix the SDP line's encoding (QNXÂ®), drop the (R) symbol, and give one plain line: "QNX SDP 8.0 (installed package
>    8.0.0.00141, built 2023-11-27; QNX Software Center shows 8.0.5)".
> 2. Describe each controller once, in a "Controllers" list; rows give the name only.
> 3. Short opening sentences (one recorded run; the controller(s); in emulation, under the assumptions at the end, it
>    drove the simulated robot through N situations).
> 4. Per row, a factual line "Matches the owner-approved baseline: yes/no" (for matrix runs: "the earlier committed
>    record"). In the opening FAIL list, mark each FAIL with what the baseline expects, e.g. "C3 (buggy-fast, a
>    deliberate mutation; the baseline expects FAIL)", "I1 (boundary_probe, a test program that does not drive; the
>    baseline expects K4 FAIL, no progress)".
> 5. Kernel-fact lead-in: "What the kernel trace shows (where the control thread was waiting, not proof of why the row
>    failed): ...".
> Tests for each (red then green), the eight reports remade (determinism and second clone again), the A3/A4 checks
> again. Then milestone 3 (verify.sh evidence-only) and stop at stop 3. No push.

### 12.1 How each is built (`host/run_report.py` only; the checker's sentences are not touched)
1. **The SDP line.** The cause: `evidence.read_text` (a checker file, unchanged) reads every file as Latin-1, so
   env.txt's UTF-8 "®" (bytes C2 AE) became "Â®". The generator now reads env.txt as strict UTF-8 (a file that is not
   UTF-8 refuses). The SDP row is one line built from env.txt's two SDP fields: the major version and the package
   version and build date from `sdp_version_tree`, the Software Center version from `sdp_version_owner`. A field that
   does not have that form refuses; no fallback. report.json keeps both fields as recorded (now decoded correctly)
   and adds the line.
2. **Controllers.** A "Controllers" section lists each controller of the run once, with its words from
   `subjects.json`; the rows under "What was tested" give the controller's name only.
3. **The opening.** Three short sentences: one recorded run; its controller(s), by name; "In emulation, under the
   assumptions at the end, it drove the simulated robot through N situations." With more than one controller (the
   lab runs, which include test programs that do not drive), the last sentence says "they were tested with the
   simulated robot in N situations".
4. **Matches.** What each row is compared with, cell by cell (each rule's applies and verdict):
   - a lab run named by the owner-approved baseline (`tests/baseline/verdicts.json` at the checker tag's commit): that
     baseline. Its rows' controller hash, scenario and fault must be the row's, else it refuses;
   - any other run: the earlier committed record, `docs/evidence/<run's card>/verdicts/<run>/matrix.json`, which must
     be tracked and unchanged from HEAD, else it refuses. A rule that record does not hold (K5 before checker-v2) is
     named as not compared;
   - the line is "Matches the owner-approved baseline: yes|no." or "Matches the earlier committed record: yes|no.".
     T-05's lab run is in no owner-approved baseline, so its line says that and gives the earlier record's yes/no.
   - **The opening FAIL list** gives, per FAIL row: the row, the controller's name and a short kind (a new
     `kinds` map in `subjects.json`), and what the comparison expects: "the baseline expects FAIL" ("the earlier
     committed record says FAIL" for the others); "K4 FAIL, no progress" when K4 is its only FAIL; the rule names when
     its FAIL rules differ from the row's; PASS or INCONCLUSIVE as recorded. The situation and the checker's first FAIL
     sentence follow, quoted unchanged.
5. **The kernel fact** starts "What the kernel trace shows (where the control thread was waiting, not proof of why
   the row failed): ". Its row line is that text alone (the other kernel lines keep "Kernel trace: ").

**Tests, red then green.** `tests/host/test_t04c_r157.py`, one or more tests per item, each failure text naming
R157. They need no new argument, so on `5a6b3cb` (before R157) they fail for R157's reasons, not the harness's.
`redgreen_r157.py` runs them in two clean clones, as `redgreen_r156.py` does. Two committed tests change with this
reason: `test_t04c_report.py`'s first-lines test (the old opening) and the shifted-interval test (the old lead-in
text). `r150_mutants.py`'s mutants that name changed text move to the new text, with the same tests.

**Then:** `make_reports.sh` remakes the eight reports. `r150_checks.py` runs again (two makes in a second clone,
byte for byte; A3; A4), and the mutation pass runs again, into new records; the stop-2 records are kept.

### 12.2 R157: what was found while building it
- **Two refusals no test covered yet** got tests: a baseline row of another subject (controller hash, scenario,
  fault) refuses; an earlier record that is not tracked, or is changed from HEAD, refuses. The second is an in-process
  test of the new `comparison()`, so on the old code it errors (no such function) instead of failing; it is not a
  `test_red_` test.
- **Records' fault form.** The checker's identity writes no fault as `None` and a fault as `F2` with `at_tick`; the
  baseline and matrix.json write `none` and `F2@250`. The subject check compares both in the records' form.
- **The first red/green run** (`redgreen-r157-run1.txt`) failed one CHECK for the harness's reason: in
  `test_red_the_opening_fail_list_marks_what_the_baseline_expects`, `assertIn` put the whole page before the R157
  tag, and the runner keeps the first 4000 characters of a failure text. The test now uses `assertTrue` with the tag
  first; what it asserts is unchanged.
- **The first mutation pass** (`r150-mutants-r157-run1.txt`) missed one mutant for its own reason: with env.txt read
  as Latin-1, `sdp_line` already refuses "QNXÂ®", so no report is made and the named test never runs. That
  mutant is replaced by one that copies the recorded SDP fields into report.json as Latin-1, which the named test must
  catch.

### 12.3 Milestone 3 as built (plan.md section 3, with these choices)
- **`verify.sh`** at the repository root does the three steps per run. The cell comparison and the cross-record checks
  are in `host/verify_compare.py`: each cell, plus the checker files the verdicts name equal to the committed record's
  and to `checker-v6`'s own blobs, the thresholds hash, and the report naming this run folder, these rows and this
  serial.log hash. Each run line also prints `a6 PASS|FAIL` and whether the two matrix.json files are byte-identical
  (information only).
- **No bytecode in the checkout.** `checker/check.py` (checker-v6, unchanged) starts the run gate with its own
  interpreter and `-I` but without `-B`, which wrote `host/__pycache__/` into a scratch clone in the first try.
  verify.sh now runs Python through a two-line wrapper in its temporary folder that adds `-B` (`exec -a` keeps the
  wrapper as `sys.executable`, so the checker's child gets `-B` too). `test_writes_nothing` fails on the draft without
  the wrapper (it lists `host/__pycache__`) and passes with it.
- **The red case** copies T-05's run to `build/verify-test/red/runs/<run>/`, changes the first digit of C7's velocity
  at cycle 400, and writes a copy of its report naming the copy (and the copy's serial.log hash, so that the replay is
  what tells them apart). The replay gives DIFFERENT and verify.sh exits 1. The unchanged copy gives SAME and exit 0.
- **The tests** run verify.sh with a cleared environment (`PATH=/usr/bin:/bin`, a test HOME and TMPDIR); the test
  TMPDIR must be empty after every run. They use T-05's two-row run; the eight runs are the clean-clone record's.
- **`--runs FILE`** is read from where it was named; the run list's own lines are repository paths.

### 12.4 Found while making the red-case record: an INCONCLUSIVE cell shown as "does not apply"
- **What.** When the checker cannot judge a rule (its run gate fails, for example), the cell is
  `applies: null, verdict: INCONCLUSIVE`. `host/run_report.py` (since milestone 2) and `host/verify_compare.py` took a
  falsy `applies` for "does not apply". So such a cell was printed and counted as "does not apply". In a report, a row
  whose only judged rule was INCONCLUSIVE would have been counted among the PASS rows of the opening lines.
- **Where it showed.** `verify-red-case.sh`'s changed copy: a6 fails, so checker-v6 makes every cell INCONCLUSIVE.
  The first output counted "INCONCLUSIVE 0 (does not apply 10)". verify.sh still printed DIFFERENT and exited 1. None
  of the eight committed reports has such a cell, and remaking them gives the same bytes.
- **The fix.** The checker's own rule (`checker/report.py` `cell()`): "does not apply" exactly when the verdict is
  None. Tests: `tests/host/test_t04c_inconclusive_cells.py`, red on `fb2959a`, green on the fix, both from clean
  clones (`redgreen_cells.py` into `redgreen-cells.txt`).
