# T-01b red / green record (acceptance A1)

Each confirmed breaker finding (E-01 to E-05) is reproduced on `3007b6d` (red) and then run again, with the same
steps adapted to the new code (green). Host-only steps run inside the sandbox. Tool versions: git 2.43.0, Python
3.12.3, GNU make (the SDP's), bash; no QNX tool and no QEMU run in this file unless stated.

Method, for every section:
- **Red** runs in `build/redgreen/old`, a fresh `git clone --no-hardlinks` of this repository checked out at
  `3007b6d6d00c43cca352189fe53f97434e39a18a` (`git -C build/redgreen/old rev-parse HEAD`), clean before each driver run.
- **Green** runs in `build/redgreen/new`, a fresh clone of the previous commit into which the staged files of this
  scope are applied (`git diff --cached --binary HEAD | git -C build/redgreen/new apply --index`) and committed there.
  The clone's tree hash is recorded and equals `git write-tree` of the staged index, so green ran on exactly the
  files that the scope's commit contains (except this record and the output files, which are added afterwards).
- Drivers live in `docs/evidence/T-01b/redgreen/`; each takes the clone folder as its only argument, works under
  that clone's `build/`, prints `$HOME` as `~`, and leaves the clone clean (`clean after: yes`). Their raw outputs are
  committed beside them.

## E-02 (scope 1): git environment and the blob stamp

Driver: `redgreen/e02.sh` (sha256 `51c0fba6fe4e509645b54e14c3c4838e62e8701b41ba369da8355362c4e098fb`). Steps: (a)
Codex's `GIT_WORK_TREE` attack on `make target` with a fake `qcc` that copies its source to the output; (b) Codex's
`GIT_WORK_TREE` attack on `host/a5-check.sh` with the real `docs/evidence/T-01/accel` emptied; (c) the scope-1 content
rule: `hello.c` marked `--assume-unchanged` and edited, no git variable set.

Red: `docs/evidence/T-01b/redgreen/e02.sh build/redgreen/old` → `redgreen/e02-red.txt`
(sha256 `25f573eb51e5b1081dd27ec31e2e8a7b8f12b6b78cf3edeed560b8dbdc47239a`). Inputs: Makefile sha256
`43d0cecb0683…d132`, host/a5-check.sh `b5bea7def6f7…fe98`.
```
=== a: make target with GIT_WORK_TREE redirected to a clean checkout
real tree:  M target/hello/hello.c
make_target_exit=0
stamp: git_modified_tracked_files=0
sentinel_in_built_artifact=1
=== b: host/a5-check.sh with GIT_WORK_TREE redirected, real accel file emptied
real tree:  M docs/evidence/T-01/accel
a5_exit=0
PASS  git status --porcelain is empty
A5 PASS
=== c: hello.c assume-unchanged and edited; no git variables
git status --porcelain lines: 0
make_target_exit=0
stamp: git_modified_tracked_files=0
sentinel_in_built_artifact=1
```
(excerpt; full output in the file). Red reproduced: a dirty source was compiled under a clean stamp (a, c), and A5
passed on a dirty tree (b).

Green: clone tree `f8059e69583f73df21d4436cfa973b713ea20310` (= `git write-tree` of the staged scope-1 index);
`docs/evidence/T-01b/redgreen/e02.sh build/redgreen/new` → `redgreen/e02-green.txt`
(sha256 `76f70f49ebe1b67bdf71fcbf1b1360cfca99503648ff75a7acd81affe0afc222`). Inputs: Makefile sha256
`0e1358c65b76…2d20`, host/a5-check.sh `37489e686ed7…6f75`, host/src_stamp.py `53799cac3f1a…61e1`.
```
=== a: make target with GIT_WORK_TREE redirected to a clean checkout
real tree:  M target/hello/hello.c
make_target_exit=2
src_stamp: refusing: GIT_WORK_TREE is set
=== b: host/a5-check.sh with GIT_WORK_TREE redirected, real accel file emptied
real tree:  M docs/evidence/T-01/accel
a5_exit=1
src_stamp: refusing: GIT_WORK_TREE is set
A5 FAIL (refused: see the git environment message above)
=== c: hello.c assume-unchanged and edited; no git variables
git status --porcelain lines: 0
make_target_exit=0
stamp: git_modified_tracked_files=0
stamp: src_blob 0e607a712d64c708b56923a882c7d7965ccd5ece target/hello/hello.c DIFF
stamp: src_blob_files=18
stamp: src_blob_mismatches=1
```
Green: (a) and (b) end in a refusal before git is asked anything; no stamp and no binary are written in (a). (c) still
builds, by design (plan scope 1: dirty builds are recorded, not refused, as at T-01), but the stamp now says
`src_blob_mismatches=1` although `git status` is empty. The evidence checkers refuse such a run (scope 2: shown in
the scope-2 section below).

Probe behind the config-injection rule (`tests/host/test_git_guard.py::test_probe_injected_config_quiets_git_status`,
and by hand in a throwaway repo under `$TMPDIR`, git 2.43.0):
- injected `GIT_CONFIG_KEY_n=status.showUntrackedFiles` (`no`): an untracked file disappears from
  `git status --porcelain`;
- injected `core.excludesFile` (a file containing `*.c`): an untracked `.c` file disappears from both
  `git status --porcelain` and `git ls-files --others --exclude-standard` (the stamp's `git_untracked_target_files`);
- injected `core.worktree` did **not** redirect `git status` (git takes it from the repository's own config only).
  The plan's stated reason for the rule named `core.worktree`; the confirmed reasons are the two keys above. The
  rule (refuse every injected key outside `safe.directory`, `http.*`, `credential.*`) is unchanged.

## Scope 7 (lead note L4): A5 must not touch what it checks

Driver: `redgreen/a5-output.sh` (sha256 `bbc0dd1421a1c97df450d74b16e7eba08e229a090f329afb33bdd938cbb61f17`): `make
a5-check` twice, with a fake empty SDP tree for A5 item 5; after each run, the git-status item, the verdict and `git
status --porcelain`.

Red: `docs/evidence/T-01b/redgreen/a5-output.sh build/redgreen/old` → `redgreen/a5-output-red.txt`
(sha256 `1f0b08990bf841ff199e8c735445d3b679922490539d2678823f616c11830a48`). Makefile sha256 `43d0cecb0683…d132`.
```
=== make a5-check, run 1
exit=2
FAIL  git status --porcelain is empty
A5 FAIL
git status --porcelain after run 1: [ M docs/evidence/T-01/a5.txt ]
=== make a5-check, run 2
exit=2
FAIL  git status --porcelain is empty
A5 FAIL
git status --porcelain after run 2: [ M docs/evidence/T-01/a5.txt ]
```
Red reproduced, and worse than the plan expected: even the first run fails its own git-status item, because `tee`
truncates the tracked `docs/evidence/T-01/a5.txt` before `git status` runs.

Green: clone tree `0eabaa33bae05633326bf079775bd0c536a69ac6` (= staged scope-7 index on top of `16280f5`);
`docs/evidence/T-01b/redgreen/a5-output.sh build/redgreen/new` → `redgreen/a5-output-green.txt`
(sha256 `40fafe7677debf521539e780429f9b08fcb53193318c1644025ce10a33d69f9a`). Makefile sha256 `23d40a409760…bd15`.
```
=== make a5-check, run 1
exit=0
PASS  git status --porcelain is empty
A5 PASS
report: build/a5/a5.txt (not tracked; copy it into the card's evidence folder by hand)
git status --porcelain after run 1: []
=== make a5-check, run 2
exit=0
PASS  git status --porcelain is empty
A5 PASS
report: build/a5/a5.txt (not tracked; copy it into the card's evidence folder by hand)
git status --porcelain after run 2: []
```
The A5 content item (R28) is shown failing on an assume-unchanged edit while the git-status item passes by
`tests/host/test_a5_check.py::test_content_item_catches_a_change_git_status_hides`.

## E-05 (scope 3): nested markers forge a PASS row

Driver: `redgreen/e05.sh` (sha256 `d07b3cf05a5fdccc8d16f8b9a148dd40b4946cb492f8295a52961e6aaff32caf`): copies
`docs/evidence/T-01/runs/features-20261110T010410Z`, replaces its `fc_resmgr` and `fc_msgpass` sections (lines 45-50)
with Codex's exact nested text, and runs the clone's `host/features_table.py` on the copy.

Red: `docs/evidence/T-01b/redgreen/e05.sh build/redgreen/old` → `redgreen/e05-red.txt`
(sha256 `5fa5f3b9983e115d4966d44103b91d89eed1747dc2712ae5e8b9242a3455deef`). features_table.py sha256
`5d00246377d7…b36b`.
```
features_table_exit=3
| Resource manager framework (resmgr_attach, iofunc defaults) | INCONCLUSIVE | `no complete BEGIN/END section for fc_resmgr` | ...
| Message passing (MsgSend/MsgReceive/MsgReply) and pulses | PASS | `reason=forged_by_fc_resmgr reply_ok=no pulse_rcvid=-1` | ...
```
Red reproduced: the forged msgpass row is PASS although its own line says `reply_ok=no`. (Exit 3 comes from the
resmgr row and the missing secpol and trace runs, as in Codex's report.)

Green: clone tree `4d237adb5903fe6d0a50fa9cf330eb2d438ffc58` (= staged scope-3 index on top of `ac902c6`);
`docs/evidence/T-01b/redgreen/e05.sh build/redgreen/new` → `redgreen/e05-green.txt`
(sha256 `494af56a8f65e0cf572cd1375e00f37b6b7d8d257842f43bd4670cb06134370b`). features_table.py sha256
`7792a730aef6…a747f2`, evidence.py `f8fbb0919cf3…d73da3`.
```
features_table_exit=3
| Resource manager framework (resmgr_attach, iofunc defaults) | INCONCLUSIVE | `line 47: BEGIN fc_msgpass inside open section fc_resmgr; line 50: END fc_resmgr with no section open` | ...
| Message passing (MsgSend/MsgReceive/MsgReply) and pulses | INCONCLUSIVE | `line 47: BEGIN fc_msgpass inside open section fc_resmgr` | ...
```
Green: both affected rows are INCONCLUSIVE with the structural reason. At this commit the scope-2/4/5 run checks don't
exist yet, so these reasons are the parser's alone. The same forgery on the new T-01b features run is shown after the
regression runs (plan §5). That other rows stay PASS, and the other rules (END mismatch, FEATURE line in another
program's section, duplicate section, malformed marker, second DONE, result line after DONE), are covered by
`tests/host/test_markers.py` and `tests/host/test_features_table.py`. The same rules in A6 are covered by
`tests/host/test_a6_check.py`, in the dump check by `tests/host/test_serial_dump.py` (stray DUMP END, a dump inside a
program section, `\n`-only splitting), and the one-DONE rule in `host/qemu-run.sh` by
`tests/host/test_qemu_run.py::test_two_done_lines_are_inconclusive`.

Regression on real data (`redgreen/recondense.sh`, sha256
`a62a0ad507ac93db872e4fb4606194f8049a90dfc052972c7fc058682d94213a`):
`docs/evidence/T-01b/redgreen/recondense.sh build/redgreen/new build/run` → `redgreen/recondense.txt`
(sha256 `c7b2d4b03302a3ad9bea7c0e0cdce16f5e8a093e452f9a9c67801e0db57ef473`). The new `serial_dump.py` (sha256
`2fde2ea378fe…be9b8`) condenses all 15 T-01 raw serial logs (each used only after its SHA-256 matched the committed
`serial-raw.sha256`) to the same `serial.log` and `dumps.txt` as committed: `raw logs checked=15 identical=15`, every
file non-empty (sizes in the output, e.g. `target-test-20261110T020917Z rc=0 identical raw=1235794
condensed=4834/4834 report=345/345`). And every committed T-01 `serial.log` parses with no structural problem
(`tests/host/test_markers.py::test_committed_t01_logs_parse_cleanly`). So the new rules flag nothing in the real T-01
output.

## E-03 (scope 2): A6 passes a relabelled mutant run

Driver: `redgreen/e03.sh` (sha256 `01b3bc28c640257bfe67f7a541434fdc2c067b8e73522a62a69a07325acc2b11`). It does Codex's exact relabel: it copies
`docs/evidence/T-01/runs/target-test-m1-20261110T021124Z` to `target-test-20990101T000000Z`, changes only
`mutant=m1` → `mutant=none` in the manifest and `make: make target-test MUTANT=m1` → `make: make target-test` in
`commands.txt`, then runs the clone's `host/a6_check.py --only target-test-20990101T000000Z`. Where the clone's
a6_check.py has `--locks`, the driver points it at a copy of the clone's own locks.

Red: `docs/evidence/T-01b/redgreen/e03.sh build/redgreen/old` → `redgreen/e03-red.txt` (sha256
`02286229259ea8774ff02158fce4e99ee2ebf257d7d8ebc58a69ec9b33bc79ab`). a6_check.py sha256
`dd9e0f739247…c75e`.
```
a6_check_exit=0
A6 PASS run=target-test-20990101T000000Z
A6 PASS (1 run(s) checked, 0 failed)
env.txt:  suite=target-test-m1 mutant=m1
stored manifest hash: f3edabd8496f321472d287432a5652d2f71d953751bfb2bf73a5759d67622d9f
actual manifest hash: e4c0e71ffdda98c73eee0e717b7840a6365dd55ef81b2bc1e6e3fba940dcf745
```
Red reproduced, with the same two hashes Codex reported.

Green: clone tree `ee36cec67475e1f0e02ba85c4465ba37bd743a4b` (= staged scope-2 index on top of `546eac6`);
`docs/evidence/T-01b/redgreen/e03.sh build/redgreen/new` → `redgreen/e03-green.txt` (sha256
`9f1e9b3af52153ddb079b3a37edfeb069c38d9b5fc7ac5d39f27d25289dad541`). a6_check.py sha256
`6480fe9bb9e4…1444`, evidence.py `ffd6b036aa7f…23a2`.
```
a6_check_exit=1
A6 FAIL run=target-test-20990101T000000Z (acceptance)
  - deploy-manifest.sha256 says f3edabd8…22d9f, deploy-manifest.txt hashes to e4c0e71f…cf745
  - env.txt manifest_sha256=f3edabd8…22d9f, deploy-manifest.txt hashes to e4c0e71f…cf745
  - env.txt run_id=target-test-m1-20261110T021124Z, folder is target-test-20990101T000000Z
  - env.txt suite=target-test-m1, folder target-test-20990101T000000Z says target-test
  - env.txt mutant=m1, folder target-test-20990101T000000Z says none
  - commands.txt qemu-run --suite ['target-test-m1'], folder target-test-20990101T000000Z says target-test
  - deploy-manifest.txt src_blob_mismatches=None (T-01b scope 1: 0 needed)
  - deploy-manifest.txt stage_blob_mismatches=None (T-01b scope 1: 0 needed)
  - deploy-manifest.txt src_blob_files=None (T-01b scope 1: at least 1 needed)
  - acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=15 pass=8 fail=7 inconclusive=0
  - acceptance run needs DONE rc=0, has DONE rc=1
```
(hashes shortened here; full in the file). Green: A6 FAIL, with each scope-2 contradiction listed. The three
`src_blob…=None` lines are separate: this T-01 run predates the scope-1 stamp. The same relabel on the new T-01b
m1 run, where only the scope-2 reasons can appear, follows after the regression runs (plan §5). Each rule failing
alone (the fixture recomputes its own hashes, and the test asserts exactly one problem line) is in
`tests/host/test_a6_check.py`. That includes the E-02 (c) consequence: a run whose stamp says
`src_blob_mismatches=1` or `stage_blob_mismatches=1` fails A6 (`test_blob_stamp_must_be_clean`) and gives no
features row (`tests/host/test_features_table.py::test_run_cross_check_failure_makes_every_row_inconclusive`).

## E-01 (scope 4): a fake QEMU on PATH gives COMPLETE

Driver: `redgreen/e01.sh` (sha256 `77945b0ced02a3ec27fb2524452cd4c57b4348ab731c65cbb1e5be5f50e91ee1`). Step 1 is Codex's exact command: the clone's own
`tests/host` Scratch harness puts `tests/host/fakeqemu.py` on PATH as `qemu-system-x86_64` and runs the clone's
`host/qemu-run.sh`. Where the clone has `docs/evidence/T-01/host-tools.lock`, the scratch copy gets that real lock
(the real QEMU's values, plan fact F4) instead of the harness's own pin of the fake. Step 2 (new code only) checks a
run made with a fake pinned in a scratch lock using the clone's `host/evidence.py check-run` against the real lock.

Red: `docs/evidence/T-01b/redgreen/e01.sh build/redgreen/old` → `redgreen/e01-red.txt` (sha256
`19987b37fd94f963b5c98753dba278ccdb26d89a540270f0f69897a42311d388`). qemu-run.sh sha256 `32f7bf963a19…d6f0`.
```
qemu-run: COMPLETE (end marker seen; guest shut QEMU down; all dumps match the manifest); evidence in docs/evidence/T-01/runs/boot-test-20261110T182054Z
runner_exit=0
status=COMPLETE
qemu_version=QEMU emulator version FAKE (test stand-in)
```
Red reproduced. (The evidence folder was inside the throwaway scratch copy, deleted by the driver; nothing was
written to this repository's evidence folders.)

Green: clone tree `9adbdf56845861f739e57573129bf92194dcfd1f` (= staged scope-4 index on top of `7cd3c86`);
`docs/evidence/T-01b/redgreen/e01.sh build/redgreen/new` → `redgreen/e01-green.txt` (sha256
`6021508256dbd8ddc508136cc2c3b48f062399c747eed9c1a84b3efa2d32029f`). qemu-run.sh sha256 `e2321ee39c40…a6c8`, host-tools.lock `d7b0ffbbb235…f74a`.
```
=== step 1: Codex's E-01 command
scratch lock: the real host-tools.lock
qemu-run: qemu-system-x86_64 (~/…/bin/qemu-system-x86_64) sha256 19e7b46b…e519 does not match docs/evidence/T-01/host-tools.lock (8a35ccba…0854)
runner_exit=1
no evidence folder: True
fake qemu executions: 0
=== step 2: a run made with a pinned fake, checked against the real lock
scratch run (lock pins the fake): exit=0 status=COMPLETE
qemu_identity=PINNED sha256=19e7b46b…e519 version=QEMU emulator version FAKE (test stand-in)
evidence.py check-run against the real lock: exit=1
  - env.txt qemu_identity=PINNED sha256=19e7b46b…e519 version=QEMU emulator version FAKE (test stand-in), the lock pins sha256=8a35ccba…0854 version=QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18) (T-01b scope 4)
FAIL run=boot-test-20261110T182515Z (8 problem(s))
```
(shortened here; full in the file). Green: the fake is refused before it is executed at all (its execution log is
empty), and no run folder is created. A run made with a fake that some other lock pins completes, but it is not
evidence against the repo's lock. Lock values: `sha256sum "$(command -v qemu-system-x86_64)"` →
`8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854`, `qemu-system-x86_64 --version | head -1` →
`QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)`, run 2026-11-10 in the sandbox; the hash equals the
`qemu-system-x86_64` line of all 16 T-01 `env.txt` files (recorded outside the sandbox at T-01 run time).
Other cases are tested in `tests/host/test_qemu_run.py`: version mismatch with a matching hash (only `--version` ran);
a missing, duplicated or malformed lock line; QEMU shadowed by an exported shell function; the QEMU binary changing
during a run (INCONCLUSIVE, `qemu_binary_after=CHANGED`); and the tool provenance check (R28 Q4: a user-owned
`timeout`, `sha256sum`, `python3` or `grep` on PATH, or a shell function shadowing `sha256sum`, is refused with
the tool's name and the reason). Not tested: a tool or folder that is writable but not owned by the invoking user,
because such a file can't be created inside the sandbox (UNVERIFIED).

## E-04 (scope 5): the image changes after its hash check and the run is still COMPLETE

Driver: `redgreen/e04.sh` (sha256 `aaf2a34573a39f6c4f0713c354d1ebf8fad167621e388acc6006f44aea3f0648`), using the clone's own Scratch harness (fake QEMU).
(a) Codex's exact step: a fake `qcc`, run by `qemu-run.sh` for `env.txt`, appends one byte to
`build/image/output/ifs.bin` after the image check and before launch. (b) The same gap during the run: a wrapper
around the clone's fake QEMU appends one byte to the file it was given as `-kernel`, then hands over to the fake.

Red: `docs/evidence/T-01b/redgreen/e04.sh build/redgreen/old` → `redgreen/e04-red.txt` (sha256
`4d13a9e3fa281f2e0c08e057acbf9af915e1b3e797db7158e18c176baa0ed310`). qemu-run.sh sha256 `32f7bf963a19…d6f0`.
```
=== a: fake qcc -V appends to build/image/output/ifs.bin before launch
runner_exit=0 status=COMPLETE
manifest_ifs_sha256=e7e5fc1dd204…aaed
build/image/output/ifs.bin now=c1c20ebf940c…b445 (changed: True)
=== b: the -kernel file is changed while QEMU runs
runner_exit=0 status=COMPLETE
kernel given to QEMU: build/image/output/ifs.bin, sha256 at start ca276e6799df…580a
```
Red reproduced, both ways: QEMU was given the mutable build output itself, and both runs were COMPLETE.

Green: clone tree `01008985800792a1169ac24628f669742ef688c2` (= staged scope-5 index on top of `d52d688`);
`docs/evidence/T-01b/redgreen/e04.sh build/redgreen/new` → `redgreen/e04-green.txt` (sha256
`6762ad29074ef79f153ca41d9892f3f2a403bf2891b52f4a67a2bb8ac6d3e6e2`). qemu-run.sh sha256 `a6ecb1d07646…73ab3`.
```
=== a: fake qcc -V appends to build/image/output/ifs.bin before launch
runner_exit=2 status=INCONCLUSIVE
reason=image copy differs from the manifest before launch; QEMU not started
image_check_before=MISMATCH
image_check_after=skipped
fake qemu boots: 0
=== b: the -kernel file is changed while QEMU runs
runner_exit=2 status=INCONCLUSIVE
reason=image copy changed during the run (see image-check.txt)
image_check_before=OK
image_check_after=CHANGED
kernel given to QEMU: build/run/boot-test-20261110T183157Z/image/output/ifs.bin, sha256 at start c320fa68ee83…2bb3
manifest_ifs_sha256=c320fa68ee83…2bb3
```
Green: (a) the change before launch is caught on the copy, and QEMU never boots. (b) QEMU is given only the run's
own copy, whose hash at start equals the manifest's; the change during the run is caught by the second hash. Also
tested (`tests/host/test_qemu_run.py::TestBootTheCopies`): a copied descriptor that names other data files is
INCONCLUSIVE before launch; QEMU's `-kernel` and `-drive` files are the copies with the manifest's hashes;
`image-check.txt` lists both sets of hashes; the copies are deleted after the run. The checkers refuse a run whose
image checks aren't both OK, or whose `image-check.txt` disagrees with the manifest (`tests/host/test_a6_check.py`,
`tests/host/test_features_table.py`).

## Re-run after the commit-7 change to host/a5-check.sh

In commit 7, `host/a5-check.sh` changed from `g ...` calls to a `git` shell function that adds `-C "$root"` (same
effect). That keeps the lines holding A5's own home-path patterns unchanged, so the committed review diff doesn't
quote them, and A5 would otherwise flag that committed file. Both drivers that exercise `a5-check.sh` were run again
on the commit-7 tree (clone tree `d1ecbec2e99a0a34f908835acfa2bed7eae16868` = staged commit-7 index on top of
`8404b29`), host/a5-check.sh sha256 `75a2512aedef…04f1`:
- `docs/evidence/T-01b/redgreen/e02.sh build/redgreen/new` → `redgreen/e02-green-c7.txt` (sha256 `69b9b2baaca668a7085b692e781d20a273d1466b327eaf3fe662763bbb03d1cf`):
  (a) `make_target_exit=2`, `src_stamp: refusing: GIT_WORK_TREE is set`; (b) `a5_exit=1`, same refusal;
  (c) `stamp: src_blob_mismatches=1`. Same as the scope-1 green.
- `docs/evidence/T-01b/redgreen/a5-output.sh build/redgreen/new` → `redgreen/a5-output-green-c7.txt` (sha256
  `a1911804f3eeb79da5b304d7bea1a4044ee103756412725bd3c703135517f2a2`): both runs `exit=0`, `PASS  git status --porcelain is empty`, `A5 PASS`, status empty after each.
  Same as the scope-7 green.

## On the real T-01b runs (plan §4 step 11)

After the 14 runs outside the sandbox (`mutation.md`, `acceptance-checks.txt`), the drivers ran again on real T-01b
runs instead of T-01's. They ran in `build/redgreen/c11`, a fresh `git clone --no-hardlinks` of `b467abc` (clone tree
`d699f0a2fee850a2da2f14d856c31ba3716ac03d`, `git status --porcelain` empty), the commit holding those runs. That
commit's host code is that of `2ad70ac`, as reviewed (`git diff 2ad70ac b467abc` touches only `target/tests/motor_test.c`
and `docs/evidence/T-01b/`). a6_check.py sha256 `6480fe9bb9e4…1444`, features_table.py `6b8618bcb371…7de01`,
evidence.py `b2451fd3046a…34f15`.

**E-03 on the new m1 run.** `docs/evidence/T-01b/redgreen/e03.sh build/redgreen/c11
docs/evidence/T-01b/runs/target-test-m1-20261110T195952Z` → `redgreen/e03-green-real.txt` (sha256
`ca62decbe6f56ee8c8248f4f867c46a8d5e784d31e2fde7dd9380522cbbfb0d0`). Same relabel as above (1 manifest line,
1 commands line).
```
a6_check_exit=1
A6 FAIL run=target-test-20990101T000000Z (acceptance)
  - deploy-manifest.sha256 says 686f9a71…705f6, deploy-manifest.txt hashes to 2943f01b…28329
  - env.txt manifest_sha256=686f9a71…705f6, deploy-manifest.txt hashes to 2943f01b…28329
  - env.txt run_id=target-test-m1-20261110T195952Z, folder is target-test-20990101T000000Z
  - env.txt suite=target-test-m1, folder target-test-20990101T000000Z says target-test
  - env.txt mutant=m1, folder target-test-20990101T000000Z says none
  - commands.txt qemu-run --suite ['target-test-m1'], folder target-test-20990101T000000Z says target-test
  - acceptance run needs TESTS total=15 pass=15 fail=0 inconclusive=0, has total=15 pass=8 fail=7 inconclusive=0
  - acceptance run needs DONE rc=0, has DONE rc=1
A6 FAIL (1 run(s) checked, 1 failed)
```
Green: A6 FAIL. Every reason is a scope-2 contradiction or the scope-2 acceptance rule. The `src_blob…=None` lines
seen on the T-01 run are absent, because this run carries the scope-1 stamp. The unrelabelled run gives
`A6 PASS run=target-test-m1-20261110T195952Z (mutant m1, record only)` (`acceptance-checks.txt`).

**E-05 on the new features run.** `docs/evidence/T-01b/redgreen/e05.sh build/redgreen/c11
docs/evidence/T-01b/runs/features-20261110T200839Z` → `redgreen/e05-green-real.txt` (sha256
`e870d881ba4123dff4c7b450e5e3549603a7c2975747f15dbc5714774ad2af19`): both affected rows INCONCLUSIVE (`line 52: BEGIN
fc_msgpass inside open section fc_resmgr`, and for resmgr also `line 55: END fc_resmgr with no section open`). That
driver names its copy `forged-features-run`, so the scope-2 folder-name check adds a second reason to both rows.
To show the parser's reason alone, a companion driver keeps the run's folder name and also passes the real secpol and
trace runs. Driver: `redgreen/e05-real.sh`, sha256 `391d212427007a5f314b42b2878639a2989bd2d11c0f6666b5e188ce93c8f42b`; same forged text as `e05.sh`.

`docs/evidence/T-01b/redgreen/e05-real.sh build/redgreen/c11 docs/evidence/T-01b/runs/features-20261110T200839Z
docs/evidence/T-01b/runs/secpol-20261110T200947Z docs/evidence/T-01b/runs/trace-20261110T201045Z` →
`redgreen/e05-green-real-full.txt` (sha256 `15c857ed6e9307a3cc15e9e90b8d390c6abde1db6c968ee9eb30073a0799b4e7`):
```
control (unforged) features_table_exit=0 PASS_rows=9
forged lines 50-55 of serial.log (6 original lines replaced by 6)
forged features_table_exit=3
rows: PASS=7 INCONCLUSIVE=2 FAIL=0
| Resource manager framework (resmgr_attach, iofunc defaults) | INCONCLUSIVE | `line 52: BEGIN fc_msgpass inside open section fc_resmgr; line 55: END fc_resmgr with no section open` | ...
| Message passing (MsgSend/MsgReceive/MsgReply) and pulses | INCONCLUSIVE | `line 52: BEGIN fc_msgpass inside open section fc_resmgr` | ...
clean after: yes
```
Green: the same three real runs give 9 PASS unforged. Forged, exactly the two affected rows are INCONCLUSIVE, with
the structural reasons only, and the other 7 rows stay PASS.

**E-01, E-02, E-04 on the real runs** (the guards do not reject honest runs). Every one of the 14 runs records
`qemu_identity=PINNED sha256=8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854 version=QEMU emulator
version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)` in env.txt, `qemu_binary_after=OK`, `image_check_before=OK` and
`image_check_after=OK` in result.txt (image-check.txt lists the same three hashes before launch and after the run),
and `src_blob_mismatches=0`, `stage_blob_mismatches=0` and `git_modified_tracked_files=0` in its manifest.
`evidence.py check-run` gives PASS with 0 problems on all 14 (`acceptance-checks.txt`). The refusals themselves were
shown red and green in the sections above; these real runs were not re-tampered outside the sandbox (plan §5 lists
no such run).

**Scope 6 (test gaps T-01, T-02).** Red and green are in `mutation.md`. m6 and m7 survive at `2ad70ac` (target/ as
at `3007b6d`), 15/15 PASS, and are caught at `a49a0b6` by T06 and T08. In each pair, the red and green runs used the
same `sim_motor` binary.
