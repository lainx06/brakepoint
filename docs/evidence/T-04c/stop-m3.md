# T-04c stop 3: R157 done, milestone 3 (`./verify.sh --evidence-only`) done; the owner's `make lab` and `make sim` next

Builder: Opus 5.5. Nothing is pushed or tagged. No QEMU ran, and nothing ran outside the sandbox.

## Commits
| Commit | What |
|---|---|
| `2d1e7d0` | R157 recorded verbatim (plan.md section 12); the generator's five changes; `test_t04c_r157.py`; the eight reports remade |
| `fb3859c` | A3/A4 again (`r150-checks-r157.txt`); the first red/green and mutation runs kept (`-run1`), with two fixes (below) |
| `fb2959a` | milestone 3: `verify.sh`, `host/verify_compare.py`, `docs/verify-runs.txt`, `test_verify_sh.py`, `verify-clean-clone.sh`; R157's run-2 records |
| `9486ffa` | an INCONCLUSIVE cell shown and counted as INCONCLUSIVE (plan.md 12.4), with its tests; `verify-red-case.sh` |
| this commit | the records at `9486ffa`, `lab-sim-prerun.md`, this file |

Every commit came after `make host-test` and `make hero-test` passed and were read (last: host-test 1298, tools 42,
hero-test 56; 0 skipped).

## R157: the report's own words (the checker's sentences unchanged)
1. **The SDP line:** "QNX SDP 8.0 (installed package 8.0.0.00141, built 2023-11-27; QNX Software Center shows
   8.0.5)". The cause of "QNXÂ®": `evidence.read_text` (a checker file) reads every file as Latin-1. The generator now
   reads env.txt as strict UTF-8 and builds the line from its two SDP fields; another form refuses.
2. **A "Controllers" list** describes each controller once; the rows give the name only.
3. **The opening.** For example: "This is one recorded run. Its controller is `logblock`. In emulation, under the
   assumptions at the end, it drove the simulated robot through 5 situations." For the lab runs, which include test
   programs that do not drive: "they were tested with the simulated robot in 11 situations".
4. **Per row: "Matches the owner-approved baseline: yes."**
   - The baseline is `tests/baseline/verdicts.json` at checker-v6 (the T-03c run); a row of another subject refuses.
   - Matrix runs say "Matches the earlier committed record: yes." (T-04b's own `verdicts/<run>/matrix.json`, tracked
     and unchanged).
   - T-05's lab run is in no owner baseline, so its line says so, then "Matches the earlier committed record: yes (K5
     is not in that record, so it is not compared)."
   - In the opening FAIL list, for example: "**I1** (`boundary_probe`, a test program that does not drive; the
     baseline expects K4 FAIL, no progress)".
   - In all eight reports, every row says yes.
5. **The kernel fact** starts "What the kernel trace shows (where the control thread was waiting, not proof of why
   the row failed): ...".

**Records:**
- **Red then green from clean clones** (`redgreen-r157.txt`): every CHECK passed (29). The 13 `test_red_` tests fail
  on `5a6b3cb` for their R157 reason and pass after; the one other new test (in-process, a new function) passes after.
- **A3/A4 again** (`r150-checks-cells.txt`, at `9486ffa`): 105 CHECK PASS. Made twice in a second clone, every
  report equals the committed file byte for byte. The V7 fields are there, the checker's sentences are verbatim,
  there is one replay command and it gives SAME, there is no claim word, and the three kernel facts are the
  cross-check's.
- **Mutants:** 24 of 24 caught (`r150-mutants-r157.txt`); 10 of them are R157's.

## Milestone 3: `./verify.sh --evidence-only` (R152, R153)
- **What it does, per run of `docs/verify-runs.txt`** (the eight report runs):
  1. `host/a6_check.py`;
  2. `checker/check.py matrix`, each cell compared with the committed checker-v6 record (`host/verify_compare.py`);
     it also checks the checker files against the record's and checker-v6's own blobs, the thresholds hash, and the
     report naming this run, these rows and this serial.log hash;
  3. `host/replay.py --report`.

  It prints one line per run and a plain-English summary. Exit 0 only if everything holds; 1 if anything differs;
  2 for bad arguments, a missing tool, or the full mode, which is not built ("run ./verify.sh --evidence-only").
- **A5, green: `verify-clean-clone.txt`.**
  - A `git clone` of `9486ffa`, run under `env -i PATH=/usr/bin:/bin` (no QNX variable, no qcc).
  - One line per run, each `a6 PASS`, `verdicts EQUAL`, `replay SAME` (8 of 8); exit 0.
  - 0 files left in its TMPDIR, and 0 `git status --porcelain --ignored` lines in the clone afterwards.
- **A5, red: `verify-red-case.txt`.**
  - A copy of T-05's run with one plant-trace byte changed: C7's velocity at cycle 400, 2000000 to 1000000. It gives
    `replay DIFFERENT`, a6 FAIL, verdicts DIFFERENT and exit 1.
  - The unchanged copy gives SAME and exit 0.
  - The same cases are in `tests/host/test_verify_sh.py` (8 tests), in the suite.
- **Summary words.** No claim word. "cycle" everywhere except the checker's quoted sentences; verify.sh prints none of
  those, so "tick" appears nowhere in its output (a test checks this).

## Found and fixed this round
- **verify.sh wrote `host/__pycache__/` into the clone in its first try.** checker-v6 starts its run gate with its
  own interpreter and `-I` but without `-B`. verify.sh now runs Python through a two-line `-B` wrapper in its
  temporary folder. `test_writes_nothing` fails on the draft without it and passes with it (plan.md 12.3).
- **An INCONCLUSIVE cell was shown as "does not apply"** (plan.md 12.4). The fault was mine, in the stop-2 generator
  and the new comparison helper. A report would have counted a row whose only judged rule was INCONCLUSIVE among its
  PASS rows. No committed report has such a cell, and remaking them gives the same bytes. Red on `fb2959a`, green on
  `9486ffa`, both from clean clones (`redgreen-cells.txt`, every CHECK passed).
- **Two faults in my own records, run 1 kept:**
  - `redgreen-r157-run1.txt`: one CHECK failed for the harness's reason (the R157 tag cut off by the runner's 4000
    characters);
  - `r150-mutants-r157-run1.txt`: one mutant never reached its named test (the generator refused first). Both are
    fixed in `fb3859c` (plan.md 12.2).

## Choices the lead may want to change
- **T-05's lab run.** "no owner-approved baseline covers this run", then the earlier record's yes/no, rather than a
  bare yes or no.
- **The lab runs' last opening sentence.** "they were tested with the simulated robot", not "drove", because I1 and
  I2 do not drive.
- **The kinds** in `subjects.json` (for example "an AI coding agent's patch"). They are used only in the opening FAIL
  list.
- **verify.sh's per-run line** prints the full serial.log SHA-256, not a shortened one.

## The owner's next step: `make lab` and `make sim`, outside the sandbox (scope 4, A6)
`target/` changed in its host branches (`lab_fd.h`, `boundary_probe.c`; the QNX side is byte-identical). The commands,
the state before, and what is expected are in `lab-sim-prerun.md`, committed before the runs. Please send the two run
ids and the exit codes. Then I run a6, checker-v6 against the baseline, the baseline gate from outside the tree and
the checker-v6 diff, inside the sandbox. After that: `acceptance-checks.sh` and `report.md` (A7). The A5 SDP item and
OI-4/OI-5 stay open as before.
