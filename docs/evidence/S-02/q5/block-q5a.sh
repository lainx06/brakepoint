#!/bin/bash
# block: S-02 stop Q5, E8's learning boot (throwaway, not product code; S-02 E8, R186; R314 Q-Q4a-6). Run from the
# repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables), by
# tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt, right after
# docs/evidence/S-02/q5/build-q5a.sh (R317 item 2). It boots the one learning image that build makes (image-e8l:
# --secpol=open, the scratch policy copy as secpolgenerate's base, the monitor started as e8mon_t) once, through
# docs/evidence/S-02/q5/e8-run-q5.sh (which checks its image against the build record). It is
# docs/evidence/S-02/q3/block-q3.sh with one boot in place of two. Nothing is built here and nothing is deleted. The
# run folder is ~/s02-scratch/q5a/runs/e8l-<UTC>; the builder reads it after, in the sandbox. The boot's QEMU runs under
# timeout 1200 s (e8-run-q5.sh); the block's timeout covers it.
# timeout: 1500
# uses: docs/evidence/S-02/q5/e8-run-q5.sh cedf0b0be5db91f837ab691dd2f36b69f7b32155cdf06c403ebf411f4a567bfc
set -u
say() { echo "block-q5a: $*"; }
stop() { echo "block-q5a: STOPPED: $*"; exit 1; }

[ -f docs/evidence/S-02/q5/block-q5a.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/S-02/q5/e8-run-q5.sh e8l
rc_01=$?
echo "== block-q5a summary: e8-run-q5 1:e8l exit=$rc_01"
echo "== block-q5a end"
[ "$rc_01" = 0 ]
