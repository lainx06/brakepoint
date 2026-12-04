## T-16 report

Card T-16 (`docs/tasks/T-16.md`: R356; R357 the plan ruling; R358 stop 1; R359 stop 1b). Builder: Opus 5.5 / xhigh,
one session from NEXT 86 to NEXT 90 (compactions below). Branch `plant-2d`; master `2ac2596`; not pushed. Host only,
but for the owner's QNX compile (A7): no image, no QEMU, no network. Every result compares the C core with the Python
model (two implementations of one ruled text) and with the committed records it replays; nothing here is a timing
result or says anything about a real robot.

| Step | Exit code | Result |
|---|---|---|
| Plan (NEXT 86) | suite 0 (`suite-plan.txt`) | `d1608c3`; approved with R357 |
| Stop 1 (NEXT 87) | suite 0 (`suite-stop1.txt`) | `dca770d`: a guard test anchors on the 1D x line; R358 = A |
| Stop 1b (NEXT 88) | suite 0 (`suite-stop1b.txt`) | `c27f9ef`: C4, C5, C7 outside the driver's range; R359 = B |
| (1) Tests, core (NEXT 89) | suite 0 (`suite-step1.txt`) | `ebfb281`: 28 tests red, then green; R358; core_same |
| (2) Identity (NEXT 89) | suite 0 (`suite-step2.txt`) | `66ed8db`: IDENTITY=PASS; seeds 11; mutants 7; rules map |
| (3) QNX compile (the owner) | `exit=0` (`close/qnx-compile.txt`) | A7 at `66ed8db` |
| (4) Close (NEXT 90) | suite: `close/suite-close.txt` | this commit: paths, baseline gate, A2's 2000, this report |

