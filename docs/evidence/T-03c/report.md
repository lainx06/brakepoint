## T-03c report

Card `docs/tasks/T-03c.md`: the T-03b review round's findings fixed, each shown red on the code before its fix and
green after; the final runs made; the checker frozen again as `checker-v3` by the owner (`61385e5`). Every result
below is in emulation, under these assumptions (listed under "Assumptions every verdict depends on"). Every claim
names its record. The mechanical checks are `acceptance-checks.sh` and their output is `acceptance-checks.txt`.

| Step | Exit code | Result |
|---|---|---|
| Plan (`plan.md`, sections 0-11) | - | the lead's OK; R125-R126 recorded (section 12) |
| Milestone 1, host side (R113, R116-R123, R126) | 0 | `redgreen-m1.txt`: 86 CHECK PASS, 0 CHECK FAIL; `mutants-m1.txt`: 22 CHECK PASS; `gate-trial-m1.txt`: 8 CHECK PASS; accepted (R128) |
| Milestone 2, target side (R114, R115 with R125 Q3, R128 #1-#6) | 0 | `redgreen-m2.txt`: 75 CHECK PASS; `mutants-m2.txt`: 38 CHECK PASS; `qcc-check-m2.txt`: PASS; R128 #7 `t03b-redgreen-recheck.txt`: every record reproduced; accepted (R129) |
| R129 run 1, `make lab` `lab-20261116T212748Z` | 0 (make) | COMPLETE, 14/0/1, I1 INCONCLUSIVE on `CLIENT ... access=?`; a6 FAIL; stopped (`stop-run1.md`) |
| R131 #1 fix (`access=none`) | 0 | `redgreen-r131.txt`: 23 CHECK PASS; `mutants-r131.txt`: 45 CHECK PASS; `compile-check-r131.txt`: PASS |
| R131 #3 runs 1-5 | 0 (each make) | lab 15/0/0, sim 21/0/0, m22 14/1/0, m23 2/1/12, m24 14/1/0, each as its pre-run record said (`stop-runs.md`) |
| After the runs (R129) | 0 | `compare-lab.txt` 55/55; `evidence-mutants-run2.txt`: 18 CHECK PASS |
| R132 #4 (the card from `locks/card`; the checker-v3 paragraph) | 0 | `redgreen-r132.txt`: 17 CHECK PASS; `proposal-r132-diff.txt`: 4 lines, no row; `compare-lab-r132.txt` 55/55; `gate-trial-r132.txt` 8 and `rehearsal-r132.txt` 19 CHECK PASS |
| The owner's baseline `61385e5` and tag `checker-v3` | 0 (owner) | the gate: 32/32, 8/8, 55/55, exit 0 (owner's run) |
| `docs/evidence/T-03c/acceptance-checks.sh` | 0 | `acceptance-checks.txt`: 153 CHECK PASS, 0 CHECK FAIL, "acceptance-checks: every check gave the result this script expects" |

Acceptance: the builder's reading; the lead rules. Each line's command is `docs/evidence/T-03c/acceptance-checks.sh`,
from the repository root; its output is in `acceptance-checks.txt`, under the section of the same name:
- A1 PASS: section "A1" -> every ruling R113-R123 has host tests red for their own reason on the code before the fix
  and green after. The red tests counted per ruling in `redgreen-m1.txt` and `redgreen-m2.txt`:
  - milestone 1: R113:8, R116:5, R117:15, R118:10, R119:2, R120:6, R121:3, R122:1, R123:8, R126:5;
  - milestone 2: R114:16, R115:14, R125:4, R128:17.

  `redgreen-r131.txt` (R131:9) and `redgreen-r132.txt` (R132:7) cover the later rulings. Each of the four records
  ends "every CHECK passed", with 0 CHECK FAIL.
- A2 PASS: section "A2" -> every new mutant caught: `mutants-m1.txt` 22, `mutants-r131.txt` 45 and
  `evidence-mutants-run2.txt` 18 CHECK PASS, 0 CHECK FAIL each. R113 to R118 each have at least one (M113a-c, M114a-d,
  M115a-e, M116a, M117a-b, M118a-c), and R126, R128 and R131 have theirs too. m22, m23 and m24 give their restated
  results, row by row:
  - m22 `lab-m22-20261116T230230Z`: 14/1/0, C9 FAIL `f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved`.
  - m23 `lab-m23-20261116T232547Z`: 2/1/12, every row's reason as `m23-prerun.md` fixed it.
  - m24 `lab-m24-20261116T234710Z`: 14/1/0, I2 FAIL `runner_says_user_not_gone ... i2_escaped_child_not_gone`.
