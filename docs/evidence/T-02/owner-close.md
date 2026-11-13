# T-02 card close (owner)

The commands the owner runs to close T-02 (R44 point 4). Run them outside the sandbox, from the repository root, at
HEAD (the builder's last R44 commit, which adds `acceptance-checks.txt` with the close run), with no new run folder
added first. Each is listed with its expected last line.

Before you start:
- A new run changes the counts in `acceptance-checks.sh`: 40 run folders, one run at the close commit, four
  acceptance runs. An extra run makes those count checks FAIL, as in T-01b's R30, so run no `make sim` (or other run)
  before these commands.
- The checks remove every GIT_* variable before they run git, and print the names they removed (R43). A shell with
  none set prints `none`.

| # | Command | Expected last line | Time |
|---|---|---|---|
| 1 | `git status` | `nothing to commit, working tree clean` | instant |
| 2 | `make host-test` | `host-test: PASS (379 tests, 0 skipped)` | about 1 min |
| 3 | `docs/evidence/T-02/acceptance-checks.sh` | `acceptance checks: PASS` | about 5 min |

What each one covers:
1. **git status:** the tree is clean outside the sandbox. Inside it, the sandbox's placeholder files make this list
   untracked entries.
2. **make host-test:** every host test, including R42's guard, the wall-gap sweep, the replace-ref tests and the
   stricter FEATURE lines.
3. **acceptance-checks.sh:**
   - a6 (rules 1-10) on the 36 sim runs it checks, and check-run on all 40 run folders;
   - A1-A3 on the acceptance and mutant runs;
   - the S5 timing table and the S5 plant check;
   - the carried items;
   - features_table on the feature runs;
   - the T-01b regression and the L2 comparisons;
   - the close run's checks (R44).
   The builder's run (on the clean tree just before that commit) is `acceptance-checks.txt`, with the same
   last line.

Not in the table, for the lead's ruling: `make a5-check` (T-01's repository check, A5). The builder's run inside the
sandbox ended in `A5 FAIL`, on two items (`a5-sandbox.txt`):
- the git status item, from the sandbox placeholders. Outside the sandbox this item is expected to PASS (command 1).
- the absolute-path item. It flags line 33 of `docs/evidence/T-02/breaker/BREAKER-T02-R2-wrong-checkout.md` (owner
  commit `94456c4`), where Codex quoted a Windows user-profile path. That file is the owner's evidence and the builder
  did not edit it. Until the lead rules, `make a5-check` is expected to end in `A5 FAIL`, on that line only.
