#!/bin/bash
# block: S-02 stop Q3, E8's two boots (throwaway, not product code; S-02 E8, R186; R299 Q2, Q3, Q6). Run from the
# repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables), by
# tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt. It boots the two scratch
# images made by docs/evidence/S-02/q3/build-q3.sh (an owner step done before this block) once each, e8a first (C9
# traced), then e8b (no row traced), each through docs/evidence/S-02/q3/e8-run.sh (which checks its image against the
# build record). The second boot runs even if the first failed; the block exits 0 only if both did. Nothing is built
# here (R299 Q2) and nothing is deleted. The run folders are ~/s02-scratch/q3/runs/<x>-<UTC>; the readout comes after,
# in the builder's sandbox. Each boot's QEMU runs under timeout 1200 s (e8-run.sh); the block's timeout covers both.
# timeout: 3000
# uses: docs/evidence/S-02/q3/e8-run.sh 42195c3533f2fba6577b4c85f1b5fee06c00961167ca073d5655395453123c17
set -u
say() { echo "block-q3: $*"; }
stop() { echo "block-q3: STOPPED: $*"; exit 1; }

[ -f docs/evidence/S-02/q3/block-q3.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/S-02/q3/e8-run.sh e8a
rc_a=$?
bash docs/evidence/S-02/q3/e8-run.sh e8b
rc_b=$?
echo "== block-q3 summary: e8-run e8a exit=$rc_a e8b exit=$rc_b"
echo "== block-q3 end"
[ "$rc_a" = 0 ] && [ "$rc_b" = 0 ]
