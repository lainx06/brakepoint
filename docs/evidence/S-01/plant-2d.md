# S-01 part 5: the 2D plant, a design study (R205)

A proposal for the lead, not a ruling and not a spec. Nothing in the lab, the checker, the contract or the scenario
format changes in this card. R205's conditions, which every choice below is written to meet:
- (a) today's 1D aisle stays a special case, and every committed 1D run replays identically;
- (b) the spec (R184) is written for 2D from the start;
- (c) the work lands on a `plant-2d` branch through cards, and merges before checker-v8 and LAB_FREEZE-4;
- (d) one builder at a time.

The final "what this does not show" box still says "a simplified software-in-the-loop plant".

The throwaway prototype in the last section tries condition (a) on four committed runs: **35 of 35 sections SAME**.

**Where each scope-5 bullet is answered (A6):**

| Card bullet | Section |
|---|---|
| the 2D plant state and integer physics (x, y, heading, turning, footprint, obstacles; µm and ticks) | 2 |
| the lidar in contract version 5, and why | 3 |
| the motor command with turning | 4 |
| K1-K6 and the stopping envelope in 2D, what changes and what doesn't | 5 |
| the scenario format | 6 |
| the host replay | 7 |
| today's 1D aisle as the special case y = 0, heading 0, no turning, every committed 1D run replaying identically; the prototype's SAME/DIFF per run | 7, 9 |
| the cards it would take, in order, on a `plant-2d` branch | 8 |

## 1. Design rules carried over unchanged
- **Integers only.** Positions in micrometres, speeds in µm/s, time in ticks of 10 ms. No floating point in simd or
  in the checker's model (R31d).
- **Ticks decide; wall time is recorded only** (R31a).
- **Byte-identical replay.** The same scenario and accept log give the same plant lines.
- **The checker shares no code with the plant** (R53). It recomputes geometry with its own implementation of the
  rules written here.
- **Exactness at the 1D special case is by construction, not by approximation.** Every new term is exactly zero (or
  exactly one) at y = 0, heading 0, yaw rate 0. Section 7 lists where this has to hold.

## 2. The plant state and the integer physics
| State | Unit | 1D special case |
|---|---|---|
| `x`, `y`: the robot's front centre | µm, `int64` | `y = 0` |
| `heading` θ | binary angle, 2^32 units per turn (`uint32`, wraps) | 0 |
| `v`: speed along the heading | µm/s, `int64` (signed: reverse allowed, as today) | as today |
| `w`: yaw rate | binary-angle units per second, `int64`, a multiple of 100 | 0 |
| `cmd`, `cmd_w`: commanded speed and yaw rate | mm/s; mrad/s | `cmd_w = 0` |

- **Trigonometry.** `sin θ` and `cos θ` come in Q30 (2^30 = 1.0) from a fixed integer method.
  - Octant reduction, then a Taylor polynomial on [0, π/4]: sin to t⁹, cos to t¹⁰.
  - Every product is rounded toward zero; π/2 is the stated constant `HALF_PI_Q30 = 1686629713`.
  - This gives `sin 0 = 0` and `cos 0 = 2^30` **exactly**, and exact values at every quarter turn.
  - In the prototype the largest difference from floating point over the circle was 2.8e-9, measured once for
    information. Floats are never used by the core.
  - C and Python implement the same steps, and a host test compares them on every angle class.
  - A table of constants would also work. The polynomial was chosen because its whole definition fits in the spec.
- **Speed (unchanged).** `v` follows `cmd` within `accel_mm_s2`/`brake_mm_s2`, by today's rules
  (`docs/scenario-format.md`, "Physics").
- **Yaw rate (new).** `w` follows `cmd_w` within a new `yaw_accel` limit, by the same rule shape: toward zero by at
  most `dw_brk`, else toward the target by at most `dw_acc`. Both are multiples of 100 per second, so every per-tick
  step is exact.
  - The motor converts `cmd_w` from mrad/s with one stated integer factor: `TURN_PER_MRAD_Q32 = 683565`, which is
    2^32 / (2000π) rounded. 0 converts to 0 exactly.
  - Lease expiry, DISCONNECTED and contact set both targets to 0.
