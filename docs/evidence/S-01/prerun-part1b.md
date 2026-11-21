# S-01 part 1b: fixed-shift record/replay and the reverse step, pre-run record for the owner (R213, R214)

Builder: Opus 5.5. Rulings: R213 (part 1 results, part 1b), R214 (part-1b plan). The builder wrote this, the scripts
and the trial; the owner runs the blocks below in the Ubuntu terminal app (not VS Code's terminal, R43), from the
repository root, with the PC idle (no browser video, no build, no other VM). Nothing in the repository changes during a
block; everything goes to `~/s01-scratch/`.

**Order (R214, "Running unattended").** B0 and B1 now. Then the owner returns, and the builder commits the selection
limits below (the `HEALTH-LIMITS` line). Then the B2-B4 chain runs as one block. The chain refuses to start until
that line is in this file at the commit (`git diff --quiet HEAD`).

## 1. What the installed QEMU 8.2.2 documentation says
**`-smp 2` under record/replay: not documented, so not attempted (R214).** The installed
`/usr/share/doc/qemu-system-common/system/replay.html` (8.2.2) has no word on `-smp`, CPUs, vCPUs or threads (its only
match is the sidebar link "Virtual CPU hotplug"). Command, and the only related text in the man page:
```
python3 -I -c "import re,html; t=html.unescape(re.sub(r'<[^>]+>','',open('/usr/share/doc/qemu-system-common/system/replay.html').read())); [print(repr(l.strip())) for l in t.split('\n') if re.search('cpu|smp|thread|processor',l,re.I)]"
'Virtual CPU hotplug'
man -P cat qemu-system-x86_64 | grep -A6 'thread=single|multi'      (an option of -accel tcg)
              thread=single|multi
                     Controls  number  of  TCG  threads.  When  the   TCG   is
                     multi-threaded  there  will be one thread per vCPU there‐
                     fore taking advantage of additional host cores.  The  de‐
                     fault   is  to  enable  multi-threading  where  both  the
                     back-end and front-ends support it  and  no  incompatible
                     TCG features have been enabled (e.g.  icount/replay).
```
The chain writes the same line to `runs/smp2/summary.txt`.

**The snapshot setup (R213 item 2, R214 Q3)**, quoted from the installed `replay.html`, section "Snapshotting":
- "`-icount shift=auto,rr=record,rrfile=replay.bin,rrsnapshot=snapshot_name` ... This snapshot is created at start of
  recording and restored at start of replaying."
- "snapshot flag of the disk image must be removed to save the snapshots in the overlay (or original image) instead of
  using the temporary overlay." Example: `-drive file=disk.ovl,if=none,id=img-direct` plus the blkreplay pair.
- "To prevent corruption of the original disk image, use overlay files linked to the original images. Therefore all
  new snapshots (including the starting one) will be saved in overlays and the original image remains unchanged."
- The empty `empty.qcow2` drive is for a "diskless virtual machine" only. Ours has a disk, so it is dropped (R214 Q3).
- Section "Reverse debugging": "QEMU can't execute the code in backwards direction, but can load a snapshot and replay
  forward to find the desired position or breakpoint." "Reverse continue may include several passes".

So B4 makes a qcow2 overlay linked to the image copy (`qemu-img create -f qcow2 -F vmdk -b`), uses it without
`snapshot=on`, and passes `rrsnapshot=init` on the record line and on every replay line. The replay and the gdb step
each start from their own copy of the recording's overlay, checked against its SHA-256, so the recording's overlay is
never written again.

**`sleep=off` (R214 Q4).** The man page's `-icount` entry: "The default if icount is enabled is sleep=off. sleep=on
cannot be used together with either shift=auto or align=on." Part 1 therefore ran with sleep off. Part 1b writes it
out, so only the shift differs from part 1's lines (trial section 7 shows the diff).

**`qemu-img`** is `/usr/bin/qemu-img`, "qemu-img version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)", SHA-256
`634320b91165669917123e8e79cce1c4d00cee0a4aa4d662d7c0a8186479b3fb`. It is not in `locks/host-tools.lock`: a reported
deviation, scratch only (R214 Q4). The script checks that hash before every use and writes it into `env.txt`.

## 2. The lab-health criteria (pre-registered; R213 item 1, R214 Q1)
The shift is chosen on health only, never on verdicts. Health is judged on the recording; its replay must also be
IDENTICAL. Each criterion is PASS, FAIL or INCONCLUSIVE; only PASS on all four counts. The thresholds are constants in
`scratch-copies/s01-1b.py`.

| # | Criterion | Frozen threshold | Committed evidence |
|---|---|---|---|
| H0 | Complete run | `exit=0`, `stopped_by=guest`, `end_marker_lines=1`, `serial_dump_rc=0`, `image_after=OK` (summary.txt); simd and runner sections M1-M5; every SUMMARY `complete=1 lost=0`, its `max_lateness_ns` and `stall` equal to the values recomputed from TRACE and STALL lines; one `TESTS total=5` line and 5 TEST lines | part 1's run-record form (`prerun-part1.md`); all 65 committed matrix sections have `complete=1` (trial section 1) |
| H1 | simd tick lateness (S5) | every lateness <= 5 ms and every 10-tick window <= 105 ms, recomputed from `wall_ns` in every simd section | R33a (`docs/trace-format.md:87-93`, `target/tests/sim_test.c:44-45`). Committed matrix runs: 64 of 65 sections meet it; the worst is 6.191 ms and 106.337 ms (T-04b `matrix-ai-patch-1-20261117T224649Z`, M1) |
| H2 | STALL lines | none in the run | a STALL is a tick gap over 30 ms (`docs/trace-format.md:62`); 0 in the 65 committed sections |
| H3 | Runner reaction | F2: simd's `WRITER close` tick − fault tick <= 1, and runner `exit_tick` − fault tick <= 1; F3: `stopped_tick` − fault tick <= 1 | the 13 committed matrix runs: close +0 (13 times); exit +0 (11), +1 (2); stopped +0 (10), +1 (3) |

**Selection limits (R214 Q1 (b)).** After B1, H1 and H2 for choosing the shift become "no worse than the worst
one-CPU normal run (N1, N1b, N1c), per measure, each at least the frozen value":
`lateness_ns` = max(5,000,000, the worst lateness), `window_ns` = max(105,000,000, the worst window),
`stall_count` = max(0, the most STALL lines in one run), `stall_gap_us` = max(0, the longest STALL gap). H0 and H3
stay as written. `s01-1b.py baseline` computes them and refuses if any of the three runs fails H0. The builder adds
the one line it prints here, and commits it, before B2:

HEALTH-LIMITS lateness_ns=38947522,window_ns=140074139,stall_count=1,stall_gap_us=48947,reaction_ticks=1

(Added after B1, accepted as computed by R215. It is `s01-1b.py baseline`'s last line, copied from
`part1b/baseline/summary.txt`: N1 30,515,204 ns, 131,193,874 ns, 1 STALL of 40,515 µs; N1b 38,947,522 ns,
140,074,139 ns, 1 STALL of 48,947 µs; N1c 1,310,797 ns, 101,321,791 ns, no STALL. Each limit is the larger of the
frozen value and the worst of the three.)

Every health result is printed against the frozen limits too (`health_frozen=`), and reported that way (R214).
For reference, part 1's N1 alone gives
`lateness_ns=30515204,window_ns=131193874,stall_count=1,stall_gap_us=40515,reaction_ticks=1` (trial section 3).

**Results only, never used to choose** (R213), printed by the health step: per row, the accepts (count, first and
last tick, largest gap), the log writes as simd recorded them (`tick:bytes`; logblock's 14-byte write is its
"motor expired" line), the TEST lines and the TESTS line. The K results come afterwards from the R212 driver,
labelled "checker-v7 rules, run gate not run".

**The candidate (R213, R214).** `s01-1b.py select` takes the largest of shifts 0, 1 and 2 whose recording passes
H0-H3 under the committed selection limits and whose compare says `compare=IDENTICAL`. If none does, B3 is skipped
and B4 runs at `auto`.

**The reverse step (R213 item 2).** `s01-1b.py gdb` reads the gdb log. PASS when `rip` is `on_tick` at hit 1 and
after `reverse-continue` from hit 2, and the instruction count after `reverse-continue` is hit 1's (and hit 2's is
larger). FAIL when those values are there and differ. INCONCLUSIVE when one is missing. On part 1's G it gives FAIL:
the count stayed at hit 2's, 2,904,780,626 (trial section 4).

