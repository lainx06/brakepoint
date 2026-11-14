# T-05 review package (R1, R26; R70: commit 2, then stop)

Builder: Fable 5.2 / high. Base `22b655b`; card and lock `7143b3a` (owner); plan `0493080`, approved by R70 (recorded
verbatim in `plan.md`). **Nothing has run on the target yet**: every result below is from the host, inside the
sandbox. Not pushed. No Fable step was declined.

## What the lead reviews
- `review-r1-r26.diff`: `git diff 22b655b 2cdc93f -- Makefile host/ target/image/ locks/ target/tests/lab_test.c
  target/include/lab_ktrace.h`, 1108 lines (`wc -l`), SHA-256
  `a36477e2812cccadd9aa5f9ad568ccc66d33927a156e6c6ef81441dcd3658f08` (`sha256sum`). Files (`git diff --numstat`,
  added/removed): `Makefile` +87/-2, `host/a5-check.sh` +18/-3, `host/qemu-run.sh` +16/-1, `host/serial_dump.py`
  +247/-7, `locks/card` +1/-1 (the owner's change in `7143b3a`), `locks/ktrace` +1/-0, `target/image/autorun.sh`
  +16/-2, `target/include/lab_ktrace.h` +144/-0, `target/tests/lab_test.c` +273/-3; 9 files, 803 insertions, 19
  deletions.
- `docs/trace-format.md`, new section "Kernel trace (T-05)": the lines, the states, the dump, `ktrace.txt`, what is
  a problem of the run and what is not.
- `compile-check.sh` and `compile-check.txt` (sandbox, `ntox86_64-gcc -Werror`): `compile check: PASS`, 63 OK lines
  (`grep -c '^OK'`): the 20 programs, m1-m21 each applying to a clean copy of `target/` with its program building,
  and the new header's host harness. `lab_test.c` compiles and links with `TraceEvent` and `<sys/trace.h>`.
- `gate-2cdc93f.txt`: the baseline gate, run as a copy taken from the owner's baseline commit `52c59b5`
  (WORKFLOW's command) on HEAD `2cdc93f`: `PASS (every row equal, every guarded file unchanged ...)`, `exit=0`.
- `a5-sandbox.txt` (`host/a5-check.sh` in the sandbox, after commit `2cdc93f`): every item PASS except
  `git status --porcelain is empty`, which lists the sandbox's 11 placeholder files and this package's 5 files not
  yet committed. Outside the sandbox that item is the owner's check.
- Unchanged, shown by an empty `git diff --stat 22b655b 2cdc93f --` over them: `checker/`, `docs/checker-rules.md`,
  `host/a6_check.py`, `host/evidence.py`, `host/src_stamp.py`, `host/baseline_gate.py`, `tests/host/sim_replay.c`,
  `target/tests/fixtures/`, `target/sim/`, `target/runner/`, `target/controllers/`, `docs/device-contract.md`, every
  other header in `target/include/`, `tests/baseline/`, CLAUDE.md, `.claude/`.

## Commits
| # | Commit | Content | `make host-test` |
|---|---|---|---|
| 1 | `0493080` | plan | 701 |
| - | `7143b3a` | owner: card, CONTEXT, `locks/card` = T-05 | - |
| 2a | `2cdc93f` | R70 in plan.md; the capture change, its tests, the trace-format section | 771 |
| 2b | this | review package | 771 |
Each count is the `host-test: PASS (N tests, 0 skipped)` line of the run made just before that commit. The 70 new
tests, counted from each file's own run: `test_serial_dump` 18 -> 46, `test_qemu_run` +7 (`TestKernelTraces`),
`test_a5_check` 3 -> 7, `test_sim_image` 8 -> 16, `test_lab_ktrace` 14 (new), `test_ktrace_decode` 9 (new).

## What the change does, end to end
1. `locks/ktrace` says `C6 C7`. `make image PROFILE=lab` stages it as `/data/crashlab/ktrace-rows` (blob-checked,
   hashed) and writes `ktrace_rows=C6 C7` and `sdp_tracelogger_sha256=<hex>` into the manifest. The command stays
   `make lab`.
2. In the guest, for C6 and C7, `lab_test` starts `tracelogger -d1 -E -w -c -k 64 -b 256 -F 2 -A crashlab_row=<row>
   -f /dev/shmem/crashlab.<row>.kev`, waits for the file, calls `TraceEvent(_NTO_TRACE_START)`, runs the row as
   before, calls `TraceEvent(_NTO_TRACE_STOP)`, waits up to 10 s for tracelogger to end by itself, hashes the file
   and prints one `KTRACE` line. A capture that is not `ok` loses its file.
3. `autorun.sh` dumps each remaining file between `KDUMP` markers after the plant traces.
4. On the host, `serial_dump.py` replaces each dump by `ktrace <row>: <bytes> B, sha256 <hex>, dump: ok|bad`, checks
   it against `lab_test`'s own size and hash, and writes `ktrace/<row>.kev` and `ktrace.txt`; `qemu-run.sh` copies
   both into the run folder. Any inconsistency makes the run INCONCLUSIVE.
5. `make ktrace-decode RUN=<run>` (unsandboxed, needs the license) decodes each trace twice into `build/ktrace/`.

## Points for the lead (deviations from the plan, and what the code decided)
1. **A new header, `target/include/lab_ktrace.h`**, not in the plan's file table. It holds what can be tested on the
   host: the rule that names a capture's state, the reader of the rows file, tracelogger's options and the limits.
   `tests/host/lab_ktrace_host.c` runs it; `test_lab_ktrace.py` shows each step of "ok" failing once (T-01 M5
   lesson). The QNX calls stay in `lab_test.c`. Stricter, not asked for.
2. **`test_lab_judge.py`'s include allow-list gained `lab_ktrace.h`** (one name; the reason is in the test). The
   two refusals there (`sim_core.h`, `sim_scenario.h`) are unchanged, and a new test checks that the header
   includes only `<string.h>` and names no simulator or QNX call.
3. **States.** The plan listed six; the code has eight besides `ok`: it adds `trace_start_failed` and
   `trace_stop_failed` (a `TraceEvent` call returned an error; the errno is on the line). The `KTRACE` line also
   carries `logger_lines`, `start_errno`, `stop_errno`.
4. **Readiness.** `lab_test` waits until it can `open()` tracelogger's output file (not `stat()`: the R56 guard in
   `test_lab_judge.py` forbids it in this file), then 200 ms, then tries `_NTO_TRACE_START` for up to 2 s. Whether
   "the file exists" means "tracelogger is attached" is UNVERIFIED (point U below). If it is wrong, tracelogger
   should fail with a busy error and the state is `exit_nonzero` or `start_failed`: no trace, never a partial one.
5. **tracelogger's own output does not change the state**; it makes the trace not `usable` (`logger_lines` > 0 in
   `ktrace.txt`). So in the capture trial a trace that is complete but came with a message can still be looked at,
   and nothing uses it as evidence. The plan said only "any output makes the trace INCONCLUSIVE for the page".
