# T-11b stop 4: REJECT (NEXT 104 items 3 and 6; plan section 10 step 4; R374 item 2)

Builder stop, 2026-12-07. Nothing here was run on QNX. Step 4's work is not committed as code: it is
`step4/wip.patch` (sha256 `6e10137138a73ff3af8ac85341448be3ebcc257d92341a9db912b1d999f34e82`, 1078 lines; 8 changed
files and 2 new ones). `step4/make_wip.sh` made it from the tree that trial 2 ran, applied it to HEAD's files with
`patch -p1 --fuzz=0` and found all ten files byte for byte the tree's (`step4/make-wip.txt`: `WIP=SAME`). The tree was
then restored to HEAD (`bf83b45`). Every record named below is in `step4/` and names its command and inputs' sha256.

## Why this is a stop
NEXT 104 item 6: a result differs from the plan or a ruling. Three do; each is a question below.
1. **An older card's test pins a line the plan changes** (stop 2's pattern). T-11's source test V3
   (`tests/host/test_t11_simd_source.py:128-132`) requires `scan_io_funcs.read = scan_read;` once inside the scan's
   attach block. Plan section 4 (approved by R374) sets the scan's REJECT wrapper there (`simd.c:1191`). V3 builds its
   pattern with `re` (`r"\bscan_%s\s*=\s*%s\s*;"`), so `pins.py`'s literal listing (plan section 9) did not list it.
2. **The plan's own pin check fails on the plan's own design.** `pins_check.py` (plan section 9: "every (file,
   literal) pair of today's L list still found with the same count") gives `PINS=FAIL` on two pairs
   (`step4/pins-check.txt`):
   - `target/include/sim_core.h`, `'max_lateness_ns='`, count 2 -> 3. The new form's SUMMARY that plan section 4 adds
     ("a new branch before them prints the new form's SUMMARY with `reject_total`") spells the field once more. The
     pin's holders are four readers of printed lines: `docs/evidence/T-16/identity.py:580`,
     `docs/evidence/T-11/readout.py:362`, `docs/evidence/T-15/listing.py:197`, `tests/host/sim_model.py:913`.
   - `tests/host/sim_model.py`, `'.startswith('`, count 9 -> 11, from the proposed `to_committed_form` (P1 below). The
     pin's holder is `docs/evidence/T-02/a6_fail_tests.py:111`, which reads `assertTrue` arguments in test files.
   Every other pair (530 in all) and every patch context (49 hunks; 0 lost, the 26 not found before as in
   `step3/pins-check.txt`) is unchanged.
3. **R374's opening sentence and the plan's section 4 disagree.** R374: "every change it makes is new lines, new
   functions or the six named parser lines". That sentence restates plan section 9 ("every other change is new lines
   or new functions"), but plan section 4 itself names old lines it changes: "Four new wrappers are set in the
   `io_funcs` tables instead (`:1131`, `:1152`, `:1166`, `:1191`)". The full list of old lines changed, steps 2 to 4,
   is under Q-S4-3.

## What step 4 does (in `wip.patch`)
- `target/include/sim_core.h`, all new lines except one (Q-S4-3):
  - four new fields at the end of `struct sim` (`rej`, `rej_cap`, `nrej`, `reject_total`);
  - `SIM_REJECT_CAP` (4096), three new reason codes after the seven motor ones (log `SIZE`, `EMPTY`, `SHORT`);
  - `struct sim_reject_rec` (tick, `at` = the record's place among the tick's events, pid, seq, bytes, device, reason);
  - `sim_reject_buffer` and `sim_rule_reject_note`, which counts every refusal in `reject_total` and keeps the first
    4096; the three `sim_reject_note_*` functions the wrappers call; and `sim_print_rejects`;
  - `sim_print_trace` prints each tick's REJECT lines among its events in order, and the new form's SUMMARY in a new
    branch before the two committed `fprintf` lines (unchanged), with `reject_total` before `lost=`.
