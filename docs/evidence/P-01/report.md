## P-01 report
Card P-01 with amendment R218 (0284be9). Builder: Opus 5.5 / high, one session, sandboxed. Commits: plan a18aa3f,
items 1-3 3910163, items 4-9 with this report in the next commit (`git log`). Nothing is pushed. Stop point
**S3** (the report). Before it, the S2 owner steps are listed and the rest of the Scope was carried on, as the
owner's instruction says.

| Step | Exit code | Result |
|---|---|---|
| Plan, committed and started without waiting (pre-approved) | 0 | a18aa3f; items 7-9 added after R218 (3910163) |
| 1 Setup audit | 0 | `audit.md` and `audit-commands.txt`: sandbox on, AF_UNIX EPERM, writes outside the repo refused, Codex 0.169.0 logged in, Gemini missing; QEMU history per card |
| 2 lead-sync.sh + post-commit | 0 | tests PASS; hook not installed (S2) |
| 3 next.sh + handoff.sh | 0 | tests PASS |
| 4 review.sh | 0 | dry run with every flag quoted from `codex exec --help`; Codex smoke test PASS (exit 0, it printed the clone's HEAD); Gemini: owner step |
| 5 run-block.sh + blockcheck.py | 0 | tests PASS; the S-01 carry-over prepared as one owner block (`S-01/part1d/`), not run (S2) |
| 6 WORKFLOW amendment | 0 | `workflow-amendment.md`, a draft for the lead |
| 7 time-guard.sh, run-block's 23:40 limit | 0 | tests PASS at fixed New York times; hook not installed (S2) |
| 8 compact-stop.sh, next.sh's daily cap | 0 | tests PASS; hook not installed (S2) |
| 9 Escalation: `agents/xhigh-fixer.md` draft | 0 | draft written; not installed (S2); `effort: xhigh` UNVERIFIED |

Acceptance:
- **A1 PASS** (the table, with UNVERIFIED rows): `bash build/p01/audit.sh > build/p01/audit-commands.txt` produced
  `audit-commands.txt` and `audit.md`. UNVERIFIED rows: the permission mode by command (the session's system message
  says auto mode; no settings file sets it), `/status` (interactive), the network allowlist, and how each T-04b and
  T-05 unsandboxed run was approved. Who ran QEMU:
  - the builder in T-04b and T-05, outside the sandbox, one approved command each;
  - the owner in T-04c and T-04d;
  - quoted file:line in `audit.md`.
- **A2 PASS:** `python3 -I -B tests/host/run.py docs/evidence/P-01/tools loop` (part of `make host-test`). The
  checks:
  - `test_a2_keeps_lead_and_handoff_and_writes_head`: `_lead/` and `_handoff/` SHA-256 trees equal before and after,
    and `MIRROR_COMMIT.txt` = `<HEAD> <subject>`;
  - `test_a2_hook_exits_0_when_the_mirror_is_missing`: the commit exits 0, the log shows `lead-sync.sh exit=2`
    `mirror folder missing`, and the hook itself exits 0;
  - plus the refusals (a non-mirror folder unchanged, a relative path, `/`, HEAD with a top-level `_lead`), GIT_*
    variables ignored, an unwritable log, and the hook's background sync.
  - Output: `tests-items2-3.txt`; the full suite below.
- **A3 PASS:**
  - `test_a3_prints_a_new_next_and_refuses_repeat_and_lower`: 5 printed, 5 again refused, 4 refused, 6 printed;
  - `test_a3_copies_with_header_and_syncs`: header `# handoff: card=P-01 commit=<HEAD> file=untracked time=...
    source=... sha256=<of the file>`, the body unchanged, then lead-sync ran;
  - plus malformed headers, CRLF, an unwritable state (nothing printed), and the home-path refusal.
- **A4 PASS:** `tools/loop/review.sh --dry-run P-01-smoke 3910163 docs/evidence/P-01/smoke/prompt.txt both` ->
  `review-dryrun.txt`:
  - the exact Codex line, with a `quoted:` line from `codex exec --help` for each flag and value;
  - `OWNER STEP: gemini: not on PATH`.
  - Smoke test: `timeout --kill-after=30 600 bash tools/loop/review.sh P-01-smoke 3910163
    docs/evidence/P-01/smoke/prompt.txt codex`, one unsandboxed command (network, `~/breaker/`). Results: `codex
    exit=0`; `codex-last-message.txt` = `391016323be3e99083d6042752475c73340b6d43` (the clone's HEAD); the clone has no
    remote and no change but the last-message file. Records in `smoke/` (see Deviations for why not under
    `reviews/raw/`).
- **A5 PASS:**
  - `test_a5_refuses_an_unlisted_block`;
  - `test_a5_refuses_a_sleep_option` (four forms, in the block and in a used file);
  - `test_a5_refuses_icount_changed_outside_the_variable` (an added item, `rr` changed, reordered, a literal);
  - `test_a5_runs_a_listed_harmless_block` (run from the repo root; the checked copy is the one run; run-block's own
    stdin does not reach the block);
  - plus an edited block, an unchecked `$icount` pass-through, a used file with another hash, bad headers, the
    block's exit status and its timeout.
  - On real files (`S-01/part1d/trial-1d.txt` §4): the owner block passes, and the block naming part 1b's
    sleep=off script is refused on s01-rr-1b.sh lines 374, 375 and 417.
- **A6 (owner block, PASS as a deliverable; the run itself has not happened):** `docs/evidence/S-01/part1d/part1d.md`
  holds the check-first block and the one-paste run:
  - `bash docs/evidence/S-01/part1d/block-1d.sh` (or via run-block.sh once the lead lists its hash);
  - hashes: s01-rr-1d.sh `b990699cd364979aee8f374864a286a45f3387b8c2f6ca46d45cc85280661f25`, block-1d.sh
    `707ec1eaf7feae8de0a3eee7844b1fa623cfe84e7f5b7865eb0003a9221b0f64`, s01-1b.py `2958bd0a…`;
  - the dry-run QEMU lines differ from part 1c's Snautoq, Qnautoq and G-Snautoq lines only in `shift=auto` →
    `shift=2`.
  - The reverse_step and compare lines come when the owner runs it.
- **A7 PASS in the sandbox, UNVERIFIED outside it:** `git status --porcelain` with the sandbox's placeholder entries
  filtered out (they are not repository state; memory note from T-01). Output in `suite-m2.txt`'s header. It shows
  changes only under `tools/loop/`, `docs/evidence/P-01/` and `docs/evidence/S-01/part1d/`. The owner's own
  `git status` outside the sandbox is the check that counts.
- **A8 PASS:** this file.
- **A9 PASS (tests) / owner install lines given:** `test_loop_guard.py` covers:
  - the time guard at 12:00, 06:00, 23:29:59 (silent), 23:30 and 23:39:59 (warning JSON), 23:40, 00:30, 05:59:59,
    summer time and the March change (blocked, exit 2);
  - New York time, not UTC;
  - the handoff exception, and nine chained or other commands refused;
  - unreadable input fails closed;
  - the stop marker blocks in daytime;
  - the clock override is ignored without `CRASHLAB_LOOP_TEST=1`;
  - a failing python3 fails closed;
  - compact-stop: auto sets the marker, manual writes nothing, unreadable input counts as auto, and an unwritable
    marker still exits 0;
  - next.sh: 12 a day, the 13th refused, a new New York day resets the count (not the UTC day);
  - run-block: refuses a block passing 23:40, allows one ending 23:39, refuses 23:41, 04:00 and summer-time 01:00,
    allows 06:00.
  - Install lines: `install.md` §1-3. A7's paths include `tools/loop/hooks/` and `tools/loop/agents/`.

Tests:
- The full suite before each commit, read, then the commit in a separate step:
  - plan: `suite-plan.txt` (host 1368 + 42 + 7, hero 56);
  - items 1-3: `suite-m1.txt` (host 1368 + P-01 25 + 42 + 7, hero 56, every exit 0);
  - items 4-9 and this report: `suite-m2.txt` (host 1368 + P-01 56 + T-04b 42 + T-04d 7, hero 56, every exit 0,
    0 skipped). It ran with every file of this commit in the tree except this line's counts, written after it
    printed; `tests/host/run.py docs/evidence/P-01/tools` was run again after that edit.
  - Each file states its own counts as printed.
- **Mutants** (`docs/evidence/P-01/mutants.py`):
  - run 1 of 35 (`mutants-run1.txt`): 33 caught, 2 not (m23: run the original file instead of the checked copy; m24: stdin left open);
  - the harmless-block test was strengthened; m23 and m24 then caught (`mutants-m23-m24.txt`);
  - run 2 of all 35: 35 caught, 0 not caught (`mutants-run2.txt`);
  - items 2-3's 12 also in `mutants-items2-3.txt`.
  - A mutant counts only if its named test fails (T-04c).

Tool versions and exact command lines:
- Claude Code 2.1.330; codex-cli 0.169.0 (default model in `~/.codex/config.toml`: `gpt-6-sol`; the round's flags
  are in `smoke/raw/commands.txt`); Gemini CLI not installed.
- QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), not run by P-01. QNX SDP 8.0 not used by P-01 (no build, no decode).
- GNU bash 5.2.21, Python 3.12.3, git 2.43.0, GNU grep 3.11, coreutils 9.4, on Linux 6.18.58.1-microsoft-standard-WSL2
  x86_64.
- Hook exit codes quoted from the installed binary's hook help text:
  - PreToolUse: "Exit code 0 - stdout/stderr not shown / Exit code 2 - show stderr to model and block tool call /
    Other exit codes - show stderr to user only but continue with tool call";
  - PreCompact: "Exit code 0 - stdout appended as custom compact instructions / Exit code 2 - block compaction";
  - JSON `systemMessage`: "Warning message shown to the user";
  - agent `effort`: "Thinking effort: `low`, `medium`, `high`, `max`, or an integer".

Hashes: `sha256sum tools/loop/* tools/loop/hooks/* tools/loop/agents/*` at the report commit is in `hashes.txt`;
S-01 part 1d's in `part1d.md` and `trial-1d.txt`.

Model / effort used, and any escalation: Opus 5.5 / high throughout. One Explore subagent (read-only search of the
QEMU history; its quotes re-read with `sed -n`). No escalation.

Assumptions every verdict depends on:
- The tests run in scratch copies: a scratch git repository with tools/loop copied in, a scratch HOME and mirror
  under build/p01-tests/. The real mirror, `~/.crashlab-loop-*` and the real Claude Code hook loading are not
  exercised by them.
- The hook behaviour (exit 2 blocks, systemMessage shown) is as the installed binary's help text says.
- run-block's checks read source text (documented limit: a value assembled in another variable, like `$rr_opts`, is
  compared as written).

