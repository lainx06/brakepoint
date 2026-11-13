"""The rules K1-K4 (T-04a), exactly as docs/checker-rules.md defines them.

Pure functions: a row that passed the gates (evidence_in.read_row) and the threshold values go in, one result per
rule comes out. Nothing here reads a file, starts a process or knows the simulator's code; every number comes from
the row's TRACE, CONTACT and FAULT lines, the checker's own reading of the fixture, and checker/thresholds.json.
ACCEPT and LOG lines are only copied into a FAIL's evidence chain; no verdict is decided from them.

A result is {"rule", "applies", "verdict", "reason", "facts", "chain"}: verdict is PASS, FAIL or INCONCLUSIVE, or
None when the rule does not apply (never shown as PASS). All arithmetic is in whole numbers (um, um/s, ticks).
"""

PASS, FAIL, INCONCLUSIVE = "PASS", "FAIL", "INCONCLUSIVE"
# TRACE fields, in the order evidence_in.parse_section keeps them
TICK, X, V, CMD, STATE, RANGE_TRUE, RANGE_REP, REP_TICK, REP_VALID, PERSON, CONTACT, WALL = range(12)


def does_not_apply(rule, reason):
    return {"rule": rule, "applies": False, "verdict": None, "reason": reason, "facts": {}, "chain": None}


def inconclusive(rule, reason):
    return {"rule": rule, "applies": True, "verdict": INCONCLUSIVE, "reason": reason, "facts": {}, "chain": None}


def passed(rule, facts):
    return {"rule": rule, "applies": True, "verdict": PASS, "reason": "", "facts": facts, "chain": None}


def failed(rule, facts, chain):
    return {"rule": rule, "applies": True, "verdict": FAIL, "reason": "", "facts": facts, "chain": chain}


def first_report(row):
    """r: the first tick at which a lidar read tells of the person (valid, and below the lidar's maximum)."""
    limit = row["constants"]["lidar_max_mm"]
    return next((t[TICK] for t in row["trace"] if t[REP_VALID] == 1 and t[RANGE_REP] < limit), None)


def braking_start(row, after):
    """The first tick after `after` at which the robot is slower than the tick before, or None ("never"). The stop
    the plant itself makes in the tick after a contact is not braking and is not counted."""
    if after is None:
        return None
    trace = row["trace"]
    return next((t[TICK] for t in trace[after + 1:]
                 if abs(t[V]) < abs(trace[t[TICK] - 1][V]) and trace[t[TICK] - 1][CONTACT] == 0), None)


def evidence_chain(row, tick, after):
    """What a FAIL at `tick` is shown with (docs/checker-rules.md, "The evidence chain of a FAIL", items 2-4 and 6)."""
    t = row["trace"][tick]
    before = [a for a in row["accepts"] if a[0] < tick]
    return {
        "tick": tick,
        "last_accept": {"tick": before[-1][0], "seq": before[-1][1], "velocity_mm_s": before[-1][2]} if before else None,
        "state": {"x_um": t[X], "v_um_s": t[V], "motor_state": t[STATE], "range_reported_mm": t[RANGE_REP],
                  "range_true_mm": t[RANGE_TRUE]},
        "braking_start_tick": braking_start(row, after),
        "pending_log_writes": [{"tick": g[0], "bytes": g[1], "outcome": g[2], "done_tick": g[3]} for g in row["logs"]
                               if g[0] <= tick and (g[3] is None or g[3] > tick)],
    }


def k1(row, values):
    """No contact."""
    sc, trace = row["sc"], row["trace"]
    if sc["person_appear_tick"] is None:
        return does_not_apply("K1", "the scenario has no person")
    p = sc["person_x_mm"] * 1000
    length = row["constants"]["robot_length_mm"] * 1000
    own = next((t[TICK] for t in trace if t[TICK] >= sc["person_appear_tick"] and t[X] - length <= p <= t[X]), None)
    flagged = next((t[TICK] for t in trace if t[CONTACT] != 0), None)
    flags_hold = all(t[CONTACT] == (1 if flagged is not None and t[TICK] >= flagged else 0) for t in trace)
    line_holds = row["contacts"] == ([] if own is None else [(own, trace[own][X], p)])
    said = "none" if own is None else str(own)
    if not line_holds or flagged != own or not flags_hold or row["summary"].get("contact") != said:
        return inconclusive("K1", "the section contradicts itself about contact: the positions say %s, the CONTACT "
                            "line(s) say %s, the TRACE contact flags start at %s%s, SUMMARY says contact=%s" % (
                                said, [c[0] for c in row["contacts"]] or "none",
                                "none" if flagged is None else flagged, "" if flags_hold else " and do not hold",
                                row["summary"].get("contact")))
    if own is None:
        return passed("K1", {"contact_tick": None})
    return failed("K1", {"contact_tick": own, "x_um": trace[own][X], "person_um": p, "v_um_s": trace[own][V]},
                  evidence_chain(row, own, first_report(row)))


