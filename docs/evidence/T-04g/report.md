## T-04g report

Card: `docs/tasks/T-04g.md` (R266, R267; plan ruling R272). NEXT 20 (plan) and NEXT 21 (build), one session, same
terminal. Commits: plan `535ce43`, red `abbaeb2`, fixes `7d44737`, evidence `b9aa828`, this report (the commit after).
Not pushed. Every result below is from the file named beside it in `docs/evidence/T-04g/`, made by the command it
names. Nothing here was run on QNX or in QEMU; the card builds no target code.

| Step | Exit code | Result |
|---|---|---|
| Plan facts (`facts.sh` -> `facts.txt`; `verify-base.txt`) | 0, 0 | bash `read` drops a NUL, `mapfile` cuts at it; `python3 -I -B` imports a stale pyc; a clone per run about 1 s + a 0.35 s check; verify.sh before the card: exit 0, 8 runs, 14 s |
| Red, clean clone of 8b44c09 (`red-8b44c09.txt`) | 1 (expected) | 12 of 13 fail, each for its named reason; G12 (the control) passes |
| Red, clean clone of 5169b6a (`red-head.txt`) | 1 (expected) | the same 12 and the control |
| Suite, red commit (`suite-red.txt`) | host 2 (expected), tools 0, hero 0 | host 1424 run, 12 failed = the red set; tools 56/35/31/62/42/7 run directly; hero 56 |
| Suite, fix commit (`suite-fix.txt`) | 0, 0 | host 1424 + tools 56/35/31/62/42/7, hero 56, 0 failed |
| Green, clean clone of 7d44737 (`green.txt`) | 0 | 13 + 16 (T-04e) + 8 (`test_verify_sh`) OK, TMPDIR empty |
| A2 `./verify.sh --evidence-only` (`verify.txt`) | 0 | 8 runs, each `a6 PASS`, `verdicts EQUAL`, `report verdicts EQUAL  report text EQUAL`, `replay SAME`; 24 s |
| A3 `a3.py 8b44c09 7d44737` (`a3.txt`) | 0 | 22 of 22 CHECK lines PASS |
| A4 `freeze_check.py . T-04g` (`freeze-check.txt`) | 0 | `checker_v7_changed_files=0` |
| A6 `a6_listing.sh` (`a6-listing.txt`; controls `a6-control.txt`) | 0 (controls 1, 1) | 535ce43, abbaeb2, 7d44737 PASS; the controls 2d1e7d0 and 9486ffa FAIL, as they must |
| A7 trial by the builder (`a7-trial.txt`) | 0 | `baseline gate: PASS` at 7d44737; the owner's run is A7 |
| Suite, evidence commit (`suite-ev.txt`) | 0, 0 | host 1424 + tools 56/35/31/62/42/7, hero 56, 0 failed |
| Suite, report commit (`suite-report.txt`) | see the file | run on the tree holding this report, written after it ran |

