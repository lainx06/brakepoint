# T-22, NEXT 143: the README's first screen links out (plan and step record)

NEXT 143 (`next-143.txt`, sha256 `f7a6dd91...`, equal to next.sh's print), card `docs/tasks/T-22.md` (R428), on
`plant-2d` at `7837607` (the owner's commit of the card and its four images; the card's base). Fresh session. The NEXT
runs the card to the report and stops only as R405 item 1 says; nothing here is one of those cases (no file under
`target/`, `checker/`, `checker8/`, `tools/loop/`, LAB_PATHS or CHECKER_PATHS changes; no verdict, rule or threshold
changes; the README's first screen gains a picture and a link the card asks for), so the plan is here and the work goes
on (note 1).

## Plan
1. **Records first.** `docs/evidence/T-22/profiler_numbers.py`: T-04d's `scope2/profiler_numbers.py` with f1's paths
   (the run `docs/evidence/T-12c/runs/lab-20261213T210439Z`, the filtered text `docs/evidence/T-12c/f1/timeline/
   C7.filtered.txt`), plus the filter record's event counts; its output `profiler-numbers.txt` is the record that the
   new page's trace numbers are checked against.
2. **The checks, red at the base.** `docs/evidence/T-22/claims_check.py` (A1): T-20's `claims_check.py` run unchanged
   (imported), then T-22's checks: IMAGE (the README's image line directly under the first paragraph, the image a
   tracked PNG, the link the Pages form of the committed page), LINK (every `github.io` link of the README is the
   Pages form of a tracked file under `docs/`), NOJEKYLL (`docs/.nojekyll` tracked and empty), ROW (the "Where QNX
   is" System Profiler row cites both pages), PROFILER (each number of `system-profiler-f1.md` either marked as the
   owner's screenshot, with its screenshot file tracked, or equal to its record's line through a stated conversion;
   a number covered by neither FAILs). `docs/evidence/T-22/words_check.py` (A2): T-20's barred-word list and timing
   rule (imported) over every changed text file: barred words everywhere, the timing rule on the two judge-facing
   files. Run at the base: red (the README has no image yet, the page does not exist).
3. **Scope 1-3.** The README's top (image, caption, the live-link line; "The replay:" shortened); `docs/.nojekyll`;
   `docs/evidence/T-20/system-profiler-f1.md`; the README's System Profiler row.
4. **Green.** Both checks, T-20's three checks, tests in `docs/evidence/T-22/tools/` (green copies, planted reds,
   the tree itself, `profiler-numbers.txt` equal to a fresh run).
5. **Commit 1** (scope 1-4), with the standing items. **Close**: `report.md` (A1-A4), serial `make host-test`,
   `git fsck --full`, LAB_PATHS and CHECKER_PATHS unchanged since `7837607`.

## Step records
- **Records** (`profiler-numbers.txt`, by `python3 -I -B docs/evidence/T-22/profiler_numbers.py`): from f1's committed
  filtered text (sha256 `e2697644...`, the filter record's): last kept event 7392.497 ms after the first; buffers CPU 0
  1..179, CPU 1 1..196, 375, none missing; the full decoded text's 161090 events less one BUFFER event per buffer is
  160715, the IDE's count; simd pid 1097750, logblock pid 1097751; log write 6 (thread 1, 53 bytes) sent at 5169.977 ms
  (tick 506), its call exits at 5248.832 ms (tick 514), 78.855 ms; the controller's thread 1 THREPLY at 5169.985 ms,
  THREADY at 5248.788 ms; a THREADY at 5169.838 ms, priority 30, policy 1: the selected event-list row. Every time in
  emulation (QEMU TCG), for this one recorded row. `tools/test_t22_profiler.py`: the record equals a fresh run.
- **The checks, red at the base** (`red-green/`): at a clone of `7837607` the claims check exits 2, `A1=INCONCLUSIVE`
  (the page is missing: `claims-at-base.txt`); with only the page and its record added to that clone's index, 8 FAILs,
  each a README or `.nojekyll` check (IMAGE 4, LINK 2, NOJEKYLL 1, ROW 1), the page's own checks PASS
  (`claims-base-plus-page.txt`). After scope 1-3: `CHECKS 249, FAILED 0`, `A1=PASS` (`claims-green.txt`; T-20's 181
  checks among them); words `HITS=0`, `A2=PASS` (`words-green.txt`).
- **Scope 1** (README): the image line, the caption, the card's line word for word, then "The replay:" without its last
  two sentences (both now said just above it). The "Where QNX is" intro says "viewing traces" (two now).
- **Scope 2**: `docs/.nojekyll`, 0 bytes.
- **Scope 3**: `docs/evidence/T-20/system-profiler-f1.md`; the README's System Profiler row cites it after T-04d's.
- **Tests** (`docs/evidence/T-22/tools/`, run by `make host-test`): `test_t22_claims.py` 16, `test_t22_words.py` 8,
  `test_t22_profiler.py` 2: 26 PASS (`python3 -I tests/host/run.py docs/evidence/T-22/tools`); T-20's 37 PASS.
- `suite.sh` and `index_check.py` copied from T-21's with T-22's paths.

## Notes for the lead
1. **No plan wait.** CLAUDE.md asks for a plan and the lead's OK per card; NEXT 143 runs the card to the report (as
   NEXT 142 did). The plan is above and the work went on; the lead may undo any of it.
