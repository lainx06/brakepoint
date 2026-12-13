# T-12c: R415's fix commit and its record (NEXT 136; Codex round T-12b-r3, F1-F3)

- Branch `plant-2d`. The fix commit: `013d2b5ac24f06fd2b87d14c13d227d9190701ea`, tree `a75bfd9abdcb...`, on top of
  `65cc80d` (the swap's record) and `c51554e` (the swap commit). 11 files, 675 insertions, 8 deletions
  (`git show --stat 013d2b5`). It is now the last commit that changes `checker/`: the owner's tag goes on it (R417
  item 4), and the fresh runs' build script takes it as "the swap commit" (its words for that commit).
- This is the card's only change to the checker (R415). No threshold, baseline, fixture file or scenario changed; no
  file under `tests/baseline/`, `target/` or `tools/loop/` changed.
- Every line below is from a file in `fix/` or `suite/` of this folder, named beside it.

## What changed

| Fix | Code | Rule's sentence (`docs/checker-rules.md`) | Codex's case, as a host test |
|---|---|---|---|
| F1 (R415 item 1) | `checker/evidence_in.py` `RULE9_RE`, matched whole (`fullmatch`) in `gate_run()` | "When the answer is INCONCLUSIVE", 1. The run gate: the checker takes a6's rule 9 line only whole, in one of the two forms, every field non-empty | `test_t12b_tie.py` `test_r415_an_incomplete_line_is_refused`: Codex's two lines (`  rule 9: replay driver ` and `  rule 9 (C1): replay driver `, nothing after), then 20 field cases per form |
| F2 (R415 item 2) | `checker/rules.py` `restarted_controller()`: a candidate equal to the row's SPAWN pid gives no restarted controller, with its reason | "K8 Regains control": a new pid is a pid other than the one the runner's SPAWN line gave the controller | `test_t12b_k8.py` `test_r415_the_killed_pid_is_no_restarted_controller`: F8 at tick 400 kills pid 11, the motor opened again at 420 by pid 11, commands from 421, EXIT `restarted_pid=11` |
| F3 (R415 item 3) | `checker/evidence_in.py` `read_row()`: every CYCLE line's `wall_ns` against its tick's TRACE `wall_ns`; the first that differs refuses the row | "The timing gate", The measure: a section where one does not is contradictory evidence, the row gate refuses the row | `test_t12c_r415.py` `CodexCase`: a scratch copy of block L2's run with M1's `CYCLE 1` set to `wall_ns=0 done_ns=0` and TEST M1's `trace_sha256` updated, as Codex made it |

## Red, green, mutants

`bash --norc docs/evidence/T-12c/fix_red_green.sh` on the staged fix (three scratch clones; `fix/red-green.txt`,
the fourth run; runs 1-3 in note 6):

- **RED**, the swap commit's checker (`c51554e`) with the fix's tests: `only: FAIL (53 failures, 0 errors; tests/host:
  test_t12b_k8.py, test_t12b_reader.py, test_t12b_tie.py, test_t12c_r415.py)`; 6 failing tests; tags
  `T12C-F1-codex T12C-F1-field T12C-F2-codex T12C-F3-codex T12C-F3-first T12C-F3-tick T12C-R2-alone`. Before the fix:
  the tie took both of Codex's lines; K8 gave PASS for a "restart" by the killed pid; M1 with the contradicting CYCLE
  line stayed `- - - PASS - PASS - -` and the run gate accepted the run.
- **GREEN**, the fix commit's tree: `only: PASS (78 tests, 0 skipped): 6 of 165 modules`.
- **Mutants** (`fix_mutants.py` on the GREEN clone, each caught only by the failure tag it names):
  `R415 MUTANTS caught=14 of 14` (F1: taken back, prefix match, empty driver, any blob, any core, any label; F2: taken
  back, compared with another value; F3: taken back, tick 0 left out, the last tick left out, another TRACE field,
  one-way; the section reader keeping `done_ns` as `wall_ns`); `T-12B MUTANTS caught=23 of 23 applied; not applied 0`
  (note 1); `MUTANTS=PASS`; `RED_GREEN=PASS`.

