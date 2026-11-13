# T-02 determinism (acceptance A2)

Card A2 (`docs/tasks/T-02.md`): "S4 determinism holds: two replays byte-identical, and a live run's replay identical
to its recorded trace". Result: **PASS** in all three acceptance runs below: no difference found in these runs, in
emulation (QEMU TCG), within the scope stated at the end.

| Run | Commit | Why | Result |
|---|---|---|---|
| `runs/sim-20261112T184819Z` | `41c8e3d` (the wall-free core, the new S2; R39) | R39 U3: the card's acceptance run | COMPLETE, 21/21 PASS, `DONE rc=0`, A6 PASS (rules 1-10), check-run PASS |
| `runs/sim-20261112T162255Z` | `7f579c5` (T10/T11 changed, R36) | R37's run; stays as evidence at its commit | the same |
| `runs/sim-20261112T153241Z` | `2eaa949` (the L2 commit) | R34 run 16; stays as evidence at its commit | the same |

R44's close run (`runs/sim-20261113T002053Z`, `make sim` at `301eb1e`, the same `simd` as the R39 run) passes the
same A2 checks (`acceptance-checks.txt`, section A2); its hashes are not tabled here. Each was `make sim` outside the
sandbox, one approved command. The R34 and R37 runs deployed the same `simd` bytes
(`03d5a264edb985bf…`); the R39 run deployed the wall-free core's `simd` (`a6429a799ff8897c…`, the R39 L2 build,
`second-clone/r39-compare.txt`).

## What is compared
`python3 -I host/evidence.py trace-hashes <run>` gives, for each `simd.<label>` section (definitions in
`docs/trace-format.md`):
- `plant_sha256`: the section's TRACE lines with the `wall_ns` field taken out (the plant trace);
- `accept_log_sha256`: its WRITER and ACCEPT lines (the accept log);
- `section_sha256`: the whole section, wall time included (expected to differ between runs).

`trace-hashes` checks the sections' markers only (its last line says `markers clean`, B-T02-08); the content is checked
by a6's rules 8-10.

### R39 run, `runs/sim-20261112T184819Z`
| Section | Source | TRACE lines | plant_sha256 | accept_log_sha256 | section_sha256 |
|---|---|---|---|---|---|
| `simd.S4-replay1` | REPLAY `s4.accept` (`793e6a24…`, 59 entries) | 301 | `6b0ff5df68d3b1f3…` | `67471006843a4656…` | `c18e891a27322d60…` |
| `simd.S4-replay2` | REPLAY `s4.accept` (`793e6a24…`, 59 entries) | 301 | `6b0ff5df68d3b1f3…` | `67471006843a4656…` | `69952f28f08906db…` |
| `simd.S4-live` | live writer (sim_client schedule) | 301 | `8434b88d4ba316f8…` | `35c9537ebb7b2d92…` | `a45a1f0db8ea97a9…` |
| `simd.S4-live-replay` | REPLAY `S4-live.accept` (`35c9537e…`, 59 entries) | 301 | `8434b88d4ba316f8…` | `35c9537ebb7b2d92…` | `48698aa6c1f83040…` |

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

Full hashes: `acceptance-checks.txt`, section "A2". In each run all four SCENARIO lines carry `sha256=e21fa2e0…`, the
manifest's hash of `stage/fixtures/s4.scn`; every section is clean, rc 0, `SUMMARY ... lost=0 complete=1`.

## Results
1. **Two replays of the same schedule: byte-identical** without wall time, in each run. `S4-replay1` and `S4-replay2`
   have the same plant hash and the same accept-log hash; only `section_sha256` differs (wall time and the measured
   lateness). Their accept log is the fixture's schedule exactly (a6's rule 9 checks this: a replay section's
   WRITER/ACCEPT lines must be its replay source). The replays' plant hash `6b0ff5df…` is also the same **across the
   three runs**: the same fixture through the old core (R34, R37) and the wall-free core (R39).
