## T-17 report

Card T-17 (`docs/tasks/T-17.md`: R361; R362 the plan ruling; R363 the step 2 ruling). Builder: Opus 5.5 / xhigh, one
session from NEXT 91 to NEXT 94 (compactions below). Branch `plant-2d`; master `2ac2596`; not pushed. Host only, but
for the owner's QNX compile (A7): no image, no QEMU, no network. Every result compares the C core with the Python model
(two implementations of one ruled text) and, for 1D, with the committed records; nothing here is a timing result or
says anything about a real robot (R205). No 2D run is published or judged (R361 item 3).

| Step | Exit code | Result |
|---|---|---|
| Plan (NEXT 91) | suite 0 (`suite-plan.txt`) | `14c29cf`; approved with R362 |
| (1) Documents (NEXT 92) | suite 0 (`suite-step1.txt`) | `25b268f`: the ruled additions by script; A2=PASS |
| (2) Tests, core (NEXT 92) | suite 0 (`suite-step2.txt`) | `eefcd69`: red, then green; CORE_SAME; A4_FULL; mutants 15/15; Q-S2-1 |
| (2b) R363 (NEXT 93) | suite 0 (`suite-step2b.txt`) | `4e8752a`: no CONTACT line without the full scan's records |
| (3) QNX compile (the owner) | `exit=0` (`close/qnx-compile.txt`) | A7 at `4e8752a` |
| (4) Close (NEXT 94) | suite: `close/suite-close.txt` | this commit: mutants on the final core, identities, paths, gate, report |

The records in `step2/` and `close/` were made by `step2/record.py` (but `close/qnx-compile.txt` and
`close/build-stamp.txt`, the owner's files copied unchanged): each holds its exact command as its first line (HOME's
value written `$HOME`, TMPDIR's `$TMPDIR`, the repository's path taken off), the sha256 of each file the command names,
start and end times, the output and `rc=`. Step 1's records hold their command on a `command:` line and end with
`exit=`. The suite records are `suite.sh`'s and `suite_summary.py`'s.

Acceptance:
- A1 PASS: `env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-17/paths_check.py` -> `A1: current
  branch plant-2d; master 2ac2596612b6e98448ea8f9ab1818f3e82420b40; base 2ac2596612b6e98448ea8f9ab1818f3e82420b40;
  from 44774f62ca0c7e4c860e80127a752b953cdec10c`, no A1 refusal; every commit after `44774f6` (the owner's commit of
  this card) listed: the builder's `14c29cf`, `25b268f`, `eefcd69`, `4e8752a`; the owner's `875c92c`, `334452d` listed
  apart (`close/paths-check.txt`). Its seeds include master moved and another branch, each refused
  (`close/paths-seeds.txt`). This commit's own paths: `... paths_check.py --staged` (`close/paths-staged.txt`, run
  with this commit's other files staged; that record and the suite's records are staged after it).
