# S-02 results: E1-E8 (card scope 4, A2)

One row per experiment: its pass condition, its verdict, the command and record that show it, and for each FAIL or
INCONCLUSIVE the decision or spec rule it touches. The pass conditions are `plan.md` section 3, approved as written by
R299 (`1ae93cd`), with the readings the rulings added before each run (R308 for E2q, R311 for E8, R314 and R319 for
E5). None changed after its run. Every verdict that involves time or QEMU is **in emulation, under the assumptions in
the experiment's own note** (named in the table). None says anything about a real robot or real hardware. No spec text
is changed here. The lead drafts the amendments from this file (card goal, CONTEXT section 5 step 3).

Every file named below without a folder is under `docs/evidence/S-02/`. The readouts read committed records from
git's blobs or the owner's run folders, and each prints `script_at_rev=same` (or `at_rev=same`): the script that
judged is the blob at its `--rev`. A1's order (ruling, readout commit, run) is checked mechanically in
`a1-close.txt` (section 4).

## 1. The table

| Exp | Pass condition (plan.md section 3, R299) | Verdict | Command | Record | Decision or spec rule it touches |
|---|---|---|---|---|---|
| E1 | With a scratch resource manager deferring each write with its own delay and a `devctl` reply, cases (a)-(g) each give the expected client result and server record (EINTR, kill while pending, the 33rd write EAGAIN, out-of-order replies, the deferred `devctl` under 5 ms, EIO at the end, no reply from a killed client's schedule) | **PASS** (run 2); run 1 INCONCLUSIVE, the red | `python3 -I -B docs/evidence/S-02/scratch/e1_readout.py --rev 88fa041 --run ~/s02-scratch/runs/e1-20261129T171737Z` (run 2) | `e1/run2/readout.txt`, `e1/run2/e1-run2.md`; run 1: `e1/readout.txt`, `e1/e1.md` | D6.2, D9.5 hold as tested (none touched); what E1 did not test: section 2 |
| E2 | In every E2 row simd's section is complete, no record after `ticks_total`, the run ends without the hard timeout, EXIT shows the group ended after the last tick, and the records hold the SPAWN tick, first ACCEPT, the hang or kill tick and the lease expiry | **FAIL** (E2.h FAIL; E2.q PASS) | `python3 -I -B docs/evidence/S-02/scratch/e2h_rows.py --rev d2e41d9`; `python3 -I -B docs/evidence/S-02/scratch/e2q_readout.py --rev 33cc52d --run ...` (`e2/e2q.md`) | `e2/e2h.txt`; `e2/readout-q.txt`, `e2/e2q.md` | D2.10, D7.6, D2.6, D6.9 through the committed mutation runs only (R300); the amendment names `mutant=none` |
| E3 | After the controller is killed, HAM restarts it; simd records the new pid's CLIENT line with the same uid, gid and type, its granted WRITER open and a first accepted command | **INCONCLUSIVE "HAM not installed"** | `python3 -I -B docs/evidence/S-02/e3/e3_ham_close.py` (F2's command, re-run, no QEMU) | `e3/ham-close.txt` | D2.8 (a), D10.1 (a); D10.2 applies (R256) |
| E4 | For each K5/K6 statement, a listing of every committed lab and matrix run shows the record in exactly the runs the statement names, with its fields; the 48/35/16 counts recount; no REJECT line | **FAIL** | `python3 -I -B docs/evidence/S-02/scratch/e4_records.py --rev d2e41d9` | `e4/records.txt`, `stop-h.md` section 2 | D3 and D5.1's wording (F-H1); the amendment names `mutant=none` (R300) |
| E5 | D4.9 (a) with R255: (c1) every hog-above row with a late cycle withheld, at least one per run; (c2) no hog-between row withheld; (c3) two-CPU normal, tracing off: at most 1 row in 30 withheld; and E5.d43 (D4.3, added by R319) | **FAIL** (c3 FAIL; c1 PASS, c2 FAIL, d43 PASS) | `e5_gate.py --rev 0c8112a`; `e5b_gate.py --rev 66ade0a`; `e5c_gate.py --rev dfc5464` (data only); full lines in each note | `e5/readout-a.txt`, `e5/e5a.md`; `e5b/readout.txt`, `e5b/e5b.md`; `e5c/readout.txt`, `e5c/e5c.md` | D4.9 (a) (c3 and c2); D4.3 holds as tested (d43) |
| E6 | A scratch parser of the spec's grammar reads a hunt-style and a minimize-style file within D7.4's limits, refuses each negative case the spec states, and ddmin's first two steps over C7's 8 log writes fit the limits | **INCONCLUSIVE** (every case PASS; five open rules OR1-OR5) | `python3 -I -B docs/evidence/S-02/scratch/e6_readout.py --rev d2e41d9`; red/green `e6_redgreen.py --rev d2e41d9` | `e6/readout.txt`, `e6/redgreen.txt` | D7.4 and its parse rules: OR1 (`spec-v1.md:1662`), OR2 (D6.2 (a), `:1337`), OR3 (D6.3 (a), `:1364`), OR4 (`:1660`), OR5 (`:1661`) |
| E7 | For the first LOG line of T-04d's C7 row at or after tick 300, the decoded trace holds the send and the reply, each in the cycle simd's record names, their distance the recorded delay | **PASS** | the owner's `make ktrace-decode RUN_DIR=docs/evidence/T-04d/runs/lab-20261119T173829Z`, then `python3 -I -B docs/evidence/S-02/scratch/e7_join.py --rev d2e41d9` | `e7/join.txt` | D8.4 holds as tested (none touched) |
| E8 | In run E8a (C9 traced, the monitor beside tracelogger) every DENIED line of C9 has a matching secpolev CUSTOM_PERM event (pid, type, permission), and no event is dropped (no ERROR, END reached, equal DENIED counts over the run); E8b beside it decides nothing alone | **FAIL** (E8a FAIL; E8b FAIL beside it) | `python3 -I -B docs/evidence/S-02/scratch/e8q5_readout.py --rev 50d0713 --run-a ~/s02-scratch/q5b/runs/e8a-20261201T163625Z --run-b ~/s02-scratch/q5b/runs/e8b-20261201T164044Z` | `e8q5/readout.txt`, `e8q5/e8q5b.md`; the first record (INCONCLUSIVE): `e8/readout.txt`, `e8/e8.md` | D12.1 (b) |

