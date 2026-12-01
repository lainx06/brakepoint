# S-02 E5 at stop Q4b: the hog runs and D4.3's two runs: the record

Builder: Opus 5.5 / high (R317 item 5). Instruction: NEXT.md number 54 (2026-11-30), verbatim in `next-54.txt`
(sha256 `5e0135de...`, the hash next.sh printed). A fresh session, started from `~/crashlab-resume.md`, in a shell
without the SDP (`compgen -e | grep -c '^QNX_'` printed 0). Compaction: none. The build and the ten boots are the
owner's one command at `3c3a37f` (R319); this session ran no build, no QEMU and nothing during the block.

## 1. Verdicts (each is data for D4.9's and D4.3's amendments; E5's own line stays FAIL)
- **E5.c1 = PASS** (`readout.txt`: `E5.c1=PASS in each of the 4 hog-above runs every row with a cycle over 5 ms is
  withheld (20 rows), and each run has one`). In the 4 `e5ha` runs, all 20 rows had a cycle over 5 ms and all 20
  were withheld. 131 of their 132 late cycles were under a burst. Largest lateness 30.749 ms, p99 19.991 ms.
- **E5.c2 = FAIL** (`E5.c2=FAIL 1 row(s) withheld: e5hb-20261201T001205Z M3 (late cycles [3]; under a burst: no)`).
  In the 4 `e5hb` runs, 1 of 20 rows was withheld: M3, one late cycle (cycle 3, 12.191 ms), **under a burst: no**.
  - **E5 (a)'s base rate, beside it (R319 Q-Q4b-3):** with no hog, 3 of 30 tracing-off rows were withheld, each by
    one late cycle (`../e5/readout-a.txt`, R319). Here: 1 of 20 rows with the hog between. One late cycle from the
    host can withhold a row with or without the hog (CLAUDE.md, T-02 S5). The verdict is not weakened (R319).
  - Data: the late cycle is at `wall_ns` 47821108604 to 47842337263 (TRACE 2 to TRACE 3). Between those two lines,
    simd printed `WRITER 2 open uid=1000 gid=1000 type=default__ctl` and the controller's first motor-write CLIENT line
    (`records/e5hb-20261201T001205Z/serial-excerpt.txt`, log lines 38546-38549). The hog's bursts nearest to it:
    k=5 ended at 46234668540 ns (about 1.59 s before), k=6 started at 47935182030 ns (about 93 ms after). E5 (a)'s
    traced runs had four M3 rows late at cycle 3 or 4, near the controller's first opens (R319). Whether that is
    one cause is UNVERIFIED.
- **E5.d43 = PASS** (`E5.d43=PASS e5qa-20261201T001657Z: K1 FAIL (contact_tick 594) and K2 FAIL (first_break_tick
  510) kept; M5's late cycles [632] all after them; withheld: ['K4']; e5qb-20261201T001544Z: M5's first late cycle
  242 at or before K2's tick 510; K2 (FAIL) withheld`).
  - After run (`e5qa`): M5's only late cycle (632, 20.888 ms, under a burst) came after both breaking ticks. K1 and
    K2 stayed FAIL. Only K4, whose span reaches 700, was withheld.
  - Before run (`e5qb`): M5's late cycles 242 and 339 (both under a burst, the larger 29.986 ms) came before K2's
    tick 510, and K2 was withheld.
  - Data: this run's ticks (594, 510) are one tick earlier than T-04d's committed ones (595, 511).
- **E5 = FAIL** stands (R319): condition c3 failed at stop Q4a (`../e5/e5a.md`). The readout's last line says so and
  gives no E5 line of its own.
