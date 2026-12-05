# T-11 step 3b: the runner's reader, the snapshot, R352 D and E1 (NEXT 96 item 2; plan step 3b; Q-P5; R366 item 8)

Builder notes for the commit after 6a178ca (step 3a). Every result below is in a record in this folder, with the
command that made it; anything not run is marked UNVERIFIED. Host results only: nothing here ran on QNX.

## What changed
- `target/include/run_faults.h`: `rf_scenario_check` (with `rf_key_names`, `rf_uint`, `rf_ticks_or_none`,
  `rf_span_ok`, `rf_has_line`), sim_scenario_parse's file-level rules and F6, F7, F8 key rules in its order and with
  its reason texts, on the bytes the runner read (a NUL is a byte like any other). Every other key is read by name
  only. Includes unchanged (stddef.h, stdio.h, string.h; test_run_faults.py pins them).
- `target/include/run_snapshot.h` (new): `run_read_head` and `run_snapshot` (the plan's modes and flags).
- `target/include/lab_spawn.h`: `lab_spawn_want.type_name`; `lab_type_id` (secpol_resolve_name(NULL, name, 0) through
  dlopen and dlsym, as the runner reaches libsecpol only that way, R86); `lab_spawn_readback` compares the flags
  exactly (the flags read back without POSIX_SPAWN_SETTYPEID equal the flags set without it), refuses SETTYPEID when
  no type was asked for, and under an enforced policy requires the type id to be the id looked up, not
  SECPOL_INVALID_TYPE (and, as before, SETTYPEID present and the id not 0).
- `target/include/run_launch.h`: `launch_overflowed` (either listing over LAUNCH_MAX).
- `target/runner/runner.c`: one read of at most 16385 bytes (`run_read_head`), `scenario_sha256` from those bytes,
  `rf_scenario_check` before `rf_read_f7` (refusal: `runner: scenario refused: <reason>` and the usage line, exit 2),
  the snapshot after every refusal made before anything starts and right before the output files are opened (a
  failure: `runner: the scenario's snapshot in <out>: <step> (errno <n>)`, exit 1), simd started with the snapshot's
  path, `want.type_name` / `hw.type_name` at the two spawn functions, `launch_overflow` set after `launch_restarted`,
  `restarted_pid=overflow` first on the HAM and EXIT lines, exit 9 when rc is still 0 (R366 item 8).
- `target/runner/ham_setup.c`: `want.type_name = type;`.
- `tests/host/test_runner_source.py`: ALLOWED gains `run_snapshot.h`, with its stated reason (as for run_launch.h).
- Tests (new): `test_t11_reader.py` (6; driver `run_reader_host.c`, simd's side `sim_host.c` unchanged),
  `test_t11_snapshot.py` (7; driver `run_snapshot_host.c`), `test_t11_spawn.py` (3; driver `t11_spawn_host.c` with the
  test-only stand-ins `tests/host/stub_qnx/spawn.h` and `secpol/secpol.h`, whose flag values are their own).
- `tests/host/test_t11_launch.py` and `run_launch_host.c` (step 3a's) changed, for this stated reason: step 3b adds
  `launch_overflowed`, which the driver prints as an `O` line when the header has it, so L4's expected lines gain
  `O 0` (and `O 1` for 70 records); L3 requires the overflow line between the call and the kill loop; E1 (5 cases),
  E2 (runner.c's lines) and M2 are new.
- Evidence (new): `record.sh`, `checks.sh`, `mutants.py` (this folder).

## Where this step is more precise than the plan, or differs in wording (no ruled rule changed)
1. The reader is a new function run first; `rf_read_f7` and `rf_read_f8` stay after it, unchanged, since the runner
   needs their values (test_run_faults.py's cases of them pass unchanged). For a file the new check refuses, the
   runner now prints the parser's reason, not the older readers' (for example an F7 key twice:
   `line 14: duplicate key 'f7_priority' (first on line 12)`, not `D7.2: F7 declared twice (f7_priority on two
   lines)`). `docs/trace-format.md`'s sentence on the runner's D7.2 refusals is step 4's doc change. On every R2 file
   (valid), the older readers also accept what the new check accepts; that they never refuse after it is not shown
   for every input (UNVERIFIED beyond the files run).
2. R333 A1's 4097-byte file and R352 B2's "over 4096 bytes" were attacks on the old 4096-byte limit. Under D7.4 a
   version-5 file of 4097 bytes is valid, so A1's size file (version 5, with F7) is among R2's valid files; B2 is
   built at 16385 bytes, and the 4096-byte limit is shown with version-4 files (F2 rows).
3. The snapshot is made just before the output files are opened, so every refusal that exits before anything starts
   (argv, the scenario, F7's hog, F8's HAM configuration) leaves no snapshot folder. A row whose HAM is not running
   (rc 8) also leaves none: that check comes earlier.
4. E1: rc becomes 9 only when it is still 0 at the end; a row that already failed keeps its code, and its HAM and
   EXIT lines still say `restarted_pid=overflow`. The plan did not say which code wins.
5. R352 D: the type id is looked up inside `lab_spawn_readback` (before posix_spawn, as the plan says), through
   dlopen, because `secpol_resolve_name` cannot be linked directly (the runner is not linked with libsecpol, R86).
6. Three macros let a test driver build against a header before and after this step: `RF_SCENARIO_CHECK`,
   `RUN_LAUNCH_OVERFLOWED`, `LAB_SPAWN_WANT_TYPE_NAME`. No target source uses them.

## Question for the lead (Q-S3b-1)
In an overflow, the kept lists are not the whole folder, so the restarted set can hold an earlier record: test
`test_e1_65_earlier_reordered_none_new` lists 65 earlier records in another order with none new, and the set is
`R 1 3064` (an earlier record), on step 3a's moved code and on this step's. The plan says "the records it kept are
still killed", so the runner sends SIGKILL to that pid, which by then may belong to another process. This step does
as the plan says. Should the runner kill nothing in an overflow (exit 9 still), or kill only records whose HAMLAUNCH
line it can match to this row? No code changes until the lead rules.

## Records (this folder)
Red and green were made by `env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" bash --norc
docs/evidence/T-11/step3b/record.sh NAME`, the others by the same with `docs/evidence/T-11/step3b/checks.sh NAME`.
- `red.txt` (on 6a178ca's code, the step's new tests in place): test_t11_launch 17 tests, failures 18; test_t11_reader
  6, failures 49 (R1: 44 subtests); test_t11_snapshot 7, failures 11 (its driver did not build: no run_snapshot.h);
  test_t11_spawn 3, failures 15 (P1: 11 of 16 rows). Every failure message starts with its tag (93 of 93). On the old
  code L1, L2, R2 and R3 pass (they cover what stays). E1's messages show the plan's red: 65 earlier records and one
  new listed last give `['N0 65', 'N1 66', 'R 0']` (the new record dropped, no overflow reported). The older runner
  tests pass (test_runner_source 4, test_run_faults 9, test_t07b_spawn_source 3, test_t07b_runner_report 8,
  test_ham_conf 8).
- `green.txt`: every module OK, exit 0 each (17, 6, 7, 3, 4, 9, 3, 8, 8 tests).
- `compile-try.txt`: ntox86_64-gcc 12.2.0, `-c` only, on runner.c and ham_setup.c (the target sources that include a
  header this step changes, listed by grep in the record): each exit=0, `overall=OK`.
- `mutants.txt`: `MUTANTS=PASS caught=13/13 control=ok` (the snapshot's modes, read-back and read limit; the reader's
  byte check, key list, OR6 and F8 range; the read-back's flag test, type id, lookup flags and the no-type rule; the
  overflow's bound). m-r2 names R2 (the valid 2D file uses `goal`), not R1, whose rows never do: found in a trial in
  build/t11/try3 before this record, where it was NOT CAUGHT by R1.
- simd and the core are not touched here, so step 2's CORE_SAME and identity records stand.

## UNVERIFIED
- Everything on QNX: that `secpol_resolve_name(NULL, name, 0)` gives the id `posix_spawnattr_gettypeid` reads back in
  the enforcing image (if not, every restricted spawn is refused with `typeid`: the owner's blocks show it), the
  snapshot under /data/crashlab/out, the runner's refusal and exit codes.
- `make target` with qcc (the owner's build at step 5 is the record).
