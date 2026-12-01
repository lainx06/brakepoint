# S-02 E5 at stop Q4c: the one-CPU runs and the shift-2 recordings: the record

Builder: Opus 5.5 / xhigh (R317 item 5). Instruction: NEXT.md number 55 (2026-11-30), verbatim in `next-55.txt`
(sha256 `6ae3b017...`, the hash next.sh printed). A fresh session, started from `~/crashlab-resume.md`, in a shell
without the SDP (`compgen -e | grep -c '^QNX_'` printed 0). Compaction: none. The build and the four boots are the
owner's one command at `5d4586b` (R320). This session's first command ran after the block had ended (the last
run.txt's `end_utc` is 02:13:46Z), and it ran no build and no QEMU.

## 1. What the runs give (data for D4.5 and D4.9's amendment; no verdict, R320 Q-Q4c-3)
From `readout.txt` (`e5c_gate.py` at `dfc5464`). The driver reproduced T-04d's matrix-logblock verdicts first (PASS).
All four runs gave `inputs=PASS` and `complete=PASS`, with `TESTS total=5 pass=5`.

| Configuration | Runs (complete) | Rows | Largest lateness | p99 | Rows with a cycle over 5 ms | Rows withheld | simd STALL lines |
|---|---|---|---|---|---|---|---|
| `e5o`: one CPU, normal, tracing off | 2 (2) | 10 | 1.665 ms (`e5o-20261201T020919Z` M5, cycle 251) | 1.193 ms | 0 | 0 | 0 |
| `e5r`: one CPU, shift-2 recording, tracing off | 2 (2) | 10 | 2.586 ms (`e5r-20261201T021023Z` M5, cycle 151) | 1.070 ms | 0 | 0 | 0 |
| E5 (a)'s `e5u` beside them: two CPUs, normal, tracing off (`../e5/readout-a.txt` lines 100-101) | 6 (6) | 30 | 32.232 ms | 1.516 ms | 3 | 3 | 2 (see below) |

- Per row (largest lateness; median of the runs' p99): see `readout.txt`'s `e5c.e5o.M<n>` and `e5c.e5r.M<n>` lines.
  Every row's largest lateness is under 1.7 ms, but `e5r`'s M5 (2.586 ms).
- `e5u`'s STALL lines: E5 (a)'s readout does not count them. `grep -c STALL` over the six committed `e5u` serial
  excerpts (`../e5/records-a/e5u-*/serial-excerpt.txt`) prints 1, 0, 0, 0, 1, 0: `STALL 13 37.024`
  (`e5u-20261130T181834Z`) and `STALL 156 41.298` (`e5u-20261130T185717Z`), the two late cycles `../e5/e5a.md` names.
  The same count over this stop's four excerpts prints 0 for each. simd prints STALL only for a gap over 30 ms
  (`../e5/e5a.md`).
- `replay.bin` sizes (run.txt, checked against the files on disk by `readcheck.txt`): 52,205,879 and 52,210,465 bytes.
  S-01's Rn2b recording was 242,044,503 bytes of another image (logblock, M5 traced), so the sizes are not compared.
  The files stay in `~/s02-scratch/q4c/runs/`, never committed (R320 Q-Q4c-2).
- Wall time per boot (run.txt `start_utc` to `end_utc`): `e5o` 64 s and 64 s, `e5r` 70 s and 69 s. S-01's figures
  (124 s for N1, 133-136 s for the recordings) were for the logblock image with M5 traced.
- **E5 stays FAIL** (c3, R319). The readout's last line says so and gives no E5 line of its own.
- **Scope:** `reference` matrix runs (M1-M5: committed fixtures f0, f1, f2, f3, f5) on one scratch image, `image-e5c`:
  the lab's matrix image at `5d4586b` with `stage/ktrace-rows` = `none` and nothing else changed (the build record's
  `e5c_vs_clone_image=stage/ktrace-rows` line). `e5o` differs from E5 (a)'s `e5u` in `-smp 1` and in the build (the
  lab's inputs are unchanged since E5 (a)'s build, stop-q4c.md F-Q4c-4). `e5r` is S-01's Rn2b QEMU line with only its
  two folders this run's (`readcheck.txt`'s `worddiff_02` and `worddiff_04`). The K cells come from checker-v7 with
  its run gate not run (R212). They describe the experiment and are never a verdict.