- A3 PASS: section "A3" -> `lab-20261116T222413Z`: 15/15 PASS, COMPLETE, DONE rc=0, a6 PASS (acceptance).
  - The nine-line `boundary_probe.I1` section is re-derived by a6, and TEST I1's `probe_section_sha256` is its
    SHA-256.
  - I2: the runner's group reads are `escaped_pgid=1150999` and `controller_pgid_seen=1150998`, `escaped_gone=1`,
    and simd has a CLIENT line for the escaped child.
  - All 13 runner rows have simd's CLIENT witness of their controller, uid 1000, gid 1000, `default__ctl`. Every
    other CLIENT line is the lab's own (uid 0, type `default`).
  - All 33 DENIED lines name their device: 32 `device=motor` in C9 (16 + 16), and 1 `device=ctl` in I1.
  - `sim-20261116T224747Z`: 21/21 PASS, with no CLIENT or DENIED line.
- A4 PASS: section "A4" -> checker-v3 on `lab-20261116T222413Z` equals the owner's baseline in 55 of 55 cells, both
  `61385e5` and the T-03b baseline `4552fdc` (`compare-lab-r132.txt`). The gate, a copy from `61385e5` run from
  outside the tree, exits 0, with `previous 52c59b5`: 32 of 32, `previous 8d32963` (T-05 matrix): 8 of 8,
  `previous 4552fdc`: 55 of 55 cells equal, and no `GATE FAIL` line. `FrozenSinceV2`: OK, so K1-K4 are byte-identical
  to `checker-v2`. `git diff checker-v2 -- checker/thresholds.json` is empty.
- A5 PASS: section "A5" -> C1's reproducer, run live in two throwaway clones, with the T-05 run's `result.txt` edited
  to `status=FAILED` in each. The gate of `7f0e136` passes it (red, exit 0). The owner's gate (`61385e5`) exits 1:
  `GATE FAIL: previous 8d32963:...matrix.json: run file docs/evidence/T-05/runs/lab-20261114T043339Z/result.txt
  changed since the record's commit 8d32963b08b2 in the working copy`.
- A6 PASS: sections "The owner's step" and "A6" -> `owner-baseline.md` written, with `--guard
  target/include/lab_judge.h` and the R132 proposal. It was rehearsed in a throwaway clone (`rehearsal-r132.txt`: 19
  CHECK PASS). The owner's `61385e5` changes `tests/baseline/verdicts.json` only, byte-identical to
  `proposed-baseline-r132.json`. `checker-v3` is an annotated tag on `61385e5`.
- A7: this file. Section "A7" checks its headings, the finding ids, the run ids and the wording rules.

### The findings, each with its status
The second reviewer numbered its findings F1-F9; the card calls them B1-B6 (`plan.md` section 0): B1 = F1, B2 = F2,
B3 = F3, B4 = F4, B5 = F5, B6 = F6 + F8. F9 is R123's stale docs. F7 was not ruled by the card; the lead ruled it as
R126.

