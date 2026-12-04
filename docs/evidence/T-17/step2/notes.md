# T-17 plan step 2 (NEXT 92 item 2; plan section 8 step 2; R362): the tests, the fixtures, then the core

Branch `plant-2d` at `25b268f` (plan step 1); `master` is `2ac2596`. Every record below was made by
`record.py` (this folder): the command as given (HOME's value written `$HOME`), the sha256 of each file the command
names, start and end times, the output, the exit code.

## What changed
- **Core** (`target/include/sim_scenario.h`, `target/include/sim_core.h`, `target/sim/simd.c`), as plan sections 1-4
  and R362 rule it:
  - the parser: the seven 2D keys with their reason words in section 3.1's order (R362 item 9); `obstacle` the one
    key that repeats (at most 16, `too_many_obstacles` before its value is read); the strict turn test in int64
    (R362 item 4: every `cross(j, i)` above 0, else `obstacle_clockwise` or `obstacle_not_convex`); `goal`; OR8's loop
    extended to the 2D keys; `yaw_accel_mrad_s2` 4000 when a 2D file leaves it out; `missing_goal` last (R362 item
    9); `robot_heading_mdeg` 0 .. 359999 (R362 item 1);
  - the printers: the SCENARIO keys' 2D part (`plant=2d`, the five number keys, each obstacle, the goal) after the
    v5 groups and `robot_width_mm=500 wmax_mrad_s=2000` after `lease_ticks`, 2D lines only (R362 item 2;
    `SIM_SCENARIO_LINE_MAX` 640 -> 2560); LAUNCH `plant=2d`; the 2D TRACE form (R362 item 5: the heading and `w` as
    the core holds them); one CONTACT line per contact record (R362 item 3); the 2D ACCEPT line with the yaw rate;
  - R362 item 7: the ACCEPT record's yaw rate is kept in `pgid` and read and written only through
    `SIM_TREV_ACCEPT_W`, defined once after a comment that says so; `sim_rule_cmd_apply_yaw` writes it on the record
    `sim_rule_cmd_apply` makes (the only record it adds, through `sim_trace_event`), the parser writes an entry's,
    `sim_rule_replay` and the ACCEPT printer read it;
  - the replay: `sim_replay_parse_form(.., plant_2d, ..)` takes the 2D ACCEPT line (five fields) for a 2D file, the 1D
    line for a 1D file, the other form being malformed (a 2D file's message names the 2D form; the 1D messages and
    the FAULT message are unchanged); `sim_replay_parse` stays, as the 1D call (`sim_replay.c`, `sim_host.c`
    unedited); `sim_rule_replay` applies an ACCEPT entry with its yaw rate;
  - R362 item 6: a 2D run with no full-scan records counts each tick lost (`complete=0`, rc 3);
  - simd: `rec2d` allocated for a 2D run only, joined to the out-of-memory refusal; `sim_full_scan` between
    `sim_new_form` and `sim_print_head`; the accept log parsed in the scenario's form.
- **Tests and drivers** (`tests/host/`): `test_t17_grammar.py` (A3), `test_t17_sections.py` (A4, with R362 item 7's
  pgid test), `test_t17_replay.py` (A5, with R362 item 6's test), `test_t17_simd_source.py` (the source guard of
  plan 6.5a and R362 item 7's accessor guard), `sim_section2d_host.c`, `sim_replay2d.c`, `t17_cases.py`;
  `sim_model.py` gains the grammar, the 2D keys text and the printed section (appended; T-15's float check still
  passes); `test_t07_grammar.py:96` (below).
- **Fixtures** (R362 item 8): `target/tests/fixtures2d/` `d-aisle.scn`, `d-turn.scn` with `d-turn.accept`,
  `d-contact.scn`, `d-max.scn`, written by `fixtures2d.py` (`fixtures.txt`: FIXTURES=PASS). Not staged (the Makefile
  stages `fixtures/` only).
- **R362 item 10:** `test_t07_grammar.py:96`, case `unknown-2d`, expects `missing_goal` (it expected the unknown-key
  refusal): red on `25b268f`'s core, green on the new one (`red2.txt`, `green.txt`). The report lists it.

## Red, then green (clean builds: each test compiles its drivers with gcc into a fresh temporary folder)
`run_tests.py` runs the five modules (`test_t17_grammar`, `_sections`, `_replay`, `_simd_source`, `test_t07_grammar`)
one by one and prints the inputs' sha256 and each result line.
- `red2.txt` (the red run): the same 11 test, driver and model files as `green.txt` (equal sha256 lines in both
  records; the five fixtures compared equal with `cmp`, not recorded), in a fresh clone of `25b268f` under
  `build/t17/redtree` (the core as it was; the working tree already held the new one):
  grammar 134 failure blocks (`test_table`'s rows, the drawn obstacles, the documented example, the fixtures, the
  longest line; `test_case_count` passes), sections 4 of 5 failing (`test_1d_seeds` passes), replay a setUpModule
  ERROR (`sim_replay2d.c` does not build: no `sim_replay_parse_form`, plan 6.3), source
  guard 4 of 4 failing (8 failure blocks), `test_t07_grammar` 1 failure (`unknown-2d`, R362 item 10).
- `green.txt`: every module passes (grammar 6, sections 5, replay 5, source 4, T-07 grammar 7 tests); the five
  modules took 34 s together (start and end lines), so the suite's 500 seeds stay under plan 6.2's 3 minutes.
- The replay module's new test (R362 item 6, below) has no red of its own in `red2.txt` (the module stops at its
  build error); its catch is mutant m-l1's (`mutants.txt`: `A5-nofull d-aisle: rc 0`).
- `red-run1.txt`: the first red run, with the test files before the faults below were fixed. An earlier try of
  `run_tests.py` ran no test (`-v` before `discover`: unittest's usage error, exit 2 for each module) and was not kept.

## A6: 1D unchanged (`core-same*.txt`)
`core_same.py` (T-16's, copied with the old core at `44774f6`, plan 6.4) builds the unedited `sim_replay.c` and
`sim_host.c` against `44774f6`'s headers and the branch's, and `sim_replay2d.c` against the branch's.
- `core-same.txt`: `CORE_SAME=PASS`: 1293 sections, 33 T-07-form sections, 6000 seeded 1D cases, 7293 `scenario`
  pairs and 7293 `sim_replay2d` / `replay-new` pairs, no pair differing; T-15's judge on the new core prints
  `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99` (information).
- The `sim_replay2d` / `replay-new` pairs compare exit code and stdout byte for byte and stderr without each driver's
  own name before the core's message: the first try (its output not kept) had 31 pairs differing only in
  `sim_replay2d: ` against `sim_host: ` (rc 4 each, stdout equal); the record counts 31 pairs with stderr, none
  differing once the name is taken off.
- `core-same-planted.txt`: `PLANTED=PASS` (the lease at 11 ticks in the new headers: 14607 runs differ: sections
  1281, scenario 7293, replay-new 33, cases 6000; replay2d 0, both sides planted).
- `core-same-planted-2d.txt`: `PLANTED2D=PASS` (added: only `sim_replay2d` built from the planted copy: the 7293
  replay2d pairs differ and nothing else), so the replay2d comparison is shown to see a change.

## A4 with 2000 seeds and the fixtures (`a4-full.txt`)
`A4_FULL=PASS cases=2000 fixtures=4 different=0`: seeds 0 .. 1999 (94 s) and the four fixtures, d-max included (its
60000 ticks take the model 119 s; the suite leaves it out of A4 and runs it in A3 and A5). Kinds over the 2000:
contact 754, obstacle contact 454, goal 650, ACCEPT with a yaw rate 1879, a yaw rate the motor refuses 874. Each
fixture's live section (the driver on the committed `.scn`, plan 6.6): d-aisle 6008 lines `8ec0d912…`, d-turn 1969
lines `7328e952…`, d-contact 109 lines `3e01049d…`, d-max 120014 lines `beb02664…` (full hashes in the record).

## Mutants (`mutants.txt`, `mutants-run1.txt`)
Each on a fresh copy under `build/t17/mutants/`, anchored on text that occurs once (the script refuses otherwise),
each named test run by itself; a catch is a FAIL of that test carrying its tag, never an ERROR.
- `mutants.txt`: `MUTANTS=PASS caught=15/15 control=ok`: the plan's 14 (m-g1 .. m-g5 by A3, m-g4 also by
  `test_t07_grammar`; m-p1 by A3's keys text and A4; m-p2, m-p3, m-p5 by A4's seeds; m-p4 by A4's fixtures; m-r1 by
  A5's seeds; m-r2 by A5's S5; m-s1, m-s2 by the source guard) and m-l1 (added: R362 item 6's lost count dropped,
  caught by the new A5-nofull test). The control copy passes every named test.
- `mutants-run1.txt`: 13 of 14: m-g4's `test_t07_grammar` catch was named with the tag `A2-reason`, but that test
  asserts exit 2 (`A2-refuse`, `test_t07_grammar.py:145`) before the word (`:146`), so a mutant that takes the file
  stops there; it failed as `A2-refuse`. The script's tag was changed with that reason; the test was not.

## Faults found in my own tests and scripts (none in a ruled rule or an expectation)
Each was found before any green record: 1 to 3 when the tests first ran on the new core, 4 by reading:
1. `test_t17_grammar.py`'s reducer for C's missing-key message matched key names of letters and `_` only
   (`[a-z_]+`), so `brake_mm_s2` was left unreduced; now `[a-z0-9_]+`. The row's expectation `(None, missing_key)`
   is unchanged.
2. `test_t17_simd_source.py`'s pattern for an assignment to `rec2d` also matched the comparison `rec2d ==`; now
   `rec2d\s*=(?!=)`.
3. The same file's planted `no-scan` text named the call with a line end the source line (which has a comment) does
   not have; now the call alone.
4. `test_t17_sections.py`'s `TestPgid` had a class docstring; now a comment (CLAUDE.md lesson T-15).
Script faults: `run_tests.py` (the `-v` order above; a porcelain line read with `strip()`, which cut the first path's
first letter in the record's `target/` line; both fixed before `red2.txt`), `core_same.py` (found by reading, before its
first run: T-16's `identity.py` would have shadowed T-15's on the path; T-15's folder comes first and the record names
each imported module's file).
- **Added beyond the plan**, each stricter, each with its test: `test_a_2d_run_without_the_full_scan_is_incomplete`
  (R362 item 6: `sim_host replay` on d-aisle and d-contact with an empty log: rc 3, `lost=` every TRACE line,
  `complete=0`, 1D TRACE lines, a 2D SCENARIO line) with mutant m-l1; `core_same.py --planted-2d`.

## The compile try (`compile-try.txt`)
`compile-try.sh` (T-16's, copied with T-17's paths): `target/sim/simd.c` (`a54e2f3d…`, the one target source that
includes the changed headers) compiles with the SDP's `ntox86_64-gcc` 12.2.0 and the lab's warning flags, `-c`,
exit 0. Not a record of the QNX build: that is the owner's `make target` (NEXT 92 item 3).

## Open question for the lead (Q-S2-1)
A 2D run with no full-scan records (only the unedited 1D drivers make one; simd always gives `rec2d`) prints its
CONTACT lines in the 2D form, as plan section 2 says (`CONTACT and ACCEPT take it by plant_2d`), but the core keeps a
tick's y and heading only in `rec2d`, so those lines print `y_um=0 heading=0`, values not kept
(`sim_core.h`, the CONTACT printer's comment). The section is already rc 3, `complete=0` and of mixed forms (1D
TRACE, 2D SCENARIO), so a reader takes it as INCONCLUSIVE. The new A5-nofull test pins today's lines. Options: keep
it; print the 1D CONTACT form there; or print no CONTACT line without `rec2d`. No change is made before a ruling.

## UNVERIFIED
- The QNX build: the owner's `make target` (NEXT 92 item 3), next.
- Any run on the target, and the readers (`host/evidence.py`, `lab_judge.h`, `sim_trace_read.h`) on 2D sections:
  T-12's card (plan section 5).
