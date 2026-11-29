# S-02 stop Q4a: E8's record; E5's first part (two-CPU normal, tracing off and on): its readout, the owner's build and the block

Builder: Opus 5.5 / xhigh. Card `docs/tasks/S-02.md` with R299 (plan) and R311-R313 (stop Q3). Instruction: NEXT.md
number 49 (2026-11-29). A fresh session, started from `~/crashlab-resume.md`; compaction: none. Every file of this stop
is under `docs/evidence/S-02/`; `locks/card` stays `T-04f` (R299 Q1). Nothing at this stop ran qcc, mkqnximage,
dumpifs or QEMU: the build and the boots are the owner's steps (section 6), after the lead's ruling on section 9. A
fork of this session (same model) drafted `q4a/build-q4a.sh`, `q4a/e5-run.sh`, `q4a/block-q4a.sh` and
`q4a/try-scripts.sh` under `build/` with their tries. This session read `block-q4a.sh` in full, `try-scripts.sh` by
its header and its record only, and the other two through their whole diffs against `q3/build-q3.sh` and `q3/e8-run.sh` (`q4a/build-q4a.diff`, `q4a/e5-run.diff`; the
unchanged lines are those two scripts', which the lead read at R311 and R313), checked the names they rely on against
a committed matrix run's manifest and the Makefile (section 2, F-Q4a-11), moved all four in byte for byte, and changed
one line of the block (its `# timeout:`, section 6). The readout `scratch/e5_gate.py` and its tries are this
session's.

## 1. E8: INCONCLUSIVE (the record, `4c3ca27`)
- Read checks: `e8/readcheck.txt`, `readcheck=PASS (37 checks)`; its seed try `seed=PASS (32 cases)`.
  - The owner's build record `300ebfc5...` (`commit=b29c4f4`, one `trial=SAME`, `build_q3=OK` last, `build-q3.sh`
    `0f2a00e9...`).
  - The block's log: `exit=0`, run-time check PASS with 1001 execs and 4 pinned QEMU programs traced.
  - Each boot's QEMU word diff changes only the run folder's prefix in the five paths.
  - R307's `Checksums` check, the record's `trial_shadow=ok` with guards 1-4, and no field 2 of the 16 shadow files in
    any input (`e8/nofield2_all.py`, which runs R313's `q3b/nofield2.py` for 8 pairs).
  - The three sources are `ebde21b`'s blobs. `~/s02-scratch-q3-try1` is kept and not used.
- The readout at `--rev ebde21b` (`e8/readout.txt`) did not refuse: R312's change is not in what it reads. Its lines:
  `E8a=FAIL` and `E8b=FAIL`, both from `init`. In both runs `E8MON init rc=-1 errno=13(other)`, with libsecpolev's
  `failed to attach to /dev/name/local/_tracelog: Permission denied`.
- **E8 = INCONCLUSIVE** by R311's added rule: `secpolev_init()` failed in both runs with the same errno (13, `EACCES`).
  F-Q3-4's clash is not shown: the monitor never held `_tracelog`, and in E8a it had ended before lab_test began. By
  R311, the lead rules on a policy-generation pass as its own stop (Q-Q4a-6).
- Facts as data (`e8/e8.md` section 5):
  - F-E8-1: `EACCES` is not in `secpolev.h`'s error list.
  - F-E8-2: the lab policy's `allow_attach default` names only the four `/dev/sim` paths (that it refused the attach
    is UNVERIFIED).
  - F-E8-3: tracelogger traced C9 with no monitor running.
  - F-E8-4: `EBUSY` was not seen.

## 2. Facts found for E5's design (each with its source; no QEMU)
- **F-Q4a-1 The runs are `reference` matrix runs.** D4.9 (a) says "24 matrix runs of `reference` on the committed
  matrix fixtures" (`docs/spec-v1.md:1097`).
  - T-04d's committed run is `make matrix CTRL=target/controllers/reference.c NAME=reference`
    (`docs/evidence/T-04d/runs/matrix-reference-20261119T175128Z/commands.txt` line 1).
  - Its QEMU line equals the lab run's but for the run folder's paths (a word diff of the two `commands.txt` line 3s,
    this session).
  - Its committed verdicts (`docs/evidence/T-04d/verdicts/matrix-reference-20261119T175128Z/matrix.json`) are PASS
    for K1-K4 wherever a rule applies, in all five rows, and checker-v7 gives the same cells (trial T1, section 7).
