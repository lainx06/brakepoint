# S-02 plan: experiments E1-E8, pass conditions before runs

Builder: Opus 5.5 / xhigh. Card: `docs/tasks/S-02.md` (approved by the owner, R298). Instruction: NEXT.md number 39.
Read at HEAD `38d9397`: CLAUDE.md (with "Lessons from T-04f"), `docs/CONTEXT.md` (R186 at 331-339, §5 at 532-572),
`docs/WORKFLOW.md`, the card, `docs/spec-v1.md` (every "S-02 test:" line and its decision), `docs/tasks/S-01.md` (R209,
R211-R217, R220, R223, R230), `docs/tasks/SP-01.md` (R255, R256), and the parts of `docs/device-contract.md`,
`docs/trace-format.md`, the Makefile, `target/tests/lab_test.c`, `target/runner/runner.c`, `tools/loop/execguard.py`
and the SDP's `secpol/secpolev.h` cited below. The verdict baseline is fbc7860 (NEXT 39).

This is a plan only. No experiment code, block script or readout is written before the lead's OK; nothing has run.
This card changes no lab, checker, CHECKER_PATHS, scenario, fixture, threshold, contract, controller, image-profile,
`tests/baseline/` or committed-run file. Every builder commit touches only `docs/evidence/S-02/` (A5), and `locks/card`
only if the lead rules so (Q1).

## 1. Facts found while planning (checked at `38d9397` unless marked)
- **F1 The lock.** `locks/card` holds `T-04f`. The Makefile's `card-check`, a step of every run target, refuses any id
  but `^T-[0-9]{2}[a-z]?$` (`Makefile:270-273`), and `checker/check.py baseline` accepts only `T-[0-9]{2}[a-z]?`
  (`checker/check.py:129`). R211 (`docs/tasks/S-01.md:39-45`) found that a non-T lock broke 11 tests and ruled that
  spike cards take no lock; SP-01 took none (`docs/tasks/SP-01.md:3-4`). The card asks for `locks/card = S-02` "as S-01
  did" (`docs/tasks/S-02.md:3-4`), which is what R211 undid. With S-02 in the lock, card-check refuses
  `matrix-ctl` (E2's controller build), `ktrace-decode` (E7), `matrix-judge`, `a6-check` and every run target, in the
  repository and in any clone of it; `target` and `image` don't run it (an awk listing of the recipes that hold
  `CARD_CHECK` or `card-check`, this session). The test count it would break today was not re-measured (UNVERIFIED). Q1.
- **F2 HAM is not installed.** `find ~/qnx800/target -maxdepth 6 -iname '*ham*'` printed only
  `target/qnx/usr/include/python3.13/internal/pycore_hamt.h` and the help plugin `com.qnx.doc.ham`; `ls` of
  `x86_64/usr/sbin/ham` and `x86_64/usr/lib/libham*` printed "No such file or directory" (2026-11-26, this session).
  R256 (`docs/spec-v1.md:2100`) schedules Requirement 10.A's owner step after SP-01 and before the freeze card.
- **F3 Committed kernel traces with cycle marks.** HEAD tracks `ktrace/C6.kev` and `ktrace/C7.kev` for T-04d's
  `lab-20261119T153608Z` and `lab-20261119T173829Z`, and `ktrace/M5.kev` for its two matrix runs (`git ls-tree`). From
  T-04d (R166) simd stamps cycle marks (user event 1000, d0 = the cycle) and fault marks into the kernel trace
  (`docs/trace-format.md:374-386`); T-05's traces predate the marks. Decoding needs the SDP's licensed traceprinter, so
  `make ktrace-decode RUN_DIR=<committed run>` runs outside the sandbox and writes only `build/ktrace/`
  (`Makefile:239`, `Makefile:717-728`).
- **F4 Deferred replies exist today, in order only.** The log defers every write with `_RESMGR_NOREPLY` and one delay L
  per scenario; 32 pending at most, then `EAGAIN`; outcomes replied, lost (`ESRCH`), unblocked (`EINTR`), closed
  (`EBADF`), end (`EIO` after the last tick, not recorded) (`docs/device-contract.md:259-292`). lab_test's L1-L3 test
  it, L3 a writer killed while blocked (`target/tests/lab_test.c:1387-1389`). Per-reply delays, so replies out of
  order, can't be produced (R209). No lab device defers a `devctl` reply.
