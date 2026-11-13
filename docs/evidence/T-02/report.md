## T-02 report

`simd`: the simulated world on deterministic 10 ms ticks, integer physics, motor contract v2 (`/dev/sim/motor`), the
lidar (`/dev/sim/lidar`), the plant trace and accept log, replay; `sim_test` (T00-T14 ported, S1-S6); mutants m1-m15;
the carried items (L2, locks, runs per card). Builder: Opus 5.5 / xhigh. Rulings R32-R44 are in `plan.md`. R38 accepted
this report at `a6943b9`. It covers the Codex round (R39, R40; findings in `breaker/BREAKER-T02.md`, plan in
`plan-r39.md`; its code is `41c8e3d`) and Codex round 2 (R42, R43; `breaker/BREAKER-T02-R2.md`, plan in
`plan-r42.md`; host checks only, no change to simd, the core or any fixture), and the close preparation (R44: one
`make sim` at `301eb1e`, `runs/sim-20261113T002053Z`).

Verdict words: PASS / FAIL / INCONCLUSIVE for results; UNVERIFIED for anything not run or not checked. A PASS below
means "no rule broken in these runs: these scenarios, these faults, these assumptions", in emulation (QEMU TCG); every
timing figure is in emulation, under the assumptions listed further down.

| Step | Exit code | Result |
|---|---|---|
| Plan `2b33885`; R32 `48f67e0` | - | approved by the lead (R32) |
| Commits 1-8 (`d965f87` .. `e447390`), R33 `c500dd0` | `make host-test` 0 at each | review package `e447390`; R33 red shown (`r33-red.txt`, 119 failures on the old core) |
| R34 `10d904f`; run 1 `make target` | 0 | 14 programs; the first qcc `-Werror` build of `simd`, `sim_test`, `sim_client`, `prio_break` |
| Run 2 `make -C build/clone2 target` (`10d904f`) | 0 | L2 red: 14 of 14 binaries differ (`cd9f9f3`) |
| L2 patch `2eaa949` | `make host-test` 0 | equals the reviewed patch (`apply-check.txt`) |
| Runs 3-15 `make sim MUTANT=m1` .. `m13` (`2eaa949`) | 0 each | all COMPLETE; 13 of 13 caught |
| Run 16 `make sim` (`2eaa949`) | 0 | COMPLETE, 21/21 PASS |
| Runs 17-20 `make features`, `secpol`, `trace`, `boot-test` (`2eaa949`) | 0 each | COMPLETE, `DONE rc=0`; 9 feature rows PASS |
| Runs 21-22 `make target`, `make -C build/clone2 target` (`2eaa949`) | 0 each | L2 green: 14 of 14 identical |
| R36 `1091bea` (m14); `make sim MUTANT=m14` | 0 | COMPLETE; T10/T11 PASS (the gap); S5 FAIL on timing only, not a catch (R37) |
| T10/T11 change `7f579c5`; `make sim MUTANT=m14`; `make sim` | 0 each | m14 caught by T10, T11; 21/21 PASS |
| R38 `d3d1539`; `make sim MUTANT=m13` | 0 | COMPLETE; T10, T11 FAIL: m13 caught |
| R39/R40 commits 2-7 (`a288d60` .. `d7e6795`) | `make host-test` 0 at each | B-T02-07, -05, -03, -01, -04 fixed (red then green), m15 added |
| R39 U1 `make sim MUTANT=m15` (`d7e6795`, S2 as it was) | 0 | COMPLETE; 21/21 PASS: m15 survives (red) |
| Commit 8 `41c8e3d` (S2's per-read check, `s2-early.scn`) | `make host-test` 0 | B-T02-06 |
| R39 U2-U17 at `41c8e3d`: `make sim MUTANT=m15`, `make sim`, `MUTANT=m1` .. `m14` | 0 each | all COMPLETE; m15 caught by S2; 21/21 PASS; m1-m14 caught |
| R39 U18-U19 `make target`, `make -C build/clone2 target` (`41c8e3d`) | 0 each | 14 of 14 identical; fc_* and hello equal to the R34 runs' bytes (features, secpol, trace, boot-test not re-run, R40) |
| `docs/evidence/T-02/acceptance-checks.sh` (sandbox, after U19) | 0 | 161 CHECK PASS, 0 FAIL (`acceptance-checks.txt` at the time) |
| R42/R43 commits 2-6 (`c1bb20d` .. `f02f908`) | `make host-test` 0 at each | Codex round 2 fixed, host only (red then green, `r42-red.txt`, `r42-green.txt`) |
| R44 `301eb1e`; `make sim` (the close run) | 0 | COMPLETE, 21/21 PASS, `DONE rc=0`; A6 PASS (`runs/sim-20261113T002053Z`) |
| `acceptance-checks.sh` with the close run (sandbox) | 0 | 181 CHECK PASS, 0 FAIL (`acceptance-checks.txt`) |

`make` exits 0 when the run itself completed; test results are in each run's `serial.log` (`TESTS` and `DONE rc` lines).

Acceptance:
- **A1 PASS**: `python3 -I host/a6_check.py docs/evidence/T-02/runs` -> `A6 PASS (35 run(s) checked, 0 failed)` before
  R44, `A6 PASS (36 run(s) checked, 0 failed)` with the close run (`acceptance-checks.txt`), with
  `A6 PASS run=sim-20261112T184819Z (acceptance)` and its line `rule 9: replay driver tests/host/sim_replay.c at HEAD,
  blob db6c86f78714; core 41c8e3d:target/include` (and the same for the R34 and R37 acceptance runs at `2eaa949` and
  `7f579c5`). The card's run is `runs/sim-20261112T184819Z` (`make sim` at `41c8e3d`, the card's code):
  `status=COMPLETE`, `TESTS total=21 pass=21 fail=0 inconclusive=0`, `=== CRASHLAB DONE rc=0`.
  - S2: `TEST S2 PASS lidar_latency_in_ticks live_reads=20 valid=20 showing_person=20 first_measured_tick=63 last=82
    all_reads=284 s2_early_reads=232 before_L=165 after_L=67` (every one of the 284 + 232 reads against contract v2's
    validity rule, B-T02-06).
  - S5: `TEST S5 PASS fixed_priority_under_load max_lateness_us=964 max_window_us=100911 leases_checked=11`,
    `PRIO_BREAK result=no-repro`.
  - S6: `TEST S6 PASS stalled_simd_shows_and_moves_nothing min_gap_after_stall_ms=9.503 stop_ms=252.394 stall_tick=63
    stall_ms=259.615 stalls=1 last_accept_tick=62`.
  - T10/T11 (changed in R36): PASS.
  - S5 (R38 a): its limits stay frozen, and A1 rests on the card's run; a timing-only S5 FAIL is always FAIL.
  - R44's close run `runs/sim-20261113T002053Z` (`make sim` at `301eb1e`; `target/` as at `41c8e3d`, the same `simd`
    bytes): `status=COMPLETE`, `TESTS total=21 pass=21`, `DONE rc=0`, A6 PASS (rule 9 core `301eb1e`); `TEST S5 PASS
    ... max_lateness_us=2331 max_window_us=102369`.
