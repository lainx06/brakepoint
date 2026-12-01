# S-02 stop Q4c: E5 at stop Q4b (the record); E5's one-CPU runs and recordings: code, the owner's command, the block

Builder: Opus 5.5 / high (R317 item 5). Card `docs/tasks/S-02.md` with R299 (plan), R314, R319. Instruction: NEXT.md
number 54 (2026-11-30), verbatim in `e5b/next-54.txt`. A fresh session, started from `~/crashlab-resume.md`, in a shell
without the SDP. Compaction: none. Every file of this stop is under `docs/evidence/S-02/`, and `locks/card` stays
`T-04f` (R299 Q1). Nothing at this stop ran qcc, mkqnximage, dumpifs or QEMU. The build and the boots are the owner's
one command (section 6), after the lead's ruling on section 9.
- **This session wrote:** `scratch/e5c_gate.py`, `q4c/readout_trials_c.py` and this note.
- **A fork of this session (same model) drafted, outside the repository, from a brief that fixed the interface:**
  `q4c/build-q4c.sh`, `q4c/e5-run-q4c.sh`, `q4c/block-q4c.sh` and `q4c/try-scripts-q4c.sh`.
- **How this session read the fork's files:**
  - `block-q4c.sh`: in full.
  - `e5-run-q4c.sh`: through its whole diff against `q4a/e5-run.sh` (`q4c/e5-run-q4c.diff`, 219 lines).
  - `build-q4c.sh`: through its step 4 (the image), its try record, and part 3's `cmp`, which shows its step 3 is
    `build-q4a.sh`'s byte for byte. Its whole diff is `q4c/build-q4c.diff` (151 lines), not read line by line.
  - The four were moved in byte for byte. Their diffs were made again from the repository's paths (equal), and their
    tries were run again from there.

## 1. E5 at stop Q4b: the record (`af6b44f`, `e5b/e5b.md`)
- Read checks: `e5b/readcheck.txt`, `readcheck=PASS (97 checks)`:
  - the owner's build record `cbe8b246...` (`commit=3c3a37f`, `trial=SAME`, `build_q4b=OK`);
  - the block's log: exit 0, run-time check PASS with 2287 execs and 20 pinned QEMU programs traced;
  - 10 word diffs, prefix only;
  - R307's `Checksums` check on 8 listings;
  - the five scripts, plus `block-q4b.sh` and `e5_gate.py`, are `66ade0a`'s blobs;
  - both clones' `trial_shadow=ok`, and no shadow field 2 in any input or in `e5b/` (R312).
  - Data: the kernel log has no I/O-error line in the block's window. Its newest line (22864.0 s) is before the block.
  - R319 Q-Q4b-6's machine check was not given (NEXT 54), so it is recorded as not given.
- The readout at `--rev 66ade0a` (`e5b/readout.txt`): the driver's reproduction PASS; all 10 runs `inputs=PASS` and
  `complete=PASS` (the hog READY `status=ok` at its staged priority and pin in every run).
  - **`E5.c1=PASS`**: all 20 hog-above rows had a cycle over 5 ms and all 20 were withheld. 131 of their 132 late
    cycles were under a burst.
  - **`E5.c2=FAIL`**: 1 of 20 hog-between rows was withheld: `e5hb-20261201T001205Z` M3. Its one late cycle (cycle 3,
    12.191 ms) was **not under a burst**. It came right after the controller's first motor-write open, about 93 ms
    before the next burst. **E5 (a)'s base rate beside it (R319):** with no hog, 3 of 30 tracing-off rows were withheld.
  - **`E5.d43=PASS`**: after (`e5qa`), M5's only late cycle (632) came after both breaking ticks (594, 510), and K1
    and K2 stayed FAIL with only K4 withheld. Before (`e5qb`), M5's late cycles (242, 339) came before tick 510, and K2
    was withheld.
  - **E5 stays FAIL** (c3, R319). c1, c2 and d43 are data for D4.9's and D4.3's amendments.
- In emulation, under the assumptions of `e5b/e5b.md` section 1: QEMU 8.2.2, TCG, 2 virtual CPUs, no `-icount`, WSL2
  host, guest `CLOCK_MONOTONIC`. The host's other load during the block is UNVERIFIED.
