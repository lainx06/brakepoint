# T-04g plan: verify.sh, the t04e-r1 fixes (every run-list line checked; a clean generator clone; one-line output)

Card: `docs/tasks/T-04g.md` (R266, R267; approved by the owner, "Approve, after T-01c"). NEXT 20. Base: `dd03d22`
(HEAD when this plan was written). Builder: Opus 5.5 (`claude-opus-5-5`). The card names effort xhigh; the session's
effort setting can't be read from inside it (UNVERIFIED). Every command behind a fact below is in section 8, and its
output is committed next to this plan.

**Nothing is built yet.** This plan changes no tracked file; it adds only this folder. I stop after it and wait for the
lead.

## 0. What I read, and the facts this plan rests on
Read: CLAUDE.md, docs/CONTEXT.md, docs/WORKFLOW.md, the card, docs/tasks/T-04e.md (R263-R265),
`docs/evidence/T-04e/triage-t04e-r1.md` (R266, R267), `docs/evidence/reviews/raw/t04e-r1/codex-last-message.txt`,
`verify.sh`, `host/verify_report.py`, `host/verify_compare.py`, `tests/host/test_t04e_verify_reports.py`,
`tests/host/test_verify_sh.py`; also docs/tasks/T-01c.md R268 Q1 (NEXT 20), `host/src_stamp.py` (its git helpers),
`host/replay.py` (what it prints), `docs/evidence/T-04e/plan.md` and `redgreen.sh` (the form this card reuses), and
`host/run_report.py` and `host/a6_check.py` as of `2d1e7d0` (the generator), for how they use git.

- F1 (R1, as read). verify.sh reads the run list with `while read -r run rows vdir rdir subj tl gen extra; do ...
  done < "$RUNS"` (lines 105-172). bash's `read` returns non-zero on a last line with no newline, so the loop ends
  before it. Measured (`facts.txt` F6): a three-line file without a final newline, 2 lines read. Today's
  `docs/verify-runs.txt` ends with a newline: 16 lines, 8 run lines, no NUL byte.
- F2 (R1, a second way to lose a line, as read). The loop's commands share the run list as their standard input
  unless they redirect it. Every `$PY` call has `</dev/null`; the two git calls in the line checks (117, 119:
  `git --no-replace-objects cat-file -e` and `git merge-base --is-ancestor`) do not. Neither git subcommand reads its
  input, so no line is lost today, but any command in the loop that read its input would end the loop early, and the
  summary would count fewer runs with exit 0. Test G2 shows it with a planted git.
- F3 (NUL bytes, measured, `facts.txt` F6). `while read` drops a NUL byte without a message (`b\0x 2` is read as
  `bx 2`); `mapfile` cuts the line at it (`b`). Either way the line checked is not the line in the file.
- F4 (R3, as read). `make_clone` (`host/verify_report.py` 120-135) reuses `WORK_DIR/<generator>/repo` whenever its
  `.git` exists and its HEAD is the generator commit; nothing else about it is checked. One clone serves every run
  that names that commit.
- F5 (what the generator reads from git). `run_report.py` of `2d1e7d0` runs git inside the clone through its
  `a6_check.git()` (`-C` the clone's root, git from PATH): `rev-parse refs/tags/<tag>^{commit}`, `show <tag>:<path>`,
  `ls-files --error-unmatch` and `diff --name-only HEAD` (`run_report.py@2d1e7d0` 144, 150-151, 412, 415;
  `a6_check.py@2d1e7d0` 372-378). So the clone's `.git` (refs, index, config) feeds the report too, not only its
  working files.
- F6 is F1 and F3's measurement (above).
- F7 (measured, `facts.txt` F7). `python3 -I -B` imported a stale `__pycache__` file: the source said
  `X = "source two"` (same size and mtime as the compiled one), the import gave `source one`. `-B` stops writing
  bytecode, not reading it. A file git ignores (`host/__pycache__/*.pyc`) can therefore change what the generator
  runs, so the clone check must count ignored files as extra. Not tried with `run_report.py`'s own imports
  (UNVERIFIED there; the mechanism is the same).
- F8 (measured, `facts.txt` F8). `git clone --shared --no-checkout` into an empty folder made just before: exit 0;
  checkout at `2d1e7d0`: exit 0. Into a non-empty folder: exit 128 (`already exists and is not an empty directory`).
- F9 (measured, `facts.txt` F9, three tries; `measure_clone.py`, measurement code only). A fresh clone and checkout
  at `2d1e7d0`: 0.95-1.13 s. `ls-tree -r` of the commit: 0.01 s, 2,622 entries, modes 100644 and 100755 only (no
  link, no submodule). A content check of the clone's working files (each tracked file's git blob id against the
  tree; every other entry outside `.git` extra): 0.35-0.37 s for 2,622 files, 397,826,230 bytes, 0 differences on a
  fresh clone. Seeded with three changes, it named all of them: `changed docs/evidence/T-04c/subjects.json`,
  `extra host/planted.txt`, `extra host/__pycache__` and `extra host/__pycache__/x.cpython-312.pyc`. Removal: 0.06 s.
