# checker-v5: what the lead ruled, and the files it is built as (T-04b)

`docs/checker-rules.md` names this file as the holder of its own hash, the thresholds file's and the run gate's.

## What the lead ruled (verbatim from `plan.md`, section 16)
- R141 #1: "Fix: lab_test.c opens runner.<label>.trace with O_CLOEXEC and its fork child closes the original fd after
  dup2. Defence in depth: before the spawn, the runner sets FD_CLOEXEC on every descriptor above 2 it did not open for
  the controller (cite the QNX 8.0 docs for the calls); if it cannot, it refuses to spawn and the row is INCONCLUSIVE
  inherited_descriptor."
- R141 #2: "Guard: boundary_probe reports every descriptor >= 3 open at its start; I1 FAILs if any is open (definite
  evidence). a6's I1 table and lab_judge.h learn the action. Red then green, including a mutant that drops the
  O_CLOEXEC and must make I1 FAIL."
- R141 #3: "These change baseline-guarded files: the result is checker-v5 (git diff checker-v4 -- checker/rules.py
  empty). Prepare owner-baseline.md for it, rehearsed in a /tmp clone."

## The commits
- The fix, the guard and checker-v5's code, with their tests and the three lab documents: `d5aceed`.
- The red/green records (`r141/redgreen-r141fix.txt`, `r141/redgreen-r141guard.txt`) and this file: the commit
  after it, with `proposed-baseline-v5.json` and `owner-baseline-v5.md`.

## The files
The SHA-256 of each file the baseline gate requires, at `d5aceed` (the commit the proposal was written at; no file
below changed after it):

| File | SHA-256 | Since checker-v4 |
|---|---|---|
| `docs/checker-rules.md` | `529cbb0ad1b6bbd0f86bc19accaed4c10b23d2c6cead51dde4ee44bce962842f` | changed (the checker-v5 paragraph; the run gate's I1 and matrix sentence) |
| `checker/thresholds.json` | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` | unchanged |
| `checker/check.py` | `250ceb19955696c7ff1a4d3cc96048ec71127cf9c19594eb81030d9e5222172b` | unchanged |
| `checker/evidence_in.py` | `ca244893da8a259fbe7c0bc56d43086fbde6a086faa806852981cad8e22993ae` | unchanged |
| `checker/report.py` | `f53bbfd572413a0257cb0ec24036b34b322fca1b08f1448ad9cd498a62798547` | unchanged |
| `checker/rules.py` | `dbdc4784b161ad196754ea5e766578c40d937eae49a9fd9769a824f24c855259` | unchanged |
| `host/baseline_gate.py` | `a165110aafe3644d1123a1e34b07e1d4598a094c85b75c5c86bad71b5ce70c1d` | unchanged |
| `host/evidence.py` | `b0575398bb6220f4e2ae52bd7255b50433300b93719f307dde893a964564e555` | unchanged |
| `host/a6_check.py` | `79a948656b8eb922cd10d01e4d5ea2382a1f53af6d5136bf0bc785da22796cc7` | changed (the probe's descriptor report; `PRE_R141_I1_RUNS`; `MATRIX_V4_RUNS` and the checker_v5 manifest lines) |
| `host/src_stamp.py` | `746957d9b7c499f7a968bb2136ca39c11ae2f2487fb534a6db27e07722cdb434` | unchanged |
| `tests/host/sim_replay.c` | `d93c4938c31901f06b420d4d32c92b1399fbc5a9ddb1d171f6ecfe3912915906` | unchanged |
| `target/include/lab_judge.h` | `bb484b2995837dbd190fe8112cbd6cad8606e637121c9b4c9aac5d26f776ab62` | changed (`lj_i1_fds`, called by `lj_judge_i1`; `lj_runner_rc_reason`) |

"Unchanged" is `git diff --quiet checker-v4 -- <file>` exiting 0. `git diff checker-v4 -- checker/` is empty, so the
code of K1-K5 and the thresholds are checker-v4's, which were checker-v3's.

## What checker-v5 judges differently, and what it does not
- **The same committed evidence, the same results.** a6's output on every committed runs folder (T-01 to T-05) is
  byte-identical at `0d9df1c` and at `d5aceed`.
  - What was compared: the eight outputs of `python3 -I host/a6_check.py docs/evidence/<card>/runs`, run with each
    tree's own a6 and `lab_judge.h`.
  - Why: no committed run was made after R141, so none is required to carry the report.
- **The proposal.** Its 55 cells equal checker-v4's baseline (`2dbbe4a`) cell for cell, and its only differences are
  the three hashes above (`owner-baseline-v5.md`).
- **Newly refused or newly judged:** an I1 run made after R141 without the probe's descriptor report (INCONCLUSIVE
  reading), with an inherited descriptor (FAIL reading), and a matrix run made after R141 without the checker_v5 freeze
  lines.

## Not done here
The tag `checker-v5` and the baseline commit are the owner's (`owner-baseline-v5.md`, steps 2 and 4). The new
LAB_FREEZE (`lab-freeze-2.txt`) comes after the tag (R141 #4).