- `target/sim/simd.c`: the four wrappers `motor_write_rec`, `log_write_rec`, `lidar_read_rec` and `scan_read_rec`
  (new; each calls its handler once, then its note with `ctp->info.pid`), set by the four table lines. In `main`, the
  buffer is allocated (`calloc(SIM_REJECT_CAP, ...)`, exit 1 with a message if it fails) and handed in after the
  other buffers. No handler's text changes.
- `tests/host/t11b_host.c`: a new `live SCENARIO SCRIPT CAP` command that drives the core's REJECT path like simd:
  motor (contract 4 and 5), log, lidar and scan writes and reads, a flood, writes after the run's end.
- New tests:
  - `tests/host/test_t11b_reject.py` (A5, 10 tests): each refusal kind in both motor contracts, the log's two, the
    reads' `SHORT`, no REJECT for refusals that have none (`EAGAIN`, `EBADF`, `EIO`), the print order within a tick,
    a 5000-refusal flood (4096 kept, `reject_total=5000`, `lost=0`, `complete=1`), nothing kept or counted after the
    run's end, SUMMARY's field order, and a replay with none and `reject_total=0`.
  - `tests/host/test_t11b_simd_source.py` (5 tests): the wrappers set in the tables and nothing else changed there;
    each wrapper's calls; no I/O in them; every other function in simd.c byte for byte as at BEFORE (`481be7ff`), and
    main only gaining lines; the buffer's allocation.
- Changes to older tests and the model, proposed here (in the patch; trial 2 ran them):
  - **P1.** `sim_model.to_committed_form` also drops REJECT lines and SUMMARY's `reject_total`. `test_t07_form`'s
    M1 comment says so, and M1 gains a stricter assertion (`M1-reject`): replay-new prints no REJECT line and its
    SUMMARY holds `reject_total=0` between `max_lateness_ns` and `lost`.
  - **P2.** The model's `section_lines` SUMMARY (`sim_model.py:913-914`) prints `reject_total=0`, so
    `test_t17_sections` compares it with the C output.
  - **P3.** V3 expects `scan_read_rec` (Q-S4-1).
  - **P4.** My own A4's expected SUMMARY carries `reject_total=0`, and A7 (`test_t11b_unchanged.py`) takes
    `reject_total=0` out of the new side's SUMMARY before comparing. It must be there exactly once, or the line is
    left as it is and the comparison fails.

## Trial 1: R374 item 2's Q-L2 trial (step 4's code, no older test changed)
`step4/trial1-suite.txt` (hash list `trial1-files.sha256`: `sim_core.h`, `simd.c`, `t11b_host.c`).
- `make host-test`: 1853 ran, 59 failures (exit 2). `make hero-test`: PASS (56 tests). Kernel log: no matching line.
- Count by test:
  - 42: `test_t07_form`'s M1, `test_without_the_new_lines_it_is_the_committed_form` (16 fixtures and rand0-24);
  - 1: `test_t11_simd_source`'s `test_v3_scan_attach` (V3);
  - 10: `test_t11b_allow` (A4: 9 named cases and the seeded runs);
  - 3: `test_t11b_unchanged` (A7);
  - 3: `test_t17_sections` (1D seeds, 2D seeds, fixtures).
- Every failure but V3 compares a new-form SUMMARY's text, so R374 item 2 lists it to be changed with D8.6 (a) as its
  reason. V3 does not compare SUMMARY (Q-S4-1).
- Not committed: trial 1's full host output, because its tracebacks hold 69 lines with this machine's absolute paths.
  It stays in `build/t11b/`, named by its sha256 in `trial1-suite.txt`. Its hero and times files are committed.

## Trial 2 (step 4's code and P1-P4)
`step4/trial2-suite.txt`, `suite-ql2-trial2-{host,hero,times}.txt`, hash list `trial2-files.sha256` (10 files).
- `make host-test`: PASS (1868 tests, 0 skipped). `make hero-test`: PASS (56). Kernel log: no matching line.
- `SUITE=PASS`; A5 and the source test are among the 1868.

