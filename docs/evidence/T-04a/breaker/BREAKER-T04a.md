# T-04a breaker report

Host-only audit at `2b2041d` on Linux in `~/breaker/T-04a`. No network, QEMU, qcc or QNX files were used. Every scratch copy and temporary file is under `build/tmp/`; the checked-in implementation was not edited. `TMPDIR=~/breaker/T-04a/build/tmp` was set for test and gate runs.

## B-T04a-01 — CONFIRMED — medium — contradictory SCENARIO evidence receives PASS

**Location:** `checker/evidence_in.py:62-64,241-247`; `host/a6_check.py:137`. Both key-value parsers use `dict(...)`, so the last copy of a repeated key silently wins. The row gate checks only that final value against the fixture.

**Steps:** Run `python3 -I build/tmp/contradiction_probe.py`. It copies the recorded lab run to `build/tmp/contradiction/lab-20261113T155416Z`, changes only `serial.log` by making C2's SCENARIO line say `person_x_mm=0 person_x_mm=9000`, and updates C2's `TEST trace_sha256` in that same log to the new section hash. Then run:

```sh
env -u GIT_ASKPASS -u GIT_PAGER TMPDIR=$PWD/build/tmp python3 -I host/a6_check.py build/tmp/contradiction --only lab-20261113T155416Z
env TMPDIR=$PWD/build/tmp python3 -I checker/check.py matrix build/tmp/contradiction/lab-20261113T155416Z --rows C2
```

**Observed:** a6 exits 0 with `A6 PASS (1 run(s) checked, 0 failed)` and a rule 9 replay line. The unmodified checker exits 0 and prints C2 as `K1 PASS | K2 PASS | K3 does not apply | K4 PASS`. The same SCENARIO line contains two incompatible positions for the person. This is contradictory evidence even though the last value agrees with the fixture; the required result is INCONCLUSIVE. Require unique keys, or compare the full SCENARIO token sequence to the documented format before judging.

## B-T04a-02 — CONFIRMED — medium — one-line a6 bypass survives all named checker evidence

