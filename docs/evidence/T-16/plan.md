# T-16 plan (working title P2D-2): the 2D plant in simd's C core, equal to the model, 1D identical

Card `docs/tasks/T-16.md` (with R356), NEXT 86 (`next-86.txt`, sha256 `4c0788c1…` = the hash next.sh printed).
Builder: Opus 5.5 / xhigh. Branch `plant-2d`; `git rev-parse master` prints `2ac2596`. **Read at HEAD
`0a6381631406df7efd10e8938ed3d08e30c6a96f`** (the owner's commit of this card). `target/` and
`tests/host/sim_replay.c` equal `2ac2596`'s (`git diff --quiet 2ac2596 -- target/ tests/host/sim_replay.c`, rc 0).
This is the plan only: no core code, no driver, no test is written. One plan script was written and run, read-only on
the repository (it writes only `build/t16/trial/`): `c_trial.py` (Q-P4), committed with its record `c-trial.txt`.

## 0. Facts found while reading that the plan depends on
1. **Who includes the core.** `target/sim/simd.c:82` (`#include "sim_core.h"`) and `target/include/sim_marks.h:22`,
   which only simd includes (`simd.c:85`). `sim_scenario.h` is included only by `sim_core.h:38`.
   `target/tests/sim_test.c:21-22`, `target/tests/lab_test.c:39-40` and `target/include/sim_trace_read.h:3-4` say they
   include neither header; `tests/host/test_fixtures.py:351` and `tests/host/test_lab_judge.py:390` check it.
   `tests/host/contract_layout.c:11-14` includes only the contract headers. On the host the core is built by
   `tests/host/sim_host.c:40` (`test_sim_core.py:31` and others), `tests/host/sim_replay.c:24` (`test_sim_replay.py`;
   `host/replay.py` for a6's rule 9, at each run's own commit; `host/baseline_gate.py`), `tests/host/ctrl_model.c:27`
   (`test_ctrl.py:31`, the controllers' loops on the real core) and `tests/host/sim_marks_host.c:16-17`
   (`test_t04d_r166_marks.py:27`): all in the suite, all 1D, so A4's suite covers each (`git grep` of the includes).
2. **What simd reads from the core:** `sim_init` (`simd.c:898`), `sim_start` (`:992`), `sim_tick` (`:733`),
   `sim_cmd_apply` with the 12-byte v1 command (`:307`), `sim_lidar_read` (`:412`, `:457`; it reads `rec[tick]`'s
   `rep_valid`, `rep_tick`, `range_rep_mm`, `sim_core.h:768-778`), the printers. It never reads a 2D field, and "a
   12-byte v1 command is a command with yaw 0" (`docs/scenario-format.md:322`).
3. **`sim_replay.c`** (guarded by the baseline at `fbc7860`) uses only `sim_scenario_parse`, `sim_replay_parse`,
   `sim_init`, `sim_start`, `sim_tick`, `sim_print_head`, `sim_print_trace`, `sim_exit_code` (`sim_replay.c:13-16`,
   `:75-134`) and never `sim_new_form`, so it prints the committed forms: no LAUNCH, no CYCLE (`sim_core.h:1007-1008`).
4. **Committed mutant patches on the core.** 16 patch files change `sim_core.h`: T-02's m1-m10, m12, m13, m14, T-03a's
   m19 and the host mutants h1, h2. Each applies today with `patch --dry-run --fuzz=0` on a copy of `target/` (tried
   this session; m17, m18 and m23 need fuzz today, but they change `simd.c` and `runner.c`, which this card does not
   touch). `tests/host/test_mutants.py:57-73` dry-runs every patch (default fuzz); `tests/host/test_sim_core.py:356-373`
   applies h1 and h2 (the footprint's two edges in `sim_in_footprint`, `sim_core.h:253-256`) and needs the footprint
   edge tests to catch each. Changed lines: `sim_rule_lease`'s `if` (m1, m10; `:405`), `sim_rule_writer_opened`
   (m13, m14; `:338-339`), `sim_reject` (m2), the SEQ check (m3; `:388`), the EXPIRED and size checks (m5, m7;
   `:367-370`), `sim_writer_can_open` (m4, m6; `:325`), `uint64_t lat = …` (m8; `:800`), the brake in
   `sim_next_velocity` (m9; `:224-235`), the STALL test (m12; `:967`), the log due tick (m19; `:452`),
   `sim_in_footprint` (h1, h2; `:255`).
5. **Source guards that read the core's text** (`tests/host/test_simd_source.py`): `float_problems` (`:252-261`) over
   `sim_core.h`, `sim_scenario.h`, `sim_sha256.h`, `sim_motor.h`, `sim_lidar.h` (`:59-60`); the rules' wall-free check
   (`:185` on) with `WALL_TOKEN` (`:98`: `now`, `wall*`, `gap*`, `*_ns`, `*_NS`, `clock*`, `time*` may not appear in a
   rule or a function a rule calls) and `RULE_FIELD` (`:99-101`, the rule state the wall side may not touch); mutation
   anchors that must occur once, among them `    sim_rule_lease(s);\n` (`:627`), `    over = sim_rule_tick(s);\n`
   (`:621`) and `static inline int sim_rule_lease(struct sim *s)` (`:624`). New code repeats no anchor line (T-07),
   and no new name in a rule holds a `WALL_TOKEN` word (the separating-axis code names no `gap`).
6. **YAW.** The spec: "refused with reason `YAW` (EINVAL)" (`docs/spec-v1.md:398`); the section: reason 7 `YAW`,
   checked right after `VELOCITY` (`docs/scenario-format.md:320-323`). `target/include/sim_motor.h:45-51` has reasons
   0-6; reason 7 is in no contract header (contract version 5 is T-11's).
7. **The model's 2D interface**, read for the driver's and the tests' forms (Q-P3); its rule bodies were not opened
   (Q-P2): `Run(sc, full_scan)`, `.apply(entry)`, `.step()`, `.rows`, `.rows2d`, `.scans`, `.contacts`, `.goal_tick`,
   `.mid`, `.m.reason(seq, v, w)` (`tests/host/sim_model.py:449-495`, `:510-596`); the 2D keys `KEYS2D` (`:221-222`); a
   dict is 2D when it holds any of them (`:225-227`); a 2D dict without `yaw_accel_mrad_s2` uses 4000 (`:29`).
   `random_case` makes 1D cases only (`:623`). T-15's 2D test helpers `sc2d`, `drive_log`, `x_closed`,
   `t2_angles`, `t3_angles` are in `tests/host/test_sim_model_2d.py:32-81`.
8. **A cost measured this session:** the model ran one 200-tick 2D case (4 polygons, a radius-300 person, the full
   scan) in 0.082 s.
9. **gcc 13.3.0's undefined-behaviour sanitizer works here:** `-fsanitize=undefined -fno-sanitize-recover=all` stopped
   a planted int64 overflow with rc 1 (this session).
10. **Not guarded and not CHECKER_PATHS.** The baseline at `fbc7860` guards 19 paths, among them `lab_judge.h`, the
    fixtures f0-f5 and `sim_replay.c`, not `sim_core.h` or `sim_scenario.h` (`git show
    fbc7860:tests/baseline/verdicts.json`). `CHECKER_PATHS` (`host/freeze_check.py:49`) = `checker`,
    `docs/checker-rules.md`, `host/evidence.py`, `host/a6_check.py`: none is changed.

## 1. Q-P1: where each 2D state and input lives, and why no 1D byte changes
### 1.1 The inputs: new fields of `struct sim_scenario` (`sim_scenario.h:48-68`), appended after `f8_at_tick` (`:67`)
| Field | Type | Value in a 1D run (the parser's `memset`, `sim_scenario.h:143`) | Section |
|---|---|---|---|
| `plant_2d` | `uint32_t` | 0: the 1D form, yaw limit 0 (1: the 2D form, limit `SIM_MOTOR_WMAX`) | `:275-276`, `:323` |
| `robot_start_y_mm` | `uint32_t` | 0 | `:284` |
| `robot_heading_mdeg` | `uint32_t` | 0 (0 .. 359999 in a 2D case) | `:284-286` |
| `person_y_mm`, `person_radius_mm` | `uint32_t` | 0, 0 (a point person on the line y = 0) | `:345-347` |
| `yaw_accel_mrad_s2` | `uint32_t` | 0; unused in a 1D-form run, where every `T_w` and `w_k` is 0 | `:310`, `:323` |
| `n_obstacles`, `obstacle[16]` | `uint32_t`, `struct sim_obstacle` | 0 (each: `n_vertices`, `x_mm[6]`, `y_mm[6]`) | `:351-353` |
| `has_goal`, `goal_x1_mm` .. `goal_y2_mm` | `uint32_t` | 0 (no goal) | `:389-391` |

New constants beside them: `SIM_OBSTACLES_MAX` 16, `SIM_POLY_VERTICES_MAX` 6, `SIM_PERSON_RADIUS_MAX_MM` 1000.
`sim_scenario_parse` (`:137-400`), its helpers (`:70-131`), `sim_f6/7/8_declared` (`:403-417`) and
`sim_scenario_format` (`:420-471`) are not edited: no key reaches a new field (R356 item 2; the 2D keys are T-17's),
and the `memset` at `:143` leaves every new field at its 1D value. The host driver (Q-P3) sets them for a 2D case.

### 1.2 The state: new fields of `struct sim` (`sim_core.h:141-174`), appended after `cyc` (`:172`)
`y_um` (`int64_t`), `theta` (`uint32_t`, a binary angle), `w` (`int64_t`, units/s), `cmd_w_mrad_s` (`int32_t`),
`mid` (`uint32_t`, the half-step heading φ of the last step), `dw` (`int64_t`), `person_y_um`, `person_r_um`
(`int64_t`), `met` (`uint32_t`, bit 0 the person, bit i obstacle i: a contact is recorded), `met_tick[17]`
(`uint64_t`), `goal_reached` (`int`), `goal_tick` (`uint64_t`), and `rec2d` (a pointer, NULL by default). The
existing `contact` and `contact_tick` keep the latch (the first contact of any obstacle), so the CONTACT line and
SUMMARY's `contact=` (`:1283-1286`, `:1358-1369`) read what they read today; `x_um`, `v_um_s` and `person_um` keep
their meaning. `sim_init` (`:893-911`) sets `y_um`, `theta` (the heading conversion), `dw`, `person_y_um` and
`person_r_um` from the scenario; a 1D scenario gives 0 for each but `dw`, which takes no part (1.1).

### 1.3 The per-tick records
- `struct sim_tick_rec` (`:67-79`) is not changed (48 bytes; a `_Static_assert` is added, stricter), so simd's
  per-tick memory (`simd.c:890`) is the same in every run.
- A new `struct sim_tick2d_rec` (y, w, θ, φ, `cmd_w`, goal, the 33 true and the 33 reported ranges) lives in an array of
  `ticks_total + 1` that a caller may give with a new `sim_full_scan(s, rec2d)`, as `sim_new_form` gives `cyc`
  (`:1009-1012`). With `rec2d` the core computes every beam and the reported scan from `rec2d`'s earlier ticks (the
  latency; F6's repeat of tick `f6_at_tick − 1`'s reported scan). With `rec2d` NULL (simd, `sim_replay.c`,
  `sim_host.c`) it computes beam 16 only, the one the 1D record holds, as the model does for a 1D scenario (T-15
  report deviation 4, accepted by R355); question 9.2.

### 1.4 Why no 1D byte changes
- The printers are not edited: `sim_print_head` (`:1225-1239`), `sim_print_launch` (`:1248-1251`), `sim_print_trace`
  (`:1254-1371`), `sim_scenario_format`. They read today's fields only; no 2D line exists.
- The 1D values give today's numbers by the section's special case (`docs/scenario-format.md:397-406`): θ = 0 and
  w = 0 on every tick (v1 commands, a 1D-form yaw limit 0), cos 0 = 2^30 and sin 0 = 0, so
  `x_k = x_(k−1) + tdiv(d × 2^30, 2^30) = x_(k−1) + v_k / 100` and y = 0; the footprint meets a point person at y = 0
  exactly when `x − L <= p <= x`; beam 16 is today's range; the latency and F6 act on beam 16 as on today's reading.
- The contract headers (`sim_motor.h`, `sim_lidar.h`, `sim_ctl.h`, `sim_log.h`) are not edited. `SIM_MOTOR_WMAX` and
  `SIM_MOTOR_REASON_YAW` (7) are defined in `sim_core.h` for the core's rule; their contract text is T-11's.
- Shown, not assumed: A4's suite, the identity through C (section 4) and `core_same.py` (section 6.3: the old core and
  the branch core, byte for byte, on every committed section's inputs).

## 2. Q-P2: the C is written from the section's text (R356 item 1), and how the plan shows it
- **The source** is `docs/scenario-format.md:249-406` at `0a63816` (sha256 `e2d3ed5f…`, T-15's committed section).
  Each new function carries a comment naming its subsection and lines. Each formula keeps the text's operand order and
  its stated rounding: `floor(a / b)` (a >= 0) is C's `/` on non-negative `int64_t`; `tdiv` is C's `/` on signed
  `int64_t` (R356 item 4; C11 6.5.5: truncation toward zero); `ceil(a / b)` is `(a + b − 1) / b`; `isqrt` is any
  method giving the largest r with r × r <= n (a bitwise method on `uint64_t`).
- **The map**, rule by rule: `sim_sin_cos` ("Sine and cosine", `:288-305`, steps 1-4 and both nested polynomials in
  the stated order); `sim_heading_from_mdeg` (`:284-286`); `sim_yaw_units` W(c) and `sim_yaw_step` dw (`:308-311`); the
  yaw rule in `sim_rule_tick` with `sim_next_velocity(w, T_w, dw, dw)`, the velocity rule with both limits dw
  (`:312-317`); the yaw command (`:318-323`, below); the position and heading step (`:325-333`); `sim_frame`
  (`:335-340`); `sim_person_meets` (`:343-350`); `sim_poly_meets` (`:351-358`, the four axis tests and every edge's
  normal); contact (`:359-362`, the person first, then polygons by id, every first contact also after the latch); the
  scan: `sim_beam_person`, `sim_beam_poly` (`:364-381`); the reported scan (`:382-386`); the goal (`:388-391`); the
  order within a tick (`:393-395`).
- **The yaw command.** A new rule `sim_rule_cmd_apply_yaw(s, c, w)`: when MAGIC, VERSION and VELOCITY would pass and
  `|w|` is above the run's limit (0 in the 1D form, `SIM_MOTOR_WMAX` in the 2D form), it refuses with reason 7 `YAW`
  and EINVAL (spec `:398`); otherwise it calls today's `sim_rule_cmd_apply(s, c)` (unchanged: MAGIC, VERSION,
  VELOCITY, SEQ, acceptance) and, on acceptance, sets `cmd_w_mrad_s = w`. With `sim_rule_cmd_precheck` first (EXPIRED,
  SIZE), the order is EXPIRED, SIZE, MAGIC, VERSION, VELOCITY, YAW, SEQ. A v1 command (w = 0) never meets YAW, and
  `sim_rule_cmd_apply` keeps m3's and the source guards' lines byte for byte. The lease's expiry, a writer's open and
  a writer's close each set `cmd_w_mrad_s = 0` (`:318-320`) in one new line placed outside every patch's context:
  after `sim_record(s, SIM_MOTOR_EV_EXPIRED, 0, 0);` in `sim_rule_lease`, after the `sim_trace_event` line in
  `sim_rule_writer_opened` and in `sim_rule_writer_closed`. simd does not call the new rule (v5 commands are T-11's).
- **What I read of the model:** its interface only (fact 7). Its rule bodies (`sin_cos`, `frame`, `person_meets`, the
  polygon tests, `beam_range`, `true_scan`, `move`) were not opened in this session and will not be before the C is
  green; the tests compare the two implementations' outputs, never their code.
- **How the evidence shows it:** (a) `rules_map.py` (after the green step) lists every `###` subsection of the section
  and checks that each is cited by line in at least one comment of `sim_core.h` and that every cited line lies in the
  section; red on a copy with one citation removed; its output committed. (b) Every disagreement between C and the
  model is a stop with the case, both outputs and the section's lines; the section, `sim_model.py` and the C are not
  changed to agree without a ruling (R356 item 1). (c) That the C was written from the text alone is a statement about
  process: (a) and (b) are its record; no check can show authorship (UNVERIFIED as such).
- **Patch contexts and anchors:** every new line in an existing function sits outside each of the 16 patches' hunk
  context (fact 4); `sim_rule_sample` keeps its first lines (`:797-803`, m8's context) and the new code starts after
  them, using the same `lat` for the whole reported scan, so m8 still means "latency off by one". A new test applies
  the 16 patches with `--fuzz=0` (stricter than `test_mutants.py`). **h1 and h2:** a 1D run's contact now goes through
  `sim_person_meets`, so these two change only `sim_in_footprint`, which stays (unchanged) for `sim_host`'s `footprint`
  command (`sim_host.c:437-451`) and the edge tests; their test still passes through that command, but its replay part
  no longer reaches them. Two compile-time mutants of the 2D test's edges (the rear `−L` and the front `0` edge) are
  added, each caught end to end (question 9.1).

## 3. Q-P3: the driver's input and output, and the comparison with `sim_model.py`
`tests/host/sim_core2d_host.c` (new, portable C, includes `sim_core.h` only; built by the tests with `gcc -std=c11 -O2
-Wall -Wextra -Werror -I target/include`, and a second time with `-fsanitize=undefined -fno-sanitize-recover=all` for
the bounds tests). It drives the rules only (no wall time), as `sim_rule_replay` applies an accept log
(`sim_core.h:832-890`). Commands:
- `run SCENARIO PLANT ENTRIES`:
  - SCENARIO: a scenario file read by `sim_scenario_parse` (its rules unchanged; T-07's v5 keys, so F6 cases, work);
  - PLANT: the driver's own file for the 2D fields (R356 item 2), `key=value` lines: `form=1d|2d`,
    `robot_start_y_mm`, `robot_heading_mdeg`, `person_y_mm`, `person_radius_mm`, `yaw_accel_mrad_s2`, `goal=x1,y1,x2,y2`
    and `obstacle=x1,y1,…` (one line per obstacle, in id order). Each value in the section's range (positions 0 ..
    100000, heading 0 .. 359999, radius 0 .. 1000, yaw step 100 .. 20000, 3-6 vertices, at most 16 obstacles, x1 < x2,
    y1 < y2); a polygon that is not strictly convex and counter-clockwise (an integer cross-product test) is refused
    (stricter than the core, which assumes it as the section does); any refusal is exit 2 with its reason;
  - ENTRIES: in tick order, `<tick> open`, `<tick> close`, `<tick> accept <seq> <v_mm_s> <w_mrad_s>`, applied during
    that tick after its rules (as `sim_model.run`), through `sim_writer_can_open` + `sim_rule_writer_opened`,
    `sim_rule_writer_closed`, `sim_rule_cmd_precheck` + `sim_rule_cmd_apply_yaw`; and `0 set theta=<u> w=<u> dw=<u>`
    (tick 0 only), which writes the state as T-15's C1 does on the model (R354 item 5);
  - output: per tick `T k=<k> x= y= th= mid=<φ|-> v= w= cmd= cmd_w= state= person= contact= goal= rep_valid=
    rep_tick= true=<33 ranges, comma-separated> rep=<33>`; per entry `E k= op= seq= v= w= result=<OK|EXPIRED|SIZE|
    VELOCITY|YAW|SEQ|NOWRITER|BUSY>`; per contact, in record order, `C k= id=<person|1..16>`; `G k=<tick|none>`; last
    `X rc=<sim_exit_code>`.
- `trig FILE` (θ per line → `θ sin cos`), `step FILE` (`x y θ v w` → `x' y' θ' φ`), `meets FILE` (`a b r half` → 0/1
  from `sim_person_meets`), `scan FILE` (`x y θ px py r present` → the meets flag and the 33 true ranges): the
  exactness tests' direct entries.

**The comparison** (in `tests/host/test_sim_core2d.py`): each case is one scenario dict (the 1D keys, plus `KEYS2D`
for a 2D case) and one entry list. The model runs it with `Run(sc, full_scan=True)`, applying each entry as `run`
does (fact 7) but recording `r.m.reason(...)` before `r.apply(...)` instead of asserting acceptance. The driver gets
`sim_model.scenario_text(sc)` (with the v5 lines of an F6 case), a PLANT file written from the dict's `KEYS2D` values
(`form=2d` exactly when `sim_model.is_2d(sc)`; `yaw_accel_mrad_s2` as the model uses it, 4000 when absent) and the same
entries. Compared field for field, tick by tick: `rows[k]` (x, v, cmd, state, `range_true_mm` = true[16],
`range_rep_mm` = rep[16], `rep_tick`, `rep_valid`, person, contact), `rows2d[k]` (y, θ, w, `cmd_w`, goal, the 33
reported), `scans[k]` (the 33 true), `mid[k]`; then `contacts` (tick and id), `goal_tick` and each entry's result. A
failure names its tag, seed, tick and field first: `A2 seed=<s> tick=<k> field=<f>: C <c>, model <m>`.

## 4. Q-P4: the C identity through the unedited `sim_replay.c`
**The trial (`c_trial.py`, record `c-trial.txt`, rc 0)** ran T-15's identity check (`docs/evidence/T-15/identity.py`,
imported read-only: its inputs at `2ac2596`, its reader, the ruled listing at `cd4a60b`, the 99 exclusions with their
kinds, its judge and counts) with section_kind's model replay replaced by a replay through `sim_replay.c` built from
today's core (equal to `2ac2596`'s). Its last line: **`C-IDENTITY=PASS folders=142 sections=1293 same=1194
excluded=99`**; no NOT-SAME, EXCLUDED-SAME or EXCLUDED-KIND line. By form (from its SECTION lines): T-02 274 SAME and
65 excluded (55 TRACE differences, 6 `refused:accept:EXPIRED`, 4 `refused:accept:SEQ`); T-03a 132 and 31 (1 TRACE, 19
`refused:log`, 11 incomplete); the committed form 755 and 3 (incomplete); the T-07 form 33 and 0. The T-07 form's 33
by their fault lines (T-15's `listing.txt`, `grep '^SECTION .* form=T-07 ' | grep -o 'fault_lines=[^ ]*' | sort | uniq
-c`): none 2, F1 2, F1+F5 2, F2 6, F3 2, F6 5, F7 10, F8 4.

How each form replays, unedited:
- The fixture is read by the branch's `sim_scenario_parse` (rules unchanged; v5's F6, F7, F8 keys accepted). The
  accept log is the section's input lines: WRITER without its witness, ACCEPT, LOG, FAULT F2/F3/F8
  (`sim_replay_parse`, `sim_core.h:1047-1210`; F8 only at `f8_at_tick`, `:850-856`). F1, F4, F5, F6 and F7 come from
  the scenario (`:545-565`); F6's repeat from `sim_f6_on` (`:523-526`, `:824-828`).
- The T-02 form has no FAULT lines and no `log=` / `fault=` in SUMMARY: they are removed from C's lines before the
  comparison, as T-15's `model_plant` does (`docs/evidence/T-15/listing.py:215-256`, the T-02 form at `:230`,
  `:249`). SCENARIO is outside the A6 set.
- The refusals are read from `sim_replay`'s exit code and stderr (`replay entry on line N at tick T refused (WHY)`,
  `sim_core.h:629-630`, `:886-887`): ETIMEDOUT on an ACCEPT is `EXPIRED`; EINVAL on an ACCEPT is VELOCITY when
  |v| > 2000, else SEQ; EBADF on an ACCEPT is NOWRITER, on a WRITER close `refused:close`; EBUSY `refused:open`; a LOG
  reason `refused:log`; exit 2 `refused:other`. The trial met EXPIRED, SEQ and LOG, each of its ruled kind.
- **What it cannot replay or print:** LAUNCH (T-07 form: `sim_replay.c` never calls `sim_print_launch`), so the C
  comparison leaves it out; it stays covered by T-15's Python half and by `core_same.py`'s `sim_host replay-new` part
  (6.3). CYCLE (wall side, never compared, R354 item 6). CLIENT and DENIED (recorded evidence, not replay inputs:
  `sim_core.h:567-569`, `:584-588`).
- **Information, stricter than the A6 set:** with each section's recorded TRACE `wall_ns` given as `sim_replay`'s WALLS
  argument, 1192 of the 1194 SAME sections also equal on TRACE `wall_ns`, STALL and SUMMARY's `stall=` and
  `max_lateness_ns=`. The two others are T-02's m12 runs (`sim-m12-20261112T152906Z`, `sim-m12-20261112T191031Z`,
  section S6), whose mutant is "no STALL records" (`docs/evidence/T-02/mutation.md:30`): the run printed none, C prints
  `STALL 63 …`. SCENARIO without `mode=` is equal on all 788 committed-form and T-07-form SAME sections. Question 9.4.

**The card's script** `docs/evidence/T-16/identity.py` is T-15's `identity.py` copied (R356 item 5) with the model
replay replaced by the C replay as in `c_trial.py`, `sim_replay` built from an include folder (default: the working
tree's `target/include`; each header's sha256 printed), the A6 set, exclusions and kinds unchanged; last line
`IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99`. Seeds and mutants: 6.2.

## 5. Q-P5: the target files that include `sim_core.h`, and the owner's compile
- Only `target/sim/simd.c` (`:82`, and through `sim_marks.h:22`, included at `simd.c:85`). Not `sim_test.c` or
  `lab_test.c` (they must not; fact 1), not `sim_trace_read.h`, `lab_judge.h`, the runner or the controllers.
- **The owner's command (A7)**, after the close commit's suite, in the Ubuntu terminal app (not VS Code's terminal,
  R43), at the repository root, in a new shell (the suite runs before the SDP is loaded, T-04f):
  ```
  . ~/qnx800/qnxsdp-env.sh
  make target > build/t16/qnx-compile.txt 2>&1; echo "exit=$?" >> build/t16/qnx-compile.txt
  ```
  `make target` (`Makefile:282-377`) refuses a `target/` that differs from HEAD's blobs (`:316-321`), compiles every
  `target/<group>/*.c` (groups `hello features sim tests runner controllers`, `Makefile:113`, `:154`) with
  `qcc -Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror` (`Makefile:124`), checks each output is a QNX x86_64
  ELF and writes `build/target/build-stamp.txt`. It builds no image and boots nothing. The builder copies the record
  and the stamp into `docs/evidence/T-16/close/` after checking them for absolute paths and the login name.
- **Before it, a builder try** (not the record): `simd.c` compiled with the SDP's `ntox86_64-gcc` (no licence check)
  under `env -i`, with the lab's warning flags and `-c`, as T-07's `docs/evidence/T-07/compile-try.sh` did; it stays
  UNVERIFIED as the QNX build until the owner's run.

## 6. Q-P6: the tests, the counts and seeds, the identity's seeds and mutants, the integers-only check
### 6.1 `tests/host/test_sim_core2d.py` (new; picked up by `tests/host/run.py tests/host`)
The driver is built once (`setUpModule`); if the build fails, each test fails with its own tag and the compiler's
first error line (the red run: the 2D API is missing). `longMessage = False`, the tag first, no docstrings or prints
in test methods (T-15 lesson); measured values go to an `info()` function a record script calls.
- **P1** (1D defaults): a parsed 1D file and a v5 file with F6 leave every new `sim_scenario` field 0; tick 0 of a run
  with an empty PLANT file has y, θ, w, `cmd_w` 0. **P2** (patches): the 16 core patches apply with `--fuzz=0` to a
  copy of `target/include`, each changing the same line text as at `2ac2596`.
- **A3, the exactness points in C** (the study's points 1-5, `docs/evidence/S-01/plant-2d.md:193-197`, and D1.1's
  half step): **X1** sin 0 = 0, cos 0 = 2^30; **X2** the step at heading 0, w = 0, is `v / 100` with y unchanged for
  every multiple of 100 in −2000000 .. 2000000 (40001 values); **X3** w, θ, y and `cmd_w` stay 0 on every tick of 200
  seeded 1D cases (`sim_model.random_case`, seeds 0-199), and their rows equal `sim_host replay`'s TRACE rows (the full
  scan changes no 1D row); **X4** beam 16 equals `sim_model.true_range_mm` (today's rule) for a point person at y = 0
  at T-15's 13 boundary offsets and 2000 seeded ones; **X5** `sim_person_meets` equals `sim_model.in_footprint` at those
  offsets for half widths 0, 1, 250000 and 1000000 um; **X6** φ = θ at w = 0, and `w % 200 == 0` and
  `θ_k − θ_(k−1) = 2 (φ − θ_(k−1))` (mod 2^32) on every tick of 40 seeded 2D cases.
- **T, the trig equal to the model's:** C's sin and cos equal `sim_model.sin_cos` exactly on T-15's A4 sets: T1 (0 and
  the quarter turns), T2 (the 24 octant-boundary angles), T3 (the 100000 angles of `random.Random(351)`), taken from
  `test_sim_model_2d`'s `t2_angles` and `t3_angles` so the angles are the same.
- **A2, C equals the model:** 2000 seeded 2D cases (seeds 0-1999) from a generator in the test file,
  `random_2d_case(rng, kind)` with kind = seed % 10: turning left; turning right; obstacles in the path; person radius
  1 .. 1000 mm; radius 0; lease expiry (idle stretches); latency 0 .. 50; F6 (variant a or b, a length or `none`); a
  goal; a contact after a latch (a shelf first, then the person or a second shelf). Every case also draws the other
  inputs at random: a start pose anywhere in the quadrant, 0-4 convex counter-clockwise polygons of 3-6 vertices,
  commands with v and w in and out of range (VELOCITY, YAW, SEQ, EXPIRED refusals), opens and closes. Compared as in
  Q-P3. The test also asserts coverage from the model's own runs: at least 20 cases each with a contact, a contact
  after the latch, a polygon contact, a goal reached, a YAW refusal, a VELOCITY refusal, an EXPIRED refusal, an F6
  repeat, and a turn of each sign. Estimated cost from fact 8: 2-4 minutes per suite (question 9.5).
- **C, T-15's 2D cases through C:** the inputs of `C1`-`C8` built with `test_sim_model_2d`'s helpers (imported
  read-only), run through both, equal field for field; and T-15's own asserted values checked on C's output (C1: 512
  ticks at 2^23 per tick return to θ0 exactly with the state set by the driver's `set`, then the ramp to W(2000) and
  θ as the closed sum; C2, C3: y = 50000 mm and a quarter-turn heading move as the 1D run; C4: the contact at tick 394
  with id 2, none 1 um short, the shelf beside, the person's contact after the latch; C5: the scans; C6: YAW in a
  1D-form run, the order EXPIRED, VELOCITY, YAW, SEQ, ±2000 accepted and 2001 refused in a 2D-form run; C7: the goal's
  first tick 19, 0 inside, none; C8: W and dw values, the ramp, the reversal to 0, the lease and contact to w = 0).
- **B, the section's bounds** (the sanitizer build; each run with no sanitizer report and equal to the model): a run of
  60000 ticks at 2000 mm/s from (0, 0) and from (100000, 100000) mm at headings 45° and 225° (coordinates to about
  ±1.2 × 10^9 um, inside the section's ±1.3 × 10^9), the person only; 300-tick runs at the quadrant's corners with a
  radius-1000 person and 16 six-vertex obstacles; W(±2000) with A = 20000 and A = 100; every beam at 10000; the trig on
  every 2^20-th angle.
- **E, the 2D edges** (question 9.1): the two compile-time edge mutants of `sim_person_meets` (copies of
  `target/include` under `build/`), each made to fail X5 and an end-to-end contact case.
- **I, integers only (A6):** `docs/evidence/T-16/int_check.py` reads `sim_core.h` and `sim_scenario.h` with comments
  and string literals removed and refuses `float`, `double`, `long double`, `_Float…`, `__float128`; an include of
  `<math.h>`, `<tgmath.h>` or `<complex.h>`; a floating literal (a decimal point, an exponent, a hex float `0x…p…`, an
  `f` suffix on a decimal); a call of a `<math.h>` function name (`sin`, `cos`, `sqrt`, `pow`, `floor`, `ceil`, …); a
  floating printf conversion. Red on planted copies (one per kind, `PLANTED=PASS`); a test in this file runs both.
- **Stricter, R42:** `RULE_FIELD` in `tests/host/test_simd_source.py:99-101` gains the new rule-state names (y_um,
  theta, w, cmd_w_mrad_s, mid, dw, met, met_tick, goal_reached, goal_tick), with one mutated-source case showing the
  wall side refused for writing `y_um`.

### 6.2 The identity's seeds and mutants (A5)
- **Seeds:** T-15's eight, unchanged: trace-field, accept-drop, fixture-byte, excerpt-gap, excl-missing, excl-same,
  empty-log, reader; `SEEDS=PASS seeds=8`.
- **Mutants**, each a one-place text change on a copy of `target/include` under `build/t16/mut/<name>/` (the anchor
  checked to occur exactly once; never an edit of `sim_core.h` in the tree), `sim_replay.c` built against the copy:
  `brake` (the brake step + 100 um/s per tick in `sim_rule_tick`), `lease` (11 ticks), `range` (the beam's
  `ceil` rounded down), `heading` (θ_0 + 1 unit in `sim_init`), `yaw` (θ grows 1 unit per tick), `trig` (C(t)'s last
  step one unit lower, so cos 0 = 2^30 − 1) — each expected `IDENTITY=FAIL` with NOT-SAME sections; `width` (H = 0)
  expected `IDENTITY=PASS` (a point person on the centre line). `MUTANTS=PASS mutants=7`. Their exact anchors are
  named in the green commit's record, from the code as written.

### 6.3 The other scripts
- **`core_same.py`** (stricter, added): `sim_replay` built from `2ac2596`'s headers (`git show` into
  `build/t16/old/include`) and from the branch's; on every one of the 1293 sections' inputs (fixture, accept log, the
  recorded walls) their stdout, stderr and exit code are byte-identical, the excluded and refused sections included;
  `sim_host replay-new` from both on the 33 T-07-form sections (LAUNCH and CYCLE); and 6000 seeded 1D cases
  (`sim_model.random_case` seeds 0-5999) through both. Last line `CORE_SAME=PASS sections=1293 t07=33 cases=6000`; a
  planted copy (the lease at 11 ticks) shows it failing.
- **`rules_map.py`** (Q-P2 (a)).
- **`paths_check.py`** (A8): T-15's, with T-16's Don't list: `tests/host/sim_replay.c`, `target/include/lab_judge.h`,
  `target/include/sim_trace_read.h`, the CHECKER_PATHS files, `host/freeze_check.py`, `tests/baseline/`,
  `checker/thresholds.json`, `target/tests/fixtures/`, every `runs/` folder, other cards' evidence, every file under
  `docs/` outside `docs/evidence/T-16/`, `CLAUDE.md`, `.claude/`, `tests/host/sim_model.py`; and the parser's rules: the
  functions of `sim_scenario.h:70-471` byte for byte as at `2ac2596`. Every builder commit on `plant-2d` after
  `0a63816` (the owner's commits listed apart); master at `2ac2596`.
- **The baseline gate** at `fbc7860`, WORKFLOW's command, at the close.

## 7. Sequencing after the ruling (each commit on `plant-2d`, `git branch --show-current` checked first)
1. The tests and the driver, run red on today's core from a clean build (every test fails with its own tag; the 1D
   suite stays green), recorded; then the core in 2D and the green run, X/T/A2/C/B/E/I, `core_same.py`, the
   builder's compile try; suite; one commit (the red record shows the tree before the core changed).
2. `identity.py` with its seeds and mutants, its run; `rules_map.py`; suite; commit.
3. **Stop for the owner's QNX compile** (section 5) at that commit; `target/` does not change after step 1.
4. The close: the compile record, `paths_check.py`, the baseline gate, `report.md`; suite; commit; hand-off.
Before each suite: `compgen -e | grep -c '^QNX_'` prints 0 (R311).

## 8. Assumptions
- The ruled section (R354 item 8) is the rule. The C is checked against it through the model (two implementations of
  one text) and against the committed records (the identity), not against a real robot.
- The committed records at `2ac2596` are what their runs printed; the identity reads git's objects only.
- The trial's counts hold for today's core; the branch core must reproduce them (section 4), which only its own run
  can show.

## 9. Questions for the lead
1. **h1 and h2** (section 2): accept that a 1D run's contact goes through `sim_person_meets`, so h1 and h2 then change
   only `sim_in_footprint` (kept for `sim_host`'s `footprint` command and still caught there), with two new 2D edge
   mutants caught end to end? Keeping `sim_in_footprint` on the 1D path would be a second 1D rule beside the text's.
2. **Beam 16 without `rec2d`** (1.3): accept that simd and `sim_replay` compute beam 16 only, the full scan only for a
   caller that gives `rec2d`? The other way: 33 beams always, with 33 true ranges kept per tick for the latency, about
   264 bytes more per tick in every 1D run (about 16 MB at 60000 ticks), which R356 item 6 leaves to T-11.
3. **The yaw command** (section 2): `sim_rule_cmd_apply_yaw` around the unchanged `sim_rule_cmd_apply`, errno EINVAL
   (spec `:398`), `SIM_MOTOR_WMAX` = 2000 and `SIM_MOTOR_REASON_YAW` = 7 defined in `sim_core.h` until T-11.
4. **The identity's stricter parts** (section 4): make FULL (the timing fields with the recorded walls) a pass
   condition, with the two m12 S6 sections as its listed exceptions (expected first difference STALL), and SCENARIO
   (without `mode=`) compared for the committed and T-07 forms? Or information only.
5. **A2 in the suite:** all 2000 cases in every suite run (estimated 2-4 minutes), or 500 in the suite and the 2000 in
   an evidence script run at the green step and at the close?

## 10. This plan's own evidence (the first commit)
`locks/card` = `T-16`; `next-86.txt` (sha256 `4c0788c1e7afa5379f1d4fb0cf4b2f23d3a7da7f9727d6d4759daa7d6354d38f`, equal
to next.sh's); this plan; `c_trial.py` and its record `c-trial.txt` (first line its exact command; no absolute path or
login name); `suite.sh` and `suite_summary.py` (T-15's, with T-16's paths only); the suite's records
(`suite-plan-host.txt`, `suite-plan-hero.txt`, `suite-plan-times.txt`, `suite-plan.txt`) and the hash list of the
commit's files (`plan-files.sha256`), checked by `suite.sh` after the run.

## 11. The suite before this commit
`timeout 3700 bash --norc docs/evidence/T-16/suite.sh plan` (`make host-test`, then `make hero-test`; R311's check
before, R305's after), then `suite_summary.py plan` into `suite-plan.txt`; commit only on `SUITE=PASS`, in a separate
step.

## UNVERIFIED
- Everything in sections 1-3 and 6 is a design: no line of it is built or run.
- That the branch core reproduces the trial's counts (section 4), and the A2 run time (6.1).
- The QNX compile (section 5): not run; the sandbox has no SDP licence.
- Authorship from the text alone (section 2 (c)).
