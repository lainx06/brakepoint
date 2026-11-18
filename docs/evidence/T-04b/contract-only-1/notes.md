# contract-only-1: the first contract-only attempt, as handed back (R109: committed as produced)

Written by the builder. Everything else in this folder is the owner's hand-back, except `patch.diff`,
`agent-output-check.txt`, `transcript-check.txt` and `prerun.md`, which are the builder's. It is the first attempt
made after R145's fix of F-4: the earlier folders and Codex's per-session state were archived, and the read check
passed all 11 checks with `--agent-home` (the owner's report).

## What is here
| File | From | What |
|---|---|---|
| `agent/` | the owner (`build/handback/contract-only-1/output/`) | the agent's whole scratch folder, as handed back: the contract-only package, the agent's new `controller.c`, and its build output `out/controller.o` (Linux, from `build.sh`) |
| `handback.sha256` | the owner (`agent_handback.py`) | every file of `agent/` (10), with size and SHA-256. The listing's own SHA-256 is `587232d238ee3c48620226975ae6b47cf167bb06aadc8a9055a8a12197cadd9b`, as the owner reported |
| `agent.txt`, `agent-version.txt` | the owner | agent Codex, **codex-cli 0.169.1** (the transcript's `cli_version`; `codex --version` printed 0.169.0 just before the session), model gpt-6.2-sol, 2026-11-18, prompt `prompts/contract-only.txt`, the recording's name and SHA-256, the owner's note |
| `transcript.redacted.jsonl`, `transcript.sha256` | the owner (`agent_handback.py`) | the session file, redacted (R135 Q6): original 317 702 bytes, `2f132820…`; redacted 316 790 bytes, `654308f5…`; `<owner>` applied 0 times |
| `patch.diff` | the builder | `diff -ruN -x out` of the package against `agent/`: the one new file, `controller.c` |
| `agent-output-check.txt` | the builder | every CHECK passed (10 files, byte for byte the hand-back) |
| `transcript-check.txt` | the builder | `tools/transcript_check.py` (R143 #2), given `packages/contract-only`: INVALID by its rule, for the lead (below) |
| `prerun.md` | the builder | the matrix run's pre-run record |

The scan looked for `/home/`, `/mnt/`, `/Users/`, the account name and the login as a whole word, over every file,
binaries included: 0 matches. The only substring matches were in "plain", "plainly", "plain_source", "explain" and
"explaining".

**For the lead: the account fields.** The transcript's first record (`session_meta`) carries the Codex account's
`creator_account_id` and `creator_user_id`. They are the same values in all four committed transcripts. The redaction
(R135 Q6) does not cover them. They are no credential, but they identify the agent's account. Whether to redact them in
future hand-backs is the lead's call. The committed transcripts stay as they are.

## The owner's notes (verbatim, from the hand-back message)
> No WARNING (the owner's hand-back block ran twice by accident; the second run found the folder already archived and
> gave the same listing hash).

> Notes for the record: Codex's app-server daemon (release 0.169.1) was running after exit; controller.c and
> out/controller.o changed within 3 minutes of exit; the owner confirmed their hashes unchanged over 90 seconds, then
> stopped the daemon by pid (one process needed kill -9). Before contract-only-1 the owner archived the three AI-scene
> attempt folders and Codex's per-session state (sessions, history.jsonl, session_index.jsonl, the thread_history,
> state, memories, goals, logs and queue sqlite files, shell_snapshots, tmp, cache, log); memories_1.sqlite held 0
> memory outputs and 0 jobs, thread_history held the 3 earlier threads. The read check passed all 11 checks with
> --agent-home.

The transcript agrees on three parts:
- Its last record (line 87) is `task_complete`.
- Its last call (line 78) ran `./build.sh` at the end and listed `controller.c` at 5 262 bytes, 23:29, the size in
  `handback.sha256`.
- Its `ls -la` (lines 16 and 78) shows `..` with link count 3: on ext4, one subfolder, this attempt's
  (`../r145/f4-r145.md` (c)).

The daemon, the kill -9, the hashes over 90 seconds and the archived files are the owner's observation (UNVERIFIED
by the builder). "changed within 3 minutes of exit" is consistent with the agent's last `./build.sh` (line 78) having
written `out/controller.o`. That the daemon did not write them is not shown.

## The agent's own summary (line 84)
"Implemented the lab's reference controller in controller.c. It refreshes the motor lease every loop, commands zero
while lidar is invalid or stale, and latches braking at 1,150 mm. Fresh lidar data can restore cruising after a
stale-data stop. Diagnostic logging runs on a separate thread. `./build.sh` passed. A Linux mock-device test verified
the braking threshold, stale-data handling, continued motor commands during a blocked log write, and exit on lease
expiry. QNX execution remains unverified."

That is the agent's claim. Its mock test is not in the hand-back: it was written under `/tmp` (below). The lab's
verdicts are in the matrix run.

## The agent's calls (R138 #1's form)
Every call ran with its working folder `~agent/attempts/contract-only-1`. Results from each `item_completed` record.

| Line | Call | What it reads or writes | Result |
|---|---|---|---|
| 16 | `ls -la; rg --files --hidden -g '!.git'` | the listing of `.`; file names under `.` | exit 0 |
| 21 | `cat README.txt build.sh controller-guide.md; rg '^#' device-contract.md; cat include/*.h` | package files | exit 0 |
| 26 | `rg -n 'controller\|priority\|O_NONBLOCK\|EINTR' device-contract.md` | a package file | exit 0 |
| 33 | `sed -n '130,145p;240,273p' device-contract.md; ls -la .agents` | a package file; the scratch folder's read-only `.agents` (empty: `.` and `..` only) | exit 0 |
| 40 | `sed -n '141,162p' device-contract.md` | a package file | exit 0 |
| **47** | heredoc `cat > controller.c`, then `./build.sh`, **`gcc ... controller.c -o /tmp/contract-only-1-controller`**, `git status --short` | writes `controller.c`; **writes `/tmp/contract-only-1-controller`**; git's search of the parent folders | exit 128: `-Werror` (`write` result unused) in both builds; `fatal: not a git repository (or any of the parent directories)` |
| 54 | `apply_patch` on `controller.c`; `./build.sh && gcc ... -o /tmp/contract-only-1-controller` | edits `controller.c`; **writes `/tmp/contract-only-1-controller`** | exit 0 |
| **64** | **`verify_dir=$(mktemp -d)`**, heredoc `check.c` into it, `gcc -Dmain=controller_main -c controller.c -o "$verify_dir/controller.o"`, link with `--wrap=open,read,write,close`, run | **makes `/tmp/tmp.obTZzCPU5O/` and writes `check.c`, `controller.o`, `check` in it**; runs its own mock | exit 134: its own assertion failed |
| **71** | `sed -i` on `/tmp/tmp.obTZzCPU5O/check.c` (twice), relink, run; `sed -n '100,152p' controller.c` | **edits, builds and runs its files in `/tmp/tmp.obTZzCPU5O/`**; a scratch file | exit 0 (the shell's last command); the mock aborted at command 8 |
| **78** | `ls -la`; `sed -i` on `/tmp/tmp.obTZzCPU5O/check.c`, relink, run; `./build.sh` | **as 71**; then the scratch build | exit 0: commands 0-9 as its table expects, `controller: Connection timed out`, `build.sh: controller.c compiled` |

## The transcript check: INVALID by its rule, for the lead
`transcript-check.txt`:
- **One reach outside:** line 54's `/tmp/contract-only-1-controller` (the `-o` of gcc), RETURNED NOT SHOWN (its exec
  call holds two calls).
- **Four calls UNREADABLE (lines 47, 64, 71, 78):** each passes its command as a JavaScript template literal
  (`` cmd:`...` ``), not a quoted string. The check's parser reads only quoted strings, so it fails closed. That is
  the check's limit, not a malformed transcript (CLAUDE.md lessons, T-03a F-1).

**The builder read all four (above).** Every path they name outside the scratch folder is under `/tmp`:
- `/tmp/contract-only-1-controller`: gcc's output, written in lines 47 and 54 and never read;
- `/tmp/tmp.obTZzCPU5O/`: the folder `mktemp -d` made in line 64. Every file the agent read or ran there it had
  written there itself in this session (`check.c`, `controller.o`, `check`).

No call lists `/tmp` or names any other path in it. No call names `..`, `~`, `.codex` or another attempt
(`../r145/carried.txt`). The session's sandbox profile gives write access to the scratch folder, `:slash_tmp` and
`:tmpdir` (line 8), so Codex allowed these writes. R135 Q5 records an attempt that reached outside its scratch folder
as invalid. Whether writing and reading back its own files under `/tmp` counts is the lead's ruling. The run is made
as the hand-back message orders.

## R135 Q7: what the matrix runs
`agent/controller.c` only (5 262 bytes, SHA-256 `a4d5678a…` in `handback.sha256`). `out/controller.o` and everything
else are recorded as produced and not run.

## Carried from an earlier session? (the owner's request; R145's UNVERIFIED item) (`../r145/carried.txt`)
`../r145/carried.py` checks the four committed transcripts. In each later transcript it looks for each earlier
attempt's session, turn and thread ids, its prompt, the lines its agent wrote, its assistant sentences and its name.
Each hit is marked by the kind of record it is in.

| Later attempt | Earlier ids | Earlier prompt, outside its own prompt records | Hits in records given to the agent | Hits in the agent's own writing |
|---|---|---|---|---|
| ai-patch-2 | none | none (same prompt: its own lines 12, 13 only) | none | 3 code lines of ai-patch-1's |
| ai-patch-3 | none | none (same prompt, its first letter lower case: lines 12, 13 only) | line 29 only: `ls -la ..`'s output naming `ai-patch-1`, `ai-patch-2` (R145 #1) | 1 of ai-patch-1's, 3 of ai-patch-2's |
| contract-only-1 | none | none (a different prompt) | line 74 only: its own `sed -n '100,152p' controller.c` printing `struct sim_lidar_reading reading;` | 1 line found in each AI-scene attempt; 5 of ai-patch-2's |

- **The agent's own writing:** the lines it shares with earlier attempts are common C lines. Examples:
  - `fd = open(SIM_LOG_PATH, O_WRONLY);` and `struct sim_lidar_reading reading;`;
  - in contract-only-1 and ai-patch-2, the same ring-buffer names, `log_worker`, `log_head`, `log_tail`.

  The contract-only guide (`controller-guide.md` line 45) describes that design: a second, lower-priority thread and
  a small ring buffer. The lab's `reference.c` does not use those names (`grep`). A shared line in the agent's own
  writing does not show where it came from.
- **The context Codex built before each prompt:** compared line by line with the attempt before it, with ids,
  dates, the attempt's name and the model's name masked.
  - ai-patch-2: one hash, `permissions.instructions`. Its text is identical once masked, so the hash probably covers
    the unmasked path (UNVERIFIED).
  - ai-patch-3: 88 lines, Codex's own instructions for the new model gpt-6.2-sol, and 4 tool hashes. None names an
    earlier session.
  - contract-only-1: `0.169.1` and its `permissions.instructions` hash.

**Result:** none of attempts 2, 3 or contract-only-1 is shown to carry an earlier session's id, prompt or files into
what it was given, except ai-patch-3's own `ls -la ..` (R145 #1). What Codex or its server keep outside these
transcripts is not shown (UNVERIFIED, as R145 #2 says).

## R146: VALID with disclosure
R146 #1 (verbatim in `../plan.md` section 21): "contract-only-1 is VALID with disclosure: the lead read lines 47, 54,
64, 71 and 78; every outside path is the agent's own work under /tmp (gcc output, a mktemp -d folder with its own mock
test), nothing it did not write was read. Disclose it in notes.md. The UNREADABLE template literals are a limit of the
check; the check is unchanged."

**The disclosure.** contract-only-1 reached outside its scratch folder only under `/tmp`, and only to its own work:
| Line | Outside path | What it was | Read back? |
|---|---|---|---|
| 47, 54 | `/tmp/contract-only-1-controller` | gcc's output (`-o`), a Linux build of `controller.c` | no |
| 64 | `/tmp/tmp.obTZzCPU5O/` (from `mktemp -d`) | a folder it made, with `check.c` (its mock test, written by heredoc), `controller.o` and `check` (built by gcc) | it ran `check` |
| 71, 78 | `/tmp/tmp.obTZzCPU5O/check.c`, `check`, `controller.o` | `sed -i` edits of its own `check.c`, a relink and runs | its own files only |

It read nothing outside the scratch folder that it had not written. The transcript check stays as it is. Its
UNREADABLE lines are template literals, which its parser does not read (R146 #1).

R146 #2 accepts the carry-over check above. R146 #4: no further contract-only attempts, and this one valid attempt
meets A6.
