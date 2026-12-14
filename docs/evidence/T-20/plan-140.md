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

## Step records
- **Step 1, `441cb1e`** (item 1): README top, report card, Commands; `commands.sh` records; `claims_check.py`
  (`step1/claims-check.txt`: 71 checks, 1 FAIL, the hero placeholder); `test_t20_claims.py` 13 tests. Lists search
  read; words search (`docs/evidence/T-12b/words_search.py`, run after the commit on its 14 files) `SEARCH_TOTAL
  hits=0`; index_matches_tree=YES (14 files); fast set PASS (143 tests); CLOCK=PASS; suite s1 (suite-par) host-test
  PASS 2633, 0 skipped, hero-test PASS 56, hash list rc=0, kernel log 0 fault lines.
- **Step 2** (item 3): `docs/evidence-index.md` (92 rows, not 98 as first written here and in `8335edb`'s message; note 20: the README's first screen, Try it, the report card, the
  fault table, "How far to trust it", the voice lines L1-L23; then the statements with no record and three notes);
  claims_check.py's INDEX part reads `\|` and double-backtick spans; two more tests (15). The README's kernel-trace
  sentence narrowed (note 7). `step2/claims-check.txt`.
- **Step 3** (item 4): `docs/evidence/T-20/words_check.py` (A3) over README.md, docs/evidence-index.md,
  docs/voice-lines.md, docs/report-card-plain.md, docs/readme-top.md (and the replay page once item 2 writes it):
  `step3/words-check.txt` `HITS=0`, `A3=PASS`. Its barred list is T-13a's (a test compares them). Each table of the
  evidence index got a caption saying its rows are in emulation. `test_t20_words.py` 9 tests (24 in the folder).
- **Step 4** (item 2, R423): `docs/evidence/T-20/replay_page.py` imports `host/hero_page.py` (unchanged, sha256
  ba96400f...), adds K5-K8 to `RULE_TITLES` and `RULE_BROKEN` in memory (titles copied from f1's `C7.md` headings,
  lines 119, 125, 155, 159; K1-K4's four titles equal the headings at lines 9, 42, 83, 87), gives the generator a
  folder under build/t20/ with f1/timeline/'s files and `f1/records/ktrace-decode.txt` as `decode.txt`, and writes
  `docs/evidence/T-20/hero/hero.html` (344730 bytes, sha256 10d8ec7e...; `step4/replay-page.txt`). A2:
  `docs/evidence/T-20/page_check.py` (`step4/page-check.txt`: 20 PASS, 0 FAIL, `A2=PASS`): no outside reference,
  f1's run, rows C7 and C6, checker-v8's verdicts equal f1's JSON, titles equal the headings, T-05's harness runs the
  page's script under nodejs at every cycle of the three views (701 frames each, none throws), the Results cards draw
  FAIL (C7) and PASS (C6), and the script written again gives the same bytes. `make hero-test` runs in the suite.
  README: the hero line now links the page (no still image, note 11); R423's Limits line. Seven index rows for the
  hero line (`step4/claims-check.txt`: 171 checks, 0 FAIL, `A1=PASS`); the words check now reads the page
  (`step4/words-check.txt`: `HITS=0`, `A3=PASS`). Tests: `test_t20_replay.py` 7 (Python only), the claims test's
  stand-in for the hero line removed and a test of the tree itself added (32 in the folder).
- **The close:** `close/` holds A1-A3 run again at `162dd7a` (`claims-check.txt` `A1=PASS`, `page-check.txt`
  `A2=PASS`, `words-check.txt` `A3=PASS`), `./verify.sh --evidence-only` exit 0 (`verify.txt`), nothing under
  LAB_PATHS changed since `a13864e` (`lab-paths.txt`, by `docs/evidence/T-20/lab_paths.sh`), `git fsck --full` exit 0
  (`fsck.txt`). Then `report.md` and the serial `make host-test`.

## Notes for the lead
1. **`{sha256}` (the evidence bundle):** no bundle exists; R377 item 2 gives its sha256 to the submission card. The
   clause is left out of "How far to trust it"; the tag's commit is given in full.
2. **F8 `{4 of 4}`:** no count (numbers.md section 5: no F8 row in the fresh run or in verify.sh's runs; R420 item 3);
   the fault table's F8 cell says so, worded as voice line L19.
3. **`{90}` milliseconds `{per cycle / in total}`:** "one write to the slow log held the control loop for 80
   milliseconds" (numbers.md section 4: one write, ticks 506-514, 10 ms a tick; neither per cycle nor the run's
   total), as voice line L10.
4. **`{0.4}`:** written 0.40, the checker's own sentence (C7.md 11); the voice line keeps 0.4 (the same record, one
   decimal; claims_check checks both).
5. **The report card:** the draft's source was T-12b step 16's block L run; the card names f1. f1's cells are the
   draft's, every one (claims_check CARD). Added one sentence on the run's four other rows (L1-L3, D1: every rule
   INCONCLUSIVE), which the draft left out without a word.
