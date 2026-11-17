# T-04b: the owner's baseline step for checker-v4 (R135: "One owner baseline and the checker-v4 tag cover both, before LAB_FREEZE")

Prepared by the builder, not run by the builder in this repository. Only the owner writes `tests/baseline/` and makes
the tag. The steps were rehearsed in a throwaway clone under `/tmp`, deleted afterwards: `gate-trial.sh` runs this
file's code blocks 1-3 as they are written here, and checks what they print; its record is `rehearsal.txt`. Nothing
was copied back, and nothing was pushed.

## What it is
checker-v4 is checker-v3's rules (`git diff checker-v3 -- checker/` is empty) with the run gate changed: R134 (three
records the evidence check now refuses) and R135 (the controller-matrix suite), in `host/a6_check.py` and
`host/evidence.py` (`docs/checker-rules.md`, the checker-v4 paragraph; `checker-v4-approval.md` holds the hashes).
- The proposal, `proposed-baseline-v4.json`, is checker-v4's verdicts on the same committed run as the owner's
  checker-v3 baseline (`61385e5`): `docs/evidence/T-03c/runs/lab-20261116T222413Z`, rows C1-C9, I1, I2, rules K1-K5,
  55 cells, with the same four `--guard` files. It is 18 620 bytes, SHA-256
  `4fbcb733ab8a6f99dbe677162979b87ebd831113ab61b7592363cf94fcedfff8`, written by `checker/check.py baseline` at
  `8911cd1`.
- Its 55 cells equal the checker-v3 baseline's cell for cell. It differs from `tests/baseline/verdicts.json` in four
  lines only (`proposal-diff.txt`): `card` (`T-03c`, now `T-04b`, read from `locks/card`) and the hashes of the three
  files checker-v4 changed: `docs/checker-rules.md`, `host/a6_check.py`, `host/evidence.py`.
- The gate (step 3) also re-judges every earlier record, now including the three calibration matrix runs of T-04b
  (`verdicts/<run>/matrix.json` at `8911cd1`): so the owner's checker-v4 gate also holds reference's and logblock's
  calibration verdicts, and plain's.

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

("-" is "does not apply". I1's and I2's K4 FAIL is "no progress": the isolation probe and the forking controller are
test programs that do not drive, as in T-03b and T-03c.)

## The steps (a plain shell at the repository root, a clean tree: `git status --short` prints nothing)
1. Regenerate the proposal with checker-v4 and compare it. This prints `SAME`:
   ```
   python3 -I checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z \
       --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 \
       --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
       --guard target/include/lab_judge.h \
       | diff - docs/evidence/T-04b/proposed-baseline-v4.json && echo SAME
   ```
2. Commit it as the baseline, and keep the commit's hash:
   ```
   cp docs/evidence/T-04b/proposed-baseline-v4.json tests/baseline/verdicts.json
   git add tests/baseline/verdicts.json
   git commit -m "owner: T-04b checker-v4 verdict baseline (R134, R135)"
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
       --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-reference-20261117T045233Z/matrix.json \
       --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T045803Z/matrix.json \
       --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-plain-20261117T050323Z/matrix.json; echo "exit=$?"
   rm -rf -- "${D:?}"
   ```
   Expected (the rehearsal's output is in `rehearsal.txt`):
   - `exit=0`, and as the last line `baseline gate: PASS (every row equal, every guarded file unchanged before and
     after the checker ran)`;
   - `previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal`;
   - `previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json: 8 of 8 cells equal`;
   - `previous 4552fdc:tests/baseline/verdicts.json: 55 of 55 cells equal`;
   - `previous 61385e5:tests/baseline/verdicts.json: 55 of 55 cells equal` (the checker-v3 baseline);
   - for each of the three matrix records: `25 of 25 cells equal`;
   - no `GATE FAIL` line. The guarded files that changed since each record are listed; they are not findings.
4. The tag, if the gate passed. It is made as `checker-v1` to `checker-v3` were: annotated, on the baseline commit.
   Not rehearsed.
   ```
   git tag -a checker-v4 -m "Frozen checker-v4 (T-04b, R134, R135: checker-v3's rules, the run gate's R134 records and the matrix suite); baseline $B" "$B"
   ```

Before step 2, the gate of the owner's checker-v3 baseline `61385e5` does not pass at this HEAD, because checker-v4
changed files it guards. `rehearsal.txt` records that check. Only the owner's new baseline resolves it. After the tag,
`make matrix` records `checker_v4=<the tag's commit>` and refuses to build if any checker-v4 file differs from it
(`host/freeze_check.py`); LAB_FREEZE comes after that, when the lead has triaged the Codex re-check (R133).
