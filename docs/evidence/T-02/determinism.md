# T-02 determinism (acceptance A2)

Card A2 (`docs/tasks/T-02.md`): "S4 determinism holds: two replays byte-identical, and a live run's replay identical
to its recorded trace". Result: **PASS** in both acceptance runs below: no difference found in these runs, in emulation
(QEMU TCG), within the scope stated at the end.

| Run | Commit | Why | Result |
|---|---|---|---|
| `runs/sim-20261112T162255Z` | `7f579c5` (T10/T11 changed, R36) | R37's `make sim`: the card's acceptance run | COMPLETE, 21/21 PASS, `DONE rc=0`, A6 PASS (acceptance), check-run PASS |
| `runs/sim-20261112T153241Z` | `2eaa949` (the L2 commit) | R34 run 16; stays as evidence at its commit | COMPLETE, 21/21 PASS, `DONE rc=0`, A6 PASS (acceptance), check-run PASS |

Each was `make sim` outside the sandbox, one approved command. Both deployed the same `simd` bytes
(`03d5a264edb985bf…`, the L2-green build, `second-clone.md`); only `sim_test` differs between them (the T10/T11 change).

## What is compared
`python3 -I host/evidence.py trace-hashes <run>` gives, for each `simd.<label>` section (definitions in
`docs/trace-format.md`):
- `plant_sha256`: the section's TRACE lines with the `wall_ns` field taken out (the plant trace);
- `accept_log_sha256`: its WRITER and ACCEPT lines (the accept log);
- `section_sha256`: the whole section, wall time included (expected to differ between runs).

### R37 run, `runs/sim-20261112T162255Z`
| Section | Source | TRACE lines | plant_sha256 | accept_log_sha256 | section_sha256 |
|---|---|---|---|---|---|
| `simd.S4-replay1` | REPLAY `s4.accept` (`793e6a24…`, 59 entries) | 301 | `6b0ff5df68d3b1f3…` | `67471006843a4656…` | `822b88448ecf066c…` |
| `simd.S4-replay2` | REPLAY `s4.accept` (`793e6a24…`, 59 entries) | 301 | `6b0ff5df68d3b1f3…` | `67471006843a4656…` | `5c8d026a99d2272f…` |
| `simd.S4-live` | live writer (sim_client schedule) | 301 | `9975185488c4b298…` | `77b6f1c97dd71d79…` | `1a4ef29906e6c4f9…` |
| `simd.S4-live-replay` | REPLAY `S4-live.accept` (`77b6f1c9…`, 59 entries) | 301 | `9975185488c4b298…` | `77b6f1c97dd71d79…` | `4c68c2b1a4e9ecdb…` |

### R34 run, `runs/sim-20261112T153241Z`
| Section | Source | TRACE lines | plant_sha256 | accept_log_sha256 | section_sha256 |
|---|---|---|---|---|---|
| `simd.S4-replay1` | REPLAY `s4.accept` (`793e6a24…`, 59 entries) | 301 | `6b0ff5df68d3b1f3…` | `67471006843a4656…` | `0c5be463e5871d65…` |
| `simd.S4-replay2` | REPLAY `s4.accept` (`793e6a24…`, 59 entries) | 301 | `6b0ff5df68d3b1f3…` | `67471006843a4656…` | `ee2b3edbd6bd4b33…` |
| `simd.S4-live` | live writer (sim_client schedule) | 301 | `8434b88d4ba316f8…` | `c2150c37c418960c…` | `ea34c8770b132540…` |
| `simd.S4-live-replay` | REPLAY `S4-live.accept` (`c2150c37…`, 59 entries) | 301 | `8434b88d4ba316f8…` | `c2150c37c418960c…` | `64840b6e2b4645bd…` |

Full hashes: `acceptance-checks.txt`, section "A2". In both runs all four SCENARIO lines carry `sha256=e21fa2e0…`, the
manifest's hash of `stage/fixtures/s4.scn`; every section is clean, rc 0, `SUMMARY ... lost=0 complete=1`
(`trace-hashes: 9 simd section(s), all clean`).

