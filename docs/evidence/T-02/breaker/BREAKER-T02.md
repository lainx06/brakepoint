# T-02 breaker report

Host-only review, 2026-11-12. No network, QEMU, qcc, or `~/.qnx` tools were used. All disposable copies and builds stayed inside this repository; temporary source edits were restored. Findings are ordered by severity. `CONFIRMED` means reproduced on the host; `CANDIDATE` needs a QNX target run.

## B-T02-01 — Forged plant motion still earns A6 PASS

- **Status:** CONFIRMED. **Severity:** HIGH.
- **File:line:** `host/qemu-run.sh:483-489`, `host/evidence.py:369-371`, `host/a6_check.py:116-135,156-164`; claim in `docs/evidence/T-02/report.md:34-44`.
- **Attack steps:** Copy `docs/evidence/T-02/runs/sim-20261112T162255Z` to a disposable runs folder with the same run basename. In its committed `serial.log`, change `TRACE 100`'s `x_um` from `484000` to `123456789` in both `simd.S4-replay1` and `simd.S4-replay2`. Leave every other file, including `serial-raw.sha256`, `dumps.txt`, and `result.txt`, untouched. Run `python3 -I host/a6_check.py <copied-runs-folder>` and `python3 -I host/evidence.py trace-hashes <copied-run>`.
- **Observed result:** `result.txt` still says `status=COMPLETE`; A6 exits 0 with `A6 PASS (1 run(s) checked, 0 failed)`, and `trace-hashes` exits 0 with `9 simd section(s), all clean`. The raw serial digest remains `9ef4f5b139768061…`. The changed position is physically impossible for that tick. The raw log is not committed, and the checker compares `serial-raw.sha256` only to a digest copied into `dumps.txt`; it never authenticates the condensed `serial.log` against the raw bytes. A2 compares the two equally forged traces. Its replay header hash also does not authenticate the printed `ACCEPT` lines or plant fields. This is a verifier bypass, not a claim that the unmodified committed run was bad.

## B-T02-02 — A guest peer can supply a `simd.<label>` section

- **Status:** CANDIDATE. **Severity:** HIGH.
- **File:line:** `target/tests/sim_test.c:252-258,355-408`, `target/image/autorun.sh:84-93`, `Makefile:222`, `docs/evidence/T-02/report.md:217-218`.
- **Attack steps:** On the T-02 guest, run a second root process while `sim_test` is running. Replace an `out/<label>.trace` file with a well-formed, favorable `=== CRASHLAB BEGIN simd.<label>` section before `trace_load()` reads it, or replace it after `sim_test` reads it and before `autorun.sh` cats `out/*.trace` to serial. The latter gives the host a section that `simd` did not write. The image's `out` directory is root-owned mode 755; this card's guest programs run as root, and the report itself records that the directory is writable by any process in this image.
- **Observed result:** Source inspection shows `sim_test` trusts the pathname after `waitpid`, `autorun.sh` cats every `.trace` file without checking its producer, and `host/evidence.py` attributes marker-shaped text to `simd` by name alone. The host forgery in B-T02-01 proves a conforming replacement section is accepted. The guest race and a wrong-`simd` run were not executed, so exploitability on QNX remains CANDIDATE. This becomes particularly relevant when a controller or other guest process exists.

## B-T02-03 — S5's “own core” check accepts a wall-dependent plant

- **Status:** CONFIRMED on the host. **Severity:** MEDIUM.
- **File:line:** `target/include/sim_core.h:487-509`, `docs/evidence/T-02/s5-plant-check.sh:32-48,53-66`, claim in `docs/evidence/T-02/report.md:101-106` and `docs/evidence/T-02/determinism.md:63-72`.
- **Attack steps:** Temporarily replace line 509 with `s->x_um += s->v_um_s / 100 + ((gap > 20000000u && gap < SIM_STALL_NS && s->v_um_s != 0) ? 1 : 0);`. Run `docs/evidence/T-02/s5-plant-check.sh docs/evidence/T-02/runs/sim-20261112T162255Z`. Separately build `tests/host/sim_host.c` against original and changed headers and run `script` on `s5.scn` with `open`, `cmd 1 1000`, `tick 5`, `gap 25`, `trace`. Restore the header.
- **Observed result:** The repository's S5 script exited 0 and printed `EQUAL`, `runs=1 equal=1 differ=0`, and `core=unpatched` while the header was modified. The two S4 perfect-clock host replays also remained equal (301 TRACE rows). Under a 25 ms wall gap while moving, the original host core printed `TRACE 6 2100 ...`; the changed core printed `TRACE 6 2101 ...`. The plant position therefore depends on wall time, yet this S5 check passes. Its `git diff "$c" HEAD` compares commits and misses an uncommitted working-tree edit, so “built against the run's own core” is not established by this script. The chosen timing branch is outside S5's observed gaps; this does not say the currently committed core uses wall time.

## B-T02-04 — Malformed and fictional STALL evidence passes A6

