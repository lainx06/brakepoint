# Crash-Test Lab v1.0 spec (draft)

Status: draft for the lead's rulings, card SP-01 (`docs/tasks/SP-01.md`). This file is R184's spec. It is not the
freeze (R184): the freeze is checker-v8 with LAB_FREEZE-4, later (CONTEXT §5 step 7). S-02's experiments (R186) test
the assumptions below, and the spec is amended where one fails. Every choice is a proposal until its `Ruling:` line
names an R number.

Line references read at: `a8af9bfc75a3aa15af66ca587a8615ad2115fa26`

How to read it:
- Each section opens with its facts, each with its evidence (a repo path and line, or a committed record). A fact the
  builder has not checked is marked UNVERIFIED with what would check it.
- Each decision is a `D<section>.<n>` heading with its options (each with what it costs and what it rules out), its
  evidence, the builder's proposal, the S-02 experiment that tests the proposal's assumption (or "none needed"), and
  its ruling. The lead's ruling text is copied verbatim onto the `Ruling:` line; the proposal stays as written.
- A requirement that is not a choice (it comes from an earlier ruling) has a `Requirement` heading and no ruling line.
- A file a later card will create is written `new:<path>`.
- Words: verdicts are PASS / FAIL / INCONCLUSIVE, each with its scope. CLAUDE.md's banned words appear only inside
  double quotation marks, as a rule being stated. Every timing statement is "in emulation, under these assumptions",
  with the list. The plant stays "a simplified software-in-the-loop plant" (R205).
- Rulings applied so far: R250 and R251 (the process and this file's layout). No content ruling yet.

Drafting stops (`docs/evidence/SP-01/plan.md`, accepted by R251): stop 1 drafts sections 1, 6, 7 and 8; stop 2
sections 2-5; stop 3 sections 9-14. A section not yet drafted says so.

## Traceability
Every R184 bullet and every item of the card (`docs/tasks/SP-01.md`, Scope and A1) with the section that answers it.
This card's check, `spec_check.py` in the card's evidence folder (added with this file at stop 1, so not cited as a
path here), checks that every row names a heading that exists here.

| Id | Item | Section |
|---|---|---|
| R184-1 | K1-K6 and the F8 rule: when each applies, its evidence, precedence, INCONCLUSIVE; K4's window | 2. Checker rules K1-K6 and F8, in 2D |
| R184-2 | The timing-gate policy: clock, threshold, what one late cycle invalidates, calibration | 4. The timing gate |
| R184-3 | What K5 and K6 can observe; what missing attribution does to the verdict | 3. K5 and K6 |
| R184-4 | How each doubt is closed from pre-freeze records | 5. How each doubt is closed |
| R184-5 | Contract v4/v5 semantics | 6. Contract v5 |
| R184-5-GRAMMAR | The scenario grammar (combinations, seeds, per-reply control) and run termination | 7. The scenario grammar and run termination |
| R184-6 | One shared record format for every new simd record | 8. One shared record format |
| S1 | The 2D plant | 1. The 2D plant |
| S2 | Checker rules K1-K6 and F8, in 2D | 2. Checker rules K1-K6 and F8, in 2D |
| S3 | K5 and K6 | 3. K5 and K6 |
| S4 | The timing gate | 4. The timing gate |
| S5 | How each doubt is closed; grandfathered runs | 5. How each doubt is closed |
| S6 | Contract v5 | 6. Contract v5 |
| S7 | The scenario grammar and run termination | 7. The scenario grammar and run termination |
| S8 | One shared record format | 8. One shared record format |
| S9 | GUARD G1-G7 | 9. GUARD G1-G7 |
| S10 | HAM and F8 | 10. HAM and F8 |
| S11 | The report generator | 11. The report generator |
| S12 | The fault-path secpol auditor | 12. The fault-path secpol auditor |
| S13 | lab_test's role | 13. lab_test's role |
| S14 | Controller candidates | 14. Controller candidates C1-C12 |
| S15 | The traceability table | Traceability |
| P2D-1 | Plant choice: arc-exact or explicit integration | D1.1 Integration: explicit or arc-exact |
| P2D-2 | Plant choice: robot width | D1.2 Robot width |
| P2D-3 | Plant choice: the scan's N and spread | D1.3 The scan's N and spread |
| P2D-4 | Plant choice: signed coordinates | D1.4 Signed coordinates or the quadrant |
| P2D-5 | Plant choice: whether a shelf contact is K1 | D1.5 Shelf contact and K1 |
| P2D-6 | Plant choice: how K2 treats a person off the path | D1.6 A person off the path |
| P2D-7 | Plant choice: a goal region for K4 | D1.7 A goal region |
| P2D-8 | Plant choice: per-beam allowances | D1.8 Per-beam allowances |
| GUARD-G1 | GUARD G1, the path clash (mount prefix) | 9. GUARD G1-G7 |
| GUARD-G2 | GUARD G2, turning | 9. GUARD G1-G7 |
| GUARD-G3 | GUARD G3, GUARD's environment | 9. GUARD G1-G7 |
| GUARD-G4 | GUARD G4, fault targets | 9. GUARD G1-G7 |
| GUARD-G5 | GUARD G5, legal limits for GUARD's own contract | 9. GUARD G1-G7 |
| GUARD-G6 | GUARD G6, build and policy | 9. GUARD G1-G7 |
| GUARD-G7 | GUARD G7, evidence | 9. GUARD G1-G7 |
| OI-7 | The "Matches the earlier committed record" line | 11. The report generator |
| OI-8 | The generator's wording fixes | 11. The report generator |
| OI-9 | System Profiler needs a workspace project | 11. The report generator |
| R214-COND | One-CPU runs intermittently miss the frozen 5 ms limit | 4. The timing gate |
| S01-2 | A matrix section outside S5; R227's four rows | Facts carried to stop 2: the four rows over the frozen limits |
| S01-3 | Health evidence for a published snapshot recording | 4. The timing gate |
| O-S01-1 | lab_test's C4/C8 have no progress check | 13. lab_test's role |
| GATEA-G3 | No PASS for grandfathered runs under checker-v8 | 5. How each doubt is closed |
| GATEA-G5A | Move-then-quit must not PASS | 2. Checker rules K1-K6 and F8, in 2D |
| R205-A | Today's 1D aisle as the special case, every committed run identical | Requirement 1.A Today's aisle replays identically |
| R174-V4 | v4 controllers reported apart for allowances new in v5 | D6.1 Contract versions 4 and 5 |
| R209 | Per-reply log delays cannot be produced today | D6.2 Per-reply log delay |
| R192 | The feasibility witness | D6.7 The feasibility witness |
| TIMING-GAPS | The eight gaps of the timing-records study | D8.3 The eight timing gaps |

## 1. The 2D plant

### Facts: the 2D plant
- R205 makes the plant 2D before the final freeze: x, y, heading, turning and obstacles, no 3D physics model, with
  today's aisle as the special case y = 0 (`docs/CONTEXT.md:423-437`).
- S-01 part 5 is a design study, a proposal, not a ruling (`docs/evidence/S-01/plant-2d.md:1-10`). Its state table
  (`docs/evidence/S-01/plant-2d.md:38-44`), integer trigonometry (`docs/evidence/S-01/plant-2d.md:46-53`), yaw rule
  (`docs/evidence/S-01/plant-2d.md:54-61`), position step (`docs/evidence/S-01/plant-2d.md:62-68`), footprint,
  obstacles and contact (`docs/evidence/S-01/plant-2d.md:69-83`) are the starting point for the decisions below.
- Today's plant is integer-only, in µm and µm/s, with `x_k = x_(k−1) + v_k / 100` and every `v_k` a multiple of 100,
  so the step is exact (`docs/scenario-format.md:116-119`). Ticks decide; wall time is recorded only
  (`docs/scenario-format.md:60-82`).
- The checker shares no code with the plant (R53) and works geometry out with its own implementation
  (`docs/checker-rules.md:1-9`).
- The study's throwaway prototype reproduced 35 of 35 committed 1D sections, from four runs, line for line in its 1D
  mapping, and five of six seeded changes showed as DIFF (`docs/evidence/S-01/plant-2d.md:245-264`). It shows nothing
  about turning, the C core, the log rule, STALL or SUMMARY lines, or any checker rule in 2D
  (`docs/evidence/S-01/plant-2d.md:266-275`).
- UNVERIFIED: whether today's core lets x go below 0 when a robot reverses from `robot_start_mm=0` (not read in
  `target/include/sim_core.h` for this spec). No plant rule bounds the floor today as far as the documents say
  (`docs/scenario-format.md:91-131`).

