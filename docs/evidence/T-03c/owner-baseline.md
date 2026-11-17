# T-03c: the owner's baseline step for checker-v3 (plan section 8; R128 #1, R129, R131 #3, R132 #4)

Prepared by the builder, not run by the builder in this repository. Only the owner writes `tests/baseline/` and makes
the tag. The steps were rehearsed in a throwaway clone under `/tmp`, deleted afterwards. The rehearsal ran
`gate-trial.sh`, which runs this file's code blocks 1-3 as they are written here. Its record for these steps, after
R132, is `rehearsal-r132.txt`; `gate-trial.txt` is the first rehearsal, of the superseded proposal. The gate trial of
plan section 6 (`gate-trial-m1.sh`) was run again on the R132 checker: `gate-trial-r132.txt`. Nothing was copied back,
and nothing was pushed. There is no CLAUDE.md step: R125 says "no CONTEXT or CLAUDE.md change".

## What it is
checker-v3's verdicts on the committed enforcing run `docs/evidence/T-03c/runs/lab-20261116T222413Z`, run 1 of the
five runs of R131 #3 (`TESTS total=15 pass=15 fail=0 inconclusive=0`, DONE rc=0, a6 PASS acceptance). They cover rows
C1-C9, I1 and I2 and every rule K1-K5: 55 cells, in `proposed-baseline-r132.json`.
- The proposal was written by `checker/check.py baseline` at `d73540b`, with the checker as R132 #4 left it
  (`checker-v3-approval.md`, section R132). It is 18 620 bytes, SHA-256
  `acc4388a1d58e76ac186082b8481417ce801383fa6893c078822efc8a7228de0`.
- Its `card` is `T-03c`, read from `locks/card` (R132 #4).
- Its 55 cells equal the owner's T-03b baseline (`4552fdc`) cell for cell (`compare-lab-r132.txt`: "cells compared:
  55, equal: 55, differing: 0").
- It supersedes `proposed-baseline.json` (`dc2e7e4`), kept as committed. The two differ in four lines only
  (`proposal-r132-diff.txt`): `card` (`T-03b`, then `T-03c`) and the hashes of the three files R132 changed
  (`checker/check.py`, `checker/report.py`, `docs/checker-rules.md`). No row changed.
- It guards 18 files: the checker's files, the thresholds, the rules document, the lab's evidence check and replay
  driver, the gate, fixtures f0-f5, and (R128 #1) `target/include/lab_judge.h`, from which a6 reads row I1's table.
  That makes every file of the gate's `REQUIRED` list. It also guards all 13 files of the run, `ktrace/C6.kev` and
  `ktrace/C7.kev` among them.
- L2 and L3 are left out, as in T-03b: log_client is not a controller under test, and the row gate refuses them.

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

("-" is "does not apply". I1's and I2's K4 FAIL is "no progress", as in T-03b: the isolation probe and the forking
controller are test programs that do not drive.)

## The steps (a plain shell at the repository root, a clean tree: `git status --short` prints nothing)
1. Regenerate the proposal with checker-v3 and compare it. This prints `SAME`:
   ```
   python3 -I checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z \
       --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 \
       --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
       --guard target/include/lab_judge.h \
       | diff - docs/evidence/T-03c/proposed-baseline-r132.json && echo SAME
   ```
2. Commit it as the baseline, and keep the commit's hash:
   ```
   cp docs/evidence/T-03c/proposed-baseline-r132.json tests/baseline/verdicts.json
   git add tests/baseline/verdicts.json
   git commit -m "owner: T-03c checker-v3 verdict baseline (R128, R129, R131, R132)"
   B=$(git rev-parse HEAD); echo "$B"
   ```
3. The gate: a copy taken from that commit, run from outside the tree, with the three earlier records (plan
   section 6):
   ```
   D=$(mktemp -d) && git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
   python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" \
       --previous 52c59b5:tests/baseline/verdicts.json \
       --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json \
       --previous 4552fdc:tests/baseline/verdicts.json; echo "exit=$?"
   rm -rf -- "${D:?}"
   ```
   Expected (plan section 6; the rehearsal's output is in `rehearsal-r132.txt`):
   - `exit=0`, and as the last line `baseline gate: PASS (every row equal, every guarded file unchanged before and
     after the checker ran)`.
   - `previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal`.
   - `previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json: 8 of 8 cells equal`, with no
     run-folder finding.
   - `previous 4552fdc:tests/baseline/verdicts.json: 55 of 55 cells equal`.
   - The guarded files that changed since each record are listed; they are not findings.
4. The tag, if the gate passed. It is made as `checker-v1` and `checker-v2` were: annotated, on the baseline commit
   (the owner chooses the commit). Not rehearsed.
   ```
   git tag -a checker-v3 -m "Frozen checker-v3 (T-03c, R117, R118, R125 Q5, R115, R131, R132); baseline $B" "$B"
   ```

Before step 2, the gate of the owner's T-03b baseline `4552fdc` fails at this HEAD, because T-03c changed files it
guards. `rehearsal-r132.txt` records that check. Only the owner's re-approval resolves it.
