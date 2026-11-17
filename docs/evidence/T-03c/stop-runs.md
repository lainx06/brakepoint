# T-03c R131 #3 / R129: the five runs and the after-run steps -- stop for the lead

R131 #3: "After the fix and the full suite: the five runs from the start ... Then the rest of R129 ... and stop with
the results table. Nothing in tests/baseline/, no tag, no push." All of it is done, and the builder stops here.
Nothing was written in `tests/baseline/`, no tag was made, and nothing was pushed. Every count below comes from a
listing made for this file (the commands are in the records named).

## R131 #1 and #2, before the runs
- **Docs first** (`13ff590`): the CLIENT line's `access=<r|w|rw|none>` in `docs/trace-format.md`, the row gate's
  CLIENT form in `docs/checker-rules.md`, and the user probe stated uninformative on QNX 8.0 (R131 #2) in
  `docs/trace-format.md` and `docs/isolation.md`.
- **Code** (`38e41ef`): the printer (`sim_core.h`), lab_test's reader (`sim_trace_read.h`), a6, and checker-v3's row
  gate (`evidence_in.py`). Tests cover a no-access open (the core given access 0, as simd's `witness_open` passes it
  for a stat); the reader, a6, the row judge and the row gate taking `none`; and `?`, `rwx`, `nonex`, `NONE` and an
  empty value being refused.
- **Records** (`4f0f6c2`):
  - `redgreen-r131.txt`: 292/292 green; on the code of the stopped run 1, exactly the 9 listed tests fail, each for
    its reason; 23 CHECK PASS.
  - `mutants-r131.txt`: 45 CHECK PASS. M131a (`access=?`, the run-1 line) and M131b (`access=rwx`) are refused by a6
    and by lab_test's reader; M131c (the printer's `none` undone) is caught by the no-access open's host test.
  - `compile-check-r131.txt`: PASS.

## The results table
| # | Run | Pre-run record | Run commit | Expected | Observed | a6 | check-run |
|---|---|---|---|---|---|---|---|
| 1 | `make lab` `lab-20261116T222413Z` | `6fc3d7f` | `327078a` | 15/0/0, COMPLETE, DONE rc=0 | 15/0/0, COMPLETE, DONE rc=0 | PASS (acceptance) | PASS |
| 2 | `make sim` `sim-20261116T224747Z` | `1302f25` | `86bbf7c` | 21/0/0; no CLIENT, no DENIED | 21/0/0; 0 CLIENT or DENIED lines | PASS (acceptance) | PASS |
| 3 | m22 `lab-m22-20261116T230230Z` | `128dff7` | `8af38d6` | 14/1/0: C9 FAIL `f4_unapproved_client_got_the_motor` | 14/1/0: C9 FAIL `f4_unapproved_client_got_the_motor uid=1000 type=default__unapproved` | PASS (record only) | PASS |
| 4 | m23 `lab-m23-20261116T232547Z` | `e26cf40` | `a607daf` | 2/1/12, reasons per row | 2/1/12, every row's reason as recorded | PASS (record only) | PASS |
| 5 | m24 `lab-m24-20261116T234710Z` | `c98e4c1` | `3754e84` | 14/1/0: I2 FAIL `i2_escaped_child_not_gone` | 14/1/0: I2 FAIL `runner_says_user_not_gone ... i2_escaped_child_not_gone pid=1150999 escaped_gone=0` | PASS (record only) | PASS |
|  | (stopped attempt) `lab-20261116T212748Z` | `98463ac` | `d0792ed` | 15/0/0 | 14/0/1, I1 on `CLIENT ... access=?` | FAIL | PASS |

Each run was made once, outside the sandbox, with the SDP environment sourced, from a clean tree. Each committed run
message lists the checks against its pre-run record. On run 1 (all as recorded):
- I1's stat is `CLIENT 3 device=log access=none pid=1126422 uid=1000 gid=1000 type=default__ctl`.
- Every other CLIENT line is `uid=0 gid=0 type=default` (no `unknown_client`).
- C9: `denied=32 held0=16 held1=16 denied_ctl=0`.
- The probe and fork section hashes equal TEST I1's and TEST I2's.
- I2: `escaped_pgid=1150999`, `controller_pgid_seen=1150998`, `escaped_gone=1`, and the child's CLIENT line.
- `controller_pgid_seen` equals SPAWN's group on all 13 rows.
- `sshd pids: none`.

