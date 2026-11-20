# S-01 stop 1: parts 2, 3 and 4 (reading only)

Builder: Opus 5.5 / high. Plan: `plan.md` (lead's OK and rulings R209). Nothing was built, booted or run on the
target; no tracked file outside `docs/evidence/S-01/` changed (`git diff --quiet HEAD -- locks tests checker host
target Makefile docs/tasks CLAUDE.md` exit 0).

| Part | File | Result |
|---|---|---|
| 2 SDP inventory (A2) | `sdp-inventory.md`, output `sdp-inventory.txt` (`bash docs/evidence/S-01/scripts/sdp_inventory.sh`, exit 0) | every item has a path or "absent" with its command |
| 3 timing records (A3) | `timing-records.md`, output `timing-records.txt` (`python3 -I -B docs/evidence/S-01/scripts/timing_records.py ...`, exit 0) | per-cycle lateness is recorded (`wall_ns` on every TRACE line); the deadline is not recorded but can be reconstructed; eight gaps listed |
| 4 allowances (A4) | `allowances.md`, listing `allowances-scenarios.txt` | 21 allowance rows; 12 controller items, each labelled "candidate"; the R209 per-reply finding stated |

## Findings for the lead (each with its evidence in the part file)
1. **HAM is absent from the installed SDP**: no `ham`, no `libham*`, no `ha/ham.h`, and no package among the 225
   installed. Only its documentation is installed. F8 can't be built from this SDP as installed.
2. **No API named "process introspection"** in the installed headers or help. The closest mechanism is `/proc`'s
   `DCMD_PROC_*` (`sys/procfs.h`).
3. `libtraceparser` exists for the **target only**: no host library.
4. `libsecpolev` (header with 15 functions), `secpolgenerate` (target) and the procmgr process create/death events are present.
5. **Per-reply log delays can't be produced today** (R209): one `log_latency_ticks` per run (`sim_core.h:428`). The
   lidar's age has the same limit (one `lidar_latency_ticks` per run).
6. The **lateness against simd's deadline** (`wall_k − d_k`) is recomputable from `wall_ns` alone. It reads a late
   cycle without the false "early" cycle that the documented measure shows after it (M4, cycles 202-203).
7. **Controller candidates** worth a run under legal limits:
   - C1-C4: a brake limit assumed to be 2000 mm/s², and a 50 ms reaction allowance that ignores lidar latency up to
     50 ticks;
   - C5-C8: no reopen after EXPIRED, and staleness counted in wall-time loops (both progress candidates).
   Each is a candidate only.

## Blocking: the full suite fails at HEAD, so nothing is committed yet
`make host-test` fails with 9 failures and 2 errors, the same 11 tests in both runs (`stop1-suite.txt`). All 11 come
from `locks/card = S-01` (lead's `ea1f2a2`):
- `checker/check.py baseline` refuses a card not of the form `T-NN` (`CARD_RE`, `checker/check.py:129`, R132 #4);
- `test_qemu_run`'s card test requires `^T-[0-9]{2}[a-z]?$`.

The same 11 fail on a clean clone of HEAD (`fca7874`). In that clone, with `locks/card` set to `T-04d` and committed
there (clone only), all three modules pass: 80 + 8 + 63 tests. CLAUDE.md requires the full suite before every
commit. The builder may not change `locks/`, `tests/` or the checker, and this card forbids it. So the plan's
commit and this stop's commit wait for the lead's ruling.

`check.py matrix` (part 1's checker step) does not read `locks/card` (`checker/check.py:166-176` read it only for
`baseline`). So part 1 is not affected.

Not run this session: the tools suites (`docs/evidence/T-04b/tools`, `docs/evidence/T-04d/tools`) and `hero-test`,
because `make host-test` stops at its first failing step (UNVERIFIED).

## Question for the lead
How should S-01 commit while `locks/card = S-01` fails the suite? For example: (a) commit with the 11 known failures
recorded in `stop1-suite.txt` (a stated exception); (b) the lead or owner changes `locks/card` back to a T-form card,
or changes the card-id rule to accept `S-NN` (a lab/checker change, outside this card); (c) something else.

## Deviation from the plan
The read-only scripts are in `docs/evidence/S-01/scripts/`, not a `tools/` folder. `make host-test` runs every
`docs/evidence/*/tools` folder and fails one with no tests ("an empty test set never passes",
`tests/host/run.py:22`).

## Resolution
R211 (`docs/tasks/S-01.md`, lead commit 4dd848c): spike cards take no lock; `locks/card` is back to `T-04d`. The
findings above are accepted and carried into the spec as listed there. The suite is re-run before the stop-1 commit
(`stop1-suite-r211.txt`).