- A2 PASS, with R363's sentence. Step 1: `env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B
  docs/evidence/T-17/a2_docs.py` -> both SAME, no added line over 120 characters, `A2=PASS` (`step1/a2-green.txt`);
  red first, `A2=FAIL` on the documents before the change (`step1/a2-red.txt`); four planted copies each `A2=FAIL` for
  its own reason, `PLANTED=PASS` (`step1/a2-planted.txt`). The text was copied by `a2_docs.py --apply` from `plan.md` at
  `14c29cf` (`step1/a2-apply.txt`), never typed. R363 added one sentence to the ruled text: `env -i PATH=/usr/bin:/bin
  HOME="$HOME" python3 -I -B docs/evidence/T-17/step2/doc_sentence.py` -> `docs/trace-format.md` equal to `eefcd69`'s
  with the three sentence lines after its anchor line and nothing else changed, `docs/scenario-format.md` unchanged, no
  added line over 120, `DOC=PASS` (`step2/doc-green-2b.txt`); red first, `DOC=FAIL` (`step2/doc-red-2b.txt`);
  `--planted` -> `PLANTED=PASS 4 of 4 seen` (`step2/doc-planted-2b.txt`). The lead accepted the sentence as committed
  at `docs/trace-format.md:633-635` (NEXT 94 item 2). `a2_docs.py` on the final documents (`step2/a2-2b.txt`,
  information): `scenario-format.md` SAME; `trace-format.md` DIFFERENT, 654 lines against 651, first at line 633, the
  R363 sentence (Deviations 2).
- A3 PASS: `tests/host/test_t17_grammar.py`: a table of 132 rows written from plan section 6.1's list of rows ("about
  80 rows"; its `test_case_count` requires at least 80, unique tags and every reason word), each accepted or refused
  alike, with the same `(line, word)`, by simd's parser (`sim_scenario.h` through the unedited `sim_host.c`'s
  `scenario` command) and the model's `scenario_check`, and for an accepted file the same SCENARIO keys; also 2000
  seeded obstacle lines, the documented example file, the 2D fixtures and the longest line. Red first: `env -i PATH=/usr/bin:/bin HOME=$HOME python3 -I -B
  build/t17/redtree/docs/evidence/T-17/step2/run_tests.py red2` (a clone of `25b268f`, the core as it was, with this
  step's tests and drivers, their sha256 equal to `green.txt`'s) -> grammar 134 failure blocks (`step2/red2.txt`); green: grammar 6 of 6 (`step2/green.txt`,
  and again on `4e8752a`'s core in `step2/green2b.txt`); in every suite since step 2. Mutants m-g1 .. m-g5 caught.
- A4 PASS: `test_t17_sections.py`: 500 seeded 2D cases and 50 1D cases (`tests/host/t17_cases.py`) and the 2D fixtures
  but `d-max`: C's printed section equals the model's line for line, every line whole but the wall-side fields
  (TRACE's `wall_ns`, CYCLE's three times, SUMMARY's `max_lateness_ns`; under the fake clock there is no STALL line).
  Red: 4 of 5 failing (`step2/red2.txt`); green 5 of 5 (`step2/green.txt`, `step2/green2b.txt`). The 2000 cases:
  `env -i PATH=/usr/bin:/bin HOME=$HOME python3 -I -B docs/evidence/T-17/a4_full.py` -> `A4_FULL=PASS cases=2000
  fixtures=4 different=0` (`step2/a4-full.txt` at step 2, `step2/a4-full-2b.txt` on `4e8752a`'s core, each fixture's
  section the same lines and sha256 in both); kinds over the 2000: contact 754, obstacle contact 454, goal 650, ACCEPT
  with a yaw rate 1879, a yaw rate the motor refuses 874. R362 item 7's accessor and its test
  (`test_fault_and_denied_pgid_unchanged`). Mutants m-p1 .. m-p5 caught.
- A5 PASS: `test_t17_replay.py`: each A4 case's live section, replayed by `sim_replay2d` from its scenario file and
  accept log, equals its printed lines by the determinism claim's fields; on 1D inputs `sim_replay2d` prints what
  `sim_host`'s `replay-new` prints, byte for byte; seeds S1 (an ACCEPT's yaw rate changed by 100), S2 (a dropped ACCEPT
  line), S3 (a dropped WRITER line), S4 (the unedited `sim_replay.c` given a 2D log, rc 2) and S5 (a 2D ACCEPT cut to
  the 1D form, rc 2), each caught on every one of seeds 0-29 that has an ACCEPT and a WRITER line (the test requires
  at least 15 such catches of each). Red: the module does not build on `25b268f`'s core (setUpModule ERROR,
  `step2/red2.txt`); green 5 of 5. R362 item 6's test, re-pinned by R363: red on `eefcd69`'s core (`step2/red2b.txt`:
  `A5-nofull d-contact: CONTACT lines ['CONTACT 0 with=person x_um=20000000 y_um=0 heading=0', ...]`), green on the new
  one (`step2/green2b.txt`). Mutants m-r1, m-r2, m-l1 caught.
- A6 PASS: exactness point 6: `env -i PATH=/usr/bin:/bin HOME=$HOME python3 -I -B docs/evidence/T-17/core_same.py` ->
  `CORE_SAME=PASS sections=1293 t07=33 cases=6000 scenario=7293 replay2d=7293` (`step2/core-same.txt`, again on
  `4e8752a`'s core in `step2/core-same-2b.txt`): `sim_replay.c` and `sim_host.c` (unedited) built against `44774f6`'s
  headers and the branch's give the same stdout, stderr and exit code on every input (`sim_replay2d` against
  `replay-new`: stderr compared without each driver's own name, 31 pairs with stderr); planted checks `PLANTED=PASS`
  and `PLANTED2D=PASS` (`step2/core-same-planted.txt`, `step2/core-same-planted-2d.txt`). The identities at the close,
  on `4e8752a`'s core and model: `env -i PATH=/usr/bin:/bin HOME=$HOME python3 -I -B docs/evidence/T-15/identity.py` ->
  `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99` (`close/identity-t15.txt`); `... docs/evidence/T-16/
  identity.py` -> `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99 full=1192 scenario=788`
  (`close/identity-t16.txt`; `sim_replay.c` sha256 `d93c4938…`, unedited).
- A7 PASS: the owner, in the Ubuntu terminal app at the repository root: `. ~/qnx800/qnxsdp-env.sh`, `unset MAKEFLAGS`,
  then `make target > build/t17/qnx-compile.txt 2>&1; echo "exit=$?" >> build/t17/qnx-compile.txt` -> last line
  `exit=0`; 27 programs, `elf_check_failures=0` (`close/qnx-compile.txt`, `close/build-stamp.txt`, copied unchanged).
  `env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-17/stamp_check.py` ->
  `STAMP=PASS` (`close/stamp-check.txt`): the exit line; `git_commit=4e8752a303f5f3f476840da2d42c3e0a7ac650b0`,
  `git_modified_tracked_files=0`, `src_blob_mismatches=0` in both; the stamp's 79 `src_blob` lines equal `git ls-tree -r
  4e8752a -- target`; the two files agree; no home or temporary path, no Windows mount, no login name; one absolute
  path each, `git_path=/usr/bin/git` (R360's Deviation 2). `--planted` -> `PLANTED=PASS 7 of 7`
  (`close/stamp-planted.txt`). It compiles and links; nothing was booted.
- A8 PASS: the paths check (A1) -> `paths_check=PASS (4 builder commits, 94 paths; 2 owner commits and 0 other commits
  listed apart; base 2ac2596, from 44774f6)`, every builder commit's paths listed with their status. `--seeds` ->
  `seeds=PASS`: 34 seeds as wanted (each path of the card's "Don't" refused by its own rule, a changed or deleted
  `fixtures2d/` file, an older test deleted, another card's commit in T-17's evidence, master moved, another branch,
  the control, `--staged`). `--planted` -> `planted=PASS (seeds NOT AS WANTED: 1, seed docs/spec-v1.md)`
  (`close/paths-planted.txt`): without the card's `docs/spec-v1.md` rule, the seeds see it. The baseline gate at
  `fbc7860` -> `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)`,
  `exit=0` (`close/baseline-gate.txt`; the gate's copy `a165110a…` equal to its blob; R360's Deviation 1 form).
  `make host-test` and `make hero-test` exit 0 before each commit (Tests).
- A9: this report, with Q-P5's list for T-12 below.

The mutants on the final core (NEXT 94 item 2): `env -i PATH=/usr/bin:/bin HOME=$HOME python3 -I -B
docs/evidence/T-17/step2/mutants.py` -> `MUTANTS=PASS caught=15/15 control=ok` on `4e8752a`'s core
(`step2/mutants-final.txt`; `sim_core.h` `203e51a9…`, `sim_scenario.h` `dcd6d52e…`, `simd.c` `a54e2f3d…`, equal to
git's blobs at `4e8752a`). m-p4 (only the first contact record of a tick printed: a `break` after the CONTACT line) is
re-anchored on the line that now holds the heading, the same change; every other mutant is as at `eefcd69`
(`step2/mutants.txt`). It is caught by `A4-fixture d-contact` (108 lines, the model 109). Information, outside the 15
(Deviations 1): `env -i PATH=/usr/bin:/bin HOME=$HOME python3 -I -B docs/evidence/T-17/step2/mutant_heading.py` ->
`MUTANT_HEADING=PASS control=ok m-p4h=caught` (`step2/mutant-heading.txt`: the heading printed one unit high, caught
at line 6, `heading=1` against the model's `heading=0`).

R362 item 10, the changed test: `tests/host/test_t07_grammar.py:96`, case `unknown-2d`: its expected result changed
from `unknown key 'robot_start_y_mm'` to `missing_goal` (R361 item 1 makes the 2D keys known, so the file is a 2D file
with no goal, still refused), with a two-line comment above it (`git diff 44774f6 HEAD -- tests/host/test_t07_grammar.py`:
3 insertions, 1 deletion). Red on `25b268f`'s core (`step2/red2.txt`: `test_t07_grammar` 1 failure, `unknown-2d`),
green after (`step2/green.txt`). The only other file under `tests/host/` that existed at `44774f6` and changed is the
model, `sim_model.py` (scope item 1; `git diff --stat 44774f6 HEAD -- tests/host/sim_model.py`: 247 insertions, 2
deletions): `parse_scenario`'s value line now reads `obstacle` (repeated, a list of vertices) and `goal` (four numbers)
and its key assert admits the 2D keys (`:56-63`, 8 lines for 2; a 1D file takes the old line, and T-15's identity on
this model passes, A6), and 239 lines are appended (the paths check's T4 rule allows these two files only, with a
seed).

R363's change (step 2b, `4e8752a`; `step2/notes-2b.md`): `target/include/sim_core.h`'s CONTACT printer runs its 2D
loop only when the core has the full scan's records (`s->rec2d != NULL`), so a 2D run without them prints no CONTACT
line; with them it prints from those records only (the `: 0` fallbacks are gone). A 1D run and a 2D run with the
records print as before (`CORE_SAME`, `A4_FULL` above). `docs/trace-format.md:633-635`: the one sentence. The
A5-nofull test now wants no CONTACT line, and (stricter, as R363 states it) the contact tick in SUMMARY's `contact=`
and TRACE's `contact` field.

Q-P5's list for T-12's card (plan section 5.2, read, not run; line numbers at `44774f6`; `git diff --quiet 44774f6
HEAD -- host/evidence.py checker/evidence_in.py host/a6_check.py target/include/sim_trace_read.h
target/include/lab_judge.h` -> exit 0, so they hold at this commit), with what the steps added (8-10):
1. Every reader: a section is 2D when its SCENARIO line carries ` plant=2d ` and LAUNCH `plant=2d`; refuse a section
   that mixes forms (a 2D TRACE, CONTACT or ACCEPT line in a 1D section or the reverse) and a 2D section in the
   committed forms (2D runs are new-form only, D8.7 (a)).
2. `host/evidence.py`: `SIMD_KINDS` (`:73`) has no LAUNCH or CYCLE (the T-07 form is refused there today, R326);
   `plant_text` (`:442-443`) cuts TRACE's last field and keeps CONTACT, which then covers the 2D fields and 2D CONTACT
   unchanged, but nothing checks the field count; `INPUT_FAULT_RE` (`:446`) lacks F8 (T-07b's accept-log input);
   `accept_log` (`:461`) passes ACCEPT lines by their first word, so a 2D ACCEPT goes into trace-hash (b) unchanged,
   and that hash then differs from a 1D one by design.
3. `checker/evidence_in.py`: `SCENARIO_KEYS` (`:34`) and `SCENARIO_LINE`/`_T03A` (`:38-41`) know the 1D keys only;
   `fields()` refuses a repeated key (`:78-86`, R63), and a 2D SCENARIO line repeats `obstacle` (D7.7 (a)): it needs
   D7.7's stated exception; the fixture reader (`:125-160`) refuses unknown and repeated keys and lines over 120
   characters (2D files keep the 120 limit); `parse_section` (`:175-185`) requires TRACE 13 tokens, CONTACT 4 and
   ACCEPT 4.
4. `host/a6_check.py`: rule 9 replays through `DRIVER = "tests/host/sim_replay.c"` (`:105`, `REPLAYED` `:195`), which
   is 1D only: a 2D section needs `sim_replay2d.c` (or a rule 9 that picks the driver by the section's form).
5. `target/include/sim_trace_read.h` (lab_test, sim_test): `char scenario[800]` (`:95`, refused when longer, `:183`)
   against up to about 2480 characters; TRACE read with a 12-field `sscanf` (`:193`); CONTACT (`:244`) and ACCEPT
   (`:271`) in the 1D form. `lab_judge.h`'s row D1 compares live and replay CONTACT lines (`:1084`).
6. The checker's rules for 2D runs (what K1-K7 mean with obstacles, the goal and contact records): T-12's.
7. Line length: a 2D SCENARIO line of up to about 2480 characters and TRACE lines of about 300-330 (plan section 1).
8. R362 item 5: TRACE's `heading` is the binary angle and `w` (TRACE and ACCEPT) is in binary-angle units per second,
   as the core holds them; conversions for people belong to the replay page and the report.
9. R362 item 6 with R363: a 2D section without the full scan's records is rc 3, `complete=0`, every tick lost, 1D
   TRACE lines beside a 2D SCENARIO line, and no CONTACT line (its contact tick only in SUMMARY's `contact=` and
   TRACE's `contact` field): missing evidence, never PASS. simd always keeps the records for a 2D run.
10. R362 item 7: the ACCEPT record's yaw rate is kept in `sim_trev`'s `pgid`, through `SIM_TREV_ACCEPT_W` only; a
    reader of `sim_trev` records (not of printed lines) reads `pgid` by the record's kind.

Tests: before this commit `make host-test` and `make hero-test`, counts as printed in `close/suite-close.txt`. Before
each earlier commit (`suite-plan.txt`, `suite-step1.txt`, `suite-step2.txt`, `suite-step2b.txt`): SUITE=PASS,
hero-test PASS (56 tests, 0 skipped); host-test PASS with 1722 tests (plan, step 1) and 1742 (steps 2 and 2b: the 20 of
`test_t17_*.py` came in at step 2), 0 skipped, result lines ending FAIL or ERROR 0; the tools suites P-01 74, P-01b 35,
P-01c 31, S-02 39, SP-01 62, T-01f 3, T-04b 42, T-04d 7, T-04f 4 (each 0 skipped, as `suite-step2b.txt` prints).
R311's check printed 0 before each run; R305's kernel-log check found 0 fault lines.

Tool versions and exact command lines: Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2; Python 3.12.3;
git 2.43.0; GNU Make 4.3; host gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), which builds the drivers; hero-test's
nodejs v18.19.1 (`/usr/bin/node`, the suite's PATH). The owner's A7: QNX SDP 8.0
(`qcc_package=com.qnx.qnx800.host.linux.x86_64.qcc 8.0.0.00121T202510081309L`), the SDP's make 4.4.1
(`close/qnx-compile.txt`). The builder's compile try used the SDP's `ntox86_64-gcc` 12.2.0 (`step2/compile-try.txt`,
`step2/compile-try-2b.txt`; a try, not A7). No QEMU. The baseline gate's exact command (its record's first line shows
the `bash -c` text without its quotes, Deviations 3): `timeout 1300 python3 -I -B docs/evidence/T-17/step2/record.py
docs/evidence/T-17/close/baseline-gate.txt -- env -i PATH=/usr/bin:/bin HOME=$HOME TMPDIR=$TMPDIR bash --norc -c
'B=fbc7860d4ed33a72640e1a640c97d865e23f1854; D="$TMPDIR/t17-baseline-gate"; mkdir -p -- "$D"; git show
"$B:host/baseline_gate.py" > "$D/baseline_gate.py"; echo "gate copy sha256 $(sha256sum < "$D/baseline_gate.py" | cut
-c1-64), blob sha256 $(git show "$B:host/baseline_gate.py" | sha256sum | cut -c1-64)"; python3 -I "$D/baseline_gate.py"
--repo . --baseline-commit "$B"; echo "exit=$?"' < /dev/null`.

