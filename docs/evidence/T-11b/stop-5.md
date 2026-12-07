# T-11b stop 5: the owner's build and the block (NEXT 105 item 4)

Builder stop note, committed with step 5 (plan section 10 step 5) on plant-2d, on step 4b's commit `6ce6646`. Step 5's
records and their reading are in `docs/evidence/T-11b/step5/notes.md`. Nothing under `target/` changes after this
commit unless a ruling says so (NEXT 105 item 4).

## The owner's build (a separate Ubuntu terminal at the repository root, not VS Code's; Docker Desktop quit)
One command at a time (R271):
```
. ~/qnx800/qnxsdp-env.sh
unset MAKEFLAGS
make target > build/t11b/qnx-target.txt 2>&1; echo "exit=$?" >> build/t11b/qnx-target.txt
bash docs/evidence/T-11b/build-t11b.sh HEAD > build/t11b/build-t11b-console.txt 2>&1; echo "exit=$?" >> build/t11b/build-t11b-console.txt
```
- The third is A6's first clause, the QNX compile of this commit (`reject_probe` is compiled with qcc there for the
  first time; the sandbox compiled it with the SDP's `ntox86_64-gcc` only, `step5/compile-try.txt`).
- The fourth is `build-t11b.sh`, which builds, under `~/t11b-scratch/step5/` (refused if it exists), the clone's lab
  image (`make target`, `make image PROFILE=lab`, which compiles the lab policy, unchanged since T-11), the
  unchanged-image trial, and the block's image `t11b` (the lab image with `t11b_autorun.sh` and `fixtures-t11b/`), and
  ends its record `~/t11b-scratch/step5/records/build-t11b.txt` with `build_t11b=OK`, or stops at the first failure.
- The builder reads the three outputs (the two files under `build/t11b/` and the build record) after the owner says
  the build has ended; none was run in the sandbox (no SDP licence there). If either `exit=` line is not `exit=0`, or
  the record does not end with `build_t11b=OK` and hold `trial=SAME`, that is a stop before the block.

## The block, for the lead to list in `_lead/APPROVED.txt`
| block | sha256 | uses | timeout |
|---|---|---|---|
| `docs/evidence/T-11b/block-t11b.sh` | `24d2dcb3b5467547b7210dd6336b31439c66a2889223195b191a59f88b87cd75` | `docs/evidence/T-11b/t11b-run.sh` | 4000 s |

`t11b-run.sh`'s sha256 is `5ef33a2514db2b663cf403bd6c4b9f0c9758f5cb0016d5e90e551214c64d07b2` (the block's `uses`
line). After the listing and the build above, alone (R372), in the same shell (the block needs no SDP):
```
tools/loop/run-block.sh docs/evidence/T-11b/block-t11b.sh
```
run-block.sh refuses a block whose timeout (4000 s plus 60 s) would pass 23:50 New York time: start it by 22:42.

## What the block runs (plan section 6's rows, one boot)
| Row | Controller | Scenario | What the readout takes from it |
|---|---|---|---|
| a-ref1 | reference | `fixtures-t11b/b-1d.scn` (1D, 3000 ticks, seed, log 0 .. 20 + one override, lidar 1 .. 8 + one) | d_n, L_k |
| a-ref2 | reference | `fixtures-t11b/b-2d.scn` (d-aisle's keys + allowances) | the scan sharing L_k in the 2D form |
| a-lb | logblock | `fixtures-t11b/b-1d.scn` | delays on a blocking writer (information) |
| p-5 | contract_probe | `fixtures-t11b/b-2d.scn` | each motor reason's REJECT beside the probe's own lines |
| flood | reject_probe | `fixtures-t11b/b-flood.scn` (2D, 400 ticks) | 4096 kept, `reject_total` = the refusals made |
| c-4 | reference | `fixtures/s1.scn` (contract 4) | the contract-4 new form (Q-L2) |

The flood row's runner runs in the background while `pidin` samples simd's memory every second (T-11's long row
sampled every 5 s; the flood row is about 4 s of guest time). The probes' own lines are dumped with `od`, as T-11's
contract_probe rows were.

## For the lead
- **A2 (from step 4b):** `doc_check.py` takes R375's sentence as a named list (`R375_LINES`), on the R379 precedent;
  a builder's choice, flagged in `step4b/notes.md`, "A2".
- **reject_probe was not run on the host:** T-11's probe shim answers only the motor and the scan. Its lines are first
  seen in the block; a fault in the probe would show there as lines that do not match the REJECT records.
- Step 5's tries found faults only in the tries' own inputs (listed in `step5/notes.md`), none in what is committed.

## Compactions
Five automatic compactions in this session, at steps 2, 3, 4, 4b's start and 5 (`step5/compactions.txt`).

## UNVERIFIED at this commit
The QNX compile of `reject_probe` with qcc, the image, the guest's output (the probes' lines, REJECT on QNX, whether a
0-byte write reaches simd), `pidin`'s real output and simd's memory figure, and the run time. The try's stand-ins
print made-up lines.

## After the block
Step 6 (plan section 10): the readout (`recompute.py` on each row's section, the REJECT counts, the probes' lines
against the REJECT lines), `paths_check.py`, the baseline gate, both identities and the report.
