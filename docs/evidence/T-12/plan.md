# T-12 plan: checker-v8, part 1 (every record form read; K1-K4 and K7 in 2D)
Card `docs/tasks/T-12.md` with R384. NEXT 107 (`next-107.txt`, sha256 `109730639bb4...`, the value next.sh printed).
Builder: Opus 5.5 / xhigh. Written 2026-12-07 on `plant-2d`, HEAD `61227f0` (the owner's T-12 card commit). No code
before the plan ruling. Questions the spec or the documents leave open are in section 9, each with my recommendation
first; none is decided here (NEXT 107 item 3, R384 item 2). Compaction: one automatic compaction before this file was
written, while reading (item 1); the hand-off line gives the count from the transcript.

## 0. Checks (NEXT 107 item 1)
| Command | Output |
|---|---|
| `git branch --show-current` | `plant-2d` |
| `git rev-parse --short master` | `2ac2596` |
| `git log -1 --format='%H %s'` | `61227f0c284c... lead: T-12 card, checker-v8 part 1 (R384)` |
| `compgen -e \| grep -c -E '^(QNX_\|PYTHONDONTWRITEBYTECODE\|MAKEFLAGS)'` | `0` |
| `sha256sum docs/tasks/T-12.md` | `4254971b7697...` |
| `cat locks/card` (before this commit) | `T-11b` (this commit sets `T-12`) |

Read: CLAUDE.md; `docs/CONTEXT.md` (v4.9: R176, R184-R196, R350); `docs/WORKFLOW.md` (baseline gate :167-180,
template); the card and R384; T-07, T-07b, T-11, T-11b, T-15, T-16 and T-17 (their rulings, for T-12's items);
`docs/spec-v1.md` section 1 (D1.6 :247-274, D1.7 :276-295), section 2 (:415-774), the amendment sections as cited;
`docs/checker-rules.md`; `docs/trace-format.md` (1D forms :28-55, T-07 form :432-491, F8 :534-583, 2D :585-667,
REJECT :668-706); `docs/scenario-format.md` (v5 keys :190-311, the 2D plant :324-481, allowances :482-549); the T-12
lists (`docs/evidence/T-17/report.md` Q-P5, `docs/evidence/T-11b/report.md:117-141`); T11-03
(`docs/evidence/T-11/triage-T-11-r1.md:13`); R383 (`docs/evidence/T-11b/triage-T-11b-r1.md`); `checker/`,
`host/evidence.py`, `host/a6_check.py`, `target/include/sim_trace_read.h`, `target/include/lab_judge.h`,
`tests/host/sim_replay.c`, `tests/host/sim_replay2d.c`; `host/baseline_gate.py`, `host/freeze_check.py`,
`host/verify_compare.py`. Two read-only searches (subagents; each claim used below was re-read in the file before
it was cited): what pins checker-v7's files, and which tests pin the readers' refusals.

## 1. The shape of the work (Q-G1 decides it)
The card names in-place changes (Scope 1: `docs/checker-rules.md`; Scope 2: `checker/evidence_in.py`,
`host/evidence.py`, `host/a6_check.py`). Each of those files is guarded or pinned today, so an in-place change at any
commit of this card makes three other things false:
- **A9's gate.** The baseline guards `docs/checker-rules.md`, `checker/*.py`, `host/evidence.py`, `host/a6_check.py`
  and four more (`host/baseline_gate.py:76-79`; `tests/baseline/verdicts.json` "guarded"); "a guarded file changed"
  is exit 1 (`host/baseline_gate.py:39-44`), found before the checker starts (`:26`). A9 asks for exit 0 at `fbc7860`.
- **verify.sh's tests** (`tests/host/test_verify_sh.py:83-85`, `test_t04e_verify_reports.py`,
  `test_t04g_verify.py`) run the working tree's checker against checker-v6's committed records, and
  `host/verify_compare.py:103-106` fails when the checker files differ from the record's (`checker/check.py:39-40`:
  check, evidence_in, rules, report, `host/evidence.py`). Moving verify.sh to v8 is T-12b's (R384 item 1), and the
  suite must pass before every commit.
- **The tag pins.** `tests/host/test_checker_rules.py:704-751` (K1-K4's functions byte-identical to checker-v1 and
  checker-v2), `tests/host/test_t04b_matrix_source.py:133-140` (`git diff checker-v3 -- checker/` empty),
  `tests/host/test_checker_independence.py:41` (checker/ holds exactly four files) and `:233-238` (the checker may
  read only `target/tests/fixtures`), `host/freeze_check.py:49` (CHECKER_PATHS against the newest checker tag).

