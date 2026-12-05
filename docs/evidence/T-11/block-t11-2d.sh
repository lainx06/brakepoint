#!/bin/bash
# block: T-11, the first 2D runs on QNX (throwaway, not product code; R365 item 5, R366 items 7 and 12, R369 item 1;
# docs/evidence/T-11/plan.md, "Block block-t11-2d.sh"). Run from the repository root, outside the sandbox (QEMU's
# monitor socket), in the Ubuntu terminal app (no GIT_* variables) with Docker Desktop quit, by tools/loop/run-block.sh
# once the lead lists this file's SHA-256 in _lead/APPROVED.txt, after the owner's build of the scratch images:
# `bash docs/evidence/T-11/build-t11.sh HEAD` (SDP loaded, MAKEFLAGS unset), then, in that shell,
# `tools/loop/run-block.sh docs/evidence/T-11/block-t11-2d.sh` (it needs no SDP; docs/evidence/T-11/block-t11-6a.sh
# follows, in the same shell). It boots the scratch image t11-2d made by
# docs/evidence/T-11/build-t11.sh once (two virtual CPUs, 1 GiB, TCG, the enforcing lab policy with T-11's part, no
# kernel trace), through docs/evidence/T-11/t11-run.sh, which checks the image against the build record and refuses a
# record that is not build_t11=OK with trial=SAME. The image's autorun (docs/evidence/T-11/t11_autorun.sh) runs the
# rows a-ref, a-stp, c-ref, c-stp, t-ref, t-stp (fixtures2d's d-aisle, d-contact, d-turn with reference and
# steer_probe), p-2d, p-1d5, p-4 (contract_probe, R366 item 7) and long (fixtures-t11/d-long.scn with reference,
# sampled by pidin every 5 s, its trace printed between two mono_ns lines: D8.2's measurement, in emulation). Nothing
# is built here and nothing is deleted. The run folder is ~/t11-scratch/runs/t11-2d-<UTC> (R370); the readout comes
# after, in the builder's sandbox. QEMU runs under timeout 3600 s (the plan's). Expected time, UNVERIFIED: about
# 12 000 ticks of rows and long's 60 000 ticks of 10 ms (at least 12 min of guest time) plus the boot and about 24 MB
# of trace text on the serial port; T-07's traced boot printed four kernel-trace dumps of about 5.2 MB each (od text,
# about 3.2 times that) with its rows in 10 min 11 s (docs/evidence/T-07/readout/readcheck.txt lines 37-40 and 46).
# The block's timeout allows for QEMU's whole timeout and the image copies.
# timeout: 4000
# uses: docs/evidence/T-11/t11-run.sh 0a79a015e5b1ddce608d8d49a4f5ec3a076368da418ee5527536a8179414bc1d
set -u
say() { echo "block-t11-2d: $*"; }
stop() { echo "block-t11-2d: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-11/block-t11-2d.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-11/t11-run.sh t11-2d
rc_1=$?
echo "== block-t11-2d summary: t11-run 1:t11-2d exit=$rc_1"
echo "== block-t11-2d end"
[ "$rc_1" = 0 ]
