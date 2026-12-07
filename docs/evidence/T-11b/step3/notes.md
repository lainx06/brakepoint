# T-11b step 3: the generator and the allowances (NEXT 104 item 3; R374; plan section 10 step 3)

Builder notes. Nothing here was run on QNX. Each claim names its record in this folder; each record holds its
command, the sha256 of its inputs and its output.

## What this step changed
- **`target/include/sim_allow.h`** (new, plan section 4 "The generator and the schedule"): `sim_mix`, `sim_splitmix`,
  `sim_draw(seed, stream, i, lo, hi)`, `sim_log_delay(sc, n)`, `sim_age_raw(sc, k)`, and the two bounds
  `sim_delay_bound` (F5's `delay_max`) and `sim_age_bound` (the version-3 status's `age_max_ticks`). Integers only, no
  clock, no I/O. Included by `sim_core.h`.
- **`target/include/sim_core.h`**, new lines only, each outside the pinned contexts (`pins-check.txt`):
  - two fields at the end of `struct sim`: `log_n` (the writes the log has accepted) and `age` (the current L_k);
  - `sim_rule_log_accept`: after the record is made, in an allowance run, `log_n++` and `due = tick + d_n`. A write
    refused with `EAGAIN` returns before this point, so it takes no n; a write whose LOG record is lost still does;
  - `sim_age_next` (new): L_0 is tick 0's raw age, then L_k = min(raw, L_(k-1) + 1), kept in `s->age`;
  - `sim_rule_sample`: after the base block and before the F6 block, in an allowance run, `lat = sim_age_next(s, k)`
    and the reading taken from it as the base block does. F6's block then replaces the reading, so F6 wins, and the
    chain of ages goes on under F6. `lat` is then handed to `sim_rule_sample_2d`, so the scan shares L_k;
  - the version-3 status: after the pinned `age_max_ticks` line, in an allowance run, `sim_age_bound`;
  - F5: a second block after the old one, at tick 0 in an allowance run when `delay_max` is 1 or more; its print
    branch, `FAULT 0 F5 delay_max=<n>`, comes before the old one;
  - `sim_print_head`: an allowance file's SCENARIO keys come from `sim_scenario_format_allow`. The one changed old
    line is the SCENARIO `fprintf`'s argument (`keys` became `shown`); its format string, which is pinned, is
    unchanged.
- **`target/include/sim_scenario.h`**: `SIM_SCENARIO_ALLOW_LINE_MAX` (16384) and `sim_scenario_format_allow` (new,
  after `sim_scenario_format`). It takes `sim_scenario_format`'s keys, leaves out `lidar_latency_ticks=0` and
  `log_latency_ticks=0`, and puts the allowance keys in before ` plant=2d` (2D) or ` robot_length_mm=` (1D). Every key
  name comes from `sim_key_names` and `sim_allow_key_names`, so no pinned literal is spelled again.
- **`tests/host/sim_model.py`**, written from the documents, not from C:
  - `parse_scenario` reads the override keys as lists and needs no `lidar_latency_ticks` in an allowance file;
  - `Run.sample` takes its latency from `Run.lidar_lat` (L_k in an allowance run);
  - appended: the generator, `log_delay`, `age_raw`, `applied_age`, `ages`, `delay_max`, `age_max`, `allow_faults`,
    `allow_keys_text`, `allow_text`, `random_allow` and `random_allow_log_writes`.
- **Tests (new):**
  - `tests/host/t11b_host.c`, the driver: `splitmix`, `draws`, `sched` (the core's d_n, the write after an `EAGAIN`,
    L_k, `age_max_ticks`) and `head`;
  - `tests/host/test_t11b_gen.py` (GEN-known, GEN-doc, GEN-draws);
  - `tests/host/test_t11b_allow.py` (A4: 1000 seeded runs, and 11 named cases);
  - `tests/host/test_t11b_unchanged.py` (A7).

  Each test file's docstring says what it checks.

## Records
- **Red runs.** All three on `bf8c277`'s code. Two were made in the tree before the code was written, the third in
  a copy:
  - `red-1.txt`: the new tests with `bf8c277`'s model, in the tree before any code. Both new modules stop in
    `setUpModule`, where gcc finds no `sim_allow.h`. A7's three tests pass, as they must before and after.
  - `red-2.txt`: the same, with the model's allowance run applied, in the tree before any C. 18 tests, 15 failures:
    3 GEN-build and 2 A4-build (no `sim_allow.h`), and 10 A4 sections that differ from the model's at their SCENARIO
    line (5 of them also stopped at rc 4, where the old core refused a delayed LOG line). After this run,
    `test_t11b_allow.py` changed twice: A4-long was rebuilt from T-17's d-max (see A4-long below), and one line was
    rewrapped.
  - `red-3.txt`: the red run of the committed test files (CLAUDE.md lesson P-01c), made with `red_copy.py`. Its copy
    holds `target/` and `docs/scenario-format.md` from `bf8c277`'s tree and the working tree's `tests/host/`. 15 of
    the 15 red-first tests FAIL: GEN 3 and A4 2 by build (no `sim_allow.h`), A4 10 at the SCENARIO line. A7 is not run
    there; it reads git, which the copy is not.

  Every A4 section's red shows its first difference, the SCENARIO line. The deeper catches (TRACE, LOG, F5, the
  status, the scan) are each shown by a mutant below.
- **`green.txt`**: every T-11b test module (`test_t11b_*.py`, the step-2 grammar module included). 23 tests OK.
- **`pins-check.txt`**: PINS=PASS. Every pinned literal's count is unchanged in all eight files. The 27 patch hunks
  not found are the same 27 as in `../step2/pins-check-3.txt`, all from before T-11b.
