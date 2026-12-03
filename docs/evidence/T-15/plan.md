# T-15 plan (working title P2D-1): the 2D plant's integer rules, the Python model in 2D, the 1D identity of every run

Card `docs/tasks/T-15.md` (with R351), NEXT 83 (`next-83.txt`, sha256 `8a639987…` = next.sh's). Builder: Opus 5.5 /
xhigh. Branch `plant-2d`, made by `git switch -c plant-2d` at `2ac2596` (the owner's commit of the card). **Read-at
commit: `2ac2596612b6e98448ea8f9ab1818f3e82420b40`.** This is the plan only: no model code, no doc section, no test is
written. Two plan scripts were written and run, both read-only, both committed with their output: `listing.py` (Q-P3)
and `plan_arith.py` (the arithmetic behind Q-P1, Q-P5 and Q-P6). Neither is the model or the identity script.

**Stop for the owner first (section 9, item 1): `tools/loop/handoff.sh` refuses the card id `P2D-1`** (its pattern at
`tools/loop/handoff.sh:54` is `^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$`), so NEXT 83 step 5 cannot run as written.
**Answered by R353** (section 9 item 1): the card is T-15.

## 0. Facts found while reading that the plan depends on
- **The card id.** `P2D-1` does not match the card-id pattern of `tools/loop/handoff.sh:54` or of
  `host/build_tools.py:260` (`card-id`, which the Makefile uses for `CARD`, `Makefile:89`). Tried in the sandbox:
  `[[ P2D-1 =~ ^[A-Z]{1,2}-[0-9]{2}[a-z0-9]*$ ]]` is false (SP-01 and T-07b match); `python3 -I host/build_tools.py
  card-id <a file holding "P2D-1\n">` printed `build_tools: refusing: ... must hold one card id ...` with rc=1. So with
  `locks/card` = `P2D-1` the Makefile's `CARD` is empty and every recipe with `$(CARD_CHECK)` refuses
  (`Makefile:208-210`; `matrix`, the run targets). `host-test` and `hero-test` have no `CARD_CHECK`
  (`Makefile:836-857`); the suite of section 11 runs with `locks/card` = `T-15`. This card needs no `CARD_CHECK`
  target. Section 9 item 1 asks the lead how to hand off.
- **What guards the two files the card changes.** The baseline at `fbc7860` guards neither `tests/host/sim_model.py`
  nor `docs/scenario-format.md` (its `guarded` list: 19 files, `checker/`, `docs/checker-rules.md`, `host/` gate files,
  `lab_judge.h`, fixtures f0-f5, `tests/host/sim_replay.c`; read with `git show fbc7860:tests/baseline/verdicts.json`).
  `host/freeze_check.py:46-48` lists both under `LAB_PATHS` (with `tests/host`): it runs only in `make matrix`, which
  this card does not run; T-07 and T-07b already changed `target/` after the last LAB_FREEZE record. No CHECKER_PATHS
  file is touched.
- **Tests that read `docs/scenario-format.md`** (each tried against the draft text's constraints in section 1.0):
  `tests/host/test_sim_core.py:127-132` (the first "Example:" block, which stays first);
  `tests/host/test_sim_core.py:250-263` (it splits at `### Worked example: S1` and counts, **to the end of the file**,
  table rows matching `^\| [^|]+ \| [^|]+ \| \d+ \.\. \d+ \|`: it must stay 11, so the new section has no table row
  whose third cell is "N .. M"); `tests/host/test_sim_log.py:130` (one `assertIn`); `tests/host/test_checker_thresholds.py:50-83`
  (sections keyed by their heading line; the cited headings are `## File format`, `## Person and contact` and
  `## Closed forms ...`, none of which the new section repeats).
- **Today's model is not float-free.** `tests/host/sim_model.py` has six float literals, all in `random_case`'s test-input
  generation: lines 330, 347 (`0.5`), 348 (`0.01`, `0.05`) and 356 (`0.02`, `0.15`), with `rng.random()` calls; it
  imports `random` (line 19) and nothing else; no `/` division (`float-scan.txt`, section 10). A7 as worded ("no float
  literal") fails on today's file before any 2D line is written: section 9 item 3.
- **The committed record count.** `ls -d docs/evidence/*/runs/*/` and git's tree both give 133 run folders (Requirement
  1.A's number, `docs/spec-v1.md:125-135`); 94 of them hold simd sections. The T-07 form, F6, F7 and F8 rows the card
  names (Q-P3) are not in any `runs` folder: they are in committed record excerpts (`docs/evidence/T-07/readout/records/`,
  `docs/evidence/T-07b/{e3,e3a,stop3}/`). Section 3 lists both groups.

## 1. Q-P1: the rules as draft text for the new section
### 1.0 How the text was written
- Every item of R351 item 3 is answered in the draft, under its heading: the trig's coefficients and reduction ("Sine
  and cosine"), each rounding ("Numbers and the three integer operations" names the three, and each rule says which
  it uses), the yaw conversion and steps ("Yaw"), the position step's product order ("Position and heading"), the
  footprint's corners ("Footprint and contact": the footprint is a rectangle of the robot's own frame, so no corner
  is ever rounded), the contact tests (same heading), the ray casts and their rounding ("The scan"), the integer
  square root ("Numbers ..."), the overflow bounds (with each rule; Q-P5 tabulates them).
- The ruled inputs of R351 item 2 are used as given and not reopened. The 2D keys, the 2D SCENARIO and TRACE lines, the
  CONTACT line's 2D form and the scan device are not written here (P2D-3, T-11 with P2D-4).
- Constraints from section 0: no table row whose third cell is "N .. M"; no heading line equal to an existing one;
  appended after the last line of the file, so no existing line changes.
- Where I chose between options the spec leaves open, the choice is marked **(choice)** below the draft (1.9) with
  the other option, and section 9 asks for the ruling.

### 1.1 The draft (the lines between the two marker lines, exactly, would be appended to `docs/scenario-format.md` after one empty line)
<!-- T-15 DRAFT SECTION BEGIN -->
## The 2D plant (new in v5)
The plant's per-tick rules in two dimensions (T-15, R351; spec `docs/spec-v1.md` section 1, D7.1 and D8.2). A 1D
scenario file (one with none of the spec's 2D keys, D7.1) runs by these rules with y = 0, heading 0, every yaw rate 0,
a point person on the line y = 0, no obstacle and no goal, and they then give exactly the rules of "Physics", "Person
and contact" and "Lidar" above ("Today's aisle as the special case", below). The 2D scenario keys, the 2D SCENARIO,
TRACE and CONTACT lines and the scan device are later cards' (P2D-3; T-11 with P2D-4); this section states the rules
only. Every quantity is an integer and no rule uses floating point (R31d). Like everything in this file, the rules
are a simplified software-in-the-loop model chosen to be exact; they say nothing about a real robot.

### Numbers and the three integer operations
- Positions are in um and speeds in um/s, `int64`, as above. An angle is a binary angle: 2^32 units per turn, a
  `uint32` taken modulo 2^32 after every addition (it wraps). A quarter turn is 2^30 units. Q30 is a fixed-point
  number scaled by 2^30 (2^30 is 1.0).
- `floor(a / b)` (used only with `a >= 0` and `b > 0`) is the integer quotient. `tdiv(a, b)` (with `b > 0`) is the
  quotient rounded toward zero: `floor(|a| / b)`, negated when `a < 0`. `ceil(a / b)` (with `a >= 0`, `b > 0`) is
  `floor((a + b − 1) / b)`.
- `isqrt(n)` (with `n >= 0`) is the largest integer r with `r × r <= n`; any method that gives that value may be used.
- Every intermediate value of every rule below stays inside the signed 64-bit range for every input the plant can meet
  (the bound is given with each rule). The inputs: scenario positions 0 .. 100000 mm in x and y; at most 60000 ticks
  of at most 20000 um each, so a robot coordinate stays within ±1.3 × 10^9 um.

### Constants
- `SIM_ROBOT_WIDTH_MM` = 500 (spec D1.2), so the footprint's half width is H = 250000 um. The length is
  `SIM_ROBOT_LENGTH_MM` above, L = 600000 um.
- `HALF_PI_Q30` = 1686629713: π/2 × 2^30, rounded to the nearest integer.
- `TURN_PER_MRAD_Q32` = 683565: binary-angle units per milliradian, 2^32 / (2000 × π) rounded to the nearest integer.
- `SIM_MOTOR_WMAX` = 2000 mrad/s: the yaw-rate limit of a 2D-form run. The yaw limit of a 1D-form run is 0 (spec
  D1.13).
- The scan has 33 beams, numbered 0 to 32. Beam i's bearing from the heading is (i − 16) × 2^25 units: beam 16 is
  bearing 0, beam 0 is 45° to the right and beam 32 is 45° to the left (spec D1.3).

### The state
At tick k: the front centre `x_k`, `y_k` (um, `int64`); the heading `θ_k` (binary angle); the speed along the heading
`v_k` (um/s, `int64`, signed); the yaw rate `w_k` (binary-angle units per second, `int64`, signed, counter-clockwise
positive, always a multiple of 200); the commanded speed `cmd` (mm/s) and yaw rate `cmd_w` (mrad/s). At tick 0:
`x_0 = robot_start_mm × 1000`, `y_0 = robot_start_y_mm × 1000`, `θ_0 = trunc(robot_heading_mdeg × 2^32 / 360000)`
(spec D7.1; the key is not negative (D1.4), so this is `floor`; 90000 mdeg gives 2^30 exactly; the product is under
1.6 × 10^15), `v_0 = 0`, `w_0 = 0`. A 1D file has `y_0 = 0` and `θ_0 = 0`.

### Sine and cosine (spec D1.9)
`sin θ` and `cos θ` are Q30 integers, for any θ, by these four steps. From step 1 to step 3 every operand is
non-negative, so each `floor` is also a rounding toward zero.
1. `q = floor(θ / 2^30)` (the quadrant, 0 to 3) and `u = θ − q × 2^30` (`0 <= u < 2^30`).
2. If `u < 2^29`: `t = floor(u × HALF_PI_Q30 / 2^30)`, `s' = S(t)`, `c' = C(t)`. Otherwise:
   `t = floor((2^30 − u) × HALF_PI_Q30 / 2^30)`, `s' = C(t)`, `c' = S(t)`. Here t is an angle in radians, in Q30,
   from 0 to 843314856 (about π/4).
3. With `m(a, b) = floor(a × b / 2^30)` and `t2 = m(t, t)`, S and C are the Taylor polynomials of sin to t^9 and of
   cos to t^10, evaluated in this nested order:
   - S(t): `h = 2^30 − floor(t2 / 72)`; `h = 2^30 − floor(m(t2, h) / 42)`; `h = 2^30 − floor(m(t2, h) / 20)`;
     `h = 2^30 − floor(m(t2, h) / 6)`; then `S = m(t, h)`.
   - C(t): `h = 2^30 − floor(t2 / 90)`; `h = 2^30 − floor(m(t2, h) / 56)`; `h = 2^30 − floor(m(t2, h) / 30)`;
     `h = 2^30 − floor(m(t2, h) / 12)`; then `C = 2^30 − floor(m(t2, h) / 2)`.
4. By quadrant, `(sin θ, cos θ)` is `(s', c')` for q = 0, `(c', −s')` for q = 1, `(−s', −c')` for q = 2 and
   `(−c', s')` for q = 3.

t = 0 gives S = 0 and C = 2^30, so sin 0 = 0, cos 0 = 2^30, and every quarter turn gives 0 and ±2^30 exactly. Every
product is at most `2^29 × HALF_PI_Q30`, under 9.1 × 10^17.

### Yaw (spec D1.11, D1.13)
- Two conversions from milliradians to binary-angle units per second, each rounded toward zero to a multiple of 200:
  - a yaw-rate command of c mrad/s: `W(c) = 200 × tdiv(c × 683565, 200)`; W(0) = 0 and W(±2000) = ±1367130000;
  - the per-tick yaw step for `yaw_accel_mrad_s2` = A: `dw = 200 × floor(A × 683565 / 20000)`; A = 4000 (the standard
    value) gives 27342600 and A = 100 gives 683400.
- The yaw target: `T_w = W(cmd_w)` if the motor state is OK after tick k's lease check, else 0 (as `T_k` for v above).
- The yaw rate follows its target by the velocity rule of "Physics" with both limits equal to dw (`dv_acc` and
  `dv_brk` replaced by dw): toward zero by at most dw when slowing or reversing, never past 0 within a tick, else
  toward `T_w` by at most dw. After contact, `w_k = 0` from the tick after the contact tick, as v.
- Every `T_w` and dw is a multiple of 200, so every `w_k` is a multiple of 200 and `w_k / 200` and `w_k / 100` are
  exact. Largest value: |W| <= 1367130000; `A × 683565` <= 1.4 × 10^10.
- The lease's expiry, a writer's close (DISCONNECTED) and a writer's open set `cmd_w` to 0 whenever they set cmd to 0
  (`docs/device-contract.md:104-152`, "States", "Lease and command expiry", "Single writer"; spec D6.4: "its expiry sets both targets to 0"). A command whose yaw
  rate's magnitude is above the run's yaw limit is refused with reason 7 `YAW`, checked right after `VELOCITY`
  (spec D6.4, D1.13; the device contract's v5 text is T-11's). A 12-byte v1 command is a command with yaw 0. In a
  1D-form run the limit is 0, so every accepted command has `cmd_w = 0`, `T_w = 0` and `w_k = 0` on every tick.

### Position and heading (spec D1.1 (b)), per tick k−1 → k
After `v_k` and `w_k` are set, in this order:
1. `φ = θ_(k−1) + w_k / 200` (modulo 2^32): the heading at the middle of the step;
2. `d = v_k / 100` (exact: the um moved along the heading in this tick);
3. `x_k = x_(k−1) + tdiv(d × cos φ, 2^30)` and `y_k = y_(k−1) + tdiv(d × sin φ, 2^30)`;
4. `θ_k = θ_(k−1) + w_k / 100` (modulo 2^32).

After contact `v_k = 0` and `w_k = 0`, so x, y and θ stay. Largest product: |d × cos φ| <= 20000 × 2^30, about
2.1 × 10^13.

### The robot's frame
A point P = (P_x, P_y) (um) seen from a pose (x, y, θ), with `c = cos θ` and `s = sin θ`:
- `a(P) = tdiv((P_x − x) × c + (P_y − y) × s, 2^30)`: how far P is ahead of the front centre (negative: behind);
- `b(P) = tdiv((P_y − y) × c − (P_x − x) × s, 2^30)`: how far P is to the left (negative: to the right).
At heading 0 these are exactly `P_x − x` and `P_y − y`. Bound: each difference is at most 1.3 × 10^9 um, so each sum
of products is at most 2.8 × 10^18, under 2^63 (about 9.2 × 10^18).

### Footprint and contact (spec D1.2, D1.5, D1.12)
- **The footprint** at tick k is the rectangle `−L <= a <= 0`, `−H <= b <= H` of the frame of (`x_k`, `y_k`, `θ_k`):
  L behind the front centre and H to each side, edges included.
- **The person** is a circle of radius R = `person_radius_mm × 1000` um (0 .. 1000 mm, D1.12) around (`person_x_mm × 1000`,
  `person_y_mm × 1000`), present from `person_appear_tick` as above; R = 0 is a point. With (`a_p`, `b_p`) its centre
  in the frame: `e_a = a_p` if `a_p > 0`, `−L − a_p` if `a_p < −L`, else 0; `e_b = |b_p| − H` if `|b_p| > H`, else 0.
  The footprint meets the person when `e_a <= R`, `e_b <= R` and `e_a × e_a + e_b × e_b <= R × R` (the first two
  keep the squares under 10^12).
- **An obstacle** is a convex polygon of 3 to 6 integer vertices (mm × 1000), counter-clockwise, present on every
  tick; a scenario has at most 16, with ids 1, 2, ... in file order (spec D1.12, D7.7), and one person. Map each vertex `V_j` to (`a_j`, `b_j`) = (`a(V_j)`, `b(V_j)`). The footprint and the polygon are apart when
  one of these holds: `max a_j < −L`; `min a_j > 0`; `max b_j < −H`; `min b_j > H`; or, for some edge from vertex j to
  vertex j+1 (the last vertex to the first), with `n = (b_(j+1) − b_j, a_j − a_(j+1))` and `V·n = a × n_a + b × n_b`,
  the four corners K of the footprint, (−L, −H), (−L, H), (0, −H) and (0, H), all have `K·n` below the smallest
  `V_i·n` of the mapped vertices, or all above the largest. Otherwise they meet (touching counts). Bound: a mapped
  coordinate is at most 2.6 × 10^9 um and an edge under 1.42 × 10^8 um, so each `V·n` is under 7.4 × 10^17.
- **Contact** (at tick k, tick 0 included, after the physics step): every present obstacle that the footprint meets
  and that has no contact recorded yet gets one contact record at tick k, the person first, then the polygons in id
  order (their file order, 1 first; spec D7.7). The first contact tick latches the robot: v = 0 and w = 0 from tick
  k+1 on, whatever is commanded. x, y and θ are not clamped (an overlap of at most one tick's motion stays visible).

### The scan (spec D1.3, D6.5)
- **The true scan** at tick k holds 33 ranges in mm. Beam i leaves the front centre F = (`x_k`, `y_k`) along
  `β_i = θ_k + (i − 16) × 2^25`.
- If the footprint meets any present obstacle at tick k (the tests above, whether or not a contact is latched), every
  beam's range is 0.
- Otherwise each present obstacle the beam hits gives a range in mm (below), and the beam's range is the smallest of
  them, at most 10000; a beam that hits nothing reads 10000. With `c = cos β_i` and `s = sin β_i`:
  - **the person** (centre C, radius R): with (D_x, D_y) = C − F, `p = D_x × c + D_y × s` and
    `q = D_y × c − D_x × s` (both exact). The beam's line meets the circle when `|q| <= R × 2^30`. Then
    `g = isqrt(R × R − tdiv(q, 2^30)^2)` and `p_u = tdiv(p, 2^30)`: if `p_u + g < 0` the circle is behind and is not
    hit; else the hit distance is `max(p_u − g, 0)` um and its range `ceil(max(p_u − g, 0) / 1000)` mm;
  - **a polygon**: each edge from `V_j` to `V_(j+1)` in the beam's frame, `(u, w) = (a(V), b(V))` with θ replaced by
    `β_i`. The edge crosses the beam's line when `min(w_j, w_(j+1)) <= 0 <= max(w_j, w_(j+1))`. If `w_j = w_(j+1)`
    (both 0: the edge lies on the line), it is hit when `max(u_j, u_(j+1)) >= 0`, with range
    `ceil(max(min(u_j, u_(j+1)), 0) / 1000)`. Otherwise, with `N = u_j × w_(j+1) − u_(j+1) × w_j` and
    `D = w_(j+1) − w_j`, both negated when D < 0, it is hit when `N >= 0`, with range `ceil(N / (D × 1000))`. For a
    crossing edge, `|w_j|` and `|w_(j+1)|` are at most the edge's length (under 1.42 × 10^8 um), so |N| stays under
    7.4 × 10^17.
- **The reported scan** at tick k, with L = `lidar_latency_ticks`: if `k >= L`, it is valid, its measured tick is
  k − L and its 33 ranges are the true scan of tick k − L; if `k < L`, it is invalid: valid 0, measured tick 0, every
  range 10000. During F6 ("Keys new in v5") it is the reported scan of tick `f6_at_tick − 1`, all 33 ranges.
- The reading of `/dev/sim/lidar` (contract version 1) is beam 16 of the reported scan with the scan's valid and
  measured tick; TRACE's `range_true_mm` is beam 16 of the true scan.

### The goal (spec D1.7)
With `goal=x1,y1,x2,y2` (mm, `x1 < x2`, `y1 < y2`), the front centre is in the goal at tick k when
`x1 × 1000 <= x_k <= x2 × 1000` and `y1 × 1000 <= y_k <= y2 × 1000` (edges included). The plant records the first
such tick (tick 0 included); from that tick on the TRACE `goal` field (spec D8.2) is 1. A 1D file has no goal.

### Order within a tick
Step 3 of "Ticks" sets `v_k`, then `w_k`, then position and heading; step 4 is the contact check, then the goal check;
step 5 makes the true scan of tick k and the reported scan. The other steps are unchanged.

### Today's aisle as the special case
At y = 0, heading 0, every yaw rate 0, a point person at (p, 0) and no obstacle and no goal:
- every command's yaw rate is 0, so `w_k = 0` and `θ_k = 0` on every tick, and `φ = 0`;
- `cos 0 = 2^30` and `sin 0 = 0`, so `x_k = x_(k−1) + tdiv(d × 2^30, 2^30) = x_(k−1) + v_k / 100` and `y_k = 0`: the
  position rule of "Physics";
- `a = p − x` and `b = 0`, so with R = 0 the footprint meets the person exactly when `−600000 <= p − x <= 0`, that is
  `x − 600000 <= p <= x`, for any width: the contact rule of "Person and contact", with its latch;
- beam 16 has `c = 2^30` and `s = 0`, so `q = 0` and its hit distance is `p − x` when `p >= x`: the range
  `min(ceil((p − x) / 1000), 10000)`, 0 inside the footprint, and 10000 for a person behind the footprint: the true
  range of "Lidar"; the latency, the invalid reading and F6 are applied as there.
<!-- T-15 DRAFT SECTION END -->

### 1.9 The choices in the draft (each asked in section 9)
- **(choice) Contact after the latch.** The draft records every obstacle's first contact, also after the latch (a
  person appearing inside a robot stopped against a shelf is recorded, as "Person and contact" records a person
  appearing inside the footprint today). Other option: only the obstacles met at the first contact tick. In a 1D run
  both are today's rule (one obstacle).
- **(choice) Every beam 0 while the footprint meets an obstacle.** This carries today's "0 means inside the
  footprint" over to every beam. Other option: only the beams that hit that obstacle.
- **(choice) Rounding toward zero in the frame** (`tdiv`), for every coordinate, so the rules are symmetric left and
  right and C's `/` gives it directly. The person's beam test compares q before rounding, so a point person is hit
  only by a beam pointing exactly at it (with `tdiv` first, a point person within about 20 um of the front would also
  show on beams 15 and 17).
- **(choice) One yaw limit dw for speeding up and slowing** (spec D1.11 has one key), used in the velocity rule's
  shape.

## 2. Q-P2: how each 1D rule and each exactness point comes out of Q-P1's rules
1. **The step** (`docs/scenario-format.md:116`, `x_k = x_(k−1) + v_k / 100`): with every command yaw 0 (a v1 command
   is yaw 0; YAW refuses any other in a 1D-form run) and `w_0 = 0`, the yaw target is `W(0) = 200 × tdiv(0, 200) = 0`
   on every tick and the velocity rule from 0 toward 0 gives 0, so `w_k = 0`; then `φ = θ_(k−1) + 0` and
   `θ_k = θ_(k−1) + 0` keep `θ = θ_0 = 0`. `sin_cos(0)`: q = 0, u = 0, t = 0, `t2 = 0`, every h = 2^30, `S = m(0, 2^30)
   = 0`, `C = 2^30 − 0 = 2^30`. `d = v_k / 100` is exact (every `v_k` is a multiple of 100,
   `docs/scenario-format.md:118-119`), `d × 2^30` is divisible by 2^30, so `tdiv` gives d: `x_k = x_(k−1) + v_k / 100`;
   `d × 0 = 0`: `y_k = y_0 = 0`.
2. **The footprint** (`docs/scenario-format.md:124-126`, `x_k − 600000 <= p <= x_k`): the frame at θ = 0 is
   `a = tdiv((p − x) × 2^30 + 0, 2^30) = p − x`, `b = tdiv(0 − (p − x) × 0, 2^30) = 0`. With R = 0: `e_b = 0` (since
   `|b| = 0 <= H` for every H >= 0, any width), `e_a = 0` exactly when `−L <= p − x <= 0`; the test `e_a <= 0, e_b <= 0,
   0 <= 0` holds exactly then.
3. **The range rounded up and capped** (`docs/scenario-format.md:134`, `min((p − x_k + 999) / 1000, 10000)`): beam 16
   has `β = θ + 0 = 0`, `c = 2^30`, `s = 0`, so `p_beam = (p − x) × 2^30`, `q = 0 × 2^30 − (p − x) × 0 = 0`;
   `|q| <= 0` holds, `g = isqrt(0) = 0`, `p_u = p − x`. If `p >= x`: hit at `p − x`, range
   `ceil((p − x) / 1000) = floor((p − x + 999) / 1000)` mm, then the beam's minimum is capped at 10000. If p < x: the
   footprint rule applies first (next item) or `p_u + g = p − x < 0` and the circle is behind: 10000.
4. **The range 0 inside the footprint** (`docs/scenario-format.md:135-138`): the footprint meets the person (item 2)
   exactly when `x − 600000 <= p <= x`, and then every beam is 0; `p = x` gives 0 by both rules, as today.
5. **The lidar maximum 10000**: no hit (a person behind the footprint, or not present) reads 10000, and no beam reads
   more; the invalid reading (`k < L`) is 10000 on every beam.
6. **The contact latch** (`docs/scenario-format.md:125-131`): one obstacle (the person), its first contact tick, v = 0
   from the next tick; the draft adds w = 0, which is already 0.
7. **Exactness point 1** (`docs/evidence/S-01/plant-2d.md:193`, cos 0 = 2^30, sin 0 = 0): item 1's evaluation.
8. **Exactness point 2** (`plant-2d.md:194`, `trunc(v/100 × 2^30 / 2^30) = v/100` for every reachable v): item 1's
   `tdiv(d × 2^30, 2^30) = d` for every multiple of 100 in −2000000 .. 2000000 um/s (|d| <= 20000).
9. **Exactness point 3** (`plant-2d.md:195`, w stays 0 with every command yaw 0, v1 commands and lease expiry): item 1;
   lease expiry, close and open set `cmd_w = 0`, so `T_w = 0` in every state.
10. **Exactness point 4** (`plant-2d.md:196`, the centre beam equals today's range for a point person at y = 0):
    items 3-5; latency and F6 act on the whole scan, so on beam 16 as on today's reading.
11. **Exactness point 5** (`plant-2d.md:197`, the footprint equals today's contact for a point person at y = 0, any
    width): item 2.
12. **D1.1's half-step point** (Requirement 1.A, `docs/spec-v1.md:134-135`): at w = 0, `φ = θ_(k−1) + 0 / 200 =
    θ_(k−1)` exactly; and for any w the yaw rule keeps w a multiple of 200, so `w / 200` is an integer and
    `θ_k − θ_(k−1) = 2 × (φ − θ_(k−1))` modulo 2^32.

## 3. Q-P3: the listing and the proposed exclusions
**Command** (repository root, inside the sandbox, read-only; output committed as `listing.txt`):
```
env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-15/listing.py 2ac2596 > build/t15/listing-rerun.txt 2>&1 < /dev/null
```
rc=0 (the rerun after the move to T-15, byte-identical to the first run's output: `rename.txt`). It read commit
`2ac2596612b6e98448ea8f9ab1818f3e82420b40` from git's objects, and today's
`tests/host/sim_model.py` (sha256 `79d379d8…`, checked equal to the commit's blob `9877eb10…`). Its trial column is
the identity comparison run through **today's** 1D model (section 3.3): the harness tried on the old code first.

### 3.1 Counts (from `listing.txt`'s COUNT lines)
- **Run folders** (`docs/evidence/*/runs/*/`): 133; 94 hold simd sections (T-02 36, T-03a 11, T-03b 16, T-03c 6,
  T-04b 15, T-04c 2, T-04d 5, T-05 3); 986 sections: T-02 339, T-03a 129, T-03b 219, T-03c 85, T-04b 105, T-04c 25,
  T-04d 50, T-05 34. By form: T-02 form 339, T-03a form 163, the committed form (T-03b, `f4_at_tick` on SCENARIO) 484,
  T-07 form 0.
- **Committed records outside `runs/`** (excerpts and serial logs of later runs): 48 files with simd sections; 307
  sections: S-02 214, SP-02 30, T-04f 30, T-07 20, T-07b 13. By form: the committed form 274; T-07 form 33, of which
  14 with no F6/F7/F8 key, 5 with F6, 10 with F7, 4 with F8.
- Not records and not read as runs: 29 code or document blobs that quote a BEGIN marker (`listing.txt` line 3 names
  them) and 7 data files with no simd section of their own (test outputs and review transcripts that quote one:
  `T-02/s5-timing.txt`, `T-03c/redgreen-m2.txt`, `T-07/m1/red-simd-source.txt`, `T-07/m2/red-simd-source.txt`,
  `T-07/m2/red-test_t07_f6.txt`, two `reviews/raw/*/codex-events.jsonl`; each `simd_sections=0`).
- In all: 142 files (94 run folders' serial logs and 48 records), 1293 sections.

### 3.2 What today's model replays (the trial)
- Every section that is not from a mutant build replays SAME except one: runs 472 of 473, records 307 of 307.
- Mutant builds (`deploy-manifest.txt` `mutant=` not `none`): 415 SAME, 56 DIFF, 29 refused by the model, 13 with
  a broken section.
- **Proposed exclusions: 99 sections**, every `PROPOSED-EXCLUSION` line of `listing.txt` (`grep -c` printed 99), by
  reason:
  - **14 sections that are not complete** (no END marker, a nested BEGIN, END rc 3 or 4, `complete=0`): 1 not a mutant
    build (`T-03b/runs/lab-20261115T170509Z` simd.I1: no END marker, the next section begins inside it), 11 of m16's
    three runs (7 unended sections of `lab-m16-20261113T150254Z`; C7-replay rc=4 and L2 rc=3 `lost` > 0 in each of
    the other two), 2 of m23 (simd.I1 unended in `T-03b/.../lab-m23-20261115T214900Z` and
    `T-03c/.../lab-m23-20261116T232547Z`). A replay cannot reproduce a section that has no end or lost records.
  - **85 sections of mutant builds whose mutation changes a rule the model states**, each mutant's own description in
    its committed plan or mutation table: m1 "no lease expiry" (13: 11 DIFF, first difference the state OK where the
    lease gives EXPIRED, and 2 refused: an ACCEPT after the lease ran out), m10 "lease counted in wall time" (12 DIFF,
    state), m3 "seq check off" (4 refused: an ACCEPT with an old seq), m5 "no latch: a valid command on an EXPIRED
    connection is accepted" (4 refused), m8 "lidar latency off by one" (19 DIFF: `rep_valid`), m9 "brake limit
    ignored (instant stop)" (14 DIFF: v), m16 "log latency ignored: every write replied at once" (8 refused: a LOG line
    against the log rule), m19 "log reply one tick late" (11 refused: LOG) (`docs/evidence/T-02/mutation.md:19-28`,
    `docs/evidence/T-03a/plan.md:493-496`).
- So the identity of A6 would print `folders=142 sections=1293 same=1194 excluded=99` with today's 1D behaviour
  (section 3.3's rule), if the lead rules the records in (section 9 item 2) and the exclusions as listed.

### 3.3 The identity script (after the ruling; `docs/evidence/T-15/identity.py`)
- Reads every listed section from git's objects at the read-at commit `2ac2596` (never the working tree) and the
  model from the working tree. Its own section reader: marker pairs, rc, CR removed, an excerpt's `N: ` or `N | `
  prefix removed with the numbers checked consecutive; for each section that `host/evidence.py` can parse (every form
  but T-07), it also checks that the parser gives the same lines (a reader that disagrees fails closed).
- Before any comparison: the section exists, is non-empty, holds TRACE 0 .. ticks_total once each and one SUMMARY;
  the fixture's sha256 equals the SCENARIO line's (found among the commit's blobs of that base name, or at the run's
  manifest commit).
- Replays through the model in 1D mode from the fixture and the section's own accept-log lines (WRITER plain, ACCEPT,
  LOG, FAULT F2/F3/F8), and compares: LAUNCH; TRACE without `wall_ns`; CONTACT; FAULT; WRITER (witness removed);
  ACCEPT; LOG; SUMMARY without `stall=` and `max_lateness_ns=`. STALL, CYCLE, CLIENT, DENIED and wall times are not
  compared (`docs/trace-format.md:149-158`); SCENARIO's `mode` is not compared. This is `plant_identity.py` b1's
  REPLAYED set (`docs/evidence/T-04d/tools/plant_identity.py:42`) less STALL and SUMMARY's two timing fields, plus
  LAUNCH, which the T-07 form's claim compares.
- The ruled exclusion list is a committed file, one line per section (path, name, reason, the expected kind of first
  difference). The script fails when a listed section does not exist, when an excluded section replays SAME (the
  exclusion would be wrong), or when its first difference is not of the listed kind; a mutant's DIFF counts only from
  the rule the mutant changes (CLAUDE.md, T-02 S5).
- Last line: `IDENTITY=PASS folders=<n> sections=<m> same=<s> excluded=<e>`, PASS only when s = m − e and e is the
  ruled list; else `IDENTITY=FAIL ...` with the first DIFF.

## 4. Q-P4: every file that imports `sim_model`, what it uses, and how it stays unchanged
Listed by `git grep -n -E '(import|from) +sim_model'` and the names each uses (`grep -o 'sim_model\.[A-Za-z_0-9]+'`):

| File | Uses |
|---|---|
| `tests/host/test_sim_core.py` | `KEYS`, `in_footprint`, `log_text`, `next_velocity`, `random_case`, `rng_for`, `run` (`.rows`, `.contact`), `scenario_text`, `true_range_mm`; `check_case` (`:215-231`) compares the C core's TRACE rows with `run(sc, log).rows` and its contact |
| `tests/host/test_sim_log.py` | `KEYS`, `log_done_ok`, `log_text`, `log_write_line`, `random_case`, `random_log_writes`, `rng_for`, `scenario_faults`, `scenario_text`, `to_t02_form` |
| `tests/host/test_fixtures.py` | `parse_scenario`, `run` (`.rows`, `.contact`, `.events`), `scenario_text` |
| `tests/host/test_t07_f6.py` | `launch_line`, `log_text`, `random_case`, `rng_for`, `run` (`.rows`), `scenario_faults`, `scenario_text` |
| `tests/host/test_t07_form.py` | `cycle_ticks`, `launch_line`, `log_text`, `parse_scenario`, `random_case`, `rng_for`, `scenario_text`, `to_committed_form` |
| `tests/host/test_sim_replay.py` | `log_latency`, `parse_scenario`, `to_t02_form` |
| `tests/host/test_t07_grammar.py` | `parse_scenario`, `scenario_text` |
| `tests/host/test_lab_judge.py` | `log_latency`, `parse_scenario` |
| `tests/host/test_a6_lab.py`, `tests/host/checker_lab.py` | `parse_scenario` |
| `docs/evidence/T-07/readout.py`, `docs/evidence/T-03c/mutants_m2.py` | `parse_scenario`, `run` (`.rows`); `log_latency` (committed records of their cards, not run by the suite) |

How the 2D model keeps each unchanged:
- Every name above keeps its signature and its result for a 1D scenario. `Run.rows[k]` stays today's 11-field 1D
  TRACE tuple (`tests/host/sim_model.py:241-242`), so `check_case`'s C-against-model comparison of today's 1D core
  (`tests/host/test_sim_core.py:215-231`) and every `.rows` use stay as they are. `Run.contact` stays the first
  contact tick, `Run.events` the accepted WRITER/ACCEPT events.
- `random_case`, `random_log_writes` and `rng_for` are not touched, byte for byte, so every seeded case is the same.
- New, beside them: `Run.rows2d[k]` = (`y_um`, heading, w, `cmd_w`, goal, the 33 reported beams), `Run.contacts` (each
  contact's tick and what: `person` or an obstacle id), `Run.goal_tick`, and the rule functions of section 1
  (`sin_cos`, `tdiv`, `isqrt`, `yaw_target`, `yaw_step`, `heading_from_mdeg`, the frame, the two meet tests, the beam
  casts). `Motor.accept(tick, seq, v, w=0)` gains an optional yaw rate; `Motor.reason(...)` names the first failing
  check in the contract's order (EXPIRED, VELOCITY, YAW, SEQ; the writer slot as today). The yaw limit is 0 unless the
  scenario dict has a 2D key.
- `parse_scenario` and `scenario_text` stay 1D (the 2D keys' grammar is P2D-3's); the 2D tests build scenario dicts
  directly, with the 2D keys of spec D7.1 (`obstacle` a list of vertex lists, `goal` a 4-tuple). No caller passes
  such a dict today.
- **The checker shares no code with the plant (R53).** No `checker/` file changes; `tests/host/test_checker_independence.py`
  (`:48`, `FORBIDDEN_NAMES` holds `sim_model`; its audit-hook class checks the files the checker opens) runs in every
  suite. `identity.py` is under `docs/evidence/T-15/`, not `checker/`.

## 5. Q-P5: the overflow bounds
**Domain:** inputs 0 .. 100000 mm (1 × 10^8 um) in x and y; at most 60000 ticks of at most 20000 um, so robot
coordinates within ±1.3 × 10^9 um and any difference of a robot coordinate and an input coordinate at most
1.3 × 10^9 um; |v| <= 2000 mm/s; |w| <= W(2000) = 1367130000 units/s; R <= 10^6 um; polygon edges under
1.42 × 10^8 um. From `plan_arith.txt` (`python3 -I -B docs/evidence/T-15/plan_arith.py`, rc=0), each against
2^63 ≈ 9.22 × 10^18:

| Formula | Largest intermediate | Share of 2^63 |
|---|---|---|
| trig: `u × HALF_PI_Q30` (measured over the A4 angles) | 905502432224608256 | 0.098 |
| trig: each `m(a, b)` product (measured) | 815238616530555672 | 0.088 |
| heading: `robot_heading_mdeg × 2^32` (359999) | 1546183931592704 | 1.7e-4 |
| yaw: `c × 683565`, `A × 683565` | 1367130000; 13671300000 | 1.5e-9 |
| position: `d × cos φ` | 21474836480000 | 2.3e-6 |
| frame and beams: `dx × c + dy × s` | 2791728742400000000 | 0.30 |
| circle: `R × 2^30`; `R × R` | 1073741824000000; 10^12 | 1.2e-4 |
| polygon: `V·n`; ray-edge N | 735391072000000000 each | 0.080 |

The frame's product sum is the largest (30% of 2^63). No intermediate needs more than 63 bits; C needs no `__int128`.

## 6. Q-P6: the tests, the A4 bound, the identity seeds and mutants
### 6.1 Host tests (`tests/host/test_sim_model_2d.py`, new; picked up by `tests/host/run.py tests/host`)
Each is written before the model code and shown red on today's model (an attribute missing is a FAIL for its reason),
then green; each failure message starts with its tag (CLAUDE.md, T-04c).
- **A3** (exactness): `E1` sin 0 = 0, cos 0 = 2^30; `E2` the position step at heading 0 equals `v / 100` for every
  multiple of 100 in −2000000 .. 2000000; `E3` w = 0, θ = 0, y = 0 on every tick of 200 seeded 1D cases
  (`sim_model.random_case`, seeds 0-199, through the 2D state); `E4` beam 16 equals `true_range_mm` for a
  point person at y = 0 over boundary offsets (−600001, −600000, −599999, −1, 0, 1, 999, 1000, 1001, 9999000,
  9999001, 10000000, 10000001) and 2000 seeded ones; `E5` the footprint test equals `in_footprint` for the same
  offsets at widths 0, 1, 500000 and 2000000 um; `E6` D1.1's half step: φ = θ at w = 0, and `w % 200 == 0` and
  `θ_k − θ_(k−1) = 2 × (φ − θ_(k−1))` (mod 2^32) on every tick of seeded 2D cases.
- **A4** (trig): `T1` exact at 0, 2^30, 2^31, 3 × 2^30; `T2` within the bound at the 8 octant boundaries and ±1 unit
  (24 angles); `T3` within the bound at 100000 seeded angles (`random.Random(351)`); floating point only here.
  **Proposed bound: 5 Q30 units** (4.7 × 10^-9). Reason, in Q30 units at t <= π/4: Taylor remainder of sin after t^9
  under 1.9 (t^11/11! × 2^30) and of cos after t^10 under 0.2; the last `floor` of S or C under 1; the nested
  `floor`s, scaled by t <= 0.79, under 1; t's own `floor` and `HALF_PI_Q30`'s rounding under 1.1 in the angle, so
  under 1.1 in the value: 4.2 in all, rounded up to 5. Measured by `plan_arith.py`: 2.006 on the 24 boundary angles,
  2.433 on the 100000 random angles. Also measured (information, not a test): `sin(−θ) = −sin θ` and
  `cos(−θ) = cos θ` hold exactly except at the four odd multiples of 45°, where step 2's two branches meet.
- **A5** (2D cases): `C1` a full turn: w = 838860800 units/s (per tick 2^23; 1227.2 mrad/s) set on the state, 512
  ticks from θ0 ∈ {0, 12345, 2^31 + 5} return to θ0 exactly. No yaw command gives a per-tick step dividing 2^32
  (`plan_arith.txt`: "none" for 1 .. 2000 mrad/s), so this test drives the rule below the motor (section 9 item 6);
  a second part turns at W(2000) through commands and checks θ against the closed sum of its per-tick steps;
  `C2` a straight path at y = 50000 mm with the person at (p, 50000 mm): 50 seeded 1D cases shifted, rows equal to
  the 1D rows and y constant; `C3` heading a quarter turn (`robot_heading_mdeg` = 90000): x constant, y follows the
  1D x sequence, contact and beam 16 equal; `C4` a polygon contact: two obstacles, the robot driven into obstacle 2,
  contact at the tick the closed form gives, with id 2, and a case 1 um short with no contact; `C5` scans: a circle
  person R = 250 mm straight ahead (range `ceil((p − x − R) / 1000)`), a wall perpendicular ahead (beam 16
  `ceil(D / 1000)`), a person beside the path in no beam (10000 on all), a person behind (10000), an obstacle inside
  the footprint (all 0), latency L shifting the whole scan, F6 repeating it; `C6` a nonzero yaw in a 1D-form run is
  refused `YAW`, changes nothing, and VELOCITY is checked before YAW, YAW before SEQ; in a 2D-form run ±2000
  accepted, 2001 refused; `C7` the goal's first entry: tick from the closed form, edges included, the field 1 from
  then on, the robot starting inside gives tick 0; `C8` the yaw rule: W and dw values of section 1.3, toward the
  target by dw, a reversal stops at 0 first, lease expiry and contact take w to 0; `C9` (information) a turn's drift
  against a floating-point arc, printed, not asserted.
- **A7** (integers only): `docs/evidence/T-15/float_check.py` walks the model's syntax tree and refuses a float or
  complex literal, `/` or `/=`, a `float(` call and any `math` import (`import math`, `from math`); it prints each
  finding with its line. Shown red on planted copies, one per kind, and on today's file (its six literals,
  section 0). A host test runs it on the model so it stays in the suite. Section 9 item 3 asks how `random_case`'s
  literals are treated.
- The existing suite (1670 host tests, 56 hero tests at T-07b's close) must stay green: every caller of section 4.

### 6.2 The identity script's seeds and mutants (A6)
- **Mutants** (`identity.py --mutant NAME`, each a change of one model attribute made by the script after import, never
  an edit of the model's file; the script checks the attribute exists and counts that the changed code ran):
  `brake` (dv_brk + 100 um/s per tick), `lease` (11 ticks), `range` (rounded down instead of up), `heading` (θ_0 = 1
  unit), `yaw` (θ grows 1 unit per tick), each expected to make at least one section DIFF and the last line
  `IDENTITY=FAIL`; `width` (W = 0) expected to stay SAME on every section (a point person). The study's prototype
  saw the same pattern on four runs (`docs/evidence/S-01/plant-2d.md:256-264`).
- **Seeds** (`identity.py --seed NAME`, a change of one input after it is read, each expected to be refused or DIFF
  by the named check): one TRACE field changed (DIFF); one ACCEPT line dropped (DIFF); a fixture byte changed (the
  sha256 check refuses); an excerpt line number skipped (the reader refuses); an exclusion naming a missing section
  (refused); an excluded section that replays SAME (refused); an empty serial log (refused).
- Outputs committed: `identity.txt` (the run), `identity-mutants.txt`, `identity-seeds.txt`, each with its command.

### 6.3 The other acceptance scripts
- **A2** `docs/evidence/T-15/section_check.py`: extracts the ruled text by its marker lines from the committed
  ruling's file, compares it with the committed section (from its heading to the end of `docs/scenario-format.md`),
  prints SAME, and checks that `git diff 2ac2596 -- docs/scenario-format.md` holds only added lines after the old last
  line; shown red on a planted copy with one word changed and on one with a line changed above the section.
- **A8** `docs/evidence/T-15/paths_check.py`: lists every builder commit's paths on `plant-2d` after `2ac2596` and
  refuses any path the card's "Don't" names (`target/`, `tests/host/sim_replay.c`, the CHECKER_PATHS files,
  `host/freeze_check.py`, `tests/baseline/`, `checker/thresholds.json`, `target/tests/fixtures/`, any `runs/` folder,
  another card's evidence, `docs/spec-v1.md`, `docs/device-contract.md`, `docs/trace-format.md`, `docs/CONTEXT.md`,
  `docs/WORKFLOW.md`, `CLAUDE.md`, `.claude/`); `git rev-parse master` still `2ac2596`. The baseline gate at `fbc7860`
  at the close, as WORKFLOW states it.

## 7. Sequencing after the ruling (each commit on `plant-2d`, `git branch --show-current` checked first)
1. The doc section as ruled, alone: copied by script from the committed ruling's text, A2's check shown red on its
   planted copies then SAME; suite; commit.
2. The tests of 6.1 (red on today's model, recorded from a clean run), then the model (green); suite; commit.
3. `identity.py`, its seeds and mutants, its run; `float_check.py`; suite; commit.
4. A8, the baseline gate, `report.md`; suite; commit; hand-off.
Before each suite: `compgen -e | grep -c '^QNX_'` prints 0 (R311).

## 8. Assumptions
- The listing's trial used today's model; the 2D model must give the same 1D lines (section 2), which the identity
  script checks, not this plan.
- The fixtures are found by content hash among the read-at commit's blobs and the run's manifest commit; all 1293
  sections' fixtures were found (no `fixture ... not found` in `listing.txt`).

## 9. Questions for the lead
1. **Answered by R353** (`docs/tasks/T-15.md:133-156`): the card is T-15 (`locks/card` = `T-15`, the folder
   `docs/evidence/T-15/`), and hand-offs use `tools/loop/handoff.sh` again. The question as it was asked:
   **The card id and the hand-off (blocks NEXT 83 step 5).** `tools/loop/handoff.sh:54` refuses `P2D-1`, from the
   `docs/evidence/P2D-1/` path and from `--card` alike; `host/build_tools.py:260` refuses it as `locks/card` (the
   Makefile's `CARD` is then empty: only `CARD_CHECK` recipes refuse, not the suite). I change no `tools/loop` or
   `host` file in this card. Options: (a) the owner pastes `plan.md` to the lead (WORKFLOW's pre-P-01 path) and a
   ruling widens both patterns (a `tools/loop` change, P-02's or its own card) before the next hand-off; (b) the card's
   id and folder become one the pattern takes; (c) another way the lead names. Until then the plan's commit is made
   and nothing is handed off by the script.
2. **Which records count.** Requirement 1.A counts `runs` folders (133); the card names T-07 form, F6, F7 and F8 rows,
   which exist only in records outside `runs/`. Proposed: both (142 files, 1293 sections): stricter, and every record
   section replays SAME through today's model.
3. **A7 and `random_case`.** Today's model has six float literals in `random_case` (lines 330-356). Proposed (a): A7
   walks the whole file and allows float literals and `rng.random()` only inside the bodies of `random_case` and
   `random_log_writes` (test-input generators, not plant rules), and refuses any other function or module-level code
   that has one or calls those two; the generators stay byte for byte, so every seeded case stays the same. Other
   option (b): move the generators to a new `tests/host/sim_cases.py` (a circular import back to `Run`) and change
   every caller's import.
4. **The exclusion list** of section 3.2: 99 sections (14 incomplete, 85 of eight mutants whose mutation changes a
   rule the model states), with the 415 mutant sections that replay SAME kept in. Other option: exclude every mutant
   build (514 sections: the 513 of mutant builds and the one incomplete section; a simpler rule, a weaker check).
5. **The draft's four choices** (section 1.9): contact recorded per obstacle also after the latch; every beam 0 while
   the footprint meets an obstacle; rounding toward zero in the frame, with the person's beam test before rounding;
   one yaw limit for both directions.
6. **A5's full turn:** no yaw command (1 .. 2000 mrad/s) gives a per-tick step that divides 2^32, so "a full turn at
   constant w returns to heading 0 exactly" is tested with w set on the model's state (section 6.1 `C1`). Is that
   the reading of A5?
7. **SUMMARY in the identity:** compared without `stall=` and `max_lateness_ns=` (every other field, `complete` and
   the counts included), and LAUNCH compared (section 3.3). Stricter than "no SUMMARY timing"; confirm.

## 10. This plan's own evidence
- The files of this commit with their full SHA-256 are in `plan-files.sha256` (made after the last edit; section
  11): `listing.py`, `listing.txt` (1713 lines), `plan_arith.py`, `plan_arith.txt`, `float_scan.py`,
  `float-scan.txt`, `next-83.txt`, `next-84.txt`, `rename.txt` (the move to T-15, NEXT 84 step 2), `suite-plan.sh`,
  `plan.md`, `locks/card`.
- Tools: Python 3.12.3, git 2.43.0 (the lock's pinned git, run through `host/src_stamp.py`), no QNX, no QEMU, no
  compiler.
- The float scan of today's model (section 0): `python3 -I -B docs/evidence/T-15/float_scan.py`, output
  `float-scan.txt`: the six literals with their lines, the `random` import at line 19, no division.
- The suite before the commit: section 11.

## 11. The suite before this commit
- Command (repository root, in a shell with no `QNX_` name, R311): `timeout 3700 bash --norc
  docs/evidence/T-15/suite-plan.sh`. It runs `make host-test` and `make hero-test` (each with `timeout
  --kill-after`), writes only `build/t15/suite-plan-{host,hero,times}.txt`, and after the run checks
  `build/t15/plan-files.sha256` (every file of this commit but the suite's own records), so the committed files are
  the ones the suite ran beside; it also counts the kernel log's fault lines (R305). The list is committed as
  `plan-files.sha256`.
- Its records: a record that holds an absolute path (one under the home folder, the system's temporary folder or
  the Windows mounts) or the login name as a word is **left uncommitted** in `build/t15/`, never redacted; `suite-plan.txt` names it with its sha256 and
  the count of such lines, and quotes its result lines. Every other record is committed as `suite-plan-host.txt`,
  `suite-plan-hero.txt` or `suite-plan-times.txt`. `suite-plan.txt` is written after the run from the records (the
  exit lines and the runner's totals as printed). This plan states no result of its own: it is not edited after the
  suite.
- The first run of this suite (NEXT 83 step 4, with `locks/card` = `P2D-1`) failed on the card id (R353); its records
  are set aside in `build/p2d1-suite-run1/`, uncommitted (its host record holds absolute paths in two tracebacks);
  `suite-plan.txt` quotes its result lines and the records' sha256.

## UNVERIFIED
- The draft section's text against the tests that read `docs/scenario-format.md`: checked by reading their code
  (section 0), not by running them on a file holding the draft (the section is not in the file yet).
- The A4 bound's derivation (section 6.1) is arithmetic by hand; only the measured errors come from a run.
- Whether `C` (P2D-2) and the checker (T-12) can each implement the draft from the text alone: not tried.
- The 2D model's 1D identity: predicted by section 2, shown only for today's model (section 3.2).
