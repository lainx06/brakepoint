# S-02 stop Q4b: E5 (a)'s record; E5's hog runs and D4.3's two runs (R299 Q7, Q8): code, the owner's command, the block

Builder: Opus 5.5 / high (R317 item 5). Card `docs/tasks/S-02.md` with R299 (plan), R314 (stop Q4a), R315, R318.
Instruction: NEXT.md number 53 (2026-11-30), verbatim in `e5/next-53.txt`. A fresh session, started from
`~/crashlab-resume.md`, in a shell without the SDP. Compaction: none. Every file of this stop is under
`docs/evidence/S-02/`, and `locks/card` stays `T-04f` (R299 Q1). Nothing at this stop ran qcc, mkqnximage, dumpifs or
QEMU: the build and the boots are the owner's one command (section 6), after the lead's ruling on section 9.
- **This session wrote:** `scratch/e5_hog.c`, `scratch/e5_autorun.sh`, `scratch/e5b_gate.py`, its trials and mutants,
  `q4b/compile-try.sh`, the plan's added D4.3 paragraph and this note.
- **A fork of this session (same model) drafted, outside the repository, from a brief that fixed the interface:**
  `q4b/build-q4b.sh`, `q4b/e5-run-q4b.sh`, `q4b/block-q4b.sh` and `q4b/try-scripts-q4b.sh`.
- **How this session read the fork's files:** `block-q4b.sh` in full. `e5-run-q4b.sh` through its whole diff against
  `q4a/e5-run.sh` (`q4b/e5-run-q4b.diff`). `build-q4b.sh` through its hog, image and check lines, its try record, and
  the part 3 `cmp` that its step 3 is `build-q4a.sh`'s byte for byte. Its whole diff is `q4b/build-q4b.diff` (418
  lines), not read line by line. The four were moved in byte for byte, and their tries were run again from the
  repository's paths.

## 1. E5 (a): FAIL (the record, `7857f7d`)
- Read checks: `e5/readcheck.txt`, `readcheck=PASS (86 checks)`:
  - the owner's build record `e6304fe8...` (`commit=44c3dce`, `trial=SAME`, `build_q4a=OK`);
  - the block's log (`exit=0`, run-time check PASS, 10772 execs, 24 pinned QEMU programs traced);
  - 12 word diffs, prefix only;
  - R307's `Checksums` check;
  - the scripts and the readout are `0c8112a`'s blobs;
  - `trial_shadow=ok`, and no shadow field 2 in any input (R312);
  - R315's first build folder kept and not used.