- Suite before `af6b44f`: `suite-e5b.txt` (host-test 1575 plus every tools folder, hero-test 56, exits 0; the 86
  hashes OK after the run; `git fsck --full` exit 0).

## 2. Facts for this stop's design (each with its source; no QEMU)
- **F-Q4c-1 What D4.9 (a) asks of these runs:** "2 one-CPU normal and 2 shift-2 recordings (for D4.5's data)"
  (`docs/spec-v1.md`, D4.9 (a)). D4.5's S-02 test: "R186's timing-gate calibration (D4.9), whose one-CPU sets report
  the stall rate". D4.9's three pass conditions name the hog runs and "two-CPU normal mode with tracing off". None
  names a one-CPU run, so these runs decide no E5 condition (Q-Q4c-3).
- **F-Q4c-2 S-01's two lines:** one-CPU normal is part 1's N1 line (`-smp 1`, `if=ide,snapshot=on`;
  `S-01/prerun-part1b.md:114`). The shift-2 recording is `S-01/part1c/Rn2b/command.txt`: `-smp 1`, `-icount
  shift=2,rr=record,rrfile=...` and blkreplay drives, with no `sleep=` (R216).
  - S-01's runs booted the **logblock** matrix image with M5 traced (`S-01/plan.md:11-12`).
  - E5's runs are `reference` (D4.9 (a): "matrix runs of `reference`") with tracing off, as E5 (a)'s `e5u`. So this
    stop repeats S-01's QEMU lines, not S-01's image (Q-Q4c-1).
- **F-Q4c-3 S-01's numbers** (`S-01/report.md:170-173`, `docs/tasks/S-01.md:92`, `S-01/part1c/Rn2*/summary.txt`,
  `S-01/part1c/health-Rn2b/summary.txt`):
  - N1 took 124 s. N1 and N1b had one STALL each; N1c had none.
  - Rn2, Rn2b and Rn2c took 132.9 s, 135.8 s and 133.1 s of wall time. Rn2b's `replay.bin` is 242,044,503 bytes.
  - Rn2 failed frozen H1 (14.62 ms in M3). Rn2b and Rn2c passed; Rn2b had 0 STALL lines.
- **F-Q4c-4 The lab is unchanged since E5 (a)'s build:** `git diff --name-only 44c3dce HEAD | grep -v '^docs/'`
  printed nothing (this session). So `image-e5c` is built from the same lab inputs as E5 (a)'s `e5u`.
- **F-Q4c-5 The QEMU timeout:** Rn2b's `command.txt` holds no timeout. Its `time.txt` shows S-01 ran it under
  `timeout --kill-after=30 3600`. This stop runs both configurations under `timeout --kill-after=10 1200`, the matrix
  run's own. The recordings took 133-136 s.
- **F-Q4c-6 One image, two configurations:** `e5o` and `e5r` boot the same three image files (`e5c_*` in the build
  record), so the two configurations differ only in their QEMU lines. `e5o` differs from E5 (a)'s `e5u` runs only in
  `-smp 1` and the build (same lab inputs, F-Q4c-4).

## 3. The design (plan.md section 3, E5, and section 4 item 5 (c); made concrete)
| Boot | Image | QEMU line | Reference for the word diff (R223) | Runs |
|---|---|---|---|---|
| `e5o` | `e5c` | the matrix run's line with `-smp 1` in place of `-smp 2` | `T-04d/runs/matrix-reference-20261119T175128Z/commands.txt` line 3 | 2 |
| `e5r` | `e5c` | S-01's Rn2b line, only its two folders this run's | `S-01/part1c/Rn2b/command.txt` (its one line) | 2 |

