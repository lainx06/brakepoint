## T-02 report

`simd`: the simulated world on deterministic 10 ms ticks, integer physics, motor contract v2 (`/dev/sim/motor`), the
lidar (`/dev/sim/lidar`), the plant trace and accept log, replay; `sim_test` (T00-T14 ported, S1-S6); mutants m1-m14;
the carried items (L2, locks, runs per card). Builder: Opus 5.5 / xhigh. Rulings R32-R38 are in `plan.md`; R38
accepted this report (A1-A7).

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
| T10/T11 change `7f579c5`; `make sim MUTANT=m14` | 0 | COMPLETE; T10, T11 FAIL: m14 caught |
| `make sim` (`7f579c5`) | 0 | COMPLETE, 21/21 PASS, `DONE rc=0` |
| R38 `d3d1539`; `make sim MUTANT=m13` (the changed T10/T11) | 0 | COMPLETE; T10, T11 FAIL: m13 caught |
| `docs/evidence/T-02/acceptance-checks.sh` (sandbox, after the R38 run) | 0 | 106 CHECK PASS, 0 FAIL (`acceptance-checks.txt`) |

`make` exits 0 when the run itself completed; test results are in each run's `serial.log` (`TESTS` and `DONE rc` lines).

Acceptance:
- **A1 PASS**: `python3 -I host/a6_check.py docs/evidence/T-02/runs` -> `A6 PASS run=sim-20261112T162255Z (acceptance)`
  and `A6 PASS run=sim-20261112T153241Z (acceptance)`, `A6 PASS (18 run(s) checked, 0 failed)`. The card's run is
  `runs/sim-20261112T162255Z` (`make sim` at `7f579c5`): `status=COMPLETE`, `TESTS total=21 pass=21 fail=0
  inconclusive=0`, `=== CRASHLAB DONE rc=0`. The R34 run at `2eaa949` gives the same and stays as evidence.
  - S5: `TEST S5 PASS fixed_priority_under_load max_lateness_us=752 max_window_us=100754 leases_checked=11`,
    `PRIO_BREAK result=no-repro` (all 11 attempts `ticks=10 write_prio=40`).
  - S6: `TEST S6 PASS stalled_simd_shows_and_moves_nothing min_gap_after_stall_ms=9.757 stop_ms=252.474 stall_tick=64
    stall_ms=252.731 stalls=1 last_accept_tick=63`.
  - T10/T11 (changed in R36): `TEST T10 PASS recovery_by_reopen`, `TEST T11 PASS writer_close_disconnected`.
- **A2 PASS**: `python3 -I host/evidence.py trace-hashes docs/evidence/T-02/runs/sim-20261112T162255Z` ->
  `trace-hashes: 9 simd section(s), all clean`; `S4-replay1` = `S4-replay2` (plant `6b0ff5df68d3b1f3…`, accept log
  `67471006843a4656…`); `S4-live` = `S4-live-replay` (plant `9975185488c4b298…`, accept log `77b6f1c97dd71d79…`).
  The same holds in the R34 run, and the replays' plant hash is equal across both runs. `determinism.md`.
- **A3 PASS**: every mutant makes at least one test FAIL; `mutation.md`. m1-m10 as the card asks (m8-m10 red by the
  mutant itself), plus m11-m13 (red for M-02, M-01, L3; R32 Q10) and m14 (R36). From `acceptance-checks.txt`, A3:
  `m1 ... FAIL: T05 T07 T08 T09 T10 T13 T14 S1 S6 INCONCLUSIVE: S4 S5` .. `m14 ... FAIL: T10 T11`, each
  `CHECK PASS mN caught`. m13 again with the changed T10/T11 (R38, `runs/sim-m13-20261112T165222Z` at `d3d1539`):
  `TEST T10 FAIL recovery_by_reopen after_reopen accept_ns=50637097922 accept_tick=1(L3: 0) previous_writer
  accept_ns=50637097922 accept_tick=1`, and T11 the same.
- **A4 PASS**: `docs/device-contract.md` (v2), `docs/scenario-format.md`, `docs/trace-format.md` written; `make
  host-test` -> `host-test: PASS (331 tests, 0 skipped)`, including `contract_layout.c` and `test_contract_doc.py`
  (sizes, offsets and constants of `sim_motor.h` and `sim_lidar.h` against the contract).
