#!/bin/bash
# block: T-12b block C2: f7-person with its hog record, qs-f0f2 and qs-f1f2 on QNX (throwaway, not product code;
# NEXT 127 item 2; R403 items 1 (c) and 2, Q-14c-2 (a); R396 item 4; R370, R372). It is block C's
# docs/evidence/T-12b/block-t12b-c.sh with block C2's names. Run from the repository root, outside the sandbox (QEMU's
# monitor socket), in the Ubuntu terminal app (no GIT_* variables) with Docker Desktop quit, by tools/loop/run-block.sh
# once the lead lists this file's SHA-256 in _lead/APPROVED.txt, right after the owner's build of the scratch image, in
# one command: `bash docs/evidence/T-12b/build-t12b-c2.sh HEAD && tools/loop/run-block.sh
# docs/evidence/T-12b/block-t12b-c2.sh` (SDP loaded, MAKEFLAGS unset; the block itself needs no SDP). It boots the
# scratch image t12bc2 made by docs/evidence/T-12b/build-t12b-c2.sh once (two virtual CPUs, 1 GiB, TCG, the enforcing
# lab policy, no kernel trace), through docs/evidence/T-12b/t12b-c2-run.sh, which checks the image against the build
# record and refuses a record that is not build_t12b_c2=OK with trial=SAME. The image's autorun
# (docs/evidence/T-12b/t12b_c2_autorun.sh) runs, each with the runner directly: f7-person (reference with the F7 hog,
# fixtures-t12b/f7-person.scn; its hog record printed as the section hog.f7-person, R403 item 2), qs-f0f2 and qs-f1f2
# (quit_after_speed on fixtures/f0.scn and fixtures/f1.scn with F2 at tick 250, R403 item 1 (c)). Nothing is built
# here and nothing is deleted. The run folder is ~/t12b-scratch/runs/t12bc2-<UTC>; the readout comes after, in the
# builder's sandbox, per section (R401 item 2: the run gate, step 1, is not run). QEMU runs under timeout 3600 s (T-11's
# 2D block's). Expected time, UNVERIFIED: 1 700 ticks of rows of 10 ms (f7-person 600, qs-f0f2 400, qs-f1f2 700: at
# least 17 s of guest time) plus the boot, the program dumps and the trace text on the serial port; block C, about
# 9 400 ticks with the same dumps, ran 3 min (its run.txt). The block's timeout allows for QEMU's whole timeout and
# the image copies.
# timeout: 4000
# uses: docs/evidence/T-12b/t12b-c2-run.sh d74699d5cafecd36a71a4cb792f33aef61b5b15495a3c0bd707caa951d5d610b
set -u
say() { echo "block-t12b-c2: $*"; }
stop() { echo "block-t12b-c2: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-12b/block-t12b-c2.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-12b/t12b-c2-run.sh t12bc2
rc_1=$?
echo "== block-t12b-c2 summary: t12b-c2-run 1:t12bc2 exit=$rc_1"
echo "== block-t12b-c2 end"
[ "$rc_1" = 0 ]