## Results
1. **Two replays of the same schedule: byte-identical** without wall time, in each run. `S4-replay1` and `S4-replay2`
   have the same plant hash and the same accept-log hash; only `section_sha256` differs (wall time and the measured
   lateness). Their accept log is the fixture's schedule exactly: `grep -v '^#' target/tests/fixtures/s4.accept | grep
   -v '^$' | sha256sum` gives `67471006843a46569e0024553187d172014e63088a89909d57a07f5555ec1293`, the replays'
   `accept_log_sha256`. The replays' plant hash `6b0ff5df…` is also the same **across the two runs**: same fixture,
   same `simd` bytes, two boots (`acceptance-checks.txt`: "the S4 replays' plant hash is the same in both sim runs").
2. **A live run's replay: identical to its recorded trace** without wall time, in each run. sim_test wrote S4-live's
   WRITER and ACCEPT lines to `out/S4-live.accept`; simd, replaying it, printed `REPLAY sha256=…` equal to `S4-live`'s
   `accept_log_sha256` (`77b6f1c9…` in the R37 run, `c2150c37…` in the R34 run), and `S4-live-replay` has S4-live's
   plant hash and accept-log hash. R37 run: 55 accepts, 4 WRITER lines (open 0, close 149, open 155, close 201), 19
   EXPIRED ticks (`TEST S4 PASS ... expired_ticks=19 opens=2 accepts=55`); R34 run: close at 150 instead of 149, 20
   EXPIRED ticks.
3. **The live runs themselves differ between the two boots**, as expected: the live writer's first close landed at tick
   149 in one and 150 in the other, so their plant hashes differ (`99751854…` against `8434b88d…`). Replayable
   scenarios do not mean repeatable scheduling (CONTEXT v2, section 2): what holds is that each live run's own accept
   log reproduces its own plant trace.
4. The equalities are checked three times, independently: by sim_test on the target (`TEST S4 PASS
   determinism_replay_and_live`), by `a6_check.py`'s host-side S4 rule on the committed serial log (A6 PASS above), and
   by `acceptance-checks.sh` from the `trace-hashes` output (eight `CHECK PASS` lines, four per run).

## The same idea on the host, for S5 (R37 point 4)
`s5-plant-check.sh` replays each sim run's own S5 accept log (33 WRITER/ACCEPT lines, from the live prio_break writer)
through the same core on the host, with a fake clock that puts every tick exactly 10 ms after the one before, and
compares every TRACE field except `wall_ns` with the run's (`s5-plant-check.txt`). **17 of 18 sim runs: EQUAL** (18
after R38's m13 run), both unmutated runs and the m14 run with the 7.718 ms late tick among them: the recorded plant
trace is what the core computes from the scenario and the accept log alone, so the runs' real tick timing changed no
plant field. In these
runs, the longest tick gap while the robot was moving was 10.668 to 10.996 ms. **m10 differs**, as it must: it counts
the lease in wall time, so on the target its first lease expired at tick 13, against tick 12 with the perfect clock
(first differing line, `s5-plant-check.txt`).

On the target, a late tick while the robot moved: in R38's m13 run (`runs/sim-m13-20261112T165222Z`), S4-replay2's tick
239 came 69.321 ms after tick 238 (`STALL 239 69.321`) while the robot was backing up; that step was exactly one tick's
motion, and S4-replay2's plant hash still equals S4-replay1's and the acceptance runs' replays (`6b0ff5df68d3b1f3…`;
`acceptance-checks.txt`, "A late tick while the robot moved").

## The check can fail: mutant m10 on S4
In the m10 run (`runs/sim-m10-20261112T152532Z`) sim_test gives `TEST S4 FAIL ... live_and_its_replay_differ
plant_bytes=15612/15617`, and `trace-hashes` shows the same: `S4-live` plant `611da19f4e7d42f7…` against
`S4-live-replay` plant `8434b88d4ba316f8…`, with the same accept log (`ad4ccc1fcab54e22…`) on both. The same accepted
commands gave a different motion, because the lease depended on wall time. Mutant runs are record only for a6 (its S4
pair rule applies to acceptance runs); the mutation results are in `mutation.md`.

## Scope and assumptions
- Two acceptance runs on one `simd` build (`03d5a264edb985bf…`, the same bytes as R34 runs 21 and 22), in emulation:
  QEMU 8.2.2 (pinned, `env.txt`), TCG, `-smp 2 -m 1G` (`commands.txt`); host details in `report.md`.
- The claim covers the plant trace and the accept log without wall time. Wall time, lateness and `max_lateness_ns` are
  measured, not deterministic, and are excluded by definition (`docs/trace-format.md`).
- A live run is not repeatable by itself (result 3); what is shown is that replaying its recorded accept log reproduces
  its plant trace.
- The host replay (S5) uses the host compiler's build of the same headers, not the target binary.
- Not shown: the same trace from a different `simd` binary, compiler or host.
