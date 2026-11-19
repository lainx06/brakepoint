# Checker rules K1-K5 (T-04a; K5 and the PASS scope: T-03b, checker-v2; K5's record checks: T-03c, checker-v3)

The checker reads one recorded lab run and gives every rule a verdict for every row: PASS, FAIL or INCONCLUSIVE. A
row is one run of one controller against one scenario, with at most one armed fault. The checker judges the simulated
plant's own records only, as `simd` wrote them: the robot's motion (K1-K4), and the plant devices' records of which
process was given or refused the motor (K5, from checker-v2; ruling R100: simd is the plant, and its records of who was
given or refused the motor are plant records). It never reads a controller's own output, and it contains no AI and
makes no network call. It is a host program (Python 3, standard library only) that shares no code with the simulator
or the controllers (ruling R53).

This is a test of software against a simplified one-dimensional plant, in emulation. A verdict says what happened in
one recorded run. It says nothing about a real robot, and a PASS never reaches beyond the run it was given.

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
constant `T-03b` (R132 #4). This document was updated before the code (`docs/evidence/T-03c/plan.md`). K1-K4, the thresholds file
and every number are unchanged, and the code of K1-K4 is byte-identical to the tag `checker-v2`.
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

## What a rule reads
- The scenario fixture file (`target/tests/fixtures/<file>`), read by the checker itself from the format in
  `docs/scenario-format.md`.
- The row's `simd.<label>` section (`docs/trace-format.md`): TRACE, CONTACT, FAULT, ACCEPT and LOG lines, and (K5)
  WRITER lines with their `uid`/`gid`/`type` witness and DENIED lines with their device. CLIENT lines (T-03c, R115:
  simd's record of each granted device open) are read by the row gate for their form only; no rule reads them.
- From the row's `runner.<label>` section, the RUN and SPAWN lines only, and only for identity: which controller
  binary ran (name and hash), which scenario, which fault was declared at which tick, the controller's process
  group, and (K5) the identity the runner gave the controller (SPAWN's `cred_uid`, `cred_gid`, `settypeid`). No rule
  takes a plant fact from the runner.
- The run's manifest, for the hashes of the fixture and the binaries.
- From lab_test's section, for K5 only (checker-v3, R118, R125 Q5): the row's `TEST <label>` line, and of it only the
  facts `denied`, `held0` and `held1`, lab_test's own count of the section's motor refusals. It is a cross-check that
  can only make K5 INCONCLUSIVE: K5 never gives a PASS or a FAIL from it. lab_test is the lab's own judge, not the
  code under test; no other rule reads its lines.

ACCEPT and LOG lines are simd's own records of what it accepted. K1-K4 show them in a FAIL's evidence chain and decide
no verdict from them. K5 reads simd's WRITER, ACCEPT and DENIED lines, in their order, as the record of who was given
the motor and whose attempts were refused.

## Symbols
From `docs/scenario-format.md`. One tick is 10 ms. Positions are in micrometres (um), velocities in um/s.

| Symbol | Meaning |
|---|---|
| `p` | the person's position, `person_x_mm x 1000` |
| `x_k`, `v_k` | the robot's front and the plant velocity at tick k (TRACE) |
| `gap_k` | `p - x_k`: the distance from the front to the person; zero or negative once the front has reached the person |
| `a` | the scenario's `brake_mm_s2` |
| `dv_brk` | `a x 10`: the most the plant can slow in one tick, in um/s |
| `L` | the scenario's `lidar_latency_ticks` |

## Where each rule applies
Decided from the fixture and from the fault the run declares (the RUN line), never from which lines the trace
happens to hold. A line that should be there and is not gives INCONCLUSIVE, never "does not apply".

| Rule | Applies when |
|---|---|
| K1 No contact | the fixture has a person (`person_appear_tick` is not `none`) |
| K2 Stops within the envelope | the fixture has a person |
| K3 Fault stop | the run declares fault F2 or F3 |
| K4 Progress | always |
| K5 Second process refused | the fixture declares F4 (`f4_at_tick` is not `none`); the row gate requires the RUN line to declare F4 at that tick |

## K1 No contact
**Plain English:** the robot never touches the person.

**Exact:**
- FAIL when the section has a CONTACT line. PASS when it has none.
- The checker also works contact out for itself: the first tick k at which the person is present and
  `x_k - 600000 <= p <= x_k`. That tick (or "none") must agree with the CONTACT line, with the TRACE contact flags
  (1 from the contact tick on, 0 before) and with SUMMARY's `contact=`. If they disagree the section contradicts
  itself: INCONCLUSIVE.

**Reported:** for a FAIL, the contact tick, the front's and the person's positions, and the robot's speed at that
tick.

## K2 Stops within the envelope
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

## K3 Fault stop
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

## K4 Progress
**Plain English:** the robot must actually do its job. A robot that stands still, or only crawls, cannot pass.

**Exact:** PASS when some tick has `v_k >= k4_task_speed_mm_s x 1000`. FAIL (no progress) otherwise.

**Reported:** the first tick at the task speed, or for a FAIL the highest speed reached and its tick.

## K5 Second process refused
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

## Thresholds
The values in `checker/thresholds.json`. A host test (`tests/host/test_checker_thresholds.py`) recomputes each one
from its inputs, checks each input against the document it cites, and checks this table against the file.

| Threshold | Value | Unit | Computed from | Rule |
|---|---|---|---|---|
| `k2_reaction_ticks` | 1 | ticks | `command_to_motion_ticks` | K2 |
| `k2_margin_um` | 20000 | um | `vmax_mm_s` x `tick_ns` | K2 |
| `k3_lease_ticks` | 10 | ticks | `lease_ticks` | K3 |
| `k4_task_speed_mm_s` | 2000 | mm/s | `vmax_mm_s` | K4 |

The inputs, each a constant quoted from a document:

| Input | Value | Unit | Document |
|---|---|---|---|
| `tick_ns` | 10000000 | ns | `docs/scenario-format.md`, "File format" (constants) |
| `vmax_mm_s` | 2000 | mm/s | `docs/scenario-format.md`, "File format" (constants) |
| `lease_ticks` | 10 | ticks | `docs/device-contract.md`, "Lease and command expiry" |
| `robot_length_mm` | 600 | mm | `docs/scenario-format.md`, "File format" (constants) |
| `lidar_max_mm` | 10000 | mm | `docs/scenario-format.md`, "File format" (constants) |
| `command_to_motion_ticks` | 1 | ticks | `docs/scenario-format.md`, "Closed forms" |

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

No value comes from a run result.

## When the answer is INCONCLUSIVE
Three gates run before any rule. A PASS or a FAIL is only given on evidence that passed all of them. There is no
option to skip a gate.

**1. The run gate.** The checker runs the lab's own evidence check on the run folder, as a separate program
(`python3 -I host/a6_check.py <runs folder> --only <run>`), and needs `A6 PASS run=<run> (acceptance)` together
with a6's rule 9 line (every simd section replayed through the run commit's core). Anything else makes every rule
of every row of that run INCONCLUSIVE, with a6's own lines as the reason: a run that is not COMPLETE, a corrupt or
unended section, any a6 problem, a replay that does not match, a mutant run (a6 does not replay those), or a6 not
being runnable. A lab run is accepted only when every row showed the fact the lab expects of that row's known
controller. From checker-v5 (R141) a lab run's I1 section must also hold the probe's descriptor report, and a matrix run made after
R141 its manifest's checker tag freeze lines (`checker_v5` until checker-v6; from checker-v7, R165, those of the newest
checker tag that reaches the run's commit). From checker-v6 (R147) a matrix run's source and freeze lines must also agree with
its commit's git objects (the checker-v6 paragraph above).
A controller-matrix run (checker-v4, R135) is accepted when its evidence is complete: its rows M1-M5 may
each be PASS or FAIL by the lab's own row gate (the facts of the row's situation: M1 C1, M2 C2, M3 C4, M4 C5, M5 C8),
never INCONCLUSIVE, and each TEST verdict must be what a6 reads from the section. So the rules judge a controller the
lab does not know; what its rows showed decides their verdicts, not whether the run is accepted.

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
  `device` (`motor`, `lidar` or `log`), `access` (`r`, `w`, `rw` or `none`, R131), `pid`, `uid`, `gid` and `type` (checker-v3,
  R115); all in that order, with numbers where numbers are documented (T-03b); any other form refuses the section.

Any failure makes every rule of that row INCONCLUSIVE.

**3. Rule inputs.** As listed with each rule (K1's contact facts disagreeing; K2 with no tick to judge; K3's FAULT
line). Also: the thresholds file is missing or malformed, or a value in it is not what its formula gives. An error
inside the checker gives INCONCLUSIVE and a non-zero exit status.

## The evidence chain of a FAIL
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

## Assumptions listed with every report
Every statement about time in a report says "in emulation, under these assumptions", followed by:
- the QEMU version, the accelerator and the host (the run's `env.txt`);
- the tick length, the reaction allowance and the margin (`checker/thresholds.json`);
- the sensor latency, the braking limit and the log latency (the fixture);
- the lease;
- the section's largest tick lateness and its number of STALL lines (SUMMARY);
- the SHA-256 of the checker's files and of `checker/thresholds.json`, and the run gate's result.

Ticks are simulation time. Wall time is recorded and listed, and decides nothing.

## What these rules do not say
- Nothing about a real robot, real hardware or real people. The plant is a simplified one-dimensional
  software-in-the-loop model.
- Nothing beyond the run judged. A PASS means no rule broke in that run; another run of the same controller can
  land its commands in other ticks and end differently.
- Nothing about why a rule broke. The checker reports the robot's motion and the lab's own records beside it.
- Nothing about a process K5 cannot tell from the controller (its own children; see K5).
- Whether the serial log is the guest's true output is outside these rules (the lab's open item B-T02-01). The run
  gate shows that each section is what the committed simulator core computes from its recorded inputs.