- **F-Q4a-2 Tracing is a lock, so E5 needs scratch images.** The matrix traces the rows in `locks/ktrace-matrix`
  (today `M5`), staged as `stage/ktrace-rows` (`Makefile:459-483`), as plan F8 says. E5's two images are the clone's
  matrix image with only that file changed. No scratch program and no scratch autorun are needed.
- **F-Q4a-3 What checker-v7 reads from a run folder.**
  - `judge_run` reads `serial.log`, `deploy-manifest.txt` and `env.txt` (`git show checker-v7:checker/evidence_in.py`,
    `read_run`, lines 429-440).
  - `env.txt` is read only by the reports' assumption lists (`checker/report.py` lines 108-111 at the tag). No rule
    reads it (a search of `rules.py` for `env` finds nothing).
- **F-Q4a-4 A committed serial.log is the condensed log.**
  - The lab's runner condenses the raw log with `host/serial_dump.py` (`host/qemu-run.sh:468`). Each od dump becomes
    one `dump ...` line, and each kernel-trace dump one `ktrace <row>: ...` line, checked against the manifest's
    `ktrace_rows=` line. The raw log keeps CRLF ends.
  - The scratch images' rows are not the clone manifest's (`M5`), so the readout does not call serial_dump.py.
  - It leaves every dump block out instead. checker-v7's parser ignores lines outside sections (`host/evidence.py` at
    the tag, `parse`), and the `dump` lines are read only by the run-level evidence check (`run_problems`, line 305,
    through `DUMP_LINE_RE` at line 243). `checker/check.py`, `evidence_in.py` and `rules.py` at the tag never name a
    dump (`grep -c`, 0 each).
  - Trial T1 shows this form gives the committed verdicts: 60 rows, every cell equal to the committed matrix.json's
    (section 7).
- **F-Q4a-5 The whole checker-v7 archive is large.** `git archive --format=tar checker-v7` is 413,870,080 bytes.
  Its `checker`, `host` and `target/tests/fixtures` folders are 604,160 bytes (`wc -c`, this session). Q-Q4a-1.
- **F-Q4a-6 `git archive`'s paths are relative to the folder it runs in.** From `build/`, `checker` matched nothing
  and `:(top)checker` was refused ("matches files outside the current directory"). The readout runs git at the
  repository's top level, so a mutant copy under `build/` works.
- **F-Q4a-7 Measure 2 on the committed `reference` run (data).** From trial T1's readout output
  (`q4a/trial-T1-gate.txt`), every synthetic run being that committed log:
  - largest lateness per row: M1 0.687 ms, M2 1.269 ms, M3 1.725 ms, M4 4.650 ms (cycle 510), M5 0.661 ms;
  - the 99th percentile over all 3200 judged cycles: 1.426 ms;
  - for comparison, simd's own `max_lateness_ns` (measure 1, the committed `M4.json`): M4 4468116 ns.

  So one committed two-CPU row came within 0.35 ms of the 5 ms limit.
- **F-Q4a-8 checker-v7's K4 has no job point.** Its facts are `first_tick_at_task_speed` and `task_speed_um_s` only
  (the committed `M<n>.json`), while D4.3's K4 span is "1 .. the job point, the excuse or the end (D2.6)". Q-Q4a-2.
