# P-03 report

Card P-03 (R336: the hard stop at 23:50; one lead-sync at a time, F-SYNC1), plan 53dbedb accepted with R337. Steps
by NEXT 68 (`next-68.txt`, SHA-256 7185557c5caea8aa8214fc6749aa82ef93ec4d80eb7dea40a465782764a2d81e, equal to the
hash next.sh printed). All runs are on this machine, inside the builder's sandbox, in a shell that had not loaded the
SDP. No QEMU, no block, no network. `locks/card` stays `T-07b` in every P-03 commit (R337 Q0).

| Step | Exit code | Result |
|---|---|---|
| Red run: `bash --norc docs/evidence/P-03/redgreen.sh red` (tools/loop = 5b57b15's) | 1 (by design) | 74 tests, 40 failures: `red.txt`, `red-run.txt` |
| `python3 -I -B docs/evidence/P-03/red_check.py build/p03/red-run.txt` | 0 | 19 red tests RED-OK, 40 failure blocks each exactly as predicted, 55 passed, `red_check: 0 wrong` (`red-check.txt`) |
| red_check shown failing: `--green` on the red run; red mode on a copy with 2 lines seeded | 1, 1 | `red_check: 19 wrong`, `red_check: 1 wrong` (`red-check-seeds.txt`) |
| Red-commit suite (T-01g's form, R337 Q2): `timeout 4500 bash --norc build/p03/suite-red.sh` | `make host-test` 2 (by design), later tools folders 0, `make hero-test` 0 | tests/host 1628 PASS; P-01/tools 74 tests, exactly the 40 red blocks; 8 later folders PASS; hero 56 PASS (`suite-red.txt`); `red_check.py --suite`: 0 wrong (`red-check-suite.txt`) |
| Red commit | | b31849b |
| Green run: `bash --norc docs/evidence/P-03/redgreen.sh green` | 0 | `P-03 green: PASS (74 tests, 0 skipped)` (`green.txt`, `green-run.txt`) |
| `python3 -I -B docs/evidence/P-03/red_check.py --green build/p03/green-run.txt` | 0 | 74 passed, `red_check: 0 wrong` (`green-check.txt`) |
| `bash --norc docs/evidence/P-03/green_diff.sh b31849b` (try 1, then fixed) | 1, then 0 | try 1 FAIL from its own grep (see Mistakes); then PASS: lead-sync.sh's steps from `loop_unset_git` on IDENTICAL, tests IDENTICAL to the red run's (`green-diff.txt`) |
| Green-commit suite: `timeout 4500 bash --norc build/p03/suite-green.sh` | 0, 0 | host-test PASS (1628 + 9 tools folders, P-01/tools 74), hero-test PASS (56) (`suite-green.txt`); `red_check.py --green --suite`: 0 wrong |
| Green commit | | 69ad0f8 |
| `bash --norc docs/evidence/P-03/a3_check.sh 53dbedb b31849b 69ad0f8`; and on 5b57b15 | 0; 1 | 3 x PASS; FAIL on the lead's commit (`docs/tasks/P-03.md`), the check shown failing (`a3.txt`) |
| Report-commit suite | see `suite-report.txt` | run after this report was written, committed with it |

Acceptance:
- **A1 PASS** (the time tests, in emulation of the clock only: `CRASHLAB_LOOP_TEST=1` with `CRASHLAB_LOOP_NOW`, the
  scripts run by bash in scratch folders). Command: `bash --norc docs/evidence/P-03/redgreen.sh red|green`, judged
  by `red_check.py` (red) and `red_check.py --green` (green). Red on today's scripts, then green:
  - time-guard.sh (`R336TimeGuard`): P3-G1 23:39:00 and 23:39:59 no output, exit 0 (red: the old warning); P3-G2
    23:40:00, 23:49:00, 23:49:59, 2026-07-01 23:45 exit 0 with the warning "Hard stop at 23:50 ET (owner rule), less
    than 10 minutes away: finish the step, write the handoff" (red: blocked, exit 2); P3-G3 23:50, 05:59, 2026-07-01
    23:55, 00:30 exit 2, stderr exactly "Hard stop 23:50 ET (owner rule) (New York time HH:MM). Only
    tools/loop/handoff.sh may run now." (red: names 23:40); P3-G4 06:00 (winter and summer) allowed: a control,
    passed on both (R337 Q1); P3-G5 the bash fallback (python3 failing, a `date` first on PATH): 2349 allowed, 2350,
    0559 and the stop marker blocked with "Hard stop 23:50 ET (owner rule) (time-guard.sh: its check failed with exit
    1, so the call is blocked)" (red: 2349 blocked, the others name 23:40); P3-G5c 2339 and 0600: controls.
  - run-block.sh (`R336RunBlock`): P3-B1 starts at 23:39 and 23:40 (timeout 10) run (red: refused); P3-B2 23:49
    refused "would pass 23:50 ET (0 s left): owner rule (R218, R336)" (red: refused naming 23:40); P3-B3 23:50 and
    05:59 refused "hard stop 23:50 ET" (red: names 23:40); P3-B4 06:00 runs: a control; P3-B5 from 23:00 a timeout of
    2940 s runs ("ends by 23:50 New York time") and 2941 s is refused "(2940 s left)" (red: both refused naming 23:40).
  - P-01's tests with the values R336 changes (plan 4a): `test_a9_warning_from_2340`,
    `test_a9_blocks_from_2350_to_0600_with_exit_2`, `test_a9_refuses_a_block_that_would_pass_2350`,
    `test_a9_refuses_inside_the_stop_window`: red, then green.
- **A2 PASS** (the race, `test_p3_l1_two_runs_at_once`, scratch home, repository and mirror). A `git` first on PATH
  pauses run 2 after its `git archive` (its `.lead-sync-<pid>.tar` in the mirror); run 1 starts; after 5 s run 2 goes
  on. Red (b31849b, `red-run.txt`): "run 1 exit 0, still waiting at the release False ...; run 2 exit 1, its stderr's
  last line 'lead-sync: tar -x failed; the mirror is incomplete (MIRROR_COMMIT.txt says INCOMPLETE)'; MIRROR_COMMIT.txt
  INCOMPLETE; ...; the mirror holds HEAD's files False", F-SYNC1 reproduced. Green (`green-run.txt`, `... ok`): run 1
  still waiting at the release, its stderr exactly "lead-sync: another lead-sync.sh holds ~/.crashlab-loop-sync.lock:
  waiting up to 300 s"; both exit 0; MIRROR_COMMIT.txt is HEAD's line; the mirror holds exactly HEAD's files and
  MIRROR_COMMIT.txt; no archive left; `_lead/` and `_handoff/` unchanged. The lock's other cases, red then green:
  P3-L2 lock held, test wait 1 s: exit 2, "(waited 1 s): refused, the mirror is unchanged", mirror unchanged; P3-L2b
  test wait 300 (the top of the range) accepted, the run waits and syncs once the lock is let go; P3-L3 the lock path
  a symlink (to a file, and dangling): exit 2, mirror and the link's target unchanged; P3-L4 the lock path a folder:
  exit 2 "cannot open the lock"; P3-L5 (R337 Q3) `CRASHLAB_LOOP_SYNC_WAIT=1` without `CRASHLAB_LOOP_TEST=1` (unset,
  and `=0`): the run says it waits 300 s and is still waiting 2.5 s after saying so (then killed by its PID), mirror
  unchanged; P3-L6 in test mode the values `0`, `301`, `1x`, empty, `-1`, `05`, ` 1`: exit 2, mirror unchanged.
- **A3 PASS** for 53dbedb, b31849b, 69ad0f8: `bash --norc docs/evidence/P-03/a3_check.sh 53dbedb b31849b 69ad0f8` ->
  `A3 <hash>: PASS` three times (`a3.txt`); on 5b57b15 it prints `A3 5b57b152...: FAIL (docs/tasks/P-03.md )`. The
  report commit holds only `docs/evidence/P-03/` files; its own line is UNVERIFIED in this file (it is made after this
  file): `bash --norc docs/evidence/P-03/a3_check.sh <report commit>`.
- **A4 PASS** for the red commit in the form R337 Q2 rules (T-01g's red form: exactly the red set failing, every other
  test passing, `make hero-test` exit 0; `suite-red.txt`) and for the green commit (`make host-test` exit 0, `make
  hero-test` exit 0; `suite-green.txt`). The report commit's suite: `suite-report.txt`.
- **A5**: this file.
- **A6 (owner step, at the close; not run by the builder):** the installed hook is the owner's copy
  `~/.crashlab-loop/hooks/time-guard.sh`; today its SHA-256 is
  4b1503b280ef3fbf2eb72f3da6e06b23977fc53bb05cf5012362fb32c1a6915d, the pre-P-03 script (read 2026-12-02 by
  `sha256sum`). Until the owner installs the green script the stop stays
  23:40 in fact. The owner, in the Ubuntu terminal at the repository root:
  ```
  install -m 755 tools/loop/hooks/time-guard.sh ~/.crashlab-loop/hooks/time-guard.sh
  sha256sum tools/loop/hooks/time-guard.sh ~/.crashlab-loop/hooks/time-guard.sh
  ```
  Both lines must show f091e401582465a1c5454bf714667be765f855c9fc023d7178c016e92ace983b (the green script at
  69ad0f8). `compact-stop.sh`'s copy is not touched. The post-commit hook is unchanged and needs no reinstall; it runs
  the repository's lead-sync.sh.

Tests: red run 74 tests, 40 failures (19 tests, exactly the red set); green run 74 passed, 0 failed, 0 skipped.
Green-commit suite: host-test 1628 passed and the 9 tools folders (74, 35, 31, 39, 62, 3, 42, 7, 4) passed, 0 failed,
0 skipped; hero-test 56 passed. R305 kernel-log check after each suite: 0 lines (of 468 and 470).

Tool versions and exact command lines: Ubuntu 24.04.5 LTS on WSL2 (kernel 6.18.58.1-microsoft-standard-WSL2), bash
5.2.21(1)-release, Python 3.12.3, git 2.43.0, flock from util-linux 2.39.3, GNU Make 4.3, GNU diffutils 3.10, nodejs
v18.19.1 (hero-test). No QNX SDP, QEMU or qcc was used. The commands are in the table above and in the records'
headers (`red.txt`, `green.txt`, `suite-red.txt`, `suite-green.txt`); the run scripts are committed (`redgreen.sh`,
`suite-red.sh`, `suite-green.sh`, `green_diff.sh`, `a3_check.sh`, `copy_records.py`).

Hashes (SHA-256):
- tools/loop at red (5b57b15's): time-guard.sh 4b1503b280ef3fbf2eb72f3da6e06b23977fc53bb05cf5012362fb32c1a6915d,
  run-block.sh d864ebc6e5ab8154db7f9cbf7d0915664b0261518ef4581987a7c5aa937a5c47, lead-sync.sh
  2662f91bd5d70343df822a09f03490fc3cb0bd2da06a92771ec4a5e2330e9d6e.
- tools/loop at green (69ad0f8): time-guard.sh f091e401582465a1c5454bf714667be765f855c9fc023d7178c016e92ace983b,
  run-block.sh e36ec53b1cc4e78861666db52b47cad29f37bf106d0d46094390787bd2c21510, lead-sync.sh
  e027f27f9506283194df82cc13b0f145a7bed23709a07eff17328a223c240f86.
- Tests (equal in both runs, `green-diff.txt`): test_loop_guard.py
  90b1c9c7b8c6cbe30c35a7eda2029a7c12887994802562168a6a13c18517313b, test_loop_mirror.py
  7d5846d41e60b5d854044216d13e9aa1a6ea155158bcfb43aa9df917f11faf42; every other tools/loop and test file's in
  `red.txt` and `green.txt`.
- Checks: red_check.py 9206c868b1741b46ebb81f63c2d73a2f171b792e148056cfffb571463a1cc0d1, redgreen.sh
  710216683308f97ff754bbb295a180fc02ecf21e952561d9cea543f1997d038a, green_diff.sh
  06fa00efb65f46a685262e503e45198cb4fab836b46d74e6462159d1870b933c, a3_check.sh
  bf35133eec21d23f754f7ee84729b601fb9f4bfa3fdb1225492fec967b64e649, copy_records.py
  649e2e7cf9ae5ccda23d720e17030b4a3e7df6578790b54c3068e29dc136b8cb.

Commit: plan 53dbedb, red b31849b, green 69ad0f8, this report in the commit after 69ad0f8 (not pushed).

Model / effort used, and any escalation: Opus 5.5 (the session reports claude-opus-5-5) for the plan (NEXT 67) and
this session (NEXT 68); effort xhigh as the card names it, set by the owner (the builder cannot read the setting:
UNVERIFIED). No escalation, no subagent. Compaction: none.

Assumptions every verdict depends on:
- The test clock (`CRASHLAB_LOOP_NOW` with `CRASHLAB_LOOP_TEST=1`) stands for the wall clock: the scripts read it in
  place of the real time and nothing else differs; the clock's own switch is tested by P-01's
  `test_a9_clock_override_needs_the_test_switch` (unchanged but for 23:50).
- flock(1) and the test's fcntl.flock take the same flock(2) lock on the same file (P3-L2, L2b and L5 depend on it;
  they passed, which is consistent with it).
- The scratch repository (a few files) stands for the real one (an archive of about 515 MB): the lock's order does
  not depend on the archive's size; the real run's timing does (300 s wait, measured syncs 28-133 s, plan section 3).

UNVERIFIED (not run or not checked):
- The lock under the real post-commit hook, the real mirror and the 515 MB archive (the card's Don't: no test against
  the owner's mirror). The owner's first commit after this one shows it in `~/.crashlab-loop.log`.
- lead-sync.sh inside the builder's sandbox: the home folder is read-only there, so it should be refused at the lock
  ("cannot open the lock", exit 2) before it reads the mirror; not run (it would read the real mirror's settings).
- The 23:50 stop in Claude Code itself: until A6 the installed copy is the old script; after A6, the first session
  past 23:40 shows the warning and past 23:50 the block.
- A lead-sync child (git, find, tar) outliving a killed run keeps fd 9 and so the lock; that only delays the next run
  (plan section 3); not tested.
- green_diff.sh's IDENTICAL checks were not shown failing on a seeded change (its try 1 failed for its own reason);
  its full `diff -u` of the three scripts is in `green-diff.txt` for reading.
- The report commit's A3 line (see A3).

Deviations from the card and open questions:
- The red and green runs add `-W ignore::ResourceWarning` to plan section 6's command (the plan's red_check line
  named it; T-01f lesson).
- Beyond the plan's tests, all stricter: P3-G4 also at a summer 06:00; P3-G3 and the refusal lines are compared
  whole, not as parts; P3-L2b (wait 300 accepted); P3-L3 also a dangling link; P3-L6 also `-1`, `05`, ` 1`; P3-L5
  judged 2.5 s after the waiting line (the plan said "after 5 s") and its waiting line must say 300 s.
- Two unchanged P-01 asserts in `RunBlockDeadline` now look for their text in run-block's last stdout line instead of
  anywhere in stdout (stricter; a failure then quotes the refusal line, not the scratch path).
- The waiting line goes to stderr (the plan said "prints"); the refusal text for a bad test wait was chosen here:
  "CRASHLAB_LOOP_SYNC_WAIT must be 1 to 300 (whole seconds, no sign or leading zero) in test mode: refused, the
  mirror is unchanged".
- `copy_records.py` (the plan commit's scratch copier) is committed from the red commit on, with a new docstring only.
- No open question. Next ruling number per R337: R338.

Mistakes this round:
- green_diff.sh try 1 printed FAIL: its grep for the test files' hash lines also matched red.txt's `git status` and
  `diff --stat` lines (9 lines against 7). Caught by its own length check; the grep now anchors on the hash-line form;
  try 1's output is kept as `green-diff-try1.txt` (made by the earlier, looser grep, not the committed script).
- Three record faults were caught before any commit and the records remade: red-check-seeds' header said one line was
  seeded when two were; suite-red.txt was first written through a `sed` that also cut `docs/evidence/P-03/` out of the
  commands it quotes; suite-green.sh's header edit missed because a `sed` had already changed the line.
- Once in this session a display-only command pasted the home folder into `sed` program text (T-01e lesson: replace
  it as data); its output was not evidence and was not kept.

Lessons for CLAUDE.md (owner applies):
- A grep that takes hash lines from a record anchors on the hash-line form: the record's status and diffstat lines
  name the same files (P-03 green_diff try 1).
- A summary that quotes commands is not rewritten by a later path-shortening `sed`: it rewrites the quoted commands too
  (P-03 suite-red.txt).

The owner's first step: type `! tools/loop/handoff.sh docs/evidence/P-03/report.md`; at the close, A6's two commands.