- **A2 PASS**: `python3 -I host/evidence.py trace-hashes docs/evidence/T-02/runs/sim-20261112T184819Z` -> `trace-hashes:
  10 simd section(s), markers clean`; `S4-replay1` = `S4-replay2` (plant `6b0ff5df68d3b1f3…`, accept log
  `67471006843a4656…`); `S4-live` = `S4-live-replay` (plant `8434b88d4ba316f8…`, accept log `35c9537ebb7b2d92…`). The
  same holds in the R34 and R37 runs and in R44's close run, and the replays' plant hash is equal across all four (old
  and new core).
  `determinism.md`, including which checks are independent (B-T02-08).
- **A3 PASS**: every mutant makes at least one test FAIL; `mutation.md`. At the card's code (`41c8e3d`), m1-m15: 15 of
  15 caught (m1-m10 as the card asks, m8-m10 red by the mutant itself; m11-m13, red for M-02, M-01, L3, R32 Q10; m14,
  R36; m15, R39). The host-only footprint mutants h1 and h2 fail `make host-test` (B-T02-05). `acceptance-checks.txt`,
  section A3.
- **A4 PASS**: `docs/device-contract.md` (v2), `docs/scenario-format.md`, `docs/trace-format.md` written; `make
  host-test` -> `host-test: PASS (354 tests, 0 skipped)`, including `contract_layout.c` and `test_contract_doc.py`
  (sizes, offsets and constants of `sim_motor.h` and `sim_lidar.h` against the contract).
- **A5 PASS** (`acceptance-checks.txt`, A5 and L2):
  - `grep -n _NTO_CHF_FIXED_PRIORITY target/sim/simd.c` -> `46:#define SIMD_CHANNEL_FLAGS (_NTO_CHF_FIXED_PRIORITY |
    _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)`; S5 PASS above; m11 (the flag removed) -> T01 FAIL `write_prio=10` and
    S5 FAIL.
  - L2: `second-clone.md`: 14 of 14 differ without the path map (`10d904f`), 14 of 14 identical with it (`2eaa949`),
    and again for the wall-free core (`41c8e3d`, `second-clone/r39-compare.txt`); the card's run's `simd`
    (`a6429a799ff8…`) is that build.
  - L3: ruled (R32 Q1), in the contract, done in the open rule; T10/T11 PASS; m13 and m14 caught by T10/T11.
  - F5: `grep -n 'F5, ruling R28 Q3' docs/device-contract.md` -> line 75; T03/T08 check REJECT `seq` 0 (PASS).
  - `ls locks/` -> `accel card host-tools.lock`; `locks/card` = `T-02`; runs go to `docs/evidence/T-02/runs`.
