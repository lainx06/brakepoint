# T-12 step 5: K1, K7, K2, K3 and K4 of checker-v8-pre (NEXT 109 and 110, item 2; R385, R388; plan step 5)

checker-v8-pre is a working name, not a tag; engineering output, not published (R187). Every result below is from host
runs of the plant's own C core (`target/include/sim_core.h`, through `tests/host/sim_section2d_host.c`) and of the
checker's Python; nothing ran on QNX or in QEMU.

## What this step adds
| File | What |
|---|---|
| `checker8/rules.py` | K1 (D2.2), K7 (D2.3), K2 (D2.4, D1.6, R385 items 15 and 16), K3 (D2.5, R385 item 10), K4 (D2.6, D2.7, R385 items 4-9), each with its D2.11 margin; K5 checker-v7's on the committed forms, `not yet (T-12b: D3.1)` on the new ones (R385 item 14); `NOT_BUILT = "K6, K8: not built (T-12b)"`. On a 1D section K1, K2 and K3 are checker-v7's code with the margins added; K5's block is copied from `checker/rules.py` verbatim (only `k5` renamed `k5_v7`) |
| `checker8/geometry.py` | two functions added for the margins: `person_clearance` (K1) and `polygon_clearance` (K7), as `docs/checker-rules-v8.md` states them |
| `tests/host/fixtures-t12/` | 33 host fixtures (25 plans with their 23 scenario files, 8 one-change edits) and `EXPECTED.txt` (44 expectations); counts from `ls tests/host/fixtures-t12/*.plan | wc -l` (25), `*.edit` (8), `*.scn` (23) and `grep -vc '^#' tests/host/fixtures-t12/EXPECTED.txt` (44) |
| `tests/host/test_t12_rules.py` | 9 tests: every `EXPECTED.txt` line; the folder's listing; the row gate on every fixture; no margin on an INCONCLUSIVE or a "does not apply" (D2.11); checker-v7's K1, K2, K3 and K5 results on 1D rows; the two clearances against float readings; R385 item 15's sweep on the K2 fixtures and on 2000 seeded turning cases |
| `docs/evidence/T-12/v8_list.py`, `v8-list.txt` | R384 item 3's list as R385 item 4 rules it: empty, `LISTED=0`, written by the script from `q-p1-facts.txt` (sha256 checked first) before any v8 code runs on a committed run |
| `docs/evidence/T-12/step5_record.sh`, `step5_mutants.py`, `step5_replay_fact.py`, `step5/` | the records below |
| `tests/host/test_t11b_grammar.py` | R388 item 1: the 23 scenario files named in G3-v5's `V5_FILES`, as R381 item 1 rules |
| `docs/evidence/T-12/lists_search.py`, `step5/lists.txt` | R388 item 2: the tests' listings of committed files, searched |
| `docs/evidence/T-12/next-110.txt` | NEXT 110, verbatim (R317 item 3; sha256 `cf7e64a6...`, as `next.sh` printed) |

