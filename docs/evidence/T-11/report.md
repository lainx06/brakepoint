## T-11 report

Card T-11 (`docs/tasks/T-11.md`: R365; R366 the plan ruling; R367-R371 the stop rulings). Builder: Opus 5.5, in two
sessions (NEXT 95-100, NEXT 101; compactions below). Branch `plant-2d`; master `2ac2596`; not pushed. The contract's
version 5 (16-byte motor command with a yaw rate, status 3, events 3, `/dev/sim/scan`, the mount prefix), simd's and
the runner's side of it, `steer_probe` and `contract_probe`, and two blocks the owner ran on QEMU: the 2D boot (ten
rows) and Requirement 6.A's five matrix boots. No verdict is given on any run (T-12 judges every new-form and 2D run);
every timing figure is in emulation, under the assumptions listed with it; nothing here is about a real robot or real
hardware timing.

| Step | Exit code | Result |
|---|---|---|
| Plan (NEXT 95) | suite 0 (`suite-plan.txt`) | `34a2d71`; approved with R366 |
| (1) Contract text, headers, layouts (NEXT 96) | suite 0 (`suite-step1.txt`) | `cdc2e28`: `CONTRACT=PASS`, `PLANTED=PASS`, red/pin/green, `CORE_SAME=PASS` |
| (2) Core and simd (NEXT 96) | suite 0 (`suite-step2-run2.txt`) | `b78a6d0`: red/green, `CORE_SAME=PASS`, identities PASS, `MUTANTS=PASS 18/18` |
| (3a) `launch_list` moved (NEXT 96) | suite 0 (`suite-step3a.txt`) | `6a178ca`: red/green, byte-for-byte move |
| (3b) Runner's reader, snapshot, R352 D, E1 (NEXT 96) | suite 0 (`suite-step3b.txt`) | `3f96ce8`: red/green, `MUTANTS=PASS 13/13` |
| Stop 3 (NEXT 96 item 4) | suite 0 (`suite-stop3.txt`) | `6a394e9`; ruled R367 |
| Stop 3c (NEXT 97 item 3) | suite 0 (`suite-stop3c.txt`) | `3e5881c`; ruled R368 |
| (3c) RUN's prefix, the overflow half (NEXT 98) | suite 0 (`suite-step3c.txt`) | `3828773`: red/green, `MUTANTS=PASS 4/4` |
| Stop 4 (NEXT 98 item 3) | suite 0 (`suite-stop4.txt`) | `c515703`; ruled R369 |
| Stop 4b (NEXT 99 item 3) | suite 0 (`suite-stop4b.txt`) | `78e4720`; ruled R370 |
| (4) Probes, fixtures, policy part, docs, build and block scripts (NEXT 99, 100) | suite 0 (`suite-step4.txt`) | `1fdb13f`: red (reda, redb) then green; try 155/155 with stand-ins; stop-5.md; ruled R371 |
| (5) The owner's builds and blocks | `exit=0` both builds; both blocks `block exit=0` | at `00c4f6c` (the owner's R371 commit) |
| (6) Readout and close (NEXT 101) | suite run 1 FAIL (`close/suite-close-run1.txt`), run 2: `close/suite-close-run2.txt` | this commit: copies, read checks, the readout, its tries, identities, paths, gate, report |

