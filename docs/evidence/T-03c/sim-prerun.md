# T-03c R131 #3, run 2 of 5: `make sim` -- pre-run record

Written and committed before the run. One run, once, outside the sandbox, SDP environment sourced, PC idle, no push.
A result that differs from the expectations below is recorded as it is and reported as a finding. R131 #3 keeps R129's
stop rule for run 1 only. A later run that differs from its expectations is recorded and committed as it came, and
reported at the stop with the results table; it does not change the code.

## State before the run
- Code `38e41ef` (R131 #1). HEAD is the commit that adds this record: docs only on top of `327078a`, the commit of
  run 1. The tree is clean once this record is committed.
- Run 1 of 5, `lab-20261116T222413Z` (`327078a`): COMPLETE, `TESTS total=15 pass=15 fail=0 inconclusive=0`, DONE
  rc=0, a6 PASS (acceptance), `evidence.py check-run` PASS. checker-v3 against the 55 cells comes after the five runs
  (R129's order).
- **Deviation during run 1, for the lead.** While run 1's QEMU was running, the builder edited the tracked
  `docs/evidence/T-03c/evidence_mutants.py`, breaking the lesson "never edit a tracked file between a build and its
  run". The edit was at 17:24:58 local; the image (17:24:11) and the deploy manifest (17:24:13) had already been
  written, and the file is not in the deploy manifest. The change (adding the run2 mutant set) was saved to `build/notes/` and the file restored to HEAD
  before run 1's commit. Until the five runs are done, nothing tracked is edited while a build or run is in progress.
- The last sim run, `docs/evidence/T-03b/runs/sim-20261116T160550Z` (`e3190c3`), had 21/21 and no CLIENT or DENIED
  line. Since `e3190c3`, ten files under `target/` have changed: `boundary_probe.c`, `forking_controller.c`,
  `unapproved_client.c`, `lab_f4.h`, `lab_judge.h`, `sim_core.h`, `sim_trace_read.h`, `runner.c`, `simd.c` and
  `lab_test.c`. simd, sim_core.h and sim_trace_read.h are used by sim_test too, so this run rebuilds and runs them.
- Host tests at `327078a`: `host-test: PASS (1072 tests, 0 skipped)`, `hero-test: PASS (56 tests, 0 skipped)`.
- Disk and memory: `df -h --output=avail .` -> `930G`; `free -g` -> 19 total, 17 available.

## The command
```
. ~/qnx800/qnxsdp-env.sh; timeout --kill-after=30 1500 make sim > build/console/t03c-sim.txt 2>&1
```

## Expected (fixed now; plan section 7)
| Item | Expected |
|---|---|
| Suite | COMPLETE; `TESTS total=21 pass=21 fail=0 inconclusive=0` (T00-T14, S1-S6); DONE rc=0 |
| a6 | PASS (acceptance) |
| Policy-dependent lines | no policy in the sim image, so no CLIENT line and no DENIED line in serial.log (`witness_open` records nothing when there is no type name) |
| `evidence.py check-run` | PASS |

## After the run
Check the manifest, `evidence.py check-run`, a6, the items above. Commit the run folder by explicit path, then the
m22 pre-run record.
