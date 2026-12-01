## S-02 report

S-02 tested the spec's assumptions before the v1.0 lab is built (R186): eight experiments, each against a pass
condition approved before it ran (R299). The verdicts, with their commands, records and the spec decisions they
touch, are in `docs/evidence/S-02/results.md`. In short:

| Exp | Verdict | Touches |
|---|---|---|
| E1 deferred replies | PASS (run 2; run 1 INCONCLUSIVE, the red) | none (D6.2, D9.5 hold as tested) |
| E2 evidence when the controller hangs or is killed | FAIL (E2.h FAIL, only in mutation runs; E2.q PASS) | D2.10, D7.6, D2.6, D6.9 wording: `mutant=none` (R300) |
| E3 HAM restart | INCONCLUSIVE "HAM not installed" | D2.8 (a), D10.1 (a); D10.2 applies (R256) |
| E4 K5/K6 records | FAIL (F-H1; the rest in mutation runs) | D3, D5.1 wording |
| E5 timing-gate calibration | FAIL (c3 FAIL; c1 PASS; c2 FAIL beside the base rate; d43 PASS) | D4.9 (a) |
| E6 scenario expressiveness | INCONCLUSIVE (every case PASS; open rules OR1-OR5) | D7.4 and its parse rules, D6.2 (a), D6.3 (a) |
| E7 trace-to-cycle join | PASS | none (D8.4 holds as tested) |
| E8 libsecpolev beside tracelogger | FAIL (E8a FAIL; E8b FAIL beside it) | D12.1 (b) |

Every verdict that involves QEMU or time is in emulation, under the assumptions listed below and in each
experiment's note. Rulings: R299-R309, R311-R315 and R319-R322 (R316 and R318 are T-01g's; R310 and R317 are project
rulings outside this card).
Builder: Opus 5.5 in every session (the card names Opus 5.5 / xhigh). The NEXT files copied from NEXT 53 on name
high for NEXT 53 and 54 (R317 item 5) and xhigh for NEXT 55-57. Every QEMU
run and every build was the owner's, outside the sandbox: builds as owner steps, boots through listed run-block
blocks. The builder ran no QEMU and no licensed SDP tool (qcc, dumpifs and mkqnximage fail their licence check in the
sandbox). Its compile tries (stops Q1d, Q2, Q3) ran the SDP's `ntox86_64-gcc` directly and built nothing that was
booted. Nothing is pushed.