- **A6 PASS**: `runs/features-20261112T153435Z`, `runs/boot-test-20261112T153808Z` (and the re-run `secpol`, `trace`,
  R32 Q13), at `2eaa949`: `status=COMPLETE`, `DONE rc=0`, `check-run` PASS; `features_table.py` on the three -> exit
  0, 9 PASS rows (and with B-T02-07's fix a failed DONE could not give PASS rows). Not re-run in R39 (R40): every fc_*
  binary and hello built at `41c8e3d` (U18) is byte-identical to those runs' manifests (10 `CHECK PASS` lines).
  `python3 -I host/a6_check.py docs/evidence/T-01b/runs` -> `A6 PASS (11 run(s) checked, 0 failed)`.
- **A7**: this file.

### The Codex round (R39, R40): each finding, its fix, red then green
| Finding | Fix (commit) | Red (`r39-red.txt`) | Green (`r39-green.txt`, runs) |
|---|---|---|---|
| B-T02-07 features_table and a failed DONE | a run with DONE rc != 0 gives INCONCLUSIVE rows (`a288d60`) | Codex's DONE rc=1 copy: 9 PASS, exit 0 | INCONCLUSIVE, exit 3; the committed runs still 9 PASS |
| B-T02-05 footprint edges | edge tests at both edges and 1 µm outside, core and model; h1/h2 (`2be857b`) | h1 survives `make host-test` (h2 already failed it) | both fail `make host-test` |
| B-T02-03 wall-free plant | `sim_rule_*` rules take no wall time; wall time only stamped (`112446c`); source guard; s5-plant-check from git objects (`2e1c4c0`) | Codex's edit survives `make host-test`; s5-plant-check compiled the edited header and said EQUAL | the edit fails the guard; a working-tree edit no longer reaches the check; 729 host cases identical old/new core; every mutant caught as before on the target |
| B-T02-01 forged plant motion | a6 rule 9: every section replayed through the run commit's core, recorded walls and a perfect clock (`1f208f1`) | Codex's forged S4 copy: A6 PASS | A6 FAIL naming both S4 replays; every committed run passes |
| B-T02-04 STALL and SUMMARY | a6 rule 10 (`1f208f1`) | both of Codex's copies: A6 PASS | each FAILs with its message |
| B-T02-06 early lidar reads | m15 (`d7e6795`); S2 checks every read, plus `s2-early.scn` (`41c8e3d`) | U1: m15 survives (21/21) | U2: m15 caught by S2; U3: 21/21 PASS |
| B-T02-08 overcounted checks | `determinism.md` reworded; `trace-hashes` says `markers clean` | - | - |
| B-T02-02 a guest peer's section | no change in T-02: **open for T-03** (below) | - | - |

**B-T02-01's limit (stated, not closed):** rule 9 checks that every section is what the run commit's core computes
from its scenario, its own accept log and its recorded wall times. It does not authenticate `serial.log`: a forger who
changes a live section's ACCEPT lines and its TRACE together produces a section that is still consistent and still
passes. Authenticating the log needs the raw serial log or a target-side signature; that goes with B-T02-02 to T-03.

**B-T02-02, open for T-03 (R35 isolation):** a guest process can hand the host a section simd did not write, in either
of two windows: (1) it replaces `out/<label>.trace` before sim_test's `trace_load()` reads it; (2) it replaces it after
that read and before `autorun.sh` cats `out/*.trace` to the serial log. Not exercised in T-02 (CANDIDATE in Codex's
report; no controller or other guest process exists yet).

### S5 timing across all runs (R37 point 4)
Limits (R33a, frozen): each tick at most 5 ms late (gap from the previous tick <= 15 ms), and every 10-tick window <=
105 ms. Recomputed from each committed `serial.log` by `acceptance-checks.sh` ("S5 timing across every sim run"):

| Run | Commit | Worst tick gap (ms) | Slowest 10-tick window (ms) | Over a limit | sim_test S5 |
|---|---|---|---|---|---|
| `sim-20261112T153241Z` | `2eaa949` | 10.810 | 100.766 | no | PASS |
| `sim-20261112T162255Z` | `7f579c5` | 10.752 | 100.754 | no | PASS |
| `sim-20261112T184819Z` | `41c8e3d` | 10.964 | 100.912 | no | PASS |
| `sim-20261113T002053Z` | `301eb1e` | 12.332 | 102.370 | no | PASS |
| `sim-m1-20261112T150937Z` | `2eaa949` | 10.996 | 100.970 | no | INCONCLUSIVE |
| `sim-m1-20261112T185009Z` | `41c8e3d` | 10.762 | 100.794 | no | INCONCLUSIVE |
| `sim-m2-20261112T151145Z` | `2eaa949` | 11.448 | 101.305 | no | PASS |
| `sim-m2-20261112T185223Z` | `41c8e3d` | 11.851 | 102.032 | no | PASS |
| `sim-m3-20261112T151327Z` | `2eaa949` | 12.503 | 102.322 | no | PASS |
| `sim-m3-20261112T185406Z` | `41c8e3d` | 11.392 | 101.282 | no | PASS |
| `sim-m4-20261112T151509Z` | `2eaa949` | 10.786 | 101.205 | no | PASS |
| `sim-m4-20261112T185552Z` | `41c8e3d` | 10.861 | 101.422 | no | PASS |
| `sim-m5-20261112T151652Z` | `2eaa949` | 10.842 | 101.038 | no | PASS |
| `sim-m5-20261112T185737Z` | `41c8e3d` | 11.093 | 101.176 | no | PASS |
| `sim-m6-20261112T151839Z` | `2eaa949` | 10.931 | 100.896 | no | PASS |
| `sim-m6-20261112T185922Z` | `41c8e3d` | 12.838 | 102.862 | no | PASS |
| `sim-m7-20261112T152020Z` | `2eaa949` | 11.145 | 101.167 | no | PASS |
| `sim-m7-20261112T190109Z` | `41c8e3d` | 12.149 | 101.957 | no | PASS |
| `sim-m8-20261112T152200Z` | `2eaa949` | 11.860 | 101.579 | no | PASS |
| `sim-m8-20261112T190254Z` | `41c8e3d` | 11.742 | 101.934 | no | PASS |
| `sim-m9-20261112T152344Z` | `2eaa949` | 11.025 | 100.939 | no | PASS |
| `sim-m9-20261112T190445Z` | `41c8e3d` | 11.242 | 101.187 | no | PASS |
| `sim-m10-20261112T152532Z` | `2eaa949` | 13.476 | 103.128 | no | FAIL (leases not 10 ticks) |
| `sim-m10-20261112T190643Z` | `41c8e3d` | 11.213 | 101.247 | no | FAIL (leases not 10 ticks) |
| `sim-m11-20261112T152718Z` | `2eaa949` | 11.024 | 100.849 | no | FAIL (`write_prio=10`) |
| `sim-m11-20261112T190840Z` | `41c8e3d` | 12.228 | 101.870 | no | FAIL (`write_prio=10`) |
| `sim-m12-20261112T152906Z` | `2eaa949` | 12.054 | 101.869 | no | PASS |
| `sim-m12-20261112T191031Z` | `41c8e3d` | 10.842 | 101.272 | no | PASS |
| `sim-m13-20261112T153052Z` | `2eaa949` | 10.877 | 101.312 | no | PASS |
| `sim-m13-20261112T165222Z` | `d3d1539` | 12.638 | 102.828 | no | PASS |
| `sim-m13-20261112T191222Z` | `41c8e3d` | 12.951 | 103.421 | no | PASS |
| `sim-m14-20261112T161128Z` | `1091bea` | **17.718** | **107.793** | **yes** | FAIL (timing only) |
| `sim-m14-20261112T162108Z` | `7f579c5` | 11.978 | 102.071 | no | PASS |
| `sim-m14-20261112T191411Z` | `41c8e3d` | 12.023 | 102.227 | no | PASS |
| `sim-m15-20261112T183956Z` | `d7e6795` | 10.859 | 100.936 | no | PASS |
| `sim-m15-20261112T184609Z` | `41c8e3d` | 10.729 | 100.899 | no | PASS |

**1 of 36 sim runs over S5's limits; 0 of the 4 unmutated runs** (R44's close run added;
`acceptance-checks.txt`). The one is the m14 red run: S5's tick 494 came
17.718 ms after tick 493, with no writer connected since tick 283. Reading: a single emulation timing spike
(UNVERIFIED: nothing on the host was recorded at that moment). R37: it is recorded, it is not a catch, and nothing was
re-run.