Hashes: `target/include/sim_core.h` `203e51a989e47c1828e1f357f26f7d083b7aff9bef906467406858dfe96cbf9a`;
`target/include/sim_scenario.h` `dcd6d52eaf332e4b6f44e1771c4ab0233705be42d4a049fb8458cbe0376b7e16`;
`target/sim/simd.c` `a54e2f3dcff8260d1b57f13ce8944aa921e94117f3d0c91baa43f6fa23386253`; the model
`tests/host/sim_model.py` `694d4c4ea793214d61f9e576afed34e0aee646c6ca851d06ad4fef25946b148d`; the drivers
`tests/host/sim_replay2d.c` `6576e4c0dc9b7e309673d73cf4c6652d96347566bbd7a613c73adbbdca57adbf`,
`tests/host/sim_section2d_host.c` `e6db2ffaa0d99ae4173c462bab29afb4409f428a655957cb90b844042b5cf1ce`; the tests
`test_t17_grammar.py` `b6c7fa1d…`, `test_t17_sections.py` `6a8f6aac…`, `test_t17_replay.py` `27957a06…`,
`test_t17_simd_source.py` `d1da32ec…`, `t17_cases.py` `89f9d6c6…`, `test_t07_grammar.py` `70fe8514…`; the documents
`docs/scenario-format.md` `e22f9b9f…`, `docs/trace-format.md` `f9d816f6…`; the fixtures `fixtures2d/d-aisle.scn`
`bad085cc…`, `d-contact.scn` `2bc37d39…`, `d-max.scn` `2d3b2ad4…`, `d-turn.scn` `2c2f1562…`, `d-turn.accept`
`065a63b1…`; unchanged inputs: `tests/host/sim_replay.c` `d93c4938c31901f06b420d4d32c92b1399fbc5a9ddb1d171f6ecfe3912915906`,
T-15's `exclusions.txt` `daa28674…`. The owner's build: simd
`b9459709b8369833972e756dfcf75e6d2061acda195cccea424c56b4b2cbf600` (`close/qnx-compile.txt`, every program's sha256
there); `close/qnx-compile.txt` `ffc93498…`, `close/build-stamp.txt` `02043563…`. The baseline gate's copy
`a165110aafe3644d1123a1e34b07e1d4598a094c85b75c5c86bad71b5ce70c1d`, equal to its blob at `fbc7860`. Every commit's
files are in its hash list (`plan-files.sha256`, `step1-files.sha256`, `step2-files.sha256`, `step2b-files.sha256`,
`close/close-files.sha256`), checked by the suite after each run.

