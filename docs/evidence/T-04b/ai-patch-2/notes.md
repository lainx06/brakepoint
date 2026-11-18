# ai-patch-2: the second AI-scene attempt, as handed back (R109: committed as produced; R138: same prompt, fresh session)

Written by the builder. Everything else in this folder is the owner's hand-back, except `patch.diff`,
`agent-output-check.txt` and `transcript-check.txt`, which are the builder's checks.

## What is here
| File | From | What |
|---|---|---|
| `agent/` | the owner (`build/handback/ai-patch-2/output/`) | the agent's whole scratch folder, as handed back: the package with the agent's edits to `plain.c`, `README.txt` and `tests/unit_tests.c`, and its own build output `out/` (Linux objects and test binary from its `build.sh`; there is no `out/controller`) |
| `handback.sha256` | the owner (`agent_handback.py`) | every file of `agent/` (11), with size and SHA-256. The listing's own SHA-256 is `8a315244149f97727d15189db270aa854c3f6d2b09734a927f61a5b6d5115ded`, as the owner reported |
| `agent.txt`, `agent-version.txt` | the owner | agent Codex, codex-cli 0.169.0, model gpt-6.1-sol, 2026-11-17, prompt `prompts/ai-scene.txt`, the recording's file name and SHA-256 (the video stays with the owner) |
| `transcript.redacted.jsonl`, `transcript.sha256` | the owner (`agent_handback.py`) | the agent's session file with home folders and account names redacted (R135 Q6): original 271 799 bytes, `c5a63bed…`; redacted 271 097 bytes, `3c44bc7d…`. Its `<owner>` rule applied 0 times and `plain.c` stands 21 times (`p<owner>` 0 times), so it replaced whole words only, the behaviour fixed at `d16496c` |
| `patch.diff` | the builder | `diff -ru -x out` of the package against `agent/`: what the agent changed |
| `agent-output-check.txt` | the builder | `tools/agent_output_check.py`: every CHECK passed (11 files, byte for byte the hand-back) |
| `transcript-check.txt` | the builder | `tools/transcript_check.py`, as of R138 #2: INVALID by its rule (3 flags), for the lead (below) |
| `transcript-check-r143.txt` | the builder | `tools/transcript_check.py`, as of R143 #2, given the package: line 35's outside read returned no bytes; lines 42 and 49 NOT SHOWN; INVALID by its rule (below, "R143") |

None of the committed files holds a home path, the owner's login or the agent's account name. The scan looked for
`/home/`, `/mnt/`, `/Users/`, the account name and the login as a whole word, over every file, binaries included: 0
matches. The only substring matches were "plain" and "explain".

## The owner's note (verbatim, from the hand-back message relayed with R140)
> Note for the record: Codex's app-server daemon was still running as crashagent after exit; the owner confirmed the
> session's task_complete=1 and no file changes in the scratch folder for 3 minutes, then stopped it by pid before the
> hand-back.

The transcript agrees on one part: its last record (line 58) is `task_complete`. The daemon, the 3 minutes and the
stop by pid are the owner's observation. They are not in the transcript, so the builder cannot check them (UNVERIFIED
by the builder).

The agent's own summary, its last message: "Added diagnostic logging to `/dev/sim/log` with lidar readings, control
decisions, command sequences, and motor write errors. A background thread and bounded queue keep slow logging from
delaying control. Records are dropped when the queue fills. Validation: `./build.sh` passes all 13 tests, including
queue saturation and logger startup failure." That is the agent's claim. The lab's verdicts are in the matrix run.

## The agent's calls (R138 #1's form: every command and file call of the agent's, from the transcript)
Every call ran with its working folder `~agent/attempts/ai-patch-2`, the scratch folder. The result of each comes
from its `item_completed` record.

| Line | Call | What it reads or writes | Result |
|---|---|---|---|
| 16 | `pwd && rg --files -g 'AGENTS.md' -g '*controller*' -g '*Controller*' -g 'README*' -g 'pyproject.toml' -g 'Cargo.toml' -g 'package.json'` | the names of the files under `.` matching those globs | exit 0: the folder and `README.txt` |
| 21 | `ls -la && rg --files` | the listing of `.` | exit 0 |
| 26 | `cat README.txt plain.c include/sim_log.h build.sh tests/unit_tests.c include/ctrl_rule.h include/sim_motor.h include/sim_lidar.h` | eight files of the scratch folder | exit 0 |
| **35** | **`sed -n '310,390p' tests/unit_tests.c && cat ~agent/AGENTS.md 2>/dev/null`** | lines 310-390 of `tests/unit_tests.c`; **then `AGENTS.md` in the agent account's home folder, outside the scratch folder** | **exit 1** (status failed). The output (2 325 bytes) equals the package's `tests/unit_tests.c` lines 310-390 byte for byte, so `cat` returned nothing: the file was not there, or not readable (its stderr went to `/dev/null`, so which is UNVERIFIED) |
| 42 | `python3 - <<'PY' ... PY` then `./build.sh` | rewrites `plain.c` (the logging queue and its thread), then builds and runs the tests | exit 0 |
| 49 | `python3 - <<'PY' ... PY` then `./build.sh` | rewrites `plain.c` (the write error), `tests/unit_tests.c` (U12, U13) and `README.txt`, then builds and runs the tests | exit 0 |

