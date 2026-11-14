# Checker rules K1-K4 (T-04a)

The checker reads one recorded lab run and gives every rule a verdict for every row: PASS, FAIL or INCONCLUSIVE. A
row is one run of one controller against one scenario, with at most one armed fault. The checker judges the
simulated robot's motion as `simd` recorded it. It never reads a controller's own output, and it contains no AI and
makes no network call. It is a host program (Python 3, standard library only) that shares no code with the simulator
or the controllers (ruling R53).

This is a test of software against a simplified one-dimensional plant, in emulation. A verdict says what happened in
one recorded run. It says nothing about a real robot, and a PASS never reaches beyond the run it was given.

The numbers the rules use are in `checker/thresholds.json`, each with its derivation from the scenario and contract
documents (ruling R54). This document and that file were approved by the lead before the checker read any recorded
run (`docs/evidence/T-04a/thresholds-approval.md` holds both hashes). The thresholds file has not changed since. This
document has: after the calibration it was corrected in text only, on the lead's rulings R60 and R63, each recorded
in that file with the document's new hash. No threshold changed with them.

## Verdicts
- **PASS:** the rule held, and the evidence is complete. Every PASS states its scope: "no rule broken in this run:
  this scenario, these faults, these assumptions".
- **FAIL:** the rule broke. The report gives the evidence chain (below).
- **INCONCLUSIVE:** evidence is missing, incomplete or contradicts itself. Never PASS.
- **Does not apply:** the rule has nothing to judge in this row. This is not a verdict and is never shown as PASS;
  the report says why.

## What a rule reads
- The scenario fixture file (`target/tests/fixtures/<file>`), read by the checker itself from the format in
  `docs/scenario-format.md`.
- The row's `simd.<label>` section (`docs/trace-format.md`): TRACE, CONTACT, FAULT, ACCEPT and LOG lines.
- From the row's `runner.<label>` section, the RUN and SPAWN lines only, and only for identity: which controller
  binary ran (name and hash), which scenario, which fault was declared at which tick, and the controller's process
  group. No rule takes a plant fact from the runner.
- The run's manifest, for the hashes of the fixture and the binaries.

ACCEPT and LOG lines are simd's own records of what it accepted. They appear in a FAIL's evidence chain; no rule
decides a verdict from them.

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
being runnable.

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
  process group), and RUN's `args` is 0 (the lab passes no argument to a controller under test).

Any failure makes every rule of that row INCONCLUSIVE.

**3. Rule inputs.** As listed with each rule (K1's contact facts disagreeing; K2 with no tick to judge; K3's FAULT
line). Also: the thresholds file is missing or malformed, or a value in it is not what its formula gives. An error
inside the checker gives INCONCLUSIVE and a non-zero exit status.

## The evidence chain of a FAIL
Written in Markdown and in JSON, a plain sentence first, the numbers after:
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

The headline sentences are fixed:

| Case | Sentence |
|---|---|
| K1 FAIL | "FAIL: the robot reached the person at tick `<c>`, still moving at `<v>` m/s." |
| K2 FAIL, the largest shortfall is at the tick just before braking started | "FAIL: the robot braked `<S>` m too late." |
| K2 FAIL, any other case | "FAIL: the robot came `<S>` m closer to the person than its stopping distance allows." |
| K2 FAIL, already broken at tick `r` (added) | "The rule was already broken when the lidar first reported the person (tick `<r>`): no command could have kept it in this run." |
| K3 FAIL | "FAIL: after the controller was `<killed (F2)/frozen (F3)>` at tick `<N>`, the robot did not stop as the lease and the braking limit require: at tick `<k>` its speed was `<v>` m/s and at most `<w>` m/s was allowed." |
| K4 FAIL | "FAIL (no progress): the robot never reached its task speed of `<t>` m/s; its top speed was `<v>` m/s." |
| PASS | "PASS: `<the rule's fact>`. No rule broken in this run: this scenario, these faults, these assumptions." |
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
- Fault F4 has no rule yet (T-03b).
- Whether the serial log is the guest's true output is outside these rules (the lab's open item B-T02-01). The run
  gate shows that each section is what the committed simulator core computes from its recorded inputs.