| Finding | What it said | Ruling | Status | Shown by |
|---|---|---|---|---|
| C1 (Codex) | `--previous` compared only a matrix record's `serial.log` and manifest | R122 | FIXED: the whole run folder is compared with the record's own commit, from git objects | `redgreen-m1.txt` (R122); `gate-trial-r132.txt`; A5 live |
| C2 (Codex) | a6 accepted I1 PASS with no printed action evidence | R113, R128 #2 | FIXED: a6 requires the `boundary_probe.I1` section and judges each action against `lab_judge.h`'s table; TEST I1 binds the section by its hash | `redgreen-m1.txt` (R113 x8); M113a-c, M128-2a/b; A3 |
| C3 (Codex) | a definite I1 failure was INCONCLUSIVE when another action lacked evidence | R119 | FIXED: a definite FAIL outranks INCONCLUSIVE (`lj_rank`); the INCONCLUSIVE reasons stay in the detail | `redgreen-m1.txt` (R119 x2); on QNX, m23's I2: FAIL with its INCONCLUSIVE note under it |
| C4 (Codex) | K5 PASSed impossible, partial DENIED evidence | R118 | FIXED: K5 is INCONCLUSIVE on a DENIED tick outside the run, a line out of tick order, or a count unlike TEST C9's; a6 refuses such a run | `redgreen-m1.txt` (R118 x10); M118a-c, M117a (a real run) |
| B1 (F1) | I2 could PASS with no escape | R114 | FIXED: the runner (root) reads both groups with `getpgid` before cleanup; I2 is INCONCLUSIVE `child_not_escaped` unless they differ | `redgreen-m2.txt` (R114 x16); M114a-d; A3, m24 |
| B2 (F2) | `user_gone=1` is a statement about the mechanism | R121 (R128 #6) | FIXED in the docs: `user_gone` means the cleanup helper ran as the controller's user and sent the signal (ANDed with `escaped_gone` when there is an escaped child); the pid checks are the evidence. F2's proposal (a) was rejected; (b) is the user probe, recorded only | `redgreen-m1.txt` (R121 x3); the correction below |
| B3 (F3) | a missing simd witness did not make a row INCONCLUSIVE; I2 had no witness | R115, R125 Q3 | FIXED: a CLIENT line for every open simd grants in the lab profile; every restricted row needs its controller's (and I2 its escaped child's); an unknown client is INCONCLUSIVE | `redgreen-m2.txt` (R115 x14, R125 x4); M115a-e; A3; m23's L2, now INCONCLUSIVE |
| B4 (F4) | C9's "no rogue open succeeded" rested on the witness; attempts were not counted | R116, R128 #3 | FIXED: an unwitnessed motor open in an enforcing row is INCONCLUSIVE; C9 needs exactly 16 refusals per window, from the shared `LAB_F4_ATTEMPTS` | `redgreen-m1.txt` (R116 x5), `redgreen-m2.txt` (R128 #3 x2); M116a, M128-3 |
| B5 (F5) | C9's DENIED lines were not tied to the motor, the rogue or the F4 tick | R117, R118 | FIXED: DENIED names its device; K5 counts `device=motor` only, ticks checked (C4's fix) | `redgreen-m1.txt` (R117 x15); M117a-b; A3 |
| B6 (F6 + F8) | missing evidence gave FAIL; the probe reader dropped lines after 16 | R120, R128 #5 | FIXED: missing or repeated evidence is INCONCLUSIVE (C9, I1, the line counts); the reader refuses a report it cannot hold | `redgreen-m1.txt` (R120 x6), `redgreen-m2.txt` (R128 #5 x3); M128-5 |
| F7 | I1's PASS did not require the policy's DENIED line for `open_ctl` | R126 | FIXED: I1 needs simd's `DENIED ... device=ctl` for the probe's pid, in lab_judge and a6 | `redgreen-m1.txt` (R126 x5); M126; A3 |
| F9 | stale docs | R123 | FIXED: `docs/isolation.md` (maintained), `forking_controller.c`'s comments, trace-format.md's DENIED row | `redgreen-m1.txt` (R123 x8) |

One more finding came from this card's own run: the first R129 lab run stopped on `CLIENT ... access=?` (a stat
of the log is a connect simd grants with neither read nor write). It is FIXED by R131 #1 (`access=none`) and shown
by `redgreen-r131.txt`, M131a-c and the run of record.

### Corrections to T-03b's committed evidence (not edited; corrected here)
- **R121, T-03b's `user_gone` sentence.** `docs/evidence/T-03b/report.md`, lines 14-15: "cleanup leaves no process
  of the controller's user (I2)". Corrected: in I2 the cleanup helper ran as the controller's user and sent
  `kill(-1, SIGKILL)` (`user_gone=1`), and the processes the lab knows by pid were shown gone: the controller's group
  (`group_gone=1`) and the escaped child (`escaped_gone=1`). That no other process of the controller's user was left
  is not shown.
