# T-20 plan and step record (NEXT 140; R422 item 3, R423)

NEXT 140 (`next-140.txt`, sha256 `1b28cdba...`, hash-matched with next.sh's print 6 of 12). Branch `plant-2d`, HEAD
`a13864e` (the owner's T-20 commits `89d0603`, `a13864e` on the merge `5acb541`). The card says "plan in the step
record; no wait".

## Facts found before the plan (commands and output in "Records" below)
- Item 2's generator `host/hero_page.py` (under LAB_PATHS, `host/freeze_check.py` 46-48) refuses f1's checker-v8
  reports: `KeyError: 'K5'` (its `RULE_TITLES`/`RULE_BROKEN` hold K1-K4 only). With those two tables extended in
  memory and nothing else changed, it wrote a page (exit 0). The card's own stop; asked; the lead ruled R423
  (`_lead/T-20-ruling-1.md`, sha256 `846879de...`, relayed by the owner): items 1, 3, 4 first; then item 2 by a card
  script that adds the K5-K8 titles in memory, each copied from the checker's own report heading in f1's records.
- f1's timeline folder has no `decode.txt` (the generator reads `traceprinter_sha256` from it); the decode recipe's own
  record is `f1/records/ktrace-decode.txt` (`copy_f1.py` 12-13, 91). The card script gives it to the generator under
  that name in a build/ folder: a file layout, a note, not a lab change.
- f1's matrix (`T-12c/f1/verdicts/matrix.md`) gives the draft report card's verdicts cell for cell on C1-C9, I1, I2.

## Steps (one commit each; the fast set, then suite-par, before each commit)
1. **Item 1, README** (`README.md`): the lead's top section as the first screen, every `{...}` filled from a committed
   record; the plain report card from f1's matrix; a "Commands" section from T-13a's draft with real output from f1's
   records, made by `docs/evidence/T-20/commands.sh` into `docs/evidence/T-20/commands/`; the existing text below,
   with Brakepoint as the name. `docs/evidence/T-20/claims_check.py` (A1) checks every number of the new sections
   against its record (README text, record file, line, the record's text, the conversion) and that no `{...}` is left.
2. **Item 3, the evidence index** (`docs/evidence-index.md`): each claim of the first screen and each voice line beside
   the committed file and line; claims_check.py also checks that each quoted record text is on its cited line.
3. **Item 4, the words check** (`docs/evidence/T-20/words_check.py`, A3): the claim words over the judge-facing files
   (whole words, any case), zero hits, an exact allow-list for option names with the reason printed; every timing
   number's paragraph says "in emulation". Card tests in `docs/evidence/T-20/tools/` (run by host-test's loop), red
   on planted copies.
4. **Item 2, the replay page** (`docs/evidence/T-20/replay_page.py`, R423): the page from f1's C6 and C7 into
   `docs/evidence/T-20/hero/`; the README's hero line and the Limits line; A2's checks.
5. **Close**: report, `make host-test`, `./verify.sh --evidence-only`, `git fsck --full`, LAB_PATHS diff empty.
Stop at 23:40 ET with a step record whatever is done (R423 item 4).

## Notes for the lead
(filled as the steps go)

## Records
- `python3 -I -B host/hero_page.py --run docs/evidence/T-12c/runs/lab-20261213T210439Z --rows C7,C6 --verdicts
  docs/evidence/T-12c/f1/verdicts --timeline <copy of f1/timeline with decode.txt> --checker-label checker-v8 --out
  <scratch>`: `KeyError: 'K5'` at `host/hero_page.py` 218, exit 1. Without decode.txt: `hero_page: cannot read
  .../f1/timeline/decode.txt`, exit 2.
- The same through an in-memory probe (K5-K8 added to both tables, scratch only, not committed): `wrote probe.html
  (344570 bytes, sha256 1271bbee...)`, exit 0; its footer `Recorded in emulation (QEMU, TCG) · QNX 8.0 · checker-v8`.
