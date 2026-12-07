# T-11b step 4b: R375's two accepted items (NEXT 105 item 3; R375 T11-01 and T11-02)

Builder notes, 2026-12-07. Nothing here was run on QNX. Every record named here is in this folder and names its
command and its inputs' sha256. R375 is `docs/evidence/T-11/triage-T-11-r1.md` (T11-01 "Accepted, hardening";
T11-02 "Ruling, no code change").

## What changed
- **`target/include/run_faults.h` (T11-01).** `rf_scenario_check` now reads the 2D keys' values by T-17's G2-G11
  (`docs/evidence/T-17/plan.md` section 6.1), with simd's reason texts and in simd's order: the count of obstacles
  (G2) before an obstacle's numbers (G7), the numbers before the turn test (G8, G9), the goal's four numbers (G10)
  before their order (G11). G1 (a repeated key), G12 (OR8) and G13 (`missing_goal`) were already there.
  - New: seven limits (`RF_POS_MAX_MM` .. `RF_POLY_VERTICES_MAX`, each naming its `SIM_` constant), `rf_numbers`
    (`sim_parse_numbers`' grammar), `rf_turn` (`sim_turn_test`'s rule, the same three results), the obstacle count and
    six cases of the key switch. They are written in the header from `sim_scenario.h`'s rules; the runner still
    includes no simulator code (`test_run_faults.py`'s A2-runner-header: `stddef.h`, `stdio.h`, `string.h` only).
  - The file's opening comment gains one line. **One old line changed:** the check's comment ended `* and after
    T-11. */`; that line now goes on to say the 2D keys are no longer read by name only (its statement "Every other
    key is read by name only" would be untrue otherwise). `git diff -U0` lists no other removed line in `target/`.
  - The `default:` case's comment ("read by name only") stays true: it now covers the 1D keys alone.
- **`docs/trace-format.md` (T11-02).** Three lines appended at the end of T-11b's addition, one sentence:
  "The runner's exit code (R375, T11-02): it is the first failure's, and 9 only when the overflow is the only one; a
  run whose HAM attach failed (8) or whose simd failed (4) keeps that code, and its EXIT line still shows
  `restarted_pid=overflow`." The runner is unchanged (T11-02 rules no code change).
- **`tests/host/test_t11_reader.py`.** R3's two 2D files (a malformed goal, `robot_heading_mdeg=x`) moved to the new
  R6, with R375 as the reason (in the docstring and on R3's list): the runner now refuses them with simd's reason. R3
  keeps its four 1D files and its expectation. New: R6 (31 files, each breaking one of G2-G11, at its edges; simd's
  reason word checked as well), R7 (10 files with two faults, a 2D value fault before or after another the runner
  reads, T11-01's own case both ways), R8 (600 seeded files, one seeded 2D line each; both accept, or both refuse
  with the same reason; the seeds reach every reason but G2's and an accept). R2 gains five valid 2D edge files.
- **`tests/host/test_t11b_exit_order.py` (new, T11-02).** X1-X4 and M1, as its docstring says. X3 runs the runner's
  own text from its last two statements before `report:` to `return rc;`, with T-07b's report harness
  (`test_t07b_runner_report.py`, imported): the overflow alone exits 9; the HAM attach failure with an overflow exits
  8; simd's failure with an overflow exits 4; neither exits 0; the HAM and EXIT lines show `restarted_pid=overflow`
  in each overflow case only.
- **`../doc_check.py` (A2), see "A2" below.**

## Red, then green
- **`red.txt`:** the two test modules, final, on HEAD `d6abf83`'s `run_faults.h` and `docs/trace-format.md`.
  - `test_t11_reader` 39 failures: R6 31 of 31 (the runner accepts each; simd refuses with the expected word), R7 7
    of 10, R8 at its first differing seed (the test stops there).
    - R7's three that pass on the old code are those where the first fault is one the runner already read (T11-01's
      F6 fault first, an F7 fault first, a repeated key first): there both readers already agreed.
  - `test_t11b_exit_order` 1 failure: X4 (the sentence is not in the document).
    - X1-X3 pass on the old code, as they should: T11-02 is a ruling with no code change, and they pin today's order.
      M1 shows each of them failing on planted copies.
- **`green.txt`:** the two modules and the six others that read `run_faults.h` or build against it
  (`test_run_faults`, `test_runner_source`, `test_t11b_grammar`, `test_t11_launch`, `test_t11_run_prefix`,
  `test_t07b_runner_report`): all exit 0 (63 tests).

## A2 (`../doc_check.py`): a builder's choice, for the lead
- A2's check (plan section 6, step 1) expects each document to be its old text plus the plan's ruled block, byte for
  byte, and nothing else. R375 and NEXT 105 item 3 order one more sentence in T-11b's addition to
  `docs/trace-format.md`, so the unchanged script gives A2=FAIL on the new document.
  - **`doc-check-head.txt`:** HEAD's `doc_check.py` (copied out with `git show` to `build/t11b/s4b/`; its git blob
    id is HEAD's, `d776abf6`) on the new documents: `DIFFERENT (706 lines, 703 expected)`, A2=FAIL. This is the red.
- **The change:** `doc_check.py` gains `R375_LINES`, the sentence's three lines naming "R375 T11-02, NEXT 105 item
  3"; the expected `docs/trace-format.md` is the old text, the ruled block, then those lines, each once and
  unchanged. Two planted copies are added: a word changed in the sentence, the sentence dropped.
  - `doc-check.txt`: A2=PASS (`SAME (706 lines; the 36 ruled lines after line 667, then 3 of R375 T11-02, NEXT 105
    item 3)`). `doc-check-planted.txt`: PLANTED=PASS (seven planted copies, each A2=FAIL for its own reason).
- The ruling names the sentence's content, not its words, so the words are the builder's. This follows R379 item 2's
  form (a named list of ruled changes, a planted change shown failing). If the lead prefers another form (the
  sentence elsewhere, or A2 judged at step 1's commit), the change is `R375_LINES` and the two planted cases.
- Step 1's A2 records stay step 1's: they were made with the script before this change, whose sha256 they name.

## Pins
- **`pins-check.txt`:** PINS=PASS. `run_faults.h` 23 pairs, 23 the same; `docs/trace-format.md` only appended to;
  R379's two RULED rows, no CHANGED line. **`pins-planted.txt`:** PLANTED=PASS.
- Searched before the change (NEXT 105 item 5): the tests and evidence scripts that read `run_faults.h`,
  `runner.c`'s exit lines and `docs/trace-format.md` (`git grep`). No test reads the text of T-11b's addition's
  tail; T-11's E2 (`test_t11_launch.py`) pins `runner.c`'s `rc = 9` lines, which this step does not change.

## Mutants
- **`mutants.py`:** step 4's runner with this step's list, `docs/trace-format.md` copied as well, and no clone (no
  named test reads git).
- A try into `build/` gave 21/21. It showed one fault of the script, fixed before the record: the control loop made,
  and removed, a shared clone with no test to run in it.
- **`mutants.txt`:** MUTANTS=PASS caught=21/21 control=ok. Each catch is its named test's own tag, from what the
  mutant changed (the two R8 catches: seed 52, an obstacle of four numbers; seed 1, a goal of three).
  - Each 2D rule loosened (G2's count, G3-G6's limits and steps, G7's count, evenness, trailing comma and number
    limit, G8, G9's collinear test, G10's count, G11's two orders): R6, or R8 for the two that only a seed meets
    (an obstacle of four numbers; a goal of three).
  - The obstacle count read after the numbers: R6 (a malformed 17th obstacle). The heading's rule skipped outside a
    contract-5 file: R7 (OR8 would refuse first). A hexagon refused: R2.
  - The 9 set whatever the earlier code: X2 and X3. The attach failure jumping past the overflow's measure: X1. The
    sentence changed: X4.

## Compile try
- **`compile-try.txt`:** `../step4/compile-try.sh` on `target/runner/runner.c` and `target/runner/ham_setup.c`: both
  exit 0 with the SDP's `ntox86_64-gcc` 12.2.0 and the lab's warning flags.
- **`includes.txt`:** every line of `target/` that names `run_faults.h`. `runner.c` and `ham_setup.c` include it;
  `run_launch.h` includes it too, and only `runner.c` includes `run_launch.h` (`includes-launch.txt`);
  `run_snapshot.h` names it in a comment. So the two compiled files are every target source that
  builds `run_faults.h`.

## Suite
- `suite-step4b.txt` is `../suite_summary.py`'s summary of the run before this commit (`../suite.sh`, R311 before,
  R305 after; `make host-test`, then `make hero-test`); `suite-step4b-{host,hero,times}.txt` are its records and
  `step4b-files.sha256` the hash list it checked after the run. The result is in those records, not here.

## Not shown here (UNVERIFIED)
- The runner on QNX: the owner's `make target` and step 5's block are the first build and run of this code there.
- X3 runs the runner's own decision lines and report on the host with T-07b's stand-in values; the values the
  runner computes on QNX (the overflow itself) are T-11's E1 (`test_t11_launch.py`) and the block's.
