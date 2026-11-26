# T-01f stop before A5: the fixes committed (42fcef2), green, A3, A4, A6, R285's five on their mutants, the A5 trial, and the owner's A5 and A7 commands

Card `docs/tasks/T-01f.md` (R287; plan accepted by R288 at d668e67; stop accepted by R289). NEXT 31 (next.sh: number
31, sha256 `ed88ef6b708ff4e874429a31ce1e9ce829ea881c32d1202094d4b7a08d9513f9`, print 1 of 12 on 2026-11-26).
Builder: Opus 5.5 (`claude-opus-5-5`); effort xhigh per NEXT 31 (not readable from inside the session: UNVERIFIED).
A fresh session, started from `~/crashlab-resume.md` and ddc9ea4; **compaction: none** when this file was written.
Start commit **214db3d**; plan **48d8ac3**; R288 **d668e67**; red **a5b893a**; stop-fix **ddc9ea4**; R289 **5de3ba3**
and **9bfae94** (the lead's); fixes **42fcef2**; this file's commit holds evidence only. Nothing is pushed. No QEMU, no
network. Every probe, test and suite run here ran with an environment built for it (`env -i` plus named variables:
PATH, HOME, LC_ALL, TMPDIR, and the test's own); no command printed the environment.

## 0. The owner's check before any `!` or A5 step (the Ubuntu terminal app, repository root)
`! tools/loop/handoff.sh` sources `tools/loop/common.sh`, now committed at 42fcef2 with R288's bytes. Before it:
```
sha256sum tools/loop/common.sh tools/loop/review.sh
```
must print exactly (R288's approved bytes, plan 1.3):
```
50ead59efc50e09405aab1f72d015eacf68c6d21ae7fe0ebdd0b2358f6609a94  tools/loop/common.sh
d4fc150be45798c426369affebad8d1663d0053aec13f13c9defbf877a742a05  tools/loop/review.sh
```
The builder's sandbox printed these two lines for the working tree and for 42fcef2's blobs (`fix-check-42fcef2.txt`).
If either differs, do not type the `!`; tell the lead.

## 1. Results (the command of each is in section 6; every output is in this folder)
| Step | Exit | Result |
|---|---|---|
| NEXT 31 step 1: the nine working-tree files against `fix-proposal.diff` | 0 | a5b893a's nine files with `patch -p1 -i fix-proposal.diff` (exit 0) are byte-equal (`cmp`) to the tree's nine; `git diff --name-only HEAD` listed exactly the nine; HEAD's copies were a5b893a's; the two loop hashes the approved ones: `step1=PASS` (`fix-check-42fcef2.txt`, part 1) |
| The suite before the fix commit (the real tree: HEAD 9bfae94 and the nine files; untracked: `mutants.py`) | 0 | host-test **1560 run, PASS**, its seven tools folders PASS (56, 35, 31, 62, 3, 42, 7); hero-test **56 PASS**; 0 failure blocks; P01c-W1 not seen (`suite-42fcef2.txt`) |
| The fix commit 42fcef2 | - | `git show --name-only`: exactly the nine files of `fix-proposal.diff`; each blob `cmp`-equal to the patched copy; `git diff --quiet 9bfae94 42fcef2` over every other path: exit 0; common.sh and review.sh blobs: the approved SHA-256 (`fix-check-42fcef2.txt`, part 2) |
| A2 green, clean clone of 42fcef2 (`redgreen.sh green-42fcef2`, 9 files, each "as committed at 42fcef2") | 0 | **119 of 119 ok** = unittest's Ran totals (15 + 10 + 7 + 3 + 5 + 37 + 14 + 16 + 12): the four T-01f test files, the T-01d and T-01e files the red commit changed, and test_t01e_units.py (R289 Q1's E2u change); tmp files left: 0 (`green-42fcef2.txt`, `green-42fcef2-run.txt`) |
| A3 (`a3.sh 42fcef2`) | 0 | the M test prints the 7 inputs (PROFILE 93, MUTANT 104, SECPOL_MODE 134, CTRL 618, NAME 619, RUN 724, RUN_DIR 725; the parse-time block moved them down); with `SEEDED := x` appended to the clone's Makefile: `M: 8 names without override, not the seven inputs: SEEDED`; `A3 PASS` (`a3.txt`) |
| A4 (`host/freeze_check.py . T-01f`, the tree at 42fcef2, 0 tracked changes) | 0 | `checker_v7_changed_files=0` (`a4-42fcef2.txt`) |
| A6 (`T-01d/a6_listing.sh 48d8ac3 a5b893a ddc9ea4 42fcef2`) | 0 | `A6 PASS` for each: 11, 20, 16 and 9 files (`a6-listing.txt`). This commit is listed in the report |
| A6, baseline-guarded files (`a6_guarded.py`, the same four commits) | 0 | none of their files is among the 19 `guarded` keys of `tests/baseline/verdicts.json` at fbc7860 (`a6-guarded.txt`) |
| A7 trial: the owner's gate command, in the sandbox, at 42fcef2, `B=fbc7860` | 0 | `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)` (`a7-trial.txt`). The owner's own run is still to come |
| R285's five on their mutants (`mutants.py 42fcef2`), first try | 1 | `mutants: 1 wrong`: M2's text occurs in 0 places (section 3); M1, M3, M4 as expected (`mutants-try1.txt`) |
| The same, M2's text corrected (section 3) | 0 | **`mutants: 0 wrong`**: each of M1-M4 changes exactly one place; on each, 214db3d's version of each named test passes (`ok`, `ran=1`) and 42fcef2's fails on its exact line (`FAIL`, `ran=1`): B1p (M1), E1 and E1t (M2), KT (M3), E1u (M4); on the clean fix all five pass (`mutants.txt`) |
| A5 trial (`a5_trial.py 42fcef2 42fcef2 --overlay`) | 0 | **11 of 11** (`a5-trial.txt`): the six refusals; K4 under the SDP's make 4.4.1 (2 lines); the full run with a copy of the SDP's make and the SDP's `MAKEFLAGS=-I…`: every command exit 0, `a5=FAIL` with **A5.4 the only FAIL**, as designed (the fake traceprinter, package `com.example.scratch.sdp 1.0.0`); `a5_check.py --traceprinter <the fake's package and SHA-256>` on the same output: `a5=PASS`. 24 programs, sections EQUAL 24 of 24; A5.7 deploy's stamp `make_source=sdp …` with green's make_sha256; **A5.8** both `make -i target` runs exit 2 with the parse-time -i line, stamp unchanged; **A5.9** decode of the committed run, 2 rows, `traceprinter_sha256` the host traceprinter's |
| A5.8 and A5.9 shown failing (`a5check_seeds.py` on the trial's output) | 0 | control `a5=PASS` (A5.1-A5.9 PASS); each of 10 seeds (5 for A5.8, 5 for A5.9: a missing line, file, exit, stamp or SHA-256) changed its file and gave `a5=FAIL` with exactly its condition FAIL: `a5check_seeds: 0 wrong` (`a5check-seeds.txt`) |

## 2. R289, as done
- **Q1 and Q2:** 42fcef2 holds exactly the nine files of `fix-proposal.diff`, byte for byte, the E2u change in
  `tests/host/test_t01e_units.py` and the two tools/loop files as R288 approved them (section 1, `fix-check-42fcef2.txt`).
  The suite ran on the working tree before the commit, as stop-fix's did; its nine files were `cmp`-equal to the
  patched copies just before `git add`, and are 42fcef2's blobs.
- **Compaction:** none in this session so far; the hand-off line says it again.
- R289's text appears twice at the end of `docs/tasks/T-01f.md`: 5de3ba3 and 9bfae94 each add the same 22 lines. Not
  the builder's file; named here only so the lead sees it.

## 3. Notes and deviations (for the lead; nothing here changes a ruled point)
- **mutants.py's M2 text.** Plan 1.6 wrote M2 as the fragment `"is not the target tree of the SDP of QNX_HOST
  (%s/target/qnx, "` with quote marks at both ends. The literal at `host/build_tools.py:283` is `"QNX_TARGET (%s) is not
  the target tree of the SDP of QNX_HOST (%s/target/qnx, both compared "`, so the quoted fragment occurs nowhere, and
  mutants.py's own one-place check refused it (`M2: WRONG`). Corrected to the same text without its two quote marks
  (the substitution plan 1.6 names, unchanged: "is not the target tree of the SDP of" becomes "is refused (mutant M2)
  for"); it occurs once, the mutant still refuses and still says `QNX_TARGET` (the old tests pass). The first try's
  record is kept (`mutants-try1.txt`).
- **a5check_seeds.py** is new and not in the plan: the trial shows A5.8 and A5.9 passing only, so this shows each
  of their conditions failing once (CLAUDE.md, T-01 M5). It changes no check; it plants faults in a scratch copy of the
  trial's output (the trial's `build/t01f/a5-trial/`, left in place by the trial).
- **a3.sh** is T-01e's with T-01f's paths, the clone's path written `<clone>` as data (never sed program text), the
  M test under `env -i`, and its HOME and TMPDIR a `mktemp -d` folder outside the repository (T-04g lesson).
  **a6_guarded.py** adds the part of A6 that T-01d's `a6_listing.sh` does not check (the card's A6 names
  baseline-guarded files); `a6_listing.sh` is T-01d's committed one, run as it is.
- **a5.sh, a5_check.py, a5_trial.py** are T-01e's approved ones with T-01f's start commit and R288 Q9's steps 7 and
  8 (A5.8, A5.9); the trial adds a listed fake host traceprinter for step 8. The trial's full run passes the SDP's own
  `MAKEFLAGS=-I<sdp>/target/qnx/usr/include` through the parse-time block under 4.4.1 (every honest command exit 0).
- The trial ran with a trial HOME, so its scratch `decode.txt` holds the fake traceprinter's path unshortened; it is
  not copied here (only `a5-trial.txt`, with the trial folder written `<trial>`).

## 4. A5 and A7: the owner's commands (after the lead has read this file; the Ubuntu terminal app, not VS Code's terminal; the repository root; at this file's commit)
First section 0's check. Then:
```
git status --porcelain
. ~/qnx800/qnxsdp-env.sh
bash docs/evidence/T-01f/a5.sh 42fcef2
```
- The first line must print nothing (a5.sh refuses a tree that is not clean, and `build/t01f/a5/` must not exist).
- a5.sh makes two local clones under `build/t01f/a5/` (start/ at 214db3d, green/ at 42fcef2), runs `make target` in
  start/, and in green/ `make target`, `make image PROFILE=none`, `make image PROFILE=trace`, `make deploy
  PROFILE=none`, then `make -i target` with the make on PATH (the SDP's 4.4.1) and with `/usr/bin/make` (4.3), then
  `make ktrace-decode RUN_DIR=docs/evidence/T-03b/runs/lab-20261115T163055Z` (a committed traced lab run, rows C6 and
  C7) with the SDP's host traceprinter; stdin /dev/null throughout. It compares each program's `.text`, `.rodata` and
  `.data` with T-01c's `a2_sections.sh` and the SDP's `ntox86_64-objcopy`. No QEMU, no network; it writes under
  `build/t01f/a5/` only.
- **Expected last lines:** `A5.1 PASS` to `A5.9 PASS`, then `a5=PASS`, exit 0. A5.4 needs the real traceprinter:
  `traceprinter_package=com.qnx.qnx800.target.microkernel.tools 0.1.0.00132T202605281115L`, `traceprinter_sha256=
  b0da37a44041f4d8ba14bb542367d4449baa63726412ff67724434b5a93cc7a6` and one `stage/bin/traceprinter` line with that
  hash. A5.8 needs, in each `refuse-*.txt`, the line `Makefile:35: *** refusing: the make flag -i is refused: it passes
  over a refused step and goes on; make stopped while reading the Makefile (T-01f scope 1).  Stop.` and exit 2. A5.9
  needs decode.txt's `traceprinter_sha256` to equal a5.txt's `host_traceprinter_sha256` (the sandbox read the real host
  traceprinter as `dfbda585…`, stop-fix.md section 3; the owner's run records it again).
- Then tell the builder; the builder copies `build/t01f/a5/` (not `start/`, `green/`) into `docs/evidence/T-01f/a5/`,
  with the home folder as `~`, for the report.
- **A7** (the same terminal, any time after the A5 run, at this commit), WORKFLOW's gate command with `B=fbc7860`:
  ```
  B=fbc7860; D=$(mktemp -d)
  git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
  python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"
  ```
  Expected: `baseline gate: PASS (...)` and `exit=0`, as in the sandbox trial (`a7-trial.txt`).

## 5. Mistakes this round
- mutants.py's M2 text was copied from plan 1.6 and never tried against the source before its first run; its own
  one-place check caught it (section 3).
- A `cd docs/evidence/T-01f` inside a scan command moved the shell's working directory for the next command; that
  command named its paths absolutely, so nothing was read or written in the wrong place.

## 6. Commands (repository root, the builder's sandbox, QNX_HOST unset; outputs in this folder unless named)
- Step 1: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C bash --norc build/t01f/n31/step1.sh`, and after the
  commit the `git show 42fcef2:<f> | cmp` and `git diff --quiet` lines named in its part 2 → `fix-check-42fcef2.txt`.
- The suite: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmpdir> timeout --kill-after=60 3000 make
  host-test`, then the same with `timeout --kill-after=30 600 make hero-test` → `suite-42fcef2.txt`,
  `suite-42fcef2-host.txt`, `suite-42fcef2-hero.txt` (the header names HEAD and `git status --porcelain` then).
- The commit: `git add -- <the nine>`, `git diff --cached --name-only` (the nine), then `git commit` in a separate step.
- A2: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmpdir> bash docs/evidence/T-01f/redgreen.sh green-42fcef2
  42fcef2 tests/host/test_t01f_build_chain.py tests/host/test_t01f_units.py tests/host/test_t01f_scrub.py
  docs/evidence/T-01f/tools/test_t01f_loop.py tests/host/test_t01d_makefile.py tests/host/test_t01d_build_inputs.py
  tests/host/test_t01e_build_chain.py tests/host/test_t01e_paste_sdp.py tests/host/test_t01e_units.py` →
  `green-42fcef2.txt`, `green-42fcef2-run.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmpdir> bash docs/evidence/T-01f/a3.sh 42fcef2` → `a3.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C python3 -I -B host/freeze_check.py . T-01f` → `a4-42fcef2.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C bash docs/evidence/T-01d/a6_listing.sh 48d8ac3 a5b893a ddc9ea4
  42fcef2` → `a6-listing.txt`; `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C python3 -I -B
  docs/evidence/T-01f/a6_guarded.py 48d8ac3 a5b893a ddc9ea4 42fcef2` → `a6-guarded.txt`.
- A7 trial: section 4's three lines under `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmpdir>`, the
  sandbox TMPDIR written `<tmpdir>` as data → `a7-trial.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmpdir> python3 -I -B docs/evidence/T-01f/mutants.py 42fcef2`
  → `mutants-try1.txt` (before the M2 correction), `mutants.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmpdir> python3 -I -B docs/evidence/T-01f/a5_trial.py 42fcef2
  42fcef2 --overlay` → `a5-trial.txt` (this checkout's a5.sh and a5_check.py overlaid as a scratch commit: SHA-256
  `d3852dde…` and `0943b5c7…`, in the record's a5.txt header line).
- `env -i PATH=/usr/bin:/bin LC_ALL=C python3 -I -B docs/evidence/T-01f/a5check_seeds.py
  build/t01f/a5-trial/repo/build/t01f/a5` → `a5check-seeds.txt`.
- Each record copied here by a `python3 -I` step that replaces, as data, this checkout's path with `<repo>`, the
  sandbox TMPDIR with `<tmpdir>` and the home folder with `~`; then a scan of every new file for any path under the
  home folders' parent folder, the sandbox's temporary folder, the login name (whole word) and the git e-mail: none found.
- Script SHA-256: `a3.sh` 24ce3a10…, `a5.sh` d3852dde…, `a5_check.py` 0943b5c7…, `a5_trial.py` b0af85e7…,
  `a6_guarded.py` 867c5f92…, `mutants.py` 6c609a3a…, `a5check_seeds.py` c7581805….

## 7. UNVERIFIED
- Everything on the real SDP (A5, the owner's), the real host traceprinter's decode of the two rows, and the owner's
  A7; the effort setting. The A5 trial's fake SDP stands in for the real one in the sandbox only.

## 8. Files in this commit (docs/evidence/T-01f/)
`stop-a5.md`; `fix-check-42fcef2.txt`; `suite-42fcef2.txt`, `suite-42fcef2-host.txt`, `suite-42fcef2-hero.txt`;
`green-42fcef2.txt`, `green-42fcef2-run.txt`; `a3.sh`, `a3.txt`; `a4-42fcef2.txt`; `a6-listing.txt`; `a6_guarded.py`,
`a6-guarded.txt`; `a7-trial.txt`; `mutants.py`, `mutants-try1.txt`, `mutants.txt`; `a5.sh`, `a5_check.py`,
`a5_trial.py`, `a5-trial.txt`; `a5check_seeds.py`, `a5check-seeds.txt`; and this commit's own suite, `suite-stop-a5.txt`
with `suite-stop-a5-host.txt` and `suite-stop-a5-hero.txt` (run on the real tree holding every other file of this
commit, untracked; the result is added below after it was read).

## 9. This commit's suite
Run on the real tree at HEAD 42fcef2 with 23 of this commit's 26 files present and untracked (all but the three
suite-stop-a5 records; its header lists them). `stop-a5.md` changed after the run in two places only: this section,
and one line of section 6 that spelled A5 item 4's path pattern as text and is now reworded (P-01 lesson). The run:
host-test **1560 run, PASS**, its seven tools folders PASS (56, 35, 31, 62, 3, 42, 7); hero-test **56 PASS**; 0 failure blocks; P01c-W1 not seen (`suite-stop-a5.txt`,
`suite-stop-a5-host.txt`, `suite-stop-a5-hero.txt`). Commands as in section 6.