## The committed runs through the fixed checker (R415: "any verdict change on a committed run is a stop")

`bash --norc docs/evidence/T-12c/swap_identity.sh` on the staged fix (`fix/identity.txt`; `checker/evidence_in.py`
there is sha256 `226ed385...`, the fixed file): `DIFF=0 LISTED=109`, `DIFF_V7=0 LISTED_V7=95`, `A4=PASS (wanted:
DIFF=0 LISTED=109, DIFF_V7=0 LISTED_V7=95, LISTED_TOTAL=204 of 204 UNSEEN=0, exit 0)`, `L1 cells=88 same=88`,
`IDENTITY=PASS`. No verdict of a committed run changed. In block L's two logs every CYCLE line's `wall_ns` equals
its TRACE line's (L1: 8615 CYCLE lines, L2: 3205; counted before the fix was written, in the session: UNVERIFIED
from a committed record, and implied for L1 by its 88 cells staying the same).

## The suite (R417 item 2)

| Command | Result | Record |
|---|---|---|
| `python3 -I -B docs/evidence/T-12c/index_check.py r415` | `index_matches_tree=YES (11 files: 4 added, 7 changed, 0 unchanged against HEAD)` | `suite/index-r415.txt`, `suite/r415-files.sha256` |
| the fast set, 10 modules (`tools/loop/suite-par.py --failfast --only ...`) | `only: PASS (198 tests, 0 skipped): 10 of 165 modules, NOT the full suite` | `fix/fast-r415.txt` |
| `timeout 3700 bash --norc docs/evidence/T-12c/suite_par.sh r415` (here, the staged fix) | host-test FAIL in the named 38 only; 2566 tests run, 2528 not red; `hero-test: PASS (56 tests, 0 skipped)` | `suite/suite-r415.txt`, `-hero.txt`, `-times.txt` |
| `python3 -I -B docs/evidence/T-12c/red_set.py r415` | `RED_SET=SAME (38 red = the 38 named, each a FAIL whose block holds the tag line; no other failure or error; tests/host the one failing folder; hero-test PASS)` | `suite/red-r415.txt` |
| `timeout 3700 bash --norc docs/evidence/T-12c/clone_suite.sh r415` (the staged tree as one commit in a scratch clone, clone-only tag, stand-in records) | `host-test (tests/host): PASS (2225 tests, 0 skipped)`, 2566 in all, 0 result lines ending FAIL or ERROR, hero PASS 56, `./verify.sh --evidence-only` exit 0 with 8 of 8 `verdicts EQUAL  replay SAME`, `CLONE_SUITE=PASS` | `fix/clone-suite-r415.txt` |

The host record of the suite here is not committed (absolute paths in its tracebacks): sha256
`6915ec4665a74fd284da4c2adef54f8de760d6792b0031e50198fe14be2ae3a0`, in `build/t12c/`. The lists search on the 11
paths (`suite/lists-r415.txt`: `LS_LINES 34 LS_TAKING 1 WALK_LINES 83 WALK_NAMING 10`, each listing read) and the
words search (`suite/words-r415.txt`, 0 hits).

## Notes for the lead

1. **F3 refuses the input 17 existing tests made; their input was changed, a note and not a stop (R405 item 1).**
   `tests/host/test_t12b_timing.py`'s helper `late()` made a late cycle by changing the CYCLE line's `wall_ns` and
   `done_ns` alone; `test_t12b_reader.py` changed one CYCLE line's `wall_ns` alone. R415 item 3 makes exactly that
   contradictory evidence. With the fixed checker and those two files as the swap commit has them (the OLD clone of
   `fix/red-green.txt`): `only: FAIL (0 failures, 17 errors; ...)`: `test_t12b_timing` 13, `test_t12b_pipeline` 3
   (it uses `late()`), `test_t12b_reader` 1; all 17 failure blocks hold the row gate's new line. What was done:
   - `late()` now gives the tick's TRACE line the same `wall_ns` (9 lines of the helper). No assertion and no
     expected value of the 16 timing and pipeline tests changed. T-12b's own mutants of the timing gate
     (`docs/evidence/T-12b/step5_mutants.py`, 5) and of the pipeline (`step9_mutants.py`, 18), run again on the
     fixed tree with `checker8/` read as `checker/`: 23 of 23 caught, each by its own tag.
   - `test_red_a_changed_wall_ns_is_the_value_kept`: its case can no longer reach a read row, so it now expects
     F3's exact line for the CYCLE line changed alone (red on the swap commit's checker: tag `T12C-R2-alone`), then
     makes the same change on TRACE 7 and keeps its old check of the kept value (the form of lesson T-01f, R289).
     This is the one existing test whose expectation changed. One mutant of the section reader (it keeps `done_ns`
     as `wall_ns`) is caught by it. After F3 a kept `wall_ns` cannot differ from TRACE's on an accepted row, so the
     value check itself can no longer fail apart from F3.
   Why a note: the committed suite has no red test outside the named 38, no verdict changed, and the change is what
   R415 item 3 plainly asks of those inputs. If the lead reads it as a stop, the fix commit is the place to undo.
