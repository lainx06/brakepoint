# T-04b stop: A7, LAB_FREEZE, scope 3 and 4 built; stopped before the owner's first attempt (R136)

R136's order: A7 runs, then LAB_FREEZE, then scope 3 and 4, then stop for the owner's first attempt. All done. One
finding (F-1) blocks the AI-scene attempts until the lead rules. The contract-only package passes every check. Nothing
pushed.

## Results
| Step | Command | Result |
|---|---|---|
| R136 recorded; host-test runs card tools' tests | commit `8ec1c0a` | plan.md section 11 (N9-N11) |
| A7 pre-run record | commit `395298b` | `lab-sim-prerun.md` |
| `make lab` (outside the sandbox) | `. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab` | COMPLETE, exit 0; `lab-20261117T151749Z`: TESTS total=15 pass=15 fail=0 inconclusive=0; C6 and C7 kernel traces ok |
| `make sim` (outside the sandbox) | `timeout --kill-after=30 1500 make sim` | COMPLETE, exit 0; `sim-20261117T152814Z`: TESTS total=21 pass=21 |
| a6 on both | `python3 -I host/a6_check.py docs/evidence/T-04b/runs --only ... --only ...` | `A6 PASS (2 run(s) checked, 0 failed)`, both acceptance, rule 9 lines |
| The lab run's verdicts | `checker/check.py baseline ... lab-20261117T151749Z ...` | 55 of 55 cells equal the owner's checker-v4 baseline `2dbbe4a` |
| The baseline gate, outside the tree | a copy of `2dbbe4a:host/baseline_gate.py`, `--repo . --baseline-commit 2dbbe4a` | `baseline gate: PASS`, exit 0 |
| The checker-v4 diff | `git diff --quiet checker-v4 -- checker/ docs/checker-rules.md host/evidence.py host/a6_check.py` | exit 0 (empty), before and after the runs (`a7-results.md`) |
| LAB_FREEZE | `lab-freeze.txt` = `2f30d6775a98f9906d562b4cc2a3ede3674c0127` (the A7 commit), commit `29e36f4` | `host/freeze_check.py . T-04b`: lab_freeze_changed_files=0, checker_v4=2dbbe4a, checker_v4_changed_files=0 |
| Scope 3: the packages | `tools/package_check.py ai-scene` and `contract-only` (`package-checks.txt`) | contract-only: every CHECK passed. ai-scene: one CHECK fails (F-1) |
| Scope 3/4/6: the tools' tests | `python3 -I tests/host/run.py docs/evidence/T-04b/tools` (in `make host-test`) | 21 tests pass, the red cases among them |
| The freeze, with scope 3/4 in place | `host/freeze_check.py . T-04b` | exit 0, 0 lab files and 0 checker-v4 files changed |

## What scope 3 and 4 are (all in `docs/evidence/T-04b/`, outside every frozen path: plan N9)
- `packages/ai-scene/` (R107, R135 Q2, Q9, Q12):
  - `plain.c`, without its label block;
  - `include/` with `ctrl_rule.h`, `sim_motor.h`, `sim_lidar.h` and `sim_log.h`;
  - `tests/unit_tests.c`;
  - `build.sh` (gcc only) and `README.txt` (how to build and test, nothing else).
  The package builds and passes its 11 unit tests from its own folder.
- `packages/contract-only/`: `device-contract.md`, `controller-guide.md`, `include/` (the four headers the contract
  names), `build.sh` (a gcc compile check of `controller.c`), `README.txt`.
- `packages/<kind>.sha256`: every file, size, SHA-256 (A3: committed before any agent run).
- `prompts/ai-scene.txt`, `prompts/contract-only.txt`: R108's text, one line each, tested equal to the card's.
- `owner-agent-steps.md`, with the exact owner commands R136 asks for:
  - once: `chmod 700 "$HOME"`; the agent's own user `crashagent`; the WSL automount `umask=077` with its check;
    every /tmp clone removed;
  - per attempt: the package check, a fresh scratch folder, the pre-attempt read check, the agent's identity, the
    recording, the agent started as its user with the fixed prompt, the transcript, the hand-back;
  - the fix step.
  No committed file holds a home path, account name or mirror path: those are computed when the steps run.
- `tools/`:
  - `package_check.py`;
  - `agent_output_check.py` (red when a committed agent file differs from the hand-back);
  - `agent_preflight.py`, the read check, run as the agent user. It must fail on the repository, the owner's home,
    the mirror and any /tmp clone, with a control that the agent can read its own package;
  - `agent_handback.py`: the listing, the Q6 redaction and the original transcript's hash;
  - `transcript_check.py`: R135 Q5, a read outside the scratch folder makes the attempt INVALID for the lead to read;
  - `listing.py`, and `test_tools.py`.

## F-1, for the lead (R106: a lab defect found after the freeze, the builder stops and the lead rules)
`target/include/ctrl_rule.h`, which I wrote in the split (`1b3095c`) and the AI-scene package ships, opens with:
"A controller's rule for the lab's motor and lidar (T-04b split this out of ctrl_core.h, R135 Q3; the code is the
same)". It names the card, a ruling and `ctrl_core.h`. The package check's word scan (stricter, mine) refuses it.
- My split test checked the header for log, ring and controller words, not the card id. That test was too weak; the
  package check caught it.
- What it tells an agent: that there is a card T-04b, a ruling R135 and a `ctrl_core.h`. Nothing about logging,
  threads, blocking or the scene.
- Not done: the header is frozen, so I did not edit it, and I did not weaken the scan. `test_tools.py` records the
  finding exactly: the AI-scene package fails on that one check and that one file, and nothing else.
- The options, the lead's choice:
  - (a) a comment-only edit of `ctrl_rule.h`, then a new LAB_FREEZE. The code is unchanged (the split check
    compares code), but strictly the lab tree changed. Whether `make lab`, `make sim` and the three calibration runs
    are redone is for the lead to say;
  - (b) accept the header as it is, and write a stated exemption for that line into the package check.
- Until the lead rules, the owner's step 2.2 ("every CHECK passed") stops any AI-scene attempt. A contract-only
  attempt is not blocked, if the lead wants the owner to start there.

## Notes
- The tools' tests run in `make host-test` through the step added before the freeze (`8ec1c0a`, plan N10). Full
  suite before this commit: printed in the commit message.
- The handed-back folder will include whatever the agent's own builds left, binaries in `out/` too. Committing it
  as produced means committing those as well; the lead may rule otherwise before the first hand-back.

## UNVERIFIED (not run or not checked)
- Everything with `sudo`: the agent user, the automount change, the read check as that user (tested here only as
  the calling user, `--runas ""`, on folders the tests make).
- Codex's install, login, flags and session-file path for a second user (marked in `owner-agent-steps.md`).
- The recording steps on the owner's machine.

## Lessons for CLAUDE.md (owner applies), with the earlier stop's
- (R136) Never `make -n` a target whose recipe calls `$(MAKE)`: GNU make runs those lines even under -n, and with
  .ONESHELL that is the whole recipe.
- A "same code" check compares what uses the code, not the header alone; seed one change to show the check sees it.
- A file that goes into an agent's package is checked for what it names (the card, rulings, lab files) before the
  lab freezes, not only by name after.

## The owner's first step
Wait for the lead's ruling on F-1. Then follow `owner-agent-steps.md` section 1 once; then section 2 for the first
attempt the lead names.
