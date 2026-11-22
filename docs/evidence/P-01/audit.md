# P-01 item 1: setup audit (A1)

Read only. The commands and their full outputs are in `audit-commands.txt` (sha256 1ca52263...), written by
`audit.sh` (sha256 e28f5acb...), run as `bash build/p01/audit.sh > build/p01/audit-commands.txt` in the builder's
sandbox at HEAD a18aa3f on 2026-11-22T00:14:31Z. In both files the home folder is `~` and the Windows profile folder
is `<windows-profile>` (A5 item 4).

## How this builder session runs commands
| # | Fact | Command (in audit-commands.txt) | Output | Status |
|---|---|---|---|---|
| 1 | The sandbox is on for this project, and sandboxed Bash still needs approval | `cat .claude/settings.local.json` | `"sandbox": {"enabled": true, "autoAllowBashIfSandboxed": false}` | shown |
| 2 | Project deny rules include `Edit(./.claude/**)`, `Edit(./CLAUDE.md)`, `Edit(./tests/baseline/**)`, `Bash(git push:*)`, `Bash(sudo:*)`, `Bash(curl:*)`, `Bash(wget:*)`, `Bash(pkill:*)`, and Read of `.env`, `~/.ssh`, `~/.aws`, `~/.qnx` | `cat .claude/settings.json` | as quoted | shown |
| 3 | User settings: model `opus`, Opus 5.5 effort `high`, empty commit attribution; no `permissions` and no `sandbox` key | `cat ~/.claude/settings.json` | as quoted | shown |
| 4 | Claude Code version | `claude --version` | `2.1.330 (Claude Code)` | shown |
| 5 | Permission mode: auto mode | none: this session's system message says "auto mode is active"; no settings file sets `defaultMode` | (no command output) | UNVERIFIED by command |
| 6 | `/status` output | `/status` is an interactive command; the builder can't run it | none | UNVERIFIED |
| 7 | A Unix socket can't be created in the sandbox | `python3 -c '... socket(AF_UNIX) ...'` (twice; also with a bind under $TMPDIR) | `PermissionError: [Errno 1] Operation not permitted`, exit 1 | shown |
| 8 | Writes outside the repo are refused: the mirror, `~/` (the loop's state, conf and log files), `~/s01-scratch/`, `~/breaker/` | `: > <path>` probes | `Read-only file system`, exit 1, for each of the four; `build/p01/.probe` created, exit 0 | shown |
| 9 | No KVM device in the sandbox | `ls -l /dev/kvm` | `No such file or directory` | shown (KVM is unusable on this machine anyway: T-01 ruling R24) |
| 10 | Resources | `nproc; free -g; df -h --output=avail .` | 10 CPUs, 19 GB total memory (17 available), 920G free | shown |
| 11 | The sandbox's network allowlist for this session | none (not in any settings file read) | none | UNVERIFIED |
| 12 | Sandbox setting names exist in this Claude Code: `sandbox.network.allowAllUnixSockets` ("If true, allow all Unix sockets ... On Linux this also unblocks VM sockets"), `sandbox.network.allowUnixSockets` ("macOS only ... Ignored on Linux"), `sandbox.filesystem.allowWrite` ("Additional paths to allow writing within the sandbox") | `grep -a -o` over the installed binary (planning session, not in audit.sh) | the quoted descriptions | shown in the planning session; UNVERIFIED that they take effect as described |

Consequence: inside the sandbox the builder can't start QEMU with a `-monitor unix:` socket, can't write the mirror,
`~/.crashlab-loop-*`, `~/s01-scratch/` or `~/breaker/`. Each of those is either an unsandboxed command (approved one
at a time through the permission gate) or an owner step.

## The review CLIs
| # | Fact | Command | Output | Status |
|---|---|---|---|---|
| 13 | Codex is installed | `command -v codex; codex --version` | `~/.nvm/versions/node/v22.23.5/bin/codex`, `codex-cli 0.169.0` | shown |
| 14 | Codex is logged in | `codex login status` | `Logged in using ChatGPT` | shown (read in the sandbox; not tried with the network) |
| 15 | Codex defaults | `grep -E '^(model\|model_reasoning_effort\|daybreak) *=' ~/.codex/config.toml` | `model = "gpt-6-sol"`, `model_reasoning_effort = "xhigh"`, `daybreak = true` | shown (key names and these three values only; nothing else in the file was printed) |
| 16 | Gemini is not installed | `command -v gemini; ls -d ~/.gemini` | `gemini: not on PATH`; no `~/.gemini` | shown: an owner step (S2) |
| 17 | Codex's config lists 9 trusted project folders, including the real repository and earlier `/tmp/codex-*` clones | `grep -c '^\[projects\.' ~/.codex/config.toml` (count); the planning session listed the names | `9` | shown; an observation for the lead (WORKFLOW: Codex in a throwaway clone) |

## Who ran QEMU in T-04b, T-04c, T-04d and T-05 (committed evidence)
A search agent found the lines; each was re-read with `sed -n` (audit-commands.txt, last section).

| Card | Who | How | Quote |
|---|---|---|---|
| T-04b | the builder | outside the sandbox, one approved command per run (`make matrix`, `make lab`, `make sim` under `timeout --kill-after=30 1500`, in the background) | plan.md:93 "It runs outside the sandbox, one approved prompt per"; report.md:96-97 "under `timeout --kill-after=30 1500`, outside the sandbox"; report.md:113 "owner ran: Codex ... (R111; the builder never ran it)" |
| T-04c | the owner | in a plain shell outside the sandbox (`make lab`, `make sim`) | lab-sim-prerun.md:3 "The owner runs them outside the sandbox (QEMU cannot start inside it)"; report.md:4-5 "the builder ran no QEMU" |
| T-04d | the owner | in a plain shell outside the sandbox (trial `make lab`; scope 2 lab, sim, two matrices) | prerun-scope2.md:7 "The owner runs them outside the sandbox"; report.md:12-14 "every QEMU run ... The builder ran no QEMU" |
| T-05 | the builder | outside the sandbox, one approved command each, in the background under `timeout` (`make lab` trials 1 and 2, `make sim`) | plan.md:613-615 "Exact unsandboxed commands / One approved prompt each"; stop-u1.md:7-8 "(outside the sandbox, one approved"; report.md:117 |

- No committed file names the tool option the builder used for those unsandboxed runs (`grep -rln
  dangerouslyDisableSandbox docs/` finds nothing). How each T-04b and T-05 approval was given (a prompt answered by
  the owner, or a rule) is UNVERIFIED.
- S-01 (not asked; from S-01's report and R213-R217): the owner ran every QEMU block.

## Item 2's path check
| # | Fact | Command | Output | Status |
|---|---|---|---|---|
| 18 | `tools/` is not a lab or checker path for the freeze check | `sed -n 46,49p host/freeze_check.py` | LAB_PATHS and CHECKER_PATHS as quoted; no `tools` | shown |
| 19 | src_stamp's `tree` is used only for the compiled tree | `grep -n 'src_stamp.py tree' Makefile host/*.sh` | Makefile:153 only | shown |
| 20 | No host, checker, Makefile or verify.sh line names `tools/` except the per-card `docs/evidence/*/tools` suites | `grep -rn 'tools/' ...` | nothing (exit 1) | shown |
| 21 | `tools/` does not exist at HEAD | `git ls-tree --name-only HEAD` | no `tools` | shown |
| 22 | A5 covers every tracked file, so `tools/loop/` too (clean status, blobs equal HEAD, no absolute path, home, login or e-mail) | host/a5-check.sh items 1, 1b, 4 (read) | n/a | shown by reading |

Result: no freeze, A5 or src-stamp check stops `tools/loop/`, so no S1 stop. A5 item 4 does apply, and that shapes
item 2: the mirror path is never written in a committed file (plan F2).

## Observation for the lead: A5 item 4 at HEAD
`git ls-files -z | xargs -0 grep -c -IE -e "$PAT"` (with A5's own abs_path pattern read from host/a5-check.sh) lists
11 files with hits. A5 skips host/a5-check.sh itself, and host/a5-exemptions.txt covers the three T-04b notes. That
leaves 7 files, docs/tasks/P-01.md (1 line) and six S-01 files (54 lines in all), so a5-check (run outside the sandbox) would report FAIL on item 4 at HEAD for the S-01 files and the card. That is UNVERIFIED: a5-check
itself was not run. P-01 changes none of those files. Its own plan.md had one hit in a18aa3f, fixed in the next
commit (report, Mistakes).
