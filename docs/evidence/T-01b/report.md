## T-01b report

Card: T-01b, "Hardening after the T-01 breaker round". Builder: Opus 5.5 / xhigh. Base `3007b6d`. Plan and rulings
R28 and R29: `docs/evidence/T-01b/plan.md`. Nothing has been pushed.

| Step | Exit code | Result |
|---|---|---|
| Plan | - | `74f910d`; approved with R28 |
| Scope 1 (E-02) git guard, blob stamp | 0 | `16280f5`; red/green in `redgreen.md`; `make host-test` PASS (143 tests) |
| Scope 7 (L4) A5/A6 output under `build/` | 0 | `ac902c6`; red/green; host-test PASS (150) |
| Scope 3 (E-05) one marker parser | 0 | `546eac6`; red/green; T-01 raw logs re-condense identically (15/15); host-test PASS (182) |
| Scope 2 (E-03) run cross-checks | 0 | `7cd3c86`; red/green; host-test PASS (200) |
| Scope 4 (E-01) QEMU pin, tool provenance | 0 | `d52d688`; red/green; host-test PASS (214) |
| Scope 5 (E-04) boot checked copies | 0 | `8404b29`; red/green; host-test PASS (220) |
| Review package (R1, R26) | 0 | `2ad70ac`; `review-r1-r26.diff` and `motor_test-T06-T08.patch` reviewed by the lead; R29 |
| Red runs m6, m7 (outside the sandbox) | 0, 0 | both COMPLETE, 15/15 PASS: **both survive**; `41c8353` |
| T06/T08 applied (`git apply` of the reviewed patch) | 0 | `a49a0b6`; only `target/tests/motor_test.c`; equals the patch (`apply-check.txt`) |
| Green runs m1-m7 (outside the sandbox) | 0 (x7) | all COMPLETE, **7 of 7 caught**; `b467abc` |
| Regression runs target-test, features, secpol, trace, boot-test | 0 (x5) | all COMPLETE; 15/15; 9 feature rows PASS; hello line; `b467abc` |
| Checks on the real runs, mutation table, this report | 0 | `acceptance-checks.sh` → `acceptance checks: PASS`; this commit |

Acceptance:
- **A1 PASS** (scope: each finding as Codex reproduced it, adapted to the new code; host-side, fake QEMU where the
  finding used one). Red on `3007b6d` and green after each scope commit, each driver run on a fresh clone. Commands,
  output files and hashes are in `docs/evidence/T-01b/redgreen.md`:
  - E-01: `docs/evidence/T-01b/redgreen/e01.sh build/redgreen/old` → `status=COMPLETE`, `qemu_version=QEMU emulator
    version FAKE`. Same driver on the new code → `qemu-run: qemu-system-x86_64 (...) sha256 19e7b46b…e519 does not
    match docs/evidence/T-01/host-tools.lock (8a35ccba…0854)`, `runner_exit=1`, `fake qemu executions: 0`; a run with
    a fake pinned in another lock → `evidence.py check-run` against the real lock: `FAIL`.
  - E-02: `e02.sh` red → `make_target_exit=0`, `sentinel_in_built_artifact=1`, `A5 PASS` on a dirty tree. Green →
    `src_stamp: refusing: GIT_WORK_TREE is set` (make exit 2, A5 exit 1). The assume-unchanged edit gives
    `src_blob_mismatches=1` in the stamp, and the checkers refuse such a run.
  - E-03: `e03.sh` red → `A6 PASS run=target-test-20990101T000000Z`. Green → `A6 FAIL`, every contradiction listed.
    On the real T-01b m1 run (`redgreen/e03-green-real.txt`): `A6 FAIL`, with 8 scope-2 reasons.
  - E-04: `e04.sh` red → both tampering cases `status=COMPLETE`. Green → `INCONCLUSIVE`
    (`image copy differs from the manifest before launch; QEMU not started`, and `image copy changed during the
    run`).
  - E-05: `e05.sh` red → the forged msgpass row `PASS`. Green → both affected rows `INCONCLUSIVE`. On the real T-01b
    runs (`redgreen/e05-real.sh` → `e05-green-real-full.txt`): unforged, 9 PASS, exit 0; forged, `PASS=7
    INCONCLUSIVE=2`, with the structural reasons only.
  - Scope 7: `a5-output.sh` red → `FAIL  git status --porcelain is empty` on the first run. Green → both runs
    `A5 PASS`, tree clean after each.
