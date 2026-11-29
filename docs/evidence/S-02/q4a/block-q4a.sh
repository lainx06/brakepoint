#!/bin/bash
# block: S-02 stop Q4a, E5's 12 boots (throwaway, not product code; S-02 E5, R186; D4.9 (a) as ruled by R255; R299
# Q2, Q3). Run from the repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no
# GIT_* variables), by tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt. It boots
# the two scratch images made by docs/evidence/S-02/q4a/build-q4a.sh (an owner step done before this block) six times
# each, interleaved e5u (tracing off), e5t (every row traced), e5u, ..., so that a slow drift of the host over the
# block falls on both configurations alike; each boot through docs/evidence/S-02/q4a/e5-run.sh (which checks its
# image against the build record). Every boot runs even if an earlier one failed; the block exits 0 only if all 12
# did. Nothing is built here (R299 Q2) and nothing is deleted. The run folders are ~/s02-scratch/q4a/runs/<x>-<UTC>;
# the readout comes after, in the builder's sandbox. Each boot's QEMU runs under timeout 1200 s (e5-run.sh, the
# matrix run's own); the block's timeout covers six traced boots each cut at that QEMU timeout and six untraced boots
# of their estimated length (stop-q4a.md section 6), not every boot's worst case.
# timeout: 8000
# uses: docs/evidence/S-02/q4a/e5-run.sh e44425a3111821328f2cee7446670d321783525ece585080fe9bd139ab2d9e32
set -u
say() { echo "block-q4a: $*"; }
stop() { echo "block-q4a: STOPPED: $*"; exit 1; }

[ -f docs/evidence/S-02/q4a/block-q4a.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/S-02/q4a/e5-run.sh e5u
rc_01=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5t
rc_02=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5u
rc_03=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5t
rc_04=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5u
rc_05=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5t
rc_06=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5u
rc_07=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5t
rc_08=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5u
rc_09=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5t
rc_10=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5u
rc_11=$?
bash docs/evidence/S-02/q4a/e5-run.sh e5t
rc_12=$?
echo "== block-q4a summary: e5-run 1:e5u exit=$rc_01 2:e5t exit=$rc_02 3:e5u exit=$rc_03 4:e5t exit=$rc_04 5:e5u exit=$rc_05 6:e5t exit=$rc_06 7:e5u exit=$rc_07 8:e5t exit=$rc_08 9:e5u exit=$rc_09 10:e5t exit=$rc_10 11:e5u exit=$rc_11 12:e5t exit=$rc_12"
echo "== block-q4a end"
[ "$rc_01" = 0 ] && [ "$rc_02" = 0 ] && [ "$rc_03" = 0 ] && [ "$rc_04" = 0 ] && [ "$rc_05" = 0 ] && [ "$rc_06" = 0 ] && [ "$rc_07" = 0 ] && [ "$rc_08" = 0 ] && [ "$rc_09" = 0 ] && [ "$rc_10" = 0 ] && [ "$rc_11" = 0 ] && [ "$rc_12" = 0 ]