- **`identity-t15.txt`**, **`identity-t16.txt`**: IDENTITY=PASS, both with T-11's close counts (sections=1293
  same=1194 excluded=99; T-16's full=1192 scenario=788).
- **`core-same.txt`**: T-17's `core_same.py`, CORE_SAME=PASS (sections=1293 t07=33 cases=6000 scenario=7293
  replay2d=7293).
- **`measure.txt`** (plan section 5, T-12's list item 5: "the step's test measures it"): the widest allowance file,
  T-17's d-max with every allowance key at its widest (256 overrides of each kind), is 12907 bytes. Its SCENARIO line
  is 13145 characters, C's equal to the model's; `SIM_SCENARIO_ALLOW_LINE_MAX` is 16384.
- **`mutants.py`** and **`mutants.txt`**: 20 mutants, each caught by its named test and tag; the controls ok.
  MUTANTS=PASS caught=20/20.
  - The plan's 12, with their names in the script: `m-streams`, `m-shift`, `m-range`, `m-logover` and `m-ageover`
    (an override not winning), `m-min`, `m-plus0`, `m-l0`, `m-eagain`, `m-record`, `m-f5`, `m-agemax`, `m-f6order`.
  - Added: `m-mix`, `m-scan` (the scan not sharing L_k), `m-v4key` (the SCENARIO line keeping a v4-only key), two in
    the model (`m-model-stream`, `m-model-min`), and two that show A7 sees a change to a run with no allowance key
    (`m-allow-all`, `m-f5-all`).

  A trial before the record also gave 20/20 (`build/t11b/s3/mutants-try.txt`, not committed).
- **`float-check.txt`**: T-15's `float_check.py` on this step's model. A7=PASS findings=0 allowed=10 (the 10 are
  the old `random_case`'s, compared with 2ac2596's).

## Suite run 1: FAIL, and the fix
- `../suite-step3.txt` is the summary of the suite on this step's first files. SUITE=FAIL: hero-test PASS (56), and
  host-test 1853 ran with 2 failures, both in `test_t15_float_check` (T-15's A7: the model has no float and no
  `random()`):
  - `A7-model: float_check.py exit 1, last line 'A7=FAIL findings=6 allowed=10'`;
  - `A7-planted` (its unplanted copy found `float,random`).

  The six findings were the three draws of `random_allow` in `tests/host/sim_model.py`: `rng.random() < 0.75`,
  `< 0.3` and `< 0.25`. Each is one float literal and one `.random()` call. The raw host log
  (`build/t11b/suite-step3-host.txt`, sha256 in the summary) is not committed: its tracebacks hold two absolute-path
  lines.
- **The fix:** the three draws are now integer ones in the same proportions: `rng.randrange(4) < 3`,
  `rng.randrange(10) < 3`, `rng.randrange(4) == 0`. No rule of the model changed; only how a random case is made.
  The red is suite run 1. The green is `float-check.txt` and the suite's run 2 (`../suite-step3-run2.txt`).
- **Why it was missed:** T-15's float check reads the whole model file. I did not run it before the suite. CLAUDE.md's
  lesson "Run every later step's check on a file before the commit" covers another card's check of a shared file
  too.
- **Remade after the fix:** every record above that names `sim_model.py`: `green.txt`, `pins-check.txt`, both
  identities, `core-same.txt`, `measure.txt`, `red-3.txt` and `mutants.txt`. Their results are the same as before
  the fix. `randrange` takes the generator's values in another way from `random()`, so A4's 1000 seeded runs are
  other cases now; A4-kinds still holds.

## Differences from the plan
- **A4's replay driver.** Plan section 6 names `sim_host replay-new`. A4 uses `tests/host/sim_replay2d.c`, T-17's
  replay driver, unchanged. It gives a 2D run the full scan, as simd does, so the 2D TRACE lines carry the 33 beams
  that share L_k. Its header says that on 1D inputs it prints what `sim_host replay-new` prints, byte for byte.
- **One mutant script per step**, as in step 2 (`step3/mutants.py`).
- **The mutant copies.** The A7 mutants (`m-allow-all`, `m-f5-all`) run in a shared local clone of the repository
  (`git clone -q --shared`), with the working tree's `target/`, `tests/host/` and `docs/scenario-format.md` copied
  over it. A7 reads the old headers at `481be7f` and the committed `.scn` files from git. Each clone is about 650 MB
  and is removed after its run. The other mutants use step 2's plain copy.
- **The plan's list of what A4 names, against the tests:**
  - d_n = 0: A4-d0;
  - d_n = 100: A4-d100;
  - the monotone rule cutting an override: A4-cut, the document's example at tick 10;
  - a drop of many ticks: A4-drop;
  - F6 across an age step: A4-f6;
  - the status: A4-status;
  - an override beyond the bounds: A4-beyond;
  - n past the last write: A4-unused.

  Added: A4-f5 (F5 from overrides alone, none at 0), A4-lostrec (66000 writes, past the 65536 records the core keeps,
  each still with its own n) and A4-long.

## Found on the way (information)
- With `env -i PATH=/usr/bin:/bin HOME=...` and no TMPDIR, Python's `tempfile` found no writable system folder in
  the sandbox and made the tests' temporary folders at the repository root (red-1's gcc line shows
  `<repo>/tmp...`). Each was removed by the test's `TemporaryDirectory`, and `git status` showed none left. The suite
  runs through `make`, unchanged.
- Two edit scripts were fed to Python and `cat` by terminated heredocs. CLAUDE.md's rule forbids unterminated ones,
  so these were within its letter. Every later script was written to a file first.

## Not done here
The suite on this step's files and the commit: `../suite-step3-run2.txt` (run 1: above).