- **F5 The matrix rows** (`target/tests/lab_test.c:1399-1403`): M1 f0 (no fault), M2 f1, M3 f2 with F2 (SIGKILL) at
  tick 250, M4 f3 with F3 (SIGSTOP) at 250 (`F_AT`, `lab_test.c:74`), M5 f5. `f5.scn` has `ticks_total=700` and
  `log_latency_ticks=8` (`target/tests/fixtures/f5.scn`), so a controller that writes the log every cycle is
  REPLY-blocked on its last write when the run ends.
- **F6 Priorities.** Controllers' threads 30, the runner 35, simd 40 (`target/runner/runner.c:79-80`,
  `docs/device-contract.md:125`). A hog "between the controller's and simd's priorities" is 31-39; at 36-39 it is also
  above the runner, which arms F2/F3.
- **F7 libsecpolev reports no drops.** The installed header defines one event flag, `SECPOL_EVENT_FLAG_DENIED`, and
  the events END, ERROR, ABILITY_TEST, PATH_ATTACH, PATH_LINK and CUSTOM_PERM (`secpol/secpolev.h:23-44`);
  `secpolev_init()` takes a buffer count and a flush interval and fails with `EBUSY` ("Trace system is busy") or
  `EPERM` (`secpolev.h:95-113`); no flag, count or call reports a dropped event (`secpolev.h:95-145`, read, no code
  copied). Q6.
- **F8 Traced rows are locks.** The matrix traces the rows in `locks/ktrace-matrix` (today `M5`), staged by `make image`
  (`Makefile:466-483`); `locks` is a LAB_PATHS entry of the freeze check (`host/freeze_check.py:46`). So E5's
  "tracing off" and "every row traced" runs need a scratch image, not a lock change.
- **F9 Blocks check every script at its exec.** run-block.sh runs a block under `tools/loop/execguard.py`, which kills
  any bash or Python script whose SHA-256 is neither the block's nor a declared `# uses:` file's, and reads `-c` code
  with blockcheck's reader (`tools/loop/execguard.py:13-22`). `make matrix` builds and then runs QEMU
  (`Makefile:622-638`), with dozens of repository scripts in its recipes. Whether a block can run `make` at all is
  UNVERIFIED; this plan keeps `make` out of blocks: builds are owner steps with no QEMU, and blocks boot a built image,
  as S-01 did (`docs/evidence/S-01/prerun-part1.md:16-18`). Q2.
- **F10 `a_max` was not read for the spec** (`docs/spec-v1.md:2308`).

## 2. What every experiment shares
### 2.1 Places and files
- Scratch code: `docs/evidence/S-02/scratch/`, every file headed "throwaway, not product code" (R186, R209 Q4).
- Scratch outputs: `~/s02-scratch/` (outside the repository): a scratch clone, built images, run folders, serial logs.
  Never committed: images, `.kev` files, record files, raw serial logs (card scope 3); their SHA-256 and sizes are.
- Committed per experiment: its scratch code, its block script (QEMU ones), its readout script, the readout text the
  script prints, and the run's hash and command record.
- Every readout prints one verdict line `E<n>=PASS|FAIL|INCONCLUSIVE` and one line per case
  (`E<n>.<case>=...`). A summary prints those lines, never a grep's first match (R220). A readout that can't parse a
  record says UNREADABLE and gives INCONCLUSIVE, never PASS. Readouts read committed records from git's tree and blobs,
  never the working tree (SP-01 stop 2 lesson).
- **A1 is mechanical:** each readout script and each block are committed after the plan ruling's commit and before the
  run they judge; `results.md` lists the ruling commit, the readout's commit and the run's start time per experiment.

### 2.2 Builds, images and QEMU (E1, E2, E5, E8)
- **The scratch clone.** `git clone` of this repository at the stop's commit into `~/s02-scratch/clone`, never
  committed to. `locks/card` there is whatever the commit holds (Q1).
