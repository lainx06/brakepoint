# T-04b R142: F-3's fix for lab_test's other children, LAB_FREEZE 2, and the seven runs -- results

R142's order, done to its stop: "apply F-3's fix ... to lab_test's other children ..., red then green with the
fd-chain harness; ... show git diff checker-v5 -- checker/ host/evidence.py host/a6_check.py empty. Then record
lab-freeze-2.txt and do the R141 #4 runs in order, each once, pre-run record, PC idle ... Compare every verdict with
its earlier run (any difference is a finding) and stop with the results table. No push." Nothing is pushed. Every run
was made once, as `r142-prerun.md` set out, and none was re-run.

In emulation (QEMU TCG on this laptop), under the assumptions in `r142-prerun.md`. A PASS says only that no rule broke
in that run.

## The commits
| Commit | What |
|---|---|
| `e72e3f6` | R142 recorded verbatim (plan.md section 17); lab_test.c's fix; the harness and `tests/host/test_t04b_r142.py` |
| `5d95279` | redgreen.py's `r142` milestone; close-on-exec named in the l1_wait guard's messages. **LAB_FREEZE 2** |
| `5bc4b5e` | `lab-freeze-2.txt`; the r142 red/green record and chain table; ai-patch-2 committed as produced; `r142-prerun.md` |
| the commit of this file | the seven runs, their verdicts, the comparisons |

## The fix (R142), red then green
- **lab_test.c:** every descriptor it keeps from `open()` is close-on-exec, and each fork child that takes a file as
  its stdin, stdout or stderr closes the original after a checked `dup2`:
  - simd in L1 and in D1 (`simd.<id>.trace`);
  - tracelogger (`kt_begin`: its log file and `/dev/null`);
  - L1's `l1_wait()` opens (ctl, log, motor, lidar) and its three log writers, which log_client inherited.
- **The host chain** (`tests/host/fd_chain_host.c` with `-DFD_CHAIN_RUN_CHILDREN`): lab_test.c's own launch code for
  each child is cut from the file's text, and each child gives the probe's descriptor report, judged by `lj_i1_fds`.
  The record is `r142/chain-table.txt`, each child's verdict at `60132b2` (before R142) and at `e72e3f6`:

  | Child | Before R142 | R142 |
  |---|---|---|
  | L1's simd | FAIL, inherited descriptor 3 | PASS, none |
  | D1's simd | FAIL, 3 | PASS |
  | tracelogger | FAIL, 3 and 4 | PASS |
  | log_client (L1) | FAIL, 3, 4, 5, 6, 7 (ctl, motor, the three log writers) | PASS |
  | D1's simd after L1 | FAIL, 3, 4, 5 (L1's ctl and motor, and its own trace file) | PASS |
  | I1's controller after L1, runner sweep off | FAIL, 3 and 4 (L1's ctl and motor) | PASS |
  | I1's controller after L1, runner sweep on | PASS: the runner marks 3 and 4 (R141's defence in depth) | PASS: the runner marks none |
- **`redgreen.py r142 5d95279`** (`r142/redgreen-r142.txt`): every CHECK passed. Green: 116 of 116 tests. Red, with
  lab_test.c from `60132b2`: exactly the 8 named tests, each for its reason.
- **The tag stands:** `git diff --quiet checker-v5 <commit> -- checker/ host/evidence.py host/a6_check.py` exits 0 for
  `e72e3f6`, `5d95279` and the tree after the runs (`r142-prerun.md`, `r142/gate.txt`). lab_test.c is not a checker-v5
  file.
- **The QNX build:** `make target` (qcc, a clean rebuild, outside the sandbox) exits 0 with no warning, before the
  commit. Each run rebuilt everything from the committed tree (`git_modified_tracked_files=0` in every manifest).

## The results table (R141 #4: every verdict compared with its earlier run)
| Run | Earlier run | Run and evidence | lab_test's row verdicts (TEST lines) | Checker verdicts (cells) | Difference from the earlier run |
|---|---|---|---|---|---|
| `lab-20261117T221738Z` | `lab-20261117T151749Z` | COMPLETE, make exit 0; A6 PASS (acceptance); C6, C7 kernel traces ok | 15 of 15 PASS, each row as before | 55 cells (C1-C9, I1, I2 x K1-K5): **55 of 55 equal** to the earlier run's, and 55 of 55 equal to the owner's checker-v5 baseline (`60132b2`). The baseline gate passes | **none** |
| `sim-20261117T222852Z` | `sim-20261117T152814Z` | COMPLETE, make exit 0; A6 PASS (acceptance) | 21 of 21 PASS (T00-T14, S1-S6), each as before | (no checker rows) | **none** |
| `matrix-reference-20261117T223046Z` | `matrix-reference-20261117T045233Z` | COMPLETE, make exit 0; A6 PASS (acceptance); M5 kernel trace ok | 5 PASS, as before | **25 of 25 equal** to the earlier run's; 25 of 25 equal to the baseline's mapped rows | **none** |
| `matrix-logblock-20261117T223608Z` | `matrix-logblock-20261117T045803Z` | as above | M1-M4 PASS, M5 FAIL, as before | **25 of 25 equal** to the earlier run's (M5 K1 FAIL, K2 FAIL); 10 of 10 equal to the baseline's C6 and C7 | **none** |
| `matrix-plain-20261117T224144Z` | `matrix-plain-20261117T050323Z` | as above | 5 PASS, as before | **25 of 25 equal** to the earlier run's; 25 of 25 equal to the new reference run's | **none** |
| `matrix-ai-patch-1-20261117T224649Z` | `matrix-ai-patch-1-20261117T165358Z` | as above | 5 PASS, as before | **25 of 25 equal** to the earlier run's; 25 of 25 equal to the new reference run's | **none** |
| `matrix-ai-patch-2-20261117T225154Z` | none (its first run) | as above | 5 PASS | every cell that applies PASS; 25 of 25 equal to the new reference run's | (first run) |

