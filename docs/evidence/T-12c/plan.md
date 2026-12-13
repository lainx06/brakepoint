# T-12c plan for NEXT 135: the swap commit and the two fresh runs' scripts

Card `docs/tasks/T-12c.md` (R414). The plan goes in the step record, no wait (the card; R412 item 3's form). This
file is the plan; `swap.md` will be the swap's record and `step2.md` the fresh runs' scripts' record and hand-off.

- Branch `plant-2d`, HEAD `bb6ead7` (the owner's commit of R414 and T-12c), master `2ac2596`. Model Fable 5.2 / high.
- `next-135.txt`: sha256 `a87900844cf4cb11...`, equal to the hash `next.sh` printed.
- Read first, as the card says: CLAUDE.md, `docs/lessons.md` (whole), WORKFLOW R405 and S-03's R412-R413, T-12b's
  R408-R411 and R414, `docs/evidence/T-12b/report.md` with its freeze checklist, `dryrun.md`, `step15.md`, the swap's
  scripts and block L's three scripts and their try.
- Codex's round is running beside this session: untracked folders appear under `docs/evidence/reviews/raw/`
  (`T-12b-r1`, `-r2`, `-r3` when this was written). They are not this card's and are not staged here.

## This NEXT, one commit each

1. **This commit (no lab path but `locks/card`):** the plan, the NEXT's copy, `locks/card` = `T-12c` (the runs of
   scope item 2 go to `docs/evidence/T-12c/runs`, which `host/qemu-run.sh` takes from that lock), the per-commit
   tools (`suite_par.sh`, `suite_summary.py`, `index_check.py`: T-12b's with T-12c's paths), and the swap's variant
   with its tries: `swap_here.sh`, `swap_identity.sh`, `swap_here_try.sh`, `step1/swap-here-try.txt`. The variant has
   to be committed before it runs, because it wants a clean tree.
2. **The swap commit (scope item 1), nothing else in it.** In order:
   `swap_here.sh check` (wanted `CHECK=PASS`), `swap_here.sh apply` (wanted `APPLY=PASS`: the index's tree equal to
   the tree T-12b's unchanged `swap.sh` makes on a scratch clone of the same HEAD), the fast set, the close suite
   `make host-test` on the staged tree (`suite_par.sh swap close`), `swap_identity.sh` on the staged tree (A4
   through this tree's checker, block L's L1 again), then the commit by the staged paths, nothing added.
   Stops (R405 item 1): `apply` not PASS; the suite FAIL (a machine fault is rerun once, R305); A4 other than
   `DIFF=0 LISTED=109`, `DIFF_V7=0 LISTED_V7=95`, `LISTED_TOTAL=204 of 204 UNSEEN=0`; L1 other than `cells=88
   same=88`. On a stop before the commit the staged swap is not committed and the stop record says what the tree
   holds.
3. **The swap's record:** `swap.md` and `step1/`: the check's, the apply's and the suite's lines, and
   `swap_identity.sh` run again on the swap commit itself. Suite: `suite-par.py`.
4. **Scope item 2's scripts:** `build-t12c-f.sh`, `t12c-f-run.sh`, `t12c-f-decode.sh` (T-12b's `build-t12b-l.sh`,
   `t12b-l-run.sh`, `t12b-l-decode.sh` with T-12c's names; modes `f1` the lab image, `f2` the reference matrix
   image), tried in the sandbox with stand-ins as block L's were (`try-t12c-f.sh`, T-12b's `l_try.py` unchanged as
   the stand-in runner and traceprinter), and `step2.md` with the owner's one command for each run, the lab run
   first. Suite: `suite-par.py`. Then the hand-off and the wait.

Not in this NEXT: the copies and the readout (item 3), the baseline step and the gate (4), `docs/verify-v8/` (5),
the freeze (6), `numbers.md` (7).

## Readings taken (each is a note for the lead; none changes a rule, threshold or verdict)

- **P-1. "A clean tree" allows the review rounds' untracked raw folders.** `swap_here.sh` refuses every status line
  but untracked paths under `docs/evidence/reviews/raw/`, which it lists. Without that the swap would wait for the
  owner's commit of the round. Nothing of those folders is staged by this card. The suite's result on a tree that
  holds them is the suite's to show.
- **P-2. What "this repository" is.** A script cannot hold the repository's path (no absolute path in a committed
  file), so the variant recognises it by what a clone lacks: `plant-2d` checked out with a reflog of at least 100
  entries (155 here today; a clone's starts at one), the owner's installed `post-commit` hook, no other repository
  named in `objects/info/alternates`, the tag `checker-v7` and no tag `checker-v8`, `locks/card` = `T-12c`. Tried:
  a `--shared` clone (4 refusals), a plain clone dressed as this repository with a clean tree (1 refusal, the
  reflog's), the same with a changed file (2), the same with a raw review file (1, the file listed).
- **P-3. A fact about T-12b's `swap.sh`.** This repository's own `.git/objects/info/alternates` exists, empty (since
  2026-11-09). `swap.sh` asks only whether that file exists, so its check "is a `git clone --shared`" would not have
  refused this repository. T-12b's report says "`swap.sh` itself refuses anything but a scratch clone": not so on
  this machine. Nothing ran `swap.sh` here on the tree itself (the dry runs' last lines show the tree unchanged).
  The variant asks whether the file is non-empty.
- **P-4. The variant does not use `swap.sh`'s lines by reference.** Its `steps()` repeats them without the commit.
  So it is checked three ways: `swap.sh` unchanged on scratch clone A, `steps()` on scratch clone B, `steps()` here;
  all three trees must be equal, and `apply` fails otherwise (`REHEARSAL=PASS (tree A = tree B)` in the try).
- **P-5. The suite before the swap commit runs on the staged tree** (the index's tree is the commit's tree; the
  tests that list files read the index). It is the serial `make host-test`, the card's "close suite". The record
  commit's suite then runs at the swap commit plus evidence files only.
- **P-6. "Built from the swap commit" (scope item 2) is read literally:** each fresh run's clone is checked out at
  the swap commit itself, not at a later HEAD, and the build script refuses unless that commit is the last one that
  changes `checker/` (where the owner's tag will go) and HEAD differs from it only under `docs/evidence/T-12c/`.
  T-12b's scripts wanted "the commit must be HEAD"; here the scripts' own commit comes after the swap commit, so
  HEAD cannot be it. The run script's checks that the clone's runner files are HEAD's blobs stay.
- **P-7.** `locks/card` changes in this commit, as each card's plan commit has done (`87450bf` for T-12b).

## Commands for the owner

None in this commit. `step2.md` will give the two commands (lab run first) and their conditions (R408's: a separate
Ubuntu terminal, the SDP loaded, Docker Desktop quit, the builder stopped, nothing else running, no Codex round).
