# P-01 plan (builder, Opus 5.5 / high)

Pre-approved within the card's Scope and Don't list (the card's "Plan approval for this card"): committed, then
started without waiting. Stops only at S1, S2, S3. Read first: CLAUDE.md, docs/CONTEXT.md, docs/WORKFLOW.md,
docs/tasks/S-01.md (R213-R217), docs/tasks/P-01.md.

## Facts found while planning (commands and outputs go in audit.md, item 1)
- F1. `tools/` does not exist at HEAD 0961dcf. host/freeze_check.py's LAB_PATHS and CHECKER_PATHS list Makefile,
  checker, host, target, tests/host, tests/hero, tests/baseline, locks and six docs files; `tools/` is not among them.
  host/src_stamp.py's `tree` compares the prefix its caller names (the Makefile's compiled tree). host/a5-check.sh
  covers every tracked file (clean status, blobs, no absolute paths / login / e-mail). So `tools/loop/` is covered by
  A5's whole-repo items only, like every other tracked file. The full check is item 2's first step.
- F2. **A5 item 4 refuses the Windows profile path form in any tracked file** (its pattern list in host/a5-check.sh,
  `counts abs_path`). The mirror path the card names has that form, so no committed
  script, test, plan or report may spell it. The scripts read the mirror path from `~/.crashlab-loop.conf`
  (`mirror=<path>`, outside the repo) or from `--mirror DIR` (tests). Creating that one-line file is an owner step
  (S2), given in chat, not in a committed file. (Observation for the lead: at HEAD the card itself and several S-01
  files already match A5's absolute-path pattern; counted in audit.md, nothing changed here.)
- F3. The sandbox refuses `socket(AF_UNIX)` (EPERM) and allows writes only under the repo and $TMPDIR. So, inside the
  sandbox: no QEMU monitor socket, no write to the mirror (`/mnt/c/...`), `~/.crashlab-loop.log`,
  `~/.crashlab-loop-state`, `~/breaker/` or `~/s01-scratch/`.
- F4. `codex-cli 0.169.0` is installed and `codex login status` prints "Logged in using ChatGPT". `gemini` is not on
  PATH (owner step: a missing tool).
- F5. `make host-test` already runs every `docs/evidence/*/tools/test_*.py` (R136). The loop's tests go in
  `docs/evidence/P-01/tools/`, so the unchanged Makefile makes them part of the full suite.
- F6. A `git archive HEAD` is about 515 MB, so a sync takes a while: the hook starts lead-sync.sh in the background
  and returns at once.

## Items, in the card's order
1. **Setup audit** -> `audit.md` (table: fact, command, output, or UNVERIFIED). It covers permission mode and sandbox
   from the settings files (read only) and this session's own system message (`/status` is interactive, so it stays
   UNVERIFIED by command), the AF_UNIX test, the writable roots, the CLIs, and who ran QEMU in T-04b, T-04c, T-04d
   and T-05, with file:line quotes I re-check myself.
