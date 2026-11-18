# T-04c: the owner's baseline step for checker-v6 (R149: "the owner baselines and tags `checker-v6` after milestone 1")

Prepared by the builder, not run by the builder in this repository. Only the owner writes `tests/baseline/` and makes
the tag. The steps were rehearsed in a throwaway clone under `/tmp`, deleted afterwards, with nothing copied back and
nothing pushed:
- `gate-trial-v6.sh` runs this file's code blocks 1-3 as they are written here, and checks what they print;
- its record is `rehearsal-v6.txt`.

T-04b's `owner-baseline.md` and `owner-baseline-v5.md` stay as they were committed.

## What it is
checker-v6 is checker-v5's checker. `git diff checker-v5 -- checker/` is empty, `checker/rules.py` included (R149).
Milestone 1 changed:
- the run gate, `host/a6_check.py` (R147 F-1, F-8 and S1-S3). It now imports the frozen path lists from
  `host/freeze_check.py` (S2);
- the rules document's text, `docs/checker-rules.md` (the checker-v6 paragraph).

`checker-v6-approval.md` holds the hashes.

**The proposal, `proposed-baseline-v6.json`:**
- It is checker-v6's verdicts on the same committed run as the owner's earlier baselines,
  `docs/evidence/T-03c/runs/lab-20261116T222413Z`: rows C1-C9, I1 and I2, rules K1-K5, 55 cells.
- It guards T-04b's four `--guard` files and, new (S2, R154 Q2), `host/freeze_check.py`, which the run gate now
  imports.
- It is 18 716 bytes, SHA-256 `89055e3d8ad57096f1f1efbc9e95d62c6de8c723ac6eeed227419ffeb1fc46c8`, written by
  `checker/check.py baseline` at `cbe21ae`.
- Its 55 cells equal the checker-v5 baseline's (`60132b2`) cell for cell.
- It differs from `tests/baseline/verdicts.json` in four places only (`proposal-diff-v6.txt`): the card (`T-04b` ->
  `T-04c`), the hashes of `docs/checker-rules.md` and `host/a6_check.py`, and the added `host/freeze_check.py` line.

**What the gate re-judges (step 3):** every earlier record, now including the checker-v5 baseline and all eleven
committed T-04b matrix records, with the fixed run gate.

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

"-" is "does not apply". I1's and I2's K4 FAIL is "no progress": the isolation probe and the forking controller are
test programs that do not drive, as in every baseline since T-03b.

## The steps (a plain shell at the repository root, a clean tree: `git status --short` prints nothing)
1. Regenerate the proposal with checker-v6 and compare it. This prints `SAME`:
   ```
   python3 -I checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z \
       --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 \
       --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
       --guard target/include/lab_judge.h --guard host/freeze_check.py \
       | diff - docs/evidence/T-04c/proposed-baseline-v6.json && echo SAME
   ```
2. Commit it as the baseline, and keep the commit's hash:
   ```
   cp docs/evidence/T-04c/proposed-baseline-v6.json tests/baseline/verdicts.json
   git add tests/baseline/verdicts.json
   git commit -m "owner: T-04c checker-v6 verdict baseline (R147, R149)"
   B=$(git rev-parse HEAD); echo "$B"
   ```
3. The gate: a copy taken from that commit, run from outside the tree, with every earlier record:
   ```
   D=$(mktemp -d) && git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
   python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" \
       --previous 52c59b5:tests/baseline/verdicts.json \
       --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json \
       --previous 4552fdc:tests/baseline/verdicts.json \
       --previous 61385e5:tests/baseline/verdicts.json \
       --previous 2dbbe4a:tests/baseline/verdicts.json \
       --previous 60132b2:tests/baseline/verdicts.json \
       --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-reference-20261117T045233Z/matrix.json \
       --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T045803Z/matrix.json \
       --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-plain-20261117T050323Z/matrix.json \
       --previous 7b2170e:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json \
       --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-reference-20261117T223046Z/matrix.json \
       --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T223608Z/matrix.json \
       --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-plain-20261117T224144Z/matrix.json \
       --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json \
       --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json \
       --previous 5bd9abd:docs/evidence/T-04b/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json \
       --previous fd430c2:docs/evidence/T-04b/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json; echo "exit=$?"
   rm -rf -- "${D:?}"
   ```
   Expected (the rehearsal's output is in `rehearsal-v6.txt`):
   - `exit=0`, and as the last line `baseline gate: PASS (every row equal, every guarded file unchanged before and
     after the checker ran)`;
   - `previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal`;
   - `previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json: 8 of 8 cells equal`;
   - `previous 4552fdc:...`, `61385e5:...`, `2dbbe4a:...` and `60132b2:tests/baseline/verdicts.json`: `55 of 55 cells
     equal` each (60132b2 is the checker-v5 baseline);
   - for each of the eleven matrix records: `25 of 25 cells equal`;
   - no `GATE FAIL` line. The guarded files that changed since each record are listed; they are not findings.
4. The tag, if the gate passed. It is made as `checker-v1` to `checker-v5` were: annotated, on the baseline commit.
   Not rehearsed.
   ```
   git tag -a checker-v6 -m "Frozen checker-v6 (T-04c, R147/R149: checker-v5's checker; the run gate checks a matrix run's source and freeze lines against its commit's git objects); baseline $B" "$B"
   ```

**Before step 2.** The gate of the owner's checker-v5 baseline `60132b2` does not pass at this HEAD, because milestone
1 changed files it guards (`host/a6_check.py`, `docs/checker-rules.md`). `rehearsal-v6.txt` records that check. Only
the owner's new baseline resolves it.

**After the tag** (R149): milestones 2 and 3 judge with checker-v6. `host/freeze_check.py` still knows only the
`checker-v5` and `checker-v4` tags, so `make matrix` would refuse to build after this card's changes. This card runs
no matrix; the next card that does teaches it `checker-v6` (OI-5, Q9).
