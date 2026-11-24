## T-01c report

Card T-01c (the build chain names its own tools: pinned git and QNX tools, no replace refs, no silent source mismatch).
Builder Opus 5.5. Commits (none pushed): plan `5ddd71a`, red `fcb7ac7`, green code `218ea91`, stop 3 `b07d8ae`, and
this report's commit. Rulings: R265 (W1 diagnosis), R268 (plan), R269 (stop 3), R270 (A2). Paths are relative to the
repository root; the home folder is written `~`, the builder's sandbox TMPDIR `<TMPDIR>`.

| Step | Exit code | Result |
|---|---|---|
| Plan `5ddd71a` (NEXT 16) | suite 0 | facts F1-F18, design 1.1-1.6, tests T1-T20; accepted by R268 |
| Red `fcb7ac7` (NEXT 17) | the new tests 1 | on a clean clone of the base `115dde5`: 35 failures (subtests counted), each for its plan row's reason; the 7 other helper-using files pass (`red.txt`, `red/`) |
| Green code `218ea91` (NEXT 17) | suite 0 | items 1-5 with E1 and E2; the suite in a clone holding the exact tree (`suite-green-*.txt`) |
| Stop 3 `b07d8ae` (NEXT 18) | suite 0 | green, A3, A4, A6 re-run by `rerun.sh`; the six changed tests (`oldtests.txt`); W1 sandbox loop 30 of 30; `a2.sh` written and tried; accepted by R269 |
| Owner O1 (W1 loop) | not recorded | `runs=30 passed=30 failed=0 other=0 kept=0` (`w1/owner/`) |
| Owner O3 (`a2.sh`) | not recorded (`a2=FAIL` gives 1) | every line as `stop-3.md` 6 said but `a2_make_id=FAIL`, a fault of `a2_check.py` (R270) (`a2/`) |
| R270 fix (NEXT 19) | trial 1 then 0 | old check: `26 cases, 23 as expected`; fixed: `26 cases, 26 as expected`; the owner's records: `a2=PASS` |
| R269 order check (NEXT 19) | 1, 0, 0 | swapped L2 lines: the R269 form fails, HEAD's form passes; restored: passes (`l2order/`) |
| This report's suite | see `suite-report.txt` | written after the suite ran |

### Acceptance
- **A1 PASS.** Red: `fcb7ac7`'s `red.txt`, a clean clone of `115dde5` with only the new and changed test files copied
  in; each file run as `timeout 900 python3 -I -B -m unittest discover -s <clone>/tests/host -t <clone>/tests/host -p
  <file>`: `test_t01c_build_chain exit=1 Ran 23 tests … FAILED (failures=29)`, `test_t01c_frozen_readers exit=1 Ran 4
  tests … FAILED (failures=4)`, `test_git_guard exit=1 Ran 30 tests … FAILED (failures=2)` (the two expectations plan
  2.3 changed), and `test_a5_check`, `test_matrix_target`, `test_ktrace_decode`, `test_l2_patch`, `test_mutants`,
  `test_sim_image`, `test_t04c_r147` each exit 0. Each failure is listed with its first line in `red.txt`, by plan
  row (D01 T1, D02 T4/T5, D03 T7, the planted mkqnximage T12 and mkifs T13, the honest build T14, and the rest).
  Green: `green.txt` (made by `bash docs/evidence/T-01c/rerun.sh 218ea91`), a clean clone of `218ea91` with nothing
  copied in: the same files plus `test_qemu_run` and `test_t04e_verify_reports`, each `exit=0` (23, 4, 30, 7, 22, 13,
  2, 11, 16, 53, 80, 16 tests, OK).
