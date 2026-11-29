# S-02 E1, run 2: the record after the attach-order fix (NEXT 47, R309)

Builder: Opus 5.5 / xhigh, a fresh session started from `~/crashlab-resume.md` (compaction: none). Instruction:
NEXT.md number 47 (SHA-256 `c7f3961695d7a3edd9f7058d38dc0c1a1187b030ed4abddd64aa7e8f8b02ffe4`), at HEAD `46591ec`
(R309). Every file named below without a folder is under `docs/evidence/S-02/e1/run2/`. Nothing was built and no QEMU
ran in this session. The build and the boot are the owner's; this session read their records in the sandbox.

**E1 = PASS** (R299's pass condition, unchanged): every case (a) to (g) gave the expected client result and server
record, in emulation, under the assumptions in section 4. The first run (`c8fda98`, `e1/`) stays E1's first run: the
red. This run is the green that R308 condition 3 asks for. Its serial log shows `e1_srv: attached /dev/e1` (excerpt
line 6205), and every case ran.

## 1. The owner's outputs (as the owner sent them to the lead; quoted from NEXT 47)
The owner ran these outside the sandbox, in the Ubuntu terminal. This session did not run them.
- **Step M:** E1's seven folders (`clone`, `e1-bin`, `image-e1`, `image-trial`, `records`, `runs`, `trial-cmp`) were
  moved into `~/s02-scratch-try3/`. `~/s02-scratch` then held only `q2`.
- **Step B:** `bash docs/evidence/S-02/q1/build-q1.sh HEAD` printed:
  - `clone at 46591ec40733`;
  - `trial=SAME (listing same, image lines ok, files same, build.date ok, build files same)`;
  - step 4 `qcc e1_srv, e1_cli`;
  - `done: trial=SAME; record ~/s02-scratch/records/build-q1.txt sha256 ff671f606132ac2692976337ddfc645a8765a1d0efe9ae7c67a9952750fee0f1`.

  The record holds the `trial=SAME` and `build_q1=OK` lines.
- **Step Q:** `run-block: block exit=0`, run-time check PASS (execs checked 127), log
  `build/run-block/6c0cedc9f9754da31637271eef89ac91b4fbd69600ce91f50d82882dc7e9ed3f-20261129T171737Z.log`. e1-run
  printed `qemu_rc=0 stop_how=guest serial_sha256=cfd975f1b607520f34b542fc090ffbb20536d72a116ebec230258719ef068b56 serial_bytes=313392 done_lines=1`.
  The run folder is `~/s02-scratch/runs/e1-20261129T171737Z`.

The build record says the build ran from `2026-11-29T17:16:54Z` to `17:17:08Z` at `46591ec4...` (R309's commit,
12:16:06 local, 17:16:06Z), with `build-q1.sh` `2b573ea6...` (`records/build-q1.txt` lines 1-3 and the last two). The
run record says the boot ran from `17:17:37Z` to `17:18:03Z` at the same HEAD, with `e1-run.sh` `baa7b821...`
(`records/run.txt`).

**The first run's folders, kept:** `~/s02-scratch-try3/` holds the first run's seven folders, as the owner moved
them. They are not deleted and not used here. Two of their files equal their committed copies
(`readcheck.kept=PASS` twice, below): `~/s02-scratch-try3/records/build-q1.txt` (`50f2f7f1...`, the first run's
build record) and `~/s02-scratch-try3/runs/e1-20261128T221125Z/run.txt`. `~/s02-scratch-try1` and `-try2` stay as
before (`e1/e1.md` section 5).

## 2. Read checks (R309 Q-Q1d-2; NEXT 47 step 1)
Command: `python3 -I -B docs/evidence/S-02/e1/run2/readcheck.py > docs/evidence/S-02/e1/run2/readcheck.txt` (exit 0).
The record holds every command it ran with its output, and the SHA-256 and size of each of its 12 inputs. It ends
`readcheck=PASS (22 checks)`. The script is `e1/readcheck.py` with this run's values. Sections 0, 4 and 5, and the
`log_execs` and `run_build` checks, are added: each is stricter, and each is shown able to fail in its seed try
(below).
- **E1's first read checks again:**
  - `readcheck.build=PASS`: the build record's SHA-256 is `ff671f60...0f1`, the owner's.
  - `readcheck.log=PASS` twice: the block's log has one `run-block: block exit=0` line and one
    `run-block: run-time check: PASS (...)` line. `readcheck.log_execs=PASS`: that line holds
    `(execs checked: 127;`, the owner's count. `readcheck.e1run=PASS`: the e1-run line has the owner's five values.
  - `readcheck.worddiff_file=PASS`: the word diff in the log is byte for byte the run folder's `qemu-word-diff.txt`.
    `readcheck.qemu_line=PASS`: `qemu-line.txt` is `run.txt`'s one `qemu_line=` value.
  - `readcheck.worddiff=PASS`: the lab's QEMU line (`ref-qemu.txt`) and this run's have 32 words each. Exactly 5
    differ, the words after `-drive`, `-kernel`, `-pidfile`, `-serial` and `-monitor`. Each differs only by the run
    folder's prefix, `build/run/lab-20261119T173829Z/` -> `~/s02-scratch/runs/e1-20261129T171737Z/`. As data: no
    `sleep=` and no `-icount` in this run's line.
  - `readcheck.run_build=PASS`: `run.txt`'s `build_record_sha256` is the owner's.
- **The owner's step B lines, as the record holds them:** `readcheck.build_commit=PASS` (one `commit=46591ec4...`
  line), `readcheck.build_trial=PASS` (one `trial=` line, `trial=SAME`), `readcheck.build_last=PASS` (last line
  `build_q1=OK`).
