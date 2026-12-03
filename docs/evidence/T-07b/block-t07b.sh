#!/bin/bash
# block: T-07b stop 3b, the owner's two boots (throwaway, not product code; card scope 4; stop-3-design.md section (g)
# with R346). Run from the repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no
# GIT_* variables) with the SDP loaded (the traced boot's kernel trace is decoded with its traceprinter, R237 Q3) and
# Docker Desktop quit, by tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt, as the
# second half of the owner's one command (R317 item 2): `bash docs/evidence/T-07b/build-t07b.sh HEAD &&
# tools/loop/run-block.sh docs/evidence/T-07b/block-t07b.sh`. It boots the two scratch images made by
# docs/evidence/T-07b/build-t07b.sh, two virtual CPUs each, with the enforcing policy and HAM staged:
#   t07bn (normal, nothing traced): lab_test's M1-M5 in the new form first (no HAM), then ham_setup start, the F8 rows
#     f8a, f8b, f8c (F8 at 120, 150, 180, the reference controller, E3's ticks) and the refusal rows f8x2 (F8 at 150
#     with --fault F2 --at-tick 150: the runner refuses, exit 2) and f8v4 (F8's key in a version-4 file: the runner's
#     reader refuses, exit 2), then ham_setup stop;
#   t07bt (traced): ham_setup start, the F8 row f8t (F8 at 150, tracelogger at priority 34, R329 Q-L4 (b)), then
#     ham_setup stop.
# Each boot goes through docs/evidence/T-07b/t07b-run.sh (which checks its image against the build record, refuses a
# record that is not build_t07b=OK with trial=SAME, a2_manifest=PASS and the HAM configuration equal to the committed
# file's, and decodes the traced row twice). Both boots run even if the first failed; the block exits 0 only if both
# did. Nothing is built here and nothing is deleted. The run folders are ~/t07b-scratch/stop3/runs/<x>-<UTC>; the
# readout (A5, R346) comes after, in the builder's sandbox. Each boot's QEMU runs under timeout 1200 s (the matrix
# run's own). Expected times, UNVERIFIED for these rows: T-07's three boots took 2 min 7 s, 10 min 11 s and 7 min 57 s
# from start_utc to end_utc (docs/evidence/T-07/readout/readcheck.txt lines 25, 46 and 65). The block's timeout allows
# for both boots taking their whole QEMU timeout and the decode.
# timeout: 3600
# uses: docs/evidence/T-07b/t07b-run.sh 434459c1290cf43b262e207487438fa9a8c98cb3a343ee03ae49fb1c3af5ca04
set -u
say() { echo "block-t07b: $*"; }
stop() { echo "block-t07b: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-07b/block-t07b.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-07b/t07b-run.sh t07bn
rc_1=$?
bash docs/evidence/T-07b/t07b-run.sh t07bt
rc_2=$?
echo "== block-t07b summary: t07b-run 1:t07bn exit=$rc_1 2:t07bt exit=$rc_2"
echo "== block-t07b end"
[ "$rc_1" = 0 ] && [ "$rc_2" = 0 ]
