# S-02 stop Q3: E1's second run; E8's facts, its proposed design changes, its code, the owner's build and the block

Builder: Opus 5.5 / xhigh. Card `docs/tasks/S-02.md` with R299 (plan) and R309 (stop Q1d). Instruction: NEXT.md number
47 (2026-11-29). A fresh session, started from `~/crashlab-resume.md`; compaction: none. Every file of this stop is
under `docs/evidence/S-02/`; `locks/card` stays `T-04f` (R299 Q1). Nothing at this stop ran qcc, mkqnximage, dumpifs
or QEMU: the build and the boots are the owner's steps (section 6), and they wait for the lead's ruling on section 9's
questions. The compiles here used the SDP's `ntox86_64-gcc` in the sandbox, as a try (section 7). A fork of this
session (same model) drafted `q3/build-q3.sh`, `q3/e8-run.sh` and `q3/block-q3.sh` under `build/` with their tries.
This session read `block-q3.sh` in full, and the other two through their whole diffs against `q1/build-q1.sh` and
`q1/e1-run.sh` (`q3/build-q3.diff`, `q3/e8-run.diff`; the unchanged lines are those two scripts', which the lead read
in full at R301, with build-q1.sh's later diffs at R303 and R307), and moved all three in byte for byte (section 7).

**E8's design, as plan.md section 3 has it, cannot run as written:** lab_test never traces row C9 (section 2,
F-Q3-1). This stop proposes the smallest change (a scratch copy of lab_test.c whose C9 is traced as its other rows
are) and two more readings, and asks the lead to rule on them before the block is listed (Q-Q3-1 to Q-Q3-4). The
pass condition's text is unchanged.

## 1. E1: PASS (the second run's record, `d497dfc`)
- Read checks (R309 Q-Q1d-2): `e1/run2/readcheck.txt`, `readcheck=PASS (22 checks)`:
  - the owner's build record `ff671f60...` (`commit=46591ec...`, one `trial=SAME`, `build_q1=OK` last);
  - the block's log, `exit=0` and run-time check PASS with the owner's 127 execs;
  - the QEMU word diff changes only the run folder's prefix in `-drive`, `-kernel`, `-pidfile`, `-serial` and
    `-monitor`;
  - R307's `Checksums` check (`clone=[] trial=[]`, `0` lines in each listing);
  - `e1_srv_src` is `88626ae`'s blob (`593744b3...`), `e1_cli_src` and `e1_autorun_src` are `88fa041`'s;
  - the first run's records are kept in `~/s02-scratch-try3/`.

  Its added checks are each shown able to fail (`readcheck-seed.txt`, `seed=PASS (14 cases)`).
- The readout at `--rev 88fa041` (`e1/run2/readout.txt`): `E1.inputs=PASS`, `E1.a` to `E1.g` PASS, **`E1=PASS`**, in
  emulation, under the assumptions in `e1/run2/e1-run2.md` section 4. The serial log shows
  `e1_srv stderr: e1_srv: attached /dev/e1` (excerpt line 6205), and every case ran: R308 condition 3's green. The
  first run (`c8fda98`) stays the red. Not tested by E1: `EBADF` (not one of its cases). Case (e)'s 4.618627 ms is one
  sample.
- **The suite before that commit ran twice** (`suite-e1r2-run1.txt`, `suite-e1r2.txt`):
  - Run 1: `host-test: FAIL (101 failures)`. Every failure is a scratch `make target`/`make image` refusing the SDP's
    make (`build_tools: refusing: the make running this Makefile is ~/qnx800/host/linux/x86_64/usr/bin/make, ...
    (T-01c)`). This session had started with the SDP loaded: its four `QNX_*` variables and
    `PYTHONDONTWRITEBYTECODE` were set, and its two bin folders were first on PATH (`compgen -e`, `type -a make`). It
    was most likely inherited from the owner's step B in the same tmux window (UNVERIFIED how).
  - Run 2: the same wrapper with only the SDP removed (`env -u` of those five names, PATH without its two
    `~/qnx800/` entries). It was clean: host 1560 plus every tools folder, hero 56, 0 skipped, exits 0.

  This is the T-04f lesson (R295) met from the builder's side: a builder session can start with the SDP loaded.
  Every later suite of this session runs with the SDP removed in the same way.

