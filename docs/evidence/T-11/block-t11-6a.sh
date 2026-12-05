#!/bin/bash
# block: T-11, Requirement 6.A's runs (throwaway, not product code; R365 item 5; docs/evidence/T-11/plan.md, "Block
# block-t11-6a.sh", as R370 rules it: option (a) of docs/evidence/T-11/stop-4b.md). Run from the repository root,
# outside the sandbox (QEMU's monitor socket), in the Ubuntu terminal app (no GIT_* variables) with the SDP loaded (the
# traced row's kernel trace is decoded with its traceprinter, R237 Q3) and Docker Desktop quit, by
# tools/loop/run-block.sh once the lead lists this file's SHA-256 in _lead/APPROVED.txt, after the owner's build
# `bash docs/evidence/T-11/build-t11.sh HEAD`. It boots the five matrix images that build made, each the lab's own
# `make matrix` build of one controller at the commit (`make target`, `make matrix-ctl CTRL=<c> NAME=<n>`, `make image
# PROFILE=matrix`, unchanged): m-reference, m-logblock, m-contract-only-1, m-ai-patch-1 and m-ai-patch-2, in that order,
# each once (two virtual CPUs, 1 GiB, TCG, the enforcing lab policy), through docs/evidence/T-11/t11-run.sh, which
# checks the image against the build record, prints the word diff of its QEMU line against its controller's committed
# T-04b run's (R223), and after the boot cuts M5's kernel trace from the serial log and decodes it twice. Each image's
# own autorun (target/image/autorun.sh's matrix case) runs lab_test's rows M1-M5 on the committed fixtures, M5 traced as
# locks/ktrace-matrix says. Every boot runs even if one failed; the block exits 0 only if all five did. Nothing is
# built here and nothing is deleted. The run folders are ~/t11-scratch/runs/m-<name>-<UTC> (R370); the readout comes
# after, in the builder's sandbox (no verdict: the plant lines beside the committed runs', R365 item 5; T-12 judges).
# Each QEMU runs under timeout 1200 s (the matrix runs' own). Expected times, UNVERIFIED at this commit: T-04b's matrix
# boots took minutes (docs/evidence/T-04b/runs/*/result.txt). The block's timeout is the plan's 7800 s: five QEMU
# timeouts and the decodes.
# timeout: 7800
# uses: docs/evidence/T-11/t11-run.sh 0a79a015e5b1ddce608d8d49a4f5ec3a076368da418ee5527536a8179414bc1d
set -u
say() { echo "block-t11-6a: $*"; }
stop() { echo "block-t11-6a: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-11/block-t11-6a.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-11/t11-run.sh m-reference
rc_1=$?
bash docs/evidence/T-11/t11-run.sh m-logblock
rc_2=$?
bash docs/evidence/T-11/t11-run.sh m-contract-only-1
rc_3=$?
bash docs/evidence/T-11/t11-run.sh m-ai-patch-1
rc_4=$?
bash docs/evidence/T-11/t11-run.sh m-ai-patch-2
rc_5=$?
echo "== block-t11-6a summary: t11-run 1:m-reference exit=$rc_1 2:m-logblock exit=$rc_2 3:m-contract-only-1 exit=$rc_3 4:m-ai-patch-1 exit=$rc_4 5:m-ai-patch-2 exit=$rc_5"
echo "== block-t11-6a end"
[ "$rc_1" = 0 ] && [ "$rc_2" = 0 ] && [ "$rc_3" = 0 ] && [ "$rc_4" = 0 ] && [ "$rc_5" = 0 ]