- F10 (R4, the print sites, as read). Values from files printed as they are:
  - `host/verify_compare.py`: 70 (the read error), 76 (`matrix.json`'s `run`), 78 (its row names), 81-83 (its verdict
    words), 86-88 and 91 (its `checker_sha256` paths), 96 (`report.json`'s `run.folder`, R4).
  - `host/verify_report.py`: 222 (the listed rows), 234-235 (the word made here). Everything else it prints already
    goes through `name()` or `sentence()` (T-04e).
  - `verify.sh`: 100 (the bad run-list line and its values), 135 (the checker's last line), 152-153 (the report
    check's last line when it could not run), 156 (the verdict check's line, never checked to be one line, and the run
    id at the start of the line), 161 (a6's problem lines, joined with spaces), 163 (replay's first DIFFERENT line).
  - Not evidence, unchanged: the `--runs` path and an unknown argument (the user's own input), `TAG_COMMIT`.
- F11 (measured, `verify-base.txt`). `./verify.sh --evidence-only` on the unmodified tree today: exit 0, 8 runs, each
  `a6 PASS`, `verdicts EQUAL`, `report verdicts EQUAL  report text EQUAL`, `replay SAME`; PASS 117, FAIL 10,
  INCONCLUSIVE 0 (does not apply 88); 14 s.
- F12 (A4, A7). `python3 -I -B host/freeze_check.py . T-04g` prints `checker_v7_changed_files=0`
  (`freeze-check-plan.txt`). The owner's baseline at `d416d11` guards 19 files (T-04e F6), `host/src_stamp.py` among
  them; this card changes none of them (section 3). `host/verify_report.py` keeps only importing from `src_stamp`.
- F13. Of the card's files, only `host/verify_report.py` changed since `8b44c09` (`218ea91`, T-01c: `path_git`, 4
  lines). The tests' red runs on `8b44c09` (A1) therefore run the same verify code as HEAD but for which git it calls.
- F14. `locks/card` reads `T-01c`. The card says `T-04g` "in this card's first commit"; NEXT 20 says the plan commit
  changes no tracked file but the plan and its evidence. Question Q1.
- F15. R268 Q1: `host/verify_report.py` keeps git from PATH through `src_stamp.path_git()`, and T19
  (`tests/host/test_t01c_build_chain.py` 340) holds `path_git` to that one caller. The design below adds one more
  `path_git` call in the same file (an `ls-tree` in this checkout), and no caller elsewhere.
- F16. The only existing test assertion on a text this plan quotes is `test_verify_sh.py` 133 (`its replay gave a
  DIFFERENT plant trace`), which reads the words before the quoted part (a search of `tests/` and T-04e's scripts).

## 1. The design
### 1.1 R1: every line of the run list is read and checked (verify.sh)
1. Before anything is made: a non-empty run list whose last byte is not a newline is refused, exit 2:
   `verify.sh: bad run list <file>: its last byte is not a newline, so its last line would not be read`. A run list
   holding a NUL byte is refused, exit 2: `verify.sh: bad run list <file>: it holds a NUL byte` (F3). `<file>` is the
   path as verify.sh holds it (`docs/verify-runs.txt`, or the `--runs` path). An empty (0-byte) file has no last byte
   and keeps today's result, exit 1 "names no run; nothing was checked" (Q4).
2. The whole list is read once, into an array (`mapfile -t`), before any run is checked. The loop walks the array with
   its standard input from /dev/null, so no command in it can take a line (F2). Each line is split with
   `read -r ... <<< "$line"`, the same fields as today.
3. Every run line (not blank, not starting with `#`, the same test as today) is either checked (the count goes up) or
   refused (exit 2), so the summary's run count is the number of run lines in the file. G12 compares it with a count
   the test makes from the file itself.
4. Each of a run line's seven fields must be made of `A-Z a-z 0-9 _ . , / = + -` (the set of `verify_report.py`'s
   `PLAIN_RE`), or the line is refused as a bad line, naming the rule. Today's list passes (`facts.txt`: 0 lines with
   another byte, 0 lines with other than 7 fields). Reasons: the run id starts each run's line (R4; Q2), and a CR in a
   field (a CRLF list) is printed raw today in the bad-line message (G10).
