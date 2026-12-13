# T-12b step 15: the swap's test patches and verify.sh's patch (NEXT 134; R410, R411; plan section 6)

Not a stop. This commit adds parts of the swap under `docs/evidence/T-12b/swap/`; nothing in this repository's own tree
outside `docs/evidence/T-12b/` changes (R394 item 1: no guarded or pinned file before the swap commit). The dry run
(A7) and the close report are the next commits.

- Branch `plant-2d`, HEAD before this commit `841652c` (R413), master `2ac2596`. Model Fable 5.2 / high.
- Compaction: one, automatic, at step 15's test patches (`step15/compactions.txt`, from the transcript). After it I
  re-read `next-134.txt`, R410, R411, R413 and the resume note before the next step.
- The two phases NEXT 134 names (the test patches; verify.sh's patch) are one commit: they were made together in one
  scratch clone and the suite there needs both (note 1).

## 1. What the swap now holds

`swap.sh` (unchanged, `6f428d1f`) applies every patch of `swap/patches/` in name order. `step15/patches.txt` lists
them: `PATCHES=65 HUNKS=299` (13 patches of stop 15b, 52 new). `step15/apply.txt`: on a fresh `git clone --shared`
of HEAD, `swap.sh exit=0`, `patches applied: 65 of 65`, the clone clean after its commit, 75 files changed, no
working-name path left, `tests/baseline/` not touched. `step15/reasons.txt`: `REASONS=PASS hunks=299 patches=65`
(every hunk has exactly one line in `swap/reasons.txt`), and `REASONS=FAIL` on a list one line short and on a patch
folder one patch longer.

| Patches | Files | What |
|---|---|---|
| `20-` | `docs/checker-rules.md` | the working name removed (`doc_edit.py`; both A2 scripts print `A2=PASS` on it) |
| `30-` | `host/baseline_gate.py`, `host/verify_compare.py`, `host/verify_report.py`, `host/verify_planted.py` (new) | the gate's grid K1-K8 and its required guards; verify.sh's helpers |
| `40-` | `verify.sh`, `docs/verify-planted.txt` (new) | R410 items 1-3, R411 items 1, 3, 4 |
| `50-` | 39 test files, `tests/host/v7_side.py` (new), `docs/evidence/T-12b/step8_plant.py` | the tests on the swapped paths and on checker-v8's results |
| `60-` | `target/include/lab_judge.h` | D13.1 (c)'s progress fact for C4 and C8 (R256; plan section 5; R394 item 3) |
| `70-` | `README.md`, `docs/controller-guide.md` | words true at the swap commit |
| `80-` | `docs/evidence/T-04d/tools/test_plant_identity.py` | one planted line; another card's evidence: **the lead rules** (Q-15-A) |

How they were made: `swap/make_patches.py` (GNU `diff -u`, one patch a file) from a scratch clone on which `swap.sh`
ran and the edits were then made; `swap/test_paths.py` made the T-12 and T-12b tests' path replacements (129) and
`swap/doc_edit.py` the rules document (it makes the clone's document byte for byte again, checked after its last
rewrap). `swap/reasons.py` wrote `reasons.txt`'s second part from `swap/reasons-table.txt`: a hunk is marked `paths`
or `paths, name` only when the script itself finds its removed lines become its added lines by those replacements;
100 of the 244 new hunks are marked that way and 144 carry a written reason.

## 2. Results in the work clone (scratch under `build/`, not kept in the repository; the dry run repeats them)

| Command (in the clone, after `swap.sh` and the edits) | Result |
|---|---|
| `python3 -I tools/loop/suite-par.py` | `host-test: PASS (2557 tests, 0 skipped)`, 164 modules |
| the same on the swap commit before the new patches | `host-test: FAIL (110 failures, 103 errors)`, 40 modules |
| `env -i PATH HOME LANG TMPDIR bash verify.sh --evidence-only` (tag `checker-v8` in the clone only, R411 item 2; `docs/verify-v8/` made in the clone, R411 item 3) | exit 0; 8 runs `verdicts EQUAL  replay SAME`; 8 report lines `EQUAL EQUAL`; `PASS 87, FAIL 10, INCONCLUSIVE 30 (does not apply 217)` |
| its report lines' counts | stricter on 25 of 55 (`lab-20261116T222413Z`), 4 of 10 (`lab-20261114T043339Z`), 1 of 25 (`ai-patch-1`), 0 of 25 on the five others: 30 in all; 33, 6 and 15 cells of K6-K8, which the reports do not state |
| planted edit row | `planted edit EXPECTED  a6 FAIL  checker exit 3  INCONCLUSIVE 40 of 40 cells  refused as an integrity failure` |
| planted cut row | `planted cut EXPECTED  a6 FAIL  checker exit 0  INCONCLUSIVE 40 of 40 cells  refused whole: simd.M3 has no SUMMARY line and TEST M3's hash 7f512e0beb41797f is no printed section's` |

Reds seen there, each before its fix: the 40 modules above; `lab_judge.h`'s 13 new tests on the old header
(`FAILED (failures=13)` of 88; 16 seeded changes as expected; green 88); T-04d's tool test (`only: FAIL (1 failures`,
then `only: PASS (7 tests` with patch 80); G9 of `test_t04g_verify.py` before `verify_report.py` checked its record's
run and rows (`\nFAKE-1 is not shown escaped`). The planted checks have unit reds at the judge
(`test_the_planted_judge_refuses_each_other_result`); a mutant of verify.sh's own exit condition was not run
(UNVERIFIED).

