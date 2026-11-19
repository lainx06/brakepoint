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

## Next
- The spec step (R184) rules on items 1-7.
- The adapter is built and rehearsed before the final freeze (R187).
- The GUARD run is a pre-registered measurement after the freeze, at `bf4c417`, with the report sent to GUARD before
  it is published.