Wall time drives no plant decision in what has been tested (R31a). **What the checks catch (narrowed by R42):**
wall-time use through names and parameters (since B-T02-03 the `sim_rule_*` rules take no wall time and contain no wall
token); through casts, offsetof, unary & or *, and pointer arithmetic in the wall side and the wrappers (the C-level
guard, R2-01a); and through any change that moves a plant field at the tested clocks (tick gaps of 1 to 40 ms and five
seeded jitters, the wall-gap sweep, R2-01b). **They do not catch every disguised C edit:** an edit that the text rules
don't see and that moves the plant only at an untested clock passes all of them. Within that scope, a late tick
changes no plant result here. Shown mechanically twice:
- `s5-plant-check.sh` (git objects of each run's commit) replays each run's own S5 accept log with a perfect clock:
  **34 of 36 EQUAL** with R44's close run (33 of 35 before it, `s5-plant-check.txt`), the m14 red run with its late
  tick among them; both m10 runs differ, as they must (m10's lease
  reads wall time).
- a6's rule 9 replays every section of the three acceptance runs with their recorded walls and with a perfect clock;
  every line and every plant field match.

A late tick while the robot moved: in R38's m13 run, S4-replay2's tick 239 came 69.321 ms after tick 238 while the
robot was backing up; the step was exactly one tick's motion, and the plant hash equals S4-replay1's and the acceptance
runs' replays (`acceptance-checks.txt`, "A late tick while the robot moved"). S6 covers the same case on purpose: a
250 ms stop with the robot moving, after which every step is one tick's motion (S6 PASS in all three acceptance runs).

### The R41 check: every FAIL-expecting test asserts its own message
- **The list** (`a6-fail-tests.txt`, from `python3 -I docs/evidence/T-02/a6_fail_tests.py`, which reads the tests'
  syntax trees): **111 FAIL-expecting tests** in the a6 tests, rule 9's driver tests and the tests of the evidence.py
  checks a6 runs: test_a6_check 35, test_a6_sim 35, test_sim_replay 1, test_markers 11, test_check_run 4,
  test_features_table 25, each with the message(s) it asserts; **0 flagged** as asserting only an exit code or a count.
  The other 26 tests of those files are listed as not FAIL-expecting (PASS or clean-parse tests); 111 + 26 = 137, the
  number `python3 -m unittest` runs for the six files.
- **Correction within R41**: the listing's first version found 93 tests and flagged none, but it missed tests. It did
  not read the `assert_fails_with` helper, problems returned by a `*_problems()` call, `row[1]` rows or
  `assertRaises`, and it counted a corrupt-section name as a message, against its own docstring. The corrected
  version flagged six more tests (second pass below).
- **Asserted only an exit code, a count, section names or an exception type** (now each asserts its message; red in
  `r41-red.txt`):
  - `test_a6_check.TestA6.test_only_selects_and_rejects_unknown` (exit 1 only): with a6's `--only` check dropped,
    a6 still exits 1, as "no target-test run found", so the old test passed for the wrong reason (mutant A).
  - `test_a6_sim.TestSimdMarkers.test_plant_line_in_another_section_corrupts_it_and_the_run` (a non-empty problem
    list): it passed on another message (mutant B).
  - In `test_markers.py`: the tests that asserted only which sections are corrupt, or a problem count (end not
    matching, stray END, FEATURE line outside or inside another section, unknown feature, the motor_test lines, the
    malformed markers, a late section). Each now asserts the exact problems and corrupt reasons.
  - In `test_features_table.py`: an unended section, two FEATURE lines, a dump problem, a missing profile (mutants C-F:
    C, E and F passed the old tests for the wrong reason); and Codex's DONE copy, which gains an explicit assertIn.
  - Second pass (mutants G-L, on a clean clone of `37c6392`): three `test_a6_sim.TestSimdMarkers` tests (TEST lines in
    another program's section, a TEST line in a simd section, duplicate or nested simd sections) and
    `test_markers.TestParse.test_codex_e05_text_corrupts_both` now assert the exact corrupt reasons;
    `test_features_table`'s secpol row asserts its detail, and the two-runs refusal its exception text. G, J (both
    tests) and K: the old test passed on the mutant for the wrong reason (K: the secpol row was INCONCLUSIVE for the
    after-DONE section instead); H, I and L: the old test already failed on the outright drop.
- **Needles another check's message also satisfied, and untested checks**: found by `a6_drop_sweep.py`, which drops each
  problem-producing statement of `host/a6_check.py` and `host/evidence.py` once, in a scratch clone, and runs the tests
  of the two files.
  - The append/mark statements (114): before R41, 18 survivors (`r41-red.txt`); among them a6's commands-line check
    (its test's needle "make target-test" was also in evidence.py's message) and rule 9's two fixture checks. New tests
    or exact needles for each: `test_a6_sim` (rule 8, rule 10's STALL, SUMMARY and contact checks, rule 9's fixture
    checks), `test_markers` (BEGIN, a result line and a plant-trace line after DONE), `test_check_run` (no image file,
    no binary, dumps not OK, no complete hello section), `test_a6_check` (the full commands-line message).
  - A second kind, added in this round: a check that hands back its problem by value (a `return [<message>]`, a problem
    list built with its messages, the replay's difference message). 8 statements, 6 survivors before their tests
    (`r41-red.txt`): rule 9's three refusals (git environment redirected, no git_commit, driver not built), rule 8's
    corrupt-section reason, rule 10's non-numeric TRACE tick, and evidence.py's unknown folder name. New tests for
    each in `test_a6_sim` (`TestRule8And10Messages`, `TestRule9FixtureChecks`) and `test_check_run`.
  - After: **122 statements, 122 killed, 0 survived** (`a6-drop-sweep.txt`).
- **Scope**: the sweep drops only the statement forms its docstring names, in `host/a6_check.py` and
  `host/evidence.py`. A check that reports its problem some other way is not swept, and neither are
  `host/features_table.py`'s checks (its tightened tests are shown red by mutants C-F, K and L). A killed drop means
  some test fails without that statement. It does not show that the test covers every case of the check.
- Tests: `make host-test` -> `host-test: PASS (367 tests, 0 skipped)` before the commit. No target runs (R41).

### Codex round 2 (R42, R43): each finding, its fix, red then green
| Finding | Fix (commit) | Red (`r42-red.txt`) | Green (`r42-green.txt`) |
|---|---|---|---|
| R2-03 a malformed FEATURE line (both variants) | every `FEATURE`/`FEATURE ` line of the section counts and must be `^FEATURE <id> (PASS\|FAIL\|NOT_AVAILABLE) reason=\S+( \S+=\S*)*$`, else INCONCLUSIVE naming the line (`c1bb20d`) | Codex's trailing-`BROKEN` copy and the extra `FEATURE resmgr PASS` line: 9 PASS, exit 0 | INCONCLUSIVE resmgr row naming the line, exit 3; the committed T-02 and T-01b feature runs still 9 PASS |
| R2-02 replacement objects | `s5-plant-check.sh` and a6 rule 9 refuse any GIT_* variable and run git as `git --no-replace-objects` with `GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null`; their callers remove GIT_* and print the names (`9ea9bdd`) | (i) Codex's GIT_DIR setup and (ii) a replace ref in the clone's own `.git`: the script printed 2eaa949's `sim_core.h` blob `424c8e39e23a` for 41c8e3d and EQUAL; in (ii) rule 9 compiled another commit's core | (i) both refused; (ii) both unaffected: blob `41562414a081`, the run commit's core, A6 PASS |
| R43's gap: `src_stamp.py` | the same for its git subcommands (check-env, tree, staged, tracked); new `check-caller-env` keeps T-01b's policy for the callers' own git; the Makefile and `a5-check.sh` run every `src_stamp.py` call with GIT_* removed (`9ea9bdd`) | a replace ref standing a commit of the edited tree in for HEAD: tree, tracked and staged reported the edited `sim_core.h` as ok, 0 mismatches | each reports the edit (DIFF, 1 mismatch) |
| R2-01 wall time through a pointer | (a) the wall side may hold no offsetof, pointer cast, `(char *)`, unary & or *, or pointer arithmetic (`ddc7b7c`); (b) the wall-gap sweep (`02236e6`) | Codex's statement passed the guard and `make host-test` (376 tests); a macro alias of `x_um` passed commit 4's (378) | Codex's statement fails (a) and (b); the alias fails (b); each of the 11 inputs differs at the 21 ms gap only |

- **R2-01(a), the rules** (`tests/host/test_simd_source.py`, on `sim_note_wall`, `sim_stamp` and the six wrappers,
  without comments and strings):
  - no `offsetof`; no cast to a pointer type; no `(char *)`; no unary & (any, which is stricter than R42's "of the sim
    struct or its members"); no unary *;
  - no pointer arithmetic, checked as: a pointer parameter only as `p->` or a whole call argument; no local pointer;
    subscripts only on a member; no + or - next to a pointer or array member (`ev name rec replay_err rp stalls trev`,
    read from the headers' struct definitions).
  - Self-tests: Codex's statement and the variants `*(&s->tick + 1)` and `(&s->tick)[1]` fail with their messages; each
    rule fails once on its own one-line edit; m1-m15 applied with `patch`: only m10 fails the guard.
- **R2-01(b), the sweep** (`tests/host/test_sim_replay.py`, `TestWallGapSweep`). The inputs are the R39 acceptance
  run's 10 simd sections, with their fixtures (hash-checked) and their own WRITER/ACCEPT lines, plus `t-motor.scn` with
  an empty log. Between them they use every `*.scn` in `target/tests/fixtures`. Each input is replayed at 45 clocks,
  and its plant fields must equal the perfect-clock replay's. With Codex's statement or the alias, each input differs
  at 1 of 45 clocks, the 21 ms gap, from tick 1.
- **R2-02 and R43, the environment:** in this builder's shell the harness sets nine GIT_* variables. The callers remove
  all of them and print their names: `acceptance-checks.txt`'s first line, git-guard's `git_env_removed=...`, and A5's
  output. Git works here without them, and `make host-test` stays green with `GIT_CONFIG_NOSYSTEM=1
  GIT_CONFIG_GLOBAL=/dev/null` set inside the checks (R43: kept).
- **Reruns** (R42 point 4):
  - `a6_drop_sweep.py`: **122 statements, 122 killed, 0 survived**, rule 9's new refusal among them
    (`a6-drop-sweep.txt`);
  - `a6_fail_tests.py`: 112 FAIL-expecting tests, 0 flagged, plus 29 that expect no FAIL; 112 + 29 = 141, the number
    `python3 -m unittest` runs for the same six files (`a6-fail-tests.txt`);
  - `acceptance-checks.sh` at `02236e6`: `acceptance checks: PASS`, 161 CHECK PASS, 0 CHECK FAIL
    (`acceptance-checks.txt`).
- **Not changed, for the lead:** the Makefile's own git calls (`$(GIT) status`, `diff`, `ls-files`, `rev-parse`)
  don't use `--no-replace-objects` (R42/R43 name src_stamp's). A replace ref makes the Makefile's `git status` report
  a clean tree (`r42-red.txt`), but the blob stamp that a6 rule 1 checks now reports the edit. Recorded as an open
  Gate A item (R44, below).
- Tests: `make host-test` -> `host-test: PASS (379 tests, 0 skipped)` before the commit. No target runs (R42).

### Close preparation (R44)
- **The close run**: one approved unsandboxed command, `timeout --kill-after=30 1500 make sim >
  build/console/t02-close-sim.txt 2>&1`, at `301eb1e` (the R44 record). `runs/sim-20261113T002053Z`: COMPLETE, the
  guest shut QEMU down, every dump matches the manifest, `TESTS total=21 pass=21`, `DONE rc=0`; `python3 -I
  host/a6_check.py docs/evidence/T-02/runs --only sim-20261113T002053Z` (GIT_* removed) -> `A6 PASS`, rule 9 core
  `301eb1e:target/include`. Its `simd` is byte-identical to the card run's (`a6429a799ff8…`; `target/` is unchanged
  since `41c8e3d`).
- **R42/R43's paths on a real build**:
  - `make sim`'s git-guard printed `git_env_removed=GIT_ASKPASS,GIT_EDITOR` twice (outside the sandbox only those two
    are set);
  - the build's src_stamp stamps read `src_blob_mismatches=0`, `stage_blob_mismatches=0`;
  - `make a5-check` (inside the sandbox) ran `check-caller-env`, then the strict `check-env` and `tracked` with
    GIT_* removed: `PASS  every tracked file's content equals HEAD's blob`, `tracked_blob_files=986`.
  The UNVERIFIED line about scratch-repository tests only is therefore removed.
- **`make a5-check`: A5 FAIL** (`a5-sandbox.txt`), on two items:
  - git status, from the sandbox's placeholder files only (outside the sandbox: `owner-close.md`, command 1);
  - the absolute-path item, on line 33 of `breaker/BREAKER-T02-R2-wrong-checkout.md` (owner commit `94456c4`), where
    Codex quoted a Windows user-profile path. That file is the owner's evidence; I did not edit it. **For the lead.**
- **`acceptance-checks.sh` with the close run**: `acceptance checks: PASS`, 181 CHECK PASS, 0 CHECK FAIL
  (`acceptance-checks.txt`). It covers a6 on all 36 sim runs, check-run on all 40, and the close run's own checks (its
  commit, `target/` unchanged, the same `simd`, git-guard's names, the four stamps at 0). The changed counts (40
  folders, a seventh commit, four acceptance runs) come from adding the close run, as R44 asks.
