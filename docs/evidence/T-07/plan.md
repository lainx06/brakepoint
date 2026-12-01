# T-07 plan: F6 and F7, and the CYCLE and LAUNCH records

Builder: Opus 5.5 / xhigh (the card's line). Instruction: NEXT 61 (2026-12-01), verbatim in `next-61.txt` (sha256
`e36b42b1...`, the hash next.sh printed; copied from the mirror's `_lead/NEXT.md` and checked equal). A fresh session
in a shell that has not loaded the SDP (`compgen -e | grep -c '^QNX_'` printed 0). HEAD at the start: `e7654e7` (the
owner's T-07b commit, after the card's `143d156`). Compaction: none. No lab code is written before the OK.

Read in full: CLAUDE.md, `docs/CONTEXT.md`, `docs/WORKFLOW.md`, `docs/tasks/T-07.md`, `docs/tasks/T-07b.md` (R327, R328:
F8 stays out of this card, T-07b builds on it), `docs/trace-format.md`, `docs/scenario-format.md`,
`docs/device-contract.md`, `target/secpol/lab-policy.txt`, `docs/evidence/S-02/e5b/e5b.md`; `docs/spec-v1.md` by
heading: section 4, D6.1, D6.9, section 7, section 8, section 10 and the SP-02 amendment section (line 2329 on). Code
read for the answers below: `target/include/sim_scenario.h`, `sim_core.h` (struct, tick rules, printing),
`target/sim/simd.c` (lidar, log, ctl, on_tick, main), `target/runner/runner.c`, `tests/host/sim_model.py`, and the parts
of other files cited by line.

Every line reference below is to the file at `e7654e7`. "UNVERIFIED" marks what I have not checked or run.

## 0. Facts found while reading that shape this plan
- **F-1 lab_test's and sim_test's trace reader refuses any line it does not know.** `target/include/sim_trace_read.h`
  ends its read loop with `goto bad` for every line that is not one of today's kinds (line 476, after the END check at
  471-475), giving `<label>_trace_malformed_line_<n>`. lab_test reads every row through it (`lab_test.c:70`, and the
  baseline-guarded `target/include/lab_judge.h:17` includes it); sim_test too (`target/tests/sim_test.c:38`). So once
  simd prints LAUNCH and CYCLE, every lab_test and sim_test row on a new-form run is refused unless that reader learns
  the form. It is not a CHECKER_PATHS file (`host/freeze_check.py:49`) and not baseline-guarded
  (`tests/baseline/verdicts.json` "guarded"), but `lab_judge.h`, which reads through it, is guarded. Question Q-L1.
- **F-2 The host replay driver is guarded and is built against HEAD's headers.** `tests/host/sim_replay.c` is in the
  baseline's guarded list; it calls `sim_init`, `sim_print_head` (9 arguments) and `sim_print_trace`
  (`sim_replay.c:13-15`, 123, 130, 134), and a6 and `test_sim_replay.py` build it against a commit's own headers. So
  the new form must be opt-in inside the core (a NULL pointer by default) and `sim_print_head`'s signature stays as it
  is; every committed run then replays in its own form with no change to the driver or the identity tests.
- **F-3 The runner may include only the contract headers.** `tests/host/test_runner_source.py:4` ("never simd's rules
  (sim_core.h, sim_scenario.h)") and its `ALLOWED` set (line 27). The runner therefore reads the F7 keys with its own
  small reader, not with simd's parser.
- **F-4 The runner already refuses a repeated `--fault` with exit 2**, as "unknown or repeated argument"
  (`runner.c:588-589`; `usage()` returns 2, `runner.c:180-185`). R326 item 5's refusal adds D7.2's named reasons and a
  scenario-side case (section 1, scope 6).
- **F-5 No client message is handled before tick 0** (`simd.c:864-872`): CYCLE 0's `msgs` is 0 by construction.
- **F-6 `on_tick`'s call list is pinned** by `tests/host/test_simd_source.py:259-262`, and the handler names by line 46.
- **F-7 The matrix image stages exactly `simd runner lab_test <controller>`** (`Makefile:419-424`); the lab image copies
  every built program (`Makefile:426`).
- **F-8 The lab image's procnto has no `-P` option**: `procnto-smp-instr -mr -d 0777 -u 0777`
  (`docs/evidence/SP-02/e5d/records/e5o-20261201T200054Z/serial-excerpt.txt` lines 29-31, `pidin -p 1 arg`). So the
  unprivileged range is QNX's default, 1 .. 63 (QNX 8.0 Programmer's Guide, "Priority range", read locally:
  `com.qnx.doc.neutrino.prog/topic/overview_Priority_range.html`).
