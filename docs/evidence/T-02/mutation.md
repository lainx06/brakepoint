# T-02 mutation runs (acceptance A3; R13, R16, R20, R34, R36-R40)

Each mutant is a one-place change of simd, `docs/evidence/T-02/mutants/mN.patch`: m11 and m15 change
`target/sim/simd.c`, the others `target/include/sim_core.h` (each run's `mutant_src_blob` line). m1-m7 keep their
T-01/T-01b meaning, rewritten for simd; m8-m10 are new; m11-m13 take out the M-02, M-01 and L3 fixes (plan section 5,
R32 Q10); m14 takes out half of L3 (R36); m15 makes the live lidar always say valid (Codex finding B-T02-06, R39).
Each run is `make sim MUTANT=mN`, outside the sandbox, one approved command per run. Each build is clean: `make target`
removes `build/target` and `build/mutants` and patches a fresh copy of `target/` in `build/mutants/mN/` (checked equal
to HEAD before the patch, R16); `make image` removes `build/image`. The mutant id comes from the build stamp (R20). Rule
(R13): each mutant must make at least one test FAIL.

## The card's code: m1-m15 at `41c8e3d` (R39 U2, U4-U17)
`41c8e3d` has the wall-free core (B-T02-03), the changed T10/T11 (R36) and the new S2 (B-T02-06). The unmutated run
at the same commit is `runs/sim-20261112T184819Z` (U3): 21/21 PASS, `DONE rc=0`, A6 PASS (rules 1-10), `simd`
`a6429a799ff8`.

| Mutant | Change | Caught by (FAIL) | INCONCLUSIVE | Pass / fail / inconclusive | Run | `simd` SHA-256 (prefix) |
|---|---|---|---|---|---|---|
| m1 | no lease expiry | T05, T07, T08, T09, T10, T13, T14, S1, S6 | S4, S5 | 10 / 9 / 2 | `runs/sim-m1-20261112T185009Z` | `1c33a8690554` |
| m2 | a rejected command renews the lease | T05 | - | 20 / 1 / 0 | `runs/sim-m2-20261112T185223Z` | `66232a688d91` |
| m3 | seq check off | T04, T05, T14, S4 | - | 17 / 4 / 0 | `runs/sim-m3-20261112T185406Z` | `318b3fdaee1a` |
| m4 | a second writer is admitted | T06, T09 | - | 19 / 2 / 0 | `runs/sim-m4-20261112T185552Z` | `0d4dcf511bf0` |
| m5 | no latch: a valid command on an EXPIRED connection is accepted | T08, T13, S4 | - | 18 / 3 / 0 | `runs/sim-m5-20261112T185737Z` | `9bfe6a55fdd6` |
| m6 | a second writer is admitted while the first is OK | T06 | - | 20 / 1 / 0 | `runs/sim-m6-20261112T185922Z` | `2abe67f680f6` |
| m7 | an uncounted ETIMEDOUT for a malformed write on an EXPIRED connection | T08 | - | 20 / 1 / 0 | `runs/sim-m7-20261112T190109Z` | `3a4c1b186e48` |
| m8 | lidar latency off by one | S2 | - | 20 / 1 / 0 | `runs/sim-m8-20261112T190254Z` | `74344cc0903f` |
| m9 | brake limit ignored (instant stop) | S1, S6 | - | 19 / 2 / 0 | `runs/sim-m9-20261112T190445Z` | `7753a386ab63` |
| m10 | lease counted in wall time | T05, T07, T08, T09, T10, T13, T14, S1, S4, S5, S6 | - | 10 / 11 / 0 | `runs/sim-m10-20261112T190643Z` | `261c5cbd4ad7` |
| m11 | channel without `_NTO_CHF_FIXED_PRIORITY` (M-02 red) | T01, S5 | - | 19 / 2 / 0 | `runs/sim-m11-20261112T190840Z` | `3b7ee5d10f71` |
| m12 | no STALL records (M-01 red) | S6 | - | 20 / 1 / 0 | `runs/sim-m12-20261112T191031Z` | `bc85cc46d251` |
| m13 | L3 undone: an open keeps both lease fields | T10, T11 | - | 19 / 2 / 0 | `runs/sim-m13-20261112T191222Z` | `47538c2e84ce` |
| m14 | half of L3 undone: an open keeps `last_accept_tick` | T10, T11 | - | 19 / 2 / 0 | `runs/sim-m14-20261112T191411Z` | `e22e493d98af` |
| m15 | the live lidar always says valid | S2 | - | 20 / 1 / 0 | `runs/sim-m15-20261112T184609Z` | `00ecaa5402cf` |

Result: **15 of 15 mutants caught by the card's code**, each by the same tests as in its earlier run (m1-m13 at
`2eaa949`, m14 at `7f579c5`, below), plus m8's S2, which now also fails the new per-read check (274 reads break the
rule). This closes the UNVERIFIED item of `report.md` at `a6943b9` (m1-m12 with the new sim_test): they were re-run.
m1's S4 and S5 are INCONCLUSIVE as at `2eaa949` (S5: `prio_break` setup failed with errno 2; the ENOENT reading is
UNVERIFIED, R36). m10's S4 now reports `two_replays_differ` (at `2eaa949`: `live_and_its_replay_differ`): the
wall-time lease makes the outcome depend on timing either way. Every run is `status=COMPLETE`, `check-run` PASS, and
`a6_check.py` gives `A6 PASS ... (mutant mN, record only)` (rules 1-7 and rule 10's format checks;
`acceptance-checks.txt`).

