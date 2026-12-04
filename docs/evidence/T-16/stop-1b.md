# T-16 stop 1b (NEXT 88 item 2; plan section 7 step 1, after the core): three of T-15's cases lie outside the driver's input range

Read at HEAD `0e6f98b` (R358). Compaction: auto at NEXT 88 step 2 (plan step 1), the session's second (the first at
NEXT 86 step 3). Plan step 1's work is written but not committed: the core, the driver and the tests are in
`stop1b/wip.patch` (applies to this commit with `patch -p1 --fuzz=0`; the result's sha256 in `stop1b/wip-files.sha256`).
`target/` in this commit is unchanged (`git diff --quiet 2ac2596 -- target/`).

## Facts
1. **The conflict.** Plan section 6.1 (approved by R357) says both:
   - the driver takes each 2D value only inside the section's range, positions 0 .. 100000 mm, and refuses any
     other with exit 2 (`plan.md:161-164`); the struct fields are `uint32_t` (`plan.md:66-72`), as the section's input
     range says (`docs/scenario-format.md:267-269`: "scenario positions 0 .. 100000 mm in x and y");
   - the C tests run T-15's own `C1`-`C8` inputs, built with `test_sim_model_2d`'s helpers, and check T-15's own
     asserted values on C's output (`plan.md:271-276`).
   T-15's C4, C5 and C7 put obstacle vertices or a goal corner at y < 0: `BOX` and `FAR` at y = −300 mm
   (`tests/host/test_sim_model_2d.py:311`, `:313`), C5's wall from y = −5000 mm (`:348`) and its obstacle at
   y = −100 mm (`:358`), C7's goal from y = −100 mm (`:406`). The model takes any integer; the plan's driver refuses
   them. 8 of the 13 runs those three tests make hold such a value (`stop1b/probe-neg.txt`, `in_range=False`). No
   reading of the plan satisfies both lines for them.
2. **The new tests on the new core** (trial 2, `stop1b/trial2-core2d.txt`, the command on its first line): 25 of 28
   ok; C4, C5 and C7 FAIL, each at its first refused run: `field=driver_exit: C 2 ... a number is malformed or out of
   range`. Every other test is ok: X1-X6, N1 (500 seeded 1D cases, the `rec2d` path and the NULL path give the same 1D
   record every tick, R357 item 2), T1-T3, A2 (500 seeded 2D cases equal to the model on every tick, contact, goal and
   entry), C1-C3, C6, C8, B1-B4 (the undefined-behaviour sanitizer reported nothing), E1-E2 (both edge mutants caught,
   by X5 and end to end), P1-P2 (the 16 committed core patches apply at fuzz 0), I1.
3. **Both ways out give C equal to the model** (`stop1b/probe_neg.py`, a scratch probe under `build/`; record
   `stop1b/probe-neg.txt`): for each of the 13 runs,
   - option A: a scratch copy of the headers with `int32_t` fields for the y inputs, the goal and the vertices, and a
     scratch copy of the driver that takes −100000 .. 200000 mm: C on T-15's own inputs equals the model, 13/13;
   - option B: the run moved by +50000 mm in y (start y, person y, every vertex, the goal, but T-15's never-reached
     `FAR_GOAL`, which moved would leave the quadrant): C equals the model, 13/13; and the model's moved run equals its
     own run of T-15's inputs but for y (every tick's y is 50000000 um more), 13/13.
   T-15's assertions in C4, C5 and C7 are on x, contacts, latch, scans, measured ticks and goal ticks; none is on y.
