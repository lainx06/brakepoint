# T-13a step 5b: the acceptance script, committed after its trial and before its recorded run (NEXT B1)

Files: `docs/evidence/T-13a/acceptance.py` (A1-A3, and A5's path check for given ranges), `trial/acceptance-try.txt`
(the trial's output) and `trial/acceptance-try.diff` (the trial copy against the committed script: four lines).

Why now: a record names its script's sha256, so the script is final before its recorded run (T-17's lesson), and an
acceptance script is tried once before it is committed (T-05's). Its recorded run is step 6's, after the merge,
against the swapped `checker/`.

## The trial (checker8, before the swap)
A copy in `build/` with four lines changed (`trial/acceptance-try.diff`): its own output folder; the direct checker
run with `checker8/check.py` (this tree's `checker/check.py` is checker-v7's until the swap); and
`host/verify_planted.py` read from `build/t13a/vp/host/`, a scratch copy of this tree's `host/` with T-12b's two
swap patches applied (`patch -p1 --fuzz=0` of `docs/evidence/T-12b/swap/patches/30-host-verify_compare.py.diff` and
`30-host-verify_planted.py.diff`, both exit 0). Command: `python3 -I -B build/t13a/draft/acceptance_try3.py
589f417..HEAD` (HEAD 255a95c). Result: `A1=PASS`, `A2=PASS`, `A3=PASS`, `A5paths=PASS`, `ACCEPTANCE=PASS (4 items)`,
exit 0. In the trial's header, the `checker/*.py` hashes are checker-v7's files, which the trial did not run, and the
script's own hash is `missing` (the trial ran a copy under `build/`).

Two trials before it found faults of the trial and the script, none of the command:
- try 2: `host/verify_planted.py plant` exited 1 with nothing on stdout: the scratch `host/` held only the two patched
  files, and `verify_compare.py` imports `src_stamp`. The script printed only the child's stdout, so its message was
  hidden: the script now prints the child's stderr too (the committed line), and the scratch copy holds all of
  `host/`.
- try 1 (no verify_planted.py in the tree, so its twin check did not run): PASS.

## Per-commit
Lists search (`suite/lists-s5b.txt`): host/a5-check.sh item 4 takes the 3 files (no absolute path or login word:
checked). `index_matches_tree=YES` (3 files, all added). Fast set (step 5's): PASS 133 tests.
Suite (suite-par): PASS 2575 tests, hero 56 (`suite/summary-s5b.txt`).