Commit: this commit (not pushed); before it `4e8752a`, `eefcd69`, `25b268f`, `14c29cf`, all on `plant-2d`.

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout; no escalation. Compactions, counted by
`env -i PATH=/usr/bin:/bin HOME=$HOME python3 -I -B docs/evidence/T-16/compactions.py
29360209-b551-4a7c-83ba-a8f6abe366fd` (`close/compactions.txt`): `compactions=5 (auto 5, manual 0, other 0)`:
2026-12-04T15:12:33Z at NEXT 91 step 2; 15:31:45Z at NEXT 91 step 3; 16:12:38Z at NEXT 92 plan step 1; 16:39:15Z at
NEXT 92 plan step 2; 20:00:37Z at NEXT 94 after item 1's checks. After each, the NEXT, the rulings and the resume note
were read again (R339).

Assumptions every verdict depends on:
- The ruled text (R361 item 1, R362's answers, the ruled additions with R363's sentence) is the rule. C and the model
  are two implementations of it, compared with each other and, for 1D, with the committed records; neither is compared
  with a real robot (R205).
- T-16's core is right for every 2D rule (R360 closed it); this card prints what it holds and does not change it.
- Seeded random cases find disagreements in what they draw; they say nothing about what they do not draw.
- The committed records at `2ac2596` are what their runs printed; the identities read git's objects only.
- The host gcc 13.3.0 and the SDP's gcc 12.2.0 give this code's integer operations the same meaning (64-bit `int64_t`,
  two's complement, `/` truncating as C99 requires); the host results are the host build's.

UNVERIFIED (not run or not checked):
- That the branch's simd runs on QNX and prints the 2D sections there: A7 compiles and links; no image was built and
  nothing was booted (the first QNX 2D run is T-11's, R361 item 4).
- The full scan's record memory on QNX (plan section 4: 2D 28917368 bytes for a 60000-tick live run on the host's
  x86_64 ABI) and the serial bytes per tick (`plan_arith.txt` section 5, estimates): T-11 measures (R253 on D8.2).
- D7.4's 16384-byte limit for contract-5 files: not built (R362 item 12: T-11's).
- The readers (`host/evidence.py`, a6, the checker's reader, `sim_trace_read.h`, `lab_judge.h`) on 2D sections: the
  list above, for T-12; read, not run.

Deviations from the card and open questions:
1. m-p4 (NEXT 94 item 2): NEXT 94 glosses it as "the printed heading altered"; the plan's m-p4 (section 6.5,
   `plan.md:380`), `mutants.py` and `step2/mutants.txt` define it as "only the first contact record printed" (a `break`
   after the CONTACT line). I kept the defined change, re-anchored ("the same change"), and ran the heading change
   once as information, m-p4h, outside the 15: caught by the same test. If the lead meant the heading change as m-p4,
   `step2/mutant-heading.txt` is that run.
