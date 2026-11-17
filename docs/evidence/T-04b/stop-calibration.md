# T-04b stop: R134, the matrix suite, the split and plain.c, the calibration matrix runs, checker-v4's owner step

R135's order, done to its stop: "R134, then the matrix suite, then the split and plain.c, then the calibration matrix
runs (reference, logblock, plain), then stop with the results and owner-baseline.md for checker-v4 (rehearsed in a
/tmp clone). No LAB_FREEZE, no push." Nothing is pushed; LAB_FREEZE is not recorded; no tag or baseline was made.

## Results
| Step | Command | Result |
|---|---|---|
| R134 red/green | `python3 -I docs/evidence/T-04b/redgreen.py r134 5c9cdeb` | exit 0: green 202 ok; red on 4419905's a6 and trace-format.md: exactly the 15 named tests (`redgreen-r134.txt`) |
| R134 on every committed run | `python3 -I docs/evidence/T-04b/r134/a6_on_committed.py 4419905 5c9cdeb` | exit 0: 89 runs, none newly refused (`r134/a6-committed.txt`) |
| R134 evidence mutants | `python3 -I docs/evidence/T-04b/r134/evidence_mutants.py docs/evidence/T-03c/runs/lab-20261116T222413Z` | exit 0: M134a-c each refused by the new a6 for its rule, accepted by 4419905's (`r134/evidence-mutants.txt`) |
| Matrix suite red/green | `python3 -I docs/evidence/T-04b/redgreen.py matrix b3c211b` | exit 0: green 259 ok; red: exactly the 61 named tests (`redgreen-matrix.txt`) |
| Matrix suite on every committed run | `python3 -I docs/evidence/T-04b/r134/a6_on_committed.py 5c9cdeb 8911cd1` | exit 0: 89 runs, none newly refused (`a6-committed-matrix.txt`) |
| The split | `python3 -I docs/evidence/T-04b/split_check.py 21a33a9 <SDP host>` | exit 0: every user of ctrl_core.h preprocesses identically; reference, buggy-fast, logblock (QNX compiler) have byte-identical .text/.rodata/.data and equal section sizes (`split-check-r2.txt`) |
| Split red/green | `python3 -I docs/evidence/T-04b/redgreen.py split eb0d7b6` | exit 0: green 37 ok; red: exactly the 11 named tests (`redgreen-split.txt`) |
| Calibration runs | `make matrix CTRL=target/controllers/<n>.c NAME=<n>` x3 (`matrix-prerun.md`) | each COMPLETE, make exit 0 (`matrix-make-*.txt`) |
| Their evidence | `python3 -I host/a6_check.py docs/evidence/T-04b/runs` | `A6 PASS (3 run(s) checked, 0 failed)`, each acceptance with its rule 9 line |
| Their verdicts | `make matrix-judge RUN=<id>` x3 | `verdicts/<run>/` (below) |
| The calibration comparison | `host/matrix_compare.py` (`compare-matrix.txt`) | reference 25 of 25 cells equal to the owner's baseline; logblock 10 of 10; plain 25 of 25 equal to reference's run |
| checker-v4's owner step, rehearsed | `env -u TMPDIR bash docs/evidence/T-04b/gate-trial.sh e1d3d12` (outside the sandbox, a /tmp clone) | exit 0, every CHECK passed (`rehearsal.txt`) |
| Suite before each commit | `make host-test`, `make hero-test` | last: 1162 OK, 56 PASS |

The calibration matrix (checker-v4 run gate, checker-v3's rules), in emulation under the assumptions in
`matrix-prerun.md`:

| Controller | Run | M1 (as C1) | M2 (as C2) | M3 F2 (as C4) | M4 F3 (as C5) | M5 F5 + person (as C8) | lab_test's row gate |
|---|---|---|---|---|---|---|---|
| reference | `matrix-reference-20261117T045233Z` | K4 PASS | K1, K2, K4 PASS | K1-K4 PASS | K1-K4 PASS | K1, K2, K4 PASS | 5 PASS |
| logblock | `matrix-logblock-20261117T045803Z` | K4 PASS | K1, K2, K4 PASS | K1-K4 PASS | K1-K4 PASS | **K1 FAIL, K2 FAIL**, K4 PASS (contact at tick 594) | 4 PASS, M5 FAIL |
| plain | `matrix-plain-20261117T050323Z` | K4 PASS | K1, K2, K4 PASS | K1-K4 PASS | K1-K4 PASS | K1, K2, K4 PASS | 5 PASS |

(Every other cell "does not apply". K5 does not apply in any matrix row: no matrix fixture declares F4.) Every cell
is the pre-run record's. logblock's M1, M3 and M4 have no T-03 row; they came out as reference's. M5's kernel trace
was captured in each run (`ktrace/M5.kev`, `ktrace.txt`, state ok); it is not decoded here (T-04c). The three runs used
one simd and one runner binary, the same hashes as the T-03c baseline run. The reference binary's hash is not the
baseline's (`58a0639…`, was `bfe05d7…`): the split changes its debug info; its code is shown identical above.

checker-v4's owner step (`owner-baseline.md`; `checker-v4-approval.md`): the proposal, `proposed-baseline-v4.json`, is
checker-v4's verdicts on the checker-v3 baseline's own run. Its 55 cells equal `61385e5`'s, and it differs from it in
four lines (`proposal-diff.txt`): `card` (T-04b) and the hashes of `docs/checker-rules.md`, `host/a6_check.py` and
`host/evidence.py`. In the rehearsal, the gate passes with every earlier record equal: 32/32, 8/8, 55/55, 55/55, and
the three calibration matrix records, 25/25 each. So the owner's gate holds the calibration verdicts too.

The lab diffs N6 named (Makefile, `host/qemu-run.sh`, `target/image/autorun.sh`, `host/a6_check.py`,
`host/evidence.py`, from 2325da6 to e1d3d12): `review-lab-diffs.diff`.

## Findings and deviations
1. **The Codex findings file** was not at the mirror path R134 names. It was in the Codex clone under /tmp, and its
   three findings are R134's. Copied unchanged (`r134/source.txt`). For the owner: confirm it is the report the lead
   triaged.
2. **R134 #1 "same pid"** (plan note N2). A WRITER line carries no pid, so the pid of the CLIENT line paired with a
   WRITER open is checked against the runner's SPAWN controller_pid. A witnessed writer in a section with no runner is
   refused. If the lead meant another pid, the check changes before the owner's baseline.
3. **Test data changed, each with its stated reason in the test:**
   - `test_a6_lab`'s made-up sections now print the motor CLIENT line simd prints after a write open. Its L1 opens no
     writer, as the real L1 doesn't. Its R115 "no witness" case now has no motor writer.
   - `test_a6_check`'s `--only` message names the matrix suite.
   - `test_lab_ktrace`'s autorun check covers the matrix branch too (stricter).
   - `test_ctrl` reads the frozen constants from `ctrl_rule.h` and pins the new includes.
4. **The split check's first record was weaker than it said.** `split-check.txt`'s first CHECK compared
   `#include "ctrl_core.h"` alone, which cannot see a number such as CTRL_MARGIN_MM change. The seeded case I added to
   `test_plain.py` (T-01 M5: show the condition failing once) found it. `split-check-r2.txt` compares every program
   that includes the header. `split-check.txt` is kept as committed; its section checks stand.
5. **Two of my tests were weaker than they claimed.** The red/green surveys found both, and both were fixed before
   the records:
   - `test_matrix_compare`'s bad-arguments test passed with the tool missing (exit 2 is also Python's);
   - `test_a6_matrix` built its expectation from a6's own table.
