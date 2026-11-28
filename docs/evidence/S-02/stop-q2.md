# S-02 stop Q2: E1's record; E2q's code, the owner's build and the block

Builder: Opus 5.5 / xhigh. Card `docs/tasks/S-02.md` with R299 (plan) and R307 (stop Q1c). Instruction: NEXT.md number
45 (2026-11-28). A fresh session, started from `~/crashlab-resume.md`; compaction: none. Every file of this stop is
under `docs/evidence/S-02/`; `locks/card` stays `T-04f` (R299 Q1). Nothing at this stop ran qcc, mkqnximage, dumpifs or
QEMU: the build and the boots are the owner's steps below. The one compile here used the SDP's `ntox86_64-gcc` in the
sandbox, as a try (section 2). A fork of this session (same model) drafted `q2/build-q2.sh`, `q2/e2-run.sh` and
`q2/block-q2.sh` under `build/` with the fake-tool try behind `q2/try-scripts.sh`. This session read all three in full
and moved them in. One message line of `e2-run.sh` changed after that (section 4).

## 1. E1: INCONCLUSIVE (the record, `c8fda98`)
- The checks before the readout (NEXT 45 steps 1-2, `e1/readcheck.txt`, `readcheck=PASS (12 checks)`): the build
  record's SHA-256 is the owner's `50f2f7f1...e100e`. The block's log has `run-block: block exit=0` and the run-time
  check PASS. Its QEMU word diff changes only the run folder's prefix in `-drive`, `-kernel`, `-pidfile`, `-serial` and
  `-monitor` (stop-q1.md section 3's expectation). **R307's read check:** `trial_ifs_checksums clone=[] trial=[]`, and
  `grep -c '^Checksums:'` printed `0` for each of the three raw listings.
- The readout (`e1/readout.txt`, `e1_readout.py --rev 88fa041`): `E1.inputs=PASS`, every case `INCONCLUSIVE the run
  did not complete: DONE lines 1, no ended section e1_srv`, **`E1=INCONCLUSIVE`**. The serial log (lines outside the
  od dumps in `e1/records/serial-excerpt.txt`): `e1_srv stderr: e1_srv: resmgr_attach /dev/e1 failed: Invalid
  argument`; the client gave up waiting for `/dev/e1` after 6007 ms; no case ran.
- The cause, as read from the QNX 8.0 C Library Reference (UNVERIFIED: no run has shown it): `e1_srv.c` calls
  `dispatch_context_alloc()` (line 457) before `resmgr_attach()` (461), whose attributes ask for 2 parts and 2048
  bytes (435-436). The `dispatch_context_alloc()` and `resmgr_attach()` pages say resmgr_attach then fails with
  EINVAL. simd attaches first (`target/sim/simd.c:809-860`). Scope, assumptions and the kept folders
  (`~/s02-scratch-try1`, `~/s02-scratch-try2`): `e1/e1.md`. Question Q-Q2-1.

## 2. The E2q package (this note's commit, before any build or run)
| File | SHA-256 | What it is |
|---|---|---|
| `scratch/e2_hang.c` | `0860d0eac7e59c08...` | the hang controller (NAME `e2-hang`) |
| `scratch/e2_crash.c` | `8470619916b7f304...` | the crash controller (NAME `e2-crash`) |
| `scratch/e2q_readout.py` | `5eb94b273820785d...` | E2q's readout; prints the `E2.q` rows, `E2.q=` and E2's own line `E2=` |
| `q2/build-q2.sh` | `272fde9c622fe093...` | the owner's build: two clones, the lab's own matrix build in each (no QEMU) |
| `q2/e2-run.sh` | `c029f0cb6485bf45...` | the block's `uses` file: one boot of one matrix image |
| `q2/block-q2.sh` | `76d1feb41ee9260e85556f31a36e1d33c957b22a5f6d4bb75d88bd58d295d06f` | the block for run-block.sh |
| `q2/blockcheck.txt` | `c419cd6ca265ad2d...` | blockcheck on the block, with an empty approval list |
| `q2/compile-try.sh`, `.txt` | `391cbd03...`, `59e2e7ba...` | TRY: both controllers compiled and linked with the SDP's gcc |
| `q2/try-scripts.sh`, `.txt` | `a90681dd...`, `f3efb8df...` | TRY: build-q2.sh with fake SDP tools; e2-run.sh's refusals |
| `q2/trial_gen.py` | `fc977fa89e118a47...` | makes the SYNTHETIC run folders of the readout's tries |
| `q2/readout_trials.py`, `readout-trials.txt` | `0aa51297...`, `dcbef7f3...` | TRY: the readout on 17 synthetic cases |
| `q2/readout-trials-mutant-a1trace.txt`, `-dhang.txt` | `88a4417a...`, `d7295906...` | TRY: the same with two seeded readout mutants |

- **The controllers** follow the plan's design (plan.md section 3, E2; R299 Q5). They use only `open`, `write`,
  `pause`, `signal` and `kill`. Their loop is `target/controllers/plain.c`'s: an open of `/dev/sim/motor` with
  retry, SCHED_FIFO 30, one command per 10 ms period (`ctrl_next_deadline`). They have no lidar, rule or log.
  `e2_hang.c` commands 500 mm/s. After its 100th successful write (`write()` returned the command's size, so simd
  writes an ACCEPT line), it sets SIGTERM to ignored and blocks in `pause()` forever, with the motor still open. The
  lease then runs out while the controller lives. `e2_crash.c` commands 500 mm/s and sends itself SIGKILL right after
  its third successful write. "At its third write" is read as that; see Q-Q2-3. The runner never sends SIGTERM. After
  simd ends it SIGKILLs the controller's group (`target/runner/runner.c:854`, read), so the hang ends then, or at M3's
  F2.
- **The build** (`q2/build-q2.sh <commit>`, the owner's): it refuses what `build-q1.sh` refuses (a GIT_ name, a make
  variable, no SDP, not HEAD, a dirty tree, an existing folder, under 10 GiB free or 2 GiB of memory). For each
  controller it makes one clone at HEAD under `~/s02-scratch/q2/<n>/clone`. In each clone it runs the lab's own three
  build steps of `make matrix` (`Makefile:622-638`), unchanged, with the SDP's make under `env -i`: `make target`,
  `make matrix-ctl CTRL=docs/evidence/S-02/scratch/e2_<n>.c NAME=e2-<n>` and `make image PROFILE=matrix`.
  `matrix-ctl`'s recipe runs the matrix input check and the freeze check itself. The record
  `~/s02-scratch/q2/records/build-q2.txt` checks:
  - the manifest says `profile=matrix` and names `e2-<n>` from that source;
  - the source's SHA-256 is the same in the manifest, the clone and HEAD's blob;
  - the controller binary's is the same in the stamp, the manifest and the file;
  - `ifs.bin`, `disk-qemu.vmdk` and the descriptor's one data file are the files the manifest hashes.

  `build_q2=OK` comes last. There is **no unchanged-image trial**: these images are the lab's own `make image`
  output. Plan section 2.2's trial is for a scratch image made by a second mkqnximage run, as E1's was.
- **The block** (`q2/block-q2.sh`, `# timeout: 3000`) runs `bash docs/evidence/S-02/q2/e2-run.sh hang`, then `... crash`.
  The second runs even if the first fails; the block exits 0 only if both did. `e2-run.sh` is `e1-run.sh` with these
  changes and the message of section 4, and nothing else (`diff` of the two, read):
  - one argument, `hang` or `crash`;
  - the record `build-q2.txt`, which must end with `build_q2=OK`;
  - the image files of `e2_<n>_ifs`, `_vmdk` and `_disk`;
  - the reference QEMU line, T-04d's matrix run's (`docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/commands.txt`
    line 3). It has the lab line's form: with each run's prefix (`build/run/<run>/`, 5 times in each) replaced by the
    same text, T-04d's lab line 3 and matrix line 3 are equal (`python3 -I -B`, `str.replace`, this session: `True`);
  - the run folder `~/s02-scratch/q2/runs/e2-<n>-<UTC>`, and a `ctrl=` line in `run.txt`.

  The QEMU options, the timeout (1200 s, the matrix run's), the stop order and the records are e1-run.sh's.
- **The readout** (`scratch/e2q_readout.py --rev <commit> --run <hang run> --run <crash run>`) refuses unless its own
  file is the blob at `--rev`. It condenses each raw serial log with `host/serial_dump.py` and parses it with
  `host/evidence.py`, both loaded from their blobs at `--rev`, as the lab's run path does. That also checks the
  guest's dumps of simd, runner, lab_test and `e2-<n>` against the manifest. It ties each run to the build record and
  the manifest to the committed source. Then it judges the 10 rows (M1-M5 of each run) by readings fixed in its
  docstring, written from R299's pass condition:
  - **A** (any one failing makes the row FAIL; they do not depend on the controller): simd complete (one SUMMARY with
    `lost=0 complete=1`, TRACE ticks 0..`ticks_total`); no record after `ticks_total`; no hard timeout (runner rc not
    3, EXIT `timeout=0`); the group gone (EXIT `group_gone=1`, controller not `running`); a SPAWN tick.
  - **D**, the design (failing with every A met: INCONCLUSIVE, the row does not show its case): e2-hang has exactly 100
    ACCEPTs, the last before `at_tick` in M3/M4. e2-crash has exactly 3 ACCEPTs, a WRITER close after them, EXIT
    `controller=signaled:9`, and the close before `at_tick` in M3/M4.
  - **B**, the inputs that name the case (failing: FAIL): the hang tick is the last ACCEPT, plus in M3/M4 one FAULT
    F2/F3 line at `at_tick` with `sent=1`. The kill tick is e2-crash's first WRITER close, plus in M3/M4 one FAULT line
    of the armed fault at `at_tick`; its `sent=` is printed as data, since the group is gone by then. The lease expiry
    is a TRACE `EXPIRED` or `DISCONNECTED` state after the last ACCEPT (hang) or at or after the close (crash).

  `E2.q` is FAIL if any row is FAIL, else INCONCLUSIVE if any row is or a run is missing, else PASS. **E2** combines
  `E2.q` with the committed `E2.h=FAIL` (`e2/e2h.txt`, R300), so **E2 = FAIL** whatever E2q gives. E2q decides
  whether the QNX rows add a FAIL, an INCONCLUSIVE or nothing. Why not E2h's `judge_row` unchanged: it needs a FAULT
  line with `sent=1` in every F2/F3 row. A controller already dead at tick 250 can't give that: e2-crash's M3/M4 would
  FAIL by design, though their kill tick is recorded as the WRITER close, which the pass condition names. See Q-Q2-2.
  Also printed as data: D2.6's input per run (the latest first ACCEPT plus the lease). No K verdicts are made on these
  runs (plan 2.2's R212 driver): E2's pass condition does not use them.
- **Tries** (none is a record of a build or run):
  - `q2/compile-try.txt`: `compile-try=PASS`. Both files compile and link with `-std=gnu11 -O2 -g -Wall -Wextra
    -Werror -Itarget/include` (exit 0 each, PIE executables for `/usr/lib/ldqnx-64.so.2`). Not qcc, not the build, not
    a run. A compile does not catch a fault like E1's, which only the boot showed.
  - `q2/try-scripts.txt`, part 1: build-q2.sh in a scratch git repository with FAKE SDP tools. These are shell
    stand-ins that write the stamp, manifest and image forms read from T-04d's committed matrix manifest; they are
    not the SDP's tools. Each of 9 refusals stops with its message. The full fake run reaches `build_q2=OK` with 0
    home-folder paths in its record. Four planted faults stop it: source hash, binary hash, another vmdk data file,
    and `ifs.bin` changed after the manifest. Part 2: e2-run.sh's 8 refusals that come before any run folder, among
    them an image file that is not the record's, which runs after the QEMU lock, accel, disk and memory checks. Each
    stops with its message and makes no `runs` folder.
  - `q2/readout-trials.txt`: `readout-trials=PASS (17 cases)`. The readout runs in a scratch clone (`build/s02/q2/rt/`,
    `git clone --shared`; the four files committed there as TRIAL ONLY; this repository unchanged) on synthetic run
    folders (`q2/trial_gen.py`). The cases: the pass case (10 rows PASS, `E2.q=PASS`, `E2=FAIL`); one planted change
    each for A1 (twice), A2, A3, A4, A5, D (twice), B1 (twice) and B2; a changed binary dump, a serial log that is not
    `run.txt`'s, two DONE lines, an unended section, and a missing crash run. Each gives its expected rows, verdicts
    and reason. The mutant runs (`--mutant a1trace`, `--mutant dhang`) each end `readout-trials=FAIL` with exactly
    their case NOT as expected.
  - `q2/blockcheck.txt`: every check `ok` but check 1, the approval (`REFUSED: sha256 76d1feb4... is not listed`, as
    expected before the lead lists it). Both calls of `e2-run.sh` are a declared uses file; 7 run forms, 0 deferred, no
    icount value.

## 3. The owner's steps
**Step B, the build (no QEMU; R299 Q2).** In the Ubuntu terminal app (not VS Code's: R43), at the repository root,
with a clean tree at HEAD (this note's commit or a later ruling commit), one command at a time:
1. `. ~/qnx800/qnxsdp-env.sh`
2. `unset MAKEFLAGS` (qnxsdp-env.sh sets it; the build refuses it, R301)
3. `bash docs/evidence/S-02/q2/build-q2.sh HEAD`

It writes only under `~/s02-scratch/q2/` (refused if it exists). E1's folders under `~/s02-scratch/` are not touched.
It needs 10 GiB free and uses about 1-2 GB: two clones of about 260 MB and two builds (UNVERIFIED: E1's single build
was of that size). Its last line should be `build-q2: done: build_q2=OK; record ~/s02-scratch/q2/records/build-q2.txt
sha256 <hex>`. If it prints `build-q2: STOPPED: ...`, please send its last lines and the step log it names: the block
refuses a record without `build_q2=OK`.

**Step Q, the boots (QEMU), after the lead lists `q2/block-q2.sh`'s SHA-256
(`76d1feb41ee9260e85556f31a36e1d33c957b22a5f6d4bb75d88bd58d295d06f`) in `_lead/APPROVED.txt`:**
`tools/loop/run-block.sh docs/evidence/S-02/q2/block-q2.sh`. The block declares 3000 s, so run-block refuses a start
after about 22:49 New York time (R218).

Each boot checks the build record, the QEMU binary against `locks/host-tools.lock`, `tcg`, no other QEMU, 5 GiB free
and 3 GiB of memory. It prints the word diff of its QEMU line against T-04d's matrix line. The only expected
differences are the prefix `build/run/matrix-logblock-20261119T175705Z/` -> `~/s02-scratch/q2/runs/e2-<n>-<UTC>/` in
the `-drive`, `-kernel`, `-pidfile`, `-serial` and `-monitor` paths (UNVERIFIED until the run). It boots once under
`timeout --kill-after=10 1200` and stops by the guest's power-off, then the monitor's `quit`, then the pidfile's pid.

Expected, per boot: `e2-run: e2-<n>: qemu_rc=0 stop_how=guest serial_sha256=<hex> serial_bytes=<n> done_lines=1`.
Then `== block-q2 summary: e2-run hang exit=0 crash exit=0` and `run-block: block exit=0`. A boot should take under
about 6 minutes: T-04d's two matrix runs started 5 min 37 s apart, a build included (their folder names). The serial
log is larger than E1's, about 18 MB, because M5's kernel trace is dumped (`locks/ktrace-matrix`; T-04d's M5 `.kev`
is 5.98 MB).

**Then the builder**, in the sandbox: `python3 -I -B docs/evidence/S-02/scratch/e2q_readout.py --rev <this note's
commit> --run ~/s02-scratch/q2/runs/e2-hang-<UTC> --run ~/s02-scratch/q2/runs/e2-crash-<UTC>` into `e2/readout-q.txt`.
Each run's `run.txt`, `qemu-line.txt`, `ref-qemu.txt`, `qemu-word-diff.txt`, the build record, the two manifests and
the block's log go into `e2/records-q/`, with a serial excerpt that leaves out the dumps (as `e1/records.py` made).
No serial log, image or binary is committed.

## 4. Changes after a first check or try (A1)
- `q2/e2-run.sh`: the image-mismatch message writes the home folder as `~` (it printed the full path in
  try-scripts.sh's first try; e1-run.sh has the same line). The block's `uses` line follows (`de22cc0b...` ->
  `c029f0cb...`). One line each (`diff`); stricter.
- `q2/try-scripts.sh` is the fork's draft `try-build.sh` with these changes, made before its first run under this name:
  - its `sed` substitution of the try path is now a data replacement (T-01e lesson: a value pasted into sed's text is
    program text);
  - its sources come from `docs/evidence/S-02/`;
  - part 2 (e2-run.sh) was added.

  Its record equals its first try (`build/s02/q2/try-scripts-try1.txt`) but for the scratch commits' hashes, the times,
  the free disk and that message.
- `q2/build-q2.sh`: the fork's own fake try found one fault in its draft and the fork fixed it before the move:
  `awk ... -- "$1"`, where gawk read `--` as a file name.
- `q2/readout_trials.py`: the `--mutant` option was added after its first try. The cases and expected outcomes are
  unchanged, and the record's case lines equal the first try's (`diff`, no output).
- `scratch/e2_hang.c`, `scratch/e2_crash.c`, `scratch/e2q_readout.py`, `q2/trial_gen.py`: unchanged since their first
  try or check.

## 5. UNVERIFIED (not run in the sandbox: no SDP licence, no QEMU, a read-only home folder)
- `make matrix-ctl` run alone, outside `make matrix`. Its recipe has no parent-make check (`Makefile:640-679`;
  `host/build_tools.py` make-caller: CTRL and NAME are inputs), which was read, not run. Two of its checks were run here
  on the host (`env -i PATH=/usr/bin:/bin LC_ALL=C`, this session): `python3 -I -B host/freeze_check.py . T-04f` at
  `c8fda98` printed `lab_freeze=none`, `lab_freeze_changed_files=none`, `checker_v7=d416d11e...`,
  `checker_v7_changed_files=0`, exit 0. `python3 -I -B host/matrix_input.py build/s02/q2/rt/repo
  docs/evidence/S-02/scratch/e2_<n>.c e2-<n>` ran in the readout tries' scratch clone, where the two files are
  committed. It printed `matrix_ctl_name=e2-<n>`, `matrix_ctl_src=...` and `matrix_ctl_src_sha256=0860d0ea...` (hang)
  and `84706199...` (crash), exit 0 each. Neither ran in a clone at this note's commit. Also unverified: `make image
  PROFILE=matrix` in the clone, and the real manifest's line forms build-q2.sh reads, which were read from T-04d's
  committed manifest.
- The boots and the QNX behaviour the readout will judge, not assumed:
  - that e2-crash's SIGKILL to itself closes the motor as a `WRITER <t> close`, as the lab's F2 rows show for a kill
    by the runner;
  - that `pause()` with SIGTERM ignored holds e2-hang until the runner's SIGKILL;
  - that an armed F2/F3 on a group that is already gone gives a FAULT line with `sent=0`;
  - that each controller's writes are accepted, 100 and 3 of them.

  If any of these differ, the D readings make that row INCONCLUSIVE, or the A and B readings make it FAIL.
- The readout on real records: only synthetic tries so far.

## 6. Questions for the lead
- **Q-Q2-1 E1.** E1 is INCONCLUSIVE because of the scratch server's own fault. Recommended: re-run E1 after a fix of
  `e1_srv.c` that only moves `dispatch_context_alloc()` after `resmgr_attach()`, simd's order (a diff of a few lines
  for the lead first). The pass condition, `e1_readout.py` (`88fa041`), `e1-run.sh` and the block stay unchanged.
  This run's record stays E1's first run in the report, its red; the re-run would be the green.
  - The owner's fourth step B comes after E2q's readout, so that `~/s02-scratch/q2/` is not moved with E1's folders.
    Before it, the owner moves only E1's folders and record (`clone`, `image-trial`, `trial-cmp`, `e1-bin`,
    `image-e1`, `records`, `runs`) into `~/s02-scratch-try3/`.
  - Or E1 stays INCONCLUSIVE for S-02, and D6.2 and D9.5 have no S-02 result. Then E2's note that E1 case (f) stands in
    for a lidar read left unreplied (plan.md section 3, E2) is untested too.
- **Q-Q2-2 E2q's readings (section 2).** Recommended: accept them as written. Under them a design miss gives
  INCONCLUSIVE, and e2-crash's kill tick is its WRITER close, with its M3/M4 FAULT lines read for presence only. Or
  E2h's `judge_row` unchanged, under which e2-crash's M3 and M4 FAIL by design (`sent=0`).
- **Q-Q2-3 "At its third write"** (plan.md section 3, E2): read as right after the third successful write, so three
  ACCEPTs and then the SIGKILL. Recommended: yes. Or before the third write (two ACCEPTs), a one-line change.
- **Q-Q2-4 One block of 3000 s** (start by about 22:49 New York time). Recommended: yes. Or two blocks of 1500 s, one
  per controller.

## 7. Suite
- Before `c8fda98` (E1's record): `make host-test` 1560 tests PASS plus the tools folders P-01 56, P-01b 35, P-01c
  31, S-02 39, SP-01 62, T-01f 3, T-04b 42, T-04d 7, T-04f 4, 0 skipped, exit 0; then `make hero-test` 56 PASS, exit
  0 (`suite-e1.txt`); 0 kernel fault lines.
- Before this note's commit: `suite-q2.txt` (its lines are in the commit message).