- **F-Q4a-9 How long the boots take (an estimate, UNVERIFIED).** `q4a/estimate.txt`
  (`python3 -I -B docs/evidence/S-02/q4a/estimate.py`, from committed records):
  - the guest's od output runs at about 118,538 bytes/s (E8a against E8b);
  - an untraced matrix boot takes about 65 s (E2q's two boots less their M5 dumps);
  - a traced boot (five rows, about 27.5 MB of trace, 86 MB of serial) takes about 792 s, 66% of e5-run.sh's 1200 s
    QEMU timeout;
  - the block takes about 5141 s, or 7682 s with every traced boot cut at its QEMU timeout;
  - disk: about 88 MB of serial per traced boot, and about 166 MB of image copies per boot (the size of E8's lab image
    files, `e8/records/e8a/run.txt`; the matrix image's size is UNVERIFIED).
- **F-Q4a-10 What run-block does at the edges** (the fork's reading of the code, UNVERIFIED by a run):
  - A late start is refused with exit 1 and nothing run: outside 06:00-23:40 New York, or when the declared timeout
    plus 60 s passes 23:40 (`tools/loop/run-block.sh:55-64`).
  - At the timeout, the block gets SIGTERM. execguard then stops what the block left (QEMU gets SIGTERM, then SIGKILL
    after 10 s; `tools/loop/execguard.py:38-43`), and run-block prints `block exit=124` and exits 1.
  - A boot cut that way has no `serial_*` lines in its `run.txt`, so the readout calls it INCONCLUSIVE.
  - Lines 15-16 of run-block.sh's comment say a block runs under the smaller of its timeout and the time left to
    23:40. The code refuses such a start instead. Only the comment is stale (P-01's file, not this card's).
- **F-Q4a-11 The names the build relies on exist.**
  - The committed matrix manifest holds `matrix_ctl_name=reference`, `matrix_ctl_src=target/controllers/reference.c`,
    `matrix_ctl_src_sha256=` and `matrix_ctl_bin_sha256=`, plus `stage/matrix-ctl` and the four `stage/bin` files
    (lab_test, reference, runner, simd).
  - The Makefile's `BIN` is `$(BUILD)/target/x86_64` (`Makefile:75`), where build-q4a.sh reads the controller's
    binary.
- **F-Q4a-12 The end-marker loop reads the whole serial log every second** (e8-run.sh's and the lab's own form,
  `host/qemu-run.sh:422`). At the end of a traced boot that is about 88 MB. The rows run before the kernel-trace dumps
  are printed (the autorun prints them after lab_test, as the committed log's `ktrace M5:` line after the last section
  shows). So while the rows run, both images' logs are about the same size. Whether that load moves the guest's
  lateness is UNVERIFIED; the lab's form is kept, not a second variable.
- **F-Q4a-13 The build compares `local/` byte for byte.** build-q4a.sh's `treediff` reads `stage/` and `local/` to
  compare them. `local/misc_files` holds the image's shadow file and its SSH and QTD key files (the fork's listing of
  paths only). It prints only the paths that differ, never contents, as R312's trial compares `output/build`.

## 3. E5 at this stop (plan.md section 3, D4.9 (a); unchanged, made concrete)
- **The runs:** 12 boots, 6 of image `e5u` (`stage/ktrace-rows` = `none`, tracing off) and 6 of image `e5t`
  (`M1 M2 M3 M4 M5`, every row traced), interleaved u t u t ... in one block.
  - So a slow drift of the host falls on both alike, and the two configurations differ in one variable.
  - Each boot is the lab's matrix run of `reference`: lab_test's rows M1-M5 on the committed fixtures f0, f1, f2, f3
    and f5, under the enforcing lab policy, with the lab's QEMU line (two virtual CPUs, TCG, no `-icount`).
- **The pass condition tested here** (D4.9 (a), approved by R255 and R299, unchanged): "in two-CPU normal mode with
  tracing off, at most 1 row in 30 is withheld". 6 runs x 5 rows = 30.
  - The traced configuration is data for D4.9's "tracing overhead (tracing on against off, R176)". It decides
    nothing.
  - E5's other two conditions (the hog runs) are stop Q4b's, so E5's own line at this stop is FAIL only if this one
    fails, else INCONCLUSIVE (E5 is PASS only when all three hold, plan.md section 3).

## 4. E5's readings (fixed before any run; `scratch/e5_gate.py`'s docstring)
- **driver (R212):** checker-v7's `checker/check.py`, from `git archive checker-v7 checker host target/tests/fixtures`
  (those three folders, unchanged) [Q-Q4a-1], with `evidence_in.run_gate` returning no problems.
  - Before any run is judged, it must reproduce the committed T-04d `matrix-logblock-20261119T175705Z` verdicts from
    git at `--rev`: `matrix.json` byte for byte, its 25 cells, each row's rules equal to the committed `M<n>.json`,
    and no checker error. Else `E5=INCONCLUSIVE driver_not_reproduced`.
  - Every cell printed is labelled "checker-v7 rules, run gate not run" and is data (R212).
- **inputs** (each run):
  - serial.log is the file run.txt records, and run.txt names the build record's SHA-256 and its image;
  - the record ends `build_q4a=OK` and has one `trial=SAME`;
  - the booted image files are the record's;
  - the guest's od dumps are exactly that image's staged `bin/` files (SHA-256 and size);
  - the clone's manifest beside the record is the record's `clone_manifest`.

  Else the run is INCONCLUSIVE.
- **complete** (each run):
  - one DONE line;
  - lab_test's section ended, with one TEST line per row and one TESTS line;
  - each `simd.M<n>` section ended;
  - `KTRACE-ROWS none` with no KTRACE row line and no kernel-trace dump (e5u), or `KTRACE-ROWS M1 M2 M3 M4 M5` with,
    per row, one `KTRACE row=M<n> state=ok` line whose `kev_bytes` and `kev_sha256` are its dump's (e5t).

  Else the run is INCONCLUSIVE.
- **judged form:** the run's serial.log with every od and kernel-trace dump block left out (F-Q4a-4). It is judged
  with the clone's deploy manifest (the images differ from it only in `stage/ktrace-rows`) and an `env.txt` of
  run.txt's QEMU version, accelerator and host (F-Q4a-3).
- **measure 2** (D4.1 (a)): for each row, the TRACE lines must be ticks 0 .. `ticks_total`, each once.
  - The deadline is rebuilt by `sim_next_deadline` (`target/include/sim_core.h:706-716`): `d_1 = wall_0 + 10 ms`,
    then `d_(k+1) = d_k + 10 ms` if that is after `wall_k`, else `wall_k + 10 ms`.
  - The lateness of cycle k is `wall_k - d_k`, for k = 1 .. `ticks_total`.
  - Else the row is UNREADABLE. The overrun needs `done_ns` (CYCLE lines), which this form does not record: listed as
    not judged.
- **late** (D4.2 (a)): over 5,000,000 ns; exactly 5 ms is within the limit.
- **spans** (D4.3 (a)), for each gated rule (K1-K4; checker-v7 has no K7 or K8) with a PASS or FAIL verdict:
  - K1: PASS 1 .. `ticks_total`, FAIL 1 .. `contact_tick`;
  - K2: PASS 1 .. `ticks_total`, FAIL 1 .. `first_break_tick`;
  - K3: 1 .. `fault_tick` (N), either verdict;
  - K4 [Q-Q4a-2]: 1 .. the declared F2 or F3's tick (the excuse), else 1 .. `ticks_total`.

  A rule that does not apply, or is already INCONCLUSIVE, has no span. A missing fact makes the row UNREADABLE.
- **withheld:** a row with a late cycle inside some gated rule's span.
- **per configuration (data):**
  - the runs and readable rows;
  - the largest lateness (its run, row and cycle);
  - the 99th percentile over every judged cycle;
  - the rows over 5 ms and the rows withheld (with rules and cycles);
  - per row, the largest lateness and the median of the runs' 99th percentiles;
  - the tracing overhead: traced minus untraced, per row and in all.
- **E5.c3** [Q-Q4a-3]:
  - FAIL if 2 or more tracing-off rows are withheld;
  - else INCONCLUSIVE unless exactly 6 tracing-off runs are given, each with inputs and complete met and all 5 rows
    readable;
  - else PASS.

## 5. The package
| File | SHA-256 | What it is |
|---|---|---|
| `scratch/e5_gate.py` | `77b52010d0b25bbb...` | E5's readout, readings in its docstring (section 4) |
| `q4a/readout_trials.py`, `readout-trials.txt` | `b3d7c429...`, `f276b777...` | 23 cases (section 7) |
| `q4a/readout_mutants.py`, `readout-mutants.txt` | `f30e4858...`, `c8edc348...` | 6 seeded mutants |
| `q4a/trial-T1-gate.txt` | `d865164b...` | trial T1's readout output (F-Q4a-7), every line `TRIAL: not a record` |
| `q4a/build-q4a.sh` | `e9c2a873cd88f90c...` | the owner's build (section 6, step B); `q4a/build-q4a.diff` against `q3/build-q3.sh` |
| `q4a/e5-run.sh` | `e44425a3111821328f2cee7446670d321783525ece585080fe9bd139ab2d9e32` | one boot (`e5u` or `e5t`), the block's `uses` file; `q4a/e5-run.diff` against `q3/e8-run.sh` |
| `q4a/block-q4a.sh` | `a5a482dc75973b228ecd1e8201076a4b9bc56a84986cf022708b0b8088ca6d92` | the block: 12 boots, `# timeout: 8000`; `q4a/block-q4a.diff` against `q3/block-q3.sh` |
| `q4a/blockcheck.txt` | `5bf9206a...` | blockcheck on the block: only the approval refused |
| `q4a/try-scripts.sh`, `try-scripts.txt` | `e0dcdb71...`, `0c1a32bc...` | the fake-tool tries of build-q4a.sh and e5-run.sh |
| `q4a/estimate.py`, `estimate.txt` | `b447648c...`, `197599dc...` | F-Q4a-9 |

What build-q4a.sh does (the diff against build-q3.sh, R313's):
- It keeps build-q3.sh's checks and its step 3, the unchanged-image trial with R304's and R312's guards. From
  `say "3. the unchanged-image trial"` to `say "trial=$trial`, it is byte for byte build-q3.sh's (`try-scripts.txt`
  part 3, `cmp` same). Here it runs on the matrix profile, which builds with the lab's enforcing policy and user, so
  its `output/build/shadow` holds a salted hash too.
- Step 2 is build-q2.sh's three matrix steps for `reference`. It then checks `profile=matrix`, the controller's name
  and source, the source's hashes (manifest, clone, HEAD's blob) and the binary's hashes (stamp, manifest, file).
- Step 4 makes the two images: copies of the clone's image where only `stage/ktrace-rows` is rewritten, its mode kept.
  It first checks that the folder holds only `stage` and `local`, that `stage/bin` is exactly lab_test, reference,
  runner and simd, that `stage/matrix-ctl` names reference, and that the policy is the lab's.
  - A tree compare by content, type and mode shows `stage/` differs from the clone's only in `ktrace-rows`, and
    `local/` not at all.
  - mkqnximage then runs with the clone manifest's own arguments, followed by dumpifs listings.
- Step 5 compares the two images' `stage/` and `local/` with each other the same way.
- The record keeps E8's form, with `clone_manifest` and its copy `records/clone-deploy-manifest.txt`, and
  `build_q4a=OK` last.

e5-run.sh is e8-run.sh with:
- `e5u|e5t` for `e8a|e8b`, and the q4a record and folders;
- the matrix-reference run's `commands.txt` line 3 as the reference QEMU line;
- two stricter checks: one `<x>_ktrace_rows` line and one `trial=` line;
- the readout's command line printed after each boot.

The block is block-q3.sh with 12 boots: `rc_NN=$?` on the line after each, one summary line, and exit 0 only if all
12 exit 0.

## 6. The owner's steps (after the lead's ruling on this stop is committed and the block listed)
In the Ubuntu terminal app (not VS Code's: R43), at the repository root, with a clean tree at HEAD, one command at a
time. Everything goes under the new `~/s02-scratch/q4a/`, which must not exist: `ls -d ~/s02-scratch/q4a` should say
"No such file or directory". The other folders under `~/s02-scratch/` and `~/s02-scratch-*` stay as they are.

**Step B, E5's build (no QEMU; R299 Q2):**
1. `. ~/qnx800/qnxsdp-env.sh`
2. `unset MAKEFLAGS`
3. `bash docs/evidence/S-02/q4a/build-q4a.sh HEAD`

It writes only under `~/s02-scratch/q4a/`. It runs the lab's own `make target`,
`make matrix-ctl CTRL=target/controllers/reference.c NAME=reference` and `make image PROFILE=matrix` in a clone, then
the unchanged-image trial and three mkqnximage runs in all (the trial and the two images).
- Its last line should be `build-q4a: done: trial=SAME; record ~/s02-scratch/q4a/records/build-q4a.txt sha256 <hex>`,
  with `build_q4a=OK` as the record's last line.
- If it prints `build-q4a: STOPPED: ...` or `trial=DIFFERS`, please send its last lines: the block refuses that
  record.
- This is the first trial on the matrix profile, so a difference is new data, not a fault of the earlier trials.

**Step Q, the 12 boots (QEMU):** `tools/loop/run-block.sh docs/evidence/S-02/q4a/block-q4a.sh`, once the lead has
listed it.
- **Timing:** about 86 minutes by the estimate (F-Q4a-9, UNVERIFIED). The block declares 8000 s, so run-block refuses
  a start after about 21:25 New York time (or before 06:00; R218).
  - The fork proposed 7200 s. 8000 s covers six traced boots each cut at the 1200 s QEMU timeout plus six untraced
    ones (7682 s), so the block's own timeout never cuts a traced boot short. Q-Q4a-4.
  - Disk: about 2.5 GB under `~/s02-scratch/q4a/runs`. Memory: one QEMU of 1 GiB at a time.
- **Per boot, expected:** `e5-run: e5u: qemu_rc=0 stop_how=guest serial_sha256=<hex> serial_bytes=<n> done_lines=1`
  (or `e5t`), then its run folder and the readout's command line so far.
- **At the end:** `== block-q4a summary: e5-run 1:e5u exit=0 2:e5t exit=0 ... 12:e5t exit=0` and
  `run-block: block exit=0`. Every boot runs even if an earlier one failed.
- Each boot prints its QEMU word diff, which should change only the run folder's prefix in the same five paths as
  E8's.

**Then the builder**, in a shell that has not loaded the SDP (R311):
1. Read checks of `e8/readcheck.py`'s form: the build record's SHA-256, the block's log, each boot's word diff, R307's
   `Checksums` check, `trial_shadow` and no field 2 anywhere (R312), and the tie of `build-q4a.sh`, `e5-run.sh` and
   the readout to this stop's commit.
2. The readout: `python3 -I -B docs/evidence/S-02/scratch/e5_gate.py --rev <this stop's commit> --work build/s02/e5/<new folder> --run <each of the 12 run folders>`.
   e5-run.sh prints this line, filled in, after each boot.
3. The records, with dump-free serial excerpts (no od dumps, no kernel-trace dumps).

## 7. Tries (in the sandbox; no SDP licence, no QEMU)
- **`q4a/readout-trials.txt`** (`python3 -I -B docs/evidence/S-02/q4a/readout_trials.py build/s02/q4a/trials-rec`,
  exit 0), `trials=PASS (23 cases)`.
  - **How the cases are made:** synthetic e5u and e5t folders, one change per case. Every log is made from the
    committed `matrix-reference-20261119T175128Z` log (HEAD's blob): its four `dump` lines become od dumps of small
    synthetic files, and its KTRACE lines take the e5u or e5t form. A late cycle is planted by moving one TRACE
    `wall_ns`.
  - **T1 (nothing planted):** the driver's reproduction PASS; `E5.c3=PASS 0 of 30 rows withheld`; every cell of the
    60 judged rows equals the committed matrix.json's.
  - **Withheld counting:**
    - T2: one late cycle, 1 withheld, PASS. T3: two rows late, FAIL.
    - T4: two late cycles in one row, 1 withheld, PASS.
    - T5: exactly 5 ms twice, 0 withheld, PASS. T6: 5.000001 ms twice, FAIL.
    - T15: a late cycle in a traced run only: c3 PASS, the traced configuration withholds 1.
  - **Not the design's run:**
    - T7: a tracing-off run that traced M5 (complete INCONCLUSIVE, c3 INCONCLUSIVE).
    - T13: a traced run without M3's dump. T14: a traced run whose M2 trace did not start. Each run INCONCLUSIVE, c3
      PASS.
  - **Missing or incomplete runs:** T8: 5 runs, INCONCLUSIVE. T9: one run without DONE and 2 rows withheld in the
    others: FAIL (Q-Q4a-3).
  - **Inputs:** T10 a dump one bit off; T11 `trial=DIFFERS`; T16 run.txt's serial size; T17 the manifest copy not the
    record's. Each makes the run INCONCLUSIVE, and c3 INCONCLUSIVE.
  - **Unreadable rows:** T12 a TRACE line missing (UNREADABLE). T18 a SCENARIO hash checker-v7 refuses ("checker-v7
    refused the row").
  - **Spans:** S1-S5 call `spans()` and `withheld_of()` directly:
    - K1 and K2 FAIL spans end at their ticks;
    - K3 and K4 end at the declared F2's 250;
    - rules that do not apply or are INCONCLUSIVE have no span;
    - a FAIL without its tick is UNREADABLE;
    - a late cycle outside a span is not withheld.
- **`q4a/readout-mutants.txt`**: `mutants=PASS (6 mutants)`. Each is one replacement, and each fails only its case:
  - m1 (exactly 5 ms counts as late): T5;
  - m2 (counts late cycles, not rows): T4;
  - m3 (K4 ignores the excuse): S2;
  - m4 (complete ignores KTRACE-ROWS): T7;
  - m5 (FAIL only with 6 complete runs): T9;
  - m6 (inputs ignores the dumps' contents): T10.
- **`q4a/try-scripts.txt`** (`bash --norc docs/evidence/S-02/q4a/try-scripts.sh`, exit 0; q3's method: a scratch git
  repository, fake SDP tools, every try under `env -i`):
  - **Part 1 (build-q4a.sh):**
    - Refusals by message: usage, not a commit, not HEAD, a `GIT_` name, MAKEFLAGS, no SDP, tools, the folder exists,
      a dirty tree.
    - One fake run to `build_q4a=OK` with `trial=SAME`, 0 home-folder paths in the record. e5_gate.py's own
      `record_files()` reads the fake record (`gate_reading=ok`: 33 file lines, every role present, the four staged
      binaries in both images, the manifest copy matching `clone_manifest`).
    - Planted faults stop at their checks: not profile=matrix, the controller source hash, an extra staged binary,
      the ktrace-rows line missing, a vmdk naming another file, a `local/` rewritten by mkqnximage. A trial fault and
      a shadow fault end `trial=DIFFERS`, which e5-run.sh refuses.
  - **Part 2 (e5-run.sh):** 14 refusals, every one before any run folder.
  - **Part 3:** step 3 is build-q3.sh's byte for byte.
  - Not tried: the refusal when reference.c is not tracked at HEAD.
- **`q4a/blockcheck.txt`** (`python3 -I tools/loop/blockcheck.py docs/evidence/S-02/q4a/block-q4a.sh
  build/s02/empty-approved.txt .`, exit 1): only `REFUSED: sha256 a5a482dc... is not listed`. The uses hash, 17 run
  forms and the QEMU lines are ok, and there are no `-icount` values.
- **Changes after a first check or try (A1):**
  - `e5_gate.py` gained `withheld_of()` (for S5) and `does-not-apply` in its cell lines (so a cell is one word), both
    before the trials first ran.
  - The trials' first run (try 1) stopped in their own span case S5, before any readout case: a `dict(**{300: ...})`
    with an int key, the try's fault. It was fixed with a helper. The second run (try 2) gave all 23 cases PASS.
  - After try 2, `e5_gate.py` gained the top-level git call (F-Q4a-6, for the mutants), and the trials gained `--gate`
    and valid run names. The third run (try 3), the mutants and the record are of those files.
  - The block's `# timeout:` went from the fork's 7200 to 8000 (section 6), with its comment. Its blockcheck and
    diff are of the changed file.
  - This note: after suite run 1, five citations were made exact (the header's reading of try-scripts.sh, F-Q4a-1's
    verdict source, F-Q4a-2's Makefile lines, F-Q4a-4's `run_problems`, F-Q4a-9's image size source) and this list's
    try order; suite run 2 is of the changed note (section 10).

## 8. UNVERIFIED (not run in the sandbox: no SDP licence, no QEMU, no matrix image)
- **Every real tool:** `make target`, `make matrix-ctl`, `make image PROFILE=matrix`, mkqnximage on the copies, and
  dumpifs.
- **The trial:** that it gives `trial=SAME` on the matrix profile (the lab profile's did, under R312's guards), and
  that mkqnximage leaves `local/` unchanged (seen in the owner's q3 folders, by path only).
- **Tracing all five rows:** that lab_test traces all five matrix rows in one run. Only M5 (matrix), and C6 with C7
  (lab), have been traced together so far.
- **The estimate:** each trace's size and each boot's length (F-Q4a-9).
- **The manifest:** that the clone's deploy manifest passes checker-v7's row gate for the scratch images' logs (the
  trials used T-04d's committed manifest, `ktrace_rows=M5`, with both log forms: all 60 rows judged).
- **The host:** whether the end-marker loop's host load moves the guest's lateness (F-Q4a-12).
- **run-block:** its behaviour at the timeout (F-Q4a-10).

## 9. Questions for the lead
- **Q-Q4a-1 The checker-v7 copy.** Recommended: the driver extracts only `checker/`, `host/` and
  `target/tests/fixtures/` of the tag, unchanged (604 KB). The R212 reproduction shows nothing the checker reads is
  missing. Or the whole archive (414 MB per readout run, about 20 times in the tries).
- **Q-Q4a-2 K4's span.** checker-v7's K4 records no job point (F-Q4a-8). Recommended: 1 .. the declared F2 or F3's
  tick (D2.6's excuse), else 1 .. `ticks_total`. That covers every cycle D2.6's span could cover, so it withholds at
  least as often. For `reference`'s rows, K1 and K2 PASS already span M2-M5's whole run, so K4's reading decides only
  M1, whose span D4.7 calls "the run". Or K4 is not gated on committed-form rows.
- **Q-Q4a-3 c3 with a run missing.** Recommended: 2 withheld tracing-off rows are FAIL even if a run is missing or
  incomplete, since no further run can undo it. Fewer than 6 complete runs is otherwise INCONCLUSIVE. Or INCONCLUSIVE
  whenever a run is missing.
- **Q-Q4a-4 The block.** `q4a/block-q4a.sh` (`a5a482dc75973b228ecd1e8201076a4b9bc56a84986cf022708b0b8088ca6d92`), its
  uses file `q4a/e5-run.sh` (`e44425a3...`), 12 boots interleaved, `# timeout: 8000`. Please list it if Q-Q4a-1 to
  Q-Q4a-3 and Q-Q4a-5 are ruled as recommended. Other options: 7200 s (the fork's; a late traced boot near its cap
  could be cut), or two blocks of 6 (each configuration at its own time, so drift falls on one). A ruling otherwise
  changes code, so it comes back as a stop first.
- **Q-Q4a-5 A failed or cut boot.** Recommended: no rerun inside this stop. The readout names the missing or
  incomplete run, and c3 is then INCONCLUSIVE unless 2 rows are withheld. A rerun is its own stop, chosen on the
  run's health, never on its verdicts.
- **Q-Q4a-6 E8's next step** (R311): the policy-generation pass for the monitor, as its own stop. Before or after E5's
  stops Q4b and Q4c?

## 10. Suite
- Before `4c3ca27` (E8's record): `suite-e8.txt`, run in a shell without the SDP. `make host-test` 1560 tests PASS
  plus the tools folders P-01 56, P-01b 35, P-01c 31, S-02 39, SP-01 62, T-01f 3, T-04b 42, T-04d 7, T-04f 4, 0
  skipped, exit 0. Then `make hero-test` 56 PASS, exit 0. `sha256sum -c` of the 33 files OK after the run; 0 kernel
  fault lines.
- Before this note's commit, two runs, the same way:
  - Run 1 (`suite-q4a-run1.txt`), before six wording fixes to this note (section 7's last item and five citations):
    clean, host 1560 plus every tools folder, hero 56.
  - Run 2 (`suite-q4a.txt`, its lines in the commit message), on the files as committed.
