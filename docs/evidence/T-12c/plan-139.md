# T-12c NEXT 139: plan (the close, as R421 rules it)

NEXT 139 (`next-139.txt`, sha256 `47987c935a2a6b30...`, hash-matched with next.sh's print 5 of 12). Branch `plant-2d`,
HEAD at the start `aa9d3ef` (the lead's R421, on `32a000c`). Model: Opus 5.5 / xhigh (the owner's decision, as the NEXT
says). Same session as NEXT 135-138 (`ecb67973`): 3 automatic compactions so far, none during this NEXT yet.

R421: Q-138-1 (b): the tool `host/matrix_compare.py` is not changed; f2's comparison is its K1-K5 copy through the
unchanged tool (25 cells equal) and the card script for K6-K8 (40 cells, 0 differ). Both are already committed in
`step4/compare-f2.txt` (`32a000c`, `compare_f2.py`'s STEP3 and STEP4), so item 1 needs no new run: the close report
cites them by line. Q-138-2: T-12c closes without LAB_FREEZE-4. Q-138-3: the frozen files stay; the README's limits
say so.

## The commits (each: lists search read, words search, index check, the suite with no red test)
1. **The README and the guide:** README item 7 (frozen as the tag `checker-v8` on `013d2b5`; the owner's baseline
   `c24befd`), item 8 (A4's counts from `step4/a4-verify.txt`), and a new "Limits" section with R417 item 3's clock
   sentence, R419's motor-doubt sentence (Codex's second F2 sentence, `fix.md` note 4), R421 item 1's line (the
   tool's K1-K5 scope) and R421 item 3's sentence (the working label in the frozen files). The controller guide's
   sentence (`docs/controller-guide.md` 99-100): frozen as the tag `checker-v8`. No test reads either file's wording
   (`git grep` over `tests/`, `host/`, `tools/`, the Makefile, verify.sh). This plan and `next-139.txt` with them.
2. **The close:** `git fsck --full`; `make host-test` (`suite_par.sh close`, R413); the close report `report.md`
   (WORKFLOW's template: A1-A6, each with its command and output; the notes and UNVERIFIED items of every NEXT of the
   card); then the hand-off for the lead's close ruling and the owner's `make a5-check` (A6).

## Stops
R405 item 1's cases: a verdict that changes; anything under `target/`, `checker/`, `checker8/`, `tools/loop/`; a
published or judge-facing claim beyond what R421 rules; a red test; a ruling that cannot be followed as written.