## Other checks on step 4's tree (with P1-P4)
| Record | Result |
|---|---|
| `identity-t15.txt` | `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99` |
| `identity-t16.txt` | `IDENTITY=PASS ... full=1192 scenario=788` |
| `pins-check.txt` | `PINS=FAIL`, the two pairs above |
| `core-same.txt` (T-17's script) | `CORE_SAME=FAIL sections=1293 t07=33 cases=6000 scenario=7293 replay2d=7293` |
| `core-same-reject.txt` | `REJECT_ONLY=PASS differing=33 same_without_reject_total=33 other=0` |
| `core-same-reject-seed.txt` | `SEED=PASS cases=6 wrong=0` |

The `core_same` rows in detail:
- **Which pairs differ.** `core_same` differs only in its 33 T-07 replay-new pairs (old core 44774f6 against the new
  one). It found 0 differences among the sections, scenarios, cases and replay2d pairs.
- **What `core_same_reject.py` does.** It runs `core_same` unchanged, with its new include set to a scratch copy of
  HEAD's `target/include` whose `sim_core.h` is step 4's. It compares each differing pair once more after taking
  `reject_total=0` out of SUMMARY (only where a SUMMARY line holds ` reject_total=0 lost=` once). Each of the 33 is then
  the same.
- **The seeded run.** It shows that this second comparison still reports other differences: `a=2`,
  `reject_total=1`, the field twice, and the field on a non-SUMMARY line.
- **T-17's own record.** It stays as at its close (R201). T-17's `CORE_SAME=PASS` cannot be reproduced on a tree that
  prints `reject_total`.

## Questions (the recommendation first)
- **Q-S4-1 (V3 and the scan wrapper).**
  - (a) Recommended: V3's tuple expects `scan_read_rec` and its docstring says why (plan section 4, this stop's
    ruling). The change is shown red first: trial 1's V3 failure on step 4's code. V3 keeps every other check, and
    `test_t11b_simd_source.py`'s S-wrappers checks that `scan_read_rec` calls `scan_read` once.
  - (b) Not recommended: keep `scan_io_funcs.read = scan_read;` and set the wrapper by a new line after it. V3 would
    stay unchanged and green, but would then pass while `scan_read` is no longer the handler simd uses.
- **Q-S4-2 (the two pin counts).** What the holders read:
  - `max_lateness_ns=`'s holders read printed lines, and the committed form prints as before: both identities PASS,
    and `core_same` differs in no section, scenario, case or replay2d pair.
  - `.startswith(`'s holder reads test assertions, and `sim_model.py` holds none.
  - The options:
    - (a) Recommended, as R378 Q-S2-3 ruled for stop 2's repeated OR8 text ("the second OR8 text stays as two
      literals"; CLAUDE.md T-07, "write the new line differently"):
      - the new SUMMARY branch's format string is written as adjacent C literals, so `max_lateness_ns=` is not one
        literal there and the printed line is unchanged;
      - P1 is written with `split`, as `to_committed_form`'s existing line does (`l.split(" ", 1)[0]`).
      - Both counts then stay, and `pins_check.py` is unchanged.
    - (b) `pins_check.py` gains a list of ruled count changes, each with this ruling's number: exactly (`sim_core.h`,
      `'max_lateness_ns='`, 2 -> 3) and (`sim_model.py`, `'.startswith('`, 9 -> 11). Any other change still fails,
      and a planted third change is shown failing. The code's text stays plain, and the record shows the two changes.
  - Either way, step 4's commit applies the chosen form to `wip.patch`'s work and runs the suite on it. Trial 2 ran
    the unsplit texts.