`lab_judge.h` on the committed records (a sweep in the clone, old header against new): 194 complete C4, C8, M3 and M5
sections in 97 files; 3 change, PASS to FAIL, all S-02 E2 stand-in controllers that crash or hang by design
(`e2-crash` M5; `e2-hang` M3, M5); no `lab-*` or `matrix-*` run's row changes. Not built for the target, not booted:
UNVERIFIED there.

## 3. verify.sh on v8, as patched

- Step 2 compares the cells made here with `docs/verify-v8/<run>/matrix.json`, whose checker files must be the tag
  `checker-v8`'s; a listed run without that record is a bad line (exit 2). The tag does not exist in this repository:
  verify.sh exits 2 here until the freeze (the README's patch says so).
- Step 4 keeps its text check and compares each report with the checker-v6 record it was made from (field 3; its run,
  rows and checker files checked). Against the cells made here it counts the verdicts on which the checker here is
  stricter (rank FAIL, INCONCLUSIVE, PASS: a lower word is stricter) and the K6-K8 cells the report does not state;
  any other difference is DIFFERENT and fails the run.
- The planted rows are a second list, `docs/verify-planted.txt` (7 fields; `--planted FILE`): `edit` and `cut` on
  `matrix-reference-20261117T223046Z`. Each is made in verify.sh's own temporary folder and judged by
  `host/verify_planted.py`; steps 3 and 4 are not run for them and their second line says so. Exit 0 needs at least
  one planted row and none UNEXPECTED.
- Summary: "The 8 committed report(s) state checker-v6's verdicts; checker-v8, the checker here, is stricter on 30 of
  them." and "an edited or interrupted record is never judged PASS."

## Notes for the lead

Questions (recommendation first; I went on with the recommendation, nothing is decided):

- **Q-15-A. Patch 80 edits another card's evidence at the swap commit.** After the swap, T-04d's
  `tools/test_plant_identity.py` `B1.test_an_unusable_section_is_refused` (R198) fails: it plants `XTRACE 5`, the
  merged reader refuses a line kind the parser rules do not list (T-12 F-S1-2) and the tool reports "is not clean"
  before its own check that the test names. The file is in the suite's `docs/evidence/*/tools` loop, and the card
  forbids me another card's evidence. (a) Recommended: patch 80, one line, the planted line becomes `TRACE 6` (a
  second tick 6, no tick 5); the expected text stands and the same check is tested; applied only by the owner's swap
  commit. (b) The test expects the reader's new line. (c) No patch: the suite has one failure after the swap, to be
  ruled as R201. Nothing in this tree's T-04d folder is changed; without patch 80 the dry run's suite cannot pass.