### The regenerated patches (B-T02-03)
The wall-free core changed the code ten patches touch. A fuzz-0 dry run (`patch --dry-run --fuzz=0`) decided which:
m1, m2, m3, m5, m7, m8, m10, m12, m13, m14 were regenerated with the same meaning; m4, m6, m9, m11 apply unchanged.
Two change form: m2 renews the lease as an accept does (`last_accept_tick`, and `last_accept_ns` through the stamp);
m10's wall-time lease reads `s->last_wall_ns - s->st.last_accept_ns`, which `sim_note_wall()` sets to this tick's wall
before the rules run. "The same meaning" is shown on the host in `mutant-equivalence.txt`: for each of the 13
`sim_core.h` mutants, the old patch on the old core and the new patch on the new core give identical output over 729
cases (every section of the 18 sim runs then committed, with recorded walls and a perfect clock; the fixtures; 400
random motor scripts). On the target, every mutant is caught by the same tests as before (table above). m10 is the
only mutant whose patched core fails the wall-free source guard (`test_simd_source.py`), as it must.

### Host-only mutants (B-T02-05)
`docs/evidence/T-02/mutants/host/`: never built for the target; every `make host-test` builds `sim_host` against each
and requires the footprint edge tests to catch it (`test_sim_core.TestFootprintEdges.test_host_mutants_are_caught`).

| Mutant | Change | Before the edge tests (`a288d60`) | With them (`2be857b` on) |
|---|---|---|---|
| h1 | the footprint's rear edge excluded (`x - 600 mm < p`) | survives `make host-test` (PASS, 334) | FAILs `make host-test` (`TestFootprintEdges.test_core`) |
| h2 | the front edge excluded (`p < x`) | already FAILs it, through `test_fixtures.TestTraceReader` (no survive-red) | FAILs it (also `TestFootprintEdges`) |

From `r39-red.txt` and `r39-green.txt`, both from clean clones.

### m15 red and green (B-T02-06)
- **Red**, U1: `runs/sim-m15-20261112T183956Z`, at `d7e6795` (S2 as it was): 21/21 PASS, so m15 survives. S2's asserted
  reads were all valid ticks >= 63, and its early read checked only magic, version and reserved.
- **Green**, U2: `runs/sim-m15-20261112T184609Z`, at `41c8e3d`: `TEST S2 FAIL ... s2_reads_breaking_the_validity_rule=10
  first=valid_reading_before_tick_L(valid=1 measured_tick=0 range=10000 ticks=0..0) ...
  s2_early_reads_breaking_the_validity_rule=165`. Only S2 fails.
- The same `simd` bytes red and green (`00ecaa5402cf`): only sim_test and the fixtures changed between them.

## Earlier rounds (each at its commit; kept as evidence)
Per run: m1-m13 at `2eaa949` (the L2 commit; R34 runs 3-15), m14 red at `1091bea` and green at `7f579c5` (R36, R37),
and m13 again at `d3d1539` with the changed T10/T11 (R38; `target/` as at `7f579c5`).

