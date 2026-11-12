# T-02 second-round breaker report

Host-only audit at `dcb80ac` on Linux/WSL2. `TMPDIR=$PWD/build/tmp`; no network, QEMU, qcc or `~/.qnx` tools. The R39–R41 fixes, including A6 rules 9 and 10, are present. CONFIRMED means the attack below ran on the host. No QNX target claim is made.

## B-T02-R2-01 — Wall time changes motion despite the source guard and all host tests

- **Status:** CONFIRMED on the host. **Severity:** HIGH.
- **File:line:** `tests/host/test_simd_source.py:63-105` (wall-side guard); `target/include/sim_core.h:567-584` (insertion point); assurance in `docs/evidence/T-02/report.md:149-154`.
- **Attack steps:** Save `target/include/sim_core.h`, then insert this single statement immediately before `s->last_wall_ns = wall;` in `sim_note_wall()`:

  ```c
  *(int64_t *)((char *)s + offsetof(struct sim, tick) + sizeof s->tick) += gap == 21000000u;
  ```

  With `TMPDIR=$PWD/build/tmp`, run `make host-test` and `python3 -I host/a6_check.py docs/evidence/T-02/runs --only sim-20261112T184819Z`. Build `tests/host/sim_host.c` with `gcc -std=c11 -O2 -Wall -Wextra -Werror -I target/include` before and after the edit. For each binary, run `script target/tests/fixtures/s5.scn` with input `open`, `cmd 1 1000`, `tick 5`, `gap 21`, `trace` (one command per line). Restore the header.
- **Observed result:** `host-test: PASS (367 tests, 0 skipped)` and `A6 PASS (1 run(s) checked, 0 failed)`. At tick 6, both traces have `v_um_s=60000` and `wall_ns=1071000000`, but the original has `TRACE 6 2100 60000 ...` and the mutant has `TRACE 6 2101 60000 ...` (`cmp_rc=1`). The one-place mutant survives the host suite and committed evidence while making position depend on a 21 ms wall gap. The guard looks for named rule fields in `sim_note_wall`; this offset write evades that textual check. Target behavior was not run.

## B-T02-R2-02 — S5 compiles a replacement commit while claiming the run commit

- **Status:** CONFIRMED. **Severity:** MEDIUM.
- **File:line:** `docs/evidence/T-02/s5-plant-check.sh:28-31,41-59`; provenance claim at lines 8-12.
- **Attack steps:** Under `build/tmp`, run `git init --bare -q build/tmp/fakegit`, write `$PWD/.git/objects` to `build/tmp/fakegit/objects/info/alternates`, and write the full hash of `2eaa949` to `build/tmp/fakegit/refs/replace/<full hash of 41c8e3d>`. Then run:

  ```bash
  GIT_DIR=$PWD/build/tmp/fakegit docs/evidence/T-02/s5-plant-check.sh docs/evidence/T-02/runs/sim-20261112T184819Z
  ```

- **Observed result:** Exit 0, `EQUAL ... core=41c8e3d:target/include` and `s5 plant check: runs=1 equal=1 differ=0`. It printed `target/include/sim_core.h at 41c8e3d: blob 424c8e39e23a`, while the unredirected command printed `blob 41562414a081`. Git replacement refs redirected both `git show` and the script's `git rev-parse` blob check to the older commit. The script therefore compiled a different core than the run commit's tree and still reported its provenance as the run commit. A6 rule 9 separately refuses `GIT_DIR`; this finding is specific to S5.

## B-T02-R2-03 — A malformed primary FEATURE result still prints PASS

- **Status:** CONFIRMED. **Severity:** LOW.
- **File:line:** `host/evidence.py:67`, `host/features_table.py:133-143`; required line format in `host/features_table.py:7`.
- **Attack steps:** Copy the committed features, secpol and trace run folders to `build/tmp/feature-runs/`. In the features copy's `serial.log`, change the existing resmgr result to `FEATURE resmgr PASS reason=open_read_stat_match BROKEN path=/dev/fc/rm ...`, leaving its other fields and all other files intact. Run `python3 -I host/features_table.py` on the three copied folders.
- **Observed result:** Exit 0; the resmgr row is `PASS` and includes `reason=open_read_stat_match BROKEN path=/dev/fc/rm ...`. `BROKEN` is neither `key=value` nor part of the `reason=` value, so the primary result line violates the documented format and should make that row INCONCLUSIVE. The regex accepts arbitrary trailing text. This is distinct from the previously known malformed *extra* FEATURE line, which was not retested or reported here.

## Other attempts and limits

I traced A6's acceptance-run replay checks for plant, STALL and SUMMARY lines, including fixture and live replay-source comparisons, but found no bypass that preserves a live section's WRITER/ACCEPT commands. The accepted limit of changing live commands and trace together is excluded. The committed mutation and determinism tables were compared with the run names and acceptance checks; no separate unsupported numerical claim was confirmed. All temporary source edits were restored; only this report and ignored scratch files under `build/` remain.
