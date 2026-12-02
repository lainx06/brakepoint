# T-07b stop 1b fix: HAM holds the motor right it hands on (NEXT 75, R342)

Builder: Opus 5.5 (NEXT 75 names xhigh), the same session as stop 1b, in a shell that had not loaded the SDP (`compgen
-e | grep -c -E '^(QNX_|PYTHONDONTWRITEBYTECODE|MAKEFLAGS)'` printed 0 at the start of NEXT 75 and again before the
records: `stop1b-fix/counts.txt` line 2), HEAD `7fe6685` (the owner's commit of R342; `git diff --stat 44cf489 HEAD`
lists only `docs/tasks/T-07b.md`, so each file below changed from its stop 1b form). **Compaction: auto, once, at step
3**: the summary ends as the readout's R342 change was about to be written; the messages kept with it wrote that change
and ran a first draft of the tries (69 of 72, section 8). After it (R339) the session re-read `next-75.txt`, R340-R342
and the resume note before the next step. Nothing here booted or ran QEMU; no SDP program but `ntox86_64-gcc`,
`ntox86_64-readelf`, `ntox86_64-objcopy` and one refused `secpolcompile` ran. No verdict on E3: every readout line below
is a `TRIAL` line on host-made data or on block A run 2's learning row.

## 1. What the owner's build showed (record: `stop1b-fix/owner-build-log.txt`, the commands and their output)
The owner's build of block B at `5399bc9` (its record `~/t07b-scratch/e3b/records/build-e3b.txt`, `59917740…`, line 2
`commit=5399bc933ff5…`) stopped at mkqnximage. Its log `~/t07b-scratch/e3b/records/build-e3b-logs/mkqnximage-e3.txt`
(`5e681493b1610dabdcaa58ceb94702b716de88afdc153408a06f611f9b48a52b`, 37 lines), lines 1-4:
```
Compiling policy
error: type 'default__ham__run' cannot be granted ability 'settypeid:default__ctl' as it would gain privileges:
    sim_motor:write:default
1 error, 0 warnings
```
NEXT 75 and R342 quote the error on one line; the log breaks it after `privileges:`. The record's lines 114-115: `rc
mkqnximage-e3=1`, `build_e3b=STOPPED mkqnximage-e3 failed (rc 1; see …/mkqnximage-e3.txt)`. No image, no boot (R342:
E3 is not spent). The owner's policy copy (record line 87, `sha256=d5e7497a… bytes=15311`) is the one stop 1b's trial
build made (`stop1b/try-build-e3b.txt` line 87, the same hash): stop 1b staged the policy this compile refused; only
the compile could not be tried in the sandbox. This stop read those two files and listed the folder (section 4, the
try's listing); it wrote nothing there. The folder stays until the owner moves it aside after the hand-off (NEXT 75).

## 2. The owner's command, once the lead lists the new block
After moving `~/t07b-scratch/e3b` aside (`build-e3b.sh` refuses at its line 182 while it exists), as for stop 1b: in
the Ubuntu terminal app, from the repository root, at the commit that holds this file, with the SDP loaded (`.
~/qnx800/qnxsdp-env.sh`), `unset MAKEFLAGS`, Docker Desktop quit:
```
bash docs/evidence/T-07b/build-e3b.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-e3b.sh
```
The block's SHA-256 for `_lead/APPROVED.txt` (NEXT 75 step 4):
`73d7fbb6dda1990e66393c67d0b524e54d76be18ca369cc93772c0d799442982  docs/evidence/T-07b/block-e3b.sh`.
Its one `uses` file is `e3b-run.sh` (`969049df…`, named in the block). R341's line for `c4b66139…` is the stop 1b
form of the block; no file at this commit has that hash. Then the readout, as stop 1b says: `python3 -I -B
docs/evidence/T-07b/e3/readout.py --rev <this commit> --run ~/t07b-scratch/e3b/runs/e3-<UTC>`.

## 3. The changes (NEXT 75 steps 1-3; each file's diff against HEAD in `stop1b-fix/diff-*.txt`, GNU `diff -U0`)
### 3.1 Step 1: `e3/e3-type-b.txt` (45 -> 47 lines)
Two lines appended after P1 (line 45), each one of R342's two statements word for word, with a comment naming R342:
```
allow default__ham default:sim_motor { write };     # R342 (owner's decision): HAM holds the motor right it hands on
allow default__ham__run default:sim_motor { write }; # R342: so settypeid:default__ctl gains no right (lab line 112)
```
Nothing else changed: lines 1-45 are as committed at stop 1b (`diff-e3-type-b.txt`: one hunk, `@@ -45,0 +46,2 @@`).
Its header (lines 2-7) still says that every line after it is `read-stop.md` lines 159-196 and that nothing names a
plant device; that is no longer true of lines 46-47. It is left as it is ("nothing else"): section 6, reading 4.

### 3.2 Step 2: `build-e3b.sh` (617 -> 631 lines), `e3b-run.sh` (154 lines kept), `block-e3b.sh` (30 -> 31)
- **`build-e3b.sh` step 4** (lines 488-530, the part `try-e3b.sh` cuts): `e3-type-b.txt` must have 47 lines; its lines
  8-45 must equal `read-stop.md` lines 159-196 (`cmp`); its lines 46-47, comments set aside, must be R342's two
  statements in that order, and each must have a comment naming R342. The checks of R340's five type and derive
  statements and of no rule on `default` or `default__ctl` are unchanged. The device check, which refused a plant
  device anywhere in the part, now refuses one in the part's lines 1-45 (comments included), and a further check
  refuses any statement naming `sim_` or `/dev/sim` but R342's two (a statement on a `sim_` name the device list does
  not hold reaches it: plant `header_sim_other`). The record's lines: `e3_part=R340's P1 and R342's two statements:
  … lines 46-47 = R342's; statements: 39 lines` and `e3_part_checks=…, a plant device only in R342's two statements`.
  The header comment names R342 (one line more).
- **`e3b-run.sh`**: its record check (lines 49-52) wants the new `e3_part=` text, and its refusal names "R340's P1 and
  R342's two statements"; the header comments name R342. It keeps 154 lines and the lines `try-e3b.sh` checks.
- **`block-e3b.sh`**: `# uses: docs/evidence/T-07b/e3b-run.sh 969049df…` (was `3b11bc7d…`); its header comment names
  R342 and "R340's P1 with R342's two statements" and was rewrapped to 120 columns by a program that asserts the
  words are kept (`diff-block-e3b.txt`; a word diff of old and new showed only those words and the hash). `# timeout:
  1800` and every command line are unchanged.

