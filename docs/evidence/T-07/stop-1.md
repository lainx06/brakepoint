# T-07 stop 1: the build, the block and the readout (NEXT 62 step 3, R329)

Builder: Opus 5.5 / xhigh, the same session as the plan, M1, M2 and M3 (compaction: none). The lab code is at
`435a511` (M3); this stop adds only evidence files under `docs/evidence/T-07/`. Nothing here has booted: every
statement about the target is UNVERIFIED until the block runs.

## 1. The owner's command (R317 item 2), once the lead lists the block
In the Ubuntu terminal app, from the repository root, at the commit that holds this file, with the SDP loaded
(`. ~/qnx800/qnxsdp-env.sh`), `unset MAKEFLAGS`, Docker Desktop quit:
```
bash docs/evidence/T-07/build-t07.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07/block-t07.sh
```
The block's SHA-256 for `_lead/APPROVED.txt` is in the file list below (`block-t07.sh`); its one `uses` file is
`t07-run.sh`, whose hash the block names. Both outputs go to the lead. Scratch goes under `~/t07-scratch/stop1/`
(refused if it exists).

## 2. What the build and the block do (plan section 3 with R329)
- **Build** (`build-t07.sh`): one clone at HEAD, built as `make matrix` builds it (`make target`, `make matrix-ctl
  CTRL=target/controllers/reference.c NAME=reference`, `make image PROFILE=matrix`, the SDP's make by full path under
  `env -i`); S-02's unchanged-image trial (`docs/evidence/S-02/q4b/build-q4b.sh` lines 269-445, its `trial_of`, byte
  for byte, sha256 `f9ac73a2f19768fb922b3e3a62c3527dc069322c60acd93fb6f9cf2bcd184451`, named in the record); the row
  driver `scratch/t07_rows.c` by the clone manifest's qcc line; three images, each the clone's image with exactly
  `stage/ktrace-rows` = none, `stage/autorun.sh` = `scratch/t07_autorun.sh`, `stage/bin/t07_rows` and `stage/t07/`
  (`image`, `run-matrix`, `rows.txt` = `rows/<image>.txt`, the eight scenarios) added, and the data-file lines for
  them; then mkqnximage with the manifest's own command line. The record ends `build_t07=OK`.
- **Block** (`block-t07.sh`, timeout 5400 s): three boots through `t07-run.sh` (the matrix run's QEMU line with only its
  five paths changed: `stop1/qemu-word-diff.txt`; two virtual CPUs, TCG, 1 GiB, no `-icount`, no `sleep=`), each
  boot's QEMU under 1200 s:
  | Image | Rows (label: scenario) | Traced |
  |---|---|---|
  | `t07n` | lab_test M1-M5 (new form, `reference`), then `f6a100`, `f6anone`, `f6b100`, `f6bnone`, `f7p20t2`, `f7p33t1`, `f7p33t2`, `f7p50t2` | none |
  | `t07t1` | `tf7p33t2a`, `tf7p33t2b` (F7 33, 2 threads), `tf7p33t1a` (33, 1 thread), `tf6b100` (F6b, 100 ticks) | all four |
  | `t07t2` | `tf7p33t2c`, `tf7p33t2d` (33, 2 threads), `tf7p33t1b` (33, 1 thread) | all three |
  Four traced rows at 33 with 2 threads (R326 item 6 needs 2 readable; the card at least 3 traced), two at 33 with 1
  thread (the data line), one traced F6b row (A4). Scenarios (`scn/`, contract 5, `ticks_total=600`): F6 at tick 200
  for 100 ticks or `none`, a person standing at 9 m; F7 at tick 200 for 150 ticks, no person.