## 2. Facts found before E8's code (`q3/facts.sh`, `q3/facts.txt`)
`bash --norc docs/evidence/S-02/q3/facts.sh > docs/evidence/S-02/q3/facts.txt` (exit 0). It reads files only (no
licensed tool) and prints each command with its output. Only the matching lines of SDP binaries and headers are
shown, never a whole SDP file.
- **F-Q3-1 lab_test cannot trace C9.**
  - Only `row_plain()` calls `kt_begin()` and `kt_end()` (`target/tests/lab_test.c` 789, 791).
  - Row C9 goes to `row_c9()` (1508), which calls neither (842-858).
  - So a `ktrace-rows` file naming C9 makes lab_test print `KTRACE-ROWS C9` and trace nothing in C9.
  - The Makefile also refuses C9 in `locks/ktrace` (`ktrace_re='^(none|C[1-8]( C[1-8])*)$$'`, line 462), and
    lab_test's header says "C1-C8 only" (line 42).
  - plan.md section 3's E8 design (`ktrace-rows` = `C9` for E8a) was written without reading this: the planner's
    fault, found here before any code.
- **F-Q3-2 The header has a drop count; plan F7 was wrong.**
  - `secpol/secpolev.h` declares `secpolev_get_dropped_count()` (line 261); its comment at line 250 speaks of "event
    fragments that have been dropped".
  - F7 ("no flag, count or call reports a dropped event", plan.md section 1) cited lines 95-145 only. The header has
    292 lines.
  - Q6's reading of "no event is dropped" (no ERROR, END reached, equal counts) was written on F7 ("the header offers
    no drop report (F7)", plan.md section 3). Q-Q3-2.
- **F-Q3-3 No local QNX 8.0 help page names secpolev.**
  - `grep -r -i -l secpolev` over `~/qnx800/target/qnx/usr/help/eclipse/plugins` prints nothing (exit 1). Fourteen
    files there name `secpol_check_permission`.
  - So the plan's "the abilities secpolev's docs name" (E8's design: a policy type for the monitor) can't be read
    from local docs. Q-Q3-3.
  - The System Analysis Toolkit's Security class page (`com.qnx.doc.sat/topic/events_Security_class.html`) names a
    kernel-trace event `PERM_TEST`, "emitted when" `secpol_check_permission()` is called. So the policy's checks are
    kernel-trace events. That fits libsecpolev reading the kernel trace (spec section 12). It is data, not a verdict.
- **F-Q3-4 libsecpolev and tracelogger's library both attach the name `_tracelog`.**
  - `ntox86_64-objdump -T`: `libsecpolev.so.1` and `libtracelog.so.1` both import `name_attach` and `TraceEvent`.
  - `strings`: both hold `_tracelog`, and libsecpolev also holds "failed to attach to /dev/name/local/_tracelog: %s".
  - `readelf -d`: tracelogger needs `libtracelog.so.1`.
  - This suggests only one of the two can hold the kernel trace at a time. It is a reading of the binaries' strings
    and symbols, UNVERIFIED until a run. If it holds, E8a FAILs by its "traced" reading (section 4), which is what
    D12.1 (b)'s "beside `tracelogger`" asks to find out.
- **F-Q3-5 Types in the lab policy.** simd, the runner and lab_test run as the base type `default`
  (`target/secpol/lab-policy.txt` 11, 20). The only derived types are the controller's and the unapproved client's
  (102-103). No rule names secpolev (`grep -c` 0).
