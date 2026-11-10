# T-01b card close (owner)

The owner re-ran `make target-test` outside the sandbox at `187a1bb`: run `runs/target-test-20261110T211922Z`,
COMPLETE, TESTS 15/15, all 20 expiry trials within [100, 120] ms. `python3 -I host/a6_check.py docs/evidence/T-01b/runs`:
A6 PASS (11 runs, 0 failed).

`acceptance-checks.sh` now reports two count failures: 15 run folders (expected 14) and 2 acceptance runs (expected
1). Both come from this extra owner run. Every other check passed, and the builder's run of the script at `187a1bb`
(`acceptance-checks.txt`) passed.

Lead ruling R30 (2026-11-10): the two count failures are caused by the owner's card-close run, not by a defect. The
script is not edited to pass. Its output is kept in `owner-close-checks.txt`.