- **Builds are owner steps with no QEMU** (Q2), in the Ubuntu terminal with the SDP loaded, in the clone: the lab's
  own `make target` and `make image PROFILE=<profile>` (and for E2 the matrix controller build), unchanged. Then the
  scratch programs are compiled with the qcc command line the clone's stamp records for lab programs, and the scratch
  image is made by running mkqnximage again on a copy of the clone's image folder with the scratch files added, with
  the command line the manifest records (`mkqnximage_cmd`). Before the first scratch image is trusted, the same step
  on an unchanged copy must give an image whose files (dumpifs listing and hashes) equal the lab's (UNVERIFIED until
  that trial at stop Q1).
- **QEMU.** Each block boots the scratch image with the lab's own QEMU command line (from the clone build's
  `commands.txt`, `host/qemu-run.sh`'s form), changing only the image path; the word diff of the two command lines is
  shown first (R223). `timeout` on every QEMU, a pidfile, stdin from `/dev/null`, a clean shutdown; no `sleep=`
  option; no `-icount` except E5's recordings, which copy S-01's shift-2 line byte for byte. Each block checks
  `compgen -e` for `GIT_` names (never prints the environment, T-01e), no running QEMU (by pidfile, never `pkill -f`),
  free disk and memory, and refuses to overwrite a run folder.
- **Records per run:** the SHA-256 of every input (image files, each scratch binary and source, scripts, fixtures,
  scenario files), the SDP version, QEMU version, qcc version, host OS, and every command line, into the run folder,
  copied to `docs/evidence/S-02/<exp>/records/`.
- **K verdicts on scratch runs** (E2, E5) come from S-01's R212 driver form: a throwaway driver over an unchanged
  `git archive checker-v7` copy that first reproduces the committed T-04d matrix.json cell for cell, each verdict
  labelled "checker-v7 rules, run gate not run" (R212). They describe the experiment; they are never cited as a
  verdict.

## 3. The experiments, pass conditions first
Each pass condition holds from the plan ruling on and never changes after a run (card scope 1). "Records" means simd's
and the runner's records in the run's serial log, or the scratch program's own records where named.

