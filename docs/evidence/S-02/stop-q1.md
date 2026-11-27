# S-02 stop Q1: E7's verdict; E1's code, the owner's build and the block

Builder: Opus 5.5 / xhigh. Card `docs/tasks/S-02.md` with R299 (plan) and R300 (stop H). Instruction: NEXT.md number 41
(2026-11-27). Same session as stop H; compaction: none. Every file of this stop is under `docs/evidence/S-02/`;
`locks/card` stays `T-04f` (R299 Q1). Nothing at this stop built a QNX program, made an image or ran QEMU: those are
the owner's steps below. E1's package was drafted by a fork of this session (same model) under `build/`, read here,
and moved into place unchanged except `q1/build-q1.sh` (section 4).

## 1. E7: PASS (the record, R300 Q-H3)
- Record `e7/join.txt` (commit `5c01e8b`): `python3 -I -B docs/evidence/S-02/scratch/e7_join.py --rev d2e41d9`, the
  readout committed at `d2e41d9` (`script_at_rev=same`, SHA-256 `64797be5...9288`), on the owner's decode at stop H
  (`build/ktrace/lab-20261119T173829Z/decode.txt` dated 2026-11-27 14:40:20 local time, after `811a941` at 12:37:08).
  `E7.inputs=PASS`; `E7.join=PASS the send is in cycle 312 and the reply in cycle 320, as the LOG line records`; `E7=PASS`.
  The chosen line by the approved rule is `LOG 312 34 replied 320` (L = 8): send in tick 312, receive in tick 312
  (data), reply in tick 320, distance 8, the recorded delay. The same join of all 8 LOG lines of the row is printed as
  data: every send and receive in its LOG line's tick, every reply in its done_tick.
- `e7/compare.txt`: the new decode.txt equals T-04d's (`e7/precommit-decode.txt`) byte for byte (`diff` exit 0, both
  1375 bytes, SHA-256 `66be0ade...90a6`); the C7 text is 20114446 bytes, SHA-256 `b28c0a89...1c37`, in both.
- The earlier run on T-04d's stale decode stays `e7/precommit-run.txt`, NOT A RECORD; the report names it under
  mistakes (R300).
