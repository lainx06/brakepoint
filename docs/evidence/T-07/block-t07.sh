#!/bin/bash
# block: T-07 stop 1, the owner's three boots (throwaway, not product code; card scope 7; plan section 3 with R329).
# Run from the repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_*
# variables) with the SDP loaded (the boots' kernel traces are decoded with its traceprinter, R237 Q3) and Docker
# Desktop quit, by tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt, as the second
# half of the owner's one command (R317 item 2): `bash docs/evidence/T-07/build-t07.sh HEAD &&
# tools/loop/run-block.sh docs/evidence/T-07/block-t07.sh`. It boots the three scratch images made by
# docs/evidence/T-07/build-t07.sh, two virtual CPUs each: t07n (normal, nothing traced: lab_test's M1-M5 in the new
# form, then F6a and F6b with 100 ticks and to the end, and F7 at 20 with 2 threads, 33 with 1 and 2, 50 with 2),
# t07t1 (traced: F7 at 33 with 2 threads twice and with 1 once, and F6b with 100 ticks) and t07t2 (traced: F7 at 33 with
# 2 threads twice and with 1 once); tracelogger runs at priority 34 in every traced row (R329 Q-L4). Each boot goes
# through docs/evidence/T-07/t07-run.sh (which checks its image against the build record, refuses a record that is not
# build_t07=OK with trial=SAME, and decodes each traced row twice). Every boot runs even if an earlier one failed; the
# block exits 0 only if all three did. Nothing is built here and nothing is deleted. The run folders are
# ~/t07-scratch/stop1/runs/<x>-<UTC>; the readout comes after, in the builder's sandbox. Each boot's QEMU runs under
# timeout 1200 s (the matrix run's own); the expected times are about 4-6 minutes per boot (plan Q-P6, UNVERIFIED);
# the block's timeout allows for every boot taking several times that.
# timeout: 5400
# uses: docs/evidence/T-07/t07-run.sh 107c648317529981054c1ade0252ff129ae896d528c0fa903c8ba0db7a5aa22a
set -u
say() { echo "block-t07: $*"; }
stop() { echo "block-t07: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-07/block-t07.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-07/t07-run.sh t07n
rc_1=$?
bash docs/evidence/T-07/t07-run.sh t07t1
rc_2=$?
bash docs/evidence/T-07/t07-run.sh t07t2
rc_3=$?
echo "== block-t07 summary: t07-run 1:t07n exit=$rc_1 2:t07t1 exit=$rc_2 3:t07t2 exit=$rc_3"
echo "== block-t07 end"
[ "$rc_1" = 0 ] && [ "$rc_2" = 0 ] && [ "$rc_3" = 0 ]