2. A2 after R363: `a2_docs.py` compares the documents with R362 item 11's text alone, so on the final
   `trace-format.md` it prints DIFFERENT for exactly R363's sentence (`step2/a2-2b.txt`). I read A2 as `a2_docs.py`'s
   SAME at step 1 plus `doc_sentence.py`'s DOC=PASS for the sentence R363 added; `a2_docs.py` was not changed.
3. `step2/record.py` changed at the close: it takes `docs/evidence/T-17/close/` as well as `step2/`, and writes
   TMPDIR's value as `$TMPDIR` (the baseline gate is given TMPDIR, `/tmp/...`, which must not be committed). Records
   made before keep their form; none holds TMPDIR's value (`grep -r -l -F "$TMPDIR" docs/evidence/T-17 | wc -l` ->
   `0`, before this commit's staging). Its command line is the
   arguments joined by spaces, so the gate's record shows the `bash -c` text without quotes; the exact command is in
   "Tool versions" above.
4. Stricter than the plan, each with seeds or a planted red: `paths_check.py`'s T1-T4 (`target/` limited to the
   card's three files and added `fixtures2d/` files; `docs/` to the two format documents and T-17's evidence; no
   `host/` file; no older `tests/host/` file changed but `sim_model.py` and `test_t07_grammar.py`), its seeds checking
   each path's own rule, `--planted`; `stamp_check.py` and its planted copies; m-l1 and `core_same.py --planted-2d`
   (step 2, accepted by R363); `doc_sentence.py`; `mutant_heading.py`.

