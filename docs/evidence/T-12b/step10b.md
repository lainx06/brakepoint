# T-12b plan step 10b: rule 9's perfect-clock comparison is Requirement 5.A's (R400 item 1)
Builder, 2026-12-10 (New York), on `plant-2d` after `6483ab4` (step 10a; NEXT 120 item 2; plan sections 2 and 8 step
10, `docs/evidence/T-12b/plan.md:196-199`; R400 item 1, Q-10-1 (a); `docs/spec-v1.md:1274-1281`). Every result below
is from `timeout 7200 bash --norc docs/evidence/T-12b/step10b_record.sh`, whose records are in
`docs/evidence/T-12b/step10b/`.

## 1. The change
- **`host/a6_forms8.py`:** rule 9 replays each section twice. The first replay, under the run's recorded wall times,
  is unchanged (R400 item 1: it compares more than the claim and is never weakened). The second, under a perfect 10 ms
  clock, compared a6's `plant()` (`host/a6_check.py:422-424`: TRACE without `wall_ns`, and CONTACT) on every form; it
  now compares `claim()`: of the replay's compared lines, exactly the determinism claim's kinds (`CLAIM`: TRACE
  without its last field, `wall_ns`; CONTACT; FAULT; WRITER in its plain form, as rule 9 reduces a live one; ACCEPT;
  LOG), every other kind left out (STALL, SUMMARY with its `max_lateness_ns`, SCENARIO with its `mode`, LAUNCH, CYCLE,
  DENIED, CLIENT, REJECT). On the T-07 and 2D forms `replay_new` calls `claim()`. On the committed forms rule 9 is
  a6's own, and `host/a6_check.py` is guarded: a third private copy, `A6R`, whose `plant` is `claim`, runs it
  (`plant()` is used only in a6's perfect-clock branch, `host/a6_check.py:495-497`), and its line is worded for the
  claim (`PERFECT_8`, "'s determinism-claim lines are not what the core computes with a perfect 10 ms clock").
- **Both forms:** Requirement 5.A is the v5 form's claim; its source is "today's claim", `docs/trace-format.md`'s A2
  claim for the committed forms (`docs/trace-format.md:149-153`), which holds the same kinds. Q-10-1 described rule 9's
  second comparison on both forms (stop-10.md section 2: `A6.plant()` there for each) and R400 item 1 rules that
  comparison. On the committed forms the change only adds kinds (`claim()` keeps every line `plant()` keeps, the same
  way), so it makes the check stricter, with the tests below.
- **The rules document** ("The run gate on the v5 forms"): the section's first sentence said the run gate's replay
  compares what Requirement 5.A claims, exactly; it now says rule 9 runs twice, the first comparison checking more than
  the claim (never weakened) and the second exactly the claim, on every form, with checker-v7's two kinds named and
  the pre-scan cited. A2's planted-red anchor stays on one line and the section names no new plan step.
- **`tests/host/test_t12_rule9.py`:** its "trace" case pinned the perfect-clock line's old words ("'s plant fields are
  not what ..."); it now pins the claim's words. The case (a TRACE field moved by one, found by both replays) and its
  first expected line are unchanged; the words change because the comparison is no longer of the plant fields only
  (R400 item 1). `tests/host/test_a6_sim.py:392` pins the same old words on `host/a6_check.py` itself, which is not
  changed, and stays.
- **`tests/host/test_t12b_claim.py` (new, 20 tests):** one test per kind on `claim()`: each compared kind changed
  changes it (TRACE, CONTACT, FAULT, WRITER, ACCEPT, LOG), each excluded kind changed leaves it the same (STALL,
  `wall_ns`, `max_lateness_ns`, `mode`, LAUNCH, CYCLE, DENIED, CLIENT, REJECT); then the gate's rule 9 in a child
  with PATH and TMPDIR only: a FAULT F1 line's tick raised by one (a line simd recomputes from the scenario) in T-03a's
  committed run (the first simd section holding F1) and in the T-07 readout excerpt's simd.M2 is found by both
  replays; both sections replay unchanged; a planted STALL line is found by the first replay only; and a moved TRACE
  field gives the claim's words, never the old ones.

## 2. The pre-scan (R400 item 1; `step10b/prescan.txt`)
`docs/evidence/T-12b/step10b_prescan.py`, run in the red clone (HEAD `6483ab4`'s `host/a6_forms8.py`, before the
change), runs rule 9 twice on every section it replays: once with a6's `plant()` as the perfect-clock comparison and
once with `claim()` in its place (in that process only), and compares the two outputs; a line the second adds is a
section the claim's comparison would refuse. Its `claim()` is the tree's, line for line (`CLAIM_SAME=YES`). Cases: the
12 committed `runs` folders of git's tree at HEAD, by the gate's own command line (`replayed_runs=40`: a6's rule 9
replays a folder's acceptance runs only, none of T-01's, T-01b's, T-11's or T-11b's), and the 74 new-form sections of
the 14 committed excerpt files that `tests/host/test_t12_rule9.py` replays, built as that test builds them; those
sections hold `F1=22 F2=11 F3=7 F5=11 F6=8 F7=10 F8=4` FAULT lines, T-07b's four F8 lines with their live `pgid=` and
`sent=` among them. Result: every folder `SAME`, every excerpt file `SAME`, `PRESCAN10B differs=0`. So no committed
section's FAULT line (nor any other line of the claim's kinds) differs under the perfect clock: R400 item 1's stop does
not arise. Two controls show the swap reaches both forms' replay: a FAULT F1 line's tick raised by one in T-03a's
`lab-20261113T155416Z` simd.C2 and in the T-07 readout excerpt's simd.M2 adds a perfect-clock line only under the
claim (`CONTROLS seen=2 of 2`).

## 3. Findings
1. **Before the change, the perfect-clock replay did not see a recomputed FAULT line** (information): a FAULT F1 line
   moved by one tick was refused by the first replay only (the red below shows the one line). The first replay compares
   FAULT under the run's recorded wall times, so such an edit was refused before this step as well; the perfect-clock
   replay now refuses it too, as the claim says.
2. **The pre-scan's committed-form control first edited the wrong section** (the script's own fault, found in its trial
   before the record): it changed simd.C1's text, which holds no FAULT F1 line, and saw nothing. It now takes the first
   simd section that holds one (simd.C2) and edits that section's lines (`CONTROL ... SEEN`).