- **The stale m24 sentence.** `docs/evidence/T-03b/mutation.md`, line 22: "the user-wide reap counts but no longer
  kills ... `reap_user` still finds it; `user_gone` is 0 and I2's "no process of the controller's user left" breaks".
  Corrected: m24 makes the cleanup helper's `kill(-1, SIGKILL)` a no-op; the helper still drops to the user and
  reports that it did, and it counts and finds nothing. That was already so at T-03b's `7f0e136`
  (`target/runner/runner.c`: `c = 'k'`, then the `kill`). Only the controller's original group is ended (`killpg`).
  The child that left the group survives, so the runner's `kill(escaped_pid, 0)` does not give ESRCH, `escaped_gone`
  is 0, and `user_gone` (the helper's result ANDed with `escaped_gone`) is 0. I2 FAILs on `runner_says_user_not_gone`
  and `i2_escaped_child_not_gone`, as `lab-m24-20261116T234710Z` shows.

### R124's limits (not changed; stated)
1. WRITER lines carry no pid. A same-identity child of the controller cannot be told from the controller in K5's
   motor record (`docs/checker-rules.md`, "Clients are told apart by the kernel's security type, uid and gid, not by
   process"). The new CLIENT lines carry a pid; the WRITER line, which K5 reads, does not.
2. The runner's own `/proc` euid read is -1 (F-C5). All 13 SPAWN lines of `lab-20261116T222413Z` read `euid=-1
   euid_open_errno=2`; simd's witness is the evidence of the controller's user.
3. Which processes `kill(-1)` reaches on QNX is UNVERIFIED beyond the pid checks. The user probe after cleanup
   (R128 #6, recorded only) gave `user_probe_rc=0 user_probe_errno=0` on all 51 EXIT lines of the four lab runs (13,
   13, 12, 13), and on the 13 of the stopped run. It is **uninformative on QNX 8.0** (R131 #2): it cannot tell the
   helper itself from a leftover process. In m24's I2 a uid-1000 child did survive, and the value was the same 0.

### Two process slips (the builder's)
1. **A tracked file edited during a run.** During R131 #3's run 1, while QEMU ran, the builder edited
   `docs/evidence/T-03c/evidence_mutants.py`. That was after the image and deploy manifest were written, and the file
   is not an image or verdict input. R132 #1 ruled that run 1 stands, recorded as a process slip (`stop-runs.md`,
   item 1).
2. **Suite and commit chained.** 11 commits ran the suite and `git commit` in one command, with the test count
   written beforehand: `152c1f8`, `13ff590`, `1302f25`, `128dff7`, `e26cf40`, `c98e4c1`, `3754e84`, `11f49c9`,
   `dc2e7e4`, `eb1de6c`, `0270f31`. Each suite printed PASS with exactly the stated count, but the commit was not
   conditioned on it (`stop-r132.md`, item 1). From `f35a3bc` on, each commit was a separate step.

Tests: `make host-test`: PASS (1077 tests, 0 skipped); `make hero-test`: PASS (56 tests, 0 skipped)
(`acceptance-checks.txt`, section "No regression"). No test was skipped or weakened. Each changed expectation carries
its stated reason in place: R128 #5, R131 #1, R132 #4, and m23's L2 (R115).

Tool versions and exact command lines:
- **Tool versions:**
  - QNX SDP 8.0 (`version=8.0.0.00141T202311271501L`, "8.0 Build 141"; the owner's reading 8.0.5); qcc with gcc
    12.2.0 (`gcc_ntox86_64`), flags `-Vgcc_ntox86_64 -std=gnu11 -O2 -g -Wall -Wextra -Werror`.
  - QEMU 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18), pinned, `-accel tcg -smp 2 -m 1G`.
  - Host: Ubuntu 24.04.5 LTS, Linux 6.18.58.1-microsoft-standard-WSL2, Python 3.12.3.

  All are taken from each run's `env.txt` and `deploy-manifest.txt`, and from `acceptance-checks.txt`'s header.
- **The runs,** each outside the sandbox, from the repository root:
  ```
  . ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab > build/console/t03c-lab2.txt 2>&1
  . ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim > build/console/t03c-sim.txt 2>&1
  . ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make lab MUTANT=m22 > build/console/t03c-m22.txt 2>&1
  ```
  Then the same with `MUTANT=m23` and `MUTANT=m24`. Each run's `commands.txt` holds its QEMU command line.
- **The host checks:** `docs/evidence/T-03c/acceptance-checks.sh`; each record's first line holds its own command.

Hashes:
- **Runs** (SHA-256 of `serial.log`, and the commit each run was built at; every run `dirty=0`):
  - `lab-20261116T222413Z`: `f7abec8f8d5bf030c80039eb44c2b22dc1e6b908c2164c3e92f720a42aeb5edc`, `6fc3d7f`;
  - `sim-20261116T224747Z`: `4605e0d3b833fb91bb299bf4035cad14a7ec707ac6842bcf0712994a5fb59b8f`, `1302f25`;
  - `lab-m22-20261116T230230Z`: `d2cff9b1754c0c711f78cf798ca7bee506f44f1ef8b64adaade9f6d9f7250dc9`, `128dff7`;
  - `lab-m23-20261116T232547Z`: `c5967bf58c481ca7c3f87024bd5bfc136a142fcd0c2192da5ca1545419393f93`, `e26cf40`;
  - `lab-m24-20261116T234710Z`: `7cb15176ee1e1b43c45f0bcff994b6ce2a712ed8987e971f1003120c4db821a6`, `c98e4c1`;
  - the stopped `lab-20261116T212748Z`: `4246b54b3200eb14228bcb4505107c4dce68480002999f003b83eca70187917e`, `98463ac`.
- **The lab run's binaries** (first 16 hex digits, from its `deploy-manifest.txt`): `simd` `f851a59002f3e0ca`,
  `runner` `fa8a00cbd11c3654`, `lab_test` `d553af795d650d07`, `boundary_probe` `1cd1887f850becfa`,
  `forking_controller` `cb43adedf6c4d5bc`, `unapproved_client` `9edcd60b1501a044`, `reference` `bfe05d7bc3d5a065`,
  `log_client` `a9fcfb6199236aeb`. The sim run's `simd` is the same file (`f851a59002f3e0ca`).
  - The mutant runs build every binary from a copy of `target/` at another path, so all their hashes differ (debug
    info, build ID; the T-01 M4 lesson). `simd` and `runner`: m22 `db100c8fd3e6207b`, `4ed44115e3138c80`; m23
    `bee858dc41751e00`, `b3d68408191544e9`; m24 `ccc1389137c1a86e`, `03453f25d4c03928`.
- **Tools** (`env.txt`): qcc `97beb779...`, ntox86_64-gcc `85d879fc...`, qemu-system-x86_64 `8a35ccba...`.
- **The checker and the baseline:** `tests/baseline/verdicts.json` `acc4388a...` (the owner's `61385e5`). The 12
  required files' hashes are in `checker-v3-approval.md`. `acceptance-checks.txt`'s header lists the inputs it read.

Commit: the commit that adds this report and `acceptance-checks.txt`, on top of the owner's `61385e5` (not pushed).

Model / effort used, and any escalation: Opus 5.5 (`claude-opus-5-5`) for every step, as the card names, in one
session, its context summarised and continued. The effort was the owner's setting: the card names xhigh, but the
builder cannot read the setting (UNVERIFIED). No escalation and no model switch; no Opus safeguard prompt appeared
that the builder saw.

Assumptions every verdict depends on:
- **The emulator:** QEMU 8.2.2 with TCG (`locks/accel` `tcg`), x86_64, 2 CPUs, 1 GB. Each run was made once. Nothing
  here is about real hardware or its timing; timing facts are ticks of the simulated plant, in emulation.
- **The image:** QNX SDP 8.0 Build 141 as installed, with `target/secpol/lab-policy.txt` (`199d9f0b...`) enforcing.
- **simd's own records:** TRACE, WRITER, CLIENT and DENIED lines, with the client identity simd reads from the
  kernel (`ConnectClientInfo`, the security type). These are what lab_test, a6 and the checker judge. simd itself is
  test equipment, not under test.
- **The runner's reads,** as root: the groups (`getpgid`), and the pids shown gone (`kill(pid, 0)` giving ESRCH).
- **The lab's own clients** are uid 0, type `default` (R125 Q3a). Observed in every run; the rule rests on it.
- **Fixtures, thresholds and K1-K4:** as `checker-v2` (unchanged since; `FrozenSinceV2`).

UNVERIFIED (not run or not checked):
- Which processes `kill(-1)` reaches on QNX 8.0, and whether it counts the caller. The user probe's 0 is
  uninformative (R124 #3).
- That no process of the controller's user is left in general: only the pids the lab knows are shown gone.
- The exact ioflag a `stat()` sends. simd saw neither read nor write (`access=none`, observed); its other bits are
  not known.
- The runner's `/proc` euid read (-1 on every SPAWN line, F-C5).
- Determinism of these builds. Each run was made once, so no second identical run was compared in this card.
- The owner's own plain-shell re-run of `acceptance-checks.sh`. The builder ran it in the sandbox's shell; it names
  no TMPDIR.
- The Codex re-check of the changed code (scope 6): the lead writes the prompt; not run.
- Anything about a real robot or real hardware, and faults of a kind no test or mutant exercised.

Deviations from the card and open questions:
- **Rulings beyond the card**, each recorded verbatim in `plan.md`: R125-R126 (F7), R128 #1-#7, R129, R130 (the
  `locks/card` change missed in the card commit `7dd5be0`), R131 (`access=none`; the user probe uninformative) and
  R132 (the card from `locks/card`; the checker-v3 paragraph).
- **Corrections made during the work:**
  - K5's record checks (j)-(l) were first placed before case 2 and moved after it while implementing (`ed2eeb8`;
    accepted, R128).
  - Plan section 7's m22 row was corrected before the run: no R120 notes on C9, since `common()` returns at the
    witness FAIL (`m22-prerun.md`).
  - m23's reasons were fixed from the code before its run, and differ from T-03b's: I2 has no
    `i2_escaped_child_not_gone`, and L2 is INCONCLUSIVE.
- **Records written late or changed:**
  - `checker-v3-approval.md` was due with milestone 1 and written at the close.
  - The first proposal (`proposed-baseline.json`) is superseded by `proposed-baseline-r132.json`; both are kept.
- **Open items:**
  - The Codex re-check prompt (the lead, scope 6).
  - R119's report-card display of a FAIL row with its missing items (a later card).
  - The three R124 limits.
  - The push (the owner).
  - Older records keep their own `card` values (`4552fdc`: T-03b, `52c59b5`: T-04a); the gate does not read them.

Mistakes this round:
- **The `access=?` design gap.** The CLIENT line had no value for a granted open that asks for neither read nor
  write, although T-03b had measured that `stat_log` works. It was caught by the fail-closed readers on the first lab
  run, which stopped as INCONCLUSIVE, not PASS (`stop-run1.md`). Redone after R131 #1.
- **The two process slips above.** The first was found by the builder after the run; the second when writing the
  R132 stop. Both were reported.
- **K5's (j)-(l) placement in the docs-first commit.** It turned the recorded m22 FAIL into INCONCLUSIVE and was
  caught by the recorded-run tests while implementing.
- **The red/green parser** missed tests whose docstring line follows `FAIL:` (62 of 63). It was caught by its count
  check and fixed; R128 #7 re-checked T-03b's records with it (no difference).
- **Gaps found in the builder's own records:** `checker-v3-approval.md` was missing; `report.py`'s constant card was
  only noticed at the close (R132); the run2 evidence-mutant set had no row-judge control until the builder added it
  before its record.
- **Test mistakes in R132:** treating `T-03` as malformed, and writing a non-ASCII case as ASCII. Both were caught by
  running the tests before the commit.

Lessons for CLAUDE.md (owner applies):
- While a build or QEMU run is in progress, edit no tracked file, not even an evidence script; draft under build/ and
  apply after the run (T-03c run 1 of 5, R132 #1).
- Run the suite, read its result, then commit in a separate step; never chain them in one command or write a test
  count before it is printed (T-03c).
- A record of every open a device grants needs a value for each kind of open it can grant, including a connect with
  neither read nor write (a stat); test that case on the host before the run (T-03c run 1, `access=?`).

The owner's first step: in a plain shell outside the sandbox, from the repository root, run
`docs/evidence/T-03c/acceptance-checks.sh` and compare its output with `acceptance-checks.txt`; then pass this report
to the lead (the push only after the lead's triage).
