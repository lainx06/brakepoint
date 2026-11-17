# T-04b: the owner's baseline step for checker-v5 (R141 #3: "the result is checker-v5 ... Prepare owner-baseline.md for it, rehearsed in a /tmp clone")

Prepared by the builder, not run by the builder in this repository. Only the owner writes `tests/baseline/` and makes
the tag. The steps were rehearsed in a throwaway clone under `/tmp`, deleted afterwards, with nothing copied back and
nothing pushed:
- `gate-trial-v5.sh` runs this file's code blocks 1-3 as they are written here, and checks what they print;
- its record is `rehearsal-v5.txt`.

The checker-v4 file, `owner-baseline.md`, stays as it was committed.

## What it is
checker-v5 is checker-v4's checker. `git diff checker-v4 -- checker/` is empty, `checker/rules.py` included. R141
changed the run gate (`host/a6_check.py`) and lab_test's I1 judge (`target/include/lab_judge.h`). Both are guarded
files: the probe's descriptor report, and the checker_v5 freeze lines of a later matrix run (`docs/checker-rules.md`,
the checker-v5 paragraph; `checker-v5-approval.md` holds the hashes).

**The proposal, `proposed-baseline-v5.json`:**
- It is checker-v5's verdicts on the same committed run as the owner's earlier baselines,
  `docs/evidence/T-03c/runs/lab-20261116T222413Z`: rows C1-C9, I1 and I2, rules K1-K5, 55 cells, with the same four
  `--guard` files.
- It is 18 620 bytes, SHA-256 `f794a3d22e283cf83a66fd95db9e983ea36290fcc35e9cb1e3e7610bfb77b7bd`, written by
  `checker/check.py baseline` at `d5aceed`.
- Its 55 cells equal the checker-v4 baseline's (`2dbbe4a`) cell for cell.
- It differs from `tests/baseline/verdicts.json` in three lines only: the hashes of the three guarded files R141
  changed, `docs/checker-rules.md`, `host/a6_check.py` and `target/include/lab_judge.h`. The card is `T-04b` in both.
- The run predates R141, so a6 judges its I1 section as before.

**What the gate re-judges (step 3):** every earlier record, now including checker-v4's baseline and ai-patch-1's matrix
run (`verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json`, committed at `7b2170e`). So the owner's checker-v5
gate also holds that run's verdicts and the three calibration runs'.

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
1. Regenerate the proposal with checker-v5 and compare it. This prints `SAME`:
   ```
   python3 -I checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z \
       --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 \
       --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
       --guard target/include/lab_judge.h \
       | diff - docs/evidence/T-04b/proposed-baseline-v5.json && echo SAME
   ```
2. Commit it as the baseline, and keep the commit's hash:
   ```
   cp docs/evidence/T-04b/proposed-baseline-v5.json tests/baseline/verdicts.json
   git add tests/baseline/verdicts.json
   git commit -m "owner: T-04b checker-v5 verdict baseline (R141)"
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
       --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-reference-20261117T045233Z/matrix.json \
       --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T045803Z/matrix.json \
       --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-plain-20261117T050323Z/matrix.json \
       --previous 7b2170e:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json; echo "exit=$?"
   rm -rf -- "${D:?}"
   ```
   Expected (the rehearsal's output is in `rehearsal-v5.txt`):
   - `exit=0`, and as the last line `baseline gate: PASS (every row equal, every guarded file unchanged before and
     after the checker ran)`;
   - `previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal`;
   - `previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json: 8 of 8 cells equal`;
   - `previous 4552fdc:tests/baseline/verdicts.json: 55 of 55 cells equal`;
   - `previous 61385e5:tests/baseline/verdicts.json: 55 of 55 cells equal`;
   - `previous 2dbbe4a:tests/baseline/verdicts.json: 55 of 55 cells equal` (the checker-v4 baseline);
   - for each of the four matrix records: `25 of 25 cells equal`;
   - no `GATE FAIL` line. The guarded files that changed since each record are listed; they are not findings.
4. The tag, if the gate passed. It is made as `checker-v1` to `checker-v4` were: annotated, on the baseline commit.
   Not rehearsed.
   ```
   git tag -a checker-v5 -m "Frozen checker-v5 (T-04b, R141: checker-v4's checker, the run gate's and lab_test's I1 judge's descriptor report after finding F-3); baseline $B" "$B"
   ```

**Before step 2.** The gate of the owner's checker-v4 baseline `2dbbe4a` does not pass at this HEAD, because R141
changed files it guards. `rehearsal-v5.txt` records that check. Only the owner's new baseline resolves it.

**After the tag** (R141 #4):
- `host/freeze_check.py` checks checker-v5, the newest tag, and `make matrix` records `checker_v5=<the tag's commit>`.
  It refuses to build if any checker-v5 file differs from the tag.
- The builder then records the new LAB_FREEZE in `lab-freeze-2.txt` (the committed `lab-freeze.txt` is not
  rewritten). Then, each once, with a pre-run record and the PC idle: `make lab`, `make sim`, the three calibration
  matrices, ai-patch-1 again, and ai-patch-2.