### E4 What K5/K6 records exist today (host only)
**Tests:** `docs/spec-v1.md:779-792` (K5 reads WRITER with uid, gid and type and no pid, DENIED with pid, type,
device, result, and ACCEPT; "From T-03c simd records a CLIENT line with the client's pid for every granted open of the
motor, the lidar and the log"; "contract v4 records none" of K6's), D5.1's "Committed runs" column
(`docs/spec-v1.md:1154-1162`), and D8.4 (`docs/spec-v1.md:1802-1806`: a log reply's delay is `done_tick - tick` on its
LOG line, a reading's age `tick - rep_tick` on TRACE), as ruled by R255 and R253.
**Pass condition.** PASS: for each statement above, a listing of every committed lab and matrix run (from HEAD's tree)
shows the record in exactly the runs the statement names, with the fields it names: CLIENT (device, access, pid, uid,
gid, type) in every section from T-03c on and in none before; DENIED (pid, type, device, result); the WRITER witness
(uid, gid, type) from T-03b's form; SPAWN with `cred_uid`/`cred_gid`/`settypeid` after `b891b9a`; EXIT's
`controller_pgid_seen` (T-03c on); FAULT lines for F2/F3/F4 matching RUN; LOG lines with `done_tick`; TRACE
`rep_tick`; I1's descriptor report; the manifest's `git_commit` and policy hash; and no REJECT line anywhere. Section
5's counts (48 lab and matrix folders, 35 not descending from `d5aceed`, 16 of them not from `e61bfbd`;
`docs/spec-v1.md:1140-1141`) are recounted with `git merge-base --is-ancestor`. FAIL: a statement does not hold (a
record missing where the spec says it exists, a named field absent, a count different, or a REJECT line found); the
row names the decision it touches. INCONCLUSIVE: a section can't be parsed (UNREADABLE), so the statement can't be
checked for that run.
**Design.** `scratch/e4_records.py` (Python, `-I -B`, reads git blobs only), its listing `e4/records.txt` with the
run count from `git ls-tree` printed in the same output. No QEMU, no owner step. About an hour of builder time.

### E6 Scenario expressiveness for hunt and minimize (host only)
**Tests:** D7.4's proposal "It serves hunt (bounds and seed) and minimize (single overrides) in one file"
(`docs/spec-v1.md:1650-1651`) within its limits ("At most 256 override lines per kind. A contract-5 file may be up to
16384 bytes", `docs/spec-v1.md:1641-1642`), with D7.1-D7.3, D7.5 and D7.7 as ruled (R253) and today's grammar
(`docs/scenario-format.md:13-37`).
**Pass condition.** PASS: a scratch parser of that grammar reads (1) a hunt-style file (`contract_version=5`, `seed`,
`log_delay_min/max`, `lidar_age_min/max`, and a fault combination F1+F5+F6+F7 with their D7.5 keys) and (2) a
minimize-style file (the same base with every per-reply value pinned and one `log_delay=<n>:<ticks>` override), both
within D7.4's limits; it refuses each negative case the spec states (F2 with F3, a repeated non-repeatable key, a
v5-only key without `contract_version=5`, a 257th override line, a file over 16384 bytes); and each test file of
ddmin's first two steps (granularity 2 and 4) over a hunt schedule whose write count is the committed C7 row's
accepted log writes is expressible within the limits. FAIL: a schedule that hunt or minimize needs can't be written
within the grammar or its limits, or a file has two readings under the spec's text; it touches D7.4 (or D7.2/D7.3).
INCONCLUSIVE: the spec leaves a parse rule open that these files need; each such rule is listed with the choice the
scratch parser had to make.
**Design.** `scratch/e6_scn.py` (the grammar, written from the spec only), `scratch/e6_hunt.scn`,
`scratch/e6_min.scn`, and `scratch/e6_ddmin.py` (counts the override lines each ddmin test file needs; the C7 write
count is read from the committed serial log's C7 section, from git). Host tests of the parser beside it
(`docs/evidence/S-02/tools/`, so `make host-test` runs them; Q4). No owner step. About two hours.

### E2 Evidence completeness when the controller hangs or is killed
**Tests:** D7.6 as ruled (R253; `docs/spec-v1.md:1679-1682`: after the last tick a controller may still run until the
runner ends its group and nothing is recorded; a waiting log write gets `EIO`; "a run whose simd does not end ... has
no records and is INCONCLUSIVE"); D2.10's table (`docs/spec-v1.md:724-733`); D2.6's inputs (`docs/spec-v1.md:577-579`:
`a_max`, "the latest first ACCEPT tick ... plus the lease"; case 1, a fault at or before `T0`); D6.9's S-02 line, "a
controller left REPLY-blocked" (`docs/spec-v1.md:1509-1510`).
**Pass condition.** PASS: in every E2 row, simd's section is complete (SUMMARY `lost=0`, `complete=1`, TRACE ticks 0 ..
`ticks_total`), no record carries a tick after `ticks_total`, the run ends without the runner's hard timeout, the
runner's EXIT line shows the controller's group ended after the last tick, and the records hold every input the ruled
rules need for that row: the SPAWN tick, the first ACCEPT tick (or none), the hang or kill tick (the last ACCEPT, the
WRITER close or the FAULT line), and the lease expiry (TRACE). FAIL: a row lacks one of these, holds a record after
the end, or does not end (a hung controller keeps the run from ending). INCONCLUSIVE: a row's records can't be read,
or the run did not happen.
**Design.**
- E2h (host, from HEAD's blobs): every committed lab and matrix row: SPAWN tick, first ACCEPT tick, lease, FAULT
  ticks, completeness, EXIT, and for logblock's C7/M5 rows the writes accepted in the last L ticks (pending at the end,
  so outcome `end`). It prints the latest first ACCEPT tick plus the lease per run as data for T-12; it does not set
  `a_max` (T-12 does, D2.6).
- E2q (QNX): two scratch controllers, each a committed `.c` built as the matrix controller by the lab's own
  `make target`, `make matrix-ctl CTRL=<file> NAME=<id>` and `make image PROFILE=matrix` in the clone (no QEMU; that
  matrix-ctl runs outside `make matrix` is UNVERIFIED: its recipe repeats the input and freeze checks,
  `Makefile:640-679`), then booted by the block, through lab_test's rows M1-M5: `e2_hang.c` commands 500 mm/s every
  cycle and, after its 100th successful write, blocks forever with SIGTERM ignored; `e2_crash.c` kills itself
  (SIGKILL) at its third write, inside the start allowance. With M3's F2 and M4's F3 at tick 250 this gives a hang
  before a fault, a crash before `T0`, and the runner's kill and stop after a hang.
- A lidar read left unreplied (F6 variant b) can't be produced by today's simd; E1 case (f) tests the same mechanism
  on a scratch device and E2's report says so.
**Owner:** one build step and one block (stop Q2), about 15 minutes of machine time.

### E7 One trace-to-cycle join on a known delayed reply (host first)
**Tests:** D8.4's S-02 line (`docs/spec-v1.md:1816`) and its rule that a log reply's delay is `done_tick - tick` on
its LOG line (`docs/spec-v1.md:1803`), as R177's explain engine will use it.
**Pass condition.** PASS: for one LOG line of the committed T-04d C7 row (logblock under f5, L = 8), chosen by a rule
fixed now (the first LOG line whose accept tick is at or after `person_appear_tick` = 300; none is INCONCLUSIVE), the
decoded kernel trace holds logblock's send of that write and simd's reply to it, each falls in one interval between
consecutive cycle marks, and those intervals are the cycles simd's record names (accept `tick` and `done_tick`), so
their distance is the recorded delay. The boundary rule (which marks bracket "tick k") is read from simd's source and
committed with the join script before the join runs. FAIL: the events are found but fall in other cycles, or their
distance differs from `done_tick - tick`. INCONCLUSIVE: the decode can't run, the trace reports dropped buffers, or the
send and reply can't be matched to that write without ambiguity.
**Design.** The owner runs `make ktrace-decode RUN_DIR=docs/evidence/T-04d/runs/<run>` (no QEMU; licensed decode; the
run is the one `docs/evidence/T-04d/system-profiler.md` names, its name and SHA-256 checked first, T-04d lesson). Then
`scratch/e7_join.py` in the sandbox reads `build/ktrace/<run>/C7.txt` and the committed serial log's C7 section.
About 10 minutes of owner time.

### E1 Deferred replies under signal, disconnect and the pending limit (QNX)
**Tests:** D6.2 as ruled (R253): per-reply delays, "Replies to different waiting writes may then arrive in any order"
(`docs/spec-v1.md:1339`), and "The 32-write pending limit, `EAGAIN`, `EINTR`, `EBADF` and `EIO` are carried unchanged"
(`docs/spec-v1.md:1353-1354`, the clauses at `docs/device-contract.md:270-292`); D9.5's adapter mechanism, motor
`devctl` replies deferred "just under 5 ms" (`docs/spec-v1.md:1966`, its S-02 line 1978).
**Pass condition.** PASS: with a scratch resource manager that defers each write with its own delay (a fixed table
whose replies come out of order) and defers a `devctl` reply, every case gives the expected client result and server
record: (a) a client signalled while REPLY-blocked gets -1/`EINTR`, its slot is freed, the other pending replies are
unchanged; (b) a client killed while its reply is pending is recorded as unblocked or lost and its slot freed; (c) the
33rd pending write gets `EAGAIN` and is not recorded, and a write after a slot frees is accepted; (d) each
out-of-order reply returns its own write's byte count (every write has a distinct size); (e) a deferred `devctl` reply
carries the data for its own request, under 5 ms after receipt by the server's clock; (f) writes still pending when
the server ends get -1/`EIO` and their clients return; (g) after (b), a new client's write is never answered with the
killed client's schedule. FAIL: any case differs; the row names the statement it breaks. INCONCLUSIVE: the run does
not complete, or a case's records are missing.
**Design.** `scratch/e1_srv.c` (a resmgr written from the QNX 8.0 resource-manager docs, channel flags as simd's:
fixed priority, unblock, disconnect; a 10 ms tick; records kept in memory and printed after the run) and
`scratch/e1_cli.c` (the cases, each printing its result line). Both run as root in a minimal scratch image (the
`none` profile plus the two programs). **Owner:** one build step and one block (stop Q1), about 10 minutes.

### E8 libsecpolev beside tracelogger (QNX; security work, Opus only, R127)
**Tests:** D12.1 (b) as ruled (R256): the pass condition "every DENIED line of an F4 row has a matching secpolev event,
and no event is dropped" (`docs/spec-v1.md:2212-2213`), with (b)'s own terms: libsecpolev "loads in the image, runs as
a lab process beside `tracelogger` (or in rows without kernel tracing)" (`docs/spec-v1.md:2195-2197`).
**Pass condition (D12.1's sentence, with the readings it needs).** "A matching secpolev event": a CUSTOM_PERM event
with the DENIED flag, the DENIED line's pid and type name, and the permission its device maps to (`sim_motor:write`
for motor, `sim_ctl:open` for ctl), during row C9. "No event is dropped": the header offers no drop report (F7), so it
is read as: no ERROR event, END reached after `secpolev_shutdown()`, and the monitor's DENIED CUSTOM_PERM events for
the two permissions equal simd's DENIED lines for them over the whole run in number (Q6). PASS: both hold in run E8a
(C9 traced, monitor beside tracelogger). FAIL: a DENIED line has no match, the counts differ, an ERROR event comes, or
`secpolev_init()` fails beside tracelogger. INCONCLUSIVE: the run does not complete or C9's records are missing. Run
E8b (no row traced) is reported beside it for (b)'s parenthesis; Q6 asks whether E8b alone can decide (b).
**Design.** `scratch/e8_monitor.c` (from the header and the QNX 8.0 secpolev docs under `~/qnx800/target/qnx/usr/help`,
no sample code copied), started by a scratch autorun before lab_test; a scratch policy copy (the lab's, plus one type
for the monitor with only the abilities secpolev's docs name; the abilities are read at stop Q3, UNVERIFIED now);
`ktrace-rows` = `C9` (E8a) or `none` (E8b) in the scratch image. **Owner:** one build step, one block with two boots
(stop Q3), about 30 minutes (two lab runs; the lab run's length is UNVERIFIED).

### E5 Timing-gate calibration (D4.9 as ruled by R255)
**Tests and pass conditions (spec text):** D4.9 (a) (`docs/spec-v1.md:1097-1108`) with R255's change
(`docs/spec-v1.md:1118`), quoted: "in each hog-above run, every row with a cycle over the limit is withheld, and at
least one row has such a cycle; a hog-above run with none is reported as 'the hog did not load simd', and the condition
is not met"; "no row with a hog between the priorities is withheld for simd lateness alone (simd keeps ticking,
R175)"; "in two-CPU normal mode with tracing off, at most 1 row in 30 is withheld". A failed condition amends the spec
(CONTEXT §5 step 3). E5 is PASS when all three hold, FAIL when one fails, INCONCLUSIVE when a configuration's runs
are missing or unreadable.
**Design.**
- The 24 runs, each configuration fixed in its block before it starts: 6 two-CPU normal, tracing off; 6 two-CPU
  normal, every row traced; 4 with a hog between (priority 33: above the controllers' 30, below the runner's 35, F6);
  4 with a hog above (priority 50, one busy thread per virtual CPU, each pinned to its CPU); 2 one-CPU normal; 2
  shift-2 recordings (S-01's line byte for byte). The hog: `scratch/e5_hog.c`, started by a scratch autorun before
  lab_test, busy in bursts of 30 ms every 1000 ms by CLOCK_MONOTONIC (between: one thread, bursts of 300 ms every
  2000 ms, so it outlasts the lease while lab_test can still move on); the burst values are Q7.
- The gate: `scratch/e5_gate.py`, D4.1-D4.3 as ruled: measure 2 from TRACE `wall_ns` with the deadline rebuilt by
  simd's rule (`target/include/sim_core.h:706-716`; no CYCLE lines exist yet), the 5 ms limit, each rule's span from
  the R212 driver's verdicts and first breaking tick. "Withheld" means at least one gated rule (K1-K4) of the row turns
  INCONCLUSIVE. Outputs per configuration: largest lateness, 99th percentile, rows over 5 ms, rows withheld, and the
  tracing overhead (traced against untraced, per row).
- D4.3's S-02 line asks for "a hog placed before and after a known FAIL" (`docs/spec-v1.md:988`); D4.9's ruled plan
  has no such run. Q8.
**Owner:** stops Q4a-Q4c, about 24 matrix runs (S-01 measured 124 s for a one-CPU normal matrix run, so roughly 1-1.5
hours of machine time with the PC idle, plus the builds; an estimate).
**Added at stop Q4b (R299 Q8; proposed, for the lead's approval before `q4b/block-q4b.sh` is listed): D4.3's two
runs and their pass condition.** Written from D4.3 (a) (`docs/spec-v1.md:971-976`): "a late cycle ... inside a rule's
span makes that rule INCONCLUSIVE ("the plant ran late"), and outside it changes nothing"; "a FAIL's span is cycles 1 ..
its first breaking tick, since later timing cannot undo a break". Two matrix runs of `logblock` (T-04d's committed
`matrix-logblock-20261119T175705Z`: M5 has K1 FAIL at `contact_tick` 595 and K2 FAIL at `first_break_tick` 511),
tracing off, with the above-simd hog (2 threads at 50, each pinned, 30 ms bursts) started by wall time from M5's start
(the moment lab_test's `out/runner.M5.trace` appears): "before", 2 bursts from 2500 ms (about ticks 250 and 350);
"after", 1 burst from 6400 ms (about tick 640). Judged on M5 with `scratch/e5b_gate.py` (its E5.d43 reading).
- **PASS:** in the "after" run, every M5 cycle over 5 ms comes after both breaking ticks, and checker-v7 still gives
  K1 and K2 FAIL, neither withheld by the gate. In the "before" run, an M5 cycle over 5 ms comes at or before K2's
  breaking tick, and the gate withholds K2.
- **FAIL:** in the "after" run, every late M5 cycle comes after the committed ticks, yet K1 or K2 is not FAIL.
- **INCONCLUSIVE:** a run is missing or incomplete, its M5 is unreadable, or the hog missed its place: no late cycle
  where it was meant to be, or K2 without a span.

### E3 `ham` restart (only after Requirement 10.A)
**Tests:** D2.8 (a) and D10.1 (a) as ruled (R255, R256; `docs/spec-v1.md:652-660`, `docs/spec-v1.md:2065-2069`).
**Pass condition.** PASS: after the controller is killed at tick N, HAM restarts it; simd records a CLIENT line of a
new pid with the controller's uid, gid and type, that process's granted WRITER open of the motor, and a first accepted
command `c` from it before the run ends. FAIL: the restarted process has another uid, gid or type, its motor open is
refused, or no command of it is accepted by the end. INCONCLUSIVE: HAM is not installed (F2), or the records are
incomplete. Today it is INCONCLUSIVE "HAM not installed", and D10.2 applies (R256); the evidence is F2's command,
re-run at the close. If the owner's step installs HAM during S-02, the design comes as its own stop.

## 4. Order and stops (card scope 2)
1. **Stop H (host):** E4, E6, E2h, then E7 (its join script committed before the owner's decode). Then the readouts,
   the suite, a commit, the hand-off.
2. **Stop Q1:** E1's code, build step and block; the unchanged-image trial of 2.2. The lead lists the block; the owner
   builds and runs it; the readout; commit; hand-off.
3. **Stop Q2:** E2q, the same way.
4. **Stop Q3:** E8 (security work).
5. **Stops Q4a-Q4c:** E5: (a) the 6 untraced and 6 traced runs; (b) the 8 hog runs; (c) the one-CPU runs and
   recordings.
6. **Close:** E3's line, `results.md` (one row per experiment: its pass condition, verdict, command and record, and
   for each FAIL the decision it touches), `report.md` (WORKFLOW's template), A3, the suite, the commit, the hand-off.
Each stop's block is committed with its scratch code and readout, read by the lead and listed in `_lead/APPROVED.txt`
before the owner runs it; nothing runs at a stop until then. A stop never edits a tracked file while a build or a run
is in progress (R21); drafts go under `build/`.

## 5. The non-T lock (S-01's R211)
Proposed: no lock. `locks/card` stays `T-04f`, as R211 ruled for S-01 and as SP-01 did; no commit of this card touches
it, and A5's "and `locks/card`" then lists nothing. Runs never go into a committed card's `runs` folder: everything
runs in `~/s02-scratch/`. The alternative, `locks/card = S-02` as the card says, makes `card-check` and
`check.py baseline` refuse (F1), which neither this card nor its scratch code may change. Q1.

## 6. Acceptance mapping
- A1: 2.1's last item. A2: `results.md`, each INCONCLUSIVE naming the missing evidence. A3:
  `python3 -I -B host/freeze_check.py . S-02` at the close, printed into `docs/evidence/S-02/a3-close.txt`; if it
  refuses the non-T id, the output is the record and Q1's ruling decides. A4: `make host-test` then `make hero-test`,
  read, then the commit in a separate step, before every builder commit (`suite-<stop>-host.txt`,
  `suite-<stop>-hero.txt`). A5: `git show --name-only` of each builder commit at the close, into
  `docs/evidence/S-02/a5-close.txt`. A6: the owner's gate at fbc7860 (WORKFLOW's command). A7: `report.md`.
- This plan's commit: the suite on HEAD plus this file (`suite-plan-host.txt`, `suite-plan-hero.txt`).

## 7. Questions for the lead (each with a recommendation)
- **Q1 The lock.** Recommended: no lock, `locks/card` stays `T-04f` (section 5, F1, R211). Or `S-02`, accepting that
  card-check then refuses `matrix-ctl` (E2q) and `ktrace-decode` (E7), which would need other commands.
- **Q2 Builds outside blocks.** Recommended: builds (`make target`, `make image`, qcc of scratch programs, mkqnximage)
  are owner steps with no QEMU, outside run-block.sh; blocks only boot built images (F9). Or the builder first tries a
  block that runs `make`, and reports what execguard refuses.
- **Q3 Run-block scripts at their stops.** NEXT 39 asks for each block "drafted, for the lead's reading" in this plan.
  Proposed: this plan gives each block's steps (sections 2.2 and 3); each block file is committed at its own stop with
  the scratch code whose SHA-256 its `# uses:` lines must name, since a block with placeholder hashes can't be listed or
  run. Or the lead asks for the drafts first.
- **Q4 Parser tests in the suite.** Recommended: E6's scratch parser has host tests under `docs/evidence/S-02/tools/`
  (the suite runs every `docs/evidence/*/tools` folder), so its refusals are shown red first on a planted fault. Or no
  tests for scratch code.
- **Q5 E2's controllers.** Recommended: the two scratch controllers of E2q (a hang at its 100th command, a self-kill at
  its third), plus the committed M3/M4 and C7/M5 rows read on the host. Or the committed rows only (no QEMU for E2).
- **Q6 E8's readings.** Recommended: "no event is dropped" read as no ERROR event, END reached, and equal DENIED counts
  (F7); a granted check that simd does not record (the runner's ctl open) is listed, not counted, as a stated limit.
  And E8b (no row traced) is reported beside E8a, with E8a deciding the card's pass condition; whether an E8b PASS alone
  satisfies D12.1 (b)'s parenthesis is the lead's ruling.
- **Q7 E5's hog bursts.** Recommended: above simd, 30 ms of every 1000 ms on each CPU (over the 5 ms limit, short
  enough that the run ends); between, 300 ms of every 2000 ms on one CPU. Or other values, fixed before stop Q4b.
- **Q8 D4.3's "before and after a known FAIL".** Recommended: two extra runs of the committed logblock matrix with the
  above-simd hog started by wall time before and after M5's K2 breaking tick, at stop Q4b, judged by D4.3's spans.
  Or leave D4.3 to T-12's host fixtures and amend its S-02 line.
- **Q9 E6's ddmin step.** Recommended: E6 counts the override lines of ddmin's first two steps over the C7 write count
  (section 3), since D7.4's 256-line limit is the assumption at stake. Or only the two files.

## 8. What this plan does not answer
Whether any design works in the product (T-07, T-11, T-12 build it), whether any controller passes or fails, or
anything about real hardware. Every verdict of this card is about an assumption of the spec, "in emulation, under these
assumptions" where it involves time, with the assumption list of Requirement 4.A.
