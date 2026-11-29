# S-02 stop Q1d: E1's fix (e1_srv's attach order), before any build or run

Builder: Opus 5.5 / xhigh. Card `docs/tasks/S-02.md` with R299 (plan) and R308 (stop Q2, Q-Q2-1). Instruction: NEXT.md
number 46 (2026-11-28), step 4. Same session as E2q's record (`0f08f50`, `e2/e2q.md`), started from
`~/crashlab-resume.md`; compaction: none. Nothing at this stop ran qcc, mkqnximage, dumpifs or QEMU: the build and the
boot are the owner's steps (section 4). The one compile here used the SDP's `ntox86_64-gcc` in the sandbox, as a try
(section 3). The files of this stop are under `docs/evidence/S-02/`: `scratch/e1_srv.c` (the fix), and `q1d/` (its
diff, its check and the compile try). `locks/card` stays `T-04f` (R299 Q1).

## 1. What pins `e1_srv.c` or its binary (R308 Q-Q2-1 condition 2): nothing
Read in full at HEAD `0f08f50`, before the fix:
- **`q1/build-q1.sh`** (`2b573ea6...`, R307's):
  - It refuses unless its argument is HEAD and the tree is clean (lines 86-88).
  - It records each source and binary as built from the clone at HEAD: `filerec e1_srv_src`, `e1_srv_bin`, and the
    same for `e1_cli` (lines 297-301). It compares no hash of either with a fixed value.
  - It refuses an existing `~/s02-scratch/{clone,image-trial,trial-cmp,e1-bin,image-e1}`, `records/build-q1.txt` or
    `records/build-q1-logs` (lines 105-107). That is why the owner moves E1's folders first (section 4).
- **`q1/e1-run.sh`** (`baa7b821...`, unchanged since `88fa041`):
  - It reads the build record at the fixed path `~/s02-scratch/records/build-q1.txt` (line 16), and wants
    `build_q1=OK` and `trial=SAME` there (38-39).
  - It checks each image file against the record's own `file` line (48-52).
  - It holds no source or binary hash.
- **`scratch/e1_readout.py`** (unchanged since `88fa041`):
  - Its `--rev` is used only to check that the readout's own file is its blob there (lines 186-196).
  - It compares the guest's dumps of `e1_srv` and `e1_cli` with the build record's `e1_srv_bin` and `e1_cli_bin`
    lines (243-252).
  - It holds no source hash, no commit, and nothing of the first run's record.
- **`q1/block-q1.sh`** (`6c0cedc9...`): its `uses` line pins `e1-run.sh` `baa7b821...`, unchanged. Nothing of
  `e1_srv`.
- **The whole tree** (`git grep` at HEAD for `e1_srv`, for `e1_srv.c`'s SHA-256 prefix `c5dc30f840ce22a7` and for its
  blob prefix `03c7972d64b5`):
  - The hash appears only in `e1/records/build-q1.txt` (the first run's record), `q1-files.sha256` (stop Q1's hash
    list for its suite run) and `stop-q1.md` (a table).
  - No test, tool or script reads them: `git grep` for `q1-files` finds only `suite-q1a.txt`'s comment.
  - The owner's baseline (`tests/baseline/verdicts.json`) guards 19 files, none under `docs/evidence/S-02/`.

So no change to these scripts is needed, and this stop proposes none. One gap, not a pin: `e1_readout.py` does not
tie the build record's source hashes to a commit. The tie is `build-q1.sh`'s HEAD-and-clean checks and the record's
`commit=` line. Q-Q1d-2 proposes a read check for it.

## 2. The fix (`scratch/e1_srv.c`)
The whole diff (`q1d/e1_srv.diff`, made with `diff -u --label ... build/s02/q1d/e1_srv-88fa041.c
docs/evidence/S-02/scratch/e1_srv.c`, where the first file is `git cat-file blob
88fa041:docs/evidence/S-02/scratch/e1_srv.c`):

```diff
--- docs/evidence/S-02/scratch/e1_srv.c (88fa041)
+++ docs/evidence/S-02/scratch/e1_srv.c (stop Q1d)
@@ -454,14 +454,14 @@
     if (timer_create(CLOCK_MONOTONIC, &ev, &dev_timer) == -1) {
         return fail("timer_create (devctl)");
     }
-    ctp = dispatch_context_alloc(dpp);
-    if (ctp == NULL) {
-        return fail("dispatch_context_alloc");
-    }
     id = resmgr_attach(dpp, &rattr, E1_PATH, _FTYPE_ANY, 0, &connect_funcs, &io_funcs, &attr);
     if (id == -1) {
         return fail("resmgr_attach " E1_PATH);
     }
+    ctp = dispatch_context_alloc(dpp);
+    if (ctp == NULL) {
+        return fail("dispatch_context_alloc");
+    }
     memset(&its, 0, sizeof its);   /* a periodic 10 ms tick */
     its.it_value.tv_nsec = (long)E1_TICK_NS;
     its.it_interval.tv_nsec = (long)E1_TICK_NS;
```

- `e1_srv.c`: `c5dc30f840ce22a7...` (blob `03c7972d...`) at `88fa041` -> `593744b3205a1ccaf86d13b9d8670f37abdaa4ba20e5248bf0ddb83d0a3fb28d`
  (blob `cf556bbd593f63eb3254f5cfb0ea551de3a9f15e`). The edit was made with one exact-text replacement of those eight
  lines. It is byte for byte the draft this session first made by script (`cmp`, no output).
- **`q1d/fix-check.txt`** (`python3 -I -B docs/evidence/S-02/q1d/fix-check.py`, exit 0), `fix_check=PASS (11 checks)`:
  - `fix_check.move=PASS`: the new file is `old[1..456] + old[461..464] + old[457..460] + old[465..]`, 503 lines in
    each, and old lines 457 and 461 are the two calls. Nothing else changes.
  - `fix_check.unchanged=PASS` seven times. `e1_cli.c` (`e6ec4f20...`), `e1_autorun.sh` (`04f55414...`),
    `e1_readout.py` (`e88070d8...`), `e1-run.sh` (`baa7b821...`) and `block-q1.sh` (`6c0cedc9...`) are their `88fa041`
    blobs. `build-q1.sh` (`2b573ea6...`) and `plan.md` (`0121a025...`, E1's pass condition) are their HEAD blobs.
  - `fix_check.plant=PASS` three times: check 1 FAILs on the `88fa041` file itself (no move), on the move with one more
    changed character (`msg_max_size = 2049`), and on the four lines moved one line too far.
- **What it changes:** `dispatch_context_alloc()` now comes after `resmgr_attach()`, simd's order. simd calls
  `resmgr_attach` four times (`target/sim/simd.c:809-849`), then `pulse_attach` (851), then
  `dispatch_context_alloc` (860). The two `pulse_attach()` calls of `e1_srv.c` stay before `resmgr_attach()`, because
  condition 1 asks for the move only. The docs' EINVAL rule (R308) is about a `resmgr_attach()` or `message_attach()`
  after the allocation, which no longer happens. Whether the attach now succeeds is UNVERIFIED until a boot (section 6).

## 3. Compile try (`q1d/compile-try.sh`, `q1d/compile-try.txt`)
`bash --norc docs/evidence/S-02/q1d/compile-try.sh > docs/evidence/S-02/q1d/compile-try.txt` (exit 0),
`compile-try=PASS`:
- `e1_srv.c` (the fix), `e1_cli.c`, and `e1_srv.c` as committed at `88fa041` (from its blob) each compile and link
  with the SDP's `ntox86_64-gcc` 12.2.0 and `-std=gnu11 -O2 -g -Wall -Wextra -Werror` (exit 0 each). Each output is a
  PIE executable for `/usr/lib/ldqnx-64.so.2`. These are E1's build flags (`e1/records/build-q1.txt` line 27,
  `qcc_flags`) without qcc's `-Vgcc_ntox86_64` and the path map, and with no `-I`, as E1's build has none.
- As data, the calls in `main()` (the SDP's `ntox86_64-objdump -d --disassemble=main`, the call lines naming either
  function through the PLT):
  - the fixed binary calls `resmgr_attach@plt` at `0x1454` and then `dispatch_context_alloc@plt` at `0x146c`;
  - the `88fa041` binary calls `dispatch_context_alloc@plt` at `0x1433` and then `resmgr_attach@plt` at `0x1468`.

  This compiler keeps the source order in both.
- Not qcc, not the build, not a run. The record equals its first try (`build/s02/q1d/compile-try-try1.txt`, `cmp`).

## 4. The owner's steps (after the lead's ruling on this stop is committed)
In the Ubuntu terminal app (not VS Code's: R43), at the repository root, with a clean tree at HEAD, one command at a
time.

**Step M, the folder move (R308 condition 4).** Only E1's folders and record go into `~/s02-scratch-try3/`.
`~/s02-scratch/q2/` stays where it is (E2q's record is committed, `0f08f50`):
1. `mkdir ~/s02-scratch-try3`. It does not exist now: `ls -d ~/s02-scratch*` lists `~/s02-scratch`,
   `~/s02-scratch-try1` and `~/s02-scratch-try2` (this session).
2. `mv ~/s02-scratch/clone ~/s02-scratch/e1-bin ~/s02-scratch/image-e1 ~/s02-scratch/image-trial ~/s02-scratch/records ~/s02-scratch/runs ~/s02-scratch/trial-cmp ~/s02-scratch-try3/`
3. `ls ~/s02-scratch ~/s02-scratch-try3`. It should list `q2` under the first and the seven folders under the second.

**Step B, the fourth E1 build (no QEMU; R299 Q2):**
1. `. ~/qnx800/qnxsdp-env.sh`
2. `unset MAKEFLAGS` (qnxsdp-env.sh sets it, and the build refuses it: R301)
3. `bash docs/evidence/S-02/q1/build-q1.sh HEAD`

It writes only under `~/s02-scratch/`, and it refuses any folder of the first build that is still there. Its last line
should be `build-q1: done: trial=SAME; record ~/s02-scratch/records/build-q1.txt sha256 <hex>`, with `build_q1=OK` as
the record's last line. If it prints `build-q1: STOPPED: ...` or `trial=DIFFERS`, please send its last lines: the
block refuses that record.

**Step Q, the boot (QEMU):** `tools/loop/run-block.sh docs/evidence/S-02/q1/block-q1.sh`.
- The block is unchanged (`6c0cedc9...`, listed by R301), and so is its `uses` file `e1-run.sh` (`baa7b821...`); see
  Q-Q1d-4.
- The block declares 1800 s, so run-block refuses a start after about 23:09 New York time (R218: the timeout plus 60 s
  must end by 23:40).
- Expected: `e1-run: qemu_rc=0 stop_how=guest serial_sha256=<hex> serial_bytes=<n> done_lines=1`, then
  `== block-q1 summary: e1-run exit=0` and `run-block: block exit=0`.
- The word diff it prints should change only the run folder's prefix, in the same five paths as the first run's
  (`e1/readcheck.txt`).

**Then the builder**, in the sandbox:
1. The read checks of Q-Q1d-2.
2. `python3 -I -B docs/evidence/S-02/scratch/e1_readout.py --rev 88fa041 --run ~/s02-scratch/runs/e1-<UTC>`
   (Q-Q1d-1), into the re-run's folder (Q-Q1d-3).
3. The re-run's records, made as `e1/records.py` made the first run's.

## 5. What the re-run will and will not be (R308 condition 3)
- The first run stays E1's first run (`c8fda98`, `e1/`), kept and named in the report. It is the red:
  `e1_srv: resmgr_attach /dev/e1 failed: Invalid argument`.
- The re-run is the green only if its serial log shows `e1_srv: attached /dev/e1` and the cases run. E1's verdict is
  then the readout's, by the unchanged pass condition (R299). A different fault is a new finding, not a green.
- Only `e1_srv.c` changes. E1's pass condition (plan.md section 3), `e1_readout.py`, `e1-run.sh`, `block-q1.sh`,
  `e1_cli.c` and `e1_autorun.sh` are their `88fa041` blobs, and `build-q1.sh` is HEAD's (`q1d/fix-check.txt`).

## 6. UNVERIFIED (not run in the sandbox: no SDP licence, no QEMU)
- That `resmgr_attach()` now succeeds in the image. This is the docs' reading (R308); only a boot can show it.
- That the cases behave as designed past the attach. The code after `resmgr_attach()` is unchanged, but no case has
  run with either binary.
- That a fourth build's trial gives `trial=SAME`, as the third did (R304's guards, the same script).
- That qcc compiles the fix as the try's gcc did. The owner's build uses qcc with `-Vgcc_ntox86_64` and the path map.

## 7. Changes after a first check or try (A1)
- `q1d/fix-check.py`: after its first try (`build/s02/q1d/fix-check-try1.txt`, `fix_check=PASS (11 checks)`), its
  display of the new file's lines starts at line 457, not 460, so that `resmgr_attach()` itself is shown above the
  moved lines. Only display changed: the record differs from the try only in the script's hash and three added
  display lines (`diff`).
- `q1d/compile-try.sh` and `scratch/e1_srv.c`: unchanged since their first try or check.

## 8. Questions for the lead
- **Q-Q1d-1 The readout's `--rev`.** Recommended: `88fa041`, where `e1_readout.py`'s blob is the one R308 names
  (unchanged since). Or the ruling's commit, which holds the same blob.
- **Q-Q1d-2 Read checks before the re-run's readout.** These are stricter and change no script. Recommended, each
  written into the re-run's evidence:
  - E1's first read checks again: the owner's build-record SHA-256, the block's log, the QEMU word diff, and R307's
    `Checksums` check.
  - A tie of the sources to commits. The build record's `e1_srv_src` SHA-256 is `593744b3...` (the fix's blob at this
    stop's commit). Its `e1_cli_src` (`e6ec4f20...`) and `e1_autorun_src` (`04f55414...`) are `88fa041`'s.
  - Anything else stops the card, as R307's check does.
- **Q-Q1d-3 Where the re-run's record goes.** Recommended: `docs/evidence/S-02/e1/run2/` (readcheck, readout, records
  and note), with the first run's files under `e1/` left as they are. `results.md` names both runs.
- **Q-Q1d-4 The block.** Nothing in `block-q1.sh` or `e1-run.sh` changes, so its listing by R301 (`6c0cedc9...`)
  should still hold. Please confirm that it is still in `_lead/APPROVED.txt`: the builder can't read the mirror.

## 9. Suite
- Before `0f08f50` (E2q's record): `make host-test` 1560 tests PASS plus the tools folders P-01 56, P-01b 35, P-01c
  31, S-02 39, SP-01 62, T-01f 3, T-04b 42, T-04d 7, T-04f 4, 0 skipped, exit 0. Then `make hero-test` 56 PASS, exit
  0 (`suite-e2q.txt`). 0 kernel fault lines.
- Before this note's commit: `suite-q1d.txt` (its lines are in the commit message).