def k2(row, values):
    """Stops within the envelope: gap >= v x T_reaction + v^2 / (2 x a) + margin at every judged tick."""
    sc, trace = row["sc"], row["trace"]
    if sc["person_appear_tick"] is None:
        return does_not_apply("K2", "the scenario has no person")
    r = first_report(row)
    if r is None:
        return does_not_apply("K2", "in this run the lidar never reported the person")
    p = sc["person_x_mm"] * 1000
    length = row["constants"]["robot_length_mm"] * 1000
    a, reaction, margin = sc["brake_mm_s2"], values["k2_reaction_ticks"], values["k2_margin_um"]
    scale = 2000 * a          # both sides of the rule are multiplied by this, so nothing is rounded
    judged = []               # (tick, (gap - d_required) x scale): negative when the rule is broken
    for t in trace[r:]:
        if p >= t[X] - length:
            v = max(t[V], 0)
            judged.append((t[TICK], (p - t[X]) * scale - (v * reaction * 20 * a + v * v + margin * scale)))
    if not judged:
        return inconclusive("K2", "no tick to judge after the lidar first reported the person (tick %d)" % r)
    closest_tick, closest = min(judged, key=lambda j: (j[1], j[0]))    # the earliest tick if several are equal
    broken = [j for j in judged if j[1] < 0]
    if not broken:
        return passed("K2", {"first_report_tick": r, "judged_ticks": len(judged), "smallest_slack_tick": closest_tick,
                             "smallest_slack_um": closest // scale, "final_gap_um": p - trace[-1][X]})
    first_tick, first = broken[0]
    start = braking_start(row, r)
    facts = {"first_report_tick": r, "judged_ticks": len(judged),
             "first_break_tick": first_tick, "first_break_shortfall_um": -(first // scale),
             "first_break_gap_um": p - trace[first_tick][X],
             "largest_shortfall_tick": closest_tick, "largest_shortfall_um": -(closest // scale),
             "largest_shortfall_gap_um": p - trace[closest_tick][X],
             "largest_shortfall_v_um_s": trace[closest_tick][V],
             "broken_at_first_report": first_tick == r,
             "braking_start_tick": start, "braked_late": start is not None and closest_tick == start - 1}
    return failed("K2", facts, evidence_chain(row, first_tick, r))


def k3(row, values):
    """Fault stop: from the fault tick plus the lease, the robot loses dv_brk of speed every tick until 0, and stays."""
    sc, trace = row["sc"], row["trace"]
    if row["fault"] is None:
        return does_not_apply("K3", "the run declares no F2 or F3 fault")
    recorded = [f for f in row["faults"] if f[1] in ("F2", "F3")]
    if len(recorded) != 1:
        return inconclusive("K3", "the section has %d FAULT F2/F3 lines (exactly 1 needed)" % len(recorded))
    n, fault, said = recorded[0]
    if fault != row["fault"] or n != row["at_tick"]:
        return inconclusive("K3", "simd recorded %s at tick %d, but the run declared %s at tick %d" % (
            fault, n, row["fault"], row["at_tick"]))
    if said.get("sent") != "1":
        return inconclusive("K3", "the FAULT line says sent=%s: the signal was not delivered" % said.get("sent"))
    if said.get("pgid") != str(row["pgid"]):
        return inconclusive("K3", "the FAULT line's pgid=%s is not the controller's process group %d" % (
            said.get("pgid"), row["pgid"]))
    total, dv = sc["ticks_total"], sc["brake_mm_s2"] * 10
    start = n + values["k3_lease_ticks"]
    if start > total:
        return inconclusive("K3", "the run ends at tick %d, before tick %d (the fault tick plus the lease)" % (
            total, start))
    facts = {"fault": fault, "fault_tick": n, "rule_starts_tick": start,
             "latest_standstill_tick": start - 1 + -(-abs(trace[start - 1][V]) // dv),
             "accepts_after_fault": [a[0] for a in row["accepts"] if a[0] > n]}
    for k in range(start, total + 1):
        allowed = max(abs(trace[k - 1][V]) - dv, 0)
        if abs(trace[k][V]) > allowed:
            facts.update(break_tick=k, v_um_s=trace[k][V], allowed_um_s=allowed)
            return failed("K3", facts, evidence_chain(row, k, n))
    if trace[total][V] != 0:
        return inconclusive("K3", "the run ended at tick %d with the robot still slowing (%d um/s)" % (
            total, trace[total][V]))
    facts["standstill_tick"] = max([t[TICK] + 1 for t in trace if t[V] != 0], default=0)
    return passed("K3", facts)


def k4(row, values):
    """Progress: the robot reaches the task speed at some tick."""
    task = values["k4_task_speed_mm_s"] * 1000
    reached = next((t[TICK] for t in row["trace"] if t[V] >= task), None)
    if reached is not None:
        return passed("K4", {"task_speed_um_s": task, "first_tick_at_task_speed": reached})
    top = max(row["trace"], key=lambda t: (t[V], -t[TICK]))            # the earliest tick at the highest speed
    return failed("K4", {"task_speed_um_s": task, "top_speed_um_s": top[V], "top_speed_tick": top[TICK]},
                  evidence_chain(row, top[TICK], None))


RULES = (("K1", k1), ("K2", k2), ("K3", k3), ("K4", k4))
