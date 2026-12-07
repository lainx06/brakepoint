# T-11b step 4: REJECT (NEXT 105 item 2; R379; plan section 10 step 4; R374 item 2)

Builder notes, 2026-12-07. Nothing here was run on QNX. Every record named here is in this folder and names its
command and its inputs' sha256. The stop before this step is `../stop-4.md`; its ruling is R379 (`docs/tasks/T-11b.md`).

## What was applied
- **The patch.** `wip.patch` (stop 4) was applied at HEAD `2cfbae1` (the owner's R379 commit) with `git apply`, in
  two halves:
  - first the code and the new tests: `target/`, `tests/host/t11b_host.c`, `test_t11b_reject.py`,
    `test_t11b_simd_source.py`;
  - then, after the red run of the older tests, the model and the older tests: `sim_model.py`,
    `test_t07_form.py`, `test_t11_simd_source.py`, `test_t11b_allow.py`, `test_t11b_unchanged.py`.
- **R379's three items:**
  - item 1: V3's docstring names plan section 4 and R379 item 1;
  - item 2: `../pins_check.py` gains `RULED`, below;
  - item 3: `sim_core.h`'s `if (s->contact) {` keeps its bytes, with `} else` on a new line before it.
- **Against `wip.patch`.** `final-vs-wip.diff` (GNU `diff -U0` of each of the ten files against `wip.patch`'s
  result) shows the only two differences: the `} else` line, and V3's docstring.
- **Old lines changed by step 4:** only the four `io_funcs` table lines in `target/sim/simd.c` (R379 item 3 accepts
  them). `git diff -U0 HEAD -- target/` lists no other removed line.

## Red, then green
- **`red-older.txt`:** HEAD's five older modules, unchanged, on step 4's code with R379 item 3 (`run_modules.sh`,
  which runs each module by itself; the tests build their drivers into fresh temporary folders).
  - `test_t07_form` 42 failures, `test_t11_simd_source` 1 (V3), `test_t11b_allow` 10, `test_t11b_unchanged` 3,
    `test_t17_sections` 3; 59 in all, as in stop 4's trial 1.
- **`red-new.txt`:** A5 and the source test on `bf83b45`'s core and simd (R379 item 5). It ran in a shared clone,
  `red_copy.py`, with the clone's `sim_core.h` and `simd.c` checked against `bf83b45`'s blobs, since the source test
  reads git.
  - A5: 10 of 10 FAIL.
    - Nine fail with `A5-<case>-build: BUILD FAILED: t11b_host: ... implicit declaration of function
      'sim_reject_note_motor'`: the driver's live mode calls core functions that do not exist before step 4.
    - `A5-replay` fails on its own assertion: the replay's SUMMARY has no `reject_total`.
  - The source test: 4 of 5 FAIL (S-buffer, S-tables, S-wallfree, S-wrappers).
    - S-handlers passes there, as it should: it checks that the old handlers' text is as at BEFORE, which was
      already true at `bf83b45`. It guards against step 4 changing a handler; it is not a red-first check.
- **`green.txt`:** the seven modules on step 4's code with every change; all OK (56 tests).
  - `test_t07_form` 12, `test_t11_simd_source` 9, `test_t11b_allow` 12, `test_t11b_unchanged` 3,
    `test_t17_sections` 5, `test_t11b_reject` 10, `test_t11b_simd_source` 5.
- **The order slip** (R379 item 5). The code was written before A5 and the source test; stop 4 disclosed it. The two
  red runs above are the condition R379 sets. The suite run before this commit is a clean build of every driver
  (the tests build into fresh temporary folders).

## Pins (R379 item 2)
- **`../pins_check.py` gains `RULED`.** A changed count passes only when its (target, literal, count at BEFORE,
  count now) is a row there; the two rows name R379:
  - (`target/include/sim_core.h`, `max_lateness_ns=`, 2 -> 3);
  - (`tests/host/sim_model.py`, `.startswith(`, 9 -> 11).
- **`pins-check-ruled.txt`:** `PINS=PASS`, with the two `RULED` lines and no `CHANGED` line.
- **`pins-planted.txt`:** `PLANTED=PASS`. Each of four planted misses gives `PINS=FAIL` for its own reason:
  - a code literal, a document line and a patch context, as before;
  - R379's third change: one more `max_lateness_ns=` in `sim_core.h`, `CHANGED count 2 -> 4`.
- `pins-check.txt` (stop 4, the script before `RULED`) stays as stop 4's record.
- `pins_check.py:172` (121 characters) is the committed line `:159` moved; it is not new.

## Mutants
- **`mutants.py`:** step 3's runner with step 4's list; its first lines name the plan's mutants and the added
  ones.
- **Run 1 (`mutants-run1.txt`):** `MUTANTS=FAIL caught=11/13`. Both misses were faults of the mutant definitions, not
  of the tests:
  - `m-eio`. Taking out `s->st.rejected == rejected_before` left a parameter unused, so the driver did not build
    under `-Werror` (`A5-motor4-build`). A build failure is not a catch. Run 2's mutant keeps the parameter
    (`==` becomes `<`, a condition that is never true), so the note fires on every write, `EIO` included.
  - `m-model-form`. `test_t07_form` failed 42 times with `M1-old-form`, but its classes leave unittest's
    `longMessage` on, so the tag follows unittest's own text after ` : `. Run 1's runner read only a message that
    starts with the tag. Run 2's reads both forms (CLAUDE.md lesson T-01d).
  - `mutants-run1-to-run2.diff` (GNU `diff -U0`) applied in reverse to `mutants.py` (`patch -R --fuzz=0`, on a copy
    under `build/`) rebuilds run 1's script. The rebuilt file's sha256, `b25d7ccf...`, is the one `mutants-run1.txt`
    names.
- **Run 2 (`mutants.txt`):** `MUTANTS=PASS caught=13/13 control=ok`. A5 caught:
  - the buffer at 4095 and at 4097, an overflow setting `lost`, `reject_total` not counting a dropped record, and
    SUMMARY's `reject_total` from the kept records (A5-flood);
  - a refusal after the run's end counted (A5-end), the `EIO` noted (A5-motor4), the REJECT lines printed after the
    tick's other lines (A5-order) and the log's reason names exchanged (A5-log).
- The source test caught the scan wrapper missing (S-tables) and the motor wrapper taking the count after its
  handler (S-wrappers). The model's P1 was caught by `M1-old-form`, and P2 by T-17's `A4-fixture`.

## Other checks
- **`compile-try.txt`:** `compile-try.sh` (T-11's, copied with T-11b's card file and scratch folder) compiles with
  the SDP's `ntox86_64-gcc` 12.2.0 under `-std=gnu11 -O2 -g -Wall -Wextra -Werror`, `-c` only. `overall=OK` for the
  three target sources that include a header T-11b changes: `target/sim/simd.c`, `target/runner/runner.c` and
  `target/runner/ham_setup.c`. This is not the QNX build; the owner's `make target` is (step 5).
- **The identities and `core_same` on the final tree:**
  - `final-identity-t15.txt`: `IDENTITY=PASS folders=142 sections=1293 same=1194 excluded=99`;
  - `final-identity-t16.txt`: `IDENTITY=PASS ... full=1192 scenario=788`;
  - `final-core-same.txt`: `CORE_SAME=FAIL sections=1293 t07=33 cases=6000 scenario=7293 replay2d=7293`, the
    differing runs `sections=0 scenario=0 replay-new=33 case=0 replay2d=0`, as at stop 4.
- **R379 item 4.** `core-same-reject.txt` and `core-same-reject-seed.txt` (stop 4) stay step 4's evidence that the 33
  T-07 replay-new pairs differ only by `reject_total=0`. They ran on `wip.patch`'s `sim_core.h`, which differs from
  the final one only in the `} else` line (`final-vs-wip.diff`).
- **An editor warning (information).** The editor's clang-tidy check `readability-misleading-indentation` warns on the
  `} else` / `if (s->contact) {` form R379 item 3 rules. gcc's `-Wall` (which holds `-Wmisleading-indentation`) is
  silent on it, both the host's 13.3 and the SDP's 12.2 (`compile-try.txt`). The suite does not run clang-tidy.