2. **A live run's replay: identical to its recorded trace** without wall time, in each run. sim_test wrote S4-live's
   WRITER and ACCEPT lines to `out/S4-live.accept`; simd, replaying it, printed `REPLAY sha256=…` equal to `S4-live`'s
   `accept_log_sha256` (`35c9537e…`, `77b6f1c9…`, `c2150c37…`), and `S4-live-replay` has S4-live's plant hash and
   accept-log hash.
3. **The live runs themselves differ between boots**, as expected: their accept logs differ in each run (the live
   writer's commands land at different ticks), and the R37 run's first close came at tick 149 against 150 in the
   others. Replayable scenarios do not mean repeatable scheduling (CONTEXT v2, section 2): what holds is that each live
   run's own accept log reproduces its own plant trace.
4. **Which checks are independent** (B-T02-08, R39): S4's equalities are checked **once on the target** (sim_test:
   `TEST S4 PASS determinism_replay_and_live`) and **twice on the host**, by a6's S4 rule and by `acceptance-checks.sh`
   comparing `trace-hashes` output. **Both host checks read the same committed `serial.log`**, so they are not
   independent of each other: a forged log fools both alike. a6's rule 9 adds a host recomputation of every section
   from its scenario and its accept log through the run commit's core, which is a different computation but reads
   that same file (it checks consistency, not authenticity; `report.md`).

## The same idea on the host, for S5 (R37 point 4)
`s5-plant-check.sh` replays each sim run's own S5 accept log through the run commit's core on the host (git objects
only, B-T02-03; `tests/host/sim_host.c replay`, every tick exactly 10 ms apart) and compares every TRACE field except
`wall_ns` (`s5-plant-check.txt`). **33 of 35 sim runs: EQUAL** (34 of 36 with R44's close run,
`acceptance-checks.txt`), every unmutated run and the m14 run with the 7.718 ms
late tick among them: the recorded plant trace is what the core computes from the scenario and the accept log alone.
**Both m10 runs differ**, as they must: m10 counts the lease in wall time.

On the target, a late tick while the robot moved: in R38's m13 run (`runs/sim-m13-20261112T165222Z`), S4-replay2's tick
239 came 69.321 ms after tick 238 (`STALL 239 69.321`) while the robot was backing up; that step was exactly one tick's
motion, and S4-replay2's plant hash still equals S4-replay1's and the acceptance runs' replays (`6b0ff5df68d3b1f3…`;
`acceptance-checks.txt`, "A late tick while the robot moved").

## The check can fail: mutant m10 on S4
In the R34 m10 run (`runs/sim-m10-20261112T152532Z`) sim_test gives `TEST S4 FAIL ... live_and_its_replay_differ
plant_bytes=15612/15617`; in the R39 m10 run (`runs/sim-m10-20261112T190643Z`) `TEST S4 FAIL ... two_replays_differ
plant_bytes=15280/15285`. Either way the same accepted commands gave a different motion, because the lease depended on
wall time. Mutant runs are record only for a6 (its S4 pair rule and rule 9 apply to acceptance runs); the mutation
results are in `mutation.md`.

## Scope and assumptions
- Three acceptance runs on two `simd` builds (`03d5a264edb985bf…`, `a6429a799ff8897c…`), in emulation: QEMU 8.2.2
  (pinned, `env.txt`), TCG, `-smp 2 -m 1G` (`commands.txt`); host details in `report.md`.
- The claim covers the plant trace and the accept log without wall time. Wall time, lateness and `max_lateness_ns` are
  measured, not deterministic, and are excluded by definition (`docs/trace-format.md`).
- A live run is not repeatable by itself (result 3); what is shown is that replaying its recorded accept log reproduces
  its plant trace.
- The host replays (S5, rule 9) use the host compiler's build of the same headers, not the target binary.
- Not shown: the same trace from a different compiler or host.