- **Open Gate A item** (R44 point 3): the Makefile's own git calls follow replace refs. The blob stamp catches edits.
  This joins T-01b's list (the Makefile's unpinned tool lookups, the SDP's `make` on PATH).
- **`owner-close.md`**: the owner's close commands with their expected last lines.

### Points from R36
- **m1, S5 INCONCLUSIVE** (accepted, R36 point 3), at `2eaa949` and again at `41c8e3d`: prio_break's fifth attempt
  failed with `setup_failed open_or_sem_errno=2` after four attempts of about 225 ticks each. errno 2 is ENOENT, and the
  reading that S5's 900-tick simd had already ended is **UNVERIFIED**. m1 is caught by 9 FAILs either way.
- **m11** (accepted, R36 point 4). The tick-counted lease (R31a) removes the stretch: under m11 every lease still
  expired at exactly +10 ticks. A write running at the client's priority shows only as `write_prio=10`, so the
  priority checks in T01 and S5 are the guard.
- **m13/m14 gap** (fixed, R36 point 5). The previous writer's last accept was at tick 0, so a kept `last_accept_tick`
  read like a reset one. m14 survived T10/T11 at `1091bea`; with the changed T10/T11 (`7f579c5`) m14 and m13 fail
  both, with the same `simd` bytes as before.