- The readout at `--rev 0c8112a` (`e5/readout-a.txt`):
  - the driver's reproduction PASS;
  - every run `inputs=PASS` and `complete=PASS`, 60 rows readable;
  - **`E5.c3=FAIL 3 rows withheld (at most 1 in 30)`** (M2 cycle 13, 27.402 ms; M1 cycle 156, 32.232 ms; M5 cycle 424,
    6.102 ms; one late cycle each, the first two with simd's own STALL line), hence **`E5=FAIL`**;
  - traced: 5 rows withheld, four of them M3 at cycle 3 or 4;
  - tracing overhead (data): p99 +0.104 ms over all rows.
- In emulation, under the assumptions of `e5/e5a.md` section 1: QEMU 8.2.2, TCG, 2 virtual CPUs, no `-icount`, WSL2
  host, guest `CLOCK_MONOTONIC`. Records: `e5/records-a/` (dump-free excerpts); data in `e5/late-cycles.txt`.
- R318's item: the readout's row reading of the calibration manifest gives 0 problems. The run gate was not run, so
  the row gate on a calibration run folder stays UNVERIFIED (`e5/e5a.md` section 4; `e5/manifest-read-a.txt`
  `manifest_read=PASS`).
- E5 is FAIL whatever stop Q4b gives (plan.md section 3: one failed condition). The lead drafts D4.9's amendment
  (CONTEXT section 5 step 3). Q-Q4b-1.

## 2. Facts for this stop's design (each with its source; no QEMU)
- **F-Q4b-1 Priorities 33 and 50 need no ability, by default.** "Unprivileged threads can have a priority ranging
  from 1 to 63 (by default); threads with the PROCMGR_AID_PRIORITY ability enabled ... are allowed to set priorities
  above 63. You can change the allowed priority range for unprivileged processes with the procnto -P option" (QNX 8.0
  Programmer's Guide, "Priority range", read locally). Whether the lab image's procnto sets `-P` is UNVERIFIED. The hog
  prints the priority and policy each thread got, and the readout requires the asked ones.
- **F-Q4b-2 The lab policy gives the base type `default` two abilities, `nonroot` and `signal:9`**
  (`target/secpol/lab-policy.txt:98-101`). The autorun and the hog run as root. Whether the enforcing policy refuses a
  root thread's SCHED_FIFO 50 or its runmask is UNVERIFIED: E8's monitor was refused a path attach under this policy
  (R314). A refusal shows as `READY status=fail` or `ready: no`, and the run is then INCONCLUSIVE (Q-Q4b-5).
- **F-Q4b-3 The runner's record of a row is created when the row starts:** lab_test passes
  `out/runner.<label>.trace` to the runner it starts for the row (`target/tests/lab_test.c:356`). So the hog's
  `--after-file /data/crashlab/out/runner.M5.trace` starts its clock at M5's start. How long after the file appears
  simd's tick 0 comes is UNVERIFIED, which is why the delays leave margin (section 3).
- **F-Q4b-4 lab_test opens the programs in bin/ by name only** (`lab_test.c:352-354`, `441`, `1434-1456`; no
  directory listing), so `bin/e5_hog` beside them is not run by lab_test. The autorun's od dump covers it, and the
  readout checks it against the record.
- **F-Q4b-5 T-04d's committed logblock M5** (`docs/evidence/T-04d/verdicts/matrix-logblock-20261119T175705Z/M5.json`):
  K1 FAIL `contact_tick` 595, K2 FAIL `first_break_tick` 511, K4 PASS, `ticks_total` 700.
- **F-Q4b-6 The lab's qcc line holds `-Wall -Wextra -Werror`** (the clone manifest's `qcc_flags`), so any warning in
  `e5_hog.c` stops the owner's build. The host try compiles it clean with those flags (gcc 13.3). qcc's gcc 12.2 is
  UNVERIFIED.
- **F-Q4b-7 E5 (a)'s base rate:** with no hog, 3 of 30 tracing-off rows were withheld, by single late cycles
  (`e5/readout-a.txt`). A hog-between run of 20 rows can therefore be withheld with no help from the hog (Q-Q4b-3).

