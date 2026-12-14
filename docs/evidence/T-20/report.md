## T-20 report

Card T-20, what a judge sees (`docs/tasks/T-20.md`; R422 item 3, R423), on branch `plant-2d` (master `2ac2596`, not
merged), one NEXT (140) on 2026-12-13, New York time, from `a13864e`. The plan and the step records are
`docs/evidence/T-20/plan-140.md`, with 20 notes for the lead. What it leaves:
- `README.md`: the lead's top (`docs/readme-top.md`) as its first screen, under the name Brakepoint, every `{...}`
  filled from a committed record; the plain report card from f1's checker-v8 verdicts; a "Commands" section from
  T-13a's draft with real output of `./brakepoint` (`docs/evidence/T-20/commands/`, made by `commands.sh`); the old
  text below; R423's Limits line.
- `docs/evidence/T-20/hero/hero.html`: the replay page of f1's C7 and C6 with checker-v8's verdicts, written by the
  committed generator `host/hero_page.py` (unchanged) through the card script `docs/evidence/T-20/replay_page.py`
  (R423: K5-K8's titles added in memory, copied from the checker's headings in f1's `C7.md`).
- `docs/evidence-index.md`: each claim of the README's first screen and each voice line beside its file, line and
  that line's text (99 rows), the statements with no record, and three notes.
- Three checks, with their tests in `docs/evidence/T-20/tools/` (run by `make host-test`): `claims_check.py` (A1),
  `page_check.py` (A2; it needs nodejs, so its Python half is `tools/test_t20_replay.py`), `words_check.py` (A3).
- Nothing under LAB_PATHS changed (A4).

| Step | Exit code | Result |
|---|---|---|
| 1, item 1: the README's top, the report card, Commands: `441cb1e` | 0 | suite s1: host-test PASS 2633, hero-test PASS 56; A1=FAIL then on its one open placeholder only (item 2's) |
| 2, item 3: the evidence index: `8335edb` | 0 | suite s2: host-test PASS 2635, hero-test PASS 56 |
| 3, item 4: the words check: `122fc73` | 0 | suite s3: host-test PASS 2644, hero-test PASS 56; A3=PASS |
| 4, item 2: the replay page (R423): `162dd7a` | 0 | suite s4: host-test PASS 2652, hero-test PASS 56; A1=PASS, A2=PASS, A3=PASS |
| The close: this report and `close/`: this commit | 0 | see Tests |