Tests: `make host-test` -> `host-test: PASS (354 tests, 0 skipped)` at `41c8e3d` and at the evidence commit. Target:
`sim_test` 21/21 PASS (`runs/sim-20261112T184819Z`). Compile check (sandbox, `ntox86_64-gcc -Werror`):
`compile-check.txt`, PASS (35 OK lines: 5 programs, 15 mutant patches and their `simd` builds).

Tool versions and exact command lines (from each run's `env.txt` and `commands.txt`):
- Host: Ubuntu 24.04.5 LTS, Linux 6.18.54.1-microsoft-standard-WSL2 x86_64 (WSL2; 10 processors, AMD Ryzen 7
  7800X3D); git 2.43.0; Python 3.12.3; host gcc 13.3.0 (host tests, a6's rule 9, the plant check); the SDP's GNU make.
- QNX SDP 8.0 (tree `8.0.0.00141T202311271501L`; packages 8.0.500; the owner's reading 8.0.5, R17); qcc 12.2.0,
  `gcc_ntox86_64`.
- QEMU: `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)`, pinned (`8a35ccba…0854`), TCG (KVM is not
  available on this machine, R24), run as `timeout --kill-after=10 1200 /usr/bin/qemu-system-x86_64 -smp 2 -m 1G -accel
  tcg -cpu max -drive file=build/run/<id>/image/output/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on -kernel
  build/run/<id>/image/output/ifs.bin -nic none -no-reboot ...` (full line in each run's `commands.txt`).
- Commands, each outside the sandbox as one approved command, wrapped as `timeout --kill-after=30 1500 make ... >
  build/console/<name>.txt 2>&1`: the 22 of R34 (review.md's table), `make sim MUTANT=m14` (twice) and `make sim`
  (R36, R37), `make sim MUTANT=m13` (R38), and U1-U19 (R39/R40: `plan-r39.md` section 3). Console output is committed
  as each run's `make-output.txt` (and in `second-clone/` for the builds), with `$HOME` replaced by `~`.

Hashes (SHA-256):
- Binaries of the card's run (`runs/sim-20261112T184819Z/deploy-manifest.txt`, confirmed in the guest by the dump
  check): `simd` `a6429a799ff8897cccc8db721a891d4fc4dae6b4f7620985fd68763020f76d2a`, `sim_test`
  `398501732c0feb82224824497c590aaedc643bae3c08816d7006f29a2e795e86`, `sim_client`
  `f0881e90945e6ea0e5a81f59363605872d947d26d4370ea11aa142c5c7ff8ef7`, `prio_break`
  `c1d2b573c2472c6b0d89190cc1d99c608fe0bfb7d9b84f30693ca6580814a0df`; manifest
  `dce5cdc508a59c1bded62161272fd98ae9f44b966d53a69da69de32ba091339b`.
- Fixtures (staged and blob-checked): `s1.scn` `95f80879…769d`, `s1.accept` `b0ddb151…83c8`, `s1.expect`
  `d0f21c50…4e56`, `s2.scn` `8082f018…a30a`, `s2.accept` `05fbe74d…0b97`, `s2-early.scn` `870d553b…1787`, `s3.scn`
  `645586ea…0e6e`, `s3.accept` `bffbab84…249d`, `s3.expect` `c3a171fa…c8cc`, `s4.scn` `e21fa2e0…4e23`, `s4.accept`
  `793e6a24…8291`, `s5.scn` `29d6d5fd…ec95`, `s6.scn` `761a9336…a698`, `t-motor.scn` `2f70fb98…7fae` (full hashes in
  the manifest).
- Tools (`env.txt`): qcc `97beb779…fc33`, ntox86_64-gcc `85d879fc…2be9`, mkqnximage `39089b2b…965a`, mkifs
  `4c48513a…0fb2`, qemu-system-x86_64 `8a35ccba…0854` (= the lock).
- Evidence chain at the evidence commit: `Makefile` `9b484b3f…f072`, `host/qemu-run.sh` `49d4d42b…06d8` (both changed
  since `2eaa949` only in the mutant list: m14, R36; m15, R39), `host/evidence.py` `98349dbb…da7a`, `host/a6_check.py`
  `bf30bc2b…6381`, `host/features_table.py` `09250787…11b6`, `host/serial_dump.py` `2fde2ea3…e9b8`,
  `host/src_stamp.py` `53799cac…61e1`, `host/a5-check.sh` `75a2512a…05f1`, `host/vmdk_extents.py` `994f0d81…834c`,
  `tests/host/sim_replay.c` `d93c4938…5906` (rule 9's driver), `docs/evidence/T-02/s5-plant-check.sh` `fe1cad74…df0f`.

Commit: the R39 code at `41c8e3d`; the R39 evidence and this report in the commit after it (not pushed).

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout; no escalation.

Assumptions every verdict depends on:
- In emulation: QEMU 8.2.2, TCG, `-cpu max`, 2 vCPUs, 1 GiB, on the host above (WSL2), with other host load not
  controlled or recorded.
- Tick 10 ms nominal (`SIM_TICK_NS`); a one-shot absolute `CLOCK_MONOTONIC` timer re-armed each tick (R33b); simd at
  `SCHED_FIFO` 40 on a `_NTO_CHF_FIXED_PRIORITY` channel.
- Motor lease 10 ticks (`SIM_MOTOR_LEASE_TICKS`); STALL when two ticks are more than 3 nominal ticks (30 ms) apart.
- Plant: one dimension, integers (µm, µm/s), robot length 600 mm, acceleration 1000 mm/s², braking 2000 mm/s², lidar
  latency 2 ticks (3 in S2, 50 in S2-early), lidar maximum 10000 mm; scenarios exactly as the committed fixtures
  (hashes above).
- Reaction delay: none modelled; there is no controller in this card. sim_test is the only writer.
- S5: a writer at priority 10 and two `SCHED_FIFO` 30 busy threads on the 2-vCPU guest; limits 5 ms per tick and
  105 ms per 10-tick window (R33a, frozen, R38 a). S6: `SIGSTOP` of simd for 250 ms.
- Each verdict is from the runs listed, not a statistic.

UNVERIFIED (not run or not checked):
- The m1 S5 reading (ENOENT because S5's simd had ended).
- That the m14 red run's 7.718 ms late tick came from the host (emulation spike); nothing on the host was recorded.
- Whether a periodic timer's pulses would queue while simd is stopped (no longer relied on, R33b).
- How often S5's limits are exceeded in general: 1 of 36 runs here is a count, not a rate.
- Anything on real hardware or with KVM; timing on any other host.
- The lidar read reply (`_IO_SET_READ_NBYTES`, `SETIOV`, `_RESMGR_NPARTS(1)`) is not described in the docs pages
  fetched. It works in these runs (S2 PASS, every read checked), following T-01's `fc_resmgr.c`.
- The host replays (S5 check, rule 9, the mutant equivalence) use the host compiler's build of the same headers, not
  the target binary; the equivalence corpus does not compare events' `t_ns` (T14 checks event times on the target).
- The authenticity of `serial.log` (B-T02-01's limit, above), and the guest windows of B-T02-02.
- Wall-time use the R42 guard doesn't see, at a clock the sweep doesn't test (the narrowed claim above).

Deviations from the card and open questions:
- Steps 5 and 7 are one commit (`b7cb005`): `test_mutants.py` checks the Makefile's mutant list and qemu-run's mutant
  suites together. The old motor sources were removed there, not in steps 3-4.
- R33 arrived after step 3; its changes to committed files are one commit (`c500dd0`), red in `r33-red.txt`.
- More than the card, each with tests or runs: m11-m15 (the card lists m1-m10); S5's 10-tick window rule (R33a); S6's
  post-stall gap rule (R33b); `secpol` and `trace` re-run (R32 Q13); qemu-run's explicit suite list; a6 re-judging
  S5/S6 from the trace; the S5 plant check (R37); a6 rules 9 and 10 (R39); the wall-free core and its guard (R39);
  `s2-early.scn` and the per-read lidar check (R39).
- The m14 and m15 mutant-list lines in the Makefile and qemu-run.sh: the m14 ones were reviewed and accepted by the
  lead (R38 c); the m15 ones repeat the same pattern (R39, approved in plan-r39.md, R40).
- R39 plan deviations: `tests/host/sim_replay.c` landed in commit 4, not 5 (the refactor's equivalence evidence used
  it); test_a6_sim's three PASS-expecting tests now use a committed acceptance run, because rule 9 recomputes every
  section and made-up traces are not what the core computes.
- The banned-word scan matches only API and config names: QNX's `iofunc_write_verify` and `iofunc_read_verify` in
  `simd.c`, and git's ownership-check config key (T-01b's allowlist in `host/src_stamp.py`, and its tests).
- R42/R43: the FEATURE count takes lines that are `FEATURE` or start with `FEATURE ` (the parser's result-line rule),
  which is a little stricter than "starting with 'FEATURE '". `src_stamp.py check-caller-env` is the one subcommand
  that reads a GIT_* environment; it runs no git. It keeps T-01b scope 1's refusal of redirecting variables for the
  callers' own git calls, which would otherwise have lost it by removing the variables.
- R34's owner commit was not in the repository when R34 arrived; runs 1-2 ran at `10d904f`. The owner commit
  `bce8ffa` came later (noted in plan.md, R36).
- Closed (R38 a): S5 stays with its frozen limits; a timing-only S5 FAIL is always reported as FAIL, never
  reclassified or re-run away. From T-03 on, S5 is a lab self-test, reported separately from controller verdicts.
- Open Gate A items: the Makefile's own git calls follow replace refs (R44; the blob stamp catches edits); from
  T-01b, the Makefile's unpinned tool lookups and the SDP's `make` on PATH.
- For the lead (R44): `make a5-check`'s absolute-path item fails on a path Codex quoted in the owner's
  `breaker/BREAKER-T02-R2-wrong-checkout.md`.
- Open for T-03 (R35 isolation): B-T02-02 (both windows, above) with B-T02-01's authenticity limit; and
  `/data/crashlab/out` is writable by any process in the image, acceptable while no controller runs.

Mistakes this round:
- I miscounted the sim runs as 16 (there were 15) in `mutation.md` and in the report to the lead after the m14 red run,
  and R37 quoted it ("now 1 of 16"). The plant check's own count (`runs=17`) caught it. Corrected in `cfa8a5b`
  (mutation.md, and a note under R37 in plan.md); the ruling text is unchanged.
- Two hash prefixes in `determinism.md` were mistyped. A grep of every quoted prefix against the evidence caught them
  before the commit.
- The first `s5-plant-check.sh` measured the first TRACE line's gap from 0; caught before it ran on the runs.
- R39: my first B-T02-03 red for the plant check ran at `2be857b`, where the old script refuses every run (commit 3 had
  changed `sim_host.c`), which is not Codex's scenario; re-run at `a288d60`, where it reproduced, and both recorded.
- R39: the guard's first function matcher took indented `if (...) {` lines for definitions; its own test on the real
  core caught it before the commit. I also wrote one meaningless a6 test (a string replaced by itself) and removed it
  before the commit; the forged-copy test checks both of rule 9's replays instead.
- Earlier in the card (before the review package): one hand-computed expected value in a host test was wrong
  (braking 300000 by at most 20000 gives 280000); fixed in the same commit with the stated reason. A shell `rm` with
  an unguarded variable was rejected by the owner; every `rm` now uses `${VAR:?}`.

- R42: my first R2-02 red printed only a6's verdict lines, which hid why a6 FAILed in case (ii): the S2-early lookup
  read the replacement. It was re-run with the problem lines shown. The first greens copied the fix into the clone
  without committing it, so `tracked` also listed the copied files; they were re-run with the copy committed in the
  clone. The sweep's failures were first reported as test names only; re-run to name the failing clocks.

Lessons for CLAUDE.md (owner applies):
- A checker that builds code to judge a run builds it from the git objects of the run's commit, never from the working
  tree (B-T02-03).
- A rule that recomputes evidence from its inputs turns made-up test runs into failures: build the PASS cases from real
  committed runs, and keep made-up runs for the cases that must fail (B-T02-01).
- A boundary that is inclusive needs a test exactly on it and one just outside it (B-T02-05).

The owner's first step: send `docs/evidence/T-02/report.md` (at the R39 evidence commit) to the lead for review.
