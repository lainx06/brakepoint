# T-11 stop 3: the runner's `--prefix` (NEXT 96 item 4)

Builder stop note. Steps 1, 2, 3a and 3b are committed; the rest of step 3, Q-P4's runner part, differs from the
plan and is not done. Nothing below was run on QNX. Every claim names the file and line it was read from (at 3f96ce8
unless another commit is named). Claims about tests that were read but not run are marked UNVERIFIED.

## Done (committed on plant-2d, each with its suite record in this folder)
- Step 1 `cdc2e28` (the contract text, the headers, the layout tests), step 2 `b78a6d0` (the core and simd),
  step 3a `6a178ca` (launch_list moved), step 3b `3f96ce8` (the reader, the snapshot, R352 D, R352 E1 and exit 9).
- Step 3b's notes (`step3b/notes.md`) hold one question for the lead, Q-S3b-1: in an overflow, the runner kills a pid
  from an earlier record.

## What differs from the plan
1. **What the plan says.** Q-P4's runner bullet (`plan.md:313-316`) gives the runner a new optional `--prefix P`,
   checked with simd's rule. Its device wait and its three opens use P's paths, it passes `--prefix P` to simd only
   when given, and its RUN line ends ` prefix=<P>` on every run. The step list puts that part in no step:
   - Step 2 (`plan.md:488`, "the prefix") was simd's part (`step2/notes.md:30-32`).
   - Step 3 (`plan.md:489-490`) names only 3a and 3b.

   It is runner code, and the card's scope item 3 (`docs/tasks/T-11.md:60`) says "the prefix on its RUN line", so it
   belongs to step 3.
2. **Two older tests pin the paths the runner opens today.**
   - `tests/host/test_runner_source.py:62-65` requires the text `open(SIM_CTL_PATH, O_WRONLY | O_CLOEXEC)` in
     runner.c, before `start_child(&ctl_pid`. Its failure message: "/dev/sim/ctl is not opened close-on-exec before
     the controller starts".
   - `tests/host/test_t07_runner_hog.py:62-67` requires `device_wait_line(SIM_LIDAR_PATH, "open_failed"` before the
     hog's sweep, the hog's start and the controller's start. Its failure message: "the hog is not spawned after the
     device wait and its own sweep, and before the controller".

   runner.c holds those texts at `:971` and `:1005`, with the other waits and opens at `:978-1004`. If the opens and
   waits use paths built from P, both checks fail. Making them green means editing their search texts, an edit the
   plan does not name (CLAUDE.md: an old test is not edited to make a check pass). This is NEXT 96 item 4's "a test
   cannot be made green without changing a ruled rule". The plan missed it because I did not list runner.c's
   anchored texts for Q-P4 (the T-16 lesson, R358, asks for that list before planning).
3. **What does not conflict** (read, not run: UNVERIFIED until the suite runs it). A RUN line that ends
   ` prefix=<P>`:
   - `checker/evidence_in.py` reads RUN by key (`fields`, `:79-86`); its key-order check (`:165`) covers SCENARIO
     only.
   - `host/a6_check.py` reads RUN by key (`runner_facts`, `:972-979`; the comparison at `:1201-1214`).
   - `tests/host/test_t07b_runner_report.py:263` tests that RUN contains " fault=none at_tick=none args=0".

## Options for the lead
- **(a) The plan as written.** The runner builds its four paths from P (default `/dev/sim`) and opens those. The two
  tests' search texts are rewritten to the built paths' names, with the stated reason. Each condition stays as it
  is, and each is shown failing once on a planted copy. This needs the lead's leave to edit the two tests.
- **(b) Recommended: no `--prefix` option on the runner in T-11.**
  - Nothing in T-11 needs it: T-11 runs no QNX row under another prefix (`plan.md:327`). The option would therefore
    go untested on QNX.
  - The adapter card that brings `/dev/lab`'s rights (spec D9.1) would bring the runner's option with them.
  - RUN still ends ` prefix=<the folder of SIM_CTL_PATH>` on every run, which is `/dev/sim`, the folder the runner
    opens. That keeps the card's "prefix on its RUN line" and the readout's RUN-against-LAUNCH comparison. The runner
    cannot include `sim_core.h` (`test_runner_source.py:40-41`), so a host test checks the printed folder against
    `SIM_DEV_PREFIX`.
  - runner.c's opens and both older tests stay as they are.
- **(c) Not recommended.** Keep each `SIM_*_PATH` open for the default and add a second open for a given P. Both
  search texts would stay, but the older checks would then cover only the default branch.

## After the ruling
The runner part as ruled, as step 3c: one commit, red then green from a clean build, suite before it. Then step 4,
then step 5's stop for the owner's builds. Q-S3b-1's answer, if it changes code, goes in the same step.
