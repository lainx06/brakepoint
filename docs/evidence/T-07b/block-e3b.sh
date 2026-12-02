#!/bin/bash
# block: T-07b stop 1b, block B, the owner's one E3 boot (throwaway, not product code; card scope 1; plan Q-P6 with R332
# Q-L4 to Q-L6, R340, R342). Run from the repository root, outside the sandbox (QEMU's monitor socket), in the Ubuntu
# terminal app (no GIT_* variables), Docker Desktop quit, by tools/loop/run-block.sh once the lead lists this file's
# SHA-256 in _lead/APPROVED.txt, as the second half of the owner's one command (R317 item 2): `bash
# docs/evidence/T-07b/build-e3b.sh HEAD && tools/loop/run-block.sh docs/evidence/T-07b/block-e3b.sh`. It boots E3's
# image e3 made by docs/evidence/T-07b/build-e3b.sh (the lab's policy with R340's part P1 and R342's two statements
# appended, enforced), two virtual CPUs, once: HAM started with E3's configuration file, then three rows on M1's f0.scn
# (e3a, e3b, e3c: F2 at tick 120, 150, 180; HAM asked to restart the controller through the launcher). The boot goes
# through docs/evidence/T-07b/e3b-run.sh (which checks its image against the build record and refuses a record that is
# not build_e3b=OK with trial=SAME, a2_sdp=PASS, e3_secpol=secure and R340's P1 with R342's two statements). Nothing is
# built here and nothing is deleted. The run folder is ~/t07b-scratch/e3b/runs/e3-<UTC>; E3's readout
# (docs/evidence/T-07b/e3/readout.py) comes after, in the builder's sandbox. The boot's QEMU runs under timeout 1200 s
# (the matrix run's own); the expected time is 2-4 minutes (block A run 2 took 48 s from start to end for its boot and
# one row; three rows here; UNVERIFIED). This block is E3's run (R328 item 1); R328 item 2's one re-run is not spent
# here.
# timeout: 1800
# uses: docs/evidence/T-07b/e3b-run.sh 969049df6bbea29c7508b4f5b2ccc9766a7bd230ae6ae3ca9661fc0629be5df8
set -u
say() { echo "block-e3b: $*"; }
stop() { echo "block-e3b: STOPPED: $*"; exit 1; }

[ -f docs/evidence/T-07b/block-e3b.sh ] || stop "run me from the repository root"
if compgen -e | grep -q '^GIT_'; then stop "a GIT_* variable is set (VS Code's terminal?): use the Ubuntu terminal app"; fi
! pgrep -x qemu-system-x86 > /dev/null || stop "a QEMU is already running"
say "HEAD $(git log -1 --format=%h)"
bash docs/evidence/T-07b/e3b-run.sh e3
rc_1=$?
echo "== block-e3b summary: e3b-run 1:e3 exit=$rc_1"
echo "== block-e3b end"
[ "$rc_1" = 0 ]
