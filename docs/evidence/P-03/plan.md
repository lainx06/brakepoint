# P-03 plan: the hard stop at 23:50, and one lead-sync at a time (R336)

NEXT 67 (`next-67.txt`, SHA-256 60c9e3c78c6ac71dee5b84a321490bbfb6de3f8bf99b23af0a066b7453a3160d, equal to the hash
next.sh printed). HEAD at the start: 785bb52 (the owner's commit of the card). Builder: Opus 5.5 / xhigh, a fresh
session in a shell that has not loaded the SDP (`compgen -e | grep -c '^QNX_'` printed 0). No QEMU, no block, no
network. Tools on this machine: bash 5.2.21, Python 3.12.3, git 2.43.0, flock from util-linux 2.39.3.

Read for this plan: CLAUDE.md; docs/WORKFLOW.md (the loop tools, R218, the report template, R317, R336); the card;
`tools/loop/hooks/time-guard.sh`, `run-block.sh`, `lead-sync.sh`, `post-commit`, `next.sh`, `common.sh`;
`docs/evidence/P-01/tools/test_loop_guard.py`, `test_loop_block.py`, `test_loop_mirror.py`, `loopkit.py`; the
`handoff.sh` lines that call lead-sync.sh (131-132).

## 0. What else reads the times or these scripts (searched, so nothing is missed)
- `git grep -n -e '23:40' -e '2340' -e '23, 40' -e '23 \* 60' -e '23:30' -e '23, 30' -e 'minutes to hard stop' -e
  'Hard stop' -- '*.py' '*.sh' Makefile '*.mk' 'tools/loop/*'` lists only: time-guard.sh (9, 12, 23, 24, 34, 35, 59,
  60), run-block.sh (15, 16, 56, 57, 59, 62), test_loop_guard.py, a comment in `docs/evidence/P-01b/tools/p01bkit.py`
  (25: "run-block's 23:40 rule"), and `docs/evidence/P-01/mutants.py` (81-102).
- `docs/evidence/P-01/mutants.py` is P-01's record: no test or Makefile target runs it (`git grep -n 'mutants\.py'`
  outside it names other cards' files only). After green, its search texts for m25 and m35 (and the others that quote
  23:40 lines) no longer match the scripts. It is a record of P-01's close (R201), another card's evidence file, so it
  is not edited (the card's Don't). The p01bkit.py comment is P-01b's file: also not edited; it stays a true statement
  of P-01b's time and says only that the tests use a noon clock.
- `run-block.sh --check-only` (every P-01b and P-01c test that runs run-block.sh, and P-01c's s10 table) exits before
  the time check (line 50), and p01bkit.py runs blocks under a fixed noon clock: none of them changes by R336.
- `test_loop_block.py` runs every block at a fixed noon clock (its lines 36-38): unchanged.
- handoff.sh runs `bash .../lead-sync.sh --mirror "$M"` and, if it fails, exits 1 with "the copy is in place;
  lead-sync.sh failed". With the lock, a handoff's sync waits for a running sync, as a second hook run does.

## 0a. Q0 (stop item): `locks/card` = `P-03` fails the suite, so this commit leaves it at `T-07b`
NEXT 67 step 3 and the card ask for `locks/card` = `P-03` and a suite that exits 0. Both cannot hold: the plan's first
suite run (run 1, `suite-plan-run1-*.txt`, with `locks/card` = `P-03`, next-67.txt and plan.md in the tree) ended
`host-test: FAIL (2 failures, 0 errors)` (1628 tests; hero-test PASS, 56), and both failures are the card file:
- `test_qemu_run.TestCardAccelerator.test_card_file_names_one_card_with_a_folder` (tests/host/test_qemu_run.py 898):
  "Regex didn't match: '^T-[0-9]{2}[a-z]?\\n$' not found in 'P-03\n'".
- `test_checker_independence.FilesRead.test_baseline_opens_only_its_inputs` (333): "2 not found in (0, None)": the
  checker's `baseline` refuses the card, `checker/check.py` 129 `CARD_RE = re.compile(r"T-[0-9]{2}[a-z]?\n?")` (141:
  "locks/card must hold one card id like T-03c"); its comment says the Makefile checks the same form (T-02 scope 9).
