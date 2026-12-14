# T-23 NEXT 144: stop (R405 item 1), for the lead

NEXT 144 (`next-144.txt`, sha256 `f4b3e511fc1fe0a5...`, the same as next.sh's print). Card `docs/tasks/T-23.md`
(R430). Branch `plant-2d`; HEAD at the start `9ae6893` (the owner's commit of the card and `docs/index.html`). Model:
Opus 5.5 / high, as the NEXT says. Fresh session, no compaction.

**Why this stops:** scope 2's README text, as the card words it, turns 7 committed tests of two closed cards red
(T-20's and T-22's checks of the README itself), so A4 (`make host-test` PASS) cannot hold unless those tests change.
CLAUDE.md forbids changing an expected output to make a check pass, and an unrequested change may only make a check
stricter. That is a ruling that cannot be followed as written. Scope 3 does not depend on the README and is done in
this commit (below). No verdict, rule, threshold, LAB_PATHS or CHECKER_PATHS file changed; nothing pushed.

## The try (README edited in place, the two folders' tests run, the README put back)
The proposed README lines are `try/readme-proposed.diff` (`git diff -U0`, sha256 `c7e69e65...`): the image's link
gets `#row=both&cycle=700&view=results`; under the caption, `Video (under 3 minutes): https://youtu.be/YMGbSB5ZDnU`;
the "Open the replay" line becomes "Open the replay in a browser, nothing to install: [the results view](<page>#row=both&cycle=700&view=results),
or [both runs from cycle 440](<page>#row=both&cycle=440), then press Play (or open the file from a clone)".

Command, per folder: `timeout 600 python3 -I tests/host/run.py <folder> "try (<folder>)"`. Records, with the
repository root written `<repo>`: `try/t20-tools-on-proposed-readme.txt`, `try/t22-tools-on-proposed-readme.txt`.
After the try, `git checkout -- README.md`; the README's sha256 is HEAD's again (`9bba9273...`).

| Test | Result | What pins it |
|---|---|---|
| T-20 `test_t20_claims` `test_green` | FAIL | T-20's NUMBER rule: `5 number(s) of the new sections outside a checked claim`: 700 and 440 (the fragments), 440 (the link text), 3 (the video line) |
| T-20 `test_t20_claims` `test_the_tree_itself` | FAIL | the same NUMBER line, on the tree |
| T-20 `test_t20_words` `test_green` | FAIL | T-20's TIMING rule: `README.md:13: 3 minutes with no "in emulation" in its unit` (the video line) |
| T-22 `test_t22_claims` `test_green` | FAIL | T-22's IMAGE and LINK checks: the image line must link to the page with no fragment; the "Open" line must be T-22's card line word for word; a github.io link must be a tracked file's Pages form, and `hero.html#row=...` is not one |
| T-22 `test_t22_claims` `test_the_tree_itself` | FAIL | the same, on the tree (7 FAIL lines) |
| T-22 `test_t22_claims` `test_card_line_changed` | FAIL | its plant searches for T-22's "Open" line, which is gone (`T22-PLANT ... is not in README.md once`) |
| T-22 `test_t22_words` `test_the_tree_itself` | FAIL | it runs T-20's words check on the tree: the TIMING line above |

The other 56 tests of the two folders passed (T-20 37 run, 3 failed; T-22 26 run, 4 failed).

## Questions
- **Q-144-1 (the closed cards' README tests).** Recommended (a): a ruling that lets T-23 change exactly these 7
  tests so each closed card's check keeps judging the README as its card closed it (`git show <close>:README.md`:
  T-20's close for T-20's tests, `307dffb` for T-22's), red first on the new README, green after; and T-23's
  `claims_check.py` judges today's README: T-20's check as it is, with its NUMBER line's loose numbers each required
  to sit inside a T-23 check (a fragment, the "cycle 440" link text, the video line), T-22's NOJEKYLL, ROW and
  PROFILER lines as they are, then T-23's IMAGE, LINK, FRAGMENT, VIDEO and ROOT (`docs/index.html`'s two targets)
  lines. (b) Another reading the lead gives.
- **Q-144-2 (the video line and the timing rule).** "under 3 minutes" is a length, not a lab timing result, but T-20's
  TIMING rule reads any time unit, and the line has no "in emulation". (a) T-23's words check exempts that one line by
  its exact text (a test shows any other wording still FAILs); (b) the line becomes `Video: <address>`, which the rule
  passes with no exemption. The video's length is UNVERIFIED here (no network in this card); the line is the card's.

## Done in this commit: scope 3 (A3) and scope 1's facts
- **LAB_FREEZE-4:** `locks/card` holds `T-12c` (sha256 `ee764d34...`), so the record is
  `docs/evidence/T-12c/lab-freeze.txt`, the folder's first (freeze_check numbers records per folder; T-04b holds
  LAB_FREEZE 1-2, T-04d LAB_FREEZE 3), holding `9ae6893ecef74b2aff1d77acee1189430100a235`, the card's base commit.
  `a3-freeze.txt`: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C python3 -I host/freeze_check.py . T-12c` before
  the record: `lab_freeze=none`, rc=0; with it: `lab_freeze=9ae6893...`, `lab_freeze_changed_files=0`,
  `checker_v8=013d2b5...`, `checker_v8_changed_files=0`, rc=0; `git diff --name-only 9ae6893 -- <LAB_PATHS>`: 0
  files. No file under LAB_PATHS changed (locks/card stays T-12c). A3 = PASS if this commit's suite passes with the
  record in the tree (the suite's result is in the commit message).
- **Scope 1:** `docs/index.html` sha256 `4727ef34fd0950590a78...`, the NEXT's. Its two targets are
  `evidence/T-20/hero/hero.html` (tracked, sha256 `27235f60197e84e7...`, the card's) with `#row=both&cycle=700&view=results` and
  `#row=both&cycle=440`. The page's reader (`hero.html` lines 547-551) splits the fragment at `&`, takes `row=both`
  when it has more than one row (C6, C7), `cycle=` digits clamped to END (`END=D.rows[0].ticks`; both rows' `"ticks":700`),
  and `view=results`. A set fragment sets `S.fresh=false`, so the button reads "Play" (line 484). These are the facts
  T-23's FRAGMENT and ROOT checks would test (Q-144-1).

## Notes for the lead
- N-1. The video line sits under the caption, not between the image and its caption, so the image and its caption stay
  together; the card says "one line under the image".
- N-2. "press Play" is written "then press Play" after the second link: the card gives the words in quotes without
  their sentence.
- N-3. The freeze check is run with `env -i` (its header: the caller removes every GIT_* variable; this session has 8
  GIT_* names set by the harness).
- N-4. `suite.sh` and `index_check.py` are T-22's with T-23's paths (`build/t23`, `docs/tasks/T-23.md`).
