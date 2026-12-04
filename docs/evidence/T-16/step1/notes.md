# T-16 plan step 1: notes on the records (NEXT 89 item 2)

Plan section 7 step 1 (`docs/evidence/T-16/plan.md`), with R357, R358 and R359 (`docs/tasks/T-16.md`). Every result
below is in this folder with its command line; nothing here was run on QNX or in QEMU. Paths are relative to the
repository root; the checkout's path is written `<repo>` where a tool printed it.

## Inputs
- HEAD `fa29952` (the owner's R359 commit) on `plant-2d`; master `2ac2596`.
- `patch-check.txt`: `docs/evidence/T-16/stop1b/wip.patch` applied at `--fuzz=0` to HEAD gives the four files of
  `stop1b/wip-files.sha256` byte for byte (`patch rc=0`, 4 `OK`, `check rc=0`).
- Changed since `wip.patch` (diffs in `diffs/`, GNU `diff`):
  - `tests/host/test_sim_core2d.py`: C4, C5 and C7 run moved +50000 mm in y with the model's shift check (R359,
    below); its docstring names R359; one assert message in C1 rewrapped to stay under 120 columns (no change to what
    it asserts).
  - `target/include/sim_core.h`: comments only, no code line: `sim_polygon_beam`'s said "range in um ... rounded up to
    mm" (the function returns mm, rounded up); the header now cites "Today's aisle as the special case" by line
    (`:397-406`), which plan section 2 (a)'s map needs of every subsection (found by step 2's `rules_map.py`, tried from
    `build/` before this commit: 11 of 12 subsections were cited; NEXT 87 lets nothing in `target/` change after this
    commit); two new comments shortened to 120 columns (`SIM_MOTOR_WMAX`'s and `rec2d`'s). The records below were all
    made, or made again, on this final core (each prints its sha256).
  - `tests/host/sim_core2d_host.c` and `target/include/sim_scenario.h`: unchanged.

## R359: C4, C5 and C7 moved +50000 mm in y
- `moved_case()` adds 50000 mm to the start y, the person's y, every obstacle vertex's y and the goal's two y values,
  but leaves T-15's `FAR_GOAL` (never reached; moved it would leave the quadrant). Every run of the three tests goes
  through `Cases2D.moved()`: C on the moved case must equal the model on the moved case (as every C case), and the
  model's run of the moved case must equal its run of T-15's own inputs in every output (`rows`, `scans`, `reported`,
  `mid`, `contacts`, `contact`, `goal_tick`, every entry's result) and in `rows2d` with y plus 50000000 um
  (`shift_differences()`). T-15's own asserted values (none is on y) are then asserted on C's output, as before.
- Runs moved: C4 5, C5 5, C7 3 (counted by the script that made the edit).
- The shift check's own control (in C7): a moved case whose start is moved 1 mm more than the rest must give exactly
  `rows2d` as the difference; it does (C7 passes in `green.txt`).

## Red, then green (plan step 1)
- `red.txt`: `core_tests.py red` with the final test file and driver on today's core (`target/` equal to `2ac2596`,
  checked with `git diff --quiet 2ac2596 -- target/` before the run): `RED=PASS tests=28 fail_with_own_tag=28
  unexpected=0` (the driver does not build: `struct sim_obstacle` has no definition).
- The 2D core put back from `build/t16/step1/core/` (checked against `stop1b/wip-files.sha256`), then the comment
  changes listed under Inputs.
- `green.txt`: `core_tests.py green`: `GREEN=PASS tests=28 ok=28`.

## R358: the wall-free guard's case re-anchored
- `r358-red.txt`: the unchanged `tests/host/test_simd_source.py` on the new core: 19 tests, 1 failure,
  `test_codex_edit_and_its_variants`, `AssertionError: 0 != 1 :         s->x_um += s->v_um_s / 100;` (the anchor's
  count is 0: the 2D step replaced that line), `rc=1`.
