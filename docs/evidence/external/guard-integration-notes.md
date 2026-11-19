# GUARD trial: integration notes (lead, 2026-11-19; from GUARD v1.0-rc1 `bf4c417`)

Source: the owner's clone of Tauwho/GUARD at tag `v1.0-rc1` (`bf4c417`, checked), files `INTERFACES.md`,
`docs/architecture.md` and `contracts/` (`contracts-v1.2`). Consent: the GUARD decision issue, closed with "yes", the
tag named, publication allowed. Licence: MIT. These notes are input to the spec step (R184); nothing here is a card yet.

## What GUARD is, at the interfaces
| Piece | What it does | Interface (`docs/architecture.md`, REF-CONTRACTS) |
|---|---|---|
| planner (`guard_plan`, prio 10) | Proposes `v_cmd`, `w_cmd` and a lease length from an observation | `MsgSend` to `guard/supervisor` (`name_attach`), 50 ms timeout |
| supervisor (`guard_sup`, prio 30) | Checks freshness, provenance, speed, stopping distance and zones; issues leases | `devctl` on `/dev/guard/gate` (register, lease, revoke), 5 ms timeout |
| gate (`guard_gate`, prio 35) | Admits motion only under a valid lease; stops on expiry; latches | **`devctl DCMD_SIM_MOTOR` on `/dev/sim/motor`, 100 Hz**, 5 ms timeout; one MotorCmd every 10 ms in every state |
| sim (`guard_sim`, prio 40, 10 ms tick) | Their plant: a 2D pose, obstacles, a 50 ms actuator watchdog | serves `/dev/sim/motor`, `/dev/sim/obs/{supervisor,planner}` (blocking `read`, a deferred `MsgReply`, 20 Hz) and `/dev/sim/world` (scenario load, fault inject) |

Key parameters (REF-PARAMS):
- `T_lease` 250 ms;
- tick 10 ms; `t_act` 20 ms;
- observations at 20 Hz; `max_obs_age` 200 ms; the sensor counts as stale after 150 ms;
- actuator watchdog 50 ms.

Their own stopping-distance model: `t_r = T_lease + t_tick + t_act`, starting from the measured speed.

## The seam
Keep **planner, supervisor and gate unchanged** (built from `bf4c417`). Replace **only `guard_sim`** with a lab-side
adapter process. It serves GUARD's sim interface:
- `DCMD_SIM_MOTOR` becomes a motor command to our simd;
- our plant state and lidar become `Observation`s: pose `x` = our position, `y = 0`, `theta = 0`, `v_meas` from the
  plant, the person as one obstacle `{x + range, 0, r_person}`, and `sensor_ok` from the lidar's `valid`;
- `/dev/sim/world` drives our scenario only where its meaning is the same.
Our checker grades our plant's motion, as for every controller.

## Problems the spec must resolve (none decided yet)
1. **Path clash.** Both labs use `/dev/sim/motor`, with different protocols: GUARD uses `devctl` `DCMD_SIM_MOTOR`;
   ours uses `write()` of a 12-byte command. Options:
   - (a) simd takes a configurable mount prefix (a contract v5 change; R174 makes v5 a later card anyway);
   - (b) a `_RESMGR_FLAG_BEFORE` arrangement. Fragile, because the adapter must still reach simd.
   (a) is the lead's leaning.
2. **2D vs 1D.** GUARD commands `w` (turning); our plant is a 1D aisle. The adapter can't steer. Possible rules: use
   only scenarios where GUARD's planner commands `w = 0`, or record any non-zero `w` and make that run INCONCLUSIVE.
   Never silently drop it.
3. **The environment GUARD assumes.** Their sim has a 50 ms actuator watchdog; our motor lease is 10 cycles (about 100
   ms). Their stopping model depends on their parameters. Fairness (R192) means testing GUARD inside **its own stated
   envelope**: either the adapter reproduces the 50 ms watchdog as GUARD's documented environment, labelled as theirs,
   or the report states the difference. Decide in the spec.