UNVERIFIED (not run or not checked):
- The hooks inside a real Claude Code session: whether `"matcher": "*"` matches every tool, whether settings.local.json
  hooks load, and whether `additionalContext` reaches the model on PreToolUse (install.md §2 gives the owner a
  throwaway-session check).
- `effort: xhigh` in an agent file (the schema text lists `low`, `medium`, `high`, `max` or an integer), and
  `model: opus` resolving to Opus 5.5.
- lead-sync.sh and the post-commit hook against the real mirror on /mnt/c (only scratch mirrors in tests; the
  handoff of this report is the first real run, see below), and how long a 515 MB sync takes there.
- The carry-over run: every timing and result.
- That `sandbox.network.allowAllUnixSockets` and `sandbox.filesystem.allowWrite` would let QEMU run in the sandbox.
- A5 as a whole (`host/a5-check.sh`) was not run; it runs outside the sandbox.

Deviations from the card and open questions:
1. **The mirror path is not in any committed file.** A5 item 4 refuses its form (a Windows profile path) in tracked
   files. The scripts read it from `~/.crashlab-loop.conf` (`mirror=<path>`) or `--mirror`, so creating that file is
   one more owner step (install.md §0).
2. **A5 item 4 at HEAD (observation, not changed):**
   - the card `docs/tasks/P-01.md` (1 line) and six S-01 files (54 lines) match A5's absolute-path pattern without
     an exemption, so `make a5-check` would report FAIL (UNVERIFIED: not run);
   - P-01's own files are guarded by `test_loop_a5.py`, which reads A5's patterns from `host/a5-check.sh`.