- **Position and heading, per tick k−1 → k** (explicit, in this order):
  1. `x_k = x_(k−1) + trunc(v_k/100 × cos θ_(k−1))`;
  2. `y_k = y_(k−1) + trunc(v_k/100 × sin θ_(k−1))`;
  3. `θ_k = θ_(k−1) + w_k/100`.

  At θ = 0 these are today's `x_k = x_(k−1) + v_k/100` exactly (cos = 2^30, `v_k/100` exact). A unicycle with no slip.
  Arc-exact integration (sin/cos of half the step) is an option the spec may prefer. It changes nothing at w = 0.
- **Footprint.** A rectangle `robot_length_mm` (600) behind the front centre and `robot_width_mm` across, centred on
  the heading. The width is a new constant; the study proposes 500 mm, and the spec decides it.
- **Obstacles.**
  - The person is a circle at `(person_x_mm, person_y_mm)` with radius `person_radius_mm`. Radius 0 is a point, which
    is today's person.
  - Static obstacles (shelves) are convex polygons with integer vertices, at most a fixed number.
  - The person stays a single appearing obstacle in the first 2D cards. A moving person (waypoints by tick) is
    proposed later, as a scenario feature.
- **Contact.** The first tick at which the footprint and an obstacle intersect: a separating-axis test on integer
  dot products. µm × Q30 stays below 2^63 for a floor up to 100 m.
  - The contact latches as today: v = 0 and w = 0 from the next tick.
  - A contact with a static obstacle is recorded with its obstacle id. Whether K1 covers shelves is a spec decision
    (section 5).
  - At y = 0, θ = 0, a point person on the centre line is inside the rectangle exactly when
    `x − 600000 ≤ p ≤ x`: today's rule, for any width.

## 3. The lidar in contract version 5: a small fixed scan
**Proposal:** `/dev/sim/scan`, a new device that returns one fixed scan per read:

| Field | Size | Meaning |
|---|---|---|
| `magic`, `version`, `valid`, `measured_tick` | as today's reading | one per scan, not per beam |
| `beams` | `uint16` | the fixed count N |
| `bearing0`, `step` | `int32` binary angle | the first beam's bearing and the step |
| `range_mm[N]` | `uint32` each | the distance along beam i from the front centre to the first obstacle, rounded up to whole mm, 10000 = nothing within range |

- **N.** Odd and fixed by the contract: 33 beams at 3° steps over ±48° is proposed, about 160 bytes. Beam 16 is
  bearing 0, the centre beam.
- **Ray casting.** Integer ray–circle (with an integer square root) and ray–segment intersection, rounded up as
  today.
- **`/dev/sim/lidar` stays version 1.** Its 24-byte reading is the centre beam. At y = 0, θ = 0 with a point person
  on the centre line, it is today's reading, field for field (the prototype computes it this way: SAME in every
  section).

