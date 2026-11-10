# T-01b review package (R1, R26): before any unsandboxed run

Status: commits 1-7 of plan §4 are done, all inside the sandbox. **No unsandboxed run has been made.** The builder
stops here until the lead has reviewed `review-r1-r26.diff` and `motor_test-T06-T08.patch` (R28 "Go").

## What to review
| File | SHA-256 | What it is |
|---|---|---|
| `review-r1-r26.diff` | `64d0d1d55062fd1af6784b8c133a6c2cd5a3f8f8b81def05c987e5fb3580a7c1` | `git diff --cached 3007b6d -- Makefile host/ docs/evidence/T-01/host-tools.lock tests/host/fakeqemu.py`, taken from the staged index of this commit, so it equals `git diff 3007b6d <this commit> -- <same paths>` (1722 lines; 10 files changed, 1061 insertions, 158 deletions) |
| `motor_test-T06-T08.patch` | `60bc5eab4bd5e810b852798c8bc909c7629d4bbff89c4cc2700546c25ae37115` | The T06/T08 change to `target/tests/motor_test.c`, **not applied** (target/ must stay as at `3007b6d` for the red runs). `git apply --check docs/evidence/T-01b/motor_test-T06-T08.patch` passes at the repository root |
| `mutants/m6.patch` | `f7fcbf08df70d0e558b2afedf33e8b59d964d49aed0a2b5e047c119de754fd2b` | Breaker finding T-01's one-line mutant: second writer admitted while the first is OK |
| `mutants/m7.patch` | `2bd959925b2a94c31cc94af184e9cf909a253d86fe168a526a531f24d5940ece` | Breaker finding T-02's one-line mutant: uncounted ETIMEDOUT for a malformed write on an EXPIRED connection |
| `compile-check.txt` | `41bb6d6675de58f2d34f3d61da49573f9813350015dda75ec0f6f9869d725357` | `docs/evidence/T-01b/compile-check.sh` → `compile check: PASS`: with `ntox86_64-gcc` 12.2.0 (QNX8.0.0) and the Makefile's flags (`-std=gnu11 -O2 -g -Wall -Wextra -Werror`, without qcc's `-Vgcc_ntox86_64`), the unchanged sources, the m6 and m7 sources and the new `motor_test.c` compile. qcc itself can't run in the sandbox, so the real build at run time is still `make target` (UNVERIFIED until then) |

Regenerate the diff: `git diff 3007b6d <this commit> -- Makefile host/ docs/evidence/T-01/host-tools.lock tests/host/fakeqemu.py | sha256sum`.
`target/` in this commit is identical to `3007b6d`: `git diff --quiet 3007b6d <this commit> -- target/` exits 0, with
18 files on both sides.

## Commits
| # | Commit | Content |
|---|---|---|
| 0 | `74f910d` | plan |
| 1 | `16280f5` | scope 1 (E-02): git guard, source blob stamp; R28 in plan.md |
| 2 | `ac902c6` | scope 7 (L4): A5/A6 reports under build/; runs go to `docs/evidence/T-01b/runs` |
| 3 | `546eac6` | scope 3 (E-05): one marker parser |
| 4 | `7cd3c86` | scope 2 (E-03): run cross-checks; a6 checks mutant runs too |
| 5 | `d52d688` | scope 4 (E-01): QEMU pin, tool provenance, `#!/bin/bash` |
| 6 | `8404b29` | scope 5 (E-04): boot checked copies, hash again after the run |
| 7 | this commit | scope 6 preparation and this package |

Every commit: `make host-test` passed first (143, 150, 182, 200, 214, 220, 227 tests; 0 skipped). Red on `3007b6d` and
green on the staged tree for E-01 to E-05 and scope 7: `redgreen.md`.