The card forbids changing a lab, checker or test file outside the loop tests, and CLAUDE.md forbids weakening a test.
So the plan commit keeps `locks/card` = `T-07b` (as R211 for spike cards: "spike cards take no lock"), and run 2 is the
suite record of this commit. **Q0 for the lead:** P-03 runs with `locks/card` = `T-07b` throughout (no lock change in
any P-03 commit), or another ruling. P-02's card (`locks/card` = `P-02` in its red commit) meets the same test.

## 1. Scope 1: time-guard.sh
Changes (the hook reads the clock in one Python block and, if Python fails, in a bash fallback):
- `STOP_MSG = "Hard stop 23:50 ET (owner rule)"` (was 23:40).
- `WARN_MSG = "Hard stop at 23:50 ET (owner rule), less than 10 minutes away: finish the step, write the handoff"` (was
  "10 minutes to hard stop: finish the step, write the handoff"; the card asks that every message say 23:50).
- `in_stop = minutes >= 23 * 60 + 50 or minutes < 6 * 60`; `in_warn = 23 * 60 + 40 <= minutes < 23 * 60 + 50`.
- The fallback: `-ge 2350`, and its message "Hard stop 23:50 ET (owner rule) (time-guard.sh: its check failed ...)".
- Unchanged: the stop marker, the handoff exception (its regex and the one-line rule), the exit codes, the test clock.

## 2. Scope 2: run-block.sh
- `if [ "$hm" -ge 2350 ] || [ "$hm" -lt 0600 ]`, message "run-block: REFUSED, hard stop 23:50 ET (owner rule): no block
  starts before 06:00 New York time".
- `stop_at=... 23:50`, `left = stop_at - now - 60`; refused when the block's timeout is greater than `left`, message
  "... would pass 23:50 ET ($left s left): owner rule (R218, R336)". As today, a block that fits runs under its own
  timeout and any other is refused, so the timeout it runs under never passes 23:50 less the 60 s grace.
- A consequence to know: from 23:49:01 `left` is below 0, and at 23:49:00 it is 0, so from 23:49 every block is refused
  (`# timeout:` must be 1 to 86400, blockcheck.py 1311-1313); the same holds at 23:39 today.

## 3. Scope 3: lead-sync.sh, the lock (R336)
- **File:** `$HOME/.crashlab-loop-sync.lock`, outside the mirror, beside next.sh's `~/.crashlab-loop-state.lock`. One
  lock for every mirror: syncs of two different mirrors also wait for each other (stricter, simpler). The file is never
  removed: a run that removed it while another waited would leave the two holding locks on different files.
- **Taken first:** right after the arguments are read, before `loop_unset_git`, `loop_mirror` and anything that writes;
  held on fd 9 until the script exits (the kernel releases it then, also on a kill). As next.sh: refused if the path is
  a symlink; refused if it can't be opened (`exec 9>>"$lock"`).
- **Wait:** `flock -n 9` first; if another run holds it, the script prints "lead-sync: another lead-sync.sh holds
  ~/.crashlab-loop-sync.lock: waiting up to 300 s" and runs `flock -w 300 9`. Why 300 s: the owner's log
  (`~/.crashlab-loop.log`, not committed), listed with a short Python reader of its "started" and "exit=0" lines: 90
  hook runs, durations 28 s (1 run), 48 to 64 s (88 runs), 133 s (1 run). 300 s covers two such syncs ahead of it, and
  300 s plus a 133 s sync stays inside the hook's `timeout --kill-after=30 900`.
- **Refusal:** not taken within the wait: "lead-sync: another lead-sync.sh holds ~/.crashlab-loop-sync.lock (waited
  300 s): refused, the mirror is unchanged", exit 2 (lead-sync's "refused"). Nothing has been written to the mirror at
  that point, so the mirror is as it was. The exit-code comment gains these refusals.
