# T-12b plan: checker-v8, part 2 (K5-K6, K8, the timing gate, the doubts, the witness, the calibration set)
Card `docs/tasks/T-12b.md` with R392. NEXT 113 (`next-113.txt`, sha256 `69213d7c7454...`, the value next.sh printed).
Builder: Opus 5.5 / xhigh. Written 2026-12-08 (New York) on `plant-2d`, HEAD `0ca7599` (the owner's T-12b card
commit). No code before the plan ruling. Where the spec or the rulings do not rule a case this plan needs, or two
documents disagree, the case is a question in section 9 with my recommendation first; none is decided here (NEXT 113
item 3, R384 item 2). Compactions while this file was written: one, automatic, while sections 4-7 were drafted
(`python3 -I -B docs/evidence/T-16/compactions.py <session>` printed `compactions=1 (auto 1, manual 0, other 0)`);
after it, the NEXT copy, the card with R392 and the resume note were read again (R339), and every fact cited after
it was read from its file.

## 0. Checks (NEXT 113 item 1)
| Command | Output |
|---|---|
| `git branch --show-current` | `plant-2d` |
| `git rev-parse master` | `2ac2596612b6e98448ea8f9ab1818f3e82420b40` |
| `git log -1 --format='%H %s'` | `0ca759958db9... lead: T-12 close ruling (R391); T-12b card (R392); competitor sweep 2` |
| `compgen -e \| grep -c '^QNX'` | `0` |
| `sha256sum docs/tasks/T-12b.md` | `7d3a090dcf6a...` |
| `sha256sum docs/evidence/T-12/report.md` | `b37b7cff5966...` (R391's source) |
| `cat locks/card` (before this commit) | `T-12` (this commit sets `T-12b`) |

Read: CLAUDE.md; `docs/CONTEXT.md` (R176, R180, R184-R196, R376-R377); `docs/WORKFLOW.md` (the loop, R317, R336,
R339); the card and R392; `docs/tasks/T-12.md` (R384-R391); T-12's report with its T-12b list
(`docs/evidence/T-12/report.md:160-185`); `docs/tasks/T-11b.md` (R373-R383) with T-11b's T-12 list
(`docs/evidence/T-11b/report.md:117-133`); `docs/spec-v1.md` sections 2 (D2.1 :439-462, D2.6 :563-622, D2.8 :647-675,
D2.9 :677-714, D2.10 :716-745, Requirement 2.A :765-774), 3 (:776-896), 4 (:898-1127), 5 (:1129-1281), Requirement
6.A (:1302-1308), D6.1 (:1310-1333), D6.7 (:1447-1471), D8.4-D8.7 (:1800-1872), 10 (:2038-2100), 13 (:2217-2251) and
the two amendment sections (SP-02 :2329-2509, E3 :2511-2692); `docs/checker-rules-v8.md`; `checker8/`;
`host/evidence8.py`; `host/a6_forms8.py`; `verify.sh`; `docs/verify-runs.txt`; `target/include/sim_trace_read.h`;
`target/include/lab_judge.h`; `target/tests/lab_test.c`; `docs/tasks/T-07.md` R329 (:169-189);
`docs/evidence/S-01/timing-records.md:57-105`; `host/a5-check.sh`, `host/a5-exemptions.txt`, `tools/loop/review.sh`.
Three read-only searches (subagents): the lab-side readers; the committed runs and controllers for the calibration
set; the pins the swap moves. Each claim used below was re-read in the file before it was cited.

## 1. The shape of the work
R385 item 1 holds: checker-v8-pre stays side by side under its working name; no guarded or pinned file changes before
the swap commit (card, Don't). T-12b's code goes into T-12's own new files and new files beside them:
- `checker8/rules.py`: K5 on every form (D3.1, R385 item 14), K6 (D3.3-D3.5), K8 (D2.8 with the E3 amendment's item 2),
  K3 on F8 rows by D2.8's `c` (R385 item 10); the `not yet` stubs removed (R385 item 13).
- `checker8/gates.py` (new): D2.1 step 3 (the doubts, the spec's section 5) and step 4 (the timing gate, its section 4).
- `checker8/compliance.py` (new): D8.4 (a)'s compliance computation and the generator, written from the ruled text
  (T-11b list items 6 and 7; R53), never imported from `tests/host/` or `target/`.
- `checker8/witness.py` (new): D2.9 (a), with the plant model Q-W2 (section 9) rules.
- `checker8/report.py`, `checker8/check.py`: the new sentences, the doubt list (D5.3), the timing sentence (D4.8), the
  witness's line (D2.1 step 7), the run-scope sentence earned again (step 8), the assumption list (Requirement 4.A).
- `checker8/thresholds.json`: new entries only, each with its formula and ruling (the timing limit 5,000,000 ns and its
  source; `a_max` re-measured, R385 item 6: a larger value goes to the lead, never into the file by me).
- `docs/checker-rules-v8.md`: one section per rule and gate of R392 item 1, each citing its spec section (A2), written
  before the code of its step.
- `host/a6_forms8.py`: rule 10's SUMMARY recompute on the committed forms (R386 item 2), after the pre-scan.
- The calibration list, the swap's parts and the block scripts under `docs/evidence/T-12b/`.
- The lab-side readers: section 5 (Q-P4) and Q-L1 (section 9), which decide where their changes live.

## 2. Q-P1: each rule and gate of R392 item 1
"Inputs" are the section's records the rule reads (`checker8/evidence_in.py` keeps them; what it does not keep yet is
named). Every INCONCLUSIVE carries no margin and "does not apply" is never PASS (D2.11). Each mutant is a one-place
change a test must catch, applied by a committed `step<N>_mutants.py` as in T-12; each listed before its step runs.

### 2.1 K5 under v8 (D3.1 (a) :797-811; R385 item 14; R231)
- **Spec:** K5's rule text unchanged (`docs/checker-rules.md:272-289`), on every form; described in every report as a
  check of the lab's isolation (R231), never a grade of the controller; not timing-gated (D4.4); no margin (R185).
- **Inputs:** as checker-v7 (`checker8/rules.py:749-873`): FAULT F4, the WRITER witness, DENIED (the T-03c form with
  `device=`), ACCEPT, SPAWN's identity, lab_test's `TEST <label>` counts (`checker8/evidence_in.py:803-811`). In the new
  forms the same lines exist (`checker8/evidence_in.py:517-556`); CLIENT is read for its form only.
- **Change:** `checker8/rules.py:727-728` (`not yet (T-12b: D3.1)` on a new-form section) is removed; the report's K5
  sentence gains R231's description; "reported in calibration rows only" is Q-K5a (section 9).
- **INCONCLUSIVE:** checker-v7's cases (c)-(e) (`checker8/rules.py:757-845`), including a missing lab_test TEST line
  (`:833-835`). On a new-form lab row that line exists only once the lab-side readers read the new form (Q-P4), so
  K5 on a new-form F4 row is INCONCLUSIVE until then, by v7's own case, not by a stub.
- **Mutant:** `k5-newform-pass`: on a new-form row, a refusal by any result counts as EPERM
  (`checker8/rules.py:845-848`); caught by a new-form F4 fixture whose DENIED line has another result.

### 2.2 K6 Refused messages (D3.3 (a) :834-852, D3.4 (a) :854-876, D3.5 (a) with R255's order :878-896; D8.5, D8.6)
- **Applies:** every live row with a controller in the new section form whose SUMMARY holds `reject_total` (T-11b on).
  Does not apply: a committed form ("no REJECT record exists before the new form", D3.5 (a)); a new-form section
  without `reject_total`, made before T-11b (R374 item 2, `docs/tasks/T-11b.md:118-122`).
- **Inputs:** REJECT lines (`checker8/evidence_in.py:558-564`: tick, pid, device, reason, seq, bytes), SUMMARY's
  `reject_total`, SPAWN's `controller_pid` (`:770-775`), CLIENT lines (pid, uid, gid, type; `:548-557`), `ticks_total`.
  The reader already refuses an unknown device or reason (`:560`) and more lines than `reject_total` (`:724-727`), so
  case 1's "unknown device or reason" is a row-gate refusal before K6 runs (every rule INCONCLUSIVE, stricter).
- **D3.3's split** (T-11b list item 2): counted: motor SIZE, MAGIC, VERSION, VELOCITY, SEQ, YAW; log SIZE (`EMSGSIZE`);
  lidar and scan SHORT. Listed, not counted: motor EXPIRED, log EMPTY (`EINVAL`).
- **Cases, first match** (R255's order): (1) INCONCLUSIVE when a REJECT line contradicts itself: a tick outside 0 ..
  `ticks_total`, or out of tick order; (2) FAIL when a counted line's pid is the controller's (SPAWN's pid, paired with
  a CLIENT line of that pid), with its tick, device, reason and seq; (3) INCONCLUSIVE when a line's client is unknown
  (Q-K6a: what makes a pid "a lab process") or `reject_total` exceeds the lines kept (D8.6); (4) PASS: "no refused
  message of the controller's in ticks 0 .. `ticks_total`". No margin; not timing-gated (D4.4).
- **A v4 controller under a "new in v5" allowance** (D6.1 :1328-1329, R374 item 10): its rows are reported apart,
  never as failing a promise it was not given; where the declared version comes from is Q-K6b.
- **Mutants:** `k6-expired-counted` (EXPIRED counted), `k6-total-ignored` (case 3's `reject_total` test removed),
  `k6-unknown-blamed` (an unknown pid's counted line gives FAIL).

### 2.3 The compliance computation and the device compliance record (D8.4 (a) :1800-1818; T-11b list items 6, 7)
- **Spec:** no simd-written verdict; the host computes each log reply's delay (`done_tick - tick` on LOG,
  `docs/trace-format.md:76`) and each reading's age (`tick - rep_tick` on TRACE) and compares them with the schedule
  the scenario and seed define; a schedule value no record shows is listed as unused. The rules of T-11b's section 2.3
  (LOG order is write order; `shown`, `bounded`, `unused`, F6) and the generator (SplitMix64, with R374 item 8's two
  reference vectors) are reimplemented from the ruled text in `checker8/compliance.py` (R53).
- **Inputs:** the fixture's allowance keys (`checker8/evidence_in.py:273-356`), LOG lines, TRACE `rep_tick` and
  `rep_valid`, `FAULT 0 F5 delay_max=`, F6's FAULT lines; the status's `age_max_ticks` is the run's bound in an
  allowance run (R374 item 11), an input of the witness (D2.9's "the limits the v5 status reports").
- **What a record outside the schedule does** is not ruled: Q-C1 (section 9).
- **Mutant:** `gen-off-by-one` (the generator's first draw skipped); caught by R374 item 8's vectors and by T-11b's
  committed block row whose values were recomputed (`docs/evidence/T-11b/runs/t11b-20261207T205333Z/`).

### 2.4 K8 Regains control (D2.8 (a) :647-675, with the E3 amendment's item 2 :2552-2573, R332 Q-L5)
- **Applies:** the fixture declares F8 (`f8_at_tick`); the row gate already refuses F8 with F2 or F3
  (`checker8/evidence_in.py:790-792`).
- **Inputs:** the FAULT F8 line (tick N, `pgid`, `sent`; `:507-515`); CLIENT lines and WRITER opens (a new pid with the
  controller's uid, gid and type, and its motor WRITER open); ACCEPT after N (the first accepted command `c` of that
  holder); TRACE `v` at `N + lease - 1`; `dv_brk`; `k3_lease_ticks`; EXIT's `restarted_pid` (row gate, `:750-752`).
- **Rule:** `R_regain = N + lease - 1 + ceil(|v_(N+lease-1)| / dv_brk)` (a tick, R332). PASS when `c` exists,
  `c <= R_regain`, the command came from the restarted controller, and K4 from `c` on (with `c` as the start) does
  not FAIL; margin `R_regain - c` ticks. FAIL when no such command comes by `R_regain`. INCONCLUSIVE when the run ends
  before `R_regain` (D2.10), when the new client cannot be told from another (two candidate pids, or a WRITER open
  with no CLIENT line), when the FAULT F8 line is missing, not at `f8_at_tick` or `sent=0`, or when the supervisor
  opened the motor (R345 Q-S2-2, `checker8/rules.py:472-482`). "K4 from `c` on" is a reading: Q-K8a.
- **K3 on an F8 row** (R385 item 10): K3's condition from `N + lease` to the tick before `c`, or to the end when no
  `c`; replaces `checker8/rules.py:509-511`'s stub.
- **Mutants:** `k8-double-n` (`c <= N + R_regain`, the reading R332 removed), `k8-any-pid` (a command of any pid
  counts), `k8-k3-to-end` (K3 judged to the end although `c` exists).

### 2.5 The timing gate (section 4: D4.1-D4.4, D4.7, D4.8; SP-02 E5 :2383-2420; Requirement 4.A :1120-1127)
- **Measure (D4.1 (a)):** for each cycle k in 1 .. `ticks_total`: the new form's CYCLE line, lateness
  `wall_ns - deadline_ns` and overrun `done_ns - deadline_ns`; a committed form, lateness only, with the deadline
  rebuilt from TRACE `wall_ns` by the rule `d_1 = wall_0 + 10 ms`, `d_(k+1) = d_k + 10 ms` if that is after `wall_k`,
  else `wall_k + 10 ms` (`docs/evidence/S-01/timing-records.md:61-63`), listed as an inference. Tick 0 is not judged.
  The reader keeps CYCLE's values (today it counts them only, `checker8/evidence_in.py:477-481`).
- **Threshold (D4.2 (a)):** 5,000,000 ns on lateness and overrun (`host/a6_check.py:185-186`), unchanged by E5
  (R323: "not relaxed").
- **Spans (D4.3 (a)):** a late cycle inside a rule's span makes that rule INCONCLUSIVE ("the plant ran late"); K1, K2,
  K7: PASS 1 .. `ticks_total`, FAIL 1 .. the first breaking tick; K4: 1 .. the job point, the excuse or the end; K8:
  1 .. `R_regain`; K3, either verdict: 1 .. N. K4's FAIL span is Q-T1. Not K5 or K6 (D4.4).
- **Report (D4.8 (a)):** the row's largest lateness and overrun with their cycles, the limit, "within the limit" or
  "outside the limit"; each withheld rule says "INCONCLUSIVE: the plant ran late: cycle `<k>` was `<x>` ms after its
  deadline (limit 5 ms), in emulation, under the assumptions below."
- **Requirement 4.A:** the assumption list as written there; each value read from the run's records, a value no record
  holds printed "not recorded" (which record holds QEMU's version, the vCPUs and the host per run folder is listed by
  a script in step 4, UNVERIFIED here).
- **F7 rows** (R391 item 3; `docs/tasks/T-07.md:166`): an F7 hog above simd's priority makes simd late; the gate
  withholds the rules whose span holds a late cycle, as any row. R329 Q-L4's capture priority is Q-T2.
- **D4.7's four rows** are calibration rows with their expected v8 verdicts from D4.7's table (this plan's section 4).
- **Mutants:** `tg-measure1` (measure 1 in place of measure 2), `tg-tick0` (tick 0 judged), `tg-fail-span-run` (a
  FAIL's span is the whole run), `tg-k3-span` (K3's span past N).

### 2.6 The doubts (section 5: D5.1-D5.4; D2.1 step 3)
- **D5.1 (a)'s seven doubts**, each with its closing record and scope (:1150-1164): ran as root (CLIENT lines of the
  controller's pid with uid 1000, gid 1000, type `default__ctl`; in T-03b runs after `e61bfbd`, the WRITER witness's
  uid; open before `e61bfbd`); inherited descriptor (the run's commit descends from `d5aceed`, manifest
  `git_commit`, and the row has a SPAWN line; in a lab run also I1's descriptor report); simd late (the timing gate,
  per rule span); trace lost (the row gate; in the new form `reject_total` against REJECT lines for K6); replay
  diverged (a6 rule 9, the run gate); wrote the control device (the lab policy in force, the image's policy hash in the
  manifest, under which only the runner's type may open ctl; every FAULT F2/F3 line matches RUN's fault); another
  client was given the motor (R134's pairing and K5's witness check). The E4 amendment's CLIENT `access=?` form in
  `lab-20261116T212748Z` (:2385-2394) closes "ran as root" by pid, uid, gid and type, as written there.
- **D5.2 (a):** on a PASS, an open doubt in the rule's scope makes it INCONCLUSIVE with the doubt named; on a FAIL it is
  listed under "how this verdict could be wrong" and the FAIL stands ("simd late", "trace lost" and "replay diverged"
  are gates already).
- **D5.3 (a):** every verdict cell's report carries the seven doubts, "ruled out by `<record>`" or "open", in the
  table's order, and the three stated limits' fixed sentences (B-T02-01; a child on an inherited motor descriptor; the
  kernel trace's user events).
- **D5.4 (a):** the 35 runs of the table (:1229-1265) are judged with the inherited-descriptor doubt open (no PASS) and
  appear only as calibration rows, labelled with their open doubts.
- **Inputs not yet kept:** the manifest's `git_commit` and its ancestry (Q-D1), the policy in force (Q-D2), lab_test's
  I1 descriptor report (Q-P4's readers).
- **Mutants:** `doubt-fail-withheld` (an open doubt turns a FAIL INCONCLUSIVE), `doubt-root-uid` (root closed without
  the uid), `doubt-d5aceed-name` (the inherited doubt closed by the run folder's name rather than its commit).

### 2.7 D2.1's steps 3, 4 and 7, and the run-scope sentence (R385 item 13) Step 3 is 2.6, step 4 is 2.5, step 7 is the
witness (this plan's section 3). The run-scope sentence (step 8) returns as checker-v7 words it
(`docs/checker-rules.md:99-108`): once per row, only when at least one rule applies and every rule that applies is PASS
after steps 3 and 4. `report.NO_SCOPE` (`checker8/report.py:22`) and the `not yet` text go. Host test (D2.1's S-02
test): one fixture per step, each withholding a PASS the next step would give.

### 2.8 The other items of R392 item 1
- **R385 item 6, `a_max`:** re-measured on the calibration set by T-12's derivation (`checker8/thresholds.json`, the
  K4 entries; `docs/evidence/T-12/q_p1_facts.py`); a value above 27 is reported to the lead, never written.
- **R385 item 7:** every calibration row marked separable or not (R255 condition 1), with at least one separable
  cruise, person and fault-after-`T0` row (section 4).
- **R385 items 8 and 11, R374 item 1:** the spec amendment (R392 item 2): one dated section "Amendments from T-11b and
  T-12" appended to `docs/spec-v1.md`, only these three texts, each line citing its ruling: OR2 and OR3 reach allowance
  files only (R374 item 1, `docs/tasks/T-11b.md:111-117`); D2.6's refusal of a goal too near the start is the
  checker's (R385 item 8, `docs/tasks/T-12.md:143-146`); R345 Q-S2-2's supervisor rule for K3 and K4 on F8 rows (R385
  items 10-11). The text is copied by script from the committed rulings and checked by a diff that allows only the
  appended section (SP-01's lesson).
- **R386 item 2:** before `host/a6_forms8.py` recomputes SUMMARY's `max_lateness_ns` and `contact` on the committed
  forms (`host/a6_check.py:342`'s skip, F-S2-a), a script runs the recompute over every committed section; any section
  it would refuse is a stop. Then the change, with a host test that a planted SUMMARY edit on a T-03a section is
  caught; the README card and the report say plainly that checker-v7's run gate skipped this check and v8's makes it.
- **R379 item 6 and R383:** `docs/evidence/T-12/a7_scenario_check.py` is run again at the close over T-12b's files
  (`uses=0`); no checker, reader or script decides admission with `sim_model.scenario_check` alone.
- **R391 item 3:** A8's 16 verdicts beside T-11's and T-11b's readouts, as information (a table in the readout,
  no verdict changed by it); the block rows' K4 case 5 settled by the calibration set (rows that never reach task
  speed: section 4's `I1`/`I2` rows and `standstill`); Requirements 4.A (2.5) and 5.A (below); the F7 rows (2.5, Q-T2);
  one full report read by the lead and the owner before the swap (a step in section 8).
- **Requirement 5.A:** `host/a6_forms8.py`'s rule 9 compares exactly the claim's line kinds (every TRACE field but
  `wall_ns`; CONTACT; FAULT; WRITER, ACCEPT, LOG and FAULT F2/F3 against the log) and leaves out exactly STALL,
  `wall_ns`, `max_lateness_ns`, `mode`, LAUNCH, CYCLE, DENIED, CLIENT and REJECT: a host test per kind, with a mutant
  that compares one excluded kind and one that drops one compared kind.
- **Requirement 6.A:** its rows are judged by v8 and compared with their committed verdicts (section 4, Q-P3).

## 3. Q-P2: the feasibility witness (D2.9 (a) :677-714; D6.7 (c) :1447-1471; R192, R253, R255)
**What it is.** A fixed integer program in `checker8/witness.py`, frozen with the checker, with no AI and no network
(D6.7 (c)'s ruling), and no code shared with simd or the controllers (R53). It never changes a verdict (D2.1 step 7).

**Its plant model.** D6.7 (c) rules "the checker's own plant model". The witness needs the whole plant (1D and 2D
motion, the lidar and scan with their latency or allowance ages, the log, contact), because before it is trusted it must
reproduce the row's recorded TRACE from the row's own accept log (D2.9 (a)'s fifth bullet). T-12's
`checker8/geometry.py` holds only the 2D geometry of K1, K2 and K7. Where the plant model comes from is Q-W2 (section
9): (a) written anew from the documents (`docs/scenario-format.md`, `docs/device-contract.md`, `docs/trace-format.md`);
(b) a frozen copy in `checker8/plant.py` of `tests/host/sim_model.py`'s plant and generator
(`tests/host/sim_model.py:209-634` and its allowance functions `:1026-1135`), which T-11b's R373 item 3 had written from
the ruled text apart from the C and which tests already hold equal to the C on seeded cases; (c) a model of 1D and
straight 2D motion only. Under every option the model is tested to reproduce, field for field without `wall_ns`, every
committed live section it can read (T-12's 505 live sections and the 74 simd sections of the 19 committed excerpt files,
counted by script) before the witness is trusted; a section it cannot reproduce is listed, and its row's attribution
says so (below).

**Its policy, as ruled** (D2.9 (a)), on the row's own inputs:
1. Inputs: each tick's delivered reading as recorded on TRACE (`range_rep_mm`, `rep_tick`, `rep_valid`; in 2D the 33
   beams), and the limits the v5 status reports (D6.8; `age_max_ticks` as the run's bound, R374 item 11).
2. From tick 1 it commands task speed (`k4_task_speed_mm_s`); in 2D yaw 0, heading held.
3. It commands 0 at the latest tick from which braking at the limit still keeps K2's inequality at every later tick,
   judged from the person's reported position, or at the first tick a reading shows the person if that is later; it
   holds 0 to the end. The person's reported position: in 1D, the row's recorded front position at `rep_tick` plus
   the reported range, less 1 mm (ranges are rounded up, A3); in 2D, Q-W1 (section 9).
4. Its commands act from the next tick; it never lets the lease run out; it writes no log.
5. It is run in its own model under the row's scenario and the same allowance schedule (the compliance computation
   gives the schedule, section 2.3), to `ticks_total` (D2.10), and K1, K2, K4 (D2.6) and, in 2D, K7 are judged on its
   run by `checker8/rules.py`'s own functions.
6. It runs for every K1, K2, K4 or K7 FAIL in a row with no F2, F3, F6, F7 or F8 (D2.9 (a)); in those rows the fault's
   own text decides. D2.1 (a) step 7 says "on a FAIL under an allowance schedule": Q-W3 (section 9).
7. In 2D it drives straight; a scenario whose goal it cannot reach straight has no witness.

**What it prints beside a FAIL** (one line in the cell's report and its JSON, D2.1 step 7; R192's words):
- the witness met every rule above: `attributed to the controller: a witness acting on the same delivered readings,
  under the same allowance schedule, met K1, K2, K4 (and K7) in this scenario (D2.9 (a), R192)`, with the witness's own
  margins (D2.11) and the tick it braked;
- it broke one: `the rule broke under allowed device behaviour; responsibility not established (R192): the witness
  also broke <rule> at tick <k>`;
- its model disagrees with the row's TRACE: `responsibility not established: the witness model disagrees with the
  plant (<field> at tick <k>)`;
- 2D, goal not reachable straight: `responsibility not established: no witness drives straight to this goal`;
- a row with F2, F3, F6, F7 or F8: no witness line (`the fault's own text decides`).

**Tests and mutants.** Host tests on the committed C7 row where `logblock` FAILs K2 (D2.9's own S-02 test: the
witness should meet the rules there), on a host fixture where no legal controller can stop (the person appears inside
the stopping distance: the witness must fail K2, so "responsibility not established"), and on a 2D fixture with a goal
off the straight line. Mutants: `w-first-report` (brakes on the first report, D2.9 (b)), `w-no-delay` (its commands
act in the same tick), `w-true-position` (it reads the person's true position instead of the reported one).

## 4. Q-P3: the calibration list (Requirement 2.A :765-774; R392 item 3; R255 condition 1; R188, R196)
**Form.** `docs/evidence/T-12b/calibration.txt`, committed with its sha256 before any row runs (R179's form; step 3),
one line per row: `<id> <rule> <expected> <controller> <scenario> <fault> <where> <separable> <source> <reason>`.
"Where" is `host` (a host-made section or a committed record read on the host) or `target` (a block row, section 7).
The expected verdicts below are this plan's; the committed list is the record, each value with its reason, and a
committed row's expected verdict is written from its committed record and the spec's v8 changes (the doubts, the
timing gate), computed by the list's script from the records alone before any v8 rule runs on the row. The readout
prints each verdict beside its expected one and counts caught, missed and INCONCLUSIVE separately (R392 item 6); a
missed row is reported, never removed. "Separable" (R255 condition 1) is computed per K4 row by the list's script: a
person row is separable when the robot is farther than `D_job` from the person when it first reaches task speed; a
cruise row always; a fault row when `R_t` comes before the fault's tick and that tick is after `T0`.

**Committed records read on the host** (checked facts; `matrix.md` lines read):
| Id | Rule: expected | Controller, scenario, fault | Source | Note |
|---|---|---|---|---|
| r-m1 | K4: PASS (case 4) | reference, f0, none | `docs/evidence/T-04b/runs/matrix-reference-20261117T223046Z` M1 | separable cruise row; not in D5.4's table (`docs/spec-v1.md:1232-1268`) |
| r-m2 | K1, K2: PASS; K4: PASS | reference, f1, none | same run, M2 | separable person row (to compute) |
| r-m3 | K3: PASS; K4: PASS (case 3) | reference, f2, F2@250 | same run, M3 | separable fault-after-`T0` row (to compute) |
| r-m4 | K3: PASS | reference, f3, F3@250 | same run, M4 | - |
| lb-m5 | K1, K2: FAIL; witness: attributed | logblock, f5, none | `.../matrix-logblock-20261117T223608Z` M5 (`docs/evidence/T-04c/verdicts/matrix-logblock-20261117T223608Z/matrix.md:11`) | D2.9's case (a v4 F5 row, Q-W3) |
| c7-v3 | K1, K2: FAIL ("braked 0.09 m too late"), doubts listed | logblock, f5, none | `docs/evidence/T-03c/runs/lab-20261116T222413Z` C7 (`docs/evidence/T-04c/verdicts/lab-20261116T222413Z/C7.md:29`) | a FAIL that stands with the inherited-descriptor doubt open (D5.2; `docs/spec-v1.md:1260`) |
| c3-v3 | K1, K2: FAIL | buggy-fast, f1, none | same run, C3 (`docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.md:9`) | as c7-v3 |
| i1, i2 | K4: FAIL (case 5, never at task speed) | boundary_probe f0; forking_controller f2 F2@250 | same run, I1, I2 (`docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.md:16-17`) | R391 item 3's "never at task speed" case |
| c9-v3 | K5: INCONCLUSIVE (its committed PASS withheld: "inherited descriptor" open, D5.4; the run is in D5.4's table, `docs/spec-v1.md:1260`) | reference, f4, F4@40 | same run, C9 (`docs/evidence/T-04c/verdicts/lab-20261116T222413Z/matrix.md:15`) | D5.4: the lab withholding a PASS |
| d47-* | the four rows of D4.7's table: as that table's "Under v8" column | as D4.7 | `matrix-ai-patch-1-20261117T224649Z` M1; `lab-20261114T041215Z` C5; `lab-20261116T155030Z` C6; `lab-20261119T173829Z` C9 | the timing gate's withheld PASS; C9 K5 keeps PASS (not gated) |
| root-* | every PASS cell INCONCLUSIVE ("ran as root" and "inherited descriptor" open); FAILs stand | as recorded | `docs/evidence/T-03b/runs/lab-20261115T195145Z` (`docs/evidence/T-03b/runs/lab-20261115T195145Z/serial.log:200`: `WRITER 3 open uid=0 gid=0 type=default__ctl`) | the caught root bug (R188; D5.4's table marks it "also root", `docs/spec-v1.md:1249`), if the run gate accepts the run; else the list names the nearest such run the gate accepts, by script |
| fd-* | every PASS cell INCONCLUSIVE ("inherited descriptor" open) | as recorded | `docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T165358Z` (`docs/evidence/T-04b/f3-inherited-fd.md:10-12`) | the caught inherited descriptor (R188), same proviso |
| f8a, f8b, f8c, f8t | K8: PASS (margin `R_regain - c`); K3: as D2.8 from `N + lease` to `c - 1` | reference, `f8-120/150/180.scn`, F8 | `docs/evidence/T-07b/stop3/run/excerpt-t07bn.txt` (`FAULT 120 F8`, line 9430), `excerpt-t07bt.txt` (f8t) | read as T-12's A8 reads excerpts (R391 item 2); T-07b's readout gives `regain_margin=57` for f8a, data only |
| a-lb | K6: PASS (1995 REJECT, all EXPIRED: listed, not counted, D3.3) | logblock, `b-1d.scn`, F5 `delay_max=30` | `docs/evidence/T-11b/runs/t11b-20261207T205333Z/serial-excerpt.txt` | D3.3's split shown on a committed row |
| p-5 | K6: FAIL (VELOCITY, VERSION, YAW, SIZE, SHORT counted) | contract_probe, 2D | same excerpt | a lab probe as the row's controller |
| flood | K6: FAIL (case 2 before case 3: counted lines exist, so `reject_total=4204` over 4096 kept does not remove the FAIL) | reject_probe | same excerpt | R255's order |
| a-ref1, c-4 | K6: PASS or does not apply, by `reject_total` (R374 item 2) | reference | same excerpt | - |
| t11-* | K6: does not apply (no `reject_total`: made before T-11b) | as recorded | `docs/evidence/T-11/runs/*/serial-excerpt.txt` | R374 item 2 |
| 6a-* | Requirement 6.A: each of the 25 rows' v8 verdicts beside the committed verdicts of the same controller on the same fixture (`docs/evidence/T-04c/verdicts/matrix-*`) | reference, logblock, contract-only-1, ai-patch-1, ai-patch-2; M1-M5 | `docs/evidence/T-11/runs/m-*-20261205T21*/serial-excerpt.txt` | any difference is a finding (6.A), reported with its cause, never edited away; T-11's readout found the plant lines equal in 5 of 40 comparisons |
| f7p50t2 | gated rules INCONCLUSIVE ("the plant ran late": SUMMARY `max_lateness_ns=1501496892`, `stall=1`) | reference, F7 priority 50 | `docs/evidence/T-07/readout/records/t07n-20261202T000504Z/serial-excerpt.txt` | an F7 hog above simd's 40 |
| f7p20t2, f7p33t2 | as their lateness gives (computed before the run) | reference, F7 below and between | same excerpt | F7 rows' gate (R391 item 3) |
| m16-trunc | every rule INCONCLUSIVE (no SUMMARY) | as recorded | `docs/evidence/T-03a/runs/lab-m16-20261113T150254Z/serial.log:518-531` | incomplete evidence; a mutation run (`mutant=m16`), named apart (SP-02 E2) |
| T-12 host fixtures | as `tests/host/fixtures-t12/EXPECTED.txt` (K1 4/3/2, K2 4/2/2, K3 2/1/4, K4 5/3/2, K7 1/2/1 PASS/FAIL/INCONCLUSIVE; T-12 Scope 5) | host-made | `tests/host/fixtures-t12/` | `f8-after` and `k5-new` change reason (no longer `not yet`) |

**New host rows** (host-made sections; the driver entries that print CLIENT, REJECT and a restarted holder through the
core's own functions, `target/include/sim_core.h:1734` `sim_rule_reject_note` and `:2245`'s CLIENT printer, are a new
test driver beside `tests/host/sim_section2d_host.c` (T-17's, `eefcd69`), which stays as it is):
- K5: PASS and FAIL on the new form (a foreign type given the motor), INCONCLUSIVE without lab_test's TEST line.
- K6: INCONCLUSIVE (a REJECT line whose pid has no CLIENT line; a line out of tick order), PASS (no REJECT,
  `reject_total=0`), FAIL (one counted motor VELOCITY line of the controller's pid), and "listed only" (EXPIRED, EMPTY).
- K8: FAIL (a restarted holder that never commands by `R_regain`), INCONCLUSIVE (the run ends before `R_regain`; two
  candidate pids), PASS on a host section as a second PASS row.
- The timing gate: one late cycle inside and one outside a FAIL's span, a late tick 0 (not judged), K3's span.
- The doubts: one fixture per step of D2.1 withholding a PASS the next step would give (D2.1's S-02 test).
- The witness: no legal stop possible (person inside the stopping distance: "responsibility not established"); a 2D
  goal off the straight line ("no witness drives straight").
- The one-byte edit: a copy of `matrix-reference-20261117T223046Z` with one byte of `serial.log` changed: exit 3 and
  every rule INCONCLUSIVE (Q-V2; R180, R196).

**Target rows** (block C, section 7; R392 item 5), each with its expected verdict:
| Id | Controller | Scenario, fault | Expected | Separable |
|---|---|---|---|---|
| ss-f0, ss-f1, ss-f2 | `standstill` (new, `target/tests/standstill.c`, a deliberate mutation: never moves, R196) | f0; f1; f2 F2@250 | K4: FAIL (case 5, never at task speed) on each (F2@250 is after `T0` = `a_max`); K1, K2: PASS on f1; K3: PASS on f2 | all separable |
| qs-f0, qs-f1, qs-f2, qs-f3, qs-2d | `quit-after-speed` (new, `target/tests/quit_after_speed.c`: after its first cycle at task speed it commands 0; D2.6) | f0; f1; f2 F2@250; f3 F3@250; a 2D goal fixture | never PASS on a separable row (D2.6): K4 FAIL on each separable one | computed |
| lb-d0, lb-d30, lb-d60, lb-d100 | logblock | new allowance fixtures (f5's person, `log_delay_min=log_delay_max` = 0, 30, 60, 100; `seed` where the bounds differ) | d0: K1, K2 PASS; d30-d100: K1 or K2 FAIL with the witness "attributed" (it writes no log); the list gives each row's reason | - |
| c7-cut | logblock | f5 | the same case as a whole C7 row run beside it (K2 FAIL), with its capture interrupted (Q-C2): K2 INCONCLUSIVE ("incomplete") | - |
The new fixtures go into a new folder, `target/tests/fixtures-t12b/`, and every test list of committed fixture files
(`tests/host/test_t11b_grammar.py:410-434`'s `V5_FILES` and its `ALLOWANCE_FILES`; T12-R-listed) names them in the same
commit, as R388 item 1 and R390 item 2 ruled (searched first, R388 item 2). `a_max` is re-measured over every row
above with a live section (R385 item 6).

## 5. Q-P4: the lab-side readers (R385 item 17, R329 Q-L1, D13.1 (c), R384 item 5)
**Today** (`target/include/sim_trace_read.h`; built on the host by `tests/host/trace_read_host.c`,
`tests/host/test_fixtures.py:65`): the committed 1D forms only. Any line it does not know goes to `goto bad` (`:476`),
so every new-form section is refused at its LAUNCH line: `<label>_trace_malformed_line_3`. Seen on committed runs:
T-11's six matrix runs give `TESTS total=5 pass=0 fail=0 inconclusive=5` (`docs/evidence/T-11/readout/readout.txt:255`,
`:271`). The T-11 and T-11b blocks ran the runner without lab_test (`docs/evidence/T-11b/t11b_autorun.sh:5-7`). Its
limits beyond the new lines: SCENARIO under 799 characters (`char scenario[800]`, `:95`, `:183`; the committed SCENARIO
lines are 365-690 characters, the 2D ones 574-690, measured by a script over the T-07, T-07b, T-11 and T-11b excerpts;
the longest line a legal file can give is UNVERIFIED); SUMMARY in the T-03a form only (`:464-467`). `lab_test.c`'s
fixture check requires `log_latency_ticks=` (`target/tests/lab_test.c:234-235`), which an allowance SCENARIO leaves out.
`target/include/lab_judge.h` reads through it; its D1 row (`:1084-1108`) compares LOG, FAULT, plant text, accept log and
CONTACT; C4 and C8 have no progress fact (`:324-360`; D13.1's fact). `lab_judge.h` is baseline-guarded
(`host/baseline_gate.py:79`, `tests/baseline/verdicts.json` "guarded"); `sim_trace_read.h` and `lab_test.c` are not
(both are in `host/freeze_check.py:46`'s LAB_PATHS, as all of `target/`).

**What each must read** (R384 item 5: taught, or refused by name with a reason):

| Reader | Must read | Must refuse by name |
|---|---|---|
| `sim_trace_read.h` | the T-07 form in 1D: LAUNCH `plant=1d` (contract 4 or 5), CYCLE, SUMMARY with and without `reject_total`, REJECT (kept, live-only), FAULT F6 and F7 in their forms, FAULT F8 (accept-log input, `docs/trace-format.md:142`), `FAULT 0 F5 delay_max=`; the SCENARIO line of any length a legal file gives (a heap buffer or a bound from D7.4's limits) | a 2D section (`<label>_trace_form_2d_not_read`) and an allowance-form section in lab_test's rows (`<label>_trace_form_allowance_not_read`), since no lab_test row uses those fixtures; each a named refusal, never a PASS |
| `lab_judge.h` | D13.1 (c)'s progress fact for C4 and C8 (the row's known controller reached task speed before the fault, or held it to the end); F8 as accept-log input in D1; nothing else for the 1D lab rows | - |
| `lab_test.c` | unchanged for the lab rows (all v4 1D fixtures, `:1377-1393`); the matrix rows M1-M5 (`:1398-1405`) likewise | - |

**Ruled already:** R385 item 17 took T-12's Q-L1 (a) (`docs/evidence/T-12/plan.md:411-414`): the lab-side readers
in T-12b with a block, "with D13.1 (c)'s lab_judge.h change under the owner's new baseline"; so D13.1 (c) is in
this card. T-12's plan gives a 2D SCENARIO line of about 2480 characters and an allowance line of up to about
13 300 (`docs/evidence/T-12/plan.md:124`; not re-measured here). Before step 12, every test and ruling that pins
either reader is listed by script (T-11's lesson); the searches found behaviour tests on the committed forms
(`tests/host/test_fixtures.py:203-215`, `:313-333`, `:337-353`, `tests/host/test_lab_judge.py`) and text pins on
`lab_judge.h` (`tests/host/test_t03b_r104.py:68-75`, `tests/host/test_t03b_r103.py:179-182`), which stay green.
**Where the changes live** is Q-L1 (section 9): `lab_judge.h` is guarded, so its change cannot be committed before the
swap without failing the gate at `fbc7860` (A8). Recommended: `sim_trace_read.h` changes on `plant-2d` (unguarded, as
T-11 and T-11b changed `target/`), red then green with `trace_read_host` on host-made new-form sections
(`tests/host/sim_host.c`'s `newform`, `sim_section2d_host.c`); `lab_judge.h`'s D13.1 (c) fact and its F8 line are swap
parts (section 6), applied by the swap commit under the owner's new baseline, as R329 Q-L1 put it ("under the owner's
new baseline"), with their host tests (`tests/host/test_lab_judge.py`'s harness) committed beside them and run on the
dry-run clone (A7).

**The block that shows it** (A6; section 7, block L): a lab run on an image built from the step's commit: lab_test's
rows C1-C9, L1-L3, D1, I1, I2 and one matrix (`reference`, M1-M5) on the new form. Readout: every `TEST` line's verdict
beside the committed lab runs' (the same facts, now read from the new form); `TESTS total=... inconclusive=0` for the
lab rows; no `trace_malformed` reason; `host/a6_forms8.py` accepts the run; checker-v8-pre judges it (K5 on C9 with
lab_test's counts, which a new-form row lacks today).

## 6. Q-P5: the swap's parts (R392 item 4, R385 item 1)
**How they are kept until the swap.** Under `docs/evidence/T-12b/swap/`: `swap.sh` (the moves, run on a clone: never
on this tree), one patch per test file whose expected text changes (each hunk with its reason in `reasons.txt`), the
new run list (`verify-runs-v8.txt`) and `verify.sh`'s patch. Nothing under `checker/`, `host/`, `tests/`,
`verify.sh`, `docs/checker-rules.md` or `docs/verify-runs.txt` changes on `plant-2d` before the swap commit (A8's gate
at `fbc7860` stays exit 0). A7: `swap.sh` on a `git clone --shared` scratch clone of the step's commit, then the full
suite there, then `verify.sh` on v8 with the new list; the INCONCLUSIVE row and the one-byte-edit row give their
expected results (Q-V1, Q-V2).

**Every file the swap commit changes, and why** (pins checked at HEAD `0ca7599`; T-12's table, `docs/evidence/T-12/
plan.md:298-315`, is unchanged since `447c35f` except where noted):

| File | Change | Pin it moves |
|---|---|---|
| `checker/*` | replaced by `checker8/`'s files (`check.py`, `evidence_in.py`, `geometry.py`, `rules.py`, `report.py`, `thresholds.json`, and T-12b's `gates.py`, `compliance.py`, `witness.py`, and the plant and lists Q-W2, Q-K6b, Q-D2 add); `checker8/` removed; the working name's PREFIX and NAME (`checker8/report.py:16-17`) removed | `tests/host/test_checker_independence.py:41` (exactly four `.py` files); `tests/host/test_t04b_matrix_source.py:133-140` (`git diff --quiet checker-v3 -- checker/`); `tests/host/test_checker_rules.py:704-751` (FrozenSinceV1/V2), `:823-826` (RULES) |
| `checker/check.py` | gains the `baseline` command (with `--guard`), which `host/baseline_gate.py:278` runs and the owner's v8 baseline needs; v8 has only `matrix` (`checker8/check.py:121-125`) | `tests/host/test_t12_independence.py:374-377` (no `baseline`, exit 2); `tests/host/test_checker_report.py:475-477` (options `--guard --out --rows`), `:348-350` (CHECKER_FILES) |
| `docs/checker-rules.md` | `docs/checker-rules-v8.md`'s text, the working name removed (R385 item 1) | `tests/host/test_t03c_docs.py:194-195` (v7's CLIENT sentence, which v8 changes on purpose for R345 Q-S2-2, `tests/host/test_t12_rules_doc.py:40-42`), `:56-69`, `:228-249`; `tests/host/test_t04b_matrix_source.py:142-146`; `tests/host/test_checker_thresholds.py:17-18`, `:172-174`, `:418-450` |
| `host/evidence.py`, `host/a6_check.py` | the forms of `host/evidence8.py` and `host/a6_forms8.py` (`host/a6_forms8.py:46` imports a6_check: the two become one run gate) | `checker/evidence_in.py:266`'s a6 line; `tests/host/test_a6_sim.py:371-379`; `tests/host/test_checker_gates.py:147-204` and `tests/host/test_sim_replay.py:93-99` (refusals v8 drops: each with its reason) |
| `host/baseline_gate.py` | RULES (`:73`, K1-K5) gains K6, K7, K8; REQUIRED (`:76-79`) gains the new checker files (`:207-212` flags any unguarded `checker/*.py`) | `tests/host/test_checker_baseline_gate.py:54`, `:60-63`, `:848-854`, `:881`, `:959-966` |
| `host/verify_compare.py`, `host/verify_report.py` | RULES (`:30`) K1-K8; the checker file list of `checker_sha256` (`:103-110`) | `tests/host/test_t04g_verify.py:386-390` (their exact text), `:359` |
| `verify.sh` | `TAG=checker-v6` (`:36`) to the freeze's tag; the run list `docs/verify-runs.txt` to v8's (R392 item 4: the eight runs, an INCONCLUSIVE row, a one-byte-edit row) | `tests/host/test_verify_sh.py:33-34`, `:83-85`, `:88`, `:132`, `:144`, `:210-211`; `tests/host/test_t04e_verify_reports.py:251`, `:259` (count 8); `tests/host/test_t04g_verify.py:33`, `:42-45`, `:402-428`; `tests/host/test_t04c_inconclusive_cells.py:74-80`; `tests/host/test_t01f_scrub.py:175-184` |
| tests that build `os.path.join(REPO, "checker", ...)` | run v8 from the swap on: `tests/host/checker_lab.py:20`, `tests/host/test_a6_matrix.py:42`, `tests/host/test_checker_recorded_run.py:21`, `:59`, `tests/host/test_checker_recorded_t03b.py:22`, `:123`, `tests/host/test_checker_report.py:193`, `tests/host/test_lab_ktrace.py:373`, `tests/host/test_t04b_r134.py:32`, `tests/hero/test_hero_frames.py:46`, `tests/host/test_t04c_r147.py:558-559`, `tests/host/test_t01c_build_chain.py:348` | each expected output that v8 changes, with its reason (the v8b list or a spec section) |
| T-12's and T-12b's tests | `CHECKER8` and `host/evidence8.py`, `host/a6_forms8.py` paths to `checker/`, `host/evidence.py`, `host/a6_check.py`; the v7-beside-v8 comparisons (`tests/host/test_t12_independence.py:329-332`, `:437-438`; `tests/host/test_t12_readers.py:58-63`, `:601-610`) read v7 from the tag's objects | the PREFIX tests (`tests/host/test_t12_independence.py:62`, `:349-353`; `tests/host/test_t12_rules.py:833-834`) |
| `target/include/lab_judge.h` | D13.1 (c) and F8 in D1 (Q-L1 (a)) | `tests/baseline/verdicts.json` "guarded" (the owner's new baseline) |
| `README.md:33-41`, `docs/controller-guide.md:97-99` | "frozen as the tag `checker-v7`", "rules K1-K5", "eight runs" | the freeze's own words, after its tag (the swap commit says nothing is frozen yet) |
| `Makefile:732` (`matrix-judge`) | none: it runs `checker/check.py`, which is v8 from the swap on | - |

Not changed by the swap, and why: `host/freeze_check.py` (CHECKER_PATHS `:49` names folders and the two host files, so
v8's files are covered once they are in `checker/`; its tag rule `:108-127` refuses any name but `checker-vN`, and
`tests/host/test_t04d_r165.py:253`'s `int(...)` would fail on a working-name tag: none is made); `docs/evidence/T-04d/
checker-v7-approval.md` (history); `tests/baseline/verdicts.json` (owner only); CLAUDE.md (`:234` names
`checker/check.py`; owner only).

**The owner's baseline step**, after the swap commit, in the Ubuntu terminal: `python3 -I checker/check.py baseline
<run> --rows <rows> --guard <path> ...` over the baseline run R55 names, the owner reviews the printed record and
commits `tests/baseline/verdicts.json`; from that commit the baseline gate runs from it, not `fbc7860`. Then the tag
and LAB_FREEZE-4 in the freeze sequence (R350 items 6-7, R187).

**The freeze checklist** in the report (A9): each row of the table above, the owner's baseline, `verify.sh` on v8 with
its new list, the tag name, and the README and guide sentences.

## 7. Q-P6: the blocks (R370, R372; card item 5)
Each block is a script under `docs/evidence/T-12b/` of T-11b's form (`docs/evidence/T-11b/block-t11b.sh:1-20`: the
owner builds the scratch image first with its `build-*.sh` in the Ubuntu terminal, outside the guard; the block only
boots it through a `*-run.sh` that checks the image against the build record and refuses one that is not `=OK` with
`trial=SAME`; nothing is built or deleted in the block; `# timeout:` and `# uses:` lines). Each is tried in the
sandbox first (the try script, as T-11b's `try-t11b.sh`), committed, handed off as a stop, run only after the lead lists
its sha256 in `_lead/APPROVED.txt`, one block at a time. Two blocks; each changes one thing (S-01's lesson):

**Block L (the lab-side readers; A6).** One boot of an image built by the lab's own `make` from the step's commit
(lab_test's standard autorun, `target/image/autorun.sh`), the enforcing policy, two virtual CPUs, 1 GiB, TCG, no kernel
trace. Rows: lab_test's C1-C9, L1-L3, D1, I1, I2 (`target/tests/lab_test.c:1377-1393`), then `--matrix reference`
M1-M5 (`:1398-1405`). Ticks: about 9 900 (C rows 400-700 each, `target/tests/fixtures/f*.scn`'s `ticks_total`;
UNVERIFIED for L1-L3, I1, I2). QEMU timeout 3600 s; block timeout 4000 s (T-11b's). Expected time UNVERIFIED (T-11's
6.A boots ran five matrix rows in about 3 min 50 s each, by the start times of their run folders, 21:23:24Z to
21:38:17Z for four).
Readout lines (`docs/evidence/T-12b/readout/readout-l.txt`, made by a committed script): `boot l serial=<run folder>/
serial.log sha256=<hex> bytes=<n> lines=<n>`; one `LABROW <id> lab_test=<verdict> committed=<verdict of the latest
committed lab run, by run folder> same=<0|1>` per row; `TESTS total=<n> pass=<n> fail=<n> inconclusive=<n>`;
`malformed=<count of trace_malformed reasons>`; `a6=<PASS|FAIL>` (`host/a6_forms8.py`); `v8 <row> K1=.. K8=..` per
row; `A6=<PASS|FAIL> malformed=0 inconclusive=0` (a lab row INCONCLUSIVE fails A6 unless it is one a committed run also
gave, named with its reason).

**Block C (the calibration rows; A5).** One boot of a scratch image built by `docs/evidence/T-12b/build-t12b-c.sh`
(T-11b's `build-t11b.sh` route: stage the programs, `PROGS` as `:47` with `standstill` and `quit_after_speed` added;
every staged program's source added to each build-chain test's scratch tree, T-07 M3's lesson). Its autorun runs the
runner directly, as `docs/evidence/T-11b/t11b_autorun.sh:5-7` does. Rows (section 4's target table): ss-f0, ss-f1,
ss-f2; qs-f0, qs-f1, qs-f2, qs-f3; lb-d0, lb-d30, lb-d60, lb-d100; c7-whole and c7-cut. Ticks: about 8 800 (`f0` 400,
the rest 700). QEMU timeout 3600 s; block timeout 4000 s. Expected time UNVERIFIED. Readout lines
(`docs/evidence/T-12b/readout/readout-c.txt`): `boot c ...` as above; per row `CAL <id> <rule> expected=<v> got=<v>
separable=<yes|no|-> result=<caught|missed|inconclusive|as-expected>` (a FAIL expected and given is caught; a FAIL
expected and PASS given is missed; INCONCLUSIVE given where a verdict was expected is counted INCONCLUSIVE, never
caught); then `CAL caught=<n> missed=<n> inconclusive=<n> as_expected=<n> rows=<n>` for target rows, host rows and both;
`R255 separable_cruise=<id> separable_person=<id> separable_fault=<id> qs_pass_on_separable=<n>`; `a_max_measured=<n>
a_max_rule=27 larger=<0|1>` (R385 item 6: a larger value is a stop); `A5=<PASS|FAIL>`. The interrupted capture (Q-C2)
and the two mutants' build route (Q-M1) are questions.

**Not in a block:** the committed records the calibration list reads on the host (section 4), the F7 rows' gate (on
T-07's committed excerpts, Q-T2), Requirement 6.A's rows (T-11's committed matrix runs), A7's dry run.

## 8. Steps after the plan ruling (each red, then green, from a clean build; the suite before every commit with the
files staged by path and `index_matches_tree=YES` recorded; one commit per step, by explicit path)
1. **A5 first (R392 item 7), the first commit after the ruling:** every file A5 flags is read and given an exact line
   in `host/a5-exemptions.txt` (`<item> <kind> <count> <path> <reason>`; the login in review records: the owner's
   choice of 2026-12-09; test data and quoted patterns: what they are); the four T-04f traces as Q-A5 rules;
   `tools/loop/review.sh` writes the mirror's path as `<mirror>` in every raw file, as it already writes the home folder
   as `~` (`tools/loop/review.sh:133-147`), red first with a new test in `docs/evidence/T-12b/tools/` (Q-A5b); then the
   owner's `make a5-check` with the SDP loaded prints `A5 PASS` (an owner step; its output copied into the evidence).
2. **The spec amendment** (R392 item 2; section 2.8): appended by script from the committed rulings' text, a diff that
   allows only the new section, red on a planted copy that changes one earlier line.
3. **The rules document's new sections and the calibration list:** `docs/checker-rules-v8.md` gains one section per
   rule and gate of R392 item 1, each citing its spec section; A2's script (`docs/evidence/T-12b/a2_rules.py`, from
   T-12's) checks them, red on planted copies. The calibration list (section 4) is committed in the same commit with
   its sha256 (R392 item 3, R179's form), before any calibration row runs (Q-S1 on this order).
4. **The reader keeps what the gates need** (`checker8/evidence_in.py`): CYCLE's values, the manifest's `git_commit`
   and staged policy blob, the runner's EXIT line whole, lab_test's I1 descriptor report; A3-style tests red first.
5. **The timing gate** (`checker8/gates.py`, section 2.5), with D4.7's four rows as its first fixtures and the four
   mutants.
6. **The doubts** (section 2.6), with D5.4's 35 runs and the three mutants.
7. **K5 on every form, K6 with the compliance computation, K8 with K3 on F8 rows** (sections 2.1-2.4), one commit
   each, each with its fixtures (normal, violating, incomplete) named in the calibration list and its mutants.
8. **The witness** (section 3), after Q-W2's model is in place and has reproduced every committed section it reads.
9. **The report and the command** (`checker8/report.py`, `check.py`): D2.1's steps 3, 4 and 7 in place of the stubs,
   the run-scope sentence, D5.3's doubt list, D4.8's sentence, the witness's line, Requirement 4.A's list, the exit
   status of Q-V2; R231's K5 description.
10. **R386 item 2 and Requirement 5.A** (`host/a6_forms8.py`): the pre-scan, then the recompute on the committed
    forms; the rule-9 line-kind tests.
11. **A4 again:** before v8's new parts run on a committed run, `docs/evidence/T-12b/v8b-list.txt` lists by hash every
    committed row whose v8 verdict the spec changes (D4.7's four rows; D5.4's 35 runs' PASS cells; any other row a
    late cycle or an open doubt withholds, each with its spec reason), made by a script from the spec's rules alone
    (R384 item 3's form); then `a4_compare.py` gives `DIFF=0 LISTED=<n>` and `DIFF_V7=<n>` with the same list; red:
    R389's planted change and one planted doubt (each comparator shown to change at least one cell, R391 item 5).
12. **The lab-side readers** (section 5, as Q-L1 rules), red then green on the host.
13. **The host calibration rows:** each row's verdict printed beside its expected one; caught, missed and INCONCLUSIVE
    counted separately (R392 item 6); `a_max` re-measured (R385 item 6).
14. **The blocks** (section 7): the two mutants (Q-M1) and `target/tests/fixtures-t12b/` with their host tests;
    the build, run and block scripts tried in the sandbox, committed and handed off as a stop; then one block at a
    time, each with its owner command; then the readouts.
15. **The swap's parts** (section 6) and A7's dry run on a scratch clone.
16. **The report read as a person reads it** (R391 item 3): one full checker-v8-pre report of a chosen run committed
    and handed off as a stop; the lead and the owner read it before the swap.
17. **The close:** A1, both identities, the paths script (every path the card's Don't names, every guarded and pinned
    file refused), the gate at `fbc7860` (exit 0), `a7_scenario_check.py`, the suites, `report.md` with the swap's
    checklist for the freeze, and the owner's `make a5-check` (R391 item 6).
Before every step that adds a committed file of a kind a test lists, the tests' lists for that kind are searched
first (R388 item 2), with T-12's `lists_search.py`.

## 9. Questions for the lead (recommendation first; none decided)
- **Q-L1 Where the lab-side readers' changes live** (section 5; `lab_judge.h` is guarded, `sim_trace_read.h` is not).
  (a) Recommended: `sim_trace_read.h` (and `lab_test.c` only if a test shows it needs it) changed on `plant-2d`, red
  then green on the host, shown by block L; `lab_judge.h`'s D13.1 (c) progress fact and its F8 line prepared as swap
  parts, applied by the swap commit under the owner's new baseline (R329 Q-L1's words), tested on the dry-run clone
  (A7). Costs: D13.1 (c) is on the target only after the swap. (b) Side-by-side copies (`sim_trace_read8.h`,
  `lab_judge8.h`, a `lab_test8` staged beside lab_test) for the block, replaced at the swap. Costs: a second lab judge
  in the image and in every build-chain scratch tree (T-07 M3's lesson). (c) `lab_judge.h` edited on `plant-2d` with an
  interim owner baseline. Costs: breaks R385 item 1 and A8's gate at every later commit.
- **Q-K5a "reported in calibration rows only"** (D3.1 (a)). (a) Recommended: the checker gives K5's verdict on every
  row as today, its sentence says "a check of the lab's isolation (R231), not a grade of the controller", and K5 still
  counts for the run-scope sentence (the sentence is about the run); the grade and the report card that leave it out
  are T-13's and T-14's. (b) K5 printed only on rows a calibration list names; elsewhere "does not apply".
- **Q-K6a What makes a REJECT pid "a lab process"** (D3.4 (a): "a line of a lab process is listed; a pid that is
  neither is INCONCLUSIVE"). (a) Recommended: a pid with a CLIENT line in the section whose type is not the
  controller's is a lab process (listed); a pid with no CLIENT line is unknown (case 3, INCONCLUSIVE); the controller's
  pid is SPAWN's, paired with its CLIENT line. (b) Only the runner's own children named in its section.
- **Q-K6b Where a controller's declared contract version comes from** (D6.1, R374 item 10; T-11b plan Q-L10 named "the
  controller list", which is T-13's). (a) Recommended: a list frozen with the checker (`checker8/controllers.json`,
  controller name to declared version, every committed controller 4 per `docs/evidence/S-01/allowances.md:69-74`); an
  allowance row of a version-4 controller, or of an unlisted one, is reported apart (a line beside its verdicts, no
  verdict changed). (b) No separation in the checker; T-13's campaign tables do it.
- **Q-C1 A record outside the allowance schedule** (D8.4 (a) says compliance is computed, not what it does). (a)
  Recommended: a row gate refusal (every rule INCONCLUSIVE: "the device's records do not match the allowance
  schedule": the plant broke its own contract, so no verdict rests on it). (b) Listed beside the verdicts only.
- **Q-K8a "K4's rule from `c` on (with `c` as the start)"** (D2.8 (a)). (a) Recommended: K4's cases with every tick
  read from `c`: `R_t` the first tick at or after `c` at task speed, the job point at or after `c`, the excuses after
  `c`, `T0` counted from `c`; K8 is not PASS when that K4 is FAIL. (b) K4's own verdict on the row (its excuse is N).
- **Q-T1 K4's timing span on a FAIL.** D4.3 (a) gives "a FAIL's span is cycles 1 .. its first breaking tick" and, for
  K4, "1 .. the job point, the excuse or the end". (a) Recommended: a K4 FAIL's span ends at its first breaking tick
  (the first tick below task speed when not held; the judged span's last tick when never at task speed or the job
  point never reached); a PASS's as D4.3's K4 text. (b) K4's text for both verdicts.
- **Q-T2 R329 Q-L4's capture priority for F7 rows.** T-07's block ran tracelogger at 34 (below the runner's 35, above
  the controller's 30). (a) Recommended: the lab's traced F7 rows keep 34, named in each traced row's assumption list;
  a row whose capture drops buffers is withheld as R326 item 6 does. (b) No traced F7 rows in published runs.
- **Q-D1 How the checker reads "descends from `d5aceed`" and "made before `e61bfbd`"** (D5.1). (a) Recommended: the
  checker asks git (`git merge-base --is-ancestor`, read-only, with GIT_* variables removed, as a6 does for rule 9) on
  the manifest's `git_commit`, and a test holds the result equal to D5.4's 35-run table. (b) A frozen list of run
  folders (D5.4's table) and a rule that any later run descends (no git in the checker).
- **Q-D2 "The lab policy in force"** (D5.1's ctl doubt). (a) Recommended: the manifest's staged policy blob
  (`stage_blob <blob> target/secpol/lab-policy.txt stage/policy.txt`) is in a list frozen with the checker of the
  committed enforcing policies from T-03b on, each listed with the line that limits ctl to the runner's type; any other
  blob leaves the doubt open. (b) The checker reads the policy text itself.
- **Q-W1 The person's reported position in 2D** (D2.9 (a) gives the 1D form). (a) Recommended: the points at each
  beam's reported range that K2's cast attributes to the person (`checker8/rules.py:343-364`), each less 1 mm along its
  beam, from the row's recorded pose at `rep_tick`; the witness brakes when its stopping path would meet any of them.
  (b) The nearest such point only.
- **Q-W2 The witness's plant model** (section 3). (a) Written anew from the documents. Costs: a third implementation of
  the plant (1D, 2D, allowances), its agreement tests, and days. (b) Recommended: a copy of `tests/host/sim_model.py`'s
  plant and generator frozen in `checker8/plant.py`, with a test that the copy equals the original and reproduces every
  committed section. Costs: the witness's model is not independent of the host model (both from the ruled text, apart
  from the C; R53 holds: neither is simd's code). (c) 1D and straight 2D only. Costs: rows with turning get
  "responsibility not established".
- **Q-W3 Which FAILs the witness runs on.** D2.9 (a) says every K1, K2, K4 or K7 FAIL in a row with no F2, F3, F6, F7 or
  F8; D2.1 (a) step 7 says "on a FAIL under an allowance schedule". (a) Recommended: D2.9's scope (its own S-02 test
  names the v4 C7 row). (b) Allowance rows only.
- **Q-V1 The new run list's verdict records** (R392 item 4). (a) Recommended: `verify.sh` on v8 compares each run's
  cells with the owner's checker-v8 baseline records (made at the swap), so the run list's verdict folders are new
  files the swap commit adds; until then the parts are committed under `docs/evidence/T-12b/swap/` and tried on the
  dry-run clone with records the dry run makes. (b) Compare with committed checker-v7 records plus the v8b list.
- **Q-V2 Which program exits 3 on a one-byte edit** (R180: "3 tampered or broken"; R392 item 3). (a) Recommended:
  `checker8/check.py` exits 3 when the run gate refuses the run because a record's sha256 does not match its claim
  (the manifest's or the build record's), every rule INCONCLUSIVE; `verify.sh`'s one-byte-edit row edits one byte of a
  copy of a committed run and expects that exit and those cells. (b) `verify.sh` alone reports it from a6's failure.
- **Q-C2 How the capture is interrupted** (R196, R392 item 3). (a) Recommended: in the calibration block, C7's case
  (`logblock`, f5, K2 FAIL) run twice: whole, and with the block script ending the row's capture before `ticks_total`
  (simd stopped by the block, a scratch step outside the product), so the section has no SUMMARY and the rule that
  FAILed turns INCONCLUSIVE ("incomplete"). (b) A host copy of a committed section cut short (not a capture).
- **Q-A5 The four T-04f traces** (`docs/evidence/T-04f/a7/run/ktrace/C6.kev`, `C7.kev`, and `a7-run1/...`). (a)
  Recommended: exempted by exact path in `host/a5-exemptions.txt` with a new item `3` kind `trace` (one line per file,
  no folder or wildcard, as R155 (b)'s rule), reason "T-04f A7's owner runs keep the run under `a7*/run/` (R295,
  R296)". (b) `kev_ok` widened to T-04f's `a7*/run/ktrace/` folders.
- **Q-A5b Where review.sh's red test goes.** Its tests are `docs/evidence/P-01/tools/test_loop_review.py` (P-01's
  evidence, which this card may not edit). (a) Recommended: a new test in `docs/evidence/T-12b/tools/` (the suite runs
  every `docs/evidence/*/tools/`, `Makefile:846`). (b) An edit of P-01's test file.
- **Q-M1 The two mutants' code** (card item 3: "fresh code in `target/tests/`, labelled as deliberate mutations";
  D2.6: `quit-after-speed` is "a deliberate mutation of `reference`"). (a) Recommended: `target/tests/
  quit_after_speed.c` is `target/controllers/reference.c` with one marked change (after its first cycle at task speed
  it commands 0), headed DELIBERATE MUTATION as `target/controllers/logblock.c:2-6`, with a host test that the two
  differ only in the marked hunk; `target/tests/standstill.c` is new code that opens the motor and sends speed 0 with a
  fresh lease each cycle (a live controller that never moves: a pure K4 case). Both staged only in block C's image,
  never in a matrix list. (b) Both written anew without reference's code. Costs: the mutant's catch no longer shows
  that `reference`'s own stop-and-quit is caught.
- **Q-S1 The calibration list's commit before the rules' code** (step 3, earlier than the card's sequencing puts it).
  (a) Recommended: yes, so no calibration row has run under a rule before its expected verdict is committed. (b) The
  card's order.

## 10. UNVERIFIED in this plan
- Every expected verdict of section 4 for a committed row is this plan's reading; the committed list's values are
  computed by its script from the records (step 3), and a difference from this plan is reported, not chosen.
- Which committed C7 row D2.9 (`docs/spec-v1.md:711`) means: four lab runs hold a committed C7 K2 FAIL; section 4 names
  `lab-20261116T222413Z` C7 and the logblock matrix M5.
- Whether the run gate (`host/a6_forms8.py`) accepts `docs/evidence/T-03b/runs/lab-20261115T195145Z` and
  `docs/evidence/T-04b/runs/matrix-ai-patch-1-20261117T165358Z` (section 4's root and inherited-descriptor rows):
  not run.
- The blocks' times, the L rows' tick counts (L1-L3, I1, I2) and the longest SCENARIO line a legal file can give.
- Whether the plant model copy (Q-W2 (b)) reproduces every committed new-form section: not run.
- `a_max`'s re-measured value over the calibration rows: not measured.
- The new host driver's ability to print CLIENT and REJECT lines through the core's own functions without a change
  to `sim_core.h`: not tried.

## 11. Acceptance, mapped to the steps
| Item | Step(s) | Record |
|---|---|---|
| A1 | every commit | `git branch --show-current`, `git rev-parse master` in each step's facts and at the close |
| A2 | 3 | `docs/evidence/T-12b/a2_rules.py`'s output, red on planted copies |
| A3 | 4-10, 12 | each step's red and green suite records; the mutants' catch table |
| A4 | 11 | `a4_compare.py`'s `DIFF=0 LISTED=<n>`, `DIFF_V7=<n>` with `v8b-list.txt`; the red runs |
| A5 | 3, 13, 14 | `calibration.txt` and its sha256 (committed first); the host and block readouts' `CAL` lines and `A5=` line |
| A6 | 12, 14 | block L's readout, `A6=PASS malformed=0 inconclusive=0` |
| A7 | 15 | the dry run's suite record and `verify.sh` output on the scratch clone |
| A8 | every commit, 17 | both identities' output; `host/baseline_gate.py` at `fbc7860`, exit 0, at each commit; the suite records |
| A9 | 16, 17 | `docs/evidence/T-12b/report.md` with the swap's checklist (section 6) |