- **The image** (`build-q4c.sh`): the lab's matrix image at HEAD (`make target`, `make matrix-ctl
  CTRL=target/controllers/reference.c NAME=reference`, `make image PROFILE=matrix`) in one clone, then its
  unchanged-image trial (`build-q4a.sh`'s step 3 byte for byte). Then one scratch image, `image-e5c`: the clone's image
  with `stage/ktrace-rows` = `none` and nothing else changed, as stop Q4a's `e5u`. The record is
  `~/s02-scratch/q4c/records/build-q4c.txt`, ending `build_q4c=OK`.
- **The boots** (`e5-run-q4c.sh e5o|e5r`): `e5o`'s word diff differs in six words (the `1` after `-smp`, and the five
  paths after `-drive -kernel -pidfile -serial -monitor`). `e5r`'s differs in six path words (after `-icount`, the
  first `-drive`, `-kernel`, `-pidfile`, `-serial`, `-monitor`). In `e5r`:
  - the serial file keeps S-01's name, `serial.raw.log`, and `serial.log` is made a second name of it (`ln`, one
    inode) after QEMU ends;
  - `replay.bin` stays in the run folder, with its SHA-256 and size in `run.txt`;
  - **no replay is run** (Q-Q4c-2).
- **The block** (`block-q4c.sh`): 4 boots, `e5o e5r e5o e5r`, `# timeout: 3600`, with `# icount-ref:` S-01's value
  and `# icount-var: rrfile`.

## 4. The readings (fixed before any run; `scratch/e5c_gate.py`'s docstring)
- **Unchanged from E5 (a):** the driver (R212, three-folder checker-v7 extract, reproduction of T-04d's logblock
  matrix first), the judged form, measure 2, late (over 5,000,000 ns), the spans with R314's K4 reading, and withheld.
  `e5c_gate.py` imports them from `e5_gate.py`, unchanged, and requires both files to be their blobs at `--rev`.
- **inputs:** as E5 (a), with `build_q4c=OK` last, one `trial=SAME` line and one `e5c_ktrace_rows=none` line. The
  dumps must be exactly the image's four staged binaries (lab_test, reference, runner, simd). run.txt's QEMU line must
  be its configuration: `-smp 1` in both; for `e5o` no `-icount`; for `e5r` one `-icount` starting
  `shift=2,rr=record,rrfile=`.
- **complete:** as E5 (a)'s tracing-off runs.
- **Outputs** (data, D4.9 (a)'s list, per configuration):
  - runs, complete runs, readable rows;
  - largest lateness, p99, rows over 5 ms, rows withheld;
  - **simd's STALL lines** (D4.5's "stall rate");
  - per row, the largest lateness and the median p99;
  - for `e5r`, `replay.bin`'s size.
- **No verdict** (Q-Q4c-3): the last line says E5 stays FAIL (c3, R319), and that the lines are data for D4.5 and
  D4.9's amendment.

## 5. The package
| File | SHA-256 | What it is |
|---|---|---|
| `scratch/e5c_gate.py` | `a9bb705b53e51088...` | the readout (section 4) |
| `q4c/build-q4c.sh` | `b0ee00de7107b60eb971c2947e79dcf411020599a3a1a438431f3a3110471972` | the owner's build; `q4c/build-q4c.diff` against `q4a/build-q4a.sh` |
| `q4c/e5-run-q4c.sh` | `8c99e8e4d8d11df061c1372fd09800833a852d072e10c1b9a5dfaffe168b4fe4` | one boot, the block's `uses` file; `q4c/e5-run-q4c.diff` |
| `q4c/block-q4c.sh` | `8773f0c0edffa86969c552bdc55fa21c5bbfcd8ba583d833594e13bb2c73c03a` | the block: 4 boots, `# timeout: 3600`; `q4c/block-q4c.diff` |
| `q4c/try-scripts-q4c.sh`, `try-scripts.txt` | `8bd87162...` | fake-tool tries of the build and the boot script |
| `q4c/readout_trials_c.py`, `readout-trials.txt` | `6815f79d...` | 11 cases of the readout |
| `q4c/blockcheck.txt` | | blockcheck on the block: only the approval refused |

Every file's SHA-256: `q4c-files.sha256`.