### Requirement 1.A Today's aisle replays identically
Source: R205 (a) (`docs/CONTEXT.md:429-430`); the study's check (`docs/evidence/S-01/plant-2d.md:188-198`).
- A 1D scenario file (one with none of section 7's 2D keys) is run by the 2D plant with y = 0, heading 0 and every yaw
  rate 0, and prints today's SCENARIO and TRACE forms.
- Before the `plant-2d` branch merges, every committed simd section of every committed run folder is replayed on the
  host through the branch's C core in 1D mode, and through the branch's Python model, and its lines equal the recorded
  ones by the determinism claim's fields (`docs/trace-format.md:143-148`). The count of run folders comes from a
  listing made for that card. At this spec's read-at commit, `ls -d docs/evidence/*/runs/*/ | wc -l` printed 133,
  under 10 `runs` folders (the builder's listing, 2026-11-22). That card counts sections the same way.
- The exactness points the study lists (`docs/evidence/S-01/plant-2d.md:192-198`) are host tests on the branch, plus
  one more from D1.1: the half-step heading is exact at w = 0.

### D1.1 Integration: explicit or arc-exact
**Options.**
- (a) Explicit, the study's proposal: `x_k = x_(k−1) + trunc(v_k/100 × cos θ_(k−1))`, the same for y with sin, then
  `θ_k = θ_(k−1) + w_k/100` (`docs/evidence/S-01/plant-2d.md:62-67`). Costs: every step's direction lags the turn by
  half a step's angle, so after turning through an angle Φ the robot is about `v Δt × sin(Φ/2)` from the exact arc:
  up to one step's travel (20 mm at 2 m/s, the size of K2's margin) after a half turn (the builder's arithmetic, not
  run). Rules out: nothing at w = 0.
- (b) Midpoint heading: the same formulas with `θ_(k−1) + w_k/200` in place of `θ_(k−1)`. Holding v_k and w_k over the
  step (as the 1D rule holds v_k), the exact chord of a constant-rate turn points along the heading at the step's
  middle, so the direction is exact and only the chord's length is off, by a factor of about `1 − (w Δt)²/24`: at
  |w| = 2 rad/s and Δt = 10 ms, about 0.33 µm on a 20 mm step, under the 1 µm grid (the builder's arithmetic, not
  run). Costs: w must be a multiple of 200 binary-angle units per second so the half step is exact (D1.11). Rules out:
  nothing at w = 0, where it equals (a).
- (c) Arc-exact: direction as (b) and length `v Δt × sinc(w Δt / 2)`. Costs: a second integer polynomial (sinc) in C,
  Python and the checker's model, and its tests, for a sub-µm gain over (b). Rules out: nothing at w = 0.

**Evidence.** `docs/evidence/S-01/plant-2d.md:62-68` (the study's step and its note that arc-exact changes nothing at
w = 0); `docs/scenario-format.md:116-119` (today's exact step).

**Proposed:** (b), which differs from the study's (a). It costs one constant and the multiple-of-200 rule, keeps one
sin/cos pair per tick, and its turning error stays below the integer grid, where (a)'s drift is visible.

**S-02 test:** none needed (host tests: C against Python on random 2D inputs, and the drift against a floating-point
arc, printed for information only).

Ruling: pending

### D1.2 Robot width
**Options.**
- (a) A constant `SIM_ROBOT_WIDTH_MM = 500`, printed on every 2D SCENARIO line like today's constants. Costs: one
  footprint for every run. Rules out: campaigns over robot size.
- (b) A constant 600 mm, a square footprint. Costs: as (a); wider than the study's choice. Rules out: as (a).
- (c) A scenario key `robot_width_mm` with standard 500. Costs: one more variable for every campaign and threshold
  derivation, and a key the checker must cross-check. Rules out: nothing.

**Evidence.** `docs/evidence/S-01/plant-2d.md:69-70` (500 mm proposed), `docs/evidence/S-01/plant-2d.md:162`
("500 (or a constant)"); `docs/scenario-format.md:43-45` (today's constants); `docs/checker-rules.md:322-329` (the
checker's inputs, each a documented constant).

**Proposed:** (a). A constant joins the threshold inputs the way `robot_length_mm` does, and the width does not change
any committed 1D result (the `width0` mutant, `docs/evidence/S-01/plant-2d.md:264`).

**S-02 test:** none needed.

Ruling: pending

### D1.3 The scan's N and spread
**Options.**
- (a) 33 beams, 3° apart, ±48°, the study's proposal (`docs/evidence/S-01/plant-2d.md:95-96`). Costs: 3° is not a
  whole number of binary-angle units (2^32 per turn gives 35791394.13 per 3°), so the bearings need a rounding rule
  in simd, the checker and the scan header. Rules out: nothing else.
- (b) 33 beams, 2^25 units (2.8125°) apart, ±45° (beam 16 is bearing 0). Costs: about 160 bytes per reading, 33 ray
  casts per tick per obstacle. Every bearing is an exact integer. Rules out: a view wider than ±45°.
- (c) 17 beams at 2^26 units (5.625°), ±45°. Costs: half the casts; a person of radius r is between beams beyond a
  shorter range (below). Rules out: thin obstacles at range.
- (d) 1 beam: today's reading only. Costs: none new. Rules out: steering by the free space (GUARD G2,
  `docs/evidence/external/guard-integration-notes.md:60-62`) and every off-axis obstacle.

**Evidence.** `docs/evidence/S-01/plant-2d.md:85-111` (the scan and why a scan); `docs/device-contract.md:231-254`
(today's reading).

**Proposed:** (b). It keeps the study's beam count and centre beam, with exact integer bearings.
- Fact for the scenario author (geometry, the builder's arithmetic, not run): adjacent beams at 2.8125° are about
  R × 0.049 apart at range R. So a person circle of radius r is crossed by some beam out to roughly R = r / 0.0245:
  about 10 m for r = 245 mm, 5 m for r = 123 mm. A smaller person can sit between beams. That is a plant fact, not a
  fault: K2 is judged from the first tick a beam reports the person (section 2).

**S-02 test:** none needed.

Ruling: pending

### D1.4 Signed coordinates or the quadrant
**Options.**
- (a) The quadrant, the study's proposal: inputs stay unsigned, 0 .. 100000 mm in x and y, and the 1D aisle is the
  edge y = 0 (`docs/evidence/S-01/plant-2d.md:168-169`). Costs: a 2D scenario with room on both sides of its path puts
  the path at some y > 0. Rules out: obstacles at y < 0 in a scenario that keeps the 1D aisle at y = 0, which no 1D
  file has.
- (b) Signed numbers for the 2D keys only (`-?` before today's number form). Costs: a grammar change in simd's parser
  and in the checker's own fixture reader, and sign tests in both. Rules out: nothing.

**Evidence.** `docs/scenario-format.md:21` (numbers carry no sign); `docs/evidence/S-01/plant-2d.md:168-169`.

**Proposed:** (a). The rules are the same wherever the path lies, so a straight 2D path at any y gives the 1D verdicts
(a test on the branch, `docs/evidence/S-01/plant-2d.md:213`). 1D files are untouched. The plant state stays `int64`,
so a robot may still drive below y = 0 in a run; only inputs are unsigned.

**S-02 test:** none needed.

Ruling: pending

### D1.5 Shelf contact and K1
**Options.**
- (a) K1 covers every obstacle: "the robot never touches anything". Costs: K1's meaning changes, so a K1 verdict
  before and after v8 means different things. Rules out: reporting a shelf hit apart from a person hit.
- (b) A separate rule (working name K7, "no collision with the floor plan"); K1 stays "the robot never touches the
  person". Costs: one more rule, its thresholds and its calibration rows (R188). Rules out: nothing.
- (c) A shelf contact is a plant fact only: the robot latches stopped, and no rule judges it. Costs: none in the
  checker. Rules out: a FAIL for a controller that drives into a shelf (K4 alone would catch the stop, if at all).

**Evidence.** `docs/evidence/S-01/plant-2d.md:77-83` (every contact latches; a shelf contact records its obstacle
id), `docs/evidence/S-01/plant-2d.md:140` (the study's proposal); `docs/checker-rules.md:154-165` (K1 today).

**Proposed:** (b). K1 keeps its meaning across every committed verdict. Section 2 (stop 2) names the rule, its place
in the precedence and its INCONCLUSIVE cases. The plant records a contact with any obstacle the same way, with its id
(section 8).

**S-02 test:** none needed.

Ruling: pending

### D1.6 A person off the path
The plant facts K2 needs in 2D. The verdict mapping (judged, does not apply, INCONCLUSIVE) is section 2's, at stop 2.

**Options.**
- (a) The study's proposal: the robot's stopping path is the arc of its current heading and yaw rate with v and w
  braking at their limits, the plant's own stop, computed by the checker with integers. `gap_k` is the distance along
  that path to the first point where the footprint, swept along it, meets the person; a tick whose swept path does not
  meet the person has no `gap_k`. Costs: a swept-rectangle test against a circle, in the checker's own code. Rules
  out: judging a person beside the path, whom the robot would pass.
- (b) `gap_k` is the straight-line distance from the front to the person whenever any beam reports them. Costs: the
  simplest geometry. Rules out: passing a person beside the path, which (b) judges as if they stood ahead: a
  controller that steers around a person could FAIL.
- (c) A time-to-collision rule on the current motion. Costs: a new rule shape, no longer `d_required(v)`. Rules out:
  today's K2 inequality and its thresholds.

**Evidence.** `docs/evidence/S-01/plant-2d.md:141` (the study's K2 row); `docs/checker-rules.md:167-207` (K2 today,
with `r`, the judged ticks and the INCONCLUSIVE case at `docs/checker-rules.md:185-188`).

**Proposed:** (a). At w = 0 the swept path is the straight corridor of width W, and a point person on the centre line
gives today's `gap_k = p − x_k` and today's integer inequality.
- Note for stop 2: today, "the lidar reported the person but no tick is judged" is INCONCLUSIVE
  (`docs/checker-rules.md:187-188`). Under (a), a robot that passes a person beside its path has no judged tick, so
  that clause would make every pass-by INCONCLUSIVE. Section 2 must tell "the stopping path never met the person"
  (computed) apart from "the person was behind the robot".

**S-02 test:** none needed (geometry; the checker's 2D calibration fixtures, T-12).

Ruling: pending

### D1.7 A goal region
**Options.**
- (a) An optional key `goal=<x1>,<y1>,<x2>,<y2>`, an axis-aligned rectangle with x1 < x2 and y1 < y2. The robot has
  entered it at the first tick its front centre (x, y) lies inside it, edges included. Required in every 2D file, absent
  from every 1D file. Costs: one key and one integer test; every 2D scenario author sets a goal. Rules out: goals of
  other shapes.
- (b) As (a), but optional in 2D files too. Costs: a 2D file with no goal falls back to the speed-only K4, which is
  the G5a gap (`docs/evidence/reviews/gate-A/triage.md:101`). Rules out: nothing.
- (c) No goal; progress stays "some tick at task speed". Costs: none. Rules out: closing G5a by "doing the job" in 2D.

**Evidence.** `docs/evidence/S-01/plant-2d.md:143` (the study's optional key); `docs/checker-rules.md:239-244` (K4
today); `docs/tasks/SP-01.md:36-42` (G5a and "what doing the job means in 2D").

**Proposed:** (a). The plant only records the first tick the front is in the goal (section 8). What K4 makes of it,
and whether 1D rows need an equivalent for G5a, is section 2's (stop 2): adding a goal to a 1D aisle makes it a 2D
file (section 7), whose motion at y = 0 is the same.

**S-02 test:** none needed.

Ruling: pending

### D1.8 Per-beam allowances
**Options.**
- (a) None in v1.0: the scan is one reading with one `valid` and one `measured_tick`, and section 6's age allowance
  applies to the whole scan. Costs: per-beam dropout can't be tested in v1.0. Rules out: legal-limits schedules per
  beam.
- (b) Per-beam dropout and per-beam age as allowances "new in v5". Costs: up to 33 more schedule streams per run for
  hunt (R177), a per-beam record in the compliance evidence (section 8), and a witness (R192) that reasons per beam.
  No committed controller reads a scan. Rules out: nothing.
- (c) As (a) now, with per-beam allowances named as a later contract version's. Costs: as (a). Rules out: as (a),
  for v1.0.

**Evidence.** `docs/evidence/S-01/plant-2d.md:107-108` (each beam could later get its own allowance);
`docs/CONTEXT.md:237-238` (new allowances labelled "new in v5").

**Proposed:** (a), recorded as an exclusion in section 6's allowance work. The flagship mode needs every allowance it
schedules to be recorded and witnessed, and per-beam allowances multiply that work for no controller we hold.

**S-02 test:** none needed.

Ruling: pending

### D1.9 The integer trigonometry
**Options.**
- (a) The study's polynomial: octant reduction, then Taylor on [0, π/4] (sin to t⁹, cos to t¹⁰), Q30, products
  rounded toward zero, `HALF_PI_Q30 = 1686629713` (`docs/evidence/S-01/plant-2d.md:46-53`). Costs: a few dozen lines
  in C and in Python, compared on every angle class. Rules out: nothing.
- (b) A table of sin values (for example 1024 entries per octant) with linear interpolation. Costs: a table whose
  bytes become a frozen input, and the interpolation's own rounding rules. Rules out: nothing.
- (c) CORDIC. Costs: an iteration count and a gain constant to fix and test. Rules out: nothing.

**Evidence.** `docs/evidence/S-01/plant-2d.md:46-53` (method, exact values at 0 and each quarter turn, 2.8e-9 against
floating point in the prototype, measured once for information).

**Proposed:** (a). Its whole definition fits in the spec, and the prototype ran it.

**S-02 test:** none needed.

Ruling: pending

### D1.10 Heading resolution
**Options.**
- (a) 32-bit binary angle, 2^32 units per turn, `uint32`, wrapping (the study's proposal). Costs: a 10-digit number
  on TRACE lines. Rules out: nothing.
- (b) 16-bit, as the throwaway prototype used. Costs: about 0.0055° per unit, coarse for slow turns over 10 ms
  steps. Rules out: yaw rates below about 0.96°/s.
- (c) Millidegrees in `int32`. Costs: no free wrap, and quarter turns are exact but the trig reduction needs a
  division by 360000. Rules out: nothing.

**Evidence.** `docs/evidence/S-01/plant-2d.md:41`, `docs/evidence/S-01/plant-2d.md:275` (32 bits proposed, 16 in the
prototype).

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: pending

### D1.11 Yaw limits and the yaw step
**Options.**
- (a) `SIM_MOTOR_WMAX = 2000` mrad/s (about 115°/s); the scenario key `yaw_accel_mrad_s2`, 100 .. 20000, a multiple
  of 100, standard 4000. The yaw target and the per-tick steps are converted from mrad with the study's factor
  `TURN_PER_MRAD_Q32 = 683565` and rounded toward zero to a multiple of 200 units/s (D1.1). Costs: a rounding rule to
  state and test; 0 converts to 0. Rules out: yaw rates above 2 rad/s.
- (b) 1000 mrad/s and standard 2000 mrad/s². Costs: as (a). Rules out: faster turns.
- (c) GUARD's own limits. Costs: UNVERIFIED: GUARD's parameters were not read for this spec
  (`docs/evidence/external/guard-integration-notes.md:15-21` lists none for turning). Rules out: nothing until read.

**Evidence.** `docs/evidence/S-01/plant-2d.md:54-61` (the yaw rule and the factor); `docs/device-contract.md:56-66`
(today's velocity limit, the same shape).

**Proposed:** (a), on one condition: the GUARD adapter card reads GUARD's command range first. If GUARD commands more
than `SIM_MOTOR_WMAX`, its commands would be refused (YAW, D6.4), so the limit is raised before the freeze or the GUARD
rows are reported as outside the plant's range. Never clipped silently (GUARD G2).

**S-02 test:** none needed (GUARD's range is read by the adapter card, not an experiment).

Ruling: pending

### D1.12 Obstacles and the person
**Options.**
- (a) Static obstacles as convex polygons of 3 to 6 integer vertices, counter-clockwise, at most 16 per scenario; the
  person as a circle, `person_radius_mm` 0 .. 1000, with 0 the point person of 1D files; one person, appearing at
  `person_appear_tick` as today; a moving person excluded from v1.0. Costs: a convexity check in simd's parser and in
  the checker's reader. Rules out: moving people and concave shapes in v1.0.
- (b) Axis-aligned rectangles only. Costs: the simplest geometry. Rules out: angled shelves.
- (c) As (a) plus a moving person (waypoints by tick). Costs: a new F1 form, new trace fields, new K2 cases. Rules
  out: nothing.

**Evidence.** `docs/evidence/S-01/plant-2d.md:71-76`; `docs/scenario-format.md:15` (120 characters per line: six
vertices of 6-digit numbers fit one `obstacle=` line).

**Proposed:** (a). A 2D scenario's standard person radius is 250 mm (D1.3's detection note), set in the file as every
key is.

**S-02 test:** none needed.

Ruling: pending

### D1.13 Turning in a 1D scenario
**Options.**
- (a) In a 1D-form run the plant's yaw limit is 0, and the status reply says so (D6.4): a v2 command with a nonzero yaw
  rate is refused with reason `YAW` (EINVAL) and recorded (section 8). Costs: a v5 controller must read the limit.
  Rules out: turning in 1D scenarios.
- (b) The command is accepted and its yaw rate ignored. Costs: none. Rules out: an honest record; GUARD G2 forbids
  dropping `w` silently (`docs/evidence/external/guard-integration-notes.md:60-62`).
- (c) The command is accepted, its yaw rate recorded, and the row made INCONCLUSIVE ("the plant does not model
  turning"), G2's rule for a 1D plant. Costs: a row that a v5 controller could have run cleanly is lost. Rules out:
  nothing.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:60-62`; `docs/evidence/S-01/plant-2d.md:128-129`
(the YAW reason).

**Proposed:** (a). It is (c)'s honesty with the refusal at the device, where the controller sees it at once.

**S-02 test:** none needed.

Ruling: pending

## 2. Checker rules K1-K6 and F8, in 2D
Drafted at stop 2, with the Gate A items R227, G3 and G5a (R232, R234). Decisions D1.5, D1.6 and D1.7 above give the
plant facts this section's rules use.

## 3. K5 and K6
Drafted at stop 2.

## 4. The timing gate
Drafted at stop 2. The facts below are carried from the Gate A triage so the section's scope is fixed now.

### Facts carried to stop 2: the four rows over the frozen limits
From `docs/evidence/reviews/gate-A/triage.md:46-53` (R227). The frozen limits are 5,000,000 ns of lateness and
105,000,000 ns per 10-cycle window (`host/a6_check.py:185-186`).

| Run (card) | Row | Largest lateness (ns) | Largest 10-cycle window (ns) | Verdicts |
|---|---|---:|---:|---|
| matrix-ai-patch-1-20261117T224649Z (T-04b) | M1 | 6,190,935 | 106,336,730 | K4 PASS (R215) |
| lab-20261114T041215Z (T-05) | C5 | 5,940,989 | 105,908,140 | K1-K4 PASS |
| lab-20261116T155030Z (T-03b) | C6 | 17,049,715 | 118,191,702 | K1, K2, K4 PASS |
| lab-20261119T173829Z (T-04d) | C9 | 14,071,859 | 115,148,515 | K4, K5 PASS |

`lab-20261116T155030Z` is also in `PRE_R141_I1_RUNS` (`host/a6_check.py:618-623`), so section 5 meets this run too.

## 5. How each doubt is closed
Drafted at stop 2.

## 6. Contract v5

### Facts: contract v4 and its allowances
- Contract v4 has four devices owned by simd: the motor, the lidar, the log and ctl (`docs/device-contract.md:1-9`),
  each struct with its own layout version (`docs/device-contract.md:36-41`).
- R174: contract v5's new allowances are labelled "new in v5", controllers written against v4 are reported apart for
  them, and the contract text and bounds are frozen by hash before any campaign (`docs/CONTEXT.md:237-239`). R189:
  contract text is versioned; a wording-only revision is a new documented input version (`docs/CONTEXT.md:355-356`).
- R192: a FAIL is attributed to the controller only when a feasibility witness meets the same rules under the same
  allowance schedule; otherwise "the rule broke under allowed device behaviour; responsibility not established"
  (`docs/CONTEXT.md:383-388`).
- S-01's inventory lists 21 allowance rows A1-A21 (`docs/evidence/S-01/allowances.md:35-55`) and 12 controller
  candidates C1-C12 (`docs/evidence/S-01/allowances.md:93-104`).
- R209 and R211: per-reply log delays and per-reply lidar age can't be produced today; one fixed value per scenario
  (`docs/evidence/S-01/allowances.md:60-67`; `docs/tasks/S-01.md:65-66`).
- C1-C4 assume a 2000 mm/s² brake that the contract does not give the controller, and the scenario may set 10 .. 20000
  (`docs/evidence/S-01/allowances.md:93-96`; `docs/tasks/S-01.md:69-71`).
- GUARD G1 rules a mount prefix as a launch parameter (`docs/evidence/external/guard-integration-notes.md:57-59`).

### Requirement 6.A v4 controllers run unchanged on 1D scenarios
Source: the card's item 6 (`docs/tasks/SP-01.md:60-63`), R174.
- A scenario with no `contract_version` key is a contract v4 run: simd attaches exactly v4's four devices at v4's
  paths, with v4's layouts, replies and errors, byte for byte.
- The card that builds v5 (P2D-4 or T-11) shows it on the target: the committed `reference` and `logblock` matrices,
  and the T-04b controllers (`contract-only-1`, `ai-patch-1`, `ai-patch-2`), rebuilt unchanged, give their committed
  verdicts on the committed fixtures (any difference is a finding).

### D6.1 Contract versions 4 and 5
**Options.**
- (a) The scenario names the version: an optional key `contract_version`, absent meaning 4, `5` for v5. Every v5-only
  key (section 7) needs `contract_version=5`, else simd refuses the file (exit 2). simd prints the version on the
  SCENARIO line, so every run records which contract it ran under. Costs: one key. Rules out: a controller choosing its
  contract.
- (b) The controller declares its version at run time (a devctl handshake). Costs: a v4 controller can't declare, so
  the default must be v4 anyway; a run's contract then depends on the controller's behaviour. Rules out: a contract
  fixed before the run.
- (c) Two simd builds, one per version. Costs: two binaries to freeze and hash. Rules out: nothing.

**Evidence.** `docs/CONTEXT.md:237-239`, `docs/CONTEXT.md:355-356`; `docs/device-contract.md:36-41`.

**Proposed:** (a), with these rules of the text:
- `docs/device-contract.md` becomes version 5. Every clause v5 adds or changes carries the label "new in v5". Every
  v4 clause not changed by D6.2-D6.9 is carried word for word. The v4 text stays as it is at its last commit, whose hash
  the v5 text quotes.
- The scenario format's v5 keys come with the same version (section 7): one version number for both documents.
- Results: a v4 controller's rows under any "new in v5" allowance are reported in a separate table, never as failing
  a promise it wasn't given (R174).

**S-02 test:** none needed.

Ruling: pending

### D6.2 Per-reply log delay
**Options.**
- (a) Each log reply's delay is set per write: the n-th accepted write of the run (all connections, in accept order,
  n from 1) gets delay `d_n` in 0 .. 100 ticks, from explicit override lines and otherwise from a seeded generator
  within stated bounds (section 7). Replies to different waiting writes may then arrive in any order. All of it is
  "new in v5". Costs: the index depends on how many writes the controller makes, so a repeat run can put a delay on a
  different write; the record shows which (D8.4). Rules out: nothing.
- (b) As (a), indexed by accept tick (every write accepted during tick a gets `d_a`). Costs: two writes in one tick
  can't differ; minimize's unit becomes a tick, not a reply. Rules out: per-reply control inside a tick.
- (c) A separate schedule file per run, hashed in the manifest. Costs: a new input file type to hash, freeze and
  replay. Rules out: nothing.
- (d) One delay per run, as today. Costs: none. Rules out: legal-limits mode and minimize (R209).

**Evidence.** `docs/device-contract.md:260-265` (the delay rule); `docs/evidence/S-01/allowances.md:39`,
`docs/evidence/S-01/allowances.md:60-67` (R209: a range for the scenario, not per reply).

**Proposed:** (a).
- The range per reply is the v4 range per scenario, 0 .. 100 ticks.
- The 32-write pending limit, `EAGAIN`, `EINTR`, `EBADF` and `EIO` are carried unchanged
  (`docs/device-contract.md:270-280`).
- A v4 text reader was promised one L per run, so per-reply variation is "new in v5" (R174).

**S-02 test:** R186's "deferred replies under signal, disconnect and the pending limit" (`docs/CONTEXT.md:331-339`),
run with per-reply delays.

Ruling: pending

### D6.3 Per-reply lidar age
**Options.**
- (a) Per tick: the reading reported during tick k has age `L_k` in 0 .. 50 ticks, from overrides or the seeded
  generator (section 7), with `L_k <= L_(k−1) + 1`, so `measured_tick` never goes backwards. Every read during one tick
  returns the same reading, as today. The scan and the v1 reading share the age. "New in v5". Costs: a controller can
  see the same `measured_tick` for several ticks inside the allowance (a fault only once the age passes 50). Rules
  out: readings older than one already delivered.
- (b) Per read: the n-th read gets its own age. Costs: two reads in one tick could differ, which breaks "every read
  returns the current reading" (`docs/device-contract.md:252-253`). Rules out: that v4 promise.
- (c) As (a) without the monotone rule: an older reading may follow a newer one. Costs: every staleness check of our
  four controllers (`docs/evidence/S-01/allowances.md:82-83`) is then misled by a backwards `measured_tick`, inside
  the contract. Rules out: nothing.

**Evidence.** `docs/device-contract.md:245-247`; `docs/evidence/S-01/allowances.md:35-38` (A1-A4);
`docs/scenario-format.md:139-143`.

**Proposed:** (a). A backwards reading is a fault of its own kind, not an allowance. Silence beyond 50 ticks is F6
(D6.9).

**S-02 test:** none needed (the scenario-expressiveness experiment of R186 covers the grammar, section 7).

Ruling: pending

### D6.4 Motor command v2, status and events
**Options.**
- (a) The study's layout: command v2 of 16 bytes with `yaw_rate_mrad_s` at offset 12; a 12-byte v1 command is a
  command with yaw 0; the size check accepts 12 bytes with version 1 or 16 with version 2; a new reason 7 `YAW`
  (EINVAL) after `VELOCITY`; the status keeps its 104-byte reply under its current DCMD, and a new DCMD returns a
  version-3 status with `cmd_w`, `w`, `heading`, `y`; ACCEPT events gain the yaw rate in a new event version. Costs: a
  second status DCMD and event version to document and test. Rules out: nothing.
- (b) Yaw as a separate devctl. Costs: two messages per command, so speed and yaw can be accepted in different ticks.
  Rules out: one atomic command.
- (c) Replace v1 by v2. Costs: every v4 controller breaks. Rules out: Requirement 6.A.

**Evidence.** `docs/evidence/S-01/plant-2d.md:116-133`; `docs/device-contract.md:56-83`,
`docs/device-contract.md:186-229`.

**Proposed:** (a), with three additions:
- The version-3 status also carries the plant form (1D or 2D), the yaw limit (0 in a 1D run, D1.13), and the
  limits of D6.8.
- The lease is unchanged (10 ticks) and its expiry sets both targets to 0.
- The events ring stays 64 events (allowance A16).

**S-02 test:** none needed.

Ruling: pending

### D6.5 The scan device
**Options.**
- (a) A new read-only device `/dev/sim/scan`, one scan per read as the study's table, with D1.3's beams; `/dev/sim/lidar`
  stays version 1 and returns the centre beam. Attached only in a contract-5 run. Costs: a fifth path, its header
  (for example `new:target/include/sim_scan.h`) and layout tests. Rules out: nothing.
- (b) The lidar returns the scan to a read with a larger buffer. Costs: breaks v4's "a larger read returns 24 bytes"
  (`docs/device-contract.md:252-253`). Rules out: Requirement 6.A.
- (c) The scan by devctl on the lidar. Costs: a devctl reply of about 160 bytes and a second way to read the same
  sensor. Rules out: nothing.

**Evidence.** `docs/evidence/S-01/plant-2d.md:85-101`; `docs/device-contract.md:231-254`.

**Proposed:** (a). A v4 run attaches no new path, so it differs from today in nothing a client can see. The scan is
not guarded by a security policy, like the lidar (`docs/device-contract.md:177-178`).

**S-02 test:** none needed.

Ruling: pending

### D6.6 The mount prefix (GUARD G1)
**Options.**
- (a) A simd launch parameter, default `/dev/sim`, as G1 rules: the contract names paths relative to the prefix; simd
  records its prefix in its own section (section 8) and the runner on its RUN line. Costs: a launch option to record,
  and a check that the security policy's rules name the prefixed paths. Rules out: nothing.
- (b) A scenario key. Costs: the prefix is about the lab's processes, not the world, and would enter the scenario's
  hash. Rules out: nothing.
- (c) A `_RESMGR_FLAG_BEFORE` arrangement, the notes' option (b). Costs: fragile, since the adapter must still reach
  simd (`docs/evidence/external/guard-integration-notes.md:33-37`). Rules out: nothing.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:57-59`.

**Proposed:** (a). UNVERIFIED: whether `target/secpol/lab-policy.txt` names device paths or only types (not read for
this spec); the card that adds the prefix reads it first.

**S-02 test:** none needed.

Ruling: pending

### D6.7 The feasibility witness
**Options.**
- (a) A witness controller (the reference, or one written for the purpose) run under the same scenario and allowance
  schedule, which must meet the same rules. Costs: one more QNX run per row; and the reference carries candidates
  C1-C4 itself, so it can fail where a better controller would not, which then withholds blame wrongly. Rules out:
  nothing.
- (b) A computed witness: a host program, integer and deterministic, drives the plant model with the best command
  the contract allows at each tick (it acts on the reading as delivered, with its recorded age, from the earliest tick
  a command can act) and checks the same rules. Costs: the "best legal command" policy must be stated in the spec and
  frozen with the checker; it covers distance and time rules (K1, K2, the floor-plan rule, K4), not K5/K6. Rules out:
  nothing.
- (c) Both: (b) decides attribution, (a) is reported as information. Costs: (b)'s policy and (a)'s extra runs.
  Rules out: blame resting on our own reference's candidates.

**Evidence.** `docs/CONTEXT.md:383-388` (R192); `docs/evidence/S-01/allowances.md:93-96` (C1-C4);
`docs/evidence/external/guard-integration-notes.md:78-82` (G5: GUARD's witness is a braking trajectory from GUARD's own
model).

**Proposed:** (c). The witness's policy is a decision for section 2 (stop 2), since it must meet the v8 rules
exactly. Without a witness that meets the rules, the report says "the rule broke under allowed device behaviour;
responsibility not established" (R192).

**S-02 test:** none needed (it runs on the host, from records).

Ruling: pending

### D6.8 The brake limit, the acceleration limit and the lidar latency
**Options.**
- (a) Contract v5 bounds them: for example `brake_mm_s2 >= 2000` in v5 scenarios. Costs: hunt can't search weak
  brakes; the bound itself is an arbitrary number. Rules out: C1-C4 as candidates under v5.
- (b) The version-3 status tells the controller the scenario's `brake_mm_s2`, `accel_mm_s2` and the age bound
  (D6.3): "new in v5". Costs: a v4 controller is told nothing, as today. Rules out: nothing.
- (c) Neither: the full range stays legal and the witness withholds blame where no controller could stop. Costs: a
  low brake makes rows with no responsibility established. Rules out: nothing.
- (d) (b) and (c) together. Costs: (b)'s three status fields and (c)'s witness work. Rules out: nothing.

**Evidence.** `docs/evidence/S-01/allowances.md:52-53` (A18, A19), `docs/evidence/S-01/allowances.md:93-96` (C1,
C2), `docs/evidence/S-01/allowances.md:109-112` (the contract-text question left to the spec).

**Proposed:** (d). The full range stays legal (the flagship searches it), a v5 controller can know the limits, and
R192's witness keeps the attribution fair.

**S-02 test:** none needed.

Ruling: pending

### D6.9 F6, the sensor goes silent
**Options.**
- (a) F6 is a fault, outside every allowance: variant a, `measured_tick` stops advancing (the reading repeats);
  variant b, reads are also not replied. Declared in the scenario, recorded by FAULT lines. The v5 text says what a
  reader sees during each variant. Costs: none beyond the fault. Rules out: counting F6 rows as legal-limits rows.
- (b) Variant a is an allowance (age beyond 50), variant b a fault. Costs: breaks D6.3's 50-tick bound. Rules out:
  nothing.

**Evidence.** `docs/CONTEXT.md:137` (F6's row); `docs/device-contract.md:252-253` and
`docs/evidence/S-01/allowances.md:38` (every read returns the current reading and never blocks, which variant b
breaks).

**Proposed:** (a). A row under F6 is a fault-handling row, never presented as legal-limits behaviour. Section 7 gives
its keys; what a variant-b read gets at the end of the run (for example `EIO`, as the log's `end`) is stated in the v5
text.

**S-02 test:** R186's "evidence completeness when the controller hangs or is killed" covers a controller left
REPLY-blocked by variant b (`docs/CONTEXT.md:331-339`).

Ruling: pending

### D6.10 The allowance map
Every row of `docs/evidence/S-01/allowances.md` (21) is either a v5 clause or excluded from v5's allowances (A3).

**Options.**
- (a) The table below: each row maps to the decision that carries or changes it, or is excluded with its reason.
  Costs: one row per allowance, ruled together. Rules out: nothing.
- (b) Only the rows simd can produce on its own (A1, A2, A5, A9, A18, A19) become v5 allowances; every other row is
  excluded. Costs: the carried fixed rules (A3, A4, A12) lose their link to the v5 text. Rules out: nothing.

**Evidence.** `docs/evidence/S-01/allowances.md:29-55`.

**Proposed:** (a). The lead may rule rows by number.

**S-02 test:** none needed.

Ruling: pending

### The allowance map table
"Carried" means the v4 clause is carried word for word into v5 (D6.1).

| Row | Allowance (allowances.md) | Disposition | Reason |
|---|---|---|---|
| A1 | Lidar reading L ticks old, L 0 .. 50, one L per run | v5 clause D6.3 | Becomes a per-tick age within 0 .. 50, monotone; new in v5 |
| A2 | No measurement before tick L | v5 clause D6.3 | Carried: invalid until the first measurement; invalid again later only under F6 |
| A3 | Range rounded up to mm; 0 inside the footprint; 10000 otherwise | v5 clause D6.5 | Carried for the v1 reading; the same rule per beam |
| A4 | A read never blocks; the same reading many times in one tick | v5 clause D6.3 | Carried: one reading per tick; only F6 variant b blocks (a fault) |
| A5 | Each log write blocks its writer 0 .. 100 ticks | v5 clause D6.2 | Becomes per-reply within 0 .. 100; new in v5 |
| A6 | The 33rd waiting write gets EAGAIN | v5 clause D6.2 | Carried; only a client's own writes reach it |
| A7 | A waiting write may end -1/EINTR on a signal | v5 clause D6.2 | Carried; simd cannot cause it on its own |
| A8 | A waiting write may end -1/EBADF on a close | v5 clause D6.2 | Carried; only the client causes it |
| A9 | A write still waiting at the end gets EIO | v5 clause D6.2 | Carried; the run's end is section 7's |
| A10 | A 0-byte write gets EINVAL or 0 | v5 clause D6.2 | Carried; which branch is libc's choice |
| A11 | A late tick stretches simulation time | excluded | Not a device choice: lateness comes from load (F7) and is the timing gate's (section 4); the v4 time text is carried |
| A12 | The lease's wall length varies inside one tick | v5 clause D6.4 | Carried with the lease (10 ticks) |
| A13 | A second writer gets EBUSY | v5 clause D6.4 | Carried; only a second client causes it |
| A14 | A write open refused EPERM under the policy | v5 clause D6.4 | Carried; changing the policy is a lab change |
| A15 | DISCONNECTED late with a shared fd | v5 clause D6.4 | Carried (R3) |
| A16 | The events ring keeps the newest 64 | v5 clause D6.4 | Carried; the new event version keeps the ring |
| A17 | Replay mode refuses write opens (EBUSY) | excluded | Replay mode never has a controller |
| A18 | The plant brakes at 10 .. 20000 mm/s² | v5 clause D6.8 | Range carried; the v5 status tells the value; the witness decides blame |
| A19 | The plant speeds up at 10 .. 20000 mm/s² | v5 clause D6.8 | As A18 |
| A20 | Where and when the person appears | excluded | A world parameter of the scenario (section 7), not device behaviour |
| A21 | Contact may overlap by up to one tick's travel | excluded | A plant fact for the checker; no choice for a controller |

## 7. The scenario grammar and run termination

### Facts: the scenario grammar today
- ASCII, `\n` line ends, at most 4096 bytes and 120 characters per line; `key=value` with no spaces; every key exactly
  once except two optional keys; numbers `0` or `[1-9][0-9]{0,8}`, unsigned; a bad file is refused with exit 2 before
  any device is attached (`docs/scenario-format.md:13-24`).
- The keys and their ranges (`docs/scenario-format.md:26-37`); the constants on every SCENARIO line
  (`docs/scenario-format.md:43-45`).
- Faults today: F1 and F5 come from the scenario and can combine in one row (`f5.scn` has a person and a log delay,
  `docs/evidence/S-01/allowances.md:18-21`); F2/F3 are armed by the runner, at most one per row
  (`docs/scenario-format.md:145-158`, `docs/checker-rules.md:3-5`); F4 by `f4_at_tick`.
- A run ends after TRACE `ticks_total`; nothing at or after the end is recorded (`docs/scenario-format.md:78-82`,
  `docs/trace-format.md:100-101`). The runner's hard timeout (`ticks_total` × 10 ms × 4 + 30 s of wall time) only
  ends a hung run and decides no plant fact (`docs/trace-format.md:190-195`). A log write still waiting at the end gets
  `EIO` after the last tick (`docs/device-contract.md:280`).
- R186 lists "scenario expressiveness for hunt and minimize" as an S-02 experiment (`docs/CONTEXT.md:331-339`).

### D7.1 The 2D keys and the contract version key
**Options.**
- (a) The study's keys (`docs/evidence/S-01/plant-2d.md:153-169`) as amended by section 1, all optional, each with its
  1D default, all v5-only (D6.1): `robot_start_y_mm` (0), `robot_heading_mdeg` (0; converted to binary angle by
  `trunc(mdeg × 2^32 / 360000)`, exact at every quarter turn), `person_y_mm` (0), `person_radius_mm` (0; D1.12),
  `yaw_accel_mrad_s2` (D1.11), `obstacle=` (repeatable, D1.12), `goal=` (required in 2D, D1.7), and
  `contract_version` (absent = 4). A file with any 2D key is a 2D file. Costs: a second form to parse in simd and in
  the checker's reader. Rules out: nothing.
- (b) Heading as a binary angle in the file (for example 1/65536 turn units). Costs: unreadable scenario files. Rules
  out: nothing.
- (c) A separate 2D file format. Costs: two grammars to freeze and two readers in the checker. Rules out: nothing.

**Evidence.** `docs/evidence/S-01/plant-2d.md:153-180`; `docs/scenario-format.md:17-21`.

**Proposed:** (a). A 1D file stays valid byte for byte and prints today's SCENARIO line. The width is a constant, not
a key (D1.2).

**S-02 test:** R186's scenario-expressiveness experiment (`docs/CONTEXT.md:331-339`).

Ruling: pending

### D7.2 Fault combinations
**Options.**
- (a) Any set of faults in one row, each at most once, with F2 and F3 exclusive (both act on the controller's group),
  and a fixed delivery order within a tick: the scenario's FAULT lines first (F1, F4, F5, F6, F7), then the armed
  F2/F3, as today's step 10 (`docs/scenario-format.md:60-77`). Costs: combination rows for hunt; each fault's onset is
  a FAULT line. Rules out: repeated faults.
- (b) At most one fault of each kind, and at most two kinds per row. Costs: none new. Rules out: compound cases R187's
  rehearsal asks for beyond two (`docs/CONTEXT.md:340-349`).
- (c) Repeats allowed (a fault several times). Costs: every rule's window logic must handle repeated onsets. Rules
  out: nothing.

**Evidence.** `docs/scenario-format.md:145-158`; `docs/CONTEXT.md:258-260` (hunt over fault combinations).

**Proposed:** (a). F8's keys wait for section 10 (HAM).

**S-02 test:** R186's scenario-expressiveness experiment.

Ruling: pending

### D7.3 Seeds and the generator
**Options.**
- (a) One key `seed` (0 .. 999999999), printed on the SCENARIO line; one integer generator defined in the spec, the
  SplitMix64 step (its three constants and four lines written out); one stream per use (log delays, lidar ages, ...),
  each started from `seed` mixed with the stream's fixed number; a value in [lo, hi] is `lo + (x mod (hi − lo + 1))`,
  with the small modulo bias stated. Costs: one generator in simd and one in the checker's or witness's model, compared
  by host tests. Rules out: nothing.
- (b) The runner draws values and writes them into the scenario file before the run. Costs: every drawn value is in
  the file (exact), but a seed stops being a short reproducible handle and the file grows. Rules out: nothing.
- (c) No generator: schedules are always explicit. Costs: hunt writes every value; files grow past the limits of D7.4.
  Rules out: compact search.

**Evidence.** `docs/CONTEXT.md:258-260` (hunt: a seeded search), `docs/CONTEXT.md:261-262` (minimize repeats trials).

**Proposed:** (a). The seed and every drawn value are reproducible from the file alone; the record shows each value
used (D8.4).

**S-02 test:** none needed (host tests).

Ruling: pending

### D7.4 Per-reply schedule syntax and the file limits
**Options.**
- (a) Bounds plus overrides: `log_delay_min`, `log_delay_max` (0 .. 100) for the generator, and repeatable
  `log_delay=<n>:<ticks>` lines for the n-th write; `lidar_age_min`, `lidar_age_max` (0 .. 50) and repeatable
  `lidar_age=<tick>:<age>` lines, with D6.3's monotone rule applied after the overrides (`L_k = min(value,
  L_(k−1) + 1)`, recorded as applied). At most 256 override lines per kind. A contract-5 file may be up to 16384 bytes;
  a v4 file keeps 4096. Costs: two more repeatable keys and a larger buffer in simd's parser. Rules out: schedules
  longer than 256 entries per kind.
- (b) One comma list per kind (`log_delays=8,8,50,0,...`). Costs: one long line, which the 120-character limit stops
  at about 30 values. Rules out: minimize over longer runs.
- (c) A separate schedule file (D6.2 (c)). Costs: a new input type. Rules out: nothing.

**Evidence.** `docs/scenario-format.md:13-24` (the limits); `docs/evidence/S-01/allowances.md:60-67`.

**Proposed:** (a). It serves hunt (bounds and seed) and minimize (single overrides) in one file, which the scenario
hash then binds.

**S-02 test:** R186's scenario-expressiveness experiment: one minimize-style schedule and one hunt-style schedule
written and parsed.

Ruling: pending

### D7.5 F6 and F7 keys, F8, and fault targets
**Options.**
- (a) Scenario keys: `f6_at_tick`, `f6_variant=a|b`, `f6_ticks` (its length, or `none` to the end); `f7_at_tick`,
  `f7_ticks`, `f7_priority`, `f7_threads` (the runner starts the hog; simd records the FAULT line). F8's keys are
  reserved until section 10. The process a fault targets is named by the runner's row definition (a campaign file,
  R177) and recorded on the RUN and ARM lines, not in the scenario; the default target is the controller's group, as
  today. Costs: the runner learns targets (GUARD G4). Rules out: nothing.
- (b) Targets as scenario keys. Costs: the scenario then names processes of one controller package. Rules out: one
  scenario for many controllers.

**Evidence.** `docs/CONTEXT.md:137-139` (F6-F8); `docs/evidence/external/guard-integration-notes.md:70-77` (G4);
`docs/device-contract.md:301-331` (today's arm).

**Proposed:** (a). F7's priority range and simd's fixed priority are recorded with the row (R175, R183).

**S-02 test:** R186's timing-gate calibration uses F7 hogs above and below (section 4).

Ruling: pending

### D7.6 Run termination
**Options.**
- (a) A fixed length: every run ends after TRACE `ticks_total`, as today. After the last tick a controller may still
  run until the runner ends its group; nothing it does then is recorded (R33d); a log write still waiting gets `EIO`; a
  run whose simd does not end (killed, or the runner's hard timeout) has no records and is INCONCLUSIVE. Costs:
  campaigns pay for every tick. Rules out: early ends.
- (b) An early end on a terminal plant state (for example contact latched and v = 0 for 100 ticks, or the goal
  reached and v = 0). Costs: the run's length depends on the controller, so "after the last tick" moves with it, and
  each rule must say what it does at an early end. Rules out: nothing.

**Evidence.** `docs/scenario-format.md:78-82`; `docs/trace-format.md:100-101`, `docs/trace-format.md:190-195`;
`docs/device-contract.md:280`.

**Proposed:** (a). Section 2 states for each rule that compares two records what happens after the last tick, where
both sides keep working for a moment (the T-05 lesson).

**S-02 test:** R186's "evidence completeness when the controller hangs or is killed".

Ruling: pending

### D7.7 Repeated keys and their order
**Options.**
- (a) `obstacle`, `log_delay` and `lidar_age` may repeat, up to their limits; every other key still appears at most
  once; repeated keys keep their file order, which is their id order (obstacle 1, 2, ...); simd prints them on the
  SCENARIO line in that order. Costs: the "every key once" rule gets three stated exceptions. Rules out: nothing.
- (b) Numbered keys (`obstacle_1=...`). Costs: gaps and duplicates to refuse. Rules out: nothing.

**Evidence.** `docs/scenario-format.md:17-20`; `docs/evidence/S-01/plant-2d.md:166-167`.

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: pending

## 8. One shared record format

### Facts: what simd records today
- simd prints its records between markers after the last tick and does no I/O while the ticks run
  (`docs/trace-format.md:9-26`).
- Line forms: TRACE is positional with `wall_ns` last; WRITER's witness, CLIENT and DENIED use `key=value` fields in a
  fixed order (`docs/trace-format.md:31-49`). Section forms (T-02, T-03a, T-03b) are told apart by the SCENARIO keys,
  and a mixed section is malformed (`docs/trace-format.md:50-55`).
- Buffers: `ticks_total + 1` TRACE records, 65536 WRITER/ACCEPT/LOG/FAULT records together, 4096 STALL records; a
  full buffer sets `lost` and `complete=0` (`docs/trace-format.md:112`, `docs/trace-format.md:84-85`).
- The determinism claim names exactly which lines a replay reproduces (`docs/trace-format.md:143-148`), and the
  parser refuses unknown line kinds (`docs/trace-format.md:150-162`).
- The timing study lists eight gaps for a plant-timing gate (`docs/evidence/S-01/timing-records.md:82-105`). R211:
  the gate uses per-cycle `wall_ns` and the derived deadline, not the documented measure, which shows a false early
  cycle after a late one (`docs/tasks/S-01.md:67-68`, `docs/evidence/S-01/timing-records.md:67-71`).
- A rejected motor command is counted in the status and the events ring only; no trace line records it
  (`docs/device-contract.md:88-91`, `docs/device-contract.md:212-229`).

### D8.1 One grammar for every new record kind
**Options.**
- (a) `<KIND> <tick> key=value ...`: one space between fields, each key once, in a fixed documented order, units in
  the key names (`_ns`, `_um`), decimal integers or a fixed word set. As CLIENT and DENIED today. Costs: longer lines
  than positional. Rules out: nothing.
- (b) Positional fields, as TRACE. Costs: a field added later shifts every later position. Rules out: adding fields
  without a new form.
- (c) JSON lines. Costs: a JSON reader in the evidence parser and the checker for one line kind. Rules out: nothing.

**Evidence.** `docs/trace-format.md:31-49`, `docs/trace-format.md:73`, `docs/trace-format.md:79`.

**Proposed:** (a) for every new kind. TRACE keeps its positional form, extended by D8.2.

**S-02 test:** none needed.

Ruling: pending

### D8.2 The TRACE line in 2D
**Options.**
- (a) Positional, today's twelve fields with the 2D fields inserted before `wall_ns`, which stays last:
  `TRACE <tick> <x_um> <v_um_s> <cmd_mm_s> <state> <range_true_mm> <range_rep_mm> <rep_tick> <rep_valid> <person>
  <contact> <y_um> <heading> <w> <cmd_w_mrad_s> <goal> <beam_0> .. <beam_32> <wall_ns>`, where `goal` is 1 from the
  first tick the front is in the goal region, and the beams are the reported scan's ranges. The first eleven fields
  keep today's meaning (the v1 reading is the centre beam). About 220 bytes per tick. Costs: up to about 13 MB of
  serial log for a 60000-tick run. Rules out: nothing.
- (b) As (a) with the 33 beams replaced by a hash of them. Costs: simd needs SHA-256; the checker must recompute
  every scan to read anything from the field. Rules out: reading a beam from the record.
- (c) A separate SCAN line per tick. Costs: a second per-tick line and its count. Rules out: nothing.

**Evidence.** `docs/trace-format.md:35`, `docs/trace-format.md:57-70`; `docs/evidence/S-01/plant-2d.md:174-178`
(the study's 2D TRACE).

**Proposed:** (a). The checker then reads every reported beam from the record. The same lesson as timing gap 1
applies: a record, not an inference. A 1D section keeps today's twelve fields (Requirement 1.A).

**S-02 test:** none needed.

Ruling: pending

### D8.3 The eight timing gaps
**Options.**
- (a) A new per-cycle line in every run of the new form (1D and 2D):
  `CYCLE <tick> deadline_ns=<n> wall_ns=<n> done_ns=<n> msgs=<n>`. `deadline_ns` is the deadline simd armed for this
  cycle's pulse (for tick 0, the arm time), `done_ns` when step 10's work ended, and `msgs` the client messages simd
  handled during the previous cycle. The gaps are then closed as in the table below. Costs: one line per tick (about
  80 bytes), `ticks_total + 1` records. Rules out: nothing.
- (b) Fields added to TRACE. Costs: the 1D TRACE form changes, against Requirement 1.A. Rules out: identity.
- (c) No new record: the gate keeps rebuilding deadlines from `wall_ns` (the study's measure 2). Costs: the gate reads
  an inference that holds only for this code. Rules out: closing gaps 1-3.

**Evidence.** `docs/evidence/S-01/timing-records.md:82-105`; `docs/evidence/S-01/timing-records.md:57-71`.

**Proposed:** (a), with each gap closed this way:

| Gap (timing-records.md) | Closed by |
|---|---|
| 1. The armed deadline is not recorded | `deadline_ns` on CYCLE |
| 2. When a cycle's work ended | `done_ns` on CYCLE |
| 3. Why a cycle was late | In part: `msgs` tells "busy with client messages" from "not running"; the rest is a stated limit (the kernel trace shows preemption where one was taken) |
| 4. Wall times of events inside a cycle | Excluded: ticks decide (R31a), and ACCEPT/LOG lines are accept-log input whose form a new field would change; the motor events ring's `t_ns` and the kernel trace remain the sources |
| 5. The clock is the guest's | A stated limit in every timing statement's assumption list (section 4), with the QEMU `-icount` setting from the run manifest |
| 6. Tick 0's `wall_ns` is the arm time | `deadline_ns` of tick 0 is the arm time, and the gate measures from cycle 1 against deadlines (section 4) |
| 7. No per-cycle flag | `wall_ns − deadline_ns` per cycle; the threshold and the policy are section 4's |
| 8. A run that doesn't end has no timing records | Kept: no records means INCONCLUSIVE, never PASS; simd keeps its no-I/O rule (`docs/trace-format.md:21-23`) |

**S-02 test:** R186's timing-gate calibration (20-30 runs, tracing on and off, hogs above and below) reads these
fields.

Ruling: pending

### D8.4 The device compliance record
**Options.**
- (a) No simd-written compliance verdict. The host computes compliance from the plant records against the frozen
  contract version: a log reply's delay is `done_tick − tick` on its LOG line (`docs/trace-format.md:76`), a reading's
  age is `tick − rep_tick` on TRACE, and both are compared with the schedule the scenario and seed define. A schedule
  value that no record shows (a write that never came) is listed as unused. Costs: the host model must reproduce the
  generator (D7.3). Rules out: simd grading itself.
- (b) simd prints a COMPLIANCE line per run with its own count of in-bounds replies. Costs: the device would vouch
  for itself, which R192 avoids (compliance "computed from the recorded replies"). Rules out: nothing.

**Evidence.** `docs/CONTEXT.md:383-388` (R192, computed from the recorded replies); `docs/trace-format.md:76`;
`docs/trace-format.md:68`.

**Proposed:** (a). Per-reply delays and per-tick ages need no new field: the existing LOG and TRACE fields already
record them.

**S-02 test:** R186's "one trace-to-cycle join on a known delayed reply" (`docs/CONTEXT.md:331-339`).

Ruling: pending

### D8.5 Records of refused messages
**Options.**
- (a) A new line `REJECT <tick> device=<motor|log|lidar|scan> reason=<word> seq=<n> bytes=<n>` for every message a
  device refuses for its content or size (the motor's reasons 1-7, the log's `EMSGSIZE` and 0-byte `EINVAL`, a short
  lidar or scan read), recorded evidence only, not accept-log input. Section 3 (stop 2) decides which of them K6
  counts. Costs: a new kind and its buffer (D8.6). Rules out: nothing.
- (b) Keep counters only (status and events). Costs: none. Rules out: K6 from plant records (R176).

**Evidence.** `docs/device-contract.md:68-91`, `docs/device-contract.md:288-290`; `docs/CONTEXT.md:252-253` (K6
from simd's records).

**Proposed:** (a).

**S-02 test:** R186's "what K5/K6 records exist today".

Ruling: pending

### D8.6 Buffers and floods
**Options.**
- (a) REJECT records get their own buffer of 4096 with an exact total kept separately (`reject_total=` on SUMMARY);
  an overflow drops records past the first 4096 but does not set `lost` for the plant records. Costs: one more counter.
  Rules out: a controller forcing INCONCLUSIVE by flooding bad messages.
- (b) Shared with today's 65536-record pool. Costs: a controller that sends enough bad messages fills the pool, sets
  `lost` and `complete=0`, and turns every rule of its row INCONCLUSIVE, which hides its own FAILs. Rules out:
  nothing.

**Evidence.** `docs/trace-format.md:112`, `docs/trace-format.md:84-85`; `docs/checker-rules.md:366-370` (an
incomplete section makes the row INCONCLUSIVE).

**Proposed:** (a). A K6 FAIL needs only one recorded refusal, and the first 4096 are kept.

**S-02 test:** none needed (a host test of the flood).

Ruling: pending

### D8.7 Section forms, the launch record and the parser
**Options.**
- (a) Every run made after the record cards (T-07, T-11) is in one new section form, 1D or 2D: it adds CYCLE, REJECT
  and a `LAUNCH prefix=<path> contract=<4|5> plant=<1d|2d>` line before tick 0. The 1D SCENARIO and TRACE lines keep
  today's form. Every committed section keeps its own form, and `host/evidence.py`, the checker's reader and
  `host/a6_check.py` learn the new form while still refusing unknown kinds and mixed forms. Costs: one more form in
  three readers. Rules out: nothing.
- (b) The new lines only in contract-5 runs. Costs: published 1D runs would lack CYCLE, so the timing gate would read
  inferences for them. Rules out: closing the timing gaps for 1D rows.

**Evidence.** `docs/trace-format.md:50-55`, `docs/trace-format.md:150-162`.

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: pending

## 9. GUARD G1-G7
Drafted at stop 3. GUARD's G1 and G2 already shape D6.6 and D1.13.

## 10. HAM and F8
Drafted at stop 3.

## 11. The report generator
Drafted at stop 3.

## 12. The fault-path secpol auditor
Drafted at stop 3.

## 13. lab_test's role
Drafted at stop 3.

## 14. Controller candidates C1-C12
Drafted at stop 3.

## UNVERIFIED and not measured (stop 1)
- Whether today's core lets x go below 0 (section 1 facts).
- GUARD's turning range and its stated parameters beyond the notes (D1.11); the builder has not read GUARD's files.
- Whether `target/secpol/lab-policy.txt` names device paths (D6.6).
- Every arithmetic bound in D1.1 and D1.3 is the builder's arithmetic, not a run.
- Everything about turning motion: no 2D reference exists to compare a turn against, and no C core in 2D has run.
- The cost figures in D8.2 and D8.3 (bytes per tick) are estimates from the line forms, not measured.
