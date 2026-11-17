# T-04b A7 (R136): make lab and make sim, each once, at 395298b -- results

As lab-sim-prerun.md expected; nothing re-run. In emulation, under the assumptions listed there.

## The runs
- `lab-20261117T151749Z`: COMPLETE, make exit 0 (`lab-make.txt`), `TESTS total=15 pass=15 fail=0 inconclusive=0`, DONE rc=0, kernel traces of C6 and C7 captured (state ok).
- `sim-20261117T152814Z`: COMPLETE, make exit 0 (`sim-make.txt`), `TESTS total=21 pass=21 fail=0 inconclusive=0`, DONE rc=0.

## The evidence check
```
$ python3 -I host/a6_check.py docs/evidence/T-04b/runs --only lab-20261117T151749Z --only sim-20261117T152814Z   (GIT_* removed)
A6 PASS run=lab-20261117T151749Z (acceptance)
  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob db6c86f78714; core 395298b:target/include
A6 PASS run=sim-20261117T152814Z (acceptance)
  rule 9: replay driver tests/host/sim_replay.c at HEAD, blob db6c86f78714; core 395298b:target/include
A6 PASS (2 run(s) checked, 0 failed)
exit=0
```

## The lab run's verdicts against the owner's checker-v4 baseline
`python3 -I checker/check.py baseline docs/evidence/T-04b/runs/lab-20261117T151749Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py --guard target/include/lab_judge.h` (exit 0) -> `lab-20261117T151749Z-verdicts.json`: its 55 cells (applies, verdict) equal `tests/baseline/verdicts.json` at `2dbbe4a` cell for cell (55 equal, 0 differ; compared by row and rule).

## The baseline gate, from outside the tree, and the checker-v4 diff
```
$ B=2dbbe4a; D=$(mktemp -d); git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"; python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"   (GIT_* removed)
baseline gate: the baseline of commit 2dbbe4acdc3250b9f921a3974ad320c9b05e8736
baseline gate: HEAD 395298bd7f99b3eee4cef2d4490f11dc86f775f9, run in a snapshot
baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)
exit=0

$ git diff --stat checker-v4 -- checker/ docs/checker-rules.md host/evidence.py host/a6_check.py
exit=0 (0: empty)
```