- **Q-15-B. C8's fault tick for D13.1 (c).** The spec says "before the fault" and does not name C8's. (a) Taken: the
  scenario's F1 (the person's appear tick, 300 on `f5.scn`), strict (a first tick at task speed equal to the fault
  tick is FAIL); with no fault tick, held to the run's end. (b) Task speed at any tick: weaker. (c) No fault, held to
  the end: fails every healthy C8 (0 of 88 committed C8/M5 rows end at task speed). Committed records do not tell (a)
  from (b).
- **Q-15-C. a6's own copy of the row facts** (`host/a6_check.py` `lab_row_facts`, rule 11) has no progress fact. On a
  matrix run, a row the new header fails for progress would be a rule-11 mismatch and the run refused: stricter, and
  not changed here (the plan gives `lab_judge.h` only). (a) Recommended: leave it, named in the freeze checklist.

Readings taken (each keeps a check at least as strict):

1. One commit for the two phases, as above.
2. `tests/host/v7_side.py` (new): comparisons with checker-v7 run it from the tag `checker-v7`, in a scratch clone at
   HEAD made once per process; without it those tests compared the swapped checker with itself. The pins on
   checker-v7's frozen files read the tag's objects, so nothing pins the working files to an older tag any more
   (checker-v8's own tests do).
3. `test_t12_independence.py`: `test_no_baseline_command` is removed (the swap gives the checker the `baseline`
   command, plan section 6); `test_every_printed_line_carries_the_working_name` becomes
   `test_no_printed_line_carries_the_working_name`; any mention of a removed working file is a breach.
4. The T-12 and T-12b tests keep the name `CHECKER8` and the word checker8 in sentences and test names: only paths
   change.
5. `docs/evidence/T-12b/step8_plant.py` is patched by the swap (it writes `checker/plant.py`), so its sha256 after the
   swap is not the one step 8's record names.
6. The tests' made-up runs gain two manifest lines (a staged lab policy, the image's enforcing mode): without them
   checker-v8's doubt "wrote the control device" turns every PASS INCONCLUSIVE. `test_checker_report.py` also asserts
   exactly that on the files as they come. The lines are added in four test files, not in `checker_lab.py`.
7. `test_checker_recorded_t03b.py`: 25 cells of the enforcing run turn INCONCLUSIVE, each a line of `v8b-list.txt`
   (107-131); the test reads the list. A second open doubt on that run ("another client was given the motor") is not
   in the list's reason text and changes no cell.
8. The plan says `test_checker_gates.py:147-204` holds "refusals v8 drops": none is dropped; the file's six hunks
   give v8's texts.
9. README and guide: written to be true at the swap commit (K1-K8, not frozen, verify.sh needs the freeze's tag, its
   limit from R410 item 4, R411's plain words), with no counts; the freeze writes its own sentences after its tag.
10. `verify_report.py` keeps the word "here" in its difference texts for what is now the checker-v6 record's value
    (`[M5 K1: report.json says PASS, here FAIL]`): tests of T-04e pin those texts.
11. Two helpers' reports are not on file: the baseline gate's patch and the T-04e/T-04g tests were finished by me
    after their helper sessions ended early; the gate's seeded changes were not completed (UNVERIFIED), its 2 test
    classes pass. D13's three D1-F8 tests pass on the old header too (they pin step 12's reader, red on 4 seeded
    changes).
12. Spec and S-01 cite `lab_judge.h:322-372`; after the swap those rows are at other lines. Every future C4, C8, M3
    and M5 TEST line gains ` task_speed_tick=<n>`; no parser of those rows' detail was found.
13. Hand search of `docs/evidence/*/tools` (R413 item 3): `step15/lists.txt`'s last lines.
