## T-11b report

Card T-11b (`docs/tasks/T-11b.md`: R373; R374 the plan ruling; R378, R379 and R381 the stop rulings; R380 the block's
listing; R375's step 4b). Builder: Opus 5.5. Branch `plant-2d`; master `2ac2596`; not pushed. Contract version 5's
allowances (a seeded generator of per-reply log delays and per-tick lidar ages, the allowance keys, simd's monotone
rule and the F5/F6 records), the REJECT records and SUMMARY's `reject_total`, the runner's 2D value rules and exit
order (R375), and one block the owner ran on QEMU. No verdict is given on any run (T-12 judges); every timing figure is
in emulation, under the assumptions listed with it; nothing here is about a real robot or real hardware timing.

| Step | Exit code | Result |
|---|---|---|
| Plan (NEXT 102) | suite 0 (`suite-plan.txt`) | `4005f97`; ruled R374 |
| (1) The documents (NEXT 103) | suite 0 (`suite-step1.txt`) | `6f33813`: `A2=FAIL` red, `A2=PASS`, `PLANTED=PASS` |
| Stop 2 (NEXT 103 item 5) | suite 0 (`suite-stop2.txt`) | `105e875`; ruled R378 |
| (2) The grammar (NEXT 104) | suite 0 (`suite-step2.txt`) | `bf8c277`: red then green, `MUTANTS=PASS caught=16/16` |
| (3) The generator and the allowances (NEXT 104) | run 1 FAIL (`suite-step3.txt`), run 2 0 (`suite-step3-run2.txt`) | `bf83b45`: red then green, `MUTANTS=PASS caught=20/20`, `CORE_SAME=PASS`, identities PASS |
| Stop 4 (NEXT 104 item 6) | suite 0 (`step4/suite-stop4.txt`) | `24645ae`; ruled R379 |
| (4) REJECT (NEXT 105) | suite 0 (`step4/suite-step4.txt`) | `d6abf83`: red then green, `MUTANTS=PASS caught=13/13`, identities PASS |
| (4b) R375 T11-01, T11-02 (NEXT 105) | suite 0 (`step4b/suite-step4b.txt`) | `6ce6646`: red then green, `MUTANTS=PASS caught=21/21` |
| (5) recompute.py, reject_probe, fixtures, block scripts (NEXT 105) | suite 0 (`step5/suite-step5.txt`), on a tree whose index lacked the fixtures (below) | `9e61a3c`: `TRY=PASS`, `HOST=PASS`, `FIXTURES=PASS`, try 87/87; listed R380 |
| The owner's build and block | `make target` `exit=0`; `build_t11b=OK`; `block exit=0` | at `9e61a3c` |
| Stop 6 (NEXT 105 item 5) | suites 2 FAIL (`step6/suite-s6read.txt`, `step6/suite-s6stop.txt`) | `b4d9731`: the readout, `A6=PASS`; ruled R381 |
| R381 item 1 (NEXT 106 item 2) | suite 0 (`r381/suite-r381fix.txt`) | `49aeeb8`: `PLANTS=PASS (5 of 5)`, `index_matches_tree=YES` |
| (6) Close (NEXT 106 item 3) | suite: `close/suite-close.txt` | this commit: paths, gate, identities, report, lessons |

Records were made by `docs/evidence/T-11b/record.py` (sha256 `977090e2…`): each holds its command on its `$` line
(HOME's value written `$HOME`, TMPDIR's `$TMPDIR`, the repository's path `<repo>`), HEAD, the inputs' git status and
sha256, gcc's and Python's versions, the output and `exit=`; each was run as `env -i PATH=/usr/bin:/bin HOME=$HOME
TMPDIR=$TMPDIR python3 -I -B docs/evidence/T-11b/record.py <record> [--in FILE]... -- <command>` (TMPDIR given to the
record maker only, for its replacement; the command gets PATH and HOME). The commands below are those `$` lines. The
suite records are `suite.sh`'s and `suite_summary.py`'s; each step's records and their reading are in its folder's
`notes.md` (`step1/` .. `step5/`, `step6/` with `stop-6.md`, `r381/`).

Acceptance:
- A1 PASS: `python3 -I -B docs/evidence/T-11b/paths_check.py` -> `A1: current branch plant-2d; master
  2ac2596612b6e98448ea8f9ab1818f3e82420b40; base 2ac2596612b6e98448ea8f9ab1818f3e82420b40; from
  3db8b7574984ac3078f2876e3de07d5b7e9fddb3`, no A1 refusal; every builder commit after `3db8b75` (the lead's commit of
  this card) on `plant-2d` (`close/paths-check.txt`).
- A2 PASS (step 1, and step 4b with a builder's choice the lead has not ruled): `step1/a2-red.txt` `A2=FAIL` on the
  old documents, `step1/a2-green.txt` `A2=PASS`, `step1/a2-planted.txt` `PLANTED=PASS`. Step 4b appended R375's
  sentence to `docs/trace-format.md`; `doc_check.py` gained a named exception (`R375_LINES`):
  `step4b/doc-check-head.txt` `A2=FAIL` (red, the unchanged check on the new document), `step4b/doc-check.txt`
  `A2=PASS`, `step4b/doc-check-planted.txt` `PLANTED=PASS` (`step4b/notes.md`, "A2").
- A3 PASS (step 2, `bf8c277`; R378): `tests/host/test_t11b_grammar.py` (G1 the plan's table in simd, the model and the
  runner; G1-older; G2 the key lists; G3 every committed `.scn` file): red `step2/red.txt` (90 failures) and
  `step2/r378-red.txt` (123), green `step2/green.txt`, `step2/r378-green.txt`; `MUTANTS=PASS caught=16/16 control=ok`
  (`step2/mutants.txt`). G3 since R381: below.
- A4 PASS (step 3, `bf83b45`): `tests/host/test_t11b_gen.py` and `test_t11b_allow.py` (C against the model on 1000
  seeded files, every drawn value, every LOG and TRACE line, and 11 named cases): red `step3/red-1.txt` ..
  `red-3.txt`, green `step3/green.txt`; `MUTANTS=PASS caught=20/20 control=ok` (`step3/mutants.txt`);
  `CORE_SAME=PASS sections=1293 t07=33 cases=6000 ...` (`step3/core-same.txt`).
- A5 PASS (step 4, `d6abf83`; R379): `tests/host/test_t11b_reject.py` and `test_t11b_simd_source.py` (each refused
  kind, the line's fields, a flood past 4096 kept and counted): red on `bf83b45`'s core and simd
  (`step4/red-new.txt`: A5 10 of 10 FAIL) and the older modules (`step4/red-older.txt`), green `step4/green.txt`;
  `MUTANTS=PASS caught=13/13 control=ok` (`step4/mutants.txt`; run 1 `caught=11/13`, both misses faults of the
  mutant definitions, `step4/notes.md`). `CORE_SAME=FAIL` with `REJECT_ONLY=PASS` (`step4/final-core-same.txt`,
  `step4/core-same-reject.txt`): the 33 T-07 replay pairs differ only by SUMMARY's `reject_total=0` (R379 item 4).
- A6 PASS (the card's reading; no verdict on any run): the owner's `make target` -> `exit=0`,
  `elf_check_programs=31`, `elf_check_failures=0` (`runs/build/qnx-target.txt`); `build-t11b.sh` -> `build_t11b=OK`,
  `trial=SAME` (`runs/build/build-t11b.txt`); the block (R380) -> `run-block: block exit=0`, `execguard: PASS`
  (`runs/run-block/`), guest `=== CRASHLAB DONE rc=0`. `python3 -I -B docs/evidence/T-11b/readcheck.py` ->
  `readcheck=PASS` (`readout/readcheck.txt`); `python3 -I -B docs/evidence/T-11b/copy_runs.py --check` ->
  `copy_check=PASS (11 files)`; `python3 -I -B docs/evidence/T-11b/readout.py` -> `A6=PASS` (`readout/readout.txt`);
  `python3 -I -B docs/evidence/T-11b/readout_tries.py` -> `TRIES=PASS (47 of 47)` (`readout/tries.txt`). Facts below.
- A7 PASS: `python3 -I -B docs/evidence/T-15/identity.py` -> `IDENTITY=PASS folders=142 sections=1293 same=1194
  excluded=99` (`close/identity-t15.txt`); `python3 -I -B docs/evidence/T-16/identity.py` -> `IDENTITY=PASS
  folders=142 sections=1293 same=1194 excluded=99 full=1192 scenario=788` (`close/identity-t16.txt`); a v4 file and a
  contract-5 file with no allowance key print as before: `tests/host/test_t11b_unchanged.py` (A7-files, A7-random,
  A7-log) in every suite since step 3.
- A8 PASS: the paths check -> `paths_check=PASS (11 builder commits, 259 paths; 7 owner commits and 0 other commits
  listed apart; base 2ac2596, from 3db8b75)` (`close/paths-check.txt`); this commit's own paths: `... paths_check.py
  --staged` (`close/paths-staged.txt`). It is T-11's rules with this card's paths and one rule more (S2, R381 item 2):
  a T-11b commit after `9e61a3c` that touches `target/` is refused. `--seeds` -> `seeds=PASS` (`close/paths-seeds.txt`:
  26 path seeds, 21 refused each by its own rule among those printed and 5 accepted; the A1 and S1 seeds; S2 refused
  for a later commit and accepted for the step-5 commit itself); `--planted` -> `planted=PASS (1 seeds NOT AS WANTED;
  want exactly the docs/spec-v1.md seed)` (`close/paths-planted.txt`). The baseline gate at `fbc7860`: `bash --norc
  docs/evidence/T-11b/gate.sh $TMPDIR/t11b-baseline-gate` -> `baseline gate: PASS (every row equal, every guarded file
  unchanged before and after the checker ran)`, `exit=0` (`close/baseline-gate.txt`; the gate's copy sha256
  `a165110aafe3644d1123a1e34b07e1d4598a094c85b75c5c86bad71b5ce70c1d`, equal to its blob). `make host-test` and `make
  hero-test` exit 0 before each commit but stop 6's (Tests).
- A9: this report, with plan section 5's list for T-12 below.

### The readout (plan section 6; R381 item 5: accepted as information)
One boot in emulation (QEMU 8.2.2, TCG, two virtual CPUs, 1 GiB, run `t11b-20261207T205333Z`, `serial.log` sha256
`c42fcabfce0822ef4f8fc9b0b98b0bf28e25876c4801d609051eec40168a3c65`); no verdict.

| Row | Controller, scenario | RECOMPUTE | log shown | lidar shown / bounded | REJECT kept, by device and reason | reject_total, lost, complete |
|---|---|---|---|---|---|---|
| a-ref1 | reference, b-1d.scn | SAME | 105 | 2997 / 4 | none | 0, 0, 1 |
| a-ref2 | reference, b-2d.scn | SAME | 30 | 3000 / 1 | none | 0, 0, 1 |
| a-lb | logblock, b-1d.scn | SAME | 84 | 2997 / 4 | motor EXPIRED 1995 | 1995, 0, 1 |
| p-5 | contract_probe, b-2d.scn | SAME | 0 | 3000 / 1 | motor SIZE 1, VELOCITY 65, VERSION 2, YAW 2; scan SHORT 1 | 71, 0, 1 |
| flood | reject_probe, b-flood.scn | SAME | 0 | 400 / 1 | log EMPTY 1, log SIZE 1, lidar SHORT 1, scan SHORT 1, motor SIZE 4092 | 4204, 0, 1 |
| c-4 | reference, fixtures/s1.scn | SAME | 5 | 499 / 2 | none | 0, 0, 1 |

- `FLOOD=SAME`: reject_probe saw its four single refusals and 4200 `EMSGSIZE` motor writes; SUMMARY
  `reject_total=4204`; 4096 kept, the first four log EMPTY 0 bytes, log SIZE 300, lidar SHORT 23, scan SHORT 159.
- `P5=SAME` (information): contract_probe's refused cases give the row's counts, and its eight printed refusal events
  each have a motor REJECT of the same tick, seq and reason.
- Every REJECT line is in `docs/trace-format.md`'s form, and its pid is the runner's SPAWN `controller_pid`.
- Plan section 11's open items: a 0-byte log `write()` reaches simd on QNX 8.0 and is recorded as `EMPTY`; the pid on a
  read's or write's REJECT was the controller's (`ctp->info.pid`); simd's memory during the flood, `pidin -p <simd>
  mem`: `code 1096K data 6804K stack 512K/512K` (three samples alike; the first sample came before simd started).

### Step 5's suite and the index (R381 item 2)
`9e61a3c`'s recorded `SUITE=PASS` (`step5/suite-step5.txt`, 20:17:21Z to 20:31:54Z) ran on a working tree whose
index lacked the three new fixtures: `test_t11b_grammar.py`'s G3 and `test_t11b_unchanged.py`'s A7 list the committed
scenarios with `git ls-files '*.scn'`, which reads the index, so both printed `ok`. The commit followed at 20:32:34Z.
`9e61a3c` and `b4d9731` fail those two tests (`step6/suite-s6read.txt`, `step6/suite-s6stop.txt`: `G3-allowance` four
files where two were pinned, `A7-count: 36 committed .scn files compared of 40`) until R381's fix, `49aeeb8`: G3 and
A7 name the four allowance files and each reader's line, G3 names the 18 contract-5 files simd takes, each new
expectation fails once on a planted copy (`r381/plants.txt`, `PLANTS=PASS (5 of 5)`), and the suite passes
(`r381/suite-r381fix.txt`). The block is not affected: its image was built from a clean clone of `9e61a3c`, which holds
the fixtures (R381). Since R381 the commit's files are staged first and `r381/index_check.py` records
`index_matches_tree=YES` right before each suite (`r381/index-r381fix.txt`, `close/index-close.txt`).

### T-12's list (plan section 5, Q-P5; A9)
Copied by script from `plan.md` section 5 (lines 328-341), one indent less:

1. REJECT's form, its device and reason words (section 2.3), and that it appears only in live new-form sections.
2. D3.3's split of the words: counted `SIZE`, `MAGIC`, `VERSION`, `VELOCITY`, `SEQ`, `YAW` (motor), log `SIZE`,
   `SHORT`; listed, not counted: motor `EXPIRED`, log `EMPTY`.
3. SUMMARY's `reject_total`, its place, and D3.5 (a)'s case (3): `reject_total` above the REJECT lines kept.
4. The allowance form of `FAULT 0 F5`.
5. An allowance file's SCENARIO line: no `lidar_latency_ticks` or `log_latency_ticks`, the allowance keys in their
   order, up to about 13 300 characters (the plan's arithmetic: 256 × 24 + 256 × 19 more than today's longest 2D
   keys of 2125; a reader with a fixed line buffer, `sim_trace_read.h`, needs room; the step's test measures it).
6. The recomputation rules of section 2.3 (LOG order is write order; `shown`/`bounded`/`unused`/`F6`), and the
   generator, which the checker or witness reimplements from the ruled text (R53).
7. The version-3 status's `age_max_ticks` in an allowance run.
8. The determinism claim's additions (REJECT lines; `reject_total`).
9. D6.1's separate table (Q-L10).
10. A contract-5 file without an allowance key keeps `lidar_latency_ticks` (Q-L1 (b)): one fixed age, as before.

Tests: the close suite (`timeout 3700 bash --norc docs/evidence/T-11b/suite.sh close`, read by `python3 -I -B
docs/evidence/T-11b/suite_summary.py close`): `close/suite-close.txt`. The R381 fix's suite: `SUITE=PASS`, host 1876
tests OK, hero 56 (`r381/suite-r381fix.txt`). R305: each summary's kernel-log line (0 fault lines in every T-11b suite
run); R311: 0 SDP or make variable names before each run.

Tool versions and exact command lines: QNX SDP 8.0 (`qcc` package `com.qnx.qnx800.host.linux.x86_64.qcc
8.0.0.00121T202510081309L`, `ntox86_64-gcc` 12.2.0, the SDP's GNU Make 4.4.1; `runs/build/qnx-target.txt`,
`runs/build/build-t11b.txt`); QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), sha256 `8a35ccba…`, its line and the word
diff against T-04d's reference run in `runs/t11b-20261207T205333Z/` (only the timeout, 1200 -> 3600, and the image
paths differ); host gcc 13.3.0, Python 3.12.3, git 2.43.0, nodejs v18.19.1, on Ubuntu 24.04 under WSL2. The owner's
commands are in `stop-5.md`; the block's in `block-t11b.sh` (sha256
`24d2dcb3b5467547b7210dd6336b31439c66a2889223195b191a59f88b87cd75`, listed by R380).

Hashes: the build record `f61e8a2b9569100e3dcc1d8e8fcb127694ae11f90b6797cb07d6b708cfee1f17` (it names every staged
program's sha256: simd `743881ea…`, runner `3065f01e…`, reject_probe `7f65f7fa…`, contract_probe `cf414ae3…`,
reference `13b2f09c…`, logblock `b5bf9e5c…`; and the image files); `readcheck.py` checks every dumped program and
scenario of the serial log against it and against the files at `9e61a3c`. The scripts: `copy_runs.py` `bb1929e3…`,
`readcheck.py` `b097e92f…`, `readout.py` `0385a9b4…`, `readout_tries.py` `292351ac…`, `recompute.py` `1d673ea2…`,
`paths_check.py` `7cfaa58f…`, `gate.sh` `7cadda90…`, `r381/probe.py` `f75a7d26…`, `r381/plants.py` `d69f0515…`,
`r381/index_check.py` `6ee7fd99…` (each record names the full sha256 of what it ran); `next-106.txt` `399800b9…`
(the NEXT's own hash). Every file of this commit is in `close/close-files.sha256`, checked by the close suite.

Commit: this commit (not pushed); before it `49aeeb8`, `b4d9731`, `9e61a3c`, `6ce6646`, `d6abf83`, `24645ae`,
`bf83b45`, `bf8c277`, `105e875`, `6f33813`, `4005f97`, all on `plant-2d`.

Model / effort used, and any escalation: Opus 5.5 (NEXT 106 names xhigh; the builder cannot read its own effort
setting); no escalation. Compactions in this session (`13e32ea2…`), counted from its transcript by `python3
-I -B docs/evidence/T-16/compactions.py <session id>`: `compactions=6 (auto 6, manual 0, other 0)`
(`close/compactions.txt`), at steps 2, 3, 4, 4b's start, 5 and 6; after each, the NEXT, the rulings and the resume
note were read again (R339).

Assumptions every verdict depends on:
- The ruled documents (R374, R378) are the rule; the host tests, the model and the readout compare the code with them;
  nothing compares them with a real robot.
- The owner's build is the one its record names (sha256 pinned in `copy_runs.py` and `readcheck.py`), and the dumped
  programs are that build's (`readcheck=PASS`).
- The identities and the paths check read git's objects only.
- Every timing figure is one run on one boot in emulation, under the assumptions listed with it.

UNVERIFIED (not run or not checked):
- `reject_probe` was not run on the host (T-11's shim has no log or lidar device; `stop-5.md`): its only run is the
  block's.
- How far two boots of the same image differ (the block ran once).
- SplitMix64's first output from state 0 against the published reference (plan section 11; no network).
- Whether any earlier T-11b work ran in another session with compactions of its own: not checked (only this
  session's transcript was counted).
- Anything about real robots or real hardware timing.

Deviations from the card and open questions:
- A2's `R375_LINES` exception in `doc_check.py` (step 4b) is a builder's choice the lead has not ruled
  (`step4b/notes.md`, "A2").
- Stop 6's commit `b4d9731` was made with its suite failing the two tests above, as NEXT 105 item 5 directs ("commit
  what is done"), both runs recorded.
- R381 item 6: a Codex round on T-11b follows the close, before T-12's plan is ruled.

Mistakes this round:
- Step 5's suite ran before its new fixtures were staged, so `9e61a3c` failed two tests its suite had passed; caught
  by the next suite (s6read), stopped (stop 6), fixed by R381 with red, planted copies and green.
- Step 4's first mutant run missed two mutants by faults of their definitions (`step4/notes.md`); step 3's first suite
  run failed T-15's float check: three float draws in the model's new case maker (`step3/notes.md`); each was fixed
  and rerun.
- The first try of `readout_tries.py` had two faults of its own plants (a section marker, a text found twice), and the
  first draft of `paths_check.py` cut its docstring short; both were found by trying them before any record.

Lessons for CLAUDE.md (owner applies): `CLAUDE-lessons-T-11b.md` (R381 item 4's lesson, ruled; two proposed).

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-11b/report.md`
