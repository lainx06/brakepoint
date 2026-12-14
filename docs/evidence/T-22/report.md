## T-22 report

Card T-22, the README's first screen links out (`docs/tasks/T-22.md`, R428), on branch `plant-2d` (master `2ac2596`,
not merged), one NEXT (143) on 2026-12-14, New York time, from the card's commit `7837607`. The plan and the step
records are `docs/evidence/T-22/plan-143.md`, with 9 notes for the lead. What it leaves:
- `README.md`: under the first paragraph, the image `docs/img/replay-results.png` as a link to the live page
  `https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html`, one caption line ("... Recorded in emulation
  (QEMU, TCG)."), and the card's line word for word: "Open the replay in a browser, nothing to install:
  https://lainx06.github.io/brakepoint/evidence/T-20/hero/hero.html (or open the file from a clone)". "The replay:"
  stays, without its last two sentences (both now said just above it). The "Where QNX is" System Profiler row cites
  the new page after T-04d's. The video's link is not added (the submission card's).
- `docs/evidence-index.md`: three rows, for the caption and the card's line (plan note 3).
- `docs/.nojekyll`: empty.
- `docs/evidence/T-20/system-profiler-f1.md`: in the form of T-04d's page: what the owner did, the file (f1's
  `C7.kev`, 6052583 bytes, sha256 `daab64cbe65618d5...`), and each screenshot's readings, each marked `(owner's
  screenshot)` and beside the record that agrees or disagrees; the hand-drawn 82.967 ms and the record's 80 ms both
  said. Its trace numbers are `docs/evidence/T-22/profiler-numbers.txt`, printed by `profiler_numbers.py` (T-04d's
  script with f1's paths) from the committed records.
- The checks `docs/evidence/T-22/claims_check.py` (A1) and `words_check.py` (A2), each running T-20's check unchanged
  first; their tests and the record's test in `docs/evidence/T-22/tools/` (run by `make host-test`).
- Nothing under LAB_PATHS or CHECKER_PATHS changed (A3).

| Step | Exit code | Result |
|---|---|---|
| Scope 1-4, the checks, red/green records: `bdd649d` | 0 | suite s1: host-test PASS 2688, hero-test PASS 56 |
| The close: this report, `a3/`, `close/`: this commit | 0 | see Tests |

Acceptance (each verdict's scope: these files at `bdd649d` and this commit, on this computer; the commands run from
the repository's root):
- **A1 PASS.** `python3 -I -B docs/evidence/T-22/claims_check.py` -> `CHECKS 249, FAILED 0`, `A1=PASS`, exit 0
  (`close/claims-check.txt`). T-20's 181 checks, unchanged, then T-22's:
  - IMAGE: the paragraph under the first is `[![...](docs/img/replay-results.png)](<the live page>)`; the image a
    tracked PNG, 441214 bytes, sha256 `ec27bcb8eff32305...`; the caption one line with "in emulation" and no number;
    then the card's line, word for word; then "The replay:".
  - LINK: the README's two github.io links are each the Pages form of `docs/evidence/T-20/hero/hero.html`, a tracked
    file under `docs/` (the Pages path is the path below `docs/`).
  - NOJEKYLL: tracked, empty. ROW: the System Profiler row cites both pages, both tracked.
  - The new page: 23 citations, each file tracked and each quoted text on its cited line (QUOTE); the quoted
    kev_bytes and kev_sha256 equal the committed `C7.kev`'s (FILE); 14 marked units with 21 readings in quotes, each
    under a heading (or beside a mark) naming a tracked screenshot, and the card's five readings (its lines 26-29)
    among them (SHOT); the four derived texts ("accepted at tick 506 and answered at tick 514", "that is 8 ticks,
    80 ms of simulated time", "the record's figure, 80 ms", "fresh lab run of 2026-12-13") made from their records
    (CLAIM); `NUMBER 0` numbers outside a quote, a screenshot reading or a claim.
  Red first (`red-green/`): at a clone of `7837607` -> `A1=INCONCLUSIVE (an input is missing)`, exit 2 (the page did
  not exist); with only the page and its record added to that clone's index -> `CHECKS 244, FAILED 8` (IMAGE 4,
  LINK 2, NOJEKYLL 1, ROW 1), exit 1. Its 16 tests (`tools/test_t22_claims.py`): a green copy, the tree itself, the
  printed verdict, 13 planted reds.
- **A2 PASS.** `python3 -I -B docs/evidence/T-22/words_check.py --changed 7837607` -> `HITS=0`, `A2=PASS`, exit 0
  (`close/words-check.txt`): T-20's check unchanged (README.md, the evidence index, the voice lines, the report card,
  the README top's draft, the replay page), then barred words over the 13 text files this card wrote (the new page,
  the plan, this report, the NEXT's copy, the record, the scripts and tests, the suite's and index check's copies) and the timing rule on the new page
  (every unit with a timing number says "in emulation"). `--changed` lists every file changed since `7837607`, each
  with its kind: scanned, empty (`docs/.nojekyll`) or a command's record (`red-green/`, `a3/`, `close/`), and the
  session's `.claude/settings.local.json`, not the card's and never staged (plan note 9). Its 8 tests
  (`tools/test_t22_words.py`).
- **A3 PASS.**
  - `make host-test`: PASS (Tests).
  - `git fsck --full` at `bdd649d` -> `exit=0`, its only lines 613 `dangling` objects (143 blobs, 457 commits, 13
    trees; `a3/fsck.txt`).
  - LAB_PATHS and CHECKER_PATHS, read from `host/freeze_check.py` (18 paths, listed in the record): `git diff
    --name-only 7837607 HEAD` and `git status --porcelain` over them at `bdd649d` -> `changed since 7837607: none`,
    `uncommitted (staged or not): none`, `PATHS_UNCHANGED=YES` (`a3/paths.txt`). This commit adds only
    `docs/evidence/T-22/` files.
- **A4 UNVERIFIED** until the owner's run: `make a5-check` on this commit, with the SDP loaded. Here the A5 searches
  for absolute paths, the home folder, the login name and the git e-mail were run by hand on each commit's staged
  files: none found.

Tests: `make host-test` (serial, the close's mode, R413) on the staged close files
(`timeout 3700 bash --norc docs/evidence/T-22/suite.sh c1 close`; its records `build/t22/suite-c1-*.txt`, copied to
`close/`):
- `host-test: PASS (2225 tests, 0 skipped)` for `tests/host`, and PASS for each of the 15 tools folders (T-22's: 26
  tests): 2688 tests in the 16 folders, 0 skipped, 0 result lines ending FAIL or ERROR, `host-test exit=0`
  (`host_seconds=1322`).
- `hero-test: PASS (56 tests, 0 skipped)`, `hero-test exit=0`.
- Kernel log: 0 fault lines (R305). The hash list: 7 files OK (`check rc=0`). `compgen -e`: no QNX_ name (R311).
This list was written after that run (`close/report-after-suite.diff.txt`). The suite on the finished index is
suite-par's (its records in `build/t22/suite-c2-*.txt`, not committed: adding them would change the index after its
suite); its result line is in the commit message.

Tool versions and exact command lines:
- This computer: Ubuntu 24.04.5 LTS under WSL2, Python 3.12.3, GNU Make 4.3, GNU bash 5.2.21(1)-release, git 2.43.0.
  No QNX tool, no QEMU and no browser ran in this card: every trace number is from f1's committed records (the owner's
  fresh run, `lab-20261213T210439Z`), and every screenshot reading is read off the owner's committed images.
- The commands are each record's first line (`$ ...`) and each script's header.

Hashes (SHA-256, first 16 digits; the full values by `sha256sum` on these paths):
- The NEXT's copy `next-143.txt` `f7a6dd91ba0d3a0a...` (equal to next.sh's print); the card `b1656cb1a347ef70...`.
- Inputs (plan note 2): `docs/img/replay-results.png` `ec27bcb8eff32305...`; the screenshots `profiler-f1-C7-summary.png`
  `a75bf2bebf83928d...`, `-timeline.png` `1ce3bea9de85cbc7...`, `-selection.png` `546466a6923d5294...`; the replay
  page `27235f60197e84e7...` (unchanged); f1's `C7.kev` `daab64cbe65618d5...`, `ktrace.txt` `d876a4c508a4e165...`,
  `C7.filtered.txt` `e2697644dda7125c...`, `C7.filter.txt` `82c604b18988d4d5...`, `C7.check-console.txt`
  `679e05b96d70bb5f...`; `host/ktrace.py` `4dbf8b9b3fe6ff83...` (unchanged); T-20's `claims_check.py`
  `4ed3b48b2c0fb4b7...` and `words_check.py` `b6fe75d4d44eb8c8...` (both unchanged).
- Scripts: `claims_check.py` `23805d92924853d4...`, `words_check.py` `f242d16daf69ca1a...` at `bdd649d`, `5c3646a443aa3de5...` at the close, `profiler_numbers.py`
  `a8ceaacaac22fade...`, `tools/test_t22_claims.py` `211396603a1bfcc1...`, `tools/test_t22_words.py`
  `933b2e9b910be8aa...`, `tools/test_t22_profiler.py` `3492ee0b887a12be...`.
- Outputs: `README.md` `9bba9273be82d756...`, `docs/evidence-index.md` `bc4f8f41ddcbe7da...`,
  `docs/evidence/T-20/system-profiler-f1.md` `a088b5ff24b63189...`, `profiler-numbers.txt` `733eb15534b1a41a...`.

Commit: this report's commit (not pushed). The step: `bdd649d`.

Model / effort used, and any escalation: Opus 5.5 / xhigh, as the NEXT names; no escalation. A fresh session; no
compaction (`python3 -I -B docs/evidence/T-16/compactions.py <this session>` -> `compactions=0 (auto 0, manual 0,
other 0)`).

Assumptions every verdict depends on:
- Every trace number is in emulation (QEMU TCG), for this one recorded row, from f1's committed records as T-12c
  committed them; the decoder's filter keeps every CONTROL event, so the span and the buffer count are the whole
  trace's.
- A screenshot reading is what the IDE showed on the owner's screen, read off the image; how the IDE computes it is
  not known here.
- GitHub Pages serves `docs/` at `https://lainx06.github.io/brakepoint/` once the owner renames the repository and
  turns Pages on for `docs/`; the check compares the link's form with a tracked file, not a live page.

