## T-23 report

Card T-23, the submission card (`docs/tasks/T-23.md`, R430; stop-144 ruling R431), on branch `plant-2d` (master
`2ac2596`, not merged), two NEXTs (144, 145) on 2026-12-14, New York time, from the card's commit `9ae6893`. NEXT 144
stopped (`stop-144.md`, `1c1252f`); R431 withdrew scope 2 (the README stays as T-22 closed it; no test of T-20 or
T-22 changes) and accepted scope 3. What the card leaves:
- `docs/index.html`: the lead's file, as the owner committed it in `9ae6893` (scope 1), unchanged.
- `docs/evidence/T-12c/lab-freeze.txt`: LAB_FREEZE-4, holding `9ae6893ecef74b2aff1d77acee1189430100a235` (scope 3,
  `1c1252f`).
- The checks `docs/evidence/T-23/claims_check.py` (A1) and `words_check.py` (A2), each running T-22's check unchanged
  first (which runs T-20's first); their tests in `docs/evidence/T-23/tools/` (run by `make host-test`).
- `README.md` is not changed (R431 item 1). Nothing under LAB_PATHS or CHECKER_PATHS changed.

| Step | Exit code | Result |
|---|---|---|
| Stop 144 and scope 3: `1c1252f` | 0 | suite stop1 (suite-par): host-test PASS 2688, hero-test PASS 56 |
| The close: the checks, their tests, `red-green/`, `a3/`, `close/`, this report: this commit | 0 | see Tests |

Acceptance (each verdict's scope: these files at `1c1252f` and this commit, on this computer; the commands run from
the repository's root):
- **A1 PASS.** `python3 -I -B docs/evidence/T-23/claims_check.py` -> `CHECKS 266, FAILED 0`, `A1=PASS`, exit 0
  (`close/claims-check.txt`). T-22's 249 checks, unchanged (T-20's 181 among them), then T-23's 17 over
  `docs/index.html` alone (R431 item 4):
  - ROOT: tracked, 509 bytes, sha256 `4727ef34fd0950590a789abd4bd9737d157f27567dbc04b6645c4a367fd4b066`, the lead's.
  - TARGET: one meta refresh and two links, two different targets (the refresh repeats the first link); each a
    relative link whose path under `docs/` is a tracked, non-empty file: `docs/evidence/T-20/hero/hero.html`.
  - READER: the replay page holds its fragment reader as committed (hero.html lines 547-551 and END's statement,
    6 of 6), and its data gives rows C6, C7 and END 700.
  - FRAGMENT: `#row=both&cycle=700&view=results` and `#row=both&cycle=440`: each pair one the reader takes (row=both
    with two rows; cycle digits, no greater than END; view=results).
  - TEXT: "open the results view" has view=results; "watch both runs from cycle 440" has cycle=440 and row=both.
  Red first (`red-green/claims-planted.txt`): a clone of `cfcaedd` with T-23's files and one planted change
  (the second link's `cycle=440` written `tick=440`) -> `CHECKS 266, FAILED 3` (ROOT: the bytes differ; FRAGMENT:
  `'tick=440' is NOT read: key 'tick' is not one the reader reads`; TEXT: `cycle 440 DISAGREES`), `A1=FAIL`, exit 1;
  green on the tree (`red-green/claims-green.txt`). Its 15 tests (`tools/test_t23_claims.py`): a green copy, the tree
  itself, the printed verdict, the root page missing, 11 planted reds.
- **A2 PASS.** `python3 -I -B docs/evidence/T-23/words_check.py --changed 9ae6893` -> `HITS=0`, `A2=PASS`, exit 0
  (`close/words-check.txt`): T-22's check unchanged (T-20's inside it), then barred words over `docs/index.html` and
  the 12 text files this card wrote (the NEXTs' copies, the stop, the freeze record's record, the scripts and tests,
  the proposed README diff, this report), and the timing rule on `docs/index.html` (no unit with a timing number).
  `--changed` lists every file changed since `9ae6893`, each with its kind. Its 9 tests (`tools/test_t23_words.py`).
- **A3 PASS** (R431 item 3, as recorded at `1c1252f`). `a3-freeze.txt`: `env -i PATH=/usr/bin:/bin HOME=<home>
  LC_ALL=C python3 -I host/freeze_check.py . T-12c` -> `lab_freeze=9ae6893ecef74b2aff1d77acee1189430100a235`,
  `lab_freeze_changed_files=0`, `checker_v8=013d2b5ac24f06fd2b87d14c13d227d9190701ea`, `checker_v8_changed_files=0`,
  rc=0; before the record, `lab_freeze=none`, rc=0. At the close the same command prints the same lines
  (`a3/freeze-close.txt`).
- **A4.** `make host-test`, serial: see Tests.
  - `git fsck --full` at `cfcaedd` -> `exit=0`, its only lines 618 `dangling` objects (`a3/fsck.txt`).
  - LAB_PATHS and CHECKER_PATHS, read from `host/freeze_check.py` (18 paths, listed in the record): `git diff
    --name-only 9ae6893 HEAD`, the staged diff and `git status --porcelain` over them: 0, 0 and 0 files,
    `PATHS_UNCHANGED=YES` (`a3/paths.txt`, made with the close files staged).
- **A5** the owner's `make a5-check` on the close commit: UNVERIFIED until the owner's run.

## Tests
- Suite c1 (close): `timeout 3700 bash --norc docs/evidence/T-23/suite.sh c1 close`, on the 12 staged close files
  (`index_matches_tree=YES`, CLOCK=PASS 20 s). `make host-test` (serial): PASS, 2712 tests in 17 folders (tests/host
  2225, then each `docs/evidence/*/tools`, T-23's 24 among them), 0 skipped, `host-test exit=0`,
  `host_seconds=1331`; `make hero-test`: PASS 56, 0 skipped; the hash list's 12 files OK, `check rc=0`; R311's count
  0; kernel log 484 lines, 0 fault lines. Records: `close/suite-c1-host.txt`, `close/suite-c1-hero.txt`,
  `close/suite-c1-times.txt`.
- This section was written after that run (`close/report-after-suite.diff.txt`); the words check was then run on the
  finished report (`close/words-check.txt`), and suite c2 (suite-par) on the finished index before the commit.

## Notes
- N-1. The checks count a cycle above END as a FAIL; the page itself would clamp it to END (stricter than the page).
- N-2. The red clone is `build/t23/red-clone` (not tracked, about 756 MB of checkout); it stays for the lead.
- N-3. The video address of NEXT 144 is not used anywhere (R431 item 2).
- No compaction in this session (NEXT 144 and 145 in one session).
