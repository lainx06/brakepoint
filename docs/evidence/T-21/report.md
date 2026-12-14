## T-21 report

Card T-21, verify.sh in a terminal (`docs/tasks/T-21.md`, R426), on branch `plant-2d` (master `2ac2596`, not merged),
one NEXT (142) on 2026-12-13, New York time, from the card's commit `ff7c5e8`. The plan and the step records are
`docs/evidence/T-21/plan-142.md`, with 5 notes for the lead. What it leaves:
- `verify.sh`: its run-list array `LINES` renamed `RUN_LINES` (lines 131 and 158, with a comment; `PLINES` stays).
  In a terminal bash's `checkwinsize` set `LINES` to the screen's height after each external command, so the run
  read "57" as its first run-list line and exited 2. Nothing else in the script changed (`git diff ff7c5e8 --
  verify.sh`: those two lines).
- `docs/evidence/T-21/tools/test_t21_verify_tty.py` (run by `make host-test`): the whole `./verify.sh
  --evidence-only` on a 57-row, 200-column pseudo-terminal must exit 0; and the harness check that bash on that
  terminal does set `LINES=57`. `tools/test_t21_scan.py`: the scan's forms.
- `docs/evidence/T-21/bash_names_scan.py`: item 3's scan of every tracked shell script.
- `docs/lessons.md`: "Lessons from T-21 (R426)", one item.
- Nothing under LAB_PATHS or CHECKER_PATHS changed (A4).

| Step | Exit code | Result |
|---|---|---|
| Items 1-4, A1-A3 records: `54a9ffe` | 0 | suite s1: host-test PASS 2662, hero-test PASS 56 |
| The close: this report, `a4/`: this commit | 0 | see Tests |

