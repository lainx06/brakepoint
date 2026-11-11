# T-02 review package (R1, R26): plan section 10 step 8

For the lead, before any unsandboxed run of T-02. Builder: Opus 5.5 / xhigh. Nothing in T-02 has run on QNX yet; every
result below is from the sandbox (host tests and cross-compiler checks).

## What to review
1. `docs/evidence/T-02/review-r1-r26.diff`: `git diff -M 3c639f7 <this commit> -- Makefile host/ locks/ target/image/
   docs/evidence/T-01/accel docs/evidence/T-01/host-tools.lock tests/host/fakeqemu.py` (884 lines), sha256
   `a998cc1766ceee963e8b6da8b68fcf9b09e73df7d1606d1914068edaa2f11b5b`. This commit does not touch those paths, so the
   diff equals `3c639f7..8b2a3a5` for them.
2. `docs/evidence/T-02/l2-prefix-map.patch` (not applied), sha256
   `5c5be20a55b289f3db46289dad60731993289fd04ecb714c805fe6d589a93299`.

Unchanged evidence-chain files (`git diff --quiet 3c639f7 HEAD -- <file>`): `host/serial_dump.py`,
`host/vmdk_extents.py`, `host/src_stamp.py`, `host/a5-check.sh`, `tests/host/fakeqemu.py`.

## The diff, file by file
| File | Change | Why |
|---|---|---|
| `Makefile` | `RUNS_DIR` from `locks/card` and a `card-check` before every run target; `PROFILES` has `sim`, not `tests`; `make sim [MUTANT=mN]` replaces `target-test`; `MUTANTS` m1-m13 from `docs/evidence/T-02/mutants/`; `GROUPS` without `motor`; the sim image stages every fixture (plain files only) with sha256 and `stage_blob` lines and makes `/data/crashlab/fixtures` and `/data/crashlab/out` | card scopes 1, 7, 8, 9; R32 Q7, Q8, Q14 |
| `host/qemu-run.sh` | locks from `locks/`; `--runs-dir` must be `docs/evidence/<locks/card>/runs` (read with bash builtins, before the tool checks); an explicit suite list (`target-test` and unknown suites refused; `qemu` interactive only; interactive only for `qemu`); `sim-m1` .. `sim-m13` | scope 9, Q7, Q8; the explicit list is stricter (before, an unknown headless suite ran with whatever profile was built) |
| `host/evidence.py` | plant-trace lines owned by `simd`/`simd.<label>` sections (outside them: a run problem); TEST lines owned by the suite's program; `sim` suites in `expected_for`; `trace-hashes` command; `DEFAULT_LOCKS` = `locks/` | scope 5, A2, Q2, Q9 |
| `host/a6_check.py` | per-suite specs; `target-test` rules and messages unchanged (the T-01b runs still give A6 PASS: tested); `sim` rule 8 (the nine simd sections, fixture hashes, modes, REPLAY sources, ticks, SUMMARY, A2 pairs, S5 and S6 thresholds re-judged from the trace); unknown TEST ids fail | A1, A2, Q13, R33a, R33b, R33j (re-judging and unknown ids are stricter) |
| `host/features_table.py` | refuses a run whose profile gives no row | Q13 |
| `locks/` | `git mv` of `accel` and `host-tools.lock` (contents unchanged); new `card` = `T-02` | scope 9, Q8, Q9 |
| `target/image/autorun.sh` | `sim` profile: `sim_test`, then each `out/*.trace` in name order; `tests` profile removed | scope 5, Q2, Q7 |

## `l2-prefix-map.patch`
Adds `-ffile-prefix-map=$(CURDIR)=.` to every compile, and records it in the manifest as `-ffile-prefix-map=<repo>=.`
(an absolute path in the manifest would break the E-03 hash cross-check after the `$HOME` scrub, plan fact F7, and fail
A5). Sandbox pre-check (`l2-precheck.txt`): `ntox86_64-gcc` builds of `simd.c` from two paths differ without the flag
and are byte-identical with it; GCC leaves the flag out of `DW_AT_producer`; the compile directory becomes `.`.
`tests/host/test_l2_patch.py`: the patch is either unapplied or applied, never neither; applied to a scratch copy, every
compile gets the path map and the manifest holds only the placeholder.

## Unsandboxed commands to approve (R1, R32 Q14): 22, one prompt each
Each as `timeout --kill-after=30 1500 make ... > build/console/<name>.txt 2>&1` in the background, its console output
copied into the run folder with `$HOME` replaced by `~` (T-01 convention). Free disk and memory are recorded before each.