3. **Record run 1 left part of an absolute path in `step10b/prescan.txt`** (the script's own fault): it cut T-11's and
   T-11b's gate line at 100 characters inside the repository's path, so the record script's `<repo>` replacement did not
   match it. The pre-scan now writes its repository as `<repo>` before it cuts a line; run 1's records are kept under
   `build/t12b/step10b/record-run1/`; compared with run 2's (times and temporary names aside) they differ only in those
   two lines and the script's own sha256.
4. **A fourth automatic compaction came during this step, and R339's re-read came late** (the builder's fault):
   `docs/evidence/T-16/compactions.py` gives `compaction 2026-12-11T01:46:53.638Z trigger=auto (transcript line 5938)`,
   after the new test's first try and before the old pin was moved. The re-read (`next-120.txt`, sha256 4f435bd7 as
   printed; `docs/tasks/T-12b.md` whole, R392-R400; the whole resume note, 395 lines) was made after record runs 1 and
   2, before this commit; nothing in them changes what this step did.

## 4. Red, then green (`step10b/red.txt`, `step10b/green.txt`)
**Red** (`step10b/red.txt`): a clone of HEAD `6483ab4` (HEAD's `host/a6_forms8.py`) with the two test files copied in
and staged (the header says "the step's test file"; both are listed with their sha256). `test_t12b_claim.py`: `Ran 20
tests ... FAILED (failures=3, errors=15)`: the 15 tests of the kinds stop at `AttributeError: module
't12b_claim_a6_forms8' has no attribute 'claim'` (the function is new); `T12B-C-gate-committed-fault` and
`T12B-C-gate-new-fault` show the one recorded-walls line and no perfect-clock line (HEAD's perfect comparison leaves
FAULT out); `T12B-C-gate-wording` shows the old words. The two controls (`T12B-C-gate-hold`, `T12B-C-gate-stall`)
pass on HEAD. `test_t12_rule9.py`: `Ran 3 tests ... FAILED (failures=1)`, its "trace" case on the old words.

**Green** (`step10b/green.txt`), the tree: `Ran 20 tests ... OK`; `Ran 3 tests ... OK`; every test file of T-12 and
T-12b: `Ran 289 tests ... OK` (step 10a's 269 and these 20).

## 5. The gate before and after on every committed run (`step10b/gate.txt`)
HEAD's `host/a6_forms8.py` (the red clone's) and the tree's, each on the 12 committed `runs` folders of git's tree:
`GATE_SAME=YES (12 folders)`, every folder's exit status and output the same (T-01b, T-02, T-04b, T-04c, T-04d and
T-05: `A6 PASS`; T-01, T-03a, T-03b and T-03c: `A6 FAIL` with the same failed runs as before; T-11 and T-11b: no run
the gate reads). The new words appear only on a perfect-clock difference, and no committed run has one.

## 6. Mutants (`step10b/mutants.txt`)
`MUTANTS caught=8 of 8`, each by the failure tag it names. R400 item 1's two: `c-stall-compared` (STALL added to
`CLAIM`, `T12B-C-excluded-STALL`) and `c-fault-dropped` (FAULT taken out, `T12B-C-compared-FAULT`); beside them
`c-log-dropped` (`T12B-C-compared-LOG`), `c-summary-compared` (SUMMARY added, `T12B-C-excluded-max-lateness-ns`),
`c-wall-kept` (TRACE compared whole, `T12B-C-excluded-wall-ns`), `c-committed-plant` (the committed forms keep a6's
`plant()`, `T12B-C-gate-committed-fault`), `c-new-plant` (the new forms keep it, `T12B-C-gate-new-fault`) and
`c-old-words` (the committed form's line keeps a6's words, `T12B-C-gate-wording`). A tag spells a kind's `_` as `-`
(the mutant script's tag pattern has no `_`).

## 7. The calibration list (`step10b/calibration.txt`)
Remade at HEAD by its own script: `CAL rows=168 lines=458`, `CAL=PASS`; `CAL_ROWS_SAME=YES (458 lines)`. R398 item 2:
`CAL_INPUTS=MOVED 2 of 68: docs/spec-v1.md tests/host/fixtures-t12/EXPECTED.txt`, both changed by `d3337a3` (step
7c), as before (`cal_inputs.py` exits 1 when an input moved, as at step 10a); this step stages none of the list's
inputs.

## 8. Files, index and suite
This record is run 2 (no file changed after it; run 1 under `build/t12b/step10b/record-run1/`, finding 3). Staged by
path (`build/t12b/step10b-paths.txt`, 15 files: the seven files of the change, this report and `step10b/`'s seven
records), with the tests' lists searched for them (`step10b/lists.txt`: only `host/a5-check.sh:76`, A5's scan of every
tracked text file, takes them). Then `step10b-files.sha256`, `index-step10b.txt` (`index_matches_tree=YES`) and the
suite `step10b`. Compactions this session: 4, all automatic (finding 4).

**Next: plan step 11** (`v8b-list.txt`, then A4 on the committed runs: `DIFF=0`, `LISTED`, `DIFF_V7`).
