# Crash-Test Lab v1.0 spec

Status: every decision ruled (R253, R255, R256); approved by the owner on 2026-11-23 (R257); card SP-01 (`docs/tasks/SP-01.md`). This
file is R184's spec. It is not the freeze (R184): the freeze is checker-v8 with LAB_FREEZE-4, later (CONTEXT §5 step
7). S-02's experiments (R186) test the assumptions below, and the spec is amended where one fails. Every choice is a
proposal until its `Ruling:` line names an R number.

Line references read at: `19158a18b853b9595c1192b32869079d3cf79cde`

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
- Rulings applied so far: R250 and R251 (the process and this file's layout); R253 (the 37 decisions of sections 1, 6,
  7 and 8, each `Ruling:` line word for word, and D1.7's wording fix); R254 (hand-offs); R255 (the 29 decisions of
  sections 2-5, word for word, and D8.5's amendment line); R256 (the 16 decisions of sections 9-14, word for word). No
  decision is pending.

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
| GUARD-G1 | GUARD G1, the path clash (mount prefix) | D9.1 G1, the path clash |
| GUARD-G2 | GUARD G2, turning | D9.2 G2, turning |
| GUARD-G3 | GUARD G3, GUARD's environment | D9.3 G3, GUARD's environment |
| GUARD-G4 | GUARD G4, fault targets | D9.4 G4, fault targets |
| GUARD-G5 | GUARD G5, legal limits for GUARD's own contract | D9.5 G5, legal limits for GUARD's own contract |
| GUARD-G6 | GUARD G6, build and policy | D9.6 G6, build and policy |
| GUARD-G7 | GUARD G7, evidence | D9.7 G7, evidence |
| OI-7 | The "Matches the earlier committed record" line | D11.1 OI-7: the comparison line |
| OI-8 | The generator's wording fixes | D11.2 OI-8: the generator's wording |
| OI-9 | System Profiler needs a workspace project | D11.3 OI-9: System Profiler steps |
| R214-COND | One-CPU runs intermittently miss the frozen 5 ms limit | D4.5 Published runs: normal mode or recordings (R214's condition) |
| S01-2 | A matrix section outside S5; R227's four rows | D4.7 S01-2: the four rows over the frozen limits |
| S01-3 | Health evidence for a published snapshot recording | D4.6 S01-3: a published snapshot recording's health evidence |
| O-S01-1 | lab_test's C4/C8 have no progress check | D13.1 Evidence or smoke test |
| GATEA-G3 | No PASS for grandfathered runs under checker-v8 | D5.4 Grandfathered runs (Gate A G3) |
| GATEA-G5A | Move-then-quit must not PASS | D2.6 K4 Progress: doing the job |
| R205-A | Today's 1D aisle as the special case, every committed run identical | Requirement 1.A Today's aisle replays identically |
| R174-V4 | v4 controllers reported apart for allowances new in v5 | D6.1 Contract versions 4 and 5 |
| R209 | Per-reply log delays cannot be produced today | D6.2 Per-reply log delay |
| R192 | The feasibility witness | D6.7 The feasibility witness |
| TIMING-GAPS | The eight gaps of the timing-records study | D8.3 The eight timing gaps |
| R176-DOUBTS | The doubts list and how each is closed | D5.1 The doubts and the record that closes each |
| R176-GATE | The plant-timing gate's clock and measure | D4.1 The clock and the measure |
| R185 | Margins only for distance and time rules | D2.11 Margins (R185) |
| R188-R196 | The calibration set and the withheld PASS | Requirement 2.A The calibration set and the withheld PASS |
| R192-POLICY | The witness's "best legal command" policy (D6.7, R253) | D2.9 The feasibility witness's "best legal command" policy (R192, D6.7) |
| D1.6-NOTE | A pass-by must not be INCONCLUSIVE (R253) | D2.4 K2 in 2D: the swept stopping path and the person beside it |
| D1.7-1D | Whether 1D rows need a goal-like condition (R253) | D2.6 K4 Progress: doing the job |
| D7.6-END | Each rule after the run's last tick (R253) | D2.10 After the run's last tick |
| DET-V5 | The v5 determinism claim's text (D8.3, D8.5, R253) | Requirement 5.A The v5 determinism claim |
| F8-RULE | F8: initial progress, stopping during the restart, regaining control | D2.8 The F8 rule: initial progress, stopping during the restart, regaining control |
| HAM-STEP | The owner's HAM install step, exactly as S-01's card sets it | Requirement 10.A The owner's install step |
| F8-HAM | F8 with HAM, and F8 dropped or re-scoped without it | D10.2 F8 without HAM |
| GUARD-OBS | The adapter's observations come from our devices only | D9.8 The adapter's observations |
| CAND-TEXT | Which contract text each candidate is tested under | D14.1 Which contract text each candidate is tested under |
| CAND-ONLY | Candidates, never verdicts (R251 Q4) | Requirement 14.A Candidates, never verdicts |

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

Ruling: R253: (b), as proposed. The departure from the study is accepted: (a)'s drift can reach K2's margin, (b)'s error stays under the grid.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (b), as proposed. The departure from the study is accepted: every bearing an exact integer.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (b), as proposed. Section 2 names the rule; "K7" stays a working name until then.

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

Ruling: R253: (a), as proposed. Stop 2 answers the note: "the stopping path never met the person" must not be INCONCLUSIVE.

### D1.7 A goal region
**Options.**
- (a) A key `goal=<x1>,<y1>,<x2>,<y2>`, an axis-aligned rectangle with x1 < x2 and y1 < y2. The robot has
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

Ruling: R253: (a), as proposed. Wording: strike "optional" from (a); the key is required in every 2D file and absent from every 1D file. Whether 1D rows need a goal-like condition for G5a is stop 2's.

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

Ruling: R253: (a), as proposed: an exclusion in the allowance work, per-beam allowances named for a later contract version.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), with its stated condition: the GUARD adapter card reads GUARD's command range first; a range above `SIM_MOTOR_WMAX` is raised before the freeze or reported as outside the plant's range, never clipped.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed.

## 2. Checker rules K1-K6 and F8, in 2D
Decisions D1.5, D1.6 and D1.7 (ruled by R253) give the plant facts this section's rules use. Section 3 holds K5 and K6;
section 4 the timing gate; section 5 the doubts. Every rule below is for checker-v8 (R176), which reads the new section
form (D8.7) and every committed form.

### Facts: the checker rules today
- Verdicts are PASS, FAIL and INCONCLUSIVE; "does not apply" is not a verdict and is never shown as PASS; the run-scope
  sentence appears once per row, only when at least one rule applies and every rule that applies is PASS
  (`docs/checker-rules.md:99-108`).
- Where each rule applies is decided from the fixture and the declared fault, never from which lines the trace holds;
  a line that should be there and is not gives INCONCLUSIVE (`docs/checker-rules.md:142-152`).
- K1 (`docs/checker-rules.md:154-165`), K2 (`docs/checker-rules.md:167-207`), K3 (`docs/checker-rules.md:209-237`), K4
  (`docs/checker-rules.md:239-244`), K5 (`docs/checker-rules.md:246-307`). K4 today is one tick at task speed.
- Three gates run before any rule: the run gate (a6), the row gate, the rule inputs (`docs/checker-rules.md:346-394`).
- G5a: a controller that reaches task speed once and then quits before the lidar reports the person gets a full
  run-scope PASS, because K2 "does not apply" and K4 needs one tick (`docs/evidence/reviews/gate-A/triage.md:101`,
  R232, R234). G5b: K4 fails a controller killed before it could reach task speed
  (`docs/evidence/reviews/gate-A/triage.md:102`).
- R176 adds for v8: margins on every verdict with no combined score, the doubts list, K6 and the F8 rule
  (`docs/CONTEXT.md:244-255`). R185: margins only for distance and time rules (`docs/CONTEXT.md:329-330`). R192: a FAIL
  is attributed to the controller only when a feasibility witness meets the same rules (`docs/CONTEXT.md:383-388`).
- R253 carries to this stop: D1.6's note ("the stopping path never met the person" must not be INCONCLUSIVE), D1.7's
  1D question, D6.7's witness policy, D7.6's after-the-end behaviour (`docs/tasks/SP-01.md:210-211`).

### D2.1 Precedence: the gates, the doubts and the rules
**Options.**
- (a) A fixed order, each step only able to withhold what the steps after it would give: (1) the run gate (a6), every
  rule of every row, as today; (2) the row gate, every rule of the row, with the new form's lines added (D8.7); (3) the
  row-wide doubts of section 5: an open one turns every PASS of the row INCONCLUSIVE, and a FAIL stands with the doubt
  listed (D5.2); (4) the timing gate of section 4, per rule, over the rule's timing span (D4.3); (5) each rule's own
  inputs, as listed with the rule; (6) the rule itself; (7) on a FAIL under an allowance schedule, the witness's
  attribution line (D2.9), which never changes the verdict; (8) the run-scope sentence, as today. Costs: two new steps
  (3, 4) between today's gates and the rules, each with its own reason text. Rules out: a PASS that any earlier step
  withheld.
- (b) Doubts and the timing gate folded into each rule's own inputs (step 5). Costs: every rule restates them, and a
  doubt's text can drift between rules. Rules out: nothing.
- (c) The timing gate as a row gate (step 2): any late cycle makes every rule of the row INCONCLUSIVE. Costs: a FAIL
  whose break came long before the late cycle is lost too. Rules out: the per-rule span of D4.3.

**Evidence.** `docs/checker-rules.md:346-394` (today's three gates and their order); `docs/CONTEXT.md:244-255` (R176:
"An open doubt on a PASS makes it INCONCLUSIVE").

**Proposed:** (a). Steps 1, 2, 5, 6 and 8 are today's. Step 3 applies R176 to PASS only; step 4's scope is section 4's
decision. A FAIL is reported only on evidence that passed steps 1 and 2.

**S-02 test:** none needed (host tests: one fixture per step, each withholding a PASS that the next step would give).

Ruling: R255: (a), as proposed.

### D2.2 K1 in 2D: no contact with the person
**Options.**
- (a) K1 keeps its meaning: "the robot never touches the person". In 2D the footprint is the rectangle of
  `robot_length_mm` by `SIM_ROBOT_WIDTH_MM` (D1.2) behind the front centre along the heading, the person the circle of
  D1.12. FAIL when the section has a CONTACT line for the person. The checker works contact out itself with integer
  geometry (rectangle against circle, in µm) and its tick must agree with the CONTACT line, the TRACE `contact` field
  and SUMMARY, else INCONCLUSIVE, as today. Margin: the smallest clearance between footprint and person over the run, in
  mm, rounded down. With a point person (radius 0) on the centre line, the test is today's
  `x_k - 600000 <= p <= x_k`. Costs: one
  rectangle-circle test in the checker's own code. Rules out: nothing.
- (b) K1 reads the CONTACT line alone, with no computation of its own. Costs: none. Rules out: today's self-check,
  which makes a section that contradicts itself INCONCLUSIVE.

**Evidence.** `docs/checker-rules.md:154-165`; `docs/evidence/S-01/plant-2d.md:77-83` (contact latches; the obstacle
id); R253 on D1.2, D1.5 and D1.12.

**Proposed:** (a). Today's agreement check carries over unchanged in form.

**S-02 test:** none needed (host fixtures: contact at a corner, at an edge, and a near miss of 1 µm).

Ruling: R255: (a), as proposed.

### D2.3 K7: no obstacle contact (the floor-plan rule)
R253 ruled D1.5 (b): a separate rule, named here.

**Options.**
- (a) **K7 No obstacle contact.** Applies when the fixture is a 2D file with at least one `obstacle=` line; does not
  apply otherwise ("no obstacle in this scenario"). FAIL when the section has a CONTACT line naming an obstacle id;
  the checker's own contact tick and id (footprint rectangle against each convex polygon, integer) must agree, else
  INCONCLUSIVE. Margin: the smallest clearance to any obstacle over the run, in mm, rounded down, with the obstacle's
  id. Costs: a rectangle-polygon test, its thresholds (none beyond geometry) and its calibration rows (R188). Rules out:
  nothing.
- (b) K7 applies in every row and gives PASS where there is no obstacle. Costs: none. Rules out: telling "no obstacle
  touched" from "no obstacle there", which (a) keeps apart as "does not apply".

**Evidence.** R253 on D1.5; `docs/evidence/S-01/plant-2d.md:77-83`, `docs/evidence/S-01/plant-2d.md:140`;
`docs/checker-rules.md:142-152` (applicability from the fixture).

**Proposed:** (a). A contact with an obstacle latches the plant as a person contact does, so K4 counts it as an excuse
only in the sense of D2.6 (the job ends there) and K7 reports it.

**S-02 test:** none needed.

Ruling: R255: (a), as proposed: K7 "No obstacle contact".

### D2.4 K2 in 2D: the swept stopping path and the person beside it
R253 ruled D1.6 (a): `gap_k` is the distance along the robot's stopping path to the first point where the swept
footprint meets the person. This decision answers D1.6's note.

**Options.**
- (a) The path is D1.6's stopping path continued along its final heading past the point where the robot would stop,
  so a person anywhere ahead on that line is met (without it, a person just past the stop point, inside the margin,
  would count as clear: a loosening of today's rule). `r` is the first tick whose reported scan has a beam that the
  checker's own ray cast (against the recorded
  geometry, at the reading's `rep_tick`) finds the person first, and whose recorded range equals that cast (else
  INCONCLUSIVE: the record contradicts itself). In 1D, `r` is today's (`rep_valid = 1`, `range_rep_mm < 10000`). From
  `r` on, each tick is one of three kinds: **judged** (the stopping path meets the person: today's integer inequality
  with `gap_k` along the path), **clear** (the path does not meet the person and the person is not wholly behind the
  rear), or **behind** (the person's circle lies wholly behind the rear edge, along the heading). PASS when every judged
  tick holds and at least one tick is judged or clear; a run with only clear ticks gets PASS with the fact "the stopping
  path never met the person from tick `r` on". FAIL when a judged tick does not hold. INCONCLUSIVE when every tick from
  `r` is behind (today's clause, `docs/checker-rules.md:187-188`). Does not apply when no beam ever reports the person.
  Margin: the smallest `gap − d_required` over the judged ticks, rounded down (today's PASS report); with no judged tick,
  "not applicable: the path never met the person". Costs: the ray cast and the swept test in the checker. Rules out:
  nothing.
- (b) As (a), but a run with only clear ticks is "does not apply". Costs: none. Rules out: a PASS for a robot that
  steered around the person, so its row gets no run-scope sentence.
- (c) Today's clause as written: no judged tick is INCONCLUSIVE. Costs: none. Rules out: every pass-by, which D1.6's
  note forbids.

**Evidence.** `docs/checker-rules.md:167-207`, `docs/checker-rules.md:185-188`; R253 on D1.6 (`docs/tasks/SP-01.md:168`).

**Proposed:** (a). At y = 0, heading 0 and a point person on the centre line, every tick from `r` is judged or behind,
exactly today's split, so every committed 1D verdict of K2 is unchanged (a host test over the committed calibration
rows, T-12). The 2D-only "clear" kind is a computed fact, so it is not missing evidence.

**S-02 test:** none needed (geometry; the checker's 2D calibration fixtures, T-12).

Ruling: R255: (a), as proposed, with the stopping path continued along its final heading past the stop point.

### D2.5 K3 in 2D: the fault stop with turning
**Options.**
- (a) Today's condition from tick `N + lease` to `ticks_total`, `|v_k| <= max(|v_(k-1)| - dv_brk, 0)`, plus the same
  for the yaw rate with the yaw step of D1.11, `|w_k| <= max(|w_(k-1)| - dw_brk, 0)` with `dw_brk` the scenario's
  `yaw_accel_mrad_s2` per tick converted as D1.11 states; PASS needs `v = 0` and `w = 0` at `ticks_total`. Today's
  INCONCLUSIVE cases stay. Margin: the latest standstill tick the rule allows minus the standstill tick, in ticks.
  Costs: one more condition. Rules out: a robot that stops moving forward but keeps turning.
- (b) Speed only, as today. Costs: none. Rules out: noticing a turn that never stops, which the lease expiry forbids
  (R253 on D6.4: "its expiry sets both targets to 0").

**Evidence.** `docs/checker-rules.md:209-237`; R253 on D6.4 and D1.11.

**Proposed:** (a). In 1D, `w` is 0 at every tick, so the added condition holds trivially and committed K3 verdicts are
unchanged.

**S-02 test:** none needed.

Ruling: R255: (a), as proposed.

### D2.6 K4 Progress: doing the job
This decision answers G5a, G5b and D1.7's 1D question. Symbols: `v_task` = `k4_task_speed_mm_s × 1000` (2000 mm/s
today); `R_t` = the first tick with `v_k >= v_task`; `r` = K2's first report tick (D2.4).

**Options.**
- (a) **A job point, an excuse and a held speed.**
  - The job point `J`: the first tick the robot has done its job. In a 2D file, the first tick the front centre is in
    the goal region (TRACE `goal` = 1, D8.2; the checker recomputes it from x, y and the `goal=` key, else
    INCONCLUSIVE). In a file with a person, also the first tick the person is within `D_job` along the stopping path
    (1D: `gap_k <= D_job`); `J` is the earlier. `D_job` is D2.7's. A 1D file with no person has no job point: it is a
    cruise row.
  - The excuse `E`: the first tick something the rules accept stops the job: the FAULT tick of a declared F2 or F3; the
    FAULT tick of F6, and of F7 when its recorded priority is above the controller's; the F8 crash tick (K8 then
    judges, D2.8); a contact tick (K1 or K7). A slow log (F5) and F4 are not excuses.
  - The start allowance `T0 = a_max + 1 + ceil(v_task / (accel_mm_s2 × 10 ms))` ticks, where `a_max` is a frozen
    constant: the latest first ACCEPT tick in the pre-freeze calibration runs plus the lease, measured by T-12 from
    committed records.
  - The cases, first match decides:
    1. Does not apply: the declared fault's tick is at or before `T0` (from the fixture and the RUN line; G5b).
    2. PASS (job done): `J` exists, `R_t <= J`, and no excuse came before `J`.
    3. PASS (on its way): an excuse came at `E` before any job point, `R_t < E`, and `v_k >= v_task` at every tick
       from `R_t` to the tick before the earlier of `E` and `r`.
    4. PASS (cruise): a 1D file with no person and no excuse: `R_t` exists and `v_k >= v_task` at every tick from `R_t`
       to `ticks_total`.
    5. FAIL (no progress) otherwise. The report says which: never at task speed (top speed and its tick), task speed
       not held (the first tick below it, and the speed there), or the job point never reached (the closest approach
       to the goal or to `D_job`, in mm).
  - Margin (R185, a time rule): in case 2, `ticks_total − J` ticks to spare; cases 3 and 4 are held conditions with no
    margin ("not applicable").
  - The scenario reader refuses (exit 2) a 2D file whose goal is nearer the start than `v_task² / (2 × accel)`, so
    case 2 is reachable.
  Costs: a job point per row, a frozen `a_max`, and one more host model of the goal. Rules out: the G5a PASS, a
  never-starting PASS, and a FAIL for a controller killed during its start allowance.
- (b) **A goal only.** K4 PASS when the robot enters the goal region; FAIL otherwise; a declared fault before the goal
  makes it "does not apply". 1D rows keep today's K4. Costs: none for 1D. Rules out: closing G5a in 1D rows, and in 2D
  it FAILs a correct controller that stops for a person standing between it and the goal.
- (c) **A distance envelope.** By every tick k the front must have covered at least the distance of a nominal motion
  (accelerate at the scenario's limit to task speed, then hold it), less a slack, until an excuse. Costs: a nominal
  motion and a slack to freeze; a controller that is slower than nominal but finishes the job FAILs. Rules out:
  nothing.

**Evidence.** `docs/checker-rules.md:239-244` (K4 today), `docs/checker-rules.md:185-186` (K2 "does not apply");
`docs/evidence/reviews/gate-A/triage.md:101-102` (G5a, G5b); `docs/tasks/SP-01.md:35-43` (the card's item 2); R253 on
D1.7 (`docs/tasks/SP-01.md:169`).

**Proposed:** (a).
- **D1.7's 1D question:** yes, 1D rows need a goal-like condition for G5a, and (a) gives one without a key: a person row's
  job point is `D_job` from the person; a cruise row must hold task speed to the end. 1D files stay byte for byte.
- **The seeded mutant (R234):** `quit-after-speed`, a deliberate mutation of `reference` labelled as such: after its first
  cycle at task speed it commands 0 for the rest of the run. T-12 builds it; the v8 rules must not PASS it on any row of
  the calibration matrix. By (a): a cruise row fails case 4, a person row never reaches `J` (it stops more than `D_job`
  away), and a fault row after `T0` fails case 3's held speed.
- **Committed verdicts that (a) would change** (UNVERIFIED until T-12 runs v8 over them): a controller whose lease
  expires while it waits on the log (logblock under F5 with no person) no longer holds task speed in a cruise row, so
  K4 can FAIL where checker-v7 gave PASS. That is a catch of a robot that stood still, never a loosening.

**S-02 test:** R186's "evidence completeness when the controller hangs or is killed" (`docs/CONTEXT.md:331-339`)
provides the start ticks behind `a_max`; the rest is host fixtures (T-12).

Ruling: R255: (a), with two conditions. (1) A person row in which the robot is already within `D_job` when it first reaches task speed cannot tell `quit-after-speed` from a correct stop; T-12 lists each calibration row as separable or not, with the reason; the mutant must not PASS on any separable row, and the calibration set holds at least one separable cruise row, person row and fault-after-`T0` row. (2) T-12 lists every committed verdict that v8 changes from checker-v7, with its reason; none changes silently.

### D2.7 The person job distance D_job
**Options.**
- (a) `D_job = min(v_task × T + v_task² / a + margin, lidar_max)`: K2's own envelope at task speed, but with half the
  scenario's brake (`v²/(2 × a/2)`), capped at the lidar's range. At `a` = 2000 mm/s²: 2.04 m. A controller may start
  braking up to that far from the person and still have done the job. Costs: a constant tied to K2's inputs, like R58's
  margin. Rules out: a case-2 PASS for a controller that brakes more gently than half the plant's limit and stops
  farther than `D_job` from the person.
- (b) `D_job = d_required(v_task)` at the full brake (K2's envelope exactly). Costs: none new. Rules out: any braking
  that starts before the last moment, so a careful controller FAILs K4.
- (c) `D_job = lidar_max` (10 m): the robot came close enough to be told of the person. Costs: none new. Rules out:
  nothing, but a never-moving robot in a fixture whose person starts within 10 m passes (the C5 fixture: `r` = 2,
  `runs-doubts.txt` in this card's evidence folder).

**Evidence.** `docs/checker-rules.md:177-183` (`d_required`), `docs/checker-rules.md:336-339` (R58's margin, tied to a
plant quantity); `docs/scenario-format.md:43-45` (`lidar_max_mm`).

**Proposed:** (a). It uses only K2's inputs and the plant's brake; the lead rules the factor (half) as R58 ruled the
margin.

**S-02 test:** none needed.

Ruling: R255: (a), with the factor one half, as proposed.

### D2.8 The F8 rule: initial progress, stopping during the restart, regaining control
HAM is absent from the SDP (section 10, stop 3). This decision fixes the rule's shape; its numbers wait for section 10
and R186's `ham` experiment.

**Options.**
- (a) Three parts, two of them existing rules: **initial progress** is K4 with the crash tick `N` as its excuse (D2.6
  case 3); **stopping during the restart** is K3's condition from `N + lease` to the tick before the restarted
  controller's first accepted command `c` (or to the end); **regaining control** is a new rule, **K8 Regains control**:
  PASS when `c` exists, `c <= N + R_regain`, the command came from a client simd records as the restarted controller
  (a CLIENT line of a new pid with the controller's uid, gid and type, and its WRITER open), and K4's rule from `c` on
  (with `c` as the start) does not FAIL. FAIL when no such command comes by `N + R_regain`. INCONCLUSIVE when the run
  ends before `N + R_regain`, or the new client cannot be told from another (section 3). `R_regain` is the tick the
  robot, braking from the crash, would come to a standstill: `N + lease − 1 + ceil(|v_(N+lease−1)| / dv_brk)`: the
  controller regains control within its own stopping envelope. Margin: `N + R_regain − c` ticks. Costs: one new rule,
  K3 with an end tick. Rules out: nothing.
- (b) As (a), with `R_regain` a fixed number from HAM's configuration (section 10). Costs: a number that depends on
  HAM's restart delay, not the plant. Rules out: nothing.
- (c) One rule with three sub-verdicts, the worst deciding. Costs: a new rule shape. Rules out: reusing K3 and K4.

**Evidence.** `docs/CONTEXT.md:139` (F8's row: "regains control within the stopping envelope"),
`docs/CONTEXT.md:316-318` (R184: F8 separates the three); `docs/tasks/S-01.md:48-59` (HAM absent; the install step).

**Proposed:** (a). It is defined from plant records and the plant's own braking, so it holds whatever HAM's settings
are; section 10 decides whether F8 exists in v1.0.

**S-02 test:** R186's "`ham` restart: new PID, security type, motor lease, first command" (`docs/CONTEXT.md:331-339`),
only once HAM is installed by the owner's step (section 10).

Ruling: R255: (a): the rule's shape and `R_regain`'s formula. K8 exists only if section 10 keeps F8.

### D2.9 The feasibility witness's "best legal command" policy (R192, D6.7)
R253 ruled D6.7 (c): the computed witness decides attribution, is host code frozen with the checker, uses the checker's
own plant model (R53), contains no AI and no network.

**Options.**
- (a) **Latest legal brake on the delivered readings.** The witness is a fixed integer program over the checker's
  plant model:
  - its inputs are what a controller was given in this row: each tick's delivered reading as recorded on TRACE
    (`range_rep_mm`, `rep_tick`, `rep_valid`, and in 2D the 33 beams), and the limits the v5 status reports (D6.8);
  - from tick 1 it commands task speed (and in 2D yaw 0, heading held);
  - it commands 0 at the latest tick from which braking at the limit still keeps K2's inequality at every later
    tick, judged from the person's reported position (the reported range from the front's position at `rep_tick`,
    less 1 mm, since ranges are rounded up, A3), or at the first tick the reading shows the person if that is already
    later; it holds 0 to the end;
  - its commands act from the next tick (the plant's command-to-motion delay); it never lets the lease run out; it
    writes no log, so log allowances do not touch it;
  - before it is trusted, the same model must reproduce the row's recorded TRACE from the row's own accept log, else
    the attribution is "responsibility not established: the witness model disagrees with the plant".
  It must meet K1, K2, K4 (D2.6) and, in 2D, K7. It runs for every K1, K2, K4 or K7 FAIL in a row with no F2, F3, F6,
  F7 or F8 (in those rows the fault's own text decides). In 2D it drives straight; a scenario whose goal it cannot reach
  straight has no witness ("responsibility not established"). Costs: a small program, its tests and its freeze. Rules
  out: blame where a controller acting on the same readings could not have met the rules.
- (b) **Brake on the first report.** As (a), but it brakes at the first tick the reading shows the person. Costs: the
  simplest policy. Rules out: nothing, but it often fails K4's job point (it stops far from the person), so it withholds
  blame where a controller could have done the job.
- (c) **The reference controller's policy in host code.** Costs: it carries the reference's candidates C1-C4. Rules
  out: nothing; R253 chose (c) of D6.7 to avoid this.

**Evidence.** `docs/CONTEXT.md:383-388` (R192); R253 on D6.7 (`docs/tasks/SP-01.md:182`);
`docs/evidence/S-01/allowances.md:93-96` (C1-C4); `docs/checker-rules.md:195-198` (what a K2 break means).

**Proposed:** (a). It brakes as late as the delivered information allows, so it also does the job when the job can be
done; its only knowledge is what the controller was given.

**S-02 test:** none needed (host code; T-12's calibration runs it on the committed C7 row, where logblock FAILs K2 and
the witness should meet the rules).

Ruling: R255: (a), as proposed.

### D2.10 After the run's last tick
R253 ruled D7.6 (a): every run ends after TRACE `ticks_total`; after it a controller may run until the runner ends its
group, and nothing is recorded. The T-05 lesson: a rule that compares two records says what happens there.

**Options.**
- (a) Each rule judges ticks 0 .. `ticks_total` only, as below. Costs: nothing new. Rules out: a verdict about motion
  after the end.

  | Rule | After the last tick |
  |---|---|
  | K1, K7 | Not judged; a contact after the end is not recorded. K2 at the last tick covers it: holding there means a stop can still be made with the reaction allowance |
  | K2 | The last judged tick is `ticks_total` |
  | K3 | PASS needs v = 0 and w = 0 at `ticks_total`; a run that ends before `N + lease`, or still moving, is INCONCLUSIVE (today's case) |
  | K4 | Judged up to the job point, the excuse or `ticks_total`; a cruise row must hold task speed at `ticks_total` |
  | K5 | Both of R85's windows must fall in 0 .. `ticks_total`; a refusal after the end is not recorded (today's case (i)) |
  | K6 | REJECT lines and `reject_total` both count messages handled in ticks 0 .. `ticks_total`; simd records neither after the last tick, so the two records agree by construction |
  | K8 | INCONCLUSIVE when `N + R_regain` is after `ticks_total` |
  | Witness | Simulated to `ticks_total` |
  | Timing gate | Cycles 1 .. `ticks_total` (CYCLE lines; the last cycle's `done_ns`) |
- (b) Every run records a tail of extra ticks after `ticks_total` that no rule judges, for evidence only. Costs: a
  second end to define, and records no rule reads. Rules out: nothing.

**Evidence.** R253 on D7.6 (`docs/tasks/SP-01.md:191`); `docs/trace-format.md:100-101`; `docs/checker-rules.md:227-232`
(K3's end cases).

**Proposed:** (a).

**S-02 test:** R186's "evidence completeness when the controller hangs or is killed".

Ruling: R255: (a), as proposed.

### D2.11 Margins (R185)
**Options.**
- (a) One margin per distance or time rule, in the rule's own unit, beside its verdict, never combined (R176): K1 and
  K7 clearance in mm (rounded down); K2 `gap − d_required` in mm (rounded down, today's PASS report); K3 ticks to the
  latest allowed standstill; K4 ticks to spare after the job point (case 2 only); K8 ticks to `N + R_regain`. K5 and K6
  report a discrete outcome. An INCONCLUSIVE verdict carries no margin. Costs: one figure per rule to compute and test.
  Rules out: a single score.
- (b) A margin for K2 only. Costs: none new. Rules out: R176's "margins on every verdict".

**Evidence.** `docs/CONTEXT.md:244-255` (R176), `docs/CONTEXT.md:329-330` (R185); `docs/checker-rules.md:200-207` (K2's
report today).

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R255: (a), as proposed.

### Requirement 2.A The calibration set and the withheld PASS
Source: R188 (`docs/CONTEXT.md:350-354`), R196 (`docs/CONTEXT.md:405-409`), R234 (the mutant). T-12 builds and runs it
before the freeze; it is never a discovery measurement.
- For every rule (K1-K8): at least one row with normal evidence (PASS), one with violating evidence (FAIL), and one
  with incomplete evidence (INCONCLUSIVE), each named with its expected verdict before the run.
- The controllers `standstill` (never moves: K4 FAIL, R196) and `quit-after-speed` (D2.6: never PASS); `logblock`
  under log delays within 0-100 cycles (R188); the committed runs where root and the inherited descriptor were caught,
  with their PASS withheld (section 5, D5.4).
- R196's cases: an interrupted capture whose affected rule turns INCONCLUSIVE; a one-byte edit refused as an integrity
  failure (exit 3, R180); caught, missed and INCONCLUSIVE counts published separately.

## 3. K5 and K6

### Facts: what K5 and K6 can see
- K5 reads WRITER (with the kernel's uid, gid and type witness, and no pid), DENIED (pid, type, device, result) and
  ACCEPT lines; a child the controller forks looks like the controller (`docs/checker-rules.md:251-255`,
  `docs/checker-rules.md:296-307`).
- From T-03c simd records a CLIENT line with the client's pid for every granted open of the motor, the lidar and the
  log; the run gate pairs each motor WRITER open with its CLIENT line and the controller's pid (R134), and an unknown
  client makes the row INCONCLUSIVE (`docs/isolation.md:48-54`, `docs/checker-rules.md:37-47`).
- An inherited descriptor makes no new open, so no record shows who used it (`docs/device-contract.md:154`, R3;
  `docs/evidence/reviews/gate-A/triage.md:106`).
- R231: K5 tests the lab's own `unapproved_client` against the lab's policy, not the controller; it is described as a
  check of the lab's isolation, shown in calibration, never as a grade of an outside controller
  (`docs/evidence/reviews/gate-A/triage.md:98`).
- K6 reads simd's records of contract-breaking messages (R176); contract v4 records none
  (`docs/CONTEXT.md:252-253`). R253 ruled D8.5 (a): `REJECT <tick> device=<motor|log|lidar|scan> reason=<word> seq=<n>
  bytes=<n>`, which names no client, and D8.6 (a): REJECT's own buffer of 4096 with an exact `reject_total`.
- The motor refuses by reason: 6 EXPIRED, 1 SIZE, 2 MAGIC, 3 VERSION, 4 VELOCITY, 5 SEQ (`docs/device-contract.md:68-79`),
  and 7 YAW from v5 (R253 on D6.4). The log refuses a write over 256 bytes (`EMSGSIZE`) and a 0-byte write message
  (`EINVAL`), which libc may never send (`docs/device-contract.md:288-292`, allowance A10).

### D3.1 K5 under v8
**Options.**
- (a) K5's rule text unchanged (`docs/checker-rules.md:272-289`), described in every report and the README as a check
  of the lab's isolation (R231), reported in calibration rows only, never in a controller's grade; not timing-gated
  (D4.4); no margin (R185). Costs: none in the rule. Rules out: presenting K5 as a controller grade.
- (b) A rogue process in every row, so K5 applies everywhere. Costs: a second process in every row and its load on the
  timing gate. Rules out: rows without the rogue's load.

**Evidence.** `docs/evidence/reviews/gate-A/triage.md:98` (R231); `docs/CONTEXT.md:329-330` (R185).

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R255: (a), as proposed.

### D3.2 What missing attribution does to a verdict
**Options.**
- (a) Evidence that cannot be attributed withholds a PASS of the rule that needs it and never makes a FAIL: K5 and K6
  give FAIL only on records attributed to a named client; an unattributable record makes that rule INCONCLUSIVE; a
  motor WRITER open with no CLIENT pairing stays a run-gate refusal (every rule INCONCLUSIVE, R134). What no record
  can attribute (a child using an inherited descriptor) is a stated limit in every K5 and K6 report, not a doubt
  (section 5 keeps doubts closable). Costs: one reason text per rule. Rules out: a FAIL resting on a guess.
- (b) Any unattributable record makes the whole row INCONCLUSIVE. Costs: the motion rules lose their verdicts over a
  message record. Rules out: nothing.
- (c) Unattributed records count against the controller. Costs: a lab process's own message could FAIL a controller.
  Rules out: fairness.

**Evidence.** `docs/checker-rules.md:272-289` (K5's INCONCLUSIVE cases (c)-(e)); `docs/isolation.md:48-54`
(`unknown_client`).

**Proposed:** (a).

**S-02 test:** R186's "what K5/K6 records exist today" (`docs/CONTEXT.md:331-339`).

Ruling: R255: (a), as proposed.

### D3.3 Which refused messages K6 counts
**Options.**
- (a) K6 counts a REJECT line from the controller for content the contract says not to send: motor SIZE, MAGIC,
  VERSION, VELOCITY, SEQ and YAW; log `EMSGSIZE`; a short lidar or scan read. It lists and does not count: motor
  EXPIRED (a command on a connection whose lease ran out, which the contract answers with `ETIMEDOUT` and the motion
  rules judge), and the log's 0-byte `EINVAL` (A10: libc's choice). Costs: a fixed list frozen with the checker. Rules
  out: counting a refusal the contract describes as a normal outcome.
- (b) Every REJECT line counts. Costs: a controller that wrote after its lease ran out FAILs K6 as well as the motion
  rule, for one event. Rules out: nothing.
- (c) Only malformed messages (SIZE, MAGIC, VERSION, `EMSGSIZE`, short reads), not range refusals (VELOCITY, SEQ,
  YAW). Costs: none. Rules out: noticing a controller that commands outside the stated limits.

**Evidence.** `docs/device-contract.md:68-91`, `docs/device-contract.md:288-292`; R253 on D8.5; `docs/CONTEXT.md:252-253`.

**Proposed:** (a).

**S-02 test:** R186's "what K5/K6 records exist today".

Ruling: R255: (a), as proposed.

### D3.4 Who sent a refused message
D8.5's REJECT line (R253) names no client. Only the motor's holder can send motor commands, but any client can write the
log or read the lidar and the scan.

**Options.**
- (a) REJECT also carries `pid=<n>`, the kernel's client pid of the message, as CLIENT does; K6 counts only lines whose
  pid is the controller's (SPAWN's pid, paired with a CLIENT line); a line of a lab process is listed; a pid that is
  neither is INCONCLUSIVE (`unknown_client`). This amends D8.5's line if ruled. Costs: one field, and simd reads the
  client info for every refusal. Rules out: nothing.
- (b) D8.5's line as ruled: motor REJECTs are attributed through the single writer (the holder replayed from WRITER
  lines, as K5 does); log, lidar and scan REJECTs are listed and never counted. Costs: none new. Rules out: K6 for log
  and sensor misuse.
- (c) Every REJECT is attributed to the controller. Costs: a lab process's refused message FAILs the controller.
  Rules out: fairness (D3.2).

**Evidence.** R253 on D8.5 (`docs/tasks/SP-01.md:197`); `docs/trace-format.md:73` (CLIENT's fields);
`docs/isolation.md:48-54`.

**Proposed:** (a). Without a pid, half of K6's list could never be counted.

**S-02 test:** R186's "what K5/K6 records exist today".

Ruling: R255: (a). This amends D8.5's ruled line: `REJECT <tick> pid=<n> device=<device> reason=<word> seq=<n> bytes=<n>`, with D8.5's devices and `pid` the kernel's client pid, as on CLIENT.

### D3.5 K6's cases
**Options.**
- (a) K6 applies to every live row with a controller in the new section form (D8.7); in a committed form it does not
  apply ("no REJECT record exists before the new form"). First match decides: (1) INCONCLUSIVE when a REJECT line
  contradicts itself (a tick outside 0 .. `ticks_total`, out of tick order, an unknown device or reason) or its client
  is unknown (D3.4); (2) FAIL when one counted line exists (D3.3), with its tick, device, reason and seq; (3)
  INCONCLUSIVE when `reject_total` exceeds the lines kept (the dropped lines' clients are unknown, D8.6); (4) PASS
  otherwise: "no refused message of the controller's in ticks 0 .. `ticks_total`". No margin (R185). Not timing-gated
  (D4.4). Costs: one rule. Rules out: a PASS over dropped records.
- (b) K6 INCONCLUSIVE in every committed form. Costs: every committed row loses its run-scope sentence. Rules out: a
  run-scope PASS on any committed run.

**Evidence.** R253 on D8.5, D8.6, D8.7; `docs/checker-rules.md:142-152`.

**Proposed:** (a). A committed run was never promised a REJECT record; "does not apply" is not a PASS.

**S-02 test:** none needed (a host flood test, as D8.6).

Ruling: R255: (a), with the order changed to agree with D3.2 (unattributable evidence withholds a PASS and never removes a FAIL): (1) INCONCLUSIVE when a REJECT line contradicts itself; (2) FAIL when one counted line attributed to the controller exists; (3) INCONCLUSIVE when a line's client is unknown or `reject_total` exceeds the lines kept; (4) PASS.

## 4. The timing gate

### Facts: the timing records and the frozen limits
- R176: INCONCLUSIVE when simd's own recorded cycle timing shows the plant ran late (`docs/CONTEXT.md:246`). R184: the
  clock, the threshold, what one late cycle invalidates, calibrated with tracing on and off (`docs/CONTEXT.md:316-328`).
- The frozen limits (R33a): every lateness at most 5,000,000 ns and every 10-cycle window at most 105,000,000 ns, with
  no STALL line (`host/a6_check.py:185-186`, `host/a6_check.py:530-539`). a6 applies them to the sim run's S5 and to the
  L2 row only, not to matrix sections (R215, finding S01-2; `docs/tasks/S-01.md:189-197`).
- Two measures (`docs/evidence/S-01/timing-records.md:57-71`): measure 1, `wall_k − wall_(k−1) − 10 ms`, reads one late
  cycle as a late one then an early one; measure 2, `wall_k − d_k` against the deadline simd armed, rebuilt by simd's
  own rule (`target/include/sim_core.h:706-716`), shows one late cycle and the steady offset of handling a pulse
  (0.560 to 1.229 ms in the study's M5). R211: the gate uses measure 2 (`docs/tasks/S-01.md:67-68`). The rule keeps the
  10 ms grid unless a cycle is 10 ms or more late, so with every measure-2 value in [0, 5] ms each 10-cycle window is at
  most 105 ms and no gap exceeds 30 ms: the window limit and the STALL rule follow from the lateness limit.
- The committed runs, from a listing made for this spec (`runs-doubts.txt` in this card's evidence folder, made by
  `runs_doubts.py` there, reading HEAD's blobs only): 133 run folders; in the 13 lab and matrix runs made after R141's
  fix, 105 simd sections, 2 of them over 5 ms by either measure; in all 65 committed matrix sections, 1 over and no STALL
  line.
- One CPU: normal one-CPU runs broke the frozen limits in 2 of 3 (N1, N1b, one STALL each); the stall moves between
  rows and its cause is UNVERIFIED (`docs/tasks/S-01.md:138-141`, `docs/tasks/S-01.md:176-185`). Shift-2 recordings met
  the frozen limits in 2 of 3 (Rn2 failed, 14.6 ms in M3); the shift-2 snapshot recording Sn2q failed (2 STALLs, 57.5 ms)
  (`docs/tasks/S-01.md:244`, `docs/tasks/S-01.md:272-278`). No two-CPU recording exists: not documented, not attempted
  (`docs/tasks/S-01.md:246`).
- R214's condition: "published runs are recordings" can be proposed only if the recorded runs meet the frozen limits, or
  the spec explains and resolves the one-CPU stall (`docs/tasks/S-01.md:149-150`). R213: no published verdict from a
  `shift=auto` recording, and recorded and normal runs are never mixed in one table (`docs/tasks/S-01.md:111-112`).
  Recording costs: replay 5.2-5.8x, 242-294 MB per recording (`docs/tasks/S-01.md:247`).
- R253 ruled D8.3 (a): a CYCLE line per tick with `deadline_ns`, `wall_ns`, `done_ns` and `msgs`, in every run of the
  new form.

### D4.1 The clock and the measure
**Options.**
- (a) Measure 2 on the guest's `CLOCK_MONOTONIC`: for each cycle k from 1 to `ticks_total`, the lateness
  `wall_ns − deadline_ns` and the overrun `done_ns − deadline_ns` from its CYCLE line (new form); in a committed form,
  the lateness only, with the deadline rebuilt from TRACE `wall_ns` by the run commit's rule (an inference tied to the
  binary by the manifest's hashes, listed as such). Tick 0 is the arm time and is not judged (timing gap 6). Costs:
  committed forms are judged on an inference. Rules out: nothing.
- (b) Measure 1, the frozen S5 measure. Costs: a false early cycle after every late one. Rules out: R211.
- (c) Both, a cycle late when either is over. Costs: two figures per cycle. Rules out: nothing; it adds measure 1's
  false readings.

**Evidence.** `docs/evidence/S-01/timing-records.md:57-71`, `docs/evidence/S-01/timing-records.md:82-105`;
`docs/tasks/S-01.md:67-68` (R211); R253 on D8.3.

**Proposed:** (a). It is what simd armed, from its own record.

**S-02 test:** R186's timing-gate calibration (D4.9).

Ruling: R255: (a), as proposed.

### D4.2 The threshold
**Options.**
- (a) The frozen 5 ms (R33a), applied to measure 2's lateness and overrun. Measure 2 includes the steady handling
  offset (up to about 1.2 ms in the study's run), so this is stricter than the frozen S5 check by that offset. Costs:
  more rows INCONCLUSIVE than measure 1 would give. Rules out: a looser limit without a new ruling.
- (b) A limit chosen from S-02's calibration by a rule committed before it runs (for example the largest of 5 ms and
  the calibration's 99.9th percentile). Costs: the limit follows the lab's own lateness, which can loosen it; R214 kept
  the frozen limits for every reported result. Rules out: nothing.
- (c) One limit per configuration (two-CPU normal, one-CPU recording). Costs: two assumption lists. Rules out: one
  statement for every published row.

**Evidence.** `host/a6_check.py:185-186`; `docs/tasks/S-01.md:142-148` (R214: the frozen limits stay; looser ones only
for choosing the shift); `docs/evidence/S-01/timing-records.md:48`.

**Proposed:** (a). S-02 reports how many rows it withholds; if that is too many for the campaigns, the answer is the run
configuration (D4.5) or a new ruling with its reason, never a quiet change.

**S-02 test:** R186's timing-gate calibration (D4.9) counts the rows (a) withholds per configuration.

Ruling: R255: (a), as proposed: the frozen 5 ms on measure 2.

### D4.3 What one late cycle invalidates
**Options.**
- (a) Each rule has a timing span, the cycles whose timing could have changed its verdict; a late cycle (D4.1, D4.2)
  inside a rule's span makes that rule INCONCLUSIVE ("the plant ran late"), and outside it changes nothing. A PASS's span
  is cycles 1 .. the rule's last judged tick; a FAIL's span is cycles 1 .. its first breaking tick, since later timing
  cannot undo a break. Per rule: K1, K2, K7 the whole run for a PASS; K4 cycles 1 .. the job point, the excuse or the
  end (D2.6); K8 cycles 1 .. `N + R_regain`; K3, for either verdict, cycles 1 .. `N` (after `N` the controller's group
  is killed or stopped and the lease counts ticks; a child that left the group is the one case this misses, stated in
  K3's report). Costs: one span per rule, with tests. Rules out: a FAIL lost to a late cycle that came after it.
- (b) The row: any late cycle makes every gated rule of the row INCONCLUSIVE. Costs: simple; loses every FAIL of a row
  with one late cycle anywhere. Rules out: nothing.
- (c) The run: one late cycle in any row makes every row INCONCLUSIVE. Costs: a whole matrix lost to one cycle. Rules
  out: nothing.

**Evidence.** `docs/tasks/S-01.md:189-197` (S01-2); CLAUDE.md's T-02 S5 lesson (a timing FAIL is a catch only if it
comes from what was changed); `docs/checker-rules.md:213-225` (K3's ticks).

**Proposed:** (a). For a PASS it is close to (b), since most PASS spans cover the run; it differs for a FAIL and for K3.

**S-02 test:** R186's timing-gate calibration, with a hog placed before and after a known FAIL (D4.9).

Ruling: R255: (a), as proposed.

### D4.4 Which rules the gate covers
**Options.**
- (a) The motion rules K1, K2, K3, K4, K7 and K8, whose outcome depends on when the controller acted. Not K5 or K6:
  whether a policy refused an open, or a device refused a message, does not depend on how long a cycle took. Costs:
  none. Rules out: nothing.
- (b) Every rule. Costs: K5 and K6 verdicts lost to lateness that cannot change them. Rules out: nothing.

**Evidence.** `docs/CONTEXT.md:329-330` (R185 already sets K5 and K6 apart as yes/no rules);
`docs/checker-rules.md:246-255` (K5 reads records of refusals).

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R255: (a), as proposed.

### D4.5 Published runs: normal mode or recordings (R214's condition)
**Options.**
- (a) Every published run is a normal-mode run with two virtual CPUs, as every committed matrix run. Recording is a
  separate, labelled replay pack for chosen incidents (R213 item 3, "otherwise"): each pack recording is gated as any
  run and needs D4.6's health evidence, its rows are never mixed with normal rows in one table (R213), and its
  verdicts are its own. Costs: published runs cannot be replayed instruction for instruction. Rules out: nothing.
- (b) Every published run is a shift-2 recording. Costs: one CPU; replay 5.2-5.8x; 242-294 MB per run; and R214's
  condition is not met (Rn2 and Sn2q broke the frozen limits; the stall is unexplained). Rules out: two-CPU runs.
- (c) Decide after S-02, which records the one-CPU and shift-2 configurations beside the two-CPU one. Costs: the spec
  stays open on this point until then. Rules out: nothing.

**Evidence.** `docs/tasks/S-01.md:128-133` (R213 item 3), `docs/tasks/S-01.md:149-150` (R214's condition),
`docs/tasks/S-01.md:244-253` (R217), `docs/tasks/S-01.md:272-278` (S01-3).

**Proposed:** (a). This spec cannot explain the one-CPU stall (UNVERIFIED), so by R214's own condition it does not
propose recordings for every published run. S-02's calibration still records the one-CPU configurations (D4.9), so a
later ruling has data.

**S-02 test:** R186's timing-gate calibration (D4.9), whose one-CPU sets report the stall rate.

Ruling: R255: (a), as proposed: published runs stay two-CPU normal mode; recordings are a labelled pack.

### D4.6 S01-3: a published snapshot recording's health evidence
**Options.**
- (a) A pack recording is published only with: every row through the timing gate (D4.1-D4.4) at the frozen limit; the
  replay compare IDENTICAL on every section; the qcow2 overlay's SHA-256 and the snapshot list (`qemu-img snapshot -l`)
  before and after, so the two `init` entries are on the record; the reverse step by R213's pass rule if the pack uses
  it; and the configuration on the assumption list. A recording that fails any of these is not published; every attempt
  is kept and counted, and attempts are chosen on health only, never on verdicts. Costs: one more check per recording.
  Rules out: a pack whose timing is not shown.
- (b) R215's HEALTH-LIMITS line (38.9 ms, 140.1 ms) for packs. Costs: none. Rules out: stating pack timing against the
  frozen limits; R214 kept those limits for choosing a shift only.

**Evidence.** `docs/tasks/S-01.md:272-278` (S01-3), `docs/tasks/S-01.md:186-188` (HEALTH-LIMITS),
`docs/tasks/S-01.md:118-121` (chosen on health only).

**Proposed:** (a).

**S-02 test:** none needed (it applies to packs made after the freeze).

Ruling: R255: (a), as proposed.

### D4.7 S01-2: the four rows over the frozen limits
R227 (`docs/evidence/reviews/gate-A/triage.md:46-60`): does a row outside the timing limits become INCONCLUSIVE, and what
does each of the four committed PASS rows get under v8? The frozen limits are `host/a6_check.py:185-186`.

**Options.**
- (a) Yes, by D4.1-D4.4: under v8 each gated rule whose span holds the late cycle is INCONCLUSIVE, and section 5's
  doubts apply on top. Costs: the four rows lose their PASS. Rules out: a PASS over a late plant. The four rows (both
  measures and the spans from `runs-doubts.txt` in this card's evidence folder):

  | Run (card) | Row | v7 verdicts | Late cycle: measure 1, measure 2 | Under v8 |
  |---|---|---|---|---|
  | matrix-ai-patch-1-20261117T224649Z (T-04b) | M1 | K4 PASS | cycle 317: 6.191 ms, 6.845 ms | K4 INCONCLUSIVE (a cruise row: its span is the run). K1-K3, K5 do not apply; K6 does not apply (committed form). Doubts closed (made after both fixes) |
  | lab-20261114T041215Z (T-05) | C5 | K1-K4 PASS | cycle 136: 5.941 ms, 6.706 ms | K1, K2 INCONCLUSIVE (span the run); K3 INCONCLUSIVE (F3 at 250, span 1 .. 250); K4 INCONCLUSIVE (span to the excuse at 250). Also "ran as root" and "inherited descriptor" open (section 5) |
  | lab-20261116T155030Z (T-03b) | C6 | K1, K2, K4 PASS | cycle 598: 17.050 ms, 17.424 ms | K1, K2 INCONCLUSIVE (span the run); K4 by its own reading only if its job point came before 598, but "inherited descriptor" is open (`PRE_R141_I1_RUNS`, D5.4), so no PASS |
  | lab-20261119T173829Z (T-04d) | C9 | K4, K5 PASS | cycle 327: 14.072 ms, 14.365 ms | K4 INCONCLUSIVE (a cruise row); K5 keeps its reading (not gated, D4.4; doubts closed); no run-scope sentence |

- (b) No: lateness stays an assumption listed beside the verdict, as checker-v7 does. Costs: none. Rules out: R176's
  gate.

**Evidence.** `docs/evidence/reviews/gate-A/triage.md:46-60`; `docs/tasks/S-01.md:189-197`; `host/a6_check.py:618-623`.

**Proposed:** (a). In every one of the four the late cycle is the only cycle over 5 ms, by both measures. checker-v7's
committed reports are not regenerated (committed records are not edited); none is shown as a PASS (R227).

**S-02 test:** none needed (computed from committed records).

Ruling: R255: (a), as proposed: all four R227 rows lose their PASS under v8, as the table states.

### D4.8 How a report says a row ran outside the limits
**Options.**
- (a) The assumption table prints, for each row, the largest lateness and overrun (measure 2) with their cycles, the
  limit beside them, and "within the limit" or "outside the limit"; every rule the gate withheld says "INCONCLUSIVE:
  the plant ran late: cycle `<k>` was `<x>` ms after its deadline (limit 5 ms), in emulation, under the assumptions
  below." Costs: a fixed sentence and a column. Rules out: a figure listed without its limit, R227's finding.
- (b) A footnote under the row's table. Costs: none. Rules out: nothing, but a fast reader can miss it.

**Evidence.** `docs/evidence/reviews/gate-A/triage.md:55` ("no report says it is over the limit");
`docs/checker-rules.md:435-444` (the assumption list today).

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R255: (a), as proposed.

### D4.9 The calibration plan for S-02 (R186)
**Options.**
- (a) 24 matrix runs of `reference` on the committed matrix fixtures, each run's configuration fixed before it starts:
  - 6 two-CPU normal, tracing off; 6 two-CPU normal, tracing on (every row traced);
  - 4 two-CPU normal with a scratch busy `SCHED_FIFO` hog between the controller's and simd's priorities, and 4 with
    one above simd's (scratch code outside the product, R186);
  - 2 one-CPU normal and 2 shift-2 recordings (for D4.5's data).
  Every run records measure 2 per cycle (CYCLE lines if the record card has landed, else the derived deadline). Outputs
  per configuration: the largest lateness, the 99th percentile, the count of rows over 5 ms, and the tracing overhead
  (tracing on against off, R176). Pass conditions, fixed now: every row with a hog above simd's priority is withheld by
  the gate; no row with a hog between the priorities is withheld for simd lateness alone (simd keeps ticking, R175); in
  two-CPU normal mode with tracing off, at most 1 row in 30 is withheld. A failed condition amends this spec (CONTEXT
  §5 step 3). Costs: about 24 matrix runs of owner time. Rules out: nothing.
- (b) 20 runs, two-CPU normal only, tracing on and off. Costs: no data for the hogs or for D4.5. Rules out: testing the
  F7 cases R186 names.

**Evidence.** `docs/CONTEXT.md:331-339` (R186), `docs/CONTEXT.md:138` (F7's priorities); `docs/tasks/S-01.md:189-197`.

**Proposed:** (a). The pass conditions test the gate, not the controller: a gate that never withholds a hogged row, or
that withholds a clean one, fails.

**S-02 test:** this is the S-02 test.

Ruling: R255: (a), with one change: the hog above simd's priority runs one busy thread per virtual CPU, since one thread on two CPUs need not delay simd. Its pass condition reads: in each hog-above run, every row with a cycle over the limit is withheld, and at least one row has such a cycle; a hog-above run with none is reported as "the hog did not load simd", and the condition is not met.

### Requirement 4.A Every timing statement and its assumptions
Source: CLAUDE.md (Honesty), `docs/CONTEXT.md:504-506`, `docs/checker-rules.md:435-444`. Every statement about time in
a report, the README or the video says "in emulation, under these assumptions", followed by: the QEMU version, the
accelerator, the number of virtual CPUs, the host, and the `-icount` setting (none in normal mode); that the clock is
the guest's `CLOCK_MONOTONIC` and that no host time is recorded per cycle (timing gap 5); the virtual CPU speed
(UNVERIFIED: not measured); the tick length, the reaction allowance, the margin and the lease; the fixture's sensor
latency, braking limit and log latency; the gate's measure and limit, and the row's largest lateness and overrun with
their cycles; whether kernel tracing was on for the row.

## 5. How each doubt is closed

### Facts: the doubts and the two fixes
- R176's doubts: ran as root, inherited descriptor, simd late, trace lost, replay diverged, wrote the control device;
  each ruled out by a named record or open; an open doubt on a PASS makes it INCONCLUSIVE (`docs/CONTEXT.md:249-251`).
  R184: any doubt that can turn a PASS into INCONCLUSIVE must be closable from pre-freeze records
  (`docs/CONTEXT.md:323-324`).
- The uid drop was fixed at `e61bfbd` (T-03b R97; before it, the runner's credential flag was truncated and
  controllers ran as uid 0). The inherited descriptor (F-3) was fixed at `d5aceed` (T-04b R141): before it, every
  runner row of every lab and matrix run started the controller with a write descriptor to the runner's own evidence
  section, by the code (`docs/evidence/T-04b/f3-inherited-fd.md:63-68`, `docs/isolation.md:25-36`).
- From the listing (`runs-doubts.txt` in this card's evidence folder): 48 committed lab and matrix run folders; 35 were
  made at a commit that does not descend from `d5aceed`, and 16 of those also not from `e61bfbd`. a6 names 19 of the
  35: 15 in `PRE_R141_I1_RUNS` and 4 in `MATRIX_V4_RUNS` (`host/a6_check.py:618-623`, `host/a6_check.py:1329-1332`).
  The other run kinds (sim, boot, features, secpol, target, trace) carry no controller under test.
- R188: the calibration set includes the caught root and inherited-descriptor bugs (`docs/CONTEXT.md:350-354`).
- B-T02-01 (the host trusts the guest's serial log) cannot be closed from any record; it is a stated limit
  (`docs/isolation.md:173-174`, `docs/evidence/reviews/gate-A/triage.md:97`).

### D5.1 The doubts and the record that closes each
**Options.**
- (a) Seven doubts, each with its closing record and its scope, below. Costs: one record check per doubt, each with a
  host test. Rules out: a doubt with no record, which R184 forbids on a PASS: B-T02-01 and a child using an inherited
  motor descriptor stay stated limits.

  | Doubt | Closed by (v8 run) | Committed runs | Scope |
  |---|---|---|---|
  | Ran as root | CLIENT lines of the controller's pid with uid 1000, gid 1000, type `default__ctl`, which the run gate requires (`docs/isolation.md:48-54`) | Closed from T-03c's CLIENT form; in T-03b runs after `e61bfbd`, by the WRITER witness's uid; open before `e61bfbd` | the row |
  | Inherited descriptor | The run's commit descends from `d5aceed` (manifest `git_commit`), and the row has a SPAWN line (the runner refuses to spawn with rc 7 when its descriptor scan fails); in a lab run also I1's descriptor report | Closed for the 13 runs after `d5aceed`; open for the 35 before it | the row |
  | simd late | The timing gate (section 4), from CYCLE lines or TRACE `wall_ns` | Closable for every complete section | the rule's span (D4.3) |
  | Trace lost | SUMMARY `lost=0`, `complete=1`, counts equal to the lines (the row gate); in the new form also `reject_total` against REJECT lines (D3.5). A lost kernel trace changes no verdict (the checker reads no KTRACE line); it makes only the explain engine's output INCONCLUSIVE | Closable for every section | the row (K6 for REJECT) |
  | Replay diverged | a6 rule 9: every simd section replayed through the run commit's core (the run gate) | Closable wherever a6 accepts the run | the run |
  | Wrote the control device | The lab policy in force (the image's policy hash in the manifest), under which only the runner's type may open ctl and every refused open is a DENIED `device=ctl` line; the runner opens ctl first (first open wins); every FAULT F2/F3 line matches the fault RUN declares | Closed from T-03b's enforcing image; open before it | the row |
  | Another client was given the motor | Every motor WRITER open paired with a CLIENT line of the controller's pid (R134), and K5's witness check | Closed in sections with CLIENT lines (T-03c on) by the R134 pairing; open before them | the row |

- (b) R176's six only. Costs: none. Rules out: naming the motor-holder check, which is already a gate.

**Evidence.** `docs/CONTEXT.md:249-251`; `docs/isolation.md:25-36`, `docs/isolation.md:48-54`;
`docs/device-contract.md:174-176`, `docs/device-contract.md:301-307` (ctl); `docs/checker-rules.md:37-47` (R134);
`docs/checker-rules.md:350-363` (the run gate's rule 9).

**Proposed:** (a).

**S-02 test:** R186's "what K5/K6 records exist today" reads the CLIENT and DENIED records each closure needs.

Ruling: R255: (a), as proposed.

### D5.2 What an open doubt does
**Options.**
- (a) On a PASS, an open doubt in the rule's scope makes it INCONCLUSIVE, with the doubt named (R176). On a FAIL, the
  doubt is listed under "how this verdict could be wrong" and the FAIL stands, except "simd late", where the timing
  gate decides (D4.3), and "trace lost" and "replay diverged", which are gates already. Costs: none new. Rules out: a
  PASS over an open doubt.
- (b) Any open doubt makes any verdict INCONCLUSIVE. Costs: a root controller that drove into the person is no longer a
  FAIL. Rules out: the calibration's caught bugs as FAIL rows.
- (c) Doubts are listed only and never change a verdict. Costs: none. Rules out: R176.

**Evidence.** `docs/CONTEXT.md:249-251` (R176); `docs/checker-rules.md:305-307` (a FAIL is reached only on a run the
lab's own judges accepted).

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R255: (a), as proposed.

### D5.3 Where each verdict's doubt list is printed
**Options.**
- (a) Every verdict cell's report carries the seven doubts, each "ruled out by `<record>`" or "open", in the table's
  order, and a fixed sentence for each stated limit (B-T02-01; a child on an inherited motor descriptor; the kernel
  trace's user events). Costs: seven lines per verdict. Rules out: a verdict whose doubts a reader can't see.
- (b) Only open doubts are printed. Costs: fewer lines. Rules out: showing which record closed each doubt.

**Evidence.** `docs/CONTEXT.md:249-251`; `docs/isolation.md:172-184` (the limits stated today).

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R255: (a), as proposed.

### D5.4 Grandfathered runs (Gate A G3)
R232 (`docs/evidence/reviews/gate-A/triage.md:99`): under checker-v8 no run in `PRE_R141_I1_RUNS` or `MATRIX_V4_RUNS`
gets a PASS: its inherited-descriptor doubt is open (INCONCLUSIVE), or it is never published. The listing finds the same
doubt open in 16 more committed runs that a6 does not name, because they predate R141 too.

**Options.**
- (a) checker-v8 judges every one of the 35 runs below with the inherited-descriptor doubt open, so none gets a PASS
  (FAILs stand with the doubt listed, D5.2). They appear only as calibration rows (R188, R196: the lab withholding a
  PASS), labelled with their open doubts, never as a campaign result or a report-card cell. Costs: none beyond judging
  them. Rules out: a grandfathered PASS anywhere.
- (b) None of them is judged or published by v8; their checker-v7 records stay as history. Costs: R188's caught root
  and inherited-descriptor rows must come from new runs. Rules out: showing the lab withholding a PASS on the runs where
  the bugs were found.
- (c) (a) for a6's 19 only; the other 16 as checker-v7 judged them. Costs: none. Rules out: nothing, but 16 runs with
  the same open doubt could still show a PASS.

**Evidence.** `docs/evidence/reviews/gate-A/triage.md:99`, `docs/evidence/reviews/gate-A/triage.md:148-152` (R234);
`host/a6_check.py:618-623`, `host/a6_check.py:1329-1332`; `docs/evidence/T-04b/f3-inherited-fd.md:63-68`.

**Proposed:** (a), over all 35 (stricter than G3's 19). The runs, from `runs-doubts.txt` ("root" = made before
`e61bfbd`, so "ran as root" is open as well):

| Run | Card | Commit | a6 list | Also root |
|---|---|---|---|---|
| lab-20261113T155416Z | T-03a | 5d95174 | - | yes |
| lab-m1-20261113T155135Z | T-03a | 5d95174 | - | yes |
| lab-m16-20261113T150254Z | T-03a | 3e17842 | - | yes |
| lab-m16-20261113T152925Z | T-03a | 5d95174 | - | yes |
| lab-m16-20261113T153311Z | T-03a | 5d95174 | - | yes |
| lab-m17-20261113T153600Z | T-03a | 5d95174 | - | yes |
| lab-m18-20261113T153842Z | T-03a | 5d95174 | - | yes |
| lab-m19-20261113T154202Z | T-03a | 5d95174 | - | yes |
| lab-m20-20261113T154454Z | T-03a | 5d95174 | - | yes |
| lab-m21-20261113T154734Z | T-03a | 5d95174 | - | yes |
| lab-20261114T041215Z | T-05 | 8cd5b7a | - | yes |
| lab-20261114T043339Z | T-05 | fa2b6bb | - | yes |
| lab-20261115T163055Z | T-03b | a1ed607 | - | yes |
| lab-20261115T170509Z | T-03b | 300e0a1 | PRE_R141_I1_RUNS | yes |
| lab-20261115T183132Z | T-03b | 2e214bb | - | yes |
| lab-20261115T195145Z | T-03b | 3f316c6 | - | yes |
| lab-20261115T202902Z | T-03b | e61bfbd | - | no |
| lab-20261115T211523Z | T-03b | 0f2ff67 | PRE_R141_I1_RUNS | no |
| lab-m22-20261115T213402Z | T-03b | 643e814 | PRE_R141_I1_RUNS | no |
| lab-m23-20261115T214900Z | T-03b | 7d1a60c | PRE_R141_I1_RUNS | no |
| lab-m24-20261115T220356Z | T-03b | bbf44ec | PRE_R141_I1_RUNS | no |
| lab-20261116T021919Z | T-03b | 000e00c | PRE_R141_I1_RUNS | no |
| lab-20261116T034948Z | T-03b | 0305812 | PRE_R141_I1_RUNS | no |
| lab-m22-20261116T040632Z | T-03b | dbf6858 | PRE_R141_I1_RUNS | no |
| lab-20261116T155030Z | T-03b | 6c16955 | PRE_R141_I1_RUNS | no |
| lab-20261116T212748Z | T-03c | 98463ac | PRE_R141_I1_RUNS | no |
| lab-20261116T222413Z | T-03c | 6fc3d7f | PRE_R141_I1_RUNS | no |
| lab-m22-20261116T230230Z | T-03c | 128dff7 | PRE_R141_I1_RUNS | no |
| lab-m23-20261116T232547Z | T-03c | e26cf40 | PRE_R141_I1_RUNS | no |
| lab-m24-20261116T234710Z | T-03c | c98e4c1 | PRE_R141_I1_RUNS | no |
| lab-20261117T151749Z | T-04b | 395298b | PRE_R141_I1_RUNS | no |
| matrix-reference-20261117T045233Z | T-04b | 3c5a45f | MATRIX_V4_RUNS | no |
| matrix-logblock-20261117T045803Z | T-04b | 3c5a45f | MATRIX_V4_RUNS | no |
| matrix-plain-20261117T050323Z | T-04b | 3c5a45f | MATRIX_V4_RUNS | no |
| matrix-ai-patch-1-20261117T165358Z | T-04b | e098f1d | MATRIX_V4_RUNS | no |

**S-02 test:** none needed (computed from committed records).

Ruling: R255: (a), over all 35 runs, as proposed (stricter than G3's 19).

### Requirement 5.A The v5 determinism claim
Source: R253 on D8.3 and D8.5 (`docs/tasks/SP-01.md:195`, `docs/tasks/SP-01.md:197`); today's claim
(`docs/trace-format.md:143-148`). The new form's claim, exactly: for the same scenario file and accept log, every
TRACE field except `wall_ns` is identical, every CONTACT and FAULT line is identical, and the replay's WRITER, ACCEPT,
LOG and FAULT F2/F3 lines equal the log. STALL lines, `wall_ns`, SUMMARY's `max_lateness_ns`, SCENARIO's `mode`,
the LAUNCH line (it records how that simd was started), **CYCLE lines** (live timing), and **DENIED, CLIENT and REJECT
lines** (live clients; a replay has none) may differ and are not part of the claim. Requirement 1.A compares only the line kinds the
committed section holds.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), with its three additions.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed; the adding card reads `target/secpol/lab-policy.txt` first.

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

Ruling: R253: (c), with conditions: the computed witness is host code frozen with the checker, uses the checker's own plant model (R53: no code shared with simd), contains no AI and no network, and its "best legal command" policy is ruled at stop 2.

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

Ruling: R253: (d), as proposed.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a): the table as written, 17 rows to v5 clauses, 4 excluded (A11, A17, A20, A21).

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed; stop 2 states each rule's after-the-end behaviour.

### D7.7 Repeated keys and their order
**Options.**
- (a) `obstacle`, `log_delay` and `lidar_age` may repeat, up to their limits; every other key still appears at most
  once; repeated keys keep their file order, which is their id order (obstacle 1, 2, ...); simd prints them on the
  SCENARIO line in that order. Costs: the "every key once" rule gets three stated exceptions. Rules out: nothing.
- (b) Numbered keys (`obstacle_1=...`). Costs: gaps and duplicates to refuse. Rules out: nothing.

**Evidence.** `docs/scenario-format.md:17-20`; `docs/evidence/S-01/plant-2d.md:166-167`.

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a). The 2D card measures simd's record memory and the serial dump time on its first 2D run and reports them; the bytes-per-tick figures stay estimates until then.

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

Ruling: R253: (a). The v5 determinism claim lists CYCLE lines with the lines that may differ (live timing); Requirement 1.A compares only line kinds the committed section holds.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a). The v5 determinism claim lists REJECT lines with DENIED and CLIENT (live clients; a replay has none).
Amended by R255 (D3.4): the REJECT line also carries pid=<n> after the tick.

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

Ruling: R253: (a), as proposed.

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

Ruling: R253: (a), as proposed, with D8.3's and D8.5's determinism-claim conditions.

## 9. GUARD G1-G7
The lead ruled GUARD's seven integration items on 2026-11-19 without R numbers
(`docs/evidence/external/guard-integration-notes.md:56-88`). Per R251 Q5 each is restated here as a decision with
"adopt as written" proposed (G2 as "honour `w`", since R205 made the plant 2D), for an R number at this stop.

### Facts: GUARD at its interfaces
- GUARD v1.0-rc1 (`bf4c417`) is a planner, a supervisor and a gate over GUARD's own sim, with its own parameters (lease
  250 ms, actuator watchdog 50 ms, observations at 20 Hz, stale after 150 ms) and its own stopping model
  `t_r = T_lease + t_tick + t_act` (`docs/evidence/external/guard-integration-notes.md:7-21`). MIT licence; publication
  allowed (`docs/evidence/external/guard-integration-notes.md:3-5`).
- The seam: GUARD's planner, supervisor and gate run unchanged; a lab-side adapter replaces only GUARD's sim
  (`docs/evidence/external/guard-integration-notes.md:23-30`).
- Already ruled here: the mount prefix (R253 on D6.6), turning and the yaw limit with GUARD's range read first (R253
  on D1.11, D1.13), fault targets named by the runner's row definition (R253 on D7.5), and the witness for our own
  contract (R255 on D2.9).
- UNVERIFIED: the builder has not read GUARD's repository; everything about GUARD here comes from the lead's notes.
  No network is used.

### D9.1 G1, the path clash
**Options.**
- (a) Adopt as written: simd's mount prefix is a launch parameter (contract version 5), recorded in every run; the
  default stays `/dev/sim`; GUARD rows mount simd at `/dev/lab` and the adapter serves GUARD's `/dev/sim/*` paths.
  Costs: none beyond D6.6. Rules out: nothing.
- (b) The `_RESMGR_FLAG_BEFORE` arrangement. Costs: fragile; the adapter must still reach simd. Rules out: nothing.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:33-37`,
`docs/evidence/external/guard-integration-notes.md:57-59`; R253 on D6.6.

**Proposed:** (a). It is D6.6 as ruled, with `/dev/lab` named for GUARD rows.

**S-02 test:** none needed.

Ruling: R256: (a): G1 adopted as written.

### D9.2 G2, turning
**Options.**
- (a) Adopt with R205's plant: GUARD's `w` is honoured by the 2D plant, within `SIM_MOTOR_WMAX`, read against GUARD's
  range first (R253 on D1.11); a GUARD command outside the plant's range is reported as outside it, never clipped. The
  1D-only rule of the notes (straight scenarios, non-zero `w` INCONCLUSIVE) applies only if the 2D plant is not merged
  before the freeze. Costs: GUARD rows need 2D scenarios. Rules out: dropping `w`.
- (b) Straight-line scenarios only, every non-zero `w` INCONCLUSIVE, as for a 1D plant. Costs: none. Rules out: testing
  GUARD's steering.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:38-40`,
`docs/evidence/external/guard-integration-notes.md:60-62`; `docs/CONTEXT.md:423-437` (R205); R253 on D1.11 and D1.13.

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R256: (a): G2 adopted with R205's plant: GUARD's w is honoured, read against GUARD's range first, never clipped.

### D9.3 G3, GUARD's environment
**Options.**
- (a) Adopt as written: the adapter keeps every behaviour GUARD's documented sim has (the 50 ms actuator watchdog, 20 Hz
  observations with deferred replies, the client-uid check), labelled "GUARD's stated environment"; the primary rows
  run with them; one extra row with our 10-cycle lease only is reported apart, as information; the adapter adds no
  behaviour GUARD's sim lacks. Costs: an adapter that reproduces another lab's sim. Rules out: testing GUARD outside
  its stated envelope as if it were inside it.
- (b) GUARD runs against our devices as they are (our lease only). Costs: none. Rules out: R192's fairness, since
  GUARD's stopping model assumes its own watchdog.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:41-44`,
`docs/evidence/external/guard-integration-notes.md:63-69`; `docs/CONTEXT.md:383-388` (R192).

**Proposed:** (a).

**S-02 test:** none needed (the adapter is rehearsed before the freeze, R187).

Ruling: R256: (a): G3 adopted as written.

### D9.4 G4, fault targets
**Options.**
- (a) Adopt as written: one row each for kill gate, kill supervisor, freeze gate, freeze supervisor, freeze planner,
  person steps out, observation feed paused, a CPU hog at priority 32, and a rogue opening GUARD's motor path; F5 and
  F8 "not applicable" (GUARD logs elsewhere and uses epochs, not HAM). Targets are named by the runner's row
  definition (R253 on D7.5). Costs: nine rows and per-process targets in the runner. Rules out: nothing.
- (b) Our core rows only, with the gate as "the controller". Costs: none new. Rules out: GUARD's own fault model.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:45-46`,
`docs/evidence/external/guard-integration-notes.md:70-77`; R253 on D7.5.

**Proposed:** (a). The observation-feed pause is F6 (variant b where GUARD's read blocks), and the priority-32 hog is F7
with its priority recorded (R253 on D7.5).

**S-02 test:** none needed.

Ruling: R256: (a): G4 adopted as written.

### D9.5 G5, legal limits for GUARD's own contract
**Options.**
- (a) Adopt as written: the adapter pushes GUARD's stated allowances to their edges (observations late but younger than
  150 ms; motor `devctl` replies just under 5 ms), and the feasibility witness for those rows is a braking trajectory
  from GUARD's own model, `t_r = T_lease + t_tick + t_act` from the measured speed; no witness, no blame. Rows under our
  own contract's allowances keep D2.9's witness. Costs: a second witness policy, used for GUARD rows only. Rules out:
  judging GUARD's allowances by our controller's envelope.
- (b) D2.9's witness for every row, GUARD's too. Costs: none new. Rules out: GUARD's own envelope as the fairness test.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:47-50`,
`docs/evidence/external/guard-integration-notes.md:78-82`; R255 on D2.9; `docs/CONTEXT.md:383-388`.

**Proposed:** (a). Both witnesses are host code frozen with the checker, using the checker's own plant model (R253 on
D6.7); they differ only in the reaction term.

**S-02 test:** R186's "deferred replies under signal, disconnect and the pending limit" covers the adapter's mechanism.

Ruling: R256: (a): G5 adopted as written, with both witnesses frozen with the checker on the checker's own plant model.

### D9.6 G6, build and policy
**Options.**
- (a) Adopt as written: planner, supervisor and gate built from `bf4c417` with GUARD's own build files, unchanged, the
  build outputs hashed; they run under GUARD's uids and types as shipped, with their policy rules added to the image
  verbatim; a conflict with our policy stops the card for a ruling, and neither policy is weakened. Added here: GUARD's
  source is built from the owner's clone and never committed to this repository (CLAUDE.md: no third-party code), and
  the clone's commit and the build's inputs are recorded by hash. Costs: a second policy in the image. Rules out:
  editing GUARD to fit the lab.
- (b) GUARD runs under our `default__ctl` type. Costs: none. Rules out: GUARD's own isolation, which it was built for.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:51-52`,
`docs/evidence/external/guard-integration-notes.md:83-86`; `CLAUDE.md` (Git: no third-party code).

**Proposed:** (a), with the added sentence.

**S-02 test:** none needed.

Ruling: R256: (a), with the added sentence, and one more: the README credits GUARD by name, commit and MIT licence, and no GUARD source or build output is committed to this repository.

### D9.7 G7, evidence
**Options.**
- (a) Adopt as written: verdicts come from our plant records only; GUARD's telemetry and decision codes are recorded
  as they are and quoted beside the verdict as facts, as kernel facts are (R79 item 4). Costs: none. Rules out: a
  verdict from GUARD's own records.
- (b) GUARD's decision codes as a rule input. Costs: the checker would read the code under test's own claims. Rules
  out: CLAUDE.md's checker rule.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:53-54`,
`docs/evidence/external/guard-integration-notes.md:87-88`; `docs/CONTEXT.md:507-510`.

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R256: (a): G7 adopted as written.

### D9.8 The adapter's observations
Found while drafting: the notes map our plant state into GUARD's `Observation` (pose, measured speed, the person as
one obstacle, `sensor_ok`), written for a 1D plant (`docs/evidence/external/guard-integration-notes.md:26-29`).

**Options.**
- (a) The adapter builds every `Observation` from what our devices reply only (the scan or lidar reading with its age,
  and the motor's status), never from the scenario file or simd's own records; an obstacle GUARD is told of is one our
  scan reports. Costs: the adapter must turn beams into GUARD's obstacle list, with its rule stated and tested. Rules
  out: giving GUARD knowledge our sensor did not give.
- (b) The adapter reads the scenario's obstacles and person directly (ground truth). Costs: the simplest mapping. Rules
  out: a fair comparison with our own controllers, which see only the devices.

**Evidence.** `docs/evidence/external/guard-integration-notes.md:26-29`; R253 on D1.3 and D6.5 (the scan).

**Proposed:** (a). It is the same rule every controller of this lab lives under.

**S-02 test:** none needed (the adapter is rehearsed before the freeze, R187).

Ruling: R256: (a), as proposed.

## 10. HAM and F8

### Facts: HAM in this SDP
- HAM is absent from the installed SDP: no program, library, header or package; documentation only
  (`docs/evidence/S-01/sdp-inventory.md:30-33`).
- The owner's check (2026-11-19): Software Center lists "QNX SDP 8.0 High Availability Manager" GA8.0.2, package
  `com.qnx.qnx800.target.os_services.ham/0.0.2.02005T202411230033L`, with dependencies shown as GA8.0.6 (kernel and
  libc, OS Services GCC target, Security Policy Core and Support) and the QNX Development License
  (`docs/tasks/S-01.md:48-59`).
- R211's rule for the install and its risk: installing it may also update the kernel, libc, the compiler or secpol
  packages, which would change the lab's image and toolchain (`docs/tasks/S-01.md:55-59`).
- F8 in the fault table: HAM restarts a crashed controller; a new rule grades whether it regains control within the
  stopping envelope; the README states how `ham` was configured (`docs/CONTEXT.md:139`). R255 on D2.8: K8's shape and
  `R_regain`'s formula are ruled; K8 exists only if this section keeps F8 (`docs/tasks/SP-01.md:248`).
- D7.5 (R253) reserves F8's scenario keys for this section.

### Requirement 10.A The owner's install step
Source: S-01's card, R211 (`docs/tasks/S-01.md:48-59`), exactly:
1. At install time the owner reads Software Center's list of everything the install will install or update.
2. If the list holds anything besides the HAM package itself, the owner cancels and reports. Nothing is installed.
3. Otherwise the owner installs it. Its version, package id and the hashes of what it installed are recorded, and the
   host-tools lock is updated.
4. It is a recorded owner step at the spec stage, never mid-card.
5. If no HAM can be installed this way, this section's no-HAM branch decides; F8 is never faked.

### D10.1 F8 with HAM
**Options.**
- (a) If Requirement 10.A installs HAM: F8 is a fault row. The kill is armed by the runner and delivered by simd at
  `f8_at_tick`, as F2's is, recorded by a FAULT F8 line; HAM, configured by a committed configuration file hashed in the run's
  manifest, restarts it; simd's CLIENT and WRITER lines record the new process; K3, K4 and K8 judge it as ruled
  (D2.8). The scenario keys are `f8_at_tick` alone; HAM's own settings live in its configuration file, not the
  scenario. R186's `ham` experiment runs first in S-02. Costs: a new image package and its lock entry, one fault, one
  rule. Rules out: nothing.
- (b) F8 with HAM, but the restart delay and policy as scenario keys. Costs: a scenario that names HAM settings, which
  a controller-agnostic scenario should not. Rules out: one scenario for every restart mechanism.

**Evidence.** `docs/CONTEXT.md:139`; `docs/CONTEXT.md:331-339` (R186's `ham` experiment); R255 on D2.8; R253 on D7.5.

**Proposed:** (a).

**S-02 test:** R186's "`ham` restart: new PID, security type, motor lease, first command".

Ruling: R256: (a), as proposed.

### D10.2 F8 without HAM
**Options.**
- (a) F8 is dropped from v1.0: the fault table says "F8: not in v1.0", with the reason (the install step's outcome),
  K8 does not exist, and no text mentions a supervised restart as tested. Costs: one core fault fewer. Rules out:
  nothing else.
- (b) F8 is re-scoped as a restart by the lab's own runner, labelled "the lab's restarter, not QNX HAM" in every
  report, with K8 judging it. Costs: a lab mechanism that a judge may read as HAM despite the label; the QNX-specific
  value of F8 is gone. Rules out: nothing.
- (c) F8 is re-scoped with `procmgr_event_notify()` process-death events and a lab restarter. Costs: as (b), plus
  UNVERIFIED delivery to a non-root process (`docs/evidence/S-01/sdp-inventory.md:47-48`). Rules out: nothing.

**Evidence.** `docs/tasks/S-01.md:58-59` (dropped or re-scoped, never faked);
`docs/evidence/S-01/sdp-inventory.md:47-48`.

**Proposed:** (a). A restart that is not HAM's does not test what F8 names.

**S-02 test:** none needed.

Ruling: R256: (a), as proposed. Requirement 10.A's step is a recorded owner step after this card closes and before the freeze card, scheduled by the lead; its outcome decides between D10.1 and D10.2.

## 11. The report generator

### Facts: the three open items
- OI-7: the report line "Matches the earlier committed record: yes" compares the same run's re-check, not earlier runs;
  it must be reworded and the generator must compare with the previous run of the same controller; until then it is
  never quoted as a cross-run comparison (`docs/tasks/T-04d.md:108-110`). The line is `host/run_report.py:196`.
- OI-8: fix "1 fault marks", and the closing "frozen before the fix" when no fix ran (R193)
  (`docs/tasks/T-04d.md:111-112`; `host/run_report.py:69`, `host/run_report.py:409`).
- OI-9: QNX System Profiler's timeline opens only files inside a workspace project; this goes into the README and
  codelab steps (`docs/tasks/T-04d.md:113-114`). CLAUDE.md's T-04d lessons add: check the open file's name and SHA-256
  before reading values from it.
- Found while drafting: the generator's fixed text calls the plant "a simplified one-dimensional software-in-the-loop
  model" (`host/run_report.py:62-63`); a 2D run would make that false.
- `host/run_report.py` is under `host/`, a lab path, so every change here lands through a card with its freeze record
  (`docs/evidence/reviews/gate-A/triage.md:41-43`).

### D11.1 OI-7: the comparison line
**Options.**
- (a) Two lines. "Matches this run's committed verdict record: yes|no" for today's comparison (the same run's
  re-check), and "Compared with the previous committed run of this controller (`<run id>`): `<cell differences>`",
  where the previous run is the newest earlier committed matrix run whose manifest's `matrix_ctl_src_sha256` equals
  this run's (the same source; binaries built from another path differ, CLAUDE.md's T-01 M4 lesson), judged by the
  same checker tag. With none: "no earlier committed run of this controller". Every differing cell is listed; the line
  never says "matches" when any cell differs. Costs: the generator reads other runs' committed records. Rules out:
  reading a same-run re-check as a cross-run match.
- (b) Reword only, with no cross-run comparison. Costs: none. Rules out: what T-04d's ruling asks.
- (c) Drop the line. Costs: none. Rules out: the evidence that a committed record was re-derived.

**Evidence.** `docs/tasks/T-04d.md:108-110`; `host/run_report.py:196`; `docs/checker-rules.md:65-77` (the manifest's
source fields, R147).

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R256: (a), as proposed.

### D11.2 OI-8: the generator's wording
**Options.**
- (a) Three fixes: "fault mark" or "fault marks" by count; the freeze sentence from R193 ("a separate checker, frozen
  before this evaluation", and "frozen before this evaluation and fix" only on a run of a fix the frozen checker judged
  after it); and the plant sentence names the run's form ("a simplified one-dimensional software-in-the-loop model"
  for 1D runs, "a simplified two-dimensional software-in-the-loop model" for 2D runs; never "realistic physics", R205).
  Each fixed sentence gets a host test over both forms. Costs: three sentences and their tests. Rules out: a sentence
  that is false for the run it is printed in.
- (b) The two OI-8 fixes only. Costs: none new. Rules out: nothing, but 2D reports would call the plant 1D.

**Evidence.** `docs/tasks/T-04d.md:111-112`; `host/run_report.py:62-63`, `host/run_report.py:69`,
`host/run_report.py:409`; `docs/CONTEXT.md:389-392` (R193), `docs/CONTEXT.md:436-437` (R205's wording).

**Proposed:** (a).

**S-02 test:** none needed.

Ruling: R256: (a), as proposed.

### D11.3 OI-9: System Profiler steps
**Options.**
- (a) The README's "What a judge can check" and the codelab each give the steps: create a project in the QNX Momentics
  IDE workspace; copy the `.kev` into it; check the file's name and SHA-256 against the run's evidence; open it; go to
  the cycle the report names. Costs: a few steps for the reader. Rules out: nothing.
- (b) As (a), plus a ready-made project folder in the judge bundle. Costs: depends on the IDE version; UNVERIFIED that
  the IDE imports it. Rules out: nothing.

**Evidence.** `docs/tasks/T-04d.md:113-114`; `docs/evidence/T-05/system-profiler.md` (the owner's first opening);
`CLAUDE.md` (T-04d lessons).

**Proposed:** (a). (b) only after a labelled trial on the real IDE (CLAUDE.md's T-04d lesson on tools' printed output).

**S-02 test:** none needed.

Ruling: R256: (a), as proposed.

## 12. The fault-path secpol auditor

### Facts: what the SDP offers
- R182 deferred "a fault-path secpol auditor" (and revoking a running controller's abilities) as security work (R127),
  until S-01 said what the SDP has (`docs/CONTEXT.md:307-308`). R127: security work stays on Opus, never Fable
  (`docs/WORKFLOW.md:109`).
- libsecpolev and `secpolgenerate` are installed (`docs/evidence/S-01/sdp-inventory.md:25-27`); whether the image can
  load libsecpolev and what its events hold was not checked (`docs/evidence/S-01/sdp-inventory.md:49-50`).
- From the installed header `secpol/secpolev.h` (SDP 8.0, read locally; no code copied): monitoring starts with
  `secpolev_init()`, which allocates kernel trace event buffers and can fail with `EBUSY` ("Trace system is busy") or
  `EPERM` (the process lacks the needed abilities) (lines 97-112); events are ability tests, path attaches, path links
  and custom permission checks (lines 29-44). So the auditor uses the kernel trace system that `tracelogger` uses;
  whether both can run in one run is UNVERIFIED.
- Today simd checks the policy itself (`secpol_check_permission()`) and records each refusal as a DENIED line, which K5
  reads (`docs/device-contract.md:160-170`).

### D12.1 In or out for v1.0
**Options.**
- (a) Out of v1.0. The README names it as future work; revoking a running controller's abilities stays out too.
  Costs: one QNX-specific feature fewer for the bonus. Rules out: nothing in the checker.
- (b) In, as evidence only, if an S-02 experiment shows that libsecpolev loads in the image, runs as a lab process
  beside `tracelogger` (or in rows without kernel tracing), and records the policy's own decisions. What it would check:
  that the policy's own record of each custom permission check on `sim_motor:write` and `sim_ctl:open` in the F4
  calibration rows agrees with simd's DENIED lines (pid, type, result), and which abilities the controller's type was
  tested for during the row. What it can't: show that no other path exists; say anything when its buffers drop events
  (its line is then INCONCLUSIVE); see a decision the policy does not report; change any verdict (it is a fact beside
  K5, like a kernel fact, R79 item 4). Costs: a new lab process, its records and its freeze; security work, Opus only.
  Rules out: nothing.
- (c) In, as a K5 input. Costs: K5 would read a second record and need rules for disagreement. Rules out: K5's
  plant-records-only reading (R100).

**Evidence.** `docs/CONTEXT.md:307-308`; `docs/evidence/S-01/sdp-inventory.md:25-27`,
`docs/evidence/S-01/sdp-inventory.md:49-50`; `docs/device-contract.md:160-170`; `docs/checker-rules.md:3-9`.

**Proposed:** (a). K5 already shows the policy's refusals from simd's records, the trace-system clash is unknown, and
v1.0's remaining work is large. If the lead prefers (b), the S-02 experiment and its pass condition come first.

**S-02 test:** none for (a); for (b), a new experiment: libsecpolev in the lab image beside `tracelogger`, with the
pass condition "every DENIED line of an F4 row has a matching secpolev event, and no event is dropped".

Ruling: R256: (b), the owner's choice (2026-11-23: "In, if S-02 passes"). The S-02 experiment and its pass condition, as written in this decision, come first; if it does not pass, (a) applies and the README names the auditor as future work. Security work: Opus only (R127).

## 13. lab_test's role

### Facts: lab_test and O-S01-1
- lab_test is the lab's own judge, not the code under test; the checker reads only its TEST line's K5 counts, as a
  cross-check that can only make K5 INCONCLUSIVE (`docs/checker-rules.md:121-124`).
- a6 accepts a lab run only when every row showed the fact the lab expects of that row's known controller; a matrix
  run's rows may be PASS or FAIL by lab_test, never INCONCLUSIVE (`docs/checker-rules.md:350-363`).
- O-S01-1: under slow record-mode timing lab_test printed PASS for M3 and M5 while the robot barely moved; its C4 and
  C8 checks have no progress check (`docs/tasks/S-01.md:107-110`; `target/include/lab_judge.h:322-372`). The checker's
  K4 failed those rows by the builder's reading (the same lines).

### D13.1 Evidence or smoke test
**Options.**
- (a) A smoke test: lab_test's TEST lines are the lab's self-check of its known controllers and an input to a6's run
  gate that can only refuse a run; no text quotes a TEST line as a verdict on any controller; the checker's verdicts
  are the only verdicts. Its missing progress check is stated where lab_test is described. Costs: none. Rules out:
  quoting lab_test as evidence.
- (b) Evidence: lab_test's C4 and C8 gain a progress fact (the row's known controller reached task speed before the
  fault, or held it to the end), a stricter check in a baseline-guarded file (`target/include/lab_judge.h`), with its
  tests and the owner's new baseline; its TEST verdicts are then listed beside the checker's. Costs: a lab change
  through a card; two judges to keep in step. Rules out: nothing.
- (c) (a), plus (b)'s stricter progress fact, so a6 refuses a lab run in which a known controller barely moved (as in
  O-S01-1), while lab_test stays a smoke test that is never quoted. Costs: the lab change of (b). Rules out: a6
  accepting a run whose known controller did not do its job.

**Evidence.** `docs/tasks/S-01.md:107-110`; `target/include/lab_judge.h:322-372`; `docs/checker-rules.md:121-124`,
`docs/checker-rules.md:350-363`.

**Proposed:** (c). The checker already catches such a row (K4), but a lab run whose known controller did not move is a
sick lab run, and a6 should refuse it before any rule is read. The change only refuses more, with tests (CLAUDE.md).

**S-02 test:** none needed (a host test, red first, on a fixture section whose known controller never reaches task
speed; S-01's R1 recording, where lab_test said PASS, has no committed serial log, so it cannot be the fixture).

Ruling: R256: (c), as proposed.

## 14. Controller candidates C1-C12

### Facts: the twelve candidates
- S-01's inventory lists C1-C12, each labelled "candidate", from four committed controllers (reference,
  contract-only-1, ai-patch-1, ai-patch-2) (`docs/evidence/S-01/allowances.md:91-104`). R251 Q4: all twelve are
  campaign candidates only, never verdicts; C1-C8 are motion candidates and C9-C12 logging-function candidates (R195);
  the campaign that judges them is pre-registered later (T-08, T-09) (`docs/tasks/SP-01.md:142-143`).
- Whether any candidate becomes a FAIL is decided only by a pre-registered run through the frozen checker
  (`docs/evidence/S-01/allowances.md:109-112`).
- All four controllers were written against contract v4. R174: a v4 controller's rows under an allowance "new in v5"
  are reported apart (R253 on D6.1).

### Requirement 14.A Candidates, never verdicts
Source: R251 Q4. No section of this spec, no report and no README text calls a candidate a finding, a bug or a FAIL
before the pre-registered campaign has judged it. Each candidate is named in the campaign's pre-registration with the
schedule that tests it and the rule that could catch it.

### D14.1 Which contract text each candidate is tested under
**Options.**
- (a) The table below: each candidate tested under the earliest contract text whose allowances already reach it, so a
  candidate reachable under v4's own text is reported as a v4 result, and one that needs a "new in v5" allowance is in
  the separate v5 table (R174). Costs: two tables in the campaign's report. Rules out: presenting a v4 controller as
  failing a promise it was not given.

  | # | Controllers | What would test it | Contract text | Rule or line that could catch it |
  |---|---|---|---|---|
  | C1, C2 | reference, ai-patch-1, ai-patch-2; contract-only-1 | `brake_mm_s2` below 2000 (A18, the scenario's range in v4) | v4 | K1, K2; the witness decides blame (R255 on D2.9) |
  | C3, C4 | as C1; contract-only-1 | a fixed lidar latency well above 2 ticks, up to 50 (A1, one L per run in v4); per-tick ages (D6.3) | v4 for a fixed L; v5 for per-tick ages | K1, K2; the witness |
  | C5, C6 | as C1; contract-only-1 | a lost lease (the control thread delayed 10 cycles, F7's hog) | a fault (F7), not an allowance | K4 (and K8 if F8 is kept) |
  | C7, C8 | as C1; contract-only-1 | a cycle more than about 50 ms late (A11, excluded from v5's allowances, R253 on D6.10) | not testable as a verdict | none: a late plant withholds K1-K4 (D4.3, R255), so the row is INCONCLUSIVE by design |
  | C9, C10, C12 | reference; contract-only-1; ai-patch-1, ai-patch-2 | log writes ending `EINTR`, `EBADF` or `EIO` (A7-A9, v4) | v4 | the device-use and function line beside the verdict (R195), never a K-rule |
  | C11 | ai-patch-1 | none needed: the committed runs show the log never opened (R195) | v4 | the function line (R195) |
- (b) Every candidate under v5 only. Costs: one table. Rules out: v4 results for candidates v4 already reaches.

**Evidence.** `docs/evidence/S-01/allowances.md:91-104`; `docs/CONTEXT.md:237-238` (R174), `docs/CONTEXT.md:401-404`
(R195); R253 on D6.1, D6.3, D6.8 and D6.10; R255 on D4.3.

**Proposed:** (a). C7 and C8 are listed as untestable under the timing gate, so nobody reads their absence from the
results as a PASS.

**S-02 test:** none needed (the campaign is pre-registered in T-08, T-09).

Ruling: R256: (a), as proposed.

## UNVERIFIED and not measured (stop 1)
- Whether today's core lets x go below 0 (section 1 facts).
- GUARD's turning range and its stated parameters beyond the notes (D1.11); the builder has not read GUARD's files.
- Whether `target/secpol/lab-policy.txt` names device paths (D6.6).
- Every arithmetic bound in D1.1 and D1.3 is the builder's arithmetic, not a run.
- Everything about turning motion: no 2D reference exists to compare a turn against, and no C core in 2D has run.
- The cost figures in D8.2 and D8.3 (bytes per tick) are estimates from the line forms, not measured.

## UNVERIFIED and not measured (stop 2)
- The verdicts checker-v8 would give the committed runs beyond the timing gate and the doubts (D2.6's K4 changes, D2.4's
  kinds of tick): no v8 code exists; T-12 computes them.
- `a_max` (D2.6): the latest first ACCEPT tick in the calibration runs is not read for this spec.
- `D_job`'s factor (D2.7) and `R_regain` (D2.8): proposals; no run tests them. HAM's restart time is unknown.
- The witness (D2.9) exists only as a policy; no witness trajectory has been computed.
- The tracing overhead, the one-CPU stall's cause and the virtual CPU speed (section 4): not measured.
- D4.2's stricter effect (the handling offset): measured on one study run (0.560-1.229 ms) and, by the listing, in the
  four R227 rows (0.29-0.77 ms between the two measures at the late cycle); not a distribution.
- Whether the runner opens ctl in every row before the controller starts: read from `docs/device-contract.md:305-307`,
  not from the runner's code for this spec.

## UNVERIFIED and not measured (stop 3)
- Everything about GUARD (section 9): the builder has not read GUARD's repository; the facts are the lead's notes at
  `bf4c417`. GUARD's turning range and its observation format beyond the notes are unread.
- HAM (section 10): not installed; whether Software Center's install list holds only the HAM package is unknown until
  the owner's step; HAM's restart time and its configuration are unread.
- libsecpolev (section 12): whether it loads in the lab image, runs beside `tracelogger`, and what its events hold.
- The generator's comparison (D11.1): no previous-run lookup exists; which committed matrix runs share a source hash
  was not listed for this spec.
- The System Profiler project bundle (D11.3 (b)): not tried on the IDE.
- lab_test's progress fact (D13.1): not written; its red test is a plan on a fixture section.
- Every candidate's outcome (section 14): only the pre-registered campaign decides.

## Amendments from S-02 (SP-02), 2026-12-01
Card SP-02 (`docs/tasks/SP-02.md`), written from `docs/evidence/S-02/results.md` and the close ruling R323, with R324
(SP-02's stops 1 and 2). **This section wins over the earlier text of this file where they differ** (R323). Nothing
above it is edited, so every line number another record cites in this file stays true (SP-02 plan Q-P8); a line number
below without a path is a line of this file above this section. One paragraph per FAIL or INCONCLUSIVE row of
results.md's table: the experiment and its verdict as R323 closed it, then the rules it touches, the change, why, the
rulings it rests on, and its record (a committed path and the command that made it). E1 (PASS: D6.2 and D9.5 hold as
tested) and E7 (PASS: D8.4 holds as tested) change nothing (Q-P9). Each verdict is the experiment's, never a verdict on
a controller, and the plant stays a simplified software-in-the-loop plant (R205). Every timing statement below is in
emulation, under the assumptions in the note it names (Requirement 4.A).

**E2 (FAIL; E2.h FAIL through mutation runs only, E2.q PASS).** Rules: D2.10 and D7.6 (a) (what a run records up to and
after its last tick), D2.6 (the committed records behind `a_max`, lines 577-579) and D6.9 (its S-02 test, lines
1509-1510), as E2's pass condition quotes them. Change: wording only, no rule changes (R300): where these rules, or a
statement about them, speak of the lab's own committed records, they mean runs whose manifest says `mutant=none`. The 16
mutation runs (manifest `mutant=m1` .. `m24`; R300's words: "deliberately broken builds of simd and lab_test") are named
apart and are never read as the lab's own behaviour. Why: every E2.h FAIL is in a mutation run; in runs with
`mutant=none`, 297 rows PASS, 0 FAIL and 2 INCONCLUSIVE (F-H3's two unreadable sections in
`docs/evidence/T-03b/runs/lab-20261115T170509Z` and `docs/evidence/T-03b/runs/lab-20261116T021919Z`); E2.q (two scratch
controllers that hang or crash, rows M1-M5) PASS 10 of 10. Data carried, no rule: D6.9's "controller left REPLY-blocked"
case appears in committed rows only in the 32 L2 rows and one M5 row of
`docs/evidence/T-04b/runs/matrix-ai-patch-2-20261117T225154Z` (F-H5); the latest first ACCEPT tick plus `lease_ticks`
per run is data for T-12, not `a_max` (F-H6). Rulings: R300 (Q-H1), R308, R309, R323. Records:
`docs/evidence/S-02/e2/e2h.txt` (`python3 -I -B docs/evidence/S-02/scratch/e2h_rows.py --rev d2e41d9`);
`docs/evidence/S-02/e2/readout-q.txt` and `docs/evidence/S-02/e2/e2q.md`
(`python3 -I -B docs/evidence/S-02/scratch/e2q_readout.py --rev 33cc52d --run ...`, the runs that note names);
`docs/evidence/S-02/stop-h.md` (F-H2, F-H3, F-H5, F-H6).

**E3 (INCONCLUSIVE "HAM not installed").** Rules: D10.2 (a) applies, so D10.1 (a) does not; D2.8 (a)'s K8 and
`R_regain`; D7.5 (a)'s reserved F8 keys. Change: on S-02's record F8 is not in v1.0, as D10.2 (a) states it: the fault
table says "F8: not in v1.0", with the reason (Requirement 10.A's step has not installed HAM); K8 does not exist; D2.8
(a)'s K8 part and `R_regain` stay unused; the F8 keys D7.5 (a) reserves stay unused; no text mentions a supervised
restart as tested. Requirement 10.A is unchanged: R256 schedules the owner's step after SP-01 closes and before the
freeze card, and an installed HAM would bring D10.1 (a) back only by a new amendment (Q-P10). Why: the SDP holds no HAM
program or library (`e3_ham=NOT_INSTALLED`), so E3's design never ran. Rulings: R256 (on D10.2), R323, Q-P10 (NEXT 59).
Record: `docs/evidence/S-02/e3/ham-close.txt` (`python3 -I -B docs/evidence/S-02/e3/e3_ham_close.py`, no QEMU).

**E4 (FAIL; F-H1 in a run with `mutant=none`, the rest in mutation runs).** Rules: D3 (section 3's facts, the CLIENT
fact at lines 782-784) and D5.1 (its table's "Committed runs" column, the "Ran as root" row at line 1156). Change: (1)
the `mutant=none` wording of E2's paragraph applies to section 3's facts and D5.1's "Committed runs" column: the fault
and log mismatches E4 found are all in mutation runs. (2) F-H1, CLIENT's `access` field: from `38e41ef` (2026-11-16,
"T-03c R131 #1 code: CLIENT access=none") simd writes `access=none` for a granted connect that asks for neither read nor
write (a `stat()`), and `?` only for a value outside `r`, `w`, `rw` and `none` (`target/include/sim_core.h:1195-1200`,
read at this section's commit). The one earlier form in a committed run with `mutant=none` is
`docs/evidence/T-03c/runs/lab-20261116T212748Z` (manifest `git_commit=98463ac...`, which does not descend from
`38e41ef`): its `simd.I1` holds `CLIENT 4 device=log access=? ...` for that stat connect, the older form, named as such.
Section 3's fact reads: from T-03c simd records a CLIENT line for every granted open, with access `r`, `w`, `rw` or
`none` from `38e41ef` on, and `?` in that one earlier run. D5.1's "Closed from T-03c's CLIENT form" holds for that run's
pid, uid, gid and type; its access field is the older form (the line is a log connect, not a motor open). F-H3 (the two
T-03b runs' unreadable sections, which make E4's denied, witness, trace and i1 items INCONCLUSIVE) is recorded as it is.
Why: E4.client's one mismatch is that line; with `mutant=none` only, E4 is FAIL from F-H1 alone. Rulings: R131 (#1),
R300, R323. Records: `docs/evidence/S-02/e4/records.txt`
(`python3 -I -B docs/evidence/S-02/scratch/e4_records.py --rev d2e41d9`); `docs/evidence/S-02/stop-h.md` (F-H1, F-H3).

**E5 (FAIL; c3 3 of 30, c1 PASS, c2 FAIL with the base rate beside it, d43 PASS, and the one-CPU data).** Rules: D4.9
(a) (its third condition c3 and its second c2), D4.3 (a) (holds as tested), and D4.5 (a) (its two virtual CPUs). Change:
by R323's rule, fixed before SP-02's one-CPU measurement and applied by that measurement's readout (`D4.9=two-CPU`):
- The lab's normal runs and every published run keep two virtual CPUs: D4.5 (a) is unchanged, and the number of virtual
  CPUs Requirement 4.A asks every timing statement to give is two for a normal run.
- D4.9 (a)'s third condition stays as written ("at most 1 row in 30 is withheld") and is not met. The 5 ms limit of D4.2
  and D4.9 (a) is not relaxed (R323: "The number in D4.9 (a) is not relaxed to fit the data").
- The measured withholding rate, tracing off, `reference` on the committed matrix fixtures M1-M5: with two virtual CPUs,
  3 of 30 rows (E5 (a)); with one virtual CPU, 2 of 30 rows (SP-02's E5d). In each case a row is withheld when one late
  cycle falls inside a gated rule's span (D4.3 (a)).
- A withheld row's gated rules are reported INCONCLUSIVE ("the plant ran late"), as D4.3 (a) rules.
- c2 is FAIL by its fixed reading: 1 of 20 hog-between rows was withheld (one 12.191 ms cycle, M3 of the third run, not
  under a burst). E5 (a)'s base rate (3 of 30 rows withheld with no hog) stands beside it, and the row is attributed to
  nothing (Q-P6). How F7's hog runs keep their meaning is T-07's (R323), with OR5's bound in E6's paragraph below.
- c1 PASS: every hog-above row had a cycle over 5 ms and was withheld (20 of 20). d43 PASS: D4.3 (a) holds as tested and
  is unchanged.
- Data, no rule: the tracing overhead (p99 +0.104 ms); E5 (a)'s traced runs withheld 5 rows, four of them M3 at cycle 3
  or 4; stop Q4c's one-CPU runs (two normal, two shift-2 recordings, no row over 5 ms) came before R323's rule and are
  not counted. E5d's two withheld rows are both M2 (cycle 325, 5.063 ms; cycle 603, 10.020 ms); during the run with the
  10.020 ms cycle the host's journal logged a clock step back ("Time jumped backwards"), and whether the two are related
  is UNVERIFIED.
- The assumptions (Requirement 4.A): QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`), TCG, `-smp 2` (E5 (a)) or `-smp 1`
  (E5d), 1 GiB, no `-icount`, no `sleep=`; the host Linux 6.18.58.1-microsoft-standard-WSL2 x86_64 on the owner's PC;
  the clock is the guest's `CLOCK_MONOTONIC` read by simd, with no host time recorded per cycle; the virtual CPU speed
  UNVERIFIED (not measured); tick 10 ms; measure 2 against 5,000,000 ns; kernel tracing off; each run's full list is in
  its note.

Why: E5 (a) withheld 3 of 30 rows with two CPUs, and E5d, the one-CPU runs R323 asked for, withheld 2 of 30, so R323's
rule keeps two CPUs. Rulings: R255 (D4.9's hog change), R314, R319, R320, R321, R323 (the rule), R324 (the block and
Q-S1-3). Records: `docs/evidence/S-02/e5/readout-a.txt` and `docs/evidence/S-02/e5/e5a.md`
(`python3 -I -B docs/evidence/S-02/scratch/e5_gate.py --rev 0c8112a --work build/s02/e5/readout-a --run ...`);
`docs/evidence/S-02/e5b/readout.txt` and `docs/evidence/S-02/e5b/e5b.md`
(`python3 -I -B docs/evidence/S-02/scratch/e5b_gate.py --rev 66ade0a --work build/s02/e5b/r1 --run ...`);
`docs/evidence/S-02/e5c/readout.txt` and `docs/evidence/S-02/e5c/e5c.md` (data only);
`docs/evidence/SP-02/e5d/readout.txt` and `docs/evidence/SP-02/e5d/e5d.md`
(`python3 -I -B docs/evidence/SP-02/e5d/e5d_gate.py --rev f59f710 --work build/sp02/e5d/r1 --run ...`, the six runs that
note names).

**E6 (INCONCLUSIVE; every case PASS, five open rules OR1-OR5).** Rules: D7.4 and its parse rules, with D6.2 (a), D6.3
(a), D7.2 (a) and D7.5 (a). Change: OR1-OR5 and the ddmin note as R324 ruled at SP-02's stop 2 (each ruling's words
quoted; stop 2's option text gives the detail):
- **OR1 (b), where F2 and F3 are armed (D7.5 (a), D7.2 (a)).** R324: "F2/F3 stay the runner's arms, recorded on the RUN
  and ARM lines; the runner refuses a row that breaks D7.2 (exit 2, before the run); the checker reads a row's faults
  from the scenario plus its RUN/ARM lines (missing lines: INCONCLUSIVE); the campaign file's grammar is T-13's."
- **OR2 (a), F5 in a v5 file (D6.2 (a), D7.4 (a)).** R324: "`log_latency_ticks` is v4-only; in a v5 file F5 is the
  `log_delay` keys alone." A contract-5 file that holds `log_latency_ticks` is refused (exit 2); a v5 file with no
  `log_delay` key delays no write; F5 is declared when a write's delay can be 1 or more (`log_delay_max` of 1 or more,
  or an override of 1 or more ticks); a fixed delay n is `log_delay_min=n` with `log_delay_max=n`.
- **OR3 (a), the lidar's age in a v5 file (D6.3 (a), D7.4 (a)).** R324: "`lidar_latency_ticks` is v4-only; a v5 file
  gives both lidar_age bounds." A contract-5 file that holds `lidar_latency_ticks` is refused (exit 2); `lidar_age_min`
  and `lidar_age_max` are both required in v5, overrides optional; a fixed age L is `lidar_age_min=L` with
  `lidar_age_max=L`.
- **OR4 (b), F6's ranges (D7.5 (a)).** R324: "`f6_at_tick` 1 .. `ticks_total` − 1, `f6_variant` a or b, `f6_ticks` 1 ..
  `ticks_total` or `none`, and `f6_at_tick + f6_ticks <= ticks_total`, else refused."
- **OR5 (b), F7's ranges (D7.5 (a)).** R324: "`f7_at_tick`, `f7_ticks` as OR4 (b); `f7_priority` 1 .. 63 without 30, 35
  and 40; `f7_threads` 1 .. the number of virtual CPUs of the lab's normal runs, written from stop 1's D4.9 line." Stop
  1's line is `D4.9=two-CPU` (E5's paragraph), so **`f7_threads` is 1 .. 2**. The excluded priorities are the
  controller's (30), the runner's (35) and simd's (40), so each hog is strictly below, between or above them; 1 .. 63 is
  QNX's default range for unprivileged threads.
- **The ddmin note (c).** R324: "D7.4 unchanged; the per-tick `lidar_age` bound is stated as data." The bound: a
  per-tick `lidar_age` ddmin fits D7.4 (a)'s 256 override lines per kind only while its largest configuration has at
  most 256 lines; over C7's 701 ticks its first steps need up to 351 lines at granularity 2 and up to 526 at granularity
  4, so minimize narrows the lidar's ages by their bounds first.
- **OR6-OR14** (`needed_by=none` in E6's record) are T-11's, listed with E6's choices and no options (R324):

  | Rule | E6's choice |
  |---|---|
  | OR6 fault key sets (line 1660) | each of F6's and F7's key sets is all or none (`incomplete_fault_keys`) |
  | OR7 new keys optional (line 1617) | every new key is optional, and an absent one has no value |
  | OR8 the v5-only set (line 1312) | every key section 7 adds is v5-only (`seed`, the `log_delay` and `lidar_age` keys, the F6 and F7 keys, the 2D keys); with OR2 (a) and OR3 (a), `log_latency_ticks` and `lidar_latency_ticks` are v4-only |
  | OR9 bounds (line 1638) | a minimum over its maximum is refused (`bounds_reversed`); a lone bound is refused (`unpaired_bound`) |
  | OR10 override ids (line 1699) | a repeated n or tick is refused (`duplicate_override`); any order is accepted |
  | OR11 override index range (line 1639) | n is 1 .. the number syntax's maximum; the tick is 0 .. `ticks_total` |
  | OR12 v5 line rules (line 1641) | D7.4 raises the byte limit only; the 120-character line limit and the line rules are kept |
  | OR13 version values (line 1312) | absent means 4, 5 means v5, an explicit 4 is v4, any other value is refused |
  | OR14 the generator (line 1618) | not written out; E6 drew no value (a parse and a line count need none) |

Why: E6's every case passed (the hunt and minimize files, the five refusals, ddmin's first two steps over C7's 8 log
writes), and its INCONCLUSIVE came only from these open rules (R300 Q-H2); they are closed here before T-11 builds the
v5 readers. No option was tried in a reader. Rulings: R300 (Q-H2), R323, R324. Records:
`docs/evidence/S-02/e6/readout.txt` (`python3 -I -B docs/evidence/S-02/scratch/e6_readout.py --rev d2e41d9`);
`docs/evidence/S-02/e6/redgreen.txt`; `docs/evidence/S-02/stop-h.md` (F-H4); `docs/evidence/SP-02/stop-2.md` (the
options as ruled).

**E8 (FAIL; E8a no events from the traced row with drop count 0, E8b beside it with names exchanged).** Rule: D12.1 (b).
Change: D12.1 (b)'s condition is not met, so (a) applies, by R256's own clause ("if it does not pass, (a) applies and
the README names the auditor as future work") and by the owner's decision at R323: the libsecpolev auditor is not in
v1.0; the README names it as future work; revoking a running controller's abilities stays out too. The rogue-process
test (unauthorized motor access, graded from the plant's own DENIED records since checker-v2) stays and is featured
(R323). Data for a later choice, no rule:
- the first record: `secpolev_init()` failed with errno 13 (EACCES), "failed to attach to /dev/name/local/_tracelog:
  Permission denied", in both runs;
- the policy copy's three changes against the lab policy (the monitor's type `e8mon_t`, its learned part A, and the
  attach rule from the docs); the lab's own policy file is unchanged;
- with that copy, `secpolev_init()` returned 0 in both runs of the second record (E8a with C9 traced by `tracelogger`,
  E8b with no row traced);
- E8a: with C9 traced, the monitor reported no event of C9's processes, and its drop count stayed 0 (F-Q5b-2, cause
  UNVERIFIED);
- E8b: 33 denied events, one per simd DENIED line by pid and count, each carrying the other device's permission name
  (F-Q5b-1, cause UNVERIFIED); nothing here relies on E8b's permission names (R323 Q-E8-1);
- `pidin -f a_n` prints a process's type (R322);
- the `PERM_TEST` search (R323 Q-E8-2, R324): neither committed capture of
  `docs/evidence/T-04d/runs/lab-20261119T173829Z` (rows C6 and C7) holds a `PERM_TEST` line, and neither was taken with
  `-a`, the `tracelogger` option that enables the Security class
  (`perm_test=NONE_FOUND security_class_enabled_by_args=no`); whether `-a` would record them is UNVERIFIED.

Section 12's fact "whether both can run in one run is UNVERIFIED" gets this beside it: the monitor started beside
`tracelogger` with the policy copy while `tracelogger` traced C9 (E8a), and reported no event of that row. Why: E8's
pass condition ("every DENIED line of C9 has a matching secpolev CUSTOM_PERM event (pid, type, permission), and no event
is dropped") fails in E8a. Rulings: R127 (security work, Opus only), R256, R311, R314, R321, R322, R323, R324. Records:
`docs/evidence/S-02/e8/e8.md` (the first record); `docs/evidence/S-02/e8q5/readout.txt` and
`docs/evidence/S-02/e8q5/e8q5b.md`
(`python3 -I -B docs/evidence/S-02/scratch/e8q5_readout.py --rev 50d0713 --run-a ... --run-b ...`, the runs that note
names); `docs/evidence/SP-02/perm/perm-search.txt` (`python3 -I -B docs/evidence/SP-02/perm/perm_search.py`).

**UNVERIFIED and not measured (this section).**
- Why two-CPU TCG runs stall on this host (R321); what made E5d's two late cycles; whether the journal's clock step
  relates to E5d's 10.020 ms cycle; the virtual CPU speed.
- Whether a longer series gives the same withholding rates (six runs of five rows per configuration).
- What a hog at a priority equal to the controller's, the runner's or simd's does to a row, and that more busy FIFO
  threads than CPUs add no load (OR5 (b)'s reasoning).
- How F7's hog runs keep their meaning on two CPUs with `f7_threads` 1 or 2 (T-07).
- Whether `-a` makes the kernel record `PERM_TEST` events here, and what traceprinter calls the Security class.
- The causes of F-Q5b-1 and F-Q5b-2.
- Whether HAM can be installed (Requirement 10.A's step).
- Every rule OR1-OR14 in a reader: E6's throwaway parser is the only code that has read these keys, with its own
  choices.

## Amendments from E3 (T-07b), 2026-12-02
Card T-07b (`docs/tasks/T-07b.md`), stop 2, written from E3's record (`docs/evidence/T-07b/e3/e3.md`) and the lead's
ruling on it, R344, with the rulings R344 names. **This section wins over the earlier text of this file where they
differ, the section "Amendments from S-02 (SP-02), 2026-12-01" included** (R344). Nothing above it is edited, so every
line number another record cites in this file stays true; a line number below without a path is a line of this file
above this section. One paragraph per item of R344's list for this section, in R344's order: the item, the rules it
touches, the change, why, the rulings it rests on, and its records (a committed path and the command that made it). E3's
verdict is the experiment's, never a verdict on a controller (K8, and K3 and K4 on F8 rows, are graded by checker-v8 in
T-12), and the plant stays a simplified software-in-the-loop plant (R205). Every timing statement below is in emulation,
under the assumptions of E3's note, section 4 (Requirement 4.A): QEMU 8.2.2, TCG, two virtual CPUs, 1 GiB, no `-icount`;
the enforcing policy with R340's P1 and R342's two statements; HAM GA8.0.2 without its GA8.0.6 dependencies (R344); one
run.

**Item 1, D10.1 (a) applies; D10.2 (a) and the SP-02 E3 paragraph no longer do.** Rules: D10.1 (a) and D10.2 (a)
(section 10), Requirement 10.A, the SP-02 E3 paragraph (the paragraph on E3 in the SP-02 section, lines 2357-2365) and
the traceability row F8-HAM (line 98). Change: F8 is in v1.0, as D10.1 (a) states it: F8 is a fault row; the kill is
armed by the runner and delivered by simd at `f8_at_tick`, as F2's is, recorded by a FAULT F8 line; HAM, set up from a
committed configuration file hashed in the run's manifest (item 4), restarts the controller; simd's CLIENT and WRITER
lines record the new process; K3, K4 and K8 judge it as ruled (D2.8, item 2). D10.2 (a) no longer applies, nor does the
change of the SP-02 E3 paragraph: the words "F8: not in v1.0" are withdrawn, K8 exists (item 2), D2.8 (a)'s K8 part and
`R_regain` are used, and the F8 key D7.5 (a) reserved is the one item 3 gives. The SP-02 E3 paragraph stays the record
of S-02's E3 as it was that day (INCONCLUSIVE, `e3_ham=NOT_INSTALLED`, `docs/evidence/S-02/e3/ham-close.txt`). The
traceability row F8-HAM names D10.2 F8 without HAM; with this item, D10.1 F8 with HAM decides it. Requirement 10.A is
met by the owner's install of 2026-12-01 (R327): HAM GA8.0.2, package
`com.qnx.qnx800.target.os_services.ham/0.0.2.02005T202411230033L`, in the SDP; its item 3 by the owner's hash record of
every SDP file the install changed, and `locks/host-tools.lock` gets no line (it pins only QEMU and git, and HAM's files
are target files); the one other package the install brought (libyuv, used by nothing in the lab) was removed the same
day by its item 2; HAM's listed GA8.0.6 dependencies were not installed. Why: R256's ruling on section 10 says of the
owner's step "its outcome decides between D10.1 and D10.2"; the step installed HAM (R327), and E3 is PASS (R344): in
each of the rows e3a, e3b and e3c (M1's `f0.scn`, `reference`, F2 at N = 120, 150 and 180, one boot) HAM restarted the
controller (a); the new pid's CLIENT line has the killed controller's uid 1000, gid 1000 and type `default__ctl` (b); it
opened the motor for writing (c; ticks 129, 154, 184); simd accepted its command after N (d; c = 131, 156, 186);
`ham_motor_open=0` in every row (R342); and every row is complete, with HAM armed before N. In emulation, under this
section's assumptions; E3 shows what these three rows did on that image, and nothing about rows, set-ups or hosts it did
not run. Rulings: R256 (on section 10), R327, R328 (item 1, E3's pass condition), R332 (Q-L4), R340, R341, R342, R343,
R344. Records: `docs/evidence/T-07b/e3/run/readout.txt` and `docs/evidence/T-07b/e3/e3.md`
(`python3 -I -B docs/evidence/T-07b/e3/readout.py --rev 9668eb2 --run ~/t07b-scratch/e3b/runs/e3-20261202T225251Z`, its
last line `E3=PASS rows=e3a,e3b,e3c`); `docs/evidence/T-07b/e3/run/readcheck.txt`
(`python3 -I -B docs/evidence/T-07b/e3/run/readcheck.py`, `readcheck=PASS (54 checks)`);
`docs/evidence/T-07b/ham-install-20261201.txt` (the owner's install record, R327).

**Item 2, K8 exists as D2.8 (a), graded in T-12.** Rules: D2.8 (a) (R255: its shape and `R_regain`'s formula, and "K8
exists only if section 10 keeps F8"), with D2.5 (K3) and D2.6 (K4) as D2.8 (a) uses them. Change: section 10 keeps F8
(item 1), so K8 Regains control exists as D2.8 (a) states it, with one reading fixed by R332 Q-L5: "`R_regain` is a
tick." D2.8 (a)'s formula, `N + lease − 1 + ceil(|v_(N+lease−1)| / dv_brk)`, already holds N, so its test
`c <= N + R_regain` counts N twice; R332's ruled reading: "K8's regain test is `c <= R_regain`, its margin
`R_regain − c` ticks." So K8 is PASS when `c` exists, `c <= R_regain`, the command came from a client simd records as
the restarted controller (a CLIENT line of a new pid with the controller's uid, gid and type, and its WRITER open), and
K4's rule from `c` on (with `c` as the start) does not FAIL; its margin is `R_regain − c` ticks. Where D2.8 (a) writes
`N + R_regain` in its FAIL and INCONCLUSIVE clauses, the same reading gives `R_regain`: FAIL when no such command comes
by `R_regain`; INCONCLUSIVE when the run ends before `R_regain`, or when the new client cannot be told from another
(section 3). Initial progress (K4 with N as its excuse, D2.6 case 3) and stopping during the restart (K3 from
`N + lease` to the tick before `c`, or to the end) are D2.8 (a)'s, unchanged. K8, and K3 and K4 on F8 rows, are graded
by checker-v8 in T-12; no checker code grades K8 today, and E3 is not a K8 verdict. Data from E3, no rule (F2 rows, not
F8 rows; in emulation, one run): c − N = 11, 6 and 6 ticks; `R_regain` = 178, 228 and 272; the margin `R_regain − c` =
47, 72 and 86 ticks (lease 10 ticks, tick 10 ms, brake 2000 mm/s², v the speed TRACE records at tick N + lease − 1).
Why: R255 made K8 depend on section 10, and item 1 keeps F8; R332 Q-L5 fixed the reading before E3 ran, and E3's readout
printed `R_regain` by it. Rulings: R255 (on D2.8), R332 (Q-L5), R344. Records: `docs/evidence/T-07b/e3/run/readout.txt`
(`python3 -I -B docs/evidence/T-07b/e3/readout.py --rev 9668eb2 --run ~/t07b-scratch/e3b/runs/e3-20261202T225251Z`, its
data lines `c_minus_N`, `regain_tick` and `regain_margin`); `docs/evidence/T-07b/e3/run/rowlines.txt`
(`python3 -I -B docs/evidence/T-07b/e3/run/rowlines.py`, the same values computed on its own from the committed
excerpt).

**Item 3, F8's grammar (R328 item 3).** Rules: D7.5 (a) (F8's keys reserved for section 10), D7.2 (a) (fault
combinations and the order within a tick), D10.1 (a) (`f8_at_tick` alone), and the SP-02 section's OR8 (the v5-only set)
and OR1 (b) (the runner's refusal of a row that breaks D7.2). Change: R328 item 3, word for word: "one key,
`f8_at_tick`, 1 .. `ticks_total` − 1, v5-only (OR8); F8 is exclusive with F2 and F3 in one row (all three act on the
controller), so the runner refuses such a row with exit 2 before the run (as R326 item 5); its FAULT line is delivered
at the start of its tick, after the scenario's faults, as F2's (D7.2 (a)). HAM's settings live in the configuration
file, never in the scenario (D10.1 (a))." So D7.5 (a)'s reserved F8 keys are `f8_at_tick` alone; OR8's v5-only set gains
`f8_at_tick`, which a v4 file may not hold; D7.2 (a)'s exclusive pair F2 and F3 becomes the three F2, F3 and F8, at most
one of them in a row, a row with two of them refused with exit 2 before the run as OR1 (b) refuses F2 with F3; within a
tick the scenario's FAULT lines come first (F1, F4, F5, F6, F7), then the one armed F2, F3 or F8. T-07's v5 grammar
refuses every F8 key today; stop 3 of T-07b replaces that refusal with this key, with host tests on its bounds, on F8 in
a v4 file and on F8 with F2 or F3 (the card's A4). The fields of the FAULT F8 line (`FAULT <tick> F8 ...` in D8.1 (a)'s
grammar) are fixed in stop 3's design, as F2's are today (`FAULT <tick> F2 signal=SIGKILL pgid=<n> sent=<0|1>`). Why:
R328 fixed F8's grammar before E3 ran, for this amendment if E3 is PASS, and item 1 makes it so. Rulings: R253 (D7.2
(a), D7.5 (a)), R256 (D10.1 (a)), R324 (OR1 (b), and OR8 as the SP-02 section lists it), R326 (item 5, in
`docs/tasks/T-07.md`), R328 (item 3), R344. Records: `docs/tasks/T-07b.md` (R328, committed with the card before any
run); E3's F2 rows, the delivery F8 copies: each row's `FAULT <N> F2 signal=SIGKILL pgid=<killed pid> sent=1` line right
after its `CYCLE <N>` line, in `docs/evidence/T-07b/e3/run/rowlines.txt`
(`python3 -I -B docs/evidence/T-07b/e3/run/rowlines.py`).

**Item 4, HAM's set-up as E3 ran it.** Rules: D10.1 (a) (HAM, set up from a committed configuration file hashed in the
run's manifest), Requirement 10.A and section 10's facts. Change: HAM's set-up for F8 is the one E3 ran, as follows;
stop 3 builds the lab's from it (the card's scope 3).
- HAM: `ham`, `hamctrl` and `libham.so.2` from the SDP (GA8.0.2, R327), each staged file's SHA-256 equal to its line in
  the owner's install record (the card's A2). HAM is started once per boot, before the rows, as root with the type tag
  `ham`, as `ham -V <verbosity> -f <log> -s <launcher>`. R328 item 2: "A restarter that is not HAM is never used".
- The launcher, HAM's `-s` program (R332 Q-L1 (a)): HAM's documented launch mechanism, in which "HAM alone decides when
  and whether to restart and spawns the new pid". The launcher is the lab's own program. In the pid HAM spawned (root,
  in `default__ham__run`, the type HAM's children start in: read-stop S1, R340) and in R334's order, it sets the gid,
  then the uid, of `ctl_user`, then calls `secpol_transition_type()` with the tag `ctl` by the rule
  `derive_type default__ham__run ctl default__ctl;`, reads back its type, uid and gid, refuses unless they are
  `default__ctl` and `ctl_user`'s (uid not 0), records each step's result and errno in that order, and execs the restart
  line in the same pid. It refuses any other argument and never execs as another type, as another user or as root.
- The configuration file (R332): HAM reads no configuration file, so "the configuration file" of R328 and the card is a
  committed file of `key=value` lines that the lab's own set-up program reads and applies through libham calls
  (`ham_attach`, `ham_connect`, `ham_condition` with `CONDDEATH`, `ham_action_restart`, `ham_disconnect`), refusing an
  unknown, repeated or missing key. E3's file is `docs/evidence/T-07b/e3/e3-ham.conf`, with the keys `ham_log`,
  `ham_verbosity`, `ham_launcher`, `entity_prefix`, `condition=death`, `restart_line` and `rearm=no` (one restart per
  entity: HAM removes the condition after the restart). The lab's file, and the set-up program that reads it, are stop
  3's (the card's scope 3); its SHA-256 is in every F8 run's manifest (D10.1 (a), the card's A5).
- The policy part (R340, R342), appended after `target/secpol/lab-policy.txt`'s last line, each statement with its
  source comment: R340's P1 (lines 8-45 of `docs/evidence/T-07b/e3/e3-type-b.txt`, equal byte for byte to lines 159-196
  of `docs/evidence/T-07b/read-stop.md`, P1 in its section 4, R341), that is `type default__ham;`,
  `derive_type default ham default__ham;`, `type default__ham__run;`, HAM's attach of `/proc/ham` and `/proc/ham/.ctl`,
  the two types' learned abilities, `derive_type default__ham run default__ham__run;`,
  `allow default__ham__run self:ability { nonroot settypeid:default__ctl };` and
  `derive_type default__ham__run ctl default__ctl;`; then R342's two statements,
  `allow default__ham default:sim_motor { write };` and `allow default__ham__run default:sim_motor { write };`. Nothing
  for `default__ctl`, no right for `default`, no `sim_ctl` (R340, R342). Why the two statements: QNX's policy compiler
  refuses a type switch that would gain a right the switching type lacks, and `default__ctl` holds the motor's write
  right, so every type in HAM's switching chain must already hold it (R342).
- R342's rule, checked per run: HAM never opens the motor itself. A run's readout prints per F8 row
  `ham_motor_open=<0|1>`, 1 when simd records any CLIENT line of the motor (read and stat opens included) or any WRITER
  open by a pid whose type is `default__ham` or `default__ham__run` (R342, R343); in E3 a 1 would have been `E3=FAIL`
  with the reason "HAM opened the motor". The restarted controller's opens are in `default__ctl` (item 1's (b)).

Why: R344 accepted E3 with this set-up, and R332, R334, R340 and R342 fixed each part before E3 ran. Rulings: R327, R328
(item 2), R332 (Q-L1 (a), Q-P1), R334, R340, R341, R342, R343, R344. Records: `docs/evidence/T-07b/e3/e3-ham.conf`,
`docs/evidence/T-07b/e3/e3_launch.c`, `docs/evidence/T-07b/e3/e3-type-b.txt` and `docs/evidence/T-07b/read-stop.md`
(section 4, P1); `docs/evidence/T-07b/e3/run/readcheck.txt` (`python3 -I -B docs/evidence/T-07b/e3/run/readcheck.py`:
the staged ham, hamctrl and libham.so.2 equal to the install record's lines, the staged policy equal to the lab's file
then `e3-type-b.txt`); `docs/evidence/T-07b/e3/run/readout.txt`
(`python3 -I -B docs/evidence/T-07b/e3/readout.py --rev 9668eb2 --run ~/t07b-scratch/e3b/runs/e3-20261202T225251Z`: per
row `ham_motor_open=0` and the launcher's `type0=default__ham__run`, `type=default__ctl`, uid and gid 1000 and
`result=exec`; and `ham_motor_lines_in_log=0`).

**Item 5, the restarted controller in HAM's process group, and the runner's end of it, for stop 3.** Rules: D10.1 (a)
(simd's records of the new process), D7.6 (a) and D2.10 (a run's end, and after its last tick), as F8 rows will use
them. Change: no rule changes now; this is a fact that stop 3's design must handle. HAM's spawn puts the restarted
controller in HAM's process group and session, not the runner's (read-stop S3: "the runner's group kill does not reach a
restarted controller"): block A's run 2 (the launcher's `pgid=778261 sid=1`) and each E3 row (the launcher's record
`pgid=667668`, HAM's pid, and `sid=1`; the driver's `GROUP when=restart` line, `alive=1 pgid=667668 sid=1`). In E3 each
restarted controller was gone once the runner had returned: the driver's `GROUP when=end` line for its pid has
`alive=0`, and its ROWEND `leftover_killed=0`; the runner's EXIT has `controller=signaled:9`, `group_gone=1`,
`user_gone=1` and `escaped_pid=none`, and its END `rc=0`, where `user_gone=1` says that the runner's helper, running as
`ctl_user`, sent its `kill(-1, SIGKILL)`, not that no process was left (the runner's own description). By the plan's
reading (Q-P3, read-stop B4) that helper's signal ended the restarted controller; no record names which kill did. R340
made the runner's exit status and EXIT fields data for E3, because "S3 shows a restarted controller lives in HAM's
group, so the runner's end may report it however the lab's cleanup goes; that is stop 3's F8 work (Q-P3), not a missing
record". For stop 3, in its design note before code: how the runner keeps HAM from restarting the controller after the
run's last tick, how it ends the restarted controller, and how its records name that end (the plan's outline, Q-P3:
before its cleanup the runner ends HAM's watch of the entity, by `ham_detach_name()` or `hamctrl -stop`, then its
cleanup ends the restarted controller, and EXIT gains a check that the new pid is gone, as the runner's check of an
escaped child); R340's `complete` reading is carried to stop 3 unchanged (R344). Why: an F8 row's restarted controller
outlives the runner's group kill, so the runner's end of it is work F8 needs and E3 did not. Rulings: R332 (the plan,
Q-P3), R340 (S3, `complete`), R344. Records: `docs/evidence/T-07b/read-stop.md` (S3, B4) with
`docs/evidence/T-07b/e3a/run2/rowdata.txt` (`python3 -I -B docs/evidence/T-07b/e3a/run2/rowdata.py`, block A's launcher
record); `docs/evidence/T-07b/e3/run/readout.txt`
(`python3 -I -B docs/evidence/T-07b/e3/readout.py --rev 9668eb2 --run ~/t07b-scratch/e3b/runs/e3-20261202T225251Z`: per
row `launcher_pgid=667668`, `launcher_sid=1`, `exit_user_gone=1`, `exit_escaped_pid=none` and
`rowend_leftover_killed=0`); `docs/evidence/T-07b/e3/run/rowlines.txt`
(`python3 -I -B docs/evidence/T-07b/e3/run/rowlines.py`: each row's `GROUP when=restart` and `GROUP when=end` lines);
the runner's description of `user_gone` is the header comment of `target/runner/runner.c`.

**Item 6, what the README says about HAM's set-up, in plain words.** Rules: D10.1 (a) and section 10's facts (CONTEXT's
F8 row: the README states how `ham` was configured). Change: the README states, in plain words, R342's sentence: "the
supervisor (QNX HAM) holds the motor right it hands on to the controller it restarts; it never opens the motor itself,
and the run's records show that." It names the launcher as part of HAM's set-up: the lab's own program, run by HAM's
`-s` option, never a QNX part (R332 Q-L1 (a): "it is never called a QNX part"). It states the set-up itself as item 4
gives it: HAM's version (GA8.0.2, without its GA8.0.6 dependencies), the configuration file and its keys (one restart
per entity), the launcher's order and the policy part's types. It never writes "high availability" as a claim about the
lab: it names HAM and states its set-up (T-07b's card, its list of what not to do). Why: R342 and R332 fixed these
words, and the README is where a reader of the lab's runs learns what restarted the controller. Rulings: R332 (Q-L1
(a)), R342, R344. Records: `docs/tasks/T-07b.md` (R332, R342); `docs/evidence/T-07b/e3/run/readout.txt`
(`python3 -I -B docs/evidence/T-07b/e3/readout.py --rev 9668eb2 --run ~/t07b-scratch/e3b/runs/e3-20261202T225251Z`:
`ham_motor_open=0` in each row and `ham_motor_lines_in_log=0`, the records R342's sentence rests on for E3).

**UNVERIFIED and not measured (this section).**
- Everything E3's note lists as UNVERIFIED (`docs/evidence/T-07b/e3/e3.md`, section 5): any host, CPU count, memory,
  accelerator or timing but E3's; any repeat of E3; rows not run (other N, other scenarios, controllers other than
  `reference`, F3, a fault in the restarted controller, a second death of it, HAM's own death, HAM under load); whether
  HAM's missing GA8.0.6 dependencies matter for a path E3 did not take; why c − N was 11 in e3a and 6 in e3b and e3c.
- F8 as a fault: no FAULT F8 line has been recorded, and no lab code reads `f8_at_tick`, arms F8 or sets HAM up (stop
  3). E3's kills were F2's, and its libham calls were made by its scratch driver as root.
- K8: no checker code grades it (T-12); E3's `R_regain` values are data from three F2 rows.
- HAM's two threads at priority 253, above simd's 40 (read-stop S6): what they do to a row's timing during a restart is
  not measured beyond E3's largest CYCLE lateness from N to c (data, one run).
- Which kill ended each restarted controller in E3 (item 5): the records show only that each was gone once the runner
  had returned.

## Amendments from T-11b and T-12, 2026-12-09
Card T-12b (`docs/tasks/T-12b.md`), step 2, as R392 item 2 rules: one dated section, holding only text the rulings give,
each item citing its ruling. Each ruling is quoted word for word from its committed card (the card's line breaks and
list numbers left out), by `docs/evidence/T-12b/step2_amend.py`, and checked by
`docs/evidence/T-12b/step2_amend_check.py`. Nothing above this section is edited, so every line number another record
cites in this file stays true; a line number below without a path is a line of this file above this section. No ruled
decision is changed by it (R392 item 2): each ruling below has applied since it was made, and this section records it in
the spec.

**Item 1, OR2 and OR3 reach allowance files only (R374 item 1).** Rules: OR2 (a) and OR3 (a) of the section "Amendments
from S-02 (SP-02), 2026-12-01" (lines 2427-2434), which this narrows. R374 item 1, `docs/tasks/T-11b.md`:

> **Q-L1 (C1): OR2 and OR3 reach allowance files only.** A contract-5 file is in the allowance form when it holds any
> allowance key (`seed`, a `log_delay` or a `lidar_age` key); in that form `log_latency_ticks` and `lidar_latency_ticks`
> are refused and both lidar bounds are required. A contract-5 file with no allowance key keeps the fixed-latency form
> of T-07 to T-11, read and printed as today, so the 19 committed contract-5 files and both identities stand (R373 item
> 4). This narrows OR2 and OR3 as ruled in SP-02's amendment; T-12 records it in the spec's next dated amendment
> section, citing R374.

**Item 2, D2.6's refusal of a goal too near the start is the checker's (R385 item 8).** Rules: D2.6 (a), its sentence
"The scenario reader refuses (exit 2) a 2D file whose goal is nearer the start than ..." (lines 592-593): the reader
that refuses is the checker's. R385 item 8, `docs/tasks/T-12.md`:

> **Q-K4e: (a), and it stays the checker's.** The checker's reader refuses a 2D file whose goal is nearer the start than
> `v_task^2 / (2 x accel)`: every rule INCONCLUSIVE, reason "the goal is too near the start for K4's case 2". simd and
> the model keep accepting it (d-max.scn's role as the size-limit file stands; no fixture is edited). T-12b's spec
> amendment records that D2.6's refusal is the checker's.

**Item 3, the supervisor rule on F8 rows (R345 Q-S2-2; R385 items 10 and 11).** Rules: K3 (D2.5), K4 (D2.6) and K8
(D2.8) on a row whose fixture declares F8. R345 Q-S2-2, `docs/tasks/T-07b.md`, then R385 items 10 and 11,
`docs/tasks/T-12.md`:

> **Q-S2-2: a rule for checker-v8 (T-12), fixed now:** on an F8 row, a CLIENT or WRITER open of the motor by a pid of
> type `default__ham` or `default__ham__run` (R343's definition) makes K3, K4 and K8 INCONCLUSIVE for that row ("the
> supervisor opened the motor"; the plant's motion is then not the controller's alone). Stop 3's readout prints
> `ham_motor_open` per row as data; T-12 implements the rule. This ruling's text is added to the spec by T-12's card.

> **Q-K3a: (a).** K3 on an F8 row is INCONCLUSIVE "not yet (T-12b: D2.8)"; R345 Q-S2-2's supervisor rule applies to K3
> and K4 now.

> **Q-S1: (a).** R345 Q-S2-2's spec text goes with R374 item 1's amendment in T-12b; T-12 codes the rule citing R345.

Items 4 and 5 are appended to this section as R396 item 2 and R397 item 4 rule (card T-12b, NEXT 117 item 2), in the
form of items 1-3, by `docs/evidence/T-12b/r397_amend.py`, and checked by `docs/evidence/T-12b/r397_amend_check.py`.

**Item 4, K8 when K4 judged from `c` on is FAIL or INCONCLUSIVE (R396 items 1 and 2).** Rules: K8 (D2.8 (a), lines
647-676), its PASS when the restarted controller's command `c` comes by `R_regain`, read with R394 item 7 (K4 judged
from `c` on). R396 items 1 and 2, `docs/tasks/T-12b.md`:

> **Q-S3-1: (a), FAIL.** When the restarted controller's command comes by `N + R_regain` but K4's rule from `c` FAILs,
> K8 is FAIL, its reason naming K4-from-`c`'s case and first breaking tick: the evidence is complete and the controller
> took the motor without doing its job, which D2.8's "regains control" does not cover. INCONCLUSIVE stays for missing or
> contradictory evidence only.

> **Q-S3-1b: (a), INCONCLUSIVE.** When K4 from `c` is INCONCLUSIVE, K8 is INCONCLUSIVE: no PASS rests on a part judged
> on incomplete evidence. Items 1 and 2 go into R392 item 2's spec amendment section, citing this ruling.

**Item 5, K3 and the motor doubt on an F8 row (R397 items 1-3).** Rules: K3 (D2.5) on an F8 row, whose span D2.8 (a) and
R385 item 10 end at the tick before `c`; and D5.1 (a)'s doubt "another client was given the motor" (line 1162). R397
items 1-3, `docs/tasks/T-12b.md`:

> **Q-S3b-1: (a).** On an F8 row whose restarted controller commands at `c <= N + lease`, K3 does not apply, reason "the
> restarted controller's first command came at `c` (<= `N + lease`): no tick to judge". A PASS with nothing judged is
> refused.

> **Q-S3b-2: (a).** On an F8 row, from `N` on, the restarted controller as K8 identifies it (one new pid with the
> controller's uid, gid and type, its WRITER open paired with its CLIENT line, after `N`, and equal to the runner's EXIT
> `restarted_pid`) counts as the controller for D5.1's pairing; any other new holder of the motor keeps the doubt open.
> Nothing changes for a row without F8. R342 stands: a motor open by the supervisor's own type keeps K3 and K4
> INCONCLUSIVE (R385 item 10).

> **Q-S3b-3: (a).** On an F8 row with `c`, K3 is PASS when every tick from `N + lease` to `c - 1` holds; the standstill
> is not required, since K8 and K4 from `c` judge what follows; its margin is "not applicable: the span ends at the
> restarted controller's command".

Item 6 is appended to this section as R398 item 1 rules (card T-12b, NEXT 118 item 2), beside item 5's R397 item 2, in
the form of items 1-5, by `docs/evidence/T-12b/step7c_amend.py`, and checked by
`docs/evidence/T-12b/step7c_amend_check.py`.

**Item 6, the restarted controller in K6's attribution (R398 item 1).** Rules: D3.4 (a) (lines 854-877), who sent a
refused message, on a row whose fixture declares F8, read with item 5's R397 item 2 (the restarted controller as K8
identifies it). R398 item 1, `docs/tasks/T-12b.md`:

> **Q-7b-1: (b).** On an F8 row, from `N` on, the restarted controller as K8 identifies it (R397 item 2's test: one new
> pid with the controller's uid, gid and type, its WRITER open paired with its CLIENT line, after `N`, equal to the
> runner's EXIT `restarted_pid`) is the controller for D3.4's attribution, so its counted refusals count against it. Any
> other new pid stays unknown (INCONCLUSIVE). The spec amendment records it beside R397 item 2. Built in step 7c with
> K8, red first on a host row.