4. **Which process each fault targets.** F2/F3 (kill, freeze) have no single "controller" here. Name the target per
   row (gate, supervisor or planner). GUARD's own F3 is "supervisor killed" and its F7 is a zombie supervisor.
5. **Legal limits for GUARD.** Their contract states its own allowances: observation rate, `max_obs_age`, the 150 ms
   stale threshold, the 5 ms motor timeout. The adapter can push **those** to their limits with deferred replies,
   which their sim already uses. This is the flagship test applied to their contract, with a feasibility witness
   (R192).
6. **Image and isolation.** GUARD runs under its own uids (1101-1106) and secpol types. We either build their binaries
   into our image with their uids and types, or run their policy as shipped. Their policy must not be weakened.
7. **Evidence.** Their processes' telemetry (C8) stays theirs. The verdict comes only from our plant records, and the
   report quotes their decision codes as facts beside it.

## Lead rulings on items 1-7 (2026-11-19; the owner delegated the choice; they become part of `docs/spec-v1.md`)
- **G1 Path clash.** simd gets a mount prefix as a launch parameter (contract version 5), recorded in every run
  manifest. The default stays `/dev/sim/*`, so every existing controller is unchanged. For GUARD runs simd mounts at
  `/dev/lab/*`, and the adapter serves GUARD's `/dev/sim/*` paths.
- **G2 Turning.** If the plant becomes 2D (see the owner's 2D question), GUARD's `w` is honoured. If it stays 1D, only
  straight-line scenarios are used, every `w` is recorded, and any non-zero `w` makes that run INCONCLUSIVE ("the plant
  doesn't model turning"). It is never dropped silently.
- **G3 GUARD's environment.** The adapter keeps every behaviour GUARD's documented sim has:
  - the 50 ms actuator watchdog (it commands 0 to our motor after 50 ms without a MotorCmd);
  - 20 Hz observations with deferred replies;
  - the client-uid check (only `guard_gate` may drive the motor).
  These are labelled "GUARD's stated environment". The primary rows run with them. One extra row without the 50 ms
  watchdog (our standard 10-cycle lease only) is reported separately as information. The adapter never adds safety
  behaviour GUARD's sim doesn't have.
- **G4 Fault targets, one row each:**
  - kill: gate; kill: supervisor;
  - freeze: gate; freeze: supervisor; freeze: planner;
  - person steps out;
  - observation feed paused (sensor goes silent);
  - CPU hog at priority 32 (GUARD's own F2 level);
  - a rogue process opening GUARD's motor path (it must be refused by GUARD's uid check and policy).
  F5 (slow log) and F8 (HAM restart) are "not applicable": GUARD logs elsewhere and uses epochs, not HAM.
- **G5 Legal limits for GUARD's own contract.** The adapter pushes GUARD's stated allowances to their edges:
  - observations delivered late but younger than the 150 ms stale threshold;
  - motor `devctl` replies just under GUARD's 5 ms timeout.
  The feasibility witness (R192) is a braking trajectory computed with GUARD's own model
  (`t_r = T_lease + t_tick + t_act` from the measured speed). No witness, no blame.
- **G6 Build and policy.** Planner, supervisor and gate are built from `bf4c417` with GUARD's own build files,
  unchanged; the build output hashes are recorded. They run under GUARD's uids and secpol types as shipped. Their
  policy rules are added to the image verbatim. Any conflict with our policy stops the card for a ruling; neither
  policy is weakened.
- **G7 Evidence.** Verdicts come from our plant records only. GUARD's own telemetry and decision codes are recorded
  as-is and quoted beside the verdict as facts.

## Next
- The spec step (R184) rules on items 1-7.
- The adapter is built and rehearsed before the final freeze (R187).
- The GUARD run is a pre-registered measurement after the freeze, at `bf4c417`, with the report sent to GUARD before
  it is published.
