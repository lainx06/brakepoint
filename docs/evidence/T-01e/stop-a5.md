# T-01e stop before A5: the fixes committed (58579bd), green, A3, A4, A6, the A5 trial, and the owner's A5 commands

Card `docs/tasks/T-01e.md` (R280, R281; plan accepted by R282; stop accepted by R283). NEXT 27 (next.sh: number 27,
sha256 `054e910e95a4eea63751d1af2e30e0e7f49882ca0ce84bf79e6ff7979d1b9f5c`, print 1 of 12 on 2026-11-25).
Builder: Opus 5.5 (`claude-opus-5-5`); effort xhigh per NEXT 27 (not readable from inside the session: UNVERIFIED).
A fresh session; **compaction: none**. Start commit **f3b2e38**; red **d9c30b7**; stop-fix evidence **dc868b1**; R283
**7d53f5a** (the lead's); fixes **58579bd**; this file's commit holds evidence only. Nothing is pushed. No QEMU, no
network. Every probe, test and suite run here ran with an environment built for it (`env -i` plus named variables:
PATH, HOME, LC_ALL, TMPDIR, and the test's own; R282 condition 3); no command printed the environment.

**NEXT 27's environment check did not print nothing.** `env | cut -d= -f1 | grep MODEL_API_KEY` printed
`MODEL_API_KEY` (grep exit 0). Checked without printing the value: `[ -n "${MODEL_API_KEY+x}" ]` says set,
`[ -n "${MODEL_API_KEY:-}" ]` says empty. So the name is in the session's environment with an empty value; where it
comes from (a shell profile, or the sandbox clearing it) is UNVERIFIED. I asked the owner before starting; the owner
chose "proceed, record it". No probe or test got the name (each ran under `env -i`).

## 1. Results (the command of each is in section 7; every output is in this folder)
| Step | Exit | Result |
|---|---|---|
| Red of the two new tests, clean clone of f3b2e38 (`redgreen.sh red-q-f3b2e38 ...`) | 1 | **NR FAIL** in both cases (stdin a socket; SSH_CLIENT set, stdin /dev/null): `make target` exit 0, 2 lines from a startup file, the first `/etc/bash.bashrc: line 7: PS1: unbound variable`, the home `.bashrc` marker not made. **B2s ok** (a control). The other 23 tests of the two files: the same result and the same failure lines as in the committed `red-f3b2e38.txt`, 23 of 23 (`red_compare.py` → `red-q-compare.txt`, exit 0) |
| Suite on the fix tree (a clone of 7d53f5a holding the 9 files as one scratch commit, tree `848a4498…` = 58579bd's) | 0 | host-test **1527 run, OK** (1525 + B2s + NR), tools 56/35/31/62/42/7 inside it; hero-test **56, OK**; 0 failure blocks; P01c-W1 not seen (`suite-58579bd.txt`) |
| A2 green, clean clone of 58579bd (`redgreen.sh green-58579bd ...`, 8 files, each "as committed at 58579bd") | 0 | **120 of 120 ok** = unittest's Ran totals (11 + 14 + 16 + 30 + 13 + 16 + 20): all 41 T-01e tests (the 39 of d9c30b7, B2s, NR), and test_git_guard, test_ktrace_decode, test_sim_image, test_t01d_units, which hold the 14 changed tests |
| B2s on two mutants of src_stamp.py, in a clone (`b2s_mutant.sh 58579bd`) | 0 | ok as committed; **m1** (`elif entry[1] != sha:` → `elif False:`, the DIFF branch never taken) and **m2** (`bad += verdict != "ok"` → `bad += verdict not in ("ok", "DIFF")`) each FAIL with `B2s: src_stamp.py staged did not count the changed copy once`, the test run each time (`Ran 1 test`) |
| A3 (`a3.sh 58579bd`) | 0 | the M test prints the 7 inputs (PROFILE 68, MUTANT 79, SECPOL_MODE 109, CTRL 589, NAME 590, RUN 693, RUN_DIR 694); with `SEEDED := x` appended to the clone's Makefile: `M: 8 names without override, not the seven inputs: SEEDED`; `A3 PASS` |
| A4 (`host/freeze_check.py . T-01e`, the tree at 58579bd, 0 tracked changes) | 0 | `checker_v7_changed_files=0` (`a4-58579bd.txt`) |
| A6 (`T-01d/a6_listing.sh f836571 d9c30b7 dc868b1 58579bd`) | 0 | `A6 PASS` for each: 12, 19, 22 and 9 files (`a6-listing.txt`). This commit is listed in the report |
| A7, the files (`a7-guarded.txt`) | - | none of 58579bd's 9 files is among the 19 the baseline guards |
| A7 trial: the owner's gate command, in the sandbox, at 58579bd, `B=fbc7860` | 0 | `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)` (`a7-trial.txt`). The owner's own run is still to come |
| The recipes no test runs, with `--norc` (`T-01d/cond3_runs.py`, at 58579bd) | 0 | `make require-qnx`, `features`, `trace`, `secpol` each exit 0, the three run targets reaching the fake runner once; `cond3: PASS` (`cond3-norc.txt`) |
| A5 trial (`a5_trial.py 58579bd 58579bd --overlay`) | 0 | **11 of 11** (`a5-trial.txt`): the six refusals; K4 under the SDP's make 4.4.1 (2 lines); the full run with a copy of the SDP's make and the SDP's `MAKEFLAGS=-I…`: every command exit 0, `a5=FAIL` with **A5.4 the only FAIL**, as designed (the fake traceprinter is not the real one: package `com.example.scratch.sdp 1.0.0`); `a5_check.py --traceprinter <the fake's package and SHA-256>` on the same output: `a5=PASS`. 24 programs, 24 stamp lines equal, sections EQUAL 24 of 24, deploy's stamp `make_source=sdp …` with green's make_sha256 |

## 2. R283, as done
- **Q1, the 14 test changes:** applied with `git apply --include=<file>` from the committed `fix-proposal.diff` for
  `test_git_guard.py`, `test_ktrace_decode.py` and `test_sim_image.py`. `fix-vs-proposal.txt` compares 58579bd's
  files with the proposal clone's (c65cd5b, `cmp`): those three, `test_t01d_units.py` and `host/build_tools.py` are
  equal; `Makefile` and `docs/build-chain.md` differ by exactly this round's `--norc` lines and R283's sentences
  (the diff is in the record).
- **Q1's condition (src_stamp.py staged's DIFF count stays exercised):** the existing direct runs, named:
  `test_git_guard.TestBlobs.test_staged_and_tracked` (a changed README gives `README README DIFF`, but in a count of 3
  with a MISSING and a NOT_IN_HEAD line) and `test_git_guard.TestReplaceRefs.test_tree_tracked_and_staged_see_the_edit`
  (a DIFF line, no count). Neither counts one changed copy alone, so a unit test was added: **B2s**
  (`tests/host/test_t01e_units.py`, a minimal_env scratch repository). It runs the scratch copy of `src_stamp.py staged`
  as make image does (from `build/image`, pairs `stage/autorun.sh=target/image/autorun.sh` and
  `stage/hello.c=target/hello/hello.c`): both ok and `stage_blob_mismatches=0`; then the staged copy of autorun.sh
  gets `echo hidden` (the hidden-edit row's text) and the output must be exactly the DIFF line, the ok line and
  `stage_blob_mismatches=1`, while `src_stamp.py tracked` gives `tracked_blob_mismatches=0` (the repository's file is
  unchanged, which B2's check does not see). It passes on f3b2e38 and on 58579bd, and fails on both mutants (section 1).
  `host/src_stamp.py` is unchanged (`git diff --quiet f3b2e38 58579bd -- host/src_stamp.py`: exit 0).
  `docs/build-chain.md` scope 2: "An edit made before `make image` is now refused there first; the staged-file count
  (`stage_blob_mismatches`) stays as a second check, on the copies after staging (R283 Q1)."
- **Q2:** nothing to do before the report; the report names which tests each fork wrote and that the session read them.
- **Q3, `--norc`:** `override .SHELLFLAGS := --norc -p -euo pipefail -c`, with a comment giving the reason and the
  order. Test **NR** (`tests/host/test_t01e_build_chain.py`): HOME holds a `.bashrc` that makes a marker and prints a
  line; `make target` runs with stdin one end of a socket pair, then with `SSH_CLIENT` set and stdin /dev/null; it
  passes when make exits 0, no output line names a bashrc or holds the marker line, and no marker was made. Red on
  f3b2e38 (the old flags), green on 58579bd. `docs/build-chain.md` gains one bullet ("Startup files (R283 Q3)").
  The bash order: `norc-probe.txt` shows `-p --norc …` and `-p -euo pipefail --norc -c` refused (`/bin/bash: --:
  invalid option`, exit 2 and 1); `--norc` first runs.
- **Q4:** this order: fix commit (after its suite, read, committed by path in a separate step, `git write-tree` equal
  to the suite clone's tree), green on its clean clone, A3, A4, A6, the A5 trial, this file.

## 3. The startup-file facts (`norc_probe.sh` → `norc-probe.txt`; each case under env -i, HOME a scratch folder)
With f3b2e38's flags (`-p -euo pipefail -c`), bash 5.2.21:
- stdin a socket: SHLVL unset or `0` → `/etc/bash.bashrc` runs (its line 7 fails under `-u`, which ends the startup
  files here, so the home `.bashrc` never ran); `SHLVL=1` → no startup file.
- stdin /dev/null with `SSH_CLIENT` or `SSH2_CLIENT` set → `/etc/bash.bashrc` runs. This trigger is new in this round
  (bashrc-probe.txt had only the socket); that Debian builds bash to read the startup file when SSH_CLIENT is set is
  the likely cause (UNVERIFIED: not read in bash's source).
With `--norc -p -euo pipefail -c`: neither case runs a startup file. A bash that a recipe starts inherits `SHLVL=1` or
more from the recipe's bash, so it does not take this path; the Makefile starts no `bash -c` with an emptied
environment (`grep -n 'env -i\|bash -c\|$(SHELL)\|sh -c' Makefile`: no line). Host scripts that recipes call were not
checked one by one (UNVERIFIED).
**Correction of stop-fix.md section 5:** it said the socket case needs "SHLVL unset or below 2"; only unset and 2 had
been run. Measured now: unset and 0 trigger it, 1 does not.

## 4. A5: the owner's commands (the Ubuntu terminal app, not VS Code's terminal; the repository root; at this commit)
```
git status --porcelain
. ~/qnx800/qnxsdp-env.sh
bash docs/evidence/T-01e/a5.sh 58579bd
```
- The first line must print nothing (a5.sh refuses a tree that is not clean, and `build/t01e/a5/` must not exist).
- a5.sh makes two local clones under `build/t01e/a5/` (start/ at f3b2e38, green/ at 58579bd), runs `make target` in
  start/, and in green/ `make target`, `make image PROFILE=none`, `make image PROFILE=trace`, `make deploy
  PROFILE=none`, stdin /dev/null; it compares each program's `.text`, `.rodata` and `.data` with T-01c's
  `a2_sections.sh` and the SDP's `ntox86_64-objcopy`. No QEMU, no network; it writes under `build/t01e/a5/` only.
- **Expected last lines:** `A5.1 PASS` to `A5.7 PASS`, then `a5=PASS`, exit 0. A5.4 needs the real traceprinter:
  `traceprinter_package=com.qnx.qnx800.target.microkernel.tools 0.1.0.00132T202605281115L`, `traceprinter_sha256=
  b0da37a44041f4d8ba14bb542367d4449baa63726412ff67724434b5a93cc7a6` and one `stage/bin/traceprinter` line with that
  hash (plan facts F2, F3).
- Then tell the builder; the builder copies `build/t01e/a5/` (not `start/`, `green/`) into `docs/evidence/T-01e/a5/`,
  with the home folder as `~`, for the report.
- **A7** (the same terminal, any time after the A5 run, at this commit), WORKFLOW's gate command with `B=fbc7860`:
  ```
  B=fbc7860; D=$(mktemp -d)
  git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"
  python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"
  ```
  Expected: `baseline gate: PASS (...)` and `exit=0`, as in the sandbox trial (`a7-trial.txt`).

What A5.7 shows and does not: deploy and its two sub-makes run under the SDP's make, and the stamp the sub-make wrote
names the same make as green's own `make target`. In the owner's environment the SDP's make is also the first `make`
on PATH (T-01d's A5 record, `docs/evidence/T-01d/a5/a5.txt` line 3: `make on PATH: ~/qnx800/host/linux/x86_64/usr/bin/
make, GNU Make 4.4.1`), so a sub-make looked up by name (f3b2e38's form) would have been the same file: A5.7 does not tell the fix
from the start commit. B1, B1r, B1s and B1p (a planted make, in the suite and the green run) do.

## 5. Deviations from the plan and R283, named
- Two tests that plan section 2 did not list: **B2s** (R283 Q1's second option) and **NR** (R283 Q3). Both are in
  58579bd with their tags first in each message; NR's red is on f3b2e38; B2s is a control shown failing on mutants.
- New scripts: `norc_probe.sh` (the facts of section 3), `b2s_mutant.sh`, and T-01d's `a3.sh` copied with T-01e's paths.
  `a6_listing.sh` is T-01d's committed one, run as it is (not copied). The A5 scripts are T-01d's with T-01e's steps
  (plan section 5, Q10): `a5.sh` lists names with `compgen -e` and writes the home folder as `~` by a `python3 -I`
  step that gets HOME as data; `a5_check.py` gains A5.4 (the trace image) and A5.7 (deploy) and a
  `--traceprinter PACKAGE SHA256` option for the trial only; `a5_trial.py` builds its environment (R282 condition 3).
- T-01d's `cond3_runs.py` run again at 58579bd for the `--norc` change (not asked; read-only on the tree).

## 6. Mistakes this round
- stop-fix.md section 5's SHLVL statement was wider than what had been measured (section 3).
- While writing this file I first planned to say T-01d's `cond3_runs.py` "would now be refused" by T-01e's checks,
  without having run it. Run, it passed (`cond3-norc.txt`); the sentence was not written.

## 7. Commands (from the repository root; outputs in this folder unless named)
- Red: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C bash docs/evidence/T-01e/redgreen.sh red-q-f3b2e38 f3b2e38
  tests/host/scratch_repo.py tests/host/test_t01e_units.py tests/host/test_t01e_build_chain.py` →
  `red-q-f3b2e38.txt`, `red-q-f3b2e38-run.txt` (before the Makefile change; the three files copied in from the tree
  then, their SHA-256 in the record's header). Then `env -i PATH=/usr/bin:/bin LC_ALL=C python3 -I -B
  docs/evidence/T-01e/red_compare.py docs/evidence/T-01e/red-f3b2e38.txt docs/evidence/T-01e/red-q-f3b2e38.txt` →
  `red-q-compare.txt`.
- The fix against the proposal: `cmp <(git show 58579bd:<f>) build/t01e/proposal-tree/<f>` for 7 files, `diff -U0`
  for the two that differ → `fix-vs-proposal.txt` (the command lines are its header).
- Fix suite: `bash build/t01e/suite.sh <clone> <out>` → `suite-58579bd.txt`, `suite-58579bd-host.txt`,
  `suite-58579bd-hero.txt`.
- Green: `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C bash docs/evidence/T-01e/redgreen.sh green-58579bd 58579bd
  tests/host/scratch_repo.py tests/host/test_t01e_units.py tests/host/test_t01e_build_chain.py
  tests/host/test_t01e_paste_sdp.py tests/host/test_git_guard.py tests/host/test_ktrace_decode.py
  tests/host/test_sim_image.py tests/host/test_t01d_units.py` → `green-58579bd.txt`, `green-58579bd-run.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C bash docs/evidence/T-01e/b2s_mutant.sh 58579bd` → `b2s-mutant.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmp> bash docs/evidence/T-01e/a3.sh 58579bd` → `a3.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C python3 -I -B host/freeze_check.py . T-01e` → `a4-58579bd.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C bash docs/evidence/T-01d/a6_listing.sh f836571 d9c30b7 dc868b1
  58579bd` → `a6-listing.txt`.
- A7 files: a `python3 -I` reading of `tests/baseline/verdicts.json`'s `guarded` key against `git show --name-only
  58579bd` → `a7-guarded.txt`. A7 trial: section 4's three lines with `python3` under `env -i` → `a7-trial.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<scratch home> LC_ALL=C TMPDIR=<tmp> python3 -I -B docs/evidence/T-01d/cond3_runs.py`
  → `cond3-norc.txt`.
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C TMPDIR=<tmp> python3 -I -B docs/evidence/T-01e/a5_trial.py 58579bd
  58579bd --overlay` → `a5-trial.txt` (this checkout's a5.sh and a5_check.py, as committed here, overlaid as a
  scratch commit: SHA-256 `cc1c4d45…` and `a8b0385d…` in the record's header line).
- `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C bash docs/evidence/T-01e/norc_probe.sh` → `norc-probe.txt`.

## 8. UNVERIFIED
- Everything on the real SDP (A5, the owner's); the owner's A7; the effort setting; where the empty MODEL_API_KEY name
  comes from; the cause of the SSH_CLIENT trigger; host scripts' own bash children; startup files on other machines;
  the real qcc with a space in the checkout path (as in stop-fix.md).

## 9. Files in this commit (docs/evidence/T-01e/)
`stop-a5.md`; `norc_probe.sh`, `norc-probe.txt`; `red-q-f3b2e38.txt`, `red-q-f3b2e38-run.txt`; `red_compare.py`,
`red-q-compare.txt`; `fix-vs-proposal.txt`; `suite-58579bd.txt`,
`suite-58579bd-host.txt`, `suite-58579bd-hero.txt`; `green-58579bd.txt`, `green-58579bd-run.txt`; `b2s_mutant.sh`,
`b2s-mutant.txt`; `a3.sh`, `a3.txt`; `a4-58579bd.txt`; `a6-listing.txt`; `a7-guarded.txt`, `a7-trial.txt`;
`cond3-norc.txt`; `a5.sh`, `a5_check.py`, `a5_trial.py`, `a5-trial.txt`; and this commit's own suite,
`suite-stop-a5.txt` with `suite-stop-a5-host.txt` and `suite-stop-a5-hero.txt` (run on a clone holding the other
files as one scratch commit, written after it ran). In every record the clone's path is `<clone>`, scratch folders
`<tmp>`, the sandbox's TMPDIR `<tmpdir>`, this checkout `<repo>`, the home folder `~`, the trial's home `<trial-home>`.
