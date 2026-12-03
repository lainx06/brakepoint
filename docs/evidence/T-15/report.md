## T-15 report

Card T-15 (`docs/tasks/T-15.md`: R351; R353 the id, formerly P2D-1; R354 the plan ruling). Builder: Opus 5.5 / xhigh,
one session from NEXT 83 to NEXT 85 (compactions below). Branch `plant-2d`; not pushed. Host only: no image build, no
QEMU, no SDP, no network. Every result is about the Python model and the committed records it replays; nothing here
is a timing result or says anything about a real robot.

| Step | Exit code | Result |
|---|---|---|
| Plan (NEXT 83, 84) | run 1: 2 (the id P2D-1, R353); run 2: 0 | `cd4a60b`; approved with R354 |
| (1) The doc section (NEXT 85) | suite 0 (`suite-s1.txt`) | `ea3730e`: the ruled section; A2 red, then SAME |
| (2) Tests, then the model | suite 0 (`suite-s2.txt`) | `845aa8a`: 22 tests red, the 2D model, green |
| (3) Identity and A7 | suite 0 (`suite-s3.txt`) | `cea8d74`: IDENTITY=PASS; seeds 8/8, mutants 6/6; A7=PASS |
| (4) Close | suite: `close/suite-close.txt` | this commit: A8's path check, the baseline gate, this report |

Acceptance:
- A1 PASS: `python3 -I -B docs/evidence/T-15/paths_check.py` -> `A1: current branch plant-2d; master
  2ac2596612b6e98448ea8f9ab1818f3e82420b40; base 2ac2596612b6e98448ea8f9ab1818f3e82420b40`, no A1 refusal, and every
  commit from 2ac2596 to HEAD listed: the builder's `cd4a60b`, `ea3730e`, `845aa8a`, `cea8d74`; the owner's `f719e42`,
  `8be5c84`, `89cc0ea` listed apart (R353 item 3) (`close/paths-check.txt`). Its seeds include master moved and another
  branch, each refused (`close/paths-seeds.txt`).
- A2 PASS: `python3 -I -B docs/evidence/T-15/section_check.py --rev ea3730e` -> `A2 prefix=OK (the first 247 lines
  are the old file's)`, `A2 blank=OK`, `A2 heading=OK`, `A2 words=SAME (2598 words)`, `A2 lengths=OK (longest 120
  characters)`, `A2=SAME` (`step2/a2-commit.txt`). The ruled text is the draft between the markers of plan.md at
  `cd4a60b` with R354 edit (a) (`a2_ruled.py`); the three long lines rewrapped by `section_make.py` (`a2/a2-make.txt`).
  Red first: on the old file `A2=DIFF failed=blank` (`a2/a2-red-today.txt`), and on planted copies (one word, edit (a)
  undone, a line above the section, a joined 161-character line, the empty line removed, an old heading, a line after
  the section) each with the expected failed check, and the candidate itself SAME, `PLANTED=PASS cases=9`
  (`a2/a2-planted.txt`). The diff from the
  card's commit holds only the section (the check's `prefix` and `blank`; and A8's append-only rule on every T-15
  commit).
