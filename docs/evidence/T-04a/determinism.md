# T-04a determinism and the A3 copies of the recorded run

## Same inputs, same reports (WORKFLOW "Evidence checks": determinism, second clone)
`bash docs/evidence/T-04a/determinism.sh` -> exit 0 (`determinism.txt`):
```
committed calibration: 18 files, none empty
second run, same tree: 18 files, byte-identical to the committed calibration
second path: a clone of HEAD bd5d7dd
run from the second path: 18 files, byte-identical to the committed calibration
determinism: PASS
```
- Before each comparison the script asserts that both sides hold 18 files and that none is empty.
- The second path is a fresh `git clone` of HEAD in a temporary folder, so a report that held an absolute path or
  depended on the working tree would differ. The reports hold no clock and no absolute path.
- What this shows: the checker's verdicts and reports are a function of the recorded run and the committed files.
  It is not a claim about the lab run itself: a new lab run can differ, because live timing decides which tick a
  command lands in ("replayable scenarios do not mean repeatable scheduling", `docs/trace-format.md`).

## Missing or broken evidence on copies of the recorded run (A3)
`python3 -I docs/evidence/T-04a/a3_copies.py` -> exit 0 (`inconclusive.txt`). Each case copies the committed run
into a temporary folder, makes one edit there and runs the checker's command line on the copy; the committed run is
not touched.

| Case | The one edit | PASS | FAIL | INCONCLUSIVE | The run gate's reason (first a6 line) |
|---|---|---|---|---|---|
| control | none | 20 | 4 | 0 | (the gate passed; the matrix equals the calibration's) |
| corrupt | a BEGIN marker inside `simd.C2` | 0 | 0 | 32 | `plant-trace line 'SCENARIO' outside a simd section` |
| lost | `simd.C2`'s SUMMARY says `lost=1 complete=0` | 0 | 0 | 32 | `Q12: TEST C2 judged a trace with sha256 ..., but the printed simd.C2 has ...` |
| a6-failure | `result.txt` says `status=TIMEOUT` | 0 | 0 | 32 | `result.txt status=TIMEOUT (not COMPLETE)` |
| replay | one TRACE position of `simd.C6` changed | 0 | 0 | 32 | `Q12: TEST C6 judged a trace with sha256 ..., but the printed simd.C6 has ...` |
| no-fault-line | `simd.C4`'s FAULT F2 line removed | 0 | 0 | 32 | `Q12: TEST C4 judged a trace with sha256 ..., but the printed simd.C4 has ...` |

- In every edited case all 32 cells (8 rows x 4 rules) are INCONCLUSIVE: with the run gate refused, not even "does
  not apply" is given.
- On the recorded run a6 names its trace-hash check (Q12) first, because any edit of a section changes its hash.
  The more specific reasons (a SUMMARY that is incomplete, a replay that does not match, a missing FAULT line) are
  each asserted with their own message in the host tests, where the made-up run's hashes are recomputed:
  `tests/host/test_checker_report.py` (the pipeline), `tests/host/test_checker_gates.py` (the row gate and the run
  gate) and `tests/host/test_checker_rules.py` (K3 without its FAULT line).