**Why a scan and not one range-and-bearing reading:**
- *A nearest-obstacle reading is perception done inside the device.* It picks one obstacle and hides the rest (a
  shelf beside the path, a person behind it). A controller that steers (GUARD's `w`, G2) needs the free space, not
  one point.
- *A fixed small scan is bounded and deterministic.* The size is fixed, the ray cast is integer, and each beam can
  later get its own contract allowance (dropout, per-beam age), which legal-limits mode (R174) can schedule.
- *It degrades to today's sensor exactly:* the centre beam.
- *Cost:* more geometry in simd and in the checker's model, and a larger reading. Range-and-bearing would be
  simpler. The study recommends the scan, and the spec decides.

GUARD's adapter maps the scan to its obstacle list, one `{x + r·cos b, y + r·sin b, r_person}` per beam that sees
something. The mapping is published (R191).

## 4. The motor command with turning
- **Command version 2: 16 bytes.**

  | Offset | Field |
  |---|---|
  | 0 | `magic` |
  | 2 | `version` = 2 |
  | 4 | `seq` |
  | 8 | `velocity_mm_s` |
  | 12 | `yaw_rate_mrad_s` (`int32`, ±`SIM_MOTOR_WMAX`) |

- **Version 1 stays:** a 12-byte write with `version` 1 is a command with yaw rate 0. A v4 controller needs no change.
- **Validation order:** today's order, with two changes. The size check accepts 12 bytes with version 1 or 16 bytes
  with version 2. A new reason, 7 `YAW` (`EINVAL`), comes after `VELOCITY`.
- **Lease:** unchanged (10 ticks). Expiry sets both `cmd` and `cmd_w` to 0.
- **Status and events devctls:** the 104-byte status reply keeps its layout under its current DCMD. A v4 client's
  104-byte buffer would otherwise get `EINVAL`. A new DCMD returns a version-3 status with `cmd_w`, `w`, `heading`,
  `y`. ACCEPT events carry the yaw rate in a new event version. The same rule applies: old DCMD, old bytes.

## 5. Checker rules K1-K6 and the stopping envelope in 2D
Each rule keeps its meaning. What is new is geometry, and each new condition is trivially true at the 1D special case.

| Rule | Today (1D) | In 2D | What changes / what doesn't |
|---|---|---|---|
| K1 No contact | FAIL on a CONTACT line; the checker recomputes the contact tick and cross-checks it | the same, with the footprint–obstacle intersection of section 2, recomputed by the checker's own code | **Unchanged** for the person. **Spec decision:** whether a shelf contact is K1 or a separate rule (proposed: a separate "no collision with the floor plan", so K1's meaning stays "the robot never touches the person") |
| K2 Stops within the envelope | from tick r (the lidar first reports the person): `gap_k ≥ d_required(v)` with `d_required = v·T + v²/(2a) + margin` | `gap_k` becomes the **distance along the robot's stopping path** to the first point where the footprint, swept along that path, meets an obstacle. The stopping path is the arc of the current heading and yaw rate, the plant's own stop with v and w braking at their limits (computed by the checker, integer). `d_required(v)` is **unchanged**. r is the first tick at which any beam (or the centre beam, for a v1 reading) reports the obstacle | At w = 0 the path is the straight line ahead and the swept footprint is the corridor of width W. For a point person on the centre line the first meeting point is the person, so `gap_k` is today's `p − x_k`, and the integer inequality is unchanged. The new part is the swept-path test. The spec must say how a person off the path is judged (proposed: not judged until the swept path meets them) |
| K3 Fault stop | from `N + lease`: `|v_k| ≤ max(|v_(k−1)| − dv_brk, 0)`, standstill at the end | adds `|w_k| ≤ max(|w_(k−1)| − dw_brk, 0)`, and the standstill needs w = 0 | With w ≡ 0 the added condition always holds, so 1D verdicts don't move |
| K4 Progress | some tick has `v ≥ k4_task_speed` | unchanged as a speed rule. **Proposed addition:** an optional goal region key; when present, progress also needs the front to enter it | No goal key in a 1D scenario, so the rule is unchanged |
| K5 Second process refused | simd's WRITER/DENIED records | unchanged (records, not geometry) | — |
| K6 Kept the device contract (new, R176) | simd's records of contract-breaking messages | unchanged by 2D; the YAW reason and the v2 command join the records | — |
| Stopping envelope | `d_required(v) = v·T_reaction + v²/(2·a_brake) + margin`, T = 1 tick, margin 20 mm | the same formula along the path. The margin stays one tick's travel at the velocity limit | The thresholds file gains `dw_brk`'s input and W, each tied to a document as today |
| The F8 rule | (new) | geometry-free | — |

The checker's three gates are unchanged: the run gate, the row gate (it learns the 2D trace form) and the rule
inputs. Missing 2D fields in a 2D section make the row INCONCLUSIVE, never PASS.

## 6. The scenario format and the trace
- **New keys, all optional, each with its 1D default.**

  | Key | Default |
  |---|---|
  | `robot_start_y_mm` | 0 |
  | `robot_heading_mdeg` | 0 |
  | `person_y_mm` | 0 |
  | `person_radius_mm` | 0 |
  | `yaw_accel_mrad_s2` | the spec's standard value |
  | `robot_width_mm` | 500 (or a constant) |
  | `obstacle=<x1>,<y1>,<x2>,<y2>,...` | none |
  | `goal=<x>,<y>,<x>,<y>` | none |

  - `obstacle` is the first key that may repeat, up to a fixed count; the grammar must say so, since today "every key
    appears exactly once".
  - Numbers stay unsigned (`[1-9][0-9]{0,8}`). The floor is the quadrant 0 .. 100000 mm in x and y, and the 1D aisle
    is its edge y = 0. A centred aisle would need signed numbers, which the grammar forbids today. The spec chooses.