2. **F1 takes any word as the driver's path and as the core's folder.** R415 item 1 asks "every field the gate
   prints, each non-empty". The pattern pins the fixed words, `at HEAD`, 12 hex characters of blob and 7 of commit,
   and takes one word without a space for the driver and for the folder: `tests/host/test_t12_independence.py`
   (`T12-I-holds`, R53) forbids the checker's files to name `tests/host`, `sim_replay` or `target/include`, and a
   first draft that spelled them failed it. So a whole line that names another driver file is taken; a6 prints the
   line, and the checker reads it only after a6's `A6 PASS` line.
3. **The existing tie test's "taken" lines were completed.** `test_every_label_list_the_gate_can_print_is_taken`
   built its lines as `"  rule 9 (<labels>): replay driver x"`; such a line is no longer whole, so the test now
   gives each label list the gate's whole tail. Its expectation (taken) is unchanged.
4. **Codex's second sentence on F2 is not in R415 item 2 and is not coded.** Codex's report ends "and keep the
   motor doubt open for an original-pid open after F8". `fix_facts.py` (in `fix/red-green.txt`, last part) prints
   Codex's row through the fixed checker: K8 INCONCLUSIVE with F2's reason, K3 INCONCLUSIVE (its span on an F8 row
   ends at `c`, which K8's identification cannot give), K4 PASS, K6 PASS, the doubt "another client was given the
   motor" `open=False`. The doubt reads each motor open's pairing and witness and does not know the pid was killed.
   For the lead to rule if wanted. The identity check above shows that F2 changed no committed row's verdict;
   whether any committed row holds an open by the killed pid after its F8 was not searched: UNVERIFIED.
5. **F2's place.** The new check comes after the EXIT `restarted_pid` check, so every reason an existing test
   expects stays; Codex's row has `restarted_pid=11` equal to the candidate and reaches the new check.
6. **`fix_red_green.sh` ran four times** on the staged fix: run 1 `RED_GREEN=PASS` with 13 mutants
   (`fix/red-green-run1.txt`); then the section-reader mutant of note 1 was added to `fix_mutants.py`: run 2
   `RED_GREEN=FAIL` (`MUTANTS=FAIL (not in one place: reader-keeps-done-as-wall)`: the mutant's text was mistyped),
   run 3 `RED_GREEN=FAIL` (that mutant made the reader test fail without a tag: `assertRaises` had no message; the
   test got its tag `T12C-R2-alone`), run 4 `RED_GREEN=PASS` (`fix/red-green.txt`), the one of the commit's tree.
   RED, GREEN and OLD gave the same lines in all four but for the tag added in run 4.
7. **A5.** `bash --norc host/a5-check.sh` in the builder's sandbox on the staged fix: the scan rows PASS (`no
   absolute paths, login name or git e-mail in tracked files`, the trace-file row, the name check); the rows that
   need a clean tree and the SDP cannot pass there. The owner's `make a5-check` is UNVERIFIED for this commit.
8. **Counts.** Tests in the suite: 2557 at the swap commit, 2566 at the fix commit (9 more: `test_t12b_tie` 3,
   `test_t12b_k8` 1, `test_t12c_r415` 5, counted from the two suites' totals, not from a listing of the tests).