6. **Stricter than the plan: a trace inconsistency is a problem of the run**, not only `match=no`. A dump that is
   not the file `lab_test` hashed, a row with `state=ok` and no dump, a dump of a capture that is not `ok`, a named
   row with no `KTRACE` line: each gives `dump_check_rc=3`, run INCONCLUSIVE. Only "the capture was not `ok` and
   left nothing" keeps the run COMPLETE (that row has no kernel trace). With any problem, no `.kev` is written.
7. **A5 item 4b is built into `a5-check.sh`** (the plan said I would scan by hand): every tracked `.kev` is read
   as bytes for the home folder and the login name, since item 4's text search skips binary files. Tests both ways
   for the path rule (R70 Q4) and for the byte scan.
8. **`locks/ktrace` is required for the lab profile** and takes only `none` or rows `C1` .. `C8` (the rows
   `row_plain` runs). A missing, linked or malformed file refuses the image build. The scratch repository of the
   host tests got `locks/ktrace` = `none` for that reason.
9. **`ktrace-decode` decodes every row with `match=yes`**, usable or not, and records `usable=` beside it, so a
   trial trace can be read. It writes only under `build/`. The filtered text R70 Q4 asks for is made by
   `host/ktrace.py` (commit 4), with the full text's hash from `decode.txt`.
