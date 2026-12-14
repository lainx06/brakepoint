# T-13a plan for NEXT B1: `./brakepoint` with `grade`, `diff` and `verify`

Card `docs/tasks/T-13a.md` (R416). The plan goes in the step record, no wait (the card). This file is the plan; each
step's record is `step<N>.md`, the close's `report.md`.

- Worktree `../crashlab-extras`, branch `extras`, HEAD `589f417` at the start (the owner's commit of R415-R417 and the
  card; plant-2d's HEAD is the same commit). Model Opus 5.5 / high (R416).
- `next-B1.txt`: the NEXT as the owner pasted it, copied verbatim (no `next.sh` here, R416 item 2).
- Read first, as the card says: CLAUDE.md, `docs/lessons.md` (whole), CONTEXT R180 and R377 (which holds R376's
  items 1 and 3), WORKFLOW R405, `docs/checker-rules-v8.md` (Verdicts, Assumptions, What these rules do not say),
  `checker8/check.py` and `checker8/report.py`'s `matrix()`, `verify.sh`, T-12b's planted rows (the swap's
  `host/verify_planted.py` and `docs/verify-planted.txt`, in `docs/evidence/T-12b/swap/patches/`), and how block L's
  L1 copy is judged (`docs/evidence/T-12c/swap_identity.sh` section 2).

## Probe (before any code; checker8 at 589f417, `build/t13a/probe/`, not committed)
- L1's committed copy `docs/evidence/T-12b/block-l/l1/lab-20261212T170149Z/` holds `serial-log.txt`, not
  `serial.log`; copied under its own folder name with `serial-log.txt` as `serial.log` (as `swap_identity.sh` does),
  `checker8/check.py matrix ... --rows C1,...,C9,I1,I2` exits 0; FAIL cells only in C3 (K1, K2), C7 (K1, K2), I1 (K4),
  I2 (K4). The same copy under another folder name is refused by the run gate ("not found or not a ... run").
- `matrix-ai-patch-1-20261117T224649Z` and `-2-20261117T225154Z`, rows M1-M5: exit 0 each. In the serial logs,
  patch-2's every simd section has a `CLIENT ... device=log access=w` line of the controller's pid (the runner's
  `SPAWN controller_pid`), patch-1's none; SUMMARY `log=` 0 in patch-1, 87-696 in patch-2.
- The checker's run gate child (`sys.executable -I`, no `-B`) wrote `host/__pycache__` into the checkout during the
  probe (T-04c's lesson); removed (five `.pyc` files of 12:53:05-06, the probe's). `grade` and `diff` start the
  checker through a two-line `-B` wrapper in a temporary folder, as `verify.sh` does, and a test hashes the tree.

## Design
`./brakepoint` is a short bash entry: `exec python3 -I -B <its folder>/cli/brakepoint.py "$@"`. `cli/brakepoint.py`
is Python 3, standard library only. Neither is under LAB_PATHS (`host/freeze_check.py`), and it changes no record:
the checker writes only into the output folder or a temporary folder.

**The checker it runs.** One constant, `CHECKER`: `checker8/check.py` until the merge, `checker/check.py` after it
(step 6; the swapped checker is the frozen one). Always `matrix RUN --rows ... --out <temp>/checker`, with an
environment of PATH, HOME, LANG and TMPDIR only (no GIT_* names, R43), stdin `/dev/null`, a time limit, and the
interpreter wrapper above. The checker's own cells are read from its `matrix.json` and shown as written: `PASS`,
`FAIL`, `INCONCLUSIVE`, or "does not apply" where its verdict is null (T-04c's lesson: by the null verdict, never a
falsy `applies`).

**A committed copy** (a run folder with `serial-log.txt` and no `serial.log`) is copied whole into the temporary
folder under its own name with `serial-log.txt` as `serial.log`, every other file byte for byte (as step 16 and
`swap_identity.sh` do); the summary says so. A folder with both or neither is given to the checker as it is.

**Rows.** `--rows R1,R2,...` as the checker takes them; without it, every `simd.<row>` section of the serial log,
in the log's order (so nothing is left out of a gate without a word; rows the checker cannot judge are its
INCONCLUSIVE cells).

