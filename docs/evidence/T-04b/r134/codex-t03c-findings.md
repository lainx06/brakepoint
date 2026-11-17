# T-03c verdict-tooling review

## Finding 1 — CONFIRMED (high): motor WRITER and CLIENT records can contradict each other while a6 and K5 PASS

- **Location:** `host/a6_check.py:693-715, 1121-1124` (`client_problems` requires some CLIENT line for the controller but never pairs a motor write CLIENT with each WRITER open); `checker/evidence_in.py:223-230` validates CLIENT syntax but discards it before K5. `docs/trace-format.md:73` says a motor write open is a WRITER line followed by its CLIENT line.
- **Reproducer:** Copy `docs/evidence/T-03c/runs/lab-20261116T222413Z` to a scratch runs folder under its same run name. In `serial.log`, remove the sole `CLIENT 15 device=motor access=w pid=1024022 uid=1000 gid=1000 type=default__ctl` line from `simd.C9`, retaining that row's `WRITER 15 open ...` and its lidar/log CLIENT lines. Recompute `TEST C9 trace_sha256` using `host/evidence.py`'s `section_text('simd.C9', ...)` and `sha_text`. Run `python3 -I host/a6_check.py SCRATCH_RUNS --only lab-20261116T222413Z` with `GIT_*` variables unset. Observed exit 0: `A6 PASS run=lab-20261116T222413Z (acceptance)` and `A6 PASS (1 run(s) checked, 0 failed)`.
- **Second reproducer:** In another scratch copy, change C9's `CLIENT 1 device=motor access=r pid=1015828 uid=0 gid=0 type=default` to `access=w` without adding a WRITER line, then recompute `TEST C9 trace_sha256` as above. a6 again exits 0 with `A6 PASS`; `python3 -I checker/check.py matrix SCRATCH_RUN --rows C9` exits 0 and prints `C9 ... K4 PASS | K5 PASS`.
- **Expected / actual:** The first edit leaves a motor writer without its required CLIENT witness. The second says a client of type `default` was granted a motor write open with no WRITER record, contradicting K5's claim that only the controller received the motor. a6 should refuse both records and K5 should withhold PASS on the second; both tools accept the edited evidence. The printed TEST trace hash was updated, so this exercises the CLIENT checks. This is a host-side edited-record result, not proof of QNX behavior.

## Finding 2 — CONFIRMED (medium): a6 accepts a ctl refusal with `writer_held=1`

- **Location:** `host/a6_check.py:762-797, 659-673`. The new DENIED form check accepts either writer flag for `device=ctl`, and I1's refusal check tests only device, pid, type and result. `docs/trace-format.md:79` requires `writer_held=0` for a ctl refusal because ctl has no writer.
- **Reproducer:** Copy `docs/evidence/T-03c/runs/lab-20261116T222413Z` under the same name. In `simd.I1`, change its sole `DENIED 3 device=ctl pid=1126422 type=default__ctl result=EPERM writer_held=0` to `writer_held=1`; recompute `TEST I1 trace_sha256` from the edited section with `host/evidence.py`'s `section_text` and `sha_text`. Run `python3 -I host/a6_check.py SCRATCH_RUNS --only lab-20261116T222413Z` with `GIT_*` unset. Observed exit 0 and `A6 PASS run=lab-20261116T222413Z (acceptance)`.
- **Expected / actual:** This is a well-formed but self-contradictory ctl refusal record under the documented meaning. a6 should refuse it; it accepts it. This is a host-side edited-record result.

## Finding 3 — CONFIRMED (medium): a6 accepts a CLIENT line in a replay section

- **Location:** `host/a6_check.py:762-779, 1121-1124`. The new CLIENT validation checks form, tick and run version but permits CLIENT lines in `simd.C7-replay`. `docs/trace-format.md:122-123, 145-147` says a replay has no clients and does not reproduce CLIENT lines.
- **Reproducer:** Copy `docs/evidence/T-03c/runs/lab-20261116T222413Z` under the same run name. In `simd.C7-replay`, insert `CLIENT 0 device=log access=r pid=1 uid=0 gid=0 type=default` after `FAULT 0 F5 log_latency_ticks=8`, then recompute `TEST D1 trace_sha256` from the edited `simd.C7-replay` section using `host/evidence.py`. Run `python3 -I host/a6_check.py SCRATCH_RUNS --only lab-20261116T222413Z` with `GIT_*` unset. Observed exit 0 and `A6 PASS run=lab-20261116T222413Z (acceptance)`.
- **Expected / actual:** This replay-only section claims a live granted open that the replay did not make. a6 should refuse the impossible record; it accepts it. This is a host-side edited-record result.

## Prior findings 1-4 rechecked

1. **C1 fixed in the current gate.** In a local clone, the gate copied from this checkout with `--baseline-commit 61385e5 --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json` exits 0 before the edit (`8 of 8 cells equal`, `baseline gate: PASS`). Changing that previous run's `result.txt` from `status=COMPLETE` to `status=FAILED` makes it exit 1 with `GATE FAIL: ... result.txt changed since the record's commit ... in the working copy`. The literal old `--baseline-commit 4552fdc` command exits 1 even on the control (`does not guard target/include/lab_judge.h`; `gate being run is not the baseline's gate`); the `61385e5` control isolates the previous-run check.
2. **C2 fixed.** Focused tests on a scratch copy of the final T-03b run removed the 312-byte I1 probe section and, separately, changed `open_ctl rc=-1 errno=1` to `rc=3 errno=0`. Both now give a6 exit 1; the latter is read as I1 FAIL against the printed TEST I1 PASS.
3. **C3 fixed.** The portable `lab_judge_host` reproducer with `open_ctl:3:0` plus `signal_simd:not_attempted` now prints a combined `FAIL` with both reasons, instead of `INCONCLUSIVE`.
4. **C4 fixed for the original edit.** The final T-03b C9 section cut to two DENIED lines at tick 999, with the TEST hash recomputed, gives a6 exit 1; direct K5 on that row is `INCONCLUSIVE` because tick 999 is outside `0 .. 400`.

The focused recheck tests for C2-C4 ran 6 tests, exit 0. Eight additional negative-control tests made the new CLIENT, DENIED, I2 escape, and capacity guards reject their intended bad inputs (8 tests, exit 0). I found no new guard that passed every input tried. `git diff checker-v2 checker-v3 -- checker/rules.py` changes K5 only; K1-K4 are untouched.

## Not checked

No QNX guest or live policy/runner behavior was exercised. The new findings show acceptance of crafted host records; they do not show that simd emitted those records on target. I did not exhaustively enumerate every possible input or every new guard.

