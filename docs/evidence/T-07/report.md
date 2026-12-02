## T-07 report

Card T-07 (`docs/tasks/T-07.md`, R326, R329, R330). Builder: Opus 5.5 / xhigh, one session from NEXT 61 to NEXT 63;
compaction: none. Not pushed. The owner's build and block ran at `ed099a0`; this session ran no build and no QEMU.

| Step | Exit code | Result |
|---|---|---|
| Plan (NEXT 61) | suite 0 | `d1e5b78`; accepted with R329 |
| M1 scopes 1, 2 (NEXT 62) | suite 0 | `52110a2`: LAUNCH and CYCLE, opt-in in the core; red 87 failures + 45 errors, then green |
| M2 scopes 3, 4, 6 | suite 0 | `1a0c8c1`: the v5 grammar, F6 (held reads), D7.2's runner refusals; red then green |
| M3 scope 5 | run 1: 2 (5 build-chain failures); run 2: 0 | `435a511`: the hog; run 1's failures recorded and fixed (`m3/m3.md`) |
| Stop 1 | suite 0 | `38e0af8`: build, block, readout; accepted with R330 |
| The owner's build and block | 0, 0 | `trial=SAME`, `build_t07=OK`; three boots exit 0; run-time check PASS (2784 execs) |
| Read checks and readout (NEXT 63) | 0, 0 | `e788aa5`: `readcheck=PASS (44 checks)`; `F7.m2=KEPT readable=4 withheld=0` |
| Close | suite 0 | this commit: F7's wording, A7's script, the baseline gate, this report |

Acceptance:
- A1 PASS: `python3 -I -B docs/evidence/T-07/readout.py --rev 38e0af8 --work build/t07/readout-1 --run
  ~/t07-scratch/stop1/runs/t07n-20261202T000504Z --run .../t07t1-20261202T000711Z --run .../t07t2-20261202T001724Z`
  -> 20 of 20 `records=PASS` (`readout/readout.txt`); its seeds (a CYCLE line missing, two fields swapped, a second
  LAUNCH, `contract=4` on a v5 row) each FAIL (`stop1/readout-tries.txt`, `tries=PASS`).
- A2 PASS: `tests/host/test_t07_grammar.py` (105 boundary cases through simd's parser: 33 accepted, 72 refused, each
  with its reason word) and `tests/host/test_run_faults.py` (the runner refuses F2 with F3, a fault given twice and F7
  declared twice, exit 2, before the run), red then green (`m2/red-*.txt`, `m2/green-*.txt`).
- A3 PASS: every committed run's identity test and the layout tests unchanged in their expected outputs and passing
  (`make host-test`, `close/suite-close*.txt`); `python3 -I -B docs/evidence/T-07/a7_paths.py` -> `a3=PASS
  (docs/device-contract.md since 143d156: 26 added, 0 removed)` at `e788aa5` (`close/a7.txt`); this commit adds
  7 more lines and removes none (`git diff --numstat HEAD -- docs/device-contract.md` before it: `7 0`).
- A4 PASS: `readout.txt`, 5 F6 sections: replay `SAME` (host C core), FAULT lines `PASS`, variant a's `rep_tick`
  constant (`frozen=PASS`, 2 rows); the traced F6b row: `reference`'s control thread REPLY-blocked on simd for
  997.094 ms inside the window, 0 dropped buffers. The Python model's column is `n/a(log)` (these accept logs hold LOG
  lines, which the model does not take).
- A5 PASS: `readout.txt`, 10 F7 rows `fault=PASS hog=PASS` (the FAULT F7 line at 200 with the scenario's priority and
  threads; the hog's record: the asked priority, `SCHED_FIFO`, uid/gid 1001, `default__hog`, agreeing with the
  runner's HOG line; start within one tick of 200, stop within one of 350; f7p50t2 by R329 Q-L3, `stop_by=wall`).
- A6 PASS: `readout.txt`'s last line `F7.m2=KEPT readable=4 withheld=0`; its mutants (a READY interval under 10 ms ->
  NOT_KEPT, a dropped buffer -> withheld/OPEN, a late cycle of 5,000,001 ns -> withheld/OPEN) each change the line as
  the rule says (`stop1/readout-tries.txt`).
- A7 PASS: `python3 -I -B docs/evidence/T-07/a7_paths.py` -> `a7=PASS (6 builder commits, 140 paths)` (to `e788aa5`), and
  this commit's staged paths `a7_staged=PASS` (`close/a7-staged.txt`); seeds
  `python3 -I -B docs/evidence/T-07/a7_paths.py --seeds` -> `seeds=PASS` (each of 15 refused kinds refused; the
  control passes; a changed v4 contract line fails A3) (`close/a7.txt`, `close/a7-seeds.txt`); the baseline gate at
  `fbc7860` by WORKFLOW's command -> `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)`,
  `exit=0`, at `e788aa5` (`close/baseline-gate.txt`; this commit changes no guarded file).
- A8 PASS: `make host-test` and `make hero-test` exit 0 before each commit (the `suite-*.txt` records; M3's first run
  failed and was not committed on); each new refusal and fix red then green (`m1/`, `m2/`, `m3/`).
- A9: this report.