- **A5 PASS** (`acceptance-checks.txt`, A5 and L2):
  - `grep -n _NTO_CHF_FIXED_PRIORITY target/sim/simd.c` -> `46:#define SIMD_CHANNEL_FLAGS (_NTO_CHF_FIXED_PRIORITY |
    _NTO_CHF_UNBLOCK | _NTO_CHF_DISCONNECT)`; S5 PASS above; m11 (the flag removed) -> T01 FAIL `write_prio=10` and
    S5 FAIL.
  - L2: `second-clone.md`: 14 of 14 differ without the path map (`10d904f`), 14 of 14 identical with it (`2eaa949`);
    the acceptance run's `simd` is that build (`03d5a264edb985bf…`).
  - L3: ruled (R32 Q1), in the contract ("A new writer's open (L3, ruling R32 Q1)"), done in `sim_writer_opened()`;
    T10/T11 PASS, m13 (before and after the T10/T11 change) and m14 caught by T10/T11.
  - F5: `grep -n 'F5, ruling R28 Q3' docs/device-contract.md` -> line 75; T03/T08 check REJECT `seq` 0 (PASS).
  - `ls locks/` -> `accel card host-tools.lock`; `locks/card` = `T-02`; runs go to `docs/evidence/T-02/runs`.
- **A6 PASS**: `runs/features-20261112T153435Z`, `runs/boot-test-20261112T153808Z` (and the re-run `secpol`, `trace`,
  R32 Q13): `status=COMPLETE`, `DONE rc=0`, `check-run` PASS. `python3 -I host/features_table.py
  runs/features-20261112T153435Z runs/secpol-20261112T153549Z runs/trace-20261112T153655Z` -> exit 0, 9 PASS rows,
  the same 9 features PASS as in T-01b. `python3 -I host/a6_check.py docs/evidence/T-01b/runs` -> `A6 PASS (11 run(s)
  checked, 0 failed)`.
- **A7**: this file.

### S5 timing across all runs (R37 point 4)
Limits (R33a, frozen): each tick at most 5 ms late (gap from the previous tick <= 15 ms), and every 10-tick window <=
105 ms. Recomputed from each committed `serial.log` by `acceptance-checks.sh` ("S5 timing across every sim run"):

| Run | Commit | Worst tick gap (ms) | Slowest 10-tick window (ms) | Over a limit | sim_test S5 |
|---|---|---|---|---|---|
| `sim-20261112T153241Z` | `2eaa949` | 10.810 | 100.766 | no | PASS |
| `sim-20261112T162255Z` | `7f579c5` | 10.752 | 100.754 | no | PASS |
| `sim-m1-20261112T150937Z` | `2eaa949` | 10.996 | 100.970 | no | INCONCLUSIVE |
| `sim-m2-20261112T151145Z` | `2eaa949` | 11.448 | 101.305 | no | PASS |
| `sim-m3-20261112T151327Z` | `2eaa949` | 12.503 | 102.322 | no | PASS |
| `sim-m4-20261112T151509Z` | `2eaa949` | 10.786 | 101.205 | no | PASS |
| `sim-m5-20261112T151652Z` | `2eaa949` | 10.842 | 101.038 | no | PASS |
| `sim-m6-20261112T151839Z` | `2eaa949` | 10.931 | 100.896 | no | PASS |
| `sim-m7-20261112T152020Z` | `2eaa949` | 11.145 | 101.167 | no | PASS |
| `sim-m8-20261112T152200Z` | `2eaa949` | 11.860 | 101.579 | no | PASS |
| `sim-m9-20261112T152344Z` | `2eaa949` | 11.025 | 100.939 | no | PASS |
| `sim-m10-20261112T152532Z` | `2eaa949` | 13.476 | 103.128 | no | FAIL (leases not 10 ticks) |
| `sim-m11-20261112T152718Z` | `2eaa949` | 11.024 | 100.849 | no | FAIL (`write_prio=10`) |
| `sim-m12-20261112T152906Z` | `2eaa949` | 12.054 | 101.869 | no | PASS |
| `sim-m13-20261112T153052Z` | `2eaa949` | 10.877 | 101.312 | no | PASS |
| `sim-m13-20261112T165222Z` | `d3d1539` | 12.638 | 102.828 | no | PASS |
| `sim-m14-20261112T161128Z` | `1091bea` | **17.718** | **107.793** | **yes** | FAIL (timing only) |
| `sim-m14-20261112T162108Z` | `7f579c5` | 11.978 | 102.071 | no | PASS |

**1 of 18 sim runs over S5's limits; 0 of the 2 unmutated runs.** The one is the m14 red run: S5's tick 494 came
17.718 ms after tick 493. The motor had had no writer since tick 283, so m14's code had not run near it. Reading: a
single emulation timing spike (UNVERIFIED: nothing on the host was recorded at that moment). R37: it is recorded, it
is not a catch, and nothing was re-run.