## Order: EXPECTED.txt before the rules ran
`tests/host/fixtures-t12/EXPECTED.txt` was written from the plan's table and the plant's own ticks (the plant run alone,
through `sim_section2d_host`, gave the contact, report, goal and standstill ticks) before any rule of checker-v8-pre ran
on a fixture: its sha256 `ca0c9070ab6087e14a6f5cd47567eb67d987bcb77b10720483ead7764e3ceb2a` was taken at
2026-12-08T18:07:37Z (file time 13:07:34 ET); the first run of `tests/host/test_t12_rules.py` on the fixtures was at
13:11:59 ET (`step5/first-run.txt`, copied from that run's output): every `EXPECTED.txt` line held at that first run
(`test_expected ... ok`); its one failure was the test's own 1D plan for `f0.scn` running past that file's 400 ticks,
fixed in the test. The file has not changed since (sha256 above, the same in the commit). The plan says the file is
committed before the test that reads it; NEXT 109 item 2 makes one commit per numbered step, so both are in this
step's commit, and the order is shown by the hash and times above instead.

## Stop 5 and R388
The first suite of this step (named `step5`, 74 files staged) failed one test, G3-v5 of
`tests/host/test_t11b_grammar.py`: R381 item 1 names every committed contract-5 file without an allowance key, and the
23 scenario files of `tests/host/fixtures-t12/` were not named (`stop-5.md`, committed `74be582`). R388 item 1 ruled
option (a): this commit names them in `V5_FILES`, after R381's 18 and in `git ls-files` order, with a comment citing
R381 item 1 and R388. The red is that suite (`stop-5/suite-step5-host-excerpt.txt`, `stop-5/g3-lists.txt`: 41 taken,
18 named, the 23 extra exactly this step's scenario files); the green is this commit's suite (`step5/suite-step5b.txt`).
The step's 74 files were held in `build/t12/step5-held/` while the stop was committed and were copied back before this
commit (`sha256sum --quiet -c docs/evidence/T-12/stop-5/step5-files.sha256`: no line printed). The step's own record
(`step5_record.sh`) ran at HEAD `f088b27`, before the stop. Between `f088b27` and this commit's parent `87933b7`, only
`stop-5.md`, `stop-5/`, `stop5_excerpt.py`, `docs/tasks/T-12.md` and `docs/evidence/release/name-decision.md` changed
(`git diff --name-only f088b27 87933b7`), none of them a file the record reads. So the record was not rerun.

**R388 item 2: the listings searched.** `env -i PATH=/usr/bin:/bin HOME=<home> TMPDIR=<tmp> python3 -I -B
docs/evidence/T-12/lists_search.py <the step's 77 staged paths>` (`step5/lists.txt`). It reads every tracked file in
`tests/host`, `host`, `tools`, `checker`, `checker8`, the Makefile and `docs/evidence/*/tools`, and prints
`LS_LINES 30 LS_TAKING 3 WALK_LINES 70 WALK_NAMING 5`. The script was corrected once before this record, for two
faults of its own. It stopped on a literal git refuses (`/*.scn`, the tail of a folder pattern). It also counted
literals that hold a shell or make variable as pathspecs that take nothing; it now lists them as not evaluated. Read
by hand:
- The three listings that take step files: G3-v5 (`*.scn`, 23 files: named now); T-11b's A7 in
  `tests/host/test_t11b_unchanged.py:112` (`*.scn`, 23 files: each is run through today's and the pre-T-11b
  `sim_section2d_host` and must print the same, and only the allowance files left out are named, so the 23 are compared,
  not pinned; they passed in stop 5's suite); and A5's text guard (`host/a5-check.sh:84`, every tracked file).
- A5's other calls with no literal pathspec or only variables (`host/a5-check.sh:147`, `:154`, `:167`, `:195`) are
  also A5's items over every tracked file: item 4 (an absolute-path pattern, the home folder, the login name, the git
  e-mail), item 5 (no tracked file identical to an SDP file) and item 6 (no licence or key file names). A5 runs on a
  clean, committed tree outside the sandbox (the owner's close step). Here, over the 77 staged files: item 4's
  absolute-path pattern (as `host/a5-check.sh:148` spells it, run with `grep -l -I -E`; not spelled here, T-01f) 0
  files, the home folder 0, the login name as a whole word 0, the git e-mail 0 (the name and the e-mail read at run
  time, never printed); item 6's name pattern (`host/a5-check.sh:195`) 0. Item 5 needs the SDP: UNVERIFIED here.
- The other calls with no literal pathspec or only variables (`host/a5-check.sh:63-66`, `host/freeze_check.py`, the
  Makefile's run and mutant recipes, `tests/host/test_t12_readers.py`'s helper) list build output, `.kev` files, a
  caller's paths, `target/tests/fixtures*/*.scn` or serial logs. None of them takes a file of this step.
- `tests/host/test_t12_geometry.py:473` and `test_t12_rule9.py:127` list `.scn` files in fixed folders (`FOLDERS`),
  none under `tests/host/`.
- The five walkers that name a step folder (`host/baseline_gate.py:386`, `tests/host/test_markers.py:138`,
  `test_t04b_r141.py:332`, `test_t04d_r165.py:243`, `test_t04d_r166_decoder.py:265`) look for a card's `runs/` folders
  or T-01's serial logs. This step adds neither.
- For step 7 (read now, searched again then): A7 in `test_t11b_unchanged.py` also pins exactly 5 committed `.accept`
  logs (`A7-count`), so a committed accept log for the aisle pairs would need its own ruling. G3-v5 takes the six
  `a-f<i>.scn` (R388 item 1).

## Results
All by `timeout 3600 bash --norc docs/evidence/T-12/step5_record.sh` (run 2; every child under `env -i` with PATH and
TMPDIR only), records in `docs/evidence/T-12/step5/`:
- **Red 1** (`red.txt`): a clone of HEAD `f088b27` (step 4; no `checker8/rules.py`) with this step's test file and
  fixtures copied in: `setUpModule (test_t12_rules) ... ERROR` (`FileNotFoundError` for `checker8/rules.py`),
  `Ran 0 tests`, `FAILED (errors=1)`, `exit=5`.
- **Red 2** (`mutants.txt`): the same clone with this step's `checker8/rules.py` and `checker8/geometry.py`, one seeded
  change at a time: `MUTANTS caught=12 of 12`, each by the failure tag it names:

  | Mutant | Change | Named tag (the fixture or test that catches it) |
  |---|---|---|
  | `m-k1-strict` | the person test with `<` for `<=` | `T12-R-k1-corner-K1` (also `k1-edge`) |
  | `m-k7-box` | the polygon test without its edge normals | `T12-R-k7-diag-K7` (also `k7-two`, `k7-vertex`) |
  | `m-k2-stop` | K2's path ends at the stop point (no ray) | `T12-R-k2-paststop-K2` (also the sweep tests) |
  | `m-k2-cast` | `r` without the equality to the cast | `T12-R-k2-beam-edit-K2` |
  | `m-k3-speed` | K3 without the w condition | `T12-R-k3-spin-edit-K3` |
  | `m-k4-onetick` | checker-v7's K4 (one tick at task speed) | `T12-R-k4-quit-K4` |
  | `m-k4-held` | case 3 without the held-speed condition | `T12-R-k4-notheld-K4` |
  | `m-k4-goal` | `J` from TRACE's goal field, not recomputed | `T12-R-k4-goal-edit-K4` |
  | `m-margin` | a margin on every INCONCLUSIVE | `T12-R-margins` (and the 1D comparison) |
  | `m-k1-margin` | K1's clearance without `- R` | `T12-R-k1-stop-K1` (and the clearance test) |
  | `m-k7-margin-oneway` | K7's clearance from polygon corners only | `T12-R-k7-diag-K7` (and the clearance test) |
  | `m-k2-beta0` | R385 item 15's rotation bound set to 0 | `T12-R-sweep-seed` (one seeded case of 2000, `seed-142`) |

  `m-k2-beta0` is caught by one seeded case of 2000 at 16 samples per step: the bound is needed, and the seeded set
  shows it once. Run 1 of the record (`mutants-run1.txt`) caught the same 12; its `failed=` column was empty for tests
  whose failures are subTests (Python 3.12 prints their result lines in another form, T-01d), so run 2 reads the
  `FAIL:`/`ERROR:` headers instead; the catch, decided by the tags, is the same in both runs.
- **Green** (`green.txt`): `Ran 9 tests`, `OK`, `exit=0`.
- **Every fixture's result for every rule** (`results.txt`, 33 fixtures x 6 rules = 198 lines; by
  `awk '$2 ~ /^K/ {print $3}' docs/evidence/T-12/step5/results.txt | sort | uniq -c`): 33 PASS, 32 FAIL,
  12 INCONCLUSIVE, 121 does not apply. Among them: `k1-stop` K1 PASS 288 mm; `k2-aisle` K2 PASS 60 mm; `k2-turn` K2
  PASS 2771 mm; `k2-late` K2 FAIL -140 mm; `k2-passby` K2 PASS, "not applicable: the path never met the person";
  `k2-behind` K2 INCONCLUSIVE, "no tick to judge after the lidar first reported the person (tick 350)"; `k3-turnstop`
  K3 PASS 0 ticks (the plant brakes at both limits from the lease's expiry, so the latest standstill the rule allows,
  455, is the standstill); `k7-two` K7 FAIL 0 mm, id 2; `k7-diag` K7 PASS 0 mm, id 1.
- **R384 item 3's list** (`v8list.txt`): remade by `v8_list.py`, `cmp` with the committed file exit 0, `LISTED=0`.
- **Why `sim_section2d_host`** (`replay-fact.txt`, by `step5_replay_fact.py`): the replayed `d-turn` section's
  SCENARIO line says `mode=replay`; the row gate refuses it ("the LAUNCH line is not once, right after SCENARIO" with
  the REPLAY line, "simd.R is not a live run (mode=replay)" without it).

**For the lead (wording, not a result change):** the rules document gives every K4 FAIL the note "not applicable: no job
point" (K4, "Margin"), and the code prints it as written; on `k4-slow` the job point exists (the goal at tick 743) and
the FAIL is "never at task speed". A wording for T-12b's amendment list ("not applicable: a FAIL").

## How the fixtures are made, and where this departs from the plan's words
1. **Sections from `sim_section2d_host`, not `sim_replay2d`.** The plan (section 6) says the sections are made by
   `tests/host/sim_replay2d.c`. A replayed section is a replay: its SCENARIO line says `mode=replay`, and checker8's
   row gate refuses it in a live run, as it must (`step5/replay-fact.txt`, by `step5_replay_fact.py`). So each
   section is made by `tests/host/sim_section2d_host.c` (T-17's driver: one live run through the core, printed as
   simd prints it, the T-07 form with the full scan), and read through the row gate inside a made-up live run, as
   `tests/host/test_t12_readers.py` does.
2. **Plans and edit files, not accept logs and edited sections.** A fixture is `NAME.plan` (its scenario file and the
   commands of the run: `accept FROM TO EVERY V W`, `fault K F2|F3|F8 SENT`, `run FAULT at_tick=N`) or `NAME.edit`
   (`base NAME` and one change: `drop`, `set` or `insert`, each of which must match exactly one line and change it).
   The sections are made at test time; no section is committed. The plan's table names "-edit" fixtures for poses the
   plant cannot make; three of them the plant does make, so they are made runs instead: `k1-corner` (the touch is exact,
   `e_a = 150000`, `e_b = 200000`, R = 250000 um), `k7-diag` (100 um apart in `x + y`, 70 um along the edge normal; the
   plan's 1 um needs an edit; both give margin 0 mm, and the boxes overlap, which is what `m-k7-box` needs), and
   `k3-turning` (the run ends while the yaw rate still brakes at its limit). Added beside the table: `k1-stop` (the
   base of `k1-nearmiss-edit`), `k2-unseen` (K2 does not apply), `f8-after` and `f8-ham-edit` (K3 on F8 rows and
   R345 Q-S2-2's supervisor rule), `k5-new` (K5 on a new form). `k4-person` has the person appear at tick 470, after the
   tick (453) where the gap alone is below `D_job`, so it shows R385 item 5.
3. **Mutants as text replacements, not patches.** The plan's table describes each mutant as a committed patch applied
   with `patch --fuzz=0`; `step5_mutants.py` gives each as an exact text that must occur once in the file, with its
   replacement (step 4's form), so a mutant pins only the text it changes (T-07's lesson on `--fuzz=0` context lines).
   Each counts only when the run fails with the failure tag it names (the named fixture's test ran and failed). Three
   mutants are added for checks the table does not name: `m-k1-margin`, `m-k7-margin-oneway` and `m-k2-beta0` (R385
   item 15's rotation bound set to 0).
4. **K3 FAIL on a 1D row is an edit.** The plant takes no command after F2 (`sim_section2d_host`'s accept entries after
   the fault leave no ACCEPT line), so the 1D comparison's K3 FAIL row is `f1.scn` with tick 300's speed held at tick
   299's (`set 3 1120000 TRACE 300`), as checker-v7's own tests make theirs.

## Readings of the rules document
- **K4's judged span** (D2.10: "judged up to `J`, `E` or `ticks_total`"): it ends at `J` when no excuse came before it
  (case 2's `R_t <= J`), else at the tick before `E` (case 3's `R_t < E`), else at `ticks_total`; "never at task speed
  in the judged span" is `R_t` not in it, and the top speed is taken over it. A cruise row has no job point (D2.6 (a)),
  so its FAIL never says "the job point never reached".
- **K2's `r` when the footprint meets something at the measured tick.** "The scan" gives every beam 0 then. The checker
  counts every beam as finding the person, at range 0, when the footprint meets the person (alone, or with an obstacle:
  R385 item 16's tie rule), and none when it meets only obstacles (the obstacle's 0 is below the person's range). No
  fixture reaches this: it comes only after a contact.
- **R385 item 15's sweep** (`Sweep` in the test): the plant's braking motion sampled 16 times per step (the front centre
  on the straight line between the plant's integer poses, the heading turned linearly and rounded to the nearest binary
  unit, the plant's sine and cosine), then every 1 mm along the final ray where it can still reach the person, each
  sample tested exactly (fractions over `16 x 2^30`). The test asserts that no sample at a distance below the
  construction's `gap_k` meets the person, which is the construction never being the larger.
- **K5 on a new form** returns `not yet (T-12b: D3.1)` only after "does not apply" (no `f4_at_tick`), as on every form.

## R384 item 3's list (v8-list.txt)
R385 item 4 (Q-K4a (a)) and item 5 (Q-K4b (a)) are, in `q_p1_facts.py`'s names, the reading `rec-present` (excuse faults
F2 and F3; `J_present`), with `CHANGES reading=rec-present: 0`. That script's comment labels this reading "Q-K4b (b)";
the plan's section 9 letters the person = 1 reading (a), which R385 item 5 chose. The reading `rec` also gives 0.
`v8_list.py` checks `q-p1-facts.txt`'s sha256 (`de805a87...`, plan section 2) and copies the block; `step5/v8list.txt`
remakes the list and compares it with the committed file.

## UNVERIFIED and not done here
- The rules on the committed runs (A4, `DIFF=0 LISTED=0`, `DIFF_V7`), the aisle pairs (A5), A7 and A8: step 7.
- The report's sentences and margins in print (`checker8/report.py`): step 6. The R53 independence copy for `checker8/`
  waits for `checker8/check.py`, as step4.md says.
- The fixtures are host sections of made-up live runs; no simd run on QNX has made these scenarios. No new-form lab run
  exists (R385 item 17).
- Timing: none; nothing here is timed.
- A5 (`host/a5-check.sh`) on this commit: the owner's close step; only its text item was checked here.

## Commands
- `timeout 3600 bash --norc docs/evidence/T-12/step5_record.sh` (run 2; run 1's mutant output is
  `step5/mutants-run1.txt`): `red.txt`, `mutants.txt`, `green.txt`, `results.txt`, `v8list.txt`, as above.
- `env -i PATH=/usr/bin:/bin TMPDIR=<tmp> python3 -I -B docs/evidence/T-12/step5_replay_fact.py` (`replay-fact.txt`).
- `python3 -I -B docs/evidence/T-12/v8_list.py > docs/evidence/T-12/v8-list.txt` (the committed list).
- R388 item 2's search: the `lists_search.py` command above (`step5/lists.txt`).
- The suite before this commit: `step5/suite-step5b.txt` (run after this file was written; its result is in that
  record and in the commit message). The first suite of this step, `step5`, is stop 5's red (`stop-5/`).
