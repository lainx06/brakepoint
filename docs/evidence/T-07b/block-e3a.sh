#!/bin/bash
# block: T-07b stop 1a, block A, the owner's one learning boot (throwaway, not product code; card scope 1; plan Q-P6
# with R332 Q-L3). Run from the repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal
# app (no GIT_* variables), Docker Desktop quit, by tools/loop/run-block.sh once the lead lists this file's SHA-256 in
# _lead/APPROVED.txt, as the second half of the owner's one command (R317 item 2): `bash
# docs/evidence/T-07b/build-e3a.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-e3a.sh`. It boots the
# learning image e3l made by docs/evidence/T-07b/build-e3a.sh (policy generation, the lab's policy with E3's part A
# appended), two virtual CPUs, once: HAM started with E3's configuration file, then one row (M1's f0.scn, F2 at tick
# 150, HAM asked to restart the controller through the launcher), then secpolgenerate's record. The boot goes through
# docs/evidence/T-07b/e3a-run.sh (which checks its image against the build record and refuses a record that is not
# build_e3a=OK with trial=SAME and a2_sdp=PASS). Nothing is built here and nothing is deleted. The run folder is
# ~/t07b-scratch/e3a/runs/e3l-<UTC>; the read stop's extraction comes after, in the builder's sandbox. The boot's QEMU
# runs under timeout 1200 s (the matrix run's own); the expected time is 5-8 minutes (plan Q-P6, UNVERIFIED). This
# block is learning data, never an E3 row, and does not spend R328 item 2's one re-run (R332 Q-L3).
# timeout: 1800
# uses: docs/evidence/T-07b/e3a-run.sh 0e245f66001123f00ab8ae1415ec09cb7f73ae74ef0916986d7052d06cb2a5f8
set -u
say() { echo "block-e3a: $*"; }
stop() { echo "block-e3a: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-07b/block-e3a.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-07b/e3a-run.sh e3l
rc_1=$?
echo "== block-e3a summary: e3a-run 1:e3l exit=$rc_1"
echo "== block-e3a end"
[ "$rc_1" = 0 ]
