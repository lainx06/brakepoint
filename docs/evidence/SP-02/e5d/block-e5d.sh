#!/bin/bash
# block: SP-02 stop 1, E5d's 6 boots (throwaway, not product code; SP-02 scope 1; R323's D4.9 rule "Measure 1 CPU,
# then decide"; plan.md sections 2.1-2.3, accepted by NEXT 59). Run from the repository root, outside the sandbox
# (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables), by tools/loop/run-block.sh once the lead
# lists this file's SHA-256 in _lead/APPROVED.txt. No build comes first: stop Q4c's image and build record under
# ~/s02-scratch/q4c are reused (plan.md 2.1, Q-P1; docs/evidence/SP-02/e5d/reuse-check.txt).
# It boots that one scratch image (image-e5c, tracing off) six times in stop Q4c's e5o form (one-CPU normal: the
# matrix run's QEMU line with `-smp 1` in place of `-smp 2`), each boot through docs/evidence/S-02/q4c/e5-run-q4c.sh
# unchanged (which checks its image against the build record before each boot). No e5r boot is run. Every boot runs
# even if an earlier one failed; the block exits 0 only if all 6 did. Nothing is built here and nothing is deleted.
# The run folders are ~/s02-scratch/q4c/runs/e5o-<UTC>, beside stop Q4c's four (which the readout does not count);
# the readout comes after, in the builder's sandbox (docs/evidence/SP-02/e5d/e5d_gate.py). Each boot's QEMU runs under
# timeout 1200 s (e5-run-q4c.sh, the matrix run's own); the block's timeout covers two boots each cut at that QEMU
# timeout and four of S-01's estimated length (124 s for a one-CPU normal matrix run), not every boot's worst case;
# stop Q4c's two e5o boots took 64 s each.
# The uses file still holds e5r's -icount text, which blockcheck checks though no e5r is called, so the two icount
# lines below are block-q4c.sh's, unchanged (plan.md section 1, F2).
# timeout: 3600
# uses: docs/evidence/S-02/q4c/e5-run-q4c.sh 8c99e8e4d8d11df061c1372fd09800833a852d072e10c1b9a5dfaffe168b4fe4
# icount-ref: shift=2,rr=record,rrfile=~/s01-scratch/runs/Rn2b/replay.bin
# icount-var: rrfile
set -u
say() { echo "block-e5d: $*"; }
stop() { echo "block-e5d: STOPPED: $*"; exit 1; }

[ -f docs/evidence/SP-02/e5d/block-e5d.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o
rc_01=$?
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o
rc_02=$?
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o
rc_03=$?
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o
rc_04=$?
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o
rc_05=$?
bash docs/evidence/S-02/q4c/e5-run-q4c.sh e5o
rc_06=$?
echo "== block-e5d summary: e5-run-q4c 1:e5o exit=$rc_01 2:e5o exit=$rc_02 3:e5o exit=$rc_03 4:e5o exit=$rc_04 5:e5o exit=$rc_05 6:e5o exit=$rc_06"
echo "== block-e5d end"
[ "$rc_01" = 0 ] && [ "$rc_02" = 0 ] && [ "$rc_03" = 0 ] && [ "$rc_04" = 0 ] && [ "$rc_05" = 0 ] && [ "$rc_06" = 0 ]
