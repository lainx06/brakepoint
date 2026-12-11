# T-12b plan step 10a: rule 10's SUMMARY recompute on the committed forms (R386 item 2)
Builder, 2026-12-10 (New York), on `plant-2d` after `4b59599` (R400; NEXT 120 item 2; plan sections 2 and 8 step 10;
R386 item 2, F-S2-a; R400 item 2: this part first, as its own step). Every result below is from `timeout 7200 bash
--norc docs/evidence/T-12b/step10a_record.sh`, whose records are in `docs/evidence/T-12b/step10a/`. The pre-scan R386
item 2 asks for first is committed at stop 10 (`step10/prescan.txt`: 1334 sections read, `refused=0`).

## 1. The change
- **`host/a6_forms8.py`:** `committed_summary_problems(name, lines)`, rule 10's SUMMARY recompute as
  `host/a6_check.py:341-354` writes it (SUMMARY's `max_lateness_ns` from the TRACE wall-time gaps less 10 ms, `contact`
  from the first 13-field TRACE with `contact=1`, the CONTACT lines exactly one at that tick), run on a committed-form
  section only where a6 skipped it (its check of the SUMMARY line alone fails, as on every T-03a-form section) and the
  section's form, checked whole, has no problem; `stall_summary_problems()` adds it to a6's own rule 10 on the committed
  forms. `host/a6_check.py` is unchanged (guarded). The file's docstring no longer says a committed-form section is
  judged exactly as a6 judges it: rule 10 adds this recompute.
- **The rules document** ("The run gate on the v5 forms"): checker-v7's run gate skipped this recompute on every T-03a,
  T-03b and T-03c section; checker-v8's makes it (R386 item 2's sentence; the README card is a later card's, and the
  card's report will say it). The sentence A2's planted red anchors on ("is a stop for the lead). Coded at plan step
  10.") is kept on one line.
- **`tests/host/test_t12b_summary.py` (new, 8 tests):** on T-03a's committed run `lab-20261113T155416Z` (simd.C3,
  `contact=586`; simd.C1, `contact=none`) and T-02's `sim-20261112T153241Z` (simd.S1, where a6's own recompute runs),
  each edit made on a copy: the committed sections hold (both gates `[]`); a planted `max_lateness_ns`, `contact` or
  CONTACT line is reported by this gate's rule 10 with a6's own giving `[]` (the gap shown); a T-02-form edit is
  reported once, as a6's own; a malformed value is left to a6 (no exception); and the command-line gate on a scratch
  copy of the T-03a run passes it unchanged and, with the planted `max_lateness_ns`, fails with rule 10's own line.

## 2. Findings
1. **On a whole run, the planted SUMMARY edit is also refused by three other checks** (information): run by hand on a
   scratch copy before the record, the gate printed `serial.log: TEST C3 trace_sha256=... is not the hash of any
   printed simd section`, `Q12: TEST C3 judged a trace with sha256 ...`, rule 10's new line and rule 9's `simd.C3 is not
   what the core computes ...` (its recorded-time replay compares SUMMARY whole). F-S2-a's gap was therefore covered on
   such a run by the section hash and rule 9; rule 10's own check now holds as well. The gate test asserts rule 10's
   own line among those printed (T-17's lesson).

## 3. Red, then green (`step10a/red.txt`, `step10a/green.txt`)
**Red** (`step10a/red.txt`): a clone of HEAD `4b59599` (HEAD's `host/a6_forms8.py`) with the new test copied in and
staged: `Ran 8 tests ... FAILED (failures=4)`, the four red cases for their own reasons: `T12B-S-lateness: [], a6's
own []`, `T12B-S-contact: (([], []), ([], []))`, `T12B-S-contact-lines: (([], []), ([], []))` (the recompute skipped),
and `T12B-S-gate: exit 1: ...` (the run refused by the section hash, Q12 and rule 9, without rule 10's line); the four
controls pass on HEAD's code.

**Green** (`step10a/green.txt`), the tree: `Ran 8 tests ... OK`; every test file of T-12 and T-12b: `Ran 269 tests ...
OK` (step 9's 261 and these 8).

## 4. The gate before and after on every committed run (`step10a/gate.txt`)
HEAD's `host/a6_forms8.py` (the red clone's) and the tree's, each on the 12 committed `runs` folders of git's tree:
`GATE_SAME=YES (12 folders)`, every folder's exit status and output the same (T-01b, T-02, T-04b, T-04c, T-04d and
T-05: `A6 PASS`; T-01, T-03a, T-03b and T-03c: `A6 FAIL` with the same failed runs as before; T-11 and T-11b: no run
the gate reads). As the pre-scan said, the recompute changes no committed run's result.

## 5. Mutants (`step10a/mutants.txt`)
`MUTANTS caught=7 of 7`, each by the failure tag it names: `s-skip-kept` (checker-v7's skip kept,
`T12B-S-lateness`), `s-lone-line` (the recompute also where a6's own ran: reported twice, `T12B-S-once`),
`s-whole-unchecked` (no whole-form check first: a malformed value read, `T12B-S-form`), `s-no-tick` (the 10 ms tick
not taken off, `T12B-S-hold`), `s-no-contact` (`T12B-S-contact`), `s-no-contact-lines` (`T12B-S-contact-lines`) and
`s-gate-own-rule10` (the gate's copy keeping a6's rule 10, so the command line does not reach the change,
`T12B-S-gate`). The anchors of the lines the recompute shares with the new forms' are text only the new function holds
(the T-07 lesson); `step10a_mutants.py` refuses a change whose text is not in one place.

## 6. The calibration list (`step10a/calibration.txt`)
Remade at HEAD by its own script: `CAL rows=168 lines=458`, `CAL=PASS`; `CAL_ROWS_SAME=YES (458 lines)`. R398 item 2:
`CAL_INPUTS=MOVED 2 of 68: docs/spec-v1.md tests/host/fixtures-t12/EXPECTED.txt`, both changed by `d3337a3` (step
7c), as before; this step stages none of the list's inputs.

## 7. Files, index and suite
This record is run 1 (no file changed after it). Staged by path (`build/t12b/step10a-paths.txt`, 13 files: the change,
`next-120.txt` (R317 item 3, sha256 4f435bd7 as printed), this report and `step10a/`), with the tests' lists searched
for them (`step10a/lists.txt`: only `host/a5-check.sh:76`, A5's scan of every tracked text file, takes them). Then
`step10a-files.sha256`, `index-step10a.txt` (`index_matches_tree=YES`) and the suite `step10a`. Compactions this
session: 3, all automatic, none since step 9 (`docs/evidence/T-16/compactions.py`: `compactions=3`).

**Next: plan step 10b** (Requirement 5.A as R400 item 1 rules it: rule 9's perfect-clock comparison becomes exactly the
claim's kinds, a pre-scan first; a FAULT line not identical under the perfect clock is a stop).
