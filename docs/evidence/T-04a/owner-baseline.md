# T-04a: the proposed verdict baseline, for the owner (R55)

`proposed-baseline.json` is what the checker prints for T-03a's recorded lab run. The builder never writes
`tests/baseline/`: the owner reviews this file and commits it as `tests/baseline/verdicts.json`.

Regenerated after ruling R60 (`r60.md`): `docs/checker-rules.md` was corrected on two points of wording, and the
baseline guards that file's SHA-256. One line of `proposed-baseline.json` changed, that hash; every row is as
before. SHA-256 of `proposed-baseline.json` now: `75fc288b275da275e8ea3f0a111c73de30c3a82241e49e51fb73b6fbbc8a7c54`.

## What it holds
Counts from a listing made again for this file after R60 (`python3 -I -c` over the JSON, printed as rows / PASS /
FAIL / INCONCLUSIVE / does-not-apply / guarded files / run files): `32 20 4 0 8 16 11`.
- **32 rows**: 8 runs (C1-C8) x 4 rules. Each has the controller and its hash, the scenario, the fault, the rule,
  and either a verdict or `"applies": false`.
- **4 FAIL**: C3 (`buggy-fast` on `f1.scn`) K1 and K2; C7 (`logblock` on `f5.scn`) K1 and K2. These are the two
  deliberate mutations. **20 PASS**, **0 INCONCLUSIVE**, **8 "does not apply"** (C1 has no person; six rows declare
  no F2 or F3 fault).
- **The run**: `docs/evidence/T-03a/runs/lab-20261113T155416Z`, with the SHA-256 of each of its 11 files.
- **16 guarded files**: the checker's four programs, `checker/thresholds.json`, `docs/checker-rules.md`,
  `host/evidence.py`, the lab's evidence check and its helpers (`host/a6_check.py`, `host/src_stamp.py`,
  `tests/host/sim_replay.c`), the gate itself (`host/baseline_gate.py`), and the five fixtures the rows ran.

## What the gate does with it
A copy of `host/baseline_gate.py`, run from outside the tree, fails (exit 1) until the owner regenerates the
baseline when: a verdict moved toward PASS (FAIL -> INCONCLUSIVE, FAIL -> PASS, INCONCLUSIVE -> PASS); a row is gone
or renamed, or its "applies" changed; any guarded file or run file changed or is gone; `checker/` holds a Python
file the baseline does not guard; or the copy being run is not the gate the baseline records. Any other difference
(a verdict moved away from PASS, a new row) is exit 3. Exit 0 means every row is equal and nothing changed.

## Checked by the builder (sandbox), again after R60 (on `11f9d53` with the corrected document; `r60-gate.txt`)
```
$ python3 -I checker/check.py baseline docs/evidence/T-03a/runs/lab-20261113T155416Z \
      --rows C1,C2,C3,C4,C5,C6,C7,C8 \
      --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
      > docs/evidence/T-04a/proposed-baseline.json            -> exit 0
$ D=$(mktemp -d) && git show HEAD:host/baseline_gate.py > "$D/baseline_gate.py"
$ python3 -I "$D/baseline_gate.py" --repo . --baseline docs/evidence/T-04a/proposed-baseline.json
baseline gate: PASS (every row equal, every guarded file unchanged)                    -> exit 0
$ python3 -I host/baseline_gate.py --repo . --baseline docs/evidence/T-04a/proposed-baseline.json
GATE FAIL: REFUSED: this gate file is inside the tree it checks. [...]                  -> exit 1
$ python3 -I "$D/baseline_gate.py" --repo .          (no tests/baseline/verdicts.json yet)
GATE FAIL: the baseline verdicts.json is missing or is not strict JSON                  -> exit 1
```
The gate's other conditions (each move toward PASS, a removed or renamed row, each guarded file) are shown one by
one in `tests/host/test_checker_baseline_gate.py`, and by the gate mutants gm1-gm3 in `mutation.md`.

## The owner's steps (plain shell, from the repository root)
1. Read `proposed-baseline.json` against `calibration.md` and `r60.md`. Optionally regenerate it and compare; this
   prints nothing if they are equal:
   ```
   python3 -I checker/check.py baseline docs/evidence/T-03a/runs/lab-20261113T155416Z \
       --rows C1,C2,C3,C4,C5,C6,C7,C8 \
       --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
       | diff - docs/evidence/T-04a/proposed-baseline.json
   ```
2. Commit it as the baseline:
   ```
   mkdir -p tests/baseline
   cp docs/evidence/T-04a/proposed-baseline.json tests/baseline/verdicts.json
   git add tests/baseline/verdicts.json
   git commit -m "owner: T-04a verdict baseline"
   ```
3. Run the gate from outside the tree (expected: `baseline gate: PASS`, exit 0):
   ```
   D=$(mktemp -d)
   git show HEAD:host/baseline_gate.py > "$D/baseline_gate.py"
   python3 -I "$D/baseline_gate.py" --repo . ; echo "exit=$?"
   rm -rf -- "${D:?}"
   ```
4. Tell the builder (same terminal). What is left on this card is commit 9: the gate on the owner's baseline,
   `acceptance-checks.sh` and `report.md`.

Not run by the builder: steps 2 and 3 on the real `tests/baseline/` (owner only). UNVERIFIED until the owner runs
them; the same gate passed on the proposed file given by `--baseline`, as shown above.
