# T-02 determinism (acceptance A2)

Card A2 (`docs/tasks/T-02.md`): "S4 determinism holds: two replays byte-identical, and a live run's replay identical
to its recorded trace". Result: **PASS** for the run below, in emulation (QEMU TCG), within the scope stated at the end.

Run: `runs/sim-20261112T153241Z`: `make sim` at `2eaa949` (the L2 commit), outside the sandbox, one approved command
(R34 run 16). `status=COMPLETE`, `TESTS total=21 pass=21 fail=0 inconclusive=0`, `DONE rc=0`; `a6_check.py`:
`A6 PASS run=sim-20261112T153241Z (acceptance)`; `evidence.py check-run`: PASS (0 problems).

## What is compared
`python3 -I host/evidence.py trace-hashes runs/sim-20261112T153241Z` gives, for each `simd.<label>` section (definitions
in `docs/trace-format.md`):
- `plant_sha256`: the section's TRACE lines with the `wall_ns` field taken out (the plant trace);
- `accept_log_sha256`: its WRITER and ACCEPT lines (the accept log);
- `section_sha256`: the whole section, wall time included (expected to differ between runs).

| Section | Source | TRACE lines | plant_sha256 | accept_log_sha256 | section_sha256 |
|---|---|---|---|---|---|
| `simd.S4-replay1` | REPLAY `s4.accept` (`793e6a24…`, 59 entries) | 301 | `6b0ff5df68d3b1f3…` | `67471006843a4656…` | `0c5be463e5871d65…` |
| `simd.S4-replay2` | REPLAY `s4.accept` (`793e6a24…`, 59 entries) | 301 | `6b0ff5df68d3b1f3…` | `67471006843a4656…` | `ee2b3edbd6bd4b33…` |
| `simd.S4-live` | live writer (sim_client schedule) | 301 | `8434b88d4ba316f8…` | `c2150c37c418960c…` | `ea34c8770b132540…` |
| `simd.S4-live-replay` | REPLAY `S4-live.accept` (`c2150c37…`, 59 entries) | 301 | `8434b88d4ba316f8…` | `c2150c37c418960c…` | `64840b6e2b4645bd…` |

Full hashes: `acceptance-checks.txt`, section "A2". All four SCENARIO lines carry `sha256=e21fa2e0…`, the manifest's hash
of `stage/fixtures/s4.scn`; every section is clean, rc 0, `SUMMARY ... lost=0 complete=1`
(`trace-hashes: 9 simd section(s), all clean`).

## Results
1. **Two replays of the same schedule: byte-identical** without wall time. `S4-replay1` and `S4-replay2` have the same
   plant hash and the same accept-log hash; only `section_sha256` differs (wall time and the measured lateness).
   Their accept log is the fixture's schedule exactly: `grep -v '^#' target/tests/fixtures/s4.accept | grep -v '^$' |
   sha256sum` gives `67471006843a46569e0024553187d172014e63088a89909d57a07f5555ec1293`, the replays'
   `accept_log_sha256`.
2. **A live run's replay: identical to its recorded trace** without wall time. sim_test wrote S4-live's WRITER and
   ACCEPT lines to `out/S4-live.accept`; simd, replaying it, printed `REPLAY sha256=c2150c37…`, which is
   `S4-live`'s `accept_log_sha256`. `S4-live-replay` has S4-live's plant hash and accept-log hash. The live run had 55
   accepts, two opens and two closes (4 WRITER lines), and 20 EXPIRED ticks (`TEST S4 PASS ... expired_ticks=20 opens=2
   accepts=55`).
3. The same two equalities are checked three times, independently: by sim_test on the target (`TEST S4 PASS
   determinism_replay_and_live`), by `a6_check.py`'s host-side S4 rule on the committed serial log (A6 PASS above),
   and by `acceptance-checks.sh` from the `trace-hashes` output (four `CHECK PASS` lines in `acceptance-checks.txt`).

## The check can fail: mutant m10
m10 counts the lease in wall time. In its run (`runs/sim-m10-20261112T152532Z`) sim_test gives `TEST S4 FAIL ...
live_and_its_replay_differ plant_bytes=15612/15617`, and `trace-hashes` shows the same: `S4-live` plant
`611da19f4e7d42f7…` against `S4-live-replay` plant `8434b88d4ba316f8…`, with the same accept log (`ad4ccc1fcab54e22…`)
on both. The same accepted commands gave a different motion, because the lease depended on wall time. Mutant runs are
record only for a6 (its S4 pair rule applies to acceptance runs); the mutation results are in `mutation.md`.

## Scope and assumptions
- One acceptance run, one build (`simd` `03d5a264edb985bf…`, the same bytes as R34 runs 21 and 22, `second-clone.md`),
  in emulation: QEMU 8.2.2 (pinned, `env.txt`), TCG, `-smp 2 -m 1G` (`commands.txt`); host details go in `report.md`.
- The claim covers the plant trace and the accept log without wall time. Wall time, lateness and `max_lateness_ns` are
  measured, not deterministic, and are excluded by definition (`docs/trace-format.md`).
- A live run is not repeatable by itself: its accept ticks depend on when the live writer's commands arrive. What is
  shown is that replaying its recorded accept log reproduces its plant trace.
- Not shown: the same trace from a different binary, compiler or host.
