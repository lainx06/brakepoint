# T-12b step 14f: block C2's scripts (NEXT 127 item 2; R403 item 2)

Engineering record, not published (R187). HEAD before this commit: `537390e` (step 14e); branch plant-2d; master
2ac2596. Nothing under `target/`, `checker/`, `checker8/` or `tools/loop/` changed. No QEMU and no SDP program ran here.

## The block (R403 item 2, Q-14c-2 (a))

One boot, built and run as block C was (R370, R372; the mutants by R402 item 2's route): rows **f7-person**
(reference with the F7 hog, `fixtures-t12b/f7-person.scn`), **qs-f0f2** and **qs-f1f2** (quit_after_speed on
`fixtures/f0.scn` and `fixtures/f1.scn`, `--fault F2 --at-tick 250`: R403 item 1 (c), the addendum's
`target:block-C2` rows). Each file is block C's with block C2's names (scratch `~/t12b-scratch/block-c2`, image
`t12bc2`, record `build-t12b-c2.txt` ending `build_t12b_c2=OK`, run folders `t12bc2-<UTC>`), changed only as listed:

| file | sha256 | from block C's | changes |
|---|---|---|---|
| `block-t12b-c2.sh` | 9a99aec7... | `block-t12b-c.sh` | names; header (rows, the one command); `uses` t12b-c2-run.sh d74699d5 |
| `t12b-c2-run.sh` | d74699d5 | `t12b-c-run.sh` | names; header |
| `build-t12b-c2.sh` | 6d687777 | `build-t12b-c.sh` | names; header; every step block C's |
| `t12b_c2_autorun.sh` | 37dae6ac | `t12b_c_autorun.sh` | the three rows; no cut row; after an F7 row's runner and simd sections, `out/hog.<L>.txt` as section `hog.<L>` (T-07's form, `docs/evidence/T-07/scratch/t07_rows.c:342-348`) |
| `try-t12b-c2.sh` | bfc794f1 | `try-t12b-c.sh` | names; header; part 5 (below); the variant's HOME split from its log path (note 1) |
| `step14f/guest_stand_in_c2.py` | b69c28c1 | `step14/guest_stand_in_c.py` | its runner writes every file the runner writes for its row (section on stdout, `simd.L.trace`, `hog.L.txt` for `--hog`), copied from made-up rows; no cut row |
| `c2_try_rows.py` | 9f1a0893 | new | `prep`: the three made-up rows; `judge`: each row through the readout's row path |

The block's full sha256 is `9a99aec782b1848d462edb5a60327bb0413b63bff28b29b9f0c3324e4fe2e48a`.

## The try

`bash --norc docs/evidence/T-12b/try-t12b-c2.sh > docs/evidence/T-12b/step14f/try-t12b-c2.txt 2>&1` (exit 0; record
of the build's own run copied to `step14f/try-build-t12b-c2.txt`, ending `trial=SAME` and `build_t12b_c2=OK`):
`try-t12b-c2: 114 of 114 tries gave the line they should`.
- Parts 1 to 4 as block C's with block C2's names: the build script whole with stand-ins for the SDP's programs, the
  run script's checks on its record, the policy and mkqnximage lines against build-t11b.sh's, the planted refusals,
  the owner's `~/t12b-scratch` unchanged, the block's `uses` line and timeout, and `tools/loop/run-block.sh
  --check-only` refusing the block only for not being in `_lead/APPROVED.txt`.
- Part 5, R403 item 2's check. `c2_try_rows.py prep` writes the three rows from the host's section printer (qs-f0f2
  and qs-f1f2 as `r404_cal.py` makes the host rows; f7-person on the committed fixture with step 13's F7 hog record
  and its late cycle). The autorun copy runs under dash with the stand-in as the runner.
  - Run 1: three rows rc=0; sections in the order `t12bc2_row runner.f7-person simd.f7-person hog.f7-person
    t12bc2_row runner.qs-f0f2 simd.qs-f0f2 t12bc2_row runner.qs-f1f2 simd.qs-f1f2`. `c2_try_rows.py judge` cuts each
    row as `readout_c.py`'s `row_text` does, then runs the row gate (checker8's `gate_row`), the rules, the timing
    gate and the witness (step 13's `host_judge`). All three are gated and judged: f7-person (sections runner, simd,
    hog) K1 and K2 INCONCLUSIVE, TG outside; qs-f0f2 and qs-f1f2 K4 FAIL. The witness test's excerpt reader reads the
    three live simd sections. `TRY_ROWS=PASS`.
  - Run 2: a planted copy without the autorun's hog lines (block C's form). The judge refuses f7-person with "the run
    has no section hog.f7-person". `TRY_ROWS=FAIL (f7-person refused)`, as wanted.
  - Run 3: qs-f1f2's runner exits 1, so `DONE rc=1`.
  
  These are made-up rows, not the guest's, and their verdicts are information only. What the guest prints is
  UNVERIFIED until the block runs. Whether the image builds and the mutants compile is UNVERIFIED until the owner's
  build.

## The owner's one command (after the lead lists the block in `_lead/APPROVED.txt`)

In the Ubuntu terminal app, SDP loaded, MAKEFLAGS unset, Docker Desktop quit, repository clean at this commit:

    bash docs/evidence/T-12b/build-t12b-c2.sh HEAD && tools/loop/run-block.sh docs/evidence/T-12b/block-t12b-c2.sh

## Notes for the lead

1. `host/a5-check.sh` item 4 flags block C's committed try, `docs/evidence/T-12b/try-t12b-c.sh:332`: a relative
   scratch path whose text holds the home-folder pattern (the variant's HOME folder is named `home`). The finding has
   been there since `e902f98`; the owner's A5 PASS at 15a9576 predates it. C2's copy splits that path into two
   variables, so its own files give no A5 item 4 finding. My A5 run in the sandbox (staged, before this commit):
   item 4 names only `try-t12b-c.sh`. The other two FAILs are the uncommitted index and the SDP item (no QNX_HOST in
   the sandbox).
2. The autorun keeps block C's row-header markers (`t12bc2_row <L>`, a name with a space, malformed for
   `host/evidence.py`). Block C2 has no cut row, and the try's judge reads every row with them present.
3. `c2_try_rows.py` refuses GIT_* names, so the try runs it under `env -i` with PATH, HOME, TMPDIR (a folder of the
   try's scratch) and LANG.

## Compactions, lists, tests

- Compactions this session: 1 (`step14f/compactions.txt`, the same one as step 14e's; none since).
- Lists (R388 item 2), `step14f/lists.txt`: only `host/a5-check.sh:76` takes the 12 files. The "read the call"
  listings are the same as step 14e's, each read. The six walkers that name folders key on `runs/` folders, serial
  logs, `ktrace/`, `deploy-manifest.txt`, `lab-` and `matrix-`; this commit adds none of them. Word search: 0 hits.
- Fast set first: `test_a5_check test_t12b_*`. The full suite: `docs/evidence/T-12b/suite-step14f.txt`.
- index_matches_tree: `docs/evidence/T-12b/index-step14f.txt`.
