# T-12c NEXT 136 hand-off: the swap commit, R415's fix commit, and the owner's commands for the two fresh runs

- Branch `plant-2d`, master `2ac2596`. Nothing pushed, nothing tagged. NEXT 136's copy: `next-136.txt`, sha256
  `7a0f0359...`, equal to the hash `next.sh` printed. Plan: `plan-136.md`. One compaction in this session
  (`python3 -I -B docs/evidence/T-16/compactions.py <session>`: `compactions=1 (auto 1, manual 0, other 0)`, at
  2026-12-13T19:19:45Z); after it the NEXT's copy, R415, R417, WORKFLOW R405 item 1 and the resume note's NOW were
  read again before the next step, and the facts here come from files.
- No stop: no verdict changed, no red test outside the named 38 in any commit's suite, `CLOCK=PASS`.

## This NEXT's commits

| Commit | What | Suite here | The same tree in a scratch clone |
|---|---|---|---|
| `6247813` | plan, `red_set.py`, `clone_suite.sh` and their try (the tree not yet swapped) | PASS 2539, hero 56 | not needed |
| `c51554e` | **the swap commit** (R417 item 1), tree `b480a615...`, nothing else in it | the named 38 red, `RED_SET=SAME`; 2519 others PASS, hero 56 | `CLONE_SUITE=PASS` twice: the staged tree (suite-par) and the commit itself (serial `make host-test`), 2557, hero 56, `verify.sh --evidence-only` exit 0 |
| `65cc80d` | the swap's record, `swap.md` | `RED_SET=SAME` | not needed (only this folder changed) |
| `013d2b5` | **R415's fix commit** (F1, F2, F3; the tag goes on it, R417 item 4) | the named 38 red, `RED_SET=SAME`; 2528 others PASS, hero 56 | `CLONE_SUITE=PASS`, 2566, hero 56, `verify.sh --evidence-only` exit 0 |
| this commit | the fix's record `fix.md`, this hand-off, the try of the fresh runs' scripts on the real commits | `RED_SET=SAME` (in the commit message) | not needed (only this folder changed) |

- Done-when of NEXT 136: both commits made with their records (`swap.md`, `fix.md`); `clock_check.py 40` after the
  restart `CLOCK=PASS` (12:53 and 14:22 New York, `step1/clock-136.txt`; the cause the owner found and the fix are
  in `swap.md`, "The clock"); the owner's commands below.
- A4 and L1: `DIFF=0 LISTED=109`, `DIFF_V7=0 LISTED_V7=95` (204 of 204), `L1 cells=88 same=88`, three times: the
  staged swap, the swap commit, the fix (`step1/swap-identity-staged-2.txt`, `step1/swap-identity-commit.txt`,
  `fix/identity.txt`).
- R415's fix: red on Codex's own three cases, green, mutants 14 of 14: `fix.md`.

## For the lead to read first

1. **`fix.md` note 1:** F3 refuses the input 17 existing tests made (a CYCLE line's `wall_ns` changed alone). The
   shared helper now changes the tick's TRACE line too, no expected value of 16 of them changed, T-12b's 23 timing
   and pipeline mutants are caught again; one reader test now expects F3's line first. Taken as a note, not a stop:
   the committed suite has no red test outside the named 38. The lead may undo it before the owner's tag.
2. **`fix.md` note 2:** F1 takes any one word as the driver's path and the core's folder (the checker may not name
   the lab's test files, R53); every other field is pinned.
3. **`fix.md` note 4:** Codex's second F2 sentence (keep the motor doubt open) is not in R415 item 2 and not coded;
   the row's facts are printed for a ruling.
4. **Which commit the fresh runs build:** the build script takes "the last commit that changes `checker/`", now
   `013d2b5` (its text calls it the swap commit). The build stamp's `git_commit` will be `013d2b5...`, as R415
   asks ("the fresh runs, the baseline and the tag are of the fixed checker"). Commits on top may change files
   under `docs/evidence/T-12c/` only, or the build refuses.

## The try of the fresh runs' scripts on the real commits

`bash --norc docs/evidence/T-12c/try-t12c-f.sh > docs/evidence/T-12c/step2/try-t12c-f.txt 2>&1` at `013d2b5`:
`TRY=PASS (55 of 55 as wanted)`; "the base: this repository at HEAD (swapped)". NEXT 135's try (on a scratch swapped
base, `TRY=PASS (56 of 56 as wanted)`) is moved, unchanged, to `step2/next-135/` (the script refuses to overwrite
its records; `stop-swap.md` and `step1/clock.md` name those files by their old paths). 55 and not 56: on
2026-12-13's earlier boot the clock check failed and three checks were of that branch (the wrapper stops, its line,
nothing built); now it passes and two checks are of the other branch (the `CLOCK=PASS` line, the build record). The
SDP's programs, the runner and QEMU are stand-ins there: whether the images build and boot is UNVERIFIED until the
owner's runs.

## The owner's commands (scope item 2; R408's form; the lab run first)

Conditions, each checked by the scripts where a script can check it: the Ubuntu terminal app (not VS Code's), the
repository root, `git status --porcelain` empty (so after `handoff.sh` and any lead commit), `locks/card` = `T-12c`,
Docker Desktop quit, this builder's session idle and the second builder (R416) paused, no review round and nothing
else running, `~/t12c-scratch/run-f1` and `build/t12c/f1-console.txt` absent (both are absent now), at least 10 GiB
free under the home folder. In that terminal:

```
cd ~/dev/crashlab
. ~/qnx800/qnxsdp-env.sh
unset MAKEFLAGS
bash docs/evidence/T-12c/t12c-f.sh f1
```

It prints the clock check's line (40 s; `CLOCK=PASS` is needed, else nothing is built), the build's lines, the
boot's and the decode's, the clock check again, and on success its last line is

```
t12c-f: f1 exit=0
```

with, before it, `build_t12c_f1=OK`, the run's line `t12c-f-run: f1: qemu-run.sh exit 0; run lab-<stamp>;
status=COMPLETE ...` and a second `CLOCK ... CLOCK=PASS` line. Then, only after that line, in the same terminal:

```
bash docs/evidence/T-12c/t12c-f.sh f2
```

whose last line on success is `t12c-f: f2 exit=0` (the reference matrix run; `build_t12c_f2=OK`, `run
matrix-reference-<stamp>`, `status=COMPLETE`). Each console is kept in `build/t12c/f1-console.txt` and
`f2-console.txt`; the run folders are under `~/t12c-scratch/run-f1` and `run-f2`. No commit between f1's build and
the end of f2. If a last line is not `exit=0`, or a `STOPPED:` line appears: stop there and send the console; to
repeat a run its console and its scratch folder must be renamed first (the scripts refuse to overwrite).

Timing results from these runs are in emulation, under the assumptions the run records list; nothing is claimed of
them here.

## Waiting for

The lead's reading of the notes; the owner's two commands and their consoles; then the NEXT for scope item 3 (the
readout of the fresh runs, the baseline proposal, the freeze's steps). The builder does nothing on the card until a
NEXT comes.
