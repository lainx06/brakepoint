# T-12c stop at the swap commit (NEXT 135): A1's suite cannot pass on the swap commit as the card is written

Stop kind (R405 item 1): a ruling that cannot be followed as written. The card's A1 wants `make host-test` PASS on
the swap commit. On the swap, 38 tests of four modules fail, each because the swapped `verify.sh` asks for the tag
`checker-v8` (the owner's, scope item 6) and then for `docs/verify-v8/<run>/` (scope item 5). Neither exists at the
swap commit, and the builder may make neither the tag nor a stand-in for it in this repository (R411 item 2).

**The swap is not committed.** The repository is at `3dd2bdb` plus this stop's records; its `checker/`, `checker8/`
and `host/` are checker-v7's and checker-v8-pre's as before. Nothing is tagged, pushed, merged or frozen. No verdict,
rule, threshold, test, fixture or expected output was changed. Every result below is on the host, from the committed
records named; nothing was run in QEMU.

## 1. What was done, in order (each with its record)

| # | Command (repository root) | Result | Record |
|---|---|---|---|
| 1 | `bash --norc docs/evidence/T-12c/swap_here.sh check` at `3dd2bdb` | `CHECK=PASS`; rehearsal trees A = B = `c0ee26a2…` | `step1/swap-check-3.txt` |
| 2 | `bash --norc docs/evidence/T-12c/swap_here.sh apply` | `APPLY=PASS`: 66 patches applied here; the index's tree `c0ee26a2…` = tree A; 76 staged paths (3 A, 8 D, 57 M, 8 R); 0 unstaged; `tests/baseline/` staged changes 0 | `step1/swap-apply-2.txt`, `step1/swap-name-status.txt` |
| 3 | the fast set on the staged swap (`tools/loop/suite-par.py --failfast --only …`, 45 modules) | FAIL: stopped at `tests/host/test_t04g_verify.py` | not kept (absolute paths); item 4 repeats it whole |
| 4 | `bash --norc docs/evidence/T-12c/suite_par.sh swapfact` (suite-par, a fact-finding run, not a commit's suite) | `host-test: FAIL (38 failures, 0 errors; tests/host: test_t01f_scrub.py, test_t04e_verify_reports.py, test_t04g_verify.py, test_verify_sh.py)`; the 11 tools folders PASS; `hero-test: PASS (56 tests, 0 skipped)` | `step1/suite-swap-facts.txt` |
| 5 | a listing of the 38 from the run's host output | `failures and errors: 38; with the tag line: 38; without: 0` (the line: `verify.sh: the tag checker-v8 is not in this clone (git fetch --tags)`) | `step1/suite-swap-failures.txt` |
| 6 | `bash --norc docs/evidence/T-12c/swap_identity.sh` on the staged swap | `DIFF=0 LISTED=109`, `DIFF_V7=0 LISTED_V7=95`, `LISTED_TOTAL=204 of 204 UNSEEN=0`, `A4=PASS`; `L1 cells=88 same=88`; `IDENTITY=PASS` | `step1/swap-identity-staged.txt` |
| 7 | `git restore --source=HEAD --staged --worktree --pathspec-from-file=<the swap's 84 paths>` | exit 0; the index's tree = HEAD's tree (`38497f45…`); no unstaged change; `checker8/` back | this file |
| 8 | `timeout 3000 bash --norc docs/evidence/T-12c/tag_facts.sh` (scratch clones only) | `TAG_FACTS=DONE`, exit 0; section 2's table | `step1/tag-facts.txt` |

`make host-test` (serial, the close's mode) was not run on the staged swap: UNVERIFIED there. The parallel run of the
same modules already fails, so the commit could not be made either way.

A1's other two parts hold on the staged swap's tree (row 6): A4 `DIFF=0`, 204 of 204 listed; L1's 88 cells the same.
They are not claimed for a commit: there is no swap commit.

## 2. What the 38 tests need (`step1/tag-facts.txt`)

`tag_facts.sh` makes the swap commit on a scratch clone with T-12b's unchanged `swap.sh` (its tree is `c0ee26a2…`,
the tree `apply` staged here) and adds, in the clone only, what the freeze brings later. This repository's tracked
status and refs were the same before and after; it has no tag `checker-v8`.

| State (scratch clone) | The four modules | Whole suite there |
|---|---|---|
| 0: the swap commit alone | FAIL, 38 failures, all with the tag line | (this repository's run, row 4: the same 38) |
| 1: + the tag `checker-v8` on the swap commit | FAIL, 27 failures, each "no checker-v8 record of this run, docs/verify-v8/…" (`test_t01f_scrub` passes) | not run |
| 2: + `docs/verify-v8/` for the eight runs, committed after the tag | PASS (46 tests) | `host-test: PASS (2557 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`; `./verify.sh --evidence-only` exit 0, 8 run lines `verdicts EQUAL  replay SAME`, the planted edit and cut rows EXPECTED |
| 3a: another order: the records inside the swap commit itself, no tag | FAIL, 38 failures, all with the tag line (the records alone change nothing) | not run |
| 3b: 3a + the tag on that commit | PASS (46 tests); `./verify.sh --evidence-only` exit 0, 8 run lines `verdicts EQUAL  replay SAME` | not run: UNVERIFIED |

So in this repository the suite is red in these tests from the swap commit until the owner's tag exists **and** the
`docs/verify-v8/` records are committed; with both it passed in the clone (state 2). T-12b's dry run passed A7's suite
the same way, with a stand-in tag and stand-in records in its clone (T-12b `report.md`, "the baseline, the
`docs/verify-v8/` records and the tag are stand-ins made in the clone"; R411 items 2 and 3).

Why this was not seen before the apply: the builder's plan (`plan.md`, P-5) took "the close suite on the staged tree"
from the card without checking it against the dry run's order. That is the builder's miss; the fast set caught it
before any commit.

## 3. Questions for the lead

**Q-swap-1. How is A1's `make host-test` PASS on the swap commit to be met?**
- (a) *Recommended.* The swap commit is made with two suite records: in this repository `make host-test` is FAIL in
  exactly the 38 tests of `step1/suite-swap-failures.txt`, each with the tag line, and everything else PASS (the
  builder compares the failing set with that list and stops on any other failure or any missing one); and `make
  host-test` is PASS in a scratch clone of the swap commit with a clone-only tag and clone-only `docs/verify-v8/`
  records (the dry run's form, R411 item 2; state 2 above, run serially for the commit). A1's PASS in this repository
  is then shown by the close suite at the freeze, once the owner's tag and item 5's records exist. This needs the
  lead's ruling because CLAUDE.md wants a clean suite before every commit.
- (b) The swap commit also holds `docs/verify-v8/` (state 3), and the owner tags it before anything else. State 3b
  shows the four modules passing on the tagged commit itself (the whole suite was not run there: UNVERIFIED). It moves scope items 5 and 6 before the fresh
  runs and before Codex's round ends (R414 item 6: a finding that can give a wrong verdict is fixed before the tag),
  and the swap commit's tree would no longer be `swap.sh`'s (tree A = tree B is the variant's whole check).
- (c) Something else the lead rules. The builder does not offer a change to any test: the 38 are right to fail
  without the tag.

**Q-swap-2. The commits between the swap and the freeze** (the fresh runs' scripts if they are committed again, the
runs' copies, the readout, the baseline's records, `docs/verify-v8/`): each has the same named red set in this
repository (38 before the tag; 27 with the tag and without the records, state 1). Under (a) the builder would record
for each: the failing set equals the list, nothing else fails; the clone's suite is not repeated unless the commit
changes something outside `docs/evidence/T-12c/` and `docs/verify-v8/`. Is that the form?

**Q-swap-3. The clock** (`step1/clock.md`): on this boot `CLOCK_MONOTONIC` runs 4.9% fast against the hardware clock
and the wall clock steps back 1.5 s every 31 s. The fresh runs' command now refuses to build or boot unless
`clock_check.py 40` prints `CLOCK=PASS`, and checks again after the run. Is that check wanted as written (it can only
refuse a run), and does the lead want anything said about earlier runs, whose boots' clocks are recorded nowhere?

## 4. Scope item 2's scripts: written and tried, not handed to the owner

They are in this commit so the lead can read them; the owner's commands are **not** given yet, because there is no
swap commit to build from (in this repository as it stands `build-t12c-f.sh` refuses: `STOPPED: HEAD differs from the
commit outside docs/evidence/T-12c/`, exit 1, nothing made).

- `build-t12c-f.sh f1|f2 <commit>`, `t12c-f-run.sh f1|f2`, `t12c-f-decode.sh`: T-12b's `build-t12b-l.sh`,
  `t12b-l-run.sh`, `t12b-l-decode.sh` with T-12c's names; `f1` the lab image, `f2` the reference matrix image.
  Commit rule (plan P-6): the commit built is the last that changes `checker/`, an ancestor of HEAD or HEAD, and HEAD
  differs from it only under `docs/evidence/T-12c/`; the run script reads the built commit from the build's record
  and checks the same.
- `t12c-f.sh f1|f2`: the owner's one command for one run (the clock check, the build, the boot under `timeout 3000`,
  the decode, the clock check again; console kept in `build/t12c/<mode>-console.txt`; `f2` refused until `f1`'s
  console ends `t12c-f: f1 exit=0`).
- `try-t12c-f.sh`: with the stand-in SDP and the stand-in runner of T-12b's tries (no SDP and no QEMU in the
  sandbox), on a scratch clone on which T-12b's `swap.sh` made the swap commit, because HEAD is not swapped:
  `TRY=PASS (56 of 56 as wanted)`; its part 0 took the unsteady-clock branch, this machine's
  clock being as `step1/clock.md` says (the wrapper stopped before the build, nothing made), so the wrapper's
  steady-clock path was tried only with a stand-in `clock_check.py` that prints a made-up `CLOCK=PASS` line (`step2/try-t12c-f.txt`; the build and run records it made: `step2/try-build-t12c-f1.txt`,
  `step2/try-build-t12c-f2.txt`, `step2/try-run-f1.txt`, `step2/try-run-f2.txt`). A try with stand-ins says nothing
  about the real build or boot: UNVERIFIED until the owner's runs.
- After the swap commit exists the try is to be run again on the real commit, and the hand-off then gives the owner's
  two commands (the lab run first), with R408's conditions.

## 5. Notes for the lead (not stops)

1. **The staged swap was taken out again** (row 7) so that this stop's suite and commit run on HEAD's tree and no
   half-made state waits across a hand-off. Making it again is rows 1 and 2 (about two minutes); the rehearsals
   recompute the tree, which changes with HEAD's new evidence files.
2. **Bytecode caches.** Each suite run re-creates `checker/__pycache__` and `checker8/__pycache__` (ignored files);
   the variant's check refuses untracked files there, so they are removed right before `apply` (each time checked to
   hold only `*.cpython-312.pyc`).
3. **The clock** (`step1/clock.md`): one suite run failed in two subtests on it (commit `3dd2bdb`'s record), rerun
   once as R305 says.
4. **Words search on the swap's 68 paths:** 1 hit, `tests/host/test_lab_ktrace.py` line 254, a target path inside a
   test's string that HEAD has already at line 253: not the swap's. Lists search on them: `LS_TAKING 4`,
   `WALK_NAMING 12`; these listings were not read to the end before the stop and are to be read before the swap
   commit.
5. **`tag_facts.sh`'s first run** stopped in state 2 on the script's own fault (a relative path written after a
   `cd`); fixed, rerun whole; the committed record is the last run's.
6. **Codex's round** left `docs/evidence/reviews/raw/T-12b-r1/`, `-r2/`, `-r3/` untracked in this tree; the builder
   stages none of it. The fresh runs want a clean repository (R408), so they are to be committed or moved by the
   owner before the runs.
7. Compactions this session: 1 (auto, 2026-12-13T17:02:44Z by the transcript; `docs/evidence/T-16/compactions.py`).
   The NEXT's copy, the card, R405, R411, R414 and the resume note's NOW were read again after it.

## 6. This stop's commit

Files: this record; `step1/` (the records named above, `clock.md`, `clock.txt`); `tag_facts.sh`, `clock_check.py`,
`clock_rtc.py`; the five scripts of section 4 and `step2/`'s try records; `suite/`'s records of this commit's suite
(suite-par on HEAD's tree, which is not swapped). `index_matches_tree=YES` and the suite's line are in the commit
message and in `suite/`.