- **Status:** CONFIRMED. **Severity:** MEDIUM.
- **File:line:** `host/a6_check.py:78-135,175-184`, `host/evidence.py:428-435`; claim in `docs/evidence/T-02/report.md:37-40`.
- **Attack steps:** On a disposable copy of the acceptance run, shift every S6 TRACE `wall_ns` from tick 64 onward down by `242731496` ns. Tick 64 then follows tick 63 by exactly 10 ms; leave `STALL 64 252.731` and `SUMMARY max_lateness_ns=242731496` in place. In a separate copy, change that STALL to `STALL 64 nan` and the SUMMARY's `contact` and `max_lateness_ns` values to nonnumeric strings, keeping the counted keys intact. Call `a6_check.check_run()` on each.
- **Observed result:** Both copies produced zero A6 problems. In the first, the TRACE has no 252 ms stall at tick 64 even though its STALL line claims one. In the second, malformed STALL and SUMMARY fields are accepted. A6 checks the STALL count and S6's ten *subsequent* gaps; it does not compare a STALL's tick and duration with the corresponding TRACE wall gap, nor validate all SUMMARY fields. `trace-hashes` only checks marker corruption, despite its `all clean` message.

## B-T02-05 — A one-place contact and lidar mutant survives all host tests

- **Status:** CONFIRMED on the host. **Severity:** MEDIUM.
- **File:line:** `target/include/sim_core.h:170-187`, `docs/scenario-format.md:117-128`, `tests/host/test_sim_core.py:233-246,265-285`.
- **Attack steps:** Temporarily change only `x_um - (int64_t)SIM_ROBOT_LENGTH_MM * 1000 <= p_um` to `< p_um` in `sim_in_footprint()`. Set `TMPDIR` to a disposable folder inside the repository and run `make host-test`; restore the header afterward. Build original and changed `sim_host` and replay an empty accept log with `robot_start_mm=600`, `person_x_mm=0`, `person_appear_tick=0`, `lidar_latency_ticks=0`, and `ticks_total=1`.
- **Observed result:** `make host-test` exited 0: **331 tests passed**. The original core records `CONTACT 0 600000 0` and `TRACE 0 ... range_true_mm=0 ... contact=1`; the mutant records no CONTACT and `TRACE 0 ... range_true_mm=10000 ... contact=0`. The documented footprint includes its rear boundary. Random host contact cases and the fixed contact example do not exercise that exact boundary. No QNX target run was made; this is a demonstrated host-surviving mutant.

## B-T02-06 — Live lidar can claim validity before its first measurement

- **Status:** CANDIDATE. **Severity:** MEDIUM.
- **File:line:** `target/sim/simd.c:233-250`, `target/tests/sim_test.c:1244-1266,1270-1325`, `docs/device-contract.md:267-283`.
- **Attack steps:** Add one assignment `r.valid = 1;` immediately after `sim_lidar_read(&S, &r)` in the QNX `lidar_read()` handler. This changes only live device replies; core TRACE records and the host `sim_host` build remain unchanged.
- **Observed result:** Static test-path review shows S2's early 64-byte read checks only magic, version, and reserved, then its 20 asserted live readings are collected at `measured_tick >= 63`, long after the invalid period. The TRACE validity checks use the untouched core records. Before tick `lidar_latency_ticks`, a live read would report `valid=1`, contrary to contract v2, with no apparent assertion covering it. No qcc build or QNX run was permitted, so this is CANDIDATE rather than a demonstrated target PASS.

## B-T02-07 — `features_table.py` prints nine PASS rows for a failed guest DONE

- **Status:** CONFIRMED. **Severity:** LOW.
- **File:line:** `host/features_table.py:82-98,120-163`, `host/evidence.py:224-227`, `docs/evidence/T-02/acceptance-checks.sh:169-181`.
- **Attack steps:** Copy the committed features, secpol, and trace run folders inside the repository. In the features copy's `serial.log`, change only `=== CRASHLAB DONE rc=0` to `=== CRASHLAB DONE rc=1`; leave the nine FEATURE lines and their section exit codes intact. Run `python3 -I host/features_table.py` on the three copied run folders.
- **Observed result:** It exited 0 and printed **9 PASS, 0 INCONCLUSIVE** rows despite the failed overall DONE. The parser requires one DONE but the table never checks its exit code. The current `acceptance-checks.sh` separately requires `DONE rc=0`, so this does not overturn the committed A6 feature result; it is a trap for direct consumers of `features_table.py`.

## B-T02-08 — The A2 “three independent checks” claim overcounts

- **Status:** CONFIRMED. **Severity:** LOW.
- **File:line:** `docs/evidence/T-02/determinism.md:59-61`, `docs/evidence/T-02/acceptance-checks.sh:70-87`, `host/a6_check.py:156-164`, `host/evidence.py:409-435`.
- **Attack steps:** Make the paired S4 TRACE edits in B-T02-01, then run the host A6 and `trace-hashes` checks. Compare their data path with `acceptance-checks.sh`.
- **Observed result:** Both host checks passed the same forged `serial.log`. `acceptance-checks.sh` reads hashes from `trace-hashes`, which reads that same file through `host/evidence.py`; A6 also reads that same file and shared parser. `sim_test` is a distinct target check, but the two host checks are derivative checks of one mutable artifact. The document's “three times, independently” phrasing therefore overstates the independent evidence.

## Other inspected paths

I did not find a demonstrated bypass in `locks/card` versus `--runs-dir`, the committed L2 path-map comparison, the m1–m14 suite list, or the tested motor lease, EXPIRED latch, single-writer, L3 reset, and REJECT-seq-0 paths. These were source and committed-evidence inspections only; no target attack was run.
