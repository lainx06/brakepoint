# T-04a: the proposed verdict baseline, for the owner (R55; regenerated after R63)

`proposed-baseline.json` is what the checker prints for T-03a's recorded lab run. The builder never writes
`tests/baseline/`: the owner reviews this file and commits it as `tests/baseline/verdicts.json`.

Regenerated after ruling R63 (the fixes of the Codex round, `r63/r63.md`). The baseline guards the SHA-256 of
`checker/evidence_in.py` (the row gate's new checks, B-T04a-01), `docs/checker-rules.md` (R63's text) and
`host/baseline_gate.py` (the new gate, B-T04a-03 and -04), so those three lines changed; every row is as before
(`r63/recheck.txt`). SHA-256 of `proposed-baseline.json` now:
`4b9997c43ba927f73b521a3456fa1e82ab49272ec5e8c2d3e4f493c5750a3479` (11741 bytes). The owner's baseline of `eb9ece6`
(the R60 file) no longer passes the gate: it guards the old three files. The gate fails (exit 1) until the owner
commits this one.

## What it holds
Counts from a listing made again for this file after R63 (`python3 -I -c` over the JSON, printed as rows / PASS /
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

## What the gate does with it (R55, R63)
A copy of `host/baseline_gate.py` taken from the baseline's commit and run from outside the tree, with
`--baseline-commit <that commit's hash>`:
- reads the baseline from that commit, never from the working copy, and requires the working copy's and HEAD's
  `tests/baseline/verdicts.json` to be the same bytes (Codex finding B-T04a-04);
- requires the whole grid, every judged row x K1-K4, once each, before it starts the checker;
- copies HEAD into a snapshot in a temporary folder and runs the snapshot's checker there; hashes every guarded file
  and run file in the snapshot and in the working copy before the checker starts and again after it exited (Codex
  finding B-T04a-03); HEAD must not move meanwhile.
It fails (exit 1) until the owner regenerates the baseline when: a verdict moved toward PASS (FAIL -> INCONCLUSIVE,
FAIL -> PASS, INCONCLUSIVE -> PASS); a row is gone or renamed, or its "applies" changed; any guarded file or run file
changed or is gone, before or while the checker ran; `checker/` holds a Python file the baseline does not guard; the
named commit is not a commit or has no baseline, or the baseline is malformed or its grid not whole; or the copy
being run is not the gate the baseline records. Any other difference (a verdict moved away from PASS, a new row) is
exit 3. Exit 0 means every row is equal and nothing changed. Without `--baseline-commit` it exits 2; `--baseline
FILE` no longer exists.

## Checked by the builder (sandbox), on `55e52ba` with this `proposed-baseline.json`
`r63/owner-steps-check.sh` makes steps 2 and 3 below in a scratch clone (never in this tree) and runs the old gate
and the old baseline against it; its output is `r63/owner-steps-check.txt`:
- steps 2 and 3 in the scratch clone: `baseline gate: PASS (every row equal, every guarded file unchanged before and
  after the checker ran)`, exit 0;
- the gate of `eb9ece6`, run as before (`--repo` only), on the same clone: exit 1;
- the new gate with `--baseline-commit eb9ece6` (the owner's R60 baseline): exit 1.

## The owner's steps (plain shell, from the repository root)
1. Read `proposed-baseline.json` against `calibration.md` and `r63/r63.md`. Optionally regenerate it and compare;
   this prints nothing if they are equal:
   ```
   python3 -I checker/check.py baseline docs/evidence/T-03a/runs/lab-20261113T155416Z \
       --rows C1,C2,C3,C4,C5,C6,C7,C8 \
       --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py \
       | diff - docs/evidence/T-04a/proposed-baseline.json
   ```
2. Commit it as the baseline, and keep the commit's hash:
   ```
   cp docs/evidence/T-04a/proposed-baseline.json tests/baseline/verdicts.json
   git add tests/baseline/verdicts.json
   git commit -m "owner: T-04a verdict baseline (R63)"
   B=$(git rev-parse HEAD)
   ```
3. Run the gate from outside the tree, naming that commit (expected: three lines, the last
   `baseline gate: PASS (...)`, and `exit=0`):
   ```
   D=$(mktemp -d)
   git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
   python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" ; echo "exit=$?"
   rm -rf -- "${D:?}"
   ```
   It takes about as long as the checker (a few seconds) plus a copy of the repository into the temporary folder.
4. Tell the builder (same terminal).

Not run by the builder: steps 2 and 3 on the real `tests/baseline/` (owner only). UNVERIFIED until the owner runs
them; the same steps passed in a scratch clone, as shown above.