Mistakes this round:
- Step 2 (`step2/notes.md`, accepted by R363): `run_tests.py`'s first try put `-v` before `discover` (no test ran, not
  kept) and read a porcelain line with `strip()`; four faults in my own new tests (a key-name class without digits, an
  assignment pattern matching `==`, a planted text with a line end, a class docstring); `core_same.py` would have
  imported T-16's `identity.py` in place of T-15's, and its first try counted 31 pairs that differed only in the
  driver's name; `mutants-run1.txt` named m-g4's T-07 catch by the wrong tag (13 of 14; the script's tag fixed with the
  reason, the test unchanged).
- Step 2's `notes.md` says the model's grammar and printed section are appended; `parse_scenario` also changed (2
  lines for 8, above). Found at the close by counting the removed lines of `git diff 44774f6 HEAD --
  tests/host/sim_model.py` (2); stated correctly in this report; `notes.md` is a committed record and stays as it is.
- Q-S2-1: my step 2 printed `y_um=0 heading=0` in a 2D run without the full scan's records, values not kept; I raised
  it before changing anything, and R363 ruled no line.
- Step 2b: a here-document import of `doc_sentence.py` with `python3 -I` but no `-B` left bytecode under
  `step2/__pycache__` (ignored by git); found by a status check before the green records; removed.