Acceptance:
- A1 PASS: `env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/paths_check.py` -> `A1: current
  branch plant-2d; master 2ac2596612b6e98448ea8f9ab1818f3e82420b40; base 2ac2596612b6e98448ea8f9ab1818f3e82420b40;
  from 0a6381631406df7efd10e8938ed3d08e30c6a96f`, no A1 refusal; every commit after `0a63816` (the owner's commit of
  this card) listed: the builder's `d1608c3`, `dca770d`, `c27f9ef`, `ebfb281`, `66ed8db`; the owner's `474395e`,
  `0e6f98b`, `fa29952` listed apart (`close/paths-check.txt`). Its seeds include master moved and another branch, each
  refused (`close/paths-seeds.txt`). This commit's own paths: `... paths_check.py --staged` ->
  `paths_check_staged=PASS (12 staged paths)` (`close/paths-staged.txt`, run with this commit's other files staged;
  that record and the suite's records are staged after it).
- A2 PASS: red first, `step1/red.txt` (`core_tests.py red`, final tests and driver on today's core):
  `RED=PASS tests=28 fail_with_own_tag=28 unexpected=0` (the driver does not build there). Green, `step1/green.txt`:
  `GREEN=PASS tests=28 ok=28`, among them `test_a2_500_seeded_2d_cases_equal_the_model` (500 seeded cases, in every
  suite run, R357 item 5) and T-15's cases `test_c1` .. `test_c8` through C (C4, C5 and C7 moved +50000 mm in y, with
  the model's check that the moved run equals the original with y shifted, R359; its control in C7). The 2000 cases:
  `env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" python3 -I -B docs/evidence/T-16/a2_full.py` ->
  `A2=PASS cases=2000 differing=0 min_coverage=139` at the green step (`step1/a2-full-green.txt`) and at the close
  (`close/a2-full-close.txt`, HEAD `66ed8db`): every tick's state, the 33 true and reported ranges, the contacts
  (tick and id), the goal tick and every entry's result equal.
- A3 PASS: `test_x1` .. `test_x5` (the study's points 1-5 as plan section 6.1 maps them) and `test_x6` (the half step),
  red in `step1/red.txt` with their own tags and green in `step1/green.txt`; sin and cos: `test_t1` (0 and every
  quarter turn), `test_t2` (the 24 octant boundary angles), `test_t3` (the 100000 seeded angles), T-15's A4 sets, equal
  to `sim_model.sin_cos` (same records).
- A4 PASS: every suite run of the card passed (Tests, below); host-test holds `test_sim_core.py`, the fixtures'
  `.expect` files and `test_sim_replay.py`. `git diff 2ac2596 -- tests/host/sim_replay.c | wc -c` -> `0`
  (`close/a4-sim-replay.txt`, its sha256 `d93c4938…` both sides). Stricter (plan section 6.3): `core_same.py` ->
  `CORE_SAME=PASS sections=1293 t07=33 cases=6000`: `sim_replay` and `sim_host` from `2ac2596`'s headers and from the
  branch's give byte-identical stdout, stderr and exit codes on all 1293 sections' inputs, the 33 T-07-form sections
  and 6000 seeded 1D cases (`step1/core-same.txt`); a planted copy (the lease at 11 ticks) `PLANTED=PASS ...
  different=7314` (`step1/core-same-planted.txt`). R357 item 2: `test_n1_the_null_path_gives_the_same_1d_record`
  (500 seeded 1D cases, the `rec2d` path and the NULL path give the same 1D record on every tick), green.
- A5 PASS: `env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/identity.py` -> `IDENTITY=PASS
  folders=142 sections=1293 same=1194 excluded=99 full=1192 scenario=788` (`step2/identity.txt`; A5's form with R357
  item 4's two counts: FULL equal on 1192 of the 1194 SAME sections, the two m12 S6 sections each
  `FULL-EXCEPTION-AS-EXPECTED ... diff:TRACE/STALL`; SCENARIO equal on 788). `--mutants` -> `MUTANTS=PASS mutants=7`:
  brake, lease, range, heading, yaw and trig each `IDENTITY=FAIL` with NOT-SAME sections, width (H = 0)
  `IDENTITY=PASS` (`step2/identity-mutants.txt`). `--seeds` -> `SEEDS=PASS seeds=11` (`step2/identity-seeds.txt`).
  The script is T-15's by copy (R356 item 5), every changed line in `step2/identity-vs-t15.diff`.
- A6 PASS: `env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/int_check.py` -> `A6=PASS files=2`;
  `--planted` -> `PLANTED=PASS planted=22 controls=6` (`step1/int-check.txt`); `test_i1` in the suite.
- A7 PASS: the owner, in the Ubuntu terminal app at the repository root, in a new shell after the suite:
  `. ~/qnx800/qnxsdp-env.sh`, then `make target > build/t16/qnx-compile.txt 2>&1; echo "exit=$?" >>
  build/t16/qnx-compile.txt` -> last line `exit=0`; `git_commit=66ed8dbefdc6d864ca96fefd2b105f5f0c4df771`,
  `git_modified_tracked_files=0`, `elf_check_programs=27`, `elf_check_failures=0` (`close/qnx-compile.txt`,
  `close/build-stamp.txt`). The Makefile's `QCCFLAGS` hold `-Werror` (`Makefile:124`). It compiles and links; nothing
  was booted.
- A8 PASS: the paths check (A1) -> `paths_check=PASS (5 builder commits, 85 paths; 3 owner commits and 0 other commits
  listed apart; base 2ac2596, from 0a63816)`, every builder commit's paths listed; ebfb281's `sim_scenario.h`:
  `parser rules: target/include/sim_scenario.h lines 70-471 at the base found byte for byte`. `--seeds` ->
  `seeds=PASS`: 28 seeds refused as wanted (each path of the plan's list, two of the stricter `target/` rule, the
  parser's block changed, cut short and deleted, another card's commit in T-16's evidence, master moved, another
  branch), the control passes, `--staged` as wanted. The baseline gate at `fbc7860` -> `baseline gate: PASS (every row
  equal, every guarded file unchanged before and after the checker ran)`, `exit=0` (`close/baseline-gate.txt`; its
  command differs from WORKFLOW's in two places, Deviations 1). `make host-test` and `make hero-test` exit 0 before
  each commit (Tests).
- A9: this report.

Tests: before this commit `make host-test` and `make hero-test`, counts as printed in `close/suite-close.txt`. Before
each earlier commit (`suite-plan.txt`, `suite-stop1.txt`, `suite-stop1b.txt`, `suite-step1.txt`, `suite-step2.txt`):
SUITE=PASS, hero-test PASS (56 tests, 0 skipped); host-test PASS with 1694 tests (plan, stop 1, stop 1b) and 1722
(steps 1 and 2; the 28 of `test_sim_core2d.py` came in at step 1), 0 skipped, result lines ending FAIL or ERROR 0; the
tools suites P-01 74, P-01b 35, P-01c 31, S-02 39, SP-01 62, T-01f 3, T-04b 42, T-04d 7, T-04f 4 (each 0 skipped, as
`suite-step2.txt` prints). R311's check printed 0 before each run; R305's kernel-log check found 0 fault lines.

Tool versions and exact command lines: Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2; Python 3.12.3;
git 2.43.0; GNU Make 4.3; host gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1), which builds `sim_replay`, `sim_host` and
the driver; hero-test's nodejs v18.19.1. The owner's A7: QNX SDP 8.0 (`qcc_package=com.qnx.qnx800.host.linux.x86_64.qcc
8.0.0.00121T202510081309L`), the SDP's make 4.4.1 (`close/qnx-compile.txt`). The builder's compile try used the SDP's
`ntox86_64-gcc` 12.2.0 (`step1/compile-try.txt`; a try, not A7). No QEMU. Each record's first line is its exact command.

Hashes: `target/include/sim_core.h` `b90da5ab30e0d4709ae1537d204a6d0689a610104a49b24d97a7d9ad2463a52d`;
`target/include/sim_scenario.h` `da9dc2b417cbda151b98ac97f33b1708ab15d9ef579063f271f9bf69e4e2f99f`; the driver
`tests/host/sim_core2d_host.c` `0873b6e48a10270f5de69f70de039530d9b11bf56d3df26a37f10c03e4fa89fe`; the tests
`tests/host/test_sim_core2d.py` `98dc93513b8700ea5d7216999c63884b5fda248f96a04579cca61587648a670f`;
`tests/host/test_simd_source.py` `2812fe7efdc06faaff7adb17d9ac7a02fc2e905ba4c8d3e346a05341eed33e7e`; unchanged inputs:
`tests/host/sim_replay.c` `d93c4938c31901f06b420d4d32c92b1399fbc5a9ddb1d171f6ecfe3912915906`, the model
`tests/host/sim_model.py` `ad19f7e2a418b558e53d7ae94ae45b9f88ba97b1a35b379851b52356469fff6a`,
`docs/scenario-format.md` `e2d3ed5f82769e8653937a27d04740ff80981057383ee82b5baa37e38c8c7c7c`, T-15's `exclusions.txt`
`daa28674c0b5217d4d68f3ddb7fa6c6bb628729985887d9fd7b16c4eb8b1b529`. The owner's build: simd
`55813363b48b308b637c818dde240b8750392d71017bf3f511b67df7e393f923` (`close/qnx-compile.txt`, every program's sha256
there). The baseline gate's copy `a165110aafe3644d1123a1e34b07e1d4598a094c85b75c5c86bad71b5ce70c1d`, equal to its blob
at `fbc7860`. Every commit's files are in its hash list (`plan-files.sha256`, `stop1-files.sha256`,
`stop1b-files.sha256`, `step1-files.sha256`, `step2-files.sha256`, `close/close-files.sha256`), checked by the suite
after each run.

Commit: this commit (not pushed); before it `66ed8db`, `ebfb281`, `c27f9ef`, `dca770d`, `d1608c3`, all on `plant-2d`.

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout; no escalation. Compactions, counted by
`env -i PATH=/usr/bin:/bin HOME="$HOME" python3 -I -B docs/evidence/T-16/compactions.py
bc3eb13c-0d49-4576-ad90-666eaa83a8e5` (`close/compactions.txt`): `compactions=4 (auto 4, manual 0, other 0)`:
2026-12-04T00:02:55Z at NEXT 86 step 3; 01:43:37Z at NEXT 88 step 2 (plan step 1, after the red run); 02:37:38Z at
NEXT 89 step 2 (plan step 1, records made); 04:01:00Z at NEXT 90 step 3 (the close, while writing `paths_check.py`).
After each, the NEXT, the rulings and the resume note were read again (R339).

R357 item 1, the committed mutants whose catch moves (`step1/mutant-moves.txt`: `MUTANT_MOVES=PASS mutants=16
moved=h1,h2 same=14`):
- h1 (the rear edge of `sim_in_footprint`) and h2 (its front edge): T-02's edge check's replay part caught each on the
  old core (1 problem each) and catches neither on the new, because a run's contact now goes through
  `sim_person_meets` (R357 item 1). Both are now caught by
  `test_sim_core.TestFootprintEdges.test_host_mutants_are_caught` through `sim_host`'s `footprint` command (2 problems
  each on the new core). The new core's two edges are
  `sim_person_meets`'s; `test_sim_core2d.EdgeMutants` `test_e1` (rear) and `test_e2` (front) mutate those and are
  caught end to end.
- The other 14 (T-02's m1-m10, m12, m13, m14; T-03a's m19): every 1D output equal on the two cores and the same edge
  counts, so on these inputs no catch moved.

R358, the test lines this card changes: `tests/host/test_simd_source.py` lines 617-624 (`step1/diffs/
test_simd_source.py.diff`): the wall-free guard's case that anchored on `s->x_um += s->v_um_s / 100;` (a line the 2D
step removes) now anchors on the 2D x line `s->x_um += sim_tdiv(d * cs, SIM_Q30);`, same planted field `last_wall_ns`,
same message; two cases added on the y line and the θ line. Red: `step1/r358-red.txt` (the unchanged test on the new
core: `AssertionError: 0 != 1`, the anchor's count 0, `rc=1`); green: `step1/r358-green.txt` (19 tests ok, `rc=0`).
The guard's code, `RULE_FIELD` included, is not changed (R358). No other line of an existing test file changed
(`close/a4-sim-replay.txt`'s `--stat`); `sim_core2d_host.c` and `test_sim_core2d.py` are new.

Assumptions every verdict depends on:
- The ruled section (`docs/scenario-format.md:249-406`) is the rule. The C was written from it and is compared with
  the model (another implementation of the same text) and with the committed records; the rules map
  (`step2/rules-map.txt`, 12 of 12 subsections cited) shows where each subsection is, not that the code is right.
- The committed records at `2ac2596` are what their runs printed; the identity reads git's objects only.
- The host gcc 13.3.0 and the SDP's gcc 12.2.0 give C's integer operations the same meaning for this code (64-bit
  `int64_t`, two's complement, `/` truncating as C99 requires); the host results are the host build's.

UNVERIFIED (not run or not checked):
- That the branch's simd runs on QNX and prints the same 1D lines there: A7 compiles and links; no image was built and
  nothing was booted (the card runs no QEMU).
- Any 2D result on the target: simd's 2D wiring is T-11's and T-17's.
- T-02's catches of m1-m14 came from QEMU runs of each mutant build (`docs/evidence/T-02/mutation.md`), not re-run;
  m19's catch is T-03a's record, not re-read here.

Deviations from the card and open questions:
1. The baseline gate's command (`close/baseline-gate.txt`, first lines): WORKFLOW's text ends in `rm -rf -- "${D:?}"`
   inside `bash -c`; this session's removal guard refused that command (it ran nothing), and the gate refuses a copy
   of itself inside the tree. Run instead: the copy in a fixed folder under the sandbox's TMPDIR (`<tmpdir>/
   t16-baseline-gate/`), no removal, the copy left there; its sha256 printed equal to the blob's. Question: should
   WORKFLOW give a builder form of the command?
2. `close/qnx-compile.txt` and `close/build-stamp.txt` hold one absolute path each, `git_path=/usr/bin/git` (a system
   program's path the Makefile's stamp prints; it writes the SDP's folder as `<QNX_HOST>` and the home as `~`); no
   path under the home, temporary or Windows-mount folders and no login name (`grep -c -F "$HOME"` 0, `grep -c -w`
   the login name 0, for each). The same line is in 82 committed evidence files (`git grep -l -F 'git_path=/usr/bin/git'
   -- docs/evidence | wc -l`). I committed both, reading NEXT 90 item 2 as the suite's check (home, temporary and
   Windows-mount paths); if the lead reads it as any absolute path, a later commit removes them.
3. Stricter than the plan, each with seeds or a planted red: `paths_check.py` refuses any `target/` file but the two
   headers; `identity.py` has three more seeds (8 -> 11), one for each check R357 item 4 made a pass condition;
   `core_same.py` (added in the plan) replays all 1293 sections; `mutant_moves.py` (added for R357 item 1's list);
   `compactions.py` (the count from the transcript).
4. `paths_check.py` follows plan section 6.3: builder commits after `0a63816` (T-15's are before it) and the parser's
   functions `sim_scenario.h:70-471` byte for byte as at `2ac2596`.

Mistakes this round:
- Stop 1b (accepted by R359, faults of my own uncommitted tests, none changing what a test expects of the plant): X2
  started both runs at tick 0, so no step had v = 0 (now tick 1); A2's generator reached "a contact after the latch"
  in 4 of 500 cases (its latch kind now puts a shelf at the start's front and the person in the footprint later: 33 of
  500); P2's `patch` could not make its temporary file under `env -i` (TMPDIR now passed).
- `mutant_moves.py` run 1 (`step1/mutant-moves-run1.txt`, `MUTANT_MOVES=FAIL ... moved=h2`): my pass condition,
  stated before the run, compared 1D outputs between the cores, which measures whether inputs reach a line, not whether
  a catch moved; h1 reaches no section or seeded case. Changed, with the reason in the script's docstring, to the
  plan's condition (the edge check's replay catch on the old core and not on the new); run 2 and the final record PASS.
- `core_same.py`'s first version replayed the 1279 sections T-15's reader finds complete; the plan says every section,
  so the 14 incomplete ones are replayed too, both records made again.
- The core cited "Today's aisle as the special case" (397-406) by name only; step 2's `rules_map.py`, tried from
  `build/` before step 1's commit, found it; the citation was added before that commit (comment only) and every
  green-side record made again. In the same pass, `sim_polygon_beam`'s comment said um where it returns mm.
- Step 2's notes draft named the scenario-key seed's first section T-07 form; it is the committed form (S-02's
  `e2-crash` `simd.M1`). Fixed before the commit.
- The close: my first try at the baseline gate was WORKFLOW's command as written; the removal guard refused it and
  nothing ran (Deviations 1). My first `paths_check.py` draft followed T-15's script and the card's list, not plan
  section 6.3 (the range and the parser's lines); found by reading the plan before any run of it.

Lessons for CLAUDE.md (owner applies):
- A pass condition for "a catch moved" compares the catching check's result on both sides, not whether the inputs
  reach the changed line (T-16 mutant_moves run 1).
- Run every later step's check on a file before the commit that freezes it: the rules map, a step-2 check, found an
  uncited subsection before `target/` froze (T-16 step 1).
- A close script is written from the plan's section for it, not from the previous card's script (T-16 paths_check).
- In a builder session, WORKFLOW's baseline gate command is refused by the removal guard (`rm -rf` in `bash -c`) and
  the gate refuses a copy inside the tree: put the copy in a fixed folder under TMPDIR, without the removal (T-16).

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-16/report.md`
