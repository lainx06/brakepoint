#!/bin/bash
# block: NEGATIVE TEST ONLY, never to be approved or run (P-01 item 5). It names part 1b's s01-rr-1b.sh, whose -icount
# lines carry sleep=off (R216), with part 1c's references: run-block.sh must refuse it (trial-1d.sh section 4).
# timeout: 60
# uses: docs/evidence/S-01/scratch-copies/s01-rr-1b.sh c3278523fd77c58b8934894628ff3cda0cedde61b9e80a88b8ab3447911982c3
# icount-ref: shift=$shift_v,rr=record,rrfile=$D/replay.bin$rr_opts
# icount-ref: shift=$shift_v,rr=replay,rrfile=$rec/replay.bin$rr_opts
# icount-var: shift
echo "this block must never run"
exit 1