## 2. Each experiment: what the verdict rests on, and what it touches
### E1 Deferred replies (PASS; R311)
- **Run 1, the red** (`c8fda98`, `e1/e1.md`): INCONCLUSIVE. `e1_srv` never attached `/dev/e1` (`resmgr_attach ...
  Invalid argument`), so no case ran. The cause read from the QNX 8.0 docs, `dispatch_context_alloc()` called before
  `resmgr_attach()` with a larger message size, was UNVERIFIED until run 2 (R308).
- **Run 2, the green** (`d497dfc`, `e1/run2/e1-run2.md`): the fix moved only that call after `resmgr_attach()`
  (R309). The serial log shows `e1_srv: attached /dev/e1`. Cases (a)-(g) all PASS.
- **Not tested (R311):** `EBADF`. Case (e)'s 4.618627 ms is one sample. D9.5's "just under 5 ms" was read as 4 ms
  (R301 Q-Q1-1).

### E2 Evidence completeness (FAIL; R300, R309)
- **E2.h = FAIL** (`e2/e2h.txt`), counted over every committed lab and matrix runner row, mutation runs included, as
  the approved wording says (R300 Q-H1).
  - As information, not a second verdict (R300): in runs with `mutant=none`, PASS 297, FAIL 0, INCONCLUSIVE 2 (F-H3's
    unreadable sections). In mutation runs, PASS 153, FAIL 17, INCONCLUSIVE 11.
  - Every FAIL comes from the 16 mutation runs (F-H2).
- **E2.q = PASS** (`e2/readout-q.txt`): 10 of 10 rows (e2-hang and e2-crash, M1-M5) PASS by the A, D and B readings
  R308 accepted. No row was INCONCLUSIVE by the D readings.
- **Touches:** D2.10, D7.6, D2.6 and D6.9 as the pass condition quotes them, only through rows of mutation runs.
  R300: the amendment names, where a statement means the lab's own records, that it speaks of runs with
  `mutant=none`.
- **UNVERIFIED (R309):** that e2-hang blocked in `pause()`, and that SIGTERM was ignored. The pass condition does not
  depend on either.
- **Data:** F-H5, the plan's F5 was wrong about logblock: no logblock C7 or M5 row ends with a write waiting.
  D6.9's "controller left REPLY-blocked" is shown in committed rows only by the 32 L2 rows and one M5 row of
  `T-04b/matrix-ai-patch-2-20261117T225154Z`. F-H6, the latest first ACCEPT tick plus `lease_ticks` per run, is data
  for T-12, not `a_max` (`stop-h.md` section 4).

