# T-12 step 4: the geometry (NEXT 109 item 2; R385; plan sections 4 and 8 step 4)
Card `docs/tasks/T-12.md` with R384, R385 and R386. Builder: Opus 5.5 / xhigh, a fresh session (NEXT 109, copied
verbatim as `next-109.txt`, sha256 `2984de41ae82...`, the value next.sh printed). Checks before the step:
`compgen -e | grep -c '^QNX_'` printed 0; `git branch --show-current` printed `plant-2d`; `git rev-parse --short
master` printed `2ac2596`; HEAD `c066145` (the owner's R386 commit). Compactions in this session so far: none.

## What this step adds
- `checker8/geometry.py`: checker-v8-pre's integer geometry, written from `docs/scenario-format.md` ("Physics", "The 2D
  plant") and never from the core (R53). The plan's table (section 4): `tdiv`, `ceil_div`, `isqrt`, `sin_cos`,
  `yaw_rate`, `yaw_step`, `frame`, `person_meets`, `polygon_meets`, `beam_range`, `in_goal`, and the plant's braking
  as `next_velocity` (the velocity rule, also the yaw rule with both limits dw), `pose_step` ("Position and heading")
  and `brake_step` (both targets 0, then the pose). Also `heading_from_mdeg` ("The state"), `meets` (the objects the
  footprint meets, the person as 0, obstacles by id), `person_range` and `polygon_range` (the scan's two cases) and
  `true_scan` (the 33 beams). Python integers only. No rule uses it yet: K1, K7 and K2 come in step 5, with K2's
  one-sided sweep (R385 item 15) and the clearances.
- `tests/host/test_t12_geometry.py` (10 tests):
  - `Source` (2 tests): the module's syntax tree has no float literal, no true division, no `float()` or `complex()`,
    the math module for `isqrt` only, `math` as its only import, and no simulator or controller name (the list of
    `tests/host/test_checker_independence.py`). Each check is shown failing on a copy with one change.
  - `AgreesWithTheCore` (7 tests): a C harness written in the test and built there with gcc from `sim_core.h` (and
    `sim_scenario.h`'s turn test) gives the core's answer for every input line. The inputs are the documents' edge
    values (the quadrant edges and `u = 2^29`; R = 0, 1000 and 5000 um and 1000 mm; the exact touching corner
    `e_a^2 + e_b^2 = R^2` and one um past it; a polygon touching the footprint's side, front, rear and a corner along
    an edge normal, each next to a copy 1 mm apart; an edge lying on beam 16 and one behind; a circle tangent to beam
    16; a point at the front centre and 1 um ahead; the range cap at 9999 and 10000 mm; collinear, repeated and
    clockwise vertices) plus 20000 seeded inputs per function, or every value where the range is smaller (every
    `robot_heading_mdeg`, every yaw rate of magnitude up to 9999, every `yaw_accel_mrad_s2` from 0 to 20000). The
    harness covers `sim_tdiv`, `sim_isqrt`, `sim_sin_cos`, `sim_heading_from_mdeg`, `sim_yaw_rate`, `sim_yaw_step`,
    `sim_next_velocity`, `sim_frame`, `sim_person_meets`, `sim_polygon_meets`, `sim_meets_mask` with
    `sim_beam_range` (the whole scan: the contact mask and all 33 beams, with 0 to 3 obstacles and the person present
    or not), `sim_rule_goal` and `sim_turn_test` (the step 2 reader's `turn()`). `ceil_div` has no function in the
    core; it is compared with its definition.
  - `CommittedRows` (1 test): every committed 2D section, from the T-11 and T-11b excerpts, read with step 2's reader
    and its fixture found by sha256. On every tick: the velocity rule for v and w against TRACE (after the lease
    check's `state`, `cmd_mm_s` and `cmd_w_mrad_s`; 0 after a contact), the pose step against TRACE's next pose,
    beam 16 of the true scan against `range_true_mm`, every recorded beam of a valid tick against the cast at its
    measured tick `rep_tick`, and `range_rep_mm` against beam 16. Per section: the first contact tick of each object
    against the CONTACT lines, and the first goal tick against TRACE's `goal`. `committed_2d_counts()` is the record's
    measurement, and the test asserts its counts.
- `docs/evidence/T-12/step4_record.sh`, `step4_mutants.py`, `step4_facts.py` and `step4/{red,mutants-run1,mutants,
  green,rows,facts}.txt`.

## Commands and results
- `timeout 3600 bash --norc docs/evidence/T-12/step4_record.sh` (run 2; run 1's mutant output is `mutants-run1.txt`,
  below). Every child runs under `env -i` with PATH and a TMPDIR under `build/t12/`.
  - red 1, on a clone of HEAD `c066145` (no `checker8/geometry.py`) with the test file copied in: `setUpModule ...
    ERROR` (`FileNotFoundError: ... checker8/geometry.py`), `Ran 0 tests`, `FAILED (errors=1)`, `exit=5`.
  - red 2, the same clone with this step's `checker8/geometry.py` (sha256 `aca7b2ff42fd...`), one seeded change at a
    time (`mutants.txt`): `MUTANTS caught=17 of 18 (equivalent: 1)`, `exit=0`. Each mutant names the tests that
    failed and their tags; every mutant but `g-edge-on-beam` fails at least one test that compares with the core or
    with the committed rows.
  - green, in the tree: `Ran 10 tests in 60.347s`, `OK`, `exit=0`.
  - rows (`rows.txt`): the 11 sections with their fixtures, then `COUNTS sections=11 ticks=77311 steps=77300
    turning_steps=548 braking_turns=152 true16=77311 casts=77296 beams=2550768 contacts=4 goals=3` and
    `DIFFERENCES 0`.
- `env -i PATH=/usr/bin:/bin TMPDIR=<repo>/build/t12/step4-tmp python3 -I -B docs/evidence/T-12/step4_facts.py`
  (`facts.txt`): `recorded beams above 0 and below 10000: 42046; equal to the person's cast: 3479; equal to an
  obstacle's cast: 38567`. The beam comparison covers hits on both kinds of object, not only empty ranges.
- The suite before this commit: `step4/suite-step4.txt` (run after this file was written; its result is in that
  record and in the commit message).

## The committed 2D rows
T-11's `t11-2d` run (sections a-ref, a-stp, c-ref, c-stp, t-ref, t-stp, p-2d, long) and T-11b's `b-2d` rows (a-ref2,
p-5, flood); fixtures d-aisle, d-contact, d-turn, d-long, b-2d and b-flood. The four contacts are d-contact's person
and obstacle 1 at tick 0, in both of its sections; the three goal ticks are 2604 (a-ref, a-ref2) and 2605 (long). The
548 steps with `w != 0` (152 of them with the yaw rate shrinking) are the turning rows, so the yaw rule and the pose
step at a nonzero yaw rate agree with the core's own records there. The core has no separate function for a tick's
pose step (it is inline in `sim_rule_tick`, `target/include/sim_core.h:1626-1631`), so `pose_step` and `brake_step`
are compared with the core's records rather than with a harness call. Each step goes through `next_velocity` (also
compared with `sim_next_velocity` on seeded inputs) and `pose_step`.

## The mutants, and the one that survives
Run 1 had 17 mutants and caught 16 (`mutants-run1.txt`, `MUTANTS caught=16 of 17`, `exit=1`). `g-edge-on-beam`
(removing the scan's rule for a polygon edge lying on the beam's line) survived. The reason: such an edge shares its
nearer vertex V with an adjacent edge that is not on the line (the reader refuses collinear vertices). That edge
crosses the line at V, where `N / D = u_V` exactly, so it gives the same range `ceil(u_V / 1000)`. The two differ only
when the front centre lies on the edge between its vertices, and then the footprint meets the polygon and every beam
reads 0. So removing the rule changes no range in any case the tests reach, and I found none it changes. The
rule is the document's, the core has it, and the checker keeps it. `step4_mutants.py` now lists this mutant in
`EQUIVALENT` with that reason; it is still run and reported, and it does not count toward the pass condition. One
mutant on the same rule that does change results was added: `g-edge-behind` (the rule without "hit only when
`max(u) >= 0`"). It is caught (an edge on the line behind the robot reads 0 where the core reads 10000). Run 2 is the
record: 17 of 18 caught, the equivalent one not.

## Where this step goes beyond the plan's words
- `heading_from_mdeg`, `meets`, `person_range`, `polygon_range` and `true_scan` are not in the plan's table: they are
  the document's own steps named as functions, so the rules and the tests can call them.
- The turn test (step 2's reader) is compared with the core's `sim_turn_test`: the plan's "collinear and clockwise
  refusals" among the edge values.
- The committed rows also check the velocity rule and the pose step on every tick, and `range_rep_mm` against beam 16,
  which the plan's section 4 (2) did not name.

## Not done here, and UNVERIFIED
- The R53 copy of `tests/host/test_checker_independence.py` for `checker8/` (the import allow-list over every file
  and the audit-hook run): its audit-hook half runs the checker's command, which does not exist yet. It comes with
  the step that adds `checker8/check.py`. This step's `Source` tests cover `geometry.py` alone.
- K1's and K7's clearances (D2.11), K2's sweep and its one-sided bound (R385 item 15): step 5.
- No 2D section with a turning robot near an obstacle or the person is committed: the contacts are d-contact's at
  tick 0 with the robot at rest, and d-turn has no person. Turning cases near objects are covered by the seeded inputs
  only (poses at any heading), not by a recorded run.
- No QNX run, no QEMU.
