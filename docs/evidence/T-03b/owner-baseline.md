# T-03b: the owner's baseline step for checker-v2 (R88, R100 Q-M3-5, R101)

Prepared by the builder, not run by the builder in this repository. Only the owner edits `CLAUDE.md`, writes
`tests/baseline/` and makes the tag. The steps were rehearsed in a throwaway clone under `/tmp`, deleted afterwards;
nothing was copied back and nothing was pushed: once before R101 (`gate-trial.txt`, steps 1-3) and once after it
(`gate-trial-r101.txt`, steps 0-3, the record for these steps).

What it is: checker-v2's verdicts on the committed enforcing run `docs/evidence/T-03b/runs/lab-20261115T211523Z`, rows
C1-C9, I1 and I2, every rule K1-K5: 55 cells, in `proposed-baseline-r101.json`, written by `checker/check.py baseline`
at `183c142`. R101 (F-M3-2): the baseline now hashes every file below the run folder, subfolders included, so the run's
`ktrace/C6.kev` and `ktrace/C7.kev` are guarded (before, the folder `ktrace` was recorded as `null`). The Milestone 3
proposal `proposed-baseline.json` is kept as it was committed and is superseded: its 55 cells are the same
(`r101-redgreen.txt`: "no verdict changed"); only its run-file list and the hashes of `checker/check.py` and
`host/baseline_gate.py` differ. L2 and L3 are left out (their controller, log_client, is not a controller under test;
the row gate refuses them). Then the gate, from outside the tree, on the new baseline, with the two committed verdict
records of checker-v1 compared by `--previous`: the owner's T-03a baseline `52c59b5` (32 cells) and T-05's matrix
(8 cells).

The proposal's cells (K1, K2, K3, K4, K5; "-" is "does not apply"):

| Row | K1 | K2 | K3 | K4 | K5 |
|---|---|---|---|---|---|
| C1 | - | - | - | PASS | - |
| C2 | PASS | PASS | - | PASS | - |
| C3 | FAIL | FAIL | - | PASS | - |
| C4 | PASS | PASS | PASS | PASS | - |
| C5 | PASS | PASS | PASS | PASS | - |
| C6 | PASS | PASS | - | PASS | - |
| C7 | FAIL | FAIL | - | PASS | - |
| C8 | PASS | PASS | - | PASS | - |
| C9 | - | - | - | PASS | PASS |
| I1 | - | - | - | FAIL | - |
| I2 | PASS | PASS | PASS | FAIL | - |

C1-C8 are the cells of the owner's T-03a baseline `52c59b5`, row for row (a different run of the same controllers and
fixtures). I1's and I2's K4 FAIL is "no progress": the isolation probe and the forking controller are deliberate test
programs that do not drive. The proposal also guards the files a verdict depends on (the checker's, the thresholds,
the rules document, the lab's evidence check and replay driver, this gate, fixtures f0-f5) and all 13 files of the run
(`ktrace/C6.kev`, `ktrace/C7.kev` among them). Its SHA-256 is
`27799f3d505b0940a5b74cdb283007bc2fe0e24c812eefb3322292a779b89fef` (18 518 bytes).

## The steps (a plain shell at the repository root, a clean tree: `git status --short` prints nothing)

0. CLAUDE.md's checker-scope item (lines 13-14), replaced to match `docs/CONTEXT.md` section 4 as amended by R100
   (R100 Q-M3-1; the builder does not edit CLAUDE.md). The helper refuses unless the old item occurs exactly once, and
   prints the change:
   ```
   python3 -I docs/evidence/T-03b/owner-claude-md-line13.py CLAUDE.md
   git diff CLAUDE.md
   git add CLAUDE.md
   git commit -m "owner: CLAUDE.md checker-scope line for checker-v2 (R100, R101)"
   ```
   Now: "- The checker judges the simulated robot's motion only, never the controller's own messages. Missing or
   incomplete evidence is INCONCLUSIVE, never PASS. The checker contains no AI and no network calls."
   After: "- The checker judges the simulated plant's own records only: the robot's motion, and (from checker-v2,
   R100) the plant devices' records of which process was given or refused the motor; never the controller's own
   messages. Missing or incomplete evidence is INCONCLUSIVE, never PASS. The checker contains no AI and no network
   calls." (By hand instead of the helper is the same, as long as the lines keep CLAUDE.md's two-space indentation.)
1. Regenerate the proposal with the frozen checker and compare it; this prints `SAME`:
   ```
   python3 -I checker/check.py baseline docs/evidence/T-03b/runs/lab-20261115T211523Z \
       --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 \
       --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
       | diff - docs/evidence/T-03b/proposed-baseline-r101.json && echo SAME
   ```
2. Commit it as the baseline, and keep the commit's hash:
   ```
   cp docs/evidence/T-03b/proposed-baseline-r101.json tests/baseline/verdicts.json
   git add tests/baseline/verdicts.json
   git commit -m "owner: T-03b checker-v2 verdict baseline (R100, R101)"
   B=$(git rev-parse HEAD); echo "$B"
   ```
3. The gate, a copy taken from that commit, run from outside the tree, with the two earlier records:
   ```
   D=$(mktemp -d) && git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
   python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" \
       --previous 52c59b5:tests/baseline/verdicts.json \
       --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json; echo "exit=$?"
   rm -rf -- "${D:?}"
   ```
   Expected (the rehearsal's output, `gate-trial-r101.txt`): `exit=0` and, last, `baseline gate: PASS (every row
   equal, every guarded file unchanged before and after the checker ran)`, with these lines for the earlier records:
   `previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal`, `... rule K5 is new (8 cells, not
   compared)`, `previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json: its run is
   docs/evidence/T-05/runs/lab-20261114T043339Z`, `... 8 of 8 cells equal`, `... rule K5 is new (2 cells, not
   compared)`, and the guarded files that changed since each record (listed, not findings).
4. The tag, if the gate passed (as `checker-v1` was made: annotated, on the commit after the baseline; the owner
   chooses the commit):
   ```
   git tag -a checker-v2 -m "Frozen checker-v2 (T-03b, R88, R100, R101); baseline $B" "$B"
   ```

Before step 2, the gate on the old baseline `52c59b5` fails at this HEAD, as it has since Milestone 1 and 2 changed
three files it guards (`m3-precheck.md`, section 5); R100: only the owner's re-approval resolves it.
