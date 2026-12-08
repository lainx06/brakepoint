# T-12 step 3: rule 9 by form (NEXT 108 item 2; R385; plan section 8 step 3)
Card `docs/tasks/T-12.md` with R384 and R385. Builder: Opus 5.5 / xhigh, the session of the plan and steps 1-2;
compactions so far: 4, all automatic (`step2.md`), none during this step.

## What this step adds
- `host/a6_forms8.py`: `replay_problems`, rule 9 by the section's form. A committed-form section goes to
  `host/a6_check.py`'s own rule 9 (`tests/host/sim_replay.c`, unchanged). A T-07-form or 2D section is replayed by
  `tests/host/sim_replay2d.c` (T-17, R361 item 3), built at HEAD against the run commit's core headers from git objects
  as a6 builds its driver. The fixture is the git blob that the manifest's `stage_blob ... stage/fixtures/<file> ok`
  line names (the folder the build staged it from), else `<commit>:target/tests/fixtures/<file>` as a6 reads it; its
  sha256 must be the SCENARIO line's. The compared lines are a6's kinds and LAUNCH. CYCLE (the clock's), REJECT and
  CLIENT (live only) are left out, and SUMMARY is compared without `reject_total`, which a replay prints as 0 (R374
  item 2). As in a6, two comparisons: under the run's recorded wall times, and the plant fields under a perfect 10 ms
  clock. The rule 9 line names each driver used (`rule 9 (<labels>): replay driver tests/host/sim_replay2d.c at HEAD,
  blob ...; core ...`); on a run of committed forms only, the gate prints a6's line unchanged.
- `tests/host/test_t12_rule9.py` (3 tests). Each replay runs in a child with PATH and TMPDIR only, because rule 9
  refuses GIT_* variables (R43) and the builder's shell has them.
- `docs/evidence/T-12/step3_record.sh` and `step3/{red,green}.txt`.

## Commands and results
- `timeout 1800 bash --norc docs/evidence/T-12/step3_record.sh`:
  - red, on a clone of HEAD aa4fba8 (step 2's `host/a6_forms8.py`, whose gate replays every section with a6's own
    rule 9) with the test file copied in: `FAILED (failures=3)`, `exit=1`. The reasons (`step3/red.txt`): the host-made
    run gets a6's problems (`simd.a is not what the core computes ...`, `simd.b: no fixture b-1d.scn at aa4fba8`); the
    excerpt test's first file gets the driver line `rule 9: replay driver tests/host/sim_replay.c ...`; the fault test
    fails on its `trace` case: a6's rule 9 says `simd.c: no fixture d-aisle.scn at aa4fba8`, so the planted change
    is never replayed. Its GIT_* case passes on red: a6's refusal line is the same text.
  - green, in the tree: `Ran 3 tests`, `OK`, `exit=0`.
- The suite before this commit: `step3/suite-step3.txt` (run after this file was written; its result is in that
  record and in the commit message).

## The plan's section 3 UNVERIFIED, answered (the first test)
Every new-form simd section of the committed excerpts replays to equality under rule 9 by form, at HEAD's core: 74
sections (63 of the T-07 form, 11 2D; T-07's readout records, T-07b's stop 3, T-11's and T-11b's runs), with 6162
REJECT lines among them (T-11b's a-lb 1995, flood 4096, p-5 71), left out of the comparison as live-only lines.
So `sim_replay2d` replays an allowance section's plant lines to equality, REJECT lines out and SUMMARY without
`reject_total`. Each excerpt's fixture is taken from its committed folder by sha256: the four
`target/tests/fixtures*` folders, `docs/evidence/T-07/scn/` and `docs/evidence/T-07b/stop3/scn/`. The excerpts
record no run commit or manifest, so the replay uses HEAD's core and a `stage_blob` line made for the test. Replaying
each run at its own commit, from its build manifest, is step 7's (Q-A8, `a8_engineering.py`).

## Each rule 9 problem on the new forms, shown once (`test_each_rule9_fault_is_found`)
A TRACE plant field changed (both comparisons report); an ACCEPT value changed; a replay source that is not the
section's accept log; no `stage_blob` line and no file at `target/tests/fixtures/`; a `stage_blob` line naming another
file's blob (sha256 mismatch); no `git_commit`; a GIT_* variable set (the exact refusal line).

## Not run, or UNVERIFIED
- A build failure of the 2D driver against a run commit's core: no test plants one (the message's form is a6's).
- No target run, no QEMU. A real new-form run folder with a `deploy-manifest.txt` is not committed; the `stage_blob`
  lines in the tests are written in the form the Makefile writes them (`Makefile:559`, `host/src_stamp.py staged`).
