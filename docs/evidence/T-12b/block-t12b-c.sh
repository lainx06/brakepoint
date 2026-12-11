#!/bin/bash
# block: T-12b block C, the calibration rows on QNX (throwaway, not product code; R392 item 3, R394 item 14, R396 item
# 4, R401 items 1 and 2, R370, R372; docs/evidence/T-12b/plan.md sections 4 and 7, "Block C"). Run from the repository
# root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables) with Docker Desktop
# quit, by tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt, after the owner's
# build of the scratch image: `bash docs/evidence/T-12b/build-t12b-c.sh HEAD` (SDP loaded, MAKEFLAGS unset), then,
# alone, `tools/loop/run-block.sh docs/evidence/T-12b/block-t12b-c.sh` (it needs no SDP). It boots the scratch image
# t12bc made by docs/evidence/T-12b/build-t12b-c.sh once (two virtual CPUs, 1 GiB, TCG, the enforcing lab policy, no
# kernel trace), through docs/evidence/T-12b/t12b-c-run.sh, which checks the image against the build record and refuses
# a record that is not build_t12b_c=OK with trial=SAME. The image's autorun (docs/evidence/T-12b/t12b_c_autorun.sh)
# runs, each with the runner directly: ss-f0, ss-f1, ss-f2 (standstill on fixtures/f0, f1, f2, f2 with F2 at tick
# 250), qs-f0, qs-f1, qs-f2, qs-f3 (quit_after_speed, f2 with F2 and f3 with F3 at tick 250), qs-2d (quit_after_speed,
# fixtures-t12b/qs-2d.scn), lb-d0, lb-d30, lb-d60, lb-d100 (logblock on fixtures-t12b/lb-d*.scn), c7-whole (logblock,
# fixtures/f5.scn), c7-cut (the same, simd killed 3 s into the row: Q-C2 (a)) and f7-person (reference with the F7
# hog, fixtures-t12b/f7-person.scn; R396 item 4). Nothing is built here and nothing is deleted. The run folder is
# ~/t12b-scratch/runs/t12bc-<UTC>; the readout comes after, in the builder's sandbox, per section (R401 item 2: the run
# gate, step 1, is not run on block C). QEMU runs under timeout 3600 s (T-11's 2D block's). Expected time, UNVERIFIED:
# about 9 400 ticks of rows of 10 ms (at least 1 min 34 s of guest time) plus the boot, the program dumps and the
# trace text on the serial port; T-11b's block, about 12 900 ticks with the same dumps, ran 3 min 33 s (its run.txt,
# start_utc 2026-12-07T20:53:33Z, end_utc 2026-12-07T20:57:06Z). The block's timeout allows for QEMU's whole timeout
# and the image copies.
# timeout: 4000
# uses: docs/evidence/T-12b/t12b-c-run.sh 562b785d532060ac6ff414bb0afe9c36b90f482d33930e0fe4297d9132b0fac4
set -u
say() { echo "block-t12b-c: $*"; }
stop() { echo "block-t12b-c: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-12b/block-t12b-c.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-12b/t12b-c-run.sh t12bc
rc_1=$?
echo "== block-t12b-c summary: t12b-c-run 1:t12bc exit=$rc_1"
echo "== block-t12b-c end"
[ "$rc_1" = 0 ]