- **F-9 devc-ser8250 handles its internal events at priority 24** ("All internal events are processed at priority 24
  ... hard coded"; Utilities Reference, `devc-ser8250`, read locally).
- **F-10 tracelogger inherits lab_test's priority**: lab_test forks and execs it with no scheduling change
  (`lab_test.c:575-587`), and lab_test sets no priority of its own (no `sched` call in `lab_test.c`). What that
  priority is on the target is not in any record (UNVERIFIED; the shell default would be 10).
- **F-11 F8 is out** (R326 item 4); T-07b (R327, R328) adds `f8_at_tick` after this card closes. Here `f8_at_tick` is
  an unknown key, refused.

## 1. The scope items, how each is built and tested

### Scope 1: CYCLE and LAUNCH in simd (D8.3 (a), D8.7 (a), R326 item 3)
- **The core** (`target/include/sim_core.h`): a new record `struct sim_cycle_rec { uint64_t deadline_ns; uint64_t
  wall_ns; uint64_t done_ns; uint32_t msgs; uint32_t reserved; }` (32 bytes, `_Static_assert`ed), and a pointer
  `struct sim_cycle_rec *cyc` in `struct sim`. `sim_init`'s `memset` (line 811) leaves it NULL, and NULL means the
  committed forms: no LAUNCH, no CYCLE, so `sim_replay.c`, `sim_host`'s existing commands and every committed run's
  identity test print exactly what they print today (F-2). A new `sim_new_form(struct sim *s, struct sim_cycle_rec
  *cyc)` turns the form on; the caller owns the `ticks_total + 1` records (its own buffer, the card's words).
- **The wall side only.** A new `sim_cycle_done(struct sim *s, uint64_t deadline_ns, uint64_t done_ns, uint32_t msgs)`
  fills `cyc[s->tick]` (with `wall_ns` copied from the tick's TRACE record) after the tick's work. It is a wall-side
  function in the sense of the header's split (lines 8-14): no `sim_rule_*` function reads or writes a CYCLE field, and
  `test_simd_source.py`'s split check keeps holding (extended to name the new function).
- **simd** (`target/sim/simd.c`): main allocates the CYCLE buffer with the others (lines 769-775) and calls
  `sim_new_form` in both live and replay mode ("every run simd makes"). In `on_tick` (lines 608-626): `wall = now`, the
  deadline is the `deadline_ns` armed for this pulse (read before `arm_next` replaces it), then the step, the marks,
  `arm_next`, step 10 (`fire_fault`, `reply_due_logs`, and F6's release, scope 4), then `done = now_ns()` and
  `sim_cycle_done`. Tick 0 (lines 864-872): deadline = wall = `wall0` (the arm time, D8.3's gap 6), `done` after
  `arm_next(wall0)`, `msgs` 0 (F-5). `msgs` counts every message and pulse the dispatch loop handled between two tick
  pulses, the tick pulse itself excluded (a counter in the main loop at lines 873-884; `on_tick` takes the difference).
  D8.3's words are "client messages"; disconnect and unblock pulses are counted too, and the doc says so. No I/O, no
  lock, no busy work: two `clock_gettime` reads per tick already happen (one) plus one more.
- **Printing.** `sim_print_trace` prints, when `cyc != NULL`, one `CYCLE <tick> deadline_ns=<n> wall_ns=<n>
  done_ns=<n> msgs=<n>` line right after each TRACE line, ticks 0 .. `ticks_total` in order (fields in D8.3's order). A
  new `sim_print_launch(FILE *, const struct sim *)` prints `LAUNCH prefix=/dev/sim contract=<4|5> plant=1d` (R326
  item 3); simd calls it right after `sim_print_head`, so LAUNCH follows SCENARIO (and REPLAY in a replay) and comes
  before the first TRACE, printed before tick 0 like the head. SUMMARY's form is unchanged (no `cycle=` count; A1 counts
  the lines).
- **`docs/trace-format.md`**: a new section "The T-07 form" (added lines only): LAUNCH and CYCLE with their fields;
  the v5 SCENARIO keys; the FAULT F6 and F7 lines (Q-P2); the fault marks' `data1` 6 and 7; and a second determinism
  paragraph for the new form: CYCLE lines join the lines that may differ (live timing, R253 on D8.3), LAUNCH is compared,
  FAULT F6 and F7 are recomputed from the scenario like F1, F4 and F5. The existing claim (lines 143-148) stays as the
  committed forms' claim.
- **Tests (M1):** host tests through `sim_host` (below) that a new-form section has exactly one LAUNCH before TRACE 0
  and `ticks_total + 1` CYCLE lines in tick order, each right after its TRACE line, with `msgs` 0 at tick 0 and `done_ns
  >= wall_ns`; and that an old-form call (no `sim_new_form`) prints neither (byte-identical to today's output on every
  committed fixture). Red first: the new tests fail on HEAD's core.

### Scope 2: the host model and the C core on the host
- **`tests/host/sim_host.c`** (not guarded) gains `replay-new SCENARIO LOG [L]`: the existing replay with
  `sim_new_form` on, the fake clock it already uses (tick k at `WALL0 + k x 10 ms`), `deadline_ns = wall_ns`,
  `done_ns = wall_ns`, `msgs = 0`, all stated as host values (CYCLE is on the may-differ list). Its `scenario` command
  prints the v5 keys through `sim_scenario_format`, and `script` gains `lidar` reads under F6 (the frozen reading) and
  the core's F6 predicates (scope 4).
- **`tests/host/sim_model.py`**: F6 in `Run.sample` (the reported fields frozen at tick `f6_at_tick - 1`'s values over
  the fault's ticks), the FAULT F6 onset and end lines and the FAULT F7 line in `scenario_faults`, `launch_line(sc)` and
  the CYCLE ticks (0 .. `ticks_total`; values not modelled, as wall time is not today: model docstring line 6). It stays
  a separate model written from the documents (it reads no C).
- **Tests:** `test_sim_core.py`-style comparisons of `sim_host replay-new` with the model on random cases with F6 and
  F7 declared (contract 5) and on every committed fixture (contract 4: LAUNCH `contract=4`); the existing identity tests
  (`test_sim_replay.py`, a6's rule 9 tests, the committed-run replays) run unchanged and must pass unchanged.

### Scope 3: the scenario grammar (R326 item 2; OR4-OR8, OR13)
- **`target/include/sim_scenario.h`**: new fields `contract_version` (4 or 5), `f6_at_tick`, `f6_variant`, `f6_ticks`,
  `f7_at_tick`, `f7_ticks`, `f7_priority`, `f7_threads`, each with an "absent" value; new keys in `sim_key_names`
  (lines 65-73), each optional (OR7). Refusals, each exit 2 before any device is attached (simd's main returns 2 at
  line 751-754 before `ChannelCreate`), each with a fixed reason word in the message:
  - OR13: `contract_version` is `4` or `5`; any other value (`3`, `6`, `05`, `x`) is refused (`bad_contract_version`);
  - OR8: any F6 or F7 key in a file whose version is 4 (absent or `4`) is refused (`v5_key_in_v4_file`);
  - OR6: F6's three keys and F7's four keys each all or none (`incomplete_fault_keys`, naming the missing keys);
  - OR4: `f6_at_tick` 1 .. `ticks_total` - 1; `f6_variant` `a` or `b`; `f6_ticks` 1 .. `ticks_total` or `none`;
    `f6_at_tick + f6_ticks <= ticks_total` (`f6_out_of_range`);
  - OR5: `f7_at_tick`, `f7_ticks` as OR4; `f7_priority` 1 .. 63 except 30, 35 and 40 (`f7_priority_excluded` for
    those three); `f7_threads` 1 .. 2 (`f7_out_of_range`);
  - every other v5 key (`seed`, `log_delay_min`, `log_delay_max`, `log_delay`, `lidar_age_min`, `lidar_age_max`,
    `lidar_age`, the 2D keys) and `f8_at_tick` stay unknown keys, refused by today's rule ("unknown key").
  In this card a contract-5 file is today's grammar (every v4 key, `lidar_latency_ticks` required,
  `log_latency_ticks` and `f4_at_tick` optional) plus `contract_version` and the F6 and F7 keys; OR2 and OR3 (which
  refuse `log_latency_ticks` and `lidar_latency_ticks` in v5) are T-11's (R326 item 2), so they are not applied here.
- **The SCENARIO line.** A version-4 file (no key, or `contract_version=4`) prints today's line byte for byte; the
  version is on LAUNCH (`contract=4`). A version-5 file prints, after `f4_at_tick=..` and before the constants,
  `contract_version=5`, then F6's three keys if declared, then F7's four if declared, in that order. A group not
  declared prints nothing (OR7: an absent key has no value; `f6_ticks=none` is a value, "to the end"). Q-L2 asks
  whether this is the form wanted.
- **`docs/scenario-format.md`**: a new section "Keys new in v5 (T-07: the version, F6 and F7)", each key marked "new
  in v5", with its range, the all-or-none rule and the refusals; the existing table and rules unchanged (added lines).
- **Tests (A2, M2):** a host test per boundary through simd's own parser (`sim_host scenario FILE`, which runs
  `sim_scenario_parse`): each bound and one past it for every key; `f6_at_tick + f6_ticks` at and one over
  `ticks_total`; priorities 29, 30, 31, 34, 35, 36, 39, 40, 41, 1, 63, 0, 64; threads 0, 1, 2, 3; each lone key of each
  set; an F6 and an F7 key in a v4 file (no key, and `contract_version=4`); `contract_version` 3, 6, 05; `f8_at_tick`;
  `seed` and `log_delay_min` in a v5 file; a repeated F7 key. Valid files print `OK` with the SCENARIO keys; each other
  exits 2 with its reason. Red first: the v5 cases fail on HEAD's parser (today they are all "unknown key", so the
  valid-file cases are the red ones; the refusal cases are red where the reason word is asserted).

### Scope 4: F6 in simd's lidar (D6.9 (a))
- **The rule, in the core.** F6 is active at tick k when the file declares it and `f6_at_tick <= k < end`, where `end =
  f6_at_tick + f6_ticks`, or `ticks_total + 1` for `none`. While active, the reported reading (TRACE's `range_rep_mm`,
  `rep_tick`, `rep_valid`, and what `sim_lidar_read` returns) is the one reported at tick `f6_at_tick - 1` (so
  `measured_tick` stops advancing and the reading repeats); from `end` the reading is computed as today
  (`sim_rule_sample`, lines 723-750, gains the branch). Both variants freeze the reading; variant b also holds reads.
  The core exports `sim_f6_hold(const struct sim *)` (variant b active at the current tick) and `sim_f6_ends_now(const
  struct sim *)` (the current tick is `end` and `end <= ticks_total`), so simd's handlers take no decision of their own.
- **FAULT lines** (Q-P2), made from the scenario in `sim_rule_scenario_faults` (lines 479-491), so live and replay agree.
- **simd, variant b** (`simd.c`): `lidar_read` (lines 353-371), after its checks, returns `_RESMGR_NOREPLY` when
  `sim_f6_hold` is true and stores the read's `rcvid`, `scoid` and `coid` in a table of `SIM_LIDAR_HELD_MAX` (32) slots,
  as the log's `logwait` (lines 92-97); a read when all 32 are held gets `EAGAIN`. The release is Q-P8. A new
  `lidar_unblock` (EINTR, as `log_unblock`, lines 457-473) and `lidar_close_dup` (EBADF, as `log_close_dup`, lines
  476-485) are attached; after the loop, held reads get `EIO` as the log's do (lines 887-891).
- **`docs/device-contract.md`**: one new section at its end, "Faults new in v5", saying what a reader sees: variant a,
  every read returns at once with the reading of tick `f6_at_tick - 1` until the fault ends; variant b, a read is not
  replied while the fault lasts, and gets the current reading when it ends, `EINTR` on a signal, `EBADF` when its
  descriptor is closed, `EAGAIN` beyond 32 held reads, and `EIO` after the last tick when the fault lasts to the end; that
  F6 is a fault, never an allowance (D6.9 (a)); and that the contract-5 text as a whole is T-11's. No v4 line changes
  (A3: `git diff 143d156..HEAD -- docs/device-contract.md` shows added lines only, checked by a script).
- **Tests:** core tests on the host (frozen fields over the window and the end, the FAULT lines, the predicates, variant
  a and b, `none`, the fault ending at `ticks_total`, a frozen invalid reading when `f6_at_tick - 1 < L`); the model
  compared with the core; the accept-log parser refusing a FAULT F6 or F7 line (as it refuses F1 and F5,
  `docs/trace-format.md:126-129`; shown red if today's parser lets one through, UNVERIFIED which); `simd.c`'s source
  tests extended to the two new handlers (no I/O, no blocking call). The held-read path itself runs only on QNX: the
  block's traced F6b row is its test (A4).

### Scope 5: F7, the hog (D7.5 (a))
- **The program** `target/runner/hog.c` (in the runner's folder if the build compiles every `.c` there, UNVERIFIED until
  M3; otherwise its own group and one Makefile line), arguments `--priority P --threads N --wall-ms W`. It starts with
  SIGUSR1 and SIGTERM blocked (the runner sets the spawn's signal mask), opens `/dev/sim/motor` read-only (for the
  tick, by the status devctl; a read-only open is not policy-guarded, `docs/device-contract.md:166-170`), creates N
  busy threads with `PTHREAD_EXPLICIT_SCHED`, `SCHED_FIFO` and priority P, each waiting on a barrier, sets its own main
  thread to `SCHED_FIFO` at `min(P + 1, 63)`, and waits for SIGUSR1 ("go"). On go: it reads the tick (`start_tick`),
  releases the threads, and waits for SIGTERM or W ms. Then it sets the stop flag, joins the threads, reads the tick
  (`stop_tick`) and prints its record. Each busy thread spins on a loop that only reads the stop flag; each reads back
  its own policy and priority with `SchedGet` once, at its start. No I/O while it spins.
- **Its record**, to its stdout (a file the runner opens in the run's output folder, `hog.<label>.txt`, never readable
  by the controller): `HOG pid=<n> uid=<n> gid=<n> type=<name> priority=<P> threads=<N> start_tick=<n|none>
  stop_tick=<n|none> stop_by=<signal|wall|before_go> wall_ms=<W> start_ns=<n> stop_ns=<n>`, one `HOG-THREAD <i>
  policy=<SCHED_FIFO|other> priority=<n> errno=<n>` line per busy thread and one for main. The type is the hog's own
  `secpol_get_type_name` (dlopen'd, as the runner does); simd's CLIENT line for the hog's motor open gives the kernel's
  view of its pid, uid, gid and type beside it.
- **Security** (Q-P4): uid/gid 1001 and the type `default__hog`; no root.
- **simd records** `FAULT <f7_at_tick> F7 priority=<P> threads=<N> ticks=<n|none>` from the scenario (Q-P2), so simd
  needs nothing at run time from the runner or the hog. No busy work in simd or the runner.
- **The runner** starts and stops it (Q-P3) and writes one `HOG` line in its own section (F7 rows only; every other
  runner section is unchanged): `HOG path=<base> hog_sha256=<hex> pid=<n> pgid=<n> cred_uid=<n> cred_gid=<n>
  settypeid=hog go_tick=<n|none> term_tick=<n|none> hog=<exited:N|signaled:N|running> killed_by_runner=<0|1>`.

### Scope 6: the runner refusal (R326 item 5)
- A new portable header, `target/include/run_faults.h` (standard headers only; no simulator code), holds two checks the
  runner calls before it starts anything, both exit 2 through `usage()`:
  1. **argv:** with `--fault` given twice or more, F2 with F3 is refused as "D7.2: F2 and F3 cannot share a row (both act
     on the controller's group)", and a value given twice as "D7.2: fault <F> given twice". Any other second `--fault`
     keeps today's refusal (the runner arms at most one fault; several kinds per row are T-13's campaign grammar).
  2. **the scenario's F7 keys,** read by the runner's own reader (`contract_version`, `f7_at_tick`, `f7_ticks`,
     `f7_priority`, `f7_threads`; comment and empty lines skipped as simd skips them): a repeated F7 key is refused as
     "D7.2: F7 declared twice" before simd starts (simd would refuse it too, but only after the runner started it); an
     F7 key the reader cannot read is refused; `--hog` without F7, or F7 without `--hog`, is refused.
  The rest of the grammar stays simd's: the hog starts only after simd has attached its devices, which it does only
  after its own parse accepted the file (F-3; `simd.c:751-754` before 787).
- **Tests (A2):** `tests/host/run_faults_host.c` (built on the host from the header) and `test_run_faults.py`: F2 with
  F3, F2 twice, F4 twice, F2 with F4 (today's refusal), a repeated `f7_priority`, a commented-out F7 key (not read), a
  valid F7 row; each refusal exit 2 with its reason; and a source test that `runner.c` calls both checks before its
  first `start_child`. `test_runner_source.py`'s `ALLOWED` gains `run_faults.h`, with its reason (as T-04b added
  `lab_fd.h`), and a stricter check that the new header includes no simulator header. Red first: these tests fail on
  HEAD (no header; the old runner prints "unknown or repeated argument" for the argv cases). F-4 is stated in the red
  record: the old runner already refused those argv cases with exit 2, for a generic reason.

### Scope 7: the owner's block (outline in section 3)

### Scope 8: the readout `docs/evidence/T-07/readout.py` (run with `python3 -I -B`)
- Inputs: the block's raw serial logs (read from the scratch folder, never committed with dumps), the decoded traces,
  and HEAD's headers (it builds `sim_host` from them in `build/t07/`). Per boot and row it prints:
  - **A1** `records=PASS|FAIL <row> ...`: exactly one LAUNCH, before TRACE 0, with `contract` equal to the scenario's
    version (4 for M1-M5, 5 for the F rows); `ticks_total + 1` CYCLE lines, ticks 0 .. `ticks_total` in order, each
    right after its TRACE line, fields in D8.3's order and form;
  - **A4** for each F6 section: the replay through `sim_host replay-new` from the section's accept log, every line
    outside the new form's may-differ list equal; the model's TRACE fields and FAULT lines equal; FAULT F6 onset at
    `f6_at_tick` and end at `f6_at_tick + f6_ticks` when it is a number; variant a's `rep_tick` constant from the onset
    to the end; in the traced F6b row, `reference`'s control thread (thread 1 of the SPAWN line's pid) in the REPLY state
    on simd (its last send to simd's pid) for an interval inside the window, read with `host/ktrace.py`'s states
    (`ktrace.py:81`, 466) and aligned to cycles by the cycle marks;
  - **A5** for each F7 row: FAULT F7 at `f7_at_tick` with the scenario's priority and threads; the hog record's priority,
    `SCHED_FIFO` on every busy thread, uid not 0, type `default__hog`, the same uid, gid and type on simd's CLIENT line
    for the hog's pid; `|start_tick - f7_at_tick| <= 1` and `|stop_tick - (f7_at_tick + f7_ticks)| <= 1` (Q-L3 for the
    rows above simd's priority);
  - **A6** last: `F7.m2=KEPT|NOT_KEPT|OPEN readable=<n> withheld=<n>` by R326 item 6, with each withheld row's reason;
    then, as data with no rule, the same READY count for `f7_threads=1` at 33 and the largest lateness in each
    `f7_priority=50` row's window. The window is the ticks `f7_at_tick .. f7_at_tick + f7_ticks - 1` (the FAULT F7 tick
    to the last tick of the declared span); "dropped buffers" is `host/ktrace.py`'s CONTROL-buffer gap count
    (`buffer_gaps`, line 335) plus any drop count traceprinter prints; a READY interval is a run of the `ready` state of
    that thread of 10,000,000 ns or more whose first event lies in the window's time span (the cycle marks of its first
    and last tick). The numbers 5,000,000 ns, 2 rows and 10 ms are R326's and are constants in the script.
- **Seeds** (A1, new read checks): a CYCLE line removed, two CYCLE fields swapped, a second LAUNCH, LAUNCH after TRACE
  0, `contract=4` on a v5 row; each must give `records=FAIL`. **Mutants** (A6): a READY interval cut to 9.99 ms, one
  dropped buffer, one late cycle (5,000,001 ns) in the window; each must change the F7.m2 line as the rule says (a
  withheld row; with fewer than 2 readable, OPEN; with no interval in a readable row, NOT_KEPT). All tried at stop 1 on
  host-made sections (`sim_host replay-new` output with planted lines) and synthetic traceprinter text in
  `host/ktrace.py`'s format, recorded with their outputs.

## 2. Milestones (each red then green from clean builds, the suite before each commit)
- **M1 (scopes 1, 2):** the core's CYCLE buffer and LAUNCH, simd's new form, `sim_host replay-new`, the model's new
  form, `docs/trace-format.md`'s section; `test_simd_source.py`'s pins extended (Q-P9). Red: the new tests on HEAD's
  headers. Green, plus every identity test unchanged.
- **M2 (scopes 3, 4, 6):** the grammar, F6 in the core and simd, the runner's D7.2 checks and F7 reader, both docs'
  new sections. Red then green per refusal and per F6 rule.
- **M3 (scope 5):** the hog, the runner's start and stop, `default__hog` in `target/secpol/lab-policy.txt`, the hog
  staged in the lab and matrix images; host tests for what can run on the host (the runner's F7 reader and its use,
  the hog's argument checks through a host build of its parser if it is split into a portable header, source tests for
  the hog's spin loop: no I/O, no system call but the flag read). A compile try of `simd.c`, `runner.c` and `hog.c` with
  `ntox86_64-gcc` and the lab's `-Wall -Wextra -Werror` inside the sandbox (the compiler runs without the licence
  check; `qcc` does not), recorded; the owner's build is the first full build.
- Each commit runs `make host-test` and `make hero-test` first (separate step, read, then commit; R305 kernel-log check
  after), records them as `suite-<m>.txt` files as SP-02 did, and lists its paths by name.

## 3. Stop 1: the build and the block (outline)
- **Build** `docs/evidence/T-07/build-t07.sh <commit>` (the owner's shell, SDP loaded, Docker Desktop quit): a clone of
  the commit under `~/t07-scratch/` (no path in the repo), built as `make matrix` builds (`make target`, `make
  matrix-ctl CTRL=target/controllers/reference.c NAME=reference`, `make image PROFILE=matrix`, unchanged, each under
  `env -i` with the SDP's variables and the SDP's make by full path, as S-02's `build-q4b.sh`), then one scratch image
  from that image folder with exactly these changes: `stage/autorun.sh` = `docs/evidence/T-07/scratch/t07_autorun.sh`;
  `stage/bin/t07_rows` (the scratch row driver, compiled with the clone manifest's qcc flags); `stage/t07/` with the
  row lists and the scenario files; `stage/ktrace-rows` per boot. Each traced boot gets its own image (the row list
  differs). The record ends `build_t07=OK` with the SHA-256 of every input and output, the SDP, qcc, make and
  mkqnximage versions and command lines (the S-02 pattern).
- **The row driver** `docs/evidence/T-07/scratch/t07_rows.c`, headed "throwaway, not product code": for each line of
  its row list (label, scenario, fault, at tick, traced or not) it runs the lab's runner with the lab's controller and
  hog, and for a traced row wraps it in the lab's capture as `lab_test` does it (`target/include/lab_ktrace.h`'s
  arguments, `TraceEvent` start and stop, the same KTRACE line), then prints the runner section, the simd section, the
  hog's record as a section `hog.<label>`, and one `DUMPTIME label=.. bytes=.. ns=..` line per simd section it writes
  (Q-P7's dump time, measured as the time its writes to the console take).
- **The autorun** (scratch, as S-02's): the env section, the od dump of every staged program, `lab_test ... --matrix
  reference` (M1-M5, new form) in the normal boot only, then `t07_rows`, the kernel-trace dumps, one DONE line.
- **Boots** (two virtual CPUs, `-smp 2`, TCG, 1 GiB, no `-icount`, no `sleep=`, the matrix run's QEMU line):
  | Boot | Rows | Traced |
  |---|---|---|
  | `t07n` (normal) | M1-M5 (lab_test); F6a with 100 ticks, F6a `none`, F6b with 100 ticks, F6b `none`; F7 at 20 (2 threads), 33 (1), 33 (2), 50 (2) | none |
  | `t07t1` (traced) | F7 33 (2) x 2, F7 33 (1), F6b with 100 ticks | all four |
  | `t07t2` (traced) | F7 33 (2) x 2, F7 33 (1) | all three |
  So 4 traced rows at 33 with 2 threads (R326 item 6 needs at least 2 readable; the card at least 3 traced), 2 traced
  at 33 with 1 thread (the data line), one traced F6b row (A4).
- **Scenarios** (evidence files `docs/evidence/T-07/scn/*.scn`, contract 5, never fixtures): F6 rows on f0's values with
  a standing person at 9000 mm (`person_appear_tick=0`, so the reported range changes every tick and the freeze shows),
  `ticks_total=600`, `f6_at_tick=200`, `f6_ticks=100` or `none`; F7 rows on f0's values (`ticks_total=600`, no person),
  `f7_at_tick=200`, `f7_ticks=150` (at least 100, R326 item 6).
- **The block** `docs/evidence/T-07/block-t07.sh` with its `# uses:` file `t07-run.sh` (boot one image under
  `timeout`, the raw serial log to `~/t07-scratch/runs/<boot>-<UTC>/`, QEMU stopped through its pidfile, the KDUMP
  sections cut into `.kev` files and decoded twice with the SDP's `traceprinter` as `make ktrace-decode` does, both
  passes equal). It checks `QNX_HOST` (an SDP block, R237 Q3), refuses GIT_* variables and a running QEMU, runs every
  boot even after a failure, and prints a verdict summary line per boot (R220). Timeouts and times: Q-P6.
- **Before the hand-off:** the readout run on host-made sections (seeds and mutants), the scripts tried once (T-05
  lesson), `reader-refusals.txt` (Q-P1), the word diff of the QEMU line against the committed matrix run's, the suite.

## 4. The plan questions

**Q-P1 Every lab command that runs a CHECKER_PATHS reader after a run, and what it prints on a new-form run.**
| Command | Reader it runs | On a new-form run |
|---|---|---|
| `make sim`, `lab`, `matrix` (and any profile) through `host/qemu-run.sh` | `host/serial_dump.py` (`qemu-run.sh:468`), which imports `host/evidence.py` (`serial_dump.py:73`) | evidence.py's owned kinds are a fixed list (`evidence.py:14-18`); LAUNCH and CYCLE are not in it, so the marker parse probably passes them as text. UNVERIFIED |
| `make a6-check` (`Makefile:841`) | `host/a6_check.py` over every run folder | rule 9 replays each section with `sim_replay.c`, which prints the committed form (F-2), so a new-form section cannot match; expected: a FAIL for that run. UNVERIFIED text |
| `make matrix-judge RUN=..` (`Makefile:688-699`) | `checker/check.py matrix` (`checker/evidence_in.py`) | expected refusal; UNVERIFIED text |
| `python3 -I host/evidence.py check-run DIR` / `trace-hashes DIR` (`evidence.py:52-54`) | evidence.py | trace-hashes counts TRACE lines; check-run's cross-checks; UNVERIFIED |
| `./verify.sh` (`verify.sh:155-178`) | a6, `checker/check.py`, `host/replay.py` (imports a6 and evidence, `replay.py:30-31`), `host/verify_report.py` | only runs on its committed run list; a new-form run is not in it |
| `host/run_report.py` (imports a6, evidence, ktrace: lines 49-52); `make ktrace-decode` and `host/ktrace.py` (imports evidence, line 68); `host/features_table.py` (line 41) | evidence.py, a6 | expected refusal where they parse simd sections; UNVERIFIED |
| lab_test's rows and sim_test's rows (target side) | `sim_trace_read.h` (not CHECKER_PATHS; read by the guarded `lab_judge.h`) | every row of a new-form run: `<label>_trace_malformed_line_<n>`, so TEST INCONCLUSIVE (F-1, `sim_trace_read.h:476`) |
At stop 1 each host reader in this table is run on a host-made new-form run folder (a copy of a committed matrix run's
layout under `build/t07/`, its simd sections replaced by `sim_host replay-new` output), and the exact output is
recorded in `docs/evidence/T-07/reader-refusals.txt` and the report (R326 item 1). The block itself runs none of
them (its runs are scratch boots read by the readout only); M1-M5's lab_test TEST lines in boot `t07n` show the
target-side refusal (Q-L1).

**Q-P2 The FAULT line forms (D8.1) and their place in D7.2's order.** FAULT keeps its existing shape (`FAULT <tick>
F<n> key=value ...`, `docs/trace-format.md:43-47`), each key once in this fixed order, decimal or a fixed word:
- `FAULT <f6_at_tick> F6 event=onset variant=<a|b> ticks=<n|none>`
- `FAULT <f6_at_tick + f6_ticks> F6 event=end variant=<a|b>` (only when `f6_ticks` is a number; the end tick is at most
  `ticks_total`, OR4, and a scenario FAULT at `ticks_total` is recorded, since step 7 runs before `done` is set,
  `sim_core.h:857` and 862-866)
- `FAULT <f7_at_tick> F7 priority=<P> threads=<N> ticks=<n|none>`
Within a tick, D7.2 (a)'s order: the scenario's lines F1, F4, F5, F6, F7, then the armed F2/F3. Today's function makes
F5 (tick 0 only), F1, F4 (`sim_core.h:479-491`); F6 and F7 are appended after F4, and since F1, F4, F6 and F7 are all
at tick 1 or later, the printed order (record order, `sim_core.h:1163`) is D7.2's. An F6 end and an F7 onset in one
tick print end then F7. The fault marks carry `data1` 6 and 7 (`sim_marks.h:43-46` emits every FAULT record's number).
In a replay they are recomputed from the scenario and are not accept-log input.

**Q-P3 How the hog's start and stop are tied to ticks, and its record.** The runner already reads the tick from the
motor's status devctl (`tick_now`, `runner.c:253`) and polls every 10 ms (`POLL_NS`, line 81) in its wait loop
(lines 814-840). For an F7 row: right after the device wait (line 696) and before the controller's spawn, the runner
spawns the hog (restricted, its own process group, SIGUSR1 and SIGTERM blocked in the spawn's mask, stdout to
`hog.<label>.txt`); the hog prepares and waits. In the wait loop, the first poll that reads a tick `>= f7_at_tick`
sends SIGUSR1 (go; `go_tick`), and the first that reads `>= f7_at_tick + f7_ticks` sends SIGTERM (`term_tick`); with
`none`, SIGTERM goes when simd has ended. The hog reads its own `start_tick` right after go and `stop_tick` after its
threads stopped. A 10 ms poll can see a tick one tick late, so both are expected within one tick of the declared ones
(A5). The hog's own bound `--wall-ms`, set by the runner, ends it when nothing else can: `f7_ticks x 10 ms` when P is
above the runner's 35 (the runner and simd cannot run then, so no tick-based stop can come), else that plus 2000 ms as a
backstop that a normal row never reaches (its record says `stop_by=`). After simd ends the runner reaps the hog (at
most 2 s, then SIGKILL to its group, recorded), before it ends the controller's group. The record is in scope 5;
the runner's `HOG` line beside it.

**Q-P4 The hog's security type and `SCHED_FIFO` without root.** The policy (read first) gives restricted types by
`derive_type` from `default` with a spawn tag (`lab-policy.txt:102-103`) and the base type no ability beyond `nonroot`
and `signal:9` (98-101). Proposed additions, nothing else changed: `type default__hog;`, `derive_type default hog
default__hog;` and `allow default__hog self:ability { prot_exec pgrp map_fixed };`, the same set secpolgenerate learned
for the unapproved_client's spawn (`lab-policy.txt:117-121`): no `sim_motor:write`, no `sim_ctl:open`, no `signal`, no
`fork`. The runner spawns it with `secpol_posix_spawnattr_settypeid(..., "hog", ...)` and `posix_spawnattr_setcred`
(uid 1001, gid 1001, constants in the runner; Q-L5), as it spawns the controller (`runner.c:349-369`). Priorities: QNX
8.0 lets an unprivileged thread take 1 .. 63 and needs `PROCMGR_AID_PRIORITY` only above the maximum
(`pthread_setschedparam`: "In order to change the thread's priority to a value above the maximum permitted for
unprivileged processes, your process must have the PROCMGR_AID_PRIORITY ability enabled"; Programmer's Guide,
"Priority range"), and this image sets no `-P` (F-8); OR5 keeps every hog priority in 1 .. 63, so no ability is
asked for. UNVERIFIED on the target: whether the enforcing policy lets a non-root process under a type with only these
abilities take `SCHED_FIFO` 50 (S-02's hog ran as root, `e5b.md:103`). The hog records what it got; a refusal makes the
row's A5 fail, and then I stop and give the lead the options, never root and never a broader type.

**Q-P5 Priorities against each hog band, and trace drops at 33.**
| Thread or process | Priority | Source |
|---|---|---|
| procnto's clock IST and IPI IST; idle | 254, 255; 0 | "Priority range" page |
| simd's dispatch thread, its tick pulse | 40 | `simd.c:68`, 856 |
| runner (after the spawns) | 35 FIFO | `runner.c:79`, 771-772 |
| reference's control thread; log thread | 30; 10 FIFO | `reference.c:22-23`, 125-135 |
| devc-ser8250's internal events | 24 | Utilities Reference, devc-ser8250 |
| children at spawn (controller, hog before it raises itself) | 10 RR | `runner.c:80`, 361 |
| tracelogger | lab_test's (inherited) | `lab_test.c:575-587`; value UNVERIFIED (F-10) |
| lab_test, autorun's shell, slogger2, pipe, devb, random and the image's other processes | default, UNVERIFIED (no `pidin` priority listing is recorded) | none |
- Hog at 20: above tracelogger and the default processes, below the serial driver's 24 and the controller's 30.
- Hog at 33: above everything but the runner, simd and procnto's ISTs. With 2 threads on 2 CPUs it starves
  tracelogger, lab_test and the serial driver for the hog's span (1.5 s). **Yes, a hog at 33 can make the trace drop
  buffers:** the kernel keeps filling its buffers (`-k 64`, `docs/trace-format.md:302-304`) while tracelogger cannot
  write them out; whether 150 ticks fit is UNVERIFIED (the event rate under the hog is not measured). A drop withholds
  the row by R326 item 6, never a guess. Q-L4 offers one change for the block.
- Hog at 50: above everything but procnto's ISTs; simd and the runner stop for the hog's wall span (`f7_ticks x 10 ms`),
  which shows as late cycles and a STALL (E5's c1 says withheld). These rows are not traced.
- Serial output: nothing is printed during a row (simd prints after its last tick; the driver prints after the row), so
  the serial driver being starved during the span delays no record; whether a console write by another process blocks
  then is UNVERIFIED.

**Q-P6 The block.** Three boots in one block (section 3), each under its own `timeout` and the block's `# timeout:`.
Estimates, UNVERIFIED until the block runs: `t07n` about 4-5 min (boot and binary dumps about 1.5 min as S-02's boots,
M1-M5 about 70 s, 8 F rows of 600 ticks with set-up about 10-15 s each); `t07t1` and `t07t2` about 3-6 min each
(traced rows add their dumps, up to 16 MiB each by the capacity limit). Per-boot QEMU timeout 1800 s; block timeout
6000 s; run-block.sh starts no block that would pass 23:40. The rows are listed in section 3; the traced rows are named
in each traced image's row list (not `locks/ktrace-matrix`, which this card does not change).

**Q-P7 CYCLE's memory and serial bytes per tick.** Memory: 32 bytes per record (the struct above), `ticks_total + 1`
records: 19.2 KB for a 600-tick row, 1.92 MB at the 60000-tick maximum, beside today's TRACE buffer (48 bytes per tick
by `struct sim_tick_rec`'s fields, `sim_core.h:62-74`; arithmetic, not measured) and the 65536-record event pool.
Serial: one line per tick, for example `CYCLE 600 deadline_ns=47821108604 wall_ns=47821120000 done_ns=47821250000
msgs=3` is 85 bytes with the newline at 11-digit times (S-02's guest times were 11 digits, `e5b.md:17`), about 51 KB
per 600-tick section, and one LAUNCH line of 42 bytes per section. The dump time is measured in the block (the
driver's `DUMPTIME` lines) and reported with these figures (A9).

**Q-P8 How a variant-b read is held with no I/O, and what ends it.** `lidar_read` returns `_RESMGR_NOREPLY` and keeps
the receive id, server and client connection ids in a fixed table, exactly as the log's deferred writes
(`simd.c:435-439`); `MsgReply` and `MsgError` are kernel calls that do not block (`docs/device-contract.md:351-354`),
so the dispatch thread never waits and nothing is written while the ticks run. A held read ends by: (1) the fault's
end: at the start of tick `end`, in step 10 after the armed fault and the log replies, simd replies to every held read
with that tick's reading (the normal one again) and 24 bytes; (2) a signal to the reader: the channel has
`_NTO_CHF_UNBLOCK`, so the unblock arrives as a message and `lidar_unblock` answers `EINTR`, as the log does (an F2
kill of a held controller is expected to show this first); (3) its descriptor closed: `lidar_close_dup` answers
`EBADF`; (4) the run's end with the fault still on (`none`, or a run that stops early): `EIO` after the last tick,
unrecorded, as the log's `end`. None of these is a record (reads were never recorded); the traced F6b row's kernel trace
shows the hold.

**Q-P9 Every expected output a host test changes, with its reason (none for a committed run).**
- `tests/host/test_simd_source.py`: the pinned `on_tick` call list (lines 259-262) gains the CYCLE call and the F6
  release (scope 1 and Q-P8 add steps to the tick); the handler list (line 46) gains `lidar_unblock` and
  `lidar_close_dup` (Q-P8 needs them). The I/O and blocking checks are applied to them too (stricter).
- `tests/host/test_runner_source.py`: `ALLOWED` (line 27) gains `run_faults.h` (scope 6 needs a host-testable check;
  it holds no simulator code, which a new check enforces).
- Tests that pin the staged program list or the source blobs of the lab and matrix images, if the hog changes them
  (for example `test_git_guard.py:220`, 271-272 count `src_blob_files`, `test_matrix_target.py`): each one found at M3
  is listed in M3's red/green record with the reason "the hog is a new lab program (scope 5)". Which tests these are is
  UNVERIFIED until M3 (I have not run the build-chain tests against a changed Makefile).
- `tests/host/test_t03b_r104.py` reads `lab-policy.txt` (line 13): whether a new type changes an expected value is
  UNVERIFIED until M3; any change gets the reason "the hog's own type (Q-P4)".
- No expected output of a committed run changes: the identity tests and every committed run's replay stay as they are
  (A3); a new-form expected output exists only in new tests.

## 5. Questions for the lead
- **Q-L1 (F-1) The target-side reader.** (a) Leave `sim_trace_read.h` as it is: from T-07 on, lab_test's and sim_test's
  rows on a new-form run are INCONCLUSIVE (`trace_malformed`), so `make lab`, `make matrix` and `make sim` give no row
  verdicts until a later card teaches the reader; the block's M1-M5 TEST lines show it, and the report lists it with
  R326 item 1's refusals. (b) Teach it the new form here (one LAUNCH before TRACE 0, one CYCLE after each TRACE, FAULT
  F6/F7, a mixed section refused): lab_test keeps judging, but the guarded `lab_judge.h`'s behaviour changes through
  its include, which the baseline gate does not see, and the change accepts more input (CLAUDE.md: an unrequested
  change may only refuse more). **I propose (a).**
- **Q-L2 The SCENARIO line.** Proposed: today's line for every version-4 file, including `contract_version=4` (LAUNCH
  carries `contract=4`); for version 5, `contract_version=5` and only the declared groups' keys. The other choice is to
  print `contract_version=` and every new key (with `none` when absent) in every run, which changes the v4 SCENARIO line
  against D7.1's "prints today's SCENARIO line".
- **Q-L3 A5 for rows above simd's priority.** With `f7_priority=50` the plant's ticks stop while the hog runs, so its
  stop tick cannot be `f7_at_tick + f7_ticks`; the hog ends on its wall bound. Proposed reading for those rows: the
  start within one tick of `f7_at_tick` and `stop_by=wall` with `stop_ns - start_ns` within 10 ms of `f7_ticks x 10 ms`
  (the stop tick printed as data). Or a ruling that A5's stop check covers only rows below the runner's priority.
- **Q-L4 tracelogger in the traced F rows.** (a) As lab_test starts it (inherits the driver's priority, about 10, F-10):
  the rows show whether the lab's own capture survives a hog at 33. (b) Start it at 34, between the hog's 33 and the
  runner's 35, so the capture can drain its buffers during the hog; one stated variable in the assumption list. With (a)
  every traced row may drop buffers and F7.m2 may end OPEN for that reason alone. **I propose (b),** fixed before the
  block, never chosen after seeing data.
- **Q-L5 The hog's uid.** (a) uid/gid 1001 set by `posix_spawnattr_setcred`, with no passwd entry (no build-chain
  change; that QNX runs a process under a uid with no entry is UNVERIFIED). (b) A second user from mkqnximage
  (`--users=`; `Makefile:148-149`), a build-chain change whose multi-user syntax is UNVERIFIED. (c) The controller's
  `ctl_user`: rejected, since the controller could then signal the hog. **I propose (a).**
- **Q-L6 Scope 6's red.** The argv cases were already refused with exit 2 (F-4); their red shows the old generic reason.
  The new case with a real effect is a repeated F7 key refused before simd starts. Is that R326 item 5 as meant?

## 6. Guarded files and the A7 check
- No milestone touches `checker/`, `docs/checker-rules.md`, `host/evidence.py`, `host/a6_check.py`,
  `host/freeze_check.py`, `tests/baseline/`, `checker/thresholds.json`, `target/tests/fixtures/`, any committed run,
  another card's evidence, `docs/CONTEXT.md`, `docs/WORKFLOW.md`, `docs/spec-v1.md`, CLAUDE.md, `.claude/`, nor the
  baseline's other guarded files `tests/host/sim_replay.c`, `target/include/lab_judge.h` and `host/src_stamp.py`.
- A7: `docs/evidence/T-07/a7_paths.py` lists the paths of every commit from `143d156` to HEAD whose subject does not
  start with `lead:` or `owner:`, reading git's tree (never the working tree), and refuses each path above (and any
  `docs/evidence/<X>/` with X other than T-07); seeds in a scratch repository: one planted commit per refused kind,
  each refused. At the close: the baseline gate at `fbc7860` by WORKFLOW's command, exit 0.

## 7. UNVERIFIED (not run or not checked for this plan)
- Every target behaviour above: the held reads, the hog's priorities as a non-root process, uid 1001 with no passwd
  entry, the hog's start and stop latency, trace drops at 33, the dump time.
- What each CHECKER_PATHS reader prints on a new-form run (Q-P1; recorded at stop 1).
- The priorities of tracelogger, lab_test and the image's other processes (F-10, Q-P5).
- Whether the runner's folder builds every `.c` in it; which build-chain tests pin the staged programs (Q-P9).
- Whether today's accept-log parser already refuses a FAULT F6/F7 line (scope 4's red).
- The block's times (Q-P6).

## 8. First commit
`locks/card` set to `T-07`; `docs/evidence/T-07/next-61.txt`; this plan; the suite records `suite-plan*.txt`, after
`make host-test` and `make hero-test` exit 0 with 0 kernel fault lines after (R305). No lab file changes in it.
