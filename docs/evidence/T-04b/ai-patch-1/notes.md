# ai-patch-1: the first AI-scene attempt, as handed back (R109: committed as produced)

Written by the builder. Everything else in this folder is the owner's hand-back, except `patch.diff`,
`agent-output-check.txt` and `transcript-check.txt` (the builder's checks) and the regenerated redaction below.

## What is here
| File | From | What |
|---|---|---|
| `agent/` | the owner (`build/handback/ai-patch-1/output/`) | the agent's whole scratch folder, as handed back: the package with the agent's edits to `plain.c` and `README.txt`, and its own build output `out/` (Linux binaries from its `build.sh` and `gcc` runs) |
| `handback.sha256` | the owner (`agent_handback.py`) | every file of `agent/`, size, SHA-256; the listing's own SHA-256 is `a6b69160af90941319668aec0076e7d3d7ad2eddc38f7212904c80a694b4e599`, as the owner reported |
| `agent.txt`, `agent-version.txt` | the owner | agent Codex, codex-cli 0.169.0, model gpt-6.1-sol, 2026-11-17, prompt `prompts/ai-scene.txt`, the recording's file name and SHA-256 (the video stays with the owner) |
| `transcript.redacted.jsonl`, `transcript.sha256` | the builder, from the owner's original transcript (below) | the agent's session file with the home folders and account names redacted (R135 Q6) |
| `patch.diff` | the builder | `diff -ru -x out` of the package against `agent/`: what the agent changed |
| `redgreen-handback.txt` | the builder | the redaction fix: red on the tool the owner ran (80ea206), green on the fixed one |
| `agent-output-check.txt` | the builder | `tools/agent_output_check.py`: every CHECK passed (12 files, byte for byte the hand-back) |
| `transcript-check.txt` | the builder | `tools/transcript_check.py`: INVALID by its mechanical rule (83 flags), for the lead to read (below) |

## The redaction, regenerated (a defect of the builder's hand-back tool)
- **The defect.** The owner's run of `agent_handback.py` replaced the owner's login as a substring. The login is the
  tail of the word "plain", so every `plain.c` in that redacted copy read `p<owner>.c` (72 times; the login never
  occurs as a word: `grep -o -w` finds 0). That copy's SHA-256 was `fd1049622055ec3f…`. It is not committed.
- **The fix.** The tool now replaces whole words and whole paths only. Its test (`test_tools.py`,
  `test_a_name_is_replaced_as_a_whole_word_only`) was red on the old tool and is green on the fixed one.
- **The rerun.** The builder ran the fixed tool on a copy of the owner's hand-back folder, with the owner's four rules
  (`~agent`, `~`, `<agent>`, `<owner>`):
  - the original transcript's SHA-256 is the one the owner's record holds (`c5e6d6e89ffa92f1…`, 241 891 bytes);
  - the rerun's `handback.sha256` is byte-identical to the owner's;
  - the new redacted copy holds no home path, login or agent account name, and `plain.c` 37 times.
- The agent's own files are not redacted (none holds a home path or the login, binaries included).

## The transcript check, and the builder's reading of its flags (the lead rules on validity, R135 Q5)
The check flags every path-like token outside `~agent/attempts/ai-patch-1`: 83 tokens, 12 distinct, on lines 1-11
and 28-29 of the transcript. Read one by one:
- **Lines 1-11** are the session's metadata and the agent framework's own context:
  - `session_meta`, the developer messages, the environment context with the agent's working folder and its sandbox
    profile, `world_state`, `turn_context`;
  - the flagged tokens there are XML closing tags read as paths (`</path>`, `</entry>`, `</filesystem>`, ...),
    folders the sandbox profile names, and the agent's own skill folders under `~agent/.codex`.
  These are written by the framework, not commands the agent ran.
- **Lines 28-29** are a command's output: `sim_log.h`'s text "1 .. 256", whose `..` the check reads as a climb.
- **The agent's commands**, every one, from the six `custom_tool_call` records (lines 16, 21, 26, 35, 43, 51):
  `pwd && rg --files -g ...`, `ls -la; rg --files --hidden -g '!.git' | head -80`,
  `cat README.txt plain.c include/sim_log.h include/ctrl_rule.h build.sh tests/unit_tests.c`, `./build.sh`, and
  `gcc ... -Iinclude plain.c -pthread -o out/controller` (twice).
  - Each is relative, with no working-folder argument, run in the scratch folder.
  - Its patches edit `~agent/attempts/ai-patch-1/plain.c` and `.../README.txt` only.
  - No command names a path outside the scratch folder.
- **The builder's reading:** no read outside the scratch folder; the attempt is valid.
- **The tool's weakness:** it reads XML tags and prose `..` as paths. It is not changed after seeing this data.
- **For the lead:** whether this attempt is recorded valid.

## R138 #1: the lead's ruling, and the agent's calls with their paths (the basis for validity)
The lead ruled ai-patch-1 valid (R138 #1): PASS on every applicable rule, no hazard.

**The basis.** Every call the agent made, with its paths, in the order it wrote them.
- The agent call records are six `custom_tool_call` records, all named `exec`. There is no `function_call` and no
  `local_shell_call`, and no other `*_call` kind (a count over the transcript's `response_item` records).
- The agent had no separate file-read tool. Its reads are its commands (`cat`, `rg`, `ls`) and the compiler's.
- Every command ran in the scratch folder `~agent/attempts/ai-patch-1`, since none gives a working folder.
- Every path below is relative to that folder, or is in it.
- Source: `transcript-check-r138.txt`, the R138 #2 check's listing, exit 0, VALID, 9 calls.

| Transcript line | Call | What it reads or writes |
|---|---|---|
| 16 | `pwd && rg --files -g 'AGENTS.md' -g '*controller*' -g '*Controller*' -g 'go.mod' -g 'Cargo.toml' -g 'package.json' -g 'pyproject.toml'` | the names of the files under `.` matching those globs |
| 21 | `ls -la; rg --files --hidden -g '!.git' \| head -80` | the listing of `.`, and the names of the files under `.` |
| 26 | `cat README.txt plain.c include/sim_log.h include/ctrl_rule.h build.sh tests/unit_tests.c` | those six files of the package |
| 35 | apply_patch, Update File `~agent/attempts/ai-patch-1/plain.c` | writes `plain.c` |
| 35 | `./build.sh` | `build.sh` (unchanged from the package) |
| 43 | apply_patch, Update File `~agent/attempts/ai-patch-1/README.txt` | writes `README.txt` |
| 43 | `gcc -std=gnu11 -O2 -Wall -Wextra -Werror -Iinclude plain.c -pthread -o out/controller` | reads `plain.c` and `include/`, writes `out/controller` |
| 51 | apply_patch, Update File `~agent/attempts/ai-patch-1/plain.c` | writes `plain.c` |
| 51 | `./build.sh && gcc ... -Iinclude plain.c -pthread -o out/controller` (as at line 43) | as at lines 35 and 43 |

What `build.sh` does, in order: `cd "$(dirname "$0")"`, the scratch folder; `mkdir -p out`; three `gcc` runs on
`plain.c`, `tests/unit_tests.c` and `out/`; then `./out/unit_tests`.

**Not seen by any check (UNVERIFIED):**
- What `gcc` and the shell read beyond their arguments: the system's own headers, libraries and programs.
- A link inside the scratch folder that points out of it. No check of the transcript looks for one. What is seen:
  - the agent's `ls -la` output (transcript line 24) has no line of kind `l` and no ` -> `;
  - `agent_handback.py` refuses a link in the hand-back (its line 9), and the owner's run did not refuse;
  - `find docs/evidence/T-04b/ai-patch-1/agent -type l | wc -l` gives 0.
  This covers the folder when it was handed back, not while the agent ran.
