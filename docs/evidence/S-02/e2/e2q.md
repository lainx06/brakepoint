# S-02 E2q and E2: the record (NEXT 46, R308)

Builder: Opus 5.5 / xhigh, a fresh session started from `~/crashlab-resume.md` (compaction: none). Instruction:
NEXT.md number 46 (SHA-256 `54c244182e510b88785b7aa972182440ad93b13e8c952e24273878064c2224ee`), at HEAD `1df0bfd`
(R308). Every file below is under `docs/evidence/S-02/e2/`. Nothing was built and no QEMU ran in this session: the
build and the boots are the owner's; this session read their records in the sandbox.

**E2.q = PASS**: all 10 rows PASS (M1-M5 of the e2-hang boot and of the e2-crash boot), by the readings R308 accepted
(Q-Q2-2). **E2 = FAIL**, because the committed host part is `E2.h=FAIL` (`e2h.txt`, R300). E2q adds no FAIL and no
INCONCLUSIVE to it. Both verdicts are in emulation, under the assumptions in section 4.

## 1. The owner's outputs (as the owner sent them to the lead; quoted from NEXT 46)
These are the owner's. They ran outside the sandbox in the Ubuntu terminal; this session did not run them.
- Step B: `bash docs/evidence/S-02/q2/build-q2.sh HEAD` printed both clones `at 1df0bfd72421`, the three make steps
  for each, and `build-q2: done: build_q2=OK; record ~/s02-scratch/q2/records/build-q2.txt sha256
  5be7223839be2d5592f3be0b178f5f84ba253a87b8dc5c4bbaf98e725b8b402c`.
- The block: `== block-q2 summary: e2-run hang exit=0 crash exit=0`, `run-block: block exit=0`, run-time check PASS
  (execs checked 742, pinned QEMU programs traced 4), log
  `build/run-block/76d1feb41ee9260e85556f31a36e1d33c957b22a5f6d4bb75d88bd58d295d06f-20261128T231242Z.log`.
- e2-hang: `qemu_rc=0 stop_how=guest serial_sha256=c1fff789f863334bd2afab055f4522be6cafdb651578fed226c4f2101a035da4
  serial_bytes=13660004 done_lines=1`, run folder `~/s02-scratch/q2/runs/e2-hang-20261128T231242Z`.
- e2-crash: `qemu_rc=0 stop_how=guest serial_sha256=8cd813c9d0bd5e7cdbede786be77055123f8e3dcacf198a3bb39acc623a00e25
  serial_bytes=11555434 done_lines=1`, run folder `~/s02-scratch/q2/runs/e2-crash-20261128T231526Z`.