2. **Auto-mirror.**
   - `tools/loop/lead-sync.sh [--mirror DIR]`: refuses a missing mirror, `/`, an empty path, and a non-empty folder
     with no `MIRROR_COMMIT.txt` (a wrong path never gets wiped). It writes `git archive HEAD` to a tar inside the
     mirror first and wipes only after that succeeds. Then it removes everything at the top level except `_lead/`,
     `_handoff/` and the tar, extracts, deletes the tar and writes `MIRROR_COMMIT.txt` (`%H %s`). Every GIT_*
     variable is unset first, because hooks and the harness set some.
   - `tools/loop/post-commit`: starts lead-sync.sh detached under `timeout 900`, appends to `~/.crashlab-loop.log`
     (a log it can't write is ignored), and always exits 0.
   - Tests (A2), on a scratch mirror under build/p01/: `_lead/` and `_handoff/` hash the same before and after;
     `MIRROR_COMMIT.txt` equals HEAD; old files are gone; each refusal works; the hook exits 0 with the mirror
     missing.
   - Installing the hook: owner step, one command, `install -m 755 tools/loop/post-commit .git/hooks/post-commit`
     (a copy, so later edits need a new install).
3. **Handoff files.**
   - `tools/loop/next.sh [--mirror DIR] [--state FILE]` reads `_lead/NEXT.md`, whose first lines are `number: N` and
     `date: YYYY-MM-DD`. It prints the file, then records N. It refuses a missing or malformed header, and N not
     greater than the last printed one. State goes in `~/.crashlab-loop-state` by default.
   - `tools/loop/handoff.sh [--mirror DIR] [--card ID] [--no-sync] <file>` copies a file from inside the repo to
     `_handoff/<name>`, behind a header (card, HEAD commit, UTC time, source path, source SHA-256), then runs
     lead-sync.sh. The card comes from `docs/evidence/<card>/` or `--card`. Stricter, with a test: it refuses a file
     that holds the home folder's path.
   - Tests (A3), on scratch paths.
4. **Headless reviews.**
   - `tools/loop/review.sh [--dry-run] <round> <commit> <prompt-file> [codex|gemini|both]`. It clones to
     `~/breaker/<round>` (refuses an existing folder) and checks out the commit detached.
   - Codex runs as `codex exec -C <clone> -s workspace-write --cyber-access-program daybreak_blue
     -c model_reasoning_effort="xhigh" --ephemeral -o <raw>/codex-last.txt` (prompt from the file). Every flag is
     quoted from `codex exec --help`; the effort key is quoted from `codex exec --help`'s `-c` text and from the key
     name in `~/.codex/config.toml`.
   - Gemini: the named files only, with flags from `gemini --help`. Since gemini is missing, its line is an owner-step
     line, not a guess.
   - Raw outputs, command lines and CLI versions go to `docs/evidence/reviews/raw/<round>/`.
   - Tests (A4): the dry run prints the lines; a missing CLI and a bad round name or commit are refused.
   - Smoke test: one-line prompt, Codex only, if the permission gate allows the unsandboxed run (network + `~/breaker`);
     otherwise an owner-step line.
5. **Builder-run QEMU blocks.**
   - `tools/loop/run-block.sh [--mirror DIR] [--check-only] <block-file>`. It runs only if the block's SHA-256 is in
     `_lead/APPROVED.txt` (sha256sum format). The block declares `# uses: <path> <sha256>` for each script it calls
     (each hash checked), `# icount-ref: <the -icount value>` and `# icount-var: <key>`.
   - It refuses `sleep=` (or a sleep / nosleep token in an icount value) anywhere in the block or a used file. It
     refuses any `-icount` / `icount=` line whose comma-separated key=value list differs from a declared reference in
     anything but the declared key.
   - It runs `bash <block>` from the repo root, stdin from /dev/null, under the block's `# timeout:` (required), and
     logs.
   - Limit, stated in the report: the check reads source text, so a value assembled in another variable is not
     expanded. The run's own records (`sleep_option=none` lines) stay the after-the-fact check.
   - Tests (A5): unlisted, `sleep=`, an icount change outside the variable, a listed harmless block runs.
   - The carry-over (R217): a new copy, `docs/evidence/S-01/part1d/s01-rr-1d.sh`, of s01-rr-1c.sh, with steps for a
     shift-2 snapshot record, its replay, compare, decode and G, under new names, with its diff and hash, and a block
     file.
   - The sandbox blocks the monitor socket (F3), and CLAUDE.md says QEMU that can't start in the sandbox goes to the
     owner. So I write the settings change that would allow it (`sandbox.network.allowAllUnixSockets` and
     `sandbox.filesystem.allowWrite` entries, names read from the installed Claude Code 2.1.330) and hand the
     carry-over to the owner as one block with hashes (A6). That is an S2 item: listed, and the other items continue.
6. **Workflow text** -> `workflow-amendment.md` (draft only; the lead edits WORKFLOW.md).

Then the report (A8) and stop S3. The suite (`make host-test`, `make hero-test`) runs before every commit, read, then
the commit in a separate step, by explicit path, no trailers. A7 is checked with `git status --porcelain` filtered of
the sandbox's placeholder files (stated as such), and the owner's outside-sandbox `git status`.

## Don't (kept)
No lab, checker, scenario, image, contract, controller, tests/baseline, CLAUDE.md, .claude/ or locks/ edit. No hook
install, no settings change, no login, no push, no real review round. No folder under ~/s01-scratch/ deleted.

## Items 7-9 (R218 amendment, 0284be9; same approval, stop points and Don't list)
Until the hook is installed, the builder checks `TZ=America/New_York date` before each step: at 23:30 it finishes the
step and writes the handoff; at 23:40 it stops.
7. **Hard stop.**
   - `tools/loop/hooks/time-guard.sh`, a PreToolUse hook. The installed Claude Code 2.1.330's hook help text says:
     "Before tool execution ... Input to command is JSON of tool call arguments. Exit code 0 - stdout/stderr not
     shown. Exit code 2 - show stderr to model and block tool call." So the hook exits 2 with "Hard stop 23:40 ET
     (owner rule)" on stderr, from 23:40 to 06:00 New York time. The one exception is a Bash call that runs only
     `tools/loop/handoff.sh` (the command is parsed from the hook's JSON input, and nothing chained is allowed).
   - From 23:30 it exits 0 with the warning as JSON `systemMessage` ("Warning message shown to the user") and
     `hookSpecificOutput.additionalContext` (for the model). Both field names are read from the same binary.
   - Test-only clock: `CRASHLAB_LOOP_NOW` (seconds since the epoch). It is honoured only if
     `CRASHLAB_LOOP_TEST=1`, so a real session can't move its own clock by accident.
   - run-block.sh gets two more checks: it refuses a block whose `# timeout:` would pass the next 23:40 ET, and it
     caps the timeout at the seconds left until then.
   - Tests at fixed times.
8. **Usage guards.**
   - `tools/loop/hooks/compact-stop.sh` (PreCompact; "Exit code 0 - stdout appended as custom compact instructions";
     "Exit code 2 - block compaction"). On an `auto` compaction it writes the stop marker `~/.crashlab-loop-stop` and
     exits 0. time-guard.sh then blocks every tool call except the handoff until the owner removes the marker.
   - next.sh refuses a 13th NEXT on one New York calendar day (`NEXT_DAILY_CAP=12`; each print is logged in the
     state file).
   - Tests for both.
9. **Escalation.**
   - The handoff's "ESCALATE:" line goes in the report template note and in the workflow amendment.
   - The agent definition schema in the binary has `effort` ("Thinking effort: `low`, `medium`, `high`, `max`, or
     an integer"). So `tools/loop/agents/xhigh-fixer.md` is drafted with `model: opus` and `effort: xhigh`, xhigh
     being UNVERIFIED because the schema text doesn't list it. The owner installs it with one command.
- Each hook gets an install line for the owner (a `settings.json` hooks entry, shown, never written by the builder).
