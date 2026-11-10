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