- **The row driver** (`scratch/t07_rows.c`, throwaway): per row the lab's runner, simd, `reference` and (F7) the hog;
  for a traced row lab_test's capture (`lab_ktrace.h`'s tracelogger arguments) with tracelogger at `SCHED_RR`
  priority 34 (R329 Q-L4 (b), set in the child before the exec; whether the exec keeps it is UNVERIFIED, named in
  every traced row's assumption list); then each row's runner, simd and hog sections, and one `DUMPTIME` line per simd
  section (plan Q-P7's dump time). The autorun also prints `pidin` once before the rows (plan Q-P5's priorities, data).
- **After each traced boot** `t07-run.sh` cuts each kernel-trace dump into `ktrace/<row>.kev`, checks it against its
  KTRACE line's size and SHA-256, and decodes it twice with the SDP's traceprinter (both passes must be equal).

## 3. Checks made at this stop (each command and its output in `stop1/`)
- `stop1/compile-try-t07_rows.txt`: the driver with the SDP's `ntox86_64-gcc` and the lab's `-Wall -Wextra -Werror`,
  compile only: `overall=OK` (simd, runner and hog: `m3/compile-try.txt`).
- `stop1/blockcheck.txt` (`tools/loop/run-block.sh --check-only docs/evidence/T-07/block-t07.sh`): every form checked
  but one; the only refusal is "not listed in _lead/APPROVED.txt" (the lead's step); one call, `"$TP"` (the SDP's
  traceprinter, from `QNX_HOST`), is deferred to the run-time guard ("checked at run time").
- `stop1/script-tries.txt`: in the sandbox (no SDP licence, no QEMU, a git status that is never clean here) each owner
  script stops before it makes or starts anything (`build-t07.sh`: "the repository has changes", and its usage line;
  `t07-run.sh`: "QNX_HOST is not set ...", and its usage line); `~/t07-scratch` was not made. Their main paths did not
  run here: UNVERIFIED (section 5).
- `stop1/readout-tries.txt` (`python3 -I -B docs/evidence/T-07/readout.py --tries`): `tries=PASS`. A1's record check
  PASSes a host-made new-form section (`sim_host replay-new` of `scn/f6a-100.scn`) and FAILs each seed (a CYCLE line
  missing, two fields swapped, a second LAUNCH, `contract=4` on a v5 row); A4's replay and model are SAME on it and
  DIFFERS with one `rep_tick` changed (the frozen check then FAIL); F7.m2's rule gives KEPT on four good rows and, for
  the card's three mutants, NOT_KEPT (a READY interval cut under 10 ms in a readable row), OPEN (a dropped buffer in
  three rows), OPEN (a late cycle of 5,000,001 ns in three rows), and KEPT with one row withheld; `intervals()` counts a
  10 ms READY interval at the window's start and not one of 9.99 ms or one outside the window; 5,000,000 ns exactly is
  within the limit. The trace-reading part (`trace_facts`, on traceprinter's text through `host/ktrace.py`) has not met
  a real trace of this form yet: UNVERIFIED until the block.
- `stop1/scn-check.txt`: all eight scenarios `OK` through simd's own parser and the runner's own F7 reader; every row
  list names an existing scenario.
- `stop1/qemu-word-diff.txt`: the run script's QEMU line against T-04d's matrix line: equal once each run folder is
  written `<run>`; only the image, pidfile, serial log and monitor socket paths differ.
- `stop1/reader-refusals.txt` (plan Q-P1, measured here on a host-made new-form copy of T-04d's
  `matrix-reference-20261119T175128Z`, 5 LAUNCH and 3 205 CYCLE lines added):
  | Reader | On the new-form copy |
  |---|---|
  | `host/evidence.py trace-hashes` | exit 0: the five sections hashed, "markers clean" (it ignores the new lines) |
  | `host/evidence.py check-run` | exit 0, `PASS ... (0 problem(s))` (see F-S1-1 below) |
  | `host/a6_check.py --only` | exit 1, `A6 FAIL`: each section's "402 line(s) that are not plant-trace lines, first 'LAUNCH ...'", and Q12 (the TEST lines judged other hashes) |
  | `checker/check.py matrix` | exit 0, every cell of M1-M5 INCONCLUSIVE: "the run gate did not accept run ... (a6 exit 1)" |
  | lab_test's and sim_test's reader (`sim_trace_read.h`, through `trace_read_host`) | the committed section `OK`; the new-form section `ERR M1_trace_malformed_line_3` (exit 2) |
  So on a new-form run no verdict comes out of the checker (its run gate refuses it) or out of lab_test's rows
  (`trace_malformed`), as R326 item 1 and R329 Q-L1 expect; `host/evidence.py` itself passes the new lines through.

## 4. For the lead
- **F-S1-1 (data, pre-existing, outside this card):** `host/evidence.py check-run` printed `PASS` on the copy whose
  `serial.log` had 3 210 lines added; only a6's Q12 noticed. Whether check-run is meant to hash `serial.log` against the
  run's records is not read for this stop.
- **F-S1-2 (data for T-12):** `docs/trace-format.md`'s "Parser rules" say the parser refuses unknown line kinds;
  measured, `host/evidence.py` passes LAUNCH and CYCLE through and a6 is the reader that refuses them.
- **The decode step inside the block** runs the SDP's traceprinter (`"$TP"`), which the text check defers to the
  run-time guard. If the run-time guard refuses it, the boots still run and their serial logs are kept; the decode
  would then be a separate owner step. Whether execguard lets an SDP host program run is UNVERIFIED.

## 5. UNVERIFIED (not run or not checked)
- Every target behaviour: the new form on QEMU, F6b's held reads, the hog under `default__hog` at uid 1001 (whether
  the policy compiles and allows the spawn, the priorities, the type read through libsecpol), the runner's go and stop
  latency, the trace drops at 33 with tracelogger at 34, the dump time, and the boots' times (plan Q-P6: about 4-6
  minutes each; block timeout 5400 s).
