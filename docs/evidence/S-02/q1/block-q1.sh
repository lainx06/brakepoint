#!/bin/bash
# block: S-02 stop Q1, E1's boot (throwaway, not product code; S-02 E1, R186; R299 Q2, Q3). Run from the repository
# root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables), by
# tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt. It boots E1's scratch image
# once (docs/evidence/S-02/q1/e1-run.sh, which checks the image against the build record of
# docs/evidence/S-02/q1/build-q1.sh, an owner step done before this block); nothing is built here (R299 Q2) and nothing
# is deleted. The run's folder is ~/s02-scratch/runs/e1-<UTC>; its readout comes after, in the builder's sandbox.
# timeout: 1800
# uses: docs/evidence/S-02/q1/e1-run.sh baa7b821b4447b1aefee761a42d9176695e67c3e09efa473540afaa7b2f2b502
set -u
say() { echo "block-q1: $*"; }
stop() { echo "block-q1: STOPPED: $*"; exit 1; }

[ -f docs/evidence/S-02/q1/block-q1.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/S-02/q1/e1-run.sh
rc=$?
echo "== block-q1 summary: e1-run exit=$rc"
echo "== block-q1 end"
exit "$rc"