Tests: before the close commit `make host-test` and `make hero-test`, counts as printed in `close/suite-close.txt`
(the readout commit's: host 1628 PASS and every tools folder, hero 56 PASS; this commit adds no test).

Tool versions and exact command lines: QNX SDP 8.0 (`ntox86_64-gcc (QNX8.0.0-rfe1c11236e8...-500) 12.2.0`, qcc sha256
`97beb779...`, SDP make GNU Make 4.4.1 `d22477d6...`, mkqnximage `39089b2b...`, dumpifs `990bd243...`, traceprinter
`dfbda585...`); QEMU 8.2.2 (`Debian 1:8.2.2+ds-0ubuntu1.18`, sha256 `8a35ccba...`), TCG, `-smp 2`, 1 GiB, no `-icount`;
host Linux 6.18.58.1-microsoft-standard-WSL2 x86_64; the owner's command `bash docs/evidence/T-07/build-t07.sh HEAD &&
tools/loop/run-block.sh docs/evidence/T-07/block-t07.sh` at `ed099a0`; qcc flags as the matrix manifest
(`-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror -ffile-prefix-map=<repo>=.`); mkqnximage's arguments as the
clone's manifest gives them (the build record's `mkqnximage_args_ref` line: `--cpu=2 --ram=1G`, the enforcing policy
`stage/policy.txt`, `--users=ctl_user`); the QEMU line
`stop1/qemu-word-diff.txt` (T-04d's matrix line with five paths changed).

Hashes: build record `48507ce061ba878819d95c6a3a933d8e997a8c85cca4d65b1421ebd95ae0728c`; block `32d4f18e...`, uses
`t07-run.sh` `107c6483...`; staged binaries (the clone's manifest): simd `3434e3a6...`, runner `11d804dc...`, lab_test
`2f2aa726...`, hog `3469fa6f...`, reference `58a0639d...`, t07_rows `0d924bed...`; images (ifs) t07n `dffd42f6...`,
t07t1 `2dc97061...`, t07t2 `406def67...`; serial logs, `.kev` files and decoded traces in `readout/readcheck.txt`.

Commit: this commit (not pushed); before it `e788aa5`, `38e0af8`, `435a511`, `1a0c8c1`, `52110a2`, `d1e5b78`.

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout; no escalation.

Assumptions every timing statement depends on (in emulation, Requirement 4.A): QEMU 8.2.2, TCG, two virtual CPUs,
1 GiB, no `-icount`, no `sleep=`; the owner's PC (WSL2, Docker Desktop quit; other load UNVERIFIED); the guest's
`CLOCK_MONOTONIC` (CYCLE and the hog's times), no host time per cycle; the virtual CPU speed UNVERIFIED; tick 10 ms;
measure 2 against 5,000,000 ns; kernel tracing on only in t07t1 and t07t2, `tracelogger` started at `SCHED_RR` 34
(whether `exec` kept it: UNVERIFIED, R330); scenarios `scn/*.scn` (contract 5 as of T-07, F6 and F7 only, R326 item 2:
never published, never compared with T-11's v5 runs); controller `reference`.

Measured (A9, plan Q-P7): 600-tick sections of 91 534-104 304 bytes (152-174 bytes per tick, every line), printed in
312.8-450.6 ms each; CYCLE lines 80.8-83.8 bytes; 32 bytes of memory per CYCLE record (19.2 KB per 600-tick row).

CHECKER_PATHS refusals seen (R326 item 1; `stop1/reader-refusals.txt`, on a host-made new-form copy): `host/a6_check.py`
FAILs the run ("not plant-trace lines, first 'LAUNCH ...'"); `checker/check.py matrix` gives every cell INCONCLUSIVE
through its run gate (a6 exit 1); `host/evidence.py` passes the new lines (F-S1-2). On the block: lab_test's M1-M5 all
INCONCLUSIVE `trace_malformed_line_3` (R329 Q-L1). F-S1-1 and F-S1-2: R330 put both on T-12's list (pre-existing,
CHECKER_PATHS, no wrong verdict today: a6 is the run gate).

UNVERIFIED (not run or not checked): whether tracelogger ran at 34 after `exec`; the host's other load during the
block; why tf7p33t1b's start tick is 201 (within one tick; data); the hog and F6 on any controller but `reference`; F7
at other priorities, thread counts or one CPU; anything outside emulation.

Deviations from the card and open questions: none beyond R329's and R330's rulings. The Python model's A4 column is
`n/a(log)` for the block's F6 rows (the model takes no LOG lines); A4's replay is the C core's.

Mistakes this round:
- M1: `test_simd_source.py`'s `NOTE_WALL` anchor broke when I put the new core functions after `sim_note_wall`; moved.
- M2: the lidar hold first sat inside T-02's mutant m15's context lines (`--fuzz=0`); the suite's mutant test caught it.
  A mutation anchor (`MsgError(ctp->rcvid, EINTR)`) then hit my new handler first; reworded.
- M3: the hog's spawn block first broke `test_runner_source.py`'s device-wait guard (only `rc = 4` before `cargv`) and
  two of its first-occurrence mutation anchors; the first full suite failed 5 build-chain tests whose scratch trees had
  no hog source. Each recorded and fixed before the commit.
- Readout: my first read-check try FAILed one check whose pattern was mine (`readout/readcheck-try1.txt`).
- Plan Q-P1 assumed every CHECKER_PATHS reader refuses the new form; measured, `host/evidence.py` does not (F-S1-2).

Lessons for CLAUDE.md (owner applies):
- A source-guard mutation test that replaces the first occurrence of a text is moved onto new code that repeats the
  line; write the new line differently, or anchor the mutant on unique text.
- A new program staged in an image needs its source in every build-chain test's scratch tree.
- A committed mutant patch applied with `--fuzz=0` pins its context lines: new code goes outside them.

The owner's first step: `git fsck --full`, then re-run `python3 -I -B docs/evidence/T-07/a7_paths.py` and the baseline
gate at `fbc7860` (WORKFLOW's command).