- **R307's `Checksums` check:**
  - `readcheck.checksums_record=PASS`: the build record's line is
    `trial_ifs_checksums clone=[] trial=[] (data, not decisive: they sum the image's bytes)`.
  - `readcheck.checksums_clone`, `_trial` and `_e1=PASS`: `grep -c '^Checksums:'` printed `0` for each of
    `~/s02-scratch/records/build-q1-logs/dumpifs-list-{clone,trial,e1}.txt` (existence and size checked first).
  - As data, not decisive: each raw listing equals the copy `build-q1.sh`'s `nock()` made of it
    (`~/s02-scratch/trial-cmp/list-<n>.txt`, `cmp` exit 0), so the `Checksums:` exclusion left out nothing in this
    run either.
- **The tie of the sources to commits:**
  - `readcheck.tie_e1_srv_src=PASS`: the record's `e1_srv_src` (`clone/docs/evidence/S-02/scratch/e1_srv.c`,
    `593744b3205a1ccaf86d13b9d8670f37abdaa4ba20e5248bf0ddb83d0a3fb28d`, 17836 bytes) is the blob of that file at
    `88626ae` (`cf556bbd...`, the fix R309 approved), the same blob as at the record's commit `46591ec`.
  - `readcheck.tie_e1_cli_src=PASS` and `readcheck.tie_e1_autorun_src=PASS`: `e1_cli.c` (`e6ec4f20...`, 12826 bytes)
    and `e1_autorun.sh` (`04f55414...`, 2045 bytes) are the blobs at `88fa041`, the same at `46591ec`.
  - As data: `e1_srv.c` at `88fa041` (`c5dc30f8...`) differs from `88626ae`'s. This record's `e1_srv_bin` is
    `184c99dc...` (58536 bytes). Its `e1_cli_bin` is `3fe0657f...` (38200 bytes), the first run's `e1_cli_bin`: the
    same source and flags gave the same bytes.
