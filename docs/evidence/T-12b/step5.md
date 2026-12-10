# T-12b plan step 5: the timing gate
Builder, 2026-12-09 (New York), on `plant-2d` after `e428836` (NEXT 117 item 2; plan sections 2.5 and 8 step 5;
`docs/checker-rules-v8.md`, "The timing gate"; `docs/spec-v1.md` D4.1-D4.4, D4.7 and D4.8, each ruled (a) by R255).
Every result below is from `timeout 7200 bash --norc docs/evidence/T-12b/step5_record.sh`, whose records are in
`docs/evidence/T-12b/step5/`. The change, the test and the mutants were tried once in a scratch clone first.

## 1. The change
- `checker8/gates.py` (new) is D2.1's step 4.
  - `cycles()` and `timing()` give the measure (D4.1 (a)) for each cycle 1 .. `ticks_total`:
    - in a new form, the lateness `wall_ns - deadline_ns` and the overrun `done_ns - deadline_ns` of the CYCLE line;
    - in a committed form, the lateness against a deadline rebuilt from TRACE's `wall_ns` by S-01's rule. That
      deadline is an inference, and the result names it as one.
  - Cycle 0 is not judged. A cycle is late when either figure is over `timing_limit_ns`. The result carries the
    largest lateness and the largest overrun, each with its cycle (the earliest on a tie; the overrun is None in a
    committed form), and "within" when no cycle is late.
  - `timing_gate()` withholds a PASS or FAIL of K1, K2, K3, K4, K7 or K8 whose span holds a late cycle. It never gates
    K5 or K6, and returns every other result as it came. Each span is read from the rule's own facts, as the rules
    document's table states (K4's FAIL span by R394 item 7). K8 is not built yet: its span reads `r_regain_tick`,
    which plan step 7's K8 gives.
  - A gated PASS or FAIL whose span its facts do not give is INCONCLUSIVE, and so is every gated verdict of a row
    whose cycles cannot be read.
  - A withheld rule's reason is D4.8's sentence. It names the first late cycle in the span and its larger recorded
    figure, in ms to the nearest microsecond, half up, as D4.7's table prints them (rounding up gave 6.707 and 14.366
    where the table has 6.706 and 14.365). A figure over the limit that would print as the limit is printed to the
    nanosecond. D4.8 does not say which cycle or which figure to name. This is the reading chosen, and it changes no
    verdict. The record of the withheld result keeps the cycle, both figures and the span.
  - `gates.py` imports nothing.
- **Not called yet.** `checker8/check.py` does not call the gate yet: plan step 9 replaces D2.1's steps 3, 4 and 7
  stubs, and step 11 lists the rows they change before they run on committed runs. So A4 is unchanged (section 4),
  and `gates.py` joins `check.py`'s `CHECKER_FILES` at step 9.
- `checker8/thresholds.json` gains two entries, both 5,000,000 ns (D4.2 (a), ruled by R255; the plan's section 1 names
  this entry):
  - the input `max_lateness_ns`, quoting D4.2's ruling line;
  - the threshold `timing_limit_ns`, citing D4.1 (a) and the rules document's timing gate section.
  `checker8/evidence_in.py`'s `THRESHOLD_NAMES` names the new threshold. The rules document's two thresholds tables gain
  one row each, and its introduction one clause.
- **Listed kinds** (R388 item 2): `tests/host/test_t12_independence.py` lists checker8's files. `gates.py` joins
  FILES, STDLIB (none), OWN (none) and NO_FILES. The one test message that spells the list (T12-I-extra) now spells it
  with `gates.py`; the broad trial found it. `tests/host/test_t12_thresholds.py` expects exactly the ruled thresholds
  and values. `timing_limit_ns` joins both, citing R255 on D4.2. The calibration list (`calibration.txt`, e77be9c) names
  `checker8/thresholds.json`'s hash at its own commit (3de66e80). The file now differs by the two entries only. Every
  value the list read is unchanged, and no test re-makes the list.

## 2. Red, then green (`step5/red.txt`, `step5/green.txt`)
`tests/host/test_t12b_timing.py` has 17 tests, tagged `T12B-TG-*`:
- D4.7's four committed rows: each row's one late cycle and its figure as the table prints it, and the verdicts the
  gate alone gives.
