# T-17 step 2b (NEXT 93 item 2; R363 on Q-S2-1): no CONTACT line without the full scan's records

Branch `plant-2d` at `334452d` (the owner's R363 commit; its core is `eefcd69`'s, step 2's); `master` is `2ac2596`.
Records made by `record.py`, as in step 2 (`notes.md`), named `*-2b.txt` in this folder.

## What changed
- `target/include/sim_core.h`, the CONTACT printer: in a 2D run the loop over the contact records runs only when the
  core has the full scan's records (`s->rec2d != NULL`), so a 2D run without them prints no CONTACT line; the line's
  y and heading come from those records alone (no 0 in their place). A 1D run's CONTACT line and a 2D run with the
  records are unchanged. Nothing else in the core changes.
- `docs/trace-format.md`, the 2D section's CONTACT block: one sentence (three lines) after its last bullet, added to
  the ruled text of R362 item 11 by R363; R363 rules its content, the words are mine:
  "A 2D run given no full-scan records (simd always keeps them) prints no CONTACT line, since the robot's y and
  heading at a tick are kept only there; its contact tick stays in TRACE's `contact` field and SUMMARY's `contact`,
  and the run ends incomplete (`complete=0`, rc 3), every tick lost (R363)."
  It was inserted by a script from `doc_sentence.py`'s own text, not typed.
- `tests/host/test_t17_replay.py`, the A5-nofull test: re-pinned to no CONTACT line in either fixture's run, and
  (stricter, as R363 states it) the contact tick still in SUMMARY's `contact=` (0 for d-contact, `none` for d-aisle)
  and TRACE's `contact` field (1 on every tick for d-contact, 0 for d-aisle); the module docstring says so.
- New: `doc_sentence.py` (the document check), `next-93.txt` (NEXT 93 verbatim, sha256 `dfcb35b6…` as next.sh
  printed it).

## Red, then green
- `red2b.txt`: the five modules (`run_tests.py`) on `eefcd69`'s core (the working tree's `target/` equal to HEAD's,
  which is `eefcd69`'s) with the re-pinned test: one failure, `A5-nofull d-contact: CONTACT lines ['CONTACT 0
  with=person x_um=20000000 y_um=0 heading=0', 'CONTACT 0 with=1 x_um=20000000 y_um=0 heading=0']`; every other test
  passes (grammar 6, sections 5, source 4, T-07 grammar 7; replay 4 of 5).
- `green2b.txt`: after the change, every module passes (replay 5 of 5), the same test files as `red2b.txt` (equal
  sha256 lines); 35 s for the five modules.
- `doc-red-2b.txt`: `doc_sentence.py` before the sentence: `trace-format.md` DIFFERENT at line 633 (the sentence
  missing), `scenario-format.md` SAME, `DOC=FAIL`. `doc-planted-2b.txt`: the sentence left out, a word of it changed,
  it one line early, an old line changed: each DIFFERENT, `PLANTED=PASS 4 of 4 seen`. `doc-green-2b.txt`: both SAME,
  no added line over 120 characters, `DOC=PASS`.
- `a2-2b.txt` (information): step 1's `a2_docs.py` on the new documents: `scenario-format.md` SAME; `trace-format.md`
  DIFFERENT, 654 lines against R362 item 11's 651, first at line 633, the R363 sentence; `A2=FAIL`, as expected now
  that R363 adds to the ruled text.

## CORE_SAME and A4_FULL again
- `core-same-2b.txt`: `CORE_SAME=PASS sections=1293 t07=33 cases=6000 scenario=7293 replay2d=7293`, no run differing
  (the 1D output against `44774f6`'s core, byte for byte); T-15's judge `IDENTITY=PASS ... same=1194 excluded=99`
  (information).
- `a4-full-2b.txt`: `A4_FULL=PASS cases=2000 fixtures=4 different=0`, the kinds as in step 2 (contact 754, obstacle
  contact 454, goal 650, ACCEPT with a yaw rate 1879, refused yaw 874), and each fixture's live section with the same
  line count and sha256 as `a4-full.txt` (a run with the full scan's records prints as before).
- `compile-try-2b.txt` (not asked; one command): `simd.c` compiles with the SDP's `ntox86_64-gcc` against the new
  headers, exit 0. Not a record of the QNX build.

## Not rerun, and why
- The mutants (`mutants.txt` is step 2's record at `eefcd69`): NEXT 93 does not ask for them, and m-p4's anchor text
  (the CONTACT printer's `s->rec2d != NULL ? s->rec2d[k].theta : 0u);` line) is gone (`grep -c` of it: 1 in
  `eefcd69`'s `sim_core.h`, 0 now), so `mutants.py` would refuse it as written (not run). The changed test's catch is
  its red run here on `eefcd69`'s core.
- The planted runs of `core_same.py` (`core-same-planted*.txt` are step 2's); the script is unchanged.
- `a2_docs.py`'s planted run (step 1's): the script is unchanged; its plain run is `a2-2b.txt` above.

## UNVERIFIED
- The QNX build: the owner's `make target` at this commit (NEXT 93 item 3), next.