| # | Command | At | Expected (reported as it comes, nothing tuned) |
|---|---|---|---|
| 1 | `make target` | this commit | builds; hashes recorded |
| 2 | `make -C build/clone2 target` | the same commit, in a second clone (`git clone` of this repo into `build/clone2`, local, in the sandbox) | L2 red: hashes differ from #1 (T-01 lesson M4) |
| - | (sandbox) `git apply` the L2 patch, commit, check the commit's diff equals the patch | | |
| 3-15 | `make sim MUTANT=m1` .. `make sim MUTANT=m13` | the L2 commit | each makes at least one test FAIL (plan section 5 table: m1 T05/T07/T08-T10/T13/T14/S1/S5; m2 T05; m3 T04; m4 T06/T09; m5 T08/T13; m6 T06; m7 T08; m8 S2; m9 S1/S6; m10 T07/S6; m11 T01/S5; m12 S6; m13 T10/T11) |
| 16 | `make sim` | the L2 commit | A1: 21/21 PASS, COMPLETE, a6 PASS; A2 from the trace |
| 17-20 | `make features`, `make secpol`, `make trace`, `make boot-test` | the L2 commit | A6: COMPLETE with the T-01b results; `features_table.py` exit 0 on the three T-02 runs |
| 21 | `make target` | the L2 commit | L2 green, side 1 |
| 22 | `make -C build/clone2 target` | the L2 commit (the clone fetched from this repo, local) | L2 green: every binary identical to #21 |

## UNVERIFIED (not run or not checked)
- No T-02 QNX code has run: `simd`, `sim_test`, `sim_client` and `prio_break` (and simd under every mutant) are only
  compiled and linked with `ntox86_64-gcc -Werror` in the sandbox (`compile-check.txt`); the `qcc` build is pending.
- That `qcc` passes `-ffile-prefix-map` to gcc unchanged (the pre-check used gcc directly).
- That the resource-manager layer works on our own channel made with `_NTO_CHF_FIXED_PRIORITY | _NTO_CHF_UNBLOCK |
  _NTO_CHF_DISCONNECT` and `dispatch_create_channel()` (the docs say at least UNBLOCK and DISCONNECT are needed); T11
  and T12 are the guard (R33e).
- The lidar read handler's reply (`_IO_SET_READ_NBYTES`, `SETIOV`, `_RESMGR_NPARTS(1)`) follows T-01's
  `fc_resmgr.c`, which ran on the target; the docs pages fetched (iofunc_read_verify, resmgr_io_funcs_t) don't describe
  it.
- The one-shot absolute timer after a stop: one pending pulse at the resume, then the grid restarts (from the
  timer_settime docs: an absolute date already passed is delivered at once; arming re-arms). Whether a periodic timer's
  pulses queue while simd is stopped stays UNVERIFIED and is no longer relied on (R33b).
- S5 under TCG with two FIFO 30 busy threads: T-01b's idle-guest timer had a 10.98 ms longest period (one run, no
  load). A tick later than 5 ms or a 10-tick window over 105 ms is reported as FAIL; the thresholds don't change.
- Whether the sim run fits its 1200 s timeout: estimated at about 45 s of tests plus the boot and dumps (T-01 runs took
  about one minute in all).

## Deviations from the plan, and why
- Steps 5 and 7 are one commit (`b7cb005`): `test_mutants.py` checks the Makefile's mutant list and qemu-run's mutant
  suites, so the mutant port had to land with the suite change for `make host-test` to pass at every commit.
- The old motor sources were removed in that commit, not in steps 3 and 4: until then `test_mutants.py` still patched
  them.
- R33 arrived after step 3; its changes to committed files are one commit (`c500dd0`), red shown in `r33-red.txt`.
- The word scan (CLAUDE.md's banned words) matches only QNX's own API names `iofunc_write_verify` and
  `iofunc_read_verify` in `simd.c` (T-01's motor used them too).

## Stricter than the card (each with tests)
`test_simd_source.py` (R31a-d and R33b guards on simd's source, each shown failing on a mutated copy);
`sim_trace_read.h` (sim_test's reader, written from the trace format and host-tested on the core's traces);
`test_fixtures.py` (expected values against the model and the core; sim_test includes nothing of simd's rules);
a6 re-judging S5/S6 and refusing unknown TEST ids; qemu-run's explicit suite list; T01 checks `last_write_prio` = 40.

## Changed expected outputs, each with its reason
- `test_contract_doc.py`: 72 -> 104, 24 -> 32, 1552 -> 2064 bytes, the 5 ms and [100, 120] ms constants gone (contract
  version 2, card scope 3).
- `test_sim_core.py` (R33): invalid lidar range 0 -> 10000 (R33h), contact-tick v 0 -> the step's v (R33g), floor ->
  ceiling (R33h); the contact-tick exemption from the x/v invariant removed (R33g); one hand-computed step case that
  was wrong when written (braking 300000 by at most 20000 gives 280000, not 200000), fixed in the same commit.
- `test_qemu_run.py`, `test_mutants.py`, `test_git_guard.py`, `scratch_repo.py`, `test_features_table.py`: names and
  paths (`sim`, m1-m13, `locks/`, `target/sim/`); the same assertions. Dropped with `motor_test.c`: test_mutants' check
  that T-01b's T06/T08 patch applies to it.
- `a6_check.py`'s "no runs" message keeps its old words ("no target-test run found") inside the new one.

## State
`make host-test` -> `host-test: PASS (331 tests, 0 skipped)` at this commit. Commits since the base: `2b33885` plan,
`48f67e0` R32, `d965f87` step 1, `3a0d2f0` step 2, `c26a0da` step 3, `c500dd0` R33, `9e07277` step 4, `b7cb005`
steps 5 and 7, `8b2a3a5` step 6, and this commit (step 8). Not pushed.