| Step | Exit code | Result |
|---|---|---|
| Plan `4c63248` (R299 `1ae93cd`) | - | pass conditions approved as written; no lock (Q1) |
| Stop H: scripts `d2e41d9`, records and note `811a941` (R300 `4f783de`) | 0 | E4 FAIL, E6 INCONCLUSIVE, E2.h FAIL |
| E7 record `5c01e8b` (the owner's decode) | 0 | E7 PASS |
| Stop Q1: package `88fa041`, note `11cba24` (R301 `aa37e32`) | 0 | E1 code, build, block listed |
| Owner step B, runs 1 and 2 (R302 `b03da6e`, R303 `76ef222`, R304 `e3fb374`); fixes `0fa1520`, `4d4bc7a`, `295c507` | 1 (stopped at `dumpifs -V`); 0 (`trial=DIFFERS`, build date only) | listing fix; build-date exclusion under guards |
| Machine faults (R305 `71a227b`, R306 `fa2c185`): four once-only faults in suite runs on 2026-11-28 | - | EXPO set to Auto; run 4 clean `c7de002`; re-checks 1, 2, 4 PASS `32d6df3`; the owner's re-check 3 PASS (R307 `bf800d2`) |
| E1 run 1 `c8fda98` | 0 | INCONCLUSIVE (`resmgr_attach` EINVAL; no case ran): the red |
| Stop Q2 `33cc52d` (R308 `1df0bfd`); E2q record `0f08f50` | 0 | E2.q PASS (10/10 rows); E2 FAIL |
| Stop Q1d `88626ae` (R309 `46591ec`); E1 run 2 `d497dfc` | 0 | E1 PASS (a-g): the green |
| Stop Q3 `ebde21b` (R311 `46f87e3`); trial ruling R312 `f9857dc`; stop Q3b `756a5d5` (R313 `b29c4f4`) | 0 | E8 design; shadow guards |
| E8 first record `4c3ca27` | 0 | INCONCLUSIVE (init EACCES in both runs, R311's rule) |
| Stop Q4a `0c8112a` (R314 `ec73e61`); paused for T-01g (R315) | 0 | E5 (a) design, block listed |
| E5 (a) record `7857f7d` | 0 | E5.c3 FAIL: E5 FAIL |
| Stop Q4b `66ade0a` (R319 `3c3a37f`); record `af6b44f` | 0 | E5.c1 PASS, E5.c2 FAIL, E5.d43 PASS |
| Stop Q4c `dfc5464` (R320 `5d4586b`); record `57b01a4` | 0 | one-CPU and shift-2 data |
| Stop Q5 `50d0713` (R321 `7a40a64`); read stop Q5r `10ba673` (R322 `ec84d47`) | 0 | learned part A; owner's choice (ii) |
| E8 block B record `83a423e` (NEXT 57 steps 1-2) | 0 | read checks PASS (54); E8 FAIL |
| Close (this commit; NEXT 57 step 3) | 0 | E3, results.md, this report, A1-A5 records |

Acceptance:
- **A1 PASS:** `python3 -I -B docs/evidence/S-02/a1_close.py > docs/evidence/S-02/a1-close.txt` (exit 0) ->
  `a1_close=PASS (36 checks, 12 rows)`.
  - For each of the 12 verdict records it checks three things: the record names its readout's commit and says the
    readout was that commit's blob; R299's `1ae93cd` is an ancestor of that commit; and the first run judged started
    after the readout's commit and after every ruling that approved its condition or readings.
  - Seed tries: `a1-seed.txt`, where each of the three checks fails alone on a seeded input (s1, s2, s3).
- **A2 PASS:** `results.md` has one row per experiment, E1-E8, each with its verdict, command and record. Each
  INCONCLUSIVE names its missing evidence:
  - E3: a HAM restart of a controller;
  - E6: the five parse rules the spec leaves open (OR1-OR5);
  - E1's run 1 (no case ran) and E8's first record (init failed in both runs) are kept as records and superseded by
    their reruns.
- **A3 PASS, with the lock's card (R299 Q1):** `a3-close.txt`.
  - `python3 -I -B host/freeze_check.py . S-02` refuses the non-T id, as R299 Q1 foresaw: it prints its usage text
    and exits 2 (`CARD_RE` `^T-[0-9]{2}[a-z]?$`, `host/freeze_check.py` line 54).
  - The same check with `T-04f`, the card `locks/card` holds, prints `lab_freeze=none`,
    `lab_freeze_changed_files=none`, `checker_v7=d416d11e...`, `checker_v7_changed_files=0` and exits 0.
- **A4 PASS:** `python3 -I -B docs/evidence/S-02/a4a5_close.py > docs/evidence/S-02/a4a5-close.txt` (exit 0) ->
  `a4a5_close=PASS (56 checks, 28 builder commits)`, at HEAD `83a423e`.
  - Each builder commit holds a suite record pair made before it: a `suite-*-host.txt` ending `host-test exit=0`
    with every result line PASS, and the same for `suite-*-hero.txt`. The faulted runs' records (R305) are listed
    beside them as data.
  - This commit's own suite: `suite-close.txt` (Tests, below).
  - Seed try: `a4a5-seed.txt` (T-01g's `12cead3` counted as a builder commit fails both checks, and only they).
- **A5 PASS:** the same script and record. Each builder commit's `git show --name-only` lists only
  `docs/evidence/S-02/` paths; none touched `locks/card`, as R299 Q1 ruled. For this commit, `git status --short`
  before it, taken after the close suite, lists only paths under `docs/evidence/S-02/` (`suite-close.txt`'s header).
- **A6 PASS (the owner's, 2026-11-28):** the owner's baseline gate at `fbc7860` with T-01d's 35 records (re-check 3,
  `stop-q1c.md` section 7). Its last lines, as NEXT 45 quotes them (`e1/e1.md` section 1):
  - `baseline gate: previous dc4e33a:...matrix-logblock-20261119T175705Z/matrix.json: 25 of 25 cells equal`;
  - `baseline gate: PASS (every row equal, every guarded file unchanged before and after the checker ran)`;
  - `exit=0`.

  The builder commits since then touched only `docs/evidence/S-02/` (A5). A re-run at this close is the owner's
  (UNVERIFIED after 2026-11-28).
- **A7:** this file.

Tests:
- **The suite before the E8 record commit** (NEXT 57 step 2), in this session's shell without the SDP
  (`compgen -e` lists no `QNX_`, `MAKEFLAGS` or `PYTHONDONTWRITEBYTECODE` name):
  - run 1 (`suite-q5b-run1.txt`) and run 2 (`suite-q5b.txt`): host-test PASS (1575 tests, 0 skipped) and every
    tools folder PASS, hero-test PASS (56 tests, 0 skipped), exits 0, the 36 files' hashes OK after each;
  - run 2 was made because three files changed after run 1 (the renamed check, its record and the note).
- **The suite before this commit** is `suite-close.txt` (with `suite-close-host.txt`, `-hero.txt` and `-times.txt`).
  It was made after this file was finished, and read before the commit, which came in a separate step.
- `git fsck --full` before this commit (R305), at `83a423e`: exit 0, 235 lines, all `dangling` (`fsck-close.txt`).
- No shadow field 2 in this commit's new files: `nofield2-close.txt` (`nofield2_q5b.py` and `nofield2_q5a.py` over
  them, each 4 of 4 pairs PASS).

Tool versions and exact command lines:
- **The QNX SDP:** 8.0. The owner's build records name the first two of these, and the boots' serial logs the
  third:
  - `ntox86_64-gcc (QNX8.0.0-rfe1c11236e8a392fdc575fe111bbc8aa4f10d82b-500) 12.2.0`;
  - the SDP's GNU Make 4.4.1;
  - the guest's `uname -a`, `QNX noname 8.0.0 2026/06/05-16:26:03EDT x86pc x86_64`.

  For example: `e8q5/records-q5b/build-q5b.txt`, and line 25 of `e8q5/records-q5b/e8a/serial-excerpt.txt`.
- **QEMU:** `/usr/bin/qemu-system-x86_64` 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), TCG, `-cpu max`, 1 GiB. Two virtual
  CPUs, except E5's one-CPU runs (`-smp 1`) and shift-2 recordings (S-01's Rn2b line).
- **qcc:** the SDP's, with the lab's flags (`-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror`), by the
  owner's builds only.
- **Host:** WSL2, `Linux 6.18.58.1-microsoft-standard-WSL2 x86_64`; Python 3.12.3 for the readouts.
- **Command lines:** every boot's QEMU line, its word diff against the lab's (R223), and every build command are in
  each stop's records (`*/records*/run.txt`, `qemu-word-diff.txt`, `build-*.txt`). Each readout's command is in
  `results.md`.

Hashes (SHA-256):
- **Every file a stop or record committed** is listed with its SHA-256 in that stop's list: `h1-files.sha256`,
  `h2-files.sha256`, `q1-files.sha256`, `q4b-files.sha256`, `q4c-files.sha256`, `q5-files.sha256`,
  `e5a-files.sha256`, `e5b-files.sha256`, `e5c-files.sha256`, `e8q5-files.sha256`, `e8q5b-files.sha256` and
  `close-files.sha256`. Each list's `sha256sum -c` is in its stop's suite record (`suite-*.txt`). The other stops'
  files are in their commits.
- **The readouts that judged**, each the blob at its `--rev` (`a1-close.txt`):
  - `e4_records.py` `3869a324...`, `e2h_rows.py` `19ba812f...`, `e6_readout.py` `802dc72a...`, `e7_join.py`
    `64797be5...` (all at `d2e41d9`);
  - `e1_readout.py` `e88070d8...` (`88fa041`), `e2q_readout.py` `5eb94b27...` (`33cc52d`);
  - `e8_readout.py` `867250d1...` (`ebde21b`), `e8q5_readout.py` `a698469d...` (`50d0713`);
  - `e5_gate.py` `77b52010...` (`0c8112a`), `e5b_gate.py` `b7a389d8...` (`66ade0a`), `e5c_gate.py` `a9bb705b...`
    (`dfc5464`).
- **Images, binaries and serial logs:** in each run's `run.txt` and each build record, never committed (card scope 3).
  For example E8's block B: build record `11293266...0c00`, `e8_monitor` `ea4d1f6b...`, `libsecpolev.so.1`
  `026671f4...`, the policy copy `fe7059d7...`.
- **QEMU:** `8a35ccba41582fc6c38b9df85fc9e35fa1d42f414d2d7d8090ee9b2f5e7c0854`.

Commit: the commit that adds this file, on top of `83a423e` (not pushed).

Model / effort used, and any escalation:
- Opus 5.5 in every session: high for NEXT 53 and 54 (R317 item 5), xhigh for NEXT 55-57, as the copied NEXT files
  record.
- Forks of the session (the same model) drafted scripts in session scratchpads at several stops, as each stop note
  says. I read and tried each file before its commit.
- No escalation.

Assumptions every verdict depends on:
- **In emulation:**
  - QEMU 8.2.2 with TCG on the owner's WSL2 host, the lab's QEMU line with only the run folder's paths changed, no
    `-icount` (but E5's shift-2 recordings) and no `sleep=` option;
  - memory with EXPO on Auto from 2026-11-28 (R306);
  - the host's other load is UNVERIFIED, though the owner quit Docker Desktop before the Q4c and Q5 A blocks;
  - nothing else ran on the machine during E5's timing blocks (R318).
- **The images:** the lab's own `make target` and `make image` output, at each stop's commit, in a scratch clone. The
  scratch programs were added by a second mkqnximage run, trusted only after the unchanged-image trial gave
  `trial=SAME` under the guarded exclusions (R304, R312).
- **Scratch code only:** every experiment program is throwaway code under `docs/evidence/S-02/scratch/`. The lab's
  files, lab_test, the policy, the checker and the contracts are unchanged (A5). E8 used a scratch lab_test copy and a
  scratch policy copy (`results.md` section 3).
- **The K cells** in E2q's and E5's readouts are "checker-v7 rules, run gate not run" (R212). They describe the
  experiment and are never a verdict of the lab.
- **Time:** E5's timing is from the guest's `CLOCK_MONOTONIC` (simd's `wall_ns`), against a 5 ms limit. Nothing here
  says anything about real hardware timing.

UNVERIFIED (not run or not checked):
- Every item `results.md` section 3 lists from the rulings. Among them:
  - why E5's two-CPU runs stalled where the one-CPU runs did not;
  - why only traced E5 (a) rows withheld M3 early;
  - the run gate on a calibration run folder;
  - e2-hang's `pause()`;
  - why `ctl_user`'s shadow line repeats;
  - where the `sde`/`sdg` I/O errors came from;
  - that libsecpolev was served through secpolgenerate in open mode.
- **E8, block B:** the cause of the exchanged permission names (F-Q5b-1); the cause of E8a's missing events (F-Q5b-2;
  QNX's page says libsecpolev reports no events while tracelogger runs, and the records agree with it); whether the
  attach alone was the missing rule; the monitor's own type.
- **E3:** everything; HAM is not installed.
- **A6:** a re-run of the baseline gate after 2026-11-28.
- **Repeatability:** one completed run per image for E1 (run 2), E2q and E8's block B. E5's counts come from 6, 4, 2
  or 1 runs per configuration.

Deviations from the card and open questions:
1. **No lock** (R299 Q1): `locks/card` stayed `T-04f`, so A5's "and `locks/card`" lists nothing. A3 was run with the
   card id S-02, which `freeze_check.py` refuses, and then with `T-04f` (`a3-close.txt`).
2. **E8's pass condition was reached only at the second attempt.** The first record was INCONCLUSIVE by R311's added
   rule. A policy-generation stop (R314) and the owner's choice (ii) (R322) added a scratch type with learned and
   documented rules. The lab's own policy is unchanged.
3. **E5.d43 was added at stop Q4b** (R299 Q8, approved by R319 before its block ran).
4. **Open questions for the lead** (`results.md` section 5):
   - Q-E8-1: E8b FAILs only by the exchanged names; does its record count as data for D12.1's amendment?
   - Q-E8-2: R311 Q-Q3-6's owner decode (`PERM_TEST` events in a committed traced row) is now due, since E8a failed.
     It was not done at this close.
5. **Carried to the spec amendments the lead drafts** (CONTEXT section 5 step 3):
   - D3 and D5.1's wording (F-H1);
   - `mutant=none` wherever a statement means the lab's own records (R300);
   - OR1-OR5 and the per-tick ddmin note (D7.4);
   - D4.9 (a) with Q4b's and Q4c's data;
   - D12.1 (b) with E8's two records, F-Q5b-1, F-Q5b-2 and the `pidin -f a_n` finding;
   - E3 under D10.2.

Mistakes this round:
- **E7's join ran before its commit** (stop H), on a stale decode left in `build/`, when I meant to try only the
  "decode has not run" branch. Caught at once and kept as `e7/precommit-run.txt`, NOT A RECORD (R300 Q-H3). The
  record ran on the owner's new decode, with the script unchanged.
- **Planner's facts that were wrong** (`plan.md`):
  - F5: logblock rows never end with a write waiting (F-H5).
  - F7: the header does declare `secpolev_get_dropped_count()` (F-Q3-2).
  - E8's design: lab_test could not trace C9, since `row_c9` has no `kt_begin` (F-Q3-1).

  The last two were found before any code; F5 was found from the data.
- **E1's first build script asked dumpifs for a digest (`-V`)**, which needs the SDP's qcrypto library, not set up on
  this host. That stopped the owner's first build (R302). It also expected the `Checksums:` line of the docs'
  example, which the installed dumpifs does not print (R307).
- **E1's first run:** `e1_srv` called `dispatch_context_alloc()` before `resmgr_attach()`, so the attach failed with
  EINVAL and no case ran. The compile try could not see it. Fixed at stop Q1d; run 2 was the green.
- **A suite (E1 run 2's record) ran in a session that had inherited the SDP's environment.** It gave 101 failures.
  It was rerun without the SDP, and both runs were recorded (R311).
- **The re-check script's first try** read the committed records at a wrong path, before its record (R307 accepted
  it as the script's own fault).
- **Stop Q5 predicted that the monitor's start would fail beside secpolgenerate**; it succeeded (R322).
- **This session:**
  - One check of the block-B read check had a name holding a word CLAUDE.md bans in output. It was renamed
    `build_enforcing` before the commit. The read checks and their hashes were re-made, and the suite run again
    (`suite-q5b-run1*` is the first run).
  - My first reading of the kernel log's boot time (`/proc/uptime`) was about 110 s off, and I wrote from it that the
    clock moved during the block. The journal's boot list (`e8q5/boots-q5b.txt`) and a second read (about 190 s off)
    corrected it before the commit: whether the clock moved during the block is UNVERIFIED.
  - The A4/A5 script's first try took hero-test's `nodejs` info line for a result line. Fixed before its record.

Lessons for CLAUDE.md (owner applies; candidates from the stops, for the lead):
- A pass condition names which runs it covers (for example runs with `mutant=none`) before it runs; otherwise
  deliberate mutation runs decide it (R300).
- An exclusion is written from a real output of the tool, never from its documentation's example. It leaves lines out
  by their exact form, never by a prefix (R307, with traceprinter's R199/R206).
- A compile check of QNX code cannot catch an API-order fault. Before a scratch resource manager boots, compare its
  call order with a lab program that works (simd): `dispatch_context_alloc()` before `resmgr_attach()` gave EINVAL
  (R308).
- Before trying a script's "input missing" branch, show that the input is missing: a stale decode in `build/` made
  E7's try run the whole join (R300 Q-H3).
- A learning (open-mode) run cannot show a need that its own mode serves another way. By R322's reading (UNVERIFIED),
  libsecpolev went through secpolgenerate there, so the monitor's own `_tracelog` attach never appeared among the
  learned rules.
- Before a reading matches records by a name a library reports, try that name against a decision the policy can make
  only one way, in the same mode as the verdict's runs: the open-mode run named the permissions as simd checks them,
  and the enforcing runs exchanged them (F-Q5b-1).
- Map kernel-log times to UTC from the journal's boot list, not the clock minus `/proc/uptime`. The WSL clock moves
  (journald's "Time jumped backwards" lines), and two uptime estimates 21 minutes apart were 110 s and 190 s off
  (`e8q5/boots-q5b.txt`, `e8q5/e8q5b.md` section 2).
- A plan fact that a header or program lacks something cites a search of the whole file for the name (F7). A plan to
  trace a row checks that the row's code calls the tracing hooks (F-Q3-1).
- Already in CLAUDE.md, so not repeated: check `compgen -e` for the SDP before a suite (R311, T-01g); the
  machine-fault rule (R305).

The owner's first step: type `! tools/loop/handoff.sh docs/evidence/S-02/report.md` (nothing to run).
