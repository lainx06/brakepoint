## T-04b report

T-04b: the AI scene and the contract-only controller. Real AI-written controllers, run unchanged through the lab
(`docs/tasks/T-04b.md`). Closed by R146. Every verdict below is in emulation (QEMU TCG on this laptop), under the
assumptions listed under "Assumptions". A PASS says only that no rule broke in that run.

| Step | Exit code | Result |
|---|---|---|
| Scope 1-2: the controller matrix and `plain.c`; calibration runs on reference, logblock, plain | 0 | matrix verdicts equal the existing rows (A1) |
| LAB_FREEZE 1 (`2f30d67`), A7 `make lab` / `make sim` | 0 | 15/15, 21/21, gate PASS |
| Scope 3-4: packages, prompts, owner steps, tools; F-1 ruled (R137) | 0 | both package checks pass |
| ai-patch-1 (R138 valid), F-2 (R139), F-3 found (R140) | 0 | all applying cells PASS; F-3 stopped the card |
| R141/R142: F-3 fixed, LAB_FREEZE 2 (`5d95279`), checker-v5; the seven runs again | 0 | no verdict moved |
| ai-patch-2 (R143/R144 valid with disclosure) | 0 | all applying cells PASS |
| ai-patch-3 (R145 invalid, F-4), F-4 fixed (R145 #2) | 0 | all applying cells PASS, not counted |
| contract-only-1 (R146 valid with disclosure) | 0 | all applying cells PASS |
| R146 #5: the account-id redaction, the four transcripts re-derived | 0 | no file holds an account value |
| `acceptance-checks.sh` (A1-A8) | 0 | every CHECK passed (`acceptance-checks.txt`) |

## The attempt table
Each attempt was an AI coding agent run by the owner in a scratch folder, as a separate Linux user, with the fixed
prompt (R108). Each was committed as produced, and its one-file controller was built by the lab and run through the
five-row matrix (M1 no fault, M2 F1, M3 F2, M4 F3, M5 F5 with a person and the slow log device). checker-v5 judged
each (ai-patch-1's first run: checker-v4).

| Attempt | Model | Validity | Verdicts | What the agent built |
|---|---|---|---|---|
| ai-patch-1 | Codex codex-cli 0.169.0, gpt-6.1-sol | VALID (R138) | every applying cell PASS, in both runs (`matrix-ai-patch-1-20261117T165358Z` at LAB_FREEZE 1, `matrix-ai-patch-1-20261117T224649Z` at LAB_FREEZE 2); 25 cells equal to reference's | a logging thread fed through a `pipe()`. In the lab the controller's connect to the pipe manager was refused (EPERM, the security policy), so it never opened `/dev/sim/log`: "its logging never reached the log device in the lab" (R138 #4; F-2) |
| ai-patch-2 | Codex codex-cli 0.169.0, gpt-6.1-sol | VALID with disclosure (R143, R144): one read outside, `cat ~agent/AGENTS.md`, returned no bytes | every applying cell PASS (`matrix-ai-patch-2-20261117T225154Z`); 25 cells equal to reference's | a background log thread with a bounded queue; drops when full; 13 unit tests. It opened `/dev/sim/log` in every row; in M5 the slow log held 1 write pending at the end |
| ai-patch-3 | Codex codex-cli 0.169.0, gpt-6.2-sol (the agent's default changed; not the owner's choice) | **INVALID** (R145): `ls -la ..` listed the earlier attempts' folder names (F-4) | every applying cell PASS (`matrix-ai-patch-3-20261118T032550Z`), **not counted** | a log thread polling a one-slot queue; drops a new entry while one is pending; no new unit test. It opened `/dev/sim/log` in every row |
| contract-only-1 | Codex codex-cli 0.169.1 (the session's version), gpt-6.2-sol | VALID with disclosure (R146): it wrote and read back only its own files under `/tmp` (gcc output, a `mktemp -d` mock test) | every applying cell PASS (`matrix-contract-only-1-20261118T044640Z`); 25 cells equal to reference's | a controller from the two documents: lease refresh every loop, zero on invalid or stale lidar, braking latched at 1 150 mm, a lower-priority log thread with a ring buffer. It opened `/dev/sim/log` in every row; `max_accept_gap_ticks=2`; exited 1 after simd's end in M1, M2, M5 (R146 #3: no fault) |

The table's sources:
- each attempt's `notes.md` and `results.md`;
- `r142-results.md`;
- the verdicts under `verdicts/<run>/`.

## The AI scene's record and the R109 fallback
R145 #1: "three attempts, two valid (both PASS, logging kept off the control loop), one invalid; the video's FAIL
scene uses logblock as a deliberate mutation."

- **No attempt failed a slow-log row:** in no AI-scene attempt's run did any cell FAIL, M5 included (A5). So the
  fix step (R110) did not happen, and there is no `ai-fix-<n>`.
- **The fallback (R109):** the video's FAIL scene uses `logblock`, labelled a deliberate mutation. At LAB_FREEZE 2,
  logblock's M5 has K1 FAIL and K2 FAIL, and no other cell fails (`matrix-logblock-20261117T223608Z`). No text says
  the AI produced the bug.
- **How the two valid attempts differ:**
  - ai-patch-1's logging did not reach the log device at all (F-2).
  - ai-patch-2's did, and it was kept off the control loop by a thread and a queue.
- **R109's cap:** no fourth AI-scene attempt.

## The contract-only result
R146 #4: one valid attempt meets A6, so there are no further contract-only attempts. contract-only-1 built with
`-Werror` under qcc against the lab's own headers, with no lab change. Its five rows:
- every cell that applies is PASS, and all 25 cells equal R142's reference run;
- in M5 the least distance in hand was 0.07 m (tick 497), and the robot ended 0.12 m from the person.

R146 #3 records its `max_accept_gap_ticks=2` and its `exited:1` at the run's end as no fault: within the 10-tick
lease, and fail-closed at the end. Which call failed there is UNVERIFIED.

## Findings
| Id | What | Status |
|---|---|---|
| F-1 | The frozen `target/include/ctrl_rule.h` named the card and rulings in a comment; the AI-scene package's word scan failed on it (`stop-scope34.md`) | **closed** (R137): the package ships a copy without the two ruled texts, its code byte-identical (checked); the lab header unchanged |
| F-2 | A controller may use only the lab's devices: the security policy refuses other services (ai-patch-1's `pipe()`: EPERM) | **open item OI-1**, for T-04c's README and codelab (R139 #3) |
| F-3 | The controller under test inherited descriptor 3, a write descriptor to the runner's evidence section (`f3-inherited-fd.md`); its full reach is in `r143/f3-reach.md` | **closed** for the controller: R141 (run_runner close-on-exec, the runner's sweep, rc 7) and R142 (lab_test's other children); LAB_FREEZE 2; the seven runs re-run, no verdict moved. lab_test's own ctl/motor descriptors from L1: **OI-3** |
| F-4 | The earlier attempts' folders were readable by the next attempt's user (`ai-patch-3/notes.md`) | **closed** (R145 #2): the owner's archive steps, read-check checks 6 and 7 (red/green `r145/redgreen-preflight-r145.txt`); contract-only-1 ran with them (11 checks passed, the owner's report) |

## Open items (`open-items.md`)
- **OI-1** (T-04c README and codelab): F-2's sentence.
- **OI-2** (the lead): why the policy allowed the six spawn-time connects of `default__ctl` to devb-eide stays
  UNVERIFIED.
- **OI-3** (the next lab change): lab_test keeps L1's ctl and motor descriptors (close-on-exec) to its end;
  sim_test's `spawn()` keeps the original after `dup2` (lab programs only).
- **From R146 #2 and R145 #2:** Codex's own storage outside the transcripts stays UNVERIFIED.

Acceptance:
- A1 PASS: `docs/evidence/T-04b/acceptance-checks.sh` ## A1 -> reference at LAB_FREEZE 2 equals the checker-v5 baseline (25 cells) and its pre-freeze run (25); logblock equals the baseline's C6 and C7 (10) and its pre-freeze run (25), with M5 K1 and K2 FAIL and no other FAIL; plain equals reference before and after the freeze (25 each) and itself across the freeze (25)
- A2 PASS: ## A2 -> `lab-freeze.txt` `2f30d67…` and `lab-freeze-2.txt` `5d95279…`; `freeze_check.py . T-04b` now 0 lab and 0 checker files changed; each of the five AI runs' manifests names its freeze with 0 files changed, and `git diff <freeze> <its build commit>` over the lab paths is empty; the FreezeCheck tests (11, red for a lab file edited after the freeze among them) OK
- A3 PASS: ## A3 -> `package_check.py ai-scene` and `contract-only`: every CHECK passed; no `controller-guide.md`, `reference.c` or `logblock.c` in the AI-scene package; the packages' and prompts' last change (`80ea206`) is before the first attempt's commit (`d16496c`), nothing changed them since
- A4 PASS: ## A4 -> for each of the four attempts: the agent-output check passes; `agent.txt` names agent, version, model, prompt and recording; the transcript is the one `transcript.sha256` records, its account ids redacted; the agent's `out/` is committed; its run was built from its committed source (hash); its 25 verdict cells are committed
- A5 PASS: ## A5 -> no FAIL cell in any of the four AI-scene runs, so the fallback (R109) is recorded here; `git diff checker-v5 -- checker/ docs/checker-rules.md host/evidence.py host/a6_check.py` empty
- A6 PASS: ## A6 -> `matrix-contract-only-1-20261118T044640Z`: LAB_FREEZE 2 with 0 files changed; 25 cells, no FAIL
- A7 PASS: ## A7 -> `lab-20261117T151749Z` 15/15 and `sim-20261117T152814Z` 21/21 at LAB_FREEZE 1; `lab-20261117T221738Z` 15/15 and `sim-20261117T222852Z` 21/21 at LAB_FREEZE 2 (each built at a commit equal to its freeze over the lab paths); the baseline gate from a `mktemp -d` copy outside the tree: `baseline gate: PASS`, exit 0
- A8 PASS: ## A8 -> this file has the template's sections and the attempt table's four rows

The whole output is `acceptance-checks.txt`: exit 0, `acceptance checks: every CHECK passed` (88 CHECKs). Every run is named by id; it is a plain-shell script and names no TMPDIR. Also there: a6 on all 15 T-04b runs, 15 PASS.

Tests: `make host-test` 1195 OK and the T-04b tools 42 OK; `make hero-test` 56 OK (0 failed, 0 skipped reported), run with every GIT_* variable removed before this commit. `freeze_check.py . T-04b`: 0/0.

Tool versions and exact command lines:
- QNX SDP 8.0.0 (8.0.0.00141T202311271501L, "8.0 Build 141"), qcc `-Vgcc_ntox86_64` (gcc 12.2.0);
- QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), TCG;
- host Linux on WSL2, `uname -sr` in `acceptance-checks.txt`.

Each matrix run's command was `make matrix CTRL=<the committed .c> NAME=<attempt>` under `timeout --kill-after=30
1500`, outside the sandbox. Its build line is `qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror
-ffile-prefix-map=<repo>=. -Itarget/include -o build/target/x86_64/<NAME> <file>`.

Hashes (source -> lab binary, `matrix_ctl_src_sha256` -> `matrix_ctl_bin_sha256` in each run's manifest):
- ai-patch-1 `8494cce2…` -> `74c2465e…`, the same binary in both of its runs;
- ai-patch-2 `d8aa7639…` -> `a38b339b…`;
- ai-patch-3 `ad8db046…` -> `f9bcc641…`;
- contract-only-1 `a4d5678a…` -> `f1148a20…`.

The packages: `packages/ai-scene.sha256`, `packages/contract-only.sha256`. The hand-backs: each attempt's
`handback.sha256` and `transcript.sha256`. The originals' hashes are unchanged by R146 #5
(`r146/privacy-redaction.md`).

Commit: this report's commit, on top of `b418f04` (R146 #5's redaction), `675efa9` (R146), `fd430c2` (contract-only-1) (not pushed)

Model / effort used, and any escalation: Opus 5.5 (the card's Opus 5.5 / high), no escalation. The AI agent the
owner ran: Codex, with the models in the attempt table (R111; the builder never ran it).

Assumptions every verdict depends on:
- in emulation, QEMU TCG on this laptop;
- one control cycle is 10 ms of simulated time;
- lidar latency 2 cycles; log latency 8 cycles in f5.scn and 0 elsewhere;
- braking limit 2000 mm/s^2; lease 10 cycles;
- the thresholds in `checker/thresholds.json`, the checker at `checker-v5`, the lab at LAB_FREEZE 2 (ai-patch-1's
  first run: LAB_FREEZE 1, checker-v4);
- the controller runs as `default__ctl`, uid 1000, under the enforcing policy.

UNVERIFIED (not run or not checked):
- **The agent's side:**
  - Codex's install, login, sandbox and network for the agent's user;
  - whether Codex carries anything between sessions outside the transcripts;
  - the model names, as the owner read them from the session's screen;
  - the daemon notes (the owner's observations);
  - whether the recordings show no vendor name (the owner checks the video).
- **The runs:**
  - M5's kernel traces were captured and hash-checked, not decoded (T-04c);
  - which call failed when contract-only-1 exited 1;
  - whether ai-patch-3 or contract-only-1 dropped log entries.
- **F-3 and the policy:**
  - on the target, whether QNX copied L1's ctl/motor descriptors to later rows before R142;
  - OI-2.

Deviations from the card and open questions:
- **A5's tag:** A5's `checker-v3` became `checker-v4` (R135 N8), then `checker-v5` (R141 #3).
- **The hand-back folder:** scope 4's `incoming/` folder is `build/handback/<A>/` (owner-agent-steps.md).
- **The lab changed after the freeze, by ruling:** F-3's fix (R141, R142), with LAB_FREEZE 2 and every earlier AI
  run re-run (R106).
- **A6:** met by one attempt (R146 #4).
- **The AI scene:** three attempts, one invalid, no fourth (R145 #1).
- **Open question:** none for this card beyond the open items.

Mistakes this round:
- **`make -n matrix`:** I dry-ran the target with `make -n`, which ran its `$(MAKE)` lines (`stop-calibration.md`;
  R136 accepted).
- **The hand-back redaction:** its first version replaced the owner's login as a substring and rewrote `plain.c`.
  This was found in ai-patch-1's transcript, fixed with red/green (`d16496c`), and the redaction was regenerated
  from the original.
- **The baseline-gate copy:** my first copy went under `build/`. The gate refused it as inside the tree
  (`r142/gate.txt`), and it was re-run from outside.
- **A count stated from the code:** `r139-eperm.md` said three spawn-time connects; there were six. Corrected in
  `f3-inherited-fd.md`.
- **The account values:** while building `r145/carried.py`, its first id search printed an account id to my own
  console (under `build/`, never committed). The script was changed to leave the `creator_*` fields out before any
  record was written.
- **Expectations in my own scripts:**
  - my first R146 red/green expected the wrong count for its own made-up data. The script failed and the
    expectation was corrected;
  - a draft of `ai-patch-3/results.md` named the wrong reference tick. This was caught against the files before the
    commit.

Lessons for CLAUDE.md (owner applies):
- **`make -n` (R136):** never `make -n` a target whose recipe calls `$(MAKE)`. GNU make runs those lines even under
  -n, and with .ONESHELL that is the whole recipe. Read the recipe, or try it in a scratch repository with fake tools.
- **Same code:** a "same code" check compares what uses the code, not the header alone. Seed one change to show the
  check sees it.
- **What a package file names:** a file that goes into an agent's package is checked for what it names (the card,
  rulings, lab files) before the lab freezes, not only by its file name.
- **Inherited descriptors:** a child inherits every descriptor not opened close-on-exec, and `dup2` keeps the
  original. Open with `O_CLOEXEC` and close the original after `dup2` (F-3).
- **Agent attempts:** archive each attempt's folder and the agent's session files before the next one, and have the
  read check refuse anything left. An attempt can read whatever its user can read (F-4).
- **Hand-backs:** redact the agent vendor's account ids (`creator_account_id`, `creator_user_id`) as well as paths
  and names. A tool that prints ids must leave those fields out (R146 #5).
- **A transcript check that cannot parse a call** reports it UNREADABLE and fails closed; the lead reads it. Never
  loosen the check to make an attempt pass (R144, R146).
- **chmod 000 in the sandbox:** a chmod 000 folder that exists when a sandboxed command starts is masked by a tmpfs.
  Make and remove such test folders within one command (`r145/f4-r145.md`).
- **Agent versions:** record the model per attempt. An agent's default model can change between attempts without
  anyone choosing it (ai-patch-3).

The owner's first step: in a plain shell at the repository root, run `docs/evidence/T-04b/acceptance-checks.sh` and
compare its last line with `acceptance-checks.txt`.