- **In emulation, under these assumptions** (Requirement 4.A, `docs/spec-v1.md`):
  - QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`, `/usr/bin/qemu-system-x86_64` sha256 `8a35ccba...`), TCG, 1 virtual
    CPU (`-smp 1`), 1 GiB, no `sleep=`. `e5o` has no `-icount`. `e5r` has `-icount shift=2,rr=record,rrfile=...` and
    S-01's blkreplay drives (each boot's `records/<run>/run.txt`).
  - In `e5r` the guest's clock follows QEMU's instruction count, not the host's clock. That is how QEMU documents
    `-icount`; the documentation was not re-read in this session (UNVERIFIED here). So `e5r`'s lateness is not a
    measure of host delays.
  - Host: Linux 6.18.58.1-microsoft-standard-WSL2 x86_64 on the owner's PC, memory with EXPO on Auto (R306). The
    owner quit Docker Desktop and saw `docker-desktop` Stopped in `wsl -l -v` during the block (NEXT 55; the full
    output is not in NEXT 55). The host's other load is UNVERIFIED. This session ran nothing during the block (R318).
    The kernel log has no I/O-error line in the block's window (section 2).
  - QNX SDP 8.0 (`ntox86_64-gcc (QNX8.0.0-rfe1c11236e8...-500) 12.2.0`, SDP make 4.4.1), the build record's lines.
  - The clock is the guest's `CLOCK_MONOTONIC`, read by simd. No host time is recorded per cycle. The virtual CPU
    speed is UNVERIFIED (not measured). Tick 10 ms. The limit is 5,000,000 ns, and exactly 5 ms counts as within it.

## 2. Commands and their outputs
- `python3 -I -B docs/evidence/S-02/e5c/readcheck.py > docs/evidence/S-02/e5c/readcheck.txt` (exit 0; first run,
  `build/s02/e5c/readcheck-try1.txt`, copied byte for byte): **`readcheck=PASS (67 checks)`**. It checks:
  - the build record (sha256 `cbe6d1e4...`, as the owner's build printed); `commit=5d4586b`; one `trial=SAME`;
    `trial_ifs_listing=same`, `trial_ifs_image_lines=ok`, `trial_ifs_files=same`, `trial_build_date=ok`,
    `trial_build_files=same`; `build_q4c=OK` last; `script_sha256=b0ee00de...` (the blob at `5d4586b`);
    `e5c_vs_clone_image=stage/ktrace-rows`; `e5c_ktrace_rows=none`;
  - the block's log: `block-q4c: HEAD 5d4586b` first; `run-block: block exit=0`; the run-time check PASS with
    `execs checked: 852` and `pinned QEMU programs traced (locks/host-tools.lock): 8`; the summary line; the kept
    block file is `q4c/block-q4c.sh` at HEAD (`8773f0c0...`);
  - each boot in NEXT 55's order: `qemu_rc=0 stop_how=guest done_lines=1`, the serial log's SHA-256 and size in the
    log, in run.txt and on disk; for `e5r`, `replay.bin`'s SHA-256 and size likewise, the sizes NEXT 55's, and
    `serial.log` the same inode as `serial.raw.log`; the printed word diff equal to the folder's
    `qemu-word-diff.txt`; the reference lines (T-04d's matrix-reference line 3; S-01's Rn2b `command.txt`);
    `e5o`: 32 words each, 6 differ, after `-smp -drive -kernel -pidfile -serial -monitor` (`2` -> `1`, and the
    prefix `build/run/matrix-reference-20261119T175128Z/` -> the run folder); `e5r`: 35 words each, 6 differ, after
    `-icount -drive -kernel -pidfile -serial -monitor`, the line equal after S-01's two folders are swapped;
    no `sleep=`; `-icount` only in `e5r`; the booted image files the record's; run.txt's record, script, mode,
    folder and `repo_head`;
  - R307: the record's `trial_ifs_checksums clone=[] trial=[]`, and `grep -c '^Checksums:'` 0 for the three raw
    listings (clone, trial, e5c; each 123 lines, each equal to build-q4c.sh's copy by `cmp`);
  - the scripts tied to `dfc5464`: `q4c/build-q4c.sh`, `q4c/e5-run-q4c.sh`, `q4c/block-q4c.sh`,
    `scratch/e5c_gate.py` are q4c-files.sha256's hashes at `dfc5464`, the same blobs at `5d4586b` and HEAD and in the
    working tree; `scratch/e5_gate.py` at `dfc5464` is `0c8112a`'s (`77b52010...`);
  - R312: one `trial_shadow=ok guard1=ok guard2=ok guard3=ok` line with 2 lines each, users `[rootish ctl_user]` and
    one line left out each; no field 2 of the 6 shadow files in the 27 inputs (`nofield2_q4c=PASS (4 of 4 pairs
    PASS)`; `nofield2_q4c.py` runs R313's `q3b/nofield2.py`, unchanged, once per pair).
  - Data: the kernel log has 60 I/O-error lines (sde/sdg, kernel times up to 15990.2 s, about 22:02Z on 2026-11-30),
    none in the block's window (about 30775.9 s to 31042.9 s); the newest kernel line (29393.4 s) is before the
    window. The owner's blockcheck line and machine note are printed as NEXT 55 gives them.
- `python3 -I -B docs/evidence/S-02/scratch/e5c_gate.py --rev dfc5464 --work build/s02/e5c/r1 --run
  ~/s02-scratch/q4c/runs/e5o-20261201T020919Z --run ~/s02-scratch/q4c/runs/e5r-20261201T021023Z --run
  ~/s02-scratch/q4c/runs/e5o-20261201T021133Z --run ~/s02-scratch/q4c/runs/e5r-20261201T021237Z` (exit 0; output
  `build/s02/e5c/readout-r1.txt`, copied byte for byte to `readout.txt`, 51 lines, the home folder 0 times).
- `python3 -I -B docs/evidence/S-02/e5c/records_c.py > docs/evidence/S-02/e5c/records.txt` (exit 0): 32 files in
  `records/`: per boot run.txt, qemu-line.txt, ref-qemu.txt, qemu-word-diff.txt and a serial excerpt without the od
  dumps (about 310 KB each); the build record, the clone's deploy manifest, the 8 step logs that are not empty, the
  block's log and guard record. No serial log, image, binary or `replay.bin` is copied. 0 lines naming a shadow user
  in each serial log.
- `python3 -I -B docs/evidence/S-02/e5c/nofield2_q4c.py <every file of e5c/ but this note and the check's own output>`
  > `nofield2-e5c.txt` (exit 0): `nofield2_q4c=PASS (4 of 4 pairs PASS)` over 39 files.

## 3. Facts and limits
- `e5c_ifs_listing_vs_clone=differ` (the build record) is data: `diff records/build-q4c-logs/dumpifs-list-clone.txt
  records/build-q4c-logs/dumpifs-list-e5c.txt` prints only lines 120-121, the `Image SHA512=` and `Image cksum=` lines
  (digests of every byte of the image; R304). `stage/ktrace-rows` is on the disk, not in the IFS. The booted files are tied to the record by SHA-256 (`readcheck.txt`'s `image_files_*`).
- R320 Q-Q4c-4's stated limit holds: with one image there is no second image to compare `local/` against after
  mkqnximage.
- UNVERIFIED: the host's other load during the block; the virtual CPU speed; whether two runs per configuration show
  the rate a longer series would show (no condition is read from them).

## 4. Files
`next-55.txt`, `readcheck.py` + `readcheck.txt`, `nofield2_q4c.py` + `nofield2-e5c.txt`, `readout.txt`,
`records_c.py` + `records.txt` + `records/` (32), this note. Every file's SHA-256: `../e5c-files.sha256`.