5. The bad-line message prints the line as it is in the file, JSON-escaped (1.3).

### 1.2 R3: a generator clone made for this run, checked before its use (host/verify_report.py)
1. **A new clone for each run.** `os.mkdir(WORK_DIR/<generator>)`, which refuses a path that is already there; then
   the result is DIFFERENT, naming the folder (`... was there before this check made it; verify.sh makes each
   generator clone itself`), and the generator is not run. Its device and inode number are recorded. The clone is
   made into that folder (`git clone --shared --no-checkout`, F8), checked out at the generator, its HEAD checked, as
   today.
2. **Right before `run_report.py` runs** (its one use):
   - (a) the folder is still the one made (same device and inode number);
   - (b) every path of `git ls-tree -r -z --full-tree <generator>`, read with this checkout's git (`path_git(REPO,
     ...)`, R268 Q1), is in the clone with the same type and git blob id;
   - (c) nothing else is in the clone outside its top `.git`: no untracked file and no file git ignores (F7).
   Any difference makes the report check DIFFERENT, each difference named (up to `MAX_NAMED`, the rest counted), and
   the generator is not run. (c) is stricter than the card: it holds inside the report folder too, which before the
   run holds only tracked files. Only then are the clone's two report files deleted and `run_report.py` run, as today.
3. **The records are compared with the commit, not with the clone.** `record_diffs` (R263 Q4) compares the checkout's
   run folder, verdict folder, subjects file, timeline folder and earlier record with the generator's tree (the blob
   ids of the same `ls-tree`), so the clone is used once, by `run_report.py`, and never read again unchecked. Its
   messages stay as they are (`input <path>: not 2d1e7d0's`, ...; T7's expectation is unchanged).
4. The folder is removed after the run (`try`/`finally`), only when this check made it; verify.sh's exit trap still
   removes its whole temporary folder. Peak disk: one clone, about 390 MB, as today. Cost: about 1.5 s per run (F9),
   so about 12 s for the eight runs; verify.sh about 26 s (an estimate from F9 and F11, UNVERIFIED until it runs).
5. **DIFFERENT, not "made again" (the card leaves the choice to the plan).** The clone lives in verify.sh's own
   temporary folder (`mktemp -d`, mode 0700), so a folder or file there that the check did not make means another
   process is writing into it during the run. Making the clone again would hide that and could repeat without end;
   DIFFERENT fails closed and names what was found. (Q3)
6. **Not covered, stated (R2's class: another process writing into verify.sh's temporary folder during the run):**
   the clone's `.git` after it is made (F5), a change between the check and `run_report.py`'s reads, and a folder
   deleted and made again that gets the same inode number.

### 1.3 R4: every value taken from evidence is printed escaped on one line
1. `name()` (plain text as it is; anything else a JSON string, ASCII only) moves from `verify_report.py` to
   `verify_compare.py`, and `verify_report.py` imports it, as it imports `word()`: one definition. `verify_compare.py`
   prints every F10 value through it; `verify_report.py` its two (F10).
2. `verify.sh` gets one quoting function, `q` (a JSON string, printed by `$PY -c` with fixed code), for every text it
   takes from a tool's output or from the run list: the bad line (100), the checker's last line (135), the report
   check's last line (152-153), a6's problem lines (161), replay's DIFFERENT line (163).
3. `verify.sh` checks the verdict check's line as T-04e made it check the report check's: one line, no control
   character, starting `rows <n>  PASS `; otherwise the run's line says
   `verdicts DIFFERENT [the verdict check printed <q>]` and the run differs. The report check's guard gets the same
   no-control-character condition. Both helpers already escape, so these guards are a second layer; G13 shows them.
