# T-11b step 2: the grammar (NEXT 104 item 2; R378; plan section 10 step 2)

Builder notes. Nothing here was run on QNX. Each claim names its record in this folder; each record holds its
command, the sha256 of its inputs and its output.

## What R378 ruled, and what this step did
- **Start.** The code half of `wip.patch` (its first 650 lines: `target/include/sim_scenario.h`,
  `target/include/run_faults.h`, `tests/host/sim_model.py`) applied with `patch -p1 --fuzz=0` to `7b738ee`'s tree,
  whose three files equal `6f33813`'s (`git hash-object` against `git rev-parse 6f33813:<path>`, printed before the red
  run). The three results equal `wip-files.sha256`'s lines (`sha256sum -c`, three OK). The code is stop 2's v2 work,
  unchanged.
- **R378 item 1, the four older cases.** Each keeps its file; its name and expectation move to OR3 at line 6, with a
  comment giving R373 item 1, R374 item 1 and R378 (the form of the R346 Q-D8 and R362 item 10 comments beside them):
  - `tests/host/test_t07_grammar.py`: `unknown-seed` → `or3-seed`, `unknown-log-delay-min` → `or3-log-delay-min`,
    `unknown-lidar-age-max` → `or3-lidar-age-max`. The expectation is simd's whole OR3 line for line 6 (`OR3_LINE6`, a
    new constant): `line 6: lidar_latency_ticks is v4-only; an allowance file gives lidar_age_min and lidar_age_max
    (v4_key_in_v5_file, OR3)`; the test's `assertIn` finds it in simd's output.
  - `tests/host/test_t17_grammar.py`: `2d-seed-unknown` → `2d-seed-or3`, `(6, "v4_key_in_v5_file")`.
  - `unknown-other` added to `test_t07_grammar.py`: the v5 base file plus `colour=1`, expecting `unknown key 'colour'`
    (R326 item 2's kept guard). It is not a red-first change.
- **R378 item 3, G1's three rows.** G1 (`tests/host/test_t11b_grammar.py`'s `TABLE`) already held one row of each kind
  at stop 2. They are:
  - a repeated allowance key: `R-dup seed twice` `(12, duplicate_key)` and `R-dup lidar_age_min twice`
    `(11, duplicate_key)`;
  - an allowance key in a contract-4 file: `OR8 contract_version=4 and an allowance key` (`lidar_age_min`,
    `(10, v5_key_in_v4_file)`);
  - an allowance key in a file with no `contract_version` line: `OR8 seed in v4` and its six siblings, one per key
    (`(9, v5_key_in_v4_file)`).

  Added, stricter (CLAUDE.md: an unrequested change may only make checks stricter, and comes with tests):
  - the three keys that had no repeated row: `R-dup lidar_age_max twice`, `log_delay_min twice`, `log_delay_max twice`;
  - `OR8 <key> with contract_version=4` for each of the seven keys;
  - **G1-older**, a new test (`test_g1_as_an_older_key`). R378 item 3 says "refused as every other repeated key is,
    same reason and line"; G1 compares only (line, word). G1-older checks each of the three kinds against the older
    v5 key `f8_at_tick` at the same place: simd's and the runner's line equals the line they print for `f8_at_tick`,
    byte for byte but for the key's name, and the model gives the same (line, word). That is 19 subtests: 5 repeated
    keys (the keys that do not repeat) and 7 keys in each kind of contract-4 file.
- **Also changed in the test file:** its docstring now names G1-older and corrects G3's line. It had said "no
  allowance key in any; the 19 contract-5 files accepted", which R378 item 2 records as wrong. Its new words: the two
  S-02 scratch files refused before and after, each reason named; the other 17 taken. One line of 122 characters
  (`REDUCE`'s `missing_key` pattern) is now wrapped. G1 has 100 rows (90 at stop 2).

## Records
- `r378-red.txt`: the three grammar modules (`unittest discover -p 'test_t*_grammar.py'`, 18 tests) with the new
  tests on `6f33813`'s code. exit=1, 123 failures: `test_t07_grammar` 3 (`or3-seed`, `or3-log-delay-min`,
  `or3-lidar-age-max`, each finding simd's old line, for example `ERR line 10: unknown key 'seed'`), `test_t17_grammar`
  1 (`2d-seed-or3`), G1 97 of 100 rows (every R-dup and every new OR8 row among them), G1-older 19 of 19, G2 1, G3 2.
  `unknown-other` is not among the failures: Python 3.12's `-v` prints a subtest only when it fails, so it passed.
- `r378-green.txt`: the same command with the code applied. 18 tests OK, exit=0.
- `pins-check-3.txt`: `pins_check.py` on this tree. PINS=PASS. Its output from the `pins_check:` line on equals
  `pins-check-2.txt`'s (stop 2's v2): `diff` printed nothing.
- `mutants.py` and `mutants.txt`: 16 mutants, each caught by its named test and tag, and the control ok.
  MUTANTS=PASS caught=16/16. Four are the plan's grammar mutants (`m-or2-sim`, `m-or2-rf`, `m-dupo-sim`,
  `m-tick-sim`). The others cover each reader: `m-or2-model`, `m-dupo-rf`, `m-tick-rf`, `m-miss-sim`, `m-allow-sim`,
  `m-pair-sim`, `m-many-rf`, `m-names-rf` (G2) and `m-seed-model`. Three are for R378 item 3's rows, caught by G1 and
  G1-older: `m-or8-sim`, `m-or8-rf`, `m-dupkey-sim`. A trial run before the record gave 16/16 too
  (`build/t11b/s2/mutants-try.txt`, not committed). After the trial, one line of the script was rewrapped (124
  characters); the recorded run is of the rewrapped script.

## Differences from the plan
- Plan section 6 names one `docs/evidence/T-11b/mutants.py` for the card. Each step has its own script under its
  folder (`step2/mutants.py`), so a later step's mutants do not change the script an earlier record names.
- The plan's A3 line "the 19 contract-5 ones accepted" and section 0: corrected by R378 item 2. G3 tests 17 taken and
  the two S-02 scratch files refused, as stop 2 found.

## Not done here
The suite on this step's files and the commit: `../suite-step2.txt`. R378 item 5: that suite run is the one that
counts.
