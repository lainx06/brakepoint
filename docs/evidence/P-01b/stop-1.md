# P-01b stop 1: items 1-4 green, the full suite passes (NEXT.md number 2, step 3)
Builder: Opus 5.5 / xhigh, one session, 2026-11-22. Not pushed. **No item 6 code**: it waits for the lead's OK on plan
section 8 (855e8c5). The report (card Sequencing step 3) comes after item 6.

## Commits (builder; the lead's 554bc4f is between d86cc0d and 855e8c5)
| Commit | What | Suite run before it (summary file) |
|---|---|---|
| d86cc0d | plan, sections 0-7 | host-test 1368+56+42+7 PASS, hero 56 PASS (`suite-plan.txt`) |
| 855e8c5 | plan section 8 (R236, R237 Q3) | the same counts (`suite-s8.txt`) |
| 1f764a0 | the tests, red on the base, `red.txt` | lab 1368, P-01 56 PASS; P-01b 139 failures (red as intended); T-04b 42, T-04d 7 (run directly, as the folder loop stops at P-01b), hero 56 PASS (`suite-red.txt`) |
| f8d41dd | item 1, B01 text check (`blockcheck.py`) | lab, P-01, T-04b, T-04d, hero PASS; P-01b 18 failures, items 2-4 (`suite-item1.txt`) |
| 23c63ab | item 2, `execguard.py`, run-block under it, the stricter B02 text checks | the same; P-01b 4 failures, items 3-4 (`suite-item2.txt`) |
| 20702ab | item 3, next.sh's lock | the same; P-01b 3 failures, item 4 (`suite-item3.txt`) |
| 8801c10 | item 4, handoff.sh, R237 Q2's P-01 test edit | **`make host-test` exit 0** (lab 1368, P-01 56, P-01b 34, T-04b 42, T-04d 7), **`make hero-test` exit 0** (56) (`suite-item4.txt`) |

**A5:** `git show --name-only` for each builder commit, listed for this note
(`git log --reverse --format=%h f6037e6..HEAD`, lead commits left out). Every path is under `tools/loop/` or
`docs/evidence/P-01b/`, except 8801c10's `docs/evidence/P-01/tools/test_loop_handoff.py`, which R237 Q2 allows.
`tools/loop/post-commit` is unchanged, so the installed hook copy needs no reinstall.

## Red, then green (A1, A2)
Red: `red.txt`, run at 855e8c5 with `tools/loop/` unchanged (`git status` in its header shows only the untracked
tests), the scratch removed first. Each attack test failed for the attack's reason:
| Test | Red on the base | Green (file) |
|---|---|---|
| T1 B01 source block | `blockcheck: PASS`, the payload changed after approval ran, `block exit=0` | `blockcheck: REFUSED` naming `attack/payload.sh`, the payload did not run (`green-item1.txt`) |
| T2 Codex's icount block | stand-in printed `<-icount> <shift=auto,rr=record,` + the sleep option `>` | refused before the stand-in printed (the text check: undeclared stand-in, and `icount+=`) (`green-item1.txt`) |
| T3 the value the text check can't see (`printf -v`) | stand-in printed | `blockcheck: PASS`, then `REFUSED at run time`, stand-in printed nothing (`green-item2.txt`) |
| T4 an ELF stand-in found on PATH | echo printed the option | refused at its exec, before it ran (`green-item2.txt`) |
| T5 eight-way next.sh race, 20 trials | 20 of 20 trials printed by 8 of 8 processes | 0 of 20 trials wrong: each printed once, the 7 others refused, one `next_print` line (`green-item3.txt`) |
| T6 same-basename handoffs | the first copy was replaced (sha256 `c81c9e9f…` before, `cc91e347…` after) | the second exits 2 naming `_handoff/P-01-note.md`; the first copy's sha256 `55754f7ba14c…5c15` before and after (`green-item4.txt`) |

The other tests (T7-T11) are new-behaviour tests and controls. On the base, red.txt counts:
- 81 T7 must-refuse rows accepted;
- 42 T7 accepted rows failing only for the new count line;
- **0 accepted rows refused**;
- T8, T10 (detach, leftover, fail-closed) and T11 failing for the missing feature;
- the controls passing: T8 system scripts, T9, T10 sigpipe, timeout and no-switch.

At 8801c10 every one of the 34 passes.

**A3:** every P-01 test passes: 56 of 56 in `suite-item4.txt`, after the one edit below.
**A4:** `make host-test` and `make hero-test` exit 0 at 8801c10's tree (`suite-item4.txt`).

## Changes made with a reason
- **R237 Q2, P-01's `test_a3_file_state_committed_and_changed`.** With handoff.sh changed and the test not yet edited,
  P-01's suite gave `AssertionError: 2 != 0 : handoff: _handoff/P-01-plan.md exists: refused (pass another name: --as
  NAME)`: F10's conflict, as planned. The test's second hand-off now passes `--as plan-2.md` and reads
  `P-01-plan-2.md`; its `file=changed` check is kept. The line is quoted in `green-item4.txt`.
- **T10 fail-closed (item 2).** Its first design declared `tools/loop/execguard.py` as a block's uses file. The text
  check then refused the guard's own source, because its docstring and messages spell `-icount` and `-readconfig` (the
  P-01 lesson of R220, met again). The outer guard is now run directly; the two assertions are the red commit's.
- **The shell reader, before item 1's commit:**
  - a smoke run over the 78 committed `.sh` files found two reader faults, both fixed: `$"` inside double quotes,
    and a `[[ =~ ]]` regex holding `( | )`;
  - `T7RealScripts` was added with item 1 (no red claim). It shows all 78 files readable, and `block-1d.sh` refused at
    line 38 and deferred at 41-46, as plan 1c says.

## UNVERIFIED (not run or not checked)
- **The guard outside the sandbox** (the owner's terminal, or the unsandboxed run-block route). ptrace was run only
  inside the builder's sandbox (F1 and every P-01b test). Same kernel, Yama scope 1.
- **A real QEMU under the guard:** not run (Don't list). R237 Q1: the first real QEMU block after P-01b is a labelled
  trial compared with a committed pre-guard run, and a recording and its replay run under the same run-block version.
- **noclobber (O_EXCL) on the real mirror folder** (a Windows folder): the tests used build/ (ext4).
- **next.sh's lock in the real home folder:** the tests used scratch homes under build/.
- **Guard behaviour not tested:** job-control stops of traced programs, exec from a non-main thread, setuid programs,
  and the guard's time cost on a long block.

## Notes for the lead
- `execguard.py` spells `-icount` and `-readconfig` in its own messages, so as a block's uses file it is refused by the
  text check. No block needs to declare it.
- The committed `block-1d.sh` would now be refused at line 38 (plan 1c; pinned by a test). Per R237 Q5 it is closed and
  not re-run as written.
- Item 6 (plan section 8): O3 recommended, O4 the fallback; nothing built.

The owner's first step: `! tools/loop/handoff.sh docs/evidence/P-01b/stop-1.md`