10. **Mutant lab runs are traced too** while `locks/ktrace` names rows (the same image recipe). R70 Q15 plans none in
    this card; a later card that runs them gets two `.kev` files per run unless the lock says `none`.
11. **Test helpers changed, each with its reason in the file**: `fakeqemu.py` can append a given text to its console
    (`FAKE_SERIAL_EXTRA`); `Scratch.write_manifest` takes extra lines; `scratch_repo.py` has `locks/ktrace`. No
    existing test was removed or weakened; the existing dump tests pass unchanged.
12. **The frozen checker and the unchanged evidence check accept a traced run**: `test_lab_ktrace.py` adds the new
    manifest lines, `KTRACE` lines and `ktrace` summary lines to the made-up lab acceptance run and gets
    `A6 PASS ... (acceptance)` with its rule 9 line, and verdicts (not INCONCLUSIVE) from `checker/check.py`. The
    same test shows a left-over `KDUMP` marker failing the run, and why the lines start with `KTRACE` and not
    `TRACE`.

## UNVERIFIED until the target run (no qcc, QEMU or traceprinter in the sandbox)
- U: that tracelogger in daemon mode is ready once its file exists; that `_NTO_TRACE_START` from `lab_test` starts
  the trace it writes; that it ends by itself with exit status 0 after `_NTO_TRACE_STOP`; that it prints nothing.
- That `/system/bin/tracelogger` in the image is byte for byte the SDP's `x86_64/usr/sbin/tracelogger` (else
  `tracelogger_match=no`, and no trace is usable until that is ruled on).
- The size of a row's trace (estimate 2-3 MB, arithmetic only), the time the dump adds to a lab run, and whether
  tracing changes any row's outcome. Every such figure will be "in emulation, under these assumptions".
- That rows C6 and C7 still give their expected facts with tracing on. A different result is reported as it is.
- Everything about the trace's content (wide `TimerSettime` arguments, path-manager events, buffer sequence
  numbers): plan section 0.
- `make ktrace-decode` against the real `traceprinter` (tested with a stand-in only).

## The three approved commands (plan section 11), after the lead's OK on this package
Each outside the sandbox as one approved command, in the background, after `mkdir -p build/console` and a record of
free disk and memory; its console output is copied into the evidence folder with the home folder as `~`.

| # | Command | Expected |
|---|---|---|
| U1 | `timeout --kill-after=30 1500 make lab > build/console/t05-lab-1.txt 2>&1` | COMPLETE; TESTS total=12 pass=12; `KTRACE row=C6 state=ok` and `row=C7 state=ok`; two `ktrace ... dump: ok` lines; `ktrace.txt` `overall=OK`, both rows `usable=yes`; evidence check PASS |
| U2 | `timeout --kill-after=30 600 make ktrace-decode RUN=<the run id U1 printed> > build/console/t05-decode-1.txt 2>&1` | two decoded files, each identical on its second pass; `decode.txt` |
| U3 | `timeout --kill-after=30 1500 make sim > build/console/t05-sim-1.txt 2>&1` | COMPLETE; 21/21 PASS; evidence check PASS |

U1 is the capture trial. **I stop and report, changing nothing,** if the run is not COMPLETE, the evidence check
does not pass, any TEST is not PASS (a timing-only FAIL stays a FAIL; no re-run without a ruling), a `KTRACE state`
is not `ok`, a row is not `usable`, a hash differs, or a size limit is hit. If tracelogger does not end by itself I
report it and may propose the `SIGINT` variant; nothing is built before the lead rules (R70 Q5). U2 follows only a
clean U1; U3 comes with the report's regression step.

## Mistakes this round
- `test_ktrace_decode.py`, first run: one subtest removed a file the subtest before it had already removed (an
  error in the test, not in the Makefile). Fixed before the commit; 9 of 9 then.
- The first `compile-check.txt` listed the changed `target/` files without `lab_ktrace.h`, because the file was not
  tracked yet. Regenerated after commit 2a; the committed output lists all three.
- The plan's step 2 said "the first seven files of section 9"; the change also has the new header (point 1) and
  the three test helpers (point 11).
- None known in what has been tested beyond these.