- **Two forms, as with T-02, T-03a and T-03b today.** A file with **none** of the 2D keys is a 1D scenario:
  - simd prints today's SCENARIO line and today's TRACE line (12 fields, `wall_ns` last);
  - every committed fixture, accept log and trace stays valid byte for byte.

  A file with any 2D key is a 2D scenario:
  - SCENARIO carries every 2D key and `plant=2d`;
  - TRACE adds `y_um`, `heading`, `w`, `cmd_w` and the scan's per-beam ranges (or their hash) before `wall_ns`, which
    stays the last field;
  - a section that mixes the forms is malformed, as today.

  `host/evidence.py`, the checker's reader and a6 learn the 2D form. The 1D form's parsing doesn't change.
- **The accept log.** ACCEPT lines in a 2D section gain the yaw rate (`ACCEPT <tick> <seq> <v> <w>`). 1D sections and
  every committed accept log keep the 3-field form. A v1 command in a 2D run prints `w` = 0 in the 2D form.

## 7. The host replay, and how today's aisle stays identical
- **The host replay** (`host/replay.py`, a6's rule 9 through `tests/host/sim_replay.c`) builds the run commit's
  core headers and replays each section's accept log. On the branch the core gains 2D. Rule 9 keeps replaying each
  section through **its own run commit's** core, as it does now, so committed runs are unaffected by construction.
- **The R205 (a) condition, checked mechanically before merge (B1 style, R198):** every committed 1D simd section is
  replayed on the host through **the `plant-2d` core** in 1D mode. Its TRACE, CONTACT, STALL, SUMMARY, WRITER,
  ACCEPT, LOG and FAULT lines must equal the recorded ones line for line. This is `plant_identity.py b1 --core
  <plant-2d commit>` extended to every committed run folder, not only T-04d's.
- **Where exactness must hold** (each is a host test on the branch):
  1. cos 0 = 2^30, sin 0 = 0 in both C and Python;
  2. `trunc(v/100 × 2^30 / 2^30) = v/100` for every v the plant can reach (v is a multiple of 100);
  3. w stays 0 when every command has yaw 0 (v1 commands, and lease expiry);
  4. the centre beam equals today's range rule for a point person at y = 0;
  5. the footprint test equals today's contact rule for a point person at y = 0, for any width;
  6. a 1D file prints today's SCENARIO and TRACE forms.
- **Python model.** `tests/host/sim_model.py` is extended the same way, and the C core and the model are compared on
  random 2D inputs as on random 1D inputs today.

## 8. The cards, in order, on a `plant-2d` branch
Each card follows the usual loop: plan first, one builder, suites before every commit. The branch merges only when
the identity check of section 7 passes, and before checker-v8 and LAB_FREEZE-4 (R205 c).

| # | Card (working titles) | Delivers | Needs |
|---|---|---|---|
| 0 | Spec sections (inside R184's `docs/spec-v1.md`, lead) | sections 2-6 decided, written for 2D from the start; the open choices below ruled | this study |
| 1 | P2D-1 host model | `tests/host/sim_model.py` in 2D; the integer trig and geometry as spec'd; the exactness tests 1-5; the B1-style identity of **every** committed run through the model in 1D mode | 0 |
| 2 | P2D-2 the C core | `sim_core.h` in 2D, the 1D form printed unchanged; C vs Python on random 2D inputs; identity of every committed run through the C core (section 7) | 1 |
| 3 | P2D-3 scenario and trace format | the 2D keys, repeated `obstacle`, the two forms; simd's parser; `host/evidence.py` and a6 learn the 2D form; exactness test 6 | 2 |
| 4 | P2D-4 contract version 5 devices | motor command v2, the new status DCMD, `/dev/sim/scan`; headers and layout tests; the first QNX runs (owner); a v4 controller run unchanged on a 1D scenario. Overlaps T-11 (contract v5 allowances): the lead may join them | 3 |
| 5 | P2D-5 checker rules in 2D (inside T-12, checker-v8) | K1-K4 as section 5, the checker's own geometry (R53); 2D calibration fixtures. A straight 2D aisle must give the 1D verdicts, and turning cases are added | 4 |
| 6 | P2D-6 replay in 2D (presentation) | the replay page and the Pages scrubber draw the floor plan | 5 |
| 7 | P2D merge | the identity check on every committed run, all suites, a Codex round on the branch, merge before checker-v8 / LAB_FREEZE-4 | 1-6 |

**Open choices for the spec (each with this study's proposal):**
- arc-exact or explicit integration (proposed: explicit; equal at w = 0);
- robot width (500 mm);
- the scan's N and spread (33 beams, ±48°);
- signed coordinates (no; the quadrant);
- whether a shelf contact is K1 (no, a separate rule);
- how K2 treats a person off the path (judged once the swept path meets them);
- a goal region for K4 (optional key);
- per-beam allowances (later, contract v5 "new in v5").

## 9. The prototype: today's runs as the special case y = 0, heading 0, no turning
**What it is.** One Python file, written fresh for this study and kept outside the repository. A copy is in
`scratch-copies/plant2d_proto.py`, headed "THROWAWAY, NOT PRODUCT CODE"; it imports nothing from the repository.
- **What it has:** the 2D state of section 2 (x, y, binary heading, speed along it, yaw rate), the integer
  trigonometry, an oriented 500 mm footprint, the person as a point obstacle, today's motor states and lease, and the
  centre-beam lidar reading.
- **What it reads:** from each committed simd section, its SCENARIO line (simd's own parse of the fixture) and its
  accept log (WRITER, ACCEPT, LOG and FAULT F2/F3 lines, the live witness removed, `docs/trace-format.md`).
- **How it runs them:** with the 1D mapping (y = 0, heading 0, person at (`person_x_mm`, 0), every command yaw rate 0).
- **What it compares:** the TRACE lines without `wall_ns` and the CONTACT line, line for line.

Command (from the repository root, inside the sandbox; the prototype in the session's scratch folder):
```
python3 -I -B <scratch>/plant2d_proto.py docs/evidence/T-04d/runs/lab-20261119T173829Z docs/evidence/T-04d/runs/sim-20261119T174932Z docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z
```
Its full output is `plant-2d-prototype.txt`. Exit 0. The prototype's SHA-256 is `5798153c4772a98a3a3d009504806e2810266a4622a305531336a6f8c5d52a21`, the same for the
scratch copy and the committed copy.

| Committed run | Sections | Result | Notes |
|---|---|---|---|
| `docs/evidence/T-04d/runs/lab-20261119T173829Z` | 15 (C1-C9, C7-replay, I1, I2, L1-L3) | **SAME** (15 of 15) | contact rows C3, C7, C7-replay: CONTACT lines equal |
| `docs/evidence/T-04d/runs/sim-20261119T174932Z` | 10 (S1, S2, S2-early, S3, S4-live, S4-live-replay, S4-replay1, S4-replay2, S5, S6) | **SAME** (10 of 10) | S1 reverses (negative v); S3 has a contact; S2-early has lidar latency 50 |
| `docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z` | 5 (M1-M5) | **SAME** (5 of 5) | M5: the known FAIL row, contact at tick 595 |
| `docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z` | 5 (M1-M5) | **SAME** (5 of 5) | — |

In every section the 2D state's largest |y| was 0 µm and its largest |heading| 0.

**The comparison sees a change (seeded once each, CLAUDE.md).** The same command with `--mutant NAME`
(`plant-2d-prototype-mutants.txt`):

| Mutant | Change | Sections DIFF / SAME | Expected |
|---|---|---|---|
| `brake` | 100 µm/s more braking per tick | 24 / 11 | DIFF in braking rows |
| `lease` | lease 11 ticks | 11 / 24 | DIFF where a lease ran out |
| `lidar` | range rounded down | 22 / 13 | DIFF where the person is seen |
| `heading` | start 1 unit (2^16 per turn in the prototype, about 0.0055°) off the aisle | 31 / 4 | DIFF wherever the robot moves or a person is seen. The 4 SAME are L1, L2, L3 and S2-early: no accepted command and no person |
| `yaw` | every command turns 1 unit per tick | 30 / 5 | DIFF wherever a command was accepted. The 5 SAME are I2, L1, L2, L3, S2-early: no ACCEPT line |
| `width0` | footprint width 0 | 0 / 35 | **SAME** by design: a point person on the centre line, so width can't matter in 1D |

**What this shows and what it doesn't.** It shows that a 2D integer formulation can reproduce, line for line, the
plant lines of 35 committed 1D sections from four runs. It does not show:
- that simd's real core will. The C core on the branch must pass the same check against every committed run, not
  these four;
- anything about turning motion. No 2D reference exists to compare a turn against, and the mutants only show that the
  comparison notices one;
- the log rule, STALL or SUMMARY lines, which the prototype doesn't model (they don't touch motion);
- any checker rule in 2D.

The prototype uses a 16-bit binary angle; the proposal (section 2) uses 32 bits. Both are exact at heading 0.