3. **A7 vs item 4.** Item 4 puts raw review output under `docs/evidence/reviews/raw/<round>/`, but A7 allows changes
   only under `tools/loop/`, `docs/evidence/P-01/` and `S-01/part1d/`. The smoke test's record was moved to
   `docs/evidence/P-01/smoke/raw/`. review.sh keeps the card's path for real rounds. The lead rules which wins.
4. **Tests live in `docs/evidence/P-01/tools/`**, not `tools/loop/`, so the unchanged Makefile's host-test runs them
   (R136's per-card tools suites). A later card may move them.
5. **Gemini:** not installed. review.sh refuses `gemini` and `both` with an owner-step line. It collects and checks
   the `# file:` list, but no Gemini command line was written, because no `--help` could be quoted.
6. **QEMU blocks by the builder:**
   - needs the two sandbox settings in install.md §5;
   - even then, `decode` (and so `G`) can't run in the sandbox, because traceprinter's license check fails there
     (`~/.qnx` read-denied, which the builder does not propose to change);
   - so blocks stay owner-run, or one unsandboxed command each through the permission prompt (as in T-04b and T-05).
   - Open question for the lead: should WORKFLOW allow the second way? CLAUDE.md's rule says the owner today.
7. **Codex's config** lists 9 trusted project folders, among them the real repository (`audit.md` row 17). review.sh
   runs in `~/breaker/<round>`, with no remote. Observation only.
8. **block-1d.sh's timeout is 3 h.** Under run-block.sh it can start only between 06:00 and 20:39 New York time.
9. **The handoff of this report:** `tools/loop/handoff.sh --mirror <the mirror folder> docs/evidence/P-01/report.md`,
   one unsandboxed command (mirror writes are refused in the sandbox). Its result is in the chat, not here, because it
   runs after this file is committed.

Mistakes this round:
1. **The plan commit a18aa3f failed A5 item 4:** plan.md quoted A5's own absolute-path pattern. My audit's A5 count
   caught it before any other commit. Fixed in 3910163 (not by rewriting history), and made mechanical:
   `test_loop_a5.py`, red on a18aa3f's plan.md, then green (`redgreen-a5.txt`). The red run also caught the new test
   itself spelling the home-folder prefix.
2. **The post-commit hook logged `exit=0` for every sync:** `$?` was read after a `$(date)` substitution. Caught by
   the first draft test run, then fixed (`rc=$?` first).
3. **Two mutants survived run 1** (m23, m24): the harmless-block test could not tell the copy from the original, or
   a closed stdin from the test's own /dev/null. The test was strengthened; both are now caught.
4. **My first owner block was refused by my own run-block.sh,** on two false positives (an inherited refusal message,
   and s01-1b.py's format string). Found by the trial before committing. Fixed in the block and the 1d copy, not in
   the checker.
5. **A slow `grep -E '.{0,1600}…'` over the 381 MB binary** moved to the background without a timeout, against the
   `timeout` rule. Stopped with TaskStop; later reads used byte offsets with `timeout`.
6. **HEAD moved (R218) while a suite was running,** so that suite was run again at the new HEAD before the commit.

Lessons for CLAUDE.md (owner applies):
- A check that searches text for a forbidden pattern must not spell the pattern itself: read it from the guard's own
  source (P-01: the plan quoted A5's pattern and failed A5).
- In bash, take `rc=$?` on the line right after the command; `$(...)` inside a later echo resets `$?` (P-01 hook).
- A text guard over scripts sees messages and format strings too. Try it on the real files before the block is
  committed (P-01 trial: two false positives).

The owner's first step: `install.md` §0 and §1 (the mirror path line and the post-commit hook), then
`S-01/part1d/part1d.md`'s check-first block.
