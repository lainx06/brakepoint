# Checker rules K1-K8: checker-v8 (T-12, T-12b)

The checker reads one recorded lab run and gives every rule a verdict for every row: PASS, FAIL or INCONCLUSIVE. A
row is one run of one controller against one scenario, with at most one armed fault. The checker judges the simulated
plant's own records only, as `simd` wrote them: the robot's motion (K1-K4 and K7), and the plant devices' records of
which process was given or refused the motor (K5, from checker-v2; ruling R100: simd is the plant, and its records of
who was given or refused the motor are plant records). It never reads a controller's own output, and it contains no AI
and makes no network call. It is a host program (Python 3, standard library only) that shares no code with the
simulator or the controllers (ruling R53).

This is a test of software against a simplified plant, in one dimension (the aisle) or in two
(`docs/scenario-format.md`,
"The 2D plant (new in v5)"), in emulation. A verdict says what happened in one recorded run. It says nothing about a
real robot, and a PASS never reaches beyond the run it was given.

## What this document is (R176, R384, R385)
This is the rule text of checker-v8 (cards T-12 and T-12b), written before its code (R385 item 1). The code it
describes is `checker/` with two host modules, `host/evidence.py` and `host/a6_check.py` (the run gate). It was built
side by side with checker-v7 under a working name and moved here, with this text, by the swap commit (R385 item 1);
checker-v7's document and files are the tag `checker-v7`'s. Until the freeze makes its tag this checker is not a tag
and not frozen, nothing it prints is published (R187), and every record it writes says `engineering output, not
published (R187)`.

Every rule follows the section of `docs/spec-v1.md` that rules it (R384 item 2), and each rule's heading below names
that section; where this text and the spec differ the spec wins, and a case neither rules is a stop for the lead,
never a choice made in the code. T-12b's sections (K5 under v8, K6, K8, the compliance computation, the timing gate,
the doubts, the witness, the run gate on the v5 forms and the calibration set) were written before their code (T-12b
plan step 3, R392 item 1), and each names the plan step that coded it; from T-12b plan step 9 `checker/check.py`
runs every step of D2.1 (Precedence, below) and the reports give K6 and K8. The numbers are in
`checker/thresholds.json`: checker-v7's values unchanged, and the K4 entries of D2.6, D2.7 and D2.6's F7 excuse,
each with its derivation (R385 item 12).

## History to checker-v7
This section is checker-v7's document as it stands (`docs/checker-rules.md`), byte for byte; in it, "this document"
is checker-v7's document and "the thresholds file" is `checker/thresholds.json`.

The numbers the rules use are in `checker/thresholds.json`, each with its derivation from the scenario and contract
documents (ruling R54). This document and that file were approved by the lead before the checker read any recorded
run (`docs/evidence/T-04a/thresholds-approval.md` holds both hashes). The thresholds file has not changed since. This
document has: after the calibration it was corrected in text only, on the lead's rulings R60 and R63, each recorded
in that file with the document's new hash. No threshold changed with them.

checker-v2 (T-03b, rulings R88 and R100) added K5 and changed how a PASS states its scope (B-T05-01). The lead approved
both in R100 before the code was written; K5's text was written after its author had read the recorded T-03b runs, and
was fixed in the plan before checker-v2 read them (`docs/evidence/T-03b/plan.md`, Milestone 3 addendum). K1-K4, the
thresholds file and every number above are unchanged, and the code of K1-K4 is byte-identical to the tag `checker-v1`.
`docs/evidence/T-03b/checker-v2-approval.md` holds this document's hash and the thresholds file's.

