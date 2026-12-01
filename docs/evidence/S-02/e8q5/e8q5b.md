# S-02 E8: libsecpolev beside tracelogger under the scratch policy copy, the record (NEXT 57; R321, R322)

Builder: Opus 5.5 / xhigh, a fresh session started from `~/crashlab-resume.md` (compaction: none), in a shell without
the SDP (`compgen -e | grep -c '^QNX_'` printed `0`). Instruction: NEXT.md number 57 (SHA-256
`4cd2dad7dc78fb14a4656696e1e50d5b2982a873fe9d8e9eb2eb224c812ef83c`, copied verbatim into `next-57.txt`, whose
SHA-256 is that), at HEAD `ec84d47` (R322). Every file named below without a folder is under
`docs/evidence/S-02/e8q5/`. Nothing was built and no QEMU ran in this session. The build and the two boots are the
owner's. This session read their records in the sandbox.

**E8 = FAIL** (E8a's verdict, R299 Q6), in emulation, under the assumptions of section 6. The readout at `50d0713`
(R311's readings, unchanged) gives `E8a=FAIL` and `E8b=FAIL`, each from `match` and `counts`. R311's added rule does
not apply: `secpolev_init()` succeeded in both runs (`init rc=0`).
- **E8a (C9 traced, the monitor beside tracelogger):** the monitor reported none of C9's 32 DENIED checks. It reported
  no event at all of C9's processes, granted or denied. Its drop count stayed 0, and no ERROR event came (F-Q5b-2).
- **E8b (no row traced), beside it, deciding nothing alone:** the monitor reported 33 denied checks, one for each of
  simd's 33 DENIED lines by pid and count. Each one names the other device's permission, though: the 32 motor
  refusals come as `sim_ctl:open`, and the one ctl refusal as `sim_motor:write`. Every granted check in both runs
  shows the same exchange of names (F-Q5b-1). By its fixed readings E8b is FAIL.
- **The attach from the docs (R322), as the records show:** with the copy (type `e8mon_t`, part A learned, and the
  attach from the docs), `secpolev_init()` returned 0 in both runs, where E8's first record had -1 with errno 13
  (EACCES) and `failed to attach to /dev/name/local/_tracelog: Permission denied`. The records do not separate the
  attach from part A, because no run had one without the other. So they show that the copy was enough for the
  monitor's start and its whole run. They do not show that the attach alone was the missing rule (F-Q5b-3).

## 1. The owner's outputs (quoted from NEXT 57)
The owner ran these outside the sandbox, in one command at `ec84d47`. This session did not run them.
- **Build:** `build-q5b: trial=SAME (listing same, image lines ok, files same, build.date ok, build files same, shadow
  ok)`, `5. image e8a (ktrace-rows: C9)`, `6. image e8b (ktrace-rows: none)`, `done: trial=SAME; record
  ~/s02-scratch/q5b/records/build-q5b.txt sha256 1129326637ef2680cb9179ee11cd045c7c0c0c31edbfd54678e2fe0fca438c00`.
- **Block B** (started 2026-12-01T16:36:25Z): `== block-q5b summary: e8-run-q5 1:e8a exit=0 2:e8b exit=0`,
  `run-block: block exit=0`, run-time check PASS (execs checked 991, pinned QEMU programs traced 4).
  - e8a: `qemu_rc=0 stop_how=guest serial_sha256=e1179e3b... serial_bytes=18176439 done_lines=1`, run folder
    `~/s02-scratch/q5b/runs/e8a-20261201T163625Z`.
  - e8b: `qemu_rc=0 stop_how=guest serial_sha256=ff64414c... serial_bytes=4920455 done_lines=1`, run folder
    `~/s02-scratch/q5b/runs/e8b-20261201T164044Z`.

The build record says the build ran from `16:36:08Z` to `16:36:25Z` at `ec84d47b...`, with `build-q5b.sh`
`c83a3625...` (`records-q5b/build-q5b.txt`). The run records say e8a booted from `16:36:25Z` to `16:40:44Z` and e8b
from `16:40:44Z` to `16:43:06Z` (`records-q5b/e8a/run.txt`, `records-q5b/e8b/run.txt`). NEXT 57 does not say whether
Docker Desktop was quit before the block (R322 order item 2), so this record does not say it was.

## 2. Read checks (NEXT 57 step 1)
Command: `python3 -I -B docs/evidence/S-02/e8q5/readcheck_q5b.py > docs/evidence/S-02/e8q5/readcheck-q5b.txt` (exit
0). The script is block A's `readcheck.py` with block B's values and two boots, in `e8/readcheck.py`'s two-boot form.
It was tried once into `build/s02/q5b/readcheck-try1.txt`. The record was then made, and made again after one check
was renamed `build_enforcing`, because its first name used a word CLAUDE.md bans in output.
The record differs from the try only in that name, the script's SHA-256 line, and the kernel-log lines that carry the
time of the read (`diff`). The record holds every command it ran with its output, and the SHA-256 and size of its 25
inputs. It ends `readcheck=PASS (54 checks)`. NEXT 57's list, check by check:
- **The build record's SHA-256:** `build=PASS` (`11293266...0c00`, the owner's). The owner's build lines are in the
  record: `build_commit` (`ec84d47b...`), `build_trial` (one `trial=SAME`), `build_last` (`build_q5b=OK`),
  `build_script` (`c83a3625...`, the blob at `ec84d47`), `build_rows_e8a` (`C9`) and `build_rows_e8b` (`none`),
  all PASS. Stricter, also PASS: `build_learned` (`learned_check=ok statements=2`), and `build_enforcing`: the trial's,
  e8a's and e8b's mkqnximage lines end with the clone's arguments, which hold `--secpol=secure` once.
- **The block's log:** `log` PASS twice (`run-block: block exit=0`, `run-block: run-time check: PASS (...)`),
  `log_execs` (991; 4), `log_summary`, and `block_file`: run-block's kept copy is `500b22c5...` and is
  `q5/block-q5b.sh` at HEAD. All PASS.
- **Both word diffs:** for e8a and e8b, `worddiff_file_<boot>`, `qemu_line_<boot>` and `worddiff_<boot>` PASS. Each
  pair of lines has 32 words. Exactly 5 differ, the words after `-drive`, `-kernel`, `-pidfile`, `-serial` and
  `-monitor`, each only by the prefix `build/run/lab-20261119T173829Z/` -> `~/s02-scratch/q5b/runs/<boot>/`. Neither
  line has `sleep=` or `-icount` (data). Also PASS: `run_<boot>` (the owner's five values), `serial_<boot>` (the
  owner's SHA-256 and size), and `run_build_<boot>` and `run_sh_<boot>` (the build record, `e8-run-q5.sh`
  `cedf0b0b...`, `image=<boot>`, `repo_head=ec84d47...`). Stricter, also PASS: `run_image_<boot>`, where `run.txt`'s
  three image files have the build record's SHA-256 and size.
- **R307's Checksums check:** `checksums_record` (`trial_ifs_checksums clone=[] trial=[] ...`) and
  `checksums_clone`, `_trial`, `_e8a` and `_e8b` (`grep -c '^Checksums:'` printed 0 for each raw listing) all PASS.
- **`trial_shadow` and no shadow field 2 (R312):** `shadow_record` (`trial_shadow=ok guard1=ok guard2=ok guard3=ok`,
  `lines clone=2 trial=2`, `users clone=[rootish ctl_user] trial=[rootish ctl_user]`, `lines_left_out clone=1
  trial=1`), `shadow_build_files` (`trial_build_files=same ...`), and `nofield2` all PASS. `nofield2_q5b.py` ran R313's
  `q3b/nofield2.py` unchanged for 4 pairs, which cover the 8 shadow files of this build (clone with trial, e8a with
  e8b, `output/build/shadow` and `local/misc_files/shadow`). No field 2, nor a part of one, is in any of the 25
  inputs. Over this folder: section 7.
- **The scripts tied to `50d0713`, and `e8mon-learned.txt` to `ec84d47` (R322):** each of these is PASS:
  `tie_build_q5b_sh`, `tie_e8_run_q5_sh`, `tie_block_q5b_sh`, `tie_e8mon_type_txt`, `tie_e8q5_autorun_sh` and
  `tie_e8q5_readout_py`. For each, the blob at `50d0713` has the SHA-256 that `50d0713`'s `q5-files.sha256` lists,
  and it is the same blob at `ec84d47`, at HEAD and in the working tree. `tie_e8mon_learned_txt`: the blob at
  `ec84d47` is `397d5000...` and is the same at HEAD and in the working tree. It does not exist at `50d0713` (data).
  The `src_*` checks are PASS: the record's `file` lines for the monitor, lab_test, the Q5 autorun, the lab policy,
  the type file (each at `50d0713`; the monitor and lab_test also the same blobs as at `ebde21b`) and the learned
  file (at `ec84d47`).
- **The policy copy:** `lab_policy_unchanged` is PASS: the lab policy is the same blob at `50d0713`, `ec84d47`, HEAD
  and in the working tree. `policy_copy` is PASS: the lab policy (12086 bytes), then `e8mon-type.txt` (454), then
  `e8mon-learned.txt` (681), is `fe7059d7...` (13221 bytes). That is the record's `policy_copy`,
  `e8-bin/policy-copy.txt`, both images' staged `stage/policy.txt`, and the record's `e8a_staged_policy` and
  `e8b_staged_policy`, byte for byte.
- **The kernel log during the block (data):** 0 I/O-error lines in the block's window (16:36:25Z to 16:43:06Z), and
  0 in the whole log.
  - **The boot time:** the recorded read estimated the WSL kernel's boot at about 16:31:53Z, from the clock at the
    read minus `/proc/uptime`. The try, 21 minutes earlier, estimated 16:33:16Z. The journal's boot list
    (`boots-q5b.txt`, `journalctl --list-boots`) puts the current boot's start at 11:35:06 New York time
    (16:35:06Z), 79 s before the block's recorded start. So both estimates were off, by about 110 s and 190 s.
  - The kernel log covers the whole block by the journal's time and by either estimate. The previous boot lasted
    29 s (11:23:30 to 11:23:59).
  - **The clock:** the record lists six journald `Time jumped backwards` lines, so the host's wall clock moved
    several times since the boot. The last, at kernel time 2330.5 s, came well after the block by any of the three
    boot times. The one at 234.5 s falls during e8a's boot by the journal's boot time (about 16:39:00Z) and by the
    try's estimate (about 16:37:10Z), but about 38 s before the block by the record's estimate. Whether the clock
    moved during the block is therefore UNVERIFIED. The run records' UTC times come from that clock.
- **Data against E8's first build** (`e8/records/build-q3.txt`): the monitor, lab_test and libsecpolev binaries are
  the same SHA-256 and size. Of both images' staged files, only `autorun` (`917e0847...` -> `bdc91ed4...`, the Q5
  autorun with `on -T e8mon_t`) and `policy` (the lab's `199d9f0b...` -> the copy `fe7059d7...`) differ.

## 3. The readout (NEXT 57 step 2)
Command: `python3 -I -B docs/evidence/S-02/scratch/e8q5_readout.py --rev 50d0713 --run-a ~/s02-scratch/q5b/runs/e8a-20261201T163625Z --run-b ~/s02-scratch/q5b/runs/e8b-20261201T164044Z > docs/evidence/S-02/e8q5/readout.txt`
(exit 0). It was first run into `build/s02/q5b/readout-try1.txt`, and the record equals it (`cmp`).
`e8: rev=50d07135... script_sha256=a698469d... script_at_rev=same`: this is the readout stop Q5 committed, with
R311's readings (R321 accepted it).

| reading | e8a | e8b |
|---|---|---|
| inputs | PASS (26 dumps) | PASS (26 dumps) |
| complete | PASS (`TEST C9 PASS ... denied=32 held0=16 held1=16 denied_ctl=0`) | PASS (the same) |
| rows | PASS `KTRACE-ROWS C9` | PASS `KTRACE-ROWS none`, no KTRACE row line, no kernel-trace dump |
| traced | PASS `KTRACE row=C9 state=ok kev_bytes=4244487`; its dump is that file | (not read in e8b) |
| init | PASS `E8MON init rc=0 errno=0(0)` | PASS, the same |
| end | PASS (`how=end`, `shutdown_rc=0`, `e8_monitor rc=0 how=term`) | PASS, the same |
| dropped | PASS: largest 0 after 107 events and END | PASS: largest 0 after 147 events and END |
| match | FAIL: 32 DENIED lines (pids 1130520 and 1134617, 16 each); 0 events for them | FAIL: 32 DENIED lines (pids 1126423 and 1130520, 16 each); 0 events with `sim_motor:write` for them |
| counts | FAIL: DENIED motor 32, ctl 1; denied events `sim_motor:write` 1, `sim_ctl:open` 0 | FAIL: DENIED motor 32, ctl 1; denied events `sim_motor:write` 1, `sim_ctl:open` 32 |
| verdict | `E8a=FAIL` | `E8b=FAIL` |

Last line: `E8=FAIL (E8a's verdict, R299 Q6; E8b=FAIL beside it)`. Both runs' lab_test ended `TESTS total=15 pass=15
fail=0 inconclusive=0` (e8a excerpt line 83939, e8b 83938).

## 4. What the records show (`facts-q5b.txt`; data, none of it changes a reading)
Command: `python3 -I -B docs/evidence/S-02/e8q5/facts_q5b.py > docs/evidence/S-02/e8q5/facts-q5b.txt` (exit 0; equal
to its try `build/s02/q5b/facts-try1.txt`). It reads both serial logs in place and block A's committed excerpt. It
also reads `HEAD`'s `simd.c` and `lab-policy.txt` from git.
- **F-Q5b-1, the permission names in the events are exchanged in block B, in both runs.**
  - simd checks `sim_motor:write` when a process opens the motor and `sim_ctl:open` when it opens ctl (`simd.c` lines
    170-171, 202, 511).
  - The policy gives `default__ctl` only `sim_motor:write`, and the base type `default` only `sim_ctl:open`
    (`allow default__ctl default:sim_motor { write }`, `allow default default:sim_ctl { open }`). The copy's added
    parts name neither class.
  - Yet the monitor printed every granted check of `default__ctl` (the controllers, which open the motor) as
    `sim_ctl:open`. It printed the runner's and lab_test's granted checks (ptype `-`; they open ctl) as
    `sim_motor:write`.
  - A grant that the policy can give only under the other name shows that the decision was simd's real check and only
    the name differs.
  - The denials match the same way: per pid, E8b's 32 `default__unapproved` motor refusals came as 16 + 16
    `sim_ctl:open` events, and in both runs boundary_probe's one ctl refusal came as `sim_motor:write`.
  - Block A's learning run named all 56 of its custom events as simd's checks: `default__ctl` `sim_motor:write`, the
    runner `sim_ctl:open`. That run differed in open mode, in the copy without part A or the attach, and, by R322's
    reading (UNVERIFIED), in libsecpolev being served through secpolgenerate.
  - The monitor prints what `secpolev_get_custom_perm_info()` returns (`scratch/e8_monitor.c` lines 218-233).
  - Why the names are exchanged in the enforcing images is UNVERIFIED: the library, the compiled copy, or another
    cause. No run here separates them.
- **F-Q5b-2, E8a has no event of C9's processes, and its drop count stayed 0.**
  - Two anchors are in both runs: the reference controller's event (pid 1101847, before C9's simd) and lab_test's
    first event (after C9).
  - Between them, E8b counted 224 events by the monitor's `seq` and printed 46, in this order: 2 runner signal
    refusals; C9's simd attaching its 4 paths; the runner's granted check; 16 denials; the controller's granted
    check; 16 denials; 2 more runner signal refusals; the next row's simd attaching its 4 paths.
  - Between the same anchors E8a counted 79 and printed 6: the first 2 runner refusals (the same two pids as E8b's
    first two), then the next row's 4 attaches. Everything E8b printed from C9's simd attaches through the 2 later
    refusals is absent. E8a has no AB line for `default__unapproved`; E8b has 3, which count 34 ability tests.
  - E8a's monitor ended `how=end`, with `dropped_last=0 dropped_after_end=0`. Every `secpolev_get_dropped_count()`
    read was 0.
  - tracelogger traced C9 at the same time: `KTRACE row=C9 state=ok tracelogger_exit=0 ... start_ms=233 stop_ms=512
    start_errno=0 stop_errno=0` (excerpt line 83927).
  - QNX's System Security Guide page that R311 cites says libsecpolev reports no events while tracelogger runs. These
    records agree with it. That this is the cause is UNVERIFIED: the records show the events missing, not why.
  - Which of the 73 events counted in E8a's gap but not printed (granted ability tests, which the monitor only
    counts) fell inside tracelogger's span is not in the records.
- **F-Q5b-3, the monitor's start.**
  - In both runs: `e8_monitor own_pid=856083 launched_as=on -T e8mon_t`, `E8MON init rc=0 errno=0(0)`,
    `E8MON ready`, then at the end `E8MON stop signal=15 ... shutdown_rc=0` and `E8MON end how=end`.
  - No line holds `failed to attach`.
  - No event names the monitor's program or `e8mon_t`.
  - E8's first record (same binaries; only the staged autorun and policy differ, section 2) had
    `E8MON init rc=-1 errno=13(other)` in both runs.
  - Whether libsecpolev reports a monitor's own checks at all is UNVERIFIED. So "no refusal of `e8mon_t` was seen"
    does not show that none happened.
  - The monitor's own type is taken from `on -T` having started it (R321 Q-Q5-6's stated limit, R322 Q-Q5r-3).
- **R299 Q6's choice:** it is named for "E8a FAILs and E8b PASSes". By its fixed readings E8b did not pass, so the
  readings do not reach that choice. E8b's FAIL comes from the names (F-Q5b-1). Its events agree with simd's DENIED
  lines in pid and number. Whether that reading is data for D12.1's amendment (the auditor in rows without kernel
  tracing) is the lead's to rule (results.md, Q-E8-1). No reading is changed here.

## 5. The verdict, its scope and assumptions
- **E8 = FAIL**, E8a's verdict (R299 Q6) by R311's readings at `50d0713`. With C9 traced and the monitor running
  beside tracelogger, none of C9's 32 DENIED lines had a matching secpolev event, and the counts differ (simd 32
  motor + 1 ctl; events 1 + 0). E8b = FAIL beside it, by `match` and `counts` (F-Q5b-1). R311's added rule does not
  apply (`init rc=0` in both).
- **Scope:** two boots of block B's scratch lab-profile images (`~/s02-scratch/q5b/runs/e8a-20261201T163625Z`,
  `e8b-20261201T164044Z`). The owner built them at `ec84d47` from `e8_monitor.c` and `e8_lab_test.c` (the
  `ebde21b` blobs), `e8q5_autorun.sh` (`50d0713`) and the SDP's `libsecpolev.so.1` (`026671f4...`), with the scratch
  policy copy `fe7059d7...`. Row C9 only is judged. One run per image.
- **Assumptions:**
  - in emulation: QEMU 8.2.2, `-accel tcg -cpu max -smp 2 -m 1G`, the lab's QEMU line with the run folder's paths
    (`records-q5b/<boot>/run.txt`), a WSL2 host whose wall clock moved several times after its boot, perhaps
    during the block (section 2);
  - the lab profile, `--secpol=secure` (the trial's and both images' mkqnximage arguments, `build_enforcing`);
  - the scratch policy copy: the lab policy unchanged, then the type `e8mon_t`, then part A (learned) and the attach
    (from the docs), never the lab's file (R314, R322);
  - the monitor started by `on -T e8mon_t` from the Q5 autorun before lab_test, at priority 10 (`E8MON start ...
    prio=10`);
  - the SDP's qcc with gcc 12.2.0 and the lab's flags (`records-q5b/build-q5b.txt`);
  - QNX SDP 8.0 (`uname -a`: `QNX noname 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64`, excerpt line 25).
- **UNVERIFIED:** the cause of F-Q5b-1; the cause of F-Q5b-2; whether the attach alone was the missing rule
  (F-Q5b-3); the monitor's own type (Q-Q5-6's limit); whether one more run of either image gives the same events.

## 6. Records (`records_q5b.py`)
Command: `python3 -I -B docs/evidence/S-02/e8q5/records_q5b.py > docs/evidence/S-02/e8q5/records-q5b.txt` (exit 0).
It is block A's `records_q5.py` with block B's two boots, files and output folder. The `diff -U0` changes only names,
paths and the boot list. It copies into `records-q5b/`, byte for byte:
- each boot's `run.txt`, `qemu-line.txt`, `ref-qemu.txt` and `qemu-word-diff.txt`;
- the build record and the clone's deploy manifest;
- the nine step logs that are not empty, four of them with the home folder written as `~`;
- the block's log and guard line.

It writes each boot's `serial-excerpt.txt` (827399 and 835687 bytes): every line outside the od dumps and the
kernel-trace dump, numbered as in the log. Each dump becomes one line naming its range: 26 od dumps per boot, and
e8a's C9 kernel-trace dump, lines 98596-363878. It found 0 serial lines naming a shadow user, and no text in a field
2's form in any of the 23 files it wrote. No serial log, image, `.kev` or binary is committed (card scope 3). Their
SHA-256 and sizes are in `records-q5b/<boot>/run.txt` and `records-q5b/build-q5b.txt`.

## 7. No shadow field 2 in this folder
`python3 -I -B docs/evidence/S-02/e8q5/nofield2_q5b.py docs/evidence/S-02/e8q5 > docs/evidence/S-02/e8q5/nofield2-e8q5b.txt`
then the same with block A's `nofield2_q5a.py` into `nofield2-e8q5a-again.txt` (each exit 0). Both ran after every
other file here was in its final form; the second also read the first's record (the file counts are in the records).
Each ends PASS (4 of 4 pairs). So no field 2 of block B's 8 shadow files, nor of block A's 6, is in any file of this folder.

## 8. Files (this record; block A's files are unchanged)
| File | What it is |
|---|---|
| `next-57.txt` | NEXT 57, verbatim (R317 item 3) |
| `e8q5b.md` | this note |
| `readcheck_q5b.py`, `readcheck-q5b.txt` | step 1's read checks and their record (54 checks) |
| `boots-q5b.txt` | the journal's boot list (data: the kernel boot the block ran under) |
| `nofield2_q5b.py` | runs `q3b/nofield2.py` for block B's 4 pairs of shadow files |
| `nofield2-e8q5b.txt`, `nofield2-e8q5a-again.txt` | no field 2 of either block's shadow files in this folder |
| `readout.txt` | E8's readout record, at `--rev 50d0713` |
| `facts_q5b.py`, `facts-q5b.txt` | the data of section 4 and its record |
| `records_q5b.py`, `records-q5b.txt`, `records-q5b/` | the records copy, its record, and the 23 files it wrote |

Every file's SHA-256: `docs/evidence/S-02/e8q5b-files.sha256`.