- **A2 PASS** (scope: one run per mutant, in emulation). Table: `docs/evidence/T-01b/mutation.md`.
  - Red, built at `2ad70ac`, whose `target/` is identical to `3007b6d` (`red-precheck.txt`):
    `make target-test MUTANT=m6` → `TESTS total=15 pass=15 fail=0 inconclusive=0`; `MUTANT=m7` → the same. Both
    survive.
  - Green at `a49a0b6`:
    - m6 → `TEST T06 FAIL single_writer_ebusy second_O_WRONLY_while_OK fd=5 errno=0(expected EBUSY)`;
    - m7 → `TEST T08 FAIL latched_after_expired malformed_11_bytes_rejected_delta=0(expected 1)
      malformed_11_bytes_event_delta=0(expected 1)`;
    - m1-m5 are caught by the same tests as in T-01 (m1: T05 T07 T08 T09 T10 T13 T14; m2: T05; m3: T04 T05 T14;
      m4: T06 T09; m5: T08 T13).
  - For each of m6 and m7, `sim_motor` is the same binary in the red and the green run (`3ec08409cb17…`,
    `a092f6b1b103…`), so only the test changed.
- **A3 PASS** (scope: one run per suite, in emulation, under the assumptions below):
  - `make target-test` → `TESTS total=15 pass=15 fail=0 inconclusive=0`; `EXPIRY_TRIALS measured=20/20
    min_ms=101.540 median_ms=103.871 max_ms=104.256 window_ms=[100,120]`; all 20 `TRIAL T07` motor times within
    [100, 120] ms (`acceptance-checks.txt`).
  - `python3 -I host/a6_check.py docs/evidence/T-01b/runs` → `A6 PASS run=target-test-20261110T200738Z
    (acceptance)`, plus each mutant run `A6 PASS ... (mutant mN, record only)`; `A6 PASS (10 run(s) checked,
    0 failed)`, exit 0.
  - `python3 -I host/features_table.py docs/evidence/T-01b/runs/features-20261110T200839Z
    docs/evidence/T-01b/runs/secpol-20261110T200947Z docs/evidence/T-01b/runs/trace-20261110T201045Z` → exit 0,
    9 PASS rows (`docs/evidence/T-01b/features.md`).
  - `make boot-test` → `hello from crashlab: QNX 8.0.0 x86pc`, `=== CRASHLAB END hello rc=0`;
    `python3 -I host/evidence.py check-run docs/evidence/T-01b/runs/boot-test-20261110T201154Z` → `PASS (0
    problem(s))`, A1 conditions included.
  - All 14 runs: `status=COMPLETE`, dumps OK, `qemu_identity=PINNED`, `qemu_binary_after=OK`,
    `image_check_before/after=OK`, `src_blob_mismatches=0`, `stage_blob_mismatches=0`,
    `git_modified_tracked_files=0`; `check-run` PASS on all 14.
- **A4 PASS**: `make host-test` → `host-test: PASS (227 tests, 0 skipped)` (117 at `3007b6d`). New tests per scope:
  - 1: `tests/host/test_git_guard.py` (26 tests);
  - 2: `tests/host/test_check_run.py`, and the rebuilt `test_a6_check.py`;
  - 3: `tests/host/test_markers.py` (15), plus new cases in `test_features_table.py` and `test_serial_dump.py`;
  - 4: `test_qemu_run.py` `TestQemuPin`, `TestToolProvenance`;
  - 5: `test_qemu_run.py` `TestBootTheCopies`;
  - 6: `tests/host/test_mutants.py` (7);
  - 7: `tests/host/test_a5_check.py`.
- **A5 PASS**: `git diff 3007b6d -- target/motor/sim_motor.c docs/device-contract.md | wc -c` → `0`. Both files are
  present and non-empty: 9910 and 9095 bytes, the same at `3007b6d`. `git diff --stat 3007b6d -- target/` →
  `target/tests/motor_test.c` only (`acceptance-checks.txt`).