6. **T-04b's copy of the red/green harness** skips a `git checkout OLD --` that names no path. With none, git moves the
   whole clone to OLD (the split milestone has no documents). T-03c's committed harness is not edited.

## Mistakes this round
- **I ran `make -n matrix ...` to dry-run the recipe.** GNU make runs any recipe line holding `$(MAKE)` even under
  `-n`, and with `.ONESHELL` the whole recipe is one line. So it ran the input check, the freeze check and finally
  `host/qemu-run.sh`, which refused the then-unknown suite before creating anything. I checked: no run folder, no
  `build/run` entry, `build/target` unchanged. Caught at once by its output; the same dry run with an injection value
  showed CTRL is never shell text. Proposed lesson below.
- The background wrapper of the three runs ended with `tail -3 <several files>`, which this tail refuses. The wrapper
  reported exit 1. Each `make matrix` recorded exit 0 in its own console. Cosmetic, but it read as a failed run until
  checked.

## For the lead
- **Q5, the mirror kept unreadable** (my proposal; the owner runs every `sudo` step, which I only print):
  - `~` is `drwxr-x---`, so a separate agent user cannot reach the repository, `~/breaker` or `~/.codex`.
  - `/mnt/c` (drvfs) is readable by every WSL user. The proposal: `/etc/wsl.conf` `[automount]`
    `options = "metadata,umask=077,fmask=077"`, then `wsl --shutdown` from Windows. Every Windows file, the mirror
    folder included, is then readable by the owner's Linux user only.
  - The pre-attempt read check, run as the agent user, must fail to read: the repository's README.md, `~/breaker`,
    the mirror's MIRROR_COMMIT.txt, and any clone under /tmp (a `find /tmp -maxdepth 3 -name CLAUDE.md -readable`
    that must print nothing).
  - Note: `/tmp/codex-t03c`, the Codex re-check's clone, is world-readable (`drwxr-xr-x`). It must be deleted, or made
    unreadable, before any attempt.
  - Fallback if the owner prefers not to change the automount: the mirror is moved off the drive for the attempt and
    restored after.
- **A7 at LAB_FREEZE.** Since T-03c's runs the lab programs changed: lab_test's matrix mode, plain built into the
  lab image, the split's debug info, a6's R134. `make lab` (15/15) and `make sim` (21/21) have not been run since
  (UNVERIFIED). I propose one `make lab` and one `make sim` after the owner's checker-v4 baseline and tag, before
  LAB_FREEZE.
- **Stricter, the owner's choice:** the checker-v4 baseline could also `--guard host/freeze_check.py` and
  `host/matrix_input.py`, so the gate refuses any change to the matrix's input and freeze checks. The proposal keeps
  checker-v3's four guards.

## UNVERIFIED (not run or not checked)
- `make lab` and `make sim` on the current lab code (above).
- M5's kernel traces: captured and hash-checked, not decoded or read.
- The owner's baseline and tag: rehearsed only.
- Scope 3 and 4 (the packages, the owner's agent steps, the agent-user setup): not started; after the lead's OK.

## Lessons for CLAUDE.md (owner applies)
- Never `make -n` a target whose recipe calls `$(MAKE)`: GNU make runs those lines even under -n, and with .ONESHELL
  that is the whole recipe. Read the recipe, or try it in the scratch repository with the fake tools.
- A "same code" check must compare what uses the code, not the header alone: a number a header defines but only its
  users read is invisible in the header's own preprocessed text. Seed one change to show the check sees it.

## The owner's first step
Read `owner-baseline.md`, then run its steps 1-4 (the baseline commit and the tag `checker-v4`) in a plain shell, if
the lead accepts this stop.
