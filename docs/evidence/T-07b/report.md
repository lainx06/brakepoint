## T-07b report

Card T-07b (`docs/tasks/T-07b.md`: R327, R328, R332, R334, R340-R348). Builder: Opus 5.5 / xhigh, several sessions
from NEXT 64 to NEXT 82 (compactions below). Not pushed. The builder ran no image build and no QEMU: every boot below
is the owner's, by `bash <build script> HEAD && tools/loop/run-block.sh <block>` at the commit named. Every result in
this card is from a run in emulation, under the assumptions listed below.

| Step | Exit code | Result |
|---|---|---|
| Plan (NEXT 64, 65) | suite 0 | `f132f8f`; accepted with R332 (the card corrected on two facts: F-2, and F-4/F-5) |
| Stop 1a (NEXT 66) | suite 0 (runs 1, 2) | `4b6d591`: block A's build, block and read-stop tool; R334's launcher order |
| The owner's block A at `4b6d591` | 1 | stopped before QEMU: no `a2_sdp=PASS` line (a fault of my build script) |
| Stop 1a fix (NEXT 69) | suite 0 | `aba501d`: `a2_sdp=PASS` on a line of its own |
| The owner's block A run 1 at `aba501d` | booted | `e3_rows` refused `f0.scn` (its name check refused the dot), no HAM: data only |
| Stop 1a second fix (NEXT 71) | suite 0 | `fabd48b`: `scn_ok`; F-1 reported, not fixed |
| The owner's block A run 2 at `fabd48b` | booted | a learning row: the launcher refused type `default__ham__run` (read stop S1) |
| Read stop (NEXT 72, 73) | run 1: 1 (F-P03-1); run 2: 0 | `dc1fccd`; accepted with R340 (policy part P1, log patterns, `complete`) |
| Stop 1b (NEXT 74) | suite 0 | `44cf489`; accepted with R341 |
| The owner's build of block B at `5399bc9` | 1 | the policy compile refused HAM's type switch (no image): R342 |
| Stop 1b fix (NEXT 75) | suite 0 | `9668eb2`: HAM's two motor statements, `ham_motor_open`; accepted with R343 |
| The owner's build and block B at `90e3e1f` | 0, 0 | one boot, rows e3a, e3b, e3c |
| E3 readout (NEXT 76) | suite 0 | `7741c4d`: `readcheck=PASS (54 checks)`, `E3=PASS rows=e3a,e3b,e3c`; R344 |
| Stop 2, the amendment (NEXT 77) | run 1: 1 (F-S2-1); run 2: 0 | `6c7f5c2`: the spec's new section; accepted with R345 |
| Stop 3 design (NEXT 78) | suite 0 | `c23095b`; accepted with R346 (A5 made stricter) |
| M1 (NEXT 79) | suite 0 | `3e72e29`: F8 in the grammar, the core and simd; red then green |
| M2 | suite 0 | `410b67b`: the runner's F8 steps, `ham_setup`, R333 F1's spawn checks; red then green |
| M3 | run 1: 2 (F-M3-4); run 2: 0 | `e5e22b8`: HAM in the image, the launcher, the policy part, the docs |
| Stop 3b (NEXT 80, 81) | run 1: 15 + 1 error (R347); runs 2, 3: 0 | `8628512`: the F8 block package; accepted with R348 |
| The owner's build and F8 block at `9a5e762` | 0, 0 | `trial=SAME`, two boots exit 0; run-time check PASS (728 execs) |
| F8 readout (NEXT 82 steps 1-2) | suite 0 | `b9f6467`: `readcheck=PASS (119 checks)`, `A5=PASS rows=f8a,f8b,f8c,f8t` |
| Close (NEXT 82 step 4) | suite: `close/suite-close.txt` | this commit: A6's path check, the baseline gate, this report |