- **Test-only wait:** `CRASHLAB_LOOP_SYNC_WAIT=<1..300>` is read only with `CRASHLAB_LOOP_TEST=1`, as the clock override
  is; any other value in test mode is refused (exit 2). It can only shorten the wait. Without it a refusal test would
  take 300 s.
- **Unchanged:** the archive, the INCOMPLETE line, the `find ... -exec rm -rf`, the `tar -x` and the MIRROR_COMMIT
  steps, byte for byte (the green record shows `diff` of the script with only the header comment and the lock lines).
  With the lock, the `find` can no longer meet another run's `.lead-sync-<pid>.tar`.
- **Children:** `git archive`, `find` and `tar` inherit fd 9. A child that outlived the script would only make the next
  run wait longer, never let two runs in at once; the hook's `timeout` signals the whole process group.
- **In the builder's sandbox** the home folder is not writable, so lead-sync.sh there will be refused at the lock
  (exit 2) instead of failing at the mirror's write. UNVERIFIED (not run; the sandbox already can't sync, WORKFLOW
  "A commit made inside the sandbox does not refresh the mirror").

## 4. Scope 4: the tests (all in `docs/evidence/P-01/tools/`, scratch folders under build/p01-tests/)
New test classes set `longMessage = False` and start every failure message with their tag (T-01d, T-04c lessons).
Each time is given by the test clock (`CRASHLAB_LOOP_TEST=1`, `CRASHLAB_LOOP_NOW`); each time is a `subTest`.

### 4a. Existing expected outputs that change, each by R336 (23:40 becomes 23:50; the warning moves to 23:40-23:50)
| Test (test_loop_guard.py) | Today | After |
|---|---|---|
| module docstring | "run-block.sh's 23:40 deadline" | "23:50" |
| `test_a9_warning_from_2330`, renamed `test_a9_warning_from_2340` | warns at 23:30, 23:39:59, 2026-07-01 23:35; text "10 minutes to hard stop: ..." | 23:40, 23:49:59, 2026-07-01 23:45; the new WARN_MSG |
| `test_a9_blocks_from_2340_to_0600_with_exit_2`, renamed `..._from_2350_...` | blocks 23:40 and 2026-07-01 23:45 (00:30, 05:59:59, 2026-03-08 03:30 unchanged); "Hard stop 23:40 ET" | 23:50 and 2026-07-01 23:55; "Hard stop 23:50 ET" |
| `test_a9_clock_override_needs_the_test_switch` | real window `hm >= 2340` | `hm >= 2350` |
| `test_a9_python_failure_fails_closed_in_the_window` | real window `hm >= 2340` | `hm >= 2350` |
| `test_a9_refuses_a_block_that_would_pass_2340`, renamed `..._2350` | "would pass 23:40 ET" (the 22:38 start that ends 23:39 is unchanged) | "would pass 23:50 ET" |
| `test_a9_refuses_inside_the_stop_window` | 23:41; "hard stop 23:40 ET" | 23:51; "hard stop 23:50 ET" |
Unchanged and still true after R336: `test_a9_daytime_is_silent` (23:29:59 stays silent), the handoff exception at
23:50 (still inside the stop), the stop marker tests, compact-stop, next.sh's cap, every test_loop_block.py test.