Acceptance:
- **A1 PASS:** `bash docs/evidence/T-04g/redgreen.sh red-8b44c09 8b44c09 tests/host/test_t04g_verify.py` ->
  `FAILED (failures=12)`; every failure message starts with its tag and names its reason (`red-8b44c09-run.txt`), for
  example `G1 (R1, Codex: ...): verify.sh exit 0, not 2` (the base checked 7 runs: `verify.sh, evidence-only: 7
  committed run(s) were checked again`), `G4 (R3, Codex: ...): verify.sh exit 0, not 1`, `G8 (R4, Codex: ...): lines
  beginning with text taken from evidence: [('FAKE: verdicts EQUAL  replay SAME', 1), ('verify.sh, evidence-only: 8
  committed run(s) ...', 1)]`, `G11 (...): --help lacks the sentence`. G12, the control, passes there (R272: a control
  can't be red). G6 and G7 are red for the missing check (unmodified evidence passes on the base). The same on 5169b6a.
- **A2 PASS:** `env -i PATH=/usr/bin:/bin HOME=<repo>/build/T-04g/a2 TMPDIR=<repo>/build/T-04g/a2 bash ./verify.sh
  --evidence-only` at 7d44737 -> exit 0; 8 run lines `<run>  a6 PASS  ...  verdicts EQUAL  replay SAME`, each followed
  by `  report verdicts EQUAL  report text EQUAL  (made again by run_report.py of 2d1e7d0)`; `PASS 117, FAIL 10,
  INCONCLUSIVE 0 (does not apply 88)`, as before the card (`verify-base.txt`); run list sha256 `c4a29c69...` unchanged;
  24 s (14 s before; the plan's estimate was about 26 s).
- **A3 PASS:** `python3 -I -B docs/evidence/T-04g/a3.py 8b44c09 7d44737` -> `A3: 22 of 22 CHECK lines PASS`, each
  mutation run as `./verify.sh --evidence-only` on the default run list in a clean clone:
  - R1 (no final newline, the last run's report altered): base exit 0, 7 runs; fix exit 2, `verify.sh: bad run list
    docs/verify-runs.txt: its last byte is not a newline, so its last line would not be read`, no run checked.
  - R3 (a prepared clone placed by G4's hook): base exit 0; fix exit 1, `8 of 8 run(s) differ`, each report line
    `[generator clone: the folder <...>/gen/2d1e7d0544f8d21e44c388bc6be3bab9e8e84b4e was there before this check made
    it (verify.sh makes each generator clone itself)]` and `[input docs/evidence/T-04c/subjects.json: not 2d1e7d0's]`.
  - R4 (newlines in run.folder): base exit 1 with 1 line beginning with the FAKE line and 2 with the summary text
    (verify.sh's own and the forged one); fix exit 1 with 0 and 1, no control character but the line feed, the folder
    shown as `"docs/evidence/T-04b/runs/matrix-logblock-20261117T223608Z\nFAKE: verdicts EQUAL  replay SAME\n..."`.
- **A4 PASS:** `python3 -I -B host/freeze_check.py . T-04g` at 7d44737 -> `checker_v7_changed_files=0`, exit 0.
- **A5 PASS:** `make host-test` and `make hero-test` exit 0 before the plan, fix, evidence and report commits
  (`suite-plan.txt`, `suite-fix.txt`, `suite-ev.txt`, `suite-report.txt`). Before the red commit host-test exited 2 with
  exactly the 12 red tests failing (`suite-red.txt`), as a red step must.
- **A6 PASS:** `bash docs/evidence/T-04g/a6_listing.sh 535ce43 abbaeb2 7d44737 b9aa828` (`a6-listing-report.txt`) ->
  `A6 PASS` for each: no
  CHECKER_PATHS file, no `host/run_report.py`, nothing under `tests/baseline/`, no committed run, verdict record, report
  or timeline. Its controls fail as they must: 2d1e7d0 (the reports) and 9486ffa (`host/run_report.py`). This report's
  own commit adds only `docs/evidence/T-04g/` files (its `git show --name-only` is the owner's to read).
- **A7: the owner's run.** The builder's trial in the sandbox at 7d44737: `baseline gate: PASS (every row equal, every
  guarded file unchanged before and after the checker ran)`, `exit=0` (`a7-trial.txt`). The baseline at 6af950b guards
  19 files; this card changes none of them.
- **A8 PASS:** this file.

Tests: each commit's suite is in its record (table above); the report commit's in `suite-report.txt`. The card's tests: `tests/host/test_t04g_verify.py`, G1-G13 (plan 2.1),
13 tests, about 70 s.

Tool versions and exact command lines: GNU bash 5.2.21, Python 3.12.3, git 2.43.0, gcc 13.3.0 (Ubuntu
13.3.0-6ubuntu2~24.04.1), GNU make at /usr/bin/make (QNX_HOST unset), Linux 6.18.58.1-microsoft-standard-WSL2 (WSL2).
QNX SDP, qcc and QEMU: not used (no target build, no boot). Commands: each record's header, and above.

Hashes (SHA-256, at 7d44737): `verify.sh` e8e67589376bca6e9e88ef09e45e94a837eb9be2c0dab5ae5911ae72206cd588,
`host/verify_compare.py` f245595c3ea0ad0eb09a49e38084a3abb34226666090af9242431bf1406b9849, `host/verify_report.py`
40c6f968cdcbdb9f56399b4e87be9032394a535a47a0a22485cf554a752a8c4f, `tests/host/test_t04g_verify.py`
fbcf1e090eca6dfeb2f400f2c970bc8fbb6a7b21d556193a6dc60bce53e9e60b, `docs/verify-runs.txt`
c4a29c69fc12c0441246d2c4d453de87a839daa397086e6c8f8c17eff5f24fc0 (unchanged by this card).

Commit: plan 535ce43, red abbaeb2, fixes 7d44737, evidence b9aa828, this report the next commit (not pushed).

Model / effort used, and any escalation: Opus 5.5 (`claude-opus-5-5`); the card names effort xhigh, which the
session's setting can't show from inside it (UNVERIFIED). No escalation. Compaction: none.

What changed (plan 1.1-1.4, as built):
- R1, `verify.sh`: a non-empty run list whose last byte is not a newline, or that holds a NUL byte, is refused (exit
  2, naming the file) before anything is made; the list is read whole with `mapfile` and walked with stdin from
  /dev/null; each run-line field must be made of `A-Z a-z 0-9 _ . , / = + -` (R272 Q2). An empty list keeps exit 1
  (Q4).
- R3, `host/verify_report.py`: a new clone for each run, by `os.mkdir(WORK/<generator>)` (a folder that is there:
  DIFFERENT, named; Q3); right before `run_report.py`, the folder is the one made (device, inode), its working files
  equal the generator's tree read with this checkout's git (`path_git`, R268 Q1), and nothing else is in it, ignored
  files included; `record_diffs` compares with the commit's tree, not the clone; the folder is removed after the run.
- R4: `name()` and `shown()` in `host/verify_compare.py` (imported by `verify_report.py`) print every value taken
  from a file; verify.sh's `q()` JSON-escapes the bad line and every text it quotes from a tool's output, and refuses
  a verdict-check line that is not one line of its own form; the report check's guard also refuses a control
  character.
- R2's limit (Q5), verify.sh's header and `--help`: "It checks the files as they are when it reads them, so it is run
  on a checkout no other process is writing, and nothing else writes into its temporary folder while it runs."

Assumptions every verdict depends on:
- Each check speaks about the bytes it read when it read them (R2's limit, now in `--help`).
- The hooks of G2 and G4-G7 work because verify.sh and its helpers find git on PATH (R268 Q1).
- Times are this WSL host's, in the builder's sandbox.

UNVERIFIED (not run or not checked):
- A7 as the owner's run, and every result here in a plain shell outside the sandbox.
- F7 (a stale pyc) with `run_report.py`'s own imports; it was measured in a scratch folder.
- Two routes of verify.sh's `q()` that no mutation of mine reaches: a6's problem lines and the checker's last line
  when it writes no verdicts. They go through the same function; G9 shows the replay route, G10 the bad line, G13 the
  two helper-line guards.
- R2's class, stated, not tested (R272): a change inside the clone's `.git` after it is made, a change between the
  clone check and `run_report.py`'s reads, a folder deleted and made again that gets the same inode number.

Deviations from the card and open questions:
- None from the card or R272. Two cosmetic points in the new output, both only on a DIFFERENT run: R3's message names
  the placed folder by its absolute temporary path; when replay printed no DIFFERENT line, the summary quotes it as
  `("")` (before: `()`).
- The red run labelled `head` names 5169b6a; HEAD was already cd398d7 (the lead's R273-R274 commit, docs only) when it
  ran (`red.txt`).
- Earlier cards' scripts that write run lists are records of their closes (R201); none was run or changed here.

Mistakes this round:
- A try of the tests with `TMPDIR` inside the repository made T-01c's T14 fail (its stamp check reads the scratch
  folder's path). With the normal `TMPDIR` its 23 tests pass, and every suite here ran with it. Caught by reading the
  try; not a product fault.
- G11 failed in the first try of the fix: the header put "(R266 R2, R272 Q5)" before the full stop, so R272 Q5's
  sentence was not there word for word. The header was changed, not the test.
- A first A6 listing printed the git author (the login name). It was deleted before any commit; the committed listing
  and script print no author.
- The first host output of the red suite held 28 absolute paths (tracebacks, the scratch list's path); written as
  `<repo>` before the commit.
- A first try ran `python3 -I -m unittest test_t04g_verify` from `tests/host`; `-I` drops the current folder, so the
  import failed. Re-run with `unittest discover`, as `redgreen.sh` does.

Lessons for CLAUDE.md (owner applies):
- bash's `read` drops a NUL byte without a message and `mapfile` cuts the line at it: a list read by either is
  refused when it holds one (T-04g F3).
- A test that must win a race against the code under test can be made deterministic with a program the test puts
  first on PATH, where that code finds the program there (G2, G4-G7).
- Never point `TMPDIR` into the repository for a test try: a test that looks for its scratch path in a record fails
  for that reason alone (T-04g, T-01c T14).
- A listing made for evidence prints no git author: the author is the login name.

The owner's first step: in the Ubuntu terminal app, at the repository root, run the baseline gate at 6af950b
(WORKFLOW "Baseline gate", R271):
```
B=6af950bed8f6586dfcaf6abcdf6383069aeb43d7; D=$(mktemp -d)
git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"
```
It must print `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)`
and `exit=0`.