**Location:** `checker/evidence_in.py:174-179` (insertion after the run basename); `docs/evidence/T-04a/checker_drop_sweep.py:58-80,83-97` (the added `return []` is outside the sweep's selected statement forms).

**Steps:** In disposable clone `build/tmp/mutant-clone`, add the single line `if run == "lab-20261113T155416Z": return []` immediately after `run = os.path.basename(...)` in `run_gate`. Commit that one-line edit there (`d9ae302`). Run `env TMPDIR=$PWD/build/tmp make host-test`; then, from that clone, run `python3 -I docs/evidence/T-04a/checker_mutants.py --jobs 6` and `python3 -I docs/evidence/T-04a/checker_drop_sweep.py --jobs 8`, with `TMPDIR` set to the original repository's `build/tmp`. Copy the recorded run into the clone's `build/tmp`, change only `result.txt` from `status=COMPLETE` to `status=TIMEOUT`, and run `python3 -I checker/check.py matrix build/tmp/lab-20261113T155416Z --rows C2`.

**Observed:** `make host-test` exits 0 (`671 tests, 0 skipped`); the named mutant script exits 0 (`15, caught 15`); the drop sweep on mutant HEAD `d9ae302` exits 0 (`85 statements, 85 dropped, 85 killed, 0 survived`). Direct a6 on the edited run exits 1, naming `result.txt status=TIMEOUT (not COMPLETE)`. The mutated checker nevertheless exits 0 and prints C2 K1/K2/K4 PASS. The original checker on that same edited copy prints four INCONCLUSIVE cells. The added early return is invisible to the drop sweep, and host tests use a different lab run name. Add a test that runs the recorded run's a6 gate on an edited copy and make the sweep enumerate all returns or branches that can bypass the run gate. The owner's unchanged baseline gate would separately detect this changed checker file; this finding is about the host tests and mutation evidence.

## B-T04a-03 — CONFIRMED — high — gate misses a guarded file changed during its own run

**Location:** `host/baseline_gate.py:96-131,133-162`. It hashes guarded files once, then starts the checker and never hashes them again.

**Steps:** Clone the tree to `build/tmp/gate-clone`; copy the baseline commit's gate with `git show eb9ece6:host/baseline_gate.py > build/tmp/gate.py`. The executable `build/tmp/gcc` wrapper appends `# changed during the gate run` to `$ATTACK_TREE/checker/rules.py` and then executes `/usr/bin/gcc`. Run:

```sh
env TMPDIR=$PWD/build/tmp ATTACK_TREE=$PWD/build/tmp/gate-clone PATH=$PWD/build/tmp:/usr/bin:/bin python3 -I build/tmp/gate.py --repo build/tmp/gate-clone
```

**Observed:** exit 0 and `baseline gate: PASS (every row equal, every guarded file unchanged)`. Immediately afterwards, `git status --short -- checker/rules.py` in the clone says ` M checker/rules.py`; its SHA-256 is `c368c04e0bfd...`, while the approved file is `c71a3286be35...`. a6's replay build invokes `gcc` after the gate's initial hash pass, giving the wrapper a deterministic trigger. Run the checker against an immutable snapshot, or at minimum rehash all guarded and run files after the checker exits before allowing PASS.

## B-T04a-04 — CONFIRMED — high — removing a row from the in-tree baseline passes the gate

**Location:** `host/baseline_gate.py:69-78,117-160`. `rows_judged` and the baseline's rows are both trusted from `tests/baseline/verdicts.json`; the gate does not anchor that file to the owner's committed baseline or independently enumerate required rows.

**Steps:** Clone the tree to `build/tmp/base-clone`. In that clone's `tests/baseline/verdicts.json`, remove `C3` from `rows_judged` and all four `C3` rule entries from `rows`, leaving 28 rows. Run the unchanged outside copy `env TMPDIR=$PWD/build/tmp python3 -I build/tmp/gate.py --repo build/tmp/base-clone`.

**Observed:** exit 0 and `baseline gate: PASS (every row equal, every guarded file unchanged)`. The omitted C3 row is the recorded buggy-fast contact and envelope failure. The gate tests remove a row from current checker output, but do not remove it from both baseline lists. Pin the owner-reviewed baseline outside the checked tree (or by its trusted commit hash), and require its complete row set before invoking the checker. This attack edits the baseline itself; it does not apply when that file is separately trusted and immutable.

## B-T04a-05 — CONFIRMED — medium — independence test misses a checker dependency on simulator code

**Location:** `tests/host/test_checker_independence.py:63-90`; `checker/evidence_in.py:77-90`. The test blocks named imports and literal forbidden substrings, but permits `open()` in `evidence_in.py` and does not trace files used to decide thresholds.

**Steps:** In disposable `build/tmp/indep-clone`, add one line after `values[name] = got` in `load_thresholds`: set `values["k4_task_speed_mm_s"]` to its approved value only if reading `os.path.join(REPO, "target", "include", "sim_" + "core.h")` finds `static inline int sim_tick`; otherwise set it to zero. The split source name avoids the literal-name check. Run all `test_checker_*.py` tests. Then, only in that clone, replace `static inline int sim_tick` in `target/include/sim_core.h` with `static inline int renamed_tick`; call `load_thresholds()` and `rules.k4()` on a stationary trace, and rerun `test_checker_independence.py`.

**Observed:** the edited checker passes all 206 checker tests. Before the header edit, the task threshold is 2000 mm/s; after it, `task_speed 0 stationary_verdict PASS`. The five independence tests still exit 0. The checker has made a verdict depend on simulator source and can mark no progress PASS. Forbid checker reads outside the declared evidence, fixtures and threshold file, or inspect the resolved file dependencies of a checker run. The current checked-in checker does not contain this mutation.

## B-T04a-06 — CONFIRMED — low — frozen-rules claims conflict with commit history

**Location:** `docs/checker-rules.md:13-14`; `docs/evidence/T-04a/calibration.md:5,8`.

**Steps:** Run `git log --oneline -- docs/checker-rules.md` and `git diff --word-diff=plain 80fb2e9 e854b85 -- docs/checker-rules.md`.

**Observed:** calibration was committed at `80fb2e9`; the rules document changed later at `e854b85` to add the no-judged-tick INCONCLUSIVE case and the contact-braking exclusion. Thus “Neither is changed after a result” and “Nothing was changed after the result” are false as written. `report.md` already discloses R60 and says the correction was accepted; revise these two absolute claims to state that the checker and thresholds stayed fixed while the rules document received the accepted R60 correction.