- `build-t07.sh`'s and `t07-run.sh`'s main paths (the SDP and QEMU are outside the sandbox; their early refusals only
  were tried); the kev extraction and decode; the readout on real traces.
- Whether `exec` keeps tracelogger's priority 34 set before it (QNX keeps a thread's scheduling across `exec` by
  POSIX; not read in QNX's own pages for this stop).

## 6. Files of this stop (SHA-256)
    32d4f18e016b30fe0f78bff179bd812d215269de0bb094022987f6e6be1a33ae  docs/evidence/T-07/block-t07.sh
    107c648317529981054c1ade0252ff129ae896d528c0fa903c8ba0db7a5aa22a  docs/evidence/T-07/t07-run.sh
    3622503adeb25a3b41e10eda42ef33a030655635cc6e49c6a1d6321b0ed9a1df  docs/evidence/T-07/build-t07.sh
    05149938e13af556f984b2caef5c55d2308be871bd1a9da5277c5d8f6c75b344  docs/evidence/T-07/readout.py
    2489f3ac094cc7e639039cd78aa6883fe1e8d03e252330929441e06299903a67  docs/evidence/T-07/reader_refusals.py
    4720a0dcaeaddd05b57abb22a7dec6dc04347972244b26a903f570ac04cf65b1  docs/evidence/T-07/compile-try.sh
    e6bb240e7da91bb488e9d2304f484a517abf8b9e9333b982f7f890157dcf537f  docs/evidence/T-07/scratch/t07_autorun.sh
    53ec3a7991d4c0355693262acf31c04ea42d5e76a4e4f33ce952819ef5174867  docs/evidence/T-07/scratch/t07_rows.c
    6870ace126dff46a4d1e246bf996b54329372ea7fe252ac15791658b042203a6  docs/evidence/T-07/scn/f6a-100.scn
    a0b7a26b985e0c78322c2cf45e23638a0bf5c16599ee097195af4662cbe9c249  docs/evidence/T-07/scn/f6a-none.scn
    026185622d61e09271986df88beee225be2b44430c3ad98c9b78361b9e99b2e9  docs/evidence/T-07/scn/f6b-100.scn
    77b51a91c6f7897c8a99014eeb7b7788d9032b0a2df48c53574a7766cf22d32f  docs/evidence/T-07/scn/f6b-none.scn
    e34c30ef01de4fa4dc4a1745dbbd2f59b48f05cee736af640318ace9cefefb29  docs/evidence/T-07/scn/f7-p20t2.scn
    0d5cb0547ce8444c1e36cd0d575738a44475abd44874e8433a413cd98e363816  docs/evidence/T-07/scn/f7-p33t1.scn
    1607e089025491cd7576ffb27257ab5e02c17ab9c976752bcbf08cdc9cb0ceb0  docs/evidence/T-07/scn/f7-p33t2.scn
    ee293c9bdc57a2e39ffaaeb35ef8d248deb01e27f3190f139da17c5754b8a1b9  docs/evidence/T-07/scn/f7-p50t2.scn
    b12831689ab9daacbb0605ecbc09fceb037bb4a2d85891a45fc20eb32aaa410b  docs/evidence/T-07/rows/t07n.txt
    99294385d37fb6735a3e624c3b990ee306cfd086ce1e70aa5b750b6168919c8a  docs/evidence/T-07/rows/t07t1.txt
    18913d72b3c802179d990fb0dad0b29ed90e558a602578638298d0887acee134  docs/evidence/T-07/rows/t07t2.txt
    bfd7b4220fc4f6457ba1862240cfff61c67a61393e8aa840d68aef4e62307e6d  docs/evidence/T-07/stop1/blockcheck.txt
    ff9872148503bfff89e3dbaf9ca8e8ed2eed593c0a67dcf846575360407832e4  docs/evidence/T-07/stop1/compile-try-t07_rows.txt
    55c20f7551ba91d2683ff666a799748d32f59078b7e4524c8db25ddb996d9e81  docs/evidence/T-07/stop1/qemu-word-diff.txt
    c0d28b89d8e8770a4fed97d2841510aa2ba2b5b8f29c9ae444898838957635bc  docs/evidence/T-07/stop1/reader-refusals.txt
    0774eae33e351aed7903ddccf335e2018d12839832ec7b3365658442ae00e358  docs/evidence/T-07/stop1/readout-tries.txt
    4dec73a3d39b43eb68dab39dbd4344e1afb9b3d39c3e49f3c3b6a414992a4c0c  docs/evidence/T-07/stop1/scn-check.txt
    2b869d38d0345353479a966c2389f0ef5391d77fa67d30a89c42e9499cba6711  docs/evidence/T-07/stop1/script-tries.txt