- **F-Q3-6 What a committed lab run refused** (T-04d `lab-20261119T173829Z`, as data for E8's size): C9's simd section
  holds 32 `DENIED ... device=motor` lines (two unapproved-client pids, 16 each), and I1's holds 1 `device=ctl` line.
  No other simd section holds a DENIED line.
- Also checked (`q3/compile-try.txt`, `readelf`): libsecpolev needs `libsecpol.so.1`, `libc.so.6` and
  `libgcc_s.so.1`. E1's none-profile IFS listing has `proc/boot/libsecpol.so.1` and `proc/boot/libgcc_s.so.1`. The
  lab profile's listing is UNVERIFIED until the build (`build-q3.sh` records it).

## 3. E8 as this stop proposes it (what changes from plan.md section 3)
Unchanged: the pass condition's text (R299), the two runs E8a (C9 traced, the monitor beside tracelogger) and E8b
(no row traced), E8a deciding and E8b beside it (Q6), the lab's programs, fixtures and policy, the lab's QEMU line,
one block with two boots.
1. **C9 traced (Q-Q3-1):** both images carry `scratch/e8_lab_test.c` as their lab_test. It is
   `target/tests/lab_test.c` (HEAD's blob `aeda7126...`) with a four-line header and row_c9 changed as row_plain is:
   `kt_begin()` before the runner, `kt_end()` after it, the runner's result kept in `ran` and checked after
   `kt_end()`. That is five lines more (`q3/e8_lab_test.diff`, made by `q3/make-lab-test.py` from the blob at
   `d497dfc`, its record `q3/make-lab-test.txt`). Both images carry it, so E8a and E8b differ in `ktrace-rows` only
   (`C9` and `none`): one variable (CLAUDE.md, S-01).
2. **The monitor's type (Q-Q3-3):** the monitor runs as root with lab_test's type `default`, under the lab's policy
   unchanged, started by the scratch autorun as lab_test is. This replaces the plan's "a scratch policy copy (the
   lab's, plus one type for the monitor with only the abilities secpolev's docs name)", which F-Q3-3 rules out. Its
   own ability tests appear in its event stream as data.
3. **The drop count (Q-Q3-2):** "no event is dropped" gains one reading, stricter than Q6's: every event, and END,
   reads `secpolev_get_dropped_count()` as 0.
4. **The "traced" reading (Q-Q3-4):** E8a's C9 must be traced while the monitor runs. lab_test's one `KTRACE row=C9`
   line says `state=ok`, and the run holds the C9 kernel-trace dump that line names. Any other state is a FAIL of
   "beside tracelogger". The monitor starts before lab_test, so in E8a it holds the kernel trace before C9's
   tracelogger starts. If F-Q3-4's reading holds, that tracelogger is the one that fails, not `secpolev_init()`.

### The package
| File | SHA-256 | What it is |
|---|---|---|
| `scratch/e8_monitor.c` | `c553cf4192cd3a71...` | the monitor (`secpolev_init(0, 64, 100)`, events until SIGTERM, then flush, shutdown, END) |
| `scratch/e8_autorun.sh` | `917e0847abcf41e8...` | the scratch autorun: the lab's `lab` case with the monitor around lab_test |
| `scratch/e8_lab_test.c` | `8743ba83231c16d4...` | lab_test with C9 traced (Q-Q3-1) |
| `scratch/e8_readout.py` | `867250d1ba1fade5...` | E8's readout, readings in its docstring (section 4) |
| `q3/make-lab-test.py`, `.txt` | `94006b3c...`, `25cbfab8...` | makes `e8_lab_test.c` from HEAD's blob; `make_lab_test=OK` |
| `q3/e8_lab_test.diff` | `2132945b...` | the whole change, GNU `diff -U3` |
| `q3/facts.sh`, `.txt` | `96e04516...`, `0525b6fb...` | section 2 |
| `q3/compile-try.sh`, `.txt` | `a8afee24...`, `2225322d...` | section 7 |
| `q3/readout_trials.py`, `readout-trials.txt` | `6e3d7b3c...`, `f8ea3792...` | section 7: 20 synthetic cases |
| `q3/readout_mutants.py`, `readout-mutants.txt` | `4b575add...`, `ef0fd380...` | section 7: 2 seeded mutants |
| `q3/build-q3.sh` | `24e6a77911f9dd55...` | the owner's build (section 6, step B); `q3/build-q3.diff` against `q1/build-q1.sh` |
| `q3/e8-run.sh` | `42195c3533f2fba6...` | one boot (`e8a` or `e8b`), the `uses` file; `q3/e8-run.diff` against `q1/e1-run.sh` |
| `q3/block-q3.sh` | `1be7351118d69d1a50106aef6bddba14010e0f9ce540daabb9e45a132d18bea7` | the block: e8a, then e8b, `# timeout: 3000` |
| `q3/blockcheck.txt` | `8fffbf31...` | blockcheck on the block: only the approval refused |
| `q3/try-scripts.sh`, `.txt` | `66909192...`, `b9869e4d...` | section 7: the fake-tool tries of build-q3.sh and e8-run.sh |
| `q3/autorun-try.sh`, `.txt` | `57ecb906...`, `b907b768...` | section 7: the autorun's monitor start and end on the host's sh |

## 4. E8's readings (fixed before any run; `scratch/e8_readout.py`'s docstring)
Each run is read alone; a run's verdict is INCONCLUSIVE if inputs, complete or rows is not met, else FAIL if any
reading is FAIL, else INCONCLUSIVE if any is, else PASS. **E8 is E8a's verdict** (R299 Q6), E8b printed beside it.
- **inputs** (each run): serial.log is the file run.txt records; run.txt names its image (`image=e8a` or `e8b`) and
  the build record's SHA-256; the record says `build_q3=OK` and `trial=SAME`; the booted image files are the record's
  for that image. The guest's od dumps are exactly that image's staged `bin/` and `lib/` files in the record, each
  with its SHA-256 and size. That image's `e8_monitor`, `lab_test` and `libsecpolev.so.1` are the record's built ones.
- **complete** (each run):
  - exactly one DONE line;
  - the `env`, `e8_start`, `lab_test`, `e8_run` and `simd.C9` sections each begin once and end;
  - one `TEST C9` and one `TESTS` line;
  - the env lines `e8 ktrace-rows: C9` (e8a) or `none` (e8b), and `e8 secpolgenerate: absent`;
  - every line of the monitor's section in a documented form (else UNREADABLE: INCONCLUSIVE).

  An `e8_monitor` section left open (the monitor killed before its END line) is the monitor's own record: the end
  reading judges it.
- **rows**: e8a's lab_test prints `KTRACE-ROWS C9`; e8b's prints `KTRACE-ROWS none`, with no `KTRACE row` line and no
  kernel-trace dump. Else INCONCLUSIVE (not the design's run).
- **traced** (e8a) [Q-Q3-4]: one `KTRACE row=C9` line. `state=ok` with the C9 dump that line names (its `kev_bytes` and
  `kev_sha256`): PASS. `state=ok` without it: INCONCLUSIVE. Any other state: FAIL (tracelogger did not trace C9 while
  the monitor ran), with lab_test's `KTRACE-LOG C9` lines as data.
- **init**: `E8MON init rc=0`; else FAIL (`secpolev_init()` failed), with its errno.
- **end** ("no event is dropped", Q6: no ERROR event, END reached after `secpolev_shutdown()`):
  - the monitor's stop line names signal 15 with `shutdown_rc=0`;
  - its end line says `how=end`;
  - its section ends `rc=0`;
  - `e8_run` says `rc=0 how=term` (not killed).

  Else FAIL.
- **dropped** [Q-Q3-2]: every EV line's `dropped=` and the end line's `dropped_last` and `dropped_after_end` are 0. Else
  FAIL.
- **match** (C9, the pass condition's "a matching secpolev event"): per (pid, type, permission) of the `simd.C9`
  section's DENIED lines (`device=motor` to `sim_motor:write`, `device=ctl` to `sim_ctl:open`), the custom_perm EV lines
  with `denied=1`, that pid, `ptype` = that type and that class:perm are at least as many as the lines. Else FAIL. A
  DENIED line in no documented form: INCONCLUSIVE.
- **counts** (the whole run, Q6's "equal ... in number"): over every `simd.*` section, the `device=motor` DENIED lines
  equal the `denied=1` `sim_motor:write` events, and the `device=ctl` lines the `sim_ctl:open` ones. Else FAIL.
- **Data, never a verdict:** the granted custom_perm events by type and permission (listed, not counted: Q6), the
  denied ability tests, the path events, the monitor's start line (its priority and scheduler), the TEST C9 line.

## 5. What each run is
- **E8a** (`image-e8a`, `ktrace-rows` = `C9`): the monitor starts before lab_test and runs through the whole lab run.
  lab_test traces only C9 (the scratch copy), so tracelogger starts in C9 while the monitor holds its
  `secpolev_init()`. E8 = E8a's verdict.
- **E8b** (`image-e8b`, `ktrace-rows` = `none`): the same image but that one line. No tracelogger runs, so it tests
  D12.1 (b)'s "(or in rows without kernel tracing)". Reported beside E8a. If E8a FAILs and E8b PASSes, the result goes
  to the owner as a choice: the auditor only in rows without kernel tracing, or (a) (R299 Q6).
- What F-Q3-4 suggests, as data and not a verdict: in E8a, C9's tracelogger may fail to start while the monitor holds
  the kernel trace. That would be a FAIL by the "traced" reading, with lab_test's `KTRACE-LOG C9` lines naming the
  cause. Only the run can show it.
- Expected sizes (from F-Q3-6, as data): 32 motor DENIED lines in C9 and 1 ctl DENIED line in I1; the readout counts
  what this run's simd records, not these numbers.

## 6. The owner's steps (after the lead's ruling on this stop is committed and the block listed)
In the Ubuntu terminal app (not VS Code's: R43), at the repository root, with a clean tree at HEAD, one command at a
time. No folder move is needed: everything goes under the new `~/s02-scratch/q3/`, which must not exist
(`ls -d ~/s02-scratch/q3` should say "No such file or directory"). `~/s02-scratch/` itself, `-try1`, `-try2` and
`-try3` stay as they are.

**Step B, E8's build (no QEMU; R299 Q2):**
1. `. ~/qnx800/qnxsdp-env.sh`
2. `unset MAKEFLAGS` (qnxsdp-env.sh sets it, and the build refuses it: R301)
3. `bash docs/evidence/S-02/q3/build-q3.sh HEAD`

It writes only under `~/s02-scratch/q3/`. It runs the lab's own `make target` and `make image PROFILE=lab` in a
clone, the unchanged-image trial on that lab image, two qcc lines and two mkqnximage runs. Its last line should be
`build-q3: done: trial=SAME; record ~/s02-scratch/q3/records/build-q3.txt sha256 <hex>`, with `build_q3=OK` as the
record's last line. If it prints `build-q3: STOPPED: ...` or `trial=DIFFERS`, please send its last lines: the block
refuses that record. This is the first trial on the lab profile, so a difference there is new data, not a fault of
the earlier trials (section 8).

**Step Q, the two boots (QEMU):** `tools/loop/run-block.sh docs/evidence/S-02/q3/block-q3.sh`, once the lead has
listed it.
- The block declares 3000 s, so run-block refuses a start after about 22:49 New York time (R218).
- Expected per boot: `e8-run: e8a: qemu_rc=0 stop_how=guest serial_sha256=<hex> serial_bytes=<n> done_lines=1`
  (then the same for `e8b`). Then `== block-q3 summary: e8-run e8a exit=0 e8b exit=0` and `run-block: block exit=0`.
- The block still exits nonzero if either boot did, and e8b runs even after a failed e8a, as block-q2 did.
- Each boot prints its QEMU word diff, which should change only the run folder's prefix in the same five paths as E1's.

**A note for the next builder session:** a builder session started in the shell that loaded the SDP for step B
inherits it, and its suite then fails (section 1). Either start the session in a fresh shell, or the builder removes
the SDP for the suite as this session did.

**Then the builder**, in the sandbox:
1. Read checks as E1's run 2 had (`e1/run2/readcheck.py`'s form): the owner's build-record SHA-256, the block's log,
   each boot's word diff, R307's `Checksums` check, and the tie of `e8_monitor_src`, `e8_lab_test_src` and
   `e8_autorun_src` to this stop's commit.
2. `python3 -I -B docs/evidence/S-02/scratch/e8_readout.py --rev <this stop's commit> --run-a ~/s02-scratch/q3/runs/e8a-<UTC> --run-b ~/s02-scratch/q3/runs/e8b-<UTC>`
   (e8-run.sh prints this line after e8b's boot), then the records and a dump-free serial excerpt of each run. The
   excerpt leaves out both the od dumps and the kernel-trace dump.

## 7. Tries (in the sandbox; no SDP licence, no QEMU)
- **`q3/compile-try.txt`** (`bash --norc docs/evidence/S-02/q3/compile-try.sh`, exit 0), `compile-try=PASS`:
  `e8_monitor.c` with `-lsecpolev`, `e8_lab_test.c` with `-Itarget/include`, and HEAD's `lab_test.c` the same way (the
  control) each compile and link with the SDP's `ntox86_64-gcc` 12.2.0 and `-std=gnu11 -O2 -g -Wall -Wextra -Werror`.
  Each is a PIE executable for `/usr/lib/ldqnx-64.so.2`, and the monitor needs `libsecpolev.so.1` and `libc.so.6`.
  Not qcc, not the build.
- **`q3/make-lab-test.txt`**: `make_lab_test=OK`. 1537 lines = the blob's 1528 + 4 header + 5 in row_c9, the change
  checked to be inside row_c9, and the whole change in `q3/e8_lab_test.diff`.
- **`q3/readout-trials.txt`** (`python3 -I -B docs/evidence/S-02/q3/readout_trials.py`, exit 0),
  `trials=PASS (20 cases)`. These are synthetic e8a/e8b folders and build records, one change per case, with
  `--trial`:
  - T1: both good, so E8=PASS.
  - FAIL, one case per FAIL route: T2 traced (C9's tracelogger `start_failed`), T3 init (`EBUSY`), T4 match (a C9
    line without its event), T5 counts (one ctl event too many), T6 dropped (`dropped=3`), T7 end (the monitor
    killed after 30 s), T8 end (ERROR), T15 match (the second client's events carry simd's pid).
  - INCONCLUSIVE: T9 serial.log, T10 a dumped file, T11 no DONE, T13 an UNREADABLE monitor line, T14 `state=ok`
    without a dump, T17 a dump not staged, T18 the wrong image, T19 secpolgenerate present, T20 `trial=DIFFERS`.
  - T12 (e8b with a KTRACE row: E8b INCONCLUSIVE, E8=PASS) and T16 (e8b init FAIL: E8=PASS, E8a's) show that E8b
    decides nothing alone.
- **`q3/readout-mutants.txt`**: `mutants=PASS (2 mutants)`. m1 (the dropped reading ignores the counts) is caught by
  T6 alone, m2 (counts accept more events than lines) by T5 alone.
- **`q3/try-scripts.txt`** (the fork's method of stop Q2: a scratch git repository, fake SDP tools, every try under
  `env -i`; `bash --norc docs/evidence/S-02/q3/try-scripts.sh`, exit 0):
  - build-q3.sh: every refusal by its message (usage, not a commit, not HEAD, a `GIT_` name, MAKEFLAGS, no SDP,
    tools, libsecpolev missing, the folder exists, a dirty tree).
  - One fake run to `build_q3=OK` with `trial=SAME`: 0 home-folder paths in the record, and the two images' `stage/`
    and `local/` differ only in `stage/ktrace-rows`.
  - Planted faults caught: not `profile=lab`, no ktrace-rows line, a changed policy, a vmdk naming another file, and
    a trial difference (`trial=DIFFERS`, which e8-run.sh refuses).
  - e8-run.sh: 10 refusals before any run folder.
  - Part 3: build-q3.sh's trial block (91 lines) is byte for byte build-q1.sh's, so `q1c/compare-try.txt` (R307)
    covers it.
- **`q3/autorun-try.txt`** (`bash --norc docs/evidence/S-02/q3/autorun-try.sh`, exit 0), `autorun_try=PASS`. It
  takes e8_autorun.sh's own monitor start and end lines (cut from the file) and runs them on the host's `dash` and
  `bash --posix` with a fake monitor:
  - normal: `how=term rc=0`;
  - ended at init: `how=ended_before_term rc=1`, never signalled;
  - ignoring SIGTERM: `how=killed_after_30s rc=137`.

  QNX's sh is not the host's (section 8).
- **`q3/blockcheck.txt`** (`python3 -I tools/loop/blockcheck.py docs/evidence/S-02/q3/block-q3.sh
  build/s02/empty-approved.txt .`, exit 1): only `REFUSED: sha256 1be73511... is not listed`; the uses hash, 7 run
  forms and both QEMU lines ok.

**Changes after a first check or try (A1):**
- `q3/make-lab-test.py`: its own line-count check stopped its first run (it wanted +4 in row_c9; the change is +5,
  row_plain's form). The count and its message were fixed, the refused output removed, and the script run again.
- `q3/facts.sh`: after its first record, the SAT kernel-call table's PERM_TEST entry was added. The record differs
  from the first only by those lines (`diff`).
- `scratch/e8_readout.py`: its first trial (in the session scratchpad, before it came into the repository) gave
  `trials=FAIL`. An early INCONCLUSIVE return printed no run verdict line: the readout's own fault, caught by the
  try. Every return now prints it.
- `scratch/e8_autorun.sh`: the fork found that the monitor's end was detected with `kill -0`, which an exited child
  not yet waited for still answers. That could have made a normal end look like `killed_after_30s`, a false FAIL.
  It now waits for the monitor's own END line and signals only while that line is missing (`autorun-try.txt`).
- `q3/readout_trials.py`: T3's run line was renamed to the autorun's new `how=ended_before_term`.
- `q3/block-q3.sh`: the fork drafted `# timeout: 2700` from this session's brief. It is 3000, as block-q2's two
  boots, before its blockcheck record (worst case about 2 x 1300 s per the fork's reading of e8-run.sh).

## 8. UNVERIFIED (not run in the sandbox: no SDP licence, no QEMU, no lab image)
- Every real tool:
  - `make target` and `make image PROFILE=lab` in the clone;
  - qcc with `-lsecpolev` and with the scratch lab_test;
  - mkqnximage with the added `crashlab/lib` folder;
  - dumpifs on the lab image.
- That the unchanged-image trial gives `trial=SAME` on the lab profile: mkqnximage compiles the policy there, and the
  three owner trials so far were the none profile.
- That the lab image has `libsecpol.so.1` and `libgcc_s.so.1` in `/proc/boot` (E1's none image has both), and that
  the monitor loads `libsecpolev.so.1` from `/data/crashlab/lib` under the enforcing policy.
- That root with type `default` may call `secpolev_init()` (its abilities are undocumented locally, F-Q3-3).
- Which pid and type a CUSTOM_PERM event names, the client's or simd's. The SAT table gives the event a `pid` and a
  `ptype`, but not which process they are (T15 shows the readout FAILs the match if they are simd's).
- F-Q3-4's clash itself, the monitor's event volume, and whether 64 buffers of 16 KiB flushed every 100 ms drop
  nothing (the drop count will show).
- That the scratch lab_test traces C9 as it traces C1-C8: the same code path, but only compiled here.
- That QNX's sh runs e8_autorun.sh as the host's dash and bash did: `grep -q`, `kill`, `wait`, `$!`.
- How long a lab run with the monitor takes (each boot has the lab's 1200 s QEMU timeout).

## 9. Questions for the lead
- **Q-Q3-1 C9 traced** (F-Q3-1). Recommended: (a) the scratch lab_test of section 3 item 1 in both images. That is
  five lines more in row_c9 and a four-line header (`q3/e8_lab_test.diff`), and E8a and E8b then differ in
  `ktrace-rows` only. Or:
  - (b) lab_test unchanged, and E8a traces C8 (the row before C9, which lab_test can trace): tracelogger beside the
    monitor in C8, the matching in C9 untraced. E8a's premise "C9 traced" becomes "a row traced".
  - (c) no E8a: E8b alone, which by Q6 decides nothing alone, so D12.1 (a) applies unless the owner chooses.
- **Q-Q3-2 The drop count** (F-Q3-2). Recommended: yes, the stricter reading of section 4: every
  `secpolev_get_dropped_count()` read 0, else FAIL. Or Q6's reading as ruled, with the count printed as data only.
- **Q-Q3-3 The monitor's type** (F-Q3-3, F-Q3-5). Recommended: root, with lab_test's type `default`, under the lab
  policy unchanged. Or a policy copy with a monitor type whose abilities come from a policy-generation (open mode)
  pass first: one more owner pass, and the policy becomes a second variable of E8.
- **Q-Q3-4 The "traced" reading and the start order.** Recommended: section 4's reading (C9's capture not `state=ok`
  is a FAIL of "beside tracelogger"), with the monitor started before lab_test as plan.md section 3 has it. The other
  order (tracelogger first, then `secpolev_init()`, where the pass condition's own clause "secpolev_init() fails
  beside tracelogger" would be met) is not run: it would be a third boot with a second variable, the start order. Or
  add it as an E8c, reported beside, deciding nothing.
- **Q-Q3-5 The block.** `q3/block-q3.sh` (`1be7351118d69d1a50106aef6bddba14010e0f9ce540daabb9e45a132d18bea7`), its
  uses file `q3/e8-run.sh` (`42195c35...`), 3000 s, two boots. Please list it if Q-Q3-1 to Q-Q3-4 are ruled as
  recommended. A ruling otherwise changes code, so it comes back as a stop first.
- **Q-Q3-6 For the spec, not E8's verdict.** The policy's checks are kernel-trace events (`PERM_TEST`, F-Q3-3). So a
  traced row's own `.kev` may already hold them, and an auditor could read them from lab_test's trace with no second
  trace consumer. Whether lab_test's tracelogger arguments keep the Security class, and whether a committed trace
  (T-04d's C6 or C7) holds `PERM_TEST` events, is UNVERIFIED: it needs the licensed traceprinter, the owner's.
  Should the owner's decode of a committed traced row look for them, as data for the amendment if E8a fails?
- **A lesson candidate** (section 1): a builder session can start with the SDP loaded, inherited from the owner's
  step-B shell. The suite's scratch builds then refuse its make. The builder checks `compgen -e` for `QNX_` names
  before a suite.

## 10. Suite
- Before `d497dfc` (E1's run 2), two runs (section 1). Run 1 FAILED, 101 failures, all of them scratch builds refusing
  the SDP's make (`suite-e1r2-run1.txt`). Run 2, with the SDP removed, was clean: `make host-test` 1560 tests PASS plus
  the tools folders P-01 56, P-01b 35, P-01c 31, S-02 39, SP-01 62, T-01f 3, T-04b 42, T-04d 7, T-04f 4, 0 skipped,
  exit 0. Then `make hero-test` 56 PASS, exit 0 (`suite-e1r2.txt`). 0 kernel fault lines.
- Before this note's commit: `suite-q3.txt` (its lines are in the commit message), run with the SDP removed as run 2
  was.