### 4b. New: time-guard.sh by the test clock (class `R336TimeGuard`)
| Tag | Times (New York) | Expected after | Today (red reason) |
|---|---|---|---|
| P3-G1 | 23:39:00, 23:39:59 | exit 0, no stdout, no stderr | warns (stdout holds the warning) |
| P3-G2 | 23:40:00, 23:49:00, 23:49:59, 2026-07-01 23:45 | exit 0, the warning JSON, its text naming 23:50 | blocked, exit 2 |
| P3-G3 | 23:50:00, 05:59:00, 2026-07-01 23:55, 00:30 | exit 2, "Hard stop 23:50 ET (owner rule)" | the message names 23:40 |
| P3-G4 | 06:00:00 | exit 0, silent | control: the same today (R336 does not move 06:00) |
| P3-G5 | the bash fallback: python3 on PATH exits 1, and a `date` first on PATH prints a set HHMM (T-04g: a program the test puts first on PATH): 2339, 2349, 2350, 0559, 0600, and 1200 with the stop marker | 0, 0, 2 ("Hard stop 23:50 ET"), 2, 0; the marker: 2 | 2349: blocked; 2350, 0559 and the marker: the message names 23:40; 2339 and 0600 are controls |

### 4c. New: run-block.sh by the test clock (class `R336RunBlock`; harmless blocks that write a file, as today's tests)
| Tag | Start (New York) and block timeout | Expected after | Today (red reason) |
|---|---|---|---|
| P3-B1 | 23:39 and 23:40, timeout 10 | runs (exit 0, the file written) | 23:39: "would pass 23:40"; 23:40: "hard stop 23:40" |
| P3-B2 | 23:49, timeout 10 | refused "would pass 23:50 ET", not run | refused, but naming 23:40 |
| P3-B3 | 23:50 and 05:59, timeout 10 | refused "hard stop 23:50 ET", not run | the message names 23:40 |
| P3-B4 | 06:00, timeout 10 | runs | control: the same today |
| P3-B5 | 23:00, timeout 2940 (ends 23:50:00 with the grace) and 2941 | 2940 runs ("ends by 23:50 New York time"); 2941 refused "would pass 23:50 ET (2940 s left)" | 2940: refused (would pass 23:40) |

### 4d. New: lead-sync.sh's lock (class `LeadSyncLock` in test_loop_mirror.py; scratch mirror and home only)
- **P3-L1, the race (A2).** A `git` first on PATH (a script the test writes; it runs the real git, found by
  `shutil.which` before PATH changes) pauses only when `P03_PAUSE=<folder>` is set (lead-sync.sh unsets GIT_*
  only): after `git archive` it creates `<folder>/archived` and waits for `<folder>/release` (at most 60 s). Steps:
  start run 2 with the pause; wait for `archived` (its `.lead-sync-<pid>.tar` is in the mirror); start run 1 without it;
  wait 5 s for run 1 to end; create `release`; wait for both (60 s each). Expected after: both exit 0; run 1 was still
  running when run 2 was released and printed the waiting line; MIRROR_COMMIT.txt is HEAD's line; the mirror holds
  exactly HEAD's files plus MIRROR_COMMIT.txt (no `.lead-sync-*.tar` left); `_lead/` and `_handoff/` unchanged.
  Today (red): run 1 ends at once and its `find` deletes run 2's tar; run 2 then writes INCOMPLETE, empties the mirror
  and fails with "tar -x failed" (exit 1): the mirror INCOMPLETE, as F-SYNC1.
- **P3-L2, the refusal.** The test holds the lock itself (`fcntl.flock`, LOCK_EX, on the scratch home's lock file;
  flock(1) uses the same flock(2) lock); lead-sync.sh with `CRASHLAB_LOOP_TEST=1 CRASHLAB_LOOP_SYNC_WAIT=1`: exit 2,
  stderr "(waited 1 s): refused, the mirror is unchanged", the mirror's `sha_tree` equal before and after. Today: exit
  0, the mirror changed.