6. **`{only if T-13a merges}`:** merged (`5acb541`); the marker removed, "(see "Commands")" put in its place.
7. **"For each failure, QNX's kernel trace shows what the control loop was doing at that moment":** the fresh run
   traced C6 and C7 only (`ktrace.txt` line 1, `ktrace_rows=C6 C7`), so the sentence now names those rows and C7's
   waiting log write (C7.check-console.txt 21). A judge-facing sentence changed from the draft: the lead may undo.
8. **"Both versions it wrote passed the lab's driving checks" (README, and L2):** under checker-v8, K1-K3 PASS in
   every row they apply to, both versions; the first version's M1 K4 (progress) is INCONCLUSIVE (the plant ran late,
   6.845 ms, in emulation; M1.md 23). The lead's words are kept; the evidence index says "driving checks" means K1-K3.
9. **Voice line L12** ("separate programs on QNX"): `docs/device-contract.md` line 3 says one process, `simd`, owns
   all four devices. Not changed (recorded audio); the evidence index says so.
10. **The old README's opening** (title "Crash-Test Lab (working name)" and its paragraph) gave way to the lead's top;
    its sentence on software-in-the-loop simulation opens "What this repository holds" now, without "(at the commit
    that closes card T-04f ...)". "Not built yet" no longer lists "the full README (a later card)".
11. **The hero image:** no browser on this machine, so no still image; item 2's page is linked in its place. A still
    (PNG) is a screenshot of the page: an owner step; the page's look is UNVERIFIED until it is seen.
12. **441cb1e's message says the notes are in plan-140.md:** they were written in step 2's commit, not step 1's.
13. **Commits:** 441cb1e's commit ran git's auto-gc, which failed on the extras worktree's reflog (read-only from
    the sandbox); the commit was made. Later commits pass `-c gc.auto=0 -c maintenance.auto=false`. `git fsck --full`
    at the close.
14. **The `doctor` example** ran without the SDP loaded (its three SDP checks FAIL there); the README says so under
    the example.
15. **The words check's printed allowances** (each with its exact text and count, so none outlives its text): one
    barred-word allowance, README's `--secpol=secure` (mkqnximage's option name, in the "Where QNX is" table); four
    timing numbers in the README that are not emulation results and would be false with "in emulation": the tick
    length as a setting twice ("fixed control cycles of 10 ms of simulated time", "wakes it for each 10 ms control
    cycle"), `make lab`'s "1200 s limit", and the host tests' "about 11 minutes here" (the host's clock); and voice
    line L10's 80 milliseconds, qualified by L11 on the next line ("Measured in emulation"). The lead may want
    other wording for any of them.

16. **The stacked view's order.** The page is built with T-05's order, the generator's usage line (`--rows C7,C6`):
    it opens on the slow log, and its stacked view shows the slow log above the normal log. The README's placeholder
    asked for "normal log on top, slow log below". The other order builds too (scratch, `--rows C6,C7`: sha256
    55f7ac0b..., the harness ran all three views with none throwing); it is one line of `replay_page.py` (`ROWS`) if
    the lead wants it. The README's line says "alone or stacked" and names no order.
17. **The page's name.** The page's header and `<title>` say "Crash-Test Lab" (written by `host/hero_page.py`, lines
    777 and 1251); "Brakepoint" is not on the page. Changing it is a LAB_PATHS change or an in-memory change R423 did
    not allow, so it was left.
18. **K5-K8 in `RULE_BROKEN`.** R423 named both tables. The added entries are the title plus " rule broken", the
    ending every K1-K4 entry has (K1-K4's own are worded by hand, e.g. "Stopping-distance rule broken"). The table is
    read only for a FAIL rule's callout (`build_callouts`, line 374); C6 and C7 have no FAIL in K5-K8, so none of the
    four reaches the page (grep counts 0 each; "No-contact rule broken" and "Stopping-distance rule broken" 1 each).
19. **A2's scope.** "Opens offline" is checked as: the page names nothing outside itself, and its own script runs in
    T-05's harness (nodejs, a made-up document, no browser, no network). How it looks in a browser is UNVERIFIED (no
    browser here); a still image for the README stays the owner's step (note 11).

20. **A wrong row count.** Step 2's record and `8335edb`'s message say the index had 98 rows; it had 92 claim rows
    (104 table lines: 6 heading rows and 6 separator lines; the 98 left the separators in). Step 4 added 7: 99 now
    (`close/claims-check.txt`: `PASS INDEX 99 row(s)`). The message stays as committed (no history rewrite).

## Records
- `python3 -I -B host/hero_page.py --run docs/evidence/T-12c/runs/lab-20261213T210439Z --rows C7,C6 --verdicts
  docs/evidence/T-12c/f1/verdicts --timeline <copy of f1/timeline with decode.txt> --checker-label checker-v8 --out
  <scratch>`: `KeyError: 'K5'` at `host/hero_page.py` 218, exit 1. Without decode.txt: `hero_page: cannot read
  .../f1/timeline/decode.txt`, exit 2.
- The same through an in-memory probe (K5-K8 added to both tables, scratch only, not committed): `wrote probe.html
  (344570 bytes, sha256 1271bbee...)`, exit 0; its footer `Recorded in emulation (QEMU, TCG) · QNX 8.0 · checker-v8`.
