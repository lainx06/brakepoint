# T-07b stop 3b: the block package for F8 in the lab (NEXT 80 and 81, R346, R347)

Builder: Opus 5.5 / xhigh, one session for NEXT 80 and NEXT 81, in a shell that had not loaded the SDP (`compgen -e |
grep -c '^QNX_'` printed 0 before the compile try; the suite's wrapper refuses to start otherwise, section 7). The files
were written at HEAD `e5e22b8` (M3); the suite's runs 2 and 3 ran at `dc52d18`, the owner's commit of R347 (F-S3b-3,
F-S3b-4). **Compaction: auto, during NEXT 80's step 1, three times**: the session's transcript holds three compaction
records, 2026-12-03 15:25:12Z and 15:47:56Z (while step 1's files were being written or tried) and 16:23:03Z (after the
suite's run 1 ended, before its result was read); the resume note's entry of about 15:25Z says "twice", which the
transcript does not show. After the first two, R339's re-read: `next-80.txt` (its SHA-256 `ed8185e8…` checked again),
R344-R346 and the resume note. After the third it was not done before run 1's result was read and reported; it was done
at NEXT 81, before run 2 (`next-80.txt` `ed8185e8…` again, R344-R347, the resume note). None from NEXT 81's printing to
run 3's start; a later one is named in `suite-stop3b.txt` and the hand-off line. Nothing here booted or ran QEMU, and no
SDP program ran but `ntox86_64-gcc` (the compile try); the SDP's `ham`, `hamctrl` and `libham.so.2` were read as data
(copied and hashed). No verdict on A5: every readout line in this stop's records is a `TRIAL` line on host-made logs, or
a reading of E3's committed real rows.

## 1. The owner's command (R317 item 2), once the lead lists the block
In the Ubuntu terminal app, from the repository root, at the commit that holds this file, with the SDP loaded
(`. ~/qnx800/qnxsdp-env.sh`), `unset MAKEFLAGS`, Docker Desktop quit:
```
bash docs/evidence/T-07b/build-t07b.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-t07b.sh
```
The block's SHA-256 for `_lead/APPROVED.txt`: `47b6b0a417f63917593fd16428fc59d05e1246d4cdfc3ad9c6a79b6ce71be067`
(`docs/evidence/T-07b/block-t07b.sh`); its one `uses` file is `t07b-run.sh` (`434459c1…`, named in the block).
Scratch goes under `~/t07b-scratch/stop3/` (refused if it exists). Both outputs go to the lead. Then the builder, in
the sandbox: `python3 -I -B docs/evidence/T-07b/stop3/readout.py --rev <this commit> --run
~/t07b-scratch/stop3/runs/t07bn-<UTC> --run ~/t07b-scratch/stop3/runs/t07bt-<UTC>` (it refuses unless its own blob
at that commit is the file run). `# timeout: 3600` (each boot's QEMU keeps the matrix's own 1200 s). Expected times,
UNVERIFIED for these rows: T-07's three boots took 2 min 7 s, 10 min 11 s and 7 min 57 s from `start_utc` to `end_utc`
(`docs/evidence/T-07/readout/readcheck.txt` lines 25, 46 and 65).

## 2. The files (NEXT 79 step 3, NEXT 80 step 1)
Each script is its T-07 or E3 model with stop 3b's inputs; each one's whole `diff -U0` against its model is in
`stop3/diff-*.txt`, the command on its first line.
- **Scenarios** `stop3/scn/f8-120.scn`, `f8-150.scn`, `f8-180.scn`: `target/tests/fixtures/f0.scn`'s keys (C1, no
  person) with `name=t07b-f8-<N>`, then `contract_version=5` and `f8_at_tick=<N>` (E3's ticks 120, 150, 180, R328
  item 1). `f8v4-150.scn`: the same with `f8_at_tick=150` and no `contract_version` (a refusal row, R346 Q-D7). Each
  has a two-line comment header saying it is an evidence file, never a fixture; every line is under 117 columns (the
  scenario reader's line limit is 120).
- **Row lists** `stop3/rows/t07bn.txt`: `f8a f8-120.scn 0 none`, `f8b f8-150.scn 0 none`, `f8c f8-180.scn 0 none`,
  `f8x2 f8-150.scn 0 F2:150`, `f8v4 f8v4-150.scn 0 none`; `t07bt.txt`: `f8t f8-150.scn 1 none` (traced).
- **The driver** `stop3/f8_rows.c` (645 lines; T-07's `scratch/t07_rows.c` in form, `diff-t07_rows-to-f8_rows.txt`):
  its header comment states every line it prints. Once per boot, before the rows: one `F8POLICY` line from
  `lab_spawn.h`'s own `lab_policy_decide()` and `lab_policy_print()` (R346 Q-D5), then `ham_setup start` (its
  `HAMSTART` and `POLICY` lines) and a `SETUP verb=start rc=` line (R346 Q-D1). Per row: a tracelogger as T-07 starts
  it when traced (SCHED_RR 34, R329 Q-L4 (b)); the lab's runner (`--fault F2 --at-tick N` on a refusal row only;
  on an F8 row the runner attaches HAM and arms F8 itself, M2); the launcher records that appeared, renamed per row;
  a restarted controller still alive after the runner gets SIGKILL and a `LEFTOVER` line (the runner's own end of it is
  its EXIT line's `restarted_gone`; this only keeps the next row's motor free); one `ROW` line. Once after the rows:
  `ham_setup stop` (`HAMSTOP`) and `SETUP verb=stop rc=`. Then, per row, the runner's, simd's, the set-up program's
  and the launcher's sections; HAM's log (`f8_ham_log`, then `HAMLOG bytes=<n>`), HAM's stdio, two `pidin` outputs and
  the dump times. Its row reader refuses a word over its field, never cuts it (R344's F-1 rule).
- **The autorun** `stop3/f8_autorun.sh` (T-07's `scratch/t07_autorun.sh` with: `secpolgenerate: absent|present` and
  the row list in the env section; od dumps of `bin/*`, `ham/*`, `ham.conf` and `f8/*`; `lab_test --matrix` only when
  `f8/run-matrix` is `yes` (t07bn), before HAM starts; then `f8_rows f8/rows.txt`; the kernel traces' dumps).
- **`build-t07b.sh`** (590 lines; `diff-build-t07-to-build-t07b.txt`, 42 hunks): T-07's `build-t07.sh` with stop 3b's
  names and inputs, the trial function `trial_of` byte for byte (S-02's `build-q4b.sh` lines 269-445; the try checks
  its bytes, `f9ac73a2…`), and a new step 2b on the clone's manifest: **A2**, its `ham_sha256`, `hamctrl_sha256` and
  `libham_sha256` lines, its `stage/ham/` hash lines and the staged files themselves each equal to lines 51, 53 and 47
  of `ham-install-20261201.txt` (record lines `a2_manifest <name> ... stage=equal`, then `a2_manifest=PASS`); and the
  **configuration**, the manifest's and the staged `stage/ham.conf` equal to `target/image/ham.conf`'s blob at the
  commit (`conf_manifest_sha256=`, `conf_committed_sha256=... conf_staged_sha256=... conf_equal=yes`). Each image
  records `<image>_conf_sha256=`, its staged programs (`file <image>_staged_bin_<name>`) and the copy of the clone's
  manifest (`records/clone-ref-deploy-manifest.txt`, `file clone_ref_manifest`) that the readout reads. The two
  images may differ only in `f8/image`, `f8/rows.txt` and `f8/run-matrix`.
- **`t07b-run.sh`** (`diff-t07-run-to-t07b-run.txt`, 13 hunks): T-07's `t07-run.sh` with stop 3b's names and three more
  checks of the build record: exactly one `a2_manifest=` line and it is `a2_manifest=PASS`; exactly two `conf_` lines,
  showing the manifest's, the committed and the staged configuration equal; and exactly one `<image>_conf_sha256=`
  line with that hash. Only t07bt's kernel trace is cut and decoded (twice, both passes required equal).
- **`block-t07b.sh`** (`diff-block-t07-to-block-t07b.txt`): T-07's form, two boots (`t07b-run.sh t07bn`, then
  `t07bt`; both run even if the first failed), `# timeout: 3600`, `# uses: docs/evidence/T-07b/t07b-run.sh 434459c1…`.
- **The readout** `stop3/readout.py` (`diff-e3-readout-to-stop3-readout.txt`: E3's readout with stop 3b's lines; its
  docstring states every pattern and rule). Per F8 row (the rows whose fault is `none` and whose committed scenario
  declares `contract_version=5` and `f8_at_tick=N`: f8a, f8b, f8c, f8t): `F8ROW <L> boot= N= killed_pid= complete=
  ham_ran= ham_motor_open=`, then `(h)` (R342: open lines, pids, types), (a)-(d) with the values behind them, a data
  line and a `why` line for each missing fact. The configuration lines (`conf ... equal=`, `conf=`), each boot's data
  line (HAM's pid, HAMSTART, HAMSTOP, SETUP, lab_test's rc, HAM's log lines and whether its byte count matches) and the
  refusal rows' data lines (`runner_rc`, want 2). `A5=` last. Section 5 lists its readings for the lead.
- **The stand-in** `stop3/sdp_stand_in.py` (`diff-fix1a-stand-in-to-stop3-stand-in.txt`): fix 1a's stand-in for make,
  qcc, ntox86_64-gcc, dumpifs and mkqnximage, with M3's matrix image (seven programs, `stage/ham/` copied from the SDP's
  own files, `stage/ham.conf`, the manifest's `ham_*` and HAM hash lines). Used by the try only.
- **Tries' scripts:** `try-t07b.sh`, `stop3/readout_tries.py`, `stop3/scn_check.py`, `stop3/rows_try.py` (section 3),
  and `suite-stop3b.sh` (`suite-m3.sh` with this stop's names, `diff-suite-m3-to-suite-stop3b.txt`; section 7).

## 3. Tries (NEXT 80 step 1), each command's record in `docs/evidence/T-07b/stop3/`
- **The block's scripts:** `bash --norc docs/evidence/T-07b/try-t07b.sh > docs/evidence/T-07b/stop3/try-t07b.txt 2>&1`
  (exit 0, `try-t07b: 88 of 88 tries gave the line they should`; the record it made is `stop3/try-build-t07b.txt`).
  Part 1, NEXT 69's form: `build-t07b.sh HEAD` ran whole and unchanged in a clone (HEAD plus this stop's 9 build
  inputs, committed in the clone only) under `env -i` with stand-ins for the SDP's programs and copies of the SDP's own
  ham, hamctrl and libham.so.2 (A2 on the real bytes and the owner's record): rc 0, `build_t07b=OK` last,
  `trial=SAME`, the trial block's bytes, `a2_manifest=PASS` with three `stage=equal` lines, the configuration lines
  (`conf_equal=yes`), each image's staged rows, autorun, configuration, scenarios, image name, `ktrace-rows` = `none`
  and data-file lines as committed, `run-matrix` `yes` and `no`, no real path in the record. Part 2, the run script's
  record checks tried against the build script's own record lines (NEXT 69's form): `t07b-run.sh` lines 23-41, 46 and
  52-81 for t07bn and t07bt (checks passed); lines 52-68 on 20 planted copies (one unchanged: passed; 19 each refused
  with its own line: `build_t07b=OK` not last or missing, ktrace rows or controller other or twice, `trial=` other or
  twice, `a2_manifest=PASS` missing, twice or beside a FAIL, the configuration lines changed, missing or one more, the
  image's configuration line other or twice) and on block B's trial record (refused). Part 3: step 2b cut from
  `build-t07b.sh` (lines 56-142, 262-284) passes the try's own clone and stops, each with its own line, on 14 planted
  inputs (the manifest's hashes, lines or staged files changed or missing; the owner's record shifted or its line 51,
  53 or 47 changed; the configuration other, missing or twice). Part 4: `build-t07b.sh` with no argument (usage) and
  with HEAD here (refused: the repository has changes); `t07b-run.sh` with a wrong image (usage), without QNX_HOST
  (refused) and with an empty HOME (refused: no build record); the block under `env -i` (both boots refused before
  anything starts, its summary line, exit 1); `~/t07b-scratch/stop3` absent before and after; the `uses` hash equal to
  `t07b-run.sh`'s; `# timeout: 3600`; `tools/loop/run-block.sh --check-only` refused only for the block not being in
  `_lead/APPROVED.txt` (8 run forms checked, 1 deferred: line 193 runs `"$TP"`, the traceprinter, checked at run time,
  as T-07's block had it). Part 5, data: the record's line keys against block B's trial record.
- **The readout:** `python3 -I -B docs/evidence/T-07b/stop3/readout_tries.py` (`readout-tries.txt`, the command first,
  exit 0, `182 of 182 tries gave what they should; not met: none`). Part 1: the readout's patterns on every CLIENT,
  CYCLE, TRACE, ACCEPT and WRITER line of E3's committed excerpt (27, 1203, 1203, 1164, 9 lines; none unmatched), and
  its row functions on E3's three real rows, wanted as E3's committed readout record printed them: killed and new pids,
  R340's log lines, (b)-(d) with uid 1000, gid 1000, `default__ctl` and 3 CLIENT lines, writer ticks 129, 154, 184,
  c = 131, 156, 186, `R_regain` 178, 228, 272, the largest lateness, no HAM motor line (R344's values). Part 2: every
  host-made line of the checked kinds (4995) has a form seen in real output (E3's excerpt 4908, the runner's F8 section
  from M2's report harness 12, `sim_host replay-new` on `f8-150.scn` 4) or printed by a format string found in the C
  source (`ham_setup.c`, `ham_launch.c`, `lab_spawn.h`, `f8_rows.c`: 71). Part 3: 92 seeds on two host-made boots in
  stop 3b's form (the base: `A5=PASS rows=f8a,f8b,f8c,f8t`; each of (a)-(d) failing in several ways; incomplete rows;
  ham_ran; R342's motor opens by HAM's types, read, write and stat, and the ones that do not count; the configuration
  in each of its four places; the inputs; the order of the rules), plus three data tries on the base (`ham_motor_open=0`
  in every row; f8b's c − N 5, `R_regain` 223 and margin 68; the refusal rows' `runner_rc=2`). Part 4: 66 code mutants
  of `readout.py`, each caught by its named seed. Part 5: the readout's own mode (`--rev`, `--run`) in a scratch clone
  with this stop's readout inputs committed in the clone only, on run folders in `t07b-run.sh`'s form (run.txt's keys,
  `ktrace/decode.txt`): the base PASS with `script_at_rev=same`, its 8 inputs read at `--rev` and t07bt's decode line;
  run.txt's `done_lines`, `serial_sha256` or `build_record_sha256` not the files' (`inputs`); a changed copy of the
  readout, two runs of one image, two scratch folders (each refused); 4 mutants of those checks, each committed in the
  clone so that it is its own blob at `--rev`, each caught.
- **Scenarios and the runner's argv:** `python3 -I -B docs/evidence/T-07b/stop3/scn_check.py` (`scn-check.txt`, exit 0,
  `scn_check=PASS (18 compared, 0 differ; seeds seen)`): simd's scenario reader (`sim_host scenario`) and the runner's
  F8 reader (`run_faults_host f8`) on the four committed scenarios; the runner's `rf_f8_alone` check on the argv the
  driver gives each row (f8a, f8b, f8c, f8t `OK`; f8x2 `REFUSED D7.2: ...`); each scenario's keys against `f0.scn`'s;
  two seeds (planted copies) seen.
- **The driver's row reader:** `python3 -I -B docs/evidence/T-07b/stop3/rows_try.py` (`rows-try.txt`, exit 0,
  `rows_try=PASS (34 cases, 0 differ)`): `f8_rows.c` lines 70-90 and 108-229 cut and compiled with the host's gcc; the
  two committed row lists read as the files say; 32 seeds: each limit accepted at its edge and refused one past it,
  never cut (label 24/25, scenario 59/60 characters, `F2:` 999999/1000000, 8/9 rows, a comment line of 199/200 bytes),
  and every form fault refused (spaces, tab, CRLF, NUL, no last newline, a repeated label, word counts, an empty file).
- **The HAM configuration's reader** on the committed `target/image/ham.conf`: `tests/host/test_ham_conf.py` (M2), in
  the suite (section 7).
- **Compile, under `env -i` (R329):** `bash --norc docs/evidence/T-07/compile-try.sh
  docs/evidence/T-07b/stop3/f8_rows.c` (`compile-try.txt`, the command first; exit 0, `overall=OK`; ntox86_64-gcc
  12.2.0, the lab's warning flags, `-c`); a seed, a copy under `build/t07b/ctry-seed/` with one unused static function
  appended: exit 1, `overall=FAIL` (`-Werror=unused-function`).
- **Committed-file text:** every file of this commit was searched with A5 item 4's own patterns (`host/a5-check.sh` line
  148: absolute paths, the home folder, the login name as a word, the git e-mail): none found after F-S3b-4's fix.

## 4. Findings
- **F-S3b-1 (design (g) differs from M2's runner on f8v4).** Design (g) expected `f8v4` (F8's key in a version-4 file)
  to end in simd's refusal with runner rc 4. M2's runner reads the scenario's F8 key itself (`rf_read_f8`) and refuses
  first: `REFUSED f8_at_tick needs contract_version=5 (OR8)`, exit 2, before simd starts, so the row has no simd
  section (`scn-check.txt`: both readers refuse the file; the runner's runs first). The block keeps `f8v4` as data
  (R346 Q-D7); the readout's refusal line wants `runner_rc=2` for both refusal rows and decides nothing on them.
- **F-S3b-2 (this session's faults, fixed before the records).** (1) The readout tries' first draft had 14 of 154 not
  met: 13 were faults of the tries (manifest seeds that left the record's manifest line on the old hash, so the inputs
  gate answered first; a greedy pattern that changed `libham_sha256` instead of `ham_sha256`; a dump seed that changed
  a size with its data; a missing END line that swallowed later dumps; a seed whose mutant crashed; three mutants whose
  seeds could not reach their check), and 1 was the readout's: (a)'s rule checked "exactly one died line" twice, so
  no single mutant could show it; the repeat is gone. (2) The block's comment said "about 4-6 minutes per boot", a
  figure from no record; it now gives T-07's three measured times (section 1), so the block's SHA-256 changed
  (`3f82f922…` to `47b6b0a4…`) and the try was run again on it. (3) The readout's FAIL rule first followed E3's order,
  which is looser than R346's words; it is now R346's (section 5, reading 2). (4) `python3 -m py_compile` wrote a
  `__pycache__` folder under `stop3/`; removed, and every later run used `-B`. (5) The suite script's first generation
  replaced a name inside its own new header; it was made again with the replacements on the body only.

- **F-S3b-3 (the machine's git changed; R347; the suite run twice).** unattended-upgrade replaced `/usr/bin/git` on
  2026-12-03 at 10:15:43 local (15:15:43Z; `/var/log/dpkg.log`: git 1:2.43.0-1ubuntu7.4 to 1:2.43.0-1ubuntu7.5), after
  M3's suite passed (03:23Z-03:35Z). Its SHA-256 became `2aec6b5c…`, while `locks/host-tools.lock` line 11 pinned
  `eb54b535…` (version `git version 2.43.0` both). Run 1 (16:11Z-16:22Z, at `e5e22b8`): host-test 1670 tests, 15
  failures and 1 error: 15 show that git's mismatch (14 by `src_stamp.py`'s refusal, T20 by its own check of the lock
  line), and the error's cause (a KeyError after the same call, its output not recorded) is read from the tests beside
  it, UNVERIFIED (test_git_guard 8, T20 1, test_t01d_units 7); hero-test PASS 56. By reading, not run: the owner's
  `build-t07b.sh` runs the real `make target` in its clone (lines 211-213), whose `src_stamp.py` would have refused the
  same way. The lock's QEMU line still matched, and `execguard.py`, `evidence.py` and `qemu-run.sh` read only that line.
  The builder stopped and changed nothing outside the card. **R347** (the lead's OK, as the lock's header asks): line 11
  became `git path=/usr/bin/git sha256=2aec6b5c… version=git version 2.43.0`, nothing else in the lock changing, made
  and committed by the owner (`dc52d18`). NEXT 81 step 1: `sha256sum /usr/bin/git` equals the new line 11, and of this
  stop's files only this one changed since run 1 (this finding and the lines naming the compactions and run 2;
  `sha256sum -c` of run 1's list). Run 2 at `dc52d18`: PASS (host-test 1670, hero-test 56; `suite-stop3b.txt`). Every
  run's records are kept (section 7); committed records that name the old hash stay as they are (R347).
- **F-S3b-4 (this file spelled a guard's pattern; the suite's run 3).** The scan before the commit, with A5 item 4's own
  patterns (`host/a5-check.sh` line 148), found one line of this file (section 3's last item) that spelled the
  absolute-path pattern while describing the scan; A5 reads tracked files only, so run 2 could not see it. The item now
  describes the patterns in words (CLAUDE.md's T-01f lesson). Because the commit's tree changed after run 2, the suite
  ran a third time at `dc52d18` with this stop's files, this file as it stands here included; run 3's result is in
  `suite-stop3b.txt`, written after it.

## 5. For the lead: the readout's readings (each is code in `readout.py`, shown by a seed and a mutant)
1. **The configuration (R346: "the manifest's configuration hash equal to the committed file's").** `conf=1` needs the
   manifest's `stage/ham.conf` hash, each boot's `ham.conf` dump, each boot's `HAMSTART conf_sha256` and each F8 row's
   HAM line `conf_sha256` all equal to `target/image/ham.conf`'s SHA-256 at `--rev`. Only the first is R346's; the
   others compare what the target read, which only makes the check stricter. `conf=0` gives `A5=FAIL "configuration
   hash"`.
2. **R346's FAIL clause ("a complete F8 row where any of them fails gives `A5=FAIL`").** The FAIL rows are every
   complete F8 row that lacks any of (a)-(d), whatever its `ham_ran`, and they come before `"HAM did not run"`. E3's
   order (R332 Q-L4) put `"HAM did not run"` first and named as FAIL rows only rows with `ham_ran=1`. Seeds
   `no_ham_ran_and_no_restart` and `no_ham_ran_any_and_fail` give FAIL; the mutants that restore E3's order are caught.
   `ham_motor_open=1` in any row gives `A5=FAIL "HAM opened the motor"` (R342: any 1 gives it), ahead of the
   configuration and the FAIL rows.
3. **Missing evidence stays INCONCLUSIVE** (CLAUDE.md), so it never becomes (a)'s FAIL under reading 2: HAM's log
   section must be whole and read (`rc=0`, one `HAMLOG bytes=<n>` line, last) as an input; the driver prints `rc=1`
   and `bytes=-1` when it cannot read the file. Whether n equals the bytes of the lines read is data.
4. **An inputs gate before everything** (`A5=INCONCLUSIVE "inputs"`): run.txt (one DONE line, the serial log's and the
   build record's hashes); the build record (`build_t07b=OK` last, `trial=SAME`, `a2_manifest=PASS`, the manifest
   copy's hash); the manifest's HAM hashes = the owner's record lines 51, 53, 47 (A2); per boot `secpolgenerate:
   absent`, one `F8POLICY` line with `policy_enforced=1` (R346 Q-D5), one HAMSTART line with HAM's and libham's hashes
   from the owner's record, every od dump whole and equal to its committed or recorded file (programs, HAM's three
   files on the target, the scenarios, rows, image name, `run-matrix`). It can only turn a PASS or FAIL into
   INCONCLUSIVE.
5. **`complete`** is R340's (carried, R344) with F8 in F2's place and the lab's lines: the runner's SPAWN, `ARM
   fault=F8 at_tick=N pgid=<n> result=OK`, one HAM line naming the row's entity with `attach_rc=0` and
   `policy_enforced=1`, and EXIT; simd's `SUMMARY ... complete=1` with exactly one `FAULT N F8 signal=SIGKILL
   pgid=<n> sent=1` and no F2 or F3 FAULT line; the launcher's record present when HAM's log shows the restart. The
   runner's exit status and EXIT fields stay data (R340; seed `runner_exit_nonzero` stays PASS).
6. **(a)-(d)** as E3's readout reads them (R340's patterns, R328 item 1), with the lab's names: entity = the committed
   configuration's `entity_prefix` + label, `Restarted: <restart_line>`, the one `HAMLAUNCH` record with `ppid` =
   HAMSTART's pid, `pid` ≠ the killed pid and `result=exec`; new_pid is that pid.
7. **`ham_motor_open`** (R342, R343's definition): a CLIENT line of the motor (any access, a stat's `none` included) or
   a WRITER open line whose type is `default__ham` or `default__ham__run`, read by its words so a line of another form
   counts too; a CLIENT open of the lidar by those types and the restarted controller's own `default__ctl` opens do not
   count (seeds `ham_client_lidar`, `ctl_open_not_counted`).
8. **Data only:** c − N, `R_regain` (R345 Q-S2-1: a tick) and its margin, whether the FAULT line follows `CYCLE N`, the
   largest lateness N..c, the runner's END rc and EXIT fields (`restarted_pid`, `restarted_gone`, `user_gone`,
   `escaped_pid`, `timeout`), the HAM line's fields, the detach call's rc, the launcher's steps and ids, LEFTOVER lines,
   DENIED lines, other CLIENT pids, the traced row's KTRACE line and decode record, the refusal rows, lab_test's rc.

## 6. UNVERIFIED (not run, not checked)
- The QNX build of the two images (the try ran the build script with stand-ins for the SDP's programs: whether the
  real make, qcc and mkqnximage give `build_t07b=OK` is the owner's run); `f8_rows`' link (`-c` only here); the
  enforcing compile of the lab policy with M3's HAM part (no SDP licence in the sandbox).
- Everything on the target: `ham_setup start` and `stop` around the rows, `dlopen` of libham and `ham_detach_name()`,
  one HAM per boot serving its F8 rows (three in t07bn) with distinct entities, the launcher's records, the driver's
  LEFTOVER kill, the tracelogger at priority 34 beside HAM, the refusal rows' exit 2 on the target.
- `t07b-run.sh`'s QEMU part and the traceprinter decode (only its checks here; `run-block.sh --check-only` defers the
  traceprinter's run form to run time).
- The block's times.
- The readout on a real serial log of these images: tried on host-made logs (part 2's forms from real output or the C
  source's format strings) and on E3's three real rows.

## 7. The suite
`timeout 3700 bash --norc docs/evidence/T-07b/suite-stop3b.sh` (R311's check before, `make host-test` and `make
hero-test`, the hash list of this commit's other files checked after, R305's kernel-log check), three times (F-S3b-3,
F-S3b-4). Run 1's records, moved aside before run 2 and copied with the repository's path replaced as data by `<repo>/`:
`suite-stop3b-run1-host.txt`, `-hero.txt`, `-times.txt`. Run 2's records, moved aside before run 3 and copied unchanged
(no path in them): `suite-stop3b-run2-host.txt`, `-hero.txt`, `-times.txt`, and the copy of its list,
`suite-stop3b-run2-files.sha256`. Run 3's records (`suite-stop3b-host.txt`, `-hero.txt`, `-times.txt`), the copy of its
list (`suite-stop3b-files.sha256`) and the summary of all three runs with each record's SHA-256 (`suite-stop3b.txt`) are
written after run 3. None of the suite's records is in the list below.

## 8. Files of this stop (SHA-256), but this file and the suite's records (section 7)
    47b6b0a417f63917593fd16428fc59d05e1246d4cdfc3ad9c6a79b6ce71be067  docs/evidence/T-07b/block-t07b.sh
    8bc9233531cd750ac9a850576fd71f873671ec31cb21c055f5f8a08888f45b06  docs/evidence/T-07b/build-t07b.sh
    ed8185e809a5fc798cb4a1e756f799001b9de9388333ca4f08ab0faa2856c4ef  docs/evidence/T-07b/next-80.txt
    1f0c83f97a6886d7dece006c716d2444a4af0814341fdc883e8da732d340d00e  docs/evidence/T-07b/next-81.txt
    e6c5a3fac09ad134577648167a380f60377fee5d37598fc07d1cb34c4c6d807e  docs/evidence/T-07b/stop3/compile-try.txt
    b65884cf8217fe6b2da50e49b6c909c8c914b5b5bbd3c223baff55ba77bb877e  docs/evidence/T-07b/stop3/diff-block-t07-to-block-t07b.txt
    f7fca0f9628fb959467457cbe11b9c53da3e2c7802c7b3fee2ca1a1fdd649ce2  docs/evidence/T-07b/stop3/diff-build-t07-to-build-t07b.txt
    f74dfd3486dcf6cf9fe0fb42958dd5fd8036abf4487ec8af322d4370626b6683  docs/evidence/T-07b/stop3/diff-e3-readout-to-stop3-readout.txt
    676f84b2fa1d94bcfc6f639dd05dbc06605389b1f8997e60454b09be3ebc2b36  docs/evidence/T-07b/stop3/diff-fix1a-stand-in-to-stop3-stand-in.txt
    f330bdb139ba18a8c20b0b7ae8bec61204d7099132ef3e5c756ba259ee9f3bb7  docs/evidence/T-07b/stop3/diff-suite-m3-to-suite-stop3b.txt
    9b622ec00812041993b137dc5e0e98684feecddba65f38f40cc833f71b763e32  docs/evidence/T-07b/stop3/diff-t07-run-to-t07b-run.txt
    ae3741c89e2c68d7450d4d4cc8ce530815be727dd2500b77beeb6da4a206cf33  docs/evidence/T-07b/stop3/diff-t07_autorun-to-f8_autorun.txt
    b5f3dad958c1a6de265fb1d9180bab4758520c53210e9877a5621c27c6c08f3e  docs/evidence/T-07b/stop3/diff-t07_rows-to-f8_rows.txt
    6dc52d670f9ce972431a5a505f35b22e9bc1f37f3502b5c0b52d40f8a914a739  docs/evidence/T-07b/stop3/diff-try-e3b-to-try-t07b.txt
    d36d0440bc21bc461e49c4dd5d68cd54488768ae59fc17562545cc48328a1480  docs/evidence/T-07b/stop3/f8_autorun.sh
    ece29234f3128e18561002e508546c3213cd89ce93ffe28394cf1f1c762d6cdf  docs/evidence/T-07b/stop3/f8_rows.c
    bc01b67b4f15b176995cc02798111f3f69341fa3950038bf0828cd7cba5cfce3  docs/evidence/T-07b/stop3/readout-tries.txt
    ab8aac53c70e8f6e3e95b0740497dbb1bc89c7d2f7cd9b64007d9e2f32b67fcf  docs/evidence/T-07b/stop3/readout.py
    df31624e2cf00656b61131b29609943f401334943dc9fc11c73534e98777a976  docs/evidence/T-07b/stop3/readout_tries.py
    eb4a8f0ae560bb84de4c6a97ea685ff52dc205d3123a07cf07489c6d47bab0c4  docs/evidence/T-07b/stop3/rows-try.txt
    1a2a4c07c13be6924aedcf3f383061b8a16824725958d0a951b5e6d645114078  docs/evidence/T-07b/stop3/rows/t07bn.txt
    dbe518ca2f18b744cdd7c9bc4fd8dcda89c7581c1fb66d3bac0e38bdbbc07bbd  docs/evidence/T-07b/stop3/rows/t07bt.txt
    4aa623e08bb2a22c0effd708ccb35996763b201d8500524801cafa33b7720681  docs/evidence/T-07b/stop3/rows_try.py
    50ce75fa7fcc195915a9d32af1ab8acffb9a25a19f8bdd07b52a0a044050c6e1  docs/evidence/T-07b/stop3/scn-check.txt
    7895f3eb409e9cafc99bdd2273d274e53a3f492027a27411e0f3a9ccc9b49ca6  docs/evidence/T-07b/stop3/scn/f8-120.scn
    c25c276f734522d9d12f58ce4b2de34db86039986bcfb53d26a6762604c83c75  docs/evidence/T-07b/stop3/scn/f8-150.scn
    b5d63d4a83ba7f1862b40efc49f9e3fd46b5b97ae57a9bb870bb6a057d09fe2d  docs/evidence/T-07b/stop3/scn/f8-180.scn
    c743f9ae63d4a3fbd27c4534f5f656b0826b0ef97f793b2945639b297316068a  docs/evidence/T-07b/stop3/scn/f8v4-150.scn
    40d2187ed450a470b809b8ab03fb85504de344b185a759842f0b9bb5368d827d  docs/evidence/T-07b/stop3/scn_check.py
    9001c0a886a9e9b3322b8e7e994492c7d2c46308dee9726467acbe82ddf17324  docs/evidence/T-07b/stop3/sdp_stand_in.py
    cf6c52d03293e2033c06f64d8c6ecb58e05cf89b6400cf2ebed70ce344caae12  docs/evidence/T-07b/stop3/try-build-t07b.txt
    8ce4642a1ab3e1f843035a9c081c78d4def86c9c4caf037dfca6f47042d777cf  docs/evidence/T-07b/stop3/try-t07b.txt
    ba5463e4eedc501b1d4d3fa7feebbfce75e04414c80670d242d45dcdec283198  docs/evidence/T-07b/suite-stop3b.sh
    434459c1290cf43b262e207487438fa9a8c98cb3a343ee03ae49fb1c3af5ca04  docs/evidence/T-07b/t07b-run.sh
    c1f9e6d335be2f19673523caa6db21bbdfd7f049948e680b928a975ca1da600e  docs/evidence/T-07b/try-t07b.sh
Unchanged inputs the build, the run or the readout reads (not in this commit):
    86573b18b6f95d3c4c6d73c47f6c61b65ea31fddd2434d8b893d4c35ba353dee  docs/evidence/T-07b/ham-install-20261201.txt
    2dd4595d336cf84b19f3bc060dc3725f104d27eb3b5790afb16c1c13e9290e2a  target/image/ham.conf
    5ca5b3775400acb8a8b07571ef05cc2ca3ffe958a9aa38917783e2f29ec7da14  target/tests/fixtures/f0.scn
    dbd330440e51946caf887c64d4ac5893caa23887f2ec159ce6daac70f22d80fd  locks/ktrace-matrix
    3622503adeb25a3b41e10eda42ef33a030655635cc6e49c6a1d6321b0ed9a1df  docs/evidence/T-07/build-t07.sh
    107c648317529981054c1ade0252ff129ae896d528c0fa903c8ba0db7a5aa22a  docs/evidence/T-07/t07-run.sh
    32d4f18e016b30fe0f78bff179bd812d215269de0bb094022987f6e6be1a33ae  docs/evidence/T-07/block-t07.sh
    53ec3a7991d4c0355693262acf31c04ea42d5e76a4e4f33ce952819ef5174867  docs/evidence/T-07/scratch/t07_rows.c
    e6bb240e7da91bb488e9d2304f484a517abf8b9e9333b982f7f890157dcf537f  docs/evidence/T-07/scratch/t07_autorun.sh
    4720a0dcaeaddd05b57abb22a7dec6dc04347972244b26a903f570ac04cf65b1  docs/evidence/T-07/compile-try.sh
    7f3fa9754417d026c5e43596a6726fe6ebd11a3836f7691eb66af12db5e4aa82  docs/evidence/T-07/readout/readcheck.txt
    0d3d700ac85a6c7af33fc18c96925214a6e20c390c5999d7bdac7ad7ee979a16  docs/evidence/T-07b/fix1a/sdp_stand_in.py
    8aec4026675f532bf754583f6f1b8773bc5d09815eedb878eb9d4c2a92d9d085  docs/evidence/T-07b/try-e3b.sh
    12e64aca25dcdbe0c35a640f08d2c4f09661ee1ecb22ea4dedb724749efbae01  docs/evidence/T-07b/suite-m3.sh
    57eda2d1afb859aa56b75f738e37f83ba96b9f42f30d2071b7e326ec29181a51  docs/evidence/T-07b/stop1b-fix/try-build-e3b.txt
    466285897b55ef75b49fe15cd69ed34109ece088f88b9da358097619b8c67b7b  docs/evidence/T-07b/e3/readout.py
    7b747f7881a3a1765aeca6afc4d9fd572f522719ce08654f01d28a69a67259e6  docs/evidence/T-07b/e3/e3-ham.conf
    1e278ed9b459f127dbfa6695671ccfc2c2d59049e6296c4b56a139e778bce5b2  docs/evidence/T-07b/e3/run/excerpt.txt
    55a01b94708cdd3964a3fd0a06070f5268a05c8bf03c6f09db8e1e69250a914a  docs/evidence/T-07b/e3/run/readout.txt
    456f03f76950cde5a666936fc53a4a983684e704674684cf9b9afeeb9ae8d3ab  target/runner/runner.c
    ff1b73f6f19286a91ba872aee2ad9c67c2fa60b43bf9f484568dfeb508e54fcc  target/runner/ham_setup.c
    02cfc098c3c7c2d4cc5586a6eb16d23c97fccfd1cb71df0c3c3fe96f123bf817  target/runner/ham_launch.c
    e794429f1721db648aed048cc49545c81a4bfa9be190f7b0f1dedd963d064821  target/include/lab_spawn.h
    55e1764b11de3becaa155cfbd4166f0473300a099c9424b9c46ec35a8352a112  target/include/ham_conf.h
    fde795b8a86a3fe376a466e9a007b8ef6f47a5ae791e3dd41f6547d57aab9a88  target/include/run_faults.h
    5a7cacf957fee337a7761fc8edb25d3848ba7f48abfc2ab06e664c8f8af1c793  target/include/sim_scenario.h
    6d634490094233df4a64fd5b61b439d520f1966ff720fc71cdfd2f6bd0a159ac  tests/host/sim_host.c
    812fb3933da96cf1d1ab34f8a8a5d33a6812ca8de5e4271ccf2680cf22d6687b  tests/host/run_faults_host.c
    c42dc477b4e0ff09305bc3d1432ecf79858a251ee465a2dddab815c546403b97  tests/host/test_t07b_runner_report.py
    f41baa4b9ec29a2501a4db757944b2b99f4fc045904376db37e9e457c9b8b2d0  tests/host/test_ham_conf.py