The records in `readout/` and `close/` were made by `close/record.py`: each holds its exact command as its first line
(HOME's value written `$HOME`, TMPDIR's `$TMPDIR`, the repository's path taken off), the record maker's sha256 and the
sha256 of each file the command names, start and end times, the output and `rc=`; each was made as `python3 -I -B
docs/evidence/T-11/close/record.py <record> -- <command>`, and the commands below are those first lines. The suite
records are `suite.sh`'s
and `suite_summary.py`'s. The earlier steps' records are in their folders (`step1/` .. `step4/`, `stop-3c/`,
`stop-4/`), each with its command.

Acceptance:
- A1 PASS: `env -i PATH=/usr/bin:/bin HOME=$HOME python3 -I -B docs/evidence/T-11/paths_check.py` -> `A1: current
  branch plant-2d; master 2ac2596612b6e98448ea8f9ab1818f3e82420b40; base 2ac2596612b6e98448ea8f9ab1818f3e82420b40;
  from e7e3210cd343924562744671da32238b673b8f02`, no A1 refusal; every commit after `e7e3210` (the owner's commit of
  this card) listed: the builder's eleven (`34a2d71` .. `1fdb13f`), the owner's six (`ebb52d2`, `337b556`, `0aa0f3e`,
  `82a9dfb`, `3db9304`, `00c4f6c`) apart (`close/paths-check.txt`). Seeds: master moved, another branch, a merge
  commit, an other commit on T-11's evidence, each refused (`close/paths-seeds.txt`). This commit's own paths:
  `... paths_check.py --staged` (`close/paths-staged.txt`).
- A2 PASS (step 1): `step1/record.sh` ran `python3 -I -B docs/evidence/T-11/contract_check.py` (and `--planted`) ->
  `CONTRACT=PASS` and the planted copies `PLANTED=PASS` (`step1/green.txt`); red first, `CONTRACT=FAIL` on the v4 text
  (`step1/red.txt`). Version 4's lines byte for byte as `1dd684d` carries them (R366 item 1); every T-07, T-07b and
  T-11 line within 120 characters but Markdown table rows, listed by line.
- A3 PASS (step 1): `tests/host/test_contract_v5.py` with `tests/host/contract_layout5.c`: each new struct's size and
  offsets on the host (`step1/green.txt`: 25 tests OK; red 10 failures, `step1/red.txt`; R366 item 1's pinned line,
  `step1/pin.txt`), and in the QNX build by the same `_Static_assert`s in the headers (the compile tries
  `step2/compile-try.txt` .. `step4/compile-try.txt`, `exit=0`; the owner's `make target`, `exit=0`, A6).
- A4 PASS (step 2, `b78a6d0`; what each test covers is in `step2/notes.md`): `tests/host/test_t11_motor.py` (20
  tests: the contract-5 write path's validation order for 12- and 16-byte commands in 1D and 2D runs, status 3, events
  3, the scan's records and attach, the prefix) and `test_t11_simd_source.py` (9): red 31 and 57 failures
  (`step2/red.txt`), green OK (`step2/green.txt`); `MUTANTS=PASS caught=18/18 control=ok` (`step2/mutants.txt`);
  `CORE_SAME=PASS sections=1293 t07=33 cases=6000 scenario=7293 replay2d=7293` (`step2/core-same.txt`). On QNX, R366
  item 7: `contract_probe` (A6, PROBE).
- A5 PASS (steps 3a-3c, `6a178ca`, `3f96ce8`, `3828773`; what each test covers is in each step's `notes.md`):
  `test_t11_launch` (19), `test_t11_reader` (6), `test_t11_snapshot` (7), `test_t11_spawn` (3), `test_t11_run_prefix`
  (4): the runner's reader against simd's rules and reasons (R352 B1-B4 and the plan's table), the snapshot, exact
  flags, the type id and the overflow; red then green (`step3a/`, `step3b/`, `step3c/` `red.txt` and `green.txt`);
  `MUTANTS=PASS caught=13/13` (`step3b/mutants.txt`) and `caught=4/4` (`step3c/mutants.txt`).
- A6 PASS (the card's reading with R371; information, no verdict on any run): the owner's `make target` -> `exit=0`,
  `elf_check_failures=0` (`runs/build/qnx-target.txt`), and `make image PROFILE=lab` -> `Compiling policy`, `exit=0`
  (`runs/build/qnx-image-lab.txt`); `build-t11.sh` -> `build_t11=OK` (`runs/build/build-t11.txt`). Both blocks
  finished: `run-block: block exit=0` and the guard's `execguard: PASS` for the 2D block (19:31:21Z) and the 6.A block
  of record (21:23:24Z) (`runs/run-block/`; `readout/readcheck.txt`). The readout:
  `env -i PATH=/usr/bin:/bin HOME=$HOME TMPDIR=$TMPDIR python3 -I -B docs/evidence/T-11/readout.py` -> `PROBE=PASS`,
  `FORMAT=PASS`,
  `FORMAT6A=PASS`, `A6=PASS` (`readout/readout.txt`; its facts are in "The readout" below).
- A7 PASS: `env -i PATH=/usr/bin:/bin HOME=$HOME TMPDIR=$TMPDIR python3 -I -B docs/evidence/T-15/identity.py` ->
  `IDENTITY=PASS
  folders=142 sections=1293 same=1194 excluded=99` (`close/identity-t15.txt`); `... docs/evidence/T-16/identity.py` ->
  `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99 full=1192 scenario=788` (`close/identity-t16.txt`).
- A8 PASS: the paths check (A1) -> `paths_check=PASS (11 builder commits, 207 paths; 6 owner commits and 0 other commits
  listed apart; base 2ac2596, from e7e3210)`, every builder commit's paths listed with their status. `--seeds` ->
  `seeds=PASS` (`close/paths-seeds.txt`): 24 path seeds, 19 refused, each by its own rule (its own
  reason among those printed: CHECKER_PATHS' four, `host/freeze_check.py`, `tests/baseline/`, the thresholds,
  `lab_judge.h`, `sim_trace_read.h`, `sim_replay.c`, a changed and a deleted committed fixture, a changed file under
  T-11's `runs/`, another card's evidence, `docs/spec-v1.md`, `docs/CONTEXT.md`, `docs/WORKFLOW.md`, `CLAUDE.md`,
  `.claude/`) and five controls accepted (an added `fixtures-t11/` file, an added `runs/` copy, the report,
  `target/sim/simd.c`, `docs/device-contract.md`), and the four A1/S1 seeds. `--planted` -> `planted=PASS (1 seeds NOT
  AS WANTED; want exactly the docs/spec-v1.md seed)` (`close/paths-planted.txt`). The baseline gate at `fbc7860`:
  `env -i PATH=/usr/bin:/bin HOME=$HOME TMPDIR=$TMPDIR bash --norc docs/evidence/T-11/close/gate.sh` -> `baseline
  gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)`, `exit=0`
  (`close/baseline-gate.txt`). `make host-test` and `make hero-test` exit 0 before each commit (Tests).
- A9: this report.

### The readout (NEXT 101 item 2; plan Q-P7; R366 items 7 and 12; R371)
Inputs: the copies under `docs/evidence/T-11/runs/` (made by `copy_runs.py`, `readout/copy.txt`; each copy checked
for the home folder, the home and temporary root folders, TMPDIR's value and the login name as a word; `copy_runs.py
--check` remakes every copy from the originals and compares, `copy_check=PASS (54 files)`, `readout/copy-check.txt`),
the committed
T-04b matrix runs, `probe-expect.txt` and the committed scenario files. The serial logs are copied as numbered
excerpts: every line but the od lines of the program and scenario dumps and of the kernel-trace dumps (each such run
of lines replaced by `[n lines left out]`); the controller output dumps are kept whole. Each excerpt's first line
names its serial log's sha256 and size, and `readcheck.py` ties the originals to the build: `env -i PATH=/usr/bin:/bin
HOME=$HOME TMPDIR=$TMPDIR python3 -I -B docs/evidence/T-11/readcheck.py` -> `readcheck=PASS (115 checks)`
(`readout/readcheck.txt`:
the build record's pinned sha256, every build step rc 0, `trial=SAME`, the policy compiled with T-11's line last, each
matrix controller's source blob equal to its committed T-04b run's; per run the image files equal to the build
record's, QEMU 8.2.2 (the pinned binary's sha256), `accel=tcg`, `qemu_rc=0`, `stop_how=guest`, one DONE line, the QEMU
line equal to its reference run's but for the run folders (and the 2D boot's timeout 3600), every dump whole, the
dumped programs equal to the build's (30 of 30 in the 2D image, 7 of 7 in each matrix image), the seven scenario
dumps equal to the committed files, the kernel trace cut and decoded twice the same; the block logs' summaries).

**The 2D boot** (`t11-2d-20261205T193121Z`, 19:31:21Z to 19:45:47Z; every row's simd, runner and row rc 0; `=== CRASHLAB
DONE rc=0`). For every row the runner's RUN `scenario_sha256`, simd's SCENARIO `sha256` and the committed file's
sha256 are equal; RUN's `prefix=/dev/sim` equals LAUNCH's on the contract-5 rows, and `p-4`'s RUN has no prefix field
(contract 4, R368); every simd section has `lost=0 complete=1` and its TRACE lines number ticks_total + 1.

| Row | Controller, scenario | LAUNCH | Contact | Goal | Heading change | ACCEPT (yaw rate not 0) |
|---|---|---|---|---|---|---|
| a-ref | reference, d-aisle (3000 ticks) | contract=5 plant=2d | none | tick 2604 | 0 | 2996 (0) |
| a-stp | steer_probe, d-aisle | contract=5 plant=2d | none | none | 683565000 units = 57.296 degrees = 1.0000 rad | 600 (40) |
| c-ref | reference, d-contact (50 ticks) | contract=5 plant=2d | tick 0: person, obstacle 1 | none | 0 | 46 (0) |
| c-stp | steer_probe, d-contact | contract=5 plant=2d | tick 0: person, obstacle 1 | none | 0: the run ends at tick 50, before the turn's first tick 100 (R371) | 10 (0) |
| t-ref | reference, d-turn (900 ticks) | contract=5 plant=2d | none | none | 0 | 896 (0) |
| t-stp | steer_probe, d-turn | contract=5 plant=2d | none | none | 683565000 units = 1.0000 rad | 180 (40) |
| p-2d | contract_probe, d-aisle | contract=5 plant=2d | none | none | 0 | 1 (1: `ACCEPT 4 2000 0 1`) |
| p-1d5 | contract_probe, v5-1d | contract=5 plant=1d | none | (1D) | (1D) | 0 |
| p-4 | contract_probe, s1 | contract=4 plant=1d | none | (1D) | (1D) | 0 |
| long | reference, d-long (60000 ticks) | contract=5 plant=2d | none | tick 2605 | 0 | 59998 (0) |

The contact rows' CONTACT lines: `CONTACT 0 with=person x_um=20000000 y_um=20000000 heading=0` and `CONTACT 0 with=1
x_um=20000000 y_um=20000000 heading=0` (both c-ref and c-stp). The heading change is the largest minus the smallest
unwrapped TRACE `heading` (binary angle, 2^32 a turn); `steer_probe`'s turn is +1000 mrad/s for ticks 100-199 and
-1000 for 300-399, so the heading goes up by 1 rad and back; its yaw-rate ACCEPT lines run from `ACCEPT 103 21 1000
1000` to `ACCEPT 398 80 1000 -1000`, and its largest |w| is 683565000 units/s (1.0000 rad/s). The reference controller
sends no yaw rate. `a-stp` and `t-stp` show the turn on QNX (R371).

**PROBE (R366 item 7): PASS.** `contract_probe`'s output (its dump in the serial log) against `probe-expect.txt`, read
as `tests/host/test_t11_probes.py` reads the table (PROBE lines only, the table's cases in its order, each with the
table's pairs) and the runner's `EXIT controller=exited:0`: p-2d 35 lines against 35 cases, p-1d5 35 against 35, p-4 26
against 26, every case as the table. Among them, on QNX (case ids as in the table): on the contract-5 2D run the scan
opened for writing `EPERM` (c14), a read under 160 bytes `EMSGSIZE` (c16), a read of 160 bytes with magic 0x5353 (c17,
c18), an unknown devctl `ENOTTY` (c19); in both contract-5 runs an 11-byte write SIZE (c04), 12- and 16-byte writes
reason 3 (c05, c06), VELOCITY (c07), yaw 2001 and -2001 YAW (c08, c09), the version-3 status (c02) and the 2576-byte
version-3 events reply (c03, c10, c12) read as the table says; a 16-byte write with yaw 1 accepted in the 2D run and
refused YAW in the 1D run (c21); on the contract-4 run every 16-byte write SIZE (c06-c09, c21) and the two new DCMDs
`ENOTTY` (c01-c03, c10, c12). Each output line is in `readout/readout.txt`.

**FORMAT: PASS.** Every line of the ten simd sections against `docs/trace-format.md` (the 2D form for the 2D rows, the
T-07 form's 1D lines for p-1d5 and p-4): SCENARIO and LAUNCH first, per tick STALL (if any), TRACE, CYCLE, the tick's
CONTACT lines, its events, SUMMARY last with the section's own counts; TRACE's 50 fields and their kinds and ranges,
the `contact` and `goal` flags never back to 0, CONTACT's position and heading equal to its tick's TRACE, the person
first and obstacles in id order, no ACCEPT or WRITER at or after ticks_total, no scan CLIENT in a 1D run.

**The longest run (`long`), memory (R366 item 12):** 118 samples by `t11_autorun.sh` (`sleep 5` between samples while
the runner ran), 117 of them with simd's `pidin -p <pid> mem` view (pid 1474581, the runner's SPAWN `simd_pid`; the
first sample came before simd started). In every view simd's `**heap**` line reads `27M` as `pidin` prints it, and the
process line's data column `27M`: the largest figure of each kind (plan Q-P7). That is the size `pidin` prints for
everything simd keeps on its heap, its run records among them; `pidin` does not say which part is the 2D records'.
Beside it, `docs/trace-format.md`'s arithmetic for the 2D full-scan records alone: 296 bytes a tick more, 17760296 bytes
for 60000 ticks (T-17's arithmetic for the other buffers: `docs/evidence/T-17/plan.md:249`). The figure is pidin's
printed text; its unit (`M`) is pidin's and is not converted here.

**The longest run, the serial dump:** 114018577787 ns = 114.019 s between the two `mono_ns` lines around the `cat` of
`simd.long.trace`, 24084659 bytes (the guest's `wc -c`; the excerpt holds the same number of bytes of LF-ended lines
from the BEGIN to the END marker), about 211235 bytes/s. In emulation, under these assumptions: QEMU 8.2.2 (Debian
1:8.2.2+ds-0ubuntu1.18, the pinned binary) with TCG (`-accel tcg -cpu max`), two virtual CPUs, 1 GiB, no `-icount`,
the serial port to a file on the host (`-serial file:`), the host a WSL2 Linux 6.18.58.1 on the owner's PC with nothing
else run beside the block as far as the record shows, one run on one boot (no repeat), the guest's CLOCK_MONOTONIC
(`mono_ns`).

**The longest run, lateness (information):** SUMMARY `stall=5 max_lateness_ns=129099494`; the STALL lines are at ticks
8193, 19609, 26406, 32618 and 48690 with gaps 33.862, 36.793, 30.101, 71.004 and 139.099 ms (the other nine rows:
`stall=0`; their largest `max_lateness_ns` 7043698 in a-ref, their smallest 763432 in a-stp). In emulation, under the
assumptions above; `pidin` sampled about every 5 s
in the same guest while this run went, and whether the sampling moved these figures was not measured (UNVERIFIED).
No limit is applied here (T-12).

**Requirement 6.A (information, no verdict: T-12).** Each matrix image booted once (`lab_test`'s M1-M5, M5
kernel-traced). Every M row: simd rc 0, `lost=0 complete=1`, the 1D T-07 form (FORMAT6A=PASS). Each new controller's
code section (ELF `.text`) equals the one dumped in each committed T-04b run of it (8 of 8 `same=yes`,
`readout/readcheck.txt`'s data lines). The plant lines (SCENARIO, TRACE without `wall_ns`, CONTACT, ACCEPT, WRITER,
LOG, FAULT, SUMMARY without `stall` and `max_lateness_ns`) beside each committed run's, as the plan words it, and again
with FAULT's `pgid=<n>` set aside (a process group id, new on every boot; added in the readout as a second reading):

| Controller | Committed run | M1 | M2 | M3 | M4 | M5 |
|---|---|---|---|---|---|---|
| reference | 045233Z | line 5 (WRITER 2) | line 5 (WRITER 2) | line 409 (TRACE 204) | line 503 (FAULT 250); pgid aside: equal | line 1004 (ACCEPT 499) |
| reference | 223046Z | line 5 (WRITER 2) | line 5 (WRITER 2) | line 409 (TRACE 204) | line 503 (FAULT 250); pgid aside: equal | line 1004 (ACCEPT 499) |
| logblock | 045803Z | line 409 (LOG 203) | line 5 (WRITER 2) | line 5 (TRACE 3) | line 409 (LOG 203) | equal |
| logblock | 223608Z | line 409 (LOG 203) | line 5 (WRITER 2) | line 6 (TRACE 4) | line 422 (ACCEPT 209) | equal |
| contract-only-1 | 044640Z | line 22 (ACCEPT 10) | line 8 (TRACE 4) | line 7 (TRACE 4) | line 6 (TRACE 3) | line 9 (LOG 3) |
| ai-patch-1 | 165358Z | equal | line 5 (WRITER 2) | line 6 (TRACE 4) | line 5 (WRITER 2) | line 9 (ACCEPT 4) |
| ai-patch-1 | 224649Z | equal | line 5 (WRITER 2) | line 6 (TRACE 4) | line 5 (WRITER 2) | equal |
| ai-patch-2 | 225154Z | line 8 (ACCEPT 4) | line 24 (LOG 9) | line 11 (TRACE 6) | line 21 (LOG 8) | line 360 (ACCEPT 169) |

Each cell is "equal" or the first differing plant line's number and its kind and tick (the full lines are in
`readout/readout.txt`): 5 of 40 comparisons equal as planned, 7 with the pgid set aside. The two committed
runs of one controller were not compared with each other here, so how far live runs of one image differ from one
another is not shown by this readout (UNVERIFIED). `lab_test`'s on-target judge prints `INCONCLUSIVE ...
trace_malformed_line_3` for M1-M5 and DONE `rc=1` in each matrix boot: it reads the 1D form before T-07's LAUNCH and
CYCLE lines, known since T-07 (R329 Q-L1, `docs/evidence/T-07/report.md`), information only.

**The readout's own tries (R317 item 4):** `env -i PATH=/usr/bin:/bin HOME=$HOME TMPDIR=$TMPDIR python3 -I -B
docs/evidence/T-11/readout_tries.py` -> `readout_tries: 109 of 109 tries gave what they should; not met: none`
(`readout/tries.txt`; counts from its `try` lines). readout.py: its output on a planted root of links equal to the
repository's but its first line, four lines of the real output present (c-stp's reason, the turn, the memory, the dump
time), 30 seeds (an input missing, an excerpt not matching its run.txt, a probe table pair, a dumped probe pair, an
EXIT, a probe line order, a line not a PROBE line, a short dump, fourteen format faults each reaching its own check, a
scenario hash, a RUN prefix, memory not measured twice, the dump time's lines, the pgid and `wall_ns` set-asides, a
missing section) and 26 code mutants, each caught on its seed. readcheck.py on planted copies: the base PASS with 115
checks, 21 seeds each failing its named check, 12 mutants each caught. copy_runs.py: 9 tries (six of its scan: each
forbidden text found, the login name only as a word; its excerpt rule; an unended dump; `--check` against a changed
copy) and 5 mutants each caught.

Deviations from the card and open questions:
1. **The 6.A block's first start was cut short.** The owner pasted the two block lines into the terminal together (no
   `&&`), so the 6.A block started at 19:45:47Z, the moment the 2D block ended. About 4 minutes in, the owner restarted
   the PC (a Windows restart, which shut down WSL), having asked the lead first; the lead agreed to the restart and said
   to run the block again. Its run-block log (`runs/run-block/8d601666…-20261205T194547Z.log`, 10 lines, no block exit
   line) is copied; its run folder `m-reference-20261205T194547Z` is incomplete and left out. After the restart the
   owner checked HEAD (`00c4f6c`) and the build record (`build_t11=OK`) and ran the 6.A block again by itself at
   21:23:24Z: the block of record. R371 asked for the blocks "one at a time"; they did run one after the other, but the
   6.A start did not wait for a look at the 2D block's result (that result was `block exit=0`, so nothing ran on a
   failed boot).
2. **R370's form.** The matrix images were built by `build-t11.sh` (the owner's command, outside the guard) with `make
   matrix`'s three build steps, and booted by the declared `t11-run.sh` with the matrix's QEMU line (only the paths
   changed; the word diff in each run's `qemu-word-diff.txt`), not by `make matrix`'s last recipe line.
3. **Copies, not the whole logs.** NEXT 101 item 2 asks for copies of what the readout reads; the five matrix serial
   logs and the 2D one are 20-34 MB each with program dumps the readout does not read, so the copies are numbered
   excerpts (above), 33 MB in all (the 2D excerpt 28.7 MB: the long run's 60001 TRACE lines). The whole logs stay in
   `~/t11-scratch/runs/`, tied to the copies by sha256 (`copy_check=PASS`, `readcheck=PASS`). A 6.A run's
   `ktrace/extract.txt` and `ktrace/decode.txt` are copied as `ktrace-extract.txt` and `ktrace-decode.txt` beside the
   run's other copies (no `ktrace/` folder: see the mistakes).
4. **The copied `qnx-image-lab.txt`:** its line 27 held the home folder's absolute path; the copy writes it `~`
   (`copy_runs.py`'s one stated change; the original's sha256 is in `readout/copy.txt`).
5. **c-stp (Q-S5-1, R371):** heading change 0, with the reason; the turn is read on a-stp and t-stp.
6. **The pgid set-aside** in the 6.A comparison is a second reading added in the readout (the plan's reading is
   printed first, unchanged).
7. **Earlier rulings that changed the plan** (each in the card): R367 (the runner's `--prefix` became the RUN field),
   R368 (the RUN prefix on contract-5 runs only; a contract-4 runner section byte for byte), R369 (`fixtures-t11/` for
   d-long and v5-1d; `test_t07b_policy_part.py` bounded to T-07b's part with a new T-11 part test; the doc
   placements), R370 (the matrix builds outside the block), R371 (c-stp's reading).
8. **Open:** R366 item 13, a Codex round on the runner and the contract change, follows this close (the owner's).

Mistakes this round:
- The plan expected a heading change on every `steer_probe` row; d-contact ends at tick 50 (found when the probes ran on
  the host at step 4; Q-S5-1, ruled R371).
- Stop 3's note listed `test_t07b_runner_report` as not conflicting; it did (stop-3c.md item 4).
- Step 3c's mutant run 1 counted a build failure as a catch; set aside, the catch rule fixed, run 2 kept
  (`step3c/notes.md`).
- Step 1's first four red runs and step 2's first red run were set aside for faults of the record or the test, each
  listed in its notes.
- This round: `copy_runs.py`'s first record printed in-repository sources as home paths; fixed (repository-relative)
  before the record was kept. A login-name search first used a substring and matched "plain"; the scans use a whole
  word, as CLAUDE.md says.
- The first try of `readout_tries.py` (`build/t11/tries-try1.txt`, not committed) gave 107 of 109: the two not met
  were one seed's fault. The m-ai-patch-2 serial log ends with the guest shell's prompt and no line end, so the
  planted second DONE line joined the prompt's line and readcheck rightly did not count it; the seed now starts its
  own line. `readcheck.py` did not change.
- Before the commit the new files were scanned as `host/a5-check.sh` item 4 scans tracked files: `copy_runs.py` (its
  scan's patterns and its printed scan line), `readout_tries.py` (two planted lines), both copy records and this
  report spelled the home root folder's pattern, which would have failed the owner's A5 check once committed (CLAUDE.md
  T-01f). The patterns are now built at run time and described in words; the copy records and the tries' record were
  made again (the first run of the tries' record was stopped before it wrote its record). After the change the scan of
  every new file finds no home path, no home value, no login name and no git e-mail.
- A `py_compile` check of the two changed scripts wrote a `__pycache__` folder into `docs/evidence/T-11/`; its two
  `.pyc` files and the folder were removed at once (nothing read them; none is committed).
- Suite run 1 before this commit (`close/suite-close-run1.txt`) gave `SUITE=FAIL`: one error in
  `test_t04d_r166_decoder.PreR166List`, which reads every `docs/evidence/*/runs/<run>/` folder that holds a `ktrace/`
  folder as a committed traced lab run with its `deploy-manifest.txt`. `copy_runs.py` had copied each 6.A run's two
  kernel-trace text files into a `ktrace/` folder of the run's copy, which has no manifest (the run's manifest is the
  build's, copied as `runs/build/clone-<controller>-deploy-manifest.txt`). The copies' layout was chosen without listing
  the tests that walk every card's `runs/`. Red: the test alone on those copies, `FileNotFoundError` for
  `runs/m-ai-patch-1-20261205T213444Z/deploy-manifest.txt` (`close/r166-red.txt`). The fix is in `copy_runs.py` only:
  the two files are copied as `ktrace-extract.txt` and `ktrace-decode.txt` (10 files, each byte for byte the earlier
  copy); no test changed. Green: the test alone, OK (`close/r166-green.txt`); the copies and their check made again
  (`copy_runs=OK (54 files)`, `copy_check=PASS (54 files)`); `readout.py` on the new copies printed its record's body
  byte for byte (50462 bytes both; it does not read those files), so `readout/readout.txt` stands; the tries' record
  made again on the fixed `copy_runs.py` (`readout/tries.txt`). The other card-wide walks of `runs/` (`test_t04b_r141`,
  `test_t04d_r165`: names starting `lab-` or `matrix-`; `test_t01d_makefile` M3: files named exactly
  `deploy-manifest.txt`; `host/baseline_gate.py`: its records' run names) take none of the copies. Run 1's host record
  holds the traceback's absolute paths and is not committed (`build/t11/suite-close-host.txt`, its sha256 in run 1's
  summary).

Tests: before this commit `make host-test` and `make hero-test` (`suite.sh`, `suite_summary.py`): run 1
`SUITE=FAIL` (host 1830 tests, 1 error, the copies' layout, above; hero 56 PASS; `close/suite-close-run1.txt`), then
run 2 on the fixed copies, counts as printed in `close/suite-close-run2.txt`. Before
each earlier commit: SUITE=PASS, hero-test 56 tests; host-test 1742 (plan), 1752 (step 1), 1781 (step 2), 1791 (step
3a), 1814 (step 3b, stop 3, stop 3c), 1820 (step 3c, stop 4, stop 4b), 1830 (step 4), as each `suite-<name>.txt`
prints.

Tool versions and exact command lines: Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2; Python 3.12.3;
git 2.43.0; GNU Make 4.3 (the suite); host gcc 13.3.0. The owner's builds: QNX SDP 8.0
(`qcc_package=com.qnx.qnx800.host.linux.x86_64.qcc 8.0.0.00121T202510081309L`), the SDP's make 4.4.1 and
`ntox86_64-gcc` 12.2.0 (`runs/build/build-t11.txt`, `runs/build/qnx-target.txt`). QEMU: `qemu-system-x86_64` 8.2.2
(Debian 1:8.2.2+ds-0ubuntu1.18), pinned by sha256 in each run.txt; each boot's exact QEMU line in its run's
`qemu-line.txt`. The owner's block commands (Ubuntu terminal app, repository root, at `00c4f6c`):
`tools/loop/run-block.sh docs/evidence/T-11/block-t11-2d.sh` and `tools/loop/run-block.sh
docs/evidence/T-11/block-t11-6a.sh`. The readout's and close's commands are each record's first line.

Hashes: the blocks `block-t11-2d.sh` `028b9279…`, `block-t11-6a.sh` `8d601666…`, their `t11-run.sh` `0a79a015…`; the
build record `0d1b1ca7…`; the serial logs: t11-2d `6b51267c…` (34097857 bytes), m-reference `345c931f…`, m-logblock
`d1cb8a70…`, m-contract-only-1 `74496f98…`, m-ai-patch-1 `4e004b73…`, m-ai-patch-2 `56d6021d…` (each full value and
size in its `runs/<run>/run.txt` and `readout/copy.txt`); the probe outputs p-1d5 `282df80c…`, p-2d `cfc3080d…`, p-4
`9ca88c24…` (`readout/readcheck.txt`); every program in the images by sha256 in the build record. This round's
scripts: `copy_runs.py` `5d775168…`, `readcheck.py` `eff1b186…`, `readout.py` `cb64f15e…`, `readout_tries.py`
`f3ab043f…`, `paths_check.py` `dfa2101f…`, `close/record.py` `cfaf3bea…`, `close/gate.sh` `97b09213…` (each record
names the full sha256 of the scripts it ran); `probe-expect.txt` `af1940c3…`; `next-101.txt` `c97269d9…` (the NEXT's
own hash). The baseline gate's copy `a165110aafe3644d1123a1e34b07e1d4598a094c85b75c5c86bad71b5ce70c1d`, equal to its
blob at `fbc7860`. Every file of this commit is in `close/close-run2-files.sha256`, checked by suite run 2 after it ran.

Commit: this commit (not pushed); before it `1fdb13f`, `78e4720`, `c515703`, `3828773`, `3e5881c`, `6a394e9`,
`3f96ce8`, `6a178ca`, `b78a6d0`, `cdc2e28`, `34a2d71`, all on `plant-2d`.

Model / effort used, and any escalation: Opus 5.5 (the effort the owner set: NEXT 95-101 name xhigh; the builder
cannot read its own effort setting); no escalation. Compactions, counted from each session's transcript by `env -i
PATH=/usr/bin:/bin HOME=$HOME python3 -I -B docs/evidence/T-16/compactions.py <session id>`: session `0a43ac7a…`
(NEXT 95-100) `compactions=9 (auto 9, manual 0, other 0)` (`close/compactions-0a43ac7a.txt`); session `9d65d695…`
(NEXT 101) as `close/compactions-9d65d695.txt` prints (one, auto, at 16:35:44Z while `readout.py` was being written,
when that record was made). After each, the NEXT, the rulings and the resume note were read again (R339).

Assumptions every verdict depends on:
- The contract text as ruled (R365, R366) is the rule; the host tests, the source tests and `contract_probe` compare
  the code with it; nothing compares it with a real robot (R205).
- The owner's builds are those the build record names (its sha256 pinned in `readcheck.py`), and the dumped programs
  are those builds (readcheck: 30 of 30 and 7 of 7 equal).
- The committed T-04b records are what their runs printed; the identities read git's objects only.
- Every timing figure is one run on one boot in emulation, under the assumptions listed with it.

UNVERIFIED (not run or not checked):
- Whether `pidin`'s sampling about every 5 s moved the long run's STALL and lateness figures.
- How far two live runs of one matrix image differ from each other (the committed runs were not compared with each
  other).
- Anything about real robots or real hardware timing.

Lessons for CLAUDE.md (owner applies):
- Two block commands pasted together run back to back: the second starts the moment the first ends, before anyone has
  read its result. Give the owner one block command at a time.
- A copy of a run's serial log for the readout can keep what the readout reads and leave out what it does not (program
  dumps), if each excerpt names its log's sha256 and a check remakes it from the original.
- Before choosing the layout of copies under a card's `runs/`, list the tests and tools that walk every card's `runs/`
  and the names they key on (`ktrace/`, `serial.log`, `deploy-manifest.txt`, `lab-` and `matrix-` folders): a `ktrace/`
  folder in a copy made `test_t04d_r166_decoder` read it as a lab run (T-11 close).

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-11/report.md`
