# T-12c plan for NEXT 136 (R415, R417): the swap commit, R415's fix commit, the fresh runs' commands

- Branch `plant-2d`, HEAD `589f417` (the owner's commit of R415-R417), master `2ac2596`. Model Fable 5.2 / high.
- `next-136.txt`: sha256 `7a0f03592da11468...`, equal to the hash `next.sh` printed.
- Read: CLAUDE.md, `docs/lessons.md` (whole), WORKFLOW R405, the card with R415 and R417,
  `docs/evidence/reviews/triage-T-12b-r3.md` and Codex's report (`reviews/raw/T-12b-r3/codex-last-message.txt`),
  `stop-swap.md`, `plan.md`, the resume note's NOW.
- The clock after the owner's WSL restart, before anything else (R417 item 3):
  `python3 -I -B docs/evidence/T-12c/clock_check.py 40` at 12:53 ET by `date`:
  `CLOCK seconds=40 samples=1993 steps=0 biggest_step=+0.0000 monotonic_over_raw=1.0000 CLOCK=PASS`.
  The cause and the fix, as the owner found them (NEXT 136's words, not measured by the builder): Ubuntu's
  systemd-timesyncd was fighting Windows' time sync (the steps stopped when it was stopped; a frequency offset
  stayed until WSL restarted); the owner disabled it and restarted WSL.

## The commits, in order

1. **This commit (the tree is not swapped yet):** this plan, the NEXT's copy, and the two tools the swap commit's
   suite records need, with their try. `swap_here.sh` wants a clean tree, so they are committed first.
   - `red_set.py NAME`: one suite run of this repository against the named red set
     (`step1/suite-swap-failures.txt`, 38 tests): every red test named, a FAIL whose block holds verify.sh's tag
     line; no named test missing; tests/host the one failing folder; hero-test PASS. `RED_SET=SAME` or
     `RED_SET=DIFFERENT` with the reasons (R417 items 1 and 2).
   - `clone_suite.sh NAME [close]`: the same tree's suite in a scratch clone with a clone-only tag `checker-v8` (at
     the clone's last commit that changes `checker/`) and stand-in `docs/verify-v8/` records made by the clone's
     checker; never in this repository. With staged changes the clone gets one commit of the index's tree, so the
     suite runs on what the commit will hold; with none it is at HEAD itself.
   - `try-red-clone.sh`: both tried on a scratch repository on which T-12b's `swap.sh` made the swap commit.
     Run 1 (`step1/try-red-clone-run1.txt`): `TRY=FAIL (12 of 13 as wanted)`, two faults of the tools, both fixed:
     the result-line reader missed a test whose docstring's first line the runner prints between its id and its
     result (`test_verify_sh.VerifySh.test_writes_nothing`); and the try's own last check compared every ref of
     this repository, while the second builder (R416) committed three times on `extras` during the run (13:01,
     13:08, 13:14 ET by that branch's reflog). Run 2 (`step1/try-red-clone.txt`): `TRY=PASS (13 of 13 as wanted)`:
     the scratch repository's suite gives `RED_SET=SAME`; four planted records each `RED_SET=DIFFERENT` with its
     reason; the clone's suite `CLONE_SUITE=PASS` (2557 tests, hero 56, verify.sh exit 0, 8 of 8); a planted failing
     test gives `CLONE_SUITE=FAIL`; three refusals. A try in a scratch repository says nothing about this
     repository's suite.
2. **The swap commit, nothing else in it** (R417 item 1): `swap_here.sh check`, `swap_here.sh apply`, the lists
   search's listings for the swap's paths read to the end (stop-swap.md note 4), then on the staged swap:
   `suite_par.sh swap` with `red_set.py swap` (wanted `RED_SET=SAME`), `clone_suite.sh swap` (wanted
   `CLONE_SUITE=PASS`), `swap_identity.sh` (wanted `IDENTITY=PASS`); then the commit of the staged paths.
3. **The swap's record** (`swap.md`, `step1/`): those lines; on the swap commit itself `clone_suite.sh swapc close`
   (the same commit, `make host-test` serial in the clone) and `swap_identity.sh` again. Its own suite: the red set.
4. **R415's fix commit** (`checker/`, its tests, one sentence per fix in `docs/checker-rules.md`): F1, F2 and F3,
   each red first on Codex's own case copied into a host test, green, a mutant caught; A4 and L1 through the fixed
   checker; here the red set, in a scratch clone the whole suite. The owner's tag goes on this commit.
5. **The fix's record and the hand-off** (`fix.md`, `step2.md`): `try-t12c-f.sh` again on the real commits, and
   the owner's one command for each fresh run, the lab run first, with what each prints when it succeeds.

Stops (R405 item 1; NEXT 136): a verdict that changes (A4 other than `DIFF=0`, 204 of 204; L1 other than 88 of
88); a red test outside the named set, or a named one missing; `CLOCK=FAIL`.

## Readings taken (notes for the lead)

- **N-1. Which suite shows the red set.** `make host-test` stops at the first failing folder (tests/host), so the
  11 tools folders would not run. The red set here is shown with `tools/loop/suite-par.py`, which runs every
  folder; the serial `make host-test` is run where it can pass, in the clone of the swap commit.
- **N-2. "The same commit's suite" before and after the commit.** Before the swap commit exists, the clone holds a
  clone-only commit of the staged tree (the same tree, another commit id); after it, the clone is at the commit
  itself. Both are recorded, each said which.
- **N-3. Two builders in one repository (R416).** `extras` and a review round's checkpoint refs live in this
  repository's ref store, and the second session's suite runs load the same machine. The new tools compare only
  the tags, `plant-2d`, `master` and the remote's refs before and after. `swap_here.sh` and `tag_facts.sh` compare
  every ref: a commit on `extras` during `swap_here.sh`'s two rehearsals would print `REHEARSAL=FAIL` with
  `same=NO`; that would be rerun once and recorded, not read as a fault of the swap.