The unmutated reference runs are `runs/sim-20261112T153241Z` (R34 run 16, at `2eaa949`) and
`runs/sim-20261112T162255Z` (R37, at `7f579c5`, with the changed T10/T11): both 21/21 PASS, `DONE rc=0`.

| Mutant | Change | Expected to FAIL (review.md) | Caught by (FAIL) | INCONCLUSIVE | Pass / fail / inconclusive | Run | `simd` SHA-256 (prefix) |
|---|---|---|---|---|---|---|---|
| m1 | no lease expiry | T05, T07, T08-T10, T13, T14, S1, S5 | T05, T07, T08, T09, T10, T13, T14, S1, S6 | S4, S5 | 10 / 9 / 2 | `runs/sim-m1-20261112T150937Z` | `c5e6c7f7b5b0` |
| m2 | a rejected command renews the lease | T05 | T05 | - | 20 / 1 / 0 | `runs/sim-m2-20261112T151145Z` | `d6e7bc4a4764` |
| m3 | seq check off | T04 | T04, T05, T14, S4 | - | 17 / 4 / 0 | `runs/sim-m3-20261112T151327Z` | `089efad73e5e` |
| m4 | a second writer is admitted | T06, T09 | T06, T09 | - | 19 / 2 / 0 | `runs/sim-m4-20261112T151509Z` | `b5602ba8cee4` |
| m5 | no latch: a valid command on an EXPIRED connection is accepted | T08, T13 | T08, T13, S4 | - | 18 / 3 / 0 | `runs/sim-m5-20261112T151652Z` | `d8f4b49a3632` |
| m6 | a second writer is admitted while the first is OK | T06 | T06 | - | 20 / 1 / 0 | `runs/sim-m6-20261112T151839Z` | `d7d5235026c8` |
| m7 | an uncounted ETIMEDOUT for a malformed write on an EXPIRED connection | T08 | T08 | - | 20 / 1 / 0 | `runs/sim-m7-20261112T152020Z` | `edda19dce813` |
| m8 | lidar latency off by one | S2 | S2 | - | 20 / 1 / 0 | `runs/sim-m8-20261112T152200Z` | `abacbe5129d2` |
| m9 | brake limit ignored (instant stop) | S1, S6 | S1, S6 | - | 19 / 2 / 0 | `runs/sim-m9-20261112T152344Z` | `a17a5086b417` |
| m10 | lease counted in wall time | T07, S6 | T05, T07, T08, T09, T10, T13, T14, S1, S4, S5, S6 | - | 10 / 11 / 0 | `runs/sim-m10-20261112T152532Z` | `adf65b037d13` |
| m11 | channel without `_NTO_CHF_FIXED_PRIORITY` (M-02 red) | T01, S5 | T01, S5 | - | 19 / 2 / 0 | `runs/sim-m11-20261112T152718Z` | `dfcdee4115c3` |
| m12 | no STALL records (M-01 red) | S6 | S6 | - | 20 / 1 / 0 | `runs/sim-m12-20261112T152906Z` | `eac6badb88de` |
| m13 | L3 undone: an open keeps the previous writer's lease fields | T10, T11 | T10, T11 | - | 19 / 2 / 0 | `runs/sim-m13-20261112T153052Z` | `4a0a73c20752` |
| m13 (again, R38) | as above, with the changed T10/T11 | T10, T11 (R38) | T10, T11 | - | 19 / 2 / 0 | `runs/sim-m13-20261112T165222Z` (`d3d1539`) | `4a0a73c20752` |
| m14 | half of L3 undone: an open resets `last_accept_ns` but keeps `last_accept_tick` | T10 or T11 (R36, with the changed T10/T11) | T10, T11 | - | 19 / 2 / 0 | `runs/sim-m14-20261112T162108Z` (green, `7f579c5`) | `cd5e31ed6a5a` |

Result then: **14 of 14 mutants caught**: m1-m13 by the suite at `2eaa949`, m14 by the suite at `7f579c5`, and m13
again by the suite at `d3d1539` (the changed T10/T11, R38). m14 needed the R36 change to T10 and T11; before it, T10 and
T11 passed under m14 (red run below). (m1-m12 with the new sim_test were UNVERIFIED then; R39 re-ran them, above.)
Every run is
`status=COMPLETE`, with its dump check OK
(the guest ran exactly the binaries in its manifest), the image copies and the QEMU binary unchanged after the run, and
`evidence.py check-run` PASS (0 problems). `a6_check.py` gives `A6 PASS ... (mutant mN, record only)` for each; all from
`acceptance-checks.sh` (output in `acceptance-checks.txt`, section A3). The unmutated `simd` is `03d5a264edb9`.