- **A6**: this report.
- Repository hygiene (T-01's A5 script, `make a5-check`): it must run outside the sandbox, where git status isn't
  disturbed by the sandbox's placeholder files. That run is the owner's card-close step (below); until then, its
  clean-tree items are UNVERIFIED for this card.

Tests: `make host-test` → `host-test: PASS (227 tests, 0 skipped)`, before every commit of the card.

Tool versions and exact command lines (from each run's `env.txt` and `commands.txt`):
- Host: Ubuntu 24.04.5 LTS, Linux 6.18.54.1-microsoft-standard-WSL2 x86_64; git 2.43.0; Python 3.12.3; the SDP's
  GNU make.
- QNX SDP 8.0 (tree `8.0.0.00141T202311271501L`; owner's reading 8.0.5, R17); qcc 12.2.0, `gcc_ntox86_64`.
- QEMU: `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)`, TCG, run as
  `timeout --kill-after=10 1200 /usr/bin/qemu-system-x86_64 -smp 2 -m 1G -accel tcg -cpu max -drive
  file=build/run/<id>/image/output/disk-qemu.vmdk,format=vmdk,if=ide,id=drv0,snapshot=on -kernel
  build/run/<id>/image/output/ifs.bin -nic none -no-reboot ...` (full line in each run's `commands.txt`; the
  absolute system path is accepted by R29).
- Commands, each outside the sandbox, one approved command per run: `make target-test MUTANT=m6`, `MUTANT=m7` (at
  `2ad70ac`); `make target-test MUTANT=m1` … `MUTANT=m7`, `make target-test`, `make features`, `make secpol`,
  `make trace`, `make boot-test` (at `a49a0b6`). Each was wrapped as `timeout --kill-after=30 1500 make ... >
  build/console/<name>.txt 2>&1` (900 s for boot-test). The console output is committed as each run's
  `make-output.txt`, with `$HOME` replaced by `~`.

Hashes (SHA-256):
- Tools: `qemu-system-x86_64` `8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854` (= the lock);
  qcc `97beb779f030…fc33`; ntox86_64-gcc `85d879fc6b76…2be9`; mkqnximage `39089b2bb5d4…965a`; mkifs `4c48513a9e31…0fb2`.
- Evidence chain at the runs (unchanged since `2ad70ac`):
  - `Makefile` `d4cf4892ffa5013ea5a48c365a6f8ed4fe19a6ae7f0657a54c361121bd04348f`;
  - `host/qemu-run.sh` `d4b27521094a625a28323aec8aba1987e4584763c4c2198c2b9e5cc96f683fee`;
  - `host/serial_dump.py` `2fde2ea378fe3ef6f74401b39994aac5df6fb0d01b51d2aa49545463b13be9b8`;
  - `host/evidence.py` `b2451fd3046a999d8c0605adb42e6fbe357a7d2df70cb4fc58d80ddb9ad34f15`;
  - `host/a6_check.py` `6480fe9bb9e49da1a65f7ee771722740305261f637cf610b3c381ae7ea831444`;
  - `host/features_table.py` `6b8618bcb37186c38baaf3b74c3d164cdae3ccc0dee22be3a4d9836f4047de01`;
  - `host/src_stamp.py` `53799cac3f1a0ee2221d59a218f60fcb96a7779e65fe4beb8964e075383461e1`;
  - `host/a5-check.sh` `75a2512aedefcac02df5429d59f9c75020151852c93072522ffb6d9a62c805f1`;
  - `docs/evidence/T-01/host-tools.lock` `d7b0ffbbb235c70c6e41735ee1648927efcf324e73797e40250ccc1f7d7cf74a`.
- Inputs: `motor_test-T06-T08.patch` `60bc5eab4bd5e810b852798c8bc909c7629d4bbff89c4cc2700546c25ae37115`; `m6.patch`
  `f7fcbf08df70…fd2b`; `m7.patch` `2bd959925b2a…0ece`; `target/tests/motor_test.c` at `a49a0b6`
  `55313b9537dffe1b5f6cec8c44c81ed26ea31c31c3ba8b94fba7e56e6c70f6c9`; `target/motor/sim_motor.c` (unchanged)
  `39ce61ccf372d457a53725a8d6c460a23d6c28fcc52e2baea8136a31f19b9841`.
- Binaries: every binary and image file of every run is in its `deploy-manifest.txt`, and each staged binary is
  confirmed in the guest (`dumps.txt`). Unmutated `sim_motor` `b7c8106b57ef…` equals T-01's reference run. `motor_test`
  `d520d554371f…` is new (T06/T08). The mutant `sim_motor` prefixes are in `mutation.md`.
- Review package: `review-r1-r26.diff` `64d0d1d55062fd1af6784b8c133a6c2cd5a3f8f8b81def05c987e5fb3580a7c1`.

Commit: the commit that adds this report (not pushed). The card's commits are listed in the step table, `74f910d` to
`b467abc`.

Model / effort used, and any escalation: Opus 5.5 / xhigh throughout. No escalation to Fable (no problem failed
twice), so no refusal to report (R28).

Assumptions every verdict depends on:
- Timing figures are in emulation, under these assumptions: QEMU 8.2.2 TCG (`-accel tcg -cpu max`), 2 vCPUs, 1 GiB,
  the WSL2 host listed above, one run per suite or mutant, `ClockPeriod` 1 ms (as recorded in T-01 `features.md`).
- Each verdict comes from one run. A repeat could differ in timing; the trial window and the lease checks were not
  re-run for spread.
- The guards cover PATH, the git environment variables and injected git config, a tampered image or QEMU binary, and
  contradictory evidence files. They do not cover someone who can edit the repo, the locks or the guards (card,
  "What this card does not answer"), or the cases in plan §8 (`BASH_ENV`, `LD_PRELOAD`, exported functions in make's
  recipe shells, unpinned Makefile tool lookups).
- The mutants are the seven one-line patches. Catching them shows these tests detect these faults, not that the motor
  has no others: none known in what has been tested.

UNVERIFIED (not run or not checked):
- The clean-tree items of `make a5-check` for this card: only valid outside the sandbox (owner step below).
- The tool provenance case "writable by, but not owned by, the invoking user": such a file can't be created in the
  sandbox, so it is not tested (the owned-by case is tested).
- The E-01/E-04 tampering steps were run against the fake QEMU in scratch copies only. No tampered run of the real
  QEMU was made: plan §5 lists none.
- Second clone (re-run from a different path) and owner re-runs: not done by the builder (WORKFLOW evidence checks).

Deviations from the card and open questions:
- Red runs were made at `2ad70ac`, not at `3007b6d` itself. `target/` is identical (checked), and the new guards were
  active, as the plan said and the lead's Go ("Red at 2ad70ac") states. Card A2 says "at `3007b6d`": the suite is
  that of `3007b6d`.
- Added beyond the plan (records and checks only, no change to any guard):
  - `red-precheck.txt`, `green-precheck.txt`: HEAD, tracked-file state, free disk and memory before each run;
  - `apply-check.txt`;
  - `acceptance-checks.sh` and `acceptance-checks.txt`: the step-11 checks as one script the owner can re-run;
  - `features.md`: the generated regression table;
  - `redgreen/e05-real.sh`: the E-05 forgery on the real runs with the folder name kept. `e05.sh` names its copy
    `forged-features-run`, which adds a folder-name reason to the two rows; the companion driver shows the parser's
    reason alone, with a 9-PASS control.
- From the review package, accepted in R29: QEMU's absolute system path in `commands.txt`; the `core.worktree`
  correction; `--locks`; `serial_dump.py`'s dependency on `evidence.py`; the two changed test expectations.
- Gate A list (R28 section 8, R29): the Makefile's unpinned tool lookups (`git`, `python3`, `sha256sum`, `qcc`), and
  the SDP's `make` on PATH.
- For T-02 (R28): Q3, the contract text for the REJECT event's `seq` (0 when a command is rejected before its payload
  is read); Q5, move the locks out of `docs/evidence/T-01/`; M-01; M-02.

Mistakes this round:
- `red-precheck.txt` first held `df`'s mount point, an absolute home path. My scan with A5's patterns caught it before
  the commit. The file was rewritten with `$HOME` replaced by `~`, and later records print only the free-space column.
- The first `acceptance-checks.sh` run reported `CHECK FAIL target-test: TESTS total=15 pass=15 ...` on a good run.
  The script anchored a whole-line match on `serial.log`, which keeps the guest's CRLF line ends. I caught it because
  a6_check and the run's own lines disagreed with it. Fixed by stripping CR in that check, and the whole script was
  re-run (`acceptance checks: PASS`). The failing output was not kept.
- Earlier in the card (commits 1-7), listed in `review.md`: the plan's `core.worktree` reason was wrong (a probe
  corrected it); the first review diff quoted A5's own patterns (`a5-check.sh` reworked, drivers re-run);
  `serial_dump.py`'s new import broke the qemu-run scratch tests until `evidence.py` became a required input.

Lessons for CLAUDE.md (owner applies):
- The guest console writes CRLF: strip CR before any whole-line (`^...$`) match on a serial log.
- System tools print absolute paths (`df`, `pwd`, `realpath`). Record only the needed field, or replace `$HOME`
  before committing, and scan staged files with A5's patterns.
- In a red/green mutant pair, record that the mutant binary's hash is the same in both runs: it shows the test change
  alone made the difference.

The owner's first step: outside the sandbox, from the repository root with the SDP environment sourced, run
`make a5-check`, then copy `build/a5/a5.txt` to `docs/evidence/T-01b/a5.txt` and commit it.

Card-close commands for the owner (outside the sandbox, repository root, SDP environment sourced):
```
make a5-check                                   # prints build/a5/a5.txt; expect "A5 PASS"
cp build/a5/a5.txt docs/evidence/T-01b/a5.txt
git add docs/evidence/T-01b/a5.txt
git commit -m "T-01b: A5 run outside the sandbox (owner)"
docs/evidence/T-01b/acceptance-checks.sh        # optional re-run of the step-11 checks; expect "acceptance checks: PASS"
make host-test                                  # optional; expect "host-test: PASS (227 tests, 0 skipped)"
```
Pushing stays the owner's decision.
