# SP-02 E5d, the one-CPU measurement: the record

Builder: Opus 5.5 / xhigh. Instruction: NEXT.md number 60 (2026-12-01), verbatim in `../next-60.txt` (SHA-256
`1f67549e...`, the hash next.sh printed). A fresh session, started from `~/crashlab-resume.md`, in a shell without the
SDP (`compgen -e | grep -c '^QNX_'` printed 0). Compaction: none. The six boots are the owner's one command at
`5b31e28` (R324 listed `block-e5d.sh`, `bd2b9671...`); no build came first (stop 1's reuse, plan 2.1). This session's
first command ran at 20:10:04Z, after the block had ended (the last run.txt's `end_utc` is 20:02:57Z), and it ran no
build and no QEMU.

## 1. The verdict and R323's rule
**`E5d.c3_1cpu=FAIL`: 2 of the 30 rows withheld (at most 1 is allowed), so R323's rule gives `D4.9=two-CPU`**
(`readout.txt`'s last two lines; `e5d_gate.py` at `f59f710`, the rule fixed there before the runs). All six runs were
counted (each `image=e5o`, started after `f59f710`'s committer time 19:45:20Z), and each gave `inputs=PASS`,
`complete=PASS` and 5 readable rows (`TESTS total=5 pass=5`). The driver reproduced T-04d's matrix-logblock verdicts
first (PASS). The 5 ms limit is not changed.

| Configuration | Runs (complete) | Rows | Largest lateness | p99 | Rows with a cycle over 5 ms | Rows withheld | simd STALL lines |
|---|---|---|---|---|---|---|---|
| E5d `e5o`: one CPU, normal, tracing off (counted) | 6 (6) | 30 | 10.020 ms (`e5o-20261201T195853Z` M2, cycle 603) | 1.499 ms | 2 | 2 | 0 |
| stop Q4c's `e5o` (`S-02/e5c/readout.txt`; not counted, Q-P2) | 2 (2) | 10 | 1.665 ms | 1.193 ms | 0 | 0 | 0 |
| E5 (a)'s `e5u`: two CPUs, normal, tracing off (`S-02/e5/readout-a.txt`) | 6 (6) | 30 | 32.232 ms | 1.516 ms | 3 | 3 | 2 |

- **The withheld rows**, each with one cycle over 5 ms inside its K1, K2 and K4 spans: `e5o-20261201T195652Z` M2,
  cycle 325, 5.063 ms; `e5o-20261201T195853Z` M2, cycle 603, 10.020 ms. Both are row M2 (`matrix_F1_as_C2`). No other
  row has a cycle over 5 ms; the largest elsewhere is 3.774 ms (`e5o-20261201T195652Z` M4, cycle 3). Per row (largest
  lateness; median of the runs' p99): `readout.txt`'s `e5d.counted: e5c.e5o.M<n>` lines.
- **The measured withholding rate (Q-P4), both counts:** two CPUs, 3 of 30 rows (E5 (a), `E5.c3=FAIL`); one CPU, 2 of
  30 rows (E5d). Stop Q4c's 0 of 10 one-CPU rows were seen before the rule and are data only.
- **What the result does not say.** It names no cause for the two late cycles (attributed to nothing). Six runs of
  five rows are one sample; whether a longer series gives the same rate is UNVERIFIED. The rule decides the CPU count
  from this sample only because R323 fixed it so before the runs; no rerun is chosen on this verdict (R314 Q-Q4a-5:
  a rerun is chosen on a run's health only, and all six runs met inputs and complete).
- **Scope:** `reference` matrix runs (M1-M5: committed fixtures f0, f1, f2, f3, f5) on stop Q4c's scratch image
  `image-e5c` (the lab's matrix image at `5d4586b` with `stage/ktrace-rows` = `none`), booted with the matrix run's
  QEMU line with `-smp 1` for `-smp 2` and the run folder's prefix (`readcheck.txt`'s `worddiff_01`..`worddiff_06`).
  The K cells come from checker-v7 with its run gate not run (R212). They describe the experiment and are never a
  verdict on a controller.
- **In emulation, under these assumptions** (Requirement 4.A, `docs/spec-v1.md`):
  - QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`, `/usr/bin/qemu-system-x86_64` sha256 `8a35ccba...`, each run.txt's
    `qemu=` line), TCG, 1 virtual CPU (`-smp 1`), 1 GiB, no `-icount`, no `sleep=`.
  - Host: Linux 6.18.58.1-microsoft-standard-WSL2 x86_64 on the owner's PC, memory with EXPO on Auto (R306). The block
    ran "with Docker Desktop quit" (NEXT 60); no `wsl -l -v` output is in NEXT 60. The host's other load is
    UNVERIFIED. This session had not started during the block (R318).
  - QNX SDP 8.0 (`ntox86_64-gcc (QNX8.0.0-rfe1c11236e8...-500) 12.2.0`, SDP make 4.4.1): stop Q4c's build record, the
    same file (`readcheck.txt`'s `build`).
  - The clock is the guest's `CLOCK_MONOTONIC`, read by simd. No host time is recorded per cycle. The virtual CPU
    speed is UNVERIFIED (not measured). Tick 10 ms. The limit is 5,000,000 ns, and exactly 5 ms counts as within it.

## 2. Commands and their outputs
- `python3 -I -B docs/evidence/SP-02/e5d/readcheck.py > docs/evidence/SP-02/e5d/readcheck.txt` (exit 0; a first try,
  `build/sp02/e5d-readcheck-try1.txt`, gave the same 80 checks PASS; the script's journal lines were then changed twice,
  data lines only): **`readcheck=PASS (80 checks)`**. It is stop Q4c's read check (`S-02/e5c/readcheck.py`) with stop
  1's values. It checks:
  - the build record (sha256 `cbe6d1e4...`, the one stop 1's reuse record names, which ends `reuse=YES`);
    `commit=5d4586b`; one `trial=SAME`; `trial_ifs_listing=same`, `trial_ifs_image_lines=ok`, `trial_ifs_files=same`,
    `trial_build_date=ok`, `trial_build_files=same`; `build_q4c=OK` last; `script_sha256=b0ee00de...`;
    `e5c_vs_clone_image=stage/ktrace-rows`; `e5c_ktrace_rows=none`;
  - the block's log: `block-e5d: HEAD 5b31e28` first; `run-block: block exit=0`; the run-time check PASS with `execs
    checked: 1255` and `pinned QEMU programs traced (locks/host-tools.lock): 12`; the owner's summary line; the kept
    block file is `e5d/block-e5d.sh` at HEAD (`bd2b9671...`);
  - each boot in NEXT 60's order: `qemu_rc=0 stop_how=guest done_lines=1`, the serial log's SHA-256 and size in the
    log, in run.txt and on disk; the printed word diff equal to the folder's `qemu-word-diff.txt`; `ref-qemu.txt` line
    3 of T-04d's matrix-reference `commands.txt`; 32 words each, 6 differ, after `-smp -drive -kernel -pidfile -serial
    -monitor` (`2` -> `1`, and the prefix `build/run/matrix-reference-20261119T175128Z/` -> the run folder); no
    `sleep=`, no `-icount`; the booted image files the record's; run.txt's record, script, `image=e5o`, folder and
    `repo_head` `5b31e28`;
  - R307: the record's `trial_ifs_checksums clone=[] trial=[]`, and `grep -c '^Checksums:'` 0 for the three raw
    listings;
  - the scripts tied to their blobs: `S-02/q4c/e5-run-q4c.sh` (`8c99e8e4...` at `dfc5464`) and `e5d/block-e5d.sh`
    (`bd2b9671...` at `f59f710`) the same blob at `5b31e28`, HEAD and in the working tree; `S-02/scratch/e5c_gate.py`
    (`a9bb705b...` at `dfc5464`), `S-02/scratch/e5_gate.py` (`77b52010...` at `0c8112a`) and `e5d/e5d_gate.py`
    (`23d4091a...` at `f59f710`) the same blob at `f59f710`, HEAD and in the working tree; the block's `# uses:` line;
  - R312: one `trial_shadow=ok guard1=ok guard2=ok guard3=ok` line as stop Q4c's; no field 2 of the 6 shadow files in
    the 37 inputs (`nofield2_q4c=PASS (4 of 4 pairs PASS)`).
  - Data: `git diff --name-only 5d4586b 5b31e28`: 209 paths, 0 outside `docs/` and `CLAUDE.md`. The image copies in
    each run folder still have the record's SHA-256s. Each run's wall time (run.txt): 59, 61, 61, 60, 61, 61 s.
- **The kernel log during the block (data).** Kernel times are mapped to UTC from the journal's boot list (boot 0's
  first entry 2026-12-01T16:35:06Z; S-02's lesson). The clock minus `/proc/uptime` would have put the boot 877 s
  earlier (printed, not used). The block's window, 19:56:52Z to 20:02:57Z, is about 12106 s to 12471 s of kernel
  time. The kernel log holds 0 I/O-error lines (0 in the whole log since this boot, 0 in the window; the journal's own
  kernel lines stored in the window: 1, no I/O error). It holds 12 journald "Time jumped backwards, rotating" lines;
  one is in the window: kernel time 12258.05 s, about 19:59:24Z by the boot list, stored by the journal at
  19:59:21.2Z (so the mapping is about 2.8 s off there). That moment falls inside run 3 (`e5o-20261201T195853Z`,
  19:58:53Z to 19:59:54Z), the run with the 10.020 ms cycle. Whether the two are related is UNVERIFIED: the serial log
  carries no host time per cycle, so the late cycle cannot be placed on the host's clock. Run 1's late cycle has no
  such line in its span.
- `python3 -I -B docs/evidence/SP-02/e5d/e5d_gate.py --rev f59f710 --work build/sp02/e5d/r1 --run
  ~/s02-scratch/q4c/runs/e5o-20261201T195652Z --run ~/s02-scratch/q4c/runs/e5o-20261201T195752Z --run
  ~/s02-scratch/q4c/runs/e5o-20261201T195853Z --run ~/s02-scratch/q4c/runs/e5o-20261201T195954Z --run
  ~/s02-scratch/q4c/runs/e5o-20261201T200054Z --run ~/s02-scratch/q4c/runs/e5o-20261201T200156Z` (exit 0; output
  `build/sp02/e5d-readout-r1.txt`, copied byte for byte to `readout.txt`, 70 lines, the home folder 0 times). Its
  first lines: `e5d_gate.py`, `e5c_gate.py` and `e5_gate.py` `at_rev=same`, the older two also the same at `dfc5464`
  and `0c8112a`; `f59f710` is the last commit that changed `e5d_gate.py`; the checker-v7 archive `394396e7...` (the
  same as stop Q4c's readout).
- `python3 -I -B docs/evidence/SP-02/e5d/records_d.py > docs/evidence/SP-02/e5d/records.txt` (exit 0): 32 files in
  `records/`: per boot run.txt, qemu-line.txt, ref-qemu.txt, qemu-word-diff.txt and a serial excerpt without the od
  dumps (about 310 KB each); the block's log and guard record. Stop Q4c's build record, deploy manifest and 8 step logs
  are not copied again: each committed copy under `S-02/e5c/records/` is shown to be its source today. No serial log,
  image or binary is copied. 0 lines naming a shadow user in each serial log; `grep -c STALL` over the six excerpts: 0
  each.
- `python3 -I -B docs/evidence/S-02/e5c/nofield2_q4c.py <every new file of this step but this note and the check's own
  output>` > `nofield2-e5d.txt` (exit 0): 38 files, `nofield2_q4c=PASS (4 of 4 pairs PASS)`.

## 3. Files
`../next-60.txt`, `readcheck.py` + `readcheck.txt`, `readout.txt`, `records_d.py` + `records.txt` + `records/` (32),
`nofield2-e5d.txt`, this note. Every file's SHA-256: `../e5d-files.sha256`.