4. The result: every printed line begins with verify.sh's own words or with a run id that 1.1 item 4 allows, and the
   output holds no control character but the line feed. G8-G10, G12 and G13 assert both.

### 1.4 R2's limit: the help text and the header
verify.sh's header comment and `--help` say: "It checks the files as they are when it reads them, so it is run on a
checkout no other process is writing, and nothing else writes into its temporary folder while it runs." The second
clause is mine (1.2 item 6; Q5). The header's sentence about the clone changes to "a clone for each run, made new,
checked and removed after it"; the size (about 390 MB, R263 Q7) stays. `--help` still starts
`usage: ./verify.sh --evidence-only [--runs FILE]` (`test_verify_sh.py` 170).

## 2. Tests (card scope item 5) and red/green
### 2.1 The new test file, `tests/host/test_t04g_verify.py`
The same harness as T-04e's: verify.sh run with a cleared environment (`PATH`, a test `HOME` and `TMPDIR`; the
`TMPDIR` empty afterwards), on scratch clones (`git clone --shared` of this repository under
`build/verify-test-t04g/`, this tree's verify files copied in), never on tracked evidence. Each hook is a program the
test writes and puts first on `PATH`: a `git` that runs `/usr/bin/git` and does one named thing before or after it.
verify.sh and its helpers find git on PATH (R268 Q1), so each case happens at a fixed point of the run, not by a race
(the card's "a hook in the test"). A hook that reads its input does it under `timeout 10`; that input is the run list
or /dev/null, never a terminal. Every failure message starts with its tag.

| ID | Scope | What the test does | On 8b44c09 (red) | After the fix (green) |
|---|---|---|---|---|
| G1 | R1, Codex | Scratch clone: `docs/verify-runs.txt`'s final newline removed; ai-patch-3's `report.md` and `report.json` changed as Codex did (`**Counted: valid.**`, status `counted`); `./verify.sh --evidence-only` | exit 0, `7 committed run(s)` | exit 2, names `docs/verify-runs.txt`, "its last byte is not a newline"; no run line |
| G2 | R1, every line read | A two-run list (T-05's lab run, matrix-reference); the hook git reads its input to the end first | exit 0, 1 run | exit 0, 2 runs, both run lines |
| G3 | R1, NUL | T-05's line with a NUL inside its rows field (`C6,\0C7`) | exit 0 (the NUL dropped: a line not as in the file was checked) | exit 2, "holds a NUL byte" |
| G4 | R3, Codex | Codex's set-up: the checkout's `subjects.json` gives ai-patch-3 `counted`; a prepared clone at 2d1e7d0 with the same change makes the report again, copied into the checkout. Hook: on its first call after verify.sh made `<TMPDIR>/gen`, the git moves the prepared clone to `<TMPDIR>/gen/<generator>/repo`. One-run list (ai-patch-3) | exit 0, report EQUAL | exit 1, report text DIFFERENT, "was there before this check made it" |
| G5 | R3, a tracked file | G4's set-up without the prepared clone. Hook: after the clone's checkout, the git writes the checkout's changed `subjects.json` into the clone | exit 0 | exit 1, names `docs/evidence/T-04c/subjects.json` in the clone as not 2d1e7d0's |
| G6 | R3, an untracked file | Unmodified evidence. Hook: after the checkout, the git adds `host/planted.txt` to the clone | exit 0 (red for the missing check) | exit 1, names `host/planted.txt` |
| G7 | R3, the folder made | Unmodified evidence. Hook: after the checkout, the git moves the clone's folder away and puts its contents in a new folder of the same name | exit 0 (red for the missing check) | exit 1, "not the folder this check made" |
| G8 | R4, Codex | logblock's `report.json` `run.folder` plus Codex's two lines (`FAKE: verdicts EQUAL  replay SAME`, the forged summary); one-run list | lines beginning with both inserted lines | exit 1; no line begins with either; no control character but LF |
| G9 | R4, the other values | T-05's committed `matrix.json`: its `run`, a row name, a verdict and a `checker_sha256` path each plus `\nFAKE-<n>`; `report.json` `replay.rows[0].row` plus `\rFAKE-5` (the replay route through verify.sh) | lines beginning `FAKE-`, a CR printed | exit 1; no line begins `FAKE-`; no control character but LF |
| G10 | R4, the run list | T-05's line with a CRLF ending | exit 2, the CR printed | exit 2, the line JSON-escaped; no CR |
| G11 | R2's limit | `--help` and verify.sh's header comment hold 1.4's sentence (spaces normalized) | absent | present |
| G12 | Control | The unmodified run list: exit 0; the summary's count equals the run lines the test counts in the file (8); each run's two lines as T4 says; no control character but LF; `TMPDIR` empty | passes (a control can't be red: the unmodified evidence passed at 8b44c09 too) | passes |
| G13 | R4, the guards | Helper copies patched in the scratch clone (the replacements asserted once each): `verify_compare.py` prints a second line `FAKE-0: ...`; `verify_report.py`'s line gets a CR | a line beginning `FAKE-0`, a CR printed | exit 1; both turned into one escaped DIFFERENT line each; no line begins `FAKE-0`; no CR |

G2, G3, G5-G7, G9, G10 and G13 go beyond Codex's three: each makes a check stricter (CLAUDE.md), each with its test,
and each shows one condition of 1.1-1.3 failing once (the T-01 M5 lesson). The lead may cut any (Q6). G9 reaches the
replay route of 1.3 item 2. A route of verify.sh's `q` that no mutation of mine reaches (a6's lines, the checker's
last line) is listed in the report as not shown; the same function prints it.

### 2.2 Existing tests
No existing test's expected result changes (F16). T-04e's docstrings in `host/verify_report.py` and verify.sh's header
change their words about the clone (1.4). If the suite shows any other change, the report names it with its reason.
Earlier cards' scripts that read verify.sh's output stay records of their closes (R201).

### 2.3 Red, then green (both on clean clones; CLAUDE.md, A1)
- `docs/evidence/T-04g/redgreen.sh`: T-04e's script with T-04g's paths. A fresh `git clone --no-local` under
  `build/T-04g/<label>/`, checked out at the commit; the new test file is copied in when the commit lacks it.
- Red on `8b44c09` (A1) and on this card's red commit (the code the fix changes; F13), then green on the fix commit.
  Records: `red.txt`, `green.txt`, each with the commit, the test file's SHA-256 and one line per test.
- A3: `docs/evidence/T-04g/a3.py` runs Codex's three mutations (the test file's own mutation functions, so A3's record
  comes from the same code) with `./verify.sh --evidence-only` on the default run list, in scratch clones at `8b44c09`
  and at the fix; R3 with G4's hook. It records each exit, the run count, the named difference, and for R4 the number
  of lines beginning with each inserted line: `FAKE: ...` 0, the summary line exactly 1 (verify.sh's own; with the
  default list it is the same text Codex inserted), against 1 and 2 on the base.

## 3. Files this card changes (after the OK)
`verify.sh`, `host/verify_compare.py`, `host/verify_report.py`, `tests/host/test_t04g_verify.py` (new), `locks/card`
(Q1), `docs/evidence/T-04g/` (plan, red, green, A3, verify.sh output, suite output, report). Not `docs/verify-runs.txt`,
not the README (T-04f), no CHECKER_PATHS file, nothing under `tests/baseline/`, no committed run, verdict record or
report, not `host/run_report.py`, not `host/src_stamp.py`.

## 4. Sequencing and commits (the card's step 2; before each commit the full suite, read, then a separate commit by path)
1. This plan: `plan.md`, `facts.sh`, `facts.txt`, `measure_clone.py`, `verify-base.txt`, `freeze-check-plan.txt`, the
   suite records. Commit, hand-off, stop.
2. After the OK: the tests (red), `redgreen.sh`, `locks/card` (Q1); red runs on `8b44c09` and on that tree; suite;
   commit.
3. The fixes; green on a clean clone of the fix commit; suite; commit.
4. A2 (`verify.txt`), A3, A4 (`freeze-check.txt`); suite; commit.
5. `report.md`; suite; commit; hand-off. A7 is the owner's run.

## 5. Acceptance mapping
| Card | How it is shown |
|---|---|
| A1 | `red.txt`: G1-G11 and G13 fail on 8b44c09, each for its named reason; G12 passes (the control) |
| A2 | `verify.txt`: `./verify.sh --evidence-only`, exit 0, 8 runs, each `a6 PASS`, `verdicts EQUAL`, `report verdicts EQUAL  report text EQUAL`, `replay SAME` |
| A3 | `a3.txt` (2.3): R1 exit 2, R3 exit 1, R4 exit 1 with no line beginning with the inserted text (the summary line counted as 2.3 says) |
| A4 | `freeze-check.txt`: `checker_v7_changed_files=0` |
| A5 | the suite records of each commit |
| A6 | `git show --name-only` of each builder commit, in the report |
| A7 | the owner's baseline gate at `d416d11` (WORKFLOW "Baseline gate") |
| A8 | `docs/evidence/T-04g/report.md` per the WORKFLOW template |

## 6. Questions for the lead (each with my recommendation; I go ahead only after the OK)
- **Q1 `locks/card`.** NEXT 20 keeps the plan commit to the plan and its evidence. Recommendation: set `T-04g` in step
  2's red commit, as R263 Q6 and R268 Q6 did.
- **Q2 The run id at the start of each run's line.** The card says no printed line may begin with text taken from
  evidence. Each run's line begins with its run id (T-04c R152's format; T4, G12 and T-04f's docs read it). (a) Keep
  it, with 1.1 item 4: the id is then a name of an existing run folder made of plain characters, never free text.
  (b) Prefix each run line with `run `, which changes the format those tests and the earlier cards' scripts read.
  Recommendation: (a).
- **Q3 R3: DIFFERENT or made again.** Recommendation: DIFFERENT, for 1.2 item 5's reason.
- **Q4 An empty (0-byte) run list.** Recommendation: keep today's exit 1 and message; it has no last byte to refuse,
  and nothing reads lines from it.
- **Q5 R2's sentence.** Recommendation: the card's words plus "and nothing else writes into its temporary folder while
  it runs" (1.2 item 6 is that limit).
- **Q6 The added tests** (G2, G3, G5-G7, G9, G10, G13; 2.1). Recommendation: keep all; each is a stricter check with
  its test.

## 7. Assumptions, risks, UNVERIFIED
- Times are this WSL host's (F9, F11). verify.sh's time after the fix (about 26 s) is an estimate: UNVERIFIED.
- The hooks rely on verify.sh and its helpers finding git on PATH (R268 Q1). If a later card pins that git, these
  tests need another hook point.
- F7 was measured in a scratch folder, not with `run_report.py`'s own imports (UNVERIFIED there).
- 1.2 item 6's limits stay open (R2's class); 1.4 states them.
- Whether G9 reaches every F10 site of `verify_compare.py` in one run (a site after an earlier refusal may not print)
  is UNVERIFIED until the red run; a site it misses gets its own mutation or is listed.
- P01c-W1 (`test_checker_baseline_gate`'s clone fault in the sandbox) may show up in a suite; it is recorded, never
  re-run away (NEXT 20).

## 8. The commands behind sections 0 and 1 (repository root; every `GIT_*` unset where Python or git runs)
- F1, F3, F7-F9 and the run-list counts: `bash docs/evidence/T-04g/facts.sh > build/T-04g/facts.txt 2>&1`, copied to
  `facts.txt` (it runs `measure_clone.py` three times). Earlier exploratory runs of the same measurements (from
  `build/` and the scratchpad, and the script's first run before its two run-list character lines were added) are not
  kept; `facts.txt` is the record.
- F11: `timeout 900 env -i PATH=/usr/bin:/bin HOME=<repo>/build/T-04g TMPDIR=<repo>/build/T-04g bash ./verify.sh
  --evidence-only > build/T-04g/verify-base.txt 2>&1 </dev/null`, its exit and seconds appended; copied to
  `verify-base.txt`.
- F12: `python3 -I -B host/freeze_check.py . T-04g`, saved as `freeze-check-plan.txt`; the guarded list from
  `git show d416d11:host/baseline_gate.py` (`REQUIRED`, 76-78) and T-04e's F6.
- F5: `git show 2d1e7d0:host/run_report.py | grep -n "git\|..."` and `git show 2d1e7d0:host/a6_check.py`.
- F13: `git log --oneline 8b44c09..HEAD -- <the card's files>`, `git diff --stat 8b44c09 HEAD -- <the same>`.
- F16: `grep -rn "<each quoted text>" tests/ docs/evidence/T-04e/*.py docs/evidence/T-04e/*.sh`.
- The suite before this commit: `suite-plan-host.txt`, `suite-plan-hero.txt`, summarized in `suite-plan.txt`.
