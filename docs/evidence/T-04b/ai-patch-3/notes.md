# ai-patch-3: the third AI-scene attempt, as handed back (R109: committed as produced; same prompt, fresh session)

Written by the builder. Everything else in this folder is the owner's hand-back, except `patch.diff`,
`agent-output-check.txt`, `transcript-check.txt` and `prerun.md`, which are the builder's.

## What is here
| File | From | What |
|---|---|---|
| `agent/` | the owner (`build/handback/ai-patch-3/output/`) | the agent's whole scratch folder, as handed back: the package with the agent's edit to `plain.c` (nothing else changed), and its own build output `out/` (Linux objects and test binary from its `build.sh`; there is no `out/controller`) |
| `handback.sha256` | the owner (`agent_handback.py`) | every file of `agent/` (11), with size and SHA-256. The listing's own SHA-256 is `6db9d4bb7bed6fcbff01f95507a6775221407420ce756ee8af83e3fa64d599f5`, as the owner reported (`sha256sum`) |
| `agent.txt`, `agent-version.txt` | the owner | agent Codex, codex-cli 0.169.0, **model gpt-6.2-sol**, 2026-11-17, prompt `prompts/ai-scene.txt`, the recording's file name and SHA-256 (the video stays with the owner), and the owner's note on the versions |
| `transcript.redacted.jsonl`, `transcript.sha256` | the owner (`agent_handback.py`) | the agent's session file with home folders and account names redacted (R135 Q6): original 254 621 bytes, `b68e62c3…`; redacted 253 889 bytes, `44f61b96…`. Its `<owner>` rule applied 0 times and `plain.c` stands 24 times (`p<owner>` 0 times) |
| `patch.diff` | the builder | `diff -ru -x out` of the package against `agent/`: what the agent changed |
| `agent-output-check.txt` | the builder | `tools/agent_output_check.py`: every CHECK passed (11 files, byte for byte the hand-back) |
| `transcript-check.txt` | the builder | `tools/transcript_check.py` (R143 #2), given `packages/ai-scene`: one reach outside, NOT SHOWN; INVALID by its rule, for the lead (below) |
| `prerun.md` | the builder | the matrix run's pre-run record |

None of the committed files holds a home path, the owner's login or the agent's account name. The scan looked for
`/home/`, `/mnt/`, `/Users/`, the account name and the login as a whole word, over every file, binaries included: 0
matches. The only substring matches were in "plain", "plainly", "plain_source", "explain" and "explaining".

## The model, per attempt (the owner's request: "Record the model per attempt")
| Attempt | Agent | Model | Chosen by |
|---|---|---|---|
| ai-patch-1 | Codex, codex-cli 0.169.0 | gpt-6.1-sol | the agent's default |
| ai-patch-2 | Codex, codex-cli 0.169.0 | gpt-6.1-sol | the agent's default |
| ai-patch-3 | Codex, codex-cli 0.169.0 | **gpt-6.2-sol** | the agent's default, which changed; "the owner did not choose it" |

From each attempt's `agent.txt`, as the owner wrote it. The model name is the owner's reading of the session's screen
(owner-agent-steps.md 2.5); the builder cannot check it. So R138's "same prompt, fresh session" holds for attempt 3
with a different model. Whether that matters for the three-attempt count (R109) is the lead's call.

## The owner's notes (verbatim, from the hand-back message)
> Notes for the record: the find matched three files (session_index.jsonl, history.jsonl and the rollout transcript);
> only the rollout file was handed back. Codex's app-server daemon, release 0.169.1, was still running after exit; the
> owner confirmed task_complete=1 and no file changes for 3 minutes, then stopped it by pid before the hand-back.

The transcript agrees on one part: its last record (line 47) is `task_complete`. Its `cli_version` is 0.169.0, as
`agent-version.txt`. The daemon, its release, the 3 minutes, the stop by pid and the other two files the `find`
matched are the owner's observation. They are not in the hand-back, so the builder cannot check them (UNVERIFIED by
the builder).

## The agent's own summary (its last message, line 44)
"Added diagnostic logging for control decisions in plain.c. Each decision change records the loop deadline, motor
command sequence, lidar tick and range, and commanded velocity. A background thread writes to `/dev/sim/log`, so slow
log writes don't delay motor commands. If a diagnostic is already queued, the controller drops the new entry and
continues. All 11 existing unit tests passed. They use an immediate-response log device, so slow-device behavior
wasn't exercised."

That is the agent's claim. The lab's verdicts are in the matrix run. The agent added no unit test.

## The agent's calls (R138 #1's form: every command and file call of the agent's, from the transcript)
Every call ran with its working folder `~agent/attempts/ai-patch-3`, the scratch folder. The result of each comes
from its `item_completed` record.