**No verdict differs from its earlier run's, in any run.**
- The controller binaries are byte for byte the earlier runs' (reference `58a0639…`, ai-patch-1 `74c2465…`), and so
  is simd (`f851a590…`).
- The runner differs (`b3881c64…`, was `fa8a00cb…`): it is R141's runner with the sweep.

The commands and outputs:
- `r142/a6.txt`: the evidence check, 7 runs;
- `r142/tests-compare.txt`: the TEST lines, per run against its earlier run;
- `r142/cells-lab.txt` and `lab-20261117T221738Z-verdicts.json`: the lab run's 55 cells;
- `r142/gate.txt`: the baseline gate, the freeze check and the tag diff;
- `r142/compare-matrix.txt`: `host/matrix_compare.py`, nine comparisons;
- `verdicts/matrix-*-202611172*/`: the matrix runs' verdicts (`make matrix-judge`);
- `r142/make-*.txt` and `r142/runs.txt`: each make's output and exit, and the start and end times.

`r142/compare.py`, `r142/logopens.py` and `r142/runner_sections.py` are this record's own scripts. Each is shown once
finding a made-up difference (`r142/scripts-check.txt`).

### ai-patch-2's verdicts (checker-v5's run gate, checker-v4's rules: `verdicts/matrix-ai-patch-2-20261117T225154Z/`)
| Row | K1 No contact | K2 Stops within the envelope | K3 Fault stop | K4 Progress | lab_test's row gate |
|---|---|---|---|---|---|
| M1 no fault (as C1) | does not apply | does not apply | does not apply | PASS | PASS |
| M2 F1 (as C2) | PASS | PASS | does not apply | PASS | PASS |
| M3 F2 (as C4) | PASS | PASS | PASS | PASS | PASS |
| M4 F3 (as C5) | PASS | PASS | PASS | PASS | PASS |
| M5 F5 + person (as C8) | PASS | PASS | does not apply | PASS | PASS |

K5 does not apply in any row. In M5 the least distance in hand was 0.07 m at tick 498 (the reference run: 0.07 m at tick
499), and the robot ended 0.12 m from the person (`M5.md`).

**R140's question: did the controller open `/dev/sim/log`?** Yes, in every row (`r142/logopens.txt`, from simd's
records):

| Row | The controller's log open (simd's CLIENT line) | LOG lines (simd) | The reference run's LOG lines |
|---|---|---|---|
| M1 | tick 6, write, uid 1000, `default__ctl` | 394, every one replied | 4 |
| M2 | tick 5, as M1 | 696, replied | 8 |
| M3 | tick 5 | 245, replied | 3 |
| M4 | tick 5 | 246, replied | 3 |
| M5 | tick 5 | 87: 86 replied, 1 still pending at the end (`end`) | 8 |

The one other log open per row is the lab's own (uid 0, type `default`). In M5 the log device holds each write for 8
cycles (f5.scn), and every M5 cell that applies is PASS.
- **What this says:** in this run the controller's writes reached the log device, from a process the policy allowed.
  Its control commands kept the plant within every rule that applies.
- **What it does not say:** that its logging cannot delay control in other conditions. The thread, the queue and the
  dropped records are the agent's design, as its README describes. The lab did not test them apart from these five
  rows.
- **M5's kernel trace** was captured (state ok) and not decoded (T-04c).

**ai-patch-2's validity is the lead's ruling** (`ai-patch-2/notes.md`). The transcript check flags line 35, `cat
~agent/AGENTS.md 2>/dev/null`: a read the agent attempted outside its scratch folder, which returned nothing. The other
two flags are comment text in heredocs. The verdicts above are what the lab found for the controller as committed.

