# T-13a report B2: `explain`, `export` and `doctor` (NEXT B2, R418)

Branch `extras`, from B1's close `2ded997`. Model Opus 5.5 / high. `next-B2.txt` is the NEXT as pasted. Every
verdict below is a PASS / FAIL / INCONCLUSIVE of R418's acceptance items, in the scope each item names. The checker's
cells and sentences quoted are its own, judged in emulation under the assumptions each row's report lists.
Record: `acceptance-b2.txt`, from `python3 -I -B docs/evidence/T-13a/acceptance_b2.py` on `cli/brakepoint.py`
sha256 `789b53d3...` (the committed text) and `checker/check.py` sha256 `f03502a4...`.

## What was built (in `cli/brakepoint.py`, standard library only, nothing under LAB_PATHS or locks/card)
- `explain RUN ROW RULE`: runs the checker's `matrix` command on that row (as `grade` does), then prints the checker's
  cell and `sentence` for the rule from `<row>.json`, the rule's `## <rule>` section of `<row>.md` as written, and the
  serial log's lines at the ticks the section's evidence chain names (the rule's tick, the last accepted command's,
  braking's, pending log writes'). Exit 0 printed; 3 an unknown row or rule, a checker exit other than 0 (the cell
  is still printed), no row report, or bad arguments.
- `export RUN --out FILE`: a tar (or gzip with time 0) of `run/` (the folder as it is), `checker/` (the checker's
  outputs on it), `EXPORT.txt` (rows, the checker's path and exit, brakepoint's sha256) and `MANIFEST.sha256`; names
  sorted, times 0, owner and group 0 with no names, modes 0644. Exit 0 written; 3 refused (FILE exists or is inside
  the run, a link or special file in the run, no matrix.json, bad arguments).
- `doctor`: read-only; one line per check. For `verify.sh`: Python 3.9 or later, `verify.sh` present and runnable,
  each tool of its `for tool in` line on PATH, the tag of its `TAG=` line in this clone, its run list, planted list,
  checker records (`V8=`) and the `host/` and `checker/` scripts it names, the listed run folders, free space. For the
  lab (shown, not counted): QEMU and git against `locks/host-tools.lock`'s sha256, `QNX_HOST` and `QNX_TARGET` set to
  folders (names only, never values), `qcc` on PATH. Exit 0 only when every `verify.sh` line is PASS, else 1.

## R418 item 1, `explain`: PASS
`./brakepoint explain docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z C7 K2` (lines 7-87):
```
The checker's cell: FAIL
The checker's sentence: FAIL: the robot braked 0.09 m too late.
exit=0
B1 direct checker exit=0; C7.json K2: verdict FAIL, sentence 'FAIL: the robot braked 0.09 m too late.'; C7.md's K2 section: 40 lines
$ ./brakepoint explain docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z Z9 K2
exit=3
$ ./brakepoint explain docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z C7 K9
exit=3
B1=PASS (explain exit 0; cell FAIL and K2's sentence as C7.json gives them: True; the K2 section as C7.md gives it: True; unknown row exit 3, unknown rule exit 3)
```
The reference is the checker run directly by the script (its own `-B` wrapper) on a remade copy of L1, rows C7.