- **Q-S4-3 (old lines changed, against R374's opening sentence).**
  - The full list. Steps 2 and 3 are committed; their notes name each line. Step 4 is in `wip.patch`.
    - Steps 2-3: `sim_scenario.h:546` and `run_faults.h:451`, the missing-key conditions, among the plan's six named
      parser lines. `sim_core.h`'s SCENARIO `fprintf` argument (`keys` became `shown`; its pinned format string
      unchanged; `step3/notes.md`). In `sim_model.py`: `Run.sample`'s `lat` (named in plan section 9), and the
      model's two missing-key lines, which mirror the parsers' (`parse_scenario`'s `assert`, `scenario_check`'s
      `if k not in first:`).
    - Step 4: the four table lines in simd.c (named in plan section 4); `sim_core.h:2125`'s `if (s->contact) {`,
      which became `} else if (s->contact) {` for the new branch before it; and P1-P4's lines in the model and the
      tests.
  - (a) Recommended: read R374's sentence as plan section 9's rule (no pinned literal, patch context or section
    reader moves). Accept the changed old lines as listed, each named in its step's notes. For the `if` line, keep it
    byte for byte: `} else` goes on a new line before the unchanged `if (s->contact) {`. That is valid C and makes the
    same chain.
  - (b) Not recommended, strictly new lines only: as (a) for the `if` line, and the four table lines kept with the
    wrappers set by new lines after them. That has Q-S4-1 (b)'s fault four times.

## Not done at this stop (UNVERIFIED until the step-4 commit)
- **The order was not kept.** Plan step 4's order was the tests red first, then the code. I wrote the core and simd
  changes before A5 and the source test. At the step-4 commit, after the ruling:
  - A5 and the source test are shown red on `bf83b45`'s core and simd, in a copy (step 3's `red_copy.py`
    pattern), then green from a clean build;
  - each changed older test is shown red on step 4's code before its change (trial 1 is that run for P1-P4).
- **Still to do at the commit:**
  - step 4's mutants (plan section 6: among them the scan wrapper missing and the motor wrapper noting `EIO`; A5
    has an `EIO` case for the latter);
  - the compile try of simd with the SDP's headers in the sandbox (`compile-try.sh`'s pattern);
  - `pins_check` as ruled;
  - the suite.

## Found on the way (information)
- **Readers of the new form, none edited.**
  - `checker/evidence_in.py` refuses an unknown line, so it would refuse a REJECT line. It already refuses LAUNCH
    and CYCLE (no handling for them), so no new-form section has been read by it before T-11b either (T-12).
  - `target/include/sim_trace_read.h:464-467` reads SUMMARY by a fixed pattern of the T-03a form; it reads no new
    form (no LAUNCH or CYCLE).
  - T-07's and T-11's readouts read the new form's SUMMARY by a fixed pattern (`docs/evidence/T-11/readout.py:100`).
    They are records of their cards' close commits (R201). Step 5's readout is T-11b's own.
  - `step4/summary-search.txt` lists every code file naming `max_lateness_ns` or `reject_total` (R378 item 4's
    search).
- **T-17's evidence scripts.** `a4_full.py` and `fixtures2d.py` call the model's `section_lines`; with P2, a rerun
  prints `reject_total=0` (R201).
- **Two records remade before this commit:**
  - `make-wip.txt`'s first run failed: `patch` could not write its temporary file, because `record.py` gives no
    TMPDIR and /tmp is read-only in the sandbox. `make_wip.sh` now sets TMPDIR under `build/t11b/s4/`.
  - `core-same-reject.txt`'s first run used the script before `--seed` and a rewrap were added. Its result was the
    same line (`REJECT_ONLY=PASS differing=33 same_without_reject_total=33 other=0`). It was rerun with the committed
    script, whose sha256 the record names.
- **Compactions.** This session had three automatic compactions (`step4/compactions.txt`, T-16's
  `compactions.py` on its transcript): 16:19Z during step 2 (step 2's commit `bf8c277` is 16:22Z), 17:05Z during
  step 3 (`bf83b45`, 17:24Z) and 18:14Z during step 4. My own search of the transcript before this record had
  counted two; the script's count is the one stated.
- **The suite before this commit.** Two `stop4` suite runs were stopped (by their task id) before they ended, each to
  correct this file: first the compaction count, then Q-S4-2, which had left out R378 Q-S2-3. The recorded run
  (`step4/suite-stop4.txt`) is the third.