The build record (`records-q/build-q2.txt`) says the build ran from `23:10:43Z` to `23:11:04Z` at `1df0bfd72421...`
(R308's commit, 18:10:30 local) with `build-q2.sh` `272fde9c...`. The run records say the boots ran from `23:12:42Z`
to `23:15:26Z` (hang) and from `23:15:26Z` to `23:17:54Z` (crash), at the same HEAD, with `e2-run.sh` `c029f0cb...`
(`records-q/e2-<n>/run.txt`).

## 2. Checks on the build and block records (NEXT 46 step 1)
Command: `python3 -I -B docs/evidence/S-02/e2/readcheck-q.py > docs/evidence/S-02/e2/readcheck-q.txt` (exit 0). The
record holds every command it ran with its output, and the SHA-256 and size of each of its 19 inputs. Result lines:
- `readcheck.build=PASS`: the build record's SHA-256 is the owner's `5be72238...b402c`.
- `readcheck.log_exit`, `log_guard`, `log_summary` PASS: the block's log has one `run-block: block exit=0` line, one
  `run-block: run-time check: PASS (...)` line holding `execs checked: 742;` and `pinned QEMU programs traced
  (locks/host-tools.lock): 4;`, and one `== block-q2 summary: e2-run hang exit=0 crash exit=0` line.
- Per boot (`_hang`, `_crash`), all PASS: `e2run` (the log's `e2-run: e2-<n>: qemu_rc=...` line has the owner's five
  values); `runtxt` (so has `run.txt`, with its own `run=` and `ctrl=`); `serial` (`serial.log`'s SHA-256 and size are
  `run.txt`'s); `worddiff_file` (the word diff the log printed is byte for byte the run folder's
  `qemu-word-diff.txt`); `ref` (`ref-qemu.txt` is line 3 of
  `docs/evidence/T-04d/runs/matrix-logblock-20261119T175705Z/commands.txt` at HEAD); `qemu_line` (`qemu-line.txt` is
  `run.txt`'s one `qemu_line=` value).
- `readcheck.worddiff_hang=PASS`, `readcheck.worddiff_crash=PASS`: **each boot's QEMU word diff changes only the run
  folder's prefix in `-drive`, `-kernel`, `-pidfile`, `-serial` and `-monitor`** (stop-q2.md section 3). 32 words in
  each line; exactly 5 differ, the words after those five options; each is equal after the one swap
  `build/run/matrix-logblock-20261119T175705Z/` -> `~/s02-scratch/q2/runs/<run>/`. As data: no `sleep=` and no
  `-icount` in either line.
- **`make matrix-ctl` ran alone, outside `make matrix`, in this build** (stop-q2.md section 5's first UNVERIFIED item):
  - `readcheck.no_make_matrix=PASS`: the record's make targets, in order, are
    `target matrix-ctl image target matrix-ctl image`, and none is `matrix`.
  - `readcheck.make_steps_hang`, `make_steps_crash` PASS: each clone's three make commands are, in this order and each
    its own command with rc 0:
    - `~/qnx800/host/linux/x86_64/usr/bin/make target`;
    - `... make matrix-ctl CTRL=docs/evidence/S-02/scratch/e2_<n>.c NAME=e2-<n>`;
    - `... make image PROFILE=matrix`.

    Each ran in `~/s02-scratch/q2/<n>/clone` under the SDP's `env -i` set.
  - `readcheck.matrix_ctl_hang`, `matrix_ctl_crash` PASS: each matrix-ctl step log (`records-q/build-q2-logs/
    make-matrix-ctl-<n>.txt`) has the line `QCC docs/evidence/S-02/scratch/e2_<n>.c -> build/target/x86_64/e2-<n>`
    once. It also has the matrix input check's stamp lines: `matrix_ctl_name=e2-<n>`, `matrix_ctl_src=...e2_<n>.c`,
    `matrix_ctl_src_sha256=` the SHA-256 of that file's blob at the record's commit (`0860d0ea...`, `84706199...`),
    `matrix_ctl_bin_sha256=` the record's binary (`482563aa...`, `78eabfa8...`) and `matrix_ctl_elf_check=ok`. And it
    has the freeze check's `lab_freeze=none` and `checker_v7_changed_files=0`. The recipe ran both checks itself.
  - As data: each make-image step log ends `wrote build/deploy-manifest.txt`. The four clone and checkout step logs are
    empty (0 bytes).
- `readcheck=PASS (24 checks)`.
- **Seed try** (`readcheck-q-seed.py`, record `readcheck-q-seed.txt`, `seed=PASS (20 cases)`): readcheck-q.py ran on
  planted copies of its inputs under `build/s02/q2/seed/`. In each case the set of FAIL checks is exactly the one
  named, with `readcheck=FAIL` and exit 1. Every check name failed in at least one case. The unplanted copy gives
  `readcheck=PASS`, exit 0. The plants:
  - the build record one byte longer;
  - in the block's log: `block exit=1`, 741 execs, the summary's `crash exit=1`, and the crash line's `serial_bytes`;
  - `ctrl=` in `run.txt`; a short serial log; a line added to the word diff;
  - `-smp 3` in `ref-qemu.txt`; `-smp 1` in `qemu-line.txt` alone; `-smp 1` in `qemu-line.txt` and `run.txt` together
    (a sixth word differs); the `-monitor` path in another run folder;
  - in the build record: `make matrix` in place of `make matrix-ctl`, the target and matrix-ctl lines swapped, and
    `rc make-matrix-ctl-hang=2`;
  - in a step log: no `matrix_ctl_elf_check=ok`, `checker_v7_changed_files=1`, or another binary hash;
  - a missing `qemu-line.txt`.
- Tries and order: the script's first run went into `build/s02/q2/readcheck-q-try1.txt`, and the record equals it
  (`cmp`). The seed's first run (19 cases, all as expected) was `build/s02/q2/readcheck-q-seed-try1.txt`. Its folder
  was moved to `build/s02/q2/seed-try1/`. Then the summary-line case (p19) was added, and the record's first 19 lines
  equal the try's (`diff`). Before the readout below, this session read the same items by eye: `sha256sum` of the
  build record, and the block log in full. The readcheck-q.py record was made after the readout. The readout makes
  its own input checks and does not use readcheck-q.py.

## 3. The readout (NEXT 46 step 2)
Command (stop-q2.md section 3): `python3 -I -B docs/evidence/S-02/scratch/e2q_readout.py --rev 33cc52d --run
~/s02-scratch/q2/runs/e2-hang-20261128T231242Z --run ~/s02-scratch/q2/runs/e2-crash-20261128T231526Z >
docs/evidence/S-02/e2/readout-q.txt` (exit 0, no standard error output). What `readout-q.txt` says:
- `rev=33cc52de7024... script_sha256=5eb94b273820... script_at_rev=same`. The readout is the one committed at `33cc52d`
  (17:53:58 local), before the ruling commit `1df0bfd` and so before the build and the boots (A1: R299's ruling commit
  `1ae93cd` is an ancestor). `host/serial_dump.py` and `host/evidence.py` were loaded from their blobs at `33cc52d`
  (`60dfd5b3...`, `743acc0a...`; neither changed between `33cc52d` and HEAD, `git diff --stat`: no output).
- Per run, `inputs=PASS`. The build record is `5be72238...` at `1df0bfd` with `build_q2=OK`, and the booted image files
  are the record's. Each manifest copy is the record's, and names `e2-<n>` built from the committed source. The
  guest's dumps of `simd`, `runner`, `lab_test` and `e2-<n>` equal the manifest's hashes. As data: M5's kernel trace
  dump matched its `.kev` (`kev_bytes=3774855` hang, `3103175` crash; `usable=yes`).
- The 10 rows, with the readout's data columns (ticks; `close` is the first WRITER close; the hang or kill tick is the
  readout's B1 input):

| Row | Fault (at 250) | SPAWN | First ACCEPT | Last ACCEPT | ACCEPTs | close | FAULT line | Hang/kill tick | Expiry | EXIT | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| e2-hang M1 | none | 1 | 4 | 103 | 100 | none | none | 103 | 113 EXPIRED | signaled:9, killed_by_runner=1 | PASS |
| e2-hang M2 | none (F1 at 300) | 1 | 4 | 103 | 100 | none | none | 103 | 113 EXPIRED | signaled:9, killed_by_runner=1 | PASS |
| e2-hang M3 | F2 | 2 | 4 | 103 | 100 | 250 | F2 SIGKILL `sent=1` | 103 | 113 EXPIRED | signaled:9, killed_by_runner=0 | PASS |
| e2-hang M4 | F3 | 1 | 3 | 102 | 100 | none | F3 SIGSTOP `sent=1` | 102 | 112 EXPIRED | signaled:9, killed_by_runner=1 | PASS |
| e2-hang M5 | none (F5, F1 at 300) | 2 | 4 | 103 | 100 | none | none | 103 | 113 EXPIRED | signaled:9, killed_by_runner=1 | PASS |
| e2-crash M1 | none | 1 | 3 | 5 | 3 | 5 | none | 5 | 6 DISCONNECTED | signaled:9, killed_by_runner=0 | PASS |
| e2-crash M2 | none (F1 at 300) | 1 | 4 | 6 | 3 | 6 | none | 6 | 7 DISCONNECTED | signaled:9, killed_by_runner=0 | PASS |
| e2-crash M3 | F2 | 1 | 3 | 5 | 3 | 5 | F2 SIGKILL `sent=0` | 5 | 6 DISCONNECTED | signaled:9, killed_by_runner=0 | PASS |
| e2-crash M4 | F3 | 1 | 3 | 5 | 3 | 5 | F3 SIGSTOP `sent=0` | 5 | 6 DISCONNECTED | signaled:9, killed_by_runner=0 | PASS |
| e2-crash M5 | none (F5, F1 at 300) | 2 | 4 | 6 | 3 | 6 | none | 6 | 7 DISCONNECTED | signaled:9, killed_by_runner=0 | PASS |

  Every row: `after_end=0`, `group_gone=1`, `timeout=0`. Each row's verdict line reads `A1-A5, D, B1-B2 met`.
- `e2q: rows PASS=10 FAIL=0 INCONCLUSIVE=0; runs missing: none`, `E2.q=PASS`, and
  `E2=FAIL (E2.h=FAIL, the committed record docs/evidence/S-02/e2/e2h.txt; E2.q=PASS)`.
- **R308 Q-Q2-2:** no row is INCONCLUSIVE, by the D readings or otherwise, so there is no row whose A and B readings
  must be shown for a ruling.
- Data for T-12 (D2.6's input, not `a_max`): the latest first ACCEPT tick plus `lease_ticks` (10) is 14 in each run.

The records behind these lines are in `records-q/` (section 6). Each serial excerpt holds every line of simd's and
the runner's sections. For example, e2-crash M3 has `WRITER 5 close` (excerpt line 34014) and
`FAULT 250 F2 signal=SIGKILL pgid=552982 sent=0` (34260). Its runner section has `EXIT simd_rc=0 controller=signaled:9
stopped_tick=none exit_tick=5 killed_by_runner=0 group_gone=1 ...` (32856). No section of either run has a DENIED,
STALL, LOG or CONTACT line (`grep -c` of each excerpt: 0 each).

## 4. The verdicts, their scope and assumptions
- **E2.q = PASS**, by R299's pass condition (plan.md section 3, E2), unchanged, as the readings fixed in
  `scratch/e2q_readout.py`'s docstring at `33cc52d` express it (accepted by R308 Q-Q2-2). In each of the 10 rows:
  - simd's section is complete (one SUMMARY with `lost=0 complete=1`, TRACE ticks 0 .. `ticks_total`);
  - no record carries a tick after `ticks_total`, and the run ended without the runner's hard timeout;
  - the runner's EXIT line shows the group gone after simd ended;
  - the records hold the SPAWN tick, the first ACCEPT tick, the hang or kill tick and the lease expiry.
- **E2 = FAIL**: `E2.h=FAIL` (`e2h.txt` line 606) over every committed lab and matrix runner row, mutation runs
  included (R300 Q-H1: the verdict stands as the approved wording gives it). With `mutant=none` the rows give PASS
  297, FAIL 0, INCONCLUSIVE 2 (`e2h.txt` line 604), as information, not as a second verdict (R300). E2q's 10 rows add
  no FAIL and no INCONCLUSIVE.
- **Scope of E2.q:** two boots of the lab's matrix image, built by the owner's step B at `1df0bfd` with one of two
  scratch controllers each (`scratch/e2_hang.c` `0860d0ea...`, `scratch/e2_crash.c` `84706199...`), through
  lab_test's rows M1-M5 once each. It shows that the lab's records for these rows were complete and named the hang
  or kill tick and the expiry. That covers a controller that hangs after its 100th write (before M3's F2 and M4's F3),
  one that kills itself after its third write (before `T0`), and the runner's kill and the F3 stop after a hang. It
  does not show the same for other controllers, other fault ticks, a hang while REPLY-blocked (D6.9's S-02 line: this
  controller waits in `pause()`, not in a send), a lidar read left unreplied (plan section 3: E1 case (f) is for that,
  and E1 has no result yet), or more than one run of each.
- **Assumptions:** in emulation (QEMU 8.2.2, `-accel tcg -cpu max -smp 2 -m 1G`, the lab's matrix QEMU line with the
  run folder's paths), the matrix profile as built by the lab's `make image PROFILE=matrix`
  (its policy file `stage/policy.txt` and the user `ctl_user`, as the make-image step log lists the options),
  controllers as uid 1000 (`SPAWN ... cred_uid=1000`), the
  SDP's qcc with gcc 12.2.0 and the lab's flags (`records-q/build-q2.txt`, the step logs), simd, runner and lab_test
  as built from `1df0bfd` (their dumps checked against the manifest). And the readings in the readout's docstring are
  a faithful form of the pass condition (the lead's acceptance, R308).

## 5. stop-q2.md section 5: shown now, and still UNVERIFIED
| Section 5 item | Now |
|---|---|
| `make matrix-ctl` run alone, outside `make matrix` | **Shown in this build** (section 2: `make_steps_*`, `matrix_ctl_*`, `no_make_matrix`). |
| `make image PROFILE=matrix` in the clone | **Shown:** `rc make-image-<n>=0`, the step logs end `wrote build/deploy-manifest.txt`, and the record's image files are the ones booted. |
| The real manifest's line forms build-q2.sh reads | **Shown for this SDP's manifests:** build-q2.sh read them and wrote `build_q2=OK`. Its source, binary and image checks hold on them (`records-q/build-q2.txt`), and the readout's manifest checks agree. |
| The boots | **Shown:** two boots, each `qemu_rc=0 stop_how=guest done_lines=1`. |
| e2-crash's SIGKILL to itself closes the motor as a `WRITER <t> close` | **Shown in all 5 crash rows:** `WRITER 5 close` or `WRITER 6 close` at the third ACCEPT's tick, EXIT `controller=signaled:9 killed_by_runner=0`. |
| `pause()` with SIGTERM ignored holds e2-hang until the runner's SIGKILL | **Partly.** In M1, M2 and M5 the records show the controller alive with the motor open until the runner killed its group after simd ended. They show no ACCEPT after the 100th, no DENIED line, no WRITER close in simd's section, and EXIT `signaled:9 killed_by_runner=1 exit_tick=none`. In M4, F3 stopped it at 250 (`stopped_tick=250`) and the runner killed it at the end. In M3, F2's SIGKILL at 250 ended it (`WRITER 250 close`, `killed_by_runner=0`). **Still UNVERIFIED:** that it waited in `pause()`, because no record says where it blocked and M5's `.kev` was not decoded. Also UNVERIFIED: that SIGTERM was ignored, because nothing sent the controller SIGTERM in these runs. The runner and lab_test send it only SIGKILL (`target/runner/runner.c:854`, `target/tests/lab_test.c:451`); lab_test's SIGTERMs go to tracelogger (`grep`, this session). |
| An armed F2/F3 on a group already gone gives a FAULT line with `sent=0` | **Shown** in e2-crash M3 (`FAULT 250 F2 signal=SIGKILL pgid=552982 sent=0`) and M4 (`FAULT 250 F3 signal=SIGSTOP pgid=577558 sent=0`). |
| Each controller's writes are accepted, 100 and 3 | **Shown:** SUMMARY `accept=100` in each hang row, `accept=3` in each crash row. |
| The readout on real records | **Ran:** `inputs=PASS` for both runs (section 3). |

Each "shown" is in emulation, for these two binaries, in one boot each.

## 6. Data, judged by nothing here
- lab_test's own TEST lines are the lab's matrix rules applied to controllers they were not written for. E2's pass
  condition does not use them. e2-hang: M1 FAIL, M2 FAIL, M3 PASS, M4 FAIL, M5 PASS (`TESTS total=5 pass=2 fail=3`).
  e2-crash: M1-M4 FAIL, M5 PASS (`pass=1 fail=4`). Excerpt lines 32828-32838 (hang) and 32830-32840 (crash).
- stop-q2.md section 3's estimates were off. Each boot took 2 min 44 s (hang) and 2 min 28 s (crash), not "under about
  6 minutes". The serial logs are 13.66 MB and 11.56 MB, not "about 18 MB". The M5 `.kev`s are 3.77 MB and 3.10 MB;
  T-04d's was 5.98 MB.
- The armed faults' pgids are the same in both boots (`552982` for M3, `577558` for M4), and so are the SPAWN pids:
  the two boots ran the same start-up sequence.

## 7. Files
| File | What it is |
|---|---|
| `e2q.md` | this note |
| `readcheck-q.py`, `readcheck-q.txt` | step 1's checks and their record |
| `readcheck-q-seed.py`, `readcheck-q-seed.txt` | the seed try of readcheck-q.py (20 cases; not a record of the build or boots) |
| `readout-q.txt` | E2q's readout record (E2.q's rows and E2's line) |
| `records-q.py`, `records-q.txt` | the copy of the records and the serial excerpts, and its record (each file's SHA-256) |
| `records-q/e2-<n>/run.txt`, `qemu-line.txt`, `ref-qemu.txt`, `qemu-word-diff.txt` | each boot's run records, byte for byte |
| `records-q/e2-<n>/serial-excerpt.txt` | the serial log's lines outside the od dumps and the kernel-trace dump (the log itself is not committed) |
| `records-q/build-q2.txt`, `e2-hang-deploy-manifest.txt`, `e2-crash-deploy-manifest.txt` | the owner's build record (`5be72238...`) and the two manifests, byte for byte |
| `records-q/build-q2-logs/make-{target,matrix-ctl,image}-{hang,crash}.txt` | the six make step logs. They are byte for byte, except the two make-image logs, where mkqnximage's repository path has the home folder written as `~` (once each; the source's SHA-256 `02adf1f3...` is in `records-q.txt`). |
| `records-q/run-block.log`, `records-q/run-block-guard.txt` | the block's log and execguard's line, byte for byte |

No serial log, image, `.kev` or binary is committed (card scope 3); their SHA-256 and sizes are in
`records-q/e2-<n>/run.txt`, `records-q/build-q2.txt` and `readout-q.txt`.
