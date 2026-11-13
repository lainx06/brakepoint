# T-02 breaker, round 2

> Owner note (2026-11-13): one Windows path on the 'Surviving mutant' line was replaced with words, so A5's absolute-path check passes. Nothing else was changed.

Host-only review, 2026-11-12. No network, QEMU, qcc, or `~/.qnx` tool was used. Controlled copies and captured output are under `build/r2-*`; the temporary `sim_core.h` edit was restored. The host suite unexpectedly selected Windows' default temporary directory despite `TMP`/`TEMP` pointing inside the repo; its results are excluded below. Findings describe **this checkout** and are ordered by severity.

## Checkout scope

This checkout is at `2c0e067` and does **not** contain the stated R39–R41 fixes. `docs/evidence/T-02/report.md` has no R39–R41 sections, `host/a6_check.py` documents and implements rules 1–8 only, and the first-round report is at the root (`BREAKER-T02.md`), not at `docs/evidence/T-02/breaker/BREAKER-T02.md`. Therefore these are failures of the supplied checkout, **not bypasses of the claimed fixed revision**. A second-round verdict on R39–R41 needs that revision.

## B-T02-R2-01 — Wrong S1 plant motion still earns A6 PASS

- **Status:** CONFIRMED. **Severity:** HIGH.
- **File:line:** `host/a6_check.py:115-135,142-185,257-258`; `docs/evidence/T-02/report.md:34-44`.
- **Attack steps:** Copy `docs/evidence/T-02/runs/sim-20261112T162255Z` to `build/r2-a6/sim-20261112T162255Z`. In its `serial.log`, change only `simd.S1`'s `TRACE 100` position from `505000` to `123456789`. Keep that section's `WRITER` and `ACCEPT` lines, `SUMMARY`, every other section, and every other run file unchanged. Run `python -B host/a6_check.py build/r2-a6 --only sim-20261112T162255Z`.
- **Observed result:** Exit 0: `A6 PASS run=sim-20261112T162255Z (acceptance)` and `A6 PASS (1 run(s) checked, 0 failed)`. The changed row claims a position over 123 m at tick 100 while the row still reports velocity 1 m/s. There is no plant replay rule 9 in this checkout. This is the same failure class as first-round B-T02-01, reproduced in a different section; it does not establish a bypass of the absent fix.

## B-T02-R2-02 — Source guard accepts a wall-time motor lease

- **Status:** CONFIRMED on the host. **Severity:** MEDIUM.
- **File:line:** `tests/host/test_simd_source.py:82-84,122-126`; `target/include/sim_core.h:319-325`.
- **Attack steps:** Temporarily replace the lease condition `s->tick - s->st.last_accept_tick >= SIM_MOTOR_LEASE_TICKS` with `now - s->st.last_accept_ns >= SIM_MOTOR_LEASE_TICKS * SIM_TICK_NS` in `sim_core.h`. Run `test_simd_source.TestRealSource.test_core_headers` using `python -B build/r2-source-guard.py`; that script restores the original bytes in `finally`.
- **Observed result:** `Ran 1 test ... OK`, and `wall-time lease mutation, source guard passed: True`. The guard looks for direct clock reads, while `now` is the wall-time argument passed from `sim_tick`. This is the repository's m10 mutation, which the committed target evidence catches; the finding is limited to the **source guard's claim**, not a surviving full-suite mutant. The current unmodified core is tick-counted.

## B-T02-R2-03 — A malformed duplicate FEATURE line still prints PASS

- **Status:** CONFIRMED. **Severity:** LOW.
- **File:line:** `host/features_table.py:129-150`; `host/evidence.py:67,107-118,170-201`; the stated one-FEATURE-line rule in `host/features_table.py:14-18`.
- **Attack steps:** Copy the committed `features`, `secpol`, and `trace` run folders to `build/r2-features/`. Immediately after the valid `FEATURE resmgr PASS reason=...` line in the features copy's `serial.log`, insert `FEATURE resmgr PASS` (missing the required `reason=` field). Leave the valid line and all other files unchanged. Run `python -B host/features_table.py` on the three copied folders.
- **Observed result:** Exit 0, **9 PASS rows and 0 INCONCLUSIVE rows**; the resource-manager row remains PASS. The parser recognizes the extra line as a FEATURE result but the table counts only lines matching the complete FEATURE regex, so it sees one instead of two. The run has inconsistent feature evidence and should give an INCONCLUSIVE resource-manager row. This is separate from first-round B-T02-07's failed-DONE attack.

## Other probes and limits

- **A6 rule 10 and run-commit compilation:** Neither rule 9 nor rule 10 exists in `host/a6_check.py` here. `s5-plant-check.sh:32-48` still uses `git diff "$c" HEAD` and copies the current `target/include`; the first-round B-T02-03 already demonstrated the resulting worktree-source gap. I did not count that same mechanism again as a new finding.
- **Surviving mutant:** I attempted the host suite with `python -B -I tests/host/run.py tests/host`. On this Windows/UNC host it ran 286 tests but ended with 4 failures and 148 errors involving unavailable POSIX tools and host compiler execution. The suite's own `tempfile` calls selected the Windows user temp folder (path removed by the owner) despite my `TMP`/`TEMP` override; this violated the requested write boundary, and I stopped this line of testing. The run is not a valid `make host-test` comparison. I make no new surviving-mutant claim and did not run a target-only attack.
- **Claims audit:** I checked the principal A1–A3 and determinism/mutation claims against the committed run folders and the verifier paths. The earlier “own core”/independence issues remain in the first-round report and the absent R39–R41 revision; I found no distinct new claim mismatch in this checkout.