- A3 PASS: `python3 -I -B docs/evidence/T-15/model_tests.py red` on the model as at `ea3730e` -> `RED=PASS tests=22
  fail_with_own_tag=22 unexpected=0` (`step2/red.txt`), then `... green` on the 2D model -> `GREEN=PASS tests=22
  ok=22` (`step2/green.txt`), the same test file (`e795d5f8…`), each child with a new empty pycache prefix. A3's tests:
  E1 (sin 0, cos 0), E2 (the step at heading 0 is v/100 for every multiple of 100 in ±2000000), E3 (200 seeded 1D
  cases keep y, heading, w and cmd_w 0), E3b (the full scan leaves 1D rows unchanged), E4 (beam 16 equals today's range
  for a point person at y = 0, boundary and 2000 seeded offsets), E5 (the footprint equals today's contact rule at four
  widths), E6 (D1.1's half step on 40 seeded 2D cases).
- A4 PASS: T1 (exact at 0 and each quarter turn), T2 (24 octant-boundary angles within 5 Q30 units, R354 item 7) and
  T3 (100000 angles from `random.Random(351)` within 5), green in `step2/green.txt`; measured, information: T2 2.006
  and T3 2.433 Q30 units (`step2/green.txt`'s information lines, equal to plan.md's `plan_arith.txt`).
- A5 PASS: C1-C9 green in `step2/green.txt`: C1 a full turn (w set on the state, R354 item 5: 512 ticks from 0, 12345
  and 2^31+5 return exactly; and W(2000) through commands against the closed sum); C2 y = 50000 mm and C3 a quarter-turn
  heading, each equal to the 1D run along its axis (50 seeded cases each); C4 a polygon contact at tick 394 with id 2
  and the run ending 1 um short with none, a shelf touching the side and one 1 mm beside, a person's contact after the
  latch; C5 scans (circle, wall, beside, behind, inside the footprint, latency 3, F6); C6 YAW refused in a 1D-form run
  and the order EXPIRED, VELOCITY, YAW, SEQ, ±2000 accepted and 2001 refused in a 2D-form run; C7 the goal's first tick
  19 (edges included), 0 when starting inside, none when never reached; C8 W and dw values, the ramp, the reversal
  stopping at 0, the lease's expiry and contact; C9 the drift, computed, not asserted (information: 163.2 um).
- A6 PASS: `python3 -I -B docs/evidence/T-15/identity.py` -> `IDENTITY=PASS folders=142 sections=1293 same=1194
  excluded=99` (`step3/identity.txt`; s = m − e; the exclusions are the ruled list, `exclusions.txt`, copied by
  `exclusions_make.py` from listing.txt at `cd4a60b`, each excluded section of its expected kind). `--mutants` ->
  brake, lease, range, heading and yaw each `IDENTITY=FAIL` with NOT-SAME sections; width `IDENTITY=PASS ... same=1194
  excluded=99`; `MUTANTS=PASS mutants=6` (`step3/identity-mutants.txt`). `--seeds` -> `SEEDS=PASS seeds=8`
  (`step3/identity-seeds.txt`).
- A7 PASS: `python3 -I -B docs/evidence/T-15/float_check.py` -> `A7=PASS findings=0 allowed=10`
  (`step3/float-check.txt`): no float literal outside random_case and random_log_writes, no `/` or `/=`, no `float(`,
  no math import, no `.random()` outside the two bodies, no call of either, the two bodies byte for byte as at 2ac2596
  (R354 item 2). Red on planted copies: `PLANTED=PASS copies=12` (`step3/float-planted.txt`).
  `tests/host/test_t15_float_check.py` keeps both in the suite.
- A8 PASS: `python3 -I -B docs/evidence/T-15/paths_check.py` -> `paths_check=PASS (4 builder commits, 67 paths; 3
  owner commits and 0 other commits listed apart; base 2ac2596)` (`close/paths-check.txt`): no builder path under the
  card's Don't list (target/, sim_replay.c, the CHECKER_PATHS files read from host/freeze_check.py at 2ac2596,
  freeze_check.py, tests/baseline/, committed runs, other cards' evidence, the five docs, CLAUDE.md, .claude/), and
  docs/scenario-format.md only appended to. Its seeds: each of 19 planted Don't paths, a changed line of the scenario
  format, another commit in T-15's evidence, master moved and another branch refused; the control passes; `--staged`
  as wanted; `seeds=PASS` (`close/paths-seeds.txt`, a scratch repository under build/t15/paths-seeds). This commit's
  staged paths: `paths_check_staged=PASS` (`close/paths-staged.txt`). The baseline gate at `fbc7860` by WORKFLOW's
  command -> `baseline gate: HEAD cea8d74f32e37dd1e6381a54b7d7b08c9cfddb60, run in a snapshot`, `baseline gate: PASS
  (every row equal, every guarded file unchanged before and after the checker ran)`, `exit=0`
  (`close/baseline-gate.txt`).
  `make host-test` and `make hero-test` exit 0 before each commit (`suite-plan.txt`, `suite-s1.txt`, `suite-s2.txt`,
  `suite-s3.txt`, `close/suite-close.txt`; R305: 0 kernel fault lines in each; R311: 0 QNX_ names).
- A9 PASS: this report, per WORKFLOW's template.

Tests: before this commit `make host-test` and `make hero-test`, counts as printed in `close/suite-close.txt`. Before
step (3)'s commit (`suite-s3.txt`): host-test PASS (1694 tests, 0 skipped) and the tools suites P-01 74, P-01b 35,
P-01c 31, S-02 39, SP-01 62, T-01f 3, T-04b 42, T-04d 7, T-04f 4 (each 0 skipped), result lines ending FAIL or ERROR
0; hero-test PASS (56 tests, 0 skipped). Steps (1) and (2): host 1670 and 1692 (`suite-s1.txt`, `suite-s2.txt`); the
22 tests of `test_sim_model_2d.py` came in at (2), the 2 of `test_t15_float_check.py` at (3).

Tool versions and exact command lines: Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2; Python 3.12.3
(`/usr/bin/python3`); git 2.43.0; GNU Make 4.3; hero-test's nodejs v18.19.1 (its record). No QNX SDP, QEMU or qcc was
used. Each record's first line is its exact command.

Hashes: the model `tests/host/sim_model.py` `ad19f7e2a418b558e53d7ae94ae45b9f88ba97b1a35b379851b52356469fff6a` (old:
`79d379d8e8f4a564fa10e70c639cba58b152ffc5ac516821019ec316f69f824b`); the tests `tests/host/test_sim_model_2d.py`
`e795d5f8998bef25bb6c9c48551ae2271dffb48cd7f1f636fefe3fca409de47a`; `docs/scenario-format.md`
`e2d3ed5f82769e8653937a27d04740ff80981057383ee82b5baa37e38c8c7c7c`; `exclusions.txt`
`daa28674c0b5217d4d68f3ddb7fa6c6bb628729985887d9fd7b16c4eb8b1b529`; the ruled listing `listing.txt`
`c75d68bf2c19acd14da632e6df96101e12624319e991718f1794d7558b7093c2`. Every commit's files are in its hash
list (`plan-files.sha256`, `s1-files.sha256`, `s2-files.sha256`, `s3-files.sha256`, `close/close-files.sha256`),
checked by the suite after each run.

Commit: this commit (not pushed); before it `cea8d74`, `845aa8a`, `ea3730e`, `cd4a60b`, all on `plant-2d`.

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout; no escalation. Compactions (counted by
`python3 -I -B docs/evidence/T-07b/close/compactions.py`, `close/compactions.txt`, which lists every session of
2026-12-01 to 2026-12-03; this card's are the three of transcript `0fa00cca…`, whose first, 21:36:36.831Z, is the
record `883be421…` also holds, to the millisecond, the session carried over): 3 in this card, all automatic:
2026-12-03T21:36:36Z at NEXT 83 step 3 (reported with the plan); 2026-12-03T22:35:18Z at NEXT 85 step 2 (1), while
suite s1 ran, before step (1)'s commit; 2026-12-03T23:07:55Z at NEXT 85 step 2 (3), while suite s3 ran, before step
(3)'s commit. After each, the NEXT, the rulings and the resume note were read again (R339).

Assumptions every verdict depends on:
- The ruled section (R354 item 8) is the rule; the model is checked against it, and the identity against the committed
  records, not against a real robot or the C core (T-16).
- The committed records at 2ac2596 are what their runs printed; the identity reads git's objects only.
- A4's reference is Python's `math.sin`/`math.cos` in double precision; the bound is 5 Q30 units (R354 item 7).
- Exactness and identity hold for the inputs tried: 200 + 30 + 50 + 50 seeded 1D cases in the tests, 6000 + 5990 in
  model_same.py, the 1293 committed sections; none known to fail in what has been tested.

UNVERIFIED (not run or not checked):
- The 2D rules against the C core (T-16) and simd's 2D form (T-17): not in this card.
- The model's 2D behaviour beyond the tested cases: the overflow bounds are the section's arithmetic (plan.md Q-P5),
  checked by Python's unbounded integers only where the tests reach, not for every input the plant can meet.
- Whether GUARD's command range fits SIM_MOTOR_WMAX (R253's condition; the GUARD adapter card's).

Deviations from the card and open questions:
1. Plan 6.1 E5 named widths 0, 1, 500000 and 2000000 um; E5 runs half widths 0, 1, 250000 and 1000000 um (widths 0, 2,
   500000, 2000000): the model takes H in whole um, so width 1 (H = 0.5) is not expressible (`step2/notes.txt` item 1).
2. Added tests and checks (stricter): E3b, R1-R3 and three more C4 cases; `model_same.py` (old and new models equal on
   1D cases, with a lease mutant seen); identity's eighth seed `reader` and per-file section counts; float_check's
   whole R354 item 2 rule (complex literals, `.random()` and the two functions' calls, the bodies byte for byte).
3. A7 on today's file as at 2ac2596 is PASS, not red as plan.md 6.1 (written before the ruling) said: option (a) allows
   its six literals in random_case (`step3/float-check-2ac2596.txt`); the red runs are the planted copies.
4. The model computes only beam 16 for a 1D scenario (E3b shows the other beams change no 1D row); 1D cases take about
   2.3 times as long as before (`step2/same.txt`: 3.7 s against 8.5 s); suite host time 12 min 38 s at s2 against
   12 min 41 s at s1.
5. Open: R354 item 2's "a call of either function" read as random_case and random_log_writes (float_check refuses a
   call of either anywhere in the model, and `.random()` outside their bodies).
6. Open: an excluded section's "expected kind of first difference" (R354 item 3, plan.md 3.3) is read as: the expected
   TRACE field is among the fields that differ in the first differing line. Plan.md 3.2 names one field per mutant
   (m1 and m10 state, m8 `rep_valid`, m9 v), but a tick's consequences differ on the same line: in 29 of the 56 DIFF
   sections other fields differ there too (m1's S1: recorded `... 1000000 1000 OK`, model `... 980000 0 EXPIRED`, the
   brake starting on the tick the lease runs out). The counts by mutant are in `step3/notes.txt` item 3.

Mistakes this round:
- Plan suite run 1 failed on the card id P2D-1 (locks/card's pattern); ruled R353, rerun PASS.
- Two records named their command without the shell's `timeout` and redirections (`step2/same*.txt`): rerun with the
  exact command on the first line; `step2/notes.txt` states the shell form of the others.
- The baseline gate's record first named WORKFLOW's command without the `env -i ... bash --norc -c` it ran in: rerun
  with the exact line first (`close/baseline-gate.txt`).
- A draft note claimed which TRACE fields differ for m1 before checking; corrected from `step3/identity.txt` before the
  commit (`step3/notes.txt` item 3).
- The draft tests printed measured values inside tests (a print splits unittest's result lines under tests/host/run.py);
  moved to `info()` before the red run.

Lessons for CLAUDE.md (owner applies):
- A test method in tests/host has no docstring and prints nothing: `unittest -v` writes a docstring's first line, and
  a print lands, between the test's name and its result, which splits the result line the suite's parsers read; a
  measured value goes to a function the record's script calls (T-15 step 2).
- A plan written before a ruling can expect a red run the ruling removes (A7 on today's file): restate the red runs
  from the ruling before step 1.

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-15/report.md`.