- In emulation, under these assumptions: the cycle marks and the kernel's timestamps come from one QEMU TCG run
  (T-04d's, 2 CPUs); "tick k" is the interval between cycle marks k and k+1 by the boundary rule committed in
  `e7_join.py`; the marks' thread is inferred by `host/ktrace.py`'s rule (the thread last seen running on the CPU).

## 2. The E1 package (commit `88fa041`, before any build or run)
| File | SHA-256 | What it is |
|---|---|---|
| `scratch/e1_srv.c` | `c5dc30f840ce22a7...` | E1's scratch resource manager on /dev/e1 |
| `scratch/e1_cli.c` | `e6ec4f2005c2ed43...` | E1's client: cases a-g, one E1CLI line per result |
| `scratch/e1_autorun.sh` | `04f554143177dff2...` | what E1's image runs at boot, in place of the lab's autorun |
| `scratch/e1_readout.py` | `e88070d843dd1b4e...` | E1's readout (`--rev`, `--run`) |
| `q1/build-q1.sh` | `76a418997e944973...` | the owner's build: clone, lab build, unchanged-image trial, qcc, E1's image (no QEMU) |
| `q1/e1-run.sh` | `baa7b821b4447b1a...` | the block's `uses` file: one boot of E1's image |
| `q1/block-q1.sh` | `6c0cedc9f9754da31637271eef89ac91b4fbd69600ce91f50d82882dc7e9ed3f` | the block for run-block.sh |
| `q1/blockcheck.txt` | `38b7acf225cb19c7...` | blockcheck's output on the block (empty approval list) |
| `q1/readout-trials.txt` | `ff5624da18977321...` | the readout's tries on synthetic folders (TRIAL) |

- **The profile is `none`**: the Makefile's default (`Makefile:92-93`), built with `--secpol=no --policy=none`
  (`Makefile:135-144`): no policy, no fixtures, and E1 runs as root (plan section 3, E1). Its own autorun stops after
  the binary dumps, so E1's image replaces `stage/autorun.sh` with `scratch/e1_autorun.sh`.
- **How E1's image gets its files**: `make image` stages `stage/bin/*` and `stage/autorun.sh` and writes
  `local/snippets/data_files.custom` (`Makefile:485-511`); `target/image/post_start.custom:1` runs
  `/data/crashlab/autorun.sh` at the end of boot. `build-q1.sh` step 5 copies the clone's `build/image`, removes
  `output/`, adds `e1_srv` and `e1_cli` to `stage/bin/` with two `data_files.custom` lines, puts `e1_autorun.sh` in as
  `stage/autorun.sh`, and reruns mkqnximage with the manifest's `mkqnximage_cmd` arguments, read and checked word by
  word (the manifest's form is `Makefile:537`).
- **E1's server** (`e1_srv.c`, on `/dev/e1`, a 10 ms tick, records kept in memory and printed after the run): every
  write is deferred with `_RESMGR_NOREPLY` and a delay chosen by its size: 1-63 bytes by the table 9, 2, 6, 1, 8, 3,
  7, 4 ticks (size mod 8), so replies come out of accept order (case d); 64-95 bytes 40 ticks (case a's other write,
  case g); 96-127 bytes 300 ticks (cases a and b); 128-191 bytes 150 ticks (case c's 32 writes); 192-256 never due
  (case f). 32 writes pending at most, then `EAGAIN`, not recorded; `EINTR` on an unblock request; `EBADF` to waiting
  writes on a close; `EIO` to writes still waiting at the end; `replied` or `lost` at the due tick. A `devctl`
  (`DCMD_E1_ECHO`) is deferred 4 ms (odd input) or 1 ms (even) by a one-shot timer on the server's clock and replied
  with its own input's answer (case e). Channel flags as simd's (fixed priority, unblock, disconnect).
- **E1's client** (`e1_cli.c`): waits for `/dev/e1` (bounded), then cases d, e, c, a, b, g, f, one `E1CLI` line per
  result; every write has a distinct size; children for a, b, f and g; every wait bounded (6 s).
- **The readout** (`e1_readout.py --rev <commit> --run <run folder>`): refuses unless its own file is the blob at
  `--rev`; checks the run folder's serial log, image and binaries against the run and build records; one line per case
  a-g and one `E1=` line, by the approved pass condition (plan section 3, E1), unchanged.
- **Tries** (`q1/readout-trials.txt`, every line marked TRIAL, on SYNTHETIC run folders made by an uncommitted
  generator in `build/s02/q1/trial/`, its SHA-256 and the inputs' in the file's header): synthetic pass `E1=PASS`;
  cut before case g `E1=INCONCLUSIVE` (every case "the run did not complete"); a planted fault (case a's victim gets
  `EIO`) `E1.a=FAIL ... breaks D6.2: EINTR carried unchanged`, `E1=FAIL`.
- **blockcheck** (`q1/blockcheck.txt`, with an empty approval list): every check `ok` but check 1, the approval
  (`REFUSED: sha256 6c0cedc9... is not listed in _lead/APPROVED.txt`, as expected before the lead lists it); the
  block runs only `docs/evidence/S-02/q1/e1-run.sh`, declared with its SHA-256; 6 run forms checked, 0 deferred, no
  icount value.
- **Syntax only**: both C files pass `ntox86_64-gcc -fsyntax-only -std=gnu11 -O2 -Wall -Wextra -Werror` (the SDP's gcc
  12.2.0 runs without the licence); this is not the build (the fork, this session; no record file).

## 3. The owner's steps
**Step B, the build (no QEMU; R299 Q2).** In the Ubuntu terminal app (not VS Code's: R43), at the repository root,
with a clean tree at HEAD (this note's commit or a later ruling commit), one command at a time:
1. `. ~/qnx800/qnxsdp-env.sh`
2. `bash docs/evidence/S-02/q1/build-q1.sh HEAD`
It refuses if any of `~/s02-scratch/{clone,image-trial,trial-cmp,e1-bin,image-e1}` or its record exists, if a GIT_*
or make variable is set, or if the tree is not clean at HEAD; it needs 10 GiB free (it uses under 2 GB: a clone of
about 260 MB and three image folders of about 175 MB each). Its steps: (1) `git clone` of this repository at HEAD into
`~/s02-scratch/clone`; (2) the lab's own `make target` and `make image PROFILE=none` there, with the SDP's make under
`env -i` plus the SDP's variables; (3) **the unchanged-image trial**: mkqnximage again on an unchanged copy of the
clone's image folder, then `trial=SAME` only if the `dumpifs -V -` listings, the SHA-256 of every file `dumpifs -x`
extracts, and every `output/build/` file but `build.date` are equal (the image bytes are recorded as data); (4) qcc of
`e1_srv.c` and `e1_cli.c` with the clone manifest's `qcc_flags`; (5) E1's scratch image. Its record is
`~/s02-scratch/records/build-q1.txt` (every command line with its environment's name, every input's and output's
SHA-256 and size, the tool versions, `trial=SAME|DIFFERS`, and `build_q1=OK` last), with each step's output in
`~/s02-scratch/records/build-q1-logs/`. If it prints `trial=DIFFERS` or stops, please send its last lines: the block
refuses to boot an untrusted image.

**Step Q, the boot (QEMU), after the lead lists `q1/block-q1.sh`'s SHA-256 (`6c0cedc9f9754da31637271eef89ac91b4fbd69600ce91f50d82882dc7e9ed3f`) in `_lead/APPROVED.txt`:**
`tools/loop/run-block.sh docs/evidence/S-02/q1/block-q1.sh` (run-block's timeout check: the block declares 1800 s).
It checks the build record (`build_q1=OK`, `trial=SAME`, the three image files' hashes), the QEMU binary against
`locks/host-tools.lock`, `locks/accel` = `tcg`, no other QEMU, 5 GiB free and 3 GiB of memory; makes
`~/s02-scratch/runs/e1-<UTC>` (refused if it exists) with copies of the image files; prints the word diff of its QEMU
line against the lab's (`docs/evidence/T-04d/runs/lab-20261119T173829Z/commands.txt` line 3; R223); boots once under
`timeout --kill-after=10 1200`; and stops QEMU by the guest's power-off after DONE, then the monitor's `quit`, then a
kill of the pid in its pidfile. The only expected differences in the word diff are the run folder's prefix in the
`-drive`, `-kernel`, `-pidfile`, `-serial` and `-monitor` paths (not produced yet: UNVERIFIED until the run).

**Then the builder**, in the sandbox: `python3 -I -B docs/evidence/S-02/scratch/e1_readout.py --rev 88fa041 --run
~/s02-scratch/runs/e1-<UTC>` into `e1/readout.txt`, and copies of the run's `run.txt`, `qemu-line.txt`,
`qemu-word-diff.txt` and the build record into `e1/records/` (no serial log, image or binary: card scope 3; their
hashes and sizes are in those records).

## 4. Changes after a first check or try (A1)
- `e1_srv.c`: `#include <devctl.h>` added after the first `-fsyntax-only` check failed on `__DIOTF` (the fork).
- `q1/build-q1.sh` (mine, before any run): it no longer passes the caller's `MAKEFLAGS` to the lab's makes and refuses
  to start when `MAKEFLAGS`, `MFLAGS`, `GNUMAKEFLAGS`, `MAKELEVEL` or `MAKEFILES` is set (each make runs under
  `env -i`; T-01d: the SDP's make 4.4.1 reads a `MAKEFLAGS` `-f` file from the environment). Stricter.
- No other file changed after its first check or try (the fork's list: `e1_cli.c`'s fork order and `build-q1.sh`'s
  environment records and two line citations were fixed before their first check).

## 5. UNVERIFIED (not run in the sandbox: no SDP licence, no QEMU, a read-only home folder)
- The whole of `build-q1.sh` but `bash -n` and a try of its manifest-reading lines (which accept the current
  manifest form and refuse planted words); the qcc build, mkqnximage and dumpifs (`dumpifs` printed "license check
  failed" here); whether `make target` and `make image` run cleanly under `env -i` with only the SDP's variables; the
  forms of `dumpifs -V -` and `-x` output; whether a rebuild of an unchanged copy gives equal `output/build/` files
  (the trial decides that).
- `e1-run.sh` and the boot; the QEMU word diff.
- QNX behaviour the pass condition will judge, not assumed: that a SIGKILLed REPLY-blocked writer reaches the server as
  an unblock before its close (the lab's L3 row recorded `unblocked`; a `closed` outcome FAILs case b), and that a
  4 ms one-shot timer under TCG replies within case e's 5 ms (if not, that is a finding about D9.5's "just under 5 ms",
  `docs/spec-v1.md:1966`).
- That `pidin`, `od`, `wc`, `shutdown`, `wait` and `/dev/shmem` behave in the `none` image as the lab's autorun uses
  them in other profiles.

## 6. Questions for the lead
- **Q-Q1-1 E1's delays** (section 2): the table, the 4 ms and 1 ms devctl deferrals and the client's 6 s bound were
  chosen by the fork for the cases, not by the spec. Recommended: accept them as the experiment's fixed design (they are
  in the committed code before any run); D9.5's "just under 5 ms" is read as 4 ms.
- **Q-Q1-2 Who runs the block.** Recommended: the owner, as R299 Q2 and plan section 4 say; CLAUDE.md (R219) would also
  let a listed block run as one unsandboxed `run-block.sh` command through the permission prompt.

## 7. Suite
- Before `5c01e8b` (E7) and `88fa041` (the package): `make host-test` 1560 tests PASS plus the tools folders P-01 56,
  P-01b 35, P-01c 31, S-02 39, SP-01 62, T-01f 3, T-04b 42, T-04d 7, T-04f 4, 0 skipped, exit 0; then `make hero-test`
  56 PASS, exit 0 (`suite-e7.txt`, `suite-q1a.txt`).
- Before this note's commit: `suite-q1b.txt` (its lines are in the commit message).