**`grade <run> [--rows ...] [--out DIR]`** (scope 2). DIR (default `build/brakepoint/<run name>` under the
repository) gets `junit.xml`, `summary.md` and the checker's own files in `checker/` (its `matrix.json`, `matrix.md`
and row reports, unchanged). DIR may not be the run folder or inside it. JUnit: one `testsuite` for the run, one
`testcase` per row and rule (`classname` the row, `name` `K1 No contact` etc., from the checker's matrix.md header);
FAIL is `<failure>`, "does not apply" is `<skipped>`, INCONCLUSIVE is `<error type="INCONCLUSIVE">` (it is neither a
failure, which the card keeps for FAIL cells, nor skipped); each case's message is the checker's cell. The summary:
the checker's name, its sha256 list and the run's, every cell in a table, the run gate's lines, then one sentence
naming why the exit code is what it is, and the line that the exit code is a gate for CI, never a verdict of its
own. Exit (R180; card scope 2), first match wins:
- 3: the checker exits 3 (a record's sha256 does not match its claim, or the checker failed on a row), any other
  exit than 0, cannot be started, runs past its time limit, writes no readable `matrix.json`, or its rows are not
  the rows asked for, or a cell is not one of the four forms; `brakepoint`'s own bad arguments are 3 too ("cannot
  run"), never 2, which would read as INCONCLUSIVE;
- 1: any applying cell is FAIL;
- 2: any applying cell is INCONCLUSIVE, or no cell applies at all (nothing was judged: see note N-2);
- 0: every applying cell is PASS.

**`diff <run A> <run B> [--rows ...]`** (scope 3). Runs the checker on both (as `grade` does, into temporary
folders) and prints Markdown: per row, each rule's cell of A beside B's, both as the checker wrote them, with
"same" or "differs" (a comparison of two texts, not a verdict); then the row's device-use facts from each run's
serial log, beside each other, each named with the record line it comes from (`docs/trace-format.md`): the
controller's pid (`runner.<row>`'s SPAWN line); whether that pid opened the log device and the motor for writing
(`CLIENT` lines of that pid; "not recorded" when the row has no SPAWN line or no CLIENT line at all, as the sim
profile writes none); SUMMARY's `accept` and `log` counts (motor and log writes accepted); the number of DENIED and
REJECT lines (refusals). Without `--rows`: the rows of A's serial log, then B's rows A lacks. Exit 0 when both runs
were judged (whatever the cells), 3 when the checker could not judge either one as above (the diff is still printed
when both have a `matrix.json`). The output says the facts are facts from the records, never verdicts (R376 item 3).

**`verify [args]`** (scope 4): runs `./verify.sh` with the same arguments, stdin and environment unchanged, and
exits with its exit code.

## Steps (one commit each; each with the lists search, `index_matches_tree=YES`, the fast set, then suite-par)
1. This plan, `next-B1.txt`, the per-commit tools (`suite_par.sh`, `index_check.py`, `suite_summary.py`: T-12c's
   with T-13a's paths, and `-e .git` in `suite_par.sh`, note N-1).
2. `grade`: tests first in `docs/evidence/T-13a/tools/test_t13a_grade.py` (a stand-in checker for each exit branch,
   and the real checker on the L1 copy and the planted copies), run red with no `cli/brakepoint.py` (record
   `red/grade.txt`), then `./brakepoint`, `cli/brakepoint.py` with `grade`, green (`green/grade.txt`).
3. `diff`: the same, `test_t13a_diff.py`, red then green (the AI-patch pair and stand-ins).
4. `verify`: the same, `test_t13a_verify.py`, red then green (a stand-in `verify.sh` for exits 0, 1, 2, 3; the real
   one with `--help` and an unknown argument).
5. A4's mutants (`mutants.py`: one per exit-code branch of `grade`, and one each for `diff` and `verify`; each
   caught means its named test fails on the mutant and passes on the code) and the README "Commands" draft
   (`commands.md`).
6. When the owner says T-12c's swap commit exists: merge plant-2d into `extras` (a merge commit), `CHECKER` =
   `checker/check.py` (red: the test that pins it, then green), A1-A3 against the swapped `checker/` (`acceptance.sh`,
   its output in `acceptance.txt`), A5, the close suite `make host-test`, `report.md`; one commit.

**A5's base.** After the merge, `589f417..HEAD` holds the swap's own changes under LAB_PATHS. A5 is therefore
`git diff --name-only <plant-2d's commit merged>..HEAD` (this card's changes only) and, to show the merge brought in
nothing of this card's, `git diff --name-only 589f417..<extras before the merge>`; both must name nothing under
LAB_PATHS. If the merge has a conflict, that is a stop.

**A2's planted copies** are made in the temporary folder as `docs/verify-planted.txt` (in the swap) names them, from
`docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z`: edit = byte 1283 of serial.log, 0x32 to 0x30; cut =
simd.M3's TRACE 350 through its SUMMARY removed, END kept. Before the swap by this card's own few lines; after it,
`acceptance.sh` also makes each with the swap's `host/verify_planted.py plant` and checks the two files' sha256 are
equal.

## Readings taken (notes for the lead; none changes a rule, threshold, record or verdict)
- **N-1.** In this worktree `.git` is a file, so the copied `suite_par.sh`'s root check is `-e .git`.
- **N-2. No applying cell is exit 2, not 0.** The card's "0 when every applying cell is PASS" holds vacuously when
  no cell applies; a gate that opens with nothing judged would pass missing evidence, so `grade` exits 2 there and
  its sentence says so. Stricter than the card's words (CLAUDE.md allows only stricter).
- **N-3. INCONCLUSIVE in JUnit is `<error>`.** A1 asks that the failures are exactly the FAIL cells and the card makes
  "does not apply" the skipped cases; JUnit's third non-pass form is `error`, so CI tools count it as not passed.
- **N-4. Bad arguments exit 3** (cannot run), never 2 (which would read as INCONCLUSIVE); argparse's own 2 is
  replaced for `grade` and `diff`. `verify` passes `verify.sh`'s codes on unchanged (its 2 is its own bad arguments).
- **N-5. The checker's exit 3 wins over a FAIL cell**: the checker says it is broken on some row or the run is
  tampered with, so its other cells are not a gate's input.
- **N-6. Default rows** are every simd section of the serial log (more INCONCLUSIVE cells than a hand-picked list:
  L1's C7-replay and L1-L3 are INCONCLUSIVE under checker8). A1 names the rows `swap_identity.sh` names.
