# T-04f stop QF2: the package check reads its sources at each package's commit; C1-C11 and D1 applied (R294)

Card `docs/tasks/T-04f.md`, ruling R294 (`88b4837`). NEXT 35 (2026-11-26). Builder: Opus 5.5 / high, same session
(compaction: see the hand-off line). QF2 commit: `1dd684d`; this note is committed after it. No push, no tag,
no QEMU, no network.

## What changed (the QF2 commit)

- `docs/evidence/T-04b/tools/package_check.py` (SHA-256 `f09e890f5d21...`; at HEAD `07d6ca813cf6...`):
  - `PACKAGE_COMMIT`: one fixed full hash per package, each with its reason in a comment, no lookup at run time:
    `ai-scene` `80ea20693750b3c6c6872f576f5eadef7be9efb5` (T-04b R137, the package's last change) and `contract-only`
    `52027b5da8232450c0af29fdd2bf07a56f6f6488` (T-04b scope 3 and 4, its only commit). Each is the last commit that
    changed that package's folder or its `<kind>.sha256` (`git log -1 -- <folder> <listing>`; test P3 checks it).
  - Each copied file's expected bytes are its source at that commit (`git --no-replace-objects -C <repo> show
    <commit>:<path>`), with plain.c's label block and ctrl_rule.h's two ruled texts left out as before. The R137 code
    check of ctrl_rule.h also reads the lab header at that commit (for the lead: it no longer follows later edits of
    `target/include/ctrl_rule.h`, as R294 asks of every copied file).
  - git is the git on PATH, run with every `GIT_*` variable removed and no system or global config (R43), as
    `verify.sh` and `host/a6_check.py` do; the pinned git refuses a caller with `GIT_*` set, which the sandbox's
    suite has. A git that cannot run or cannot read the commit prints `package sources: ...` and the file's byte check
    FAILS (test P4).
  - One printed line per run, `package sources: read at commit <hash>, the commit that committed the <kind> package`.
    The CHECK lines keep their text, so no existing assertion changed; the listing check (`<kind>.sha256`) is unchanged.
- `docs/evidence/T-04f/tools/test_t04f_package_check.py` (new; SHA-256 `4a43a39e1053...`), run by `make host-test`
  (every `docs/evidence/*/tools` folder). Each case runs this checkout's T-04b tools inside a scratch clone
  (`git clone --shared --no-checkout`, only the paths the check reads), so nothing of the repository is written:
  P1 both packages pass with the two docs edited in the clone; P2 a one-byte change to the contract-only package's
  copy of each doc, with the listing remade, fails that doc's byte check and only it; P3 each package names its commit,
  the last that changed it; P4 with no git on PATH every byte check fails and the check exits 1.
- `docs/controller-guide.md` (C1-C11) and `docs/device-contract.md` (D1): `proposed-c-d.diff` applied with
  `patch -p1` (SHA-256 after: `bb9872c4c387...`, `41b498638d96...`, the hashes stop-a7.md gave).

## Red, green and a mutant (`qf2-redgreen.txt`, made by `qf2-redgreen.sh`; each a fresh clone of `88b4837`)

- **Red** (HEAD's tool, the new test and the edited docs copied in): P1, P3 and P4 FAIL, P2 passes (a changed copy
  failed under the old form too); `package_check.py contract-only` prints `CHECK FAIL controller-guide.md is
  docs/controller-guide.md, byte for byte`, the same for device-contract.md, exit 1.
- **Green** (the working tree's tool, test and docs): `host-test (docs/evidence/T-04f/tools): PASS (4 tests, 0
  skipped)`; `host-test (docs/evidence/T-04b/tools): PASS (42 tests, 0 skipped)`; both packages `every CHECK
  passed`, exit 0, each naming its commit.
- **Mutant** (green with the byte comparison made always true; the line found once): P2 and P4 FAIL, so both see the
  comparison.
- An earlier red run (`build/` only, not committed) used the test before one line was re-wrapped and before P4 was
  added; the committed records are all from the final test file. A suite run started before P4 was stopped (TaskStop)
  and not used.

## A2, A3 and the suite

- A2 (`a2-qf2.txt`): `grep -n -w -i -E 'ticks?|independent checker' README.md docs/controller-guide.md` prints only
  `docs/controller-guide.md` 60-63 (the record forms `FAULT <tick> ...`, `DENIED <tick> ...`) and 63, 76 (the runner's
  option `--at-tick`): quoted records and a command. README.md: none.
- A3 (`freeze-qf2.txt`): `env -i HOME="$HOME" PATH=/usr/bin:/bin python3 -I -B host/freeze_check.py . T-04f`:
  `checker_v7_changed_files=0`, exit 0.
- Suite before the QF2 commit (`suite-qf2.txt`, `suite-qf2-host.txt`, `suite-qf2-hero.txt`): `host-test: PASS (1560
  tests, 0 skipped)` and PASS for each of the 8 `docs/evidence/*/tools` folders (T-04f/tools: 4 tests), `host-test
  exit=0`; `hero-test: PASS (56 tests, 0 skipped)`, `hero-test exit=0`. Before this note's commit: `suite-qf2-note.txt`.

## A5 for this commit

README.md, the scope docs, `locks/card` and `docs/evidence/T-04f/` paths as before, plus (R294, for QF2 only)
`docs/evidence/T-04b/tools/package_check.py` and the test `docs/evidence/T-04f/tools/test_t04f_package_check.py`.

## Next

The owner's A7, after the lead has read this note (stop-a7.md section 4, unchanged; a7.sh unchanged, SHA-256
`4263c95f9aaa...`). Then the report step (plan section 4, step 4; QA2: the lab run copied into
`docs/evidence/T-04f/a7/run/`).