## Changes per file (the diff is the authority)
- **Makefile**: `GIT := git -C "$(CURDIR)"` for every git call; new `git-guard` (`src_stamp.py check-env`) as a
  prerequisite of `target` and `image`; `target` writes the `src_blob` stamp (before and after compiling; refused if
  they differ; for a mutant the copy must equal HEAD before the patch and the patch file must equal HEAD's blob);
  `image` writes `stage_blob` lines; mutant lists `MUTANTS_T01` (m1-m5, `docs/evidence/T-01/mutants/`) and
  `MUTANTS_T01B` (m6, m7, `docs/evidence/T-01b/mutants/`); `override RUNS_DIR := docs/evidence/T-01b/runs`, passed to
  qemu-run.sh as `--runs-dir`; `a5-check` and `a6-check` write `build/a5/a5.txt` and `build/a6/a6.txt` (a6 checks
  `$(RUNS_DIR)`). Unchanged: `QCCFLAGS`, `MKQNXIMAGE_ARGS`, profiles, `override ACCEL := tcg`, timeouts, R27 staging,
  `deploy`, no network.
- **host/qemu-run.sh**: `#!/bin/bash`; `--runs-dir` required (`^docs/evidence/T-<NN>[x]/runs$`, card folder must
  exist); tool provenance check (bash builtins only; names the tool and the reason, R28 Q4); QEMU pin (resolved once,
  hashed against `host-tools.lock` before it is run, `--version` compared, run by absolute path, hashed again after
  exit; `qemu_identity` in env.txt; no skip switch, R28 Q1); image copies booted and hashed again after the run
  (`image_check_before/after`, `image-check.txt`, copies deleted at exit); COMPLETE needs exactly one DONE line;
  `host/evidence.py` required as an input; mutant suites `m[1-7]`. Unchanged: accel lock and fix b, `-nic none`,
  the stop order, timeouts, R22 condensing, `$HOME` scrub, one run at a time, memory and disk checks.
- **host/src_stamp.py** (new): `check-env`, `tree`, `staged`, `tracked` (scope 1).
- **host/evidence.py** (new): the marker parser (scope 3), `run_problems` (scopes 1, 2, 4, 5), `check-run` CLI.
- **host/a6_check.py**: built on `evidence.py`; mutant runs checked (record only); acceptance needs 15/15 PASS and
  DONE rc=0; `--locks DIR` (default `docs/evidence/T-01`).
- **host/features_table.py**: shared parser and `run_problems` on every run; `--locks DIR`.
- **host/serial_dump.py**: `\n`-only splitting; stray DUMP END and a dump inside a program section are problems.
- **host/a5-check.sh**: `#!/bin/bash`; guard; a `git` shell function that adds `-C "$root"` to every git call;
  new item: tracked content equals HEAD's blobs (R28).
- **docs/evidence/T-01/host-tools.lock** (new): the pinned QEMU (plan fact F4).
- **tests/host/fakeqemu.py** (test-only): execution log, modes `twodone`, `mutateself`, `mutatekernel`, file record.
- **host/vmdk_extents.py**: unchanged.

## The unsandboxed runs requested (after the lead's OK; one approved prompt each; R1/R18 extended to m6 and m7)
At this commit (target/ identical to `3007b6d`), red:
1. `make target-test MUTANT=m6`: expected to survive (15/15 PASS).
2. `make target-test MUTANT=m7`: expected to survive (15/15 PASS).

Then, in the sandbox, plan §4 step 9: `git apply docs/evidence/T-01b/motor_test-T06-T08.patch`, committed alone, with a
check that the committed change equals the reviewed patch. Then green and regression:

3-9. `make target-test MUTANT=m1` … `MUTANT=m7`: each needs at least one FAIL (m6 by T06, m7 by T08).

10-14. `make target-test`, `make features`, `make secpol`, `make trace`, `make boot-test`: A3.

Before each, free disk and memory are recorded. If a run doesn't give the expected result, the result is reported
as it is and nothing is tuned.

## Deviations from the plan, and points for the lead
1. **core.worktree probe** (plan scope 1 said an injected `core.worktree` can redirect `git status`): in git 2.43.0
   it did not. The confirmed reasons for refusing injected config are `status.showUntrackedFiles` and
   `core.excludesFile`, which both hide untracked files (redgreen.md, E-02). The rule itself is unchanged.
2. The harness also injects `credential.<local proxy URL>.helper` (via `GIT_CONFIG_PARAMETERS`); `credential.*` is
   one of the allowed sections, as planned.
3. `serial_dump.py` now imports `evidence.py`, so `qemu-run.sh` lists `host/evidence.py` among its required inputs.
   Without it, the dump check fails and the run is INCONCLUSIVE (it fails closed). This was found by the existing
   tests.
4. `a6_check.py` used to find the accel lock at `<runs dir>/../accel`. T-01b runs live in `docs/evidence/T-01b/runs`,
   where there is no lock, so a6 and features_table now take `--locks DIR` (default `docs/evidence/T-01`, R28 Q5).
5. Expected outputs changed, each with its reason (commit messages of 3 and 4):
   - `test_fail_lines_still_count_as_recorded` is replaced (scope 2 needs fail=0 for an acceptance run);
   - the features image-label test expects the real manifest SHA-256 prefix (scope 2 rules out a fake one);
   - test logs without a DONE line got one (scope 3). No expected verdict changed.
6. **commands.txt now records QEMU's absolute path** (for the real runs, `/usr/bin/qemu-system-x86_64`), because
   QEMU is run by the path that was hashed. That is a system path, not a home path; `$HOME` is still replaced by `~`,
   and A5's path check targets home folders. Lead to confirm this is acceptable in committed evidence.
7. The T-01 runs fail the new a6 and features_table (they lack the blob, identity and image-check fields). That is
   expected (plan §6), and T-01's results stand as judged at `3007b6d`.
8. Not tested: a tool or folder that is writable by, but not owned by, the invoking user (such a file can't be
   created inside the sandbox); UNVERIFIED.
9. `make` on PATH is the SDP's own `make` (under the SDP folder), not `/usr/bin/make`. It ran every Makefile test in
   this card. Noted only; nothing depends on it.
10. `host/a5-check.sh` changed again in this commit: the scope-1 version renamed every call to `g`. It now
    keeps `git ...` and defines a `git` function that adds `-C "$root"`, so the lines holding A5's own
    home-path patterns are unchanged and the committed diff doesn't quote them. (The first version of this
    diff did, and A5 would have flagged it, since only `host/a5-check.sh` itself is exempt.) The E-02 and scope-7
    drivers were run again on the commit-7 tree, with the same green results (redgreen.md, last section).
11. Disk: each run now copies the image (about 150 MB) into `build/run/<id>/image/` and deletes it at exit. The
    existing 2 GiB free-disk check is unchanged. Free now: 939 GB.
