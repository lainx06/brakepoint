# T-12b plan step 12: the lab-side reader reads the T-07 form (plan section 5; R394 item 3, Q-L1 (a))
Builder, 2026-12-11 (New York), on `plant-2d` after `5782c83` (step 11b; NEXT 122 item 2; plan sections 5 and 8 step
12; R394 item 3 = Q-L1 (a); R385 item 17; R384 item 5). Every result below is from `timeout 7200 bash --norc
docs/evidence/T-12b/step12_record.sh` (record run 3; runs 1 and 2 are kept under `build/t12b/step12/`, section 8),
whose records are in `docs/evidence/T-12b/step12/`. Timing: none here; the reader's work on the target is block L's
(plan step 14).

## 1. The change
- **`target/include/sim_trace_read.h`** (lab_test's and sim_test's reader; not baseline-guarded, `host/freeze_check.py`
  LAB_PATHS) reads the T-07 form in 1D, as plan section 5's table lists, from `docs/trace-format.md` ("The T-07 form",
  "Faults new in v5 in the T-07 form", "F8, HAM and the runner", "REJECT and the allowance records"):
  - **LAUNCH**: exactly one, right after SCENARIO (line 3) or after REPLAY (line 4; a REPLAY line after LAUNCH is
    refused); `prefix=/...`, `contract=4|5`, `plant=1d`; its contract must equal the SCENARIO line's
    `contract_version` when that key is there. A section with it is in the T-07 form (`t->form = 1`, `t->contract`).
  - **CYCLE**: in the T-07 form the line right after each TRACE line is its CYCLE line, for that tick, with the TRACE
    line's `wall_ns`; tick 0's `deadline_ns` is its `wall_ns` (the arm time). The reader keeps measure 2 (spec D4.1
    (a)) from tick 1: the largest `wall_ns - deadline_ns` and `done_ns - deadline_ns` (`max_late2`, `max_over2`).
    SUMMARY counts no CYCLE line, as documented.
  - **SUMMARY** with `reject_total` between `max_lateness_ns` and `lost` (the T-11b form, T-07 form only; 0 or more)
    or without it (the T-07 and T-11 runs' form); the committed form keeps its own SUMMARY only.
  - **REJECT** (T-07 form, live runs only): its form, its tick's block, a device and reason pair the document lists
    for a 1D run (`scan` is the 2D plant's), `seq` 0 where the document says so, `seq` and `bytes` `0..4294967295`
    (R395 item 3's range), at most the 4096 simd keeps (spec D8.6 (a)); at the end the kept lines must equal
    `min(reject_total, 4096)` (so a replay, which holds no REJECT line, has `reject_total=0`), and no REJECT line
    comes without `reject_total`.
  - **FAULT F6 and F7** (contract 5): their documented forms, each value equal to the SCENARIO line's key it is made
    from (`f6_at_tick`, `f6_variant`, `f6_ticks`; `f7_at_tick`, `f7_priority`, `f7_threads`, `f7_ticks`); F6's end
    line at `f6_at_tick + f6_ticks` with the onset's variant, present exactly when `f6_ticks` is a number; an F6 onset
    and an F7 line present exactly when the SCENARIO line declares them; each at most once.
  - **FAULT F8** (contract 5): F2's fields under F8's name at the SCENARIO line's `f8_at_tick`, `pgid > 1`, `sent`
    0 or 1, at most once; accept-log input (it joins the accept log, as F2 and F3 do); no F2 or F3 in a section with
    F8.
  - **SCENARIO** on the heap, any length (it was `char scenario[800]`, refused from 799 characters); freed by
    `trace_free()`. `trace_scen_has()` gives "no" before a SCENARIO line is read.
  - **Refused by name**, since no lab_test or sim_test row uses those fixtures (plan section 5): a 2D section, at its
    LAUNCH line (`<label>_trace_form_2d_not_read`), and an allowance section (`<label>_trace_form_allowance_not_read`),
    at its SCENARIO line when it holds `lidar_age_min` (required in every allowance file, `docs/scenario-format.md`,
    "Allowance keys") or at a well-formed `FAULT 0 F5 delay_max=<n>` line (`n >= 1`; a malformed one is
    `malformed_line`).
  - The committed forms read as before: a committed-form section takes no LAUNCH, CYCLE, REJECT, F6, F7, F8 or
    `reject_total` (each refused at its line), and section 5 shows every committed section's output unchanged.
- **`tests/host/trace_read_host.c`** prints, for a T-07-form section only, one more line (`t07 contract= replay=
  cycles= max_late2= max_over2= rejects= reject_total=`) and one line per kept REJECT, and an F6 or F7 fault line
  carries its other fields; a committed section's output is byte for byte as before (pinned by
  `tests/host/test_fixtures.py:241`).
- **`tests/host/test_t12b_trace_read.py`** (new, 21 tests, tags `T12B-TR-*`): host-made sections
  (`tests/host/sim_section_t12b_host.c`, a live run through the core; `tests/host/sim_host.c`'s `replay-new`) from a
  contract-4 fixture (`f1.scn`), T-07's F6 and F7 scenarios and T-07b's F8 scenario, with REJECT entries; every simd
  section of the 14 committed excerpts of T-07's, T-07b's, T-11's and T-11b's target runs (61 read, 2 1D allowance
  and 11 2D sections refused by name, the F6, F7 and F8 lines counted, each section without a new line read as its
  committed-form copy reads); a 5000-character SCENARIO line; and planted breaks, each refused at its own line.
- **Not changed:** `target/include/lab_judge.h` (baseline-guarded: its D13.1 (c) fact and F8 in D1 are swap parts,
  plan section 6, R394 item 3), `target/tests/lab_test.c`, `target/tests/sim_test.c`, every checker file and fixture.

## 2. What pins the readers, listed before the step (`step12/pins.txt`)
`docs/evidence/T-12b/step12_pins.py` lists, from git's tree at `5782c83`, every line of a test, tool, target file or
ruling that names `sim_trace_read`, `lab_judge.h`, `lab_judge_host`, `trace_read_host`, a refusal text the reader
prints or its `OK rows=` line: 156 lines in 33 files (`PINS=156 FILES=33`; `sim_trace_read` 32, `lab_judge.h` 71,
`lab_judge_host` 26, `trace_read_host` 18, the refusal texts 1 or 2 each, `OK rows=` 4). How the step keeps each:
- Behaviour tests on the committed forms (`tests/host/test_fixtures.py`, its refusal cases at `:313-333` and the OK
  lines at `:227` and `:241`; `tests/host/test_lab_judge.py`): unchanged and green (section 4).
- Name lists (`FORBIDDEN_NAMES` in `tests/host/test_checker_independence.py:48`, `test_t12_geometry.py:36`,
  `test_t12_independence.py:65`; the include lists at `test_fixtures.py:337` and `test_lab_judge.py:381`): no checker
  file names the reader and no include is added.
- The rulings that kept `sim_trace_read.h` unchanged in T-07, T-11, T-11b, T-16 and T-17 were those cards' scope;
  R394 item 3 rules the change here, on `plant-2d`.
- The two new refusal texts appear nowhere before the step (`TERM ... 0`).

## 3. Findings
1. **`docs/trace-format.md` still says the readers learn the T-07 form "in T-12"** ("The T-07 form", and "REJECT and
   the allowance records": "The readers learn these lines in T-12 and refuse them until then"); `sim_trace_read.h`
   learns it here, in T-12b (R385 item 17 moved the lab-side readers to this card). Not changed: plan step 12 names
   no document change; for the lead.
2. **Not checked by the reader** (stated so nobody reads more into it): the order of the FAULT lines inside one tick
   (it was not checked for F1-F5 either), a REJECT line's `pid`, and whether F6's TRACE fields hold the stale reading
   (the checker's question, R395 item 1). The CYCLE values beyond their form (`msgs`, `done_ns` against the next
   tick) are read and not judged; no lab_test row reads `max_late2` today (lab_judge.h is unchanged).
3. **The target build is UNVERIFIED here:** lab_test and sim_test with this header are built by the SDP's `qcc` only in
   the owner's build for block L (plan step 14). On the host the header builds under `gcc -std=c11 -O2 -Wall -Wextra
   -Werror` (its harness, and `tests/host/lab_judge_host.c` through `lab_judge.h`, `test_lab_judge.py`).
4. **The longest SCENARIO line a legal 1D file gives stays UNVERIFIED** (plan section 5); the reader now has no bound
   but memory, and the test reads a 5000-character line. An allowance file's line (T-12's plan gives up to about
   13 300 characters) is refused by name at that line.
5. **lab_test's own fixture check** (`target/tests/lab_test.c:234-235`, `log_latency_ticks=`) is unchanged: every lab
   row's fixture is a contract-4 1D file (plan section 5), and an allowance section never reaches it.

## 4. Red, then green (`step12/red.txt`, `step12/green.txt`)
- **Red** (a clone of `5782c83` with the new test file copied in and staged; HEAD's reader and harness): `Ran 21
  tests ... FAILED (failures=21)`, no error, each failure carrying its tag: HEAD's reader refuses every T-07-form
  section at its LAUNCH line (`R_trace_malformed_line_3`; the committed excerpts' first, T-07's `M1`, as
  `M1_trace_malformed_line_3`), and the 5000-character SCENARIO line at line 2 (`R_trace_malformed_line_2`, the old
  `char scenario[800]`). A test method stops at its first failing assertion, so its later ones are shown red by the
  mutants (section 6). One assertion holds on HEAD for another reason: `T12B-TR-launch-late` (a LAUNCH at line 4,
  which HEAD refuses as it refuses every LAUNCH line); `test_launch` fails at its next one (`T12B-TR-launch-twice`),
  and `r-launch-place` shows the check red.
- **Green** (the working tree): `test_t12b_trace_read.py` 21 OK; the reader's other tests `test_fixtures.py` 20 OK
  and `test_lab_judge.py` 72 OK (the committed forms, the refusal texts and the OK lines they pin); the independence
  test `test_checker_independence.py` 8 OK; every test file of T-12 and T-12b (`tests/host/test_t12*.py`, this step's
  among them) 310 OK.

## 5. The reader before and after on every committed section (`step12/same.txt`)
`step12_same.py` builds HEAD's harness (from the red clone) and the step's, and reads with both every simd section of
every committed serial log and excerpt in git's tree at `5782c83`: `TOTAL files=149 sections=1324 same=1250 new_ok=61
new_named=13 diff=0`, `SAME_COMMITTED=YES`. Every committed-form section (1250) gives the same exit status and the
same output byte for byte; every T-07-form section (74) was refused by HEAD at its LAUNCH line and is now read (61, all
1D) or refused by name (13: the 11 2D sections and the 2 1D allowance sections of T-11's and T-11b's runs).

## 6. Mutants (`step12/mutants.txt`)
`MUTANTS caught=44 of 44`, each in a clone of `5782c83` with the step's files staged, each caught by the failure tag
it names: the CYCLE checks (`r-cycle-anywhere`, `-tick`, `-wall`, `-tick0`, `-late`), LAUNCH's (`r-launch-place`,
`-prefix`, `-contract`, `-plant`, `-scenario`, `r-replay-after-launch`, `r-replay-unrecorded`), the named refusals
(`r-2d-unnamed`, `r-allow-scenario`, `r-allow-f5`), the SCENARIO bound (`r-scenario-bound`, the old 799), F6
(`r-none-refused`, `r-f6-contract`, `-once`, `-end-once`, `-variant`, `-end-tick`, `-end-optional`), F7
(`r-f7-contract`, `-once`, `-priority`, `-optional`), F8 (`r-f8-tick`, `-once`, `-pgid`, `-contract`, `-with-f2`,
`-not-input`), REJECT (`r-reject-replay`, `-old-form`, `-pairs`, `-seq`, `-reason`, `-u32`, `-cap`, `-total`,
`-no-total`) and SUMMARY (`r-summary-negative`, `-old-form`). Before record run 3, conditions no input can reach alone
were taken out of the reader (a second LAUNCH is refused by its place; a missing CYCLE line by the line after its
TRACE line; a replay's `reject_total` and the F6 end line's contract and `f6_ticks` by the checks that remain), and
test cases and mutants were added for the ones that had none (run 2 had 32 mutants, all caught).

## 7. The calibration list (`step12/calibration.txt`)
`CAL_ROWS_SAME=YES (458 lines)`: the list remade at `5782c83` has the committed list's rows. R398 item 2:
`CAL_INPUTS=MOVED 2 of 68: docs/spec-v1.md tests/host/fixtures-t12/EXPECTED.txt`, the same two as at steps 7c-11b,
both moved by `d3337a3` (its addendum names them; `cal_inputs.py` exits 1 on a MOVED line); no INDEX line (this step
stages none of the list's inputs).

## 8. Files, index and suite
Record run 3 is the committed record (no file changed after it). Run 1 (kept under `build/t12b/step12/record-run1/`)
gave every part as expected but one: its red had an untagged error (`test_reject_in_a_replay` read its live section
without checking it, so HEAD's refusal reached an `IndexError`); the test now checks it first, with its tag. Run 2
(`build/t12b/step12/record-run2/`): the red 21 tagged failures, 32 mutants caught, `same.txt`, `mutants.txt` and
`calibration.txt` byte for byte run 1's but for their `#` lines. Between runs 2 and 3 the reader lost the conditions
no input reaches alone and the test gained the cases section 6 names; run 3's `same.txt` and `calibration.txt` are
run 2's but for their `#` lines. Staged by path (`build/t12b/step12-paths.txt`), with the tests' lists searched for
them (`step12/lists.txt`: `host/a5-check.sh:76`, the A5 search, takes them all, and a search of the step's files for
a home path, `/tmp/` or the login word finds nothing; `tests/host/test_git_guard.py:235`, `:305` and `:330` take the
reader by their `target/` pathspecs, but each runs `git ls-files` in a scratch repository of its own, read, not this
tree). Then `step12-files.sha256`, `index-step12.txt` and the suite `step12`.
Compactions this session: 1 (`step12/compactions.txt`, `docs/evidence/T-16/compactions.py`: auto at 17:22:15Z,
during this step's reader edit); R339's re-read followed it at once (the NEXT's copy, `next-122.txt`, sha256
`48bace3b`; the card with R392-R400; the whole resume note), before any of the step's tests or records ran.
Found (information for the owner, as at step 11b): `build/` now holds about 160 GB of scratch (`du -sh build`;
`build/t12b` 49 GB); this step adds about 2.6 GB (`build/t12b/step12`, `build/t12b/step12-rec`). Nothing was
removed.

**Next: step 13** (the host calibration rows: each row's verdict beside its expected one; caught, missed and
INCONCLUSIVE counted; `a_max` re-measured, R385 item 6).