- The edit (`diffs/test_simd_source.py.diff`, new lines 617-624): the case's anchor moves to the 2D x line of
  `sim_rule_tick` (`s->x_um += sim_tdiv(d * cs, SIM_Q30);`), the same planted field `last_wall_ns`, the same expected
  message; two new cases plant the same field on the y line (`s->y_um += sim_tdiv(d * sn, SIM_Q30);`) and on the theta
  line (`s->theta += (uint32_t)(s->w / 100);`), each with the same message (each anchor is the whole line, with its four
  leading spaces). No other line of the file changes.
- `r358-green.txt`: the module on the new core: 19 tests, all ok, `rc=0`.
- The guard's own code is not changed, so the plan's section 6.1 addition to `RULE_FIELD` is not made (R358: "the
  guard's own code does not change").

## 1D output unchanged (plan section 6.3)
- `core-same.txt`: `core_same.py`: `sim_replay.c` and `sim_host.c` (both unedited) built against `2ac2596`'s
  `target/include` and against the branch's; every one of the 1293 sections' inputs through both `sim_replay`s (the 14
  incomplete sections included), the 33 T-07-form sections through both `sim_host replay-new`, 6000 seeded 1D cases
  (`random_case`, seeds 0-5999, contact-prone on the odd seeds) through both `sim_host replay`: stdout, stderr and exit
  code byte for byte. `CORE_SAME=PASS sections=1293 t07=33 cases=6000`. Information on the same run: T-15's judge on
  the new core's `sim_replay` prints `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99`.
- `core-same-planted.txt`: `--planted`, the new side built from a copy with `SIM_MOTOR_LEASE_TICKS 11u`:
  `PLANTED=PASS sections=1293 t07=33 cases=6000 different=7314`.
- A first version of the script replayed only the 1279 sections T-15's reader finds complete; the plan says every
  section's inputs, excluded and refused ones included, so the 14 incomplete ones (11 unended, 2 with rc=3, 2 with
  rc=4; listed in the record's SECTION lines) are now replayed too, and the last line takes the plan's form. Both
  records were made again with the final script (its sha256 is in each record's second line).

## R357 item 1: mutants whose catch moves
- `mutant_moves.py` (added for this list): each of the 16 committed patches that change `sim_core.h` (T-02's m1-m10,
  m12, m13, m14; T-03a's m19; the host mutants h1, h2) applied at fuzz 0 to `2ac2596`'s core and to the branch's, then
  `core_same.py --mutant`: every 1D output of the 1293 sections, the 33 T-07-form sections and the 6000 seeded cases
  compared between the two patched cores; and T-02's footprint edge check (`tests/host/test_sim_core.py`'s
  `edge_problems`, the check `test_host_mutants_are_caught` needs to find problems) on both patched `sim_host`s, its
  `footprint`-command part and its replay part counted apart.
- **The 14 mutants of the motor, writer, log, stall, latency and velocity rules** (m1-m10, m12, m13, m14, m19): every 1D
  output equal on the two cores, and the same edge counts (0 and 0) on both. On these inputs their catch cannot have
  moved. T-02's catches of m1-m14 came from QEMU runs of each mutant build (`docs/evidence/T-02/mutation.md`'s table:
  `make sim MUTANT=mN`, each caught by the tests it names); m19's is T-03a's record, not re-read in this step
  (UNVERIFIED here). This card runs no QEMU.
- **h1 (the rear edge) and h2 (the front edge) of `sim_in_footprint`:** the replay part of the edge check caught each
  on the old core (1 problem each) and catches neither on the new (0), because a run's contact now goes through
  `sim_person_meets` (plan section 2, R357 item 1). Both are still caught by
  `test_sim_core.TestFootprintEdges.test_host_mutants_are_caught` through `sim_host`'s `footprint` command (2 problems
  each on the new core). h2 also changed the replay of 2 recorded sections on the old core
  (`docs/evidence/T-03a/runs/lab-m21-20261113T154734Z/serial.log`, `simd.C7` and `simd.C7-replay`: at tick 590 the
  robot's front is exactly at the person, x = 9000000 um, and the old core with h2 prints contact 0 where the record
  has 1) and of 7 seeded cases; on the new core it changes none. The two edges are now `sim_person_meets`'s;
  test_sim_core2d's E1 and E2 mutate those and are caught end to end (R357 item 1).