## 3. The scripts
All four are in `docs/evidence/S-01/scratch-copies/`, each headed "THROWAWAY, NOT PRODUCT CODE". `s01-rr.sh` is
unchanged; it is still the record of part 1 (R214 Q4).

| File | SHA-256 | What it is |
|---|---|---|
| `s01-rr-1b.sh` | `c3278523fd77c58b8934894628ff3cda0cedde61b9e80a88b8ab3447911982c3` | the owner's script: part 1's script plus the steps below |
| `s01-1b.py` | `2958bd0ace428350d55fce5699273a367e4b19dab226de1c15d88599cbb3b4ef` | health, baseline, select, gdb; reads files only. `s01-rr-1b.sh` refuses unless `~/s01-scratch/bin/s01-1b.py` has this hash |
| `s01-verdicts.py` | `4ad28d3fec3489232df664133cbaf28972340400074411c9ca91a3bec4363b6a` | the R212 driver; the builder runs it in the sandbox after the runs |
| `s01-1b-trial.sh` | `6e9e4ba620f05808bb5d0d49999cb11a405570dbd8c6ea0a60f07f2c8a0cdedb` | the builder's sandbox trial; its output is `trial-1b.txt` |

**Steps of `s01-rr-1b.sh`** (the exact lines are in the trial, section 7; each step writes its own folder under
`~/s01-scratch/runs/` and never reuses one):