| After the runs (R129) | Result | Record |
|---|---|---|
| checker-v3 on run 1 against the owner's 55 cells (`4552fdc`) | cells compared 55, equal 55, differing 0 | `compare-lab.txt` |
| Evidence mutants on run 1: M114a, M115a, M115b, M117a | 18 CHECK PASS. Controls: a6 exit 0, K5 PASS, the row judge PASS on C9, CLIENTS-C1 and I2ESCAPE. Each mutant is refused by a6 and by lab_test's row judge; M117a also by K5's row gate | `evidence-mutants-run2.txt` |
| `kill(-1, 0)` (R128 #6, recorded only) | `user_probe_rc=0 user_probe_errno=0` on all 51 EXIT lines of the four lab runs (13, 13, 12, 13), and on the 13 of the stopped attempt. Uninformative on QNX 8.0 (R131 #2): it cannot tell the helper itself from a leftover process. In m24's I2, a uid-1000 child did survive (`escaped_gone=0`), and the value is the same 0 as on rows with nothing left. In m23's I2, the surviving child runs as root, which a uid-1000 `kill` cannot reach. Whether QNX counts the caller is UNVERIFIED | the runs' `serial.log` |
| `owner-baseline.md` with `--guard target/include/lab_judge.h` | proposal: 55 cells equal to `4552fdc`'s; 18 guarded files, every file of the gate's `REQUIRED`; 13 run files; 18 620 bytes | `proposed-baseline.json`, `owner-baseline.md` (`dc2e7e4`) |
| Its rehearsal in a throwaway clone | every CHECK passed. Step 1 `SAME`; step 2's commit; step 3's gate `exit=0` with 32 of 32 (`52c59b5`), 8 of 8 (T-05 matrix) and 55 of 55 (`4552fdc`) cells equal, no `GATE FAIL` line. Before step 2, the T-03b baseline's gate fails at that commit (12 findings: the six guarded files T-03c changed, each in HEAD's snapshot and in the working copy) | `gate-trial.sh`, `gate-trial.txt` |

## Deviations and findings, for the lead
1. **A tracked file edited during run 1 of 5.** The builder broke the lesson "never edit a tracked file between a build
   and its run". While run 1's QEMU ran, `docs/evidence/T-03c/evidence_mutants.py` was edited (17:24:58 local). The
   image (17:24:11) and the deploy manifest (17:24:13) had already been written, and the file is not in the deploy
   manifest. The change was saved under `build/notes/`, the file restored before run 1's commit, and the change
   re-applied after the five runs. Nothing tracked was edited during runs 2-5. Stated in `327078a` and
   `sim-prerun.md`. Whether run 1 stands is the lead's call.
2. **Plan section 7's m22 row was corrected before the run** (`m22-prerun.md`). C9 does not also note R120's
   INCONCLUSIVE reasons: `common()` returns at the witness FAIL, before `lj_judge_c9`. The verdict is the same, FAIL.
3. **m23's reasons were written from the code before the run** (`m23-prerun.md`), and all were observed:
   - I1 is INCONCLUSIVE `runner_section_missing_or_unended`: the root probe's SIGTERM ends the runner, as in T-03b.
   - I2's FAIL is `runner_says_user_not_gone`, with the uid-0 CLIENT note under it (R119). Unlike T-03b, the line has
     no `i2_escaped_child_not_gone`: `row_i2` returns at `common()`.
   - L2 is INCONCLUSIVE (`simd_witness_not_ctl_user ... device=log`): R115's stricter catch, as plan section 7 says.
4. **`checker-v3-approval.md` was missing.** `docs/checker-rules.md` has named it since milestone 1, and plan section
   6 listed it. It is written now (`dc2e7e4`): the accepted rulings verbatim, the commits, and the 12 required files'
   hashes at `38e41ef`.
5. **Not changed, for a ruling:**
   - `checker/report.py` writes `"card": "T-03b"` into every baseline as a constant, so T-03c's proposal says T-03b.
     The file is unchanged since checker-v2, and the gate does not read the field.
   - `docs/checker-rules.md`'s checker-v3 paragraph names R117, R118 and R125 Q5 only. It leaves out the row gate's
     CLIENT form (R115 with R125 Q3, R131 #1), which is documented further down. Changing either file now changes a
     guarded file after the runs.
6. **`evidence_mutants.py run2` had no row-judge control at first.** A judge that always answered INCONCLUSIVE would
   have "caught" every mutant. The control (PASS on each unedited section) was added before the record was made.

## Not done here (plan section 8, after the owner's step)
- The owner's steps 1-4 of `owner-baseline.md` (baseline commit, gate, tag `checker-v3`).
- `acceptance-checks.sh` and `acceptance-checks.txt` (plain shell).
- `report.md` per the WORKFLOW template, with:
  - R121's correction of T-03b's sentence;
  - the stale m24 sentence of T-03b's `mutation.md`;
  - R124's limits;
  - the not-ruled items;
  - deviation 1 above.