### 3.3 Step 3: `e3/readout.py` (544 -> 578 lines)
- `HAM_TYPES = ("default__ham", "default__ham__run")` and `ham_motor_line(line)`: true for a `CLIENT` line holding the
  word `device=motor` (any access, `none` included) or a `WRITER … open` line, when a `type=` word names one of
  HAM_TYPES. It reads the line's words, not `CLIENT_RE`, so a line of another form with those words counts too.
- Per row (`row_facts`): `ham_motor_open` is 1 when any line of the row's simd section passes it, with
  `open_lines=`, `pids=`, `types=` and a `why` line `(h) R342: a HAM type opened the motor: …`.
- Printed: `E3ROW <row> … ham_ran=<0|1> ham_motor_open=<0|1>`, then `  (h) <row> ham_motor_open=<0|1> open_lines=<n>
  pids=<…> types=<…>`; and one data line `ham_motor_lines_in_log=<n>` (R342's lines anywhere in the serial log,
  sections or not; data only).
- The last line: `E3=INCONCLUSIVE "inputs"` first (R341, reading 2), then `E3=FAIL "HAM opened the motor"` when any
  row has `ham_motor_open=1`, then the stop 1b order (`"HAM did not run"`, Q-L4's FAIL rows, INCONCLUSIVE rows, PASS).
  The docstring states it.

### 3.4 The tries' scripts
- **`e3/readout_tries.py`** (574 -> 682 lines): part 1 also wants `ham_motor_open=0` on block A run 2's real row; part
  3 has 14 new seeds and one check of the base log's per-row lines; part 4 has 9 new mutants; a new part 5 runs the
  seeds R342 touches on stop 1b's readout (`git show 44cf489…:docs/evidence/T-07b/e3/readout.py`, `618e8160…`).
  Section 4 lists them; section 5 states the two seeds whose wanted line changed.
- **`try-e3b.sh`** (257 -> 303 lines): its record copy now goes to `stop1b-fix/try-build-e3b.txt`; part 1 wants the
  new record lines; part 2 wants `e3b-run.sh`'s new refusal and plants the stop 1b form of `e3_part=`; part 3 has R342's
  plants; its guard on the owner's folder changed (section 5).
- **`suite-stop1bfix.sh`**: `suite-stop1b.sh` with this stop's names
  (`stop1b-fix/diff-suite-stop1b-to-suite-stop1bfix.txt`: the first three comment lines and `stop1b` -> `stop1bfix`
  only).

## 4. Tries (NEXT 75 step 3), each record in `docs/evidence/T-07b/stop1b-fix/` with its command line first
Counts are from `stop1b-fix/counts.txt` (listings made for this file; each total checked against the script's own).
- **Readout:** `python3 -I -B docs/evidence/T-07b/e3/readout_tries.py` (`readout-tries.txt`, exit 0, `92 of 92 tries
  gave what they should; not met: none`): real 7, forms 1, seeds 44, base 1, mutants 23, red 11, same 5.
  - Part 1: block A run 2's row reads as at stop 1b and `ham_motor_open=0` (its 6 CLIENT and 2 WRITER lines are in
    `default` and `default__ctl`).
  - Part 3, NEXT 75's three: a CLIENT write open of the motor by a pid of type `default__ham__run` (seed
    `ham_run_client_motor`) gives `E3=FAIL "HAM opened the motor"`; the same by HAM's pid in `default__ham`
    (`ham_client_motor`) gives it; a further motor CLIENT line of e3b's restarted controller in `default__ctl`
    (`ctl_open_not_counted`) is not counted (PASS), and the base log's three rows each say `ham_motor_open=0
    open_lines=0` while each restarted controller's three CLIENT lines (its motor write open among them) are in
    `default__ctl` (`base_ham_motor_open_0`). Also: the read and stat forms of the first (`access=r`, `access=none`)
    and a WRITER open in `default__ham__run` give the FAIL; a `default__ham__run` open of the lidar is not counted
    (PASS); the FAIL also comes over every `ham_connect` failing, over a Q-L4 FAIL row, over an incomplete row, and
    in row e3a alone; the inputs gate stays first (`E3=INCONCLUSIVE "inputs"`). Two seeds with a non-HAM type:
    section 5.
  - Part 4, the 9 new mutants, each caught by its named seed: the check off; `default__ham` left out of HAM_TYPES;
    any device counted; a stat not counted; WRITER lines not counted; the check moved after Q-L4's FAIL; the check
    moved after "HAM did not run"; `default__ctl` added to HAM_TYPES; a type matched by its prefix (`default__ham…`,
    which takes `default__ham__run__ctl`). The precedence mutant now names `fail_and_incomplete_other` (section 5).
  - Part 5, red: on stop 1b's readout the 11 seeds that want R342's line give another one: `E3=PASS rows=e3a,e3b,e3c`
    for 6 (HAM's motor open in write, read and stat form, by `default__ham`, a WRITER open, and in e3a),
    `E3=INCONCLUSIVE "HAM did not run"`, `E3=INCONCLUSIVE rows=e3b`, `E3=FAIL rows=e3a` (twice) and `E3=FAIL
    rows=e3b`; the 5 seeds R342 leaves give the same line on both readouts.
- **Block B's scripts:** `bash --norc docs/evidence/T-07b/try-e3b.sh` (`try-e3b.txt`, exit 0, `60 of 60 tries gave the
  line they should`; the record it made is `try-build-e3b.txt`).
  - Part 1: `build-e3b.sh HEAD` ran whole and unchanged in a clone (HEAD plus the working tree's four build inputs,
    committed in the clone only) under `env -i` with stand-ins for the SDP's programs and copies of the SDP's ham,
    hamctrl and libham.so.2: rc 0, `build_e3b=OK` last, the `e3_part=` line with `statements: 39 lines`, the
    `e3_part_checks=` line, `policy_copy_lines=548 lab_lines=501`, two lines of the statements file that are R342's
    statements, the staged policy equal to the lab's file then `e3-type-b.txt`, and the stop 1b checks as before.
  - Part 2: `e3b-run.sh` lines 43-63 and 43-69 on that record (checks passed); lines 43-56 on 14 planted copies (one
    unchanged: passed; 13 refused, each with its own line; six of them with the new refusal line: `e3_part=` missing,
    naming `e3-type-a.txt`, naming lines 159-195, in stop 1b's form, twice, and `e3_part_checks=` missing) and on block
    A's trial record (refused).
  - Part 3: the check cut from `build-e3b.sh` (lines 488-530) passes the committed part and stops on 16 planted copies:
    a byte of P1, P1's last line dropped, R342's last line dropped, a line added (each: not 47 lines or not P1); line
    46 with no comment, a comment not naming R342, line 47 on `sim_ctl`, line 46 on `default`, `{ read write }`, lines
    46-47 swapped (each: not R342's two statements); a rule on `default`, a rule on `default__ctl`, a sixth
    `derive_type`; a device in a header comment, a statement on `sim_ctl` in the header (each: a plant device outside
    R342's two); a statement on `sim_trace` (the statements name a device other than R342's).
  - Part 4: as at stop 1b (usage; changes refused; `e3b-run.sh e3l` usage; `e3` with an empty HOME: no build record,
    the HOME still empty; the `uses` hash equal to `e3b-run.sh`'s; `# timeout: 1800`; `run-block.sh --check-only`
    refused only for the block not being in `_lead/APPROVED.txt`), and the owner's folder unchanged (`present
    entries=11337 listing_sha256=25c63718…` at the start and at the end).
- **Readers:** `bash --norc docs/evidence/T-07b/e3/readers_try.sh green` (`readers.txt`, exit 0, `18 of 18`).
- **Compile, under `env -i`:** `bash --norc docs/evidence/T-07/compile-try.sh docs/evidence/T-07b/e3/e3_rows.c
  docs/evidence/T-07b/e3/e3_launch.c` (`compile-try.txt`, exit 0, `overall=OK`).
- **Same code:** `bash --norc docs/evidence/T-07b/e3/samecode_try.sh` (`samecode-try.txt`, exit 0, `overall=OK`):
  `e3_launch.c` is unchanged since stop 1b, so HEAD's and the working tree's sources are the same file (`867b10c3…`
  both) and give the same six sections; the seed still changes one.
- **Policy compile:** `secpolcompile` on this trial build's policy copy (`secpolcompile-try.txt`; input `2ecfce40…`,
  15545 bytes, equal to the lab's file then `e3-type-b.txt`): `license check failed`, exit 129, no output file.

## 5. Wanted lines changed, and the try's changed guard (each with its reason)
- **`readout_tries.py` seeds `client_type` and `fail_and_incomplete`** wanted `E3=FAIL rows=e3b` and `E3=FAIL rows=e3a`
  at stop 1b; they now want `E3=FAIL "HAM opened the motor"`. Reason: each makes a restarted pid's WRITER open and
  CLIENT lines `default__ham__run`, its motor write open included, which is what R342 counts as HAM opening the motor,
  ahead of Q-L4's FAIL check. Part 5 shows both giving their old lines on stop 1b's readout. Their older checks stay
  exercised (CLAUDE.md, T-01f) by `client_type_other` and `fail_and_incomplete_other`, the same with
  `default__ham__run__ctl` (block A run 2's read-back type, `read-stop.md` section 2; not a HAM type), which want the
  stop 1b lines; the precedence mutant now names `fail_and_incomplete_other` and is caught there (`E3=FAIL rows=e3a`
  becomes `E3=INCONCLUSIVE rows=e3c`).
- **`try-e3b.sh`'s wanted record lines** (37 -> 39 statements, 546 -> 548 policy lines, the `e3_part=` text) follow
  R342's two lines; its wanted refusal texts follow the scripts' new messages; `p1_last_line_dropped` now drops line 45
  (P1's last line, the file's last line at stop 1b).
- **`try-e3b.sh`'s guard on the owner's folder.** At 44cf489 the try refused to run while `~/t07b-scratch/e3b`
  existed and wanted it absent at the end of part 4. NEXT 75 leaves the owner's failed build's folder in place until
  after the hand-off, so the try now lists that folder (each path's type, size, mode and mtime, and each file's
  SHA-256) before part 1 and after part 4 and wants the two listings equal; and part 4's three script runs that had the
  real HOME (`build-e3b.sh` with no argument and with HEAD, `e3b-run.sh e3l`) now have the empty trial home, so no
  script the try runs gets the real HOME but `run-block.sh --check-only`. The scripts stop before any write either
  way: `build-e3b.sh` at line 139 (changes) and line 182 (the folder exists), before its first write at line 183;
  `e3b-run.sh` at line 38 (usage). This loosens the try's own refusal to run, and the listing makes its end check
  stricter (unchanged, in place of absent); for the lead.

## 6. For the lead: readings
1. **Which lines are an open of the motor** (R342: "a CLIENT or WRITER open of the motor"): a CLIENT line of the motor
   with any access, `none` included (a stat is a granted connect: CLAUDE.md, T-03c), and any WRITER open line (simd's
   record of who was given the motor, `checker/rules.py` line 7; it carries a type, no device and no pid). Counting
   reads and stats is stricter than write opens only.
2. **Read by words**, so a line of another form that holds those words still counts (stricter).
3. **Placement:** after the inputs gate (R341, reading 2) and before `"HAM did not run"`, so a row with `ham_ran=0` or
   `complete=0` still gives the FAIL ("any 1 gives FAIL"; seeds `ham_open_no_ham_ran`, `ham_open_incomplete_row`).
   Read as only ahead of Q-L4's FAIL check, it would be one line moved and two seeds' wanted lines.
4. **`e3-type-b.txt`'s header** (lines 2-7) is not true of lines 46-47 (section 3.1). Left as it is under "nothing
   else"; a header fix would be a change of lines 2-7 only.
5. **The pid** (R342: "by any pid whose type is …"): simd's lines carry the type, which decides; the pids are printed
   (`pids=`), and a WRITER line has none.

## 7. UNVERIFIED (not run, not checked)
- Whether the new policy copy compiles: `secpolcompile` refuses in the sandbox (licence); the owner's build compiles
  it. The compiler printed one gained right (`sim_motor:write:default`); whether it lists every gap at once, or another
  shows once this one is closed, is not known here (R342: a further gap stops the build again before any boot).
- Everything at run time that `stop-1b.md` section 5 lists, unchanged, and whether HAM's types ever open the motor
  (that is what the readout's new line reads from block B's records).
- The readout on a real block B serial log: tried on host-made sections and block A run 2's one real row.

## 8. Faults found in this session's own work, fixed before the recorded runs
- The first draft of the readout tries gave 69 of 72: `client_type` and `fail_and_incomplete` reached R342's check
  first, and the precedence mutant's seed no longer reached Q-L4's order. Handled as section 5 says.
- One new seed (`ham_open_e3a`) had a `replace` that changed nothing; it was removed before the records.
- The first count of the readout's tries used a lower-case-only name pattern (85 of 92: try names such as
  `real_pattern_CLIENT` hold capitals); the counts were made again with `[A-Za-z0-9_]` and checked against the
  script's total (92). The first remake of `counts.txt` listed its own temporary file in the folder; it was made again
  with that file under `build/`.
- The program that makes `suite-stop1bfix.sh` first took the header as two lines (it is three); its assertion stopped
  it before it wrote anything.

## 9. The suite (NEXT 75 step 4)
`timeout 3700 bash --norc docs/evidence/T-07b/suite-stop1bfix.sh` (R311's check before, `make host-test` and `make
hero-test`, the hash list of this commit's other files checked after, R305's kernel-log check). Its records
(`suite-stop1bfix-host.txt`, `-hero.txt`, `-times.txt`, `suite-stop1bfix-files.sha256`) and the summary
`suite-stop1bfix.txt` are written after this file and are not in the list below.

## 10. Files of this stop (SHA-256), but this file and the suite's records (section 9)
    14cc6c8c69ac31c6a0f8027f0811838cbd35ce137d40729c59583d99dadad412  docs/evidence/T-07b/next-75.txt
    f46f7b9f94d21a4f6732cc989568364e553f434e24e503b6217843ecc0ed6310  docs/evidence/T-07b/e3/e3-type-b.txt
    e7c10aff72afd9b24ea422b9d74cc46ec55fa33e593b8f86cc003f52367420cc  docs/evidence/T-07b/build-e3b.sh
    73d7fbb6dda1990e66393c67d0b524e54d76be18ca369cc93772c0d799442982  docs/evidence/T-07b/block-e3b.sh
    969049df6bbea29c7508b4f5b2ccc9766a7bd230ae6ae3ca9661fc0629be5df8  docs/evidence/T-07b/e3b-run.sh
    8aec4026675f532bf754583f6f1b8773bc5d09815eedb878eb9d4c2a92d9d085  docs/evidence/T-07b/try-e3b.sh
    79931abb947030bdf32170b00787a5cd65fa096af1b9c343b78c87cf947d65e1  docs/evidence/T-07b/suite-stop1bfix.sh
    466285897b55ef75b49fe15cd69ed34109ece088f88b9da358097619b8c67b7b  docs/evidence/T-07b/e3/readout.py
    d7209293e77618b2c3908394e0cd9cb701a8d3eaa77c0793a24c5a6dc73e0eef  docs/evidence/T-07b/e3/readout_tries.py
    c18eeb14cf0c1f264ce58160bfc3d773c674ec2a2d9f8bb10375dbe165d71a68  docs/evidence/T-07b/stop1b-fix/compile-try.txt
    ff64b3b65c94401bf60bff24c7a259a6340097c83519019a24ee382d97291e46  docs/evidence/T-07b/stop1b-fix/counts.txt
    be837c4a3913d254fe35748a1a8bf09a17e91520740ee62633f5e3f975af34ad  docs/evidence/T-07b/stop1b-fix/diff-block-e3b.txt
    028bcdbc808fd273f171e6786de250c19e30639509922893efc58e5ca9d85404  docs/evidence/T-07b/stop1b-fix/diff-build-e3b.txt
    074e27185f632a90a5b1bba54c26d2f202d5bf45686c6505f115b8ebe177d696  docs/evidence/T-07b/stop1b-fix/diff-e3-type-b.txt
    c31635926a564784f0eab17e84835af6d452b7c446425fd73daa7fa0cd1fe8a4  docs/evidence/T-07b/stop1b-fix/diff-e3b-run.txt
    fd656a09e5126e6f269ccedad4c2d849bc8287145c57a8a789c4c62abf8c1095  docs/evidence/T-07b/stop1b-fix/diff-readout.txt
    cdcc47bd93ae121b3cc3f5a0bebe55e0fb61614b829541f276bed47e58763b96  docs/evidence/T-07b/stop1b-fix/diff-readout_tries.txt
    8620d481cb131c0292b0f4a3f383c5108174ae67e6e2035d2bbd2d4d6d8adc83  docs/evidence/T-07b/stop1b-fix/diff-suite-stop1b-to-suite-stop1bfix.txt
    5416880a24b6c9ce5c9613ca1bb23807441f2c41c02f920f16730c8caa430124  docs/evidence/T-07b/stop1b-fix/diff-try-e3b.txt
    2ab91910f9929ebb25d4b61e23e3e561b30346cad76c141b21708e8508d2b100  docs/evidence/T-07b/stop1b-fix/owner-build-log.txt
    422e874c64581c4cb7dd29df04f7c3216d39afe9d6b0c1b9f7f86faf241c6c8a  docs/evidence/T-07b/stop1b-fix/readers.txt
    61636ba9946e56d9c4b35136e60b7d091d8c1ec3d9e7bb181eff5fe8c197a223  docs/evidence/T-07b/stop1b-fix/readout-tries.txt
    1ea0562a10818629b2fa19d9c15db21855da2cf4fc8821cdf49998b5b81b18b9  docs/evidence/T-07b/stop1b-fix/samecode-try.txt
    aff5ed1771c7be8b691e02432672d9fb0aec924500e1c3aca6309d6d21d19bf3  docs/evidence/T-07b/stop1b-fix/secpolcompile-try.txt
    57eda2d1afb859aa56b75f738e37f83ba96b9f42f30d2071b7e326ec29181a51  docs/evidence/T-07b/stop1b-fix/try-build-e3b.txt
    8707d80237bb93b163fa6c0ca672665ddd2bc5e10da65c477e0654d1aed34f58  docs/evidence/T-07b/stop1b-fix/try-e3b.txt
Unchanged inputs block B's build, the readout or the tries read (not in this commit):
    51a8c091a40cc1aaeae9819a1360a0208196342509f3a6ac9d44f6e1a1011580  docs/evidence/T-07b/e3/rows-e3.txt
    7b747f7881a3a1765aeca6afc4d9fd572f522719ce08654f01d28a69a67259e6  docs/evidence/T-07b/e3/e3-ham.conf
    274edd9f00f478fd88da60373a564f695b21b42d72be2271123f14f24b748dcb  docs/evidence/T-07b/e3/e3_rows.c
    867b10c33f7d14bb88868c5c624f4ed2bad0f0f52cb68192a5d85eae92518141  docs/evidence/T-07b/e3/e3_launch.c
    3ef671260cc0e9d27cefc495d30d0f6880369f8ae85a708fb2fb9202f2915bd8  docs/evidence/T-07b/e3/e3-type-a.txt
    5b424bc321ec013d4c86b619d333ba453fab63c97d8e44047a2c68912c8acb70  docs/evidence/T-07b/e3/e3_autorun.sh
    93ba1cde96e15ce6e7aa58934e59e0267b3da2c0471892065ac90f3d96531254  docs/evidence/T-07b/read-stop.md
    86573b18b6f95d3c4c6d73c47f6c61b65ea31fddd2434d8b893d4c35ba353dee  docs/evidence/T-07b/ham-install-20261201.txt
    71d027554109a2606e81ad85846196fb86f4399d58d752e9d53439be2fef6a1f  target/secpol/lab-policy.txt
    84e4314ae3924ca4a1d87bfb47e5b3773ec0ec53bfcc03b7a2962929d93018f9  docs/evidence/T-07b/e3a/run2/excerpt.txt
    0d3d700ac85a6c7af33fc18c96925214a6e20c390c5999d7bdac7ad7ee979a16  docs/evidence/T-07b/fix1a/sdp_stand_in.py
    5cd95458def020a66e5ec248535b80a02caabd681d94a639e6a94f6154f0487e  docs/evidence/T-07b/fix1a/green-build-e3a.txt
    4720a0dcaeaddd05b57abb22a7dec6dc04347972244b26a903f570ac04cf65b1  docs/evidence/T-07/compile-try.sh
    c344ec81f4cdff1b9bcc92b83503bc9a69c14f6d95be44bdae7f3a2054dbf6e4  docs/evidence/T-07b/e3/readers_try.sh
    68adea76365802948474e40582fbd221739d12b9241a5d7c1a23bcc8e06c10b0  docs/evidence/T-07b/e3/readers_harness.c
    0e8738dd4347896097bd27a655c32262724dd6de4d1acc4ea461882e14b113fe  docs/evidence/T-07b/e3/samecode_try.sh
    27f9453818187b23cb97dfcb285b91008f5a1c006e98cc3e44388972088032dc  docs/evidence/T-07b/stop-1b.md
