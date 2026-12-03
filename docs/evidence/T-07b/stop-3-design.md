# T-07b stop 3: design note (NEXT 78; R332, the card's scope 3-4, R344's "carried to stop 3" list, R345)

Builder: Opus 5.5 (NEXT 78 names xhigh), the same session as stop 2 (NEXT 77), in a shell that had not loaded the SDP
(`compgen -e` listed no `QNX_` name before this step). HEAD `7c7af68` (the owner's commit of R345). One automatic
compaction happened during step 2 (this note's first draft); after it the builder re-read `next-78.txt`, the card's
rulings R327-R345 and the resume note (R339). No lab code is written in this step (NEXT 78): every change below is a
proposal, naming the file and lines it changes at `7c7af68` and the tests that show it red, then green. Line numbers
were read at `7c7af68` (`awk 'NR>=a && NR<=b'` over each file, or `grep -n`). A reading not checked by a run or a test
is marked UNVERIFIED. Read for this note: the card (scope 3-4, A4-A8, "Don't", R327-R345), the spec section "Amendments
from E3 (T-07b)" (`docs/spec-v1.md` 2511-2692; items 3, 4 and 5 drive this design), the plan's section 4, R333's F1
(`docs/evidence/T-07/triage-T-07-r2.md` line 13), and the files named below. Two read-only searches were delegated (the
image build and manifest; the host tests and source guards that pin today's F2/F3 code). Each fact this note takes from
them was re-read in the file before it was cited.

## 0. The shape of stop 3
Three code milestones. Each is shown red, then green, from clean builds, and each runs the suite before its commit (A7).
Then a block package for the owner, the readout, and the report (A8).
- **M1, the grammar and simd** (section (a)): `f8_at_tick`, the arm's fault 8, F8's delivery and its FAULT line, and
  the replay input.
- **M2, the runner and the set-up program** (sections (b), (c) and (e)): F8's reader and refusals; HAM's set-up per F8
  row; the arm; the end of the restarted controller; R333 F1's setter checks; the configuration file's reader.
- **M3, the image, the launcher, the policy and the docs** (sections (c), (d) and (f)).
- **Stop 3b, the block package** (section (g)): the build script, the block and its driver, the scenarios, and the
  readout with its seeds and mutants. Then: hand-off; the lead lists the block; the owner runs it; the readout; the
  report.

Things stop 3 leaves unchanged:
- every CHECKER_PATHS file (`host/freeze_check.py:49`): `checker/`, `docs/checker-rules.md`, `host/evidence.py` and
  `host/a6_check.py`;
- `host/freeze_check.py` itself, `tests/baseline/` and the thresholds;
- the scenario fixtures (`target/tests/fixtures/`) and every committed run;
- the baseline's guarded files, `tests/host/sim_replay.c` and `target/include/lab_judge.h` (R329);
- `target/include/sim_trace_read.h` (T-12's, R329 Q-L1);
- every committed mutant patch (`docs/evidence/T-0*/mutants/`, other cards' evidence).

F8's scenarios are evidence files under `docs/evidence/T-07b/stop3/scn/`, not fixtures, as T-07's F6 and F7 scenarios
were.

**What ties the design down.** The committed mutant patches are applied at patch's default fuzz, both by
`make lab MUTANT=` (`Makefile:313`) and by `tests/host/test_mutants.py:71`'s dry run. Some source guards replace the
first occurrence of an anchor text. So the lines below stay byte for byte, and new code repeats no anchor's text
(CLAUDE.md, T-07's lessons):
- `simd.c` 673-679 (`fire_fault`'s `}`, `sig = ...`, `r = kill(...)`, `sim_rule_fault(...)`, `fault_armed = 0;`, the
  marks call and `}`): m17's context and changed line (`docs/evidence/T-03a/mutants/m17.patch`).
- `runner.c` 372-378 (`errno = ENOENT;` through `posix_spawnattr_setschedpolicy(&at, SCHED_RR);`): m23's context
  (`docs/evidence/T-03b/mutants/m23.patch`).
- Lines that source guards anchor on:
  - `runner.c` 364, `posix_spawnattr_setpgroup(&at, 0);` (`tests/host/test_runner_source.py:134`);
  - `runner.c` 420-421, the hog's `setpgroup` and `setcred` lines (`tests/host/test_t07_runner_hog.py:111-112`, which
    also asserts each occurs once);
  - simd's fault lines in `tests/host/test_simd_source.py` (`r = kill(-(pid_t)fault_arm.pgid, sig);`,
    `    sim_rule_fault(&S, fault_arm.fault`, the marks call, `    fire_fault();       /* step 10`).

## (a) simd: `f8_at_tick` in the v5 grammar, the arm's fault 8, the FAULT F8 line
**`target/include/sim_scenario.h`**
- The header comment 7-12 says F8's key stays unknown (10-11). It gains a T-07b sentence naming the key and R328 item 3.
- The struct (43-62) gains `uint32_t f8_at_tick;` after `f7_threads` (61). Its value is `SIM_KEY_ABSENT` when the file
  does not declare F8.
- The enum (85-91) gains `SIM_K_F8_AT` after `SIM_K_F7_THREADS` (89); the names (93-97) gain `"f8_at_tick"`. The
  required-key loop at 326 counts only keys before `SIM_K_CONTRACT`, so the new key stays optional (OR7).
- Line 138 initialises `f8_at_tick` to `SIM_KEY_ABSENT`.
- The parse switch (214-313) gains one case: `sim_parse_uint(val, vlen, SIM_TICKS_MAX, &v) && v >= 1`, with the reason
  "(f8_out_of_range, R328 item 3)" printed by 314-316.
- OR8's loop (343) changes its last key to `SIM_K_F8_AT`. A v4 file with the key is then refused with
  `v5_key_in_v4_file`.
- OR6's loop (351, `g < 2`) is unchanged: F8 has one key, so there is nothing to have all or none of.
- After F7's span check (375-379), `f8_at_tick >= ticks_total` is refused as "f8_at_tick=<n> is not before
  ticks_total=<n> (f8_out_of_range, R328 item 3)". The allowed range is therefore 1 .. `ticks_total` − 1.
- `sim_f8_declared()` goes beside 384-392.
- The SCENARIO line (424-434) gets ` f8_at_tick=<n>` after F7's part, only when F8 is declared. The `v5` buffer (399,
  200 bytes) has room: the longest v5 part is 141 characters (19 + 45 + 60 + 17, counted from the format strings with
  every value at its widest; `python3 -I -c` over the four strings), and M1's longest-line test checks it.

**`target/include/sim_ctl.h`.** It gains `SIM_FAULT_F8 = 8` after `SIM_FAULT_F3` (26). The header comment (1-8) gains
one T-07b sentence.

**`target/sim/simd.c`**
- `ctl_write` (617-648): line 640's first clause accepts 8. A new check after 643 refuses (`EINVAL`):
  - fault 8 unless the scenario declares F8 and `at_tick == f8_at_tick`;
  - fault 2 or 3 when the scenario declares F8. This is stricter: D7.2 at the plant. No lab row needs it, because the
    runner refuses such a row first.

  No mutant's context touches `ctl_write`; the simd and runner patches m11, m15-m17 and m20-m24 were listed by their
  hunks.
- **F8's delivery is a new step function, `fire_f8()`, called in `on_tick` right after `fire_fault();` (714).** Its
  order within a tick is then R328 item 3's: after the scenario's faults (step 7), as F2's.
  - It sends SIGKILL to the armed group at `f8_at_tick`, records `sim_rule_fault(&S, SIM_FAULT_F8, ...)`, and then
    makes its mark with `sim_marks_faults`.
  - It is written so that no anchor text above occurs in it.
  - `fire_fault` must skip an F8 arm. Either its early return (671, outside m17's context) gains the F8 test, or the F8
    arm is kept in a variable of its own. M1 picks whichever changes fewer lines; either way 673-679 stay byte for byte.
  - Why not change line 674 (`sig = ... F2 ? SIGKILL : SIGSTOP`): it is m17's context.
- The header comment (34-36) gains F8.

**`target/include/sim_core.h`**
- The FAULT printer: its last `else` (1317-1321) prints F2 or F3 by `fault == SIM_FAULT_F2`, so today an F8 record would
  print as `F3 signal=SIGSTOP`. A branch for `SIM_FAULT_F8` goes before that `else`.
- The accept-log reader (1156-1177) reads `F8 signal=SIGKILL` as input, as F2: the line records what happened live
  (the pgid and whether `kill()` succeeded), so a replay needs it. Its two messages name F8: "only FAULT F2, F3 and F8
  lines are input" (1162), and the form at 1170.
- `sim_replay_parse` (1040) keeps its signature: its caller `tests/host/sim_replay.c` is the baseline's. The check that
  an F8 entry is the scenario's (F8 declared, entry tick = `f8_at_tick`) goes where the replay has the scenario
  (`sim_rule_replay`, 832, or the code that loads its entries); M1 chooses which, so the place is UNVERIFIED. A
  mismatch fails the replay with a named reason.
- The field comments (99-101) name F8.

**Other files**
- `target/include/sim_marks.h` 42-46 is generic: F8's fault mark is 8 with no code change.
- `tests/host/sim_model.py`: `OPTIONAL` (28-31) gains `f8_at_tick`. `scenario_faults` is unchanged, because F8 is
  armed, not made from the scenario.

**The FAULT F8 line** (R328 item 3 and spec item 3 leave its form to this design, Q-D2):
`FAULT <tick> F8 signal=SIGKILL pgid=<n> sent=<0|1>`
- F2's fields under F8's name (plan Q-P4);
- one per F8 row, at `f8_at_tick`;
- `pgid` is the controller's group as the runner armed it; `sent=1` when `kill()` succeeded;
- it is accept-log input, so the determinism claim compares it as it compares F2's line.

`host/evidence.py:446` (`INPUT_FAULT_RE`, `F[23]`, a CHECKER_PATHS file, unchanged) leaves the line out of the accept
log it builds. evidence.py's replay of an F8 run therefore cannot match it; T-12 teaches the checker's readers F8, as it
teaches them the v5 form. This note claims nothing about how those readers judge an F8 run (UNVERIFIED).

**Tests (M1), red then green.**
- `tests/host/test_t07_grammar.py`'s `CASES`, through `sim_host scenario`:
  - `f8_at_tick` = 0, 1, `ticks_total` − 1, `ticks_total`, a non-number, and 11 digits (A4's bounds);
  - the key with no `contract_version` and with `contract_version=4` (A4's "F8 in a v4 file", `v5_key_in_v4_file`);
  - the key twice;
  - `test_version_5`'s line with F8 alone, and `test_the_longest_line_is_not_cut` (165-170) with F8 added.
- **Changed expected outputs, each for a stated reason** (R328 item 3 and R344 make `f8_at_tick` a v5 key):
  - `unknown-f8` (89) becomes an accepted case;
  - `unknown-f8-v4` (90) expects `v5_key_in_v4_file`.
- `tests/host/test_contract_doc.py:207` expects `{"F2": 2, "F3": 3, "F8": 8}` (same reason). Line 208's string stays,
  since `device-contract.md:319` is not edited.
- `tests/host/test_sim_log.py`: `is_input` (76) gains `"F8"`, and the two messages at 233-236 follow 1162 and 1170. A
  new case replays a FAULT F8 input line to the same line, and refuses `F8 signal=SIGSTOP`, an F8 entry where the
  scenario declares no F8, and an F8 entry at another tick.
- `tests/host/test_t07_f6.py`'s `TestAcceptLogRefusesNewFaults` (205) still refuses F6 and F7 lines, unchanged.
- `tests/host/test_simd_source.py`:
  - `on_tick`'s pinned call list (274-277) gains `fire_f8` after `fire_fault`. This changes an expected value; the
    reason is R328 item 3's order.
  - `HANDLERS` (56-60) gains `fire_f8`; this is stricter: no I/O there.
  - The deferral and marks checks (313-316, 345) also apply to `fire_f8`. Each new check is shown failing on a mutant
    anchored on text that occurs once.
- Red: each new case fails at `7c7af68` (the key is unknown, the line unreadable). `ctl_write` and `on_tick` are QNX
  code (no host build), so their guards are source guards.

## (b) The runner: F8's reader, D7.2's refusals, the arm, the set-up per row, the end of a restarted controller
**F8's reader.** `target/include/run_faults.h` gains `rf_read_f8()`, after `rf_read_f7` (81).
- It reads `contract_version` and `f8_at_tick` as `rf_read_f7` reads F7's keys.
- It refuses:
  - the key on two lines: "D7.2: F8 declared twice (f8_at_tick on two lines)";
  - a value `rf_number` (63-80) cannot read, which includes any value over 9 digits: "cannot read f8_at_tick";
  - the key without `contract_version=5`: "f8_at_tick needs contract_version=5 (OR8)". This is stricter than F7's
    reader; simd refuses such a file anyway.
- F-1 (R344's carried list: a lab reader refuses an over-long token and never cuts it): the reader matches whole keys
  (the `=` must follow the key) and refuses a long value.
- The header keeps only standard includes (`tests/host/test_run_faults.py:126-129`).

**D7.2's refusal.** A new `rf_f8_alone(argc, argv, declared)` returns "D7.2: F8 cannot share a row with F2 or F3 (all
three act on the controller)" when the scenario declares F8 and argv has `--fault F2` or `--fault F3`.
- The runner calls it right after `rf_read_f7` (700-703), before anything starts, and exits 2 through `usage()`. This is
  R328 item 3 and A4's "runner exit 2".
- F8 with F4 is allowed; R328 item 3 makes F8 exclusive with F2 and F3 only. No block row runs F8 with F4.
- `TestRunnerSource.test_order`'s anchors (112-124) stay. A new anchor checks that the call comes before
  `start_child(`.

**The configuration file and its reader.**
- **The file:** one committed `key=value` file, `target/image/ham.conf`, staged as `/data/crashlab/ham.conf`
  (section (c)).
- **Its reader:** `ham_conf_parse()` in a new header, `target/include/ham_conf.h` (standard includes only), used by the
  runner, the set-up program and the launcher. The path is one constant there, `LAB_HAM_CONF`.
- **Its keys** are E3's (spec item 4) plus one, each read exactly once:
  - `ham_log=/data/crashlab/out/ham.log`;
  - `ham_verbosity=<0..9>` (E3: 4);
  - `ham_launcher=/data/crashlab/bin/ham_launch`;
  - `entity_prefix=f8` (1-8 letters or digits). The entity is `<prefix><label>`, at most 32 characters with the
    runner's 24-character label;
  - `condition=death`, the only value;
  - `restart_line=/data/crashlab/bin/reference`;
  - `rearm=no`, the only value (one restart per entity);
  - `launch_records=/data/crashlab/out` (new): the folder where the launcher writes its records.
- **It refuses:** an unknown, repeated or missing key; a line over 120 bytes; a `\r` or NUL; any byte that is not
  printable ASCII; a relative path; and a value longer than its field. Values are refused, never cut (F-1).
- `tests/host/test_runner_source.py`'s `ALLOWED` (30) gains `ham_conf.h` and `lab_spawn.h` (section (e)). A new header
  needs a stated reason; T-07 added `run_faults.h` the same way (the comment at 28-29).
- **Before anything starts** on an F8 row, the runner hashes the file (`hash_file`, 229) and parses it. It exits 2 when
  the file cannot be read or parsed, when `restart_line` is not the row's `--controller`, or when the row gives the
  controller arguments (`--`). The launcher execs the restart line alone, so a controller started any other way cannot
  be restarted as it was.
- E3's `docs/evidence/T-07b/e3/e3-ham.conf` stays E3's record. The lab's file is new (R345 on Q-S2-3).

**HAM per boot, the set-up per row (spec item 4, Q-D1).** HAM is started once per boot, before the boot's first F8 row,
by the set-up program (section (c)). For an F8 row the runner does the following, in order:
1. **Before anything starts:** if `/proc/ham/.info` does not exist (HAM is not running), it exits 8 (new: "HAM's
   set-up failed"; no SPAWN line, so the row is INCONCLUSIVE).
2. **After the controller's spawn, before the arm:**
   - It lists `<launch_records>/ham_launch.*.txt`.
   - It spawns `/data/crashlab/bin/ham_setup attach <label> <ctl_pid>` (root, in `default`, as E3's driver made the
     calls; section (e)'s checks) and waits up to 5 s.
   - The set-up program makes E3's calls in E3's order (`e3_rows.c` 548-578; R340's five HAMCALL successes):
     `ham_attach(<entity>, 0, ctl_pid, NULL, 0)`, `ham_connect(0)`, `ham_condition(eh, CONDDEATH, "death", 0)`,
     `ham_action_restart(ch, "restart", <restart_line>, 0)`, `ham_disconnect(0)`, and frees the handles. It prints one
     `HAMCALL <call> rc=<n> errno=<n>` line per call to `<out>/ham_setup.<label>.txt`.
   - If it does not exit 0: no arm, and the cleanup runs (rc 8).
3. **The arm (922-936):** `a.fault = SIM_FAULT_F8` (928), `a.at_tick = f8_at_tick`, `a.pgid = ctl_pid`. simd accepts an
   arm only before its tick (simd.c 641), so an F8 that is delivered was watched by HAM before tick N by construction.
   The ARM line (1089) prints `fault=F8`.
4. **After simd ends, before the cleanup's signals (beside 1009-1018):**
   - It spawns `ham_setup detach <label>`, which calls `ham_detach_name(0, <entity>, 0)`, so HAM restarts nothing after
     the run. This also frees the entity name, which must be unique within HAM (`ham_attach`'s documentation).
   - It lists the launcher records again. The new record (at most one, `rearm=no`) names the restarted pid; its
     `HAMLAUNCH` line is read by whole keys (F-1). More than one new record is a fact, printed as `restarted_pid=many`.
   - It sends `kill(<restarted pid>, SIGKILL)` as root. The restarted controller is in HAM's group and session (spec
     item 5, read-stop S3), which the group kill (1020) misses.
5. **After the cleanup (after `reap_user`, 1049):** the gone-check of the restarted pid, as for the escaped child
   (1050-1061): `kill(pid, 0) == -1 && errno == ESRCH` within 40 tries 25 ms apart. On an F8 row `user_gone` also needs
   it (stricter, as line 1060 does for the escaped child).
   - HAM, not the runner, is the restarted controller's parent. That HAM reaps it, so that the check sees `ESRCH`, is
     UNVERIFIED; E3's driver recorded `alive=0` with `kill(pid, 0)` (`e3_rows.c` 430).

**The runner's records (new in v5, F8 rows only; Q-D3).**
- One new line after ARM, its fields in this order: `HAM conf_sha256=<hex> entity=<name> attach_rc=<n>
  detach_rc=<n|none> restarted_pid=<n|none|many> restarted_killed=<0|1|none>` (one line in the record).
- EXIT (1106-) gains `restarted_pid=<n|none|many> restarted_gone=<0|1|none>` at its end, on F8 rows only. That is spec
  item 5's outline ("EXIT gains a check that the new pid is gone, as the runner's check of an escaped child").
- Rows without F8 keep their runner section's documented form, so the docs need only additions (lab_test's reader,
  `lab_test.c` 311-334, reads EXIT by keys).
- RUN's `fault=` stays argv's (`none` on an F8 row), as for F7 (Q-D4).
- The runner prints no FAULT line: `SIMD_KINDS` (`tests/host/test_runner_source.py:31`) forbids it.

**Tests (M2), red then green.**
- `tests/host/test_run_faults.py` through `tests/host/run_faults_host.c` (new `f8 FILE` and `f8argv FILE ARG...`
  modes): `rf_read_f8`'s cases (declared, absent, twice, unreadable, 10 digits, v4) and the F8-with-F2/F3 refusal. Each
  is red at `7c7af68`: the harness fails to build, and that failure is the red record.
- A new `tests/host/test_ham_conf.py` through a host harness of `ham_conf.h`: the committed `target/image/ham.conf` is
  accepted; then each key missing, repeated or unknown; a value over its field (refused, the message naming the key,
  never cut); a relative path; `rearm=yes`; a `\r`; a NUL.
- Source guards in `tests/host/test_runner_source.py`, each failing on a mutant:
  - the set-up comes before the arm;
  - the detach comes before the kill;
  - the kill comes before `reap_user`;
  - the gone-check comes after it;
  - rc 8 on a failed set-up.

## (c) HAM in the lab image: who starts and stops it; the set-up program; the launcher as a lab program
**Who starts and stops HAM (spec item 4: "HAM is started once per boot, before the rows").** Recommended (Q-D1):
- The program that runs a boot's rows runs `ham_setup start` (as root, in `default`) once, before the boot's first F8
  row, and `ham_setup stop` once after its last.
- A boot with no F8 row starts no HAM. The baseline's rows, the C and M rows and every non-F8 row then run as today,
  with no HAM threads beside them (read-stop S6 saw two at priority 253, above simd's 40).
- In this card no committed row list holds an F8 row: `lab_test`'s `ROWS` and `MATRIX_ROWS` (1376-1404) are unchanged,
  as T-07 left them for F6 and F7. So `target/image/autorun.sh` is unchanged, and in stop 3's block the block's driver
  runs `start` and `stop`.
- The alternative: `autorun.sh`'s lab and matrix branches run `start` before `lab_test` (after line 125 and 167) and
  `stop` after it (before 194's `DONE`) in every lab and matrix boot. HAM would then run beside every row.

**The set-up program, `target/runner/ham_setup.c` (a lab program).** It is written new for the lab from
`docs/evidence/T-07b/e3/e3_rows.c`'s steps, which are our own scratch code. It loads `libham.so.2` by its full path with
`dlopen`, because the Makefile's compile line (345-353) links no library per program. It takes `<ha/ham.h>` for the
types and `CONDDEATH`; that E3's driver compiled with that header is the only evidence it is in the SDP. Its four verbs:
- **`start`:**
  - It reads and hashes `LAB_HAM_CONF`, and refuses when HAM already runs (`/proc/ham` exists).
  - It spawns `/data/crashlab/ham/ham -V <ham_verbosity> -f <ham_log> -s <ham_launcher>` as root, with the type tag
    `ham` (`derive_type default ham default__ham`, P1), stdin `/dev/null`, and its output in `<out>/ham.stdio.txt`.
    Section (e)'s checks apply to that spawn.
  - It waits up to 5 s for HAM's starter to exit (HAM daemonizes: `e3_rows.c` 18-21), then up to 5 s for
    `/proc/ham/.info`, and reads HAM's pid from its `Ham Pid` line (as E3's driver did; `e3/readout.py` 41).
  - It prints `HAMSTART conf_sha256=<hex> ham_sha256=<hex> libham_sha256=<hex> pid=<n> ms=<n> result=<OK|step>`. The two
    binary hashes are of the image's copies, which the readout compares with the manifest.
- **`attach <label> <pid>` and `detach <label>`:** section (b).
- **`stop`:** it runs `/data/crashlab/ham/hamctrl -stop` (E3's stop, `e3_rows.c` 638-641), with
  `LD_LIBRARY_PATH=/data/crashlab/ham` for that child only. It then waits up to 5 s for HAM's pid to be gone and prints
  `HAMSTOP rc=<n> ham_gone=<0|1>`.
- It never restarts anything, never signals the controller, and never opens a plant device.

**What the image stages** (the `Makefile`'s image recipe, 382-563; lab and matrix profiles only):
- **HAM's three SDP files** in a new folder `stage/ham/` (`ham`, `hamctrl`, `libham.so.2`), on the disk as
  `/data/crashlab/ham/` by `data_files.custom` lines (487-510).
  - They are not in `stage/bin`: `build_tools.py programs` (429) and `manifest-check` (556) keep that folder to the
    build's own programs.
  - Before staging, each is checked by `host/build_tools.py sdp-target` (40-47), extended from `traceprinter` to these
    three: its SHA-512 must be listed by exactly one SDP package descriptor.
  - The manifest's sha256 block (548-551) gains `stage/ham/*`. The readout compares those hashes with the install
    record's lines 51 (`ham`), 53 (`hamctrl`) and 47 (`libham.so.2`): A2, as E3's `readcheck.py` did.
- **The configuration file:** `target/image/ham.conf` becomes `stage/ham.conf`, `/data/crashlab/ham.conf`.
  - One more `staged=` pair (525-531) gives a `stage_blob <sha1> target/image/ham.conf stage/ham.conf ok` line, and
    `stage/ham.conf` joins the sha256 block.
  - The deploy manifest is the run's manifest: `host/qemu-run.sh` copies it into every run folder (340) and records its
    hash (524). So A5's "the manifest of each run records the configuration file's hash" is that sha256 line.
  - The readout checks it equals the committed file's SHA-256 and the `conf_sha256` of HAMSTART and of each HAM line.
- **The programs:** `ham_setup.c` and `ham_launch.c` live in `target/runner/`, so the group loop builds them. The lab
  profile stages them through 426's copy. The matrix profile's explicit list (419, 424) gains both. The tests that pin
  that list change with it, for that reason:
  - `tests/host/test_t04b_matrix_source.py` 106-110;
  - `tests/host/test_matrix_target.py` 341-357;
  - `tests/host/test_t01g_build_chain.py` 158 and 255.
- **The scratch trees** (T-07's M3 lesson): every build-chain scratch tree that builds the runner group gains the new
  sources (`tests/host/scratch_repo.py` 38-57, `tests/host/test_t01e_build_chain.py` 294-297). The fake SDP tree
  (`scratch_repo.py` 146-165) gains the three HAM files and their descriptor.

**The launcher, `target/runner/ham_launch.c` (a lab program; R332 Q-L1 (a), R334's order, spec item 4).** It is written
new for the lab from `docs/evidence/T-07b/e3/e3_launch.c`'s steps. In order:
1. It reads `LAB_HAM_CONF` with `ham_conf.h` (the whole file; it refuses one that does not parse), and refuses unless
   its argument list is exactly `restart_line`.
2. It opens its record `<launch_records>/ham_launch.<pid>.txt` with `O_CLOEXEC` (T-04b F-3).
3. It opens the policy handle (T-01 M5) and records its starting type.
4. It sets the gid, then the uid, of `ctl_user`.
5. It calls `secpol_transition_type(NULL, "ctl", 0)`, by `derive_type default__ham__run ctl default__ctl` (P1).
6. It reads back its type, uid, euid, gid and egid, and refuses unless they are `default__ctl` and `ctl_user`'s (uid
   not 0).
7. It writes one line, its keys in this order: `HAMLAUNCH pid= ppid= mono_ns= type0= setgid= setuid= transition=
   type= uid= euid= gid= egid= pgid= sid= result=<exec|refused:<step>>` (one line in the record).
8. It `execv`s the restart line in the same pid.

Any refused step exits 2 and runs nothing. HAM alone decides when and whether to restart (R332). The README names the
launcher as part of HAM's set-up, never as a QNX part (spec item 6).

**Tests (M3).**
- **The launcher and the set-up program** are QNX code, so they get source guards, each failing on a mutant: the
  launcher's order (setgid, setuid, transition, read-back, exec), its refusals and `O_CLOEXEC`; and the set-up
  program's call order and its spawn checks. Both use the host-tested reader in `ham_conf.h`.
- **The image recipe:** `tests/host/test_sim_image.py`'s form (102-151) for `stage/ham.conf` (staged, blob-checked,
  hashed) and for `stage/ham/` (three files from the fake SDP tree, refused when the descriptor lacks one). Red at
  `7c7af68`.

## (d) The lab policy's new part
It is appended after `target/secpol/lab-policy.txt`'s last line (501), so every line other files cite keeps its number:
- **A header** that is true for what follows (R343 reading 4): "T-07b stop 3: HAM's types (R340's P1, R341) and R342's
  two statements. The only rules here that name a plant device are R342's two: HAM's switching chain must hold the
  motor right it hands on (QNX's policy compiler refuses a type switch that gains a right). HAM never opens the motor
  itself; every F8 row's readout prints `ham_motor_open` (R342, R343)."
- **R340's P1:** `docs/evidence/T-07b/e3/e3-type-b.txt` lines 8-45, equal byte for byte to
  `docs/evidence/T-07b/read-stop.md` lines 159-196 (R341), each statement with its source comment.
- **R342's two statements:** `e3-type-b.txt` lines 46-47, with their comments.

Nothing else:
- nothing for `default__ctl`;
- no rule on `default`;
- no `sim_ctl`;
- no type for the set-up program, which runs in `default` as E3's driver did (R340: "no rule on `default`").

**Tests (M3).** A committed script copies the lines from the two committed files. A diff check allows only the header
(SP-01's lesson for a ruling applied word for word), shown red on a planted copy with one byte changed. A host test
asserts that the file's first 501 lines are `7c7af68`'s blob and that its tail equals the script's output. The enforcing
compile of the lab's own file with the part is the owner's build (UNVERIFIED in the sandbox: no SDP licence check,
R341).

## (e) R333 F1: every spawn checks its setters, and a restricted spawn refuses a missing or failed type setter
R333 (`triage-T-07-r2.md` 13): "every restricted spawn (controller, hog, HAM's set-up) checks each setter's return and
refuses the row (exit 2, before it runs) when the image enforces a policy and the type setter is missing or fails".

**Today** (`runner.c`):
- `start_child` (340-391) and `start_hog` (399-438) ignore every setter's result.
- The type setter is called only when `p_settypeid` is not NULL (381-386, 426-428).
- `secpol.h` (316-318, 372-375): `secpol_posix_spawnattr_settypeid()` "does nothing" and returns 0 when no policy is in
  force. So its return alone cannot show that the type took.

**Proposed**, in a new QNX header `target/include/lab_spawn.h` used by the runner (controller, hog, and the set-up
program's spawns) and by `ham_setup` (HAM's spawn):
- **A setter on a free line** has its return checked where it is called: the file actions (359-361, 417-419), the hog's
  `setsigmask` and `setschedpolicy` (422-423), `setschedparam` (379, 424), `setxflags` (380, 425) and the type setter
  (385, 427).
- **The setters on pinned lines** stay byte for byte: m23's 376 and 378, and the anchors at 364 and 420-421.
- **After all setters, each attribute is read back** and compared with what was set: `posix_spawnattr_getxflags`,
  `getpgroup`, `getcred`, `getsigmask`, `getschedpolicy`, `getschedparam` and `gettypeid` (`getcred` and `gettypeid`
  are in the SDP's `spawn.h` 137-139). A getter that fails, or a value that differs, refuses the spawn, naming the
  attribute on stderr. This checks every setter, pinned or not, by its effect, which is stricter than its return.
- **When the image enforces a policy:** a NULL `p_settypeid`, a non-zero return, or a read-back without
  `POSIX_SPAWN_SETTYPEID` and a non-zero type id refuses the spawn. When no policy is enforced, the type is recorded
  only.
- **"The image enforces a policy"** is decided once, before anything starts: libsecpol loads,
  `/dev/secpolgenerate/policy` does not exist (the lab's own test: `target/features/fc_secpol.c:184`,
  `target/image/autorun.sh` 114), and `secpol_open(NULL, SECPOL_USE_AS_DEFAULT)` returns a handle or fails with `EBUSY`
  (`secpol.h` 72-97). That this tells the enforcing lab image from the open-mode one (pass 1) and from an image with no
  policy is UNVERIFIED on the target (Q-D5).
- **Exit status:** a missing setter, found before anything starts, exits 2 (R333). A setter that fails at spawn time
  comes after simd has started. The runner then stops simd through its cleanup and exits 2, with no SPAWN or HOG line,
  so the row is INCONCLUSIVE.

**Tests (M2).** Source guards: no setter call in a spawn function is a bare statement unless it is a pinned line; every
attribute set is read back; the enforced-and-missing branch refuses. Each is shown failing on a mutant that drops one
check. Red at `7c7af68`: the guard fails on today's bare setters.

## (f) The docs (additions only, each marked "new in v5")
**`docs/scenario-format.md`, "Keys new in v5" (190-232)**
- One table row for `f8_at_tick` (1 .. `ticks_total` − 1).
- A sentence that F8 joins OR8 (209-210) and the SCENARIO line (213-216).
- A paragraph "F8 (T-07b)": F8 is exclusive with F2 and F3 (the runner's exit 2); its FAULT line comes after the
  scenario's faults in its tick; HAM's settings live in `/data/crashlab/ham.conf`, never in the scenario. Lines
  192-194, which call `f8_at_tick` unknown, are T-07's text and stay; the new paragraph says the key replaces that
  refusal.

**`docs/trace-format.md`**
- In "Faults new in v5 in the T-07 form" (465-485): the FAULT F8 line; F8 in the order within a tick (after the armed
  F2/F3's place); and the fault mark's value 8 (beside 389).
- A sentence in the accept-log section (114-153) that FAULT F8 is input, as F2.
- In "The runner and F7's hog" (486-522): the HAM line, EXIT's two F8 fields, rc 8, and the set-up program's HAMSTART,
  HAMCALL and HAMSTOP lines and the launcher's HAMLAUNCH line.
- Lines 173-176 (RUN, ARM, EXIT) are not edited. `tests/host/test_t03c_docs.py` 172-180 needs exactly one
  `EXIT simd_rc=` line, so the addition is prose.

**`docs/device-contract.md`, "Faults new in v5" (367-398)**
- A paragraph on the arm's fault 8: accepted only for a declared F8 at `f8_at_tick`; F2 and F3 are refused when F8 is
  declared; delivered as F2's.
- The restarted controller's opens are a new pid's (a new CLIENT and WRITER), with the type and ids the launcher sets.
- R342's sentence.
- The Control section (306-337) and its row 319 are unchanged.

**Not in scope 3's list:**
- The README (spec item 6) is not in the card's scope 3 list (Q-D6).
- `docs/build-chain.md` 58-60 still says the matrix image stages "four programs" (five since T-07's hog, seven with
  this card). It is noted here and not changed.

## (g) The owner's block (A5)
In T-07's form (`docs/evidence/T-07/build-t07.sh`, `block-t07.sh`, `t07-run.sh`):
- one build script and one block, two boots;
- QEMU with two virtual CPUs, 1 GiB and no `-icount`, under `timeout 1200` per boot;
- the owner runs one command, `bash <build script> HEAD && tools/loop/run-block.sh <block>`, with Docker Desktop quit;
- the build clones the stop's commit and builds it as `make matrix` builds (make target, make matrix-ctl, make image
  PROFILE=matrix), then makes each scratch image a copy that differs only in `stage/autorun.sh` (a scratch autorun),
  the driver, its row list and the scenarios, as T-07 did.

**Boot 1 (`t07bn`)**
- `lab_test --matrix reference` (M1-M5 in the new form), before HAM starts.
- Then the driver runs `ham_setup start`, the F8 rows `f8a`, `f8b`, `f8c` (`reference`; M1's `f0.scn` with
  `contract_version=5` and `f8_at_tick` = 120, 150, 180), two refusal rows as data, and `ham_setup stop`.
- The refusal rows:
  - `f8x2`: F8 with `--fault F2`, expected runner exit 2;
  - `f8v4`: the F8 key in a v4 file, expected simd's refusal, runner rc 4.

**Boot 2 (`t07bt`)**
- `ham_setup start`, then `f8t` (`f8_at_tick=150`) with its kernel trace (T-07's tracelogger at priority 34, R329
  Q-L4 (b)), then `ham_setup stop`.

**The driver.** `docs/evidence/T-07b/stop3/f8_rows.c` (scratch, "throwaway, not product code") runs the lab's runner per
row. Per row it prints the runner, simd, set-up and launcher sections; per boot, HAM's log and the HAMSTART and HAMSTOP
lines.

**The readout.** `docs/evidence/T-07b/stop3/readout.py`, run as `python3 -I -B` over the run's serial log with CRLF
stripped. Per F8 row it prints:
- FAULT F8 at its tick (the line after `CYCLE <N>`);
- the new pid's CLIENT line: pid not the killed one; uid, gid and type equal to the killed controller's;
- its WRITER open, and the first ACCEPT tick c > N after it;
- c − N, `R_regain` by D2.8 (a)'s formula (a tick, R332 Q-L5 and R345), and `R_regain − c`, all data;
- `ham_motor_open` (R342, by R343's definition; data here, T-12's rule per R345 Q-S2-2);
- the HAM line's and HAMLAUNCH's facts, `restarted_gone`, and `ham_gone`;
- whether the manifest's `stage/ham.conf` hash equals the committed file's and the `conf_sha256` values (A5);
- A2: the three `stage/ham/` hashes against the install record;
- `complete`, by R340's reading (carried, R344) with F8 in F2's place: simd's SUMMARY `complete=1` with exactly one
  `FAULT N F8 ... sent=1`; the runner's SPAWN, `ARM ... result=OK`, HAM with `attach_rc=0`, and EXIT; and the
  launcher's record present when HAM's log shows the restart.

Its last line:
- `A5=PASS` when at least 3 F8 rows are complete with every fact printed and the hashes equal;
- otherwise `A5=FAIL` or `A5=INCONCLUSIVE`, with the reason.

Seed tries and mutants check each fact (R317 item 4), as E3's `readout_tries.py` did.

## (h) UNVERIFIED (not run, not checked)
**The design's own steps**
- Which of two forms M1 uses to skip an F8 arm in `fire_fault`, and where the replay checks the F8 entry against the
  scenario.
- The tests' internals beyond the lines cited (how each builds its cases), which M1 and M2 read in full before their red
  steps.

**HAM and the libraries on the target**
- That `dlopen` of `/data/crashlab/ham/libham.so.2` works on the image. E3 linked `-lham` and ran with
  `LD_LIBRARY_PATH`.
- That `<ha/ham.h>` is in the SDP's include path for the lab's compile line.
- That `ham_detach_name()` works on this HAM. E3 never detached; it stopped HAM with `hamctrl -stop` once per boot.
- That HAM reaps the killed restarted controller before the runner's gone-check.
- That one HAM serves several F8 rows in one boot with distinct entities. E3 did three rows with one HAM, but with a
  fresh entity name each and no detach.

**The policy and the image**
- Section (e)'s enforcement test on each image kind, and the read-back's values on the target (for example, what
  `gettypeid` returns after a derived settypeid).
- The enforcing compile of the lab policy with the new part (the owner's build).
- That `build_tools.py sdp-target`'s descriptor check finds each HAM file in exactly one package descriptor (HAM was
  installed beside libyuv, since removed, R327).

**Other readers and runs**
- How CHECKER_PATHS readers and `sim_trace_read.h` treat F8 runs and the new runner lines (T-12's).
- Block times, and HAM's priorities during the rows. Any timing figure is data in emulation only.
- F8 with F4 (allowed by the grammar; no row runs it).

## Questions for the lead
- **Q-D1, who starts HAM.** Recommended: the program that runs a boot's rows (in stop 3, the block's driver) runs
  `ham_setup start` before the boot's first F8 row and `stop` after its last, so no HAM runs beside non-F8 rows. Or:
  `autorun.sh`'s lab and matrix branches start it in every such boot. This is spec item 4's "once per boot, before the
  rows", read as "before the boot's F8 rows".
- **Q-D2, F8's line and delivery.** The FAULT F8 line as section (a) fixes it, as accept-log input; F8 delivered by a
  new step `fire_f8()`, which changes `on_tick`'s pinned call list. The reason: m17's context pins `fire_fault`'s lines.
- **Q-D3, the runner's records.** The HAM line and EXIT's two fields, on F8 rows only (spec item 5's outline); rc 8.
  Or: all F8 facts on the HAM line, with EXIT unchanged.
- **Q-D4, RUN's `fault=`.** It stays argv's (`none` on an F8 row), as for F7; ARM prints `F8`.
- **Q-D5, R333 F1 by read-back.** Pinned setter lines stay; every attribute is read back. Is section (e)'s definition
  of "the image enforces a policy" acceptable? A setter failure at spawn time exits 2 after simd has started.
- **Q-D6, the README.** Should its F8 text (spec item 6) be written here in stop 3, or in the card that next rewrites
  the README?
- **Q-D7, the refusal rows.** Should the block keep `f8x2` and `f8v4` as data beside A4's host tests, or drop them?
- **Q-D8, the changed expected values, each with its reason in sections (a)-(c):**
  - `test_t07_grammar.py` 89-90;
  - `test_contract_doc.py` 207;
  - `test_sim_log.py` 76 and 233-236;
  - `test_simd_source.py` 274-277;
  - `test_runner_source.py` 30 (two headers added);
  - the matrix program lists in `test_t04b_matrix_source.py`, `test_matrix_target.py` and `test_t01g_build_chain.py`.