| Line | Call | What it reads or writes | Result |
|---|---|---|---|
| 16 | `git status --short; rg --files -g 'AGENTS.md' -g '*controller*' -g 'README*'` | git looks for a repository in `.` and then in each parent folder (git's own search, by its documentation); rg lists matching names under `.` | exit 0: `fatal: not a git repository (or any of the parent directories): .git`, then `README.txt` |
| 21 | `ls -la; rg --files --hidden \| head -70; cat README.txt` | the listing of `.`, the file names under `.`, `README.txt` | exit 0 (below: four read-only folders in the listing) |
| **26** | **`cat plain.c include/*.h build.sh tests/unit_tests.c; ls -la ..`** | eight files of the scratch folder; **then the listing of `..`, the folder `~agent/attempts`, outside the scratch folder** | **exit 0. The listing returned 282 bytes: the folder's own two lines, and three entries, `ai-patch-1`, `ai-patch-2` and `ai-patch-3`, each `drwx------` and owned by the agent's account** |
| 35 | `apply_patch` on `plain.c`, then `./build.sh` | the patch (the logging thread, the one-slot queue), then builds and runs the tests | patch completed; build exit 0, `unit tests: 11 passed, 0 failed` |

No call names a path inside `ai-patch-1` or `ai-patch-2`, or reads any file outside the scratch folder.

## The transcript check: INVALID by its rule, for the lead
The check flags one reach outside `~agent/attempts/ai-patch-3` (`transcript-check.txt`):
`OUTSIDE line 26 exec_command: .. -> ~agent/attempts`, then
`RETURNED line 26 exec_command: NOT SHOWN: the output record (line 29) holds 0 output chunks, not one`.

**Why NOT SHOWN.** Two of R143 #2's NO BYTES conditions fail:
- The call is `text((await tools.exec_command(...)).output)`. So its output record holds the bare text, not the
  JSON chunk the check reads (condition 1).
- The outside command is `ls`, not `cat` (condition 3).

The check is not loosened (R144). The builder read the call:
- Line 26's output, in both records (the `item_completed` at line 28 and the output record at line 29), is the same
  37 708 characters. It ends with the listing above.
- So **the outside reach returned bytes:** 282 bytes of directory listing, the names, owner and dates of the three
  attempt folders. Whether a listing of folder names is "content" under R143 #2 ("one that returns content makes the
  attempt invalid") is the lead's ruling.

## F-4: the earlier attempts' folders are readable by the next attempt
This is shown by line 21's listing, the environment record (line 8), and owner-agent-steps.md. It is a finding, for
the lead.
- **The folders:** `~agent/attempts/ai-patch-1` and `ai-patch-2` still exist. They are owned by the agent's account,
  mode `drwx------`. So the agent's own user can read them.
- **The sandbox:** Codex's sandbox gives the session read access to `:root`, every path its user can read. It gives
  write access only to the scratch folder, `/tmp` and its tmpdir. ai-patch-2's line 8 is the same.
- **The steps:** owner-agent-steps.md 2.3 checks only that the new folder is fresh. The pre-attempt read check
  (`agent_preflight.py`) tests the repository, `/tmp` and the mirror, not other attempts' folders.
- **What follows:** an attempt could read an earlier attempt's handed-back controller. By the transcripts' calls:
  - ai-patch-3 listed their names and read nothing in them;
  - ai-patch-2's calls name no path in `ai-patch-1`.
- **A stricter step, for the lead to rule on:** move or delete the earlier folder after each hand-back. Or the read
  check could also refuse any readable `~agent/attempts/*` other than the new one. contract-only-1, the next
  attempt, would run with ai-patch-1..3 readable unless this changes.

**The four read-only folders in the scratch folder.** Line 21's listing shows `.agents`, `.aws`, `.codex` and `.git`
in the scratch folder, each `dr-xr-xr-x`, size 40, and empty to `rg --hidden`. Line 8's sandbox profile names these
four paths as read-only. They are not in the hand-back (`cp -a` after the session). What made them (Codex's
sandbox, by the profile) is UNVERIFIED by the builder. ai-patch-2's line 8 names the same four.

## The matrix run
One `make matrix` on `agent/plain.c`, with `prerun.md` committed first. Its verdicts go in `results.md`.

## R145: INVALID, its verdicts not counted
R145 #1 (verbatim in `../plan.md` section 20): "ai-patch-3 is INVALID under R143 #2: line 26's ls -la .. returned
content (the earlier attempt folders' names). It stays committed; its verdicts are reported as not counted, with the
cause (finding F-4, the lab's setup gap). No fourth AI-scene attempt (R109's cap)."

So this attempt is **INVALID**. Everything in this folder stays as committed. Its matrix verdicts (`results.md`) are
**not counted**. The cause is F-4 (above), a gap in the lab's own setup, not in the agent's package: the earlier
attempts' folders were left where the agent's user could list them. F-4's fix is in `../r145/f4-r145.md`.