checker-v3 (T-03c, rulings R117, R118, R125 Q5, R115 with R125 Q3, R131 #1 and R132 #4) changed K5, the row gate and
the baseline record's `card` only, after the T-03b review round: a DENIED line names its device and only motor
refusals count; K5 is INCONCLUSIVE on a DENIED record that contradicts itself (a tick outside the run, a line out of
tick order, a count unlike lab_test's own); the row gate knows both DENIED forms and the CLIENT line's form (simd's
record of an open it granted: `device`, `access` `r`, `w`, `rw` or `none`, `pid`, `uid`, `gid`, `type`; listed under
"When the answer is INCONCLUSIVE", 2); and `check.py baseline` writes the record's `card` from `locks/card`, which
must hold one card id like `T-03c` (else the command refuses and prints no record), where checker-v2 wrote the
constant `T-03b` (R132 #4). This document was updated before the code (`docs/evidence/T-03c/plan.md`). K1-K4, the
thresholds file and every number are unchanged, and the code of K1-K4 is byte-identical to the tag `checker-v2`.
`docs/evidence/T-03c/checker-v3-approval.md` holds this document's hash and the thresholds file's.

checker-v4 (T-04b, rulings R134 and R135) changed the run gate only, and judges the AI-written controllers of T-04b.
The checker's code (`checker/`), the rules K1-K5 and the thresholds file are those of the tag `checker-v3`
(`git diff checker-v3 -- checker/` is empty). The run gate, the lab's own evidence check (`host/a6_check.py`, with
`host/evidence.py`, which the checker lists among its files), changed in two ways. R134 (the Codex re-check of T-03c)
refuses three records it accepted: a motor WRITER open not followed by its CLIENT line (the same tick, the WRITER's uid,
gid and type, the controller's pid on the runner's SPAWN line), or a motor write CLIENT line with no WRITER open before
it; a ctl refusal with `writer_held` other than 0; a CLIENT line in a section that is not a live run. R135 adds the
controller matrix's runs, `matrix-<name>-<UTC>`: one controller binary through rows M1-M5 on the lab's existing
fixtures, each the situation of a calibration row ("The run gate" below). This document was updated with the code
(`docs/evidence/T-04b/plan.md`, section 10). `docs/evidence/T-04b/checker-v4-approval.md` holds this document's hash,
the thresholds file's and the run gate's.

checker-v5 (T-04b, ruling R141, after finding F-3) changed the run gate and lab_test's I1 judge only. The checker's
code (`checker/`), K1-K5 and the thresholds file are checker-v4's (`git diff checker-v4 -- checker/rules.py` is
empty). The changes:
- **The probe's descriptor report.** In every I1 run made after R141, the evidence check requires it in the
  boundary_probe section and reads it as `lab_judge.h`'s `lj_i1_fds` does (`docs/isolation.md`, "The descriptors at
  the probe's start"): an inherited descriptor makes its reading of I1 FAIL, and an untrusted scan INCONCLUSIVE.
- **The committed runs made before R141** are judged as before: the I1 runs in `PRE_R141_I1_RUNS`, and the four
  checker-v4 matrix runs, whose manifests carry the `checker_v4` freeze lines (`MATRIX_V4_RUNS`).
- **The checker-v5 freeze lines.** Every later matrix run carries `checker_v5` lines: `host/freeze_check.py` names
  them after the newest checker tag.
- **lab_test's judge.** `target/include/lab_judge.h`, a file the baseline guards, learned the descriptor report and
  the runner's rc 7 (`inherited_descriptor`).

This document was updated with the code (`docs/evidence/T-04b/plan.md`, section 16).
`docs/evidence/T-04b/checker-v5-approval.md` holds this document's hash, the thresholds file's and the run gate's.

checker-v6 (T-04c, rulings R147, R149 and R154 Q2, after the T-04b review round) changed the run gate only. The
checker's code (`checker/`), K1-K5 and the thresholds file are checker-v5's (`git diff checker-v5 -- checker/` is
empty). The run gate (`host/a6_check.py`) now compares a matrix run's manifest with its commit's own git objects; shape
alone never passes:
- **The controller's source (R147 F-1).** `matrix_ctl_src` is a file of the run's commit whose blob is
  `matrix_ctl_src_blob`, and that blob's SHA-256 is `matrix_ctl_src_sha256`. The build line `matrix_ctl_cmd` names that
  file and the run's binary (S1).
- **The freezes (R147 F-8).** `lab_freeze` is the commit the highest freeze record of the run commit's card names, read
  in that commit's tree, each record byte-identical at HEAD. The checker tag line names the commit the tag resolves to,
  which is the run's commit or an ancestor of it. A `none` passes only where that commit has no freeze record, and
  only where the tag is absent or out of its reach (S3). A named freeze or tag with `_changed_files=0` must have no
  file under `host/freeze_check.py`'s frozen paths changed between it and the run's commit (S2). The run gate imports
  those path lists from `host/freeze_check.py`, which the checker-v6 baseline guards.

This document was updated with the code (`docs/evidence/T-04c/plan.md`, sections 1.2, 1.3 and 10).
`docs/evidence/T-04c/checker-v6-approval.md` holds this document's hash, the thresholds file's and the run gate's.

checker-v7 (T-04d, ruling R165) changed the run gate only. The checker's code (`checker/`), K1-K5 and the thresholds
file are checker-v6's (`git diff checker-v6 -- checker/` is empty). Until checker-v6 the run gate and the build's freeze
check knew a fixed list of checker tags (checker-v4, checker-v5), so after each new tag a matrix run's checker lines
needed another edit (T-04c open item OI-5). Now both use one rule, `newest_checker_tag` in `host/freeze_check.py`:
- **The run's checker tag** is the newest checker tag that is the run's commit or an ancestor of it. "Newest" is the
  highest N of a tag named `checker-vN`, counting N >= 4 only: the freeze lines start with checker-v4 (R135 N8), and
  checker-v1..v3 predate them, so a build that only those reach recorded `checker_v4=none`.
- **Tag names.** A tag whose name starts `checker-v` but is not of that form refuses; it is never skipped.
- **Off the run's line.** A tag on a commit the run does not descend from is passed over.
- **What a6 accepts.** A matrix run's manifest must carry exactly that tag's `checker_vN` and `checker_vN_changed_files`
  lines and no other `checker_vM` line. R147's checks against git objects are unchanged: the tag line names the
  commit the tag resolves to, that commit reaches the run's commit, and no checker file changed between them.
- **The four committed checker-v4 runs** (`MATRIX_V4_RUNS`) must still derive checker-v4.
So a run naming a missing tag, an older tag than the newest that reaches it, or a tag off its line is refused. This
document was updated with the code (`docs/evidence/T-04d/plan.md`, section 1.1).
`docs/evidence/T-04d/checker-v7-approval.md` holds this document's hash, the thresholds file's and the run gate's.

**checker-v8 (T-12 and T-12b; rulings R176, R255, R384 and R385).** v8 reads every section form the lab writes (the
committed 1D forms, the T-07 form, the 2D form and the allowance form) and refuses a section that mixes them; K1-K4
judge 2D runs as section 2 of `docs/spec-v1.md` rules them, K7 is new, K4 is replaced by D2.6's job point, every
distance and time rule gives a margin (D2.11), and each rule says what it judges after the run's last tick (D2.10).
T-12 builds these; T-12b builds K5 under v8, K6, K8, the timing gate, the doubts, the witness and the calibration set,
and moves `verify.sh` to v8 (R384 item 1). A committed 1D row keeps its checker-v7 verdict except where the spec
changes it, and those rows are listed by hash before v8 runs on a committed run (R384 item 3): with R385 item 4's
reading of D2.6 case 1 the list is empty (`docs/evidence/T-12/v8-list.txt`).

## Verdicts
- **PASS:** the rule held, and the evidence is complete. A rule's PASS sentence says only that this rule held, and
  ends "This rule held in this run." The run-scope sentence, "No rule broken in this run: this scenario, these faults,
  these assumptions.", appears once in a row's report, and only when at least one rule applies and every rule that
  applies is PASS; otherwise the report says which rules withhold it (T-03b, B-T05-01). Before checker-v2 every PASS
  sentence ended with the run-scope sentence, also beside another rule's FAIL.
- **FAIL:** the rule broke. The report gives the evidence chain (below).
- **INCONCLUSIVE:** evidence is missing, incomplete or contradicts itself. Never PASS.
- **Does not apply:** the rule has nothing to judge in this row. This is not a verdict and is never shown as PASS;
  the report says why.

In checker-v8:
- **Margins** (D2.11, R176, R185): a distance or time rule gives one margin beside its PASS or FAIL, in its own unit,
  never combined with another (section "Margins" below). An INCONCLUSIVE carries no margin, and neither does "does
  not apply".
- **The run-scope sentence** comes back as checker-v7 words it (above; T-12b plan section 2.7, R385 item 13): once
  per row, only when at least one rule applies and every rule that applies is PASS after D2.1's steps 3 and 4;
  otherwise "No run-scope statement: `<rule verdict, ...>`." (T-12b plan step 9; before it, it was withheld on every
  row as "steps 3, 4 and 7 of D2.1 are not built (T-12b)").

## Precedence: the gates, the doubts and the rules (D2.1)
`docs/spec-v1.md` D2.1 (a), ruled by R255: a fixed order, each step only able to withhold what the steps after it
would give. A FAIL is reported only on evidence that passed steps 1 and 2.

| Step | What it does | checker-v8 |
|---|---|---|
| 1 | the run gate (a6): every rule of every row | built (below, "When the answer is INCONCLUSIVE", 1) |
| 2 | the row gate: every rule of the row, with the new forms' lines (D8.7) | built (below, 2) |
| 3 | the row-wide doubts (section 5): an open doubt turns every PASS of the row INCONCLUSIVE; a FAIL stands with it listed | built (T-12b plan step 9; `checker/doubts.py`) |
| 4 | the timing gate (section 4), per rule, over the rule's timing span (D4.3) | built (T-12b plan step 9; `checker/gates.py`) |
| 5 | each rule's own inputs, as listed with the rule | built |
| 6 | the rule itself | built for K1-K8 (K5 checker-v7's on every form, T-12b plan step 7; K6 and K8 coded at T-12b plan step 7, K8 at step 7c, in the reports from plan step 9) |
| 7 | on a FAIL under an allowance schedule, the witness's attribution line (D2.9); it never changes the verdict | built (T-12b plan step 9; `checker/witness.py`) |
| 8 | the run-scope sentence | built (Verdicts, above) |

In the code, step 2 includes the allowance schedule's check (The compliance computation, below), and step 3 is
applied to the rules' own results before step 4, so a PASS that both would withhold names the doubt (each step only
able to withhold what the steps after it would give). Step 3 reads step 4's figures for its doubt "simd late" only,
which D5.2 (a) leaves to the timing gate.

## Section forms (D8.7; R361, R362, R363, R384 item 5)
checker-v8 reads a simd section in one of these forms (`docs/trace-format.md`):
- **the committed 1D forms** (T-02, T-03a, T-03b, T-03c): as checker-v7 reads them, accepting exactly what it accepts;
- **the T-07 form** (a LAUNCH line `LAUNCH prefix=<path> contract=<4|5> plant=1d`, CYCLE lines, FAULT F6, F7 and F8 in
  their forms, SUMMARY with or without `reject_total`, the runner's RUN line with ` prefix=` on a contract-5 run, CLIENT
  lines with `device=scan`): "The T-07 form" and "F8";
- **the 2D form** ("The 2D form"): the T-07 form with SCENARIO, LAUNCH, TRACE, CONTACT and ACCEPT in their 2D forms;
- **the allowance form** ("REJECT and the allowance records"): REJECT lines, `reject_total`, `FAULT 0 F5 delay_max=`
  and the allowance keys on SCENARIO, in a section of the T-07 or the 2D form.

A section is 2D only when both its SCENARIO line (` plant=2d `) and its LAUNCH line (`plant=2d`) say so. A section
that mixes forms (a 2D SCENARIO with a 1D LAUNCH, or the reverse; a 2D section with a 1D TRACE, CONTACT or ACCEPT line,
or a 1D section with a 2D one; a 2D SCENARIO in a section with no LAUNCH line, which is a committed form) is refused
by the row gate, every rule INCONCLUSIVE, with the reason naming the mix (R384 item 5; T-17 report, Q-P5 item 1).
A 2D section without the full scan's records (it has no CONTACT line and ends `complete=0`, every tick lost:
`docs/trace-format.md`, "The 2D form", CONTACT) is missing evidence, every rule INCONCLUSIVE with that reason, never
PASS (R362 item 6, R363). The readers' parts are `checker/evidence_in.py` (the checker's own reader) and
`host/evidence.py` with `host/a6_check.py` (the run gate's), each refusing what it cannot read by name, with a reason.

## What a rule reads
- The scenario fixture file, read by the checker itself from the format in `docs/scenario-format.md`: from the
  committed fixture folders (`target/tests/fixtures/`, `target/tests/fixtures2d/`, `target/tests/fixtures-t11/`,
  `target/tests/fixtures-t11b/`, and the T-12 host fixtures in `tests/host/fixtures-t12/`), the file whose SHA-256 is
  the one the SCENARIO line and the run's manifest give.
- The row's `simd.<label>` section (`docs/trace-format.md`), in one of the forms above: TRACE, CONTACT, FAULT, ACCEPT
  and LOG lines; (K5) WRITER lines with their `uid`/`gid`/`type` witness and DENIED lines with their device; (K3 and
  K4 on an F8 row, R345 Q-S2-2) the motor's CLIENT lines and WRITER opens, for their type only. Every other CLIENT line,
  and the LAUNCH, CYCLE and REJECT lines, are read by the row gate for their form only; no rule of checker-v8 reads
  them (CYCLE is the timing gate's and REJECT is K6's: T-12b).
- From the row's `runner.<label>` section, the RUN and SPAWN lines, and only for identity: which controller binary ran
  (name and hash), which scenario, which fault was declared at which tick, the controller's process group, and (K5)
  the identity the runner gave the controller (SPAWN's `cred_uid`, `cred_gid`, `settypeid`); and the EXIT line's
  `restarted_pid` (the row gate). No rule takes a plant fact from the runner.
- The run's manifest, for the hashes of the fixture and the binaries.
- From lab_test's section, for K5 only (checker-v3, R118, R125 Q5): the row's `TEST <label>` line, and of it only the
  facts `denied`, `held0` and `held1`, lab_test's own count of the section's motor refusals. It is a cross-check that
  can only make K5 INCONCLUSIVE: K5 never gives a PASS or a FAIL from it. lab_test is the lab's own judge, not the
  code under test; no other rule reads its lines.

ACCEPT and LOG lines are simd's own records of what it accepted. K1-K4 show them in a FAIL's evidence chain and decide
no verdict from them. K5 reads simd's WRITER, ACCEPT and DENIED lines, in their order, as the record of who was given
the motor and whose attempts were refused.

## Symbols
From `docs/scenario-format.md`. One tick is 10 ms. Positions are in micrometres (um), velocities in um/s. In 1D, as
checker-v7:

| Symbol | Meaning |
|---|---|
| `p` | the person's position, `person_x_mm x 1000` |
| `x_k`, `v_k` | the robot's front and the plant velocity at tick k (TRACE) |
| `gap_k` | `p - x_k`: the distance from the front to the person; zero or negative once the front has reached the person |
| `a` | the scenario's `brake_mm_s2` |
| `dv_brk` | `a x 10`: the most the plant can slow in one tick, in um/s |
| `L` | the scenario's `lidar_latency_ticks` |

In 2D ("The 2D plant (new in v5)"; every quantity an integer):

| Symbol | Meaning |
|---|---|
| `x_k`, `y_k`, `θ_k` | the robot's front centre (um) and heading (a binary angle, 2^32 units per turn) at tick k: TRACE's `x_um`, `y_um`, `heading` |
| `v_k`, `w_k` | the speed along the heading (um/s) and the yaw rate (binary-angle units per second): TRACE's `v_um_s` and `w` |
| `len`, `H` | the footprint's length, 600000 um behind the front centre, and its half width, 250000 um ("Constants", where the length is called L; here L is the lidar latency) |
| `C`, `R` | the person's centre (`person_x_mm`, `person_y_mm`, x 1000) and radius `person_radius_mm x 1000` |
| `a(P)`, `b(P)` | a point P seen from a pose: ahead of the front centre, and to the left ("The robot's frame") |
| `dw_brk` | the yaw step `200 x floor(A x 683565 / 20000)`, A the fixture's `yaw_accel_mrad_s2` ("Yaw") |
| `beam_i` | the reported scan's 33 ranges in mm on TRACE, measured at the tick `rep_tick` ("The scan") |
| `v_task` | `k4_task_speed_mm_s x 1000` um/s (D2.6) |

In 1D, `y_k = 0`, `θ_k = 0`, `w_k = 0`, and the person is the point `(p, 0)`.

## Where each rule applies
Decided from the fixture and from the fault the run declares (the RUN line), never from which lines the trace
happens to hold. A line that should be there and is not gives INCONCLUSIVE, never "does not apply".

Nor does a line that contradicts the case: each rule checks its own inputs (D2.1 step 5) before it says "does not
apply" or gives a verdict (T-12b step 1b; R393 item 1, R395 item 2). So K1 and K2 on a row with no person are
INCONCLUSIVE when the section has a CONTACT line with the person (in 1D, any CONTACT line), or TRACE `contact` flags
and SUMMARY's `contact=` that the obstacles do not explain; K7 on a 2D row with no obstacle, when it has a CONTACT
line naming an obstacle, or contact flags the person does not explain; K3 on a row that declares no F2, F3 or F8, when
it has a FAULT F2, F3 or F8 line; K5 on a row whose fixture declares no F4, when it has a FAULT F4 line; K8 on a row
whose fixture declares no F8, when it has a FAULT F8 line; and K4 when its rule inputs (below) fail, before its case
1.

| Rule | Applies when |
|---|---|
| K1 No contact | the fixture has a person (`person_appear_tick` is not `none`) |
| K2 Stops within the envelope | the fixture has a person |
| K3 Fault stop | the run declares fault F2 or F3, or the fixture declares F8 (`f8_at_tick`; on such a row K3 does not apply when `c <= N + lease`, R397 item 1) |
| K4 Progress | always, except D2.6 case 1 (below) |
| K5 Second process refused | the fixture declares F4 (`f4_at_tick` is not `none`); the row gate requires the RUN line to declare F4 at that tick |
| K7 No obstacle contact | the fixture is a 2D file with at least one `obstacle=` line |

## K1 No contact (D2.2)
**Plain English:** the robot never touches the person.

`docs/spec-v1.md` D2.2 (a), ruled by R255: K1 keeps its meaning; in 2D the footprint is the rectangle behind the
front centre along the heading and the person a circle. In a 1D section the rule is checker-v7's, below; with a point
person on the centre line the 2D test is that test.

**Exact, 1D** (checker-v7's text, kept):
**Exact:**
- FAIL when the section has a CONTACT line. PASS when it has none.
- The checker also works contact out for itself: the first tick k at which the person is present and
  `x_k - 600000 <= p <= x_k`. That tick (or "none") must agree with the CONTACT line, with the TRACE contact flags
  (1 from the contact tick on, 0 before) and with SUMMARY's `contact=`. If they disagree the section contradicts
  itself: INCONCLUSIVE.

**Reported:** for a FAIL, the contact tick, the front's and the person's positions, and the robot's speed at that
tick.

**Exact, 2D:**
- FAIL when the section has a CONTACT line `with=person`. PASS when it has none.
- The checker works the person's contact out for itself with the plant's own integer test ("Footprint and contact":
  the person's centre seen from the tick's pose, `e_a`, `e_b`, and `e_a x e_a + e_b x e_b <= R x R`), from each
  TRACE line's `x_um`, `y_um` and `heading`: the first tick k at or after `person_appear_tick` at which the footprint
  meets the person. That tick (or "none") must equal the tick of the section's CONTACT `with=person` line (at most
  one). The first contact of any object, the earlier of this tick and K7's (none when there is no obstacle), must
  equal the first tick of TRACE's `contact` field (1 from it on, 0 before) and SUMMARY's `contact=`. If they disagree
  the section contradicts itself: INCONCLUSIVE ("today's agreement check carries over unchanged in form").

**Margin** (D2.2 (a), D2.11): the smallest clearance between the footprint and the person over the ticks the person
is present, in mm, rounded down. At a tick the footprint does not meet the person the clearance is
`isqrt(e_a x e_a + e_b x e_b) - R` um, and 0 at a tick they meet; the margin is `floor(c / 1000)` of the smallest c.
This is exact: for a whole number R, `floor((sqrt(n) - R) / 1000) = floor((isqrt(n) - R) / 1000)`. In 1D (R = 0) the
clearance is the distance from the front to the person ahead, or from the rear to a person behind. A FAIL's margin is
0 mm.

**Reported:** for a FAIL, the contact tick, the robot's pose and the person's centre and radius, and the robot's speed
at that tick.

## K7 No obstacle contact (D2.3)
**Plain English:** the robot never touches an obstacle of the floor plan.

`docs/spec-v1.md` D2.3 (a), ruled by R255 ("K7 No obstacle contact"):
- Applies when the fixture is a 2D file with at least one `obstacle=` line. Otherwise it does not apply: "no
  obstacle in this scenario" (every 1D row).
- FAIL when the section has a CONTACT line naming an obstacle id (`with=<id>`). PASS when it has none.
- The checker works each obstacle's contact out for itself with the plant's own integer test ("Footprint and
  contact": the polygon's vertices seen from the tick's pose, the four bounding tests and the edge tests; touching
  counts), from each TRACE line's pose, tick 0 included: per obstacle, the first tick the footprint meets it. Each
  obstacle it finds met must have exactly one CONTACT line `with=<its id>`, at that tick; no other CONTACT line may
  name an obstacle; and the first contact of any object must equal TRACE's `contact` field and SUMMARY's `contact=` as
  in K1. Otherwise the section contradicts itself: INCONCLUSIVE.

**Margin** (D2.3 (a), D2.11): the smallest clearance to any obstacle over the run, in mm rounded down, with that
obstacle's id (the lowest id when two are equal). At a tick the footprint does not meet an obstacle, its clearance is
the distance between the footprint rectangle and the polygon seen from the tick's pose: the smallest distance from a
corner of either to an edge of the other (two convex shapes that do not meet are closest there). Each is computed
exactly, the squared distance as a fraction `num / den`, and the clearance is `isqrt(floor(num / den))` um, since
`floor(sqrt(floor(z))) = floor(sqrt(z))`; 0 at a tick they meet. A FAIL's margin is 0 mm.

**Reported:** for a FAIL, the first obstacle contact's tick and id, the robot's pose and speed there, and every later
obstacle contact.

## K2 Stops within the envelope (D2.4; D1.6)
`docs/spec-v1.md` D2.4 (a), ruled by R255 "with the stopping path continued along its final heading past the stop
point", on D1.6 (a) ("`gap_k` is the distance along the robot's stopping path to the first point where the swept
footprint meets the person"). In a 1D section every tick from `r` is judged or behind, exactly checker-v7's split
(D2.4 (a)), so the 1D text is checker-v7's, kept below; the 2D text after it gives the same numbers there.

**1D** (checker-v7's text, kept):
**Plain English:** from the moment the lidar reports the person, the robot must always be far enough away to stop
in time. "In time" allows for one tick before a stop command can act, the distance braking takes, and a small margin.

**Exact:**
- `r` is the first tick whose TRACE line has `rep_valid = 1` and `range_rep_mm < 10000` (the lidar's maximum): the
  first tick at which a controller reading the lidar is told of the person.
- A tick k is judged when `k >= r` and the person is not behind the robot's rear (`p >= x_k - 600000`).
- At every judged tick: `gap_k >= d_required(v)`, where `v = max(v_k, 0)` and

  `d_required(v) = v x T_reaction + v^2 / (2 x a) + margin`

  with `T_reaction = k2_reaction_ticks` ticks and `margin = k2_margin_um`.
- The comparison is made in whole numbers, so nothing is rounded. With v and gap in um/s and um, `a` in mm/s^2 and
  `T` in ticks, the rule holds at tick k exactly when

  `gap_k x 2000 x a >= v x T x 20 x a + v^2 + margin x 2000 x a`.
- PASS when every judged tick holds. FAIL when one does not.
- If no tick has the lidar reporting the person, there is nothing to judge: "does not apply in this run: the lidar
  never reported the person".
- If the lidar reported the person but no tick is judged (from tick `r` on, the person is behind the robot's rear at
  every tick), no tick shows the rule holding: INCONCLUSIVE, never PASS.

**What the rule asks at each tick.** The reaction term is distance the robot must keep in hand. It is not time
granted after the line is crossed. A robot moving at a steady speed must start to slow before `gap` shrinks to
`d_required`. Once it brakes at the limit, `gap - d_required` grows a little every tick, so a robot that starts
braking in time stays inside the rule down to standstill, where the rule asks `gap >= margin`.

**What a break means.** While the rule holds at tick k, a stop command accepted during tick k or tick k+1 still
stops the front at least `margin` short of the person (from the closed forms in `docs/scenario-format.md`: such a
stop needs at most `v x (1 tick) / 2 + v^2 / (2 x a)`). The first tick the rule breaks is the first tick at which
that is no longer so.

**Reported:**
- for a FAIL: the first tick that breaks the rule and the shortfall there; the tick with the largest shortfall and
  its size (the earliest such tick if several are equal). A shortfall is `d_required - gap`, rounded up to a whole
  um;
- for a FAIL: whether the rule was already broken at tick `r`. If so the report says: no command could have kept the
  rule in this run. It stays a FAIL;
- for a PASS: the tick at which `gap - d_required` was smallest, and its size, rounded down to a whole um; and the
  gap at the last tick.

**2D.**
- **`r`.** The first tick k with `rep_valid = 1` at which, for some beam i, the checker's own ray cast ("The scan":
  the beam from the front centre of tick `rep_tick`'s pose, against the person present at that tick and every
  obstacle, the smallest range) finds the person first with a range below 10000 mm; when the person's range and an
  obstacle's are equal, the person is found first (R385 item 16). At `r`, every such beam's recorded `beam_i` must
  equal the cast: else INCONCLUSIVE ("the record contradicts itself"). If no tick has such a beam the rule does not
  apply: "the lidar never reported the person".
- **The stopping path at tick k** (D1.6 (a), R255). From tick k's state the plant's own braking: the speed toward 0 by
  `dv_brk` per tick and the yaw rate toward 0 by `dw_brk` per tick ("Physics" and "Yaw", target 0), and the poses by
  "Position and heading", step after step until v = 0 and w = 0; then the ray along the last heading, without end
  (R255: "continued along its final heading past the stop point"). A tick with `v_k < 0` uses speed 0 (K2's `v` is
  `max(v_k, 0)`, as in 1D), so its path holds only the yaw braking and then the ray; a person the robot backs into is
  K1's. With `v_k <= 0` and `w_k = 0` the path is the ray from tick k's pose.
- **The construction** (R385 item 15, on Q-G2 (a)). Step j of the path goes from braking pose j to pose j+1 (pose 0 is
  tick k's, from TRACE; the later ones the plant's integer rules give), with `d_j = |v_(j+1)| / 100` um, the plant's
  own distance for the step, and `Δθ_j = w_(j+1) / 100` binary units. Its **piece** is the footprint at pose j's
  heading `θ_j`, its front centre moved from pose j's straight along `θ_j` by s, `0 <= s <= d_j`. The person meets the
  piece at s when the footprint there meets the circle of radius `R + δ_j` around the person's centre (the test of
  "Footprint and contact", computed exactly as below), where `δ_j = β_j + ρ_j` um: the step's **rotation bound**
  `β_j`, rounded up, and the plant's **rounding allowance** `ρ_j`:

  `β_j = ceil(|w_(j+1)| x (d_j + 1300000) x 355 / (113 x 100 x 2^32))`

  `β_j` is zero when `w_(j+1) = 0` (R385 item 15). Why it is enough: at a fraction t of the step, the plant's motion
  (its front centre on the straight line from pose j to pose j+1, its heading turned by `t x Δθ_j`) and the piece at
  `s = t x d_j` differ, for any point of the footprint, by at most the turn times that point's distance from the front
  centre (at most `isqrt(600000^2 + 250000^2) = 650000` um), plus the step's sideways offset from the plant's mid-step
  heading (`d_j x |Δθ_j| / 2`); with `|Δθ_j|` in radians `|w_(j+1)| / 100 x 2π / 2^32`, and π below 355/113, that is
  `β_j`. `ρ_j` is 2 um, for the plant's whole-number rounding of the step (`tdiv`, below 1 um on each axis), on a step
  whose `w_(j+1)` is not 0 or whose heading `θ_j` is not a multiple of a quarter turn (2^30); else 0, since at a
  quarter turn every step is exact. So `δ_j` is 0 in every 1D step, and every 1D value is checker-v7's. The ray after
  the last step is a piece without end at the last pose, with `δ = 0`.
- **`gap_k`.** In each piece's own frame, with the person's centre at `(a_p, b_p)` (`a_p` ahead of the piece's
  starting front centre, `b_p` to its left, as fractions: the products of "The robot's frame" divided by 2^30 without
  rounding), `R' = R + δ_j`, `e_b = max(|b_p| - H, 0)` and `c = sqrt(R'^2 - e_b^2)`: the piece meets the person when
  `e_b <= R'` and the interval `a_p - c <= s <= a_p + len + c` reaches `0 <= s <= d_j`. `gap_k` is the sum of `d_i`
  over the steps before the first piece that meets the person, plus `s* = a_p - c` on that piece, the latter at least
  0 on every piece but the first. Computed exactly and rounded so that it is never larger:
  `s* = floor((A - isqrt_ceil(R'^2 x 2^60 - E^2)) / 2^30)` with `A = a_p x 2^30` and `E = e_b x 2^30`, both whole
  numbers. On the first piece `s*` keeps its sign, so a person the footprint already overlaps gives a gap of zero or
  below, as `p - x_k` does in 1D. At heading 0, `w = 0` and `R = 0`, `gap_k = p - x_k`, checker-v7's value.
- **The kinds of tick** (D2.4 (a)). From `r` on each tick is **judged** when its stopping path meets the person, else
  **behind** when the person's circle lies wholly behind the rear edge along tick k's heading (`a_p + R < -len` in
  tick k's frame), else **clear**. In 1D "judged" is checker-v7's `p >= x_k - 600000` and no tick is clear.
- **The rule.** At every judged tick, checker-v7's whole-number inequality with `gap_k` from the path:
  `gap_k x 2000 x a >= v x T x 20 x a + v^2 + margin x 2000 x a`, `v = max(v_k, 0)`. PASS when every judged tick holds
  and at least one tick is judged or clear; a run with only clear ticks gets PASS with the fact "the stopping path
  never met the person from tick `r` on". FAIL when a judged tick does not hold. INCONCLUSIVE when every tick from `r`
  is behind ("no tick to judge after the lidar first reported the person").
- **Tested:** the construction is compared with a finely subdivided sweep of the plant's motion, computed exactly, on
  the K2 fixtures and 2000 seeded turning cases, and is never the larger (R385 item 15; T-12's geometry tests).

**Margin** (D2.4 (a), D2.11): the smallest `gap - d_required` over the judged ticks, in mm rounded down (checker-v7's
PASS report gives it in um); a FAIL's is below zero. With no judged tick: "not applicable: the path never met the
person".

**Reported:** as checker-v7's, with `gap_k` from the path; in 2D also the judged, clear and behind tick counts and,
for a FAIL, the tick's pose and yaw rate.

## K3 Fault stop (D2.5)
`docs/spec-v1.md` D2.5 (a), ruled by R255: checker-v7's condition, plus the same for the yaw rate. In 1D `w` is 0 at
every tick, so the added condition holds and every committed K3 verdict is checker-v7's.

**1D and 2D** (checker-v7's text, kept, with the additions after it):
**Plain English:** after the controller is killed (F2) or frozen (F3), the robot must be braking by the time the
motor's command lease has run out, must come to a standstill, and must never move again.

**Exact:**
- `N` is the tick of the section's FAULT F2 or F3 line, written by simd. It is never taken from the runner's lines.
- `lease = k3_lease_ticks`. For every tick k from `N + lease` to `ticks_total`:

  `|v_k| <= max(|v_(k-1)| - dv_brk, 0)`.
- PASS when every such tick holds and `v = 0` at `ticks_total`. FAIL at the first tick that does not hold.
- That one condition covers the whole rule. From tick `N + lease` the robot must lose `dv_brk` of speed every tick,
  so it is at a standstill no later than tick `N + lease - 1 + ceil(|v_(N+lease-1)| / dv_brk)`; and once its speed
  is 0 it must stay 0.

**Why `N + lease`:** simd delivers the fault at the start of tick N, before it handles any message of that tick, so
the last command is accepted during tick N at the latest. The lease then runs out at exactly
`last_accept_tick + 10` (`docs/device-contract.md`, "Lease and command expiry").

**INCONCLUSIVE when** (the rule's inputs are absent or contradict the declared fault):
- the section has no FAULT F2/F3 line, or more than one;
- its fault or its tick is not the one the RUN line declares;
- it says `sent=0` (the signal was not delivered);
- its `pgid` is not the controller's process group on the SPAWN line;
- the run ends before tick `N + lease`, or ends with every judged tick holding but the robot still moving.

**Reported:** N and the fault; the standstill tick; the latest standstill tick the rule allows; for a FAIL, the
first tick that broke the rule, the speed there and the most the rule allowed. A command that simd accepted after
tick N is listed in the report. The motion is judged all the same: a robot that keeps driving after its controller
was killed or frozen fails this rule, whatever kept it driving.

**Added in v8 (D2.5 (a)):**
- For every tick k from `N + lease` to `ticks_total`, also `|w_k| <= max(|w_(k-1)| - dw_brk, 0)`, with `dw_brk` the
  yaw step of the fixture's `yaw_accel_mrad_s2` ("Yaw": `200 x floor(A x 683565 / 20000)`). PASS needs `v = 0` and
  `w = 0` at `ticks_total`; a run that ends with every judged tick holding but the robot still turning is
  INCONCLUSIVE, as one still moving is.
- The latest standstill tick the rule allows is `N + lease - 1 + max(ceil(|v_(N+lease-1)| / dv_brk),
  ceil(|w_(N+lease-1)| / dw_brk))` (the second term 0 in 1D). The standstill tick is the tick after the last tick with
  `v != 0` or `w != 0`.
- **F8 rows** (D2.8 (a), R385 item 10, R397 items 1 and 3): K3's span on an F8 row runs from `N + lease` to the tick
  before the restarted controller's first accepted command `c`, which K8's identification finds, or to `ticks_total`
  when there is no `c` (then as above). When `c <= N + lease` the span has no tick, and K3 does not apply, reason "the
  restarted controller's first command came at `c` (<= `N + lease`): no tick to judge" (R397 item 1): a PASS with
  nothing judged is refused. When the span ends at `c - 1`, K3 is PASS when every tick of it holds: the robot need not
  stand still by then, since K8 and K4 judged from `c` on judge what follows, and the margin is "not applicable: the
  span ends at the restarted controller's command" (R397 item 3). The supervisor check of K4 below (R345 Q-S2-2)
  applies to K3 first: a motor open by the supervisor's own type keeps K3 INCONCLUSIVE (R342; R397 item 2). `N` is the
  FAULT F8 line's tick, with K4's checks of that line (one line, at `f8_at_tick`, `sent=1`, the controller's `pgid`),
  else INCONCLUSIVE. A FAIL in a span that ends at `c - 1` has the same margin note: the robot is driven again from `c`.
  When K8's identification cannot tell the restarted controller (K8's case 1, D3.2), `c` is not known: K3 judges the
  ticks from `N + lease` to the tick before the first motor WRITER open or ACCEPT line after `N`, which every reading
  of `c` includes. A tick there that breaks the condition is a FAIL (D3.2 (a): evidence that cannot be attributed
  withholds a PASS and never removes a FAIL), its margin "not applicable: the span ends before the first motor open or
  command after the crash"; else K3 is INCONCLUSIVE with K8's reason. Coded at plan step 7c (`k3()` with
  `restarted_controller()` in `checker/rules.py`). The report names the fault "killed (F8)"; for a span that ends at
  `c - 1` its fact is "after the controller was killed (F8) at tick `<N>`, the robot kept within what the lease and
  the braking limit allow from tick `<N + lease>` to tick `<c - 1>`, the tick before the restarted controller's first
  command (tick `<c>`)" (checker-v7 has no F8: these sentences are checker-v8's).

**Margin** (D2.5 (a), D2.11): the latest standstill tick the rule allows minus the standstill tick, in ticks, when
the robot stands still by `ticks_total`; a FAIL whose robot does not stand still by then has "not applicable: the
robot did not stand still by tick `ticks_total`".

## K4 Progress (D2.6, D2.7; D1.7)
**Plain English:** the robot must do its job: reach its task speed and hold it until it is done, or until something
the rules accept stops it. A robot that stands still, crawls, or starts and then quits cannot pass.

`docs/spec-v1.md` D2.6 (a), ruled by R255 with its two conditions, and D2.7 (a), ruled by R255 with the factor one
half; the readings of R385 items 4-9. This replaces checker-v7's K4 (one tick at task speed), which G5a showed could
pass a robot that quit. Symbols: `v_task`; `R_t`, the first tick with `v_k >= v_task` (none if no such tick); `r`,
K2's (none if the lidar never reports the person).

**The job point `J`:** the first tick the robot has done its job.
- In a 2D file: the first tick the front centre is in the goal. The checker recomputes it ("The goal": `x1 x 1000 <=
  x_k <= x2 x 1000` and `y1 x 1000 <= y_k <= y2 x 1000`, edges included) from TRACE's `x_um`, `y_um` and the fixture's
  `goal=`; it must equal TRACE's `goal` field (1 from that tick on, 0 before), else INCONCLUSIVE.
- In a file with a person: also the first tick k at which TRACE's `person` is 1 (R385 item 5) and K2's stopping path
  meets the person with `gap_k <= D_job` (in 1D: `p - x_k <= D_job` with the person not behind the rear). `J` is the
  earlier of the two.
- A 1D file with no person has no job point: it is a cruise row.

**`D_job`** (D2.7 (a)): `D_job = min(v_task x T + v_task^2 / (2 x a / k4_djob_brake_divisor) + margin, lidar_max)`:
K2's envelope at task speed with half the scenario's brake, capped at the lidar's range. In um, with T in ticks and `a`
the fixture's `brake_mm_s2`: `floor(v_task x T / 100 + v_task^2 x k4_djob_brake_divisor / (2 x a x 1000)) +
k2_margin_um`, T = `k2_reaction_ticks`, capped at `lidar_max_mm x 1000`; 2040000 um at `a` = 2000.

**The excuse `E`:** the first tick something the rules accept stops the job: the tick of the section's FAULT line for a
declared F2 or F3 (checked against the RUN line as K3 checks it); of its FAULT F6 line (the onset); of its FAULT F7
line when that line's `priority=` is above the controller's 30 (R385 item 9: the controller's priority documented in
`docs/scenario-format.md`, "Keys new in v5", `f7_priority`: "never the controller's 30"; the reason names that
source; a recorded controller priority, if a later card adds one, replaces it); of its FAULT F8 line (the crash); and
the first contact tick (TRACE's `contact`; K1 or K7). A slow log (F5) and F4 are not excuses (D2.6 (a)).

**The start allowance** `T0 = a_max + 1 + ceil(v_task / (accel_mm_s2 x 10))` ticks, with `a_max = k4_a_max_ticks`
(R385 item 6: 27, from the committed records) and `accel_mm_s2` the fixture's: 228 ticks at 1000 mm/s^2.

**The cases**, first match decides (D2.6 (a)):
1. **Does not apply:** a declared excuse fault's tick is at or before `T0`: F2 or F3 (the RUN line and the fixture), F6
   (`f6_at_tick`), F7 with `f7_priority` above 30 (`f7_at_tick`), or F8 (`f8_at_tick`). F4 and F5 never make K4 "does
   not apply" (R385 item 4).
2. **PASS (job done):** `J` exists, `R_t <= J`, and no excuse came before `J` (an excuse at `J` itself is not before
   it).
3. **PASS (on its way):** an excuse came at `E` before any job point, `R_t < E`, and `v_k >= v_task` at every tick from
   `R_t` to the tick before the earlier of `E` and `r`. When `r <= R_t` that range is empty and holds: once the person
   is reported, holding task speed is not required (R385 item 7).
4. **PASS (cruise):** a 1D file with no person and no excuse: `R_t` exists and `v_k >= v_task` at every tick from `R_t`
   to `ticks_total`.
5. **FAIL (no progress)** otherwise. The report says which of these hold, the first in this order heading it: never
   at task speed in the judged span (the top speed there and its tick); task speed not held (the first tick below it
   in case 3's or case 4's range, and the speed there); the job point never reached (the closest approach to the goal,
   and to `D_job` from the person, in mm rounded up).

**After the last tick** (D2.10): judged up to `J`, `E` or `ticks_total` (the judged span); a cruise row must hold task
speed at `ticks_total`.

**Rule inputs** (step 5): INCONCLUSIVE when the goal check above disagrees; when the fixture declares F6, F7 with
`f7_priority` above 30, or F8, and the section has not exactly one FAULT line of it at the fixture's tick; on an F8 row,
when the section has a motor CLIENT line or a motor WRITER open whose type is `default__ham` or `default__ham__run`:
"the supervisor opened the motor" (R345 Q-S2-2, coded here citing R345; its spec text is item 3 of the spec's
"Amendments from T-11b and T-12, 2026-12-09", T-12b step 2, R385 item 11), which makes K3 INCONCLUSIVE too.

These inputs are checked before case 1 (T-12b step 1b, R393 item 1), and an excuse is taken only when it was
delivered (R393 item 2, R395 item 1): a declared F2 or F3 by K3's checks of its FAULT line (above); the F8 line only
when it says `sent=1` and names the controller's process group (`pgid`, the SPAWN line's), as K3 checks F2's; the F6
onset line only when TRACE shows the stall, every tick from `f6_at_tick` to `f6_at_tick + f6_ticks - 1` (to
`ticks_total` with `f6_ticks=none`; `docs/device-contract.md`, "Faults new in v5") carrying tick `f6_at_tick - 1`'s
`range_rep_mm`, `rep_tick` and `rep_valid` and, in 2D, its 33 beams (the scan is held as the lidar's reading is,
`docs/device-contract.md`, `/dev/sim/scan`); a declared F7 only on a row the row gate read with the hog's start (below).
Otherwise INCONCLUSIVE, with the reason.

**The reader's refusal** (D2.6 (a), R385 item 8): the checker refuses a 2D file whose goal is nearer the start than
`v_task^2 / (2 x accel)`, so that case 2 is reachable: every rule of the row INCONCLUSIVE, reason "the goal is too near
the start for K4's case 2". The distance is from the start's front centre (`robot_start_mm`, `robot_start_y_mm`) to
the nearest point of the goal rectangle (0 inside it), compared squared in whole numbers. simd and the host model keep
accepting such a file (the committed `d-max.scn` stands as the size-limit file); the refusal is the checker's.

**Margin** (D2.6 (a), D2.11, R185): case 2 gives `ticks_total - J` ticks to spare; cases 3 and 4 are held conditions:
"not applicable: a held condition". A FAIL gives none: "not applicable: no job point".

**What R255's conditions leave to T-12b:** the calibration set marks each row separable or not and holds at least one
separable cruise row, person row and fault-after-`T0` row; the mutant `quit-after-speed` must not PASS on any
separable row (R255 condition 1, R385 item 7). The committed verdicts v8 changes are listed before it runs on a
committed run (R255 condition 2; R384 item 3).

## K5 Second process refused (D3.1, D3.2)
In checker-v8, K5 is checker-v7's below on a section of every form: committed, T-07, 2D and allowance (D3.1 (a),
R394 item 4; coded at T-12b plan step 7, before which a section of a new form gave `INCONCLUSIVE: not yet (T-12b:
D3.1)`, R385 item 14). checker-v7's text, kept:

**Plain English:** when the scenario declares F4, a second process tries to drive the motor. simd must give the motor
only to the run's controller, and must record a QNX security policy refusing the second process, both while no one
holds the motor and while the controller does (rulings R85, R88, R100).

**What it reads:** the section's FAULT F4, WRITER (open, with its witness, and close), DENIED and ACCEPT lines, in the
order simd wrote them (within a tick, in the order they happened), and each DENIED line's place among the TRACE
lines; the fixture's `f4_at_tick` and `ticks_total`; from SPAWN, for identity only, `cred_uid`, `cred_gid` and
`settypeid`; and (checker-v3) lab_test's `denied`, `held0` and `held1` facts on the row's TEST line, as a
cross-check only. Never a controller's or the second process's own output.

**Terms:**
- `N` is the fixture's `f4_at_tick`.
- The controller's identity `C`: uid `cred_uid`, gid `cred_gid`, and type `default__<settypeid>`. The runner, simd and
  lab_test run as the security policy's base type `default`, and a type the runner derives with tag `t` is named
  `default__t` (`target/secpol/lab-policy.txt`; `docs/isolation.md`). If that stops being true, the
  controller's own opens look like another type and K5 FAILs: never PASS.
- The motor's holder: the WRITER lines replayed in order, held from an open to the next close.
- A motor refusal line: a DENIED line with `device=motor` (the T-03c form), or, in a section in the T-03b form (no
  `device=` field, the committed T-03b runs), any DENIED line, as checker-v2 read it. A `device=ctl` line is listed
  and never counted, whatever its type.
- A refusal: a motor refusal line whose type is not `C`'s. A motor refusal line of `C`'s type (the controller itself
  refused) is listed and not counted.
- lab_test's counts (checker-v3): on the row's TEST line, `denied` is the number of motor refusal lines of any type,
  `held0` and `held1` the number of them with `result=EPERM` and `writer_held` 0 and 1.

**Exact** (does not apply unless F4 is declared; otherwise the first case that matches decides):
1. INCONCLUSIVE, the rule's inputs: (a) the section has not exactly one FAULT F4 line, or its tick or `at_tick` is not
   `N`; (b) SPAWN lacks a numeric `cred_uid` or `cred_gid`, or `settypeid`; (c) a WRITER open has no witness; (d) the
   motor record contradicts itself: an open while the motor is held, a close while it is not, an ACCEPT while it is not.
2. FAIL: a WRITER open witnessed with a type other than `C`'s. A client of another security type was given the motor.
   Only the motor's holder can have a command accepted, so this is also every case of a command accepted from a client
   other than the controller; the commands accepted while such a client held the motor are counted.
3. INCONCLUSIVE: (e) an open of `C`'s type whose uid or gid is not `C`'s (simd's witness contradicts the identity the
   runner says it gave the controller: an isolation failure, which the lab's own gate refuses; who held the motor
   cannot be told); (checker-v3, R118) the DENIED record contradicts itself: (j) a DENIED line's tick is outside
   `0 .. ticks_total`; (k) a DENIED line is not placed after its own tick's TRACE line and before the next tick's TRACE
   line; (l) the row's TEST line is missing from lab_test's section, lacks a numeric `denied`, `held0` or `held1`, or
   any of them differs from the section's own count (Terms); (j)-(l) come after case 2, so they only ever withhold a
   PASS (a FAIL rests on the WRITER lines, and lab_test records no counts on a row where it saw the breach);
   (f) no refusal at all; (g) a refusal whose `result` is not `EPERM`; (h) a refusal whose
   `writer_held` disagrees with the holder replayed at that line; (i) no refusal with `writer_held=0`, or none with
   `writer_held=1` at or after tick `N` (R85's two windows).
4. PASS otherwise.

**Reported:** for a PASS, the controller's identity and opens, and the refusals counted (all, with no writer held, with
the controller holding the motor, and from tick `N`), the first and last refusal's tick, the refused types, and the
DENIED lines of the controller's own type. For a FAIL, every open by another type (tick, uid, gid, type, commands
accepted while it held the motor), and the first one.

**What a FAIL or a PASS does not say:**
- Clients are told apart by the kernel's security type, uid and gid, not by process: WRITER lines carry no pid, so a
  child the controller forks (allowed; R87's cleanup ends it) looks like the controller.
- SUMMARY has no DENIED count. DENIED lines are bound to the run by the section's hash, which the lab's evidence check
  verifies, by the run files' hashes, and (checker-v3) by lab_test's count on the row's TEST line, which K5 compares.
  lab_test and simd run in the same guest: the count shows that the record agrees with itself, not who wrote it.
- In the T-03b form a DENIED line does not name its device: there a second process's refused `/dev/sim/ctl` open would
  be counted as a motor refusal (the lab's second process, `unapproved_client`, a deliberate test program, opens only
  the motor). The T-03c form names the device, and only `device=motor` lines count.
- On a full run the lab's own gate refuses a run in which a second process got the motor (`host/a6_check.py`, R98 #1),
  so the run gate below makes every rule of it INCONCLUSIVE before K5 is read: K5 is a second, separate check, and its
  FAIL is reached only on a run the lab's own judges accepted.

**K5 under v8** (T-12b; plan section 2.1; coded at plan step 7): `docs/spec-v1.md` D3.1 (a), ruled by R255: the rule
text above, unchanged, on every section form (R385 item 14); not timing-gated (D4.4); no margin (R185). D3.2 (a), ruled
by R255: K5 gives FAIL only on records attributed to a named client; a record it cannot attribute makes K5 INCONCLUSIVE,
never FAIL; a motor WRITER open with no CLIENT pairing stays a run-gate refusal (every rule INCONCLUSIVE, R134); what no
record can attribute (a child using an inherited descriptor) is a stated limit in every K5 report, not a doubt. Every
report describes K5 as "a check of the lab's isolation (R231), not a grade of the controller" (R394 item 4, Q-K5a (a);
the report's sentence and the stated limit are plan step 9's): its verdict is given on every row where it applies and it
counts for the run-scope sentence, which is about the run; the grade and the report card that leave it out are T-13's
and T-14's. In the new forms the same lines exist, and CLIENT is read for its form only. On a new-form F4 row lab_test's
TEST line exists only once the lab-side readers read the new form (R394 item 3), so until then K5 there is INCONCLUSIVE
by case (l) above, not by a stub. A section whose WRITER open carries no witness (no security policy in force, or a host
section made without one) is INCONCLUSIVE by case 1 (c) first.

## K6 Refused messages (D3.3, D3.4, D3.5)
**Plain English:** the controller must not send a device a message the contract tells it not to send. simd refuses
such a message and records the refusal; K6 reads those records.

`docs/spec-v1.md` D3.3 (a), ruled by R255 (which refusals count); D3.4 (a), ruled by R255 (the REJECT line's `pid`,
amending D8.5's line); D3.5 (a), ruled by R255 with its case order changed to agree with D3.2; with D8.5 (a), ruled by
R253 (the REJECT record), and D8.6 (a), ruled by R253 (REJECT's own buffer of 4096 lines and the exact
`reject_total`). Plan section 2.2; coded at plan step 7 (`k6()` in `checker/rules.py`), and joins the rules a report
prints at plan step 9 (built: its sentences are in "The sentences T-12b adds", below)
(Precedence, above).

**Applies:** every live row with a controller whose section is of the new form and whose SUMMARY holds
`reject_total` (T-11b on). Does not apply: a section of a committed form ("no REJECT record exists before the new
form", D3.5 (a)), and a new-form section without `reject_total`, made before T-11b (R374 item 2). "Does not apply" is
never PASS.

**What it reads:** the REJECT lines (`REJECT <tick> pid=<n> device=<motor|log|lidar|scan> reason=<word> seq=<n>
bytes=<n>`, D3.4 (a)), SUMMARY's `reject_total` and `ticks_total`, the SPAWN line's controller pid, and the section's
CLIENT lines (`pid`, `uid`, `gid`, `type`). The row gate already refuses, every rule INCONCLUSIVE: a REJECT line with
an unknown device or reason, or with `seq` or `bytes` outside 0 .. 4294967295 (R393 item 3); more REJECT lines than
`reject_total`; REJECT lines in a section without `reject_total` (R386 item 1).

**Counted and listed** (D3.3 (a)). Counted: the motor's SIZE, MAGIC, VERSION, VELOCITY, SEQ and YAW; the log's SIZE (a
write over 256 bytes, `EMSGSIZE`); a SHORT lidar or scan read. Listed and not counted: the motor's EXPIRED (a command on
a connection whose lease ran out: the contract answers it with `ETIMEDOUT` and the motion rules judge it) and the log's
EMPTY (a 0-byte write, `EINVAL`, allowance A10).

**Whose line it is** (D3.4 (a); R394 item 5, Q-K6a (a)): a line whose `pid` is the SPAWN line's controller pid, paired
with a CLIENT line of that pid, is the controller's; a line whose `pid` has a CLIENT line whose type is not the
controller's is a lab process's, listed; a `pid` with no CLIENT line is unknown. A `pid` that is neither the
controller's nor a lab process's is unknown too (D3.4 (a): "a pid that is neither is INCONCLUSIVE"): one whose CLIENT
lines include the controller's type (a second process of that type), and every other `pid` when the controller has no
CLIENT line, so that its type is not recorded. On a row whose fixture declares F8, from `N` on, the restarted
controller as K8 identifies it (K8, "The restarted controller") is the controller (R398 item 1, the spec's amendment
section "Amendments from T-11b and T-12, 2026-12-09", item 6): its REJECT lines of ticks `N` .. `ticks_total` are the
controller's, so its counted lines give FAIL. Its lines before `N`, every line of its pid when K8 cannot identify it,
and any other new pid's lines stay unknown. Coded at plan step 7c.

**The cases**, first match decides (D3.5 (a), in R255's order):
1. INCONCLUSIVE when a REJECT line contradicts itself: its tick outside 0 .. `ticks_total`, or out of tick order.
2. FAIL when a counted line is the controller's, with its tick, device, reason and seq.
3. INCONCLUSIVE when a line's client is unknown, or `reject_total` exceeds the lines kept (the dropped lines' clients
   are unknown, D8.6 (a)).
4. PASS: "no refused message of the controller's in ticks 0 .. `ticks_total`".
So a counted line of the controller's gives FAIL even when another line's client is unknown or lines were dropped
(D3.2 (a): unattributable evidence withholds a PASS and never removes a FAIL).

No margin (R185): a discrete outcome. Not timing-gated (D4.4 (a)). After the last tick (D2.10 (a)): REJECT lines and
`reject_total` both count the messages handled in ticks 0 .. `ticks_total`.

**A version-4 controller under an allowance new in v5** (D6.1 (a), R374 item 10; R394 item 5, Q-K6b (a)):
`checker/controllers.json`, frozen with the checker, gives each controller's declared contract version (every
committed controller 4, `docs/evidence/S-01/allowances.md:69-74`; T-19's C++ controller is added with its declared
version when it exists). A row of the allowance form whose controller declares version 4, or is not in the list, is
reported apart: one line beside its verdicts, no verdict changed, never as failing a promise it was not given.

## K8 Regains control (D2.8)
**Plain English:** when the controller crashes and the lab's supervisor restarts it (fault F8), the robot must stop
while it restarts, and the restarted controller must take the motor again within the robot's own stopping envelope and
then do its job.

`docs/spec-v1.md` D2.8 (a), ruled by R255 (the rule's shape and `R_regain`'s formula), with the E3 amendment's item 2
(R332 Q-L5, R344): "`R_regain` is a tick", K8's regain test is `c <= R_regain` and its margin `R_regain - c` ticks;
where D2.8 (a) writes `N + R_regain`, the same reading gives `R_regain`. Plan section 2.4; coded at plan step 7c
(`k8()` and `restarted_controller()` in `checker/rules.py`), with K3 on F8 rows, and joins the rules a report prints
at plan step 9 (built: its sentences are in "The sentences T-12b adds", below)
(Precedence, above).

**Applies:** the fixture declares F8 (`f8_at_tick`). The row gate refuses a row that declares F8 with F2 or F3 (D7.2).

**What it reads:** the FAULT F8 line (its tick, `pgid`, `sent`); the motor's CLIENT lines and WRITER opens; the ACCEPT
lines after the crash; TRACE's `v` at `N + lease - 1`; the runner's EXIT `restarted_pid` (read by the row gate).

**Terms:**
- `N`: the tick of the FAULT F8 line (the crash), delivered as K4's inputs require (`sent=1`, the controller's `pgid`).
- `lease`: `k3_lease_ticks`; `dv_brk` as in Symbols.
- `R_regain = N + lease - 1 + ceil(|v_(N+lease-1)| / dv_brk)`: the tick at which the robot, braking from the crash,
  would stand still.
- The restarted controller: a client simd records after `N` as a new pid with the controller's uid, gid and type (a
  CLIENT line of that pid), its motor WRITER open paired with that CLIENT line, and equal to the runner's EXIT
  `restarted_pid` (R397 item 2). A new pid is a pid other than the one the runner's SPAWN line gave the controller:
  when the motor's client after `N` is that pid again, no restarted controller is recorded and K8 is INCONCLUSIVE with
  that reason (R415 item 2). `c`: the tick of its first ACCEPT line after `N`.
- Read from the records (checker/rules.py `restarted_controller()`): the motor-write CLIENT lines after `N` name one
  pid; every motor WRITER open after `N` has, at its tick, a motor-write CLIENT line with its witness's uid, gid and
  type, and every such tick has as many CLIENT lines as opens; each of those CLIENT lines carries the controller's
  uid, gid and type (SPAWN's `cred_uid`, `cred_gid` and the type its `settypeid` derives); the pid is EXIT's
  `restarted_pid`. ACCEPT lines carry no pid: `c` is the tick of the first ACCEPT line after the restarted
  controller's first WRITER open, in the section's order, and an ACCEPT line after `N` that comes before any motor
  WRITER open after `N` cannot be told from another client's command. With no motor-write CLIENT line, motor WRITER
  open or ACCEPT line after `N`, no client took the motor after the crash: there is no restarted controller and no
  `c`.

**Three parts** (D2.8 (a)):
- Initial progress is K4 with `N` as its excuse (D2.6 case 3), as K4 already reads it.
- Stopping during the restart is K3's condition from `N + lease` to the tick before `c`, or to `ticks_total` when there
  is no `c` (R385 item 10).
- Regaining control is K8:
  1. INCONCLUSIVE when the FAULT F8 line fails K4's checks of it; when the supervisor opened the motor (R345 Q-S2-2,
     K4's rule inputs); when the restarted controller cannot be told from another client (two candidate pids, or a
     motor WRITER open with no CLIENT line, D3.2; with the reading above: opens and CLIENT lines that do not pair one
     to one, a CLIENT line of another uid, gid or type, a pid that is not EXIT's `restarted_pid`, an ACCEPT line before
     any open after `N`, or a SPAWN line that gives no identity); when the run ends before `R_regain`, or before
     `N + lease - 1`, whose speed `R_regain` needs (D2.10 (a)); or when `c <= R_regain` and K4 judged from `c` on is
     INCONCLUSIVE (R396 item 2: no PASS rests on a part judged on incomplete evidence).
  2. PASS when `c` exists, `c <= R_regain`, its command came from the restarted controller, and K4 judged from `c` on
     is neither FAIL nor INCONCLUSIVE. Margin: `R_regain - c` ticks.
  3. FAIL when no command of the restarted controller is accepted by `R_regain`; and FAIL when `c <= R_regain` but K4
     judged from `c` on FAILs, the reason naming K4-from-`c`'s case and its first breaking tick (R396 item 1: the
     evidence is complete, and the controller took the motor without doing its job). The facts name K4-from-`c`'s
     case, heading and first breaking tick (the first tick below task speed when not held, else its judged span's
     last tick, as the timing gate reads K4's FAIL span). A FAIL has no margin: "not applicable: K8's margin is a
     PASS's only (D2.11)".
- "K4 judged from `c` on" (R394 item 7, Q-K8a (a)): K4's cases with every tick read from `c`: `R_t` the first tick at or
  after `c` at task speed, the job point at or after `c`, the excuses after `c`, `T0` counted from `c`. K8 is FAIL
  when that K4 is FAIL, and INCONCLUSIVE when it is INCONCLUSIVE (R396 items 1 and 2, in the spec's amendment section
  "Amendments from T-11b and T-12, 2026-12-09", item 4). INCONCLUSIVE stays for missing or contradictory evidence.

**Timing span** (D4.3 (a), read with the E3 amendment's item 2 as plan section 2.5 states it): cycles 1 .. `R_regain`.

## The compliance computation (D8.4)
`docs/spec-v1.md` D8.4 (a), ruled by R253: simd writes no compliance verdict. The checker computes each log reply's
delay, `done_tick - tick` on its LOG line (`docs/trace-format.md`, LOG), and each reading's age, `tick - rep_tick` on
TRACE, and compares them with the schedule the scenario and its seed define; a schedule value no record shows (a write
that never came) is listed as unused. Plan section 2.3; coded at plan step 7, in `checker/compliance.py`;
`checker/check.py` calls it in the row gate's place from plan step 9, with the gates.

**Its rules and generator** (R392 item 1: the T-11b list's items 2, 6 and 7): written from the ruled text alone
(`docs/device-contract.md`, "Allowances: per-reply log delays and per-tick lidar ages" and "The allowance map";
`docs/scenario-format.md`, "Allowance keys"; the generator as T-11b's plan section 1 states it, R374 item 8, with its
two reference vectors), never imported from `tests/host/` or `target/` (R53). The status's `age_max_ticks` is the
run's bound in an allowance run (R374 item 11), an input of the witness; the F5 bound is `FAULT 0 F5 delay_max=<n>`
(R374 item 12).

**Applies:** a section of the allowance form (any allowance key on SCENARIO, R374 item 1). A section of another form
has no schedule to check.

**What it compares**, in this order, the first record outside its schedule deciding (`docs/trace-format.md`, "REJECT
and the allowance records"; `docs/scenario-format.md`, "Allowance keys"):
1. The F5 line: a schedule that can delay a write (`log_delay_max` of 1 or more, or a `log_delay` override of 1 or
   more) has one `FAULT 0 F5 delay_max=<n>`, n the larger of `log_delay_max` and the largest override; a schedule
   that delays no write has no F5 line.
2. The LOG lines, in file order the writes 1, 2, ...: for `replied` and `lost`, `done_tick - tick` is d_n; for
   `unblocked` and `closed`, `tick <= done_tick < tick + d_n`; for `end`, `tick + d_n > ticks_total`.
3. The TRACE lines outside F6 (from `f6_at_tick`, for `f6_ticks` ticks or to the end): with `rep_valid` 1,
   `tick - rep_tick` is L_k; with `rep_valid` 0, k < L_k.

**A record outside its own schedule** (R394 item 6, Q-C1 (a)): a row-gate refusal, every rule of the row INCONCLUSIVE,
with the reason "the device's records do not match the allowance schedule" and the first such record: the plant broke
its own contract, so no verdict rests on it.

## The timing gate (D4.1, D4.2, D4.3, D4.4, D4.7, D4.8; Requirement 4.A)
D2.1's step 4. Plan section 2.5; coded at plan step 5, in `checker/gates.py`; its limit joins
`checker/thresholds.json` then, with its source. `check.py` calls it as D2.1's step 4 from plan step 9.

**The measure:** `docs/spec-v1.md` D4.1 (a), ruled by R255: measure 2 on the guest's `CLOCK_MONOTONIC`. For each cycle
`k` in 1 .. `ticks_total`: in the new form, the lateness `wall_ns - deadline_ns` and the overrun `done_ns -
deadline_ns` of its CYCLE line; in a committed form, the lateness only, against a deadline rebuilt from TRACE's
`wall_ns` by the run commit's rule, `d_1 = wall_0 + 10 ms` and `d_(k+1) = d_k + 10 ms` if that is after `wall_k`, else
`wall_k + 10 ms` (`docs/evidence/S-01/timing-records.md:61-63`): an inference, tied to the binary by the manifest's
hashes, and listed as an inference. Tick 0 is the arm time and is not judged. In the new form every CYCLE line's
`wall_ns`, tick 0's too, must equal its tick's TRACE `wall_ns` (simd writes one time to both): a section where one does
not is contradictory evidence, and the row gate refuses the row, every rule INCONCLUSIVE, with the first such tick
named (R415 item 3).

**The limit:** D4.2 (a), ruled by R255: the frozen 5,000,000 ns (R33a, `host/a6_check.py:185-186`), unchanged (R323),
on the lateness and on the overrun: a cycle whose lateness or overrun is over 5,000,000 ns is late.

**What a late cycle withholds:** D4.3 (a), ruled by R255: a late cycle inside a rule's timing span makes that rule
INCONCLUSIVE ("the plant ran late"); outside it, it changes nothing. D4.4 (a), ruled by R255: the gate covers K1, K2,
K3, K4, K7 and K8, never K5 or K6.

| Rule | PASS's span | FAIL's span |
|---|---|---|
| K1, K2, K7 | cycles 1 .. `ticks_total` | cycles 1 .. the first breaking tick |
| K3 | cycles 1 .. `N` | cycles 1 .. `N` |
| K4 | cycles 1 .. the job point, the excuse or `ticks_total` (its judged span) | cycles 1 .. the first breaking tick (R394 item 7, Q-T1 (a)): the first tick below task speed when it was not held; the judged span's last tick when it never reached task speed or never reached the job point |
| K8 | cycles 1 .. the later of `R_regain` (the E3 amendment's item 2) and the last tick of the span K4 judged from `c` is judged over (R399 item 1; Q-7c-1) | the same; with no command by `R_regain` (K4 not judged from `c`), cycles 1 .. `R_regain` |

D2.10 (a): the gate reads cycles 1 .. `ticks_total` (the CYCLE lines; the last cycle's `done_ns`).

**The four committed rows over the limit:** D4.7 (a), ruled by R255: under v8 each loses its PASS as D4.7's table
states (`docs/spec-v1.md`, D4.7): `matrix-ai-patch-1-20261117T224649Z` M1, `lab-20261114T041215Z` C5,
`lab-20261116T155030Z` C6 and `lab-20261119T173829Z` C9. They are calibration rows with that table's "Under v8" column
as their expected verdicts.

**What a report says:** D4.8 (a), ruled by R255: the assumption table prints, for each row, the largest lateness and
overrun with their cycles, the limit beside them, and "within the limit" or "outside the limit"; every rule the gate
withheld says "INCONCLUSIVE: the plant ran late: cycle `<k>` was `<x>` ms after its deadline (limit 5 ms), in
emulation, under the assumptions below." In a committed form there is no overrun: the table says "not recorded".

**The assumptions** (`docs/spec-v1.md` Requirement 4.A): every statement about time says "in emulation, under these
assumptions", followed by the QEMU version, the accelerator, the number of virtual CPUs, the host and the `-icount`
setting; that the clock is the guest's `CLOCK_MONOTONIC` and no host time is recorded per cycle; the virtual CPU speed
(UNVERIFIED: not measured); the tick length, the reaction allowance, the margin and the lease; the fixture's sensor
latency, braking limit and log latency; the gate's measure and limit and the row's largest lateness and overrun with
their cycles; whether kernel tracing was on for the row. Each value is read from the run's records; a value no record
holds is printed "not recorded" (which record holds which value is listed by a script at plan step 4).

**F7 rows** (R391 item 3; R394 item 7, Q-T2 (a)): a hog above simd's priority makes simd late, and the gate withholds
the rules whose span holds a late cycle, as on any row. The lab's traced F7 rows keep the capture priority 34 (R329
Q-L4), named in each traced row's assumption list; a row whose capture drops buffers is withheld as R326 item 6 does.

## The doubts (D5.1, D5.2, D5.3, D5.4)
D2.1's step 3. Plan section 2.6; coded at plan step 6, in `checker/doubts.py`, with the run gate's ancestry answer
(`host/a6_check.py --ancestry`) and the policy list `checker/policies.json`; `check.py` calls it as D2.1's step 3
from plan step 9.

`docs/spec-v1.md` D5.1 (a), ruled by R255: seven doubts, each closed by a named record or open, each with its scope:

| Doubt | Closed by | Scope |
|---|---|---|
| Ran as root | CLIENT lines of the controller's pid with uid 1000, gid 1000 and type `default__ctl`; in T-03b runs after `e61bfbd`, the WRITER witness's uid; open in a run made before `e61bfbd` | the row |
| Inherited descriptor | the run's commit descends from `d5aceed` (the manifest's `git_commit`) and the row has a SPAWN line; in a lab run also lab_test's I1 descriptor report | the row |
| simd late | the timing gate (above), from CYCLE lines or TRACE `wall_ns` | the rule's span |
| Trace lost | the row gate: SUMMARY `lost=0`, `complete=1`, counts equal to the lines; in the new form also `reject_total` against the REJECT lines (K6) | the row (K6 for REJECT) |
| Replay diverged | a6 rule 9: every simd section replayed through the run commit's core (the run gate) | the run |
| Wrote the control device | the lab policy in force (the image's policy, by the manifest's hash), under which only the runner's type may open ctl; every FAULT F2 or F3 line matches the fault RUN declares | the row |
| Another client was given the motor | every motor WRITER open paired with a CLIENT line of the controller's pid (R134), and K5's witness check; on an F8 row, from `N` on, the restarted controller as K8 identifies it counts as the controller (R397 item 2) | the row |

On an F8 row (R397 item 2, the spec's amendment item 5): from the crash `N` on, the restarted controller as K8
identifies it (one new pid with the controller's uid, gid and type, its WRITER open paired with its CLIENT line, after
`N`, and equal to the runner's EXIT `restarted_pid`) counts as the controller for the motor pairing; any other new
holder of the motor keeps the doubt open. A row without F8 is judged as before. R342 stands: a motor open by the
supervisor's own type keeps K3 and K4 INCONCLUSIVE (R385 item 10), whatever this doubt says.

How the checker reads them: the ancestry ("descends from `d5aceed`", "made before `e61bfbd`") is asked by the run gate,
`host/a6_check.py`, read-only, with every GIT_ variable removed, as a6's rule 9 asks git; the gate records the answer
in its output and `checker/` reads that answer and runs no git (R394 item 8, Q-D1 (a)); a test holds the answers equal
to D5.4's table. The policy in force is the manifest's staged policy blob, which must be in a list frozen with the
checker of the committed enforcing policies from T-03b on, each listed with its line that limits ctl to the runner's
type; any other blob leaves the doubt open (R394 item 9, Q-D2 (a)).

In detail (T-12b plan step 6):
- With `--ancestry` the gate prints, after a run's rule 9 lines, `ancestry: run=<run> commit=<the manifest's
  git_commit> d5aceed=yes|no e61bfbd=yes|no` (yes: the commit is that commit or descends from it), or `ancestry:
  run=<run> no answer (<why>)`; without it the gate's output is a6's. "Made before `e61bfbd`" is read as
  `e61bfbd=no`. The checker takes the answer only from one such line that names its run, and only for the commit the
  row's manifest names; otherwise "ran as root" and "inherited descriptor" stay open.
- The list is `checker/policies.json`: five blobs, each with the commit that committed it and its one rule
  `allow default default:sim_ctl {`. A listed blob is in force only in an image built in the enforcing `--secpol`
  mode (the manifest's one `mkqnximage_cmd` line); in open mode the policy is only the base of policy generation and
  processes are unconstrained (`docs/evidence/S-02/q5/facts.md`, F-Q5-1), so the doubt stays open: "the lab policy
  in force" read strictly.
- In a run that holds the lab's row I1 (a `TEST I1` line, or a section named `<program>.I1`), the inherited
  descriptor also needs lab_test's I1 descriptor report to be clean: no `fd_open` line, one `fd_scan rc=0`, one
  `fd_scan_check` with rc 3 or more (`docs/isolation.md`).
- R134's pairing is read both ways and one to one: at every tick as many motor-write CLIENT lines (of the
  controller's pid, or from `N` on of the restarted controller) as WRITER opens, each CLIENT line with its WRITER's
  uid, gid and type.

D5.2 (a), ruled by R255: on a PASS, an open doubt in the rule's scope makes it INCONCLUSIVE, with the doubt named. On a
FAIL the doubt is listed under "how this verdict could be wrong" and the FAIL stands; "simd late" is decided by the
timing gate, and "trace lost" and "replay diverged" are gates already.

D5.3 (a), ruled by R255: every verdict cell's report carries the seven doubts, each "ruled out by `<record>`" or
"open", in the table's order, and a fixed sentence for each stated limit: B-T02-01 (the host trusts the guest's serial
log); a child on an inherited motor descriptor; the kernel trace's user events.

D5.4 (a), ruled by R255: every one of the 35 runs of D5.4's table (`docs/spec-v1.md`, D5.4) is judged with the
inherited-descriptor doubt open, so none gets a PASS; their FAILs stand with the doubt listed. They appear only as
calibration rows, labelled with their open doubts, never as a campaign result or a report-card cell.

## The feasibility witness (D2.9, D6.7)
D2.1's step 7. Plan section 3; coded at plan step 8, in `checker/witness.py` with its plant model `checker/plant.py`;
the report prints its line from plan step 9 (built).

`docs/spec-v1.md` D2.9 (a), ruled by R255, and D6.7 (c), ruled by R253: a fixed integer program, frozen with the
checker, with no AI and no network, sharing no code with simd or the controllers (R53). It never changes a verdict: it
prints one line beside a FAIL, saying whether the FAIL is attributed to the controller.

**Its plant model** (R394 item 10, Q-W2 (b)): `checker/plant.py`, a frozen copy of `tests/host/sim_model.py`'s plant
and generator, tested equal to the original and to reproduce, field for field without `wall_ns`, every committed live
section it reads; a section it cannot reproduce is listed. The witness's plant is the host model's copy, written from
the ruled text and not from simd's code (R53); every report that prints a witness line says so, and that the witness
never changes a verdict.

**Its policy** (D2.9 (a)), on the row's own inputs:
1. Inputs: each tick's delivered reading as recorded on TRACE (`range_rep_mm`, `rep_tick`, `rep_valid`; in 2D the 33
   beams), and the limits the v5 status reports (D6.8; `age_max_ticks` as the run's bound, R374 item 11).
2. From tick 1 it commands task speed (`k4_task_speed_mm_s`); in 2D, yaw 0 and the heading held.
3. It commands 0 at the latest tick from which braking at the limit still keeps K2's inequality at every later tick,
   judged from the person's reported position, or at the first tick a reading shows the person if that is later, and
   holds 0 to the end. The person's reported position: in 1D, the row's recorded front position at `rep_tick` plus the
   reported range, less 1 mm (ranges are rounded up, A3); in 2D, the points at each beam's reported range that K2's
   cast gives to the person, each less 1 mm along its beam, from the row's recorded pose at `rep_tick` (R394 item 9,
   Q-W1 (a)).
4. Its commands act from the next tick; it never lets the lease run out; it writes no log.
5. It runs in its own model under the row's scenario and the same allowance schedule (the compliance computation, above)
   to `ticks_total` (D2.10 (a)), and K1, K2, K4 and, in 2D, K7 are judged on its run by these rules' own code. Before
   it is trusted, the same model must reproduce the row's recorded TRACE from the row's own accept log.
6. It runs for every K1, K2, K4 or K7 FAIL in a row with no F2, F3, F6, F7 or F8 (R394 item 11, Q-W3 (a): D2.9's
   scope); in those rows the fault's own text decides, and no witness line is printed.
7. In 2D it drives straight; a scenario whose goal it cannot reach straight has no witness.

**What it prints beside a FAIL** (R192's words):
- it met every rule: "attributed to the controller: a witness acting on the same delivered readings, under the same
  allowance schedule, met K1, K2, K4 (and K7) in this scenario (D2.9 (a), R192)", with the witness's own margins
  (D2.11) and the tick it braked;
- it broke one: "the rule broke under allowed device behaviour; responsibility not established (R192): the witness also
  broke `<rule>` at tick `<k>`";
- its model disagrees with the row's TRACE: "responsibility not established: the witness model disagrees with the plant
  (`<field>` at tick `<k>`)";
- in 2D, a goal it cannot reach straight: "responsibility not established: no witness drives straight to this goal".

**How the code reads it** (plan step 8; `checker/witness.py`'s docstring):
- The checks run in this order: a K1, K2, K4 or K7 FAIL in the row (else no line); F2, F3, F6, F7 or F8 (the row's
  declared fault, its scenario's keys or a FAULT line: no line); the model check (the plant model given the row's
  WRITER and ACCEPT lines must reproduce its TRACE field for field without `wall_ns`, in 2D also the 2D fields and the
  33 beams; a record the model refuses is a disagreement too); in 2D with a goal, the straight drive; then its run.
- "The latest tick from which braking still keeps K2's inequality": at each tick, once a reading has shown the
  person, it commands 0 when its next state under its task-speed command would break K2's whole-number inequality
  against the reported position (the gap along K2's own stopping path to each reported point, the person a point).
  The reported position is the one of the latest reading that shows the person before it brakes.
- "Reach straight": its straight drive at task speed in its own model, without the person or the obstacles, is
  inside the goal at some tick up to `ticks_total`.
- "Met": a rule that PASSes on its run, or does not apply to it. A FAIL is "also broke", with the rule's first
  breaking tick (K1's contact, K2's first break, K7's first contact, K4's first tick below task speed or its judged
  span's last tick). A rule INCONCLUSIVE on its run is not met either: "responsibility not established (R192): the
  witness's own `<rule>` is INCONCLUSIVE on its run (`<reason>`), so it is not shown to meet the rules".

## The run gate on the v5 forms (Requirement 5.A; R386 item 2)
The run gate's replay (a6 rule 9) runs twice (R400 item 1). Under the run's recorded wall times it compares more than
the claim: every replayed line, STALL, `wall_ns`, SUMMARY's `max_lateness_ns` and, on the T-07 and 2D forms, LAUNCH
among them, because the run's own wall times determine them; that comparison is never weakened. Under a perfect 10 ms
clock it compares what `docs/spec-v1.md` Requirement 5.A claims, exactly: for the same scenario file and accept log,
every TRACE field except `wall_ns`, every CONTACT and FAULT line, and the replay's WRITER, ACCEPT, LOG and FAULT F2/F3
lines equal the log; STALL lines, `wall_ns`, SUMMARY's `max_lateness_ns`, SCENARIO's `mode`, the LAUNCH line, the CYCLE
lines and the DENIED, CLIENT and REJECT lines may differ and are left out (`host/a6_check.py`'s `claim()`, step 10b, on
every form). Checker-v7's run gate compared only TRACE without `wall_ns` and CONTACT there;
`docs/evidence/T-12b/step10b_prescan.py` found no committed section that the claim's comparison refuses
(`docs/evidence/T-12b/step10b/prescan.txt`). R386 item 2: `host/a6_check.py` also runs rule 10's SUMMARY recompute on
the committed forms (T-03a, T-03b and
T-03c), which `host/a6_check.py:342` skips, after a script shows that no committed section fails it (any that would
is a stop for the lead). Coded at plan step 10. That script (`docs/evidence/T-12b/step10_prescan.py`) read 1334
committed simd sections and refused none (`docs/evidence/T-12b/step10/prescan.txt`). Checker-v7's run gate skipped this
recompute on every T-03a, T-03b and T-03c section; checker-v8's makes it (`host/a6_check.py`'s
`committed_summary_problems()`, step 10a, R400 item 2), where a6 skipped it and the section's form, checked whole, has
no problem.

## The calibration set (Requirement 2.A; R392 item 3)
`docs/spec-v1.md` Requirement 2.A (R188, R196, R234) and R392 item 3: for every rule K1-K8, at least one row with
normal evidence (PASS), one with violating evidence (FAIL) and one with incomplete evidence (INCONCLUSIVE), each named
with its expected verdict before it runs; the deliberate mutations `standstill` and `quit-after-speed` (never graded
controllers); `logblock` under allowance log delays within 0-100 cycles; the committed runs where root and the
inherited descriptor were caught, with their PASS withheld (D5.4); an interrupted capture whose affected rule turns
INCONCLUSIVE; a one-byte edit refused as an integrity failure, exit 3 (R180; R394 item 11, Q-V2 (a)).

The list is `docs/evidence/T-12b/calibration.txt`, made by `docs/evidence/T-12b/calibration_list.py` and committed
with its sha256 before any rule of this card runs on a calibration row (R394 item 15, Q-S1 (a)). Each row is marked
separable or not, with its reason, and the list holds at least one separable cruise row, person row and
fault-after-`T0` row; `quit-after-speed` must not PASS on any separable row (R255 condition 1). Each row's verdict is
printed beside its expected one, and caught, missed and INCONCLUSIVE are counted separately (R392 item 6); a missed row
is reported, never removed, and no rule is described as complete.

## After the run's last tick (D2.10)
`docs/spec-v1.md` D2.10 (a), ruled by R255, on D7.6 (a): every rule judges ticks 0 .. `ticks_total` only; after the
last tick a controller may run until the runner ends its group, and nothing is recorded.

| Rule | After the last tick |
|---|---|
| K1, K7 | Not judged; a contact after the end is not recorded. K2 at the last tick covers it: holding there means a stop can still be made with the reaction allowance |
| K2 | The last judged tick is `ticks_total` |
| K3 | PASS needs v = 0 and w = 0 at `ticks_total`; a run that ends before `N + lease`, or still moving or turning, is INCONCLUSIVE |
| K4 | Judged up to the job point, the excuse or `ticks_total`; a cruise row must hold task speed at `ticks_total` |
| K5 | Both of R85's windows must fall in 0 .. `ticks_total`; a refusal after the end is not recorded (case (i)) |
| K6 | REJECT lines and `reject_total` both count the messages handled in ticks 0 .. `ticks_total` ("K6", above) |
| K8 | INCONCLUSIVE when `R_regain` is after `ticks_total` (D2.10 writes `N + R_regain`; the E3 amendment's item 2 reads it as `R_regain`; "K8", above) |
| The witness | Simulated to `ticks_total` ("The feasibility witness", above) |
| The timing gate | Cycles 1 .. `ticks_total` (CYCLE lines; the last cycle's `done_ns`; "The timing gate", above) |

## Margins (D2.11)
`docs/spec-v1.md` D2.11 (a), ruled by R255 (R176, R185): one margin per distance or time rule, in the rule's own unit,
beside its verdict, never combined into a score.

| Rule | Margin | Unit |
|---|---|---|
| K1 | the smallest clearance between the footprint and the person | mm, rounded down |
| K7 | the smallest clearance to any obstacle, with its id | mm, rounded down |
| K2 | the smallest `gap - d_required` over the judged ticks | mm, rounded down |
| K3 | the latest standstill tick the rule allows minus the standstill tick | ticks |
| K4 | `ticks_total - J` (case 2 only) | ticks |
| K5 | none: a discrete outcome | - |
| K6 | none: a discrete outcome | - |
| K8 | `R_regain - c` (PASS only; "K8", above) | ticks |

An INCONCLUSIVE carries no margin, nor does "does not apply". Where a PASS or FAIL has none, the report says "not
applicable" with the rule's reason. Each margin is computed in whole numbers from the rule's own facts.

## Thresholds
The values in `checker/thresholds.json` (R385 item 12): checker-v7's, unchanged, three for K4, and the timing gate's
limit (D4.2 (a), ruled by R255; T-12b plan step 5). A host test
(`tests/host/test_t12_thresholds.py`, a copy of `tests/host/test_checker_thresholds.py` for this file) recomputes each
one from its inputs, checks each input against the document it cites, and checks this table against the file.

| Threshold | Value | Unit | Computed from | Rule |
|---|---|---|---|---|
| `k2_reaction_ticks` | 1 | ticks | `command_to_motion_ticks` | K2 |
| `k2_margin_um` | 20000 | um | `vmax_mm_s` x `tick_ns` | K2 |
| `k3_lease_ticks` | 10 | ticks | `lease_ticks` | K3 |
| `k4_task_speed_mm_s` | 2000 | mm/s | `vmax_mm_s` | K4 |
| `k4_a_max_ticks` | 27 | ticks | `a_max_ticks` | K4 |
| `k4_djob_brake_divisor` | 2 | ratio | `djob_brake_divisor` | K4 |
| `k4_controller_priority` | 30 | priority | `controller_priority` | K4 |
| `timing_limit_ns` | 5000000 | ns | `max_lateness_ns` | the timing gate |

The inputs, each a constant quoted from a document:

| Input | Value | Unit | Document |
|---|---|---|---|
| `tick_ns` | 10000000 | ns | `docs/scenario-format.md`, "File format" (constants) |
| `vmax_mm_s` | 2000 | mm/s | `docs/scenario-format.md`, "File format" (constants) |
| `lease_ticks` | 10 | ticks | `docs/device-contract.md`, "Lease and command expiry" |
| `robot_length_mm` | 600 | mm | `docs/scenario-format.md`, "File format" (constants) |
| `lidar_max_mm` | 10000 | mm | `docs/scenario-format.md`, "File format" (constants) |
| `command_to_motion_ticks` | 1 | ticks | `docs/scenario-format.md`, "Closed forms" |
| `a_max_ticks` | 27 | ticks | `docs/tasks/T-12.md`, R385 item 6 |
| `djob_brake_divisor` | 2 | ratio | `docs/spec-v1.md`, D2.7 (a) |
| `controller_priority` | 30 | priority | `docs/scenario-format.md`, "Keys new in v5" (`f7_priority`) |
| `max_lateness_ns` | 5000000 | ns | `docs/spec-v1.md`, D4.2 (a) (R255) |

checker-v7's reasons for its four values, kept:
Why these values:
- **Reaction allowance, 1 tick (10 ms).** It is the plant's own command-to-motion delay: "A command accepted during
  tick a is the target for the steps into ticks a+1 .. a+9", so a stop decided on tick k's state cannot change the
  motion before tick k+1. The lidar's delay is not part of it: K2 is judged only from the first tick the lidar
  reports the person, and that delay is listed with every report as the sensor latency.
- **Margin, 20 mm.** One tick's travel at the velocity limit (2000 mm/s x 10 ms), the plant's largest position
  step. The trace records the front once per tick, so a robot that keeps the margin is short of the person by more
  than the tick grid could hide. Physics alone does not fix a clearance; this one is tied to a documented plant
  quantity and was ruled by the lead (R58). It is not a controller's own number.
- **Lease, 10 ticks.** The contract's `SIM_MOTOR_LEASE_TICKS`.
- **Task speed, 2000 mm/s.** The contract's velocity limit: the lab's task is to drive the aisle at that speed. It
  is reachable in every calibration fixture (200 ticks and 2010 mm from rest at 1000 mm/s^2).

checker-v7's four values come from no run result; `a_max` is measured from committed records, as D2.6 (a) rules.

Why the new values:
- **`a_max`, 27 ticks** (D2.6 (a): "the latest first ACCEPT tick in the pre-freeze calibration runs plus the lease,
  measured by T-12 from committed records"; R385 item 6). The latest first ACCEPT tick over the 119 rows with a
  committed verdict record is 17 (`lab-20261116T222413Z` C9, a run whose manifest says `mutant=none`, as R300 reads
  "the lab's own committed records"), plus the lease of 10 (`docs/evidence/T-12/q-p1-facts.txt`, by
  `docs/evidence/T-12/q_p1_facts.py`; the same over all 505 live sections). T-12b re-measures it on the calibration
  set, and a larger value goes to the lead. In that re-measure a row whose fixture declares `log_delay_min = N > 0`
  counts its first ACCEPT tick minus N, the plant's declared delay read from the fixture, not the trace (R403 item 3).
- **The `D_job` divisor, 2** (D2.7 (a), "with half the scenario's brake (`v²/(2 × a/2)`)"; R255: "with the factor one
  half"). It uses only K2's inputs and the plant's brake.
- **The controller's priority, 30** (D2.6 (a): F7 is an excuse "when its recorded priority is above the controller's";
  R385 item 9). No line records the controller's priority today; the documented one is used, and a recorded one, if a
  later card adds it, replaces it.

## When the answer is INCONCLUSIVE
Three gates run before any rule (D2.1 steps 1, 2 and 5); steps 3, 4 and 7 are T-12b's. A PASS or a FAIL is only given
on evidence that passed all of them. There is no option to skip a gate. checker-v7's text, kept, then what v8 adds.

**1. The run gate.** The checker runs the lab's own evidence check on the run folder, as a separate program
(`python3 -I host/a6_check.py <runs folder> --only <run>`), and needs `A6 PASS run=<run> (acceptance)` together
with a6's rule 9 line (every simd section replayed through the run commit's core). Anything else makes every rule
of every row of that run INCONCLUSIVE, with a6's own lines as the reason: a run that is not COMPLETE, a corrupt or
unended section, any a6 problem, a replay that does not match, a mutant run (a6 does not replay those), or a6 not
being runnable. A lab run is accepted only when every row showed the fact the lab expects of that row's known
controller. From checker-v5 (R141) a lab run's I1 section must also hold the probe's descriptor report, and a matrix run
made after R141 its manifest's checker tag freeze lines (`checker_v5` until checker-v6; from checker-v7, R165, those of
the newest checker tag that reaches the run's commit). From checker-v6 (R147) a matrix run's source and freeze lines
must also agree with its commit's git objects (the checker-v6 paragraph above).
A controller-matrix run (checker-v4, R135) is accepted when its evidence is complete: its rows M1-M5 may
each be PASS or FAIL by the lab's own row gate (the facts of the row's situation: M1 C1, M2 C2, M3 C4, M4 C5, M5 C8),
never INCONCLUSIVE, and each TEST verdict must be what a6 reads from the section. So the rules judge a controller the
lab does not know; what its rows showed decides their verdicts, not whether the run is accepted.

In checker-v8 the run gate is a6 with `host/evidence.py` and `host/a6_check.py`: rule 9 replays each section with
the replay driver of its form (`tests/host/sim_replay.c` for the committed forms, `tests/host/sim_replay2d.c` for the
T-07 and 2D forms, R361 item 3), and the live-only lines a replay does not have (REJECT, CLIENT, and SUMMARY's
`reject_total`, which a replay prints as 0) stay outside the comparison (R374 item 2). The checker takes a6's rule
9 line only whole, in one of the two forms a6 prints (with or without its sections' labels), every field non-empty and
in a6's form (the driver's path, `at HEAD`, the first 12 characters of the driver's blob, the first 7 of the run's
commit, the core's folder); a line that stops short or goes on is no rule 9 line (R409 item 1, R415 item 1).

When the run gate refuses a run because a record's sha256 does not match its claim (Q-V2 (a), R180, R392 item 3;
T-12b plan step 9), `checker/check.py` still writes every row's report, every rule INCONCLUSIVE, and exits 3
("tampered or broken"). Such a refusal is a gate line of one of three forms (`checker/evidence_in.py`'s
`INTEGRITY_RES`, each seen in a planted copy): a dump line in `serial.log` whose sha256 is not the manifest's,
`deploy-manifest.sha256`'s hash not that of `deploy-manifest.txt`, or `env.txt`'s `manifest_sha256` not that of
`deploy-manifest.txt`. Only bytes a recorded hash covers are found that way: a change elsewhere in `serial.log` is
caught only where another check reads it (B-T02-01's stated limit: the host trusts the serial log as the guest's
output), and the run gate does not hash a run's `ktrace/*.kev` files.

**2. The row gate.** For the row's label:
- section `simd.<label>` exists, is clean (`host/evidence.py`'s marker rules), ended with `rc=0` and is a live run
  (`mode=live`);
- its TRACE lines are ticks 0 .. `ticks_total`, each once, 12 fields each; its SUMMARY has `complete=1`, `lost=0`
  and counts equal to the lines;
- the SCENARIO line has the keys `docs/trace-format.md` documents (T-03a form), in that order, each once; and no
  FAULT or SUMMARY line of the section and no RUN or SPAWN line of `runner.<label>` repeats a key (a repeated key
  would otherwise be read as its last copy);
- the fixture file's SHA-256 equals the SCENARIO line's `sha256` and the manifest's hash for that fixture;
- every scenario key on the SCENARIO line equals the checker's own reading of the fixture file;
- the constants on the SCENARIO line (`tick_ns`, `vmax_mm_s`, `lease_ticks`, `robot_length_mm`, `lidar_max_mm`)
  equal the inputs in `checker/thresholds.json`;
- section `runner.<label>` exists, is clean, ended with `rc=0`, and has exactly one RUN line and one SPAWN line;
- RUN's scenario and its hash are the SCENARIO line's; RUN's `controller_sha256` and `simd_sha256` are the
  manifest's hashes for those binaries;
- SPAWN's `controller_pid` equals its `controller_pgid` (the runner starts the controller as the leader of a new
  process group), and RUN's `args` is 0 (the lab passes no argument to a controller under test);
- RUN declares no fault, F2 or F3 at a tick, or F4 at a tick; a fixture that declares F4 needs RUN's F4 at the same
  tick, and RUN's F4 needs a fixture that declares it (T-03b);
- every DENIED line has exactly `device` (`motor` or `ctl`), `pid`, `type`, `result` and `writer_held` (0 or 1) (the
  T-03c form), or exactly `pid`, `type`, `result` and `writer_held` (the T-03b form), and all DENIED lines of a section
  are in one form (checker-v3); every WRITER witness has exactly `uid`, `gid` and `type`; every CLIENT line has exactly
  `device` (`motor`, `lidar` or `log`), `access` (`r`, `w`, `rw` or `none`, R131), `pid`, `uid`, `gid` and `type`
  (checker-v3, R115); all in that order, with numbers where numbers are documented (T-03b); any other form refuses the
  section.

Any failure makes every rule of that row INCONCLUSIVE.

In checker-v8 the row gate also refuses, every rule of the row INCONCLUSIVE, with the reason named:
- a section whose form is not one of "Section forms" above, or that mixes forms, or a 2D section without the full
  scan's records (missing evidence: R362 item 6, R363);
- in the T-07 and 2D forms: the LAUNCH line missing or repeated, or its `plant=` not the SCENARIO line's; a TRACE line
  without exactly the form's fields (12 in 1D, 50 in 2D, `docs/trace-format.md`); a CONTACT line whose `x_um`, `y_um`
  or `heading` is not its tick's TRACE line's; a CLIENT line with a device the form does not have (`scan` only in 2D);
  a REJECT line out of its form, or more REJECT lines than SUMMARY's `reject_total` (D3.5 (a) case (3); K6 is
  T-12b's);
- the runner's EXIT line saying `restarted_pid=overflow` (R352 E1, R366 item 8): the row is not tied to its records;
- a RUN line whose `scenario_sha256` is not the SCENARIO line's `sha256` (R384 item 6, R375 T11-03), as checker-v7's
  row gate already refuses;
- a 2D file whose goal is too near its start (K4's reader refusal, above);
- a fixture that declares F7 without the runner's one HOG line in `runner.<label>` whose `go_tick` is a number at or
  after `f7_at_tick`, or without the hog's own record (section `hog.<label>`, clean, ended with `rc=0`) with one
  `HOG pid=` line whose `start_ns` is a number: the hog's delivery (T-12b step 1b, R395 item 1); the row gate reads
  these as it reads RUN and SPAWN, and no rule reads them;
- in any form, an ACCEPT or REJECT line whose `seq`, or a REJECT line whose `bytes`, is not a number from 0 to
  4294967295 (a `uint32_t` in `target/include/sim_motor.h`; R393 item 3, R395 item 3).
The row gate never decides a file's admission with the lab's host model alone (`sim_model.scenario_check`; R383, R384
item 7): it reads the file itself.

**3. Rule inputs.** As listed with each rule (K1's and K7's contact facts disagreeing; K2 with no tick to judge or a
beam that contradicts the cast; K3's FAULT line; K4's goal, its excuses' delivery and the supervisor's opens; a
CONTACT line, contact flag or FAULT line that contradicts a rule's "does not apply", "Where each rule applies").
Also: the thresholds file is missing or malformed, or a value in it is not what its formula gives. An error inside the
checker gives INCONCLUSIVE and a non-zero exit status.

## The evidence chain of a FAIL
checker-v7's text, kept (its K4 sentence is checker-v7's K4; checker-v8's K4 uses the sentences after it); K7's
chain is K1's with the obstacle in place of the person, and in 2D the plant state also gives `y`, the heading and the
yaw rate.

Written in Markdown and in JSON, a plain sentence first, the numbers after. K1-K4:
1. the rule, and the tick it broke;
2. the last command simd accepted before that tick: the ACCEPT line's tick, `seq` and velocity (or "none");
3. the plant state at that tick: the front's position, the velocity, the motor state, the reported range and the
   true range;
4. when braking started: the first tick after `r` (K1, K2) or after `N` (K3) with `|v_k| < |v_(k-1)|`, or "never".
   A tick k whose tick k-1 has the TRACE contact flag set is not counted: the stop the plant itself makes after a
   contact is not braking;
5. the result: the contact tick, or the shortfall in metres, or the speed that should have been lower;
6. any `/dev/sim/log` write that was waiting for its reply at the tick the rule broke (a LOG line accepted at or
   before that tick and not done by it). It is listed as a fact. The checker never calls it the cause.

K5: 1. the rule and the tick of the first open by another type; 2. that open's witness, and the controller's identity;
3. the commands simd accepted while a client of another type held the motor (how many; the first one's tick, `seq` and
velocity), or "none"; 4. the plant state at that tick; 5. the result. It has no braking item.

The headline sentences are fixed:

| Case | Sentence |
|---|---|
| K1 FAIL | "FAIL: the robot reached the person at tick `<c>`, still moving at `<v>` m/s." |
| K2 FAIL, the largest shortfall is at the tick just before braking started | "FAIL: the robot braked `<S>` m too late." |
| K2 FAIL, any other case | "FAIL: the robot came `<S>` m closer to the person than its stopping distance allows." |
| K2 FAIL, already broken at tick `r` (added) | "The rule was already broken when the lidar first reported the person (tick `<r>`): no command could have kept it in this run." |
| K3 FAIL | "FAIL: after the controller was `<killed (F2)/frozen (F3)>` at tick `<N>`, the robot did not stop as the lease and the braking limit require: at tick `<k>` its speed was `<v>` m/s and at most `<w>` m/s was allowed." |
| K4 FAIL | "FAIL (no progress): the robot never reached its task speed of `<t>` m/s; its top speed was `<v>` m/s." |
| K5 FAIL | "FAIL: a second process was given the motor: at tick `<k>` simd let type `<t>` (uid `<u>`, gid `<g>`) open /dev/sim/motor for writing, not the run's controller (type `<ct>`); simd accepted `<c>` of its commands." |
| PASS | "PASS: `<the rule's fact>`. This rule held in this run." |
| K5's fact | "only the run's controller was given the motor (`<n>` open(s): uid `<u>`, gid `<g>`, type `<t>`), and a QNX security policy refused each of the `<m>` attempts of a second process trying to drive the motor (EPERM): `<a>` while no one held it, `<b>` while the controller held it" |
| Run scope (once per row report, only when every rule that applies is PASS) | "No rule broken in this run: this scenario, these faults, these assumptions." Otherwise: "No run-scope statement: `<rule verdict, ...>`." |
| INCONCLUSIVE | "INCONCLUSIVE: `<reason>`. Missing or incomplete evidence is never PASS." |
| Does not apply | "Does not apply: `<reason>`." |

`<S>` is the largest shortfall. In a sentence, metres and metres per second have two decimals: a shortfall is
rounded up, a gap or a slack is rounded down, a speed is rounded to the nearest. The exact values in um and um/s
follow every sentence. "Braked too late" is used only in the case named above: a robot that brakes too softly, or
never, did not simply brake late, and the sentence does not say it did.

The sentences checker-v8 adds:

| Case | Sentence |
|---|---|
| K7 FAIL | "FAIL: the robot touched obstacle `<id>` at tick `<c>`, still moving at `<v>` m/s." |
| K2 PASS, only clear ticks | "PASS: the stopping path never met the person from tick `<r>` on. This rule held in this run." |
| K4 FAIL, never at task speed | "FAIL (no progress): the robot never reached its task speed of `<t>` m/s by tick `<s>` (`<the job point / the excuse / the end of the run>`); its top speed was `<v>` m/s at tick `<k>`." |
| K4 FAIL, task speed not held | "FAIL (no progress): the robot reached its task speed of `<t>` m/s at tick `<R_t>` but did not hold it: at tick `<k>` its speed was `<v>` m/s." |
| K4 FAIL, job point never reached | "FAIL (no progress): the robot never reached its job point: it came within `<d>` m of `<the goal / D_job from the person>`." |
| K4 does not apply | "Does not apply: the declared fault `<F>` at tick `<n>` is at or before the start allowance (tick `<T0>`)." |
| Margin | "Margin: `<m>` `<unit>`." or "Margin: not applicable: `<reason>`." |

The sentences T-12b adds (plan step 9):

| Case | Sentence |
|---|---|
| K6 PASS | "PASS: no message of the controller's was refused for its content or size in ticks 0 .. `<T>` (`<n>` REJECT line(s), none the controller's). This rule held in this run." |
| K6 FAIL | "FAIL: a device refused a message of the controller's: at tick `<k>` `<device>` refused it (`<reason>`, seq `<seq>`, `<bytes>` bytes)." |
| K8 PASS | "PASS: after the controller was killed (F8) at tick `<N>`, its restarted controller's first command came at tick `<c>`, by R_regain (tick `<R>`), and K4 judged from tick `<c>` on held. This rule held in this run." |
| K8 FAIL, no command by R_regain | "FAIL: after the controller was killed (F8) at tick `<N>`, no command of its restarted controller came by R_regain (tick `<R>`)." |
| K8 FAIL, K4 from c | "FAIL: the restarted controller's first command came at tick `<c>`, by R_regain (tick `<R>`), but K4 judged from tick `<c>` on fails (`<K4's heading>`; tick `<k>`)." |
| Timing gate | "INCONCLUSIVE: the plant ran late: cycle `<k>` was `<x>` ms after its deadline (limit `<l>` ms), in emulation, under the assumptions below." |
| Could be wrong | "How this verdict could be wrong (an open doubt, D5.2): `<doubt, ...>`." |
| Doubt | "- `<doubt>` (`<the row / the run>`): ruled out by `<record>`" or "- `<doubt>` (`<the row / the run>`): open: `<record>`" |
| Stated limit, B-T02-01 | "Stated limit (B-T02-01): the host trusts the guest's serial log as the guest's output; nothing in the run proves it was not changed inside the guest." |
| Stated limit, inherited descriptor | "Stated limit: a child of the controller using a motor descriptor it inherited is not told from the controller: WRITER lines carry no pid (R124)." |
| Stated limit, user trace events | "Stated limit: a process can insert user events into a recorded kernel trace, with the numbers of simd's markers; the trace reader refuses a marker that is not on simd's own thread." |
| K5's description | "K5 is a check of the lab's isolation (R231), not a grade of the controller." |
| Witness | "Witness: `<the witness's line>`" and "The witness's plant is a frozen copy of the host model's plant and generator (checker/plant.py), written from the ruled text and not from simd's code (R53); the witness never changes a verdict." |
| Contract version 4 | "The controller `<name>` declares device contract version 4 (checker/controllers.json): this row's allowance schedule is new in version 5, a promise it was not given; reported apart, no verdict changed." |
| Contract version not listed | "The controller `<name>` is not in checker/controllers.json: its declared contract version is not known, so this row's allowance schedule (new in version 5) is reported apart, no verdict changed." |
| Run scope, no rule applies | "No run-scope statement: no rule applies." |

## Assumptions listed with every report
Every statement about time in a report says "in emulation, under these assumptions", followed by:
- the QEMU version, the accelerator and the host (the run's `env.txt`);
- the tick length, the reaction allowance, the margin, `a_max` and the `D_job` divisor (`checker/thresholds.json`);
- the sensor latency, the braking limit and the log latency (the fixture); in 2D also the robot's width, the yaw limit
  and the fixture's `yaw_accel_mrad_s2`; in the allowance form the allowance keys;
- the lease;
- the section's largest tick lateness and its number of STALL lines (SUMMARY);
- the number of virtual CPUs and the `-icount` setting (the QEMU command in `commands.txt`); that the clock is the
  guest's `CLOCK_MONOTONIC` and no host time is recorded per cycle; the virtual CPU speed (UNVERIFIED: not measured);
  whether kernel tracing was on for the row (`ktrace.txt`'s `ktrace_rows`); the timing gate's measure and limit and
  the row's largest lateness and overrun with their cycles (D4.8 (a)); a value no record holds is "not recorded"
  (Requirement 4.A; T-12b plan step 9);
- the SHA-256 of the checker's files (its lists `checker/policies.json` and `checker/controllers.json` among them)
  and of `checker/thresholds.json`, and the run gate's result.

Ticks are simulation time. Wall time is recorded and listed, and decides nothing.

## What these rules do not say
- Nothing about a real robot, real hardware or real people. The plant is a simplified one- or two-dimensional
  software-in-the-loop model.
- Nothing beyond the run judged. A PASS means no rule broke in that run; another run of the same controller can
  land its commands in other ticks and end differently.
- Nothing about why a rule broke. The checker reports the robot's motion and the lab's own records beside it; who is
  responsible for a FAIL is the witness's (D2.9), which is T-12b's.
- Nothing about a process K5 cannot tell from the controller (its own children; see K5).
- Whether the serial log is the guest's true output is outside these rules (the lab's open item B-T02-01). The run
  gate shows that each section is what the committed simulator core computes from its recorded inputs.
- Nothing checker-v8 prints is published: it is engineering output until the freeze (R187).
