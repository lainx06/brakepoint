# T-12b stop 14b: block L's boot, and the mutants' build in their scratch clone (NEXT 124 items 2 and 3)

Builder stop note, committed with step 14 in one commit on R401's `17bfebc`, plant-2d. Step 14's record is
`docs/evidence/T-12b/step14.md`. Nothing under `target/` changes after this commit unless a ruling says so (NEXT 124
item 2). Two facts differ from the plan and from R401's words; block C's files are committed and tried, block L's are
not written.

## Q-14b-1: block L cannot be the plan's one boot of the lab's own image

**The plan** (`docs/evidence/T-12b/plan.md:411-414`): "One boot of an image built by the lab's own `make` from the
step's commit (lab_test's standard autorun, `target/image/autorun.sh`), the enforcing policy, two virtual CPUs, 1 GiB,
TCG, no kernel trace. Rows: lab_test's C1-C9, L1-L3, D1, I1, I2 (`target/tests/lab_test.c:1377-1393`), then `--matrix
reference` M1-M5 (`:1398-1405`)."

**The facts** (files read at `17bfebc`):
1. The lab's standard autorun runs the matrix only in another image. Its `lab` case runs `lab_test "$D/bin"
   "$D/fixtures" "$D/out" "$D/ktrace-rows"` with no `--matrix` (`target/image/autorun.sh:127-128`); its `matrix` case
   runs `lab_test ... --matrix "$ctl"` (`:156-170`) in the matrix profile's image, which "holds only simd, runner,
   lab_test and that controller" (`:159`), made by `make matrix-ctl CTRL=<source> NAME=<name>` and `make image
   PROFILE=matrix` (`Makefile:673`, `:382`). No image the lab's own `make` builds runs both lab_test's lab rows and M1-M5.
2. The lab's own images are kernel-traced. `make image` stages `locks/ktrace` for the lab profile and
   `locks/ktrace-matrix` for the matrix profile as `stage/ktrace-rows` (`Makefile:483-506`, `:528`); today they hold
   `C6 C7` and `M5`; lab_test traces the rows named there (`target/tests/lab_test.c:1469`, `:789`) and the autorun dumps
   the traces (`target/image/autorun.sh:134-144`). "No kernel trace" holds for no image the lab's own `make` builds.

**Options.**
- **(a) Recommended:** two boots, each of an image the lab's own `make` builds from the step's commit, unchanged, one
  at a time: the lab image (`make image PROFILE=lab`: C1-C9, L1-L3, D1, I1, I2, with C6 and C7 traced as `locks/ktrace`
  says) and the reference matrix image (`make matrix-ctl CTRL=target/controllers/reference.c NAME=reference`, `make
  image PROFILE=matrix`: M1-M5, M5 traced as `locks/ktrace-matrix` says). Each run folder is a `lab-` or `matrix-` run,
  kinds the run gate knows (`host/a6_check.py:51-70`), so `host/a6_forms8.py` and checker-v8-pre judge them as they
  judge the committed lab runs, and the readout compares the traced rows' verdicts with the committed runs' as for the
  others. The images are built in the owner's command (R370), booted by a run script made from T-11's
  `docs/evidence/T-11/t11-run.sh` (which booted matrix images with their traces), one block command each (R372). The
  plan's "no kernel trace" becomes "the lab's own trace rows", stated in the readout.
- (b) One boot of a scratch image, block C's route: the lab image with an autorun that runs lab_test's lab rows and then
  `--matrix reference`, `stage/ktrace-rows` set to `none`. It keeps the plan's one boot and no trace, but it is not the
  lab's own image or autorun, and its run folder is no run kind the gate knows (block C's per-section judging, R401
  item 2, would then apply to block L too).
- (c) One boot of the lab's own lab image only: A6's matrix row (M1-M5) is left out of block L.

Each option keeps A6's readout lines (plan.md:415-420); (a) adds one `boot` line per boot.

## Q-14b-2: the mutants' copies are committed in their scratch clone before `make target`

**The ruling** (R401 item 1): "built for block C in a second scratch clone by the lab's own make target". Stop 14's
option (a) said how: "block C's build script copies them into a second scratch clone's `target/tests/`, runs the lab's
own `make target` there" (`docs/evidence/T-12b/stop-14.md:31-32`).

**The fact:** the lab's `make target` refuses a file under `target/` that is not HEAD's blob, an untracked file
included: `Makefile:319-323` refuses when `host/src_stamp.py tree` counts a mismatch, and an untracked file is `EXTRA`
(`host/src_stamp.py:38-44`, `:280-281`). The suite shows it on the real Makefile in every run:
`tests/host/test_t01c_build_chain.py:188-192` (T6, `target/sim/extra.c EXTRA`, refused). Stop 14 missed it. Copies
alone would stop block C's build at its `make target`.

**What step 14 does** (`docs/evidence/T-12b/build-t12b-c.sh`, step 3b): it commits the two copies in that scratch clone
only, on the step's commit, with a fixed author (`t12b-block-c`), and checks that the commit adds the two files and
nothing else, before `make target`. It then checks the clone's build stamp: `git_commit=` is the clone's commit,
`mutant=none`, no modified or untracked files, `src_blob_mismatches=0`, and each copy's `src_blob` line holds the blob of
`target/tests/mutants-t12b/<name>.c` at the step's commit. Only the two programs are taken from that clone. The try
(`docs/evidence/T-12b/step14/try-t12b-c.txt`, variant `no_mut_commit`) shows the build without that commit refused at
`make-target-mut`, its stand-in refusing as the Makefile refuses (`target/tests/quit_after_speed.c EXTRA`,
`target/tests/standstill.c EXTRA`).

**Options.**
- **(a) Recommended:** accept the commit in the scratch clone: the lab's own make target builds them, with the lab's
  qcc rule and flags, and the build record ties each program to the committed source by blob.
- (b) Build the two programs with the lab's qcc command line directly (the manifest's `qcc_flags`), as T-07's
  `docs/evidence/T-07/build-t07.sh` built its row driver (step 4), not by `make target`.
- (c) A committed patch through the Makefile's own mutant route (`MUTANT=`): its list `MUTANTS` is a lab build file,
  which R401 item 1 leaves unchanged in spirit ("GROUPS unchanged").

## Block C, for the lead to list in `_lead/APPROVED.txt` (if Q-14b-2 is (a))
| block | sha256 | uses | timeout |
|---|---|---|---|
| `docs/evidence/T-12b/block-t12b-c.sh` | `903501c554b9361065adcbe0dfd35a629447d3dc390e97f64414b81b0e9ba1b4` | `docs/evidence/T-12b/t12b-c-run.sh` | 4000 s |

`t12b-c-run.sh`'s sha256 is `562b785d532060ac6ff414bb0afe9c36b90f482d33930e0fe4297d9132b0fac4` (the block's `uses` line); `build-t12b-c.sh`'s is `74dbddb3094ae6584fcf37764b26ad1cfdd71ed660e039fd4501794d2611ef5e` and
`t12b_c_autorun.sh`'s `b27237d6ff50cc262dee6b148b8bdf35ea34420c50be91c454ce7572e563f058` (`docs/evidence/T-12b/step14/blocks.txt`).

**The owner's build** (a separate Ubuntu terminal at the repository root, not VS Code's; Docker Desktop quit; one
command at a time, R271):
```
. ~/qnx800/qnxsdp-env.sh
unset MAKEFLAGS
bash docs/evidence/T-12b/build-t12b-c.sh HEAD > build/t12b/build-t12b-c-console.txt 2>&1; echo "exit=$?" >> build/t12b/build-t12b-c-console.txt
```
It builds, under `~/t12b-scratch/block-c/` (refused if it exists), clone-ref's lab image (`make target`, `make image
PROFILE=lab`: the QNX compile of this commit, `lab_test` and `sim_test` with step 12's reader among them, and the lab
policy, unchanged since T-11), the unchanged-image trial, clone-mut's two programs (`make target` on the clone's commit
of the two copies), and the block's image `t12bc`; it records every command line, its exit status and its output (logs
in `~/t12b-scratch/block-c/records/build-t12b-c-logs/`), and ends its record `records/build-t12b-c.txt` with
`build_t12b_c=OK`, or stops at the first failure. The builder reads the console file and the record after the owner
says the build has ended; nothing of it ran in the sandbox but the try with stand-ins (no SDP licence there). An
`exit=` line other than `exit=0`, a record not ending `build_t12b_c=OK` or without `trial=SAME`, is a stop before the
block.

**Then, alone (R372), once the lead has listed it, in the same shell (the block needs no SDP):**
```
tools/loop/run-block.sh docs/evidence/T-12b/block-t12b-c.sh
```
run-block.sh refuses a block whose timeout (4000 s plus 60 s) would pass 23:50 New York time: start it by 22:42.

## What block C runs (plan section 7, "Block C"; R396 item 4; one boot)
| Row | Controller | Scenario | Fault |
|---|---|---|---|
| ss-f0, ss-f1 | standstill | `fixtures/f0.scn`, `f1.scn` | - |
| ss-f2 | standstill | `fixtures/f2.scn` | F2 at tick 250 |
| qs-f0, qs-f1 | quit_after_speed | `fixtures/f0.scn`, `f1.scn` | - |
| qs-f2, qs-f3 | quit_after_speed | `fixtures/f2.scn`, `f3.scn` | F2, F3 at tick 250 |
| qs-2d | quit_after_speed | `fixtures-t12b/qs-2d.scn` (2D, the goal 10 m ahead) | - |
| lb-d0, lb-d30, lb-d60, lb-d100 | logblock | `fixtures-t12b/lb-d<N>.scn` (f5's person, every log write replied N ticks late) | - |
| c7-whole | logblock | `fixtures/f5.scn` | - |
| c7-cut | logblock | `fixtures/f5.scn` | simd killed 3 s in (`slay -9 -f simd`, Q-C2 (a)) |
| f7-person | reference | `fixtures-t12b/f7-person.scn` (T-07's f7-p50t2 with f1's person) | F7 (hog at 50, 2 threads, ticks 200-349) |

Expected time UNVERIFIED: about 9 400 ticks of rows plus the boot and the dumps; T-11b's block, about 12 900 ticks
with the same dumps, ran 3 min 33 s. The readout after it is per section (R401 item 2), its first line saying the run
gate is not run and why; `c7-cut` is expected refused by its own row gate; nothing from block C is published (R187).
UNVERIFIED until the block: what the guest's programs print, whether `slay -9 -f simd` ends simd from the autorun
(root, type `default`: `target/secpol/lab-policy.txt:92-101` notes `signal` is root's by default), whether f7-person's
cycles are late (R396 item 4: reported as found, not forced), and the qcc compile of the two mutants (host gcc only,
`tests/host/test_t12b_mutants.py`).

## Compactions
This session: 2 (`step14/compactions.txt`), both automatic: 19:32:13Z at step 13 and 22:02:43Z at step 14. After the
second, R339's re-read (NEXT 124's copy, the card's rulings R392-R401, the whole resume note) ran at 22:07:20Z-22:07:31Z,
4.5 minutes late: block C's scenarios, the list changes, the mutant test and block C's first scripts were written
before it (step14.md section 8). Hand-off line: "compaction: auto 2 (step 13; step 14, its re-read 4.5 minutes late)".

## The lists
Step 14's files against the tests' lists (R388 item 2): `docs/evidence/T-12b/step14/lists.txt`, read in step14.md
section 7; the search of the step's files for a home path, the system's temporary folder or the login word: `SEARCH_TOTAL hits=0`.
