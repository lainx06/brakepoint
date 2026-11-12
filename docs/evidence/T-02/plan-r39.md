# T-02 R39 plan (builder): the Codex round's eight findings

Status: **plan only, waiting for the lead.** Ruling R39 is in `plan.md`; the findings are
`docs/evidence/T-02/breaker/BREAKER-T02.md` (owner commit `e472676`). Base: `e472676`, `make host-test` ->
`host-test: PASS (331 tests, 0 skipped)`.

## 0. Pre-checks made for this plan (sandbox, throwaway, nothing committed)
- **Rule 9 is feasible.** A throwaway host driver replayed each of the 9 simd sections of both acceptance runs
  (`sim-20261112T162255Z`, `sim-20261112T153241Z`) through the core, fed with the section's fixture, its own
  WRITER/ACCEPT lines and its recorded `wall_ns`. **18 of 18 sections reproduced every TRACE, CONTACT, STALL, SUMMARY,
  WRITER and ACCEPT line byte for byte.** With a perfect 10 ms clock, **18 of 18 reproduced every plant field** (TRACE
  without `wall_ns`, CONTACT).
- **Host reds, today's tree** (a throwaway clone, one edit each, `make host-test`):
  - rear footprint edge `x - 600000 < p` (B-T02-05): `host-test: PASS (331 tests)`, so it survives, as Codex reported;
  - front edge `p < x`: **already FAILs** today (`test_fixtures.TestTraceReader.test_reads_stall_and_contact_lines`),
    so it has no "survives" red. The new edge tests catch it directly instead;
  - Codex's B-T02-03 edit (`s->x_um += s->v_um_s / 100 + ((gap > 20000000u && gap < SIM_STALL_NS && s->v_um_s != 0) ?
    1 : 0);`): `host-test: PASS (331 tests)`, so it survives.

## 1. Commits, in order
`make host-test` passes before every commit. Files are staged by explicit path. Each red is shown first, then the
green, both from clean builds. The red outputs go to `docs/evidence/T-02/r39-red.txt`, one section per finding, with
the command and its output.

| # | Content | Finding |
|---|---|---|
| 1 | R39 in `plan.md`, this plan | - (then **stop**) |
| 2 | `features_table.py`: a run whose DONE rc != 0 gives INCONCLUSIVE rows | B-T02-07 |
| 3 | footprint edge tests (core and model), `sim_host footprint`, host mutants h1/h2 | B-T02-05 |
| 4 | wall-free core: rule functions plus wall stamping; source guard; mutant patches regenerated; compile check | B-T02-03 |
| 5 | `tests/host/sim_replay.c` (replay driver: recorded or perfect clock); `s5-plant-check.sh` builds from `git show` | B-T02-03, B-T02-01 |
| 6 | `a6_check.py` rule 9 (replay every section) and the STALL/SUMMARY cross-checks | B-T02-01, B-T02-04 |
| 7 | mutant m15 (patch, Makefile `MUTANTS`, qemu-run pattern, host-test lists); compile check | B-T02-06 |
| - | **U1** `make sim MUTANT=m15` (red, today's S2) | B-T02-06 |
| 8 | S2 checks every live read (design in B-T02-06 below); fixture `s2-early.scn`; a6 learns `S2-early` | B-T02-06 |
| - | **U2-U19** at commit 8 (section 3) | all |
| 9 | evidence: run folders, `mutation.md`, `determinism.md` (B-T02-08 wording), `acceptance-checks.sh`, `report.md` (B-T02-02 open) | B-T02-08, B-T02-02 |

Then **stop** for the lead.

## 2. Each finding: change by file, red, green

### B-T02-07: `features_table.py` and DONE rc (commit 2)
- `host/features_table.py`: in `rows()`, a run whose parsed `DONE rc` is not 0 adds the problem
  `DONE rc=N (expected 0)`. Each of that run's rows becomes INCONCLUSIVE with that detail, and the exit code is 3.
- `tests/host/test_features_table.py`: the test copies the committed T-02 features, secpol and trace runs. In the
  features copy only, it changes `=== CRASHLAB DONE rc=0` to `rc=1`. Expected: the 7 features-profile rows are
  INCONCLUSIVE with that detail, the secpol and trace rows stay PASS, and the exit code is 3. A second test checks
  that the committed T-02 and T-01b feature runs still give 9 PASS rows and exit 0.
- **Red:** the new test against today's script fails (9 PASS, exit 0). **Green:** it passes.

### B-T02-05: footprint edges (commit 3)
- `tests/host/sim_host.c`: a new command, `footprint FILE`. It takes lines `x_um p_um present` and prints
  `in=<0|1> range=<mm>` from `sim_in_footprint()` and `sim_true_range_mm()`.
- `tests/host/test_sim_core.py`, new class `TestFootprintEdges`. The expected values are derived by hand from
  `docs/scenario-format.md` ("Contact", "Lidar") and checked against both the core (`sim_host`) and `sim_model.py`.
  - Function level, at x = 600000 µm, person present:

    | Person p | In the footprint | True range |
    |---|---|---|
    | x (front edge) | in | 0 |
    | x + 1 µm | out | 1 mm |
    | x − 600000 (rear edge) | in | 0 |
    | x − 600001 | out | 10000 |

  - End to end (`sim_host replay`):
    - **Rear edge inside**, Codex's case: robot 600 mm, person 0, appears at tick 0, L 0, `ticks_total=1`. Expected:
      `CONTACT 0 600000 0`, TRACE 0 range 0 and contact 1.
    - **Front edge inside**: robot 600 mm, person 600 mm. Expected: CONTACT at tick 0, range 0.
    - **Rear, 1 µm outside**: robot 600 mm, person 0, appears at tick 1, `accel_mm_s2=10`, accept log `WRITER 0
      open`, `ACCEPT 0 1 1`. Tick 1 gives x = 600001 µm. Expected: no CONTACT, range 10000.
    - **Front, 1 µm outside**: robot 1 mm, person 1 mm, appears at tick 1, accel 10, `ACCEPT 0 1 -1`. Tick 1 gives
      x = 999 µm, so p = x + 1 µm. Expected: no CONTACT, range 1.
- Host-only mutants:
  - `docs/evidence/T-02/mutants/host/h1.patch`: the rear `<`;
  - `docs/evidence/T-02/mutants/host/h2.patch`: the front `p_um < x_um`.

  On every `make host-test`, a test builds `sim_host` against a copy of the headers with each patch applied and
  asserts that the edge tests fail under it. `mutation.md` lists both.
- **Red:** h1 survives today's `make host-test` (a scratch clone, recorded). h2 already fails today (section 0); this
  is recorded too, not hidden. **Green:** in a scratch clone with each patch applied, `make host-test` FAILs because
  of the new edge tests.

### B-T02-03: a wall-free physics and motor step (commits 4 and 5)
- `target/include/sim_core.h`, the smallest structural change:
  - **Rule functions.** The decisions move into `sim_rule_*` functions: tick, lease, physics, contact, lidar
    sample, replay entries, writer open and close, the command precheck, the apply step and the reject. They take no
    wall argument and never read or write a wall field.
  - **Stamping.** Where a rule today writes `now`, it records what to stamp instead: events from index `ev0` on, a
    state change, and the accept time set to now or cleared to 0 (the last action wins).
  - **The wall side.** Two functions do all of it: `sim_note_wall(s, wall)` (gap, `max_lateness_ns`, the STALL
    record, `last_wall_ns`) and `sim_stamp(s, now, ev0)` (`rec[tick].wall_ns`, the events' `t_ns`,
    `last_state_change_ns`, `last_accept_ns`).
  - **The public API keeps its signatures**: `sim_start(s, wall0)`, `sim_tick(s, wall)`, `sim_writer_opened/
    closed(s, now)`, `sim_cmd_precheck(s, n, now)` and `sim_cmd_apply(s, c, now)` become thin wrappers. So
    `target/sim/simd.c` and `tests/host/sim_host.c` don't change, and m11 (a `simd.c` change) still applies.
  - `sim_tick` becomes: `done` check, then `sim_note_wall` (for the tick about to start), then `sim_rule_tick`,
    then `sim_stamp`.
- `tests/host/test_simd_source.py`, a new guard `wall_free_problems()`:
  1. Every `sim_rule_*` function, and every core function it calls (found by scanning call names), has no
     wall-time parameter. Its body, with comments stripped, has no `now`, `wall*`, `gap*`, `*_ns`, `*_NS`, `clock`
     or `time` token.
  2. The wall-side functions and the wrappers touch no plant or motor-rule field (`x_um`, `v_um_s`, `person_um`,
     `contact*`, `commanded_velocity_mm_s`, `last_accepted_seq`, `last_accept_tick`, `state`,
     `writer_connected`, the counters), and the wrappers call only their rule and the stamp.
  3. `sim_tick` calls exactly `sim_note_wall`, `sim_rule_tick` and `sim_stamp`.

  Self-tests: each of these edits must make the guard fail:
  - Codex's edit in either new place: in `sim_tick` using `wall - s->last_wall_ns`, or in `sim_rule_tick` using
    `s->last_wall_ns`;
  - a `now` parameter added to a rule;
  - m10's regenerated patch (the canonical wall-time mutant). Every other mutant patch must leave the guard passing.
- **Behaviour unchanged**, shown before commit 4:
  - The existing host tests (core against `sim_model.py`) still pass.
  - Every simd section of every committed T-02 sim run (18 runs) is replayed with its recorded walls through the old
    core (`git show 7f579c5`) and the new one. The outputs must be byte-identical. This uses commit 5's driver; it is
    run before commit 4 is made, and its output is saved.
  - The target reruns (section 3).
- **Mutant patches** (`docs/evidence/T-02/mutants/mN.patch`): a patch is regenerated with the same meaning when
  `patch --dry-run --fuzz=0` no longer applies it to the new core. The final list comes from that dry run and is
  recorded.
  - Expected to need regenerating: m1 (lease rule), m2 (reject renews the lease: it now marks the accept stamp
    instead of writing `now`), m3 (seq check), m5 and m7 (precheck), m8 (lidar sample), m10 (the wall-time lease now
    reads `s->last_wall_ns - s->st.last_accept_ns`, which `sim_note_wall` sets to this tick's wall before the rule
    runs; the comparison is the same as today's), m12 (the STALL condition moves into `sim_note_wall`), m13 and m14
    (the L3 lines in the open rule).
  - Expected unchanged: m4 and m6 (`sim_writer_can_open`), m9 (`sim_next_velocity`), m11 (`simd.c`).
  - **"Same meaning" is shown mechanically on the host.** For each `sim_core.h` mutant, the old patch on the old core
    and the new patch on the new core must give byte-identical output over:
    - every fixture replay;
    - every recorded section, with its recorded walls;
    - `sim_host` scripts that reach each mutant's rule: a second open while OK and while EXPIRED, commands after
      EXPIRED including 11 bytes, a stale seq, a reject then ticks, a reopen after an accept, and late ticks for
      m10/m12.

    The output goes to `mutant-equivalence.txt`. The compile check covers simd under every patch.
- `docs/evidence/T-02/s5-plant-check.sh` (commit 5) builds only from git objects:
  - the headers: `git show <run commit>:target/include/<each header>`;
  - the driver: `git show <run commit>:tests/host/sim_host.c`;
  - the mutant patch: `git show <run commit>:docs/evidence/T-02/mutants/mN.patch`.

  It prints the sha256 of every file it compiles and checks each against its blob at the run commit. A host test runs
  it in a scratch repo with an uncommitted header edit.
- **Red:** Codex's edit on today's core survives `make host-test` (section 0, recorded). Codex's working-tree edit
  makes today's `s5-plant-check.sh` compile the edited header while it prints `core=unpatched` and EQUAL (a scratch
  clone, recorded). **Green:** after commit 4, the adapted edit FAILs `make host-test` (the guard), in a clean
  scratch clone. After commit 5, the script compiles the run commit's blobs, so the working-tree edit changes
  nothing; the host test passes.

### B-T02-01: a6 rule 9, replaying every section (commits 5 and 6)
- `tests/host/sim_replay.c` (commit 5): `sim_replay SCENARIO LOG [WALLS]`. It replays through the core in replay
  mode, with the walls from WALLS (one `wall_ns` per tick) or a perfect 10 ms clock, and prints the section.
  - It uses only API that every T-02 core since `c500dd0` has (`sim_scenario_parse`, `sim_replay_parse`, `sim_init`,
    `sim_start`, `sim_tick`, `sim_print_head`, `sim_print_trace`, `sim_exit_code`), so it compiles against a run
    commit's headers.
  - A host test compiles it against the headers of `2eaa949`, `7f579c5` and HEAD.
- `host/a6_check.py`, rule 9 (sim acceptance runs). For each simd section:
  - **Scenario:** `git show <run commit>:target/tests/fixtures/<SCENARIO file=>`. Its sha256 must equal the SCENARIO
    line's and the manifest's.
  - **Accept log:** the section's own WRITER/ACCEPT lines. For replay sections they must also equal the replay
    source: the fixture's non-comment lines, or S4-live's lines for S4-live-replay. This closes Codex's "the replay
    header hash does not authenticate the printed ACCEPT lines".
  - **Core and driver:** the run commit's headers (`git show`) and `git show HEAD:tests/host/sim_replay.c`, built
    once per commit in a temporary folder. a6 then needs `gcc` and `git`, both host only.
  - **(a) With the recorded `wall_ns`:** every TRACE line (all 12 fields) and every CONTACT, STALL and SUMMARY line
    must equal the run's, in order.
  - **(b) With a perfect clock:** TRACE without `wall_ns`, and CONTACT, must equal the run's.
- **Red:** Codex's forged copy of `sim-20261112T162255Z` (TRACE 100's `x_um` 484000 -> 123456789 in both S4
  replays, nothing else changed) gives `A6 PASS` today, so the new test fails. **Green:** `A6 FAIL`, naming rule 9
  and `simd.S4-replay1`/`S4-replay2` TRACE 100. Both committed acceptance runs still pass, as the probe in section 0
  shows.
- **Not closed by rule 9, and stated in the report:** rule 9 checks consistency, not authenticity. A forger who
  changes a live section's ACCEPT lines and its TRACE together still produces a self-consistent section.
  Authenticating `serial.log` would need the raw log or a target-side signature. It goes with B-T02-02 to T-03.

### B-T02-04: STALL and SUMMARY cross-checks (commit 6)
These checks are in Python, independent of the core (`host/a6_check.py`):
- **STALL lines** (acceptance runs):
  - each matches `^STALL (\d+) (\d+)\.(\d{3})$`, with a tick from 1 to `ticks_total`;
  - its value equals that tick's TRACE gap, formatted as the core formats it (ms, three decimals, truncated);
  - there is **exactly one STALL per TRACE gap over 30 ms** (`SIM_STALL_NS`, strictly greater), and none elsewhere.
- **SUMMARY** (format, every sim run): exactly the nine keys in order, each of its type: integers; `contact` is a tick
  or `none`; `max_lateness_ns` is a signed integer; `complete` is 0 or 1. The counts must equal the lines (as today).
- **Recomputed, then compared with SUMMARY** (acceptance runs):
  - `max_lateness_ns` = the maximum over k >= 1 of (max(wall_k − wall_{k−1}, 0) − 10 ms);
  - `contact` = the first TRACE tick with contact = 1, which must also carry the CONTACT line.
- The semantic checks apply to acceptance runs only: m12 has no STALL lines by design, and a mutant run is record
  only. Mutant runs keep the format checks.
- **Red:** both of Codex's copies give 0 problems today:
  - copy 1: S6's walls shifted from tick 64 on, and `STALL 64 252.731` kept;
  - copy 2: `STALL 64 nan`, with non-numeric `contact` and `max_lateness_ns`.

  **Green:** copy 1 gets "STALL 64 252.731 but the TRACE gap at tick 64 is 10.000 ms" and a `max_lateness_ns`
  mismatch (rule 9 also catches it). Copy 2 gets the malformed STALL line and the malformed SUMMARY fields.

### B-T02-06: early lidar reads (commits 7 and 8)
- **m15** (commit 7): `docs/evidence/T-02/mutants/m15.patch` adds `r.valid = 1;` right after `sim_lidar_read(&S, &r);`
  in `lidar_read()` (`target/sim/simd.c`).
  - The mutant list gains m15: Makefile `MUTANTS`, and qemu-run.sh `sim-m[1-9]|sim-m1[0-5]`.
  - `test_mutants.py` and `test_qemu_run.py`: the list gains m15, and the "unknown mutant" example moves to m16.
  - The compile check covers simd under m15.
- **Red:** U1 `make sim MUTANT=m15` with today's S2. Expected to survive: S2's asserted reads are all at
  `measured_tick >= 63`, and its early read checks only magic, version and reserved.
- **The S2 design** (commit 8; `target/tests/sim_test.c` changes only in S2):
  1. **Every read is checked against contract v2's rule.** That covers the early 64-byte read and every read in the
     loop, not only the 20 kept. Each read is bracketed by simd's status `tick`, read just before (t0) and just after
     (t1).
     - `valid` must be 0 or 1.
     - `valid` 0 needs `measured_tick` 0, range 10000 and t0 < L.
     - `valid` 1 needs t1 >= L, t0 − L <= `measured_tick` <= t1 − L, and a range equal to the trace's true range at
       `measured_tick`.
  2. **Early-phase coverage that doesn't depend on TCG timing.** s2.scn's invalid phase is L = 3 ticks (30 ms), and
     whether a read lands in it is luck.
     - A new fixture, `target/tests/fixtures/s2-early.scn` (added; no existing fixture changes): L = 50 (the format's
       maximum), `ticks_total` 120, no person, no writer.
     - S2 also runs simd on it (label `S2-early`) and reads from the first moment the device exists until the run
       ends. Every read is checked by (1).
     - S2 needs at least one read with t1 < 50 and one with t0 >= 50; otherwise it is INCONCLUSIVE. This adds about
       1.3 s.
  3. S2's existing checks stay as they are.

  **Consequences:**
  - a tenth simd section. In a6, `SIM_SECTIONS` gains `S2-early` and the fixture list grows from 13 to 14, both only
    for runs whose commit contains `target/tests/fixtures/s2-early.scn` (`git cat-file -e`), so the historical
    acceptance runs keep their nine sections;
  - rule 9 replays `S2-early` too;
  - `test_fixtures.py`: the new fixture parses, and the core equals the model on it;
  - the image stages it automatically (the Makefile stages every fixture).
- **Alternative, if the lead prefers no new fixture:** (1) only, on s2.scn, with an early read required. Then S2 is
  INCONCLUSIVE whenever the first read misses the 30 ms window, which would be a stop (R34/R38). I recommend the
  fixture.
- **Green:** U2 `make sim MUTANT=m15` FAILs S2 (early reads with `valid=1` and t1 < L). U3 `make sim` passes S2.

### B-T02-08: the wording in `determinism.md` (commit 9)
- Result 4 becomes: "one check on the target (sim_test) and two on the host (a6's S4 rule, and acceptance-checks.sh
  comparing `trace-hashes` output), both host checks reading the same committed `serial.log`". Rule 9 is named as a
  third host computation, from the scenario and the accept log, which reads that same file.
- Stricter wording in `host/evidence.py`: `trace-hashes`' last line says `markers clean` instead of `all clean`; it
  checks markers only, as Codex notes. Its exit code is unchanged, and `acceptance-checks.sh` reads only the exit code.

### B-T02-02: open for T-03 (no change in T-02)
Recorded in `plan.md` (R39 notes) and in `report.md`'s open items, for T-03's isolation (R35). Both windows Codex
names:
1. a guest process replaces `out/<label>.trace` before sim_test's `trace_load()` reads it;
2. a guest process replaces it after that read and before `autorun.sh` cats `out/*.trace` to the serial log.

In both, the host receives a section that simd did not write. The authenticity limit of rule 9 goes with this item.

## 3. Unsandboxed commands (one approved prompt each, R1)
Each is wrapped as `timeout --kill-after=30 1500 make ... > build/console/<name>.txt 2>&1`, with free disk and memory
recorded first and the console output copied into the run folder (`$HOME` replaced by `~`). The time estimate is from
R34: runs 3-16 started 1.77 min apart on average (`build/console/t02-r03-pre.txt` .. `t02-r16-pre.txt`).

| # | Command | At | Expected | Time (estimate) |
|---|---|---|---|---|
| U1 | `make sim MUTANT=m15` | commit 7 (today's S2) | m15 survives (no FAIL from the change; a timing-only S5 FAIL would still be reported as FAIL, R38) | ~2 min |
| U2 | `make sim MUTANT=m15` | commit 8 | S2 FAIL | ~2 min |
| U3 | `make sim` | commit 8 | COMPLETE, 21/21 PASS, a6 rules 8 and 9 PASS | ~2 min |
| U4-U17 | `make sim MUTANT=m1` .. `m14` | commit 8 | each makes at least one test FAIL (the new core changes every mutant's simd) | 14 × ~1.8 min ≈ 25 min |
| U18 | `make target` | commit 8 | 14 programs | ~20 s |
| U19 | `make -C build/clone2 target` (the clone fast-forwarded to commit 8, local) | commit 8 | identical to U18 (L2 for the new simd) | ~20 s |

**Total ≈ 33 min, one after another.**
- **Not forced:** `features`, `secpol`, `trace` and `boot-test`. The sources of fc_* and hello and the flags don't
  change, and with the path map their binaries should equal the R34 runs' bytes. U18's hashes are compared with those
  runs' manifests in the sandbox. If any differs, those four runs are needed (about 6 min more), and I stop and ask.
- **Minimum, if the lead rules the old m1-m14 evidence still stands:** U1-U3 and U18-U19, about 7 min. I recommend the
  full set, because every mutant's simd binary changes with the core.
- **Stop rules** as in R34/R38: stop and report, with no rerun and no fix, if U1 is not the expected red, if any run
  times out or is not COMPLETE, if S5 or S6 FAIL on U3 (a timing-only S5 FAIL stays FAIL, R38 a), if a mutant makes
  no test FAIL, or if U18 and U19 differ.

## 4. What changes in expected outputs, and why (nothing weakened)
- **`features_table`:** a DONE rc of 1 now gives INCONCLUSIVE, which is stricter. The committed feature runs are
  unchanged.
- **Mutant lists:** m15 added, and the "unknown" example moves to m16. The same assertions.
- **a6:** rule 9, the STALL/SUMMARY checks and the `S2-early` section for runs at or after commit 8, all stricter.
  The fixture list is 14 for those runs.
- **`trace-hashes`:** the wording of its last line changes.
- **Regenerated mutant patches:** the same meaning, shown in `mutant-equivalence.txt`.
- **No threshold, existing fixture or existing test assertion changes.** The host test count rises from 331.

## 5. Questions for the lead
1. **S2 early reads:** the new fixture `s2-early.scn` (recommended), or the in-place check on s2.scn, which carries
   the risk of an INCONCLUSIVE stop?
2. **Rerun scope:** all of U1-U19 (recommended), or the minimum?
3. **Rule 9's driver:** `git show HEAD:tests/host/sim_replay.c`, compiled against the run commit's headers. It can't
   come from the run commit, because no T-02 run commit has it. Accepted?
4. **B-T02-04's semantic checks** apply to acceptance runs only, and the format checks to all sim runs (m12 has no
   STALL lines by design). Accepted?
