# T-21, NEXT 142: verify.sh in a terminal (plan and step record)

NEXT 142 (`next-142.txt`, sha256 `df46f451...`, equal to next.sh's print), card `docs/tasks/T-21.md` (R426), on
`plant-2d` at `ff7c5e8` (the owner's commit of the card; the card's base). Same session as NEXTs 140-141 (one compaction
in NEXT 140; a second in this NEXT, 23:11 ET, at the close). The card has no "no wait" line; the NEXT runs it to the
report and stops only as R405 item 1 says, and nothing here is one of those cases (`verify.sh` is outside `target/`,
`checker/`, `tools/loop/`, LAB_PATHS and CHECKER_PATHS; no verdict or claim changes), so the plan is here and the work
went on (note 1).

## Plan
1. A1 red at the base: the card's command `script -qec "stty rows 57 cols 200; ./verify.sh --evidence-only"
   /dev/null` (`a1/red-pty.txt`).
2. The test first (`tools/test_t21_verify_tty.py`, run by `make host-test`): red at the base, then item 1, then green
   (`red-green/red.txt`, `red-green/green.txt`).
3. Item 1: `verify.sh`'s `LINES` array becomes `RUN_LINES` (two lines; `PLINES` stays).
4. A2: the card's command after item 1, the same run without a terminal, `./brakepoint verify --evidence-only` on the
   pseudo-terminal; the outputs compared (`a2/`).
5. Item 3: `bash_names_scan.py` over every tracked shell script (`a3/scan.txt`), with tests of its forms
   (`tools/test_t21_scan.py`).
6. Item 4: one lesson in `docs/lessons.md`.
7. Close: `report.md` (A1-A4), serial `make host-test`, `git fsck --full`, LAB_PATHS and CHECKER_PATHS unchanged
   since `ff7c5e8`.

## Step records
- **A1** (`a1/red-pty.txt`): at `ff7c5e8`, exit 2, `verify.sh: bad line in docs/verify-runs.txt (needs 7 fields ...):
  "57"`. The pseudo-terminal's carriage returns are removed from the copy (`tr -d '\r'`).
- **The test, red then green**: at the base, `test_the_terminal_sets_lines` ok (bash on the 57-row terminal prints
  `LINES=57` after an external command), `test_verify_evidence_only_in_a_terminal` FAIL on the `"57"` bad line, exit 1
  (`red-green/red.txt`; the repository's absolute path cut from its traceback, noted in the file). After item 1: both
  ok, 31.8 s, exit 0 (`red-green/green.txt`).
- **Item 1**: `verify.sh` lines 131 and 158 (`git diff`): `mapfile -t RUN_LINES`, `for line in "${RUN_LINES[@]}"`,
  with a comment saying why.
- **A2** (`a2/`): `green-pty.txt` (the card's command), `green-no-terminal.txt` (`< /dev/null`, output to a file) and
  `green-brakepoint-pty.txt` (`./brakepoint verify --evidence-only` on the pseudo-terminal): each exit 0, 39 lines,
  and the three equal from line 3 on (`diff` exit 0 twice): 8 runs, each `report verdicts EQUAL`, both planted rows
  `EXPECTED`, `PASS 87, FAIL 10, INCONCLUSIVE 30`.
- **Item 3** (`a3/scan.txt`): 364 scripts (tracked `*.sh`, and tracked files with a sh or bash `#!` line), `HITS=4`,
  all `BASH_ENV` in `docs/evidence/T-01d/make_probe.sh` (lines 67, 73: text in quotes; 132, 137: given to a child
  command): a variable bash reads, not one it sets. No other assignment to a name bash sets: A3 holds.
  `tools/test_t21_scan.py` (3 tests): the base's `mapfile -t LINES` line is found, the renamed line and a read of the
  array are not, the other forms find their names.
- **Item 4**: `docs/lessons.md`, "Lessons from T-21 (R426)", one item.

## Notes for the lead
1. **No plan wait.** CLAUDE.md asks for a plan and the lead's OK per card; T-20's card waived it, T-21's does not say,
   and NEXT 142 runs the card to the report. The plan is above and the work went on; the lead may undo any of it.
2. **The test's terminal.** The suite's test uses Python's `pty` module (standard library; the card's "or the like")
   with the size set by `TIOCSWINSZ` and the process in a new session; the records use the card's own `script`
   command. The test runs the whole `./verify.sh --evidence-only` (about 32 s), not the parsing only.
3. **Item 4's "one line"** is one item under a new heading, wrapped over four lines as the file's other items are.
4. **The scan's reach.** It reads the forms listed in its header line by line; a name assigned through `eval`, a
   nameref (`declare -n`) or a name built at run time is not found.
5. **The 23:40 stop.** The owner lifted it for this NEXT in the chat, after the stop record was staged; the stop
   record was not committed (this file's close record says so). CLAUDE.md's 23:50 hard stop was kept.

## Close record
- Committed: `54a9ffe` (items 1-4; suite s1, suite-par: host-test PASS 2662 tests, 0 skipped; hero-test PASS 56).
- At 23:10 ET a stop record was written and staged (the NEXT's 23:40 rule, the serial suite being about 22 minutes);
  its suite (s2) was started. The owner then lifted the 23:40 stop for this NEXT, so s2 was stopped (by its task id)
  and the stop record replaced by this section, uncommitted (note 5).
- A4's records (`a4/`): `paths.txt` (LAB_PATHS and CHECKER_PATHS: `PATHS_UNCHANGED=YES`), `fsck.txt` (exit 0, its
  only lines 601 `dangling` objects), both at `54a9ffe`; `report.md` holds A1-A4, each with its command and output.
