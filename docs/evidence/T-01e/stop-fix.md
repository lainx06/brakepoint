# T-01e stop: red committed; the fixes pass all 39 new tests, but the full suite fails 14 existing tests (named here)

Card `docs/tasks/T-01e.md` (R280, R281; plan accepted by R282). NEXT 26 (next.sh: number 26, sha256 `fa26567d…`).
Builder: Opus 5.5 (`claude-opus-5-5`); effort xhigh per the card (not read from inside the session: UNVERIFIED).
**Compaction: none.** Start commit **f3b2e38**; red commit **d9c30b7**; this file's commit holds evidence only.
Nothing is pushed. No QEMU, no network. Every probe, test and suite run of this card ran with an environment built for
it (`env -i` plus named variables: PATH, HOME, LC_ALL, TMPDIR, and the test's own; R282 condition 3); no command printed
the environment (the A5 drafts list names with bash's `compgen -e`).

**Why this is a stop, not stop-a5.md.** Plan section 2 says: "Any other change found in the red or green run (an image
made with a tracked file changed, a test reading `make[1]`) is stopped on and named." The green run found 14 existing
tests that fail only because the new checks refuse earlier (section 3). So the fixes are **not committed**: they are in
the working tree and, for reading, in `fix-proposal.diff` (this commit), together with the proposed test changes. NEXT
26's steps 2-3 after the fix commit (green on a clean clone of it, A3 by script, the A5 trial, stop-a5.md) wait for the
lead's ruling on Q1.

## 1. Red (A1): done, committed d9c30b7
- **Tests:** 39 in `tests/host/test_t01e_units.py` (B1u C1i E1m E2u), `test_t01e_build_chain.py` (B1 B1r B1s B1p B2
  B2a B2d C1 C1b C1o C1t C1w), `test_t01e_paste_sdp.py` (D1 D1b D1m D1g D1q D1h KT E1 E1t E1u E1l E1x E1r E1c E1s E2).
  Controls: C1w, E1c, E1s (R282 condition 2: the fake SDP behind a link, QNX_HOST and/or QNX_TARGET through it),
  `test_e2u_the_entry_inside_passes`. KT is R282 Q8's test; D1h is R282 Q5's form (a hostile HOME runs no command and
  ktrace-decode completes; with a plain HOME holding the SDP the record shows `~/sdp/...`).
- **Red on a clean clone of f3b2e38:** `env -i PATH=/usr/bin:/bin HOME=<home> LC_ALL=C bash docs/evidence/T-01e/redgreen.sh
  red-f3b2e38 f3b2e38 tests/host/scratch_repo.py tests/host/test_t01e_units.py tests/host/test_t01e_build_chain.py
  tests/host/test_t01e_paste_sdp.py`, then `red_check.py`: **35 RED-OK, 4 CONTROL-OK, 0 wrong**; 39 tests = unittest's
  Ran totals (`red-f3b2e38.txt`, `red-f3b2e38-run.txt`, `red-check-f3b2e38.txt`, committed in d9c30b7).
- **Red on a clean clone of the red commit d9c30b7:** the same command with `red-d9c30b7 d9c30b7` (each file "as
  committed at d9c30b7"): **35 RED-OK, 4 CONTROL-OK, 0 wrong** (`red-d9c30b7*.txt`, `red-check-d9c30b7.txt`, here).
- **Suite on the red tree** (`suite-red.txt`): host 1525 run, 93 FAIL blocks, the failing tests exactly the red set's 35,
  no ERROR; the tools folders run directly 56/35/31/62/42/7 OK; hero 56 OK. Limit of that record: the clone held the red
  files uncommitted (on 1182bf4), so a test reading HEAD's tree saw 1182bf4's. The fix suite (section 2) has the same
  limit (the fix files uncommitted on d9c30b7); the proposal suite (section 3) and this commit's own suite (`suite-ev.txt`)
  ran on a scratch commit holding their tree.
- **A6 on d9c30b7** (`bash docs/evidence/T-01d/a6_listing.sh d9c30b7`, env -i): `A6 PASS d9c30b7: 19 files, none a
  CHECKER_PATHS file, under tests/baseline/, or a committed run, verdict record, report or timeline` (`a6-red.txt`).

## 2. The fixes (uncommitted; `fix-proposal.diff`, the first four files)
`Makefile`, `host/build_tools.py`, `docs/build-chain.md`, `tests/host/test_t01d_units.py`, as plan 1.1-1.7 with R282:
- B1: `override MAKE := /proc/$$PPID/exe`; `make-parent PID`; `make_check()` / `make_identity()` (the bytes read through
  `/proc/PID/exe` equal the file at its real path, which is /usr/bin/make or the listed SDP make; make-id uses it too);
  `MAKE_PARENT` (plain assignment, then export) in deploy, boot-test, features, sim, lab, trace, secpol, matrix;
  make-caller takes the pid and refuses "this make is not the file its parent make checked".
- B2: `image` runs `src_stamp.py tracked` before anything is staged and refuses unless `tracked_blob_mismatches=0`,
  naming each file.
- C1: `CARD` from `build_tools.py card-id` (O_NOFOLLOW, a regular file, exactly `<id>\n`, the loop's pattern);
  `CARD_CHECK` in card-check, help, boot-test, features, sim, lab, trace, secpol, matrix, matrix-ctl, matrix-judge,
  qemu, ktrace-decode, a6-check. card-check keeps its T rule (Q3).
- D1: make-caller refuses `CRASHLAB_MK_CURDIR` (exported) outside `^/[A-Za-z0-9_./+-]*$`, in condition 1's words: "the
  checkout folder's path (make's CURDIR) may hold only letters, digits and _ . / + -: clone the repository into a folder
  whose path holds only those", or not the recipe's folder; and a `GIT_*` name outside `^GIT_[A-Za-z0-9_]+$` (named as
  JSON). make-caller is now first in git-guard, require-qnx and ktrace-decode. HOME is not checked (Q5): ktrace-decode's
  `sed "s#$HOME#~#g"` became `build_tools.py tilde-file`, which reads HOME as data.
- E1: `sdp-target` (REQUIRE_QNX): QNX_TARGET's real path must be `realpath(QNX_BASE/target/qnx)` (condition 2);
  `sdp-target traceprinter` before staging (lstat regular file, one descriptor lists its SHA-512, `elf_problem()`); the
  staged copy's SHA-256 checked; its three lines into the manifest; `manifest-check --extra traceprinter=<sha256>`
  (the bare `--extra NAME` form still works for T-01d's MK tests). Q8: `traceprinter` in TOOLS, ktrace-decode runs
  `sdp-tool traceprinter`.
- E2: `elf_problem()` refuses unless an executable PT_LOAD with `p_filesz >= 1` has `p_vaddr <= e_entry` and
  `e_entry - p_vaddr < p_filesz`.
- `test_t01d_units.py` (named in plan section 2): its make-caller helper adds `CRASHLAB_MK_CURDIR` = the folder, and the
  CLI test passes a pid.

**Green, measured on a clone of d9c30b7 plus those four files** (`build/t01e/fixsuite-tree`, uncommitted copies;
`suite-fix.txt`): host **1525 run, 14 failures**, all 39 new tests ok, `test_m_only_the_inputs_lack_override` (A3's
test) ok; tools 56/35/31/62/42/7 OK; hero 56 OK. A4 on the working tree (d9c30b7 plus the fixes):
`python3 -I -B host/freeze_check.py . T-01e` printed `checker_v7_changed_files=0`, exit 0 (`a4.txt`).
`git grep -n 'make\[[0-9]' -- tests/ host/ tools/ checker/ 'docs/evidence/*/tools/'`: no match (exit 1): no test reads
`make[1]` (plan 1.1.5).

## 3. The 14 existing tests the fixes break, each with its reason and the proposed change (Q1)
No check is weaker in any of them: each is refused earlier, by a T-01e check, than the step it was written for.
| Tests | Why it fails now | Proposed change (in `fix-proposal.diff`) |
|---|---|---|
| `test_ktrace_decode`: 9 (`test_both_rows_are_decoded_twice_and_recorded`, `…a_stale_result_is_removed_first`, `…a_failing_or_silent_decoder_is_refused`, `…runs_that_are_not_evidence_are_refused`, `…the_trace_file_must_be_the_one_the_report_records`, `…two_passes_that_differ_are_refused`, `…a_row_whose_dump_is_not_the_guests_file_is_not_decoded`, `KtraceDecodeRunDir`: `…a_committed_matrix_run_of_another_card`, `…red_an_untracked_trace_file_is_refused`) | the fixture writes a fake host traceprinter that no descriptor lists; Q8's check refuses it first | setUp calls `self.r.write_descriptor()` after writing it (one line), as the real SDP lists its own: `host-tp-fact.txt` (`python3 -I -B docs/evidence/T-01e/host_tp_fact.py ~/qnx800`: regular, executable, exactly one descriptor, `com.qnx.qnx800.host.linux.x86_64.misc 0.1.0.00132T202605281115L`, equal SHA-512) |
| `test_git_guard.TestMakeImage.test_hidden_edit_of_a_staged_file_is_counted`; `test_sim_image`: `SimImageTest.test_a_hidden_fixture_change_is_a_mismatch`, `KtraceRowsImageTest.test_a_hidden_change_of_the_rows_is_a_mismatch` | an assume-unchanged edit of a tracked file before `make image`: B2 now refuses it before staging, so the manifest that counted it (`stage_blob_mismatches=1`) is never written | expect B2's refusal naming the file (`<path> DIFF`) and no manifest. **Lost:** these tests no longer show the staged-file count; it stays as a second check that an edit made before `make image` cannot reach |
| `test_sim_image.KtraceRowsImageTest.test_a_missing_or_symlinked_file_is_refused` | `locks/ktrace` is tracked: B2 refuses it missing or a link first | expect `locks/ktrace MISSING`, then `locks/ktrace SYMLINK` |
| `test_git_guard.TestCallersRemoveGitEnv.test_make_still_refuses_a_redirect_on_the_command_line` | `make git-guard GIT_DIR=…`: git-guard now runs make-caller first, which refuses a command-line non-input (T-01d's rule) before src_stamp.py's message | expect make-caller's "the variable GIT_DIR is set on the command line and is not an input"; the value still not printed |

**Measured with those changes:** a clone of d9c30b7 with the four fix files and the three changed test files, as one
scratch commit `c65cd5b` (tree `00c7f9e2…`, never in this repository; `build/t01e/proposal-tree`), full suite under env
-i (`suite-proposal.txt`): **host 1525 run, OK; the tools folders 56/35/31/62/42/7 OK (`make host-test exit=0`); hero 56
OK (`make hero-test exit=0`)**. So with the fixes and the 14 changes of this section the suite passes; without the 14
changes it fails exactly them (`suite-fix.txt`).

## 4. Deviations from the plan, named
- **Three test files, not two** (plan section 2 named `test_t01e_build_chain.py` and `test_t01e_units.py`): the tests
  were written in parallel by three forks of this session (the same model), one file each; I checked their red runs,
  wrote `red_check.py`'s EXPECT from their reports and read two tests (B1, D1g) against the plan's table.
- **Two more files got the `qnx8` path change in the red commit** without a stop: `test_sim_image.py` 110 and
  `test_t01d_build_inputs.py` 308 and 464 (the plan listed only `test_matrix_target.py` 327). Same change, same reason
  (the helper's target tree moved to `sdp/target/qnx`), named in d9c30b7's message; found by reading, before the red
  run. By the plan's rule it should have been a stop; Q2.
- **KT and E1s** were added (R282 Q8, condition 2); **D1h** is in R282's form.

## 5. Builder finding (not fixed; Q3)
`bashrc-probe.txt` (`bash docs/evidence/T-01e/bashrc_probe.sh`): a recipe's bash (`-p -euo pipefail -c`) runs
`/etc/bash.bashrc` when its stdin is a socket and SHLVL is unset or below 2 (bash's "started by rshd" rule; `-p` does not
stop it); with stdin `/dev/null`, or SHLVL=2, it does not. On this machine `/etc/bash.bashrc` line 7
(`[ -z "$PS1" ] && return`) fails under `-u` (bash unsets PS1 in a non-interactive shell, even when set in the
environment), which ends the startup files, so the probe's `~/.bashrc` marker never printed. On a machine whose
`/etc/bash.bashrc` does not fail, the caller's `~/.bashrc` would run in every recipe started that way (for example
`ssh host make target` with no terminal): UNVERIFIED. `bash --norc -p -euo pipefail -c` ran no startup file in the same
case (the probe's last case): a candidate one-word change to `.SHELLFLAGS`, not applied.

## 6. R282 conditions
- **1:** the CURDIR message is in section 2. Measured fact on f3b2e38 (`space-probe.txt`, `python3 -I -B
  docs/evidence/T-01e/space_probe.py f3b2e38` under env -i, committed in d9c30b7): a scratch checkout at a path holding a
  space built with the fake SDP (`make target` exit 0, `make image PROFILE=none` exit 0). With the real qcc it is
  UNVERIFIED: PATHMAP is pasted unquoted, so `-ffile-prefix-map=<path>=.` would reach qcc as two words.
- **2:** sdp-target compares real paths; E1s is the control (passes on f3b2e38 and on the fixes).
- **3:** as stated at the top. Plan section 10's mistake and this rule go into the report's lessons.

## 7. Questions for the lead
- **Q1** Accept the 14 test changes of section 3 (each with the stated reason above, in its own comment) into the fix
  commit? Recommend yes; the B2 rows lose their staged-count assertion (stated in `docs/build-chain.md`'s limits if yes).
- **Q2** Accept the red commit's `qnx8` path changes in `test_sim_image.py` and `test_t01d_build_inputs.py`? Recommend
  yes (mechanical, the planned 327 change's twin).
- **Q3** The bash startup-file finding (section 5): `--norc` in `.SHELLFLAGS` with a test in this card, or a stated
  limit, or a later card? Recommend this card, as a stricter change with its red/green.
- **Q4** After the ruling: the fix commit (with the Q1 changes), green on a clean clone of it, A3 (`a3.sh`, T-01d's with
  T-01e's paths), A6, the A5 trial (`a5.sh`, `a5_check.py`, `a5_trial.py`: drafted under `build/t01e/draft/`, not tried,
  so not committed; plan section 5 plus Q10's deploy, compgen -e, HOME as data), then stop-a5.md. Recommend yes.

## 8. A7 (owner's gate at fbc7860)
No file this card changes is among the 19 the baseline guards (`tests/baseline/verdicts.json`, key `guarded`; checked
for Makefile, host/build_tools.py, docs/build-chain.md, locks/card, tests/host/scratch_repo.py, test_matrix_target.py,
test_sim_image.py, test_t01d_build_inputs.py, test_t01d_units.py; the Q1 files test_git_guard.py, test_ktrace_decode.py
and test_sim_image.py likewise). So the gate is expected to exit 0 with no new baseline: UNVERIFIED until the owner runs
it.

## 9. Mistakes this round
- The resume note's first entry gave the time as ~22:50 when it was ~22:25 (a misread clock); corrected there.
- The first space probe put the fake SDP under the space too, so it measured QNX_HOST's refusal, not CURDIR; rerun with
  only the checkout renamed (the committed `space-probe.txt` is the rerun's).
- The red and fix suites' clones held their files uncommitted (section 1's limit).
- This file first said every later suite used a scratch commit; the fix suite did not. I stopped this commit's first
  suite run (by its task id, about two minutes in, no process left), corrected the sentence, and ran the suite again on
  the corrected tree: `suite-ev*.txt` are the second run's.
- The `qnx8` changes of section 4 went in without a stop.

## 10. UNVERIFIED
- Everything on the real SDP (A5 is the owner's, after Q4); the real qcc with a space in the checkout path; the effort
  setting; section 5 on other machines.

## 11. Files in this commit
`stop-fix.md`; `fix-proposal.diff` (`git diff d9c30b7 c65cd5b` in the proposal clone: the 4 fix files and the 3 test
files); `red-d9c30b7.txt`, `red-d9c30b7-run.txt`, `red-check-d9c30b7.txt`; `suite-fix.txt` with `suite-fix-{host,tools,
hero}.txt`; `suite-proposal.txt` with `suite-proposal-{host,hero}.txt`; `a4.txt`; `a6-red.txt`;
`bashrc_probe.sh`, `bashrc-probe.txt`; `host_tp_fact.py`, `host-tp-fact.txt`; `suite-ev.txt` with
`suite-ev-{host,tools,hero}.txt` (this commit's own suite: the tree is d9c30b7's code with these evidence files).
In every suite record the clone's path is `<clone>`, scratch folders `<tmp>`, the sandbox's TMPDIR `<tmpdir>`, this
checkout `<repo>`, the home folder `~`.