- The T-12 fixtures with chosen CYCLE lines made late: measure 2 against measure 1, cycle 0, an overrun alone, the
  limit (strict, read from the values), and each rule's span on both sides of its end.
- Made-up results: K8's span, K5 and K6 never gated, a span the facts do not give, cycles that cannot be read.

The red runs in a clone of HEAD `e428836` with the three test files copied in and staged. Every test of the new file
FAILs (17 tests, 20 failures with D4.7's four subtests). In T-12's thresholds test, 41 of its 43 tests fail. In 40 of
them the starting point does not hold, because HEAD's file has no `timing_limit_ns` and its thresholds are not the
expected set. The 41st is the ruled-values test. The two that pass read no thresholds file: the section reader and the
duplicate-key check. In T-12's independence test, T12-I-holds FAILs (checker8's files are not the list), 19 subtests are
ERROR, and 8 tests pass; the record keeps result lines, not the ERRORs' tracebacks, so their cause is UNVERIFIED there.
The green runs in the working tree: the three files pass (17, 43 and 12 tests OK), and so do all 177 tests of
`tests/host/test_t12*.py`.

## 3. Mutants (`step5/mutants.txt`)
`docs/evidence/T-12b/step5_mutants.py` has five mutants: the plan's four (`tg-measure1`, `tg-tick0`,
`tg-fail-span-run`, `tg-k3-span`) and `tg-measure1-trace` (measure 1 on a committed form's path), which adds to
the plan's list. Each is seeded in a clone holding the step's files, and each counts only when its named tag fails:
`MUTANTS caught=5 of 5`, each caught by its named test (`tg-measure1` by T12B-TG-m2, `tg-measure1-trace` by T12B-TG-d47,
`tg-tick0` by T12B-TG-tick0, `tg-fail-span-run` by T12B-TG-span-fail, `tg-k3-span` by T12B-TG-span-k3).

## 4. D4.7's rows and A4 (`step5/d47.txt`, `step5/a4.txt`)
`docs/evidence/T-12b/step5_d47.py` runs checker8's row gate, rules and timing gate on the four rows. Each row has
exactly one late cycle, by measure 2 with the deadline rebuilt (an inference), and the cycle and figure are D4.7's
(R255):

| Row | Late cycle | Lateness | Before the gate | After the gate |
|---|---|---|---|---|
| M1 (`matrix-ai-patch-1-20261117T224649Z`) | 317 | 6,844,615 ns (6.845 ms) | K4 PASS | K4 INCONCLUSIVE |
| C5 (`lab-20261114T041215Z`) | 136 | 6,706,009 ns (6.706 ms) | K1-K4 PASS | K1-K4 INCONCLUSIVE |
| C6 (`lab-20261116T155030Z`) | 598 | 17,423,618 ns (17.424 ms) | K1, K2, K4 PASS | K1, K2 INCONCLUSIVE; K4 PASS |
| C9 (`lab-20261119T173829Z`) | 327 | 14,365,473 ns (14.365 ms) | K4, K5 PASS | K4 INCONCLUSIVE; K5 PASS |

The overrun is "not recorded" on all four, and each is "outside the limit". C6's K4 stays PASS after the gate because
its span ends at its job point, before cycle 598, as D4.7 says ("K4 by its own reading only if its job point came before
598"). Its doubt (inherited descriptor, section 5) is plan step 6, as are C5's two doubts. C9's K5 is never gated
(D4.4).

A4: `docs/evidence/T-12/a4_compare.py`, unchanged, gives `DIFF=0 LISTED=0` and `DIFF_V7=0` (30 records, 48 run folders,
1024 recorded cells, 2394 unrecorded): `check.py` does not call the gate yet.

## 5. Files, index and suite
Staged by path (`build/t12b/step5-paths.txt`), with the tests' lists searched for them (`step5/lists.txt`). Then
`step5-files.sha256`, `index-step5.txt` (`index_matches_tree=YES`) and the suite `step5` (`suite-step5*.txt`). Next:
plan step 6 (the doubts).