- **P3-L3** the lock path a symlink: exit 2 "is a symlink", the mirror and the link's target unchanged. Today: syncs.
- **P3-L4** the lock path a folder (can't be opened): exit 2 "cannot open the lock", the mirror unchanged. Today: syncs.
- **P3-L5** the wait override without `CRASHLAB_LOOP_TEST=1` is ignored: the lock held, `CRASHLAB_LOOP_SYNC_WAIT=1`, no
  switch: still running after 5 s (then its process group is killed by PID and reaped), the mirror unchanged. Today:
  syncs at once (exit 0).
- **P3-L6** a bad override in test mode (`0`, `301`, `1x`, empty): exit 2, the mirror unchanged. Today: syncs.
- The existing lead-sync, hook and handoff tests stay as they are and must still pass (no lock held in them).

## 5. Scope 5: comments
time-guard.sh header (lines 9, 12): 23:50 and the 23:40-23:50 warning, citing R336. run-block.sh header (15-16): 23:50,
R336. lead-sync.sh header: the lock (file, wait, refusal, exit 2), and why (F-SYNC1: another run's `find` removed this
run's archive). p01bkit.py and mutants.py are not edited (section 0).

## 6. Red, then green, and the commits (one milestone; the suite before each commit)
1. **Red** (tests written, `tools/loop/` untouched, equal to HEAD's): `rm -rf build/p01-tests; timeout 900 python3 -I
   -B tests/host/run.py docs/evidence/P-01/tools "P-03 red" > build/p03/red-run.txt 2>&1`; `red.txt` records the
   command, the SHA-256 of every tools/loop file and test file it used, and the result. A check script,
   `docs/evidence/P-03/red_check.py` (T-01g's red_check.py form with P-03's list, `-W ignore::ResourceWarning`, T-01f):
   every red test above FAILed with its tag and named reason as the first line of each failure block, every control
   and every other test passed, and its counts equal unittest's "Ran N tests".
2. **Red commit:** the test files, red.txt, red_check.py and its output, the suite records. In it `make host-test`
   exits non-zero by design: it stops at `docs/evidence/P-01/tools` with exactly the red set failing (tests/host
   passes before it); the later tools folders are run directly (P-01b lesson) and pass; `make hero-test` exits 0.
   That is the form of T-01g's red commit (R316). See Q2.
3. **Green:** the three scripts changed (sections 1-3, 5); the same command, `green.txt`, every test file's SHA-256
   equal to the red run's; `diff` of lead-sync.sh showing the unchanged steps.
4. **Green commit:** `make host-test` and `make hero-test` exit 0 (R305: the kernel-log check after each suite; a
   fault is re-run once and both kept). Then report.md (A5) and its commit. `locks/card` stays `T-07b` unless Q0
   is ruled otherwise.
Every commit by explicit path; `git show --name-only` lists only `tools/loop/`, `docs/evidence/P-01/tools/`,
`docs/evidence/P-03/` and `locks/card` (A3). The suite is run, read, then committed in a separate step.

## 7. Questions for the lead
- **Q1.** Two A1 cases cannot be red: 06:00 allowed (time-guard.sh, P3-G4) and a block run at 06:00 (P3-B4), because
  R336 leaves 06:00 as it is. The plan keeps them as controls that must pass on both. Every other A1 case is red.
- **Q2.** A4 says the suite exits 0 before each commit; the red commit holds failing tests by design. The plan follows
  T-01g's red commit (R316): the suite record shows exactly the red set failing and everything else passing.
- **Q3.** The test-only wait override (`CRASHLAB_LOOP_SYNC_WAIT`, 1-300 s, only with `CRASHLAB_LOOP_TEST=1`) is the one
  addition beyond R336's lock; without it P3-L2 waits 300 s. OK?
- **Q4.** The lock file `~/.crashlab-loop-sync.lock` (one for every mirror) and the 300 s wait: OK?

## 8. UNVERIFIED (not run or not checked)
- Every "today (red reason)" above is predicted from reading the scripts; the red run measures it.
- lead-sync.sh inside the builder's sandbox (section 3), and the lock under the real hook with the 515 MB archive: only
  the scratch tests run here. The owner's first real commit after green shows it in `~/.crashlab-loop.log`.
- The time-guard change in the installed hook: the hook runs this file from the repository (the owner's install of
  P-01); whether the installed settings point at this path was not checked in this session.
- This session's own hard stop stays 23:40 until P-03 closes (R336).
