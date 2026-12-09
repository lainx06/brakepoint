# T-12b step 2: the spec amendment (NEXT 115 item 3; R392 items 1 and 2; plan sections 2.8 and 8 step 2)
Builder, 2026-12-09 (New York), on `plant-2d` after step 1b (`5723dd2`). One commit.

## 1. What changed
`docs/spec-v1.md` gains one dated section at its end, "Amendments from T-11b and T-12, 2026-12-09" (42 lines; the file
193592 bytes, sha256 `b09f0356`, before; 196846 bytes, sha256 `e3576b26`, after). Nothing above it is edited, so
every line number another record cites in the file stays true. The section holds the three texts plan section 2.8
names, each item citing its ruling, each ruling quoted word for word from its committed card:
1. OR2 and OR3 reach allowance files only: R374 item 1 (`docs/tasks/T-11b.md`), narrowing OR2 (a) and OR3 (a) of the
   SP-02 section (spec lines 2427-2434).
2. D2.6's refusal of a goal too near the start is the checker's: R385 item 8 (`docs/tasks/T-12.md`), on D2.6 (a)'s
   sentence at spec lines 592-593.
3. The supervisor rule on F8 rows: R345 Q-S2-2 (`docs/tasks/T-07b.md`), then R385 items 10 and 11
   (`docs/tasks/T-12.md`), for K3, K4 and K8.
Besides the quotes, the section has an opening paragraph (what it is, how it was made, that nothing above is edited and
no ruled decision changes, R392 item 2) and one heading sentence per item naming its ruling, card and the spec text it
touches. R392 item 2 says "each line citing its ruling"; this step reads that as each item (a quote wrapped over
several lines cannot cite on every line without changing the quote).

`docs/evidence/T-12b/step2_amend.py` (sha256 `24eab33a`) builds the section: each quote is found by its first and last
words in the card's blob at the given revision, unwrapped (each non-blank line stripped, joined by single spaces, so
the card's list number stays out), and written as a Markdown block quote wrapped at 120 characters. It refuses unless
the working tree's spec is the revision's blob byte for byte. `docs/evidence/T-12b/step2_amend_check.py` (sha256
`03e8a698`) checks the result and imports nothing of the builder: BASE (the spec begins with its blob at `--base` and
is longer), HEADING (one heading, the section's), ITEMS (items 1-3 in order, each naming its rulings and cards), QUOTES
(the five block quotes, each word for word in its card's unwrapped blob and starting with its ruling's name), LINES (no
line over 120 characters).

## 2. Red, made, green, planted
Command: `timeout 600 bash --norc docs/evidence/T-12b/step2_record.sh` (sha256 `ee54c271`), with base `5723dd2`; every
child under `env -i` with PATH only.
- `step2/red.txt` (sha256 `0264e906`): the check on the spec before the section: `AMEND BASE FAIL`, `HEADING FAIL`,
  `ITEMS FAIL`, `QUOTES FAIL`, `LINES PASS` (no appended line), `amend_check: FAIL (BASE HEADING ITEMS QUOTES)`, exit 1.
- `step2/amend.txt` (sha256 `744f4d2e`): `step2_amend: rev 5723dd2a...; docs/spec-v1.md sha256 b09f0356... (193592
  bytes) -> e3576b26... (196846 bytes), 42 lines appended`, exit 0.
- `step2/green.txt` (sha256 `db1c4618`): all five checks PASS (`adds 3254 bytes`, `5 quotes; each word for word`),
  `amend_check: PASS`, exit 0.
- `step2/planted.txt` (sha256 `3091c983`): five copies changed in memory, each caught by its own check:
  `RED earlier-line BASE FAIL` (the plan's red: one earlier line changed), `RED quote-word QUOTES FAIL`,
  `RED second-heading HEADING FAIL`, `RED item-ruling ITEMS FAIL`, `RED long-line LINES FAIL`, `red=5/5`, exit 0.
  A trial before the record found the item-ruling copy too weak (it removed the ruling from the item's first sentence
  only, and the item names it twice); the copy now removes every mention in the appended part, and was tried again
  before the record.

## 3. SP-01's spec check, as data (`step2/spec-check.txt`, sha256 `9382f12a`)
`docs/evidence/SP-01/spec_check.py` (unchanged) with `--rev 5723dd2`, on the amended spec and on the spec before it.
Before: `spec_check: FAIL (2 checks: PATH-NEW, PATH-STALE)`; after: `spec_check: FAIL (3 checks: PATH, PATH-NEW,
PATH-STALE)`. The CHECK lines that differ: HEADING-UNIQUE `headings=125` -> `126` (PASS both), and PATH `PASS
paths=497` -> `FAIL paths=504 (2 failures)`: the two failures are this section's own scripts,
`docs/evidence/T-12b/step2_amend.py` and `step2_amend_check.py`, which "do not exist at REV" until this commit adds
them.
PATH-NEW's and PATH-STALE's CHECK lines (their failure counts) are the same before and after; those failures are older
than this card, as T-07b's stop 2 recorded. No verdict of this step rests on this check.

## 4. Pins searched before the change
`git grep -n 'spec-v1' -- tests host tools checker checker8 Makefile verify.sh 'docs/evidence/*/tools'`: only
`checker8/thresholds.json` names the spec, by section headings (`### D2.6 ...`, `### D2.7 ...`), which the append does
not touch; SP-01's tool tests run the spec check on fixture repositories, not on this file. The baseline at `fbc7860`
does not guard `docs/spec-v1.md` (its guarded list is in `docs/evidence/T-12/close/paths-check.txt`).

## 5. Files, index and suite
Committed by path (hash list `docs/evidence/T-12b/step2-files.sha256`): `docs/spec-v1.md`, this file, the three
scripts, the five records in `step2/`, and `step2/lists.txt` (T-12's lists search over the staged files). The index
check and the suite's summary are `index-step2.txt` and `suite-step2.txt` beside them.
