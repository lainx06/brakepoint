# T-05 stop for the owner's System Profiler step (R71, R73, R74)

Builder: Fable 5.2 / high. Everything up to the owner's step is built and committed locally; nothing is pushed.
After the owner's step come `acceptance-checks.sh`, its output and `report.md` (plan section 10, step 7).

## Where the card stands
| Item | State | Evidence |
|---|---|---|
| Traced rows C7 and C6 on QNX (A1) | capture trial 2, `runs/lab-20261114T043339Z`: COMPLETE, 12/12 PASS, evidence check PASS, both traces captured, dumped and hashed; lost-event signs clear | `ktrace.txt`, `timeline/<run>/C6.crosscheck.txt`, `C7.crosscheck.txt` |
| Alignment and cross-check (A2) | all 700 ticks named by simd's `TimerSettime` deadlines, exact; the eight LOG lines of each row agree with the eight writes simd received, every difference 0; one send after the run's end tolerated and listed (R74) | the same two reports; `tests/host/test_ktrace.py` (32 tests) |
| The block (A4) | C7: the control thread's 53-byte log write waits from tick 506 to tick 514 and covers the checker's K2 first break, tick 510; C6: no wait over one tick | the same two reports |
| Verdicts | the frozen checker (files equal to tag `checker-v1`): C7 FAIL on K1 and K2, C6 PASS | `verdicts/<run>/` |
| Hero page (A3) | `hero/hero.html`; generated twice and from a second clone: identical bytes | `hero-determinism.txt` (4 CHECK PASS); `tests/host/test_hero_page.py` (22 tests); `hero-js-check.txt` (28 CHECK PASS) |
| No regression (A5) | `make sim`: `runs/sim-20261114T054220Z`, COMPLETE, 21/21 PASS, evidence check PASS; the baseline gate from `52c59b5` on `67df149`: PASS, exit 0; `make lab` 12/12 is trial 2 itself | `gate-67df149.txt` |
| System Profiler (A6) | `system-profiler.md` written; **the owner's result is open** | - |
| Report (A7) | not written yet | - |

## The owner's step
`docs/evidence/T-05/system-profiler.md`: open a copy of
`runs/lab-20261114T043339Z/ktrace/C7.kev` in Momentics IDE 8.0.3, look for thread 1 of `logblock` (pid 774167)
waiting for a reply from 5190.685 ms to 5268.585 ms after the trace's first event, fill in the result block, and
commit the screenshot if there is one (cropped: no home folder, login name or workspace path).

## Three things the owner should know before relying on this
1. **The hero page has never been seen in a browser.** This machine has no browser and no image tool, and I may
   not install one. Its content is tested in Python and its own script was driven under nodejs with a made-up
   document, but how it looks (layout, overlaps, whether everything fits the 1920x1080 stage) is **UNVERIFIED**.
   Please open `docs/evidence/T-05/hero/hero.html`, press `F` (jump), try `6`, `7`, `B` and the scrub bar, and
   say what is wrong; layout fixes are a follow-up in the same terminal.
2. **U3 was run with one more word than the approved command.** After the lost session, the new shell had no QNX
   environment, so the command was `. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim >
   build/console/t05-sim-1.txt 2>&1` (recorded in `pre-run-3.txt`). The run's `commands.txt` says `make sim`.
3. **The cross-check rule was refined after trial 2's data** (R74), and only for the write after the run's end:
   the first rule counted a send the kernel refused before simd saw it. Commit `8d32963` holds the DISAGREE state
   and `timeline/<run>/before-r74/` its two reports. The report will say this plainly.

## For the report's "Mistakes" (kept here so they are not lost)
- The size estimate (2-3 MB per row; measured 5.4 MB) and the assumption that tracelogger ends by itself after
  the stop (trial 1).
- The count rule of the cross-check (above).
- At `dd13114` I chained the commit to the A5 listing instead of reading it first. Since then A5 is run alone and
  read; at commit 5 that reading caught a test file holding two forbidden path prefixes, fixed before the commit.
- I appended to the committed `pre-run.txt` once and undid it at once; the later records are separate files.
- Tests of mine that were wrong on their first run and were fixed before their commits: a doubled file removal;
  a check recomputed once per event (ten minutes, stopped by its task id); an edit that hit `simd.C7-replay` too;
  four expectations that were too narrow or too broad.
- The session's process ended once (the editor lost its connection). Nothing committed was lost; the uncommitted
  files were intact and were committed as they were (`8d32963`) after a full re-run of the host tests.
