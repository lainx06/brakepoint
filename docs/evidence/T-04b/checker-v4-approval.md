# checker-v4: what the lead ruled, and the files it is built as (T-04b)

`docs/checker-rules.md` names this file as the holder of its own hash, the thresholds file's and the run gate's.

## What the lead ruled (verbatim from `plan.md`, section 10; the mirror path marked there as `<mirror>`)
- R134: "a6 pairs every motor WRITER open with its CLIENT device=motor access=w line (same tick, same pid, witness
  fields equal), and refuses a motor-write CLIENT with no WRITER open"; "a6 refuses a DENIED device=ctl line with
  writer_held other than 0"; "a6 refuses any CLIENT line in a replay section"; "Each: Codex's reproducer as a host
  test, red on 4419905, then green; one evidence mutant each."
- R135: "Q1 option A. The AI runs are judged by checker-v4 = checker-v3's rules (git diff checker-v3 --
  checker/rules.py empty) + R134 + the matrix suite in host/a6_check.py and host/evidence.py. One owner baseline and
  the checker-v4 tag cover both, before LAB_FREEZE. The card's A5 check becomes git diff checker-v4 -- checker/
  docs/checker-rules.md host/evidence.py host/a6_check.py (empty)."
- How the builder read "same pid" (a WRITER line has no pid; checked against the runner's SPAWN line) is plan.md's
  note N2, open to the lead's correction.

## The commits
- R134: `5c9cdeb` (a6, `docs/trace-format.md`, tests), records `f940800` (`redgreen-r134.txt`,
  `r134/a6-committed.txt`, `r134/evidence-mutants.txt`).
- The matrix suite: `be94658` (a6, `host/evidence.py`, `docs/checker-rules.md` and `docs/trace-format.md`, with the
  lab side: the Makefile, `host/qemu-run.sh`, lab_test's matrix mode, autorun's matrix case, the matrix tools),
  tests `a303b2d` and `b3c211b`, record `21a33a9` (`redgreen-matrix.txt`). `a6-committed-matrix.txt`: the a6 of
  `5c9cdeb` and of `8911cd1` accept the same 89 committed runs (none newly refused).
- `docs/checker-rules.md` was changed with the code, in `be94658` (the checker-v4 paragraph and "The run gate").

## The files
The SHA-256 of each file the baseline gate requires, at `8911cd1` (the commit the proposal was written at; no file
below changed after it):

| File | SHA-256 | Since checker-v3 |
|---|---|---|
| `docs/checker-rules.md` | `fadd23a4d0e0cd62602d016341327f7496ddcf8ba1c46f932661975549261ed7` | changed (the checker-v4 paragraph, the run gate) |
| `checker/thresholds.json` | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` | unchanged |
| `checker/check.py` | `250ceb19955696c7ff1a4d3cc96048ec71127cf9c19594eb81030d9e5222172b` | unchanged |
| `checker/evidence_in.py` | `ca244893da8a259fbe7c0bc56d43086fbde6a086faa806852981cad8e22993ae` | unchanged |
| `checker/report.py` | `f53bbfd572413a0257cb0ec24036b34b322fca1b08f1448ad9cd498a62798547` | unchanged |
| `checker/rules.py` | `dbdc4784b161ad196754ea5e766578c40d937eae49a9fd9769a824f24c855259` | unchanged |
| `host/baseline_gate.py` | `a165110aafe3644d1123a1e34b07e1d4598a094c85b75c5c86bad71b5ce70c1d` | unchanged |
| `host/evidence.py` | `b0575398bb6220f4e2ae52bd7255b50433300b93719f307dde893a964564e555` | changed (the matrix suite's folder name and make line) |
| `host/a6_check.py` | `3027fdd4b457d9ad73eebefbab77cf7b4ed880c2e0284df89f1948362da67704` | changed (R134; the matrix suite) |
| `host/src_stamp.py` | `746957d9b7c499f7a968bb2136ca39c11ae2f2487fb534a6db27e07722cdb434` | unchanged |
| `tests/host/sim_replay.c` | `d93c4938c31901f06b420d4d32c92b1399fbc5a9ddb1d171f6ecfe3912915906` | unchanged |
| `target/include/lab_judge.h` | `1aa913928d1806a15a11a184a24a5d0b643c28a13a496b9003e6a9f511a4e895` | unchanged |

"Unchanged" is `git diff --exit-code checker-v3 8911cd1 -- <file>` printing nothing; the checker-v3 hashes are those
of `tests/baseline/verdicts.json` at `61385e5`. `git diff checker-v3 -- checker/` is empty, so the code of K1-K5 and
the thresholds are checker-v3's (tested: `tests/host/test_t04b_matrix_source.py`, `CheckerV4IsCheckerV3sRules`).

## Not done here
The tag `checker-v4` and the baseline commit are the owner's (`owner-baseline.md`, steps 2 and 4).
