# T-11 stop 5: the owner's builds (NEXT 100 item 3), and one question (Q-S5-1)

Builder stop note, committed with step 4 (NEXT 99 item 2, NEXT 100 item 2) on plant-2d, on the owner's R370 commit
`3db9304`. Step 4's records and their reading are in `docs/evidence/T-11/step4/notes.md`. Nothing under `target/`
changes after this commit unless a ruling says so.

## The owner's builds (a separate Ubuntu terminal at the repository root, not VS Code's)
```
. ~/qnx800/qnxsdp-env.sh
unset MAKEFLAGS
make target > build/t11/qnx-target.txt 2>&1; echo "exit=$?" >> build/t11/qnx-target.txt
make image PROFILE=lab > build/t11/qnx-image-lab.txt 2>&1; echo "exit=$?" >> build/t11/qnx-image-lab.txt
bash docs/evidence/T-11/build-t11.sh HEAD
```
- The first two are the plan's step 5 builds (A6's first clause; the policy compiles with T-11's part in the second),
  each recorded in one file as T-17's compile record was. The third is `build-t11.sh`, which builds, under
  `~/t11-scratch/step4/`, the 2D block's image (`t11-2d`) and Requirement 6.A's five matrix images (R370), and ends
  its record `~/t11-scratch/step4/records/build-t11.txt` with `build_t11=OK`, or stops at the first failure.
- If the second command's last line is not `exit=0`, the policy compiler may have refused the appended statement:
  that is a stop (R366 item 11). Send the file.
- The builder reads the three outputs after the owner sends them; none was run in the sandbox (no SDP licence there).

## The two blocks, for the lead to list in `_lead/APPROVED.txt`
| block | sha256 | uses | timeout |
|---|---|---|---|
| `docs/evidence/T-11/block-t11-2d.sh` | `028b9279886c33fabc8a77d86c7004652ec4da3178784c463370dcf181b4459f` | `docs/evidence/T-11/t11-run.sh` | 4000 s |
| `docs/evidence/T-11/block-t11-6a.sh` | `8d6016662a443cf795caeb6e7df208e871b839d12afa377ba4e06bac35e66e3d` | `docs/evidence/T-11/t11-run.sh` | 7800 s |

`t11-run.sh`'s sha256 is `0a79a015e5b1ddce608d8d49a4f5ec3a076368da418ee5527536a8179414bc1d` (each block's `uses`
line). After the listing, in the shell of the builds (the SDP loaded: the 6.A block decodes M5's kernel trace with its
traceprinter; the 2D block needs none), one at a time:
```
tools/loop/run-block.sh docs/evidence/T-11/block-t11-2d.sh
tools/loop/run-block.sh docs/evidence/T-11/block-t11-6a.sh
```
`run-block.sh --check-only` on each refused it only for not being listed (`step4/try.txt`).

## Q-S5-1: `c-stp` cannot show a heading change
**Fact.** The 2D block's row `c-stp` runs `steer_probe` on `fixtures2d/d-contact.scn`, which has `ticks_total=50`
(its line 3). `steer_probe`'s scripted S-turn commands +1000 mrad/s from tick 100 to 199 and -1000 from 300 to 399
(`target/tests/steer_probe.c:63-72`), so in that run every yaw rate it sends is 0 and the heading does not change.
The host test pins this: the heading's range is 1 rad within 1 % on d-aisle and d-turn and 0 on d-contact
(`tests/host/test_t11_probes.py` P2, green in `step4/green.txt`).
**What differs.** The plan's Q-P6 says the S-turn is scripted "so every 2D run shows a heading change whatever the
scene", and A6 asks the readout for "a turn's heading change for `steer_probe`". `steer_probe` is as the plan
describes it; the plan's expectation is wrong for this one row.
**Options.**
- **(a) Recommended:** keep the row as planned. The readout prints c-stp's heading change as 0 with the reason (the
  run ends at tick 50, before the turn's first tick, 100); the turn is shown by a-stp and t-stp. Nothing changes, so
  the owner's builds above can run now.
- (b) Start `steer_probe`'s turn earlier (for example from tick 10) so that d-contact's 50 ticks hold part of it:
  a change to `target/tests/steer_probe.c` and its tests in a new commit, red then green, before the owner's builds.
  This changes every steer_probe row's commands.
- (c) Drop c-stp from the block: a change to `t11_autorun.sh`, so to `build-t11.sh`'s staged image and both
  blocks' records, before the owner's builds.

Under (a) the builds above are final. Under (b) or (c) the builds wait for that commit.

## Recorded for the report
- R370: the 6.A boots are `t11-run.sh`'s with each controller's committed T-04b QEMU line (word diff printed before
  each boot), not `make matrix`'s last recipe line; the images are `make matrix`'s own three build steps.
- Run folders are `~/t11-scratch/runs/<image>-<UTC>` for both blocks (one run script); the readout copies what it
  reads into `docs/evidence/T-11/runs/` (R370).
- Q-S5-1 above, as the lead rules it.

## UNVERIFIED at this commit
The QNX compile (`make target`), the policy's compile (`make image PROFILE=lab`), the six scratch images, the
guests' output, `pidin`'s real output format (the memory figure), the version-3 replies' sizes on QNX, and every run
time. The try's stand-ins print made-up lines.
