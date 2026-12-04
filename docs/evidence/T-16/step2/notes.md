# T-16 plan step 2: notes on the records (NEXT 89 item 2)

Plan section 7 step 2 (`docs/evidence/T-16/plan.md`; sections 2 (a), 4 and 6.2), with R356 item 5 and R357 item 4
(`docs/tasks/T-16.md`). Every result below is in this folder with its command line; nothing here was run on QNX or in
QEMU. HEAD for every run: `ebfb281` (plan step 1); `target/` is not changed in this step (NEXT 87).

## The identity through C (A5)
- `docs/evidence/T-16/identity.py` is a copy of `docs/evidence/T-15/identity.py` (R356 item 5: "may be reused by copy
  into this card's evidence, its model replay replaced by the C replay"). `identity-vs-t15.diff` (GNU `diff -U0`) is
  every changed line. What changed: the docstring's head (what T-16 changed, and nothing else); T-15's folder on the
  import path and its `exclusions.txt`; the model's load and replay replaced by `sim_replay` built from the working
  tree's `target/include` (each header's sha256 printed) with `c_trial.py`'s reading of its output and refusals
  (plan section 4); R357 item 4's FULL and SCENARIO checks after T-15's judge (renamed `judge_a6`, unchanged), with
  exactly the two m12 S6 sections as FULL exceptions (expected first difference `diff:TRACE/STALL`); compile-time
  mutants on a copy of `target/include`; three more seeds (below). T-15's inputs, reader, fixture lookup, A6 set,
  exclusions, kinds and checks are unchanged.
- `identity.txt`: `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99 full=1192 scenario=788`. FULL:
  1192 of the 1194 SAME sections equal with the timing fields too; the two listed exceptions each print
  `FULL-EXCEPTION-AS-EXPECTED ... diff:TRACE/STALL` (the run printed no STALL, C prints `STALL 63 ...`). SCENARIO:
  788 committed-form and T-07-form SAME sections equal without `mode=`.
- `identity-seeds.txt`: `SEEDS=PASS seeds=11`.
  T-15's eight seeds, as plan section 6.2 lists them, each caught by its check; and three added, one for each check R357
  item 4 made a pass condition after the plan was written, so that each is seen failing once (CLAUDE.md, T-01 M5: every
  condition in a PASS expression is shown failing): `full-field` (one SUMMARY's `max_lateness_ns=` one more, a field
  only FULL compares: FULL-DIFF), `full-exception` (a FULL-equal section listed as an exception: FULL-EXCEPTION),
  `scenario-key` (one SCENARIO line's `brake_mm_s2=` one more, in a committed-form or T-07-form section; the first is
  S-02's `e2-crash` `simd.M1`, committed form: SCENARIO-DIFF). The plan's line was `SEEDS=PASS seeds=8`; with the three
  it is `seeds=11` (stricter: nothing of the eight changed).
- `identity-mutants.txt`: `MUTANTS=PASS mutants=7`. Failures by tag: brake NOT-SAME 804, EXCLUDED-KIND 14,
  FULL-EXCEPTION 2; lease NOT-SAME 380, EXCLUDED-SAME 10, SCENARIO-DIFF 621, FULL-EXCEPTION 2; range NOT-SAME 746,
  EXCLUDED-KIND 13; heading NOT-SAME 776, EXCLUDED-KIND 17; yaw NOT-SAME 776, EXCLUDED-KIND 17; trig NOT-SAME 1019,
  EXCLUDED-KIND 53, FULL-EXCEPTION 2; width none (`IDENTITY=PASS`). The lease mutant's SCENARIO-DIFF lines are a
  real catch: C's SCENARIO line prints `lease_ticks=` from `SIM_MOTOR_LEASE_TICKS` (`target/include/sim_scenario.h`,
  `sim_scenario_format`), so every committed-form and T-07-form section still SAME on the A6 set (621) shows 11.
  The FULL-EXCEPTION lines (brake, lease, trig) come from the two m12 sections no longer being SAME on the A6 set.
  Each mutant's anchor (the whole line) is named in `docs/evidence/T-16/step1/notes.md` (the green commit's record, as
  plan section 6.2 says) and in the script's `MUT_ANCHORS`; each was found once and replaced on a copy under
  `build/t16/mut/<name>/include`, and `sim_replay.c` built against the copy (the build line is in each MUTANT line).
  The six expected to fail each fail with NOT-SAME failures; the width mutant (H = 0) stays `IDENTITY=PASS`. The counts
  are large because each mutant changes a rule that most 1D sections reach. The replay is deterministic and the
  unmutated run is SAME on every section not excluded, so each NOT-SAME comes from the mutant's change (T-02 S5).

## The rules map (plan section 2 (a))
- `docs/evidence/T-16/rules_map.py`: every `###` subsection of `docs/scenario-format.md:249-406` (12, the file's
  sha256 checked equal to T-15's committed file's) must be cited by line (a `:N` or `:N-M` in a comment of
  `target/include/sim_core.h`, right after `docs/scenario-format.md` or after a space or `(`) by a citation that
  starts or ends in it, and every cited line must lie in 249-406.
- `rules-map.txt`: `RULES_MAP=PASS subsections=12 cited=12 citations=26` (one SUBSECTION line per subsection,
  with the core's lines that cite it, and one CITATION line per citation).
- `rules-map-planted.txt`: the same check on a copy of the core's text with the one citation of "The goal" removed
  (the plan's red, "a copy with one citation removed"): `UNCITED 388-392 'The goal (spec D1.7)'` and
  `PLANTED=PASS subsections=12 cited=11 citations=25`.
- Its first try (from `build/`, before plan step 1's commit) found "Today's aisle as the special case" (397-406) cited
  only by name; the citation was added in plan step 1 (comment only; see `step1/notes.md`, Inputs).

## Next
- Plan section 7 step 3: STOP for the owner's QNX compile (A7), NEXT 87 item 3.