UNVERIFIED (not run or not checked):
- That the live link opens (no network here; the rename and Pages are the owner's), and how the README shows the image
  on GitHub.
- That the file the owner opened is f1's committed `C7.kev` (its SHA-256 was not recorded; the Summary's counts agree
  with that file's records).
- That the IDE's 160,715 leaves out one BUFFER event per buffer (the numbers fit exactly; the IDE's rule is not known).
- The owner's `make a5-check` on this commit (A4).

Deviations from the card and open questions (plan-143.md's notes):
- Note 1: the plan was not posted for an OK before the work (NEXT 143 runs the card to the report).
- Note 2: the card's commit message holds no input hashes; they were taken here.
- Note 3: three rows added to `docs/evidence-index.md`, so that the README's line "Each claim on this screen is beside
  the record that shows it" stays true for the caption and the card's line.
- Note 4: the timeline's "near 5.2 s" is not written (the screenshot prints no 5.2); the page gives the axis marks on
  either side of the span.
- Note 7: the live link holds the GitHub account name, as the card's text does.
- Note 8: the lists search was run after staging, as `lists_search.py` requires.

Mistakes this round:
- The first claims-check draft took the card's pid reading from line 28; it is on line 29. Found by the check's first
  run, fixed before staging.
- The page's first draft had numbers outside any quote or claim (a "53-byte" in a table cell, "policy 1 is FIFO",
  "near 5.2 s", a quote broken over a line by its colon); the check's NUMBER line found each, and the page was
  reworded. One plant test first chose a reading that is on the page twice ("7.392 s"), so its card check could not
  go red; it now uses "160,715".
- The page and the plan first called the owner "he"; changed to "the owner".
- `bdd649d`'s words check left out two text files this card wrote, the copies `suite.sh` and `index_check.py`
  (its `--changed` listing showed them as not scanned); the close adds both to its list (stricter; no hit).
- The red/green records were first made before the page's last wording changes; all four were made again on the
  final files before `bdd649d`.

Lessons for CLAUDE.md (owner applies):
- A card's check that a number on a page is the record's should read the page's citations (`file:line` and the quoted
  text) mechanically, so that no number needs a hand-kept list.

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-22/report.md`.