Acceptance (each verdict's scope: these files at `162dd7a` and this commit, on this computer; the commands run from
the repository's root):
- **A1 PASS.** `python3 -I -B docs/evidence/T-20/claims_check.py` -> `CHECKS 171, FAILED 0`, `A1=PASS`, exit 0
  (`close/claims-check.txt`). It checks: no `{...}` left in the README; each number of the README's new sections equal
  to its record (the file, the line, that line's text, the conversion), and no number there that no claim covers; the
  report card's cells equal to f1's matrix (`docs/evidence/T-12c/f1/verdicts/matrix.md`); the Commands table and its
  paragraph equal to T-13a's draft; each example line a line of its record; each of the evidence index's 99 rows: the
  file tracked, the text on the cited line, the claim in the README or the voice lines. Its 16 tests
  (`tools/test_t20_claims.py`): the tree itself, a green copy, the printed verdict, 13 planted reds.
- **A2 PASS.** `python3 -I -B docs/evidence/T-20/page_check.py` -> 20 checks PASS, `A2=PASS`, exit 0
  (`close/page-check.txt`):
  - the page names nothing outside itself: no URL scheme, `<link>`, `<img>`, `<iframe>`, `src=`, `@import`, `url(`,
    `fetch(`, XMLHttpRequest or WebSocket; two inline scripts;
  - its data names f1's run `lab-20261213T210439Z`, rows C7 and C6, `checker-v8`, and the footer `Recorded in
    emulation (QEMU, TCG) · QNX 8.0 · checker-v8`;
  - each row's verdicts equal f1's checker-v8 JSON (C7: K1 FAIL, K2 FAIL, K4 PASS, K6 PASS; C6: K1, K2, K4, K6 PASS;
    K3, K5, K7, K8 do not apply to either); each title equals the checker's heading in f1's `C7.md`;
  - T-05's harness `tests/hero/hero_frames.js` runs the page's own script under nodejs at every cycle of the three
    views (701 frames each, none throws), and the Results view draws FAIL for C7 and PASS for C6;
  - `replay_page.py` run again writes the same bytes (sha256 `10d8ec7eaf8b9ae4...`).
  `make hero-test` (tests/hero): PASS 56 in every suite of this NEXT (Tests). Assumption: "opens offline" is checked
  without a browser (none on this computer); how the page looks is UNVERIFIED.
- **A3 PASS.** `python3 -I -B docs/evidence/T-20/words_check.py` -> `HITS=0`, `A3=PASS`, exit 0
  (`close/words-check.txt`), over README.md, docs/evidence-index.md, docs/voice-lines.md, docs/report-card-plain.md,
  docs/readme-top.md and the replay page. Its allowances, each an exact text with a count and a reason, are printed
  and fail when their text is gone: one option name (`--secpol=secure`), four README numbers that are settings or the
  host's clock, and voice line L10, which L11 qualifies (plan note 15). Its 9 tests: `tools/test_t20_words.py`.
- **A4 PASS.**
  - `make host-test`: PASS (Tests).
  - `./verify.sh --evidence-only` at `162dd7a` -> exit 0 (`close/verify.txt`, its last lines: the planted rows
    refused, `checker: checker-v8 (013d2b5ac24f06fd2b87d14c13d227d9190701ea)`).
  - `bash --norc docs/evidence/T-20/lab_paths.sh a13864e` (the 14 LAB_PATHS of `host/freeze_check.py`: `git diff
    --name-only a13864e HEAD` over them, and `git status --porcelain` over them) -> `changed since a13864e: none`,
    `uncommitted under LAB_PATHS: none`, `LAB_PATHS_UNCHANGED=YES`, exit 0 (`close/lab-paths.txt`).

Tests: `make host-test` (serial, the close's mode, R413) on the staged close files
(`timeout 3700 bash --norc docs/evidence/T-20/suite.sh close1 close`; `close/suite-close1-host.txt`,
`close/suite-close1-hero.txt`, `close/suite-close1-times.txt`):
- `host-test: PASS (2225 tests, 0 skipped)` for `tests/host`, and PASS for each of the 13 tools folders (T-20's: 32
  tests): 2652 tests in the 14 folders, 0 skipped, 0 result lines ending FAIL or ERROR, `host-test exit=0`
  (`host_seconds=1300`).
- `hero-test: PASS (56 tests, 0 skipped)`, `hero-test exit=0`.
- Kernel log: 0 fault lines (R305). The hash list: 9 files OK (`check rc=0`). `compgen -e`: no QNX_ name (R311).
- Before it, `git fsck --full` at `162dd7a`: exit 0, its only lines 594 `dangling` objects (`close/fsck.txt`).
This list was written after that run (`close/report-after-suite.diff.txt`). The suite on the finished index is
suite-par's (its records in `build/t20/suite-close2-*.txt`, not committed: adding them would change
the index after its suite); its result line is in the commit message.

Tool versions and exact command lines:
- This computer: Ubuntu 24.04.5 LTS under WSL2, Python 3.12.3, GNU Make 4.3, GNU bash 5.2.21(1)-release, git 2.43.0,
  nodejs v18.19.1 (`/usr/bin/nodejs`, for `page_check.py` and `make hero-test`). No QNX tool and no QEMU ran in this
  card: every QNX fact here is from the committed records of f1, the owner's fresh run (its `env.txt`; the target's
  `uname -a: QNX noname 8.0.0`, `runs/lab-20261213T210439Z/serial.log:25`).
- The commands are each record's first line (`$ ...`) and each script's header.

Hashes (SHA-256, first 16 digits; the full values by `sha256sum` on these paths):
- The NEXT's copy `next-140.txt` `1b28cdbad0fa20e3...` (equal to next.sh's print); R423's file (in the mirror, the
  owner commits it) `846879de6955698f...`.
- Inputs: `host/hero_page.py` `ba96400f1c95650c...` (unchanged); f1's `C6.json` `b7a991d456540a3c...`, `C7.json`
  `828e5b0ac8a7ddad...`, `matrix.md` `f9239db455e88285...`, `serial.log` `d03e20e73c71a21b...`,
  `records/ktrace-decode.txt` `012d2503b94a4fd3...`; `tests/hero/hero_frames.js` `eac7a4c3891c11e7...`; `brakepoint`
  `e79b8dcd33085d80...`; the lead's drafts `readme-top.md` `ba49001a9e4fc05b...`, `report-card-plain.md`
  `4186752dc24fd736...`, `voice-lines.md` `7fd430a74002ac50...`. The page's other inputs, each with its hash:
  `step4/replay-page.txt`.
- Scripts: `replay_page.py` `405900af17e0177d...`, `page_check.py` `02c2b184fa5dec0b...`, `claims_check.py`
  `5e7938f5bfa3443d...`, `words_check.py` `b6fe75d4d44eb8c8...`, `commands.sh` `cbc610c65001a706...`, `lab_paths.sh`
  `260bba0e89096e83...`.
- Outputs: `hero/hero.html` `10d8ec7eaf8b9ae4...`; `README.md` `57e5698bccf7b346...`; `docs/evidence-index.md`
  `af7b9dc004c9b725...`.

Commit: this report's commit (not pushed). The steps: `441cb1e`, `8335edb`, `122fc73`, `162dd7a`.

Model / effort used, and any escalation: Opus 5.5 / xhigh, as the NEXT names; no escalation. One compaction in this
NEXT (`python3 -I -B docs/evidence/T-16/compactions.py <this session>` -> `compactions=1 (auto 1, manual 0, other
0)`, at 2026-12-14T02:00:15Z, after step 2's suite started). After it, the NEXT's copy, R423 and the card were read
again only during step 4, not first (Mistakes).

Assumptions every verdict depends on:
- The records are f1's as committed by T-12c (copies pinned in `docs/evidence/T-12c/copy_f1.py`); every number on the
  README's first screen is in emulation (QEMU, TCG), under the assumptions each row's report lists (e.g. f1's
  `C7.md` lines 175-211), and says nothing about a real robot.
- checker-v8 is the tag's commit `013d2b5`; its verdicts are read from its records, never made here.
- A2's "opens offline" is the page naming nothing outside itself and its script running in T-05's harness (nodejs,
  a made-up document), not a browser.

UNVERIFIED (not run or not checked):
- How the replay page looks in a browser, and how it plays (no browser here); a still image for the README (notes
  11, 19).
- The `doctor` example with the SDP loaded (it ran without it; note 14).
- The owner's `make a5-check` on this commit (not run here; the A5 searches for paths, home, login and e-mail were
  run by hand on each step's staged files, none found).

Deviations from the card and open questions (plan-140.md's notes; the ones that need the lead):
- Note 16: the page's stacked view shows the slow log above the normal log (T-05's order, the generator's usage
  line); the README's placeholder asked for the normal log on top. `--rows C6,C7` builds too (one line of
  `replay_page.py`).
- Note 17: the page's header and title say "Crash-Test Lab" (the generator's text), not Brakepoint; changing it
  needs a LAB_PATHS change or an in-memory change R423 did not allow.
- Note 8: "Both versions it wrote passed the lab's driving checks" holds as K1-K3 under checker-v8; the first
  version's M1 K4 is INCONCLUSIVE there.
- Note 9: voice line L12's "separate programs" against `docs/device-contract.md` line 3 (one process, simd).
- Note 1: the bundle's sha256 clause and F8's count were left out of the README (the submission card's).
- R423's file `_lead/T-20-ruling-1.md` is the owner's to commit.

Mistakes this round:
- `8335edb`'s message and step 2's record said the index had 98 rows; it had 92 (the count kept the six separator
  lines). Found while writing this report; the plan is corrected, the message stays (note 20).
- After the compaction the work went on from the summary: the NEXT's copy, R423 and the card were read again during
  step 4, not first. Nothing in them differed from what was being done.
- A plan edit put a stray `\n` line between two notes (a heredoc's escaping); seen in the file, fixed before staging.
- `441cb1e`'s commit ran git's auto-gc, which failed on the read-only worktrees folder (the commit was made); every
  commit after it runs with `-c gc.auto=0 -c maintenance.auto=false` (note 13).

Lessons for CLAUDE.md (owner applies):
- A table's row count is the count of its claim lines, made by a command for that report (here `grep -cE '^\|
  ("|L[0-9])'`), never table lines minus headings.

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-20/report.md`, then commit `_lead/T-20-ruling-1.md`
(R423).


## Close addendum (NEXT 141, R424)

R424 (`docs/tasks/T-20.md`, "Close triage", on `a58d393`) accepted A1-A4 and reopened T-20 for its items 1-4. NEXT
141 (`next-141.txt`, sha256 `4ff07242...`), from `20ae538`; plan, step record and 4 notes for the lead:
`plan-141.md`; records: `r424/`. Commits: `8ca0a11` (items 1-4), this commit (the addendum).
- **Item 1:** the page is built with `--rows C6,C7` (`replay_page.py`'s `ROWS`): it opens on the normal log, and its
  stacked view shows the normal log on top, the slow log below. The README's replay line says "(the normal log on
  top)".
- **Item 2:** `replay_page.py` lets `host/hero_page.py` (unchanged, sha256 `ba96400f...`) write its page to
  `build/t20/replay-build.html` (sha256 `55f7ac0b...`), then replaces "Crash-Test Lab" with "Brakepoint" in memory in
  the `<title>` and the header's name only, each found once in the build, none left (`r424/replay-page.txt` lines
  29-32); the page is sha256 `27235f60...`. The README's Limits line names "the page's name".
- **Item 3:** README, `docs/readme-top.md` and `docs/voice-lines.md` L2 say "the lab's collision and braking checks";
  the index's rows for the claim and for L2 name their rule, K1, K2 or K3, for each version, on their cited lines
  (rows for K2, and for L2's K3, added: plan-141 note 2).
- **Item 4:** L12 is R424's text in `docs/voice-lines.md` and the index (citing `docs/device-contract.md:3`); the
  index's L12 note is gone.

Item 5, each verdict's scope: these files at `8ca0a11` and this commit, on this computer:
- **claims_check PASS.** `python3 -I -B docs/evidence/T-20/claims_check.py` -> `CHECKS 178, FAILED 0`, `A1=PASS`,
  exit 0 (`r424/close/claims-check.txt`).
- **page_check PASS, the order and the name checked.** `python3 -I -B docs/evidence/T-20/page_check.py` -> 24 PASS,
  `A2=PASS`, exit 0 (`r424/close/page-check.txt`), among them `PASS DATA rows ['C6', 'C7']`, `PASS ORDER stacked
  view, 117 sampled frames: top and bottom [('Normal log', 'Slow log')]`, `PASS NAME <title> ['Brakepoint']`, `PASS
  NAME 'Crash-Test Lab' in the page: 0 time(s)`, `PASS NAME the header name the script draws: 353 time(s),
  ['Brakepoint']`. No browser: how the page looks is UNVERIFIED.
- **words_check PASS.** `python3 -I -B docs/evidence/T-20/words_check.py` -> `HITS=0`, `A3=PASS`, exit 0
  (`r424/close/words-check.txt`).
- **make host-test PASS.** `timeout 3700 bash --norc docs/evidence/T-20/suite.sh r424c1 close` on the staged
  addendum (`r424/close/suite-r424c1-host.txt`, `-hero.txt`, `-times.txt`): `host-test: PASS (2225 tests, 0
  skipped)` and PASS for each of the 13 tools folders (T-20's: 37 tests), 2657 tests in the 14 folders, 0 skipped, 0
  result lines ending FAIL or ERROR, `host-test exit=0` (`host_seconds=1292`); `hero-test: PASS (56 tests, 0
  skipped)`; kernel log 0 fault lines (R305); the hash list 7 files OK. These lines were written after that run
  (`r424/close/report-after-suite.diff.txt`); the suite on the finished index is suite-par's (records in
  `build/t20/suite-r424c2-*.txt`, not committed), its result line in the commit message.
- **git fsck --full:** at `8ca0a11`, exit 0, its only lines 597 `dangling` objects (`r424/close/fsck.txt`).
- **LAB_PATHS unchanged since a13864e.** `bash --norc docs/evidence/T-20/lab_paths.sh a13864e` -> `changed since
  a13864e: none`, `uncommitted under LAB_PATHS: none`, `LAB_PATHS_UNCHANGED=YES`, exit 0 (`r424/close/lab-paths.txt`).

No compaction in NEXT 141 (the session's one, NEXT 140's, came before it). The owner's first step: `!
tools/loop/handoff.sh docs/evidence/T-20/report.md`.