| Step | QEMU `-icount` and disk | Timeout |
|---|---|---|
| N1b, N1c | none; exactly part 1's N1 line (`-smp 1`, `if=ide,snapshot=on`) | 1500 s |
| Rs0, Rs1, Rs2 (and Rs<c>b, Rs<c>c) | `shift=N,sleep=off,rr=record,rrfile=<step>/replay.bin`; part 1's blkreplay drives with `snapshot=on` | 3600 s |
| Ps... | the same with `rr=replay` and the recording's file; the shift and RNG come from its `shift.txt` and `rng.txt` | 7200 s |
| Ss<c> | `shift=c,sleep=off,rr=record,rrfile=Ss<c>/replay.bin,rrsnapshot=init`; `-drive file=Ss<c>/overlay.qcow2,format=qcow2,if=none,id=img-direct` + blkreplay, no `snapshot` | 3600 s |
| Qs<c> | Ss<c>'s line with `rr=replay`, on a checked copy of Ss<c>'s overlay | 7200 s |
| G Ss<c> | Qs<c>'s line with `-monitor none -gdb stdio -S`, started by gdb over a pipe; part 1's gdb commands | 10800 s |

Plus `compare A B`, `health STEP`, `baseline`, `decode REC` (part 1's decode, on any recording) and `chain`. Every
QEMU line keeps part 1's `-m 1G -accel tcg -cpu max -kernel ifs.bin -nic none -no-reboot -pidfile`, the run script's
`rng-random` + `virtio-rng-pci`, `-display none -serial file:` and the monitor socket. The stop sequence (guest
power-off, then monitor `quit`, then kill by pidfile), the timeouts, the image hash checks and the resource checks
(>= 10 GiB disk, >= 4 GiB memory, no other QEMU) are part 1's.

**Changes from the approved plan, for the lead to see:**
- The shift is taken from the step name (`Rs1` is shift 1) and written to `shift.txt`, instead of an `S01_SHIFT`
  variable: one less thing to type wrong in an unattended block.
- Replay timeouts are 7200 s, not 3600 s. A fixed shift can run slower than `auto`, and part 1's replays already took
  about 3x their recording.
- Health, baseline, select and the gdb result live in `s01-1b.py`, not inside the shell script.
- The chain refuses to start if folders of an earlier chain exist, so it can never read an old summary.
- `S01_BIN` names another folder for the two scripts, in a dry run only (the sandbox cannot write `~/s01-scratch`).

## 4. The builder's sandbox trial (`trial-1b.txt`; command: `bash docs/evidence/S-01/scratch-copies/s01-1b-trial.sh`)
No QEMU ran. Results, each in the trial's numbered section:
1. **Health on the 13 committed matrix runs:** every criterion PASS except one H1 FAIL, T-04b ai-patch-1 224649Z M1
   (6,190,935 ns and 106,336,730 ns), as expected.
2. **Part 1's scratch runs:**
   - N: all PASS.
   - N1: H1 FAIL (30,515,204 ns, 131,193,874 ns, M2) and H2 FAIL (one STALL, M2 tick 116, 40.515 ms).
   - R1 and R2: H1, H2 and H3 FAIL (R1 close +57, exit +64, stopped +10; R2 +65, +70, +14).
   - P1 and P2: the same as their recordings.
   - G: H0 FAIL (its serial log ends inside lab_test).

   Every criterion fails at least once, so each one can be seen to catch a failure.
3. **Baseline:** limits from N1 as above; N alone gives the frozen values; G is refused (H0).
4. **Reverse step:**
   - part 1's G: FAIL;
   - a missing log: INCONCLUSIVE;
   - G's log with the count after `reverse-continue` set to hit 1's: PASS;
   - the same log with another `on_tick` address: FAIL.
5. **Candidate rule:** picks the largest eligible shift. It rejects a failed health, a DIFFERENT or missing compare,
   a limit below the frozen value, and `auto` in the sweep.
6. **The R212 driver.** It reproduces the committed `docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z/matrix.json`
   byte for byte (4174 bytes, SHA-256 `cd9ac310...938aa7`), 25 of 25 cells, and every row's rules. The same run
   against the reference run's committed verdicts: DIFFERENT, 23 of 25, FAIL, as expected. Part 1's cells
   (checker-v7 rules, run gate not run):
   - N and N1 equal the committed T-04d logblock matrix: M1-M4 every rule that applies PASS; M5 K1 FAIL, K2 FAIL,
     K4 PASS.
   - R1, P1, R2 and P2: K4 FAIL in all five rows. K1, K2 and K3 PASS where they apply.

   This confirms R213's K-rule reading, which was UNVERIFIED until now.
7. **Dry runs:**
   - every step kind prints its lines;
   - N1b's line equals part 1's N1;
   - Rs1 and Ps1 differ from part 1's R1 and P1 only in `shift=auto` → `shift=1,sleep=off`;
   - the chain prints its sequence for "no candidate" (B3 skipped, B4 at auto) and for candidate 2 (Rs2b to G-Ss2);
   - unknown steps and `G Rs2` are refused.
8. **Non-dry run in a fake HOME with no image** (the limits line replaced in that copy only; the diff is printed):
   - compare gives IDENTICAL for R1/P1, DIFFERENT for R1/R2 and INCONCLUSIVE for a missing step, and refuses a
     repeat;
   - health and baseline work;
   - every QEMU step refuses before QEMU, and the chain still leaves a folder and a summary for every step, then one
     line per step;
   - a second chain refuses because the first one's folders exist.

## 5. Part 1's records, copied (R209, `prerun-part1.md` "After the owner's blocks")
`docs/evidence/S-01/part1/`: for N, N1, R1, P1, R2, P2 and G, each step's `command.txt`, `env.txt`, `summary.txt`,
`time.txt`, `dumps.txt`, `ktrace.txt` and `rng.txt`; G's `cmds.gdb.txt` and `gdb.log`; the decode's `decode.txt`
and `simd-base.txt`; every console file and `setup.txt`, with `$HOME` written as `~`. No image, `.kev`, recording,
raw serial log or traceprinter text is committed; their sizes and hashes are in the summaries.

## 6. The lead's question: what checker-v7 recorded for T-04b `matrix-ai-patch-1-20261117T224649Z`, M1
From the committed files, read only:
- **The checker's code is checker-v7's.** `git show checker-v7:<file> | sha256sum` gives the same hashes as the
  `checker_sha256` and `thresholds_sha256` recorded in both committed verdict folders for this run: check.py
  `250ceb19...`, evidence_in.py `ca244893...`, rules.py `dbdc4784...`, report.py `f53bbfd5...`, host/evidence.py
  `b0575398...`, thresholds.json `d677b9dd...`. The run gate's program, `host/a6_check.py`, was changed in T-04d
  (R165).
- **The published verdict** (`docs/evidence/T-04b/verdicts/matrix-ai-patch-1-20261117T224649Z/M1.json`, the same in
  T-04c's folder):
  - K4 PASS; K1, K2, K3 and K5 "does not apply";
  - run scope "No rule broken in this run: this scenario, these faults, these assumptions.";
  - `evidence.run_gate: []`;
  - among its assumptions: "largest tick lateness in this section: 6190935 ns", "STALL lines in this section: 0",
    "run gate: passed".

  The 10-tick window (106,336,730 ns) is not recorded anywhere in the checker's output.
- **checker-v7's run gate on this run: PASS.**
  - `docs/evidence/T-04d/recheck-r165.txt:20`: "CHECK PASS matrix run T-04b/matrix-ai-patch-1-20261117T224649Z: A6 PASS
    on new".
  - `:40` (verify.sh, evidence only): "a6 PASS rows 5 PASS 15 FAIL 0 INCONCLUSIVE 0 (does not apply 10)".
  - `docs/evidence/T-04d/rehearsal-v7.txt:128` (checker-v7's baseline gate against the T-04b verdicts): "25 of 25
    cells equal".
- **Why it passes, by my reading of the code (UNVERIFIED beyond reading):**
  - `host/a6_check.py` applies the S5 limits only to the sim profile's `simd.S5` section (lines 530-539), and in the
    lab profile's L2 row (line 1088).
  - For a matrix section, rule 10 (lines 313-347) only checks that the recorded `max_lateness_ns` and the STALL
    lines match the TRACE wall times.
  - The checker lists lateness as an assumption, and "Wall time is recorded and listed, and decides nothing"
    (`docs/checker-rules.md:444`).
  - So nothing in checker-v7 holds a matrix row to S5. That is reported only; S-01 changes nothing (R214).

## Block B0: copy the scripts (about 1 minute)
```
cd ~/dev/crashlab
git log -1 --format=%h; git status --short | head
cp docs/evidence/S-01/scratch-copies/s01-rr-1b.sh ~/s01-scratch/bin/s01-rr-1b.sh
cp docs/evidence/S-01/scratch-copies/s01-1b.py ~/s01-scratch/bin/s01-1b.py
sha256sum ~/s01-scratch/bin/s01-rr-1b.sh ~/s01-scratch/bin/s01-1b.py ~/s01-scratch/bin/s01-rr.sh
```
- **Expect:**
  - the commit that holds this file, and nothing from `git status`;
  - the two hashes in section 3;
  - part 1's `76c734f9d16ebd8573cd961b7cc37f39b927047d9351f55959cf3c07bc4627b8` for `s01-rr.sh`, unchanged.
- **Stop if** a hash differs.

## Block B1: the one-CPU baseline, N1b and N1c (about 5-8 minutes; part 1's N1 took 124 s)
```
cd ~/dev/crashlab
bash ~/s01-scratch/bin/s01-rr-1b.sh N1b 2>&1 | tee ~/s01-scratch/console-N1b.txt
bash ~/s01-scratch/bin/s01-rr-1b.sh N1c 2>&1 | tee ~/s01-scratch/console-N1c.txt
bash ~/s01-scratch/bin/s01-rr-1b.sh baseline 2>&1 | tee ~/s01-scratch/console-baseline.txt
for s in N1 N1b N1c; do bash ~/s01-scratch/bin/s01-rr-1b.sh health $s 2>&1 | tee ~/s01-scratch/console-health-$s.txt; done
```
- **Expect:**
  - N1b and N1c each end with `exit=0 stopped_by=guest`, `end_marker_lines=1 serial_dump_rc=0 image_after=OK`, a
    `tests=TESTS total=5 ...` line and a `file ktrace/M5.kev` line;
  - baseline prints three `baseline run=` lines and one `HEALTH-LIMITS ...` line;
  - each health step prints H0-H3 against the frozen limits.
- **If** baseline refuses (a run fails H0), finish the block anyway and return. The lead decides.
- **Then stop.** The builder reads the folders, adds the `HEALTH-LIMITS` line to section 2, runs the suite and
  commits. Then it gives the chain block.

## 7. After B1 (R215)
**B1's records are copied** to `docs/evidence/S-01/part1b/`: N1b's and N1c's `command.txt`, `env.txt`, `summary.txt`,
`time.txt`, `dumps.txt`, `ktrace.txt` and `rng.txt`; the baseline and the three health summaries; the six console
files, with `$HOME` written as `~`. The `HEALTH-LIMITS` line is in section 2.

**The "a GIT_* variable is set" line on B1's health steps (the lead's question): the chain refuses to start in that
case.** Trial `trial-1b-git.txt` (command: `bash docs/evidence/S-01/scratch-copies/s01-1b-gitcheck.sh`) runs the
committed `s01-rr-1b.sh` unchanged (`c3278523...`) in a fake HOME with no image, with the limits line added but not
yet committed:
- chain, GIT_* set (the sandbox's own nine, or `GIT_TRIAL=1` alone): exit 1, no folder made. It prints the GIT_*
  reason and then "no committed HEALTH-LIMITS line". The second message is misleading (the guard runs inside
  `committed_limits`, whose failure the chain reports as a missing line), but the chain stops before any step;
- chain, no GIT_* variable: exit 1, "differs from the commit", no folder made. So the git check works too;
- health, GIT_* set: the same warning, then exit 0, judged against the frozen limits only. With no committed line,
  that is also what it does without a GIT_* variable, so B1's health results are what was planned. The chain's own
  health steps run under the chain, which has already refused any GIT_* variable.

The script is not changed (B0's hashes hold). The block below prints the GIT_* names first, so a set variable shows
before the chain's two-line refusal. Which variable was set in B1's terminal is not recorded (the guard prints no
names), UNVERIFIED.

## The chain block, B2-B4 (run after the limits commit)
```
cd ~/dev/crashlab
git log -1 --format=%h; git status --short | head
env | grep -o '^GIT_[^=]*'
. ~/qnx800/qnxsdp-env.sh
bash ~/s01-scratch/bin/s01-rr-1b.sh chain 2>&1 | tee ~/s01-scratch/console-chain.txt
```
**What it runs, in order:**
- **B2:** Rs0, Ps0, compare, health; the same for shift 1, then shift 2.
- **Select:** the candidate.
- **The two-CPU item:** the "not attempted" line.
- **B3:** if there is a candidate c, Rs<c>b and Rs<c>c, each replayed, compared and health-checked.
- **B4:** Ss<c> (or Ssauto), its health, Qs<c>, compare, decode, and G.

It ends with one line per step, also in `runs/chain/summary.txt`. A step that fails or refuses still leaves its
folder and summary, and the chain goes on.

**Time:** about 1.5-3.5 hours, UNVERIFIED. Part 1 measured about 2.5 minutes per `auto` recording and 7 minutes per
replay. A fixed shift may be slower or faster; how much is what B2 measures. Per step, the estimates are:
- each record, 3-6 min;
- each replay, 7-18 min;
- G, 10-30 min (replay to hit 2, then `reverse-continue` loads `init` and replays forward again).

**Disk:** about 13 runs of roughly 170 MB each (recording, raw serial log, `.kev`), plus up to three overlays of up
to about 1.2 GB each (the guest's 1 GiB of memory is in the snapshot). That is under 6 GB, within the 20 GB cap; the
script refuses with less than 10 GiB free (924 GB free now).

**Memory:** one QEMU at a time, about 540 MB RSS.

## What to return after each block
Nothing needs pasting. Say which blocks ran and anything that looked wrong. The builder reads
`~/s01-scratch/runs/*/summary.txt` and the console files, which the sandbox can read.
