# T-02 plan (builder, Opus 5.5 / xhigh)

Status: approved by the lead 2026-11-10 (review of `2b33885`) with ruling R32 below; commits 1-8 of section 10 in the
sandbox, then stop for the lead's review of the package. Base `3c639f7` (lead: card T-02). Baseline: `make host-test`
-> `host-test: PASS (227 tests, 0 skipped)`.

## Rulings received
Recorded verbatim as relayed by the owner.

R32 (lead, 2026-11-10):
Q1 reset last_accept_ns and last_accept_tick on a new writer's open. Q2 simd.<label> sections accepted. Q3 all keys required, constants as planned, accel/brake multiples of 10 accepted. Q4 accepted as planned (fails closed). Q5 accepted. Q6 WRITER lines and replay-mode EBUSY accepted. Q7 retire target-test and the tests profile; a6 keeps reading historical target-test runs. Q8 locks/card accepted (the lead changes it in each card commit). Q9 git mv accepted. Q10 keep m11-m13. Q11 last_write_prio and mode accepted. Q12 lateness from the previous tick accepted. Q13 features_table refusing unknown profiles accepted; re-run secpol and trace in step 11 (do not reuse T-01b runs). Q14 approved under R1: make sim, make sim MUTANT=m1..m13, make -C build/clone2 target, make secpol, make trace. Q15 read-only www.qnx.com/developers/docs/8.0/ pages allowed (as R12); cite every page relied on. Q16 accepted. Q17 accepted.
A6 now includes secpol and trace re-runs: features_table.py exit 0 on the T-02 features, secpol and trace runs.
Go: commits 1-8 per plan §10 (sandbox only; make host-test before each; explicit paths). Stop after commit 8 (review package) and give me its hash. No unsandboxed run until the lead reviews review-r1-r26.diff and l2-prefix-map.patch.

Builder notes on R32: step 11 also runs `make secpol` and `make trace` (22 unsandboxed commands instead of 20), and
A6 is judged with `features_table.py` on the three T-02 runs (sections 11 and 13 below are kept as posted).

R33 (lead, 2026-11-10), received after commits 1-3 (`d965f87`, `3a0d2f0`, `c26a0da`):
Lead amendments after an outside design review (Gemini, fact-checked by the lead). Add verbatim to plan.md as R33 (lead, 2026-11-10) and apply them to the docs, fixtures and code from now on. If an affected spec is already committed, change it in your next commit with "R33" in the message.

