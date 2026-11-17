# T-04b stop after R137 (F-1 ruled): the AI-scene package's ctrl_rule.h copy

R137 (plan.md section 12, note N12) applied. Nothing pushed; no lab file edited; LAB_FREEZE stands.

| Step | Command | Result |
|---|---|---|
| The package's `include/ctrl_rule.h` | the lab header with exactly the two ruled comment texts removed, each with the one space before it | "...for the lab's motor and lidar. Portable C, ..." and "The numbers are frozen." (sha256 `9a8d9bb5…`, 3834 bytes; `packages/ai-scene.sha256` updated) |
| The package check | `python3 -I docs/evidence/T-04b/tools/package_check.py ai-scene` and `contract-only` | both exit 0, every CHECK passed (`package-checks-r137.txt`) |
| The two proofs R137 asks for | in `package_check.py` | the copy equals `target/include/ctrl_rule.h` with exactly those two removals (each text found once); and the two files' code with every comment removed is byte-identical, every line outside a comment the same line |
| The word scan | unchanged | passes on the new package |
| Red and green | `tools/test_tools.py` (in `make host-test`) | green: both packages pass. Red: the old copy (the lab header byte for byte) fails the scan and the copy check; one text left in fails; a changed code line fails the copy and the code check; a comment-only change fails the copy check alone. 25 tests pass |
| The freeze | `python3 -I host/freeze_check.py . T-04b` | lab_freeze=2f30d67…, 0 files changed; checker_v4=2dbbe4a…, 0 changed |
| The package still builds | `./build.sh` in a scratch copy | `unit tests: 11 passed, 0 failed` |

`package-checks.txt`, the record of F-1's state, is kept as committed.

The owner's first step: `owner-agent-steps.md`, section 1 once, then section 2 for the first attempt the lead names.
