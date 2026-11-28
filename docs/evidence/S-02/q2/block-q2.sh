#!/bin/bash
# block: S-02 stop Q2, E2q's two boots (throwaway, not product code; S-02 E2q, R186; R299 Q2, Q3, Q5). Run from the
# repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables), by
# tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt. It boots the two matrix
# images made by docs/evidence/S-02/q2/build-q2.sh (an owner step done before this block) once each, e2-hang first,
# then e2-crash, each through docs/evidence/S-02/q2/e2-run.sh (which checks its image against the build record). The
# second boot runs even if the first failed; the block exits 0 only if both did. Nothing is built here (R299 Q2) and
# nothing is deleted. The run folders are ~/s02-scratch/q2/runs/e2-<n>-<UTC>; the readout comes after, in the
# builder's sandbox. Each boot's QEMU runs under timeout 1200 s (e2-run.sh); the block's timeout covers both.
# timeout: 3000
# uses: docs/evidence/S-02/q2/e2-run.sh c029f0cb6485bf45231be1408c4781acf2f151f2a1ce9da0fd35b3324f7078f0
set -u
say() { echo "block-q2: $*"; }
stop() { echo "block-q2: STOPPED: $*"; exit 1; }

[ -f docs/evidence/S-02/q2/block-q2.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/S-02/q2/e2-run.sh hang
rc_hang=$?
bash docs/evidence/S-02/q2/e2-run.sh crash
rc_crash=$?
echo "== block-q2 summary: e2-run hang exit=$rc_hang crash exit=$rc_crash"
echo "== block-q2 end"
[ "$rc_hang" = 0 ] && [ "$rc_crash" = 0 ]