## 6. The owner's command (R317 item 2: build then block)
In the Ubuntu terminal app (not VS Code's: R43), at the repository root, with a clean tree at HEAD (this stop's commit,
or a later owner commit holding the lead's ruling and listing), after the lead lists the block.
`~/s02-scratch/q4c` must not exist (`ls -d ~/s02-scratch/q4c` should say "No such file or directory"). The other
folders under `~/s02-scratch/` stay as they are. Before the block, please check which other WSL distributions or VMs
run (`wsl -l -v` in PowerShell) and send its output with the run's (R319 Q-Q4b-6; Q-Q4c-6).
1. `. ~/qnx800/qnxsdp-env.sh`
2. `unset MAKEFLAGS`
3. `bash docs/evidence/S-02/q4c/build-q4c.sh HEAD && tools/loop/run-block.sh docs/evidence/S-02/q4c/block-q4c.sh`

- **The build** writes only under `~/s02-scratch/q4c/`, in one clone, with three mkqnximage runs in all. Its last line
  should be `build-q4c: done: trial=SAME; record ~/s02-scratch/q4c/records/build-q4c.txt sha256 <hex>`.
  - On `trial=DIFFERS`, each boot refuses that record: please send the build's last lines, and for a `local/`
    difference only the file names it prints (R314).
  - On `build-q4c: STOPPED: ...`, the `&&` keeps the block from starting: please send its last lines.
- **The block:** about 9-12 minutes by S-01's 124 s and 133-136 s runs (an estimate, UNVERIFIED for this image). It
  declares 3600 s, so run-block refuses a start after about 22:40 New York time (or before 06:00). Memory: one QEMU
  of 1 GiB at a time.
  - Disk: about 2.5 GB under `~/s02-scratch/q4c`, an estimate from stop Q4a's folders (`du -sh`, this session). The
    clone is 875 MB and an image folder 172 MB. Each run folder is about 161 MB, plus about 242 MB of `replay.bin` per
    recording (S-01's Rn2b).
  - Per boot, expected: `e5-run-q4c: <boot>: qemu_rc=0 stop_how=guest ... done_lines=1`. `e5r` adds
    `replay_bin_sha256=... replay_bin_bytes=...`.
  - At the end: `== block-q4c summary: e5-run-q4c 1:e5o exit=0 2:e5r exit=0 3:e5o exit=0 4:e5r exit=0` and
    `run-block: block exit=0`.
- R318: nothing else should load the machine while the block runs.
- **Then the builder**, in a shell without the SDP (R311):
  1. read checks in `e5b/readcheck.py`'s form;
  2. `python3 -I -B docs/evidence/S-02/scratch/e5c_gate.py --rev <this stop's commit> --work build/s02/e5c/<new> --run
     <each of the 4 run folders>`;
  3. records with dump-free excerpts (no `replay.bin` is copied).

## 7. Tries (in the sandbox; no SDP licence, no QEMU)
- **`q4c/try-scripts.txt`** (`bash --norc docs/evidence/S-02/q4c/try-scripts-q4c.sh`, exit 0; q4b's method: a scratch
  git repository, fake SDP tools, `env -i`; scratch at `build/s02/q4c/try`).
  - **Part 1, build-q4c.sh, 18 tries:**
    - 7 refusals by message;
    - one fake run to `build_q4c=OK` with `trial=SAME`, 0 home-folder paths, and `record_reading=ok`;
    - the folder-exists refusal;
    - planted faults stop at their checks: profile, controller source, a fifth staged binary, the ktrace-rows line
      missing, a vmdk naming another file;
    - a trial fault and a shadow fault each end `trial=DIFFERS`;
    - a dirty tree is refused.
    - **Not caught:** `localgen` (`local/` rewritten by mkqnximage) ends `trial=SAME`. q4a caught it only in its step
      5, which compared its two images; with one image there is no counterpart (Q-Q4c-4).
  - **Part 2, e5-run-q4c.sh:** 18 refusals, every one before any run folder. Among them: a q4a record, a q4b record,
    `trial=DIFFERS`, two or wrong ktrace lines, a wrong mode, a two-line Rn2b `command.txt`, wrong image hashes.
  - **Part 3:** step 3 is `build-q4a.sh`'s byte for byte (`cmp: same`).
  - **Part 4:** each mode's QEMU line is built from the script's own lines. `wordcheck e5o=PASS words 32 and 32; 6
    differ, after -smp -drive -kernel -pidfile -serial -monitor` and `wordcheck e5r=PASS words 35 and 35; 6 differ,
    after -icount -drive -kernel -pidfile -serial -monitor`. A planted `-m 2G` fails both (7 differ).
- **`q4c/readout-trials.txt`** (`python3 -I -B docs/evidence/S-02/q4c/readout_trials_c.py build/s02/q4c/trials-1`),
  `trials=PASS (11 cases)`, on the first try. The synthetic runs come from T-04d's committed reference log with q4a's
  helpers.
  - C1: two runs of each, every line as intended, including the driver's reproduction and `replay.bin`'s data line.
  - C2: a planted late cycle is withheld and counted.
  - C3, C4, C5: an `e5r` line with no `-icount`, an `e5o` line with `-smp 2`, and an `e5o` line with an `-icount` are
    each INCONCLUSIVE.
  - C6: a record with `e5c_ktrace_rows=M5`. C7: a fifth dump. C8: an unended simd section. C10: a KTRACE row line.
    C11: a q4b record's last line. Each makes its runs INCONCLUSIVE.
  - C9: a planted STALL line is counted.
  - No mutants: the readout decides no verdict (R317 item 4).
- **`q4c/blockcheck.txt`** (`python3 -I tools/loop/blockcheck.py docs/evidence/S-02/q4c/block-q4c.sh
  build/s02/empty-approved.txt .`, exit 1): only `REFUSED: sha256 8773f0c0... is not listed`. The uses hash is ok,
  9 run forms were checked, and `icount values checked: 1` (`shift=2,rr=record,rrfile=$RUN/replay.bin matches a
  reference (only rrfile may differ)`).

## 8. UNVERIFIED
- Every real tool: the clone's build, mkqnximage, dumpifs, and the trial giving SAME.
- That QEMU 8.2.2 records this image with these paths. S-01's Rn2b used the same options on another image (logblock,
  M5 traced).
- That `ln serial.raw.log serial.log` and the monitor socket path behave on the owner's machine as in the tries.
- Each boot's length, and the host's other load during the block.
- That mkqnximage leaves `image-e5c/local/` as the clone's (Q-Q4c-4).

## 9. Questions for the lead
- **Q-Q4c-1 The image.** Recommended: `reference`, tracing off (D4.9 (a)'s "matrix runs of `reference`", as E5 (a)'s
  `e5u`), so `e5o` differs from `e5u` in `-smp` alone. Or S-01's image (logblock, M5 traced), which would repeat S-01
  but break the one-variable link to E5 (a).
- **Q-Q4c-2 Recordings only, no replay.** Recommended: yes. D4.9 asks for recordings. Replay and compare are D4.6's
  health evidence for a published pack, which D4.5 (a) keeps apart. `replay.bin` stays in `~/s02-scratch/q4c`, its
  hash in run.txt, and is never committed (card scope 3). Or add a replay and compare of each (about 3.4-5.8x a
  recording's time, S-01).
- **Q-Q4c-3 Data, no verdict.** Recommended: the readout prints D4.9 (a)'s outputs and simd's STALL lines per
  configuration, with no E5 condition. results.md sets them beside E5 (a)'s `e5u` numbers at the close. Or the lead
  names a condition now, before the run.
- **Q-Q4c-4 The `local/` gap** (section 7). Recommended: accept it as a stated limit. build-q4c.sh compares
  `local/` with the clone's before mkqnximage. The trial shows mkqnximage gives the same files from an unchanged copy.
  The readout ties every booted file and binary to the record. Or add a check of `image-e5c/local/` after mkqnximage
  against the trial image's: stricter, but never run against the real tool, so it could stop the owner's build.
- **Q-Q4c-5 The block.** `q4c/block-q4c.sh` (`8773f0c0edffa86969c552bdc55fa21c5bbfcd8ba583d833594e13bb2c73c03a`),
  uses `q4c/e5-run-q4c.sh` (`8c99e8e4...`), 4 boots, `# timeout: 3600`, `# icount-ref:` S-01's Rn2b value, `#
  icount-var: rrfile`. Please list it if Q-Q4c-1 to Q-Q4c-4 are ruled as recommended.
- **Q-Q4c-6 The machine (owner).** The `wsl -l -v` check of R319 Q-Q4b-6 was not given before stop Q4b's block.
  Recommended: send it with this stop's run.

## 10. Suite
- Before `af6b44f` (the Q4b record): `suite-e5b.txt`, run in a shell without the SDP.
- Before this note's commit: `suite-q4c.txt`, the same way, on the files as committed.
