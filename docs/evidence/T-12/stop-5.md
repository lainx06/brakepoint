# T-12 stop 5: the step-5 suite fails G3-v5 (R381's named contract-5 files)

NEXT 109 item 4: a result differs from a ruling, so the builder stops. Step 5 is not committed. This commit holds only
these facts. HEAD before this commit: `f088b27` (step 4).

## What happened
Step 5 (checker-v8-pre's K1, K7, K2, K3 and K4, plan section 10 step 5) was staged as 74 files
(`stop-5/step5-files.sha256`, `stop-5/index-step5.txt`: `index_matches_tree=YES (74 files: 73 added, 1 changed, 0
unchanged against HEAD)`). The step's own record had passed: red 1 `FAILED (errors=1)`, `exit=5`; red 2 `MUTANTS
caught=12 of 12`; green `OK`, `exit=0`; `LISTED=0` (the held records, below). Then the suite ran:

`timeout 3700 bash --norc docs/evidence/T-12/suite.sh step5`, then
`python3 -I -B docs/evidence/T-12/suite_summary.py step5` (`stop-5/suite-step5.txt`, its last line `SUITE=FAIL`):
- host: `Ran 1966 tests in 1007.783s`, `FAILED (failures=1)`, `host-test exit=2`; one result line ends FAIL:
  `test_g3_committed_files_as_before (test_t11b_grammar.TestCommitted.test_g3_committed_files_as_before) ... FAIL`;
- hero: `hero-test: PASS (56 tests, 0 skipped)`, `hero-test exit=0`;
- R311 check 0, R305 kernel-log lines matching 0, the hash list `74 files OK, 0 not` after the run.

The failure (`stop-5/suite-step5-host-excerpt.txt`, made from the uncommitted host record, which is named by its sha256
`493a9e3b...`, by `python3 -I -B docs/evidence/T-12/stop5_excerpt.py`):
`AssertionError: G3-v5: the committed contract-5 files without an allowance key taken: 41 [...], R381 names 18 [...]`.

The lists compared (`stop-5/g3-lists.txt`, same script):
`named but not taken: 0 []`, `taken in R381's order first: YES`, `taken but not named: 23`, `scenario files in step 5's
hash list: 23`, `taken but not named == step 5's scenario files: YES`. So the only difference is step 5's 23 new
scenario files in `tests/host/fixtures-t12/`, each a contract-5 file without an allowance key that simd takes.
`failures=1` means that G3's other checks in the same loop held for each of the 23 files. G3-same: today's simd and
runner print what the pre-T-11b build prints. G3-model: the lab's model takes each file simd takes. No other test
failed. That includes the other tests that list committed `.scn` files (`git grep -l` over `tests host tools`:
`test_fixtures.py`, `test_sim_replay.py`, `test_t07_form.py`, `test_t11_*`, `test_t11b_*`, `test_t17_grammar.py` and
others).

## Why
R381 item 1 (T-11b's stop-6 ruling, commit `49aeeb8`) named the committed contract-5 files simd takes, in
`V5_FILES` of `tests/host/test_t11b_grammar.py`, so that a new one "fails by name" (the test's comment). The plan
(section 6, "How they are made") puts committed scenario files in `tests/host/fixtures-t12/`, and step 7's A5 pairs
(plan section 6, "The 2D aisle pairs") add six more contract-5 files (`a-f<i>.scn`). The plan does not name this pin.
That is the builder's planning fault: the T-11 lesson, to list by script every test and ruling that pins a folder
before changing it, was not applied to "a new committed contract-5 file".

## What is held, not committed
Step 5's 74 files are in `build/t12/step5-held/` (ignored by git). Every copy was checked against the hash list
(`sha256sum --quiet -c ../step5-files.sha256` in that folder: no line printed, then `held copies: all match`). The hash
list is committed here as `stop-5/step5-files.sha256`. The tree was then returned to `f088b27`: the 74 paths unstaged,
the 73 new files removed and `checker8/geometry.py` restored. `git status --short --untracked-files=all` printed
nothing. Among the held files: `tests/host/fixtures-t12/EXPECTED.txt` (sha256 `ca0c9070...`, unchanged since it was
written before any rule ran), `checker8/rules.py`, `tests/host/test_t12_rules.py` and `docs/evidence/T-12/step5.md`
(the step's record and its departures from the plan's words, for the step-5 commit). Results from the held records
(`results.txt`, every fixture x rule): 33 PASS, 32 FAIL, 12 INCONCLUSIVE, 121 does not apply. They are engineering
output and UNVERIFIED for the lead until committed.

## Q-S5-1 for the lead: how do T-12's committed fixtures meet G3-v5?
- (a) Recommended: name them, as R381 meant. The step-5 commit adds the 23 paths to `V5_FILES` with a comment citing
  the ruling. Red: this run (41 taken, 18 named). Green: the suite after the edit. The step-7 commit does the same
  for its six `a-f<i>.scn`. The check keeps its strength: every committed contract-5 file is still named, and the next
  new one still fails by name. It changes another card's test and R381's list, so it needs a ruling. It is not a file
  `tools/`, `host/`, `Makefile` or `tests/baseline/` names (`git grep -l test_t11b_grammar` over those paths printed
  nothing).
- (b) G3 leaves `tests/host/fixtures-t12/` out. That weakens a check. Not recommended.
- (c) The fixtures' scenario files are made at test time and not committed. That departs from the plan's committed
  fixtures and from `EXPECTED.txt` being fixed before the rules ran on them. Not recommended.

## After the ruling
Copy the held files back and check them against the hash list. Apply the ruled change with this run as its red, then
stage by path, run `index_check.py`, run the suite, and commit step 5. Its `step5.md` gets a paragraph citing the
ruling, and the step's own record (`step5_record.sh`) is not rerun unless the ruling changes a file it covers.

## Not done, UNVERIFIED
- Steps 5-8 are not committed. No QNX run, no QEMU.
- Whether (a)'s edit passes the suite is UNVERIFIED until it runs.
- Compactions this session: 2, both automatic, both in step 5 (`python3 -I -B docs/evidence/T-16/compactions.py
  <session>`: `compactions=2 (auto 2, manual 0, other 0)`, at 17:50:27Z and 18:46:52Z).