**Recommended (Q-G1 (a)): side by side, under a working name, until the freeze.** v8's code is new files only:
`checker8/` (its reader, rules, geometry, report, command and thresholds file), `docs/checker-rules-v8.md` (the
rules document's v8 text, written before the code), and two new host modules, `host/evidence8.py` (the new forms'
kinds, F8 as input, the mixed-form refusal, F-S1-1/F-S1-2) and `host/a6_forms8.py` (rule 9's driver by form and the
new-form section checks). No guarded or pinned file changes in T-12, so the gate at `fbc7860` exits 0 at every
commit (A9 as written), verify.sh and every pin stay true, and v7 keeps judging. The swap (checker8 into checker/,
the document into `docs/checker-rules.md`, `host/evidence.py` and `host/a6_check.py` importing the two modules, the
pins moved, the owner's new baseline) is one reviewed commit in the freeze sequence after T-12b (R350 items 6-7).
Working name: **checker-v8-pre** (never a tag: `host/freeze_check.py:50`, `:119-120` refuse any `checker-v` tag
that is not `checker-vN`). Every line it prints starts with `checker-v8-pre (working name; not a tag, not frozen):`
and every record says `engineering output, not published (R187)`.

The other options, and what each moves, are in section 9 (Q-G1 (b), (c)). The rest of this plan is written for (a);
section 7 gives the deltas for (b).

## 2. Q-P1: R384 item 3's list, and how every other row is checked
**The facts.** `docs/evidence/T-12/q_p1_facts.py` (committed with this plan; read-only; not v8 code; stdlib and
`host/evidence.py`'s parser) reads every committed `lab-`/`matrix-` run folder's `serial.log` (48 folders; 505 live
simd sections read, 10 skipped below) and every committed verdict record, and prints D2.6's facts per row. Command and output
(`q-p1-facts.txt`, sha256 `de805a8761b4a4844e8d94df3a20379823161b2b067c2fb7ebe7161b46b7d84d`; the script's sha256
`2978a6a2966c...` is its second line):
```
python3 -I -B docs/evidence/T-12/q_p1_facts.py > docs/evidence/T-12/q-p1-facts.txt
# T-12 Q-P1 facts: 505 live simd sections in 48 committed lab-/matrix- run folders; 119 with a committed verdict record
a_max candidate (rows with a committed verdict record): latest first ACCEPT tick 17 (lab-20261116T222413Z C9) + lease 10 = 27
a_max candidate (all live rows): latest first ACCEPT tick 17 (lab-20261115T163055Z C9) + lease 10 = 27
form: rows with a committed verdict record whose TRACE lines all have 13 fields (the 1D forms): 119 of 119
CHANGES reading=rec: 0
CHANGES reading=rec-present: 0
CHANGES reading=literal: 28
```
The 119 rows are the 19 runs with a committed verdict record (T-03a `lab-20261113T155416Z`, T-05
`lab-20261114T043339Z`, T-03c `lab-20261116T222413Z` = the baseline's run, T-04c `lab-20261118T222336Z`, T-04d
`lab-20261119T153608Z` and `lab-20261119T173829Z`, and 13 matrix runs). Ten sections of four unrecorded folders hold a
SCENARIO line and no TRACE line; the script prints them as `SKIP` (none has a committed verdict).

**Per rule.**
- **K1, K2, K3:** no committed verdict changes. The spec states the equivalence for the 1D case (D2.2, spec
  :471-472: a point person on the centre line gives today's test; D2.4, :536-538: every tick from `r` is judged or
  behind, today's split, "so every committed 1D verdict of K2 is unchanged"; D2.5, :556-557: `w` is 0, "committed K3
  verdicts are unchanged"), and every recorded row is in a 1D form (119 of 119, above). New facts and margins are
  added (D2.11), never a verdict.
- **K4:** D2.6 replaces the rule. Under the readings recommended in section 9 (Q-K4a (a), Q-K4b (a), Q-K4c (a)), no
  recorded row changes: cruise rows hold task speed to `ticks_total` (case 4), person rows reach `J` with
  `R_t <= J` (case 2), the F2/F3 rows are case 3, and I1 and I2 stay FAIL (case 5). Under Q-K4a (b) (every declared
  fault counts in case 1, F4 and F5 included) **28 rows** go from PASS to "does not apply": every f5 row (`FAULT 0
  F5` at tick 0 <= T0) and every C9 (F4 at 40); `q-p1-facts.txt`'s `CHANGES reading=literal` block names each by run,
  row and `section_sha256`. D2.6's own example of a change (logblock under F5 with no person, spec :615-617) has no
  recorded row: every recorded no-person row (C1, C9, I1, M1) has no F5.
- **K5:** v8-pre keeps checker-v7's K5 for the committed forms (K5 under v8 is T-12b's, R384 item 1), so none
  changes.
- **K7:** new. Every 1D row is "does not apply: no obstacle in this scenario" (D2.3 (a)), which is not a verdict.

**The list (R384 item 3).** With the recommended readings it is empty: `LISTED=0`. If the lead rules Q-K4a (b), it
is the 28 rows of `q-p1-facts.txt`, each with its reason "D2.6 case 1: the declared fault's tick is at or before
T0". The plan ruling fixes which; the step that codes K4 commits the ruled list (`v8-list.txt`, generated from
`q-p1-facts.txt` by a committed script, with its sha256) before any v8 code runs on a committed run.

**How every other row is checked (A4).** `docs/evidence/T-12/a4_compare.py` runs `checker8/check.py matrix` on every
run Q-A4 names and compares every cell (row x K1-K5, and K7 "does not apply" on every 1D row) with the committed
record (each run's `matrix.json` and row files; the baseline file for its run). It prints one line per difference
and `DIFF=<n> LISTED=<m>`; a difference not on the list is a stop (R384 item 3). Red first: a planted copy of
v8-pre with K4 case 4 judged to `ticks_total - 1` gives `DIFF>0` on a stated row. Input checks first (CLAUDE.md
"Evidence"): every record and log exists, is non-empty and has its committed sha256.

## 3. Q-P2: the readers
"Today" is HEAD `61227f0`; "card" is who changes it. Under Q-G1 (a), "T-12" means a new file in T-12 that the swap
puts in place; under (b), the named file itself.

| Reader | Reads today (file:line) | Must read | Card |
|---|---|---|---|
| `checker/evidence_in.py` (v7) | T-03a and T-03b SCENARIO lines only (`:34-41`, `:165`); TRACE of 13 tokens (`:179`); FAULT F1-F5 by name (`:189`); CONTACT and ACCEPT of 4 tokens; a fixture of at most 4096 bytes (`:128`) from `target/tests/fixtures` only; a repeated key refused (`:79-87`); RUN fault F2/F3/F4 (`:383-389`); RUN `scenario_sha256` against the file (`:362`) | unchanged; `checker8/evidence_in.py` reads every form below | T-12 (new file) |
| `checker8/evidence_in.py` (new) | - | the committed 1D forms as v7 does, byte for byte in what it accepts; the T-07 form (LAUNCH `contract=4\|5 plant=1d\|2d`, CYCLE, FAULT F6/F7/F8 in their forms `docs/trace-format.md:474-478`, `:538`, SCENARIO's `contract_version` and F6/F7/F8 keys, RUN's ` prefix=`, CLIENT `device=scan`, SUMMARY with and without `reject_total`); the 2D form (`:585-667`: SCENARIO `plant=2d` with the 2D keys, `obstacle=` repeated up to 16, the D7.7 exception to the repeated-key refusal; TRACE of 50 fields; `CONTACT <t> with=`; ACCEPT of 5 fields); the allowance form (`:668-706`: REJECT, `reject_total`, `FAULT 0 F5 delay_max=`, the allowance keys, `log_delay` and `lidar_age` repeated up to 256 times, a contract-5 fixture up to 16384 bytes, D7.4 (a)); the runner's EXIT line, `restarted_pid=overflow` included (T11-02); fixtures from the folder the run's manifest names | T-12 |
| `host/evidence.py` | SIMD_KINDS has no LAUNCH, CYCLE or REJECT (`:73-74`; RESULT_RE is built from it); `plant_text` (`:441-443`); INPUT_FAULT_RE is `F[23]` (`:446`), so F8, which is accept-log input (`docs/trace-format.md:142`), is dropped from `accept_log` (`:461`); F-S1-1 and F-S1-2 (`docs/tasks/T-07.md:215-216`, R330) | the new kinds; F8 as input; a mixed section refused by name; F-S1-1 (check-run on an edited `serial.log`) and F-S1-2 (unknown kinds against the parser rule) | T-12 (`host/evidence8.py`, new) |
| `host/a6_check.py` | one replay driver, `tests/host/sim_replay.c` (`:105`, `:388-411`); REPLAYED (`:195`); TRACE of 13 tokens (`:264`); SUMMARY keys of the committed forms (`:284-305`); rule 9 (`:435-499`) | rule 9's driver by the section's form: the committed forms with `sim_replay.c`, the T-07 form (1D and 2D) with `sim_replay2d.c` (`tests/host/sim_replay2d.c:1-14`; R361 item 3); the new kinds in rules 8 and 10; REJECT and CLIENT as live-only lines outside the replay comparison (a replay has none, R374 item 2); SUMMARY compared without `reject_total`, which a replay prints as 0 (R374 item 2; T-11b's live a-lb row has 1995), the row gate checking it against the REJECT lines instead | T-12 (`host/a6_forms8.py`, new) |
| `tests/host/sim_replay.c` | the committed forms; refuses a 2D accept log, rc 2 (pinned: `tests/host/test_t17_replay.py:203-207`) | unchanged | none |
| `tests/host/sim_replay2d.c` | the T-07 form, 1D and 2D, SUMMARY with `reject_total=0`; no REJECT line (`grep -c REJECT` gives 0; REJECT is live-only) | unchanged. UNVERIFIED: that it replays an allowance section's plant lines to equality (the first test of step 3) | none |
| `target/include/sim_trace_read.h` (sim_test, lab_test, on the target) | SCENARIO of at most 798 characters (`char scenario[800]`, `:95`; 799 or more refused, `:183`; a 2D line is about 2480 and an allowance line up to about 13300); TRACE of 12 fields (`:193`); CONTACT 3 (`:244`); ACCEPT 3 (`:271`); FAULT F1-F5 (`:346-390`); the T-03a SUMMARY only (`:464`) | the T-07 form, F6-F8, the 2D lines, REJECT, `reject_total`, the long SCENARIO line | T-12b (Q-L1) |
| `target/include/lab_judge.h` | row D1 replay equality (`:1084-1099`) and the row judges, through sim_trace_read.h; guarded by the baseline (`host/baseline_gate.py:79`) | what D13.1 (c) needs for new-form lab rows (R326 item 1, R329 Q-L1) | T-12b (Q-L1) |
| the ktrace event `SIM_TREV_ACCEPT_W` (T-17 Q-P5 item 10: its pgid field holds the yaw rate) | no host reader decodes it (`git grep` finds only `target/include/sim_core.h` and `tests/host/test_t17_simd_source.py`) | nothing until a reader of that event is written | none |
| `tests/host/sim_model.py` `scenario_check` | the host model of simd's file rules | never a checker or reader input (R383, R384 item 7) | none; A7's script |

The T-17 list (the card names items 1-9; the report has 10) and the T-11b list, item by item:
- T-17 1 (2D only when SCENARIO ` plant=2d ` and LAUNCH `plant=2d`; mixed and committed-form 2D refused), 2
  (`host/evidence.py`), 3 (`checker/evidence_in.py`), 4 (a6's driver), 7 (line lengths), 8 (binary angles), 9 (no
  full-scan records: missing evidence): T-12, in the table's new files. 5 (sim_trace_read.h, lab_judge.h): T-12b.
  6 (the 2D rules): sections 4-6 below. 10: the table's ktrace row.
- T-11b 1 (REJECT's form), 3 (`reject_total`: the row gate counts the REJECT lines and requires `reject_total` at or
  above them, D3.5 (a) case (3); K6 itself is T-12b's), 4 (`FAULT 0 F5 delay_max`), 5 (the allowance SCENARIO line),
  8 (determinism: a6 rule 9), 9 (D6.1's table: contract 4 and 5 forms), 10 (a contract-5 file without allowance keys
  keeps `lidar_latency_ticks`): T-12. 2 (D3.3's split), 6 (the recomputation rules and the generator: the compliance
  computation, D3.x, D8.4), 7 (`age_max_ticks`, a status field, never in a section): T-12b (R384 item 1).
- Items the cards hand to T-12 outside those lists: R367/R352 E1 (`docs/tasks/T-11.md:160-163`: a row whose EXIT line
  says `restarted_pid=overflow` is INCONCLUSIVE: T-12's reader); T11-02 (read the EXIT line, not the code: T-12);
  T11-03 = R384 item 6 (T-12; section 6); R374 item 2 and R374 item 10 (K6 and the v4 rows under an allowance: T-12b);
  R329 Q-L4 (the lab's capture priority for F7 rows, `docs/tasks/T-07.md:186-189`) and the timing gate's F7 rows
  (`T-07.md:166`): T-12b (section 4 of the spec); R345 Q-S2-2 (section 5 and Q-S1).

## 4. Q-P3: the integer geometry of K1, K7 and K2 in 2D
All in `checker8/geometry.py`, Python integers (no float anywhere: an AST test refuses float literals, `/` and the
`math` module's float functions in it), written from `docs/scenario-format.md` "The 2D plant" (`:324-481`), never
from `sim_core.h` (R53; `tests/host/test_checker_independence.py`'s audit-hook test is copied for `checker8/`). Units:
positions um, angles binary (2^32 per turn), sin and cos Q30, speeds um/s, yaw rates binary units per second.

| Function | Document | The core's counterpart (for the agreement test only) |
|---|---|---|
| `tdiv`, `isqrt`, `ceil_div` | "Numbers and the three integer operations" `:333-343` | `sim_tdiv` `:352`, `sim_isqrt` `:358` |
| `sin_cos(theta)` | "Sine and cosine" `:363-380` | `sim_sin_cos` `:409` (`sim_taylor_sin/cos` `:385`, `:397`) |
| `yaw_rate(c)`, `yaw_step(A)` | "Yaw" `:382-399` | `sim_yaw_rate` `:447`, `sim_yaw_step` `:453` |
| `frame(P, pose)` | "The robot's frame" `:410-415` | `sim_frame` `:460` |
| `person_meets(a, b, R)` | "Footprint and contact" `:417-425` | `sim_person_meets` `:469` |
| `polygon_meets(poly, pose)` | `:426-433` | `sim_polygon_meets` `:481` |
| `beam_range(i, pose, world)` | "The scan" `:439-462` | `sim_beam_range` `:633`, `sim_polygon_beam` `:585` |
| `in_goal(x, y, goal)` | "The goal" `:463-466` | `sim_rule_goal` `:573` |
| `brake_step(state)` | "Physics" (velocity rule) and "Yaw", "Position and heading" `:400-408` | the core's tick step |

(Line numbers: `docs/scenario-format.md` for the documents, `target/include/sim_core.h` for the core.)

- **K1 (D2.2).** Per tick with TRACE `person=1`: the person's centre in the frame of the tick's pose (x, y and
  heading from TRACE), then `person_meets`. The checker's first meeting tick must equal the `CONTACT ... with=person`
  line's tick; the TRACE `contact` field's first 1 and SUMMARY's `contact` must equal the earliest contact of any
  object (person or obstacle); else INCONCLUSIVE (today's agreement check, `docs/checker-rules.md:154-165`).
  Clearance (the margin, D2.11): `e_a`, `e_b` as the document defines them, clearance um = `isqrt(e_a^2 + e_b^2) - R`
  (0 when they meet), the smallest over the person's present ticks, in mm rounded down: `floor(c / 1000)`. Exact:
  `floor((floor(sqrt n) - R) / 1000) = floor((sqrt n - R) / 1000)` for integer R. In 1D with R = 0 this is
  `p - x_k` ahead and `x_k - 600000 - p` behind.
- **K7 (D2.3).** Per tick, `polygon_meets` for each obstacle; the first meeting tick and id per obstacle must equal
  the CONTACT lines `with=<id>` (one per obstacle at most); else INCONCLUSIVE. Clearance: for apart shapes, the
  smallest distance between the rectangle (corners in the frame) and the polygon (mapped vertices): the minimum
  over vertex-to-segment pairs both ways of the squared distance as an exact fraction `num/den`, then
  `isqrt(num // den)` (`floor(sqrt(floor(z))) = floor(sqrt(z))`), in mm rounded down, with the obstacle's id.
- **K2 (D2.4, D1.6).** For each tick k from `r`: the stopping path is the plant's own braking from tick k's state
  (v toward 0 by `dv_brk` per tick, w toward 0 by `dw` per tick, poses by "Position and heading"), until v = 0 and
  w = 0, then continued along the final heading (R255). `gap_k` is the distance along that path to the first point
  where the swept footprint meets the person. The spec gives no integer construction of the sweep between two poses
  (Q-G2); recommended: each braking step j -> j+1 is a straight piece of length `|v_(j+1)| / 100` (the plant's step
  distance, "Position and heading") along the step's start heading,
  the final ray along the last heading, and on a piece with the person's centre at (a, b) in the piece's frame the
  first meeting is at `s = a - R - c(|b|)`, where `c = 0` when `|b| <= H` and `c = isqrt_ceil(R^2 - (|b| - H)^2)` when
  `H < |b| <= H + R` (rounded so the gap is never overstated); no meeting when `|b| > H + R`. At heading 0, w = 0 and
  R = 0 this is `gap_k = p - x_k`, today's value, negative once the front has passed the person (kept signed so a
  1D FAIL's shortfall facts stay as today). A reversing robot (`v_k < 0`; K2 uses `max(v_k, 0)`): recommended, the
  path is the forward ray from the tick's pose, which gives today's `p - x_k` in 1D (Q-G2). The tick is **judged** when the path meets the person, **behind** when
  the circle lies wholly behind the rear edge along the heading (`a + R < -L` in the tick's frame), else **clear**.
  The inequality is today's, in integers (`docs/checker-rules.md:177-183`). `r` (D2.4): the first tick whose
  reported scan (`rep_valid = 1`) has a beam for which `beam_range` cast at the pose and world of tick `rep_tick`
  finds the person first with a range below 10000, and whose recorded `beam_i` equals that cast; a recorded range
  that differs from the cast is INCONCLUSIVE ("the record contradicts itself"). In 1D this is today's `r` (beam 16 =
  `range_rep_mm`).
- **Agreement with the core** (two tests, neither inside the checker): (1) `tests/host/test_t12_geometry.py` builds a
  small C harness from `sim_core.h` in the test only and compares every function of the table with the checker's on
  the documents' edge values (quadrant edges, `u = 2^29`, R = 0 and 1000, touching corners and edges, an edge lying
  on a beam, collinear and clockwise refusals) and on 20000 seeded inputs per function; (2) over every committed 2D
  row (T-11's 2D excerpt rows, T-11b's `b-2d` rows), the checker's contact ticks and ids equal the CONTACT lines and
  its casts equal every recorded beam on every valid tick (33 per tick), printed as engineering evidence.

## 5. Q-P4: K4 (D2.6, D2.7, D1.7) and K3 with turning (D2.5)
**Inputs** (all from the section and the fixture the checker reads itself; the runner's lines only for identity):
- `v_task = 2000000` um/s (thresholds `k4_task_speed_mm_s`); `R_t` = first tick with `v_k >= v_task`.
- `D_job = min(v_task x T + v_task^2 / a + margin, lidar_max)` (D2.7, factor one half, R255): in um,
  `v x T_ticks / 100 + v^2 / (a x 1000) + k2_margin_um`, rounded down, capped at 10000000; 2040000 at a = 2000.
- `J`: in a 2D file, the first tick the front centre is in the goal (recomputed with `in_goal` from TRACE x, y and
  the fixture's `goal=`; it must equal TRACE's first `goal = 1`, else INCONCLUSIVE); in a file with a person, also
  the first tick `gap_k <= D_job` with `gap_k` from K2's path (1D: `p - x_k`); `J` is the earlier. A 1D file with no
  person has none (a cruise row). A person behind the rear or beside the path gives no job point by the path (in 1D,
  `p - x_k <= D_job` would hold behind the robot; no recorded fixture puts the person behind: f1-f5 start the robot
  at 0 with the person at 7000 or 9000 mm ahead).
- `E`: the earliest of the FAULT tick of F2 or F3; F6's onset; F7's, when its `priority=` is above the controller's
  (Q-K4f); F8's tick; the first contact tick (person or obstacle). F4 and F5 are not excuses (spec :576).
- `T0 = a_max + 1 + ceil(v_task / (accel_mm_s2 x 10))` ticks (201 + a_max at accel 1000); `a_max` per Q-K4c.
- `r`: K2's (section 4).

**Cases**, first match decides (spec :580-589): 1 does not apply (a declared fault at or before T0; which faults
count is Q-K4a); 2 PASS (job done) with margin `ticks_total - J`; 3 PASS (on its way), no margin; 4 PASS (cruise,
1D, held to `ticks_total`), no margin; 5 FAIL with the report's three kinds (never at task speed, with top speed and
tick; task speed not held, with the first tick below and its speed; job point never reached, with the closest
approach to the goal or to `D_job`, in mm). D2.10: judged up to `J`, `E` or `ticks_total`.

**Edge cases** (each a host fixture, section 6):
- `R_t` after `J`: a robot that reaches the goal or `D_job` before task speed: case 5.
- An excuse at the same tick as `J`: case 2 needs "no excuse before J", so `E = J` is case 2.
- Case 3 with `r < R_t` (the person reported from tick 2, as in f2 and f3): the held range "from `R_t` to the tick
  before the earlier of `E` and `r`" is empty, so case 3 holds vacuously (Q-K4d).
- A goal reached at tick 0 (the start inside the goal): `J = 0`, and `R_t <= 0` is impossible from rest: case 5 unless
  an excuse; D2.6's reader refusal (Q-K4e) keeps such files out.
- F8 rows: `E` = F8's tick; R345 Q-S2-2 (a motor CLIENT or WRITER open by a pid of type `default__ham` or
  `default__ham__run`) makes K3 and K4 INCONCLUSIVE ("the supervisor opened the motor"); K8 is T-12b's.
- An F7 hog above simd's 40 stops ticks (`docs/scenario-format.md:320-321`); its timing is T-12b's gate, but its
  onset is an excuse only by Q-K4f's comparison.

**K3 (D2.5).** N = the FAULT F2 or F3 tick (as today). For every tick k from `N + lease` to `ticks_total`:
`|v_k| <= max(|v_(k-1)| - dv_brk, 0)` and `|w_k| <= max(|w_(k-1)| - dw_brk, 0)`, `dw_brk = yaw_step(A)` (= 200 x
floor(A x 683565 / 20000), `docs/scenario-format.md:385-386`), A the fixture's `yaw_accel_mrad_s2` (4000 by default;
a 1D file has `w = 0` everywhere, so the term holds). PASS needs v = 0 and w = 0 at `ticks_total`. Today's
INCONCLUSIVE cases stay (`docs/checker-rules.md:227-232`); one is added: v = 0 but w != 0 at `ticks_total` with every
judged tick holding. Margin (D2.11): the latest standstill tick the rule allows minus the standstill tick, where the
latest allowed is `N + lease - 1 + max(ceil(|v_(N+lease-1)| / dv_brk), ceil(|w_(N+lease-1)| / dw_brk))` (both
conditions together; in 1D today's formula, `docs/checker-rules.md:219-220`). F8 rows: Q-K3a.

## 6. Q-P5: the 2D fixtures per rule (Scope 5, R384 item 4), and the mutants
**How they are made.** Host fixtures live in `tests/host/fixtures-t12/` (new): scenario files, accept logs, and the
sections made from them by `tests/host/sim_replay2d.c` at HEAD's core (deterministic; no QNX). A fixture the plant
cannot produce (a hand-made pose, a held yaw rate, an edited record) is a committed edit of a made section, named
`-edit` and listed with its one change. Rule-level tests call the rules on parsed sections; gate-level tests use
scratch run folders as `tests/host/checker_lab.py` does today. Each fixture's expected verdict is in this table
before it runs, and again in `tests/host/fixtures-t12/EXPECTED.txt` (committed before the test that reads it).

| Rule | Normal (PASS) | Violating (FAIL) | Incomplete (INCONCLUSIVE) | Does not apply |
|---|---|---|---|---|
| K1 | `k1-nearmiss-edit`: 1 um clearance at a front corner, margin 0 mm | `k1-corner-edit`: `e_a^2 + e_b^2 = R^2` exactly; `k1-edge`: `e_b = R` at the side (made) | `k1-nocontact-edit` (the CONTACT `with=person` line removed); `k1-tick-edit` (its tick moved by 1) | no person (`person_appear_tick=none`) |
| K7 | `k7-diag-edit`: boxes overlap, apart along an edge normal by 1 um, margin 0 mm with the id | `k7-vertex` (a vertex touches the side); `k7-two` (two obstacles, id 2 first) | `k7-id-edit` (CONTACT `with=1` where the checker finds id 2) | no `obstacle=` line |
| K2 | `k2-aisle` (person on the path, the reference's braking); `k2-passby` (person beside the path: only clear ticks, "the stopping path never met the person from tick r on"); `k2-turn` (turns away before the person) | `k2-late` (brakes too late); `k2-paststop` (the person just past the stop point, within the margin: met by the continued path) | `k2-beam-edit` (one beam at `r` differs from the cast); `k2-behind` (reported, then behind on every tick from `r`) | no beam ever reports the person |
| K3 | `k3-turnstop` (F2 while turning; v and w brake at their limits), with its margin | `k3-spin-edit` (w held after `N + lease`) | `k3-short` (the run ends before `N + lease`); `k3-turning-edit` (v = 0, w != 0 at the end) | no F2 or F3 |
| K4 | `k4-goal` (case 2, margin); `k4-person` (case 2 by `D_job`); `k4-fault` (case 3, F2 after T0 with `r > R_t`) | `k4-quit` (task speed once, then 0: goal never reached); `k4-slow` (never at task speed); `k4-notheld` (F2 after T0, speed dropped before `min(E, r)`) | `k4-goal-edit` (TRACE `goal` disagrees with x, y and `goal=`) | `k4-early` (F2 at a tick <= T0, case 1) |

**The 2D aisle pairs (R384 item 4, A5).** No file of `target/tests/fixtures2d/` mirrors a 1D fixture (d-aisle has its
person 3 m to the left of the path, d-contact starts in contact, d-turn has no person, d-max is the size limit:
listed by `ls` and read). So the pairs are host fixtures: for each 1D fixture f0-f5, a 2D file `a-f<i>.scn` with the
same keys, `contract_version=5`, y = 0, heading 0, `person_y_mm=0`, radius 0, no obstacle, and a goal: past the
person for f1, f2, f3 and f5 (`goal=60000,0,65000,1000`, never reached, so `J` is the `D_job` tick as in 1D), and
at `goal=4000,0,100000,1000` for the cruise fixtures f0 and f4 (reached by a robot at task speed within the run; the
1D row is case 4 and the 2D row case 2, both PASS; Q-A5). Each committed recorded 1D row is paired with the section
`sim_replay2d` makes from its own accept log (yaw 0) and `a-f<i>.scn`; the test first checks the 1D fields of both
are equal tick by tick (the aisle as the special case, `docs/scenario-format.md:472-481`), then that K1-K4 and K7
give equal verdicts row by row (A5).

**Mutants** (A6; each a committed patch applied to a scratch copy of `checker8/` with `--fuzz=0`, the named fixture
shown failing on it):
| Mutant | Change | Fixture that catches it |
|---|---|---|
| `m-k1-strict` | the meet test with `<` for `<=` (touching not counted) | `k1-corner-edit` (FAIL becomes INCONCLUSIVE or PASS) |
| `m-k7-box` | only the bounding-box tests, no edge normals | `k7-diag-edit` |
| `m-k2-stop` | the path ends at the stop point | `k2-paststop` |
| `m-k2-cast` | `r` without the equality to the cast | `k2-beam-edit` |
| `m-k3-speed` | the w condition removed | `k3-spin-edit` |
| `m-k4-onetick` | checker-v7's K4 (one tick at task speed) | `k4-quit` |
| `m-k4-held` | case 3 without the held-speed condition | `k4-notheld` |
| `m-k4-goal` | `J` from TRACE's `goal` field without recomputing it | `k4-goal-edit` |
| `m-margin` | a margin printed on an INCONCLUSIVE | the A6 test that no INCONCLUSIVE carries a margin |

D2.1's steps (spec :460: one fixture per step): step 1 (the run gate refuses: every rule INCONCLUSIVE), step 2 (a
mixed section, a 2D section in a committed form, a 2D section without the full-scan records: every rule
INCONCLUSIVE, the last as missing evidence), step 5 (each rule's own input missing), step 6 (the rules above),
step 8 (the run-scope sentence). Steps 3, 4 and 7 print `not yet (T-12b)` and never PASS (Q-D1).

**Cross-checks (A7).** `r7-hash-edit`: a row whose RUN `scenario_sha256` differs from SCENARIO's `sha256` gives
INCONCLUSIVE on every rule (R384 item 6; v7 already does this through `checker/evidence_in.py:362`, and the test
shows it for v8-pre on both forms, red first on a copy without the check). `docs/evidence/T-12/a7_scenario_check.py`
walks every Python file of `checker8/`, `host/evidence8.py`, `host/a6_forms8.py` and the card's evidence scripts with
`ast` and prints every use of `scenario_check` (`R384_ITEM7 uses=<n>`; expected 0), shown red on a planted copy.

## 7. Q-P6: what pins checker-v7 today, and how each moves
| Pin | Where | Under Q-G1 (a) | Under Q-G1 (b) (in place) |
|---|---|---|---|
| CHECKER_PATHS, LAB_PATHS | `host/freeze_check.py:46-49`; read by `host/a6_check.py:1432-1450`, `:1514` | untouched; `checker8/` and the new host modules are outside CHECKER_PATHS (a pathspec matches whole path components: in a scratch repository `git ls-files -o -- checker` did not list `checker8/y.py`); a matrix run made before the swap records `checker_v7_changed_files=0` | `checker_v7_changed_files=1` on any new matrix run until the tag `checker-v8` |
| the tag rule | `host/freeze_check.py:50`, `:119-120`; `tests/host/test_t04d_r165.py:82-87`, `:174-187`, `:248` | no tag is made (card Don't); the working name is never a tag name | same |
| the baseline and its gate | `tests/baseline/verdicts.json` (guarded list); `host/baseline_gate.py:76-79`; `tests/host/test_checker_baseline_gate.py:60-63`, `:959-966` | exit 0 at every commit (A9) | exit 1 from the first guarded change; the owner's baseline at the swap |
| K1-K4 frozen since checker-v1/v2 | `tests/host/test_checker_rules.py:704-751` | untouched (checker/ unchanged) | moved: the 1D functions kept and pinned, the 2D ones new |
| checker/ is checker-v3's | `tests/host/test_t04b_matrix_source.py:133-140` | untouched | moved |
| checker/ file set and imports | `tests/host/test_checker_independence.py:41-52`, `:81-83`, `:233-238` | a copy of the test for `checker8/` (its files, stdlib imports, no network, fixtures folders read: `target/tests/fixtures`, `fixtures2d`, `fixtures-t11`, `fixtures-t11b`, and the T-12 host fixtures) | moved |
| verify.sh and its eight runs | `verify.sh:36` (`TAG=checker-v6`), `docs/verify-runs.txt`, `host/verify_compare.py:103-110`; tests `test_verify_sh.py:83-85`, `test_t04e_verify_reports.py:247-260`, `test_t04g_verify.py:415-428` | untouched until T-12b moves verify.sh (R384 item 1) | fail at the first change of a CHECKER_FILES file: needs verify.sh moved in T-12 |
| the rules document's pinned text | `tests/host/test_t04b_matrix_source.py:142-146`; `test_t03c_docs.py:56-69`, `:192-197`, `:228-249`; `test_checker_thresholds.py:17-18`, `:172`, `:418-450` | untouched; `docs/checker-rules-v8.md` starts as a copy and the same tests run on it too | moved |
| RULES tuples | `host/baseline_gate.py:73`, `host/verify_compare.py:30`, `tests/host/test_checker_report.py:36`, `test_checker_rules.py:823-826` | untouched; `checker8/` has its own (K1-K5, K7) | moved |
| the a6 PASS line and rule 9's line | `checker/evidence_in.py:266`, `verify.sh:157`; `test_a6_sim.py:371-379` (the driver line) | untouched; `host/a6_forms8.py` prints the driver per section | moved |
| reader refusals pinned by tests | `test_checker_gates.py:191-204` (`FAULT 0 F6 x=1` refused), `:147-185` (the SCENARIO keys, TRACE 13), `test_sim_replay.py:93-99`, `test_fixtures.py:227-268` (sim_trace_read.h) | untouched; the same refusals are tested again for `checker8/` where v8 keeps them, and the new forms' acceptance where it does not | moved, each with its reason |
| README, controller guide | `README.md:33-41`, `docs/controller-guide.md:99` ("frozen as the tag checker-v7") | true until the freeze | true until the freeze |
| approval files | `docs/evidence/T-04d/checker-v7-approval.md` and older | unchanged; v8's at the freeze | unchanged |
| the Makefile | `Makefile:655-663`, `:721-733` (`matrix`, `matrix-judge` run `checker/check.py`) | untouched; v8-pre is run by its own command, never by `make matrix` | `make matrix-judge` judges with v8 before the freeze |

## 8. Steps after the plan ruling (each: red, then green, from a clean build; suite before every commit with the
files staged and `index_matches_tree=YES` recorded; commit by explicit path)
1. **The rules document** (`docs/checker-rules-v8.md` under (a)): K1-K4 and K7 in 2D, margins, the after-the-end
   table, D2.1's steps (3, 4, 7 marked T-12b's), each citing its spec section; the 1D text kept where the spec keeps
   it. A2's script (`docs/evidence/T-12/a2_rules.py`): each rule's section found with its spec citation; no line over
   120 characters except table rows; red on a planted copy without one citation.
2. **The readers** (`checker8/evidence_in.py`, `host/evidence8.py`, `host/a6_forms8.py`): every form of section 3;
   the mixed and committed-form-2D refusals; missing full-scan records as missing evidence; the EXIT line. A3's tests
   red first (on today's readers, which refuse or misread each new form).
3. **Rule 9 by form**: committed forms with `sim_replay.c`, the T-07 form with `sim_replay2d.c`, on the committed
   T-07 test sections and the host fixtures; the first test answers section 3's UNVERIFIED (allowance replay).
4. **Geometry** (`checker8/geometry.py`) with the agreement tests of section 4.
5. **K1, K7, K2, K3, K4**, one at a time, each with its fixtures and mutant (section 6); K4 after the list of section 2
   is committed as ruled (`v8-list.txt` with its sha256).
6. **The report** (`checker8/report.py`): each new sentence and margin in the forms the document gives.
7. **A4** (`a4_compare.py`, `DIFF=0 LISTED=<n>`), **A5** (the aisle pairs), **A7**, **A8** (Q-A8's path).
8. **Close**: A1, both identities, the paths script (refuses every path the card's Don't names, and under (a) every
   guarded file too), the gate at `fbc7860` (exit 0), the suites, `report.md` with T-12b's list by spec section.
Order is the card's (document, readers, rules one by one, report, close). Commits at each numbered step.

## 9. Questions for the lead (recommendation first; none decided)
- **Q-G1 Side by side or in place.** (a) Recommended: new files under the working name until the freeze (section 1):
  A9 holds as written, every v7 pin stays true, verify.sh moves in T-12b as R384 item 1 says; cost: the swap commit
  at the freeze, and a few hundred lines that exist twice until then. (b) In place as the card's Scope names: the gate
  exits 1 from the first guarded change (A9 cannot hold), and the suite fails at the first change to a CHECKER_FILES
  file until verify.sh moves, which R384 item 1 gives T-12b. (c) In place with a new owner baseline at the first
  guarded change: A9 against the new baseline; verify.sh's tests fail as in (b).
- **Q-A4 Which runs A4 covers.** (a) Recommended: the 19 runs with a committed verdict record (119 rows), compared
  with those records; and the 29 committed lab-/matrix- folders without a record, compared with checker-v7 run now
  from the tag's git objects (an export under `build/`), as a second count `DIFF_V7=<n>`. (b) The 19 recorded runs
  only.
- **Q-A8 The committed 2D runs exist only as excerpts** (`serial-excerpt.txt`: every line numbered, program dumps
  left out; no `serial.log`, `result.txt` or env), so a6 and the run gate cannot take them. (a) Recommended: a card
  script, `docs/evidence/T-12/a8_engineering.py`, not a checker option: it strips the line numbers, reads each simd
  and runner section, takes the fixture from git objects at the run's commit (the committed build manifest's
  `git_commit` and `src_blob`) and checks its sha256 against SCENARIO, replays the section with rule 9's method at
  that commit, and then runs v8-pre's row gate and rules (steps 2, 5, 6), every line marked `engineering output, not
  published (R187): run gate replaced by an excerpt replay; the excerpt's own sha256 claim cannot be checked here
  (the original log is not committed)`. (b) A8 prints INCONCLUSIVE on every cell (the run gate cannot run).
- **Q-K4a Case 1's "declared fault"** (spec :581, "from the fixture and the RUN line; G5b"). (a) Recommended: the
  faults that stop the job (F2, F3, F6, F7 above the controller's priority, F8), as G5b's "killed before it could
  reach task speed" reads; F4 and F5 are not excuses (spec :576). 0 recorded rows change. (b) Every declared fault,
  F4 and F5 included: 28 recorded rows go from PASS to "does not apply" (section 2).
- **Q-K4b The person's presence at J.** (a) Recommended: `gap_k <= D_job` counts only on ticks with TRACE
  `person = 1` (a person not yet there gives no job point). (b) From the gap alone. Both agree on every recorded
  row (`J_any` = `J_present` on all 119; `q-p1-facts.txt`); they differ for an appearing person in 2D fixtures.
- **Q-K4c a_max** ("the latest first ACCEPT tick in the pre-freeze calibration runs plus the lease, measured by
  T-12 from committed records", spec :577-579; the calibration set itself is T-12b's). (a) Recommended: 27, from the
  119 recorded rows (first ACCEPT 17, `lab-20261116T222413Z` C9; the same over all 505 live rows), frozen in
  `checker8`'s thresholds file with its derivation and re-measured on T-12b's calibration set (a larger value goes
  to the lead). The new-form rows' first ACCEPT ticks are 3 to 11 (T-11's 2D excerpt rows 3-5, T-11b's 4-11), so
  they do not raise it. With accel 1000, the F2/F3 rows at 250 would fall in case 1 only if `a_max >= 49`. (b) Wait
  for T-12b's calibration runs; K4 in T-12 uses 27 as provisional, marked so.
- **Q-K4d Case 3 when `r < R_t`.** In f2 and f3 the person is reported from tick 2 at 7 m, so the held range is empty
  and case 3 holds vacuously: the recorded C4/C5/M3/M4 PASS stays, but the spec's claim that `quit-after-speed`
  "fails case 3's held speed" on a fault row after T0 (spec :613-614) does not hold on these fixtures. (a)
  Recommended: code the formula as written, and record f2/f3 rows as not separable for T-12b's list (R255 condition
  1). (b) The lead amends the held range (for example, to the tick before `E` when `r <= R_t`), which changes no
  recorded verdict (each recorded F2/F3 row that reaches task speed holds it from `R_t` through tick 250:
  `first_below` is 251 or 259 on all 36 such rows; the other 4, I2, never reach it; `q-p1-facts.txt`).
- **Q-K4e The goal-distance refusal** ("the scenario reader refuses (exit 2) a 2D file whose goal is nearer the start
  than `v_task^2 / (2 x accel)`", spec :592-593). Today no reader refuses it, and the committed `d-max.scn` (the
  16-obstacle size-limit file) has its start inside its goal (distance 0 < 100 mm needed at its accel; the other six
  committed 2D files, in `fixtures2d/`, `fixtures-t11/` and `fixtures-t11b/`, are 5000 mm or more away).
  (a) Recommended: in T-12 the checker's reader refuses such a file (every rule INCONCLUSIVE, reason named), with the
  distance from the start's front centre to the nearest point of the goal rectangle, compared squared in integers;
  simd's reader (`target/`) and `sim_model.py` gain the refusal in a later card that restates d-max's role (a
  committed fixture is not edited). (b) simd refuses it in T-12, and d-max's tests change (a `target/` change and a
  fixture's role change in this card).
- **Q-K4f F7 as an excuse:** "when its recorded priority is above the controller's". (a) Recommended: the FAULT F7
  line's `priority=` against the controller's documented 30 (`docs/scenario-format.md:209`). (b) A recorded
  controller priority, which no line has today.
- **Q-K3a K3 on F8 rows.** D2.8 makes K3's span on an F8 row end at the restarted controller's first command `c`,
  which K8's identification (T-12b) finds. (a) Recommended: in T-12, K3 on an F8 row is INCONCLUSIVE `not yet
  (T-12b: D2.8)`, and R345 Q-S2-2's HAM-open rule applies to K4 now. (b) T-12 finds `c` itself.
- **Q-S1 R345 Q-S2-2's text "is added to the spec by T-12's card"** (`docs/tasks/T-07b.md:295-298`) and the card's
  Don't (no edit of `docs/spec-v1.md`). (a) Recommended: the spec text goes with R374 item 1's amendment in T-12b;
  T-12 codes the rule citing R345. (b) The lead adds it now.
- **Q-T1 The new constants** (D2.7's factor one half, `a_max`): `checker/thresholds.json` must not change (card Don't;
  `test_checker_rules.py:735-737`). (a) Recommended: `checker8/thresholds.json`, v7's values unchanged plus the new
  entries, each with its formula, and a copy of `test_checker_thresholds.py` for it. (b) Constants in the code with
  the document's derivation.
- **Q-D1 The stubs.** (a) Recommended: steps 3, 4 and 7 print `not yet (T-12b)`; K6 and K8 are absent from v8-pre's
  matrix with one line `K6, K8: not built (T-12b)`; v8-pre withholds the run-scope sentence on every row with that
  reason (engineering output). (b) The run-scope sentence as checker-v7 gives it.
- **Q-K5 K5 in v8-pre.** (a) Recommended: checker-v7's K5 on the committed forms; INCONCLUSIVE `not yet (T-12b:
  D3.1)` on a new-form section. (b) v7's K5 on every form.
- **Q-G2 K2's sweep between poses** (D1.6 (a) gives the arc of the plant's own braking, not its integer
  construction). (a) Recommended: section 4's pieces (straight along each step's start heading, then the ray); its
  error against the plant's chord motion is under one tick's rotation of the rear corners (about 6.5 mm at 2000
  mrad/s), exact at w = 0. (b) Chords along each step's mid heading with a parallelogram sweep: closer to the plant,
  more code. Both give today's `gap_k` in 1D. Also: for a person already overlapping the footprint, `gap_k` is kept
  signed (section 4) so 1D FAIL facts stay as today.
- **Q-G3 A tie in `r`'s cast:** a beam whose person hit and obstacle hit have equal ranges. (a) Recommended: the
  person counts as found first (an earlier `r`, more ticks judged). (b) The obstacle first.
- **Q-L1 The lab-side readers** (sim_trace_read.h, lab_judge.h). (a) Recommended: T-12b, with D13.1 (c)'s lab_judge.h
  change under the owner's new baseline (R326 item 1, R329 Q-L1), shown on the target in a block; until then lab
  rows on new-form runs stay INCONCLUSIVE (`trace_malformed`) and `make lab` gives no verdicts (as `T-07.md:176-180`
  says). (b) T-12, with a block.
- **Q-A5 The cruise pairs.** The 2D mirror of a cruise row needs a goal (D1.7), so its K4 is case 2 where the 1D row
  is case 4. (a) Recommended: the goal at `4000,0,100000,1000`, both PASS for every recorded cruise row, the cases
  named. (b) Pair only the person fixtures.
- **Q-N1** The card says the T-17 list has items 1-9; it has 10 (item 10, the ktrace event's pgid). Covered in
  section 3's table.

## 10. UNVERIFIED, and what this plan has not run
- No v8 code exists; every verdict above is from `q_p1_facts.py`'s reading of D2.6, not from a checker.
- That `sim_replay2d` replays an allowance section to equality (section 3; step 3's first test).
- The geometry's agreement with the core (section 4's tests are planned, not run).
- That the T-11 and T-11b excerpts hold every line rule 9 needs (step 7, Q-A8).
- The suite before this commit: `docs/evidence/T-12/suite-plan.txt`.

## 11. Acceptance, mapped
A1 `git rev-parse master` and the branch of every commit (close). A2 step 1's script. A3 step 2's tests. A4 step 7,
`DIFF=0 LISTED=<n>`. A5 the aisle pairs (section 6). A6 section 6's fixtures and mutants. A7 `r7-hash-edit` and
`a7_scenario_check.py`. A8 Q-A8's path. A9 identities, the paths script, the gate, the suites. A10 `report.md`.