4. **Faults of my own uncommitted tests, fixed before this stop** (none changes what a test expects of the plant):
   - trial 1 (`stop1b/trial1-core2d.txt`): X2 started both runs' commands at tick 0, so no step had v = 0 and its
     "every multiple of 100" list missed 0; the runs now start at tick 1 (`drive_log(..., first=1)`). A2's coverage of
     "a contact after the latch" was 4 in 500 cases (the plan asks 20 in 2000; the suite's 500 asks 5): the generator's
     latch kind now puts a shelf at the start's front and a person inside the footprint who appears later (the plan's
     "a shelf first, then the person"); 500 cases then reach it 33 times, every situation at least 33. The message
     for a refused run now names the driver's exit and its stderr.
   - P2's `patch` could not make its temporary file: `env -i` drops TMPDIR and the sandbox's `/tmp` is read-only;
     `core_tests.py` now passes TMPDIR to the child when the caller has one.
   - The red run (`stop1b/red-trial.txt`, all 28 FAIL with their own tag on today's core, RED=PASS) used the earlier
     test file and harness; it is a trial. Plan step 1's red is run again, on today's core with the final files,
     before the core is applied (CLAUDE.md: a red/green harness is tried on the old code first).
5. **The existing suite on the new core** (trial 3, `stop1b/trial3-host.txt`, `tests/host/run.py` alone, no hero
   test): `Ran 1722 tests` (stop 1's suite had 1694 in `tests/host`; this adds the 28), 1718 ok, 4 FAIL: C4, C5,
   C7 (fact 2) and `test_simd_source.TestWallFreeGuardFails.test_codex_edit_and_its_variants`, its case on the 1D
   line, at `mutated()`'s count: `AssertionError: 0 != 1 :         s->x_um += s->v_um_s / 100;` (R358's expected
   red, the unchanged test on the new core). Every other test is ok, among them `test_sim_core.py`,
   `test_sim_replay.py` (its committed sections through the new core), `test_mutants.py` and the fixtures' tests.
6. **The anchors on the new core** (`stop1b/anchors-newcore.txt`, `anchors.py` unchanged): the 1D line R358 moves is
   gone (count 0) and the unchanged guard test fails on it (R358's expected red); the other 29 literals keep count 1
   (and `=== CRASHLAB ` 2). One new match: `'\n    return rc;\n}\n'` (`tests/host/test_t07b_runner_report.py:156`)
   now also occurs in the core (the yaw wrapper's end); that test cuts a block out of another source file
   (`cut_report`, from its `report:` label), so the match is chance. R358's test edit is not made yet.

## Question Q-S2: how do C4, C5 and C7 run through C?
- **B (recommended):** the plan's types and the driver's range stay. The C tests run T-15's C4, C5 and C7 runs moved
  by +50000 mm in y (every y input but `FAR_GOAL`), compare C with the model on the moved runs field for field, check
  T-15's asserted values on C's output (none is on y), and check on the model that each moved run equals T-15's own
  run but for y (fact 3's third count). Every C input stays inside the section's range; no type changes.
- **A:** the y inputs, the goal and the vertices become `int32_t` fields, and the driver takes negative values (to a
  stated bound), so T-15's inputs run as written. It changes plan section 6.1's table and the driver's range, and the
  core then takes inputs outside the range its bounds are stated for (`docs/scenario-format.md:267-269`); T-17's
  parser would still give 0 .. 100000 only.
- Either way, the rest of plan step 1 continues as planned: R358's test edit (red, then green), `core_same.py`, the
  2000-case A2 record, the compile try, the suite, one commit.

## In this commit
`next-88.txt` (sha256 `111f956c…`, equal to next.sh's), this note, `int_check.py` and `core_tests.py` (plan step 1's
scripts, as they are), `stop1b/` (`wip.patch`, `wip-files.sha256`, `red-trial.txt`, `trial1-core2d.txt`,
`trial2-core2d.txt`, `trial3-host.txt`, `probe_neg.py`, `probe-neg.txt`, `anchors-newcore.txt`; the checkout's path in
the trial records written `<repo>` by plain string replacement), and the suite's records (`suite-stop1b*.txt`,
`stop1b-files.sha256`). `target/` and `tests/` are as at `0e6f98b`.

## UNVERIFIED
- The QNX compile of the new core (plan step 3), `core_same.py`, the identity run and the 2000-case A2 record: not run.
- `make hero-test` on the new core: not run (trial 3 ran `tests/host` only).
