#!/bin/bash
# block: T-11b, contract version 5's allowances and the REJECT records on QNX (throwaway, not product code; R373 item 5,
# R370, R372; docs/evidence/T-11b/plan.md section 6, "The block", and section 10 step 5). Run from the repository
# root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables) with Docker
# Desktop quit, by tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt, after the
# owner's build of the scratch image: `bash docs/evidence/T-11b/build-t11b.sh HEAD` (SDP loaded, MAKEFLAGS unset),
# then, alone, `tools/loop/run-block.sh docs/evidence/T-11b/block-t11b.sh` (it needs no SDP). It boots the scratch
# image t11b made by docs/evidence/T-11b/build-t11b.sh once (two virtual CPUs, 1 GiB, TCG, the enforcing lab policy,
# no kernel trace), through docs/evidence/T-11b/t11b-run.sh, which checks the image against the build record and
# refuses a record that is not build_t11b=OK with trial=SAME. The image's autorun
# (docs/evidence/T-11b/t11b_autorun.sh) runs the rows a-ref1 (reference, fixtures-t11b/b-1d.scn), a-ref2 (reference,
# b-2d.scn), a-lb (logblock, b-1d.scn), p-5 (contract_probe, b-2d.scn), flood (reject_probe, b-flood.scn; simd's
# memory sampled by pidin every second) and c-4 (reference, fixtures/s1.scn). Nothing is built here and nothing is
# deleted. The run folder is ~/t11b-scratch/runs/t11b-<UTC>; the readout comes after, in the builder's sandbox. QEMU
# runs under timeout 3600 s (T-11's 2D block's). Expected time, UNVERIFIED: about 12 900 ticks of rows of 10 ms (at
# least 2 min 9 s of guest time) plus the boot and the trace text on the serial port; T-11's 2D block, about 72 000
# ticks, ran 14 min 26 s with a serial log of 34 097 857 bytes (docs/evidence/T-11/readout/readcheck.txt line 46).
# The block's timeout allows for QEMU's whole timeout and the image copies.
# timeout: 4000
# uses: docs/evidence/T-11b/t11b-run.sh 5ef33a2514db2b663cf403bd6c4b9f0c9758f5cb0016d5e90e551214c64d07b2
set -u
say() { echo "block-t11b: $*"; }
stop() { echo "block-t11b: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-11b/block-t11b.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-11b/t11b-run.sh t11b
rc_1=$?
echo "== block-t11b summary: t11b-run 1:t11b exit=$rc_1"
echo "== block-t11b end"
[ "$rc_1" = 0 ]