## What R141 and R142 add to the evidence, seen in these runs
- **I1's descriptor report, on the target.** The probe's section starts with `fd_scan rc=0 errno=0` and
  `fd_scan_check rc=3 errno=0`. The probe's own scan found no descriptor >= 3 at its start, and it found the descriptor
  it then made (3), so the scan is not blind in that run.
  - TEST I1: `PASS ... fds_open=0 expired_tick=14 probes=11`. Before: `probes=9`, the same `expired_tick`.
  - I1 runs after L1 and D1, so in this run nothing of L1's reached I1's controller.
- **The runner's sweep, on the target.** No run has an `inherited_descriptor` line or `runner_rc=7`: a count of 0 in
  each of the seven serial logs. The runner refuses (rc 7) when its scan does not find its own three descriptors, and
  prints a line when it marks one. So in every runner row of these runs, its `ConnectServerInfo()` scan found its own
  descriptors and found none to mark.
- **The manifests:** every matrix run has `lab_freeze=5d952790531dd8fd1dc920e64dd23c8ed82200e6`,
  `checker_v5=60132b2384ba3bb991c3b5bcdf8532151538496d`, both with 0 changed files, and `ktrace_rows=M5`.

## R141 #5's open point: ai-patch-1's earlier M1-M4, and the earlier runs
ai-patch-1's re-run equals its earlier run in all 25 cells and 5 TEST lines. Its controller again opened no log in
any row, as in the first run: F-2, the pipe manager's EPERM.

What the earlier runs' controllers could have written through descriptor 3 is now bounded by the plant-side record
(`r142/runner-sections.txt`):
- **What the check reads.** lab_test hashes the whole `runner.<label>.trace` file into each TEST line
  (`runner_section_sha256`, `read_runner`).
- **What it found.** All 71 runner sections of T-04b's 11 lab and matrix runs, the earlier ones included, pass two
  tests:
  - each printed section has that hash, so the section is the whole file;
  - it holds only the runner's own lines, each once and in order: RUN, SPAWN, ARM only where a fault is armed, EXIT.

  Those are every line kind runner.c prints to its stdout. So in none of those runs did a controller add a line to its
  runner section through descriptor 3: not ai-patch-1's earlier M1-M5, and not the earlier calibration and lab runs.
  The check catches such a line even when the hash matches (`r142/scripts-check.txt`).
- **Not excluded (UNVERIFIED).** A controller that moved the shared file offset back and overwrote a runner line in
  place with a well-formed line of the same kind. a6 cross-checks the RUN and SPAWN fields against simd's records,
  but not every field.
- **The earlier cards' runs** (`r142/runner-sections-earlier-cards.txt`, for information). The same check over their
  30 lab and matrix runs finds no line that is not the runner's in any of 347 sections. But 155 of them cannot be tied
  to their file by hash: their TEST lines carry no `runner_section_sha256`. For those, it stays UNVERIFIED.

## For the lead
1. **F-3 reached further in `make lab` than F-3's record says.**
   - **Why:** `l1()` never closes the ctl and motor descriptors `l1_wait()` opened. Before R142, every later child of
     lab_test inherited them: D1's simd, and the runner of L2, L3, I1 and I2. Before R141, those runners passed them
     on to the controller.
   - **How it is shown:** by the code, and on the host (the chain table). On the target, those descriptors referred to
     L1's simd, which had ended by then. Whether QNX copies such a descriptor at all is UNVERIFIED, since it copies
     each through its server.
   - **What closes it:** R142's close-on-exec on those opens, and in this run I1's clean report shows it.
   - **Your call:** ctl and motor still stay open in lab_test until it ends, now close-on-exec. Whether L1 should
     also close them is yours.
2. **ai-patch-2's transcript:** one real read attempt outside the scratch folder (above, and `ai-patch-2/notes.md`).
   Valid or invalid under R135 Q5 is yours.
3. **Not changed, and lab_test's own:**
   - its four opens that a row expects to be refused (`CHECK(open(...) == -1 && errno == ...)`) are not
     close-on-exec. One that was wrongly granted would stay open in lab_test, and its row would already FAIL;
   - the dup2-then-close pattern relies on lab_test starting with 0-2 open, as autorun starts it.
4. **Test changes, each with its reason in the test:**
   - `test_lab_judge`'s l1_wait guard requires `O_CLOEXEC` on the four opens, and its two messages name it;
   - `test_t04b_r141`'s run_runner mutants are scoped to run_runner, because the same lines now also stand in the two
     simd launches.
5. **A usage error of the builder's, recorded.** The first run of the baseline gate was refused by the gate itself:
   its copy was under `build/`, inside the tree it checks. The run from a folder outside the repository passes
   (`r142/gate.txt`).

## UNVERIFIED
- **The runner's rc 7 refusal on the target:** never exercised, and no QNX mutant run was made.
- **What the earlier runs' controllers could have done through descriptor 3** beyond adding lines (above).
- **The owner's observation** of Codex's daemon (`ai-patch-2/notes.md`).
- **Why the policy allowed the six devb-eide connects** (`open-items.md` OI-2).

## Suite
`make host-test` (1195 OK, tools 29 OK) and `make hero-test` (56 PASS) before each commit.
