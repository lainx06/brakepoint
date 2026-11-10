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