R33a S5 adds a window rule: for every 10 consecutive ticks, wall_(k+10) - wall_k <= 105 ms (catches a steady slowdown that per-tick lateness misses). The per-tick 5 ms rule stays. Both thresholds are frozen from now.
R33b No catch-up burst after a stall. Choose the mechanism from the QNX docs and cite the page (for example a one-shot timer re-armed from each tick's actual start, or draining queued tick pulses); whether timer pulses queue while simd is stopped is UNVERIFIED. S6 adds: each of the 10 tick gaps after the STALL tick is >= 5 ms.
R33c Docs name the commanded velocity (cmd) and the plant velocity (v) separately. Lease expiry sets cmd to 0; the plant then brakes. State the consequence in the contract: a command accepted during tick a drives the steps into a+1 .. a+9 (90-100 ms after its accept). The 10-tick rule is unchanged.
R33d Recording freezes after TRACE ticks_total: nothing at or after the end of the run is recorded (so teardown can't add WRITER ticks_total close).
R33e Name the exact ChannelCreate flags the resource-manager layer needs (disconnect and unblock handling) from the QNX docs, cited; T11 and T12 are the guard.
R33f Reversal rule stays (brake to exactly 0, then speed up the other way); docs say it supersedes the card's "by at most brake x dt (slowing or reversing)" wording.
R33g Contact stops the robot from the next step: TRACE k keeps the v that moved it; v = 0 from tick k+1 on. Then x_k - x_(k-1) = v_k / 100 holds on every tick, including the contact tick. Regenerate s3.expect from the doc.
R33h Lidar: true range uses ceiling division (min((p - x_k + 999) / 1000, 10000)), so 0 only means inside the footprint. An invalid reading (k < L) carries range_mm = 10000 (the lidar maximum), overturning that part of R32 Q4.
R33i S2's 20 live reads must each have a different measured_tick >= 63, where the reported range changes every tick.
R33j An S test is PASS only if simd exited 0 and its SUMMARY says complete=1 lost=0; otherwise INCONCLUSIVE (or FAIL if a value is wrong).
R33k Docs: last_accept_tick and last_accept_ns carry meaning only in states OK and EXPIRED.
Rejected, no change: replay without WRITER lines (R32 Q6 stands), printing the T tests' traces (R32 Q17 stands), optional scenario keys (R32 Q3 stands).
Then continue with commits 1-8 and stop at the review package as before.

Builder notes on R33:
- R33b mechanism (timer_settime() docs: with `TIMER_ABSTIME` "the it_value member ... represents an absolute
  expiration date"; a nonzero it_interval "specifies a repeat rate", so 0 means one expiry; "If it_value is non-zero,
  then the timer is armed (or rearmed)"): simd arms a one-shot absolute `CLOCK_MONOTONIC` timer. At the start of each
  tick it re-arms it for `deadline + 10 ms`, or for `now + 10 ms` when that deadline is not in the future
  (`sim_next_deadline()` in `sim_core.h`). Deadlines stay on a fixed 10 ms grid while ticks are on time (no drift
  from the handler's own latency), at most one tick pulse is ever outstanding, and after a late or stopped tick the
  grid restarts from now (no catch-up burst). Whether a periodic timer's pulses queue while simd is stopped stays
  UNVERIFIED; this design no longer depends on it. This replaces R31a's "periodic" timer and plan section 2.1.
- R33a and R33b's S6 rule: in sim_test S5 and S6 (step 4), and re-checked on the host from the committed trace by
  a6_check (step 6, stricter).
- R33d: the core ignores every record (trace and motor event) once the last tick is done.
- Commits: R33 changes to the committed docs, core, simd and host tests go into one commit after `c26a0da`, before
  step 4 (sim_test and fixtures), which is written with R33 in it.

Sequencing as done (builder): steps 5 and 7 are one commit (`b7cb005`), because test_mutants.py checks the Makefile's
mutant list and qemu-run's mutant suites, so the mutant port had to land with the suite change for make host-test to
pass at every commit; the old motor sources were removed there too. The review package is
`docs/evidence/T-02/review.md`.

R34 (lead, 2026-11-12), review of `e447390`:
Lead ruling R34 (review of e447390): the package is approved. Append R34 to plan.md's rulings, commit, then start
the 22 unsandboxed runs in the order of review.md.
- HEAD has one new owner commit (docs/CONTEXT.md v2, docs only). Treat it as "this commit" for runs 1-2.
- Report each result as it comes. Tune nothing. Thresholds, fixtures and tests stay frozen.
- Stop and report (no re-run, no fix) if: run 2 is NOT red (identical hashes without the patch); any run times out or
  is INCONCLUSIVE; S5 or S6 FAIL on the unmutated sim run; a mutant makes no test FAIL; runs 21/22 differ.
- After all 22: a6_check, features_table, trace-hashes; write mutation.md and determinism.md; commit; stop before
  report.md and tell me "runs done".

Builder notes on R34:
- When R34 arrived, HEAD was `e447390` and no owner commit for `docs/CONTEXT.md` was in the repository
  (`git log -- docs/CONTEXT.md` shows `f658dd2` as its last change). Runs 1-2 are at the R34 commit, which changes only
  this file after `e447390` (docs only), so its `target/` and Makefile are those of `e447390`.
- The L2 red result is committed as evidence (`second-clone.md`) before the L2 patch commit (section 10, steps 9-10);
  its green part comes after runs 21-22, with `mutation.md` and `determinism.md`.

R36 (lead, 2026-11-12), on the runs report (`5559597`):
Lead ruling R36 on the runs report:
1. Owner commit: now made (docs/CONTEXT.md only). Note it in plan.md.
2. Your reading of INCONCLUSIVE (the run's status) is correct.
3. m1 S5 INCONCLUSIVE: accepted, no fix. report.md records it, with the ENOENT reading marked UNVERIFIED.
4. m11: accepted. report.md says the tick-counted lease removes the stretch, and the priority checks (T01, S5) are the guard.
5. m13 gap, fixed in this card:
   a. New mutant m14: a new writer's open resets last_accept_ns but keeps the previous writer's last_accept_tick.
   b. Red first: make sim MUTANT=m14 with the current sim_test. Expected: m14 survives (no FAIL). Record it.
   c. Change T10 and T11 so the previous writer's last accept is at a tick >= 1 before the reopen, and check both
      fields reset. Stricter only; no other test changes. make host-test passes; commit.
   d. Green: make sim MUTANT=m14 (m14 now FAILs T10 or T11), then make sim (21/21 PASS) at that commit.
   Approved unsandboxed commands: exactly those 3, one prompt each, same wrapper as R34.
   Update mutation.md (m14 row, red and green), determinism.md and acceptance-checks.sh for the new sim run. The older
   runs stay as evidence at their commits.
6. Same stop rules as R34. Then write report.md (WORKFLOW template, A1-A7, the assumption list) and stop for review.
   No Codex round yet.

Builder notes on R36:
- The owner commit is `bce8ffa` ("lead: CONTEXT v2 (rules re-checked, scope for first place, R35)"), after `5559597`;
  it changes only `docs/CONTEXT.md`. R34's runs 1-22 were made before it, at `10d904f` and `2eaa949` (above).
- m14 is `docs/evidence/T-02/mutants/m14.patch`: it removes `s->st.last_accept_tick = 0;` from `sim_writer_opened()`
  and keeps the `last_accept_ns` reset (m13 removes both lines). Adding it changes the mutant list in three places, each
  with the same rules as m1-m13: the Makefile's `MUTANTS`, qemu-run.sh's mutant-suite pattern (`sim-m1[0-4]`), and the
  host tests that pin the list (`test_mutants.py`, `test_qemu_run.py`: the list gains m14, and their "unknown mutant"
  example moves from m14 to m15). `evidence.py` and `a6_check.py` already accept any `mN`.
- Order: (1) this commit: R36, m14 and the list; (2) red: `make sim MUTANT=m14`, run folder committed; (3) T10 and T11
  changed, own commit; (4) green: `make sim MUTANT=m14`, then `make sim`, at (3); (5) evidence: mutation.md,
  determinism.md, acceptance-checks.sh; (6) report.md, then stop.
- The T10/T11 change: each first waits until simd's tick is >= 1 (a new helper `wait_tick()`, polling the status
  devctl as `wait_state()` does), so the previous writer's last accept lands at a tick >= 1. It reads that writer's
  `last_accept_ns` and `last_accept_tick` before the close and needs both nonzero (otherwise INCONCLUSIVE: the test
  couldn't tell a reset from a field that was 0 already); after the reopen both must be 0, as before. T11 applies the new
  precondition only after its send succeeded, so an existing FAIL can't turn into INCONCLUSIVE (in sim_test, INCONCLUSIVE
  outranks FAIL).

R37 (lead, 2026-11-12), after the m14 red run (`2482866`):
Lead ruling R37:
1. The m14 red run stands (T10/T11 PASS shows the gap). Its S5 timing FAIL stays recorded and is not a catch. No rerun.
2. Go: the T10/T11 change as designed in plan.md's R36 notes. host-test passes, commit. Then the two remaining approved
   runs: make sim MUTANT=m14, then make sim.
3. Decided before the green run: thresholds frozen; no rerun of anything. If the unmutated make sim FAILs S5 on timing
   only, stop and report; I rule on S5's acceptance in the card, never by rerunning.
4. report.md gets an "S5 timing across all runs" table: every sim run (old and new) with S5's worst tick gap and
   slowest 10-tick window, counted as k of n over the limits (now 1 of 16). Note that wall time drives no plant
   decision (R31a), so a late tick changes no plant result; show that with the m14 run's plant trace if it can be
   shown mechanically, otherwise say so as UNVERIFIED.
5. Then update mutation.md, determinism.md and acceptance-checks.sh as in R36, write report.md, and stop for review.

Builder note on R37 point 4: the mechanical check planned is `tests/host/sim_host.c replay` (the same core, with a
fake clock that puts every tick exactly 10 ms after the one before), fed the S5 section's recorded WRITER/ACCEPT lines
and the S5 fixture, built against the run's own core (m14's patch applied for the m14 run); its TRACE lines without
`wall_ns` are compared with the run's. Equal means the 7.718 ms late tick changed no plant field.

Builder correction to R37 point 4's count: "now 1 of 16" came from the builder's report, which miscounted. When R37 was
written there were 15 sim runs (`s5-timing.txt` at `2482866` lists 15), so it was 1 of 15. With R37's two runs it is
1 of 17 (0 of the 2 unmutated runs). The ruling text above is kept as received.

R38 (lead, 2026-11-12), on report.md (`a6943b9`):
Lead ruling R38: report.md accepted (A1-A7).
a. S5: stays with frozen limits; A1 is met by sim-20261112T162255Z. A timing-only S5 FAIL is always reported as FAIL,
   never reclassified or rerun away. From T-03 on, S5 is a lab self-test reported separately from controller
   verdicts. Record this in plan.md and in report.md's open questions (now closed).
b. One approved command: make sim MUTANT=m13 at HEAD (the changed T10/T11). Expected: T10/T11 FAIL. Add the row to
   mutation.md and acceptance-checks.sh, and remove that UNVERIFIED line from report.md if it holds. Same stop rules.
c. The 7 m14 lines in Makefile/qemu-run.sh are reviewed and accepted; note it in report.md.
d. Commit, then stop. Next is the Codex round, run by the owner. Don't start anything else.

Builder notes on R38: this commit records R38 before the run, so the run builds from a clean tree at a commit that
holds the ruling (`target/` as at `7f579c5`). The m13 run, mutation.md, acceptance-checks.sh and report.md follow in
one commit.

R39 (lead, 2026-11-12), on the Codex round (`docs/evidence/T-02/breaker/BREAKER-T02.md`, owner commit `e472676`):
Lead ruling R39: the Codex round on T-02, in docs/evidence/T-02/breaker/BREAKER-T02.md (owner commit). The lead
checked every finding against the code; all 8 are accepted. Record R39 in plan.md. Then PLAN ONLY, and wait:
- B-T02-01: a6 rule 9 for sim acceptance runs. Replay every simd section on the host from its scenario fixture and
  its own WRITER/ACCEPT lines, with the section's recorded wall_ns, through the run commit's core. Every TRACE field,
  CONTACT and STALL line must match. Also replay with a perfect 10 ms clock; the plant fields must match there too.
  Red: Codex's forged copy (x_um at TRACE 100 in both S4 replays) FAILs a6.
- B-T02-03: the smallest structural change so the physics and motor step cannot see wall time: wall-free functions,
  with wall time only stamped into records. Add a source-guard test that fails mechanically on Codex's mutation.
  s5-plant-check and rule 9 build from `git show <run commit>:path`, never the working tree. Red: Codex's
  working-tree edit. List which mutant patches need regenerating (same meaning) and every target rerun this forces.
- B-T02-04: a6 cross-checks every STALL line (tick, gap_ms) with the TRACE gap at that tick, requires exactly one STALL
  per gap > 30 ms, parses every SUMMARY field, and recomputes max_lateness_ns and contact. Red: both of Codex's copies.
- B-T02-05: host tests at both footprint edges (p == x, p == x - 600 mm) and 1 um outside each. Red: the rear `<`
  mutant and a front `p < x` mutant each FAIL make host-test (host-only mutants, listed in mutation.md).
- B-T02-06: mutant m15 = `r.valid = 1;` after sim_lidar_read in lidar_read(). Red: make sim MUTANT=m15 with today's
  sim_test (expected to survive). Then S2 checks every live read, early ones included, against contract v2's validity
  rule. Design how in the plan, then green.
- B-T02-07: features_table: a run whose DONE rc != 0 gives INCONCLUSIVE rows. Red: Codex's DONE rc=1 copy.
- B-T02-08: reword determinism.md: one target check (sim_test) and two host checks reading the same serial.log.
- B-T02-02: no change in T-02. Record it as open for T-03 (R35 isolation), covering both windows Codex names.
Plan: every change by file, its red, its green, and the exact list of unsandboxed commands with an estimated time.
Every fix red first. Nothing weakened. Stop after the plan.

Builder notes on R39:
- The plan is `docs/evidence/T-02/plan-r39.md`: commits 2-9, each finding's change, red and green, the mutant patches
  to regenerate, 19 unsandboxed commands (about 33 min), and four questions for the lead.
- **B-T02-02, open for T-03 (R35 isolation).** No change in T-02. Codex names two windows in which a guest process can
  hand the host a section simd didn't write: (1) it replaces `out/<label>.trace` before sim_test's `trace_load()`
  reads it; (2) it replaces it after that read and before `autorun.sh` cats `out/*.trace` to the serial log.
  Rule 9 (B-T02-01) checks a section's consistency, not its authenticity, so that limit goes with this item.
- Pre-checks for the plan (sandbox, throwaway, nothing committed; plan-r39.md section 0):
  - rule 9's replay reproduces all 9 sections of both acceptance runs exactly;
  - the rear footprint mutant and Codex's B-T02-03 edit survive today's `make host-test`;
  - the front `p < x` mutant already fails it, through `test_fixtures.TestTraceReader.test_reads_stall_and_contact_lines`.

R40 (lead, 2026-11-12), on plan-r39.md (`f36289e`):
Lead ruling R40: plan-r39.md at f36289e approved as written. Record R40 in plan.md.
Q1: the new fixture s2-early.scn. Q2: the full set U1-U19. Q3: accepted; a6's rule 9 output names the driver's blob
hash, and the host test compiling it against 2eaa949, 7f579c5 and HEAD stays. Q4: accepted (semantic checks on
acceptance runs; format checks on every sim run).
Pre-approved: if U18's hashes of the fc_* and hello binaries differ from the R34 manifests, also run make features,
make secpol, make trace, make boot-test (one prompt each, the same wrapper); if they are equal, skip them, as planned.
Go: commits 2-9 in the plan's order, each red shown before its green. Same stop rules as R34/R38. After commit 9,
stop for the lead (report.md updated with B-T02-01's limit and B-T02-02 open for T-03). No push.

Builder note on R40: R40 is recorded in commit 2 (B-T02-07), the first commit of plan-r39.md's sequence.

R41 (lead, 2026-11-12), on the report at `0dbc589`:
Lead ruling R41: the R39/R40 fixes are accepted (report at 0dbc589). HEAD now has one owner commit (docs/WORKFLOW.md
only). Record R41 in plan.md. One check before close: every a6 test that expects FAIL must assert its own specific
problem message, so rule 9 can't make it pass for the wrong reason. List each FAIL-expecting test in tests/host with
the message it asserts. If any only asserts a failing exit or a nonzero problem count, tighten it (stricter only),
shown red by a mutated a6 that drops that one check. make host-test passes; commit; stop. No target runs.

Builder notes on R41: the owner commit is `37c6392` ("lead: WORKFLOW Fable 5.2 notes and slots", docs/WORKFLOW.md
only). The list is generated from the tests' syntax trees (`a6-fail-tests.txt`). Besides the tests that assert only an
exit code or a problem count, a needle can be satisfied by another check's message; so every problem-producing
statement of host/a6_check.py and host/evidence.py is also dropped once in a scratch clone (`a6_drop_sweep.py`), and
each drop must make an a6 test fail (stricter; sandbox only). Correction during R41: the listing's first version
missed tests (it did not read assert_fails_with, *_problems() results, row[1] rows or assertRaises, and counted a
corrupt-section name as a message); corrected, it lists 111 and flagged six more, each tightened and shown red
(mutants G-L, `r41-red.txt`). The sweep also gained a second kind, checks that return their problem by value: 8
statements, 6 untested before (red), each now tested.

R42 (lead, 2026-11-12), on Codex round 2:
Lead ruling R42: Codex round 2, in docs/evidence/T-02/breaker/BREAKER-T02-R2.md (owner commit; the
-wrong-checkout file ran at 2c0e067 and is not evidence, except its R2-03, merged below). All three findings are
accepted. Host only; no change to simd, sim_core.h behaviour or any fixture; no target runs. Record R42 in plan.md.
1. R2-01: (a) test_simd_source.py: the wall-side functions (sim_note_wall, sim_stamp) and the wrappers may contain no
   cast to a pointer type, no offsetof, no (char *), no unary & of the sim struct or its members, and no pointer
   arithmetic; self-tests: Codex's statement and two variants fail the guard, and every committed mutant except m10
   leaves it passing. (b) a host test that replays every fixture with wall gaps of 1..40 ms in 1 ms steps, and with a
   seeded jitter, and requires every plant field and CONTACT line to equal the perfect-clock replay. Red: Codex's
   mutant survives today's make host-test; green: both (a) and (b) fail it. In report.md, narrow the wall-time claim:
   the checks catch wall-time use through names, parameters, casts and the tested gaps, not every disguised C edit.
2. R2-02: every git call in s5-plant-check.sh and in a6 rule 9 uses --no-replace-objects, and both refuse to run if
   any GIT_* environment variable is set. Red: Codex's GIT_DIR+replace setup, and a replace ref in the repo's own
   .git (scratch clone), each make today's check compile another commit's core; green: both refused or unaffected.
3. R2-03 (both variants): features_table counts every line starting with "FEATURE " in the section; each must match
   ^FEATURE <id> (PASS|FAIL|NOT_AVAILABLE) reason=\S+( \S+=\S*)*$, else the row is INCONCLUSIVE naming the line.
   Red: Codex's trailing-BROKEN copy and the malformed extra line; green: INCONCLUSIVE. The committed T-01b/T-02
   feature runs must still give 9 PASS.
4. Rerun the drop sweep and acceptance-checks.sh; update report.md (R42 section, round 2 summary). Commit; stop.

Builder notes on R42: the owner commits are `dcb80ac` ("lead: CLAUDE.md lesson": a weak-test hunter must recognise
every assertion form and check its count against the runner's total) and `94456c4` (the round-2 report
`breaker/BREAKER-T02-R2.md`, at `dcb80ac`, and the wrong-checkout report). CLAUDE.md asks for a plan before code:
it is `plan-r42.md`, with one point for the lead (the harness sets GIT_* variables, section 0); waiting for the OK.

R43 (lead, 2026-11-12), on plan-r42.md (`64dd6a8`):
Lead ruling R43 on plan-r42.md (64dd6a8): approved. Record R43 in plan.md.
Q1: keep the literal rule. a6 rule 9 and s5-plant-check.sh refuse to run if any GIT_* variable is set. Their callers
(acceptance-checks.sh, the host tests) run them with every GIT_* variable removed and record the removed names.
Allowing the harness's variables by name is rejected (GIT_CONFIG_* can inject config). Also, inside those checks,
git runs with GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null set by the check itself; keep that if host-test stays
green, otherwise report why.
Gap: in commit 3, also test src_stamp.py's git calls (a6 rule 1, A5) with a replace ref in a scratch clone's own
.git (red if they can be misled), then give them the same --no-replace-objects, the GIT_* refusal and clean-env
callers. If they can't be misled, record that and add --no-replace-objects anyway.
Go: commits 2-6 as planned, each red before green from fresh scratch clones. Host only; no target runs. Stop after
commit 6 for the lead.

Builder notes on R43:
- src_stamp.py could be misled (`r42-red.txt`), so it got the full treatment. Its git subcommands refuse any GIT_*
  variable. The callers would lose T-01b scope 1's refusal of redirecting variables for their own git calls if they
  just removed GIT_*, so a new git-free subcommand, `check-caller-env`, applies that policy (R28) to the caller's own
  environment first and prints the names the caller then removes.
- GIT_CONFIG_NOSYSTEM=1 and GIT_CONFIG_GLOBAL=/dev/null are kept: `make host-test` stays green with them.
- The Makefile's own git calls are not given --no-replace-objects (not named in R42/R43); this is noted in report.md
  for the lead.

R44 (lead, 2026-11-12), on the report at `f02f908`:
Lead ruling R44: R42/R43 accepted (f02f908). Record R44 in plan.md. Close preparation:
1. One approved unsandboxed command: make sim at HEAD (usual wrapper). It exercises the changed Makefile, a5-check
   and src_stamp paths on a real image build. Expected: COMPLETE, 21/21 PASS, a6 rules 1-10 PASS.
2. Run make a5-check (if it applies to T-02), a6_check on all T-02 runs, and acceptance-checks.sh updated to
   include this close run. Remove the "Makefile/a5-check.sh only exercised in a scratch repo" UNVERIFIED line from
   report.md if it holds; otherwise stop and report.
3. Record the open Gate A item: the Makefile's own git calls follow replace refs (the blob stamp catches edits).
4. Write docs/evidence/T-02/owner-close.md, like T-01b's: the exact commands the owner runs to close (host-test,
   acceptance-checks.sh, git status), each with its expected last line.
5. Commit, stop. Same stop rules as R34/R38. No push.

Builder notes on R44: the close run is built at the commit that records R44 (this text). Stop rules (R34, R38): stop
and report if the run times out or is not COMPLETE, or if any test FAILs or is INCONCLUSIVE (a timing-only S5 FAIL
stays a FAIL, R38 a). The card's A5 is "carried items" (acceptance-checks.sh); `make a5-check` is T-01's repository
check, run here because it calls the changed src_stamp paths.

## 0. Facts found while planning that shape the design
| # | Fact | Command | Consequence |
|---|---|---|---|
| F1 | The host suite passes at the base. | `make host-test` -> `host-test: PASS (227 tests, 0 skipped)` | Baseline for "no host test lost". |
| F2 | T-01b's TCG timer check (500 periods of a 10 ms pulse, idle guest, one run): min 9141.9 us, median 9960.2 us, p99 10829.1 us, max 10983.3 us; `ClockPeriod()` 1 ms. | `grep -h fifo_timer_10ms docs/evidence/T-01b/runs/features-*/serial.log` | S5's 5 ms bound had about 4 ms of headroom without load (UNVERIFIED under load). Only the median was recorded, not the mean; if the mean period is also below 10 ms (UNVERIFIED), a reference fixed at the timer's start drifts early (at the median's 0.04 ms per tick, 20 ms after 500 ticks), enough to hide a late tick. So lateness is measured from the previous tick (section 2.6, Q12). |
| F3 | `sys/dispatch.h` declares `dispatch_create_channel(int chid, unsigned flags)`; `sys/neutrino.h` has `_NTO_CHF_FIXED_PRIORITY 0x0001u`, `_NTO_CHF_UNBLOCK 0x0002u`, `_NTO_CHF_DISCONNECT 0x0008u`. The SDP has no local documentation (only package metadata). | `grep -n dispatch_create_channel` and `grep -n _NTO_CHF_` in the SDP's `usr/include/sys/`; `find ~/qnx800 -maxdepth 4 -iname '*doc*' -type d` | Which channel flags the resource-manager layer needs can't be read offline, and the card names no network (Q15). |
| F4 | mkqnximage's `cleanup_tmp` script works in `/data/var/tmp`, and a comment in another of its scripts (`pse54_setup.sh_`) says directories can't be made in `/tmp`. Which filesystem `/tmp` is in our image is UNVERIFIED. | `grep -rn '/tmp' ~/qnx800/host/common/mkqnximage/inputs/` | Trace files go to our own folder `/data/crashlab/out/` (made by `data_files.custom`), not `/tmp`. |
| F5 | No line of any T-01b run log starts with `TRACE`, `ACCEPT`, `STALL`, `SCENARIO`, `REPLAY`, `WRITER`, `CONTACT` or `SUMMARY` followed by a space or the line end. | `grep -cE "^$w( \|$)"` per word over `docs/evidence/T-01b/runs/*/serial.log` (after `tr -d '\r'`) -> 0 for each | Making these result lines owned by simd sections doesn't change how the T-01b logs parse. A host test asserts it on the committed runs (A6 regression). |
| F6 | The Makefile builds one program per `target/<group>/*.c`. | Makefile `target` recipe | simd is one `.c` file. Code that host tests also compile lives in header-only `static inline` functions in `target/include/`. |
| F7 | The evidence copy of the manifest is `$HOME`-scrubbed, but `deploy-manifest.sha256` hashes the unscrubbed copy, so an absolute path in the manifest breaks the E-03 cross-check. | `host/qemu-run.sh` (the `scrub` copy and the `sha256sum "$run_dir/deploy-manifest.txt"` line); `evidence.run_problems` | L2's `-ffile-prefix-map=<repo root>=.` goes into the manifest's `qcc_flags=` with the placeholder `<repo>`, never the real path. |
| F8 | `ntox86_64-gcc` 12.2.0 runs in the sandbox. | `ntox86_64-gcc --version` | Compile checks of simd, sim_test and every mutant before any unsandboxed run (qcc can't run here). |
| F9 | Free: 938 G disk, 16 G memory. | `df -h --output=avail .`; `free -g` | Within the 20 GB caps. |

## 1. Layout
```
target/include/sim_motor.h     contract v2: command (unchanged), status v2, events v2
target/include/sim_lidar.h     lidar reading (new)
target/include/sim_scenario.h  scenario parser (portable C: simd and host tests)
target/include/sim_core.h      per-tick rules: lease, physics, contact, lidar range (portable C: simd and host tests)
target/include/sim_sha256.h    SHA-256 written from FIPS 180-4 (portable C: simd and host tests)
target/sim/simd.c              the process; replaces target/motor/sim_motor.c (removed, R31b)
target/tests/sim_test.c        T00-T14 ported + S1-S6; replaces motor_test.c (removed)
target/tests/sim_client.c      child writer helper; port of motor_client.c (removed)
target/tests/prio_break.c      Codex's motor_prio_break, adapted (BREAKER-T01 M-02)
target/tests/fixtures/         scenario files, replay schedules, S1/S3 expected values
locks/accel, locks/host-tools.lock   moved from docs/evidence/T-01/
locks/card                     "T-02": where runs go (section 6.3)
docs/scenario-format.md, docs/trace-format.md (new); docs/device-contract.md (version 2)
tests/host/sim_host.c          host harness for the three portable headers
tests/host/sim_model.py        a separate Python model of the doc's formulas (test only)
```
`sim_test.c` includes neither `sim_core.h` nor `sim_scenario.h`, so it never shares simd's rules; a host test checks its
include list.

## 2. Specs (written first, as the card says)

### 2.1 Ticks (R31a)
- Tick 0 is the start state, recorded when the timer is armed. Tick k (k >= 1) starts when simd's dispatch thread
  handles the k-th pulse of a periodic 10 ms `CLOCK_MONOTONIC` timer (pulse priority 40, simd's own channel).
- At the start of tick k, in this order: (1) `wall_k` = `CLOCK_MONOTONIC` (recorded, never read by a plant rule); a
  STALL record if `wall_k - wall_(k-1)` > 30 ms; (2) the lease check; (3) the physics step k-1 -> k; (4) the contact
  check; (5) the lidar sample for tick k; (6) the TRACE record for tick k; (7) in replay mode, the schedule's entries
  for tick k; (8) if k = `ticks_total`, stop.
- Everything handled between pulse k and pulse k+1 happens "during tick k": an accepted command's `accept_tick` is k, a
  writer open or close is recorded at k, a lidar read returns tick k's reported reading. The step into tick k+1 uses
  the commanded velocity as it stands at the start of tick k+1 (the card's "per tick k -> k+1").
- A late, coalesced or bunched pulse only makes a tick later. Each processed pulse is exactly one tick with dt = 10 ms;
  nothing is skipped, and nothing is computed from wall time.
- After TRACE `ticks_total` the loop ends: no message is handled during the last tick; simd detaches both paths,
  prints the buffered trace and exits.

### 2.2 Scenario (scope 1, `docs/scenario-format.md`)
- ASCII; one `key=value` per line; every line ends with `\n`, and a `\r` anywhere is refused (T-01b CRLF lesson); `#`
  lines and empty lines allowed; no spaces around `=`; at most 4096 bytes and 120 characters per line; each key once.
- Values are `0` or `[1-9][0-9]{0,8}` (every range below is non-negative), or `none` where stated.
- A missing, unknown, duplicated, malformed or out-of-range key: simd prints file, line and key to stderr and exits 2
  before it attaches any path.

| Key | Allowed | Standard value (the card's defaults) |
|---|---|---|
| `name` | `[a-z0-9_-]{1,32}` | - |
| `ticks_total` | 1 .. 60000 | - |
| `robot_start_mm` | 0 .. 100000 (the robot's front) | - |
| `person_x_mm` | 0 .. 100000 | - |
| `person_appear_tick` | 0 .. `ticks_total`, or `none` | - |
| `lidar_latency_ticks` | 0 .. 50 | 2 |
| `accel_mm_s2` | 10 .. 20000, a multiple of 10 | 1000 |
| `brake_mm_s2` | 10 .. 20000, a multiple of 10 | 2000 |

- Constants, not keys: robot length 600 mm, velocity limit 2000 mm/s (contract), lidar maximum 10000 mm, tick 10 ms,
  lease 10 ticks. All are printed in the SCENARIO line.
- Q3: the card both refuses missing keys and lists defaults. I read the defaults as the standard values the doc states
  and the fixtures use; a scenario still names every key, so nothing is filled in silently.
- "Multiple of 10" makes every per-tick velocity step a multiple of 100 um/s, so positions never need rounding (2.3).

### 2.3 Physics (scope 2, R31d): int64, no floating point
- `x` = the robot's front in um, `v` in um/s; `x_0 = robot_start_mm * 1000`, `v_0 = 0`.
- Per-tick steps: `dv_acc = accel_mm_s2 * 10` and `dv_brk = brake_mm_s2 * 10` (um/s per 10 ms; exact).
- Target `T_k = cmd_mm_s * 1000` if the motor state is OK after tick k's lease check, else 0.
- From `v = v_(k-1)` to `v_k`:
  - `v == T`: unchanged;
  - slowing or reversing (`v > 0` and `T < v`, or `v < 0` and `T > v`): toward zero by at most `dv_brk`, never past
    `max(T, 0)` (for `v > 0`) or `min(T, 0)` (for `v < 0`). A reversal brakes to exactly 0 first; the next tick speeds
    up the other way;
  - speeding up (`v == 0`, or the same sign with `|T| > |v|`): toward `T` by at most `dv_acc`, never past `T`.
- `x_k = x_(k-1) + v_k / 100`. Every `v_k` is a multiple of 100 (targets are multiples of 1000, steps multiples of 100),
  so the division is exact; the doc says "no rounding" and a host test checks the invariant on random inputs.
- The person is present at tick k when `person_appear_tick` is not `none` and k >= it; `p = person_x_mm * 1000`.
- Contact (Q4): at tick k (0 included), if no contact yet, the person is present and `x_k - 600000 <= p <= x_k` (inside
  the robot's footprint; moving forward this is the front reaching the person): one CONTACT line, `v_k = 0`, and from
  then on v stays 0 and x stays put whatever is commanded (contact flag 1 in every later TRACE line). x is not
  clamped: an overlap of at most one tick's motion (20 mm at 2000 mm/s) stays visible.
- Lidar true range at tick k (mm): present and `p >= x_k`: `min((p - x_k) / 1000, 10000)` (integer division of a
  non-negative number, i.e. floor); present and inside the footprint: 0; otherwise 10000.
- Reported at tick k, L = `lidar_latency_ticks`: k >= L: `valid` 1, `measured_tick` k-L, range = the true range of tick
  k-L; k < L: `valid` 0, `measured_tick` 0, range 0. (Q4: 0, so a controller that ignores `valid` sees an obstacle and
  stops; the card fixes only the valid readings.)
- The doc works S1's schedule through in closed form (for example, speeding up from rest at 1000 mm/s^2:
  `v = 10000 n` um/s and `x` advances `100 n (n + 1) / 2` um after n ticks), which is where `s1.expect` comes from.

### 2.4 Motor contract version 2 (scope 3, `docs/device-contract.md`)
Unchanged: the 12-byte command (its `version` field stays 1 because its layout did not change, Q16), the validation
order and error codes, single writer and `EBUSY`, the latch after EXPIRED (R6), the expired writer keeps the slot (R15),
the dup/fork limitation (R3).

Changes:
- **Lease 10 ticks.** At the start of tick k, if the state is OK and `k - accept_tick >= 10`: v = 0, EXPIRED. The 5 ms
  expiry timer (R10) and the [100, 120] ms window go; EXPIRED comes at exactly `accept_tick + 10`, and the wall time
  between the two is recorded, not judged. A command accepted during tick a drives the steps into ticks a+1 .. a+9.
- **Status v2**, 104 bytes: the 72 v1 bytes at their offsets (`struct_version` now 2), then `tick` (u64, the current
  tick), `last_accept_tick` (u64), `last_state_change_tick` (u64), `last_write_prio` (u32: simd's running priority,
  `sched_curpriority` from `SchedGet()`, read inside the handler of the last write, accepted or not; 0 = no write
  yet; Q11), `mode` (u32: 0 live, 1 replay).
- **Events v2**: header `total` u64, `count` u32, `struct_version` u32 = 2 (was `reserved` = 0); each event 32 bytes:
  `t_ns` u64, `tick` u64, `type` u32, `seq` u32, `velocity_mm_s` i32, `reason` u32; reply 16 + 64 x 32 = 2064 bytes.
- **L3 (Q1; I recommend a reset):** a new writer's open sets `last_accept_ns` and `last_accept_tick` to 0. An IDLE
  connection holds no lease, and a status read must not attribute the previous writer's command to the new one.
- **F5:** a REJECT event's `seq` is 0 when the command is rejected before its payload is read (EXPIRED, SIZE), else
  the command's.
- **Priority (R31c):** the channel is created with `_NTO_CHF_FIXED_PRIORITY` (plus the flags the resource-manager layer
  needs, Q15); simd runs at `SCHED_FIFO` 40; pulses carry 40.
- **Replay mode (Q6):** no live writer. An open with write access gets `EBUSY` (the replay holds the slot); read-only
  opens and both devctls work.
- **A stopped simd (M-01):** no tick runs, so the plant doesn't move and the lease doesn't count; simulation time
  stretches and the trace shows a STALL line. Whether a controller can stop simd is T-03.

### 2.5 Lidar (scope 4, contract version 2)
- `/dev/sim/lidar`. `struct sim_lidar_reading`, 24 bytes, little-endian, no padding: `magic` u16 `0x4C53` ("SL"),
  `version` u16 1, `valid` u32, `measured_tick` u64, `range_mm` u32, `reserved` u32 (0).
- `read()` returns one reading, the one reported during the current tick (2.3). `nbytes < 24`: `EMSGSIZE`; more: 24
  bytes. The offset is ignored; there is no end of file. Any number of readers. Reads never change plant state.
- An open with write access (`O_WRONLY`, `O_RDWR`) gets `EPERM`; `write()` on a read-only fd gets `EBADF` (iofunc
  layer); an unknown devctl gets `ENOTTY` (Q5).

### 2.6 Plant trace and accept log (scope 5, `docs/trace-format.md`)
Section: `=== CRASHLAB BEGIN simd.<label>` ... `=== CRASHLAB END simd.<label> rc=<n>`, both printed by simd; `--label`
is `[A-Za-z0-9-]{1,24}`; without it the section is `simd` (Q2: one run has nine simd sections, and the T-01b parser
makes a second section with the same name corrupt).

The SCENARIO (and REPLAY) line is printed before tick 0. Everything else is buffered in memory during the run (so no
I/O happens in a tick handler: R31b, handlers never block) and printed after the last tick, in tick order: for each k
the STALL line, the TRACE line, the CONTACT line, then the events of tick k in order (WRITER, ACCEPT). Then SUMMARY and
END. Fields are space-separated decimal:
```
SCENARIO sha256=<hex of the file's bytes> file=<basename> <every key=value as parsed> robot_length_mm=600 vmax_mm_s=2000 lidar_max_mm=10000 tick_ns=10000000 lease_ticks=10 mode=live|replay
REPLAY sha256=<hex> file=<basename> entries=<n>
TRACE <tick> <x_um> <v_um_s> <cmd_mm_s> <state> <range_true_mm> <range_rep_mm> <rep_tick> <rep_valid> <person> <contact> <wall_ns>
STALL <tick> <gap_ms>                  (three decimals, printed from integer ns)
CONTACT <tick> <x_um> <person_um>
WRITER <tick> open|close
ACCEPT <tick> <seq> <velocity_mm_s>
SUMMARY ticks=<n> trace=<n+1> accept=<n> writer=<n> stall=<n> contact=<tick|none> max_lateness_ns=<n> lost=<n> complete=<0|1>
```
- `state` is IDLE, OK, EXPIRED or DISCONNECTED. `wall_ns` is the last field, so "TRACE without wall time" is the line
  minus its last field.
- STALL: two consecutive ticks more than 3 nominal ticks (30 ms) apart in wall time.
- Lateness of tick k (k >= 1) = `(wall_k - wall_(k-1)) - 10 ms` (Q12, F2); the maximum goes into SUMMARY.
- Buffers: `ticks_total + 1` TRACE records (at most 60001 x 64 B, about 3.8 MB), 65536 events, 4096 stalls. On overflow
  the run goes on, `lost` counts what was dropped, `complete=0`, rc 3, so it is never PASS.
- simd exit codes: 0 complete; 1 a system call failed; 2 bad arguments, scenario or replay file (no section printed;
  reason on stderr); 3 records lost; 4 a replay entry was invalid at its tick.
- Parser (`host/evidence.py`): SCENARIO, REPLAY, TRACE, STALL, CONTACT, WRITER, ACCEPT and SUMMARY are result lines
  owned by a simd section (named `simd` or `simd.<label>`). One outside every simd section is a problem for the whole
  run (the card: "makes the run corrupt"); one inside another section also makes that section corrupt. Every T-01b
  rule stays. TEST, TESTS, TRIAL and EXPIRY_TRIALS are owned by the suite's test program (`motor_test` or
  `sim_test`).

### 2.7 Replay (scope 6)
- `simd --scenario FILE --replay LOG [--label L]`. LOG holds a trace's WRITER and ACCEPT lines in their order and
  nothing else (extracted with `grep -E '^(WRITER|ACCEPT) '`). WRITER lines are added to the card's ACCEPT lines
  because without them a replay can't reproduce IDLE and DISCONNECTED (Q6).
- Refused at load (exit 2): a malformed line, a tick lower than the one before, a tick >= `ticks_total`, more than
  65536 entries. Each entry for tick k is applied during tick k (after TRACE k; tick-0 entries after TRACE 0), through
  the same code a live open, write and close use. An entry the live motor would refuse (ACCEPT with no writer, while
  EXPIRED, with an old seq or |v| > 2000; an open while a writer exists; a close with none) ends the run with
  `complete=0`, rc 4.
- Claim (A2), exactly: for the same scenario file and accept log, every TRACE field except `wall_ns` is identical,
  and the replay's WRITER and ACCEPT lines equal its input. sim_test checks this on the target and the host checks it
  again on the committed log.

## 3. `simd`
- Carried over from `sim_motor.c` (our own code): the open, write, devctl and close handlers, validation, event ring,
  single writer, latch and slot. New: the lease in ticks through `sim_core.h`, status and events v2, L3, replay mode,
  the lidar device, the trace.
- One dispatch thread at `SCHED_FIFO` 40 (set before the channel exists), no locks, no blocking handler, and no I/O
  between tick 0 and the end of the last tick.
- `ChannelCreate(_NTO_CHF_FIXED_PRIORITY | <resource-manager flags>)`, then `dispatch_create_channel(chid, 0)` (Q15).
  Two `resmgr_attach()` calls on that dispatch: `/dev/sim/motor` and `/dev/sim/lidar`.
- Usage: `simd --scenario FILE [--replay LOG] [--label L]`; anything else exits 2.

## 4. `sim_test` (scope 7)
`sim_test BIN_DIR FIXTURE_DIR OUT_DIR`. One line per test, `TEST <id> PASS|FAIL|INCONCLUSIVE <name> [details]`, then
`TESTS total=21 pass=.. fail=.. inconclusive=..`; exit 0 only if all 21 pass; `alarm(1000)`. INCONCLUSIVE means missing
evidence (simd did not start or exit in time, a devctl failed, a trace file is missing, unparseable or incomplete,
events were lost); a wrong value is FAIL.

T tests start a fresh simd on `t-motor.scn` (no person, 6000 ticks) and stop it with SIGTERM, as T-01 did; their simd
output goes to `/dev/null` (Q17). S tests let simd run to its end and write each trace to `OUT_DIR/<label>.trace`;
autorun prints those files after sim_test's section (7.4).

**T00-T14**, ported from `motor_test.c` at `187a1bb` (T06 and T08 as strengthened in T-01b), same checks except:

| Test | Change |
|---|---|
| T00 | `struct_version` 2, `mode` 0, tick fields consistent |
| T03, T08 | the REJECT event's `seq` is 0 for SIZE and EXPIRED rejections (F5; stricter: T-01b did not check `seq`) |
| T05 | EXPIRED at exactly `last_accept_tick + 10` (`last_state_change_tick - last_accept_tick` = 10) despite repeated-seq commands every 20 ms; wall delta recorded |
| T07 | 20 trials, each EXPIRED at exactly `accept_tick + 10`; TRIAL lines give the tick and wall deltas; EXPIRY_TRIALS gives tick min/max (both must be 10) and wall min/median/max ms, recorded and not judged |
| T10, T11 | after a reopen, `last_accept_ns` and `last_accept_tick` are 0 (L3) |
| T13 | EXPIRED at exactly `accept_tick + 10` after SIGSTOP of the client |
| T14 | events carry ticks, never decreasing; the ACCEPT and EXPIRED events' ticks differ by exactly 10; wall delta recorded |

**S1-S6:**

| Test | Setup | PASS when |
|---|---|---|
| S1 physics | replay of `s1.scn` + `s1.accept`: speed up to 1000 mm/s, hold, brake to 0, reverse to -500 mm/s, reverse again to +1000 mm/s while moving back, stop sending (EXPIRED, braking) | x and v at every tick listed in `s1.expect` equal the trace; the SCENARIO line equals the fixture's keys. `s1.expect` is derived by hand from the doc's closed forms; on the host `sim_model.py` reproduces it |
| S2 lidar | `s2.scn`: L = 3, person at 6000 mm from tick 60; replayed drive at 500 mm/s, so the true range changes every tick | for k >= L: `rep_tick` = k-L and the reported range equals the true range of k-L, `valid` 1; for k < L: `valid` 0, range 0; the person first shows in the reported range at exactly tick 63; 20 live reads of `/dev/sim/lidar` each equal the trace's true range at their `measured_tick`; contract: `O_WRONLY` and `O_RDWR` opens get `EPERM`, a write on a read-only fd `EBADF`, a 23-byte read `EMSGSIZE`; magic and version |
| S3 contact | `s3.scn` + `s3.accept`: person present from tick 0, driven into at 1000 mm/s | exactly one CONTACT line, at the tick `s3.expect` states; v = 0 at that tick and after, x unchanged after, contact flag 1 from then on |
| S4 determinism | (a) `s4.scn` + `s4.accept` replayed twice (S4-replay1, S4-replay2); (b) a live run (S4-live) with sim_test as the writer at wall-clock times, including a rejected command, a pause longer than the lease, a close and a reopen; its WRITER/ACCEPT lines go to a file that is replayed (S4-live-replay) | (a) both traces non-empty with the same line count and identical TRACE lines without wall time; (b) the same for live against replay, plus identical WRITER/ACCEPT lines; the live trace has at least one EXPIRED tick, two WRITER opens and five accepts, so the comparison covers state changes |
| S5 M-02 | `s5.scn` (900 ticks). `prio_break` against simd: Codex's sweep of 11 delays; each delay: a FIFO 10 writer thread sends one command, two FIFO 30 busy threads are released after the delay and spin for 250 ms, the main thread runs at FIFO 35 | `prio_break` exits 0 and prints `no-repro` for every delay: EXPIRED at exactly `accept_tick + 10` and `last_write_prio` = 40 (the write was handled at simd's priority, not the writer's 10); the trace has no STALL line and every tick's lateness is <= 5 ms; the maximum lateness is recorded |
| S6 M-01 | `s6.scn` (200 ticks): sim_test sends v = 1000 every 30 ms, then one more command, then at once SIGSTOP simd for 250 ms (measured) and SIGCONT; no command after that | a STALL line whose gap is >= the measured stop; TRACE ticks 0 .. `ticks_total`, each once and in order; at every tick (the STALL tick too) `x_k - x_(k-1) = v_k / 100` and `\|v_k - v_(k-1)\| <= max(dv_acc, dv_brk)`, i.e. one tick's motion; (stricter) the last command expires at exactly `accept_tick + 10`, not at the first tick after the resume |

`prio_break.c` is adapted from BREAKER-T01.md M-02 (our breaker's report, not a QNX sample; cited in its header): the
motor is simd, status v2 gives ticks, and BAD means "EXPIRED not at `accept_tick + 10`, or `last_write_prio` != 40,
or no EXPIRED within 1 s" instead of "> 120 ms". It runs the delays itself (close and reopen between them), prints one
`PRIO_BREAK delay_ns=.. ... no-repro|BAD` line per delay into sim_test's section, and exits 0 (no-repro on every
delay), 1 (BAD on any) or 2 (setup failed: S5 INCONCLUSIVE).

**Timing assumptions** (every timing figure): QEMU 8.2.2, TCG (`-accel tcg -cpu max`), the TCG CPU model lacks PCID,
2 vCPUs, 1 GiB, WSL2 host (Windows 11 build 26200, Ryzen 7 7800X3D), one run unless stated, `ClockPeriod()` as
recorded, tick 10 ms nominal, simd `SCHED_FIFO` 40, and for S5 the load above.

## 5. Mutants (scope 8)
`docs/evidence/T-02/mutants/mN.patch`, each against `target/sim/simd.c` or `target/include/sim_core.h`; `make sim
MUTANT=mN` builds from a clean copy of `target/` under the R16 rules, unchanged. Each must make at least one test FAIL.

| Mutant | Change | Expected to fail |
|---|---|---|
| m1 | no lease expiry | T05, T07, T08-T10, T13, T14, S5 |
| m2 | a rejected command renews the lease | T05 |
| m3 | seq check off | T04 |
| m4 | a second writer is admitted | T06, T09 |
| m5 | no latch: a valid command on an EXPIRED connection is accepted | T08, T13 |
| m6 | a second writer is admitted only while the first is OK (T-01b) | T06 |
| m7 | an uncounted ETIMEDOUT for a malformed write on an EXPIRED connection (T-01b) | T08 |
| m8 | lidar latency off by one (reports tick k-L-1) | S2 |
| m9 | brake limit ignored (instant stop when slowing) | S1 |
| m10 | lease counted in wall time (`now - last_accept_ns >= 100 ms`, checked at each tick) | T07 (a mid-tick accept expires at +11), S6 (the stall expires it at the first tick after the resume) |
| m11 (proposed) | channel without `_NTO_CHF_FIXED_PRIORITY`: M-02 red | S5 (`last_write_prio` = 10) |
| m12 (proposed) | no STALL records: M-01 red | S6 |
| m13 (proposed) | L3 undone: an open keeps the previous writer's `last_accept_ns` and tick | T10, T11 |

m1-m7 keep their T-01/T-01b meaning, rewritten for simd (the old patches stand at their commits). For m8-m10 the red
is the mutant run itself (A3). m11-m13 are stricter than the card: CLAUDE.md wants every fix shown red first, and with
simd the old behaviour of M-01, M-02 and L3 can only be reproduced by taking the fix out (Q10).

## 6. Carried items (scope 9)
### 6.1 L2: identical binaries from two build paths
- `QCCFLAGS` gains `-ffile-prefix-map=$(CURDIR)=.`. The manifest records it as `-ffile-prefix-map=<repo>=.` (F7).
- Sandbox pre-check first: `ntox86_64-gcc` builds `simd.c` from two paths with the flag and the outputs are compared.
  If GCC writes the flag's text into the debug info's producer string (that would differ between paths), the
  fallback is `-fdebug-prefix-map` plus `-fmacro-prefix-map`, with the same check.
- Red: at the review commit (no flag yet), `make target` in the repo and in a second clone `build/clone2` (`git clone`
  of the local repo; no network): the hashes differ (T-01 lesson M4 says they will).
- The flag then comes as the reviewed patch `docs/evidence/T-02/l2-prefix-map.patch`, applied with `git apply` and
  checked equal to the patch, as in T-01b. Green: the same two builds give the same SHA-256 for every file in
  `build/target/x86_64/`. Evidence: `docs/evidence/T-02/second-clone.md` (commands, both hash lists, the commit).

### 6.2 Locks
`git mv docs/evidence/T-01/accel docs/evidence/T-01/host-tools.lock locks/` (the card says "move"; Q9). `qemu-run.sh`
reads `locks/`; `evidence.DEFAULT_LOCKS` is `locks/`; tests and comments follow. T-01 and T-01b documents keep the old
paths, which are true at their commits.

### 6.3 Runs follow the card
`locks/card` holds `T-02`. The Makefile reads it (refuses anything not `^T-[0-9]{2}[a-z]?$`) and sets `RUNS_DIR =
docs/evidence/<card>/runs`; `qemu-run.sh` refuses a `--runs-dir` other than that (stricter). A new card changes one
data line, in the lead's card commit, and no script (Q8).

### 6.4 Evidence chain
The T-01b guards stay as they are: git guard, blob stamp (it now also covers every staged fixture with `stage_blob`
lines), pinned QEMU, checked image copies, one parser, run cross-checks. `a6_check.py` and `features_table.py` learn
the sim suite (7.2, 7.3).

## 7. Host side
### 7.1 `host/evidence.py`
- The parser rules of 2.6.
- `expected_for` knows `sim` and `sim-m1` .. `sim-m13` (profile `sim`, make line `make sim[ MUTANT=mN]`).
- `DEFAULT_LOCKS` = `locks/`.
- New CLI `evidence.py trace-hashes RUN_DIR`: for each simd section its label, TRACE line count, and the SHA-256 of (a)
  its TRACE lines without `wall_ns`, (b) its WRITER/ACCEPT lines, (c) the whole section. These are A2's hashes.

### 7.2 `host/a6_check.py`
Rules per suite. `target-test`: unchanged, so the T-01b runs can still be checked. `sim`:
- `run_problems` as now; manifest and dump lines for `simd`, `sim_test`, `sim_client`, `prio_break`; every fixture
  staged and hashed; `make: make sim[ MUTANT=mN]`;
- a clean, complete `sim_test` section with one TEST line for each of T00-T14 and S1-S6, a TESTS line that agrees, and
  `END sim_test rc` equal to `DONE rc`; an acceptance run needs 21/21 PASS and `DONE rc=0`;
- acceptance runs only: simd sections S1, S2, S3, S4-replay1, S4-replay2, S4-live, S4-live-replay, S5 and S6, each
  exactly once, clean, `rc=0`, SUMMARY `complete=1` with counts equal to the lines, TRACE ticks 0 .. `ticks_total` each
  once and in order; the SCENARIO hash equals the manifest's hash of that fixture; the REPLAY hash equals the manifest's
  hash of the fixture schedule, or for S4-live-replay the SHA-256 of S4-live's WRITER/ACCEPT lines; both S4 pairs
  identical without wall time (a host-side check of A2 that doesn't rely on sim_test's own verdict);
- mutant runs: everything except the 21/21 rule and the simd-section rules.

### 7.3 `host/features_table.py`
`DEFAULT_LOCKS`; a run whose profile has no row (sim, tests, hello, none) is refused with exit 1 instead of being
ignored (stricter; my reading of "learns the sim suite", Q13).

### 7.4 Image and runner
- Makefile: `GROUPS := hello features sim tests`; `PROFILES := none hello features sim trace secpol` (`tests` is
  retired, Q7); a `sim` target (deploy `PROFILE=sim`, `MUTANT=mN` allowed, timeout 1200 s) replaces `target-test`;
  `MUTANTS := m1 .. m13` from `docs/evidence/T-02/mutants/`; the `sim` image stages `target/tests/fixtures/*` as
  `stage/fixtures/*` (sha256 and `stage_blob` lines; guest `/data/crashlab/fixtures/`, perms 444) and makes
  `/data/crashlab/out` (dperms 755); `RUNS_DIR` from `locks/card`; help text.
- `autorun.sh`: a `sim` profile: `BEGIN sim_test`, `sim_test bin fixtures out`, `END sim_test rc=N`, then every
  `out/*.trace` in name order (each a complete `simd.<label>` section written by simd; an unfinished one corrupts
  itself and the next, so it fails closed). The `tests` profile goes.
- `qemu-run.sh`: locks from `locks/`; the card check (6.3); suite `sim` needs profile `sim`, `sim-mN` (N 1-13) needs
  mutant mN; an explicit suite list (boot-test, features, trace, secpol, sim, sim-mN; `qemu` interactive only), and
  anything else is refused (stricter: today an unknown headless suite is accepted with whatever profile was built).
  `target-test` is refused (retired).
- Expected unchanged: `serial_dump.py`, `vmdk_extents.py`, `src_stamp.py`, `a5-check.sh`.
- README: the sim suite, its commands and where its evidence goes.

### 7.5 New host tests
- `sim_host.c` + Python: every fixture parses; one refusal test per rule (unknown, missing, duplicate key, out of
  range, not a multiple of 10, `\r`, leading zero, line too long, bad name); physics against `sim_model.py` on random
  inputs; the no-rounding invariant; contact and lidar edges; the lease rule; SHA-256 against `hashlib` (FIPS 180-4
  examples and the fixtures).
- `s1.expect` and `s3.expect` equal `sim_model.py` on their fixtures; `sim_test.c` includes neither `sim_core.h` nor
  `sim_scenario.h`.
- `contract_layout.c` and `test_contract_doc.py`: status v2, events v2, the lidar reading, the new constants (A4).
- Markers: one test per new parser rule. a6: a sim fixture run, and one failing case per rule (a relabel, a forged
  TRACE line in sim_test's section, a missing S4 section, an S4 pair that differs in one field, a SCENARIO hash that
  doesn't match). features_table: a sim run is refused; the committed T-01b features/secpol/trace runs still give the
  same 9 PASS rows (regression, F5). qemu-run: sim suites, the card check, an unknown suite refused. Mutants: each one
  listed has exactly one patch, applies to a copy and touches only simd's files.

## 8. Red and green
| Item | Red | Green |
|---|---|---|
| M-02 | m11 run: S5 FAIL | sim run: S5 PASS; prio_break no-repro |
| M-01 | m12 run: S6 FAIL | sim run: S6 PASS |
| L3 | m13 run: T10/T11 FAIL | sim run: T10/T11 PASS |
| L2 | two `make target` at the review commit (repo, `build/clone2`): hashes differ | the same two after the patch: identical |
| F5 | wording only | T03/T08 `seq` checks PASS in the sim run |
| m1-m10 | each mutant run: at least one FAIL (A3) | sim run: 21/21 |

Every build is clean: `make target` removes `build/target` and `build/mutants`, `make image` removes `build/image`.

## 9. Review package (R1, R26), before any unsandboxed run
`git diff 3c639f7 <review commit> -- Makefile host/ locks/ target/image/`, saved with its SHA-256 as
`docs/evidence/T-02/review-r1-r26.diff`, plus `l2-prefix-map.patch` (not applied). Then I stop.

## 10. Sequence and commits
`make host-test` before every commit; files staged by explicit path; nothing pushed.

| # | Where | Content | Commit |
|---|---|---|---|
| 0 | sandbox | this plan | `T-02: plan` -> **stop for the lead** |
| 1 | sandbox | contract v2, `scenario-format.md`, `trace-format.md`, `sim_motor.h` v2, `sim_lidar.h`, layout tests | `T-02: contract v2, scenario and trace formats` |
| 2 | sandbox | `sim_sha256.h`, `sim_scenario.h`, `sim_core.h`, `sim_host.c`, `sim_model.py` and their tests | `T-02: portable core and host tests` |
| 3 | sandbox | `simd.c`; `sim_motor.c` removed; compile check | `T-02: simd` |
| 4 | sandbox | `sim_test.c`, `sim_client.c`, `prio_break.c`, fixtures; `motor_test.c` and `motor_client.c` removed; compile check | `T-02: sim_test and fixtures` |
| 5 | sandbox | locks moved, `locks/card`, Makefile `sim`, autorun `sim`, qemu-run suites, ported tests, README | `T-02: sim suite in the Makefile, image and runner; locks/` |
| 6 | sandbox | parser, `trace-hashes`, a6 sim rules, features_table, tests | `T-02: the evidence chain learns the sim suite` |
| 7 | sandbox | m1-m13, `test_mutants.py`, compile check of every mutant | `T-02: mutants` |
| 8 | sandbox | review package and `l2-prefix-map.patch` (not applied) | `T-02: review package` -> **stop for the lead** |
| 9 | outside | L2 red: two `make target` | evidence commit |
| 10 | sandbox | `git apply` the L2 patch, checked equal to the patch | `T-02: L2 file-prefix-map` |
| 11 | outside | `sim MUTANT=m1` .. `m13`, `sim`, `features`, `boot-test`; L2 green: two `make target` | evidence commit |
| 12 | sandbox | a6, features_table, check-run and trace-hashes on the runs; `mutation.md`, `determinism.md`, `second-clone.md`, `report.md` | `T-02: report` |

Before each unsandboxed step I record free disk and memory. If a run doesn't give the expected result, I report it as
it is and stop; nothing is tuned. Escalation per the card (Fable 5.2 / high only after two failures on the same
problem, never for the M-01/M-02 work).

## 11. Unsandboxed commands (one approved prompt each, R1)
- Step 9: `make target`; `make -C build/clone2 target`.
- Step 11: `make sim MUTANT=m1` .. `make sim MUTANT=m13`, `make sim`, `make features`, `make boot-test`, `make target`,
  `make -C build/clone2 target`.

20 commands, each as `timeout --kill-after=30 1500 make ... > build/console/<name>.txt 2>&1`, its console output copied
into the run folder with `$HOME` replaced by `~` (T-01 convention). New under R1: the `sim` target, `MUTANT=m1..m13` on
it, and `make -C build/clone2 target` (Q14).

Acceptance, judged mechanically:
- A1: `python3 -I host/a6_check.py docs/evidence/T-02/runs` (sim rules) on the sim run.
- A2: `python3 -I host/evidence.py trace-hashes <sim run>` and a6's S4 rule -> `determinism.md`.
- A3: `mutation.md`, from the TEST lines of the 13 mutant runs.
- A4: `make host-test`.
- A5: `grep -n _NTO_CHF_FIXED_PRIORITY target/sim/simd.c`, S5 and m11; `second-clone.md`; T10/T11 and m13; the F5
  sentence in the contract; `ls locks/`.
- A6: `python3 -I host/evidence.py check-run` on the features and boot-test runs; `python3 -I host/features_table.py
  <T-02 features run> <T-01b secpol run> <T-01b trace run>` exit 0 (Q13).
- A7: `report.md`.

## 12. Ported and changed tests, each with its reason
- `motor_test.c` T00-T14 move into `sim_test.c` with the same checks; the ms windows become exact tick checks (the
  card); the tick, L3 and F5 checks are added (stricter).
- `test_qemu_run.py`, `test_mutants.py`, `scratch_repo.py`: target-test, m1-m7 and the lock paths become sim, m1-m13 and
  `locks/`, with the same assertions (the suite is retired, Q7).
- `test_a6_check.py`, `test_features_table.py`, `test_contract_doc.py`: lock path; contract v2 values. Their
  target-test cases stay as they are.
- No threshold changes: S5's 5 ms and the 10-tick lease come from the card.

## 13. Open questions for the lead
- **Q1 L3:** reset `last_accept_ns` and `last_accept_tick` to 0 on a new writer's open (recommended), or keep the
  previous writer's values?
- **Q2:** sections `simd.<label>` (one run has nine simd sections and duplicate names are corrupt) instead of the
  card's literal `simd`. OK?
- **Q3:** every scenario key required (no silent defaults; the card's defaults become the doc's standard values);
  robot length and velocity limit are constants, not keys; accel and brake must be multiples of 10 (no rounding
  anywhere). OK?
- **Q4:** contact = the person inside the robot's 600 mm footprint (so a reversing rear also counts); contact latches
  v = 0 for the rest of the run; x not clamped; lidar range 0 inside the footprint; an invalid reading carries range 0
  (fail closed). OK?
- **Q5:** lidar: an open with write access gets `EPERM`; `write()` on a read-only fd `EBADF`; a short `read()`
  `EMSGSIZE`. OK?
- **Q6:** WRITER open/close lines in the trace and the accept log (needed to replay IDLE and DISCONNECTED); in replay
  mode a live writer's open gets `EBUSY`. OK?
- **Q7:** retire the `target-test` make target, the `tests` profile and the qemu-run suite (their binaries are no
  longer built, R31b); T00-T14 live on in sim_test; `a6_check.py` keeps reading historical target-test runs. OK?
- **Q8:** runs folder from `locks/card` (recommended; explicit, reviewable), or derived from the newest card in
  `docs/tasks/` (no data line to change, but a card committed early would redirect runs)?
- **Q9:** `git mv` the two locks (the card's "move"), or copy them and leave T-01's as history?
- **Q10:** keep m11 (no fixed priority), m12 (no STALL) and m13 (L3 undone) as the red runs for M-02, M-01 and L3?
- **Q11:** status v2 adds `last_write_prio` (measured handler priority, the evidence for A5's "code and S5") and
  `mode`. OK?
- **Q12:** tick lateness measured from the previous tick, not from the timer's start (F2). OK?
- **Q13:** "features_table learns the sim suite" read as: it refuses runs of profiles it has no row for. For A6's
  "features_table.py exit 0", pass it the new features run plus the T-01b secpol and trace runs, or re-run `secpol`
  and `trace` too (two more runs)?
- **Q14 (R1):** approve `make sim`, `make sim MUTANT=m1..m13` and `make -C build/clone2 target`.
- **Q15:** the card names no network. `dispatch_create_channel()`'s channel flags for a resource manager can't be read
  offline (F3). Allow read-only `www.qnx.com/developers/docs/8.0/` pages (as R12 did) for `dispatch_create_channel`,
  `ChannelCreate` and `timer_create`, or proceed from the headers and let T11/T12 (close and SIGKILL disconnects) and
  S5 (measured priority) show whether it works?
- **Q16:** the command's `version` stays 1 (layout unchanged); status and events `struct_version` 2; the lidar reading
  `version` 1; the contract document is version 2. OK?
- **Q17:** the T tests' simd traces are not printed (simd is stopped with SIGTERM as in T-01; their evidence is the
  TEST lines). OK?

## 14. What this plan does not cover
- Controllers, the runner, `/dev/sim/log`, the checker, the dashboard and the baseline gate (R31e: T-03).
- Whether a controller can stop or signal simd, write into `/data/crashlab/out` or print marker-shaped lines (T-03,
  restricted security type; the parser already fails such runs closed).
- A hostile environment beyond what T-01b covers; the Makefile's unpinned tool lookups (Gate A list).
- Timing on real hardware.
- Size: about 2000 TRACE lines (about 150 KB of condensed log) per sim run, about 2 MB for the 16 runs committed.
