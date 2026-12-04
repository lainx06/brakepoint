# T-17 plan (P2D-3): the 2D scenario and record forms; simd reads 2D files and prints 2D sections, 1D unchanged

Card `docs/tasks/T-17.md` (with R361), NEXT 91 (`next-91.txt`, sha256 `aba7bffe…` = the hash next.sh printed).
Builder: Opus 5.5 / xhigh. Branch `plant-2d`; `git rev-parse master` prints `2ac2596`. **Read at HEAD
`44774f62ca0c7e4c860e80127a752b953cdec10c`** (the owner's commit of this card). `target/` and `tests/host/sim_replay.c`
equal T-16's step-1 commit `ebfb281` (`git diff --quiet ebfb281 -- target/ tests/host/sim_replay.c`, rc 0), and
`target/`, `tests/`, both format documents equal T-16's close `6a77afd` (same command, rc 0).
This is the plan only: no parser, printer, driver or test is written. Four plan scripts were written and run, each
read-only on the repository (they write only under `build/t17/`), and are committed with their records:
`anchors.py` → `anchors.txt` (test literals in the files this card changes), `plan_arith.py` → `plan_arith.txt` (line
lengths, file size, record memory, serial bytes), `patch_map.py` → `patch_map.txt` (where every committed mutant
patch lands today, at fuzz 0) and `draft_check.py` → `draft-check.txt` (section 7's two additions: markers, widths,
a trial insertion into copies of the two documents under `build/t17/draft/`, a word check; each condition shown
failing once on a planted copy). Each record's first line is its command and its last the exit status.

Words used below: a **2D file** is a scenario file with any of the seven 2D keys (spec D7.1 (a), "A file with any 2D
key is a 2D file"); a **1D file** has none. "C" is simd's core (`sim_scenario.h`, `sim_core.h`); "the model" is
`tests/host/sim_model.py`.

## 0. Facts found while reading that the plan depends on
1. **The parser today** (`target/include/sim_scenario.h`): the key enum ends with `SIM_K_F8_AT` (`:128`), names table
   `:132-137`; each line: too long `:214-216`, a space `:221-223`, not key=value `:226-229`, unknown key `:236-243`,
   duplicate `:245-248`; T-07's named reasons (`why`, `:253`) printed as `line %u: %s='%.*s' %s` (`:360-364`), the
   rest as "is malformed or out of range" (`:365-369`); after the lines: missing keys (`:371-376`), the appear and F4
   checks, OR8 over `SIM_K_F6_AT .. SIM_K_F8_AT` (`:389-395`), OR6 (`:397-414`), OR4/OR5, F8. The 2D inputs exist in
   `struct sim_scenario` since T-16 (`:86-99`: `plant_2d`, the start y and heading, person y and radius, yaw step,
   goal, `n_obstacles`, `obstacle[16]`), and no key sets them (the header comment `:1-24` says so).
2. **The SCENARIO keys** come from `sim_scenario_format` (`:452-503`): the v5 groups go into `char v5[200]` (`:456`)
   and the constants are the format's tail (`:496-499`). Its output buffer is `SIM_SCENARIO_LINE_MAX` = 640 (`:55`),
   used by `sim_print_head` (`sim_core.h:1678`) and `sim_host.c:412`. Today's longest key text is 446 characters
   (`plan_arith.txt` section 1).
3. **The printers** (`sim_core.h`): LAUNCH prints `plant=1d` always (`:1698`); TRACE (`:1722`), CONTACT
   (`:1731-1734`, once, at `contact_tick`), ACCEPT (`:1739`, `ACCEPT %llu %u %d`), SUMMARY (`:1807-1817`).
4. **No yaw in the ACCEPT record.** `struct sim_trev` (`sim_core.h:122-142`, 96 bytes, `plan_arith.txt` section 4)
   has no yaw field. The ACCEPT record is made inside `sim_rule_cmd_apply` (`:771`); `sim_rule_cmd_apply_yaw`
   (`:779-793`) calls it and then sets `cmd_w_mrad_s` (`:788-791`). The replay's ACCEPT entry calls
   `sim_rule_cmd_apply` (`:1305`), so a replay cannot give a yaw rate today.
5. **The accept-log parser** `sim_replay_parse` (`sim_core.h:1495`) takes `ACCEPT` with exactly 4 fields
   (`:1574-1581`), magnitudes at most 9999, no `-0`; lines at most `SIM_REPLAY_LINE_MAX` = 64 (`:56`, `:1539`). The
   longest 2D ACCEPT line is 35 characters (`plan_arith.txt` section 3).
6. **The full scan's memory.** `struct sim_tick2d_rec` (`sim_core.h:102-111`) is 296 bytes; the core fills it only
   when the caller gave it (`sim_full_scan`, `:1346-1349`; `sim_rule_sample`, `:1251`). simd gives none today: it
   allocates `rec`, `trev`, `stalls` and `cyc` (`simd.c:890-894`) and refuses with exit 1 when one fails (`:894-896`).
7. **simd's order** (`simd.c`): scenario read with `SIM_SCENARIO_MAX_BYTES` (`:866`), parse (`:872`, exit 2), replay
   parse (`:884`), allocation (`:890-896`), `sim_init`, `sim_new_form` (`:900`), head and LAUNCH (`:901-903`),
   `ChannelCreate` (`:911`): every refusal comes before any device is attached.
8. **Test anchors** (`anchors.txt`, 411 scripts read, 0 unreadable; the two hits from T-17's own `plan_arith.py` are
   output text, not anchors): in the regions this card changes, the literals that must stay, each once:
   `sim_core.h:796` (`sim_rule_lease`'s first line), `:1223` (m8's context), `:1626` (the FAULT parse message),
   `:1682` (`SCENARIO sha256=%s `), `:1685` (`REPLAY sha256=`), `:1808`/`:1813` (SUMMARY's `max_lateness_ns=` twice
   and `contact=none` once), `:1818` (the END marker); `sim_scenario.h:228` (`not key=value`), `:373` (`missing key
   '%s'`), `:498` (` brake_mm_s2=`, which T-16's `identity.py` seeds on) and the struct field lines `:62-63`,
   `:88-97` (T-16's `stop1b/probe_neg.py`); `simd.c:872`, `:900`, `:903`, `:911`, `:915` (`test_simd_source.py`,
   `test_t07_grammar.py:200-201`). The `sim_core.h:791` hit (`'\n    return rc;\n}\n'`) is
   not an anchor of the core: `test_t07b_runner_report.py:156` reads `runner.c`.
9. **Committed mutant patches** (`patch_map.txt`, 24 patches name the three files): every hunk lands at fuzz 0 today
   except T-03a m17 (`simd.c`, known) and T-16's `stop1b/wip.patch` (a stop-1b record, not a mutant). Their hunks
   cover `sim_core.h:270-305`, `:693-764`, `:795-801`, `:843-849`, `:1219-1225`, `:1412-1418` and `simd.c:86-92`,
   `:230-236`, `:410-415`, `:520-576`. None is in the parser (`sim_scenario.h`), the accept-log parser
   (`sim_core.h:1495-1659`), the printers (`:1673-1819`) or simd's main (`:815-`). The nearest to a planned change:
   m1 and m10 at `:795-801`, right after `sim_rule_cmd_apply_yaw`; m3 at `:758-764`, inside `sim_rule_cmd_apply`
   (which this plan does not change); m8 at `:1219-1225`, the start of `sim_rule_sample`.
10. **The model** (`tests/host/sim_model.py`): `KEYS`/`OPTIONAL` (`:39-45`); `parse_scenario` (`:51`) asserts that
    every key is known; `scenario_text` (`:65`) writes the 1D and v5 keys only, and T-16's P1 test relies on that
    (`test_sim_core2d.py:351-365` runs `fields` on `M.scenario_text(T15.sc2d())`, a 1D file); `KEYS2D` (`:221`) in
    D7.1's order; `Motor.accept(tick, seq, v, w)` (`:485`); `log_text` (`:613`) writes the 3-field ACCEPT. The model
    has no section printer: T-16 compared C and the model on per-tick fields, not printed lines.
11. **One committed test expects today's refusal of a 2D key:** `test_t07_grammar.py:96`, case `unknown-2d`
    (`V5 + "robot_start_y_mm=0\n"` → `unknown key 'robot_start_y_mm'`). Under R361 item 1 that file is a 2D file
    with no goal, so its expected result becomes `missing_goal`. Stated reason: R361 item 1 (D7.1 (a), D1.7 (a)).
12. **The fixture folder is pinned.** `test_fixtures.py:120-122` asserts the exact file set of
    `target/tests/fixtures/`, and the Makefile (`:474-480`) stages every plain file in it into the image and
    refuses anything else there. So 2D fixtures go into a sibling folder (section 6.6).
13. **D7.4's 16384-byte limit for contract-5 files is not built:** simd reads at most `SIM_SCENARIO_MAX_BYTES` =
    4096 (`sim_scenario.h:47`, checked `:185`; `simd.c:866`). The largest 2D file is 1995 bytes (`plan_arith.txt`
    section 2), so T-17 does not need it.
14. **Spec D8.2's "about 220 bytes per tick" is low for the 2D TRACE line:** one model run gives 297 characters on
    average and 308 at most; the longest possible line is 330 with a 13-digit `wall_ns` (`plan_arith.txt` section
    3). D8.2's own ruling (R253) keeps those figures estimates until T-11 measures them.

## 1. Q-P1: the 2D SCENARIO line
**Key order.** The 2D SCENARIO line is the 1D line up to and including the v5 groups, then the 2D part, then the
constants, then two 2D constants, then `mode=`:
```
SCENARIO sha256=<hex> file=<basename> name=.. ticks_total=.. robot_start_mm=.. person_x_mm=.. person_appear_tick=..
 lidar_latency_ticks=.. accel_mm_s2=.. brake_mm_s2=.. log_latency_ticks=.. f4_at_tick=.. contract_version=5
 [f6_at_tick=.. f6_variant=.. f6_ticks=..] [f7_at_tick=.. f7_ticks=.. f7_priority=.. f7_threads=..] [f8_at_tick=..]
 plant=2d robot_start_y_mm=.. robot_heading_mdeg=.. person_y_mm=.. person_radius_mm=.. yaw_accel_mrad_s2=..
 obstacle=x1,y1,...,xn,yn (one per obstacle, in id order) goal=x1,y1,x2,y2
 robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10 robot_width_mm=500
 wmax_mrad_s=2000 mode=<live|replay>
```
(one line; broken here at 120 characters).
- The 2D keys are in D7.1 (a)'s order (`sim_model.py:221`, `KEYS2D`), each always printed, its default when the file
  leaves it out, as `log_latency_ticks` and `f4_at_tick` are today (`docs/scenario-format.md:17-20`). `plant=2d`
  comes first in the 2D part (the card's goal line: "a SCENARIO line with every 2D key and `plant=2d`").
- An obstacle is printed in the file's own form, `obstacle=<x1>,<y1>,...` (spec D7.7 (a): "simd prints them on the
  SCENARIO line in that order"); the goal as `goal=<x1>,<y1>,<x2>,<y2>`. Numbers are printed as parsed, and the
  grammar allows no leading zeros or signs, so the printed text equals the file's text. No obstacle count is
  printed (the lines are the count).
- The two 2D constants (`robot_width_mm=500`, `SIM_ROBOT_WIDTH_MM`; `wmax_mrad_s=2000`, `SIM_MOTOR_WMAX`) follow
  the 1D constants on a 2D line only, as the 1D line prints its own constants (`docs/scenario-format.md:43-45`).
  This is a proposal (section 10, Q-L2).
- A 1D file's line is unchanged byte for byte (A6, section 6.4).

**Longest length** (`plan_arith.txt` section 1; upper bounds, every field at its widest value): the 2D part with 16
obstacles of 6 vertices of six-digit numbers is 1643 characters (1515 with at most four numbers equal to 100000,
the most a strictly convex obstacle can have); the key text (1D keys, all v5 groups, the 2D part, both sets of
constants) is 2125; the whole line is `86 + len(file name) + 1 + key text + 12`: 2236 characters for a 12-character
file name, 2479 for a 255-character one. Today's longest is 557 and 800. So:
- `SIM_SCENARIO_LINE_MAX` (640, `sim_scenario.h:55`) grows to 2560 (the key text with room); the 2D part gets its
  own buffer of 1800 in `sim_scenario_format` beside `v5[200]`. Both buffers are on the caller's stack (simd's
  `main`, `sim_host`'s `scenario` command, `sim_print_head`); at most about 3.7 KB more stack (1920 + 1800 bytes).
- **Record-line limits met** (each reader searched for this plan):
  `target/include/sim_trace_read.h:95` holds the SCENARIO line in `char scenario[800]` and refuses a longer one
  (`:183`), so lab_test's and sim_test's reader refuses a 2D section; T-12 changes it (section 5.2). The checker's
  reader limits a **fixture** line to 120 characters (`checker/evidence_in.py:135`), not a record line. No limit on
  record line length was found in `host/evidence.py` or `host/a6_check.py` (a search for `LINE_MAX`, `MAX_LINE`,
  `line_max` and `len(line) >` found only `evidence_in.py:135`). The serial log has no line limit that the repo
  states; a 2480-character line in a 60000-tick run's dump is UNVERIFIED until T-11's first QNX 2D run.
- The input lines: the longest `obstacle=` line is 92 characters (84 reachable), under the 120-character line
  limit; the largest 2D file is 1995 bytes, under 4096 (`plan_arith.txt` section 2).

## 2. Q-P2: CONTACT, ACCEPT and every other line in a 2D section
**LAUNCH** (D8.7 (a), ruled): `LAUNCH prefix=/dev/sim contract=5 plant=2d`. `sim_print_launch` (`sim_core.h:1698`)
prints `plant=2d` when `sc.plant_2d`. A 2D file is always contract 5 (OR8).

**TRACE** (D8.2 (a), ruled): when `sc.plant_2d` and the run kept the full scan (`rec2d`), the 1D line's fields, then
`y_um heading w cmd_w_mrad_s goal beam_0 .. beam_32`, then `wall_ns` (50 fields after `TRACE`). Units (the spec
names the fields, not their units; proposal, Q-L5): `heading` is the binary angle θ as the core holds it (uint32),
`w` the yaw rate in binary-angle units per second (int64, a multiple of 200), `cmd_w_mrad_s` the commanded yaw rate
after the tick's lease check, `goal` 0 or 1, and the beams the reported scan's 33 ranges (`rec2d[k].rep_mm`). The
state is printed as held, so no field is rounded. The first eleven fields keep their 1D meaning: `x_um` the front
centre's x, `range_true_mm` beam 16 of the true scan, `range_rep_mm`/`rep_tick`/`rep_valid` beam 16 of the reported
scan (the v1 reading), `contact` 1 from the first contact of any kind.

**CONTACT** (proposal, Q-L3; D8.1 (a)'s key=value form for a new kind):
```
CONTACT <tick> with=<person|1..16> x_um=<n> y_um=<n> heading=<n>
```
One line per contact record (`docs/scenario-format.md:359-362`: each object gets one record, the person first, then
ids in order), at the record's tick, where the 1D CONTACT line is today (after the tick's TRACE and CYCLE lines). In
C: for `id` 0 .. `n_obstacles`, a line when `met` has bit `id` and `met_tick[id] == k` (`sim_core.h:216-217`).
`x_um`, `y_um`, `heading` are the robot's at that tick (the TRACE line's). At most 17 per run; a later one can follow
the latch (the person can appear on a robot held still), and several can share a tick. The 1D form names the
person's position (`CONTACT <tick> <x_um> <person_um>`); in 2D the objects are fixed by the SCENARIO line, so the line
names which one.

**ACCEPT** (R361 item 2's form): `ACCEPT <tick> <seq> <velocity_mm_s> <yaw_rate_mrad_s>`, positional like the 1D
line. A v1 command (12 bytes, the only kind simd takes before T-11) prints 0.
- **Where the yaw rate is kept** (proposal, Q-L7): in the ACCEPT record's `pgid` field (`int32`, used today only by
  FAULT and DENIED records), so `struct sim_trev` stays 96 bytes and no 1D buffer changes size.
  `sim_rule_cmd_apply_yaw` (`:779-793`) notes `ntrev` before it calls `sim_rule_cmd_apply` and, on success, writes
  `w` into the record that call added (`if (s->ntrev == n0 + 1u)`: none when the buffer was full and the record was
  counted lost). `sim_rule_cmd_apply` is not changed (m3's context, fact 9).
- **The replay**: `sim_rule_replay`'s ACCEPT entry calls `sim_rule_cmd_apply_yaw(s, &c, e->pgid)` in place of
  `sim_rule_cmd_apply` (`:1305`). In a 1D run `e->pgid` is 0 and the yaw limit 0, so the call takes the same path
  as today and changes nothing (section 6.4 shows it on every committed 1D section).
- **The parser**: a new `sim_replay_parse_form(..., int plant_2d)` takes the 5-field ACCEPT only with a 2D file
  and the 4-field form only with a 1D file (anything else is a malformed line, rc 2); the yaw rate's magnitude at
  most 9999 and no `-0`, as the velocity's; it stores it in `pgid`. `sim_replay_parse` stays, with its signature
  and its 1D messages byte for byte, as a call of the new function with `plant_2d = 0`, so the unedited
  `sim_replay.c` and `sim_host.c` build and behave as today. A 2D malformed-line message adds the 2D ACCEPT form
  in its own string; the FAULT message `:1626` is unchanged (fact 8). A yaw rate the motor refuses (above 2000,
  `YAW`) stops the replay with rc 4 like any refused entry (`docs/trace-format.md:130-133`).

**Every other line: no change of form in a 2D section.**
- **SUMMARY**: unchanged. `contact=` is the first contact tick (the latch, `contact_tick`), whatever was met;
  SUMMARY counts no CONTACT line today and still counts none.
- **FAULT**: unchanged. F1 keeps `person_x_mm=<n>` only (the person's y and radius are on the SCENARIO line); F2-F8
  have no position.
- **LOG, CYCLE, WRITER, CLIENT, DENIED, STALL, REPLAY**: unchanged (none carries a position or a yaw rate).
- **The markers and the order within a tick** (`docs/trace-format.md:437-445`): unchanged.

**A 2D run without the full scan** (proposal, Q-L6). A caller that gives no `rec2d` (the unedited `sim_replay.c`,
`sim_host`) cannot print the 33 beams. The plan: `sim_rule_sample` counts each such tick lost (`else if
(s->sc.plant_2d) { s->lost++; }`, after the `rec2d` branch at `:1251`), so the run ends `complete=0`, rc 3
(incomplete), and prints the 1D TRACE form (TRACE takes the 2D form only with `rec2d`; CONTACT and ACCEPT take it
by `plant_2d`) beside a 2D SCENARIO line, a mixed section that is malformed by the section rule. simd always gives
`rec2d` to a 2D run (section 4). Missing evidence is then INCONCLUSIVE, never PASS.

## 3. Q-P3: every grammar check, in C and in the model
### 3.1 The checks and their reasons (proposal, Q-L9: the reason words and the order)
Each refusal is exit 2 before any device is attached, with the reason word in parentheses on stderr, as T-07's
(`sim_scenario.h:360-364`, message `line N: key='value' <why> (<word>, <rule>)`; the value is cut at 40 characters as
today). In file order, after the line rules (`:214-243`, unchanged):

| # | Check | Reason word | Where |
|---|---|---|---|
| G1 | a repeated key other than `obstacle` | today's duplicate message (no word) | per line, `:245-248` |
| G2 | the 17th `obstacle` line, before its value is read | `too_many_obstacles` (D1.12) | per line |
| G3 | `robot_start_y_mm`, `person_y_mm` not a number 0 .. 100000 | `position_out_of_range` (D1.4) | per line |
| G4 | `robot_heading_mdeg` not a number 0 .. 359999 | `heading_out_of_range` (D7.1) | per line |
| G5 | `person_radius_mm` not a number 0 .. 1000 | `radius_out_of_range` (D1.12) | per line |
| G6 | `yaw_accel_mrad_s2` not a multiple of 100 in 100 .. 20000 | `yaw_accel_out_of_range` (D1.11) | per line |
| G7 | `obstacle` not 6 to 12 numbers (even), comma-separated, each 0 .. 100000 | `obstacle_out_of_range` | per line |
| G8 | every `cross(j, i)` < 0 (3.3) | `obstacle_clockwise` (D1.12) | per line, after G7 |
| G9 | any other `cross(j, i)` <= 0 | `obstacle_not_convex` (D1.12) | per line, after G7 |
| G10 | `goal` not four comma-separated numbers 0 .. 100000 | `goal_out_of_range` (D1.7) | per line |
| G11 | `goal` with `x1 >= x2` or `y1 >= y2` | `goal_out_of_order` (D1.7) | per line, after G10 |
| G12 | a 2D key in a file without `contract_version=5` | `v5_key_in_v4_file` (OR8) | OR8's loop, `:389-395` |
| G13 | a 2D file with no `goal` line | `missing_goal` (D1.7) | last, after F8's checks |

- "A number" is today's form (`docs/scenario-format.md:21`: `0` or `[1-9][0-9]{0,8}`); inside `obstacle` and `goal`
  the numbers are separated by single commas, with no empty field and no trailing comma.
- G12 extends OR8's loop to the seven 2D keys after `f8_at_tick`, in D7.1's order (the message names the first key
  in enum order, as today; `line_of[obstacle]` is its first line).
- G13 is last, so every existing refusal keeps its place and its message (the T-07 and T-07b grammar cases).
- Heading range 0 .. 359999 is a proposal (Q-L1): one value per heading; 360000 would equal 0 after D7.1's
  conversion.
- The model gains `scenario_check(text)`, written from the ruled text of section 7.1, not from C: it returns
  `None` or `(line, word)`; the test reduces C's message to `(line, word)` (the word in parentheses, or a class
  word for today's unnamed messages: `too_long`, `space`, `not_key_value`, `unknown_key`, `duplicate_key`,
  `malformed`, `missing_key`, ...; the reduction is one table in the test, each entry from a message's committed
  text). `parse_scenario` (`:51`) learns the 2D keys (an obstacle as a list of vertex pairs, the goal as four
  numbers); `scenario_text` (`:65`) stays 1D (T-16's P1, fact 10); a new `scenario_text_2d` writes a 2D file.

### 3.2 D7.4's 16384-byte limit
Not built (fact 13): simd and the readers keep 4096 bytes for every file. The card that carries D7.4's keys is T-11
(`docs/CONTEXT.md:631-633`: T-11 with P2D-4 carries the v5 allowances); T-17 needs at most 1995 bytes. The plan
leaves the limit to T-11 and the report says so (A9).

### 3.3 Convexity and orientation in integers
For vertices V_0 .. V_(n−1) in file order (mm, n = 3 .. 6; V_n is V_0), `cross(j, i) = (x_(j+1) − x_j) × (y_i − y_j)
− (y_(j+1) − y_j) × (x_i − x_j)` for each edge j and each vertex i not on it (i ≠ j, j + 1). Accepted when every
`cross(j, i) > 0`: each other vertex lies strictly to the left of each edge, which holds exactly for a convex polygon
traversed counter-clockwise once (a self-crossing order puts a vertex right of some edge). Each factor is at most
10^5 in magnitude, so each product is at most 10^10 and each `cross` at most 2 × 10^10: `int64` in C, exact `int` in
the model. n(n−2) ≤ 24 products per obstacle. This is the same test T-16's driver uses (`sim_core2d_host.c:117-133`,
`convex_ccw`), so the plant's polygon rules see only what they were written for.
- **Collinear vertices** (proposal, Q-L4): refused (strict), and so are repeated vertices and zero-area polygons.
  The other way, admitting `cross = 0` for a vertex between two others, needs a second rule to refuse repeated
  vertices and degenerate polygons, and T-16's footprint and scan rules were tested on strictly convex polygons only.
- **Clockwise vs not convex:** every `cross` < 0 is `obstacle_clockwise` (a convex polygon listed the wrong way);
  any other failure is `obstacle_not_convex`.

## 4. Q-P4: simd's 2D wiring
- **Allocation** (`simd.c:890-896`): `rec2d = sc.plant_2d ? calloc(ticks_total + 1, sizeof *rec2d) : NULL`, joined
  to the existing failure test (`if (rec == NULL || ... || (sc.plant_2d && rec2d == NULL))`), so a 2D run that
  cannot have its record memory prints `simd: out of memory for the trace (<n> ticks)` and exits 1, before any
  device is attached, as a 1D run does today. Then `if (sc.plant_2d) { sim_full_scan(&S, rec2d); }` after
  `sim_new_form` (`:900`) and before `sim_print_head` (`:901`), so tick 0 already fills it; the T-07 guard
  (`test_simd_source.py:287-307`: `sim_new_form` before `sim_print_head`, LAUNCH right after the head) still holds.
  The replay parse (`:884`) becomes `sim_replay_parse_form(..., sc.plant_2d, ...)`.
- **The v1 lidar reading** stays beam 16 of the reported scan (`sim_lidar_read`, unchanged; T-16's rule).
- **Bytes per tick** (`plan_arith.txt` section 4; `sizeof` from a probe built with the host's gcc 13.3.0 and the
  suite's flags, x86_64): a 1D run keeps 80 bytes per tick (`sim_tick_rec` 48 + `sim_cycle_rec` 32); a 2D run 376
  (+ `sim_tick2d_rec` 296). At `ticks_total` = 60000 (60001 records): 1D 4800080 bytes, 2D 22560376, of which
  `rec2d` is 17760296 (16.9 MiB). The fixed buffers are unchanged (`trev` 65536 × 96 + `stalls` 4096 × 16 = 6356992
  bytes; a replay adds 6291456 for its entries). A whole 60000-tick live run: 1D 11157072 bytes (10.6 MiB), 2D
  28917368 (27.6 MiB). The QNX sizes are UNVERIFIED (the same x86_64 ABI is expected; T-11 measures on the target,
  R361 item 4).
- **Serial bytes** (`plan_arith.txt` section 5, estimates): a 2D tick prints a TRACE line of at most 330 characters
  (13-digit `wall_ns`) and a CYCLE line of 89: 421 bytes per tick with newlines, 25.3 MB for 60001 ticks; 399 and
  23.9 MB at one model run's longest line. T-11 measures (R253 on D8.2).
- **A 1D run allocates exactly what it does today**: `rec2d` is NULL and not allocated, `sim_trev` keeps 96 bytes
  (Q-P2), and the only other size change is `SIM_SCENARIO_LINE_MAX` (a stack buffer, section 1). A source guard
  checks the allocation's condition (section 6.5).
- **The QNX build**: the owner's `make target` (A7, R361 item 4); before it, the builder's compile-only try with the
  SDP's `ntox86_64-gcc` (T-16's `compile-try.sh`, copied with T-17's paths), which is not a record of the QNX build.

## 5. Q-P5: the 2D replay, and what the readers will need (for T-12's card)
### 5.1 `tests/host/sim_replay2d.c` (new), with `sim_replay.c` unedited
Usage as `sim_replay.c`'s: `sim_replay2d SCENARIO LOG [WALLS|-] [LABEL]`. It parses the scenario
(`sim_scenario_parse`), the log with `sim_replay_parse_form(..., sc.plant_2d, ...)`, allocates `rec`, `trev`,
`stalls`, `cyc` and, for a 2D file, `rec2d`; `sim_init` in replay mode, `sim_new_form`, `sim_full_scan` for a 2D
file, `sim_start` with the fake clock (`WALL0` + k × 10 ms, or the WALLS file's times, as `sim_replay.c`), the ticks,
then `sim_print_head`, `sim_print_launch` and `sim_print_trace`: the order simd prints in (fact 7). It takes 1D files
too, printing the T-07 form simd prints today. `sim_replay.c` stays 1D and in the committed forms; given a 2D log
its parse refuses the 5-field ACCEPT (rc 2), and given a 2D file with no ACCEPT line it runs without `rec2d` and ends
rc 3 (section 2, Q-L6).

### 5.2 What `host/evidence.py`, a6 and the checker's reader will need (the list for T-12's card; read, not run)
1. **Every reader:** a section is 2D when its SCENARIO line carries ` plant=2d ` and LAUNCH `plant=2d`; refuse a
   section that mixes forms (a 2D TRACE, CONTACT or ACCEPT line in a 1D section or the reverse) and a 2D section in
   the committed forms (2D runs are new-form only, D8.7 (a)).
2. **`host/evidence.py`:** `SIMD_KINDS` (`:73`) has no LAUNCH or CYCLE (the T-07 form is refused there today, by
   R326); `plant_text` (`:442-443`) cuts TRACE's last field and keeps CONTACT, which then covers the 2D fields and
   2D CONTACT unchanged, but nothing checks the field count; `INPUT_FAULT_RE` (`:446`, `^FAULT \d+ F[23] `) lacks
   F8 (T-07b's accept-log input); `accept_log` (`:461`) passes ACCEPT lines by their first word, so a 2D ACCEPT goes
   into trace-hash (b) unchanged, and that hash then differs from a 1D one by design.
3. **`checker/evidence_in.py`:** `SCENARIO_KEYS` (`:34`) and `SCENARIO_LINE`/`_T03A` (`:38-41`) know the 1D keys
   only; `fields()` refuses a repeated key (`:78-86`, R63), and a 2D SCENARIO line repeats `obstacle` (D7.7 (a)):
   it needs D7.7's stated exception; the fixture reader (`:125-160`) refuses unknown and repeated keys and lines
   over 120 characters (2D files keep the 120 limit); `parse_section` (`:175-185`) requires TRACE 13 tokens, CONTACT
   4 and ACCEPT 4.
4. **`host/a6_check.py`:** rule 9 replays through `DRIVER = "tests/host/sim_replay.c"` (`:105`, `REPLAYED` `:195`),
   which is 1D only: a 2D section needs `sim_replay2d.c` (or a rule 9 that picks the driver by the section's form).
5. **`target/include/sim_trace_read.h`** (lab_test, sim_test): `char scenario[800]` (`:95`, refused when longer,
   `:183`) against up to about 2480 characters; TRACE read with a 12-field `sscanf` (`:193`); CONTACT (`:244`) and
   ACCEPT (`:271`) in the 1D form. `lab_judge.h`'s row D1 compares live and replay CONTACT lines (`:1084`).
6. **The checker's rules** for 2D runs (what K1-K7 mean with obstacles, the goal and contact records): T-12's.
7. **Line length:** a 2D SCENARIO line of up to about 2480 characters and TRACE lines of about 300-330 (section 1).

## 6. Q-P6: the tests, their seeds and mutants, and the new fixtures
All new tests are in new files under `tests/host/`, picked up by `tests/host/run.py tests/host`; every test's tag
comes first in its failure message; no test method has a docstring or prints (CLAUDE.md lessons T-04c, T-15). Every
red run is from a clean build on today's core (`44774f6`'s `target/`), recorded before the code changes.

### 6.1 A3: the grammar table (`tests/host/test_t17_grammar.py`, new)
- **The table:** one row per check of 3.1 at each of its edges, about 80 rows: each 2D key at 0, its maximum and one
  past it, malformed (sign, leading zero, letter, empty); heading 359999/360000; radius 1000/1001; yaw 100, 20000,
  150, 20100, 0; obstacles of 3 and 6 vertices, 2 and 7, an odd count, an empty field, a trailing comma, 100001; a
  CCW square, the same square clockwise, a collinear triangle, a square with a vertex in an edge's middle, a repeated
  vertex, a bow-tie, a concave pentagon, a pentagram order; 16 obstacles (accepted) and 17 (G2 at line 17); goal
  with 3 and 5 numbers, `x1 = x2`, `y1 > y2`; each 2D key with no `contract_version` and with `=4` (G12); a 2D file
  without a goal and with only a goal; a repeated non-obstacle 2D key (G1); a 1D v5 file with every v5 group (still
  accepted, same keys text); the largest 2D file (16 × 6 vertices at their widest; its SCENARIO keys not cut); the
  example file of section 7.1 (accepted). Each row names its expected `(line, word)`.
- **Both sides:** C through `sim_host scenario FILE` (unedited; `OK <keys>` or `ERR <message>`, exit 2), the model
  through `scenario_check`; for accepted rows, C's keys text equals the model's 2D keys text (section 1's form).
- **Random obstacles:** 2000 seeded obstacle values (seeds 0 .. 1999; random 3 .. 6 points, a third of them made
  convex counter-clockwise, a third clockwise, the rest as drawn), in a fixed 2D file, give the same `(line, word)`
  in C and the model, with all three outcomes present.
- **Red first:** on today's core every 2D-accept row fails (`unknown key`) and the table's test fails with its tag.
- **The changed T-07 case** (fact 11): `test_t07_grammar.py:96` expects `missing_goal`, shown red on today's core.

### 6.2 A4: printed sections, C against the model (`tests/host/test_t17_sections.py`, new)
- **C side:** a new driver `tests/host/sim_section2d_host.c` (T-16's `sim_core2d_host.c` is left as it is):
  `section SCENARIO ENTRIES [LABEL]` runs the core in live mode with the new form, `rec2d` for a 2D file, the fake
  clock (`WALL0` + k × 10 ms; each CYCLE with deadline and done = the tick's wall time, `msgs` 0), applies each
  tick's entries after the tick as T-16's `run` does (`K open`, `K close`, `K accept SEQ V W` through
  `sim_rule_cmd_apply_yaw`, and new `K fault F2|F3|F8 PGID SENT` through `sim_rule_fault`, the call simd makes after
  it delivers an armed fault, `simd.c:687`, `:702`), and prints head, LAUNCH and trace as simd does.
- **Model side:** a new `section_lines(sc, entries, label, sha, name)` in `sim_model.py` (appended; nothing existing
  changes): SCENARIO (the 1D or 2D keys text), LAUNCH, per tick TRACE (all fields but `wall_ns`) and CYCLE, then
  CONTACT lines (1D or 2D form), then the tick's events in record order (the scenario's FAULT lines from
  `scenario_faults`, then the armed fault, then WRITER/ACCEPT in entry order; refused entries leave no line), then
  SUMMARY and END.
- **The comparison:** line for line, every line whole, except: TRACE's last field (`wall_ns`), CYCLE's
  `deadline_ns`, `wall_ns` and `done_ns`, SUMMARY's `max_lateness_ns`, and STALL lines (there are none under the fake
  clock; the test asserts that). LAUNCH, CONTACT, ACCEPT, FAULT, WRITER, SUMMARY's counts and END's rc are compared.
- **Cases:** 500 seeded 2D files in every suite run, the full 2000 in an evidence script at the green step and the
  close (as R357 item 5 did for T-16's A2); plus 50 1D files (which must print the 1D forms). Each 2D file draws:
  0 .. 16 obstacles (mostly 0 .. 4, a few at 16, convex CCW by construction and checked by the model), person radius
  0 .. 1000 and its y, heading 0 .. 359999, a goal (sometimes on the path), lidar latency 0 .. 50, F1 (appear tick or
  `none`), F4, F5 (log latency, so FAULT 0 F5), F6 (variant, ticks), F7, F8 or an armed F2/F3, and entries: opens,
  closes, accepts with v and w in ±2500 (so VELOCITY, YAW and SEQ refusals occur), contact-prone placements; 20 .. 400
  ticks. LOG writes are not drawn: the LOG line and rule are unchanged in 2D and the 1D tests keep them.
- **Red first:** on today's core the 2D files are refused (`unknown key`), so every 2D case fails; the 1D cases pass.
- **Run time** is measured at the green step; if the suite's 500 take more than about 3 minutes, the plan's numbers
  go to the lead before the commit.

### 6.3 A5: the 2D replay (`tests/host/test_t17_replay.py`, new)
- For each A4 case, the accept log extracted from C's printed live section (WRITER plain, ACCEPT, LOG, FAULT
  F2/F3/F8, `docs/trace-format.md:118-119` with `F[238]`) is replayed by `sim_replay2d`; the two sections are equal
  by the determinism claim's fields: every TRACE field but `wall_ns`, every CONTACT and FAULT line, the WRITER,
  ACCEPT, LOG and FAULT F2/F3/F8 lines, LAUNCH, SUMMARY but `max_lateness_ns`, SCENARIO but `mode=`; the replay's
  REPLAY line has the log's hash and entry count.
- **Seeds**, each caught (the comparison fails, with the first different line named): S1 an ACCEPT's `w` changed by
  100 within limits; S2 a dropped ACCEPT line; S3 a dropped WRITER line; S4 the 1D `sim_replay` given a 2D log
  (refused, rc 2); S5 a 2D log's ACCEPT cut to the 1D form (refused, rc 2).
- **Red first:** today's core has no `sim_replay_parse_form` and no 2D ACCEPT; the driver does not build, so every
  case fails with the test's tag.

### 6.4 A6: 1D unchanged (exactness point 6), and both identities
- **`core_same.py`** (T-16's, copied with the old core set to `44774f6`): `sim_host.c` and `sim_replay.c`
  (unedited) built against `44774f6`'s headers and against the branch's; every output equal byte for byte on the
  1293 committed sections' inputs, the 33 T-07-form sections and 6000 seeded 1D cases, through `sim_replay`,
  `sim_host replay`, `replay-new` and `scenario`; and `sim_replay2d` on the same 1D inputs equal to `sim_host
  replay-new`. Its planted check (as T-16's) shows it sees one changed byte.
- **The identities at the close:** T-15's and T-16's `identity.py` rerun, each expecting `IDENTITY=PASS ...
  sections=1293 same=1194 excluded=99`, T-16's also `full=1192 scenario=788`.
- **The committed suites** stay green: `test_sim_core2d.py` (P1 still uses the 1D `scenario_text`), the fuzz-0
  patch tests (fact 9), `test_t07_grammar.py` (but case `unknown-2d`, fact 11), `test_simd_source.py`.

### 6.5 Mutants (each with its named test, shown to run: CLAUDE.md lesson T-04c)
On a copy under `build/t17/mutants/`, from a clean build, each caught by the named test:

| Mutant | Change | Caught by |
|---|---|---|
| m-g1 | the duplicate check applies to `obstacle` | A3 (16 obstacles) |
| m-g2 | `cross >= 0` accepted (collinear) | A3 (collinear rows) |
| m-g3 | OR8's loop not extended | A3 (G12 rows) |
| m-g4 | `missing_goal` dropped | A3 (G13 row), `test_t07_grammar` |
| m-g5 | 17 obstacles accepted | A3 (G2 row) |
| m-p1 | SCENARIO prints obstacles in reverse order | A3 (keys text), A4 |
| m-p2 | LAUNCH prints `plant=1d` always | A4 |
| m-p3 | TRACE prints the true scan's beams | A4 |
| m-p4 | only the first contact record printed | A4 |
| m-p5 | ACCEPT's `w` not recorded (prints 0) | A4 (A5 cannot: live and replay both print 0) |
| m-r1 | the replay applies ACCEPT without its `w` | A5 |
| m-r2 | the parser takes a 4-field ACCEPT in a 2D log | A5 (S5) |
| m-s1 | simd allocates `rec2d` for every run | source guard (6.5a) |
| m-s2 | simd never calls `sim_full_scan` | source guard (6.5a) |

(6.5a) A new source guard in `tests/host/test_t17_simd_source.py` (new; `test_simd_source.py` is not edited)
checks that `main` allocates `rec2d` only under `sc.plant_2d`, joins it to the out-of-memory test, calls
`sim_full_scan` between `sim_new_form` and `sim_print_head`, and parses the log with `sim_replay_parse_form` and
`sc.plant_2d`. Its mutants are anchored on text that occurs once (CLAUDE.md lesson T-07 M2, M3).

### 6.6 The new fixtures (R361 item 5)
A new folder `target/tests/fixtures2d/` (proposal, Q-L8), beside `fixtures/`, which the Makefile does not stage (it
stages `$(FIXTURES)` only; T-11 decides staging for the first QNX 2D run). Files: `d-aisle.scn` (section 7.1's
example), `d-turn.scn` with `d-turn.accept` (a 2D accept log: turns that pass a shelf and reach the goal),
`d-contact.scn` (the person and an obstacle met at one tick), `d-max.scn` (16 obstacles of 6 vertices at the widest
values: the longest SCENARIO line). Each is run by A3 (accepted), A4/A5 (as fixed cases) and its printed section's
hash is recorded in the evidence. `f0`-`f5` and every committed fixture stay byte for byte; the baseline gate and
`test_fixtures.py` show it.

### 6.7 The other scripts
- **A2's document check** (`a2_docs.py`, new, from T-15's `a2_ruled.py` pattern): reads the ruled text between
  section 7's markers in this plan at the ruling's commit (R362 edits applied by script if any) and the two documents
  at `44774f6` and at the doc commit, from git's objects; prints SAME per addition when the new file equals the old
  with the block inserted at its place (7.1 after `docs/scenario-format.md:237`, 7.2 after
  `docs/trace-format.md:576`), finds no other changed line, and no added line over 120 characters (both files
  already hold longer lines, table rows among them, which R361 item 2's limit on the additions does not reach); shown
  red on a planted copy.
- **The paths check** (`paths_check.py`, from the plan's text, not T-16's script: CLAUDE.md lesson T-16): every
  builder commit's paths, refused when "Don't" names one.
- **The baseline gate** at `fbc7860` (as T-16, from a fixed folder under TMPDIR, its sha256 checked).

## 7. The document additions (R361 item 2): the full draft text
Each block is inserted whole, adding lines only; every line is at most 120 characters (`draft-check.txt`).

### 7.1 `docs/scenario-format.md`, "Keys new in v5": inserted after line 237, the end of the F8 paragraph
<!-- T-17 ADDITION scenario-format.md BEGIN -->

**The 2D keys (T-17; R361 items 1 and 2; spec D7.1, D7.7, D1.4, D1.7, D1.11, D1.12; new in v5).** From T-17 the
seven keys below are read as this paragraph says, in place of the refusal as an unknown key that the first paragraph
of this section describes (T-07's text). A file with any of them is a **2D file** and runs by "The 2D plant (new in
v5)" below; a file with none is a 1D file, read and printed as above, byte for byte. Numbers have the form of "File
format" (decimal, no sign, no leading zeros); lengths are in mm. Each key is new in v5.
- `robot_start_y_mm`: 0 .. 100000, default 0; the front centre's y at tick 0 ("The state").
- `robot_heading_mdeg`: 0 .. 359999, default 0; the heading at tick 0 in millidegrees, counter-clockwise from the
  x axis, turned into a binary angle as "The state" says.
- `person_y_mm`: 0 .. 100000, default 0; the y of the person's centre (its x is `person_x_mm`).
- `person_radius_mm`: 0 .. 1000, default 0 (a point person); the person's radius R ("Footprint and contact").
- `yaw_accel_mrad_s2`: 100 .. 20000, a multiple of 100, default 4000 (the standard value); A of "Yaw".
- `obstacle=<x1>,<y1>,<x2>,<y2>,...`: one obstacle, 3 to 6 vertices of two numbers each (6 to 12 numbers, one comma
  between each two, nothing else), each number 0 .. 100000, counter-clockwise and convex (below). The key may
  repeat, up to 16 lines: the one exception to the rule of "File format" that a key appears at most once (D7.7).
  The obstacles' ids are 1, 2, ... in file order. Default: no obstacle.
- `goal=<x1>,<y1>,<x2>,<y2>`: the goal region of "The goal", four numbers 0 .. 100000 with `x1 < x2` and `y1 < y2`.
  Required in every 2D file (D1.7), so a 1D file never has one.

The checks, each refusal with its reason word on stderr (exit 2, before any device is attached, as above). Each line
is checked when it is read, in file order, after the line rules of "File format":
- a repeated key other than `obstacle` is refused as every repeated key is (duplicate key);
- the 17th `obstacle` line: `too_many_obstacles`;
- `robot_start_y_mm` or `person_y_mm` not a number 0 .. 100000: `position_out_of_range`;
- `robot_heading_mdeg` not a number 0 .. 359999: `heading_out_of_range`;
- `person_radius_mm` not a number 0 .. 1000: `radius_out_of_range`;
- `yaw_accel_mrad_s2` not a multiple of 100 in 100 .. 20000: `yaw_accel_out_of_range`;
- `obstacle` not 6 to 12 numbers, an even count, each 0 .. 100000: `obstacle_out_of_range`; then the turn test
  below: `obstacle_clockwise` or `obstacle_not_convex`;
- `goal` not four numbers 0 .. 100000: `goal_out_of_range`; `x1 >= x2` or `y1 >= y2`: `goal_out_of_order`.
After the last line, after the file checks above (missing keys, OR8, OR6, OR4, OR5 and F8's):
- OR8 covers these keys too: any of them in a file with no `contract_version`, or with `contract_version=4`, is
  refused (`v5_key_in_v4_file`), naming the first such key in this section's order (the table, then this list);
- last, a 2D file with no `goal` line is refused (`missing_goal`).

**The turn test, in integers.** For an obstacle with vertices V_0 .. V_(n−1) in file order (mm; after V_(n−1) comes
V_0), let `cross(j, i) = (x_(j+1) − x_j) × (y_i − y_j) − (y_(j+1) − y_j) × (x_i − x_j)` for each edge j and each vertex
i other than V_j and V_(j+1). The obstacle is accepted when every `cross(j, i)` is above 0: every other vertex lies
strictly to the left of every edge, so the polygon is convex and counter-clockwise. A vertex on the line of an edge
(collinear vertices, a repeated vertex) is refused. When every `cross(j, i)` is below 0 the polygon is convex but
clockwise (`obstacle_clockwise`); otherwise it is `obstacle_not_convex`. Each product is at most 10^10 in magnitude,
so `int64` holds every value.

**The SCENARIO line of a 2D file.** After `contract_version=5` and the F6, F7 and F8 keys the file declares (as
above), and before the constants, it carries `plant=2d`, then the five number keys in the list's order, each always
printed (its default when the file leaves it out), then one `obstacle=...` per obstacle in id order, then `goal=...`;
an obstacle's and the goal's numbers are printed as parsed, which is the file's text. After `lease_ticks` come two
more constants, `robot_width_mm=500 wmax_mrad_s=2000` (`SIM_ROBOT_WIDTH_MM` and `SIM_MOTOR_WMAX`, "Constants" below).
`docs/trace-format.md`, "The 2D form", gives the whole line. A 2D file of the largest kind (16 obstacles of 6
vertices) is under 2000 bytes, inside the 4096-byte limit of "File format"; the 16384-byte limit that spec D7.4 gives
contract-5 files is not built yet (T-11).

Example (a 2D file):
```
# an aisle along y = 50 m, a shelf 3 m to the right of it, a person 3 m to the left; the goal 50 m ahead
name=d-aisle
ticks_total=3000
robot_start_mm=10000
person_x_mm=40000
person_appear_tick=100
lidar_latency_ticks=2
accel_mm_s2=1000
brake_mm_s2=2000
contract_version=5
robot_start_y_mm=50000
person_y_mm=53000
person_radius_mm=250
obstacle=30000,46000,34000,46000,34000,47000,30000,47000
goal=60000,45000,65000,55000
```
<!-- T-17 ADDITION scenario-format.md END -->

### 7.2 `docs/trace-format.md`, a new last section, appended after line 576
<!-- T-17 ADDITION trace-format.md BEGIN -->

## The 2D form (T-17; R361 items 1 and 2; spec D8.1 (a), D8.2 (a), D8.7 (a); new in v5)
A run of a 2D scenario file (`docs/scenario-format.md`, "Keys new in v5": a file with any 2D key) prints its section
in the T-07 form above, with five line kinds in their 2D form: SCENARIO, LAUNCH, TRACE, CONTACT and ACCEPT. Every
other line keeps the form given above: REPLAY, STALL, CYCLE, WRITER, CLIENT, LOG, DENIED, FAULT (F1 keeps
`person_x_mm` only) and SUMMARY (its `contact` is the first contact tick, of the person or an obstacle; it counts no
CONTACT line). A 1D file's run prints every line as above, byte for byte. A section holds one form: a 2D section
with a 1D TRACE, CONTACT or ACCEPT line, or a 1D section with a 2D one, is malformed. The readers learn this form in
T-12 (R361 item 3); until then no 2D run is published or judged. New in v5.

**SCENARIO.** `SCENARIO sha256=<hex> file=<basename>`, the 1D keys, `contract_version=5` and the declared F6, F7 and
F8 keys as above, then the 2D part, the constants, two 2D constants and the mode, each piece after one space:
```
plant=2d robot_start_y_mm=<n> robot_heading_mdeg=<n> person_y_mm=<n> person_radius_mm=<n> yaw_accel_mrad_s2=<n>
obstacle=<x1>,<y1>,...,<xn>,<yn>        (one per obstacle, in id order; none when the file has none)
goal=<x1>,<y1>,<x2>,<y2>
robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10
robot_width_mm=500 wmax_mrad_s=2000 mode=<live|replay>
```
These pieces are one line in the record. Every 2D key is printed, its default when the file leaves it out; the
numbers of an obstacle and of the goal are printed as parsed, so they equal the file's text. With 16 obstacles of 6
vertices and every field at its widest, the keys and constants are 2125 characters (`plan_arith.txt` in
`docs/evidence/T-17/`); the whole line adds the hash, the file name and the mode.

**LAUNCH.** `LAUNCH prefix=/dev/sim contract=5 plant=2d`: `plant=2d` in place of `1d` (spec D8.7 (a)). A 2D file is
always under contract 5.

**TRACE** (spec D8.2 (a)): the 1D line's fields up to `contact`, then the 2D fields, then `wall_ns`, still last; 50
fields after the word TRACE, in one line:
```
TRACE <tick> <x_um> <v_um_s> <cmd_mm_s> <state> <range_true_mm> <range_rep_mm> <rep_tick> <rep_valid> <person>
      <contact> <y_um> <heading> <w> <cmd_w_mrad_s> <goal> <beam_0> <beam_1> ... <beam_32> <wall_ns>
```
The fields, from `docs/scenario-format.md`, "The 2D plant (new in v5)":
- `x_um`, `v_um_s`: the front centre's x and the speed along the heading. `cmd_mm_s`, `state`, `rep_tick`,
  `rep_valid`, `person` and `wall_ns`: as in 1D. `contact`: 1 from the first contact tick on (the person or any
  obstacle).
- `range_true_mm`: beam 16 of the true scan; `range_rep_mm`: beam 16 of the reported scan (the v1 lidar reading).
- `y_um`: the front centre's y.
- `heading`: θ, the heading as a binary angle, 0 .. 4294967295 (2^32 units per turn, counter-clockwise from the x
  axis; 1073741824 is a quarter turn).
- `w`: the yaw rate in binary-angle units per second, signed, counter-clockwise positive (a multiple of 200).
- `cmd_w_mrad_s`: the commanded yaw rate in mrad/s after the tick's lease check, signed.
- `goal`: 1 from the goal's first tick on, else 0.
- `beam_0` .. `beam_32`: the reported scan's 33 ranges in mm, 0 .. 10000, beam 0 first (45° to the right of the
  heading): every range 10000 while the scan is invalid, and the held scan during F6 ("The scan").

**CONTACT** (spec D8.1 (a)): one line per contact record ("Footprint and contact"), at the record's tick, in the
place of the 1D CONTACT line (after the tick's CYCLE line): the person's first, then obstacles in id order.
```
CONTACT <tick> with=<person|id> x_um=<n> y_um=<n> heading=<n>
```
- `with`: `person`, or the obstacle's id, 1 .. 16 (its place in the file's order).
- `x_um`, `y_um`, `heading`: the robot's front centre and heading at that tick, as on the tick's TRACE line.
- A run has at most 17. The first is at the contact tick; several can share a tick, and a later one can come after
  it, since the robot is held still but the person can appear on it.

**ACCEPT** (positional, as the 1D line):
```
ACCEPT <tick> <seq> <velocity_mm_s> <yaw_rate_mrad_s>
```
- `yaw_rate_mrad_s`: the accepted command's yaw rate in mrad/s, signed; 0 for a contract-1 command (12 bytes, no yaw
  rate), the only kind a controller can send before the motor command of T-11.
- It is accept-log input. The accept log of a 2D section holds this form; the core's accept-log parser takes it
  only with a 2D scenario file and the 1D form only with a 1D file (anything else is a malformed line, rc 2). The
  yaw rate's magnitude must be at most 9999 there, as the velocity's; a yaw rate the motor refuses (above 2000 in
  magnitude, reason 7 `YAW`) stops the replay with rc 4, as any refused entry does.
- The extraction pattern of "Accept log and replay" is unchanged. The determinism claim holds as written, with the
  2D TRACE fields, every 2D CONTACT line and the 2D ACCEPT lines in it, and LAUNCH compared as in the T-07 form.

**Memory and serial cost** (arithmetic, `docs/evidence/T-17/plan_arith.txt`; estimates until the first QNX 2D run
measures them, T-11): a 2D run keeps 296 more bytes of record memory per tick (the full scan's record; 17760296 bytes
for 60000 ticks) and prints a TRACE line of about 300 characters (330 at most with a 13-digit `wall_ns`). simd
refuses a 2D run whose record memory it cannot allocate as it refuses a 1D one (`simd: out of memory for the trace`,
exit 1, before any device is attached). A 1D run allocates and prints as before.
<!-- T-17 ADDITION trace-format.md END -->

## 8. Sequencing after the ruling (each commit on `plant-2d`, `git branch --show-current` checked first)
1. The document additions as ruled (`a2_docs.py` SAME for both; suite; their own commit, R361 item 2: "before code").
2. The tests and drivers (A3, A4, A5, the source guard, the changed T-07 case, the fixtures), run red on today's
   core from a clean build and recorded; then the parser, the printers, the replay parser, simd's wiring and
   `sim_replay2d.c`; the green run, `core_same.py`, the 2000-case A4 record, the mutants, the builder's compile
   try; suite; one commit.
3. **Stop for the owner's `make target`** (A7) at that commit; `target/` does not change after step 2.
4. The close: the compile record, both identities, `paths_check.py`, the baseline gate, `report.md` with Q-P5's list
   (A9); suite; commit; hand-off.
Before each suite: `compgen -e | grep -c '^QNX_'` prints 0 (R311). No QEMU, no QNX build by the builder.

## 9. Assumptions
- R361's items are the rule; the ruled additions (section 7 as R362 rules it) are the text C and the model are both
  written from. C and the model are two implementations of one text, compared with each other and, for 1D, with
  the committed records; nothing here is compared with a real robot (R205).
- T-16's core is right for every 2D rule (R360 closed it); this card prints what it holds and does not change it.
- Seeded random cases find disagreements in what they draw; they say nothing about what they do not draw.

## 10. Questions for the lead (R362)
1. **Q-L1 Heading range:** `robot_heading_mdeg` 0 .. 359999 (one value per heading), or 0 .. 360000?
2. **Q-L2 2D constants on SCENARIO:** append `robot_width_mm=500 wmax_mrad_s=2000` after `lease_ticks` on 2D lines
   only (as the 1D line prints its constants), or print none?
3. **Q-L3 The 2D CONTACT form:** `CONTACT <tick> with=<person|id> x_um=<n> y_um=<n> heading=<n>`, one line per
   record, at most 17?
4. **Q-L4 Collinear vertices:** refused (strict turn test, section 3.3; recommended), or admitted?
5. **Q-L5 TRACE units:** `heading` as the binary angle and `w` in binary-angle units per second (exact, the core's
   own state), or converted (millidegrees, mrad/s; rounded)?
6. **Q-L6 A 2D run without the full scan:** every tick counted lost (`complete=0`, rc 3), as section 2 proposes, or
   refused before tick 0 (which `sim_init`, a `void` function, cannot do without a new return path)?
7. **Q-L7 Where ACCEPT's yaw rate is kept:** in `sim_trev`'s `pgid` (no size change), or a new field (every
   `trev` buffer grows, 1D runs included)?
8. **Q-L8 Fixtures folder:** `target/tests/fixtures2d/`, not staged into the image until T-11?
9. **Q-L9 Reason words and order:** the words of 3.1 and `missing_goal` as the last check?

## 11. This plan's own evidence (the first commit)
`locks/card` = `T-17`; `next-91.txt` (sha256 `aba7bffe98479c8c16ecd3e501f8915138af6119ada0541578bf9baa57789013`, equal
to next.sh's); this plan; `anchors.py` → `anchors.txt`, `plan_arith.py` → `plan_arith.txt`, `patch_map.py` →
`patch_map.txt`, `draft_check.py` → `draft-check.txt` (each record's first line is its command; no absolute path or
login name); `suite.sh` and `suite_summary.py` (T-16's, with T-17's paths only); the suite's records
(`suite-plan-host.txt`, `suite-plan-hero.txt`, `suite-plan-times.txt`, `suite-plan.txt`) and the hash list of the
commit's files (`plan-files.sha256`), checked by `suite.sh` after the run.

## 12. The suite before this commit
`timeout 3700 bash --norc docs/evidence/T-17/suite.sh plan` (`make host-test`, then `make hero-test`; R311's check
before, R305's after), then `suite_summary.py plan` into `suite-plan.txt`; commit only on `SUITE=PASS`, in a separate
step.

## UNVERIFIED
- Everything in sections 2-6 is a design: no line of it is built or run. Section 7 is draft text until R362.
- The A4 run time (6.2) and every count of cases (until their runs).
- The QNX sizes and stack use (section 4) and the serial log's handling of a 2480-character line: not run; the
  first QNX 2D run is T-11's.
- That T-12's list (5.2) is complete: it is what this reading found, not a run of the readers on a 2D section.