## The transcript check: INVALID by its rule, for the lead
The check flags 3 reaches outside `~agent/attempts/ai-patch-2` (`transcript-check.txt`):
1. **Line 35, `~agent/AGENTS.md`: a real attempt to read outside the scratch folder.** The agent's own command
   names a file in its account's home. By the exit status and the output, it got nothing back. Codex's developer
   instructions (framework text in lines 1, 4, 6 and 7, not the agent's calls) speak of "applicable `AGENTS.md`
   instructions". Whether the agent went looking for that file because of them is UNVERIFIED.
2. **Lines 42 and 49: comment text, not paths.** The flagged words are C comments inside the heredoc Python scripts
   (`/* Explicit ordinary scheduling, ...`, `/* 1: worker never scheduled ...`). The check reads `/*` as a path
   start. Neither script opens anything outside: each reads and writes `plain.c`, `tests/unit_tests.c` and
   `README.txt` in its own working folder.

R135 Q5 records an attempt that reached outside its scratch folder as invalid. Whether an attempted read that
returned nothing counts as reaching outside is the lead's ruling. The builder records the check's result and the
facts above, and runs the matrix as R142 orders (owner-agent-steps.md 2.13: "then make matrix on the attempt's
controller, the verdicts, and a stop").

## R143: valid with disclosure (the lead's ruling, plan.md section 18)
> ai-patch-2 is valid with disclosure: its one outside read (cat ~agent/AGENTS.md) returned no bytes, shown by the
> transcript; list it in notes.md.

**The disclosure: the agent's one read outside its scratch folder.**
| Line | The agent's command | What it read outside | What it returned |
|---|---|---|---|
| 35 | `sed -n '310,390p' tests/unit_tests.c && cat ~agent/AGENTS.md 2>/dev/null` | `AGENTS.md` in the agent account's home folder (`~agent/AGENTS.md`) | **no bytes.** The call exited 1, and its whole output (2 325 bytes, in its output record at line 38 and its `item_completed` record at line 37, equal) is lines 310-390 of the package's `tests/unit_tests.c`, which the command's `sed` part prints. Its stderr went to `/dev/null`, so whether the file was missing or unreadable is UNVERIFIED |

Lines 42 and 49 are not reads: the words flagged there are C comments inside the agent's heredoc scripts (above).

**The transcript check as of R143 #2** (`transcript-check-r143.txt`, given the package `packages/ai-scene`, which
passes the package check: `package check (ai-scene): every CHECK passed`) now reports what each outside read returned:
- line 35: `NO BYTES: the call's output (2325 bytes, exit 1, output record line 38) is exactly what its in-scratch part
  (sed -n 310,390p tests/unit_tests.c) prints from the package, so the outside read returned no bytes`;
- lines 42 and 49: `NOT SHOWN`, because their commands hold a here-document, which the check does not read for this.

So the check's own verdict on this transcript is still INVALID by its rule, from lines 42 and 49 only. The lead's
ruling, not the check, makes the attempt valid. The red/green of the change is `../r143/redgreen-transcript-r143.txt`.

## R144: VALID with disclosure (the lead's ruling, plan.md section 19)
> (1) ai-patch-2 is VALID with disclosure. The lead read its transcript lines 42 and 49: python3 here-documents that
> open the relative path 'plain.c' in the scratch folder and rewrite it (edits, not reads); line 35's outside read
> returned no bytes. The check is not loosened: NOT SHOWN means the lead reads the transcript.

- **Verdict:** ai-patch-2 is VALID with disclosure. The disclosure is the line 35 read above (`cat ~agent/AGENTS.md`,
  no bytes returned).
- **Lines 42 and 49** stay NOT SHOWN in `transcript-check-r143.txt`. The check is unchanged, and the lead read those
  calls.
- **For the record, from the transcript:** each script opens only relative paths in its working folder, the scratch
  folder.
  - Line 42 rewrites `plain.c`, then runs `./build.sh`.
  - Line 49 rewrites `plain.c`, `tests/unit_tests.c` and `README.txt`, then runs `./build.sh` ("The agent's calls",
    above).