Acceptance (each verdict's scope: these files at the commit named, on this computer; the commands run from the
repository's root):
- **A1 PASS.** At the card's base `ff7c5e8` (tree clean, `verify.sh` sha256 `8477a74006a33889...`): `script -qec
  "stty rows 57 cols 200; ./verify.sh --evidence-only" /dev/null` -> `verify.sh: bad line in docs/verify-runs.txt
  (needs 7 fields: run folder, rows, verdict folder, report folder, subjects file, timeline folder or -, generator
  commit): "57"`, `exit=2` (`a1/red-pty.txt`). The suite's test at the base: `test_the_terminal_sets_lines ... ok`,
  `test_verify_evidence_only_in_a_terminal ... FAIL` with that line, `FAILED (failures=1)`, exit 1
  (`red-green/red.txt`).
- **A2 PASS.** After item 1 (`verify.sh` sha256 `ab94fb231a8d306a...`):
  - the card's command -> `exit=0` (`a2/green-pty.txt`);
  - `./verify.sh --evidence-only < /dev/null` with its output in a file, no terminal -> `exit=0`
    (`a2/green-no-terminal.txt`);
  - `script -qec "stty rows 57 cols 200; ./brakepoint verify --evidence-only" /dev/null` -> `exit=0`
    (`a2/green-brakepoint-pty.txt`);
  - `diff <(tail -n +3 green-no-terminal.txt) <(tail -n +3 green-pty.txt)` and the same with
    `green-brakepoint-pty.txt`: exit 0, no line (each file's first two lines are its command and the commit). The
    same summary in all three: `verify.sh, evidence-only: 8 committed run(s) were checked again on this computer,
    without QNX.`, `report verdicts EQUAL` on 8 lines, the replay `SAME`, `2 planted row(s) were checked`, each
    `EXPECTED` (2 lines), `PASS 87, FAIL 10, INCONCLUSIVE 30 (does not apply 217)`, `checker: checker-v8
    (013d2b5ac24f06fd2b87d14c13d227d9190701ea)`.
  - The suite's test after item 1: both tests `ok`, `Ran 2 tests in 31.796s`, `OK`, exit 0 (`red-green/green.txt`);
    in suite s1: `test_t21_verify_tty.py (33.0 s)` ok.
- **A3 PASS.** `python3 -I -B docs/evidence/T-21/bash_names_scan.py` -> `SCRIPTS 364` (tracked `*.sh`, and tracked
  files with a sh or bash `#!` line), `HITS=4`, exit 0 (`a3/scan.txt`). The 4 hits are all `BASH_ENV` in
  `docs/evidence/T-01d/make_probe.sh` (lines 67, 73: text inside quotes; lines 132, 137: given to a child command as
  its environment): a variable bash reads (a non-interactive shell's startup file), not one it sets. No other
  assignment to a name bash sets itself, so nothing else to fix. At the base, `verify.sh` line 131 was one; the scan's
  tests (`tools/test_t21_scan.py`, 3 ok) find that line and not the renamed one. Scope: the forms in the scan's header,
  line by line (plan note 4: `eval`, a nameref or a name made at run time is not found).
- **A4 PASS.**
  - `make host-test`: PASS (Tests).
  - `git fsck --full` at `54a9ffe` -> `exit=0`, its only lines 601 `dangling` objects (`a4/fsck.txt`).
  - LAB_PATHS and CHECKER_PATHS, read from `host/freeze_check.py` (18 paths, listed in the record): `git diff
    --name-only ff7c5e8 HEAD` and `git status --porcelain` over them at `54a9ffe` -> `changed since ff7c5e8: none`,
    `uncommitted (staged or not): none`, `PATHS_UNCHANGED=YES` (`a4/paths.txt`). This commit adds only
    `docs/evidence/T-21/` files.

Tests: `make host-test` (serial, the close's mode, R413) on the staged close files
(`timeout 3700 bash --norc docs/evidence/T-21/suite.sh c1 close`; its records `build/t21/suite-c1-*.txt`, copied to
`close/`):
- `host-test: PASS (2225 tests, 0 skipped)` for `tests/host`, and PASS for each of the 14 tools folders (T-21's: 5
  tests): 2662 tests in the 15 folders, 0 skipped, 0 result lines ending FAIL or ERROR,
  `host-test exit=0` (`host_seconds=1321`).
- `hero-test: PASS (56 tests, 0 skipped)`, `hero-test exit=0`.
- Kernel log: 0 fault lines (R305). The hash list: 4 files OK (`check rc=0`). `compgen -e`: no QNX_ name (R311).
This list was written after that run (`close/report-after-suite.diff.txt`). The suite on the finished index is
suite-par's (its records in `build/t21/suite-c2-*.txt`, not committed: adding them would change the index after its
suite); its result line is in the commit message.

Tool versions and exact command lines:
- This computer: Ubuntu 24.04.5 LTS under WSL2, Python 3.12.3, GNU Make 4.3, GNU bash 5.2.21(1)-release (bash's
  `checkwinsize` on by default), git 2.43.0, `script` from util-linux 2.39.3. No QNX tool and no QEMU ran in this
  card: `verify.sh --evidence-only` checks the committed records only.
- The commands are each record's first line (`$ ...`) and each script's header.

Hashes (SHA-256, first 16 digits; the full values by `sha256sum` on these paths):
- The NEXT's copy `next-142.txt` `df46f451618665e8...` (equal to next.sh's print); the card `docs/tasks/T-21.md`
  `15e4bea35b65ab72...`.
- `verify.sh` at the base `8477a74006a33889...`, after item 1 `ab94fb231a8d306a...`; its inputs, unchanged:
  `docs/verify-runs.txt` `c4a29c69fc12c044...`, `docs/verify-planted.txt` `cb894ad7eb9817dc...`; `brakepoint`
  `e79b8dcd33085d80...`.
- Scripts: `bash_names_scan.py` `9b1f44ebc4a099f9...`, `tools/test_t21_verify_tty.py` `b154e945cbab6721...`,
  `tools/test_t21_scan.py` `eee51927ff4950a4...`; `docs/lessons.md` after item 4 `cc3a4228bca45ccf...`.

Commit: this report's commit (not pushed). The step: `54a9ffe`.

Model / effort used, and any escalation: Opus 5.5 / xhigh, as the NEXT names; no escalation. The NEXT was done in the
session of NEXTs 140-141 ("same session if it has room"). Two compactions in the session, one of them in this NEXT
(`python3 -I -B docs/evidence/T-16/compactions.py <this session>` -> `compactions=2 (auto 2, manual 0, other 0)`, at
2026-12-14T02:00:15Z in NEXT 140 and 04:11:55Z, 23:11 ET, in this NEXT's close, after `54a9ffe`).

Assumptions every verdict depends on:
- The terminal is a pseudo-terminal (util-linux `script`, or Python's `pty` in the test) of 57 rows and 200 columns;
  the owner's terminal app was not used here. The failure needs only that bash has a terminal on stderr with a size.
- `verify.sh --evidence-only` checks the committed records against checker-v8 (`013d2b5`); no verdict is made or
  changed here, and the 8 runs and 2 planted rows are the run lists as committed.

UNVERIFIED (not run or not checked):
- The command typed in the owner's own terminal (the Ubuntu terminal app) after item 1.
- The owner's `make a5-check` on this commit (not run here; the A5 searches for paths, home, login and e-mail were
  run by hand on each commit's staged files, none found).

Deviations from the card and open questions (plan-142.md's notes):
- Note 1: the card has no "no wait" line; the plan was not posted for an OK before the work (NEXT 142 runs the card to
  the report).
- Note 2: the suite's test uses Python's `pty` module, not `script` (the card's "or the like"); it runs the whole
  verify (about 32 s).
- Note 3: item 4's "one line" is one item under a new heading, wrapped over four lines.
- Note 5: the owner lifted the NEXT's 23:40 stop in the chat; a stop record staged before that was not committed.

Mistakes this round:
- `red-green/red.txt` first held the repository's absolute path in its traceback (the A5 search found it before
  staging); the path was cut to one from the repository's root, and the file says so.
- Note 5 was first written under the close record, not with the notes; moved before staging.
- After the compaction at 23:11 ET the work went on from the summary for about three minutes (stopping suite s2,
  A4's records, the close record, this report's draft); the NEXT's copy, the card and the resume note's NOW were read
  again at 23:14, when the count showed it. Nothing in them differed from what was being done. The step's plan line
  and the resume note had said "one compaction"; corrected.

Lessons for CLAUDE.md (owner applies):
- A judge-facing command is run once on a pseudo-terminal too (`script -qec "stty rows 57 cols 200; CMD" /dev/null`),
  not only from a suite or a pipe.

The owner's first step: `! tools/loop/handoff.sh docs/evidence/T-21/report.md`.
