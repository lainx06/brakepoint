# T-01c stop 3 (NEXT 18; plan 3 step 2 end, plan 4 and 5; R268 Q4, Q5, Q8)

Builder: Opus 5.5 / xhigh, a new session (R218). compaction: none. Base: HEAD `218ea91` (green code), tree clean at the
start (`git status --short` printed nothing; `git log --oneline -8` as NEXT 18 step 2 expects). This commit adds
files under `docs/evidence/T-01c/` only; no lab, checker or test file is changed. Paths in the records are relative to
the repository root; the home folder is written `~`, the builder's sandbox TMPDIR `<TMPDIR>`.

## 1. What NEXT 17 left, re-run on 218ea91 (NEXT 18 step 3)
The outputs NEXT 17 left in `build/t01c/` (green.txt, a3.txt, a4.txt, a6.txt) name 218ea91 only in headers written by
commands that were not kept, and a3.txt does not show its clone's HEAD. So none of them is used: all four were re-run
with a committed script, in the builder's sandbox, 2026-11-24 18:05Z:
`bash docs/evidence/T-01c/rerun.sh 218ea91` (rerun.sh `8949d717…6ea9f`; it writes only under `build/t01c/rerun/`).

| Record | What it shows |
|---|---|
| `green.txt`, `green/` | A clean clone of 218ea91 (`git clone -q --no-local .`, `checkout --detach`, HEAD `218ea91a…`, tree `391e4eb1…`, 0 status lines before and after, nothing copied in). The 12 files of NEXT 17's green set, each `timeout 900 python3 -I -B -m unittest discover -v -s tests/host -t tests/host -p <file>` in the clone, each exit 0: test_t01c_build_chain 23, test_t01c_frozen_readers 4, test_git_guard 30, test_a5_check 7, test_matrix_target 22, test_ktrace_decode 13, test_l2_patch 2, test_mutants 11, test_sim_image 16, test_t04c_r147 53, test_qemu_run 80, test_t04e_verify_reports 16, all OK. (A1's green half.) |
| `a3.txt` | A3: a scratch clone at 218ea91, one line appended to `target/sim/simd.c` and staged (`M  target/sim/simd.c`), `make target` with QNX_HOST/QNX_TARGET set to the SDP and GIT_* removed: `refusing: 1 file(s) under target/ differ from HEAD's blobs …`, `target/sim/simd.c DIFF`, `make_rc=2`, 0 programs, no stamp, 0 `QCC` lines (the refusal comes before qcc). The tool checks that ran first are listed (make /usr/bin/make `make_source=system`, the pinned git, qcc's package). |
| `a4.txt` | A4: `python3 -I -B host/freeze_check.py . T-01c` (GIT_* removed) prints `checker_v7_changed_files=0`, exit 0, both in the repository (HEAD 218ea91; the one untracked file then was rerun.sh) and in the clean clone. |
| `a6.txt` | A6: `git show --name-only` of each builder commit of this card (5ddd71a, fcb7ac7, 218ea91; subjects starting `T-01c`), checked against `host/freeze_check.py`'s CHECKER_PATHS and `tests/baseline/`: 0 files each. Two controls are caught: f35a3bc (2 checker files) and d416d11 (`tests/baseline/verdicts.json`). This commit's own list is in `suite-stop3.txt`'s header. |

## 2. The green suite's clone tree is 218ea91's tree
- NEXT 17 ran the full suite for the green code in `build/t01c/green-trial`, a clone of fcb7ac7 with the green change
  set as one scratch commit, before the real commit existed: `test_t04e_verify_reports` clones HEAD and overlays the
  working files, so in the working tree it fails before a commit that changes a module it imports (the new
  `verify_report.py` against the committed `src_stamp.py`). Its records, copied here unchanged:
  `suite-green-meta.txt` (HEAD `291c9743…`, tree `391e4eb167a43cda64a6d563430aff7216e21d93`, the commands
  `timeout 1500 make host-test` and `timeout 600 make hero-test`, limits before and after), `suite-green-host.txt`
  (`host-test: PASS (1411 tests, 0 skipped)`; the tools folders P-01 56, P-01b 35, P-01c 31, SP-01 62, T-04b 42,
  T-04d 7, each PASS; `make host-test exit=0`), `suite-green-hero.txt` (`hero-test: PASS (56 tests, 0 skipped)`).
- Shown equal today (2026-11-24, GIT_* removed, the lock's /usr/bin/git):
  `git rev-parse 218ea91^{tree}` → `391e4eb167a43cda64a6d563430aff7216e21d93`;
  `git -C build/t01c/green-trial rev-parse HEAD HEAD^{tree}` → `291c9743a091635de5ae961d57ffb2bad2ddc9cc`,
  `391e4eb167a43cda64a6d563430aff7216e21d93`; `git -C build/t01c/green-trial status --porcelain | wc -l` → `0`.
  A tree id is the hash of every path, mode and blob under it, so the suite's checkout held 218ea91's files, byte for
  byte. The same id is in the suite record's header, written when the suite ran.
- This stop's own suite (NEXT 18 step 4) runs in the working repository at 218ea91 with this stop's evidence files
  added: `suite-stop3.txt`.

## 3. The six existing tests changed after the red run
From `git diff fcb7ac7 218ea91 -- tests/` (5 files, 45 lines added, 10 removed). Each change carries its reason in a
comment in the test. `oldtests.txt` shows what each was for: `bash docs/evidence/T-01c/oldtests.sh fcb7ac7 218ea91`
(oldtests.sh `f7807732…f24bc`) checks the red commit's copies of the five changed test files out over a clean clone of
218ea91 and runs them. Exactly these six tests and T14 fail, each for the reason below; every other test in those
five files passes (test_git_guard 30 run, 1 failed; test_l2_patch 2, 2; test_qemu_run 80, 1; test_sim_image 16, 2;
test_t01c_build_chain 23, 1).

| Test | Change | Reason | The red form on 218ea91 (`oldtests/`) |
|---|---|---|---|
| test_git_guard `TestMakeImage.test_hidden_edit_of_a_staged_file_is_counted` | `make target` first, then the assume-unchanged edit of `target/image/autorun.sh`, then `make image PROFILE=hello`; the expected `stage_blob_mismatches=1` and the DIFF line are unchanged | scope 2: autorun.sh is under `target/`, so `make target` now refuses the hidden edit itself (T6). Made after `make target`, the edit still tests what the test is for: `make image`'s staged-file check | `make target` exit 2, `refusing: 1 file(s) … target/image/autorun.sh DIFF` |
| test_sim_image `SimImageTest.test_a_hidden_fixture_change_is_a_mismatch` | the same order (`make target`, the hidden change to `target/tests/fixtures/a.scn`, `make image PROFILE=sim`); the expected (src, stage) mismatches change from (1, 1) to (0, 1); the DIFF line is unchanged | scope 2, as above; the stamp is taken at `make target`, before the change, so its src count is 0, while the staged copy still differs | exit 2, `… target/tests/fixtures/a.scn DIFF` |
| test_sim_image `SimImageTest.test_a_symlinked_fixture_is_refused` | the link is made after `make target`; the expected refusal text is unchanged | scope 2: a link under `target/` now stops `make target` (SYMLINK) | exit 2, `… target/tests/fixtures/c.scn SYMLINK` |
| test_l2_patch `TestPatchState.test_applies_forward_or_is_applied` | was: exactly one of `git apply --check` and `git apply --check -R` passes. Now: forward must fail, each line the patch adds must be a Makefile line, and each line it removes must not be | scope 3 rewrote the patch's context line `QCC := qcc`, so `-R` no longer matches although every L2 line is in the Makefile. **For the lead:** stricter in one way (the not-yet-applied state, forward applies, now fails; before it passed), weaker in another (line order and the context lines are no longer checked: a check of line sets) | `[False, False] != [False, True]`: neither direction applies |
| test_l2_patch `TestPatchedMakefile.test_every_compile_gets_the_path_map_and_the_manifest_only_the_placeholder` | was: the scratch root never appears in the manifest. Now: it appears on exactly one line, `qnx_host=<the scratch QNX_HOST>` | plan 1.3's `qnx_host` line names `$QNX_HOST` (the home folder as `~`); the scratch SDP is outside the home folder, under the same temporary root as the scratch checkout. No other line may hold it | `'<TMPDIR>/tmp…' unexpectedly found in 'profile=hello…'` |
| test_qemu_run `TestCardLocks.test_host_tools_lock_format` | was: exactly 1 data line (QEMU's). Now: exactly 2, QEMU's, then `git path=/\S+ sha256=<64 hex> version=git version \S.*` | R268 approved the lock's git line | `2 != 1`, naming both lines |
| (new, not existing) test_t01c_build_chain `T14Honest` | `assertNotIn(scratch root, stamp)` became: only the `qnx_host` line holds it | as test_l2_patch's second row | `'<TMPDIR>/tmp…' unexpectedly found in 'mutant=none…'` |

## 4. R265: the sandbox loop (P01c-W1 diagnosis)
**Result: 30 of 30 passed, 0 failed, 0 other, 0 kept** (`w1/sandbox/loop.txt`, last line
`w1 label=sandbox commit=218ea91a40b2a3e33ae22e38456f0ebee181f067 runs=30 passed=30 failed=0 other=0 kept=0`). Each
iteration took 16 to 20 s (532 s in all), each printed `one: PASS` with `gate_calls_via_keep=2`; before each one
`mem_avail_mb` was 18208-18676, `file_nr` 1428-1467, visible processes 7-8, open-file limit 1048576, process limit
79975. The scripts' SHA-256 were the same at the start and the end of the loop. P01c-W1 was not seen, so per R265 it
stays open with the watch rule; H1-H4 (plan 5) are neither supported nor ruled out by this loop.

Command (sandbox, started 18:14Z with the tool's background option): `timeout 3600 bash docs/evidence/T-01c/w1/loop.sh
--runs 30 --label sandbox --base "$TMPDIR/t01c-w1/sandbox" --commit 218ea91`. Nothing in the tested clone or in
`w1/` was edited while it ran (the a2 and old-test drafts were written under `build/t01c/drafts/`, and no other job ran).

**The scripts** (`w1/`, SHA-256): `loop.sh` `c29ba1bf7b24ad40eb21fe0fa8a13fc4307fe3f4b75a62c4a816f66508fdec13`,
`one.py` `ca7b48a6d82646856ce384e70b6ad265c20ecc3ef42e15d556f94f6a8f70aabb`, `gate_keep.py`
`005962b63c7bbbae66d8e5109a07aa55e5759cf4979225fa64234c3b53b79931`. They do what plan 5 says, with these differences,
each stated as a limit of the loop:
- **The source repository is a fresh clone at the commit**, `<base>/repo` on a branch `t01c-w1` at 218ea91 (one pack),
  not the working repository (two packs and about 750 loose objects, F16). Reasons: both loops (sandbox and owner) run
  the same commit by the same procedure, though the owner's HEAD will have moved; and the tested tree cannot change
  while evidence is written in the working repository. The test's own clone into its scratch tree uses
  `--no-local` either way, so the scratch tree receives a pack transfer in both cases. Whether the source's pack
  layout matters to P01c-W1 is UNVERIFIED. So `one.py` takes `--repo`, and `loop.sh` takes `--commit` and writes its
  records to `build/t01c/w1/<label>/` in this repository (the kept trees stay under `--base`).
- One test alone (`RealTree.test_a_file_in_a_run_subfolder_is_hashed_and_guarded`, with RealTree's setUpClass), in a
  fresh `python3 -I -B` process, not the full suite in which both failures were seen.
- The test module's `shutil.rmtree` and the gate's own `rmtree` are recorders (`<dir>/rmtree-record.txt`); the gate
  runs through `gate_keep.py` (`runpy.run_path` of the gate's file, unchanged); `T01C_W1_RECORD` is added to the
  environment; `TMPDIR` is `<dir>/tmp`.
- `loop.sh` refuses when `QNX_HOST` is set (the sandbox loop ran without the SDP environment).

**Trials before the loop** (CLAUDE.md: try a script once before relying on it):
- `w1/trial/`: `loop.sh --runs 1 --label trial` on 218ea91: 1 of 1 passed, 18 s, the folder removed after the pass.
- `w1/trial-planted/`: the failure path, on a throwaway clone outside the repository whose gate copy was planted to
  clone a missing source (`planted.diff`, one line of `host/baseline_gate.py`, never the repository's file). `one.py`
  exited 1, recorded both cleanups instead of running them, and wrote `failure.txt`: the failure text, git processes
  (none), limits, `git fsck --full` of the kept scratch tree (exit 0), `count-objects -v`, gc.pid and gc.log (absent),
  the pack listing, the named object, the kept gate folder (about 0.5 GB), and the gate's real clone command re-run 3
  times on the kept tree (exit 0 each, since the plant was in the gate copy). `run1-*` used `one.py` `c97cae63…` before
  a display fix (an object without a path showed an empty path); `run2-*` used the final `ca7b48a6…`.
- A kept iteration takes about 1.1 GB (`<TMPDIR>/t01c-w1-trial/fail2`: 1158044 KiB), the clone 0.64 GB, so a loop
  that stops after 3 kept iterations stays under about 4.2 GB.

## 5. A2 and A2b: the owner's build (plan 4, R268 Q5, Q8)
**The scripts:** `a2.sh` (`73332ff0f9bd28175fee0a0fda6c2896faba1b67a07556a3e6cdeadaecd5664a`), which runs
`a2_check.py` (`e7256c4e5ee8b4733b3b338c449290dd202b8ca079e3c912043bbe4b70074163`, one PASS/FAIL line per A2
condition, its docstring lists them) and `a2_sections.sh` (`9f8380803343c195be23558861aba36ab6b3def66ac44d375e77a18fd2b9e1a6`,
`.text`, `.rodata` and `.data` compared with the SDP's `ntox86_64-objcopy`, CLAUDE.md's T-01 M4 lesson). a2.sh's
header lists its six steps. It refuses unless QNX_HOST and QNX_TARGET are set, no GIT_* variable is set, the tree is
clean and `build/t01c/a2/` does not exist; it copies the build now in `build/target/` (24 programs built at 644b86e,
whose SHA-256 equal T-04d's committed sim manifest, 24 of 24: `build-target-vs-t04d.txt`) to `before-bin/` before
`make target` replaces it; it runs no QEMU and writes no tracked file.

**Tried in the sandbox** (`a2-trial/`), in a throwaway clone (218ea91 plus the three a2 files as a scratch commit,
and a copy of `build/target/`):
- `a2_trial.py` (`a1582e05…085f1`), on records built from real lines (the A3 re-run's `tools.txt`, `elf-check` over
  the 24 programs, `sdp-tool mkqnximage mkifs` on the SDP): `trial: 22 cases, 22 as expected`. The base case gives
  `a2=PASS` with all ten conditions PASS; each of 17 single changes, a missing stamp and a missing manifest makes
  exactly the conditions it names FAIL (20 a2_check.py cases, every condition failing in at least one); `a2_sections.sh` gives EQUAL for a program against itself and DIFF for two
  programs (`trial.txt`, `base-build-stamp.txt`, `base-deploy-manifest.txt`, `tools.txt`).
- a2.sh with the sandbox's GIT_* variables: `a2: refusing: GIT_* variables are set (…)`, exit 2 (`a2sh-refusal.txt`).
- a2.sh with GIT_* removed and the SDP environment loaded: every step ran; the SDP's make 4.4.1 was the make on PATH;
  24 programs went to before-bin; `make target` stopped at the first `QCC` line with the SDP's `license check failed`
  (the sandbox cannot read the licence, as expected), so `a2=FAIL (all ten)`, exit 1 (`a2sh-flow.txt`,
  `a2sh-flow-make-target.txt`). The first such run (`a2sh-flow-first.txt`, a2.sh `06c08b9c…`) found two faults in
  a2.sh, both fixed before this run: `sha256sum: '*': No such file or directory` on the terminal when no program was
  built, and an empty value instead of `absent` on the home-folder line.
- a2.sh step 3's readelf loop and its four GNU grep patterns, on the 24 programs now in `build/target/` (QNX
  programs built at 644b86e): 24 programs, 24 with exit 0, 24 X86-64, 24 with the interpreter
  `/usr/lib/ldqnx-64.so.2` (`readelf-patterns.txt`; the SDP's readelf, GNU Binutils 2.43.0, ran in the sandbox).
- Not tried: a2.sh's PASS path (it needs the SDP's licence).

## 6. The owner's steps (stop 3)
In the Ubuntu terminal app (not VS Code's terminal, R43), from the repository root, when the lead says so. One command
per step.

- **O1, R265's owner loop** (a shell without the SDP environment; about 10 minutes):
  `timeout 3600 bash docs/evidence/T-01c/w1/loop.sh --runs 30 --label owner --base /tmp/t01c-w1-owner --commit 218ea91`
  It must print, as its last line, exactly one line of this form:
  `w1 label=owner commit=218ea91a40b2a3e33ae22e38456f0ebee181f067 runs=30 passed=<p> failed=<f> other=<o> kept=<k>`
  Any counts are the result: this is a diagnosis, not a gate. `runs` is below 30 only if it stopped after 3 kept
  iterations; the exit status is 0 only when `passed=30`. A line starting `loop: refusing:` means nothing ran: if it
  names QNX_HOST, open a new terminal; if `/tmp/t01c-w1-owner` or `build/t01c/w1/owner` exists, stop and tell the
  builder (nothing is to be deleted). It writes `build/t01c/w1/owner/` and `/tmp/t01c-w1-owner/` (0.64 GB, plus about
  1.1 GB per kept iteration).
- **O2, the SDP environment:** `. ~/qnx800/qnxsdp-env.sh`
  It prints its three lines (`QNX_HOST=…`, `QNX_TARGET=…`, `MAKEFLAGS=…`).
- **O3, A2 and A2b:** `bash docs/evidence/T-01c/a2.sh`
  It must print, after its header: `## before: the build in build/target/ (its stamp's git_commit=644b86ea…): 24
  programs copied to before-bin/`; `## make target: exit 0 (make-target.txt)`; `## readelf -h -l: 24 programs; exit 0:
  24; machine X86-64: 24; interpreter /usr/lib/ldqnx-64.so.2: 24 (readelf.txt)`; one line `a2_vs_t04d equal=<e>
  differ=<d> missing=0 extra=0 (…)` with e + d = 24 (evidence beside A2, R268 Q5: any e and d are a result); `## make
  image PROFILE=sim: exit 0 (make-image.txt)`; `## lines holding the home folder: build-stamp.txt 0,
  deploy-manifest.txt 0`; ten lines `a2_<name>=PASS (…)`; and as its last line `a2=PASS`. Exit status 0. Anything
  else (a `refusing:` line, any `=FAIL`, `a2=FAIL (…)`): stop and tell the builder. Everything is in
  `build/t01c/a2/`; `make target` and `make image` replace `build/target/` and `build/image/`, as they always do.
  The build is at HEAD then (this commit or a later one): its code is 218ea91's, since this commit adds only
  evidence files.

Then the builder copies `build/t01c/w1/owner/` and `build/t01c/a2/` (without `before-bin/`, programs the SDP built) into
`docs/evidence/T-01c/`, with the home folder as `~`, and writes the report (A7) with the owner's baseline steps.

## 7. UNVERIFIED (not run or not checked)
- A2 and A2b: a2.sh's PASS path and all it would show: the executable check on QNX programs this card's Makefile
  built with the real qcc, the readelf cross-check, the comparison with T-04d's program hashes (and the sections, if
  any differ), mkqnximage and mkifs on the real SDP under the fixed PATH. a2_check.py was tried on records assembled
  from real tool lines, not on a stamp the new Makefile wrote with the real qcc.
- The owner's W1 loop; whether the sandbox loop's 30 passes say anything about the full suite, in which both
  P01c-W1 failures were seen; H1-H4; whether the source repository's pack layout matters.
- 1.5's end-to-end part (a lab run's manifest written by the new Makefile and read by the frozen readers; R268 Q8:
  the first lab card that runs a matrix).
- The rest of plan 8's list stands.

## 8. Deviations, mistakes, lessons
- **Deviations:** NEXT 17's outputs were re-run, not copied (section 1). The loop's clone, `--repo`, `--commit`,
  record folder and QNX_HOST refusal (section 4). Added evidence tools beyond plan 4 and 5, none a lab change:
  `oldtests.sh` (section 3), `a2_check.py` and `a2_sections.sh` (a2.sh's conditions and comparison as code, so the
  owner's run is judged by a fixed rule, not by reading), `a2_trial.py`.
- **Mistakes:** a2.sh's first sandbox run found two faults (section 5), fixed and re-tried. one.py's first failure
  trial showed an empty path for a commit; the display was fixed and the trial re-run (section 4). My own scan for
  the login name matched `porcelain` (a substring); the scan was re-read line by line, and no file held a home path or
  the name.
- **Lesson for CLAUDE.md (owner applies, if wanted):** a text scan for the login name matches whole words only; a
  substring scan flags words like `porcelain`.
