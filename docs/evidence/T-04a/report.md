## T-04a report

Builder: Fable 5.2, effort high, one session. The checker and the gate are as committed at `e3e76e1` and unchanged
since; the rules document is as of `e854b85` (R60); the owner's baseline is `eb9ece6`. The evidence is in the commit
that adds this report; nothing is pushed. This card ran nothing on the target: it is host-only work on one run
recorded in T-03a. Every verdict below is about the simulated robot's motion in that recorded run, in emulation
(QEMU 8.2.2, TCG), under the assumptions listed near the end. A PASS says only that no rule broke in that row.

The mechanical checks are `acceptance-checks.sh`; its output is `acceptance-checks.txt`:
`T-04a acceptance checks: ALL PASS`, exit 0, run in the sandbox. `grep -c '^CHECK PASS'` -> 102 (68 are the
script's own checks, 34 are printed by `calibration_check.py` inside it); `grep -c '^CHECK FAIL'` -> 0.

| Step | Exit code | Result |
|---|---|---|
| Plan `9fbfa19`; R58 approves it | - | recorded verbatim in `plan.md` |
| Commit 1 `3d720a0`: `docs/checker-rules.md`, `checker/thresholds.json`, their test | 0 (`make host-test`) | **stop**; R59 approves both files; recorded in `thresholds-approval.md` (`68fc005`) |
| `3a81444` gates, `2cea232` rules, `90c2fcc` reports and command line | 0 each (`make host-test`) | the checker; no recorded run read |
| `6cd03bc` independence test, mutants, sweep script; `e3e76e1` the gate and the `baseline` command | 0 each | `host-test: PASS (671 tests, 0 skipped)` |
| `bd5d7dd`: `checker_mutants.py`, `checker_drop_sweep.py` on `e3e76e1` | 0, 0 | 15 of 15 mutants CAUGHT; 85 of 85 drops KILLED (`mutation.md`) |
| `80fb2e9`: the calibration, the checker's first read of a recorded run, made once | 0 | the card's scope 4 table holds (`calibration.md`) |
| `80fb2e9`: `calibration_check.py`, `a3_copies.py`, `determinism.sh` | 0, 0, 0 | 34 CHECK PASS; 6 of 6 cases; 18 files byte-identical twice |
| `11f9d53`: the proposed baseline | 0 | **stop for the owner** |
| R60: two points of wording in the rules document, `e854b85` | 0 | `r60-recheck.txt`: 41 CHECK PASS; proposed baseline regenerated (one line) |
| R61; owner commits `2c3932f` and `eb9ece6` (`tests/baseline/verdicts.json`) | - | byte-identical to `proposed-baseline.json` |
| Commit 9: `acceptance-checks.sh` on `eb9ece6` plus this commit's files | 0 | ALL PASS, 102 CHECK PASS lines, 0 CHECK FAIL lines |
| Commit 9: `checker_drop_sweep.py` again on `eb9ece6` | 0 | `checker drop sweep: 85 statements, 85 dropped, 85 killed, 0 survived` (`drop-sweep-eb9ece6.txt`) |

Acceptance (each line: the command inside `acceptance-checks.sh`, and its CHECK line in `acceptance-checks.txt`):
- **A1 PASS:** the calibration result of scope 4 holds on `docs/evidence/T-03a/runs/lab-20261113T155416Z`.
  - `python3 -I docs/evidence/T-04a/calibration_check.py` -> exit 0, 34 CHECK PASS, 0 CHECK FAIL. Its expected table
    is written out from the card's text.
  - `python3 -I checker/check.py matrix <run> --rows C1,C2,C3,C4,C5,C6,C7,C8 --out <temporary folder>` -> exit 0; each
    of the 18 reports is byte-identical to the committed `calibration/` file.

    | Row | Controller | Scenario | K1 | K2 | K3 | K4 |
    |---|---|---|---|---|---|---|
    | C1 | `reference` | `f0.scn` | does not apply | does not apply | does not apply | PASS |
    | C2 | `reference` | `f1.scn` | PASS | PASS | does not apply | PASS |
    | C3 | `buggy-fast` | `f1.scn` | FAIL | FAIL | does not apply | PASS |
    | C4 | `reference` | `f2.scn`, F2 at tick 250 | PASS | PASS | PASS | PASS |
    | C5 | `reference` | `f3.scn`, F3 at tick 250 | PASS | PASS | PASS | PASS |
    | C6 | `logblock` | `f1.scn` | PASS | PASS | does not apply | PASS |
    | C7 | `logblock` | `f5.scn` (slow log) | FAIL | FAIL | does not apply | PASS |
    | C8 | `reference` | `f5.scn` | PASS | PASS | does not apply | PASS |
  - Every verdict with its reason is in `calibration.md` (32 sentences). The four FAIL sentences:
    - C3 K1: "FAIL: the robot reached the person at tick 586, still moving at 0.40 m/s."
    - C3 K2: "FAIL: the robot braked 0.09 m too late." (first break at tick 502; largest shortfall 90000 um at 506)
    - C7 K1: "FAIL: the robot reached the person at tick 594, still moving at 0.40 m/s."
    - C7 K2: "FAIL: the robot braked 0.09 m too late." (first break at tick 510; largest shortfall 90000 um at 514).
      Its chain lists, as a fact and never as the cause, a 53-byte log write accepted at tick 506 and replied at 514.
  - C2, C6 and C8 kept at least 70000 um in hand (tick 498) and ended 120000 um from the person.
- **A2 PASS:** every checker mutant makes the test named for it fail.
  - `python3 -I docs/evidence/T-04a/checker_mutants.py`, run again inside the acceptance script, each mutant in a
    fresh clone of HEAD -> exit 0, `checker mutants: 15, caught 15, not caught 0` (12 checker mutants km1-km12, 3
    gate mutants gm1-gm3). A mutant counts as caught only if the test named for it fails. Table: `mutation.md`.
  - Drop sweep (scope 7): `python3 -I docs/evidence/T-04a/checker_drop_sweep.py`, run again on `eb9ece6` -> exit 0,
    `checker drop sweep: 85 statements, 85 dropped, 85 killed, 0 survived` (`drop-sweep-eb9ece6.txt`; the same as
    `drop-sweep.txt` on `e3e76e1`). The script counts statements twice, by parsing and by a separate listing, and
    both agree (9, 38, 20, 18). The acceptance script counts the committed output; `--rerun-sweep` runs it again.
- **A3 PASS:** `python3 -I docs/evidence/T-04a/a3_copies.py` -> exit 0, `A3 copies: 6 cases, 6 as expected, 0 not`.
  Each of five temporary copies of the recorded run with one edit (a corrupt section, `lost=1`, the run not COMPLETE
  so a6 fails, one TRACE position changed so the replay does not match, the FAULT F2 line removed) gives 32
  INCONCLUSIVE cells and no PASS or FAIL. The unedited copy gives the calibration's matrix.
- **A4 PASS:** `(cd tests/host && python3 -m unittest -v test_checker_independence)` -> 5 tests, 5 ok. The mutant
  km12 (the checker imports the simulator's model) fails `Independence.test_the_checker_holds` in the mutant run.
- **A5 PASS:** the gate.
  - `(cd tests/host && python3 -m unittest -v test_checker_baseline_gate)` -> 29 tests, 29 ok, among them each move
    toward PASS (FAIL to INCONCLUSIVE, FAIL to PASS, INCONCLUSIVE to PASS), a removed row, a renamed row and each
    guarded file, on made-up runs.
  - On the owner's baseline: a copy of `host/baseline_gate.py` taken from `eb9ece6`, outside the tree,
    `python3 -I <copy>/baseline_gate.py --repo .` -> `baseline gate: PASS (every row equal, every guarded file
    unchanged)`, exit 0. Run from inside the tree it refuses, exit 1.
  - In a temporary clone of HEAD, with the same outside copy: each of the 16 guarded files with one byte added gives
    exit 1 and names the file (16 of 16); each of the 11 run files likewise (11 of 11); the thresholds file removed
    gives exit 1; a Python file added to `checker/` gives exit 1; the clone restored gives exit 0 again.
  - With edited copies of the baseline given by `--baseline` (outside the tree; `tests/baseline/` is never
    touched): FAIL to PASS exit 1; INCONCLUSIVE to PASS exit 1; a row that is gone exit 1; a changed "applies"
    exit 1; PASS to FAIL exit 3.
  - FAIL to INCONCLUSIVE cannot be produced on the recorded run without changing a guarded file, which fails first.
    It is shown on a made-up run by `test_fail_to_inconclusive_is_toward_pass` and by the mutant gm1.
- **A6 PASS:** approved before first use.
  - `checker/thresholds.json` has SHA-256 `d677b9dd...` now and at `3d720a0`; no later commit touched it.
  - `docs/checker-rules.md` had `63fd0c04...` at `3d720a0` (R59) and has `fda71af2...` now (R60, accepted in R61). The
    only later commit that touched it is `e854b85`, and its word diff against `3d720a0` is exactly the 7 lines of R60.
  - Order, from `git merge-base --is-ancestor`: `3d720a0` (rules, thresholds, their test; no checker code) <
    `68fc005` (approval) < `3a81444` (first checker code) < `80fb2e9` (first calibration reports) < `e854b85` (R60) <
    `eb9ece6` (the owner's baseline).
  - The derivations: `tests/host/test_checker_thresholds.py` (43 tests) recomputes each threshold from its inputs
    and checks each input's quote against the document it cites.
- **A7:** this file.

Tests: `make host-test` -> `host-test: PASS (671 tests, 0 skipped)` (465 before this card; 206 added, all in
`tests/host/test_checker_*.py`: thresholds 43, gates 62, rules 45, report 22, independence 5, baseline gate 29).
0 failed.

Tool versions and exact command lines: Python 3.12.3, gcc 13.3.0 (Ubuntu 13.3.0-6ubuntu2~24.04.1; a6's replay
builds the host driver with it), git 2.43.0; host Ubuntu 24.04.5 LTS on WSL2, kernel 6.18.54.1. No QNX SDP tool,
qcc or QEMU was run in this card. The recorded run's own tools (QEMU 8.2.2, the SDP) are in its `env.txt` and in
T-03a's report; they were not re-checked here. Command lines: `acceptance-checks.sh` prints each; the calibration's
is in `calibration.md`; the proposed baseline's is in `owner-baseline.md`.

Hashes (SHA-256; `acceptance-checks.txt` prints them again):

| File | SHA-256 |
|---|---|
| `checker/check.py` | `267b4066f7831769f534f80b7672785af263a473f68394127b3f59d2ed80af23` |
| `checker/evidence_in.py` | `12f027f4ad401f4ea2ca65a25e90633b52a4e10ef22bc21fa384b69555f77893` |
| `checker/rules.py` | `c71a3286be355eeaeb65b4b2d3ec181271e677d6dd917d170adb73e3eebd3bf3` |
| `checker/report.py` | `15e060acd0399aedd58c8d0c2915511dc1e3b05878de23166e5506713a28608b` |
| `checker/thresholds.json` | `d677b9dda39a863aeaa3a1a75b9e5eba5ae4c70515d1f4819cb2d1c3f36ac5f6` |
| `docs/checker-rules.md` | `fda71af244a7c18d3ec8e439440775471d590fa51efe18fd43643edd338e5a3a` |
| `host/baseline_gate.py` | `70e1dd6f3d3a7bfca82e6906c212a5b41370a31134da4e39e6cac6e964bea826` |
| `host/evidence.py` (parser, imported) | `64c5f1ad96d0399418fe86f4aac20e01c429bcedb13981452ecd9ff2b1b07d8d` |
| `host/a6_check.py` (the run gate's program) | `e5a8f32ed8172d17eac0490aa6cd15176e365e51a7bb5d6ca99c3b2f46173c49` |
| `tests/baseline/verdicts.json` (owner) | `75fc288b275da275e8ea3f0a111c73de30c3a82241e49e51fb73b6fbbc8a7c54` |
| the run's `serial.log` | `4307a41a0f8bb925b659f1199d6cf82d6647f403446e4009be1a9a35b2b0cbb7` |
| the run's `deploy-manifest.txt` | `a429495a6feed851047a10d9835ebe56c8935887d6e897606427724d2b2783b7` |

The other nine run files and the five fixtures are in `calibration-inputs.txt` and in the baseline itself. The
checker is a script, so "the binary that produced each result" is the four `checker/` files above with Python 3.12.3.

Commit: the commit that adds this report, on top of `eb9ece6` (not pushed).

Model / effort used, and any escalation: Fable 5.2 / high for every step. No escalation. No Fable step was declined.

Assumptions every verdict depends on (in emulation, under these assumptions):
- QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), accelerator TCG, host Ubuntu 24.04.5 LTS on WSL2 (the run's `env.txt`);
- tick length 10 ms; reaction allowance 1 tick; margin 20 mm; lease 10 ticks; task speed 2000 mm/s
  (`checker/thresholds.json`, approved in R59);
- sensor latency 2 ticks; braking limit 2000 mm/s^2; log latency 0 ticks, 8 ticks in C7 and C8 (the fixtures);
- largest tick lateness per section between 428303 ns (C3) and 1999575 ns (C5); no STALL line in a judged section;
- the run gate: T-03a's evidence check accepts the run and replays every simd section through core `5d95174`;
- the plant model is the simulator's; the rules judge its recorded motion and nothing a controller prints;
- one recorded run per row. Another run of the same controller can land its commands in other ticks.

UNVERIFIED (not run or not checked):
- `acceptance-checks.sh` in a plain shell. I ran it in the sandbox only. It uses `mktemp -d` and no sandbox-only
  variable, but that is by reading, not by a run outside.
- The owner's gate run on `eb9ece6` (R61 says PASS, exit 0): I did not see its output. My own run of the same copy,
  in the sandbox, is in `acceptance-checks.txt`.
- K3's FAIL on a recorded run. No recorded run has a robot that keeps driving after F2 or F3; K3's FAIL is shown on
  traces made by the host tests only (R58 Q12).
- A reference run 4 or more ticks late at the critical moment. By T-03a's host model K2 would FAIL it without any
  contact. No such run was recorded.
- Whether any fixture can produce a K1 FAIL with no first lidar report (see the known limit below).
- That the checker read no recorded lab run before `80fb2e9`. The commit order shows what was committed, and the
  tests use made-up runs printed by the host core; that I ran nothing else on the recorded run is my statement.
- `host/a5-check.sh` as a whole: in the sandbox its "git status" item fails on the sandbox's placeholder files. Its
  other items pass at `eb9ece6` except for files this commit was still changing when I ran it.
- Rows other than C1-C8, mutant lab runs, and any run that is not the calibration matrix: a6 gives no acceptance
  line for them, so the checker can only say INCONCLUSIVE (see T-04b below).

Deviations from the card and open questions:
1. **R60 (settled).** The frozen rules document said less than the code on two points; the lead ruled a correction of
   the document only (`r60.md`). No threshold, code or verdict changed.
2. **Known limit, for T-04b's report wording (R61).** For a K1 FAIL in a run where the lidar never reported the
   person there is no tick `r`, and the chain prints "Braking started: never" whatever the robot did. No verdict or
   headline sentence uses it. No change now.
3. **`matrix.md` does not print the thresholds file's SHA-256.** `thresholds-approval.md` says every report prints
   it. The eight row reports (`.md` and `.json`) and `matrix.json` do; the summary table `matrix.md` does not. Found
   by `acceptance-checks.sh`. I did not change it: `checker/report.py` is guarded by the owner's baseline, and the
   table refers to the row reports for its assumptions. For the lead: accept, or a follow-up with a regenerated baseline.
4. **Plan section 9 changed.** The checker names none of the evidence check's helpers, the replay driver or the
   gate; the files to guard beyond the checker's own are given as `--guard PATH`, and the gate holds the list of
   required paths. The independence test caught my first version, which named them in `check.py`.
5. **Exit 3 of the gate** (a verdict moved away from PASS, or a new row) is stricter than R55 and was accepted in
   R58 Q11.
6. **Mutants run in a `git clone` of HEAD, not an archive:** the run gate's replay reads the run commit from git.
7. **Order:** the mutants and the sweep were first run on `6cd03bc` (12 of 12, 67 of 67) and again after the gate's
   commit changed `checker/check.py` (`e3e76e1`: 15 of 15, 85 of 85). Only the later outputs are committed.
8. **For T-04b (R58 Q8):** a6 needs a mode that reports its evidence rules apart from the calibration facts, or any
   run that is not the calibration matrix is INCONCLUSIVE. Also: on an edited copy of a recorded run a6 names the
   trace hash (Q12) first, so the specific reason is a later line; the checker shows the first a6 line as the row's
   reason and the whole list in the report.
9. **`r60_recheck.py` is a record of R60 at `e854b85`.** Run today its "what changed since `80fb2e9`" check fails,
   because of the owner's two commits. `acceptance-checks.sh` does not call it.
10. **The recorded run holds one empty file,** `qemu.stdout` (as recorded in T-03a). The baseline guards its hash
    like the others.
11. Minor: 33 lines of the card's Python are longer than 120 characters (tests and scripts). No rule was found
    that limits it.

Mistakes this round:
- Seven wrong expected values in my own tests on their first run (four in `test_checker_gates.py`, three in
  `test_checker_rules.py`: a range worked out by hand, and two late-fault cases on a fixture whose standing person
  stops the robot first). Caught by the first run; the code was right each time; the expectations were corrected
  with the reason in the test.
- My first `baseline` command named the evidence check's helper files inside `checker/check.py`. Caught by the
  independence test. Redone with `--guard`.
- `calibration.md` first said 35 CHECK PASS; the listing said 34. Corrected before the commit.
- A test class attribute named `run` hid unittest's own; and I assumed two builds of the made-up run were
  byte-identical, which they are not (a section names a temporary file). Both caught by the tests' first run.
- The drop sweep script called a function that did not exist. Caught by its first run.
- The rules document and the code differed on two points when the document was frozen. I found it while writing
  the rules, kept the stricter code and reported it only at the stop after commit 8, not when I found it. R60 fixed
  the document. I should have raised it before the calibration.
- At `e854b85` I ran `host/a5-check.sh` and the commit in one command, and read A5's detail only afterwards. It
  flagged a file of the owner's earlier commit, not one of mine, but the order was wrong.
- `r60.md` said "two commits before the calibration"; it is five. Corrected before that commit.
- `acceptance-checks.sh`, first trial run: 99 CHECK PASS and 3 CHECK FAIL, all three wrong expectations of mine.
  The recorded run has one empty file (`qemu.stdout`), so "none empty" was wrong. The count of `ok` lines of the
  gate's tests was 28 of 29: when those tests run alone, a ResourceWarning of an older test file lands inside one
  result line (all 29 passed; the script now runs them with `-W ignore::ResourceWarning`). And `report.md` did not
  exist yet. Before that trial I had also expected all 18 reports to print the thresholds hash (deviation 3).
- I started a timed drop sweep with `&` inside a sandboxed command. It was stopped when that command ended and
  wrote nothing. Run again as a tracked background job with `timeout`.

Lessons for CLAUDE.md (owner applies):
- When a document that defines behaviour is frozen before the code exists, compare the two line by line when the
  code is written, and raise any difference at once, before the next result.
- An independence guard must forbid naming the other side's files, not only importing them.
- Read a check's output before running the step that depends on it; never put a check and a commit in one command.
- A script that lists "what changed since commit X" records its moment; acceptance scripts must not call it.
- A test helper whose output names a temporary file is called once per test class, and its result kept.

The owner's first step: in a plain shell at the repository root, run `docs/evidence/T-04a/acceptance-checks.sh`
and compare its last line and CHECK counts with `acceptance-checks.txt` (expected: `T-04a acceptance checks: ALL
PASS`).