Wall time drives no plant decision (R31a), so a late tick changes no plant result. Shown mechanically for S5 by
`docs/evidence/T-02/s5-plant-check.sh runs/sim-*` (`s5-plant-check.txt`). It replays each run's own S5 accept log
through the same core on the host (`tests/host/sim_host.c replay`, built against the run's own core, a fake clock with
every tick exactly 10 ms apart) and compares every TRACE field except `wall_ns`:
- **17 of 18 EQUAL**, among them the m14 red run (`EQUAL sim-m14-20261112T161128Z ... plant sha256
  run=3ee826541b3045d3 replay=3ee826541b3045d3; longest tick gap in the run: 17.718 ms at tick 494`).
- **m10 differs**, as it must: its lease reads wall time, so the first lease expired at tick 13 on the target and at
  tick 12 with the perfect clock. The check would notice a core that used wall time.
- Limit: at the m14 run's late tick the robot was standing still (v = 0, DISCONNECTED). The late tick could only have
  shown in the motor state, and it didn't. While the robot moved, the longest S5 tick gap in the EQUAL runs was 10.668
  to 10.996 ms.
- A late tick **while the robot moved**, outside S5: in the R38 m13 run, S4-replay2's tick 239 came 69.321 ms after
  tick 238 (`STALL 239 69.321`). The robot was backing up (v -180000 to -190000 µm/s, state OK), and the step was
  exactly one tick's motion (x 1022900 to 1021000 µm, -1900 = v/100). S4-replay2's plant hash still equals
  S4-replay1's (`6b0ff5df68d3b1f3…`), the same as the replays in both acceptance runs; S4 PASS
  (`acceptance-checks.txt`, "A late tick while the robot moved"). S6 covers the same case on purpose: a 250 ms stop with
  the robot moving, after which every step is one tick's motion (S6 PASS in both acceptance runs).

### Points from R36
- **m1, S5 INCONCLUSIVE** (accepted, R36 point 3). prio_break's fifth attempt failed with
  `setup_failed open_or_sem_errno=2` after four attempts of about 225 ticks each. errno 2 is ENOENT, and the reading
  that S5's 900-tick simd had already ended is **UNVERIFIED**. m1 is caught by 9 FAILs either way.
- **m11** (accepted, R36 point 4). The tick-counted lease (R31a) removes the stretch: under m11 every lease still
  expired at exactly +10 ticks. A write running at the client's priority shows only as `write_prio=10`, so the
  priority checks in T01 and S5 are the guard.
- **m13/m14 gap** (fixed, R36 point 5). The previous writer's last accept was at tick 0, so a kept `last_accept_tick`
  read like a reset one. m14 survived T10/T11 at `1091bea`. After the T10/T11 change (`7f579c5`: the previous accept is
  at a tick >= 1, checked, and both fields must reset), m14 fails both, with the same `simd` bytes. m13, re-run with
  the changed tests (R38), fails both too.

Tests: `make host-test` -> `host-test: PASS (331 tests, 0 skipped)` at `7f579c5`, `cfa8a5b`, `d3d1539` and the R38
evidence commit. Target:
`sim_test` 21/21 PASS (`runs/sim-20261112T162255Z`). Compile check (sandbox, `ntox86_64-gcc -Werror`):
`compile-check.txt`, PASS (33 OK lines: 5 programs, 14 mutant patches and their `simd` builds).

