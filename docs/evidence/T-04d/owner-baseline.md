# T-04d: the owner's baseline step for checker-v7 (R165: "the owner baselines and tags **checker-v7** ... before any run of this card")

Prepared by the builder, not run by the builder in this repository. Only the owner writes `tests/baseline/` and makes
the tag. The steps were rehearsed in a throwaway clone from `mktemp -d`, deleted afterwards, with nothing copied back and
nothing pushed: `gate-trial-v7.sh` runs this file's code blocks 1-3 as they are written here and checks what they
print; its record is `rehearsal-v7.txt`. T-04c's `owner-baseline.md` stays as it was committed.

## What it is
checker-v7 is checker-v6's checker. `git diff checker-v6 -- checker/` is empty, `checker/rules.py` included (R165).
Milestone 1 (`f60f2b5`) changed:
- the run gate, `host/a6_check.py`: a matrix run's checker lines are those of the newest checker tag that reaches its
  commit (R165), in place of the fixed checker_v4/checker_v5 choice;
- `host/freeze_check.py`, which the run gate imports and the baseline already guards: the one rule for "the newest
  checker tag" (`newest_checker_tag`), used by the build's freeze check too;
- the rules document's text, `docs/checker-rules.md` (the checker-v7 paragraph, and one sentence under "The run gate").

`checker-v7-approval.md` holds the hashes.

**The proposal, `proposed-baseline-v7.json`:**
- It is checker-v7's verdicts on the same committed run as the owner's earlier baselines,
  `docs/evidence/T-03c/runs/lab-20261116T222413Z`: rows C1-C9, I1 and I2, rules K1-K5, 55 cells.
- It guards the same five `--guard` files as the checker-v6 baseline.
- It is 18 716 bytes, SHA-256 `3c26d9f731946dfc4d3b84168032fbe276e30589f16de37a4bb740039c6b29ff`, written by
  `checker/check.py baseline` at `f60f2b5`.
- Its 55 cells equal the checker-v6 baseline's (`dac28f4`) cell for cell.
- It differs from `tests/baseline/verdicts.json` in four places only (`proposal-diff-v7.txt`): the card (`T-04c` ->
  `T-04d`), and the hashes of `docs/checker-rules.md`, `host/a6_check.py` and `host/freeze_check.py`.

**What the gate re-judges (step 3):** every earlier record: the six earlier baselines (checker-v1 to checker-v6), T-05's
record, the eleven committed T-04b matrix records, and T-04c's nine committed checker-v6 records (the eight report runs
and T-04c's own lab run), with the changed run gate.

## The steps (a plain shell at the repository root, a clean tree: `git status --short` prints nothing)
1. Regenerate the proposal with checker-v7 and compare it. This prints `SAME`:
   ```
   python3 -I checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z \
       --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 \
       --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
       --guard target/include/lab_judge.h --guard host/freeze_check.py \
       | diff - docs/evidence/T-04d/proposed-baseline-v7.json && echo SAME
   ```
2. Commit it as the baseline, and keep the commit's hash:
   ```
   cp docs/evidence/T-04d/proposed-baseline-v7.json tests/baseline/verdicts.json
   git add tests/baseline/verdicts.json
   git commit -m "owner: T-04d checker-v7 verdict baseline (R165)"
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
       --previous dac28f4:tests/baseline/verdicts.json \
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
       --previous fd430c2:docs/evidence/T-04b/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json \
       --previous 0939642:docs/evidence/T-04c/verdicts/lab-20261114T043339Z/matrix.json \
       --previous 0939642:docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.json \
       --previous 0939642:docs/evidence/T-04c/verdicts/matrix-reference-20261117T223046Z/matrix.json \
       --previous 0939642:docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z/matrix.json \
       --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json \
       --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json \
       --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json \
       --previous 0939642:docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json \
       --previous a62120b:docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json; echo "exit=$?"
   rm -rf -- "${D:?}"
   ```
   Expected (the rehearsal's output is in `rehearsal-v7.txt`):
   - `exit=0`, and as the last line `baseline gate: PASS (every row equal, every guarded file unchanged before and
     after the checker ran)`;
   - `previous 52c59b5:tests/baseline/verdicts.json: 32 of 32 cells equal`;
   - `previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json: 8 of 8 cells equal`;
   - `previous 4552fdc:tests/baseline/verdicts.json: 55 of 55 cells equal`;
   - `previous 61385e5:tests/baseline/verdicts.json: 55 of 55 cells equal`;
   - `previous 2dbbe4a:tests/baseline/verdicts.json: 55 of 55 cells equal`;
   - `previous 60132b2:tests/baseline/verdicts.json: 55 of 55 cells equal`;
   - `previous dac28f4:tests/baseline/verdicts.json: 55 of 55 cells equal`;
   - `previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-reference-20261117T045233Z/matrix.json: 25 of 25 cells equal`;
   - `previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T045803Z/matrix.json: 25 of 25 cells equal`;
   - `previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-plain-20261117T050323Z/matrix.json: 25 of 25 cells equal`;
   - `previous 7b2170e:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json: 25 of 25 cells equal`;
   - `previous f19a98a:docs/evidence/T-04b/verdicts/matrix-reference-20261117T223046Z/matrix.json: 25 of 25 cells equal`;
   - `previous f19a98a:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T223608Z/matrix.json: 25 of 25 cells equal`;
   - `previous f19a98a:docs/evidence/T-04b/verdicts/matrix-plain-20261117T224144Z/matrix.json: 25 of 25 cells equal`;
   - `previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json: 25 of 25 cells equal`;
   - `previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json: 25 of 25 cells equal`;
   - `previous 5bd9abd:docs/evidence/T-04b/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json: 25 of 25 cells equal`;
   - `previous fd430c2:docs/evidence/T-04b/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json: 25 of 25 cells equal`;
   - `previous 0939642:docs/evidence/T-04c/verdicts/lab-20261114T043339Z/matrix.json: 10 of 10 cells equal`;
   - `previous 0939642:docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.json: 55 of 55 cells equal`;
   - `previous 0939642:docs/evidence/T-04c/verdicts/matrix-reference-20261117T223046Z/matrix.json: 25 of 25 cells equal`;
   - `previous 0939642:docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z/matrix.json: 25 of 25 cells equal`;
   - `previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json: 25 of 25 cells equal`;
   - `previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json: 25 of 25 cells equal`;
   - `previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json: 25 of 25 cells equal`;
   - `previous 0939642:docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json: 25 of 25 cells equal`;
   - `previous a62120b:docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json: 55 of 55 cells equal`;
   - no `GATE FAIL` line. The guarded files that changed since each record are listed; they are not findings.
4. The tag, if the gate passed. It is made as `checker-v1` to `checker-v6` were: annotated, on the baseline commit.
   Not rehearsed.
   ```
   git tag -a checker-v7 -m "Frozen checker-v7 (T-04d, R165: checker-v6's checker; the run gate accepts the newest checker tag that is an ancestor of the run's commit); baseline $B" "$B"
   ```

**Before step 2.** The gate of the owner's checker-v6 baseline `dac28f4` does not pass at this HEAD, because milestone 1
changed files it guards (`host/a6_check.py`, `host/freeze_check.py`, `docs/checker-rules.md`). `rehearsal-v7.txt`
records that check. Only the owner's new baseline resolves it.

**After the tag** (R165): everything this card judges uses checker-v7. `host/freeze_check.py . T-04d` then prints
`checker_v7=<the baseline commit>` and `checker_v7_changed_files=0`, with no further edit (it learned the rule once).
The trial run (R199) and LAB_FREEZE 3 come after the tag.