### E3 HAM restart (INCONCLUSIVE "HAM not installed"; R256)
- `e3/ham-close.txt`: F2's two commands, re-run at the close with no QEMU. `find ~/qnx800/target -maxdepth 6 -iname
  '*ham*'` lists only `pycore_hamt.h` and the help plugin `com.qnx.doc.ham`. `ls` of `x86_64/usr/sbin/ham` and
  `x86_64/usr/lib/libham*` prints "No such file or directory" for both. Last line: `e3_ham=NOT_INSTALLED`. Its
  FOUND branch was tried once on a planted folder under `build/` (`e3/ham-try.txt`, a try, not a record).
- The owner's Requirement 10.A step has not installed HAM, so E3's design never came as a stop.
- **Missing evidence:** a HAM restart of a controller. **Touches:** D2.8 (a) and D10.1 (a); D10.2 applies (R256).

### E4 What K5/K6 records exist (FAIL; R300)
- **E4 = FAIL** (`e4/records.txt`):
  - client FAIL: one mismatch, in a run with `mutant=none` (F-H1);
  - fault FAIL (4 mismatches) and log FAIL (131461), all in mutation runs;
  - denied, witness, trace and i1 INCONCLUSIVE: unreadable sections (F-H3), no mismatch;
  - spawn, exit, manifest, reject and counts PASS. The recount gives 48, 35 and 16 as `spec-v1.md:1140-1141` says,
    and no REJECT line is in the 132 committed serial logs.
- **As information (R300):** with `mutant=none` only, E4 is FAIL from F-H1 alone, with the items F-H3 makes
  INCONCLUSIVE.
- **F-H1 touches D3 and D5.1's wording:** `T-03c/lab-20261116T212748Z` `simd.I1` holds `CLIENT 4 device=log
  access=? ...`, the stat connect R131 #1 names; the documented values are `r|w|rw|none`.
- **F-H3** (the two T-03b runs' unreadable sections) is recorded as it is (R300).

### E5 Timing-gate calibration (FAIL; R319, R320, R321)
- **E5.c3 = FAIL, so E5 = FAIL** (`e5/readout-a.txt`, `e5/e5a.md`, R319). In two-CPU normal mode with tracing off, 3
  of 30 rows were withheld where D4.9 (a) allows 1: M2 cycle 13 (27.402 ms), M1 cycle 156 (32.232 ms), M5 cycle 424
  (6.102 ms), one late cycle each, the first two beside simd's own STALL lines.
  - Traced runs (data): 5 rows withheld, four of them M3 at cycle 3 or 4. Why only in traced runs is UNVERIFIED.
  - Tracing overhead p99: +0.104 ms (data).
- **E5.c1 = PASS** (`e5b/readout.txt`, R320): 20 of 20 hog-above rows had a cycle over 5 ms and were withheld.
- **E5.c2 = FAIL** by its fixed reading (R319 Q-Q4b-3, R320): 1 of 20 hog-between rows was withheld, M3 of the third
  run, one 12.191 ms cycle, not under a burst, right after the controller's first motor open.
  - **R319 Q-Q4b-3's base rate**, set beside it: E5 (a) withheld 3 of 30 rows with no hog at all. So this row is not
    attributed to the hog (CLAUDE.md, T-02 S5: in emulation one late tick can exceed a limit). The verdict is not
    weakened.
- **E5.d43 = PASS** (`e5b/readout.txt`): in the "after" run K1 and K2 stay FAIL with M5's late cycle after both
  breaking ticks; in the "before" run the gate withholds K2.
- **The one-CPU against two-CPU timing data** (`e5c/readout.txt`, `e5c/e5c.md`, R321, data with no verdict):

  | Configuration | Largest lateness | p99 | Rows over 5 ms | STALL lines |
  |---|---|---|---|---|
  | one CPU, normal (e5o) | 1.665 ms | 1.193 ms | 0 | 0 |
  | one CPU, shift-2 recording (e5r) | 2.586 ms | 1.070 ms | 0 | 0 |
  | E5 (a)'s two CPUs, tracing off (e5u) | 32.232 ms | 1.516 ms | 3 of 30 | 2 |

  On this host the two-CPU TCG runs stalled where the one-CPU runs did not. The cause is UNVERIFIED.
- **Touches:** D4.9 (a): its third condition (c3) fails, and its second (c2) fails by the fixed reading with the base
  rate beside it. D4.3 holds as tested (d43). D4.9's amendment is drafted with Q4b's and Q4c's data beside E5 (a)'s
  result (R319).

### E6 Scenario expressiveness (INCONCLUSIVE; R300)
- Every case PASS (`e6/readout.txt`): the hunt and minimize files, the five refusals, and ddmin at granularity 2 and
  4 over C7's 8 accepted log writes. Red first: `e6/redgreen.txt` (`E6-redgreen=PASS`).
- **INCONCLUSIVE by the pass condition's own clause** (R300 Q-H2): the two files need five parse rules the spec
  leaves open, OR1-OR5 (`stop-h.md` F-H4):
  - OR1: F2/F3 have no scenario key, and the row's campaign file has no grammar (`spec-v1.md:1662`);
  - OR2: how F5 is declared in a v5 file, and how `log_latency_ticks` combines with the `log_delay` keys (D6.2 (a),
    `:1337`);
  - OR3: `lidar_latency_ticks` beside D6.3's per-tick ages (D6.3 (a), `:1364`);
  - OR4: no ranges for the F6 keys (`:1660`);
  - OR5: none for the F7 keys (`:1661`).
- **Touches:** all five go to the amendment the lead drafts, to be closed before T-11 (the contract-v5 card). The
  ddmin note goes with them as data for D7.4: a per-tick `lidar_age` ddmin over C7's 701 ticks needs up to 526
  override lines, over D7.4's 256 per kind.

### E7 One trace-to-cycle join (PASS; R300, R301)
- `e7/join.txt`: the committed `e7_join.py` at `d2e41d9`, run on the owner's decode of 2026-11-27 (C7's text
  `b28c0a89...1c37`, the same as T-04d's). The send is in cycle 312 and the reply in cycle 320, as `LOG 312 34
  replied 320` records.
- `e7/precommit-run.txt`, a run before the script's commit on T-04d's stale decode, is NOT A RECORD (R300 Q-H3; the
  report names it under mistakes).

### E8 libsecpolev beside tracelogger (FAIL; R311, R314, R321, R322)
- **The first record** (`4c3ca27`, `e8/e8.md`, R314): INCONCLUSIVE by R311's added rule. `secpolev_init()` failed
  with errno 13 (EACCES) in both runs, with `failed to attach to /dev/name/local/_tracelog: Permission denied`: the
  monitor's own permission, not a clash.
- **The policy-generation pass** (R314 Q-Q4a-6, R321, R322): block A learned part A
  (`allow e8mon_t self:ability { prot_exec trace map_fixed channel_connect:devb_t };`); part B was empty.
  - **The copy's changes against the lab policy** (R321 Q-Q5-2, R322), in `q5/e8mon-type.txt` and
    `q5/e8mon-learned.txt`: the type `e8mon_t`; part A, learned; and `allow_attach e8mon_t
    /dev/name/local/_tracelog;`, from the docs (secpolgen_t's documented minimum set, renamed), not learned. The lab's
    own policy file is unchanged (`e8q5/readcheck-q5b.txt`, `lab_policy_unchanged`).
- **Block B** (`e8q5/e8q5b.md`): **E8 = FAIL**, E8a's verdict (R299 Q6). `init`, `end` and `dropped` PASS in both
  runs; `match` and `counts` FAIL in both.
  - **E8a:** with C9 traced (`state=ok`), the monitor reported no event of C9's processes at all. None of C9's 32
    DENIED lines has a matching event; its drop count stayed 0 (F-Q5b-2).
  - **E8b, beside it:** 33 denied events, one per simd DENIED line by pid and count, but each carries the other
    device's permission name. Every granted check in both runs shows the same exchange, while block A's open-mode run
    named all 56 checks as simd's (F-Q5b-1). The cause is UNVERIFIED.
  - **The attach from the docs (R322):** with the copy, `secpolev_init()` returned 0 in both runs, and no
    `failed to attach` line appears. The records do not separate the attach from part A, because no run had one
    without the other.
- **Touches:** D12.1 (b). Its pass condition fails in E8a. Data for the amendment:
  - F-Q5b-1 and F-Q5b-2;
  - the first record's EACCES;
  - the copy's rules;
  - the finding that `pidin -f a_n` prints a process's type (R322 Q-Q5r-3).

## 3. Stated limits and UNVERIFIED items named in the rulings R299-R322
Each is as the ruling states it. "Limit" means accepted as a stated limit. "UNVERIFIED" means not run or not shown.
- **R299 Q1, the lock:** S-02 took no lock; `locks/card` stayed `T-04f`. A3 is recorded with the card id `S-02` (and
  with `T-04f` if that is refused): `a3-close.txt`.
- **R299 Q6:** E8b decides nothing alone. The owner's choice it names is for "E8a FAILs and E8b PASSes" (Q-E8-1,
  section 5).
- **R300, mutation runs:** E4's and E2.h's verdicts count the 16 mutation runs; the `mutant=none` split is
  information (sections 2, E2 and E4). F-H3's two unreadable `mutant=none` runs (`T-03b/lab-20261115T170509Z`,
  `T-03b/lab-20261116T021919Z`) and F-H5 are recorded as they are.
- **R301 Q-Q1-1:** D9.5's "just under 5 ms" read as 4 ms.
- **R302, R303, R304:** the owner's first two E1 builds (`~/s02-scratch-try1`, `~/s02-scratch-try2`) were not used.
  The image digest check was not run (`digest_check=not_run`: `dumpifs -V` needs the SDP's qcrypto library, not set
  up on this host). `proc/boot/build.date` and the `Image SHA512=` and `Image cksum=` lines are left out of the
  trials under guards, each value written into the records as data.
- **R307 Q-Q1c-1, the prefix exclusion, a limit:** every build script's trial leaves out any listing line that starts
  `Checksums:`, in any form (`nock`), not only the exact form R303 named. Before each readout, the read checks showed
  that every raw listing the build read holds 0 such lines (`grep -c '^Checksums:'`): E1's two runs, E8's first
  record, E5 (a), (b) and (c), and both Q5 blocks. E2q's build made no trial and no listing (its images are the lab's
  own `make image` output, `q2/build-q2.sh` lines 28-29), so it has none to check. Any build script carried past S-02
  leaves lines out only by their exact form, never by a prefix.
- **R305, R306, the machine:** four once-only faults on 2026-11-28 (a corrupt pack read in a clone, a python3 general
  protection fault, a test that gave a different answer once, a fresh clone's file not equal to its blob). A memory
  bit flip is a likely reading, UNVERIFIED. EXPO was set to Auto (4800 MT/s; the owner found no Off option).
  Re-checks 1, 2 and 4 PASS (`recheck/recheck.txt`), and the owner's re-check 3 (the baseline gate) PASS.
- **R308:** E1 run 1's cause was UNVERIFIED until run 2 showed it (R311).
- **R309:** that e2-hang blocked in `pause()` and that SIGTERM was ignored: UNVERIFIED (E2).
- **R311:**
  - E1 did not test `EBADF`; case (e)'s 4.6 ms is one sample.
  - F-Q3-1 (lab_test could not trace C9: `row_c9` had no `kt_begin`) and F-Q3-2 (the plan's F7 was wrong: the
    header declares `secpolev_get_dropped_count()`) are the planner's faults in `plan.md`, found before any code.
  - **The scratch lab_test copy** (`scratch/e8_lab_test.c`, a limit): both E8 images carry a copy of lab_test with C9
    traced as `row_plain` traces its rows (`q3/e8_lab_test.diff`). `target/tests/lab_test.c` and every lab verdict
    are unchanged, and the copy is never built for the lab.
  - F-Q3-4's clash (both libraries attach `_tracelog`) was never shown either way.
  - Q-Q3-6 (the owner's decode of one committed traced row for `PERM_TEST` events, if E8a fails) is now due:
    section 5, Q-E8-2.
- **R312, R313:** `./shadow`'s fields 2 and 3 are left out of the trials under guards, and no field 2 is written
  anywhere (each record's `nofield2` checks). Why `ctl_user`'s line repeats between builds is UNVERIFIED (F-Q3b-1).
- **R314:**
  - `tools/loop/run-block.sh`'s comment at lines 15-16 no longer matches its code. It waits for a tools/loop card.
  - `build-q4a.sh` compares the image's `local/` folder byte for byte, and that folder holds shadow and key files.
- **R315 (with T-01g):** the calibration build had been refused since T-01d's duplicate-name check. T-01g fixed it
  (R318).
- **R318 (T-01g's close), R319:** a row gate or a full a6 run on a calibration run folder stays UNVERIFIED. E5's
  readouts give "checker-v7 rules, run gate not run" by design (R212). From R318 on, nothing else loaded the machine
  during E5's timing blocks.
- **R319:**
  - E5 (a)'s traced withheld rows (5; why only traced is UNVERIFIED).
  - **The base rate** (3 of 30 rows withheld with no hog) beside c2's count.
  - The `sde`/`sdg` I/O-error lines (other virtual disks, not the repository's `sdd`) are not a fault R305 lists. They
    came after E5 (a)'s block, by the stop's estimate from the kernel's uptime (`stop-q4b.md` Q-Q4b-6). The read
    checks of the later blocks found none in their windows (`e5b/readcheck.txt`, `e5c/readcheck.txt`,
    `e8q5/readcheck.txt`, `e8q5/readcheck-q5b.txt`).
- **R320:**
  - **Q-Q4c-4, the `local/` gap, a limit:** with one image there is no second image to compare `local/` against
    after mkqnximage. `build-q4c.sh` compares `local/` with the clone's before mkqnximage, the trial shows an
    unchanged copy gives the same files, and the readout ties every booted file to the record.
  - That the `sde`/`sdg` lines came from the `docker-desktop` distribution starting and stopping: UNVERIFIED.
  - Q4c's `replay.bin` stays in `~/s02-scratch/q4c`, its hash in `run.txt`, never committed.
- **R321:**
  - **The one-CPU against two-CPU data** (section 2, E5); the cause of the two-CPU stalls is UNVERIFIED.
  - Q-Q5-6, a limit: the monitor's own type is taken from `on -T e8mon_t` having started it.
  - Stop Q5's clash prediction (the monitor's start failing beside secpolgenerate) was wrong in its outcome (R322).
- **R322:**
  - That libsecpolev was served through secpolgenerate in the open-mode run: UNVERIFIED.
  - The copy's changes are named in section 2 (E8).
  - Q-Q5r-3: no pidin line in block B (the limit above stays). The finding that `pidin -f a_n` prints a process's type
    goes to D12.1's amendment.
  - `stop-q5r.md` section 4 calls the candidate diff "whole" but leaves out its two file-name header lines; the full
    output is `e8q5/candidate-copy.txt` (noted, no change).
- **This close (data, NEXT 57):**
  - Block B's two runs: F-Q5b-1's cause, F-Q5b-2's cause, and whether the attach alone was the missing rule are
    UNVERIFIED (`e8q5/e8q5b.md` section 5).
  - NEXT 57 does not say whether Docker Desktop was quit before block B.
  - The host's wall clock moved several times after the WSL boot before block B; whether it moved during the block
    is UNVERIFIED (`e8q5/readcheck-q5b.txt`, `e8q5/boots-q5b.txt`, `e8q5/e8q5b.md` section 2).

## 4. A1, mechanically
`python3 -I -B docs/evidence/S-02/a1_close.py > docs/evidence/S-02/a1-close.txt` (exit 0) checks, for each of 12
records (E4, E6, E2.h, E7, E1 runs 1 and 2, E2.q, E8's two records, E5 (a), (b) and (c)), that:
- the record names its readout's commit and says the readout was that commit's blob;
- R299's `1ae93cd` is an ancestor of the readout's commit;
- the first run the record judges started after the readout's commit and after every ruling that approved its
  condition or readings.

It ends `a1_close=PASS (36 checks, 12 rows)`. Its seed tries (`a1-seed.txt`) make each of its three checks fail
alone. E7's earlier run on the stale decode is not a record (section 2) and is not among the 12.

## 5. Questions for the lead
- **Q-E8-1 (R299 Q6):** R299 Q6 names the owner's choice for "E8a FAILs and E8b PASSes". By its fixed readings E8b
  FAILs, so the choice is not reached. Its FAIL comes from the exchanged names (F-Q5b-1): its 33 denied events agree
  with simd's 33 DENIED lines in pid and number. Is E8b's record data for D12.1's amendment (the auditor in rows
  without kernel tracing), or does the amendment wait for the cause of F-Q5b-1? No reading is changed here.
- **Q-E8-2 (R311 Q-Q3-6):** E8a failed, so R311's owner step is now due: the owner's decode of one committed traced
  row (T-04d's C6 or C7), looking for `PERM_TEST` events, as data for D12.1's amendment (whether an auditor could
  read the policy's checks from the row's own trace). It is not done at this close. Is it wanted before the lead
  drafts the amendment?
