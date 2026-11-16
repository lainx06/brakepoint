# T-03b R101 stop: F-M3-2 and F-M3-3 fixed, the owner's steps updated and rehearsed

Builder session: Opus 5.5 / xhigh. Follows `stop-m3.md` (Milestone 3, accepted by the lead in R101). Commits (local,
not pushed): `183c142` (the two fixes and their tests, R101 recorded), `075316f` (the red/green record, the R101
proposal, the owner's steps with CLAUDE.md as step 0, the mutants again), and the commit that adds this file (the
rehearsal's output). No QNX run, nothing written in `tests/baseline/`, CLAUDE.md not edited, no tag, no push.

| R101 item | Done | Command -> record | Result |
|---|---|---|---|
| #1 F-M3-2: the baseline hashes every file of a run, recursively | `checker/check.py` (the baseline's run files) and `host/baseline_gate.py` (its run-file checks, and a `--previous` baseline record's) list every file below the run folder | `python3 -I docs/evidence/T-03b/r101_redgreen.py 183c142` -> `r101-redgreen.txt` | 16 CHECK PASS, 0 CHECK FAIL. Red with the pre-R101 code: exactly the three new tests fail; the end-to-end one because the old gate passes (exit 0) with the committed enforcing run's `ktrace/C6.kev` changed. Green: 286/286 checker tests |
| #1 no verdict changes | the same record | `r101-redgreen.txt` | all 55 cells and the 11 rows judged equal the Milestone 3 proposal; only the run's file list (`ktrace`, recorded as `null`, became `ktrace/C6.kev` and `ktrace/C7.kev`) and the hashes of the two changed files differ; no diff in `checker/rules.py`, `report.py`, `evidence_in.py`, `thresholds.json`; and in the rehearsal `--previous` gives T-03a's 32 of 32 and T-05's 8 of 8 cells equal |
| #2 F-M3-3: the disk-data test deterministic | `tests/host/test_qemu_run.py`: the original first byte XOR 0xff | the same record | red: the old test with the first random byte forced to 0xff fails (the bug reproduced); green: the fixed test passes with 0xff, with 0x00 and as it is. Not a weakening: it asks the same question, now on every run; the wrapper is unchanged |
| #3 the owner's steps | `owner-baseline.md` (for `proposed-baseline-r101.json`; step 0: CLAUDE.md line 13 by `owner-claude-md-line13.py`) | `sh docs/evidence/T-03b/gate-trial-r101.sh <repo>` in a throwaway clone under `/tmp`, deleted after -> `gate-trial-r101.txt` | step 0: the intended diff of CLAUDE.md (the clone's own copy), and the helper refuses a second run; step 1 `SAME`; step 3 `baseline gate: PASS`, exit 0; and with the run's `ktrace/C6.kev` changed the gate fails, exit 1, `run file ktrace/C6.kev changed or is gone in the working copy` |
| the mutants | the 25 checker-v2 mutants again on `183c142` | `python3 -I docs/evidence/T-03b/checker_mutants_v2.py --jobs 4` -> `mutants-v2-r101.txt` | 25 of 25 caught; the unpatched clone 286/286 |
| the suite before each commit | `make host-test`, `make hero-test` | before `183c142`, `075316f` and this commit | `host-test: PASS (916 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)` each time |

Records kept as committed: the Milestone 3 proposal `proposed-baseline.json` and the first trial `gate-trial.txt`
(both superseded, named so in `owner-baseline.md`); `checker-v2-approval.md` has R101's two hashes appended below its
Milestone 3 table, which is unchanged.

UNVERIFIED / not done: the owner's steps on the real repository (CLAUDE.md, the baseline commit, the gate, the tag);
the card's close runs (R99 #4: one `make lab`, one `make sim`) and checker-v2 on the close run.

For the owner: `owner-baseline.md`, steps 0-4. Next, after the owner: Sequencing step 6 (the close runs,
`acceptance-checks.sh`, `report.md`).
