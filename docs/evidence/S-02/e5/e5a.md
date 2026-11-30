# S-02 E5 (a): two-CPU normal, tracing off and on (stop Q4a's runs): the record

Builder: Opus 5.5 / high (R317 item 5). Card `docs/tasks/S-02.md` with R299 (plan), R314 (stop Q4a), R315 (pause),
R318 (T-01g's close). Instruction: NEXT.md number 53 (2026-11-30), copied verbatim into `next-53.txt` (SHA-256
`42460d5261c54fcc...`, equal to next.sh's printed hash). A fresh session, started from `~/crashlab-resume.md`, in a
shell without the SDP (`compgen -e | grep -c '^QNX_'` printed 0); compaction: none. Nothing here ran qcc, mkqnximage,
dumpifs or QEMU: the build (2026-11-30 03:47Z) and the block (2026-11-30 18:05-19:23Z) were the owner's.

## 1. Verdict
- **E5.c3 = FAIL** (`readout-a.txt`'s line `E5.c3=FAIL 3 rows withheld (at most 1 in 30)`): over the 6 tracing-off
  runs, 3 of 30 rows are withheld; the condition approved by R299 and R314 allows at most 1.
- **E5 = FAIL at this stop** (the readout's last line, by plan.md section 3 and R314: E5 is FAIL when one of its three
  conditions fails). Stop Q4b's hog conditions cannot change this line. They are still data for D4.9's amendment,
  which the lead drafts (CONTEXT section 5 step 3). Q-Q4b-1 in `../stop-q4b.md` asks whether Q4b's block still runs.
- **Scope:** D4.9 (a)'s third condition only, on `reference` matrix runs (M1-M5, committed fixtures f0, f1, f2, f3,
  f5) of the lab's own matrix image at `44c3dce`, differing only in `stage/ktrace-rows`. Gate: D4.1 (a) to D4.3 (a)
  as ruled (R255), read by `scratch/e5_gate.py` at `0c8112a` with R314's answers (Q-Q4a-1 to Q-Q4a-3). The K cells
  come from checker-v7 with its run gate not run (R212). They describe the experiment and are never a verdict.
- **In emulation, under these assumptions** (Requirement 4.A, `docs/spec-v1.md`):
  - QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`, `/usr/bin/qemu-system-x86_64` sha256 `8a35ccba...`), TCG, 2 virtual
    CPUs (`-smp 2`), 1 GiB, no `-icount`, no `sleep=` (run.txt of each boot, `records-a/<run>/run.txt`).
  - Host: Linux 6.18.58.1-microsoft-standard-WSL2 x86_64 on the owner's PC, memory with EXPO on Auto (R306). The
    host's other load during the block is UNVERIFIED. The builder ran nothing during it (R318).
  - QNX SDP 8.0 (`ntox86_64-gcc (QNX8.0.0-rfe1c11236e8...-500) 12.2.0`, SDP make 4.4.1), the build record's lines.
  - The clock is the guest's `CLOCK_MONOTONIC` (simd's TRACE `wall_ns`), and no host time is recorded per cycle. The
    virtual CPU speed is UNVERIFIED (not measured). Tick 10 ms; limit 5,000,000 ns (exactly 5 ms is within it).
  - Measure 2 comes from the deadline rebuilt from TRACE lines (no CYCLE lines exist). The overrun is not judged.
  - The traced rows ran under tracelogger (`stage/ktrace-rows` = `M1 M2 M3 M4 M5`); the untraced ones did not.

## 2. Commands and their outputs
| Step | Command (repository root) | Output | Result |
|---|---|---|---|
| read checks (NEXT 53 item 1) | `python3 -I -B docs/evidence/S-02/e5/readcheck.py` | `readcheck.txt` | `readcheck=PASS (86 checks)` |
| readout (item 2) | `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C python3 -I -B docs/evidence/S-02/scratch/e5_gate.py --rev 0c8112a --work build/s02/e5/readout-a --run ~/s02-scratch/q4a/runs/<run>` for each of the 12 runs, in the block's order | `readout-a.txt` | exit 0; `script_at_rev=same`; driver `PASS`; `E5.c3=FAIL`; `E5=FAIL` |
| records (item 2) | `python3 -I -B docs/evidence/S-02/e5/records_a.py` | `records-a.txt`, `records-a/` (74 files) | exit 0 |
| late cycles (data) | `python3 -I -B docs/evidence/S-02/e5/late_cycles.py` | `late-cycles.txt` | exit 0 |
| manifest (data, R318) | `env -i PATH=/usr/bin:/bin HOME="$HOME" LC_ALL=C timeout 300 python3 -I -B docs/evidence/T-01g/manifest_read.py docs/evidence/S-02/e5/records-a/clone-deploy-manifest.txt reference` | `manifest-read-a.txt` | `manifest_read=PASS` |
| no shadow field 2 in this folder | `python3 -I -B docs/evidence/S-02/e5/nofield2_q4a.py docs/evidence/S-02/e5` | `nofield2-e5.txt` | `nofield2_q4a=PASS (4 of 4 pairs PASS)`, 85 files read (every file of `e5/` then, this note's last edit included, but this output) |

What the read checks cover:
- **The build record.** SHA-256 `e6304fe8...c754` (NEXT 53's). It has one `commit=44c3dce...` line, one
  `trial=SAME` and `build_q4a=OK` last, and its `script_sha256` is `q4a/build-q4a.sh`'s blob.
- **The block's log.** First line `block-q4a: HEAD 44c3dce`, then `block exit=0`, the run-time check PASS (10772 execs,
  24 pinned QEMU programs traced) and the owner's summary line. run-block's copy of the block is `a5a482dc...`, which
  is `q4a/block-q4a.sh` at HEAD.
- **The 12 boots.** The run folders are NEXT 53's, in its order. Each boot has `qemu_rc=0 stop_how=guest
  done_lines=1`. The serial SHA-256 and size are the same in the log, in run.txt and on disk, in the owner's ranges.
  Each word diff is byte for byte the folder's file and changes only the run folder's prefix in the five paths.
  run.txt names the record, `e5-run.sh` `e44425a3...`, the image and `repo_head` `44c3dce`.
- **R307's Checksums check.** The record reads `trial_ifs_checksums clone=[] trial=[]`, and `grep -c '^Checksums:'`
  prints 0 for each of the 4 listings.
- **The tie.** `build-q4a.sh`, `e5-run.sh`, `block-q4a.sh` and `e5_gate.py` are the same bytes at `0c8112a`, at
  `44c3dce`, at HEAD and in the working tree, with stop-q4a.md section 5's hashes.
- **R312.** One `trial_shadow=ok guard1=ok guard2=ok guard3=ok` line (2 lines and users `rootish ctl_user` each side,
  1 line left out each side), `trial_build_files=same`, and no field 2 of the 8 shadow files in the 69 inputs.
- **R315's kept folder.** `~/s02-scratch-q4a-try1` (record `44ca7aad...`, last line `build_q4a=STOPPED make-image
  failed`) has no `runs/`, and no run.txt names it.

## 3. The readout's lines (data; `readout-a.txt`)
- **Driver:** `reproduce matrix-logblock-20261119T175705Z: matrix.json byte-identical ...; cells 25 of 25 equal; row
  rules equal; checker errors 0: PASS`, on the three-folder checker-v7 archive (sha256 `394396e7...`, R314 Q-Q4a-1).
- **Every run:** `inputs=PASS` (4 dumps, the record's staged lab_test, reference, runner and simd) and `complete=PASS`
  (`TESTS total=5 pass=5 fail=0 inconclusive=0`; `KTRACE-ROWS none` or `M1 M2 M3 M4 M5` with 5 matching dumps). All
  60 rows readable; no row refused and no checker error.
- **Withheld rows, tracing off** (each has one late cycle; `late-cycles.txt` gives the TRACE lines around it):

| Run | Row | Cycle | Lateness | Rules whose span holds it | simd's own STALL line |
|---|---|---|---|---|---|
| e5u-20261130T181834Z | M2 | 13 | 27.402 ms | K1, K2, K4 | `STALL 13 37.024` |
| e5u-20261130T185717Z | M1 | 156 | 32.232 ms | K4 | `STALL 156 41.298` |
| e5u-20261130T191010Z | M5 | 424 | 6.102 ms | K1, K2, K4 | none (the gap is 15.619 ms; STALL is printed above 30 ms) |

- **Withheld rows, traced** (5): M3 in four runs at cycle 3 or 4 (10.052, 9.017, 13.727, 12.881 ms).
  - In three of them the late cycle is the tick at which the controller (uid 1000, `type=default__ctl`) makes its
    first motor, lidar and log opens: the WRITER and CLIENT lines next to the late TRACE in `late-cycles.txt`.
  - In the fourth (e5t-20261130T183236Z, cycle 3) those opens come at tick 5, two ticks later (excerpt lines
    36138-36141).
  - No untraced M3 had a cycle over 5 ms.
  - The fifth is M2 of e5t-20261130T181946Z at cycle 15 (5.309 ms).
  - Why M3's start is late only when traced is UNVERIFIED (one reading; no trace was decoded).

**Per configuration** (the readout's lines):

| | e5u (tracing off) | e5t (every row traced) |
|---|---|---|
| runs, readable rows, judged cycles | 6, 30, 19200 | 6, 30, 19200 |
| largest lateness | 32.232 ms (e5u-...185717Z M1 cycle 156) | 13.727 ms (e5t-...184529Z M3 cycle 3) |
| 99th percentile, all cycles | 1.516 ms | 1.620 ms |
| rows with a cycle over 5 ms | 3 | 5 |
| rows withheld | 3 | 5 |
| per row, largest lateness (M1 M2 M3 M4 M5) | 32.232, 27.402, 1.787, 2.484, 6.102 ms | 2.367, 5.309, 13.727, 2.876, 2.487 ms |
| per row, median of the runs' p99 (M1 M2 M3 M4 M5) | 1.048, 1.257, 1.393, 1.148, 0.682 ms | 1.133, 0.888, 1.130, 1.494, 1.552 ms |

**Tracing overhead** (D4.9, data, e5t minus e5u; the readout's lines):
- 99th percentile: M1 +0.085, M2 -0.368, M3 -0.264, M4 +0.346, M5 +0.870 ms; all rows +0.104 ms.
- Largest lateness: M1 -29.865, M2 -22.093, M3 +11.940, M4 +0.392, M5 -3.614 ms; all rows -18.505 ms.
- Read as data only: each largest lateness is one cycle of one run, so its difference measures single events, not
  the tracer. The rows over 5 ms were 3 untraced and 5 traced (4 of the 5 at M3's start).
- Boot length (run.txt's start and end, the read check's data lines): untraced 65-73 s, traced 702-712 s. The
  difference is the kernel-trace dumps over the serial line, printed after the rows.

## 4. R318's item: the calibration manifest as the readout reads it
- **The readout's reading gives 0 problems:** all 12 runs are judged with the one clone manifest
  (`records-a/clone-deploy-manifest.txt`, sha256 `e8aeab3e...`, equal to the record's `clone_manifest`). checker-v7's
  `read_row` reads its `stage/bin/reference` and `stage/bin/simd` hashes against each row's RUN line, and none of the
  60 rows was refused (no `UNREADABLE checker-v7 refused the row`, no `the checker failed` line).
- **The run gate was not run** (R212: the readout replaces `evidence_in.run_gate`, and the judged serial log has its
  dumps left out). So the row gate and a whole a6 run on a calibration run folder stay **UNVERIFIED**, as R318 left
  them.
- **Data beside it:** T-01g's `manifest_read.py`, which runs a6's manifest reading and the row gate's two hash readings
  on the manifest alone: `a6_check.matrix_manifest_problems(manifest, 'reference'): 0 problem(s)`, one
  `stage/bin/reference` hash equal to `matrix_ctl_bin_sha256` (`58a0639d...`), `manifest_read=PASS`.

## 5. UNVERIFIED
- The host's load during the block, and whether the end-marker loop's reading of the growing serial log (F-Q4a-12)
  moved the traced rows' lateness.
- The cause of each late cycle. The two largest untraced ones are simd STALL gaps (37 ms and 41 ms) with nothing else
  in the excerpt around them.
- Why traced M3 is late near the controller's first opens (no `.kev` was decoded; the traces are not kept in the
  repo).
- The row gate and a6 on a calibration run folder (section 4).

## 6. Files
`next-53.txt`, `readcheck.py`, `readcheck.txt`, `nofield2_q4a.py`, `nofield2-e5.txt`, `readout-a.txt`,
`records_a.py`, `records-a.txt`, `records-a/` (74 files: 12 run folders of 5 files each, the build record, the clone
manifest, 10 build logs, the block's log and guard record), `late_cycles.py`, `late-cycles.txt`,
`manifest-read-a.txt`, this note. Their SHA-256s: `../e5a-files.sha256`. No serial log, image, `.kev` or binary is
committed (card scope 3).