## 3. The design (plan.md section 3, R299 Q7 and Q8, unchanged; made concrete)
| Image | Controller | `stage/e5-hog` (the hog's arguments) | Runs | Decides |
|---|---|---|---|---|
| `e5ha` | reference | `--threads 2 --prio 50 --burst-ms 30 --period-ms 1000 --pin` | 4 | E5.c1 (hog above simd's 40, one busy thread per virtual CPU, R255) |
| `e5hb` | reference | `--threads 1 --prio 33 --burst-ms 300 --period-ms 2000` | 4 | E5.c2 (hog between the controllers' 30 and simd's 40, below the runner's 35) |
| `e5qb` | logblock | `... --pin --after-file /data/crashlab/out/runner.M5.trace --delay-ms 2500 --count 2` | 1 | E5.d43, "before" (bursts near ticks 250 and 350, before 511) |
| `e5qa` | logblock | `... --pin --after-file /data/crashlab/out/runner.M5.trace --delay-ms 6400 --count 1` | 1 | E5.d43, "after" (a burst near tick 640, after 595) |

- **The images.** Each is the lab's matrix image at HEAD, built in its own clone (`clone-ref`, `clone-lb`), with
  tracing off (`stage/ktrace-rows` = `none`, as E5 (a)'s `e5u`). Changed: `stage/autorun.sh` =
  `scratch/e5_autorun.sh`; `stage/bin/e5_hog` and `stage/e5-hog` added, with their two build-file lines in
  `local/snippets/data_files.custom`. The tree compares show nothing else differs. Each clone's unchanged-image trial
  (`build-q4a.sh`'s step 3 byte for byte) runs once, and one `trial=SAME` needs both.
- **The hog** (`scratch/e5_hog.c`, F7 of the fault table). Every thread sets SCHED_FIFO at P, and with `--pin` thread i
  is pinned to CPU i. Each thread is busy for B ms at the start of every T ms of `CLOCK_MONOTONIC` (the clock simd's
  TRACE `wall_ns` uses, `target/sim/simd.c:115`), all threads at the same times. It prints each thread's policy,
  priority and runmask result, one READY line, and after SIGTERM every burst's start and end in ns.
- **The autorun** (`scratch/e5_autorun.sh`) is the lab's matrix case with the hog around lab_test: started after
  `sshd_disable` (at most 10 s for READY), stopped by SIGTERM after lab_test, and its output printed in an `e5_hog`
  section.
- **The block:** 10 boots, `e5ha e5hb` four times alternating, then `e5qb`, `e5qa`; `# timeout: 4000`. E5 (a)'s
  untraced boots took 65-73 s each. The block's timeout leaves room for two boots cut at the 1200 s QEMU timeout.

## 4. The readings (fixed before any run; `scratch/e5b_gate.py`'s docstring)
- **Unchanged from E5 (a):** the driver (R212, three-folder checker-v7 extract, reproduction of T-04d's logblock
  matrix first), the judged form, measure 2, late (over 5,000,000 ns), the spans with R314's K4 reading, and withheld.
  `e5b_gate.py` imports them from `e5_gate.py`, unchanged, and requires both files to be their blobs at `--rev`. Each
  run is judged with its own clone's manifest.
- **inputs:** as E5 (a), with `build_q4b=OK` last and one `trial=SAME`. The dumps must be exactly the image's five
  staged binaries (lab_test, the controller, runner, simd, e5_hog). The record's `<img>_hog_args` must be the fixed
  line, and `<img>_controller` its controller.
- **complete:** as E5 (a)'s tracing-off runs, plus the hog ran as staged:
  - `ready: yes`;
  - START with the staged arguments;
  - READY `status=ok` with the staged threads, prio, burst, period and pin;
  - one THREAD line per thread with `created=1 ready=1` and the asked prio;
  - GO, and (e5qb, e5qa) TRIGGER;
  - END `status=ok lost=0 signal=15`;
  - at least one BURST per thread (with `--count`, exactly that many);
  - `stopped by: term`.
- **under a burst** (data): a late cycle k whose interval (wall_(k-1), wall_k] overlaps a BURST.
- **E5.c1** (R255's text): FAIL if a readable row of a hog-above run has a cycle over 5 ms and is not withheld, or a
  complete hog-above run has no such row ("the hog did not load simd": "the condition is not met", read as FAIL;
  Q-Q4b-2). Else INCONCLUSIVE unless 4 complete runs; else PASS.
- **E5.c2** (D4.9's text, "no row with a hog between the priorities is withheld for simd lateness alone"): FAIL if any
  readable row of a hog-between run is withheld (the gate withholds only for simd lateness). Else INCONCLUSIVE unless
  4 complete runs; else PASS. Each withheld row also says whether its late cycles were under a burst (data; Q-Q4b-3).
- **E5.d43** (R299 Q8, the plan's added paragraph, for approval: Q-Q4b-4): on M5 of the logblock runs.
  - **After run:** with K1 and K2 FAIL, every late cycle must come after both of this run's ticks (then neither is
    withheld). If K1 or K2 is not FAIL although every late cycle came after the committed ticks, d43 is FAIL.
  - **Before run:** a late cycle at or before K2's tick (this run's, else the committed 511), and K2 withheld.
  - **Otherwise INCONCLUSIVE:** "the hog missed its place", a run missing or incomplete, or M5 unreadable.
- **E5's own line stays FAIL** (c3, section 1). c1, c2 and d43 are data for D4.9's and D4.3's amendments, and the
  readout says so.

## 5. The package
| File | SHA-256 | What it is |
|---|---|---|
| `scratch/e5_hog.c` | `ef3036c08010b4fb...` | the hog (section 3) |
| `scratch/e5_autorun.sh` | `b9988610210b0393...` | the scratch autorun (section 3) |
| `scratch/e5b_gate.py` | `b7a389d87889ec01...` | the readout (section 4) |
| `q4b/build-q4b.sh` | `d3c5faa68912d25343bc50fc70a0646b30896de4eaf661949bed913321694a99` | the owner's build; `q4b/build-q4b.diff` against `q4a/build-q4a.sh` |
| `q4b/e5-run-q4b.sh` | `ed3d090c915f6c8986ef08c2a35cdda8c7c243d1970c4b4835540d0374cb9539` | one boot, the block's `uses` file; `q4b/e5-run-q4b.diff` |
| `q4b/block-q4b.sh` | `5f76103d118494bfe66c1616bbc2c68a6883b521123635315d062bec08a00a91` | the block: 10 boots, `# timeout: 4000`; `q4b/block-q4b.diff` |
| `q4b/try-scripts-q4b.sh`, `try-scripts.txt` | `d3709488...` | fake-tool tries of the build and the boot script |
| `q4b/readout_trials_b.py`, `readout-trials.txt` (+ try1, try2) | `12d949bf...` | 15 cases of the readout |
| `q4b/readout_mutants_b.py`, `readout-mutants.txt` (+ try1) | `356603d6...` | 7 seeded mutants |
| `q4b/compile-try.sh`, `compile-try.txt` | `568f642f...` | the hog on the host, with a stub `sys/neutrino.h` |
| `q4b/blockcheck.txt` | | blockcheck on the block: only the approval refused |
| `plan.md` (section 3, E5) | | the added D4.3 paragraph (R299 Q8) |

Every file's SHA-256: `q4b-files.sha256`.

## 6. The owner's command (R317 item 2: build then block)
In the Ubuntu terminal app (not VS Code's: R43), at the repository root, with a clean tree at HEAD (this stop's commit,
or a later owner commit holding the lead's ruling and listing), after the lead lists the block.
`~/s02-scratch/q4b` must not exist (`ls -d ~/s02-scratch/q4b` should say "No such file or directory"); the other
folders under `~/s02-scratch/` stay as they are.
1. `. ~/qnx800/qnxsdp-env.sh`
2. `unset MAKEFLAGS`
3. `bash docs/evidence/S-02/q4b/build-q4b.sh HEAD && tools/loop/run-block.sh docs/evidence/S-02/q4b/block-q4b.sh`

- **The build** writes only under `~/s02-scratch/q4b/`, in two clones. Each runs the lab's own `make target`,
  `make matrix-ctl CTRL=target/controllers/<reference|logblock>.c NAME=<name>` and `make image PROFILE=matrix`, then
  its unchanged-image trial. Then it compiles the hog with the lab's qcc line and makes the four images (six
  mkqnximage runs in all). Its last line should be
  `build-q4b: done: trial=SAME; record ~/s02-scratch/q4b/records/build-q4b.txt sha256 <hex>`.
  - On `trial=DIFFERS` the block's boots each refuse that record (e5-run-q4b.sh): please send the build's last lines,
    and for a `local/` difference only the file names it prints (R314).
  - On `build-q4b: STOPPED: ...` the `&&` keeps the block from starting: please send its last lines.
  - The logblock clone's trial is the first on that controller; a difference is new data.
- **The block:** about 12-15 minutes by E5 (a)'s untraced boots (an estimate, UNVERIFIED with the hog). It declares
  4000 s, so run-block refuses a start after about 22:32 New York time (or before 06:00). Memory: one QEMU of 1 GiB at
  a time.
  - Disk: about 4.5 GB under `~/s02-scratch/q4b`, an estimate from stop Q4a's folders (`du -sh`, this session).
    `~/s02-scratch/q4a` is 3.7 GB: its clone 875 MB, an image folder 172 MB, an untraced run folder 161 MB. Q4b has
    two clones, six image folders and ten run folders.
  - Per boot, expected: `e5-run-q4b: <img>: qemu_rc=0 stop_how=guest ... done_lines=1`.
  - At the end: `== block-q4b summary: e5-run-q4b 1:e5ha exit=0 ... 10:e5qa exit=0` and `run-block: block exit=0`.
- R318: nothing else should load the machine while the block runs.
- **Then the builder**, in a shell without the SDP (R311):
  1. read checks in `e5/readcheck.py`'s form;
  2. `python3 -I -B docs/evidence/S-02/scratch/e5b_gate.py --rev <this stop's commit> --work build/s02/e5b/<new> --run <each of the 10 run folders>`;
  3. records with dump-free excerpts.

## 7. Tries (in the sandbox; no SDP licence, no QEMU)
- **`q4b/try-scripts.txt`** (`bash --norc docs/evidence/S-02/q4b/try-scripts-q4b.sh`, exit 0; q4a's method: a scratch
  git repository, fake SDP tools, `env -i`).
  - **Part 1, build-q4b.sh, 19 tries:**
    - 7 refusals by message;
    - one fake run to `build_q4b=OK` with `trial_ref=SAME`, `trial_lb=SAME` and one `trial=SAME`, 0 home-folder paths;
      its `record_reading=ok`;
    - the folder-exists refusal;
    - planted faults stop at their checks: profile, logblock source hash, a sixth staged binary, the autorun's or
      ktrace-rows' build-file line missing, a vmdk naming another file, `local/` rewritten;
    - a trial fault in either clone ends `trial=DIFFERS`;
    - a dirty tree is refused.
  - **Part 2, e5-run-q4b.sh:** 19 refusals, every one before any run folder (among them a q4a record, a wrong, missing
    or doubled hog line, the wrong controller, `trial=DIFFERS`).
  - **Part 3:** step 3 is `build-q4a.sh`'s byte for byte.
- **`q4b/readout-trials.txt`** (`python3 -I -B docs/evidence/S-02/q4b/readout_trials_b.py build/s02/q4b/trials-3`),
  `trials=PASS (15 cases)`. The synthetic runs are made from T-04d's committed reference and logblock logs with q4a's
  helpers, plus the hog's sections; a late cycle is planted by moving one TRACE `wall_ns`.
  - B1: all three PASS. B2: a hog-above run with no late row, c1 FAIL ("the hog did not load simd").
  - B3 (direct): a late row not withheld, c1 FAIL. B4: a hog-between row withheld, not under a burst: c2 FAIL.
  - B5: 3 hog-between runs, c2 INCONCLUSIVE. B6: the after run late at 550, between 511 and 595: d43 INCONCLUSIVE.
  - B7 (direct): the after run with K2 not FAIL, every late cycle after 595: d43 FAIL.
  - B8 to B13: READY `status=fail`, `ready: no`, the START arguments, a count-mode burst missing, the e5_hog dump
    missing, the record's hog line: each makes its run INCONCLUSIVE.
  - B14: the before run late only at 600: INCONCLUSIVE. B15 (direct): the before run's K2 PASS with its late cycle at
    600: INCONCLUSIVE.
  - Try 1 stopped in the trial's own planting (a 25 ms lateness cannot be planted before the next tick: q4a's
    `plant_late` asserts it); 8 ms is used since. Try 2 gave 14 of 14 PASS before B15 was added.
- **`q4b/readout-mutants.txt`**: `mutants=PASS (7 mutants)`, each one replacement failing its named case. Try 1 left m7
  (before-run placement) not caught by B14: when K2 is FAIL, "K2 withheld" already implies a late cycle at or before
  its tick, so the clause decides only when K2 is not FAIL. B15 was added for it, and try 2 caught all 7.
- **`q4b/compile-try.txt`** (`bash --norc docs/evidence/S-02/q4b/compile-try.sh`, exit 0): clean under the lab's
  warning flags. It shows the usage errors, the fail path (no SCHED_FIFO right in the sandbox, READY `status=fail`),
  bursts every period with a shim, the trigger, and SIGTERM before the trigger.
- **`q4b/blockcheck.txt`** (`python3 -I tools/loop/blockcheck.py docs/evidence/S-02/q4b/block-q4b.sh
  build/s02/empty-approved.txt .`, exit 1): only `REFUSED: sha256 5f76103d... is not listed`. The uses hash is ok, 15
  run forms checked, 0 `-icount` values.

## 8. UNVERIFIED
- Every real tool: the two clones' builds, qcc on `e5_hog.c` (gcc 12.2, `-Werror`), mkqnximage, dumpifs, and both
  trials giving SAME.
- That the enforcing policy lets the root-run hog take SCHED_FIFO 50 or 33 and set its runmask (F-Q4b-1, F-Q4b-2).
- When simd's tick 0 comes after `runner.M5.trace` appears, so where the logblock bursts land in ticks (F-Q4b-3).
- How the hog's bursts move simd's ticks, and each boot's length with the hog.
- The host's other load during the block (the I/O errors of Q-Q4b-6 came after E5 (a)'s block).

## 9. Questions for the lead
- **Q-Q4b-1 E5 is FAIL (c3).** Does stop Q4b's block still run? Recommended: yes. c1 and c2 test the gate's other two
  claims, and d43 tests D4.3. All three are data for the amendment the lead drafts. Or skip to stop Q4c, or straight
  to D4.9's amendment.
- **Q-Q4b-2 c1's "the condition is not met".** Recommended: a complete hog-above run with no late row makes c1 FAIL,
  labelled "the hog did not load simd". Or INCONCLUSIVE.
- **Q-Q4b-3 c2 against E5 (a)'s base rate** (F-Q4b-7). Recommended: as written, any withheld hog-between row is FAIL,
  with "under a burst" as data. Or count only rows whose late cycles fall under a burst. That is weaker, so the lead
  rules on it before the run.
- **Q-Q4b-4 D4.3's two runs** (R299 Q8). Please approve the plan's added paragraph (E5.d43), the delays (2500 ms with 2
  bursts; 6400 ms with 1), and judging only M5.
- **Q-Q4b-5 The block.** `q4b/block-q4b.sh` (`5f76103d118494bfe66c1616bbc2c68a6883b521123635315d062bec08a00a91`),
  uses `q4b/e5-run-q4b.sh` (`ed3d090c...`), 10 boots, `# timeout: 4000`. Please list it if Q-Q4b-2 to Q-Q4b-4 are
  ruled as recommended. If the hog's READY fails under the policy (F-Q4b-2), the runs are INCONCLUSIVE and a fix is
  its own stop, as for E8.
- **Q-Q4b-6 The machine (owner).** After E5 (a)'s block, the kernel log holds 62 lines of `Buffer I/O error` and
  `JBD2: I/O error` on two other virtual disks, `sde` and `sdg` (not `sdd`, which holds the repository and
  `~/s02-scratch`). They come at about 19:48Z-22:24Z, one pair every 307 s, each right after that disk's `shut down
  requested` (`suite-e5a.txt`'s header). None is a fault R305 lists, and the suite and `git fsck --full` were clean.
  Is another WSL distribution or tool starting and stopping on this PC? Recommended: check before the block, since
  that load falls on the timing runs.

## 10. Suite
- Before `7857f7d` (E5 (a)'s record): `suite-e5a.txt`, run in a shell without the SDP. `make host-test` 1575 PASS plus
  the tools folders, `make hero-test` 56 PASS, exits 0; the 86 hashes OK after the run; `git fsck --full` exit 0.
- Before this note's commit: `suite-q4b.txt`, the same way, on the files as committed.
