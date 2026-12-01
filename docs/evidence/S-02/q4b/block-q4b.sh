#!/bin/bash
# block: S-02 stop Q4b, E5's 10 hog boots (throwaway, not product code; S-02 E5, R186; D4.9 (a) as ruled by R255; R299
# Q2, Q3, Q7, Q8). Run from the repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app
# (no GIT_* variables), by tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt, as the
# second half of the owner's one command (R317 item 2): `bash docs/evidence/S-02/q4b/build-q4b.sh HEAD &&
# tools/loop/run-block.sh docs/evidence/S-02/q4b/block-q4b.sh`. It boots the four scratch images made by
# docs/evidence/S-02/q4b/build-q4b.sh: the reference images four times each, interleaved e5ha (a hog above simd's
# priority), e5hb (a hog between the controller's and simd's), e5ha, ..., so that a slow drift of the host over the
# block falls on both configurations alike; then the two logblock runs of R299 Q8, e5qb (the hog's bursts before M5's
# K2 breaking tick) and e5qa (after it); each boot through docs/evidence/S-02/q4b/e5-run-q4b.sh (which checks its image
# against the build record and refuses a record that is not build_q4b=OK with trial=SAME). Every boot runs even if an
# earlier one failed; the block exits 0 only if all 10 did. Nothing is built here (R299 Q2) and nothing is deleted. The
# run folders are ~/s02-scratch/q4b/runs/<x>-<UTC>; the readout comes after, in the builder's sandbox. Each boot's QEMU
# runs under timeout 1200 s (e5-run-q4b.sh, the matrix run's own); no row is traced, so each boot should take about as
# long as stop Q4a's untraced ones (65-73 s); the block's timeout allows for every boot taking about five times that.
# timeout: 4000
# uses: docs/evidence/S-02/q4b/e5-run-q4b.sh ed3d090c915f6c8986ef08c2a35cdda8c7c243d1970c4b4835540d0374cb9539
set -u
say() { echo "block-q4b: $*"; }
stop() { echo "block-q4b: STOPPED: $*"; exit 1; }

[ -f docs/evidence/S-02/q4b/block-q4b.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5ha
rc_01=$?
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5hb
rc_02=$?
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5ha
rc_03=$?
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5hb
rc_04=$?
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5ha
rc_05=$?
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5hb
rc_06=$?
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5ha
rc_07=$?
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5hb
rc_08=$?
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5qb
rc_09=$?
bash docs/evidence/S-02/q4b/e5-run-q4b.sh e5qa
rc_10=$?
echo "== block-q4b summary: e5-run-q4b 1:e5ha exit=$rc_01 2:e5hb exit=$rc_02 3:e5ha exit=$rc_03 4:e5hb exit=$rc_04 5:e5ha exit=$rc_05 6:e5hb exit=$rc_06 7:e5ha exit=$rc_07 8:e5hb exit=$rc_08 9:e5qb exit=$rc_09 10:e5qa exit=$rc_10"
echo "== block-q4b end"
[ "$rc_01" = 0 ] && [ "$rc_02" = 0 ] && [ "$rc_03" = 0 ] && [ "$rc_04" = 0 ] && [ "$rc_05" = 0 ] && [ "$rc_06" = 0 ] && [ "$rc_07" = 0 ] && [ "$rc_08" = 0 ] && [ "$rc_09" = 0 ] && [ "$rc_10" = 0 ]