Acceptance:
- A1 PASS: `python3 -I -B docs/evidence/T-07b/e3/readout.py --rev 9668eb2 --run
  ~/t07b-scratch/e3b/runs/e3-20261202T225251Z` ->
  R328 item 1's four facts per row and `E3=PASS rows=e3a,e3b,e3c` last (`e3/run/readout.txt`, `script_at_rev=same`);
  its read checks `readcheck=PASS (54 checks)` (`e3/run/readcheck.txt`). Its tries: `readout_tries: 92 of 92 tries
  gave what they should` (`stop1b-fix/readout-tries.txt`), among them A1's three: a CLIENT line with another type
  (`seed_client_type_other`), a missing WRITER open (`seed_no_writer`) and no ACCEPT after N
  (`seed_no_accept_after_N`), each `E3=FAIL rows=e3b` as the rule says.
- A2 PASS: the staged `ham`, `hamctrl` and `libham.so.2` equal lines 51, 53 and 47 of
  `ham-install-20261201.txt`: for E3 (`e3/e3.md` section 4) and for the F8 block (`stop3/run/readcheck.txt` lines
  16-20: `a2_manifest=PASS`, each `stage=equal`; and each boot's dump of the three files equal to its line).
- A3 PASS: `/usr/bin/python3 -I -B docs/evidence/T-07b/stop2/a3_check.py --spec docs/spec-v1.md` -> `a3=PASS (6
  items: 1 2 3 4 5 6)` (`stop2/a3-check.txt`; its seeds `a3_seed=PASS (15 cases)`, `stop2/a3-seed.txt`; R345 read it
  at `6c7f5c2`); the same command with `stop2/quote_check.py` -> `quote_check=PASS (16 quotes, 0 not found)`
  (`stop2/quote-check.txt`; its planted seed `quote_check=FAIL (16 quotes, 1 not found)`, `stop2/quote-seed.txt`).
- A4 PASS: `f8_at_tick`'s bounds and F8 in a v4 file (`tests/host/test_t07_grammar.py`, 18 F8 cases; red
  `FAILED (failures=21)`, green `OK`: `m1/red-test_t07_grammar.txt`, `m1/green-test_t07_grammar.txt`), F8's replay and
  simd checks (`tests/host/test_t07b_f8.py`: red `FAILED (failures=25)`, green `OK`), F8 with F2 or F3 and F8 in a v4
  file refused by the runner's own reader with exit 2 (`tests/host/test_run_faults.py`'s `TestF8Key`, `TestF8Alone`:
  red, the harness does not build, `FAILED (errors=1)`; green `Ran 9 tests`, `OK`: `m2/red-test_run_faults.txt`,
  `m2/green-test_run_faults.txt`). On the target the same two refusals ended their rows with runner exit 2
  (`stop3/run/data.txt`, rows f8x2 and f8v4).
