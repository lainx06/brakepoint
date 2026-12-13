# T-12c scope item 1: the swap commit's record (NEXT 136; R414 item 6, R417 items 1-3)

- Branch `plant-2d`. The swap commit: `c51554ec465c8d2bbcc38a3a810f6435675b9770`, tree
  `b480a6157575c27a79524db3e43570a07c35d2e2`, on top of `6247813` (this NEXT's plan and tools commit). 76 paths
  (`git show --stat`: 76 files changed; `step1/swap-name-status-2.txt`); nothing else is in it. No tag, no push.
- Every line below is from a file named beside it; the files are in `step1/` and `suite/` of this folder.
- Verdict words here are this card's checks' own (PASS, FAIL), each with its scope in the table.

## The clock (R417 item 3)

- The cause and the fix, as the owner found them (NEXT 136's words; not measured by the builder): Ubuntu's
  systemd-timesyncd was fighting Windows' time sync (the steps stopped when it was stopped; a frequency offset stayed
  until WSL restarted); the owner disabled it and restarted WSL.
- Before (the boot of NEXT 135, `step1/clock.txt`): `CLOCK seconds=300 samples=15259 steps=9 biggest_step=-1.5554
  monotonic_over_raw=1.0493 CLOCK=FAIL`.
- After the restart, `python3 -I -B docs/evidence/T-12c/clock_check.py 40`, twice in this session: at 12:53 New York
  (the line is in `plan-136.md`) and at 14:22 (`step1/clock-136.txt`), both
  `CLOCK seconds=40 samples=1993 steps=0 biggest_step=+0.0000 monotonic_over_raw=1.0000 CLOCK=PASS`.
- The suites of this NEXT so far (tools commit, the swap's, the clones') ran once each: no wall-clock test failed
  (NEXT 135's boot: 3 of 5 runs failed in one).

## What was run, in order

| # | Command (repository root) | Result | Record |
|---|---|---|---|
| 1 | `bash --norc docs/evidence/T-12c/swap_here.sh check` at `6247813` | `REFUSALS=0`, rehearsal trees A = B = `b480a615...`, `CHECK=PASS` | `step1/swap-check-4.txt` |
| 2 | `bash --norc docs/evidence/T-12c/swap_here.sh apply` | 66 patches, the index's tree `b480a615...`, 76 staged paths, 0 unstaged, tests/baseline staged changes 0, `APPLY=PASS` | `step1/swap-apply-3.txt` |
| 3 | lists search and words search on the swap's 68 paths that exist after it | `LS_LINES 34 LS_TAKING 4 WALK_LINES 82 WALK_NAMING 12`, each listing read; words: `SEARCH_TOTAL hits=1` (a line `tests/host/test_lab_ktrace.py` already had before the swap) | `suite/lists-swap.txt`, `suite/words-swap.txt` |
| 4 | `python3 -I -B docs/evidence/T-12c/index_check.py swap` | `index_matches_tree=YES (68 files: 11 added, 57 changed, 0 unchanged against HEAD)` | `suite/index-swap.txt`, `suite/swap-files.sha256` |
| 5 | `timeout 3700 bash --norc docs/evidence/T-12c/suite_par.sh swap` (suite-par, on the staged swap, here) | `host-test: FAIL (38 failures, 0 errors; tests/host: test_t01f_scrub.py, test_t04e_verify_reports.py, test_t04g_verify.py, test_verify_sh.py)`; 2557 tests run, 2519 not red; `hero-test: PASS (56 tests, 0 skipped)` | `suite/suite-swap.txt`, `-hero.txt`, `-times.txt` |
| 6 | `python3 -I -B docs/evidence/T-12c/red_set.py swap` | `RED_SET=SAME (38 red = the 38 named, each a FAIL whose block holds the tag line; no other failure or error; tests/host the one failing folder; hero-test PASS)`; each of the 38 on its own `RED` line | `step1/red-swap.txt` |
| 7 | `timeout 3700 bash --norc docs/evidence/T-12c/clone_suite.sh swap` (the staged tree as one commit in a scratch clone, clone-only tag, stand-in records; suite-par there) | `host-test (tests/host): PASS (2216 tests, 0 skipped)`, 2557 in all, hero PASS 56, `./verify.sh --evidence-only` exit 0 with 8 of 8 `verdicts EQUAL  replay SAME`, `CLONE_SUITE=PASS` | `step1/clone-suite-swap.txt` |
| 8 | `bash --norc docs/evidence/T-12c/swap_identity.sh` on the staged swap | A4 `DIFF=0 LISTED=109`, `DIFF_V7=0 LISTED_V7=95` (204 of 204), `L1 cells=88 same=88`, `IDENTITY=PASS` | `step1/swap-identity-staged-2.txt` |
| 9 | `git -c gc.auto=0 -c maintenance.auto=false commit` (the staged swap only) | `c51554e` | `git show --stat c51554e` |
| 10 | `bash --norc docs/evidence/T-12c/swap_identity.sh` at the commit | the same four lines, `IDENTITY=PASS` | `step1/swap-identity-commit.txt` |
| 11 | `timeout 3700 bash --norc docs/evidence/T-12c/clone_suite.sh swapc close` (a clone at the swap commit itself; serial `make host-test`, 1569 s) | `host-test: PASS (2216 tests, 0 skipped)` and the 11 tools folders PASS, 2557 in all, 0 result lines ending FAIL or ERROR; hero PASS 56; `verify.sh --evidence-only` exit 0, 8 of 8; this repository's status, tags and branches the same before and after; tag `checker-v8` here: 0; `CLONE_SUITE=PASS` | `step1/clone-suite-swapc.txt` |

Scope of rows 7 and 11: the tag and the `docs/verify-v8/` records there are stand-ins made in the clone by the
clone's own checker (R417 item 1); they show that the 38 red tests have no other cause than the missing tag and
records, nothing about the fresh runs, which are not made yet.

A1 as R417 item 1 rules it: the swap commit with exactly the named 38 red (rows 5, 6) and the same tree's suite green
in a scratch clone (rows 7, 11): **PASS**. A4 and L1 through the swapped checker (rows 8, 10): **PASS**
(`DIFF=0 LISTED=204`, 88 of 88 cells the same).

## Notes for the lead

1. **The host record of row 5 is not committed** (its tracebacks hold absolute paths): sha256
   `2f4fa5dffc51cefb6269ba5a446244e9c738155fd7b263e7e8675d94885c0a0a`, 373013 bytes, kept in `build/t12c/`.
   `step1/red-swap.txt` names each red test with its kind and whether its block holds verify.sh's line, and carries
   that hash.
2. **The fast set before row 5** ran in the terminal and its output was not written to a file: UNVERIFIED from a
   record. Row 5 is the whole suite on the same staged tree.
3. **Row 7 ran before the commit, row 11 after it.** Row 7's clone holds the staged tree as a clone-only commit
   (suite-par); row 11's clone is at `c51554e` itself with the serial `make host-test` (the close's form, R413),
   because `make host-test` here stops at the first failing folder and cannot show the red set (plan-136.md N-1).
4. **Git's automatic maintenance fails in this session's sandbox**: the tools commit `6247813` was made, then git
   printed `error: cannot lock ref 'worktrees/crashlab-extras/HEAD' ... Read-only file system`, `fatal: failed to run
   reflog`, `error: task 'gc' failed` (the second builder's worktree is read-only from here). Later commits use
   `git -c gc.auto=0 -c maintenance.auto=false commit`. Nothing was lost: `git log` shows both commits. A `git gc` in
   the owner's terminal is the owner's choice; `git fsck --full` is asked for at the close as always.
5. **The second builder (R416)** committed on `extras` while the tools were tried (the try's "refs unchanged" check
   saw `refs/heads/extras` move: `step1/try-red-clone-run1.txt`); `red_set.py`'s tools compare tags, `plant-2d`,
   `master` and remote refs only. `extras` merged `c51554e` at 13:52 New York (`git log extras`: d6af493).
6. **This record's own commit** changes files under `docs/evidence/T-12c/` only, so its suite is shown by
   `red_set.py` alone (R417 item 2: the clone's suite is repeated when a commit changes something outside this
   folder and `docs/verify-v8/`).