- **Scope:** E5.c1 and E5.c2 cover `reference` matrix runs (M1-M5: committed fixtures f0, f1, f2, f3, f5).
  E5.d43 covers row M5 of `logblock` matrix runs. The images are the lab's matrix image at `3c3a37f`, each built in
  its own clone, with tracing off. They differ from that image only in `stage/autorun.sh` (`scratch/e5_autorun.sh`),
  `stage/bin/e5_hog`, `stage/e5-hog`, `stage/ktrace-rows` (`none`) and the build file's lines for them (the build
  record's `<img>_vs_clone_image` lines). `e5ha` and `e5hb` differ from each other only in `stage/e5-hog`, and so do
  `e5qb` and `e5qa` (the owner's line 9). The gate is D4.1 (a) to D4.3 (a) as ruled (R255), read by
  `scratch/e5b_gate.py` and `scratch/e5_gate.py` at `66ade0a`, with R319's answers (Q-Q4b-2 to Q-Q4b-4). The K cells
  come from checker-v7 with its run gate not run (R212). They describe the experiment and are never a verdict.
- **In emulation, under these assumptions** (Requirement 4.A, `docs/spec-v1.md`):
  - QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`, `/usr/bin/qemu-system-x86_64` sha256 `8a35ccba...`), TCG, 2 virtual
    CPUs (`-smp 2`), 1 GiB, no `-icount`, no `sleep=` (each boot's `records/<run>/run.txt`).
  - Host: Linux 6.18.58.1-microsoft-standard-WSL2 x86_64 on the owner's PC, memory with EXPO on Auto (R306). R319
    Q-Q4b-6's machine check (`wsl -l -v`) was **not given** before the block (NEXT 54), so the host's other load during
    the block is UNVERIFIED. The builder ran nothing during it (R318). The kernel log has no I/O-error line in the
    block's window (section 2).
  - QNX SDP 8.0 (`ntox86_64-gcc (QNX8.0.0-rfe1c11236e8...-500) 12.2.0`, SDP make 4.4.1), the build record's lines.
  - The clock is the guest's `CLOCK_MONOTONIC`, for both simd's TRACE `wall_ns` and the hog's BURST times. No host
    time is recorded per cycle. The virtual CPU speed is UNVERIFIED (not measured). Tick 10 ms. The limit is
    5,000,000 ns, and exactly 5 ms counts as within it.
  - The hog ran as staged in all ten runs (`complete=PASS`: READY `status=ok` with the asked priority, policy and pin,
    END `status=ok lost=0 signal=15`). So the enforcing policy let the root-run hog take SCHED_FIFO 50 and 33 and set
    its runmask (stop-q4b.md F-Q4b-1 and F-Q4b-2, UNVERIFIED there, answered by these runs for this image only).

## 2. Commands and their outputs
- `python3 -I -B docs/evidence/S-02/e5b/readcheck.py > docs/evidence/S-02/e5b/readcheck.txt` (exit 0):
  **`readcheck=PASS (97 checks)`**. A try with the same checks gave the same verdict (`build/s02/e5b/readcheck-try1.txt`,
  before the kernel-log data gained its last two lines). It checks:
  - the build record `cbe8b246...` (the owner's), `commit=3c3a37f`, `trial=SAME`, `trial_ref=SAME`, `trial_lb=SAME`,
    `build_q4b=OK` last, the script `d3c5faa6...`, both images-differ lines, and the hog source `ef3036c0...`;
  - the block's log: `block-q4b: HEAD 3c3a37f`, exit 0, run-time check PASS with 2287 execs and 20 pinned QEMU
    programs traced, and the owner's summary line. The kept block file is `5f76103d...`, equal to HEAD's;
  - the ten boots in NEXT 54's order. Each has `qemu_rc=0 stop_how=guest done_lines=1`, and its serial log's hash and
    size equal run.txt's and the log's. The word diff in the log equals the run folder's. `ref-qemu.txt` is line 3
    of T-04d's committed `commands.txt` (reference or logblock, by image). Only the five paths' prefix differs;
  - R307: both `trial_ifs_checksums` lines say `clone=[] trial=[]`, and `grep -c '^Checksums:'` prints 0 for all
    eight raw listings;
  - the tie: build-q4b.sh, e5-run-q4b.sh, e5_hog.c, e5_autorun.sh, e5b_gate.py and (added) block-q4b.sh are
    `66ade0a`'s blobs, the same at `3c3a37f`, at HEAD and in the working tree. e5_gate.py at `66ade0a` is
    `0c8112a`'s `77b52010...`;
  - R312: both clones' `trial_shadow=ok guard1=ok guard2=ok guard3=ok` with the expected lines, users and left-out
    count, both `trial_build_files=same`. `nofield2_q4b=PASS (8 of 8 pairs PASS)` over the 62 inputs.
  - Data, no check (NEXT 54): the kernel log's 60 I/O-error lines (all on `sde` or `sdg`, at kernel times
    6950.3-15990.2 s, about 19:32Z-22:03Z on 2026-11-30 by today's clock offset). `kernel_log: 0 I/O-error line(s) in
    the block's window`. The newest kernel line (22864.0 s) is before the window's start (about 23349.1 s). journald's
    last "Time jumped backwards" line is at 19026.6 s. The UTC times are estimates: the wall clock was moved earlier in
    this boot. suite-e5a.txt's estimate of the same lines (19:48Z-22:24Z) used another reading of the clock.
- `python3 -I -B docs/evidence/S-02/scratch/e5b_gate.py --rev 66ade0a --work build/s02/e5b/r1 --run
  ~/s02-scratch/q4b/runs/e5ha-20261201T000558Z --run .../e5hb-20261201T000713Z --run .../e5ha-20261201T000825Z
  --run .../e5hb-20261201T000938Z --run .../e5ha-20261201T001051Z --run .../e5hb-20261201T001205Z --run
  .../e5ha-20261201T001317Z --run .../e5hb-20261201T001431Z --run .../e5qb-20261201T001544Z --run
  .../e5qa-20261201T001657Z > build/s02/e5b/readout-r1.txt` (exit 0), then copied byte for byte to `readout.txt`.
  This was the only readout run; `build/s02/e5b/r1` did not exist before it.
  - `e5b_gate.py` and `e5_gate.py` are their blobs at `66ade0a` (`at_rev=same`). The driver reproduced T-04d's
    matrix-logblock (`matrix.json byte-identical`, 25 of 25 cells): PASS.
  - Every run had `inputs=PASS` (5 dumps: e5_hog, lab_test, the controller, runner, simd) and `complete=PASS`. Bursts:
    70 in each `e5ha` run, 17 or 18 in each `e5hb` run, 4 in `e5qb` (2 per thread), 2 in `e5qa` (1 per thread).
  - simd's STALL lines (data, the excerpts): 28-33 in each `e5ha` run, 0 in each `e5hb` run, 2 in `e5qb`, 1 in `e5qa`.
- `python3 -I -B docs/evidence/S-02/e5b/records_b.py > docs/evidence/S-02/e5b/records.txt` (exit 0): 77 files in
  `records/`. They are the ten boots' run.txt, qemu-line.txt, ref-qemu.txt and qemu-word-diff.txt; the build record,
  both deploy manifests and both trial records; the 20 non-empty step logs; the block's log and guard; and ten
  dump-free serial excerpts (310-317 KB each). The empty step logs are listed, among them `qcc-e5_hog.txt` (qcc
  printed nothing on the hog under `-Werror`). No serial log names a shadow user. No file written holds the home
  folder's path, the login name or text in a shadow field 2's form.
- `python3 -I -B docs/evidence/S-02/e5b/nofield2_q4b.py docs/evidence/S-02/e5b > docs/evidence/S-02/e5b/nofield2-e5b.txt`:
  the committed folder itself has no shadow field 2 (the file's last line).

## 3. UNVERIFIED
- The host's other load during the block (the machine check was not given).
- Why the hog-between run's M3 was late at cycle 3, and whether E5 (a)'s traced M3 rows share that cause.
- The virtual CPU speed, and how far each burst moved simd's ticks beyond what the TRACE lines show.
- Whether the policy would let a non-root process take the same priorities (only root ran the hog).

## 4. Files (this folder)
`next-54.txt`; `readcheck.py`, `readcheck.txt`; `nofield2_q4b.py`, `nofield2-e5b.txt`; `readout.txt`; `records_b.py`,
`records.txt`, `records/` (77 files); this note. Every file's SHA-256 is in `../e5b-files.sha256`.