- A5 PASS: `python3 -I -B docs/evidence/T-07b/stop3/readout.py --rev 8628512 --run
  ~/t07b-scratch/stop3/runs/t07bn-20261203T191251Z --run ~/t07b-scratch/stop3/runs/t07bt-20261203T191421Z` ->
  `inputs=OK (0 problems)`, `conf=1` (the committed `target/image/ham.conf` `2dd4595d…` equal in the manifest, in each
  boot's dump, in each HAMSTART line and in each F8 row's HAM line), and `A5=PASS rows=f8a,f8b,f8c,f8t`, `exit=0`
  (`stop3/run/readout.txt`; the readout unchanged since `8628512`, `script_at_rev=same`). Per row, from that file:

  | Row | N | (a) restarted, new pid | (b) uid, gid, type | (c) WRITER tick | (d) first ACCEPT c | c − N | `R_regain` | margin |
  |---|---|---|---|---|---|---|---|---|
  | f8a | 120 | 1019929 | 1000, 1000, `default__ctl` | 125 | 126 | 6 | 183 | 57 |
  | f8b | 150 | 1060889 | 1000, 1000, `default__ctl` | 155 | 156 | 6 | 228 | 72 |
  | f8c | 180 | 1105944 | 1000, 1000, `default__ctl` | 185 | 186 | 6 | 273 | 87 |
  | f8t (traced) | 150 | 802842 | 1000, 1000, `default__ctl` | 155 | 157 | 7 | 226 | 69 |

  Each row: `complete=1`, `ham_ran=1`, `ham_motor_open=0` (R342, R343), the killed controller's uid 1000, gid 1000
  and type `default__ctl`, 3 CLIENT lines, one launcher record, the new pid's parent HAM. c − N, `R_regain` and the
  margin are data, no verdict (K8 is T-12's).
- A6 PASS: `python3 -I -B docs/evidence/T-07b/a6_paths.py` -> `a6_paths=PASS (15 builder commits, 418 paths; 17 owner
  commits and 11 other cards' commits listed apart; base e7654e7, E3 7741c4d)` at `b9f6467` (`close/a6-paths.txt`),
  and this commit's staged paths `a6_paths_staged=PASS` (`close/a6-staged.txt`); its seeds `... --seeds` ->
  `seeds=PASS` (each of 21 refused kinds refused, the control passes, `--staged` both ways: `close/a6-seeds.txt`); the
  baseline gate at `fbc7860` by WORKFLOW's command -> `baseline gate: PASS (every row equal, every guarded file
  unchanged before and after the checker ran)`, `exit=0`, at `b9f6467` (`close/baseline-gate.txt`; this commit
  changes no guarded file: its paths are all under `docs/evidence/T-07b/`).
- A7 PASS: `make host-test` and `make hero-test` exit 0 before each commit to `b9f6467` (the `suite-*.txt` records;
  this commit's run is `close/suite-close.txt`, written after this report). Four first runs failed and were not
  committed on; each failure, its cause and the later runs are recorded (`suite-read.txt`,
  `suite-stop2.txt`, `suite-m3.txt`, `suite-stop3b.txt`).
- A8: this report.

Tests: before this commit `make host-test` and `make hero-test`, counts as printed in `close/suite-close.txt` (the
readout commit's: host 1670 PASS and every tools folder, hero 56 PASS, `suite-a5.txt`; this commit adds no test).

Tool versions and exact command lines (the F8 block; E3's are in `e3/e3.md` section 4): QNX SDP 8.0 (the guest's
`uname -a`: `QNX noname 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64`, `stop3/run/excerpt-t07bn.txt` line 26),
`ntox86_64-gcc (QNX8.0.0-rfe1c11236e8a392fdc575fe111bbc8aa4f10d82b-500) 12.2.0`, qcc sha256 `97beb779…`, the SDP's
GNU Make 4.4.1 `d22477d6…`, mkqnximage `39089b2b…`, dumpifs `990bd243…`, traceprinter `dfbda585…`; QEMU 8.2.2
(`Debian 1:8.2.2+ds-0ubuntu1.18`, sha256 `8a35ccba…`), `-accel tcg -cpu max -smp 2 -m 1G`, no `-icount`; host Linux
6.18.58.1-microsoft-standard-WSL2 x86_64; HAM GA8.0.2 without its GA8.0.6 dependencies (R327). The owner's command
`bash docs/evidence/T-07b/build-t07b.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-t07b.sh` at
`9a5e762`; qcc flags `-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -ffile-prefix-map=<repo>=.`;
mkqnximage's arguments as the build record's `mkqnximage_args_ref` line (`--cpu=2 --ram=1G`, the enforcing policy
`stage/policy.txt`, `--users=ctl_user`).

Hashes: build record `98839181bad2e4409c4da3be40d31f3445083e7bbd00453775bc6e47533d2492`; block `47b6b0a4…`, uses
`t07b-run.sh` `434459c1…`, build script `8bc92335…`; images (ifs) t07bn `86184821…`, t07bt `6049594f…` (11005340 bytes
each); staged binaries (`stop3/run/readcheck.txt`): f8_rows `ac56fae6…`, ham_launch `b0372c57…`, ham_setup
`8b56bfbd…`, hog `3469fa6f…`, lab_test `ac310fbd…`, reference `58a0639d…`, runner `f5d0c19e…`, simd `c0745dec…`, HAM's
`ham` `60867c28…`; `ham.conf` `2dd4595d…`; the policy `target/secpol/lab-policy.txt` at `9a5e762` `abb8fc5e…`; serial
logs t07bn `81c6c0ba…` (3889293 bytes), t07bt `0682894c…` (16810610 bytes); f8t's `.kev` `7d35a87e…` (4351307 bytes),
decoded twice, same, `8fec3a15…` (14820745 bytes). No image, `.kev`, raw serial log or decoded trace is committed.

Commit: this commit (not pushed); before it `b9f6467`, `8628512`, `e5e22b8`, `410b67b`, `3e72e29`, `c23095b`,
`6c7f5c2`, `7741c4d`, `9668eb2`, `44cf489`, `dc1fccd`, `fabd48b`, `aba501d`, `4b6d591`, `f132f8f`.

Model / effort used, and any escalation: Opus 5.5 throughout, at the effort each NEXT names (xhigh; a session cannot
read its own effort setting); no escalation. Compactions, all automatic (`python3 -I -B
docs/evidence/T-07b/close/compactions.py` -> `compactions=12 in 2026-12-01..2026-12-03`, `close/compactions.txt`; the
times are the transcripts' UTC; R339's re-read followed each, late after NEXT 80's third, as `stop-3b.md` says):
21:30:19Z (stop 1b, step 3), 22:19:16Z (stop 1b fix, step 3), 23:02:00Z (the E3 readout, step 3) on 2026-12-02;
00:04:51Z (stop 2, step 4), 00:46:46Z (stop 3's design, step 2), 01:40:33Z, 02:03:59Z and 02:41:08Z (NEXT 79 step 2, M1
to M3: `m1/m1.md` and `m2/m2.md` each name one, `m3/m3.md` says "twice in NEXT 79"; the transcript holds three),
15:25:12Z, 15:47:56Z and 16:23:03Z (NEXT 80 step 1, stop 3b; my first count said two, F-S3b-2), and 19:50:17Z (NEXT 82
step 4, after A6's records and the baseline gate's try, before this report; R339's re-read of `next-82.txt` `cfe1842e…`,
R344-R348 and the resume note followed) on 2026-12-03. None in NEXT 81. The plan's session (NEXT 64, 65): `stop-1a.md`
line 3 says it had two; no transcript of the card's days holds them (UNVERIFIED). The listing has no seed; its counts
per file equal `grep -c '"compact_boundary"'` over the same three files (5, 3, 4).

Assumptions every verdict and timing figure depends on (in emulation, Requirement 4.A): QEMU 8.2.2, TCG, `-cpu max`,
two virtual CPUs, 1 GiB, no `-icount`, no `sleep=`; the owner's PC (WSL2, Docker Desktop quit; other load
UNVERIFIED); the guest's tick of 10 ms and simd's tick numbers (c, c − N, `R_regain` and the margins are ticks, not
times); the enforcing policy (the lab's, with T-07b's part: R340's P1 and R342's two statements); HAM GA8.0.2 as
installed (R327), started once per boot by `ham_setup start` from the committed `ham.conf` (`rearm=no`); controller
`reference`; scenarios `stop3/scn/f8-*.scn` (M1's `f0.scn` with `contract_version=5` and `f8_at_tick`; evidence
files, never fixtures); boot t07bn untraced (rows f8a, f8b, f8c, the refusal rows f8x2 and f8v4, then lab_test's
M1-M5), boot t07bt traced (row f8t, `tracelogger` at priority 34).

Timing figures in this card, each under the list above: c − N 6, 6, 6, 7 ticks (F8) and 11, 6, 6 (E3); margins
`R_regain − c` 57, 72, 87, 69 ticks (F8) and 47, 72, 86 (E3); HAM's start `hamstart_ms` 83 (t07bn) and 92 (t07bt) (the
HAMSTART line's `ms=`: `ham_setup start` from its first step, hashing HAM's files, to that line, the guest's
`CLOCK_MONOTONIC`); `max_lateness_ns_N_to_c` 1339857, 1008538, 1064959 and 1152605 ns (the largest `wall_ns −
deadline_ns` of the CYCLE lines of ticks N to c, the guest's `CLOCK_MONOTONIC`; `readout.py` `max_late`); the boots'
wall times t07bn 19:12:51Z-19:14:21Z and t07bt 19:14:21Z-19:17:04Z (host UTC, each run folder's `run.txt`, hashed in
`stop3/run/readout.txt`). Clock steps on the host (F-CLK, R345): `timeout 10 dmesg | grep 'Time jumped backwards'` at
the close -> `count=16 of 503 kernel log lines` since the WSL boot (`close/clock-steps.txt`); whether any fell inside
the block is UNVERIFIED (the block's window is not mapped onto the kernel clock, `stop3/run/readcheck.txt` line 144).

Findings and rulings (each in the record named; R-numbers are the lead's, in `docs/tasks/T-07b.md`):
- R327 (HAM installed), R328 (E3's pass condition and F8's grammar, fixed before any run), R332 (the plan; HAM reads
  no configuration file, F-2: "the configuration file" is one our own set-up program reads; Q-L1 (a) HAM's `-s` with
  the lab's launcher; two blocks; `R_regain` is a tick), R333 F1 (every restricted spawn checks its setters), R334
  (the launcher: ids first, then the type).
- Plan facts F-1 to F-16 (`plan.md` section 1): among them F-10 (`default` cannot host HAM), F-12 (`/proc/<pid>/as`
  not readable in the lab image), F-16 (D2.8's two readings of `R_regain`, ruled by R332 Q-L5).
- Stop 1a fixes: the `a2_sdp=PASS` line (`stop-1a-fix.md`), the scenario-name check (`stop-1a-fix2.md`); F-1 there
  (`sscanf`'s widths cut an over-long token instead of refusing it): reported, not fixed; R344 carries "a lab reader
  refuses an over-long token" to stop 3.
- Read stop S1-S7 (`read-stop.md` section 6): S1, HAM's children start in `default__ham__run`, not `default__ham`;
  S3, the restarted controller is in HAM's process group and session 1; S6, two of HAM's threads at priority 253.
  R340: policy part P1, the log patterns, `complete`, 13 fixes; F-P03-1 (a suite test failed on tar's "time stamp ...
  in the future").
- R341 (stop 1b; readings 1 and 2 accepted), R342 (the owner's decision: HAM's two types hold the motor right they
  hand on, `ham_motor_open` per row, HAM must never use it), R343 (stop 1b fix; reading 4).
- R344: E3 is PASS in emulation; D10.1 (a) applies, F8 is in v1.0. R345: the amendment accepted; Q-S2-1 (`R_regain`
  the tick in D2.8 (a)'s FAIL and INCONCLUSIVE clauses), Q-S2-2 (a rule for checker-v8: a HAM-type open of the motor
  makes K3, K4 and K8 INCONCLUSIVE on that row), F-S2-1 and F-P03-1 joined as F-CLK (the WSL clock steps back).
- R346: the stop 3 design, Q-D1 to Q-D8, A5 made stricter. Findings F-M2-1 (`m2/m2.md`), F-M3-1 to F-M3-4
  (`m3/m3.md`).
- R347: unattended-upgrade replaced `/usr/bin/git`; the owner's new pin; F-GIT1 (the build refuses any git but the
  pinned file; for the README card and Gate B). R348: stop 3b accepted, block `47b6b0a4…` listed; F-S3b-1 (the
  runner's own F8 reader refuses a v4 file before simd starts: stricter than design (g)'s rc 4) accepted; F-S3b-2 to
  F-S3b-4 recorded.
- NEXT 82 (data, no new finding): on the target the runner's two refusals print `runner: <reason>` and a usage line
  (`stop3/run/data.txt`); `stop-3b.md` F-S3b-1 quotes the host harness's form of the same check, `REFUSED <reason>`
  (`tests/host/run_faults_host.c` lines 3-6). M1-M5 all INCONCLUSIVE `trace_malformed_line_3`, `TESTS total=5 pass=0
  fail=0 inconclusive=5` (R329 Q-L1, expected). The policy decision once per boot, `policy_enforced=1`.

UNVERIFIED (not run or not checked): anything outside emulation; F8 on any controller but `reference`, at other N,
other scenarios, one CPU, or under load; a second death of the restarted controller (HAM removes the condition after
one restart, `rearm=no`), HAM's own death; whether HAM's missing GA8.0.6 dependencies matter for a path not taken;
why c − N is 7 in f8t and 6 in the other F8 rows, and 11 in E3's e3a (data, not analysed); whether a host clock step
fell inside the block; the host's other load; "HAM never opened the motor" rests on simd's CLIENT and WRITER records
(no other record of the motor was read); the readout beyond its tries (182 of 182, `stop3/readout-tries.txt`) and
these two real boots; the read-check, excerpt and data scripts of NEXT 82 (`stop3/run/readcheck.py`, `excerpt.py`,
`data.py`) are E3's and T-07's forms with this block's facts and have no seed tries of their own (R317 item 4 asks
seeds of a read check that is new; I judged these not new, and say so here); whether tracelogger kept priority 34
after `exec` (as T-07, R330); the README's F8 text (R346 Q-D6: the README card's).

Deviations from the card and open questions: none beyond the rulings above. The card's "Don't" was amended by R342 for
exactly two policy statements. A6's script adds two checks the card's "Don't" list implies (the spec only appended
after E3's commit; the three format docs additions only), with seeds; they are stricter, never looser. The baseline
gate's record was made by running WORKFLOW's command line exactly as its `$` line shows (`bash --norc -c`, standard
error into the record), after a first try whose output was the same but whose command line also had `timeout` and
`2>&1` (`build/t07b/baseline-gate-try1.txt`, not committed).

Mistakes this round:
- Stop 1a: `build-e3a.sh` wrote `a2_sdp=PASS (...)` on one line while `e3a-run.sh` asked for the bare line with
  `grep -qx`; the owner's block A stopped before QEMU (fixed in `aba501d`). The compile try's run 1 failed
  `-Werror=format-truncation` (caught before the commit).
- Stop 1a: `e3_rows`' name check refused the dot of `f0.scn`; the owner's block A run 1 booted for nothing (fixed in
  `fabd48b`).
- The plan assumed the launcher starts in `default__ham` (S1) and that HAM's types need no plant right; block A run 2
  (a learning row) and the policy compile of block B's build (R342) showed both wrong before E3 ran.
- M2: the design listed the hog's type setter as a free line; it is a mutation anchor (F-M2-1). M3: three tests'
  expected values (F-M3-1 to F-M3-3) and suite run 1 (F-M3-4: the scratch repository's new `ham.conf` changed a count
  `test_git_guard` pins).
- Stop 3b (F-S3b-2): the readout tries' first draft had 14 of 154 not met (13 the tries' own faults, 1 the
  readout's); the block's comment gave a time from no record; my first count of the compactions was two, the
  transcript held three. F-S3b-4: `stop-3b.md` spelled A5 item 4's pattern; reworded, suite run 3.
- NEXT 82: `readcheck.py`'s first try failed reading `_lead/APPROVED.txt` from git (the file is the mirror's, not the
  repository's); it now checks R348's line in the committed card. I wrote "the scan then found nothing" before running
  that scan, then ran it at once (0 hits). A display-only command pasted `$HOME` into `sed`'s program text (T-01e's
  lesson); nothing it printed went into a record.

Lessons for CLAUDE.md (owner applies):
- A file only the mirror holds (`_lead/APPROVED.txt`) is not in git: a read check confirms it through the committed
  ruling that names its line, never through `git show` (T-07b NEXT 82).
- Count a session's compactions from its transcript (`grep -c compact_boundary`), never from memory (F-S3b-2).
- When a pinned host tool's hash stops matching, read apt's history first: an unattended upgrade can replace it
  between two runs (R347).
- QNX's policy compiler refuses a type switch by ability that would gain a right the switching type lacks: every type
  in a launcher chain that ends in the controller's type must already hold the controller's rights (R342).
- A child a QNX service spawns starts in the service's derived `run` type, not the service's own: take the types a
  policy names from a learning run (read stop S1).
- A check a target program makes on its input is tried on the committed inputs the block will give it, and a line
  another script matches whole (`grep -qx`) is tried with that script, before the owner's run (stop 1a's two fixes).

The owner's first step: `git fsck --full`, then re-run `python3 -I -B docs/evidence/T-07b/a6_paths.py` and the baseline
gate at `fbc7860` (WORKFLOW's command).