## Red and green for the carried fixes (plan section 8)
| Item | Red (mutant run) | Green (`runs/sim-20261112T153241Z`) |
|---|---|---|
| M-02 (fixed priority) | m11: `TEST T01 FAIL valid_command_accepted write_prio=10(expected 40: fixed priority, R31c)`; S5 FAIL, `PRIO_BREAK result=BAD` (all 11 attempts `write_prio=10`) | T01 PASS; S5 PASS; `PRIO_BREAK result=no-repro` (all 11 attempts `ticks=10 write_prio=40`) |
| M-01 (stall shows) | m12: `TEST S6 FAIL ... no_STALL_line_covering_the_251841636_ns_stop(stalls=0)` | S6 PASS: `STALL 63 261.863`, `min_gap_after_stall_ms=9.538` |
| L3 (open resets the lease fields) | m13: `TEST T10 FAIL recovery_by_reopen after_reopen accept_ns=49583299340 accept_tick=0(L3: 0)`; T11 the same. m14 (tick field alone): T10, T11 PASS at `1091bea` (the gap), FAIL at `7f579c5` (below) | T10, T11 PASS in both sim runs |

## Notes (each from the run's `serial.log`)
- **m1, S5 came out INCONCLUSIVE, not FAIL as review.md expected.** prio_break's first four attempts were BAD (no
  EXPIRED: `state=1 ... ticks=0`), each taking about 225 ticks (`accept_tick=2, 228, 453, 679`); the fifth gave
  `PRIO_BREAK delay_ns=1000 setup_failed open_or_sem_errno=2`, so sim_test reported `TEST S5 INCONCLUSIVE
  fixed_priority_under_load prio_break_rc=2(setup failed)`. errno 2 is ENOENT, which fits S5's 900-tick simd having
  ended by then; that reading is UNVERIFIED. S4 was INCONCLUSIVE too (`live_send_after_lease_errno=0(expected
  ETIMEDOUT) ... live_run_covers_too_little`): with no expiry the live run can't cover its EXPIRED phase. m1 is caught
  by 9 FAILs either way, and S6 FAILs as well (`state_at_+9=OK at_+10=OK(expected OK, EXPIRED)`).
- **m11's red is the handler's priority, not a broken lease.** Under m11 every prio_break lease still expired at
  exactly +10 ticks (`ticks=10`); prio_break is BAD only on `write_prio=10`. With the tick-counted lease (R31a), the
  write running at the client's priority doesn't stretch the lease in these runs; T01's and S5's priority checks are
  what catch it.
- **m13 is caught through `last_accept_ns` only.** In T10 and T11 the reopened connection still carried the previous
  writer's `last_accept_ns` (49583299340 in T10); `last_accept_tick` read 0, the same as the reset value, so this run
  doesn't tell the two apart on the tick field. Closed in this card (R36): mutant m14 and the T10/T11 change, below.
  With the changed T10/T11 (R38, `runs/sim-m13-20261112T165222Z`, the same `simd` bytes as the run above) both kept
  fields show: `TEST T10 FAIL recovery_by_reopen after_reopen accept_ns=50637097922 accept_tick=1(L3: 0)
  previous_writer accept_ns=50637097922 accept_tick=1`, and T11 the same.
- Mutants caught by more tests than expected: m3 (T05, T14, S4: they also send stale sequence numbers), m5 (S4: its live
  writer sends after the lease), m10 (every test that checks expiry at exactly +10 ticks, plus S4: the live run and its
  replay differ, `determinism.md`).