- **Seed try:** `python3 -I -B docs/evidence/S-02/e1/run2/readcheck-seed.py > docs/evidence/S-02/e1/run2/readcheck-seed.txt`
  (exit 0) ends `seed=PASS (14 cases)`. S0 changes nothing and gets `readcheck=PASS`. S1-S13 each change one
  expected value, or point the script at a planted copy of the build record under `build/s02/e1run2/seed/` (never
  the owner's file). Each gets `readcheck=FAIL`, with exactly the named checks failing:
  - every tie part: the commit (S1), the SHA-256 (S2), the size (S3), the path (S13), and the blob at the record's
    commit (S5);
  - `build` and `run_build` (S4), `build_commit` (S5, S12), `log_execs` (S6), `e1run` (S7), `worddiff` (S8), `kept`
    (S9), `build_trial` (S10), `build_last` (S11).
- **Try:** both scripts ran once into `build/s02/e1run2/` first (`readcheck-try1.txt`, `readcheck-seed-try1.txt`; the
  try's planted files were moved to `build/s02/e1run2/seed-try1/`). Each record equals its try (`cmp`, no output).

## 3. The readout (NEXT 47 step 2)
Command: `python3 -I -B docs/evidence/S-02/scratch/e1_readout.py --rev 88fa041 --run ~/s02-scratch/runs/e1-20261129T171737Z > docs/evidence/S-02/e1/run2/readout.txt`
(exit 0). The readout was first run into `build/s02/e1run2/readout-first.txt`, and the record equals it (`cmp`).
`readout.txt`:
- `e1: rev=88fa0416... script_sha256=e88070d8... script_at_rev=same`: this is the readout committed at `88fa041`
  (2026-11-27 15:18 local), the blob R308 names (R309 Q-Q1d-1). R299's ruling commit `1ae93cd` is an ancestor of
  `88fa041` (`git merge-base --is-ancestor`, exit 0), so the pass condition and the readout both came before this run
  (A1).
- `E1.inputs=PASS serial.log, image and binaries are the records'`. The guest's od dumps of `e1_srv` (58536 bytes,
  `184c99dc...`) and `e1_cli` (38200 bytes, `3fe0657f...`) are the build record's binaries.
- `e1: e1_srv rc=0 e1_cli rc=0; e1_run: ... e1_srv stderr: e1_srv: attached /dev/e1`;
  `e1_srv W=47 D=2 eagain=1 end=client; e1_cli lines=61`.
- `E1.a=PASS victim ret=-1 errno=EINTR; W(96) unblocked; the other write: W(64) at its due tick, client ret=64; pending_after_other=0`
- `E1.b=PASS child signaled:9; W(97) unblocked; pending_after_kill=0`
- `E1.c=PASS pending_before_33rd=32; 33rd ret=-1 errno=EAGAIN; W records of 160 bytes: none; eagain=1; after a slot freed: ret=5; the 32 writes returned their sizes, replied at their due ticks`
- `E1.d=PASS each returned its own size; each replied at its due tick; 14 pair(s) replied out of accept order`
  (accept order by size 8..15, reply ticks `[9, 2, 6, 1, 8, 3, 8, 5]`).
- `E1.e=PASS client out=['1007', '2007']; server out=[1007, 2007]; reply_ns - recv_ns = [4618627, 1509208] ns`
- `E1.f=PASS clients: ['-1/EIO', '-1/EIO']; W outcomes ['end', 'end']; end=client`
- `E1.g=PASS ret=65; W(65) at its own due tick (accept + 40); accepted after the killed write was resolved`
- `E1=PASS`

**What the serial log shows** (`records/serial-excerpt.txt`: every line outside the two od dumps, made by
`records.py`; the log has no `=== CRASHLAB KDUMP` block, `grep -c` 0):
- line 6086 `=== CRASHLAB BEGIN e1_srv`, then the server's 47 `W` records, 2 `D` records and its `SUMMARY ticks=246
  writes=47 devctls=2 eagain=1 w_dropped=0 d_dropped=0 pending_at_end=2 end=client` (6087-6137);
- 6140 `E1CLI wait device=/dev/e1 result=ok elapsed_ms=8`, then each case's client lines (6141-6200);
- 6205 `e1_srv stderr: e1_srv: attached /dev/e1`, and 6207 `=== CRASHLAB DONE rc=0`.

This is R308 condition 3's green. Against the first run, only `e1_srv.c` changed (the move R309 approved; section 2's
ties). The first run's line was `e1_srv: resmgr_attach /dev/e1 failed: Invalid argument`; this run's is
`e1_srv: attached /dev/e1`. So the attach-order reading of R308 is now shown by a run, in this image. Red and green
each come from a clean build: `build-q1.sh` makes a new `git clone --no-hardlinks` at HEAD and refuses any output
folder that already exists (stop-q1d.md section 1). The red's build was at `bf800d2` with `88fa041`'s `e1_srv.c`; the
green's at `46591ec` with `88626ae`'s.

The data line `Memory fault (core dumped)` after `---> Starting sshd` (excerpt line 21) is the lab images' boot line
that `e1/e1.md` section 4 found in all 134 committed serial logs. It is not counted here.

## 4. The verdict, its scope and assumptions
- **E1 = PASS**, by the pass condition approved in R299 (plan.md section 3, E1), unchanged, as `e1_readout.py` at
  `88fa041` reads it.
- **Scope:** one boot of E1's scratch image (`~/s02-scratch/runs/e1-20261129T171737Z`), built by the owner's fourth
  step B at `46591ec` from `e1_srv.c` at `88626ae` and `e1_cli.c` and `e1_autorun.sh` at `88fa041`. It shows these
  behaviours of a scratch resource manager on QNX 8.0:
  - per-write deferred replies, from a fixed table, came out of accept order, and each returned its own write's size
    (d);
  - a client signalled while REPLY-blocked got -1/`EINTR`, and the other pending reply was unchanged (a);
  - a client killed while its reply was pending was recorded `unblocked`, and its slot was freed (b);
  - the 33rd pending write got `EAGAIN` and was not recorded, and a later write was accepted (c);
  - two deferred `devctl` replies each carried their own request's data, 4.618627 ms and 1.509208 ms after receipt by
    the server's clock (e);
  - two writes still pending when the server ended got -1/`EIO` (f);
  - a new client's write after (b) was answered on its own schedule (g).
  These are the statements of D6.2 (`docs/spec-v1.md:1339`, `1353-1354`) and D9.5 (`docs/spec-v1.md:1966`, `1978`)
  that the pass condition tests.
- **Not tested by E1:**
  - `EBADF` (a pending write whose client closes the descriptor) is in D6.2's list but is not one of E1's cases (a) to
    (g).
  - The `lost` outcome (`ESRCH`) did not occur: case (b) gave `unblocked`, which the pass condition accepts.
  - Whether `e1_srv`'s deferral rules match the lab's simd: E1 tests the mechanism in scratch code, not simd.
  - Any timing beyond this one boot. Case (e)'s 4.618627 ms is one sample, 0.38 ms under the 5 ms limit, from a 4 ms
    deferral (`due_ns - recv_ns`, excerpt line 6135), in emulation.
- **Assumptions:**
  - in emulation: QEMU 8.2.2, `-accel tcg -cpu max -smp 2 -m 1G`, the lab's QEMU line with the run folder's paths
    (`records/run.txt`);
  - the `none` profile (no policy);
  - `e1_srv` and `e1_cli` run as root (plan.md section 3);
  - the SDP's qcc with gcc 12.2.0 and the lab's flags (`records/build-q1.txt`);
  - the server's clock is `CLOCK_MONOTONIC`, read by `e1_srv` itself, and its tick is 10 ms (`E1SRV start
    tick_ns=10000000`).

## 5. Files
| File | What it is |
|---|---|
| `e1-run2.md` | this note |
| `readcheck.py`, `readcheck.txt` | step 1's read checks and their record (22 checks) |
| `readcheck-seed.py`, `readcheck-seed.txt` | the seed try of the read checks and its record (14 cases) |
| `readout.txt` | E1's readout record, at `--rev 88fa041` |
| `records.py`, `records.txt` | the copy of the records and the serial excerpt, and its record (each copy's SHA-256) |
| `records/run.txt`, `qemu-line.txt`, `ref-qemu.txt`, `qemu-word-diff.txt` | the run folder's records, byte for byte |
| `records/build-q1.txt` | the owner's fourth build record (`ff671f60...`) |
| `records/run-block.log`, `records/run-block-guard.txt` | the block's log and execguard's line, byte for byte |
| `records/serial-excerpt.txt` | the serial log's lines outside the od dumps (the log itself is not committed) |

`records.py` is `e1/records.py` (`84aab8f6...`) made by 11 exact replacements (each found once). They change only
its docstring, this run's folder, the block log's time, the output folder and the script's own path (`diff`, 7 hunks).
No serial log, image or binary is committed (card scope 3). Their SHA-256 and sizes are in `records/run.txt` and
`records/build-q1.txt`.
