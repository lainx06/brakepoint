#!/bin/bash
# block: S-02 stop Q5, E8's two enforcing boots (throwaway, not product code; S-02 E8, R186; R299 Q6; R314 Q-Q4a-6).
# Run from the repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_*
# variables), by tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt, right after
# docs/evidence/S-02/q5/build-q5b.sh (R317 item 2). It boots the two enforcing images that build makes (image-e8a: C9
# traced; image-e8b: no row traced; both under the scratch policy copy with the learned rules) once each, e8a first,
# each through docs/evidence/S-02/q5/e8-run-q5.sh. It is docs/evidence/S-02/q3/block-q3.sh with the q5 paths. The
# second boot runs even if the first failed; the block exits 0 only if both did. Nothing is built here and nothing is
# deleted. The run folders are ~/s02-scratch/q5b/runs/<x>-<UTC>; the readout comes after, in the builder's sandbox.
# Each boot's QEMU runs under timeout 1200 s (e8-run-q5.sh); the block's timeout covers both.
# timeout: 3000
# uses: docs/evidence/S-02/q5/e8-run-q5.sh cedf0b0be5db91f837ab691dd2f36b69f7b32155cdf06c403ebf411f4a567bfc
set -u
say() { echo "block-q5b: $*"; }
stop() { echo "block-q5b: STOPPED: $*"; exit 1; }

[ -f docs/evidence/S-02/q5/block-q5b.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/S-02/q5/e8-run-q5.sh e8a
rc_01=$?
bash docs/evidence/S-02/q5/e8-run-q5.sh e8b
rc_02=$?
echo "== block-q5b summary: e8-run-q5 1:e8a exit=$rc_01 2:e8b exit=$rc_02"
echo "== block-q5b end"
[ "$rc_01" = 0 ] && [ "$rc_02" = 0 ]