- **A2 PASS, on the lead's reading (R270).** The owner's `bash docs/evidence/T-01c/a2.sh` (after `. ~/qnx800/qnxsdp-env.sh`,
  Ubuntu terminal app, HEAD `aabf045`, whose code is `218ea91`'s: `git diff --name-only 218ea91 aabf045 -- .
  ':(exclude)docs'` prints nothing). Its record `a2/a2.txt`: `make on PATH: ~/qnx800/host/linux/x86_64/usr/bin/make, GNU
  Make 4.4.1`; `## make target: exit 0`; `## readelf -h -l: 24 programs; exit 0: 24; machine X86-64: 24; interpreter
  /usr/lib/ldqnx-64.so.2: 24`; `a2_vs_t04d equal=24 differ=0 missing=0 extra=0`; `## make image PROFILE=sim: exit 0`;
  `## lines holding the home folder: build-stamp.txt 0, deploy-manifest.txt 0`; nine `a2_<name>=PASS`,
  `a2_make_id=FAIL (make_path=<QNX_HOST>/usr/bin/make make_sha256=d22477d6… make_version=4.4.1 make_source=sdp
  com.qnx.qnx800.host.linux.x86_64.build.thirdparty 0.0.1.00282T202404151301L)` and `a2=FAIL (make_id)`. R270: the
  check required an absolute `make_path`, but `build_tools.py make-id` names the SDP's make with the `<QNX_HOST>`
  placeholder (plan 1.3), and the recorded line is what R268 Q3 allows. The original output stays as made
  (`a2/a2-check.txt`). The fixed `a2_check.py` (`make_id`: `/usr/bin/make` with `make_source=system`, or
  `<QNX_HOST>/usr/bin/make` with `make_source=sdp <package> <version>`, nothing else) run on the owner's files, nothing
  built: `a2/a2-check-r270.txt`, all ten conditions PASS, `a2=PASS`, `exit=0`. The stamp (`a2/build-stamp.txt`) shows
  `git_path=/usr/bin/git`, `git_sha256=eb54b535…e22201`, `git_version=git version 2.43.0` (the lock's line),
  `qcc_path=<QNX_HOST>/usr/bin/qcc`, `qcc_package=com.qnx.qnx800.host.linux.x86_64.qcc 8.0.0.00121T202510081309L`,
  `src_blob_mismatches=0`, `elf_check_programs=24`, `elf_check_failures=0` and 24 `elf_check <name> ok` lines; the
  manifest names `mkqnximage`, `mkifs`, `mkqnx6fsimg`, `diskimage`, `mkfatfsimg` and `secpolcompile` with path,
  SHA-256 and package (`a2/deploy-manifest.txt`).
- **A3 PASS.** `a3.txt` (`rerun.sh`): a scratch clone of `218ea91`, one line appended to `target/sim/simd.c` and staged,
  `make target` with the SDP's QNX_HOST/QNX_TARGET: `refusing: 1 file(s) under target/ differ from HEAD's blobs …`,
  `  target/sim/simd.c DIFF`, `make_rc=2`, 0 programs, no stamp, 0 `QCC` lines.
- **A4 PASS.** `a4.txt`: `python3 -I -B host/freeze_check.py . T-01c` (GIT_* removed) → `checker_v7_changed_files=0`,
  `exit=0`, in the repository at `218ea91` and in its clean clone.
- **A5 PASS.** `make host-test` and `make hero-test` exit 0 at every builder commit: plan `5ddd71a` (`suite-plan.txt`:
  host 1384 + tools, hero 56); red `fcb7ac7` (`suite-red.txt`: 1411 run, the 35 red failures only); green `218ea91`
  (`suite-green-*.txt`, in a clone holding the tree `391e4eb`, equal to `218ea91^{tree}`: host 1411 + tools
  56/35/31/62/42/7, hero 56, 0 failed); stop 3 `b07d8ae` (`suite-stop3.txt`: the same counts); this commit:
  `suite-report.txt`.
- **A6 PASS.** `a6.txt` (5ddd71a 4 files, fcb7ac7 23, 218ea91 10) and `a6-b07d8ae.txt` (86 files): 0 CHECKER_PATHS
  files (taken from `host/freeze_check.py`) and 0 under `tests/baseline/` in each; two controls caught (f35a3bc, 2
  checker files; d416d11, `tests/baseline/verdicts.json`). This commit's staged list is in `suite-report.txt`'s header.
- **A7:** this file. Item 5's result and every UNVERIFIED part are below.

### Item 5: the frozen readers
- On copies (T17, plan 1.5; green in `green/test_t01c_frozen_readers.txt`): the three lock readers
  (`evidence.read_locks()`, `qemu-run.sh`, `execguard.py`) take the same one QEMU line from a lock with the `git` line;
  `evidence.run_problems()` and a6's checks give the committed results on copies of a committed matrix run and lab
  run with the new stamp lines inserted (controls first).
- The owner's real manifest (`a2/deploy-manifest.txt`) against T-04d's committed sim manifest (`a2/new-keys.txt`):
  32 new keys, none starting with a key or prefix a frozen reader takes (plan F11); the 24 `elf_check` lines hold no
  `=`, so `evidence.kv()` skips them; the hash-form lines differ only for `output/ifs.bin` and `output/disk-qemu.vmdk`
  (the 24 `stage/bin/` programs are equal). Why the two images differ is UNVERIFIED (not compared).
- UNVERIFIED: a lab run's manifest written by the new Makefile and read end to end by `qemu-run.sh`, `evidence.py` and
  a6 (R268 Q8: the first lab card that runs a matrix).

### P01c-W1 (R265): the two loops
| | Sandbox (`w1/sandbox/`) | Owner (`w1/owner/`) |
|---|---|---|
| Command | `timeout 3600 bash docs/evidence/T-01c/w1/loop.sh --runs 30 --label sandbox --base "$TMPDIR/t01c-w1/sandbox" --commit 218ea91` | the same with `--label owner --base /tmp/t01c-w1-owner` (`stop-3.md` O1) |
| Result | `runs=30 passed=30 failed=0 other=0 kept=0` | `runs=30 passed=30 failed=0 other=0 kept=0` |
| Seconds per run (total) | 16-20 (532) | 16-19 (525) |
| Scripts (start and end) | loop.sh `c29ba1bf…`, one.py `ca7b48a6…`, gate_keep.py `005962b6…` | the same |
| Open-file limit / process limit | 1048576 / 79975 | 10240 / 79975 |
| Visible processes | 7-8 | 43-48 |
| mem_avail_mb before runs | 18208-18676 | 18325-18800 |
| GIT_* in the environment | the harness's 8 (removed for the loop's own git) | none |

Both loops ran the one test alone (`RealTree.test_a_file_in_a_run_subfolder_is_hashed_and_guarded` with its
setUpClass) in a fresh process, on a fresh clone at `218ea91`; both earlier failures came inside full suites. No
full suite of this card showed it (the plan's, the red, the green, stop 3's two and this report's: the suite records,
0 lines with `did not receive expected object`). 0 failures in 60 single-test runs and 6 suites does not rule out
H1-H4 (plan 5). P01c-W1 stays open with the watch rule (R265).

### A2 beside T-04d's programs (R268 Q5)
All 24 programs the owner's `make target` built have the SHA-256 that T-04d's committed sim manifest lists
(`docs/evidence/T-04d/runs/sim-20261119T174932Z/deploy-manifest.txt`, built at `644b86e`): `a2/vs-t04d-result.txt`, 24
`EQUAL`; the list is `a2/new-bin.txt`. So no section comparison ran (`a2_sections.sh` was tried in the sandbox only).
Under this build's conditions (the same checkout path, the SDP's make, qcc package `8.0.0.00121T202510081309L`) the
new Makefile compiled byte-identical programs: an honest build compiles what it compiled before (the card's "Don't").
The 644b86e build in `build/target/` matched the same 24 hashes before the owner's build (`build-target-vs-t04d.txt`).

### The owner's baseline steps (the card's "The baseline")
`host/src_stamp.py` is a file the owner's baseline `d416d11` guards, and it is the only one of the baseline's 19
guarded files this card changed (`git diff --name-only d416d11 HEAD -- <the 19>`: `proposal-diff.txt`). So the gate of
`d416d11` fails until the owner writes a new baseline. The proposal `proposed-baseline.json` (18 716 bytes, SHA-256
`d9a76f4e549dc8657f2254a3150239ac905d82437c0d3618a67a41983b085c63`) is `checker/check.py baseline` at this card's code
on the same run, rows and `--guard` files as `d416d11`'s; its 55 cells equal `d416d11`'s, and it differs in two places
only: `card` (`T-04d` → `T-01c`) and `host/src_stamp.py`'s hash (`746957d9…` → `6fe4766c…`, this card's file)
(`proposal-diff.txt`). No checker file changed, so no new checker tag. In the Ubuntu terminal app (R43), from the
repository root, a clean tree, one command each:

- **B1** the gate of the current baseline:
  ```
  B=d416d11eb5cc2b6a2f17625928207ded5acaa909; D=$(mktemp -d); git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"; python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B"; echo "exit=$?"; rm -rf -- "${D:?}"
  ```
- **B2** the proposal, regenerated and compared:
  ```
  python3 -I checker/check.py baseline docs/evidence/T-03c/runs/lab-20261116T222413Z --rows C1,C2,C3,C4,C5,C6,C7,C8,C9,I1,I2 --guard host/src_stamp.py --guard tests/host/sim_replay.c --guard host/baseline_gate.py --guard target/include/lab_judge.h --guard host/freeze_check.py | diff - docs/evidence/T-01c/proposed-baseline.json && echo SAME
  ```
- **B3** the new baseline commit:
  ```
  cp docs/evidence/T-01c/proposed-baseline.json tests/baseline/verdicts.json && git add tests/baseline/verdicts.json && git commit -m "owner: T-01c verdict baseline" && git rev-parse HEAD
  ```
- **B4** its gate, with every earlier verdict record:
  ```
  B=$(git rev-parse HEAD); D=$(mktemp -d); git show "$B:host/baseline_gate.py" > "$D/baseline_gate.py"; python3 -I "$D/baseline_gate.py" --repo . --baseline-commit "$B" --previous 52c59b5:tests/baseline/verdicts.json --previous 8d32963:docs/evidence/T-05/verdicts/lab-20261114T043339Z/matrix.json --previous 4552fdc:tests/baseline/verdicts.json --previous 61385e5:tests/baseline/verdicts.json --previous 2dbbe4a:tests/baseline/verdicts.json --previous 60132b2:tests/baseline/verdicts.json --previous dac28f4:tests/baseline/verdicts.json --previous d416d11:tests/baseline/verdicts.json --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-reference-20261117T045233Z/matrix.json --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T045803Z/matrix.json --previous 8911cd1:docs/evidence/T-04b/verdicts/matrix-plain-20261117T050323Z/matrix.json --previous 7b2170e:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T165358Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-reference-20261117T223046Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-logblock-20261117T223608Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-plain-20261117T224144Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json --previous f19a98a:docs/evidence/T-04b/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json --previous 5bd9abd:docs/evidence/T-04b/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json --previous fd430c2:docs/evidence/T-04b/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/lab-20261114T043339Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-reference-20261117T223046Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-1-20261117T224649Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-2-20261117T225154Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-ai-patch-3-20261118T032550Z/matrix.json --previous 0939642:docs/evidence/T-04c/verdicts/matrix-contract-only-1-20261118T044640Z/matrix.json --previous a62120b:docs/evidence/T-04c/verdicts/lab-20261118T222336Z/matrix.json --previous 61384c1:docs/evidence/T-04d/scope2/verdicts/lab-20261119T173829Z/matrix.json --previous 61384c1:docs/evidence/T-04d/scope2/verdicts/matrix-reference-20261119T175128Z/matrix.json --previous 61384c1:docs/evidence/T-04d/scope2/verdicts/matrix-logblock-20261119T175705Z/matrix.json --previous dc4e33a:docs/evidence/T-04d/verdicts/lab-20261119T173829Z/matrix.json --previous dc4e33a:docs/evidence/T-04d/verdicts/matrix-reference-20261119T175128Z/matrix.json --previous dc4e33a:docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z/matrix.json; echo "exit=$?"; rm -rf -- "${D:?}"
  ```

What each must print, rehearsed in a throwaway clone of `64c3c7e` plus the proposal as a scratch commit
(`bash docs/evidence/T-01c/baseline_rehearsal.sh`, `41a99540…b948e482`: it takes the four lines above from this file
and runs them; record `baseline-rehearsal/rehearsal.txt`, the lines it ran `baseline-rehearsal/B1.cmd`-`B4.cmd`):
- B1: `GATE FAIL: guarded file host/src_stamp.py changed or is gone in HEAD's snapshot (baseline 746957d9b7c4, now
  6fe4766ca63e)`, the same line for `the working copy`, `baseline gate: FAIL (2 finding(s); …)`, `exit=1`. That is the
  card's expected finding; any other `GATE FAIL` line stops the steps.
- B2: `SAME`.
- B3: git's commit line and the new commit's hash.
- B4: one line `previous <record>: <n> of <n> cells equal` for each of the 34 records (32, 8, ten of 55, twenty-one of
  25, 10), lines naming guarded files changed since a record and rules new since it (not findings), no `GATE FAIL`
  line, the last two lines `baseline gate: PASS (every row equal, every guarded file unchanged before and after the
  checker ran)` and `exit=0`.
The rehearsal's first run (`baseline-rehearsal/run1-harness-fault.txt`) ran nothing: the script read each step's line
with a path relative to the repository after changing into the clone, so `bash -c` got an empty string and exited 0.
It was fixed to read the line first and refuse an empty one; the record above is the second run. The steps were not
run by the builder in this repository; only the owner writes `tests/baseline/`. The commit message in B3 has no
ruling number: the lead may give one.

### Tests
Every builder commit's suite exited 0 (A5): plan `5ddd71a` host 1384 + tools 56/35/31/62/42/7, hero 56; red `fcb7ac7`
1411 run, 35 failed (the red set), tools and hero passed; green `218ea91` 1411 + tools, hero 56, 0 failed (in the
clone holding its tree); stop 3 `b07d8ae` the same, two runs (`suite-stop3.txt`). This report's commit adds R269's
check to `test_l2_patch` and changes no other test: `suite-report.txt`, written after its suite ran.

### Tool versions and exact command lines
- QNX SDP 8.0: base package `8.0.0.00141T202311271501L`, gcc package buildversion `8.0.500`; compiler
  `x86_64-pc-nto-qnx8.0.0-gcc (QNX8.0.0-rfe1c11236e8a392fdc575fe111bbc8aa4f10d82b-500) 12.2.0`; qcc package
  `com.qnx.qnx800.host.linux.x86_64.qcc 8.0.0.00121T202510081309L`; the SDP's GNU Make 4.4.1
  (`…build.thirdparty 0.0.1.00282T202404151301L`) in the owner's build, the system's GNU Make 4.3 in the sandbox;
  `ntox86_64-readelf` GNU Binutils 2.43.0. QEMU: not run by this card (the lock's QEMU line is unchanged).
- git 2.43.0 (`/usr/bin/git`, the lock's line), Python 3.12.3, host Linux 6.18.58.1-microsoft-standard-WSL2 x86_64.
- The commands are in each record's header: `rerun.sh`, `oldtests.sh`, `w1/loop.sh`, `a2.sh`, `a2_trial.py`,
  `l2order.sh`, `baseline_rehearsal.sh`, the suite records, `a2/a2-check-r270.txt`, `proposal-diff.txt`.

### Hashes (SHA-256)
- Tools in the owner's stamp and manifest: git `eb54b535…e22201`, qcc `97beb779…d9fc33`, the SDP's make
  `d22477d6…f7f45e`, mkqnximage `39089b2b…f965a`, mkifs `4c48513a…6e0fb2` (each also matched to its SDP package
  descriptor by `build_tools.py sdp-tool`); the system's make `d78b8f1d…afa965` (`a3.txt`).
- The 24 programs: `a2/new-bin.txt`, equal to T-04d's manifest (`a2/vs-t04d-result.txt`). The owner's stamp
  `35f80501…8e9ed305`, manifest `db53c5cb…f2869af2b8`.
- Scripts: `rerun.sh` `8949d717…`, `oldtests.sh` `f7807732…`, `w1/loop.sh` `c29ba1bf…`, `w1/one.py` `ca7b48a6…`,
  `w1/gate_keep.py` `005962b6…`, `a2.sh` `73332ff0…`, `a2_sections.sh` `9f838080…`, `a2_check.py` `e7256c4e…` (the
  owner's run) and `b320165a…` (R270), `a2_trial.py` `b0a7192d…`, `l2order.sh` `e2b3c6ae…`,
  `baseline_rehearsal.sh` `41a99540…`. `test_l2_patch.py` with R269's check `f074116d…`.
- The proposal `d9a76f4e…085c63`; the owner's baseline `tests/baseline/verdicts.json` `3c26d9f7…6b29ff`.

### Commit
This report's commit (named in the hand-off), on `64c3c7e`. Not pushed.

### Model / effort used, and any escalation
Opus 5.5, as the card names (the plan's header; xhigh effort is the owner's setting, which the builder does not read).
This session (NEXT 18-19): `claude-opus-5-5`, no compaction. NEXT 17's session: its stop marker was set at 05:07Z,
after its last commit (R269). No escalation.

### Assumptions every verdict depends on
- The SDP's package descriptors (`~/qnx800/.packages/metadata`) list the vendor's SHA-512 for each file; their
  `package.sig` signatures are not checked.
- `QNX_HOST` names the owner's SDP; nothing checks that (plan 6). The stamp records it (`qnx_host=`).
- The lock's `git` line names the git the owner approved (R268); a git upgrade fails T20 until a new line is approved.
- The owner's runs were in a shell without GIT_* variables (the loop's record says `none`; `a2.sh` refuses otherwise).
- In emulation and on this host only: no timing result is claimed by this card.

### UNVERIFIED (not run or not checked)
- Item 5 end to end: a lab run's manifest written by the new Makefile and read by `qemu-run.sh`, `evidence.py` and a6
  (R268 Q8).
- That a program `elf-check` passes runs on QNX, or that qcc made it: the check reads headers only.
- That qcc makes no PATH lookup (F6 is its configuration); the build recipes' PATH is `/usr/bin:/bin` (E1) either way.
- Whether a tool with a pinned hash behaves as its version says; the SDP, the C library and QEMU (the card's list).
- The owner's B1-B4 (rehearsed only). The exit statuses of the owner's `loop.sh` and `a2.sh` (not in their records;
  by their last lines, 0 and 1).
- P01c-W1's cause (H1-H4).

### Deviations from the card and open questions
- Deviations, each stated where it happened: NEXT 17's outputs re-run, not copied (`stop-3.md` 1); the W1 loop's
  clone, `--repo`, `--commit` and record folder (`stop-3.md` 4); evidence tools beyond plan 4 and 5 (`oldtests.sh`,
  `a2_check.py`, `a2_sections.sh`, `a2_trial.py`, `l2order.sh`, `baseline_rehearsal.sh`, `proposed-baseline.json`);
  `test_l2_patch`'s module docstring corrected with R269's change (it still claimed the reverse check that 218ea91
  dropped: a stale claim, T-01 M5).
- Open questions for the lead: B3's ruling number; B4 also lists T-04d's six verdict records (both its `scope2/verdicts`
  and `verdicts` copies), which T-04d's own baseline steps, made before them, did not (all pass in the rehearsal); the owner's shell has an open-file limit of 10240 against the
  sandbox's 1048576 (both loops passed; a fact for P01c-W1's H1, not a finding).

### Findings and limits
- **The A2 check script's `make_id` fault (R270):** found by the owner's run, which used the SDP's make; my sandbox
  trial covered only the system's. Fixed and shown red then green (`a2-trial/r270-old-check.txt`: 23 of 26, the old
  check failing the SDP-make case and passing two wrong pairs; `r270-fixed-check.txt`: 26 of 26).
- **R269's order check** (`l2order/l2order.txt`): with `PATHMAP` and `PATHMAP_RECORD` swapped in a scratch Makefile,
  the R269 form fails naming `PATHMAP_RECORD := -ffile-prefix-map=<repo>=.` and HEAD's form passes; restored, it
  passes. The context lines stay unchecked: scope 3 rewrote the patch's context line `QCC := qcc` in the Makefile (the
  committed patch file is unchanged, R269).
- Limits kept from the plan (section 6): a planted make (deferred, 1.4: the make that reads the Makefile can skip any
  check in it); PATH lookups outside the build recipes (`$(shell cat locks/card)`, `host-test`'s gcc and python3,
  `hero-test`'s nodejs); other git callers (the baseline gate, a6, `verify_compare.py`, `verify.sh` and
  `verify_report.py`, the judge path, by design: Q1); the files mkqnximage sources from its own folder.
- "None known in what has been tested": the honest build's 24 programs are byte-identical to T-04d's under the
  conditions of A2 only.

### Mistakes this round
- NEXT 17: `test_t04e_verify_reports` failed in the working tree before the green commit (a new module against a
  committed one); the suite was run in a clone holding the exact tree, and the tree ids were compared (`stop-3.md` 2).
- Stop 3: a2.sh's first trial found two faults (a stray `sha256sum` message, an empty value), fixed; one.py's display
  of a path-less object, fixed; a case count written as 19 instead of 17, corrected before the suite.
- NEXT 19: the `make_id` condition (above); the baseline rehearsal's first run, which ran nothing (above); two of my
  own counting commands miscounted (an awk `NR` over the whole log, a grep missing the gate's line prefix), caught by
  reading the lines and redone.

### Lessons for CLAUDE.md (owner applies)
- A trial of an owner script covers each branch the owner's run takes: the owner builds with the SDP's make, the
  sandbox has only the system's (R270).
- A script that reads step commands from files reads them before changing directory and refuses an empty command:
  `bash -c ""` exits 0 and looks like a passed step (T-01c baseline rehearsal, run 1).
- A text scan for the login name matches whole words: a substring scan flags `porcelain` (T-01c stop 3).

### The owner's first step
After the lead's triage: B1, then B2, B3 and B4 above, in the Ubuntu terminal app, a clean tree. Then the Codex round
`t01c-r1` on the close commit (the card; WORKFLOW loop 6), on the owner's approval.