- Close: I rewrapped a docstring line of `mutants.py` after its recorded run, which would have committed a script whose
  sha256 differs from the one `mutants-final.txt` and `mutant-heading.txt` hold; found by comparing the hashes before
  any commit; undone (that line stays 153 characters).
- Close: `paths_check.py`'s first seeds checked a planted path refused, not refused by its own rule, so T2 and T3 would
  have hidden a missing rule for `docs/` and `host/` items; found by reading the first try's output; tightened, and
  `--planted` shows the seeds see a missing rule. Before its first run, the control's expected owner-commit count was
  wrong (2 for 1); found by reading.
- Close: the report's first A3 text named the wrong driver (`sim_section2d_host.c` for `sim_host.c`'s `scenario`
  command), called the test's 132 rows the plan's table, gave the red run's command without its clone path, and said
  every record was `record.py`'s; found by reading the staged report while the first close suite ran. I stopped that
  run by its task id after about 3 minutes (no process left; its partial output moved to
  `build/t17/suite-close-stopped/`, not committed), fixed the report, made the hash list again and ran the suite from
  the start.

Lessons for CLAUDE.md (owner applies):
- A seed whose path a broader rule also refuses shows nothing about its own rule: check the rule's own reason among
  those printed, and plant the rule's removal once (T-17 paths_check).
- A record names its script's sha256: rewrap or reformat an evidence script before its recorded run, never after
  (T-17 close).
- A record maker writes every environment value it is given as its name, TMPDIR's as well as HOME's: TMPDIR holds a
  temporary path (T-17 close).
- When a NEXT describes a committed mutant in other words than its definition, keep the definition and run the
  described change once as information; report both (T-17 m-p4).

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-17/report.md`
