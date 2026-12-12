#!/bin/bash
# block: T-12b block L1: the lab image (make target, make image PROFILE=lab: the two steps of `make lab`'s `make
# deploy PROFILE=lab`), booted once (throwaway, not product code; T-12b step 14h; NEXT 129 item 1; R402 item 1, R407
# items 1 and 2; R370, R372). Run from the repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu
# terminal app (no GIT_* variables) with the SDP loaded (the decode runs its traceprinter, R407 item 2), MAKEFLAGS
# unset and Docker Desktop quit, by tools/loop/run-block.sh once the lead lists this file's SHA-256 in
# _lead/APPROVED.txt, right after the owner's build of the image, in one command: `bash
# docs/evidence/T-12b/build-t12b-l.sh l1 HEAD && tools/loop/run-block.sh docs/evidence/T-12b/block-t12b-l1.sh`. Block
# L2 runs after this one, alone, with its own command (R372). It boots the image docs/evidence/T-12b/build-t12b-l.sh
# built in ~/t12b-scratch/block-l1/clone (the lab's own make, unchanged: two virtual CPUs, 1 GiB, TCG, the enforcing
# lab policy) through docs/evidence/T-12b/t12b-l-run.sh, which checks the clone and its image against the build record
# and runs the lab's own host/qemu-run.sh, unchanged, in the clone with the arguments the Makefile gives it (R407 item
# 1): its autorun (target/image/autorun.sh, lab_test's standard one) runs lab_test's rows C1-C9, L1-L3, D1, I1 and I2,
# with C6 and C7 kernel-traced as locks/ktrace says. The run folder is the clone's docs/evidence/T-12b/runs/lab-<UTC>
# (a real run of the lab's runner, its raw serial log in the clone's build/run/); the traced rows are then decoded
# twice by the commands of the Makefile's ktrace-decode recipe (R407 item 2) into the clone's build/ktrace/<run id>/.
# The uses lines name every file the block's shells and Python start with a script operand (the run script, the
# decode's lines, the lab's runner and the three Python files it and the decode run), each by the SHA-256 of this
# repository's copy, which the run script checks is the clone's (tools/loop/execguard.py B01). Nothing is built here
# and nothing is deleted. The copies and the readout (docs/evidence/T-12b/readout_l.py) come after, in the builder's
# sandbox. Expected time, UNVERIFIED: the latest committed lab run (docs/evidence/T-04d/runs/lab-20261119T173829Z) ran
# the same rows to COMPLETE within qemu-run.sh's 1200 s; two traced rows decoded twice each, each pass under timeout
# 300 s. The block's timeout allows for qemu-run.sh's 1200 s, four decode passes of 300 s and the image copies.
# timeout: 3000
# uses: docs/evidence/T-12b/t12b-l-run.sh d3112590d7303d9d12e56de0df44b531df5e9d4f3e9b18c551705c40985cc421
# uses: docs/evidence/T-12b/t12b-l-decode.sh 3f39a5a080233dce1e2d65b1bab7fd18ce4988f73710e9bc3c7da2254f15a7e6
# uses: host/qemu-run.sh 4280fd29d04b4259da709f4c23d85f739fc466de3097e152a25204f4f9587498
# uses: host/serial_dump.py 8f19ed367a6609ed3679ac0e8962e00eaf0ee7bef6e32b3ee22ceae2d048df6b
# uses: host/vmdk_extents.py 994f0d81cd3d99e8d755d8180b56d3d86ebddfd1da61b3a96e039ea9444c834c
# uses: host/build_tools.py fe9ff7765ac86b97cff11c24a59448f78cd841c805c3f7c5d139f58b2441a6c5
set -u
say() { echo "block-t12b-l1: $*"; }
stop() { echo "block-t12b-l1: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-12b/block-t12b-l1.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-12b/t12b-l-run.sh l1
rc_1=$?
echo "== block-t12b-l1 summary: t12b-l-run 1:l1 exit=$rc_1"
echo "== block-t12b-l1 end"
[ "$rc_1" = 0 ]