Tool versions and exact command lines (from each run's `env.txt` and `commands.txt`):
- Host: Ubuntu 24.04.5 LTS, Linux 6.18.54.1-microsoft-standard-WSL2 x86_64 (WSL2; 10 processors, AMD Ryzen 7
  7800X3D); git 2.43.0; Python 3.12.3; host gcc 13.3.0 (host tests only); the SDP's GNU make.
- QNX SDP 8.0 (tree `8.0.0.00141T202311271501L`; packages 8.0.500; the owner's reading 8.0.5, R17); qcc 12.2.0,
  `gcc_ntox86_64`.
- QEMU: `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)`, pinned (`8a35ccba…0854`), TCG (KVM is not
  available on this machine, R24), run as `timeout --kill-after=10 1200 /usr/bin/qemu-system-x86_64 -smp 2 -m 1G -accel
  tcg -cpu max -drive file=build/run/<id>/image/output/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on -kernel
  build/run/<id>/image/output/ifs.bin -nic none -no-reboot ...` (full line in each run's `commands.txt`).
- Commands, each outside the sandbox as one approved command, wrapped as `timeout --kill-after=30 1500 make ... >
  build/console/<name>.txt 2>&1`: the 22 of R34 (review.md's table), then `make sim MUTANT=m14` (twice) and `make sim`
  (R36, R37). Console output is committed as each run's `make-output.txt` (and in `second-clone/` for the four builds),
  with `$HOME` replaced by `~`.

Hashes (SHA-256):
- Binaries of the acceptance run (`runs/sim-20261112T162255Z/deploy-manifest.txt`, confirmed in the guest by the dump
  check): `simd` `03d5a264edb985bff5cace83b2b32cfd92036b7da2bb71c07a5ce06194da4ea2`, `sim_test`
  `1bd4435d81832bcf675d68a34c12b01a8f062a65ced8928f6859bc6030de0d79`, `sim_client`
  `f0881e90945e6ea0e5a81f59363605872d947d26d4370ea11aa142c5c7ff8ef7`, `prio_break`
  `c1d2b573c2472c6b0d89190cc1d99c608fe0bfb7d9b84f30693ca6580814a0df`; manifest
  `e18fdd943464ee9eee1a3732d24942ea4d612fc115a8dff8f723f1ebaeac17e4`.
- Fixtures (staged and blob-checked): `s1.scn` `95f80879…769d`, `s1.accept` `b0ddb151…83c8`, `s1.expect`
  `d0f21c50…4e56`, `s2.scn` `8082f018…a30a`, `s2.accept` `05fbe74d…0b97`, `s3.scn` `645586ea…0e6e`, `s3.accept`
  `bffbab84…249d`, `s3.expect` `c3a171fa…c8cc`, `s4.scn` `e21fa2e0…4e23`, `s4.accept` `793e6a24…8291`, `s5.scn`
  `29d6d5fd…ec95`, `s6.scn` `761a9336…a698`, `t-motor.scn` `2f70fb98…7fae` (full hashes in the manifest).
- Tools (`env.txt`): qcc `97beb779…fc33`, ntox86_64-gcc `85d879fc…2be9`, mkqnximage `39089b2b…965a`, mkifs
  `4c48513a…0fb2`, qemu-system-x86_64 `8a35ccba…0854` (= the lock).
- Evidence chain at HEAD: `Makefile` `867a56ef…0e80`, `host/qemu-run.sh` `1dc260bb…4167` (both changed at `1091bea`
  only by the m14 mutant list; at `2eaa949`, for the R34 runs: `0baf2b0a…465f` and `d4a3655c…8c86`),
  `host/evidence.py` `57d60828…8efe`, `host/a6_check.py` `cb5ba22c…2ce4`, `host/features_table.py` `2f7dd224…6eb7`,
  `host/serial_dump.py` `2fde2ea3…e9b8`, `host/src_stamp.py` `53799cac…e1e1`, `host/a5-check.sh` `75a2512a…05f1`,
  `host/vmdk_extents.py` `994f0d81…834c`.

Commit: R34-R37 evidence at `cfa8a5b`, the report at `a6943b9` (accepted, R38), R38 at `d3d1539`; the m13 re-run and
these R38 updates in the commit after `d3d1539` (not pushed).

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout; no escalation.

Assumptions every verdict depends on:
- In emulation: QEMU 8.2.2, TCG, `-cpu max`, 2 vCPUs, 1 GiB, on the host above (WSL2), with other host load not
  controlled or recorded.
- Tick 10 ms nominal (`SIM_TICK_NS`); a one-shot absolute `CLOCK_MONOTONIC` timer re-armed each tick (R33b); simd at
  `SCHED_FIFO` 40 on a `_NTO_CHF_FIXED_PRIORITY` channel.
- Motor lease 10 ticks (`SIM_MOTOR_LEASE_TICKS`); STALL when two ticks are more than 3 nominal ticks (30 ms) apart.
- Plant: one dimension, integers (µm, µm/s), robot length 600 mm, acceleration 1000 mm/s², braking 2000 mm/s², lidar
  latency 2 ticks (3 in S2), lidar maximum 10000 mm; scenarios exactly as the committed fixtures (hashes above).
- Reaction delay: none modelled; there is no controller in this card. sim_test is the only writer.
- S5: a writer at priority 10 and two `SCHED_FIFO` 30 busy threads on the 2-vCPU guest; limits 5 ms per tick and
  105 ms per 10-tick window (R33a). S6: `SIGSTOP` of simd for 250 ms.
- Each verdict is from the runs listed (one acceptance run per commit), not a statistic.

UNVERIFIED (not run or not checked):
- The m1 S5 reading (ENOENT because S5's simd had ended).
- That the m14 red run's 7.718 ms late tick came from the host (emulation spike); nothing on the host was recorded.
- That m1-m12 stay caught with the changed `sim_test` (they were run at `2eaa949`, before the T10/T11 change). Each is
  caught by at least one test other than T10/T11, whose code did not change; m13, the mutant T10/T11 target, was re-run
  with the change and is caught (R38).
- Whether a periodic timer's pulses would queue while simd is stopped (no longer relied on, R33b).
- How often S5's limits are exceeded in general: 1 of 18 runs here is a count, not a rate.
- Anything on real hardware or with KVM; timing on any other host.
- The lidar read reply (`_IO_SET_READ_NBYTES`, `SETIOV`, `_RESMGR_NPARTS(1)`) is not described in the docs pages
  fetched. It works in these runs (S2 PASS), following T-01's `fc_resmgr.c`.
- The S5 host replay uses the host compiler's build of the same headers, not the target binary.

Deviations from the card and open questions:
- Steps 5 and 7 are one commit (`b7cb005`): `test_mutants.py` checks the Makefile's mutant list and qemu-run's mutant
  suites together. The old motor sources were removed there, not in steps 3-4.
- R33 arrived after step 3; its changes to committed files are one commit (`c500dd0`), red in `r33-red.txt`.
- More than the card, each with tests or runs: m11-m14 (the card lists m1-m10); S5's 10-tick window rule (R33a); S6's
  post-stall gap rule (R33b); `secpol` and `trace` re-run (R32 Q13); qemu-run's explicit suite list; a6 re-judging S5/S6
  from the trace; the S5 plant check (R37).
- The R36 mutant list change touches the evidence chain (`Makefile` `MUTANTS`, qemu-run.sh's mutant-suite pattern
  `sim-m1[0-4]`) and two host tests' pinned lists. These lines were not part of the R1/R26 review of `e447390`
  (`git diff --numstat 2eaa949 1091bea -- Makefile host/`: 3 lines in the Makefile, 4 in qemu-run.sh: the list, its
  comment and messages). **Reviewed and accepted by the lead (R38 c).**
- The banned-word scan matches only QNX's own API names `iofunc_write_verify` and `iofunc_read_verify` in `simd.c`.
- R34's owner commit was not in the repository when R34 arrived; runs 1-2 ran at `10d904f`. The owner commit
  `bce8ffa` came later (noted in plan.md, R36).
- Closed (R38 a): S5 stays with its frozen limits, and A1 is met by `runs/sim-20261112T162255Z`. A timing-only S5
  FAIL is always reported as FAIL, never reclassified or re-run away. From T-03 on, S5 is a lab self-test, reported
  separately from controller verdicts.
- Open for T-03 (CONTEXT v2, isolation): `/data/crashlab/out` is writable by any process in the image. That is
  acceptable while no controller runs.

Mistakes this round:
- I miscounted the sim runs as 16 (there were 15) in `mutation.md` and in the report to the lead after the m14 red run,
  and R37 quoted it ("now 1 of 16"). The plant check's own count (`runs=17`) caught it. Corrected in `cfa8a5b`
  (mutation.md, and a note under R37 in plan.md); the ruling text is unchanged.
- Two hash prefixes in `determinism.md` were mistyped. A grep of every quoted prefix against the evidence caught them
  before the commit.
- The first `s5-plant-check.sh` measured the first TRACE line's gap from 0; caught before it ran on the runs.
- Earlier in the card (before the review package): one hand-computed expected value in a host test was wrong
  (braking 300000 by at most 20000 gives 280000); fixed in the same commit with the stated reason. A shell `rm` with
  an unguarded variable was rejected by the owner; every `rm` now uses `${VAR:?}`.

Lessons for CLAUDE.md (owner applies):
- A test that checks a field is reset must first make the old value nonzero (m13/m14: an accept at tick 0 hid a
  missing reset).
- In emulation, a single late tick can exceed a timing limit with nothing changed on the target (1 of 18 S5 runs; a
  59 ms late tick in an S4 replay too). A timing FAIL in a mutant run is not a catch unless it comes from what the
  mutant changed.
- Counts in a report come from a listing made for that report (`ls | wc -l`), never from memory.

The owner's first step: run the Codex round (R38 d); the builder starts nothing else.