## R418 item 2, `export`: PASS
(lines 88-103)
```
B2 sha256 ee8a9879dd7b8fd846190da6c07ec47312d507fbd0424e0d0c6e99364e2c85dc  l1-a.tar (14059520 bytes); ee8a9879dd7b8fd846190da6c07ec47312d507fbd0424e0d0c6e99364e2c85dc  l1-b.tar (14059520 bytes); byte for byte equal: True
B2 manifest: 46 lines for 47 members; every hash its member's and every other member listed: True; names sorted, times 0, owners 0 with no names: True
B2 changed byte 1283 of the copy's serial.log, 0x32 to 0x30
B2 sha256 fcda1c43269b95aca341a09c0edff6473d436d6ba2b76fb73c46691a045edd30  ref-1.tar; e5ca45f2a9af9115e9a2e2a100d7f429c77a1917656cd45f330777c5eea5fd3f  ref-2.tar; differ: True
B2=PASS (exits 0 0 0 0; two exports equal: True; manifest: True; fixed names, times and owners: True; a changed byte gives another archive: True)
```
Two exports of L1's committed copy (`./brakepoint export docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z --out
...`), and a copy of `matrix-reference-20261117T223046Z` before and after one changed byte. The changed copy's
checker exit is 3 (its integrity refusal); `export` archives what the checker wrote, and that exit is in
`EXPORT.txt`.

## R418 item 3, `doctor`: PASS
This machine, this checkout (lines 105-135): exit 1, with two `verify.sh` lines FAIL:
```
doctor: FAIL verify.sh: this checkout is a git clone holding the tag checker-v8 that verify.sh compares with
doctor: FAIL verify.sh: the 8 checker records docs/verify-v8/<run>/ verify.sh compares with are in the checkout: missing docs/verify-v8/lab-20261116T222413Z, ...
doctor: PASS lab: qemu-system-x86_64 at /usr/bin/qemu-system-x86_64 has the sha256 locks/host-tools.lock pins (8a35ccba4158...)
doctor: PASS lab: git at /usr/bin/git has the sha256 locks/host-tools.lock pins (2aec6b5c6b43...)
doctor: FAIL lab: QNX_HOST is set to a folder (the SDP's qnxsdp-env.sh sets it; building the lab needs it; its value is not printed)
doctor: FAIL lab: QNX_TARGET is set to a folder (...)
doctor: FAIL lab: qcc on PATH (building the lab needs it)
doctor: NOT ready for verify.sh (20 of 22 checks pass); the lab's own checks: 2 of 5 pass (they do not change the exit code)
exit=1
B3 this checkout: exit 1; verify.sh lines that FAIL: 2; tracked status the same before and after: True
```
Both FAILs are true facts of this branch: the swapped `verify.sh` wants the owner's tag `checker-v8` and the
freeze's `docs/verify-v8/` records, neither of which exists yet (R417). The suite's 38 named red tests fail for the
same tag. The SDP lines FAIL because this session's shell has no SDP environment (CLAUDE.md, R311).

The planted item, in a scratch copy (`git clone --shared` at `589f417`, before the swap, with this tree's
`brakepoint` and `cli/brakepoint.py` copied in; lines 136-192):
```
$ <repo>/build/t13a/accb2/b3/clone/brakepoint doctor
doctor: ready for verify.sh (19 of 19 checks pass); the lab's own checks: 2 of 5 pass (they do not change the exit code)
exit=0
B3 planted: docs/verify-runs.txt removed from the scratch copy
$ <repo>/build/t13a/accb2/b3/clone/brakepoint doctor
exit=1
B3 lines of the planted run not in the first: ['doctor: FAIL verify.sh: docs/verify-runs.txt is in the checkout (verify.sh names it)', "doctor: NOT ready for verify.sh (17 of 18 checks pass); ..."]
B3=PASS (this checkout: exit 1, lines and exit agree: True, 2 verify.sh FAIL; scratch copy: exit 0; planted missing docs/verify-runs.txt: its line FAILs: True, exit 1)
```
With the run list missing, the check of its run folders has nothing to read, so it is not printed (19 checks to 18).

## Red first, green, mutants
| Tests | Red (no command in the CLI) | Green |
|---|---|---|
| `test_t13a_explain.py` (5 tests) | `red/explain.txt`: failures=4, errors=4, none ok | `green/b2.txt` |
| `test_t13a_export.py` (5 tests) | `red/export.txt`: failures=5, errors=5, none ok | `green/b2.txt` |
| `test_t13a_doctor.py` (6 tests) | `red/doctor.txt`: failures=1, errors=9, none ok | `green/b2.txt` |

`green/b2.txt`: all T-13a tests, 54 OK. Mutants (`python3 -I -B docs/evidence/T-13a/mutants.py`, `mutants-b2.txt`):
`MUTANTS caught=22 of 22`, `MUTANTS=PASS`: B1's 12 and ten new ones, one per exit branch: explain 0, explain 3 (the
checker's exit, an unknown row, an unknown rule), export 0, export 3 (a link in the run), doctor 0, doctor 1, and two
more (export's fixed times; doctor's lab lines not counted). Each named test passed on the unmutated text first.

## The suite and `make host-test`: PASS, in R417 item 2's form
As after B1's merge, this repository's suite carries exactly T-12c's 38 named red tests (the swapped `verify.sh`
wants the owner's tag `checker-v8`), and the same tree's suite passes in a scratch clone with a clone-only tag and
records (R417 items 1 and 2; `red_set.py`, `clone_suite.sh`: report.md N-10).
- This repository: `timeout 3700 bash --norc docs/evidence/T-13a/suite_par.sh b2`, then `python3 -I -B
  docs/evidence/T-13a/red_set.py b2`: `RED_SET=SAME (38 red = the 38 named, each a FAIL whose block holds the tag
  line; no other failure or error; tests/host the one failing folder; hero-test PASS)`; 2611 tests, 2573 not red
  (`suite/redset-b2.txt`; `suite_summary.py` gives `SUITE=FAIL` for those 38, `suite/summary-b2.txt`).
- Scratch clone, suite-par: `timeout 3700 bash --norc docs/evidence/T-13a/clone_suite.sh b2p`: `host-test: PASS (2611
  tests, 0 skipped)`, hero 56, `./verify.sh --evidence-only` exit 0, 8 of 8, `CLONE_SUITE=PASS` (`suite/clone-b2p.txt`).
- `make host-test` once at the end, in the scratch clone: `clone_suite.sh b2c close`: `make host-test (serial):
  exit=0; seconds=1256`, 2611 tests, no FAIL or ERROR line; hero 56; verify.sh 8 of 8; `CLONE_SUITE=PASS`
  (`suite/clone-b2c.txt`). Both clones hold the index's tree (this commit's 15 code and record files before the
  suite records) as one commit on `2ded997`.
- Fast set (`suite/fast-b2.txt`): PASS 151 tests. `git fsck --full` (`suite/fsck-b2.txt`): exit 0, nothing missing.
- Lists search (`suite/lists-b2.txt`, 15 files): only host/a5-check.sh item 4 takes them (no absolute path or login
  word: checked). `index_matches_tree=YES` (`suite/index-b2.txt`).
- A5's paths: `git diff --cached --name-only 2ded997` (this commit against B1's close): exit 0, 27 paths; under LAB_PATHS: none (LAB_PATHS read from `host/freeze_check.py`).

## Commands draft
`commands.md`: three table rows (explain, export, doctor) and examples from `acceptance-b2.txt`.

## Notes for the lead
- NB-1. `explain` runs the checker on the one row asked (not the whole run), so its cell is the checker's cell for
  that row; a run gate refusal still gives the checker's exit 3 and `explain`'s exit 3, with the cell printed.
- NB-2. `explain`'s "record lines its report cites": the checker's report cites ticks (the evidence chain), not line
  numbers; `explain` prints every simd line of that row whose second word is one of those ticks.
- NB-3. `doctor` reads `verify.sh`'s own `TAG=`, `RUNS=`, `PLANTED=`, `V8=` and `for tool in` lines and the
  `host/*.py` and `checker/*.py` names in its text, so its list follows `verify.sh`. The git tag check runs `git
  rev-parse` (read-only). The temporary folder's 390 MB is the size of one clone of this checkout, an estimate.
- NB-4. `doctor` on this branch exits 1 until the owner's tag and the `docs/verify-v8/` records exist: correct for
  `verify.sh`, which refuses here now.
- NB-5. The suite again in R417 item 2's form (the B1 report's N-10).
- Compactions this session: 1 (before B1's step 6); none during B2.
