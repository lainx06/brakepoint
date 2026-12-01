#!/bin/bash
# block: S-02 stop Q4c, E5's 4 boots (throwaway, not product code; S-02 E5, R186; D4.9 (a) as ruled by R255: "2
# one-CPU normal and 2 shift-2 recordings (for D4.5's data)"; R299 Q2, Q3). Run from the repository root, outside the
# sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables), by tools/loop/run-block.sh once the
# lead lists this file's SHA-256 in _lead/APPROVED.txt, right after docs/evidence/S-02/q4c/build-q4c.sh (R317 item 2:
# `bash docs/evidence/S-02/q4c/build-q4c.sh HEAD && tools/loop/run-block.sh docs/evidence/S-02/q4c/block-q4c.sh`).
# It boots the one scratch image that build makes (image-e5c, tracing off) four times, interleaved e5o (one-CPU
# normal), e5r (shift-2 recording), e5o, e5r, so that a slow drift of the host over the block falls on both
# configurations alike; each boot through docs/evidence/S-02/q4c/e5-run-q4c.sh (which checks its image against the
# build record). Every boot runs even if an earlier one failed; the block exits 0 only if all 4 did. Nothing is built
# here (R299 Q2) and nothing is deleted. The run folders are ~/s02-scratch/q4c/runs/<x>-<UTC>; the readout comes
# after, in the builder's sandbox. Each boot's QEMU runs under timeout 1200 s (e5-run-q4c.sh, the matrix run's own);
# the block's timeout covers two boots each cut at that QEMU timeout and two of their estimated length (S-01: 124 s
# for a one-CPU normal matrix run, 136 s for the shift-2 recording Rn2b), not every boot's worst case.
# The -icount value of e5r is S-01's (docs/evidence/S-01/part1c/Rn2b/command.txt) with only rrfile this run's (R216).
# timeout: 3600
# uses: docs/evidence/S-02/q4c/e5-run-q4c.sh 8c99e8e4d8d11df061c1372fd09800833a852d072e10c1b9a5dfaffe168b4fe4
# icount-ref: shift=2,rr=record,rrfile=~/s01-scratch/runs/Rn2b/replay.bin
# icount-var: rrfile
set -u
say() { echo "block-q4c: $*"; }
stop() { echo "block-q4c: STOPPED: $*"; exit 1; }

[ -f docs/evidence/S-02/q4c/block-q4c.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o
rc_01=$?
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5r
rc_02=$?
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o
rc_03=$?
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5r
rc_04=$?
echo "== block-q4c summary: e5-run-q4c 1:e5o exit=$rc_01 2:e5r exit=$rc_02 3:e5o exit=$rc_03 4:e5r exit=$rc_04"
echo "== block-q4c end"
[ "$rc_01" = 0 ] && [ "$rc_02" = 0 ] && [ "$rc_03" = 0 ] && [ "$rc_04" = 0 ]
