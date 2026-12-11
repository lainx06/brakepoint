# T-12b stop 14: where the two mutants live, and how block C's rows are judged

Card `docs/tasks/T-12b.md` (R392, R394-R400). NEXT 123 item 3 (step 14 up to its stop: the two mutants, R394 item 14;
`target/tests/fixtures-t12b/`; blocks C and L) and item 5 (a result that differs from the plan or a ruling: commit what
is done, write the facts here, hand off, stop). Base: HEAD `180bbe7` (step 13). Nothing of step 14 is written yet: no
file under `target/` changed, no block script exists. Two questions, each with the facts that raise it.

## Q-14-1 The plan's paths would stage both mutants in every lab image, not "only in block C's image"
**The ruling.** R394 item 14 (Q-M1 (a)): "`quit_after_speed.c` is `reference.c` with one marked hunk, headed DELIBERATE
MUTATION; `standstill.c` is new code; both staged only in block C's image, never in a matrix list". The plan names the
paths `target/tests/standstill.c` and `target/tests/quit_after_speed.c` (`plan.md:309-310`, section 4's target table)
and block C's build "stage the programs, PROGS as :47 with `standstill` and `quit_after_speed` added" (`plan.md:425-428`).

**The facts** (the Makefile at HEAD, read):
- `Makefile:113`: `override GROUPS := hello features sim tests`; `make target` compiles every `.c` file directly in each
  group folder (`Makefile:333` and `:346`: `for c in "$$src/$$g"/*.c`), so a new `target/tests/<name>.c` becomes the
  program `build/target/bin/<name>` of every lab build from that commit on.
- `Makefile:434`: an image of any profile but `matrix` stages every built program (`cp -p $(BIN)/* $(STAGE)/bin/`).
  Block C's image is built on the lab profile's image (T-11b's route: `make target`, `make image PROFILE=lab`,
  `docs/evidence/T-11b/build-t11b.sh:193-195`), and so is block L's (`plan.md:411-413`, the lab's own `make`).
- So with the plan's paths both mutants would be in `/data/crashlab/bin` of block L's image and of every lab image
  built after the step's commit, not only block C's: the ruling and the plan's paths cannot both hold. Nothing in the
  lab runs them there (no lab_test row or matrix list names them), but they would be staged.
- The build loop reads only the files directly in a group folder (`Makefile:333`); `target/tests/` already holds
  folders it does not compile (`fixtures/`, `fixtures2d/`, `fixtures-t11/`, `fixtures-t11b/`). `host/matrix_input.py:42`
  finds a lab program by `target/*/<name>.c`, one level only.

**Options.**
- **(a) Recommended:** the two sources in a folder of their own under `target/tests/` (for example
  `target/tests/mutants-t12b/standstill.c` and `quit_after_speed.c`: still "fresh code in `target/tests/`", card item
  3), which no lab build compiles; block C's build script copies them into a second scratch clone's `target/tests/`,
  runs the lab's own `make target` there (the SDP's make, the lab's qcc rule and flags, `Makefile:346-352`), and stages
  only those two binaries into block C's scratch image beside the unchanged clone's programs, each hashed in the build
  record; host tests: the marked hunk is the only difference from `reference.c`, both compile on the host as the T-11
  probes do (`tests/host/test_t11_probes.py:30`), and no lab build or matrix list names them.
- (b) The plan's paths, `target/tests/standstill.c` and `quit_after_speed.c`: both staged in every lab image from the
  step's commit on (block L's included), never run there; R394 item 14's "only in block C's image" read as "run only
  in block C".
- (c) The plan's paths and a Makefile change that leaves them out of the lab profile's staging: the Makefile is the
  lab's build (pinned by the build-chain tests); a change there for two calibration programs is wider than the step.

## Q-14-2 How block C's rows are judged: the run gate has no runner-direct run kind
**The plan.** Block C's autorun runs the runner directly, as T-11b's does (`plan.md:428`,
`docs/evidence/T-11b/t11b_autorun.sh:5-7`); its readout prints each row's verdict beside its expected one
(`plan.md:430-436`); c7-cut is C7's case with its capture ended before `ticks_total` by the block (Q-C2 (a)), whose K2
turns INCONCLUSIVE ("incomplete"). The plan does not say which of D2.1's steps judge a block C row.

**The facts.**
- The run gate (`host/a6_forms8.py` over `host/a6_check.py`) knows the lab's run kinds: the simulator's `sim-` runs,
  lab runs (`lab-`: lab_test's C1-C8, L1-L3, D1; C9, I1, I2 from T-03b) and matrix runs (`matrix-`: lab_test's M1-M5)
  (`host/a6_check.py:51-70`, its table `:119-173`). A boot whose rows the runner runs directly, without lab_test, is none of them; no committed full serial
  log of such a boot exists to try it on (T-11's and T-11b's runs are committed as excerpts only).
- The run gate refuses a run as a whole when one section is cut short: step 13's m16-trunc (`step13/readout.txt`):
  "the run gate did not accept run lab-m16-20261113T150254Z as an acceptance run (a6 exit 1)" on every rule. So if the
  gate judged block C's boot, c7-cut's cut section would also make the other rows' cells INCONCLUSIVE.
- Step 13 judged T-11b's runner-direct rows (and T-07b's, T-11's) as T-12's A8 judges an excerpt: the tie (run.txt,
  manifest, build record), then `check.gate_row` (D2.1 step 2) and `check.judge_row` (steps 3-7) per section, with the
  ancestry answer from `host/a6_forms8.py`; step 1 (the run gate) not run (`step13.md` section 1, path `excerpt`).

**Options.**
- **(a) Recommended:** block C's readout judges each row as step 13's `excerpt` path does (A8's per-section route), on
  the whole serial log of the boot, the tie made from block C's own build record and run folder; the readout says
  that step 1 is not run on these rows and why; c7-cut's cut section is refused by its row gate (no SUMMARY), its cells
  INCONCLUSIVE with that reason, and no other row is touched.
- (b) Block C in two boots (the 20 rows, then c7-cut alone) judged by `check.py matrix`: needs a run kind for runner-
  direct boots in the run gate (a change to `host/a6_forms8.py` this step does not plan), and the c7-cut boot is then
  refused as a whole, by the gate, not by K2's own "incomplete".

## What happens next
On the ruling: step 14 as the plan's section 7 and the answers say (the mutants with their host tests,
`target/tests/fixtures-t12b/` with the grammar lists named in the same commit, blocks C and L tried in the sandbox),
committed, then handed off with the owner's build commands and each block file's sha256 for the lead to list.
`docs/trace-format.md`'s "learn it in T-12" line is left for the swap commit (NEXT 123 item 4).