2. **The card's input hashes.** The card says each input's sha256 is in its commit message; `7837607`'s message holds
   none. Taken here (`sha256sum`): `docs/img/replay-results.png` `ec27bcb8eff32305...`, the three screenshots
   `a75bf2be...` (summary), `1ce3bea9...` (timeline), `546466a6...` (selection); the card `b1656cb1...`. The card's
   `27235f60...` is the replay page's hash (equal now), not the image's.
3. **Three index rows added.** The README says every claim of its first screen is beside its record in
   `docs/evidence-index.md`; the caption ("C6, PASS", "C7, FAIL") and the card's line ("nothing to install") are new
   claims there, so the index gains three rows citing the page check's lines 54, 55 and 36 (T-20's INDEX check reads
   them). The "Recorded in emulation" row's claim is now the caption's (the paragraph's sentence moved there).
4. **"Marked as read by the owner."** The page marks each screenshot number `"..." (owner's screenshot)`: what the
   owner's IDE showed on the screen, in the owner's screenshot. The builder read them off the images; the card's own readings
   (its lines 26-29) are checked to be among them. "Near 5.2 s" is not written: the screenshot prints no 5.2; the page
   gives the axis marks either side of the span ("4.500 s", "5.625 s").
5. **The IDE's event count.** 160,715 is not the decoded text's 161090; it is that less one BUFFER event per buffer
   (375). That the IDE counts that way is an inference, UNVERIFIED; the page says so.
6. **The owner's copy.** The SHA-256 of the file the owner opened is not recorded; the page says the card states it is
   f1's C7.kev, UNVERIFIED, and that the Summary's counts agree with that file's records.
7. **The live link.** `https://lainx06.github.io/brakepoint/...` is the card's text; it holds the GitHub account name
   (the owner's commit of the card already carries it). A5's login search is the machine's login as a whole word, and
   does not match it. Whether the link opens is UNVERIFIED: no network here, and the repository's rename and Pages are
   the owner's.
8. **The lists search after staging.** CLAUDE.md says "before staging"; `lists_search.py` refuses files that are not
   staged (it asks the index), so the files were staged by path first, then the search was run and read.
9. **The words check's scope.** Barred words over every text file this card wrote (`FILES`), T-20's files as before,
   and the timing rule on the new page; the command records under `red-green/` and `close/` are left out (they print
   the checks' own texts). `--changed 7837607` lists every changed file with its kind; it also lists
   `.claude/settings.local.json`, a session settings file that is not the card's and is never staged (the check runs
   git without HOME, so the owner's global ignore file is not read).

## Close record
- Committed: `bdd649d` (scope 1-4; suite s1, suite-par: host-test PASS 2688 tests, 0 skipped; hero-test PASS 56).
- `a3/`: `fsck.txt` (exit 0, its only lines 613 `dangling` objects) and `paths.txt` (`PATHS_UNCHANGED=YES`), both at
  `bdd649d`. `close/`: `claims-check.txt` (`CHECKS 249, FAILED 0`, `A1=PASS`), `words-check.txt` (`HITS=0`,
  `A2=PASS`). `words_check.py` now also lists `suite.sh` and `index_check.py` (`bdd649d`'s left them out; stricter,
  no hit). `report.md` holds A1-A4, A4 the owner's.
- Suite c1 (close, `make host-test` serial, on the staged close files): PASS 2688 tests in 16 folders, 0 skipped,
  `host_seconds=1322`; hero-test PASS 56; hash list 7 OK; kernel log 0 fault lines. Its records copied to `close/`;
  the report's Tests lines written after it (`close/report-after-suite.diff.txt`). Suite c2 (suite-par) on the
  finished index, before the commit.