- **Mistake, run 1 (`mutant-moves-run1.txt`):** my first pass condition, stated before the run, was "the mutants whose
  1D outputs differ between the two cores are exactly h1 and h2". It printed `MUTANT_MOVES=FAIL mutants=16 moved=h2
  same=15`: h1 changes no output of any section or seeded case on either core (nothing but T-02's own edge case
  reaches the rear edge exactly), so the comparison cannot see it, though its replay catch did move (old replay=1, new
  replay=0, in that run's own row). That condition measured whether the inputs reach a line, not whether a catch
  moved. The condition was changed, with this reason written in the script's docstring, to what plan section 2 states:
  a catch moves when the edge check's replay part catches the mutant on the old core and not on the new; h1 and h2
  must also still be caught on the new core, and every other mutant must be SAME with equal counts. No test, no
  expected output of the plant and no threshold changed. Run 2, from the corrected script, printed
  `MUTANT_MOVES=PASS mutants=16 moved=h1,h2 same=14` on the core before the comment changes above; `mutant-moves.txt`
  is the same script on the final core:
  `MUTANT_MOVES=PASS mutants=16 moved=h1,h2 same=14`.

## Plan step 2's identity mutants: their anchors in the code as written (plan section 6.2)
Each is a one-place text change on a copy of `target/include` (under `build/t16/mut/<name>/`); every anchor below was
counted once in the files of this commit (a script's `str.count`, before the commit). The line is given without its
leading spaces; the anchor is the whole line.
- `brake` (`sim_core.h`, `sim_rule_tick`, the velocity step's brake limit): `(int64_t)s->sc.brake_mm_s2 * 10);` becomes
  `(int64_t)s->sc.brake_mm_s2 * 10 + 100);` (+100 um/s per tick).
- `lease` (`sim_motor.h`): `#define SIM_MOTOR_LEASE_TICKS 10u` becomes `... 11u`.
- `range` (`sim_core.h`, `sim_beam_range`, the person's beam, the one a 1D run has):
  `int64_t mm = ((pu - g > 0 ? pu - g : 0) + SIM_LIDAR_MM_UM - 1) / SIM_LIDAR_MM_UM;` becomes
  `int64_t mm = (pu - g > 0 ? pu - g : 0) / SIM_LIDAR_MM_UM;` (ceil rounded down).
- `heading` (`sim_core.h`, `sim_init`): `s->theta = sim_heading_from_mdeg(sc->robot_heading_mdeg);` gets ` + 1u` before
  the `;`.
- `yaw` (`sim_core.h`, `sim_rule_tick`): `s->theta += (uint32_t)(s->w / 100);` gets ` + 1u` before the `;` (the heading
  grows one unit per tick).
- `trig` (`sim_core.h`, `sim_taylor_cos`, C(t)'s last step): `return SIM_Q30 - sim_q30_mul(t2, h) / 2;` becomes
  `return SIM_Q30 - 1 - sim_q30_mul(t2, h) / 2;` (cos 0 = 2^30 - 1).
- `width` (`sim_core.h`, `sim_meets_mask`, H in the person's test): `(int64_t)SIM_ROBOT_WIDTH_MM * 1000 / 2)) {`
  becomes `0)) {` (H = 0), expected `IDENTITY=PASS`.

## A2's 2000 cases (R357 item 5, at the green step)
- `a2-full-green.txt`: `a2_full.py`: seeds 0-1999 through C and the model, every tick, contact, goal and entry equal:
  `A2=PASS cases=2000 differing=0 min_coverage=139` (each of the 12 situations reached in at least 139 cases; floor 20).

## Integers only, and the compile try
- `int-check.txt`: `int_check.py` on the final headers: `A6=PASS files=2`; `--planted`: `PLANTED=PASS planted=22
  controls=6`.
- `compile-try.txt`: `docs/evidence/T-16/compile-try.sh` (a copy of `docs/evidence/T-07/compile-try.sh` with T-16's
  card file, scratch folder and default file): `target/sim/simd.c` compiled with the SDP's `ntox86_64-gcc` 12.2.0
  (`-std=gnu11 -O2 -g -Wall -Wextra -Werror -c`), `exit=0`. A try only (R357 item 6): A7 is the owner's `make target` at
  plan step 3.