- `sim_test`'s SHA-256 differs in each mutant run (for example `2ec9f0581389` for m1, `ad5b8f1d1798` unmutated): a
  mutant build compiles from `build/mutants/mN/target`, and that relative path lands in the debug info (the path map
  only replaces the checkout's absolute path with `.`). The unmutated `sim_test` equals R34 runs 21 and 22
  (`second-clone.md`).
- Timing figures in these runs are in emulation (QEMU TCG), under the assumptions listed in `report.md`.

## m14 (R36): half of L3 undone
m14 (`mutants/m14.patch`) removes only `s->st.last_accept_tick = 0;` from `sim_writer_opened()`: a new writer's open
resets `last_accept_ns` but keeps the previous writer's `last_accept_tick`. It is the gap the m13 note above found.

**Red** (R36 5b, the current sim_test): `runs/sim-m14-20261112T161128Z`, `make sim MUTANT=m14` at `1091bea`,
`status=COMPLETE`, `check-run` PASS, `simd` built as m14. `TESTS total=21 pass=20 fail=1 inconclusive=0`.
- **T10 and T11 PASS**: as expected, the current tests don't see m14. The previous writer's last accept is at tick 0,
  so a `last_accept_tick` that was kept reads the same as one that was reset.
- **The one FAIL is S5, on timing, and not what R36 expected** ("m14 survives (no FAIL)"): `TEST S5 FAIL
  fixed_priority_under_load ticks_later_than_5ms=1 10_tick_windows_over_105ms=1 max_lateness_us=7718
  max_window_us=107792 leases_checked=11`. `PRIO_BREAK result=no-repro`.
- In S5's trace, tick 494 started 17.718 ms after tick 493 (7.718 ms late), and the 10-tick window ending there is
  107.793 ms (`s5-timing.txt`, recomputed from the committed trace; it agrees with sim_test's figures). At that point
  the motor had been DISCONNECTED since tick 283; the last writer open in S5 was at tick 258. So the code m14 changes
  (`sim_writer_opened()`) did not run in the 200 ticks before the late tick. The next tick (495) came 2.2 ms later,
  back on the 10 ms grid (R33b).
- Across the 15 sim runs up to this one, S5's longest tick gap was 10.786 to 13.476 ms in the other 14 and 17.718 ms
  in this one (`s5-timing.txt`). (Correction, R37 evidence commit: this line first said "16 sim runs ... the other 15";
  `s5-timing.txt` lists 15 runs. The miscount went into the report to the lead and into R37's "now 1 of 16".) Reading:
  a single emulation timing spike, not an effect of m14. That reading is UNVERIFIED; nothing on the host was recorded
  at that moment. After R37's two runs: 1 of 17 sim runs over S5's limits, and 0 of the 2 unmutated ones
  (`acceptance-checks.txt`, "S5 timing across every sim run").
- The late tick changed no plant field: replaying this run's own S5 accept log through the m14 core with a perfect
  clock gives the same 901 TRACE lines without `wall_ns` (`s5-plant-check.txt`: `EQUAL sim-m14-20261112T161128Z`,
  plant sha256 `3ee826541b3045d3`). The robot was standing still at that tick (v = 0, DISCONNECTED), so this one late
  tick could only have shown up through the motor state, and it didn't.
- m14 is therefore **not counted as caught** by this run: its only FAIL doesn't come from the change. The run stays
  as the red evidence for T10/T11.

R37 ruled that this run stands as the red and that its S5 FAIL is not a catch.

**The change** (R36 5c, commit `7f579c5`, stricter only): T10 and T11 first wait until simd's tick is >= 1, read the
previous writer's `last_accept_ns` and `last_accept_tick` while its connection is EXPIRED (T10) or OK (T11), need both
nonzero (otherwise INCONCLUSIVE), and after the reopen need both 0, as before.

**Green** (R36 5d): `runs/sim-m14-20261112T162108Z`, `make sim MUTANT=m14` at `7f579c5`, `status=COMPLETE`,
`check-run` PASS. `TESTS total=21 pass=19 fail=2 inconclusive=0`:
- `TEST T10 FAIL recovery_by_reopen after_reopen accept_ns=0 accept_tick=1(L3: 0) previous_writer
  accept_ns=50179102565 accept_tick=1`
- `TEST T11 FAIL writer_close_disconnected after_reopen accept_ns=0 accept_tick=1(L3: 0) previous_writer
  accept_ns=50322887134 accept_tick=1`

The reopen reset `last_accept_ns` and kept the previous writer's tick 1: m14 caught. S5 PASS in this run
(`max_lateness_us=1978 max_window_us=102070`). **The same `simd` bytes red and green** (`cd5e31ed6a5a…` in both
manifests): only `sim_test` changed between them, so the T10/T11 change is what turned survive into caught. The
unmutated run at the same commit (`runs/sim-20261112T162255Z`) passes T10 and T11, so the changed tests accept the
fixed motor.
